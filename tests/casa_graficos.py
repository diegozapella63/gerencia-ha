"""1.166.0: a casa inventada dos gráficos (Ana e Beto, Banco Sol e Banco Lua; hoje 13/12/2026), para o test_graficos.py
e o test_tela_graficos.py (o espelho do app.js): seis meses de salário, aluguel, escola, uma assinatura e uma geladeira em
6 vezes no cartão, um aporte, mercado, farmácia, posto e restaurante; e as horas do Salário por hora."""


def l(i, tipo, desc, valor, data, cat, pago=True, **kw):
    o = {"id": i, "tipo": tipo, "descricao": desc, "valor": valor, "data": data, "categoria": cat, "conta": kw.pop("conta", "k-sol"),
         "cartao": kw.pop("cartao", False), "pago": pago, "obs": ""}
    o.update(kw)
    return o


def listas():
    """Seis meses: o salário, o aluguel, a escola, uma assinatura no cartão, uma geladeira em 6 vezes no cartão, um aporte,
    mercado, farmácia, posto e restaurante; e as horas do Salário por hora."""
    lanc = []
    meses = ["2026-07", "2026-08", "2026-09", "2026-10", "2026-11", "2026-12"]
    merc = [600, 650, 700, 640, 720, 900]
    for k, ym in enumerate(meses):
        atual = ym == "2026-12"
        lanc.append(l(f"m{k}", "despesa", "Supermercado Bom Preço", merc[k], f"{ym}-04", "c-mercado"))
        lanc.append(l(f"f{k}", "despesa", "Drogaria Vida", 80 + 10 * k, f"{ym}-06", "c-saude"))
        lanc.append(l(f"p{k}", "despesa", "Posto Estrada", 200 + 20 * k, f"{ym}-08", "c-transporte", conta="k-lua", cartao=True, pago=not atual))
        lanc.append(l(f"r{k}", "despesa", "Restaurante Sabor", 150 - 10 * k, f"{ym}-09", "c-restaurantes"))
    for n, ym in enumerate(["2026-10", "2026-11", "2026-12", "2027-01", "2027-02", "2027-03"]):
        lanc.append(l(f"g{n}", "despesa", f"Geladeira {n + 1}/6", 500, f"{ym}-02", "c-compras", conta="k-lua", cartao=True,
                      pago=ym < "2026-12", grupo="grp-geladeira", parcela=f"{n + 1}/6"))
    rec = [
        {"id": "r-sal", "tipo": "receita", "descricao": "Salário", "valor": 6000, "categoria": "c-salario", "conta": "k-sol", "cartao": False,
         "dia": 5, "freq": "mensal", "inicio": "2026-07"},
        {"id": "r-alu", "tipo": "despesa", "descricao": "Aluguel", "valor": 1800, "categoria": "c-moradia", "conta": "k-sol", "cartao": False,
         "dia": 10, "freq": "mensal", "inicio": "2026-07"},
        {"id": "r-net", "tipo": "despesa", "descricao": "Streaming Mais", "valor": 45, "categoria": "c-assinaturas", "conta": "k-lua",
         "cartao": True, "dia": 15, "freq": "mensal", "inicio": "2026-07"},
        {"id": "r-esc", "tipo": "despesa", "descricao": "Escola", "valor": 900, "categoria": "c-educacao", "conta": "k-sol", "cartao": False,
         "dia": 12, "freq": "mensal", "inicio": "2026-09"},
        {"id": "r-apo", "tipo": "despesa", "descricao": "Guardar", "valor": 300, "categoria": "c-investimentos", "conta": "k-sol", "cartao": False,
         "dia": 6, "freq": "mensal", "inicio": "2026-08", "aporte": True},
    ]
    for ym in meses[:-1]:
        for r in rec:
            if r["inicio"] <= ym:
                x = {k: v for k, v in r.items() if k not in ("dia", "freq", "inicio")}
                x.update({"id": f"{r['id']}-{ym}", "data": f"{ym}-{r['dia']:02d}", "pago": True, "recorrencia": r["id"], "competencia": ym, "obs": ""})
                lanc.append(x)
    cats = [{"id": i, "nome": n, "tipo": t, "cor": c} for i, n, t, c in (
        ("c-mercado", "Mercado", "despesa", "#4ED3A6"), ("c-saude", "Saúde", "despesa", "#FF77A9"), ("c-transporte", "Transporte", "despesa", "#B99BFF"),
        ("c-restaurantes", "Restaurantes", "despesa", "#FFA23E"), ("c-moradia", "Moradia", "despesa", "#62B5FF"),
        ("c-educacao", "Educação", "despesa", "#FF8A65"), ("c-assinaturas", "Assinaturas", "despesa", "#FF5A4F"),
        ("c-compras", "Compras", "despesa", "#B5B9C2"), ("c-investimentos", "Investimentos", "despesa", "#8F9BFF"),
        ("c-salario", "Salário", "receita", "#4ED3A6"))]
    bancos = [{"id": "b-sol", "nome": "Banco Sol", "cor": "#62B5FF", "contas": [{"id": "k-sol", "pessoa": "Ana", "cartao": False}]},
              {"id": "b-lua", "nome": "Banco Lua", "cor": "#B99BFF",
               "contas": [{"id": "k-lua", "pessoa": "Beto", "cartao": True, "fechamento": 25, "vencimento": 5, "limite": 3000}]}]
    horas = [{"id": f"h{k}", "data": dt, "horas": h} for k, (dt, h) in enumerate([
        ("2026-10-15", 150), ("2026-11-20", 165), ("2026-12-01", 7), ("2026-12-02", 7), ("2026-12-03", 6), ("2026-12-04", 7),
        ("2026-12-07", 7), ("2026-12-08", 6), ("2026-12-09", 7), ("2026-12-10", 6), ("2026-12-11", 7)])]
    return {"lancamentos": lanc, "recorrencias": rec, "categorias": cats, "bancos": bancos, "horas": horas,
            "historico": [{"d": "2026-10-31", "total": 10000, "meu": 10000}, {"d": "2026-11-15", "total": 10200, "meu": 10200},
                          {"d": "2026-11-30", "total": 10500, "meu": 10500}]}


