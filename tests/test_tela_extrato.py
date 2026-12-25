"""1.200.0, o Trazer o extrato (GE-R04): o arquivo OFX ou CSV do banco, sem IA, do botão ao lançamento. O arquivo é lido pelo leitor de
verdade (extrato.py), no lugar do servidor; a página é a dos outros testes de tela (relógio em 02/11/2026, 390 px). Tudo inventado."""
import base64
import os
import sys
import unittest
from datetime import date

sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "gerencia", "app"))
import extrato  # noqa: E402
from tests.tela_base import BANCOS, LARGURA, Tela, base  # noqa: E402

IA_DESLIGADA = {"corrigir": True, "ia": False}
FIXO = {"id": "r-net", "tipo": "despesa", "descricao": "Internet", "valor": 120, "dia": 10, "inicio": "2026-11", "fim": None, "categoria": "c-moradia", "conta": "k-ana"}
SALARIO = {"id": "r-sal", "tipo": "receita", "descricao": "Salário", "valor": 4200, "dia": 5, "inicio": "2026-11", "fim": None, "categoria": "c-salario", "conta": "k-ana"}
MERCADO = {"id": "m", "tipo": "despesa", "descricao": "Mercado", "valor": 187.4, "data": "2026-10-27", "categoria": "c-mercado", "conta": "k-ana", "pago": True}
AGUA = {"id": "agua", "tipo": "despesa", "descricao": "Conta de água", "valor": 88.15, "data": "2026-11-05", "categoria": "c-moradia", "conta": "", "pago": False}


def ofx(*linhas, cartao=False, banco="BANCO AZUL"):
    """O OFX antigo: (dia, valor, o que o banco escreveu[, o id])."""
    a, b = ("CREDITCARDMSGSRSV1", "CCSTMTRS") if cartao else ("BANKMSGSRSV1", "STMTRS")
    corpo = "".join(f"<STMTTRN>\n<TRNTYPE>{'CREDIT' if x[1] > 0 else 'DEBIT'}\n<DTPOSTED>{x[0].replace('-', '')}\n<TRNAMT>{x[1]:.2f}\n"
                    f"<FITID>{x[3] if len(x) > 3 else f'N{n:04d}'}\n<MEMO>{x[2]}\n</STMTTRN>\n" for n, x in enumerate(linhas, 1))
    return (f"OFXHEADER:100\nDATA:OFXSGML\nCHARSET:1252\n\n<OFX>\n<SIGNONMSGSRSV1><SONRS><FI><ORG>{banco}\n</FI></SONRS></SIGNONMSGSRSV1>\n"
            f"<{a}><{b}>\n<BANKTRANLIST>\n{corpo}</BANKTRANLIST>\n</{b}></{a}>\n</OFX>").encode("cp1252")


CONTA = ofx(("2026-10-27", -187.4, "COMPRA CARTAO DEBITO SUPERMERCADO BOM PRECO"), ("2026-10-30", -50, "PIX ENVIADO BETO"),
            ("2026-10-30", 4200, "CREDITO DE SALARIO"), ("2026-11-01", -120, "PAG BOLETO NET SERVICOS"), ("2026-11-02", -88.15, "PGTO TITULO AGUAS DO VALE"))


