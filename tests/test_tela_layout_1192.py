"""1.192.0: a cor e o layout da família. As 12 cores com a cor cheia nos fundos e a da letra nos textos; o contraste das etiquetas;
no celular, o Filtros e o Agrupar por fechados na primeira vez; a seta para baixo do Procurar; a marca redonda e a barra do
Selecionar; o respiro dos cartões; os 18 px entre eles; nada menor que 12 px; e as abas das Configurações inteiras no celular.

Dados inventados (Ana, Beto, Banco Azul...); 02/11/2026."""
import unittest

from tests.tela_base import Tela, base, BANCOS, sync_playwright
import calc  # noqa: E402  (a pasta do app entra no caminho pelo tests.base)

CDB = {"id": "i-cdb", "nome": "CDB Azul 2028", "tipo": "cdb", "banco": "b-azul", "valor": 10000, "indexador": "cdi_pct", "taxa": 110, "liquidez": "vencimento",
       "vencimento": "2028-03-15", "data_valor": "2026-11-01", "titular": "meu"}
TES = {"id": "i-tes", "nome": "Tesouro Selic", "tipo": "tesouro", "banco": "b-verde", "valor": 2000, "indexador": "selic_mais", "taxa": 0, "liquidez": "diaria",
       "data_valor": "2026-11-01", "titular": "meu"}
CX = {"id": "i-cx", "nome": "Caixinha da Carla", "tipo": "caixinha", "banco": "b-azul", "valor": 800, "indexador": "cdi_pct", "taxa": 100, "liquidez": "diaria",
      "data_valor": "2026-11-01", "titular": "terceiros", "terceiro": "Carla"}
LANC = [dict(id="l-merc", tipo="despesa", descricao="Mercado do bairro", valor=80, data="2026-11-01", pago=True, conta="k-verde", categoria="c-mercado"),
        dict(id="l-net", tipo="despesa", descricao="Internet", valor=100, data="2026-11-20", pago=False, conta="k-verde", categoria="c-contas"),
        dict(id="l-gas", tipo="despesa", descricao="Gás", valor=90, data="2026-10-30", pago=False, conta="k-verde", categoria="c-contas"),
        dict(id="l-tenis", tipo="despesa", descricao="Tênis", valor=300, data="2026-11-01", pago=False, conta="k-ana", cartao=True, categoria="c-roupas"),
        dict(id="l-free", tipo="receita", descricao="Freela", valor=700, data="2026-11-03", pago=False, conta="k-verde", categoria="c-salario"),
        dict(id="l-ap", tipo="aporte", descricao="Aporte no CDB Azul", valor=200, data="2026-11-01", pago=True, conta="k-ana", investimento="i-cdb")]
FIXOS = [dict(id="r-sal", tipo="receita", descricao="Salário", valor=5000, dia=5, inicio="2026-01", conta="k-verde", categoria="c-salario"),
         dict(id="r-luz", tipo="despesa", descricao="Luz", valor=150, dia=10, inicio="2026-01", conta="k-verde", categoria="c-contas")]
BENS = {"ok": True, "hoje": 34728, "registrado": 40000, "perde_ano": 4330, "n": 34, "versao": "1.17.0",
        "categorias": [{"id": "moveis", "nome": "Móveis", "taxa": 10, "hoje": 34728, "registrado": 40000, "n": 34}], "comodos": []}

# o contraste do texto de cada elemento à vista (o fundo é a soma dos que ele tem por baixo; em cima de um degradê, fica de fora):
# os que ficam abaixo de 4,5 (3 na letra grande), menos os botões desligados
CONTRASTE = """(sel) => {
  const cv = document.createElement('canvas'); cv.width = cv.height = 1; const cx = cv.getContext('2d', { willReadFrequently: true });
  const cor = (s) => { let m = /^rgba?\\(([\\d.]+),\\s*([\\d.]+),\\s*([\\d.]+)(?:,\\s*([\\d.]+))?\\)$/.exec(s); if (m) return [+m[1], +m[2], +m[3], m[4] === undefined ? 1 : +m[4]];
    m = /^color\\(srgb ([\\d.e-]+) ([\\d.e-]+) ([\\d.e-]+)(?: \\/ ([\\d.e-]+))?\\)$/.exec(s); if (m) return [m[1] * 255, m[2] * 255, m[3] * 255, m[4] === undefined ? 1 : +m[4]];
    cx.clearRect(0, 0, 1, 1); cx.fillStyle = s; cx.fillRect(0, 0, 1, 1); const d = cx.getImageData(0, 0, 1, 1).data; return [d[0], d[1], d[2], d[3] / 255]; };
  const sobre = (a, b) => [0, 1, 2].map(i => a[i] * a[3] + b[i] * (1 - a[3])).concat(1);
  const lum = (c) => { const f = (x) => { x /= 255; return x <= .03928 ? x / 12.92 : ((x + .055) / 1.055) ** 2.4; }; return .2126 * f(c[0]) + .7152 * f(c[1]) + .0722 * f(c[2]); };
  const razao = (a, b) => { const x = lum(a), y = lum(b); return (Math.max(x, y) + .05) / (Math.min(x, y) + .05); };
  const sai = [];
  for (const e of document.querySelectorAll(sel)) {
    if (!e.getClientRects().length || e.closest('[disabled], [aria-disabled=true]')) continue;
    const t = [...e.childNodes].filter(n => n.nodeType === 3).map(n => n.textContent).join(' ').trim(); if (!t || parseFloat(getComputedStyle(e).fontSize) < 1) continue;  // o ponto do painel é um desenho
    const pilha = []; let img = false, op = 1;
    for (let p = e; p; p = p.parentElement) { const c = getComputedStyle(p); op *= Number(c.opacity); if (c.backgroundImage !== 'none') { img = true; break; } const b = cor(c.backgroundColor); if (b[3] > 0) pilha.push(b); if (b[3] >= .999) break; }
    if (img || op < .95) continue;
    let f = [255, 255, 255, 1]; while (pilha.length) f = sobre(pilha.pop(), f);
    const c = getComputedStyle(e), px = parseFloat(c.fontSize), grande = px >= 24 || (px >= 18.66 && Number(c.fontWeight) >= 700), z = razao(sobre(cor(c.color), f), f);
    if (z < (grande ? 3 : 4.5)) sai.push([t.slice(0, 40), Math.round(z * 100) / 100, e.className]); }
  return sai; }"""


