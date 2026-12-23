"""Os gráficos que levam a uma ação (1.166.0; o dono, no estudo dos gráficos dos apps: «gráficos que realmente importam,
que tragam coisas boas ou ruins»): Renda comprometida, O que mais subiu, Quanto sobrou, Horas × previsão e Cartões, cada um
com o seu sinal (ruim, bom ou neutro). As contas são as mesmas da tela (o dadosGraficos do app.js, conferido nos testes) e
servem aos Gráficos, ao Relatório (a página e o PDF, que desenham daqui), à ferramenta indicadores do CorrerIA e aos avisos
do agora e do resumo. Só biblioteca padrão."""
import html
import math
import re
from datetime import date, timedelta

import calc
import horas
import integracao
import pdf

LIMITE_RENDA = 70.0        # % da renda comprometida: passou, vermelho
SUBIDAS = 3                # subiu tantos meses seguidos: vermelho
META_SOBRA = (10.0, 20.0)  # a faixa boa do quanto sobra da renda
SEGUIDOS_BOM = 3           # tantos meses seguidos sobrando: verde
LIMITE_CARTAO = 70.0       # % do limite usado: passou, vermelho
SUBIU_MIN, SUBIU_PCT = 20.0, 10.0  # a categoria que subiu: pelo menos R$ 20 e 10% a mais que no mês anterior
MESES = 12                 # Renda comprometida e Quanto sobrou
MESES_HORAS = 6
MESES_FATURA = 6
RANKING = 8                # O que mais subiu: as que mais mudaram
DIAS_SALDO = 14            # o saldo previsto dos próximos dias (indicadores)
MESES_CURTOS = ("jan", "fev", "mar", "abr", "mai", "jun", "jul", "ago", "set", "out", "nov", "dez")
MESES_LONGOS = ("janeiro", "fevereiro", "março", "abril", "maio", "junho", "julho", "agosto", "setembro", "outubro", "novembro", "dezembro")
CAMPOS = ("renda", "descontos", "aportes", "gastos", "fixos", "parcelas", "assinaturas")
# 1.166.0: os gastos por categoria que o CorrerIA compara com as compras do EconomIA («orçamento × realizado»). A categoria
# diz (o «No CorrerIA» da categoria, `indicador`); sem escolha, o nome dela; se o nome não diz, a descrição do gasto.
INDICADORES = ("mercado", "farmacia", "combustivel")
NUMEROS_MES = INDICADORES + ("gasto_total", "receita_total")  # 1.168.0: os números de cada mês do mensal, pela data
NOMES_IND = {"mercado": "Mercado", "farmacia": "Farmácia", "combustivel": "Combustível"}
PADROES_IND = {
    "mercado": re.compile(r"\b(?:supermercados?|mercados?|hortifruti|sacolao|atacadao|atacadista|padaria|acougue|quitanda)\b"),
    "farmacia": re.compile(r"\b(?:farmacias?|drogarias?|remedios?)\b"),
    "combustivel": re.compile(r"\b(?:combustivel|combustiveis|gasolina|etanol|diesel|posto|abastecimento)\b"),
}


def r1(v):
    """Uma casa, como o Math.round(v * 10) / 10 do app.js."""
    return math.floor(v * 10 + 0.5) / 10


def nome_mes(ym, curto=False):
    m = int(ym[5:7]) - 1
    return f"{MESES_CURTOS[m]}/{ym[2:4]}" if curto else f"{MESES_LONGOS[m]} de {ym[:4]}"


def _cat(d, cid):
    return next((c for c in d.get("categorias") or [] if isinstance(c, dict) and c.get("id") == cid), None)


def e_assinatura(d, cid):
    """A categoria Assinaturas (a c-assinaturas ou uma com esse nome): o ehAssinatura do app.js."""
    return cid == "c-assinaturas" or calc._sem_acento((_cat(d, cid) or {}).get("nome")) == "assinaturas"


def _cor(c):
    return c if isinstance(c, str) and re.fullmatch(r"#[0-9a-fA-F]{6}", c) else ""


# ---------------------------------------------------------------- as contas

def _movs(d, meses, cfg, contas):
    """O que entrou e saiu em cada mês do caixa (pela data do caixa: no cartão, o vencimento da fatura), como o
    lancamentosEntre do app.js: a renda, os descontos na fonte, os aportes e os gastos (fixos, parcelas e assinaturas)."""
    lim = {y: (calc.ini_comp(d, y, cfg), calc.fim_comp(d, y, cfg)) for y in meses}
    out = {y: dict.fromkeys(CAMPOS, 0.0) for y in meses}
    aportes = {r.get("id") for r in d.get("recorrencias") or [] if isinstance(r, dict) and r.get("aporte") and r.get("id")}
    y, fim = calc._ym_mais(min(a for a, _ in lim.values()).isoformat()[:7], -2), calc._ym_mais(max(b for _, b in lim.values()).isoformat()[:7], 1)
    while y <= fim:
        for l in calc.ocorrencias_mes(d, y):
            if l.get("ajuste"):
                continue
            dc = calc.data_caixa(l, contas, d)
            k = next((m for m in meses if dc and lim[m][0] <= dc <= lim[m][1]), None)
            if k is None:
                continue
            m, v = out[k], calc.num(l.get("valor"))
            if calc.estorno(l):  # 1.192.0: desconta da fatura
                m["gastos"] -= v
            elif l.get("tipo") == "receita":
                m["renda"] += v
            elif l.get("desconto"):
                m["descontos"] += v
            elif l.get("aporte") or (l.get("recorrencia") and l["recorrencia"] in aportes):
                m["aportes"] += v
            else:
                m["gastos"] += v
                if l.get("recorrencia"):
                    m["assinaturas" if e_assinatura(d, l.get("categoria")) else "fixos"] += v
                elif l.get("grupo"):
                    m["parcelas"] += v
        y = calc._ym_mais(y, 1)
    for m in out.values():
        m["renda"], m["gastos"] = calc.sem_negativo(m["renda"], m["gastos"])
    return {y: {k: calc._r2(v) for k, v in m.items()} for y, m in out.items()}


def _com_movimento(lista, movs):
    """Do primeiro mês com algum movimento em diante (os meses antes do app não contam)."""
    k = next((i for i, x in enumerate(lista) if any(movs[x["mes"]].values())), len(lista))
    return lista[k:]


def _renda(movs, meses):
    out = []
    for y in meses:
        m = movs[y]
        base = calc._r2(m["renda"] - m["descontos"])
        comp = calc._r2(m["fixos"] + m["parcelas"] + m["assinaturas"])
        out.append({"mes": y, "renda": base, "fixos": m["fixos"], "parcelas": m["parcelas"], "assinaturas": m["assinaturas"],
                    "comprometido": comp, "pct": r1(comp / base * 100) if base > 0 else None})
    out = _com_movimento(out, movs)
    pcts = [x["pct"] for x in out[-(SUBIDAS + 1):]]
    atual = out[-1]["pct"] if out else None
    sobe = len(pcts) == SUBIDAS + 1 and None not in pcts and all(pcts[i] < pcts[i + 1] for i in range(SUBIDAS))
    motivo = "passou" if atual is not None and atual > LIMITE_RENDA else "subiu" if sobe else ""
    return {"meses": out, "pct": atual, "sinal": "ruim" if motivo else "neutro", "motivo": motivo}


def _sobra(movs, meses):
    out = []
    for y in meses:
        m = movs[y]
        base = calc._r2(m["renda"] - m["descontos"])
        sobrou = calc._r2(base - m["gastos"])
        out.append({"mes": y, "renda": base, "gastos": m["gastos"], "aportes": m["aportes"], "sobrou": sobrou,
                    "pct": r1(sobrou / base * 100) if base > 0 else None})
    out = _com_movimento(out, movs)
    seguidos = 0
    for x in reversed(out):
        if x["sobrou"] <= 0:
            break
        seguidos += 1
    ult = out[-1] if out else None
    sinal = "ruim" if ult and ult["sobrou"] < 0 else "bom" if seguidos >= SEGUIDOS_BOM else "neutro"
    return {"meses": out, "pct": ult["pct"] if ult else None, "seguidos": seguidos, "sinal": sinal}


