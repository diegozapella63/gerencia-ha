"""1.159.0: a tela Gráficos do Mais (o dono: "no gerencia sentid falta de uma aba gráficos, deve ter também"; "acima do
'Relatório'"; e, nos Gráficos de todos os apps: "conforme eu vou mudando os filtros ele vai pipocando a tela").

O Filtros (o período do caixa e o De quem do patrimônio), o Resumo com um cartão por número e os gráficos do Caixa e do
Investimentos, cada um num cartão que fecha; no computador, na barra lateral acima do Relatório e em mosaico. Relógio
parado em 02/11/2026; dados inventados (Ana, Beto, Carla, Banco Azul, Banco Verde).
"""
import copy
import json
import unittest
from datetime import date

from tests import casa_graficos
from tests.tela_base import Tela, base, BANCOS, REGUA, VAOS, LARGURA
from tests.test_tela_caixa import desp, rec
from tests.test_tela_invest import INVS

LANCS = [rec("l-sal", "Salário", 5000, "2026-10-05", True, categoria="c-salario", conta="k-verde"),
         desp("l-mer", "Mercado", 800, "2026-10-10", True, categoria="c-mercado"),
         desp("l-res", "Restaurante", 200, "2026-11-01", True, categoria="c-restaurantes"),
         desp("l-mer2", "Mercado", 600, "2026-11-01", True, categoria="c-mercado"),
         rec("l-sal2", "Salário", 5000, "2026-11-05", False, categoria="c-salario", conta="k-verde")]
# 1.166.0: primeiro os que levam a uma ação; O que mais subiu no lugar dos Gastos por categoria; sem a Divisão do patrimônio
# 1.174.0: o O que mais subiu em dois cartões, contra o mês anterior (g-subiu) e contra a média de 3 meses (g-subiu3)
IDS = ["g-resumo", "g-renda", "g-subiu", "g-subiu3", "g-sobra", "g-fluxo", "g-saldo", "g-evolucao"]


class _Graficos(Tela):
    def graficos(self, d=None, ui=None):
        self.abrir(d or base(bancos=BANCOS, investimentos=INVS, lancamentos=LANCS), ui=ui)
        self.ir_mais("graficos")

    def ids(self):
        return self.js("[...document.querySelectorAll('#app section.card.g-sec')].map(c => c.id)")

    def numeros(self):
        return self.js("[...document.querySelectorAll('#app .g-num')].map(n => [n.querySelector('.g-num-n').textContent, n.querySelector('b').textContent, !!n.querySelector('.g-num-ic svg')])")


