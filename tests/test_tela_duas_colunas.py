"""1.174.0 (o dono, com os prints do computador: a Carteira com Mãe e Bens da casa um embaixo do outro, «colocar em duas
colunas»; o grupo Atrasados do Caixa, «colocar em duas colunas»): com 1000 px ou mais, os grupos da Carteira lado a lado (o
aberto com os investimentos numa coluna; um grupo só, na largura toda) e as linhas de cada grupo do Caixa em duas colunas.
No celular, nada muda. Dados inventados (Ana, Beto, Carla, Banco Azul, Banco Verde)."""
import unittest

from tests.tela_base import Tela, base, BANCOS, sync_playwright
from tests.test_tela_graficos import LANCS
from tests.test_tela_invest import INVS

CAIXAS = """(sel) => [...document.querySelectorAll(sel)].filter(e => e.getClientRects().length).map(e => {
  const r = e.getBoundingClientRect(); return [Math.round(r.left), Math.round(r.top), Math.round(r.width)]; })"""


@unittest.skipUnless(sync_playwright, "precisa do playwright")
class TestDuasColunas1174(Tela):
    LARGURA, ALTURA = 1280, 900

    def caixas(self, sel):
        return self.pg.evaluate(CAIXAS, sel)

    def celular(self):
        self.pg.set_viewport_size({"width": 390, "height": 844})
        self.addCleanup(lambda: self.pg.set_viewport_size({"width": self.LARGURA, "height": self.ALTURA}))
        self.esperar()

    def test_carteira_os_grupos_lado_a_lado(self):
        self.abrir(base(bancos=BANCOS, investimentos=INVS), ui={"tab": "investimentos"})
        g = self.caixas("#inv-carteira .inv-grupo")
        self.assertEqual(len(g), 3, "por banco: Banco Azul, Banco Verde e Sem banco")
        self.assertEqual(g[0][1], g[1][1], "os dois primeiros na mesma linha")
        self.assertLess(g[0][0] + g[0][2], g[1][0], "lado a lado")
        self.assertEqual((g[2][0], g[2][2]), (g[0][0], g[0][2]), "o terceiro embaixo do primeiro, da mesma largura")
        self.assertGreater(g[2][1], g[0][1])
        # aberto, os investimentos do grupo numa coluna (a largura do grupo)
        its = self.caixas("#inv-carteira .inv-grupo:first-child .inv-lista > *")
        self.assertGreater(len(its), 1)
        self.assertEqual({x for x, _, _ in its}, {g[0][0]}, "numa coluna")
        # fechado, só o título; o do lado não muda de lugar
        self.clicar('#inv-carteira .inv-grupo:first-child > .cx-grupo-h')
        g2 = self.caixas("#inv-carteira .inv-grupo")
        # medido em relação ao primeiro: fechado, a página fica mais curta e a rolagem sobe junto
        self.assertEqual((g2[1][0], g2[1][1] - g2[0][1]), (g[1][0], g[1][1] - g[0][1]), "o do lado, na mesma linha do primeiro")
        self.clicar('#inv-carteira .inv-grupo:first-child > .cx-grupo-h')
        # um grupo só (Nenhum): na largura toda, os investimentos em duas colunas, como antes
        self.clicar('#app [data-a="inv-agrupar"][data-v="nenhum"]')
        um = self.caixas("#inv-carteira .inv-grupo")
        self.assertEqual(len(um), 1)
        self.assertGreater(um[0][2], g[0][2] * 1.8, "na largura toda")
        self.assertEqual(len({x for x, _, _ in self.caixas("#inv-carteira .inv-lista > *")}), 2, "em duas colunas")
        self.clicar('#app [data-a="inv-agrupar"][data-v="banco"]')
        self.celular()
        self.assertEqual(len({(x, w) for x, _, w in self.caixas("#inv-carteira .inv-grupo")}), 1, "no celular, um embaixo do outro")

    def test_caixa_as_linhas_de_cada_grupo_em_duas_colunas(self):
        self.abrir(base(bancos=BANCOS, lancamentos=LANCS), ui={"tab": "caixa", "descAberto": None})
        # novembro, por data: o dia 1 com o Restaurante e o Mercado; o dia 5 com o Salário
        dias = self.js("[...document.querySelectorAll('#app .cx-grupo')].map(g => g.querySelectorAll('.cx-it').length)")
        self.assertEqual(dias, [2, 1])
        um = self.caixas("#app .cx-grupo:first-of-type .cx-it")
        self.assertEqual(um[0][1], um[1][1], "as duas linhas do dia 1 lado a lado")
        self.assertLess(um[0][0], um[1][0])
        self.assertLessEqual(abs(um[0][2] - um[1][2]), 1, "da mesma largura")
        self.assertEqual(self.js("getComputedStyle(document.querySelector('#app .cx-grupo:first-of-type .cx-it')).boxShadow") != "none", True,
                         "a linha fina em pé entre as duas colunas")
        cinco = self.caixas("#app .cx-grupo:nth-of-type(2) .cx-it")
        self.assertEqual(cinco[0][0], um[0][0], "o sozinho na esquerda")
        self.assertEqual(self.js("getComputedStyle(document.querySelector('#app .cx-grupo:nth-of-type(2) .cx-it')).boxShadow"), "none", "sem a linha em pé")
        # cada linha continua abrindo o lançamento
        self.clicar('#app .cx-grupo:first-of-type .cx-it:nth-child(2) .lanc')
        self.assertIsNotNone(self.folha())
        self.js("(T.fecharFolha(true), true)")
        self.celular()
        self.assertEqual(len({x for x, _, _ in self.caixas("#app .cx-grupo .lanc")}), 1, "no celular, uma coluna")
        self.assertEqual(self.js("getComputedStyle(document.querySelector('#app .cx-it')).display"), "contents", "no celular, como antes")


if __name__ == "__main__":
    unittest.main()
