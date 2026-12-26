"""1.205.0 (GE-N02): a compra do cartão pelo aviso do banco no celular.

O app Home Assistant do Android conta à casa o último aviso de cada aplicativo escolhido (o sensor Última notificação); o server.py
fica escutando esses sensores (a emails.Escuta) e a compra aprovada entra em Conferir lançamentos. Daqui sai só o que se lança
(a loja, o valor, o banco, as parcelas): o texto do aviso não se guarda. Nada passa pela IA. Só biblioteca padrão.
"""
import re
import unicodedata
from datetime import datetime

# a entidade tem o nome na língua do celular; no registro do Home Assistant, o unique_id termina sempre assim
UNICO = "last_notification"
SENSOR = re.compile(r"sensor\.([a-z0-9_]+)_(?:last_notification|ultima_notificacao)")
# um pedaço do nome do aplicativo -> o banco, como na lista dos bancos comuns da tela
PACOTES = (("nu.production", "Nubank"), ("itau", "Itaú"), ("bradesco", "Bradesco"), ("santander", "Santander"), ("com.bb.", "Banco do Brasil"),
           ("caixa", "Caixa"), ("intermedium", "Inter"), ("c6bank", "C6 Bank"), ("btg", "BTG Pactual"), ("sicredi", "Sicredi"),
           ("sicoob", "Sicoob"), ("mercadopago", "Mercado Pago"), ("picpay", "PicPay"), ("banrisul", "Banrisul"), ("safra", "Safra"),
           ("viacredi", "Viacredi"), ("ailos", "Viacredi"), (".xp.", "XP"), (".rico", "Rico"))
VALOR = r"(?:\d{1,3}(?:\.\d{3})+|\d+),\d{2}"
DINHEIRO = re.compile(r"R\$?S?\s*(" + VALOR + ")", re.I)
COMPRA = re.compile(r"\bcompra\b|\bvoce (?:pagou|gastou)\b|\bpagamento aprovado\b")
FEITA = re.compile(r"\baprovad|\bautorizad|\brealizad|\befetuad|\bcompra (?:de|no|na|com|em)\b|\bvoce (?:fez|pagou|gastou)\b")
# a compra que não valeu, a devolvida, a propaganda e a conta que vence não são uma compra nova
NAO = re.compile(r"negad|recusad|cancelad|estorn|devolvid|reembols|\bnao (?:foi |ser )?(?:aprovad|autorizad|realizad|conclu|pag)|\bboleto\b|\bvence (?:hoje|amanha|em|dia)\b|"
                 r"\baproveite|\bofertas?\b|\bpromoc|\bcupom|\bganhe|\bcompre\b|\bsem juros em\b|\bagendad|\bcodigo\b|\btoken\b|\bconfirme\b")
SEM_LOJA = r"(?!\d|cr[eé]dito\b|d[eé]bito\b|cart[aã]o\b|seu\b|sua\b|valor\b|dia\b|parcela|at[eé]\b|ou\b|n[oa]\b|em\b|com\b|§)"
FIM_LOJA = (r"(?=\s*(?:[,;|(]|\.(?:\s|$)|$|\s-\s|§|·)|\s+(?:para o|com o|no seu|no|pelo|foi|aprovad\w*|autorizad\w*|valor|no valor|em \d|final|dia|às|as|via)\b)")
LOJAS = tuple(re.compile(p, re.I) for p in (
    r"\b(?:em|na loja|no estabelecimento|estabelecimento:?)\s+" + SEM_LOJA + r"(\S.*?)" + FIM_LOJA,
    r"final\s*\d{4}\s*[-–:]\s*" + SEM_LOJA + r"([^\d\s].*?)(?=\s+valor\b|\s*§|\s*[,;]|$)",
    r"\baprovad[ao]\s*[:.-]?\s+" + SEM_LOJA + r"([^\d\s·].*?)(?=\s*§|\s+valor\b)",
    r"§\s*[-–,.]?\s*" + SEM_LOJA + r"([^\d\s,.·].*?)" + FIM_LOJA,
    r"\b(?:no|na|a|para)\s+" + SEM_LOJA + r"(\S.*?)" + FIM_LOJA))
PARCELAS = re.compile(r"\b(\d{1,2})\s?(?:x|vezes|parcelas)\b", re.I)
MINUSCULAS = {"de", "da", "do", "das", "dos", "e"}


def chato(t):
    return "".join(c for c in unicodedata.normalize("NFD", str(t or "")) if unicodedata.category(c) != "Mn").lower()


def _numero(t):
    return float(t.replace(".", "").replace(",", "."))


def nome_loja(t):
    """PADARIA LUME LTDA 012 -> Padaria Lume Ltda 012: o nome todo em maiúsculas fica com jeito de nome."""
    t = re.sub(r"\s+", " ", str(t or "")).strip(" .,;:-–*\"'·")
    if t and t == t.upper():
        t = " ".join(p.lower() if k and p.lower() in MINUSCULAS else p.capitalize() for k, p in enumerate(t.split(" ")))
    return t[:60].strip()


def banco_do_aviso(pacote, texto, bancos=()):
    """O banco do aviso: um dos da casa que está no nome do aplicativo, um dos comuns, ou um dos da casa dito no texto (o SMS)."""
    p, t = chato(pacote), chato(texto)
    meu = [(str(b or ""), re.sub(r"[^a-z0-9]", "", chato(b))) for b in bancos]
    return (next((b for b, c in meu if len(c) > 3 and c in re.sub(r"[^a-z0-9]", "", p)), "") or next((n for k, n in PACOTES if k in p), "")
            or next((b for b, c in meu if len(c) > 2 and re.search(r"\b" + re.escape(chato(b).strip()) + r"\b", t)), ""))