class TestGraficos(_Graficos):
    def test_no_menu_acima_do_relatorio(self):
        self.abrir(base(bancos=BANCOS))
        self.ir("mais")
        linhas = self.js("[...document.querySelectorAll('#app .menu-row')].map(r => r.dataset.v)")
        self.assertEqual(linhas.index("graficos"), linhas.index("relatorio") - 1, "logo acima do Relatório")
        self.assertEqual(self.texto('#app .menu-row[data-v="graficos"] b'), "Gráficos")
        self.assertEqual(self.conta('#app li.na-lateral > .menu-row[data-v="graficos"]'), 1, "no computador, só na barra lateral")

    def test_o_resumo_e_os_graficos(self):
        self.graficos()
        self.assertEqual(self.texto("#app .cab h1"), "Gráficos")
        self.assertEqual(self.conta("#app .cab h1 .mais-ic svg"), 1, "o título com o ícone")
        self.assertEqual(self.ids(), IDS)
        nums = self.numeros()
        self.assertEqual([n[0] for n in nums], ["Saldo em caixa", "Saiu em novembro", "Sobrou por mês", "Patrimônio"])
        self.assertTrue(all(n[2] for n in nums), "cada número com o ícone (o PADROES.md, «Os números do resumo»)")
        self.assertEqual(nums[1][1], "R$ 800", "os gastos do mês: o mercado e o restaurante")
        self.assertIn("19.600", nums[3][1], "Todos: os meus e os de terceiros")
        # os gráficos desenhados, sem a chave do Prever o dia a dia (uma opção, não um gráfico)
        for ch in ("#ch-fluxo", "#ch-saldo", "#ch-evo"):
            self.assertEqual(self.conta(f"#app {ch} svg"), 1, ch)
        self.assertEqual(self.conta('#g-fluxo [role="switch"]'), 0)
        self.assertEqual(self.conta("#g-subiu svg.g-svg rect"), 2, "o mercado subiu, o restaurante também (contra nada)")
        # 1.174.0 (o dono: "sem esse botão, deve ser dois cards, o que mais subiu no mês anterior e a média dos últimos 3 meses")
        self.assertEqual(self.conta('#app [data-a="g-subiu"], #app .g-seg'), 0, "sem a escolha")
        self.assertEqual((self.texto("#g-subiu .rot-t"), self.texto("#g-subiu3 .rot-t")), ("O que mais subiu no mês", "O que mais subiu em 3 meses"))
        self.assertEqual(self.conta("#g-subiu3 svg.g-svg rect"), 2, "contra a média de 3 meses também")
        self.assertEqual(self.conta("#g-renda svg.g-svg"), 1, "outubro e novembro")
        self.assertIn("O gráfico aparece depois de 2 meses fechados.", self.texto("#g-sobra .g-vazio"), "um mês fechado só: o aviso, não um gráfico")
        self.assertEqual(self.conta("#app .uplink"), 1, "o ‹ Mais no celular")

    def test_o_filtro_de_quem_vale_no_patrimonio(self):
        # o banco escolhido no Filtros do Investimentos não vale aqui (esta tela não o mostra) e continua lá
        self.graficos(ui={"banco": "b-azul"})
        self.assertEqual(self.texto("#app .g-filtros .agrupar-l"), "Filtros")
        self.assertIn("19.600", self.numeros()[3][1])
        self.clicar('#app .g-filtros [data-a="filtro"][data-v="meus"]')
        self.assertEqual(self.numeros()[3][:2], ["Patrimônio", "R$ 17.300"])
        self.clicar('#app .g-filtros [data-a="filtro"][data-v="terc"]')
        self.assertEqual(self.numeros()[3][:2], ["De terceiros", "R$ 2.300"])
        self.assertEqual(self.js("T.S.ui.banco"), "b-azul", "o banco do Investimentos fica como estava")
        self.clicar('#filtros-graficos')  # fechado, o escolhido ao lado
        self.assertEqual(self.texto("#app .g-filtros .agrupar-val"), "· Meio a meio · De terceiros")
        self.clicar('#filtros-graficos')
        self.clicar('#app .g-filtros [data-a="filtro"][data-v="todos"]')

    def test_trocar_o_periodo_nao_pisca(self):
        """O PADROES.md, «Trocar o filtro não pisca»: aqui a tela toda sai de uma vez, sem esperar o servidor; no mesmo
        instante do toque, o gráfico novo já está desenhado e a tela não sobe."""
        self.graficos()
        self.pg.mouse.wheel(0, 300)
        self.esperar()
        antes = self.js("[scrollY, document.querySelectorAll('#ch-fluxo svg rect, #ch-fluxo svg path').length]")
        depois = self.js("""(() => {
          document.querySelector('#app .g-filtros [data-a="cx-periodo"][data-v="passado"]').click();
          return [scrollY, !!document.querySelector('#ch-fluxo svg'), T.S.ui.cxPeriodo, !!document.querySelector('#app [aria-busy="true"]')];
        })()""")
        self.assertEqual(depois[1:], [True, "passado", False], "desenhado no mesmo toque, sem esqueleto")
        self.assertEqual(depois[0], antes[0], "a tela fica onde estava")
        self.clicar('#app .g-filtros [data-a="cx-periodo"][data-v="meio"]')

    def test_abrir_tudo_e_fechar_tudo(self):
        self.graficos()
        dt = "#app .g-dobrar > .dobrar-tudo"
        self.pg.wait_for_function("() => { const b = document.querySelector('#app .g-dobrar > .dobrar-tudo'); return b && !b.hidden; }")
        self.assertEqual(self.texto(dt), "Fechar tudo")
        # 1.161.0 (o dono: "abrir e fechar tudo acima dos filtros, que é o padrão dos outros apps"): a linha antes do Filtros
        self.assertTrue(self.js("document.querySelector('#app .g-dobrar').compareDocumentPosition(document.querySelector('#app .g-filtros')) & Node.DOCUMENT_POSITION_FOLLOWING"),
                        "o Abrir tudo acima do Filtros")
        self.clicar(dt)
        self.assertEqual(self.js("[...document.querySelectorAll('#app .card.g-sec')].map(c => c.classList.contains('fechada'))"), [True] * len(IDS))
        self.clicar(dt)
        self.assertEqual(self.js("[...document.querySelectorAll('#app .card.g-sec.fechada')].length"), 0)
        self.assertEqual(self.conta("#app #ch-fluxo svg"), 1, "aberto de novo, o gráfico desenhado")

    def test_sem_dados(self):
        self.graficos(base())
        self.assertIn("Os gráficos aparecem", self.texto("#app .vazio"))
        self.assertEqual([t.strip() for t in self.textos("#app .vazio .btn.nova")], ["Adicionar"], "1.195.0: e o botão que resolve")
        self.assertEqual(self.ids(), [])

    def test_so_o_caixa_ou_so_os_investimentos(self):
        self.graficos(base(bancos=BANCOS, lancamentos=LANCS))
        self.assertEqual(self.ids(), ["g-resumo", "g-renda", "g-subiu", "g-subiu3", "g-sobra", "g-fluxo", "g-saldo"])
        self.assertEqual(self.conta('#app .g-filtros [data-a="filtro"]'), 0, "sem investimentos, sem o De quem")
        self.graficos(base(bancos=BANCOS, investimentos=INVS))
        self.assertEqual(self.ids(), ["g-resumo", "g-evolucao"])
        self.assertEqual(self.conta('#app .g-filtros [data-a="cx-periodo"]'), 0, "sem o caixa, sem o período")
        self.assertEqual([n[0] for n in self.numeros()], ["Patrimônio"])

    def test_pelo_caminho(self):
        # o /graficos (o abanova.js e os links /app/<slug>/graficos) abre a tela
        self.abrir(base(bancos=BANCOS, lancamentos=LANCS))
        self.js("(T.ROTA_HA = '/graficos', T.irRotaHA(), true)")
        self.esperar()
        self.assertEqual(self.js("[T.S.ui.tab, T.S.ui.maisTela]"), ["mais", "graficos"])
        self.assertEqual(self.texto("#app .cab h1"), "Gráficos")


def casa(ajustes=None):
    d = base(**copy.deepcopy(casa_graficos.listas()))
    d["ajustes"].update(casa_graficos.AJUSTES, **(ajustes or {}))
    return d


