"""O extrato do banco por arquivo (extrato.py): o OFX antigo e o novo e o CSV de jeitos diferentes, com os lançamentos inventados."""
import os
import sys
import unittest

AQUI = os.path.dirname(os.path.abspath(__file__))
sys.path[:0] = [AQUI, os.path.join(AQUI, "..", "gerencia", "app")]
import extrato  # noqa: E402

CAB_OFX = "OFXHEADER:100\r\nDATA:OFXSGML\r\nVERSION:102\r\nSECURITY:NONE\r\nENCODING:USASCII\r\nCHARSET:1252\r\nCOMPRESSION:NONE\r\n\r\n"


def curto(lido):
    return [(x["data"], x["nome"], x["valor"]) for x in lido["itens"]]


def le(texto, cod="utf-8"):
    return extrato.ler(texto.encode(cod))


def sgml(*lancamentos, cartao=False, org="BANCO EXEMPLO S.A."):
    """O OFX antigo: as marcas dos valores não fecham."""
    corpo = "".join(f"<STMTTRN>\r\n<TRNTYPE>{t}\r\n<DTPOSTED>{d}\r\n<TRNAMT>{v}\r\n<FITID>{i}\r\n{n}</STMTTRN>\r\n" for t, d, v, i, n in lancamentos)
    a, b = ("CREDITCARDMSGSRSV1", "CCSTMTRS") if cartao else ("BANKMSGSRSV1", "STMTRS")
    return (CAB_OFX + f"<OFX>\r\n<SIGNONMSGSRSV1><SONRS><FI><ORG>{org}\r\n<FID>999\r\n</FI></SONRS></SIGNONMSGSRSV1>\r\n<{a}><{b}>\r\n<BANKTRANLIST>\r\n"
            f"<DTSTART>20261201\r\n<DTEND>20261224\r\n{corpo}</BANKTRANLIST>\r\n<LEDGERBAL><BALAMT>1500.00\r\n<DTASOF>20261224\r\n</LEDGERBAL>\r\n</{b}></{a}>\r\n</OFX>")