def _subiu(d, hoje):
    """O mês contra mês (o mesmo da ferramenta comparar_meses): os gastos por categoria deste mês até hoje contra os do mês
    anterior até o mesmo dia e contra a média dos 3 meses antes (cada um até o mesmo dia)."""
    ym, dia = hoje.isoformat()[:7], hoje.day
    g = [calc.gastos_categorias(d, calc._ym_mais(ym, -k), dia) for k in range(4)]
    itens = []
    for c in set().union(*g):
        cat = _cat(d, c)
        itens.append({"cat": c, "nome": str((cat or {}).get("nome") or "") or "Sem categoria", "cor": _cor((cat or {}).get("cor")),
                      "atual": calc._r2(g[0].get(c, 0.0)), "anterior": calc._r2(g[1].get(c, 0.0)),
                      "media": calc._r2((g[1].get(c, 0.0) + g[2].get(c, 0.0) + g[3].get(c, 0.0)) / 3)})
    itens.sort(key=lambda x: (calc._sem_acento(x["nome"]), x["cat"]))
    subindo = [x for x in itens if subiu(x)]
    return {"mes": ym, "dia": dia, "itens": itens, "subindo": len(subindo),
            "sinal": "ruim" if subindo else "bom" if itens else "neutro"}


def subiu(x, campo="anterior"):
    """A categoria subiu de verdade: pelo menos R$ 20 e 10% a mais que no mês anterior (campo media: que a média de 3 meses)."""
    base = x[campo]
    dif = x["atual"] - base
    return dif >= SUBIU_MIN and (base <= 0 or dif / base * 100 >= SUBIU_PCT)


def _horas(d, hoje):
    """As horas de cada mês (o Salário por hora ligado) contra a estimativa; no mês de agora, a previsão."""
    e = horas.estado(d, hoje)
    if not e["pronto"]:
        return None
    meses = [{"mes": y, "horas": e["horas"] if y == e["mes"] else horas.do_mes(d, y)}
             for y in (calc._ym_mais(e["mes"], -k) for k in range(MESES_HORAS - 1, -1, -1))]
    while len(meses) > 1 and not meses[0]["horas"]:
        meses.pop(0)
    meses[-1]["previsao"] = e["previsao"]
    dif = calc._r2(e["previsao"] - e["estimativa"]) if e["fonte"] == "media" else 0.0
    dif = dif if abs(dif) >= 0.5 else 0.0
    return {"meses": meses, "estimativa": e["estimativa"], "valor": e["valor"], "previsao": e["previsao"], "fonte": e["fonte"],
            "para": e["para"], "dif_h": dif, "dif_valor": calc._r2(dif * e["valor"]),
            "sinal": "ruim" if dif < 0 else "bom" if dif > 0 else "neutro"}


def uso_cartao(d, cid):
    """O limite usado: as compras do cartão ainda não pagas (as parcelas que vêm também), a mesma conta do sensor da fatura."""
    s = 0.0
    for l in d.get("lancamentos") or []:
        if l.get("conta") == cid and l.get("cartao") and not l.get("pago") and not l.get("pulado") and not l.get("ajuste"):
            s += (-1 if l.get("tipo") == "receita" else 1) * calc.num(l.get("valor"))
    return max(0.0, calc._r2(s))


def _cartoes(d, hoje, contas):
    """Cada cartão: o limite usado e as faturas de 6 meses (pelo mês do vencimento, a que vem por último ainda aberta)."""
    ym = hoje.isoformat()[:7]
    meses = [calc._ym_mais(ym, k) for k in range(2 - MESES_FATURA, 2)]
    cartoes = [(cid, c) for cid, c in contas.items() if c.get("cartao")]
    tot = {cid: dict.fromkeys(meses, 0.0) for cid, _ in cartoes}
    y = calc._ym_mais(meses[0], -2)
    while y <= meses[-1]:
        for l in calc.ocorrencias_mes(d, y):
            if l.get("conta") not in tot or not l.get("cartao") or l.get("ajuste"):
                continue
            dc = calc.data_caixa(l, contas, d)
            k = dc.isoformat()[:7] if dc else ""
            if k in tot[l["conta"]]:
                tot[l["conta"]][k] += (-1 if l.get("tipo") == "receita" else 1) * calc.num(l.get("valor"))
        y = calc._ym_mais(y, 1)
    out = []
    for cid, c in cartoes:
        lim, usado = calc._r2(calc.num(c.get("limite"))), uso_cartao(d, cid)
        fat = [{"mes": m, "total": calc._r2(tot[cid][m])} for m in meses]
        if lim <= 0 and not any(f["total"] for f in fat):
            continue
        out.append({"id": cid, "nome": calc.nome_conta(c), "limite": max(0.0, lim), "usado": usado,
                    "pct": r1(usado / lim * 100) if lim > 0 else None, "faturas": fat})
    pcts = [x["pct"] for x in out if x["pct"] is not None]
    pior = max(pcts) if pcts else None
    return {"cartoes": out, "pior": pior, "sinal": "ruim" if pior is not None and pior > LIMITE_CARTAO else "neutro"}


def dados(d, hoje=None):
    """Tudo o que os Gráficos mostram (os 5 novos): a mesma estrutura do dadosGraficos do app.js."""
    hoje = hoje or date.today()
    cfg, contas = calc.fecha_cfg(d), calc.mapa_contas(d)
    ym = calc.comp_ym(d, hoje, cfg)
    meses = [calc._ym_mais(ym, -k) for k in range(MESES, -1, -1)]  # 12 fechados e o de agora
    movs = _movs(d, meses, cfg, contas)
    return {"mes": ym, "renda": _renda(movs, meses[1:]), "sobra": _sobra(movs, meses[:-1]), "subiu": _subiu(d, hoje),
            "horas": _horas(d, hoje), "cartoes": _cartoes(d, hoje, contas)}


# ---------------------------------------------------------------- os textos

def _brl(v, casas=0):
    return ("−" if v < -0.004 else "") + calc.fmt_brl(abs(v), casas)


def _pct(v):
    return f"{calc.fmt_pct(v)}%"


def texto_renda(r):
    m = r["meses"][-1] if r["meses"] else None
    if not m or m["pct"] is None:
        return ""
    base = f"{_brl(m['comprometido'])} de {_brl(m['renda'])} em fixos, parcelas e assinaturas"
    if r["motivo"] == "passou":
        return f"{base}: passou de {_pct(LIMITE_RENDA)} da renda"
    if r["motivo"] == "subiu":
        return f"{base}: subiu {SUBIDAS} meses seguidos"
    return base


def texto_sobra(s):
    m = s["meses"][-1] if s["meses"] else None
    if not m:
        return ""
    mes = MESES_LONGOS[int(m["mes"][5:7]) - 1]
    if m["sobrou"] < 0:
        return f"{mes.capitalize()} fechou no vermelho: faltaram {_brl(-m['sobrou'])}"
    t = f"Em {mes}, sobrou {_brl(m['sobrou'])}" + (f" ({_pct(m['pct'])} da renda)" if m["pct"] is not None else "")
    return t + (f"; {s['seguidos']} meses seguidos sobrando" if s["seguidos"] >= SEGUIDOS_BOM else "")


def texto_horas(h):
    if not h:
        return ""
    para = MESES_LONGOS[int(h["para"][5:7]) - 1]
    if h["dif_h"] < 0:
        return f"Previsão de {horas.fmt_h(h['previsao'])} h, {horas.fmt_h(-h['dif_h'])} h abaixo da estimativa: o salário de {para} vem {_brl(-h['dif_valor'])} menor"
    if h["dif_h"] > 0:
        return f"Previsão de {horas.fmt_h(h['previsao'])} h, {horas.fmt_h(h['dif_h'])} h acima da estimativa: o salário de {para} vem {_brl(h['dif_valor'])} maior"
    return f"Previsão de {horas.fmt_h(h['previsao'])} h para uma estimativa de {horas.fmt_h(h['estimativa'])} h"


def _pior_cartao(c):
    return max((x for x in c["cartoes"] if x["pct"] is not None), key=lambda x: x["pct"], default=None)


def texto_cartao(c):
    x = _pior_cartao(c)
    if not x:
        return ""
    return f"{x['nome']}: {_brl(x['usado'])} de {_brl(x['limite'])}" + (f", passou de {_pct(LIMITE_CARTAO)}" if x["pct"] > LIMITE_CARTAO else "")


