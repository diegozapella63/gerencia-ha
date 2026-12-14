"""1.166.0: os gráficos que levam a uma ação (o dono, no estudo dos gráficos dos apps: «gráficos que realmente importam, que
tragam coisas boas ou ruins»): Renda comprometida, O que mais subiu, Quanto sobrou, Horas × previsão e Cartões, com os
sinais; a ferramenta indicadores do CorrerIA (e os números de cada gráfico, com graficos: true); os sinais no agora e no
resumo; o log do uso do limite; o Relatório › Gráficos (a página, a parte da tela e o PDF). Uma casa inventada (Ana e Beto,
Banco Sol e Banco Lua), hoje 13/12/2026."""
import copy
import json
import os
import unittest
import unittest.mock
from datetime import date

from tests import casa_graficos
from tests.base import importar_servidor, ler_pdf
S = importar_servidor()
import calc  # noqa: E402
import ferramentas  # noqa: E402
import graficos as G  # noqa: E402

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
        self.assertEqual([x["id"] for x in r["itens"]], ["renda_comprometida_pct", "saldo_previsto_mes", "poupanca_pct", "cartao_uso_pct", "categorias_subindo"])
        itens = {x["id"]: x for x in r["itens"]}
        self.assertEqual((itens["renda_comprometida_pct"]["valor"], itens["renda_comprometida_pct"]["sinal"]), (54.1, "neutro"))
        self.assertEqual((itens["poupanca_pct"]["valor"], itens["poupanca_pct"]["sinal"]), (25.8, "bom"))
        self.assertEqual((itens["cartao_uso_pct"]["valor"], itens["cartao_uso_pct"]["sinal"]), (76.7, "ruim"))
        self.assertEqual((itens["categorias_subindo"]["valor"], itens["categorias_subindo"]["detalhe"]), (1, "Mercado +R$ 180"))
        self.assertEqual(itens["saldo_previsto_mes"]["unidade"], "R$")
        self.assertTrue(all(set(x) == {"id", "titulo", "valor", "unidade", "sinal", "detalhe"} for x in r["itens"]))
        m = r["mensal"]
        self.assertEqual(m[0]["mes"], "2026-07", "dos meses antes do app nada")
        dez = m[-1]
        self.assertEqual((dez["mes"], dez["parcial"], dez["mercado"], dez["farmacia"], dez["combustivel"], dez["cartao_uso_pct"]),
                         ("2026-12", True, 900.0, 130.0, 300.0, 76.7), "a farmácia e o posto pela descrição")
        self.assertEqual(m[-2]["cartao_uso_pct"], 60.0)
        self.assertNotIn("poupanca_pct", dez, "o mês de agora ainda não fechou")
        self.assertEqual(r["categorias"], {"mercado": ["Mercado"], "farmacia": [], "combustivel": []})
        sp = r["saldo_previsto"]
        self.assertEqual(len(sp["dias"]), 15)
        self.assertEqual(sp["dias"][0]["dia"], "2026-12-13")
        self.assertEqual((sp["atrasado"], sp["dias"][0]["saldo"]), (3000.0, 9085.0), "o aluguel, a escola e o aporte de dezembro")
        d["lancamentos"] += [l("y1", "despesa", "Dentista", 250, "2026-12-18", "c-saude", pago=False),
                             l("y2", "despesa", "Pago antes", 99, "2026-12-13", "c-saude"),
                             l("y3", "despesa", "Fora", 99, "2027-01-20", "c-saude", pago=False)]
        sp = G.saldo_previsto(d, HOJE)
        self.assertEqual([x["saldo"] for x in sp["dias"][4:7]], [9085.0 - 99, 9085.0 - 99 - 250, 9085.0 - 99 - 250],
                         "o pago de hoje já está no saldo; o dentista no dia 18")
        self.assertNotIn("graficos", r)

    def test_a_categoria_escolhe(self):
        d = dados()
        d["categorias"][1]["indicador"] = "farmacia"   # Saúde conta como farmácia
        d["categorias"][2]["indicador"] = "nenhum"     # Transporte: nem pela descrição
        d["categorias"].append({"id": "c-x", "nome": "Gasolina", "tipo": "despesa", "cor": "#fff"})
        self.assertEqual(G.mapa_indicadores(d), {"mercado": ["Mercado"], "farmacia": ["Saúde"], "combustivel": ["Gasolina"]})
        self.assertIsNone(G.indicador_de(d, {"categoria": "c-transporte", "descricao": "Posto Estrada"}))
        self.assertEqual(G.indicador_de(d, {"categoria": "", "descricao": "Abastecimento"}), "combustivel")
        self.assertIsNone(G.indicador_de(d, {"categoria": "", "descricao": ""}))
        self.assertEqual(G.gastos_indicadores(d, "2026-11")["combustivel"], 0.0)

    def test_com_os_graficos_pequeno(self):
        d = dados()
        r = G.indicadores(d, HOJE, {"meses": {"2026-11": {"k-lua": {"pct": 60.0}}, "2026-12": {"k-lua": {"pct": 76.7}}}}, True)
        ids = [x["id"] for x in r["graficos"]]
        self.assertEqual(ids, ["renda_comprometida", "o_que_mais_subiu", "quanto_sobrou", "horas", "cartoes", "fluxo", "patrimonio", "uso_limite"])
        for x in r["graficos"]:
            self.assertEqual(set(x), {"id", "titulo", "pergunta", "sinal", "serie"}, x["id"])
            self.assertLessEqual(len(x["serie"]), 24, x["id"])
        self.assertLess(len(json.dumps(r, ensure_ascii=False, separators=(",", ":")).encode()), 6000, "cabe na conversa")
        self.assertEqual(next(x for x in r["graficos"] if x["id"] == "patrimonio")["serie"], [{"mes": "2026-10", "valor": 10000}, {"mes": "2026-11", "valor": 10500}])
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
        self.assertEqual([b["id"] for b in bl], ["renda", "subiu", "sobra", "horas", "cartoes"])
        self.assertIn("desenho", bl[4]["aneis"][0]["historico"])
        import pdf
        doc = pdf.Documento("x", deitada=True)
        for b in bl:
            for des in [b["desenho"]] + [y for a in b.get("aneis", []) for y in (a["anel"], a["faturas"], a["historico"].get("desenho"))]:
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
        self.assertIn("Categoria 11 com.", G.svg(b["desenho"]))
        v = G.blocos(S.vazio(), G.dados(S.vazio(), HOJE), HOJE)
        self.assertEqual([x["id"] for x in v], ["renda", "subiu", "sobra"])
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
        for t in ("Relatório de gráficos", "Renda comprometida", "O que mais subiu", "Quanto sobrou", "Horas × previsão", "Cartões",
                  "Fluxo de caixa mensal", "Evolução do patrimônio", 'class="sin ruim"', "Baixar PDF"):
            self.assertIn(t, h)
        self.assertNotIn("Divisão do patrimônio", h)
        p = S.gerar_relatorio_graficos(S.ler(), "claro", parte=True).decode()
        self.assertTrue(p.startswith("<style>:host"))
        self.assertIn('data-escolhas="{&quot;pdf&quot;: &quot;graficos-', p)
        self.assertIn("Ainda juntando dados: o uso do limite", p)
        self.assertIn('<main class="relatorio" ', S.gerar_relatorio_graficos(S.ler(), None, parte=True).decode())
        b = S.gerar_relatorio_graficos_pdf(S.ler(), uso)
        tx = [t for pg in ler_pdf(b) for t in pg]
        for t in ("Relatório de gráficos", "Renda comprometida", "O que mais subiu", "Quanto sobrou", "Cartões", "Fluxo de caixa mensal",
                  "Evolução do patrimônio", "Atenção"):
            self.assertIn(t, tx)
        r = S.dados_relatorio_graficos(S.ler())
        self.assertEqual([n for n, _ in r["resumo"]], ["Saldo em caixa", "Gastos em dezembro", "Renda comprometida", "Quanto sobrou", "Uso do limite"][:len(r["resumo"])])

    def test_sem_nada_e_muitos_cartoes(self):
        S.salvar(S.vazio(), versao=False)
        self.assertIn("Os gráficos aparecem com o primeiro lançamento", S.gerar_relatorio_graficos(S.ler()).decode())
        self.assertIn("Os gráficos aparecem com o primeiro lançamento no Caixa.", [t for pg in ler_pdf(S.gerar_relatorio_graficos_pdf(S.ler())) for t in pg])
        self.assertEqual(S.dados_relatorio_graficos(S.ler())["blocos"], [], "sem nada, só o aviso")
        d = dados()
        for k in range(5):  # muitos cartões: o PDF vira a página
            d["bancos"].append({"id": f"b{k}", "nome": f"Banco {k}", "contas": [{"id": f"k{k}", "pessoa": "Carla", "cartao": True, "fechamento": 3,
                                                                                 "vencimento": 10, "limite": 1000}]})
            d["lancamentos"].append(l(f"cc{k}", "despesa", "Loja", 100, "2026-12-01", "c-compras", pago=False, conta=f"k{k}", cartao=True))
        d["historico"] = [{"d": f"2026-{m:02d}-28", "meu": 1000 * m} for m in range(1, 12)]
        S.salvar(d, versao=False)
        self.assertGreater(len(ler_pdf(S.gerar_relatorio_graficos_pdf(S.ler()))), 1)


if __name__ == "__main__":
    unittest.main()