class TestGraficosQueLevamAUmaAcao(_Graficos):
    """1.166.0: as mesmas contas do graficos.py (o Relatório › Gráficos e a ferramenta indicadores do CorrerIA)."""

    def test_o_espelho_do_graficos_py(self):
        import graficos
        self.usar(casa())
        d = self.js("T.S.d")
        for js, dia in (("T.dadosGraficos(new Date(2026, 11, 13))", date(2026, 12, 13)), ("T.dadosGraficos()", date(2026, 11, 2))):
            self.assertEqual(self.js(js), json.loads(json.dumps(graficos.dados(d, dia))), js)
        self.assertEqual(self.js("T.gastosCategorias('2026-12', 13)"), graficos.calc.gastos_categorias(d, "2026-12", 13))
        # 1.202.6: e o fixo que o dia útil leva para o mês vizinho
        d2 = casa()
        d2["recorrencias"] += [{"id": "fv1", "tipo": "despesa", "descricao": "Aluguel", "valor": 1000, "dia": 31, "inicio": "2026-10", "fds": "seg"},
                               {"id": "fv2", "tipo": "despesa", "descricao": "Internet", "valor": 100, "dia": 1, "inicio": "2026-10", "fds": "sex"}]
        self.usar(d2)
        d2 = self.js("T.S.d")
        for ym in ("2026-10", "2026-11", "2026-12", "2027-01"):
            self.assertEqual(self.js(f"T.gastosCategorias('{ym}')"), graficos.calc.gastos_categorias(d2, ym), ym)
        self.assertGreaterEqual(graficos.calc.gastos_categorias(d2, "2026-11").get("", 0), 2000, "o de 31/10, no dia 3, e o de novembro")
        g = graficos.dados(d, date(2026, 12, 13))
        self.assertEqual(self.js("[T.textoRenda(a.renda), T.textoSobra(a.sobra), T.textoHorasG(a.horas), T.textoCartao(a.cartoes), T.textoSubiu(a.subiu)]", g),
                         [graficos.texto_renda(g["renda"]), graficos.texto_sobra(g["sobra"]), graficos.texto_horas(g["horas"]),
                          graficos.texto_cartao(g["cartoes"]), graficos.texto_subiu(g["subiu"])])
        self.assertEqual(self.js("['Supermercado X', 'Drogaria', 'Auto Posto', 'Lazer'].map(T.indicadorPeloNome)"), ["mercado", "farmacia", "combustivel", ""])

    def test_o_espelho_nos_casos_de_borda(self):
        """O mesmo espelho com os casos de borda (casa_graficos.bordas), também na tela em 13/12."""
        import graficos
        d0 = base(**copy.deepcopy(casa_graficos.bordas()))
        d0["ajustes"].update(casa_graficos.AJUSTES)
        self.addCleanup(lambda: self.pg.clock.set_fixed_time("2026-11-02T10:00:00-03:00"))
        self.pg.clock.set_fixed_time("2026-12-13T10:00:00-03:00")
        self.graficos(d0)
        d = self.js("T.S.d")
        for js, dia in (("T.dadosGraficos(new Date(2026, 11, 13))", date(2026, 12, 13)), ("T.dadosGraficos(new Date(2026, 10, 2))", date(2026, 11, 2))):
            self.assertEqual(self.js(js), json.loads(json.dumps(graficos.dados(d, dia))), js)
        g = graficos.dados(d, date(2026, 12, 13))
        textos = [graficos.texto_renda(g["renda"]), graficos.texto_sobra(g["sobra"]), graficos.texto_horas(g["horas"]),
                  graficos.texto_cartao(g["cartoes"]), graficos.texto_subiu(g["subiu"])]
        self.assertEqual(self.js("[T.textoRenda(a.renda), T.textoSobra(a.sobra), T.textoHorasG(a.horas), T.textoCartao(a.cartoes), T.textoSubiu(a.subiu)]", g), textos)
        self.assertIn("passou de 70% da renda", textos[0])
        self.assertIn("Novembro fechou no vermelho", textos[1])
        self.assertIn("acima da estimativa", textos[2])
        nomes = [x["nome"] for x in g["subiu"]["itens"]]
        self.assertEqual((nomes.count("Lazer"), "Sem categoria" in nomes), (2, True))
        self.assertEqual([c["pct"] for c in g["cartoes"]["cartoes"] if c["id"] == "k-mar"], [None])
        # na tela: a renda e o mês no vermelho, o cartão sem limite e o ranking cortado em 8
        self.assertEqual(self.js("['renda', 'sobra', 'horas'].map(k => document.querySelector('#g-' + k + ' .rot-ic').className)"),
                         ["rot-ic falta", "rot-ic falta", "rot-ic bom"], "as horas acima da estimativa: o salário vem maior")
        self.assertIn("Sem limite cadastrado", self.texto("#g-cartoes"))
        self.assertLessEqual(self.js("document.querySelectorAll('#g-subiu svg text').length"), 2 * 8 + 1)

    def test_os_cartoes_com_o_sinal(self):
        self.graficos(casa())
        self.assertEqual(self.ids(), ["g-resumo", "g-renda", "g-subiu", "g-subiu3", "g-sobra", "g-horas", "g-cartoes", "g-fluxo", "g-saldo"])
        self.assertEqual(self.js("['renda', 'subiu', 'sobra', 'horas', 'cartoes'].map(k => document.querySelector('#g-' + k + ' .rot-ic').className)"),
                         ["rot-ic ", "rot-ic bom", "rot-ic bom", "rot-ic ", "rot-ic falta"],
                         "em 02/11: nada subiu, sobrou 3 meses seguidos, as horas ainda pela estimativa, o cartão passou de 70%")
        self.assertIn("passou de 70%", self.texto("#g-cartoes .g-txt.ruim"))
        self.assertEqual(self.conta("#g-renda svg.g-svg"), 1)
        self.assertEqual(self.conta("#g-cartoes svg.g-svg"), 2, "sem 2 meses de uso, só o anel e as faturas")
        self.assertNotIn("aparece depois de 2 meses", self.texto("#g-cartoes"), "1.192.0: sem a frase repetida em cada cartão")
        self.js("(T.S.usoCartoes = { meses: { '2026-10': { 'k-lua': 60 }, '2026-11': { 'k-lua': 80 } } }, T.render(), true)")
        self.esperar()
        self.assertEqual(self.conta("#g-cartoes svg.g-svg"), 3, "o anel, as faturas e o uso mês a mês")
        # O que mais subiu: um cartão contra o mês anterior, outro contra a média de 3 meses (1.174.0)
        self.assertIn("contra o mês anterior até o mesmo dia", self.texto("#g-subiu .nota"))
        self.assertIn("a média dos 3 meses antes", self.texto("#g-subiu3 .nota"))

    def test_a_categoria_no_correria(self):
        d = casa({"correria": True})
        self.abrir(d)
        self.js("(T.abrirCategoria('c-saude'), true)")
        self.esperar()
        self.assertEqual(self.js("[...document.querySelectorAll('#folhas [data-a=\"cat-ind\"]')].map(b => b.textContent)"),
                         ["Automático", "Mercado", "Farmácia", "Combustível", "Nenhum"])
        self.assertEqual(self.conta('#folhas [data-a="cat-ind"] svg'), 5, "1.173.2: cada uma com o ícone")
        self.clicar('#folhas [data-a="cat-ind"][data-v="farmacia"]')
        self.clicar('#folhas [data-a="cat-salvar"]')
        self.assertEqual(self.js("T.S.d.categorias.find(c => c.id === 'c-saude').indicador"), "farmacia")
        self.js("(T.abrirCategoria('c-mercado'), true)")
        self.esperar()
        self.assertEqual(self.texto('#folhas [data-a="cat-ind"][data-v=""]'), "Automático (Mercado)", "pelo nome")
        self.js("T.fecharFolha(true)")
        self.abrir(casa())
        self.js("(T.abrirCategoria('c-saude'), true)")
        self.esperar()
        self.assertEqual(self.conta('#folhas [data-a="cat-ind"]'), 0, "sem o CorrerIA ligado, o campo não aparece")
        self.js("T.fecharFolha(true)")


