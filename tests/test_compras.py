"""1.205.0 (GE-N02): a compra do cartão pelo aviso do banco: a leitura do aviso, o banco e os celulares. Lojas, finais e valores
inventados; os textos seguem o jeito dos avisos dos bancos daqui."""
import json
import os
import sys
import time
import unittest
from unittest import mock

sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "gerencia", "app"))
import compras as C  # noqa: E402
from tests.test_emails import S, ComServidor, WSFalso, esperar  # noqa: E402

VALEM = [
    ("Compra no crédito aprovada", "Compra de R$ 25,90 APROVADA em PADARIA LUME para o cartão com final 1234.", "Padaria Lume", 25.9, True, 0),
    ("Compra no débito aprovada", "Compra de R$ 1.025,90 APROVADA em Mercado Solaris", "Mercado Solaris", 1025.9, False, 0),
    ("", "Compra aprovada no cartão final 1234 - MERCADO SOLARIS valor RS 100,00 em 01/02, às 14h20.", "Mercado Solaris", 100, True, 0),
    ("Compra aprovada", "BANCO: COMPRA APROVADA NO CARTAO FINAL 1234 EM 01/02/2026 14:20. VALOR DE R$ 50,00 PADARIA LUME.", "Padaria Lume", 50, True, 0),
    ("", "Compra no cartão final 1234, de R$ 50,00, em 01/02/26, às 14:20, em FARMACIA AURORA, aprovada.", "Farmacia Aurora", 50, True, 0),
    ("Compra no crédito aprovada", "Sua compra no cartão final 1234 no valor de R$ 50,00, dia 01/02/2026 às 14:20, em POSTO DA ANA, foi aprovada.", "Posto da Ana", 50, True, 0),
    ("", "Você fez uma compra de R$ 12,00 em Café do Beto com o cartão final 1234.", "Café do Beto", 12, True, 0),
    ("CAIXA", "Compra aprovada LOJA LUME R$ 80,00 01/02 às 14:20, cartão final 1234", "Loja Lume", 80, True, 0),
    ("Compra aprovada", "R$ 120,00 em 3x em LOJA LUME no cartão final 1234", "Loja Lume", 40, True, 3),
    ("Compra aprovada", "3x de R$ 40,00 em LOJA LUME no crédito", "Loja Lume", 40, True, 3),
    ("Pagamento aprovado", "Você pagou R$ 18,50 em Lanches da Ana", "Lanches da Ana", 18.5, False, 0),
    ("Compra aprovada", "Limite disponível de R$ 900,00. Compra de R$ 30,00 em LIVRARIA AURORA no cartão.", "Livraria Aurora", 30, True, 0),
    ("Compra aprovada", "Compra de R$ 30,00 no cartão final 1234.", "", 30, True, 0),
    ("Compra aprovada", "R$ 45,00 em Bistrô & Cia. Não reconhece a compra? Fale com o banco.", "Bistrô & Cia", 45, True, 0),
    ("", "Compra aprovada na loja Lume: R$ 45,00 no cartão", "Lume", 45, True, 0),
]
NAO_VALEM = [
    ("Compra negada", "Compra de R$ 25,90 negada em PADARIA LUME."), ("Compra não autorizada", "Compra de R$ 25,90 em PADARIA LUME não foi aprovada."),
    ("Estorno", "O estorno da compra de R$ 25,90 em PADARIA LUME foi aprovado."), ("Fatura", "Sua fatura de R$ 900,00 vence amanhã."),
    ("Pix recebido", "Você recebeu R$ 50,00 de Beto."), ("Aproveite", "Compra de R$ 50,00 ou mais ganha cupom."), ("", ""),
    ("Compra aprovada", "Compra de US$ 20,00 em LOJA LUME."), ("Compra aprovada", "Compra de R$ 0,00 em LOJA LUME."), ("Oi", "Vamos à compra do mês? R$ 50,00"),
]


