"""1.166.0: os gráficos que levam a uma ação (o dono, no estudo dos gráficos dos apps: «gráficos que realmente importam, que
tragam coisas boas ou ruins»): Renda comprometida, O que mais subiu, Quanto sobrou, Horas × previsão e Cartões, com os
sinais; a ferramenta indicadores do CorrerIA (e os números de cada gráfico, com graficos: true); os sinais no agora e no
resumo; o log do uso do limite; o Relatório › Gráficos (a página, a parte da tela e o PDF). Uma casa inventada (Ana e Beto,
Banco Sol e Banco Lua), hoje 13/12/2026."""
import copy
import json
import os
import re
import unittest
import unittest.mock
from datetime import date

from tests import casa_graficos
from tests.base import importar_servidor, ler_pdf, lugares_pdf
S = importar_servidor()
import calc  # noqa: E402
import ferramentas  # noqa: E402
import graficos as G  # noqa: E402
import pdf  # noqa: E402

HOJE = date(2026, 12, 13)


def dados():
    d = S.vazio()
    d.update(copy.deepcopy(casa_graficos.listas()))
    d["ajustes"].update(casa_graficos.AJUSTES)
    return d


l = casa_graficos.l


class TestDados(unittest.TestCase):
    def setUp(self):
        self.d = dados()
        self.g = G.dados(self.d, HOJE)

    def test_renda_comprometida(self):
        r = self.g["renda"]
        self.assertEqual([(x["mes"], x["pct"]) for x in r["meses"]],
                         [("2026-07", 30.0), ("2026-08", 30.8), ("2026-09", 45.8), ("2026-10", 45.8), ("2026-11", 54.1), ("2026-12", 54.1)],
                         "dos meses antes do app nada; o aporte não é fixo comprometido")
        dez = r["meses"][-1]
        self.assertEqual((dez["fixos"], dez["parcelas"], dez["assinaturas"], dez["renda"]), (2700.0, 500.0, 45.0, 6000.0))
        self.assertEqual((r["sinal"], r["motivo"]), ("neutro", ""))
        self.assertEqual(G.texto_renda(r), "R$ 3.245 de R$ 6.000 em fixos, parcelas e assinaturas")

    def test_renda_que_passou_ou_subiu(self):
        self.d["recorrencias"][3]["valor"] = 2000  # a escola mais cara: passou de 70%
        self.d["lancamentos"] = [x for x in self.d["lancamentos"] if x.get("recorrencia") != "r-esc"]
        r = G.dados(self.d, HOJE)["renda"]
        self.assertEqual((r["sinal"], r["motivo"]), ("ruim", "passou"))
        self.assertIn("passou de 70% da renda", G.texto_renda(r))
        d = dados()
        d["lancamentos"] = [x for x in d["lancamentos"] if x.get("grupo") != "grp-geladeira"]
        for i, ym in enumerate(["2026-09", "2026-10", "2026-11", "2026-12"]):  # um fixo a mais a cada mês
            d["recorrencias"].append({"id": f"r-x{i}", "tipo": "despesa", "descricao": f"Curso {i}", "valor": 100, "categoria": "c-educacao",
                                      "conta": "k-sol", "dia": 20, "freq": "mensal", "inicio": ym})
        r = G.dados(d, HOJE)["renda"]
        self.assertEqual((r["sinal"], r["motivo"]), ("ruim", "subiu"), [x["pct"] for x in r["meses"]])
        self.assertIn("subiu 3 meses seguidos", G.texto_renda(r))
        self.assertEqual(G.texto_renda({"meses": [], "motivo": ""}), "")

    def test_quanto_sobrou(self):
        s = self.g["sobra"]
        self.assertEqual([x["mes"] for x in s["meses"]], ["2026-07", "2026-08", "2026-09", "2026-10", "2026-11"], "só os fechados")
        nov = s["meses"][-1]
        self.assertEqual((nov["sobrou"], nov["pct"], nov["aportes"]), (1545.0, 25.8, 300.0), "o aporte conta como sobra")
        self.assertEqual((s["seguidos"], s["sinal"]), (5, "bom"))
        self.assertEqual(G.texto_sobra(s), "Em novembro, sobrou R$ 1.545 (25,8% da renda); 5 meses seguidos sobrando")
        self.d["lancamentos"].append(l("x", "despesa", "Conserto", 2000, "2026-11-20", "c-moradia"))
        s = G.dados(self.d, HOJE)["sobra"]
        self.assertEqual((s["sinal"], s["seguidos"], s["meses"][-1]["sobrou"]), ("ruim", 0, -455.0))
        self.assertEqual(G.texto_sobra(s), "Novembro fechou no vermelho: faltaram R$ 455")
        self.assertEqual(G.texto_sobra({"meses": []}), "")

    def test_o_que_mais_subiu(self):
        s = self.g["subiu"]
        self.assertEqual((s["mes"], s["dia"], s["subindo"], s["sinal"]), ("2026-12", 13, 1, "ruim"))
        merc = next(x for x in s["itens"] if x["cat"] == "c-mercado")
        self.assertEqual((merc["atual"], merc["anterior"], merc["media"]), (900.0, 720.0, 686.67))
        self.assertEqual([x["nome"] for x in s["itens"]][:3], ["Compras", "Educação", "Mercado"], "pelo nome, sem acento")
        self.assertEqual(G.texto_subiu(s), "Mercado +R$ 180")
        self.assertTrue(G.subiu({"atual": 25, "anterior": 0}))
        self.assertFalse(G.subiu({"atual": 1050, "anterior": 1000}), "R$ 50, mas só 5%")
        self.assertFalse(G.subiu({"atual": 15, "anterior": 0}), "menos de R$ 20")
        # a mesma conta da ferramenta comparar_meses (pelo nome da categoria)
        self.assertEqual(ferramentas._gastos_do_mes(self.d, "2026-12", 13)["Mercado"], 900.0)

    def test_horas(self):
        h = self.g["horas"]
        self.assertEqual([x["mes"] for x in h["meses"]], ["2026-10", "2026-11", "2026-12"], "do primeiro mês com horas")
        self.assertEqual((h["previsao"], h["dif_h"], h["dif_valor"], h["sinal"], h["para"]), (146.67, -13.33, -533.2, "ruim", "2027-01"))
        self.assertEqual(G.texto_horas(h), "Previsão de 146,7 h, 13,3 h abaixo da estimativa: o salário de janeiro vem R$ 533 menor")
        self.assertEqual(G.texto_horas(dict(h, dif_h=5.0, dif_valor=200.0)), "Previsão de 146,7 h, 5 h acima da estimativa: o salário de janeiro vem R$ 200 maior")
        self.assertEqual(G.texto_horas(dict(h, dif_h=0.0)), "Previsão de 146,7 h para uma estimativa de 160 h")
        self.assertEqual(G.texto_horas(None), "")
        self.d["ajustes"]["hora_on"] = False
        self.assertIsNone(G.dados(self.d, HOJE)["horas"], "sem o Salário por hora, sem o gráfico")

    def test_cartoes(self):
        c = self.g["cartoes"]
        x = c["cartoes"][0]
        self.assertEqual((x["nome"], x["usado"], x["limite"], x["pct"], c["pior"], c["sinal"]), ("Banco Lua · Beto", 2300.0, 3000.0, 76.7, 76.7, "ruim"))
        self.assertEqual([(f["mes"], f["total"]) for f in x["faturas"]],
                         [("2026-08", 245.0), ("2026-09", 265.0), ("2026-10", 285.0), ("2026-11", 805.0), ("2026-12", 825.0), ("2027-01", 845.0)],
                         "pelo vencimento: a fatura de janeiro, a que ainda está aberta")
        self.assertEqual(G.texto_cartao(c), "Banco Lua · Beto: R$ 2.300 de R$ 3.000, passou de 70%")
        self.assertEqual(G.uso_cartao(self.d, "k-lua"), 2300.0, "a mesma conta do sensor da fatura")
        # sem limite e sem fatura, o cartão não aparece; sem limite, com fatura, aparece sem o %
        self.d["bancos"][1]["contas"][0]["limite"] = 0
        c = G.dados(self.d, HOJE)["cartoes"]
        self.assertEqual((c["cartoes"][0]["pct"], c["pior"], c["sinal"], G.texto_cartao(c)), (None, None, "neutro", ""))
        self.d["bancos"][1]["contas"].append({"id": "k-novo", "pessoa": "Carla", "cartao": True, "fechamento": 1, "vencimento": 8})
        self.assertEqual(len(G.dados(self.d, HOJE)["cartoes"]["cartoes"]), 1)

    def test_sem_nada(self):
        d = S.vazio()
        g = G.dados(d, HOJE)
        self.assertEqual((g["renda"]["meses"], g["sobra"]["meses"], g["subiu"]["itens"], g["horas"], g["cartoes"]["cartoes"]), ([], [], [], None, []))
        self.assertEqual(G.sinais(d, HOJE), [])
        self.assertEqual(G.texto_sinais([]), "")


