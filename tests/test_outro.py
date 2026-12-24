"""1.192.0: o Outro em toda escolha de tempo (o dono: "todos esses casos deve ter uma opção 'Outros' para que a pessoa tenha a
libverdade total de indicar a cada quantos dias ela quer fazer/ quantas horas, etc..."), do lado do servidor: o fixo de tantos
em tantos meses, a renovação do benefício, o período da oportunidade e as buscas sozinhas. Com a casa inventada (Ana, Beto)."""
import copy
import csv
import io
import json
import unittest
from datetime import date, datetime
from unittest import mock

from tests.base import importar_servidor
S = importar_servidor()
import calc  # noqa: E402
import chat  # noqa: E402
import ferramentas as F  # noqa: E402
import integracao as I  # noqa: E402
import promocoes as P  # noqa: E402
from tests.test_integracao import dados  # noqa: E402

HOJE = date(2026, 11, 2)
TRES = {"id": "r-3", "tipo": "despesa", "descricao": "Condomínio", "valor": 300, "dia": 31, "inicio": "2026-08", "freq": "meses", "cada": 3}
DOIS_ANOS = {"id": "r-24", "tipo": "despesa", "descricao": "Revisão do carro", "valor": 1200, "dia": 15, "inicio": "2026-03", "freq": "meses", "cada": 24}


def meses(r, de, n):
    """Em que meses, dos n a partir de `de`, o fixo acontece."""
    return [ym for ym in (calc._ym_mais(de, k) for k in range(n)) if calc.ativa_em(r, ym)]


class TestNumero(unittest.TestCase):
    def test_a_faixa(self):
        for un, n in (("dias", 1), ("dias", 365), ("meses", 120), ("meses", 3.0)):
            self.assertEqual(calc.numero_outro(un, n), n)
            self.assertIsInstance(calc.numero_outro(un, n), int)
        for un, n in (("dias", 0), ("dias", 366), ("meses", 121), ("meses", -3), ("meses", 2.5), ("meses", "3"), ("meses", True), ("meses", None), ("dias", float("nan")), ("dias", float("inf"))):
            with self.subTest(un=un, n=n), self.assertRaisesRegex(ValueError, r"^De 1 a (365 dias|120 meses)\.$"):
                calc.numero_outro(un, n)

    def test_em_palavras(self):
        self.assertEqual([calc.cada_meses(n) for n in (1, 2, 3, 12, 18, 24, 120)], ["todo mês", "a cada 2 meses", "a cada 3 meses", "todo ano", "a cada 18 meses", "a cada 2 anos", "a cada 10 anos"])
        self.assertEqual([calc.por_tempo(calc.cada_meses(n)) for n in (1, 3, 12)], ["por mês", "a cada 3 meses", "por ano"])