def texto_subiu(s, campo="anterior"):
    sub = sorted((x for x in s["itens"] if subiu(x, campo)), key=lambda x: -(x["atual"] - x[campo]))
    return ", ".join(f"{x['nome']} +{_brl(x['atual'] - x[campo])}" for x in sub[:3])


def sinais(d, hoje=None, g=None):
    """Os sinais vermelhos da Renda comprometida, do Quanto sobrou e dos Cartões, para o agora (o Hoje do CorrerIA) e o
    resumo (as rondas e a Conversa): [{id, titulo, texto}]."""
    g = g or dados(d, hoje)
    out = []
    r = g["renda"]
    if r["sinal"] == "ruim":
        out.append({"id": "renda", "titulo": f"Renda comprometida em {_pct(r['pct'])}", "texto": texto_renda(r)})
    s = g["sobra"]
    if s["sinal"] == "ruim":
        m = s["meses"][-1]
        out.append({"id": "sobra", "titulo": f"{MESES_LONGOS[int(m['mes'][5:7]) - 1].capitalize()} fechou no vermelho",
                    "texto": f"Saiu {_brl(m['gastos'])} e entrou {_brl(m['renda'])}: faltaram {_brl(-m['sobrou'])}"})
    for x in g["cartoes"]["cartoes"]:
        if x["pct"] is not None and x["pct"] > LIMITE_CARTAO:
            out.append({"id": "cartao", "titulo": f"Cartão {x['nome']} com {_pct(x['pct'])} do limite",
                        "texto": f"{_brl(x['usado'])} de {_brl(x['limite'])} usados"})
    return out


def texto_sinais(lista):
    """As linhas do resumo (o gerencia_resumo das rondas e a Conversa)."""
    if not lista:
        return ""
    return "\n".join(["Sinais dos gráficos (precisam de atenção):"] + [f"- {x['titulo']}: {x['texto']}" for x in lista])


# ---------------------------------------------------------------- indicadores (CorrerIA)

def indicador_de(d, l):
    """mercado, farmacia, combustivel ou None: o «No CorrerIA» da categoria; sem escolha, o nome dela; senão, a descrição."""
    cat = _cat(d, l.get("categoria")) or {}
    esc = cat.get("indicador")
    if esc in INDICADORES:
        return esc
    if esc == "nenhum":
        return None
    for fonte in (cat.get("nome"), l.get("descricao")):
        t = calc._sem_acento(fonte)
        for k in INDICADORES:
            if t and PADROES_IND[k].search(t):
                return k
    return None


def gastos_indicadores(d, ym, ate_dia=31):
    """Os gastos do mês (os do mês contra mês) de mercado, farmácia e combustível; 1.168.0: e o total dos gastos (os mesmos,
    de todas as categorias) e dos recebimentos do mês, pela data e até o mesmo dia (o «estou gastando mais?» e o Orçamento ×
    realizado do CorrerIA)."""
    out = dict.fromkeys(NUMEROS_MES, 0.0)
    for l in calc.ocorrencias_mes(d, ym):
        v = calc.num(l.get("valor"))
        if calc.conta_no_mes(l, ym, ate_dia):
            out["gasto_total"] += v
            k = indicador_de(d, l)
            if k:
                out[k] += v
        elif l.get("tipo") == "receita" and not l.get("ajuste") and calc.conta_no_mes(dict(l, tipo="despesa"), ym, ate_dia):
            if calc.estorno(l):  # 1.192.0: a compra devolvida é um gasto a menos
                out["gasto_total"] -= v
            else:
                out["receita_total"] += v
    out["receita_total"], out["gasto_total"] = calc.sem_negativo(out["receita_total"], out["gasto_total"])
    return {k: calc._r2(v) for k, v in out.items()}


def saldo_previsto(d, hoje=None, dias=DIAS_SALDO):
    """O saldo em caixa de hoje e dos próximos dias, com o que entra e sai em cada um (pela data do caixa). 1.168.0: o que
    venceu e não foi pago (dos dois meses do caixa antes deste para cá, os recebimentos também) conta hoje, como no saldo
    previsto do fim do mês (o saldoPrevisto do app.js)."""
    hoje = hoje or date.today()
    cfg = calc.fecha_cfg(d)
    contas, fim = calc.mapa_contas(d), hoje + timedelta(days=dias)
    ini = calc.ini_comp(d, calc._ym_mais(calc.comp_ym(d, hoje, cfg), -2), cfg)
    mov = {}
    for l in calc._vistos(d, ini, fim):
        dc = calc.data_caixa(l, contas, d)
        if l.get("pago"):
            dc = calc.dia_pago(l, dc)  # 1.192.0: o que foi pago antes de vencer já saiu do saldo
        if not dc or dc > fim or (dc <= hoje if l.get("pago") else dc < ini):
            continue
        dc = max(dc, hoje)
        mov[dc] = mov.get(dc, 0.0) + (1 if l.get("tipo") == "receita" else -1) * calc.num(l.get("valor"))
    cx = calc.caixa(d, hoje)
    saldo, out = cx["saldo"], []
    for k in range(dias + 1):
        dia = hoje + timedelta(days=k)
        saldo += mov.get(dia, 0.0)
        out.append({"dia": dia.isoformat(), "saldo": calc._r2(saldo)})
    return {"atrasado": cx["atrasado"], "dias": out}


def _dd_mm(dia):
    return f"{dia[8:10]}/{dia[5:7]}"


def tem_caixa(d):
    """O temCaixa do app.js: algum lançamento ou fixo."""
    return bool(d.get("lancamentos") or d.get("recorrencias"))


def caixa_do_mes(d, hoje=None):
    """1.168.0 (o dono, no estudo dos gráficos: «gráficos que realmente importam, que tragam coisas boas ou ruins»): o sinal
    do Saldo em caixa. O saldo de cada dia, de hoje ao fim do mês do caixa (o saldo_previsto: o que está lançado e os fixos;
    o que venceu e não foi pago conta hoje): o primeiro dia negativo é ruim, «O caixa fica negativo em 20/12»; senão, bom, «O
    caixa fecha o mês positivo». fim: o saldo no último dia (o saldoPrevisto do app.js). O caixaDoMes do app.js."""
    hoje = hoje or date.today()
    cfg = calc.fecha_cfg(d)
    ym = calc.comp_ym(d, hoje, cfg)
    dias = saldo_previsto(d, hoje, max(0, (calc.fim_comp(d, ym, cfg) - hoje).days))["dias"]
    neg = next((x["dia"] for x in dias if x["saldo"] < -0.004), None)
    return {"mes": ym, "fim": dias[-1]["saldo"], "negativo_em": neg, "sinal": "ruim" if neg else "bom",
            "texto": f"O caixa fica negativo em {_dd_mm(neg)}" if neg else "O caixa fecha o mês positivo"}


def saldos_fim(d, meses):
    """O saldo em caixa no fim de cada mês do caixa: {mes: saldo} (a coluna Saldo do Fluxo de caixa mensal)."""
    cfg = calc.fecha_cfg(d)
    return {m: calc._r2(calc.caixa(d, calc.fim_comp(d, m, cfg))["saldo"]) for m in meses}


DATA_RE = re.compile(r"\d{4}-\d{2}-\d{2}")


def variacao_patrimonio(d, campo="meu"):
    """1.168.0: quanto o patrimônio subiu ou caiu em 12 meses, pelo histórico (os investimentos; campo: meu, total ou
    terceiros): o último ponto contra o último de um ano antes; com menos de um ano, contra o primeiro (de outro mês). Subiu é
    bom, caiu é ruim. None sem base. O variacaoPatrimonio do app.js."""
    pts = sorted((p["d"][:10], calc.num(p.get(campo, p.get("total") if campo == "meu" else 0))) for p in d.get("historico") or []
                 if isinstance(p, dict) and isinstance(p.get("d"), str) and DATA_RE.match(p["d"]))
    if len(pts) < 2:
        return None
    fim_d, fim_v = pts[-1]
    alvo = f"{int(fim_d[:4]) - 1}{fim_d[4:]}"
    base_d, base_v = next((p for p in reversed(pts) if p[0] <= alvo), pts[0])
    meses = (int(fim_d[:4]) - int(base_d[:4])) * 12 + int(fim_d[5:7]) - int(base_d[5:7])
    if meses < 1 or base_v <= 0:
        return None
    pct = r1((fim_v - base_v) / base_v * 100)
    quando = f"em {meses} {'mês' if meses == 1 else 'meses'}"
    if pct > 0:
        return {"pct": pct, "meses": meses, "sinal": "bom", "texto": f"Subiu {_pct(pct)} {quando}"}
    if pct < 0:
        return {"pct": pct, "meses": meses, "sinal": "ruim", "texto": f"Caiu {_pct(-pct)} {quando}"}
    return {"pct": pct, "meses": meses, "sinal": "neutro", "texto": f"Ficou igual {quando}"}