class TestSaldoEPatrimonioComOSinal(_Graficos):
    """1.168.0 (o dono: «pode fazer o 1, 2, 3, 4, 5, 6», do estudo dos 8 apps): o Saldo em caixa (nos Gráficos e no Caixa ›
    Fluxo) e a Evolução do patrimônio com o sinal e a frase: o caixa_do_mes e o variacao_patrimonio do graficos.py."""

    def test_o_espelho_do_caixa_do_mes(self):
        import graficos
        self.usar(casa())
        d = self.js("T.S.d")
        for dia in (date(2026, 12, 13), date(2026, 11, 2), date(2026, 12, 31)):
            self.assertEqual(self.js(f"T.caixaDoMes(new Date({dia.year}, {dia.month - 1}, {dia.day}))"), graficos.caixa_do_mes(d, dia), dia)
        x = casa()
        x["lancamentos"] += [casa_graficos.l("big", "despesa", "Reforma da casa", 15000, "2026-12-20", "c-moradia", pago=False),
                             casa_graficos.l("ant", "receita", "Reembolso", 100, "2026-12-19", "c-salario")]
        for aj in ({}, {"mes_fecha": "dia", "mes_dia": 15}):
            x["ajustes"].update(aj)
            self.usar(x)
            d = self.js("T.S.d")
            c = self.js("T.caixaDoMes(new Date(2026, 11, 13))")
            self.assertEqual(c, graficos.caixa_do_mes(d, date(2026, 12, 13)), aj)
        self.assertEqual(c["sinal"], "bom", "o mês do caixa acaba em 15/12: a reforma fica para o outro")
        self.usar(dict(x, ajustes=casa()["ajustes"]))
        self.assertEqual(self.js("T.caixaDoMes(new Date(2026, 11, 13)).texto"), "O caixa fica negativo em 20/12")

    def test_o_espelho_da_variacao_do_patrimonio(self):
        import graficos
        self.usar(casa())
        casos = [[{"d": "2025-11-20", "meu": 9500}, {"d": "2025-12-13", "meu": 10000, "total": 12000, "terceiros": 2000},
                  {"d": "2026-06-01", "meu": 9800}, {"d": "2026-12-13", "meu": 9000, "total": 12600, "terceiros": 3600}, {"d": "lixo"}, "lixo"],
                 [{"d": "2026-01-10", "total": 500}, {"d": "2026-12-13", "total": 500}],
                 [{"d": "2026-12-13", "meu": 7}, {"d": "2026-02-28", "meu": 3}],
                 [], [{"d": "2026-12-01", "meu": 1}, {"d": "2026-12-13", "meu": 2}], [{"d": "2026-01-01", "meu": 0}, {"d": "2026-12-13", "meu": 2}]]
        for h in casos:
            self.js("(T.S.d.historico = a, true)", h)
            for campo in ("meu", "total", "terceiros"):
                self.assertEqual(self.js(f"T.variacaoPatrimonio('{campo}')"), graficos.variacao_patrimonio({"historico": h}, campo), (h, campo))

    def test_na_tela(self):
        import graficos
        d = base(bancos=BANCOS, investimentos=INVS, lancamentos=LANCS)
        d["historico"] = [{"d": "2025-10-30", "total": 18000, "meu": 16000, "terceiros": 2000},
                          {"d": "2026-11-01", "total": 19000, "meu": 16800, "terceiros": 2200}]
        self.graficos(d)
        self.assertEqual(self.js("document.querySelector('#g-saldo .rot-ic').className"), "rot-ic bom")
        self.assertEqual(self.texto("#g-saldo .g-txt.bom"), "O caixa fecha o mês positivo")
        hist = {"historico": self.js("T.S.d.historico")}
        v = graficos.variacao_patrimonio(hist, "total")
        self.assertTrue(v["texto"].startswith("Subiu"), v)
        self.assertEqual(self.texto("#g-evolucao .g-txt.bom"), v["texto"], "Todos: o total")
        self.assertEqual(self.js("document.querySelector('#g-evolucao .rot-ic').className"), "rot-ic bom")
        self.clicar('#app .g-filtros [data-a="filtro"][data-v="terc"]')
        self.assertEqual(self.texto("#g-evolucao .g-txt"), graficos.variacao_patrimonio(hist, "terceiros")["texto"], "De terceiros")
        self.clicar('#app .g-filtros [data-a="filtro"][data-v="todos"]')
        # uma conta grande no dia 20: o caixa fica negativo, nos Gráficos e no Caixa › Fluxo
        d["lancamentos"] = LANCS + [desp("l-big", "Reforma", 20000, "2026-11-20", False, categoria="c-mercado")]
        d["historico"] = []
        self.graficos(d)
        self.assertEqual(self.js("document.querySelector('#g-saldo .rot-ic').className"), "rot-ic falta")
        self.assertEqual(self.texto("#g-saldo .g-txt.ruim"), "O caixa fica negativo em 20/11")
        self.assertEqual(self.conta("#g-evolucao .g-txt"), 0, "sem histórico, sem a frase")
        self.assertEqual(self.js("document.querySelector('#g-evolucao .rot-ic').className"), "rot-ic ")
        self.abrir(d, ui={"tab": "caixa", "cxModo": "fluxo", "cxPeriodo": "meio"})
        self.assertEqual(self.js("document.querySelector('#cx-saldo-caixa .rot-ic').className"), "rot-ic falta")
        self.assertEqual(self.texto("#cx-saldo-caixa .g-txt.ruim"), "O caixa fica negativo em 20/11")

    def test_o_caixa_negativo_no_agora_e_no_resumo_e_a_frase_no_investimentos(self):
        """1.170.0: o caixa que fica negativo aparece também no Agora (uma linha no Fim do mês) e no Resumo dos Gráficos (no
        Saldo em caixa), com a frase e a cor do sinal; a frase da Evolução do patrimônio, a mesma dos Gráficos, no Investimentos."""
        import graficos
        d = base(bancos=BANCOS, investimentos=INVS, lancamentos=LANCS)
        d["historico"] = [{"d": "2025-10-30", "total": 18000, "meu": 16000, "terceiros": 2000},
                          {"d": "2026-11-01", "total": 19000, "meu": 16800, "terceiros": 2200}]
        self.graficos(d)
        hist = {"historico": self.js("T.S.d.historico")}  # com o ponto de hoje
        self.assertEqual(self.conta("#g-resumo .g-num-neg"), 0, "o caixa fecha o mês positivo: nenhuma linha")
        self.ir("inicio")
        self.assertEqual(self.conta("#fim-mes"), 1)
        self.assertEqual(self.conta("#fim-mes .fim-neg"), 0)
        # a frase da Evolução no Investimentos: a mesma dos Gráficos, pelo De quem, com o sinal no ícone
        self.ir("investimentos")
        self.assertEqual(self.texto("#inv-evolucao .g-txt.bom"), graficos.variacao_patrimonio(hist, "total")["texto"])
        self.assertEqual(self.js("document.querySelector('#inv-evolucao .rot-ic').className"), "rot-ic bom")
        for filtro, campo in (("meus", "meu"), ("terc", "terceiros")):
            self.js(f"(T.S.ui.filtro = '{filtro}', T.render(), true)")
            self.assertEqual(self.texto("#inv-evolucao .g-txt"), graficos.variacao_patrimonio(hist, campo)["texto"], filtro)
        self.ir_mais("graficos")
        self.assertEqual(self.texto("#g-evolucao .g-txt"), graficos.variacao_patrimonio(hist, "terceiros")["texto"], "o mesmo De quem")
        self.js("(T.S.ui.filtro = 'todos', T.S.ui.banco = T.S.d.investimentos[0].banco || '-', T.S.ui.tab = 'investimentos', T.render(), true)")
        self.esperar()
        self.assertEqual(self.conta("#inv-evolucao .g-txt"), 0, "com um banco no Filtros, nenhuma: o histórico é de todos")
        self.assertEqual(self.js("document.querySelector('#inv-evolucao .rot-ic').className"), "rot-ic ")
        # uma conta grande no dia 20: o caixa fica negativo
        d["lancamentos"] = LANCS + [desp("l-big", "Reforma", 20000, "2026-11-20", False, categoria="c-mercado")]
        d["historico"] = []
        self.graficos(d)
        self.assertEqual(self.texto("#g-resumo .g-num-neg.ruim"), "O caixa fica negativo em 20/11")
        cor = self.js("getComputedStyle(document.querySelector('#g-saldo .g-txt.ruim')).color")
        self.assertEqual(self.js("getComputedStyle(document.querySelector('#g-resumo .g-num-neg')).color"), cor, "a mesma cor do sinal")
        self.ir("inicio")
        self.assertEqual(self.texto("#fim-mes .fim-neg.ruim"), "O caixa fica negativo em 20/11")
        self.assertEqual(self.js("getComputedStyle(document.querySelector('#fim-mes .fim-neg')).color"), cor)
        self.assertEqual(self.conta("#fim-mes .fim-neg svg"), 1, "com o ícone de alerta")
        self.ir("investimentos")
        self.assertEqual(self.conta("#inv-evolucao .g-txt"), 0, "sem histórico, sem a frase")
        # o caixa já negativo hoje (um saldo de abertura negativo): a frase do dia de hoje
        d["lancamentos"] = LANCS + [desp("l-ant", "Conserto", 30000, "2026-10-20", True, categoria="c-mercado")]
        self.abrir(d)
        self.assertEqual(self.texto("#fim-mes .fim-neg.ruim"), "O caixa fica negativo em 02/11")
        self.assertFalse(self.js("document.documentElement.scrollWidth > innerWidth"), "nada sai da tela")


