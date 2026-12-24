"""1.164.0 (o dono: "Onde configuro a busca automática a cada x tempo e para quem vai os novos benefícios via
notificação?"): o Procurar sozinho dos benefícios, no servidor (os ajustes, a hora e o dia, o lote dos dois grupos, o que
fica para conferir, o aviso no celular, o Testar e a ferramenta do CorrerIA). A tela fica no test_tela_beneficios. Bancos,
pessoas e fixos inventados."""
import json
from datetime import datetime
from unittest import mock

from tests.test_procurar_beneficios import BANCOS, FIXO, Base, S, esperar_fim


def resposta(corpo):
    """A IA (de mentira): a conta da Ana tem a Sala VIP (já cadastrada) e o Frete grátis; as outras, o Seguro viagem."""
    o = corpo["origem"]
    if o == "conta:c-ana":
        return {"beneficios": [{"nome": "Sala VIP"}, {"nome": "Frete grátis"}], "oportunidades": [], "origem": o}
    if o == "conta:c-beto":
        return {"beneficios": [{"nome": "Sala VIP"}], "oportunidades": [{"tipo": "investido", "valor": 50000, "ganha": "Anuidade grátis"}], "origem": o}
    if o == "fixo:r-sol":
        raise ValueError("A IA não sabe os benefícios de Plano Sol. Mande um print.")
    return {"beneficios": [{"nome": "Seguro viagem"}], "oportunidades": [], "origem": o}


class TestAjustes(Base):
    def test_os_ajustes_limpos(self):
        with S.TRAVA:
            d = S.ler()
            d["ajustes"].update(ben_auto="sim", ben_dias=400, ben_hora="25:00", ben_para=["person.ana", "x", 3])
            S.salvar(d, versao=False)
        aj = S.ler()["ajustes"]
        self.assertEqual((aj["ben_auto"], aj["ben_dias"], aj["ben_hora"], aj["ben_para"]), (False, 30, "10:00", ["person.ana"]))
        with S.TRAVA:
            d = S.ler()
            d["ajustes"].update(ben_auto=True, ben_dias=7.0, ben_hora="21:30")
            S.salvar(d, versao=False)
        aj = S.ler()["ajustes"]
        self.assertEqual((aj["ben_auto"], aj["ben_dias"], aj["ben_hora"]), (True, 7, "21:30"))
        self.assertIsInstance(aj["ben_dias"], int)
        self.assertEqual(S.AJUSTES_PADRAO["ben_auto"], False, "de início, desligado")
        for dias, fica in ((1, 1), (10, 10), (365, 365), (0, 30), (366, 30), ("10", 30), (True, 30)):  # 1.192.0: o Outro
            with self.subTest(dias=dias), S.TRAVA:
                d = S.ler()
                d["ajustes"]["ben_dias"] = dias
                S.salvar(d, versao=False)
                self.assertEqual(S.ler()["ajustes"]["ben_dias"], fica)


