"""1.178.0: o Todos e o Os que faltam na largura toda do cartão, o Usei e o Descartar redondos (só o ícone) e os grupos do
Caixa como cartões do app."""
import unittest

from tests.tela_base import Tela, base, BANCOS, sync_playwright
from tests.test_tela_beneficios import TelaBen, VIP, CREDITO, SEGURO
from tests.test_tela_graficos import LANCS
from tests.test_tela_invest import INVS

# a caixa de conteúdo de um cartão (sem a borda e o respiro): [esquerda, direita]
CONTEUDO = """(sel) => { const c = document.querySelector(sel), s = getComputedStyle(c), r = c.getBoundingClientRect();
  const e = r.left + parseFloat(s.borderLeftWidth) + parseFloat(s.paddingLeft); return [e, e + c.clientWidth - parseFloat(s.paddingLeft) - parseFloat(s.paddingRight)]; }"""
CAIXA = """(sel) => [...document.querySelectorAll(sel)].map(e => { const r = e.getBoundingClientRect(); return [r.left, r.right, r.top, r.bottom, r.width, r.height]; })"""
ESTILO = """(sel) => { const s = getComputedStyle(document.querySelector(sel));
  return [s.backgroundColor, s.borderTopWidth, s.borderTopStyle, s.borderTopColor, s.borderLeftWidth, s.borderRadius]; }"""


def largura(t, w):
    t.pg.set_viewport_size({"width": w, "height": 900})
    t.pg.wait_for_timeout(200)


@unittest.skipUnless(sync_playwright, "precisa do playwright")
class TestTodosNaLarguraToda(TelaBen):
    def test_os_dois_botoes_de_uma_borda_a_outra(self):
        # o dono: «fazer os botoes todos e os que faltam ocupar a largura inteira do card»
        self.abrir_ben([VIP, CREDITO, SEGURO])
        self.addCleanup(lambda: self.pg.set_viewport_size({"width": 390, "height": 844}))
        for w in (390, 1280):
            largura(self, w)
            for c in ("#ben-cartoes", "#beneficios", "#metas"):
                e, d = self.pg.evaluate(CONTEUDO, c)
                b = self.pg.evaluate(CAIXA, f"{c} .ben-lote > .btns-2 .btn")
                self.assertEqual(len(b), 2, (w, c))
                self.assertAlmostEqual(b[0][0], e, delta=1, msg=f"{w} {c}: o Todos na borda esquerda do conteúdo")
                self.assertAlmostEqual(b[1][1], d, delta=1, msg=f"{w} {c}: o Os que faltam na borda direita")
                self.assertAlmostEqual(b[0][4], b[1][4], delta=1, msg=f"{w} {c}: do mesmo tamanho")
                self.assertEqual(b[0][2], b[1][2], f"{w} {c}: lado a lado")
                # 1.181.0 (o dono: "pode tirar essa info de todos os pontos"): sem o texto de cima
                self.assertEqual(self.pg.locator(f"{c} .ben-lote > .ajuda").count(), 0, (w, c))
                # os dois de contorno, na cor normal (o PADROES.md, «Todos ou os que faltam»)
                self.assertEqual(self.js(f"[...document.querySelectorAll('{c} .ben-lote > .btns-2 .btn')].map(b => [getComputedStyle(b).backgroundColor, getComputedStyle(b).color]).map(String).filter((v, i, a) => a.indexOf(v) === i).length"), 1)


@unittest.skipUnless(sync_playwright, "precisa do playwright")
class TestBotoesRedondos(TelaBen):
    def redondo(self, sel, nome, tam=40):
        r = self.js(f"""(() => {{ const b = document.querySelector('{sel}'), s = getComputedStyle(b), x = b.getBoundingClientRect(), i = b.querySelector('svg').getBoundingClientRect();
          return [Math.round(x.width), Math.round(x.height), s.borderRadius, s.borderTopStyle, b.innerText.trim(), b.getAttribute('aria-label'), b.getAttribute('title'),
            getComputedStyle(b.querySelector('.bt-t')).display, Math.round(i.width)]; }})()""")
        self.assertEqual(r, [tam, tam, "999px", "solid", "", nome, nome, "none", 18], sel)

    def test_usei_e_descartar_so_com_o_icone(self):
        # o dono: «botão usei deixa somente o icone, e deixa arrendondado, igual o inventaria, mesma coisa ali para o descartar»
        self.abrir_ben([VIP, CREDITO])
        # o texto de cima diz o que a tela mostra: o ✓, não o nome que saiu do botão
        self.assertIn("Toque no ✓ para descontar.", self.texto("#beneficios"))
        self.assertIn("Toque no ✓ para descontar.", self.texto("#ben-cartoes"))
        self.redondo('#beneficios [data-a="ben-usar"][data-id="bn-cred"]', "Usei")
        self.redondo('[data-a="ben-usar"][data-id="bn-vip"]', "Usei 1")
        self.assertEqual(self.js("document.querySelector('[data-a=\"ben-usar\"][data-id=\"bn-cred\"] svg path').getAttribute('d')").startswith("m5 12.5"), True, "o check")
        # à direita da linha, como antes
        for b in ("bn-cred", "bn-vip"):
            r = self.js(f"""(() => {{ const b = document.querySelector('[data-a="ben-usar"][data-id="{b}"]'), l = b.closest('.ben-row');
              return [b.getBoundingClientRect().right, l.getBoundingClientRect().right]; }})()""")
            self.assertAlmostEqual(r[0], r[1], delta=1, msg=b)
        # o Descartar do Para conferir
        self.addCleanup(lambda: self.js("(T.S.loteBen = null, true)"))
        self.js("(T.S.loteBen = { achados: { 'conta:k-beto': { beneficios: [{ nome: 'Sala VIP' }] } } }, T.render(), true)")
        self.redondo('#ben-cartoes .achado-row [data-a="achado-tirar"]', "Descartar")
        self.assertFalse(self.js("document.querySelector('#ben-cartoes [data-a=\"achado-tirar\"] svg path').getAttribute('d')").startswith("m5 12.5"), "o X, não o check")
        r = self.js("""(() => { const b = document.querySelector('#ben-cartoes [data-a="achado-tirar"]'), l = b.closest('.ben-row');
          return [b.getBoundingClientRect().right, l.getBoundingClientRect().right]; })()""")
        self.assertAlmostEqual(r[0], r[1], delta=1, msg="à direita")
        # no celular estreito, 36 px (o InventarIA)
        self.pg.set_viewport_size({"width": 320, "height": 800})
        self.addCleanup(lambda: self.pg.set_viewport_size({"width": 390, "height": 844}))
        self.pg.wait_for_timeout(200)
        self.js("(T.S.loteBen = { achados: { 'conta:k-beto': { beneficios: [{ nome: 'Sala VIP' }] } } }, T.render(), true)")
        self.redondo('#ben-cartoes [data-a="achado-tirar"]', "Descartar", 36)
        self.redondo('[data-a="ben-usar"][data-id="bn-cred"]', "Usei", 36)
        self.assertFalse(self.pg.evaluate("document.documentElement.scrollWidth > innerWidth"))
        # o Resgatei das Milhas continua com o nome
        self.assertEqual(self.conta(".ben-usar:not(.redondo)"), 0)


