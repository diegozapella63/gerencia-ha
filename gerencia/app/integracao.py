"""Conexão com outros apps do mesmo Home Assistant (hoje, o CronologIA).

O GerencIA grava em /share/gerencia/integracao.json o endereço dele na rede interna dos apps
e uma chave. Outro app com a pasta share lê o arquivo e chama /api/integracao/* com o
cabeçalho Authorization: Bearer <chave>. Quem já lê a pasta share também lê os backups do
GerencIA que ficam lá, então a chave não abre nada que já não estivesse aberto.

Rotas:
  GET  /api/integracao/contas?de=AAAA-MM-DD&ate=AAAA-MM-DD   contas a pagar (e pagas) no período, os avisos do Início
                                                             (avisos), o endereço do app no Home Assistant (painel) e o
                                                             que o repete da nova aceita (repete)
  POST /api/integracao/pagar     {id, valor?, data?}          dá baixa, como o "Paguei" do app; um aporte soma no investimento.
                                                             data: o dia em que a conta foi paga (AAAA-MM-DD, de hoje até 60
                                                             dias atrás; sem ela, hoje); o integracao.json diz paga_com_data
  POST /api/integracao/desfazer  {id}                         volta para "a pagar" e tira do investimento o que o aporte somou
  POST /api/integracao/nova      {descricao, valor, vencimento, repete: nao|mensal|anual|meses, cada?, categoria?}
                                 cada: com o repete meses, de quantos em quantos meses (2 a 120; 24 = a cada 2 anos)
"""
import hmac
import json
import math
import os
import re
import secrets
import socket
import time
from datetime import date, datetime, timedelta

import boleto
import calc

MAX_DIAS = 400
PAGO_DIAS = 60  # 1.199.0: até quantos dias atrás vai a data do pagar


def uid():
    return secrets.token_hex(4) + format(int(time.time() * 1000) % (36 ** 4), "x")


def add_ym(ym, k):
    a, m = int(ym[:4]), int(ym[5:7]) + k
    a += (m - 1) // 12
    m = (m - 1) % 12 + 1
    return f"{a:04d}-{m:02d}"


# ---------------------------------------------------------------- chave e arquivo

class Conexao:
    """Uma conexão com outros apps: a chave (em /data) e o arquivo na pasta share que o outro app lê (url, ip_url,
    chave). nome separa as conexões (integracao: o CronologIA; correria: o CorrerIA, o contato no WhatsApp), cada uma
    com a sua chave; extra vai junto no arquivo."""

    def __init__(self, data_dir, share_dir, porta, versao, log, nome="integracao", extra=None):
        self.arq_chave = os.path.join(data_dir, f"{nome}.key")
        self.arq_share = os.path.join(share_dir, f"{nome}.json")
        self.porta = porta
        self.versao = versao
        self.log = log
        self.extra = extra or {}
        self.ultimo = None  # {"app": "CronologIA", "em": "..."}
        self._chave = None

    def chave(self):
        if self._chave:
            return self._chave
        try:
            with open(self.arq_chave, encoding="utf-8") as f:
                self._chave = f.read().strip()
        except OSError:
            self._chave = ""
        if len(self._chave) < 32:
            self._chave = secrets.token_urlsafe(32)
            os.makedirs(os.path.dirname(self.arq_chave), exist_ok=True)
            with open(self.arq_chave, "w", encoding="utf-8") as f:
                f.write(self._chave)
            os.chmod(self.arq_chave, 0o600)
        return self._chave

    def endereco(self):
        url = os.environ.get("GERENCIA_URL_INTERNA")
        if url:
            return url.rstrip("/"), None
        host = socket.gethostname()
        try:
            ip = socket.gethostbyname(host)
        except OSError:
            ip = None
        return f"http://{host}:{self.porta}", ip

    def publicar(self, ligado=True, extra=None):
        """Grava (ou apaga, se desligado) o arquivo que os outros apps leem. extra: campos a mais nesta gravação."""
        try:
            if not ligado:
                if os.path.exists(self.arq_share):
                    os.remove(self.arq_share)
                return
            url, ip = self.endereco()
            corpo = {"app": "gerencia", **self.extra, **(extra or {}), "versao": self.versao, "url": url,
                     "ip_url": f"http://{ip}:{self.porta}" if ip else None,
                     # no integracao.json, a hora com o fuso (igual em todos os apps da família); no correria.json, como no contrato dele
                     "chave": self.chave(), "gravado_em": (datetime.now().astimezone() if self.arq_share.endswith("integracao.json") else datetime.now()).isoformat(timespec="seconds")}
            os.makedirs(os.path.dirname(self.arq_share), exist_ok=True)
            tmp = self.arq_share + ".tmp"
            with open(tmp, "w", encoding="utf-8") as f:
                json.dump(corpo, f, ensure_ascii=False, indent=1)
            os.chmod(tmp, 0o600)
            os.replace(tmp, self.arq_share)
        except OSError as e:
            self.log("Conexão com outros apps: não consegui gravar", self.arq_share, e)

    def autorizado(self, headers, marcar=True):
        h = headers.get("Authorization") or ""
        if not h.startswith("Bearer "):
            return False
        ok = hmac.compare_digest(h[7:].strip().encode(), self.chave().encode())
        if ok and marcar:
            self.ultimo = {"app": (headers.get("X-App") or "outro app")[:40],
                           "em": datetime.now().isoformat(timespec="seconds")}
        return ok