class Ofx(unittest.TestCase):
    def test_o_antigo_sem_fechar_as_marcas_em_windows_1252(self):
        t = sgml(("DEBIT", "20261203120000[-3:BRT]", "-45.90", "A1", "<MEMO>Compra no débito - Padaria do Zé &amp; Cia\r\n"),
                 ("CREDIT", "20261205", "4200.00", "A2", "<MEMO>Salário\r\n"))
        lido = le(t, "cp1252")
        self.assertEqual(curto(lido), [("2026-12-03", "Compra no débito - Padaria do Zé & Cia", -45.9), ("2026-12-05", "Salário", 4200.0)])
        self.assertEqual((lido["formato"], lido["banco"], lido["cartao"], [x["id"] for x in lido["itens"]]), ("ofx", "BANCO EXEMPLO S.A.", False, ["A1", "A2"]))

    def test_o_novo_em_xml_numa_linha_so(self):
        t = ('<?xml version="1.0" encoding="UTF-8"?><?OFX OFXHEADER="200" VERSION="211"?><OFX><BANKMSGSRSV1><STMTTRNRS><STMTRS><BANKTRANLIST>'
             "<STMTTRN><TRNTYPE>DEBIT</TRNTYPE><DTPOSTED>20261210000000[-3:GMT]</DTPOSTED><TRNAMT>-1234.56</TRNAMT><FITID>x-1</FITID><NAME>Pix enviado</NAME>"
             "<MEMO>Oficina Modelo</MEMO></STMTTRN><STMTTRN><TRNTYPE>CREDIT</TRNTYPE><DTPOSTED>20261211</DTPOSTED><TRNAMT>10</TRNAMT><FITID>x-2</FITID>"
             "<NAME>Rendimento</NAME><MEMO>Rendimento da conta</MEMO></STMTTRN></BANKTRANLIST></STMTRS></STMTTRNRS></BANKMSGSRSV1></OFX>")
        self.assertEqual(curto(le(t)), [("2026-12-10", "Pix enviado - Oficina Modelo", -1234.56), ("2026-12-11", "Rendimento da conta", 10.0)])

    def test_a_fatura_do_cartao(self):
        lido = le(sgml(("DEBIT", "20261201", "-120.00", "c1", "<MEMO>Loja Exemplo - Parcela 2/6\r\n"), ("CREDIT", "20261210", "980.00", "c2", "<MEMO>Pagamento recebido\r\n"),
                       ("CREDIT", "20261212", "30.00", "c3", "<MEMO>Estorno Loja Exemplo\r\n"), cartao=True))
        self.assertTrue(lido["cartao"])
        x = extrato.para_conferir(lido)
        self.assertEqual([(i["tipo"], i["descricao"], i["valor"], i["parcela_atual"], i["parcelas_total"], i.get("pagamento_fatura")) for i in x], [
            ("despesa", "Loja Exemplo", 120.0, 2, 6, None), ("receita", "Pagamento recebido", 980.0, 0, 0, True), ("receita", "Estorno Loja Exemplo", 30.0, 0, 0, None)])

    def test_o_banco_que_manda_tudo_sem_o_sinal_e_com_virgula(self):
        lido = le(sgml(("DEBIT", "20261201", "1.045,90", "1", "<MEMO>Aluguel\r\n"), ("CREDIT", "20261202", "50,00", "2", "<MEMO>Pix de Beto\r\n")))
        self.assertEqual([x["valor"] for x in lido["itens"]], [-1045.9, 50.0])

    def test_o_mesmo_numero_em_dois_lancamentos_nao_serve_para_reconhecer(self):
        lido = le(sgml(("DEBIT", "20261201", "-10.00", "0", "<MEMO>Café\r\n"), ("DEBIT", "20261201", "-20.00", "0", "<MEMO>Almoço\r\n"), ("DEBIT", "20261202", "-5.00", "9", "<MEMO>Pão\r\n")))
        self.assertEqual([x["id"] for x in lido["itens"]], ["", "", "9"])

    def test_o_saldo_e_o_valor_zero_ficam_de_fora(self):
        lido = le(sgml(("OTHER", "20261201", "1500.00", "s", "<MEMO>SALDO ANTERIOR\r\n"), ("OTHER", "20261201", "0.00", "z", "<MEMO>Aviso\r\n"),
                       ("DEBIT", "20261231", "-9.90", "t", "<MEMO>Tarifa\r\n"), ("DEBIT", "20261399", "-9.90", "u", "<MEMO>Data ruim\r\n")))
        self.assertEqual(curto(lido), [("2026-12-31", "Tarifa", -9.9)])


