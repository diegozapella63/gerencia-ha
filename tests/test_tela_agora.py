"""1.177.0: o Agora mais caprichado e na ordem da casa.

- o Caixa do mês com cara de valores (o dono: «essa info é bem importante no agora do gerencia, então deixa ela mais
  caprichada, com cara de valores, mais bonita»): o Entrou, o Saiu e o Sobrou em números grandes;
- o Procurar em cima do Resumo, com o Abrir tudo e o Fechar tudo à direita (o dono: «colocar o botão procurar acima do
  resumo, igual fizemos nos outros apps, talvez até o abrir e fechar tudo logo acima dele do procurar, bem igual dos apps»);
- a Ordem dos cartões do Agora (o dono: «no agora do inventaria e gerencia, colocar ordem dos cards, igual tem no
  cronologia, resolvia»): o alto (o placar, o Procurar e o Resumo) fixo e os cartões de baixo na ordem guardada em
  agora_ordem e agora_ocultos.

Dados inventados (Ana, Beto, Banco Azul, Banco Verde)."""
import unittest

from tests import base as _base  # noqa: F401 (põe a pasta do app no caminho, para o calc)
from tests.tela_base import base, BANCOS
from tests.test_tela_mais import TelaMais, LANC, INVS
from tests.test_tela_ordem import _Ordem
import calc  # noqa: E402

# a cor que uma variável do CSS dá ao texto, para comparar com a cor de um número
COR = """(a) => { const e = document.createElement('i'); e.style.color = `var(${a[1]})`; document.querySelector('#app').append(e);
  const c = getComputedStyle(e).color; e.remove(); return getComputedStyle(document.querySelector(a[0])).color === c; }"""


class TestCaixaDoMes(TelaMais):
    def linhas(self):
        """[nome, valor, a linha de baixo] de cada linha do Caixa do mês (o texto de verdade, sem as maiúsculas do CSS)."""
        return self.js("""[...document.querySelectorAll('#app .cx-card .cxv-l')].map(l => [l.querySelector('.cxv-k').textContent.trim(),
          l.querySelector('.cxv-v').textContent.trim(), (l.querySelector('.cxv-s') || {textContent: ''}).textContent.trim()])""")

    def tamanho(self, sel):
        return self.js("parseFloat(getComputedStyle(document.querySelector(a)).fontSize)", sel)

    def test_entrou_saiu_e_sobrou_em_numeros_grandes(self):
        self.abrir(base(bancos=BANCOS, investimentos=INVS, lancamentos=LANC))
        self.assertTrue(self.texto("#app .cx-card .rot-t").startswith("Caixa de novembro"))
        self.assertEqual(self.linhas(), [["Entrou", "R$ 5.000", ""], ["Saiu", "R$ 1.200", "+ R$ 190 a pagar"], ["Sobrou", "R$ 3.800", "previsto R$ 3.610"]],
                         "entrou 5.000 e saiu 1.200; a internet e a academia de novembro a pagar")
        self.assertEqual(self.conta("#app .cx-card .cx-resumo"), 0, "no lugar das três colunas pequenas")
        self.assertEqual(self.conta("#app .cx-card .cxv-ic svg"), 3, "cada linha com o seu ícone")
        # números grandes, o Sobrou o maior; cada um na sua cor
        self.assertGreaterEqual(self.tamanho("#app .cxv-l.ent .cxv-v"), 24)
        self.assertGreaterEqual(self.tamanho("#app .cxv-l.sai .cxv-v"), 24)
        self.assertGreater(self.tamanho("#app .cxv-l.sob .cxv-v"), self.tamanho("#app .cxv-l.ent .cxv-v"))
        for sel, var in ((".cxv-l.ent .cxv-v", "--entra"), (".cxv-l.sai .cxv-v", "--sai"), (".cxv-l.sob .cxv-v", "--good")):
            self.assertTrue(self.pg.evaluate(COR, ["#app " + sel, var]), sel)
        self.assertNotEqual(self.js("getComputedStyle(document.querySelector('#app .cxv-l.sob')).backgroundImage"), "none", "o Sobrou num quadro")
        # o pé de antes continua: o Saldo hoje abre o Caixa
        self.assertIn("Saldo hoje R$ 3.800 · fim do mês R$ 3.460", self.linha(".cx-card", "Saldo hoje"))
        self.clicar("#app .cx-saldo-pe")
        self.assertEqual(self.js("T.S.ui.tab"), "caixa")

    def test_fechado_o_sobrou_ao_lado_do_nome(self):
        self.abrir(base(bancos=BANCOS, investimentos=INVS, lancamentos=LANC))
        self.assertFalse(self.visivel("#app .cx-card .cx-rv"), "aberto, o Sobrou só embaixo")
        self.clicar("#app .cx-card > .rot")
        self.assertEqual(self.texto("#app .cx-card .cx-rv"), "R$ 3.800")
        self.assertFalse(self.visivel("#app .cx-card .cxv"))
        self.clicar("#app .cx-card > .rot")
        self.assertTrue(self.visivel("#app .cx-card .cxv"))

    def test_sobrou_negativo_em_vermelho(self):
        lanc = LANC + [{"id": "l-tv", "tipo": "despesa", "descricao": "Televisão", "valor": 6000, "data": "2026-11-01", "pago": True, "conta": "k-verde", "categoria": "c-casa"}]
        self.abrir(base(bancos=BANCOS, investimentos=INVS, lancamentos=lanc))
        self.assertEqual(self.linhas()[2][:2], ["Faltou", "R$ 2.200"])
        self.assertTrue(self.js("document.querySelector('#app .cx-card').classList.contains('falta')"))
        self.assertTrue(self.pg.evaluate(COR, ["#app .cxv-l.sob .cxv-v", "--danger"]))
        self.assertTrue(self.pg.evaluate(COR, ["#app .cx-card .rot-ic", "--danger"]), "o ícone do título também")

    def test_numero_grande_cabe_em_320(self):
        lanc = [dict(LANC[0], valor=987654), dict(LANC[1], valor=123456)]
        self.abrir(base(bancos=BANCOS, investimentos=INVS, lancamentos=lanc))
        self.addCleanup(lambda: self.pg.set_viewport_size({"width": 390, "height": 844}))
        for w in (390, 320):
            self.pg.set_viewport_size({"width": w, "height": 800})
            self.js("(T.ajustarTextos(), true)")
            self.assertFalse(self.pg.evaluate("document.documentElement.scrollWidth > innerWidth"), w)
            self.assertEqual(self.js("[...document.querySelectorAll('#app .cxv-v')].filter(b => b.scrollWidth > b.clientWidth + 1).map(b => b.textContent)"), [],
                             f"nenhum número cortado em {w} px")


