"""1.192.0, a tela: as janelas que criam e editam. O nome em primeiro e sempre aberto (o dono: "os nomes principais de algo nunca
podem ser retraidos, pois eles são o minimo básico, revisar em todos os APPS"; "deixar o nome por primeiro").

O relógio fica em 02/11/2026. Dados inventados (Ana, Beto, Banco Azul...)."""
import unittest

from tests.tela_base import BANCOS, base, sync_playwright
from tests.test_tela_layout_1192 import CONTRASTE, _Telas

CDB = {"id": "i-cdb", "nome": "CDB Azul 2028", "banco": "b-azul", "conta": "k-ana", "tipo": "cdb", "valor": 10000, "data_valor": "2026-10-01", "indexador": "cdi_pct",
       "taxa": 110, "liquidez": "vencimento", "vencimento": "2028-05-10", "titular": "meu", "terceiro": "", "obs": "", "fotos": []}
CX = dict(CDB, id="i-cx", nome="Caixinha", liquidez="diaria", vencimento=None)
LUZ = {"id": "r-luz", "tipo": "despesa", "descricao": "Luz", "valor": 150, "dia": 10, "inicio": "2026-01", "conta": "k-verde"}
MERCADO = {"id": "l-1", "tipo": "despesa", "descricao": "Mercado", "valor": 80, "data": "2026-11-01", "pago": True, "conta": "k-verde"}
VIP = {"id": "bn-vip", "nome": "Sala VIP", "origem": "conta:k-ana", "tipo": "contagem", "total": 6, "renova": "ano", "desde": "2026-03-15", "usos": []}
VOA = {"id": "bn-voa", "nome": "Voa Mais", "origem": "", "tipo": "milhas", "pessoa": "Ana", "saldo": 12300, "saldo_em": "2026-10-01", "usos": []}
META = {"id": "mt-1", "tipo": "investido", "origem": "conta:k-ana", "valor": 5000, "ganha": "Anuidade grátis"}
PET = {"id": "c-pet", "nome": "Pet", "tipo": "despesa", "cor": "#FF77A9"}
LIDO = {"sel": True, "nome": "LCI Verde", "banco": "Banco Verde", "tipo": "lci_lca", "valor": 3000, "indexador": "cdi_pct", "taxa": 95, "liquidez": "vencimento", "vencimento": "2029-01-10"}
# cada janela que cria ou edita: o que abre, o campo do nome e se tem o Trazer de mensagem ou imagem
JANELAS = (
    ("T.abrirLancamento(null, { tipo: 'despesa' })", "lf-desc", True), ("T.abrirLancamento(null, { tipo: 'receita' })", "lf-desc", True),
    ("T.abrirLancamento(null, { tipo: 'despesa', aporte: true })", "lf-desc", True), ("T.abrirLancamento('l-1')", "lf-desc", False), ("T.abrirLancamento('v:r-luz:2026-11')", "lf-desc", False),
    ("T.abrirInvestimento(null)", "f-nome", True), ("T.abrirInvestimento('i-cdb')", "f-nome", False),
    ("T.abrirBanco(null)", "b-nome", False), ("T.abrirBanco('b-azul')", "b-nome", False), ("T.abrirCategoria(null, 'despesa')", "cat-nome", False), ("T.abrirCategoria('c-pet')", "cat-nome", False),
    ("T.abrirBeneficio(null)", "fben-nome", True), ("T.abrirBeneficio('bn-vip')", "fben-nome", True), ("T.abrirBeneficio(null, false, { tipo: 'milhas' })", "fben-nome", True),
    ("T.abrirBeneficio('bn-voa')", "fben-nome", True), ("T.abrirMeta(null)", "fmeta-ganha", True), ("T.abrirMeta('mt-1')", "fmeta-ganha", False), ("T.abrirSenhaNova()", "sn-nome", False))


@unittest.skipUnless(sync_playwright, "precisa do playwright")
class _Janelas(_Telas):
    def casa(self, **mais):
        d = dict(bancos=BANCOS, investimentos=[CDB, CX], recorrencias=[LUZ], lancamentos=[MERCADO], beneficios=[VIP, VOA], metas=[META], categorias=[PET])
        d.update(mais)
        return base(**d)

    def janela(self, cod):
        self.js("(T.fecharFolha(true), true)")
        self.pg.wait_for_timeout(260)
        self.js(f"({cod}, true)")
        self.pg.wait_for_timeout(260)  # a janela sobe


