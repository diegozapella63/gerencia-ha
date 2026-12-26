"""1.169.0: o Claude e o Gemini do CorrerIA nas caixas de seleção das IAs (central_ia.py e o caminho único do server.py),
contra um CorrerIA de mentira (sem rede): o central.json, as opções com e sem ele e sem a opção CorrerIA, o corpo e os
cabeçalhos, o url e depois o ip_url, cada erro, os anexos (fotos, PDFs, o PDF do e-mail) e o Uso da IA. 1.173.0: o
pesquisar (a IA de pesquisar na internet pelo CorrerIA) e o mês da tabela de preços. Dados inventados."""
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
def com_fala(arq, **mais):
    """O central.json do CorrerIA 1.164.0 com a chave do Gemini: ele também passa a fala para texto."""
    with open(arq, encoding="utf-8") as f:
        c = json.load(f)
    c["transcrever"] = {"id": "correria.gemini", "nome": "Gemini (pelo CorrerIA)", "modelo": "gemini-transcribe-1", "rota": "/api/central/transcrever", **mais}
    with open(arq, "w", encoding="utf-8") as f:
        json.dump(c, f)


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

    def test_falar_pelo_gemini(self):
        """CorrerIA 1.164.0: o Gemini de lá na Fala para texto: o nome dele, o áudio em base64, o texto e cada erro."""
        pcm = b"\0\1" * 8000
        self.assertEqual((C.fala(None), C.fala(self.arq)), ("", ""), "a opção CorrerIA desligada; sem o arquivo")
        central(self.arq, self.cr.url)
        self.assertEqual(C.fala(self.arq), "", "o CorrerIA antigo, ou sem a chave do Gemini")
        for arq in (None, self.arq):
            with self.assertRaises(C.Erro) as e:
                C.transcrever(arq, "k", "app-x", pcm)
            self.assertEqual((e.exception.codigo, str(e.exception)), ("gone", C.saiu("correria.gemini")))
        com_fala(self.arq, rota="/x?y=1")
        self.assertEqual(C.fala(self.arq), "", "uma rota estranha não vale")
        com_fala(self.arq, nome=" ")
        self.assertEqual(C.fala(self.arq), "Gemini pelo CorrerIA", "o nome de reserva")
        com_fala(self.arq)
        self.assertEqual(C.fala(self.arq), "Gemini (pelo CorrerIA)")
        self.cr.responder = lambda corpo: (200, {"texto": " Comprar leite. ", "modelo": "gemini-transcribe-1", "uso": USO}, {})
        self.assertEqual(C.transcrever(self.arq, "chave-de-teste-1234", "app-x", pcm), {"texto": "Comprar leite.", "modelo": "gemini-transcribe-1", "uso": USO})
        rota, cab, corpo = self.cr.pedidos[-1]
        cab = {k.lower(): v for k, v in cab.items()}
        self.assertEqual((rota, cab["authorization"], cab["x-app"], list(corpo)), ("/api/central/transcrever", "Bearer chave-de-teste-1234", "app-x", ["audio"]))
        self.assertEqual(base64.b64decode(corpo["audio"]), pcm)
        for resposta, codigo, texto in (((503, {}, {}), "central_fora", "O Gemini pelo CorrerIA não respondeu. Tente de novo."),
                                        ((200, {"outro": 1}, {}), "formato", "O Gemini pelo CorrerIA não respondeu no formato esperado. Tente de novo."),
                                        ((429, {"espera": 120}, {}), "cota", "O limite do dia no CorrerIA acabou. Tente de novo em 2 min."),
                                        ((401, {}, {}), "central_negou", C.NEGOU)):
            self.cr.responder = lambda corpo, r=resposta: r
            with self.assertRaises(C.Erro) as e:
                C.transcrever(self.arq, "k", "app-x", pcm)
            self.assertEqual((e.exception.codigo, str(e.exception)), (codigo, texto))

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
        # 1.173.0: o pesquisar só quando o central.json diz true (o CorrerIA antigo: nenhum, como antes)
        self.assertNotIn("pesquisar", C.ler(self.arq))
        for p, esperado in ((True, {"pesquisar": True}), ("sim", {}), (1, {}), (False, {})):
            central(self.arq, "http://x:1", gerar={"rota": "/g", "pesquisar": p})
            self.assertEqual({k: v for k, v in C.ler(self.arq).items() if k == "pesquisar"}, esperado, p)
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
        # 1.173.0: com o CorrerIA que pesquisa, cada uma diz pesquisar (a caixa de pesquisar do app também as mostra)
        central(self.arq, self.cr.url, gerar={"rota": "/api/central/gerar", "pesquisar": True})
        self.assertEqual([(x["id"], x.get("pesquisar")) for x in C.opcoes(self.arq)], [("correria.claude", True), ("correria.gemini", True)])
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

    def test_1_173_0_o_mes_da_tabela_de_precos(self):
        # o central_ia.py do OdisseIA 0.60.2: o precos_de do CorrerIA 1.141.0 passa quando é um mês
        central(self.arq, self.cr.url)
        for pd, esperado in (("2026-11", {"precos_de": "2026-11"}), ("2026-13", {}), ("novembro", {}), (202611, {}), (None, {})):
            self.cr.responder = lambda c, pd=pd: (200, {"data": "texto", "uso": {"custo_usd": 0.5, "precos_de": pd}}, {})
            self.assertEqual(self.gerar()["uso"], dict({"entrada": 0, "saida": 0, "custo_usd": 0.5}, **esperado), pd)

    def test_1_173_0_pesquisar(self):
        """1.173.0 (o dono: «Sim, Claude ou Gemini»): o pedido de pesquisar leva "pesquisar": true e nenhum anexo (com eles, a
        central devolve 400); sem o pesquisar no central.json (o CorrerIA antigo), é a escolhida que saiu: nada vai."""
        central(self.arq, self.cr.url, gerar={"rota": "/api/central/gerar", "pesquisar": True})
        estrutura = {"preco": {"selector": {"number": {}}}}
        r = C.gerar(self.arq, "correria.gemini", "chave-de-teste-1234", "gerencia", {"task_name": "GerencIA: preço", "instructions": "Busque.", "structure": estrutura},
                    [(JPG, "image/jpeg")], timeout=5, log=self.logs.append, pesquisar=True)
        self.assertEqual(r["data"], LIDO)
        self.assertEqual(self.cr.pedidos[-1][2], {"ia": "correria.gemini", "task_name": "GerencIA: preço", "instructions": "Busque.", "structure": estrutura, "pesquisar": True})
        self.gerar(arquivos=[(JPG, "image/jpeg")])
        self.assertEqual(("pesquisar" in self.cr.pedidos[-1][2], len(self.cr.pedidos[-1][2]["anexos"])), (False, 1), "sem pesquisar: como antes")
        central(self.arq, self.cr.url)
        n = len(self.cr.pedidos)
        with self.assertRaises(C.Erro) as e:
            C.gerar(self.arq, "correria.claude", "k", "gerencia", {"instructions": "Busque."}, pesquisar=True)
        self.assertEqual((e.exception.codigo, str(e.exception)), ("gone", C.saiu("correria.claude")))
        self.assertEqual(len(self.cr.pedidos), n, "nada foi pedido")
        self.gerar()
        self.assertNotIn("pesquisar", self.cr.pedidos[-1][2], "o CorrerIA antigo, sem pesquisar: como antes")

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

    def test_a_resposta_cortada_nao_pede_de_novo(self):
        """A resposta que se corta no meio: o CorrerIA já gerou, e pelo outro endereço a casa pagava duas vezes. O erro cortado vale
        pelo código."""
        cortado = CorreriaFalso(lambda c: (200, b'{"data": {', {"Content-Length": "5000"}))
        self.addCleanup(cortado.fechar)
        central(self.arq, cortado.url, self.cr.url)
        with self.assertRaises(C.Erro) as e:
            self.gerar()
        self.assertEqual((e.exception.codigo, str(e.exception)), ("central_fora", "A IA pelo CorrerIA não respondeu. Tente de novo."))
        self.assertEqual((len(cortado.pedidos), len(self.cr.pedidos)), (1, 0))
        cortado.responder = lambda c: (403, b'{"erro": "a cha', {"Content-Length": "5000"})
        with self.assertRaises(C.Erro) as e:
            self.gerar()
        self.assertEqual(e.exception.codigo, "central_negou")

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
class TestIADoDia(unittest.TestCase):
    """1.185.0 (o dono, com o print do InventarIA: "no inventaria aparece só ia não anotada no agrupar por IA, isso já
    arrumamos?"): os dias de antes da 1.184.0 não anotavam a IA de cada pedido. O dia guarda as entidades que usou: se só usou
    uma IA do CorrerIA (as únicas com custo), o custo que ficou sem a IA é dela; com as duas, ou nenhuma, fica «IA não
    anotada»; o que já tinha a IA não conta duas vezes."""

    def resumo(self, dias):
        import tempfile
        d = tempfile.mkdtemp()
        arq = os.path.join(d, "uso_ia.json")
        with open(arq, "w", encoding="utf-8") as f:
            json.dump({"days": dias}, f)
        with mock.patch.object(S, "USO_ARQ", arq):
            return S.resumo_uso()["month"]["custo_tipos"]

    def outro_dia(self):
        hoje = S.uso_dia()
        return hoje, (f"{hoje[:7]}-28" if hoje.endswith("-01") else f"{hoje[:7]}-01")

    def test_um_dia_so_com_o_gemini_fica_do_gemini(self):
        hoje, outro = self.outro_dia()
        t = self.resumo({outro: {"calls": 5, "custo_usd": 0.3, "entities": {"correria.gemini": 3, "ai_task.claude_da_casa": 2},
                                 "custo_tipos": {"caixa": {"usd": 0.3, "tokens": 9000}}}})
        self.assertEqual(t, {"caixa": {"usd": 0.3, "tokens": 9000, "chamadas": 0, "ias": {"gemini": {"usd": 0.3, "tokens": 9000, "chamadas": 0}}}},
                         "o custo do dia vai para o Gemini; a tarefa do Home Assistant (sem custo) não conta, mesmo com claude no nome")
        self.assertEqual(S.ia_do_dia({"entities": {"Claude pelo CorrerIA": 1, "correria.gemini": 0}}), "claude", "pelo nome também; a de zero não conta")
        self.assertEqual([S.ia_do_dia(x) for x in (None, {}, "x", {"entities": None}, {"entities": {"ai_task.google_ai_task": 3}})], ["", "", "", "", ""])

    def test_um_dia_com_as_duas_fica_sem_a_ia(self):
        hoje, outro = self.outro_dia()
        t = self.resumo({hoje: {"calls": 2, "custo_usd": 0.2, "entities": {"correria.gemini": 1, "correria.claude": 1}, "custo_tipos": {"chat": {"usd": 0.2, "tokens": 2000}}},
                         outro: {"calls": 1, "custo_usd": 0.1, "custo_tipos": {"chat": {"usd": 0.1, "tokens": 1000}}}})
        self.assertEqual(t, {"chat": {"usd": 0.3, "tokens": 3000, "chamadas": 0, "ias": {}}}, "as duas, ou dia sem as entidades: «IA não anotada»")

    def test_o_que_ja_tem_a_ia_nao_conta_duas_vezes(self):
        t = self.resumo({S.uso_dia(): {"calls": 4, "custo_usd": 0.7, "entities": {"correria.claude": 4},
                                       "custo_tipos": {"ler": {"usd": 0.5, "tokens": 5000, "chamadas": 3, "ias": {"claude": {"usd": 0.4, "tokens": 4000, "chamadas": 3}}},
                                                       "caixa": {"usd": 0.2, "tokens": 800, "chamadas": 1, "ias": {"claude": {"usd": 0.2, "tokens": 800, "chamadas": 1}}}}}})
        self.assertEqual(t["ler"]["ias"], {"claude": {"usd": 0.5, "tokens": 5000, "chamadas": 3}}, "só o que faltava vai para o Claude")
        self.assertEqual(t["caixa"]["ias"], {"claude": {"usd": 0.2, "tokens": 800, "chamadas": 1}}, "o que já tinha a IA fica como está")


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

    def test_1_173_0_a_caixa_de_pesquisar_so_com_o_correria_que_pesquisa(self):
        """1.173.0 (o dono: «no inventaria não deveria aparecer no para pesquisar na internet o Claude pelo Correria?»):
        as entidades dizem pesquisar só com o gerar.pesquisar do central.json; a escolhida para pesquisar pelo CorrerIA,
        sem ele, é a escolhida que saiu."""
        pesq = lambda: [(e["id"], e.get("pesquisar")) for e in S.ia_status(S.ler())["entidades"]]
        self.assertEqual(pesq(), [("ai_task.ia_da_casa", None), ("correria.claude", None), ("correria.gemini", None)], "o CorrerIA antigo")
        central(self.arq, self.cr.url, gerar={"rota": "/api/central/gerar", "pesquisar": True})
        self.assertEqual(pesq(), [("ai_task.ia_da_casa", None), ("correria.claude", True), ("correria.gemini", True)])
        self.ajustar(correria=True, ia_pesquisa="correria.gemini")
        st = S.ia_status(S.ler())
        self.assertEqual((st["pronta"], st["motivo"]), (True, None))
        central(self.arq, self.cr.url)  # o CorrerIA voltou a ser o antigo
        st = S.ia_status(S.ler())
        self.assertEqual((st["pronta"], st["motivo"], "sem_ia" in st), (False, C.saiu("correria.gemini"), False))
        self.ajustar(correria=True, ia_entidade="correria.gemini")
        self.assertTrue(S.ia_status(S.ler())["pronta"], "para conversar, o mesmo Gemini continua valendo")
        self.ajustar(correria=True, ia_pesquisa="ai_task.ia_da_casa")
        self.assertTrue(S.ia_status(S.ler())["pronta"], "a do Home Assistant, como antes")

    def test_1_173_0_a_pesquisa_pelo_correria(self):
        """1.173.0: o pedido de pesquisar pelo CorrerIA leva "pesquisar": true e nenhum anexo; a vazia é a de conversar, que
        pelo CorrerIA pesquisa só quando o CorrerIA pesquisa; com o antigo, a escolhida para pesquisar saiu e nada vai."""
        central(self.arq, self.cr.url, gerar={"rota": "/api/central/gerar", "pesquisar": True})
        self.ajustar(correria=True, ia_entidade="ai_task.ia_da_casa", ia_pesquisa="correria.claude")
        S.ia_tarefa(S.ler(), "beneficios", "GerencIA: ler benefícios", "Pesquise.", [(JPG, "image/jpeg")], uso="pesquisa")
        corpo = self.cr.pedidos[-1][2]
        self.assertEqual((corpo["ia"], corpo.get("pesquisar"), "anexos" in corpo), ("correria.claude", True, False))
        # o preço do kWh (uma das buscas na web), pela de pesquisar
        self.cr.responder = lambda c: (200, {"data": {"preco_kwh": 0.98, "fonte": "https://exemplo.invalid/t"}, "uso": USO}, {})
        with mock.patch.object(S, "_energia_gravar", lambda c: None):
            S.energia_buscar_preco("Campinas, SP")
        self.assertEqual((self.cr.pedidos[-1][2]["task_name"], self.cr.pedidos[-1][2].get("pesquisar")), ("GerencIA: Preço da energia (kWh)", True))
        self.assertEqual(self.pedidos_ha(), [], "nada pelo Home Assistant")
        # a de conversar e sem ler fotos: sem o pesquisar
        self.cr.responder = lambda c: (200, {"data": {"resposta": "ok"}, "uso": USO}, {})
        self.ajustar(correria=True, ia_entidade="correria.gemini")
        S.ia_tarefa(S.ler(), "chat", "GerencIA: conversa", "Oi")
        self.assertNotIn("pesquisar", self.cr.pedidos[-1][2])
        # a de pesquisar vazia é a de conversar: pelo CorrerIA que pesquisa, com o pesquisar
        p = {}
        self.assertEqual((S.ia_pesquisar(S.ler(), p), p), (True, {"entity_id": "correria.gemini"}))
        S.ia_tarefa(S.ler(), "beneficios", "GerencIA: explicar benefício", "Pesquise.", uso="pesquisa")
        self.assertEqual((self.cr.pedidos[-1][2]["ia"], self.cr.pedidos[-1][2].get("pesquisar")), ("correria.gemini", True))
        # o CorrerIA antigo: a de conversar pesquisa como antes (sem o pesquisar); a escolhida para pesquisar saiu
        central(self.arq, self.cr.url)
        self.assertIs(S.ia_pesquisar(S.ler(), {}), False)
        S.ia_tarefa(S.ler(), "beneficios", "GerencIA: explicar benefício", "Pesquise.", uso="pesquisa")
        self.assertNotIn("pesquisar", self.cr.pedidos[-1][2])
        self.ajustar(correria=True, ia_pesquisa="correria.claude")
        n = len(self.cr.pedidos)
        with self.assertRaises(S.ErroCentral) as e:
            S.ia_tarefa(S.ler(), "beneficios", "GerencIA: explicar benefício", "Pesquise.", uso="pesquisa")
        self.assertEqual((e.exception.codigo, str(e.exception)), ("gone", C.saiu("correria.claude")))
        self.assertEqual(len(self.cr.pedidos), n, "nada foi pedido, nem outra IA no lugar")
        # pelo Home Assistant, nada muda
        self.ajustar(correria=True, ia_pesquisa="ai_task.ia_da_casa")
        p = {}
        self.assertEqual((S.ia_pesquisar(S.ler(), p), p), (False, {"entity_id": "ai_task.ia_da_casa"}))

    def test_1_173_0_o_mes_da_tabela_de_precos_no_uso(self):
        """1.173.0 (o dono: «Pode colocar o mês»): o registrar_uso guarda o precos_de no dia; o resumo_uso põe o do último dia
        deste mês que trouxe um em month.precos_de; o de outro mês fica fora; sem nenhum, nada."""
        import tempfile
        with tempfile.TemporaryDirectory() as d:
            arq_uso = os.path.join(d, "uso_ia.json")
            dia = {"v": "2026-11-02"}
            with mock.patch.object(S, "USO_ARQ", arq_uso), mock.patch.object(S, "publicar_uso_sensor", lambda: None), \
                    mock.patch.object(S, "uso_dia", lambda ts=None: dia["v"]):
                S.registrar_uso("ler", "correria.claude", 0, 0, 0, 1.0, "ok", uso=dict(USO))
                self.assertNotIn("precos_de", S.resumo_uso()["month"], "sem ele, nada")
                S.registrar_uso("ler", "correria.claude", 0, 0, 0, 1.0, "ok", uso=dict(USO, precos_de="2026-10"))
                with open(arq_uso, encoding="utf-8") as f:
                    self.assertEqual(json.load(f)["days"]["2026-11-02"]["precos_de"], "2026-10", "guardado no dia")
                dia["v"] = "2026-11-20"
                S.registrar_uso("chat", "correria.gemini", 0, 0, 0, 1.0, "ok", uso=dict(USO, precos_de="2026-11"))
                dia["v"] = "2026-11-05"
                S.registrar_uso("chat", "correria.gemini", 0, 0, 0, 1.0, "ok", uso=dict(USO))
                S.registrar_uso("chat", "ai_task.x", 400, 40, 0, 1.0, "ok")
                dia["v"] = "2026-11-24"
                self.assertEqual(S.resumo_uso()["month"]["precos_de"], "2026-11", "o do último dia do mês que trouxe um")
                dia["v"] = "2026-12-01"
                self.assertNotIn("precos_de", S.resumo_uso()["month"], "o de novembro não vale em dezembro")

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
                self.assertEqual(S.resumo_uso()["month"]["custo_tipos"], {"ler": {"usd": 0.01, "tokens": 120, "chamadas": 1, "ias": {"claude": {"usd": 0.01, "tokens": 120, "chamadas": 1}}}}, "um")
                S.registrar_uso("ler", "correria.claude", 0, 0, 0, 1.0, "ok", uso={"entrada": 50, "saida": 30, "custo_usd": 0.02})
                S.registrar_uso("chat", "correria.gemini", 0, 0, 0, 1.0, "ok", uso={"entrada": 10, "saida": 5, "custo_usd": 0.001})
                S.registrar_uso("chat", "ai_task.x", 400, 40, 0, 1.0, "ok")
                # 1.184.0: com quantos pedidos e de qual IA (o Agrupar por do custo)
                self.assertEqual(S.resumo_uso()["month"]["custo_tipos"], {
                    "ler": {"usd": 0.03, "tokens": 200, "chamadas": 2, "ias": {"claude": {"usd": 0.03, "tokens": 200, "chamadas": 2}}},
                    "chat": {"usd": 0.001, "tokens": 15, "chamadas": 1, "ias": {"gemini": {"usd": 0.001, "tokens": 15, "chamadas": 1}}}}, "vários")
                self.assertEqual([S.ia_do_pedido(x) for x in ("correria.claude", "ai_task.google_ai_task", "", None, "ai_task.openai")], ["claude", "gemini", "", "", ""])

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

    def test_1_197_0_falar_pelo_gemini(self):
        """O Gemini do CorrerIA na Fala para texto: mais uma opção da lista, só para quem a escolhe; o áudio vai ao CorrerIA, e
        os tokens e o custo ficam no Uso da IA."""
        pcm, casa = b"\0\1" * 8000, [{"id": "stt.casa", "nome": "Voz da casa", "idioma": "pt-BR", "assistentes": ["Casa"], "preferido": True}]
        with mock.patch.object(S.VOZ, "opcoes", lambda: list(casa)):
            ids = lambda: [(o["id"], o["nome"]) for o in S.voz_status()["opcoes"]]  # noqa: E731
            self.assertEqual(ids(), [("stt.casa", "Voz da casa")], "o CorrerIA sem a chave do Gemini")
            com_fala(self.arq)
            self.assertEqual(ids()[1:], [("correria.gemini", "Gemini (pelo CorrerIA)")])
            self.assertEqual(S.voz_status()["motor"], "stt.casa", "o automático nunca é o Gemini")
            self.ajustar(correria=True, voz_motor="correria.gemini")
            st = S.voz_status()
            self.assertEqual((st["pronta"], st["motor"], st["nome"], st["selecionada"], st["escolha_sumiu"]),
                             (True, "correria.gemini", "Gemini (pelo CorrerIA)", "correria.gemini", False))
            self.cr.responder = lambda corpo: (200, {"texto": "Gastei 45 reais no mercado.", "uso": USO}, {})
            self.assertEqual(S.voz_texto(pcm), {"texto": "Gastei 45 reais no mercado.", "nome": "Gemini (pelo CorrerIA)"})
            rota, _, corpo = self.cr.pedidos[-1]
            self.assertEqual((rota, base64.b64decode(corpo["audio"])), ("/api/central/transcrever", pcm))
            c = S.resumo_uso()["recent"][0]
            self.assertEqual((c["kind"], c["entity"], c["tokens"], c["custo_usd"], c["result"]), ("voz", "correria.gemini", 1500, 0.0042, "ok"))
            for resposta, texto, fim in (((200, {"texto": " ", "uso": USO}, {}), "Não entendi. Tente de novo, mais perto do microfone.", "ok"),
                                           ((429, {"espera": 120}, {}), "O limite do dia no CorrerIA acabou. Tente de novo em 2 min.", "cota"),
                                           ((503, {}, {}), "O Gemini pelo CorrerIA não respondeu. Tente de novo.", "erro")):
                self.cr.responder = lambda corpo, r=resposta: r
                with self.assertRaises(ValueError) as e:
                    S.voz_texto(pcm)
                self.assertEqual((str(e.exception), S.resumo_uso()["recent"][0]["result"]), (texto, fim))
            self.ajustar(correria=False, voz_motor="correria.gemini")
            st = S.voz_status()
            self.assertEqual((st["motor"], st["selecionada"], st["escolha_sumiu"], [o["id"] for o in st["opcoes"]]), ("stt.casa", "", True, ["stt.casa"]),
                             "a escolhida que saiu: o automático, e a tela diz")
        with mock.patch.object(S.VOZ, "opcoes", lambda: []):  # sem fala para texto no Home Assistant
            self.ajustar(correria=True)
            st = S.voz_status()
            self.assertEqual((st["pronta"], [o["id"] for o in st["opcoes"]]), (False, ["correria.gemini"]), "dá para escolher o Gemini")
            self.ajustar(correria=True, voz_motor="correria.gemini")
            self.assertTrue(S.voz_status()["pronta"])

    def test_o_caminho_unico(self):
        """Toda chamada à IA passa pelo ia_chamar: um lugar só chama o ai_task.generate_data e monta os anexos da pasta media."""
        with open(os.path.join(os.path.dirname(S.__file__), "server.py"), encoding="utf-8") as f:
            fonte = f.read()
        self.assertEqual(fonte.count("/services/ai_task/generate_data"), 1)
        self.assertEqual(fonte.count("media-source://media_source/local/"), 1)
        self.assertEqual(fonte.count("central_ia.gerar("), 1)


if __name__ == "__main__":
    unittest.main()
