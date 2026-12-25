"""1.192.0: os campos e as janelas. O título de um campo é um só em toda tela (14 px, na cor secundária, com o ícone de 18 px, a
8 px do campo); no Editar banco, os níveis fecham pelo título, com o escolhido ao lado; a cor de uma categoria e a de um banco se
escolhem como a do app, nas etiquetas com o nome; um vencimento tem atalhos de meses e anos; e os botões de quem está começando
são do mesmo tamanho. (Os campos da conferência da leitura: TestConferirOsCampos, no test_tela_ia.)

Dados inventados (Ana, Beto, Banco Azul...); 02/11/2026."""
import unittest

from tests.tela_base import Tela, base, BANCOS, sync_playwright

DUAS = [dict(BANCOS[0], contas=[dict(BANCOS[0]["contas"][0], nivel="Prime", cartao_nivel="Gold"),
                                {"id": "k-carla", "pessoa": "Carla", "cartao": True, "fechamento": 3, "vencimento": 10}]), *BANCOS[1:]]
ACOES = {"id": "i-ac", "nome": "Ações", "tipo": "acoes", "banco": "b-azul", "valor": 5000, "indexador": "estimado", "taxa": 10, "liquidez": "diaria",
         "data_valor": "2026-11-01", "titular": "meu"}
MILHAS = {"id": "bn-voa", "tipo": "milhas", "nome": "Voa Mais", "pessoa": "Ana", "origem": "conta:k-ana", "saldo": 12300, "saldo_em": "2026-10-01", "nivel": "Prata",
          "proximo": {"nivel": "Ouro", "pede": 25000, "tem": 3200, "unidade": "milhas"}, "vantagens": [{"nome": "Bagagem extra"}, {"nome": "Embarque com prioridade"}],
          "resgates": [{"nome": "Cidade A – Cidade B", "milhas": 7500}], "usos": []}
SALARIO = dict(id="r-sal", tipo="receita", descricao="Salário", valor=9000, dia=5, inicio="2026-01", conta="k-ana", categoria="c-salario")

# cada título de campo à vista: o nome, a letra, a cor (e a cor secundária do tema), o tamanho do ícone e a distância do campo
TITULOS = """(sel) => [...document.querySelectorAll(sel)].filter(e => e.getClientRects().length).map(e => {
  const c = getComputedStyle(e), s = e.querySelector('svg'), m = document.createElement('i'); m.style.color = 'var(--text-2)'; e.append(m); const cor = getComputedStyle(m).color; m.remove();
  let p = e.nextElementSibling; while (p && !p.getClientRects().length) p = p.nextElementSibling;
  const nome = [...e.childNodes].filter(n => n.nodeType === 3).map(n => n.textContent).join('').trim();
  return [nome, c.fontWeight + ' ' + c.fontSize, c.color === cor, s ? Math.round(s.getBoundingClientRect().width) : 0, p ? Math.round(p.getBoundingClientRect().top - e.getBoundingClientRect().bottom) : 8]; })"""


class _Telas(Tela):
    def largura(self, w, h=900):
        self.pg.set_viewport_size({"width": w, "height": h})
        self.addCleanup(lambda: self.pg.set_viewport_size({"width": self.LARGURA, "height": self.ALTURA}))

    def em(self, **ui):
        """Vai direto para uma tela (no computador, a barra de baixo não aparece)."""
        self.js("(Object.assign(T.S.ui, a), T.render(), true)", ui)
        self.esperar()

    def caixas(self, sel):
        """[esquerda, topo, largura, altura] de cada um à vista."""
        return self.js("[...document.querySelectorAll(a)].filter(e => e.getClientRects().length).map(e => { const r = e.getBoundingClientRect(); return [r.left, r.top, r.width, r.height].map(Math.round); })", sel)

    def janela(self, js):
        self.js(f"({js}, true)")
        self.pg.wait_for_selector("#folhas .folha .folha-corpo")
        self.esperar()

    def fechar_tudo(self):
        self.js("(T.fecharFolha(true), document.getElementById('folhas').innerHTML = '', true)")


