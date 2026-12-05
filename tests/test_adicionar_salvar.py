"""1.131.2 (o dono: "padrão em todos os app,s os botões verdes de gravar, devem mostrar Adicionar, se de fato estou
adicionando, se não deve mostrar SALVAR"): o botão verde (btn pri) das janelas que criam diz Adicionar, também o que a IA
leu; o das que mudam o que já existe, Salvar. O app.js lido como texto."""
import os
import re
import unittest

APP = os.path.join(os.path.dirname(__file__), "..", "gerencia", "app", "www", "app.js")


class AdicionarOuSalvar(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        with open(APP, encoding="utf-8") as f:
            cls.js = f.read()

    def test_as_janelas_de_criar_e_mudar(self):
        for de, id_ in (("cat-salvar", "FC.id"), ("b-salvar", "FB.id"), ("fmeta-salvar", "f.id")):
            self.assertIn(f"data-a=\"{de}\">${{{id_} ? `${{ic('check')}}Salvar` : `${{ic('plus')}}Adicionar`}}</button>", self.js, de)
        self.assertEqual(self.js.count("data-a=\"fben-salvar\">${f.id ? `${ic('check')}Salvar` : `${ic('plus')}Adicionar`}</button>"), 2,
                         "as milhas e o benefício")
        self.assertIn("data-a=\"senha-salvar\">${ic('plus')}Adicionar</button>", self.js, "a Nova senha só cria")

    def test_o_novo_lancamento_e_o_novo_investimento(self):
        self.assertIn("${ic('plus')}Adicionar e lançar outro</button><button class=\"btn pri\" data-a=\"lf-salvar\">${ic('plus')}Adicionar</button>", self.js)
        self.assertIn("${ic('plus')}Adicionar e abrir outro</button><button class=\"btn pri\" data-a=\"f-salvar\">${ic('plus')}Adicionar</button>", self.js)
        self.assertIn("<button class=\"btn pri\" data-a=\"lf-salvar\">${ic('check')}Salvar</button>`;", self.js, "o que já existe: Salvar")

    def test_o_que_a_ia_leu(self):
        self.assertIn("`Atualizar ${n}` : nl && !ni ? `Adicionar ${n} · ", self.js)
        self.assertIn("${ic('plus')}Adicionar${n ? ' ' + n : ''}</button>", self.js, "os benefícios encontrados")

    def test_nenhum_verde_cria_com_outro_nome(self):
        verdes = re.findall(r'class="btn pri"[^>]*data-a="[a-z-]*salvar"[^>]*>(\$\{[^}]*\}\)?\}?)?([^<$]*)', self.js)
        self.assertGreater(len(verdes), 5)
        for _, txt in verdes:
            self.assertNotRegex(txt.strip(), r"^(Criar|Cadastrar|Lançar|Salvar e)\b", txt)


if __name__ == "__main__":
    unittest.main()
