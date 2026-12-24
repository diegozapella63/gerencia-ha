"""Abrir uma página sem entrar na rede da casa (1.192.0, GE-F09): o internet.py e o Ler página dos benefícios.
Nada aqui sai para a internet: os nomes e os endereços são de mentira e as páginas ficam num servidor desta máquina."""
import pathlib
import socket
import threading
import unittest
import urllib.error
import urllib.request
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from unittest import mock

from tests.base import importar_servidor

S = importar_servidor()
import internet  # noqa: E402


class _Paginas:
    """Páginas de mentira: {caminho: texto} ou {caminho: ("ir", endereço)}. Guarda o que foi pedido e com que Host."""

    def __init__(self, rotas):
        self.rotas, self.pedidos = rotas, []
        dono = self

        class H(BaseHTTPRequestHandler):
            def log_message(self, *a):
                pass

            def do_GET(self):
                dono.pedidos.append((self.path, self.headers.get("Host")))
                r = dono.rotas.get(self.path, "")
                if isinstance(r, tuple):
                    self.send_response(302)
                    self.send_header("Location", r[1])
                    self.send_header("Content-Length", "0")
                    self.end_headers()
                    return
                corpo = r.encode()
                self.send_response(200)
                self.send_header("Content-Type", "text/html; charset=utf-8")
                self.send_header("Content-Length", str(len(corpo)))
                self.end_headers()
                self.wfile.write(corpo)

        self.srv = ThreadingHTTPServer(("127.0.0.1", 0), H)
        self.porta = self.srv.server_address[1]
        threading.Thread(target=self.srv.serve_forever, daemon=True).start()

    def fechar(self):
        self.srv.shutdown()
        self.srv.server_close()


def _nomes(tabela):
    """O DNS de mentira: {nome: [ips]}; o que não está na tabela não existe."""
    def getaddrinfo(host, porta, *a, **k):
        if host not in tabela:
            raise socket.gaierror(11001, "getaddrinfo failed")
        return [(socket.AF_INET6 if ":" in ip else socket.AF_INET, socket.SOCK_STREAM, 6, "", (ip, porta)) for ip in tabela[host]]
    return mock.patch.object(internet.socket, "getaddrinfo", getaddrinfo)


class TestIpConferido(unittest.TestCase):
    def test_da_internet(self):
        with _nomes({"banco.exemplo": ["8.8.8.8", "2001:4860:4860::8888", "8.8.8.8"]}):
            self.assertEqual(internet.ips_conferidos("banco.exemplo", 443), ["8.8.8.8", "2001:4860:4860::8888"])

    def test_da_casa_nao(self):
        for ip in ("127.0.0.1", "192.168.0.1", "10.0.0.5", "172.30.32.1", "169.254.169.254", "100.64.0.1", "0.0.0.0", "::1", "fd00::1", "fe80::1%eth0",
                   "::ffff:192.168.0.1"):
            with self.subTest(ip), _nomes({"site.exemplo": [ip]}), self.assertRaises(internet.EnderecoBloqueado):
                internet.ips_conferidos("site.exemplo", 80)

    def test_um_da_casa_no_meio_ja_nao_abre(self):
        with _nomes({"site.exemplo": ["8.8.8.8", "192.168.0.1"]}), self.assertRaises(internet.EnderecoBloqueado):
            internet.ips_conferidos("site.exemplo", 80)

    def test_nome_que_nao_existe(self):
        with _nomes({}), self.assertRaises(internet.EnderecoBloqueado):
            internet.ips_conferidos("nada.exemplo", 80)