def contas_14_dias(d, hoje, sp):
    """1.168.0: o item contas_14_dias dos indicadores: as contas a pagar até daqui a 14 dias (as do Contas a pagar do
    CronologIA: os fixos, as contas e as faturas; integracao.listar), as atrasadas também, o total e as próximas. Ruim com
    alguma atrasada ou se o caixa não cobre (o saldo_previsto sp fica negativo); senão, bom."""
    lista = integracao.listar(d, hoje, hoje + timedelta(days=DIAS_SALDO), hoje)["contas"]
    abertas = [c for c in lista if not c["pago"] and c["valor"] > 0]
    atr = [c for c in abertas if c["atrasada"]]
    prox = [c for c in abertas if not c["atrasada"]]
    neg = next((x["dia"] for x in sp["dias"] if x["saldo"] < -0.004), None)
    partes = []
    if atr:
        partes.append(f"{len(atr)} {'atrasada' if len(atr) == 1 else 'atrasadas'} ({_brl(sum(c['valor'] for c in atr))})")
    if neg:
        partes.append(f"o caixa fica negativo em {_dd_mm(neg)}")
    if prox:
        partes.append(", ".join(f"{_cortar(c['descricao'], 22)} {_dd_mm(c['vencimento'])} {_brl(c['valor'])}" for c in prox[:3])
                      + (f" e mais {len(prox) - 3}" if len(prox) > 3 else ""))
    return {"id": "contas_14_dias", "titulo": "Contas em 14 dias", "valor": calc._r2(sum(c["valor"] for c in abertas)), "unidade": "R$",
            "sinal": "ruim" if atr or neg else "bom", "detalhe": _cortar("; ".join(partes), 200) or "nenhuma conta vence nos próximos 14 dias"}


def assinaturas_mes(d, ym):
    """1.168.0: as assinaturas do mês pela data da cobrança (os fixos da categoria Assinaturas, lançados ou não): [(nome,
    R$)], da maior para a menor."""
    out = {}
    for l in calc.ocorrencias_mes(d, ym):
        if l.get("recorrencia") and e_assinatura(d, l.get("categoria")) and calc.conta_no_mes(l, ym):
            k = str(l.get("descricao") or "Assinatura")
            out[k] = out.get(k, 0.0) + calc.num(l.get("valor"))
    return sorted(((k, calc._r2(v)) for k, v in out.items()), key=lambda x: (-x[1], x[0]))


def _uso_mes(uso, ym):
    m = (uso or {}).get("meses", {}).get(ym) or {}
    ps = [x.get("pct") for x in m.values() if isinstance(x, dict) and isinstance(x.get("pct"), (int, float))]
    return max(ps) if ps else None


def graficos_compactos(d, hoje, g, uso=None):
    """Os números de cada gráfico dos Gráficos, curtos (no máximo 24 pontos), para a Conversa do CorrerIA analisar."""
    r, s, sub, h, c = g["renda"], g["sobra"], g["subiu"], g["horas"], g["cartoes"]
    out = [
        {"id": "renda_comprometida", "titulo": "Renda comprometida", "sinal": r["sinal"],
         "pergunta": "Quanto da renda já vai embora em fixos, parcelas e assinaturas, e se isso está subindo",
         "serie": [{"mes": x["mes"], "pct": x["pct"], "fixos": round(x["fixos"]), "parcelas": round(x["parcelas"]),
                    "assinaturas": round(x["assinaturas"]), "renda": round(x["renda"])} for x in r["meses"]]},
        {"id": "o_que_mais_subiu", "titulo": "O que mais subiu", "sinal": sub["sinal"],
         "pergunta": f"Que categorias de gasto subiram neste mês (até o dia {sub['dia']}) contra o mês anterior e a média de 3 meses",
         "serie": [{"categoria": x["nome"], "atual": round(x["atual"]), "anterior": round(x["anterior"]), "media": round(x["media"])}
                   for x in sorted(sub["itens"], key=lambda x: -abs(x["atual"] - x["anterior"]))[:RANKING]]},
        {"id": "quanto_sobrou", "titulo": "Quanto sobrou", "sinal": s["sinal"],
         "pergunta": f"Quanto da renda sobrou em cada mês fechado (a meta é de {calc.fmt_pct(META_SOBRA[0])}% a {calc.fmt_pct(META_SOBRA[1])}%)",
         "serie": [{"mes": x["mes"], "pct": x["pct"], "sobrou": round(x["sobrou"])} for x in s["meses"]]},
    ]
    if h:
        out.append({"id": "horas", "titulo": "Horas × previsão", "sinal": h["sinal"],
                    "pergunta": f"As horas trabalhadas de cada mês contra a estimativa de {horas.fmt_h(h['estimativa'])} h; o salário é a hora vezes as horas",
                    "serie": [dict(x) for x in h["meses"]]})
    if c["cartoes"]:
        out.append({"id": "cartoes", "titulo": "Cartões", "sinal": c["sinal"],
                    "pergunta": "Quanto do limite de cada cartão está usado e as faturas dos últimos meses",
                    "serie": [{"cartao": x["nome"], "uso_pct": x["pct"], "usado": round(x["usado"]), "limite": round(x["limite"]),
                               "faturas": [round(f["total"]) for f in x["faturas"]]} for x in c["cartoes"][:6]]})
    out.append({"id": "fluxo", "titulo": "Fluxo de caixa mensal", "sinal": "neutro",
                "pergunta": "Quanto entrou (menos os descontos na fonte), saiu em gastos e foi para os investimentos em cada mês fechado",
                "serie": [{"mes": x["mes"], "entrou": round(x["renda"]), "saiu": round(x["gastos"]), "aportes": round(x["aportes"])} for x in s["meses"]]})
    if tem_caixa(d):  # 1.168.0: o Saldo em caixa com o sinal (o caixa_do_mes)
        cm = caixa_do_mes(d, hoje)
        fim = {"mes": cm["mes"], "saldo": round(cm["fim"]), "previsto": True, **({"negativo_em": cm["negativo_em"]} if cm["negativo_em"] else {})}
        out.append({"id": "saldo_caixa", "titulo": "Saldo em caixa", "sinal": cm["sinal"],
                    "pergunta": "O saldo em caixa no fim de cada mês; o último, o previsto pelo lançado (negativo_em: quando fica negativo)",
                    "serie": [{"mes": m, "saldo": round(v)} for m, v in saldos_fim(d, [x["mes"] for x in s["meses"]]).items()] + [fim]})
    hist = evolucao(d)
    if hist:
        v = variacao_patrimonio(d)
        out.append({"id": "patrimonio", "titulo": "Evolução do patrimônio", "sinal": v["sinal"] if v else "neutro",
                    "pergunta": "O patrimônio (os investimentos seus) no fim de cada mês" + (f"; {v['texto'].lower()}" if v else ""),
                    "serie": hist[-MESES:]})
    if uso:
        pts = [{"mes": m, "pct": _uso_mes(uso, m)} for m in sorted((uso.get("meses") or {}))[-MESES:]]
        if pts:
            out.append({"id": "uso_limite", "titulo": "Uso do limite (o pior cartão)", "sinal": c["sinal"],
                        "pergunta": "O uso do limite do cartão mais usado, mês a mês", "serie": pts})
    return out


def evolucao(d):
    """O patrimônio no último ponto de cada mês do histórico (os seus investimentos)."""
    por = {}
    for p in d.get("historico") or []:
        if isinstance(p, dict) and isinstance(p.get("d"), str) and len(p["d"]) >= 7:
            por[p["d"][:7]] = round(calc.num(p.get("meu", p.get("total"))))
    return [{"mes": m, "valor": v} for m, v in sorted(por.items())]


