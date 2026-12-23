"""1.192.0: as linhas e os cartões mostram tudo (o nome, de quem é a conta, quando vence e o valor), sem o «…» e sem uma coisa em
cima da outra: nas linhas do Caixa, dos Fixos, dos Avisos e do Resumo, no Caixa do mês, na barra lateral e no título dos Fixos. E os
textos do dinheiro: «Faltou» quando sai mais do que entra, o sinal na frente do R$ e o R$ colado no número.

Dados inventados (Ana, Beto, Banco Azul...); 02/11/2026."""
import unittest

from tests.tela_base import Tela, base, sync_playwright
import calc  # noqa: E402

COMPRIDO = "Banco Cooperativo dos Servidores do Norte e do Nordeste Paulista"  # 64 letras
BANCOS = [
    {"id": "b-azul", "nome": "Banco Azul", "cor": "#56AEFF", "contas": [
        {"id": "k-ana", "pessoa": "Ana", "cartao": True, "fechamento": 5, "vencimento": 12}]},
    {"id": "b-comp", "nome": COMPRIDO, "cor": "#4CD3A5", "contas": [{"id": "k-comp", "pessoa": "Beto", "cartao": True, "fechamento": 25, "vencimento": 5}]},
]
NOME = "Mensalidade da escola de música das crianças"


def lanc(id, descricao, valor, data, pago=True, tipo="despesa", **mais):
    return dict(id=id, tipo=tipo, descricao=descricao, valor=valor, data=data, pago=pago, categoria=mais.pop("categoria", "c-educacao"), **mais)


LANCS = [
    lanc("l-sal", "Salário", 9000, "2026-11-01", tipo="receita", categoria="c-salario", conta="k-ana"),
    lanc("l-esc", NOME, 1234.56, "2026-11-02", False, conta="k-ana", parcela="8/10"),
    lanc("l-cond", "Condomínio", 2680, "2026-11-01", False, conta="k-ana", categoria="c-moradia"),
    lanc("l-far", "Farmácia", 90, "2026-10-20", False, conta="k-ana", cartao=True, categoria="c-saude"),
    lanc("l-pos", "Posto", 210, "2026-10-28", False, conta="k-ana", cartao=True, categoria="c-transporte"),
    lanc("l-liv", "Livraria", 60, "2026-10-10", False, conta="k-comp", cartao=True),
]
FIXOS = [
    dict(id="r-sal", tipo="receita", descricao="Salário", valor=119000, dia=5, inicio="2026-01", conta="k-ana", categoria="c-salario"),
    dict(id="r-esc", tipo="despesa", descricao=NOME, valor=1234.56, dia=10, inicio="2026-01", conta="k-comp", cartao=True, categoria="c-educacao"),
]
INVS = [
    dict(id="i-cdb", nome="CDB do " + COMPRIDO, tipo="cdb", banco="b-comp", pessoa="Beto", valor=50000, indexador="cdi", taxa=112, vencimento="2026-11-03",
         inicio="2026-01-05", atualizado="2026-10-30"),
    dict(id="i-lci", nome="LCI Azul", tipo="lci", banco="b-azul", pessoa="Ana", valor=8000, indexador="cdi", taxa=95, vencimento="2027-06-01",
         inicio="2026-01-05", atualizado="2026-10-30"),
]

# os textos das linhas que não cabem: cortados pelo «…», ou maiores que a caixa deles
CORTADOS = """(sel) => [...document.querySelectorAll(sel)].filter(e => e.getClientRects().length).filter(e => {
  const c = getComputedStyle(e);
  return (e.scrollWidth > e.clientWidth + 1 && c.display !== 'inline') || (c.textOverflow === 'ellipsis' && c.whiteSpace === 'nowrap'); })
  .map(e => e.textContent.trim().slice(0, 40))"""