class TestSinais(unittest.TestCase):
    def test_os_vermelhos_da_renda_da_sobra_e_do_cartao(self):
        d = dados()
        d["lancamentos"].append(l("x", "despesa", "Conserto", 4000, "2026-11-20", "c-moradia"))
        d["recorrencias"][3]["valor"] = 2000
        d["lancamentos"] = [x for x in d["lancamentos"] if x.get("recorrencia") != "r-esc"]
        s = G.sinais(d, HOJE)
        self.assertEqual([x["id"] for x in s], ["renda", "sobra", "cartao"])
        self.assertEqual(s[1]["titulo"], "Novembro fechou no vermelho")
        t = G.texto_sinais(s)
        self.assertTrue(t.startswith("Sinais dos gráficos (precisam de atenção):\n- Renda comprometida em "))
        self.assertIn("- Cartão Banco Lua · Beto com 76,7% do limite: R$ 2.300 de R$ 3.000 usados", t)

    def test_no_agora_e_no_resumo(self):
        d = dados()
        linhas = json.loads(ferramentas.texto_agora(d, HOJE, (), G.sinais(d, HOJE)))["linhas"]
        cart = next(x for x in linhas if x["texto"].startswith("Cartão "))
        self.assertEqual((cart["tom"], cart["tipo"], cart["detalhe"]), ("atrasado", "aviso", "R$ 2.300 de R$ 3.000 usados"))
        antes = S.ler()
        self.addCleanup(lambda: S.salvar(antes, versao=False))
        S.salvar(d, versao=False)
        self.assertIn("Sinais dos gráficos", S.chat_extras(S.ler()))
        self.assertEqual(S.sinais_graficos(S.vazio()), [], "sem lançamentos, nenhum")
        with unittest.mock.patch.object(G, "sinais", side_effect=RuntimeError("x")):
            self.assertEqual(S.sinais_graficos(d), [], "um erro aqui não derruba o agora")
            self.assertNotIn("Sinais dos gráficos", S.chat_extras(d))