class TestFiltrosNoPadrao(_Graficos):
    """1.185.0 (o dono, com o print do Filtros aberto: "titulos fora de padrão esse periodo do caixa horrivel, espaçamentos
    errados no fim do card ali, revisar."): cada grupo com o nome de um campo (o ícone e o nome, como o Vários de uma vez), o
    Período com os mesmos botões do De quem (o ícone ao lado do nome, a mesma altura e a mesma letra) e, aberto, o mesmo vão
    do último botão até a borda de baixo que dos lados."""
    FIL = "#app .g-filtros"

    def filtros(self):
        return self.js("""(() => {
          const card = document.querySelector('#app .g-filtros'), cs = getComputedStyle(card), rc = card.getBoundingClientRect();
          const p = document.createElement('div'); p.className = 'ben-lote'; p.innerHTML = '<div class="lbl">x</div>'; document.querySelector('#app').append(p);
          const est = e => (s => [s.display, s.alignItems, s.gap, s.font, s.color, s.marginBottom, s.textTransform, s.letterSpacing])(getComputedStyle(e));
          const padrao = est(p.firstChild); p.remove();
          const tits = [...card.querySelectorAll('.g-fil-g > .lbl')];
          const bts = [...card.querySelectorAll('[data-a="cx-periodo"], [data-a="filtro"]')];
          const linha = b => { const s = b.querySelector('svg').getBoundingClientRect(), r = b.getBoundingClientRect(), t = document.createRange(); t.selectNodeContents(b.lastChild);
            const tr = t.getBoundingClientRect(); return Math.abs((s.top + s.bottom) / 2 - (tr.top + tr.bottom) / 2) < 3 && s.right <= tr.left + 1; };
          const ult = bts[bts.length - 1].getBoundingClientRect();
          return { titulos: tits.map(t => t.textContent.trim()), icones: tits.map(t => t.querySelectorAll('svg').length),
            mesmoEstilo: tits.map(t => JSON.stringify(est(t)) === JSON.stringify(padrao)),
            aoLado: bts.map(linha), alturas: [...new Set(bts.map(b => Math.round(b.getBoundingClientRect().height)))],
            letras: [...new Set(bts.filter(b => !b.classList.contains('on')).map(b => getComputedStyle(b).font))].length,
            vaoEmbaixo: Math.round(rc.bottom - parseFloat(cs.borderBottomWidth) - ult.bottom), lado: parseFloat(cs.paddingLeft),
            dentro: bts.every(b => { const r = b.getBoundingClientRect(); return r.left >= rc.left && r.right <= rc.right; }),
            semIcone: card.querySelectorAll('.sc-sem-ic').length, largura: document.documentElement.scrollWidth <= innerWidth }; })()""")

    def test_os_nomes_e_os_botoes_no_padrao(self):
        self.graficos()
        f = self.filtros()
        self.assertEqual(f["titulos"], ["Período do caixa", "De quem"], "o nome como se fala, sem as maiúsculas")
        self.assertEqual(f["icones"], [1, 1], "cada um com o seu ícone")
        self.assertEqual(f["mesmoEstilo"], [True, True], "a letra, a cor e o vão do nome de um campo (o Vários de uma vez)")
        self.assertEqual(f["aoLado"], [True] * 7, "o ícone ao lado do nome, nos dois grupos")
        self.assertEqual(len(f["alturas"]), 1, f"a mesma altura: {f['alturas']}")
        self.assertEqual(f["letras"], 1, "a mesma letra")
        self.assertEqual(f["vaoEmbaixo"], f["lado"], "do último botão até a borda de baixo, o vão dos lados")
        self.assertEqual((f["dentro"], f["semIcone"], f["largura"]), (True, 0, True), "nada sai do cartão nem da tela; nenhum perde o ícone")
        per = self.js("[...document.querySelectorAll('#app .g-filtros [data-a=\"cx-periodo\"]')].map(b => (r => [Math.round(r.left), Math.round(r.top)])(b.getBoundingClientRect()))")
        self.assertEqual((len({x for x, _ in per}), len({y for _, y in per})), (2, 2), "no celular, dois por linha")
        self.assertEqual(self.textos('#app .g-filtros [data-a="cx-periodo"]'), ["Último ano", "Meio a meio", "Próximo ano", "Outro"])
        self.clicar('#app .g-filtros [data-a="cx-periodo"][data-v="futuro"]')
        self.assertEqual(self.textos('#app .g-filtros [data-a="cx-periodo"].on'), ["Próximo ano"], "o escolhido marcado, como no De quem")
        self.clicar('#app .g-filtros [data-a="cx-periodo"][data-v="meio"]')
        self.medidas()
        self.foto("gerencia-graficos-filtros-390.png")
        self.pg.set_viewport_size({"width": 320, "height": 844})  # 320 px: nada passa da largura, nenhum botão corta
        self.addCleanup(lambda: self.pg.set_viewport_size({"width": self.LARGURA, "height": self.ALTURA}))
        self.pg.wait_for_timeout(300)  # os gráficos se redesenham 150 ms depois de a janela mudar
        self.esperar()
        self.assertEqual(self.js(LARGURA), {"passa": False, "fora": [], "cortados": []})
        self.assertEqual(self.js(VAOS % ("#app .g-filtros", ".g-fil-g > .lbl", ".g-fil-g > .seg"))["titulo"], 8)

    def medidas(self):
        """A régua da skill padroes-tela: o botão de escolha (500 14px/1.2, borda 1.5px, cantos 12, 50 px, ícone de 17 px ao
        lado, 6 px de vão), o Período igual ao De quem, e os vãos do cartão: 8 px do nome aos botões, embaixo igual em cima."""
        self.assertEqual(self.js(REGUA % ('#app .g-fil-g [data-a="cx-periodo"]:not(.on)', '#app .g-fil-g [data-a="filtro"]:not(.on)')), [], "o Período com os botões do De quem")
        # a borda de 1.5px vira pixels inteiros da tela (num computador com 1 pixel por ponto, 1px)
        b = self.js("""(b => (s => [s.fontSize, s.fontWeight, s.lineHeight, parseFloat(s.borderTopWidth) === Math.floor(1.5 * devicePixelRatio) / devicePixelRatio ? '1.5px' : s.borderTopWidth, s.borderTopLeftRadius, s.columnGap, s.flexDirection,
          Math.round(b.getBoundingClientRect().height), Math.round(b.querySelector('svg').getBoundingClientRect().width)])(getComputedStyle(b)))
          (document.querySelector('#app .g-fil-g [data-a="filtro"]:not(.on)'))""")
        self.assertEqual(b, ["14px", "500", "16.8px", "1.5px", "12px", "6px", "row", 50, 17], "o botão de escolha da tabela")
        self.assertEqual(self.js("""getComputedStyle(document.querySelector('#app .g-fil-g [data-a="filtro"].on')).fontWeight"""), "600", "o marcado em 600")
        self.assertTrue(self.js("getComputedStyle(document.querySelector('#app .g-fil-g > .lbl > svg')).color === getComputedStyle(document.querySelector('#app .agrupar-l > svg')).color"),
                        "o ícone do nome na cor do app, como o do Filtros")
        v = self.js(VAOS % ("#app .g-filtros", ".g-fil-g > .lbl", ".g-fil-g > .seg"))
        self.assertEqual(v["titulo"], 8, f"do nome aos botões: {v}")
        # em cima, o que se vê é o ícone e o nome da linha do Filtros (um botão sem borda de 40 px, que o VAOS conta inteiro)
        cima = self.js("(c => Math.round(c.querySelector('.agrupar-l > svg').getBoundingClientRect().top - c.getBoundingClientRect().top))(document.querySelector('#app .g-filtros'))")
        self.assertLessEqual(abs(cima - v["baixo"]), 2, f"o respiro de baixo igual ao de cima: {cima} em cima, {v}")

    def foto(self, nome):
        import os
        import tempfile
        self.pg.locator(self.FIL).screenshot(path=os.path.join(os.environ.get("GERENCIA_SHOTS") or tempfile.gettempdir(), nome))


