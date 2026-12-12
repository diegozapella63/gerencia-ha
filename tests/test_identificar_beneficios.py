"""1.158.0 (o dono: "no gerencia, criar, igual já temos no inventaria o Pesquisas com IA, que nesse momento deve identificar os
benefícios dos cartões (igual o Editar BANCO)"; "já tem aba de beneficios, jogar lá dentro o Identificar Beneficios dos
cartões"): a ferramenta identificar_beneficios do CorrerIA (o cartão da tela, no test_tela_beneficios). Bancos e pessoas
inventados."""
import unittest
from unittest import mock

from tests.base import importar_servidor

S = importar_servidor()


class Ferramenta(unittest.TestCase):
    def setUp(self):
        with S.TRAVA:
            d = S.ler()
            self.antes = {k: d.get(k) for k in ("bancos", "ajustes")}
            d["bancos"] = [{"id": "b-azul", "nome": "Banco Azul", "cor": "#2563EB", "contas": [
                               {"id": "c-ana", "pessoa": "Ana", "cartao": True, "cartao_nivel": "Platinum"},
                               {"id": "c-beto", "pessoa": "Beto", "cartao": False}]},
                           {"id": "b-verde", "nome": "Banco Verde", "contas": [{"id": "c-verde", "pessoa": "", "cartao": True}]}]
            d["ajustes"]["ia"] = True
            S.salvar(d, versao=False)
        self.addCleanup(self.voltar)

    def voltar(self):
        with S.TRAVA:
            d = S.ler()
            d.update({k: v for k, v in self.antes.items() if v is not None})
            S.salvar(d, versao=False)

    def usar(self, **a):
        return S.usar_ferramenta({"nome": "identificar_beneficios", "argumentos": a, "cliente": "CorrerIA"})["texto"]

    def test_no_catalogo_e_so_pelo_servidor(self):
        f = next(x for x in S.ferramentas.FERRAMENTAS if x["nome"] == "identificar_beneficios")
        self.assertFalse(f["grava"])
        self.assertEqual(f["entrada"]["required"], ["conta"])
        with self.assertRaises(LookupError):
            S.ferramentas.chamar("identificar_beneficios", {"conta": "Banco Verde"}, S.ler())

    def test_identifica_pela_conta_sem_gravar(self):
        rev = S.ler()["rev"]
        t = self.usar(conta="banco verde")
        self.assertTrue(t.startswith("Benefícios de Banco Verde, pelo que a IA sabe (confira)"), t)
        self.assertIn("origem: conta:c-verde (Banco Verde)", t)
        self.assertIn("- Sala VIP: 2 (contagem)", t)
        t = self.usar(conta="Azul · Ana")
        self.assertIn("origem: conta:c-ana (Banco Azul · Ana)", t)
        self.assertEqual((S.ler()["rev"], S.CORRERIA_USO["ultimo"]["nome"]), (rev, "identificar_beneficios"), "nada gravado")

    def test_os_erros_dizem_as_contas(self):
        for conta, parte in (("", "Diga a conta"), ("Banco Roxo", "Conta não encontrada: Banco Roxo"), ("Azul", "Mais de uma conta com «Azul»")):
            with self.assertRaises(ValueError) as cm:
                self.usar(conta=conta)
            self.assertIn(parte, str(cm.exception))
            self.assertIn("As contas: Banco Azul · Ana, Banco Azul · Beto, Banco Verde.", str(cm.exception))
        with S.TRAVA:
            d = S.ler()
            d["ajustes"]["ia"] = False
            S.salvar(d, versao=False)
        with self.assertRaisesRegex(ValueError, "A IA está desligada"):
            self.usar(conta="Banco Verde")

    def test_o_erro_da_ia_passa(self):
        with mock.patch.object(S, "beneficios_ler", side_effect=ValueError("A IA não sabe os benefícios de Banco Verde.")):
            with self.assertRaisesRegex(ValueError, "não sabe"):
                self.usar(conta="Banco Verde")


if __name__ == "__main__":
    unittest.main()
