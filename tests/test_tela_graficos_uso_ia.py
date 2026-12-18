"""1.185.0 (o dono: "na tela de gráficos do gerencia também ter o uso da IA igual você tá fazendo no inventaria e correria"):
o cartão Uso da IA dos Gráficos, o do CorrerIA. Em cima, o custo do mês (com a previsão), os tokens (com os pedidos ao
CorrerIA) e o de hoje (com os 7 dias); embaixo, o Custo por tipo e o Claude e Gemini meio a meio e o Tokens por tipo sozinho
na largura do cartão (o dono, no CorrerIA: "tokens por tipo deixa sozinho abaixo dos dois para não cortar os nomes"). Na
cor do tema, na Ordem dos cartões, sem pular ao abrir e fechar (o dono: "se eu clico em expandir, o scroll sobe e some o uso
da ia"), e sem custo no mês, sem o cartão. Relógio parado em 02/11/2026; dados inventados (Ana, Beto, Banco Azul)."""
import os
import tempfile
import unittest

from tests.test_tela_ordem import _Ordem
from tests.tela_base import REGUA, VAOS, LARGURA

CARD = "#g-uso_ia"
# o mês: o Ler arquivo com as duas IAs, o Ler lançamentos e o recibo pelo Gemini e a Conversa sem a IA anotada
USO = {"today": {"calls": 9, "custo_usd": 0.36}, "week": {"calls": 12, "custo_usd": 0.5},
       "month": {"calls": 16, "custo_usd": 0.76,
                 "entities": {"correria.claude": 6, "correria.gemini": 3, "Gemini pelo CorrerIA": 5, "ai_task.google_ai_task": 2},
                 "custo_tipos": {"ler": {"usd": 0.45, "tokens": 150000, "chamadas": 6, "ias": {"gemini": {"usd": 0.25, "tokens": 60000, "chamadas": 3},
                                                                                           "claude": {"usd": 0.2, "tokens": 90000, "chamadas": 3}}},
                                 "caixa": {"usd": 0.15, "tokens": 9000, "ias": {"gemini": {"usd": 0.15, "tokens": 9000}}},
                                 "holerite": {"usd": 0.11, "tokens": 30000, "ias": {"gemini": {"usd": 0.11, "tokens": 30000}}},
                                 "chat": {"usd": 0.05, "tokens": 4000}}},
       "days": []}
SEM_CUSTO = {"today": {"calls": 2, "custo_usd": 0}, "week": {"calls": 2, "custo_usd": 0}, "month": {"calls": 2, "custo_usd": 0, "custo_tipos": {}}, "days": []}
# nada cortado nem para fora do cartão
CABE = """(() => { const c = document.querySelector('#g-uso_ia'), rc = c.getBoundingClientRect(), r = [];
  for (const e of c.querySelectorAll('.uk, .v, .s, .iag-b > .lbl, .iag-n, .iag-v, .iag-leg span, .iag-bar, .iag-div')) {
    const b = e.getBoundingClientRect();
    if (e.scrollWidth > e.clientWidth + 1 && getComputedStyle(e).display !== 'inline') r.push('cortado: ' + e.className + ' ' + e.textContent);
    if (b.left < rc.left - 0.5 || b.right > rc.right + 0.5) r.push('fora: ' + e.className + ' ' + e.textContent);
  }
  return r; })()"""

# as barras de uma lista do mesmo tamanho (as linhas nas mesmas colunas)
IGUAIS = """[...document.querySelectorAll('#g-uso_ia ul.iag-barras')].map(u => new Set([...u.querySelectorAll('.iag-bar')].map(b => Math.round(b.getBoundingClientRect().width))).size === 1)"""


def _shot(pg, nome):
    pg.locator(CARD).screenshot(path=os.path.join(os.environ.get("GERENCIA_SHOTS") or tempfile.gettempdir(), nome))