class TelaExtrato(Tela):
    @classmethod
    def setUpClass(cls):
        super().setUpClass()
        cls.pg.emulate_media(reduced_motion="reduce")
        cls.pg.expose_function("__lerExtrato", cls.ler)
        cls.pg.evaluate("() => { window.__extratoDemo = window.GERENCIA_TESTE.api.extrato; }")

    @staticmethod
    def ler(c):
        try:
            lido = extrato.ler(base64.b64decode(c["b64"].split(",", 1)[-1]))
            return {"lancamentos": [dict(x, banco=lido["banco"]) for x in extrato.para_conferir(lido, date(2026, 11, 2))], "investimentos": []}
        except ValueError as e:
            return {"erro": str(e)}

    def setUp(self):
        self.js("(T.api.extrato = async c => { const r = await window.__lerExtrato(c); if (r.erro) throw new Error(r.erro); return r; }, true)")

    def escolher(self, conteudo, nome="extrato.ofx"):
        with self.pg.expect_file_chooser() as fc:
            self.pg.click('#folhas [data-a="ext-arq"]')
        fc.value.set_files({"name": nome, "mimeType": "application/octet-stream", "buffer": conteudo})
        self.pg.wait_for_function("() => { const s = window.GERENCIA_TESTE.IAS; return s && s.etapa !== 'lendo' && (s.etapa === 'revisao' || s.erro); }")
        self.esperar()

    def trazer(self, conteudo, nome="extrato.ofx"):
        """Início › Adicionar › Trazer o extrato › o arquivo."""
        self.ir("inicio")
        self.clicar('#nav [data-a="novo"]')
        self.clicar('#folhas .op[data-a="extrato"]')
        self.escolher(conteudo, nome)

    def lancar(self):
        self.clicar('#folhas [data-a="ia-salvar"]')
        self.pg.wait_for_function("() => !window.GERENCIA_TESTE.IAS")
        self.esperar()

    def linhas(self):
        """O nome, a linha de baixo e o botão da baixa de cada linha à vista."""
        return self.js("""[...document.querySelectorAll('#folhas .ia-item')].map(e => [e.querySelector('.ia-item-t b').textContent, e.querySelector('.ia-item-t > span').innerText.trim(),
            (e.querySelector('[data-a="ia-estava"]') || {}).innerText || '', !e.classList.contains('off')])""")

    def achei(self):
        return self.texto("#folhas .folha-corpo > p")

    def lanc(self, **quais):
        return [l for l in self.dados()["lancamentos"] if all(l.get(k) == v for k, v in quais.items())]


class TestOBotao(TelaExtrato):
    def visivel(self, sel):
        return self.conta(sel) > 0 and self.pg.locator(sel).first.is_visible()

    def test_no_adicionar_e_na_nova_despesa_tambem_com_a_ia_desligada(self):
        for ia, aj in (("ligada", {"corrigir": True}), ("desligada", IA_DESLIGADA)):
            with self.subTest(ia=ia):
                self.abrir(base(bancos=BANCOS, ajustes=aj))
                self.clicar('#nav [data-a="novo"]')
                self.assertTrue(self.visivel('#folhas .op[data-a="extrato"]'))
                self.assertEqual(self.visivel('#folhas .op[data-a="ia"]'), ia == "ligada")
                self.js("(T.fecharFolha(true), true)")
                self.ir("caixa")
                self.clicar('#nav [data-a="novo"]')
                self.assertTrue(self.visivel('#folhas .imp-saldos[data-a="extrato"]'))
                self.js("(T.fecharFolha(true), true)")
                self.ir("investimentos")
                self.clicar('#nav [data-a="novo"]')
                self.assertEqual(self.conta('#folhas [data-a="extrato"]'), 0, "o extrato é do caixa")
                self.js("(T.fecharFolha(true), true)")

    def test_na_nova_despesa_o_voltar_volta_para_ela(self):
        self.abrir(base(bancos=BANCOS))
        self.ir("caixa")
        self.clicar('#nav [data-a="novo"]')
        self.clicar('#folhas .imp-saldos[data-a="extrato"]')
        self.assertEqual((self.folha(), self.niveis()), ("Trazer o extrato", 2))
        self.voltar()
        self.assertEqual((self.folha(), self.niveis()), ("Nova despesa", 1))

    def test_o_que_nao_da_para_ler_diz_por_que_e_deixa_escolher_outro(self):
        self.abrir(base(bancos=BANCOS))
        self.trazer(b"%PDF-1.4 nada")
        self.assertEqual(self.folha(), "Trazer o extrato")
        self.assertEqual(self.texto("#folhas .msg-erro"), "Não consegui ler o arquivo. Esse arquivo é um PDF. No site do banco, escolha OFX ou CSV.")
        self.js("(window.__foi = 0, T.api.extrato = async () => { window.__foi++; }, true)")
        self.escolher(b"x" * (3 * 1024 * 1024 + 1))
        self.assertEqual((self.texto("#folhas .msg-erro"), self.js("window.__foi")), ("Não consegui ler o arquivo. O arquivo é grande demais. Baixe um período menor.", 0), "nem chega a ir")
        self.setUp()
        self.escolher(CONTA)
        self.assertEqual(self.folha(), "Conferir lançamentos")

    def test_fechada_durante_a_leitura_nada_volta(self):
        self.abrir(base(bancos=BANCOS))
        self.js("(T.api.extrato = () => new Promise(r => { window.__solta = () => r({ lancamentos: [], investimentos: [] }); }), true)")
        self.clicar('#nav [data-a="novo"]')
        self.clicar('#folhas .op[data-a="extrato"]')
        with self.pg.expect_file_chooser() as fc:
            self.pg.click('#folhas [data-a="ext-arq"]')
        fc.value.set_files({"name": "e.ofx", "mimeType": "text/plain", "buffer": CONTA})
        self.pg.wait_for_function("() => !!window.__solta")
        self.assertIn("Lendo o arquivo…", self.folha_texto())
        self.js("(T.fecharFolha(true), window.__solta(), true)")
        self.esperar()
        self.assertIsNone(self.folha())

    def test_a_previa(self):
        """A prévia da página do GitHub tem um extrato de mentira."""
        self.abrir(base(bancos=BANCOS))
        self.js("(T.api.extrato = window.__extratoDemo, true)")
        self.trazer(b"qualquer")
        self.assertEqual(self.achei(), "Achei 4 lançamentos. Desmarque o que não quiser.")