class TestIndicadores(unittest.TestCase):
    def test_os_itens_o_mensal_e_o_saldo_previsto(self):
        d = dados()
        uso = {"meses": {"2026-11": {"k-lua": {"pct": 60.0}}, "2026-12": {"k-lua": {"pct": 76.7}, "x": "lixo"}}}
        r = G.indicadores(d, HOJE, uso)
        self.assertEqual((r["app"], r["em"]), ("gerencia", "2026-12-13"))
        self.assertEqual([x["id"] for x in r["itens"]], ["renda_comprometida_pct", "saldo_previsto_mes", "poupanca_pct", "cartao_uso_pct", "categorias_subindo",
                                                         "contas_14_dias", "assinaturas_mes"])
        itens = {x["id"]: x for x in r["itens"]}
        self.assertEqual((itens["renda_comprometida_pct"]["valor"], itens["renda_comprometida_pct"]["sinal"]), (54.1, "neutro"))
        self.assertEqual((itens["poupanca_pct"]["valor"], itens["poupanca_pct"]["sinal"]), (25.8, "bom"))
        self.assertEqual((itens["cartao_uso_pct"]["valor"], itens["cartao_uso_pct"]["sinal"]), (76.7, "ruim"))
        self.assertEqual((itens["categorias_subindo"]["valor"], itens["categorias_subindo"]["detalhe"]), (1, "Mercado +R$ 180"))
        self.assertEqual(itens["saldo_previsto_mes"]["unidade"], "R$")
        # 1.168.0: as contas dos próximos 14 dias (com as atrasadas) e as assinaturas do mês
        c = itens["contas_14_dias"]
        self.assertEqual((c["valor"], c["unidade"], c["sinal"], c["detalhe"]), (3000.0, "R$", "ruim", "3 atrasadas (R$ 3.000)"),
                         "o aluguel, a escola e o aporte de dezembro, não pagos")
        a = itens["assinaturas_mes"]
        self.assertEqual((a["valor"], a["sinal"], a["detalhe"]), (45.0, "neutro", "Streaming Mais R$ 45,00"), "pela data da cobrança, não da fatura")
        self.assertTrue(all(set(x) == {"id", "titulo", "valor", "unidade", "sinal", "detalhe"} for x in r["itens"]))
        m = r["mensal"]
        self.assertEqual(m[0]["mes"], "2026-07", "dos meses antes do app nada")
        dez = m[-1]
        self.assertEqual((dez["mes"], dez["parcial"], dez["mercado"], dez["farmacia"], dez["combustivel"], dez["cartao_uso_pct"]),
                         ("2026-12", True, 900.0, 130.0, 300.0, 76.7), "a farmácia e o posto pela descrição")
        self.assertEqual(m[-2]["cartao_uso_pct"], 60.0)
        self.assertEqual((dez["gasto_total"], dez["receita_total"]), (4630.0, 6000.0),
                         "até o dia 13: o mercado, a farmácia, o posto, o restaurante, a geladeira, o aluguel e a escola (sem o aporte); o salário")
        self.assertEqual((m[-2]["gasto_total"], m[-2]["receita_total"]), (4475.0, 6000.0), "novembro inteiro")
        self.assertNotIn("poupanca_pct", dez, "o mês de agora ainda não fechou")
        self.assertNotIn("categorias", r, "1.168.0: o CorrerIA não lia")
        sp = r["saldo_previsto"]
        self.assertEqual(len(sp["dias"]), 15)
        self.assertEqual(sp["dias"][0]["dia"], "2026-12-13")
        self.assertEqual((sp["atrasado"], sp["dias"][0]["saldo"]), (3000.0, 12085.0),
                         "1.168.0: o caixa (R$ 9.085), o salário de 5/12 que não entrou e as contas atrasadas (R$ 3.000) contam hoje")
        d["lancamentos"] += [l("y1", "despesa", "Dentista", 250, "2026-12-18", "c-saude", pago=False),
                             l("y2", "despesa", "Pago antes", 99, "2026-12-13", "c-saude"),
                             l("y3", "despesa", "Fora", 99, "2027-01-20", "c-saude", pago=False)]
        sp = G.saldo_previsto(d, HOJE)
        self.assertEqual([x["saldo"] for x in sp["dias"][4:7]], [12085.0 - 99, 12085.0 - 99 - 250, 12085.0 - 99 - 250],
                         "o pago de hoje já está no saldo; o dentista no dia 18")
        self.assertNotIn("graficos", r)

    def test_a_categoria_escolhe(self):
        d = dados()
        d["categorias"][1]["indicador"] = "farmacia"   # Saúde conta como farmácia
        d["categorias"][2]["indicador"] = "nenhum"     # Transporte: nem pela descrição
        d["categorias"].append({"id": "c-x", "nome": "Gasolina", "tipo": "despesa", "cor": "#fff"})
        self.assertEqual([G.indicador_de(d, {"categoria": c}) for c in ("c-mercado", "c-saude", "c-x")], ["mercado", "farmacia", "combustivel"],
                         "a escolhida e pelo nome")
        self.assertIsNone(G.indicador_de(d, {"categoria": "c-transporte", "descricao": "Posto Estrada"}))
        self.assertEqual(G.indicador_de(d, {"categoria": "", "descricao": "Abastecimento"}), "combustivel")
        self.assertIsNone(G.indicador_de(d, {"categoria": "", "descricao": ""}))
        self.assertEqual(G.gastos_indicadores(d, "2026-11")["combustivel"], 0.0)

    def test_com_os_graficos_pequeno(self):
        d = dados()
        r = G.indicadores(d, HOJE, {"meses": {"2026-11": {"k-lua": {"pct": 60.0}}, "2026-12": {"k-lua": {"pct": 76.7}}}}, True)
        ids = [x["id"] for x in r["graficos"]]
        self.assertEqual(ids, ["renda_comprometida", "o_que_mais_subiu", "quanto_sobrou", "horas", "cartoes", "fluxo", "saldo_caixa", "patrimonio", "uso_limite"])
        for x in r["graficos"]:
            self.assertEqual(set(x), {"id", "titulo", "pergunta", "sinal", "serie"}, x["id"])
            self.assertLessEqual(len(x["serie"]), 24, x["id"])
        self.assertLess(len(json.dumps(r, ensure_ascii=False, separators=(",", ":")).encode()), 7000, "cabe na conversa")
        pat = next(x for x in r["graficos"] if x["id"] == "patrimonio")
        self.assertEqual(pat["serie"], [{"mes": "2026-10", "valor": 10000}, {"mes": "2026-11", "valor": 10500}])
        self.assertEqual(pat["sinal"], "bom", "1.168.0: subiu")
        self.assertTrue(pat["pergunta"].endswith("; subiu 5% em 1 mês"))
        sc = next(x for x in r["graficos"] if x["id"] == "saldo_caixa")
        self.assertEqual((sc["sinal"], sc["serie"][0], sc["serie"][-1]),
                         ("bom", {"mes": "2026-07", "saldo": 3370}, {"mes": "2026-12", "saldo": 12085, "previsto": True}))
        d["lancamentos"].append(l("big", "despesa", "Reforma", 15000, "2026-12-20", "c-moradia", pago=False))
        sc = next(x for x in G.indicadores(d, HOJE, None, True)["graficos"] if x["id"] == "saldo_caixa")
        self.assertEqual((sc["sinal"], sc["serie"][-1]), ("ruim", {"mes": "2026-12", "saldo": -2915, "previsto": True, "negativo_em": "2026-12-20"}))
        sem = G.indicadores(S.vazio(), HOJE, None, True)
        self.assertEqual(([x["id"] for x in sem["itens"]], [x["id"] for x in sem["graficos"]]), ([], ["renda_comprometida", "o_que_mais_subiu", "quanto_sobrou", "fluxo"]))

    def test_pela_ferramenta(self):
        self.assertIn("indicadores", [x["nome"] for x in ferramentas.lista()])
        antes = S.ler()
        self.addCleanup(lambda: S.salvar(antes, versao=False))
        S.salvar(dados(), versao=False)
        S.CORRERIA_USO.pop("ultimo", None)
        r = json.loads(S.usar_ferramenta({"nome": "indicadores", "argumentos": {}, "cliente": "CorrerIA"})["texto"])
        self.assertEqual((r["app"], "graficos" in r), ("gerencia", False))
        self.assertNotIn("ultimo", S.CORRERIA_USO, "sem os gráficos, não conta como uso (as rondas pedem sempre)")
        r = json.loads(S.usar_ferramenta({"nome": "indicadores", "argumentos": {"graficos": True}, "cliente": "CorrerIA"})["texto"])
        self.assertIn("graficos", r)
        self.assertEqual(S.CORRERIA_USO["ultimo"]["nome"], "indicadores")
        with self.assertRaises(LookupError):
            ferramentas.chamar("indicadores", {}, S.ler())  # só o servidor responde


