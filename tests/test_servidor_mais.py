"""server.py, o resto: índices do Banco Central, sensores no Home Assistant, dicas de economia (assinaturas,
página oficial, dólar), status da IA, imagens dos investimentos, backups, versões e a rotina (contra serviços de mentira)."""
import json
import re
import tempfile
import threading
import os
import time
import unittest
from unittest import mock
from datetime import date, timedelta

from tests.base import ServidorFalso, importar_servidor, porta_fechada, RAIZ, ler_pdf, lugares_pdf
S = importar_servidor()

FONTES = os.path.join(RAIZ, "tests", "e2e", "fixtures", "fontes")
JPG = b"\xff\xd8\xff\xe0" + b"\2" * 400 + b"\xff\xd9"


class Trocar:
    """Troca variáveis do server.py durante um teste e devolve as de antes no fim."""

    def __init__(self, caso, **mudar):
        self.antes = {k: getattr(S, k) for k in mudar}
        for k, v in mudar.items():
            setattr(S, k, v)
        caso.addCleanup(lambda: [setattr(S, k, v) for k, v in self.antes.items()])


def dados(**mais):
    d = S.vazio()
    d.update(mais)
    return d


# ---------------------------------------------------------------------------------------------------------------
class TestBancoCentral(unittest.TestCase):
    def setUp(self):
        S.salvar(S.vazio(), versao=False)

    def bcb(self, rotas):
        srv = ServidorFalso(rotas)
        self.addCleanup(srv.fechar)
        Trocar(self, BCB=srv.url + "/serie/{s}")
        return srv

    def test_atualiza_os_quatro(self):
        self.bcb({f"/serie/{s}/ultimos/1": (200, [{"data": "31/10/2026", "valor": v}]) for s, v in ((432, "15,00"), (4389, "14.90"), (13522, "0,35"), (226, "0.1234"))})
        d = S.atualizar_indices()
        ind = d["indices"]
        self.assertEqual((ind["selic"], ind["cdi"], ind["ipca"], ind["tr"]), (15.0, 14.9, 0.35, 0.1234))
        self.assertEqual((ind["fonte"], ind["erro"], ind["datas"]["cdi"]), ("bcb", None, "31/10/2026"))
        self.assertTrue(ind["atualizado_em"])
        self.assertEqual(S.ler()["indices"]["selic"], 15.0, "gravado")

    def test_sem_o_cdi_usa_a_selic_menos_0_10(self):
        self.bcb({"/serie/432/ultimos/1": (200, [{"data": "31/10/2026", "valor": "15"}])})
        ind = S.atualizar_indices()["indices"]
        self.assertEqual(ind["cdi"], 14.9)
        self.assertEqual(ind["erro"], "Faltou: cdi, ipca, tr")

    def test_tenta_o_periodo_quando_o_ultimo_falha(self):
        srv = self.bcb({"/serie/432": (200, [{"data": "30/10/2026", "valor": "14"}, {"data": "31/10/2026", "valor": "15"}])})
        self.assertEqual(S.bcb_ultimo(432), (15.0, "31/10/2026"), "o último da lista")
        self.assertIn("dataInicial=", srv.pedidos[-1][1])

    def test_banco_central_fora(self):
        Trocar(self, BCB=f"http://127.0.0.1:{porta_fechada()}/serie/{{s}}")
        antes = S.ler()["indices"]
        ind = S.atualizar_indices()["indices"]
        self.assertEqual(ind["erro"], "Sem resposta do Banco Central")
        self.assertEqual((ind["cdi"], ind["fonte"]), (antes["cdi"], antes["fonte"]), "fica com os de antes")
        with self.assertRaisesRegex(RuntimeError, "série 432"):
            S.bcb_ultimo(432)


# ---------------------------------------------------------------------------------------------------------------
class TestSensores(unittest.TestCase):
    def setUp(self):
        # 1.89.0: a publicação em segundo plano de um teste de antes (publicar_sensores_async) podia chegar a este Home
        # Assistant falso e trocar o estado que o teste confere (no GitHub, a próxima conta virou "unknown"): espera
        for t in threading.enumerate():
            if getattr(t, "_target", None) in (S.publicar_sensores, S._publicar_na_vez):
                t.join(10)
        self.ha = ServidorFalso({})
        self.ha.rotas = _Tudo200()
        self.addCleanup(self.ha.fechar)
        Trocar(self, TOKEN="token-teste", HA_API=self.ha.url, IA_MOCK=False)
        antes = dict(S._sensores)
        self.addCleanup(lambda: S._sensores.update(antes))
        S._sensores.update(ligado=None, faturas=set(), pub=set(), visto=0.0)  # 1.175.0: sem os mandados de um teste de antes
        uso = dict(S._uso_sensor)
        self.addCleanup(lambda: (S._uso_sensor.clear(), S._uso_sensor.update(uso)))
        S._uso_sensor.pop("apagado", None)

    def enviados(self, metodo):
        return {p[1].split("/states/")[1]: json.loads(p[3] or b"{}") for p in self.ha.pedidos if p[0] == metodo and "/states/" in p[1]}

    def test_sem_acesso_ao_home_assistant_nao_faz_nada(self):
        Trocar(self, TOKEN=None)
        S.publicar_sensores(dados())
        self.assertEqual(self.ha.pedidos, [])

    def test_desligado_apaga_os_sensores_uma_vez(self):
        S.publicar_sensores(dados())
        self.assertEqual(set(self.enviados("DELETE")), set(S.SENSORES))
        n = len(self.ha.pedidos)
        S.publicar_sensores(dados())
        self.assertEqual(len(self.ha.pedidos), n, "já apagados: não pede de novo")

    def test_ligado_publica_patrimonio_e_caixa(self):
        d = dados(investimentos=[{"id": "a", "valor": 1000, "indexador": "parado"}, {"id": "b", "valor": 300, "indexador": "parado", "titular": "terceiros", "terceiro": "Mãe"}],
                  lancamentos=[{"id": "l", "tipo": "receita", "valor": 200, "data": date.today().isoformat(), "pago": True}])
        d["ajustes"]["sensores"] = True
        Trocar(self, bens_estado=lambda d, forcar=False: {"ok": True, "hoje": 5000, "registrado": 6000, "perde_ano": 400, "n": 3})
        S.publicar_sensores(d)
        s = self.enviados("POST")
        p = s["sensor.gerencia_patrimonio"]
        self.assertEqual(p["state"], 1000, "o patrimônio é só o seu")
        self.assertEqual((p["attributes"]["de_terceiros"], p["attributes"]["com_terceiros"], p["attributes"]["com_bens"]), (300, 1300, 6000))
        self.assertEqual((p["attributes"]["unit_of_measurement"], p["attributes"]["device_class"]), ("BRL", "monetary"))
        self.assertEqual(s["sensor.gerencia_terceiros"]["attributes"]["por_pessoa"], {"Mãe": 300})
        self.assertEqual(s["sensor.gerencia_saldo_caixa"]["state"], 200)
        self.assertEqual(s["sensor.gerencia_bens"]["attributes"]["itens"], 3)
        self.assertEqual(self.ha.pedidos[0][2]["Authorization"], "Bearer token-teste")

    # 1.60.0: a próxima conta, a conta vencida e a fatura de cada cartão
    def test_contas_e_faturas(self):
        hoje = date.today()
        d = dados(bancos=[{"id": "b", "nome": "Banco Azul", "contas": [{"id": "c1", "pessoa": "Ana", "cartao": True, "fechamento": 5, "vencimento": 10, "limite": 2000}]}],
                  lancamentos=[{"id": "l", "tipo": "despesa", "descricao": "Luz", "valor": 150, "data": (hoje + timedelta(days=3)).isoformat(), "pago": False},
                               {"id": "k", "tipo": "despesa", "descricao": "Mercado", "valor": 500, "data": hoje.isoformat(), "conta": "c1", "cartao": True, "pago": False}])
        d["ajustes"]["sensores"] = True
        S.publicar_sensores(d)
        s = self.enviados("POST")
        self.assertEqual((s["sensor.gerencia_proxima_conta"]["state"], s["sensor.gerencia_proxima_conta"]["attributes"]["dias"]), (150, 3))
        self.assertEqual(s["binary_sensor.gerencia_conta_vencida"]["state"], "off")
        f = s["sensor.gerencia_fatura_banco_azul_ana"]
        self.assertEqual((f["state"], f["attributes"]["uso_limite"]), (500, 25.0))
        self.assertEqual(S._sensores["faturas"], {"sensor.gerencia_fatura_banco_azul_ana"})
        # o cartão mudou de nome: o sensor de antes some
        d["bancos"][0]["contas"][0]["pessoa"] = "Beto"
        S.publicar_sensores(d)
        self.assertIn("sensor.gerencia_fatura_banco_azul_ana", self.enviados("DELETE"))
        self.assertIn("sensor.gerencia_fatura_banco_azul_beto", self.enviados("POST"))
        # desligado: os de todos os cartões somem
        self.ha.pedidos.clear()
        d["ajustes"]["sensores"] = False
        S.publicar_sensores(d)
        self.assertEqual(set(self.enviados("DELETE")), set(S.SENSORES) | {"sensor.gerencia_fatura_banco_azul_beto"})
        self.assertEqual(S._sensores["faturas"], set())

    def test_uma_publicacao_de_cada_vez_e_a_mais_nova_vence(self):
        """Cada salvar publica numa thread: duas ao mesmo tempo mexiam juntas no _sensores (as faturas, o ligado), e a de
        dados mais velhos que chegava depois deixava o Home Assistant com eles. Agora uma espera a outra, e a velha que
        chega depois da nova não publica."""
        vistos, dentro, junto = [], [0], []
        segura = threading.Event()

        def publicar(d):
            dentro[0] += 1
            junto.append(dentro[0])
            if d["n"] == 1:
                segura.wait(5)
            vistos.append(d["n"])
            dentro[0] -= 1
        Trocar(self, publicar_sensores=publicar)
        antes = dict(S._sensores)
        S.publicar_sensores_async({"n": 1})
        S.publicar_sensores_async({"n": 2})
        time.sleep(0.2)
        segura.set()
        for t in threading.enumerate():
            if getattr(t, "_target", None) is S._publicar_na_vez:
                t.join(10)
        self.assertEqual(max(junto), 1, "nunca duas ao mesmo tempo")
        self.assertEqual(vistos[-1], 2, "a última publicada é a dos dados mais novos")
        # a velha chegando depois da nova: não publica
        vistos.clear()
        vez = S._sensores["vez"]
        S._publicar_na_vez({"n": 3}, vez)
        S._publicar_na_vez({"n": 4}, vez - 1)
        self.assertEqual(vistos, [3])
        self.assertEqual(S._sensores["publicada"], vez)
        self.assertGreater(S._sensores["vez"], antes["vez"])

    def test_home_assistant_recusando_para_no_primeiro(self):
        self.ha.rotas = _Tudo(500)
        d = dados()
        d["ajustes"]["sensores"] = True
        S.publicar_sensores(d)
        self.assertEqual(len([p for p in self.ha.pedidos if p[0] == "POST"]), 1)

    # 1.175.0 (a revisão _revisao/sensores.md; o dono: «pode seguir em todas sim»)
    def test_fim_do_mes_e_renda_comprometida(self):
        """SE-GE1 e SE-GE2: os mesmos números do saldo_previsto_mes e do renda_comprometida_pct do indicadores."""
        hoje = date.today()
        d = dados(lancamentos=[{"id": "r", "tipo": "receita", "descricao": "Salário", "valor": 1000, "data": hoje.isoformat(), "pago": True},
                               {"id": "a", "tipo": "despesa", "descricao": "Aluguel", "valor": 1600, "data": hoje.isoformat(), "pago": False}])
        d["ajustes"]["sensores"] = True
        S.publicar_sensores(d)
        s = self.enviados("POST")
        f, a = s["sensor.gerencia_saldo_previsto_mes"], s["sensor.gerencia_saldo_previsto_mes"]["attributes"]
        ind = {x["id"]: x for x in S.graficos.indicadores(d, hoje)["itens"]}
        self.assertEqual(f["state"], ind["saldo_previsto_mes"]["valor"])
        self.assertLess(f["state"], 0)
        self.assertEqual((a["negativo_em"], a["entra"], a["sai"], a["mes"]), (hoje.isoformat(), 1000, 1600, S.calc.comp_ym(d, hoje)))
        self.assertEqual((a["friendly_name"], a["unit_of_measurement"], a["device_class"], a["icon"]), ("GerencIA: fim do mês", "BRL", "monetary", "mdi:cash-minus"))
        self.assertNotIn("state_class", a, "não é um total que só cresce")
        r = s["sensor.gerencia_renda_comprometida"]
        self.assertEqual(r["state"], 0, "renda sem fixos: nada comprometido")
        self.assertEqual(S.sensores_do_mes(dados(), hoje)["sensor.gerencia_renda_comprometida"]["state"], "unknown", "sem movimento: sem a porcentagem")
        self.assertEqual((r["attributes"]["unit_of_measurement"], r["attributes"]["state_class"], r["attributes"]["friendly_name"]),
                         ("%", "measurement", "GerencIA: renda comprometida"))
        # o caixa positivo: sem o negativo_em
        d["lancamentos"][1]["valor"] = 100
        a = S.sensores_do_mes(d, hoje)["sensor.gerencia_saldo_previsto_mes"]["attributes"]
        self.assertEqual((a["negativo_em"], a["icon"]), (None, "mdi:cash-plus"))

    def test_renda_comprometida_com_fixos(self):
        hoje = date.today()
        ini = (hoje.replace(day=1) - timedelta(days=62)).isoformat()[:7]
        d = dados(recorrencias=[{"id": "f1", "tipo": "receita", "descricao": "Salário", "valor": 5000, "dia": 1, "inicio": ini, "freq": "mensal"},
                                {"id": "f2", "tipo": "despesa", "descricao": "Aluguel", "valor": 2000, "dia": 1, "inicio": ini, "freq": "mensal"}])
        r = S.sensores_do_mes(d, hoje)["sensor.gerencia_renda_comprometida"]
        g = S.graficos.dados(d, hoje)["renda"]
        self.assertEqual(r["state"], 40.0, "2.000 de 5.000")
        self.assertEqual((r["state"], r["attributes"]["sinal"], r["attributes"]["detalhe"]), (g["pct"], g["sinal"], S.graficos.texto_renda(g) or None))

    def test_last_reset_no_comeco_do_mes(self):
        """SE-GE3: o que entrou e o que saiu no mês levam o começo do mês do caixa no last_reset."""
        d = dados()
        d["ajustes"]["sensores"] = True
        S.publicar_sensores(d)
        s = self.enviados("POST")
        ini = S.calc.caixa(d)["inicio"]
        for ent in ("sensor.gerencia_entradas_mes", "sensor.gerencia_saidas_mes"):
            lr = s[ent]["attributes"]["last_reset"]
            self.assertTrue(lr.startswith(ini + "T00:00:00"), lr)
            self.assertEqual(s[ent]["attributes"]["state_class"], "total")
        self.assertNotIn("last_reset", s["sensor.gerencia_saldo_caixa"]["attributes"])

    def test_nomes_com_dois_pontos(self):
        """SE-VA3: «GerencIA: nome», como nos outros apps."""
        d = dados(bancos=[{"id": "b", "nome": "Banco Azul", "contas": [{"id": "c1", "pessoa": "Ana", "cartao": True, "fechamento": 5, "vencimento": 10}]}])
        d["ajustes"]["sensores"] = True
        S.publicar_sensores(d)
        nomes = {e: c["attributes"]["friendly_name"] for e, c in self.enviados("POST").items()}
        self.assertTrue(all(n.startswith("GerencIA: ") for n in nomes.values()), nomes)
        self.assertEqual(nomes["sensor.gerencia_patrimonio"], "GerencIA: patrimônio")

    def test_volta_depois_do_home_assistant_reiniciar(self):
        """SE-VA2: a cada 5 minutos, um GET do primeiro mandado; o 404 manda todos de novo na hora."""
        d = dados()
        d["ajustes"]["sensores"] = True
        Trocar(self, ler=lambda: d, publicar_uso_sensor=lambda: None)
        S._sensores["visto"] = 0.0
        self.assertFalse(S.rodada_sensores(agora=1000.0), "nada mandado: nem pergunta")
        self.assertEqual(self.ha.pedidos, [])
        S.publicar_sensores(d)
        self.assertEqual(S.sensores_mandados()[0], "binary_sensor.gerencia_conta_vencida")
        self.ha.pedidos.clear()
        self.assertFalse(S.rodada_sensores(agora=1100.0), "antes dos 5 minutos")
        self.assertEqual(self.ha.pedidos, [])
        self.assertFalse(S.rodada_sensores(agora=1400.0), "está lá: nada")
        self.assertEqual([p[:2] for p in self.ha.pedidos], [("GET", "/states/binary_sensor.gerencia_conta_vencida")])
        self.ha.rotas = _Tudo(404)  # o Home Assistant reiniciou
        mandou = []
        Trocar(self, publicar_sensores_async=mandou.append)
        self.assertTrue(S.rodada_sensores(agora=1800.0))
        self.assertEqual(mandou, [d])
        d["ajustes"]["sensores"] = False
        self.assertFalse(S.rodada_sensores(agora=2200.0), "desligados entre uma volta e outra: não manda")
        Trocar(self, HA_API=f"http://127.0.0.1:{porta_fechada()}")
        d["ajustes"]["sensores"] = True
        self.assertFalse(S.rodada_sensores(agora=2600.0), "fora do ar: a volta seguinte vê")
        Trocar(self, TOKEN=None)
        self.assertFalse(S.rodada_sensores(agora=9000.0))

    def test_desligar_esquece_os_mandados(self):
        d = dados()
        d["ajustes"]["sensores"] = True
        S.publicar_sensores(d)
        self.assertIn("sensor.gerencia_saldo_previsto_mes", S.sensores_mandados())
        d["ajustes"]["sensores"] = False
        S.publicar_sensores(d)
        self.assertEqual(S.sensores_mandados(), [])
        self.assertIn("sensor.gerencia_renda_comprometida", self.enviados("DELETE"))

    def test_o_laco_chama_a_rodada_e_segue_com_erro(self):
        voltas = []

        def rodada():
            voltas.append(1)
            if len(voltas) == 1:
                raise RuntimeError("falhou")
            raise SystemExit  # para o laço no teste
        Trocar(self, rodada_sensores=rodada)
        with mock.patch.object(S.time, "sleep"), mock.patch.object(S, "log") as log:
            with self.assertRaises(SystemExit):
                S.laco_sensores()
        self.assertEqual(len(voltas), 2)
        log.assert_called_once()