@unittest.skipUnless(sync_playwright, "precisa do playwright")
class TestTituloDoCampo(_Telas):
    """O mesmo título em todo campo: antes, na Conta de luz e no Salário por hora ele era claro e forte, e no Horário das
    Oportunidades, nos níveis de Editar banco e no Código na bolsa, claro, maior e sem o ícone."""
    CERTO = ["500 14px", True, 18, 8]

    def conferir(self, sel, nomes):
        ts = self.pg.evaluate(TITULOS, sel)
        self.assertEqual([t[0] for t in ts], nomes)
        self.assertEqual([t for t in ts if t[1:] != self.CERTO], [], "a letra, a cor, o ícone e a distância do campo")

    def test_nas_configuracoes(self):
        self.abrir(base(bancos=BANCOS, investimentos=[ACOES], recorrencias=[SALARIO],
                        ajustes={"hora_on": True, "hora_fixo": "r-sal", "hora_valor": 78, "hora_mes": 160, "op_aviso": True, "ben_auto": True, "mes_fecha": "dia", "mes_dia": 25}))
        self.js("(T.api._en = {ligado: true, fixo: '', sensor: '', preco: 0.98, extra: 10, onde: '', tarifa: null, ultimo: null, erro: ''}, T.S.energia = undefined, T.S.energiaPedido = null, true)")
        for w in (390, 320, 1280):
            with self.subTest(largura=w):
                self.largura(w)
                self.em(tab="mais", maisTela="config", maisAba="integracoes")
                self.pg.wait_for_selector("#energia #en-preco")
                self.conferir("#energia .campo > :is(label, .lbl)", ["Fixo (a conta de luz)", "Medidor de energia", "Preço do kWh", "A mais (%)", "Cidade ou distribuidora", "Buscar o preço a cada"])
                self.conferir("#salario-hora .campo > :is(label, .lbl)", ["Fixo (o salário)", "Valor da hora", "Estimativa"])
                self.assertEqual(self.conta("#energia .campo > b, #salario-hora .campo > b"), 0)
                for par in ("#energia .en-2 .inp", "#salario-hora .hr-2 .pref"):
                    a, b = self.caixas(par)
                    self.assertEqual((a[1], a[3]), (b[1], b[3]), f"{par}: lado a lado, na mesma linha")
                self.em(maisAba="opcoes")
                self.conferir(".op-hora-l > div > label", ["Horário", "A cada"])
                self.conferir("#op-ben .ben-dias > .lbl", ["A cada"])
                self.conferir(".comp-campo .campo > :is(label, .lbl)", ["Dia"])

    def test_o_titulo_e_o_nome_do_campo(self):
        """O título é o <label>: tocar nele põe o cursor no campo, e quem usa leitor de tela ouve o mesmo nome."""
        self.abrir(base(bancos=BANCOS, recorrencias=[SALARIO], ajustes={"hora_on": True, "hora_fixo": "r-sal", "hora_valor": 78}))
        self.ir_mais("config", "integracoes")
        self.pg.locator("#salario-hora label[for='hr-valor']").click()
        self.assertEqual(self.js("document.activeElement.id"), "hr-valor")
        self.assertEqual(self.js("[...document.querySelectorAll('#salario-hora .hr-2 input, #hr-fixo')].map(i => i.labels.length)"), [1, 1, 1])

    def test_nas_janelas(self):
        self.abrir(base(bancos=DUAS, investimentos=[ACOES], beneficios=[MILHAS], lancamentos=[]))
        for w in (390, 320):
            with self.subTest(largura=w):
                self.largura(w)
                self.janela("T.abrirBanco('b-azul')")
                self.conferir("#folhas .conta-ed .nivel-c > .lbl", ["Nível da conta", "Próximo nível", "Investimento pedido"] * 2)
                self.clicar('#folhas [data-a="bc-aba"][data-i="0"][data-v="cartoes"]')
                self.conferir("#folhas .conta-ed .duo > div > .lbl", ["Fecha dia", "Vence dia", "Limite"])
                self.assertEqual(self.js("[...document.querySelectorAll('#folhas [data-fbc=\"fechamento\"], #folhas [data-fbc=\"vencimento\"]')].map(i => i.getAttribute('aria-label'))"), ["Fecha dia", "Vence dia"])
                self.fechar_tudo()
                self.janela("T.abrirInvestimento('i-ac')")
                self.conferir("#folhas .papel-2 > div > label", ["Código na bolsa", "Quantidade"])
                self.fechar_tudo()
                self.janela("T.abrirBeneficio('bn-voa')")
                self.conferir("#folhas .duo > div > :is(label, .lbl)", ["Saldo", "Nível", "Nível", "O que se junta", "Pede", "Você tem"])
                self.fechar_tudo()

    def test_o_icone_e_o_do_assunto(self):
        self.abrir(base())
        nomes = {"O que se junta": "plane", "Pede": "target", "Você tem": "check", "Nível do cartão": "card", "Nível da conta": "gift", "Próximo nível": "gift",
                 "Lançar todos em": "bank", "No CorrerIA": "chart-column", "Nível": "gift", "Fecha dia": "calendar", "Investimento pedido": "trend", "Nome": "edit"}
        self.assertEqual({n: self.js("T.iconeCampo(a)", n) for n in nomes}, nomes)


