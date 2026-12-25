"""1.120.0, três padrões da família (o PADROES.md), lidos no app.js, no styles.css, no teclas.js e no selectsheet.js:

- «O contorno do foco só com o teclado» (o dono: "percebi que o foco em vários campos fica muito estranho"): o teclas.js
  marca o jeito da última mexida no data-foco do <html>; o CSS só desenha o contorno com o teclado, e nas linhas por dentro.
- «Passar o mouse não pinta nada» (o dono: "olha a borda quando passo com mouse… revisar todos os apps"): nenhum :hover
  do CSS pinta, fora as linhas da barra lateral.
- «O relatório é uma tela do app» (o dono: "pq o relatório do inventaria trás e deixa o menu lateral e quando eu faço isso
  no do memoria e no do resolvia ele faz totalmente diferente?"; "Igual ao InventarIA"): Mais › Relatório de patrimônio é
  a tela 'relatorio', com a parte que o servidor faz (relatorio?parte=1) num Shadow DOM.
"""
import json
import os
import re
import unittest

from tests.base import importar_servidor

RAIZ = os.path.join(os.path.dirname(os.path.abspath(__file__)), "..")
WWW = os.path.join(RAIZ, "gerencia", "app", "www")


def ler(nome):
    with open(os.path.join(WWW, nome), encoding="utf-8") as f:
        return f.read()


PODE = {"cursor", "text-decoration", "text-decoration-line", "text-underline-offset", "opacity"}
LATERAL = re.compile(r"^\.side-link:hover, \.side-item:hover$")


def hovers(css):
    """Cada regra com :hover: (seletor, [propriedades])."""
    for m in re.finditer(r":hover", css):
        i = m.start()
        a = max(css.rfind("}", 0, i), css.rfind("{", 0, i), css.rfind(";", 0, i), css.rfind("`", 0, i))
        b = css.find("{", i)
        c = css.find("}", b)
        sel = " ".join(css[a + 1:b].split())
        yield sel, [p.split(":")[0].strip() for p in css[b + 1:c].split(";") if ":" in p]


class Foco(unittest.TestCase):
    def test_o_teclas_marca_o_jeito_da_ultima_mexida(self):
        t = ler("teclas.js")
        self.assertIn('window.addEventListener("pointerdown", () => marcarFoco("ponteiro"), true);', t)
        self.assertIn('if (e.key === "Tab" || (/^(Arrow|Page)|^(Home|End)$/.test(e.key) && !escrevendo(ativo()))) marcarFoco("teclado");', t)

    def test_o_contorno_so_com_o_teclado(self):
        css = ler("styles.css")
        self.assertIn(":focus-visible { outline: 2px solid var(--accent-text); outline-offset: 2px; }", css)
        self.assertIn('html:not([data-foco="teclado"]) :focus-visible,\nhtml:not([data-foco="teclado"]) :has(> input:focus-visible) { outline: none !important; }', css.replace("\r\n", "\n"))
        self.assertRegex(css, r"\.menu-row:focus-visible, \.side-link:focus-visible, \.side-item:focus-visible, \.op:focus-visible[^{]*\{ outline-offset: -2px; \}")
        self.assertIn('html[data-foco="teclado"] .ss-opt:focus-visible{background:var(--ss-soft2)}', ler("selectsheet.js"))


class Mouse(unittest.TestCase):
    def test_passar_o_mouse_nao_pinta_nada(self):
        for nome in ("styles.css", "selectsheet.js"):
            for sel, props in hovers(ler(nome)):
                if sel.startswith("@media") or LATERAL.search(sel):
                    continue
                with self.subTest(arquivo=nome, sel=sel):
                    self.assertEqual([p for p in props if p not in PODE], [])


def esconde_icone(css):
    """Os seletores que somem (display: none) com o ícone que está dentro de outra coisa."""
    sai = []
    for sel, corpo in re.findall(r"([^{}]+)\{([^{}]*)\}", re.sub(r"/\*.*?\*/", "", css, flags=re.S)):
        if re.search(r"display:\s*none", corpo):
            for s in re.split(r",(?![^(]*\))", sel):
                fim = re.split(r"[\s>+~]+", re.sub(r"\([^()]*\)|\[[^\]]*\]", "", s).strip())[-1]
                if re.search(r"^svg\b|\.i(c|c-s)?(?![\w-])", fim):
                    sai.append(" ".join(s.split()))
    return sai


class Icones(unittest.TestCase):
    """O dono: "Botões devem ter ícone". Sem lugar, quem tira o ícone, medindo e no fim, é só o semcorte.js."""

    def test_nenhum_css_esconde_o_icone_de_um_botao(self):
        self.assertEqual(esconde_icone(ler("styles.css")), [".abas-wrap.cfg .mais-abas .ic-s"], "só as abas das Configurações, no celular")
        with open(os.path.join(WWW, "..", "server.py"), encoding="utf-8") as f:  # o Relatório e as páginas dele
            paginas = f.read().replace("{{", "{").replace("}}", "}")
        self.assertEqual([s for s in esconde_icone(paginas) if len(s) < 200], [])

    def test_o_teste_acha_o_que_procura(self):
        self.assertEqual(esconde_icone("""/* .a svg { display: none } */ @media (max-width: 380px) { .seg.temas button .ic { display: none; } .b { color: red } }
            .comp-seg > button > svg, .x:is(.y, .z) .ic-s { gap: 1px; display:none } .cab > .icbtn, .top .lbl, .c:has(> .ic) { display: none; }"""),
                         [".seg.temas button .ic", ".comp-seg > button > svg", ".x:is(.y, .z) .ic-s"])