class _Tudo:
    """Rotas que respondem tudo com o mesmo status."""

    def __init__(self, status):
        self.status = status

    def get(self, caminho, padrao=None):
        return (self.status, {"ok": self.status < 400})


def _Tudo200():
    return _Tudo(200)


# ---------------------------------------------------------------------------------------------------------------
class TestAssinaturasDoUsuario(unittest.TestCase):
    HOJE = date(2026, 11, 2)

    def subs(self, recorrencias=(), lancamentos=()):
        return S.assinaturas_do_usuario(dados(recorrencias=list(recorrencias), lancamentos=list(lancamentos)), hoje=self.HOJE)

    def test_fixos(self):
        s = self.subs(recorrencias=[
            {"id": "r1", "tipo": "despesa", "descricao": "Spotify Família", "valor": 40.9, "dia": 22, "conta": "k", "cartao": True},
            {"id": "r2", "tipo": "despesa", "descricao": "Aluguel", "valor": 2000},
            {"id": "r3", "tipo": "despesa", "descricao": "Deezer", "valor": 20, "fim": "2026-12"},
            {"id": "r4", "tipo": "receita", "descricao": "Spotify (reembolso)", "valor": 10}])
        self.assertEqual([(x["servico"], x["origem"], x["valor"], x["dia"], x["cartao"]) for x in s], [("spotify", "fixo", 40.9, 22, True)])

    def test_ja_no_anual_nao_repete_o_mensal(self):
        s = self.subs(recorrencias=[{"id": "a", "descricao": "Nabu Casa anual", "valor": 325, "freq": "anual"}, {"id": "m", "descricao": "Nabu Casa", "valor": 32.5}])
        self.assertEqual([(x["rid"], x["freq_anual"]) for x in s], [("a", True)])

    def test_cobrancas_que_se_repetem(self):
        l = lambda d, v, desc="Claude.ai": {"tipo": "despesa", "descricao": desc, "valor": v, "data": d}
        s = self.subs(lancamentos=[l("2026-09-05", 110), l("2026-10-05", 112), l("2026-11-01", 111)])
        self.assertEqual([(x["servico"], x["origem"], x["valor"], x["dia"]) for x in s], [("claude", "lancamentos", 111, 1)])
        self.assertEqual(self.subs(lancamentos=[l("2026-10-05", 110), l("2026-10-25", 110)]), [], "um mês só: não dá para saber")
        self.assertEqual(self.subs(lancamentos=[l("2026-09-05", 110), l("2026-10-05", 300)]), [], "valores muito diferentes")
        self.assertEqual(self.subs(lancamentos=[l("2026-01-05", 110), l("2026-02-05", 110)]), [], "mais de 100 dias atrás")
        coberto = self.subs(recorrencias=[{"id": "r", "descricao": "Claude", "valor": 110}], lancamentos=[l("2026-09-05", 110), l("2026-10-05", 110)])
        self.assertEqual([x["origem"] for x in coberto], ["fixo"], "já tem o fixo: as cobranças não contam de novo")


class TestFonteOficial(unittest.TestCase):
    def setUp(self):
        Trocar(self, FONTES_MOCK=FONTES, IA_MOCK=True)

    def test_pagina_conferida(self):
        f = S.conferir_fonte(S.assinaturas.POR_ID["spotify"], dados())
        self.assertEqual(f["status"], "ok")
        self.assertIn("Premium Individual", [p["plano"] for p in f["planos"]])
        self.assertEqual(f["conferido"], date.today().isoformat())

    def test_preco_inventado_pela_ia_e_recusado(self):
        f = S.conferir_fonte(S.assinaturas.POR_ID["claude"], dados())
        p = f["planos"][0]
        self.assertEqual((p["mensal"], p["anual"], p["anual_recusado"]), (20.0, 0.0, True), "o anual que a página não mostra sai")
        Trocar(self, DICAS_SIMULADAS={"claude": {"planos": [{"plano": "Pro", "moeda": "USD", "mensal": 19, "trecho_mensal": "$19 por mês"}]}})
        self.assertEqual(S.conferir_fonte(S.assinaturas.POR_ID["claude"], dados())["status"], "nao_confere", "nada confere")
        Trocar(self, DICAS_SIMULADAS={"claude": "não é JSON"})
        self.assertEqual(S.conferir_fonte(S.assinaturas.POR_ID["claude"], dados())["status"], "erro_ia")

    def test_sem_pagina_sem_precos_e_sem_ia(self):
        self.assertEqual(S.conferir_fonte(S.assinaturas.POR_ID["deezer"], dados())["status"], "sem_acesso", "sem a página de teste")
        vazia = S.assinaturas.POR_ID["deezer"]
        pasta = os.path.join(S.DATA_DIR, "fontes-vazias")
        os.makedirs(pasta, exist_ok=True)
        with open(os.path.join(pasta, "deezer.html"), "w") as f:
            f.write("<html><body>Planos em breve</body></html>")
        Trocar(self, FONTES_MOCK=pasta)
        self.assertEqual(S.conferir_fonte(vazia, dados())["status"], "sem_precos")
        Trocar(self, FONTES_MOCK=FONTES)
        d = dados()
        d["ajustes"]["ia"] = False
        self.assertEqual(S.conferir_fonte(S.assinaturas.POR_ID["spotify"], d)["status"], "ia_desligada")
        Trocar(self, IA_MOCK=False, TOKEN=None)
        self.assertEqual(S.conferir_fonte(S.assinaturas.POR_ID["spotify"], dados())["status"], "sem_ia")

    def test_velha(self):
        hoje = date.today()
        f = lambda dias, status="ok": {"conferido": (hoje - timedelta(days=dias)).isoformat(), "status": status}
        self.assertTrue(S._velha(None))
        self.assertTrue(S._velha({"conferido": "ontem"}))
        self.assertFalse(S._velha(f(29)))
        self.assertTrue(S._velha(f(30)), "confere de novo a cada 30 dias")
        self.assertFalse(S._velha(f(0, "sem_acesso")))
        self.assertTrue(S._velha(f(1, "sem_acesso")), "o que deu errado tenta de novo no dia seguinte")
        self.assertFalse(S._velha(f(0), forcar=True), "Conferir agora: o de hoje já basta")
        self.assertTrue(S._velha(f(1), forcar=True))

    def test_dolar(self):
        Trocar(self, DOLAR_FIXO=None)
        hoje = date.today().isoformat()
        self.assertEqual(S.dolar_atual({"dolar": {"valor": 5.1, "buscado": hoje}})["valor"], 5.1, "o de hoje, guardado")
        srv = ServidorFalso({"/serie/1/ultimos/1": (200, [{"data": "31/10/2026", "valor": "5,4321"}])})
        self.addCleanup(srv.fechar)
        Trocar(self, BCB=srv.url + "/serie/{s}")
        self.assertEqual(S.dolar_atual({}), {"valor": 5.4321, "data": "31/10/2026", "buscado": hoje})
        Trocar(self, BCB=f"http://127.0.0.1:{porta_fechada()}/{{s}}")
        self.assertEqual(S.dolar_atual({"dolar": {"valor": 5.0, "buscado": "2026-01-01"}}), {"valor": 5.0, "buscado": hoje}, "fora do ar: o último que tinha")
        Trocar(self, DOLAR_FIXO="5.04")
        self.assertEqual(S.dolar_atual({})["valor"], 5.04)