class TestSaldoContasEPatrimonio(unittest.TestCase):
    """1.168.0 (o dono: «pode fazer o 1, 2, 3, 4, 5, 6», do estudo dos 8 apps): o Saldo em caixa e a Evolução do patrimônio
    com o sinal e a frase; as contas dos próximos 14 dias e as assinaturas do mês nos indicadores do CorrerIA."""

    def test_o_caixa_do_mes(self):
        d = dados()
        self.assertEqual(G.caixa_do_mes(d, HOJE), {"mes": "2026-12", "fim": 12085.0, "negativo_em": None, "sinal": "bom",
                                                   "texto": "O caixa fecha o mês positivo"})
        d["lancamentos"].append(l("big", "despesa", "Reforma da casa", 15000, "2026-12-20", "c-moradia", pago=False))
        self.assertEqual(G.caixa_do_mes(d, HOJE), {"mes": "2026-12", "fim": -2915.0, "negativo_em": "2026-12-20", "sinal": "ruim",
                                                   "texto": "O caixa fica negativo em 20/12"})
        d["lancamentos"].append(l("ant", "receita", "Reembolso", 3000, "2026-12-19", "c-salario"))  # já pago, com a data à frente
        self.assertEqual(G.caixa_do_mes(d, HOJE)["fim"], 85.0, "o pago com a data à frente entra no dia dele, uma vez só")
        self.assertEqual(G.caixa_do_mes(d, HOJE)["sinal"], "bom")
        d["lancamentos"].pop()
        d["ajustes"].update({"mes_fecha": "dia", "mes_dia": 15})  # o mês do caixa acaba em 15/12: a reforma fica para o outro
        self.assertEqual(G.caixa_do_mes(d, HOJE), {"mes": "2026-11", "fim": 12085.0, "negativo_em": None, "sinal": "bom",
                                                   "texto": "O caixa fecha o mês positivo"})

    def test_1_192_o_que_foi_pago_antes_de_vencer_ja_saiu(self):
        d = dados()
        d["lancamentos"].append(l("bol", "despesa", "Boleto", 900, "2026-12-28", "c-moradia", pago_em="2026-12-13"))
        dias = {x["dia"]: x["saldo"] for x in G.saldo_previsto(d, HOJE)["dias"]}
        sem = {x["dia"]: x["saldo"] for x in G.saldo_previsto(dados(), HOJE)["dias"]}
        self.assertEqual({round(sem[k] - dias[k], 2) for k in dias}, {900.0}, "hoje e em todos os dias, uma vez só")
        self.assertEqual(calc.caixa(d, HOJE)["saldo"], calc.caixa(dados(), HOJE)["saldo"] - 900)

    def test_1_192_o_estorno_no_cartao_e_um_gasto_a_menos(self):
        d = dados()
        contas, cfg = calc.mapa_contas(d), calc.fecha_cfg(d)
        antes, gastos = G._movs(d, ["2027-01"], cfg, contas)["2027-01"], G.gastos_indicadores(d, "2026-12")
        d["lancamentos"].append(l("es", "receita", "Estorno", 50, "2026-12-10", "c-compras", conta="k-lua", cartao=True, pago=False))
        depois = G._movs(d, ["2027-01"], cfg, contas)["2027-01"]
        self.assertEqual((depois["renda"], depois["gastos"]), (antes["renda"], antes["gastos"] - 50), "na fatura de janeiro")
        g = G.gastos_indicadores(d, "2026-12")
        self.assertEqual((g["receita_total"], g["gasto_total"]), (gastos["receita_total"], gastos["gasto_total"] - 50), "pela data, em dezembro")
        so = dict(dados(), lancamentos=[d["lancamentos"][-1]], recorrencias=[])
        self.assertEqual(G._movs(so, ["2027-01"], cfg, contas)["2027-01"]["renda"], 50, "maior que as compras: o que sobra é entrada")

    def test_as_contas_de_14_dias(self):
        d = dados()
        dia3 = date(2026, 12, 3)
        self.assertEqual(G.contas_14_dias(d, dia3, G.saldo_previsto(d, dia3)),
                         {"id": "contas_14_dias", "titulo": "Contas em 14 dias", "valor": 3000.0, "unidade": "R$", "sinal": "bom",
                          "detalhe": "Guardar 06/12 R$ 300, Aluguel 10/12 R$ 1.800, Escola 12/12 R$ 900"}, "nada atrasado e o caixa cobre")
        d["lancamentos"].append(l("gas", "despesa", "Gás de cozinha", 90, "2026-12-15", "c-moradia", pago=False))
        self.assertTrue(G.contas_14_dias(d, dia3, G.saldo_previsto(d, dia3))["detalhe"].endswith("Escola 12/12 R$ 900 e mais 1"))
        d["lancamentos"].append(l("big", "despesa", "Reforma da casa", 15000, "2026-12-20", "c-moradia", pago=False))
        c = G.contas_14_dias(d, HOJE, G.saldo_previsto(d, HOJE))
        self.assertEqual((c["valor"], c["sinal"], c["detalhe"]),
                         (18090.0, "ruim", "3 atrasadas (R$ 3.000); o caixa fica negativo em 20/12; Gás de cozinha 15/12 R$ 90, Reforma da casa 20/12 R$ 15.000"))
        sem = G.contas_14_dias(S.vazio(), HOJE, G.saldo_previsto(S.vazio(), HOJE))
        self.assertEqual((sem["valor"], sem["sinal"], sem["detalhe"]), (0.0, "bom", "nenhuma conta vence nos próximos 14 dias"))

    def test_as_assinaturas_do_mes(self):
        d = dados()
        for k in range(5):
            d["recorrencias"].append({"id": f"r-a{k}", "tipo": "despesa", "descricao": f"Serviço {k}", "valor": 10 + k, "categoria": "c-assinaturas",
                                      "conta": "k-sol", "dia": 3, "freq": "mensal", "inicio": "2026-12"})
        a = next(x for x in G.indicadores(d, HOJE)["itens"] if x["id"] == "assinaturas_mes")
        self.assertEqual((a["valor"], a["detalhe"]), (105.0, "Streaming Mais R$ 45,00, Serviço 4 R$ 14,00, Serviço 3 R$ 13,00, Serviço 2 R$ 12,00 e mais 2"))
        d["recorrencias"] = [r for r in d["recorrencias"] if r.get("categoria") != "c-assinaturas"]
        d["lancamentos"] = [x for x in d["lancamentos"] if x.get("categoria") != "c-assinaturas"]
        self.assertNotIn("assinaturas_mes", [x["id"] for x in G.indicadores(d, HOJE)["itens"]], "sem assinaturas, sem o item")

    def test_a_variacao_do_patrimonio(self):
        d = {"historico": [{"d": "2025-11-20", "meu": 9500}, {"d": "2025-12-13", "meu": 10000, "total": 12000, "terceiros": 2000},
                           {"d": "2026-06-01", "meu": 9800}, {"d": "2026-12-13", "meu": 9000, "total": 12600, "terceiros": 3600},
                           {"d": "lixo"}, "lixo"]}
        self.assertEqual(G.variacao_patrimonio(d), {"pct": -10.0, "meses": 12, "sinal": "ruim", "texto": "Caiu 10% em 12 meses"})
        self.assertEqual(G.variacao_patrimonio(d, "total")["texto"], "Subiu 5% em 12 meses")
        self.assertEqual(G.variacao_patrimonio(d, "terceiros")["texto"], "Subiu 80% em 12 meses")
        igual = {"historico": [{"d": "2026-01-10", "total": 500}, {"d": "2026-12-13", "total": 500}]}
        self.assertEqual(G.variacao_patrimonio(igual), {"pct": 0.0, "meses": 11, "sinal": "neutro", "texto": "Ficou igual em 11 meses"},
                         "sem o meu, o total; com menos de um ano, desde o primeiro")
        for h in ([], [{"d": "2026-12-01", "meu": 1}], [{"d": "2026-12-01", "meu": 1}, {"d": "2026-12-13", "meu": 2}],
                  [{"d": "2026-01-01", "meu": 0}, {"d": "2026-12-13", "meu": 2}]):
            self.assertIsNone(G.variacao_patrimonio({"historico": h}), h)