class Compras(unittest.TestCase):
    def test_le_o_aviso_da_compra(self):
        for titulo, texto, loja, valor, cartao, vezes in VALEM:
            with self.subTest(texto=texto):
                self.assertEqual(C.ler(titulo, texto), {"loja": loja, "valor": valor, "cartao": cartao, "parcelas_total": vezes})

    def test_o_que_nao_e_compra_feita(self):
        for titulo, texto in NAO_VALEM:
            with self.subTest(titulo=titulo, texto=texto):
                self.assertIsNone(C.ler(titulo, texto))

    def test_o_banco(self):
        self.assertEqual(C.banco_do_aviso("com.nu.production", ""), "Nubank")
        self.assertEqual(C.banco_do_aviso("com.bancolua.app", "", ["Banco Lua"]), "Banco Lua")
        self.assertEqual(C.banco_do_aviso("com.google.android.apps.messaging", "BANCO LUA: compra aprovada", ["Sol", "Banco Lua"]), "Banco Lua")
        self.assertEqual(C.banco_do_aviso("com.outro", "nada", ["Banco Lua", ""]), "")

    def test_do_sensor(self):
        e = {"entity_id": "sensor.x", "state": "Compra de R$ 25,90 APROVADA em PADARIA LUME", "last_changed": "2026-11-02T12:00:00+00:00",
             "attributes": {"package": "com.nu.production", "android.title": "Compra no crédito aprovada", "post_time": 1793620800000}}
        it = C.do_sensor(e)
        self.assertEqual((it["descricao"], it["valor"], it["banco"], it["cartao"], it["data"][:7]), ("Padaria Lume", 25.9, "Nubank", True, "2026-11"))
        self.assertNotIn("Compra de R$", str(it))  # o texto do aviso não vai junto
        e["attributes"].pop("post_time")
        self.assertEqual(C.do_sensor(e)["data"], "2026-11-02")
        self.assertIsNone(C.do_sensor(dict(e, last_changed="x")))
        self.assertIsNone(C.do_sensor({"state": "Compra"}))
        self.assertIsNone(C.do_sensor(None))

    def test_os_celulares(self):
        reg = [{"entity_id": "sensor.pixel_ana_ultima_notificacao", "platform": "mobile_app", "unique_id": "abc_last_notification", "device_id": "d1"},
               {"entity_id": "sensor.pixel_ana_removida", "platform": "mobile_app", "unique_id": "abc_last_removed_notification", "device_id": "d1"},
               {"entity_id": "sensor.velho", "platform": "mobile_app", "unique_id": "z_last_notification", "disabled_by": "user"}, None]
        ests = [{"entity_id": "sensor.celular_do_beto_last_notification"}, {"entity_id": "sensor.pixel_ana_ultima_notificacao"}, {"entity_id": "sun.sun"}, None]
        self.assertEqual(C.celulares(reg, [{"id": "d1", "name": "Pixel Ana", "name_by_user": "Celular da Ana"}, None], ests),
                         [{"ent": "sensor.pixel_ana_ultima_notificacao", "nome": "Celular da Ana", "aparelho": "Pixel Ana"},
                          {"ent": "sensor.celular_do_beto_last_notification", "nome": "Celular do beto", "aparelho": "Celular do beto"}])
        self.assertEqual(C.celulares(None, None, None), [])


ANA, BETO = "sensor.celular_da_ana_last_notification", "sensor.celular_do_beto_last_notification"


def aviso(texto="Compra de R$ 25,90 APROVADA em PADARIA LUME para o cartão com final 1234.", ent=ANA, s=0, pacote="com.bancolua.app"):
    ms = int((time.time() + s) * 1000)
    return {"entity_id": ent, "state": texto[:255], "attributes": {"package": pacote, "android.title": "Compra no crédito aprovada", "android.text": texto, "post_time": ms}}


