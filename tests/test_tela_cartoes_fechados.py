"""1.188.0 (o dono, com os prints do Recompensas e do Rotinas da CronologIA: "Cards fora do tamanho padrão, revisar todos os
apps, os cards devem ter uma altura padrão em TODOS os APPS"): fechado, todo cartão com título tem a mesma altura, 78 px por
dentro mais a borda, com ou sem a linha de baixo do título (o valor do Fim do mês, o das Dicas), no Agora e no
Investimentos. Dados inventados (Ana, Banco Azul)."""
import unittest

from tests.tela_base import Tela, base, BANCOS, sync_playwright
from tests.test_tela_invest import INVS

ALTURAS = """() => [...document.querySelectorAll('#app .card.dobra.fechada')].filter(e => e.offsetParent)
  .map(e => [(e.id || e.className).slice(0, 40), Math.round(e.getBoundingClientRect().height)])"""


@unittest.skipUnless(sync_playwright, "precisa do playwright")
class TestCartoesFechados(Tela):
    def test_a_mesma_altura(self):
        todos = []
        for w in (390, 1280):
            self.pg.set_viewport_size({"width": w, "height": 900})
            for aba in ("inicio", "investimentos"):
                self.abrir(base(bancos=BANCOS, investimentos=INVS), ui={"tab": aba})
                # todos os títulos fechados (no celular, o Fechar tudo é só o ícone): um toque em cada título aberto
                while self.pg.locator("#app .card.dobra:not(.fechada) > .rot:visible").count():
                    self.pg.locator("#app .card.dobra:not(.fechada) > .rot:visible").first.click()
                    self.esperar()
                alt = self.pg.evaluate(ALTURAS)
                self.assertGreaterEqual(len(alt), 1, f"{w} {aba}: os cartões fechados ({alt})")
                todos += alt
                self.assertTrue(all(78 <= h <= 80 for _, h in alt), f"{w} {aba}: a mesma altura ({alt})")
        self.assertGreaterEqual(len({n for n, _ in todos}), 2, f"cartões diferentes conferidos ({todos})")
        self.pg.set_viewport_size({"width": self.LARGURA, "height": self.ALTURA})


if __name__ == "__main__":
    unittest.main()
