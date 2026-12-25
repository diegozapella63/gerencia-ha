"""GerencIA 1.194.0: no computador, o botão ao lado do nome recolhe a barra do lado para só os ícones das telas (o dono: "os menus dos 8 apps com opção de
retrair o menu da direita quando aberto em tela grande"), a tela ganha a largura e o aparelho lembra. No celular, nada muda.
Dados inventados (Ana, Banco Azul)."""
import unittest

from tests.test_tela_layout_1192 import _Telas, sync_playwright

MEDE = """(lado) => { const c = lado.getBoundingClientRect(), b = lado.querySelector('.side-dobra'), t = b.getBoundingClientRect();
  const ve = (e) => !!e && e.getClientRects().length > 0 && e.getBoundingClientRect().width > 2;
  const links = [...lado.querySelectorAll('.side-link')].map((a) => { const m = a.getBoundingClientRect(), i = a.querySelector('svg').getBoundingClientRect(), s = a.querySelector('.side-badge'), q = s && s.getBoundingClientRect(), n = a.querySelector('span:not(.side-badge)');
    return { nome: n.textContent.trim(), ve: ve(n), dica: a.getAttribute('title') || '', reto: Math.abs(i.left + i.width / 2 - m.left - m.width / 2) <= 1, selo: !q || !q.width || (q.width >= 18 && q.right <= c.right) }; });
  return { larg: Math.round(c.width), nome: b.getAttribute('aria-label'), dica: b.title, tab: b.tabIndex, dentro: t.left >= c.left && t.right <= c.right, links,
    resto: [...lado.children].filter((e) => !e.matches('.side-alto, .side-nav') && ve(e)).length, rola: lado.scrollWidth > lado.clientWidth }; }"""


@unittest.skipIf(sync_playwright is None, "sem o playwright")
class TestLadoCurto(_Telas):
    def test_a_barra_recolhe(self):
        self.abrir(self.casa())
        self.largura(1280)
        self.em(tab="inicio")
        pg = self.pg
        self.addCleanup(lambda: pg.evaluate("localStorage.removeItem('gerencia.ladoCurto')"))
        a = pg.locator("#lado").evaluate(MEDE)
        antes = pg.locator("#app").evaluate("e => e.getBoundingClientRect().width")
        self.assertEqual((a["larg"], a["nome"], a["dica"], a["tab"], a["dentro"]), (272, "Recolher o menu", "Recolher o menu", -1, True))
        self.assertTrue(all(x["ve"] and not x["dica"] for x in a["links"]), a["links"])
        self.assertGreater(a["resto"], 0)
        pg.click("#lado .side-dobra")
        f = pg.locator("#lado").evaluate(MEDE)
        self.assertEqual((f["larg"], f["nome"], f["tab"], f["dentro"], f["resto"], f["rola"]), (72, "Abrir o menu", -1, True, 0, False))
        self.assertEqual([x["nome"] for x in f["links"]][:len(a["links"])], [x["nome"] for x in a["links"]])
        for x in f["links"]:  # só o ícone, no meio, com o nome na dica
            self.assertEqual((x["ve"], x["dica"], x["reto"], x["selo"]), (False, x["nome"], True, True))
        self.assertEqual(pg.locator("#app").evaluate("e => e.getBoundingClientRect().width") - antes, 200)
        self.assertEqual(pg.evaluate("localStorage.getItem('gerencia.ladoCurto')"), "true")
        pg.click("#lado .side-link[title=Relatório]")
        self.esperar()
        self.assertEqual(pg.locator("#lado [aria-current=page]").get_attribute("title"), "Relatório")
        pg.click("#lado .side-dobra")
        self.assertEqual(pg.locator("#lado").evaluate(MEDE)["larg"], 272)
        self.assertEqual(pg.evaluate("localStorage.getItem('gerencia.ladoCurto')"), "false")
        self.largura(390, 844)
        self.assertFalse(pg.locator("#lado").is_visible())
