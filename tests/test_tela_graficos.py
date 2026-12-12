"""1.159.0: a tela Gráficos do Mais (o dono: "no gerencia sentid falta de uma aba gráficos, deve ter também"; "acima do
'Relatório'"; e, nos Gráficos de todos os apps: "conforme eu vou mudando os filtros ele vai pipocando a tela").

O Filtros (o período do caixa e o De quem do patrimônio), o Resumo com um cartão por número e os gráficos do Caixa e do
Investimentos, cada um num cartão que fecha; no computador, na barra lateral acima do Relatório e em mosaico. Relógio
parado em 02/11/2026; dados inventados (Ana, Beto, Carla, Banco Azul, Banco Verde).
"""
import unittest

from tests.tela_base import Tela, base, BANCOS
from tests.test_tela_caixa import desp, rec
from tests.test_tela_invest import INVS

LANCS = [rec("l-sal", "Salário", 5000, "2026-10-05", True, categoria="c-salario", conta="k-verde"),
         desp("l-mer", "Mercado", 800, "2026-10-10", True, categoria="c-mercado"),
         desp("l-res", "Restaurante", 200, "2026-11-01", True, categoria="c-restaurantes"),
         desp("l-mer2", "Mercado", 600, "2026-11-01", True, categoria="c-mercado"),
         rec("l-sal2", "Salário", 5000, "2026-11-05", False, categoria="c-salario", conta="k-verde")]
IDS = ["g-resumo", "g-fluxo", "g-saldo", "g-por-categoria", "g-evolucao", "g-divisao"]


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
        self.assertEqual([n[0] for n in nums], ["Saldo em caixa", "Gastos em novembro", "Sobrou por mês", "Patrimônio"])
        self.assertTrue(all(n[2] for n in nums), "cada número com o ícone (o PADROES.md, «Os números do resumo»)")
        self.assertEqual(nums[1][1], "R$ 800", "os gastos do mês: o mercado e o restaurante")
        self.assertIn("19.600", nums[3][1], "Todos: os meus e os de terceiros")
        # os gráficos desenhados, sem a chave do Prever o dia a dia (uma opção, não um gráfico)
        for ch in ("#ch-fluxo", "#ch-saldo", "#ch-evo"):
            self.assertEqual(self.conta(f"#app {ch} svg"), 1, ch)
        self.assertEqual(self.conta('#g-fluxo [role="switch"]'), 0)
        self.assertGreater(self.conta("#g-por-categoria .pilha > i"), 0, "os gastos do mês por categoria")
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
        self.assertEqual(self.texto("#app .g-filtros .agrupar-val"), "· 6 + 6 · Terceiros")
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
        self.assertEqual(self.ids(), [])

    def test_so_o_caixa_ou_so_os_investimentos(self):
        self.graficos(base(bancos=BANCOS, lancamentos=LANCS))
        self.assertEqual(self.ids(), ["g-resumo", "g-fluxo", "g-saldo", "g-por-categoria"])
        self.assertEqual(self.conta('#app .g-filtros [data-a="filtro"]'), 0, "sem investimentos, sem o De quem")
        self.graficos(base(bancos=BANCOS, investimentos=INVS))
        self.assertEqual(self.ids(), ["g-resumo", "g-evolucao", "g-divisao"])
        self.assertEqual(self.conta('#app .g-filtros [data-a="cx-periodo"]'), 0, "sem o caixa, sem o período")
        self.assertEqual([n[0] for n in self.numeros()], ["Patrimônio"])

    def test_pelo_caminho(self):
        # o /graficos (o abanova.js e os links /app/<slug>/graficos) abre a tela
        self.abrir(base(bancos=BANCOS, lancamentos=LANCS))
        self.js("(T.ROTA_HA = '/graficos', T.irRotaHA(), true)")
        self.esperar()
        self.assertEqual(self.js("[T.S.ui.tab, T.S.ui.maisTela]"), ["mais", "graficos"])
        self.assertEqual(self.texto("#app .cab h1"), "Gráficos")


class TestGraficosComputador(_Graficos):
    LARGURA, ALTURA = 1280, 900

    def test_na_barra_lateral_acima_do_relatorio_e_em_mosaico(self):
        self.abrir(base(bancos=BANCOS, investimentos=INVS, lancamentos=LANCS))
        nomes = self.js("[...document.querySelectorAll('#lado .side-nav .side-link span:first-of-type')].map(s => s.textContent)")
        self.assertEqual(nomes, ["Agora", "Caixa", "Investimentos", "Gráficos", "Relatório", "Mais"])
        self.clicar('#lado .side-link[data-v="graficos"]')
        self.assertEqual(self.js("[T.S.ui.tab, T.S.ui.maisTela]"), ["mais", "graficos"])
        self.assertEqual(self.js("[...document.querySelectorAll('#lado [aria-current=\"page\"]')].map(e => e.textContent.trim())"), ["Gráficos"])
        self.assertEqual(self.js("getComputedStyle(document.querySelector('#app .uplink')).display"), "none", "sem o ‹ Mais: veio da barra lateral")
        self.assertEqual(self.js("document.querySelector('#lado .side-link[data-v=\"graficos\"]').dataset.caminho"), "/graficos")
        # o mosaico: duas colunas; numa coluna, um cartão começa depois do de cima; no fim, as duas acabam juntas
        self.assertTrue(self.js("document.querySelector('#app .g-mosaico').classList.contains('mos-on')"))
        caixas = self.js("[...document.querySelectorAll('#app .g-mosaico > .card')].map(c => (r => [Math.round(r.left), Math.round(r.top), Math.round(r.bottom)])(c.getBoundingClientRect()))")
        colunas = {}
        for x, t, b in caixas:
            colunas.setdefault(x, []).append((t, b))
        self.assertEqual(len(colunas), 2, caixas)
        for cs in colunas.values():
            cs.sort()
            for (t0, b0), (t1, _) in zip(cs, cs[1:]):
                self.assertGreaterEqual(t1, b0, "um embaixo do outro, sem cobrir")
        fins = [max(b for _, b in cs) for cs in colunas.values()]
        self.assertLessEqual(abs(fins[0] - fins[1]), 3, "o último de cada coluna estica até o mais comprido")
        # no Mais, a linha dos Gráficos não aparece (já está na barra)
        self.clicar('#lado [data-a="tab"][data-v="mais"]')
        self.assertFalse(self.pg.locator('#app .menu-row[data-v="graficos"]').is_visible())


if __name__ == "__main__":
    unittest.main()
