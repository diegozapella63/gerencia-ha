"""Dois aparelhos salvando ao mesmo tempo (1.192.0, GE-F05): a mudança desta tela entra em cima do que o outro gravou, sem pedir
para salvar de novo e sem desfazer nada do outro. O outro aparelho é a mesma prévia, gravando com a revisão de agora."""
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

    def test_comecar_do_zero_apaga_tudo_mesmo(self):
        self.abrir(lancamentos=[desp("l1", "Dentista", 300)])
        self.outro("d.lancamentos.push({ id: 'x-beto', tipo: 'despesa', descricao: 'Mercado', valor: 80, categoria: '', conta: '', cartao: false, data: '2026-11-02', pago: false, obs: '' });")
        self.salvar("d.bancos = []; d.lancamentos = []; d._hist = []; d._zerar = true;", "Tudo apagado")
        self.assertEqual((self.dados()["lancamentos"], self.dados()["bancos"]), ([], []))


if __name__ == "__main__":
    unittest.main()