# o texto de um elemento em cima do de outro (pelas letras, não pela caixa): [[um, outro]]
EM_CIMA = """([linhas, um, outro]) => { const letras = e => { const r = document.createRange(); r.selectNodeContents(e); return [...r.getClientRects()]; };
  return [...document.querySelectorAll(linhas)].filter(l => l.getClientRects().length).flatMap(l => {
    const a = l.querySelector(um), b = l.querySelector(outro); if (!a || !b) return [];
    const bate = letras(a).some(x => letras(b).some(y => x.left < y.right - 1 && y.left < x.right - 1 && x.top < y.bottom - 3 && y.top < x.bottom - 3));
    return bate ? [[a.textContent.trim().slice(0, 30), b.textContent.trim()]] : []; }); }"""


@unittest.skipUnless(sync_playwright, "precisa do playwright")
class TestLinhas1192(Tela):
    def largura(self, w, h=900):
        self.pg.set_viewport_size({"width": w, "height": h})
        self.addCleanup(lambda: self.pg.set_viewport_size({"width": self.LARGURA, "height": self.ALTURA}))
        self.js("(T.render(), true)")
        self.esperar()
        self.js("(T.ajustarTextos(), true)")

    def caixa(self, **mais):
        self.abrir(base(bancos=BANCOS, lancamentos=LANCS, **mais), ui={"tab": "caixa", "descAberto": None})

    def cortados(self, sel):
        return self.pg.evaluate(CORTADOS, sel)

    def em_cima(self, linhas, um, outro):
        return self.pg.evaluate(EM_CIMA, [linhas, um, outro])

    def retangulo(self, sel):
        return self.js(f"(r => ({{x: r.left, y: r.top, w: r.width, h: r.height, d: r.right, b: r.bottom}}))(document.querySelector({sel!r}).getBoundingClientRect())")

    # ---- o Caixa
    def test_as_linhas_do_caixa_inteiras(self):
        self.caixa()
        for w in (320, 390, 1000, 1280):
            self.largura(w)
            self.assertGreaterEqual(self.conta("#app .lanc"), 5)
            self.assertEqual(self.cortados("#app .lanc-t b, #app .lanc-t span, #app .lanc-d b, #app .cx-grupo-t b"), [], f"{w} px: nada cortado")
            self.assertEqual(self.em_cima("#app .lanc", ".lanc-t b", ".lanc-d b"), [], f"{w} px: o nome fora de cima do valor")
            self.assertEqual(self.em_cima("#app .lanc", ".lanc-t span", ".lanc-d .tag"), [], f"{w} px: a frase fora de cima da situação")
            self.assertFalse(self.js("document.documentElement.scrollWidth > innerWidth"), w)
        self.largura(390)
        t = self.texto('#app .lanc[data-id="l-esc"]')
        self.assertIn(NOME, t)
        self.assertIn("Educação · Banco Azul · Ana · parcela 8/10", " ".join(t.split()), "de quem é e qual parcela, sem abrir")

    def test_no_celular_a_frase_passa_por_baixo_do_valor(self):
        self.caixa()
        self.largura(390)
        # sem a situação embaixo do valor (paga), a frase de uma linha só ocupa a largura do nome e do valor
        frase, valor = self.retangulo('#app .lanc[data-id="l-sal"] .lanc-t > span'), self.retangulo('#app .lanc[data-id="l-sal"] .lanc-d > b')
        self.assertAlmostEqual(frase["d"], valor["d"], delta=1.5)
        self.assertGreaterEqual(frase["y"], valor["b"] - 4, "embaixo do valor")
        # numa palavra que não cabe ao lado do valor, o valor desce (a palavra não se parte)
        self.largura(320)
        nome, valor = self.retangulo('#app .lanc[data-id="l-cond"] .lanc-t > b'), self.retangulo('#app .lanc[data-id="l-cond"] .lanc-d > b')
        self.assertLess(nome["h"], 30, "Condomínio numa linha só")
        self.assertTrue(valor["y"] >= nome["b"] - 2 or valor["x"] >= nome["x"] + 60)

    def test_uma_coluna_ate_1199_e_duas_dali_em_diante(self):
        self.caixa()
        colunas = "new Set([...document.querySelectorAll('#app .cx-grupo .cx-it')].map(e => Math.round(e.getBoundingClientRect().left)).filter(Boolean)).size"
        for w, n in ((1000, 1), (1199, 1), (1200, 2), (1280, 2)):
            self.largura(w)
            if n == 1:
                self.assertLessEqual(self.js(f"[...document.querySelectorAll('#app .cx-it')].filter(e => getComputedStyle(e).display !== 'contents').length"), 0, w)
            else:
                self.assertGreaterEqual(self.js(colunas), 1, w)
                self.assertEqual(self.js("getComputedStyle(document.querySelector('#app .cx-itens')).gridTemplateColumns.split(' ').length"), 2, w)

    # ---- a fatura
    def test_a_fatura_diz_o_banco_e_embaixo_de_quem_e_quando_vence(self):
        self.caixa()
        fat = '#app .lanc.fatura[data-v^="k-ana|"]'
        self.assertEqual(self.texto(fat + " .lanc-t > b"), "Fatura Banco Azul")
        self.assertEqual(self.texto(fat + " .fat-abre").strip(), "Ana · vence 12/11 · 2 compras")
        self.assertNotIn("toque", self.tela(), "a seta diz que abre")
        giro = "getComputedStyle(document.querySelector('" + fat + " .fat-abre svg')).transform"
        self.assertEqual(self.js(f"document.querySelector('{fat}').getAttribute('aria-expanded')"), "false")
        self.assertEqual(self.js(giro), "none", "fechada, a seta para o lado")
        self.clicar(fat)
        self.pg.wait_for_timeout(250)
        self.assertEqual(self.js(f"document.querySelector('{fat}').getAttribute('aria-expanded')"), "true")
        self.assertIn("matrix(0, 1, -1, 0", self.js(giro), "aberta, para baixo")
        # quem ouve a tela sabe de qual cartão é o botão de pagar
        self.assertIn("Banco Azul · Ana", self.js("document.querySelector('#app button.visto[data-a=\"fatura-pagar\"][data-v^=\"k-ana|\"]').getAttribute('aria-label')"))

    # ---- o Agora
    def test_resumo_e_avisos_inteiros(self):
        self.abrir(base(bancos=BANCOS, investimentos=INVS, lancamentos=LANCS, recorrencias=FIXOS))
        for w in (320, 390, 1280):
            self.largura(w)
            self.assertEqual(self.cortados("#app .hl-v, #app .op-t b, #app .op-t span"), [], f"{w} px")
            self.assertIn("CDB do " + COMPRIDO, self.tela(), w)

    def test_o_aviso_que_vence_amanha_mostra_o_valor(self):
        self.abrir(base(bancos=BANCOS, investimentos=INVS, lancamentos=LANCS))
        linha = self.js("[...document.querySelectorAll('#app .op')].find(e => /Vence amanhã/.test(e.textContent)).innerText")
        self.assertRegex(linha, r"R\$ 5\d\.\d{3}")
        self.assertNotIn("1 dia", linha, "«1 dias» repetia o «Vence amanhã»")

    def test_caixa_do_mes_com_o_valor_embaixo_do_nome(self):
        muito = [dict(LANCS[0], valor=119000), dict(LANCS[2], valor=198765, pago=True), dict(LANCS[1], valor=43210)]
        self.abrir(base(bancos=BANCOS, investimentos=INVS, lancamentos=muito))
        for w in (320, 390, 1000, 1100, 1280, 1440):
            self.largura(w)
            self.assertEqual(self.em_cima("#app .cxv-l", ".cxv-k", ".cxv-v"), [], f"{w} px: o valor fora de cima do nome")
            self.assertEqual(self.em_cima("#app .cxv-l", ".cxv-s", ".cxv-v"), [], f"{w} px: e da previsão")
            self.assertEqual(self.cortados("#app .cxv-v"), [], w)
            ent, sai = self.retangulo("#app .cxv-l.ent .cxv-v"), self.retangulo("#app .cxv-l.sai .cxv-v")
            if abs(self.retangulo("#app .cxv-l.ent")["y"] - self.retangulo("#app .cxv-l.sai")["y"]) < 2:
                self.assertAlmostEqual(ent["y"], sai["y"], delta=1.5, msg=f"{w} px: os dois na mesma altura")

    # ---- os Fixos
    def test_fixos_o_valor_do_titulo_desce_quando_nao_cabe(self):
        self.abrir(base(bancos=BANCOS, recorrencias=FIXOS))
        self.ir_mais("caixa")
        tit, val = '#app .mais-head .mais-t > h2', '#app .mais-head .mais-t > .mais-aside'
        self.largura(320)
        a, b = self.retangulo(tit), self.retangulo(val)
        self.assertGreaterEqual(b["y"], a["b"] - 4, "em 320, o valor embaixo de Recebimentos")
        self.assertEqual(self.em_cima("#app .mais-head", "h2", ".mais-aside"), [])
        self.assertEqual(self.cortados("#app .op-t b, #app .op-t span, #app .mais-head h2"), [])
        self.largura(390)
        self.assertEqual(self.em_cima("#app .mais-head", "h2", ".mais-aside"), [])
        self.assertEqual(self.cortados("#app .op-t b, #app .op-t span"), [])
        self.assertIn(NOME, self.tela())
        self.largura(1280)
        a, b = self.retangulo(tit), self.retangulo(val)
        self.assertLess(abs((a["y"] + a["b"]) - (b["y"] + b["b"])) / 2, 4, "com espaço, os dois na mesma linha")

    # ---- a barra lateral
    def test_barra_lateral_com_um_banco_de_nome_comprido(self):
        self.abrir(base(bancos=BANCOS, investimentos=INVS, lancamentos=LANCS))
        for w in (1000, 1280, 1920):
            self.largura(w)
            lado = self.retangulo("#lado")
            nums = self.js("[...document.querySelectorAll('#lado .sl-num')].map(e => Math.round(e.getBoundingClientRect().right))")
            self.assertGreaterEqual(len(nums), 2)
            self.assertEqual(len(set(nums)), 1, f"{w} px: os valores alinhados")
            self.assertLess(nums[0], lado["d"] - 8, f"{w} px: dentro da barra")