class TestFiltrosNoPadraoComputador(TestFiltrosNoPadrao):
    LARGURA, ALTURA = 1280, 900

    def graficos(self, d=None, ui=None):
        self.abrir(d or base(bancos=BANCOS, investimentos=INVS, lancamentos=LANCS), ui=ui)
        self.clicar('#lado .side-link[data-v="graficos"]')  # no computador, pela barra lateral

    def test_os_nomes_e_os_botoes_no_padrao(self):
        self.graficos()
        f = self.filtros()
        self.assertEqual((f["mesmoEstilo"], f["aoLado"], len(f["alturas"]), f["vaoEmbaixo"] == f["lado"], f["dentro"], f["largura"]),
                         ([True, True], [True] * 7, 1, True, True, True))
        per = self.js("[...document.querySelectorAll('#app .g-filtros [data-a=\"cx-periodo\"]')].map(b => Math.round(b.getBoundingClientRect().top))")
        self.assertEqual(len(set(per)), 1, "no computador, os quatro numa linha")
        self.medidas()
        self.foto("gerencia-graficos-filtros-1280.png")


class TestGraficosComputador(_Graficos):
    LARGURA, ALTURA = 1280, 900

    def test_na_barra_lateral_acima_do_relatorio_e_em_linhas_de_dois(self):
        self.abrir(base(bancos=BANCOS, investimentos=INVS, lancamentos=LANCS))
        nomes = self.js("[...document.querySelectorAll('#lado .side-nav .side-link span:first-of-type')].map(s => s.textContent)")
        self.assertEqual(nomes, ["Agora", "Caixa", "Investimentos", "Gráficos", "Relatório", "Mais"])
        self.clicar('#lado .side-link[data-v="graficos"]')
        self.assertEqual(self.js("[T.S.ui.tab, T.S.ui.maisTela]"), ["mais", "graficos"])
        self.assertEqual(self.js("[...document.querySelectorAll('#lado [aria-current=\"page\"]')].map(e => e.textContent.trim())"), ["Gráficos"])
        self.assertEqual(self.js("getComputedStyle(document.querySelector('#app .uplink')).display"), "none", "sem o ‹ Mais: veio da barra lateral")
        self.assertEqual(self.js("document.querySelector('#lado .side-link[data-v=\"graficos\"]').dataset.caminho"), "/graficos")
        # 1.174.0 (o dono, com o print dos Gráficos: "cards desalinahdos, considerar igual dos outors apps"): em linhas de dois,
        # como o .g-grid do ResolvIA: os dois de uma linha começam e acabam juntos (a altura do maior)
        self.assertEqual(self.conta("#app .g-mosaico"), 0, "sem o mosaico")
        caixas = self.js("[...document.querySelectorAll('#app .g-pares.g-cartoes > .card')].map(c => (r => [Math.round(r.left), Math.round(r.top), Math.round(r.bottom)])(c.getBoundingClientRect()))")
        self.assertEqual(len({x for x, _, _ in caixas}), 2, caixas)
        for a, b in zip(caixas[0::2], caixas[1::2]):
            self.assertEqual((a[1], a[2]), (b[1], b[2]), f"a linha alinhada: {a} {b}")
            self.assertLess(a[0], b[0])
        # no Mais, a linha dos Gráficos não aparece (já está na barra)
        self.clicar('#lado [data-a="tab"][data-v="mais"]')
        self.assertFalse(self.pg.locator('#app .menu-row[data-v="graficos"]').is_visible())