class TestFixo(unittest.TestCase):
    def test_o_que_fica_guardado(self):
        for (repete, cada), fica in ((("mensal", None), {}), (("anual", None), {"freq": "anual"}), (("meses", 3), {"freq": "meses", "cada": 3}), (("meses", 24), {"freq": "meses", "cada": 24}),
                                     (("meses", 1), {}), (("meses", 12), {"freq": "anual"}), (("mensal", 7), {})):
            with self.subTest(repete=repete, cada=cada):
                self.assertEqual(calc.repeticao(repete, cada), fica)
        for cada in (0, 121, 2.5, "3", None, True):
            with self.subTest(cada=cada), self.assertRaises(ValueError):
                calc.repeticao("meses", cada)

    def test_em_que_meses_acontece(self):
        self.assertEqual(meses(TRES, "2026-01", 24), ["2026-08", "2026-11", "2027-02", "2027-05", "2027-08", "2027-11"], "a contagem é do começo, e atravessa o ano")
        self.assertEqual(meses(dict(TRES, fim="2027-02"), "2026-01", 24), ["2026-08", "2026-11", "2027-02"])
        self.assertEqual(meses(DOIS_ANOS, "2026-01", 60), ["2026-03", "2028-03", "2030-03"])
        self.assertEqual(meses(dict(TRES, inicio="2026-12", cada=2), "2026-11", 6), ["2026-12", "2027-02", "2027-04"])
        self.assertEqual(meses(dict(TRES, inicio="torto"), "2026-01", 24), [], "um começo estragado não derruba a conta")

    def test_o_de_antes_continua_igual(self):
        mensal, anual = {"id": "m", "dia": 5, "inicio": "2026-03"}, {"id": "a", "dia": 5, "inicio": "2026-03", "freq": "anual"}
        self.assertEqual(meses(mensal, "2026-01", 14), [calc._ym_mais("2026-03", k) for k in range(12)])
        self.assertEqual(meses(anual, "2026-01", 30), ["2026-03", "2027-03", "2028-03"])
        self.assertEqual((calc.meses_fixo(mensal), calc.meses_fixo(anual)), (1, 12))
        for ruim in (None, 0, 500, "3", 1.5):
            self.assertEqual(calc.meses_fixo(dict(TRES, cada=ruim)), 1, "o cada estragado: todo mês, como sem o freq")
        d = dict(S.vazio(), recorrencias=[mensal, anual, copy.deepcopy(TRES)])
        self.assertEqual(S.normalizar(d)["recorrencias"], [mensal, anual, TRES], "nada do que está gravado muda")

    def test_as_ocorrencias_no_fim_do_mes_e_no_bissexto(self):
        d = {"recorrencias": [TRES], "lancamentos": [], "bancos": [], "categorias": []}
        em = lambda ym: [(l["descricao"], l["data"], l["valor"]) for l in calc.ocorrencias_mes(d, ym)]
        self.assertEqual([em(ym) for ym in ("2026-10", "2026-11", "2026-12", "2027-02", "2028-02")],
                         [[], [("Condomínio", "2026-11-30", 300)], [], [("Condomínio", "2027-02-28", 300)], [("Condomínio", "2028-02-29", 300)]])

    def test_a_media_por_mes(self):
        self.assertEqual([calc.mensal_recorrencia(r) for r in (TRES, DOIS_ANOS, dict(TRES, freq="anual"), {"valor": 300})], [100, 50, 25, 300])

    def test_ainda_vale(self):
        self.assertTrue(calc.ainda_vale(DOIS_ANOS, "2026-11"), "só volta em 2028, mas continua")
        self.assertFalse(calc.ainda_vale(dict(DOIS_ANOS, fim="2028-02"), "2026-11"), "acaba antes da próxima vez")
        self.assertFalse(calc.ainda_vale(dict(TRES, fim="2027-01"), "2026-11"))
        self.assertTrue(calc.ainda_vale({"dia": 1, "inicio": "2027-06"}, "2026-11"))

    def test_quando(self):
        self.assertEqual([calc.quando_fixo(r) for r in (TRES, DOIS_ANOS, dict(TRES, freq="anual"), {"dia": 10, "inicio": "2026-01"})],
                         ["a cada 3 meses, dia 31", "a cada 2 anos, dia 15/03", "todo ano, dia 31/08", "todo dia 10"])