class Servidor(ComServidor):
    def setUp(self):
        super().setUp()
        self.ajustar(email=False, ia=False, compras=True, compras_fora=[])
        with S.TRAVA:
            d = S.ler()
            d["bancos"] = [{"id": "b-lua", "nome": "Banco Lua", "contas": [{"id": "c-beto", "pessoa": "Beto", "cartao": True}, {"id": "c-ana", "pessoa": "Ana", "cartao": True}]}]
            S.salvar(d, versao=False)
        cel = [{"ent": ANA, "nome": "Celular da Ana", "pessoa": "Ana Maria"}, {"ent": BETO, "nome": "Celular do Beto", "pessoa": ""}]
        self.cel = mock.patch.object(S, "compras_celulares", lambda forcar=False: cel)
        self.cel.start()
        self.addCleanup(mock.patch.stopall)

    def linhas(self):
        return [x["descricao"] for it in self.itens() for x in (it.get("resultado") or {}).get("lancamentos", [])]

    def test_as_compras_se_juntam_num_item_para_conferir(self):
        um = aviso()
        eid = S.compra_chegou(um)
        self.assertIsNone(S.compra_chegou(um), "o mesmo aviso, de novo (o Home Assistant reiniciou)")
        self.assertEqual(S.compra_chegou(aviso("Compra de R$ 40,00 APROVADA em FARMACIA AURORA", s=5)), eid)
        self.assertIsNone(S.compra_chegou(aviso("Sua fatura vence amanhã", s=9)))
        self.assertIsNone(S.compra_chegou(aviso("Compra de R$ 9,00 APROVADA em LOJA VELHA", s=-90000)), "de ontem para trás, não")
        self.assertEqual(self.linhas(), ["Padaria Lume", "Farmacia Aurora"])
        d = S.ler()
        pend = S.emails_pendentes(d)
        self.assertEqual([(x["origem"], x["de"], x["estado"]) for x in pend], [("celular", "Compras do cartão", "conferir")], "sem a IA ligada")
        self.assertNotIn("APROVADA", json.dumps(self.itens()), "o texto do aviso não se guarda")
        av = S.integracao.avisos(d, pend)[0]
        self.assertEqual((av["tipo"], av["titulo"], av["texto"], av["valor"]), ("compra", "Compras do cartão", "Para conferir · 2 lançamentos", 65.9))
        self.assertEqual([(i["conta"], i["no_cartao"]) for i in S.ferramentas.linhas_email(d, pend[0]["resultado"])], [("c-ana", True)] * 2, "a conta de quem é o celular")
        self.ajustar(compras=False)
        self.assertEqual((S.emails_pendentes(S.ler()), S.compra_chegou(aviso(s=20))), ([], None))

    def test_o_mesmo_cartao_em_dois_celulares(self):
        S.compra_chegou(aviso())
        self.assertIsNone(S.compra_chegou(aviso(ent=BETO, s=2)))
        self.assertEqual(self.linhas(), ["Padaria Lume"])
        meio = "Compra de R$ 50,00 APROVADA em CANTINA SOLARIS"  # sem o final do cartão, podem ser os dois dividindo a conta
        S.compra_chegou(aviso(meio, s=10)), S.compra_chegou(aviso(meio, ent=BETO, s=11))
        self.assertEqual(self.linhas().count("Cantina Solaris"), 2)
        self.ajustar(compras_fora=[BETO, "lixo", BETO])
        self.assertEqual(S.ler()["ajustes"]["compras_fora"], [BETO])
        self.assertIsNone(S.compra_chegou(aviso("Compra de R$ 8,00 APROVADA em LOJA X1", ent=BETO, s=30)))

    def test_a_compra_que_entrou_com_a_janela_aberta_fica(self):
        eid = S.compra_chegou(aviso())
        S.compra_chegou(aviso("Compra de R$ 40,00 APROVADA em FARMACIA AURORA", s=5))
        S.email_fecha(eid, "feito", 1)
        self.assertEqual((self.linhas(), self.itens()[0]["estado"]), (["Farmacia Aurora"], "conferir"))
        S.compra_chegou(aviso("Compra de R$ 41,00 APROVADA em LOJA LUME", s=6)), S.compra_chegou(aviso("Compra de R$ 42,00 APROVADA em LOJA SOL", s=7))
        S.email_resto(eid, [0], [], vistas=2)
        self.assertEqual(self.linhas(), ["Farmacia Aurora", "Loja Sol"])
        S.email_fecha(eid, "ignorado", 2)
        self.assertEqual(self.itens()[0]["estado"], "ignorado")
        self.assertNotEqual(S.compra_chegou(aviso("Compra de R$ 43,00 APROVADA em LOJA LUA", s=8)), eid, "a próxima abre outro")

    def test_pelo_correria(self):
        S.compra_chegou(aviso())
        S.compra_chegou(aviso("Compra de R$ 40,00 APROVADA em FARMACIA AURORA", s=5))
        t, _ = S.ferramenta_email("faturas_do_email", {})
        self.assertIn("Compras do cartão (pelo aviso do banco)", t)
        eid = self.itens()[0]["id"]
        t, _ = S.ferramenta_email("lancar_fatura_do_email", {"id": eid, "linhas": [1]})
        self.assertIn("Lançado das compras do cartão", t)
        self.assertEqual(self.linhas(), ["Farmacia Aurora"])
        l = [x for x in S.ler()["lancamentos"] if x["descricao"] == "Padaria Lume"][-1]
        self.assertEqual((l["valor"], l["conta"], l["cartao"]), (25.9, "c-ana", True))
        t, _ = S.ferramenta_email("ignorar_fatura_do_email", {"id": eid})
        self.assertIn("compras do cartão", t)
        self.assertEqual(S.emails_pendentes(S.ler()), [])

    def test_a_escuta(self):
        with mock.patch.object(S, "ESCUTA_COMPRAS", None):
            self.assertEqual([(c["pessoa"], c["on"]) for c in S.compras_estado(S.ler())["celulares"]], [("Ana Maria", True), ("", True)])
        p = S._compras_pedido()
        self.assertEqual((p["type"], p["trigger"]["entity_id"]), ("subscribe_trigger", [ANA, BETO]))
        self.resposta = aviso()
        S.compras_de_agora()
        self.assertEqual([c for _, c, _ in self.pedidos], ["/states/" + ANA, "/states/" + BETO])
        self.assertEqual(self.linhas(), ["Padaria Lume"])
        self.assertEqual(S._compras_dados({"variables": {"trigger": {"to_state": {"a": 1}}}}), {"a": 1})
        self.assertIsNone(S._compras_dados({}))
        self.ajustar(compras_fora=[ANA, BETO])
        self.assertIsNone(S._compras_pedido())
        # a Escuta com o pedido dela: liga, trata o de agora e o que chega; mudou o pedido, conecta de novo
        pedidos, chegou, agora = [], [], []
        quer = {"p": None}
        ws = WSFalso(lambda c: pedidos.append(c) or [{"id": 1, "type": "result", "success": True}, {"id": 1, "type": "event", "event": {"variables": {"trigger": {"to_state": {"n": len(pedidos)}}}}}])
        self.addCleanup(ws.fechar)
        e = S.emails.Escuta(ws.url, "token-teste", chegou.append, lambda: True, lambda *a: None, espera=0.1, atraso=0.05, nome="Compras", pedido=lambda: quer["p"],
                            dados=S._compras_dados, ao_ligar=lambda: agora.append(1))
        self.addCleanup(e.parar)
        e.iniciar()
        time.sleep(0.3)
        self.assertEqual(pedidos, [], "sem nenhum celular, nem conecta")
        quer["p"] = {"type": "subscribe_trigger", "n": 1}
        self.assertTrue(esperar(lambda: chegou and agora))
        quer["p"] = {"type": "subscribe_trigger", "n": 2}
        self.assertTrue(esperar(lambda: len(pedidos) >= 2 and pedidos[-1]["n"] == 2))


