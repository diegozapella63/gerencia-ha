"""1.172.0: Gráficos › Ordem dos cartões, a do ResolvIA 2.165.3 (o dono: «falei para você fazer a ordem dos cards igual do
resolvia que fica direto na aba lá embaixo num botão ordem dos cards»; «Tem que ficar na aba no botão lá debaixo»; «No
resolvia também opção de inativar um card»; «E em todos os apps onde fizemos a ordem dos cards também deve ter o botão voltar
ao original, o mesmo do resolvia»): o botão no fim da aba (nada em Configurações), a janela com a alça e a chave Mostrar de
cada cartão, o Voltar à ordem de sempre e a ordem guardada nos ajustes. Dados inventados (Ana, Beto, Banco Azul)."""
import unittest

from tests import base as _base  # noqa: F401 (põe a pasta do app no caminho, para o calc)
from tests.tela_base import Tela, base, BANCOS
from tests.test_tela_graficos import IDS, LANCS
from tests.test_tela_invest import INVS
import calc  # noqa: E402

NOMES = {"resumo": "Resumo", "renda": "Renda comprometida", "subiu": "O que mais subiu no mês", "subiu3": "O que mais subiu em 3 meses", "sobra": "Quanto sobrou",
         "fluxo": "Fluxo de caixa mensal", "saldo": "Saldo em caixa", "evolucao": "Evolução do patrimônio"}
CARTOES = [i[2:] for i in IDS]  # os desta casa, na ordem de sempre (sem as Horas e os Cartões, que ela não tem)


class _Ordem(Tela):
    def graficos(self, d=None, **ajustes):
        d = d or base(bancos=BANCOS, investimentos=INVS, lancamentos=LANCS)
        d["ajustes"].update(ajustes)
        self.abrir(d)
        if self.LARGURA >= 1000:
            self.clicar('#lado .side-link[data-v="graficos"]')  # no computador, pela barra lateral
        else:
            self.ir_mais("graficos")

    def ids(self):
        return [i[2:] for i in self.js("[...document.querySelectorAll('#app section.card.g-sec')].map(c => c.id)")]

    def linhas(self):
        return self.js("[...document.querySelectorAll('#folhas .ord-linha')].map(l => l.dataset.cartao)")

    def ordem(self):
        self.clicar("#app .ordem-fim")
        self.assertEqual(self.folha(), "Ordem dos cartões")
        self.pg.wait_for_function("document.querySelector('#folhas .folha').getAnimations().length === 0")  # a janela já no lugar

    def arrastar(self, de, para):
        """Segura a alça de um cartão e solta em cima de outro (pelo ponteiro: o mouse, como o dedo)."""
        g = self.pg.locator(f'#folhas .ord-linha[data-cartao="{de}"] .grip').bounding_box()
        a = self.pg.locator(f'#folhas .ord-linha[data-cartao="{para}"]').bounding_box()
        x, y = g["x"] + g["width"] / 2, g["y"] + g["height"] / 2
        self.pg.mouse.move(x, y)
        self.pg.mouse.down()
        self.pg.mouse.move(x, a["y"] + a["height"] / 2 + (8 if a["y"] > g["y"] else -8), steps=8)
        self.pg.mouse.up()
        self.esperar()

    def quadros(self, n):
        """Espera n quadros da tela: o arrastar rola um pouco em cada um."""
        self.js("(async n => { for (let i = 0; i < n; i++) await new Promise(r => requestAnimationFrame(r)); return true; })(a)", n)

    def voltar_ordem(self):
        return self.js("(b => [b.disabled, b.textContent.trim(), !!b.querySelector('svg'), getComputedStyle(b).opacity])(document.querySelector('#folhas .ord-voltar'))")

    def reabrir(self):
        """Como abrir o app de novo: os dados vêm outra vez do servidor (aqui, o da prévia)."""
        self.js("T.api.state().then(d => { T.fecharFolha(true); T.S.d = T.normalizar(d); T.render(); return true; })")
        self.esperar()