# ---------------------------------------------------------------- contas

def _nome_categoria(d, cid):
    for c in d.get("categorias", []):
        if c.get("id") == cid:
            return c.get("nome", "")
    return ""


def _ocorrencias(d, ym_ini, ym_fim):
    """Lançamentos e fixos (ainda não lançados) cuja data do caixa cai entre os dois meses."""
    contas = calc.mapa_contas(d)
    out = []
    for l in d.get("lancamentos", []):
        if l.get("pulado"):
            continue
        dc = calc.data_caixa(l, contas, d)
        if dc and ym_ini <= dc.isoformat()[:7] <= ym_fim:
            out.append(dict(l, dc=dc.isoformat()))
    feitos = {(l.get("recorrencia"), l.get("competencia")) for l in d.get("lancamentos", []) if l.get("recorrencia")}
    ym = add_ym(ym_ini, -2)  # o cartão empurra a saída até dois meses para frente
    while ym <= add_ym(ym_fim, 1):  # 1.152.0: e o fim de semana pode trazer o fixo do mês seguinte (a sexta antes)
        a, m = int(ym[:4]), int(ym[5:7])
        for r in d.get("recorrencias", []):
            if not r.get("id") or not calc.ativa_em(r, ym) or (r["id"], ym) in feitos:
                continue
            o = dict(r, id=f"v:{r['id']}:{ym}", virtual=True, recorrencia=r["id"], competencia=ym,
                     data=calc.data_fixo(r, a, m).isoformat(), pago=False)
            for k in ("inicio", "fim", "dia", "fds"):
                o.pop(k, None)
            dc = calc.data_caixa(o, contas, d)
            if dc and ym_ini <= dc.isoformat()[:7] <= ym_fim:
                out.append(dict(o, dc=dc.isoformat()))
        ym = add_ym(ym, 1)
    return out


def _e_conta(l):
    # o aporte é um tipo de conta a pagar (o compromisso de aplicar): entra como as outras
    return (l.get("tipo") != "receita" and not l.get("ajuste") and not l.get("desconto")
            and not l.get("vinculo"))


def _codigo(l):
    """1.204.0 (GE-N01): o código do boleto ou do Pix da conta que falta pagar, para o CronologIA copiar, e o que conferir antes."""
    if l.get("pago") or not l.get("codigo"):
        return {}
    aviso = boleto.conferir(l)
    return {"codigo": l["codigo"], **({"codigo_aviso": aviso} if aviso else {})}


def _faturas_e_contas(d, lista):
    contas = calc.mapa_contas(d)
    faturas, avulsas = {}, []
    for l in lista:
        c = contas.get(l.get("conta")) if l.get("cartao") else None
        if c and c.get("cartao"):
            k = f"f:{l['conta']}|{l['dc']}"
            f = faturas.setdefault(k, {"id": k, "tipo": "fatura", "descricao": "Fatura " + calc.nome_conta(c),
                                       "valor": 0.0, "vencimento": l["dc"], "pago": True, "itens": 0,
                                       "categoria": "", "conta": calc.nome_conta(c), "_itens": []})
            f["valor"] += (-1 if l.get("tipo") == "receita" else 1) * calc.num(l.get("valor"))
            f["itens"] += 1
            f["_itens"].append(l)
            if not l.get("pago"):
                f["pago"] = False
            continue
        if not _e_conta(l):
            continue
        # o fixo do mês tem sempre o mesmo id, lançado ou não: "v:<fixo>:<mês>"
        fixo = l.get("recorrencia") and l.get("competencia")
        avulsas.append({"id": f"v:{l['recorrencia']}:{l['competencia']}" if fixo else l["id"],
                        "tipo": "fixo" if l.get("recorrencia") else "conta",
                        "descricao": l.get("descricao") or "Conta", "valor": round(calc.num(l.get("valor")), 2),
                        "vencimento": l["dc"], "pago": bool(l.get("pago")),
                        "categoria": _nome_categoria(d, l.get("categoria")),
                        "conta": calc.nome_conta(contas.get(l.get("conta"))), **_codigo(l)})
    for f in faturas.values():
        f["valor"] = round(f["valor"], 2)
    return list(faturas.values()), avulsas


