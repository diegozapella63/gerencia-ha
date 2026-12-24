"""Salário por hora (1.150.0; o dono: "criar um recurso de poder definir que o recebimento é por hora corrida, então eu vou
ter um fixo que é salário, nas configs (bem parecido com o que fizemos na parte da luz) eu vou indicar quanto ganho por
hora. E conforme eu for aumentando as horas, o valor do salário vai aumentando automaticamente"; "fazer isso ser ativado
via parâmetro, eu poder associar a qual fixo se refere a este processo, a estimativa de horas padrão do mês, exemplo 200
horas"; "a projeção financeira deve levar em médias as horas em dias úteis, então se em 10 dias eu apontei 75 horas, qual a
média por dia e qual a previsão com base em dias úteis (tirando sábado e domingo) para o mês").

As horas lançadas (d["horas"]: {id, data, horas, obs}) de um mês viram o salário do mês seguinte (o dono: as horas de
novembro, o salário de dezembro). No mês de agora, a previsão é a média por dia útil já passado vezes os dias úteis do mês
(sábado, domingo e, desde a 1.165.0, os feriados nacionais fora: calc.dia_util); sem horas ainda, a estimativa do mês. O salário do mês seguinte fica
com a previsão e o deste mês, com as horas do mês passado, enquanto não forem recebidos; o valor padrão do fixo fica com a
estimativa (os meses mais à frente). A mesma conta do app.js (estadoHoras, aplicarHoras): os dois escrevem a mesma coisa."""

import calendar
import copy
import re
from datetime import date, timedelta

import calc

MAX_HORAS = 744  # numa linha: até um mês inteiro (quem lança o total do mês)
MAX_VALOR = 100000.0  # o valor da hora
MAX_MES = 744.0  # a estimativa do mês
MAX_LANCES = 5000
MAX_DIA = 24  # 1.192.0: acima disto numa linha, é o total de vários dias
MAX_FOLGAS = 400  # 1.192.0: os dias marcados com Não trabalhei
MAX_OBS = 200
ESTIMATIVA_PADRAO = 160
AVISO_HORA = "18:00"  # 1.191.0: o aviso das horas do dia
AVISO_DIAS = (1, 2, 3, 4, 5)  # os dias da semana como na tela (0 domingo … 6 sábado): de segunda a sexta
MESES = ["janeiro", "fevereiro", "março", "abril", "maio", "junho", "julho", "agosto", "setembro", "outubro", "novembro", "dezembro"]
OBS_RE = re.compile(r"(?:^| · )?Horas: .*$")
_HM_RE = re.compile(r"(\d{1,3})\s*(?:h|:)\s*(\d{1,2})?\s*(?:min|m)?")
_DATA_RE = re.compile(r"^\d{4}-\d{2}-\d{2}$")
_HORA_RE = re.compile(r"^([01]\d|2[0-3]):[0-5]\d$")  # 1.189.0: o Início e o Fim


def horas_de(v):
    """As horas como a pessoa escreve: «6», «6,5», «7.5», «6:30», «6h30», «6h»; None fora de (0, 744]."""
    if isinstance(v, bool) or v is None:
        return None
    if isinstance(v, (int, float)):
        n = float(v)
    else:
        t = str(v).strip().lower().replace(" ", "")
        m = _HM_RE.fullmatch(t)
        if m:
            mi = int(m.group(2) or 0)
            if mi >= 60:
                return None
            n = int(m.group(1)) + mi / 60
        else:
            n = calc.num_br(t, None)
            if n is None:
                return None
    n = calc._r2(n)
    return n if 0 < n <= MAX_HORAS else None


def fmt_h(h):
    """«7,5», «172» (uma casa, sem o «,0»): o mesmo do fmtH do app.js."""
    x = calc._r2(h)
    x = int(x * 10 + 0.5) / 10 if x >= 0 else -int(-x * 10 + 0.5) / 10
    t = f"{x:.1f}".replace(".", ",")
    return t[:-2] if t.endswith(",0") else t