class TestOrdemDosCartoes(_Ordem):
    def test_o_botao_no_fim_da_aba_e_nada_em_configuracoes(self):
        self.graficos()
        self.assertEqual(self.ids(), CARTOES)
        self.assertEqual(self.texto("#app .ordem-fim"), "Ordem dos cartões")
        self.assertEqual(self.conta("#app .ordem-fim svg"), 1, "o ícone sliders-horizontal")
        self.assertTrue(self.js("document.querySelector('#app').lastElementChild.matches('button.ordem-fim')"), "o último da aba")
        for aba in ("integracoes", "dados", "aparencia", "opcoes"):
            self.ir_mais("config", aba)
            self.assertNotIn("Ordem dos cartões", self.tela(), aba)
        self.ir("inicio")
        self.assertEqual(self.conta('#app .ordem-fim[data-a="graf-ordem"]'), 0, "só nos Gráficos")
        self.assertEqual(self.conta('#app .ordem-fim[data-a="agora-ordem"]'), 1, "1.177.0: o Agora tem a dele")

    def test_a_janela(self):
        self.graficos()
        self.ordem()
        self.assertEqual(self.conta("#folhas .folha-cab .folha-ic svg"), 1)
        self.assertIn("<circle", self.js("document.querySelector('#folhas .folha-cab .folha-ic svg').innerHTML"), "o grip-vertical")
        self.assertEqual(self.texto("#folhas .ord-nota"), "A ordem dos Gráficos e quais cartões aparecem, para todos da casa.")
        self.assertEqual(self.linhas(), CARTOES)
        linhas = self.js("""[...document.querySelectorAll('#folhas .ord-linha')].map(l => {
          const g = l.querySelector('.grip'), s = l.querySelector('.sw');
          return [l.querySelector('.ord-nome').textContent, !!l.querySelector('.mais-ic svg'), g.getAttribute('tabindex'), g.getAttribute('aria-label'),
            g.title, s.getAttribute('role'), s.getAttribute('aria-label'), s.getAttribute('aria-checked'), l.classList.contains('off')];
        })""")
        for c, l in zip(CARTOES, linhas):
            n = NOMES[c]
            self.assertEqual(l, [n, True, "-1", f"Arrastar {n}", "Arrastar para mudar a ordem", "switch", f"Mostrar {n}", "true", False])
        # o Voltar à ordem de sempre: no pé da janela (1.199.0), de contorno e na largura toda; na ordem de sempre, desativado e apagado
        self.assertEqual(self.voltar_ordem(), [True, "Voltar à ordem de sempre", True, "0.45"])
        self.assertEqual(self.js("[...document.querySelectorAll('#folhas .folha-pe > *')].map(e => e.matches('.btn.out.ord-voltar'))"), [True])
        self.assertLess(self.js("Math.abs(document.querySelector('#folhas .ord-voltar').offsetWidth - document.querySelector('#folhas .ord-lista').offsetWidth)"), 1, "na largura toda")
        self.assertFalse(self.js("document.documentElement.scrollWidth > innerWidth"), "nada sai da tela")

    def test_arrastar_um_cartao_e_a_ordem_continua_ao_abrir_de_novo(self):
        self.graficos()
        self.ordem()
        self.arrastar("evolucao", "renda")  # para cima
        ordem = ["resumo", "evolucao", "renda", "subiu", "subiu3", "sobra", "fluxo", "saldo"]
        self.assertEqual(self.linhas(), ordem)
        self.assertEqual(self.ids(), ordem, "a aba já na ordem nova")
        self.assertEqual(self.dados()["ajustes"]["graficos_ordem"], ["resumo", "evolucao", "renda", "subiu", "subiu3", "sobra", "horas", "cartoes", "fluxo", "saldo", "cotas", "uso_ia"],
                         "a ordem inteira nos ajustes; as Horas, os Cartões, as Cotas e o Uso da IA, que a casa não tem, ficam no lugar deles")
        self.assertFalse(self.voltar_ordem()[0], "fora da ordem de sempre, o Voltar à ordem de sempre vale")
        self.arrastar("resumo", "subiu")  # para baixo
        ordem = ["evolucao", "renda", "subiu", "resumo", "subiu3", "sobra", "fluxo", "saldo"]
        self.assertEqual(self.linhas(), ordem)
        self.reabrir()
        self.assertEqual(self.ids(), ordem, "de novo do servidor, a mesma ordem")
        # o Resumo fora do alto: na largura toda, entre um grupo de cartões e outro
        self.assertEqual(self.js("[...document.querySelectorAll('#app .g-pares.g-cartoes')].map(m => [...m.children].map(c => c.id.slice(2)))"),
                         [["evolucao", "renda", "subiu"], ["subiu3", "sobra", "fluxo", "saldo"]])
        self.assertEqual(self.js("document.querySelector('#g-resumo').parentElement.id"), "app")

    def test_a_janela_rola_ao_arrastar_ate_a_borda(self):
        """1.201.0 (o PADROES.md, «Mudar a ordem é arrastar e soltar»): com a lista maior que a janela, a última linha vai ao alto num
        gesto só. Pegar a que já está na borda não rola nada, e a linha levada não faz a janela crescer."""
        self.pg.set_viewport_size({"width": 390, "height": 560})
        try:
            self.graficos()
            self.ordem()
            corpo = "document.querySelector('#folhas .folha-corpo')"
            alto, maximo = self.js(f"(c => [c.getBoundingClientRect().top, c.scrollHeight - c.clientHeight])({corpo})")
            self.assertGreater(maximo, 60, "a lista é maior que a janela")
            self.js(f"({corpo}.scrollTop = 9999, true)")
            g = self.pg.locator('#folhas .ord-linha[data-cartao="evolucao"] .grip').bounding_box()
            x, y = g["x"] + g["width"] / 2, g["y"] + g["height"] / 2
            self.pg.mouse.move(x, y)
            self.pg.mouse.down()
            self.pg.mouse.move(x, y + 3)
            self.pg.mouse.move(x, y - 2)
            self.quadros(6)
            self.assertEqual(self.js(f"{corpo}.scrollTop"), maximo, "na borda, parada")
            self.pg.mouse.move(x, y + 60)
            self.quadros(6)
            self.assertEqual(self.js(f"{corpo}.scrollTop"), maximo, "para baixo não há mais nada")
            self.pg.mouse.move(x, alto + 4, steps=6)
            self.pg.wait_for_function(f"{corpo}.scrollTop === 0")
            self.assertEqual(self.js("document.querySelector('#folhas .ord-linha.arrastando').dataset.cartao"), "evolucao", "sem soltar")
            self.pg.mouse.up()
            self.esperar()
            self.assertEqual(self.linhas(), ["evolucao"] + [c for c in CARTOES if c != "evolucao"])
            # e a primeira, ao fim, num gesto só
            g = self.pg.locator('#folhas .ord-linha[data-cartao="evolucao"] .grip').bounding_box()
            fim = self.js(f"{corpo}.getBoundingClientRect().bottom")
            self.pg.mouse.move(x, g["y"] + 20)
            self.pg.mouse.down()
            self.pg.mouse.move(x, fim - 4, steps=6)
            self.pg.wait_for_function(f"{corpo}.scrollTop >= {maximo} - 1")
            self.pg.mouse.up()
            self.esperar()
            self.assertEqual(self.linhas(), CARTOES)
        finally:
            self.pg.set_viewport_size({"width": 390, "height": 844})

    def test_os_vizinhos_abrem_a_altura_da_linha_levada(self):
        """1.201.0: um nome de duas linhas não encosta no de baixo."""
        self.graficos()
        self.ordem()
        self.js("(document.querySelector('#folhas .ord-linha[data-cartao=\"sobra\"] .ord-nome').innerHTML = 'Um nome de<br>duas linhas<br>ou três', true)")
        altura = self.js("document.querySelector('#folhas .ord-linha[data-cartao=\"sobra\"]').getBoundingClientRect().height")
        g = self.pg.locator('#folhas .ord-linha[data-cartao="sobra"] .grip').bounding_box()
        a = self.pg.locator('#folhas .ord-linha[data-cartao="subiu3"]').bounding_box()
        x = g["x"] + g["width"] / 2
        self.assertGreater(altura, a["height"] + 10)
        self.pg.mouse.move(x, g["y"] + g["height"] / 2)
        self.pg.mouse.down()
        self.pg.mouse.move(x, a["y"] + 4, steps=6)
        abriu = self.js("new DOMMatrix(document.querySelector('#folhas .ord-linha[data-cartao=\"subiu3\"]').style.transform).m42")
        self.pg.mouse.up()
        self.assertAlmostEqual(abriu, altura, delta=1)

    def test_desligar_um_cartao(self):
        self.graficos()
        self.ordem()
        self.clicar('#folhas .ord-linha[data-cartao="subiu"] .sw')
        self.assertEqual(self.conta("#g-subiu"), 0, "saiu dos Gráficos")
        self.assertEqual(self.ids(), [c for c in CARTOES if c != "subiu"])
        self.assertEqual(self.linhas(), CARTOES, "e continua na janela")
        sub = '#folhas .ord-linha[data-cartao="subiu"]'
        self.assertEqual(self.js(f"document.querySelector('{sub} .sw').getAttribute('aria-checked')"), "false")
        self.assertTrue(self.js(f"document.querySelector('{sub}').classList.contains('off')"))
        cor = "(s => getComputedStyle(document.querySelector(s)).color)"
        apagado = self.js("""(() => { const e = document.createElement('b'); e.style.color = 'var(--muted)'; document.querySelector('#folhas .folha').append(e);
          const c = getComputedStyle(e).color; e.remove(); return c; })()""")
        self.assertEqual(self.js(f"{cor}('{sub} .ord-nome')"), apagado, "o nome apagado")
        self.assertNotEqual(self.js(f"{cor}('{sub} .ord-nome')"), self.js(f"{cor}('#folhas .ord-linha[data-cartao=\"renda\"] .ord-nome')"))
        self.assertEqual(self.dados()["ajustes"]["graficos_ocultos"], ["subiu"])
        self.assertTrue(self.voltar_ordem()[0], "esconder não muda a ordem")
        self.clicar(f"{sub} .sw")
        self.assertEqual(self.ids(), CARTOES, "ligado de novo, no lugar dele")
        self.assertEqual(self.dados()["ajustes"]["graficos_ocultos"], [])

    def test_voltar_a_ordem_de_sempre_volta_so_a_ordem(self):
        self.graficos()
        self.ordem()
        self.clicar('#folhas .ord-linha[data-cartao="sobra"] .sw')
        self.arrastar("saldo", "resumo")
        self.assertEqual(self.ids(), ["saldo", "resumo", "renda", "subiu", "subiu3", "fluxo", "evolucao"])
        self.assertFalse(self.voltar_ordem()[0])
        self.clicar("#folhas .ord-voltar")
        self.assertEqual(self.linhas(), CARTOES)
        self.assertEqual(self.ids(), [c for c in CARTOES if c != "sobra"], "a ordem de sempre, e o escondido continua escondido")
        aj = self.dados()["ajustes"]
        self.assertEqual((aj["graficos_ordem"], aj["graficos_ocultos"]), ([], ["sobra"]))
        self.assertEqual(self.voltar_ordem()[0], True, "de novo desativado")
        self.assertEqual(self.folha(), "Ordem dos cartões", "a janela continua aberta")

    def test_todos_escondidos_e_so_os_que_a_casa_tem(self):
        self.graficos(graficos_ocultos=CARTOES)
        self.assertEqual(self.ids(), [])
        self.assertEqual(self.texto("#app .vazio"), "Todos os cartões estão escondidos. Mostre algum em Ordem dos cartões.")
        self.assertEqual(self.conta("#app .ordem-fim"), 1)
        # só os investimentos: a janela tem só os cartões que a aba tem
        self.graficos(base(bancos=BANCOS, investimentos=INVS))
        self.ordem()
        self.assertEqual(self.linhas(), ["resumo", "evolucao"])
        # sem nada para mostrar, sem o botão
        self.graficos(base())
        self.assertEqual(self.conta("#app .ordem-fim"), 0)

    def test_o_escondido_tambem_muda_de_lugar(self):
        self.graficos(base(bancos=BANCOS, investimentos=INVS), graficos_ocultos=["evolucao"])
        self.ordem()
        self.arrastar("evolucao", "resumo")
        self.assertEqual(self.linhas(), ["evolucao", "resumo"], "o escondido também muda de lugar")
        self.assertEqual(self.ids(), ["resumo"])

    def test_o_espelho_do_calc_py(self):
        casos = [{}, {"graficos_ordem": ["saldo", "x", "saldo", "resumo"], "graficos_ocultos": ["renda", "y"]},
                 {"graficos_ordem": "fluxo", "graficos_ocultos": None}, {"graficos_ordem": list(calc.GRAF_CARTOES)[::-1]}]
        self.abrir()
        self.assertEqual(self.js("Object.fromEntries(Object.entries(T.REL_CARTOES).map(([k, v]) => [k, v.map(c => c[0])]))"), {k: list(v) for k, v in calc.REL_CARTOES.items()}, "1.199.0: os do Relatório")
        self.assertEqual(self.js("T.REL_IDS"), list(calc.REL_TODOS))
        self.assertEqual(self.js("T.GRAF_IDS"), list(calc.GRAF_CARTOES))
        for aj in casos:
            self.assertEqual(self.js("T.graficosAMostrar(a)", aj), calc.graficos_a_mostrar(aj), aj)
            self.assertEqual(self.js("T.ordemGraficos(a.graficos_ordem)", aj), calc.ordem_graficos(aj.get("graficos_ordem")), aj)
        todos = list(calc.GRAF_CARTOES) + ["novo"]
        self.assertEqual(self.js("T.graficosAMostrar(a[0], a[1])", [casos[1], todos]), calc.graficos_a_mostrar(casos[1], todos))
        self.assertEqual(self.js("T.moverGrafico(['a', 'b', 'c'], 'a', 'x')"), ["a", "b", "c"], "um que não está, nada muda")


class TestOrdemNoComputador(_Ordem):
    LARGURA, ALTURA = 1280, 900

    def test_no_fim_da_aba_e_a_janela_no_meio(self):
        self.graficos()
        self.assertTrue(self.js("document.querySelector('#app').lastElementChild.matches('button.ordem-fim')"))
        self.ordem()
        self.arrastar("saldo", "renda")
        self.assertEqual(self.ids(), ["resumo", "saldo", "renda", "subiu", "subiu3", "sobra", "fluxo", "evolucao"])
        self.assertEqual(self.js("getComputedStyle(document.querySelector('#app .g-pares.g-cartoes')).gridTemplateColumns.split(' ').length"), 2, "em linhas de dois")
        self.assertFalse(self.js("document.documentElement.scrollWidth > innerWidth"))


if __name__ == "__main__":
    unittest.main()
