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
                                         [cheia, letra if tema == "claro" else cheia])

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
        self.assertLessEqual(topo[0]["bottom"], self.caixas(".selbar")[0]["top"] + 1, "o botão fica por cima da barra")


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
                c = self.caixas(".sb-pagina > *")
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
        for w in (390, 320):
            with self.subTest(largura=w):
                self.largura(w, 844)
                self.em(tab="mais", maisTela="config", maisAba="integracoes")
                self.assertEqual(sorted(self.js(corta)), [["email-de", True], ["mem-texto", True]])
                self.js("(T.abrirSenhaNova(), true)")
                self.pg.wait_for_selector("#sn-senha")
                self.assertIn(["sn-senha", True], self.js(corta))
                self.js("(T.fecharFolha(true), true)")
                self.pg.wait_for_function("!document.querySelector('#sn-senha')")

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


class TestAntesDeAbrir(unittest.TestCase):
    def test_o_abrindo_no_meio_da_tela(self):
        """GE-A03: enquanto o app carrega, «Abrindo…» (antes, a tela ficava vazia)."""
        import os
        from tests.base import RAIZ
        html = open(os.path.join(RAIZ, "gerencia", "app", "www", "index.html"), encoding="utf-8").read()
        self.assertIn('<main id="app"><p class="boot">Abrindo…</p></main>', html)


if __name__ == "__main__":
    unittest.main()