def indicadores(d, hoje=None, uso=None, com_graficos=False):
    """A ferramenta indicadores do CorrerIA: {app, em, itens, mensal, saldo_previsto[, graficos]}. 1.168.0: as contas dos
    próximos 14 dias, as assinaturas do mês e, no mensal, o total dos gastos e dos recebimentos; sem as categorias (o
    CorrerIA não as lia)."""
    hoje = hoje or date.today()
    g = dados(d, hoje)
    r, s, sub, c = g["renda"], g["sobra"], g["subiu"], g["cartoes"]
    itens = []
    if r["pct"] is not None:
        itens.append({"id": "renda_comprometida_pct", "titulo": "Renda comprometida", "valor": r["pct"], "unidade": "%",
                      "sinal": r["sinal"], "detalhe": texto_renda(r)})
    f = calc.fim_do_mes(d, hoje)
    if f["entra"] or f["sai"] or f["dia_a_dia"]:
        res = f["resultado"]
        itens.append({"id": "saldo_previsto_mes", "titulo": "Fim do mês", "valor": res, "unidade": "R$",
                      "sinal": "ruim" if res < 0 else "bom",
                      "detalhe": f"{'vai faltar' if res < 0 else 'vai sobrar'} {_brl(abs(res))} em {MESES_LONGOS[int(f['mes'][5:7]) - 1]}"})
    if s["pct"] is not None:
        itens.append({"id": "poupanca_pct", "titulo": "Quanto sobrou", "valor": s["pct"], "unidade": "%", "sinal": s["sinal"],
                      "detalhe": texto_sobra(s)})
    if c["pior"] is not None:
        itens.append({"id": "cartao_uso_pct", "titulo": "Uso do limite do cartão", "valor": c["pior"], "unidade": "%",
                      "sinal": c["sinal"], "detalhe": texto_cartao(c)})
    if sub["itens"]:
        itens.append({"id": "categorias_subindo", "titulo": "Categorias subindo", "valor": sub["subindo"], "unidade": "categorias",
                      "sinal": sub["sinal"], "detalhe": texto_subiu(sub) or "nenhuma subiu mais de R$ 20 e 10%"})
    sp = saldo_previsto(d, hoje)
    if tem_caixa(d):
        itens.append(contas_14_dias(d, hoje, sp))
    ym_cal = hoje.isoformat()[:7]
    ass = assinaturas_mes(d, ym_cal)
    if ass:
        itens.append({"id": "assinaturas_mes", "titulo": "Assinaturas do mês", "valor": calc._r2(sum(v for _, v in ass)), "unidade": "R$",
                      "sinal": "neutro", "detalhe": ", ".join(f"{_cortar(n, 22)} {_brl(v, 2)}" for n, v in ass[:4])
                      + (f" e mais {len(ass) - 4}" if len(ass) > 4 else "")})
    rm = {x["mes"]: x["pct"] for x in r["meses"]}
    sm = {x["mes"]: x["pct"] for x in s["meses"]}
    mensal = []
    for k in range(MESES - 1, -1, -1):
        m = calc._ym_mais(ym_cal, -k)
        x = {"mes": m}
        if m in rm and rm[m] is not None:
            x["renda_comprometida_pct"] = rm[m]
        if m in sm and sm[m] is not None:
            x["poupanca_pct"] = sm[m]
        x.update(gastos_indicadores(d, m, hoje.day if m == ym_cal else 31))
        u = _uso_mes(uso, m)
        if u is not None:
            x["cartao_uso_pct"] = u
        if m == ym_cal:
            x["parcial"] = True
        mensal.append(x)
    while len(mensal) > 1 and set(mensal[0]) <= {"mes", *NUMEROS_MES} and not any(mensal[0][k] for k in NUMEROS_MES):
        mensal.pop(0)  # os meses antes do app
    out = {"app": "gerencia", "em": hoje.isoformat(), "itens": itens, "mensal": mensal, "saldo_previsto": sp}
    if com_graficos:
        out["graficos"] = graficos_compactos(d, hoje, g, uso)
    return out


# ---------------------------------------------------------------- o log do uso do limite (/data/cartoes_uso.json)

USO_MESES = 36


def registrar_uso(uso, g, hoje):
    """Guarda o uso do limite de cada cartão no mês de hoje (o último valor e o maior); True se mudou. Fica com 36 meses."""
    if not isinstance(uso.get("meses"), dict):
        uso["meses"] = {}
    meses = uso["meses"]
    ym, mudou = hoje.isoformat()[:7], False
    atual = meses.setdefault(ym, {})
    for x in g["cartoes"]["cartoes"]:
        if x["pct"] is None:
            continue
        antes = atual.get(x["id"]) if isinstance(atual.get(x["id"]), dict) else {}
        novo = {"pct": x["pct"], "pico": max(x["pct"], calc.num(antes.get("pico"), x["pct"])), "usado": x["usado"], "limite": x["limite"]}
        if antes != novo:
            atual[x["id"]] = novo
            mudou = True
    if not atual:
        del meses[ym]
    for velho in sorted(meses)[:-USO_MESES]:
        del meses[velho]
        mudou = True
    return mudou


def uso_da_tela(uso, contas_ids=None):
    """O log para a tela: {mes: {conta: pct}}, só dos cartões que existem."""
    out = {}
    for m, v in sorted(((uso or {}).get("meses") or {}).items()):
        if isinstance(v, dict):
            x = {k: y.get("pct") for k, y in v.items() if isinstance(y, dict) and isinstance(y.get("pct"), (int, float))
                 and (contas_ids is None or k in contas_ids)}
            if x:
                out[m] = x
    return out


# ---------------------------------------------------------------- o desenho (o mesmo da tela: o barrasG, o linhaG e o divergenteG do app.js)
# Cada gráfico vira uma lista de formas; a página do relatório as escreve em SVG (com as cores do tema) e o PDF, com o pdf.py.
# As cores pelo nome: a (a do app), ruim, bom, mut, linha, txt e as fixas das pilhas. 1.192.0 (a revisão final): na página, o
# desenho tem a largura do cartão (o larg do pedido), com a letra sempre de 12 px; no PDF, 360 e a letra de 11. A margem da
# escala é a do número mais largo (antes, fixa: «150 mil» saía «50 mil»), e o mês e o número que não cabem são pulados.
W, LETRA, LETRA_PDF = 360, 12, 11
CORES_FIXAS = {"fixos": "#62B5FF", "parcelas": "#FFA23E", "assinaturas": "#B99BFF"}
UNIDADES = ((1e9, " bi"), (1e6, " mi"), (1e3, " mil"))


def passo(x):
    """O niceStep do app.js: 1, 2, 2,5, 5 ou 10 vezes uma potência de 10."""
    if x <= 0:
        return 1
    p = 10 ** math.floor(math.log10(x))
    f = x / p
    return (1 if f <= 1 else 2 if f <= 2 else 2.5 if f <= 2.5 else 5 if f <= 5 else 10) * p


def _sem_zeros(v, casas):
    t = calc.fmt_num(v, casas)
    return t.rstrip("0").rstrip(",") if "," in t else t


def compacto(v):
    """«845», «1,5 mil», «2,3 mi»: o compacto do app.js."""
    a = abs(v)
    u, nome = (1, "") if a < 999.5 else next((x for x in UNIDADES if a >= x[0] * 0.99995), UNIDADES[-1])
    t = _sem_zeros(a / u, 1 if nome else 0)
    return ("−" if v < 0 and t != "0" else "") + t + nome


def eixo(v, st):
    """O número da escala, com as casas que o passo pede (de 2,5 em 2,5: «2,5», e não «2»), para ser o valor da linha."""
    a = abs(v)
    u, nome = next((x for x in UNIDADES if a >= x[0] - 1e-6), (1, ""))
    casas = next((c for c in range(3) if abs(st / u * 10 ** c - round(st / u * 10 ** c)) < 1e-6), 3)
    return ("−" if v < -1e-9 else "") + _sem_zeros(a / u, casas) + nome


def eixo_pct(v, st):
    return eixo(v, st) + "%"


def eixo_h(v, st):
    return eixo(v, st) + " h"