class Csv(unittest.TestCase):
    def test_virgula_ponto_nos_centavos_e_o_id(self):
        t = "Data,Valor,Identificador,Descrição\n01/12/2026,-45.90,6a1b-01,Compra no débito - Padaria Modelo\n02/12/2026,1200.00,6a1b-02,\"Transferência recebida pelo Pix - Beto, da oficina\"\n"
        lido = le(t)
        self.assertEqual(curto(lido), [("2026-12-01", "Compra no débito - Padaria Modelo", -45.9), ("2026-12-02", "Transferência recebida pelo Pix - Beto, da oficina", 1200.0)])
        self.assertEqual(([x["id"] for x in lido["itens"]], lido["cartao"]), (["6a1b-01", "6a1b-02"], False))

    def test_a_fatura_com_a_compra_sem_sinal(self):
        lido = le("date,title,amount\n2026-12-03,Mercado Exemplo,230.5\n2026-12-04,Loja Modelo - Parcela 1/3,99.9\n2026-12-10,Pagamento recebido,-1500\n")
        self.assertTrue(lido["cartao"])
        self.assertEqual([(x["nome"], x["valor"], x["parcela_atual"], x["parcelas_total"]) for x in lido["itens"]],
                         [("Mercado Exemplo", -230.5, 0, 0), ("Loja Modelo", -99.9, 1, 3), ("Pagamento recebido", 1500.0, 0, 0)])
        self.assertTrue(extrato.para_conferir(lido)[2]["pagamento_fatura"])

    def test_o_alto_com_a_conta_ponto_e_virgula_e_o_saldo_do_lado(self):
        t = (" Extrato Conta Corrente \r\nConta ;0000000\r\nPeríodo ;01/12/2026 a 24/12/2026\r\nSaldo ;1.234,56\r\n\r\n"
             "Data Lançamento;Histórico;Descrição;Valor;Saldo\r\n03/12/2026;Pix enviado;Farmácia Modelo;-1.045,90;1.188,66\r\n04/12/2026;Pix recebido;Ana;\"2.000,00\";3.188,66\r\n")
        lido = le(t)
        self.assertEqual(curto(lido), [("2026-12-03", "Pix enviado - Farmácia Modelo", -1045.9), ("2026-12-04", "Pix recebido - Ana", 2000.0)])
        self.assertFalse(lido["cartao"])

    def test_colunas_de_credito_e_debito_com_o_nome_quebrado_em_duas_linhas(self):
        t = ("Extrato de: Ag: 0000 | Conta: 00000-0\r\nData;Histórico;Docto.;Crédito (R$);Débito (R$);Saldo (R$);\r\n01/12/2026;SALDO ANTERIOR;;;;100,00;\r\n"
             "02/12/2026;PIX QR CODE;123;;45,90;54,10;\r\n;PADARIA MODELO;;;;;\r\n05/12/2026;SALARIO;124;4.200,00;;4.254,10;\r\nTotal;;;4.200,00;45,90;4.254,10;\r\n")
        self.assertEqual(curto(le(t, "cp1252")), [("2026-12-02", "PIX QR CODE PADARIA MODELO", -45.9), ("2026-12-05", "SALARIO", 4200.0)])

    def test_a_coluna_que_diz_se_entrou_ou_saiu(self):
        t = '"Data","Lançamento","Detalhes","N° documento","Valor","Tipo Lançamento"\n"01/12/2026","Pix - Enviado","Mercado Exemplo","1","45,90","Saída"\n"02/12/2026","Pix - Recebido","Beto","2","50,00","Entrada"\n"00/00/0000","S A L D O","","","1.000,00",""\n'
        self.assertEqual(curto(le(t)), [("2026-12-01", "Pix - Enviado - Mercado Exemplo", -45.9), ("2026-12-02", "Pix - Recebido - Beto", 50.0)])

    def test_sem_cabecalho_e_com_tabulacao(self):
        self.assertEqual(curto(le("01/12/2026;PIX TRANSF ANA;-45,90\n02/12/2026;SALARIO;4.200,00\n")), [("2026-12-01", "PIX TRANSF ANA", -45.9), ("2026-12-02", "SALARIO", 4200.0)])
        self.assertEqual(curto(le("RELEASE_DATE\tTRANSACTION_TYPE\tREFERENCE_ID\tTRANSACTION_NET_AMOUNT\tPARTIAL_BALANCE\n01-12-2026\tPagamento Mercado Exemplo\t77\t-45,90\t10,00\n")),
                         [("2026-12-01", "Pagamento Mercado Exemplo", -45.9)])

    def test_a_coluna_da_parcela_com_o_nome_dentro(self):
        lido = le("Data;Estabelecimento;Parcela;Valor\n01/12/2026;LOJA MODELO;Parcela 3 de 5;R$ 100,00\n02/12/2026;LOJA CLARA;Parc. 2/4;R$ 50,00\n03/12/2026;PADARIA MODELO;Única;R$ 12,00")
        self.assertEqual([(x["parcela_atual"], x["parcelas_total"]) for x in lido["itens"]], [(3, 5), (2, 4), (0, 0)])

    def test_a_fatura_com_a_coluna_da_parcela(self):
        t = "Data;Estabelecimento;Portador;Valor;Parcela\n01/12/2026;LOJA MODELO;ANA;R$ 1.099,90;3 de 10\n02/12/2026;PADARIA MODELO;ANA;R$ 12,00;-\n05/12/2026;PAGAMENTO DE FATURA;ANA;-R$ 500,00;-\n"
        lido = le(t)
        self.assertEqual([(x["nome"], x["valor"], x["parcela_atual"], x["parcelas_total"]) for x in lido["itens"]],
                         [("LOJA MODELO", -1099.9, 3, 10), ("PADARIA MODELO", -12.0, 0, 0), ("PAGAMENTO DE FATURA", 500.0, 0, 0)])
        self.assertTrue(lido["cartao"])

    def test_so_gastos_na_conta_continuam_gastos(self):
        lido = le("Data;Descrição;Valor\n01/12/2026;Mercado Exemplo;-45,90\n02/12/2026;Farmácia Modelo;-10,00\n")
        self.assertEqual(([x["valor"] for x in lido["itens"]], lido["cartao"]), ([-45.9, -10.0], False))


    def test_quem_decide_se_a_compra_vem_sem_o_sinal(self):
        def v(*linhas, cab="Data;Descrição;Valor"):
            lido = le(cab + "\n" + "".join(f"01/12/2026;{n};{x}\n" for n, x in linhas))
            return [x["valor"] for x in lido["itens"]], lido["cartao"]
        self.assertEqual(v(("Pagamento de boleto", "-100,00"), ("Pagamento de fatura", "-500,00"), ("Pix recebido", "900,00"), ("Salário", "10,00")), ([-100.0, -500.0, 900.0, 10.0], False), "a conta")
        self.assertEqual(v(("Pix recebido de Ana", "50,00"), ("Rendimento", "1,00")), ([50.0, 1.0], False), "só recebimentos")
        self.assertEqual(v(("Mercado Exemplo", "50,00"), ("Farmácia Modelo", "1,00")), ([-50.0, -1.0], False), "só gastos, sem o sinal")
        self.assertEqual(v(("Mercado Exemplo", "50,00"), ("Pagamento recebido", "-80,00")), ([-50.0, 80.0], True), "a fatura, sem dizer que é")
        self.assertEqual(v(("Mercado Exemplo", "-50,00"), ("Pagamento", "80,00"), cab="Fatura do cartão\nData;Descrição;Valor"), ([-50.0, 80.0], True), "a fatura com o sinal certo")
        self.assertEqual(v(("Mercado Exemplo", "50,00"), ("Estorno Loja Modelo", "-8,00"), ("Pão", "2,00"), cab="Fatura do cartão\nData;Descrição;Valor"), ([-50.0, 8.0, -2.0], True))

    def test_os_nomes_das_colunas_de_cada_banco(self):
        for cab, linha in {
            "Data Lançamento,Data Contábil,Título,Descrição,Entrada(R$),Saída(R$),Saldo do Dia(R$)": "01/12/2026,01/12/2026,Compra,Mercado Exemplo,0.00,45.90,10.00",
            "Data de Compra;Nome no Cartão;Final do Cartão;Categoria;Descrição;Parcela;Valor (em US$);Cotação (em R$);Valor (em R$)": "01/12/2026;ANA;0000;Mercado;Mercado Exemplo;Única;0;0;45,90",
            "Conta;Data_Mov;Nr_Doc;Historico;Valor;Deb_Cred": "0;20261201;1;Mercado Exemplo;45.90;D",
            "data;lançamento;ag./origem;valor (R$);saldos (R$)": "01/12/2026;Mercado Exemplo;0000;-45,90;",
            "Data/Hora;Tipo;Origem / Destino;Valor": "01/12/2026 10:20;Pix;Mercado Exemplo;-R$ 45,90",
            "CODIGO DA TRANSACAO|DATA|TIPO|DESCRICAO|VALOR": "77|01/12/2026|Débito|Mercado Exemplo|45,90",
        }.items():
            lido = le(cab + "\n" + linha + "\n")
            self.assertEqual([(x["data"], x["nome"].split(" - ")[-1], x["valor"]) for x in lido["itens"]], [("2026-12-01", "Mercado Exemplo", -45.9)], cab)


