"""1.192.0: os nomes e os textos. A mesma coisa com o mesmo nome em toda tela (De quem, De terceiros, Índices e oportunidades); os
grupos do Filtros com o nome deles; a busca que não acha nada com a frase da família e o Limpar; o Começar do zero, as Versões
anteriores e o Apagar banco que contam tudo o que sai; e o ícone do assunto de cada campo.

Dados inventados (Ana, Beto, Banco Azul...); 02/11/2026."""
import unittest

from tests.tela_base import Tela, base, sync_playwright

BANCOS = [
    {"id": "b-azul", "nome": "Banco Azul", "cor": "#56AEFF", "contas": [{"id": "k-ana", "pessoa": "Ana", "cartao": True, "fechamento": 25, "vencimento": 5}]},
    {"id": "b-verde", "nome": "Banco Verde", "cor": "#4CD3A5", "contas": [{"id": "k-beto", "pessoa": "Beto", "cartao": False}]},
]
INVS = [
    dict(id="i1", nome="CDB Azul", tipo="cdb", banco="b-azul", valor=10000, indexador="cdi", taxa=100, inicio="2026-01-05", atualizado="2026-10-30"),
    dict(id="i2", nome="Caixinha da Carla", tipo="cdb", banco="b-verde", valor=2000, indexador="cdi", taxa=100, titular="terceiros", terceiro="Carla",
         inicio="2026-01-05", atualizado="2026-10-30"),
    dict(id="i3", nome="Caixinha do Davi", tipo="cdb", banco="b-verde", valor=500, indexador="cdi", taxa=100, titular="terceiros", terceiro="Davi",
         inicio="2026-01-05", atualizado="2026-10-30"),
]
FIXO = dict(id="r-alu", tipo="despesa", descricao="Aluguel", valor=1500, dia=10, inicio="2026-01", conta="k-ana", categoria="c-moradia")


def lanc(id, descricao, valor, data, pago=True, **mais):
    return dict(id=id, tipo=mais.pop("tipo", "despesa"), descricao=descricao, valor=valor, data=data, pago=pago, categoria=mais.pop("categoria", "c-educacao"), **mais)


NADA = "Nada com esse nome. Tente outra palavra. Limpar"


class _Telas(Tela):
    def largura(self, w, h=900):
        self.pg.set_viewport_size({"width": w, "height": h})
        self.addCleanup(lambda: self.pg.set_viewport_size({"width": self.LARGURA, "height": self.ALTURA}))

    def limpo(self, sel):
        """O texto numa linha só."""
        return " ".join((self.texto(sel) or "").split())

    def limpos(self, sel):
        return [" ".join(t.split()) for t in self.textos(sel)]