@unittest.skipUnless(sync_playwright, "precisa do playwright")
class _Telas(Tela):
    def largura(self, w, h=900):
        self.pg.set_viewport_size({"width": w, "height": h})
        self.addCleanup(lambda: self.pg.set_viewport_size({"width": self.LARGURA, "height": self.ALTURA}))

    def tema(self, qual):
        self.js("(localStorage.setItem('gerencia.tema', JSON.stringify(a)), T.aplicarTema(), true)", qual)
        self.addCleanup(lambda: self.js("(localStorage.removeItem('gerencia.tema'), T.aplicarTema(), true)"))

    def em(self, **ui):
        """Vai direto para uma tela (no computador, a barra de baixo não aparece)."""
        self.js("(Object.assign(T.S.ui, a), T.render(), true)", ui)
        self.esperar()

    def casa(self, **mais):
        d = dict(bancos=BANCOS, investimentos=[CDB, TES, CX], lancamentos=LANC, recorrencias=FIXOS)
        d.update(mais)
        return base(**d)

    def caixas(self, sel):
        """{left, top, right, bottom, width, height} de cada um à vista."""
        return self.js("[...document.querySelectorAll(a)].filter(e => e.getClientRects().length).map(e => { const r = e.getBoundingClientRect(); "
                       "return { left: r.left, top: r.top, right: r.right, bottom: r.bottom, width: r.width, height: r.height }; })", sel)


class TestCorDoApp(_Telas):
    """A cor cheia nos fundos e a da letra nos textos e nos ícones, como nos outros apps (antes, a letra era uma conta que dava um
    tom acinzentado no tema claro)."""
    TELAS = (dict(tab="inicio"), dict(tab="caixa"), dict(tab="investimentos"), dict(tab="mais", maisTela="config", maisAba="aparencia"))

    def test_as_12_cores_no_claro_e_no_escuro(self):
        self.abrir(self.casa())
        for tema in ("claro", "escuro"):
            self.tema(tema)
            for nome, cheia, letra in calc.CORES_APP:
                self.js("(Object.assign(T.S.d.ajustes, { cor: a, cor_dia: false }), T.aplicarTema(), true)", cheia)
                for ui in self.TELAS:
                    with self.subTest(tema=tema, cor=nome, tela=ui.get("maisAba") or ui["tab"]):
                        self.em(maisTela="", **ui) if "maisTela" not in ui else self.em(**ui)
                        self.assertEqual(self.pg.evaluate(CONTRASTE, "#app *, #nav *"), [], "todo texto dá para ler")
                        self.assertEqual(self.js("['--accent', '--accent-text'].map(v => { const e = document.createElement('i'); e.style.color = `var(${v})`; document.body.append(e); "
                                                 "const c = getComputedStyle(e).color; e.remove(); return '#' + c.match(/\\d+/g).slice(0, 3).map(x => (+x).toString(16).padStart(2, '0')).join('').toUpperCase(); })"),
                                         [cheia, letra if tema == "claro" else "#FF7268" if nome == "Vermelho" else cheia])  # 1.198.0: a do Vermelho, mais clara

    def test_as_etiquetas_dao_para_ler(self):
        """«Para conferir», «Lançada», «Meu», «De terceiros» e os alertas, em cima do cartão."""
        self.abrir(self.casa())
        for tema in ("claro", "escuro"):
            self.tema(tema)
            for nome, cheia, _ in calc.CORES_APP:
                with self.subTest(tema=tema, cor=nome):
                    self.js("(Object.assign(T.S.d.ajustes, { cor: a, cor_dia: false }), T.aplicarTema(), true)", cheia)
                    self.js("""(document.getElementById('app').insertAdjacentHTML('beforeend', `<div id="prova"><section class="card">${['tag taxa', 'tag meu', 'tag terc', 'tag alerta', 'tag pend',
                        'email-st st-conferir', 'email-st st-feito', 'email-st st-senha', 'email-st', 'promo-nova', 'sb-aqui'].map(c => `<em class="${c}">Etiqueta</em>`).join('')}</section></div>`), true)""")
                    self.assertEqual(self.pg.evaluate(CONTRASTE, "#prova *"), [])
                    self.js("(document.getElementById('prova').remove(), true)")

    def test_a_bolinha_da_cor_do_app_aparece_no_escolhido(self):
        """O banco da mesma cor do app, escolhido, ficava sem a bolinha."""
        self.abrir(self.casa(bancos=[dict(BANCOS[0], cor="#B99BFF"), BANCOS[1]]))
        self.js("(T.abrirLancamento(null, { tipo: 'despesa' }), true)")
        self.js("""(document.querySelector('#folhas .chip:has(.bol)').click(), true)""")
        self.esperar()
        r = self.js("(b => [getComputedStyle(b.parentNode).backgroundColor === getComputedStyle(b).backgroundColor, getComputedStyle(b).boxShadow])(document.querySelector('#folhas .chip.on .bol'))")
        self.assertIn(" 0px 0px 0px 2px", r[1], r)

    def test_o_icone_do_tema_escolhido_aparece(self):
        self.abrir(self.casa(), ui={"tab": "mais", "maisTela": "config", "maisAba": "aparencia"})
        for tema in ("claro", "escuro"):
            self.tema(tema)
            with self.subTest(tema=tema):
                self.em()
                igual = self.js("(b => getComputedStyle(b.querySelector('.ic')).color === getComputedStyle(b).color)(document.querySelector('.seg.temas button.on'))")
                self.assertTrue(igual, "o ícone na cor da letra do botão marcado")
                self.assertEqual(self.pg.evaluate(CONTRASTE, ".seg.temas button.on *"), [])

    def test_o_procurar_com_a_borda_e_50_de_altura(self):
        self.abrir(self.casa())
        for ui in (dict(tab="inicio"), dict(tab="caixa"), dict(tab="investimentos"), dict(tab="mais", maisTela="bancos")):
            with self.subTest(ui=ui):
                self.em(**ui)
                self.assertEqual(self.js("(e => { const c = getComputedStyle(e); return [Math.round(e.getBoundingClientRect().height), c.borderTopStyle, c.borderTopColor !== c.backgroundColor]; })"
                                         "(document.querySelector('#app .busca'))"), [50, "solid", True])