class TestConferir(TelaExtrato):
    def casa(self, **mais):
        return base(bancos=BANCOS, **dict({"lancamentos": [MERCADO, AGUA], "recorrencias": [FIXO, SALARIO]}, **mais))

    def test_o_novo_entra_o_lancado_fica_de_fora_e_o_que_estava_a_pagar_recebe_a_baixa(self):
        self.abrir(self.casa())
        self.trazer(CONTA)
        self.assertEqual((self.folha(), self.achei()), ("Conferir lançamentos", "Achei 5 lançamentos, 1 já lançado. Desmarque o que não quiser."))
        self.assertEqual(self.linhas(), [["PIX ENVIADO BETO", "30/10", "", True], ["CREDITO DE SALARIO", "30/10", "Estava a receber: Salário, 05/11", True],
                                         ["PAG BOLETO NET SERVICOS", "01/11", "Estava a pagar: Internet, 10/11", True],
                                         ["PGTO TITULO AGUAS DO VALE", "02/11", "Estava a pagar: Conta de água, 05/11", True]])
        self.assertNotIn("Situação", self.folha_texto(), "o extrato já diz que foi")
        self.clicar('#folhas [data-a="recolher"][data-v="ia-rep"]')
        self.assertEqual(self.linhas()[-1], ["COMPRA CARTAO DEBITO SUPERMERCADO BOM PRECO", "27/10 · já lançado como Mercado", "", False])
        self.assertEqual(self.texto('#folhas [data-a="ia-salvar"]'), "Adicionar 4 · R$ 3.942")
        self.lancar()
        self.assertEqual(self.aviso(), "4 lançamentos do extrato")
        ls = self.dados()["lancamentos"]
        self.assertEqual(len(ls), 5, "o Mercado e a água de antes, e mais três")
        campos = ("descricao", "valor", "data", "pago", "competencia", "id_banco")
        ver = {l["descricao"]: tuple(l.get(k) for k in campos[1:]) for l in ls}
        self.assertEqual(ver, {"Mercado": (187.4, "2026-10-27", True, None, None), "Conta de água": (88.15, "2026-11-02", True, None, "N0005"),
                               "Internet": (120, "2026-11-01", True, "2026-11", "N0004"), "Salário": (4200, "2026-10-30", True, "2026-11", "N0003"),
                               "PIX ENVIADO BETO": (50, "2026-10-30", True, None, "N0002")})
        self.assertEqual(self.lanc(id="agua")[0]["conta"], "k-ana", "a conta de água estava sem conta: fica com a do extrato")
        # o mesmo arquivo de novo: nada para lançar
        self.trazer(CONTA)
        self.assertEqual(self.achei(), "Achei 5 lançamentos, todos já lançados.")
        self.assertEqual(self.linhas(), [], "todos no grupo fechado")
        self.assertTrue(self.pg.locator('#folhas [data-a="ia-salvar"]').is_disabled())

    def test_lancar_separado(self):
        self.abrir(self.casa(lancamentos=[], recorrencias=[FIXO]))
        self.trazer(ofx(("2026-11-01", -120, "PAG BOLETO NET SERVICOS")))
        self.assertEqual(self.achei(), "Achei 1 lançamento. Desmarque o que não quiser.")
        self.clicar('#folhas [data-a="ia-estava"]')
        self.assertEqual((self.folha(), self.textos("#folhas .folha:last-child .op-t b")), ("Estava a pagar", ["É Internet, de 10/11", "Lançar separado"]))
        self.clicar('#folhas [data-a="ia-estava-usar"][data-v=""]')
        self.assertEqual(self.linhas()[0][2], "Separado de Internet, 10/11")
        self.lancar()
        self.assertEqual([(l["descricao"], l.get("recorrencia")) for l in self.dados()["lancamentos"]], [("PAG BOLETO NET SERVICOS", None)], "a Internet continua a pagar")

    def test_a_volta_atras_do_separado(self):
        self.abrir(self.casa(lancamentos=[], recorrencias=[FIXO]))
        self.trazer(ofx(("2026-11-01", -120, "PAG BOLETO NET SERVICOS")))
        for v in ("", "1"):
            self.clicar('#folhas [data-a="ia-estava"]')
            self.clicar(f'#folhas [data-a="ia-estava-usar"][data-v="{v}"]')
        self.lancar()
        self.assertEqual([(l["descricao"], l["pago"]) for l in self.dados()["lancamentos"]], [("Internet", True)])

    def test_o_fixo_que_muda_de_valor_pelo_nome(self):
        luz = dict(FIXO, id="r-luz", descricao="Conta de energia", valor=200, dia=3)
        compras = dict(FIXO, id="r-mer", descricao="Mercado do mês", valor=900, dia=2)
        self.abrir(self.casa(lancamentos=[], recorrencias=[luz, compras]))
        self.trazer(ofx(("2026-11-02", -231.77, "DEB AUTOM ENERGIA DO SUL"), ("2026-11-01", -45, "COMPRA MERCADO DA PRACA")))
        self.assertEqual([x[2] for x in self.linhas()], ["Estava a pagar: Conta de energia, 03/11", ""], "45 não é o mercado de 900")
        self.lancar()
        l = self.lanc(recorrencia="r-luz")[0]
        self.assertEqual((l["valor"], l["data"], l["pago"]), (231.77, "2026-11-02", True))
        self.assertEqual(self.dados()["recorrencias"][0]["valor"], 200, "o valor dos outros meses não muda")

    def test_o_salario_com_descontos_recebe_a_baixa_sem_mudar_os_valores(self):
        sal = dict(SALARIO, valor=5000, descontos=[{"id": "d1", "descricao": "INSS", "modo": "valor", "valor": 800}])
        self.abrir(self.casa(lancamentos=[], recorrencias=[sal]))
        self.trazer(ofx(("2026-10-30", 4200, "CREDITO DE SALARIO")))
        self.assertEqual(self.linhas()[0][2], "Estava a receber: Salário, 05/11", "4.200 é o que cai, sem os 800")
        self.lancar()
        l = self.dados()["lancamentos"][0]
        self.assertEqual((l["valor"], l["pago"], l["descontos"][0]["valor"]), (5000, True, 800))

    def test_o_aporte_a_confirmar_continua_com_a_janela_dele(self):
        apo = {"id": "ap", "tipo": "despesa", "descricao": "Aporte do CDB", "valor": 500, "data": "2026-11-03", "categoria": "c-investimentos", "conta": "k-ana", "pago": False, "aporte": True}
        self.abrir(self.casa(lancamentos=[apo], recorrencias=[]))
        self.trazer(ofx(("2026-11-02", -500, "APLICACAO CDB")))
        self.assertEqual(self.achei(), "Achei 1 lançamento, já lançado.")

    def test_duas_compras_iguais_no_mesmo_dia_sao_duas(self):
        cafe = {"id": "c1", "tipo": "despesa", "descricao": "Cafeteria", "valor": 9.5, "data": "2026-10-30", "categoria": "c-mercado", "conta": "k-ana", "pago": True}
        self.abrir(self.casa(lancamentos=[cafe], recorrencias=[]))
        self.trazer(ofx(("2026-10-30", -9.5, "CAFETERIA DA PRACA"), ("2026-10-30", -9.5, "CAFETERIA DA PRACA")))
        self.assertEqual(self.achei(), "Achei 2 lançamentos, 1 já lançado. Desmarque o que não quiser.")
        self.lancar()
        self.assertEqual(len(self.dados()["lancamentos"]), 2)
        self.trazer(ofx(("2026-10-30", -9.5, "CAFETERIA DA PRACA"), ("2026-10-30", -9.5, "CAFETERIA DA PRACA")))
        self.assertEqual(self.achei(), "Achei 2 lançamentos, todos já lançados.")

    def test_o_id_do_banco_reconhece_com_o_nome_e_o_dia_mudados(self):
        """A pessoa troca o nome depois, e o banco às vezes muda o dia ao efetivar."""
        self.abrir(self.casa(lancamentos=[dict(MERCADO, id="p", descricao="Presente do Davi", valor=80, data="2026-10-20", id_banco="ABC-1")], recorrencias=[]))
        self.trazer(ofx(("2026-10-24", -80, "PIX ENVIADO LOJA", "ABC-1"), ("2026-10-20", -80, "PRESENTES DO CENTRO", "ABC-2")))
        self.clicar('#folhas [data-a="recolher"][data-v="ia-rep"]')
        self.assertEqual([(x[0], x[3]) for x in self.linhas()], [("PRESENTES DO CENTRO", True), ("PIX ENVIADO LOJA", False)], "o outro id, do mesmo desenho, é outra compra")

    def test_a_conta_de_outro_banco_nao_explica(self):
        self.abrir(self.casa(lancamentos=[dict(MERCADO, conta="k-verde", descricao="Farmácia")], recorrencias=[]))
        self.trazer(ofx(("2026-10-27", -187.4, "COMPRA LOJA")))
        self.assertEqual(self.achei(), "Achei 1 lançamento. Desmarque o que não quiser.", "o mesmo valor, noutro banco")

    def test_o_que_ainda_vai_cair_fica_pendente(self):
        self.abrir(self.casa(lancamentos=[], recorrencias=[]))
        self.trazer(ofx(("2026-11-02", -30, "PADARIA"), ("2026-11-06", -60, "BOLETO AGENDADO")))
        self.assertEqual([x[1] for x in self.linhas()], ["02/11", "06/11 · a pagar"])
        self.lancar()
        self.assertEqual([(l["valor"], l["pago"]) for l in self.dados()["lancamentos"]], [(30, True), (60, False)])

    def test_o_pagamento_da_fatura_vem_desmarcado(self):
        compra = {"id": "k", "tipo": "despesa", "descricao": "Loja", "valor": 333.3, "data": "2026-10-01", "categoria": "c-mercado", "conta": "k-ana", "cartao": True, "pago": False}
        self.abrir(self.casa(lancamentos=[compra], recorrencias=[]))
        self.trazer(ofx(("2026-10-10", -900, "PAGAMENTO CARTAO DE CREDITO"), ("2026-10-13", -333.3, "DEBITO AUTOMATICO 0098"), ("2026-10-14", -59.9, "PAGTO FATURA CELULAR")))
        self.assertEqual([x[0] for x in self.linhas()], ["PAGTO FATURA CELULAR"], "a fatura do celular não é a do cartão")
        self.clicar('#folhas [data-a="recolher"][data-v="ia-fora"]')
        self.assertIn("A fatura já conta pelas compras dela. Marque se quiser lançar também o pagamento.", self.folha_texto())
        self.assertEqual([x[0] for x in self.linhas()][1:], ["PAGAMENTO CARTAO DE CREDITO", "DEBITO AUTOMATICO 0098"], "pelo nome, e pelo total da fatura daqui")

    def test_sem_cartao_no_app_o_pagamento_da_fatura_entra(self):
        self.abrir(base(bancos=[BANCOS[1]]))
        self.trazer(ofx(("2026-10-10", -900, "PAGAMENTO CARTAO DE CREDITO"), banco="BANCO VERDE"))
        self.assertEqual(self.achei(), "Achei 1 lançamento. Desmarque o que não quiser.")

    def test_pago_em_outro_aparelho_enquanto_conferia(self):
        self.abrir(self.casa(lancamentos=[AGUA], recorrencias=[]))
        self.trazer(ofx(("2026-11-02", -88.15, "PGTO TITULO AGUAS DO VALE"), ("2026-11-01", -10, "PADARIA")))
        self.js("T.api.save(Object.assign(T.clone(T.S.d), { lancamentos: T.S.d.lancamentos.map(l => Object.assign({}, l, { pago: true })) })).then(() => true)")
        self.clicar('#folhas [data-a="ia-salvar"]')
        self.pg.wait_for_function("() => { const s = window.GERENCIA_TESTE.IAS; return !s || s.itens.some(i => i.dup); }")
        self.esperar()
        self.assertTrue(self.js("T.IAS.itens[0].dup"))
        self.assertEqual([l["descricao"] for l in self.dados()["lancamentos"]], ["Conta de água"], "a pessoa confere antes")

    def test_adicionar_e_abrir_outro_e_o_voltar(self):
        self.abrir(self.casa(lancamentos=[], recorrencias=[]))
        self.trazer(ofx(("2026-11-01", -10, "PADARIA")))
        self.clicar('#folhas [data-a="ia-voltar"]')
        self.assertEqual(self.folha(), "Trazer o extrato", "volta para o arquivo")
        self.escolher(ofx(("2026-11-01", -10, "PADARIA")))
        self.clicar('#folhas [data-a="ia-outro"]')
        self.pg.wait_for_function("() => document.getElementById('toast').textContent.includes('Adicionado')")
        self.assertEqual((self.folha(), self.js("document.activeElement.dataset.a")), ("Trazer o extrato", "ext-arq"))
        self.escolher(ofx(("2026-11-01", -12, "FARMACIA", "Z9")))
        self.lancar()
        self.assertEqual([l["valor"] for l in self.dados()["lancamentos"]], [10, 12])