class Laranja(unittest.TestCase):
    def test_o_adicionar_do_alto_em_laranja(self):
        """«Nova e Adicionar em laranja»: no computador, o fundo transparente dos botões do alto deixava o Adicionar branco no
        branco (o `.top-acts .btn:not(.pri)` passava por cima do `button.btn.nova`)."""
        css = ler("styles.css")
        self.assertIn("button.btn.nova { background: var(--nova, #c83c0a);", css)
        self.assertIn(".top-acts .btn:not(.pri):not(.nova) { background: transparent; }", css)
        self.assertNotIn(".top-acts .btn:not(.pri) {", css)


class Agora(unittest.TestCase):
    def test_o_abrir_tudo_dos_cartoes(self):
        """No Agora, o Abrir tudo e o Fechar tudo dos cartões (o InventarIA 1.138.0: "opção para abrir e retrair tudo aqui")."""
        app = ler("app.js")
        agora = app[app.index("function telaInicio()"):app.index("function avisoIndices(")]
        # 1.177.0 (o dono: «colocar o botão procurar acima do resumo… talvez até o abrir e fechar tudo logo acima dele do procurar,
        # bem igual dos apps»): na linha do Procurar, à direita; saiu a linha fina solta do alto
        self.assertIn("""<button type="button" class="dobrar-tudo" data-cabecas=".card > .rot" data-escopo="#app" data-min="1" hidden></button></div>`;""", agora)
        self.assertNotIn("agora-dobrar", agora.replace("a .agora-dobrar", ""))
        self.assertLess(agora.index('class="busca ini-busca"'), agora.index('class="dobrar-tudo"'), "depois do campo")


class Relatorio(unittest.TestCase):
    def test_uma_tela_do_app(self):
        app = ler("app.js")
        self.assertIn("relatorio: 'Relatório'", app)
        # 1.130.3: com o título, como as outras telas, e o ‹ Mais só no celular (no computador, ele vem da barra lateral)
        # 1.145.0: com as abas Patrimônio e Benefícios e oportunidades; 1.166.0: e a Gráficos, no meio
        self.assertIn("return `${cabecalho(MAIS_TELAS.relatorio, '', false, 'lateral')}${abasRelatorio()}${relAba() === 'ob' ? telaRelatorioOB() : relAba() === 'graficos' ? telaRelatorioGraf() : telaRelatorio()}`;", app)
        self.assertIn("'Relatório': 'clipboard-list'", app)
        self.assertIn("@media (min-width: 1000px) { .uplink.na-lateral { display: none; } }", ler("styles.css"))
        self.assertNotIn("location.href = urlRelatorio()", app)
        self.assertIn("""<button class="side-link" data-a="mais-tela" data-v="relatorio" data-caminho="/relatorio\"""", app)
        self.assertIn("else if (r === '/relatorio') { if (FOLHA) fecharFolha(); S.ui.relAba = 'patrimonio'; irPara('mais', null, 'relatorio'); }", app)
        # 1.199.0: o #rel-corpo e, no fim, a Ordem dos cartões vêm do corpoRel, nas três abas
        self.assertIn("""const corpoRel = R => '<div id="rel-corpo" class="rel-corpo"></div>' + (cartoesRel(R).length ? botaoOrdem('rel-ordem') : '');""", app)
        tela = app[app.index("function telaRelatorio()"):app.index("function pintarRelatorio()")]
        self.assertLess(tela.index("botaoPdf(`relatorio.pdf"), tela.index("${corpoRel(REL)}"), "o Baixar PDF em cima")
        self.assertIn("const raiz = el.shadowRoot || el.attachShadow({ mode: 'open' });", app)
        self.assertIn("@media (min-width: 1000px) { .menu-list > li.na-lateral { display: none; } }", ler("styles.css"))

    def test_a_parte_do_servidor(self):
        S = importar_servidor()
        d = S.vazio()
        parte = S.gerar_relatorio(d, "escuro", parte=True).decode()
        self.assertTrue(parte.startswith("<style>:host{display:block;--a:"))
        self.assertIn("--bg:var(--ha-bg-dark", parte)
        self.assertNotRegex(parte, r"<html|<body|class=\"filtro\"|Voltar|@font-face|<script")
        for pedaco in ('<header class="cab">', "<h1>Relatório</h1>", '<div class="resumo">', '<footer class="marca">'):
            self.assertIn(pedaco, parte)
        m = re.search(r'<main class="relatorio" data-escolhas="([^"]*)">', parte)
        esc = json.loads(m.group(1).replace("&quot;", '"').replace("&#x27;", "'").replace("&amp;", "&"))
        self.assertEqual(esc, {"detalhar": False, "tem_bens": False, "rotulo_det": "Detalhar bens", "pdf": esc["pdf"],
                               "cartoes": ["p_resumo"], "imoveis": False}, "1.192.0: sem o De quem; 1.199.0: os cartões dela")
        self.assertTrue(esc["pdf"].startswith("patrimonio-"))
        self.assertIn("--bg:var(--ha-bg-light", S.gerar_relatorio(d, "claro", parte=True).decode())
        # a página do servidor continua com os botões dela
        pagina = S.gerar_relatorio(d, "claro").decode()
        self.assertTrue(pagina.startswith("<!doctype html>") and '<div class="barra">' in pagina and ".cab{display:flex;gap:14px;" in pagina)


if __name__ == "__main__":
    unittest.main()
