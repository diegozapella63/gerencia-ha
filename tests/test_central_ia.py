"""1.169.0: o Claude e o Gemini do CorrerIA nas caixas de seleção das IAs (central_ia.py e o caminho único do server.py),
contra um CorrerIA de mentira (sem rede): o central.json, as opções com e sem ele e sem a opção CorrerIA, o corpo e os
cabeçalhos, o url e depois o ip_url, cada erro, os anexos (fotos, PDFs, o PDF do e-mail) e o Uso da IA. Dados inventados."""
import base64
import json
import os
import threading
import time
import unittest
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from unittest import mock

from tests.base import ServidorFalso, importar_servidor, pasta_temp, porta_fechada
S = importar_servidor()
import central_ia as C  # noqa: E402  (o importar_servidor põe gerencia/app no caminho)
from tests.test_emails import arq, evento, resposta_fetch_part  # noqa: E402

JPG = b"\xff\xd8\xff\xe0" + b"\1" * 300 + b"\xff\xd9"
B64 = "data:image/jpeg;base64," + base64.b64encode(JPG).decode()
LIDO = {"lancamentos": [{"tipo": "despesa", "descricao": "Farmácia", "valor": 32.5, "data": "2026-11-01"}], "investimentos": []}
USO = {"entrada": 1200, "saida": 300, "custo_usd": 0.0042}


class CorreriaFalso:
    """O CorrerIA de mentira: responder(corpo) -> (status, json ou bytes, cabeçalhos) ou ("dorme", segundos); guarda os
    pedidos (caminho, cabeçalhos, corpo) em .pedidos."""

    def __init__(self, responder=None):
        self.responder = responder or (lambda corpo: (200, {"data": LIDO, "ia": corpo["ia"], "modelo": "modelo-x", "uso": USO}, {}))
        self.pedidos = []
        dono = self

        class H(BaseHTTPRequestHandler):
            def log_message(self, *a):
                pass

            def do_POST(self):
                corpo = json.loads(self.rfile.read(int(self.headers.get("Content-Length") or 0)) or b"{}")
                dono.pedidos.append((self.path, dict(self.headers), corpo))
                r = dono.responder(corpo)
                if r[0] == "dorme":
                    time.sleep(r[1])
                    r = (200, {"data": "tarde"}, {})
                status, resp, cab = r
                dados = resp if isinstance(resp, bytes) else json.dumps(resp).encode()
                try:
                    self.send_response(status)
                    for k, v in dict({"Content-Type": "application/json"}, **cab).items():
                        self.send_header(k, v)
                    self.send_header("Content-Length", str(len(dados)))
                    self.end_headers()
                    self.wfile.write(dados)
                except OSError:
                    pass  # quem pediu já desistiu (o tempo esgotado)

        self.srv = ThreadingHTTPServer(("127.0.0.1", 0), H)
        self.url = f"http://127.0.0.1:{self.srv.server_address[1]}"
        threading.Thread(target=self.srv.serve_forever, daemon=True).start()

    def fechar(self):
        self.srv.shutdown()
        self.srv.server_close()


def central(arq_, url, ip_url=None, ia=("correria.claude", "correria.gemini"), rota="/api/central/gerar", **extra):
    os.makedirs(os.path.dirname(arq_), exist_ok=True)
    nomes = {"correria.claude": "Claude (pelo CorrerIA)", "correria.gemini": "Gemini (pelo CorrerIA)"}
    c = {"versao": 1, "url": url, "ip_url": ip_url, "gerar": {"rota": rota},
         "ia": [{"id": i, "nome": nomes.get(i, i), "modelo": "modelo-" + i[9:]} for i in ia], **extra}
    with open(arq_, "w", encoding="utf-8") as f:
        json.dump(c, f)
    return arq_


