"""1.201.0 (GE-R41 e GE-R03, "todas as ideias"): os avisos no celular da conta que vence e do investimento que vence (vencimentos.py e o
vence_vez do server.py): os ajustes limpos, o que entra em cada mensagem, o texto, uma por dia de cada assunto, nada duas vezes
(também depois de reiniciar), Quem recebe, o Testar e a ferramenta do CorrerIA. O Home Assistant é de mentira; pessoas, contas e
investimentos inventados (Ana, Beto, Banco Azul)."""
import os
import unittest
from datetime import date, datetime, timedelta
from unittest import mock

from tests.test_avisos import S, A, Trocar, ha_falso, ws_falso
import calc  # noqa: E402
import ferramentas as F  # noqa: E402
import vencimentos as V  # noqa: E402

HOJE = date(2026, 12, 24)  # quinta-feira
AS_9 = datetime(2026, 12, 24, 9, 0)


def conta(id, descricao, valor, data, **mais):
    return dict({"id": id, "tipo": "despesa", "descricao": descricao, "valor": valor, "data": data, "pago": False}, **mais)


def casa(*lancamentos, investimentos=(), recorrencias=(), **ajustes):
    d = S.normalizar({"lancamentos": list(lancamentos), "investimentos": list(investimentos), "recorrencias": list(recorrencias),
                      "bancos": [{"id": "b1", "nome": "Banco Azul", "contas": [{"id": "cc", "pessoa": "Ana", "cartao": True, "fechamento": 5, "vencimento": 26}]}]})
    d["ajustes"].update({"conta_aviso": True, "conta_aviso_para": ["person.ana"], "inv_aviso": True, "inv_aviso_para": ["person.ana"]}, **ajustes)
    return d


def cdb(id="i1", nome="CDB Azul", venc="2026-12-31", valor=5000, **mais):
    return dict({"id": id, "nome": nome, "tipo": "cdb", "valor": valor, "data_valor": "2026-12-24", "indexador": "pre", "taxa": 0, "vencimento": venc}, **mais)


class TestAjustes(unittest.TestCase):
    def test_de_inicio_desligados(self):
        aj = S.normalizar({})["ajustes"]
        self.assertEqual({k: aj[k] for k in V.AJUSTES}, {"conta_aviso": False, "conta_aviso_para": [], "conta_aviso_hora": "09:00", "conta_aviso_dias": 1,
                                                         "inv_aviso": False, "inv_aviso_para": []})

    def test_limpos(self):
        limpo = lambda **aj: S.normalizar({"ajustes": aj})["ajustes"]  # noqa: E731
        aj = limpo(conta_aviso="sim", conta_aviso_para=["person.ana", "person.ana", "x y", 3], conta_aviso_hora="25:00", conta_aviso_dias=31, inv_aviso=True, inv_aviso_para="person.ana")
        self.assertEqual([aj[k] for k in V.AJUSTES], [False, ["person.ana"], "09:00", 1, True, []])
        aj = limpo(conta_aviso=True, conta_aviso_hora="18:30", conta_aviso_dias=0)
        self.assertEqual((aj["conta_aviso"], aj["conta_aviso_hora"], aj["conta_aviso_dias"]), (True, "18:30", 0), "0: no dia")
        for v, fica in ((30, 30), (5.0, 5), (2.5, 1), (-1, 1), (True, 1), ("3", 1), (None, 1), (float("nan"), 1)):
            with self.subTest(dias=v):
                self.assertEqual(limpo(conta_aviso_dias=v)["conta_aviso_dias"], fica)