class _Uso(_Ordem):
    def com_uso(self, uso, **ajustes):
        """Os Gráficos com este uso da IA (no lugar do da prévia, que não tem custo)."""
        self.js("(localStorage.removeItem('gerencia.fechadas'), true)")  # o cartão fechado num teste não passa para o próximo
        self.graficos(**ajustes)
        self.pg.wait_for_function("!window.GERENCIA_TESTE.S.usoPedido")
        self.js("(T.S.uso = a, T.S.usoEm = Date.now(), T.render(), true)", uso)
        self.esperar()

    def tiles(self):
        return self.js("[...document.querySelectorAll('#g-uso_ia .uso-tile')].map(t => [...t.children].map(e => e.textContent.replace(/\\s+/g, ' ').trim()))")

    def barras(self, sel):
        return self.js(f"[...document.querySelectorAll('{CARD} {sel} li')].map(l => [l.querySelector('.iag-n').textContent, l.querySelector('.iag-v').textContent.replace(/\\s+/g, ' ')])")


class TestUsoDaIANosGraficos(_Uso):
    def test_os_numeros_do_mes_nos_tres_blocos(self):
        self.com_uso(USO)
        self.assertEqual(self.texto(f"{CARD} .rot .rot-t"), "Uso da IA")
        self.assertEqual(self.conta(f"{CARD} .rot svg"), 1, "o ícone da IA (a seta é a dos outros cartões)")
        self.assertEqual(self.js(f"[document.querySelector('{CARD}').classList.contains('dobra'), getComputedStyle(document.querySelector('{CARD} > .rot'), '::after').content !== 'none']"), [True, True])
        self.assertEqual(self.tiles(), [["Custo do mês", "US$ 0,76", "previsão: US$ 11,40"], ["Tokens do mês", "193 mil", "14 pedidos"],
                                        ["Hoje", "US$ 0,36", "7 dias: US$ 0,50"]],
                         "a previsão pelo dia 2 de 30; os pedidos são só os do CorrerIA (também pelo nome); os tokens, os de todos os tipos")
        self.assertEqual(self.textos(f"{CARD} .iag-b > .lbl"), ["Custo por tipo", "Claude e Gemini", "Tokens por tipo"])
        self.assertEqual(self.barras(".iag-b:nth-child(1)"), [["GerencIA: Ler arquivo com IA", "US$ 0,45"], ["GerencIA: Ler lançamentos", "US$ 0,15"],
                                                               ["GerencIA: Ler recibo de pagamento", "US$ 0,11"], ["GerencIA: Conversa por chat", "US$ 0,05"]],
                         "os nomes do custo do Uso da IA, do maior para o menor")
        self.assertEqual(self.textos(f"{CARD} .iag-leg li span"), ["Gemini pelo CorrerIA · US$ 0,51 (67%)", "Claude pelo CorrerIA · US$ 0,20 (26%)",
                                                                   "IA não anotada · US$ 0,05 (7%)"])
        self.assertEqual(self.js(f"[...document.querySelectorAll('{CARD} .iag-div i')].map(i => i.className)"), ["iag-gem", "iag-c", "iag-o"])
        self.assertEqual(self.barras(".iag-larga"), [["GerencIA: Ler arquivo com IA", "150 mil"], ["GerencIA: Ler recibo de pagamento", "30 mil"],
                                                     ["GerencIA: Ler lançamentos", "9 mil"], ["GerencIA: Conversa por chat", "4 mil"]], "os tokens por tipo")
        self.assertEqual(self.js(f"[...document.querySelectorAll('{CARD} .iag-b:nth-child(1) .iag-bar i')].map(i => i.style.width)"), ["100%", "33%", "24%", "11%"])
        self.assertEqual(self.ids()[-1], "uso_ia", "no fim da aba, na ordem de sempre")
        # a régua da skill padroes-tela: o nome de cada bloco é o título de um grupo dentro do cartão, igual ao do Filtros
        self.assertEqual(self.js(REGUA % ("#g-uso_ia .iag-b > .lbl", "#app .g-fil-g > .lbl")), [])
        self.assertEqual(self.js(VAOS % ("#g-uso_ia", ".iag-b > .lbl", ".iag-b > ul"))["titulo"], 8, "8 px do nome à lista")
        self.assertEqual(self.js("(s => [s.textTransform, s.letterSpacing, s.fontSize])(getComputedStyle(document.querySelector('#g-uso_ia .uso-tile .uk')))"), ["none", "normal", "13px"],
                         "o nome do quadro como se escreve, sem as maiúsculas espaçadas")

    def test_na_cor_do_tema(self):
        self.com_uso(USO)
        cores = self.js("""(() => { const q = s => getComputedStyle(document.querySelector(s)).backgroundColor, p = document.createElement('i');
          document.body.append(p); const cor = v => { p.style.background = v; return getComputedStyle(p).backgroundColor; };
          const r = [q('#g-uso_ia .iag-bar i') === cor('var(--accent)'), q('#g-uso_ia .iag-div .iag-c') === cor('var(--accent)'),
            q('#g-uso_ia .iag-div .iag-gem') === cor('color-mix(in srgb, var(--accent) 40%, var(--card))'), q('#g-uso_ia .iag-div .iag-o') === cor('var(--line-2)'),
            q('#g-uso_ia .iag-leg .iag-gem') === q('#g-uso_ia .iag-div .iag-gem'), q('#g-uso_ia .iag-div .iag-gem') !== q('#g-uso_ia .iag-div .iag-c')];
          p.remove(); return r; })()""")
        self.assertEqual(cores, [True] * 6, "as barras e o Claude na cor do app, o Gemini mais claro, a IA não anotada na cor das linhas")

    def test_sem_custo_no_mes_sem_o_cartao(self):
        self.com_uso(SEM_CUSTO)
        self.assertEqual(self.conta(CARD), 0)
        self.ordem()
        self.assertNotIn("uso_ia", self.linhas(), "nem na Ordem dos cartões")
        self.js("(T.fecharFolha(true), true)")
        self.com_uso(USO, ia=False)
        self.assertEqual(self.conta(CARD), 0, "com a IA desligada também não")

    def test_na_ordem_dos_cartoes_esconde_e_muda_de_lugar(self):
        self.com_uso(USO)
        self.ordem()
        self.assertEqual(self.linhas()[-1], "uso_ia")
        self.assertEqual(self.js("(l => [l.querySelector('.ord-nome').textContent, l.querySelector('.sw').getAttribute('aria-label'), !!l.querySelector('.mais-ic svg')])"
                                 "(document.querySelector('#folhas .ord-linha[data-cartao=\"uso_ia\"]'))"), ["Uso da IA", "Mostrar Uso da IA", True])
        self.clicar('#folhas [data-a="graf-mostrar"][data-v="uso_ia"]')
        self.assertEqual(self.conta(CARD), 0, "escondido, sai da aba")
        self.assertEqual(self.dados()["ajustes"]["graficos_ocultos"], ["uso_ia"], "para todos da casa")
        self.clicar('#folhas [data-a="graf-mostrar"][data-v="uso_ia"]')
        self.assertEqual(self.conta(CARD), 1)
        self.arrastar("uso_ia", "resumo")
        self.assertEqual(self.ids()[0], "uso_ia", "o primeiro da aba")
        self.assertEqual(self.dados()["ajustes"]["graficos_ordem"][0], "uso_ia")

    def test_no_celular_nada_cortado_nem_para_fora(self):
        self.com_uso(USO)
        self.assertFalse(self.js("document.documentElement.scrollWidth > innerWidth"), "nada sai da tela")
        self.assertEqual(self.js(CABE), [])
        self.assertEqual(self.js(IGUAIS), [True, True], "as barras de uma lista do mesmo tamanho")
        self.assertEqual(self.js(f"[...document.querySelectorAll('{CARD} .uso-tile .s')].map(s => s.innerHTML.includes('US$&nbsp;'))"), [True, False, True],
                         "embaixo dos quadros, o US$ junto do número também")
        blocos = self.js(f"[...document.querySelectorAll('{CARD} .iag-b')].map(b => (r => [Math.round(r.left), Math.round(r.width)])(b.getBoundingClientRect()))")
        self.assertEqual(len({x for x, _ in blocos}), 1, f"um embaixo do outro: {blocos}")
        self.assertTrue(all(w >= 40 for w in self.js(f"[...document.querySelectorAll('{CARD} .iag-bar')].map(b => b.getBoundingClientRect().width)")), "as barras à vista")
        self.assertEqual(self.js(f"[...document.querySelectorAll('{CARD} .uso-tile .v')].map(v => v.scrollWidth <= v.clientWidth + 1)"), [True] * 3, "o número inteiro, nunca cortado")
        self.assertEqual(self.js(f"[...document.querySelectorAll('{CARD} .uso-tile .v')].map(v => v.innerHTML.includes('US$&nbsp;') || !v.textContent.includes('US$'))"), [True] * 3,
                         "o US$ junto do número")
        _shot(self.pg, "gerencia-graficos-uso-ia-390.png")
        self.pg.set_viewport_size({"width": 320, "height": 844})
        self.addCleanup(lambda: self.pg.set_viewport_size({"width": self.LARGURA, "height": self.ALTURA}))
        self.pg.wait_for_timeout(300)  # os gráficos se redesenham 150 ms depois de a janela mudar
        self.esperar()
        self.assertEqual(self.js(LARGURA), {"passa": False, "fora": [], "cortados": []}, "320 px")
        self.assertEqual(self.js(CABE), [], "320 px: nada cortado nem para fora do cartão")
        self.assertEqual(self.js(f"new Set([...document.querySelectorAll('{CARD} .uso-tile')].map(t => Math.round(t.getBoundingClientRect().left))).size"), 1,
                         "320 px: os três quadros um embaixo do outro")
        _shot(self.pg, "gerencia-graficos-uso-ia-320.png")


