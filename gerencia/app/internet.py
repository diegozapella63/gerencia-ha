"""Abrir uma página da internet sem deixar o pedido entrar na rede da casa (1.192.0; o mesmo jeito do EconomIA).

O endereço vem da pessoa (Ler página dos benefícios e das milhas, a página de ofertas do banco), da IA (o site de um benefício,
de onde veio uma oferta) ou de um redirecionamento: só abre o que é da internet (nada do roteador, do Home Assistant, de
127.0.0.1 ou de 169.254…), cada redirecionamento é conferido de novo e a conexão vai nos IPs conferidos (um DNS que muda de
resposta não leva o pedido para a casa). Só http e https. Só biblioteca padrão.
"""
import http.client
import ipaddress
import os
import socket
import urllib.error
import urllib.parse
import urllib.request

REDE_LOCAL_TESTE = os.environ.get("GERENCIA_DEV") == "1"  # só nos testes: as páginas de mentira ficam em 127.0.0.1


class EnderecoBloqueado(urllib.error.URLError):
    pass


def ips_conferidos(host, porta):
    """Os IPs da internet para abrir este nome, na ordem do DNS: todos os endereços dele têm de ser da internet."""
    try:
        ips = list(dict.fromkeys(i[4][0] for i in socket.getaddrinfo(host, porta, proto=socket.IPPROTO_TCP)))
    except (OSError, UnicodeError, ValueError):
        raise EnderecoBloqueado(f"não achei o endereço de {host}") from None
    if not ips or not all(ipaddress.ip_address(i.split("%")[0]).is_global for i in ips):
        raise EnderecoBloqueado(f"{host} não é um endereço da internet")
    return ips


def _ips_do_pedido(req):
    """Os IPs conferidos do pedido (None nos testes, com as páginas de mentira, ou passando por um proxy, que abre ele mesmo)."""
    sp = urllib.parse.urlsplit(req.full_url)
    try:
        porta = sp.port or (443 if sp.scheme == "https" else 80)
    except ValueError:
        raise EnderecoBloqueado("endereço inválido") from None
    if sp.scheme not in ("http", "https") or not sp.hostname:
        raise EnderecoBloqueado("só http e https")
    if REDE_LOCAL_TESTE:
        return None
    ips = ips_conferidos(sp.hostname, porta)
    proxiado = getattr(req, "_tunnel_host", None) or req.selector.lower().startswith(("http://", "https://"))
    return None if proxiado else ips


def _ligar(ips, porta, *r):
    """Um endereço de cada vez, como o socket.create_connection faz com os de um nome: o primeiro pode ser IPv6, numa casa sem ele."""
    for ip in ips[:-1]:
        try:
            return socket.create_connection((ip, porta), *r)
        except OSError:
            continue
    return socket.create_connection((ips[-1], porta), *r)


def _conexao_nos_ips(base, ips):
    class Conexao(base):
        def __init__(self, *a, **k):
            super().__init__(*a, **k)
            if ips:  # o nome continua no Host e no certificado; só o IP é o conferido
                self._create_connection = lambda end, *r: _ligar(ips, end[1], *r)
    return Conexao


class _Http(urllib.request.HTTPHandler):
    def http_open(self, req):
        return self.do_open(_conexao_nos_ips(http.client.HTTPConnection, _ips_do_pedido(req)), req)


class _Https(urllib.request.HTTPSHandler):
    def https_open(self, req):
        return self.do_open(_conexao_nos_ips(http.client.HTTPSConnection, _ips_do_pedido(req)), req, context=self._context)


class _Redireciona(urllib.request.HTTPRedirectHandler):
    def redirect_request(self, req, fp, code, msg, headers, newurl):
        if urllib.parse.urlsplit(newurl).scheme.lower() not in ("http", "https"):
            raise EnderecoBloqueado("a página mandou para um endereço que não é http nem https")
        return super().redirect_request(req, fp, code, msg, headers, newurl)  # o IP do novo endereço é conferido ao abrir


class _SoWeb(urllib.request.BaseHandler):
    handler_order = 100  # antes dos de sempre: um endereço file, ftp ou data não abre

    def _recusa(self, req):
        raise EnderecoBloqueado("só http e https")
    file_open = ftp_open = data_open = _recusa


_abridor = urllib.request.build_opener(_SoWeb(), _Http(), _Https(), _Redireciona())


def abrir(req, timeout=25):
    """Abre o pedido (um endereço ou um urllib.request.Request) só se ele e cada redirecionamento forem da internet."""
    return _abridor.open(req, timeout=timeout)
