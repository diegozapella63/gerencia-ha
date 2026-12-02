"""Tela: os casos que a tela de todo dia não mostra, função por função (GERENCIA_TESTE entrega cada uma pelo nome): o
que vem do servidor sem um campo, de outra versão ou vazio, e o que a pessoa faz fora da ordem. Cada teste diz o que
a tela faz nesse caso. Dados inventados (Ana, Beto, Banco Azul, Nuvem Sol)."""
import unittest

from tests.tela_base import Tela, base, BANCOS

SEM_ANIMACAO = "*, *::before, *::after { transition: none !important; animation: none !important; }"


class Casos(Tela):
    @classmethod
    def setUpClass(cls):
        super().setUpClass()
        cls.pg.add_style_tag(content=SEM_ANIMACAO)
        cls.pg.set_default_timeout(5000)

    def html(self, expr, arg=None):
        """O HTML que a função devolve, como texto (sem as tags)."""
        return self.js(f"(h => {{ const d = document.createElement('div'); d.innerHTML = h; return d.textContent.replace(/\\s+/g, ' ').trim(); }})({expr})", arg)


# ---------------------------------------------------------------------------------------------------------------
class TestEmailComPouco(Casos):
    """As faturas por e-mail: a procura em cada estado, a linha de um e-mail sem os campos, o menu do ⋯ e as regras."""

    def setUp(self):
        self.abrir(base(bancos=BANCOS, recorrencias=[{"id": "r-nuvem", "tipo": "despesa", "descricao": "Nuvem Sol", "valor": 30, "dia": 5,
                                                      "categoria": "c-assinaturas", "inicio": "2026-01"}],
                        ajustes={"email": True, "email_remetentes": [{"de": "nuvemsol.com", "acao": "fixo", "fixo": "r-nuvem"}]}))

    def test_procurar_em_cada_estado(self):
        self.assertEqual(self.js("T.procurarEmail({})"), "", "sem conta que funciona: sem o botão")
        self.assertIsNone(self.js("T.regraEmail('a@b.com', [null, { de: '' }])"), "uma regra vazia não casa")
        ok = [{"ok": True}]
        self.assertEqual(self.html("T.procurarEmail(a)", {"contas": ok, "procura": {"rodando": True, "vistos": 3, "total": 30}}), "Procurando… 3 de 30")
        self.assertIn("Abre os 30 e-mails mais novos", self.html("T.procurarEmail(a)", {"contas": ok}))
        fim = lambda **p: self.html("T.procurarEmail(a)", {"contas": ok, "procura": {"fim": True, "vistos": 30, **p}})
        self.assertIn("A caixa caiu.", fim(erro="A caixa caiu."))
        self.assertIn("Achei 2 faturas nos 30", fim(achados=2))
        self.assertIn("o PDF que achei está em Recebidos", fim(pdfs=1))
        self.assertIn("os PDFs que achei estão em Recebidos", fim(pdfs=3))
        self.assertIn("Nenhum PDF nos 30", fim())

    def test_linha_de_um_email_sem_os_campos(self):
        t = self.html("T.linhaEmail(a)", {"id": "e1", "endereco": "cobranca@nuvemsol.com", "arquivo": "fatura.pdf", "estado": "ignorado"})
        self.assertIn("cobranca@nuvemsol.com", t, "sem o nome: o endereço")
        self.assertIn("fatura.pdf", t, "sem o assunto: o arquivo")
        self.assertIn("Nuvem Sol", t, "o fixo da regra do domínio")
        self.assertIn("Ler", t, "ignorado: dá para ler")
        t = self.html("T.linhaEmail(a)", {"id": "e2", "de": "Loja", "assunto": "Pedido", "recebido_em": "2026-10-30T08:00:00", "estado": "feito"})
        self.assertIn("Lançada", t)
        self.assertIn("30/10", t, "sem a data: a de quando chegou")
        self.assertIn('aria-label="Mais de Loja"', self.js("T.linhaEmail(a)", {"id": "e3", "de": "Loja", "estado": "feito"}))
        self.assertIn('aria-label="Mais de este e-mail"', self.js("T.linhaEmail(a)", {"id": "e4", "estado": "lendo"}))

    def test_menu_e_remetente_de_um_email_sem_os_campos(self):
        self.js("(T.S.emails = { itens: a }, true)", [
            {"id": "e1", "estado": "fora"},
            {"id": "e2", "endereco": "contato", "de": "contato", "estado": "erro"},
            {"id": "e3", "endereco": "cobranca@nuvemsol.com", "de": "cobranca@nuvemsol.com", "assunto": "Sua fatura", "arquivo": "", "data": "2026-10-07", "estado": "fora"}])
        self.js("T.abrirMenuEmail('nao-existe')")
        self.assertIsNone(self.folha(), "um e-mail que já saiu: nada abre")
        self.js("T.abrirMenuEmail('e1')")
        self.esperar()
        self.assertEqual(self.folha(), "E-mail", "sem nome nem endereço")
        t = self.folha_texto()
        self.assertNotIn("E-mails deste remetente", t, "sem o endereço, sem as regras")
        self.assertIn('download="fatura.pdf"', self.js("document.querySelector('#folhas .email-menu a').outerHTML"))
        self.js("T.abrirRemetente('e1')")  # sem o endereço: nada
        self.esperar()
        self.assertEqual(self.folha(), "E-mail")
        self.js("T.fecharFolha(true)")
        self.js("T.abrirRemetente('e2')")  # um endereço sem @: sem o domínio; o nome do fixo novo, o próprio endereço
        self.esperar()
        self.assertEqual(self.js("[T.FREM.dom, T.FREM.novoNome, T.FREM.dia, T.FREM.ym]"), ["", "Contato", 2, "2026-11"])
        self.assertEqual(self.conta('#folhas [data-a="frem-de"]'), 1, "só o endereço, sem o Todo o domínio")
        self.js("T.fecharFolha(true)")
        self.js("T.abrirRemetente('e3')")  # o nome igual ao endereço: o do domínio; a regra do domínio já escolhida
        self.esperar()
        self.assertEqual(self.js("[T.FREM.novoNome, T.FREM.de, T.FREM.acao, T.FREM.fixo, T.FREM.dia, T.FREM.ym]"),
                         ["Nuvemsol", "nuvemsol.com", "fixo", "r-nuvem", 7, "2026-10"])
        self.js("T.fecharFolha(true)")

    def test_salvar_o_remetente_sem_o_que_falta(self):
        self.js("(T.S.emails = { itens: a }, true)", [{"id": "e1", "endereco": "boleto@lojaazul.com", "de": "Loja Azul", "data": "x", "estado": "fora"}])
        self.js("T.abrirRemetente('e1')")
        self.esperar()
        self.js("(T.FREM.acao = 'fixo', T.FREM.fixo = '', T.salvarRemetente(), true)")
        self.assertIn("Escolha o fixo.", self.folha_texto())
        self.js("(T.FREM.fixo = 'novo', T.FREM.novoNome = '  ', T.salvarRemetente(), true)")
        self.assertIn("Escreva o nome do fixo.", self.folha_texto())
        self.assertIn("erro", self.js("document.querySelector('#frem-nome').className"), "o campo vazio em vermelho")
        # sem a categoria Assinaturas: a primeira de despesa; a data torta: o mês de agora
        self.js("(T.S.d.categorias = T.S.d.categorias.filter(c => c.id !== 'c-assinaturas'), T.FREM.novoNome = 'Loja Azul', T.FREM.ym = 'x', T.salvarRemetente(), true)")
        self.esperar()
        d = self.dados()
        novo = d["recorrencias"][-1]
        self.assertEqual((novo["descricao"], novo["inicio"]), ("Loja Azul", "2026-11"))
        self.assertEqual(novo["categoria"], next(c["id"] for c in d["categorias"] if c["tipo"] == "despesa"))
        self.assertIn({"de": "boleto@lojaazul.com", "acao": "fixo", "fixo": novo["id"]}, d["ajustes"]["email_remetentes"])
        self.js("T.abrirRemetente('e1')")
        self.esperar()
        self.js("(T.FREM.acao = '', T.salvarRemetente(), true)")  # Normal: a regra sai
        self.esperar()
        self.assertNotIn("boleto@lojaazul.com", [r["de"] for r in self.dados()["ajustes"]["email_remetentes"]])