class TestContas(unittest.TestCase):
    def ver(self, d, hoje=HOJE, feitas=None):
        o = V.o_que_avisar("contas", d, hoje, feitas)
        return (o[0]["title"], o[0]["message"]) if o else None

    def test_uma_conta(self):
        self.assertEqual(self.ver(casa(conta("a", "Aluguel", 1500, "2026-12-25"))), ("💸 Conta a pagar", "Amanhã: Aluguel, R$ 1.500,00"))
        self.assertEqual(self.ver(casa(conta("a", "Aluguel", 1500, "2026-12-24")))[1], "Hoje: Aluguel, R$ 1.500,00")
        self.assertEqual(self.ver(casa(conta("a", "Luz", 180, "2026-12-20"))), ("💸 Conta atrasada", "Atrasada desde 20/12: Luz, R$ 180,00"))

    def test_varias_com_o_total_e_as_atrasadas_no_fim(self):
        d = casa(conta("a", "Aluguel", 1500, "2026-12-25"), conta("b", "Luz", 180, "2026-12-20"), conta("c", "Água", 90.5, "2026-12-24"), conta("e", "Gás", 60, "2026-12-28"),
                 conta("f", "Escola", 400, "2026-12-22"), conta_aviso_dias=5)
        self.assertEqual(self.ver(d), ("💸 Contas a pagar: 5", "\n".join([
            "• Hoje: Água, R$ 90,50", "• Amanhã: Aluguel, R$ 1.500,00", "• Seg, 28/12: Gás, R$ 60,00", "Total: R$ 1.650,50",
            "• Atrasada desde 20/12: Luz, R$ 180,00", "• Atrasada desde 22/12: Escola, R$ 400,00"])))
        d["lancamentos"] = [x for x in d["lancamentos"] if x["id"] in "ab"]
        self.assertEqual(self.ver(d), ("💸 Contas a pagar: 2", "• Amanhã: Aluguel, R$ 1.500,00\n• Atrasada desde 20/12: Luz, R$ 180,00"), "uma só que vence: sem o total")
        d["lancamentos"] = [conta(f"x{k}", f"Conta {k}", 10, "2026-12-21") for k in range(7)]
        t, m = self.ver(d)
        self.assertEqual((t, m.split("\n")[-2:]), ("💸 Contas atrasadas: 7", ["• Atrasada desde 21/12: Conta 4, R$ 10,00", "e mais 2"]))

    def test_quantos_dias_antes(self):
        d = casa(*[conta(f"d{k}", f"Dia {k}", 10, f"2026-12-{24 + k}") for k in range(7)])
        quais = lambda n: [x["id"] for x in d["lancamentos"] if f"{x['id']}|" in " ".join(V.o_que_avisar("contas", dict(d, ajustes={"conta_aviso_dias": n}), HOJE)[1]) + " "]  # noqa: E731
        self.assertEqual([len(quais(n)) for n in (0, 1, 3, 5)], [1, 2, 4, 6], "no dia, só as de hoje")

    def test_o_que_ja_foi_pago_nao_entra(self):
        cartao = {"conta": "cc", "cartao": True}
        d = casa(conta("a", "Paga", 10, "2026-12-24", pago=True), conta("b", "Salário", 5000, "2026-12-24", tipo="receita"), conta("c", "Ajuste", 1, "2026-12-24", ajuste=True),
                 conta("e", "Pulada", 9, "2026-12-24", pulado=True), conta("k1", "Feira", 100, "2026-11-20", pago=True, **cartao), conta("k2", "Farmácia", 40, "2026-11-21", pago=True, **cartao),
                 recorrencias=[{"id": "r", "tipo": "despesa", "descricao": "Internet", "valor": 120, "dia": 24, "inicio": "2026-12"}], conta_aviso_dias=5)
        self.assertEqual(self.ver(d), ("💸 Conta a pagar", "Hoje: Internet, R$ 120,00"), "o fixo do mês que falta pagar; a fatura paga, não")
        d["lancamentos"][-1]["pago"] = False
        self.assertEqual(self.ver(d)[1], "• Hoje: Internet, R$ 120,00\n• Sáb, 26/12: Fatura Banco Azul · Ana, R$ 140,00\nTotal: R$ 260,00")
        d["lancamentos"].append(dict(d["lancamentos"][0], id="n", recorrencia="r", competencia="2026-12", descricao="Internet", valor=120))
        self.assertEqual(self.ver(d)[1], "Sáb, 26/12: Fatura Banco Azul · Ana, R$ 140,00", "o fixo foi pago")
        self.assertIsNone(self.ver(casa()), "nada a pagar, nenhuma mensagem")

    def test_cada_conta_avisa_uma_vez_e_de_novo_ao_atrasar(self):
        d, feitas = casa(conta("a", "Aluguel", 1500, "2026-12-26"), conta("b", "Luz", 180, "2026-12-28"), conta_aviso_dias=3), {}
        def dia(n, mes=12):
            o = V.o_que_avisar("contas", d, date(2026, mes, n), feitas)
            feitas.update(o[1] if o else {})
            return o and o[0]["message"].split("\n")
        self.assertEqual(dia(22), None, "falta mais de 3 dias")
        self.assertEqual(dia(23), ["Sáb, 26/12: Aluguel, R$ 1.500,00"])
        self.assertEqual(dia(24), None, "a mesma conta não avisa de novo")
        self.assertEqual(dia(25), ["Seg, 28/12: Luz, R$ 180,00"], "só a nova")
        self.assertEqual(dia(26), None)
        self.assertEqual(dia(27), ["Atrasada desde 26/12: Aluguel, R$ 1.500,00"], "atrasou")
        self.assertEqual(dia(28), None, "a atrasada também avisa uma vez só")
        d["lancamentos"].append(conta("c", "Gás", 60, "2026-12-30"))
        self.assertEqual(dia(28), ["• Qua, 30/12: Gás, R$ 60,00", "• Atrasada desde 26/12: Aluguel, R$ 1.500,00"], "a atrasada vai junto no fim")
        d["lancamentos"][-1]["data"] = "2026-12-31"
        self.assertEqual(dia(29)[0], "• Qui, 31/12: Gás, R$ 60,00", "mudou o vencimento: é outro aviso")

    def test_so_guarda_o_que_pode_voltar(self):
        self.assertEqual(V.guardar({"f:cc|2026-12-26|2026-12-26": 1, "a|2026-08-25": 2, "b|2026-08-26": 2}, HOJE), {"f:cc|2026-12-26|2026-12-26": 1, "b|2026-08-26": 2})