class TestSozinho(Base):
    def setUp(self):
        super().setUp()
        S._sem_temporario(S.BEN_AUTO_ARQ)
        self.addCleanup(S._sem_temporario, S.BEN_AUTO_ARQ)
        with S.TRAVA:
            d = S.ler()
            d["ajustes"].update(ben_auto=True, ben_dias=7, ben_hora="10:00", ben_para=["person.ana"])
            S.salvar(d, versao=False)

    def test_a_hora_e_o_dia(self):
        d = S.ler()
        with mock.patch.object(S.threading, "Thread") as T:
            self.assertFalse(S.ben_auto_vez(d, datetime(2026, 12, 1, 9, 59)), "antes do horário")
            self.assertTrue(S.ben_auto_vez(d, datetime(2026, 12, 1, 10, 0)), "nunca procurou: hoje, no horário")
            self.assertEqual(T.call_args.kwargs["args"][1], True, "o lote sozinho")
            self.assertEqual([o for o, _ in T.call_args.kwargs["args"][0]], ["conta:c-ana", "conta:c-beto", "conta:c-verde", "fixo:r-sol"],
                             "os dois grupos")
            self.assertEqual(S.ben_auto_ler()["dia"], "2026-12-01", "o dia fica marcado antes")
            self.assertFalse(S.ben_auto_vez(d, datetime(2026, 12, 1, 10, 1)), "o lote andando")
            with S._trava_lote_ben:
                S.LOTE_BEN["andando"] = False
            self.assertFalse(S.ben_auto_vez(d, datetime(2026, 12, 7, 23, 0)), "seis dias depois")
            self.assertTrue(S.ben_auto_vez(d, datetime(2026, 12, 8, 10, 0)), "sete dias depois")
            with S._trava_lote_ben:
                S.LOTE_BEN["andando"] = False
            d["ajustes"]["ben_auto"] = False
            self.assertFalse(S.ben_auto_vez(d, datetime(2026, 12, 30, 10, 0)), "desligado")
            d["ajustes"].update(ben_auto=True, ia=False)
            self.assertFalse(S.ben_auto_vez(d, datetime(2026, 12, 30, 10, 0)), "sem a IA")
            d["ajustes"]["ia"] = True
            sem = dict(d, bancos=[], recorrencias=[])
            self.assertFalse(S.ben_auto_vez(sem, datetime(2026, 12, 30, 10, 0)), "sem conta nem fixo")
        with S._trava_lote_ben:
            S.LOTE_BEN.clear()

    def test_procura_guarda_o_novo_e_avisa(self):
        with mock.patch.object(S, "beneficios_ler", side_effect=resposta), mock.patch.object(S, "_celulares_de", return_value=["mobile_app_ana"]) as cel, \
                mock.patch.object(S.AVISOS, "enviar", return_value=1) as env:
            self.assertTrue(S.ben_auto_vez(S.ler(), datetime(2026, 12, 1, 10, 0)))
            r = esperar_fim()
        self.assertEqual({k: r["lote"][k] for k in ("grupo", "feitos", "achou", "sem", "iguais", "auto")},
                         {"grupo": "todos", "feitos": 4, "achou": 3, "sem": 1, "iguais": 0, "auto": True})
        self.assertEqual(sorted(r["achados"]), ["conta:c-ana", "conta:c-beto", "conta:c-verde"])
        cel.assert_called_once_with(["person.ana"])
        alvos, texto, tag = env.call_args.args
        self.assertEqual((alvos, tag, env.call_args.kwargs["caminho"]), (["mobile_app_ana"], "gerencia-beneficios", "/beneficios"))
        self.assertEqual(texto["title"], "🎁 Benefícios novos para conferir: 4", "o título conta os benefícios, não as contas")
        self.assertEqual(texto["message"], "• Banco Azul · Ana: Frete grátis\n• Banco Azul · Beto: Sala VIP, Anuidade grátis\n• Banco Verde · Ana: Seguro viagem",
                         "a Sala VIP da Ana já está cadastrada")
        self.assertEqual(S.ben_auto_ler()["novos"], 4)
        # da segunda vez: o que já estava para conferir não avisa de novo, e o que já está cadastrado não fica para conferir
        S.achado_tirar({"origem": "conta:c-verde"})
        with S.TRAVA:
            d = S.ler()
            d["beneficios"].append({"id": "bn-seg", "nome": "Seguro Viagem", "origem": "conta:c-verde", "tipo": "info"})
            S.salvar(d, versao=False)
        with mock.patch.object(S, "beneficios_ler", side_effect=resposta), mock.patch.object(S, "_celulares_de", return_value=["mobile_app_ana"]), \
                mock.patch.object(S.AVISOS, "enviar", return_value=1) as env:
            self.assertTrue(S.ben_auto_vez(S.ler(), datetime(2026, 12, 8, 10, 0)))
            r = esperar_fim()
        self.assertEqual((r["lote"]["achou"], r["lote"]["iguais"]), (2, 1))
        self.assertNotIn("conta:c-verde", r["achados"], "o Seguro viagem já está cadastrado")
        env.assert_not_called()
        self.assertEqual(S.ben_auto_ler()["novos"], 0)

    def test_sem_quem_recebe_e_o_erro_das_pessoas(self):
        with mock.patch.object(S, "_celulares_de", return_value=[]), mock.patch.object(S.AVISOS, "enviar") as env:
            self.assertEqual(S.ben_auto_fim([("Banco Azul · Ana", ["Frete grátis"])]), 0)
        env.assert_not_called()
        with mock.patch.object(S, "_celulares_de", side_effect=RuntimeError("caiu")), mock.patch.object(S, "log") as log:
            self.assertEqual(S.ben_auto_fim([("Banco Azul · Ana", ["Frete grátis"])]), 0)
        log.assert_called_once()
        self.assertEqual(S.ben_auto_ler()["novos"], 1)

    def test_o_arquivo_estragado(self):
        with open(S.BEN_AUTO_ARQ, "w", encoding="utf-8") as f:
            f.write("[1, 2]")
        self.assertEqual(S.ben_auto_ler(), {})
        with open(S.BEN_AUTO_ARQ, "w", encoding="utf-8") as f:
            f.write("{nada")
        self.assertEqual(S.ben_auto_ler(), {})

    def test_os_textos(self):
        self.assertEqual(S.linha_ben("Banco Azul · Ana", ["A", "B", "C", "D", "E"]), "Banco Azul · Ana: A, B, C e mais 2")
        t = S.avisos.texto_beneficios([f"Conta {i}: A" for i in range(7)], 1)
        self.assertEqual(t["title"], "🎁 Benefício novo para conferir")
        self.assertTrue(t["message"].endswith("• Conta 4: A\ne mais 2"))
        self.assertEqual(S.ben_novos(S.ler(), "conta:c-ana", {"beneficios": [{"nome": "sala vip"}, {"nome": ""}, "x"],
                                                              "oportunidades": [{"tipo": "investido", "valor": 10, "ganha": ""}]}),
                         ["investido"], "sem acento nem maiúsculas; sem o ganha, o tipo")