class TestDicasEstado(unittest.TestCase):
    def setUp(self):
        Trocar(self, FONTES_MOCK=FONTES, IA_MOCK=True, DOLAR_FIXO="5.04")
        self.d = dados(recorrencias=[
            {"id": "r-sp", "tipo": "despesa", "descricao": "Spotify", "valor": 23.9, "dia": 22},
            {"id": "r-nabu", "tipo": "despesa", "descricao": "Nabu Casa", "valor": 35.1, "dia": 9},
            {"id": "r-ms", "tipo": "despesa", "descricao": "Microsoft 365 anual", "valor": 599, "freq": "anual", "inicio": "2026-03"}])
        S.salvar(self.d, versao=False)
        if os.path.exists(S.DICAS_ARQ):
            os.remove(S.DICAS_ARQ)

    def test_desligadas(self):
        self.d["ajustes"]["dicas"] = False
        r = S.dicas_estado(self.d)
        self.assertEqual((r["desligadas"], r["dicas"]), (True, []))
        self.assertIn("Spotify", r["catalogo"])

    def test_confere_na_origem_e_mostra_a_economia(self):
        S._conferindo.set()
        S._conferir(False)  # roda direto (no app, numa linha separada)
        self.assertFalse(S._conferindo.is_set())
        cache = S.dicas_ler()
        self.assertEqual(sorted(cache["fontes"]), ["nabucasa", "spotify"], "o anual já não precisa conferir")
        r = S.dicas_estado(self.d, disparar=False)
        st = {a["servico"]: a["status"] for a in r["assinaturas"]}
        self.assertEqual(st, {"spotify": "ok", "nabucasa": "ok", "microsoft365": "ja_anual"})
        self.assertEqual([x["servico"] for x in r["dicas"]], ["nabucasa", "spotify"], "a maior economia primeiro")
        sp = next(x for x in r["dicas"] if x["servico"] == "spotify")
        self.assertEqual((sp["preco_anual"], sp["dominio"], sp["economia_ano"]), (239.0, "spotify.com", round(12 * 23.9 * (1 - 239 / (12 * 23.9)), 2)))

    def test_pendente_vira_conferindo(self):
        S._conferindo.set()
        try:
            r = S.dicas_estado(self.d, disparar=False)
        finally:
            S._conferindo.clear()
        self.assertEqual({a["status"] for a in r["assinaturas"] if a["servico"] != "microsoft365"}, {"conferindo"})
        self.assertTrue(r["conferindo"])

    # (era bug até a 1.28.0: com a IA ligada de novo, cada assinatura dizia "A IA está desligada…" até o dia seguinte)
    def test_visto_com_a_ia_desligada_e_ligada_de_novo(self):
        self.d["ajustes"]["ia"] = False
        S.salvar(self.d, versao=False)
        S._conferindo.set()
        S._conferir(False)
        sp = lambda r: next(a for a in r["assinaturas"] if a["servico"] == "spotify")
        self.assertEqual(sp(S.dicas_estado(self.d, disparar=False))["status"], "ia_desligada")
        self.d["ajustes"]["ia"] = True
        self.assertEqual({k: sp(S.dicas_estado(self.d, disparar=False))[k] for k in ("status", "texto")},
                         {"status": "pendente", "texto": "Falta conferir."})

    def test_disparar_confere_em_segundo_plano(self):
        S.dicas_estado(self.d)
        for _ in range(100):
            if not S._conferindo.is_set() and S.dicas_ler().get("fontes"):
                break
            time.sleep(0.05)
        self.assertEqual(sorted(S.dicas_ler()["fontes"]), ["nabucasa", "spotify"])


# ---------------------------------------------------------------------------------------------------------------
class TestStatusDaIA(unittest.TestCase):
    def setUp(self):
        self.estados = [{"entity_id": "ai_task.texto", "attributes": {"friendly_name": "IA de texto", "supported_features": 1}},
                        {"entity_id": "ai_task.google", "attributes": {"friendly_name": "Google", "supported_features": 3}},
                        {"entity_id": "light.sala", "attributes": {}}]
        self.ha = ServidorFalso({"/states": lambda h, c: (200, self.estados)})
        self.addCleanup(self.ha.fechar)
        Trocar(self, TOKEN="t", HA_API=self.ha.url, IA_MOCK=False)

    def test_entidades_com_imagem_primeiro(self):
        self.assertEqual(S.ia_entidades(), [{"id": "ai_task.google", "nome": "Google", "imagens": True}, {"id": "ai_task.texto", "nome": "IA de texto", "imagens": False}])

    def test_status(self):
        d = dados()
        self.assertTrue(S.ia_status(d)["pronta"])
        d["ajustes"]["ia_entidade"] = "ai_task.texto"
        self.assertTrue(S.ia_status(d)["pronta"], "a escolhida existe")
        d["ajustes"]["ia_entidade"] = "ai_task.sumiu"
        st = S.ia_status(d)
        self.assertEqual((st["pronta"], st["motivo"]), (False, "A IA escolhida não está mais no Home Assistant."))
        d["ajustes"].update(ia_entidade="ai_task.texto", ia_fotos="ai_task.google", ia_pesquisa="ai_task.sumiu")
        self.assertFalse(S.ia_status(d)["pronta"], "1.76.0: a de pesquisar saiu do Home Assistant")
        d["ajustes"]["ia_pesquisa"] = ""
        st = S.ia_status(d)
        self.assertEqual((st["pronta"], st["selecionada"]), (True, "ai_task.texto"), "a selecionada é a de conversar")
        self.assertEqual((S.ia_ent(d), S.ia_ent(d, "fotos"), S.ia_ent(d, "pesquisa")), ("ai_task.texto", "ai_task.google", "ai_task.texto"),
                         "a de pesquisar vazia é a de conversar")
        self.estados = self.estados[:1]
        d["ajustes"].update(ia_entidade="", ia_fotos="")
        self.assertFalse(S.ia_status(d)["pronta"], "só IA de texto: não lê imagens")
        self.estados = []
        self.assertIn("Nenhuma IA configurada", S.ia_status(d)["motivo"])
        d["ajustes"]["ia"] = False
        self.assertEqual(S.ia_status(d)["motivo"], "A IA está desligada.")

    def test_fora_do_home_assistant_e_erro(self):
        d = dados()
        Trocar(self, TOKEN=None)
        self.assertIn("Fora do Home Assistant", S.ia_status(d)["motivo"])
        self.assertFalse(S.ia_disponivel(d))
        Trocar(self, TOKEN="t", HA_API=f"http://127.0.0.1:{porta_fechada()}")
        self.assertEqual(S.ia_status(d)["motivo"], "O Home Assistant não respondeu. Espere um pouco e tente de novo.")
        self.assertFalse(S.ia_disponivel(d))

    def test_disponivel_para_texto(self):
        d = dados()
        self.assertTrue(S.ia_disponivel(d))
        d["ajustes"]["ia_entidade"] = "ai_task.texto"
        self.assertTrue(S.ia_disponivel(d), "para ler a página basta uma IA de texto")
        d["ajustes"]["ia_entidade"] = "ai_task.sumiu"
        self.assertFalse(S.ia_disponivel(d))

    def test_ha_request_explica_o_erro(self):
        self.ha.rotas["/erro"] = (400, {"message": "Entidade não existe"})
        with self.assertRaisesRegex(S.ErroHA, "recusou o pedido: Entidade não existe"):
            S.ha_request("GET", "/erro")
        self.ha.rotas["/vazio"] = (200, b"")
        self.assertIsNone(S.ha_request("GET", "/vazio"))