class Celulares(unittest.TestCase):
    def test_pelos_registros_do_home_assistant(self):
        reg = [{"entity_id": ANA, "platform": "mobile_app", "unique_id": "x_last_notification", "device_id": "d1"}]
        falso = lambda url, token, c: reg if "entity" in c["type"] else [{"id": "d1", "name": "Pixel Ana", "name_by_user": "Celular da Ana"}]  # noqa: E731
        pessoas = mock.Mock(pessoas=lambda: [{"nome": "Ana", "celulares": ["mobile_app_pixel_ana"]}])
        S._cels.update(t=0, v=None)
        self.addCleanup(S._cels.update, t=0, v=None)
        with mock.patch.object(S, "TOKEN", ""), mock.patch.object(S, "IA_MOCK", False):
            self.assertIsNone(S.compras_celulares())
        with mock.patch.object(S, "TOKEN", "t"), mock.patch.object(S, "IA_MOCK", False), mock.patch.object(S.voz, "_ws_comando", falso), \
                mock.patch.object(S, "AVISOS", pessoas), mock.patch.object(S, "ha_request", lambda *a, **k: []):
            quero = [{"ent": ANA, "nome": "Celular da Ana", "pessoa": "Ana"}]
            self.assertEqual(S.compras_celulares(), quero)
            with mock.patch.object(S.voz, "_ws_comando", side_effect=OSError("caiu")):
                self.assertEqual((S.compras_celulares(), S.compras_celulares(True)), (quero, quero), "guardado, e o de antes quando não responde")
        with mock.patch.object(S, "IA_MOCK", True), mock.patch.dict(os.environ):
            os.environ.pop("GERENCIA_HA_WS", None)
            self.assertEqual(S.compras_celulares()[0]["pessoa"], "Ana")


if __name__ == "__main__":
    unittest.main()