class TestPrimeiraVez(_Telas):
    """No celular, o Filtros e o Agrupar por começam fechados, com o escolhido ao lado; no computador, abertos. Depois, o que a
    pessoa deixou naquele aparelho."""

    def esquecer(self):
        self.js("(['agrupar-fechado', 'filtros-fechado'].forEach(k => localStorage.removeItem('gerencia.' + k)), true)")

    def blocos(self):
        return self.js("[...document.querySelectorAll('#app .agrupar > .agrupar-l')].filter(b => b.getClientRects().length).map(b => [b.id, b.getAttribute('aria-expanded'), (b.querySelector('.agrupar-val') || {}).textContent || ''])")

    def test_no_celular_fechados_com_o_escolhido(self):
        self.abrir(self.casa())
        self.esquecer()
        self.em(tab="caixa", cxModo="lista")
        self.assertEqual(self.blocos(), [["filtros-caixa", "false", "· Tudo"], ["agrupar-caixa", "false", "· Data"]])
        self.assertLess(self.caixas("#app .lanc")[0]["top"], self.ALTURA, "a lista já aparece na primeira tela")
        self.em(tab="investimentos")
        self.assertEqual([b[1] for b in self.blocos() if b[0] in ("filtros-invest", "agrupar-invest")], ["false", "false"])
        self.assertTrue(all(b[2] for b in self.blocos() if b[1] == "false"), "o escolhido ao lado do nome")

    def test_no_computador_abertos(self):
        self.abrir(self.casa())
        self.largura(1280)
        self.esquecer()
        self.em(tab="caixa", cxModo="lista")
        self.assertEqual({b[1] for b in self.blocos()}, {"true"})
        self.assertGreater(self.conta('[data-a="cx-filtro"]'), 0)

    def test_vale_o_que_a_pessoa_deixou(self):
        self.abrir(self.casa())
        self.esquecer()
        self.em(tab="caixa", cxModo="lista")
        self.clicar("#filtros-caixa")
        self.assertEqual([b[1] for b in self.blocos()], ["true", "false"], "só o que ela abriu")
        self.em(tab="investimentos")
        self.em(tab="caixa")
        self.assertEqual([b[1] for b in self.blocos()], ["true", "false"], "e continua assim ao voltar")
        self.clicar("#filtros-caixa")
        self.largura(1280)
        self.em()
        self.assertEqual([b[1] for b in self.blocos()], ["false", "true"], "fechado por ela, fica fechado no computador também")


class TestSetaDoProcurar(_Telas):
    """A seta para baixo no Procurar vai para o primeiro resultado, em toda lista (antes, no GerencIA, não andava)."""

    def descer(self, sel):
        self.pg.click(sel)
        self.pg.keyboard.press("ArrowDown")
        return self.js("(e => ({ classe: e.className, id: e.dataset.id || e.dataset.v || '', txt: e.innerText, campo: e.tagName === 'INPUT' }))(document.activeElement)")

    def test_caixa_e_investimentos(self):
        self.abrir(self.casa())
        self.em(tab="caixa", cxModo="lista")
        um = self.descer("#cx-q")
        self.assertIn("lanc", um["classe"])
        self.pg.keyboard.press("ArrowDown")
        dois = self.js("document.activeElement.dataset.id || document.activeElement.dataset.v")
        self.assertNotEqual(um["id"], dois, "a próxima linha")
        self.pg.keyboard.press("ArrowUp")
        self.pg.keyboard.press("ArrowUp")
        self.assertEqual(self.js("document.activeElement.id"), "cx-q", "para cima, de volta ao campo")
        self.em(tab="investimentos", sec="lista")
        self.assertIn("inv", self.descer("#q")["classe"])

    def test_no_agora_os_achados(self):
        self.abrir(self.casa())
        self.em(tab="inicio", agoraBusca="mercado")
        self.assertIn("Mercado do bairro", self.descer("#ini-q")["txt"])

    def test_no_mais_o_enter_abre_a_linha_e_nao_muda_chave(self):
        self.abrir(self.casa())
        self.em(tab="mais", maisTela="bancos")
        self.pg.fill('#app .busca-rapida input', "verde")
        self.esperar()
        antes = self.dados()
        self.assertIn("Banco Verde", self.descer('#app .busca-rapida input')["txt"])
        self.pg.keyboard.press("Enter")
        self.esperar()
        self.assertEqual(self.folha(), "Editar banco")
        self.assertEqual(self.dados(), antes, "nada mudou nos dados")

    def test_nas_configuracoes_a_seta_nao_muda_nada(self):
        """Nas Configurações o Procurar acha cartões, não linhas: a seta não vai para uma chave, e o Enter não a muda."""
        self.abrir(self.casa())
        self.em(tab="mais", maisTela="config", maisAba="opcoes")
        self.pg.fill('#app .busca-rapida input', "saldo")
        self.esperar()
        antes = self.dados()["ajustes"]
        self.descer('#app .busca-rapida input')
        self.pg.keyboard.press("Enter")
        self.esperar()
        self.assertEqual(self.dados()["ajustes"], antes)