class TestContrato(unittest.TestCase):
    """O CronologIA lança e lê as contas pela API de integração: freq meses com o cada, igual dos dois lados."""
    NOVA = {"descricao": "Condomínio", "valor": 300, "vencimento": "2026-11-30", "repete": "meses"}

    def test_nova_de_tantos_em_tantos_meses(self):
        d = dados()
        cid = I.nova(d, dict(self.NOVA, cada=3))
        r = d["recorrencias"][-1]
        self.assertEqual((cid, r["freq"], r["cada"], r["dia"], r["inicio"]), (f"v:{r['id']}:2026-11", "meses", 3, 30, "2026-11"))
        da = lambda de, ate: [c["vencimento"] for c in I.listar(d, de, ate, HOJE)["contas"] if c["descricao"] == "Condomínio"]
        self.assertEqual([da(date(2026, 11, 1), date(2027, 2, 28)), da(date(2026, 12, 1), date(2027, 1, 31))], [["2026-11-30", "2027-02-28"], []])

    def test_doze_e_um(self):
        d = dados()
        for cada, freq in ((12, "anual"), (1, None)):
            I.nova(d, dict(self.NOVA, cada=cada))
            self.assertEqual((d["recorrencias"][-1].get("freq"), d["recorrencias"][-1].get("cada")), (freq, None))

    def test_fora_da_faixa_nada_e_gravado(self):
        d = dados()
        antes = copy.deepcopy(d)
        for cada in (None, 0, 121, 2.5, "3"):
            with self.subTest(cada=cada), self.assertRaisesRegex(ValueError, "De 1 a 120 meses"):
                I.nova(d, dict(self.NOVA, cada=cada))
        self.assertEqual(d, antes)

    def test_o_que_ele_entende(self):
        self.assertEqual(I.listar(dados(), date(2026, 11, 1), date(2026, 11, 30), HOJE)["repete"], ["nao", "mensal", "anual", "meses"])


