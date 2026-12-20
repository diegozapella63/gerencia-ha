"""1.188.0 (a revisão dos padrões do agente B: "os gráficos do GerencIA passam do cartão em 320 px"): no celular estreito,
nada dentro dos cartões dos Gráficos passa da borda do cartão. Dados inventados (Ana, Banco Azul)."""
import unittest

from tests.tela_base import sync_playwright
from tests.test_tela_graficos import _Graficos

FORA = """() => { const out = [];
  for (const c of document.querySelectorAll('#app section.card.g-sec')) {
    const r = c.getBoundingClientRect();
    for (const e of c.querySelectorAll('*')) {
      if (!e.getClientRects().length) continue;
      const b = e.getBoundingClientRect();
      if (b.width && (b.right > r.right + 1 || b.left < r.left - 1))
        out.push([c.id, e.tagName.toLowerCase() + (e.id ? '#' + e.id : '') + (typeof e.className === 'string' && e.className ? '.' + e.className.trim().split(/\\s+/).join('.') : ''), Math.round(b.left - r.left), Math.round(b.right - r.right)]);
    }
  }
  return out.slice(0, 12); }"""


@unittest.skipUnless(sync_playwright, "precisa do playwright")
class TestGraficos320(_Graficos):
    LARGURA, ALTURA = 320, 800

    def test_nada_passa_do_cartao(self):
        self.graficos()
        self.esperar()
        self.assertEqual(self.pg.evaluate(FORA), [])
        self.assertFalse(self.js("document.documentElement.scrollWidth > innerWidth"), "nada passa da largura da tela")


if __name__ == "__main__":
    unittest.main()
