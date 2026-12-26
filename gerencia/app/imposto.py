"""1.206.0 (GE-N03, o dono: "e depois todas do gerencia"): os gastos que abatem no Imposto de renda, por pessoa.

A despesa de Saúde ou de Educação guarda o `ir`: {"quem": de quem é o gasto, "doc": o CPF ou CNPJ de quem recebeu, só os
caracteres, "volta": o que o plano devolveu}. Num fixo (a escola, o plano), fica no fixo e vale para todos os meses dele; o
mês que tem o seu `ir` (ou None, que é não abater) vale por si. As mesmas contas do tipoIR, do irDe e do lerDoc do app.js.

As regras são do Perguntas e Respostas do IRPF 2026 da Receita (perguntas 368, 389, 392 e 401): a saúde não tem limite, menos
o que o plano devolveu no ano; a educação vai até o LIMITE por pessoa, e o que passa não serve para outra."""
import re

import calc

LIMITE, ANO_REGRA = 3561.50, 2025  # o limite da educação e o ano dos gastos em que ele vale: conferir todo ano
PAGINA = "https://www.gov.br/receitafederal/pt-br/assuntos/meu-imposto-de-renda/preenchimento/manual-mir/pagamentos-ou-doacoes/despesas-dedutiveis"
SAUDE = re.compile(r"saude|\bmedic[oa]s?\b|dentista|psicolog|hospital")
EDUCACAO = re.compile(r"educa|escola|colegio|faculdade|creche")


def tipo(cat):
    """'saude', 'educacao' ou '' (não abate), pela categoria."""
    if not cat or cat.get("tipo") == "receita":
        return ""
    if cat.get("id") in ("c-saude", "c-educacao"):
        return cat["id"][2:]
    n = calc._sem_acento(cat.get("nome"))
    return "saude" if SAUDE.search(n) else "educacao" if EDUCACAO.search(n) else ""


def _soma(s, pesos):
    r = sum((ord(c) - 48) * p for c, p in zip(s, pesos)) % 11
    return str(0 if r < 2 else 11 - r)


def ler_doc(texto):
    """O CPF ou o CNPJ (o novo, com letras, também) só com os caracteres; '' se não confere."""
    s = re.sub(r"[^0-9A-Z]", "", str(texto or "").upper())
    if len(set(s)) < 2:
        return ""
    if re.fullmatch(r"\d{11}", s):
        d1 = _soma(s[:9], range(10, 1, -1))
        return s if s[9:] == d1 + _soma(s[:9] + d1, range(11, 1, -1)) else ""
    if re.fullmatch(r"[0-9A-Z]{12}\d{2}", s):
        p = [5, 4, 3, 2, 9, 8, 7, 6, 5, 4, 3, 2]
        d1 = _soma(s[:12], p)
        return s if s[12:] == d1 + _soma(s[:12] + d1, [6] + p) else ""
    return ""


def doc_escrito(s):
    if len(s) == 11:
        return f"{s[:3]}.{s[3:6]}.{s[6:9]}-{s[9:]}"
    return f"{s[:2]}.{s[2:5]}.{s[5:8]}/{s[8:12]}-{s[12:]}" if len(s) == 14 else s


def ir_de(l, recs):
    """O `ir` que vale para o lançamento: o dele ou o do fixo."""
    ir = l["ir"] if "ir" in l else (recs.get(l.get("recorrencia")) or {}).get("ir")
    return ir if isinstance(ir, dict) else None


def gastos(d, hoje):
    """[{ano, tipo, quem, doc, nome, valor}]: o que já foi pago e abate, do mais antigo ao mais novo, pelo dia do gasto."""
    cats = {c.get("id"): c for c in d.get("categorias", [])}
    recs = {r.get("id"): r for r in d.get("recorrencias", [])}
    out = []
    for l in sorted(d.get("lancamentos", []), key=lambda x: str(x.get("data") or "")):
        ir, dia = ir_de(l, recs), str(l.get("data") or "")[:10]
        t = tipo(cats.get(l.get("categoria"))) if ir and l.get("tipo") != "receita" and l.get("pago") and not l.get("pulado") else ""
        if not t or not calc.parse_data(dia) or dia > hoje.isoformat():
            continue
        valor = round(calc.num(l.get("valor")) - (max(0, calc.num(ir.get("volta"))) if t == "saude" else 0), 2)
        if valor > 0:
            out.append({"ano": int(dia[:4]), "tipo": t, "quem": str(ir.get("quem") or "").strip(), "doc": ler_doc(ir.get("doc")),
                        "nome": str(l.get("descricao") or "").strip(), "valor": valor})
    return out


