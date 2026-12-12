"""GerencIA 1.155.0 (o dono: "em telas maiores essas telas de adicionar de todos os apps poderiam ter largura pelo menos o
dobro maior, até para ter mais espaço para os botões, isso vale para TODOS os APPS"): no computador, a janela com campos
(adicionar, editar) fica com o dobro da largura; as confirmações, as listas e a Conversa, como estão.
"""
import re
import unittest
from pathlib import Path

RAIZ = Path(__file__).resolve().parent.parent
CSS = re.sub(r"\s+", " ", (RAIZ / "gerencia/app/www/styles.css").read_text(encoding="utf-8"))
JS = re.sub(r"\s+", " ", (RAIZ / "gerencia/app/www/app.js").read_text(encoding="utf-8"))


class TestJanelasLargas(unittest.TestCase):
    def test_a_janela_com_campos_fica_larga(self):
        self.assertIn("el.classList.toggle('larga', FOLHA.montar !== montarChat && !!el.querySelector('.folha-corpo .campo'));", JS)

    def test_no_computador_ate_1280_e_no_celular_como_antes(self):
        desk = CSS[CSS.index("/* as janelas viram uma janela no meio da tela */"):]
        self.assertIn(".folha.larga { max-width: 1280px; }", desk[:desk.index("#toast")])
        self.assertRegex(CSS, r"\.folha \{ position: fixed;[^}]*max-width: 640px;")


if __name__ == "__main__":
    unittest.main()