class TestUsoDaIANosGraficosComputador(_Uso):
    LARGURA, ALTURA = 1280, 900

    def test_meio_a_meio_e_o_tokens_por_tipo_na_largura_toda(self):
        self.com_uso(USO)
        c = self.js(f"(r => [r.left, r.width])(document.querySelector('{CARD}').getBoundingClientRect())")
        resumo = self.js("(r => [r.left, r.width])(document.querySelector('#g-resumo').getBoundingClientRect())")
        self.assertEqual([round(x) for x in c], [round(x) for x in resumo], "na largura toda, como o Resumo")
        b = self.js(f"[...document.querySelectorAll('{CARD} .iag-b')].map(e => (r => [Math.round(r.left), Math.round(r.top), Math.round(r.width)])(e.getBoundingClientRect()))")
        self.assertEqual(b[0][1], b[1][1], f"os dois de cima na mesma linha: {b}")
        self.assertLess(b[0][0], b[1][0])
        self.assertLessEqual(abs(b[0][2] - b[1][2]), 1, "meio a meio")
        self.assertGreater(b[2][1], b[0][1], "o Tokens por tipo embaixo dos dois")
        self.assertEqual(b[2][0], b[0][0])
        self.assertGreaterEqual(b[2][2], b[0][2] + b[1][2], "sozinho, na largura do cartão")
        self.assertEqual(self.js(CABE), [])
        self.assertEqual(self.js(IGUAIS), [True, True], "as barras de uma lista do mesmo tamanho")
        self.assertFalse(self.js("document.documentElement.scrollWidth > innerWidth"))
        _shot(self.pg, "gerencia-graficos-uso-ia-1280.png")

    def test_abrir_e_fechar_nao_pula(self):
        self.com_uso(USO)
        cab = f"{CARD} > .rot"
        topo = lambda: self.js(f"document.querySelector('{cab}').getBoundingClientRect().top")
        for passo, fechado in (("fechar", True), ("abrir", False), ("fechar de novo", True)):
            self.js(f"(document.querySelector('{cab}').scrollIntoView({{ block: 'end' }}), true)")  # o título lá embaixo da tela, como quem rolou até ele
            self.esperar()
            y0 = topo()
            self.clicar(cab)
            self.assertEqual(self.js(f"[document.querySelector('{CARD}').classList.contains('fechada'), document.querySelector('{cab}').getAttribute('aria-expanded')]"),
                             [fechado, "false" if fechado else "true"], passo)
            self.assertLessEqual(abs(topo() - y0), 2, f"{passo}: o título no mesmo lugar")
        self.js("(T.render(), true)")
        self.esperar()
        self.assertTrue(self.js(f"document.querySelector('{CARD}').classList.contains('fechada')"), "o aparelho lembra fechado")
        self.clicar(cab)


if __name__ == "__main__":
    unittest.main()