# ---------------------------------------------------------------------------------------------------------------
class TestIASimuladaDaPrevia(Casos):
    """A IA de mentira da prévia (sem servidor): o que ela tira de um print das milhas, de uma página de benefícios e de
    uma linha com o próximo nível, linha por linha, como a do servidor."""

    def setUp(self):
        self.abrir(base(bancos=BANCOS))

    def test_milhas_linha_por_linha(self):
        r = self.js("T.simMilhas(a)", "\n".join([
            "", "Programa Voa Longe", "Saldo: 4.500 milhas", "Saldo sem número", "Nível: Ouro", "Milhas qualificáveis: 1.200",
            "300 milhas vencem em 15/03/2027", "500 milhas vencem logo", "Diamante: 40 trechos qualificáveis",
            "Cidade A – Cidade B: 9.000 milhas", "Cidade A – Cidade C: 3.000 milhas", "Resgate pelo app", "Troque no site",
            "Assento conforto", "Upgrade de cabine", "Uma linha qualquer"]))
        self.assertEqual(r["programa"], "Voa Longe")
        self.assertEqual((r["saldo"], r["nivel"], r["qualificaveis"]), (4500, "Ouro", 1200))
        self.assertEqual(r["vencem"], [{"qtd": 300, "data": "2027-03-15"}], "sem a data, o lote não entra")
        self.assertEqual((r["proximo"]["nivel"], r["proximo"]["pede"], r["proximo"]["unidade"]), ("Diamante", 40, "trechos"))
        self.assertEqual([x["milhas"] for x in r["resgates"]], [3000, 9000], "os resgates do mais barato para o mais caro")
        self.assertEqual(r["como"], ["Resgate pelo app", "Troque no site"])
        self.assertEqual([x["nome"] for x in r["vantagens"]], ["Assento conforto", "Upgrade de cabine"])
        self.assertEqual(self.js("T.simMilhas(null)"), {}, "nada: nada")

    def test_proximo_nivel_e_oportunidades(self):
        self.assertIsNone(self.js("T.simProximo('Próximo nível: Ouro')"), "sem o valor, nada")
        self.assertEqual(self.js("T.simProximo(a)", "Nada aqui\nPróximo nível: Black, a partir de R$ 1.500"),
                         {"nivel": "Black", "valor": 1500, "trecho": "Próximo nível: Black, a partir de R$ 1.500"})
        m = self.js("T.simMetas(a)", "\n".join([
            "Anuidade grátis com R$ 50 mil investidos", "Sala VIP gastando R$ 5 mil por mês", "Cashback em dobro gastando R$ 2.000 por ano",
            "Plano Família por R$ 39,90", "com R$ 10 aplicados", "Próximo nível: Ouro, a partir de R$ 250 mil investidos", "Sem valor investido"]))
        self.assertEqual([(x["tipo"], x["valor"], x["ganha"], x.get("periodo"), x.get("plano")) for x in m], [
            ("investido", 50000, "Sem anuidade", None, None),
            ("gasto", 5000, "Sala VIP", "mes", None),
            ("gasto", 2000, "Cashback em dobro", "ano", None),
            ("plano", 39.9, "Plano Família", "mes", "Plano Família"),
            ("investido", 10, "Benefício", None, None)])
        lida = lambda x: self.js("T.subMetaLida(a)", x)
        self.assertEqual(lida({"tipo": "investido"}), "Investindo R$ 0")
        self.assertIn("por ano no cartão", lida({"tipo": "gasto", "valor": 3000, "periodo": "ano"}))
        self.assertEqual(lida({"tipo": "plano", "valor": 34.99}), "Outro plano por R$ 34,99 por mês")
        self.assertTrue(lida({"tipo": "plano", "plano": "2 TB"}).startswith("Plano 2 TB por R$ 0,00"))

    def test_beneficios_linha_por_linha(self):
        b = self.js("T.simBeneficios(a)", "\n".join([
            "Sala VIP ilimitada", "4 acessos à sala VIP por ano, com 2 acompanhantes", "R$ 50 de saldo por mês", "US$ 20 em créditos ao ano",
            "Seguro celular", "Seguro viagem", "Cashback de 1%", "Frete grátis", "Anuidade de R$ 30", "Algo que não é nada",
            "Próximo nível: Ouro, a partir de R$ 250 mil investidos", "Anuidade grátis com R$ 50 mil investidos"]))
        self.assertEqual([(x["nome"], x["tipo"], x.get("total"), x.get("moeda"), x["renova"], x.get("obs")) for x in b], [
            ("Sala VIP", "vantagem", None, None, "nunca", None),
            ("Sala VIP", "contagem", 4, None, "ano", "com 2 acompanhantes"),
            ("Saldo", "saldo", 50, "BRL", "mes", None),
            ("Créditos de uso", "saldo", 20, "USD", "ano", None),
            ("Seguro", "vantagem", None, None, "nunca", None),
            ("Seguro viagem", "vantagem", None, None, "nunca", None),
            ("Cashback", "vantagem", None, None, "nunca", None),
            ("Frete grátis", "vantagem", None, None, "nunca", None)])


