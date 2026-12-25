"""1.172.0: Gráficos › Ordem dos cartões (o dono: «falei para você fazer a ordem dos cards igual do resolvia que fica direto
na aba lá embaixo num botão ordem dos cards»; «No resolvia também opção de inativar um card»): a ordem e os escondidos ficam
nos ajustes do servidor (graficos_ordem, graficos_ocultos), os mesmos no celular e no computador."""
import unittest
from datetime import date

from tests.base import importar_servidor
import calc

S = importar_servidor()
IDS = list(calc.GRAF_CARTOES)


class TestOrdemDosCartoes(unittest.TestCase):
    def test_o_padrao_e_a_ordem_de_sempre_com_todos_a_vista(self):
        aj = S.vazio()["ajustes"]
        self.assertEqual((aj["graficos_ordem"], aj["graficos_ocultos"]), ([], []))
        self.assertEqual(calc.ordem_graficos(aj["graficos_ordem"]), IDS)
        self.assertEqual(calc.graficos_a_mostrar(aj), IDS)
        self.assertEqual(calc.graficos_a_mostrar(None), IDS, "sem ajustes, a ordem de sempre")
        self.assertEqual(IDS, ["resumo", "renda", "subiu", "subiu3", "sobra", "horas", "cartoes", "fluxo", "saldo", "evolucao", "cotas", "uso_ia"], "a ordem de hoje da aba (1.180.0: com o cotas; 1.185.0: com o uso_ia)")
        self.assertEqual(S.casa_nova()["ajustes"]["graficos_ordem"], [], "uma casa nova também")

    def test_a_ordem_e_os_escondidos_salvos(self):
        d = S.vazio()
        d["ajustes"].update(graficos_ordem=["fluxo", "resumo"], graficos_ocultos=["subiu"])
        S.salvar(S.normalizar(d))
        aj = S.ler()["ajustes"]
        self.assertEqual((aj["graficos_ordem"], aj["graficos_ocultos"]), (["fluxo", "resumo"], ["subiu"]))
        self.assertEqual(calc.graficos_a_mostrar(aj), ["fluxo", "resumo", "renda", "subiu3", "sobra", "horas", "cartoes", "saldo", "evolucao", "cotas", "uso_ia"],
                         "os guardados primeiro, os outros na ordem de sempre, sem o escondido")

    def test_ids_desconhecidos_e_repetidos_saem(self):
        d = S.vazio()
        d["ajustes"].update(graficos_ordem=["saldo", "nao-existe", "saldo", 3, None, "renda"], graficos_ocultos=["x", "fluxo", "fluxo"])
        aj = S.normalizar(d)["ajustes"]
        self.assertEqual((aj["graficos_ordem"], aj["graficos_ocultos"]), (["saldo", "renda"], ["fluxo"]))
        for ruim in (None, "fluxo", {"fluxo": 1}, 5):
            d["ajustes"].update(graficos_ordem=ruim, graficos_ocultos=ruim)
            aj = S.normalizar(d)["ajustes"]
            self.assertEqual((aj["graficos_ordem"], aj["graficos_ocultos"]), ([], []), ruim)

    def test_a_ordem_de_sempre_fica_vazia(self):
        d = S.vazio()
        for ordem in (IDS, IDS[:3], ["resumo"]):
            d["ajustes"]["graficos_ordem"] = ordem
            self.assertEqual(S.normalizar(d)["ajustes"]["graficos_ordem"], [], ordem)

    def test_um_cartao_novo_vai_para_o_fim_ligado(self):
        todos = IDS + ["novo"]
        aj = {"graficos_ordem": ["saldo", "resumo"], "graficos_ocultos": ["renda"]}
        self.assertEqual(calc.ordem_graficos(aj["graficos_ordem"], todos), ["saldo", "resumo", "renda", "subiu", "subiu3", "sobra", "horas", "cartoes", "fluxo", "evolucao", "cotas", "uso_ia", "novo"])
        self.assertEqual(calc.graficos_a_mostrar(aj, todos)[-1], "novo", "no fim e à vista")
        self.assertNotIn("renda", calc.graficos_a_mostrar(aj, todos))


