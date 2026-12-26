"""O código do boleto (1.204.0): a linha digitável, o código de barras e o Pix copia e cola. Todos os códigos daqui são inventados e montados pelo
próprio teste, menos os exemplos numéricos do layout da Febraban."""
import os
import sys
import unittest

sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "gerencia", "app"))
import boleto as B  # noqa: E402


def do_banco(valor=12345, fator="1692", livre="1" * 5 + "2" * 10 + "3" * 10, banco="0019"):
    """O código de barras de um boleto inventado, com o dígito geral certo."""
    corpo = fator + f"{valor:010d}" + livre
    return banco + str(B._mod11(banco + corpo, True)) + corpo


def de_consumo(valor=8990, tipo="6", livre="0" * 4 + "7" * 25):
    corpo = f"{valor:011d}" + livre
    dv = B._mod10("83" + tipo + corpo) if tipo in "67" else B._mod11("83" + tipo + corpo, False)
    return "83" + tipo + str(dv) + corpo


def pix(valor="230.00", nome="ANA EXEMPLO"):
    def c(i, v):
        return f"{i}{len(v):02d}{v}"
    s = c("00", "01") + c("26", c("00", "br.gov.bcb.pix") + c("01", "ana@exemplo.com")) + c("52", "0000") + c("53", "986")
    s += (c("54", valor) if valor else "") + c("58", "BR") + c("59", nome) + c("60", "SAO PAULO") + c("62", c("05", "***")) + "6304"
    return s + B._crc16(s)