class TestSelecionar(_Telas):
    """O Selecionar do Caixa como nos outros apps: o círculo de 26 px numa coluna só, a linha marcada de cantos redondos e a barra
    encostada na barra de baixo."""

    def comecar(self):
        self.abrir(self.casa())
        self.em(tab="caixa", cxModo="lista")
        self.clicar('[data-a="lsel-comecar"]')

    def test_a_marca_redonda_numa_coluna(self):
        self.comecar()
        self.clicar('.lanc[data-id="l-merc"]')
        for m in self.js("[...document.querySelectorAll('.lmarca')].map(e => { const c = getComputedStyle(e), r = e.getBoundingClientRect(); return [r.width, r.height, c.borderTopWidth, c.borderTopLeftRadius]; })"):
            self.assertEqual(m, [26, 26, "2px", "50%"])
        ini = self.js("[...document.querySelectorAll('.lanc:not(.sub) .ini')].map(e => Math.round(e.getBoundingClientRect().left))")
        self.assertEqual(len(set(ini)), 1, "as iniciais na mesma coluna, mesmo na linha que não se marca (o aporte, a fatura)")
        self.assertGreater(self.conta(".lmarca-vaga"), 0)
        raio, fundo = self.js("(c => [c.borderTopLeftRadius, c.backgroundColor])(getComputedStyle(document.querySelector('.lanc[data-id=\"l-merc\"]')))")
        self.assertEqual(raio, "14px", "a linha marcada de cantos redondos")
        self.assertNotIn(fundo, ("rgba(0, 0, 0, 0)", "transparent"), "e com o fundo da cor")

    def test_a_barra_encostada_na_de_baixo(self):
        self.comecar()
        self.clicar('.lanc[data-id="l-merc"]')
        self.pg.evaluate("scrollTo(0, 0)")
        barra, nav = self.caixas(".selbar")[0], self.caixas("#nav")[0]
        self.assertAlmostEqual(barra["bottom"], nav["top"], delta=1.5)
        self.assertNotIn(self.js("getComputedStyle(document.querySelector('.selbar')).backgroundColor"), ("rgba(0, 0, 0, 0)", "transparent"), "com fundo: a lista não aparece atrás")
        self.assertEqual(self.js("(b => { const r = b.getBoundingClientRect(), e = document.elementFromPoint(r.left + r.width / 2, r.top + r.height / 2); return b.contains(e); })(document.querySelector('.selbar .btn:last-child'))"), True)

    def test_o_ir_para_o_comeco_nao_cobre_a_barra(self):
        self.comecar()
        self.clicar('.lanc[data-id="l-merc"]')
        self.largura(390, 420)
        self.pg.evaluate("scrollTo(0, 500)")
        self.pg.wait_for_timeout(400)
        topo = self.caixas(".mwg-topo")
        if not topo:
            self.skipTest("a lista não rolou o bastante para o botão aparecer")
        vao = self.caixas(".selbar")[0]["top"] - topo[0]["bottom"]
        self.assertTrue(-1 <= vao <= 20, f"o botão fica logo acima da barra, sem subir demais: {vao:.0f} px")


class TestRespiro(_Telas):
    """O respiro do cartão igual em cima e embaixo, e 18 px de um cartão ao outro."""
    SOBRA = """() => { const vis = e => e.getClientRects().length && getComputedStyle(e).visibility !== 'hidden' && !e.closest('[hidden]'), sai = [];
      for (const c of document.querySelectorAll('#app .card')) { if (!vis(c) || c.classList.contains('fechada') || c.parentElement.closest('.card')) continue;
        const some = e => !vis(e) || e.closest('details:not([open]) > :not(summary)'), fins = [...c.querySelectorAll('button, input, select, textarea, svg, img')].filter(e => !some(e)).map(e => e.getBoundingClientRect().bottom);
        const w = document.createTreeWalker(c, NodeFilter.SHOW_TEXT); let n; while ((n = w.nextNode())) { if (!n.textContent.trim() || some(n.parentElement)) continue; const r = document.createRange(); r.selectNodeContents(n); fins.push(r.getBoundingClientRect().bottom); }
        if (!fins.length) continue; const s = c.getBoundingClientRect().bottom - Math.max(...fins); if (s > 40) sai.push([(c.querySelector('h2, .rot-t') || c).textContent.slice(0, 30), Math.round(s)]); }
      return sai; }"""

    def test_nada_sobra_embaixo_do_ultimo(self):
        """Antes, a margem do último elemento somava ao respiro do cartão: sobravam de 31 a 55 px embaixo."""
        self.abrir(self.casa())
        for ui in (dict(tab="inicio"), dict(tab="caixa", cxModo="fluxo"), dict(tab="caixa", cxModo="categorias"), dict(tab="caixa", cxModo="lista"), dict(tab="investimentos"),
                   *(dict(tab="mais", maisTela="config", maisAba=a) for a in ("integracoes", "dados", "aparencia", "opcoes")),
                   *(dict(tab="mais", maisTela=t) for t in ("bancos", "caixa", "categorias", "invest", "beneficios", "graficos", "relatorio"))):
            with self.subTest(ui=ui):
                self.em(**ui)
                self.assertEqual(self.pg.evaluate(self.SOBRA), [])

    def test_18_px_de_um_campo_ao_outro(self):
        """Depois de um campo de escolhas eram 28 a 32 px: a margem das escolhas somava à do campo."""
        self.abrir(self.casa(ajustes={"ben_aviso": True}))
        ENTRE = """() => { const vis = e => e.getClientRects().length > 0, cs = [...document.querySelectorAll('#folhas .campo, #app .campo')].filter(vis), sai = [];
          for (const c of cs) { const s = getComputedStyle(c), fs = [...c.children].filter(vis); if (!fs.length || c.matches('.shut')) continue;  // o que sobra dentro do campo, fora o respiro e a linha dele
            const d = Math.round(c.getBoundingClientRect().bottom - Math.max(...fs.map(e => e.getBoundingClientRect().bottom)) - parseFloat(s.paddingBottom) - parseFloat(s.borderBottomWidth)); if (d > 1) sai.push([c.innerText.split('\\n')[0], d]);
            let p = c.nextElementSibling; while (p && !vis(p)) p = p.nextElementSibling; if (p && p.matches('.campo') && p.getBoundingClientRect().top > c.getBoundingClientRect().top + 1 && Math.round(p.getBoundingClientRect().top - c.getBoundingClientRect().bottom) > 19) sai.push([c.innerText.split('\\n')[0], 'entre']); }
          return sai; }"""
        for nome, abre in (("Nova oportunidade", "T.abrirMeta(null)"), ("Novo benefício", "T.abrirBeneficio(null)"), ("Novo investimento", "T.abrirInvestimento(null)"), ("Editar banco", "T.abrirBanco('b-azul')")):
            with self.subTest(janela=nome):
                self.js(f"({abre}, true)")
                self.pg.wait_for_selector("#folhas .folha .campo")
                self.esperar()
                self.assertEqual(self.pg.evaluate(ENTRE), [])
                self.js("(T.fecharFolha(true), document.getElementById('folhas').innerHTML = '', true)")
        for aba in ("integracoes", "opcoes"):
            with self.subTest(aba=aba):
                self.em(tab="mais", maisTela="config", maisAba=aba)
                self.assertEqual(self.pg.evaluate(ENTRE), [])

    def test_18_px_entre_as_colunas_e_as_fileiras(self):
        self.abrir(self.casa())
        self.largura(1280, 900)
        self.em(tab="inicio")
        placar, resumo = self.caixas(".ini-g > .placar")[0], self.caixas(".ini-lado > .card")[0]
        self.assertAlmostEqual(resumo["left"] - placar["right"], 18, delta=1)
        self.assertAlmostEqual(placar["height"], resumo["height"], delta=1.5, msg="o painel do Patrimônio com a altura do Resumo")
        self.assertAlmostEqual(placar["width"], resumo["width"], delta=1.5)
        cards = self.caixas(".ini-c > .card, .ini-cards .card")
        esq, dir_ = min(c["left"] for c in cards), max(c["left"] for c in cards)
        if esq != dir_:
            self.assertAlmostEqual(dir_ - min(c["right"] for c in cards if c["left"] == esq), 18, delta=1)

    def test_18_px_entre_os_cartoes_do_sobre(self):
        self.abrir(self.casa())
        for w in (390, 1000, 1280):
            with self.subTest(largura=w):
                self.largura(w)
                self.em(tab="mais", maisTela="sobre")
                c = self.caixas(".sb-pagina > :not(.dobrar-linha)")  # 1.193.4: a linha do Fechar tudo, em cima deles
                self.assertEqual([round(b["top"] - a["bottom"]) for a, b in zip(c, c[1:])], [18, 18, 18])

    def test_18_px_entre_as_fileiras_dos_graficos(self):
        self.abrir(self.casa())
        self.largura(1280, 900)
        self.em(tab="mais", maisTela="graficos")
        cards = self.caixas(".g-pares > .card")
        self.assertGreater(len(cards), 2)
        col = sorted((c for c in cards if abs(c["left"] - cards[0]["left"]) < 2), key=lambda c: c["top"])
        for a, b in zip(col, col[1:]):
            fim = max(c["bottom"] for c in cards if abs(c["top"] - a["top"]) < 2)
            self.assertAlmostEqual(b["top"] - fim, 18, delta=1)