# ---------------------------------------------------------------------------------------------------------------
class TestModulo(unittest.TestCase):
    """central_ia.py sozinho: igual nos apps em Python (como o lib/correria.js dos apps em Node)."""

    def setUp(self):
        self.arq = os.path.join(pasta_temp(), "correria", "central.json")
        self.cr = CorreriaFalso()
        self.addCleanup(self.cr.fechar)
        self.logs = []

    def gerar(self, ia="correria.claude", pedido=None, arquivos=(), timeout=5):
        return C.gerar(self.arq, ia, "chave-de-teste-1234", "gerencia", pedido or {"task_name": "t", "instructions": "i"}, arquivos,
                       timeout=timeout, log=self.logs.append)

    def erro(self, responder, **kw):
        self.cr.responder = responder
        with self.assertRaises(C.Erro) as e:
            self.gerar(**kw)
        return e.exception.codigo, str(e.exception)

    def test_o_arquivo_fica_ao_lado_da_pasta_do_app(self):
        self.assertEqual(C.arquivo("/share/gerencia"), os.path.join("/share", "correria", "central.json"))
        self.assertEqual(C.arquivo("/share/gerencia/"), os.path.join("/share", "correria", "central.json"))
        self.assertEqual(S.CENTRAL_ARQ, os.path.join(os.path.dirname(S.SHARE_DIR.rstrip("/\\")), "correria", "central.json"))

    def test_ler_o_central_json(self):
        self.assertIsNone(C.ler(self.arq), "sem o arquivo: o CorrerIA sem chave nenhuma")
        self.assertIsNone(C.ler(None))
        os.makedirs(os.path.dirname(self.arq), exist_ok=True)
        for ruim in ("{", "[]", "3"):
            with open(self.arq, "w") as f:
                f.write(ruim)
            self.assertIsNone(C.ler(self.arq), ruim)
        central(self.arq, "http://correria:8099/", "http://10.0.0.5:8099")
        self.assertEqual(C.ler(self.arq), {"url": "http://correria:8099", "ip_url": "http://10.0.0.5:8099", "rota": "/api/central/gerar",
                                           "ia": [{"id": "correria.claude", "nome": "Claude (pelo CorrerIA)", "modelo": "modelo-claude"},
                                                  {"id": "correria.gemini", "nome": "Gemini (pelo CorrerIA)", "modelo": "modelo-gemini"}]})
        # só os dois ids, sem repetir; o nome de reserva; sem gerar, sem endereço ou com a rota estranha, nenhuma
        with open(self.arq, "w") as f:
            json.dump({"url": "http://x:1", "gerar": {"rota": "/g"}, "ia": [{"id": "correria.gemini", "nome": "  Gemini   lá "}, {"id": "correria.gemini"},
                                                                          {"id": "ai_task.outra"}, "x", {"id": "correria.claude", "nome": " ", "modelo": 3}]}, f)
        self.assertEqual(C.ler(self.arq)["ia"], [{"id": "correria.gemini", "nome": "Gemini lá", "modelo": ""},
                                                 {"id": "correria.claude", "nome": "Claude pelo CorrerIA", "modelo": ""}])
        for c in ({"url": "http://x:1", "ia": [{"id": "correria.claude"}]}, {"url": "ftp://x", "gerar": {"rota": "/g"}, "ia": [{"id": "correria.claude"}]},
                  {"url": "http://x:1", "gerar": {"rota": "/g?x=1"}, "ia": [{"id": "correria.claude"}]}, {"url": "http://x:1", "gerar": {"rota": "/g"}, "ia": {}}):
            with open(self.arq, "w") as f:
                json.dump(c, f)
            self.assertEqual(C.ler(self.arq)["ia"], [], c)
            self.assertEqual(C.opcoes(self.arq), [], c)

    def test_opcoes(self):
        self.assertEqual(C.opcoes(None), [], "a opção CorrerIA desligada no app")
        self.assertEqual(C.opcoes(self.arq), [], "sem o arquivo")
        central(self.arq, self.cr.url, ia=("correria.gemini",))
        self.assertEqual(C.opcoes(self.arq), [{"id": "correria.gemini", "nome": "Gemini (pelo CorrerIA)", "imagens": True, "central": True, "modelo": "modelo-gemini"}])
        self.assertTrue(C.eh_central("correria.claude"))
        self.assertFalse(C.eh_central("ai_task.claude") or C.eh_central(None) or C.eh_central(["correria.claude"]))

    def test_espera_texto(self):
        for seg, txt in ((45, "45 s"), (44.2, "45 s"), (60, "1 min"), (700, "12 min"), (3600, "1 h"), (12000, "3 h 20 min"), ("90", "2 min"),
                         (0, ""), (-5, ""), (None, ""), ("depois", ""), (float("inf"), ""), (float("nan"), "")):
            self.assertEqual(C.espera_texto(seg), txt, seg)

    def test_o_corpo_e_os_cabecalhos(self):
        central(self.arq, self.cr.url)
        estrutura = {"total": {"selector": {"number": {}}}}
        r = self.gerar("correria.gemini", {"task_name": "GerencIA: ler", "instructions": "Leia.", "structure": estrutura, "entity_id": "ignorado"})
        self.assertEqual(r, {"data": LIDO, "ia": "correria.gemini", "modelo": "modelo-x", "uso": USO})
        caminho, cab, corpo = self.cr.pedidos[-1]
        self.assertEqual(caminho, "/api/central/gerar")
        self.assertEqual((cab["Authorization"], cab["X-App"], cab["Content-Type"]), ("Bearer chave-de-teste-1234", "gerencia", "application/json"))
        self.assertEqual(corpo, {"ia": "correria.gemini", "task_name": "GerencIA: ler", "instructions": "Leia.", "structure": estrutura},
                         "o mesmo pedido do ai_task.generate_data, sem o entity_id e sem anexos")
        self.assertFalse(any("chave-de-teste" in x for x in self.logs), "o log nunca tem a chave")
        # a resposta sem ia, modelo e uso: os de reserva
        self.cr.responder = lambda c: (200, {"data": "texto", "uso": {"entrada": "x", "saida": -3, "custo_usd": "0.5"}}, {})
        self.assertEqual(self.gerar(), {"data": "texto", "ia": "correria.claude", "modelo": "", "uso": {"entrada": 0, "saida": 0, "custo_usd": 0.5}})

    def test_os_anexos_em_base64(self):
        central(self.arq, self.cr.url)
        pdf = b"%PDF-1.4 fatura"
        self.gerar(arquivos=[(JPG, "image/jpeg"), (pdf, "application/pdf", "  fatura   nov.pdf "), (B64, "image/png")])
        self.assertEqual(self.cr.pedidos[-1][2]["anexos"], [
            {"nome": "arquivo-1.jpg", "tipo": "image/jpeg", "base64": base64.b64encode(JPG).decode()},
            {"nome": "fatura nov.pdf", "tipo": "application/pdf", "base64": base64.b64encode(pdf).decode()},
            {"nome": "arquivo-3.png", "tipo": "image/png", "base64": base64.b64encode(JPG).decode()}])
        n = len(self.cr.pedidos)
        for arquivos in ([(JPG, "image/jpeg")] * 6, [(b"GIF", "image/bmp")], [("A" * (28 * 1024 * 1024), "image/jpeg")]):
            with self.assertRaises(C.Erro) as e:
                self.gerar(arquivos=arquivos)
            self.assertEqual((e.exception.codigo, str(e.exception)), ("invalid_format", "Pelo CorrerIA vão até 5 arquivos de cada vez (fotos e PDFs), 20 MB ao todo."))
        self.assertEqual(len(self.cr.pedidos), n, "nada vai")
        self.assertEqual(C.anexos([(b"x", None)])[0]["tipo"], "image/jpeg", "sem o tipo: foto")

    def test_url_e_depois_o_ip_url(self):
        central(self.arq, f"http://127.0.0.1:{porta_fechada()}", self.cr.url)
        self.assertEqual(self.gerar()["data"], LIDO, "o url não atende: vai pelo ip_url")
        self.assertEqual(len(self.cr.pedidos), 1)
        central(self.arq, self.cr.url, self.cr.url)
        self.gerar()
        self.assertEqual(len(self.cr.pedidos), 2, "os dois iguais: uma vez só")
        central(self.arq, "", self.cr.url)
        self.gerar()
        self.assertEqual(len(self.cr.pedidos), 3, "só o ip_url")

    def test_tempo_esgotado_nao_tenta_o_ip_url(self):
        lento = CorreriaFalso(lambda c: ("dorme", 1.5))
        self.addCleanup(lento.fechar)
        central(self.arq, lento.url, self.cr.url)
        with self.assertRaises(C.Erro) as e:
            self.gerar(timeout=0.4)
        self.assertEqual((e.exception.codigo, str(e.exception)), ("central_fora", "A IA pelo CorrerIA não respondeu. Tente de novo."))
        self.assertEqual((len(lento.pedidos), len(self.cr.pedidos)), (1, 0), "o CorrerIA pode já estar gerando: não pede de novo")
        self.assertIn("a central não respondeu", self.logs[-1])

    def test_ninguem_atende(self):
        central(self.arq, f"http://127.0.0.1:{porta_fechada()}", f"http://127.0.0.1:{porta_fechada()}")
        with self.assertRaises(C.Erro) as e:
            self.gerar()
        self.assertEqual(e.exception.codigo, "central_fora")

    def test_cada_erro(self):
        central(self.arq, self.cr.url)
        casos = [
            ((429, {"erro": "Limite do dia.", "espera": 12000}, {}), ("cota", "O limite do dia no CorrerIA acabou. Tente de novo em 3 h 20 min.")),
            ((429, {"erro": "Limite do dia."}, {"Retry-After": "45"}), ("cota", "O limite do dia no CorrerIA acabou. Tente de novo em 45 s.")),
            ((429, b"", {}), ("cota", "O limite do dia no CorrerIA acabou. Tente de novo mais tarde.")),
            ((401, {"erro": "A chave não confere."}, {}), ("central_negou", "O CorrerIA não deixou: confira Chaves para os apps no CorrerIA.")),
            ((403, {"erro": "Os apps não podem usar as chaves."}, {}), ("central_negou", "O CorrerIA não deixou: confira Chaves para os apps no CorrerIA.")),
            ((400, {"erro": "Anexo  grande demais."}, {}), ("central_recusou", "O CorrerIA recusou o pedido: Anexo grande demais.")),
            ((400, {}, {}), ("central_recusou", "O CorrerIA recusou o pedido.")),
            ((502, {"erro": "O provedor recusou."}, {}), ("central_fora", "A IA pelo CorrerIA não respondeu. Tente de novo.")),
            ((503, {"erro": "Sem a chave do provedor."}, {}), ("central_fora", "A IA pelo CorrerIA não respondeu. Tente de novo.")),
            ((500, b"<html>", {}), ("central_fora", "A IA pelo CorrerIA não respondeu. Tente de novo.")),
            ((200, {"texto": "sem data"}, {}), ("formato", "A IA pelo CorrerIA não respondeu no formato esperado. Tente de novo.")),
            ((200, b"nada de JSON", {}), ("formato", "A IA pelo CorrerIA não respondeu no formato esperado. Tente de novo.")),
        ]
        for resp, esperado in casos:
            self.assertEqual(self.erro(lambda c, r=resp: r), esperado, resp)
        self.assertIn("respondeu 400 (Anexo grande demais)", "\n".join(self.logs), "o log diz o status e o erro do CorrerIA")

    def test_a_escolhida_saiu(self):
        msg = "O Claude pelo CorrerIA não está mais disponível. Ligue em Mais › Configurações › Integrações › CorrerIA e confira as Chaves para os apps no CorrerIA."
        self.assertEqual(self.erro(lambda c: (200, {"data": 1}, {})), ("gone", msg), "sem o arquivo")
        central(self.arq, self.cr.url, ia=("correria.gemini",))
        self.assertEqual(self.erro(lambda c: (200, {"data": 1}, {})), ("gone", msg), "o arquivo sem ela")
        with self.assertRaises(C.Erro) as e:
            C.gerar(None, "correria.gemini", "k", "gerencia", {})
        self.assertEqual(str(e.exception), msg.replace("Claude", "Gemini"), "a opção CorrerIA desligada no app")
        self.assertEqual(self.cr.pedidos, [], "nada foi pedido")
        self.assertIn("O CorrerIA não está mais", C.saiu("outra"))