class TestInvestimentos(unittest.TestCase):
    def test_7_dias_antes_e_no_dia(self):
        d, feitas = casa(investimentos=[cdb(), cdb("i2", "LCI Verde", "2027-01-03", 2000), cdb("i3", "Poupança", ""), "lixo"]), {}
        def dia(n, mes=12, ano=2026):
            o = V.o_que_avisar("investimentos", d, date(ano, mes, n), feitas)
            feitas.update(o[1] if o else {})
            return o and (o[0]["title"], o[0]["message"])
        self.assertIsNone(dia(23), "faltam 8 dias")
        self.assertEqual(dia(24), ("🏦 Investimento que vence", "Qui, 31/12: CDB Azul, R$ 5.000,00"))
        self.assertIsNone(dia(25))
        self.assertEqual(dia(29), ("🏦 Investimento que vence", "Dom, 03/01: LCI Verde, R$ 2.000,00"), "o app ficou fora do ar no dia 27: avisa quando volta")
        self.assertEqual(dia(31)[1], "Hoje: CDB Azul, R$ 5.000,00", "e no dia")
        self.assertIsNone(dia(1, 1, 2027), "o que já venceu fica nos Avisos do Agora")
        self.assertIsNone(dia(3, 2, 2027))

    def test_varios_numa_mensagem_so_com_o_valor_de_hoje(self):
        d = casa(investimentos=[cdb("i2", "LCI Verde", "2026-12-31", 2000), cdb("i1", "CDB Azul", "2026-12-24", 1000, indexador="pre", taxa=10, data_valor="2025-12-24")])
        v = calc.valor_hoje(d["investimentos"][1], d["indices"], True, HOJE)
        self.assertGreater(v, 1090)
        self.assertEqual(V.o_que_avisar("investimentos", d, HOJE)[0], {"title": "🏦 Investimentos que vencem: 2", "message": f"• Hoje: CDB Azul, {calc.fmt_brl(v)}\n• Qui, 31/12: LCI Verde, R$ 2.000,00"})
        d["ajustes"]["corrigir"] = False
        self.assertIn("Hoje: CDB Azul, R$ 1.000,00", V.o_que_avisar("investimentos", d, HOJE)[0]["message"], "sem o Corrigir valores, o que a pessoa pôs")