@unittest.skipUnless(sync_playwright, "precisa do playwright")
class TestBuscaVazia(_Telas):
    """A busca que não acha nada: a mesma frase em toda tela (a dos 8 apps) e o Limpar embaixo, que traz a lista de volta."""

    def test_agora_caixa_e_investimentos(self):
        self.abrir(base(bancos=BANCOS, investimentos=INVS, recorrencias=[FIXO], lancamentos=[lanc("l1", "Mercado", 100, "2026-11-01")]))
        for aba, campo, acao, frase in (("inicio", "#ini-q", "ini-busca-limpar", NADA), ("investimentos", "#q", "busca-limpar", NADA),
                                        ("caixa", "#cx-q", "cx-busca-limpar", "Nada com esse nome em novembro. Tente outra palavra. Limpar")):
            with self.subTest(aba):
                self.ir(aba)
                antes = self.conta("#app .vazio")
                self.digitar(campo, "zzz")
                self.assertEqual(self.limpo("#app .vazio"), frase)
                self.assertEqual(self.js("(b => [b.className, b.querySelectorAll('svg').length])(document.querySelector('#app .vazio .btn'))"), ["btn out", 1], "o botão de contorno")
                self.clicar(f'#app .vazio [data-a="{acao}"]')
                self.assertEqual(self.js("(i => [i.value, document.activeElement === i])(document.querySelector(a))", campo), ["", True], "o campo limpo e com o foco")
                self.assertEqual(self.conta("#app .vazio"), antes)

    def test_nas_configuracoes_e_nas_telas_do_mais(self):
        self.abrir(base(bancos=BANCOS, investimentos=INVS, recorrencias=[FIXO]))
        for tela, aba, k, algum in (("bancos", None, "mais-bancos", ".banco-row"), ("caixa", None, "mais-caixa", "section.card"), ("categorias", None, "mais-categorias", "section.card"),
                                    ("invest", None, "mais-invest", "#indices"), ("beneficios", None, "mais-beneficios", "section.card"), ("config", "opcoes", "config", "section.card")):
            with self.subTest(tela):
                self.ir_mais(tela, aba)
                nada = f'#app [data-busca-nada="{k}"]'
                self.assertFalse(self.pg.locator(nada).is_visible(), "com o campo vazio, a frase não aparece")
                self.digitar(f'#app input[data-busca="{k}"]', "zzz")
                self.assertEqual(self.limpo(nada), NADA)
                self.clicar(f'{nada} [data-a="busca-x"]')
                self.assertFalse(self.pg.locator(nada).is_visible())
                self.assertEqual(self.js("document.querySelector(a).value", f'#app input[data-busca="{k}"]'), "")
                self.assertTrue(self.pg.locator(f"#app .mais-painel {algum}").first.is_visible(), "a lista volta inteira")

    def test_so_o_filtro_diz_onde_mudar(self):
        self.abrir(base(bancos=BANCOS, investimentos=INVS[:1]), ui={"tab": "investimentos", "filtro": "terc"})
        self.assertEqual(self.texto("#app #inv-carteira .vazio"), "Nenhum investimento com esse filtro. Escolha outro em Filtros.")


@unittest.skipUnless(sync_playwright, "precisa do playwright")
class TestTituloDaTela(_Telas):
    def test_toda_tela_do_mais_tem_o_icone_do_titulo(self):
        """O título de cada tela do Mais com o ícone da linha dela no menu (a que mudou de nome também)."""
        self.abrir(base(bancos=BANCOS, investimentos=INVS, recorrencias=[FIXO]))
        self.ir("mais")
        linhas = self.js("[...document.querySelectorAll('#app .menu-row')].map(b => [b.dataset.v, b.querySelector('b').textContent.trim(), b.querySelector('svg').innerHTML])")
        self.assertIn("Índices e oportunidades", [x[1] for x in linhas])
        for tela, nome, icone in linhas:
            with self.subTest(nome):
                self.js("(Object.assign(T.S.ui, { tab: 'mais', maisTela: a }), T.render(), true)", tela)
                self.esperar()
                self.assertEqual(self.js("(h => [h.textContent.trim(), (h.querySelector('.mais-ic svg') || {}).innerHTML])(document.querySelector('#app .cab h1'))"), [nome, icone])