class TestProcurarDoAgora(TelaMais):
    def caixa(self, sel):
        r = self.js("(e => { const b = e.getBoundingClientRect(); return [b.left, b.top, b.right, b.bottom]; })(document.querySelector(a))", sel)
        return dict(zip(("l", "t", "r", "b"), r))

    def test_em_cima_do_resumo_com_o_abrir_tudo_a_direita(self):
        self.abrir(base(bancos=BANCOS, investimentos=INVS, lancamentos=LANC))
        self.assertEqual(self.conta("#app .agora-dobrar"), 0, "saiu a linha fina solta do alto")
        q = self.js("(e => [e.type, e.placeholder, e.getAttribute('aria-label'), e.closest('.busca-linha').lastElementChild.className])(document.querySelector('#ini-q'))")
        self.assertEqual(q, ["search", "Procurar", "Procurar nos lançamentos e nos investimentos", "dobrar-tudo"])
        self.assertEqual(self.texto("#app .ini-busca-linha .dobrar-tudo"), "Fechar tudo")
        self.assertEqual(self.conta("#app .dobrar-tudo"), 1, "um só no Agora")
        p, b, r = self.caixa("#app .placar"), self.caixa("#ini-q"), self.caixa("#ini-resumo")
        self.assertLess(p["b"], b["t"], "no celular, depois do placar")
        self.assertLess(b["b"], r["t"], "em cima do Resumo")
        self.assertGreater(self.caixa("#app .ini-busca-linha .dobrar-tudo")["l"], b["r"], "o Abrir tudo à direita")
        # o mesmo visual do Procurar do Caixa
        estilo = "(e => { const s = getComputedStyle(e); return [s.backgroundColor, s.borderRadius, Math.round(e.offsetHeight)]; })(document.querySelector(a))"
        agora = self.js(estilo, "#app .ini-busca")
        self.ir("caixa")
        self.assertEqual(self.js(estilo, "#app .cx-busca"), agora)
        # o Fechar tudo fecha também o Resumo e os cartões de baixo
        self.ir("inicio")
        self.clicar("#app .ini-busca-linha .dobrar-tudo")
        self.assertEqual(self.js("[...document.querySelectorAll('#app .card > .rot')].filter(r => !r.parentElement.classList.contains('fechada')).length"), 0)
        self.assertEqual(self.texto("#app .ini-busca-linha .dobrar-tudo"), "Abrir tudo")
        self.clicar("#app .ini-busca-linha .dobrar-tudo")

    def test_no_computador_numa_linha_em_cima(self):
        self.pg.set_viewport_size({"width": 1280, "height": 900})
        self.addCleanup(lambda: self.pg.set_viewport_size({"width": 390, "height": 844}))
        self.abrir(base(bancos=BANCOS, investimentos=INVS, lancamentos=LANC))
        p, b, r, d = self.caixa("#app .placar"), self.caixa("#app .ini-busca-linha"), self.caixa("#ini-resumo"), self.caixa("#app .ini-busca-linha .dobrar-tudo")
        # 1.192.0 (a revisão final, FA-V07): o Procurar e o Abrir tudo numa linha inteira, ainda em cima do Resumo (1.177.0); embaixo
        # dela, o placar e o Resumo lado a lado, com a mesma altura (antes, o placar ficava solto no meio de um vazio)
        self.assertLess(b["b"], r["t"], "em cima do Resumo")
        self.assertAlmostEqual(b["l"], p["l"], delta=1, msg="a linha começa no placar")
        self.assertAlmostEqual(d["r"], r["r"], delta=1, msg="o Abrir tudo na beira direita do Resumo")
        self.assertGreater(r["l"], p["r"], "o Resumo à direita do placar")
        self.assertAlmostEqual(p["t"], r["t"], delta=1, msg="o placar na altura do Resumo")
        self.assertAlmostEqual(p["b"], r["b"], delta=1, msg="o placar na altura do Resumo")
        # sem investimentos (o placar é o caixa), o Procurar em cima do placar também, os dois na largura toda
        self.abrir(base(bancos=BANCOS, lancamentos=LANC))
        self.assertEqual(self.js("document.querySelector('#ini-q').getAttribute('aria-label')"), "Procurar nos lançamentos")
        b, p, d = self.caixa("#app .ini-busca-linha"), self.caixa("#app .placar"), self.caixa("#app .ini-busca-linha .dobrar-tudo")
        self.assertLess(b["b"], p["t"])
        self.assertAlmostEqual(b["l"], p["l"], delta=1)
        self.assertAlmostEqual(d["r"], p["r"], delta=1)

    def test_acha_lancamentos_e_investimentos(self):
        self.abrir(base(bancos=BANCOS, investimentos=INVS, lancamentos=LANC))
        self.digitar("#ini-q", "alug")
        self.assertEqual(self.js("document.activeElement.id"), "ini-q", "o cursor fica no campo")
        self.assertEqual(self.textos("#app #ini-achados-lanc .lanc-t b"), ["Aluguel"])
        self.assertEqual(self.texto("#ini-achados-lanc > .rot"), "Lançamentos\n1")
        self.assertEqual(self.conta("#ini-resumo"), 0, "os achados no lugar do Resumo e dos cartões")
        self.assertEqual(self.conta("#app .cx-card, #app .ordem-fim"), 0)
        self.assertEqual(self.conta("#app .placar"), 1, "o placar fica")
        # um toque abre o lançamento
        self.clicar("#ini-achados-lanc .lanc")
        self.assertEqual(self.folha(), "Despesa")
        self.assertEqual(self.js("document.querySelector('#lf-desc').value"), "Aluguel")
        self.voltar()
        # o nome do banco acha os investimentos e os lançamentos da conta dele
        self.digitar("#ini-q", "banco verde")
        self.assertEqual(self.textos("#ini-achados-lanc .lanc-t b"), ["Salário", "Aluguel"], "no mesmo dia, como no Caixa")
        self.assertEqual(self.textos("#ini-achados-inv .inv-nome"), ["Tesouro Verde", "Poupança da Carla"], "o maior primeiro")
        # nada com isso
        self.digitar("#ini-q", "zzz")
        self.assertIn("Nada com esse nome. Tente outra palavra.", self.texto("#app .ini-nada"))
        # o X limpa e devolve o Agora; o Esc também (1.192.0: e o Limpar de baixo)
        self.assertEqual(self.conta('#app [data-a="ini-busca-limpar"]'), 2)
        self.clicar('#app .ini-busca [data-a="ini-busca-limpar"]')
        self.assertEqual(self.js("[document.querySelector('#ini-q').value, document.activeElement.id]"), ["", "ini-q"])
        self.assertEqual(self.conta('#app [data-a="ini-busca-limpar"]'), 0, "o X só com algo escrito")
        self.assertEqual(self.conta("#ini-resumo"), 1)
        self.digitar("#ini-q", "luz")
        self.pg.keyboard.press("Escape")
        self.esperar()
        self.assertEqual(self.conta("#ini-resumo"), 1)
        self.assertEqual(self.js("T.S.ui.agoraBusca"), "")

    def test_outros_anos_com_o_ano_e_os_30_mais_novos(self):
        mercado = [{"id": f"m{i}", "tipo": "despesa", "descricao": "Mercado", "valor": 100 + i, "data": f"{2025 + (i >= 20)}-{1 + i % 10:02d}-1{i % 10}",
                    "pago": True, "conta": "k-verde", "categoria": "c-mercado"} for i in range(35)]
        self.abrir(base(bancos=BANCOS, lancamentos=mercado))
        self.digitar("#ini-q", "mercado")
        self.assertEqual(self.conta("#ini-achados-lanc .lanc"), 30)
        self.assertEqual(self.texto("#app .ini-mais"), "Os 30 mais recentes de 35.")
        datas = [t.split(" · ")[0] for t in self.textos("#ini-achados-lanc .lanc-t span")]
        self.assertEqual(datas[0], "19/10", "deste ano, só o dia e o mês; o mais novo primeiro")
        self.assertIn("19/10/2025", datas, "de outro ano, com o ano")