class Recusas(unittest.TestCase):
    def recusa(self, dados, parte):
        with self.assertRaises(ValueError) as e:
            extrato.ler(dados)
        self.assertIn(parte, str(e.exception))

    def test_o_que_nao_da_para_ler_diz_o_que_fazer(self):
        self.recusa(b"", "vazio")
        self.recusa(b"\xef\xbb\xbf \r\n", "vazio")
        self.recusa(b"PK\x03\x04resto", "Excel")
        self.recusa(b"\xd0\xcf\x11\xe0resto", "Excel")
        self.recusa(b"%PDF-1.7", "PDF")
        self.recusa(b"<html><table></table></html>", "Não achei a data e o valor")
        self.recusa("Nome;Telefone\nAna;0000\n".encode(), "Não achei a data e o valor")
        self.recusa("só um texto qualquer, sem nada".encode(), "Não achei a data e o valor")
        self.recusa(b"\x89PNG\r\n\x1a\n\x00\x00\x00\rIHDR", "Não achei a data e o valor")
        self.recusa(b"Data;Valor\n", "nenhum lançamento")
        self.recusa((CAB_OFX + "<OFX></OFX>").encode(), "nenhum lançamento")
        self.recusa(b"x" * (extrato.MAX_BYTES + 1), "grande demais")
        muitos = "Data;Descrição;Valor\n" + "".join(f"01/12/2026;Item {i};-1,00\n" for i in range(extrato.MAX_ITENS + 1))
        self.recusa(muitos.encode(), "mais de 1000 lançamentos")