# ---------------------------------------------------------------------------------------------------------------
COLAR = """([tipo, nome, ev]) => { const dt = new DataTransfer(); if (tipo) dt.items.add(new File(['x'], nome, { type: tipo })); else dt.setData('text/plain', 'oi');
  const e = ev === 'paste' ? new ClipboardEvent('paste', { clipboardData: dt, bubbles: true, cancelable: true })
    : new DragEvent(ev, { dataTransfer: dt, bubbles: true, cancelable: true });
  document.body.dispatchEvent(e); return e.defaultPrevented; }"""


class TestColarESoltar(Casos):
    """Colar (Ctrl+V) e soltar uma imagem ou um PDF: só com a IA ligada e com uma janela que lê; um arquivo que não é
    imagem nem PDF fica de fora."""

    def setUp(self):
        self.abrir(base(bancos=BANCOS))

    def evento(self, ev, tipo="image/png", nome="print.png"):
        r = self.js(f"({COLAR})(a)", [tipo, nome, ev])
        self.esperar()
        return r

    def test_colar_e_soltar(self):
        self.assertFalse(self.evento("paste", None), "um texto: o colar de sempre")
        self.assertFalse(self.evento("paste"), "sem janela aberta: nada")
        self.assertFalse(self.evento("drop"), "soltar sem janela: nada")
        self.js("(T.abrirLancamento(null, { tipo: 'despesa' }), true)")
        self.esperar()
        self.assertFalse(self.evento("paste", "text/csv", "planilha.csv"), "um arquivo que não é imagem nem PDF")
        self.assertTrue(self.evento("dragover"), "por cima da Nova despesa: dá para soltar")
        self.assertFalse(self.evento("drop", "text/csv", "planilha.csv"))
        self.assertTrue(self.evento("paste"), "colar uma imagem na Nova despesa: abre a leitura com ela")
        self.assertEqual(self.js("T.IAS && T.IAS.etapa"), "entrada")
        self.assertTrue(self.evento("paste", "application/pdf", "fatura.pdf"), "com a leitura aberta: troca o arquivo")
        self.assertTrue(self.evento("drop"), "soltar com a leitura aberta")
        self.js("(T.fecharFolha(true), T.abrirInvestimento(null), true)")
        self.esperar()
        self.assertTrue(self.evento("drop"), "soltar no Novo investimento: a leitura dos investimentos")
        self.js("T.fecharFolha(true)")
        self.js("(T.S.d.ajustes.ia = false, true)")
        self.assertFalse(self.evento("paste"), "sem a IA: nada")
        self.js("(T.S.d.ajustes.ia = true, true)")