class TestOrdemDoAgora(unittest.TestCase):
    """1.177.0 (o dono: «no agora do inventaria e gerencia, colocar ordem dos cards, igual tem no cronologia, resolvia»): os
    cartões de baixo do Agora, em agora_ordem e agora_ocultos, com as mesmas regras."""
    AG = list(calc.AGORA_CARTOES)

    def test_o_padrao_e_a_ordem_de_sempre(self):
        self.assertEqual(self.AG, ["horas", "fim", "caixa", "dicas", "avisos"], "a ordem de hoje do Agora (o placar, o Procurar e o Resumo ficam fixos)")
        for d in (S.vazio(), S.casa_nova()):
            aj = d["ajustes"]
            self.assertEqual((aj["agora_ordem"], aj["agora_ocultos"]), ([], []))
            self.assertEqual(calc.graficos_a_mostrar({"graficos_ordem": aj["agora_ordem"], "graficos_ocultos": aj["agora_ocultos"]}, calc.AGORA_CARTOES), self.AG)

    def test_salva_limpa_e_nao_mexe_na_dos_graficos(self):
        d = S.vazio()
        d["ajustes"].update(agora_ordem=["avisos", "x", "avisos", 3, "caixa"], agora_ocultos=["fim", "resumo", "fim"], graficos_ordem=["fluxo"])
        S.salvar(S.normalizar(d))
        aj = S.ler()["ajustes"]
        self.assertEqual((aj["agora_ordem"], aj["agora_ocultos"]), (["avisos", "caixa"], ["fim"]), "o resumo dos Gráficos não é do Agora")
        self.assertEqual(aj["graficos_ordem"], ["fluxo"])
        for ruim in (None, "fim", {"fim": 1}, 5):
            d["ajustes"].update(agora_ordem=ruim, agora_ocultos=ruim)
            aj = S.normalizar(d)["ajustes"]
            self.assertEqual((aj["agora_ordem"], aj["agora_ocultos"]), ([], []), ruim)
        for ordem in (self.AG, self.AG[:2]):
            d["ajustes"]["agora_ordem"] = ordem
            self.assertEqual(S.normalizar(d)["ajustes"]["agora_ordem"], [], "a ordem de sempre fica vazia")