class TestNomePrimeiro(_Janelas):
    def nome(self, id):
        """[o campo é o primeiro da janela, não fecha, aparece] do nome."""
        return self.js("""(() => { const e = document.getElementById(a), c = e && e.closest('.campo'), corpo = c && c.closest('.folha-corpo');
            return c ? [[...corpo.children].filter(x => !x.matches('.dobrar-linha'))[0] === c, !c.matches('.dobra-c') && !c.querySelector('.lbl[role="button"]'), e.getClientRects().length > 0 && c.getBoundingClientRect().top < innerHeight] : null; })()""", id)

    def test_em_toda_janela_que_cria_ou_edita(self):
        self.abrir(self.casa())
        for w in (390, 1280):
            self.largura(w)
            for cod, id, trazer in JANELAS:
                with self.subTest(janela=cod, largura=w):
                    self.janela(cod)
                    self.assertEqual(self.nome(id), [True, True, True])
                    self.assertEqual(self.conta("#folhas .imp-campo"), int(trazer))
                    # o Fechar tudo não esconde o nome
                    if self.conta("#folhas .folha-cab .dobrar-tudo:not([hidden])"):
                        self.clicar("#folhas .folha-cab .dobrar-tudo")
                        self.assertEqual(self.nome(id), [True, True, True], "com tudo fechado")
                        self.clicar("#folhas .folha-cab .dobrar-tudo")

    def test_a_revisao_do_investimento_que_a_ia_leu(self):
        self.abrir(self.casa())
        self.js("(T.IAS = { dica: 'invest', etapa: 'lendo', texto: '', arquivo: null, invs: [a], itens: [] }, T.abrirFolha(T.montarIA), T.revisarItemInvest(0), true)", LIDO)
        self.pg.wait_for_timeout(260)
        self.assertEqual(self.folha(), "Revisar investimento novo")
        self.assertEqual(self.nome("iae-nome"), [True, True, True])
        self.assertEqual(self.js("[...document.querySelectorAll('#folhas .folha-corpo > .campo')].slice(0, 2).map(c => c.querySelector('label').textContent.trim().split('·')[0])"), ["Nome", "Valor de hoje"])

    def test_o_tab_comeca_no_nome(self):
        """No computador, o Tab depois do X vai para o nome: a ordem é a da tela."""
        self.abrir(self.casa())
        self.largura(1280)
        for cod, id, _ in JANELAS:
            with self.subTest(janela=cod):
                self.janela(cod)
                self.js("(document.querySelector('#folhas .folha-cab [data-a=\"fechar\"]').focus(), true)")
                self.pg.keyboard.press("Tab")
                self.assertEqual(self.js("document.activeElement.id"), id)

    def test_o_proximo_lancamento_comeca_na_descricao(self):
        self.abrir(self.casa(lancamentos=[]))
        self.janela("T.abrirLancamento(null, { tipo: 'despesa' })")
        self.preencher("#lf-desc", "Padaria")
        self.preencher("#lf-valor", "1550")
        self.clicar("#folhas .folha-pe .btn.outro")
        self.assertEqual(self.js("[document.activeElement.id, document.querySelector('#lf-desc').value, document.querySelector('#lf-valor').value]"), ["lf-desc", "", ""])
        self.assertEqual([(x["descricao"], x["valor"]) for x in self.dados()["lancamentos"]], [("Padaria", 15.5)])

    def test_as_linhas_em_volta_do_nome(self):
        """O nome tem a linha fina embaixo e nenhuma em cima; nenhuma linha dobrada entre ele e o que vem depois."""
        self.abrir(self.casa())
        for cod, id, _ in JANELAS:
            with self.subTest(janela=cod):
                self.janela(cod)
                self.assertEqual(self.js("""(() => { const c = document.getElementById(a).closest('.campo'), px = (e, k) => e ? parseFloat(getComputedStyle(e)[k]) : 0, prox = c.nextElementSibling;
                    return [px(c, 'borderTopWidth'), px(c, 'borderBottomWidth') && px(prox, 'borderTopWidth') ? 'dobrada' : '']; })()""", id), [0, ""])

    def test_as_milhas_alinhadas(self):
        """O Saldo e o Nível lado a lado: os títulos na mesma altura e os campos com 50 px."""
        self.abrir(self.casa())
        self.janela("T.abrirBeneficio('bn-voa')")
        self.assertEqual(self.js("""[...document.querySelectorAll('#folhas .duo')].filter(d => d.querySelector('#fben-saldo, #fben-pede')).map(d => { const y = s => [...d.querySelectorAll(s)].map(e => Math.round(e.getBoundingClientRect().top)), t = y('label');
            return [t[0] === t[1], [...d.querySelectorAll('.pref, :scope > div > .inp')].map(e => Math.round(e.getBoundingClientRect().height))]; })"""), [[True, [50, 50]], [True, [50, 50]]])

    def test_da_para_ler_nos_dois_temas(self):
        self.abrir(self.casa())
        for tema in ("claro", "escuro"):
            self.tema(tema)
            for cod, _, _ in JANELAS[:1] + JANELAS[5:7] + JANELAS[11:12]:
                with self.subTest(tema=tema, janela=cod):
                    self.janela(cod)
                    self.assertEqual(self.pg.evaluate(CONTRASTE, "#folhas .folha-corpo > *:nth-child(-n+3) *"), [])


if __name__ == "__main__":
    unittest.main()
