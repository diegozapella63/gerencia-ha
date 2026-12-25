"""1.191.0 (o dono: "criar configuração de alerta de notificação de apontamento de horas do dia Selecionando quem recebe data e
hora, enfim o padrão de notificação que já temos"): o aviso para lançar as horas do dia (horas.py, avisos.py e o server.py):
os ajustes limpos, o dia e o horário, uma vez por dia, só sem as horas de hoje, Quem recebe e o Testar. O Home Assistant é de
mentira; pessoas e aparelhos inventados (Ana, Beto)."""
import os
import unittest
from datetime import datetime
from unittest import mock

from tests.test_avisos import S, A, Trocar, ha_falso, ws_falso
import horas  # noqa: E402

SEG_19 = datetime(2026, 11, 2 + 7, 19, 0)  # segunda, 09/11/2026, 19:00


def dados(**aj):
    a = {"hora_on": True, "hora_aviso": True, "hora_aviso_hora": "18:00", "hora_aviso_dias": [1, 2, 3, 4, 5], "hora_aviso_para": ["person.ana"]}
    a.update(aj)
    return {"ajustes": a, "horas": []}


class TestAjustes(unittest.TestCase):
    def test_limpar(self):
        aj = {}
        horas.limpar_ajustes(aj)
        self.assertEqual((aj["hora_aviso"], aj["hora_aviso_hora"], aj["hora_aviso_dias"]), (False, "18:00", [1, 2, 3, 4, 5]))
        aj = {"hora_aviso": True, "hora_aviso_hora": "07:30", "hora_aviso_dias": [6, 0, 6, 9, True, "1"]}
        horas.limpar_ajustes(aj)
        self.assertEqual((aj["hora_aviso"], aj["hora_aviso_hora"], aj["hora_aviso_dias"]), (True, "07:30", [0, 6]))
        aj = {"hora_aviso": "sim", "hora_aviso_hora": "25:00", "hora_aviso_dias": []}
        horas.limpar_ajustes(aj)
        self.assertEqual((aj["hora_aviso"], aj["hora_aviso_hora"], aj["hora_aviso_dias"]), (False, "18:00", [1, 2, 3, 4, 5]), "nenhum dia: o de sempre")

    def test_quem_recebe_e_o_padrao(self):
        d = S.normalizar({"ajustes": {"hora_aviso_para": ["person.ana", "person.ana", "x y", 3]}})
        self.assertEqual(d["ajustes"]["hora_aviso_para"], ["person.ana"])
        self.assertEqual(S.normalizar({})["ajustes"]["hora_aviso"], False)

    def test_dia_e_horario(self):
        aj = dados()["ajustes"]
        self.assertTrue(horas.hora_de_avisar(aj, SEG_19))
        self.assertFalse(horas.hora_de_avisar(aj, SEG_19.replace(hour=17, minute=59)), "antes do horário")
        self.assertTrue(horas.hora_de_avisar(aj, SEG_19.replace(hour=18, minute=0)))
        self.assertFalse(horas.hora_de_avisar(aj, datetime(2026, 11, 8, 19, 0)), "domingo não está nos dias")
        self.assertTrue(horas.hora_de_avisar(dict(aj, hora_aviso_dias=[0]), datetime(2026, 11, 8, 19, 0)))

    def test_falta_hoje(self):
        self.assertTrue(horas.falta_hoje({"horas": [{"data": "2026-11-06", "horas": 8}]}, "2026-11-09"))
        self.assertFalse(horas.falta_hoje({"horas": [{"data": "2026-11-09", "horas": 8}]}, "2026-11-09"))
        self.assertTrue(horas.falta_hoje({}, "2026-11-09"))


