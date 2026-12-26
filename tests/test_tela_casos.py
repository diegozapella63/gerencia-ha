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

    def espera_aviso(self, msg, nota=None):
        """Espera o aviso chegar (a resposta do servidor é uma promessa) e confere."""
        try:
            self.pg.wait_for_function("m => { const e = document.getElementById('toast'); return !!e && e.classList.contains('on') && (e.querySelector('.toast-t') || e).textContent === m; }",
                                      arg=msg, timeout=3000)
        except Exception:
            pass
        self.assertEqual(self.aviso(), msg, nota)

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
        self.assertIn("por ano no crédito", lida({"tipo": "gasto", "valor": 3000, "periodo": "ano"}))
        self.assertIn("por mês no débito e no crédito", lida({"tipo": "gasto", "valor": 3000, "cartoes": ["debito", "credito"]}))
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

    def test_1_142_colar_no_novo_beneficio(self):
        """1.142.0: colar ou soltar uma imagem no Novo benefício (ou na Nova oportunidade, ou nas milhas) abre a leitura
        dos benefícios com ela, por cima da janela."""
        self.js("(T.abrirBeneficio(null), true)")
        self.esperar()
        self.assertEqual(self.js("document.querySelectorAll('#folhas .folha').length"), 1)
        self.assertTrue(self.evento("paste"))
        self.assertEqual(self.js("[T.BLER.so, T.BLER.foco, T.BLER.form]"), ["arquivo", "", True])
        self.assertEqual(self.folha(), "Escolher fotos ou PDF")
        self.assertTrue(self.evento("drop", "application/pdf", "extrato.pdf"), "com a leitura aberta: troca o arquivo")
        self.pg.wait_for_function("() => (window.GERENCIA_TESTE.BLER.arquivo || {}).nome === 'extrato.pdf'")
        self.js("T.fecharFolha(true)")
        self.js("(T.abrirMeta(null), true)")
        self.esperar()
        self.assertTrue(self.evento("drop"))
        self.assertEqual(self.js("[T.BLER.so, T.BLER.foco]"), ["arquivo", "metas"])
        self.js("T.fecharFolha(true)")
        self.js("(T.abrirBeneficio(null), T.FBEN.tipo = 'milhas', T.pintarFolha(), true)")
        self.esperar()
        self.assertTrue(self.evento("paste"))
        self.assertEqual(self.js("[T.BLER.so, T.BLER.foco]"), ["arquivo", "milhas"])
        self.js("T.fecharFolha(true)")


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
        self.assertEqual(self.js("T.S.ui.cxSel"), "despesa:2026-11", "1.156.0: o tipo do cartão na frente (gastos ou recebimentos)")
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
        self.tocar("rel-det")
        self.assertIs(self.js("T.REL.detalhar"), True)
        self.tocar("rel-det")
        self.assertIs(self.js("T.REL.detalhar"), False)

    def test_nova_despesa_e_categoria_nova(self):
        self.tocar("fixo-novo")
        self.assertEqual(self.js("[T.LF.tipo, T.LF.repete]"), ["despesa", "mensal"])
        self.tocar("lf-conta", v="k-verde")
        self.assertEqual(self.js("[T.LF.conta, T.LF.cartao]"), ["k-verde", False], "uma conta sem cartão: sem o cartão")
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


class TestSalvarComPouco(Casos):
    """O Salvar de cada janela com o que a tela de todo dia quase não manda: os bens divididos, o papel da bolsa, o banco
    novo, a leitura dos benefícios trocando os de antes e o lançamento com os descontos e o vínculo."""

    def setUp(self):
        self.abrir(base(
            bancos=BANCOS,
            recorrencias=[{"id": "r-sal", "tipo": "receita", "descricao": "Salário", "valor": 3000, "dia": 5, "categoria": "", "conta": "k-verde", "inicio": "2026-01"}],
            beneficios=[{"id": "bn-1", "nome": "Sala VIP", "origem": "conta:k-ana", "tipo": "contagem", "total": 2, "renova": "ano", "desde": "2026-01-01",
                         "usos": [{"id": "u1", "data": "2026-02-01", "qtd": 1}]},
                        {"id": "bn-m", "nome": "Voa Mais", "tipo": "milhas", "origem": "conta:k-ana", "pessoa": "Ana", "saldo": 100, "usos": []}],
            metas=[{"id": "mt-1", "origem": "conta:k-ana", "tipo": "investido", "valor": 1000, "ganha": "Sala VIP"}]))

    def salvar_inv(self, campos, outro=False):
        self.js("(T.abrirInvestimento(null), true)")
        self.esperar()
        self.js(f"(Object.assign(T.F, a), T.salvarInvestimento({'true' if outro else ''}), true)", campos)
        self.esperar()

    def test_investimento_de_cada_jeito(self):
        self.salvar_inv({"tipo": "bens", "dividir": True, "partes": {"eletronicos": 300, "moveis": 0}, "nome": ""})
        inv = self.dados()["investimentos"][-1]
        self.assertEqual((inv["valor"], inv["categoria_bem"], len(inv["partes"]), inv["banco"]), (300, "eletronicos", 1, ""), "uma parte só: a categoria dela")
        self.salvar_inv({"tipo": "acoes", "ticker": "??", "valor": 0, "titular": "terceiros", "terceiro": " "})
        self.assertEqual(self.aviso(), "Falta preencher 3 campos")
        self.assertEqual(self.js("T.F.erros.ticker"), "O código é como PETR4 ou MXRF11.")
        self.js("(Object.assign(T.F, { ticker: 'PETR4', qtd: '' }), T.salvarInvestimento(), true)")
        self.assertEqual(self.js("T.F.erros.ticker"), "Coloque a quantidade.")
        self.js("(Object.assign(T.F, { qtd: '10', titular: 'terceiros', terceiro: ' Beto ', original: { ticker: 'petr4', cotacao: { preco: 30, em: '2026-11-01' } } }), T.salvarInvestimento(), true)")
        self.esperar()
        inv = self.dados()["investimentos"][-1]
        self.assertEqual((inv["ticker"], inv["qtd"], inv["cotacao"]["preco"], inv["terceiro"]), ("PETR4", 10, 30, "Beto"), "o mesmo papel: a cotação de antes fica")
        self.salvar_inv({"tipo": "cdb", "valor": 500, "nome": "", "banco": "b-sol",
                         "bancosNovos": [{"id": "b-sol", "nome": "Banco Sol", "cor": "#e5484d"}, {"id": "b-nada", "nome": "Nada", "cor": ""}]}, outro=True)
        self.assertEqual(self.aviso(), "Adicionado. Pode adicionar o próximo.")
        self.assertEqual(self.js("[T.F.banco, T.F.tipo]"), ["b-sol", "cdb"], "o próximo já com o banco e o tipo")
        d = self.dados()
        self.assertEqual(d["investimentos"][-1]["nome"], "CDB Banco Sol", "sem nome: o tipo e o banco")
        self.assertEqual([b["id"] for b in d["bancos"]].count("b-sol"), 1)
        self.assertNotIn("b-nada", [b["id"] for b in d["bancos"]], "o banco novo que ninguém usa não fica")
        self.js("T.fecharFolha(true)")

    def ler(self, bler):
        self.js("(T.BLER = a, T.salvarLerBeneficios(), true)", bler)
        self.esperar()
        return self.aviso()

    def test_leitura_dos_beneficios_troca_os_de_antes(self):
        self.js("(T.abrirBanco('b-azul'), true)")
        self.esperar()
        msg = self.ler({"troca": True, "origem": "conta:k-ana",
                        "itens": [{"on": True, "nome": "Sala vip", "tipo": "contagem", "total": "4", "renova": "ano", "obs": "no aeroporto", "descricao": "Acesso",
                                   "url": "https://bancoazul.example/vip"},
                                  {"on": True, "nome": "Seguro viagem", "tipo": "vantagem", "url": "http://sem-https"},
                                  {"on": True, "nome": "Crédito", "tipo": "saldo", "total": 50, "moeda": "USD", "renova": "mes"},
                                  {"on": False, "nome": "Fora", "tipo": "vantagem"}],
                        "metas": [{"on": True, "tipo": "gasto", "valor": "3000", "ganha": "Pontos em dobro", "periodo": "ano", "trecho": "gaste 3 mil"},
                                  {"on": True, "tipo": "plano", "valor": 10, "ganha": "Mais pontos", "plano": "Black"},
                                  {"on": True, "tipo": "investido", "valor": 5, "ganha": "Isenção"}],
                        "proximo": {"on": True, "nivel": "Ouro", "valor": "5000"}})
        self.assertEqual(msg, "3 benefícios e 3 oportunidades cadastrados, no lugar dos 2 de antes; próximo nível: Ouro")
        d = self.dados()
        bs = {b["nome"]: b for b in d["beneficios"]}
        self.assertEqual((bs["Sala vip"]["id"], len(bs["Sala vip"]["usos"]), bs["Sala vip"]["desde"]), ("bn-1", 1, "2026-01-01"), "o mesmo nome: os usos de antes")
        self.assertNotIn("url", bs["Seguro viagem"], "só https")
        self.assertEqual((bs["Seguro viagem"]["renova"], bs["Crédito"]["moeda"]), ("nunca", "USD"))
        self.assertIn("Voa Mais", bs, "as milhas ficam")
        ms = {m["tipo"]: m for m in d["metas"]}
        self.assertEqual(len(d["metas"]), 3, "a oportunidade de antes saiu")
        self.assertEqual((ms["gasto"]["periodo"], ms["plano"]["periodo"], ms["plano"]["plano"], "periodo" in ms["investido"]), ("ano", "mes", "Black", False))
        conta = d["bancos"][0]["contas"][0]
        self.assertEqual((conta["meta_nivel"], conta["meta_valor"]), ("Ouro", 5000))

    def test_leitura_dos_beneficios_cada_mensagem(self):
        um = lambda **x: dict({"on": True, "tipo": "investido", "valor": 1, "ganha": "G"}, **x)
        self.assertEqual(self.ler({"origem": "", "itens": [], "metas": [um()], "proximo": None}), "Oportunidade cadastrada")
        self.assertEqual(self.ler({"origem": "", "itens": [], "metas": [um(), um(tipo="gasto")], "proximo": None}), "2 oportunidades cadastradas")
        self.assertEqual(self.ler({"origem": "", "itens": [{"on": True, "nome": "B", "tipo": "vantagem"}], "metas": [], "proximo": None}), "Benefício cadastrado")
        self.assertEqual(self.ler({"origem": "conta:k-beto", "itens": [], "metas": [], "proximo": {"on": True, "nivel": "Prata"}}), "Próximo nível: Prata")
        self.assertEqual(self.dados()["bancos"][0]["contas"][1]["meta_valor"], 0)
        antes = self.dados()
        self.ler({"origem": "fixo:r-sal", "itens": [], "metas": [], "proximo": {"on": True, "nivel": "X"}})
        self.assertEqual(self.dados(), antes, "um fixo não tem nível: nada")
        msg = self.ler({"troca": True, "origem": "conta:k-ana", "itens": [], "metas": [um()], "proximo": None})
        self.assertEqual(msg, "Oportunidade cadastrada, no lugar dos 2 de antes")
        msg = self.ler({"troca": True, "origem": "conta:k-ana", "itens": [{"on": True, "nome": "B", "tipo": "vantagem"}], "metas": [], "proximo": None})
        self.assertEqual(msg, "Benefício cadastrado, no lugar do de antes")

    def lanc(self, campos, alcance="", outro=False):
        self.js("(T.abrirLancamento(null, { tipo: a.tipo || 'despesa' }), true)", campos)
        self.esperar()
        self.js(f"(Object.assign(T.LF, a), T.salvarLanc('{alcance}', {'true' if outro else 'false'}), true)", campos)
        self.esperar()

    def test_lancamento_com_descontos_ligados_e_vinculo(self):
        self.lanc({"valor": 10, "data": "xx"})
        self.assertEqual(self.js("T.LF.erros.valor"), "Data inválida.")
        self.js("T.fecharFolha(true)")
        self.lanc({"tipo": "receita", "valor": 1000, "descricao": "", "categoria": "", "data": "2026-11-02", "pago": True, "conta": "k-verde",
                   "descontos": [{"id": "x1", "descricao": "", "modo": "pct", "valor": 0.1, "base": "nada"}, {"id": "x2", "modo": "fixo", "valor": 0}],
                   "ligadosNovos": [{"sel": True, "valor": 20, "descricao": "Plano de saúde", "categoria": "c-saude"}, {"sel": False, "valor": 5, "descricao": "Fora"},
                                    {"sel": True, "valor": 0, "descricao": "Zero"}]})
        d = self.dados()
        rec = next(l for l in d["lancamentos"] if l["tipo"] == "receita")
        self.assertEqual((rec["descricao"], rec["descontos"][0]["descricao"], rec["descontos"][0]["base"]), ("Recebimento", "Desconto", ""))
        lig = [l for l in d["lancamentos"] if l["tipo"] == "despesa"]
        self.assertEqual([(l["descricao"], l["valor"], l["conta"], l["pago"]) for l in lig], [("Plano de saúde", 20, "k-verde", True)])
        self.lanc({"tipo": "receita", "valor": 2000, "descricao": "Bônus", "data": "2026-11-03", "repete": "mensal",
                   "descontos": [{"id": "x3", "descricao": "INSS", "modo": "fixo", "valor": 100}]}, outro=True)
        self.assertEqual(self.aviso(), "Fixo cadastrado: aparece todo mês")
        self.assertEqual(self.js("[T.LF.id, T.LF.valor, T.LF.repete]"), [None, 0, "nao"], "o próximo começa limpo")
        self.js("T.fecharFolha(true)")
        r = next(r for r in self.dados()["recorrencias"] if r["descricao"] == "Bônus")
        self.assertEqual(r["descontos"][0]["descricao"], "INSS")
        self.lanc({"valor": 50, "descricao": "Seguro", "data": "2026-11-05", "repete": "anual", "vinculo": "r-sal", "conta": "k-ana", "cartao": True})
        r = next(r for r in self.dados()["recorrencias"] if r["descricao"] == "Seguro")
        self.assertEqual((r["vinculo"], r["conta"], r["cartao"], r["freq"]), ("r-sal", "k-verde", False, "anual"), "com o vínculo: a conta do recebimento")
        rid = r["id"]
        self.js("(T.abrirLancamento(a), true)", f"v:{rid}:2026-11")
        self.esperar()
        self.js("(Object.assign(T.LF, { valor: 60, descricao: 'Seguro novo' }), T.salvarLanc('todos'), true)")
        self.esperar()
        r = next(r for r in self.dados()["recorrencias"] if r["id"] == rid)
        self.assertEqual((r["valor"], r["vinculo"], "descontos" in r), (60, "r-sal", False), "de agora em diante: o vínculo fica, sem descontos")


class TestLuzReciboEPrevia(Casos):
    """A Conta de luz em cada estado, o recibo lido (e o que não dá para ler), os descontos ligados a um recebimento e a
    prévia sem servidor nos casos de borda."""

    def setUp(self):
        self.abrir(base(bancos=BANCOS))

    def test_conta_de_luz_em_cada_estado(self):
        card = lambda: self.html("T.cardEnergia()")
        self.js("(T.S.energia = null, true)")
        self.assertIn("Carregando…", card())
        self.js("(T.S.energia = { disponivel: false }, true)")
        self.assertIn("Só dentro do Home Assistant.", card())
        self.js("""(T.S.energia = { disponivel: true, ligado: false, fixos: [{ id: 'r1', nome: 'Luz' }], fixo: '', medidores: [], sensor: '', preco: 0.95, extra: 20,
            onde: '', tarifa: { distribuidora: 'Luz Sol', bandeira: 'verde', como: 'com impostos', fonte: 'https://luzsol.example' },
            ultimo: { dia: 10, atual: 50, kwh: 52.3, projetado: 150, kwh_projetado: 156, pago: true }, erro: 'O medidor sumiu.' },
            T.S.enRasc = { preco: '1,1', onde: 'Vila Azul' }, true)""")
        t = card()
        for s in ("Nenhum medidor no Home Assistant", "Luz Sol · bandeira verde · com impostos", "já está pago", "O medidor sumiu.", "52,3 kWh", "Buscar o preço com IA"):
            self.assertIn(s, t)
        self.assertNotIn("Atualizar agora", t, "desligado: sem o Atualizar")
        h = self.js("T.cardEnergia()")
        self.assertIn('value="1,1"', h, "o que está sendo escrito fica")
        self.assertIn('value="Vila Azul"', h)
        self.assertIn('value="20"', h, "sem rascunho: o guardado")
        self.js("""(T.S.energia = { disponivel: true, ligado: true, medidores: [{ id: 'sensor.luz', nome: 'Luz da casa' }], sensor: 'sensor.luz', preco: 0, extra: 0,
            tarifa: { como: 'só a tarifa' }, ultimo: null }, T.S.enRasc = null, T.S.enBuscando = true, true)""")
        t = card()
        self.assertIn("Buscando…", t)
        self.assertIn("só a tarifa. Confira com a sua conta.", t, "sem a distribuidora nem a fonte")
        self.assertIn("Atualizar agora", t)
        self.js("(T.S.d.ajustes.ia = false, true)")
        self.assertIn("Da conta de luz: o total dividido pelos kWh.", card(), "sem a IA: como achar o preço")
        self.js("(T.S.energia = undefined, T.S.enBuscando = false, T.S.d.ajustes.ia = true, true)")

    def test_descontos_ligados_ao_recebimento(self):
        d = self.js("""(() => {
            const d = { recorrencias: [
                { id: 'r-igual', tipo: 'despesa', descricao: 'Plano', valor: 20, vinculo: 'r-sal' },
                { id: 'r-pulado', tipo: 'despesa', descricao: 'Odonto', valor: 10, vinculo: 'r-sal', conta: 'k-ana' },
                { id: 'r-sem', tipo: 'despesa', descricao: 'Vale', valor: 5, vinculo: 'r-sal', conta: 'k-ana' }],
              lancamentos: [{ id: 'm1', recorrencia: 'r-pulado', competencia: '2026-11', valor: 10, pulado: true }] };
            T.criarLigados(d, { ligadosNovos: [
                { sel: true, valor: 20, descricao: 'plano' }, { sel: true, valor: 12, descricao: 'Odonto' }, { sel: true, valor: 6, descricao: 'Vale' },
                { sel: true, valor: 3, descricao: 'Seguro', categoria: 'c-saude' }, { sel: false, valor: 9, descricao: 'Fora' }] },
              'r-sal', { data: '2026-11', pago: true, conta: '' });
            return d; })()""")
        m1 = d["lancamentos"][0]
        self.assertEqual((m1["valor"], "pulado" in m1, m1["pago"]), (12, False, True), "apagado só deste mês: volta")
        vale = next(l for l in d["lancamentos"] if l.get("recorrencia") == "r-sem")
        self.assertEqual((vale["valor"], vale["conta"], vale["competencia"]), (6, "k-ana", "2026-11"), "sem a conta do recebimento: a do fixo")
        novo = d["recorrencias"][-1]
        self.assertEqual((novo["descricao"], novo["dia"], novo["inicio"], novo["vinculo"]), ("Seguro", 1, "2026-11", "r-sal"), "a data sem o dia: dia 1")
        self.assertEqual(len(d["recorrencias"]), 4)
        self.assertEqual(len(d["lancamentos"]), 2, "o igual não muda nada")

    def recibo(self, arquivo, resposta):
        self.js("""(([arq, resp]) => {
            T.escolherArquivo = () => Promise.resolve(arq && new File(['%PDF-1.4'], arq[0], { type: arq[1] }));
            T.api.iaLer = async () => { if (resp === 'erro') throw new Error('Sem rede.'); return resp; };
            return true; })(a)""", [arquivo, resposta])
        self.js("T.lerRecibo()")
        self.esperar()
        return self.aviso()

    def test_recibo_que_nao_da_para_ler(self):
        self.js("(T.abrirLancamento(null, { tipo: 'receita' }), true)")
        self.esperar()
        self.assertIsNone(self.recibo(None, {}), "nada escolhido: nada")
        self.assertEqual(self.recibo(["nota.txt", "text/plain"], {}), "Envie o recibo em PDF ou imagem.")
        self.assertEqual(self.recibo(["recibo.pdf", "application/pdf"], {}), "A IA não achou o valor bruto nesse arquivo.")
        self.assertEqual(self.recibo(["recibo.pdf", "application/pdf"], {"holerite": {"total_creditos": 0, "creditos": []}}), "A IA não achou o valor bruto nesse arquivo.")
        self.assertEqual(self.recibo(["recibo.pdf", "application/pdf"], "erro"), "Não consegui ler o recibo. Sem rede.")
        self.assertEqual(self.recibo(["RECIBO.PDF", ""], {"holerite": {"creditos": [{"descricao": "Salário", "valor": 3000}], "debitos": [{"descricao": "INSS", "valor": 300, "tipo": "imposto"}, {"descricao": "Plano", "valor": 90, "tipo": "saude"}], "data": "2026-11-05"}}),
                         "Recibo lido. Confira antes de salvar.")
        self.assertEqual(self.js("[T.LF.lendoRecibo, T.LF.valor, T.LF.data, T.LF.descontos.length, T.LF.ligadosNovos[0].categoria]"), [False, 3000, "2026-11-05", 1, "c-saude"])
        self.js("T.fecharFolha(true)")

    def test_previa_nos_casos_de_borda(self):
        self.assertEqual(self.js("T.api.senhaNova('Banco Azul', ' ').then(() => 'ok', e => e.message)"), "Digite a senha.")
        r = self.js("T.api.senhaNova('Banco Azul', '12')")
        self.assertEqual(r["senhas"][-1]["fim"], "••••", "senha curta: nada do fim")
        r = self.js("T.api.senhaApagar(a)", r["senhas"][-1]["id"])
        self.assertEqual(r["senhas"], [])
        m = self.js("T.api.milhasLer({ texto: 'voamais.example.com' })")
        self.assertEqual(m["url"], "https://voamais.example.com", "o endereço sem o https: com ele")
        m = self.js("T.api.milhasLer({ anexos: [{ b64: '' }] })")
        self.assertNotIn("url", m)
        r = self.js("T.api.chatEnviar({ texto: 'oi', anexos: [{ b64: '' }] })")
        self.assertTrue(r)