class TestOrdemNoRelatorio(unittest.TestCase):
    """1.199.0 (o dono: «RELATORIOS DEIXAR TER ORDEM DOS CARTÕES EM TODOS OS APPS»): os cartões de cada aba do Relatório, os das três
    numa lista só (relatorio_ordem, relatorio_ocultos); a página e o PDF na mesma ordem, sem os escondidos."""

    def test_as_listas(self):
        self.assertEqual(sorted(calc.REL_TODOS), sorted(set(calc.REL_TODOS)), "um id não repete entre as abas")
        self.assertEqual([ids[0] for ids in calc.REL_CARTOES.values()], ["p_resumo", "g_resumo", "o_resumo"], "os números primeiro")
        for aba, ids in calc.REL_CARTOES.items():
            self.assertEqual(calc.relatorio_a_mostrar({}, aba), list(ids), "de início, todos na ordem de sempre")
            self.assertEqual(calc.relatorio_a_mostrar(None, aba), list(ids))
        aj = {"relatorio_ordem": ["bancos", "fluxo", "dicas", "p_resumo"], "relatorio_ocultos": ["bens", "renda"]}
        self.assertEqual(calc.relatorio_a_mostrar(aj, "patrimonio"), ["bancos", "p_resumo", "dinheiro", "terceiros"], "cada aba só com os dela")
        self.assertEqual(calc.relatorio_a_mostrar(aj, "graficos")[:3], ["fluxo", "g_resumo", "subiu"])
        self.assertEqual(calc.relatorio_a_mostrar(aj, "ob")[:2], ["dicas", "o_resumo"])

    def test_o_que_fica_guardado(self):
        def aj(**mudar):
            d = S.vazio()
            d["ajustes"].update(mudar)
            a = S.normalizar(d)["ajustes"]
            return a["relatorio_ordem"], a["relatorio_ocultos"]
        self.assertEqual(aj(), ([], []))
        self.assertEqual(aj(relatorio_ordem=["fluxo", "x", "fluxo", 3, "p_resumo"], relatorio_ocultos=["dicas", "subiu", "dicas", None, "uso_ia"]),
                         (["fluxo", "p_resumo"], ["dicas", "subiu"]))
        for ruim in ("fluxo", 7, {"a": 1}, None, True):
            self.assertEqual(aj(relatorio_ordem=ruim, relatorio_ocultos=ruim), ([], []), ruim)
        for sempre in (list(calc.REL_TODOS), ["g_resumo", "p_resumo", "o_resumo"], [*calc.REL_CARTOES["ob"], *calc.REL_CARTOES["patrimonio"]]):
            self.assertEqual(aj(relatorio_ordem=sempre)[0], [], "cada aba na ordem de sempre: vazia")

    # ---- a página, a parte da tela e o PDF
    def casa(self, ordem=(), ocultos=()):
        from tests import test_servidor_mais as T
        d = T.com_bens(T.carteira())
        d["ajustes"].update(relatorio_ordem=list(ordem), relatorio_ocultos=list(ocultos))
        return d, T.CASA

    def na_pagina(self, pagina):
        """Os cartões da página, na ordem em que aparecem («resumo»: os números)."""
        import re
        return [a or b for a, b in re.findall(r'<section><h2><span><span class=hic>.*?</span>([^<]+)</span>|<div class="(resumo)">', pagina.decode())]

    def no_pdf(self, b, nomes):
        """Os nomes que saem no PDF, na ordem do papel (a página, de cima para baixo)."""
        from tests.base import ler_pdf
        return list(dict.fromkeys(t for p in ler_pdf(b) for t in p if t in nomes))

    def test_o_patrimonio_na_ordem_e_sem_os_escondidos(self):
        d, casa = self.casa()
        sempre = ["resumo", "Seu dinheiro", "Bens e imóveis", "De Beto", "De Mãe", "Por banco"]
        self.assertEqual(self.na_pagina(S.gerar_relatorio(d, inventario=casa)), sempre)
        d, casa = self.casa(["bancos", "terceiros", "p_resumo"], ["dinheiro"])
        novo = ["Por banco", "De Beto", "De Mãe", "resumo", "Bens e imóveis"]
        self.assertEqual(self.na_pagina(S.gerar_relatorio(d, inventario=casa)), novo, "as pessoas andam juntas")
        self.assertEqual(self.na_pagina(S.gerar_relatorio(d, inventario=casa, parte=True)), novo, "na tela também")
        nomes = [*sempre[1:], "Patrimônio"]
        self.assertEqual(self.no_pdf(S.gerar_relatorio_pdf(d, casa), nomes), ["Por banco", "De Beto", "De Mãe", "Patrimônio", "Bens e imóveis"])
        r = S.dados_relatorio(d, inventario=casa)
        self.assertEqual(r["cartoes"], ["p_resumo", "dinheiro", "bens", "terceiros", "bancos"], "a janela tem todos, na ordem de sempre")
        self.assertEqual(r["ordem"], ["bancos", "terceiros", "p_resumo", "bens"])
        self.assertIn("&quot;cartoes&quot;: [&quot;p_resumo&quot;, &quot;dinheiro&quot;", S.gerar_relatorio(d, inventario=casa, parte=True).decode())

    def test_a_grade_do_computador_quebra_nos_numeros(self):
        d, casa = self.casa(["dinheiro", "bens", "p_resumo"])
        h = S.gerar_relatorio(d, inventario=casa).decode()
        h = h[h.index("</header>"):]
        self.assertEqual(h.count('<div class="secoes">'), 2, "uma grade antes e outra depois dos números")
        a, b = h.index('<div class="secoes">'), h.index('<div class="resumo">')
        self.assertLess(a, b)
        self.assertGreater(h.index('<div class="secoes">', b), b)

    def test_as_notas_saem_com_o_cartao_dela(self):
        d, casa = self.casa()
        nota = lambda **k: S.notas_relatorio(S.dados_relatorio(self.casa(**k)[0], inventario=casa), True)  # noqa: E731
        self.assertEqual([n.split(":")[0].split(" estimados")[0] for n in nota()], ["Por mês, em 1 ano e em 5 anos", "Bens", "Valores de hoje"])
        self.assertEqual([n.split(":")[0] for n in nota(ocultos=["bens", "p_resumo"])][:1], ["Por mês, em 1 ano e em 5 anos"])
        self.assertEqual(len(nota(ocultos=["bens", "p_resumo"])), 2, "sem os Bens, sem a nota deles")
        self.assertEqual(len(nota(ocultos=["dinheiro", "bens", "terceiros", "p_resumo"])), 1)
        self.assertEqual(nota(ocultos=calc.REL_CARTOES["patrimonio"]), [])

    def test_o_aviso_do_inventaria_fica_sem_os_numeros(self):
        d, casa = self.casa(ocultos=["p_resumo"])
        casa = dict(casa, aviso="O InventarIA não respondeu: os bens de lá ficaram de fora.")
        h = S.gerar_relatorio(d, inventario=casa).decode()
        self.assertLess(h.index('<p class="aviso">O InventarIA não respondeu'), h.index("<section>"), "no alto")
        self.assertEqual(self.no_pdf(S.gerar_relatorio_pdf(d, casa), [casa["aviso"], "Seu dinheiro"]), [casa["aviso"], "Seu dinheiro"])
        com = S.gerar_relatorio(self.casa()[0], inventario=casa).decode()
        self.assertLess(com.index('<div class="resumo">'), com.index('<p class="aviso">'), "com eles, embaixo, como sempre")

    def test_os_beneficios_e_oportunidades(self):
        from tests.test_relatorio_ob import casa
        d, ins = casa()
        titulos = ["Benefícios", "Milhas", "Para ganhar mais", "Pós-fixado", "Prefixado", "IPCA+", "Assinaturas em promoção", "Dicas de economia"]
        self.assertEqual(self.na_pagina(S.gerar_relatorio_ob(d, insumos=ins)), ["resumo", *titulos])
        d["ajustes"].update(relatorio_ordem=["dicas", "milhas", "o_resumo"], relatorio_ocultos=["pos", "ipca", "promos", "beneficios"])
        novo = ["Dicas de economia", "Milhas", "resumo", "Para ganhar mais", "Prefixado"]
        self.assertEqual(self.na_pagina(S.gerar_relatorio_ob(d, insumos=ins)), novo)
        self.assertEqual(self.na_pagina(S.gerar_relatorio_ob(d, insumos=ins, parte=True)), novo)
        r = S.dados_relatorio_ob(d, insumos=ins)
        self.assertEqual([n.split(":")[0].split(" ")[0] for n in r["notas"]], ["1", "Em", "Dicas"], "sem a dos Benefícios, que estão escondidos")
        self.assertEqual(self.no_pdf(S.gerar_relatorio_ob_pdf(d, insumos=ins), [t for t in titulos if t not in ("Milhas", "Benefícios")] + ["Voa Mais · Ana", "Sobra com as dicas"]),
                         ["Dicas de economia", "Voa Mais · Ana", "Sobra com as dicas", "Para ganhar mais", "Prefixado"])
        self.assertEqual(S.dados_relatorio_ob(d, "beneficios", insumos=ins)["cartoes"], ["o_resumo", "beneficios", "milhas", "metas"], "só os da escolha do Mostrar")

    def test_o_financeiro(self):
        from tests import test_graficos as G
        d = G.dados()
        sempre = [t for t in self.na_pagina(S.gerar_relatorio_graficos(d)) if t]
        self.assertEqual(sempre[:3] + sempre[-3:], ["resumo", "Renda comprometida", "O que mais subiu no mês", "Fluxo de caixa mensal", "Saldo em caixa", "Evolução do patrimônio"])
        d["ajustes"].update(relatorio_ordem=["fluxo", "saldo", "sobra", "g_resumo"], relatorio_ocultos=["renda", "subiu3", "cartoes"])
        novo = ["Fluxo de caixa mensal", "Saldo em caixa", "Quanto sobrou", "resumo"]
        self.assertEqual(self.na_pagina(S.gerar_relatorio_graficos(d))[:4], novo)
        self.assertFalse({"Renda comprometida", "O que mais subiu em 3 meses", "Cartões"} & set(self.na_pagina(S.gerar_relatorio_graficos(d, parte=True))))
        nomes = [t for t in sempre if t != "resumo"] + ["Saiu em " + S.graficos.MESES_LONGOS[date.today().month - 1]]
        papel = self.no_pdf(S.gerar_relatorio_graficos_pdf(d), [n for n in nomes if n != "Saldo em caixa"])
        self.assertEqual(papel[:3], ["Fluxo de caixa mensal", "Quanto sobrou", nomes[-1]], "os números, na largura toda, depois dos dois pares")
        self.assertFalse({"Renda comprometida", "Cartões"} & set(papel[:3]))

    def test_os_sinais_contam_os_que_aparecem(self):
        from tests import test_graficos as G
        d = G.dados()
        d["lancamentos"].append(G.l("big", "despesa", "Reforma da casa", 10 ** 6, date.today().isoformat(), "c-moradia", pago=False))
        n = lambda: int(S.dados_relatorio_graficos(d)["contagem"].split()[0])  # noqa: E731
        antes = n()
        d["ajustes"]["relatorio_ocultos"] = ["saldo"]
        self.assertEqual(n(), antes - 1, "o caixa negativo está escondido")

    def test_as_horas_sao_um_cartao_so(self):
        from tests import test_graficos as G
        d = G.dados()
        d["ajustes"]["hora_on"] = True
        h = date.today()
        d["horas"] = [{"id": "ha", "data": h.isoformat(), "horas": 9, "ini": "07:30", "fim": "17:30", "pausa": 60}]
        self.assertNotIn("apontamento", S.dados_relatorio_graficos(d)["cartoes"], "só com a chave do Filtros")
        self.assertEqual(S.dados_relatorio_graficos(d, com_horas=True)["cartoes"][-1], "apontamento")
        d["ajustes"]["relatorio_ordem"] = ["apontamento"]
        self.assertTrue(self.na_pagina(S.gerar_relatorio_graficos(d, com_horas=True))[0].startswith("Horas de "))

    def test_todos_escondidos(self):
        """A frase dos Gráficos, na página e no PDF, sem as notas."""
        from tests.test_relatorio_ob import casa, NADA
        from tests.base import ler_pdf
        frase = "Todos os cartões estão escondidos. Mostre algum em Ordem dos cartões."
        d, inv = self.casa(ocultos=calc.REL_TODOS)
        ob, ins = casa()
        ob["ajustes"]["relatorio_ocultos"] = list(calc.REL_TODOS)
        for nome, pagina, papel in (("patrimonio", S.gerar_relatorio(d, inventario=inv), S.gerar_relatorio_pdf(d, inv)),
                                    ("ob", S.gerar_relatorio_ob(ob, insumos=ins), S.gerar_relatorio_ob_pdf(ob, insumos=ins)),
                                    ("graficos", S.gerar_relatorio_graficos(d), S.gerar_relatorio_graficos_pdf(d))):
            with self.subTest(nome):
                self.assertEqual(self.na_pagina(pagina), [])
                self.assertIn(f'<p class="vazio">{frase}</p>', pagina.decode())
                self.assertNotIn("Nenhum", pagina.decode().split("</header>")[1])
                tx = [t for p in ler_pdf(papel) for t in p]
                self.assertIn(frase, tx)
                self.assertFalse([t for t in tx if t.startswith(("Por mês, em", "Em 1 ano:", "Valores de hoje"))])
        # sem nada cadastrado não é «escondido»: a frase de sempre
        vazio = S.gerar_relatorio_ob(S.vazio(), insumos=NADA).decode()
        self.assertIn("Nenhum benefício nem oportunidade.", vazio)
        self.assertNotIn(frase, vazio)


if __name__ == "__main__":
    unittest.main()
