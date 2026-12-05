"""1.125.0 (o dono: "deixar o cabeçalho dos outros apps igual do correria, onde ele se adequa ao tamanho da tela, do zoom"):
no computador, o alto é uma grade como o do CorrerIA: o Olá e o título à esquerda, os botões à direita, que quebram a
linha e, sem lugar para os nomes (a janela estreita, o zoom), ficam só com o ícone. A coluna dos botões guarda o lugar
deles só com o ícone, e um título comprido quebra em vez de ficar embaixo deles.
"""
import os
import re
import unittest

WWW = os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "gerencia", "app", "www")


def ler(nome):
    with open(os.path.join(WWW, nome), encoding="utf-8") as f:
        return re.sub(r"\s+", " ", f.read())


CSS = ler("styles.css")
APP = ler("app.js")


class TestCabecalhoAjusta(unittest.TestCase):
    def test_a_grade_com_o_minimo_dos_botoes(self):
        self.assertRegex(CSS, r"\.cab \{ display: grid; grid-template-columns: minmax\(0, max-content\) minmax\(280px, 1fr\);")

    def test_os_botoes_quebram_a_linha_e_medem_a_largura(self):
        self.assertRegex(CSS, r"\.top-acts \{ grid-column: 2;[^}]*flex-wrap: wrap; justify-content: flex-end;[^}]*min-width: 0; container-type: inline-size; \}")

    def test_sem_lugar_so_o_icone(self):
        m = re.search(r"@container \(max-width: 560px\) \{(.*?)\} \}", CSS)
        self.assertTrue(m)
        bloco = m.group(1)
        self.assertIn('.top-acts .mic-top .top-lbl, .top-acts .btn[data-a="ia"] .top-lbl { display: none; }', bloco)
        self.assertIn(".top-acts .mic-top { width: 44px; padding: 0;", bloco)

    def test_o_ler_com_ia_tem_o_nome_que_some(self):
        # 1.127.0: o Ler com IA é um .mic-top (a cor do tema), com o nome que some como o dos outros
        self.assertIn('<button class="mic-top ia-top" data-a="ia" data-v="${v}" aria-label="Ler com IA" title="Ler com IA">${ic(\'ia\')}<span class="top-lbl">Ler com IA</span>', APP)


if __name__ == "__main__":
    unittest.main()
