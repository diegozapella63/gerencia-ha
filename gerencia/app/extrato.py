"""O extrato que o banco deixa baixar (GE-R04), lido sem IA: o OFX (o antigo, sem fechar as marcas, e o novo, em XML) e o CSV de cada banco.

ler(dados) → {"formato": "ofx" ou "csv", "banco": "", "banco_codigo": "", "cartao": False, "itens": [{"data": "AAAA-MM-DD", "nome", "valor", "id", "parcela_atual",
"parcelas_total"}]}. O valor sai com o sinal da conta: negativo é gasto, positivo é recebimento, também na fatura do cartão, onde muitos bancos
escrevem a compra sem o sinal. O id é o do banco, quando ele manda um (no OFX, o FITID), e "" se o arquivo repete o mesmo em dois lançamentos.
para_conferir(lido) devolve as linhas como a leitura por IA devolve, para a mesma tela de conferir. Um arquivo que não dá para ler: ValueError, com
o que fazer. Nada fica guardado aqui."""
import csv
import html
import io
import re
import unicodedata
from collections import Counter
from datetime import date

MAX_BYTES = 3 * 1024 * 1024
MAX_ITENS = 1000
NAO_ACHEI = "Não achei a data e o valor nesse arquivo. No site do banco, baixe o extrato em OFX ou em CSV."

# as linhas que o banco põe no meio e não são lançamentos
RE_SALDO = re.compile(r"(saldo|s a l d o)(\s+(do dia|dia|anterior|inicial|final|atual|total|parcial|disponivel|bloqueado|em conta|conta|corrente|em|de|c/c|"
                      r"\d[\d/.,-]*))*")
RE_PARCELA = re.compile(r"(?:\bparc(?:ela)?\.?\s*)(\d{1,3})\s*(?:/|de)\s*(\d{1,3})\b", re.I)
RE_CARTAO = re.compile(r"^(?!.*conta corrente).*(fatura|cartao|card)")
RE_PAGOU = re.compile(r"(pagamento|pagto|pgto)\b|debito automatico|inclusao de pagamento")
RE_RECEBIDO = re.compile(r"pagamento recebido|inclusao de pagamento")  # o banco do cartão recebeu: só existe na fatura
RE_ENTROU = re.compile(r"recebid|recebimento|credito|salario|rendimento|deposito|estorno|provento|resgate")


def _chato(t):
    """Minúsculas, sem acento nem sinais: para comparar."""
    t = unicodedata.normalize("NFD", str(t or "").lower())
    return re.sub(r"\s+", " ", re.sub(r"[^a-z0-9/$.,()-]+", " ", "".join(c for c in t if not unicodedata.combining(c)))).strip()


def _texto(dados):
    if dados[:2] in (b"\xff\xfe", b"\xfe\xff"):
        return dados.decode("utf-16", "replace")
    try:
        return dados.decode("utf-8-sig")
    except UnicodeDecodeError:
        return dados.decode("cp1252", "replace")


def _nome(t):
    return re.sub(r"\s+", " ", html.unescape(str(t or ""))).strip(" \t;-–")[:80].strip()


def _data(t):
    """AAAA-MM-DD de 20261215…, 2026-12-15, 15/12/2026, 15-12-26 ou 15.12.2026; "" se não é uma data que existe."""
    t = str(t or "").strip()
    m = re.match(r"(\d{4})[-/.]?(\d{2})[-/.]?(\d{2})(?!\d{1}$)", t)
    if m:
        a, me, d = m.groups()
    else:
        m = re.match(r"(\d{1,2})[-/.](\d{1,2})[-/.](\d{4}|\d{2})\b", t)
        if not m:
            return ""
        d, me, a = m.groups()
    a = int(a) + (2000 if len(a) == 2 else 0)
    try:
        return date(a, int(me), int(d)).isoformat() if 1990 <= a <= 2100 else ""
    except ValueError:
        return ""


def _eh_numero(t):
    return bool(re.fullmatch(r"[-+−(]?\s*(r\$)?\s*[-+−]?\s*\d[\d.,\s]*\)?\s*[-+dc]?", str(t or "").strip().lower()))


def _virgula(textos):
    """O arquivo escreve os centavos com vírgula? O último sinal de um valor com centavos decide; sem nenhum, o jeito daqui."""
    v = Counter(m[1] for t in textos if (m := re.search(r"([.,])\d{1,2}\D*$", str(t or "").strip())))
    return v[","] >= v["."]