def listar(d, de, ate, hoje=None):
    hoje = hoje or date.today()
    if (ate - de).days > MAX_DIAS or ate < de:
        raise ValueError("Período inválido.")
    limite_atraso = hoje - timedelta(days=62)
    ini = min(de, limite_atraso)
    faturas, avulsas = _faturas_e_contas(d, _ocorrencias(d, ini.isoformat()[:7], ate.isoformat()[:7]))
    out = []
    for c in faturas + avulsas:
        c.pop("_itens", None)
        if c["tipo"] == "fatura" and c["valor"] <= 0:  # 1.192.0: só com estorno, é um crédito: nada a pagar
            continue
        v = date.fromisoformat(c["vencimento"])
        atrasada = not c["pago"] and v < hoje
        if de <= v <= ate or (atrasada and v >= limite_atraso):
            c["atrasada"] = atrasada
            out.append(c)
    out.sort(key=lambda c: (c["vencimento"], c["descricao"]))
    # 1.93.1: com a cor, para o Adicionar › Conta do CronologIA mostrar as categorias em botões, na cor de cada uma
    categorias = [{"id": c.get("id"), "nome": c.get("nome", ""), **({"cor": c["cor"]} if c.get("cor") else {})} for c in d.get("categorias", [])
                  if c.get("tipo", "despesa") == "despesa"]
    # 1.192.0: o que o repete da nova aceita, para o CronologIA só oferecer o Outro quando este GerencIA entende (1.202.0: e o no_mes)
    return {"hoje": hoje.isoformat(), "contas": out, "categorias": categorias, "repete": list(calc.REPETE), "no_mes": list(NO_MES)}


# ---------------------------------------------------------------- avisos
# Os avisos do Início (avisosEmail, os dos investimentos, avisoIndices e avisosBeneficios no app.js), para o Agora do
# CronologIA. As contas atrasadas e as que vencem logo ficam de fora: lá elas já estão em Contas a pagar.
def _plural(n, um, varios):
    return f"{n} {um if n == 1 else varios}"


def _dd_mm(d):
    return f"{d.day:02d}/{d.month:02d}"


def _qtd_beneficio(b, v):
    if b.get("tipo") == "saldo":
        txt = calc.fmt_num(v, 2)
        return f"{ {'USD': 'US$'}.get(b.get('moeda'), 'R$') } {txt[:-3] if txt.endswith(',00') else txt}"
    return calc.fmt_num(v, 0)


def _aviso_email(it):
    """Uma fatura (ou foto pelo WhatsApp) para conferir: como no avisosEmail."""
    estado, r = it.get("estado"), it.get("resultado") or {}
    lanc = calc.sem_pagamentos_fatura(r.get("lancamentos"))
    if estado == "lendo":
        resumo = "lendo com IA…"
    elif estado == "senha":
        resumo = "o PDF tem senha"
    elif estado == "erro":
        resumo = it.get("erro") or "não consegui ler"
    elif r.get("lancamentos"):
        resumo = _plural(len(lanc), "lançamento", "lançamentos")
    else:
        resumo = _plural(len(r.get("investimentos") or []), "investimento", "investimentos")
    total = sum((-1 if x.get("tipo") == "receita" else 1) * calc.num(x.get("valor")) for x in lanc) if estado == "conferir" else 0
    zap = it.get("origem") == "whatsapp"
    if it.get("origem") == "celular":
        return {"id": f"compra:{it.get('id')}", "tipo": "compra", "titulo": "Compras do cartão", "texto": f"Para conferir · {resumo}",
                "valor": round(total, 2) if total > 0 else None, "caminho": "/agora"}
    return {"id": f"email:{it.get('id')}", "tipo": "erro" if estado == "erro" else "senha" if estado == "senha" else "whatsapp" if zap else "email",
            "titulo": f"Enviado por {it.get('de')}" if zap else f"Fatura {it.get('de') or it.get('endereco')}",
            "texto": f"{'Pelo WhatsApp' if zap else 'Por e-mail'} · {resumo}", "valor": round(total, 2) if total > 0 else None,
            "caminho": "/agora"}