# ---------------------------------------------------------------------------------------------------------------
class TestImagensBackupsVersoes(unittest.TestCase):
    def test_imagens(self):
        r = S.salvar_foto({"jpg": "data:image/jpeg;base64," + __import__("base64").b64encode(JPG).decode()})
        self.assertRegex(r["arquivo"], r"^\d{8}-\d{6}-[0-9a-f]{6}\.jpg$")
        for corpo, msg in (({"jpg": "!!"}, "Imagem inválida"), ({"jpg": "QUJD"}, "Envie a imagem em JPG"),
                           ({"jpg": __import__("base64").b64encode(b"\xff\xd8" + b"0" * (9 * 1024 * 1024)).decode()}, "grande demais")):
            with self.assertRaisesRegex(ValueError, msg):
                S.salvar_foto(corpo)

    def test_limpar_imagens_sem_uso(self):
        os.makedirs(S.FOTOS, exist_ok=True)
        nomes = {"usada": "20260101-000000-aaaaaa.jpg", "velha": "20260101-000000-bbbbbb.jpg", "nova": "20260101-000000-cccccc.jpg", "outra": "leia-me.txt"}
        for n in nomes.values():
            open(os.path.join(S.FOTOS, n), "wb").close()
        antigo = time.time() - 8 * 86400
        for k in ("usada", "velha", "outra"):
            os.utime(os.path.join(S.FOTOS, nomes[k]), (antigo, antigo))
        d = dados(investimentos=[{"id": "i", "fotos": [nomes["usada"], "../fora.jpg", 3]}])
        self.assertEqual(S.fotos_usadas(d), {nomes["usada"]})
        S.limpar_fotos(d)
        ficou = set(os.listdir(S.FOTOS))
        self.assertTrue({nomes["usada"], nomes["nova"], nomes["outra"]} <= ficou, "usada, recente e o que não é imagem ficam")
        self.assertNotIn(nomes["velha"], ficou, "sem uso há mais de 7 dias: sai")

    def test_backups(self):
        os.makedirs(S.SHARE_DIR, exist_ok=True)
        for f in os.listdir(S.SHARE_DIR):
            os.remove(os.path.join(S.SHARE_DIR, f)) if f.endswith(".zip") else None
        S.salvar(dados(investimentos=[{"id": "x", "nome": "Do backup", "valor": 1, "indexador": "parado"}]), versao=False)
        for k in range(14):
            nome = f"gerencia-2026-10-{k + 1:02d}-1000.zip"
            with open(os.path.join(S.SHARE_DIR, nome), "wb") as f:
                f.write(S.gerar_zip(S.ler()))
            os.utime(os.path.join(S.SHARE_DIR, nome), (time.time() - (20 - k) * 3600,) * 2)
        open(os.path.join(S.SHARE_DIR, "outro.zip"), "wb").close()
        lista = S.listar_backups()
        self.assertEqual(len(lista), 10, "os 10 mais recentes")
        self.assertEqual(lista[0]["nome"], "gerencia-2026-10-14-1000.zip")
        self.assertNotIn("outro.zip", [b["nome"] for b in lista])
        S.salvar(S.vazio(), versao=False)
        r = S.restaurar_backup(lista[0]["nome"])
        self.assertEqual(r["investimentos"][0]["nome"], "Do backup")
        for ruim in ("../x.zip", "outro.zip", "gerencia-nao-existe.zip", ""):
            with self.assertRaisesRegex(ValueError, "não existe mais"):
                S.restaurar_backup(ruim)

    def share(self, **horas):
        """A pasta share só com estes backups: {o nome, com _ no lugar do -: há quantas horas}."""
        os.makedirs(S.SHARE_DIR, exist_ok=True)
        for f in os.listdir(S.SHARE_DIR):
            if f.endswith((".zip", ".tmp")):
                os.remove(os.path.join(S.SHARE_DIR, f))
        for nome, h in horas.items():
            self.poe(nome.replace("_", "-") + ".zip", h)

    def poe(self, nome, horas):
        with open(os.path.join(S.SHARE_DIR, nome), "wb") as f:
            f.write(b"x")
        os.utime(os.path.join(S.SHARE_DIR, nome), (time.time() - horas * 3600,) * 2)

    def zips(self):
        return sorted(f for f in os.listdir(S.SHARE_DIR) if f.endswith((".zip", ".tmp")))

    def livres(self, n):
        """Quantos bytes livres a pasta share diz ter (um número ou um erro): os testes não dependem do disco desta máquina."""
        p = mock.patch.object(S.shutil, "disk_usage", side_effect=n if isinstance(n, Exception) else None, return_value=mock.Mock(free=n))
        p.start()
        self.addCleanup(p.stop)

    def com_casa(self, **aj):
        self.livres(50_000_000_000)
        antes = S.ler()
        self.addCleanup(lambda: S.salvar(antes, versao=False))
        d = dados(investimentos=[{"id": "x", "nome": "CDB Sol", "valor": 1, "indexador": "parado"}])
        d["ajustes"].update(aj)
        S.salvar(d, versao=False)
        self.addCleanup(self.share)

    def test_ficam_os_10_ultimos_do_app(self):
        """1.199.0: o Criar backup (o botão, o CorrerIA e o sozinho) deixa os 10 mais novos com o nome que o app dá; o renomeado e o
        de outro app não saem. O que ficou pela metade sai."""
        self.com_casa()
        self.share(gerencia_antes_da_reforma=9000)
        for k in range(12):
            self.poe(f"gerencia-2026-10-{k + 1:02d}-1000.zip", 24 * (20 - k))
        self.poe("gerencia-2026-10-20-1000.zip.tmp", 3)
        self.poe("resolvia-2026-01-01-1000.zip", 9000)
        novo = S.fazer_backup()["arquivo"]
        self.assertEqual(self.zips(), sorted(["gerencia-antes-da-reforma.zip", "resolvia-2026-01-01-1000.zip", novo]
                                             + [f"gerencia-2026-10-{k:02d}-1000.zip" for k in range(4, 13)]))
        with mock.patch.object(S.os, "remove", side_effect=OSError("presa")):
            self.assertTrue(S.fazer_backup()["arquivo"], "sem conseguir apagar os antigos, o novo vale")

    def test_o_que_nao_grava_nao_deixa_metade(self):
        self.com_casa()
        self.share()
        with mock.patch.object(S.os, "replace", side_effect=OSError(28, "cheia")), self.assertRaisesRegex(ValueError, "não consegue gravar na pasta"):
            S.fazer_backup()
        self.assertEqual(self.zips(), [], "o arquivo pela metade sai")
        with mock.patch.object(S.os, "replace", side_effect=OSError(28, "cheia")), mock.patch.object(S.os, "remove", side_effect=OSError("presa")), \
                self.assertRaisesRegex(ValueError, "não consegue gravar na pasta"):
            S.fazer_backup()

    def test_backup_sozinho_um_por_semana(self):
        """1.199.0 (Dados › Criar backup sozinho): um por semana, só quando não há nenhum dos últimos 7 dias."""
        self.com_casa()
        self.assertTrue(S.ler()["ajustes"]["backup_auto"], "ligado de início")
        self.share()
        nome = S.backup_sozinho()
        self.assertEqual(self.zips(), [nome])
        self.assertIsNone(S.backup_sozinho(), "já tem o da semana")
        self.share(gerencia_2026_12_01_1000=6 * 24)
        self.assertIsNone(S.backup_sozinho(), "o do botão, há 6 dias, também conta")
        self.share(gerencia_2026_12_01_1000=8 * 24)
        self.assertTrue(S.backup_sozinho(), "há 8 dias: faz outro")
        self.assertEqual(len(self.zips()), 2, "e o de antes fica")
        self.assertIsNone(S.backup_sozinho(S.datetime.now() + timedelta(days=6)))
        self.assertTrue(S.falta_backup(S.datetime.now() + timedelta(days=8)))

    def test_backup_sozinho_quando_nao_faz(self):
        self.com_casa(backup_auto=False)
        self.share()
        self.assertIsNone(S.backup_sozinho(), "desligado")
        self.com_casa()
        for vazia in (S.vazio(), dict(dados(investimentos=[{"id": "x", "nome": "Exemplo", "valor": 1}]), exemplo=True), dados(categorias=[{"id": "c", "nome": "Casa"}])):
            S.salvar(vazia, versao=False)
            self.assertIsNone(S.backup_sozinho(), "a casa vazia (ou só com o exemplo) não tem o que guardar")
        self.com_casa()
        with S.FAZENDO_BACKUP:
            self.assertIsNone(S.backup_sozinho(), "outro andando")
        with mock.patch.object(S, "ler_certo", side_effect=S.ErroDados("x")):
            self.assertIsNone(S.backup_sozinho(), "os dados não abriram")
        for onde in ("makedirs", "access"):
            with mock.patch.object(S.os, onde, **({"side_effect": OSError("fora")} if onde == "makedirs" else {"return_value": False})):
                self.assertIsNone(S.backup_sozinho(), "a pasta não deixa gravar")
        with mock.patch.object(S, "gerar_zip", side_effect=RuntimeError("pane")):
            self.assertIsNone(S.backup_sozinho(), "um erro fica no registro e não para a rotina")
        self.assertEqual(self.zips(), [f for f in self.zips() if f.endswith(".tmp")])
        self.assertFalse(S.FAZENDO_BACKUP.locked(), "a vez volta")

    def test_com_pouco_espaco_o_sozinho_espera(self):
        """1.201.0 (o PADROES.md, «A aba Dados»): com menos de 2 GB livres na pasta share, o sozinho não cria nada e a tela diz; o do
        botão continua valendo. Sem como perguntar, vale como tem espaço."""
        self.com_casa()
        self.share()
        self.livres(1_999_999_999)
        with mock.patch.object(S, "log") as log:
            self.assertIsNone(S.backup_sozinho())
        self.assertEqual((self.zips(), log.call_args.args), ([], ("Backup sozinho: parado, há menos de 2 GB livres na pasta share",)))
        self.assertEqual(S.backups_da_tela(), {"disponivel": True, "backups": [], "sem_espaco": True})
        with mock.patch.object(S.threading, "Thread") as fio:
            self.assertEqual(S.ligar_backup_sozinho(True), "Criar backup sozinho: ligado, mas parado: há menos de 2 GB livres no Home Assistant. Libere espaço.")
            self.assertNotIn(S.backup_sozinho, [c.kwargs.get("target") for c in fio.call_args_list])
        nome = S.fazer_backup()["arquivo"]
        self.assertEqual(self.zips(), [nome], "o Criar backup do botão continua")
        self.share()
        for tem in (2_000_000_000, OSError("não sei")):
            self.livres(tem)
            self.assertEqual(S.backups_da_tela(), {"disponivel": True, "backups": []}, tem)
            self.assertTrue(S.backup_sozinho(), tem)
            self.share()
        with mock.patch.object(S.os, "access", return_value=False):
            self.assertEqual(S.backups_da_tela(), {"disponivel": False, "backups": []}, "a pasta que não deixa gravar")

    def test_ligar_pela_tela_e_pelo_correria(self):
        """Ligar a chave faz o da semana na hora, se ele falta."""
        self.com_casa(backup_auto=False)
        with mock.patch.object(S.threading, "Thread") as fio:
            r = S.ligar_backup_sozinho(True)
            self.assertEqual((r, S.ler()["ajustes"]["backup_auto"]), ("Criar backup sozinho: ligado. Um por semana na pasta share/gerencia, e ficam os 10 últimos.", True))
            self.assertIs(fio.call_args.kwargs["target"], S.backup_sozinho)
            fio.reset_mock()
            rev = S.ler()["rev"]
            self.assertEqual(S.ligar_backup_sozinho(False), "Criar backup sozinho: desligado.")
            self.assertEqual((S.ler()["ajustes"]["backup_auto"], S.ler()["rev"]), (False, rev + 1))
            self.assertNotIn(S.backup_sozinho, [c.kwargs.get("target") for c in fio.call_args_list], "desligar não faz nenhum")

    def test_a_rotina_do_backup(self):
        esperas = []
        def dorme(s):
            esperas.append(s)
            if len(esperas) == 3:
                raise SystemExit
        with mock.patch.object(S.time, "sleep", side_effect=dorme), mock.patch.object(S, "backup_sozinho") as faz, self.assertRaises(SystemExit):
            S.laco_backup()
        self.assertEqual((esperas, faz.call_count), ([60, 3600, 3600], 2), "1 minuto depois de abrir e de hora em hora")

    def test_nome_dos_arquivos(self):
        self.assertRegex(S.nome_arquivo("zip"), r"^gerencia-\d{4}-\d{2}-\d{2}-\d{4}\.zip$")

    def test_versoes_com_motivo_e_total(self):
        S.salvar(dados(investimentos=[{"id": "x", "valor": 250, "indexador": "parado"}]), versao=False)
        # uma pasta só deste teste: a dos outros testes daqui tem versões com outras datas (o relógio de mentira), e desde
        # a 1.153.15 as automáticas e as de antes contam à parte: a de agora podia vir depois de uma automática ou nem ficar
        with tempfile.TemporaryDirectory() as pasta, mock.patch.object(S, "VERSOES", pasta):
            nome = S.guardar_versao("antes-de-importar", forcar=True)
            with open(os.path.join(pasta, "quebrada.json"), "w") as f:
                f.write("{")
            v = S.listar_versoes()
            self.assertEqual([x["nome"] for x in v], [nome], "a quebrada fica de fora")
            self.assertEqual((v[0]["motivo"], v[0]["investimentos"], v[0]["total"]), ("antes-de-importar", 1, 250))

    def test_relatorio(self):
        d = dados(bancos=[{"id": "b", "nome": "Banco Azul", "cor": "#123456"}], investimentos=[
            {"id": "1", "nome": "CDB <b>Azul</b>", "banco": "b", "valor": 1000, "indexador": "cdi_pct", "taxa": 100, "tipo": "cdb", "vencimento": "2028-01-01"},
            {"id": "2", "nome": "Da Mãe", "valor": 500, "indexador": "parado", "titular": "terceiros", "terceiro": "Mãe"}])
        d["ajustes"].update(cor="#ff0000;background:url(x)", cor_dia=False)
        h = S.gerar_relatorio(d)
        h = h.decode() if isinstance(h, bytes) else h
        self.assertIn("CDB &lt;b&gt;Azul&lt;/b&gt;", h, "o nome não vira HTML")
        self.assertIn("Mãe", h)
        self.assertNotIn("url(x)", h, "a cor não injeta CSS")
        self.assertIn(":root{--a:#ff0000;", h, "com a Cor do dia desligada, a cor escolhida")

    # (era bug até a 1.28.0: com Corrigir valores pelo rendimento desligado, o rodapé dizia que os valores eram estimados pelos índices)
    def test_relatorio_sem_corrigir_valores(self):
        d = dados(investimentos=[{"id": "1", "nome": "CDB Azul", "valor": 1000, "indexador": "cdi_pct", "taxa": 100, "tipo": "cdb"}])
        self.assertIn("Valores de hoje estimados a partir do último valor informado e dos índices: CDI ", S.gerar_relatorio(d).decode())
        d["ajustes"]["corrigir"] = False
        h = S.gerar_relatorio(d).decode()
        self.assertIn('<p>Valores de hoje: o último valor informado de cada investimento. Antes do imposto de renda.</p>', h)
        self.assertNotIn("dos índices", h)

    def test_relatorio_na_cor_do_dia(self):
        class Dia(date):
            @classmethod
            def today(cls):
                return date(2026, 11, 11)
        d = dados(investimentos=[{"id": "1", "nome": "CDB Azul", "valor": 1000, "indexador": "parado", "tipo": "cdb"}])
        d["ajustes"]["cor"] = "#8BD45F"  # escolhida antes: a Cor do dia vale mesmo assim
        with mock.patch.object(S.calc, "date", Dia):
            h = S.gerar_relatorio(d)
        h = h.decode() if isinstance(h, bytes) else h
        self.assertIn(":root{--a:#FF5A4F;", h, "11/11/2026: Vermelho")

    def test_relatorio_com_a_cor_cheia_e_a_da_letra(self):
        """1.192.0: nas 12 cores, o fundo na cor cheia e os textos na da letra (no claro) ou na cheia (no escuro), como no app."""
        d = dados(investimentos=[{"id": "1", "nome": "CDB Azul", "valor": 1000, "indexador": "parado", "tipo": "cdb"}])
        for nome, cheia, letra in S.calc.CORES_APP:
            with self.subTest(cor=nome):
                d["ajustes"].update(cor=cheia, cor_dia=False)
                claro, escuro = S.gerar_relatorio(d, "claro").decode(), S.gerar_relatorio(d, "escuro").decode()
                self.assertIn(f":root{{--a:{cheia};", claro)
                self.assertIn(f"--at:{letra};--bg:", claro)
                self.assertIn("--at:var(--a);--bg:", escuro)
                r = S.dados_relatorio(d)
                self.assertEqual((r["cor"], r["cor_letra"]), (cheia, letra), "o PDF usa as duas")

    def relatorio(self, tema=None, ajuste="auto"):
        d = dados(investimentos=[{"id": "1", "nome": "CDB Azul", "valor": 1000, "indexador": "parado"}])
        d["ajustes"]["tema"] = ajuste
        return S.gerar_relatorio(d, tema).decode()

    def test_relatorio_no_tema_que_o_app_manda(self):
        self.assertIn('<html lang="pt-BR" data-theme="dark">', self.relatorio("escuro"))
        self.assertIn('<html lang="pt-BR" data-theme="light">', self.relatorio("claro", ajuste="escuro"), "vale o que o app está usando")

    def test_relatorio_sem_o_app_usa_mais_aparencia(self):
        self.assertIn('data-theme="dark"', self.relatorio(ajuste="escuro"))
        self.assertIn('data-theme="light"', self.relatorio("qualquer", ajuste="claro"), "tema desconhecido: o de Mais › Aparência")

    def test_relatorio_automatico_segue_o_home_assistant_e_o_aparelho(self):
        h = self.relatorio()
        self.assertIn('<html lang="pt-BR">', h)
        self.assertIn("parent.document.querySelector('home-assistant')", h, "o tema do Home Assistant, quando abre dentro dele")
        self.assertIn('@media (prefers-color-scheme:dark){:root:not([data-theme="light"])', h, "senão, o do aparelho")
        self.assertNotIn("home-assistant", self.relatorio("escuro"), "com o tema do app, não precisa adivinhar")

    def test_relatorio_no_papel_e_sempre_claro(self):
        h = self.relatorio("escuro")
        impressao = h[h.index("@media print"):]
        self.assertRegex(impressao, re.escape(':root,:root[data-theme],:root:not([data-theme="light"]){') + r"--at:#[0-9A-F]{6};"
                         + re.escape("--bg:var(--ha-bg-light,#fafafa);--card:var(--ha-card-light,#fff);--fg:#141a22"), "com a cor da letra do tema claro (1.192.0)")
        self.assertIn(";--bg:#fff;color-scheme:light}", impressao, "no papel, fundo branco")

    def test_bens_quando_o_inventaria_quebra(self):
        Trocar(self, BENS=type("B", (), {"ler": lambda self, forcar=False: (_ for _ in ()).throw(KeyError("x"))})())
        self.assertIn("Não consegui ler o InventarIA", S.bens_estado(dados())["motivo"])

    def test_falar_pelo_servidor(self):
        Trocar(self, IA_MOCK=True)
        self.assertTrue(S.voz_status()["pronta"])
        self.assertIn("mercado", S.voz_texto(b"\0\1" * 8000)["texto"])
        with self.assertRaises(ValueError):
            S.voz_texto(b"\0" * 10)

    def test_falar_sem_fala_para_texto_e_o_backup_sem_a_pasta_share(self):
        """1.171.0 (os textos da família, «sim, pode seguir»): sem um assistente de voz com fala para texto, o motivo diz o
        que a pessoa ganha e onde criar (o voz.py, igual ao do EconomIA, fica com o texto de antes); a pasta share que não
        grava diz o que fazer, não o erro do sistema."""
        como = ("Para falar em vez de digitar, o Home Assistant precisa de um assistente de voz com fala para texto. Crie um no "
                "Home Assistant, em Configurações › Assistentes de voz. Com o Home Assistant Cloud, ele já vem pronto.")
        Trocar(self, IA_MOCK=True, VOZ=S.voz.Voz("http://127.0.0.1:9/api", "ws://127.0.0.1:9/ws", None, lambda *a: None))
        with mock.patch.object(S.VOZ, "opcoes", return_value=[]):
            self.assertEqual(S.voz_status()["motivo"], como)
            with self.assertRaisesRegex(ValueError, "^Para falar em vez de digitar"):
                S.voz_texto(b"\0\1" * 8000)
        with mock.patch.object(S.os, "makedirs", side_effect=OSError(28, "No space left on device")):
            with self.assertRaisesRegex(ValueError, "^O app não consegue gravar na pasta do Home Assistant onde ficam os backups. Confira se há "
                                                    "espaço livre e reinicie o GerencIA em Configurações › Aplicativos do Home Assistant.$"):
                S.fazer_backup()