@unittest.skipUnless(sync_playwright, "precisa do playwright")
class TestDeQuem(_Telas):
    """A mesma escolha com o mesmo nome (De quem: Todos, Meus, De terceiros) e o mesmo desenho nos Investimentos e nos Gráficos; no
    Filtros, cada grupo com o ícone e o nome."""

    def medir(self):
        return self.js("""(() => { const r = e => e.getBoundingClientRect(), g = [...document.querySelectorAll('#app .filtros-corpo > .g-fil-g')], bs = [...document.querySelectorAll('#app .seg.rel-quem > button')];
          return { nomes: g.map(x => x.querySelector('.lbl').textContent), icones: g.map(x => x.querySelectorAll('.lbl > svg').length), papel: g.map(x => x.getAttribute('aria-label')),
            botoes: bs.map(b => b.querySelector('span').textContent), altos: [...new Set(bs.map(b => Math.round(r(b).height)))], largos: new Set(bs.map(b => Math.round(r(b).width))).size,
            linhas: new Set(bs.map(b => Math.round(r(b).top))).size, comIcone: bs.every(b => r(b.querySelector('svg')).width > 0), letra: [...new Set(bs.map(b => getComputedStyle(b).fontSize))],
            cortados: bs.filter(b => b.scrollWidth > b.clientWidth + 1).length, passa: document.documentElement.scrollWidth > innerWidth }; })()""")

    def test_o_mesmo_nome_e_o_mesmo_desenho_nas_duas_telas(self):
        d = base(bancos=BANCOS, investimentos=INVS, recorrencias=[FIXO], lancamentos=[lanc("l1", "Mercado", 100, "2026-11-01")])
        for larg, linhas in ((1280, 1), (390, 3), (320, 3)):
            self.largura(larg)
            for tela, ui, nomes in (("investimentos", {"tab": "investimentos"}, ["De quem", "Banco"]),
                                    ("graficos", {"tab": "mais", "maisTela": "graficos"}, ["Período do caixa", "De quem"])):
                with self.subTest(tela, larg=larg):
                    self.abrir(d, ui=ui)
                    m = self.medir()
                    self.assertEqual((m["nomes"], m["papel"], m["icones"]), (nomes, nomes, [1] * len(nomes)))
                    self.assertEqual(m["botoes"], ["Todos", "Meus", "De terceiros"])
                    self.assertEqual((m["linhas"], m["altos"], m["largos"]), (linhas, [50], 1), "numa linha no computador; no celular, um embaixo do outro")
                    self.assertEqual((m["comIcone"], m["letra"], m["cortados"], m["passa"]), (True, ["14px"], 0, False))

    def test_as_pessoas_dentro_do_de_quem_e_o_escolhido_ao_lado(self):
        self.abrir(base(bancos=BANCOS, investimentos=INVS), ui={"tab": "investimentos"})
        self.assertEqual(self.limpos('#app .rel-quem button'), ["Todos 3", "Meus 1", "De terceiros 2"], "quantos há de cada um")
        self.clicar('#app [data-a="filtro"][data-v="terc"]')
        self.assertEqual(self.textos('#app .g-fil-g[aria-label="De quem"] [data-a="pessoa-f"]'), ["Todas as pessoas", "Carla", "Davi"])
        self.assertEqual(self.js("(g => Math.round(g.querySelector('.chips').getBoundingClientRect().top - g.querySelector('.seg').getBoundingClientRect().bottom))(document.querySelector('#app .g-fil-g'))"), 8)
        self.clicar('#filtros-invest')
        self.assertIn("· De terceiros · Todos os bancos", self.texto("#app .alto-lista .agrupar-val"))
        self.clicar('#filtros-invest')
        self.assertEqual(self.textos('#app .card.alto-lista [data-a="inv-agrupar"]'), ["Banco", "De quem", "Vencimento", "Nenhum"])

    def test_o_relatorio_e_da_casa_toda(self):
        """O dono: "tirar o de quem é do filtro de relatóprios". Nem com os Investimentos filtrados; o De quem fica nos Gráficos e
        nas listas."""
        carro = dict(id="i4", nome="Carro", tipo="bens", valor=40000, indexador="deprecia", taxa=15, data_valor="2026-10-30")
        d = base(bancos=BANCOS, investimentos=INVS + [carro], recorrencias=[FIXO], ajustes={"hora_on": True, "hora_valor": 50})
        for larg in (1280, 390, 320):
            self.largura(larg)
            for aba, grupos, chaves, pdf in (("patrimonio", [], ["Detalhar bens"], "relatorio.pdf"), ("graficos", [], ["Apontamento de horas"], "relatorio-graficos.pdf"),
                                             ("ob", ["Mostrar"], [], "relatorio-oportunidades.pdf?mostrar=tudo")):
                with self.subTest(aba, larg=larg):
                    self.abrir(d, ui={"tab": "mais", "maisTela": "relatorio", "relAba": aba, "filtro": "terc"})
                    m = self.medir()
                    self.assertEqual((m["nomes"], self.textos("#app .rel-tools .linha-sw b"), m["passa"]), (grupos, chaves, False))
                    self.assertNotIn("De quem", self.texto("#app"))
                    self.assertEqual(self.js("document.querySelector('#app [data-a=\"rel-pdf\"]').getAttribute('href')"), pdf)
            self.abrir(d, ui={"tab": "mais", "maisTela": "graficos"})
            self.assertEqual(self.medir()["botoes"], ["Todos", "Meus", "De terceiros"], "nos Gráficos, continua")

    def test_o_mostrar_do_relatorio_de_beneficios(self):
        self.abrir(base(bancos=BANCOS, investimentos=INVS), ui={"tab": "mais", "maisTela": "relatorio"})
        self.clicar('#app [data-a="rel-aba"][data-v="ob"]')
        m = self.medir()
        self.assertEqual((m["nomes"], m["botoes"]), (["Mostrar"], ["Tudo", "Benefícios", "Oportunidades"]))
        self.assertEqual((m["linhas"], m["altos"], m["comIcone"], m["cortados"]), (3, [50], True, 0))


