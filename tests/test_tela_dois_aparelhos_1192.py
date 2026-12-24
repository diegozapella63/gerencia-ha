"""Dois aparelhos salvando ao mesmo tempo (1.192.0, GE-F05): a mudança desta tela entra em cima do que o outro gravou, sem pedir
para salvar de novo e sem desfazer nada do outro. O outro aparelho é a mesma prévia, gravando com a revisão de agora."""
import json
import unittest

from tests.tela_base import BANCOS, Tela, base


def desp(id, descricao, valor, **mais):
    return dict({"id": id, "tipo": "despesa", "descricao": descricao, "valor": valor, "categoria": "", "conta": "k-ana", "cartao": False,
                 "data": "2026-11-05", "pago": False, "obs": ""}, **mais)


LUZ = {"id": "r-luz", "tipo": "despesa", "descricao": "Luz", "valor": 150, "categoria": "", "conta": "k-ana", "cartao": False, "obs": "",
       "dia": 10, "inicio": "2026-01", "fim": None}
CDB = {"id": "i-cdb", "nome": "CDB Azul", "banco": "b-azul", "tipo": "cdb", "valor": 1000, "data_valor": "2026-11-02", "indexador": "cdi_pct",
       "taxa": 100, "titular": "meu", "liquidez": "diaria"}
TES = dict(CDB, id="i-tes", nome="Tesouro Selic", valor=500)
APORTE = {"id": "r-apo", "tipo": "despesa", "descricao": "Aporte mensal", "valor": 300, "categoria": "c-investimentos", "conta": "k-ana", "cartao": False, "obs": "",
          "dia": 10, "inicio": "2026-11", "fim": None, "aporte": True, "investimento": "i-cdb"}
MUDARAM = "Os dados mudaram em outro aparelho. Confira e tente de novo."
SUMIU = "Esse investimento foi apagado em outro aparelho."
FEITO = "Já foi salvo em outro aparelho."


def lido(descricao, valor, **mais):
    """Uma linha do que a IA leu."""
    return dict({"tipo": "despesa", "descricao": descricao, "valor": valor, "data": "2026-11-02", "categoria": "", "parcela_atual": 0, "parcelas_total": 0, "cartao": False,
                 "banco": "", "situacao": "feito", "confianca": "alta"}, **mais)


def lido_inv(nome, valor=0, aporte=0, existente=""):
    return {"existente": existente, "nome": nome, "banco": "Banco Azul", "tipo": "cdb", "valor": valor, "aporte": aporte, "indexador": "cdi_pct", "taxa": 100, "vencimento": "",
            "liquidez": "diaria", "dono": "", "confianca": "alta"}