# ---------------------------------------------------------------------------------------------------------------
class ComCorreria(unittest.TestCase):
    """O server.py de verdade, sem a IA simulada: um Home Assistant de mentira (com uma tarefa de IA) e o CorrerIA de mentira."""

    def setUp(self):
        self.ha = ServidorFalso({"/services/ai_task/generate_data": (200, {"service_response": {"data": LIDO}}),
                                 "/states": (200, [{"entity_id": "ai_task.ia_da_casa", "attributes": {"friendly_name": "IA da casa", "supported_features": 2}}])})
        self.addCleanup(self.ha.fechar)
        self.cr = CorreriaFalso()
        self.addCleanup(self.cr.fechar)
        self.arq = central(os.path.join(pasta_temp(), "correria", "central.json"), self.cr.url)
        for alvo, v in (("IA_MOCK", False), ("TOKEN", "token-teste"), ("HA_API", self.ha.url), ("CENTRAL_ARQ", self.arq)):
            p = mock.patch.object(S, alvo, v)
            p.start()
            self.addCleanup(p.stop)
        self.ajustar(correria=True)

    def ajustar(self, **aj):
        d = S.vazio()
        d["ajustes"].update(aj)
        S.salvar(d, versao=False)

    def pedidos_ha(self):
        return [p for p in self.ha.pedidos if p[1].startswith("/services/ai_task/")]