def avisos(d, emails_itens=(), hoje=None, promos=()):
    """[{id, tipo, titulo, texto, valor?, dias?, n?, caminho}]: tipo diz o ícone (email, whatsapp, senha, erro, venceu,
    vence, valores, indices, beneficio, beneficio_para) e caminho, onde o toque abre o GerencIA (/agora ou /beneficios).
    emails_itens: os e-mails e fotos pendentes que a tela mostra (o server.py filtra pelas opções); promos: as
    assinaturas em promoção dos últimos 7 dias (server.promos_recentes)."""
    hoje = hoje or date.today()
    out = [_aviso_email(it) for it in emails_itens]
    invs = [i for i in d.get("investimentos") or [] if isinstance(i, dict)]
    vencidos = [i for i in invs if (calc.parse_data(i.get("vencimento")) or hoje) < hoje]
    if vencidos:
        out.append({"id": "inv:vencidos", "tipo": "venceu", "caminho": "/agora",
                    "titulo": "Um investimento venceu" if len(vencidos) == 1 else f"{len(vencidos)} investimentos venceram",
                    "texto": ", ".join(str(i.get("nome") or "") for i in vencidos)})
    # 1.69.0: só no dia e na véspera (igual à Agora daqui); 1.192.0: todos os do dia, e não só o primeiro
    for dias in (0, 1):
        do_dia = [i for i in invs if calc.parse_data(i.get("vencimento")) == hoje + timedelta(days=dias)]
        if do_dia:
            out.append({"id": f"inv:vence:{dias}" if any(a["id"] == "inv:vence" for a in out) else "inv:vence", "tipo": "vence", "dias": dias,
                        "titulo": f"{'Vence' if len(do_dia) == 1 else 'Vencem'} {'amanhã' if dias else 'hoje'}", "caminho": "/agora",
                        "texto": f"{', '.join(str(i.get('nome') or '') for i in do_dia)} · decida para onde vai o dinheiro"})
    velhos = [i for i in invs if i.get("indexador") != "parado" and (hoje - (calc.parse_data(i.get("data_valor")) or hoje)).days > 60]
    if velhos:
        out.append({"id": "inv:valores", "tipo": "valores", "titulo": "Atualize os valores", "n": len(velhos), "caminho": "/agora",
                    "texto": (f"{velhos[0].get('nome') or ''} está" if len(velhos) == 1 else f"{len(velhos)} investimentos estão") + " sem atualizar há mais de 2 meses"})
    ind = d.get("indices") or {}
    em = calc.parse_data(str(ind.get("atualizado_em") or "")[:10]) if ind.get("fonte") == "bcb" and ind.get("auto") is not False else None
    if em and (hoje - em).days > 3:
        out.append({"id": "indices", "tipo": "indices", "titulo": "Índices sem atualizar", "caminho": "/agora",
                    "texto": f"{'O Banco Central não responde' if ind.get('erro') else 'Sem os do Banco Central'} desde {_dd_mm(em)}"})
    usar, parar, vencem = [], [], []
    for b in d.get("beneficios") or []:
        if not isinstance(b, dict):
            continue
        if b.get("tipo") == "milhas":  # 1.63.0: as milhas que vencem em até 60 dias
            v = calc.milhas_de(b, hoje)["vence"]
            if v and (date.fromisoformat(v["data"]) - hoje).days <= 60:
                vencem.append(f"{b.get('nome') or 'Milhas'}{' · ' + str(b['pessoa']) if b.get('pessoa') else ''}: "
                              f"{calc.fmt_num(v['qtd'], 0)} em {_dd_mm(date.fromisoformat(v['data']))}")
            continue
        c, o = calc.ciclo_beneficio(b, hoje), calc.origem_beneficio(b, d, hoje)
        if not o["ativa"] and b.get("origem"):
            parar.append(f"{b.get('nome')}: " + (f"o fixo {o['nome']} acabou" if o["tipo"] == "fixo" else "a conta saiu de Bancos"))
        elif (c["restante"] or 0) > 0 and not c["vencido"] and c["ate"] and (date.fromisoformat(c["ate"]) - hoje).days <= 30:
            usar.append(f"{b.get('nome')} ({_qtd_beneficio(b, c['restante'])}) até {_dd_mm(date.fromisoformat(c['ate']))}")
    if vencem:
        out.append({"id": "ben:milhas", "tipo": "beneficio", "caminho": "/beneficios", "texto": ", ".join(vencem),
                    "titulo": "Milhas que vencem" if len(vencem) == 1 else f"Milhas que vencem em {len(vencem)} programas"})
    if usar:
        out.append({"id": "ben:usar", "tipo": "beneficio", "caminho": "/beneficios", "texto": ", ".join(usar),
                    "titulo": "Benefício para usar" if len(usar) == 1 else f"{len(usar)} benefícios para usar"})
    if parar:
        out.append({"id": "ben:parar", "tipo": "beneficio_para", "caminho": "/beneficios", "texto": ", ".join(parar),
                    "titulo": "Benefício que vai parar" if len(parar) == 1 else f"{len(parar)} benefícios que vão parar"})
    if promos:  # 1.64.0
        nomes = list(dict.fromkeys(str(x.get("nome") or "") for x in promos))
        out.append({"id": "promocoes", "tipo": "beneficio", "caminho": "/beneficios", "texto": ", ".join(
                    f"{x.get('nome')}: {calc.fmt_brl(x['preco'])} por mês" + (f" por {x['meses']} {'mês' if x['meses'] == 1 else 'meses'}" if x.get("meses") else "")
                    for x in promos[:5]),
                    "titulo": "Assinatura em promoção" if len(nomes) == 1 else f"{len(nomes)} assinaturas em promoção"})
    return out