class TestBeneficiosComPouco(Casos):
    """Os benefícios e as milhas: explicar, salvar e usar com o que falta, o que sobra e o que vem torto."""

    def setUp(self):
        self.abrir(base(bancos=BANCOS, beneficios=[
            {"id": "bn-vip", "nome": "Sala VIP", "origem": "conta:k-ana", "tipo": "contagem", "total": 2, "renova": "ano", "desde": "2026-01-01", "usos": []},
            {"id": "bn-cred", "nome": "Crédito", "origem": "", "tipo": "saldo", "total": 50, "moeda": "USD", "renova": "nunca", "desde": "2026-01-01", "usos": []},
            {"id": "bn-m", "nome": "Voa Mais", "tipo": "milhas", "origem": "conta:k-ana", "pessoa": "Ana", "saldo": 1000, "saldo_em": "2026-10-01",
             "usos": [{"id": "u1", "data": "2026-10-10", "qtd": 100}, {"id": "u0", "data": "2026-09-01", "qtd": 5}]}]))

    def explicar(self, fben, resposta):
        self.js("""(([f, r]) => { T.FBEN = f; T.api.beneficiosExplicar = async () => { if (r === 'erro') throw new Error('A IA não respondeu.'); return r; };
            return true; })(a)""", [fben, resposta])
        self.js("T.explicarBeneficio()")
        self.esperar()
        return self.aviso()

    def test_explicar(self):
        self.js("(T.FBEN = null, T.explicarBeneficio(), true)")
        self.assertIsNone(self.aviso(), "sem a janela: nada")
        self.assertIsNone(self.explicar({"nome": "X", "explicando": True}, {}), "já explicando: nada")
        self.assertEqual(self.explicar({"nome": " "}, {}), "Dê um nome ao benefício.")
        self.assertEqual(self.explicar({"nome": "Sala VIP", "descricao": "antes"}, {"descricao": "", "url": "https://bancoazul.example"}), "Explicado, com o site. Confira e salve.")
        self.assertEqual(self.js("[T.FBEN.descricao, T.FBEN.url, T.FBEN.explicando]"), ["antes", "https://bancoazul.example", False], "sem a descrição: a de antes")
        self.assertEqual(self.explicar({"nome": "Sala VIP"}, {"descricao": "Acesso"}), "Explicado. Confira e salve.")
        self.explicar({"nome": "Sala VIP"}, "erro")
        self.assertEqual(self.js("[T.FBEN.erroIA, T.FBEN.explicando]"), ["A IA não respondeu.", False], "o erro fica escrito embaixo do botão")

    def salvar(self, fben):
        self.js("(T.FBEN = a, T.salvarBeneficio(), true)", fben)
        self.esperar()
        return self.aviso()

    def test_salvar_beneficio(self):
        self.assertEqual(self.salvar({"nome": " ", "tipo": "vantagem"}), "Dê um nome ao benefício.")
        self.assertEqual(self.salvar({"nome": "Vale", "tipo": "saldo", "total": ""}), "Diga o valor.")
        self.assertEqual(self.salvar({"nome": "Vale", "tipo": "contagem", "total": "0"}), "Diga quantos.")
        self.assertEqual(self.salvar({"nome": "Vale", "tipo": "vantagem", "url": "http://vale.example"}), "Use o endereço do site, começando com https://")
        self.assertEqual(self.salvar({"nome": "Vale", "tipo": "saldo", "total": "27,50", "moeda": "EUR", "renova": "mes", "validade": "2026-12-31", "obs": " no app ",
                                      "descricao": " Crédito da loja ", "url": "https://vale.example", "usos": []}), "Benefício cadastrado")
        b = self.dados()["beneficios"][-1]
        self.assertEqual((b["total"], b["moeda"], b["validade"], b["obs"], b["descricao"], b["url"]), (27.5, "BRL", "2026-12-31", "no app", "Crédito da loja", "https://vale.example"))
        self.assertEqual(self.salvar({"id": "bn-vip", "nome": "Sala VIP", "tipo": "vantagem", "renova": "ano"}), "Benefício salvo")
        b = next(x for x in self.dados()["beneficios"] if x["id"] == "bn-vip")
        self.assertEqual((b["renova"], "total" in b, b["usos"]), ("nunca", False, []), "vantagem: não renova nem conta")

    def test_salvar_milhas(self):
        self.assertEqual(self.salvar({"tipo": "milhas", "nome": ""}), "Diga o programa.")
        self.assertEqual(self.salvar({"tipo": "milhas", "nome": "Voa Sol", "saldo": "2.000", "saldo_antes": "2.000", "saldo_em": "2026-01-01", "pessoa": " Beto ",
                                      "nivel": " ", "obs": "cartão", "url": "http://voasol.example", "prox_nivel": "Ouro", "prox_pede": "10", "prox_tem": "",
                                      "prox_unidade": "trechos", "venc_qtd": "100", "venc_data": "2027-05-01", "vencem_mais": [{"qtd": 5, "data": "2027-01-01"}],
                                      "vantagens": [{"nome": "Bagagem"}], "resgates": [], "como": ["Pelo site"]}), "Benefício cadastrado")
        b = self.dados()["beneficios"][-1]
        self.assertEqual((b["saldo"], b["saldo_em"], b["pessoa"], "nivel" in b, b["url"]), (2000, "2026-01-01", "Beto", False, "http://voasol.example"), "o mesmo saldo: a data de antes")
        self.assertEqual(b["proximo"], {"nivel": "Ouro", "pede": 10, "tem": 0, "unidade": "trechos"})
        self.assertEqual([v["data"] for v in b["vencem"]], ["2027-01-01", "2027-05-01"], "os lotes pela data")
        self.assertEqual((b["vantagens"], "resgates" in b, b["como"]), ([{"nome": "Bagagem"}], False, ["Pelo site"]))
        self.assertEqual(self.salvar({"id": "bn-m", "tipo": "milhas", "nome": "Voa Mais", "saldo": "900", "saldo_antes": "1000", "saldo_em": "2026-10-01",
                                      "url": "nada", "prox_nivel": "Ouro", "prox_pede": "0"}), "Benefício salvo")
        b = next(x for x in self.dados()["beneficios"] if x["id"] == "bn-m")
        self.assertEqual((b["saldo_em"], "url" in b, "proximo" in b, "vencem" in b), ("2026-11-02", False, False, False), "o saldo mudou: hoje")

    def test_usar(self):
        self.js("T.usarBeneficio('nada')")
        self.assertIsNone(self.folha())
        self.js("T.usarBeneficio('bn-vip')")
        self.esperar()
        self.assertEqual(self.aviso(), "Sala VIP: restam 1")
        self.js("T.usarBeneficio('bn-cred')")
        self.esperar()
        self.assertEqual(self.folha(), "Quanto usou de Crédito?")
        self.assertIn("US$", self.folha_texto())
        self.js("T.fecharFolha(true)")
        self.js("T.usarBeneficio('bn-m')")
        self.esperar()
        self.assertEqual(self.folha(), "Quantas milhas resgatou de Voa Mais · Ana?")
        self.js("T.fecharFolha(true)")

    def test_janela_das_milhas_com_tudo(self):
        self.js("T.abrirBeneficio('bn-m')")
        self.esperar()
        self.js("""(Object.assign(T.FBEN, { vencem_mais: [{ qtd: 50, data: '2027-02-01' }], prox_nivel: 'Ouro', prox_pede: '5000', prox_tem: '6000', prox_unidade: 'milhas',
            erro: 'saldo' }), T.pintarFolha(), true)""")
        t = self.folha_texto()
        self.assertIn("Já dá para o Ouro.", t)
        self.assertIn("Resgates depois do saldo", t, "o resgate de depois do saldo aparece; o de antes, não")
        self.assertEqual(self.conta('#folhas [data-a="fmil-lote-rm"]'), 1)
        self.js("(Object.assign(T.FBEN, { prox_tem: '1000', prox_unidade: 'trechos', usos: [] }), T.pintarFolha(), true)")
        self.assertIn("Faltam 4.000 trechos qualificáveis", self.folha_texto())
        self.js("T.fecharFolha(true)")


class TestOportunidadesComPouco(Casos):
    """As oportunidades e as promoções em cada estado: o aviso no celular sem a pessoa, o Tesouro sem as taxas ou de
    outro dia, as páginas dos bancos, as linhas com e sem os seus investimentos e as promoções sem os campos."""

    def setUp(self):
        bancos = [dict(BANCOS[0], ofertas="https://bancoazul.example/ofertas",
                       contas=[dict(BANCOS[0]["contas"][0], meta_nivel="Ouro", meta_valor=50000)] + BANCOS[0]["contas"][1:])] + BANCOS[1:]
        self.abrir(base(bancos=bancos, investimentos=[
            {"id": "i1", "nome": "CDB Azul", "tipo": "cdb", "banco": "b-azul", "conta": "k-ana", "valor": 1000, "data_valor": "2026-11-01",
             "indexador": "cdi_pct", "taxa": 100, "liquidez": "diaria", "titular": "meu"},
            {"id": "i2", "nome": "CDB Verde", "tipo": "cdb", "banco": "b-verde", "conta": "k-verde", "valor": 1000, "data_valor": "2026-11-01",
             "indexador": "cdi_pct", "taxa": 110, "liquidez": "diaria", "titular": "meu"}],
            ajustes={"op_aviso": True, "op_dias": 3, "op_hora": "10:15"}))

    def test_aviso_no_celular_sem_a_pessoa(self):
        for pessoas, porque in ((None, None), ({"pessoas": []}, "Sua conta não está ligada a uma pessoa no Home Assistant"), ({"pessoas": [{"eu": True}]}, "Nenhum celular ligado a você"),
                                ({"pessoas": [{"eu": True, "celular": True}]}, None)):
            self.js("(T.S.avisoPessoas = a, true)", pessoas)
            h = self.js("T.opcoesOport()")
            self.assertIn("a cada 3 dias", h)
            self.assertIn('value="10:15" selected', h, "um horário fora da meia hora entra na lista")
            if porque:
                self.assertIn(f'<p class="nota op-porque">{porque}', h, "1.171.0: o porquê numa nota embaixo, não no title")
            else:
                self.assertNotIn('op-porque', h)
            self.assertNotIn('title="', h.split('op-testar')[1].split('>')[0])
        self.js("(T.S.d.ajustes.op_dias = 1, true)")
        self.assertIn("As oportunidades que passam, no horário.", self.html("T.opcoesOport()"))

    def card(self, oport):
        self.js("(T.S.oport = a, true)", oport)
        return self.html("T.cardOportunidades()")

    def test_tesouro_e_paginas_em_cada_estado(self):
        self.assertIn("Buscando as taxas do Tesouro Direto…", self.card(None))
        self.assertIn("O Tesouro caiu. Taxas de 30/10/2026.", self.card({"tesouro": {"erro": "O Tesouro caiu.", "dia": "2026-10-30"}}))
        self.assertIn("Buscando as taxas do Tesouro Direto…", self.card({"conferindo": True, "tesouro": {}}))
        self.assertIn("Conferindo…", self.card({"conferindo": True, "tesouro": {}}))
        self.assertIn("Ainda sem as taxas do Tesouro Direto.", self.card({"tesouro": {}}))
        em = "2026-11-02T09:30:00-03:00"
        self.assertIn("Tesouro Direto: taxas de 30/10/2026.", self.card({"tesouro": {"em": em, "dia": "2026-10-30"}}))
        t = self.card({"tesouro": {"em": em, "dia": "2026-11-02"}, "paginas": [{"url": "https://bancoazul.example/ofertas", "status": "ok", "ofertas": 1}]})
        self.assertIn("Tesouro Direto: taxas de hoje, às 09:30.", t)
        self.assertIn("Banco Azul (1 oferta)", t)
        self.assertIn("Sem página de ofertas: Banco Verde", t)
        t = self.card({"conferindo": True, "tesouro": {"em": em}, "paginas": []})
        self.assertIn("Banco Azul (lendo…)", t, "sem a leitura ainda, conferindo: lendo")
        t = self.card({"tesouro": {"em": em}, "paginas": [{"url": "https://bancoazul.example/ofertas", "status": "estranho"}]})
        self.assertIn("Banco Azul ()", t, "um estado que não há: nada")
        self.js("(T.S.d.ajustes.ia = false, true)")
        self.assertNotIn("Ofertas dos seus bancos", self.card({"tesouro": {"em": em}, "ofertas": [{"nome": "Oferta"}]}))
        self.js("(T.S.d.ajustes.ia = true, T.S.d.bancos = [], true)")
        self.assertIn("As ofertas vêm dos seus bancos", self.card({"tesouro": {"em": em}}))

    def test_linhas_com_e_sem_os_seus(self):
        linha = lambda x: self.html("T.linhaOport(a)", x)
        t = linha({"nome": "LCI Azul", "origem": "pagina", "emissor": "Banco Azul", "fonte": "bancoazul.example", "indexador": "cdi_pct", "taxa": 95,
                   "isento": True, "liquidez": "diaria", "condicao": "mínimo R$ 1 mil", "vencimento": "2028-01-01"})
        for s in ("LCI Azul", "bancoazul.example · vence 01/01/2028 · liquidez diária · mínimo R$ 1 mil", "como CDB de", "para o Ouro no Banco Azul"):
            self.assertIn(s, t)
        t = linha({"nome": "Tesouro Selic", "origem": "tesouro", "indexador": "selic_mais", "taxa": 0.1})
        self.assertIn("Tesouro Direto", t)
        self.assertIn("a menos que o seu melhor", t)
        self.assertIn("a mais que o seu melhor", linha({"nome": "Tesouro Selic", "origem": "tesouro", "indexador": "selic_mais", "taxa": 2}))
        for taxa in (90, 105, 130):
            self.assertIn("CDB", linha({"nome": "CDB", "origem": "pagina", "emissor": "Banco Nenhum", "fonte": "x", "indexador": "cdi_pct", "taxa": taxa}))
        self.js("(T.S.d.investimentos = T.S.d.investimentos.slice(0, 1), true)")
        for taxa in (90, 130):
            self.assertIn("CDB", linha({"nome": "CDB", "origem": "pagina", "fonte": "x", "indexador": "cdi_pct", "taxa": taxa}))
        self.js("(T.S.d.investimentos = [], true)")
        self.assertIn("IPCA", linha({"nome": "IPCA", "origem": "tesouro", "indexador": "ipca_mais", "taxa": 7, "isento": True}))

    def promos(self, p):
        self.js("(T.S.promos = a, true)", p)
        return self.html("T.blocoPromos()")

    def test_promocoes_em_cada_estado(self):
        self.assertEqual(self.promos(None), "")
        self.assertEqual(self.promos({"ligado": False}), "")
        t = self.promos({"ligado": True, "conferindo": True})
        self.assertIn("Conferindo as páginas oficiais…", t)
        self.assertNotIn("Conferir agora", t)
        self.assertIn("Ainda não conferidas.", self.promos({"ligado": True}))
        t = self.promos({"ligado": True, "atualizado": "2026-10-30T12:00:00-03:00", "aparelhos": [], "fora": ["Videogame"],
                         "servicos": [{"status": "ok"}, {"status": "erro", "nome": "Cine Lua", "url": "https://example.com/cine"}, {"status": "pendente"}],
                         "promocoes": [{"nome": "Cine Lua", "url": "https://example.com/cine", "preco": 9.9, "paga": 5, "busca": True, "visto": "2026-01-01"},
                                       {"nome": "Som Azul", "url": "https://example.com/som", "preco": 4.9, "meses": 1, "normal": 19.9, "visto": "2026-11-01"}]})
        for s in ("1 assinatura conferida em 30/10", "você paga R$ 5,00 · pela busca da IA", "por 1 mês", "de R$ 19,90", "Sem como conferir", "nova"):
            self.assertIn(s, t)
        self.assertNotIn("Fora dos seus aparelhos", t)
        self.assertNotIn("Nos seus aparelhos", t)


class TestChatComPouco(Casos):
    """A Conversa: as respostas da prévia, o envio que falha ou chega tarde e as ações propostas (pagar, lançar,
    aplicar) quando a conta já saiu, a fatura já foi paga ou parece repetido."""

    def setUp(self):
        self.abrir(base(
            bancos=BANCOS,
            lancamentos=[{"id": "l-luz", "tipo": "despesa", "descricao": "Luz", "valor": 100, "data": "2026-11-10", "categoria": "c-casa", "pago": False},
                         {"id": "l-bico", "tipo": "receita", "descricao": "Bico", "valor": 200, "data": "2026-11-08", "categoria": "", "pago": False},
                         {"id": "l-loja", "tipo": "despesa", "descricao": "Loja", "valor": 50, "data": "2026-11-01", "categoria": "", "conta": "k-ana", "cartao": True, "pago": False}],
            investimentos=[{"id": "i1", "nome": "CDB Azul", "tipo": "cdb", "banco": "b-azul", "valor": 1000, "data_valor": "2026-11-01", "indexador": "cdi_pct",
                            "taxa": 100, "liquidez": "diaria", "titular": "meu"},
                           {"id": "i2", "nome": "CDB Verde", "tipo": "cdb", "banco": "b-verde", "valor": 500, "data_valor": "2026-11-01", "indexador": "cdi_pct",
                            "taxa": 100, "liquidez": "diaria", "titular": "meu"}]))

    def test_respostas_da_previa(self):
        r = lambda t, n=0: self.js("T.chatDemo(a[0], a[1])", [t, n])
        self.assertIn("Li o arquivo", r("oi", 1)["texto"])
        self.assertEqual(r("paguei a luz 90")["acoes"]["pagar"][0]["valor"], 90)
        self.assertEqual(r("paguei a luz")["acoes"]["pagar"][0]["valor"], 100, "sem o valor: o da conta")
        self.assertEqual(r("apliquei 2 mil no cdb azul")["acoes"]["investimentos"][0]["aporte"], 2000)
        x = r("gastei 30 no mercado no cartao")["acoes"]["lancamentos"][0]
        self.assertEqual((x["descricao"], x["categoria"], x["cartao"]), ("Mercado", "c-mercado", True))
        self.assertEqual(r("comprei 15")["acoes"]["lancamentos"][0]["descricao"], "Gasto")
        self.assertIn("O saldo do caixa hoje é", r("qual o saldo")["texto"])
        self.assertIn("- Luz: R$ 100,00", r("o que vence")["texto"])
        self.assertIn("Na prévia eu respondo só exemplos", r("bom dia")["texto"])
        self.js("T.persistir(d => d.lancamentos.forEach(l => { l.pago = true; }))")
        self.esperar()
        self.assertEqual(r("as contas")["texto"], "Não tem conta a pagar nos próximos dias.")

    def test_envio_que_falha_ou_chega_tarde(self):
        self.js("(T.CH = null, T.enviarChat('oi'), true)")
        self.js("""(T.CH = { msgs: [], anexos: [{ nome: 'a.jpg', dataUrl: 'data:,' }], texto: '' },
            T.api.chatEnviar = async () => { throw new Error(''); }, true)""")
        self.js("T.enviarChat('')")
        self.esperar()
        self.assertEqual(self.js("[T.CH.erro, T.CH.anexos.length, T.CH.msgs.length, T.CH.enviando]"), ["Não consegui falar com a IA.", 1, 0, False],
                         "deu errado: o anexo volta")
        self.js("(T.api.chatEnviar = async c => { window.__corpo = c; return {}; }, true)")
        self.js("T.enviarChat('oi', true)")
        self.esperar()
        # 1.132.0 (o dono: "se eu coloco uma foto mesmo assim puder mandar um áudio junto?"): o falado leva o anexo junto
        self.assertEqual(self.js("[T.CH.msgs, T.CH.anexos.length, window.__corpo.fala, window.__corpo.anexos.length]"), [[], 0, True, 1],
                         "falando: o anexo vai junto")
        self.js("(T.api.chatEnviar = async () => { T.CH = { msgs: [], anexos: [] }; return { mensagens: [{ id: 'x' }] }; }, true)")
        self.js("T.enviarChat('oi')")
        self.esperar()
        self.assertEqual(self.js("T.CH.msgs"), [], "outra conversa: a resposta não entra nela")
        self.js("(T.api.chatEnviar = async () => { T.CH = { msgs: [], anexos: [] }; throw new Error('x'); }, true)")
        self.js("T.enviarChat('oi')")
        self.esperar()
        self.assertIsNone(self.js("T.CH.erro"))
        self.js("(T.CH = null, true)")

    def conversa(self, acoes):
        self.js("(T.CH = { msgs: [{ id: 'm1', acoes: a, estado: {} }] }, T.api.chatAcao = async () => ({ mensagens: null }), true)", acoes)

    def confirmar(self, chave):
        self.js("T.confirmarAcaoChat('m1', a)", chave)
        self.esperar()
        return self.aviso()

    def test_pagar_pelo_chat(self):
        fat = self.js("T.faturasDe(T.lancamentosEntre('2026-10', '2027-01')).find(f => f.itens.some(l => l.id === 'l-loja')).k")
        self.conversa({"pagar": [{"id": "l-luz", "valor": 0}, {"id": "l-bico", "valor": 150}, {"id": "nada"}, {"id": "f:k-beto|2026-12-05"}, {"id": "f:" + fat}]})
        self.assertIsNone(self.js("T.acaoChat('nada', 'pagar')"))
        self.assertIsNone(self.js("T.acaoChat('m1', 'outra')"))
        self.assertIsNone(self.js("T.acaoChat('m1', 'pagar.9')"))
        self.assertEqual(self.confirmar("pagar.0"), "Pagamento confirmado")
        self.assertEqual(self.js("T.CH.msgs[0].estado"), {"pagar.0": "feito"})
        self.assertIsNone(self.js("T.acaoChat('m1', 'pagar.0')"), "já feito: nada")
        self.assertEqual(self.confirmar("pagar.1"), "Recebimento confirmado")
        self.assertEqual(self.confirmar("pagar.2"), "Essa conta não está mais em aberto.")
        self.assertEqual(self.confirmar("pagar.3"), "Essa fatura não está mais em aberto.")
        # 1.200.0 (GE-R42): o Editar da fatura abre o Pagar fatura, com o total do banco para conferir; o Confirmar paga direto
        self.js("T.editarAcaoChat('m1', 'pagar.4')")
        self.esperar()
        self.assertEqual(self.js("document.querySelector('.folha-titulo, .folha h2').textContent.trim()"), "Pagar fatura")
        self.js("T.fecharFolha(true)")
        self.assertEqual(self.confirmar("pagar.4"), "Fatura paga")
        self.assertTrue(next(l for l in self.dados()["lancamentos"] if l["id"] == "l-loja")["pago"])
        self.js("T.editarAcaoChat('nada', 'pagar')")

    def test_lancar_e_aplicar_pelo_chat(self):
        it = lambda **x: dict({"tipo": "despesa", "valor": 10, "data": "2026-11-02", "categoria": "", "situacao": "feito", "parcela_atual": 0, "parcelas_total": 0,
                               "banco": "", "cartao": False, "confianca": "alta"}, **x)
        inv = lambda i, **x: dict({"existente": i, "nome": "", "banco": "", "tipo": "cdb", "valor": 0, "aporte": 0, "indexador": "cdi_pct", "taxa": 100,
                                   "vencimento": "", "liquidez": "diaria", "dono": "", "confianca": "alta"}, **x)
        self.conversa({"lancamentos": [it(descricao="Feira"), it(descricao="Pão", valor=5)],
                       "investimentos": [inv("i1", aporte=100)],
                       "um": [it(descricao="Luz", valor=100, data="2026-11-10")],
                       "dois": [inv("i1", valor=1200), inv("i2", valor=600)],
                       "tres": [inv("i2", valor=700)]})
        self.assertEqual(self.confirmar("lancamentos"), "2 lançamentos lançados")
        self.assertEqual(self.confirmar("investimentos"), "Aporte aplicado")
        self.js("T.CH.msgs[0].acoes.lancamentos = T.CH.msgs[0].acoes.um")
        self.js("T.confirmarAcaoChat('m1', 'lancamentos.0')")
        self.esperar()
        self.assertIsNotNone(self.folha(), "parece repetido: abre a conferência")
        self.js("T.fecharFolha(true)")
        self.js("(T.CH.msgs[0].acoes.investimentos = T.CH.msgs[0].acoes.dois, T.CH.msgs[0].estado = {}, true)")
        self.assertEqual(self.confirmar("investimentos"), "Investimentos atualizados")
        self.js("(T.CH.msgs[0].acoes.investimentos = T.CH.msgs[0].acoes.tres, T.CH.msgs[0].estado = {}, true)")
        self.assertEqual(self.confirmar("investimentos"), "Investimento atualizado")
        self.js("(T.CH.msgs[0].estado = {}, true)")
        self.js("T.editarAcaoChat('m1', 'investimentos')")
        self.esperar()
        self.assertIsNotNone(self.folha())
        self.js("T.fecharFolha(true)")
        self.js("(T.CH = null, true)")


class TestServidorRecusa(TestToquesDiretos):
    """Os botões que falam com o servidor quando ele recusa (ou responde com um erro): o aviso diz o motivo e a
    tela continua de pé."""

    test_sem_janela_aberta = test_ia_desligada_e_relatorio = test_nova_despesa_e_categoria_nova = test_novo_investimento = None

    def setUp(self):
        super().setUp()
        self.js("(window.__apiAntes = window.__apiAntes || Object.assign({}, T.api), true)")

    def tearDown(self):
        self.js("(Object.assign(T.api, window.__apiAntes), true)")

    def recusar(self, *nomes):
        self.js("(a.forEach(k => { T.api[k] = async () => { throw new Error('O servidor caiu.'); }; }), true)", list(nomes))

    def test_cada_botao_com_o_servidor_fora(self):
        self.recusar("oportTestar", "senhaApagar", "vozStatus", "iaStatus", "indices", "backup", "restaurar", "restaurarBackup", "cotacoesMudar", "energiaMudar")
        for a, v, msg in (("op-testar", "", "O servidor caiu."), ("senha-apagar", "s1", "O servidor caiu."), ("ia-verificar", "", "O servidor caiu."),
                          ("indices-auto", "", "O servidor caiu."), ("backup", "", "Não consegui criar o backup. O servidor caiu."),
                          ("cot-salvar", "", "O servidor caiu."), ("en-atualizar", "", "O servidor caiu.")):
            self.tocar(a, v=v)
            self.espera_aviso(msg, a)
        self.tocar("voz-verificar")
        self.pg.wait_for_function("() => !!window.GERENCIA_TESTE.S.voz")
        self.assertEqual(self.js("T.S.voz"), {"pronta": False, "fora": True, "motivo": "O servidor caiu."})
        self.js("(T.S.energia = { disponivel: true, ligado: true }, true)")
        self.tocar("en-ligar")
        self.espera_aviso("O servidor caiu.", "en-ligar")
        self.js("(T.S.energia = null, true)")
        self.tocar("en-buscar")
        self.pg.wait_for_function("() => !window.GERENCIA_TESTE.S.enBuscando")
        self.assertFalse(self.js("T.S.enBuscando"))
        for a, titulo, msg in (("restaurar", "Restaurar esta versão?", "O servidor caiu."), ("bk-restaurar", "Restaurar backup?", "Não consegui restaurar. O servidor caiu.")):
            self.tocar(a, v="x.json")
            self.assertEqual(self.folha(), titulo)
            self.clicar('#folhas [data-a="confirmar"]')
            self.esperar()
            self.espera_aviso(msg, a)
            if self.folha():
                self.js("T.fecharFolha(true)")
        self.js("T.abrirIndice('cdi')")
        self.esperar()
        self.pg.fill("#i-v", "12,5")
        self.tocar("i-salvar", v="cdi")
        self.espera_aviso("O servidor caiu.")
        self.js("T.fecharFolha(true)")

    def test_respostas_que_avisam(self):
        self.js("""(T.api.oportTestar = async () => ({ passam: 0 }), T.api.iaStatus = async () => ({ pronta: false }),
            T.api.vozStatus = async () => ({ pronta: false }), T.api.energiaMudar = async () => ({ disponivel: true, erro: 'Sem medidor.' }),
            T.api.cotacoesMudar = async () => ({ erro: 'Chave recusada.' }), true)""")
        for a, msg in (("op-testar", "Aviso enviado para o seu celular (nada no alvo agora)."), ("ia-verificar", "IA não está pronta"),
                       ("voz-verificar", "Sem fala para texto"), ("en-atualizar", "Sem medidor."), ("cot-salvar", "Chave recusada.")):
            self.tocar(a)
            self.espera_aviso(msg, a)
        self.js("(T.S.energia = { disponivel: true, ligado: false }, T.S.enRasc = { preco: '1', fixo: 'x' }, true)")
        self.tocar("en-ligar")
        self.pg.wait_for_function("() => Object.keys(window.GERENCIA_TESTE.S.enRasc || {}).length === 0")
        self.assertEqual(self.js("T.S.enRasc"), {}, "o que estava escrito foi junto")