class TestOrdemDoAgora(_Ordem):
    def agora(self, d=None, **ajustes):
        d = d or base(bancos=BANCOS, investimentos=INVS, lancamentos=LANC)
        d["ajustes"].update(ajustes)
        self.abrir(d)

    def cartoes(self):
        return self.js("[...document.querySelectorAll('#app .ini-c')].map(c => c.dataset.agora)")

    def test_os_mesmos_cartoes_no_calc(self):
        self.agora()
        self.assertEqual(self.js("T.AGORA_IDS"), list(calc.AGORA_CARTOES))
        for aj in ({}, {"agora_ordem": ["avisos", "x", "avisos", "fim"], "agora_ocultos": ["caixa", "y"]}, {"agora_ordem": "fim", "agora_ocultos": None}):
            self.assertEqual(self.js("T.graficosAMostrar({graficos_ordem: a.agora_ordem, graficos_ocultos: a.agora_ocultos}, T.AGORA_IDS)", aj),
                             calc.graficos_a_mostrar({"graficos_ordem": aj.get("agora_ordem"), "graficos_ocultos": aj.get("agora_ocultos")}, calc.AGORA_CARTOES), aj)

    def test_o_botao_no_fim_do_agora_e_a_janela(self):
        self.agora()
        self.assertEqual(self.cartoes(), ["fim", "caixa", "avisos"], "a ordem de sempre (sem as Horas e sem dica hoje)")
        self.assertTrue(self.js("document.querySelector('#app').lastElementChild.matches('button.ordem-fim')"), "o último do Agora")
        self.assertEqual(self.texto("#app .ordem-fim"), "Ordem dos cartões")
        self.ordem()
        self.assertEqual(self.texto("#folhas .ord-nota"), "A ordem do Agora e quais cartões aparecem, para todos da casa.")
        self.assertEqual(self.linhas(), ["fim", "caixa", "dicas", "avisos"], "as Dicas, ligadas, aparecem na janela mesmo sem dica hoje")
        self.assertEqual(self.textos("#folhas .ord-nome"), ["Fim do mês", "Caixa do mês", "Dicas de economia", "Avisos"])
        self.assertEqual(self.voltar_ordem()[:2], [True, "Voltar à ordem de sempre"])

    def test_esconder_arrastar_e_voltar_a_ordem_de_sempre(self):
        self.agora()
        self.ordem()
        self.clicar('#folhas .ord-linha[data-cartao="caixa"] .sw')
        self.assertEqual(self.cartoes(), ["fim", "avisos"])
        self.assertEqual(self.conta("#app .cx-card"), 0)
        self.assertEqual(self.dados()["ajustes"]["agora_ocultos"], ["caixa"])
        self.assertTrue(self.js("document.querySelector('#folhas .ord-linha[data-cartao=\"caixa\"]').classList.contains('off')"), "apagado na janela")
        self.arrastar("avisos", "fim")  # para cima
        self.assertEqual(self.linhas(), ["avisos", "fim", "caixa", "dicas"])
        self.assertEqual(self.cartoes(), ["avisos", "fim"])
        self.assertEqual(self.dados()["ajustes"]["agora_ordem"], ["horas", "avisos", "fim", "caixa", "dicas"])
        self.assertEqual(self.dados()["ajustes"]["graficos_ordem"], [], "a dos Gráficos não muda")
        # o alto não muda de lugar
        topo = self.js("[...document.querySelectorAll('#app .placar, #ini-q, #ini-resumo, #app .ini-c')].map(e => e.id || e.dataset.agora || 'placar')")
        self.assertEqual(topo, ["placar", "ini-q", "ini-resumo", "avisos", "fim"])
        # o Voltar à ordem de sempre volta só a ordem
        self.assertFalse(self.voltar_ordem()[0])
        self.clicar("#folhas .ord-voltar")
        self.assertEqual(self.linhas(), ["fim", "caixa", "dicas", "avisos"])
        self.assertEqual(self.cartoes(), ["fim", "avisos"], "o Caixa continua escondido")
        self.assertEqual((self.dados()["ajustes"]["agora_ordem"], self.dados()["ajustes"]["agora_ocultos"]), ([], ["caixa"]))
        self.assertTrue(self.voltar_ordem()[0])
        self.clicar('#folhas .ord-linha[data-cartao="caixa"] .sw')
        self.assertEqual(self.cartoes(), ["fim", "caixa", "avisos"])

    def test_a_ordem_guardada_vale_ao_abrir(self):
        self.agora(agora_ordem=["avisos", "caixa"], agora_ocultos=["fim"])
        self.assertEqual(self.cartoes(), ["avisos", "caixa"])
        # todos escondidos: a frase e o botão para voltar
        self.agora(agora_ocultos=list(calc.AGORA_CARTOES))
        self.assertEqual(self.cartoes(), [])
        self.assertEqual(self.texto("#app .vazio"), "Todos os cartões estão escondidos. Mostre algum em Ordem dos cartões.")
        self.assertEqual(self.conta("#app .ordem-fim"), 1)


