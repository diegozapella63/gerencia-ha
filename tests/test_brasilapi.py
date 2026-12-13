"""BrasilAPI (1.165.0; o dono: «a conta que vence num feriado vai para o próximo dia útil, junto com a regra do fim de
semana» e «a lista oficial dos bancos com o código, para escolher na hora de cadastrar e para reconhecer o banco num
extrato ou num PIX»): o brasilapi.py (feriados por ano e bancos guardados em /data, sem depender da internet), o que o
server.py faz com eles e as ferramentas do CorrerIA. A BrasilAPI é de mentira; os bancos cadastrados, inventados."""
import json
import os
import tempfile
import unittest
from datetime import date, datetime, timedelta
from unittest import mock

from tests.base import Servidor, ServidorFalso, importar_servidor, porta_fechada
S = importar_servidor()
import brasilapi as B  # noqa: E402
import calc  # noqa: E402
import ferramentas as F  # noqa: E402

FER_2026 = [{"date": k, "name": v, "type": "national", "weekday": ""} for k, v in calc.feriados_calculados(2026).items()]
BANCOS = ([{"ispb": "00000000", "name": "BCO DO BRASIL S.A.", "code": 1, "fullName": "Banco do Brasil S.A."},
           {"ispb": "00416968", "name": "BANCO INTER", "code": 77, "fullName": "Banco Inter S.A."},
           {"ispb": "00038166", "name": "Bacen", "code": None, "fullName": "Banco Central do Brasil"},
           {"ispb": "11111111", "name": "BCO DUPLICADO", "code": 77},
           {"ispb": "22222222", "name": "", "code": 999}, "lixo", {"code": True, "name": "X"},
           {"ispb": "62232889", "name": "BCO DAYCOVAL S.A", "code": 707, "fullName": "Banco Daycoval S.A."}]
          + [{"ispb": f"{90000000 + i}", "name": f"BCO TESTE {i} S.A.", "code": 800 + i} for i in range(25)])


class Base(unittest.TestCase):
    def setUp(self):
        self.pedidos = []
        self.fora = False

        def fer(ano):
            def rota(h, corpo):
                if self.fora:
                    return 500, {}
                return 200, [dict(x, date=f"{ano}" + x["date"][4:]) for x in FER_2026]
            return rota
        self.api = ServidorFalso({"/feriados/v1/2026": fer(2026), "/feriados/v1/2027": fer(2027),
                                  "/banks/v1": lambda h, c: (500, {}) if self.fora else (200, BANCOS)})
        self.dir = tempfile.mkdtemp()
        self.fer_arq, self.ban_arq = os.path.join(self.dir, "feriados.json"), os.path.join(self.dir, "bancos_br.json")
        self.lista, self.feriados = B.LISTA, calc.FERIADOS

    def tearDown(self):
        self.api.fechar()
        B.LISTA, calc.FERIADOS = self.lista, self.feriados

    def ler(self, arq):
        with open(arq, encoding="utf-8") as f:
            return json.load(f)