class TestLetraPequena(_Telas):
    """Nenhum texto menor que 12 px, nem nos Vencimentos com treze colunas no celular estreito."""
    PEQUENOS = """() => [...document.querySelectorAll('#app *, #folhas *')].filter(e => e.getClientRects().length && [...e.childNodes].some(n => n.nodeType === 3 && n.textContent.trim())
      && parseFloat(getComputedStyle(e).fontSize) < 12 && parseFloat(getComputedStyle(e).fontSize) >= 1 && !e.closest('svg')).map(e => [e.className, e.textContent.trim().slice(0, 30), getComputedStyle(e).fontSize])"""

    def test_os_vencimentos_com_treze_meses(self):
        meses = [dict(CDB, id=f"m{m}", nome=f"CDB mês {m}", valor=1000 * m, vencimento=f"2027-{m:02d}-10") for m in range(1, 13)]
        self.abrir(self.casa(investimentos=meses + [TES]))
        for w in (390, 320):
            with self.subTest(largura=w):
                self.largura(w, 800)
                self.em(tab="investimentos", sec="divisao", gAgrup="liq", gVenc="2027")
                self.assertEqual(self.conta(".venc-card .venc-bar"), 13)
                self.assertEqual(self.pg.evaluate(self.PEQUENOS), [])
                nomes = self.js("[...document.querySelectorAll('.venc-card .venc-eixo span')].filter(e => getComputedStyle(e).visibility !== 'hidden').map(e => { const r = document.createRange(); r.selectNodeContents(e); "
                                "const b = r.getBoundingClientRect(); return [e.textContent, b.left, b.right]; })")
                self.assertGreaterEqual(len(nomes), 6, "pelo menos um sim, um não")
                self.assertEqual(nomes[0][0], "Imediato")
                for a, b in zip(nomes, nomes[1:]):
                    self.assertLessEqual(a[2], b[1] + .5, f"{a[0]} não encosta em {b[0]}")

    def test_as_telas_de_sempre(self):
        self.abrir(self.casa())
        self.largura(320, 800)
        for ui in (dict(tab="inicio"), dict(tab="caixa", cxModo="lista"), dict(tab="caixa", cxModo="fluxo"), dict(tab="caixa", cxModo="categorias"), dict(tab="investimentos"),
                   *(dict(tab="mais", maisTela="config", maisAba=a) for a in ("integracoes", "dados", "aparencia", "opcoes")),
                   *(dict(tab="mais", maisTela=t) for t in ("bancos", "caixa", "categorias", "invest", "beneficios", "graficos", "relatorio"))):
            with self.subTest(ui=ui):
                self.em(**ui)
                self.assertEqual(self.pg.evaluate(self.PEQUENOS), [])