def ler(titulo, texto):
    """{loja, valor, cartao, parcelas_total} de um aviso de compra aprovada, ou None (outro assunto, ou uma compra que não valeu)."""
    tudo = re.sub(r"\s+", " ", f"{titulo or ''} · {texto or ''}").strip()[:600]
    c = chato(tudo)
    if not COMPRA.search(c) or not FEITA.search(c) or NAO.search(c):
        return None
    # o primeiro valor que não é o limite nem o saldo que sobrou
    achados = [m for m in DINHEIRO.finditer(tudo) if not re.search(r"(?:limite|saldo|disponivel)[^.;·]{0,25}$", chato(tudo[:m.start()]))]
    if not achados:
        return None  # em outra moeda, o valor em reais só vem na fatura
    m = achados[0]
    valor, vezes = _numero(m.group(1)), 0
    p = next((x for x in PARCELAS.finditer(tudo) if 2 <= int(x.group(1)) <= 48), None)
    if p:
        vezes = int(p.group(1))
        if not re.search(r"\bde\s*$", tudo[p.end():m.start()], re.I) or p.end() > m.start():  # «3x de R$ 40,00» já é o valor de cada uma
            valor = round(valor / vezes, 2)
    # a loja: sem os valores, as datas, as horas e as parcelas no meio do caminho
    t = DINHEIRO.sub(" § ", tudo)
    t = re.sub(r"\b\d{1,2}/\d{1,2}(?:/\d{2,4})?\b|(?:\b[àa]s\s+)?\b\d{1,2}(?::|h)\d{2}(?::\d{2})?h?\b", " ", t, flags=re.I)
    t = re.sub(r"\bem\s+\d{1,2}\s?(?:x|vezes|parcelas)\b|\b\d{1,2}\s?x de\b|\bno valor de\s+§|\bvalor de\s+§|\bvalor:?\s+§", " § ", t, flags=re.I)
    t = re.sub(r"\b(em|dia)\s*(?=[,.;]|\bem\b|\b[àa]s\b|§)", " ", re.sub(r"\s+", " ", t), flags=re.I)
    t = re.sub(r"\s+", " ", t)
    loja = ""
    for r in LOJAS:
        achou = [nome_loja(x) for x in r.findall(t)]
        loja = next((x for x in achou if len(x) > 1 and not re.fullmatch(r"(?:compra|cartao|credito|debito|conta|aprovada?|§|\s)+", chato(x))), "")
        if loja:
            break
    loja = nome_loja(loja.replace("§", " "))
    if not valor > 0:
        return None
    debito = re.search(r"\bdebito\b", c) or (not re.search(r"\bcredito\b|\bcartao\b", c) and re.search(r"\bvoce pagou\b|\bpagamento aprovado\b", c))
    return {"loja": loja, "valor": valor, "cartao": not debito, "parcelas_total": vezes}


def quando(estado):
    """A hora do aviso (post_time, em milissegundos) ou a da mudança do sensor, na hora da casa."""
    try:
        return datetime.fromtimestamp(int((estado.get("attributes") or {}).get("post_time")) / 1000)
    except (TypeError, ValueError, OverflowError, OSError):
        pass
    try:
        return datetime.fromisoformat(str(estado.get("last_changed") or "")).astimezone().replace(tzinfo=None)
    except ValueError:
        return None


def do_sensor(estado, bancos=()):
    """O lançamento para conferir (como o da leitura por IA) do estado de um sensor Última notificação, ou None."""
    a = (estado or {}).get("attributes")
    if not isinstance(a, dict):
        return None
    titulo, texto, pacote = a.get("android.title"), a.get("android.text") or estado.get("state"), str(a.get("package") or "")
    c, q = ler(titulo, texto), quando(estado)
    if not c or not q:
        return None
    return {"tipo": "despesa", "descricao": c["loja"] or "Compra no cartão", "valor": c["valor"], "data": q.date().isoformat(), "categoria": "",
            "parcela_atual": 1 if c["parcelas_total"] else 0, "parcelas_total": c["parcelas_total"], "cartao": c["cartao"],
            "banco": banco_do_aviso(pacote, f"{titulo or ''} {texto or ''}", bancos), "situacao": "feito", "confianca": "alta"}


def celulares(registro, dispositivos, estados):
    """Os celulares com o sensor: [{"ent", "nome", "aparelho"}], pelo registro do Home Assistant e, sem ele, pelo nome da entidade."""
    nomes = {x.get("id"): x.get("name_by_user") or x.get("name") or "" for x in dispositivos or [] if isinstance(x, dict)}
    fabrica = {x.get("id"): x.get("name") or "" for x in dispositivos or [] if isinstance(x, dict)}
    out = {}
    for e in registro or []:
        ent = str((e or {}).get("entity_id") or "") if isinstance(e, dict) else ""
        if ent.startswith("sensor.") and e.get("platform") == "mobile_app" and str(e.get("unique_id") or "").endswith(UNICO) and not e.get("disabled_by"):
            nome = nomes.get(e.get("device_id")) or ent[7:].replace("_", " ")
            out[ent] = {"ent": ent, "nome": nome, "aparelho": fabrica.get(e.get("device_id")) or nome}
    for s in estados or []:
        m = SENSOR.fullmatch(str((s or {}).get("entity_id") or "")) if isinstance(s, dict) else None
        if m and m.group(0) not in out:
            nome = m.group(1).replace("_", " ").capitalize()
            out[m.group(0)] = {"ent": m.group(0), "nome": nome, "aparelho": nome}
    return sorted(out.values(), key=lambda x: (chato(x["nome"]), x["ent"]))
