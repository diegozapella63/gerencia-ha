"""1.193.0 (o combinado dos 8 apps; o dono: "sim para todos"): só quem administra o Home Assistant importa, restaura e apaga tudo.
O servidor confere antes de olhar o que veio; exportar, criar backup e gravar continuam para todos. A casa inventada: a Ana
administra, o Beto não. A tela está no test_tela_sistema.py (TestSoQuemAdministra1193)."""
import http.client
import json
import unittest

from tests.base import Servidor, WSFalso

CASA = [{"id": "u-ana", "is_owner": True, "group_ids": ["system-admin"]}, {"id": "u-beto", "is_owner": False, "group_ids": ["system-users"]}]
SO = "Só quem administra o Home Assistant "


class SoQuemAdministra(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.fora, cls.perguntas = False, []

        def responder(cmd):
            cls.perguntas.append(cmd["type"])
            return [("cortar",)] if cls.fora else [{"id": cmd["id"], "type": "result", "success": True, "result": CASA}]
        cls.ws = WSFalso(responder, token=None)
        cls.s = Servidor(env={"GERENCIA_HA_WS": cls.ws.url})

    @classmethod
    def tearDownClass(cls):
        cls.s.parar()
        cls.ws.fechar()

    def como(self, quem, metodo, rota, corpo=None):
        return self.s.pedir(metodo, rota, corpo, {"X-Remote-User-Id": quem, "X-Nome-Arquivo": "dados.json"})[::2]

    def casa(self):
        d = self.s.get("/api/state")[2]
        return [i["nome"] for i in d["investimentos"]], d["rev"], sorted(v["nome"] for v in self.s.get("/api/versoes")[2])

    def test_so_quem_administra_importa_restaura_e_apaga(self):
        inv = lambda nome: [{"id": "i1", "nome": nome, "valor": 10, "indexador": "parado"}]  # noqa: E731
        self.perguntas.clear()
        d = self.s.get("/api/state")[2]
        self.assertEqual(self.como("u-beto", "PUT", "/api/state", {**d, "investimentos": inv("Reserva")})[0], 200, "gravar é de todos")
        st, r = self.como("u-beto", "POST", "/api/backup", {})
        self.assertEqual(st, 200, "criar o backup é de todos")
        st, z = self.como("u-beto", "GET", "/api/export/zip")
        self.assertEqual((st, z[:2]), (200, b"PK"), "e exportar também")
        self.assertEqual(self.perguntas, [], "sem perguntar nada ao Home Assistant")
        d = self.s.get("/api/state")[2]
        self.assertEqual(self.como("u-ana", "PUT", "/api/state", {**d, "investimentos": [], "zerar": True})[0], 200, "a Ana administra")
        versao = next(v["nome"] for v in self.s.get("/api/versoes")[2] if v["motivo"] == "antes-de-apagar")
        d = self.s.put("/api/state", {**self.s.get("/api/state")[2], "investimentos": inv("Depois")})[2]
        antes, bom = self.casa(), json.dumps({"investimentos": inv("De fora")}).encode()
        pedidos = (("POST", "/api/importar", bom, "importa dados."), ("POST", "/api/importar", b"lixo", "importa dados."), ("POST", "/api/importar", b"A" * (5 << 20), "importa dados."),
                   ("POST", "/api/versoes/restaurar", {"nome": versao}, "restaura uma cópia."), ("POST", "/api/versoes/restaurar", {}, "restaura uma cópia."),
                   ("POST", "/api/backups/restaurar", {"nome": r["arquivo"]}, "restaura uma cópia."), ("PUT", "/api/state", {**d, "investimentos": [], "zerar": True}, "apaga tudo."))
        for quem in ("u-beto", "u-que-saiu"):
            for metodo, rota, corpo, fim in pedidos:
                with self.subTest(quem=quem, rota=rota, corpo=str(corpo)[:40]):
                    self.assertEqual((self.como(quem, metodo, rota, corpo), self.casa()), ((403, {"erro": SO + fim, "codigo": "so_adm"}), antes))
        self.assertEqual(set(self.perguntas), {"config/auth/list"})
        # sem a resposta do Home Assistant, ninguém apaga na dúvida
        type(self).fora = True
        self.addCleanup(setattr, type(self), "fora", False)
        nao_sei = "Não consegui conferir quem administra o Home Assistant. Espere um pouco e tente de novo."
        for metodo, rota, corpo, _ in pedidos:
            self.assertEqual(self.como("u-ana", metodo, rota, corpo), (503, {"erro": nao_sei, "codigo": "so_adm"}), rota)
        self.assertEqual(self.casa(), antes)
        type(self).fora = False
        for metodo, rota, corpo, nome in ((*pedidos[0][:3], ["De fora"]), (*pedidos[3][:3], ["Reserva"]), (*pedidos[5][:3], ["Reserva"])):
            st, d = self.como("u-ana", metodo, rota, corpo)
            self.assertEqual((st, [i["nome"] for i in d["investimentos"]]), (200, nome), rota)

    def test_o_tamanho_do_pedido_que_nao_e_numero(self):
        """A recusa não depende do que veio: com um Content-Length quebrado, a pessoa recebe a mesma frase."""
        c = http.client.HTTPConnection("127.0.0.1", self.s.porta, timeout=10)
        self.addCleanup(c.close)
        c.putrequest("POST", "/api/importar")
        c.putheader("Content-Length", "muito")
        c.putheader("X-Remote-User-Id", "u-beto")
        c.endheaders()
        r = c.getresponse()
        self.assertEqual((r.status, json.loads(r.read())["erro"]), (403, SO + "importa dados."))


if __name__ == "__main__":
    unittest.main()
