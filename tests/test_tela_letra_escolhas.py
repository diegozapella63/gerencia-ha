"""1.187.1 (o dono, na revisão dos padrões: "é raio de fonte que uma hora tá de um tamanho, do nada no botão de baixo de
outro"; a skill padroes-tela: os botões de escolha em 500 14px, e a grade numa linha só quando cabe): nenhuma escolha em
botões (o .seg, fora as abas) com a letra diminuída pelo semcorte.js. Quando as opções não cabem numa linha com 14 px, a grade
vai para duas linhas (o Agrupar por do Investimentos em 2 × 2), em vez de a letra cair para uns 11 px. No celular (390 e 320
px) e no computador (1280 px, numa linha só), nas mesmas telas do teste das alturas. Dados inventados (Ana, Beto, Banco Azul)."""
import os
import unittest

from tests import test_tela_alturas as A
from tests.tela_base import Tela, base, BANCOS
from tests.test_tela_caixa import NET, PADARIA
from tests.test_tela_invest import INVS

LETRA = "14px"
ESCOLHAS = ":is(.seg:not(.bc-abas) > button, .chips:not(.rola) > .chip)"  # 1.188.0: também as grades de botões (.chips)
MEDIR = """(sel) => [...document.querySelectorAll(sel)].filter(e => e.offsetParent && e.textContent.trim())
  .map(e => { const s = getComputedStyle(e); return [s.fontSize, e.scrollWidth > e.clientWidth + 1, e.closest('.seg, .chips').className + ' ' + e.textContent.replace(/\\s+/g, ' ').trim().slice(0, 24), e.classList.contains('sc-sem-ic') || [...e.querySelectorAll('svg')].some(i => !i.getClientRects().length)]; })"""
LINHAS = """(sel) => [...document.querySelectorAll(sel)].filter(g => g.offsetParent)
  .map(g => new Set([...g.children].filter(b => b.offsetParent).map(b => Math.round(b.getBoundingClientRect().top))).size)"""


class TestLetraDasEscolhas(A.TestAlturas):
    """As telas do TestAlturas (as quatro abas de Configurações, as de Mais, as três abas e os formulários), conferidas pela
    letra das escolhas: 14 px em todas, nada passando da borda do botão."""

    def fora(self, onde, dentro="body", vazio=False):
        self.pg.evaluate("() => window.semCorte && window.semCorte.conferir(document)")  # depois de o semcorte.js resolver o que não cabe
        ms = self.pg.evaluate(MEDIR, f"{dentro} {ESCOLHAS}")
        return [x for x in ms if x[0] != LETRA or x[1] or x[3]]  # 1.188.0: nem sem o ícone (o dono: "sem icones que é o padrão")

    def conferir(self, onde, dentro="body", vazio=False):
        self.__dict__.setdefault("ruins", []).extend([onde, *x] for x in self.fora(onde, dentro, vazio))

    def todas(self):
        """Todas as telas e, no fim, a lista das escolhas fora (de uma vez, para ver tudo o que falta)."""
        super().todas()
        self.assertEqual(self.__dict__.get("ruins", []), [], f"as escolhas em {LETRA}, sem passar da borda")


class TestAgruparPor(Tela):
    """O Agrupar por do Investimentos (Banco, De quem, Vencimento, Nenhum) e o do Caixa (Data, Categoria, Conta, Situação,
    Nenhum): no celular em duas linhas e cada botão em 14 px; no computador, numa linha só."""

    def medir(self, largura, ui):
        self.pg.set_viewport_size({"width": largura, "height": 860})
        self.addCleanup(lambda: self.pg.set_viewport_size({"width": self.LARGURA, "height": self.ALTURA}))
        self.abrir(base(bancos=BANCOS, investimentos=INVS, lancamentos=[PADARIA, NET]), ui=ui)
        self.pg.evaluate("() => window.semCorte && window.semCorte.conferir(document)")
        letras = self.pg.evaluate(MEDIR, "#app .agrupar-seg > button")
        if os.environ.get("GERENCIA_SHOTS"):  # os prints para conferir a olho
            self.pg.locator("#app .agrupar-seg").first.scroll_into_view_if_needed()
            self.pg.screenshot(path=os.path.join(os.environ["GERENCIA_SHOTS"], f"agrupar-{ui['tab']}-{largura}.png"))
        return letras, self.pg.evaluate(LINHAS, "#app .agrupar-seg")

    def test_investimentos_e_caixa(self):
        # no Investimentos, dois: o dos investimentos (Banco, De quem, Vencimento, Nenhum) e o dos bancos (Banco, De quem, Tipo, Liquidez)
        for ui, n in (({"tab": "investimentos"}, 8), ({"tab": "caixa"}, 5)):
            for largura, linhas in ((390, 2), (320, None), (1280, 1)):
                with self.subTest(aba=ui["tab"], largura=largura):
                    letras, ls = self.medir(largura, ui)
                    self.assertEqual(len(letras), n, "as opções à vista")
                    self.assertEqual([x for x in letras if x[0] != LETRA or x[1]], [], "todas em 14 px, sem passar da borda")
                    if linhas:
                        self.assertEqual(set(ls), {linhas}, "duas linhas no celular, uma no computador")
                    else:
                        self.assertGreaterEqual(min(ls), 2)


if __name__ == "__main__":
    unittest.main()