class TestDicasEBeneficiosNaTela(Casos):
    """A dica do plano anual do começo ao fim, os avisos dos benefícios no Início e as linhas dos benefícios, das
    milhas e das oportunidades em cada estado."""

    def setUp(self):
        self.abrir(base(
            bancos=BANCOS,
            recorrencias=[{"id": "r-nuvem", "tipo": "despesa", "descricao": "Nuvem Sol", "valor": 30, "dia": 1, "categoria": "c-assinaturas", "conta": "k-ana",
                           "cartao": True, "inicio": "2026-01"},
                          {"id": "r-novo", "tipo": "despesa", "descricao": "Cine Lua", "valor": 20, "dia": 5, "categoria": "c-assinaturas", "inicio": "2026-12"}],
            beneficios=[
                {"id": "bn-a", "nome": "Sala VIP", "origem": "conta:k-ana", "tipo": "contagem", "total": 2, "renova": "nunca", "validade": "2026-11-20", "desde": "2026-01-01", "usos": []},
                {"id": "bn-b", "nome": "Crédito", "origem": "", "tipo": "saldo", "total": 50, "moeda": "USD", "renova": "nunca", "validade": "2026-11-25", "desde": "2026-01-01", "usos": []},
                {"id": "bn-c", "nome": "Seguro", "origem": "fixo:r-saiu", "tipo": "vantagem", "renova": "nunca", "desde": "2026-01-01", "usos": []},
                {"id": "bn-d", "nome": "Lounge", "origem": "conta:k-saiu", "tipo": "contagem", "total": 1, "renova": "ano", "desde": "2026-01-01", "usos": []},
                {"id": "bn-e", "nome": "Vencido", "origem": "", "tipo": "contagem", "total": 1, "renova": "nunca", "validade": "2026-10-01", "desde": "2026-01-01", "usos": []},
                {"id": "bn-f", "nome": "Gasto", "origem": "", "tipo": "contagem", "total": 1, "renova": "mes", "desde": "2026-01-01",
                 "usos": [{"id": "u1", "data": "2026-11-01", "qtd": 1}]},
                {"id": "bn-m1", "nome": "Voa Mais", "tipo": "milhas", "pessoa": "Ana", "nivel": "Prata", "saldo": 30000, "saldo_em": "2026-11-01", "usos": [],
                 "vencem": [{"qtd": 1000, "data": "2026-12-15"}], "resgates": [{"nome": "Trecho curto", "milhas": 10000}, {"nome": "Trecho longo", "milhas": 25000}],
                 "proximo": {"nivel": "Ouro", "pede": 10, "tem": 4, "unidade": "trechos"}},
                {"id": "bn-m2", "nome": "Voa Sol", "tipo": "milhas", "saldo": 0, "saldo_em": "2026-11-01", "usos": [], "vencem": [{"qtd": 500, "data": "2026-12-01"}],
                 "resgates": [{"nome": "Trecho", "milhas": 100}], "proximo": {"nivel": "Ouro", "pede": 100, "tem": 200}}]))

    def test_dica_do_plano_anual(self):
        # o pedido das dicas da abertura chega depois e troca as daqui; e, depois de salvar, o app pede de novo: aqui ficam estas
        self.js("(async () => { await (T.dicasPedido || null); clearTimeout(T.dicasTimer); clearTimeout(T.dicasAgenda); T.carregarDicas = () => {}; return true; })()")
        self.js("""(T.S.dicas = { dicas: [
            { id: 'd1', nome: 'Nuvem Sol', dia: 1, preco_anual: 300, valor: 30, fonte: 'https://nuvemsol.example', dominio: 'nuvemsol.example', origem: 'fixo',
              rid: 'r-nuvem', anual: 300, moeda: 'BRL', estimado: true, cartao: true, descricao: 'Nuvem Sol', categoria: 'c-assinaturas', conta: 'k-ana' },
            { id: 'd2', nome: 'Som Azul', dia: 20, preco_anual: 100, valor: 10, fonte: 'https://somazul.example', dominio: 'somazul.example', origem: 'lanc',
              anual: 20, moeda: 'USD' },
            { id: 'd3', nome: 'Cine Lua', dia: 5, preco_anual: 200, valor: 20, fonte: 'https://cinelua.example', dominio: 'cinelua.example', origem: 'fixo', rid: 'r-novo',
              anual: 200, moeda: 'BRL' }] }, true)""")
        self.js("T.abrirDicaAnual('nada')")
        self.assertEqual(self.aviso(), "Essa dica não está mais disponível.")
        self.js("T.abrirDicaAnual('d1')")
        self.esperar()
        self.assertEqual(self.js("T.DA.data"), "2026-12-01", "o dia 1 já passou: o mês que vem")
        t = self.folha_texto()
        self.assertIn("Estimado no câmbio de hoje", t)
        self.assertIn("na fatura do cartão", t)
        self.assertIn("o fixo mensal para e entra um anual", t)
        self.js("(T.DA.valor = 400, true)")
        self.assertEqual(self.js("T.ecoDA()"), "Com esse valor, o anual não sai mais barato.")
        self.js("(T.DA.valor = 0, T.confirmarDicaAnual(), true)")
        self.assertEqual(self.js("T.DA.erro"), "Coloque o valor.")
        self.js("(T.DA.valor = 300, T.DA.data = 'x', T.confirmarDicaAnual(), true)")
        self.assertEqual(self.js("T.DA.erro"), "Data inválida.")
        self.js("(T.DA.data = '2026-12-01', T.confirmarDicaAnual(), true)")
        self.esperar()
        self.assertEqual(self.aviso(), "Pronto: agora é anual")
        rs = {r["descricao"]: r for r in self.dados()["recorrencias"] if r["id"] != "r-nuvem"} | {"velho": next(r for r in self.dados()["recorrencias"] if r["id"] == "r-nuvem")}
        self.assertEqual(rs["velho"]["fim"], "2026-11")
        self.assertEqual((rs["Nuvem Sol"]["freq"], rs["Nuvem Sol"]["conta"], rs["Nuvem Sol"]["cartao"], rs["Nuvem Sol"]["dia"]), ("anual", "k-ana", True, 1))
        self.js("T.abrirDicaAnual('d2')")
        self.esperar()
        self.assertEqual(self.js("T.DA.data"), "2026-11-20")
        self.assertIn("entra um fixo anual", self.folha_texto())
        self.js("T.confirmarDicaAnual()")
        self.esperar()
        self.assertTrue(any(r["descricao"] == "Som Azul" and r["freq"] == "anual" for r in self.dados()["recorrencias"]), "sem o fixo: o nome da dica")
        self.js("T.abrirDicaAnual('d3')")
        self.esperar()
        self.js("T.confirmarDicaAnual()")
        self.esperar()
        self.assertNotIn("r-novo", [r["id"] for r in self.dados()["recorrencias"]], "o fixo nem começou: sai")

    def test_avisos_dos_beneficios(self):
        t = self.html("T.avisosBeneficios(T.hoje()).map(x => x.html).join('')")
        for s in ("2 benefícios que vão parar", "Seguro: o fixo", "Lounge: a conta saiu de Bancos", "2 benefícios para usar", "Sala VIP (2) até 20/11",
                  "Crédito (US$ 50)", "Milhas que vencem em 2 programas", "Voa Mais · Ana: 1.000 em 15/12"):
            self.assertIn(s, t)
        self.js("(T.S.d.beneficios = T.S.d.beneficios.filter(b => ['bn-a', 'bn-c', 'bn-m1'].includes(b.id)), true)")
        t = self.html("T.avisosBeneficios(T.hoje()).map(x => x.html).join('')")
        for s in ("Benefício que vai parar", "Benefício para usar", "Milhas que vencem"):
            self.assertIn(s, t)

    def test_linhas_de_cada_beneficio(self):
        linha = lambda i: self.html("T.linhaBeneficio(T.S.d.beneficios.find(b => b.id === a))", i)
        self.assertIn("venceu em 01/10/2026", linha("bn-e"))
        self.assertIn("acabou", linha("bn-f"))
        self.assertIn("renova em", linha("bn-f"))
        self.assertIn("vale até 20/11/2026", linha("bn-a"))
        self.assertIn("restam US$ 50", linha("bn-b"))
        self.assertIn("Vantagem", linha("bn-c"))
        mil = lambda i: self.html("T.linhaMilhas(T.S.d.beneficios.find(b => b.id === a))", i)
        self.assertIn("Prata · vencem 1.000 em 15/12/2026 · dá para 2 trocas", mil("bn-m1"))
        self.assertIn("dá para 1 troca", self.html("T.linhaMilhas(a)", {"id": "x", "nome": "X", "tipo": "milhas", "saldo": 150, "saldo_em": "2026-11-01", "usos": [],
                                                                         "resgates": [{"nome": "T", "milhas": 100}]}))
        self.assertIn("Milhas", self.html("T.linhaMilhas(a)", {"id": "y", "tipo": "milhas", "saldo": 0, "usos": []}), "sem nada: Milhas")
        self.assertIn("disabled", self.js("T.linhaMilhas(T.S.d.beneficios.find(b => b.id === 'bn-m2'))"), "sem saldo: sem o Resgatei")

    def test_linhas_das_oportunidades(self):
        meta = lambda m: self.html("T.linhaMeta(a)", m)
        t = meta({"id": "m1", "tipo": "milhas", "milhas": "bn-m1", "ganha": "Ouro"})
        self.assertIn("faltam 6", t)
        self.assertIn("trechos · tem 4", t)
        self.assertIn("com 10 trechos qualificáveis", t)
        t = meta({"id": "m2", "tipo": "milhas", "milhas": "bn-m2", "ganha": "Ouro"})
        self.assertIn("Já dá", t)
        self.assertIn("Voa Sol", t)
        self.assertIn("Sem origem", meta({"id": "m3", "tipo": "plano", "valor": 10, "ganha": "Mais", "origem": ""}))
        t = meta({"id": "m4", "nivel": True, "tipo": "investido", "valor": 5000, "ganha": "Ouro", "origem": "conta:k-ana"})
        self.assertIn("Nível Ouro", t)
        self.assertIn('data-id="b-azul"', self.js("T.linhaMeta(a)", {"id": "m4", "nivel": True, "tipo": "investido", "valor": 5000, "ganha": "Ouro", "origem": "conta:k-ana"}))
        self.assertIn("A conta não tem esse cartão", meta({"id": "m5", "tipo": "gasto", "valor": 100, "ganha": "G", "origem": "conta:k-verde"}))


class TestSelecionarComPouco(Casos):
    """O Selecionar do Caixa com os fixos do mês ainda não lançados, as parcelas, o cartão e o segurar o dedo numa
    linha que não entra."""

    def setUp(self):
        self.abrir(base(
            bancos=BANCOS,
            recorrencias=[{"id": "r-luz", "tipo": "despesa", "descricao": "Luz", "valor": 100, "dia": 10, "categoria": "c-casa", "inicio": "2026-01"},
                          {"id": "r-agua", "tipo": "despesa", "descricao": "Água", "valor": 50, "dia": 12, "categoria": "c-casa", "inicio": "2026-01"}],
            lancamentos=[{"id": "l1", "tipo": "despesa", "descricao": "Feira", "valor": 10, "data": "2026-11-01", "categoria": "c-mercado", "pago": True},
                         {"id": "l2", "tipo": "despesa", "descricao": "Sofá", "valor": 300, "data": "2026-11-01", "categoria": "", "pago": True, "grupo": "g1", "parcela": "1/2"},
                         {"id": "l3", "tipo": "despesa", "descricao": "Sofá", "valor": 300, "data": "2026-12-01", "categoria": "", "pago": False, "grupo": "g1", "parcela": "2/2"},
                         {"id": "l4", "tipo": "despesa", "descricao": "Loja", "valor": 40, "data": "2026-11-01", "categoria": "", "conta": "k-ana", "cartao": True, "pago": False},
                         {"id": "l5", "tipo": "despesa", "descricao": "Ajuste", "valor": 5, "data": "2026-11-01", "categoria": "", "pago": True, "ajuste": True},
                         {"id": "l6", "tipo": "despesa", "descricao": "Gás", "valor": 70, "data": "2026-11-01", "categoria": "c-casa", "pago": True, "recorrencia": "r-agua",
                          "competencia": "2026-10"}]))

    def marcar(self, *ids):
        self.js("(T.S.lsel = new Set(a), true)", list(ids))

    def test_apagar_com_fixos_e_parcelas(self):
        self.marcar()
        self.js("T.lselApagar()")
        self.assertIsNone(self.folha(), "nada marcado: nada")
        self.marcar("l1")
        self.js("T.lselApagar()")
        self.esperar()
        self.assertEqual(self.folha(), "Apagar 1 lançamento?")
        self.assertNotIn("só deste mês", self.folha_texto())
        self.js("T.fecharFolha(true)")
        self.marcar("v:r-luz:2026-11", "l2", "l6")
        self.js("T.lselApagar()")
        self.esperar()
        self.assertIn("Os fixos saem só deste mês; a parcela, só ela.", self.folha_texto())
        self.js("T.fecharFolha(true)")
        self.marcar("v:r-luz:2026-11", "l2", "l3")
        self.js("T.lselApagar()")
        self.esperar()
        self.assertIn("O fixo sai só deste mês; as parcelas, só elas.", self.folha_texto())
        self.clicar('#folhas [data-a="confirmar"]')
        self.espera_aviso("3 lançamentos apagados")
        d = self.dados()
        luz = next(l for l in d["lancamentos"] if l.get("recorrencia") == "r-luz")
        self.assertTrue(luz["pulado"], "o fixo do mês: pulado")
        self.assertEqual({l["id"] for l in d["lancamentos"]} & {"l2", "l3"}, set())
        self.assertIsNone(self.js("T.S.lsel"))

    def test_alterar_com_fixo_e_cartao(self):
        self.marcar()
        self.js("T.lselAlterar()")
        self.assertIsNone(self.folha())
        self.js("(T.LT = null, T.lselSalvar(), true)")
        self.marcar("l1", "v:r-luz:2026-11")
        self.js("T.lselAlterar()")
        self.esperar()
        self.assertEqual(self.folha(), "Alterar 2 lançamentos")
        self.assertIn("Situação", self.folha_texto())
        self.js("T.lselSalvar()")
        self.esperar()
        self.assertIsNone(self.folha(), "tudo em Manter: só fecha")
        self.js("T.lselAlterar()")
        self.esperar()
        self.js("(T.LT.sit = 'aberto', T.LT.cat = 'c-casa', T.lselSalvar(), true)")
        self.espera_aviso("2 lançamentos alterados")
        d = self.dados()
        l1 = next(l for l in d["lancamentos"] if l["id"] == "l1")
        self.assertEqual((l1["pago"], l1["categoria"]), (False, "c-casa"))
        self.assertFalse(any(l.get("recorrencia") == "r-luz" for l in d["lancamentos"]), "a Luz já era c-casa e a pagar: nada a lançar")
        self.marcar("l4")
        self.js("T.lselAlterar()")
        self.esperar()
        self.assertNotIn("Situação", self.folha_texto(), "no cartão: a fatura paga")
        self.js("(T.LT.sit = 'pago', T.LT.cat = 'c-mercado', T.lselSalvar(), true)")
        self.espera_aviso("1 lançamento alterado")
        l4 = next(l for l in self.dados()["lancamentos"] if l["id"] == "l4")
        self.assertEqual((l4["categoria"], l4["pago"]), ("c-mercado", False))

    def test_segurar_o_dedo(self):
        self.js("(T.S.ui.tab = 'caixa', T.S.ui.cxFiltro = 'tudo', T.render(), true)")
        self.esperar()
        segurar = lambda i: self.js("(id => { const r = document.querySelector(`.cx-lista .lanc[data-id=\"${id}\"]`); if (!r) return false; "
                                    "r.dispatchEvent(new MouseEvent('contextmenu', { bubbles: true, cancelable: true })); return true; })(a)", i)
        if segurar("l5"):
            self.assertIsNone(self.js("T.S.lsel"), "o ajuste não entra")
        self.assertTrue(segurar("l1"))
        self.assertEqual(self.js("[...T.S.lsel]"), ["l1"])
        segurar("l1")
        self.assertEqual(self.js("[...T.S.lsel]"), ["l1"], "já selecionando: nada muda")
        self.js("T.lselFim()")
        self.esperar()


class TestAporteEPagar(Casos):
    """O aporte pelo Caixa (em parcelas, todo mês e sem escolher onde), a janela de um fixo de aporte ou descontado
    de um recebimento e o Paguei de cada tipo."""

    def setUp(self):
        self.abrir(base(
            bancos=BANCOS,
            recorrencias=[{"id": "r-apo", "tipo": "despesa", "descricao": "Guardar", "valor": 200, "dia": 15, "categoria": "c-investimentos", "aporte": True,
                           "investimento": "i-saiu", "inicio": "2026-01", "freq": "anual"},
                          {"id": "r-sal", "tipo": "receita", "descricao": "Salário", "valor": 3000, "dia": 5, "categoria": "", "inicio": "2026-01"},
                          {"id": "r-plano", "tipo": "despesa", "descricao": "Plano", "valor": 90, "dia": 5, "categoria": "c-saude", "vinculo": "r-sal", "inicio": "2026-01"}],
            lancamentos=[{"id": "l-luz", "tipo": "despesa", "descricao": "Luz", "valor": 100, "data": "2026-11-10", "categoria": "c-casa", "pago": False}],
            investimentos=[{"id": "i1", "nome": "CDB Azul", "tipo": "cdb", "banco": "b-azul", "valor": 1000, "data_valor": "2026-11-02", "indexador": "cdi_pct",
                            "taxa": 100, "liquidez": "diaria", "titular": "meu"},
                           {"id": "i2", "nome": "CDB Verde", "tipo": "cdb", "banco": "b-verde", "valor": 500, "data_valor": "2026-11-02", "indexador": "cdi_pct",
                            "taxa": 100, "liquidez": "diaria", "titular": "meu"}]))

    def lanc(self, campos):
        self.js("(T.abrirLancamento(null), true)")
        self.esperar()
        self.js("(Object.assign(T.LF, a), T.salvarLanc(''), true)", campos)
        self.esperar()

    def test_aporte_pelo_caixa(self):
        self.js("T.abrirLancamento('nada')")
        self.assertEqual(self.aviso(), "Esse lançamento não existe mais.")
        self.js("(T.S.d.categorias = T.S.d.categorias.filter(c => c.id !== 'c-investimentos'), true)")
        self.lanc({"aporte": True, "valor": 100, "pago": True, "pagoMexido": True, "data": "2026-11-02"})
        self.assertEqual(self.js("T.LF.erros.investimento"), "Escolha em qual investimento o aporte foi aplicado.")
        self.js("T.fecharFolha(true)")
        self.lanc({"aporte": True, "valor": 100, "pago": True, "pagoMexido": True, "investimento": "i1", "repete": "parcelado", "vezes": 2, "data": "2026-11-02"})
        self.assertEqual(self.aviso(), "2 parcelas lançadas")
        d = self.dados()
        self.assertEqual(next(i for i in d["investimentos"] if i["id"] == "i1")["valor"], 1050, "a parcela paga entra no investimento")
        self.assertIn("c-investimentos", [c["id"] for c in d["categorias"]], "a categoria volta")
        self.lanc({"aporte": True, "valor": 300, "pago": True, "pagoMexido": True, "investimento": "i1", "repete": "mensal", "data": "2026-11-02", "descricao": ""})
        self.assertEqual(self.aviso(), "Aporte cadastrado: todo mês, também na projeção")
        r = self.dados()["recorrencias"][-1]
        self.assertEqual((r["descricao"], r["aporte"], r["investimento"], r["categoria"]), ("Aporte nos investimentos", True, "i1", "c-investimentos"))
        self.js("(T.abrirLancamento(null), Object.assign(T.LF, { aporte: true, repete: 'nao' }), T.pintarFolha(), true)")
        self.assertIn("Para entrar na projeção, escolha Todo mês.", self.folha_texto())
        self.js("(T.LF.repete = 'anual', T.pintarFolha(), true)")
        self.assertIn("Entra no aporte por mês da projeção.", self.folha_texto())
        self.js("T.fecharFolha(true)")

    def test_janela_dos_fixos(self):
        self.js("T.abrirLancamento('v:r-apo:2026-11')")
        self.esperar()
        self.assertIn("Aporte nos seus investimentos, todo ano em janeiro, dia 15", self.folha_texto())
        self.js("T.fecharFolha(true)")
        self.js("T.abrirLancamento('v:r-plano:2026-11')")
        self.esperar()
        self.assertIn("Gasto fixo, descontado de Salário todo mês", self.folha_texto())
        self.js("T.fecharFolha(true)")
        self.js("(T.abrirLancamento('v:r-sal:2026-11'), T.LF.confirmando = true, T.pintarFolha(), true)")
        self.assertEqual(self.folha(), "Confirmar recebimento")
        self.js("T.fecharFolha(true)")

    def test_paguei_de_cada_tipo(self):
        self.js("T.abrirPagar('nada')")
        self.assertIsNone(self.folha())
        self.js("(T.S.d.recorrencias.find(r => r.id === 'r-apo').investimento = 'i-saiu', T.abrirPagar('v:r-apo:2026-11'), true)")
        self.esperar()
        self.assertEqual((self.folha(), self.js("T.PG.inv")), ("Confirmar aporte", ""), "o investimento do fixo saiu: nenhum")
        self.js("(T.PG.valor = 0, T.confirmarPagar(), true)")
        self.assertEqual(self.aviso(), "Coloque o valor.")
        self.js("(T.PG.valor = 200, T.confirmarPagar(), true)")
        self.assertEqual(self.js("T.PG.erroInv"), "Escolha em qual investimento o aporte foi aplicado.")
        self.js("(T.PG.inv = 'i1', T.confirmarPagar(), true)")
        self.espera_aviso("Aplicado em CDB Azul")
        self.js("T.abrirPagar('v:r-sal:2026-11', null, 2900)")
        self.esperar()
        self.assertEqual(self.js("T.PG.valor"), 2900)
        self.assertIn("Os próximos meses continuam com R$ 3.000,00", self.folha_texto())
        self.js("T.confirmarPagar()")
        self.espera_aviso("Recebimento confirmado")
        self.js("(T.CH = { msgs: [{ id: 'm1', acoes: {}, estado: {} }] }, T.api.chatAcao = async () => ({}), true)")
        self.js("T.abrirPagar('l-luz', { id: 'm1', chave: 'pagar.0' })")
        self.esperar()
        self.js("T.confirmarPagar()")
        self.espera_aviso("Pagamento confirmado")
        self.assertEqual(self.js("T.CH.msgs[0].estado"), {"pagar.0": "feito"}, "pelo chat: marcado lá")
        self.js("(T.CH = null, true)")
        self.js("(T.S.d.investimentos = [], T.abrirPagar('v:r-apo:2026-12'), true)")
        self.esperar()
        self.assertIn("Cadastre o investimento", self.folha_texto())
        self.js("T.fecharFolha(true)")


DIGITAR = """([ds, valor, tipo]) => { const e = document.createElement('input'); if (tipo) e.type = tipo; Object.assign(e.dataset, ds);
  if (tipo === 'checkbox') e.checked = !!valor; else e.value = valor; const d = document.createElement('div'); d.hidden = true; d.appendChild(e);
  document.body.appendChild(d); e.dispatchEvent(new Event('input', { bubbles: true })); const v = e.value; d.remove(); return v; }"""