DESENHOS_FORA = """() => { const out = [];
  for (const s of document.querySelectorAll('#app svg.g-svg:not(.g-anel), #app .chart svg')) {
    const c = s.getBoundingClientRect(), nome = s.getAttribute('aria-label') || s.parentElement.id;
    if (!c.width) continue;
    const vb = s.viewBox.baseVal, larg = s.parentElement.clientWidth;  // o clientWidth, sem o zoom da tela bem larga
    if (vb && vb.width && Math.abs(larg / vb.width - 1) > 0.02) out.push([nome, 'esticado', larg, vb.width]);
    const ts = [...s.querySelectorAll('text')].map(t => ({ t: t.textContent, r: t.getBoundingClientRect(), px: parseFloat(getComputedStyle(t).fontSize), a: getComputedStyle(t).textAnchor }));
    for (const t of ts) {
      if (t.px < 12) out.push([nome, t.t, 'letra ' + t.px]);
      if (t.r.left < c.left - 1.5 || t.r.right > c.right + 8) out.push([nome, t.t, 'fora', Math.round(t.r.left - c.left), Math.round(t.r.right - c.right)]);
    }
    for (const a of ts) for (const b of ts) {
      if (a === b || !a.t || !b.t) continue;
      const x = Math.min(a.r.right, b.r.right) - Math.max(a.r.left, b.r.left), y = Math.min(a.r.bottom, b.r.bottom) - Math.max(a.r.top, b.r.top);
      if (x > 1 && y > 5) out.push([nome, a.t, 'em cima de', b.t]);
    }
  }
  return out.slice(0, 20); }"""