def _valor(t, virgula):
    """1.234,56 · -1234.56 · R$ 45,90 · 45,90- · (45,90) · 45,90 D → o número com o sinal; None se não é um valor."""
    t = str(t or "").strip().lower().replace("−", "-")
    if not _eh_numero(t):
        return None
    negativo = "-" in t or t.startswith("(") or t.endswith("d")
    n = re.sub(r"[^\d.,]", "", t)
    n = n.replace(".", "").replace(",", ".") if virgula else n.replace(",", "")
    if n.count(".") > 1:  # 1.234.567 num arquivo sem centavos
        n = n.replace(".", "")
    return round(float(n) * (-1 if negativo else 1), 2)


# ------------------------------------------------------------------ OFX
def _marca(bloco, nome):
    m = re.search(rf"<{nome}>([^<\r\n]*)", bloco, re.I)
    return m[1].strip() if m else ""


def _ofx(t):
    itens = []
    for bloco in re.split(r"<STMTTRN>", t, flags=re.I)[1:]:
        bloco = re.split(r"</STMTTRN>|</BANKTRANLIST>", bloco, flags=re.I)[0]
        n, memo = _nome(_marca(bloco, "NAME")), _nome(_marca(bloco, "MEMO"))
        if _chato(n) in _chato(memo):
            n = memo
        elif _chato(memo) not in _chato(n):
            n = _nome(f"{n} - {memo}")
        itens.append({"data": _data(_marca(bloco, "DTPOSTED")), "valor": _marca(bloco, "TRNAMT"), "nome": n, "id": _marca(bloco, "FITID")[:80],
                      "tipo": _marca(bloco, "TRNTYPE").upper(), "parcela": ""})
    virgula = _virgula([x["valor"] for x in itens])
    for x in itens:
        x["valor"] = _valor(x["valor"], virgula)
    # o banco que manda tudo sem o sinal: quem diz é o tipo
    if itens and not any((x["valor"] or 0) < 0 for x in itens):
        for x in itens:
            if x["valor"] and x["tipo"] in ("DEBIT", "PAYMENT", "CHECK", "FEE", "SRVCHG", "ATM", "POS", "DIRECTDEBIT", "REPEATPMT", "CASH"):
                x["valor"] = -x["valor"]
    cod = re.sub(r"\D", "", _marca(t, "BANKID")).lstrip("0")  # 341, 0341 ou 001
    return {"formato": "ofx", "banco": _nome(_marca(t, "ORG")), "banco_codigo": cod.zfill(3) if 0 < len(cod) < 4 else "", "cartao": bool(re.search(r"<CCSTMTRS>", t, re.I)), "itens": itens}


# ------------------------------------------------------------------ CSV
# o que cada coluna é, pelo nome (sem acento); a ordem é a da preferência
COLUNAS = {
    "data": r"(data|date|dt)( (do |da |de )?(lancamento|movimento|movimentacao|mov|transacao|compra|operacao|pagamento))?|release date|data( e |/)hora",
    "entrada": r"(valor )?(de )?(credito|entrada|recebimento)s?( ?\(?r\$\)?)?",
    "saida": r"(valor )?(de )?(debito|saida|gasto)s?( ?\(?r\$\)?)?",
    "valor": r"(valor|amount|value|quantia|montante|transaction net amount)( (da |do |de )?(transacao|lancamento|compra|movimento|operacao))?( (em )?\(?(em )?(r\$|brl|reais)\)?)?",
    "nome": r"descricao|description|title|titulo|historico|estabelecimento|lancamentos?|detalhes?|memo|nome|favorecido|origem ?/ ?destino|transaction type|descricao (do |da )?\w+",
    "id": r"identificador|id|fitid|reference id|(id|codigo) (da |do |de )?(transacao|operacao)",
    "parcela": r"parcelas?",
    "sinal": r"d/c|c/d|natureza|tipo|(tipo|natureza) (do |da |de )?(lancamento|transacao|movimento|operacao)|deb(ito)?[ /]cred(ito)?|cred(ito)?[ /]deb(ito)?",
}


def _colunas(linha):
    """{o que é: o número da coluna} do cabeçalho; a descrição pode estar em mais de uma."""
    out = {"nome": []}
    for i, c in enumerate(linha):
        c = _chato(str(c).replace("_", " ")).strip(" .")
        for o_que, regra in COLUNAS.items():
            if not re.fullmatch(regra, c):
                continue
            if o_que == "nome":
                out["nome"].append(i)
            else:
                out.setdefault(o_que, i)
            break
    return out if "data" in out and ("valor" in out or "entrada" in out or "saida" in out) else None


