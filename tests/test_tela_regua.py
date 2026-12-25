"""A régua da família (tests/regua.py) no GerencIA: cada tela da prévia com nomes de 60 letras, em 320, 390 e 1280 px, nos dois temas."""
import json, os, sys, unittest
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from regua import Regua
RAIZ = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
T = "window.GERENCIA_TESTE"
ui = lambda **u: f"() => {{ const T = {T}; T.fecharFolha(true); Object.assign(T.S.ui, {{ maisTela: '' }}, {json.dumps(u)}); T.render(); scrollTo(0, 0); }}"
abre = lambda js: f"() => {{ const T = {T}; T.fecharFolha(true); T.{js}; }}"
mais = lambda t, **u: ui(tab="mais", maisTela=t, **u)
TELAS = [("Agora", ui(tab="inicio")), ("Caixa", ui(tab="caixa")), ("Caixa, fluxo", ui(tab="caixa", cxModo="fluxo")), ("Caixa, categorias", ui(tab="caixa", cxModo="categorias")), ("Investimentos", ui(tab="investimentos")), ("Mais", ui(tab="mais")),
         ("Bancos", mais("bancos")), ("Fixos", mais("caixa")), ("Categorias", mais("categorias")), ("Índices", mais("invest")), ("Benefícios", mais("beneficios")), ("Gráficos", mais("graficos")), ("Relatório", mais("relatorio")),
         ("Integrações", mais("config", maisAba="integracoes")), ("Opções", mais("config", maisAba="opcoes")), ("Aparência", mais("config", maisAba="aparencia")), ("Dados", mais("config", maisAba="dados")), ("Sobre", mais("sobre")),
         ("Adicionar", abre("abrirEscolhaNovo()")), ("Despesa", abre("abrirLancamento(null, { tipo: 'despesa' })")), ("Investimento", abre("abrirInvestimento(null)")), ("Benefício", abre("abrirBeneficio(null)")), ("Banco", abre("abrirBanco(null)"))]


class ReguaDaFamilia(unittest.TestCase):
    def test_todas_as_telas(self):
        url = "file:///" + os.path.join(RAIZ, "preview", "gerencia-previa.html").replace("\\", "/").lstrip("/")
        erros = Regua(url, TELAS, pronto="#app .card", script="window.GERENCIA_TESTE = true;", fora=["Ana", "Beto"], antes=lambda pg: pg.evaluate(f"() => {{ {T}.S.d = window.__regua.alongar({T}.S.d); {T}.render(); }}"), aceitos=[(r"^toque: .*uso-bar", "as 7 barras do Uso da IA dividem a largura do celular de 320 px")], erro=False).medir()
        self.assertEqual(erros, [], "\n" + "\n".join(erros))


if __name__ == "__main__":
    unittest.main()