# ---------------------------------------------------------------------------------------------------------------
TOCAR = """([a, ds]) => { const b = document.createElement('button'); b.dataset.a = a; Object.assign(b.dataset, ds || {});
  const d = document.createElement('div'); d.hidden = true; d.appendChild(b); document.body.appendChild(d); b.click(); d.remove(); return true; }"""


class TestToquesDiretos(Casos):
    """Os botões tocados direto (como o teclado faz, ou um botão que ficou na tela depois de a janela fechar): cada um
    com o estado que a tela de todo dia não deixa, sem erro na página."""

    def setUp(self):
        self.abrir(base(bancos=BANCOS, lancamentos=[{"id": "l1", "tipo": "despesa", "descricao": "Feira", "valor": 10, "data": "2026-11-01",
                                                      "categoria": "c-mercado", "pago": True}],
                        ajustes={"email_de": ["lojaazul.com"], "email_remetentes": [{"de": "nuvemsol.com", "acao": "nunca"}]}))

    def tocar(self, a, **ds):
        self.js(f"({TOCAR})(a)", [a, ds])
        self.esperar()

    def test_sem_janela_aberta(self):
        for a in ("bler-prox", "fmil-lote-rm", "fben-uso-rm", "ch-enviar", "ch-sug", "ch-rapidas", "ch-ed-abrir", "ch-ed-tirar", "ch-ed-por",
                  "ch-ed-dobra", "ch-ed-padrao", "ch-ed-pronto", "ch-menu", "ch-anexo-rm", "ch-nova"):
            self.tocar(a, v="0")  # sem a janela de cada um: nada
        self.assertIsNone(self.folha())
        self.tocar("cx-sel", v="2026-11")
        self.assertEqual(self.js("T.S.ui.cxSel"), "2026-11")
        self.tocar("cx-sel", v="2026-11")
        self.assertIsNone(self.js("T.S.ui.cxSel"), "o mesmo de novo: fecha")
        self.tocar("cx-ir")
        self.assertEqual(self.js("[T.S.ui.tab, T.S.ui.cxFiltro]"), ["caixa", "tudo"])
        self.js("(T.S.lsel = new Set(), T.S.lselPodem = ['l1'], true)")
        self.tocar("lsel-todos")
        self.assertEqual(self.js("[...T.S.lsel]"), ["l1"])
        self.tocar("lsel-todos")
        self.assertEqual(self.js("[...T.S.lsel]"), [], "todos marcados: desmarca")
        self.js("(T.S.lsel = null, T.render(), true)")
        self.tocar("pessoa-f")
        self.assertIsNone(self.js("T.S.ui.pessoa"))
        self.tocar("dica-fora", v="Nuvem Sol")
        self.assertIn("Nuvem Sol", self.dados()["ajustes"]["dicas_fora"])
        self.tocar("aviso-pessoa", k="email_para", v="person.ana")
        self.tocar("aviso-pessoa", k="outro", v="person.beto")
        aj = self.dados()["ajustes"]
        self.assertEqual((aj["email_para"], aj["dicas_para"]), (["person.ana"], ["person.beto"]), "uma chave que não há: a das dicas")
        self.tocar("email-de-rm", v="lojaazul.com")
        self.tocar("email-regra-rm", v="nuvemsol.com")
        aj = self.dados()["ajustes"]
        self.assertEqual((aj["email_de"], aj["email_remetentes"]), ([], []))
        self.tocar("mais-aba", v="dados")
        self.assertEqual(self.js("T.S.ui.maisAba"), "dados")

    def test_ia_desligada_e_relatorio(self):
        self.js("(T.S.d.ajustes.ia = false, true)")
        for a in ("ia", "ia-saldos"):
            self.tocar(a, v="caixa")
            self.assertIn("A IA está desligada", self.aviso())
        self.tocar("ia-de", v="caixa", ini="texto")
        self.assertIsNone(self.folha(), "sem a IA: nada abre")
        self.js("(T.S.d.ajustes.ia = true, true)")
        self.tocar("relatorio")
        self.assertEqual(self.js("T.S.ui.maisTela"), "relatorio")
        self.tocar("rel-quem", v="meu")
        self.tocar("rel-det")
        self.assertEqual(self.js("[T.REL.quem, T.REL.detalhar]"), ["meu", True])
        self.tocar("rel-det")

    def test_nova_despesa_e_categoria_nova(self):
        self.tocar("fixo-novo")
        self.assertEqual(self.js("[T.LF.tipo, T.LF.repete]"), ["despesa", "mensal"])
        self.tocar("lf-conta", v="k-verde")
        self.assertEqual(self.js("[T.LF.conta, T.LF.cartao]"), ["k-verde", False], "uma conta sem cartão: sem o cartão")
        self.tocar("lf-cat-nova")
        self.assertTrue(self.js("!!T.LF.novaCat"))
        self.tocar("lf-cat-cor", v="#e5484d")
        self.tocar("lf-cat-ok")
        self.assertEqual(self.aviso(), "Dê um nome para a categoria.")
        self.js("(T.LF.novaCat.nome = ' Pet ', true)")
        self.tocar("lf-cat-ok")
        self.assertEqual(self.js("[T.LF.catsNovas.at(-1).nome, T.LF.catsNovas.at(-1).cor, T.LF.categoria === T.LF.catsNovas.at(-1).id]"), ["Pet", "#e5484d", True])
        self.tocar("lf-cat-nova")
        self.tocar("lf-cat-nova")  # de novo: fecha
        self.assertIsNone(self.js("T.LF.novaCat"))
        self.js("T.fecharFolha(true)")

    def test_novo_investimento(self):
        self.js("(T.abrirInvestimento(null), true)")
        self.esperar()
        self.tocar("f-banco", v="b-azul", conta="k-ana")
        self.assertEqual(self.js("[T.F.banco, T.F.conta]"), ["b-azul", "k-ana"])
        self.tocar("f-banco", v="b-verde")
        self.assertEqual(self.js("T.F.conta"), "", "sem a conta: nenhuma")
        self.js("(T.F.fotos = ['a.jpg', 'b.jpg'], true)")
        self.tocar("f-foto-rm", v="a.jpg")
        self.assertEqual(self.js("T.F.fotos"), ["b.jpg"])
        self.tocar("f-nb")
        self.assertTrue(self.js("!!T.F.novoBanco"))
        self.tocar("f-nb")
        self.assertIsNone(self.js("T.F.novoBanco"))
        self.js("T.fecharFolha(true)")


