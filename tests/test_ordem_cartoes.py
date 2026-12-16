"""1.172.0: Gráficos › Ordem dos cartões (o dono: «falei para você fazer a ordem dos cards igual do resolvia que fica direto
na aba lá embaixo num botão ordem dos cards»; «No resolvia também opção de inativar um card»): a ordem e os escondidos ficam
nos ajustes do servidor (graficos_ordem, graficos_ocultos), os mesmos no celular e no computador."""
import unittest

from tests.base import importar_servidor
import calc

S = importar_servidor()
IDS = list(calc.GRAF_CARTOES)


class TestOrdemDosCartoes(unittest.TestCase):
    def test_o_padrao_e_a_ordem_de_sempre_com_todos_a_vista(self):
        aj = S.vazio()["ajustes"]
        self.assertEqual((aj["graficos_ordem"], aj["graficos_ocultos"]), ([], []))
        self.assertEqual(calc.ordem_graficos(aj["graficos_ordem"]), IDS)
        self.assertEqual(calc.graficos_a_mostrar(aj), IDS)
        self.assertEqual(calc.graficos_a_mostrar(None), IDS, "sem ajustes, a ordem de sempre")
        self.assertEqual(IDS, ["resumo", "renda", "subiu", "subiu3", "sobra", "horas", "cartoes", "fluxo", "saldo", "evolucao"], "a ordem de hoje da aba (1.174.0: com o subiu3)")
        self.assertEqual(S.casa_nova()["ajustes"]["graficos_ordem"], [], "uma casa nova também")

    def test_a_ordem_e_os_escondidos_salvos(self):
        d = S.vazio()
        d["ajustes"].update(graficos_ordem=["fluxo", "resumo"], graficos_ocultos=["subiu"])
        S.salvar(S.normalizar(d))
        aj = S.ler()["ajustes"]
        self.assertEqual((aj["graficos_ordem"], aj["graficos_ocultos"]), (["fluxo", "resumo"], ["subiu"]))
        self.assertEqual(calc.graficos_a_mostrar(aj), ["fluxo", "resumo", "renda", "subiu3", "sobra", "horas", "cartoes", "saldo", "evolucao"],
                         "os guardados primeiro, os outros na ordem de sempre, sem o escondido")

    def test_ids_desconhecidos_e_repetidos_saem(self):
        d = S.vazio()
        d["ajustes"].update(graficos_ordem=["saldo", "nao-existe", "saldo", 3, None, "renda"], graficos_ocultos=["x", "fluxo", "fluxo"])
        aj = S.normalizar(d)["ajustes"]
        self.assertEqual((aj["graficos_ordem"], aj["graficos_ocultos"]), (["saldo", "renda"], ["fluxo"]))
        for ruim in (None, "fluxo", {"fluxo": 1}, 5):
            d["ajustes"].update(graficos_ordem=ruim, graficos_ocultos=ruim)
            aj = S.normalizar(d)["ajustes"]
            self.assertEqual((aj["graficos_ordem"], aj["graficos_ocultos"]), ([], []), ruim)

    def test_a_ordem_de_sempre_fica_vazia(self):
        d = S.vazio()
        for ordem in (IDS, IDS[:3], ["resumo"]):
            d["ajustes"]["graficos_ordem"] = ordem
            self.assertEqual(S.normalizar(d)["ajustes"]["graficos_ordem"], [], ordem)

    def test_um_cartao_novo_vai_para_o_fim_ligado(self):
        todos = IDS + ["novo"]
        aj = {"graficos_ordem": ["saldo", "resumo"], "graficos_ocultos": ["renda"]}
        self.assertEqual(calc.ordem_graficos(aj["graficos_ordem"], todos), ["saldo", "resumo", "renda", "subiu", "subiu3", "sobra", "horas", "cartoes", "fluxo", "evolucao", "novo"])
        self.assertEqual(calc.graficos_a_mostrar(aj, todos)[-1], "novo", "no fim e à vista")
        self.assertNotIn("renda", calc.graficos_a_mostrar(aj, todos))


if __name__ == "__main__":
    unittest.main()