def fmt_lance(h):
    """1.192.0: «9,25», «7,5», «8»: as horas de uma linha como foram lançadas; o mesmo do horasTxt do app.js (os totais: fmt_h)."""
    return f"{calc._r2(calc.num(h)):.2f}".rstrip("0").rstrip(".").replace(".", ",")


def pausa_txt(n):
    """A pausa como nos botões da tela: «45 min», «1 h», «1h30», «2 h»; o mesmo do pausaTxt do app.js."""
    return f"{n} min" if n < 60 else f"{n // 60}h{n % 60:02d}" if n % 60 else f"{n // 60} h"


def config(d):
    a = d.get("ajustes") or {}
    return {"ligado": a.get("hora_on") is True, "fixo": str(a.get("hora_fixo") or ""),
            "valor": calc.num(a.get("hora_valor")), "estimativa": calc.num(a.get("hora_mes"), ESTIMATIVA_PADRAO)}


def limpar_ajustes(aj):
    """O que vale nos ajustes (o normalizar do server.py)."""
    aj["hora_on"] = aj.get("hora_on") is True
    aj["hora_fixo"] = str(aj.get("hora_fixo") or "")[:40] if isinstance(aj.get("hora_fixo"), str) else ""
    v = aj.get("hora_valor")
    aj["hora_valor"] = calc._r2(float(v)) if isinstance(v, (int, float)) and not isinstance(v, bool) and 0 <= v <= MAX_VALOR else 0
    e = aj.get("hora_mes")
    aj["hora_mes"] = calc._r2(float(e)) if isinstance(e, (int, float)) and not isinstance(e, bool) and 0 <= e <= MAX_MES else ESTIMATIVA_PADRAO
    aj["hora_aviso"] = aj.get("hora_aviso") is True
    h = aj.get("hora_aviso_hora")
    aj["hora_aviso_hora"] = h if isinstance(h, str) and _HORA_RE.match(h) else AVISO_HORA
    ds = aj.get("hora_aviso_dias")
    ds = sorted({x for x in ds if isinstance(x, int) and not isinstance(x, bool) and 0 <= x <= 6}) if isinstance(ds, list) else []
    aj["hora_aviso_dias"] = ds or list(AVISO_DIAS)
    aj["hora_folgas"] = limpar_folgas(aj.get("hora_folgas"))


def limpar_folgas(v):
    """1.192.0: os dias marcados com Não trabalhei (AAAA-MM-DD): só os que existem, sem repetir, em ordem; os últimos MAX_FOLGAS."""
    v = v if isinstance(v, list) else []
    return sorted({x for x in v if isinstance(x, str) and _DATA_RE.match(x) and calc.parse_data(x)})[-MAX_FOLGAS:]


def folgas(d):
    """Os dias marcados com Não trabalhei."""
    v = (d.get("ajustes") or {}).get("hora_folgas")
    return {x for x in v if isinstance(x, str)} if isinstance(v, list) else set()


def hora_de_avisar(aj, agora):
    """1.191.0: hoje é um dos dias escolhidos e já passou do horário do aviso das horas?"""
    if (agora.weekday() + 1) % 7 not in (aj.get("hora_aviso_dias") or AVISO_DIAS):
        return False
    h, m = (int(x) for x in str(aj.get("hora_aviso_hora") or AVISO_HORA).split(":"))
    return (agora.hour, agora.minute) >= (h, m)


def falta_hoje(d, hoje):
    """1.191.0: nenhuma linha de horas com a data de hoje (AAAA-MM-DD)? 1.192.0: o dia marcado com Não trabalhei não falta."""
    return hoje not in folgas(d) and not any(x.get("data") == hoje for x in lances(d))


