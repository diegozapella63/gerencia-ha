"""1.163.0 (o dono, com o print de uma janela aberta pelo Adicionar do CorrerIA: "Tem vários locais que ainda não aparece o
Adicionar e abrir outro"; o PADROES.md, «Adicionar e abrir outro»): o botão em toda janela que cria, além do lançamento e do
investimento: a Nova categoria, o Novo banco, a Nova oportunidade, o Novo benefício (também as milhas) e o Lançar horas.
Com contorno, à esquerda do Adicionar verde, do mesmo tamanho; grava, deixa a janela aberta e limpa, com o que se repete,
avisa «Adicionado. Pode adicionar o próximo.» e não põe entrada nova no histórico. Não aparece ao editar nem no Duplicar.
O relógio da tela fica em 02/11/2026. Dados inventados (Ana, Beto, Carla, Banco Azul)."""
import unittest

from tests.tela_base import BANCOS, Tela, base, sync_playwright
from tests.test_tela_horas import ligado

ADICIONADO = "Adicionado. Pode adicionar o próximo."
OUTRO = '#folhas .folha-pe .btn.outro'
CDB = {"id": "i-cdb", "nome": "CDB Azul", "banco": "b-azul", "tipo": "cdb", "valor": 1000, "data_valor": "2026-11-01", "indexador": "cdi_pct",
       "taxa": 100, "liquidez": "diaria", "vencimento": None, "titular": "meu", "terceiro": ""}
PADARIA = {"id": "l1", "tipo": "despesa", "descricao": "Padaria", "valor": 12.5, "categoria": "c-mercado", "conta": "k-verde", "cartao": False,
           "data": "2026-11-01", "pago": True, "obs": ""}