class TestDigitarEmCadaCampo(Casos):
    """O que se escreve em cada campo das janelas (o input de cada data-*): o valor em reais formatado, a taxa que não
    é número, o sinal do ajuste, os descontos em % e em reais, e o campo de uma janela que já fechou."""

    def setUp(self):
        self.abrir(base(bancos=BANCOS, lancamentos=[{"id": "l1", "tipo": "despesa", "descricao": "Feira do bairro", "valor": 10, "data": "2026-11-01",
                                                      "categoria": "c-mercado", "conta": "k-verde", "pago": True}],
                        investimentos=[{"id": "i1", "nome": "CDB Azul", "tipo": "cdb", "banco": "b-azul", "valor": 1000, "data_valor": "2026-11-02",
                                        "indexador": "cdi_pct", "taxa": 100, "liquidez": "diaria", "titular": "meu"}]))

    def digitar(self, ds, valor, tipo=""):
        return self.js(f"({DIGITAR})(a)", [ds, valor, tipo])

    def test_investimento_banco_e_remetente(self):
        self.js("(T.abrirInvestimento(null), true)")
        self.esperar()
        self.js("(T.F.original = { id: 'i1' }, T.F.data_valor = '2026-10-01', T.F.dataEditadaAgora = false, true)")
        self.assertEqual(self.digitar({"f": "valor"}, "R$ 12,34"), "12,34")
        self.assertEqual(self.js("[T.F.valor, T.F.data_valor]"), [12.34, "2026-11-02"], "mudou o valor: a data vira hoje")
        self.assertEqual(self.digitar({"f": "valor"}, ""), "")
        self.digitar({"f": "taxa"}, "abc")
        self.assertEqual(self.js("T.F.taxa"), "")
        self.digitar({"f": "taxa"}, "110,5")
        self.digitar({"f": "data_valor"}, "2026-10-15")
        self.digitar({"f": "obs"}, "anotação")
        self.js("(T.F.novoBanco = { nome: '' }, true)")
        self.digitar({"f": "nb-nome"}, "Banco Sol")
        self.js("(T.F.partes = null, true)")
        self.assertEqual(self.digitar({"fparte": "eletronicos"}, "300"), "3,00")
        self.digitar({"fparte": "moveis"}, "")
        self.assertEqual(self.js("[T.F.taxa, T.F.data_valor, T.F.dataEditadaAgora, T.F.obs, T.F.novoBanco.nome, T.F.valor]"), [110.5, "2026-10-15", True, "anotação", "Banco Sol", 3])
        self.js("T.fecharFolha(true)")
        self.js("(T.FB = { nome: '' }, T.FREM = { nome: '', erro: 'x' }, true)")
        self.digitar({"fb": "nome"}, "Banco Azul")
        self.digitar({"frem": "nome"}, "Nuvem")
        self.assertEqual(self.js("[T.FB.nome, T.FREM.nome, T.FREM.erro]"), ["Banco Azul", "Nuvem", ""])
        self.js("(T.FB = null, T.FREM = null, true)")

    def test_leitura_por_ia(self):
        self.js("""(T.IAS = { erro: 'Senha errada.', arquivo: null, texto: '', itens: [{ conta: '' }], invs: [{ nome: '' }],
            edit: { r: { valor: 0, tipo: 'cdb' } } }, true)""")
        self.digitar({"ias": "senha"}, "1234")
        self.assertEqual(self.js("[T.IAS.erro, T.IAS.senha]"), ["", "1234"])
        self.digitar({"iai": "contasel", "i": "0"}, "k-ana|c")
        self.digitar({"iai": "descricao", "i": "0"}, "Feira")
        self.digitar({"iav": "nome", "i": "0"}, "CDB")
        self.assertEqual(self.js("[T.IAS.itens[0].conta, T.IAS.itens[0].noCartao, T.IAS.itens[0].descricao, T.IAS.invs[0].nome]"), ["k-ana", True, "Feira", "CDB"])
        self.assertEqual(self.digitar({"iae": "valor"}, "5000"), "50,00")
        self.digitar({"iae": "valor"}, "")
        self.digitar({"iae": "tipo"}, "tesouro")
        self.digitar({"iae": "indexador"}, "pre")
        self.digitar({"iae": "banco"}, "Banco Azul")
        self.assertEqual(self.js("[T.IAS.edit.r.valor, T.IAS.edit.r.indexador, T.IAS.edit.r.liquidez, T.IAS.edit.r.banco]"), [0, "pre", "diaria", "Banco Azul"])
        self.js("(T.IAS = null, true)")

    def test_transferir_aplicar_ajustar_pagar_e_anual(self):
        self.js("(T.TR = { de: 'i1', valor: 1000, erro: 'valor' }, true)")
        self.digitar({"tr": "valor"}, "500")
        self.assertEqual(self.js("[T.TR.valor, T.TR.erro]"), [5, ""])
        self.digitar({"tr": "valor"}, "")
        self.js("(T.TR = { de: 'nada', valor: 1 }, true)")
        self.digitar({"tr": "valor"}, "1")
        self.js("(T.TR = null, T.AP = { inv: 'i1', valor: 0 }, true)")
        self.digitar({"ap": "total"}, "120000")
        self.assertEqual(self.js("[T.AP.total, T.AP.valor]"), [1200, 200], "o total novo: aplica a diferença")
        self.digitar({"ap": "valor"}, "")
        self.digitar({"ap": "data"}, "2026-11-01")
        self.js("(T.AP.inv = 'nada', true)")
        self.digitar({"ap": "total"}, "100")
        self.assertEqual(self.js("[T.AP.valor, T.AP.data]"), [0, "2026-11-01"])
        self.js("(T.AP = null, T.AJ = { neg: false, abs: 0 }, true)")
        self.assertEqual(self.digitar({"aj": "1"}, "-150"), "-1,50")
        self.assertEqual(self.digitar({"aj": "1"}, "150"), "1,50", "sem o menos: positivo")
        self.js("(T.AJ.neg = true, true)")
        self.assertEqual(self.digitar({"aj": "1"}, ""), "-", "vazio: fica o sinal")
        self.js("(T.AJ = null, T.PG = { valor: 0 }, true)")
        self.digitar({"pg": "valor"}, "990")
        self.digitar({"pg": "valor"}, "")
        self.js("""(T.PG = null, T.DA = { x: { valor: 30, nome: 'X' }, valor: 0, data: '', erro: 'x' }, true)""")
        self.digitar({"da": "valor"}, "30000")
        self.digitar({"da": "valor"}, "")
        self.digitar({"da": "data"}, "2026-12-01")
        self.assertEqual(self.js("[T.DA.valor, T.DA.data, T.DA.erro]"), [0, "2026-12-01", ""])
        self.js("(T.DA = null, true)")

    def test_lancamento_descontos_e_descricao(self):
        self.js("(T.abrirLancamento(null, { tipo: 'receita' }), true)")
        self.esperar()
        self.js("""(Object.assign(T.LF, { descontos: [{ id: 'x1', modo: 'pct', valor: 0, descricao: '' }, { id: 'x2', modo: 'fixo', valor: 0 }],
            ligadosNovos: [{ descricao: 'Plano', valor: 9, sel: false }], partes: [] }), true)""")
        self.digitar({"lfp": "valor", "i": "0"}, "1")
        self.digitar({"lfd": "valor", "i": "0"}, "150")
        self.digitar({"lfd": "valor", "i": "1"}, "990")
        self.digitar({"lfd": "valor", "i": "1"}, "")
        self.digitar({"lfd": "descricao", "i": "1"}, "INSS")
        self.digitar({"lfd": "valor", "i": "9"}, "1")
        self.digitar({"lfds": "categoria", "i": "0"}, "c-impostos")
        self.digitar({"lfds": "categoria", "i": "9"}, "x")
        self.digitar({"lfn": "0"}, True, "checkbox")
        self.digitar({"lfv": "1"}, "r-sal")
        self.assertEqual(self.js("[T.LF.descontos[0].valor, T.LF.descontos[1].valor, T.LF.descontos[1].descricao, T.LF.descontos[0].categoria, T.LF.ligadosNovos[0].sel, T.LF.vinculo]"),
                         [100, 0, "INSS", "c-impostos", True, "r-sal"], "o % não passa de 100")
        self.js("(T.LF.repete = 'parcelado', true)")
        self.assertEqual(self.digitar({"lf": "valor"}, "2500"), "25,00")
        self.digitar({"lf": "valor"}, "")
        self.assertEqual(self.digitar({"lf": "vezes"}, "1a2b3c4"), "123")
        # 1.188.0: sem a categoria nova aqui (o dono: "Tira o nova categoria daqui")
        self.digitar({"lf": "data"}, "2026-11-03")
        self.digitar({"lf": "obs"}, "nota")
        self.assertEqual(self.js("[T.LF.data, T.LF.obs]"), ["2026-11-03", "nota"])
        self.js("T.fecharFolha(true)")
        self.js("(T.abrirLancamento(null, { tipo: 'despesa' }), true)")
        self.esperar()
        self.digitar({"lf": "descricao"}, "feira do bairro")
        self.assertEqual(self.js("[T.LF.categoria, T.LF.conta, T.LF.contaAuto]"), ["c-mercado", "k-verde", True], "igual a um de antes: a categoria e a conta dele")
        self.digitar({"lf": "descricao"}, "zzz")
        self.assertEqual(self.js("[T.LF.categoria, T.LF.catAuto]"), ["", False], "nada aprendido: sai a categoria automática")
        self.js("T.fecharFolha(true)")
        for ds in ({"lf": "valor"}, {"lfd": "valor", "i": "0"}, {"pg": "valor"}, {"f": "valor"}, {"iae": "valor"}):
            self.digitar(ds, "1")  # sem a janela: nada


class TestTeclasEMudancas(Casos):
    """As teclas (o /, o Esc com a câmera ou a pergunta aberta, o Enter numa linha e num campo das oportunidades) e o
    change dos campos das oportunidades, da escolha da IA e da perda dos bens, com o valor fora do que vale."""

    def setUp(self):
        self.abrir(base(bancos=BANCOS, investimentos=[
            {"id": "i1", "nome": "CDB Azul", "tipo": "cdb", "banco": "b-azul", "valor": 1000, "data_valor": "2026-11-02", "indexador": "cdi_pct", "taxa": 100,
             "liquidez": "diaria", "titular": "meu"},
            {"id": "i2", "nome": "TV", "tipo": "bens", "valor": 2000, "data_valor": "2026-11-02", "indexador": "deprecia", "taxa": 10, "liquidez": "diaria", "titular": "meu"},
            {"id": "i3", "nome": "Sala", "tipo": "bens", "valor": 3000, "data_valor": "2026-11-02", "indexador": "deprecia", "taxa": 10, "liquidez": "diaria", "titular": "meu",
             "categoria_bem": "varias", "partes": [{"categoria": "moveis", "valor": 1000, "taxa": 10}, {"categoria": "outros", "valor": 2000, "taxa": 10}]}],
            ajustes={"op_dias": 3, "op_simular": 10000, "op_cdi": 110}))

    def tecla(self, tecla, alvo="document"):
        self.js(f"({alvo}).dispatchEvent(new KeyboardEvent('keydown', {{ key: a, bubbles: true, cancelable: true }}))", tecla)
        self.esperar()

    def mudar(self, html, valor):
        """Põe o campo (com o que houver em volta), muda o valor e solta o change."""
        return self.js("""(([h, v]) => { const d = document.createElement('div'); d.hidden = true; d.innerHTML = h; document.body.appendChild(d);
            const e = d.querySelector('input, select'); e.value = v; e.dispatchEvent(new Event('change', { bubbles: true })); const r = e.value; d.remove(); return r; })(a)""", [html, valor])

    def test_teclas(self):
        self.js("(document.activeElement.blur(), T.S.ui.tab = 'mais', T.S.ui.maisTela = 'sobre', T.render(), true)")  # 1.195.0: no Agora, o cursor vai para o Procurar de lá
        self.tecla("/")
        self.assertEqual(self.js("T.S.ui.tab"), "investimentos", "sem a busca na tela: vai para o Buscar")
        self.js("document.activeElement.blur()")
        self.tecla("/")
        self.assertEqual(self.js("document.activeElement.id"), "q", "com a busca: o foco nela")
        self.js("(T.CAM = { stream: { getTracks: () => [] } }, true)")
        self.tecla("Escape")
        self.assertIsNone(self.js("T.CAM"))
        self.js("(T.SAIR = true, true)")
        self.tecla("Escape")
        self.assertFalse(self.js("T.SAIR"))
        self.js("""(() => { const b = document.createElement('div'); b.setAttribute('role', 'button'); b.dataset.a = 'pessoa-f'; b.id = 'linha-teste';
            document.body.appendChild(b); T.S.ui.pessoa = 'Ana'; return true; })()""")
        self.tecla("Enter", "document.getElementById('linha-teste')")
        self.assertIsNone(self.js("T.S.ui.pessoa"), "o Enter numa linha toca nela")
        self.js("document.getElementById('linha-teste').remove()")
        self.js("""(() => { const i = document.createElement('input'); i.dataset.opAlvo = 'op_cdi'; i.id = 'alvo-teste'; document.body.appendChild(i); i.focus(); return true; })()""")
        self.tecla("Enter", "document.getElementById('alvo-teste')")
        self.assertNotEqual(self.js("document.activeElement.id"), "alvo-teste", "o Enter num alvo: sai do campo")
        self.js("document.getElementById('alvo-teste').remove()")

    def test_campos_das_oportunidades(self):
        self.mudar('<input data-op-simular>', "50")
        self.assertEqual(self.aviso(), "Use um valor a partir de R$ 100.")
        self.mudar('<input data-op-simular>', "10.000")
        self.mudar('<input data-op-simular>', "20.000")
        self.espera_aviso("Simulação com R$ 20.000")
        self.mudar('<input data-op-dias>', "40")
        self.assertEqual(self.aviso(), "Use de 1 a 30 dias.")
        self.mudar('<input data-op-dias>', "1")
        self.espera_aviso("Todo dia")
        self.mudar('<input data-op-dias>', "5")
        self.espera_aviso("A cada 5 dias")
        self.mudar('<input data-op-alvo="op_cdi">', "500")
        self.assertEqual(self.aviso(), "Use um número de 50 a 300.")
        self.mudar('<input data-op-alvo="op_cdi">', "")
        self.espera_aviso("Alvo tirado")
        self.mudar('<select data-ajuste-sel="outra"><option value="ai_task.x">x</option></select>', "ai_task.x")
        self.espera_aviso("IA escolhida")

    def test_perda_dos_bens(self):
        self.mudar('<div class="bens-tx"><button data-a="bens-dir" data-v="-1" class="on"></button><input data-bens-taxa="outros"></div>', "5")
        self.espera_aviso("Valoriza 5% por ano")
        d = {i["id"]: i for i in self.dados()["investimentos"]}
        self.assertEqual(d["i2"]["taxa"], -5, "sem a categoria: Outros")
        self.assertEqual(d["i3"]["partes"][1]["taxa"], -5)
        self.mudar('<div class="bens-tx"><input data-bens-taxa="moveis"></div>', "0")
        self.espera_aviso("Mantém o valor")


class TestLerBeneficiosComPouco(Casos):
    """O Ler benefícios com IA: sem nada para ler, as fotos da câmera, a resposta que chega tarde ou com erro, o que já
    está cadastrado e as milhas lidas para o formulário."""

    def setUp(self):
        bancos = [dict(BANCOS[0], contas=[dict(BANCOS[0]["contas"][0], meta_nivel="Ouro", meta_valor=50000)] + BANCOS[0]["contas"][1:])] + BANCOS[1:]
        self.abrir(base(
            bancos=bancos,
            recorrencias=[{"id": "r-nuvem", "tipo": "despesa", "descricao": "Nuvem Sol", "valor": 30, "dia": 5, "categoria": "c-assinaturas", "inicio": "2026-01"}],
            beneficios=[{"id": "bn-vip", "nome": "Sala VIP", "origem": "conta:k-ana", "tipo": "contagem", "total": 2, "renova": "ano", "desde": "2026-01-01", "usos": []}],
            metas=[{"id": "mt-1", "origem": "conta:k-ana", "tipo": "investido", "valor": 1000, "ganha": "Isenção"}]))
        self.js("(window.__apiAntes = window.__apiAntes || Object.assign({}, T.api), Object.assign(T.api, window.__apiAntes), true)")

    def ler(self, bler, resposta, milhas=False):
        self.js("""(([b, r, mil]) => { T.BLER = Object.assign({ etapa: 'entrada', origem: '', texto: '', arquivo: null, itens: [], metas: [], erro: '', foco: '' }, b);
            const f = async () => { if (r === 'erro') throw new Error('A IA não respondeu.'); if (r === 'tarde') { T.BLER = null; return {}; } return r; };
            if (mil) T.api.milhasLer = f; else T.api.beneficiosLer = f; return true; })(a)""", [bler, resposta, milhas])
        self.js("T.blerLer()")
        self.esperar()

    def test_sem_nada_e_com_erro(self):
        self.js("(T.BLER = null, T.blerLer(), true)")
        self.ler({"foco": "milhas", "origem": "conta:k-ana"}, {})
        self.assertEqual(self.js("T.BLER.etapa"), "entrada", "milhas sem nada para ler: nada")
        self.ler({"texto": "beneficios.example"}, "erro")
        self.assertEqual(self.js("[T.BLER.etapa, T.BLER.erro]"), ["entrada", "A IA não respondeu."])
        self.ler({"texto": "x"}, "tarde")
        self.assertIsNone(self.js("T.BLER"), "fechou antes: nada")
        self.js("(T.BLER = null, T.blerFotos(['data:,']), true)")
        self.js("(T.BLER = { etapa: 'entrada', origem: '', texto: '', arquivo: null, itens: [], metas: [] }, T.blerFotos([]), true)")
        self.assertIsNone(self.js("T.BLER.arquivo"), "sem foto: nada")
        self.js("(T.api.beneficiosLer = async c => ({ beneficios: [{ nome: c.anexos ? 'Várias' : 'Uma', tipo: 'vantagem' }] }), true)")
        self.js("T.blerFotos(['data:,a', 'data:,b'])")
        self.esperar()
        self.assertEqual(self.js("[T.BLER.arquivo.nome, T.BLER.itens[0].nome]"), ["Fotos da câmera", "Várias"])
        self.js("(T.BLER.etapa = 'entrada', T.blerFotos(['data:,a']), true)")
        self.esperar()
        self.assertEqual(self.js("[T.BLER.arquivo.nome, T.BLER.itens[0].nome]"), ["Foto da câmera", "Uma"])
        self.js("(T.BLER = null, true)")

    def test_o_que_ja_esta_cadastrado(self):
        self.js("T.abrirLerBeneficios('conta:k-ana')")
        self.esperar()
        self.assertIn("Ler benefícios com IA", self.folha())
        self.ler({"origem": "conta:k-ana", "memoria": False}, {
            "memoria": True, "proximo": {"nivel": "Ouro", "valor": 50000},
            "beneficios": [{"nome": "sala vip", "tipo": "contagem", "total": 2, "renova": "ano"}, {"nome": "Seguro", "tipo": "vantagem", "descricao": "Viagem"}],
            "oportunidades": [{"tipo": "investido", "valor": 1000, "ganha": "Isenção"}, {"tipo": "gasto", "valor": 3000, "ganha": "Pontos", "periodo": "ano"}]})
        self.assertEqual(self.js("[T.BLER.etapa, T.BLER.proximo.on, T.BLER.proximo.ja, T.BLER.itens.map(x => x.on), T.BLER.metas.map(x => x.on)]"),
                         ["revisao", False, True, [False, True], [False, True]], "o que já está igual vem desmarcado")
        self.js("T.pintarFolha()")
        t = self.folha_texto()
        self.assertIn("Do que a IA achou na internet sobre Banco Azul", t)
        self.assertIn("Próximo nível da conta", t)
        self.assertIn("Gastando", t)
        self.js("T.fecharFolha(true)")
        self.ler({"origem": "fixo:r-nuvem", "troca": True}, {"oportunidades": [{"tipo": "plano", "valor": 10, "ganha": "Mais", "plano": "Básico"},
                                                                               {"tipo": "plano", "valor": 60, "ganha": "Mais espaço", "plano": "Família"}]})
        self.assertEqual(self.js("T.BLER.metas.map(x => [x.plano, x.on])"), [["Família", True]], "um plano mais barato que o de agora não é oportunidade")
        self.js("(T.BLER.etapa = 'lendo', T.abrirLerBeneficios('fixo:r-nuvem'), T.BLER.etapa = 'lendo', T.pintarFolha(), true)")
        self.assertIn("Procurando os benefícios de Nuvem Sol", self.folha_texto())
        self.js("(T.BLER.arquivo = { nome: 'a.pdf', pdf: true }, T.pintarFolha(), true)")
        self.assertIn("Lendo o PDF", self.folha_texto())
        self.js("T.fecharFolha(true)")

    def test_milhas_lidas_para_o_formulario(self):
        self.js("(T.FBEN = { tipo: 'milhas', nome: '', url: 'https://antes.example' }, true)")
        self.ler({"foco": "milhas", "texto": "voamais.example"}, {
            "programa": "Voa Mais", "saldo": 1234.4, "nivel": "Prata", "proximo": {"nivel": "Ouro", "pede": "10", "unidade": "trechos"}, "qualificaveis": 4,
            "vencem": [{"qtd": 50, "data": "2027-02-01"}, {"qtd": 10, "data": "2027-01-01"}], "vantagens": [{"nome": "Bagagem"}],
            "resgates": [{"nome": "T", "milhas": 100}, {"nome": "U", "milhas": 200}], "como": ["Pelo site"], "url": "https://voamais.example"}, milhas=True)
        self.assertEqual(self.aviso(), "Lido: saldo, nível, próximo nível, o que vence, 1 vantagem, 2 trocas, como trocar. Confira e salve.")
        self.assertEqual(self.js("[T.FBEN.nome, T.FBEN.saldo, T.FBEN.prox_tem, T.FBEN.venc_data, T.FBEN.vencem_mais.length, T.FBEN.url]"),
                         ["Voa Mais", 1234, 4, "2027-01-01", 1, "https://antes.example"])
        self.js("(T.FBEN = { tipo: 'milhas', nome: 'Voa Sol' }, true)")
        self.ler({"foco": "milhas", "texto": "x"}, {"programa": "Outro", "qualificaveis": 3, "proximo": {"nivel": ""}}, milhas=True)
        self.assertEqual(self.aviso(), "Lido: qualificáveis. Confira e salve.")
        self.assertEqual(self.js("T.FBEN.nome"), "Voa Sol", "com nome: fica")
        self.ler({"foco": "milhas", "texto": "x"}, {}, milhas=True)
        self.assertEqual(self.aviso(), "Nada novo nessa leitura.")
        self.js("(T.api.milhasLer = async () => { T.FBEN = null; return {}; }, T.BLER = { foco: 'milhas', texto: 'x', origem: '' }, T.FBEN = {}, true)")
        self.js("T.blerLer()")
        self.esperar()
        self.js("(T.BLER = null, true)")