AJUSTES = {"hora_on": True, "hora_fixo": "r-sal", "hora_valor": 40, "hora_mes": 160}


def bordas():
    """A mesma casa com os casos de borda, para os dois lados do espelho: a renda acima de 70% (um sofá em 4 vezes no
    cartão), outubro e novembro no vermelho (uma viagem e uma reforma), um ajuste de saldo e um desconto do salário (que
    não são gasto), um gasto sem categoria, duas categorias com o mesmo nome, um nome comprido, mais de 8 categorias
    mudando, um cartão sem limite, um estorno e uma compra pulada no cartão e mais horas em dezembro que a estimativa."""
    x = listas()
    lanc = x["lancamentos"]
    for n, ym in enumerate(["2026-11", "2026-12", "2027-01", "2027-02"]):
        lanc.append(l(f"s{n}", "despesa", f"Sofá {n + 1}/4", 1200, f"{ym}-02", "c-compras", conta="k-lua", cartao=True,
                      pago=ym < "2026-12", grupo="grp-sofa", parcela=f"{n + 1}/4"))
    for k, (ym, v) in enumerate((("2026-10", 60), ("2026-11", 90), ("2026-12", 150))):
        lanc += [l(f"c{k}", "despesa", "Cinema", v, f"{ym}-01", "c-lazer2"),
                 l(f"pr{k}", "despesa", "Presente", 40 * (k + 1), f"{ym}-02", "c-longa"),
                 l(f"pe{k}", "despesa", "Petshop", 100 - 30 * k, f"{ym}-01", "c-pet"),
                 l(f"sc{k}", "despesa", "Sem nome", 20 + 15 * k, f"{ym}-02", "")]
    lanc += [l("v1", "despesa", "Viagem", 4000, "2026-10-20", "c-lazer1"),
             l("v2", "despesa", "Reforma", 4000, "2026-11-20", "c-lazer1"),
             l("v3", "despesa", "Parque", 30, "2026-12-03", "c-lazer1"),
             l("aj", "despesa", "Ajuste do saldo", 999, "2026-12-01", "", ajuste=True),
             l("de", "despesa", "Previdência", 500, "2026-11-05", "c-moradia", desconto=True),
             l("es", "receita", "Estorno", 50, "2026-12-10", "c-compras", conta="k-lua", cartao=True, pago=False),
             l("pu", "despesa", "Pulada", 70, "2026-12-11", "c-compras", conta="k-lua", cartao=True, pago=False, pulado=True),
             l("sl", "despesa", "Loja", 80, "2026-12-06", "c-compras", conta="k-mar", cartao=True, pago=False)]
    x["categorias"] += [{"id": "c-lazer1", "nome": "Lazer", "tipo": "despesa", "cor": "#62B5FF"},
                        {"id": "c-lazer2", "nome": "Lazer", "tipo": "despesa", "cor": "#FFA23E"},
                        {"id": "c-pet", "nome": "Pet", "tipo": "despesa", "cor": "#4ED3A6"},
                        {"id": "c-longa", "nome": "Presentes e lembranças da família", "tipo": "despesa", "cor": "#B99BFF"}]
    x["bancos"].append({"id": "b-mar", "nome": "Banco Mar", "cor": "#4ED3A6",
                        "contas": [{"id": "k-mar", "pessoa": "Carla", "cartao": True, "fechamento": 25, "vencimento": 5}]})
    for h in x["horas"]:
        if h["data"] >= "2026-12":
            h["horas"] = 10
    return x