def _materializar(l, **extra):
    o = {"id": uid(), "tipo": l.get("tipo", "despesa"), "descricao": l.get("descricao", ""),
         "valor": calc.num(l.get("valor")), "categoria": l.get("categoria", ""), "conta": l.get("conta", ""),
         "cartao": bool(l.get("cartao")), "data": l.get("data"), "pago": bool(l.get("pago")), "obs": l.get("obs", ""),
         "recorrencia": l.get("recorrencia"), "competencia": l.get("competencia")}
    for k in ("aporte", "vinculo", "partes", "descontos"):
        if l.get(k):
            o[k] = json.loads(json.dumps(l[k]))
    o.update(extra)
    return o


def _achar_fatura(d, cid):
    conta, dc = cid[2:].split("|", 1)
    ym = dc[:7]
    faturas, _ = _faturas_e_contas(d, _ocorrencias(d, ym, ym))
    for f in faturas:
        if f["id"] == cid:
            return f
    raise LookupError("Fatura não encontrada.")


def dia_do_pagamento(v, hoje=None):
    """1.199.0: a data do pagar, o dia em que a conta foi paga: AAAA-MM-DD, de hoje até PAGO_DIAS atrás. Sem ela, None (hoje)."""
    if v in (None, ""):
        return None
    try:
        dia = date.fromisoformat(v) if re.fullmatch(r"\d{4}-\d{2}-\d{2}", v) else None
    except (TypeError, ValueError):
        dia = None
    if not dia or not 0 <= ((hoje or date.today()) - dia).days <= PAGO_DIAS:
        raise ValueError(f"O dia do pagamento vai de hoje até {PAGO_DIAS} dias atrás.")
    return dia


# ---------------------------------------------------------------- o aporte pago
# 1.199.0 (o aporte pago no CronologIA soma no investimento): a mesma conta da tela (o somarAporte do app.js). O lançamento guarda
# em qual investimento entrou (investimento) e quanto somou (aplicado): pagar de novo não soma outra vez, e o Desfazer tira só isso
def _fixo_de(d, l):
    rid = l.get("recorrencia")
    return next((r for r in d.get("recorrencias", []) if rid and r.get("id") == rid), {})


def e_aporte(d, l):
    return bool(l.get("aporte") or _fixo_de(d, l).get("aporte"))


def aplicado(l):
    """Quanto o aporte já somou no investimento: o que ficou guardado ao pagar ou, no que a tela pagou antes da 1.199.0, o valor."""
    if l.get("aplicado") is not None:
        return max(0.0, calc.num(l["aplicado"]))
    return calc.num(l.get("valor")) if l.get("pago") and l.get("investimento") else 0.0


def investimento_do_aporte(d, l):
    """Em qual investimento o aporte entra: o do lançamento, o do fixo ou, com um só que é seu, ele (o que a janela Confirmar
    aporte já traz marcado). None quando não dá para saber."""
    invs = [i for i in d.get("investimentos", []) if i.get("id")]
    for k in (l.get("investimento"), _fixo_de(d, l).get("investimento")):
        inv = next((i for i in invs if k and i["id"] == k), None)
        if inv:
            return inv
    meus = [i for i in invs if i.get("titular") != "terceiros"]
    return meus[0] if len(meus) == 1 else None