@unittest.skipUnless(sync_playwright, "precisa do playwright")
class TestDinheiro1192(Tela):
    def test_sinal_na_frente_e_o_zero_sem_sinal(self):
        self.abrir(base())
        self.assertEqual(self.js("[T.brl(-5), T.brl(-5, 0), T.brl(-0.001), T.brl(-0.4, 0), T.brl(1234.5), T.brlG(-2200)]"),
                         ["−R$ 5,00", "−R$ 5", "R$ 0,00", "R$ 0", "R$ 1.234,50", "−R$ 2.200"])
        # o servidor escreve igual (o Relatório, o PDF, os avisos e a conversa)
        self.assertEqual([calc.fmt_brl(-5, 2), calc.fmt_brl(-5, 0), calc.fmt_brl(-0.001, 2), calc.fmt_brl(-0.4, 0), calc.fmt_brl(1234.5, 2)],
                         ["−R$ 5,00", "−R$ 5", "R$ 0,00", "R$ 0", "R$ 1.234,50"])
        # com os valores escondidos, nem o sinal aparece
        self.assertEqual(self.js("(T.S.oculto = true, [T.brl(-5), T.brl(5)])"), self.js("[T.brl(5), T.brl(-5)]"))
        self.js("(T.S.oculto = false, true)")

    def test_o_r_cifrao_nao_fica_sozinho_no_fim_da_linha(self):
        self.abrir(base())
        self.assertEqual(self._cru("[T.brl(5), T.brl(-5), T.usd(5)]"), ["R$\u00a05,00", "−R$\u00a05,00", self._cru("T.usd(5)")])
        self.assertTrue(self._cru("T.usd(5)").startswith("US$\u00a0"))
        # e o que se cola num campo continua lido como número
        for t in ("R$\u00a01.234,50", "R$ 1.234,50", "1.234,50"):
            self.assertEqual(self.js("T.numDinheiro(a)", t), 1234.5, t)
        for t in ("−R$ 50", "-R$ 50", "R$ -50", "−50"):
            self.assertEqual(calc.num_br(t), -50, t)

    def test_faltou_quando_sai_mais_do_que_entra(self):
        falta = [dict(LANCS[0], valor=1000), dict(LANCS[2], valor=3200, pago=True)]
        self.abrir(base(bancos=BANCOS, investimentos=INVS, lancamentos=falta))
        self.assertEqual(self.texto("#app .cxv-l.sob .cxv-k").strip(), "Faltou")
        self.assertEqual(self.texto("#app .cxv-l.sob .cxv-v"), "R$ 2.200", "a palavra já diz o sinal")
        self.ir("caixa")
        self.assertRegex(" ".join(self.tela().split()), r"Faltou R\$ 2\.200")
        self.assertNotIn("Sobrou", self.tela())
        self.clicar('#app [data-a="cx-modo"][data-v="fluxo"]')
        self.assertRegex(" ".join(self.tela().split()), r"Faltou por mês, em média")
        # e com sobra, como sempre
        self.abrir(base(bancos=BANCOS, investimentos=INVS, lancamentos=[dict(LANCS[0], valor=3200), dict(LANCS[2], valor=1000, pago=True)]))
        self.assertEqual((self.texto("#app .cxv-l.sob .cxv-k").strip(), self.texto("#app .cxv-l.sob .cxv-v")), ("Sobrou", "R$ 2.200"))


