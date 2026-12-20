"""1.188.1 (o GitHub, com as letras do Linux: a 320 px, o Como da Nova oportunidade com a letra em 13 px): com 360 px ou menos,
as três escolhas do Como (Investindo, Gastando, Outro plano) ficam uma embaixo da outra, cada uma com 50 px, na letra de 14 px.
Dados inventados (Banco Azul)."""
import unittest

from tests.tela_base import Tela, base, BANCOS, sync_playwright

COMO = """() => { const g = [...document.querySelectorAll('.seg.mini')].find(s => s.querySelector('[data-a="fmeta-seg"][data-k="tipo"]'));
  return g ? [...g.children].map(b => { const r = b.getBoundingClientRect(); return [Math.round(r.left), Math.round(r.top), Math.round(r.height), getComputedStyle(b).fontSize]; }) : null; }"""


@unittest.skipUnless(sync_playwright, "precisa do playwright")
class TestComoDaOportunidade(Tela):
    def test_uma_embaixo_da_outra_no_celular_estreito(self):
        for w, pilha in ((320, True), (390, False)):
            self.pg.set_viewport_size({"width": w, "height": 860})
            self.abrir(base(bancos=BANCOS))
            self.js("(T.abrirMeta(null), T.pintarFolha(), true)")
            self.esperar()
            bs = self.pg.evaluate(COMO)
            self.assertEqual(len(bs), 3, w)
            self.assertTrue(all(b[3] == "14px" for b in bs), f"{w}: a letra de 14 px ({bs})")
            if pilha:
                self.assertEqual(len({b[0] for b in bs}), 1, f"{w}: uma embaixo da outra ({bs})")
                self.assertTrue(all(b[2] >= 50 for b in bs), f"{w}: cada uma com 50 px ({bs})")
            else:
                self.assertEqual(len({b[1] for b in bs}), 1, f"{w}: numa linha ({bs})")
        self.pg.set_viewport_size({"width": self.LARGURA, "height": self.ALTURA})


if __name__ == "__main__":
    unittest.main()