@unittest.skipUnless(sync_playwright, "precisa do playwright")
class TestAdicionarEAbrirOutro(Tela):
    maxDiff = None

    def pe(self):
        """Os botões do pé da janela de cima: [ação, nome, é o outro, é o verde]."""
        return self.js("[...document.querySelectorAll('#folhas .folha-pe .btn')].map(b => [b.dataset.a, b.textContent.trim(), b.classList.contains('outro'), b.classList.contains('pri')])")

    def abrir_janela(self, expr, d=None):
        self.abrir(d or base(bancos=BANCOS, investimentos=[CDB], lancamentos=[PADARIA], metas=[], beneficios=[]))
        self.js(f"({expr}, true)")
        self.esperar()

    def outro(self):
        """Toca no Adicionar e abrir outro e confere o de sempre: o aviso, a janela aberta, nenhuma janela nem entrada a mais."""
        titulo, h = self.folha(), self.js("history.length")
        self.clicar(OUTRO)
        self.assertEqual(self.aviso(), ADICIONADO)
        self.assertEqual((self.folha(), self.niveis(), self.js("history.length")), (titulo, 1, h), "a mesma janela, sem entrada no histórico")

    def test_o_pe_de_cada_janela_que_cria(self):
        janelas = (("T.abrirCategoria(null, 'despesa')", "cat-salvar"), ("T.abrirBanco(null)", "b-salvar"), ("T.abrirMeta(null)", "fmeta-salvar"),
                   ("T.abrirBeneficio(null)", "fben-salvar"), ("T.abrirLancamento(null, { tipo: 'receita' })", "lf-salvar"), ("T.abrirInvestimento(null)", "f-salvar"))
        # o ícone à vista, a altura (50 px) e a largura de cada botão do pé
        medir = """[...document.querySelectorAll('#folhas .folha-pe .btn')].map(b => { const s = b.querySelector(':scope > svg');
          return [!!s && s.getBoundingClientRect().width > 0, b.offsetHeight, Math.round(b.getBoundingClientRect().width)]; })"""
        self.addCleanup(lambda: self.pg.set_viewport_size({"width": self.LARGURA, "height": self.ALTURA}))
        for w in (390, 320):
            self.pg.set_viewport_size({"width": w, "height": 700})
            for expr, acao in janelas:
                self.abrir_janela(expr)
                nome = "Adicionar e lançar outro" if acao == "lf-salvar" else "Adicionar e abrir outro"
                self.assertEqual(self.pe(), [[acao, nome, True, False], [acao, "Adicionar", False, True]], expr)
                (ic1, h1, l1), (ic2, h2, l2) = self.js(medir)
                self.assertEqual((ic1, ic2, h1, h2), (True, True, 50, 50), f"{w} px, {expr}: com o ícone, nos 50 px")
                self.assertEqual(l1, l2, f"{w} px, {expr}: os dois do mesmo tamanho")

    def test_ao_editar_nao_aparece(self):
        self.abrir(base(bancos=BANCOS, investimentos=[CDB], lancamentos=[PADARIA], categorias=[{"id": "c-pet", "nome": "Pet", "tipo": "despesa", "cor": "#FF77A9"}],
                        metas=[{"id": "mt-1", "tipo": "investido", "origem": "conta:k-ana", "valor": 5000, "ganha": "Sala VIP"}],
                        beneficios=[{"id": "bn-1", "nome": "Frete grátis", "origem": "", "tipo": "vantagem", "renova": "nunca", "desde": "2026-01-01", "usos": []}]))
        for expr in ("T.abrirCategoria('c-pet')", "T.abrirBanco('b-azul')", "T.abrirMeta('mt-1')", "T.abrirBeneficio('bn-1')", "T.abrirLancamento('l1')", "T.abrirInvestimento('i-cdb')"):
            self.js(f"({expr}, true)")
            self.esperar()
            self.assertEqual(self.conta(OUTRO), 0, expr)
            self.assertEqual(self.conta('#folhas .folha-pe [data-mais]'), 0, expr)
            self.js("T.fecharFolha(true)")
        # o banco que se cadastra por cima do Conferir lançamentos volta para ele: sem o outro
        self.js("(T.abrirBanco(null, 'Banco Roxo', true), true)")
        self.esperar()
        self.assertEqual(self.pe(), [["b-salvar", "Adicionar", False, True]])

    def test_o_duplicar_nao_tem(self):
        """1.163.0: o Duplicar do lançamento e o do investimento mostravam o outro; a cópia é uma só."""
        self.abrir_janela("T.abrirLancamento('l1')")
        self.clicar('#folhas .folha-pe [data-a="lf-duplicar"]')
        self.assertEqual(self.folha(), "Nova despesa")
        self.assertEqual(self.pe(), [["lf-salvar", "Adicionar", False, True]])
        self.clicar('#folhas .folha-pe [data-a="lf-salvar"]')
        self.assertIsNone(self.folha())
        self.assertEqual([l["descricao"] for l in self.dados()["lancamentos"]], ["Padaria", "Padaria"])
        self.js("(T.abrirInvestimento('i-cdb'), true)")
        self.esperar()
        self.clicar('#folhas .folha-pe [data-a="f-duplicar"]')
        self.assertEqual(self.folha(), "Duplicar investimento")
        self.assertEqual(self.pe(), [["f-salvar", "Adicionar", False, True]])
        self.js("(T.abrirLancamento(null, { tipo: 'despesa' }), true)")
        self.esperar()
        self.assertEqual(self.conta(OUTRO), 1, "uma janela nova depois do Duplicar tem o outro de novo")

    def test_nova_categoria(self):
        self.abrir_janela("T.abrirCategoria(null, 'despesa')")
        self.clicar('#folhas [data-a="cat-tipo"][data-v="receita"]')
        self.preencher("#cat-nome", "Aluguel recebido")
        self.outro()
        self.assertEqual(self.js("[T.FC.id, T.FC.nome, T.FC.tipo, document.activeElement.id]"), [None, "", "receita", "cat-nome"], "a próxima, do mesmo tipo")
        self.assertEqual(self.pg.input_value("#cat-nome"), "")
        self.clicar('#folhas [data-a="cat-salvar"]:not([data-mais])')
        self.assertEqual(self.pg.input_value("#cat-nome"), "", "sem nome: o erro, e a janela fica")
        self.assertEqual(self.texto("#folhas .msg-erro"), "Dê um nome.")
        self.preencher("#cat-nome", "Bicos")
        self.clicar('#folhas [data-a="cat-salvar"]:not([data-mais])')
        self.assertIsNone(self.folha())
        self.assertEqual(self.aviso(), "Categoria criada")
        novas = [(c["nome"], c["tipo"]) for c in self.dados()["categorias"] if c["nome"] in ("Aluguel recebido", "Bicos")]
        self.assertEqual(novas, [("Aluguel recebido", "receita"), ("Bicos", "receita")])

    def test_novo_banco_com_as_mesmas_pessoas(self):
        self.abrir_janela("T.abrirBanco(null)")
        self.preencher("#b-nome", "Banco Roxo")
        self.preencher('#folhas [data-fbc="pessoa"][data-i="0"]', "Carla")
        self.clicar('#folhas [data-a="bc-add"]')
        self.preencher('#folhas [data-fbc="pessoa"][data-i="1"]', "Beto")
        cor = self.js("T.FB.cor")
        self.outro()
        self.assertEqual(self.js("[T.FB.id, T.FB.nome, T.FB.contas.map(c => c.pessoa), document.activeElement.id]"), [None, "", ["Carla", "Beto"], "b-nome"])
        self.assertNotEqual(self.js("T.FB.cor"), cor)
        self.preencher("#b-nome", "Banco Lilás")
        self.clicar('#folhas [data-a="b-salvar"]:not([data-mais])')
        self.assertIsNone(self.folha())
        bs = {b["nome"]: [c["pessoa"] for c in b["contas"]] for b in self.dados()["bancos"]}
        self.assertEqual((bs["Banco Roxo"], bs["Banco Lilás"]), (["Carla", "Beto"], ["Carla", "Beto"]))
        ids = [c["id"] for n in ("Banco Roxo", "Banco Lilás") for b in self.dados()["bancos"] if b["nome"] == n for c in b["contas"]]
        self.assertEqual(len(set(ids)), 4, "cada conta com o seu id")

    def test_nova_oportunidade(self):
        self.abrir_janela("T.abrirMeta(null)")
        self.preencher("#fmeta-ganha", "Sala VIP")
        self.clicar('#folhas [data-a="fmeta-seg"][data-k="tipo"][data-v="gasto"]')
        self.clicar('#folhas [data-a="fmeta-origem"][data-v="conta:k-ana"]')
        self.clicar('#folhas [data-a="fmeta-seg"][data-k="periodo"][data-v="ano"]')
        self.preencher("#fmeta-valor", "3000")
        self.outro()
        self.assertEqual(self.js("[T.FMETA.id, T.FMETA.ganha, T.FMETA.valor, T.FMETA.tipo, T.FMETA.origem, T.FMETA.periodo, document.activeElement.id]"),
                         [None, "", "", "gasto", "conta:k-ana", "ano", "fmeta-ganha"], "a próxima com o mesmo Como, a conta e o período")
        self.preencher("#fmeta-ganha", "Upgrade de quarto")
        self.preencher("#fmeta-valor", "5000")
        self.clicar('#folhas [data-a="fmeta-salvar"]:not([data-mais])')
        self.assertIsNone(self.folha())
        self.assertEqual([(m["ganha"], m["tipo"], m["origem"], m["valor"], m.get("periodo")) for m in self.dados()["metas"]],
                         [("Sala VIP", "gasto", "conta:k-ana", 3000, "ano"), ("Upgrade de quarto", "gasto", "conta:k-ana", 5000, "ano")])

    def test_novo_beneficio_e_milhas(self):
        self.abrir_janela("T.abrirBeneficio(null)")
        self.preencher("#fben-nome", "Sala VIP")
        self.clicar('#folhas [data-a="fben-seg"][data-k="tipo"][data-v="saldo"]')
        self.clicar('#folhas [data-a="fben-seg"][data-k="moeda"][data-v="USD"]')
        self.clicar('#folhas [data-a="origem-modo"][data-f="fben"][data-v="conta"]')
        self.clicar('#folhas [data-a="fben-origem"][data-v="conta:k-ana"]')
        self.preencher("#fben-total", "50")
        self.outro()
        self.assertEqual(self.js("[T.FBEN.id, T.FBEN.nome, T.FBEN.total, T.FBEN.tipo, T.FBEN.moeda, T.FBEN.origem, document.activeElement.id]"),
                         [None, "", "", "saldo", "USD", "conta:k-ana", "fben-nome"], "o próximo com o mesmo tipo e o mesmo De onde vem")
        # as milhas também
        self.clicar('#folhas [data-a="fben-seg"][data-k="tipo"][data-v="milhas"]')
        self.preencher("#fben-nome", "Programa Azul")
        self.preencher("#fben-saldo", "12000")
        self.outro()
        self.assertEqual(self.js("[T.FBEN.nome, T.FBEN.tipo, T.FBEN.saldo || '', T.FBEN.era]"), ["", "milhas", "", ""], "um programa novo, que ainda troca de tipo")
        self.assertEqual(self.pe(), [["fben-salvar", "Adicionar e abrir outro", True, False], ["fben-salvar", "Adicionar", False, True]])
        self.preencher("#fben-nome", "Programa Verde")
        self.clicar('#folhas [data-a="fben-salvar"]:not([data-mais])')
        self.assertIsNone(self.folha())
        self.assertEqual([(b["nome"], b["tipo"]) for b in self.dados()["beneficios"]], [("Sala VIP", "saldo"), ("Programa Azul", "milhas"), ("Programa Verde", "milhas")])
        self.assertEqual(self.dados()["beneficios"][1]["saldo"], 12000)

    def test_lancar_horas(self):
        self.abrir(ligado())
        self.js("(T.abrirHoras(null), true)")
        self.esperar()
        self.assertEqual(self.pe(), [["horas-salvar", "Adicionar e abrir outro", True, False], ["horas-salvar", "Adicionar", False, True]])
        self.digitar("#hf-horas", "8")
        self.digitar("#hf-obs", "Projeto azul")
        self.outro()
        self.assertEqual(self.js("[T.HF.horas, T.HF.data, T.HF.obs, document.activeElement.id]"), ["", "2026-11-02", "Projeto azul", "hf-horas"],
                         "as próximas no mesmo dia e com a mesma observação")
        self.digitar("#hf-horas", "2")
        self.clicar('#folhas [data-a="horas-salvar"]:not([data-mais])')
        self.assertIsNone(self.folha())
        self.assertEqual(self.js("T.S.d.horas.map(x => [x.horas, x.obs])"), [[8, "Projeto azul"], [2, "Projeto azul"]])


if __name__ == "__main__":
    unittest.main()