class TestCategoriaNoCorrerIA(unittest.TestCase):
    def test_editar_categoria(self):
        d = dados()
        t, mudou = ferramentas.chamar("editar_categoria", {"categoria": "c-saude", "indicador": "farmacia"}, d)
        self.assertTrue(mudou)
        self.assertIn("no CorrerIA: farmácia", t)
        self.assertEqual(d["categorias"][1]["indicador"], "farmacia")
        ferramentas.chamar("editar_categoria", {"categoria": "c-saude", "indicador": "automatico"}, d)
        self.assertNotIn("indicador", d["categorias"][1])
        with self.assertRaises(ferramentas.ErroFerramenta):
            ferramentas.chamar("editar_categoria", {"categoria": "c-saude", "indicador": "padaria"}, d)
        with self.assertRaises(ferramentas.ErroFerramenta):
            ferramentas.chamar("editar_categoria", {"categoria": "c-salario", "indicador": "mercado"}, d)


class TestUsoDoLimite(unittest.TestCase):
    def test_registrar(self):
        g = G.dados(dados(), HOJE)
        uso = {}
        self.assertTrue(G.registrar_uso(uso, g, HOJE))
        self.assertEqual(uso["meses"]["2026-12"]["k-lua"], {"pct": 76.7, "pico": 76.7, "usado": 2300.0, "limite": 3000.0})
        self.assertFalse(G.registrar_uso(uso, g, HOJE), "igual: não grava de novo")
        g["cartoes"]["cartoes"][0].update(pct=50.0, usado=1500.0)
        self.assertTrue(G.registrar_uso(uso, g, HOJE))
        self.assertEqual(uso["meses"]["2026-12"]["k-lua"]["pico"], 76.7, "o maior do mês fica")
        uso["meses"].update({f"20{20 + k // 12}-{k % 12 + 1:02d}": {"k-lua": {"pct": 1.0}} for k in range(40)})
        self.assertTrue(G.registrar_uso(uso, g, HOJE))
        self.assertEqual(len(uso["meses"]), 36, "36 meses")
        self.assertEqual(G.uso_da_tela(uso, {"k-lua"})["2026-12"], {"k-lua": 50.0})
        self.assertEqual(G.uso_da_tela({"meses": {"2026-01": "x", "2026-02": {"k": {"pct": "x"}}}}), {})
        lixo = {"meses": []}
        self.assertFalse(G.registrar_uso(lixo, G.dados(S.vazio(), HOJE), HOJE))
        self.assertEqual(lixo, {"meses": {}})

    def test_no_arquivo(self):
        antes = S.ler()
        self.addCleanup(lambda: S.salvar(antes, versao=False))
        if os.path.exists(S.CARTOES_USO_ARQ):
            os.remove(S.CARTOES_USO_ARQ)
        self.assertEqual(S.uso_ler(), {})
        self.assertTrue(S.uso_registrar(dados(), HOJE))
        self.assertFalse(S.uso_registrar(dados(), HOJE))
        self.assertEqual(S.uso_ler()["meses"]["2026-12"]["k-lua"]["pct"], 76.7)
        if os.name != "nt":
            self.assertEqual(os.stat(S.CARTOES_USO_ARQ).st_mode & 0o777, 0o600)
        with open(S.CARTOES_USO_ARQ, "w", encoding="utf-8") as f:
            f.write("[1]")
        self.assertEqual(S.uso_ler(), {})
        with unittest.mock.patch.object(G, "registrar_uso", side_effect=RuntimeError("x")):
            self.assertFalse(S.uso_registrar(dados(), HOJE), "um erro aqui não derruba a rotina")
        with unittest.mock.patch.object(S.os, "chmod", side_effect=OSError("x")):
            os.remove(S.CARTOES_USO_ARQ)
            self.assertTrue(S.uso_registrar(dados(), HOJE))