class TestLeituraDoCaixa(Casos):
    """A leitura por IA do Caixa: o que volta vazio, o PDF com senha, o banco que não está cadastrado, o pagamento da
    fatura, o que parece repetido, a fatura do e-mail ligada a um fixo e o Salvar com as linhas que ficaram."""

    def setUp(self):
        self.abrir(base(
            bancos=BANCOS,
            recorrencias=[{"id": "r-nuvem", "tipo": "despesa", "descricao": "Nuvem Sol", "valor": 30, "dia": 5, "categoria": "c-assinaturas", "conta": "k-ana",
                           "cartao": True, "inicio": "2026-01"}],
            lancamentos=[{"id": "l1", "tipo": "despesa", "descricao": "Feira", "valor": 10, "data": "2026-11-01", "categoria": "c-mercado", "pago": True},
                         {"id": "m1", "tipo": "despesa", "descricao": "Nuvem Sol", "valor": 30, "data": "2026-11-05", "categoria": "c-assinaturas", "pago": True,
                          "recorrencia": "r-nuvem", "competencia": "2026-11"}],
            investimentos=[{"id": "i1", "nome": "CDB Azul", "tipo": "cdb", "banco": "b-azul", "valor": 1000, "data_valor": "2026-11-02", "indexador": "cdi_pct",
                            "taxa": 100, "liquidez": "diaria", "titular": "meu"}]))
        self.js("(window.__apiAntes = window.__apiAntes || Object.assign({}, T.api), Object.assign(T.api, window.__apiAntes), true)")

    def ias(self, **campos):
        self.js("""(T.IAS = Object.assign({ dica: 'caixa', etapa: 'entrada', rec: 'off', arquivo: null, texto: 'x', erro: '', conta: '', cartao: false, situacao: 'auto',
            futuras: true, ouvido: '', saldos: false, pessoa: '', soInvest: false, so: '', itens: [], invs: [] }, a), true)""", campos)

    def test_o_que_volta_vazio_e_o_pdf_com_senha(self):
        for campos, msg in (({"saldos": True}, "A IA não encontrou nenhum saldo"), ({"soInvest": True}, "A IA não encontrou investimento"), ({}, "A IA não")):
            self.ias(**campos)
            self.js("T.iaResultado(a)", {"lancamentos": [{"tipo": "despesa", "valor": 1}]} if campos else {})
            self.assertIn(msg, self.js("T.IAS.erro"))
            self.assertEqual(self.js("T.IAS.etapa"), "entrada")
        self.js("T.abrirIA('caixa')")
        self.esperar()
        self.js("""(Object.assign(T.IAS, { arquivo: { nome: 'fatura.pdf', pdf: true, dataUrl: 'data:,', paginas: ['a', 'b'] }, ouvido: 'x' }),
            T.api.iaLer = async () => { const e = new Error('O PDF tem senha.'); e.codigo = 'senha_pdf'; throw e; }, true)""")
        self.js("T.iaLer()")
        self.esperar()
        self.assertEqual(self.js("[T.IAS.pedeSenha, T.IAS.erro]"), [True, "O PDF tem senha."])
        self.assertIn("Senha do PDF", self.folha_texto())
        self.js("(T.IAS.senha = ' 1234 ', T.api.iaLer = async c => { window.__corpo = c; return {}; }, true)")
        self.js("T.iaLer()")
        self.esperar()
        self.assertEqual(self.js("[window.__corpo.senha, window.__corpo.guardar_senha, window.__corpo.anexos.length, window.__corpo.fala]"), ["1234", True, 2, None])
        self.js("(T.api.iaLer = async () => { throw new Error('Sem rede.'); }, true)")
        self.js("T.iaLer()")
        self.esperar()
        self.assertEqual(self.js("T.IAS.erro"), "Não consegui ler. Sem rede.")
        self.js("(T.api.iaLer = async () => { T.IAS = null; throw new Error('x'); }, true)")
        self.js("T.iaLer()")
        self.esperar()
        self.js("T.fecharFolha(true)")

    def test_conferencia_da_fatura(self):
        self.ias(fixoEmail="r-nuvem")
        self.js("""T.iaResultado({ lancamentos: [
            { tipo: 'despesa', descricao: 'Nuvem Sol', valor: 30, data: '2026-11-05', banco: 'Banco Laranja S.A.', cartao: true, categoria: 'c-que-saiu' },
            { tipo: 'despesa', descricao: 'Feira livre', valor: 10, data: '2026-11-02', banco: '', cartao: true },
            { tipo: 'receita', descricao: 'Pagamento online', valor: 500, data: '2026-11-03', banco: '', cartao: true },
            { tipo: 'receita', descricao: 'Estorno', valor: 5, data: '2026-11-03', banco: 'Banco Azul', cartao: false }] })""")
        it = self.js("T.IAS.itens.map(i => [i.conta, i.marcado, !!i.dup, !!i.desconsiderado, i.fixo || '', i.categoria])")
        self.assertEqual(self.js("T.IAS.bancoNovo"), "Banco Laranja S.A.")
        self.assertEqual(it[0], ["k-ana", False, True, False, "r-nuvem", "c-assinaturas"], "o fixo do e-mail já pago com o mesmo valor: parece lançado")
        self.assertEqual(it[1][1:3], [False, True], "parece repetido")
        self.assertEqual(it[2][1:4], [False, False, True], "o pagamento da fatura: desconsiderado")
        self.assertEqual(it[3][0], "k-ana", "o banco visto: a conta dele")
        self.js("T.abrirFolha(T.montarIA)")
        self.esperar()
        self.assertIn("Pagamentos desconsiderados", self.folha_texto())
        self.js("T.fecharFolha(true)")

    def test_1_192_o_estorno_lido_na_fatura(self):
        """1.192.0: o estorno que a IA lê na fatura vai para a fatura (desconta dela); o pagamento dela continua de fora."""
        self.ias()
        self.js("""T.iaResultado({ lancamentos: [
            { tipo: 'despesa', descricao: 'Tênis', valor: 500, data: '2026-10-20', banco: 'Banco Azul', cartao: true },
            { tipo: 'receita', descricao: 'Estorno tênis', valor: 120, data: '2026-10-22', banco: 'Banco Azul', cartao: true },
            { tipo: 'receita', descricao: 'Pagamento recebido', valor: 900, data: '2026-10-12', banco: 'Banco Azul', cartao: true },
            { tipo: 'receita', descricao: 'Pix da Ana', valor: 40, data: '2026-10-22', banco: 'Banco Azul', cartao: false }] })""")
        ver = lambda: self.js("T.IAS.itens.map(i => [T.iaNoCartao(i), !!i.desconsiderado])")  # noqa: E731
        certo = [[True, False], [True, False], [False, True], [False, False]]
        self.assertEqual(ver(), certo)
        self.js("(T.abrirFolha(T.montarIA), true)")
        self.esperar()
        self.assertEqual(self.js("[...document.querySelectorAll('#folhas select[data-iai=\"contasel\"]')].map(s => s.selectedOptions[0].textContent)")[:2],
                         ["Crédito · Banco Azul · Ana", "Estorno · Banco Azul · Ana"])
        self.clicar('#folhas [data-a="iac-conta"][data-v="k-verde"]')
        self.assertEqual([x[0] for x in ver()], [False] * 4, "uma conta sem cartão")
        self.clicar('#folhas [data-a="iac-conta"][data-v="k-ana"]')
        self.clicar('#folhas [data-a="iac-cartao"][data-v="1"]')
        self.assertEqual(ver(), certo, "de volta no cartão")
        self.js("T.salvarIA()")
        self.esperar()
        d = {l["descricao"]: l for l in self.dados()["lancamentos"]}
        self.assertEqual([(d[k]["cartao"], d[k]["pago"]) for k in ("Tênis", "Estorno tênis", "Pix da Ana")], [(True, False), (True, False), (False, True)])
        self.assertNotIn("Pagamento recebido", d)
        self.assertEqual(self.js("T.faturasDe(T.lancamentosEntre('2026-11', '2026-11')).filter(f => f.conta === 'k-ana').map(f => [f.dc, f.total])"),
                         [["2026-11-12", 500 - 120 + 30]], "o tênis menos o estorno, e a Nuvem Sol do mês")

    def test_saldos_e_salvar(self):
        self.ias(saldos=True, pessoa="meu", email="e1")
        self.js("T.iaResultado({ investimentos: [{ nome: 'CDB Azul', banco: 'Banco Azul', valor: 1200, aporte: 50, tipo: 'cdb', dono: '' }] })")
        self.assertEqual(self.js("[T.IAS.invs[0].aporte, T.IAS.invs[0].existente]"), [0, "i1"], "saldos: sem aporte, o investimento que já existe")
        self.js("(T.IAS.invs[0].marcado = false, T.salvarIA(), true)")
        self.assertEqual(self.js("T.IAS.etapa"), "revisao", "nada marcado: nada")
        self.js("""(T.IAS.invs[0].marcado = true, T.IAS.arquivo = { nome: 'print.png', pdf: false, dataUrl: 'data:,' },
            T.api.foto = async () => { throw new Error('x'); }, T.api.emailAcao = async () => ({ itens: [] }), true)""")
        self.js("T.salvarIA()")
        self.espera_aviso("1 saldo atualizado · aportes R$ 200")
        self.ias(email="e2")
        self.js("T.iaResultado({ lancamentos: [{ tipo: 'despesa', descricao: 'Pão', valor: 7, data: '2026-11-02' }, { tipo: 'despesa', descricao: 'Leite', valor: 6, data: '2026-11-02' }] })")
        self.js("(T.IAS.itens[1].marcado = false, T.api.emailResto = async (id, r) => { window.__resto = r; return { itens: [] }; }, true)")
        self.js("T.salvarIA()")
        self.espera_aviso("1 lançamento pela IA")
        self.pg.wait_for_function("() => !!window.__resto")
        self.assertEqual(self.js("window.__resto"), {"lancamentos": [1], "investimentos": [], "sem_fixo": False})


class TestToquesDiretos3(TestToquesDiretos):
    """Mais botões tocados direto, cada um com o que a tela de todo dia quase não deixa: o ajuste que não existe, a
    janela que fechou antes da resposta, a câmera e a galeria que voltam vazias, o Falar e a busca."""

    test_sem_janela_aberta = test_ia_desligada_e_relatorio = test_nova_despesa_e_categoria_nova = test_novo_investimento = None
    FUNCOES = ("escolherArquivo", "abrirCamera", "enviarFoto", "comecarFala", "terminarFala")

    def setUp(self):
        super().setUp()
        self.js("""(window.__apiAntes = window.__apiAntes || Object.assign({}, T.api),
            window.__fnAntes = window.__fnAntes || Object.fromEntries(a.map(k => [k, T[k]])), true)""", list(self.FUNCOES))

    def tearDown(self):
        self.js("(T.fecharFolha(true), Object.assign(T.api, window.__apiAntes), Object.entries(window.__fnAntes).forEach(([k, f]) => { T[k] = f; }), true)")
        super().tearDown()

    def test_ajustes_que_nao_existem(self):
        self.js("(T.S.lsel = new Set(['l1']), T.S.lselPodem = undefined, true)")
        self.tocar("lsel-todos")
        self.assertEqual(self.js("T.S.lsel ? T.S.lsel.size : 0"), 0, "nada para marcar: nada marcado")
        self.js("(T.S.lsel = null, T.render(), true)")
        self.js("T.persistir(d => { delete d.ajustes.email_de; delete d.ajustes.email_remetentes; d.ajustes.dicas_fora = ['Nuvem Sol']; })")
        self.esperar()
        self.tocar("email-de-rm", v="lojaazul.com")
        self.tocar("email-regra-rm", v="nuvemsol.com")
        self.tocar("dica-fora", v="Nuvem Sol")
        aj = self.dados()["ajustes"]
        self.assertEqual((aj["email_de"], aj["email_remetentes"], aj["dicas_fora"]), ([], [], ["Nuvem Sol"]))
        self.tocar("desc-abrir", v="l1")
        self.assertEqual(self.js("T.S.ui.descAberto"), "l1")
        self.tocar("desc-abrir", v="l1")
        self.assertIsNone(self.js("T.S.ui.descAberto"), "o mesmo de novo: fecha")
        self.js("(T.api.oportTestar = async () => ({ passam: 2 }), true)")
        self.tocar("op-testar")
        self.espera_aviso("Aviso enviado para o seu celular.")
        for k, v, campo, esperado in (("gIR", "1", "gIR", True), ("gSemBens", "", "gSemBens", False), ("gSel", "acoes", "gSel", "acoes"),
                                      ("gSel", "acoes", "gSel", None), ("gAgrup", "banco", "gSel", None)):
            self.tocar("g", k=k, v=v)
            self.assertEqual(self.js("T.S.ui[a]", campo), esperado, k)

    def test_abas_do_mais_com_a_pagina_rolada(self):
        self.js("(Object.assign(T.S.ui, { tab: 'mais', maisTela: 'config', maisAba: 'integracoes' }), T.render(), true)")
        self.esperar()
        self.js("(window.scrollTo(0, document.documentElement.scrollHeight), true)")
        self.tocar("mais-aba", v="integracoes")
        self.assertGreaterEqual(self.js("Math.round(document.querySelector('.mais-abas').getBoundingClientRect().top)"), 0, "as abas voltam para a tela")
        self.js("(T.BUSCA.config = 'senha', T.render(), true)")
        self.tocar("busca-x", v="config")
        self.assertFalse(self.js("T.temBusca('config')"))
        self.js("(T.BUSCA.memoria = 'x', true)")
        self.tocar("busca-x", v="memoria")  # sem o campo na tela: só esquece
        self.assertNotIn("memoria", self.js("Object.keys(T.BUSCA)"))
        self.js("(Object.assign(T.S.ui, { tab: 'agora', maisTela: '' }), T.render(), true)")

    def test_restaurar_com_uma_janela_aberta(self):
        self.js("(T.api.restaurarBackup = async () => { T.abrirIndice('cdi'); return T.clone(T.S.d); }, true)")
        self.tocar("bk-restaurar", v="b.json")
        self.clicar('#folhas [data-a="confirmar"]')
        self.espera_aviso("Backup restaurado")
        self.assertIsNone(self.folha(), "a janela que estava aberta fecha")

    def test_conta_e_desconto_do_lancamento(self):
        self.js("T.abrirLancamento('l1')")
        self.esperar()
        self.js("(T.LF.pagoMexido = true, true)")
        self.tocar("lf-conta", v="k-nenhuma")
        self.assertEqual(self.js("[T.LF.conta, T.LF.cartao, T.LF.pagoMexido]"), ["k-nenhuma", False, True], "editando: o que a pessoa mexeu fica")
        self.js("T.fecharFolha(true)")
        self.js("T.abrirLancamento(null, { tipo: 'receita' })")
        self.esperar()
        self.js("(T.LF.valor = 1000, T.LF.descontos = [{ id: 'x1', descricao: 'INSS', modo: 'valor', valor: 100 }], T.pintarFolha(), true)")
        self.tocar("lf-desc-modo", i="0", v="pct")
        self.assertEqual(self.js("[T.LF.descontos[0].modo, T.LF.descontos[0].valor]"), ["pct", 10])
        self.tocar("lf-desc-modo", i="0", v="valor")
        self.assertEqual(self.js("[T.LF.descontos[0].modo, T.LF.descontos[0].valor]"), ["valor", 100])

    def test_falar(self):
        self.js("(window.__fala = [], T.comecarFala = () => window.__fala.push('começa'), T.terminarFala = () => window.__fala.push('termina'), true)")
        self.js("(T.S.voz = { pronta: false }, true)")
        self.tocar("falar")
        self.assertIsNone(self.folha(), "sem a fala para texto: nada")
        self.tocar("ia-de", v="caixa", ini="voz")
        self.assertIsNone(self.folha())
        self.js("(T.S.voz = { pronta: true }, T.S.ui.tab = 'investimentos', true)")
        self.tocar("falar")
        self.assertEqual(self.js("T.IAS.dica"), "invest", "em Investimentos: os investimentos")
        self.js("T.fecharFolha(true)")
        self.js("(T.S.ui.tab = 'caixa', true)")
        self.tocar("falar")
        self.assertEqual(self.js("T.IAS.dica"), "caixa")
        self.tocar("ia-falar")
        self.js("(T.IAS.rec = 'on', true)")
        self.tocar("fala-mic")
        self.js("(T.IAS.rec = 'off', true)")
        self.tocar("fala-mic")
        self.js("(T.IAS.etapa = 'revisao', true)")
        self.tocar("ia-voltar")
        self.assertEqual(self.js("T.IAS.etapa"), "entrada")
        self.assertEqual(self.js("window.__fala"), ["começa", "começa", "começa", "termina", "começa"])
        self.js("(T.S.ui.tab = 'agora', true)")

    def test_ler_da_galeria(self):
        self.js("(T.escolherArquivo = async () => null, true)")
        self.js("T.abrirLancamento(null, { tipo: 'despesa' })")
        self.esperar()
        self.tocar("ia-de", v="caixa", ini="arquivo")
        self.assertEqual(self.folha(), "Nova despesa", "desistiu da galeria: continua na Nova despesa")
        self.js("T.fecharFolha(true)")
        self.js("""(T.escolherArquivo = () => new Promise(r => { const c = document.createElement('canvas'); c.width = c.height = 4;
            c.toBlob(b => r(new File([b], 'print.png', { type: 'image/png' }))); }), true)""")
        self.tocar("ia-de", v="caixa", ini="arquivo")  # sem janela aberta: nada
        self.assertIsNone(self.folha())
        self.js("T.abrirLancamento(null, { tipo: 'despesa' })")
        self.esperar()
        self.tocar("ia-de", v="caixa", ini="arquivo")
        self.pg.wait_for_function("() => { const I = window.GERENCIA_TESTE.IAS; return !!(I && I.arquivo); }")
        self.assertEqual(self.js("T.IAS.arquivo.nome"), "print.png")

    def test_fotos_do_investimento(self):
        self.js("(T.abrirInvestimento(null), true)")
        self.esperar()
        self.js("(T.F.fotos = undefined, true)")
        self.tocar("f-foto-rm", v="a.jpg")
        self.assertEqual(self.js("T.F.fotos"), [])
        self.js("(T.F.fotos = undefined, T.escolherArquivo = async () => null, true)")
        self.tocar("f-foto-add")
        self.js("(T.escolherArquivo = async () => new File(['x'], 'a.jpg', { type: 'image/jpeg' }), T.enviarFoto = async () => 'n1.jpg', true)")
        self.tocar("f-foto-add")
        self.pg.wait_for_function("() => (window.GERENCIA_TESTE.F.fotos || []).length === 1")
        self.assertEqual(self.js("T.F.fotos"), ["n1.jpg"])
        self.js("(T.enviarFoto = async () => { throw new Error('Grande demais.'); }, true)")
        self.tocar("f-foto-add")
        self.espera_aviso("Não consegui enviar a imagem. Grande demais.")

    def test_conversa_camera_e_nova(self):
        self.js("T.abrirChat()")
        self.esperar()
        self.js("(T.abrirCamera = cb => { const c = T.CH; T.CH = null; cb(['data:,a']); T.CH = c; }, true)")
        self.tocar("ch-camera")
        self.assertEqual(self.js("T.CH.anexos"), [], "a conversa fechou antes da foto: nada")
        self.js("(T.abrirCamera = cb => cb(['data:,a', 'data:,b']), true)")
        self.tocar("ch-camera")
        self.assertEqual(self.js("T.CH.anexos.map(a => a.nome)"), ["Foto 1.jpg", "Foto 2.jpg"])
        self.js("(T.api.chatLimpar = async () => ({}), true)")
        self.tocar("ch-nova")
        self.pg.wait_for_function("() => window.GERENCIA_TESTE.CH && window.GERENCIA_TESTE.CH.msgs.length === 0")
        self.js("(T.api.chatLimpar = async () => { throw {}; }, true)")
        self.tocar("ch-nova")
        self.espera_aviso("Não consegui começar uma nova conversa. ")
        self.js("(T.api.chatLimpar = () => { T.fecharFolha(true); return Promise.resolve({ mensagens: [1] }); }, true)")
        self.tocar("ch-nova")
        self.esperar()
        self.assertIsNone(self.js("T.CH"))
        self.js("T.abrirChat()")
        self.esperar()
        self.js("(T.CH.editando = { lista: [...T.perguntasPadrao(), null, '  '] }, true)")
        self.tocar("ch-ed-pronto")
        self.assertEqual(self.js("T.perguntasChat()"), self.js("T.perguntasPadrao()"), "as de sempre: seguem a aba")
        self.js("(T.CH.editando = { lista: ['Quanto gastei?'], rascunho: ' Quanto sobra? ' }, true)")
        self.tocar("ch-ed-pronto")
        self.assertEqual(self.js("T.perguntasChat()"), ["Quanto gastei?", "Quanto sobra?"])
        self.js("(T.guardarPerguntas(null), true)")


class TestGraficosECartoes(Casos):
    """Os gráficos e os cartões de Integrações com o que a tela de todo dia quase não mostra: o gráfico fora da tela
    (sem largura), muitos meses, o histórico longo, tudo zerado; as cotações e o câmbio em cada estado, as contas com o
    cartão global, o Uso da IA sem um campo e o calendário com o começo e o fim."""

    INVS = [{"id": "i1", "nome": "CDB Azul", "tipo": "cdb", "banco": "b-azul", "conta": "k-ana", "valor": 1000, "data_valor": "2026-11-02",
             "indexador": "pre", "taxa": 10, "liquidez": "diaria", "titular": "meu"}]

    def setUp(self):
        self.abrir(base(bancos=BANCOS, investimentos=self.INVS))
        self.js("(window.__apiAntes = window.__apiAntes || Object.assign({}, T.api), Object.assign(T.api, window.__apiAntes), true)")

    def test_fluxo_e_saldo_fora_da_tela(self):
        serie = []
        for k in range(24):
            ym = f"{2025 + k // 12}-{k % 12 + 1:02d}"
            serie.append({"ym": ym, "ent": 0 if k == 3 else 1000 + k, "sai": 600, "apo": 0 if k % 2 else 100, "est": 50 if k >= 21 else 0,
                          "net": 300, "saldo": -200 + k * 30, "prev": k >= 21, "atual": False})
        self.js("""(s => { for (const id of ['ch-fluxo', 'ch-saldo']) { const d = document.createElement('div'); d.id = id; d.className = 'teste-graf'; d.hidden = true; document.body.prepend(d); }
            T.CACHE.fluxo = s; T.desenharFluxo(); T.desenharSaldo(); return true; })(a)""", serie)
        anos = self.js("[...document.querySelectorAll('#ch-fluxo svg text')].map(t => t.textContent)")
        self.assertIn("2026", anos, "muitos meses: o ano no lugar de janeiro")
        dicas = self.js("""(() => { const r = [];
            for (const id of ['ch-fluxo', 'ch-saldo']) { const el = document.getElementById(id);
              for (const [tipo, x] of [['pointerdown', 40], ['pointermove', 260]]) { el.dispatchEvent(new PointerEvent(tipo, { clientX: x })); r.push(el.querySelector('.tip').textContent); }
              el.dispatchEvent(new PointerEvent('pointerleave')); r.push(el.querySelector('.tip').style.display); }
            return r; })()""")
        self.assertIn("Entradas", dicas[0])
        self.assertIn("previsto", dicas[1], "o fim: os meses previstos")
        self.assertIn("Dia a dia (média)", dicas[1])
        self.assertEqual(dicas[2], "none")
        self.assertIn("em caixa", dicas[3])
        self.assertEqual(dicas[5], "none")
        curta = [{"ym": f"2026-{m:02d}", "ent": 0, "sai": 0, "apo": 0, "est": 0, "net": 0, "saldo": 0, "prev": m > 11, "atual": m == 11} for m in range(7, 13)]
        self.js("(T.CACHE.fluxo = a, T.desenharFluxo(), T.desenharSaldo(), true)", curta)
        self.assertIn("hoje-t", self.js("document.querySelector('#ch-saldo svg').innerHTML"))
        self.js("(document.querySelectorAll('.teste-graf').forEach(d => d.remove()), T.CACHE.fluxo = null, true)")

    def test_evolucao_com_historico_longo_e_tudo_zerado(self):
        hist = []
        dia = 0
        from datetime import date, timedelta
        d0 = date(2023, 1, 2)
        while d0 + timedelta(days=dia) < date(2026, 11, 1):
            hist.append({"d": (d0 + timedelta(days=dia)).isoformat(), "total": 500 + dia, "meu": 500 + dia, "terceiros": 0})
            dia += 7
        self.abrir(base(bancos=BANCOS, investimentos=self.INVS, historico=hist), ui={"tab": "investimentos", "gAnos": 5})
        self.esperar()
        d = self.js("document.querySelector('#ch-evo path.l-hist').getAttribute('d')")
        self.assertLessEqual(d.count("L"), 141, "o histórico longo vira no máximo 140 pontos")
        svg = self.pg.locator("#ch-evo svg")
        svg.click(position={"x": 60, "y": 100})
        self.assertIn("R$", self.texto("#ch-evo .tip"))
        zero = [dict(self.INVS[0], valor=0, taxa=0)]
        self.abrir(base(bancos=BANCOS, investimentos=zero), ui={"tab": "investimentos", "gAnos": 5})
        self.esperar()
        self.assertTrue(self.js("!!document.querySelector('#ch-evo svg')"), "tudo zerado: o gráfico continua")
        self.abrir(base(bancos=BANCOS, investimentos=self.INVS))

    def test_cotacoes_em_cada_estado(self):
        for c, esperado in (({"tem": True, "fim": "1234", "papeis": 1, "atualizado_em": "2026-11-02T09:00:00", "erro": "Limite da chave."},
                             "Chave 1234 · 1 investimento com código · atualizado em 02/11/2026Limite da chave."),
                            ({"tem": True, "fim": "1234", "papeis": 3}, "Chave 1234 · 3 investimentos com código · toque em Atualizar agora"),
                            ({"tem": True, "fim": "1234", "papeis": 0}, "Chave 1234 · nenhum investimento com código")):
            self.js("(T.S.cotacoes = a, true)", c)
            self.assertIn(esperado, self.html("T.cardCotacoes()"))
        self.assertTrue(self.js("(h => h.includes('data-a=\"cot-atualizar\" disabled'))(T.cardCotacoes())"), "sem código: nada para atualizar")
        self.js("(T.api.cotacoesMudar = async () => ({ tem: true, fim: '9', papeis: 0 }), true)")
        self.js("T.cotacoesAcao({ atualizar: true }, 'Cotações atualizadas')")
        self.espera_aviso("Cotações atualizadas")
        self.js("(T.S.cotacoes = undefined, true)")

    def test_cambio_e_contas_com_cartao_global(self):
        self.js("(T.S.cambio = { moedas: { XYZ: { valor: 2 }, USD: { valor: 5.4321, data: '2026-11-27' } } }, true)")
        self.assertEqual(self.html("T.linhaCambio('XYZ')"), "XYZ hoje: R$ 2,0000 · Banco Central")
        self.assertEqual(self.html("T.linhaCambio('USD')"), "Dólar hoje: R$ 5,4321 · Banco Central, 27/11")
        self.assertEqual(self.js("T.linhaCambio('EUR')"), "")
        self.js("(T.S.cambio = undefined, T.S.cambioPedido = null, T.api.cambio = async () => { throw new Error('x'); }, T.linhaCambio('USD'), true)")
        self.pg.wait_for_function("() => window.GERENCIA_TESTE.S.cambio !== undefined")
        self.assertEqual(self.js("T.S.cambio"), {"moedas": {}}, "sem resposta: sem câmbio")
        self.js("(T.carregarCambio(), true)")  # já pediu: não pede de novo
        self.js("(T.S.d.bancos.push({ id: 'b-sem', nome: 'Sem contas' }), true)")
        self.assertEqual(sorted(self.js("T.pessoasContas()")), ["Ana", "Beto"])
        self.js("(T.S.d.bancos.pop(), true)")
        self.js("(T.salvarSenhaNova(), true)")  # sem a janela: nada

    def test_uso_da_ia_sem_um_campo(self):
        for u in ({}, {"today": {"calls": 1}}):
            self.js("(T.S.uso = a, true)", u)
            self.assertIn("Sem dados de uso ainda.", self.html("T.cardUsoIA()"))
        self.js("(T.S.uso = { today: { calls: 0 }, week: { calls: 0 }, month: {}, days: [{ day: '2026-11-02', calls: 0 }] }, true)")
        h = self.html("T.cardUsoIA()")
        self.assertIn("Últimos pedidos", h)
        self.assertIn("Nenhum pedido.", h)
        self.assertNotIn("Últimos pedidos (", h)
        self.js("(T.S.uso = undefined, true)")

    def test_calendario_com_comeco_e_fim(self):
        textos = self.js("""(() => { const r = [];
            for (const [o, v] of [[{ mes: '2026-11', min: '2026-10-15', max: '2026-12-10' }, '2026-11-05'], [{ mes: '2026-11', min: '2026-11-01' }, ''],
                                  [{ mes: '2026-11', max: '2026-11-30' }, '2026-11-30'], [{ mes: '2026-11', meses: true, min: '2026-03-10', max: '2026-09-01' }, '2026-05-01'],
                                  [{ mes: '2026-11', meses: true, min: '2025-03-10' }, ''], [{ mes: '2026-11', meses: true, max: '2027-02-01' }, '2026-11-02'],
                                  [{ mes: '2026-11', meses: true }, '']]) {
              T.DC.dx = o; const d = document.createElement('div'); d.innerHTML = T.dcMes('dx', v);
              r.push(d.querySelectorAll('button[disabled]').length); }
            delete T.DC.dx; return r; })()""")
        self.assertEqual(textos[0], 0, "de 15 de outubro a 10 de dezembro: novembro inteiro vale, e os dois lados também")
        self.assertEqual(textos[2], 1, "até o fim de novembro: o próximo mês, não")
        self.assertGreater(textos[3], 0, "os meses fora: desligados")
        self.assertEqual(textos[6], 0)
        r = self.js("""(() => { const box = document.createElement('div'); box.dataset.dc = 'dy'; box.innerHTML = '<div class="lbl">Quando</div>'; box.hidden = true;
            document.body.appendChild(box); const r = [];
            T.dcPintar('dy'); r.push(box.children.length);  // sem as opções: nada
            T.DC.dy = { tipo: 'passado', min: '2027-01-10' }; T.dcPintar('dy'); r.push(!!box.querySelector('#dy'));
            document.getElementById('dy').remove();
            T.dcAcao('dc-cal', 'dy'); r.push(T.DC.dy.mes); T.dcAcao('dc-cal', 'dy'); r.push(T.DC.dy.mes);
            T.DC.dy = { tipo: 'passado', max: '2026-01-10' }; T.dcAcao('dc-cal', 'dy'); r.push(T.DC.dy.mes);
            T.dcEscolher('dy', '2026-01-05'); T.dcAcao('dc', 'dz', '2026-01-05');
            box.remove(); delete T.DC.dy; return r; })()""")
        self.assertEqual(r, [1, True, "2027-01", None, "2026-01"])