def _sem_cabecalho(linhas):
    """O arquivo que só traz os lançamentos: a coluna das datas, a do valor (a primeira de números) e a do texto mais longo."""
    boas = [x for x in linhas if any(_data(c) for c in x)]
    if not boas or len(boas) < 0.8 * len(linhas):
        return None
    largura = Counter(map(len, boas)).most_common(1)[0][0]
    boas = [x for x in boas if len(x) == largura]
    datas = [i for i in range(largura) if all(_data(x[i]) for x in boas)]
    nums = [i for i in range(largura) if i not in datas and all(_eh_numero(x[i]) for x in boas)]
    com_centavos = [i for i in nums if any(re.search(r"[.,]\d\d\D*$", x[i]) for x in boas)] or nums
    textos = [i for i in range(largura) if i not in datas and i not in nums]
    if not datas or not com_centavos or not textos:
        return None
    return {"data": datas[0], "valor": com_centavos[0], "nome": [max(textos, key=lambda i: sum(len(x[i]) for x in boas))]}


def _linhas(t):
    """As linhas do CSV, com o separador que dá mais colunas, sempre o mesmo número delas."""
    melhor = (0, [])
    for sep in (";", ",", "\t", "|"):
        try:
            ls = [x for x in csv.reader(io.StringIO(t, newline=""), delimiter=sep) if any(c.strip() for c in x)]
        except csv.Error:
            continue
        cols = Counter(len(x) for x in ls if len(x) > 1)
        quantas = max((n * q for n, q in cols.items()), default=0)
        # com o cabeçalho achado, vale mais do que qualquer conta (a vírgula dos centavos também separa)
        nota = (1 if any(_colunas(x) for x in ls[:40]) else 0, quantas)
        if ls and nota > (melhor[0] or (0, 0)):
            melhor = (nota, ls)
    return melhor[1]


def _sinal(t):
    """-1 (saiu), 1 (entrou) ou 0 (não diz), da coluna do tipo."""
    t = _chato(t)
    if re.fullmatch(r"d|deb|debito|saida|despesa|pagamento|pix enviado|transferencia enviada", t):
        return -1
    return 1 if re.fullmatch(r"c|cred|credito|entrada|receita|recebimento|pix recebido|transferencia recebida", t) else 0


def _compra_sem_sinal(itens, cartao):
    """A fatura em que a compra vem sem o sinal e o pagamento, com o de menos: na conta, é o contrário."""
    menos = [_chato(x["nome"]) for x in itens if x["valor"] < 0]
    mais = [_chato(x["nome"]) for x in itens if x["valor"] > 0]
    if not menos:
        return cartao or not all(RE_ENTROU.search(n) for n in mais)
    return any(map(RE_RECEBIDO.match, menos)) or cartao and (len(menos) < len(mais) or all(map(RE_PAGOU.match, menos)))


def _csv(t):
    linhas = _linhas(t)
    col, corpo = None, []
    for i, x in enumerate(linhas[:40]):
        col = _colunas(x)
        if col:
            corpo = linhas[i + 1:]
            alto = _chato(" ".join(x) + " " + " ".join(" ".join(y) for y in linhas[:i]))
            break
    if not col:
        col, corpo, alto = _sem_cabecalho(linhas), linhas, ""
    if not col:
        raise ValueError(NAO_ACHEI)

    def cel(x, o_que):
        return x[col[o_que]].strip() if o_que in col and col[o_que] < len(x) else ""
    virgula = _virgula([cel(x, k) for x in corpo for k in ("valor", "entrada", "saida")])
    itens, com_sinal = [], False
    for x in corpo:
        nome = _nome(" - ".join(dict.fromkeys(_nome(x[i]) for i in col["nome"] if i < len(x) and x[i].strip())))
        dia = _data(cel(x, "data"))
        if not dia:
            # a linha de baixo, só com o resto do nome (o banco quebra o nome comprido em duas)
            if itens and nome and not any(_eh_numero(c) for c in x) and not cel(x, "data") and not RE_SALDO.fullmatch(_chato(nome)):
                itens[-1]["nome"] = _nome(itens[-1]["nome"] + " " + nome)
            continue
        v = _valor(cel(x, "valor"), virgula)
        if v is None:
            entrou, saiu = _valor(cel(x, "entrada"), virgula) or 0, _valor(cel(x, "saida"), virgula) or 0
            v, com_sinal = round(abs(entrou) - abs(saiu), 2), com_sinal or "entrada" in col or "saida" in col
        elif "sinal" in col and _sinal(cel(x, "sinal")):
            v, com_sinal = abs(v) * _sinal(cel(x, "sinal")), True
        itens.append({"data": dia, "valor": v, "nome": nome, "id": cel(x, "id")[:80], "parcela": cel(x, "parcela")})
    soma = [x for x in itens if x["valor"] and not RE_SALDO.fullmatch(_chato(x["nome"]))]
    cartao = bool(RE_CARTAO.search(alto)) or "parcela" in col or {"title", "amount"} <= set(alto.split())
    if soma and not com_sinal and _compra_sem_sinal(soma, cartao):
        cartao = cartao or any(x["valor"] < 0 for x in soma)
        for x in itens:
            x["valor"] = -(x["valor"] or 0)
    return {"formato": "csv", "banco": "", "banco_codigo": "", "cartao": cartao, "itens": itens}