class TestDesenho(unittest.TestCase):
    def test_svg_e_pdf_de_cada_forma(self):
        d = dados()
        g = G.dados(d, HOJE)
        bl = G.blocos(d, g, HOJE, {"meses": {"2026-11": {"k-lua": {"pct": 72.0}}, "2026-12": {"k-lua": {"pct": 76.7}}}})
        self.assertEqual([b["id"] for b in bl], ["renda", "subiu", "subiu3", "sobra", "horas", "cartoes"], "1.174.0: com o subiu3")
        self.assertTrue(bl[5]["aneis"][0]["historico"]["formas"])
        import pdf
        doc = pdf.Documento("x", deitada=True)
        for b in bl:
            for des in [b["desenho"]] + [y for a in b.get("aneis", []) for y in (a["anel"], a["faturas"], a["historico"])]:
                if des:
                    s = G.svg(des, b["titulo"])
                    self.assertTrue(s.startswith('<svg class="graf" viewBox="0 0 '), b["id"])
                    G.no_pdf(doc, des, 10, 10, "#55AAFF", 0.8)
        self.assertTrue(doc.bytes().startswith(b"%PDF"))
        cheio = G.anel(100, "a")
        self.assertNotIn("stroke-dasharray", G.svg(cheio))
        self.assertEqual(len(G.anel(0, "a")["formas"]), 2, "vazio, só o fundo e o %")
        self.assertIn("<polyline", G.svg(G.linha(["a", "b", "c", "d"], [1, None, 3, 4])), "um buraco no meio da linha")
        self.assertEqual((G.passo(0), G.passo(7), G.passo(23), G.passo(0.3)), (1, 10, 25, 0.5))
        self.assertEqual((G.compacto(845), G.compacto(1000), G.compacto(-1500)), ("845", "1 mil", "−1,5 mil"))
        self.assertEqual(G.nome_mes("2026-12"), "dezembro de 2026")
        self.assertEqual(G.calc_rgb("x"), (0, 0, 0))

    def test_muitas_categorias_e_vazio(self):
        d = dados()
        for k in range(12):
            d["categorias"].append({"id": f"c-{k}", "nome": f"Categoria {k} com um nome bem comprido", "tipo": "despesa", "cor": "#123456"})
            d["lancamentos"].append(l(f"z{k}", "despesa", "Coisa", 30 + k, "2026-12-03", f"c-{k}"))
        b = G.blocos(d, G.dados(d, HOJE), HOJE)[1]
        self.assertEqual(len(b["tabela"]), G.RANKING)
        self.assertIn("Categoria 11 com um nome…", G.svg(b["desenho"]), "1.192.0: cortado pela largura, com as reticências")
        self.assertNotIn("bem comprido", G.svg(b["desenho"]))
        largo = G.blocos(d, G.dados(d, HOJE), HOJE, W=900, letra=G.LETRA)[1]
        self.assertIn("Categoria 11 com um nome bem comprido", G.svg(largo["desenho"]), "na tela larga, inteiro")
        v = G.blocos(S.vazio(), G.dados(S.vazio(), HOJE), HOJE)
        self.assertEqual([x["id"] for x in v], ["renda", "subiu", "subiu3", "sobra"])
        self.assertTrue(all(x["vazio"] for x in v))


class TestRelatorio(unittest.TestCase):
    def setUp(self):
        antes = S.ler()
        self.addCleanup(lambda: S.salvar(antes, versao=False))

    def test_pagina_parte_e_pdf(self):
        S.salvar(dados(), versao=False)
        uso = {"meses": {"2026-11": {"k-lua": {"pct": 72.0}}, "2026-12": {"k-lua": {"pct": 76.7}}}}
        h = S.gerar_relatorio_graficos(S.ler(), "escuro", uso=uso).decode()
        self.assertIn('data-theme="dark"', h)
        self.assertNotIn("Relatório de gráficos", h, "1.173.2: o título é só Relatório")
        for t in ("<h1>Relatório</h1>", "<title>Relatório · GerencIA</title>", "Renda comprometida", "O que mais subiu", "Quanto sobrou", "Horas × previsão", "Cartões",
                  "Fluxo de caixa mensal", "Saldo em caixa", "Evolução do patrimônio", 'class="sin ruim"', "Baixar PDF"):
            self.assertIn(t, h)
        pos = [h.index(f"</span>{t}</span>") for t in ("Fluxo de caixa mensal", "Saldo em caixa", "Evolução do patrimônio")]
        self.assertEqual(pos, sorted(pos), "na ordem da tela")
        evo = S.dados_relatorio_graficos(S.ler())["fim"][-1]
        self.assertEqual(evo["id"], "evolucao")
        self.assertIn(f'<p class="gtx">{evo["texto"]}</p>', h, "1.168.0: a Evolução com a frase (o ponto de hoje, sem investimentos)")
        self.assertNotIn("Divisão do patrimônio", h)
        p = S.gerar_relatorio_graficos(S.ler(), "claro", parte=True).decode()
        self.assertTrue(p.startswith("<style>:host"))
        self.assertIn('data-escolhas="{&quot;pdf&quot;: &quot;graficos-', p)
        self.assertNotIn("O uso do limite mês a mês aparece depois de 2 meses.", p, "1.192.0: sem a frase repetida em cada cartão")
        self.assertIn('<main class="relatorio" ', S.gerar_relatorio_graficos(S.ler(), None, parte=True).decode())
        b = S.gerar_relatorio_graficos_pdf(S.ler(), uso)
        tx = [t for pg in ler_pdf(b) for t in pg]
        self.assertNotIn("Relatório de gráficos", tx)
        for t in ("Relatório", "Renda comprometida", "O que mais subiu no mês", "Quanto sobrou", "Cartões", "Fluxo de caixa mensal",
                  "Saldo em caixa", "Evolução do patrimônio", evo["texto"], "Atenção"):
            self.assertIn(t, tx)
        r = S.dados_relatorio_graficos(S.ler())
        self.assertEqual([n for n, _ in r["resumo"]], ["Saldo em caixa", f"Saiu em {G.MESES_LONGOS[date.today().month - 1]}", "Renda comprometida", "Quanto sobrou", "Uso do limite"][:len(r["resumo"])])

    def test_apontamento_de_horas_com_a_opcao(self):
        # 1.189.0 (o dono: "Apontamento de horas podem aparecer no relatório mediante opção"): só com horas=1
        d = dados()
        d["ajustes"]["hora_on"] = True
        hj = date.today()
        d["horas"] = [{"id": "ha", "data": hj.isoformat(), "horas": 9, "ini": "07:30", "fim": "17:30", "pausa": 60, "obs": "Projeto Azul"}]
        S.salvar(d, versao=False)
        sem = S.gerar_relatorio_graficos(S.ler(), "claro", parte=True).decode()
        self.assertNotIn("Horas de ", sem, "desligada de início")
        com = S.gerar_relatorio_graficos(S.ler(), "claro", parte=True, com_horas=True).decode()
        self.assertIn("</span>Horas de ", com)
        self.assertIn("<td>07:30 às 17:30 (1 h de pausa)</td><td class=n>9 h</td><td>Projeto Azul</td>", com)
        tx = [t for pg in ler_pdf(S.gerar_relatorio_graficos_pdf(S.ler(), None, com_horas=True)) for t in pg]
        self.assertTrue(any(t.startswith("Horas de ") for t in tx) and "9 h" in tx and any(t.startswith("Total: 9 h") for t in tx), tx[-12:])
        self.assertFalse(any(t.startswith("Horas de ") for t in ler_pdf(S.gerar_relatorio_graficos_pdf(S.ler()))[-1]))

    def test_sem_nada_e_muitos_cartoes(self):
        S.salvar(S.vazio(), versao=False)
        self.assertIn("Os gráficos aparecem com o primeiro lançamento", S.gerar_relatorio_graficos(S.ler()).decode())
        self.assertIn("Os gráficos aparecem com o primeiro lançamento no Caixa.", [t for pg in ler_pdf(S.gerar_relatorio_graficos_pdf(S.ler())) for t in pg])
        self.assertEqual(S.dados_relatorio_graficos(S.ler())["blocos"], [], "sem nada, só o aviso")
        self.assertEqual(S.dados_relatorio_graficos(S.ler())["fim"], [], "nem o Saldo em caixa nem a Evolução")
        d = dados()
        for k in range(5):  # muitos cartões: o PDF vira a página
            d["bancos"].append({"id": f"b{k}", "nome": f"Banco {k}", "contas": [{"id": f"k{k}", "pessoa": "Carla", "cartao": True, "fechamento": 3,
                                                                                 "vencimento": 10, "limite": 1000}]})
            d["lancamentos"].append(l(f"cc{k}", "despesa", "Loja", 100, "2026-12-01", "c-compras", pago=False, conta=f"k{k}", cartao=True))
        d["historico"] = [{"d": f"2026-{m:02d}-28", "meu": 1000 * m} for m in range(1, 12)]
        S.salvar(d, versao=False)
        self.assertGreater(len(ler_pdf(S.gerar_relatorio_graficos_pdf(S.ler()))), 1)


