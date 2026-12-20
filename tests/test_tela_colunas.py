"""1.165.1 (o dono, com os prints do computador: Mais › Bancos «em telas grandes deixar em duas colunas»; os Fixos «mesma
coisa aqui»; «a aba de beneficios também»): com 1000 px ou mais, os cartões do Bancos, dos Fixos e dos Benefícios em linhas
de dois (os dois de uma linha com a altura do maior, um fechado só com o título, o sozinho na largura toda); no sozinho, as
linhas e os grupos em duas colunas, com a linha fina em pé entre elas. No celular, nada muda. Dados inventados (Ana, Beto,
Banco Azul, Banco Coral, Plano Sol)."""
import unittest

from tests.tela_base import base, BANCOS, sync_playwright
from tests.test_tela_mais import TelaMais

MAIS = lambda tela: {"tab": "mais", "maisTela": tela}  # noqa: E731
BANCOS5 = BANCOS + [{"id": "b-sol", "nome": "Banco Sol", "cor": "#F5B041", "contas": []},
                    {"id": "b-coral", "nome": "Banco Coral", "cor": "#FF7F6E", "contas": []},
                    {"id": "b-lua", "nome": "Banco Lua", "cor": "#B39DDB", "contas": []}]


def fixo(i, tipo, nome, valor, dia, **mais):
    return dict({"id": i, "tipo": tipo, "descricao": nome, "valor": valor, "dia": dia, "inicio": "2026-01"}, **mais)


RECEBIMENTOS = [fixo("r-sal", "receita", "Salário da Ana", 5000, 5), fixo("r-sala", "receita", "Aluguel da sala", 800, 10)]
GASTOS = [fixo("r-luz", "despesa", "Luz", 200, 3), fixo("r-net", "despesa", "Internet Lua", 120, 15), fixo("r-sol", "despesa", "Plano Sol", 90, 20)]
ANUAIS = [fixo("r-ipva", "despesa", "Imposto do carro azul", 1200, 10, freq="anual", inicio="2026-03"),
          fixo("r-seg", "despesa", "Seguro da casa", 600, 12, freq="anual", inicio="2026-06")]


def ben(i, nome, origem):
    return {"id": i, "nome": nome, "origem": origem, "tipo": "vantagem", "renova": "nunca", "desde": "2026-01-01"}


BENEFICIOS = [ben("bn-vip", "Sala VIP", "conta:k-ana"), ben("bn-cred", "Créditos de uso", "fixo:r-sol"),
              ben("bn-cash", "Cashback Sol", "fixo:r-sol"), ben("bn-verde", "Cashback Verde", "conta:k-verde")]

CAIXAS = """(sel) => [...document.querySelectorAll(sel)].filter(e => e.getClientRects().length).map(e => {
  const r = e.getBoundingClientRect();
  return { id: e.id, x: Math.round(r.left), y: Math.round(r.top), w: Math.round(r.width), h: Math.round(r.height),
           linha: getComputedStyle(e).boxShadow !== 'none' };
})"""
# 1.167.1: os dois cartões medidos de uma vez, depois de a linha parar de crescer (o que chega depois aumenta a linha; medidos
# um de cada vez, saía 697 num e 709 no outro)
DOIS = """([a, b]) => [a, b].map(s => { const r = document.querySelector(s).getBoundingClientRect();
  return { x: Math.round(r.left), y: Math.round(r.top), w: Math.round(r.width), h: Math.round(r.height) }; })"""
JUNTOS = f"(par) => {{ const [a, b] = ({DOIS})(par); return a.y === b.y && a.h === b.h; }}"