class TestFerramentas(unittest.TestCase):
    def setUp(self):
        self.d = dados()
        self.d.update(ajustes={}, categorias=calc.categorias_padrao() + self.d["categorias"], beneficios=[], metas=[])

    def usar(self, ferramenta, **a):
        return F.chamar(ferramenta, a, self.d, HOJE)[0]

    def erro(self, parte, ferramenta, **a):
        antes = copy.deepcopy(self.d)
        with self.assertRaisesRegex(F.ErroFerramenta, parte):
            F.chamar(ferramenta, a, self.d, HOJE)
        self.assertEqual(self.d, antes, "nada foi gravado")

    def test_novo_fixo(self):
        t = self.usar("novo_fixo", tipo="despesa", descricao="Condomínio", valor=300, data="2026-11-10", repete="meses", cada=3)
        self.assertIn("a cada 3 meses, dia 10", t)
        r = self.d["recorrencias"][-1]
        self.assertEqual((r["freq"], r["cada"], r["inicio"]), ("meses", 3, "2026-11"))
        self.assertIn("a cada 2 anos, dia 10/11", self.usar("novo_fixo", tipo="despesa", descricao="Revisão", valor=900, data="2026-11-10", repete="meses", cada=24))
        self.usar("novo_fixo", tipo="despesa", descricao="IPVA", valor=900, data="2026-11-10", repete="meses", cada=12)
        self.assertEqual((self.d["recorrencias"][-1]["freq"], "cada" in self.d["recorrencias"][-1]), ("anual", False))
        novo = dict(tipo="despesa", descricao="X", valor=3, data="2026-11-10")
        self.erro("de 2 a 120 meses", "novo_fixo", **novo, repete="meses")
        self.erro("de 2 a 120 meses", "novo_fixo", **novo, repete="meses", cada=300)
        self.erro("mensal, anual ou meses", "novo_fixo", **novo, repete="semanal")
        # o cada sem o repete meses: antes, o fixo ficava de todo mês sem dizer nada
        for a, fica in (({"cada": 3}, ("meses", 3)), ({"cada": 3, "repete": "mensal"}, ("meses", 3)), ({"cada": 12}, ("anual", None)), ({"cada": 1}, (None, None)),
                        ({"cada": 1, "repete": "anual"}, ("anual", None)), ({"cada": 12, "repete": "anual"}, ("anual", None))):
            self.usar("novo_fixo", **novo, **a)
            r = self.d["recorrencias"][-1]
            self.assertEqual((r.get("freq"), r.get("cada")), fica, a)
        self.erro("a cada 2 anos é repete meses com cada 24", "novo_fixo", **novo, repete="anual", cada=2)

    def test_os_fixos_nas_leituras(self):
        self.d["recorrencias"] += [copy.deepcopy(TRES), dict(DOIS_ANOS, descricao="Deezer anual")]
        fixos = {f["descricao"]: f for f in json.loads(self.usar("cadastros"))["fixos"]}
        self.assertEqual([(fixos[n]["repete"], fixos[n].get("cada")) for n in ("Internet", "Condomínio", "Deezer anual")], [("mensal", None), ("meses", 3), ("meses", 24)])
        self.assertIn("a cada 3 meses, dia 12", self.usar("editar_fixo", id="r-3", dia=12))
        self.assertEqual(json.loads(F.texto_assinaturas(self.d, HOJE)), {"total_mes": 50, "assinaturas": [{"nome": "Deezer anual", "valor_mes": 50}]}, "a média por mês, sem o dia")

    def test_o_beneficio(self):
        vip = dict(nome="Sala VIP", tipo="contagem", total=6, descricao="Acesso à sala do aeroporto.")
        self.assertIn("renova a cada 6 meses", self.usar("novo_beneficio", **vip, renova="meses", cada=6))
        b = self.d["beneficios"][-1]
        self.assertEqual((b["renova"], b["cada"]), ("meses", 6))
        self.assertIn("renova a cada 15 dias", self.usar("editar_beneficio", beneficio=b["id"], renova="dias", cada=15))
        self.assertIn("renova a cada 20 dias", self.usar("editar_beneficio", beneficio=b["id"], cada=20))
        self.assertEqual((b["renova"], b["cada"]), ("dias", 20), "só o cada: a unidade fica")
        self.erro("de 1 a 120 meses", "editar_beneficio", beneficio=b["id"], renova="meses")  # os 20 dias não viram 20 meses
        self.erro("de 1 a 365 dias", "editar_beneficio", beneficio=b["id"], cada=0)
        self.assertIn("renova todo ano", self.usar("editar_beneficio", beneficio=b["id"], renova="meses", cada=12))
        self.assertEqual((b["renova"], "cada" in b), ("ano", False))
        self.erro("só com renova dias ou meses", "editar_beneficio", beneficio=b["id"], cada=3)
        self.erro("mes, ano, dias ou meses", "editar_beneficio", beneficio=b["id"], renova="semana")
        lido = F.texto_arquivo_lido("beneficios", {"beneficios": [dict(vip, renova="ano"), dict(vip, nome="Vale", renova="nunca")]})
        self.assertIn("Sala VIP: 6 (contagem), renova todo ano [", lido)
        self.assertIn("Vale: 6 (contagem) [", lido)

    def test_a_oportunidade(self):
        t = self.usar("nova_meta", tipo="gasto", origem="Banco Azul", valor=9000, ganha="Sala VIP", periodo="meses", cada=3)
        self.assertTrue(t.endswith("Sala VIP: com R$ 9.000,00 gastos na conta a cada 3 meses."), t)
        m = self.d["metas"][-1]
        self.assertEqual((m["periodo"], m["cada"], calc.progresso_meta(m, self.d, HOJE)["pede"]), ("meses", 3, 3000.0))
        self.assertIn("a cada 6 meses", self.usar("editar_meta", meta=m["id"], cada=6))
        self.assertIn("por ano", self.usar("editar_meta", meta=m["id"], periodo="ano"))
        self.assertEqual((m["periodo"], "cada" in m), ("ano", False))
        self.erro("só com periodo meses", "editar_meta", meta=m["id"], cada=3)
        self.erro("de 2 a 120 meses", "editar_meta", meta=m["id"], periodo="meses")
        self.erro("mes, ano ou meses", "nova_meta", tipo="gasto", origem="Banco Azul", valor=90, ganha="X", periodo="semana")