class TestAbrir(unittest.TestCase):
    def setUp(self):
        self.p = _Paginas({"/oi": "Olá"})
        self.addCleanup(self.p.fechar)
        self.dentro = f"http://127.0.0.1:{self.p.porta}"
        # como na casa de quem usa (nos testes do resto, as páginas de mentira podem abrir)
        t = mock.patch.object(internet, "REDE_LOCAL_TESTE", False)
        t.start()
        self.addCleanup(t.stop)

    def publico(self, *ips):
        """site.exemplo passa como da internet e leva ao servidor de mentira; os outros nomes são conferidos de verdade."""
        de_verdade = internet.ips_conferidos
        return mock.patch.object(internet, "ips_conferidos", lambda host, porta: list(ips or ["127.0.0.1"]) if host == "site.exemplo" else de_verdade(host, porta))

    def test_o_endereco_da_casa_nao_recebe_o_pedido(self):
        for url in (self.dentro + "/oi", f"http://localhost:{self.p.porta}/oi", f"http://[::1]:{self.p.porta}/oi", f"http://2130706433:{self.p.porta}/oi"):
            with self.subTest(url), self.assertRaises(urllib.error.URLError):
                internet.abrir(url, timeout=5)
        self.assertEqual(self.p.pedidos, [])

    def test_um_nome_que_leva_para_a_casa_tambem_nao(self):
        with _nomes({"parece-banco.exemplo": ["127.0.0.1"]}), self.assertRaises(internet.EnderecoBloqueado):
            internet.abrir(f"http://parece-banco.exemplo:{self.p.porta}/oi", timeout=5)
        self.assertEqual(self.p.pedidos, [])

    def test_da_internet_abre_com_o_nome_no_pedido(self):
        with self.publico(), internet.abrir(urllib.request.Request(f"http://site.exemplo:{self.p.porta}/oi", headers={"User-Agent": "x"}), timeout=5) as r:
            self.assertEqual(r.read().decode(), "Olá")
        self.assertEqual(self.p.pedidos, [("/oi", f"site.exemplo:{self.p.porta}")])

    def test_o_primeiro_endereco_sem_caminho(self):
        """Um nome com IPv6 e IPv4, na casa sem IPv6: o segundo endereço abre (antes, «Network is unreachable»)."""
        de_verdade = socket.create_connection

        def ligar(end, *r):
            if ":" in end[0]:
                raise OSError(101, "Network is unreachable")
            return de_verdade(end, *r)
        with mock.patch.object(internet.socket, "create_connection", ligar):
            with self.publico("2001:4860:4860::8888", "127.0.0.1"), internet.abrir(f"http://site.exemplo:{self.p.porta}/oi", timeout=5) as r:
                self.assertEqual(r.read().decode(), "Olá")
            with self.publico("2001:4860:4860::8888"), self.assertRaisesRegex(urllib.error.URLError, "unreachable"):
                internet.abrir(f"http://site.exemplo:{self.p.porta}/oi", timeout=5)

    def test_o_redirecionamento_e_conferido_de_novo(self):
        self.p.rotas.update({"/outra": ("ir", f"http://site.exemplo:{self.p.porta}/oi"), "/casa": ("ir", self.dentro + "/oi"),
                             "/arquivo": ("ir", "file:///etc/passwd"), "/ftp": ("ir", "ftp://site.exemplo/x")})
        base = f"http://site.exemplo:{self.p.porta}"
        with self.publico():
            with internet.abrir(base + "/outra", timeout=5) as r:
                self.assertEqual(r.read().decode(), "Olá")
            for c in ("/casa", "/arquivo", "/ftp"):
                with self.subTest(c), self.assertRaises(urllib.error.URLError):
                    internet.abrir(base + c, timeout=5)
        self.assertEqual([x[0] for x in self.p.pedidos], ["/outra", "/oi", "/casa", "/arquivo", "/ftp"], "o /oi da casa não foi pedido")

    def test_endereco_torto_e_https_da_casa(self):
        with _nomes({"parece-banco.exemplo": ["192.168.0.1"], "site.exemplo": ["8.8.8.8"]}):
            for url in ("http://site.exemplo:99999/oi", "http://:80/oi", "https://parece-banco.exemplo/oi"):
                with self.subTest(url), self.assertRaises(internet.EnderecoBloqueado):
                    internet.abrir(url, timeout=5)

    def test_so_http_e_https(self):
        for liga in (False, True):  # nem nos testes
            internet.REDE_LOCAL_TESTE = liga
            for url in ("file:///etc/passwd", "ftp://site.exemplo/x", "data:text/plain,oi"):
                with self.subTest(url, liga=liga), self.assertRaises(urllib.error.URLError):
                    internet.abrir(url, timeout=5)


class TestLerPagina(unittest.TestCase):
    """O endereço que a pessoa cola no Ler página dos benefícios."""

    def test_da_casa_pede_um_print(self):
        p = _Paginas({"/config": "Página do roteador com um texto bem comprido, para passar do mínimo de letras."})
        self.addCleanup(p.fechar)
        S.salvar(S.vazio(), versao=False)
        with mock.patch.object(internet, "REDE_LOCAL_TESTE", False), self.assertRaisesRegex(ValueError, r"^Não consegui abrir a página\. Tente um print dela\.$"):
            S.beneficios_ler({"texto": f"http://127.0.0.1:{p.porta}/config"})
        self.assertEqual(p.pedidos, [])
        self.assertFalse(S._site_abre("file:///etc/passwd"))

    def test_a_tabela_de_exemplo_do_tesouro_abre(self):
        """Os testes visuais leem as taxas de um arquivo: o endereço do Tesouro é fixo, não vem da pessoa nem da IA."""
        arq = pathlib.Path(__file__).resolve().parent / "e2e" / "fixtures" / "tesouro-investir.csv"
        with mock.patch.object(S, "TESOURO_URL", arq.as_uri()):
            t = S.atualizar_tesouro({})["tesouro"]
        self.assertEqual((t["fonte"], t["erro"]), ("investir", None))
        self.assertGreater(len(t["titulos"]), 5)


if __name__ == "__main__":
    unittest.main()