class TestNoServidor(ComCorreria):
    def test_as_caixas_com_e_sem_o_central_json_e_a_opcao(self):
        nomes = lambda: [(e["id"], e["nome"]) for e in S.ia_status(S.ler())["entidades"]]
        self.assertEqual(nomes(), [("ai_task.ia_da_casa", "IA da casa"), ("correria.claude", "Claude (pelo CorrerIA)"), ("correria.gemini", "Gemini (pelo CorrerIA)")],
                         "as do Home Assistant e, no fim, as do CorrerIA pelo nome do central.json")
        self.assertTrue(S.ia_status(S.ler())["pronta"])
        os.remove(self.arq)
        self.assertEqual(nomes(), [("ai_task.ia_da_casa", "IA da casa")], "sem o central.json")
        central(self.arq, self.cr.url, ia=("correria.gemini",))
        self.assertEqual(nomes()[1:], [("correria.gemini", "Gemini (pelo CorrerIA)")], "só o que o central.json lista")
        self.ajustar(correria=False)
        self.assertEqual(nomes(), [("ai_task.ia_da_casa", "IA da casa")], "a opção CorrerIA desligada")
        with mock.patch.object(S, "IA_MOCK", True):
            self.ajustar(correria=True)
            self.assertEqual([e["id"] for e in S.ia_status(S.ler())["entidades"]], ["ai_task.simulada", "correria.gemini"], "com a IA simulada (os visuais)")

    def test_fora_do_home_assistant_so_o_correria(self):
        with mock.patch.object(S, "TOKEN", None):
            self.ajustar(correria=True, ia_entidade="correria.claude")
            st = S.ia_status(S.ler())
            self.assertEqual(([e["id"] for e in st["entidades"]], st["pronta"]), (["correria.claude", "correria.gemini"], True))
            self.assertTrue(S.ia_disponivel(S.ler()))
            self.ajustar(correria=True)
            st = S.ia_status(S.ler())
            self.assertEqual((st["pronta"], st["motivo"]), (False, "Nenhuma IA configurada no Home Assistant."),
                             "sem escolher, vale a padrão do Home Assistant, que não há")
            self.assertTrue(st["sem_ia"], "1.171.0: o cartão IA mostra o Como configurar")
            self.assertFalse(S.ia_disponivel(S.ler()))
            self.ajustar(correria=False)
            self.assertEqual(S.ia_status(S.ler())["motivo"], "Fora do Home Assistant a leitura por IA não funciona.")
        with mock.patch.object(S, "ha_request", side_effect=S.ErroHA("Sem resposta do Home Assistant.")):
            self.ajustar(correria=True)
            st = S.ia_status(S.ler())
            self.assertEqual((st["motivo"], len(st["entidades"])), ("Sem resposta do Home Assistant.", 2), "o Home Assistant fora: as do CorrerIA continuam na caixa")

    def test_a_escolhida_que_saiu_nunca_vira_outra(self):
        self.ajustar(correria=True, ia_entidade="correria.claude")
        self.assertTrue(S.ia_disponivel(S.ler()))
        os.remove(self.arq)
        st = S.ia_status(S.ler())
        msg = "O Claude pelo CorrerIA não está mais disponível. Ligue em Mais › Configurações › Integrações › CorrerIA e confira as Chaves para os apps no CorrerIA."
        self.assertEqual((st["pronta"], st["motivo"], st["selecionada"]), (False, msg, "correria.claude"))
        self.assertFalse(S.ia_disponivel(S.ler()))
        with self.assertRaises(ValueError) as e:
            S.ia_ler({"modo": "auto", "texto": "farmácia 32,50"})
        self.assertEqual(str(e.exception), msg)
        self.assertEqual((self.pedidos_ha(), self.cr.pedidos), ([], []), "nem o Home Assistant nem o CorrerIA")
        # a opção desligada: o mesmo
        central(self.arq, self.cr.url)
        self.ajustar(correria=False, ia_entidade="correria.claude")
        self.assertEqual(S.ia_status(S.ler())["motivo"], msg)
        with self.assertRaises(ValueError):
            S.ia_ler({"modo": "auto", "texto": "x"})
        self.assertEqual((self.pedidos_ha(), self.cr.pedidos), ([], []))
        # a do Home Assistant que saiu: o texto de antes
        self.ajustar(correria=True, ia_fotos="ai_task.que_saiu")
        self.assertEqual(S.ia_status(S.ler())["motivo"], "A IA escolhida não está mais no Home Assistant.")

    def test_texto_pelo_claude(self):
        self.ajustar(correria=True, ia_entidade="correria.claude")
        r = S.ia_ler({"modo": "auto", "dica": "caixa", "texto": "farmácia 32,50"})
        self.assertEqual(([(l["descricao"], l["valor"]) for l in r["lancamentos"]], r["entidade"]), ([("Farmácia", 32.5)], "correria.claude"))
        _, cab, corpo = self.cr.pedidos[-1]
        self.assertEqual((cab["Authorization"], cab["X-App"]), ("Bearer " + S.CORRERIA.chave(), "gerencia"), "a chave do correria.json daqui")
        self.assertEqual((corpo["ia"], corpo["task_name"], "anexos" in corpo), ("correria.claude", "GerencIA: ler lançamentos e investimentos", False))
        self.assertIn("farmácia 32,50", corpo["instructions"])
        self.assertTrue(corpo["instructions"].endswith(S.IA_SO_MATERIAL), "a guarda vale igual")
        self.assertEqual(self.pedidos_ha(), [], "o Home Assistant não é chamado")

    def test_foto_pelo_gemini_vai_em_base64(self):
        self.ajustar(correria=True, ia_entidade="ai_task.ia_da_casa", ia_fotos="correria.gemini")
        r = S.ia_ler({"modo": "auto", "anexos": [{"b64": B64}] * 2})
        self.assertEqual(r["entidade"], "correria.gemini")
        corpo = self.cr.pedidos[-1][2]
        self.assertEqual(corpo["anexos"], [{"nome": f"arquivo-{i}.jpg", "tipo": "image/jpeg", "base64": base64.b64encode(JPG).decode()} for i in (1, 2)])
        self.assertNotIn("attachments", corpo)
        pasta = os.path.join(S.MEDIA_ROOT, S.IA_TMP_REL)
        self.assertEqual(os.listdir(pasta) if os.path.isdir(pasta) else [], [], "nada na pasta media")
        S.ia_ler({"modo": "auto", "texto": "x"})
        self.assertEqual(len(self.pedidos_ha()), 1, "o texto, pela IA de conversar do Home Assistant")

    def test_pdf_de_erro_no_correria_nao_tenta_o_texto(self):
        self.ajustar(correria=True, ia_fotos="correria.claude")
        self.cr.responder = lambda c: (503, {"erro": "Fora do ar."}, {})
        pdf = "data:application/pdf;base64," + base64.b64encode(arq("fatura-azul.pdf")).decode()
        with self.assertRaises(ValueError) as e:
            S.ia_ler({"modo": "auto", "anexo": {"b64": pdf}})
        self.assertEqual(str(e.exception), "A IA pelo CorrerIA não respondeu. Tente de novo.")
        self.assertEqual(len(self.cr.pedidos), 1, "o Claude e o Gemini leem PDF: não tenta o texto do PDF")
        self.assertEqual(self.cr.pedidos[0][2]["anexos"][0]["tipo"], "application/pdf")

    def test_a_fatura_do_email_vai_pelo_correria(self):
        self.ajustar(correria=True, ia=True, email=True, email_de=["bancoazul.com.br"], email_aviso=False, ia_fotos="correria.gemini")
        for p in (S.EMAILS_ARQ,):
            if os.path.exists(p):
                os.remove(p)
        real = S.ha_request

        def ha(metodo, caminho, corpo=None, timeout=20):
            if caminho.startswith("/services/imap/fetch_part"):
                return resposta_fetch_part(arq("fatura-azul.pdf"))
            return real(metodo, caminho, corpo, timeout)
        with mock.patch.object(S, "ha_request", ha):
            eid = S.email_chegou(evento(uid="777"))
        it = [x for x in S.emails_ler()["itens"] if x["id"] == eid][0]
        self.assertEqual((it["estado"], it["resultado"]["lancamentos"][0]["descricao"]), ("conferir", "Farmácia"))
        a = self.cr.pedidos[-1][2]["anexos"]
        self.assertEqual((len(a), a[0]["tipo"], base64.b64decode(a[0]["base64"])), (1, "application/pdf", arq("fatura-azul.pdf")))
        self.assertEqual(self.pedidos_ha(), [])

    def test_conversa_e_dicas_pelo_correria(self):
        self.ajustar(correria=True, ia_entidade="correria.claude")
        self.cr.responder = lambda c: (200, {"data": {"resposta": "Oi, Ana.", "lancamentos": []}, "uso": USO}, {})
        S.ia_tarefa(S.ler(), "chat", "GerencIA: conversa", "Oi", [(JPG, "image/jpeg")])
        self.assertEqual((self.cr.pedidos[-1][2]["ia"], len(self.cr.pedidos[-1][2]["anexos"])), ("correria.claude", 1), "a Conversa com foto")
        self.cr.responder = lambda c: (200, {"data": {"planos": []}}, {})
        self.assertEqual(S.ia_gerar(S.ler(), "GerencIA: preços", "Leia os preços."), {"planos": []}, "as dicas")
        self.assertEqual(self.pedidos_ha(), [])

    def test_o_custo_de_cada_tipo_no_mes(self):
        """1.171.0 (o dono: "organizar isso aqui, olha a zona"): o custo e os tokens de cada tipo no mês, para a lista do Uso da
        IA; o que vai pelo Home Assistant (sem custo) e o mês passado ficam fora."""
        import json, os, tempfile
        from unittest import mock
        with tempfile.TemporaryDirectory() as d:
            arq = os.path.join(d, "uso_ia.json")
            with open(arq, "w", encoding="utf-8") as f:
                json.dump({"days": {"2000-01-01": {"calls": 1, "custo_usd": 9, "custo_tipos": {"ler": {"usd": 9, "tokens": 9}}}}}, f)
            with mock.patch.object(S, "USO_ARQ", arq), mock.patch.object(S, "publicar_uso_sensor", lambda: None):
                self.assertEqual(S.resumo_uso()["month"]["custo_tipos"], {}, "vazio")
                S.registrar_uso("ler", "correria.claude", 0, 0, 0, 1.0, "ok", uso={"entrada": 100, "saida": 20, "custo_usd": 0.01})
                self.assertEqual(S.resumo_uso()["month"]["custo_tipos"], {"ler": {"usd": 0.01, "tokens": 120}}, "um")
                S.registrar_uso("ler", "correria.claude", 0, 0, 0, 1.0, "ok", uso={"entrada": 50, "saida": 30, "custo_usd": 0.02})
                S.registrar_uso("chat", "correria.gemini", 0, 0, 0, 1.0, "ok", uso={"entrada": 10, "saida": 5, "custo_usd": 0.001})
                S.registrar_uso("chat", "ai_task.x", 400, 40, 0, 1.0, "ok")
                self.assertEqual(S.resumo_uso()["month"]["custo_tipos"], {"ler": {"usd": 0.03, "tokens": 200}, "chat": {"usd": 0.001, "tokens": 15}}, "vários")

    def test_uso_da_ia_com_os_tokens_e_o_custo(self):
        self.ajustar(correria=True, ia_entidade="correria.claude")
        u0 = S.resumo_uso()["today"]
        S.ia_ler({"modo": "auto", "texto": "x"})
        c = S.resumo_uso()["recent"][0]
        self.assertEqual((c["entity"], c["tokens"], c["custo_usd"], c["result"]), ("correria.claude", 1500, 0.0042, "ok"), "os tokens de verdade e o custo")
        u = S.resumo_uso()
        self.assertAlmostEqual(u["today"]["custo_usd"] - u0.get("custo_usd", 0), 0.0042, 6)
        self.assertGreaterEqual(u["month"]["custo_usd"], 0.0042)
        self.assertEqual(u["today"]["entities"].get("correria.claude", 0) - u0["entities"].get("correria.claude", 0), 1)
        # o limite do dia conta como sem cota; o erro fica com o texto
        self.cr.responder = lambda c: (429, {"erro": "Limite.", "espera": 700}, {})
        with self.assertRaises(ValueError) as e:
            S.ia_ler({"modo": "auto", "texto": "x"})
        self.assertEqual(str(e.exception), "O limite do dia no CorrerIA acabou. Tente de novo em 12 min.")
        c = S.resumo_uso()["recent"][0]
        self.assertEqual((c["result"], c["error"], "custo_usd" in c), ("cota", "O limite do dia no CorrerIA acabou. Tente de novo em 12 min.", False))
        self.assertGreaterEqual(S.resumo_uso()["today"]["quota"], 1)
        # pelo Home Assistant, os tokens continuam estimados e sem custo
        self.ajustar(correria=True)
        S.ia_ler({"modo": "auto", "texto": "x"})
        self.assertNotIn("custo_usd", S.resumo_uso()["recent"][0])

    def test_o_caminho_unico(self):
        """Toda chamada à IA passa pelo ia_chamar: um lugar só chama o ai_task.generate_data e monta os anexos da pasta media."""
        with open(os.path.join(os.path.dirname(S.__file__), "server.py"), encoding="utf-8") as f:
            fonte = f.read()
        self.assertEqual(fonte.count("/services/ai_task/generate_data"), 1)
        self.assertEqual(fonte.count("media-source://media_source/local/"), 1)
        self.assertEqual(fonte.count("central_ia.gerar("), 1)


if __name__ == "__main__":
    unittest.main()