def somar_aporte(d, x, estava_pago, tinha, hoje=None):
    """Depois de marcar: o aporte pago soma no investimento, e o que voltou para a pagar tira o que somou. estava_pago e tinha (o
    aplicado): como ele estava antes. Devolve (o investimento, quanto mudou), ou None quando nada mudou."""
    quanto = calc.num(x.get("valor")) if x.get("pago") else 0.0
    if not x.get("pago"):
        x.pop("aplicado", None)
        inv = next((i for i in d.get("investimentos", []) if i.get("id") and i["id"] == x.get("investimento")), None)
    elif estava_pago and not tinha:  # já estava pago sem somar (sem investimento conhecido): continua assim
        inv = None
    else:
        inv = investimento_do_aporte(d, x)
    if not inv:
        return None
    if x.get("pago"):
        x.update(investimento=inv["id"], aplicado=quanto)
        fixo = _fixo_de(d, x)
        if fixo:
            fixo["investimento"] = inv["id"]
    dif = round(quanto - tinha, 2)
    if not dif:
        return None
    hoje = hoje or date.today()
    ind, corrigir = d.get("indices", {}), calc.corrige_valores(d)
    calc.definir_valor(inv, max(0.0, calc.valor_hoje(inv, ind, corrigir, hoje) + dif), hoje, ind, corrigir, hoje)
    return inv, dif


def _marcar(d, l, pago, valor=None, dia=None, hoje=None, investimento=None):
    """Marca um lançamento (ou a ocorrência de um fixo) como pago ou a pagar. dia: em que dia foi pago (sem ele, hoje);
    investimento: o id de onde o aporte entrou (sem ele, o investimento_do_aporte). Devolve o lançamento real."""
    if l.get("virtual") or str(l.get("id", "")).startswith("v:"):
        x = next((y for y in d["lancamentos"] if y.get("recorrencia") == l.get("recorrencia")
                  and y.get("competencia") == l.get("competencia")), None)
        if x is None:
            if not pago:
                return None
            x = _materializar(l, pago=False)
            d["lancamentos"].append(x)
    else:
        x = next((y for y in d["lancamentos"] if y.get("id") == l.get("id")), None)
        if x is None:
            raise LookupError("Conta não encontrada.")
    estava, tinha = bool(x.get("pago")), aplicado(x)
    x["pago"] = bool(pago)
    if pago and valor is not None and math.isfinite(valor) and valor > 0:
        x["valor"] = round(float(valor), 2)
    if pago and dia:  # pago antes de vencer, sai do saldo no dia em que foi pago (o calc.dia_pago); depois, no do vencimento
        dc = calc.data_caixa(x, calc.mapa_contas(d), d)
        if dc and dia < dc:
            x["pago_em"] = dia.isoformat()
        else:
            x.pop("pago_em", None)
    if e_aporte(d, x):
        if pago and investimento:
            x["investimento"], estava = investimento, False
        somar_aporte(d, x, estava, tinha, hoje)
    return x


def _achar(d, cid):
    if cid.startswith("v:"):
        _, rid, ym = cid.split(":", 2)
        if not re.fullmatch(r"\d{4}-(0[1-9]|1[0-2])", ym):
            raise ValueError("Id inválido.")
        r = next((x for x in d.get("recorrencias", []) if x.get("id") == rid), None)
        if not r:
            raise LookupError("Fixo não encontrado.")
        feito = next((y for y in d["lancamentos"] if y.get("recorrencia") == rid and y.get("competencia") == ym), None)
        if feito:
            return feito
        a, m = int(ym[:4]), int(ym[5:7])
        return dict(r, id=cid, virtual=True, recorrencia=rid, competencia=ym,
                    data=calc.data_fixo(r, a, m).isoformat(), pago=False)
    x = next((y for y in d.get("lancamentos", []) if y.get("id") == cid), None)
    if not x:
        raise LookupError("Conta não encontrada.")
    return x


def dif_da_fatura(d, f, banco, hoje=None):
    """1.200.0 (GE-R42): o total da fatura no banco é outro: a diferença entra nela como um lançamento já pago (dif_fatura), para o app
    e o banco baterem. Devolve quanto (positivo: faltava aqui). O mutPagarFatura do app.js."""
    dif = round(banco - f["valor"], 2)
    if not dif:
        return 0.0
    conta, dc = f["id"][2:].split("|", 1)
    tipo, cat = ("despesa", "c-outros-gastos") if dif > 0 else ("receita", "c-outros-receb")
    dia = calc.dia_na_fatura(calc.mapa_contas(d)[conta], date.fromisoformat(dc), hoje or date.today())
    d["lancamentos"].append({"id": uid(), "tipo": tipo, "descricao": "Diferença da fatura", "valor": abs(dif),
                             "categoria": cat if any(c.get("id") == cat for c in d.get("categorias", [])) else "", "conta": conta, "cartao": True,
                             "data": dia.isoformat(), "pago": True, "fatura": dc, "dif_fatura": True, "obs": ""})
    return dif