class TestMandar(unittest.TestCase):
    def setUp(self):
        self.enviados, self.logs = [], []
        self.arq = os.path.join(os.path.dirname(os.environ["GERENCIA_DATA"]), "vence_aviso_teste.json")
        Trocar(self, AVISOS=A.Avisos(ha_falso(self.enviados), ws_falso, lambda *a: None), TOKEN="t", VENCE_ARQ=self.arq, log=lambda *a: self.logs.append(" ".join(map(str, a))))
        self.addCleanup(lambda: os.path.exists(self.arq) and os.remove(self.arq))
        self.d = casa(conta("a", "Aluguel", 1500, "2026-12-25"), investimentos=[cdb()])

    def test_uma_mensagem_de_cada_assunto(self):
        self.assertEqual(S.vence_vez(self.d, AS_9), 4, "duas mensagens, nos dois celulares da Ana")
        self.assertEqual([(c, x["title"], x["message"], x["data"]["tag"], x["data"]["channel"]) for c, x in self.enviados[::2]], [
            ("mobile_app_pixel_8", "GerencIA · 💸 Conta a pagar", "Amanhã: Aluguel, R$ 1.500,00", "gerencia-contas", "Contas que vencem"),
            ("mobile_app_pixel_8", "GerencIA · 🏦 Investimento que vence", "Qui, 31/12: CDB Azul, R$ 5.000,00", "gerencia-investimentos", "Investimentos que vencem")])
        self.d["lancamentos"].append(conta("b", "Luz", 180, "2026-12-24"))
        self.assertEqual(S.vence_vez(self.d, AS_9.replace(hour=20)), 0, "uma vez por dia")
        self.assertEqual(S.vence_vez(self.d, AS_9.replace(day=25)), 2, "no outro dia, só o que é novo")
        self.assertEqual(self.enviados[-1][1]["message"], "Atrasada desde 24/12: Luz, R$ 180,00", "o Aluguel e o CDB já foram")
        self.assertEqual(S.vence_vez(self.d, AS_9.replace(day=26)), 2)
        self.assertEqual(self.enviados[-1][1]["message"], "• Atrasada desde 24/12: Luz, R$ 180,00\n• Atrasada desde 25/12: Aluguel, R$ 1.500,00")
        self.assertEqual(S.vence_vez(self.d, AS_9.replace(day=27)), 0)

    def test_o_toque_abre_a_tela(self):
        with mock.patch.object(S.AVISOS, "enviar", return_value=1) as env:
            S.vence_vez(self.d, AS_9)
        self.assertEqual([x.kwargs["caminho"] for x in env.call_args_list], ["/caixa", "/investimentos"])

    def test_no_horario_e_so_ligado_com_alguem(self):
        for aj, agora in (({"conta_aviso": False, "inv_aviso": False}, AS_9), ({"conta_aviso_para": [], "inv_aviso_para": []}, AS_9), ({}, AS_9.replace(hour=8, minute=59))):
            with self.subTest(aj=aj):
                self.assertEqual(S.vence_vez(dict(self.d, ajustes=dict(self.d["ajustes"], **aj)), agora), 0)
        self.assertEqual((self.enviados, os.path.exists(self.arq)), ([], False), "nada anotado: avisa quando chegar a hora")
        self.d["ajustes"]["conta_aviso_hora"] = "18:30"
        self.assertEqual(S.vence_vez(self.d, AS_9), 2, "o do investimento, às 9h")
        self.assertEqual(S.vence_vez(self.d, AS_9.replace(hour=18, minute=30)), 2, "o das contas, no horário escolhido")

    def test_o_que_nao_chegou_vai_no_dia_seguinte(self):
        Trocar(self, AVISOS=A.Avisos(ha_falso(falha={"mobile_app_pixel_8", "mobile_app_relogio_da_ana"}), ws_falso, lambda *a: None))
        self.assertEqual(S.vence_vez(self.d, AS_9), 0)
        self.assertEqual(S.ler_json(self.arq), {"contas": {"dia": "2026-12-24", "feitas": {}}, "investimentos": {"dia": "2026-12-24", "feitas": {}}})
        Trocar(self, AVISOS=A.Avisos(ha_falso(self.enviados), ws_falso, lambda *a: None))
        self.assertEqual(S.vence_vez(self.d, AS_9.replace(hour=10)), 0, "não fica tentando de minuto em minuto")
        self.assertEqual(S.vence_vez(self.d, AS_9.replace(day=25)), 4)
        self.assertEqual(self.enviados[0][1]["message"], "Hoje: Aluguel, R$ 1.500,00")
        # Quem recebe sem celular: também espera
        d = casa(conta("z", "Gás", 60, "2026-12-26"), conta_aviso_para=["person.beto"], inv_aviso=False)
        self.assertEqual(S.vence_vez(d, AS_9.replace(day=26)), 0)
        d["ajustes"]["conta_aviso_para"] = ["person.beto", "person.ana"]
        self.assertEqual(S.vence_vez(d, AS_9.replace(day=27)), 2)

    def test_sem_ver_as_pessoas_da_casa_tenta_de_novo(self):
        with mock.patch.object(S, "_celulares_de", side_effect=RuntimeError("caiu")):
            self.assertEqual(S.vence_vez(self.d, AS_9), 0)
        self.assertEqual(self.logs, ["Aviso (Contas que vencem): caiu", "Aviso (Investimentos que vencem): caiu"])
        self.assertFalse(os.path.exists(self.arq))
        self.assertEqual(S.vence_vez(self.d, AS_9.replace(minute=1)), 4, "na volta seguinte")

    def test_sem_gravar_nao_manda(self):
        """Com o disco cheio, a mensagem sairia de novo a cada minuto."""
        with mock.patch.object(S, "gravar_arquivo", side_effect=OSError("disco cheio")):
            self.assertEqual(S.vence_vez(self.d, AS_9), 0)
        self.assertEqual(self.enviados, [])

    def test_arquivo_estragado_e_nada_para_avisar(self):
        for ruim in ("{", "[]", '{"contas": 3, "investimentos": {"dia": "2026-12-23", "feitas": null}}'):
            with self.subTest(arquivo=ruim):
                with open(self.arq, "w", encoding="utf-8") as g:
                    g.write(ruim)
                self.assertEqual(S.vence_vez(self.d, AS_9), 4)
        self.assertEqual(S.vence_vez(casa(), AS_9.replace(day=30)), 0)
        self.assertEqual(S.ler_json(self.arq)["contas"]["dia"], "2026-12-30", "o dia sem nada a pagar também fica anotado")

    def test_comecar_do_zero_esquece(self):
        S.vence_vez(self.d, AS_9)
        self.assertTrue(os.path.exists(self.arq))
        S.zerar_extras()
        self.assertFalse(os.path.exists(self.arq))

    def test_a_rotina_de_minuto_em_minuto_confere(self):
        class Fim(BaseException):
            pass
        with mock.patch.object(S, "ler_certo", return_value=self.d), mock.patch.object(S, "vence_vez") as vez, mock.patch.object(S.time, "sleep", side_effect=Fim), \
                mock.patch.multiple(S, promos_vez=mock.Mock(), ben_auto_vez=mock.Mock(), horas_aviso_vez=mock.Mock()):
            with self.assertRaises(Fim):
                S.rotina_oport()
        vez.assert_called_once_with(self.d)

    def test_testar(self):
        with mock.patch.object(S, "ler", return_value=casa()):
            self.assertEqual(S.testar_aviso("u-ana", "contas"), {"enviados": 2})
            S.testar_aviso("u-ana", "investimentos")
        self.assertEqual([(x["title"], x["message"], x["data"]["tag"]) for _, x in self.enviados[::2]], [
            ("GerencIA · 💸 Contas a pagar", "Nenhuma conta para avisar agora. Quando uma for vencer, o aviso vem assim.", "gerencia-contas-teste"),
            ("GerencIA · 🏦 Investimentos que vencem", "Nenhum investimento vence em 7 dias. Quando um for vencer, o aviso vem assim.", "gerencia-investimentos-teste")])
        ontem = (date.today() - timedelta(days=1)).isoformat()
        with mock.patch.object(S, "ler", return_value=casa(conta("a", "Luz", 180, ontem))):
            S.testar_aviso("u-ana", "contas")
        self.assertEqual(self.enviados[-1][1]["title"], "GerencIA · 💸 Conta atrasada", "com conta para avisar, a própria")
        self.assertFalse(os.path.exists(self.arq), "o Testar não conta como avisada")
        Trocar(self, AVISOS=A.Avisos(ha_falso(falha={"mobile_app_pixel_8", "mobile_app_relogio_da_ana"}), ws_falso, lambda *a: None))
        with mock.patch.object(S, "ler", return_value=casa()), self.assertRaisesRegex(ValueError, "não entregou"):
            S.testar_aviso("u-ana", "contas")