class TestNoCelularEstreito(_Telas):
    def test_as_quatro_abas_das_configuracoes_inteiras(self):
        self.abrir(self.casa())
        for w in (390, 320):
            with self.subTest(largura=w):
                self.largura(w, 800)
                self.em(tab="mais", maisTela="config", maisAba="opcoes")
                abas = self.js("[...document.querySelectorAll('#app .mais-abas button')].map(b => { const r = b.getBoundingClientRect(); return [b.innerText.trim(), r.left >= 0 && r.right <= innerWidth + .5, b.scrollWidth <= b.clientWidth + 1, "
                               "getComputedStyle(b).fontSize, [...b.querySelectorAll('svg')].some(s => s.getClientRects().length)]; })")
                self.assertEqual(abas, [[n, True, True, "13px", False] for n in ("Integrações", "Dados", "Aparência", "Opções")])

    def test_os_campos_ficam_dentro_do_cartao(self):
        self.abrir(self.casa())
        self.largura(320, 800)
        for aba in ("opcoes", "integracoes", "dados", "aparencia"):
            with self.subTest(aba=aba):
                self.em(tab="mais", maisTela="config", maisAba=aba)
                self.assertEqual(self.js("[...document.querySelectorAll('#app .card')].flatMap(c => { const l = c.getBoundingClientRect().right - parseFloat(getComputedStyle(c).paddingRight) + 1; "
                                         "return [...c.querySelectorAll('input, select, button:not(.mais-head):not(.rot)')].filter(e => e.getClientRects().length && e.getBoundingClientRect().right > l + 6).map(e => e.className + ' ' + (e.id || e.textContent.trim().slice(0, 20))); })"), [])

    def test_o_exemplo_cabe_no_campo(self):
        """O remetente das faturas, a frase da Memória da IA e a senha: o exemplo inteiro, sem corte."""
        corta = """(() => { const c = document.createElement('canvas').getContext('2d');
          return [...document.querySelectorAll('#email-de, #mem-texto, #sn-senha')].filter(e => e.getClientRects().length).map(e => { const s = getComputedStyle(e); c.font = s.font;
            return [e.id, c.measureText(e.placeholder).width <= e.clientWidth - parseFloat(s.paddingLeft) - parseFloat(s.paddingRight) + 1]; }); })()"""
        self.abrir(self.casa(ajustes={"ia": True, "email": True}))
        for w in (390, 320, 1000, 1280):  # a 1000 px o cartão tem a largura do celular
            with self.subTest(largura=w):
                self.largura(w, 844)
                self.em(tab="mais", maisTela="config", maisAba="integracoes")
                self.assertEqual(sorted(self.js(corta)), [["email-de", True], ["mem-texto", True]])
                self.js("(T.abrirSenhaNova(), true)")
                self.pg.wait_for_selector("#sn-senha")
                self.assertIn(["sn-senha", True], self.js(corta))
                self.js("(T.fecharFolha(true), true)")
                self.pg.wait_for_function("!document.querySelector('#sn-senha')")

    def test_no_cartao_estreito_de_1000_px_nada_passa_da_borda(self):
        """A 1000 px, o cartão das Integrações é mais estreito que o do celular: os dias com a letra só, e a lista que não cabe com «…»."""
        self.abrir(self.casa(ajustes={"ia": True, "hora_on": True, "hora_valor": 50, "hora_fixo": "r-sal", "hora_aviso": True}))
        for w, dias in ((1000, list("DSTQQSS")), (1280, ["Dom", "Seg", "Ter", "Qua", "Qui", "Sex", "Sáb"]), (390, list("DSTQQSS"))):
            with self.subTest(largura=w):
                self.largura(w)
                self.em(tab="mais", maisTela="config", maisAba="integracoes")
                self.pg.wait_for_selector(".wdp")
                self.assertEqual(self.js("[...document.querySelectorAll('.wdp')].map(b => b.innerText.trim())"), dias)
                self.assertEqual(self.js("[...document.querySelectorAll('.wdp')].filter(b => { const s = [...b.children].find(x => x.getClientRects().length).getBoundingClientRect(), r = b.getBoundingClientRect(); "
                                         "return s.left < r.left + 1 || s.right > r.right - 1; }).length"), 0, "a letra dentro do botão")
        self.assertEqual(self.js("[...new Set([...document.querySelectorAll('select.inp')].map(s => getComputedStyle(s).textOverflow))]"), ["ellipsis"])

    def test_o_nome_das_12_cores_inteiro(self):
        """A 1000 px, o cartão da Cor do app é estreito: quatro por linha, como no celular (o «Vermelho» saía cortado)."""
        self.abrir(self.casa())
        for w, colunas in ((1000, 4), (1280, 6), (390, 4), (320, 4)):
            with self.subTest(largura=w):
                self.largura(w)
                self.em(tab="mais", maisTela="config", maisAba="aparencia")
                self.pg.wait_for_selector("#cor .tsw")
                self.assertEqual(self.js("getComputedStyle(document.querySelector('#cor .tag-cores')).gridTemplateColumns.split(' ').length"), colunas)
                self.assertEqual(self.js("[...document.querySelectorAll('#cor .tsw')].filter(b => { const s = b.querySelector('span').getBoundingClientRect(), r = b.getBoundingClientRect(); "
                                         "return s.left < r.left - .5 || s.right > r.right + .5; }).map(b => b.textContent.trim())"), [])

    def test_os_milhoes_nao_passam_por_cima_do_do_lado(self):
        """Os três embaixo do placar, num painel de 280 px (1000 px de tela) ou de 254 (320): com 16 milhões, e com o nome comprido
        («Investimentos», sem os bens), nenhum nome ou valor encosta no do lado nem sai do painel; a letra fica em 12 px ou mais."""
        ruim = """(() => { const p = document.querySelector('.placar').getBoundingClientRect(), txt = e => { const r = document.createRange(); r.selectNodeContents(e); return r.getBoundingClientRect(); };
          const c = [...document.querySelectorAll('.placar-cols > div')].map(d => { const a = txt(d.querySelector('span')), b = d.querySelector('b').classList.contains('acento') ? d.querySelector('b').getBoundingClientRect() : txt(d.querySelector('b'));
            return { l: Math.min(a.left, b.left), r: Math.max(a.right, b.right) }; });
          return { colunas: c.length, encosta: c.slice(1).some((x, i) => x.l < c[i].r + 6), sai: c.some(x => x.r > p.right - 10 || x.l < p.left + 10),
            pequena: [...document.querySelectorAll('.placar-cols b')].some(b => parseFloat(getComputedStyle(b).fontSize) < 12) }; })()"""
        certo = {"colunas": 3, "encosta": False, "sai": False, "pequena": False}
        iguais = "[...new Set([...document.querySelectorAll('.placar-cols > div')].map(e => Math.round(e.getBoundingClientRect().width)))].length"
        for nome, valor, bens in (("milhões e bens", 16120872, BENS), ("milhões", 16120872, None), ("o de sempre e bens", 100017, BENS), ("o de sempre", 100017, None)):
            self.abrir(self.casa(investimentos=[dict(CDB, valor=valor)]), bens=bens)
            for w in (1000, 1280, 390, 320):
                with self.subTest(caso=nome, largura=w):
                    self.largura(w)
                    self.em(tab="inicio")
                    self.pg.wait_for_selector(".placar-cols b")
                    self.assertIn("Bens" if bens else "Bancos", self.js("document.querySelector('.placar-cols').textContent"))
                    self.assertEqual(self.js(ruim), certo)
                    if w == 1280:  # com espaço, os três da mesma largura e a letra de sempre
                        self.assertEqual(self.js(iguais), 1)
                        self.assertEqual(self.js("getComputedStyle(document.querySelector('.placar-cols b')).fontSize"), "20px")

    def test_no_caixa_do_mes_o_valor_nao_cobre_o_nome(self):
        """«Faltou R$ 49.081» a 320 px, e com milhões: o nome inteiro, com espaço até o valor, e o valor inteiro dentro do quadro."""
        ruim = """[...document.querySelectorAll('.cx-card .cxv-l')].map(l => { const t = s => { const r = document.createRange(); r.selectNodeContents(l.querySelector(s)); return r.getBoundingClientRect(); };
          const k = t('.cxv-k'), v = t('.cxv-v'), q = l.getBoundingClientRect(), lado = v.top < k.bottom && k.top < v.bottom;
          return [l.className.replace('cxv-l ', ''), lado && v.left < k.right + 4, v.right > q.right - 8 || k.left < q.left, parseFloat(getComputedStyle(l.querySelector('.cxv-v')).fontSize) < 14]; }).filter(x => x[1] || x[2] || x[3])"""
        for saiu in (900, 60881, 1260881):
            self.abrir(self.casa(lancamentos=[dict(LANC[0], valor=saiu), dict(LANC[4], valor=11800, data="2026-11-01", pago=True), LANC[1]]))
            for w in (320, 360, 390, 1000, 1280):
                with self.subTest(saiu=saiu, largura=w):
                    self.largura(w)
                    self.em(tab="inicio")
                    self.pg.wait_for_selector(".cx-card .cxv-v")
                    self.assertEqual(self.js(ruim), [])

    def test_o_escolhido_comprido_do_filtros_e_a_carteira_com_milhoes(self):
        """A 320 px, «· De terceiros · Todos os bancos» empurrava a seta para fora do cartão, e R$ 16 milhões cobriam a «Carteira»."""
        self.abrir(self.casa(investimentos=[dict(CDB, valor=16120872), TES, dict(CX, valor=8000)]))
        self.addCleanup(lambda: self.js("(localStorage.removeItem('gerencia.filtros-fechado'), true)"))
        for w in (320, 390, 1000):
            with self.subTest(largura=w):
                self.largura(w)
                self.js("(localStorage.setItem('gerencia.filtros-fechado', JSON.stringify({ invest: true })), true)")
                self.em(tab="investimentos", filtro="terc", pessoa=None, banco=None)
                self.pg.wait_for_selector("#filtros-invest .agrupar-val")
                self.assertEqual(self.texto("#filtros-invest .agrupar-val"), "· De terceiros · Todos os bancos")
                cartao, botoes = self.caixas("#app .card.alto-lista")[0], self.caixas("#app .alto-lista .agrupar-l")
                self.assertTrue(all(b["right"] <= cartao["right"] - 10 for b in botoes), (cartao, botoes))
                self.assertEqual(self.js("document.documentElement.scrollWidth > document.documentElement.clientWidth + 1"), False)
                self.em(filtro="todos")
                self.pg.wait_for_selector("#inv-carteira > .rot > b")
                self.assertEqual(self.js("""(() => { const t = s => { const r = document.createRange(); r.selectNodeContents(document.querySelector('#inv-carteira > .rot > ' + s)); return r.getBoundingClientRect(); };
                  const n = t('.rot-t'), v = t('b'), c = document.querySelector('#inv-carteira').getBoundingClientRect(); return [v.left > n.right + 4, v.right < c.right - 30]; })()"""), [True, True])

    def test_o_assunto_e_a_data_do_email_inteiros(self):
        """O «Precisa da senha» do lado levava a data para trás do «…» no celular estreito."""
        self.js("(window.__em = T.api.emails, T.api.emails = async () => (a), T.S.emails = undefined, true)", {"ligado": True, "conectada": True, "contas": [], "procura": {}, "itens": [
            {"id": "e00000000001", "de": "Banco Verde", "endereco": "fatura@bancoverde.com.br", "assunto": "Fatura 2", "arquivo": "f.pdf", "data": "2026-11-01", "estado": "senha"}]})
        self.addCleanup(lambda: self.js("(T.api.emails = window.__em, T.S.emails = undefined, true)"))
        self.abrir(self.casa(ajustes={"ia": True, "email": True}))
        self.largura(320, 844)
        self.em(tab="mais", maisTela="config", maisAba="integracoes")
        self.pg.wait_for_selector("#email .email-l small")
        self.assertEqual(self.texto("#email .email-l small"), "Fatura 2 · 01/11")
        self.assertTrue(self.js("(e => e.scrollWidth <= e.clientWidth && getComputedStyle(e).whiteSpace === 'normal')(document.querySelector('#email .email-l small'))"), "quebra a linha, sem cortar")

    def test_quem_vai_receber_com_o_sem_celular_embaixo(self):
        self.js("(window.__ap = T.api.avisoPessoas, T.api.avisoPessoas = async () => (a), T.S.avisoPessoas = undefined, T.S.avisoPedido = null, true)",
                {"pessoas": [{"id": "person.ana", "nome": "Ana", "celular": True, "eu": True}, {"id": "person.beto", "nome": "Beto", "celular": False}]})
        self.addCleanup(lambda: self.js("(T.api.avisoPessoas = window.__ap, T.S.avisoPessoas = undefined, T.S.avisoPedido = null, true)"))
        self.abrir(self.casa(ajustes={"dicas_aviso": True}))
        self.em(tab="mais", maisTela="config", maisAba="opcoes")
        self.pg.wait_for_selector("#op-dicas .quem-p")
        a, b = self.caixas("#op-dicas .quem-p")
        self.assertEqual((round(a["height"]), round(b["height"]), round(a["top"])), (round(b["height"]), round(a["height"]), round(b["top"])), "os dois do mesmo tamanho, na mesma linha")
        self.assertTrue(self.js("(b => { const s = b.querySelector('small'), n = [...b.querySelector('small').parentElement.childNodes].find(x => x.nodeType === 3), r = document.createRange(); r.selectNode(n); "
                                "return s.getBoundingClientRect().top >= r.getBoundingClientRect().bottom - 2; })(document.querySelectorAll('#op-dicas .quem-p')[1])"), "o «sem celular» na linha de baixo")