class TestFatura(TelaExtrato):
    def csv(self, *linhas):
        return ("Data da compra;Estabelecimento;Parcela;Valor (em R$)\n" + "\n".join(linhas)).encode("utf-8")

    def test_as_parcelas_caem_na_fatura_certa_e_no_mes_seguinte_ja_estao_la(self):
        self.abrir(base(bancos=[BANCOS[0]]))
        self.trazer(self.csv("15/08/2026;LOJA DA PRACA;Parcela 3 de 5;100,00", "28/10/2026;PADARIA SOL;Única;25,50", "02/11/2026;POSTO LUA;Única;150,00"), "fatura.csv")
        self.assertEqual([x[:2] for x in self.linhas()], [["LOJA DA PRACA", "15/10 · parcela 3/5 · na fatura"], ["PADARIA SOL", "28/10 · na fatura"], ["POSTO LUA", "02/11 · na fatura"]])
        self.lancar()
        ls = self.lanc(descricao="LOJA DA PRACA")
        self.assertEqual([(l["parcela"], l["data"]) for l in ls], [("3/5", "2026-10-15"), ("4/5", "2026-11-15"), ("5/5", "2026-12-15")])
        self.trazer(self.csv("15/08/2026;LOJA DA PRACA;Parcela 4 de 5;100,00", "29/11/2026;MERCADO LUA;Única;60,00"), "fatura.csv")
        self.assertEqual(self.achei(), "Achei 2 lançamentos, 1 já lançado. Desmarque o que não quiser.")
        self.assertEqual([x[0] for x in self.linhas()], ["MERCADO LUA"])

    def test_a_compra_do_cartao_nunca_vira_baixa(self):
        compra = {"id": "k", "tipo": "despesa", "descricao": "Tênis", "valor": 300, "data": "2026-10-28", "categoria": "c-mercado", "conta": "k-ana", "cartao": True, "pago": False}
        self.abrir(base(bancos=BANCOS, lancamentos=[compra]))
        self.trazer(ofx(("2026-10-28", -300, "LOJA DE CALCADOS"), ("2026-10-29", -20, "PADARIA"), cartao=True))
        self.clicar('#folhas [data-a="recolher"][data-v="ia-rep"]')
        self.assertEqual([(x[0], x[1], x[2]) for x in self.linhas()], [("PADARIA", "29/10 · na fatura", ""), ("LOJA DE CALCADOS", "28/10 · na fatura · já lançado como Tênis", "")])