def _salto(textos, vao, letra):
    """De quantos em quantos os textos cabem lado a lado, cada um num vão (1: todos)."""
    return max(1, math.ceil((max((pdf.largura(t, letra, True) for t in textos if t), default=0) + 4) / vao))


def _margem(marcas, letra, ref=""):
    """A margem da escala: a do número mais largo (o da referência também), com o espaço até o gráfico."""
    return math.ceil(max([pdf.largura(t, letra) for _, t in marcas] + [pdf.largura(ref, letra, True)])) + 8


def barras(rotulos, pilhas, H=170, eixo=eixo, ref=None, topo=None, destaque=None, tracejar=(), W=W, letra=LETRA_PDF):
    """Barras empilhadas por mês. pilhas: [[(valor, cor)], ...] de baixo para cima; ref: (valor, texto, cor) numa linha
    tracejada, com o texto na escala; topo: o texto em cima de cada barra; destaque: o índice do mês de agora; tracejar: os
    índices previstos."""
    pr, pt, pb = 6, 16, 20
    n = max(1, len(rotulos))
    mx = max([sum(v for v, _ in p) for p in pilhas] + [ref[0] if ref else 0, 1])
    st = passo(mx / 3)
    alto = math.ceil(mx / st) * st
    y = lambda v: pt + (1 - v / alto) * (H - pt - pb)  # noqa: E731
    marcas = [(k * st, eixo(k * st, st)) for k in range(round(alto / st) + 1)]
    pl = _margem(marcas, letra, ref[1] if ref else "")
    f = []
    for v, t in marcas:
        f.append(("lin", pl, y(v), W - pr, y(v), "linha", 1, False))
        if not ref or abs(y(v) - y(ref[0])) >= letra:  # o número que encostaria no da referência sai
            f.append(("txt", pl - 6, y(v) + 4, t, letra, "mut", "direita", False))
    banda = (W - pl - pr) / n
    bw = min(22, banda * 0.62)
    somas = []
    for i, p in enumerate(pilhas):
        x = pl + i * banda + (banda - bw) / 2
        acc = 0
        for val, cor in p:
            if val <= 0:
                continue
            y0, y1 = y(acc + val), y(acc)  # a cor com ~ no fim: a parte prevista, mais clara
            f.append(("ret", x, y0, bw, max(0.5, y1 - y0), cor.rstrip("~"), 0, 0.45 if i in tracejar or cor.endswith("~") else 1))
            acc += val
        somas.append(acc)
    if ref:
        f.append(("lin", pl, y(ref[0]), W - pr, y(ref[0]), ref[2], 1.4, True))
        f.append(("txt", pl - 6, y(ref[0]) + 4, ref[1], letra, ref[2], "direita", True))
    fim = n - 1 if destaque is None else destaque
    sm, st = _salto(rotulos, banda, letra), _salto(topo or [], banda, letra)
    for i, r in enumerate(rotulos):
        xc = pl + (i + 0.5) * banda
        if topo and topo[i] and (i - fim) % st == 0:  # com o fundo do cartão atrás, para a linha não cortar o número
            f.append(("txt", xc, y(somas[i]) - 4, topo[i], letra, "txt", "centro", True, True))
        if (i - fim) % sm == 0:
            f.append(("txt", xc, H - 6, r, letra, "txt" if i == destaque else "mut", "centro", i == destaque))
    return {"w": W, "h": H, "formas": f}


def divergente(itens, campo="anterior", W=W, letra=LETRA_PDF):
    """O que mais subiu: uma linha por categoria, a barra para a direita quando subiu (vermelha, a que conta no sinal; cinza, a
    que subiu pouco) e para a esquerda (verde) quando caiu, o tanto ao lado. itens: os do _subiu, já na ordem."""
    lh, pt = 24, 4
    H = pt + lh * max(1, len(itens)) + 4
    difs = [i["atual"] - i[campo] for i in itens]
    tanto = [("+" if v > 0 else "−" if v < 0 else "") + calc.fmt_brl(abs(v), 0) for v in difs]
    x0 = min(max(pdf.largura(i["nome"], letra) for i in itens), W * 0.4) + 12
    x1 = W - max(pdf.largura(t, letra, True) for t in tanto) - 12
    meio = (x0 + x1) / 2
    mx = max([abs(v) for v in difs] + [1])
    f = [("lin", meio, pt, meio, H - 4, "linha", 1, False)]
    for k, (i, dif) in enumerate(zip(itens, difs)):
        yc = pt + k * lh + lh / 2
        cor = "bom" if dif < 0 else "ruim" if subiu(i, campo) else "mut"
        f.append(("txt", 0, yc + 4, pdf.cortar(i["nome"], x0 - 8, letra), letra, "txt", "esquerda", False))
        w = (x1 - x0) / 2 * abs(dif) / mx
        if w >= 0.5:
            f.append(("ret", meio if dif > 0 else meio - w, yc - 6, w, 12, cor, 3, 1))
        f.append(("txt", W, yc + 4, tanto[k], letra, cor, "direita", True))
    return {"w": W, "h": H, "formas": f}


def linha(rotulos, valores, H=170, faixa=None, eixo=eixo_pct, cores=None, W=W, letra=LETRA_PDF):
    """Uma linha por mês (None faz um buraco), com a faixa boa (faixa: (de, até)) e o zero; cores: a de cada ponto."""
    pr, pt, pb = 8, 12, 20
    n = max(1, len(rotulos))
    vs = [v for v in valores if v is not None]
    lo = min(vs + [0, faixa[0] if faixa else 0])
    hi = max(vs + [faixa[1] if faixa else 1, 1])
    st = passo((hi - lo) / 3 or 1)
    lo, hi = math.floor(lo / st) * st, math.ceil(hi / st) * st
    y = lambda v: pt + (1 - (v - lo) / ((hi - lo) or 1)) * (H - pt - pb)  # noqa: E731
    marcas = [(lo + k * st, eixo(lo + k * st, st)) for k in range(round((hi - lo) / st) + 1)]
    pl = _margem(marcas, letra)
    x = lambda i: pl + (i + 0.5) * (W - pl - pr) / n  # noqa: E731
    f = []
    if faixa:
        f.append(("ret", pl, y(faixa[1]), W - pl - pr, y(faixa[0]) - y(faixa[1]), "bom", 0, 0.14))
    for v, t in marcas:
        f.append(("lin", pl, y(v), W - pr, y(v), "mut" if abs(v) < 1e-9 else "linha", 1.2 if abs(v) < 1e-9 else 1, False))
        f.append(("txt", pl - 6, y(v) + 4, t, letra, "mut", "direita", False))
    trecho = []
    for i, val in enumerate(valores + [None]):
        if val is None:
            if len(trecho) > 1:
                f.append(("cam", trecho, "a", 2))
            trecho = []
        else:
            trecho.append((x(i), y(val)))
    for i, val in enumerate(valores):
        if val is not None:
            f.append(("cir", x(i), y(val), 3.6, (cores or {}).get(i, "a")))
    sm = _salto(rotulos, (W - pl - pr) / n, letra)
    for i, r in enumerate(rotulos):
        if (i - n + 1) % sm == 0:
            f.append(("txt", x(i), H - 6, r, letra, "mut", "centro", False))
    return {"w": W, "h": H, "formas": f}


def _cortar(t, n):
    """O texto até n letras, com um ponto no lugar do resto (as frases dos indicadores; nos gráficos, o corte é pela largura)."""
    t = str(t)
    return t if len(t) <= n else t[:n - 1].rstrip() + "."


def anel(pct, cor, raio=26, esp=7):
    """O anel do limite usado, com o % no meio."""
    c = raio + esp
    f = [("anel", c, c, raio, esp, 100, "linha")]
    if pct:
        f.append(("anel", c, c, raio, esp, min(100.0, pct), cor))
    f.append(("txt", c, c + 5, _pct(r1(pct or 0)).replace(",0%", "%"), 13, "txt", "centro", True))
    return {"w": 2 * c, "h": 2 * c, "formas": f}


# as cores do tema na página (as variáveis do CSS do relatório) e no papel (sempre claro)
SVG_COR = {"a": "var(--a)", "ruim": "var(--ruim)", "bom": "var(--bom)", "mut": "var(--mut)", "linha": "var(--linha)", "txt": "var(--fg)"}
PDF_COR = {"ruim": "#cf222e", "bom": "#1a7f37", "mut": "#5b6573", "linha": "#e3e7ec", "txt": "#141a22"}