class TestUltimaEscolha(_Telas):
    """O dono, com o print do Tipo do InventarIA: "botões devem ocupar a largura inteira da tela". A última escolha, quando sobra
    sozinha na linha, ocupa a linha toda (o PADROES.md, «Escolhas em botões»): no celular, nenhuma grade de escolhas acaba com um
    vão no fim."""

    # as grades cuja última linha não chega à borda: [os três primeiros nomes, o que falta em px]
    VAO = """() => [...document.querySelectorAll('.chips:not(.rola), .seg:not(.bc-abas)')].filter(g => g.offsetParent).map(g => {
      const q = g.getBoundingClientRect(), s = getComputedStyle(g), fim = q.right - parseFloat(s.paddingRight) - parseFloat(s.borderRightWidth);
      const bs = [...g.children].filter(b => b.offsetParent).map(b => b.getBoundingClientRect()), base = Math.max(...bs.map(b => b.top));
      const falta = fim - Math.max(...bs.filter(b => Math.abs(b.top - base) < 3).map(b => b.right));
      return [[...g.children].slice(0, 3).map(b => b.textContent.trim()).join(' | '), Math.round(falta)]; }).filter(x => x[1] > 1)"""

    def test_sem_vao_no_fim_da_ultima_linha(self):
        ruins = []
        for w in (390, 320):
            self.largura(w)
            self.abrir(self.casa())
            self.js("(T.S.d.ajustes.horas = true, true)")
            for abrir, onde in (("T.abrirBanco('b-azul')", "Editar banco"), ("T.abrirBanco(null)", "Novo banco"), ("T.abrirBeneficio(null)", "Novo benefício"),
                                ("(T.abrirBeneficio(null), T.FBEN.tipo = 'milhas', T.pintarFolha())", "Novo benefício, milhas"),
                                ("T.abrirLancamento(null, { tipo: 'despesa' })", "Nova despesa"), ("T.abrirLancamento(null, { tipo: 'receita' })", "Novo recebimento"),
                                ("T.abrirInvestimento(null)", "Novo investimento"), ("(T.abrirMeta(null), T.FMETA.tipo = 'gasto', T.pintarFolha())", "Nova oportunidade")):
                self.js("(T.fecharFolha && T.fecharFolha(true), true)")
                self.js(f"({abrir}, true)")
                self.esperar()
                self.js("(window.semCorte.conferir(document), true)")
                ruins += [[w, onde, *x] for x in self.pg.evaluate(self.VAO)]
            self.js("(T.fecharFolha && T.fecharFolha(true), true)")
            for ui in ({"tab": "caixa"}, {"tab": "investimentos"}, {"tab": "mais", "maisTela": "graficos"}, {"tab": "mais", "maisTela": "relatorio"},
                       {"tab": "mais", "maisTela": "config", "maisAba": "opcoes"}, {"tab": "mais", "maisTela": "config", "maisAba": "aparencia"}):
                self.em(**ui)
                self.js("(window.semCorte.conferir(document), true)")
                ruins += [[w, str(ui), *x] for x in self.pg.evaluate(self.VAO)]
        self.assertEqual(ruins, [])