class TestLeituras(unittest.TestCase):
    def test_a_planilha(self):
        d = dict(S.vazio(), recorrencias=[TRES, dict(DOIS_ANOS, aporte=True), {"id": "m", "tipo": "despesa", "descricao": "Aluguel", "valor": 1, "dia": 5, "inicio": "2026-01", "aporte": True},
                                          {"id": "a", "tipo": "despesa", "descricao": "IPVA", "valor": 1, "dia": 5, "inicio": "2026-01", "freq": "anual"}])
        linhas = list(csv.reader(io.StringIO(S.gerar_csv_lancamentos(d).decode("utf-8-sig")), delimiter=";"))[1:]
        self.assertEqual([(l[3], l[0], l[2], l[10]) for l in linhas],
                         [("Condomínio", "a cada 3 meses, dia 31", "Despesa fixa", "A cada 3 meses"), ("Revisão do carro", "a cada 2 anos, dia 15/03", "Aporte fixo", "A cada 2 anos"),
                          ("Aluguel", "todo dia 5", "Aporte mensal", "Sim"), ("IPVA", "todo ano, dia 5/01", "Despesa fixa", "Anual")])

    def test_a_conversa(self):
        t = chat.resumo(dict(S.vazio(), recorrencias=[TRES, dict(TRES, descricao="IPVA", freq="anual")]), HOJE)
        self.assertIn("a cada 3 meses, dia 31, desde 08/2026", t)
        self.assertIn("| todo ano, dia 31/08 |", t)

    def test_as_assinaturas(self):
        r = lambda nome, cada: {"id": nome, "tipo": "despesa", "descricao": nome, "valor": 120, "dia": 1, "inicio": "2026-01", "freq": "meses", "cada": cada}
        s = S.assinaturas_do_usuario(dict(S.vazio(), recorrencias=[r("Deezer", 3), r("Spotify", 24)]), hoje=HOJE)
        self.assertEqual([(x["descricao"], x["valor"], x["freq_anual"]) for x in s], [("Deezer", 40, False), ("Spotify", 60, True)], "a média por mês, ou por ano")
        self.assertEqual(P.de_quem_paga({"recorrencias": [r("Netflix", 3)]}, HOJE), {"netflix": 40.0})

    def test_o_fixo_do_remetente(self):
        d = S.vazio()
        d["recorrencias"] = [dict(DOIS_ANOS)]
        d["ajustes"]["email_remetentes"] = {"oficina@exemplo.com": {"acao": "fixo", "fixo": "r-24"}}
        with mock.patch.object(S.emails, "regra", return_value={"acao": "fixo", "fixo": "r-24"}), mock.patch.object(S, "date", mock.Mock(today=lambda: HOJE)):
            self.assertEqual(S._fixo_do_email({"endereco": "oficina@exemplo.com"}, d), "r-24", "a próxima vez é em 2028")
            d["recorrencias"][0]["fim"] = "2026-12"
            self.assertEqual(S._fixo_do_email({"endereco": "oficina@exemplo.com"}, d), "")