def _svg_cor(c):
    return SVG_COR.get(c) or CORES_FIXAS.get(c) or c


def svg(g, rotulo=""):
    """As formas em SVG (a página do relatório)."""
    e = html.escape
    p = []
    for s in g["formas"]:
        k = s[0]
        if k == "lin":
            _, x1, y1, x2, y2, cor, esp, trac = s
            p.append(f'<line x1="{x1:.1f}" y1="{y1:.1f}" x2="{x2:.1f}" y2="{y2:.1f}" stroke="{_svg_cor(cor)}" stroke-width="{esp}"'
                     + (' stroke-dasharray="5 4"' if trac else "") + "/>")
        elif k == "txt":
            _, x, y, t, tam, cor, al, neg = s[:8]
            anc = {"esquerda": "start", "centro": "middle", "direita": "end"}[al]
            p.append(f'<text x="{x:.1f}" y="{y:.1f}" font-size="{tam}" fill="{_svg_cor(cor)}" text-anchor="{anc}"'
                     + (' font-weight="700"' if neg else "") + (' stroke="var(--card)" stroke-width="4" stroke-linejoin="round" paint-order="stroke"' if s[8:] else "")
                     + f">{e(str(t))}</text>")
        elif k == "ret":
            _, x, y, w, h, cor, raio, op = s
            p.append(f'<rect x="{x:.1f}" y="{y:.1f}" width="{w:.1f}" height="{h:.1f}" rx="{raio}" fill="{_svg_cor(cor)}"'
                     + (f' opacity="{op}"' if op != 1 else "") + "/>")
        elif k == "cam":
            _, pts, cor, esp = s
            p.append(f'<polyline points="{" ".join(f"{x:.1f},{y:.1f}" for x, y in pts)}" fill="none" stroke="{_svg_cor(cor)}" '
                     f'stroke-width="{esp}" stroke-linejoin="round" stroke-linecap="round"/>')
        elif k == "cir":
            _, cx, cy, r, cor = s
            p.append(f'<circle cx="{cx:.1f}" cy="{cy:.1f}" r="{r}" fill="{_svg_cor(cor)}"/>')
        elif k == "anel":
            _, cx, cy, r, esp, pct, cor = s
            comp = 2 * math.pi * r
            p.append(f'<circle cx="{cx}" cy="{cy}" r="{r}" fill="none" stroke="{_svg_cor(cor)}" stroke-width="{esp}"'
                     + (f' stroke-dasharray="{comp * pct / 100:.2f} {comp:.2f}" stroke-linecap="round" transform="rotate(-90 {cx} {cy})"' if pct < 100 else "")
                     + "/>")
    return (f'<svg class="graf" viewBox="0 0 {g["w"]} {g["h"]:.0f}" role="img" aria-label="{e(rotulo)}" '
            f'style="max-width:{g["w"]}px">{"".join(p)}</svg>')


def _rgb(c, cor_app):
    return calc_rgb(cor_app if c == "a" else PDF_COR.get(c) or CORES_FIXAS.get(c) or c)


def calc_rgb(hexa):
    h = str(hexa or "#000000").lstrip("#")
    return tuple(int(h[i:i + 2], 16) / 255 for i in (0, 2, 4)) if len(h) == 6 else (0, 0, 0)


def _clarear(rgb, op):
    return tuple(1 - op * (1 - c) for c in rgb)


def no_pdf(doc, g, x0, y0, cor_app, escala=1.0):
    """As formas no PDF, a partir de (x0, y0), na escala."""
    s = escala

    def X(v):
        return x0 + v * s

    def Y(v):
        return y0 + v * s
    for f in g["formas"]:
        k = f[0]
        if k == "lin":
            _, x1, y1, x2, y2, cor, esp, trac = f
            rgb = _rgb(cor, cor_app)
            if not trac:
                doc.linha(X(x1), Y(y1), X(x2), Y(y2), rgb, esp * s * 0.8)
            else:
                comp = math.hypot(x2 - x1, y2 - y1) or 1
                t = 0.0
                while t < comp:
                    t2 = min(comp, t + 5)
                    doc.linha(X(x1 + (x2 - x1) * t / comp), Y(y1 + (y2 - y1) * t / comp),
                              X(x1 + (x2 - x1) * t2 / comp), Y(y1 + (y2 - y1) * t2 / comp), rgb, esp * s * 0.8)
                    t += 9
        elif k == "txt":
            _, x, y, t, tam, cor, al, neg = f[:8]
            if f[8:]:  # o fundo do papel atrás do número
                larg = pdf.largura(t, tam * s * 0.92, neg) + 3
                doc.retangulo(X(x) - larg / 2, Y(y) - tam * s * 0.76, larg, tam * s * 0.92, fundo=(1, 1, 1))
            doc.texto(X(x), Y(y), str(t), tam * s * 0.92, neg, _rgb(cor, cor_app), al)
        elif k == "ret":
            _, x, y, w, h, cor, raio, op = f
            doc.retangulo(X(x), Y(y), w * s, h * s, fundo=_clarear(_rgb(cor, cor_app), op), raio=raio * s)
        elif k == "cam":
            _, pts, cor, esp = f
            for (a, b), (c, e) in zip(pts, pts[1:]):
                doc.linha(X(a), Y(b), X(c), Y(e), _rgb(cor, cor_app), esp * s)
        elif k == "cir":
            _, cx, cy, r, cor = f
            doc.poligono([(X(cx + r * math.cos(t * math.pi / 8)), Y(cy + r * math.sin(t * math.pi / 8))) for t in range(16)], _rgb(cor, cor_app))
        elif k == "anel":
            _, cx, cy, r, esp, pct, cor = f
            n = max(8, int(64 * pct / 100))
            a0, a1 = -math.pi / 2, -math.pi / 2 + 2 * math.pi * pct / 100
            fora = [(X(cx + (r + esp / 2) * math.cos(a0 + (a1 - a0) * t / n)), Y(cy + (r + esp / 2) * math.sin(a0 + (a1 - a0) * t / n))) for t in range(n + 1)]
            dentro = [(X(cx + (r - esp / 2) * math.cos(a0 + (a1 - a0) * t / n)), Y(cy + (r - esp / 2) * math.sin(a0 + (a1 - a0) * t / n))) for t in range(n, -1, -1)]
            doc.poligono(fora + dentro, _rgb(cor, cor_app))


# ---------------------------------------------------------------- os gráficos do relatório (a mesma ordem da tela)

def _ultimos(meses, n=MESES):
    return meses[-n:]