class TestRelatorioComOsSinais(unittest.TestCase):
    """1.168.0: o Saldo em caixa e a Evolução do patrimônio no Relatório › Gráficos, com o sinal e a frase da tela."""

    def setUp(self):
        antes = S.ler()
        self.addCleanup(lambda: S.salvar(antes, versao=False))

    def test_o_saldo_e_a_evolucao(self):
        r = S.dados_relatorio_graficos(dados(), hoje=HOJE)
        self.assertEqual([(b["id"], b["sinal"], b["texto"]) for b in r["fim"]],
                         [("saldo", "bom", "O caixa fecha o mês positivo"), ("evolucao", "bom", "Subiu 5% em 1 mês")])
        self.assertEqual(len(r["fim"][0]["desenho"]["formas"]) > 6, True)
        d = dados()
        d["lancamentos"].append(l("big", "despesa", "Reforma da casa", 15000, "2026-12-20", "c-moradia", pago=False))
        r2 = S.dados_relatorio_graficos(d, hoje=HOJE)
        self.assertEqual((r2["fim"][0]["sinal"], r2["fim"][0]["texto"]), ("ruim", "O caixa fica negativo em 20/12"))
        n = lambda x: sum(1 for b in x["blocos"] + x["fim"] if b["sinal"] == "ruim")  # noqa: E731
        self.assertEqual(n(r2), n(r) + 1)
        self.assertEqual(r2["contagem"], f"{n(r2)} sinais pedem atenção", "o caixa negativo conta")
        self.assertIn("ruim", [c for f in r2["fim"][0]["desenho"]["formas"] if f[0] == "cir" for c in [f[4]]], "o ponto negativo em vermelho")

    def test_na_pagina_e_no_pdf(self):
        hoje = date.today()
        d = dados()
        d["lancamentos"].append(l("big", "despesa", "Reforma da casa", 10 ** 6, hoje.isoformat(), "c-moradia", pago=False))
        S.salvar(d, versao=False)
        frase = f"O caixa fica negativo em {hoje:%d/%m}"
        h = S.gerar_relatorio_graficos(S.ler(), "claro").decode()
        sec = h[h.index("</span>Saldo em caixa</span>"):]
        self.assertIn(frase, sec[:sec.index("</section>")])
        self.assertIn('class="sin ruim">Atenção', sec[:sec.index("</section>")])
        tx = [t for pg in ler_pdf(S.gerar_relatorio_graficos_pdf(S.ler())) for t in pg]
        self.assertIn(frase, tx)


