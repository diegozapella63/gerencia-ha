"""GerencIA 1.171.0, dois pedidos do dono "para todos os apps" (dados inventados: Ana, Beto, Banco Azul...):

- "a tela do falar pode ficar bem menor, para todos os apps": no computador, o Falar (e o Transcrevendo… depois dele),
  passo da janela Ler com IA, tem até 440 px, no meio da área ao lado da barra lateral; o microfone, os textos, o erro e o
  Pronto cabem, e nada corta. Nos outros passos, a largura de sempre. No celular (390 px), a largura toda, como antes.
- "se eu aperto f3 ele abre o conversa, mas quando aperto f3 de novo ele não fecha a conversa, ajustar, para todos os
  apps": o F3 abre a Conversa (o teclas.js) e, com ela aberta, fecha pelo caminho do X; com outra janela por cima, nada.
"""
import unittest

from tests.tela_base import Tela, base, BANCOS

# a janela de cima: a largura, a distância do meio da área dela (de left até a borda direita) e se tudo cabe
MEDIDA = """() => { const f = document.querySelector('#folhas .folha'), r = f.getBoundingClientRect(), c = f.querySelector('.folha-corpo');
  const esq = parseFloat(getComputedStyle(f).left) || 0, meio = (esq + document.documentElement.clientWidth) / 2;
  const dentro = [...f.querySelectorAll('.voz-mic, .voz-estado, .voz-dica, .msg-erro, .folha-pe .btn')].every(e => {
    const b = e.getBoundingClientRect(); return b.left >= r.left - 0.5 && b.right <= r.right + 0.5; });
  return { largura: Math.round(r.width), meio: Math.round(r.left + r.width / 2 - meio), dentro, corta: c.scrollWidth > c.clientWidth,
           falar: f.classList.contains('falar') }; }"""
PARADA = "() => { const f = document.querySelector('#folhas .folha.on'); return !!f && getComputedStyle(f).transform === 'none'; }"


class _Falar:
    """O Falar pequeno: a mesma conferência no computador e no celular (só a largura esperada muda)."""
    ESPERADO = 440

    def abrir_falar(self):
        self.abrir(base(bancos=BANCOS))
        self.js("(T.S.voz = { pronta: true }, T.render(), true)")
        self.js("(T.abrirIA('caixa', 'voz'), true)")
        self.pg.wait_for_selector("#folhas .folha.falar .voz-estado")
        self.pg.wait_for_function(PARADA)

    def test_o_falar_pequeno(self):
        self.abrir_falar()
        m = self.js(f"({MEDIDA})()")
        self.assertEqual((m["largura"], m["falar"]), (self.ESPERADO, True), m)
        self.assertLessEqual(abs(m["meio"]), 1, f"no meio ({m})")
        self.assertTrue(m["dentro"] and not m["corta"], f"tudo dentro, nada cortado ({m})")
        # com o erro: a caixa do erro também cabe, e o texto quebra
        self.js("(T.pararFala(), T.IAS.rec = 'off', T.IAS.erro = 'O microfone está bloqueado para o Home Assistant. Libere no cadeado ao lado do endereço ou, no celular, nas permissões do app.', T.pintarFolha(), true)")
        m = self.js(f"({MEDIDA})()")
        self.assertEqual(m["largura"], self.ESPERADO, m)
        self.assertTrue(m["dentro"] and not m["corta"], f"com o erro, tudo dentro ({m})")
        # o Transcrevendo… depois do Falar, também pequeno; de volta à entrada, a largura de sempre
        self.js("(T.IAS.etapa = 'transcrevendo', T.pintarFolha(), true)")
        self.assertEqual(self.js(f"({MEDIDA})()")["largura"], self.ESPERADO)
        self.js("(T.IAS.etapa = 'entrada', T.IAS.erro = '', T.pintarFolha(), true)")
        m = self.js(f"({MEDIDA})()")
        self.assertFalse(m["falar"], m)
        if self.ESPERADO == 440:
            self.assertGreater(m["largura"], 440, f"os outros passos com a largura de sempre ({m})")
        self.js("T.fecharFolha(true)")


class TestFalarNoComputador(_Falar, Tela):
    LARGURA, ALTURA = 1280, 800

    def test_o_f3_abre_e_fecha_a_conversa(self):
        self.abrir(base(bancos=BANCOS))
        self.pg.keyboard.press("F3")
        self.pg.wait_for_function("() => { const T = window.GERENCIA_TESTE; return !!T.FOLHA && T.FOLHA.montar === T.montarChat && !!T.CH; }")
        n = self.js("history.length")
        self.pg.keyboard.press("F3")
        self.pg.wait_for_function("() => !window.GERENCIA_TESTE.FOLHA && !window.GERENCIA_TESTE.CH")
        self.pg.wait_for_selector("#folhas .folha", state="detached")
        self.pg.keyboard.press("F3")
        self.pg.wait_for_function("() => !!window.GERENCIA_TESTE.CH")
        self.assertEqual(self.js("history.length"), n, "abrir de novo usa a mesma entrada do histórico")
        self.pg.keyboard.press("F3")
        self.pg.wait_for_function("() => !window.GERENCIA_TESTE.FOLHA")
        # com outra janela por cima (o Falar), o F3 não fecha nem abre nada
        self.js("(T.S.voz = { pronta: true }, T.render(), T.abrirIA('caixa', 'voz'), true)")
        self.pg.wait_for_selector("#folhas .folha.falar")
        self.pg.keyboard.press("F3")
        self.esperar()
        self.assertEqual(self.js("[!!T.FOLHA && T.FOLHA.montar === T.montarIA, T.CH]"), [True, None])
        self.js("T.fecharFolha(true)")


class TestFalarNoCelular(_Falar, Tela):
    LARGURA, ALTURA = 390, 844
    ESPERADO = 390


if __name__ == "__main__":
    unittest.main()