class TestIconeDosBotoes(_Telas):
    """O dono: "Botões devem ter ícone". O CSS escondia o do Tema, o do O mês fecha e o do Agrupar por do Uso da IA nas telas estreitas;
    agora ele aparece, e as três escolhas que não cabem numa linha ficam uma embaixo da outra."""
    USO = {"today": {"calls": 3}, "week": {"calls": 5, "kinds": {"ler": 4, "chat": 1}}, "days": [{"day": "2026-11-02", "calls": 3}], "recent": [],
           "month": {"calls": 40, "tokens": 12500, "custo_usd": 0.25, "custo_tipos": {"chat": {"usd": 0.004, "tokens": 1900}, "ler": {"usd": 0.246, "tokens": 27300}}}}
    # de cada botão: o nome, a altura, a letra, a largura do ícone à vista, se há 6 px ou mais dos dois lados e se o ícone tem a cor do
    # nome; o nome que acaba em «…», nem que falte menos de 1 px (o scrollWidth, em números inteiros, não vê), vem com o «…» no fim
    MEDIR = """[...document.querySelectorAll(a + ' > button')].map(b => { const q = b.getBoundingClientRect(), i = b.querySelector('svg').getBoundingClientRect(), r = document.createRange(); r.selectNodeContents(b);
        const t = [...r.getClientRects()].filter(x => x.width), c = getComputedStyle(b), n = b.querySelector('span') || b; r.selectNodeContents(n);
        const fim = getComputedStyle(n).textOverflow === 'ellipsis' && getComputedStyle(n).whiteSpace === 'nowrap' && r.getBoundingClientRect().width > n.getBoundingClientRect().width + 0.01 ? '…' : '';
        return [b.textContent.trim() + fim, Math.round(q.height), c.fontSize, Math.round(i.width), Math.min(...t.map(x => x.left - q.left), ...t.map(x => q.right - x.right)) >= 5.5, getComputedStyle(b.querySelector('svg')).color === c.color]; })"""
    ONDE = (("aparencia", ".seg.temas", ("Sistema", "Claro", "Escuro")), ("opcoes", "#op-caixa .comp-seg", ("No último dia", "Num dia fixo", "No salário")),
            ("integracoes", "#uso-ia .agrupar-seg", ("Tipo e IA", "Tipo", "IA")))

    def test_em_toda_largura_nos_dois_temas(self):
        self.abrir(self.casa(ajustes={"ia": True, "ia_entidade": "ai_task.google_ai_task"}))
        for tema in ("claro", "escuro"):
            self.tema(tema)
            for w in (320, 340, 351, 360, 375, 390, 1000, 1040, 1280):
                self.largura(w)
                for aba, sel, nomes in self.ONDE:
                    with self.subTest(tema=tema, largura=w, onde=sel):
                        self.em(tab="mais", maisTela="config", maisAba=aba)
                        self.js("(T.S.uso = a, T.S.usoEm = Date.now(), T.render(), window.semCorte.conferir(document), true)", self.USO)
                        self.assertEqual(self.js(self.MEDIR, sel), [[n, 50, "14px", 17, True, True] for n in nomes])


class TestAntesDeAbrir(unittest.TestCase):
    def test_o_abrindo_no_meio_da_tela(self):
        """GE-A03: enquanto o app carrega, «Abrindo…» (antes, a tela ficava vazia)."""
        import os
        from tests.base import RAIZ
        html = open(os.path.join(RAIZ, "gerencia", "app", "www", "index.html"), encoding="utf-8").read()
        self.assertIn('<main id="app"><p class="boot">Abrindo…</p></main>', html)


if __name__ == "__main__":
    unittest.main()