class TestOrdemDoAgoraNoComputador(TestOrdemDoAgora):
    LARGURA, ALTURA = 1280, 900

    def lugares(self):
        """{cartão: [esquerda, topo, largura]} dos cartões de baixo."""
        return self.js("Object.fromEntries([...document.querySelectorAll('#app .ini-c')].map(c => { const r = c.getBoundingClientRect(); return [c.dataset.agora, [Math.round(r.left), Math.round(r.top), Math.round(r.width)]]; }))")

    def test_a_grade_em_linhas_de_dois(self):
        self.agora()
        g = self.lugares()
        self.assertEqual(g["fim"][1], g["caixa"][1], "o Fim do mês e o Caixa lado a lado")
        self.assertLess(g["fim"][0], g["caixa"][0])
        alturas = self.js("['fim', 'caixa'].map(k => Math.round(document.querySelector(`[data-agora=${k}] > .card`).getBoundingClientRect().height))")
        self.assertEqual(alturas[0], alturas[1], "os dois com a altura do maior")
        self.assertGreater(g["avisos"][1], g["fim"][1], "os Avisos embaixo")
        self.assertAlmostEqual(g["avisos"][2], g["fim"][2] * 2 + 18, delta=2, msg="os Avisos na largura toda (18 px entre as colunas)")
        # os Avisos primeiro: na largura toda em cima, e os outros dois lado a lado embaixo
        self.agora(agora_ordem=["avisos"])
        g = self.lugares()
        self.assertLess(g["avisos"][1], g["fim"][1])
        self.assertEqual(g["fim"][1], g["caixa"][1])
        # sozinho numa linha (o Caixa entre os Avisos), na largura toda
        self.agora(agora_ordem=["fim", "avisos", "caixa"])
        g = self.lugares()
        self.assertEqual(g["fim"][2], g["avisos"][2])
        self.assertEqual(g["caixa"][2], g["avisos"][2])
        self.assertFalse(self.js("document.documentElement.scrollWidth > innerWidth"))


if __name__ == "__main__":
    unittest.main()