@unittest.skipUnless(sync_playwright, "precisa do playwright")
class TestNiveisDoBanco(_Telas):
    """O Editar banco passava de quatro telas de celular, quase todas de nomes de nível. Os níveis seguem em botões, direto na
    janela (o dono, na 1.188.0), e cada um fecha pelo título, como os outros campos."""

    def tearDown(self):
        self.js("(localStorage.removeItem('gerencia.campos'), T.CAMPOS_F = null, true)")

    def nivel(self, k, i=0):
        return f'#folhas .dobra-c[data-dobra="nivel:{i}:{k}"]'

    def aberto(self, k, i=0):
        return self.js("[...document.querySelectorAll(a + ' [data-a=\"bc-nivel\"]')].some(b => b.getClientRects().length > 0)", self.nivel(k, i))

    def test_no_editar_comeca_fechado_com_o_escolhido_ao_lado(self):
        self.abrir(base(bancos=DUAS))
        self.janela("T.abrirBanco('b-azul')")
        self.assertEqual([self.texto(self.nivel(k, i) + " > .lbl > .fl-val") for i in (0, 1) for k in ("nivel", "meta_nivel")], ["· Prime", "· Nenhum", "· Nenhum", "· Nenhum"])
        self.assertEqual([self.aberto(k, i) for i in (0, 1) for k in ("nivel", "meta_nivel")], [False] * 4)
        self.assertLess(self.js("document.querySelector('#folhas .folha-corpo').scrollHeight"), 2000, "com duas pessoas, passava de 3.400 px")
        self.clicar(self.nivel("nivel") + " > .lbl")
        self.assertEqual([self.aberto(k, i) for i in (0, 1) for k in ("nivel", "meta_nivel")], [True, False, False, False], "abre só o que foi tocado")
        self.assertEqual(self.textos(self.nivel("nivel") + " .chip.on"), ["Prime"])
        self.clicar(self.nivel("nivel") + ' [data-v="Black"]')
        self.assertTrue(self.aberto("nivel"), "escolher não fecha")
        self.clicar(self.nivel("nivel") + " > .lbl")
        self.assertEqual(self.texto(self.nivel("nivel") + " > .lbl > .fl-val"), "· Black")
        self.clicar('#folhas [data-a="bc-aba"][data-i="0"][data-v="cartoes"]')
        self.assertEqual((self.texto(self.nivel("cartao_nivel") + " > .lbl > .fl-val"), self.aberto("cartao_nivel")), ("· Gold", False))
        self.assertEqual(self.conta("#folhas .conta-ed select"), 0, "botões, nunca a caixa de seleção")
        self.clicar('[data-a="b-salvar"]:not([data-mais])')
        self.assertEqual(self.dados()["bancos"][0]["contas"][0]["nivel"], "Black")

    def test_o_aparelho_lembra_e_o_abrir_tudo_abre(self):
        self.abrir(base(bancos=DUAS))
        self.janela("T.abrirBanco('b-azul')")
        self.clicar(self.nivel("meta_nivel") + " > .lbl")
        self.fechar_tudo()
        self.janela("T.abrirBanco('b-azul')")
        self.assertEqual((self.aberto("meta_nivel"), self.aberto("nivel")), (True, False))
        self.clicar("#folhas .folha-cab .dobrar-tudo")
        self.clicar("#folhas .folha-cab .dobrar-tudo")
        self.assertEqual([self.aberto(k, i) for i in (0, 1) for k in ("nivel", "meta_nivel")], [True] * 4, "o Abrir tudo abre os níveis também")

    def test_o_abrir_tudo_abre_tambem_a_observacao(self):
        self.abrir(base(bancos=BANCOS))
        obs = "(e => [e.getAttribute('aria-expanded'), !!document.querySelector('#folhas .obs-txt')])(document.querySelector('#folhas .abre.ttl'))"
        for abre in ("T.abrirLancamento(null, { tipo: 'despesa' })", "T.abrirInvestimento(null)"):
            with self.subTest(janela=abre):
                self.janela(abre)
                self.assertEqual(self.js(obs), ["false", False])
                self.clicar("#folhas .folha-cab .dobrar-tudo")  # Fechar tudo
                self.clicar("#folhas .folha-cab .dobrar-tudo")  # Abrir tudo
                self.assertEqual(self.js(obs), ["true", True])
                self.assertEqual(self.js("[...document.querySelectorAll('#folhas .dobra-c.shut')].length"), 0)
                self.clicar("#folhas .folha-cab .dobrar-tudo")
                self.assertEqual(self.js(obs), ["false", False])
                self.clicar("#folhas .folha-cab .dobrar-tudo")
                self.fechar_tudo()

    def test_no_novo_banco_as_opcoes_ficam_a_vista(self):
        self.abrir(base(bancos=BANCOS))
        self.janela("T.abrirBanco(null)")
        self.assertEqual((self.aberto("nivel"), self.aberto("meta_nivel")), (True, True))