# ---------------------------------------------------------------------------------------------------------------
def carteira(n_meus=2):
    """Ana com investimentos no Banco Azul e na Corretora Verde; a Mãe e o Beto com um cada (tudo inventado)."""
    meus = [{"id": f"a{k}", "nome": f"CDB Azul {k + 1}", "banco": "az", "valor": 1000 + 100 * k, "indexador": "parado", "tipo": "cdb",
             "vencimento": "2028-03-10"} for k in range(n_meus)]
    return dados(bancos=[{"id": "az", "nome": "Banco Azul"}, {"id": "vd", "nome": "Corretora Verde"}], investimentos=meus + [
        {"id": "t", "nome": "Tesouro Selic", "banco": "vd", "valor": 500, "indexador": "parado", "tipo": "tesouro", "liquidez": "diaria"},
        {"id": "m", "nome": "Poupança da Mãe", "banco": "az", "valor": 2000, "indexador": "parado", "tipo": "poupanca",
         "titular": "terceiros", "terceiro": "Mãe"},
        {"id": "b", "nome": "LCI do Beto", "valor": 300, "indexador": "parado", "tipo": "lci", "titular": "terceiros", "terceiro": "Beto"}])


def com_bens(d):
    """A carteira com um carro da Ana (perde 15% ao ano) e um terreno que valoriza 5%, cadastrados no GerencIA."""
    d["investimentos"] += [
        {"id": "c", "nome": "Carro da Ana", "valor": 40000, "indexador": "deprecia", "taxa": 15, "tipo": "bens", "categoria_bem": "veiculos",
         "data_valor": date.today().isoformat()},
        {"id": "r", "nome": "Terreno", "valor": 100000, "indexador": "deprecia", "taxa": -5, "tipo": "bens", "data_valor": date.today().isoformat(),
         "partes": [{"categoria": "imoveis", "valor": 100000, "taxa": -5}]}]
    return d


# os itens do InventarIA, como o bens_relatorio entrega (a TV perde 20% ao ano; a geladeira, 10%)
CASA = {"itens": [
    {"nome": "Geladeira", "categoria": "cozinha", "categoria_nome": "Cozinha e bar", "comodo": "c1", "comodo_nome": "Cozinha",
     "valor": 4000, "valor_em": "2026-01-02", "taxa": 10, "hoje": 3700},
    {"nome": "TV da sala", "categoria": "eletronicos", "categoria_nome": "Eletrônicos", "comodo": "c2", "comodo_nome": "Sala",
     "valor": 5000, "valor_em": "2025-11-02", "taxa": 20, "hoje": 4000}], "categorias": {"veiculos": "Carros e motos"}, "aviso": ""}


def textos(pdf_bytes):
    return [t for pagina in ler_pdf(pdf_bytes) for t in pagina]


def so_meus(d):
    """A mesma casa sem o dinheiro de outras pessoas."""
    d["investimentos"] = [i for i in d["investimentos"] if i.get("titular") != "terceiros"]
    return d


class TestRelatorioDaCasaToda(unittest.TestCase):
    """Relatório de patrimônio: a casa toda, no resumo, nas seções, no Por banco e no PDF (1.192.0, o dono: "tirar o de quem é
    do filtro de relatóprios"; o De quem fica nos Gráficos e nas listas)."""

    def test_todos(self):
        r = S.dados_relatorio(carteira())
        self.assertNotIn("quem", r)
        self.assertEqual((r["quantidade"], r["n_bens"]), (5, 0))
        self.assertEqual(r["resumo"], [("Patrimônio", 2600), ("De terceiros", 2300)], "o patrimônio é o seu, como no Início")
        self.assertEqual([s["titulo"] for s in r["secoes"]], ["Seu dinheiro", "De Beto", "De Mãe"], "o seu primeiro, depois cada pessoa")
        self.assertEqual([l["nome"] for l in r["secoes"][0]["linhas"]], ["CDB Azul 2", "CDB Azul 1", "Tesouro Selic"], "do maior para o menor")
        self.assertEqual(r["total"], 4900, "Por banco com todos os investimentos")

    def test_por_banco_com_o_dinheiro_de_todos(self):
        r = S.dados_relatorio(carteira())
        self.assertEqual(r["bancos"], [("Banco Azul", 4100, 4100 / 4900 * 100), ("Corretora Verde", 500, 500 / 4900 * 100), ("Sem banco", 300, 300 / 4900 * 100)])
        self.assertAlmostEqual(sum(b[2] for b in r["bancos"]), 100)

    def test_so_com_o_seu_dinheiro(self):
        r = S.dados_relatorio(so_meus(carteira()))
        self.assertEqual((r["quantidade"], r["total"]), (3, 2600))
        self.assertEqual(r["resumo"], [("Patrimônio", 2600)], "sem o De terceiros R$ 0,00")
        self.assertEqual([s["titulo"] for s in r["secoes"]], ["Seu dinheiro"])
        self.assertEqual(r["bancos"], [("Banco Azul", 2100, 2100 / 2600 * 100), ("Corretora Verde", 500, 500 / 2600 * 100)])

    def test_sem_nada_para_mostrar(self):
        self.assertEqual(S.dados_relatorio(dados())["vazio"], "Nenhum investimento cadastrado.")
        self.assertEqual(S.dados_relatorio(dados())["bancos"], [])

    def test_hora_de_quando_foi_gerado(self):
        from datetime import datetime
        self.assertEqual(S.dados_relatorio(carteira(), agora=datetime(2026, 11, 2, 9, 5))["gerado"], "02/11/2026 às 09:05")

    def test_contagem(self):
        self.assertEqual(S._contagem(S.dados_relatorio(carteira())), "5 investimentos em 2 bancos")
        d = carteira()
        d["investimentos"] = [i for i in d["investimentos"] if i.get("titular") == "terceiros"]
        self.assertEqual(S._contagem(S.dados_relatorio(d)), "2 investimentos em 1 banco", "Sem banco não conta")
        self.assertEqual(S._contagem(S.dados_relatorio(com_bens(carteira()), inventario=CASA)), "5 investimentos em 2 bancos · 4 bens")
        self.assertEqual(S._contagem(S.dados_relatorio(dados(), inventario=CASA)), "2 bens", "só bens: sem os investimentos")
        self.assertEqual(S._contagem(S.dados_relatorio(dados())), "0 investimentos")

    def test_por_mes_em_1_e_5_anos(self):
        d = dados(investimentos=[{"id": "1", "nome": "Pré", "valor": 1000, "indexador": "pre", "taxa": 10, "tipo": "cdb",
                                  "data_valor": date.today().isoformat()}])
        l = S.dados_relatorio(d)["secoes"][0]
        self.assertAlmostEqual(l["linhas"][0]["ano1"], 1100)
        self.assertAlmostEqual(l["linhas"][0]["ano5"], 1000 * 1.1 ** 5)
        self.assertAlmostEqual(l["linhas"][0]["mes"], 1000 * (1.1 ** (1 / 12) - 1))
        self.assertEqual((l["mes"], l["ano1"], l["ano5"]), (l["linhas"][0]["mes"], l["linhas"][0]["ano1"], l["linhas"][0]["ano5"]), "o total da seção")

    def test_nome_do_arquivo(self):
        hoje = date.today().isoformat()
        self.assertEqual(S.nome_relatorio(), f"patrimonio-{hoje}.pdf")

    def test_pagina_sem_o_de_quem(self):
        for tema in ("escuro", "claro", None):
            with self.subTest(tema=tema):
                h = S.gerar_relatorio(com_bens(carteira()), tema, CASA).decode()
                for nada in ("De quem", "quem=", "filtro", ">Meus<", "Só os seus"):
                    self.assertNotIn(nada, h)
                for nome in ("CDB Azul 1", "Tesouro Selic", "Poupança da Mãe", "LCI do Beto"):
                    self.assertIn(nome, h)
                self.assertIn(f"<h2><span><span class=hic>{S.svg_rel('user')}</span>De Mãe</span><b>R$\u00a02.000,00</b></h2>", h)

    def test_pagina_sem_tema_nos_links(self):
        self.assertIn('href="relatorio?detalhar=1" onclick', S.gerar_relatorio(com_bens(carteira()), None, CASA).decode())
        self.assertIn('href="relatorio" onclick', S.gerar_relatorio(com_bens(carteira()), None, CASA, detalhar=True).decode())

    def test_cabecalho_como_o_dos_outros_apps(self):
        """O cabeçalho do ResolvIA: o ícone, Gerenc + IA na cor do app, "finanças", o título, a contagem e quando (a data
        só aqui); no pé, só quem faz o app."""
        h = S.gerar_relatorio(carteira(), "claro").decode()
        self.assertIn('<header class="cab"><svg class="ic"', h)
        self.assertIn('<span class="wm">Gerenc<b>IA</b></span> · finanças</div><h1>Relatório</h1>', h)  # 1.173.2: só Relatório
        self.assertRegex(h, r"<p>5 investimentos em 2 bancos · \d\d/\d\d/\d{4} às \d\d:\d\d</p></div></header>")
        # 1.34.0: no fim, a marca da CorrerIA Code como no Mais › Sobre (a mesma do ResolvIA e do InventarIA)
        self.assertIn('<footer class="marca"><span class="raio" aria-hidden="true"><svg viewBox="0 0 24 24"><path d="M13 2L3 14L12 14L11 22L21 10L12 10Z"/></svg></span>'
                      '<span><b class="nome">Correr<i>IA</i> Code</b><small>desenvolvimento de softwares</small></span></footer>\n</main>', h)
        self.assertEqual(h.count(" às "), 1, "a hora uma vez só")

    def test_voltar_volta_ao_app(self):
        h = S.gerar_relatorio(carteira()).decode()
        self.assertIn(f'<a href="./" onclick="if(history.length>1){{history.back();return false}}">{S.svg_rel("back")}<span>Voltar</span></a>', h)

    def test_baixar_pdf_em_vez_de_imprimir(self):
        """O app do Home Assistant no Android não imprime a página: o botão baixa o PDF feito pelo servidor."""
        h = S.gerar_relatorio(carteira(), "claro").decode()
        self.assertIn(f'<a class="pri" href="relatorio.pdf" download="patrimonio-{date.today().isoformat()}.pdf" onclick="{S.BAIXAR}">{S.svg_rel("download")}<span>Baixar PDF</span></a></div>', h)
        # 1.72.0: Baixando… no lugar das palavras, o ícone fica
        self.assertIn("this.querySelector('span')||this", S.BAIXAR)
        # 1.33.1: no app do Home Assistant no Android, o download vai pela página de cima (o do quadro não acontece)
        self.assertTrue(S.BAIXAR.startswith("try{var d=window.top.document") and '"' not in S.BAIXAR)
        self.assertNotIn("print()", h)
        self.assertIn(".barra,.det{display:none}", h, "no papel, sem botões")

    def test_pagina_vazia(self):
        h = S.gerar_relatorio(carteira(), None)
        self.assertNotIn(b'class="vazio"', h)
        h = S.gerar_relatorio(dados(), None).decode()
        self.assertIn('<p class="vazio">Nenhum investimento cadastrado.</p>', h)
        self.assertNotIn("Por banco", h)