class TestDoisAparelhos(Tela):
    def abrir(self, **mais):
        super().abrir(base(bancos=BANCOS, **mais), ui={"tab": "caixa"})

    def outro(self, mudanca):
        """O outro aparelho grava (mudanca: o que ele faz com os dados d); esta tela continua com a revisão de antes."""
        self._cru(f"""(async () => {{ const d = await T.api.state(); const f = d => {{ {mudanca} }}; f(d); await T.api.save(d); return true; }})()""")

    def salvar(self, mut, ok="Salvo", desfazer=False):
        self._cru(f"T.persistir(d => {{ {mut} }}, a[0], a[1])", [ok, desfazer])
        self.esperar()

    def lanc(self, id):
        return next((x for x in self.dados()["lancamentos"] if x["id"] == id), None)

    def editar(self, id):
        self._cru("(T.abrirLancamento(a), true)", id)
        self.esperar()

    def test_cada_um_lanca_uma_coisa(self):
        self.abrir(lancamentos=[desp("l1", "Padaria", 12)])
        self._cru("(T.abrirLancamento(null, { tipo: 'despesa' }), true)")
        self.digitar("#lf-valor", "5000")
        self.preencher("#lf-desc", "Farmácia")
        self.outro("d.lancamentos.push({ id: 'x-beto', tipo: 'despesa', descricao: 'Mercado do Beto', valor: 80, categoria: '', conta: '', cartao: false, data: '2026-11-02', pago: true, obs: '' });")
        self.clicar('.folha [data-a="lf-salvar"]:not([data-mais])')
        self.assertIsNone(self.folha(), "salvou na primeira vez")
        self.assertNotIn("aparelho", self.aviso() or "")
        self.assertEqual(sorted(x["descricao"] for x in self.dados()["lancamentos"]), ["Farmácia", "Mercado do Beto", "Padaria"])

    def test_o_mesmo_lancamento_cada_um_num_campo(self):
        """O do achado: a Ana pôs R$ 333 e o Beto só mudou o nome; os R$ 333 sumiam no segundo Salvar dele."""
        self.abrir(lancamentos=[desp("l1", "Dentista", 300)])
        self.editar("l1")
        self.outro("d.lancamentos[0].valor = 333; d.lancamentos[0].categoria = 'c-saude';")
        self.preencher("#lf-desc", "Dentista do Beto")
        self.clicar('.folha [data-a="lf-salvar"]:not([data-mais])')
        self.assertIsNone(self.folha())
        l = self.lanc("l1")
        self.assertEqual((l["descricao"], l["valor"], l["categoria"]), ("Dentista do Beto", 333, "c-saude"))

    def test_no_mesmo_campo_vale_o_de_quem_salvou_por_ultimo(self):
        self.abrir(lancamentos=[desp("l1", "Dentista", 300)])
        self.editar("l1")
        self.outro("d.lancamentos[0].valor = 333; d.lancamentos[0].obs = 'com recibo';")
        self.digitar("#lf-valor", "31000")
        self.clicar('.folha [data-a="lf-salvar"]:not([data-mais])')
        self.assertEqual((self.lanc("l1")["valor"], self.lanc("l1")["obs"]), (310, "com recibo"))

    def test_um_apaga_o_que_o_outro_muda(self):
        self.abrir(lancamentos=[desp("l1", "Dentista", 300), desp("l2", "Luz", 90)])
        self.editar("l1")
        self.outro("d.lancamentos = d.lancamentos.filter(l => l.id !== 'l1');")
        self.preencher("#lf-desc", "Dentista do Beto")
        self.clicar('.folha [data-a="lf-salvar"]:not([data-mais])')
        self.assertEqual([x["descricao"] for x in self.dados()["lancamentos"]], ["Dentista do Beto", "Luz"], "quem acabou de escrever não perde o que fez")
        self.outro("d.lancamentos.find(l => l.id === 'l2').valor = 95;")
        self.salvar("d.lancamentos = d.lancamentos.filter(l => l.id !== 'l2');", "Lançamento apagado", True)
        self.assertIsNone(self.lanc("l2"), "o Apagar vale")
        self.clicar("#toast button")
        self.assertEqual(self.lanc("l2")["valor"], 95, "e o Desfazer traz como o outro tinha deixado")

    def test_mudar_varios_nao_traz_de_volta_o_que_o_outro_apagou(self):
        self.abrir(lancamentos=[desp("l1", "A", 1), desp("l2", "B", 2), desp("l3", "C", 3)])
        self.outro("d.lancamentos = d.lancamentos.filter(l => l.id !== 'l2');")
        self.salvar("for (const l of d.lancamentos) l.categoria = 'c-lazer';")
        self.assertEqual([(x["id"], x["categoria"]) for x in self.dados()["lancamentos"]], [("l1", "c-lazer"), ("l3", "c-lazer")])

    def test_apagar_o_banco_limpa_tambem_o_que_o_outro_acabou_de_lancar(self):
        self.abrir()
        self.outro("d.lancamentos.push({ id: 'x-beto', tipo: 'despesa', descricao: 'Mercado', valor: 80, categoria: '', conta: 'k-ana', cartao: true, data: '2026-11-02', pago: false, obs: '' });")
        self.salvar("d.bancos = d.bancos.filter(b => b.id !== 'b-azul'); for (const l of d.lancamentos) if (l.conta === 'k-ana') { l.conta = ''; l.cartao = false; }")
        self.assertEqual((self.lanc("x-beto")["conta"], self.lanc("x-beto")["cartao"]), ("", False))

    def test_os_dois_tocam_em_paguei_no_mesmo_fixo(self):
        self.abrir(recorrencias=[LUZ])
        self.clicar('button.visto[data-id="v:r-luz:2026-11"]')
        self.digitar("#pg-v", "18000")
        self.outro("""d.lancamentos.push({ id: 'x-beto', tipo: 'despesa', descricao: 'Luz', valor: 175, categoria: '', conta: 'k-ana', cartao: false, data: '2026-11-10', pago: true, obs: 'no app do banco',
            recorrencia: 'r-luz', competencia: '2026-11' });""")
        self.clicar('.folha-pe [data-a="pg-ok"]')
        ls = self.dados()["lancamentos"]
        self.assertEqual([(x["id"], x["valor"], x["pago"]) for x in ls], [("x-beto", 180, True)], "a conta entra uma vez só no caixa")

    def test_os_dois_aplicam_no_mesmo_investimento(self):
        self.abrir(investimentos=[CDB, TES])
        self._cru("(T.abrirAplicar('i-cdb'), true)")
        self.digitar("#ap-v", "10000")
        self.clicar('.folha [data-a="ap-destino"][data-v="nenhum"]')
        self.outro("const i = d.investimentos.find(x => x.id === 'i-cdb'); i.valor = 1050; i.nome = 'CDB do Azul';")
        self.clicar('.folha-pe [data-a="ap-ok"]')
        self.assertIsNone(self.folha())
        i = self.dados()["investimentos"][0]
        self.assertEqual((i["valor"], i["nome"]), (1150, "CDB do Azul"), "R$ 50 dele e R$ 100 daqui")

    def test_transferir_depois_de_o_outro_aplicar(self):
        self.abrir(investimentos=[CDB, TES])
        self._cru("(T.abrirTransferir('i-cdb'), true)")
        self.clicar('.folha [data-a="tr-tudo"]')
        self.clicar('.folha [data-a="tr-para"][data-v="i-tes"]')
        self.outro("d.investimentos.find(x => x.id === 'i-cdb').valor = 1050;")
        self.clicar('.folha-pe [data-a="tr-ok"]')
        self.assertIsNone(self.folha())
        self.assertEqual([i["valor"] for i in self.dados()["investimentos"]], [50, 1500], "o dinheiro do outro não some")

    def test_os_dois_ajustam_o_saldo(self):
        self.abrir(lancamentos=[desp("l1", "Salário", 1000, tipo="receita", pago=True, data="2026-11-01")])
        self._cru("(T.abrirAjuste(), true)")
        self.digitar("#aj-v", "120000")
        self.outro("d.lancamentos.push({ id: 'x-beto', tipo: 'receita', descricao: 'Ajuste de saldo', valor: 200, categoria: '', conta: '', cartao: false, data: '2026-11-02', pago: true, ajuste: true, obs: '' });")
        self.clicar('.folha-pe [data-a="aj-ok"]')
        self.assertIsNone(self.folha())
        self.assertEqual(self.js("T.round2(T.saldoCaixa())"), 1200)
        self.assertEqual(len(self.dados()["lancamentos"]), 2, "o ajuste do outro já deixou certo")

    def test_uma_conta_a_mais_no_banco_que_esta_aberto(self):
        self.abrir()
        self._cru("(T.abrirBanco('b-azul'), true)")
        self.esperar()
        self.outro("d.bancos[0].contas.push({ id: 'k-caio', pessoa: 'Caio', cartao: false, fechamento: 1, vencimento: 10 });")
        self.preencher("#b-nome", "Banco Azul Claro")
        self.clicar('[data-a="b-salvar"]:not([data-mais])')
        b = self.dados()["bancos"][0]
        self.assertEqual((b["nome"], [k["id"] for k in b["contas"]]), ("Banco Azul Claro", ["k-ana", "k-beto", "k-caio"]))

    def test_uma_chave_cada_um(self):
        self.abrir()
        self.outro("d.ajustes.dicas = false;")
        self.salvar("d.ajustes.op_dias = 3;")
        a = self.dados()["ajustes"]
        self.assertEqual((a["dicas"], a["op_dias"]), (False, 3))

    def test_o_outro_nao_para_de_salvar(self):
        """Depois de quatro tentativas, o aviso de antes: os dados do outro na tela e a janela aberta, com o que foi digitado."""
        self.abrir(lancamentos=[desp("l1", "Dentista", 300)])
        self.editar("l1")
        self.preencher("#lf-desc", "Dentista do Beto")
        self._cru("""(() => { const de = T.api.save; let n = 0; window.__vezes = () => n;
            T.api.save = async c => { n++; const d = await T.api.state(); d.lancamentos[0].valor++; await de(d); return de(c); };
            window.__volta = () => { T.api.save = de; }; return true; })()""")
        self.addCleanup(self._cru, "(window.__volta(), true)")
        self.clicar('.folha [data-a="lf-salvar"]:not([data-mais])')
        self.assertEqual(self.aviso(), "Os dados mudaram em outro aparelho. Confira e tente de novo.")
        self.assertEqual(self._cru("window.__vezes()"), 4)
        self.assertEqual((self.folha(), self.pg.input_value("#lf-desc")), ("Despesa", "Dentista do Beto"))
        self.assertEqual(self.lanc("l1")["valor"], 304, "os dados do outro aparelho")
        self._cru("(window.__volta(), true)")
        self.clicar('.folha [data-a="lf-salvar"]:not([data-mais])')
        self.assertEqual(self.lanc("l1")["descricao"], "Dentista do Beto")

    # ---- a mesma coisa feita nos dois aparelhos: vale uma vez (antes da 1.192.0, o segundo só avisava)
    def valores(self):
        return [i["valor"] for i in self.dados()["investimentos"]]

    def test_os_dois_transferem_o_mesmo_dinheiro(self):
        self.abrir(investimentos=[CDB, TES])
        self._cru("(T.abrirTransferir('i-cdb'), true)")
        self.clicar('.folha [data-a="tr-tudo"]')
        self.clicar('.folha [data-a="tr-para"][data-v="i-tes"]')
        self.outro("d.investimentos[1].valor += d.investimentos[0].valor; d.investimentos[0].valor = 0;")
        self.clicar('.folha-pe [data-a="tr-ok"]')
        self.assertEqual((self.aviso(), self.valores()), (MUDARAM, [0, 1500]), "o dinheiro não se multiplica")
        self.assertEqual(self.folha(), "Transferir de CDB Azul")
        self.assertIn("Tudo (R$ 0)", self.folha_texto(), "a janela mostra o que há agora")
        self.clicar('.folha-pe [data-a="tr-ok"]')
        self.assertIn("Passa do valor de hoje (R$ 0,00).", self.folha_texto())
        self.assertEqual(self.valores(), [0, 1500])

    def test_transferir_do_que_o_outro_apagou(self):
        self.abrir(investimentos=[CDB, TES])
        self._cru("(T.abrirTransferir('i-cdb'), true)")
        self.digitar("#tr-v", "20000")
        self.clicar('.folha [data-a="tr-para"][data-v="i-tes"]')
        self.outro("d.investimentos = d.investimentos.filter(i => i.id !== 'i-tes');")
        self.clicar('.folha-pe [data-a="tr-ok"]')
        self.assertEqual((self.aviso(), self.valores(), self.folha()), (MUDARAM, [1000], "Transferir de CDB Azul"), "o destino sumiu: escolhe outro")
        self.outro("d.investimentos = [];")
        self._cru("(T.S.d.investimentos.push(a), true)", TES)  # a tela de antes
        self.clicar('.folha [data-a="tr-apagar"][data-v=""]') if self.conta('.folha [data-a="tr-apagar"]') else None
        self._cru("(T.TR.para = 'i-tes', true)")
        self.clicar('.folha-pe [data-a="tr-ok"]')
        self.assertEqual((self.aviso(), self.valores(), self.folha()), (SUMIU, [], None))

    def test_o_mesmo_aporte_confirmado_nos_dois(self):
        """O Apliquei, a janela do lançamento e o Aplicar mais com baixa no aporte do mês."""
        paguei = """const i = d.investimentos.find(x => x.id === 'i-cdb'); i.valor = 1300; d.lancamentos.push({ id: 'x-beto', tipo: 'despesa', descricao: 'Aporte mensal', valor: 300,
            categoria: 'c-investimentos', conta: 'k-ana', cartao: false, data: '2026-11-10', pago: true, obs: '', recorrencia: 'r-apo', competencia: '2026-11', aporte: true, investimento: 'i-cdb' });"""

        def apliquei():
            self._cru("(T.abrirPagar('v:r-apo:2026-11'), true)")
            return '.folha-pe [data-a="pg-ok"]'

        def lancamento():
            self.editar("v:r-apo:2026-11")
            self._cru("(Object.assign(T.LF, { pago: true, investimento: 'i-cdb' }), T.pintarFolha(), true)")
            return '.folha [data-a="lf-salvar"]:not([data-mais])'

        def aplicar():
            self._cru("(T.abrirAplicar('i-cdb'), true)")
            self.digitar("#ap-v", "30000")
            self.assertEqual(self._cru("T.AP.destino"), "v:r-apo:2026-11")
            return '.folha-pe [data-a="ap-ok"]'
        for abre in (apliquei, lancamento, aplicar):
            with self.subTest(abre.__name__):
                self.abrir(investimentos=[CDB, TES], recorrencias=[APORTE])
                botao = abre()
                self.outro(paguei)
                self.clicar(botao)
                self.assertEqual((self.aviso(), self.folha()), ("Esse aporte já foi confirmado em outro aparelho.", None))
                self.assertEqual((self.valores(), len(self.dados()["lancamentos"])), ([1300, 500], 1), "soma uma vez no investimento")

    def test_aplicar_no_que_o_outro_apagou(self):
        self.abrir(investimentos=[CDB, TES], recorrencias=[APORTE])
        self._cru("(T.abrirAplicar('i-cdb'), true)")
        self.digitar("#ap-v", "10000")
        self.outro("d.investimentos = d.investimentos.filter(i => i.id !== 'i-cdb');")
        self.clicar('.folha-pe [data-a="ap-ok"]')
        self.assertEqual((self.aviso(), self.folha(), self.valores(), self.dados()["lancamentos"]), (SUMIU, None, [500], []), "o investimento não volta")
        # no Apliquei, a janela fica: dá para escolher outro investimento
        self.abrir(investimentos=[CDB, TES], recorrencias=[APORTE])
        self._cru("(T.abrirPagar('v:r-apo:2026-11'), true)")
        self.outro("d.investimentos = d.investimentos.filter(i => i.id !== 'i-cdb');")
        self.clicar('.folha-pe [data-a="pg-ok"]')
        self.assertEqual((self.aviso(), self.folha(), self.valores(), self.dados()["lancamentos"]), (SUMIU, "Confirmar aporte", [500], []))

    def test_os_dois_dizem_quanto_tem_agora(self):
        """O total novo, visto no app do banco pelos dois: o aporte é a diferença para o que já está lançado."""
        self.abrir(investimentos=[CDB, TES])
        self._cru("(T.abrirAplicar('i-cdb'), true)")
        self.clicar('.folha [data-a="ap-modo"][data-v="total"]')
        self.digitar("#ap-v", "150000")
        self.outro("d.investimentos[0].valor = 1400;")
        self.clicar('.folha-pe [data-a="ap-ok"]')
        self.assertEqual((self.valores(), [x["valor"] for x in self.dados()["lancamentos"]]), ([1500, 500], [100]))
        self._cru("(T.abrirAplicar('i-cdb'), true)")
        self.clicar('.folha [data-a="ap-modo"][data-v="total"]')
        self.digitar("#ap-v", "160000")
        self.outro("d.investimentos[0].valor = 1600;")
        self.clicar('.folha-pe [data-a="ap-ok"]')
        self.assertEqual((self.aviso(), self.valores(), len(self.dados()["lancamentos"])), (MUDARAM, [1600, 500], 1), "o outro já tinha posto")

    def conferir(self, itens=(), invs=()):
        """A conferência do que a IA leu, aberta."""
        self._cru("(T.abrirIA('caixa'), T.iaResultado(a), true)", {"lancamentos": list(itens), "investimentos": list(invs)})
        self.esperar()

    def test_a_mesma_fatura_conferida_nos_dois(self):
        feira = "d.lancamentos.push({ id: 'x-feira', tipo: 'despesa', descricao: 'Feira', valor: 40, categoria: '', conta: '', cartao: false, data: '2026-11-02', pago: true, obs: '' });"
        pao = feira.replace("x-feira", "x-pao").replace("Feira", "Pão").replace("40", "12")
        self.abrir()
        self.conferir([lido("Feira", 40), lido("Pão", 12)])
        self.outro(feira + pao)
        self.clicar('.folha-pe [data-a="ia-salvar"]')
        self.assertEqual((self.aviso(), self.folha(), len(self.dados()["lancamentos"])), (FEITO, None, 2), "tudo já estava lá")
        # só uma das linhas: as outras continuam marcadas, e ela mostra que já foi lançada
        self.abrir()
        self.conferir([lido("Feira", 40), lido("Pão", 12)])
        self.outro(feira)
        self.clicar('.folha-pe [data-a="ia-salvar"]')
        self.assertEqual((self.aviso(), len(self.dados()["lancamentos"])), (MUDARAM, 1))
        self.assertEqual(self._cru("T.IAS.itens.map(i => [i.marcado, i.dup])"), [[False, True], [True, False]])
        self.assertEqual(self.conta('.folha .ia-item.off'), 1, "a janela já mostra")
        self.clicar('.folha-pe [data-a="ia-salvar"]')
        self.assertEqual(sorted(x["descricao"] for x in self.dados()["lancamentos"]), ["Feira", "Pão"])
        # quem marca de novo quer lançar mesmo assim
        self.abrir()
        self.conferir([lido("Feira", 40), lido("Pão", 12)])
        self.outro(feira)
        self.clicar('.folha-pe [data-a="ia-salvar"]')
        self.clicar('.folha [data-a="ia-marca"]')
        self.clicar('.folha-pe [data-a="ia-salvar"]')
        self.assertEqual(sorted(x["descricao"] for x in self.dados()["lancamentos"]), ["Feira", "Feira", "Pão"])

    def test_o_que_a_ia_leu_e_vai_para_o_fixo(self):
        self.abrir(recorrencias=[LUZ])
        self.conferir([lido("Luz", 180)])
        self._cru("(Object.assign(T.IAS.itens[0], { fixo: 'r-luz', fixoNome: 'Luz', fixoMes: '2026-11' }), true)")
        self.outro("""d.lancamentos.push({ id: 'x-beto', tipo: 'despesa', descricao: 'Luz', valor: 180, categoria: '', conta: 'k-ana', cartao: false, data: '2026-11-10', pago: true, obs: '',
            recorrencia: 'r-luz', competencia: '2026-11' });""")
        self.clicar('.folha-pe [data-a="ia-salvar"]')
        self.assertEqual((self.aviso(), self.folha(), len(self.dados()["lancamentos"])), (FEITO, None, 1))

    def test_o_investimento_que_a_ia_leu_nos_dois(self):
        self.abrir(investimentos=[CDB])
        self.conferir(invs=[lido_inv("CDB Azul", aporte=200, existente="i-cdb"), lido_inv("LCA Azul", valor=700)])
        self.outro("d.investimentos[0].valor = 1200; d.investimentos.push(Object.assign({}, d.investimentos[0], { id: 'x-lca', nome: 'LCA Azul', valor: 700 }));")
        self.clicar('.folha-pe [data-a="ia-salvar"]')
        self.assertEqual((self.aviso(), self.folha(), self.valores()), (FEITO, None, [1200, 700]))
        # o saldo lido por inteiro não soma: pode gravar de novo
        self.abrir(investimentos=[CDB])
        self.conferir(invs=[lido_inv("CDB Azul", valor=1250, existente="i-cdb")])
        self.outro("d.investimentos[0].valor = 1200;")
        self.clicar('.folha-pe [data-a="ia-salvar"]')
        self.assertEqual((self.folha(), self.valores()), (None, [1250]))

    def test_a_conversa_confirmada_nos_dois(self):
        self.abrir()
        self._cru("""(T.CH = { msgs: [{ id: 'm1', acoes: { lancamentos: a }, estado: {} }] }, window.__de = T.api.chatAcao, T.api.chatAcao = async () => ({ mensagens: null }), true)""",
                  [lido("Feira", 40), lido("Pão", 12)])
        self.addCleanup(self._cru, "(T.api.chatAcao = window.__de, T.CH = null, T.fecharFolha(true), true)")
        self.outro("d.lancamentos.push({ id: 'x-feira', tipo: 'despesa', descricao: 'Feira', valor: 40, categoria: '', conta: '', cartao: false, data: '2026-11-02', pago: true, obs: '' });")
        self._cru("(T.confirmarAcaoChat('m1', 'lancamentos'), true)")
        self.esperar()
        self.assertEqual((self.aviso(), self.folha()), (MUDARAM, "Conferir lançamentos"), "abre a conferência, com a que falta marcada")
        self.assertEqual(self._cru("T.IAS.itens.map(i => i.marcado)"), [False, True])
        self._cru("(T.fecharFolha(true), true)")
        self.outro("d.lancamentos.push({ id: 'x-pao', tipo: 'despesa', descricao: 'Pão', valor: 12, categoria: '', conta: '', cartao: false, data: '2026-11-02', pago: true, obs: '' });")
        self._cru("(T.S.d.lancamentos = [], T.confirmarAcaoChat('m1', 'lancamentos'), true)")
        self.esperar()
        self.assertEqual((self.aviso(), self.folha(), len(self.dados()["lancamentos"])), (FEITO, None, 2))
        self.assertEqual(self._cru("T.CH.msgs[0].estado"), {"lancamentos": "feito"})

    def test_o_plano_anual_confirmado_nos_dois(self):
        fixo = {"id": "r-str", "tipo": "despesa", "descricao": "Streaming", "valor": 40, "categoria": "", "conta": "k-ana", "cartao": False, "obs": "", "dia": 22, "inicio": "2026-01", "fim": None}
        dica = {"id": "d1", "rid": "r-str", "origem": "fixo", "nome": "Streaming", "descricao": "Streaming", "valor": 40, "conta": "k-ana", "cartao": False, "categoria": "", "dia": 22,
                "fonte": "https://site.exemplo/", "dominio": "site.exemplo", "moeda": "BRL", "anual": 400, "preco_anual": 400, "estimado": False}
        anual = """d.recorrencias[0].fim = '2026-10'; d.recorrencias.push({ id: 'x-anual', tipo: 'despesa', descricao: 'Streaming', valor: 400, categoria: '', conta: 'k-ana', cartao: false,
            obs: '', dia: 22, inicio: '2026-11', fim: null, freq: 'anual' });"""
        for outro, aviso, ficam in ((anual, "Essa assinatura já mudou para anual em outro aparelho.", ["r-str", "x-anual"]),
                                    ("d.recorrencias = [];", "Essa dica não está mais disponível.", [])):
            with self.subTest(aviso):
                self.abrir(recorrencias=[fixo])
                self._cru("(T.S.dicas = { dicas: [a], assinaturas: [] }, T.abrirDicaAnual('d1'), true)", dica)
                self.outro(outro)
                self.clicar('.folha-pe [data-a="da-ok"]')
                self.assertEqual((self.aviso(), self.folha(), [r["id"] for r in self.dados()["recorrencias"]]), (aviso, None, ficam))
        # um anual do mesmo nome que já havia antes não impede
        self.abrir(recorrencias=[fixo, dict(fixo, id="r-velho", freq="anual", inicio="2024-03", fim="2025-02")])
        self._cru("(T.S.dicas = { dicas: [a], assinaturas: [] }, T.abrirDicaAnual('d1'), true)", dica)
        self.clicar('.folha-pe [data-a="da-ok"]')
        self.assertEqual((self.aviso(), len(self.dados()["recorrencias"])), ("Pronto: agora é anual", 3))

    def test_o_que_o_outro_tirou_de_dentro_nao_volta(self):
        """A janela grava o cadastro inteiro: a conta e o uso que o outro tirou voltavam com ela."""
        self.abrir()
        self._cru("(T.abrirBanco('b-azul'), true)")
        self.esperar()
        self.outro("d.bancos[0].contas = d.bancos[0].contas.filter(c => c.id !== 'k-beto');")
        self.preencher("#b-nome", "Banco Azul Claro")
        self.clicar('[data-a="b-salvar"]:not([data-mais])')
        b = self.dados()["bancos"][0]
        self.assertEqual((b["nome"], [k["id"] for k in b["contas"]]), ("Banco Azul Claro", ["k-ana"]))
        ben = {"id": "bf", "nome": "Sala VIP", "qtd": 6, "usos": [{"id": "u1", "data": "2026-10-01", "qtd": 1}, {"id": "u2", "data": "2026-10-05", "qtd": 2}]}
        self.abrir(beneficios=[ben])
        self.outro("d.beneficios[0].usos = d.beneficios[0].usos.filter(u => u.id !== 'u1');")
        self.salvar("d.beneficios[0] = Object.assign(JSON.parse('%s'), { nome: 'Sala VIP do aeroporto' });" % json.dumps(ben))
        b = self.dados()["beneficios"][0]
        self.assertEqual((b["nome"], [u["id"] for u in b["usos"]]), ("Sala VIP do aeroporto", ["u2"]))
        # quem mudou a conta que o outro tirou fica com ela
        self.abrir()
        self._cru("(T.abrirBanco('b-azul'), T.FB.contas[1].pessoa = 'Beto e Ana', T.pintarFolha(), true)")
        self.outro("d.bancos[0].contas = d.bancos[0].contas.filter(c => c.id !== 'k-beto');")
        self.clicar('[data-a="b-salvar"]:not([data-mais])')
        self.assertEqual([k["pessoa"] for k in self.dados()["bancos"][0]["contas"]], ["Ana", "Beto e Ana"])

    def test_comecar_do_zero_apaga_tudo_mesmo(self):
        self.abrir(lancamentos=[desp("l1", "Dentista", 300)])
        self.outro("d.lancamentos.push({ id: 'x-beto', tipo: 'despesa', descricao: 'Mercado', valor: 80, categoria: '', conta: '', cartao: false, data: '2026-11-02', pago: false, obs: '' });")
        self.salvar("d.bancos = []; d.lancamentos = []; d._hist = []; d._zerar = true;", "Tudo apagado")
        self.assertEqual((self.dados()["lancamentos"], self.dados()["bancos"]), ([], []))


if __name__ == "__main__":
    unittest.main()