class TestFeriados(Base):
    def test_da_api(self):
        f = B.feriados_da_api(2026, base=self.api.url)
        self.assertEqual(f, calc.feriados_calculados(2026))
        self.assertIn("GerencIA", self.api.pedidos[0][2].get("User-Agent"), "com o nome do app: sem ele a BrasilAPI recusa")
        with self.assertRaises(B.Erro):
            B.feriados_da_api(2026, base=f"http://127.0.0.1:{porta_fechada()}")
        with mock.patch.object(B, "_get", return_value=[{"date": "2025-01-01", "name": "Outro ano"}, {"date": "2026-01-01"}]):
            with self.assertRaises(B.Erro):
                B.feriados_da_api(2026)

    def test_busca_uma_vez_por_ano_e_o_proximo_em_dezembro(self):
        self.assertEqual(B.anos_precisa(date(2026, 11, 30)), [2026])
        self.assertEqual(B.anos_precisa(date(2026, 12, 1)), [2026, 2027])
        self.assertEqual(B.atualizar_feriados(self.fer_arq, date(2026, 11, 5), base=self.api.url), [2026])
        self.assertEqual(calc.FERIADOS[2026]["2026-04-21"], "Tiradentes")
        self.assertEqual(B.atualizar_feriados(self.fer_arq, date(2026, 11, 6), base=self.api.url), [], "já tem o ano")
        self.assertEqual(len(self.api.pedidos), 1)
        self.assertEqual(B.atualizar_feriados(self.fer_arq, date(2026, 12, 2), base=self.api.url), [2027], "em dezembro, o ano que vem")
        self.assertEqual(sorted(self.ler(self.fer_arq)["anos"]), ["2026", "2027"])
        self.assertEqual(B.feriados_para_tela(date(2026, 12, 2)), {"2026": calc.FERIADOS[2026], "2027": calc.FERIADOS[2027]})
        calc.FERIADOS = {}
        self.assertEqual(sorted(B.carregar_feriados(self.fer_arq)), [2026, 2027], "o que ficou guardado volta ao abrir")

    def test_sem_internet_segue_pela_conta_e_espera_para_tentar_de_novo(self):
        self.fora = True
        calc.FERIADOS = {}
        self.assertEqual(B.atualizar_feriados(self.fer_arq, date(2026, 11, 5), base=self.api.url), [])
        self.assertIn("falhou_em", self.ler(self.fer_arq))
        self.assertEqual(calc.feriado(date(2026, 4, 21)), "Tiradentes", "a conta do calc.py")
        self.fora = False
        self.assertEqual(B.atualizar_feriados(self.fer_arq, date(2026, 11, 5), base=self.api.url), [], "espera TENTAR_HORAS")
        c = self.ler(self.fer_arq)
        c["falhou_em"] = (datetime.now() - timedelta(hours=B.TENTAR_HORAS + 1)).isoformat(timespec="seconds")
        B._gravar(self.fer_arq, c)
        self.assertEqual(B.atualizar_feriados(self.fer_arq, date(2026, 11, 5), base=self.api.url), [2026])
        self.assertNotIn("falhou_em", self.ler(self.fer_arq))

    def test_arquivo_ruim_e_anos_estranhos(self):
        with open(self.fer_arq, "w", encoding="utf-8") as f:
            f.write("{quebrado")
        self.assertEqual(B.carregar_feriados(self.fer_arq), {})
        B._gravar(self.fer_arq, {"anos": {"2026": {"2026-01-01": "Ano-novo"}, "abc": {"x": "y"}, "2027": {}, "2028": "x"}})
        self.assertEqual(B.carregar_feriados(self.fer_arq), {2026: {"2026-01-01": "Ano-novo"}})
        B._gravar(self.fer_arq, ["lista"])
        self.assertEqual(B.carregar_feriados(self.fer_arq), {})

    def test_proximos(self):
        calc.FERIADOS = {}
        self.assertEqual(B.proximos_feriados(date(2026, 12, 20), 3),
                         [(date(2026, 12, 25), "Natal"), (date(2027, 1, 1), "Confraternização mundial"), (date(2027, 2, 8), "Carnaval")])

    def test_o_servidor_manda_os_feriados_para_a_tela_e_busca_na_rotina(self):
        with mock.patch.object(S, "FERIADOS_ARQ", self.fer_arq), mock.patch.object(S, "BANCOS_BR_ARQ", self.ban_arq), \
                mock.patch.object(B, "BASE", self.api.url):
            S.brasilapi_atualizar()
            self.assertIn(date.today().year, calc.FERIADOS)
            self.assertGreater(len(B.LISTA), 20)
            with mock.patch.object(B, "atualizar_feriados", side_effect=OSError("disco cheio")):
                S.brasilapi_atualizar()  # só registra