# ------------------------------------------------------------------ os dois
def ler(dados):
    """Lê o arquivo; ValueError diz o que fazer quando não dá."""
    dados = bytes(dados or b"")
    if len(dados) > MAX_BYTES:
        raise ValueError("O arquivo é grande demais. Baixe um período menor.")
    if dados[:4] == b"PK\x03\x04" or dados[:4] == b"\xd0\xcf\x11\xe0":
        raise ValueError("Esse arquivo é uma planilha do Excel. No site do banco, escolha OFX ou CSV.")
    if dados[:5] == b"%PDF-":
        raise ValueError("Esse arquivo é um PDF. No site do banco, escolha OFX ou CSV.")
    t = _texto(dados)
    if not t.strip("\ufeff\x00 \r\n\t"):
        raise ValueError("O arquivo está vazio.")
    if re.search(r"<OFX>", t, re.I):
        lido = _ofx(t)
    elif "\x00" in t or re.match(r"\s*<(!doctype|html|table|\?xml)", t, re.I):
        raise ValueError(NAO_ACHEI)
    else:
        lido = _csv(t)
    itens = [x for x in lido["itens"] if x["data"] and x["valor"] and not RE_SALDO.fullmatch(_chato(x["nome"]))]
    if not itens:
        raise ValueError("Não há nenhum lançamento nesse arquivo.")
    if len(itens) > MAX_ITENS:
        raise ValueError(f"O arquivo tem mais de {MAX_ITENS} lançamentos. Baixe um período menor.")
    vezes = Counter(x["id"] for x in itens)
    out = []
    for x in itens:
        m = RE_PARCELA.search(x["nome"]) or re.fullmatch(r"\D{0,12}(\d{1,3})\s*(?:/|de)\s*(\d{1,3})\s*", x["parcela"], re.I)
        pa, pt = (int(m[1]), int(m[2])) if m else (0, 0)
        certa = 0 < pa <= pt and 1 < pt <= 120
        nome = _nome(re.sub(r"\s*[-–(]?\s*" + RE_PARCELA.pattern + r"\)?", "", x["nome"], flags=re.I)) if certa else x["nome"]
        out.append({"data": x["data"], "nome": nome or x["nome"], "valor": x["valor"], "id": x["id"] if vezes[x["id"]] == 1 else "",
                    "parcela_atual": pa if certa else 0, "parcelas_total": pt if certa else 0})
    return dict(lido, itens=out)


def para_conferir(lido, hoje=None):
    """As linhas do jeito que a leitura por IA devolve (ia_limpar_caixa), com o `id_banco` a mais. O que o banco já mostra e ainda vai
    cair (a data depois de hoje) fica pendente."""
    saida, hoje = [], (hoje or date.today()).isoformat()
    for x in lido["itens"]:
        tipo = "receita" if x["valor"] > 0 else "despesa"
        it = {"tipo": tipo, "descricao": x["nome"] or ("Recebimento" if tipo == "receita" else "Gasto"), "valor": abs(x["valor"]), "data": x["data"],
              "categoria": "", "parcela_atual": x["parcela_atual"], "parcelas_total": x["parcelas_total"], "cartao": lido["cartao"], "banco": lido["banco"],
              "situacao": "pendente" if x["data"] > hoje else "feito", "confianca": "alta", "id_banco": x["id"]}
        if lido["cartao"] and tipo == "receita" and RE_PAGOU.match(_chato(x["nome"])):
            it["pagamento_fatura"] = True  # o pagamento da própria fatura: a tela deixa desmarcado, no fim
        saida.append(it)
    return saida
