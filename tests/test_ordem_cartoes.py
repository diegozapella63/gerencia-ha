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
        self.assertEqual(IDS, ["resumo", "renda", "subiu", "subiu3", "sobra", "horas", "cartoes", "fluxo", "saldo", "evolucao", "cotas", "uso_ia"], "a ordem de hoje da aba (1.180.0: com o cotas; 1.185.0: com o uso_ia)")
        self.assertEqual(S.casa_nova()["ajustes"]["graficos_ordem"], [], "uma casa nova também")

    def test_a_ordem_e_os_escondidos_salvos(self):
        d = S.vazio()
        d["ajustes"].update(graficos_ordem=["fluxo", "resumo"], graficos_ocultos=["subiu"])
        S.salvar(S.normalizar(d))
        aj = S.ler()["ajustes"]
        self.assertEqual((aj["graficos_ordem"], aj["graficos_ocultos"]), (["fluxo", "resumo"], ["subiu"]))
        self.assertEqual(calc.graficos_a_mostrar(aj), ["fluxo", "resumo", "renda", "subiu3", "sobra", "horas", "cartoes", "saldo", "evolucao", "cotas", "uso_ia"],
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
        self.assertEqual(calc.ordem_graficos(aj["graficos_ordem"], todos), ["saldo", "resumo", "renda", "subiu", "subiu3", "sobra", "horas", "cartoes", "fluxo", "evolucao", "cotas", "uso_ia", "novo"])
        self.assertEqual(calc.graficos_a_mostrar(aj, todos)[-1], "novo", "no fim e à vista")
        self.assertNotIn("renda", calc.graficos_a_mostrar(aj, todos))


class TestOrdemDoAgora(unittest.TestCase):
    """1.177.0 (o dono: «no agora do inventaria e gerencia, colocar ordem dos cards, igual tem no cronologia, resolvia»): os
    cartões de baixo do Agora, em agora_ordem e agora_ocultos, com as mesmas regras."""
    AG = list(calc.AGORA_CARTOES)

    def test_o_padrao_e_a_ordem_de_sempre(self):
        self.assertEqual(self.AG, ["horas", "fim", "caixa", "dicas", "avisos"], "a ordem de hoje do Agora (o placar, o Procurar e o Resumo ficam fixos)")
        for d in (S.vazio(), S.casa_nova()):
            aj = d["ajustes"]
            self.assertEqual((aj["agora_ordem"], aj["agora_ocultos"]), ([], []))
            self.assertEqual(calc.graficos_a_mostrar({"graficos_ordem": aj["agora_ordem"], "graficos_ocultos": aj["agora_ocultos"]}, calc.AGORA_CARTOES), self.AG)

    def test_salva_limpa_e_nao_mexe_na_dos_graficos(self):
        d = S.vazio()
        d["ajustes"].update(agora_ordem=["avisos", "x", "avisos", 3, "caixa"], agora_ocultos=["fim", "resumo", "fim"], graficos_ordem=["fluxo"])
        S.salvar(S.normalizar(d))
        aj = S.ler()["ajustes"]
        self.assertEqual((aj["agora_ordem"], aj["agora_ocultos"]), (["avisos", "caixa"], ["fim"]), "o resumo dos Gráficos não é do Agora")
        self.assertEqual(aj["graficos_ordem"], ["fluxo"])
        for ruim in (None, "fim", {"fim": 1}, 5):
            d["ajustes"].update(agora_ordem=ruim, agora_ocultos=ruim)
            aj = S.normalizar(d)["ajustes"]
            self.assertEqual((aj["agora_ordem"], aj["agora_ocultos"]), ([], []), ruim)
        for ordem in (self.AG, self.AG[:2]):
            d["ajustes"]["agora_ordem"] = ordem
            self.assertEqual(S.normalizar(d)["ajustes"]["agora_ordem"], [], "a ordem de sempre fica vazia")


if __name__ == "__main__":
    unittest.main()
