"""Guardar para as contas do ano (1.207.0): quanto separar por mês para o que não vence todo mês (IPVA, IPTU, seguro).

Entram os fixos de despesa de Todo ano ou de tantos em tantos meses. Ficam de fora os aportes e o que já sai descontado de um
recebimento. O que entra uma vez por ano (o 13º) desconta da conta quando a pessoa marca, em ajustes.ano_conta; onde o dinheiro
fica guardado é um investimento, em ajustes.ano_inv. As mesmas contas do contasDoAno do app.js.
"""
import math
from datetime import date

import calc

ENTRADAS_MAX = 20


def limpar_ajustes(aj):
    aj["ano_inv"] = aj["ano_inv"][:40] if isinstance(aj.get("ano_inv"), str) else ""
    ids = aj.get("ano_conta") if isinstance(aj.get("ano_conta"), list) else []
    aj["ano_conta"] = list(dict.fromkeys(x for x in ids if isinstance(x, str) and 0 < len(x) <= 40))[:ENTRADAS_MAX]


def _liquido(l):
    return round(calc.num(l.get("valor")) - sum(calc.num(x.get("valor")) for x in calc.descontos_de(l)), 2)


def proxima(r, feitos, hoje):
    """A próxima vez do fixo que falta pagar (ou receber), deste mês em diante; None quando ele já acabou."""
    ym = max(hoje.isoformat()[:7], str(r.get("inicio") or "9999-99")[:7])
    if ym > "9000":
        return None
    for k in range(max(12, calc.meses_fixo(r)) + 1):
        m = calc._ym_mais(ym, k)
        if not calc.ativa_em(r, m):
            continue
        l = feitos.get((r.get("id"), m))
        if l and (l.get("pago") or l.get("pulado")):
            continue
        return {"fixo": r.get("id"), "id": l.get("id") if l else f"v:{r.get('id')}:{m}", "descricao": r.get("descricao") or "",
                "data": str(l.get("data") or "")[:10] if l else calc.data_fixo_ym(r, m).isoformat(),
                "valor": _liquido(l or r), "meses": calc.meses_fixo(r), "entra": r.get("tipo") == "receita"}
    return None


def _de_vez_em_quando(d, hoje, tipo):
    feitos = {(l.get("recorrencia"), l.get("competencia")): l for l in d.get("lancamentos", []) if l.get("recorrencia")}
    out = [proxima(r, feitos, hoje) for r in d.get("recorrencias", [])
           if (r.get("tipo") == "receita") == (tipo == "receita") and calc.meses_fixo(r) > 1 and not r.get("aporte") and not r.get("vinculo")]
    return [x for x in out if x and x["valor"] > 0]


def entradas(d, hoje):
    """O que entra uma vez por ano (ou de tantos em tantos meses): o que pode ajudar nas contas."""
    return sorted(_de_vez_em_quando(d, hoje, "receita"), key=lambda x: (x["data"], x["descricao"]))


def onde(d):
    aj = d.get("ajustes") or {}
    return next((i for i in d.get("investimentos", []) if aj.get("ano_inv") and i.get("id") == aj["ano_inv"] and i.get("titular") != "terceiros"), None)


def resumo(d, hoje=None):
    """None sem nenhuma conta do ano. mes: quanto guardar por mês; falta_mes: tirando o que os aportes para esse investimento
    já guardam, em reais inteiros."""
    hoje = hoje or date.today()
    contas = _de_vez_em_quando(d, hoje, "despesa")
    if not contas:
        return None
    marcadas = set((d.get("ajustes") or {}).get("ano_conta") or [])
    ents = [x for x in entradas(d, hoje) if x["fixo"] in marcadas]
    itens = sorted(contas + ents, key=lambda x: (x["data"], not x["entra"], x["descricao"]))
    por_mes = lambda l: sum(x["valor"] / x["meses"] for x in l)  # noqa: E731
    mes = round(max(0.0, por_mes(contas) - por_mes(ents)), 2)
    inv, guardado, guarda = onde(d), 0.0, 0.0
    if inv:
        guardado = round(calc.valor_hoje(inv, d.get("indices", {}), calc.corrige_valores(d), hoje), 2)
        ym = hoje.isoformat()[:7]
        guarda = round(sum(calc.num(r.get("valor")) / calc.meses_fixo(r) for r in d.get("recorrencias", [])
                           if r.get("aporte") and r.get("investimento") == inv.get("id") and (not r.get("fim") or r["fim"] >= ym)), 2)
        tem = guardado
        for x in itens:
            if x["entra"]:
                tem += x["valor"]
            else:
                x["falta"] = round(max(0.0, x["valor"] - tem), 2)
                tem = max(0.0, tem - x["valor"])
    return {"mes": mes, "ano": round(por_mes(contas) * 12, 2), "entra": round(por_mes(ents) * 12, 2), "inv": inv, "guardado": guardado,
            "guarda": guarda, "falta_mes": math.ceil(round(max(0.0, mes - guarda), 2)), "itens": itens}


def texto(d, hoje):
    """Para a IA (a ferramenta contas_do_ano)."""
    r = resumo(d, hoje)
    if not r:
        return {"aviso": "Nenhuma conta de Todo ano ou de tantos em tantos meses cadastrada. Cadastre o IPVA, o IPTU ou o seguro como fixo, com o Repetir em Todo ano."}
    return {"guardar_por_mes": r["mes"], "contas_por_ano": r["ano"], "entradas_por_ano": r["entra"],
            "onde_guarda": {"id": r["inv"].get("id"), "nome": r["inv"].get("nome"), "guardado": r["guardado"]} if r["inv"] else "não escolhido",
            "ja_guarda_por_mes": r["guarda"], "falta_guardar_por_mes": r["falta_mes"],
            "proximas": [{"fixo": x["fixo"], "descricao": x["descricao"], "data": x["data"], "valor": x["valor"], "repete": calc.cada_meses(x["meses"]),
                          **({"entra": True} if x["entra"] else {"falta": x["falta"]} if "falta" in x else {})} for x in r["itens"]],
            "entradas_que_podem_ajudar": [{"fixo": x["fixo"], "descricao": x["descricao"], "data": x["data"], "valor": x["valor"],
                                           "conta": x["fixo"] in ((d.get("ajustes") or {}).get("ano_conta") or [])} for x in entradas(d, hoje)]}
