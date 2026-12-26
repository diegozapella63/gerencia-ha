"""O servidor de verdade (HTTP): estado com revisão, índices, exportar, backup, versões, importar, imagens,
leitura por IA simulada (com as páginas da câmera), conexão com o CronologIA, bens e páginas."""
import base64
import io
import json
import os
import re
import shutil
import time
import unittest
import zipfile
from datetime import date, timedelta

from tests.base import RAIZ, Servidor, ler_pdf

NAO_E_BACKUP = "Este arquivo não é um backup do GerencIA. Escolha o arquivo de um Exportar ou de um backup."  # 1.171.0, o da família

JPG = b"\xff\xd8\xff\xe0" + b"\0" * 400 + b"\xff\xd9"
B64 = "data:image/jpeg;base64," + base64.b64encode(JPG).decode()


class TestHTTP(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.s = Servidor()

    @classmethod
    def tearDownClass(cls):
        cls.s.parar()

    def estado(self, **mudar):
        _, _, d = self.s.get("/api/state")
        if not mudar:
            return d
        d.update(mudar)
        st, _, novo = self.s.put("/api/state", d)
        self.assertEqual(st, 200, novo)
        return novo

    # ---- a Memória da IA (1.84.0): uma lista só, da casa, na pasta share, fora do app
    def test_o_pedido_que_nao_e_um_objeto_e_recusado(self):
        """1.84.1: uma lista, um número ou null no corpo do pedido era um erro 500 em toda rota que lê o corpo."""
        for caminho in ("/api/memoria-ia", "/api/senhas", "/api/fotos", "/api/ia/ler", "/api/extrato"):
            for corpo in ([], 5, "texto", None):
                st, _, r = self.s.pedir("POST", caminho, corpo=json.dumps(corpo).encode())
                self.assertEqual((st, r), (400, {"erro": "O pedido precisa ser um objeto JSON."}), (caminho, corpo))
        self.assertEqual(self.s.pedir("PUT", "/api/state", corpo=b"[]")[0], 400)

    def test_memoria_da_ia(self):
        arq = os.path.join(os.path.dirname(self.s.dirs["share"]), "familia", "memoria_ia.json")
        self.assertEqual(self.s.get("/api/memoria-ia")[2], {"lista": [], "max": 60})
        st, _, r = self.s.post("/api/memoria-ia", {"acao": "nova", "texto": "Padaria é sempre Alimentação"})
        self.assertEqual((st, [(x["texto"], x["app"]) for x in r["lista"]]), (200, [("Padaria é sempre Alimentação", "GerencIA")]))
        self.assertTrue(os.path.exists(arq), "na pasta share, ao lado da pasta do app")
        st, _, erro = self.s.post("/api/memoria-ia", {"acao": "nova", "texto": " a "})
        self.assertEqual((st, erro), (400, {"erro": "Escreva o que é para lembrar."}))
        st, _, r = self.s.post("/api/memoria-ia", {"acao": "apagar", "id": r["lista"][0]["id"]})
        self.assertEqual((st, r["lista"]), (200, []))

    def test_previsao_do_mes(self):
        """1.98.0: a conta do cartão do Agora (calc.previsao_mes)."""
        st, _, r = self.s.get("/api/previsao")
        self.assertEqual(st, 200)
        self.assertEqual(sorted(r), ["ate_hoje", "dia", "dia_a_dia", "dias_mes", "fim", "inicio", "marcado", "media", "mes", "meses_base", "por_dia", "previsto"])

    # ---- páginas
    def test_paginas_e_arquivos(self):
        st, cab, corpo = self.s.get("/")
        self.assertEqual(st, 200)
        self.assertIn(b"<html", corpo.lower())
        self.assertEqual(self.s.get("/app.js")[0], 200)
        self.assertIn("javascript", self.s.get("/app.js")[1]["Content-Type"])
        self.assertEqual(self.s.get("/nao-existe.css")[0], 404)
        self.assertEqual(self.s.get("/..%2fserver.py")[0], 404, "nada fora da pasta www")
        self.assertEqual(self.s.get("/../server.py")[0], 404)
        self.assertEqual(cab.get("X-Content-Type-Options"), "nosniff")
        self.assertEqual(cab.get("Referrer-Policy"), "same-origin")
        self.assertEqual(cab.get("Cross-Origin-Resource-Policy"), "same-origin")
        self.assertIn("frame-ancestors 'self'", cab.get("Content-Security-Policy", ""))
        self.assertIn("default-src 'self'; script-src 'self'", cab.get("Content-Security-Policy", ""))  # seguranca.py
        self.assertIn("geolocation=()", cab.get("Permissions-Policy", ""))
        self.assertEqual(cab.get("Cache-Control"), "no-cache")
        etag = cab.get("ETag")
        self.assertTrue(etag)
        st304, cab304, _ = self.s.get("/", cabecalhos={"If-None-Match": etag})
        # o 304 leva a mesma CSP: o navegador troca a guardada pela do 304, e sem os hashes os scripts da página não rodavam
        self.assertEqual((st304, cab304.get("Content-Security-Policy")), (304, cab.get("Content-Security-Policy")))
        import gzip as _gzip
        stgz, cabgz, raw = self.s.get("/", cabecalhos={"Accept-Encoding": "gzip"})
        self.assertEqual((stgz, cabgz.get("Content-Encoding"), cabgz.get("Vary")), (200, "gzip", "Accept-Encoding"))
        self.assertIn(b"<html", _gzip.decompress(raw).lower())
        self.assertEqual(self.s.pedir("HEAD", "/")[0], 200)

    # ---- estado
    def test_estado_com_revisao(self):
        d = self.estado()
        self.assertEqual((d["schema"], d["usuario"]), (1, None))
        _, _, comnome = self.s.get("/api/state", cabecalhos={"X-Remote-User-Display-Name": "Ana"})
        self.assertEqual(comnome["usuario"], "Ana", "o ingress diz quem está usando")
        velho = dict(d, rev=d["rev"] - 1, bancos=[{"id": "x"}])
        st, _, atual = self.s.put("/api/state", velho)
        self.assertEqual((st, atual["rev"]), (409, d["rev"]), "revisão velha: devolve a atual")
        novo = self.estado(bancos=[{"id": "b1", "nome": "Banco Azul"}, "lixo"], usuario="ignorado", schema=99)
        self.assertEqual((novo["rev"], len(novo["bancos"]), novo["schema"]), (d["rev"] + 1, 1, 1), "só os campos do usuário; lixo sai")
        self.assertEqual(self.s.get("/api/rev")[2]["rev"], novo["rev"])

    def test_o_numero_de_cada_gravacao(self):
        """1.192.0: a resposta que se perde na rede. A tela pergunta, pelo número (pedido), se a mudança dela ficou guardada; o mesmo
        pedido de novo (o navegador repete o que não teve resposta) não grava outra vez nem dá conflito."""
        d = self.estado(pedido="g1", bancos=[{"id": "b1", "nome": "Banco Azul"}])
        self.assertEqual((d["pedidos"], self.estado()["pedidos"]), (["g1"], ["g1"]))
        velho = dict(d, rev=d["rev"] - 1, bancos=[])
        st, _, r = self.s.put("/api/state", dict(velho, pedido="g1"))
        self.assertEqual((st, r["rev"], len(r["bancos"])), (200, d["rev"], 1), "já está guardado: volta o que há agora")
        st, _, r = self.s.put("/api/state", dict(velho, pedido="g2"))
        self.assertEqual((st, r["pedidos"]), (409, ["g1"]), "o conflito conta quais entraram, e o recusado não entra")
        for n in range(30):
            d = self.estado(pedido=f"n{n}")
        self.assertEqual(d["pedidos"], [f"n{n}" for n in range(10, 30)], "os últimos 20")
        for lixo in (7, "", "x" * 41, ["g1"], None, True):
            self.assertEqual(self.estado(pedido=lixo)["pedidos"], d["pedidos"], lixo)
        self.assertEqual(self.estado(pedidos=["de fora"])["pedidos"], d["pedidos"], "a lista é do servidor")

    def test_cor_do_dia_ligada_por_padrao_e_desligada_quando_escolhida(self):
        d = self.estado()
        self.assertIs(d["ajustes"]["cor_dia"], True, "ligada sem ninguém escolher")
        a = {k: v for k, v in d["ajustes"].items() if k != "cor_dia"}
        self.assertIs(self.estado(ajustes=dict(a, cor="#8BD45F"))["ajustes"]["cor_dia"], True, "quem só tinha a cor salva fica com a do dia")
        novo = self.estado(ajustes=dict(a, cor="#8BD45F", cor_dia=False))
        self.assertEqual((novo["ajustes"]["cor"], novo["ajustes"]["cor_dia"]), ("#8BD45F", False), "escolher uma cor desliga e guarda")
        self.assertIs(self.estado()["ajustes"]["cor_dia"], False, "e continua desligada")
        self.assertIs(self.estado(ajustes=dict(a, cor_dia=True))["ajustes"]["cor_dia"], True)

    def test_indices_a_mao(self):
        st, _, r = self.s.put("/api/indices", {"cdi": 500})
        self.assertEqual((st, r["erro"]), (400, "Valor fora do esperado."))
        st, _, d = self.s.put("/api/indices", {"cdi": 12.5})
        self.assertEqual((st, d["indices"]["cdi"], d["indices"]["fonte"], d["indices"]["auto"]), (200, 12.5, "manual", False))
        _, _, d = self.s.put("/api/indices", {"auto": True})
        self.assertTrue(d["indices"]["auto"])
        self.assertEqual(self.s.put("/api/indices", {"cdi": "abc"})[0], 400)
        self.assertEqual(self.s.put("/api/outra", {})[0], 404)

    # ---- exportar, backup, versões e importar
    def test_exportar(self):
        self.estado(investimentos=[{"id": "i1", "nome": "CDB Exemplo", "valor": 1000, "indexador": "parado", "tipo": "cdb"}],
                    lancamentos=[{"id": "l1", "tipo": "despesa", "descricao": "Mercado", "valor": 50, "data": "2026-11-03", "pago": True}])
        st, cab, corpo = self.s.get("/api/export/json")
        self.assertEqual(st, 200)
        self.assertRegex(cab["Content-Disposition"], r'attachment; filename="gerencia-\d{4}-\d{2}-\d{2}-\d{4}\.json"')
        self.assertEqual(corpo["investimentos"][0]["nome"], "CDB Exemplo")
        self.assertIn("CDB Exemplo", self.s.get("/api/export/csv", cru=True)[2].decode("utf-8-sig"))
        st, cab, corpo = self.s.get("/api/export/lancamentos", cru=True)
        self.assertIn("Mercado", corpo.decode("utf-8-sig"))
        self.assertRegex(cab["Content-Disposition"], r"lancamentos-")
        z = zipfile.ZipFile(io.BytesIO(self.s.get("/api/export/zip")[2]))
        self.assertIn("gerencia.json", z.namelist())
        st, _, html = self.s.get("/relatorio")
        self.assertIn(b"CDB Exemplo", html)
        self.assertIn("attachment", self.s.get("/relatorio?baixar=1")[1]["Content-Disposition"])
        self.assertIn(b'data-theme="dark"', self.s.get("/relatorio?tema=escuro")[2], "o relatório no tema do app")
        # 1.192.0 (o dono: "tirar o de quem é do filtro de relatóprios"): o endereço de antes, com o quem=, abre a casa toda
        st, _, html = self.s.get("/relatorio?quem=terceiros")
        self.assertEqual((st, b"CDB Exemplo" in html, b"De quem" in html), (200, True, False))

    def test_relatorio_em_pdf_para_baixar(self):
        """Baixar PDF: um arquivo de verdade (o app do Home Assistant no Android não imprime a página)."""
        antes = self.estado()  # o teste põe o investimento dele (os outros da classe rodam em qualquer ordem)
        self.estado(investimentos=[{"id": "ip", "nome": "CDB Exemplo", "tipo": "cdb", "valor": 1000, "indexador": "parado"}])
        self.addCleanup(lambda: self.s.put("/api/state", dict(antes, rev=self.estado()["rev"])))
        st, cab, corpo = self.s.get("/relatorio.pdf?quem=terceiros")  # o quem= de antes não filtra mais
        self.assertEqual(st, 200)
        self.assertEqual(cab["Content-Type"], "application/pdf")
        self.assertRegex(cab["Content-Disposition"], r'^attachment; filename="patrimonio-\d{4}-\d{2}-\d{2}\.pdf"$')
        self.assertTrue(corpo.startswith(b"%PDF-1.4") and corpo.endswith(b"%%EOF\n"))
        t = [t for p in ler_pdf(corpo) for t in p]
        self.assertIn("Seu dinheiro", t)
        self.assertRegex(t[6], r"^\d+ investimentos? ", "sem dizer de quem")
        self.assertRegex(self.s.get("/relatorio.pdf")[1]["Content-Disposition"], r'filename="patrimonio-\d{4}-\d{2}-\d{2}\.pdf"$')

    def test_relatorio_sabe_quem_abriu(self):
        """1.52: a conta de um investimento de antes num banco com várias pessoas é a de quem abriu (o nome vem do ingress)."""
        _, _, d = self.s.get("/api/state")
        antes = json.loads(json.dumps(d))
        d["bancos"] = [{"id": "bq", "nome": "Banco Quartzo", "contas": [{"id": "qa", "pessoa": "Ana"}, {"id": "qb", "pessoa": "Beto"}]}]
        d["investimentos"] = [{"id": "iq", "nome": "CDB Quartzo", "banco": "bq", "tipo": "cdb", "valor": 1000, "indexador": "parado"}]
        _, _, d = self.s.put("/api/state", d)
        self.addCleanup(lambda: self.s.put("/api/state", dict(antes, rev=self.s.get("/api/state")[2]["rev"])))
        self.assertIn("Banco Quartzo · Beto".encode(), self.s.get("/relatorio", cabecalhos={"X-Remote-User-Name": "Beto"})[2])
        self.assertIn("Banco Quartzo · Ana".encode(), self.s.get("/relatorio")[2], "fora do ingress: a primeira conta")
        pdf = self.s.get("/relatorio.pdf", cabecalhos={"X-Remote-User-Display-Name": "Beto Souza"})[2]
        t = [x for p in ler_pdf(pdf) for x in p]
        self.assertTrue({"Banco Quartzo", "Beto"} <= set(t), "no PDF, o banco e a pessoa embaixo dele")

    def test_relatorio_detalhado(self):
        self.assertEqual(self.s.get("/relatorio?detalhar=1")[0], 200)
        st, _, corpo = self.s.get("/relatorio.pdf?detalhar=1")
        self.assertEqual(st, 200)
        self.assertTrue(corpo.startswith(b"%PDF"))

    def test_relatorio_em_pdf_nao_poe_o_pedido_no_cabecalho(self):
        st, cab, _ = self.s.get("/relatorio.pdf?quem=x%22%0D%0AX-Falso:%201")
        self.assertEqual(st, 200)
        self.assertNotIn("X-Falso", cab)
        self.assertRegex(cab["Content-Disposition"], r'filename="patrimonio-\d{4}-\d{2}-\d{2}\.pdf"$')

    def test_relatorio_de_oportunidades(self):
        """1.143.0: a página, a parte da tela e o PDF, pelas rotas."""
        st, cab, h = self.s.get("/relatorio-oportunidades?mostrar=beneficios&tema=escuro")
        self.assertEqual((st, cab["Content-Type"]), (200, "text/html; charset=utf-8"))
        self.assertIn(b'data-theme="dark"', h)
        self.assertIn("<h1>Relatório</h1>".encode(), h)  # 1.173.2: só Relatório
        self.assertIn(b"class=on aria-current=page>Benef", h)
        self.assertTrue(self.s.get("/relatorio-oportunidades?parte=1")[2].startswith(b"<style>:host"))
        self.assertEqual(self.s.get("/relatorio-oportunidades.html")[0], 200)
        st, cab, corpo = self.s.get("/relatorio-oportunidades.pdf?mostrar=oportunidades")
        self.assertEqual((st, cab["Content-Type"]), (200, "application/pdf"))
        self.assertRegex(cab["Content-Disposition"], r'^attachment; filename="oportunidades-\d{4}-\d{2}-\d{2}-oportunidades\.pdf"$')
        self.assertTrue(corpo.startswith(b"%PDF-1.4"))
        st, cab, _ = self.s.get("/relatorio-oportunidades.pdf?mostrar=x%22%0D%0AX-Falso:%201")
        self.assertNotIn("X-Falso", cab)
        self.assertRegex(cab["Content-Disposition"], r'filename="oportunidades-\d{4}-\d{2}-\d{2}\.pdf"$')

    def test_as_novidades_da_versao(self):
        """1.199.0 (Mais › Sobre › Novidades da versão): o que o CHANGELOG.md diz da que está rodando e das cinco de antes."""
        st, _, r = self.s.get("/api/novidades")
        self.assertEqual((st, list(r)), (200, ["versoes"]))
        vs = r["versoes"]
        self.assertEqual(len(vs), 6)
        with open(os.path.join(RAIZ, "gerencia", "config.yaml"), encoding="utf-8") as f:
            self.assertEqual(vs[0]["versao"], re.search(r'^version: "?([\d.]+)', f.read(), re.M)[1], "a de cima é a que está rodando")
        self.assertTrue(all(v["itens"] and all(isinstance(i, str) and i for i in v["itens"]) for v in vs), "cada uma com os itens dela")

    def test_backup_na_pasta_share_e_restaurar(self):
        self.estado(investimentos=[{"id": "i1", "nome": "Antes do backup", "valor": 1, "indexador": "parado"}])
        st, _, r = self.s.post("/api/backup")
        self.assertEqual((st, r["pasta"]), (200, "share/gerencia"))
        self.assertTrue(os.path.isfile(os.path.join(self.s.dirs["share"], r["arquivo"])))
        bk = self.s.get("/api/backups")[2]
        self.assertIs(bk["disponivel"], True)
        self.assertIn(r["arquivo"], [b["nome"] for b in bk["backups"]])
        self.estado(investimentos=[])
        st, _, d = self.s.post("/api/backups/restaurar", {"nome": r["arquivo"]})
        self.assertEqual((st, d["investimentos"][0]["nome"]), (200, "Antes do backup"))
        self.assertEqual(self.s.post("/api/backups/restaurar", {"nome": "../../etc/passwd"})[0], 400)
        self.assertEqual(self.s.post("/api/backups/restaurar", {"nome": "gerencia-nao-existe.zip"})[2]["erro"], "Esse backup não existe mais.")

    def test_versoes(self):
        self.estado(categorias=[{"id": "c1", "nome": "Versão 1", "tipo": "despesa"}])
        vs = self.s.get("/api/versoes")[2]
        self.assertTrue(vs, "a primeira gravação guarda uma versão")
        # 1.192.0: cada versão diz quantos lançamentos tem (os que valem: o fixo pulado num mês não conta)
        self.estado(lancamentos=[{"id": "l1", "tipo": "despesa", "descricao": "Mercado", "valor": 45.9, "data": "2026-11-04"},
                                 {"id": "l2", "tipo": "despesa", "descricao": "Aluguel", "valor": 900, "data": "2026-11-05", "pulado": True}])
        self.estado(lancamentos=[], zerar=True)
        self.assertEqual([v["lancamentos"] for v in self.s.get("/api/versoes")[2] if v["motivo"] == "antes-de-apagar"], [1])
        st, _, d = self.s.post("/api/versoes/restaurar", {"nome": vs[0]["nome"]})
        self.assertEqual(st, 200)
        self.assertGreater(d["rev"], 0)
        self.assertEqual(self.s.post("/api/versoes/restaurar", {"nome": "x.json"})[2]["erro"], "Versão inválida.")
        self.assertEqual(self.s.post("/api/versoes/restaurar", {"nome": "gerencia-20000101-000000-x.json"})[2]["erro"], "Essa versão não existe mais.")

    def test_comecar_do_zero_guarda_a_copia_na_hora(self):
        """1.82.1: o Apagar tudo (zerar) guarda a versão de antes mesmo com outra de menos de 10 minutos."""
        self.estado(categorias=[{"id": "c1", "nome": "Antes", "tipo": "despesa"}])
        self.estado(lancamentos=[{"id": "l1", "tipo": "despesa", "descricao": "Mercado", "valor": 45.9, "data": "2026-11-04", "categoria": "c1"}])
        n = len(self.s.get("/api/versoes")[2])
        self.estado(lancamentos=[{"id": "l2", "tipo": "despesa", "descricao": "Padaria", "valor": 9.5, "data": "2026-11-04", "categoria": "c1"}])
        self.assertEqual(len(self.s.get("/api/versoes")[2]), n, "uma gravação comum logo depois de outra não guarda versão")
        d = self.estado(lancamentos=[], zerar=True)
        self.assertEqual(d["lancamentos"], [])
        vs = [v for v in self.s.get("/api/versoes")[2] if v["motivo"] == "antes-de-apagar"]
        self.assertEqual(len(vs), 1, "a cópia de antes de apagar")
        st, _, volta = self.s.post("/api/versoes/restaurar", {"nome": vs[0]["nome"]})
        self.assertEqual((st, [x["descricao"] for x in volta["lancamentos"]]), (200, ["Padaria"]), "a cópia tem o que existia na hora de apagar")
        self.assertNotIn("zerar", volta)

    def test_comecar_do_zero_grava_por_cima_do_arquivo_que_nao_abre(self):
        """A revisão completa de 9/12: com o gerencia.json que não abre, as gravações comuns continuam recusadas, mas o
        Começar do zero grava a casa vazia (o ruim fica na cópia ao lado, gerencia.json.ruim-<quando>)."""
        self.estado(categorias=[{"id": "c1", "nome": "Antes", "tipo": "despesa"}])
        pasta = self.s.dirs["data"]
        arq = os.path.join(pasta, "gerencia.json")
        shutil.rmtree(os.path.join(pasta, "versoes"))  # 1.192.0: com uma versão que abre, o app voltaria a ela sozinho
        with open(arq, "w", encoding="utf-8") as f:
            f.write('{"lancamentos": [')
        d = self.s.get("/api/state")[2]
        st, _, r = self.s.put("/api/state", {**d, "categorias": []})
        self.assertEqual(st, 400, "uma gravação comum continua recusada")
        st, _, d2 = self.s.put("/api/state", {**d, "lancamentos": [], "zerar": True})
        self.assertEqual(st, 200, d2)
        with open(arq, encoding="utf-8") as f:
            self.assertIsInstance(json.load(f), dict, "o arquivo abre de novo")
        ruins = [n for n in os.listdir(pasta) if n.startswith("gerencia.json.ruim-")]
        self.assertTrue(ruins, "a cópia do que não abria fica ao lado")
        with open(os.path.join(pasta, ruins[-1]), encoding="utf-8") as f:
            self.assertEqual(f.read(), '{"lancamentos": [')
        self.assertEqual(self.estado(categorias=[{"id": "c2", "nome": "Depois", "tipo": "despesa"}])["categorias"][0]["nome"], "Depois")

    def test_importar(self):
        dados = {"investimentos": [{"id": "imp", "nome": "Importado", "valor": 10, "indexador": "parado"}]}
        st, _, d = self.s.pedir("POST", "/api/importar", json.dumps(dados).encode(), {"X-Nome-Arquivo": "dados.json"})
        self.assertEqual((st, d["investimentos"][0]["nome"]), (200, "Importado"))
        st, _, r = self.s.pedir("POST", "/api/importar", b'{"outra": 1}', {"X-Nome-Arquivo": "x.json"})
        self.assertEqual((st, r["erro"]), (400, NAO_E_BACKUP))
        buf = io.BytesIO()
        with zipfile.ZipFile(buf, "w") as z:
            z.writestr("leia.txt", "nada")
        st, _, r = self.s.pedir("POST", "/api/importar", buf.getvalue(), {"X-Nome-Arquivo": "x.zip"})
        self.assertEqual((st, r["erro"]), (400, NAO_E_BACKUP))
        self.assertEqual(self.s.pedir("POST", "/api/importar", b"PK\x03\x04lixo", {"X-Nome-Arquivo": "x.zip"})[:3:2],
                         (400, {"erro": "O arquivo está incompleto ou não é um backup. Baixe de novo e tente outra vez."}))

    def test_importar_os_erros_da_familia(self):
        """1.171.0 (os textos da família, «sim, pode seguir»): cada erro do Importar diz o que houve e o que fazer, com o
        mesmo texto dos outros apps."""
        danificado = "O arquivo está danificado. Exporte de novo e tente outra vez."
        imp = lambda corpo, nome="x.zip": self.s.pedir("POST", "/api/importar", corpo, {"X-Nome-Arquivo": nome})[:3:2]
        self.assertEqual(imp(b"nada de JSON", "x.json"), (400, {"erro": NAO_E_BACKUP}))
        self.assertEqual(imp(b"\xff\xfe\x00", "x.json"), (400, {"erro": NAO_E_BACKUP}))
        # o JSON de dentro estragado: danificado
        buf = io.BytesIO()
        with zipfile.ZipFile(buf, "w") as z:
            z.writestr("gerencia.json", "{nada")
        self.assertEqual(imp(buf.getvalue()), (400, {"erro": danificado}))
        # o CRC que não bate (um byte trocado no meio do arquivo guardado sem compressão): danificado
        buf = io.BytesIO()
        with zipfile.ZipFile(buf, "w", zipfile.ZIP_STORED) as z:
            z.writestr("gerencia.json", json.dumps({"investimentos": []}))
        b = bytearray(buf.getvalue())
        i = b.index(b"investimentos")
        b[i] = ord("X")
        self.assertEqual(imp(bytes(b)), (400, {"erro": danificado}))
        # o maior que o máximo, a senha e a compressão que o app não lê: no test_http_robusto (o servidor no mesmo processo)

    # ---- imagens
    def test_imagens(self):
        st, _, r = self.s.post("/api/fotos", {"jpg": B64})
        self.assertEqual(st, 200)
        self.assertRegex(r["arquivo"], r"^\d{8}-\d{6}-[0-9a-f]{6}\.jpg$")
        st, cab, corpo = self.s.get("/fotos/" + r["arquivo"])
        self.assertEqual((st, cab["Content-Type"], corpo), (200, "image/jpeg", JPG))
        self.assertEqual(self.s.get("/fotos/../gerencia.json")[0], 404)
        self.assertEqual(self.s.get("/fotos/20260101-000000-abcdef.jpg")[0], 404)
        self.assertEqual(self.s.post("/api/fotos", {"jpg": "não é base64!"})[2]["erro"], "Imagem inválida.")
        self.assertEqual(self.s.post("/api/fotos", {"jpg": base64.b64encode(b"PNG" * 100).decode()})[2]["erro"], "Envie a imagem em JPG.")

    # ---- leitura por IA (simulada)
    def test_ler_com_ia(self):
        st, _, r = self.s.post("/api/ia/ler", {"modo": "auto", "dica": "caixa", "texto": "gastei 64,90 no ifood"})
        self.assertEqual(st, 200)
        self.assertTrue(r["lancamentos"])
        self.assertEqual(r["entidade"], "ai_task.simulada")
        st, _, r = self.s.post("/api/ia/ler", {"modo": "auto", "dica": "invest", "texto": "cdb a 110% do cdi", "so_invest": True})
        self.assertEqual(r["lancamentos"], [], "do Novo investimento: só investimentos")
        self.assertEqual(self.s.post("/api/ia/ler", {"modo": "auto"})[2]["erro"], "Envie uma imagem, um PDF ou cole um texto.")
        self.assertEqual(self.s.post("/api/ia/ler", {"modo": "auto", "anexo": {"b64": "!!!"}})[2]["erro"], "Arquivo inválido.")
        self.assertEqual(self.s.post("/api/ia/ler", {"modo": "auto", "anexo": {"b64": base64.b64encode(b"GIF89a").decode()}})[2]["erro"], "Envie uma imagem (JPG, PNG ou WebP) ou um PDF.")

    def test_trazer_o_extrato(self):
        """1.200.0 (GE-R04): o arquivo do banco, sem IA e com ela desligada. O banco vem do arquivo, do código dele ou do nome do arquivo."""
        def manda(texto, nome="extrato.csv", antes=""):
            return self.s.post("/api/extrato", {"b64": antes + base64.b64encode(texto.encode()).decode(), "nome": nome})
        d = self.estado()
        self.estado(bancos=[{"id": "b1", "nome": "Banco Azul", "cor": "#1e6bb8", "contas": [{"id": "k1", "pessoa": "Ana"}]}, {"id": "b2", "nome": "Banco Lua", "cor": "#0a7f5a", "contas": []}],
                    ajustes=dict(d["ajustes"], ia=False))
        try:
            csv = "Data;Descrição;Valor\n02/11/2026;PADARIA MODELO;-12,50\n03/11/2026;PIX RECEBIDO BETO;80,00\n"
            st, _, r = manda(csv, "banco_azul_novembro.csv", "data:text/csv;base64,")
            self.assertEqual((st, r["investimentos"]), (200, []))
            self.assertEqual([(x["data"], x["descricao"], x["valor"], x["tipo"], x["banco"], x["cartao"]) for x in r["lancamentos"]],
                             [("2026-11-02", "PADARIA MODELO", 12.5, "despesa", "Banco Azul", False), ("2026-11-03", "PIX RECEBIDO BETO", 80, "receita", "Banco Azul", False)])
            self.assertEqual([x["banco"] for x in manda(csv)[2]["lancamentos"]], ["", ""], "nem o arquivo nem o nome dizem o banco")
            ofx = "OFXHEADER:100\n\n<OFX><SIGNONMSGSRSV1><SONRS><FI><ORG>BANCO LUA</FI></SONRS></SIGNONMSGSRSV1><BANKMSGSRSV1><STMTRS><BANKTRANLIST><STMTTRN><TRNTYPE>DEBIT<DTPOSTED>20261102<TRNAMT>-9.90<FITID>A1<MEMO>CAFE</STMTTRN></BANKTRANLIST></STMTRS></BANKMSGSRSV1></OFX>"
            self.assertEqual([(x["banco"].lower(), x["id_banco"]) for x in manda(ofx, "e.ofx")[2]["lancamentos"]], [("banco lua", "A1")])
            self.assertEqual(manda("%PDF-1.4")[0::2], (400, {"erro": "Esse arquivo é um PDF. No site do banco, escolha OFX ou CSV."}))
            for b64 in ("!!!", 5, ["a"]):
                self.assertEqual(self.s.post("/api/extrato", {"b64": b64})[0::2], (400, {"erro": "Arquivo inválido."}), b64)
            st, _, r = self.s.post("/api/extrato", {"b64": None})
            self.assertEqual((st, list(r)), (400, ["erro"]), "sem arquivo")
        finally:
            self.estado(bancos=d["bancos"], ajustes=d["ajustes"])

    def test_digitalizar_varias_paginas(self):
        antes = self.s.get("/api/ia/uso")[2]["today"]["images"]
        st, _, r = self.s.post("/api/ia/ler", {"modo": "auto", "dica": "caixa", "texto": "", "anexos": [{"b64": B64}, {"b64": B64}, {"b64": B64}]})
        self.assertEqual(st, 200, r)
        self.assertEqual(self.s.get("/api/ia/uso")[2]["today"]["images"], antes + 3, "o uso conta as 3 imagens")
        pdf = "data:application/pdf;base64," + base64.b64encode(b"%PDF-1.4 exemplo").decode()
        self.assertEqual(self.s.post("/api/ia/ler", {"modo": "auto", "anexos": [{"b64": B64}, {"b64": pdf}]})[2]["erro"], "Envie um PDF por vez.")
        st, _, r = self.s.post("/api/ia/ler", {"modo": "auto", "anexos": [{"b64": B64}] * 9})
        self.assertEqual(st, 200, "mais de 6: lê as 6 primeiras")

    def test_status_da_ia_e_da_fala(self):
        st, _, r = self.s.get("/api/ia/status")
        self.assertEqual(st, 200)
        self.assertIn("pronta", r)
        st, _, v = self.s.get("/api/voz/status")
        self.assertEqual((st, v["pronta"]), (200, True))
        self.assertTrue(self.s.get("/api/voz/status?novo=1")[2]["pronta"], "o Verificar de novo")
        st, _, t = self.s.pedir("POST", "/api/voz", b"\0\1" * 8000, {"Content-Type": "application/octet-stream"})
        self.assertEqual(st, 200, t)
        self.assertIn("mercado", t["texto"])
        st, _, t = self.s.pedir("POST", "/api/voz", b"\0" * 10, {"Content-Type": "application/octet-stream"})
        self.assertEqual(st, 400)
        self.assertIn("Não ouvi nada", t["erro"])

    def test_ia_desligada(self):
        d = self.estado()
        self.estado(ajustes=dict(d["ajustes"], ia=False))
        try:
            v = self.s.get("/api/voz/status")[2]
            self.assertEqual((v["pronta"], v["motivo"]), (False, "A IA está desligada em Mais › Configurações › Integrações."))
        finally:
            d = self.estado()
            self.estado(ajustes=dict(d["ajustes"], ia=True))

    # ---- bens e dicas
    def test_bens_sem_inventaria(self):
        st, _, b = self.s.get("/api/bens")
        self.assertEqual((st, b["ok"]), (200, False))
        self.assertIn("InventarIA não foi encontrado", b["motivo"])
        d = self.estado()
        self.estado(ajustes=dict(d["ajustes"], bens=False))
        self.assertEqual(self.s.get("/api/bens")[2], {"ok": False, "desligado": True})
        d = self.estado()
        self.estado(ajustes=dict(d["ajustes"], bens=True))

    def test_dicas(self):
        st, _, r = self.s.get("/api/dicas")
        self.assertEqual(st, 200)
        self.assertIsInstance(r, dict)
        st, _, r = self.s.post("/api/dicas/conferir")
        self.assertEqual(st, 200)
        self.assertIn("assinaturas", r)

    def test_atualizar_indices_e_bens(self):
        st, _, d = self.s.post("/api/indices/atualizar")
        self.assertEqual((st, d["indices"]["erro"]), (200, "Sem resposta do Banco Central"), "o Banco Central do teste não responde")
        st, _, b = self.s.post("/api/bens/atualizar")
        self.assertEqual((st, b["ok"]), (200, False))

    def test_falar(self):
        st, _, r = self.s.post("/api/voz", b"\0\1" * 8000, cabecalhos={"Content-Type": "audio/wav"})
        self.assertEqual(st, 200)
        self.assertTrue(r["texto"])
        st, _, r = self.s.post("/api/voz", b"\0" * 10, cabecalhos={"Content-Type": "audio/wav"})
        self.assertEqual(st, 400)
        self.assertTrue(r["erro"])

    def test_backup_com_imagens_ida_e_volta(self):
        _, _, f = self.s.post("/api/fotos", {"jpg": B64})
        self.estado(investimentos=[{"id": "ft", "nome": "Com imagem", "valor": 5, "indexador": "parado", "fotos": [f["arquivo"]]}])
        _, _, z = self.s.get("/api/export/zip")
        os.remove(os.path.join(self.s.dirs["data"], "fotos", f["arquivo"]))
        self.assertEqual(self.s.get("/fotos/" + f["arquivo"])[0], 404)
        st, _, d = self.s.pedir("POST", "/api/importar", z, {"X-Nome-Arquivo": "backup.zip"})
        self.assertEqual((st, d["investimentos"][0]["fotos"]), (200, [f["arquivo"]]))
        self.assertEqual(self.s.get("/fotos/" + f["arquivo"], cru=True)[2], JPG, "a imagem volta do backup")

    # ---- rotas que não existem
    def test_nao_encontrado(self):
        self.assertEqual(self.s.post("/api/nada")[0], 404)


class TestConexaoComOCronologIA(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.s = Servidor()
        with open(os.path.join(cls.s.dirs["share"], "integracao.json"), encoding="utf-8") as f:
            cls.arquivo = json.load(f)
        cls.chave = cls.arquivo["chave"]
        cls.auth = {"Authorization": f"Bearer {cls.chave}", "X-App": "CronologIA"}

    def test_o_arquivo_comeca_como_o_dos_outros_apps(self):
        self.assertEqual({k: self.arquivo[k] for k in ("app", "nome")}, {"app": "gerencia", "nome": "GerencIA"})
        self.assertRegex(self.arquivo["versao"], r"^\d+\.\d+\.\d+$")

    @classmethod
    def tearDownClass(cls):
        cls.s.parar()

    def test_o_caminho_do_atalho_no_celular(self):
        # fora do Home Assistant (o nome desta máquina), o /api/state não tem caminho
        self.assertIsNone(self.s.get("/api/state")[2].get("atalho"))

    def test_publica_o_endereco_e_a_chave(self):
        with open(os.path.join(self.s.dirs["share"], "integracao.json"), encoding="utf-8") as f:
            p = json.load(f)
        self.assertEqual((p["app"], p["url"]), ("gerencia", self.s.url))
        self.assertGreaterEqual(len(p["chave"]), 32)

    def test_a_depreciacao_dos_bens_para_o_inventaria(self):
        # 1.55.0: a perda por ano de cada categoria (a padrão e a mudada em Mais › Invest) vai no arquivo; sem Bens, sai
        ler = lambda: json.load(open(os.path.join(self.s.dirs["share"], "integracao.json"), encoding="utf-8"))
        self.assertEqual((ler()["depreciacao"]["eletronicos"], ler()["depreciacao"]["imoveis"]), (20, 0))
        _, _, d = self.s.get("/api/state")
        d["ajustes"]["bens_taxas"] = {"eletronicos": 30, "imoveis": -3}
        self.assertEqual(self.s.put("/api/state", d)[0], 200)
        try:
            self.assertEqual((ler()["depreciacao"]["eletronicos"], ler()["depreciacao"]["imoveis"], ler()["chave"]), (30, -3, self.chave), "a taxa mudada, a mesma chave")
            _, _, d = self.s.get("/api/state")
            d["ajustes"]["bens"] = False
            self.s.put("/api/state", d)
            self.assertNotIn("depreciacao", ler(), "sem Bens da casa, nada")
            self.assertEqual(ler()["recebimentos"], "/api/integracao/nova", "1.102.0: onde o InventarIA lança o que recebeu numa venda")
        finally:
            _, _, d = self.s.get("/api/state")
            d["ajustes"].update(bens=True, bens_taxas={})
            self.s.put("/api/state", d)
        self.assertEqual(ler()["depreciacao"]["eletronicos"], 20)

    def test_sem_chave_nao_entra(self):
        for cab in ({}, {"Authorization": "Bearer errada"}):
            st, _, r = self.s.get("/api/integracao/contas", cabecalhos=cab)
            self.assertEqual(st, 401)
            self.assertIn("Chave inválida", r["erro"])

    def test_assinaturas_so_os_nomes(self):
        """1.203.0: o OdisseIA pergunta quais assinaturas a casa paga: só os nomes, nunca valor, data, cartão ou quem paga."""
        with open(os.path.join(self.s.dirs["share"], "integracao.json"), encoding="utf-8") as f:
            self.assertEqual(json.load(f)["assinaturas"], "/api/integracao/assinaturas", "o arquivo diz que a rota existe")
        for cab in ({}, {"Authorization": "Bearer errada"}):
            self.assertEqual(self.s.get("/api/integracao/assinaturas", cabecalhos=cab)[0], 401)
        _, _, antes = self.s.get("/api/state")
        d = json.loads(json.dumps(antes))
        d["recorrencias"] += [
            {"id": "as1", "tipo": "despesa", "descricao": "Netflix Premium", "valor": 59.9, "dia": 12, "inicio": "2026-01", "conta": "cartao-azul", "pessoa": "Beto"},
            {"id": "as2", "tipo": "despesa", "descricao": "Clube do Livro", "valor": 71.35, "dia": 21, "inicio": "2026-01", "categoria": "c-assinaturas"},
            {"id": "as3", "tipo": "despesa", "descricao": "Disney+", "valor": 33.4, "dia": 9, "inicio": "2024-01", "fim": "2024-12"}]
        self.assertEqual(self.s.put("/api/state", d)[0], 200)
        try:
            st, _, r = self.s.get("/api/integracao/assinaturas", cabecalhos=self.auth)
            self.assertEqual((st, sorted(r)), (200, ["assinaturas", "versao"]))
            self.assertIn("Netflix Premium", r["assinaturas"])
            self.assertIn("Clube do Livro", r["assinaturas"])
            self.assertNotIn("Disney+", r["assinaturas"], "a cancelada sai")
            self.assertTrue(all(isinstance(x, str) for x in r["assinaturas"]), "uma lista de nomes, e mais nada")
            for nunca in ("59", "71", "35", "cartao", "Beto", "2026", "valor", "dia"):
                self.assertNotIn(nunca, json.dumps(r["assinaturas"], ensure_ascii=False), nunca)
        finally:
            _, _, d = self.s.get("/api/state")
            d["recorrencias"] = antes["recorrencias"]
            self.assertEqual(self.s.put("/api/state", d)[0], 200)

    def test_contas_pagar_desfazer_e_nova(self):
        st, _, r = self.s.post("/api/integracao/nova", {"descricao": "Conta de luz", "valor": 180.5, "vencimento": "2026-11-20"}, cabecalhos=self.auth)
        self.assertEqual(st, 200, r)
        cid = r["id"]
        st, _, lista = self.s.get("/api/integracao/contas?de=2026-11-01&ate=2026-11-30", cabecalhos=self.auth)
        self.assertEqual(st, 200)
        self.assertIn(cid, [c["id"] for c in lista["contas"]])
        self.assertTrue(lista["versao"])
        st, _, r = self.s.post("/api/integracao/pagar", {"id": cid, "valor": "190"}, cabecalhos=self.auth)
        self.assertEqual(st, 200)
        _, _, d = self.s.get("/api/state")
        luz = next(l for l in d["lancamentos"] if l["id"] == cid)
        self.assertEqual((luz["pago"], luz["valor"]), (True, 190.0))
        self.s.post("/api/integracao/desfazer", {"id": cid}, cabecalhos=self.auth)
        _, _, d = self.s.get("/api/state")
        self.assertFalse(next(l for l in d["lancamentos"] if l["id"] == cid)["pago"])
        self.assertEqual(self.s.get("/api/rev")[2]["integracao_ultimo"]["app"], "CronologIA", "o app mostra quem usou por último")

    def test_pagar_em_outro_dia(self):
        """1.199.0: a data do pagar, opcional: o dia em que a conta foi paga, de hoje até 60 dias atrás; o integracao.json diz que sabe."""
        with open(os.path.join(self.s.dirs["share"], "integracao.json"), encoding="utf-8") as f:
            self.assertIs(json.load(f)["paga_com_data"], True)
        hoje = date.today()
        dia = lambda n: (hoje + timedelta(days=n)).isoformat()  # noqa: E731
        cid = self.s.post("/api/integracao/nova", {"descricao": "Internet", "valor": 99.9, "vencimento": dia(5)}, cabecalhos=self.auth)[2]["id"]
        conta = lambda: next(l for l in self.s.get("/api/state")[2]["lancamentos"] if l["id"] == cid)  # noqa: E731
        for ruim in (dia(1), dia(-61), "25/12/2026", "2026-13-01", 7):
            with self.subTest(data=ruim):
                st, _, r = self.s.post("/api/integracao/pagar", {"id": cid, "data": ruim}, cabecalhos=self.auth)
                self.assertEqual((st, r["erro"]), (400, "O dia do pagamento vai de hoje até 60 dias atrás."))
        self.assertFalse(conta()["pago"], "nada mudou")
        self.assertEqual(self.s.post("/api/integracao/pagar", {"id": cid, "data": dia(-3)}, cabecalhos=self.auth)[0], 200)
        self.assertEqual((conta()["pago"], conta()["pago_em"], conta()["data"]), (True, dia(-3), dia(5)))
        self.assertEqual(self.s.post("/api/integracao/desfazer", {"id": cid, "data": "qualquer"}, cabecalhos=self.auth)[0], 200, "o desfazer não olha a data")
        self.assertEqual((conta()["pago"], "pago_em" in conta()), (False, False))
        self.s.post("/api/integracao/pagar", {"id": cid}, cabecalhos=self.auth)
        self.assertEqual(conta()["pago_em"], dia(0), "sem a data, hoje, como sempre foi")

    def test_o_aporte_pago_soma_no_investimento(self):
        """1.199.0: pelo CronologIA, como no Pagar do app: soma uma vez só, e o Desfazer tira."""
        _, _, d = self.s.get("/api/state")
        d["investimentos"] = [{"id": "i-sol", "nome": "CDB Sol", "valor": 10000, "indexador": "parado", "tipo": "cdb"}]
        d["lancamentos"].append({"id": "ap-1", "tipo": "despesa", "descricao": "Reserva", "valor": 500, "data": date.today().isoformat(), "pago": False, "aporte": True})
        self.assertEqual(self.s.put("/api/state", d)[0], 200)
        valor = lambda: next(i for i in self.s.get("/api/state")[2]["investimentos"] if i["id"] == "i-sol")["valor"]  # noqa: E731
        for _ in range(2):
            self.assertEqual(self.s.post("/api/integracao/pagar", {"id": "ap-1"}, cabecalhos=self.auth)[0], 200)
            self.assertEqual(valor(), 10500)
        l = next(x for x in self.s.get("/api/state")[2]["lancamentos"] if x["id"] == "ap-1")
        self.assertEqual((l["investimento"], l["aplicado"]), ("i-sol", 500), "fica guardado no lançamento")
        for _ in range(2):
            self.assertEqual(self.s.post("/api/integracao/desfazer", {"id": "ap-1"}, cabecalhos=self.auth)[0], 200)
            self.assertEqual(valor(), 10000)

    def test_erros(self):
        self.assertEqual(self.s.post("/api/integracao/pagar", {"id": "nada"}, cabecalhos=self.auth)[0], 404)
        st, _, r = self.s.post("/api/integracao/nova", {"descricao": ""}, cabecalhos=self.auth)
        self.assertEqual((st, r["erro"]), (400, "Coloque o nome da conta."))
        st, _, r = self.s.get("/api/integracao/contas?de=2026-01-01&ate=2028-01-01", cabecalhos=self.auth)
        self.assertEqual((st, r["erro"]), (400, "Período inválido."))
        self.assertEqual(self.s.get("/api/integracao/contas?de=ontem", cabecalhos=self.auth)[0], 400, "data ruim")

    def test_numero_que_nao_e_finito_e_recusado(self):
        """«inf», «nan» e 1e999 passavam (nan <= 0 é falso): o arquivo ficava com Infinity ou NaN, o JSON.parse da tela recusava e o
        app não abria mais. Uma rev ou um valor que não é número davam 500. Agora, 400, e nada muda."""
        _, _, antes = self.s.get("/api/state")
        nova = {"descricao": "Conta de luz", "vencimento": "2026-11-20"}
        for v in ("inf", "nan", "-inf", "1e999", [], {}):
            with self.subTest(v=v):
                st, _, r = self.s.post("/api/integracao/nova", dict(nova, valor=v), cabecalhos=self.auth)
                self.assertEqual((st, r["erro"]), (400, "Coloque o valor."))
        for v in ("inf", "nan", "1e999", [], {}, True):
            with self.subTest(pagar=v):
                st, _, r = self.s.post("/api/integracao/pagar", {"id": "v:r-x:2026-11", "valor": v}, cabecalhos=self.auth)
                self.assertEqual((st, r["erro"]), (400, "Valor inválido."))
        for corpo in (b'{"descricao": "Luz", "valor": NaN, "vencimento": "2026-11-20"}', b'{"descricao": "Luz", "valor": Infinity, "vencimento": "2026-11-20"}',
                      b'{"descricao": "Luz", "valor": 1e999, "vencimento": "2026-11-20"}'):
            with self.subTest(corpo=corpo):
                self.assertEqual(self.s.post("/api/integracao/nova", corpo, cabecalhos=self.auth)[0], 400)
        for rev in (None, [], {}, "abc", "1e999"):
            with self.subTest(rev=rev):
                st, _, r = self.s.put("/api/state", dict(antes, rev=rev))
                self.assertEqual((st, r["erro"]), (400, "rev inválida."))
        self.assertEqual(self.s.put("/api/state", b'{"rev": NaN}')[0], 400)
        for v in ([], "nan", "inf"):
            st, _, r = self.s.put("/api/indices", {"cdi": v})
            self.assertEqual((st, r["erro"]), (400, "Cdi inválido."))
        _, _, depois = self.s.get("/api/state")
        self.assertEqual(depois["rev"], antes["rev"], "nada mudou")
        self.assertEqual(self.s.get("/api/state")[0], 200, "e o estado abre")

    def test_os_avisos_do_inicio_vao_junto(self):
        # 1.61.0: os avisos do Início (aqui, uma foto pelo WhatsApp para conferir) e o endereço do app, para o Agora do CronologIA
        arq = os.path.join(self.s.dirs["data"], "emails.json")
        with open(arq, "w", encoding="utf-8") as f:
            json.dump({"itens": [{"id": "0123456789ab", "estado": "conferir", "origem": "whatsapp", "de": "Ana",
                                  "resultado": {"lancamentos": [{"tipo": "despesa", "valor": 42, "descricao": "Padaria"}]}},
                                 {"id": "0123456789ac", "estado": "feito", "origem": "whatsapp", "de": "Ana"}]}, f)
        try:
            _, _, r = self.s.get("/api/integracao/contas", cabecalhos=self.auth)
            self.assertEqual((r["avisos"], r["painel"]), ([], None), "sem a opção CorrerIA (nem e-mail), nada; fora do Home Assistant, sem endereço")
            _, _, d = self.s.get("/api/state")
            d["ajustes"]["correria"] = True
            self.s.put("/api/state", d)
            _, _, r = self.s.get("/api/integracao/contas", cabecalhos=self.auth)
            self.assertEqual([(a["titulo"], a["texto"], a["valor"]) for a in r["avisos"]], [("Enviado por Ana", "Pelo WhatsApp · 1 lançamento", 42.0)])
        finally:
            os.remove(arq)
            _, _, d = self.s.get("/api/state")
            d["ajustes"]["correria"] = False
            self.s.put("/api/state", d)

    def test_desligar_apaga_o_arquivo_e_fecha_a_porta(self):
        _, _, d = self.s.get("/api/state")
        d["ajustes"]["integracao"] = False
        self.assertEqual(self.s.put("/api/state", d)[0], 200)
        try:
            self.assertFalse(os.path.exists(os.path.join(self.s.dirs["share"], "integracao.json")))
            self.assertEqual(self.s.get("/api/integracao/contas", cabecalhos=self.auth)[0], 401)
        finally:
            _, _, d = self.s.get("/api/state")
            d["ajustes"]["integracao"] = True
            self.s.put("/api/state", d)
        self.assertTrue(os.path.exists(os.path.join(self.s.dirs["share"], "integracao.json")), "religou: volta o arquivo")


class TestDadosEstragados1192(unittest.TestCase):
    """1.192.0 (a revisão final, FA-X24): o gerencia.json que existe e não abre. O app volta sozinho à versão anterior mais nova que
    abre e conta; sem nenhuma, nada é gravado por cima, e os outros apps recebem o erro em vez de uma casa vazia."""

    def setUp(self):
        self.s = Servidor()
        self.addCleanup(self.s.parar)
        self.pasta = self.s.dirs["data"]
        self.arq = os.path.join(self.pasta, "gerencia.json")

    def gravar(self, **mudar):
        d = dict(self.s.get("/api/state")[2], **mudar)
        st, _, novo = self.s.put("/api/state", d)
        self.assertEqual(st, 200, novo)
        return novo

    def versao(self, nome, conteudo):
        os.makedirs(os.path.join(self.pasta, "versoes"), exist_ok=True)
        with open(os.path.join(self.pasta, "versoes", nome), "w", encoding="utf-8") as f:
            f.write(conteudo if isinstance(conteudo, str) else json.dumps(conteudo))

    def estragar(self, conteudo='{"rev": 7, "lancamentos": ['):
        with open(self.arq, "w", encoding="utf-8") as f:
            f.write(conteudo)

    def ruins(self):
        return sorted(f for f in os.listdir(self.pasta) if f.startswith("gerencia.json.ruim-"))

    def casa(self, nome):
        return {"rev": 3, "investimentos": [], "lancamentos": [{"id": "l1", "tipo": "despesa", "descricao": nome, "valor": 45.9,
                                                                "data": "2026-12-20", "categoria": "c-mercado", "pago": True}]}

    def test_volta_sozinho_a_versao_mais_nova_que_abre(self):
        self.gravar(categorias=[{"id": "c1", "nome": "Uma", "tipo": "despesa"}])
        shutil.rmtree(os.path.join(self.pasta, "versoes"), ignore_errors=True)
        self.versao("gerencia-20261220-080000-auto.json", self.casa("De domingo"))
        self.versao("gerencia-20261222-221000-auto.json", self.casa("De ontem"))
        self.versao("gerencia-20261223-090000-antes-de-importar.json", '{"rev": 9, "lanc')  # a mais nova também não abre
        self.versao("gerencia-20261223-091000-auto.json", '{"rev": 9}')  # abre, mas não é a casa
        for conteudo in ('{"rev": 7, "lancamentos": [', "", "\x00" * 40, "[1, 2]"):
            with self.subTest(conteudo=conteudo[:20]):
                antes = len(self.ruins())
                self.estragar(conteudo)
                d = self.s.get("/api/state")[2]
                self.assertEqual([l["descricao"] for l in d["lancamentos"]], ["De ontem"])
                self.assertEqual(d["dados"], {"voltou": "2026-12-22T22:10:00"})
                self.assertGreater(d["rev"], time.time() - 60, "maior que a de qualquer página aberta")
                with open(self.arq, encoding="utf-8") as f:
                    self.assertEqual(json.load(f)["lancamentos"][0]["descricao"], "De ontem", "já gravada como os dados de agora")
                self.assertEqual(len(self.ruins()), antes + 1)
                with open(os.path.join(self.pasta, self.ruins()[-1]), encoding="utf-8") as f:
                    self.assertIn(f.read(), ('{"rev": 7, "lancamentos": [', "", "\x00" * 40, "[1, 2]"), "o que não abria fica ao lado")
                time.sleep(1.05)  # a cópia leva o segundo no nome
        self.assertEqual(self.s.get("/api/rev")[2]["dados"], {"voltou": "2026-12-22T22:10:00"})
        # gravar de novo funciona, e o aviso fica até alguém tocar em Entendi
        self.assertEqual(self.gravar(categorias=[{"id": "c2", "nome": "Outra", "tipo": "despesa"}])["dados"], {"voltou": "2026-12-22T22:10:00"})
        self.assertEqual(self.s.post("/api/dados/entendi", {})[2], {"ok": True, "dados": {}})
        self.assertEqual((self.s.get("/api/state")[2]["dados"], self.s.get("/api/rev")[2]["dados"]), ({}, {}))
        self.assertEqual(len(self.ruins()), 4, "nada apaga as cópias")

    def test_o_aviso_vale_depois_de_reiniciar_e_sai_quando_os_dados_sao_trocados(self):
        shutil.rmtree(os.path.join(self.pasta, "versoes"), ignore_errors=True)
        self.versao("gerencia-20261222-221000-auto.json", self.casa("De ontem"))
        self.estragar()
        self.s.get("/api/state")
        self.assertTrue(os.path.exists(os.path.join(self.pasta, "voltou.json")), "num arquivo à parte")
        st, _, d = self.s.post("/api/versoes/restaurar", {"nome": "gerencia-20261222-221000-auto.json"})
        self.assertEqual((st, d["dados"]), (200, {}), "quem restaurou já escolheu")
        self.assertFalse(os.path.exists(os.path.join(self.pasta, "voltou.json")))

    def test_sem_versao_boa_nada_e_gravado_por_cima(self):
        d = self.gravar(ajustes=dict(self.s.get("/api/state")[2]["ajustes"], correria=True, integracao=True),
                        lancamentos=self.casa("Mercado")["lancamentos"])
        share = self.s.dirs["share"]
        with open(os.path.join(share, "correria.json"), encoding="utf-8") as f:
            chave_correria = json.load(f)["chave"]
        with open(os.path.join(share, "integracao.json"), encoding="utf-8") as f:
            chave = json.load(f)["chave"]
        shutil.rmtree(os.path.join(self.pasta, "versoes"), ignore_errors=True)
        self.versao("gerencia-20261222-221000-auto.json", "{")
        self.estragar()
        vazio = self.s.get("/api/state")[2]
        self.assertEqual((vazio["lancamentos"], vazio["dados"]), ([], {"nao_abriu": True}))
        self.assertEqual(self.s.get("/api/rev")[2]["dados"], {"nao_abriu": True})
        nao = "Não consegui abrir os dados guardados, e nada foi gravado. Restaure um backup ou importe um arquivo em Mais › Configurações › Dados."
        st, _, r = self.s.put("/api/state", dict(vazio, categorias=[]))
        self.assertEqual((st, r), (400, {"erro": nao, "codigo": "nao_abriu"}))
        for rota in ("json", "csv", "lancamentos", "zip"):
            self.assertEqual(self.s.get("/api/export/" + rota)[::2], (400, {"erro": nao, "codigo": "nao_abriu"}), rota)
        self.assertEqual(self.s.post("/api/backup", {})[::2], (400, {"erro": nao, "codigo": "nao_abriu"}), "o backup guardaria a casa vazia")
        for rota in ("relatorio", "relatorio?parte=1", "relatorio.pdf", "relatorio-oportunidades", "relatorio-oportunidades.pdf", "relatorio-graficos",
                     "relatorio-graficos.pdf"):
            self.assertEqual(self.s.get("/" + rota)[::2], (400, {"erro": nao, "codigo": "nao_abriu"}), rota + ": seria o relatório de uma casa vazia")
        self.assertEqual(self.s.post("/api/chat", {"texto": "Quanto gastei?"})[0], 400)
        # os outros apps: o erro, e não «nenhuma conta»; os arquivos deles ficam
        fora = "Os dados do GerencIA não abriram. No GerencIA, restaure um backup em Mais › Configurações › Dados."
        cab = {"Authorization": "Bearer " + chave, "X-App": "CronologIA"}
        self.assertEqual(self.s.get("/api/integracao/contas", cabecalhos=cab)[::2], (503, {"erro": fora}))
        for acao in ("pagar", "desfazer", "nova"):
            self.assertEqual(self.s.post("/api/integracao/" + acao, {"id": "l1"}, cabecalhos=cab)[::2], (503, {"erro": fora}), acao)
        st, _, r = self.s.post("/api/integracao/ferramentas", {"nome": "resumo", "argumentos": {}}, cabecalhos={"Authorization": "Bearer " + chave_correria})
        self.assertEqual((st, r["erro"]), (400, fora), "a IA de fora lê o porquê")
        self.assertEqual(sorted(f for f in os.listdir(share) if f.endswith(".json")), ["correria.json", "integracao.json"])
        with open(self.arq, encoding="utf-8") as f:
            self.assertEqual(f.read(), '{"rev": 7, "lancamentos": [', "o arquivo fica como estava")
        self.assertEqual(len(self.ruins()), 1, "uma cópia só, por mais que se leia")
        # importar traz a casa de volta, e tudo funciona de novo
        st, _, novo = self.s.pedir("POST", "/api/importar", json.dumps(d).encode(), {"X-Nome-Arquivo": "dados.json"})
        self.assertEqual((st, novo["dados"], [l["descricao"] for l in novo["lancamentos"]]), (200, {}, ["Mercado"]))
        self.assertEqual(self.s.get("/api/integracao/contas", cabecalhos=cab)[0], 200)
        self.assertEqual(self.gravar(categorias=[{"id": "c9", "nome": "Depois", "tipo": "despesa"}])["dados"], {})

    def test_o_estragado_nao_vira_versao(self):
        """O Importar e o Restaurar guardam a versão de antes: a do arquivo que não abre tiraria uma boa das três que ficam."""
        shutil.rmtree(os.path.join(self.pasta, "versoes"), ignore_errors=True)
        self.estragar()
        self.s.get("/api/state")
        self.s.pedir("POST", "/api/importar", json.dumps(self.casa("Importada")).encode(), {"X-Nome-Arquivo": "dados.json"})
        self.assertEqual(self.s.get("/api/versoes")[2], [])
        self.assertEqual(os.listdir(os.path.join(self.pasta, "versoes")) if os.path.isdir(os.path.join(self.pasta, "versoes")) else [], [])



if __name__ == "__main__":
    unittest.main()