class TestVisual(TelaExtrato):
    def cabe(self):
        """Nada passa da tela, e nenhum botão da janela corta o texto (os só de ícone têm a área do toque maior que o desenho)."""
        r = self.pg.evaluate(LARGURA)
        self.assertEqual((r["passa"], r["fora"]), (False, []))
        self.assertEqual(self.js("[...document.querySelectorAll('#folhas button')].filter(b => b.innerText.trim() && b.scrollWidth > b.clientWidth + 1).map(b => b.innerText)"), [])

    def test_cabe_e_segue_as_medidas(self):
        try:
            for larg in (390, 320, 1280):
                with self.subTest(larg=larg):
                    self.pg.set_viewport_size({"width": larg, "height": 844})
                    self.abrir(base(bancos=BANCOS, lancamentos=[MERCADO, AGUA], recorrencias=[FIXO, SALARIO]))
                    self.js("(T.abrirExtrato(), true)")
                    self.esperar()
                    self.cabe()
                    self.assertEqual(round(self.pg.locator('#folhas [data-a="ext-arq"]').bounding_box()["height"]), 50)
                    self.escolher(CONTA)
                    self.clicar('#folhas [data-a="recolher"][data-v="ia-rep"]')
                    self.cabe()
                    self.js("(T.fecharFolha(true), true)")
                    self.ir("caixa") if larg < 1000 else self.js("(T.S.ui.tab = 'caixa', T.render(), true)")
                    self.js("(T.abrirLancamento(null, { tipo: 'despesa' }), true)")
                    self.esperar()
                    self.cabe()
                    self.js("(T.fecharFolha(true), true)")
        finally:
            self.pg.set_viewport_size({"width": self.LARGURA, "height": self.ALTURA})


if __name__ == "__main__":
    unittest.main()