def limpar_lances(lista):
    """As linhas de horas que valem: o id, a data (AAAA-MM-DD), as horas e a observação; as últimas MAX_LANCES."""
    out = []
    for x in lista if isinstance(lista, list) else []:
        if not isinstance(x, dict) or not _DATA_RE.match(str(x.get("data") or "")) or not calc.parse_data(x["data"]):
            continue
        h = horas_de(x.get("horas"))
        if h is None or not isinstance(x.get("id"), str) or not x["id"]:
            continue
        o = {"id": x["id"][:40], "data": x["data"], "horas": h}
        # 1.189.0: o horário de onde as horas saíram (o Início, o Fim e a Pausa, em minutos), quando vem inteiro
        ini, fim, pausa = str(x.get("ini") or ""), str(x.get("fim") or ""), x.get("pausa")
        if _HORA_RE.match(ini) and _HORA_RE.match(fim) and isinstance(pausa, int) and not isinstance(pausa, bool) and 0 <= pausa <= 600:
            o.update(ini=ini, fim=fim, pausa=pausa)
        obs = " ".join(str(x.get("obs") or "").split())[:MAX_OBS]
        if obs:
            o["obs"] = obs
        out.append(o)
    return out[-MAX_LANCES:]


def lances(d):
    return [x for x in d.get("horas") or [] if isinstance(x, dict)]


def do_mes(d, ym):
    s = 0.0
    for x in lances(d):
        if str(x.get("data") or "")[:7] == ym:
            s += calc.num(x.get("horas"))
    return calc._r2(s)


def uteis(a, m, ate):
    """Os dias úteis (segunda a sexta, sem os feriados nacionais) do dia 1 ao dia `ate` do mês."""
    return sum(1 for dia in range(1, ate + 1) if calc.dia_util(date(a, m, dia)))


def mes_de(d, hoje):
    """As horas do mês de hoje: lançadas, os dias úteis passados (hoje conta quando já tem horas lançadas), a média por dia
    útil e a previsão do mês (a média vezes os dias úteis do mês; sem horas, a estimativa)."""
    c = config(d)
    ym, a, m = hoje.isoformat()[:7], hoje.year, hoje.month
    total = uteis(a, m, calendar.monthrange(a, m)[1])
    feitas = do_mes(d, ym)
    hoje_tem = any(str(x.get("data") or "") == hoje.isoformat() for x in lances(d))
    passados = uteis(a, m, hoje.day - 1) + (1 if calc.dia_util(hoje) and hoje_tem else 0)
    if feitas > 0 and passados > 0:
        media, previsao, fonte = calc._r2(feitas / passados), calc._r2(max(feitas, feitas / passados * total)), "media"
    else:
        media, previsao, fonte = 0.0, calc._r2(max(feitas, c["estimativa"])), "estimativa"
    return {"mes": ym, "horas": feitas, "uteis": passados, "uteis_mes": total, "media": media, "previsao": previsao, "fonte": fonte}


def _fixo(d, c):
    return next((r for r in d.get("recorrencias", []) if isinstance(r, dict) and r.get("id") == c["fixo"] and r.get("tipo") == "receita"), None)


def _entra(d, r, ym):
    """O dia em que o salário daquele mês entra: o do lançamento, se já tem um (e não foi pulado), ou o dia do fixo."""
    x = next((l for l in d.get("lancamentos", []) if isinstance(l, dict) and l.get("recorrencia") == r["id"]
              and l.get("competencia") == ym and not l.get("pulado")), None)
    if x and calc.parse_data(x.get("data")):
        return str(x["data"])[:10]
    return calc.data_fixo_ym(r, ym).isoformat()


def estado(d, hoje=None):
    """Tudo o que a tela e as ferramentas mostram: os ajustes, o fixo, o mês de agora, a previsão e os valores."""
    hoje = hoje or date.today()
    c = config(d)
    r = _fixo(d, c)
    me = mes_de(d, hoje)
    ant = calc._ym_mais(me["mes"], -1)
    h_ant, v = do_mes(d, ant), c["valor"]
    return dict(c, **me, fixo_nome=str((r or {}).get("descricao") or ""), pronto=bool(c["ligado"] and r and v > 0),
                para=calc._ym_mais(me["mes"], 1), entra=_entra(d, r, calc._ym_mais(me["mes"], 1)) if r else "", atual=calc._r2(me["horas"] * v), projetado=calc._r2(me["previsao"] * v),
                anterior={"mes": ant, "horas": h_ant, "valor": calc._r2(h_ant * v)})


