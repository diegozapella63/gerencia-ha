"""1.206.0 (GE-N03), na tela: a chave Abate no imposto da despesa de Saúde ou de Educação (o lançamento, o fixo e as parcelas) e o
ano do Imposto de renda nos Filtros do Relatório. Gente, lugares e números inventados; o relógio parado em 02/11/2026."""
import os
import unittest

from tests.tela_base import Tela, base, BANCOS
from tests.test_tela_caixa import desp, fixo

FOTOS = os.environ.get("GE_FOTOS", "")
CPF, CNPJ = "52998224725", "11222333000181"
ESCOLA = fixo("r-esc", "Escola Aurora", 500, 5, "2026-08", categoria="c-educacao")


class Imposto(Tela):
    def tearDown(self):
        self.pg.set_viewport_size({"width": 390, "height": 844})
        super().tearDown()

    def foto(self, nome, sel=None):
        if FOTOS:
            self.pg.wait_for_timeout(350)
            (self.pg.locator(sel) if sel else self.pg).screenshot(path=f"{FOTOS}/ge-ir-{nome}.png")

    def casa(self, *lancs, fixos=()):
        self.abrir(base(bancos=BANCOS, lancamentos=list(lancs), recorrencias=list(fixos)))

    def despesa(self, lid):
        self.js("(T.abrirLancamento(a), true)", lid)
        self.pg.wait_for_selector("#folhas .folha")

    def tem(self):
        return self.conta('#folhas [data-a="lf-ir"]')

    def liga(self):
        self.clicar('#folhas [data-opcoes] .lbl') if not self.pg.locator('#folhas [data-a="lf-ir"]').is_visible() else None
        self.clicar('#folhas [data-a="lf-ir"]')

    def salvar(self, quanto=""):  # num fixo: "este" mês ou "todos"
        self.clicar('#folhas .folha-pe [data-a="lf-salvar"]' + (f'[data-v="{quanto}"]' if quanto else ":not([data-mais])"))
        self.pg.wait_for_function("() => !window.GERENCIA_TESTE.FOLHA")

    def lanc(self, lid):
        return next(x for x in self.dados()["lancamentos"] if x["id"] == lid)

    def test_so_na_saude_e_na_educacao(self):
        self.casa(desp("a", "Dentista Lume", 300, "2026-11-01", True, categoria="c-saude"), desp("b", "Mercado", 50, "2026-11-01", True, categoria="c-mercado"))
        self.despesa("b")
        self.assertEqual(self.tem(), 0)
        self.js("(T.fecharFolha(), true)")
        self.despesa("a")
        self.assertEqual(self.tem(), 1)
        self.foto("fechado")
        self.liga()
        self.assertIn("Remédio e vacina de farmácia não abatem.", self.folha_texto())
        self.assertEqual(self.textos('#folhas [data-opcoes] [data-a="lf-ir-quem"]'), ["Ana", "Beto", "Outra pessoa"])
        self.clicar('#folhas [data-a="lf-ir-quem"][data-v="Ana"]')
        self.digitar("#lf-ir-doc", "529.982.247-24")
        self.clicar('#folhas [data-a="lf-salvar"]')
        self.assertIn("Esse número não confere.", self.folha_texto())
        self.digitar("#lf-ir-doc", CPF)
        self.assertEqual(self.js("document.querySelector('#lf-ir-doc').value"), "529.982.247-25")
        self.pg.wait_for_function("() => !document.querySelector('#folhas .msg-erro')")
        self.digitar("#lf-ir-volta", "12000")
        self.pg.evaluate("document.querySelector('#lf-ir-volta').scrollIntoView({block: 'center'})")
        for w in (390, 320, 1280):
            self.pg.set_viewport_size({"width": w, "height": 844})
            self.assertTrue(self.js("[...document.querySelectorAll('#folhas .sub-box, #folhas .sub-box *')].every(e => e.scrollWidth <= e.clientWidth + 1 || getComputedStyle(e).display === 'inline')"), w)
            self.foto(f"aberto-{w}")
        self.pg.set_viewport_size({"width": 390, "height": 844})
        self.salvar()
        self.assertEqual(self.lanc("a")["ir"], {"quem": "Ana", "doc": CPF, "volta": 120})
        # reabrir mostra; desligar tira; o CPF do último com o mesmo nome volta sozinho num lançamento novo
        self.despesa("a")
        self.assertEqual(self.js("[T.LF.irOn, T.LF.irQuem, T.LF.irDoc, T.LF.irVolta]"), [True, "Ana", "529.982.247-25", 120])
        self.js("(T.LF.id = null, T.LF.irOn = false, T.LF.irQuem = '', T.LF.irDoc = '', T.LF.irVolta = 0, T.ligarIR(T.LF), true)")
        self.assertEqual(self.js("[T.LF.irQuem, T.LF.irDoc]"), ["Ana", "529.982.247-25"])
        self.js("(T.fecharFolha(), true)")
        self.despesa("a")
        self.liga()
        self.salvar()
        self.assertNotIn("ir", self.lanc("a"))

    def test_outra_pessoa(self):
        self.casa(desp("a", "Natação", 300, "2026-11-01", True, categoria="c-educacao"), desp("b", "Creche", 9, "2026-11-01", True, categoria="c-educacao"))
        self.despesa("a")
        self.liga()
        self.assertEqual(self.conta("#lf-ir-volta"), 0, "o que o plano devolveu, só na saúde")
        self.assertIn("Idiomas, material, uniforme e transporte não abatem.", self.folha_texto())
        self.clicar('#folhas [data-a="lf-ir-quem"][data-v=""]')
        self.digitar("#lf-ir-quem", "Davi")
        self.salvar()
        self.assertEqual(self.lanc("a")["ir"], {"quem": "Davi", "doc": ""})
        self.despesa("b")
        self.liga()
        self.assertIn("Davi", self.textos('#folhas [data-a="lf-ir-quem"]'), "quem já teve um gasto vira botão")

    def test_no_fixo_e_num_mes_dele(self):
        self.casa(desp("e8", "Escola Aurora", 500, "2026-08-05", True, categoria="c-educacao", recorrencia="r-esc", competencia="2026-08"), fixos=[ESCOLA])
        self.despesa("e8")
        self.liga()
        self.clicar('#folhas [data-a="lf-ir-quem"][data-v="Beto"]')
        self.digitar("#lf-ir-doc", CNPJ)
        self.salvar("todos")
        d = self.dados()
        self.assertEqual((d["recorrencias"][0]["ir"], "ir" in d["lancamentos"][0]), ({"quem": "Beto", "doc": CNPJ}, False), "fica no fixo e vale para todos os meses")
        self.despesa("e8")
        self.assertTrue(self.js("T.LF.irOn"))
        self.liga()
        self.salvar("este")
        self.assertIsNone(self.lanc("e8")["ir"], "só esse mês não abate")
        self.assertEqual(self.js("[T.irDe(T.S.d.lancamentos[0]), T.irDe({recorrencia: 'r-esc'}).quem]"), [None, "Beto"])

    def test_nas_parcelas_e_num_fixo_novo(self):
        self.casa()
        novo = ("(T.abrirLancamento(null), Object.assign(T.LF, {tipo: 'despesa', categoria: 'c-saude', descricao: 'Aparelho', valor: 300, pago: true, pagoMexido: true, irOn: true,"
                " irQuem: 'Ana', irDoc: '529.982.247-25', irVolta: 20}, a), T.pintarFolha(), true)")
        self.js(novo, {"repete": "parcelado", "vezes": 3})
        self.salvar()
        self.assertEqual([x["ir"] for x in self.dados()["lancamentos"]], [{"quem": "Ana", "doc": CPF, "volta": 20}, {"quem": "Ana", "doc": CPF}, {"quem": "Ana", "doc": CPF}])
        self.js(novo, {"repete": "mensal", "descricao": "Plano Solaris"})
        self.salvar()
        d = self.dados()
        self.assertEqual((d["recorrencias"][-1]["ir"], d["lancamentos"][-1]["ir"]), ({"quem": "Ana", "doc": CPF}, {"quem": "Ana", "doc": CPF, "volta": 20}))

    def test_o_documento_igual_ao_do_servidor(self):
        from tests.base import importar_servidor
        importar_servidor()
        import imposto as I
        casos = ["529.982.247-25", "52998224724", "111.111.111-11", "11.222.333/0001-81", "11222333000182", "12.abc.345/01de-35", "12ABC34501DE36", "", "123"]
        self.casa()
        self.assertEqual(self.js("a.map(T.lerDoc)", casos), [I.ler_doc(x) for x in casos])
        self.assertEqual(self.js("a.map(x => T.docEscrito(T.lerDoc(x)))", casos), [I.doc_escrito(I.ler_doc(x)) for x in casos])
        nomes = ["Médicos", "Medicamentos", "Creche do Davi", "Escola", "Mercado", "Saúde", "Psicólogo"]
        self.assertEqual(self.js("(T.S.d.categorias.push(...a.map((nome, i) => ({id: 'x' + i, nome, tipo: 'despesa'}))), a.map((n, i) => T.tipoIR('x' + i)))", nomes),
                         [I.tipo({"id": "x", "nome": n}) for n in nomes])

    def test_o_ano_nos_filtros_do_relatorio(self):
        self.abrir(base(bancos=BANCOS), ui={"tab": "mais", "relAba": "graficos"})
        self.clicar('#app .menu-row[data-v="relatorio"]')
        self.assertEqual(self.conta('#app [data-a="relgr-ano"]'), 0)
        self.js("(T.REL_GR.escolhas = {pdf: 'graficos.pdf', cartoes: [], ano_ir: 2025, anos_ir: [2026, 2025]}, T.render(), true)")
        self.assertEqual(self.textos('#app [data-a="relgr-ano"]'), ["Gastos de 2026", "Gastos de 2025"])
        self.assertEqual(self.js("document.querySelector('#app [data-a=relgr-ano].on').dataset.v"), "2025")
        self.foto("filtros")
        self.clicar('#app [data-a="relgr-ano"][data-v="2026"]')
        self.assertEqual(self.js("T.relGrQuery(false)"), "ano=2026")
        self.assertEqual(self.js("document.querySelector('#app .rel-tools a').getAttribute('href')"), "relatorio-graficos.pdf?ano=2026")


del Tela

if __name__ == "__main__":
    unittest.main()