class TestFerramenta(unittest.TestCase):
    """O CorrerIA liga, ajusta e diz como estão os avisos do que vence."""

    def usar(self, d, **a):
        return F.chamar("avisos_do_que_vence", a, d, HOJE)

    def test_ler_e_mudar(self):
        d = {"ajustes": {}}
        self.assertEqual(self.usar(d), ("Contas que vencem: desligado.\nInvestimentos que vencem: desligado.", False), "sem nada, só diz como está")
        t, mudou = self.usar(d, assunto="contas", ligado=True, horario="18:30", dias_antes=3)
        self.assertEqual((t, mudou), ("Contas que vencem: ligado, às 18:30, 3 dias antes. Ninguém recebe: escolha quem na tela, em Configurações › Opções.", True))
        self.assertEqual(d["ajustes"], {"conta_aviso": True, "conta_aviso_hora": "18:30", "conta_aviso_dias": 3})
        d["ajustes"].update(conta_aviso_para=["person.ana"], inv_aviso_para=["person.ana"])
        self.assertEqual(self.usar(d, assunto="contas", dias_antes=1)[0], "Contas que vencem: ligado, às 18:30, 1 dia antes.")
        self.assertEqual(self.usar(d, assunto="contas", dias_antes=0)[0], "Contas que vencem: ligado, às 18:30, no dia.")
        self.assertEqual(self.usar(d, assunto="investimentos", ligado=True)[0], "Investimentos que vencem: ligado, às 09:00, 7 dias antes e no dia.")
        self.assertEqual(self.usar(d, assunto="investimentos"), ("Investimentos que vencem: ligado, às 09:00, 7 dias antes e no dia.", False))
        self.assertEqual(self.usar(d, assunto="contas", ligado=False)[0], "Contas que vencem: desligado.")

    def test_o_que_nao_vale(self):
        d = {"ajustes": {}}
        for a, erro in (({"ligado": True}, "Diga o assunto"), ({"assunto": "bens"}, "contas ou investimentos"), ({"assunto": "investimentos", "horario": "10:00"}, "valem só para as contas"),
                        ({"assunto": "investimentos", "dias_antes": 2}, "valem só para as contas"), ({"assunto": "contas", "horario": "9h"}, "HH:MM"),
                        ({"assunto": "contas", "dias_antes": 31}, "de 0 a 30"), ({"assunto": "contas", "dias_antes": "3"}, "de 0 a 30")):
            with self.subTest(a=a), self.assertRaisesRegex(F.ErroFerramenta, erro):
                self.usar(d, **a)
        self.assertEqual(d["ajustes"], {}, "com o erro, nada muda")


if __name__ == "__main__":
    unittest.main()