class TestBancos(Base):
    def test_da_api(self):
        l = B.bancos_da_api(base=self.api.url)
        self.assertEqual(l[0], {"codigo": "001", "ispb": "00000000", "nome": "Banco do Brasil", "oficial": "BCO DO BRASIL S.A.", "comum": True})
        nu = B.por_codigo("077", l)
        self.assertEqual((nu["nome"], nu["oficial"], nu["ispb"]), ("Inter", "BANCO INTER", "00416968"), "o primeiro, o nome amigável")
        self.assertEqual(B.por_codigo("707", l)["nome"], "Banco Daycoval S.A", "o oficial arrumado")
        self.assertIsNone(B.por_codigo("999", l), "sem nome fica de fora")
        self.assertEqual([b["codigo"] for b in l], sorted(b["codigo"] for b in l))
        with mock.patch.object(B, "_get", return_value=BANCOS[:3]):
            with self.assertRaises(B.Erro):
                B.bancos_da_api()

    def test_arrumar(self):
        self.assertEqual(B._arrumar("BCO DO BRASIL S.A."), "Banco do Brasil S.A.")
        self.assertEqual(B._arrumar("PAGSEGURO INTERNET IP S.A."), "Pagseguro Internet IP S.A.")
        self.assertEqual(B._arrumar("BCO DA AMAZONIA E CIA"), "Banco da Amazonia e CIA")

    def test_uma_vez_por_mes(self):
        self.assertTrue(B.atualizar_bancos(self.ban_arq, base=self.api.url))
        self.assertEqual(B.LISTA[0]["oficial"], "BCO DO BRASIL S.A.")
        self.assertFalse(B.atualizar_bancos(self.ban_arq, base=self.api.url), "buscou há pouco")
        c = self.ler(self.ban_arq)
        c["buscado_em"] = (datetime.now() - timedelta(days=B.BANCOS_DIAS + 1)).isoformat(timespec="seconds")
        B._gravar(self.ban_arq, c)
        self.fora = True
        self.assertFalse(B.atualizar_bancos(self.ban_arq, base=self.api.url))
        self.assertTrue(self.ler(self.ban_arq)["bancos"], "a lista de antes fica")
        self.assertEqual(B.carregar_bancos(self.ban_arq)[0]["oficial"], "BCO DO BRASIL S.A.")
        self.assertFalse(B.atualizar_bancos(self.ban_arq, base=self.api.url), "falhou: espera")

    def test_sem_lista_vale_a_dos_comuns(self):
        self.assertEqual([b["nome"] for b in B.carregar_bancos(self.ban_arq)][:3], ["Banco do Brasil", "Banco do Nordeste", "Banestes"])
        B._gravar(self.ban_arq, {"bancos": [{"codigo": "1", "nome": "x"}, "x"]})
        self.assertEqual(len(B.carregar_bancos(self.ban_arq)), len(B.COMUNS))

    def test_procurar_e_achar(self):
        B.carregar_bancos(self.ban_arq)
        self.assertEqual(B.por_codigo("1")["nome"], "Banco do Brasil")
        self.assertEqual(B.por_codigo("00416968")["nome"], "Inter", "pelo ISPB")
        for ruim in ("", None, "1234", "abc"):
            self.assertIsNone(B.por_codigo(ruim))
        self.assertEqual(B.por_nome("inter")["codigo"], "077")
        self.assertEqual(B.por_nome("Inter da Ana")["codigo"], "077", "um comum dentro do nome")
        self.assertEqual(B.por_nome("Banco XP da Ana")["codigo"], "348", "o mais comprido")
        self.assertIsNone(B.por_nome("Banco Sol"))
        self.assertIsNone(B.por_nome(""))
        self.assertEqual([b["codigo"] for b in B.procurar("341")], ["341"])
        self.assertEqual(B.procurar("999"), [])
        self.assertEqual([b["nome"] for b in B.procurar("banco do")], ["Banco do Brasil", "Banco do Nordeste"])
        self.assertEqual(B.procurar(" "), [])

    def test_o_banco_cadastrado(self):
        B.carregar_bancos(self.ban_arq)
        cad = [{"id": "b1", "nome": "Banco Sol"}, {"id": "b2", "nome": "Inter da Ana"}, {"id": "b3", "nome": "Conta da Bia", "codigo": "001"}, "x"]
        self.assertEqual(B.cadastrado(cad, codigo="077")["id"], "b2", "sem código, pelo nome")
        self.assertEqual(B.cadastrado(cad, codigo="00000000")["id"], "b3", "pelo ISPB, o código guardado")
        self.assertEqual(B.cadastrado(cad, nome="Banco do Brasil")["id"], "b3")
        self.assertIsNone(B.cadastrado(cad, codigo="341"))
        self.assertIsNone(B.cadastrado(cad, nome="Banco Sol"), "fora da lista oficial: quem acha é o nome, na tela")
        self.assertIn("cadastrado como «Inter da Ana»", B.linha(B.por_codigo("077"), cad))