class TestJanelasComPouco(Casos):
    """As janelas com o que quase não aparece: o ditado da Conversa que volta vazio ou depois de a conversa mudar, as
    ações sem mensagens, a conferência dos saldos (o aporte sem o saldo, o nome igual ao do banco, a confiança baixa), o
    benefício em outra moeda e sem o total, e o lançamento de ajuste, o recebimento a confirmar e o parcelado sem vezes."""

    INVS = [{"id": "i1", "nome": "CDB Azul", "tipo": "cdb", "banco": "b-azul", "valor": 1000, "data_valor": "2026-11-02", "indexador": "cdi_pct",
             "taxa": 100, "liquidez": "diaria", "titular": "meu"},
            {"id": "i2", "nome": "LCI Verde", "tipo": "lci", "banco": "b-verde", "valor": 500, "data_valor": "2026-11-02", "indexador": "cdi_pct",
             "taxa": 90, "liquidez": "vencimento", "titular": "meu", "vencimento": "2027-05-01"}]

    def setUp(self):
        bancos = [dict(b) for b in BANCOS] + [{"id": "b-torto", "nome": "Banco Torto", "cor": "nada", "obs": "",
                                                 "contas": [{"id": "k-torto", "pessoa": "Ana", "cartao": False, "fechamento": "", "vencimento": ""}]}]
        self.abrir(base(
            bancos=bancos, investimentos=self.INVS,
            categorias=[{"id": "c-mercado", "nome": "Mercado", "cor": "#2f9e44"}, {"id": "c-torta", "nome": "Torta", "cor": "azul"}],
            recorrencias=[{"id": "r-luz", "tipo": "despesa", "descricao": "Luz", "valor": 90, "dia": 10, "categoria": "c-mercado", "inicio": "2026-01",
                           "vinculo": "r-sumiu"}],
            lancamentos=[{"id": "a1", "tipo": "despesa", "descricao": "Ajuste de saldo", "valor": 3, "data": "2026-11-01", "pago": True, "ajuste": True},
                         {"id": "e1", "tipo": "receita", "descricao": "Salário", "valor": 3000, "data": "2026-11-05", "pago": False}],
            beneficios=[{"id": "be1", "nome": "Crédito na loja", "origem": "conta:k-ana", "tipo": "saldo", "moeda": "EUR", "renova": "nunca",
                         "desde": "2026-01-01", "validade": "", "usos": [{"id": "u1", "data": "2026-03-01", "qtd": 2}, {"id": "u2", "data": "nada", "qtd": 1}]},
                        {"id": "be2", "nome": "Sala VIP", "origem": "conta:k-ana", "tipo": "contagem", "total": 4, "renova": "mes", "desde": "2026-01-05",
                         "usos": []}]))
        self.js("(window.__apiAntes = window.__apiAntes || Object.assign({}, T.api), Object.assign(T.api, window.__apiAntes), window.__envAntes = window.__envAntes || T.enviarChat, T.enviarChat = window.__envAntes, true)")

    def test_ditado_da_conversa(self):
        self.js("(T.CHG = null, T.terminarDitado(), true)")  # sem gravar: nada
        self.js("T.abrirChat()")
        self.esperar()
        grav = "T.CHG = { stop: () => new Int16Array(T.VOZ_TAXA) }"
        self.js(f"(T.CH.rec = 'on', {grav}, T.api.vozTexto = async () => ({{}}), T.terminarDitado(), true)")
        self.pg.wait_for_function("() => window.GERENCIA_TESTE.CH.rec === 'off'")
        self.assertEqual(self.js("T.CH.erro"), "Não ouvi nada. Toque no microfone e fale.")
        self.js(f"(window.__env = [], T.enviarChat = (t, f) => window.__env.push([t, f]), {grav}, T.api.vozTexto = async () => ({{ texto: 'Quanto gastei?' }}), T.terminarDitado(), true)")
        self.pg.wait_for_function("() => window.__env.length === 1")
        self.assertEqual(self.js("window.__env"), [["Quanto gastei?", True]])
        self.js(f"({grav}, T.api.vozTexto = async () => {{ throw {{}}; }}, T.terminarDitado(), true)")
        self.pg.wait_for_function("() => window.GERENCIA_TESTE.CH.erro === 'Não consegui transcrever.'")
        for resp in ("async () => ({ texto: 'x' })", "async () => { throw new Error('x'); }"):
            self.js(f"(window.__ch = T.CH, {grav}, T.api.vozTexto = async () => {{ T.CH = Object.assign({{}}, window.__ch); return ({resp})(); }}, T.terminarDitado(), true)")
            self.pg.wait_for_function("() => window.GERENCIA_TESTE.CH !== window.__ch")
            self.esperar()
            self.js("(T.CH = window.__ch, true)")
        self.assertEqual(self.js("window.__env.length"), 1, "a conversa mudou: o que ouviu não vai")
        self.js("T.fecharFolha(true)")

    def test_acoes_da_conversa_sem_mensagens(self):
        self.assertIsNone(self.js("T.acaoChat('m1', 'lancamentos')"))
        self.js("T.abrirChat()")
        self.esperar()
        self.js("(T.CH.msgs = undefined, true)")
        self.assertIsNone(self.js("T.acaoChat('m1')"))
        self.js("(T.api.chatAcao = async () => null, T.marcarAcaoChat('m1', 'pagar'), true)")
        self.esperar()
        self.js("(T.CH.msgs = [{ id: 'm1', acoes: {} }], T.api.chatAcao = async () => ({ mensagens: [{ id: 'm2' }] }), T.marcarAcaoChat('m1', 'pagar'), true)")
        self.pg.wait_for_function("() => window.GERENCIA_TESTE.CH.msgs[0].id === 'm2'")
        self.js("T.fecharFolha(true)")

    def test_conferencia_dos_saldos(self):
        invs = [{"nome": "CDB Azul", "banco": "Banco Azul", "existente": "i1", "aporte": 50, "valor": 0, "marcado": True, "confianca": "baixa", "tipo": "cdb"},
                {"nome": "Banco Azul", "banco": "Banco Azul", "valor": 10, "marcado": False, "tipo": "cdb"},
                {"nome": "LCI Rosa", "banco": "", "valor": 5, "marcado": False, "dono": "Beto", "tipo": "lci", "vencimento": "2028-01-01"}]
        for saldos in (True, False):
            self.js("(T.IAS = { dica: 'invest', etapa: 'revisao', saldos: a[1], soInvest: false, pessoa: '', itens: [], invs: a[0] }, true)", [invs, saldos])
            h = self.html("T.revisaoInvest()")
            self.assertIn("Aplica R$ 50,00 em CDB Azul", h)
            self.assertIn("Confira os números", h)
            self.assertIn("Novo investimento de Beto", h)
        self.assertIn("vence 01/01/2028", h)
        self.js("""(T.IAS = { dica: 'invest', etapa: 'revisao', saldos: false, soInvest: true, pessoa: '', itens: [], arquivo: null,
            invs: [{ nome: 'LCI Verde', banco: 'Banco Verde', existente: 'i2', valor: 520, marcado: true, vencimento: '2029-01-01' },
                   { nome: 'CDB Azul', banco: 'Banco Azul', existente: 'i1', valor: 1100, marcado: true, vencimento: '2028-03-01', data_valor: '2026-11-01' }] }, T.salvarIA(), true)""")
        self.esperar()
        venc = {i["id"]: i.get("vencimento") for i in self.dados()["investimentos"]}
        self.assertEqual(venc, {"i1": "2028-03-01", "i2": "2027-05-01"}, "o vencimento lido entra só onde não havia")

    def test_beneficio_em_outra_moeda_e_sem_o_total(self):
        self.js("T.abrirBeneficio('be1')")
        self.esperar()
        t = self.folha_texto()
        self.assertIn("R$", t, "uma moeda que o app não tem: em reais")
        self.assertIn("Desde", t, "não renova: Desde")
        self.assertIn("Usos deste período", t)
        self.js("T.fecharFolha(true)")
        self.js("T.abrirBeneficio('be2')")
        self.esperar()
        self.assertIn("Renova a partir de", self.folha_texto())
        self.js("T.fecharFolha(true)")
        self.js("T.abrirVerBeneficios('conta:k-beto')")
        self.esperar()
        self.assertIn("Nenhum benefício. Toque em Identificar.", self.folha_texto())
        self.js("T.fecharFolha(true)")

    def test_ajuste_recebimento_a_confirmar_e_parcelado(self):
        self.js("T.abrirLancamento('a1')")
        self.esperar()
        self.assertEqual(self.folha(), "Ajuste de saldo")
        self.js("T.fecharFolha(true)")
        self.js("T.abrirLancamento('e1')")
        self.esperar()
        self.js("(T.LF.confirmando = true, T.pintarFolha(), true)")
        self.assertEqual(self.folha(), "Confirmar recebimento")
        self.js("T.fecharFolha(true)")
        self.js("T.abrirLancamento('v:r-luz:2026-11')")
        self.esperar()
        self.assertIn("descontado de um recebimento", self.folha_texto(), "o recebimento que sumiu: um recebimento")
        self.js("T.fecharFolha(true)")
        self.js("T.abrirLancamento(null, { tipo: 'despesa' })")
        self.esperar()
        self.js("(T.LF.repete = 'parcelado', T.LF.vezes = '', T.LF.valor = 100, T.pintarFolha(), true)")
        self.assertIn("Valor total", self.folha_texto())
        cores = self.js("[...document.querySelectorAll('#folhas [data-a=\"lf-set\"][data-k=\"categoria\"], #folhas [data-a=\"lf-conta\"]')].map(b => b.style.getPropertyValue('--c'))")
        self.assertIn("#B5B9C2", cores, "uma cor que não é cor: o cinza")
        self.js("T.fecharFolha(true)")


class TestSalvarComPouco2(Casos):
    """Mais Salvar com pouco: os bens sem as partes, o dinheiro, o banco que sumiu, a data de criação de antes, o
    servidor que recusa; as linhas do Caixa com o que quase não aparece e o programa de milhas sem a data do saldo."""

    def setUp(self):
        self.abrir(base(
            bancos=BANCOS,
            investimentos=[{"id": "i1", "nome": "CDB Azul", "tipo": "cdb", "banco": "b-azul", "valor": 1000, "data_valor": "2026-11-02", "indexador": "pre",
                            "taxa": 10, "liquidez": "diaria", "titular": "meu", "criado_em": "2025-01-02T10:00:00Z"}],
            lancamentos=[{"id": "a1", "tipo": "despesa", "descricao": "Ajuste de saldo", "valor": 3, "data": "2026-11-01", "pago": True, "ajuste": True,
                          "categoria": "c-mercado"}],
            beneficios=[{"id": "bm", "nome": "Voa Mais", "tipo": "milhas", "origem": "conta:k-ana", "pessoa": "Ana", "saldo": 1000,
                         "usos": [{"id": "u1", "data": "2026-10-01", "qtd": 100}, {"id": "u2", "data": "nada", "qtd": 5}]}]))
        self.js("(window.__apiAntes = window.__apiAntes || Object.assign({}, T.api), Object.assign(T.api, window.__apiAntes), true)")

    def tearDown(self):
        self.js("(T.fecharFolha(true), Object.assign(T.api, window.__apiAntes), true)")
        super().tearDown()

    def salvar_inv(self, campos, id=None):
        self.js("(T.abrirInvestimento(a), true)", id)
        self.esperar()
        self.js("(Object.assign(T.F, a), T.salvarInvestimento(), true)", campos)
        self.esperar()

    def test_investimento_mais_jeitos(self):
        self.salvar_inv({"tipo": "bens", "dividir": True, "partes": None, "nome": "Sofá"})
        self.assertEqual(self.js("T.F.erros.valor"), "Coloque o valor.", "dividido sem as partes: sem valor")
        self.js("T.fecharFolha(true)")
        self.salvar_inv({"tipo": "bens", "valor": 200, "nome": "Geladeira", "categoria_bem": ""})
        self.salvar_inv({"tipo": "dinheiro", "valor": 50, "nome": "", "banco": "b-azul"})
        self.salvar_inv({"tipo": "cdb", "valor": 10, "nome": "", "banco": "b-sumiu", "indexador": "pre", "taxa": 10})
        invs = self.dados()["investimentos"]
        self.assertEqual([(i["categoria_bem"], i["banco"]) for i in invs if i["tipo"] == "bens"], [("outros", "")])
        self.assertEqual([i["banco"] for i in invs if i["tipo"] == "dinheiro"], [""], "dinheiro: sem banco")
        self.assertEqual([i["nome"] for i in invs if i["valor"] == 10], ["CDB"], "o banco que sumiu: só o tipo")
        self.salvar_inv({"valor": 1100}, id="i1")
        self.assertEqual(self.dados()["investimentos"][0]["criado_em"], "2025-01-02T10:00:00Z", "a data de criação de antes fica")
        self.js("(T.api.save = async () => { throw new Error('Sem rede.'); }, true)")
        self.salvar_inv({"valor": 1200}, id="i1")
        self.assertEqual(self.folha(), "Editar investimento", "o servidor recusou: a janela fica")

    def test_ajuste_salvo_sem_categoria_e_servidor_recusa(self):
        self.js("T.abrirLancamento('a1')")
        self.esperar()
        self.js("(T.LF.valor = 4, T.salvarLanc(), true)")
        self.esperar()
        self.assertEqual(self.dados()["lancamentos"][0]["categoria"], "", "o ajuste não tem categoria")
        self.js("(T.api.save = async () => { throw new Error('Sem rede.'); }, true)")
        self.js("T.abrirLancamento(null, { tipo: 'despesa' })")
        self.esperar()
        self.js("(Object.assign(T.LF, { descricao: 'Pão', valor: 7, categoria: 'c-mercado' }), T.salvarLanc(), true)")
        self.esperar()
        self.assertEqual(self.folha(), "Nova despesa", "o servidor recusou: a janela fica")

    def test_linhas_do_caixa(self):
        linha = lambda l, f=False: self.html("T.linhaLanc(a[0], a[1], {})", [l, f])
        self.assertIn("Atrasada", linha({"id": "x", "tipo": "despesa", "descricao": "", "data": "2026-10-01", "pago": False}))
        self.assertIn("? ", linha({"id": "x", "tipo": "despesa", "descricao": "", "data": "2026-11-20", "pago": False}), "sem descrição: o ponto de interrogação")
        self.assertIn("descontado de recebimento", linha({"id": "x", "tipo": "despesa", "descricao": "INSS", "valor": 1, "desconto": True, "dc": "2026-11-05"}))
        self.assertIn("baixa com", linha({"id": "x", "tipo": "despesa", "descricao": "Luz", "valor": 1, "vinculo": "r-x", "dc": "2026-11-05"}))
        self.assertNotIn("baixa com", linha({"id": "x", "tipo": "receita", "descricao": "Extra", "valor": 1, "vinculo": "r-x", "dc": "2026-11-05"}))
        self.assertIn("Fatura", self.html("T.linhaFatura({ conta: 'k-sumiu', k: 'f:x', itens: [], dc: '2026-11-10', total: 0, pago: false })"))
        for ui, esperado in (({"cxPeriodo": "outro"}, [6, 6]), ({"cxPeriodo": "outro", "cxAtras": 1, "cxFrente": 1}, [1, 1]), ({"cxPeriodo": "outro", "cxAtras": 999}, [36, 0])):
            self.js("(Object.assign(T.S.ui, { cxAtras: undefined, cxFrente: undefined }, a), true)", ui)
            r = self.js("T.mesesFluxo()")
            if esperado[0] == 36:
                self.assertEqual(r[1], 0)
            else:
                self.assertEqual(r, esperado)
        self.js("(Object.assign(T.S.ui, { cxPeriodo: undefined, cxAtras: undefined, cxFrente: undefined }), true)")
        self.abrir(base(bancos=BANCOS, lancamentos=[{"id": "l9", "tipo": "despesa", "descricao": "Pão", "valor": 5, "data": "2026-09-01", "pago": True}]),
                   ui={"tab": "caixa", "cxModo": "lista", "cxFiltro": "nada"})
        self.esperar()
        self.assertIn("Nada com esse filtro", self.texto("#app"))

    def test_milhas_sem_a_data_do_saldo(self):
        self.js("(T.S.d.ajustes.ia = false, true)")
        self.js("T.abrirBeneficio('bm')")
        self.esperar()
        self.js("(T.FBEN.vencem_mais = [{ qtd: 100, data: '2027-01-01' }], T.pintarFolha(), true)")
        t = self.folha_texto()
        self.assertIn("Resgates depois do saldo", t, "sem a data do saldo: todo resgate conta")
        self.assertNotIn("Ler com IA", t, "sem a IA: sem o Ler com IA")
        self.js("(T.S.d.ajustes.ia = true, true)")


class TestFuncoesComPouco(Casos):
    """Funções da tela chamadas com o que quase não chega: a conversa que já está aberta ou muda antes da resposta, a
    origem de um benefício sem nome, as milhas com um lote vazio, a oportunidade de milhas, o item lido para revisar, o
    colar sem nada, a busca da Memória, a IA que não está pronta, o próximo nível lido e o Aplicar com o futuro."""

    def setUp(self):
        self.abrir(base(
            bancos=BANCOS,
            investimentos=[{"id": "i1", "nome": "CDB Azul", "tipo": "cdb", "banco": "b-azul", "valor": 1000, "data_valor": "2026-11-02", "indexador": "pre",
                            "taxa": 10, "liquidez": "diaria", "titular": "meu"}],
            beneficios=[{"id": "bm", "nome": "Voa Mais", "tipo": "milhas", "origem": "conta:k-ana", "pessoa": "Ana", "saldo": 1000, "usos": []}]))
        self.js("(window.__apiAntes = window.__apiAntes || Object.assign({}, T.api), Object.assign(T.api, window.__apiAntes), true)")

    def tearDown(self):
        self.js("(T.fecharFolha(true), Object.assign(T.api, window.__apiAntes), T.S.ia = undefined, true)")
        super().tearDown()

    def test_conversa_aberta_e_que_muda(self):
        self.js("(T.api.chat = async () => ({}), T.abrirChat(), true)")
        self.esperar()
        self.assertEqual(self.js("T.CH.msgs"), [])
        self.js("(window.__ch = T.CH, T.abrirChat(), true)")  # já aberta: nada
        self.assertTrue(self.js("T.CH === window.__ch"))
        self.js("T.fecharFolha(true)")
        self.js("(T.api.chat = async () => { throw {}; }, T.abrirChat(), true)")
        self.pg.wait_for_function("() => window.GERENCIA_TESTE.FALTA.has('chat')")
        self.assertEqual(self.js("T.FALTA.get('chat').texto"), "Não consegui abrir a conversa.")
        self.js("T.fecharFolha(true)")
        for resp in ("async () => { T.fecharFolha(true); return { mensagens: [1] }; }", "async () => { T.fecharFolha(true); throw new Error('x'); }"):
            self.js(f"(T.api.chat = {resp}, T.abrirChat(), true)")
            self.esperar()
            self.assertIsNone(self.js("T.CH"))
            self.assertFalse(self.js("T.FALTA.has('chat')"))
        self.assertEqual(self.js("T.fmtIA(null)"), "")

    def test_origem_milhas_e_oportunidade(self):
        d = {"recorrencias": [{"id": "r1", "tipo": "despesa", "descricao": "", "valor": 1, "dia": 5, "inicio": "2026-01"}],
             "bancos": [{"id": "b0"}, {"id": "b1", "nome": "", "contas": [{"id": "k1", "pessoa": "", "nivel": "Gold"}, {"id": "k2", "pessoa": "Ana", "cartao": True, "cartao_nivel": "Black"}]}]}
        o = self.js("[T.origemBeneficio({ origem: 'fixo:r1' }, a), T.origemBeneficio({ origem: 'conta:k1' }, a), T.origemBeneficio({ origem: 'conta:k2' }, a)]", d)
        self.assertEqual([x["nome"] for x in o], ["Fixo", "Banco · Gold", "Banco · Ana · Black"])
        m = self.js("T.milhasDe({ saldo: 1000, saldo_em: '2026-10-01', usos: [null, { data: '2026-09-01', qtd: 5 }, { data: '2026-10-05', qtd: 100 }], vencem: [null, { qtd: 50, data: '2027-01-01' }] })")
        self.assertEqual(m["saldo"], 900, "só os resgates depois do saldo")
        for meta in ({"id": "mt", "tipo": "milhas", "milhas": "bm", "ganha": "Ouro", "valor": 500},
                     {"id": "mt2", "tipo": "milhas", "milhas": "bm", "ganha": "Diamante", "valor": 5000},
                     {"id": "mt3", "tipo": "plano", "origem": "conta:k-ana", "ganha": "Sala VIP", "valor": 0, "plano": "Plus"}):
            self.assertIn(meta["ganha"], self.html("T.linhaMeta(a)", meta))

    def test_item_lido_para_revisar(self):
        for r, tem, nao in (({"existente": "i1", "valor": 0, "indexador": "poupanca", "tipo": "poupanca", "liquidez": "diaria"}, "Saldo de agora", "Taxa ("),
                            ({"valor": 10, "indexador": "pre", "tipo": "cdb", "taxa": 0, "liquidez": "vencimento"}, "Valor de hoje", None),
                            ({"valor": 10, "indexador": "pre", "tipo": "cdb", "liquidez": "vencimento"}, "Taxa (", None)):
            self.js("(T.IAS = { edit: { r: a } }, true)", r)
            h = self.html("T.revisarItemHTML().corpo")
            self.assertIn(tem, h)
            if nao:
                self.assertNotIn(nao, h)
        self.assertEqual(self.js("(T.IAS = { edit: { r: a } }, (h => h.match(/id=\"iae-taxa\"[^>]*value=\"([^\"]*)\"/)[1])(T.revisarItemHTML().corpo))",
                                 {"valor": 10, "indexador": "pre", "tipo": "cdb", "taxa": 0}), "0")
        self.js("(T.IAS = null, true)")

    def test_colar_soltar_e_buscar(self):
        self.js("(document.dispatchEvent(new Event('paste')), true)")  # sem nada colado: nada
        self.assertFalse(self.js("!!T.blerSolta()"))
        self.js("T.abrirLerBeneficios('conta:k-ana')")
        self.esperar()
        self.assertTrue(self.js("!!T.blerSolta()"))
        self.assertTrue(self.js("!!T.podeSoltar()"))
        self.js("(T.BLER.etapa = 'revisao', true)")
        self.assertFalse(self.js("!!T.blerSolta()"))
        self.js("(T.BLER.etapa = 'entrada', T.blerPegarArquivo(null), true)")
        self.esperar()
        self.js("T.fecharFolha(true)")
        r = self.js("""(() => { const d = document.createElement('div'); d.hidden = true;
            d.innerHTML = '<input data-busca="mem"><input data-busca="outra">'; document.getElementById('app').appendChild(d);
            T.BUSCA.mem = 'x'; T.aplicarBuscas(); const r = d.querySelectorAll('input').length; d.remove(); delete T.BUSCA.mem; return r; })()""")
        self.assertEqual(r, 2)
        self.js("(Object.assign(T.S.ui, { tab: 'mais', maisTela: 'config' }), T.render(), true)")
        self.esperar()
        self.pg.fill('#app input[data-busca="config"]', "senha")
        self.esperar()
        self.assertTrue(self.js("!!document.querySelector('#app .mais-painel.config-tudo')"), "o primeiro caractere: os cartões de todas as abas")
        self.pg.fill('#app input[data-busca="config"]', "senhas")
        self.pg.fill('#app input[data-busca="config"]', "")
        self.esperar()
        self.js("(Object.assign(T.S.ui, { tab: 'agora', maisTela: '' }), T.render(), true)")

    def test_ia_que_nao_esta_pronta(self):
        self.js("(T.S.ia = { pronta: false }, T.abrirIA('caixa'), true)")
        self.esperar()
        self.assertIn("A IA não está pronta.", self.folha_texto())
        self.js("T.fecharFolha(true)")
        self.js("T.abrirLerBeneficios('conta:k-ana')")
        self.esperar()
        self.assertIn("A IA não está pronta.", self.folha_texto())
        self.js("""(Object.assign(T.BLER, { etapa: 'revisao', itens: [], metas: [], memoria: true, proximo: { nivel: 'Black', valor: 50000, on: true } }), T.pintarFolha(), true)""")
        self.assertEqual(self.folha(), "Próximo nível encontrado")
        self.assertIn("Do que a IA achou na internet sobre Banco Azul · Ana", self.folha_texto())
        self.js("""(Object.assign(T.BLER, { origem: '', metas: [{ ganha: 'Sala VIP', tipo: 'investido', valor: 1, on: true }] }), T.pintarFolha(), true)""")
        self.assertEqual(self.folha(), "Oportunidades encontradas")
        self.assertIn("Próximo nível da conta", self.folha_texto())

    def test_aplicar_com_o_futuro(self):
        self.js("(T.AP = { inv: 'sumiu' }, T.confirmarAplicar(), true)")  # o investimento sumiu: nada
        for ap in ({"inv": "i1", "modo": "valor", "valor": 10, "destino": "novo", "data": "2026-12-01", "conta": "k-ana"},
                   {"inv": "i1", "modo": "valor", "valor": 5, "destino": "novo"}):
            self.js("(T.AP = a, T.confirmarAplicar(), true)", ap)
            self.esperar()
        aps = [(l["valor"], l["pago"], l["conta"]) for l in self.dados()["lancamentos"] if l.get("aporte")]
        self.assertEqual(aps, [(10, False, "k-ana"), (5, True, "")], "para o futuro: a aplicar")