class Partes(unittest.TestCase):
    def test_datas(self):
        self.assertEqual([extrato._data(t) for t in ("20261215", "2026-12-15", "15/12/2026", "15-12-26", "5.1.2027", "2026-12-15T10:00:00", "15/12/2026 08:30",
                                                     "31/02/2026", "13/13/2026", "", None, "Total", "01/01/1900", "123")],
                         ["2026-12-15", "2026-12-15", "2026-12-15", "2026-12-15", "2027-01-05", "2026-12-15", "2026-12-15"] + [""] * 7)

    def test_valores(self):
        for t, v in {"1.234,56": 1234.56, "-1.234,56": -1234.56, "R$ 45,90": 45.9, "-R$ 45,90": -45.9, "R$ -45,90": -45.9, "45,90-": -45.9, "(45,90)": -45.9, "45,90 D": -45.9,
                     "45,90 C": 45.9, "−45,90": -45.9, "+45,90": 45.9, "1.234": 1234.0, "10": 10.0}.items():
            self.assertEqual(extrato._valor(t, True), v, t)
        for t, v in {"1,234.56": 1234.56, "-45.9": -45.9, "1.234.567": 1234567.0}.items():
            self.assertEqual(extrato._valor(t, False), v, t)
        for t in ("", None, "Total", "12/12/2026", "abc 12"):
            self.assertIsNone(extrato._valor(t, True), t)

    def test_o_saldo_so_quando_e_o_saldo(self):
        for t in ("Saldo", "SALDO DO DIA", "Saldo anterior", "S A L D O", "Saldo em conta corrente", "Saldo em 01/12/2026", "Saldo disponível"):
            self.assertTrue(extrato.RE_SALDO.fullmatch(extrato._chato(t)), t)
        for t in ("Saldão da Loja Modelo", "Rendimento do saldo", "Saldo de férias"):
            self.assertFalse(extrato.RE_SALDO.fullmatch(extrato._chato(t)), t)

    def test_utf16(self):
        self.assertEqual(curto(extrato.ler("Data;Descrição;Valor\n01/12/2026;Café;-5,00\n".encode("utf-16"))), [("2026-12-01", "Café", -5.0)])


if __name__ == "__main__":
    unittest.main()