class TestDesenho1192(unittest.TestCase):
    """1.192.0 (a revisão final): a escala que não corta, a letra de 12, o passo de 2,5 e os Cartões que cabem na folha."""

    @staticmethod
    def caixa(t, x, tam, al, neg):
        w = pdf.largura(t, tam, neg)
        x0 = x - {"esquerda": 0, "centro": w / 2, "direita": w}[al]
        return x0, x0 + w

    def test_o_numero_da_escala_e_o_da_linha(self):
        self.assertEqual([G.eixo(v, 2.5) for v in (0, 2.5, 5, 7.5, 10)], ["0", "2,5", "5", "7,5", "10"], "de 2,5 em 2,5: antes, 0, 2, 5, 8 e 10")
        self.assertEqual([G.eixo(v, 0.5) for v in (0, 0.5, 1)], ["0", "0,5", "1"])
        self.assertEqual([G.eixo(v, 25) for v in (-25, 0, 25)], ["−25", "0", "25"])
        self.assertEqual([G.eixo(v, 250) for v in (750, 1000, 1250)], ["750", "1 mil", "1,25 mil"])
        self.assertEqual([G.eixo(v, 50000) for v in (0, 150000, 1000000, 1050000)], ["0", "150 mil", "1 mi", "1,05 mi"])
        self.assertEqual((G.eixo_pct(2.5, 2.5), G.eixo_h(40, 20), G.eixo(2e9, 1e9)), ("2,5%", "40 h", "2 bi"))
        self.assertEqual([G.compacto(v) for v in (711.9, 999.7, 0, -0.2, 1200000, 999960, 2.5e9, -3450)],
                         ["712", "1 mil", "0", "0", "1,2 mi", "1 mi", "2,5 bi", "−3,5 mil"])
        self.assertEqual((calc.fmt_num(44.5, 0), calc.fmt_num(1.005), calc.fmt_num(-0.125), calc.fmt_num(1234567, 0)), ("45", "1,01", "-0,13", "1.234.567"),
                         "a metade sobe, como na tela")

    def test_nada_sai_do_desenho_nem_encosta(self):
        meses = ["jan", "fev", "mar", "abr", "mai", "jun", "jul", "ago", "set", "out", "nov", "dez"]
        nomes = [{"nome": n, "atual": a, "anterior": b} for n, a, b in (("Mercado", 1250.4, 300), ("Casa e construção de tudo um pouco", 15000, 100), ("Lazer", 30, 25), ("Luz", 10, 90000))]
        for W in (254, 324, 360, 604, 1200):  # 254: o celular de 320
            for m in (0.4, 7, 160, 845, 12345, 154000, 1.5e6, 2.4e8):
                des = {"barras": G.barras(meses, [[(m * (k + 1) / 12, "a")] for k in range(12)], ref=(m * 0.7, G.compacto(m * 0.7), "ruim"), topo=[G.compacto(m * (k + 1) / 12) for k in range(12)],
                                          destaque=11, W=W, letra=G.LETRA),
                       "faturas": G.barras(meses[:4], [[(m, "a")]] * 4, H=120, topo=[G.compacto(m)] * 4, destaque=2, tracejar=(3,), W=W, letra=G.LETRA),
                       "linha": G.linha(meses, [m * (k - 5) / 6 for k in range(12)], eixo=G.eixo, W=W, letra=G.LETRA),
                       "subiu": G.divergente(nomes, W=W, letra=G.LETRA)}
                for nome, g in des.items():
                    with self.subTest(W=W, m=m, desenho=nome):
                        textos = [f for f in g["formas"] if f[0] == "txt"]
                        self.assertEqual({f[4] for f in textos}, {12}, "a letra é sempre 12")
                        linhas = {}
                        for f in textos:
                            a, b = self.caixa(f[3], f[1], f[4], f[6], f[7])
                            self.assertGreaterEqual(a, -0.01, f"«{f[3]}» cortado à esquerda")
                            self.assertLessEqual(b, W + 8, f"«{f[3]}» cortado à direita")
                            linhas.setdefault(round(f[2], 1), []).append((a, b, f[3]))
                        for y, ts in linhas.items():
                            ts.sort()
                            for (_, b, t1), (a, _, t2) in zip(ts, ts[1:]):
                                self.assertLessEqual(b, a + 0.01, f"«{t1}» em cima de «{t2}»")
                        esc = sorted(f[2] for f in textos if f[6] == "direita") if nome != "subiu" else []
                        self.assertTrue(all(b - a >= 11.9 for a, b in zip(esc, esc[1:])), "os números da escala não se encostam")

    def test_subiu_pouco_nao_e_vermelho(self):
        # o Mercado subiu R$ 300 (conta), a Luz R$ 5 (não conta) e o Lazer caiu
        itens = [{"nome": "Mercado", "atual": 900, "anterior": 600}, {"nome": "Luz", "atual": 105, "anterior": 100}, {"nome": "Lazer", "atual": 10, "anterior": 80}]
        self.assertEqual([f[5] for f in G.divergente(itens)["formas"] if f[0] == "ret"], ["ruim", "mut", "bom"])
        d = dados()
        for k in range(5):
            d["categorias"].append({"id": f"c-{k}", "nome": f"Tema {k}", "tipo": "despesa", "cor": "#123456"})
            d["lancamentos"].append(l(f"z{k}", "despesa", "Coisa", 30 + k if k else 5, "2026-12-03", f"c-{k}"))
        b = G.blocos(d, G.dados(d, HOJE), HOJE)[1]
        self.assertIn(("mut", "Subiu pouco"), b["legenda"])
        self.assertRegex(b["texto"], r"^\d categorias subiram\. As 3 maiores: ", "a conta é de todas; a lista, das três maiores")
        self.assertIn("Vermelho: subiu pelo menos R$ 20 e 10%.", b["nota"])

    def cartoes(self, n, uso=True):
        d = dados()
        d["bancos"] = [{"id": f"b{k}", "nome": f"Banco {k + 1}", "contas": [{"id": f"k{k}", "pessoa": "Carla", "cartao": True, "fechamento": 3, "vencimento": 10, "limite": 1000 + k}]}
                       for k in range(n)]
        d["lancamentos"] = [x for x in d["lancamentos"] if not x.get("cartao")]
        d["lancamentos"] += [l(f"cc{k}", "despesa", "Loja", 100 + k, "2026-12-01", "c-compras", pago=False, conta=f"k{k}", cartao=True) for k in range(n)]
        u = {"meses": {m: {f"k{k}": {"pct": p} for k in range(n)} for m, p in (("2026-11", 72.0), ("2026-12", 76.7))}} if uso else None
        return d, u

    def test_os_cartoes_cabem_na_folha(self):
        """Com 3 cartões, o terceiro saía para fora do papel (o nome, o limite e os dois gráficos)."""
        for n in (1, 2, 3, 6, 9):
            for uso in (True, False):
                d, u = self.cartoes(n, uso)
                pgs = lugares_pdf(S.gerar_relatorio_graficos_pdf(d, u))
                with self.subTest(n=n, uso=uso):
                    for k, pg in enumerate(pgs):
                        corpo = [t for t in pg if t[3] not in ("Correr", "IA", " Code", "DESENVOLVIMENTO DE SOFTWARES") and not t[3].startswith("página ")]
                        self.assertLessEqual(max(t[1] for t in corpo), 595.28 - 50, f"folha {k + 1}: nada em cima do pé nem fora do papel")
                        self.assertGreaterEqual(min(t[0] for t in corpo), 20)
                    todos = [t[3] for pg in pgs for t in pg]
                    nomes = [t for t in todos if re.fullmatch(r"Banco \d[^:]*", t)]
                    self.assertEqual(len(nomes), n, "cada cartão uma vez")
                    self.assertEqual(todos.count("Cartões"), 1)
                    self.assertEqual(sum(1 for t in todos if t.startswith("O limite usado: as compras")), 1, "a nota, uma vez")
                    self.assertEqual("Cartões (continuação)" in todos, n > 1)

    def test_muitas_horas_cabem_na_folha(self):
        d = dados()
        d["ajustes"]["hora_on"] = True
        hj = date.today()
        d["horas"] = [{"id": f"h{k}", "data": hj.replace(day=1 + k % 28).isoformat(), "horas": 1} for k in range(60)]
        pgs = lugares_pdf(S.gerar_relatorio_graficos_pdf(d, None, com_horas=True))
        self.assertLessEqual(max(t[1] for pg in pgs for t in pg if t[2] == 9), 595.28 - 50)
        todos = [t[3] for pg in pgs for t in pg]
        self.assertEqual(todos.count("1 h"), 60, "nenhum dia perdido")
        self.assertNotIn("Observação", todos, "ninguém preencheu: a coluna sai")
        self.assertNotIn("Horário", todos)
        self.assertEqual(sum(1 for t in todos if t.startswith("Total: 60 h")), 1)

    def test_a_largura_que_o_app_pede(self):
        d = dados()
        for larg, w in (("254", 254), ("604", 604), ("20", 200), ("99999", 1600), ("x", 360), (None, 360)):
            h = S.gerar_relatorio_graficos(d, "claro", parte=True, larg=larg).decode()
            self.assertIn(f'viewBox="0 0 {w} 170"', h, larg)
            self.assertIn(f'max-width:{w}px', h)
            letras = {t for s in re.findall(r'<svg class="graf".*?</svg>', h, re.S) for t in re.findall(r'<text [^>]*font-size="(\d+)"', s)}
            self.assertEqual(letras, {"12", "13"}, "a letra, 12 (a do anel, 13)")



if __name__ == "__main__":
    unittest.main()