class TestMaisFuncoesComPouco(Casos):
    """Mais funções com o que quase não chega: o arquivo que não é imagem nem PDF, grande demais ou sem nome; o fixo
    lançado pela leitura; o remetente do e-mail; a oportunidade sem a origem; a conta paga pela Conversa que já não está
    em aberto; o exemplo da Conversa; os bancos sem nome e as Dicas em cada estado."""

    def setUp(self):
        self.abrir(base(
            bancos=BANCOS + [{"id": "b-sem", "nome": "", "cor": "nada", "obs": "", "contas": []}],
            investimentos=[{"id": "i1", "nome": "CDB Azul", "tipo": "cdb", "banco": "b-azul", "valor": 1000, "data_valor": "2026-11-02", "indexador": "pre",
                            "taxa": 10, "liquidez": "diaria", "titular": "meu"}],
            recorrencias=[{"id": "r-ap", "tipo": "despesa", "aporte": True, "descricao": "Aporte", "valor": 100, "dia": 20, "categoria": "c-investimentos", "inicio": "2026-01"}],
            lancamentos=[{"id": "l-pago", "tipo": "despesa", "descricao": "Feira", "valor": 10, "data": "2026-11-01", "pago": True, "categoria": "c-mercado"},
                         {"id": "l-luz", "tipo": "despesa", "descricao": "Luz", "data": "2026-11-12", "pago": False, "categoria": "c-mercado"}],
            metas=[{"id": "mt-1", "origem": "conta:k-ana", "tipo": "investido", "valor": 1000, "ganha": "Sala VIP"}]))
        self.js("(window.__apiAntes = window.__apiAntes || Object.assign({}, T.api), Object.assign(T.api, window.__apiAntes), true)")

    def tearDown(self):
        self.js("(T.fecharFolha(true), Object.assign(T.api, window.__apiAntes), true)")
        super().tearDown()

    def test_arquivo_para_a_ia(self):
        self.assertIsNone(self.js("T.arquivoIA(null)"))
        self.assertIsNone(self.js("T.arquivoIA(new File(['x'], 'nota.txt', { type: 'text/plain' }))"))
        self.assertEqual(self.aviso(), "Envie uma imagem ou um PDF.")
        self.assertIsNone(self.js("(() => { const f = new File(['x'], 'a.png', { type: 'image/png' }); Object.defineProperty(f, 'size', { value: 16 * 1024 * 1024 }); return T.arquivoIA(f); })()"))
        self.assertEqual(self.aviso(), "O arquivo passa de 15 MB, o máximo para a IA ler.")
        a = self.js("T.arquivoIA(new File(['%PDF-1.4'], '', { type: 'application/pdf' }))")
        self.assertEqual((a["nome"], a["pdf"]), ("arquivo.pdf", True), "sem nome: arquivo.pdf")

    def test_fixo_lancado_pela_leitura(self):
        d = {"recorrencias": [{"id": "r1", "tipo": "despesa", "descricao": "Nuvem", "valor": 0, "dia": 5, "inicio": "2026-01", "categoria": "c-x", "conta": ""}],
             "lancamentos": [{"id": "m", "tipo": "despesa", "recorrencia": "r1", "competencia": "2026-11", "conta": "k-ana", "categoria": "c-y", "pago": True,
                              "pulado": True, "valor": 1, "data": "2026-11-05"}]}
        r = self.js("""(d => { T.lancarNoFixo(d, { fixo: 'r1', valor: 30, data: '2026-11-06', conta: '', categoria: '' }, false, () => true);
            T.lancarNoFixo(d, { fixo: 'r1', fixoMes: '2026-12', valor: 31, data: '2026-12-06', conta: 'k-ana', categoria: '' }, true, () => false); return d; })(a)""", d)
        m = r["lancamentos"][0]
        self.assertEqual((m["valor"], m["conta"], m["categoria"], m["pago"], "pulado" in m), (30, "k-ana", "c-y", True, False), "o do mês: o que já tinha fica")
        self.assertEqual(r["recorrencias"][0]["valor"], 30, "o fixo sem valor fica com o lido")
        novo = r["lancamentos"][1]
        self.assertEqual((novo["competencia"], novo["valor"], novo["categoria"], novo["pago"]), ("2026-12", 31, "c-x", False))

    def test_remetente_do_email(self):
        self.js("(T.emailDeAdicionar(), true)")  # sem o campo: nada
        self.js("T.persistir(d => { delete d.ajustes.email_de; })")
        self.esperar()
        self.js("""(() => { const i = document.createElement('input'); i.id = 'email-de'; i.hidden = true; document.body.appendChild(i); i.value = 'Loja Azul <Contas@LojaAzul.com>';
            T.emailDeAdicionar(); i.value = ' @lojaazul.com '; T.emailDeAdicionar(); i.value = 'contas@lojaazul.com'; T.emailDeAdicionar(); i.value = ''; T.emailDeAdicionar(); i.remove(); return true; })()""")
        self.esperar()
        self.assertEqual(self.dados()["ajustes"]["email_de"], ["contas@lojaazul.com", "lojaazul.com"], "o mesmo de novo: uma vez só")

    def test_oportunidade_sem_a_origem(self):
        for tipo, msg in (("plano", "Escolha a assinatura."), ("gasto", "Escolha a conta."), ("investido", "Escolha a conta.")):
            self.js("(T.FMETA = { tipo: a, ganha: 'Sala VIP', valor: '100', origem: '' }, T.salvarMeta(), true)", tipo)
            self.assertEqual(self.aviso(), msg)
        self.js("(T.FMETA = { tipo: 'plano', ganha: 'Frete grátis', valor: '20', origem: 'fixo:r-ap', plano: ' Plus ', trecho: 'o trecho', periodo: 'ano' }, T.salvarMeta(), true)")
        self.esperar()
        m = self.dados()["metas"][-1]
        self.assertEqual((m["plano"], m["trecho"], m["periodo"]), ("Plus", "o trecho", "ano"))
        self.js("(T.FMETA = { id: 'mt-1', tipo: 'investido', ganha: 'Sala VIP', valor: '2000', origem: 'conta:k-ana' }, T.salvarMeta(), true)")
        self.esperar()
        self.assertEqual(self.dados()["metas"][0]["valor"], 2000)

    def test_pagar_pela_conversa(self):
        a = lambda i, v=0: {"lista": [{"id": i, "valor": v}], "m": {"id": "m1"}, "chave": "pagar"}
        self.js("T.pagarDoChat(a)", a("f:k-ana|2026-11-10"))
        self.assertEqual(self.aviso(), "Essa fatura não está mais em aberto.")
        for i in ("l-sumiu", "l-pago"):
            self.js("T.pagarDoChat(a)", a(i))
            self.assertEqual(self.aviso(), "Essa conta não está mais em aberto.")
        self.js("T.pagarDoChat(a)", a("v:r-ap:2026-11", 100))
        self.esperar()
        self.assertEqual(self.folha(), "Confirmar aporte", "o aporte: em qual investimento")
        self.js("T.fecharFolha(true)")
        self.js("(T.api.chatAcao = async () => ({}), true)")
        self.js("T.pagarDoChat(a)", a("l-luz"))
        self.esperar()
        self.assertEqual(self.folha(), "Confirmar pagamento", "1.202.5: sem valor na conta nem no pedido, pergunta quanto foi")
        self.js("T.fecharFolha(true)")
        self.js("T.pagarDoChat(a)", a("l-luz", 90))
        self.espera_aviso("Pagamento confirmado")
        luz = [l for l in self.dados()["lancamentos"] if l["id"] == "l-luz"][0]
        self.assertEqual((luz["pago"], luz["valor"]), (True, 90))

    def test_exemplo_da_conversa(self):
        self.assertIn("Luz", self.js("T.chatDemo('quais contas vencem?').texto"))
        r = self.js("T.chatDemo('paguei luz')")
        self.assertEqual(r["acoes"]["pagar"][0]["vencimento"], "2026-11-12", "sem o dc: a data")
        self.js("T.persistir(d => { d.lancamentos.forEach(l => { l.pago = true; }); d.recorrencias = []; })")
        self.esperar()
        self.assertEqual(self.js("T.chatDemo('a pagar').texto"), "Não tem conta a pagar nos próximos dias.")

    def test_bancos_sem_nome_e_dicas(self):
        self.js("(Object.assign(T.S.ui, { tab: 'mais', maisTela: 'bancos' }), T.render(), true)")
        self.esperar()
        self.assertIn("?", self.textos("#app .banco-row .ini"), "sem nome: o ponto de interrogação")
        self.js("(Object.assign(T.S.ui, { tab: 'agora', maisTela: '' }), T.render(), true)")
        self.js("T.persistir(d => { delete d.ajustes.dicas_fora; })")
        self.esperar()
        self.js("""(T.S.dicas = { atualizado: '2026-11-02T08:00:00', dolar: { valor: 5.4 }, assinaturas: [
            { descricao: 'Nuvem Sol', nome: '', valor: 30, status: 'caro', texto: 'O anual sai mais caro.', origem: 'lancamentos', freq_anual: true },
            { descricao: 'Spotify', nome: 'Spotify', valor: 20, status: 'ja_anual', texto: 'Já é anual.', conferido: '2026-11-01' }] }, true)""")
        h = self.html("T.cardDicasMais()")
        self.assertIn("R$ 30,00 por ano", h)
        self.assertIn("nas faturas", h)
        self.assertIn("Planos em dólar", h)
        self.assertNotIn("Mostrar dispensadas", h)
        self.js("(T.S.dicas = undefined, true)")


class TestToquesDiretos4(TestToquesDiretos):
    """Os últimos botões e campos tocados direto: o próximo nível lido, a galeria e a câmera da leitura dos benefícios,
    as listas que não existem, apagar as milhas e o banco sem contas, o banco novo sem cor livre e os campos de cada
    janela com o índice que não existe."""

    test_sem_janela_aberta = test_ia_desligada_e_relatorio = test_nova_despesa_e_categoria_nova = test_novo_investimento = None
    FUNCOES = ("escolherArquivo", "abrirCamera")

    def setUp(self):
        self.abrir(base(
            bancos=BANCOS + [{"id": "b-sem", "nome": "Banco Sem", "cor": "#3b82f6", "obs": ""}],
            lancamentos=[{"id": "l1", "tipo": "despesa", "descricao": "Diversos", "valor": 10, "data": "2026-11-01", "categoria": "c-outros", "pago": True}],
            beneficios=[{"id": "bm", "nome": "Voa Mais", "tipo": "milhas", "origem": "conta:k-ana", "pessoa": "Ana", "saldo": 1000, "usos": []}]))
        self.js("""(window.__fnAntes4 = window.__fnAntes4 || Object.fromEntries(a.map(k => [k, T[k]])), true)""", list(self.FUNCOES))

    def tearDown(self):
        self.js("(T.fecharFolha(true), Object.entries(window.__fnAntes4).forEach(([k, f]) => { T[k] = f; }), true)")
        super().tearDown()

    def digitar(self, ds, valor, tipo=None):
        return self.js(f"({DIGITAR})(a)", [ds, valor, tipo])

    def test_leitura_dos_beneficios(self):
        self.js("T.abrirLerBeneficios('conta:k-ana')")
        self.esperar()
        self.js("(T.BLER.proximo = null, true)")
        self.tocar("bler-prox")
        self.js("(T.BLER.proximo = { nivel: 'Black', valor: 1, on: true }, true)")
        self.tocar("bler-prox")
        self.assertFalse(self.js("T.BLER.proximo.on"))
        self.js("(T.escolherArquivo = async () => null, T.abrirCamera = cb => cb([]), true)")
        self.tocar("bler-arq")
        self.tocar("bler-cam")
        self.assertIsNone(self.js("T.BLER.arquivo"), "a galeria e a câmera sem nada: nada")

    def test_listas_que_nao_existem_e_apagar_milhas(self):
        self.js("T.abrirBeneficio('bm')")
        self.esperar()
        self.js("(T.FBEN.vencem_mais = undefined, T.FBEN.usos = undefined, true)")
        self.tocar("fmil-lote-rm", v="0")
        self.tocar("fben-uso-rm", v="u1")
        self.assertEqual(self.js("[T.FBEN.vencem_mais, T.FBEN.usos]"), [[], []])
        self.tocar("fben-excluir")
        self.assertEqual(self.folha(), "Apagar milhas?")
        self.clicar('#folhas [data-a="confirmar"]')
        self.espera_aviso("Milhas apagadas")
        self.assertEqual(self.dados()["beneficios"], [])
        self.js("T.abrirBanco('b-sem')")
        self.esperar()
        self.tocar("b-excluir")
        self.clicar('#folhas [data-a="confirmar"]')
        self.espera_aviso("Banco apagado")
        self.assertNotIn("b-sem", [b["id"] for b in self.dados()["bancos"]])
        self.tocar("nada-disso")  # um botão que o app não conhece: nada

    def test_banco_novo_sem_cor_livre(self):
        self.js("(T.abrirInvestimento(null), true)")
        self.esperar()
        self.js("(T.F.bancosNovos = T.CORES_BANCO.map((c, i) => ({ id: 'bx' + i, nome: 'X', cor: c })), true)")
        self.tocar("f-nb")
        self.assertEqual(self.js("T.F.novoBanco.cor === T.CORES_BANCO[0]"), True, "todas usadas: a primeira")

    def test_campos_com_o_indice_que_nao_existe(self):
        self.js("(T.abrirInvestimento(null), true)")
        self.esperar()
        self.js("(T.F.tipo = 'bens', T.F.dividir = true, T.F.partes = {}, T.pintarFolha(), true)")
        self.digitar({"fparte": "moveis"}, "")
        self.assertEqual(self.js("T.F.valor"), 0)
        self.js("T.fecharFolha(true)")
        self.js("T.abrirBanco('b-azul')")
        self.esperar()
        self.tocar("bc-nivel", k="nivel", i="9", v="Gold")  # uma conta que não há: nada
        self.tocar("bc-nivel", k="meta_nivel", i="0", v="Black")
        self.assertEqual(self.js("T.FB.contas[0].meta_nivel"), "Black")
        self.js("T.fecharFolha(true)")
        self.js("T.abrirLancamento(null, { tipo: 'receita' })")
        self.esperar()
        self.js("(T.LF.partes = [], T.LF.ligadosNovos = undefined, true)")
        self.digitar({"lfp": "valor", "i": "9"}, "1")
        self.digitar({"lfn": "0"}, True, "checkbox")
        self.js("T.fecharFolha(true)")
        self.js("T.abrirLancamento(null, { tipo: 'despesa' })")
        self.esperar()
        self.digitar({"lf": "descricao"}, "Diversos")
        self.assertEqual(self.js("T.LF.categoria"), "c-outros", "Outros não ensina; o igual dá a categoria dele")
        self.digitar({"lf": "descricao"}, "Qwzx")
        self.assertEqual(self.js("T.LF.categoria"), "")

    def test_conversa_escrevendo(self):
        self.js("T.abrirChat()")
        self.esperar()
        self.pg.fill('#folhas [data-ch="texto"]', "a")
        self.pg.fill('#folhas [data-ch="texto"]', "ab")
        self.assertFalse(self.js("document.querySelector('#folhas .ch-pri').disabled"))


class TestApiDaPrevia(Casos):
    """A api da prévia (sem servidor) com o que quase não chega: a chave da brapi, as senhas curtas, o histórico sem
    lista, a leitura dos saldos sem texto, a página de milhas sem https, a fala com outro motor e o e-mail sem o que
    sobrou."""

    def setUp(self):
        self.abrir(base(bancos=BANCOS))

    def test_cada_metodo(self):
        self.assertEqual(self.js("(T.api._brapi = 'abcd1234', T.api.cotacoes()).then(r => (T.api._brapi = '', r.fim))"), "••••1234")
        self.assertEqual(self.js("T.api.senhaNova('x', ' ').then(() => 'ok', e => e.message)"), "Digite a senha.")
        self.assertEqual(self.js("(T.api._senhas = undefined, T.api.senhaNova('Banco', '12')).then(r => r.senhas[0].fim)"), "••••")
        self.assertEqual(self.js("T.api.senhaApagar(T.api._senhas[0].id).then(r => r.senhas.length)"), 0)
        self.js("(T.api._senhas = undefined, T.api.senhaApagar('x'))")
        rev = self.js("T.api.state().then(d => d.rev)")
        self.assertEqual(self.js("T.api.save({ rev: a, substituir_historico: true }).then(d => d.historico.length)", rev), 0)
        self.assertEqual(self.js("T.api.iaLer({ saldos: true }).then(r => 'ok', e => e.message)") is not None, True)
        self.js("T.api.iaLer({ so_invest: true, texto: 'apliquei 50' })")
        self.js("T.api.iaLer({ so_invest: true, texto: 'nada' })")
        self.js("T.api.iaLer({}).then(() => 1, () => 1)")
        self.js("T.api.iaLer({ modo: 'invest', texto: 'pão' }).then(() => 1, () => 1)")
        r = self.js("T.api.milhasLer({ texto: 'voamais.com.br' }).then(r => r.url, e => e.message)")
        self.assertEqual(r, "https://voamais.com.br")
        self.js("(T.S.d.ajustes.voz_motor = 'stt.google_ai_stt', true)")
        self.assertEqual(self.js("T.api.vozStatus().then(r => r.selecionada)"), "stt.google_ai_stt")
        self.js("(delete T.S.d.ajustes.voz_motor, true)")
        self.js("(T.api._emails = [{ id: 'e1', resultado: {} }, { id: 'e2', resultado: { lancamentos: [{ descricao: 'Pão' }] } }], true)")
        self.js("T.api.emailResto('e1', { lancamentos: [], investimentos: [] }).then(() => 1, () => 1)")
        self.js("T.api.emailResto('e2', { lancamentos: [0], investimentos: [] }).then(() => 1, () => 1)")
        self.js("T.api.beneficiosLer({ origem: 'fixo:r1' }).then(() => 1, () => 1)")
        self.js("(T.api._emails = undefined, true)")
        self.js("T.persistir(d => { d.recorrencias.push({ id: 'r-sem', tipo: 'despesa', valor: 5, dia: 1, inicio: '2026-01' }); })")
        self.esperar()
        self.assertIn("assinaturas", self.js("T.api.dicas()"))