class TestRelatorioBens(unittest.TestCase):
    """Os bens no relatório: os cadastrados aqui (os seus) e, com Bens no InventarIA ligado, os itens de lá."""

    def test_bens_cadastrados_aqui(self):
        r = S.dados_relatorio(com_bens(carteira()), detalhar=True)
        self.assertEqual([s["titulo"] for s in r["secoes"]], ["Seu dinheiro", "Bens e imóveis", "De Beto", "De Mãe"])
        bens_ = r["secoes"][1]
        self.assertEqual(bens_["colunas"], ["Bem", "Cômodo", "Por ano", "Informado em"])
        terreno, carro = bens_["linhas"]
        self.assertEqual((terreno["nome"], terreno["tipo"], terreno["rendimento"]), ("Terreno", "Imóveis", "valoriza 5% a.a."))
        self.assertEqual((carro["nome"], carro["tipo"], carro["rendimento"]), ("Carro da Ana", "Veículos", "perde 15% a.a."))
        self.assertEqual(carro["vencimento"], date.today().strftime("%d/%m/%Y"), "a data do valor")
        self.assertAlmostEqual(carro["ano1"], 40000 * 0.85)
        self.assertAlmostEqual(terreno["ano5"], 100000 * 1.05 ** 5)
        self.assertLess(carro["mes"], 0, "o carro perde por mês")
        self.assertEqual(r["resumo"], [("Patrimônio", 142600), ("Investido", 2600), ("Bens", 140000), ("De terceiros", 2300)])
        self.assertEqual(r["total"], 4900, "Por banco sem os bens")
        self.assertNotIn("Sem banco", [b[0] for b in S.dados_relatorio(so_meus(com_bens(carteira())))["bancos"]])

    def test_itens_do_inventaria(self):
        r = S.dados_relatorio(com_bens(carteira()), inventario=CASA, detalhar=True)
        linhas = r["secoes"][1]["linhas"]
        self.assertEqual([l["nome"] for l in linhas], ["Terreno", "Carro da Ana", "TV da sala", "Geladeira"], "do maior para o menor")
        tv = linhas[2]
        self.assertEqual((tv["tipo"], tv["banco"], tv["rendimento"], tv["vencimento"]), ("Eletrônicos", "Sala", "perde 20% a.a.", "02/11/2025"))
        self.assertAlmostEqual(tv["ano1"], 3200)
        self.assertAlmostEqual(tv["ano5"], 4000 * 0.8 ** 5)
        self.assertEqual(r["resumo"][2], ("Bens", 147700))
        self.assertEqual(r["n_bens"], 4)

    def test_sem_detalhar_uma_linha_de_imoveis_e_outra_de_bens(self):
        r = S.dados_relatorio(com_bens(carteira()), inventario=CASA)
        bens_ = r["secoes"][1]
        self.assertEqual(bens_["titulo"], "Bens e imóveis")
        self.assertEqual([(l["nome"], l["tipo"]) for l in bens_["linhas"]], [("Imóveis", "1 item"), ("Bens", "3 itens")])
        imoveis, outros = bens_["linhas"]
        self.assertAlmostEqual(imoveis["valor"], 100000)
        self.assertAlmostEqual(imoveis["ano1"], 105000)
        self.assertEqual(imoveis["rendimento"], "valoriza 5% a.a.")
        self.assertAlmostEqual(outros["valor"], 40000 + 3700 + 4000)
        self.assertAlmostEqual(outros["ano1"], 40000 * 0.85 + 3700 * 0.9 + 4000 * 0.8)
        self.assertAlmostEqual(outros["ano5"], 40000 * 0.85 ** 5 + 3700 * 0.9 ** 5 + 4000 * 0.8 ** 5)
        self.assertEqual(outros["rendimento"], f"perde {S.calc.fmt_pct(round((1 - outros['ano1'] / outros['valor']) * 100, 1))}% a.a.")
        self.assertAlmostEqual(bens_["total"], 147700)
        self.assertEqual(r["n_bens"], 4, "a contagem continua item por item")
        d = S.dados_relatorio(com_bens(carteira()), inventario=CASA, detalhar=True)
        for k in ("total", "mes", "ano1", "ano5"):
            self.assertAlmostEqual(bens_[k], d["secoes"][1][k], msg=f"o mesmo total detalhado ou não: {k}")

    def test_bem_em_partes_vai_para_as_duas_linhas(self):
        d = carteira()
        d["investimentos"].append({"id": "s", "nome": "Sítio", "valor": 300000, "indexador": "deprecia", "taxa": 0, "tipo": "bens",
                                   "data_valor": date.today().isoformat(),
                                   "partes": [{"categoria": "imoveis", "valor": 250000, "taxa": -3}, {"categoria": "veiculos", "valor": 50000, "taxa": 15}]})
        linhas = S.dados_relatorio(d)["secoes"][1]["linhas"]
        self.assertEqual([(l["nome"], l["tipo"], round(l["valor"])) for l in linhas], [("Imóveis", "1 item", 250000), ("Bens", "1 item", 50000)])

    def test_sem_imoveis_so_bens(self):
        r = S.dados_relatorio(dados(), inventario=CASA)
        self.assertEqual(r["secoes"][0]["titulo"], "Bens")
        self.assertEqual([l["nome"] for l in r["secoes"][0]["linhas"]], ["Bens"])
        self.assertFalse(r["tem_imoveis"])

    def test_interruptor_de_detalhar_na_pagina(self):
        h = S.gerar_relatorio(com_bens(carteira()), "escuro", CASA).decode()
        self.assertIn('<a class="det" role="switch" aria-checked="false" href="relatorio?detalhar=1&tema=escuro" '
                      'onclick="location.replace(this.href);return false"><span>Detalhar bens e imóveis</span><i class="sw"></i></a>', h)
        self.assertIn('href="relatorio.pdf"', h)
        h = S.gerar_relatorio(com_bens(carteira()), "escuro", CASA, detalhar=True).decode()
        self.assertIn('aria-checked="true" href="relatorio?tema=escuro"', h, "ligado: tocar desliga")
        self.assertIn('href="relatorio.pdf?detalhar=1"', h, "o PDF vem detalhado também")
        self.assertIn("<span>Detalhar bens</span>", S.gerar_relatorio(dados(), inventario=CASA).decode(), "sem imóveis")
        self.assertNotIn('class="det"', S.gerar_relatorio(carteira()).decode(), "sem bens, sem o interruptor")
        self.assertIn(".barra,.det{display:none}", h, "no papel, sem o interruptor")

    def test_pdf_resumido_ou_detalhado(self):
        t = textos(S.gerar_relatorio_pdf(com_bens(carteira()), CASA))
        self.assertIn("3 itens", t)
        self.assertNotIn("TV da sala", t)
        t = textos(S.gerar_relatorio_pdf(com_bens(carteira()), CASA, detalhar=True))
        self.assertIn("TV da sala", t)
        self.assertNotIn("3 itens", t)

    def test_categoria_com_o_nome_do_inventaria(self):
        r = S.dados_relatorio(com_bens(carteira()), inventario=CASA, detalhar=True)
        self.assertEqual(r["secoes"][1]["linhas"][1]["tipo"], "Carros e motos", "a categoria renomeada lá vale aqui")

    def test_bens_de_terceiros_ficam_com_a_pessoa(self):
        d = com_bens(carteira())
        d["investimentos"].append({"id": "x", "nome": "Moto do Beto", "valor": 9000, "indexador": "deprecia", "taxa": 15, "tipo": "bens",
                                   "titular": "terceiros", "terceiro": "Beto", "data_valor": "2026-01-01"})
        r = S.dados_relatorio(d, inventario=CASA, detalhar=True)
        self.assertEqual([s["titulo"] for s in r["secoes"]], ["Seu dinheiro", "Bens e imóveis", "De Beto", "De Mãe"])
        self.assertNotIn("Moto do Beto", [l["nome"] for l in r["secoes"][1]["linhas"]], "os Bens são os seus")
        moto = next(l for l in r["secoes"][2]["linhas"] if l["nome"] == "Moto do Beto")
        self.assertEqual((moto["rendimento"], moto["vencimento"]), ("perde 15% a.a.", ""), "sem a data na coluna Vencimento")
        self.assertNotIn("Sem banco", [b[0] for b in r["bancos"] if b[1] == 9000])

    def test_sem_investimentos_sem_investido_zero(self):
        r = S.dados_relatorio(dados(), inventario=CASA)
        self.assertEqual([n for n, _ in r["resumo"]], ["Patrimônio", "Bens"], "sem o Investido R$ 0,00")

    def test_so_bens(self):
        r = S.dados_relatorio(dados(), inventario=CASA)
        self.assertEqual([s["titulo"] for s in r["secoes"]], ["Bens"])
        self.assertEqual(r["bancos"], [])
        h = S.gerar_relatorio(dados(), inventario=CASA).decode()
        self.assertNotIn("Por banco", h)
        self.assertNotIn('class="vazio"', h)

    def test_inventaria_fora_do_ar(self):
        aviso = {"itens": [], "categorias": {}, "aviso": "Não consegui ler o InventarIA: os bens da casa ficaram de fora."}
        self.assertIn('<p class="aviso">Não consegui ler o InventarIA: os bens da casa ficaram de fora.</p>',
                      S.gerar_relatorio(carteira(), inventario=aviso).decode())
        self.assertIn("Não consegui ler o InventarIA: os bens da casa ficaram de fora.", textos(S.gerar_relatorio_pdf(carteira(), inventario=aviso)))

    def test_pagina_com_as_colunas_dos_bens(self):
        h = S.gerar_relatorio(com_bens(carteira()), inventario=CASA, detalhar=True).decode()
        self.assertIn(f"<h2><span><span class=hic>{S.svg_rel('sofa')}</span>Bens e imóveis</span><b>R$\u00a0147.700,00</b></h2><div class=rola><table class=inv><thead><tr><th>Bem</th><th>Cômodo</th>"
                      "<th>Por ano</th><th>Informado em</th><th class=n>Valor hoje</th>", h)
        self.assertIn("<td>TV da sala<small>Eletrônicos<span class=bm> · Sala</span></small></td><td>Sala</td><td>perde 20% a.a.</td>", h)
        self.assertIn("Bens: perdem ou ganham por ano a taxa da categoria", h)

    def test_bens_relatorio_com_o_inventaria(self):
        dados_inv = {"itens": [{"nome": "Sofá", "categoria": "moveis", "comodo": "c1", "valor": 3000, "valor_em": date.today().isoformat()},
                               {"nome": "Sem valor", "categoria": "moveis", "valor": 0}],
                     "comodos": {"c1": "Sala"}, "categorias": {"moveis": "Móveis"}}
        falso = type("B", (), {"conexao": lambda self: {"chave": "x", "url": "u"}, "ler": lambda self, forcar=False: dados_inv})()
        Trocar(self, BENS=falso)
        c = S.bens_relatorio(dados())
        self.assertEqual([(i["nome"], i["comodo_nome"], i["taxa"], round(i["hoje"], 2)) for i in c["itens"]], [("Sofá", "Sala", 10, 3000)])
        self.assertEqual(c["aviso"], "")
        d = dados()
        d["ajustes"]["bens"] = False
        self.assertIsNone(S.bens_relatorio(d), "Bens no InventarIA desligado: nada")

    def test_bens_relatorio_sem_o_inventaria_instalado(self):
        Trocar(self, BENS=type("B", (), {"conexao": lambda self: None})())
        self.assertIsNone(S.bens_relatorio(dados()), "como no Início: sem aviso")

    def test_bens_relatorio_com_o_inventaria_fora_do_ar(self):
        def quebra(self, forcar=False):
            raise S.bens.ErroBens("O InventarIA não respondeu.")
        Trocar(self, BENS=type("B", (), {"conexao": lambda self: {"chave": "x", "url": "u"}, "ler": quebra})())
        self.assertEqual(S.bens_relatorio(dados()), {"itens": [], "categorias": {}, "aviso": "Não consegui ler o InventarIA: os bens da casa ficaram de fora."})
        # 1.202.3: a IA também diz que ficaram de fora (o InventarIA está instalado); o erro do programa vai só para o registro
        self.assertEqual(S.bens_estado(dados()), {"ok": False, "motivo": "O InventarIA não respondeu.", "fora": True})
        Trocar(self, BENS=type("B", (), {"conexao": lambda self: None, "ler": quebra})())
        self.assertEqual(S.bens_estado(dados()), {"ok": False, "motivo": "O InventarIA não respondeu."}, "não instalado: nada a dizer")

        def erro(self, forcar=False):
            raise KeyError("nome")
        Trocar(self, BENS=type("B", (), {"conexao": lambda self: {"chave": "x", "url": "u"}, "ler": erro})())
        self.assertEqual(S.bens_estado(dados()), {"ok": False, "motivo": "Não consegui ler o InventarIA.", "fora": True})

    def test_bens_relatorio_com_a_ultima_leitura(self):
        """1.202.3: o InventarIA fechado: o relatório sai com os bens de antes e diz de que dia são."""
        velhos = {"itens": [{"nome": "Sofá", "categoria": "moveis", "comodo": "", "valor": 3000, "valor_em": date.today().isoformat()}], "comodos": {},
                  "categorias": {"moveis": "Móveis"}, "lido_em": "2026-10-30T21:00:00", "aviso": "O InventarIA não respondeu."}
        Trocar(self, BENS=type("B", (), {"conexao": lambda self: {"chave": "x", "url": "u"}, "ler": lambda self, forcar=False: velhos})())
        c = S.bens_relatorio(dados())
        self.assertEqual((len(c["itens"]), c["aviso"]), (1, "O InventarIA não respondeu: os bens da casa são os de 30/10/2026."))
        e = S.bens_estado(dados())
        self.assertEqual((e["ok"], e["n"], e["aviso"]), (True, 1, "O InventarIA não respondeu."))



