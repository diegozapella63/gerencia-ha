"""1.165.0 (o dono: «a lista oficial dos bancos com o código, para escolher na hora de cadastrar e para reconhecer o banco
num extrato ou num PIX»): no Novo banco, o nome sugere da lista oficial (a caixa de sugestões da família) e guarda o código.
Na prévia, a lista é a dos bancos comuns (BANCOS_BR). Dados inventados (Ana, Beto, Banco Sol)."""
import unittest

from tests.tela_base import BANCOS, Tela, base, sync_playwright


@unittest.skipUnless(sync_playwright, "precisa do playwright")
class TestNovoBancoComCodigo(Tela):
    def abrir_banco(self, nome=None):
        self.abrir(base(bancos=BANCOS))
        self.js(f"(T.abrirBanco(null, {nome!r} || ''), true)" if nome else "(T.abrirBanco(null), true)")

    def sugestoes(self):
        return self.textos('.folha .sug-op')

    def test_escolher_pelo_codigo_guarda_o_codigo(self):
        self.abrir_banco()
        self.assertEqual(self.js("document.querySelectorAll('#dl-b option').length > 30"), True, "a lista e os comuns sem código")
        self.preencher("#b-nome", "077")
        self.assertEqual(self.sugestoes(), ["Inter · 077"])
        self.clicar('.folha .sug-op')
        self.assertEqual(self.pg.input_value("#b-nome"), "Inter")
        self.assertEqual(self.pg.locator('.folha .banco-cod').inner_text(), "Código 077")
        self.preencher("#b-nome", "Inter da Ana")
        self.assertEqual(self.js("[T.FB.codigo, T.FB.ispb]"), ["077", "00416968"], "um comum dentro do nome")
        self.preencher("#b-nome", "Banco Sol")
        self.assertIsNone(self.js("T.FB.codigo || null"))
        self.assertFalse(self.pg.locator('.folha .banco-cod').is_visible(), "sem código, a linha some")
        self.preencher("#b-nome", "itau")
        self.assertEqual(self.js("T.FB.codigo"), "341", "sem acento")
        self.preencher('#folhas [data-fbc="pessoa"][data-i="0"]', "Beto")
        self.clicar('#folhas [data-a="b-salvar"]:not([data-mais])')
        b = next(x for x in self.dados()["bancos"] if x["nome"] == "itau")
        self.assertEqual((b["codigo"], b["ispb"]), ("341", "60701190"))

    def test_o_nome_que_a_ia_viu_ja_vem_com_o_codigo(self):
        self.abrir_banco("Caixa")
        self.assertEqual(self.js("T.FB.codigo"), "104")
        self.assertEqual(self.pg.locator('.folha .banco-cod').inner_text(), "Código 104")

    def test_a_lista_do_servidor_troca_a_dos_comuns(self):
        self.abrir_banco()
        self.js("""(T.S.bancosBr = null, T.api.bancosLista = async () => ({ bancos: [
            { codigo: '707', ispb: '62232889', nome: 'Banco Daycoval S.A', oficial: 'BCO DAYCOVAL S.A', comum: false },
            { codigo: '001', ispb: '00000000', nome: 'Banco do Brasil', oficial: 'BCO DO BRASIL S.A.', comum: true }, { codigo: 'x' }] }),
            T.carregarBancosBr(), true)""")
        self.pg.wait_for_function("document.querySelector('#dl-b option') && document.querySelector('#dl-b option').value === 'Banco do Brasil · 001'")
        self.preencher("#b-nome", "dayc")
        self.assertEqual(self.sugestoes(), ["Banco Daycoval S.A · 707"])
        self.clicar('.folha .sug-op')
        self.assertEqual(self.pg.locator('.folha .banco-cod').inner_text(), "Código 707 · BCO DAYCOVAL S.A")
        self.js("(T.S.bancosBr = null, T.api.bancosLista = async () => ({ bancos: [] }), T.carregarBancosBr(), true)")
        self.js("(T.S.bancosBr = null, T.api.bancosLista = async () => { throw new Error('fora'); }, T.carregarBancosBr(), true)")
        self.pg.wait_for_function("!window.GERENCIA_TESTE.S.bancosBrPedido")
        self.assertEqual(self.js("T.bancosBr().length"), 30, "sem a lista do servidor, a dos comuns")


if __name__ == "__main__":
    unittest.main()