@unittest.skipUnless(sync_playwright, "precisa do playwright")
class TestNomes(_Telas):
    def test_o_que_o_celular_chama_de_invest_e_so_a_aba_dos_investimentos(self):
        self.abrir(base(bancos=BANCOS, investimentos=INVS))
        self.assertIn("Invest", self.textos("#nav button"))
        self.ir_mais("invest")
        self.assertEqual(self.texto("#app .cab h1"), "Índices e oportunidades")
        for w in (320, 390):
            self.largura(w)
            self.assertFalse(self.js("(h => h.scrollWidth > h.clientWidth + 1 || document.documentElement.scrollWidth > innerWidth)(document.querySelector('#app .cab h1'))"), w)

    def test_a_despesa_descontada_de_um_recebimento(self):
        """«Como é pago» e «Como pagou» pareciam a mesma pergunta: o campo que liga a despesa a um recebimento diz o que faz."""
        sal = dict(id="r-sal", tipo="receita", descricao="Salário", valor=5000, dia=5, inicio="2026-01", categoria="c-salario")
        self.abrir(base(bancos=BANCOS, recorrencias=[sal]))
        self.js("(T.abrirLancamento(null, { tipo: 'despesa' }), true)")
        self.esperar()
        rot = [t.split(" ·")[0].strip() for t in self.textos("#folhas .campo > label, #folhas .campo > .lbl")]
        self.assertIn("Descontado de", rot)
        self.assertEqual([t for t in rot if t.startswith("Como")], ["Como pagou"])
        self.assertEqual(self.js("[...document.querySelectorAll('#lf-vinc option')].map(o => o.textContent.trim())"), ["Nenhum recebimento", "Salário (dia 5)"])
        self.js("(T.fecharFolha(true), true)")

    def test_trazer_de_mensagem_ou_imagem_e_nenhuma(self):
        self.assertEqual(self.js("['Trazer de mensagem ou imagem', 'Imagens', 'Banco', 'Categoria', 'Quem recebe'].map(T.vazioDe)"), ["Nenhuma", "Nenhuma", "Nenhum", "Sem categoria", "Ninguém"])

    def test_cada_campo_com_o_icone_do_assunto(self):
        """Sem nenhuma palavra conhecida, o campo fica com o lápis: estes têm assunto."""
        r = self.js("['Liquidez', 'Vale para', 'Valor em', 'O que fazer', 'Descontado de', 'Descontos na fonte', 'De quem', 'Valor atual', 'Se cair no fim de semana ou feriado'].map(T.iconeCampo)")
        self.assertEqual(r, ["clock", "mail", "calendar", "list-checks", "percent", "percent", "user", "wallet", "calendar"])
        self.assertTrue(self.js("['clock', 'mail', 'calendar', 'list-checks', 'percent', 'user'].every(n => T.ic(n).includes('<path') || T.ic(n).includes('<circle') || T.ic(n).includes('<rect'))"), "os ícones existem")

    def test_as_frases_da_familia(self):
        frases = self.js("""(() => { const guarda = console.error, no_registro = []; console.error = (...x) => no_registro.push(x.map(String).join(' '));
          try { return [T.erroMicrofone(Object.assign(new Error('Could not start audio source'), { name: 'AbortError' })), no_registro]; } finally { console.error = guarda; } })()""")
        self.assertEqual(frases[0], "Não consegui abrir o microfone. Tente de novo.")
        self.assertEqual(len(frases[1]), 1)
        self.assertIn("Could not start audio source", frases[1][0], "o que o navegador disse, em inglês, fica no registro da tela")
        self.abrir(base(), ui={"tab": "mais", "maisTela": "config", "maisAba": "dados"})
        self.assertIn("As chaves das Integrações não vão junto.", self.texto("#exportar li:last-child"))
        self.assertNotIn("Remover", self._cru("T.fotosFormHTML ? (T.F = { fotos: ['a.jpg'] }, '') : ''"))

    def test_salvar_o_fixo_diz_salvar(self):
        self.abrir(base(bancos=BANCOS, recorrencias=[FIXO]))
        self.js("(T.abrirLancamento('v:r-alu:2026-11'), true)")
        self.esperar()
        self.assertEqual([t.strip() for t in self.textos("#folhas .folha-pe .btn")], ["", "Salvar só este mês", "Salvar todos os meses"])
        for w, linhas in ((320, 2), (360, 2), (390, 1), (430, 1), (1280, 1)):
            self.largura(w)
            self.esperar()
            m = self.js("[...document.querySelectorAll('#folhas .folha-pe .btn')].map(b => (r => [Math.round(r.height), b.scrollWidth > b.clientWidth + 1, b.scrollHeight > b.clientHeight + 1, r.right > innerWidth])(b.getBoundingClientRect()))")
            self.assertEqual({tuple(x) for x in m}, {(50, False, False, False)}, f"{w}: os três com 50 px e o nome inteiro")
            self.assertEqual(self.js("new Set([...document.querySelectorAll('#folhas .folha-pe .btn')].map(b => Math.round(b.getBoundingClientRect().top))).size"), linhas, w)
            self.assertTrue(self.js("[...document.querySelectorAll('#folhas .folha-pe .btn svg')].every(i => i.getBoundingClientRect().width > 0)"), f"{w}: com o ícone")
        self.js("(T.fecharFolha(true), true)")


