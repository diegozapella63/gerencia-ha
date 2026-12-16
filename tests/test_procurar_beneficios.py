"""1.161.0 (o dono: "e também uma opção nos beneficios cartões para procurar de todos, igual já temos no pesquisa das ias";
"e no beneficio geral também uma opção com IA para pesquisar os benefícios gerais"): o Procurar de todos de Mais ›
Benefícios, no servidor (o lote em segundo plano, o que ele achou para conferir, as rotas e a ferramenta
procurar_beneficios do CorrerIA). A tela fica no test_tela_beneficios. Bancos, pessoas e fixos inventados."""
import json
import os
import time
import unittest
from unittest import mock

from tests.base import Servidor, importar_servidor

S = importar_servidor()

BANCOS = [{"id": "b-azul", "nome": "Banco Azul", "cor": "#2563EB", "contas": [
              {"id": "c-ana", "pessoa": "Ana", "cartao": True}, {"id": "c-beto", "pessoa": "Beto", "cartao": True}]},
          {"id": "b-verde", "nome": "Banco Verde", "contas": [{"id": "c-verde", "pessoa": "Ana", "cartao": False}]}]
FIXO = {"id": "r-sol", "tipo": "despesa", "descricao": "Plano Sol", "valor": 110, "dia": 5, "freq": "mensal", "inicio": "2026-01"}
VIP = {"id": "bn-vip", "nome": "Sala VIP", "origem": "conta:c-ana", "tipo": "contagem", "total": 6, "renova": "ano", "desde": "2026-03-15", "usos": []}


def esperar_fim(t=20):
    fim = time.time() + t
    while time.time() < fim:
        if not (S.lote_ben_estado()["lote"] or {}).get("andando"):
            return S.lote_ben_estado()
        time.sleep(0.05)
    raise AssertionError("o lote não terminou")


class Base(unittest.TestCase):
    def setUp(self):
        esperar_fim()
        with S.TRAVA:
            d = S.ler()
            self.antes = {k: d.get(k) for k in ("bancos", "recorrencias", "beneficios", "ajustes")}
            d.update(bancos=json.loads(json.dumps(BANCOS)), recorrencias=[dict(FIXO)], beneficios=[dict(VIP)])
            d["ajustes"]["ia"] = True
            S.salvar(d, versao=False)
        S._sem_temporario(S.ACHADOS_ARQ)
        with S._trava_lote_ben:
            S.LOTE_BEN.clear()
        self.addCleanup(self.voltar)

    def voltar(self):
        esperar_fim()
        with S.TRAVA:
            d = S.ler()
            d.update({k: v for k, v in self.antes.items() if v is not None})
            S.salvar(d, versao=False)
        S._sem_temporario(S.ACHADOS_ARQ)