class Boleto(unittest.TestCase):
    def recusa(self, texto, motivo):
        with self.assertRaises(B.CodigoErrado) as e:
            B.ler(texto)
        self.assertEqual(str(e.exception), motivo, texto)

    def test_os_exemplos_da_febraban(self):
        self.assertEqual(B._mod10("01230067896"), 3)
        self.assertEqual(B._mod11("01230067896", False), 0)
        quarenta = "0000215048200974123220154098290108605940"
        self.assertEqual(B._mod10("822" + quarenta), 1)
        self.assertEqual(B._mod11("822" + quarenta, False), 0)

    def test_o_boleto_do_banco_pela_camera_e_pela_linha(self):
        barras = do_banco()
        r = B.ler(barras)
        self.assertEqual((r["tipo"], r["valor"], r["vence"], len(r["codigo"])), ("banco", 123.45, "2027-01-15", 47))
        linha = r["codigo"]
        bonita = f"{linha[:5]}.{linha[5:10]} {linha[10:15]}.{linha[15:21]} {linha[21:26]}.{linha[26:32]} {linha[32]} {linha[33:]}"
        self.assertEqual(B.ler(bonita), r)
        self.assertEqual(B.ler(f"  {linha}\n"), r)

    def test_o_vencimento_recomeca_em_1000(self):
        self.assertEqual(B.ler(do_banco(fator="1000"))["vence"], "2025-02-22")
        self.assertIsNone(B.ler(do_banco(fator="0000"))["vence"])
        self.assertIsNone(B.ler(do_banco(valor=0))["valor"])

    def test_a_conta_de_consumo(self):
        for tipo, valor in (("6", 89.9), ("8", 89.9), ("7", None), ("9", None)):
            barras = de_consumo(tipo=tipo)
            r = B.ler(barras)
            self.assertEqual((r["tipo"], r["valor"], r["vence"], len(r["codigo"])), ("consumo", valor, None, 48), tipo)
            linha = r["codigo"]
            self.assertEqual(B.ler(" ".join(f"{linha[i:i + 11]}-{linha[i + 11]}" for i in range(0, 48, 12))), r)
            errada = linha[:5] + str((int(linha[5]) + 1) % 10) + linha[6:]
            self.recusa(errada, B.NAO_BATE)
        ruim = de_consumo()
        self.recusa(ruim[:3] + str((int(ruim[3]) + 1) % 10) + ruim[4:], B.NAO_BATE)
        self.recusa(ruim[:2] + "5" + ruim[3:], B.NAO_BATE)

    def test_o_pix(self):
        r = B.ler(pix())
        self.assertEqual((r["tipo"], r["valor"], r["vence"], r["codigo"]), ("pix", 230, None, pix()))
        self.assertIsNone(B.ler(pix(valor=""))["valor"])
        self.assertIsNone(B.ler(pix(valor="0.00"))["valor"])
        self.assertIsNone(B.ler(pix(valor="abc"))["valor"])
        self.assertEqual(B.ler(pix(nome="JOSÉ"))["valor"], 230)
        self.recusa(pix()[:-3], B.INCOMPLETO)
        self.recusa(pix().replace("230.00", "930.00"), B.NAO_BATE)
        # o nome contado em bytes: o valor, que vem antes, vale
        s = pix(nome="JOSÉ")[:-4].replace("5904JOSÉ", "5905JOSÉ")
        self.assertEqual(B.ler(s + B._crc16(s))["valor"], 230)
        for torto in ("000201" + "26xx", "00020126", "0002015499123"):
            s = torto + "6304"
            self.assertIsNone(B.ler(s + B._crc16(s))["valor"])

    def test_um_numero_trocado_ou_faltando(self):
        linha = B.ler(do_banco())["codigo"]
        for i in (0, 12, 25, 32, 40):
            self.recusa(linha[:i] + str((int(linha[i]) + 1) % 10) + linha[i + 1:], B.NAO_BATE)
        self.recusa(linha[:-1], B.INCOMPLETO)
        self.recusa(linha + "1", B.INCOMPLETO)

    def test_o_que_nao_e_codigo(self):
        for t in ("", None, "   ", "pagar a luz", "123", "https://exemplo.com/" + "9" * 40, "9" * 800):
            self.recusa(t, B.NAO_E)

    def test_o_que_conferir_antes_de_pagar(self):
        l = {"codigo": B.ler(do_banco())["codigo"], "valor": 123.45, "data": "2027-01-15"}
        self.assertEqual(B.conferir(l), "")
        self.assertEqual(B.conferir({**l, "valor": 120}), "Confira antes de pagar: o código é de R$ 123,45.")
        self.assertEqual(B.conferir({**l, "data": "2027-01-10"}), "Confira antes de pagar: o código vence em 15/01/2027.")
        self.assertEqual(B.conferir({**l, "valor": 1, "data": ""}), "Confira antes de pagar: o código é de R$ 123,45 e vence em 15/01/2027.")
        # 16/01/2027 é sábado: a conta na sexta ou na segunda é a mesma
        sab = {**l, "codigo": B.ler(do_banco(fator="1693"))["codigo"]}
        self.assertEqual([B.conferir({**sab, "data": x}) for x in ("2027-01-15", "2027-01-16", "2027-01-18")], ["", "", ""])
        self.assertTrue(B.conferir({**sab, "data": "2027-01-19"}))
        self.assertEqual(B.conferir({**l, "codigo": pix(valor="")}), "O Pix não traz o valor. Confira no banco.")
        self.assertEqual(B.conferir({**l, "codigo": de_consumo(tipo="7")}), "O código não traz o valor. Confira no banco.")
        self.assertEqual(B.conferir({**l, "codigo": "123"}), B.NAO_E)

    def test_o_que_vai_ao_cronologia_e_as_ias(self):
        import json
        from datetime import date
        import ferramentas
        import integracao
        cod = B.ler(do_banco())["codigo"]
        base = {"tipo": "despesa", "valor": 123.45, "categoria": "", "conta": "", "cartao": False, "data": "2027-01-15", "pago": False}
        d = {"lancamentos": [{**base, "id": "a", "descricao": "Curso", "codigo": cod}, {**base, "id": "b", "descricao": "Outra", "valor": 10, "codigo": cod},
                             {**base, "id": "c", "descricao": "Paga", "codigo": cod, "pago": True}, {**base, "id": "d", "descricao": "Sem"}],
             "recorrencias": [], "contas": [], "categorias": [], "bancos": [], "ajustes": {}}
        cs = {c["descricao"]: c for c in integracao.listar(d, date(2027, 1, 1), date(2027, 1, 31), date(2027, 1, 2))["contas"]}
        self.assertEqual({k: (c.get("codigo"), c.get("codigo_aviso")) for k, c in cs.items()},
                         {"Curso": (cod, None), "Outra": (cod, "Confira antes de pagar: o código é de R$ 123,45."), "Paga": (None, None), "Sem": (None, None)})
        r = ferramentas._contas_a_pagar(d, {"de": "2027-01-01", "ate": "2027-01-31"}, date(2027, 1, 2))
        txt = r if isinstance(r, str) else json.dumps(r, ensure_ascii=False)
        self.assertNotIn(cod, txt)
        self.assertIn("Guardado: copie nas Contas a pagar", txt)
        self.assertIn("Confira antes de pagar: o código é de R$ 123,45.", txt)


if __name__ == "__main__":
    unittest.main()