def dias_sem_horas(d, hoje=None):
    """1.192.0 (o dono: "mostrar […] se falta apontamento de horas em dia que deveria ter horas apontadas (dias de semana)"): os
    dias úteis sem nenhuma hora lançada, do mais antigo ao mais novo, até ontem. São os deste mês e, enquanto o salário das
    horas do mês passado não foi recebido (nem pulado), os do mês passado também. Ficam de fora os dias até o primeiro com
    horas (quem começou ontem não abre devendo o mês), os marcados com Não trabalhei e o mês com uma linha acima de 24 h (o
    total da semana ou do mês). A mesma conta do diasSemHoras do app.js, que põe também o de hoje depois do horário do aviso."""
    hoje = hoje or date.today()
    c = config(d)
    r = _fixo(d, c)
    com = {str(x.get("data") or "")[:10] for x in lances(d)} - {""}
    if not (c["ligado"] and r and c["valor"] > 0 and com):
        return []
    ym = hoje.isoformat()[:7]
    x = next((l for l in d.get("lancamentos") or [] if isinstance(l, dict) and l.get("recorrencia") == r["id"] and l.get("competencia") == ym), None)
    aberto = calc.ativa_em(r, ym) and not (x and (x.get("pago") or x.get("pulado")))
    totais = {str(x.get("data") or "")[:7] for x in lances(d) if calc.num(x.get("horas")) > MAX_DIA}
    fora, primeiro = com | folgas(d), min(com)
    dia, out = date.fromisoformat((calc._ym_mais(ym, -1) if aberto else ym) + "-01"), []
    while dia < hoje:
        s = dia.isoformat()
        if s > primeiro and s not in fora and s[:7] not in totais and calc.dia_util(dia):
            out.append(s)
        dia += timedelta(days=1)
    return out


def nome_mes(ym):
    return MESES[int(ym[5:7]) - 1]


DIAS_CURTOS = ("seg", "ter", "qua", "qui", "sex", "sáb", "dom")


def apontamento(d, hoje):
    """1.189.0 (o dono: "Apontamento de horas podem aparecer no relatório mediante opção"): as horas lançadas do mês
    passado e do mês de hoje, dia a dia, para o Relatório › Financeiro. Cada mês: o nome, as linhas (o dia, o horário, as
    horas e a observação), o total e o que dá no salário. Sem o Salário por hora ligado, nada."""
    c = config(d)
    if not c["ligado"]:
        return []
    atual = f"{hoje.year:04d}-{hoje.month:02d}"
    antes = f"{hoje.year - (hoje.month == 1):04d}-{12 if hoje.month == 1 else hoje.month - 1:02d}"
    out = []
    for ym in (antes, atual):
        xs = sorted((x for x in lances(d) if str(x.get("data") or "")[:7] == ym), key=lambda x: (str(x.get("data")), str(x.get("ini") or "")))
        if not xs:
            continue
        linhas = []
        for x in xs:
            dt = calc.parse_data(x["data"])
            dia = f"{DIAS_CURTOS[dt.weekday()]}, {dt.day:02d}/{dt.month:02d}" if dt else str(x["data"])
            hor = f"{x['ini']} às {x['fim']}" + (f" ({pausa_txt(x['pausa'])} de pausa)" if x.get("pausa") else "") if x.get("ini") else ""
            linhas.append((dia, hor, fmt_lance(x.get("horas")) + " h", str(x.get("obs") or "")))
        tot = do_mes(d, ym)
        out.append({"mes": f"{nome_mes(ym)} de {ym[:4]}", "linhas": linhas, "total": fmt_h(tot) + " h",
                    "salario": calc.fmt_brl(calc._r2(tot * c["valor"]), 0) if c["valor"] else ""})
    return out