class TestLote(Base):
    def test_os_grupos(self):
        d = S.ler()
        self.assertEqual(S.origens_lote(d, "cartoes"), [("conta:c-ana", "Banco Azul · Ana"), ("conta:c-beto", "Banco Azul · Beto")])
        self.assertEqual(S.origens_lote(d, "gerais"), [("conta:c-verde", "Banco Verde · Ana"), ("fixo:r-sol", "Plano Sol")])
        self.assertEqual(S.contas_com_cartao(d), {"conta:c-ana", "conta:c-beto"})

    def test_os_que_faltam_e_o_que_achou(self):
        r = S.lote_ben_comecar({"grupo": "cartoes"})
        self.assertEqual((r["lote"]["grupo"], r["lote"]["total"], r["lote"]["andando"]), ("cartoes", 1, True), "só o Beto não tem benefício")
        self.assertNotIn("parar", r["lote"], "o parar fica só no servidor")
        self.assertEqual(S.lote_ben_comecar({"grupo": "gerais"})["lote"]["grupo"], "cartoes", "um lote por vez: o segundo acompanha o primeiro")
        r = esperar_fim()
        self.assertEqual({k: r["lote"][k] for k in ("feitos", "achou", "sem", "falhou", "andando", "erro")},
                         {"feitos": 1, "achou": 1, "sem": 0, "falhou": 0, "andando": False, "erro": ""})
        a = r["achados"]["conta:c-beto"]
        self.assertEqual((a["nome"], a["origem"], a["memoria"]), ("Banco Azul · Beto", "conta:c-beto", True))
        self.assertTrue(a["beneficios"], "o que a IA sabe do cartão")
        with self.assertRaises(ValueError) as cm:
            S.lote_ben_comecar({"grupo": "cartoes"})
        self.assertEqual(str(cm.exception), "Todos os cartões já têm benefícios.", "o achado para conferir também conta")
        r = S.achado_tirar({"origem": "conta:c-beto"})
        self.assertEqual(r["achados"], {})
        with self.assertRaises(ValueError):
            S.achado_tirar({"origem": "nada"})

    def test_1_176_o_para_ganhar_mais(self):
        """1.176.0 (o dono: "faltou essa opção do varios de uma vez dentro do para ganhar mais"): o grupo metas, todas as
        contas e os fixos; os que faltam são os sem oportunidade (o benefício não conta) e sem achado."""
        d = S.ler()
        self.assertEqual([c for c, _ in S.origens_lote(d, "metas")], ["conta:c-ana", "conta:c-beto", "conta:c-verde", "fixo:r-sol"])
        with S.TRAVA:
            d = S.ler()
            antes = d.get("metas")
            d["metas"] = [{"id": "m-beto", "tipo": "investido", "origem": "conta:c-beto", "valor": 1000, "periodo": "mes", "ganha": "Sala VIP"}]
            S.salvar(d, versao=False)

        def volta():
            esperar_fim()
            with S.TRAVA:
                d = S.ler()
                d["metas"] = antes or []
                S.salvar(d, versao=False)
        self.addCleanup(volta)
        r = S.lote_ben_comecar({"grupo": "metas"})
        self.assertEqual((r["lote"]["grupo"], r["lote"]["total"]), ("metas", 3), "o Beto já tem oportunidade; o benefício da Ana não conta aqui")
        r = esperar_fim()
        self.assertEqual(sorted(r["achados"]), ["conta:c-ana", "conta:c-verde", "fixo:r-sol"])
        with self.assertRaises(ValueError) as cm:
            S.lote_ben_comecar({"grupo": "metas"})
        self.assertEqual(str(cm.exception), "Todos já têm oportunidades.", "o achado para conferir também conta")
        r = S.lote_ben_comecar({"grupo": "metas", "origens": ["conta:c-beto"]})
        self.assertEqual(r["lote"]["total"], 1, "o Todos manda todas")
        esperar_fim()
        with S.TRAVA:
            d = S.ler()
            d["bancos"], d["recorrencias"] = [], []
            S.salvar(d, versao=False)
        with self.assertRaises(ValueError) as cm:
            S.lote_ben_comecar({"grupo": "metas"})
        self.assertEqual(str(cm.exception), "Nenhuma conta nem fixo.")

    def test_escolher_quais(self):
        r = S.lote_ben_comecar({"grupo": "gerais", "origens": ["fixo:r-sol", "conta:c-ana", "fixo:outro"]})
        self.assertEqual(r["lote"]["total"], 1, "só o que é do grupo")
        self.assertEqual(sorted(esperar_fim()["achados"]), ["fixo:r-sol"])
        for corpo, erro in (({"grupo": "outro"}, "cartoes, gerais ou metas"), ({"grupo": "gerais", "origens": "fixo:r-sol"}, "numa lista"),
                            ({"grupo": "gerais", "origens": ["conta:c-ana"]}, "pelo menos um"),
                            ({"grupo": "gerais"}, None)):
            if erro is None:  # o Banco Verde ainda falta
                self.assertEqual(S.lote_ben_comecar(corpo)["lote"]["total"], 1)
                esperar_fim()
                with self.assertRaises(ValueError) as cm:
                    S.lote_ben_comecar(corpo)
                self.assertEqual(str(cm.exception), "Todos já têm benefícios.")
                continue
            with self.assertRaises(ValueError) as cm:
                S.lote_ben_comecar(corpo)
            self.assertIn(erro, str(cm.exception))

    def test_sem_ia_e_sem_cartao(self):
        with S.TRAVA:
            d = S.ler()
            d["ajustes"]["ia"] = False
            S.salvar(d, versao=False)
        with self.assertRaises(ValueError) as cm:
            S.lote_ben_comecar({"grupo": "cartoes"})
        self.assertIn("Usar IA", str(cm.exception))
        with S.TRAVA:
            d = S.ler()
            d["ajustes"]["ia"] = True
            d["bancos"] = [BANCOS[1]]
            d["recorrencias"] = []
            S.salvar(d, versao=False)
        for g, erro in (("cartoes", "Nenhuma conta com cartão."), ):
            with self.assertRaises(ValueError) as cm:
                S.lote_ben_comecar({"grupo": g})
            self.assertEqual(str(cm.exception), erro)
        with S.TRAVA:
            d = S.ler()
            d["bancos"] = [BANCOS[0]]
            S.salvar(d, versao=False)
        with self.assertRaises(ValueError) as cm:
            S.lote_ben_comecar({"grupo": "gerais"})
        self.assertEqual(str(cm.exception), "Nenhum fixo nem conta sem cartão.")

    def test_parar(self):
        lento = lambda corpo: (time.sleep(0.4), {"beneficios": [], "oportunidades": [], "origem": corpo["origem"]})[1]
        with mock.patch.object(S, "beneficios_ler", side_effect=lento):
            S.lote_ben_comecar({"grupo": "gerais", "origens": ["conta:c-verde", "fixo:r-sol"]})
            time.sleep(0.1)
            r = S.lote_ben_parar()
            self.assertTrue(r["lote"]["andando"])
            r = esperar_fim()
        self.assertEqual((r["lote"]["feitos"], r["lote"]["total"]), (1, 2), "o que já estava sendo procurado termina; o resto, não")
        self.assertFalse(S.lote_ben_parar()["lote"]["andando"], "parado, o Parar não faz nada")

    def test_a_ia_que_nao_sabe_e_a_que_falha(self):
        respostas = iter([ValueError("A IA não sabe os benefícios de Plano Sol. Mande um print."), RuntimeError("caiu")])

        def ler(corpo):
            raise next(respostas)
        with mock.patch.object(S, "beneficios_ler", side_effect=ler), mock.patch.object(S, "log"):
            S.lote_ben_comecar({"grupo": "gerais", "origens": ["fixo:r-sol", "conta:c-verde"]})
            r = esperar_fim()
        self.assertEqual({k: r["lote"][k] for k in ("feitos", "achou", "sem", "falhou", "erro")},
                         {"feitos": 2, "achou": 0, "sem": 1, "falhou": 1, "erro": ""}, "uma falha só não para o lote")
        with mock.patch.object(S, "beneficios_ler", side_effect=ValueError("A IA do Home Assistant não respondeu.")):
            with S.TRAVA:
                d = S.ler()
                d["recorrencias"] = [dict(FIXO, id=f"r-{i}", descricao=f"Plano {i}") for i in range(5)]
                S.salvar(d, versao=False)
            S.lote_ben_comecar({"grupo": "gerais"})
            r = esperar_fim()
        self.assertEqual((r["lote"]["feitos"], r["lote"]["falhou"], r["lote"]["erro"]), (3, 3, "A IA do Home Assistant não respondeu."),
                         "três falhas seguidas param, com o porquê")

    def test_a_ia_desligada_no_meio(self):
        def ler(corpo):
            with S.TRAVA:
                d = S.ler()
                d["ajustes"]["ia"] = False
                S.salvar(d, versao=False)
            return {"beneficios": [{"nome": "X"}], "oportunidades": [], "origem": corpo["origem"]}
        with mock.patch.object(S, "beneficios_ler", side_effect=ler):
            S.lote_ben_comecar({"grupo": "gerais", "origens": ["conta:c-verde", "fixo:r-sol"]})
            r = esperar_fim()
        self.assertEqual((r["lote"]["feitos"], r["lote"]["erro"]), (1, "A IA foi desligada."))

    def test_o_arquivo_estragado_e_o_comecar_do_zero(self):
        with open(S.ACHADOS_ARQ, "w", encoding="utf-8") as f:
            f.write("[1, 2]")
        self.assertEqual(S.achados_ler(), {})
        with open(S.ACHADOS_ARQ, "w", encoding="utf-8") as f:
            f.write('{"conta:c-ana": {"nome": "A"}, "outro": {}, "fixo:r-sol": 3}')
        self.assertEqual(S.achados_ler(), {"conta:c-ana": {"nome": "A"}})
        S.zerar_extras()
        self.assertFalse(os.path.exists(S.ACHADOS_ARQ), "o Começar do zero apaga o que estava para conferir")