SALARIO = dict(FIXOS[0], id="r-sal", valor=5000, descontos=[{"id": "d1", "descricao": "INSS", "valor": 500}])
PLANO = dict(id="r-plano", tipo="despesa", descricao="Plano de saúde", valor=300, dia=5, inicio="2026-01", conta="k-ana", categoria="c-saude", vinculo="r-sal")
BENS = {"ligado": True, "hoje": 12000, "total": 12000, "itens": 7, "perda_ano": 1700, "categorias": [{"id": "eletronicos", "nome": "Eletrônicos", "hoje": 12000, "taxa": 20, "itens": 7}], "comodos": []}
MILHAS = {"id": "bn-voa", "tipo": "milhas", "nome": "Voa Mais", "pessoa": "Ana", "origem": "", "saldo": 12300, "saldo_em": "2026-10-01", "nivel": "Prata",
          "proximo": {"nivel": "Ouro", "pede": 25000, "tem": 3200, "unidade": "milhas"}, "usos": []}


@unittest.skipUnless(sync_playwright, "precisa do playwright")
class TestNumeros1192(Tela):
    def test_o_liquido_do_salario_e_um_so(self):
        """Nos Fixos e no Caixa, o que cai na conta: sem os descontos e sem os gastos que saem dele."""
        self.abrir(base(bancos=BANCOS, recorrencias=[SALARIO, PLANO]))
        self.ir("caixa")
        self.clicar('#app [data-a="cx-modo"][data-v="lista"]')
        self.assertIn("2 descontos · líquido R$ 4.200", self.texto("#app .desc-tog"))
        self.ir_mais("caixa")
        self.assertEqual(self.texto('#fixos-rec .banco-row[data-id="r-sal"] .op-n small'), "líquido R$ 4.200")
        # sem o gasto ligado, só os descontos; sem nada, o valor padrão
        self.abrir(base(bancos=BANCOS, recorrencias=[SALARIO, dict(PLANO, fim="2026-10")]), ui={"tab": "mais", "maisTela": "caixa"})
        self.assertEqual(self.texto('#fixos-rec .banco-row[data-id="r-sal"] .op-n small'), "líquido R$ 4.500", "o gasto que já acabou não conta")
        self.abrir(base(bancos=BANCOS, recorrencias=[dict(SALARIO, descontos=[]), PLANO]), ui={"tab": "mais", "maisTela": "caixa"})
        self.assertEqual(self.texto('#fixos-rec .banco-row[data-id="r-sal"] .op-n small'), "líquido R$ 4.700", "só o gasto ligado")
        self.abrir(base(bancos=BANCOS, recorrencias=[dict(SALARIO, descontos=[])]), ui={"tab": "mais", "maisTela": "caixa"})
        self.assertEqual(self.texto('#fixos-rec .banco-row[data-id="r-sal"] .op-n small'), "padrão")

    def test_datas_curtas_com_o_zero(self):
        self.abrir(base())
        self.assertEqual(self.js("[T.diaMes('2026-11-05'), T.diaMes('2027-01-31'), T.diaMes('2026-12-09')]"), ["05/11", "31/01", "09/12"])

    def test_valores_escondidos(self):
        """Com o olho fechado some o dinheiro da casa (também o saldo de um benefício); o preço de fora fica."""
        saldo = {"id": "bn-loja", "nome": "Saldo da loja", "origem": "", "tipo": "saldo", "total": 75, "moeda": "BRL", "renova": "mes", "desde": "2026-01-20", "usos": []}
        promos = {"ligado": True, "conferindo": False, "atualizado": "2026-11-02T08:01:00-03:00", "aparelhos": ["celular"], "servicos": [], "fora": [], "promocoes": [
            {"id": "p1", "servico": "cine", "nome": "Cine Lua", "url": "https://example.com", "plano": "Padrão", "preco": 9.9, "meses": 0, "normal": 29.9, "ate": "", "quem": "",
             "visto": "2026-11-01", "paga": 29.9}]}
        self.abrir(base(bancos=BANCOS, recorrencias=[SALARIO], beneficios=[saldo]), ui={"tab": "inicio"}, promos=promos)
        self.assertIn("Saldo da loja (R$ 75) até", self.tela())
        self.js("(T.S.oculto = true, T.render(), true)")
        self.addCleanup(lambda: self.js("(T.S.oculto = false, true)"))
        tela = " ".join(self.tela().split())
        self.assertIn("Saldo da loja (R$ •••••) até", tela)
        self.assertNotIn("R$ 75", tela)
        self.assertIn("Cine Lua: R$ 9,90 por mês", tela, "o preço da loja não é segredo")
        self.js("(T.S.ui.tab = 'mais', T.S.ui.maisTela = 'beneficios', T.render(), true)")
        tela = " ".join(self.tela().split())
        self.assertIn("R$ 9,90 de R$ 29,90", tela)
        self.assertIn("você paga R$ •••••", tela, "o que a casa paga, sim")
        self.assertIn("restam R$ •••••", tela)

    def test_milhas_com_o_ponto_ao_digitar(self):
        self.abrir(base(bancos=BANCOS, beneficios=[MILHAS]), ui={"tab": "mais", "maisTela": "beneficios"})
        self.clicar('#beneficios .mil-row [data-a="ben-editar"]')
        campos = "['fben-saldo', 'fben-pede', 'fben-tem'].map(i => document.getElementById(i).value)"
        self.assertEqual(self.js(campos), ["12.300", "25.000", "3.200"])
        self.assertIn("O que se junta", self.folha_texto())
        self.digitar("#fben-saldo", "1234567")
        self.assertEqual(self.js(campos)[0], "1.234.567")
        self.clicar('#folhas [data-a="fben-salvar"]:not([data-mais])')
        self.esperar()
        b = self.dados()["beneficios"][0]
        self.assertEqual((b["saldo"], b["proximo"]["pede"], b["proximo"]["tem"], b["saldo_em"]), (1234567, 25000, 3200, "2026-11-02"))
        # só abrir e salvar não muda o saldo nem a data dele
        self.clicar('#beneficios .mil-row [data-a="ben-editar"]')
        self.clicar('#folhas [data-a="fben-salvar"]:not([data-mais])')
        self.esperar()
        self.assertEqual(self.dados()["beneficios"][0], b)
        # e o Resgatei
        self.clicar('#beneficios .mil-row [data-a="ben-usar"]')
        self.digitar("#fben-usou", "10500")
        self.assertEqual(self.js("document.getElementById('fben-usou').value"), "10.500")
        self.clicar('#folhas [data-a="fben-usou"]')
        self.esperar()
        self.assertEqual(self.dados()["beneficios"][0]["usos"][-1]["qtd"], 10500)



if __name__ == "__main__":
    unittest.main()