@unittest.skipUnless(sync_playwright, "precisa do playwright")
class TestEscolhaDaCor(_Telas):
    """A cor se escolhe do mesmo jeito em toda tela: as 12 etiquetas com o nome embaixo (nas janelas eram bolinhas sem nome)."""
    NOMES = ["Vermelho", "Coral", "Laranja", "Ouro", "Verde", "Menta", "Turquesa", "Azul", "Índigo", "Lilás", "Rosa", "Grafite"]

    def conferir(self, acao, marcada, colunas=4):
        sel = f'.tag-cores > .tsw[data-a="{acao}"]'
        self.assertEqual(self.textos(sel), self.NOMES)
        self.assertEqual((self.textos(sel + '[aria-checked="true"]'), self.textos(sel + ".on")), ([marcada], [marcada]))
        self.assertEqual(len({x[0] for x in self.caixas(sel)}), colunas, "as etiquetas por linha")
        self.assertEqual(self.js("(e => [e.getAttribute('role'), e.scrollWidth <= e.clientWidth])(document.querySelector(a).parentNode)", sel), ["radiogroup", True])

    def test_na_aparencia_na_categoria_e_no_banco(self):
        self.abrir(base(bancos=BANCOS, ajustes={"cor": "#B99BFF", "cor_dia": False}))
        self.ir_mais("config", "aparencia")
        self.conferir("cor", "Lilás")
        for w, colunas in ((390, 4), (320, 4), (1280, 6)):
            with self.subTest(largura=w):
                self.largura(w)
                self.janela("T.abrirCategoria(null)")
                self.clicar('#folhas [data-a="cat-cor"][data-v="#FFA23E"]')
                self.conferir("cat-cor", "Laranja", colunas)
                self.fechar_tudo()
                self.janela("T.abrirBanco('b-verde')")
                self.conferir("b-cor", self.js("T.CORES_APP.find(c => c[1] === T.corNaPaleta(T.FB.cor))[0]"), colunas)
                self.assertEqual(self.conta("#folhas .cores, #folhas .cor"), 0)
                self.fechar_tudo()

    def test_no_banco_novo_do_investimento(self):
        self.abrir(base(bancos=BANCOS))
        self.janela("T.abrirInvestimento(null)")
        self.clicar('#folhas [data-a="f-nb"]')
        self.clicar('#folhas [data-a="f-nbcor"][data-v="#3CCBDA"]')
        self.conferir("f-nbcor", "Turquesa")
        self.assertEqual(self.js("T.F.novoBanco.cor"), "#3CCBDA")