@unittest.skipUnless(sync_playwright, "precisa do playwright")
class TestDuasColunas(TelaMais):
    LARGURA, ALTURA = 1200, 900

    def caixas(self, sel):
        return self.pg.evaluate(CAIXAS, sel)

    def painel(self):
        return self.caixas("#app .mais-painel")[0]

    def no_celular(self):
        self.pg.set_viewport_size({"width": 390, "height": 844})
        self.addCleanup(lambda: self.pg.set_viewport_size({"width": self.LARGURA, "height": self.ALTURA}))
        self.esperar()

    def lado_a_lado(self, a, b):
        """Os dois cartões numa linha: começam e terminam juntos, cada um com metade da largura."""
        try:
            self.pg.wait_for_function(JUNTOS, arg=[a, b], timeout=3000)
        except Exception:  # noqa: BLE001 - não ficaram juntos: o assert de baixo mostra a diferença
            pass
        ca, cb = self.pg.evaluate(DOIS, [a, b])
        p = self.painel()
        self.assertEqual((ca["y"], ca["h"]), (cb["y"], cb["h"]), f"{a} e {b} começam e terminam juntos")
        self.assertLess(ca["x"] + ca["w"], cb["x"] + 1, f"{a} à esquerda de {b}")
        self.assertLess(ca["w"], p["w"] / 2 + 1)
        return ca, cb

    def largura_toda(self, sel):
        c, p = self.caixas(sel)[0], self.painel()
        self.assertEqual((c["x"], c["w"]), (p["x"], p["w"]), f"{sel} sozinho, na largura toda")
        return c

    def colunas(self, sel):
        """As posições (x) de cada linha, na ordem."""
        return [c["x"] for c in self.caixas(sel)]

    def test_bancos_em_duas_colunas(self):
        self.abrir(base(bancos=BANCOS5), ui=MAIS("bancos"))
        self.largura_toda("#bancos")
        xs = self.colunas("#bancos > .banco-row")
        e, d = min(xs), max(xs)
        self.assertGreater(d, e)
        self.assertEqual(xs, [e, d, e, d, e], "um ao lado do outro, na ordem de sempre")
        self.assertEqual([c["linha"] for c in self.caixas("#bancos > .banco-row")], [True, False, True, False, False],
                         "a linha fina em pé à direita da coluna da esquerda; o último, sozinho na linha, sem ela")
        # a busca que deixa um só: uma coluna, sem a linha em pé
        self.preencher('#app input[data-busca="mais-bancos"]', "coral")
        self.assertEqual([(c["x"], c["linha"]) for c in self.caixas("#bancos > .banco-row")], [(e, False)])
        self.preencher('#app input[data-busca="mais-bancos"]', "banco")
        self.assertEqual(self.colunas("#bancos > .banco-row"), [e, d, e, d, e])
        self.preencher('#app input[data-busca="mais-bancos"]', "")
        self.no_celular()
        self.assertEqual(len(set(self.colunas("#bancos > .banco-row"))), 1, "no celular, uma coluna")
        self.assertFalse(any(c["linha"] for c in self.caixas("#bancos > .banco-row")))

    def test_fixos_cada_cartao_na_sua_linha(self):
        """1.174.0 (o dono, com o print dos Fixos: "recebimentos e fixos devem ficar em cada linha, o que tem dentro que deve
        ficar em 2 colunas"): os Recebimentos, os Gastos e o Uma vez por ano, um embaixo do outro na largura toda, cada um com
        as linhas em duas colunas."""
        self.abrir(base(bancos=BANCOS, recorrencias=RECEBIMENTOS + GASTOS + ANUAIS), ui=MAIS("caixa"))
        cs = [self.largura_toda(s) for s in ("#fixos-rec", "#fixos", "#fixos-ano")]
        self.assertTrue(cs[0]["y"] < cs[1]["y"] < cs[2]["y"], "um embaixo do outro")
        for s in ("#fixos-rec", "#fixos", "#fixos-ano"):
            self.assertEqual(len(set(self.colunas(f"{s} > .banco-row"))), 2, f"{s}: as linhas em duas colunas")
        xs = self.colunas("#fixos > .banco-row")
        self.assertEqual(xs, [min(xs), max(xs), min(xs)], "da esquerda para a direita, linha a linha")
        # fechado: só o título
        alto = self.caixas("#fixos")[0]["h"]
        self.clicar("#fixos-rec > .mais-head")
        self.assertTrue(self.js("document.getElementById('fixos-rec').classList.contains('fechada')"))
        self.assertLess(self.caixas("#fixos-rec")[0]["h"], alto / 2)
        self.assertEqual(self.caixas("#fixos")[0]["h"], alto)
        self.clicar("#fixos-rec > .mais-head")
        self.no_celular()
        cs = [self.caixas(s)[0] for s in ("#fixos-rec", "#fixos", "#fixos-ano")]
        self.assertEqual(len({(c["x"], c["w"]) for c in cs}), 1, "no celular, um embaixo do outro")
        self.assertEqual(len(set(self.colunas("#fixos-ano > .banco-row"))), 1)

    def test_fixos_so_gastos(self):
        self.abrir(base(bancos=BANCOS, recorrencias=GASTOS), ui=MAIS("caixa"))
        self.largura_toda("#fixos")
        xs = self.colunas("#fixos > .banco-row")
        self.assertEqual(xs, [min(xs), max(xs), min(xs)], "sozinho: as linhas em duas colunas")

    def test_beneficios_cada_um_numa_linha(self):
        """1.188.0 (o dono, com o print do computador: "deixe cada um em uma linha e os beneficios deixa em 2 colunas para
        melhor aproveitamento"): os Benefícios Gerais e os de Cartões cada um na largura toda, os grupos em duas colunas."""
        self.abrir(base(bancos=BANCOS, recorrencias=[GASTOS[2]], beneficios=BENEFICIOS), ui=MAIS("beneficios"))
        ids = [c["id"] for c in self.caixas("#app .mais-painel > section.card")]
        self.assertEqual(ids[:2], ["beneficios", "ben-cartoes"])
        self.largura_toda("#beneficios")
        self.largura_toda("#ben-cartoes")
        xs = self.colunas("#beneficios > .ben-grupo")
        self.assertEqual(len(set(xs)), 2, "na largura toda, os grupos em duas colunas")
        fora = self.js("""[...document.querySelectorAll('#app .mais-painel .btn')].filter(e => e.getClientRects().length).filter(e => {
            const r = e.getBoundingClientRect(), c = e.closest('.card').getBoundingClientRect(); return r.left < c.left || r.right > c.right; })
            .map(e => e.textContent.trim())""")
        self.assertEqual(fora, [], "os botões (o Todos e o Os que faltam) cabem no cartão")
        # a busca que deixa só os Benefícios Gerais: na largura toda, os grupos em duas colunas com a linha fina entre elas
        self.preencher('#app input[data-busca="mais-beneficios"]', "cashback")
        self.assertEqual([c["id"] for c in self.caixas("#app .mais-painel > section.card")], ["beneficios"])
        self.largura_toda("#beneficios")
        gs = self.caixas("#beneficios > .ben-grupo")
        self.assertEqual(len(gs), 2)
        self.assertLess(gs[0]["x"], gs[1]["x"])
        self.assertEqual(gs[0]["y"], gs[1]["y"])
        self.assertEqual([g["linha"] for g in gs], [True, False])
        self.preencher('#app input[data-busca="mais-beneficios"]', "")
        self.no_celular()
        cs = [self.caixas("#" + i)[0] for i in ids]
        self.assertEqual(len({(c["x"], c["w"]) for c in cs}), 1, "no celular, um embaixo do outro")
        self.assertEqual(len(set(self.colunas("#beneficios > .ben-grupo"))), 1)


if __name__ == "__main__":
    unittest.main()