class TestRelatorioContas(unittest.TestCase):
    """1.52: num banco com conta de mais de uma pessoa, o relatório diz de quem é a conta (Banco Azul · Beto), na página e no PDF."""

    def carteira(self):
        d = carteira()
        d["bancos"][0]["contas"] = [{"id": "ka", "pessoa": "Ana"}, {"id": "kb", "pessoa": "Beto"}]
        d["investimentos"][0]["conta"] = "kb"
        return d

    def test_linha_com_a_pessoa_da_conta(self):
        linhas = {l["nome"]: (l["banco"], l["pessoa"]) for sec in S.dados_relatorio(self.carteira(), usuario="Ana")["secoes"] for l in sec["linhas"]}
        self.assertEqual(linhas["CDB Azul 1"], ("Banco Azul", "Beto"), "a conta escolhida")
        self.assertEqual(linhas["CDB Azul 2"], ("Banco Azul", "Ana"), "um de antes: a de quem usa o app")
        self.assertEqual(linhas["Tesouro Selic"], ("Corretora Verde", ""), "banco sem contas de várias pessoas: só o banco")
        self.assertEqual([b[0] for b in S.dados_relatorio(self.carteira())["bancos"]][:1], ["Banco Azul"], "o Por banco continua por banco")

    def test_na_pagina_e_no_pdf(self):
        html = S.gerar_relatorio(self.carteira(), usuario="Ana").decode()
        self.assertIn("<td>Banco Azul<small>Beto</small></td>", html, "embaixo do banco")
        self.assertIn("<span class=bm> · Banco Azul · Beto</span>", html, "no celular, junto do tipo")
        self.assertIn("<td>Corretora Verde</td>", html)
        t = textos(S.gerar_relatorio_pdf(self.carteira(), usuario="Ana"))
        self.assertEqual(t[t.index("CDB Azul 1"):t.index("CDB Azul 1") + 4], ["CDB Azul 1", "CDB", "Banco Azul", "Sem rendimento"])
        self.assertIn("Beto", t, "no PDF, embaixo do banco")


class TestRelatorioPdf(unittest.TestCase):
    """O PDF do relatório: o cabeçalho do app, o resumo, as colunas de valor, os bens, o Por banco e o pé de cada página."""

    def test_cabecalho_como_o_dos_outros_apps(self):
        t = textos(S.gerar_relatorio_pdf(carteira()))
        self.assertEqual(t[:5], ["R", "$", "Gerenc", "IA", "· finanças"], "o ícone (R$) e o app")
        self.assertEqual(t[5], "Relatório")
        self.assertRegex(t[6], r"^5 investimentos em 2 bancos · \d{2}/\d{2}/\d{4} às \d{2}:\d{2}$")

    def test_resumo_secoes_e_por_banco(self):
        t = textos(S.gerar_relatorio_pdf(carteira()))
        for trecho in ("Patrimônio", "R$ 2.600,00", "De terceiros", "R$ 2.300,00", "Seu dinheiro", "De Mãe", "Poupança da Mãe", "De Beto",
                       "LCI do Beto", "Tesouro Selic", "Diária", "10/03/2028", "Por banco", "R$ 4.900,00", "Corretora Verde", "Sem banco",
                       "Investimento", "Valor hoje", "Por mês", "Em 1 ano", "Em 5 anos", "Total"):
            self.assertIn(trecho, t)
        self.assertIn("Por mês, em 1 ano e em 5 anos: com as taxas de hoje, sem novos aportes e reaplicando o que vence.", t)
        p = ler_pdf(S.gerar_relatorio_pdf(carteira()))
        ultima = [x for x in p[-1] if not x.startswith("página ")]
        self.assertIn("Antes do imposto de renda.", ultima[-5], "o rodapé com os índices antes do pé da página")
        self.assertEqual(ultima[-4:], ["Correr", "IA", " Code", "DESENVOLVIMENTO DE SOFTWARES"], "no pé, a marca da CorrerIA Code (como no Sobre)")

    def test_pagina_deitada(self):
        self.assertIn(b"/MediaBox [0 0 841.89 595.28]", S.gerar_relatorio_pdf(carteira()), "A4 deitada, para caberem as colunas")

    def test_valores_de_cada_linha(self):
        d = dados(investimentos=[{"id": "1", "nome": "Pré", "valor": 1000, "indexador": "pre", "taxa": 10, "tipo": "cdb",
                                  "data_valor": date.today().isoformat()},
                                 {"id": "2", "nome": "Parado", "valor": 50, "indexador": "parado", "tipo": "dinheiro"}])
        t = textos(S.gerar_relatorio_pdf(d))
        i = t.index("Pré")
        self.assertEqual(t[i + 1:i + 7], ["CDB", "10% a.a. pré", "R$ 1.000,00", "R$ 7,97", "R$ 1.100,00", "R$ 1.610,51"],
                         "hoje, por mês, em 1 e em 5 anos (sem banco nem vencimento: nada escrito)")
        j = t.index("Parado")
        self.assertEqual(t[j + 3:j + 7], ["R$ 50,00", "—", "R$ 50,00", "R$ 50,00"], "parado: sem rendimento por mês")
        k = t.index("Total")
        self.assertEqual(t[k + 1:k + 5], ["R$ 1.050,00", "R$ 7,97", "R$ 1.150,00", "R$ 1.660,51"])

    def test_bens_perdem_com_sinal(self):
        t = textos(S.gerar_relatorio_pdf(com_bens(carteira()), inventario=CASA, detalhar=True))
        self.assertIn("Bem", t)
        self.assertIn("Cômodo", t)
        self.assertIn("Informado em", t)
        i = t.index("TV da sala")
        self.assertEqual(t[i + 1:i + 5], ["Eletrônicos", "Sala", "perde 20% a.a.", "02/11/2025"])
        self.assertTrue(t[i + 6].startswith("–R$ "), f"perde por mês: {t[i + 6]}")
        self.assertIn("Bens: perdem ou ganham por ano a taxa da categoria (Configurações › Opções), contada desde a data informada.", t)
        self.assertEqual(t[t.index("Patrimônio") + 1:t.index("Patrimônio") + 2], ["R$ 150.300,00"])

    def test_1192_a_casa_toda(self):
        t = textos(S.gerar_relatorio_pdf(com_bens(carteira()), CASA, detalhar=True))
        self.assertRegex(t[6], r"^5 investimentos em 2 bancos · 4 bens · ", "sem dizer de quem")
        for nome in ("Seu dinheiro", "CDB Azul 1", "TV da sala", "De terceiros", "De Mãe", "Poupança da Mãe", "De Beto", "LCI do Beto"):
            self.assertIn(nome, t)

    def test_vazio(self):
        t = textos(S.gerar_relatorio_pdf(dados()))
        self.assertIn("Nenhum investimento cadastrado.", t)
        self.assertRegex(t[6], r"^0 investimentos · ")
        self.assertNotIn("Por banco", t)
        self.assertFalse(any(x.startswith("Por mês, em 1 ano") for x in t), "sem a nota das colunas")

    def test_nome_comprido_cortado(self):
        d = carteira()
        d["investimentos"][0]["nome"] = "CDB do Banco Azul com um nome tão comprido que não cabe na coluna"
        t = textos(S.gerar_relatorio_pdf(d))
        cortado = next(x for x in t if x.startswith("CDB do Banco Azul"))
        self.assertTrue(cortado.endswith("…"))

    def test_varias_paginas(self):
        """Muitos investimentos: a tabela continua na página seguinte (com o título e o cabeçalho) e cada página tem o número."""
        p = ler_pdf(S.gerar_relatorio_pdf(carteira(60)))
        self.assertGreaterEqual(len(p), 3)
        n = len(p)
        for k, pagina in enumerate(p, 1):
            self.assertEqual(pagina[-5:], ["Correr", "IA", " Code", "DESENVOLVIMENTO DE SOFTWARES", f"página {k} de {n}"])
        self.assertEqual(p[1][:3], ["Relatório · GerencIA", "Seu dinheiro (continuação)", "Investimento"])
        todos = [t for pg in p for t in pg]
        self.assertEqual(sum(1 for t in todos if t.startswith("CDB Azul ")), 60, "nenhum investimento perdido na troca de página")
        total = todos.index("Total")
        self.assertEqual(todos[total - 9], "Tesouro Selic", "o total nunca fica sozinho numa página: vai com a última linha")

    def test_1192_nem_o_nome_da_secao_nem_as_notas_sozinhos_na_folha(self):
        """1.192.0 (a revisão final): «De Família» ficava sozinho no pé da folha, com a lista na outra, e a última folha saía
        só com as notas. Com qualquer número de investimentos, o nome da seção vai com o alto da tabela e a primeira linha,
        as notas com as últimas linhas, e nada passa do pé."""
        valor = re.compile(r"^R\$ [\d.]+,\d\d$")
        for n in range(1, 48):
            for quem in ("todos", "meus"):
                pgs = lugares_pdf(S.gerar_relatorio_pdf(so_meus(carteira(n)) if quem == "meus" else carteira(n)))
                for k, pg in enumerate(pgs):
                    with self.subTest(n=n, quem=quem, folha=k + 1):
                        corpo = [t for t in pg if t[1] < 595.28 - 50]
                        self.assertLessEqual(max(t[1] for t in corpo), 595.28 - 50)
                        titulos = [t for t in corpo if t[2] == 12.5 and t[0] < 80]
                        for i, (x, y, _, nome) in enumerate(titulos):
                            fim = titulos[i + 1][1] if i + 1 < len(titulos) else 1e9
                            self.assertTrue([1 for t in corpo if y + 20 < t[1] < fim and t[2] <= 9.5 and valor.match(t[3])], f"{nome} sem nenhuma linha embaixo")
                        if any(t[3].startswith("Valores de hoje") for t in corpo):
                            self.assertTrue([1 for t in corpo if t[2] == 9.5 or t[2] == 9 and valor.match(t[3])], "as notas com os últimos dados")
                self.assertEqual(sum(1 for pg in pgs for t in pg if t[3].startswith("CDB Azul ")), n)
                self.assertEqual(sum(1 for pg in pgs for t in pg if t[3] == "Total"), 1 if quem == "meus" else 3)

    def test_1192_a_nota_das_colunas_so_no_pdf(self):
        h = S.gerar_relatorio(carteira()).decode()
        self.assertNotIn("Por mês, em 1 ano e em 5 anos", h, "a página não tem essas colunas")
        self.assertIn("Valores de hoje", h)
        self.assertNotIn("text-transform:uppercase;letter-spacing:.04em", h, "o alto da tabela em frase normal, como nos outros apps")

    def test_uma_pagina_sem_numero(self):
        p = ler_pdf(S.gerar_relatorio_pdf(so_meus(carteira())))
        self.assertEqual(len(p), 1)
        self.assertEqual(p[0][-1], "DESENVOLVIMENTO DE SOFTWARES", "uma página só: sem o número")

    def test_na_cor_do_app(self):
        d = carteira()
        d["ajustes"].update(cor="#ff0000", cor_dia=False)
        self.assertIn(b"1.000 0.000 0.000 rg", zlib_paginas(S.gerar_relatorio_pdf(d)), "a faixa, o IA e o $ do ícone na cor escolhida")

    def test_sem_corrigir_valores(self):
        d = carteira()
        d["ajustes"]["corrigir"] = False
        self.assertIn("Valores de hoje: o último valor informado de cada investimento. Antes do imposto de renda.",
                      textos(S.gerar_relatorio_pdf(d)))