@unittest.skipUnless(sync_playwright, "precisa do playwright")
class TestVencimentoLonge(_Telas):
    """O vencimento de um investimento, a validade de um benefício e as milhas que vencem: 6 meses, 1 ano e 2 anos, no lugar de
    Hoje, Amanhã, Sábado e Próx. semana."""

    def test_os_atalhos(self):
        self.abrir(base(bancos=BANCOS, investimentos=[ACOES], beneficios=[MILHAS]))
        self.assertEqual(self.js("T.atalhosData('longe', new Date(2026, 10, 2))"), [["6 meses", "2027-05-02"], ["1 ano", "2027-11-02"], ["2 anos", "2028-11-02"]])
        self.assertEqual(self.js("T.atalhosData('longe', new Date(2026, 7, 31))"), [["6 meses", "2027-02-28"], ["1 ano", "2027-08-31"], ["2 anos", "2028-08-31"]], "no fim do mês, o último dia")
        self.assertEqual(self.js("T.atalhosData('longe', new Date(2028, 1, 29))"), [["6 meses", "2028-08-29"], ["1 ano", "2029-02-28"], ["2 anos", "2030-02-28"]], "em 29/02")
        for js, id in (("T.abrirInvestimento(null)", "f-venc"), ("T.abrirBeneficio(null)", "fben-validade"), ("T.abrirBeneficio('bn-voa')", "fben-venc-data")):
            with self.subTest(id):
                self.janela(js)
                self.assertEqual(self.textos(f'#folhas [data-dc="{id}"] .dc-ch .chip'), ["6 meses", "1 ano", "2 anos", "Outra data"])
                self.fechar_tudo()

    def test_um_toque_poe_o_vencimento(self):
        self.abrir(base(bancos=BANCOS))
        self.janela("T.abrirInvestimento(null)")
        self.clicar('#folhas [data-dc="f-venc"] .chip:has-text("2 anos")')
        self.assertEqual(self.js("T.F.vencimento"), "2028-11-02")
        self.assertEqual(self.textos('#folhas [data-dc="f-venc"] .dc-ch .chip.on'), ["2 anos"])

    def test_fechado_o_campo_diz_sem_data(self):
        self.abrir(base(bancos=BANCOS, beneficios=[MILHAS]))
        self.janela("T.abrirBeneficio('bn-voa')")
        ao_lado = lambda nome: self.js("(c => c.querySelector('.fl-val').textContent)([...document.querySelectorAll('#folhas .campo > .lbl')].find(l => l.textContent.trim().startsWith(a)))", nome)  # noqa: E731
        self.assertEqual({n: ao_lado(n) for n in ("Vencem em", "Do seu nível", "Para trocar", "Página do programa", "Milhas que vencem")},
                         {"Vencem em": "· Sem data", "Do seu nível": "· 2", "Para trocar": "· 1", "Página do programa": "· Nenhuma", "Milhas que vencem": "· Nenhuma"})