class TestGraficosNoTamanhoCerto1192(_Graficos):
    """1.192.0 (a revisão final): cada gráfico na largura do cartão, com a letra de 12 px, a escala inteira e nada em cima de nada."""

    def casa_rica(self):
        d = json.loads(json.dumps(casa()))
        for x in d["lancamentos"] + d["recorrencias"]:
            x["valor"] = round(x["valor"] * 31, 2)
        for b in d["bancos"]:
            for c in b.get("contas") or []:
                if c.get("limite"):
                    c["limite"] = c["limite"] * 31
        d["investimentos"] = [dict(i, valor=i["valor"] * 40) for i in INVS]
        return d

    def test_em_cada_largura(self):
        self.addCleanup(lambda: self.pg.set_viewport_size({"width": 390, "height": 844}))
        for casa_, nome in ((casa(), "comum"), (self.casa_rica(), "valores grandes")):
            self.graficos(casa_)
            self.js("(T.S.usoCartoes = { meses: { '2026-09': { 'k-lua': 60 }, '2026-10': { 'k-lua': 60 }, '2026-11': { 'k-lua': 80 } } }, T.render(), true)")
            for w in (320, 390, 768, 1000, 1280, 1920):
                self.pg.set_viewport_size({"width": w, "height": 900})
                self.pg.wait_for_timeout(260)
                with self.subTest(casa=nome, largura=w):
                    self.assertGreater(self.conta("#app svg.g-svg"), 5)
                    if w == 1280:  # GE-T32: cabem todos, como no Fluxo ao lado (antes, o Saldo pulava um sim, um não)
                        self.assertEqual(self.conta("#ch-saldo svg text.eixo-x, #ch-saldo svg text[text-anchor=\"middle\"]"), self.js("T.serieFluxo().length"))
                    self.assertEqual(self.pg.evaluate(DESENHOS_FORA), [])
            self.pg.set_viewport_size({"width": 390, "height": 844})

    def test_os_mesmos_numeros_nos_dois_lados(self):
        """A escala e o número curto do app.js e do graficos.py (a tela e o relatório)."""
        import calc
        import graficos
        self.graficos()
        eixos = [(v, st) for st in (0.5, 1, 2.5, 5, 25, 250, 1000, 2500, 50000, 2.5e6) for v in [k * st for k in range(-3, 7)]]
        self.assertEqual(self.js("a.map(([v, st]) => T.eixoG(v, st))", eixos), [graficos.eixo(v, st) for v, st in eixos])
        nums = [0, 0.4, 0.5, -0.2, 7.5, 44.5, 711.9, 712.5, 999.4, 999.5, 999.7, 1000, 1049.9, 1050, 1250, 15499, 999949, 999960, 1250000, 2.45e6, 1.5e9, -712, -1500, -2.5e6]
        self.assertEqual(self.js("a.map(v => T.curto(v).replace(/\\s/g, ' '))", nums), [graficos.compacto(v) for v in nums])
        valores = [0.125, 1.005, 2.675, 44.5, 45.5, 1234.565, 99999.995, 0.5, 1.5, 2.5]
        self.assertEqual(self.js("a.map(v => T.NF2.format(v))", valores), [calc.fmt_num(v) for v in valores])
        self.assertEqual(self.js("a.map(v => T.NF0.format(v))", valores), [calc.fmt_num(v, 0) for v in valores], "44,5: 45 na tela e no relatório")

    def test_a_escala_diz_o_valor_da_linha(self):
        # de 2,5 em 2,5 mil: antes, a escala dizia 3 mil e 8 mil nas linhas de 2,5 e 7,5 mil
        self.graficos(base(bancos=BANCOS, lancamentos=[rec("l-a", "Salário", 7100, "2026-10-05", True, categoria="c-salario", conta="k-verde"),
                                                       desp("l-b", "Mercado", 6900, "2026-10-10", True, categoria="c-mercado")]))
        t = self.js("[...document.querySelectorAll('#ch-fluxo svg text')].map(x => x.textContent)")
        for x in ("−7,5 mil", "−2,5 mil", "2,5 mil", "7,5 mil") if "2,5 mil" in t else ("5 mil", "−5 mil"):
            self.assertIn(x, t)
        self.assertNotIn("3 mil", t)
        self.assertNotIn("8 mil", t)

    def test_escondidos_sem_numero_na_escala(self):
        self.graficos()
        self.js("(T.S.oculto = true, T.render(), true)")
        self.esperar()
        t = self.js("[...document.querySelectorAll('#ch-fluxo svg text[text-anchor=\"end\"], #ch-saldo svg text[text-anchor=\"end\"]')].map(x => x.textContent)")
        self.assertTrue(t and set(t) == {"•••"}, t)
        self.js("(T.S.oculto = false, T.render(), true)")

    def test_um_nome_com_sinais_na_frase(self):
        """GE-F08: o nome da categoria e o do banco entram como texto na frase do cartão."""
        d = casa()
        for c in d["categorias"]:
            if c["id"] == "c-mercado":
                c["nome"] = "Feira <b>&amp;</b> Cia"
        for b in d["bancos"]:
            b["nome"] = "Banco <i>Lua</i>"
        for x in d["lancamentos"]:
            if x.get("categoria") == "c-mercado" and str(x["data"])[:7] == "2026-11":
                x["valor"] = 9000
        self.graficos(d)
        self.assertIn("Banco <i>Lua</i>", self.texto("#g-cartoes .g-txt"))
        self.assertEqual(self.conta("#g-cartoes .g-txt i, #g-subiu .g-txt b"), 0)



if __name__ == "__main__":
    unittest.main()
