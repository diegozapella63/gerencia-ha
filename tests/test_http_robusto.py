"""server.py: o que o servidor faz com pedidos fora do comum (o HEAD numa rota da API, o byte nulo, o tamanho que não é
número, o corpo grande demais) e com as respostas (o gzip, o Vary) e a gravação dos arquivos (o temporário que não
sobra, uma vez por arquivo, a pasta no cartão). O servidor no mesmo processo, para trocar o que precisa no meio."""
import errno
import gzip
import http.client
import io
import json
import os
import socket
import threading
import time
import unittest
import zipfile
from http.server import ThreadingHTTPServer
from unittest import mock

from tests.base import importar_servidor, pasta_temp

S = importar_servidor()


def bruto(porta, pedido):
    """O pedido escrito à mão: o urllib não deixa mandar um byte nulo nem um Content-Length que não é número."""
    with socket.create_connection(("127.0.0.1", porta), timeout=10) as s:
        s.sendall(pedido)
        dados = b""
        while True:
            parte = s.recv(65536)
            if not parte:
                return dados
            dados += parte


class TestHttpRobusto(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.srv = ThreadingHTTPServer(("127.0.0.1", 0), S.Handler)
        cls.srv.daemon_threads = True
        cls.srv.handle_error = lambda *a: None
        cls.porta = cls.srv.server_address[1]
        threading.Thread(target=cls.srv.serve_forever, kwargs={"poll_interval": 0.05}, daemon=True).start()

    @classmethod
    def tearDownClass(cls):
        cls.srv.shutdown()
        cls.srv.server_close()

    def cru(self, metodo, caminho, cab=None):
        """O pedido sem ler o JSON: o HEAD não tem corpo e o gzip chega comprimido."""
        c = http.client.HTTPConnection("127.0.0.1", self.porta, timeout=20)
        c.request(metodo, caminho, headers=cab or {})
        r = c.getresponse()
        self.cab, d = r.headers, r.read()
        c.close()
        return r.status, d

    def so_tamanho(self, tamanho):
        """Diz o tamanho e não manda o corpo: o servidor responde sem esperar por ele."""
        r = bruto(self.porta, b"POST /api/memoria-ia HTTP/1.0\r\nContent-Length: " + tamanho + b"\r\nConnection: close\r\n\r\n")
        cab, _, corpo = r.partition(b"\r\n\r\n")
        return int(cab.split()[1]), json.loads(corpo)

    def test_head_numa_rota_da_api_e_405(self):
        st, d = self.cru("HEAD", "/api/state")
        self.assertEqual((st, self.cab.get("Allow"), d), (405, "GET, POST", b""), "o GET inteiro não roda à toa")
        st, d = self.cru("HEAD", "/")
        self.assertEqual((st, d), (200, b""), "na página, o HEAD vale")
        self.assertGreater(int(self.cab["Content-Length"]), 0)

    def test_o_erro_que_o_app_nao_previu_vira_frase(self):
        """O texto do programa, em inglês, ia parar na tela: «No space left on device», «IncompleteRead(…)»."""
        def pedir(metodo, caminho, nome, erro):
            with mock.patch.object(S, nome, side_effect=erro):
                c = http.client.HTTPConnection("127.0.0.1", self.porta, timeout=20)
                c.request(metodo, caminho, body=b"{}", headers={"Content-Type": "application/json"})
                r = c.getresponse()
                st, d = r.status, json.loads(r.read())
                c.close()
                return st, d["erro"]
        for metodo, caminho, nome in (("GET", "/relatorio", "ler_certo"), ("PUT", "/api/indices", "ler_certo"), ("POST", "/api/importar", "importar")):
            with self.subTest(caminho=caminho), mock.patch.object(S.Handler, "put_indices", lambda h, corpo: S.ler_certo()):
                for erro, frase in ((KeyError("valor"), S.NAO_DEU), (http.client.IncompleteRead(b"x", 9), S.NAO_DEU), (S.ErroHA(""), S.NAO_DEU),
                                    (OSError(errno.ENOSPC, "No space left on device"), S.DISCO_CHEIO), (S.ErroHA(S.HA_MUDO), S.HA_MUDO),
                                    (S.cotacoes.Erro("Sem resposta da brapi."), "Sem resposta da brapi.")):
                    self.assertEqual(pedir(metodo, caminho, nome, erro), (500, frase))
        self.assertEqual(pedir("POST", "/api/importar", "importar", LookupError("Conta não encontrada.")), (404, "Conta não encontrada."))

    def test_a_resposta_cortada_no_meio(self):
        """O IncompleteRead do Python não é OSError: passava pelos except, e a pessoa via um erro sem o que fazer."""
        class Cortada(io.BytesIO):
            def read(self, *a):
                raise http.client.IncompleteRead(b"{", 90)
        with mock.patch("urllib.request.urlopen", lambda *a, **k: Cortada()), mock.patch.object(S, "TOKEN", "x"):
            for f, erro, frase in ((lambda: S.ha_request("GET", "/states"), S.ErroHA, S.HA_MUDO), (lambda: S.brasilapi._get("/banks/v1"), S.brasilapi.Erro, "A BrasilAPI não respondeu"),
                                   (lambda: S.cambio.ptax("USD"), S.cambio.Erro, "Sem resposta do Banco Central."), (lambda: S.cotacoes.cotacao("PETR4", "t"), S.cotacoes.Erro, "Sem resposta da brapi.")):
                with self.assertRaises(erro) as e:
                    f()
                self.assertIn(frase, str(e.exception))

    def test_head_num_relatorio_e_405(self):
        """Os relatórios ficam fora do /api: o HEAD montava o PDF inteiro só para mandar os cabeçalhos."""
        with mock.patch.object(S, "gerar_relatorio_pdf") as pdf, mock.patch.object(S, "gerar_relatorio_ob_pdf") as pdf_ob,                 mock.patch.object(S, "gerar_relatorio") as pag:
            for caminho in ("/relatorio.pdf", "/relatorio-oportunidades.pdf", "/relatorio", "/relatorio-oportunidades.html?tema=claro"):
                with self.subTest(caminho=caminho):
                    st, d = self.cru("HEAD", caminho)
                    self.assertEqual((st, self.cab.get("Allow"), d), (405, "GET", b""))
        self.assertEqual((pdf.call_count, pdf_ob.call_count, pag.call_count), (0, 0, 0), "nada foi montado")

    def test_o_byte_nulo_no_caminho_nao_derruba(self):
        r = bruto(self.porta, b"GET /a\x00.js HTTP/1.0\r\nConnection: close\r\n\r\n")
        self.assertTrue(r.startswith(b"HTTP/1.0 404"), r[:60])

    def test_o_vary_tambem_na_resposta_pequena(self):
        st, d = self.cru("GET", "/nada.js", cab={"Accept-Encoding": "gzip"})
        self.assertEqual(st, 404)
        self.assertEqual(self.cab.get("Vary"), "Accept-Encoding")
        self.assertIsNone(self.cab.get("Content-Encoding"), "menos de 1 KB vai sem comprimir")

    def test_o_json_vai_no_gzip_rapido_e_a_tela_no_guardado(self):
        with mock.patch.object(S.gzip, "compress", wraps=gzip.compress) as comp:
            st, d = self.cru("GET", "/api/state", cab={"Accept-Encoding": "gzip"})
        self.assertEqual((st, self.cab.get("Content-Encoding"), self.cab.get("Vary")), (200, "gzip", "Accept-Encoding"))
        self.assertIn("rev", json.loads(gzip.decompress(d)))
        self.assertEqual(comp.call_args.kwargs.get("compresslevel"), 1, "o que muda a cada pedido, no nível 1")
        S._gzip.cache_clear()
        st, d = self.cru("GET", "/", cab={"Accept-Encoding": "gzip"})
        self.assertEqual((st, self.cab.get("Content-Encoding")), (200, "gzip"))
        self.cru("GET", "/", cab={"Accept-Encoding": "gzip"})
        self.assertEqual(S._gzip.cache_info().hits, 1, "a página da tela é comprimida uma vez só (nível 6, guardada)")

    def test_o_tamanho_do_pedido(self):
        for tam in (b"abc", b"-5"):
            self.assertEqual(self.so_tamanho(tam), (400, {"erro": "Pedido inválido."}))
        # quem diz um tamanho grande e não manda o corpo não segura o servidor: ele espera pouco e responde
        with mock.patch.object(S.Handler, "ESPERA_DESCARTE", 0.3):
            t = time.monotonic()
            self.assertEqual(self.so_tamanho(str(S.MAX_CORPO + 1).encode()), (400, {"erro": "Arquivo grande demais."}))
        self.assertLess(time.monotonic() - t, 3)

    def test_importar_maior_que_o_maximo_com_senha_e_outra_compressao(self):
        """1.171.0 (os textos da família, «sim, pode seguir»): o Importar diz o tamanho máximo de verdade; o .zip com senha e
        o compactado de um jeito que o app não lê dizem o que fazer, com o texto dos outros apps."""
        with mock.patch.object(S.Handler, "ESPERA_DESCARTE", 0.3):
            r = bruto(self.porta, b"POST /api/importar HTTP/1.0\r\nContent-Length: " + str(S.MAX_CORPO + 1).encode() + b"\r\nConnection: close\r\n\r\n")
        cab, _, corpo = r.partition(b"\r\n\r\n")
        self.assertEqual((int(cab.split()[1]), json.loads(corpo)), (400, {"erro": "O arquivo passa de 25 MB, o máximo para importar."}))
        buf = io.BytesIO()
        with zipfile.ZipFile(buf, "w") as z:
            z.writestr("gerencia.json", "{}")
        with mock.patch.object(S.zipfile.ZipFile, "read", side_effect=RuntimeError("File is encrypted, password required")):
            with self.assertRaisesRegex(ValueError, "^O .zip tem senha. Use um backup sem senha.$"):
                S.importar(buf.getvalue(), "x.zip")
        with mock.patch.object(S.zipfile.ZipFile, "read", side_effect=NotImplementedError("That compression method is not supported")):
            with self.assertRaisesRegex(ValueError, "^O arquivo foi compactado de um jeito que o app não lê. Use o arquivo do Exportar como veio.$"):
                S.importar(buf.getvalue(), "x.zip")


class TestGravar(unittest.TestCase):
    def setUp(self):
        self.pasta = pasta_temp()
        self.arq = os.path.join(self.pasta, "x.json")

    def test_a_gravacao_que_falha_nao_deixa_o_temporario(self):
        S.gravar_arquivo(self.arq, '{"a": 1}')
        with mock.patch.object(S.os, "replace", side_effect=OSError("cheio")):
            with self.assertRaises(OSError):
                S.gravar_arquivo(self.arq, '{"a": 2}')
        self.assertEqual(os.listdir(self.pasta), ["x.json"], "nenhum .tmp sobra")
        with open(self.arq, encoding="utf-8") as f:
            self.assertEqual(json.load(f), {"a": 1}, "o de antes fica inteiro")

    def test_arquivo_aberto_em_outro_lugar_espera_e_troca(self):
        # no Windows, trocar o arquivo que alguém está lendo dá «Acesso negado» por um instante
        S.gravar_arquivo(self.arq, '{"a": 1}')
        real = os.replace
        vezes = []

        def troca(a, b):
            vezes.append(1)
            if len(vezes) < 3:
                raise PermissionError(13, "Acesso negado")
            return real(a, b)
        with mock.patch.object(S.os, "replace", side_effect=troca), mock.patch.object(S.time, "sleep") as dormir:
            S.gravar_arquivo(self.arq, '{"a": 2}')
        self.assertEqual(len(vezes), 3)
        self.assertEqual(dormir.call_count, 2)
        with open(self.arq, encoding="utf-8") as f:
            self.assertEqual(json.load(f), {"a": 2})
        # preso de vez: desiste depois das tentativas, sem deixar o temporário
        with mock.patch.object(S.os, "replace", side_effect=PermissionError(13, "Acesso negado")), \
                mock.patch.object(S.time, "sleep"):
            with self.assertRaises(PermissionError):
                S.gravar_arquivo(self.arq, '{"a": 3}')
        self.assertEqual(os.listdir(self.pasta), ["x.json"])

    def test_ler_no_instante_da_troca_espera(self):
        S.gravar_arquivo(self.arq, '{"a": 1}')
        real = open
        vezes = []

        def abre(*a, **k):
            vezes.append(1)
            if len(vezes) < 3:
                raise PermissionError(13, "Acesso negado")
            return real(*a, **k)
        with mock.patch("builtins.open", side_effect=abre), mock.patch.object(S.time, "sleep") as dormir:
            self.assertEqual(S.ler_json(self.arq), {"a": 1})
        self.assertEqual(dormir.call_count, 2)
        with mock.patch("builtins.open", side_effect=PermissionError(13, "Acesso negado")), mock.patch.object(S.time, "sleep"):
            with self.assertRaises(PermissionError):
                S.ler_json(self.arq)

    def test_uma_trava_por_arquivo(self):
        a = S._trava_do_arquivo(self.arq)
        self.assertIs(a, S._trava_do_arquivo(os.path.join(self.pasta, ".", "x.json")))
        self.assertIsNot(a, S._trava_do_arquivo(os.path.join(self.pasta, "y.json")))

    def test_firmar_a_pasta_nunca_derruba(self):
        with mock.patch.object(S.os, "open", side_effect=OSError("pasta")):
            self.assertIsNone(S._firmar_pasta(self.pasta))
        with mock.patch.object(S.os, "open", return_value=99), mock.patch.object(S.os, "fsync", side_effect=OSError("x")), \
                mock.patch.object(S.os, "close") as fechar:
            S._firmar_pasta(self.pasta)
        fechar.assert_called_once_with(99)


if __name__ == "__main__":
    unittest.main()