@unittest.skipUnless(sync_playwright, "precisa do playwright")
class TestComecar(_Telas):
    """Quem está começando: os botões do mesmo tamanho, o de cadastrar em laranja (como o Adicionar) e os outros de contorno."""

    def conferir(self, sel, nomes, empilhados):
        self.assertEqual(self.textos(sel), nomes)
        cs = self.caixas(sel)
        self.assertEqual(({c[2] for c in cs} == {cs[0][2]}, {c[3] for c in cs}), (True, {50}), f"a mesma largura e 50 px {cs}")
        self.assertEqual(len({c[0] for c in cs}) == 1, empilhados, cs)
        self.assertEqual(self.js("""(sel => { const m = document.createElement('i'); m.style.color = 'var(--nova, #c83c0a)'; document.body.append(m); const l = getComputedStyle(m).color; m.remove();
            return [...document.querySelectorAll(sel)].map(b => getComputedStyle(b).backgroundColor === l); })(a)""", sel), [True] + [False] * (len(nomes) - 1))
        self.assertFalse(self.js("document.documentElement.scrollWidth > innerWidth"))

    def test_primeira_vez_caixa_e_investimentos(self):
        self.abrir(base())
        for w in (320, 390, 1280):
            with self.subTest(largura=w):
                self.largura(w)
                self.em(tab="inicio")
                self.conferir(".comeco-acts > .btn", ["Cadastrar salário e gastos fixos", "Cadastrar investimento", "Ler fatura ou print com IA", "Importar backup"], w < 1000)
                self.em(tab="caixa")
                self.conferir("#app .vazio .btns > .btn", ["Despesa", "Recebimento", "Ler com IA"], w < 600)
                self.em(tab="investimentos")
                self.conferir("#app .vazio .btns > .btn", ["Cadastrar investimento", "Ler print com IA"], w < 600)


@unittest.skipUnless(sync_playwright, "precisa do playwright")
class TestBotoesQueCabem(_Telas):
    """Num celular de 320 px, um nome em duas linhas cabe nos 50 px do botão, e três escolhas que não cabem lado a lado ficam uma
    embaixo da outra, com a letra e o ícone de sempre."""

    def test_o_botao_de_duas_linhas_tem_50_px(self):
        self.largura(320)
        self.abrir(base(bancos=BANCOS, investimentos=[ACOES, dict(ACOES, id="i-b", nome="CDB", tipo="cdb")]))
        self.janela("T.abrirInvestimento('i-ac')")
        self.assertEqual([c[3] for c in self.caixas("#folhas .inv-acoes > .btn")], [50, 50])

    def test_as_escolhas_com_a_letra_de_sempre(self):
        self.largura(320)
        self.abrir(base(bancos=BANCOS, investimentos=[ACOES, dict(ACOES, id="i-b", nome="CDB", tipo="cdb")], beneficios=[MILHAS], ajustes={"ben_auto": True}))
        medir = """(sel) => (window.semCorte && window.semCorte.conferir(document), [...document.querySelectorAll(sel)].map(b => { const r = document.createRange(); r.selectNodeContents(b); const t = r.getBoundingClientRect(), e = b.getBoundingClientRect();
            return [getComputedStyle(b).fontSize, b.classList.contains('sc-sem-ic'), Math.min(t.left - e.left, e.right - t.right) >= 3]; }))"""
        self.janela("T.abrirBeneficio('bn-voa')")
        self.assertEqual(self.pg.evaluate(medir, '#folhas [data-k="prox_unidade"]'), [["14px", False, True]] * 2)
        self.fechar_tudo()
        self.janela("T.abrirTransferir('i-ac')")
        self.assertEqual(self.pg.evaluate(medir, '#folhas [data-a="tr-tudo"]'), [["14px", False, True]])
        self.fechar_tudo()
        self.ir_mais("config", "opcoes")
        self.assertEqual(self.pg.evaluate(medir, '#op-ben [data-a="ben-dias"]'), [["14px", False, True]] * 4)


if __name__ == "__main__":
    unittest.main()