def pagar(d, cid, valor=None, pago=True, dia=None, hoje=None):
    """dia: em que dia foi paga (o dia_do_pagamento; sem ele, hoje), também de cada compra da fatura. Desfazer uma fatura tira a
    diferença que entrou ao pagar (dif_da_fatura)."""
    cid = str(cid or "")
    if cid.startswith("f:"):
        f = _achar_fatura(d, cid)
        for l in f["_itens"]:
            if bool(l.get("pago")) != pago:
                _marcar(d, l, pago, dia=dia, hoje=hoje)
        if not pago:
            fora = {l["id"] for l in f["_itens"] if l.get("dif_fatura")}
            d["lancamentos"] = [l for l in d["lancamentos"] if l.get("id") not in fora]
        return
    l = _achar(d, cid)
    if l.get("tipo") == "receita":
        raise ValueError("Isso é um recebimento, não uma conta.")
    if l.get("pulado"):  # apagado só deste mês: pagar não mudaria nada (e o CronologIA mostraria paga)
        raise LookupError("Essa conta foi apagada deste mês.")
    vai = valor if valor and math.isfinite(valor) and valor > 0 else l.get("valor") or 0
    if pago and not vai > 0:  # 1.202.4: como na tela (o confirmarPagar); entrava paga com R$ 0,00
        raise ValueError("Esta conta está sem valor. Coloque o valor no GerencIA antes de pagar.")
    _marcar(d, l, pago, valor if pago else None, dia, hoje)


# 1.202.0: a conta de todo mês (ou de tantos em tantos meses) que o CronologIA cria no fim do mês: o fixo do dia 31, que nos meses mais
# curtos cai no último dia; no dia útil, com o fds dos fixos (que também foge do feriado)
NO_MES = {"ultimo_dia": {"dia": 31}, "ultimo_dia_util": {"dia": 31, "fds": "sex"}}


def nova(d, corpo):
    desc = str(corpo.get("descricao") or "").strip()[:120]
    if not desc:
        raise ValueError("Coloque o nome da conta.")
    try:
        valor = round(float(corpo.get("valor")), 2)
    except (TypeError, ValueError, OverflowError):
        raise ValueError("Coloque o valor.") from None
    if not math.isfinite(valor) or valor <= 0:  # «inf» e «nan» viravam Infinity e NaN no arquivo, e a tela não abria mais
        raise ValueError("Coloque o valor.")
    try:
        venc = date.fromisoformat(str(corpo.get("vencimento")))
    except ValueError:
        raise ValueError("Data de vencimento inválida.") from None
    cat = str(corpo.get("categoria") or "")
    if cat and not any(c.get("id") == cat for c in d.get("categorias", [])):
        cat = ""
    repete = corpo.get("repete") or "nao"
    # 1.102.0: um recebimento (a venda de um item do InventarIA): tipo receita, já recebido (pago) e com a observação
    tipo = "receita" if corpo.get("tipo") == "receita" else "despesa"
    obs = " ".join(str(corpo.get("obs") or "").split())[:200]
    base = {"tipo": tipo, "descricao": desc, "valor": valor, "categoria": cat, "conta": "", "cartao": False, "obs": obs}
    if repete in ("mensal", "anual", "meses"):
        r = dict(base, id="r-" + uid(), dia=venc.day, inicio=venc.isoformat()[:7], fim=None, **calc.repeticao(repete, corpo.get("cada")))
        if repete != "anual":
            r.update(NO_MES.get(str(corpo.get("no_mes") or ""), {}))
        d["recorrencias"].append(r)
        return f"v:{r['id']}:{venc.isoformat()[:7]}"
    l = dict(base, id=uid(), data=venc.isoformat(), pago=corpo.get("pago") is True)
    d["lancamentos"].append(l)
    return l["id"]


# ---------------------------------------------------------------- sensores das contas (1.60.0)

def _curta(c):
    return {"descricao": c["descricao"], "vencimento": c["vencimento"], "valor": c["valor"]}


def _id_cartao(c, usados):
    """sensor.gerencia_fatura_<banco_pessoa>: pelo nome do cartão, sem acento; repetido, com o fim do id da conta."""
    base = re.sub(r"[^a-z0-9]+", "_", calc._sem_acento(calc.nome_conta(c)).lower()).strip("_") or "cartao"
    s = base if base not in usados else f"{base}_{re.sub(r'[^a-z0-9]', '', str(c['id']).lower())[-4:]}"
    usados.add(s)
    return "sensor.gerencia_fatura_" + s