def ano_certo(anos, pedido, hoje):
    """O ano pedido, se ele tem gastos; senão, até maio (o prazo da declaração) o ano passado, e depois o deste ano."""
    if pedido in anos:
        return pedido
    quero = hoje.year - 1 if hoje.month <= 5 else hoje.year
    return quero if quero in anos else anos[0] if anos else None


def resumo(d, hoje, ano=None):
    """O cartão do Relatório: None sem nenhum gasto que abate. Por pessoa: a saúde e a educação, uma linha por quem recebeu (o
    mesmo CPF ou CNPJ, senão o mesmo nome), e quanto da educação abate."""
    todos = gastos(d, hoje)
    anos = sorted({g["ano"] for g in todos}, reverse=True)
    ano = ano_certo(anos, ano, hoje)
    if ano is None:
        return None
    pessoas, sem_doc = {}, []
    for g in todos:
        if g["ano"] != ano:
            continue
        p = pessoas.setdefault(calc._sem_acento(g["quem"]), {"nome": g["quem"] or "Falta dizer de quem", "saude": {}, "educacao": {}})
        x = p[g["tipo"]].setdefault(g["doc"] or calc.chave_descricao(g["nome"]) or g["nome"], {"nome": g["nome"], "doc": g["doc"], "valor": 0})
        x["valor"], x["nome"] = round(x["valor"] + g["valor"], 2), g["nome"]
    out = []
    for chave, p in sorted(pessoas.items(), key=lambda kv: (not kv[0], kv[0])):
        grupos = {t: sorted(p[t].values(), key=lambda x: -x["valor"]) for t in ("saude", "educacao")}
        s, e = (round(sum(x["valor"] for x in grupos[t]), 2) for t in ("saude", "educacao"))
        out.append({"nome": p["nome"], "saude": {"total": s, "itens": grupos["saude"]},
                    "educacao": {"total": e, "itens": grupos["educacao"], "abate": min(e, LIMITE), "falta": round(max(0, LIMITE - e), 2)},
                    "abate": round(s + min(e, LIMITE), 2)})
        sem_doc += [x["nome"] for t in grupos.values() for x in t if not x["doc"]]
    return {"ano": ano, "anos": anos, "pessoas": out, "sem_doc": sem_doc, "abate": round(sum(p["abate"] for p in out), 2)}


def frase_educacao(e):
    if e["falta"]:
        return f"Educação: faltam {calc.fmt_brl(e['falta'])} para o limite."
    return f"Educação: abate até {calc.fmt_brl(LIMITE)}, o limite por pessoa."


def linhas(r):
    """O cartão em linhas, iguais na página e no PDF: [(tipo, texto, embaixo, valor)]; tipo: pessoa, item ou nota."""
    out = []
    for p in r["pessoas"]:
        out.append(("pessoa", p["nome"], "", calc.fmt_brl(p["abate"])))
        for t, nome in (("saude", "Saúde"), ("educacao", "Educação")):
            out += [("item", x["nome"], f"{nome} · {doc_escrito(x['doc']) or 'falta o CPF ou CNPJ'}", calc.fmt_brl(x["valor"])) for x in p[t]["itens"]]
        if p["educacao"]["itens"]:
            out.append(("nota", frase_educacao(p["educacao"]), "", ""))
    return out


def notas(r):
    return [f"Os gastos de {r['ano']}, para a declaração de {r['ano'] + 1}: só o que já foi pago, pelo dia do gasto.",
            f"Limite da educação: {calc.fmt_brl(LIMITE)} por pessoa, a regra dos gastos de {ANO_REGRA}.",
            "Quem escolhe o desconto simplificado não usa esses gastos."]


def texto(d, hoje, ano=None):
    """Para o CorrerIA: os totais e o que falta, sem nenhum CPF ou CNPJ."""
    r = resumo(d, hoje, ano)
    if not r or (ano and r["ano"] != ano):
        return {"gastos": [], "aviso": (f"Nenhum gasto de {ano} está marcado como Abate no imposto." if ano else "Nenhum gasto está marcado como Abate no imposto.")
                + " A chave fica no fim da despesa de Saúde ou de Educação."}
    return {"ano_dos_gastos": r["ano"], "declaracao_de": r["ano"] + 1, "anos_com_gastos": r["anos"], "abate_ao_todo": r["abate"],
            "pessoas": [{"nome": p["nome"], "saude": p["saude"]["total"], "educacao": p["educacao"]["total"], "educacao_que_abate": p["educacao"]["abate"],
                         "falta_para_o_limite_da_educacao": p["educacao"]["falta"], "quem_recebeu": [x["nome"] for t in ("saude", "educacao") for x in p[t]["itens"]]}
                        for p in r["pessoas"]],
            "falta_o_cpf_ou_cnpj_de": r["sem_doc"], "regra": " ".join(notas(r)), "pagina_da_receita": PAGINA}