class TestRenova(unittest.TestCase):
    B = {"id": "bn", "nome": "Sala VIP", "tipo": "contagem", "total": 6, "desde": "2026-10-20", "usos": [{"data": "2026-10-25", "qtd": 2}, {"data": "2026-11-02", "qtd": 1}]}

    def ciclo(self, hoje=HOJE, **m):
        c = calc.ciclo_beneficio(dict(self.B, **m), hoje)
        return c["inicio"], c["fim"], c["usado"]

    def test_o_que_fica_guardado(self):
        for (renova, cada), fica in ((("mes", None), {"renova": "mes"}), (("nunca", 3), {"renova": "nunca"}), (("dias", 15), {"renova": "dias", "cada": 15}), (("meses", 6), {"renova": "meses", "cada": 6}),
                                     (("meses", 1), {"renova": "mes"}), (("meses", 12), {"renova": "ano"}), (("dias", 1), {"renova": "dias", "cada": 1}), (("torto", 3), {"renova": "nunca"})):
            with self.subTest(renova=renova, cada=cada):
                self.assertEqual(calc.renovacao(renova, cada), fica)
        for renova, cada in (("dias", 366), ("dias", None), ("meses", 121), ("meses", 0)):
            with self.subTest(renova=renova, cada=cada), self.assertRaises(ValueError):
                calc.renovacao(renova, cada)

    def test_o_periodo_de_agora(self):
        self.assertEqual(self.ciclo(renova="dias", cada=15), ("2026-10-20", "2026-11-04", 3.0))
        self.assertEqual(self.ciclo(renova="dias", cada=13), ("2026-11-02", "2026-11-15", 1.0), "renova hoje: só o uso de hoje conta")
        self.assertEqual(self.ciclo(renova="dias", cada=1), ("2026-11-02", "2026-11-03", 1.0))
        self.assertEqual(self.ciclo(renova="dias", cada=30, desde="2026-12-01"), ("2026-12-01", "2026-12-31", 0), "ainda não começou")
        self.assertEqual(self.ciclo(renova="meses", cada=6, desde="2025-08-31"), ("2026-08-31", "2027-02-28", 3.0))
        self.assertEqual(self.ciclo(date(2028, 2, 29), renova="meses", cada=6, desde="2025-08-31"), ("2028-02-29", "2028-08-31", 0))
        for ruim in ({"renova": "dias"}, {"renova": "meses", "cada": 0}, {"renova": "dias", "cada": "15"}):
            self.assertEqual(self.ciclo(**ruim)[1], None, "sem um número que vale, não renova")

    def test_em_palavras_e_no_relatorio(self):
        self.assertEqual([calc.renova_txt(b) for b in ({"renova": "mes"}, {"renova": "ano"}, {"renova": "nunca"}, {"renova": "dias", "cada": 1}, {"renova": "dias", "cada": 15}, {"renova": "meses", "cada": 24})],
                         ["todo mês", "todo ano", "", "todo dia", "a cada 15 dias", "a cada 2 anos"])
        d = dict(S.vazio(), beneficios=[dict(self.B, renova="dias", cada=15), dict(self.B, id="b2", nome="Crédito", renova="mes")])
        r = S.dados_relatorio_ob(d, "beneficios", agora=datetime(2026, 11, 2, 9), insumos={"avaliadas": [], "tesouro_dia": "", "promos": [], "dicas": [], "ia": True})
        self.assertEqual({l["nome"]: l["c2"] for l in r["secoes"][0]["linhas"]}, {"Sala VIP": "6 a cada 15 dias · renova em 04/11/2026", "Crédito": "6 por mês · renova em 20/11/2026"})


class TestPeriodo(unittest.TestCase):
    def test_o_que_fica_guardado_e_quanto_pede_por_mes(self):
        for (periodo, cada), fica in ((("mes", None), {"periodo": "mes"}), (("ano", None), {"periodo": "ano"}), (("meses", 3), {"periodo": "meses", "cada": 3}), (("meses", 12), {"periodo": "ano"}), (("meses", 1), {"periodo": "mes"})):
            with self.subTest(periodo=periodo, cada=cada):
                self.assertEqual(calc.periodo_meta(periodo, cada), fica)
        with self.assertRaises(ValueError):
            calc.periodo_meta("meses", 0)
        d = dict(S.vazio(), recorrencias=[{"id": "r", "descricao": "Nuvem", "valor": 30, "dia": 1, "inicio": "2026-01", "tipo": "despesa"}])
        pede = lambda **m: calc.progresso_meta(dict({"tipo": "plano", "origem": "fixo:r", "valor": 120}, **m), d, HOJE)["pede"]
        self.assertEqual([pede(periodo="mes"), pede(periodo="ano"), pede(periodo="meses", cada=3), pede(periodo="meses", cada=24), pede(periodo="meses")], [120, 10, 40, 5, 120])
        self.assertEqual(calc.progresso_meta({"tipo": "investido", "origem": "", "valor": 120, "periodo": "meses", "cada": 3}, d, HOJE)["pede"], 120, "o investido não tem período")


class TestAsBuscas(unittest.TestCase):
    def test_o_preco_do_kwh_a_cada_dez_dias(self):
        d = S.normalizar(dict(S.vazio(), ajustes=dict(S.AJUSTES_PADRAO, en_cada=10)))
        self.assertEqual(d["ajustes"]["en_cada"], 10)
        self.assertEqual([S.dias_ou(v, 0) for v in (1, 365, 366, "7", None, True)], [1, 365, 0, 0, 0, 0])


if __name__ == "__main__":
    unittest.main()
