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
        self.assertIn("${botaoOutro('senha-salvar')}<button class=\"btn pri\" data-a=\"senha-salvar\">${ic('plus')}Adicionar</button>", self.js, "a Nova senha só cria, com o outro")

    def test_o_novo_lancamento_e_o_novo_investimento(self):
        self.assertIn("${f.duplicando ? '' : botaoOutro('lf-salvar', 'Adicionar e lançar outro')}<button class=\"btn pri\" data-a=\"lf-salvar\">${ic('plus')}Adicionar</button>", self.js)
        self.assertIn("${f.duplicando ? '' : botaoOutro('f-salvar')}<button class=\"btn pri\" data-a=\"f-salvar\">${ic('plus')}Adicionar</button>", self.js)
        self.assertIn("<button class=\"btn pri\" data-a=\"lf-salvar\">${ic('check')}Salvar</button>`;", self.js, "o que já existe: Salvar")

    def test_1_163_o_adicionar_e_abrir_outro_em_toda_janela_que_cria(self):
        """1.163.0 (o dono: "Tem vários locais que ainda não aparece o Adicionar e abrir outro"): o botão com contorno, com o +,
        à esquerda do Adicionar verde, em toda janela que cria; não ao editar, no Duplicar nem no banco por cima do Conferir."""
        self.assertIn("const botaoOutro = (acao, nome = 'Adicionar e abrir outro') => `<button class=\"btn outro\" data-a=\"${acao}\" data-mais=\"1\">${ic('plus')}${nome}</button>`;", self.js)
        for antes in ("${FC.id ? '' : botaoOutro('cat-salvar')}<button class=\"btn pri\" data-a=\"cat-salvar\">",
                      "${FB.id || sobre ? '' : botaoOutro('b-salvar')}<button class=\"btn pri\" data-a=\"b-salvar\">",
                      "${f.id ? lixeiraPe('fmeta-excluir') : botaoOutro('fmeta-salvar')}<button class=\"btn pri\" data-a=\"fmeta-salvar\">",
                      "${f.id ? lixeiraPe('horas-apagar') : botaoOutro('horas-salvar')}<button class=\"btn pri larga\" data-a=\"horas-salvar\">"):
            self.assertIn(antes, self.js)
        self.assertEqual(self.js.count("${f.id ? lixeiraPe('fben-excluir') : botaoOutro('fben-salvar')}<button class=\"btn pri\" data-a=\"fben-salvar\">"), 2,
                         "as milhas e o benefício")
        self.assertEqual(self.js.count("const ADICIONADO = 'Adicionado. Pode adicionar o próximo.';"), 1, "o aviso do PADROES.md")

    def test_o_que_a_ia_leu(self):
        self.assertIn("`Atualizar ${n}` : nl && !ni ? `Adicionar ${n}\\u00a0· ", self.js, "1.192.0: o ponto fica no fim da linha, na quebra")
        self.assertIn("${ic('plus')}Adicionar${n ? ' ' + n : ''}</button>", self.js, "os benefícios encontrados")

    def test_nenhum_verde_cria_com_outro_nome(self):
        verdes = re.findall(r'class="btn pri"[^>]*data-a="[a-z-]*salvar"[^>]*>(\$\{[^}]*\}\)?\}?)?([^<$]*)', self.js)
        self.assertGreater(len(verdes), 5)
        for _, txt in verdes:
            self.assertNotRegex(txt.strip(), r"^(Criar|Cadastrar|Lançar|Salvar e)\b", txt)


if __name__ == "__main__":
    unittest.main()
