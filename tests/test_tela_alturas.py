"""Tela: uma altura só, a mesma em todos os apps da família (50 px), num Chromium de verdade, sem servidor (a prévia).
Botões, campos, caixas de seleção, botões de escolha (as abas de Configurações, o Tema, Toda semana/Todo mês...) e as
escolhas em botões: nas quatro abas de Configurações, nas telas de Mais e nos formulários, no celular e no computador.
Ficam de fora os botões só com ícone, os quadrinhos da IA, as linhas das listas, os interruptores e as cores.
Dados inventados (Ana, Beto, Banco Azul)."""
import unittest

from tests.tela_base import Tela, base, BANCOS
from tests.test_tela_datas import INV

ALTURA = 50
CONTROLES = ".btn, .chip, .inp, select, .pref, .seg, .mais-abas, .quem-p"
# 1.187.1: uma escolha em botões em duas linhas (no celular, quando não cabe numa com 14 px) conta cada botão: 50 px cada linha
MEDIR = """(sel) => [...document.querySelectorAll(sel)].filter(e => e.offsetParent && e.getBoundingClientRect().width > 4 && (e.textContent.trim() || e.matches('input, select, .pref')))
  .flatMap(e => { const bs = e.matches('.seg') ? [...e.children].filter(b => b.offsetParent) : [];
    const duas = new Set(bs.map(b => Math.round(b.getBoundingClientRect().top))).size > 1;
    return (duas ? bs : [e]).map(x => [x.offsetHeight, (x.className || x.tagName) + ' ' + x.textContent.replace(/\\s+/g, ' ').trim().slice(0, 30)]); })"""


class TestAlturas(Tela):
    maxDiff = None
    def fora(self, onde, dentro="body", vazio=False):
        """Os controles visíveis (de dentro de `dentro`) que não têm a altura da família."""
        self.pg.evaluate("() => window.semCorte && window.semCorte.conferir(document)")  # 1.185.0: depois de o semcorte.js resolver o que não cabe
        hs = self.pg.evaluate(MEDIR, ", ".join(f"{dentro} {c.strip()}" for c in CONTROLES.split(",")))
        self.assertTrue(hs or vazio, f"{onde}: achou os controles")
        return [x for x in hs if x[0] != ALTURA]

    def conferir(self, onde, dentro="body", vazio=False):
        self.assertEqual(self.fora(onde, dentro, vazio), [], f"{onde}: tudo com {ALTURA} px")

    def todas(self):
        d = base(bancos=BANCOS, investimentos=[INV])
        for aba in ("integracoes", "dados", "aparencia", "opcoes"):
            self.abrir(d, ui={"tab": "mais", "maisTela": "config", "maisAba": aba})
            self.conferir(f"Configurações › {aba}", "#app")
        for tela in ("bancos", "invest", "caixa", "beneficios"):
            self.abrir(d, ui={"tab": "mais", "maisTela": tela})
            # 1.174.0: no Bancos com bancos, só as linhas (os bancos sugeridos foram para o Novo banco, conferido abaixo)
            self.conferir(f"Mais › {tela}", "#app", vazio=tela == "bancos")
        for tab in ("inicio", "caixa", "investimentos"):
            self.abrir(d, ui={"tab": tab})
            self.conferir(tab, "#app", vazio=True)
        for abrir, onde in (("T.abrirLancamento(null, { tipo: 'despesa' })", "Nova despesa"), ("T.abrirInvestimento(null)", "Novo investimento"),
                            ("T.abrirInvestimento('i-cdb')", "Editar investimento"), ("T.abrirBanco('b-azul')", "Editar banco"), ("T.abrirBanco(null)", "Novo banco"),
                            ("T.abrirBeneficio(null)", "Novo benefício"), ("(T.abrirMeta(null), T.FMETA.tipo = 'gasto', T.pintarFolha())", "Nova oportunidade"),
                            ("T.abrirEscolhaNovo()", "Adicionar")):
            self.abrir(d)
            self.js(f"({abrir}, true)")
            self.esperar()
            self.conferir(onde, "#folhas", vazio=onde == "Adicionar")
        self.clicar('#folhas .op[data-a="ia"]')
        self.conferir("Ler com IA", "#folhas")

    def tamanho(self, w, h):
        self.pg.set_viewport_size({"width": w, "height": h})
        self.addCleanup(lambda: self.pg.set_viewport_size({"width": self.LARGURA, "height": self.ALTURA}))

    def test_celular(self):
        self.todas()

    def test_celular_estreito(self):
        self.tamanho(320, 700)
        self.todas()

    def test_computador(self):
        self.tamanho(1280, 860)
        self.todas()


# "Igualar nos 8": o cartão com 20 px de canto; o botão, a escolha e o campo com 12; a chave de ligar 50×30, com a bolinha branca de 24
CANTOS = """() => { const um = (s) => document.querySelector(s), r = (s) => um(s) && getComputedStyle(um(s)).borderTopLeftRadius;
  const sw = um('#app .sw'), b = sw && getComputedStyle(sw, '::after');
  return [r('#app .card'), r('#app .btn'), r('#app .seg button'), r('#folhas input.inp, #folhas select'),
    sw && [sw.offsetWidth, sw.offsetHeight, b.width, b.height, b.top, b.left, b.backgroundColor]]; }"""


class TestCantos(Tela):
    def test_cantos_e_chave_iguais_nos_8(self):
        d = base(bancos=BANCOS, investimentos=[INV])
        self.addCleanup(lambda: self.pg.emulate_media(color_scheme="light"))
        for tema in ("light", "dark"):
            self.pg.emulate_media(color_scheme=tema)
            vistos = [set(), set(), set(), set()]
            chaves = []
            for aba in ("dados", "aparencia", "opcoes"):
                self.abrir(d, ui={"tab": "mais", "maisTela": "config", "maisAba": aba})
                *cantos, chave = self.js(f"({CANTOS})()")
                for i, v in enumerate(cantos):
                    vistos[i].add(v)
                if chave:
                    chaves.append(chave)
            self.abrir(d)
            self.js("(T.abrirBanco(null), true)")
            self.esperar()
            vistos[3].add(self.js(f"({CANTOS})()")[3])
            self.assertEqual([v - {None} for v in vistos], [{"20px"}, {"12px"}, {"12px"}, {"12px"}], f"{tema}: cartão, botão, escolha e campo")
            self.assertTrue(chaves, f"{tema}: achou a chave")
            for c in chaves:
                self.assertEqual(c, [50, 30, "24px", "24px", "3px", "3px", "rgb(255, 255, 255)"], f"{tema}: a chave")


class TestTeclado(Tela):
    """1.82.4: o teclado do celular não deixa a página em volta do app (a do Home Assistant) rolada (o mesmo código dos
    outros apps, onde o teste roda com o app dentro de um quadro; aqui a tela abre do arquivo, sem quadro da mesma origem)."""

    def test_a_guarda_do_teclado_esta_ligada_e_nao_mexe_na_pagina_do_app(self):
        self.abrir()
        self.assertTrue(self.pg.evaluate("window.__tecladoCalmo === true"))
        r = self.pg.evaluate("""() => { let rolou = 0; const de = window.scrollTo; window.scrollTo = () => { rolou++; };
          const i = document.createElement('textarea'); document.body.appendChild(i);
          i.dispatchEvent(new FocusEvent('focusin', { bubbles: true })); window.scrollTo = de; i.remove(); return rolou; }""")
        self.assertEqual(r, 0, "sem página em volta, nada rola")


if __name__ == "__main__":
    unittest.main()