class TestTestar(Base):
    def test_testar_no_meu_celular(self):
        eu = {"id": "person.ana", "user_id": "u-ana", "celulares": ["mobile_app_ana"]}
        with mock.patch.object(S, "TOKEN", "x"), mock.patch.object(S.AVISOS, "pessoas", return_value=[eu]), \
                mock.patch.object(S.AVISOS, "enviar", return_value=1) as env:
            self.assertEqual(S.testar_aviso("u-ana", "beneficios"), {"enviados": 1})
            self.assertIn("Nada novo para conferir agora", env.call_args.args[1]["message"], "sem nada para conferir, o exemplo")
            S._achados_mudar(lambda a: a.update({"conta:c-beto": {"nome": "Banco Azul · Beto", "beneficios": [{"nome": "Sala VIP"}]},
                                                  "conta:c-verde": {"nome": "Banco Verde · Ana", "beneficios": []}}))
            S.testar_aviso("u-ana", "beneficios")
            self.assertEqual(env.call_args.args[1], {"title": "🎁 Benefício novo para conferir", "message": "• Banco Azul · Beto: Sala VIP"})
            env.return_value = 0
            with self.assertRaises(ValueError):
                S.testar_aviso("u-ana", "beneficios")


class TestFerramenta(Base):
    def usar(self, **a):
        return S.usar_ferramenta({"nome": "beneficios_sozinho", "argumentos": a, "cliente": "CorrerIA"})["texto"]

    def test_pelo_correria(self):
        f = next(x for x in S.ferramentas.FERRAMENTAS if x["nome"] == "beneficios_sozinho")
        self.assertTrue(f["grava"])
        self.assertEqual(self.usar(), "O Procurar sozinho dos benefícios está desligado.")
        self.assertEqual(self.usar(ligado=True, a_cada=15, horario="21:30"),
                         "Procurar sozinho dos benefícios: a cada 15 dias, às 21:30, ligado. Agora está ligado, a cada 15 dias, às 21:30.")
        aj = S.ler()["ajustes"]
        self.assertEqual((aj["ben_auto"], aj["ben_dias"], aj["ben_hora"]), (True, 15, "21:30"))
        for a, parte in (({"a_cada": 400}, "de 1 a 365 dias"), ({"a_cada": True}, "de 1 a 365 dias"), ({"horario": "21:15"}, "meia em meia hora")):
            with self.assertRaises(ValueError) as cm:
                self.usar(**a)
            self.assertIn(parte, str(cm.exception))
        with S.TRAVA:
            d = S.ler()
            d["ajustes"]["ia"] = False
            S.salvar(d, versao=False)
        self.assertIn("A IA está desligada", self.usar(ligado=False))