def blocos(d, g, hoje, uso=None, **tam):
    """Os gráficos do Relatório › Gráficos, na ordem da tela: [{id, titulo, ic, sinal, texto, desenho, legenda, nota,
    vazio, aneis}]. desenho: as formas; vazio: o aviso dos 2 meses no lugar dele. tam: a largura e a letra (W e letra)."""
    out = []
    r = g["renda"]
    ms = r["meses"]
    com = [x for x in ms if x["pct"] is not None]
    out.append({
        "id": "renda", "titulo": "Renda comprometida", "ic": "percent", "sinal": r["sinal"], "texto": texto_renda(r),
        "vazio": "" if len(com) >= 2 else "O gráfico aparece depois de 2 meses de renda.",
        "desenho": barras([MESES_CURTOS[int(x["mes"][5:7]) - 1] for x in ms],
                          [[(x["fixos"] / x["renda"] * 100, "fixos"), (x["parcelas"] / x["renda"] * 100, "parcelas"),
                            (x["assinaturas"] / x["renda"] * 100, "assinaturas")] if x["renda"] > 0 else [] for x in ms],
                          eixo=eixo_pct, ref=(LIMITE_RENDA, f"{calc.fmt_pct(LIMITE_RENDA)}%", "ruim"),
                          topo=[(f"{calc.fmt_num(x['pct'], 0)}%" if x["pct"] is not None else "") for x in ms], destaque=len(ms) - 1, **tam),
        "legenda": [("fixos", "Fixos"), ("parcelas", "Parcelas"), ("assinaturas", "Assinaturas")],
        "nota": f"Da renda de cada mês (menos os descontos na fonte). Vermelho: passou de {calc.fmt_pct(LIMITE_RENDA)}% ou subiu {SUBIDAS} meses seguidos."})
    # 1.174.0 (o dono: "sem esse botão, deve ser dois cards, o que mais subiu no mês anterior e a média dos últimos 3 meses"):
    # como nos Gráficos, um cartão contra o mês anterior (subiu) e outro contra a média de 3 meses (subiu3), cada um com o sinal
    s = g["subiu"]
    mes = MESES_LONGOS[int(s["mes"][5:7]) - 1]
    for campo, bid, titulo, contra in (("anterior", "subiu", "O que mais subiu no mês", "o mês anterior"),
                                       ("media", "subiu3", "O que mais subiu em 3 meses", "a média dos 3 meses antes")):
        rank = sorted(s["itens"], key=lambda x: (-(x["atual"] - x[campo]), x["nome"]))
        rank = [x for x in rank if abs(x["atual"] - x[campo]) >= 0.5]
        if len(rank) > RANKING:
            manter = set(id(x) for x in sorted(rank, key=lambda x: -abs(x["atual"] - x[campo]))[:RANKING])
            rank = [x for x in rank if id(x) in manter]
        n = sum(1 for x in s["itens"] if subiu(x, campo))
        out.append({
            "id": bid, "titulo": titulo, "ic": "trend", "sinal": "ruim" if n else "bom" if s["itens"] else "neutro",
            "texto": (f"{n} {'categoria subiu' if n == 1 else 'categorias subiram'}{'. As 3 maiores' if n > 3 else ''}: {texto_subiu(s, campo)}" if n
                      else "Nenhuma categoria subiu mais de R$ 20 e 10%"),
            "vazio": "" if rank else f"Nenhuma mudança nos gastos de {mes} até o dia {s['dia']}.",
            "desenho": divergente(rank, campo, **tam) if rank else None,
            "legenda": [("ruim", "Subiu")] + ([("mut", "Subiu pouco")] if any(x["atual"] > x[campo] and not subiu(x, campo) for x in rank) else []) + [("bom", "Caiu")],
            "nota": f"{mes.capitalize()} até o dia {s['dia']}, contra {contra} até o mesmo dia. Pela data da compra. Vermelho: subiu pelo menos R$ 20 e 10%.",
            "tabela": [(x["nome"], x["atual"], x["anterior"], x["media"]) for x in rank]})
    sb = g["sobra"]
    ms = sb["meses"]
    seg = {i for i in range(len(ms) - sb["seguidos"], len(ms))} if sb["seguidos"] >= SEGUIDOS_BOM else set()
    cores = {i: "ruim" if x["sobrou"] < 0 else "bom" if i in seg else "a" for i, x in enumerate(ms)}
    out.append({
        "id": "sobra", "titulo": "Quanto sobrou", "ic": "wallet", "sinal": sb["sinal"], "texto": texto_sobra(sb),
        "vazio": "" if sum(1 for x in ms if x["pct"] is not None) >= 2 else "O gráfico aparece depois de 2 meses fechados.",
        "desenho": linha([MESES_CURTOS[int(x["mes"][5:7]) - 1] for x in ms], [x["pct"] for x in ms], faixa=META_SOBRA, cores=cores, **tam),
        "legenda": [("a", "Da renda"), ("bom", f"Meta: {calc.fmt_pct(META_SOBRA[0])}% a {calc.fmt_pct(META_SOBRA[1])}%")],
        "nota": "Os meses fechados: a renda menos os gastos (os aportes contam como sobra)."})
    h = g["horas"]
    if h:
        ms = h["meses"]
        out.append({
            "id": "horas", "titulo": "Horas × previsão", "ic": "clock", "sinal": h["sinal"], "texto": texto_horas(h), "vazio": "",
            "desenho": barras([MESES_CURTOS[int(x["mes"][5:7]) - 1] for x in ms],
                              [[(x["horas"], "a")] + ([(max(0.0, x["previsao"] - x["horas"]), "a~")] if "previsao" in x else []) for x in ms],
                              eixo=eixo_h, ref=(h["estimativa"], f"{horas.fmt_h(h['estimativa'])} h", "mut"),
                              topo=[horas.fmt_h(x.get("previsao", x["horas"])) for x in ms], destaque=len(ms) - 1, **tam),
            "legenda": [("a", "Horas"), ("a~", "Previsão"), ("mut", "Estimativa")],
            "nota": f"No mês de agora, a previsão pela média dos dias úteis. A hora vale {_brl(h['valor'], 2)}."})
    c = g["cartoes"]
    if c["cartoes"]:
        out.append({
            "id": "cartoes", "titulo": "Cartões", "ic": "card", "sinal": c["sinal"], "texto": texto_cartao(c) or "Cadastre o limite em Bancos para ver o uso",
            "vazio": "", "desenho": None, "legenda": [],
            "nota": f"O limite usado: as compras ainda não pagas, as parcelas que vêm também. Vermelho: passou de {calc.fmt_pct(LIMITE_CARTAO)}%.",
            "aneis": [{"nome": x["nome"], "pct": x["pct"], "usado": x["usado"], "limite": x["limite"],
                       "anel": anel(x["pct"], "ruim" if (x["pct"] or 0) > LIMITE_CARTAO else "a") if x["pct"] is not None else None,
                       "faturas": barras([MESES_CURTOS[int(f["mes"][5:7]) - 1] for f in x["faturas"]], [[(max(0.0, f["total"]), "a")] for f in x["faturas"]],
                                         H=120, topo=[compacto(f["total"]) if f["total"] else "" for f in x["faturas"]],
                                         destaque=MESES_FATURA - 2, tracejar=(MESES_FATURA - 1,), **tam),
                       "historico": _historico_uso(uso, x["id"], **tam)} for x in c["cartoes"]]})
    return out


def bloco_saldo(d, hoje, saldos, **tam):
    """1.168.0: o Saldo em caixa do Relatório, com o sinal e a frase do caixa_do_mes (a mesma da tela): o saldo no fim de cada
    mês fechado (saldos: {mes: saldo}, o saldos_fim) e, no último ponto, o previsto para o fim deste; negativo em vermelho."""
    cm = caixa_do_mes(d, hoje)
    pts = list(saldos.items()) + [(cm["mes"], cm["fim"])]
    return {"id": "saldo", "titulo": "Saldo em caixa", "ic": "wallet", "sinal": cm["sinal"], "texto": cm["texto"], "vazio": "",
            "desenho": linha([MESES_CURTOS[int(m[5:7]) - 1] for m, _ in pts], [v for _, v in pts], eixo=eixo,
                             cores={i: "ruim" if v < -0.004 else "a" for i, (_, v) in enumerate(pts)}, **tam),
            "legenda": [], "nota": "No fim de cada mês fechado e, no último ponto, o previsto para o fim deste, pelo que está lançado."}


def bloco_evolucao(d, **tam):
    """1.168.0: a Evolução do patrimônio do Relatório, com o sinal e a frase da variacao_patrimonio (os seus investimentos no
    fim de cada mês); None com menos de 2 meses."""
    evo = evolucao(d)[-MESES:]
    if len(evo) < 2:
        return None
    v = variacao_patrimonio(d)
    return {"id": "evolucao", "titulo": "Evolução do patrimônio", "ic": "trend", "sinal": v["sinal"] if v else "neutro",
            "texto": v["texto"] if v else "", "vazio": "", "legenda": [], "nota": "Os seus investimentos no fim de cada mês.",
            "desenho": linha([MESES_CURTOS[int(p["mes"][5:7]) - 1] for p in evo], [p["valor"] for p in evo], eixo=eixo, **tam)}


def _historico_uso(uso, cid, **tam):
    """O desenho do uso do limite mês a mês; None com menos de 2 meses (1.192.0: sem a frase repetida em cada cartão)."""
    pts = [(m, v[cid]) for m, v in uso_da_tela(uso).items() if cid in v][-MESES:]
    if len(pts) < 2:
        return None
    return linha([MESES_CURTOS[int(m[5:7]) - 1] for m, _ in pts], [p for _, p in pts], H=110,
                 cores={i: "ruim" if p > LIMITE_CARTAO else "a" for i, (_, p) in enumerate(pts)}, **tam)
