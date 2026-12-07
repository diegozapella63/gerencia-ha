"""Tela: o texto de um botão nunca é cortado (o PADROES.md; o dono, com o print do Lançamentos e do Recebimento cortados no
celular: "os textos nunca devem cortar nos botões, em todos os apps, coloca no padrão"). Com a letra do celular maior (aqui,
a letra dos botões em 21 px), o semcorte.js (o mesmo arquivo dos outros apps) tira o ícone da fileira, leva o nome para a
linha de baixo e, se preciso, diminui a letra; com a letra de volta ao normal, os botões voltam ao de sempre. Dados
inventados (Ana, Beto, Banco Azul)."""
import unittest

from tests.tela_base import Tela, base, BANCOS
from tests.test_tela_datas import INV

GRANDE = """() => { const s = document.createElement('style'); s.id = 'letra-grande';
  s.textContent = '.seg > button, .btn, .chip { font-size: 21px !important; }'; document.head.appendChild(s); }"""
NORMAL = "() => { const s = document.getElementById('letra-grande'); if (s) s.remove(); }"
# os botões à vista que cortam o texto (o mesmo que o semcorte.js confere) e os que ele ajudou
CORTADOS = """() => [...document.querySelectorAll('.seg > button, .btn, .chip')].filter(b => b.offsetParent && b.textContent.trim()
  && window.semCorte.corta(b)).map(b => b.textContent.replace(/\\s+/g, ' ').trim())"""
AJUDADOS = """(sel) => [...document.querySelectorAll(sel)].filter(b => b.offsetParent).map(b => [b.textContent.replace(/\\s+/g, ' ').trim(),
  ['sc-sem-ic', 'sc-quebra', 'sc-parte'].filter(c => b.classList.contains(c)).join(' '), b.style.fontSize])"""
QUADROS = "() => new Promise(r => requestAnimationFrame(() => requestAnimationFrame(r)))"


class TestSemCorte(Tela):
    maxDiff = None

    def grande(self):
        self.pg.evaluate(GRANDE)
        self.addCleanup(lambda: self.pg.evaluate(NORMAL))
        return self.pg.evaluate("() => window.semCorte.conferir(document)")

    def test_o_caixa_com_a_letra_grande(self):
        # 1.146.0: o Lançamentos, o Fluxo e o Categorias viraram abas (as das Configurações); a fileira que cortava fica de
        # exemplo numa barra de escolhas com os nomes compridos, num celular estreito
        self.pg.set_viewport_size({"width": 320, "height": 700})
        self.addCleanup(lambda: self.pg.set_viewport_size({"width": self.LARGURA, "height": self.ALTURA}))
        self.abrir(base(bancos=BANCOS, investimentos=[INV]), ui={"tab": "caixa", "cxModo": "categorias"})
        self.assertEqual(self.pg.evaluate(CORTADOS), [], "com a letra normal, nada corta")
        self.pg.evaluate("""() => { const d = document.createElement('div'); d.className = 'seg'; d.id = 'sc-teste'; d.style.cssText = 'width:280px;flex-wrap:nowrap';
          d.innerHTML = ['Lançamentos', 'Recebimentos'].map(n => `<button style="white-space:nowrap;overflow:hidden"><svg class="ic-s" viewBox="0 0 24 24"></svg>${n}</button>`).join('');
          document.querySelector('#app').prepend(d); }""")
        self.addCleanup(lambda: self.pg.evaluate("() => { const d = document.getElementById('sc-teste'); if (d) d.remove(); }"))
        self.pg.evaluate(GRANDE)
        self.addCleanup(lambda: self.pg.evaluate(NORMAL))
        antes = self.pg.evaluate(CORTADOS)
        self.assertIn("Recebimentos", " ".join(antes), "a letra grande cortava o nome")
        self.assertGreater(self.pg.evaluate("() => window.semCorte.conferir(document)"), 0)
        self.assertEqual(self.pg.evaluate(CORTADOS), [], "nenhum botão corta")
        fileira = self.pg.evaluate(AJUDADOS, "#sc-teste > button")
        self.assertTrue(all("sc-sem-ic" in f[1] for f in fileira), f"sem o ícone: {fileira}")
        # a letra volta ao normal: com a largura de novo, tudo volta ao de sempre
        self.pg.evaluate(NORMAL)
        self.pg.evaluate("() => window.semCorte.conferir(document)")
        self.assertTrue(all(not f[1] and not f[2] for f in self.pg.evaluate(AJUDADOS, ".seg > button")), "os botões de volta ao de sempre")

    def test_o_tipo_da_nova_despesa(self):
        self.abrir(base(bancos=BANCOS))
        self.js("(T.abrirLancamento(null, { tipo: 'despesa' }), true)")
        self.esperar()
        self.grande()
        self.assertEqual(self.pg.evaluate(CORTADOS), [], "nenhum botão corta")
        tipo = " ".join(f[0] for f in self.pg.evaluate(AJUDADOS, ".folha .tipo-seg > button"))
        self.assertIn("Recebimento", tipo)

    def test_no_celular_estreito(self):
        self.pg.set_viewport_size({"width": 320, "height": 700})
        self.addCleanup(lambda: self.pg.set_viewport_size({"width": self.LARGURA, "height": self.ALTURA}))
        d = base(bancos=BANCOS, investimentos=[INV])
        for ui in ({"tab": "caixa"}, {"tab": "investimentos"}, {"tab": "mais", "maisTela": "beneficios"},
                   {"tab": "mais", "maisTela": "config", "maisAba": "aparencia"}):
            self.abrir(d, ui=ui)
            self.grande()
            self.assertEqual(self.pg.evaluate(CORTADOS), [], f"{ui}: nenhum botão corta")
            self.pg.evaluate(NORMAL)


if __name__ == "__main__":
    unittest.main()