def _dias(n):
    return f"{n} dia útil" if n == 1 else f"{n} dias úteis"


def obs_previsao(e):
    """A linha que o salário do mês seguinte leva na observação (o «Energia: …» da conta de luz)."""
    m = nome_mes(e["mes"])
    if e["fonte"] == "media":
        return (f"Horas: {m}, {fmt_h(e['horas'])} h em {_dias(e['uteis'])} ({fmt_h(e['media'])} h por dia) · "
                f"previsão de {fmt_h(e['previsao'])} h em {_dias(e['uteis_mes'])}")
    if e["horas"] > 0:
        return f"Horas: {m}, {fmt_h(e['horas'])} h até agora · previsão de {fmt_h(e['previsao'])} h pela estimativa"
    return f"Horas: {m}, previsão de {fmt_h(e['previsao'])} h pela estimativa"


def obs_final(ym, h):
    return f"Horas: {nome_mes(ym)}, {fmt_h(h)} h"


def _materializar(r, ym, novo_id):
    """O fixo daquele mês virando um lançamento (o materializar(ocorrencia(r, ym)) do app.js)."""
    a, m = int(ym[:4]), int(ym[5:7])
    o = {"id": novo_id, "tipo": "receita", "descricao": r.get("descricao", ""), "valor": calc.num(r.get("valor")),
         "categoria": r.get("categoria", ""), "conta": r.get("conta", ""), "cartao": bool(r.get("cartao")),
         "data": calc.data_fixo(r, a, m).isoformat(), "pago": False, "obs": r.get("obs", ""),
         "recorrencia": r["id"], "competencia": ym}
    for k in ("aporte", "vinculo", "partes", "descontos"):
        if r.get(k):
            o[k] = copy.deepcopy(r[k])
    return o


def aplicar(d, hoje, novo_id):
    """Põe as horas no salário: o deste mês (as horas do mês passado, se tem alguma) e o do mês seguinte (a previsão), os
    dois enquanto não forem recebidos nem pulados; e o valor padrão do fixo, a estimativa vezes a hora. True se mudou.
    novo_id(): o id de um lançamento novo."""
    e = estado(d, hoje)
    if not e["pronto"]:
        return False
    r = _fixo(d, e)
    alvos = []
    if e["anterior"]["horas"] > 0:
        alvos.append((e["mes"], e["anterior"]["horas"], obs_final(e["anterior"]["mes"], e["anterior"]["horas"])))
    alvos.append((e["para"], e["previsao"], obs_previsao(e)))
    mudou = False
    d.setdefault("lancamentos", [])
    for ym, h, obs in alvos:
        if not calc.ativa_em(r, ym):
            continue
        x = next((l for l in d["lancamentos"] if l.get("recorrencia") == r["id"] and l.get("competencia") == ym), None)
        if x and (x.get("pago") or x.get("pulado")):
            continue
        if not x:
            x = _materializar(r, ym, novo_id())
            d["lancamentos"].append(x)
            mudou = True
        valor = calc._r2(h * e["valor"])
        resto = OBS_RE.sub("", str(x.get("obs") or "")).strip(" ·")
        novo_obs = (resto + " · " if resto else "") + obs
        if x.get("valor") != valor or x.get("obs") != novo_obs:
            x.update(valor=valor, obs=novo_obs)
            mudou = True
    padrao = calc._r2(e["estimativa"] * e["valor"])
    if padrao > 0 and calc.num(r.get("valor")) != padrao:
        r["valor"] = padrao
        mudou = True
    return mudou


def travado(d, l, hoje=None):
    """O lançamento é um mês ainda não recebido do fixo do salário por hora, deste mês em diante (o valor vem das horas;
    o horaTravada do app.js)."""
    e = config(d)
    ym = str(l.get("competencia") or l.get("data") or "")[:7]
    return bool(e["ligado"] and e["fixo"] and l.get("recorrencia") == e["fixo"] and l.get("tipo") == "receita"
                and not l.get("pago") and ym >= (hoje or date.today()).isoformat()[:7])