@unittest.skipUnless(sync_playwright, "precisa do playwright")
class TestOQueSai(_Telas):
    """O Começar do zero, as Versões anteriores e o Apagar banco contam tudo o que muda."""

    def texto_de_apagar(self, d):
        self.abrir(d, ui={"tab": "mais", "maisTela": "config", "maisAba": "dados"})
        self.clicar('[data-a="apagar-tudo"]')
        t = self.texto("#folhas .folha-corpo")
        self.js("(T.fecharFolha(true), true)")
        return t

    def test_apagar_tudo_conta_tudo(self):
        ls = [lanc("l1", "Mercado", 100, "2026-11-01"), lanc("l2", "Padaria", 20, "2026-11-02"), lanc("l3", "Aluguel", 1500, "2026-10-10", recorrencia="r-alu", competencia="2026-10", pulado=True)]
        ben = dict(id="ben1", nome="Sala VIP", tipo="vezes", total=2, renova="ano")
        self.assertEqual(self.texto_de_apagar(base(bancos=BANCOS, investimentos=INVS, recorrencias=[FIXO], lancamentos=ls, beneficios=[ben])),
                         "Saem 2 lançamentos, 1 fixo, 3 investimentos, 2 bancos e 1 benefício. Uma cópia fica em Versões anteriores.")
        # quem usa só o Caixa lia «0 investimentos e 0 bancos»
        self.assertEqual(self.texto_de_apagar(base(lancamentos=ls[:1])), "Sai 1 lançamento. Uma cópia fica em Versões anteriores.")
        self.assertEqual(self.texto_de_apagar(base(bancos=BANCOS)), "Saem 2 bancos. Uma cópia fica em Versões anteriores.")
        self.assertEqual(self.texto_de_apagar(base()), "Não há nada cadastrado. Uma cópia fica em Versões anteriores.")
        self.assertEqual(self.js("T.oQueSai(Object.assign(T.normalizar(a), { horas: [{ id: 'h1', data: '2026-11-03', horas: 4 }] }))", base(lancamentos=ls[:2])), "Saem 2 lançamentos e as horas lançadas.")

    def test_versoes_dizem_o_que_tem_dentro(self):
        self.abrir(base(), ui={"tab": "mais", "maisTela": "config", "maisAba": "dados"})
        self.js("""(window.__versoes = T.api.versoes, T.api.versoes = async () => [
          { nome: 'a', quando: '2026-11-02T09:00:00', motivo: 'antes-de-importar', lancamentos: 214, investimentos: 7, total: 12345.6 },
          { nome: 'b', quando: '2026-11-01T09:00:00', motivo: 'auto', lancamentos: 1, investimentos: 0, total: 0 },
          { nome: 'c', quando: '2026-10-31T09:00:00', motivo: 'auto', lancamentos: 0, investimentos: 0, total: 0 }], T.abrirVersoes(), true)""")
        self.addCleanup(lambda: self.js("(T.fecharFolha(true), T.api.versoes = window.__versoes, true)"))
        self.esperar()
        self.assertEqual(self.textos("#folhas .versao-row > div > span"), ["214 lançamentos · 7 investimentos · R$ 12.346 · antes de importar", "1 lançamento · automática", "vazia · automática"])

    def test_apagar_o_banco_guarda_o_vencimento_da_fatura(self):
        """As compras da fatura aberta viravam contas atrasadas (valia o dia da compra), e as pagas mudavam de mês no Caixa."""
        ls = [lanc("l-liv", "Livro", 80, "2026-10-28", False, conta="k-ana", cartao=True), lanc("l-mes", "Mesa", 300, "2026-10-30", False, conta="k-ana", cartao=True, obs="Da sala"),
              lanc("l-pag", "Cinema", 50, "2026-09-26", True, conta="k-ana", cartao=True), lanc("l-pix", "Feira", 40, "2026-11-01", True, conta="k-ana"),
              lanc("l-bet", "Padaria", 12, "2026-11-01", True, conta="k-beto")]
        self.abrir(base(bancos=BANCOS, investimentos=INVS, recorrencias=[dict(FIXO, inicio="2026-11")], lancamentos=ls), ui={"tab": "mais", "maisTela": "bancos"})
        antes = self.js("['2026-09', '2026-10', '2026-11', '2026-12'].map(m => { const r = T.resumoMes(m); return [r.saiu, r.aSair]; }).concat([[T.saldoCaixa()]])")
        self.clicar('[data-a="banco"][data-id="b-azul"]')
        self.clicar('#folhas [data-a="b-excluir"]')
        self.assertEqual(self.texto("#folhas .folha-corpo"), "1 investimento, 4 lançamentos e 1 fixo ficam sem banco. Dá para escolher outro depois. "
                         "As compras da fatura aberta viram contas a pagar no vencimento dela.")
        self.clicar('#folhas [data-a="confirmar"]')
        por = {x["id"]: x for x in self.dados()["lancamentos"]}
        self.assertEqual([(por[i]["data"], por[i]["cartao"], por[i]["conta"]) for i in ("l-liv", "l-mes", "l-pag")], [("2026-12-05", False, ""), ("2026-12-05", False, ""), ("2026-11-05", False, "")])
        self.assertEqual([por[i].get("obs", "") for i in ("l-liv", "l-mes", "l-pag", "l-pix")], ["Compra de 28/10/2026", "Da sala · Compra de 30/10/2026", "Compra de 26/09/2026", ""])
        self.assertEqual((por["l-pix"]["data"], por["l-pix"]["conta"], por["l-bet"]["conta"]), ("2026-11-01", "", "k-beto"), "o que não é do cartão fica no dia dele")
        depois = self.js("['2026-09', '2026-10', '2026-11', '2026-12'].map(m => { const r = T.resumoMes(m); return [r.saiu, r.aSair]; }).concat([[T.saldoCaixa()]])")
        self.assertEqual(depois, antes, "o Caixa de cada mês e o saldo ficam como estavam")
        self.ir("inicio")
        self.assertNotIn("atrasada", self.tela())

    def test_apagar_o_banco_guarda_o_vencimento_do_fixo_no_cartao(self):
        """O fixo que já caiu na fatura aberta virava conta atrasada, no dia da compra."""
        fixo = dict(id="r-str", tipo="despesa", descricao="Streaming Mais", valor=45, categoria="", conta="k-ana", cartao=True, dia=28, inicio="2026-09", fim=None, obs="")
        pago = dict(lanc("l-set", "Streaming Mais", 45, "2026-09-28", True, conta="k-ana", cartao=True, recorrencia="r-str", competencia="2026-09"), fatura="2026-11-05")
        self.abrir(base(bancos=BANCOS, recorrencias=[fixo], lancamentos=[pago]), ui={"tab": "mais", "maisTela": "bancos"})
        conta = "['2026-10', '2026-12'].map(m => { const r = T.resumoMes(m); return [r.saiu, r.aSair]; })"
        antes = self.js(conta)
        self.clicar('[data-a="banco"][data-id="b-azul"]')
        self.clicar('#folhas [data-a="b-excluir"]')
        self.assertEqual(self.texto("#folhas .folha-corpo"), "1 lançamento e 1 fixo ficam sem banco. Dá para escolher outro depois. "
                         "As compras da fatura aberta viram contas a pagar no vencimento dela.")
        self.clicar('#folhas [data-a="confirmar"]')
        novo = [x for x in self.dados()["lancamentos"] if x["id"] != "l-set"]
        self.assertEqual([(x["data"], x["competencia"], x["recorrencia"], x["pago"], x["conta"], x["cartao"], x["obs"]) for x in novo],
                         [("2026-12-05", "2026-10", "r-str", False, "", False, "Compra de 28/10/2026")])
        self.assertEqual(self.js(conta)[0], antes[0], "outubro não ganha uma conta atrasada")
        self.ir("inicio")
        self.assertNotIn("atrasada", self.tela())
        self.clicar('#toast button')
        self.esperar()
        self.assertEqual([x["id"] for x in self.dados()["lancamentos"]], ["l-set"], "o Desfazer tira o que o apagar lançou")
        self.assertEqual((self.dados()["bancos"][0]["id"], self.dados()["recorrencias"][0]["conta"]), ("b-azul", "k-ana"))

    def test_apagar_um_banco_sem_nada(self):
        self.abrir(base(bancos=BANCOS), ui={"tab": "mais", "maisTela": "bancos"})
        self.clicar('[data-a="banco"][data-id="b-verde"]')
        self.clicar('#folhas [data-a="b-excluir"]')
        self.assertEqual(self.texto("#folhas .folha-corpo"), "O banco sai da lista.")
        self.js("(T.fecharFolha(true), true)")


if __name__ == "__main__":
    unittest.main()