class TestUltimosCasos(Casos):
    """Os últimos casos: as ações da Conversa já feitas, o ícone de cada caixa de seleção, a foto da janela para saber
    se mudou, o Aplicar sem o investimento, a tela sem dados, o Uso da IA que não responde, a leitura do Caixa sem uma
    categoria do tipo e com o repetido sem data, e a leitura dos benefícios sem a origem."""

    def setUp(self):
        self.abrir(base(
            bancos=BANCOS,
            categorias=[{"id": "c-mercado", "nome": "Mercado", "cor": "#2f9e44", "tipo": "despesa"}],
            investimentos=[{"id": "i1", "nome": "CDB Azul", "tipo": "cdb", "banco": "b-azul", "valor": 1000, "data_valor": "2026-11-02", "indexador": "pre",
                            "taxa": 10, "liquidez": "diaria", "titular": "meu"}],
            recorrencias=[{"id": "r-nuvem", "tipo": "despesa", "descricao": "Nuvem Sol", "valor": 30, "dia": 5, "categoria": "c-mercado", "inicio": "2026-01"}],
            lancamentos=[{"id": "l1", "tipo": "despesa", "descricao": "Pão", "valor": 7, "data": "", "categoria": "c-mercado", "pago": True},
                         {"id": "m1", "tipo": "despesa", "descricao": "Nuvem Sol", "data": "2026-11-05", "categoria": "c-mercado", "pago": True,
                          "recorrencia": "r-nuvem", "competencia": "2026-11"}],
            beneficios=[{"id": "bv", "nome": "Sala VIP", "tipo": "contagem", "total": 1, "renova": "ano", "desde": "2026-01-01", "usos": []}]))
        self.js("(window.__apiAntes = window.__apiAntes || Object.assign({}, T.api), Object.assign(T.api, window.__apiAntes), true)")

    def tearDown(self):
        self.js("(T.fecharFolha(true), Object.assign(T.api, window.__apiAntes), true)")
        super().tearDown()

    def test_acoes_da_conversa(self):
        invs = [{"existente": "i1", "aporte": 50, "valor": 0}, {"existente": "i1", "valor": 1100}, {"nome": "LCI Rosa", "banco": "", "aporte": 20}]
        for feito in (True, False):
            h = self.html("T.linhasAcaoChat('investimentos', a[0], a[1])", [invs, feito])
            self.assertIn("Aplicar em CDB Azul", h)
            self.assertIn("Novo: LCI Rosa", h)
            self.assertEqual("hoje R$" in h, not feito, "feito: sem o de hoje")
        lanc = [{"descricao": "TV", "valor": 100, "data": "2026-11-02", "parcelas_total": 10, "parcela_atual": 1, "cartao": True, "categoria": "c-sumiu",
                 "situacao": "pendente", "tipo": "despesa"}]
        self.assertIn("TV · 1/10", self.html("T.linhasAcaoChat('lancamentos', a)", lanc))
        m = {"id": "m1", "acoes": {"pagar": [{"tipo": "fatura", "descricao": "Fatura", "vencimento": "2026-11-10", "valor": 10, "valor_conta": 10}],
                                   "lancamentos": lanc * 2, "investimentos": invs}, "estado": {"pagar": "dispensado"}}
        self.assertIn("Pagar fatura", self.html("T.cartaoAcaoChat(a, 'pagar')", m))
        self.assertIn("Deixado de lado", self.html("T.cartaoAcaoChat(a, 'pagar')", m))
        self.assertIn("Lançar 2", self.html("T.cartaoAcaoChat(a, 'lancamentos')", m))
        self.assertIn("Lançar", self.html("T.cartaoAcaoChat(a, 'lancamentos', 0)", m))

    def test_icones_e_foto_da_janela(self):
        r = self.js("""(() => { const f = window.__selectSheet && window.__selectSheet.icon; if (!f) return null;
            const s = k => { const e = document.createElement('select'); Object.assign(e.dataset, k); return e; };
            return [!!f(s({ iai: 'categoria' })), !!f(s({ iav: 'existente' })), !!f(s({ fbcs: 'nivel' })), f(s({}))]; })()""")
        if r is not None:
            self.assertEqual(r, [True, True, True, None])
        self.assertEqual(self.js("[T.iconeCampo(null), T.iconeFolha(undefined)]"), ["edit", "edit"])
        self.assertEqual(self.js("T.fotoFolha(null)"), "")
        f = self.js("""(() => { const d = document.createElement('div');
            d.innerHTML = '<div class="folha-corpo"><input type="checkbox" checked><input type="radio"><button class="sw on"></button><div class="chips"><button class="on">Tudo</button><button class="on" data-a="x" data-k="k"></button></div></div>';
            return T.fotoFolha(d); })()""")
        self.assertEqual(f, '[true,false,true,":Tudo","x:k"]')

    def test_aplicar_sem_o_investimento_e_tela_sem_dados(self):
        self.js("(T.AP = { inv: 'sumiu' }, true)")
        self.assertEqual(self.js("T.montarAplicar()"), {"titulo": "Aplicar", "corpo": ""})
        self.js("(T.AP = null, true)")
        self.js("(window.__d = T.S.d, T.S.d = null, T.render(), T.S.d = window.__d, true)")
        self.js("(T.api.iaUso = async () => { throw new Error('x'); }, T.S.uso = undefined, T.S.usoPedido = false, Object.assign(T.S.ui, { tab: 'mais', maisTela: 'config', maisAba: 'integracoes' }), T.render(), true)")
        self.pg.wait_for_function("() => document.querySelector('#uso-ia [data-a=\"falta-de-novo\"]')")
        self.assertEqual(self.js("[T.S.uso === undefined, T.FALTA.get('uso').texto]"), [True, "x"], "1.192.0: o que houve, e não «Sem dados de uso»")
        self.js("(Object.assign(T.S.ui, { tab: 'agora', maisTela: '' }), T.S.uso = undefined, T.render(), true)")

    def test_leitura_do_caixa_sem_categoria_do_tipo(self):
        self.js("""(T.IAS = { dica: 'caixa', etapa: 'entrada', rec: 'off', arquivo: null, texto: 'x', erro: '', conta: '', cartao: false, situacao: 'auto',
            futuras: true, ouvido: '', saldos: false, pessoa: '', soInvest: false, so: '', itens: [], invs: [], fixoEmail: 'r-nuvem' }, true)""")
        self.js("""T.iaResultado({ lancamentos: [{ tipo: 'receita', descricao: 'Pix da Ana', valor: 50, data: '2026-11-02' },
            { tipo: 'despesa', descricao: 'Nuvem Sol', valor: 30, data: '2026-11-05' }, { tipo: 'despesa', descricao: 'Pão', valor: 7, data: '' }] })""")
        it = self.js("T.IAS.itens.map(i => [i.categoria, !!i.dup])")
        self.assertEqual(it[0][0], "", "só o Salário, fixo (1.157.0): o Pix não vira salário, fica sem categoria")
        self.assertFalse(it[1][1], "o fixo do mês pago sem valor: não parece lançado")
        self.assertTrue(it[2][1], "sem data dos dois lados: hoje, parece repetido")
        self.js("(T.IAS = null, true)")

    def test_leitura_dos_beneficios_sem_a_origem(self):
        self.js("T.abrirLerBeneficios('')")
        self.esperar()
        self.js("(T.api.beneficiosLer = async () => ({ beneficios: [{ nome: 'Sala VIP', tipo: 'contagem', total: 1 }], oportunidades: [] }), T.BLER.texto = 'Sala VIP', T.blerLer(), true)")
        self.pg.wait_for_function("() => window.GERENCIA_TESTE.BLER && window.GERENCIA_TESTE.BLER.etapa === 'revisao'")
        self.assertEqual(self.js("[T.BLER.itens[0].ja, T.BLER.itens[0].on]"), [True, False], "o mesmo nome, sem origem dos dois lados: já existe")
        self.js("""(Object.assign(T.BLER, { troca: false, origem: 'conta:k-ana', proximo: null,
            itens: [{ nome: 'Cofre', tipo: 'saldo', moeda: 'USD', on: true }, { nome: 'Vale', tipo: 'contagem', on: true }],
            metas: [{ tipo: 'investido', ganha: 'Sala', on: true }] }), T.salvarLerBeneficios(), true)""")
        self.esperar()
        bs = {b["nome"]: b for b in self.dados()["beneficios"]}
        self.assertEqual((bs["Cofre"]["moeda"], bs["Cofre"]["total"], bs["Vale"]["total"]), ("USD", 0, 0))
        self.assertEqual(self.dados()["metas"][-1]["valor"], 0)


class TestMaisUltimos(Casos):
    """Mais casos do fim: as versões sem a data e com cada motivo, o e-mail sem o resultado, a linha ligada sem nada, as
    oportunidades com o aviso a cada tantos dias, a origem que sumiu, o remetente sem a categoria de despesa e sem as
    regras, os saldos com o arquivo e o erro, o investimento de um tipo que não existe, a conferência com o cartão sem
    cor e o recebimento com os descontos novos."""

    def setUp(self):
        self.abrir(base(
            bancos=BANCOS + [{"id": "b-torto", "nome": "Banco Torto", "cor": "nada", "obs": "",
                              "contas": [{"id": "k-torto", "pessoa": "Beto", "cartao": True, "cartao_nivel": "Black", "fechamento": 1, "vencimento": 10}]},
                             {"id": "b-vazio", "nome": "Banco Vazio", "cor": "#3b82f6", "obs": ""}],
            categorias=[{"id": "c-salario", "nome": "Salário", "cor": "#2f9e44", "tipo": "receita"}],
            lancamentos=[{"id": "p1", "tipo": "despesa", "descricao": "TV", "valor": 100, "data": "2026-11-02", "pago": False, "grupo": "g1"}],
            ajustes={"op_aviso": True, "op_dias": 3}))
        self.js("(window.__apiAntes = window.__apiAntes || Object.assign({}, T.api), Object.assign(T.api, window.__apiAntes), true)")

    def tearDown(self):
        self.js("(T.fecharFolha(true), Object.assign(T.api, window.__apiAntes), true)")
        super().tearDown()

    def test_versoes_em_cada_jeito(self):
        self.js("""(T.api.versoes = async () => [{ nome: 'v1.json', investimentos: 1, total: 10, motivo: 'antes-de-importar' },
            { nome: 'v2.json', quando: '2026-11-01T10:00:00', investimentos: 2, total: 20, motivo: 'antes-de-apagar' }], T.abrirVersoes(), true)""")
        self.esperar()
        t = self.folha_texto()
        self.assertIn("v1.json", t, "sem a data: o nome")
        self.assertIn("antes de importar", t)
        self.assertIn("antes de começar do zero", t)
        self.js("T.fecharFolha(true)")
        self.js("(T.api.versoes = async () => [], T.abrirVersoes(), true)")
        self.esperar()
        self.assertIn("Nenhuma versão anterior. A primeira aparece depois que você mudar alguma coisa.", self.folha_texto())
        self.js("T.fecharFolha(true)")
        self.js("(T.api.versoes = async () => { throw new Error('Sem acesso.'); }, T.abrirVersoes(), true)")
        self.esperar()
        self.assertIn("Sem acesso.", self.folha_texto())

    def test_pedacos_com_pouco(self):
        self.assertEqual(self.js("T.resumoEmail({})"), "0 investimentos")
        self.assertEqual(self.js("T.resumoEmail({ resultado: { lancamentos: [{ tipo: 'despesa', descricao: 'Pão', valor: 1 }] } })"), "1 lançamento")
        h = self.html("T.linhaLigada({ id: 'x', descricao: '', pago: true })")
        self.assertIn("?", h)
        self.assertIn("Sem categoria", h)
        self.assertIn("a cada 3 dias", self.html("T.opcoesOport()"))
        # 1.135.0: conta é conta (Banco · Pessoa, sem o cartão); a conta que saiu continua, marcada
        o = self.js("(() => { const d = document.createElement('div'); d.innerHTML = T.chipsContas('conta:k-sumiu', 'fben-origem'); return [...d.querySelectorAll('button')].map(b => [b.dataset.v, b.textContent, b.getAttribute('aria-checked')]); })()")
        self.assertEqual(o[-1], ["conta:k-sumiu", "Conta apagada", "true"])
        self.assertIn(["conta:k-torto", "Banco Torto · Beto", "false"], o)
        self.assertEqual(self.js("T.fixosBen('fixo:r-sumiu').slice(-1)"), [["fixo:r-sumiu", "Fixo apagado"]], "o fixo que saiu também continua")

    def test_remetente_sem_categoria_de_despesa(self):
        self.js("""(T.FREM = { acao: 'fixo', fixo: 'novo', novoNome: ' Loja Azul ', de: 'lojaazul.com', end: 'contas@lojaazul.com', dom: 'lojaazul.com',
            dia: 5, ym: 'x', estado: 'feito', id: 'e1' }, T.persistir(d => { delete d.ajustes.email_remetentes; }), true)""")
        self.esperar()
        self.js("(T.salvarRemetente(), true)")
        self.esperar()
        d = self.dados()
        r = [x for x in d["recorrencias"] if x["descricao"] == "Loja Azul"][0]
        self.assertEqual((r["categoria"], r["inicio"]), ("", "2026-11"), "sem categoria de despesa: nenhuma; o mês que não é mês: o de agora")
        self.assertEqual(d["ajustes"]["email_remetentes"], [{"de": "lojaazul.com", "acao": "fixo", "fixo": r["id"]}])
        self.js("(T.api.save = async () => { throw new Error('Sem rede.'); }, T.FREM = { acao: 'nunca', de: 'x.com', end: 'a@x.com', dom: 'x.com' }, T.salvarRemetente(), true)")
        self.esperar()

    def test_saldos_com_arquivo_e_erro(self):
        self.js("(T.abrirIA('invest', null, { saldos: true, pessoa: 'varios' }), true)")
        self.esperar()
        self.js("(Object.assign(T.IAS, { arquivo: { nome: 'print.png', pdf: false, dataUrl: 'data:,' }, erro: 'Não deu.' }), T.pintarFolha(), true)")
        t = self.folha_texto()
        self.assertIn("Não deu.", t)
        self.assertIn("print.png", t)

    def test_investimento_de_tipo_que_nao_existe(self):
        self.js("(T.abrirInvestimento(null), true)")
        self.esperar()
        self.js("(Object.assign(T.F, { tipo: 'xx', indexador: 'xx' }), T.pintarFolha(), true)")
        self.assertTrue(self.js("!!document.querySelector('#folhas [data-dobra=\"inv-tipo\"]')"))

    def test_conferencia_com_cartao_sem_cor(self):
        self.js("""(T.IAS = { dica: 'caixa', etapa: 'entrada', rec: 'off', arquivo: null, texto: 'x', erro: '', conta: '', cartao: false, situacao: 'pago',
            futuras: true, ouvido: '', saldos: false, pessoa: '', soInvest: false, so: '', itens: [], invs: [] }, true)""")
        self.js("T.iaResultado({ lancamentos: [{ tipo: 'despesa', descricao: 'TV', valor: 100, data: '2026-11-02', parcela_atual: 1, parcelas_total: 10, cartao: true, banco: 'Banco Torto' }] })")
        self.js("T.abrirFolha(T.montarIA)")
        self.esperar()
        t = self.folha_texto()
        self.assertIn("Lançar as próximas parcelas", t)
        self.assertIn("parcela 1/10", t)

    def test_recebimento_com_descontos_novos_e_apagar_parcela(self):
        self.js("T.abrirLancamento(null, { tipo: 'receita' })")
        self.esperar()
        self.js("""(Object.assign(T.LF, { descricao: 'Salário', valor: 1000, categoria: 'c-salario', conta: '', data: '2026-11-02',
            ligadosNovos: [{ sel: true, valor: 10, descricao: 'Luz', categoria: '' }] }), T.salvarLanc(), true)""")
        self.esperar()
        luz = [l for l in self.dados()["lancamentos"] if l["descricao"] == "Luz"][0]
        self.assertEqual((luz["categoria"], luz["conta"], luz["valor"]), ("", "", 10))
        self.js("T.abrirLancamento('p1')")
        self.esperar()
        self.js("T.excluirLanc()")
        self.esperar()
        self.assertEqual(self.folha(), "Apagar parcela")
        self.assertIn("parcela .", self.folha_texto().replace("  ", " "))


class TestFechamento(Casos):
    """Os pedaços pequenos que faltavam: o nome da categoria do bem que vem do InventarIA, os bens sem correção e sem
    a data, os descontos de um recebimento sem nada, o progresso de uma oportunidade, o Copiar sem a área de
    transferência, os fixos encerrados, o fluxo com lançamentos sem valor e os cartões dos investimentos."""

    def setUp(self):
        self.abrir(base(
            bancos=BANCOS,
            recorrencias=[{"id": "r1", "tipo": "despesa", "descricao": "", "dia": 1, "inicio": "2025-01", "fim": "2025-06"},
                          {"id": "r2", "tipo": "despesa", "descricao": "Água", "valor": 10, "dia": 2, "inicio": "2025-01", "fim": "2025-08"},
                          {"id": "r3", "tipo": "despesa", "descricao": "Gás", "dia": 3, "inicio": "2026-01"}],
            lancamentos=[{"id": "x1", "tipo": "receita", "descricao": "Extra", "data": "2026-11-02", "pago": True},
                         {"id": "x2", "tipo": "despesa", "aporte": True, "descricao": "Aporte", "data": "2026-11-02", "pago": True},
                         {"id": "x3", "tipo": "despesa", "descricao": "Pão", "data": "2026-11-02", "pago": True},
                         {"id": "c1", "tipo": "despesa", "descricao": "Loja", "valor": 300, "data": "2026-09-10", "conta": "k-ana", "cartao": True, "pago": True},
                         {"id": "c2", "tipo": "despesa", "descricao": "Loja", "valor": 300, "data": "2026-10-10", "conta": "k-ana", "cartao": True, "pago": True}],
            investimentos=[{"id": "d1", "nome": "Carteira", "tipo": "dinheiro", "banco": "", "valor": 100, "data_valor": "2025-03-01", "indexador": "parado",
                            "taxa": 0, "liquidez": "diaria", "titular": "meu"},
                           {"id": "bn", "nome": "Casa", "tipo": "bens", "banco": "", "valor": 300, "data_valor": "2026-11-02", "indexador": "deprecia", "taxa": 10,
                            "liquidez": "diaria", "titular": "meu", "partes": [{"categoria": "moveis", "valor": 100, "taxa": 10}, {"categoria": "eletronicos", "valor": 200, "taxa": 20}]}]))

    def test_pedacos(self):
        self.assertEqual(self.js("(T.S.bens = undefined, T.nomeCatBem('zz'))"), "Outros")
        self.assertEqual(self.js("(T.S.bens = {}, T.nomeCatBem('zz'))"), "Outros")
        self.assertEqual(self.js("(T.S.bens = { categorias: [{ id: 'zz', nome: 'Zeta' }] }, T.nomeCatBem('zz'))"), "Zeta")
        self.js("(T.S.bens = undefined, true)")
        self.js("(T.S.d.ajustes.corrigir = false, true)")
        p = self.js("T.partesHoje({ partes: [{ categoria: 'x' }] })")
        self.assertEqual((p[0]["v"], p[0]["r"]), (0, 0))
        self.assertEqual(self.js("T.partesHoje({})"), [])
        self.js("(delete T.S.d.ajustes.corrigir, true)")
        self.assertEqual(self.js("T.blocoDescontos({ id: 'x', tipo: 'receita' })"), "")
        self.assertIn("1 desconto", self.html("T.blocoDescontos({ id: 'x', tipo: 'receita' }, [{ id: 'y', descricao: 'Luz' }])"), "o ligado sem valor: conta, com zero")
        self.assertEqual(self.js("T.textoProgMeta({ tipo: 'investido', valor: '0', origem: 'conta:k-ana' })"), "")
        self.assertEqual(self.js("T.textoProgMeta({ tipo: 'gasto', valor: '100', origem: 'conta:k-verde' })"), "A conta não tem esse cartão.")
        self.assertIn("Sua média no crédito", self.js("T.textoProgMeta({ tipo: 'gasto', valor: '100', origem: 'conta:k-ana' })"))
        self.assertIn("Você tem aqui", self.js("T.textoProgMeta({ tipo: 'investido', valor: '100', origem: 'conta:k-ana' })"))

    def test_copiar_sem_area_de_transferencia(self):
        self.js("(T.copiarCampo('nada'), true)")
        self.js("""(async () => { const i = document.createElement('input'); i.id = 'cp-x'; i.value = 'abc'; document.body.appendChild(i);
            const antes = Object.getOwnPropertyDescriptor(Navigator.prototype, 'clipboard');
            Object.defineProperty(navigator, 'clipboard', { value: undefined, configurable: true });
            try { await T.copiarCampo('cp-x'); } finally { delete navigator.clipboard; i.remove(); } return !!antes; })()""")
        self.assertEqual(self.aviso(), "Toque e segure no texto para copiar")

    def test_fixos_fluxo_e_investimentos(self):
        h = self.html("T.cardFixos()")
        self.assertIn("Gás", h)
        s = self.js("T.serieFluxo().find(m => m.ym === '2026-11')")
        self.assertEqual((s["ent"], s["apo"]), (0, 0), "sem valor: zero")
        self.assertIn("Em espécie", self.html("T.cardInv(a, 100)", self.js("T.S.d.investimentos[0]")))
        self.assertIn("/25", self.html("T.cardInv(a, 100)", self.js("T.S.d.investimentos[0]")), "de outro ano: o ano junto")
        self.assertIn("2 categorias", self.html("T.cardInv(a, 300)", self.js("T.S.d.investimentos[1]")))


class TestFolga(Casos):
    """Mais alguns casos com pouco: a fala que volta depois de a janela fechar, a parte do relatório sem as escolhas, os
    benefícios de antes sem origem, as Dicas já pedidas, o Aplicar sem o investimento e sem conta, os Bens da casa sem
    resposta e valorizando, o banco escolhido na conferência, os anexos da Conversa no limite e o e-mail que está
    sendo lido."""

    def setUp(self):
        self.abrir(base(bancos=BANCOS, investimentos=[{"id": "i1", "nome": "CDB Azul", "tipo": "cdb", "banco": "b-azul", "valor": 1000,
                                                        "data_valor": "2026-11-02", "indexador": "pre", "taxa": 10, "liquidez": "diaria", "titular": "meu"}]))
        self.js("(window.__apiAntes = window.__apiAntes || Object.assign({}, T.api), Object.assign(T.api, window.__apiAntes), true)")

    def tearDown(self):
        self.js("(T.fecharFolha(true), Object.assign(T.api, window.__apiAntes), T.S.bens = undefined, T.S.emails = undefined, true)")
        super().tearDown()

    def test_fala_que_volta_tarde(self):
        self.js("(T.GRAV = null, T.terminarFala(), true)")  # sem gravar: nada
        grav = "T.GRAV = { stop: () => new Int16Array(T.VOZ_TAXA) }"
        self.js("T.abrirIA('caixa')")
        self.esperar()
        self.js(f"({grav}, T.api.vozTexto = async () => {{ throw {{}}; }}, T.terminarFala(), true)")
        self.pg.wait_for_function("() => window.GERENCIA_TESTE.IAS && window.GERENCIA_TESTE.IAS.erro === 'Não consegui transcrever.'")
        self.js("T.fecharFolha(true)")
        for fim in ("ok({ texto: 'x' })", "nao(new Error('x'))"):  # a resposta chega com a janela já fechada
            self.js("T.abrirIA('caixa')")
            self.esperar()
            self.js(f"({grav}, T.api.vozTexto = () => new Promise((ok, nao) => {{ window.__voz = {{ ok, nao }}; }}), T.terminarFala(), true)")
            self.js("T.fecharFolha(true)")
            self.assertIsNone(self.js("T.IAS"))
            self.js(f"(window.__voz.{fim}, true)")
            self.pg.wait_for_timeout(50)
            self.assertIsNone(self.js("T.IAS"))

    def test_pedacos_do_fim(self):
        self.assertIsNone(self.js("T.dadosDaParte(null)"))
        self.assertEqual(self.js("T.dadosDaParte('<main class=\"x\" data-escolhas=\"{&quot;quem&quot;:&quot;meu&quot;}\">')"), {"quem": "meu"})
        self.assertIsNone(self.js("T.dadosDaParte('<main data-escolhas=\"{nada\">')"), "o que não é JSON: nada")
        self.assertEqual(self.js("T.velhosBen('')"), 0)
        self.assertEqual(self.js("(window.__b = T.S.d.beneficios, window.__m = T.S.d.metas, T.S.d.beneficios = undefined, T.S.d.metas = undefined, T.velhosBen('conta:k-ana'))"), 0)
        self.js("(T.S.d.beneficios = window.__b, T.S.d.metas = window.__m, true)")
        self.assertEqual(self.js("(T.dicasPedido = Promise.resolve('já'), T.carregarDicas())"), "já", "já pedidas: a mesma resposta")
        self.js("(T.dicasPedido = null, T.api.dicas = async () => { throw new Error('x'); }, T.carregarDicas())")
        self.assertIsNone(self.js("T.dicasPedido"))
        self.js("(T.abrirAplicar('sumiu'), true)")
        self.assertIsNone(self.folha())
        self.js("(window.__bs = T.S.d.bancos, T.S.d.bancos = [], T.abrirAplicar('i1'), true)")
        self.assertEqual(self.js("T.AP.conta"), "", "sem nenhuma conta: nenhuma")
        self.js("(T.fecharFolha(true), T.S.d.bancos = window.__bs, true)")
        for b, txt in ((None, "Procurando o InventarIA…"), ({"ok": False}, "Procurando o InventarIA…"), ({"ok": False, "motivo": "Sem o InventarIA."}, "Sem o InventarIA.")):
            self.js("(T.S.bens = a, true)", b)
            self.assertIn(txt, self.html("T.montarBens().corpo"))
        self.js("(T.S.bens = { ok: true, hoje: 100, registrado: 90, perde_ano: -5, n: 1, categorias: [{ nome: 'Arte', n: 1, taxa: -2, hoje: 100 }], comodos: [], itens: [] }, true)")
        self.assertIn("Valorizam por ano", self.html("T.montarBens().corpo"))

    def test_banco_na_conferencia_e_anexos(self):
        self.js("(T.IAS = null, T.usarBancoNaRevisao(T.S.d.bancos[0]), true)")
        self.js("""(T.IAS = { itens: [{ conta: 'k-beto', banco: '' }, { conta: '', banco: 'Banco Azul', cartao: true }, { conta: '', banco: '' }], cartaoMaioria: false },
            T.usarBancoNaRevisao(T.S.d.bancos[0]), T.usarBancoNaRevisao(T.S.d.bancos[1]), true)""")
        self.assertEqual(self.js("T.IAS.itens.map(i => i.conta)")[0], "k-beto", "a que já tem conta: fica")
        self.js("(T.IAS = null, true)")
        self.js("(T.anexarChat([]), true)")  # sem a conversa: nada
        self.js("T.abrirChat()")
        self.esperar()
        self.js("(T.CH.anexos = [1, 2, 3, 4, 5, 6].map(i => ({ nome: 'f' + i, pdf: false, dataUrl: 'data:,' })), true)")
        self.js("T.anexarChat([new File(['x'], 'a.png', { type: 'image/png' })])")
        self.assertEqual(self.aviso(), "Até 6 arquivos por mensagem.", "1.132.0: até 6")
        self.js("(T.CH.anexos = [], true)")
        self.js("T.anexarChat([new File(['x'], 'nota.txt', { type: 'text/plain' })])")
        self.assertEqual(self.js("T.CH.anexos.length"), 0, "o que não é imagem nem PDF: fica de fora")
        self.js("T.fecharFolha(true)")
        self.js("(T.S.emails = undefined, T.abrirEmail('e1'), T.S.emails = { itens: [{ id: 'e1', estado: 'lendo' }] }, T.abrirEmail('e1'), true)")
        self.assertIsNone(self.folha(), "sem e-mails ou sendo lido: nada abre")


if __name__ == "__main__":
    unittest.main()