class TestAvisar(unittest.TestCase):
    def setUp(self):
        self.enviados = []
        Trocar(self, AVISOS=A.Avisos(ha_falso(self.enviados), ws_falso, lambda *a: None), TOKEN="t",
               HORAS_AVISO_ARQ=os.path.join(os.path.dirname(os.environ["GERENCIA_DATA"]), "horas_aviso_teste.json"))
        self.addCleanup(lambda: os.path.exists(S.HORAS_AVISO_ARQ) and os.remove(S.HORAS_AVISO_ARQ))

    def test_avisa_uma_vez_no_dia(self):
        self.assertEqual(S.horas_aviso_vez(dados(), SEG_19), 2, "os dois celulares da Ana")
        env = self.enviados[0][1]
        self.assertEqual((env["title"], env["message"]), ("GerencIA · 🕒 Horas de hoje", "Faltam as horas de hoje. Toque para lançar."))
        self.assertEqual((env["data"]["tag"], env["data"]["group"]), ("gerencia-horas", "gerencia-horas"))
        self.assertEqual(S.horas_aviso_vez(dados(), SEG_19.replace(hour=20)), 0, "uma vez por dia")
        self.assertEqual(S.horas_aviso_vez(dados(), SEG_19.replace(day=10)), 2, "no outro dia, de novo")
        with mock.patch.object(S.AVISOS, "enviar", return_value=1) as env2:
            S.horas_aviso_vez(dados(), SEG_19.replace(day=11))
        self.assertEqual(env2.call_args.kwargs["caminho"], "/horas", "o toque abre o Horas trabalhadas")

    def test_com_as_horas_lancadas_nao_avisa(self):
        d = dados()
        d["horas"] = [{"id": "h1", "data": "2026-11-09", "horas": 8}]
        self.assertEqual(S.horas_aviso_vez(d, SEG_19), 0)
        self.assertEqual(self.enviados, [])
        d["horas"] = []
        self.assertEqual(S.horas_aviso_vez(d, SEG_19.replace(hour=21)), 0, "o dia ficou anotado")

    def test_desligado_fora_do_horario_ou_sem_ninguem(self):
        for d, agora in ((dados(hora_aviso=False), SEG_19), (dados(hora_on=False), SEG_19), (dados(hora_aviso_para=[]), SEG_19),
                         (dados(), SEG_19.replace(hour=9)), (dados(), datetime(2026, 11, 8, 19, 0))):
            self.assertEqual(S.horas_aviso_vez(d, agora), 0)
        self.assertEqual(self.enviados, [])
        self.assertFalse(os.path.exists(S.HORAS_AVISO_ARQ), "nada anotado: avisa quando chegar a hora")

    def test_sem_celular_ou_sem_ver_as_pessoas(self):
        self.assertEqual(S.horas_aviso_vez(dados(hora_aviso_para=["person.beto"]), SEG_19), 0, "o Beto não tem celular")
        os.remove(S.HORAS_AVISO_ARQ)
        with mock.patch.object(S, "_celulares_de", side_effect=RuntimeError("caiu")):
            self.assertEqual(S.horas_aviso_vez(dados(), SEG_19), 0)
        self.assertFalse(os.path.exists(S.HORAS_AVISO_ARQ), "tenta de novo na próxima volta")

    def test_o_home_assistant_recusou_tenta_de_novo_no_mesmo_dia(self):
        S._horas_recusa["ate"] = None
        self.addCleanup(S._horas_recusa.update, ate=None)
        with mock.patch.object(S.AVISOS, "enviar", return_value=0) as env:
            self.assertEqual(S.horas_aviso_vez(dados(), SEG_19), 0)
            self.assertFalse(os.path.exists(S.HORAS_AVISO_ARQ), "o dia não fica anotado")
            S.horas_aviso_vez(dados(), SEG_19.replace(minute=9))
            self.assertEqual(env.call_count, 1, "espera 10 minutos")
            S.horas_aviso_vez(dados(), SEG_19.replace(minute=10))
            self.assertEqual(env.call_count, 2)
        self.assertEqual(S.horas_aviso_vez(dados(), SEG_19.replace(minute=20)), 2, "voltou: avisa")
        self.assertEqual(S.horas_aviso_vez(dados(), SEG_19.replace(minute=40)), 0, "e uma vez só")

    def test_testar(self):
        self.assertEqual(S.testar_aviso("u-ana", "horas"), {"enviados": 2})
        env = self.enviados[-1][1]
        self.assertEqual((env["data"]["tag"], env["message"]), ("gerencia-horas-teste", "Faltam as horas de hoje. Toque para lançar."))
        Trocar(self, AVISOS=A.Avisos(ha_falso(falha={"mobile_app_pixel_8", "mobile_app_relogio_da_ana"}), ws_falso, lambda *a: None))
        with self.assertRaisesRegex(ValueError, "não entregou"):
            S.testar_aviso("u-ana", "horas")


if __name__ == "__main__":
    unittest.main()