@unittest.skipUnless(sync_playwright, "precisa do playwright")
class TestGruposDoCaixa(Tela):
    def test_cada_grupo_e_um_cartao(self):
        # o dono, com o print do Atrasados e o do ResolvIA: «está sem bordas no gerencia e o padrão é ter bordas»
        self.abrir(base(bancos=BANCOS, lancamentos=LANCS), ui={"tab": "caixa", "descAberto": None})
        self.addCleanup(lambda: self.pg.set_viewport_size({"width": 390, "height": 844}))
        for w in (390, 1280):
            largura(self, w)
            self.assertEqual(self.conta("#app .cx-grupo"), 2, w)
            card = self.pg.evaluate(ESTILO, "#app .card.alto-lista")
            self.assertEqual(card[1:4], ["1px", "solid", self.pg.evaluate(ESTILO, "#app .card.alto-lista")[3]])
            for g in ("#app .cx-grupo:first-of-type", "#app .cx-grupo:nth-of-type(2)"):
                self.assertEqual(self.pg.evaluate(ESTILO, g), card, f"{w}: o fundo, a borda e os cantos de um cartão")
            a, b = self.pg.evaluate(CAIXA, "#app .cx-grupo")
            self.assertAlmostEqual(b[2] - a[3], 18, delta=1, msg=f"{w}: 18 px entre os grupos")
            c = self.pg.evaluate(CAIXA, "#app .card.alto-lista")[0]
            self.assertAlmostEqual(a[0], c[0], delta=1, msg="na mesma largura dos outros cartões")
            self.assertAlmostEqual(a[1], c[1], delta=1)
            # dentro, as linhas sem o quadrinho de cada uma, com o respiro do cartão
            self.assertEqual(self.js("[...document.querySelectorAll('#app .cx-grupo .lanc')].map(l => getComputedStyle(l).borderLeftWidth + ' ' + getComputedStyle(l).borderTopLeftRadius).filter((v, i, x) => x.indexOf(v) === i)"), ["0px 0px"], w)
            h, l = self.pg.evaluate(CAIXA, "#app .cx-grupo:first-of-type > .cx-grupo-h")[0], self.pg.evaluate(CAIXA, "#app .cx-grupo:first-of-type .lanc")[0]
            self.assertGreater(h[0], a[0] + 10, "o título por dentro do cartão")
            self.assertGreater(l[0], a[0] + 10, "as linhas por dentro do cartão")
            self.assertLess(l[1], a[1] - 10)
            self.assertLess(b[3] - self.pg.evaluate(CAIXA, "#app .cx-grupo:nth-of-type(2) .lanc")[-1][3], 20, "o respiro embaixo")
        # fechado, só o título, com o mesmo respiro em cima e embaixo
        self.clicar("#app .cx-grupo:first-of-type > .cx-grupo-h")
        g, h = self.pg.evaluate(CAIXA, "#app .cx-grupo:first-of-type")[0], self.pg.evaluate(CAIXA, "#app .cx-grupo:first-of-type > .cx-grupo-h")[0]
        self.assertAlmostEqual(h[2] - g[2], g[3] - h[3], delta=1)
        self.clicar("#app .cx-grupo:first-of-type > .cx-grupo-h")

    def test_os_grupos_da_carteira_ficam_dentro_do_cartao_dela(self):
        self.abrir(base(bancos=BANCOS, investimentos=INVS), ui={"tab": "investimentos"})
        self.assertEqual(self.pg.evaluate(ESTILO, "#inv-carteira .inv-grupo")[1], "0px", "sem cartão dentro do cartão")


if __name__ == "__main__":
    unittest.main()