class TestNoServidor(Base):
    def setUp(self):
        super().setUp()
        B.LISTA = B.bancos_da_api(base=self.api.url)

    def test_banco_visto_pela_ia(self):
        d = {"bancos": [{"id": "b1", "nome": "Banco Coral", "codigo": "077"}, {"id": "b2", "nome": "Banco Sol"}]}
        v = lambda **it: S.banco_visto(it, d)  # noqa: E731
        self.assertEqual(v(banco="Banco Inter S.A.", banco_codigo="077"), "Banco Coral", "o código do PIX")
        self.assertEqual(v(banco="", banco_codigo="00416968"), "Banco Coral", "o ISPB")
        self.assertEqual(v(banco="BANCO INTER"), "Banco Coral", "o nome oficial")
        self.assertEqual(v(banco="BCO DO BRASIL S.A."), "Banco do Brasil", "sem cadastro: o nome da lista, para o + Banco")
        self.assertEqual(v(banco="Itaú", banco_codigo="001"), "Banco do Brasil", "o código vale mais que o nome")
        self.assertEqual(v(banco="Banco Sol"), "Banco Sol")
        self.assertEqual(v(banco="Cartão Lua", banco_codigo="999"), "Cartão Lua")
        itens = S.ia_limpar_caixa({"itens": [{"tipo": "receita", "descricao": "Pix da Bia", "valor": 50, "banco": "Financeira Lua S.A.",
                                              "banco_codigo": "0707"}]}, dict(d, categorias=[]))
        self.assertEqual(itens[0]["banco"], "Financeira Lua S.A.", "código com 4 dígitos não vale; o oficial completo não é o curto")
        itens = S.ia_limpar_caixa({"itens": [{"tipo": "receita", "descricao": "Pix da Bia", "valor": 50, "banco_codigo": "077"}]}, dict(d, categorias=[]))
        self.assertEqual(itens[0]["banco"], "Banco Coral")
        self.assertIn("banco_codigo", S.IA_REGRAS_CAIXA)
        self.assertIn("banco_codigo", S.IA_REGRAS_AUTO)

    def test_ferramentas(self):
        d = {"bancos": [{"id": "b1", "nome": "Conta Laranja", "codigo": "077", "contas": []}], "lancamentos": [], "recorrencias": [],
             "investimentos": [], "categorias": []}
        t, mudou = F.chamar("bancos_do_brasil", {"busca": "banco inter"}, d)
        self.assertFalse(mudou)
        self.assertEqual(t, "077 · Inter (BANCO INTER) · ISPB 00416968 · cadastrado como «Conta Laranja»")
        self.assertIn("001 · Banco do Brasil", F.chamar("bancos_do_brasil", {"busca": "00000000"}, d)[0])
        self.assertIn("Nenhum banco", F.chamar("bancos_do_brasil", {"busca": "Banco Sol"}, d)[0])
        t, _ = F.chamar("novo_banco", {"banco": "Banco do Brasil", "pessoa": "Beto"}, d)
        self.assertIn("(código 001)", t)
        self.assertEqual((d["bancos"][-1]["codigo"], d["bancos"][-1]["ispb"]), ("001", "00000000"))
        F.chamar("novo_banco", {"banco": "Conta do Beto", "codigo": "707"}, d)
        self.assertEqual(d["bancos"][-1]["codigo"], "707")
        F.chamar("novo_banco", {"banco": "Banco Coral"}, d)
        self.assertNotIn("codigo", d["bancos"][-1])
        with self.assertRaises(F.ErroFerramenta):
            F.chamar("novo_banco", {"banco": "Banco Lua", "codigo": "999"}, d)
        t, _ = F.chamar("editar_banco", {"banco": "Banco Coral", "codigo": "1"}, d)
        self.assertIn("código 001", t)
        t, _ = F.chamar("editar_banco", {"banco": "Banco Coral", "codigo": ""}, d)
        self.assertNotIn("codigo", d["bancos"][-1])
        self.assertEqual([b.get("codigo") for b in json.loads(F.chamar("cadastros", {}, d)[0])["bancos"]], ["077", "001", "707", None])
        self.assertIn("bancos_do_brasil", [f["nome"] for f in F.lista()])


class TestRotas(unittest.TestCase):
    """O servidor de verdade, com a BrasilAPI de mentira: os feriados guardados vão para a tela no /api/state e a lista dos
    bancos, no /api/bancos/lista."""

    @classmethod
    def setUpClass(cls):
        cls.api = ServidorFalso({f"/feriados/v1/{a}": (200, [dict(x, date=f"{a}" + x["date"][4:]) for x in FER_2026])
                                 for a in (date.today().year, date.today().year + 1)} | {"/banks/v1": (200, BANCOS)})
        cls.s = Servidor(env={"GERENCIA_BRASILAPI": cls.api.url})

    @classmethod
    def tearDownClass(cls):
        cls.s.parar()
        cls.api.fechar()

    def test_state_e_lista(self):
        import time
        for _ in range(100):  # a rotina busca logo ao subir
            if any(p[1] == "/banks/v1" for p in self.api.pedidos):
                break
            time.sleep(0.1)
        time.sleep(0.3)
        _, _, st = self.s.get("/api/state")
        self.assertEqual(st["feriados"][str(date.today().year)][f"{date.today().year}-12-25"], "Natal")
        _, _, l = self.s.get("/api/bancos/lista")
        nu = next(b for b in l["bancos"] if b["codigo"] == "077")
        self.assertEqual(nu, {"codigo": "077", "ispb": "00416968", "nome": "Inter", "oficial": "BANCO INTER", "comum": True})