class TestFerramenta(Base):
    def usar(self, **a):
        return S.usar_ferramenta({"nome": "procurar_beneficios", "argumentos": a, "cliente": "CorrerIA"})["texto"]

    def test_pelo_correria(self):
        f = next(x for x in S.ferramentas.FERRAMENTAS if x["nome"] == "procurar_beneficios")
        self.assertTrue(f["grava"])
        self.assertEqual(f["entrada"]["required"], ["grupo"])
        t = self.usar(grupo="cartoes")
        self.assertEqual(t, "Procurando os benefícios de 1 em segundo plano. O que a IA achar fica em Mais › Benefícios para conferir e cadastrar.")
        self.assertEqual(S.CORRERIA_USO["ultimo"]["nome"], "procurar_beneficios")
        self.assertTrue(self.usar(grupo="gerais", quais=["plano sol"]).startswith("Já tem uma procura andando: "), "um por vez")
        esperar_fim()
        self.assertIn("Procurando os benefícios de 2", self.usar(grupo="gerais", quais=["Plano Sol", "Verde"]))
        esperar_fim()
        self.assertIn("Procurando os benefícios de 1", self.usar(grupo="gerais", quais="Plano Sol"))
        esperar_fim()

    def test_os_erros(self):
        for a, parte in (({"grupo": "outro"}, "cartoes ou gerais"), ({"grupo": "cartoes", "quais": ["Roxo"]}, "Não achei «Roxo». Os que valem: Banco Azul · Ana, Banco Azul · Beto."),
                         ({"grupo": "cartoes", "quais": ["Azul"]}, "Mais de um com «Azul»")):
            with self.assertRaises(ValueError) as cm:
                self.usar(**a)
            self.assertIn(parte, str(cm.exception))
        with S.TRAVA:
            d = S.ler()
            d["ajustes"]["ia"] = False
            S.salvar(d, versao=False)
        with self.assertRaises(ValueError) as cm:
            self.usar(grupo="cartoes")
        self.assertIn("A IA está desligada", str(cm.exception))


