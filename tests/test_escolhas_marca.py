"""1.122.0, dois padrões da família (o PADROES.md), lidos no app.js e no styles.css:

- «Escolhas em botões» (o dono: "colocar os botões no modelo padrão… esse jeito sem borda não fica bom"; "Em todo lugar"):
  a barra .seg é feita de botões com a borda, a marcada cheia na cor do app; as grades de escolhas esticam até a borda.
- «O alto das telas» (o dono: "quando eu clicar no ícone (vale para todos apps) ir para a janela inicial"): o ícone e o
  nome do app, no alto e na barra lateral, são o botão que leva ao Agora.
"""
import os
import re
import unittest

RAIZ = os.path.join(os.path.dirname(os.path.abspath(__file__)), "..")
WWW = os.path.join(RAIZ, "gerencia", "app", "www")


def ler(nome):
    with open(os.path.join(WWW, nome), encoding="utf-8") as f:
        return f.read()


CSS = ler("styles.css")
APP = ler("app.js")


def regra(sel):
    m = re.search(r"^" + re.escape(sel) + r"\s*\{([^}]*)\}", CSS, re.M)
    assert m, sel
    return m.group(1)


class Escolhas(unittest.TestCase):
    def test_a_barra_sem_fundo_cinza(self):
        seg = regra(".seg")
        self.assertNotIn("background", seg)
        self.assertNotIn("padding", seg)
        self.assertIn("gap: 8px", seg)

    def test_cada_botao_com_borda_e_o_marcado_na_cor_do_app(self):
        # 1.185.0 (o PADROES.md, «Botão de escolha»): borda de 1.5px, 500 14px, 6 px entre o ícone e o nome
        self.assertIn("border: 1.5px solid var(--line-2)", regra(".seg button"))
        self.assertIn("font: 500 14px/1.2 var(--font)", regra(".seg button"))
        self.assertIn("gap: 6px", regra(".seg button"))
        on = regra(".seg button.on")
        self.assertIn("background: var(--accent)", on)
        self.assertIn("color: var(--on-accent)", on)
        self.assertNotRegex(CSS, r"\.seg button\.on \{ background: var\(--card\)")
        self.assertNotRegex(CSS, r"\.seg button\.on \{[^}]*box-shadow")

    def test_as_coloridas_ficam_cheias_na_cor_delas(self):
        for cls, cor in (("sai-on", "sai"), ("ent-on", "entra"), ("apo-on", "apo")):
            self.assertIn(f"background: var(--{cor})", regra(f".tipo-seg button.on.{cls}"))
        self.assertIn("background: var(--terc)", regra(".dono-seg button.on.terc"))

    def test_as_grades_esticam_ate_a_borda(self):
        self.assertIn("repeat(auto-fit,", regra(".chips:not(.rola)"))
        self.assertIn("background: var(--accent)", regra(".chips:not(.rola) > .chip.on"))


class Marca(unittest.TestCase):
    def test_o_alto_e_a_barra_lateral_levam_ao_agora(self):
        botao = ('<button type="button" class="{} marca" data-a="tab" data-v="inicio" tabindex="-1" '
                 'aria-label="Ir para o Agora" title="Agora">${{iconeApp()}}Gerenc<span>IA</span></button>')
        self.assertIn(botao.format("brand"), APP)
        self.assertIn(botao.format("side-brand").replace("Gerenc<span>IA</span>", "${CURTO ? '' : 'Gerenc<span>IA</span>'}"), APP)  # recolhida, só o ícone
        self.assertNotIn('<span class="brand">${iconeApp()}', APP)
        self.assertNotIn('<div class="side-brand">', APP)

    def test_o_inicio_e_o_agora(self):
        self.assertIn("link('inicio', 'Agora', 'clock')", APP)
        self.assertIn("button.marca { text-align: left;", CSS)


if __name__ == "__main__":
    unittest.main()