def zlib_paginas(b):
    import re
    import zlib
    return b"".join(zlib.decompress(b[m.end():m.end() + int(m.group(1))])
                    for m in re.finditer(rb"/Length (\d+) /Filter /FlateDecode >>\nstream\n", b))


# ---------------------------------------------------------------------------------------------------------------
class TestPlanilhaDoCaixa(unittest.TestCase):
    def test_linhas(self):
        import csv
        import io
        d = dados(bancos=[{"id": "b", "nome": "Banco Azul", "contas": [{"id": "k", "pessoa": "Ana"}]}], categorias=[{"id": "c-mer", "nome": "Mercado"}],
                  recorrencias=[{"id": "r-ap", "tipo": "despesa", "descricao": "Reserva", "valor": 500, "dia": 5, "inicio": "2026-01", "aporte": True},
                                {"id": "r-seg", "tipo": "despesa", "descricao": "Seguro", "valor": 1200, "dia": 10, "inicio": "2026-03", "fim": "2027-12", "freq": "anual"}],
                  lancamentos=[{"id": "s", "tipo": "receita", "descricao": "Salário", "valor": 5000, "data": "2026-11-01", "conta": "k", "pago": True,
                                "descontos": [{"descricao": "Plano de saúde", "valor": 400, "categoria": "c-mer"}]},
                               {"id": "m", "tipo": "despesa", "descricao": "Feira", "valor": 1234.5, "data": "2026-11-03", "categoria": "c-mer", "obs": "sábado"},
                               {"id": "a", "tipo": "despesa", "descricao": "Reserva", "valor": 500, "data": "2026-11-05", "recorrencia": "r-ap", "competencia": "2026-11"},
                               {"id": "j", "tipo": "despesa", "descricao": "Ajuste", "valor": 3, "data": "2026-11-04", "ajuste": True},
                               {"id": "p", "tipo": "despesa", "descricao": "Pulado", "valor": 9, "data": "2026-11-06", "pulado": True}])
        b = S.gerar_csv_lancamentos(S.normalizar(d))
        self.assertTrue(b.startswith("\ufeff".encode()), "o Excel abre com acento")
        linhas = list(csv.reader(io.StringIO(b.decode("utf-8-sig")), delimiter=";"))
        cab, corpo = linhas[0], linhas[1:]
        col = lambda nome: [r[cab.index(nome)] for r in corpo]
        self.assertEqual(col("Tipo"), ["Recebimento", "Desconto do recebimento", "Despesa", "Despesa", "Aporte", "Aporte mensal", "Despesa fixa"])
        self.assertNotIn("Pulado", col("Descrição"))
        self.assertEqual(col("Descrição")[1], "Plano de saúde (de Salário)")
        self.assertEqual(col("Valor")[2], "1.234,50", "como no Brasil")
        self.assertEqual(col("Situação")[:3], ["Recebido", "Pago", "A pagar"])
        self.assertEqual(col("Categoria")[3], "Ajuste de saldo")
        self.assertEqual(col("Conta")[:2], ["Banco Azul · Ana"] * 2, "o desconto sai da mesma conta")
        self.assertEqual(col("Data")[-2:], ["todo dia 5", "todo ano, dia 10/03"])
        self.assertEqual(col("Situação")[-1], "desde 2026-03 até 2027-12")
        self.assertEqual(col("Fixo")[-2:], ["Sim", "Anual"])


class TestPedidosAIA(unittest.TestCase):
    def test_instrucoes_por_modo(self):
        d = S.normalizar(dados(bancos=[{"id": "b", "nome": "Banco Azul"}], investimentos=[{"id": "i1", "nome": "CDB Azul", "banco": "b", "valor": 1500}]))
        h = S.ia_prompt(d, "holerite", False, "Salário bruto 5.000")
        self.assertIn("recibos de pagamento", h)
        self.assertIn("<<<\nSalário bruto 5.000\n>>>", h)
        self.assertIn("Leia o anexo.", S.ia_prompt(d, "holerite", True, ""))
        inv = S.ia_prompt(d, "invest", True, "")
        self.assertIn("i1 | CDB Azul | Banco Azul | 1500.00", inv, "a IA vê o que já existe para não duplicar")
        self.assertIn("Leia o texto colado", S.ia_prompt(d, "invest", False, "aplicação"))

    def test_ler_uma_imagem_guardada(self):
        import base64
        Trocar(self, IA_MOCK=True)
        S.salvar(S.vazio(), versao=False)
        f = S.salvar_foto({"jpg": base64.b64encode(JPG).decode()})["arquivo"]
        r = S.ia_ler({"modo": "invest", "foto": f})
        self.assertEqual(r["entidade"], "ai_task.simulada")
        self.assertTrue(r["itens"])
        with self.assertRaisesRegex(ValueError, "A imagem não foi encontrada"):
            S.ia_ler({"modo": "invest", "foto": "20990101-000000-ffffff.jpg"})

    def test_ia_dos_precos_no_home_assistant(self):
        resp = {"r": (200, {"service_response": {"data": {"planos": []}}})}
        ha = ServidorFalso({"/services/ai_task/generate_data": lambda h, c: resp["r"]})
        self.addCleanup(ha.fechar)
        Trocar(self, TOKEN="t", HA_API=ha.url, IA_MOCK=False)
        d = dados()
        d["ajustes"]["ia_entidade"] = "ai_task.minha"
        self.assertEqual(S.ia_gerar(d, "GerencIA: preços", "leia"), {"planos": []})
        enviado = json.loads(ha.pedidos[-1][3])
        self.assertEqual((enviado["entity_id"], enviado["task_name"]), ("ai_task.minha", "GerencIA: preços"))
        resp["r"] = (200, {"service_response": {}})
        with self.assertRaisesRegex(ValueError, "não devolveu"):
            S.ia_gerar(d, "x", "y")
        resp["r"] = (500, "pane")
        with self.assertRaisesRegex(S.ErroHA, "^A IA não respondeu. Tente de novo.$") as cm:
            S.ia_gerar(d, "x", "y")
        self.assertIn("recusou o pedido: pane", cm.exception.tecnico)

    def test_pagina_de_verdade(self):
        html = "<html><body>Plano R$ 23,90 por mês</body></html>"
        srv = ServidorFalso({"/precos": (200, html)})
        self.addCleanup(srv.fechar)
        Trocar(self, FONTES_MOCK=None)
        self.assertEqual(S.buscar_pagina({"id": "x", "url": srv.url + "/precos"}), html)
        cab = srv.pedidos[-1][2]
        self.assertIn("GerencIA/", cab["User-Agent"])
        self.assertTrue(cab["Accept-Language"].startswith("pt-BR"))


class TestSensorDeUsoDaIA(unittest.TestCase):
    def setUp(self):
        self.ha = ServidorFalso({})
        self.ha.rotas = _Tudo200()
        self.addCleanup(self.ha.fechar)
        Trocar(self, TOKEN="t", HA_API=self.ha.url, IA_MOCK=False)
        d = dados()
        d["ajustes"]["sensores"] = True
        S.salvar(d, versao=False)

    def test_publica_as_chamadas_de_hoje(self):
        S.registrar_uso("caixa", "ai_task.x", 100, 50, 1, 1.0, "ok")
        S.publicar_uso_sensor()
        p = [x for x in self.ha.pedidos if x[1] == "/states/" + S.USO_SENSOR]
        corpo = json.loads(p[-1][3])
        self.assertGreaterEqual(corpo["state"], 1)
        self.assertEqual(corpo["attributes"]["unit_of_measurement"], "chamadas")
        self.assertIn("caixa", corpo["attributes"]["por_tipo"])

    def test_sem_sensores_ou_sem_ia_nao_publica(self):
        d = S.ler()
        d["ajustes"]["ia"] = False
        S.salvar(d, versao=False)
        S.publicar_uso_sensor()
        self.assertEqual([x for x in self.ha.pedidos if x[0] == "POST" and x[1] == "/states/" + S.USO_SENSOR], [])

    def test_home_assistant_fora_nao_quebra(self):
        Trocar(self, HA_API=f"http://127.0.0.1:{porta_fechada()}")
        S._uso_sensor["dia"] = None
        S.publicar_uso_sensor()
        self.assertEqual(S._uso_sensor["dia"], S.uso_dia())


# ---------------------------------------------------------------------------------------------------------------
class TestRotina(unittest.TestCase):
    def test_uma_volta(self):
        """A rotina de 15 em 15 minutos: índices (se precisa), o ponto do dia, a conexão com outros apps e as dicas."""
        srv = ServidorFalso({f"/serie/{s}/ultimos/1": (200, [{"data": "31/10/2026", "valor": "12"}]) for s in (432, 4389, 13522, 226)})
        self.addCleanup(srv.fechar)
        d = dados(investimentos=[{"id": "x", "valor": 100, "indexador": "parado"}])
        d["indices"]["fonte"] = "padrao"
        S.salvar(d, versao=False)
        S.gravar_arquivo(S.ARQ, json.dumps(dict(S.ler(), historico=[])))

        class Para(Exception):
            pass

        def dormir(_):
            raise Para()

        Trocar(self, BCB=srv.url + "/serie/{s}", FONTES_MOCK=FONTES, IA_MOCK=True)
        # os sensores em segundo plano ficariam rodando depois daqui e chegariam no Home Assistant de mentira do próximo teste
        Trocar(self, publicar_sensores_async=lambda d: None)
        Trocar(self, time=type("T", (), {"sleep": staticmethod(dormir), "time": staticmethod(time.time)}))
        with self.assertRaises(Para):
            S.rotina()
        d = S.ler()
        self.assertEqual((d["indices"]["fonte"], d["indices"]["cdi"]), ("bcb", 12.0))
        self.assertEqual([h["d"] for h in d["historico"]], [date.today().isoformat()], "o ponto de hoje")
        self.assertTrue(os.path.exists(os.path.join(S.SHARE_DIR, "integracao.json")), "a conexão com outros apps publicada")


class TestRotinaComOsDadosEstragados(unittest.TestCase):
    def test_1_192_as_fotos_nao_somem(self):
        """1.192.0: com os dados que não abriram, a casa parece vazia, e a limpeza das fotos que ninguém usa apagaria todas."""
        for f in os.listdir(S.VERSOES) if os.path.isdir(S.VERSOES) else []:
            os.remove(os.path.join(S.VERSOES, f))
        self.addCleanup(lambda: S.salvar(dados(), versao=False, por_cima=True))
        os.makedirs(S.FOTOS, exist_ok=True)
        foto = os.path.join(S.FOTOS, "20260101-101010-abcdef.jpg")
        with open(foto, "wb") as f:
            f.write(b"\xff\xd8" + b"0" * 300)
        os.utime(foto, (time.time() - 90 * 86400,) * 2)
        self.addCleanup(lambda: os.path.exists(foto) and os.remove(foto))
        S.gravar_arquivo(S.ARQ, '{"investimentos": [{"fotos": ["20260101-101010-abcdef.jpg"')

        class Para(Exception):
            pass

        def dormir(_):
            raise Para()

        Trocar(self, time=type("T", (), {"sleep": staticmethod(dormir), "time": staticmethod(time.time)}))
        for laco in (S.rotina, S.rotina_oport):
            with self.assertRaises(Para):
                laco()
        self.assertTrue(os.path.exists(foto))
        self.assertEqual(S.dados_aviso(), {"nao_abriu": True})



if __name__ == "__main__":
    unittest.main()