class TestToquesDiretos2(TestToquesDiretos):
    """Mais botões tocados direto: a leitura por IA já no meio, o banco, o índice e as verificações."""

    test_sem_janela_aberta = test_ia_desligada_e_relatorio = test_nova_despesa_e_categoria_nova = test_novo_investimento = None

    def test_revisao_da_leitura_por_ia(self):
        self.js("""(T.IAS = { etapa: 'revisao', conta: '', cartao: true, futuras: false, itens: [{ tipo: 'despesa', conta: '' }, { tipo: 'receita', conta: '' }],
            invs: [{ nome: 'CDB', marcado: true }], edit: { k: 0, r: { valor: 0, nome: ' ', banco: '' } } }, true)""")
        self.tocar("iac-conta", v="k-verde")  # sem cartão: nenhuma no cartão
        self.assertEqual(self.js("[T.IAS.cartao, T.IAS.itens.map(i => [i.conta, i.noCartao])]"), [False, [["k-verde", False], ["k-verde", False]]])
        self.js("(T.IAS.cartao = true, true)")
        self.tocar("iac-conta", v="k-ana")
        self.assertEqual(self.js("T.IAS.itens.map(i => i.noCartao)"), [True, False], "a despesa no cartão; o recebimento, não")
        self.tocar("iac-futuras")
        self.tocar("ia-marca-inv", i="0")
        self.assertEqual(self.js("[T.IAS.futuras, T.IAS.invs[0].marcado]"), [True, False])
        self.tocar("iae-liq", v="diaria")
        self.tocar("iae-ok")
        self.assertEqual(self.aviso(), "Coloque o valor.")
        self.js("(T.IAS.edit.r.valor = 50, true)")
        self.tocar("iae-ok")  # sem nome nem banco: «Investimento»; a taxa vazia, zero
        self.assertEqual(self.js("[T.IAS.invs[0].nome, T.IAS.invs[0].taxa, T.IAS.invs[0].liquidez, T.IAS.etapa, T.IAS.edit]"),
                         ["Investimento", 0, "diaria", "revisao", None])
        self.js("(T.IAS.edit = { k: 0, r: { valor: 5, nome: '', banco: 'Banco Azul', taxa: '1,5' } }, true)")
        self.tocar("iae-ok")
        self.assertEqual(self.js("[T.IAS.invs[0].nome, T.IAS.invs[0].taxa]"), ["Banco Azul", 1.5])
        self.js("(T.IAS.edit = { k: 0, r: {} }, true)")
        self.tocar("iae-voltar")
        self.assertIsNone(self.js("T.IAS.edit"))
        self.js("(T.IAS = null, true)")

    def test_banco_investimento_e_indice(self):
        self.js("(T.abrirBanco('b-azul'), true)")
        self.esperar()
        self.tocar("bc-global-adic", i="0")  # sem dizer qual: o do crédito
        self.assertTrue(self.js("T.FB.contas[0].credito_global_adicional"))
        self.tocar("bc-adic-add", i="0")
        self.tocar("bc-adic-add", i="0")
        self.assertEqual(self.js("T.FB.contas[0].adicionais.length"), 2)
        self.js("T.fecharFolha(true)")
        self.js("(T.abrirInvestimento(null), true)")
        self.esperar()
        self.js("(T.F.valor = 100, delete T.F.categoria_bem, true)")
        self.tocar("f-dividir", v="1")
        self.assertEqual(self.js("T.F.partes"), {"outros": 100}, "sem a categoria do bem: Outros")
        self.js("(T.F.partes = null, T.F.valor = 0, true)")
        self.tocar("f-dividir", v="1")
        self.assertEqual(self.js("T.F.partes"), {})
        self.tocar("f-dividir")
        for idx, taxa in (("selic_mais", 0), ("cdi_pct", 100), ("ipca_mais", "")):
            self.tocar("f-idx", v=idx)
            self.assertEqual(self.js("T.F.taxa"), taxa, idx)
        self.tocar("f-duplicar")
        self.assertEqual(self.js("[T.F.nome, T.F.duplicando]"), ["", True], "sem nome: a cópia sem nome")
        self.js("T.fecharFolha(true)")
        self.js("(document.body.appendChild(Object.assign(document.createElement('input'), { id: 'i-v', value: 'x' })), true)")
        self.tocar("i-salvar", v="cdi")
        self.assertEqual(self.aviso(), "Valor inválido")
        self.js("document.getElementById('i-v').remove()")

    def test_verificar_memoria_e_busca(self):
        self.tocar("voz-verificar")
        self.tocar("ia-verificar")
        self.tocar("indices-auto")
        self.tocar("mem-add")  # sem o campo: vazio
        self.tocar("mem-del", v="nao-existe")
        self.js("(T.BUSCA.config = 'cor', T.BUSCA.mem = 'café', true)")
        self.tocar("busca-x", v="config")
        self.tocar("busca-x", v="mem")
        self.assertEqual(self.js("[T.BUSCA.config, T.BUSCA.mem]"), [None, None])
        self.pg.wait_for_timeout(300)


if __name__ == "__main__":
    unittest.main()