def sensores_contas(d, hoje=None):
    """Os sensores das contas a pagar e dos cartões, {entidade: (estado, atributos)}:
    - sensor.gerencia_proxima_conta: o valor da próxima conta que vence (hoje ou depois), com o que é, quando vence e as
      próximas de 30 dias;
    - binary_sensor.gerencia_conta_vencida: ligado com alguma conta vencida e não paga (as dos últimos 2 meses, como no
      CronologIA);
    - sensor.gerencia_fatura_<cartão>: a fatura aberta de cada cartão (a que pega uma compra de hoje), quando fecha e
      vence, a fechada que falta pagar e quanto do limite está usado (as compras não pagas, como no Bancos)."""
    hoje = hoje or date.today()
    contas = listar(d, hoje, hoje + timedelta(days=60), hoje)["contas"]
    abertas = [c for c in contas if not c["pago"]]
    vencidas = [c for c in abertas if c["atrasada"]]
    proximas = [c for c in abertas if not c["atrasada"]]
    out = {}
    p = proximas[0] if proximas else None
    em30 = [c for c in proximas if date.fromisoformat(c["vencimento"]) <= hoje + timedelta(days=30)]
    em7 = [c for c in proximas if date.fromisoformat(c["vencimento"]) <= hoje + timedelta(days=7)]
    out["sensor.gerencia_proxima_conta"] = (
        p["valor"] if p else "unknown",
        {"friendly_name": "GerencIA: próxima conta", "icon": "mdi:calendar-alert", "unit_of_measurement": "BRL",
         "device_class": "monetary", "descricao": p["descricao"] if p else None, "vencimento": p["vencimento"] if p else None,
         "dias": (date.fromisoformat(p["vencimento"]) - hoje).days if p else None, "tipo": p["tipo"] if p else None,
         "conta": (p["conta"] or None) if p else None, "categoria": (p["categoria"] or None) if p else None,
         "vence_hoje": len([c for c in proximas if c["vencimento"] == hoje.isoformat()]),
         "a_pagar_7_dias": round(sum(c["valor"] for c in em7), 2), "proximas": [_curta(c) for c in em30[:10]]})
    out["binary_sensor.gerencia_conta_vencida"] = (
        "on" if vencidas else "off",
        {"friendly_name": "GerencIA: conta vencida", "device_class": "problem", "icon": "mdi:cash-remove" if vencidas else "mdi:cash-check",
         "quantidade": len(vencidas), "total": round(sum(c["valor"] for c in vencidas), 2), "contas": [_curta(c) for c in vencidas[:10]]})
    # os cartões: a fatura aberta e a fechada que falta pagar, de todas as faturas que o caixa já tem
    mapa = calc.mapa_contas(d)
    faturas, _ = _faturas_e_contas(d, _ocorrencias(d, add_ym(hoje.isoformat()[:7], -2), add_ym(hoje.isoformat()[:7], 3)))
    usados = set()
    for cid, c in mapa.items():
        if not c.get("cartao"):
            continue
        venc = calc.data_caixa({"data": hoje.isoformat(), "cartao": True, "conta": cid}, mapa)
        fech_dia = int(calc.num(c.get("fechamento")) or 1)
        fecha = calc._data_mes(hoje.year, hoje.month, fech_dia)  # num mês mais curto, o último dia (como no calc.fatura_de)
        if hoje >= fecha:
            fecha = calc._data_mes(hoje.year, hoje.month + 1, fech_dia)
        do_cartao = [f for f in faturas if f["id"].startswith(f"f:{cid}|")]
        aberta = next((f for f in do_cartao if f["vencimento"] == venc.isoformat()), None)
        fechada = min((f for f in do_cartao if not f["pago"] and hoje.isoformat() <= f["vencimento"] < venc.isoformat()),
                      key=lambda f: f["vencimento"], default=None)
        lim = round(calc.num(c.get("limite")), 2)
        usado = max(0.0, round(sum((-1 if l.get("tipo") == "receita" else 1) * calc.num(l.get("valor")) for l in d.get("lancamentos", [])
                                   if l.get("conta") == cid and l.get("cartao") and not l.get("pago") and not l.get("pulado")
                                   and not l.get("ajuste")), 2))
        attrs = {"friendly_name": f"GerencIA: fatura {calc.nome_conta(c)}", "icon": "mdi:credit-card-outline", "unit_of_measurement": "BRL",
                 "device_class": "monetary", "cartao": calc.nome_conta(c), "fecha": fecha.isoformat(), "vence": venc.isoformat(),
                 "dias_para_fechar": (fecha - hoje).days,
                 "fechada": {"valor": fechada["valor"], "vence": fechada["vencimento"]} if fechada else None}
        if lim > 0:
            attrs.update({"limite": lim, "usado": usado, "disponivel": round(lim - usado, 2), "uso_limite": round(usado / lim * 100, 1)})
        out[_id_cartao(c, usados)] = (round(aberta["valor"], 2) if aberta else 0, attrs)
    return out