class TestRotas(unittest.TestCase):
    def test_as_rotas(self):
        sv = Servidor()
        self.addCleanup(sv.parar)
        st, _, d = sv.get("/api/state")
        d.update(bancos=BANCOS, recorrencias=[FIXO], beneficios=[VIP])
        d["ajustes"]["ia"] = True
        self.assertEqual(sv.put("/api/state", d)[0], 200)
        st, _, r = sv.get("/api/beneficios/lote")
        self.assertEqual((st, r), (200, {"lote": None, "achados": {}}))
        st, _, r = sv.post("/api/beneficios/lote", {"grupo": "cartoes"})
        self.assertEqual((st, r["lote"]["total"]), (200, 1))
        sv.post("/api/beneficios/lote/parar")
        for _ in range(200):
            st, _, r = sv.get("/api/beneficios/lote")
            if not r["lote"]["andando"]:
                break
            time.sleep(0.05)
        self.assertFalse(r["lote"]["andando"])
        st, _, r = sv.post("/api/beneficios/achados/tirar", {"origem": "conta:c-beto"})
        self.assertEqual((st, r["achados"]), (200, {}))
        st, _, r = sv.post("/api/beneficios/lote", {"grupo": "nada"})
        self.assertEqual(st, 400)


if __name__ == "__main__":
    unittest.main()
