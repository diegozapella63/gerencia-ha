"""A tela do GerencIA nas áreas Início, Mais e navegação, testada num Chromium de verdade (sem servidor).

Confere o que a pessoa vê e faz: boas-vindas e exemplo, os cards e avisos do Início com os números batendo com os
dados, Mais (o menu e as telas: bancos, categorias, fixos, Configurações, Sobre), dicas de economia, abas e o que fica guardado,
barra lateral no computador, o Voltar do celular com janelas umas sobre as outras, conflito ao salvar, avisos e
números longos. Os cálculos puros ficam em tests/test_tela.py; a base e os ajudantes, em tests/tela_base.py.
Para andar rápido, as animações do CSS ficam desligadas nestes testes (o comportamento é o mesmo).

Um teste marcado com @unittest.expectedFailure mostra um defeito achado (comentário "BUG"): quando for corrigido,
ele passa a "unexpected success" e o marcador sai.

Dados sempre inventados (Ana, Beto, Carla, Banco Azul, Banco Verde): nunca nomes, bancos ou valores reais.
"""
import json
import os
import re
import subprocess
import sys
import tempfile
import unittest

from tests.base import RAIZ, pasta_temp
from tests.tela_base import Tela, base, espacos, BANCOS


def brl0(v):
    """Como o app mostra um valor sem centavos (R$ 1.234)."""
    return "R$ " + f"{int(v + 0.5):,}".replace(",", ".")


def rende_mes(v, r):
    """O rendimento de um mês de quem rende r ao ano."""
    return max(0.0, v * ((1 + r) ** (1 / 12) - 1))


# ---------------------------------------------------------------------------------------------------------------
# dados de exemplo (inventados)

# o caixa de novembro: entrou 5.000 e saiu 1.200; a luz de outubro atrasou, a internet vence em 3 dias e a academia em 6
LANC = [
    {"id": "l-sal", "tipo": "receita", "descricao": "Salário", "valor": 5000, "data": "2026-11-01", "pago": True, "conta": "k-verde", "categoria": "c-salario"},
    {"id": "l-alug", "tipo": "despesa", "descricao": "Aluguel", "valor": 1200, "data": "2026-11-01", "pago": True, "conta": "k-verde", "categoria": "c-moradia"},
    {"id": "l-luz", "tipo": "despesa", "descricao": "Luz", "valor": 150, "data": "2026-10-30", "pago": False, "categoria": "c-contas"},
    {"id": "l-net", "tipo": "despesa", "descricao": "Internet", "valor": 100, "data": "2026-11-05", "pago": False, "categoria": "c-contas"},
    {"id": "l-acad", "tipo": "despesa", "descricao": "Academia", "valor": 90, "data": "2026-11-08", "pago": False, "categoria": "c-saude"},
]

# valores de hoje (02/11/2026): o valor de hoje é o próprio valor
INV_CDB = {"id": "i-cdb", "nome": "CDB Azul", "banco": "b-azul", "tipo": "cdb", "valor": 10000, "data_valor": "2026-11-02", "indexador": "cdi_pct",
           "taxa": 100, "liquidez": "vencimento", "vencimento": "2027-11-03", "titular": "meu"}
INV_TES = {"id": "i-tes", "nome": "Tesouro Verde", "banco": "b-verde", "tipo": "tesouro", "valor": 4000, "data_valor": "2026-11-02", "indexador": "selic_mais",
           "taxa": 0, "liquidez": "diaria", "titular": "meu"}
INV_CARLA = {"id": "i-carla", "nome": "Poupança da Carla", "banco": "b-verde", "tipo": "poupanca", "valor": 2500, "data_valor": "2026-11-02",
             "indexador": "poupanca", "taxa": 0, "liquidez": "diaria", "titular": "terceiros", "terceiro": "Carla"}
INVS = [INV_CDB, INV_TES, INV_CARLA]
RENDE_MEU = rende_mes(10000, 0.1365) + rende_mes(4000, 0.1375)  # CDI 13,65% e Selic 13,75% (índices da base)

# bens do InventarIA como o servidor entrega (/api/bens), inventados
BENS = {"ok": True, "hoje": 30000, "registrado": 36000, "perde_ano": 4200, "n": 12, "versao": "1.18.0",
        "categorias": [{"id": "eletronicos", "nome": "Eletrônicos", "taxa": 20, "registrado": 16000, "hoje": 12000, "n": 5},
                       {"id": "moveis", "nome": "Móveis", "taxa": 10, "registrado": 20000, "hoje": 18000, "n": 7}],
        "comodos": [{"id": "sala", "nome": "Sala", "hoje": 20000, "n": 8}, {"id": "quarto", "nome": "Quarto", "hoje": 10000, "n": 4}]}

# fixos: salário, aluguel, internet no cartão, IPTU uma vez por ano e uma academia que parou em outubro
FIXOS = [
    {"id": "r-sal", "tipo": "receita", "descricao": "Salário", "valor": 5000, "dia": 5, "inicio": "2026-01", "conta": "k-verde", "categoria": "c-salario"},
    {"id": "r-alug", "tipo": "despesa", "descricao": "Aluguel", "valor": 1200, "dia": 10, "inicio": "2026-01", "conta": "k-verde", "categoria": "c-moradia"},
    {"id": "r-net", "tipo": "despesa", "descricao": "Internet", "valor": 100, "dia": 15, "inicio": "2026-01", "conta": "k-ana", "cartao": True, "categoria": "c-contas"},
    {"id": "r-iptu", "tipo": "despesa", "descricao": "IPTU", "valor": 800, "dia": 1, "inicio": "2026-02", "freq": "anual", "categoria": "c-impostos"},
    {"id": "r-acad", "tipo": "despesa", "descricao": "Academia", "valor": 90, "dia": 3, "inicio": "2025-01", "fim": "2026-10", "categoria": "c-saude"},
]

# uma assinatura com plano anual mais barato e a dica como o servidor entrega (/api/dicas), com o preço já conferido
SPOTIFY = {"id": "r-spot", "tipo": "despesa", "descricao": "Spotify", "valor": 23.9, "dia": 22, "inicio": "2026-01", "conta": "k-ana", "cartao": True,
           "categoria": "c-assinaturas"}
_ASS = {"chave": "r:r-spot", "rid": "r-spot", "origem": "fixo", "servico": "spotify", "nome": "Spotify", "descricao": "Spotify", "valor": 23.9, "freq_anual": False,
        "conta": "k-ana", "cartao": True, "categoria": "c-assinaturas", "dia": 22, "fonte": "https://www.spotify.com/br-pt/premium/", "dominio": "spotify.com",
        "conferido": "2026-10-18", "status": "ok", "texto": "Dá para economizar no plano anual.", "plano": "Premium Individual", "moeda": "BRL",
        "mensal": 23.9, "anual": 239, "pct": 16.7, "economia_ano": 47.8, "preco_anual": 239, "estimado": False}
DICA_SPOTIFY = "anual:r:r-spot"
DICAS = {"dicas": [dict(_ASS, id=DICA_SPOTIFY)], "assinaturas": [_ASS], "conferindo": False,
         "catalogo": ["Nabu Casa", "Claude", "Spotify", "Microsoft 365", "Deezer"], "dolar": None}

# restaurantes: outubro bem acima da média de julho a setembro
RESTAURANTES = [{"id": f"rest{m}", "tipo": "despesa", "descricao": "Restaurante", "valor": v, "data": f"2026-{m:02d}-15", "pago": True, "categoria": "c-restaurantes"}
                for m, v in ((7, 400), (8, 450), (9, 500), (10, 900))]

SEM_ANIMACAO = "*, *::before, *::after { transition: none !important; animation: none !important; }"


# ---------------------------------------------------------------------------------------------------------------
class TelaMais(Tela):
    """A base da tela com ajudantes a mais e sem animações."""

    @classmethod
    def setUpClass(cls):
        super().setUpClass()
        cls.pg.add_style_tag(content=SEM_ANIMACAO)
        cls.pg.set_default_timeout(5000)  # um clique que não acha o botão falha logo, sem esperar 30 s

    def abrir(self, d=None, ui=None, bens=None, promos=None):
        # um pedido de dicas (ou das promoções) agendado por um teste anterior não entra no meio deste
        self.js("(clearTimeout(T.dicasAgenda), clearTimeout(T.dicasTimer), clearTimeout(T.promosTimer), true)")
        super().abrir(d, ui, bens, promos)

    def esperar_aviso(self, parte, ms=3000):
        """Espera o aviso (toast) com este texto e devolve o texto inteiro."""
        self.pg.wait_for_function("t => { const e = document.getElementById('toast'); return e.classList.contains('on') && e.textContent.includes(t); }",
                                  arg=parte, timeout=ms)
        return self.aviso()

    def guardado(self):
        """O que a tela guardou no aparelho (localStorage): abas, filtros e modos."""
        return self.js("JSON.parse(localStorage.getItem('gerencia.ui') || '{}')")

    def trocar_api(self, nome, corpo_js):
        """Troca uma função da api por uma falsa (JavaScript) até o fim do teste."""
        self.js("(window.__api0 = window.__api0 || {}, (a[0] in window.__api0) || (window.__api0[a[0]] = T.api[a[0]]), "
                "T.api[a[0]] = new Function('return (' + a[1] + ')')(), true)", [nome, corpo_js])
        self.addCleanup(lambda: self.js("(T.api[a] = window.__api0[a], delete window.__api0[a], true)", nome))

    def pares(self, sel):
        """[rótulo, valor] de cada coluna (span + b), pelo texto de verdade (sem as maiúsculas do CSS)."""
        return self.js("[...document.querySelectorAll(a)].map(d => [d.querySelector('span').textContent.trim(), d.querySelector('b').textContent.trim()])", sel)

    def linha(self, sel, contem):
        """O texto do primeiro elemento que contém este texto (como aparece, com os espaços juntados), ou None."""
        return self.js("(e => e ? e.innerText.replace(/\\s+/g, ' ').trim() : null)([...document.querySelectorAll(a[0])].find(e => e.innerText.includes(a[1])))",
                       [sel, contem])

    def rotulo_placar(self):
        return self.js("document.querySelector('.placar-num').getAttribute('aria-label')")

    def visivel(self, sel):
        return self.pg.locator(sel).first.is_visible() if self.conta(sel) else False

    def cortados(self, sel):
        """[(texto, scrollWidth, clientWidth)] dos elementos cujo conteúdo não cabe (número cortado)."""
        return self.js("[...document.querySelectorAll(a)].filter(e => e.scrollWidth > e.clientWidth + 1).map(e => [e.textContent, e.scrollWidth, e.clientWidth])", sel)


# ---------------------------------------------------------------------------------------------------------------
class TestBoasVindasEExemplo(TelaMais):
    def test_sem_dados_mostra_boas_vindas_com_os_caminhos_para_comecar(self):
        self.abrir(base())
        self.assertIn("Vamos começar", self.tela())
        botoes = [t.strip() for t in self.textos(".comeco button")]
        self.assertEqual(botoes, ["Cadastrar salário e gastos fixos", "Cadastrar investimento", "Ler fatura ou print com IA", "Importar backup", "Ver com dados de exemplo"])
        self.assertEqual(self.conta(".placar-cols"), 0, "sem números ainda")
        # 1.195.0 (o começo igual nos 8 apps): num cartão, com uma frase, e ele não dobra
        self.assertEqual([self.conta(".card.comeco .maislead, .card.comeco p"), self.conta(".card.comeco.dobra")], [1, 0])

    def test_boas_vindas_sem_o_botao_de_ia_com_a_ia_desligada(self):
        self.abrir(base(ajustes={"ia": False}))
        self.assertFalse(self.visivel('.comeco [data-a="ia"]'), "Ler fatura ou print com IA some com a IA desligada")
        self.assertTrue(self.visivel('.comeco [data-a="novo-inv"]'))

    def test_ver_com_dados_de_exemplo_carrega_e_avisa_que_e_exemplo(self):
        self.abrir(base())
        self.clicar('[data-a="carregar-exemplo"]')
        self.assertEqual(self.esperar_aviso("Exemplo"), "Exemplo carregado")
        d = self.dados()
        self.assertTrue(d["exemplo"])
        self.assertTrue(d["investimentos"] and d["lancamentos"] and d["recorrencias"] and d["bancos"], "investimentos, caixa e bancos de exemplo")
        self.assertIn("Patrimônio", self.js("document.querySelector('.placar-cab').textContent"))
        self.assertIn("Estes valores são de demonstração", self.texto(".exemplo"))
        self.assertTrue(self.visivel('.exemplo [data-a="apagar-exemplo"]'))

    def test_apagar_exemplo_pede_confirmacao_e_volta_ao_comeco(self):
        self.abrir(base())
        self.clicar('[data-a="carregar-exemplo"]')
        self.clicar('[data-a="apagar-exemplo"]')
        self.assertEqual(self.folha(), "Apagar exemplo?")
        self.clicar('.folha-pe [data-a="confirmar"]')
        d = self.dados()
        self.assertEqual((d["exemplo"], d["bancos"], d["investimentos"], d["lancamentos"], d["recorrencias"]), (False, [], [], [], []))
        self.assertEqual(self.esperar_aviso("Exemplo apagado"), "Exemplo apagado")
        self.assertIn("Vamos começar", self.tela())
        self.assertEqual(self.conta(".exemplo"), 0, "sem o aviso de exemplo")

    def test_cancelar_apagar_exemplo_mantem_os_dados(self):
        self.abrir(base())
        self.clicar('[data-a="carregar-exemplo"]')
        n = len(self.dados()["investimentos"])
        self.clicar('[data-a="apagar-exemplo"]')
        self.clicar('.folha-pe [data-a="fechar"]')
        self.assertIsNone(self.folha())
        self.assertEqual(len(self.dados()["investimentos"]), n)
        self.assertTrue(self.dados()["exemplo"])


# ---------------------------------------------------------------------------------------------------------------
class TestInicio(TelaMais):
    def test_so_com_caixa_o_placar_mostra_o_saldo_e_o_mes(self):
        self.abrir(base(bancos=BANCOS, lancamentos=LANC))
        self.assertEqual(self.rotulo_placar(), "Saldo em caixa de R$ 3.800")
        self.assertEqual(self.pares(".placar-cols > div"), [["Entrou", "R$ 5.000"], ["Saiu", "R$ 1.200"], ["Sobrou", "R$ 3.800"]])

    def test_1_98_gasto_previsto_no_mes(self):
        """1.98.0: no cartão do Caixa do Agora, a previsão de gastos do mês (a conta vem do servidor) contra a média."""
        inv = {"id": "i1", "nome": "CDB Azul", "banco": BANCOS[0]["id"], "tipo": "cdb", "valor": 1000, "data_valor": "2026-11-02", "indexador": "cdi_pct", "taxa": 100, "liquidez": "diaria"}
        self.abrir(base(bancos=BANCOS, lancamentos=LANC, investimentos=[inv]))
        self.assertEqual(self.conta("#cx-previsao"), 0, "na prévia e sem a conta do servidor, sem a linha")
        self.js("(T.S.previsaoRev = T.S.d.rev, T.S.previsao = a, T.render())", {"mes": "2026-11", "previsto": 2300.4, "media": 2000})
        self.assertEqual(self.texto("#cx-previsao"), "Gasto previsto no mês R$ 2.300 · 15% acima da média")
        self.js("(T.S.previsao = a, T.render())", {"mes": "2026-11", "previsto": 900, "media": 0})
        self.assertEqual(self.texto("#cx-previsao"), "Gasto previsto no mês R$ 900")
        self.js("(T.S.previsao = a, T.render())", {"mes": "2026-11", "previsto": 900, "media": 1000})
        self.assertEqual(self.texto("#cx-previsao"), "Gasto previsto no mês R$ 900 · 10% abaixo da média")
        self.assertFalse(self.pg.evaluate("document.documentElement.scrollWidth > innerWidth"))
        # 1.157.0 (o dono: "espaçamento desnecessário ali no gasto previsto e saldo hoje… em telas grandes ele cabe um do lado do
        # outro"): no celular, a previsão colada no Saldo hoje; no computador, na mesma linha, o saldo à direita
        caixas = '[...document.querySelectorAll(".cx-card-pes > *")].map(e => { const r = e.getBoundingClientRect(); return [r.top, r.bottom, r.left, r.right]; })'
        (p, s) = self.pg.evaluate(caixas)
        self.assertLess(p[1] - p[0], 40, "a previsão sem os 50 px")
        self.assertAlmostEqual(s[0], p[1], delta=1)
        self.pg.set_viewport_size({"width": 1280, "height": 900})
        self.addCleanup(lambda: self.pg.set_viewport_size({"width": 390, "height": 844}))
        self.pg.wait_for_timeout(150)
        # 1.177.0: com o Fim do mês ao lado (meia largura), uma embaixo da outra, coladas; sozinho na linha, lado a lado
        (p, s) = self.pg.evaluate(caixas)
        self.assertAlmostEqual(s[0], p[1], delta=1)
        self.js("(T.S.d.ajustes.agora_ocultos = ['fim'], T.render(), true)")
        self.pg.wait_for_timeout(150)
        (p, s) = self.pg.evaluate(caixas)
        self.assertAlmostEqual((p[0] + p[1]) / 2, (s[0] + s[1]) / 2, delta=1, msg="na mesma linha")
        self.assertLess(p[3], s[3])
        fim = self.pg.evaluate('(() => { const b = document.querySelector(".cx-saldo-pe"), r = b.getBoundingClientRect(), t = b.querySelector("span").getBoundingClientRect(); return [r.right - t.right, t.left - r.left]; })()')
        self.assertLess(fim[0], fim[1], "o Saldo hoje à direita")

    def test_rende_por_mes_e_em_1_ano_abrem_a_evolucao(self):
        inv = {"id": "i1", "nome": "CDB Azul", "banco": BANCOS[0]["id"], "tipo": "cdb", "valor": 10000, "data_valor": "2026-11-02", "indexador": "cdi_pct", "taxa": 100, "liquidez": "diaria"}
        self.abrir(base(bancos=BANCOS, investimentos=[inv]), ui={"tab": "investimentos"})
        self.clicar('#inv-evolucao > .rot')  # a Evolução fechada
        self.ir("inicio")
        linhas = self.textos('#app [data-a="inv-modo"][data-v="evolucao"]')
        self.assertEqual([l.split("\n")[0] for l in linhas], ["Rende por mês", "Seu dinheiro em 1 ano"])
        self.clicar('#app [data-a="inv-modo"][data-v="evolucao"]')
        self.assertEqual(self.js("T.S.ui.tab"), "investimentos")
        self.assertFalse(self.js("document.getElementById('inv-evolucao').classList.contains('fechada')"), "1.127.0: leva à seção Evolução, aberta")
        self.clicar('#inv-evolucao > .rot')  # fechada de novo, como estava

    def test_aviso_de_conta_atrasada_com_o_valor(self):
        self.abrir(base(bancos=BANCOS, lancamentos=LANC))
        self.assertEqual(self.linha("#app .op", "atrasada"), "Uma conta atrasada Luz R$ 150")

    def test_aviso_do_que_vence_em_ate_5_dias(self):
        self.abrir(base(bancos=BANCOS, lancamentos=LANC))
        self.assertEqual(self.linha("#app .op", "próximos 5 dias"), "Vence nos próximos 5 dias Internet R$ 100",
                         "a internet vence em 3 dias; a academia, em 6, fica de fora")

    def test_compras_atrasadas_no_cartao_viram_um_aviso_so_da_fatura(self):
        lanc = [{"id": "c1", "tipo": "despesa", "descricao": "Farmácia", "valor": 120, "data": "2026-10-01", "conta": "k-ana", "cartao": True, "pago": False},
                {"id": "c2", "tipo": "despesa", "descricao": "Mercado", "valor": 180, "data": "2026-10-03", "conta": "k-ana", "cartao": True, "pago": False}]
        self.abrir(base(bancos=BANCOS, lancamentos=lanc))
        self.assertEqual(self.linha("#app .op", "atrasada"), "Uma conta atrasada Fatura Banco Azul · Ana R$ 300", "a fatura de 12/10 com as duas compras")

    def test_tocar_no_aviso_de_atrasada_abre_o_caixa_no_a_pagar(self):
        self.abrir(base(bancos=BANCOS, lancamentos=LANC))
        self.pg.locator("#app .op", has_text="atrasada").first.click()
        self.esperar()
        u = self.js("T.S.ui")
        self.assertEqual((u["tab"], u["cxModo"], u["cxFiltro"], u["cxMes"]), ("caixa", "lista", "pendentes", None))

    def test_patrimonio_e_so_o_seu_sem_o_dinheiro_de_terceiros(self):
        self.abrir(base(bancos=BANCOS, investimentos=INVS))
        self.assertEqual(self.rotulo_placar(), "Patrimônio de R$ 14.000", "10.000 + 4.000; os 2.500 da Carla ficam de fora")
        self.assertEqual(self.pares(".placar-cols > div"), [["Investimentos", "2"], ["Bancos", "2"], ["Por mês", "+" + brl0(RENDE_MEU)]])

    # (até a 1.46.1, o Início tinha o cartão Dinheiro de terceiros; o dono pediu para tirar: fica no Invest, filtro Terceiros)
    def test_dinheiro_de_terceiros_fora_do_inicio(self):
        self.abrir(base(bancos=BANCOS, investimentos=INVS))
        self.assertNotIn("Dinheiro de terceiros", self.texto("#app"))
        self.assertEqual(self.conta('#app [data-a="pessoa"]'), 0)

    def test_1_69_rende_por_mes_so_o_seu(self):
        # antes, sem nada seu, a linha virava "Rende por mês, de terceiros"; o dono pediu só o seu
        so_terceiros = [dict(i, titular="terceiros", terceiro="Carla") for i in INVS]
        self.abrir(base(bancos=BANCOS, investimentos=so_terceiros))
        self.assertIsNone(self.linha(".hl-row", "Rende por mês"), "sem nada seu, sem a linha")
        self.abrir(base(bancos=BANCOS, investimentos=INVS))
        self.assertEqual(self.textos('.hl-row .hl-k')[0], "Rende por mês", "com o seu, só o seu")

    def test_destaques_batem_com_os_investimentos(self):
        self.abrir(base(bancos=BANCOS, investimentos=INVS))
        self.assertIn(brl0(RENDE_MEU), self.linha(".hl-row", "Rende por mês"))
        self.assertEqual(self.linha(".hl-row", "Melhor rendimento"), "Melhor rendimento Tesouro Verde 13,75% Selic")
        self.assertEqual(self.linha(".hl-row", "Maior banco"), "Maior banco Banco Azul 61% R$ 10.000", "10.000 de 16.500")
        self.assertEqual(self.linha(".hl-row", "Vence primeiro"), "Vence primeiro CDB Azul 03/11/2027 R$ 10.000", "a mais de 90 dias: mostra a data")

    def test_card_do_caixa_do_mes_com_saldo_de_hoje_e_do_fim_do_mes(self):
        self.abrir(base(bancos=BANCOS, investimentos=INVS, lancamentos=LANC))
        card = self.linha(".cx-card", "Caixa de")
        self.assertTrue(card.startswith("Caixa de novembro"), card)
        # 1.177.0: as linhas do extrato (o test_tela_agora confere o resto)
        self.assertEqual(self.js("[...document.querySelectorAll('.cx-card .cxv-l')].map(l => [l.querySelector('.cxv-k').textContent, l.querySelector('.cxv-v').textContent])"),
                         [["Entrou", "R$ 5.000"], ["Saiu", "R$ 1.200"], ["Sobrou", "R$ 3.800"]])
        self.assertIn("+ R$ 190 a pagar", card, "internet e academia de novembro")
        self.assertIn("Saldo hoje R$ 3.800 · fim do mês R$ 3.460", card, "3.800 menos luz, internet e academia")

    def test_1_149_fim_do_mes(self):
        # o dono: "Criar um card bonito com a previsão para o final do mês, se sobrar dinheiro uma cor, se faltar outra, para que
        # fique bem evidente no agora se estou indo bem ou não para o mês atual"
        cor = """(sel, v) => { const e = document.createElement('i'); e.style.color = `var(${v})`; document.querySelector('#app').append(e);
          const c = getComputedStyle(e).color; e.remove(); return getComputedStyle(document.querySelector(sel)).color === c; }"""
        for invs in ([], INVS):
            self.abrir(base(bancos=BANCOS, investimentos=invs, lancamentos=LANC))
            self.assertEqual(self.texto("#fim-mes .fim-hero"), "Vai sobrar\nR$ 3.610\nFaltam 28 dias", "entra 5.000, sai 1.200 e 190 a pagar")
            self.assertEqual(self.texto("#fim-mes .rot-t"), "Fim de novembro")
            self.assertEqual(self.textos("#fim-mes .fim-bk"), ["Entra\nR$ 5.000", "Sai\nR$ 1.390"])
            self.assertEqual(self.textos("#fim-mes .fim-b small"), ["R$ 5.000 já entrou", "R$ 1.200 já saiu · R$ 190 a pagar"])
            self.assertTrue(self.js("document.querySelector('#fim-mes').classList.contains('sobra')"))
            self.assertTrue(self.pg.evaluate(f"({cor})('#fim-mes .fim-v', '--good')"), "sobra: o verde")
            ordem = self.js("""(() => { const t = s => document.querySelector(s)?.getBoundingClientRect().top;
              return [t('#app .placar'), t('#ini-resumo') ?? t('#ini-q'), t('#fim-mes'), t('#app .card.avisos')]; })()""")
            # 1.177.0: o alto fixo (o placar, o Procurar e o Resumo) e, logo depois, o primeiro dos cartões de baixo
            self.assertLess(ordem[0], ordem[1])
            self.assertLess(ordem[1], ordem[2], "o primeiro depois do alto")
            self.assertLess(ordem[2], ordem[3], "antes dos avisos")
        larg = self.js("[...document.querySelectorAll('#fim-mes .fim-trilho i')].map(i => Math.round(parseFloat(i.style.width)))")
        self.assertEqual(larg, [100, 0, 24, 4, 0], "a escala é o maior: o que entra (5.000); sai 1.200 e 190")
        # com o dia a dia que ainda deve vir (o servidor), falta: o vermelho e a seta para baixo
        self.js("(T.S.previsaoRev = T.S.d.rev, T.S.previsao = a, T.render())", {"mes": "2026-11", "previsto": 5590, "media": 3000, "dia_a_dia": 4000})
        self.assertEqual(self.texto("#fim-mes .fim-hero"), "Vai faltar\nR$ 390\nFaltam 28 dias")
        self.assertEqual(self.textos("#fim-mes .fim-bk")[1], "Sai\nR$ 5.390")
        self.assertEqual(self.textos("#fim-mes .fim-b small")[1], "R$ 1.200 já saiu · R$ 190 a pagar · R$ 4.000 do dia a dia")
        self.assertTrue(self.js("document.querySelector('#fim-mes').classList.contains('falta')"))
        self.assertTrue(self.pg.evaluate(f"({cor})('#fim-mes .fim-v', '--danger')"), "falta: o vermelho")
        self.assertEqual(self.js("document.querySelectorAll('#fim-mes .fim-trilho.dia, #fim-mes .fim-trilho .dia').length"), 1)
        # fecha pelo título; fechado, o resultado ao lado do nome
        self.assertFalse(self.visivel("#fim-mes .fim-rv"))
        self.clicar("#fim-mes > .rot")
        self.assertEqual(self.texto("#fim-mes .fim-rv"), "−R$ 390")
        self.assertFalse(self.visivel("#fim-mes .fim-hero"))
        self.clicar("#fim-mes > .rot")
        self.assertTrue(self.visivel("#fim-mes .fim-hero"))
        for w in (390, 320):
            self.pg.set_viewport_size({"width": w, "height": 800})
            self.assertFalse(self.pg.evaluate("document.documentElement.scrollWidth > innerWidth"), w)
        self.pg.set_viewport_size({"width": 390, "height": 844})
        # sem nada no mês, sem o cartão
        self.abrir(base(bancos=BANCOS, investimentos=INVS))
        self.assertEqual(self.conta("#fim-mes"), 0)

    def test_1_149_1_sem_vao_embaixo_do_fim_do_mes(self):
        # o dono, com o print do computador e muitos avisos à direita: "e esse espaço em branco aqui?"
        self.pg.set_viewport_size({"width": 1440, "height": 900})
        self.addCleanup(lambda: self.pg.set_viewport_size({"width": 390, "height": 844}))
        for invs in ([], INVS):
            self.abrir(base(bancos=BANCOS, investimentos=invs, lancamentos=LANC))
            self.js("(document.querySelector('#app .card.avisos').style.minHeight = '2400px', true)")  # avisos bem compridos
            # 1.177.0: os cartões de baixo em linhas de dois; a linha seguinte começa logo embaixo da do Fim do mês
            vao = self.js("""(() => { const f = document.querySelector('[data-agora=fim]'), r = f.getBoundingClientRect();
              const prox = [...document.querySelectorAll('#app .ini-c')].find(c => c.getBoundingClientRect().top > r.top + 1);
              return Math.round(prox.getBoundingClientRect().top - Math.max(r.bottom, ...[...document.querySelectorAll('#app .ini-c')]
                .filter(c => Math.abs(c.getBoundingClientRect().top - r.top) < 1).map(c => c.getBoundingClientRect().bottom))); })()""")
            self.assertLessEqual(vao, 20, f"o cartão seguinte logo embaixo do Fim do mês ({'só caixa' if not invs else 'com o placar'})")

    def test_1_156_avisos_por_ultimo_em_duas_colunas(self):
        # o dono, com o print do Agora no computador: "avisos deixa em 2 colunas"; "e avisos deixa por ultimo"
        invs = [dict(INV_CDB, vencimento="2026-10-01", data_valor="2026-08-01"), dict(INV_CDB, id="i-cdb2", nome="CDB Verde", vencimento="2026-11-03")]
        self.pg.set_viewport_size({"width": 1440, "height": 900})
        self.addCleanup(lambda: self.pg.set_viewport_size({"width": 390, "height": 844}))
        self.abrir(base(bancos=BANCOS, investimentos=invs, lancamentos=LANC))
        r = self.js("""(() => { const g = document.querySelector('#app .ini-cards'), av = document.querySelector('#app .ini-c > .card.avisos');
          const ops = [...av.querySelectorAll(':scope > .op')].map(o => { const b = o.getBoundingClientRect(); return [Math.round(b.left), Math.round(b.top), getComputedStyle(o).borderRightWidth]; });
          const fundo = Math.max(...[...document.querySelectorAll('#app .placar, #app .hl, #app .ini-c:not([data-agora=avisos]) > *')].map(c => c.getBoundingClientRect().bottom));
          return {abaixo: av.getBoundingClientRect().top >= fundo, larg: Math.round(g.getBoundingClientRect().width - av.getBoundingClientRect().width), ops}; })()""")
        self.assertTrue(r["abaixo"], "os Avisos depois de todos os outros cartões")
        self.assertLessEqual(r["larg"], 1, "na largura toda")
        ops = r["ops"]
        self.assertGreaterEqual(len(ops), 3)
        self.assertEqual(ops[0][1], ops[1][1], "os dois primeiros na mesma linha")
        self.assertGreater(ops[1][0], ops[0][0], "um ao lado do outro")
        self.assertGreater(ops[2][1], ops[0][1], "o terceiro na linha de baixo")
        self.assertEqual(ops[0][2], "1px", "a linha fina em pé entre as colunas")
        self.assertEqual(ops[1][2], "0px")
        if len(ops) % 2:
            self.assertEqual(ops[-1][2], "0px", "o último sozinho na coluna da esquerda, sem a linha")
        # no celular, uma coluna só
        self.pg.set_viewport_size({"width": 390, "height": 844})
        lefts = self.js("[...document.querySelectorAll('#app .card.avisos > .op')].map(o => Math.round(o.getBoundingClientRect().left))")
        self.assertEqual(len(set(lefts)), 1, "no celular, um embaixo do outro")

    def test_1_156_resumo_num_cartao_que_fecha(self):
        # o dono, com o print dos destaques do Agora: "deve estar dentro de um card retraivel de resumo"
        self.abrir(base(bancos=BANCOS, investimentos=INVS))
        self.assertEqual(self.texto("#ini-resumo > .rot"), "Resumo")
        self.assertTrue(self.js("document.querySelector('#ini-resumo').matches('section.card')"), "um cartão, com a borda dos outros")
        self.assertGreater(self.conta("#ini-resumo .hl-row"), 3, "os destaques dentro dele")
        self.assertEqual(self.conta("#app .hl-row"), self.conta("#ini-resumo .hl-row"), "nenhum destaque solto")
        self.clicar("#ini-resumo > .rot")
        self.assertTrue(self.js("document.querySelector('#ini-resumo').classList.contains('fechada')"))
        self.assertFalse(self.pg.locator("#ini-resumo .hl-row").first.is_visible(), "fechado, só o título")
        self.assertIn("ini-resumo", self.js("localStorage.getItem('gerencia.fechadas') || ''"), "o aparelho lembra")
        # o Fechar tudo do Agora também fecha e abre o Resumo
        self.clicar("#ini-resumo > .rot")
        self.assertTrue(self.pg.locator("#ini-resumo .hl-row").first.is_visible())

    def test_1_148_o_caixa_logo_antes_dos_avisos(self):
        # o dono, com o print do Agora: "Caixa de dezembro deve aparecer acima dos avisos"
        self.abrir(base(bancos=BANCOS, investimentos=INVS, lancamentos=LANC))
        ordem = self.js("""(() => { const t = e => e.getBoundingClientRect().top;
          return [t(document.querySelector('#app .hl')), t(document.querySelector('#app .cx-card')), t(document.querySelector('#app .card.avisos .op'))]; })()""")
        self.assertLess(ordem[0], ordem[1], "no celular, os destaques antes do Caixa do mês")
        self.assertLess(ordem[1], ordem[2], "e o Caixa logo antes dos Avisos")

    def test_investimento_que_vence_em_breve_avisa(self):
        self.abrir(base(bancos=BANCOS, investimentos=[dict(INV_CDB, vencimento="2026-11-20")]))
        self.assertIsNone(self.linha("#app .op", "Vence em"), "1.69.0: 18 dias antes, sem aviso")
        self.assertIn("em 18 dias", self.linha(".hl-row", "Vence primeiro"), "o destaque continua")
        self.abrir(base(bancos=BANCOS, investimentos=[dict(INV_CDB, vencimento="2026-11-03")]))
        self.assertEqual(self.linha("#app .op", "Vence amanhã"), "Vence amanhã CDB Azul · decida para onde vai o dinheiro R$ 10.000")

    def test_investimento_vencido_avisa(self):
        self.abrir(base(bancos=BANCOS, investimentos=[dict(INV_CDB, vencimento="2026-10-01")]))
        self.assertEqual(self.linha("#app .op", "venceu"), "Um investimento venceu CDB Azul")

    def test_valor_sem_atualizar_ha_mais_de_2_meses_avisa(self):
        parado = {"id": "din", "nome": "Cofre", "tipo": "dinheiro", "valor": 300, "data_valor": "2026-01-01", "indexador": "parado"}
        self.abrir(base(bancos=BANCOS, investimentos=[dict(INV_CDB, data_valor="2026-08-01"), parado]))
        self.assertIn("CDB Azul está sem atualizar há mais de 2 meses", self.linha("#app .op", "Atualize os valores"),
                      "só o CDB: dinheiro parado não precisa atualizar")

    # (era bug até a 1.24.0: o aviso Índices abria a aba de Mais que estivesse aberta)
    def test_tocar_nos_indices_abre_mais_invest_nos_indices(self):
        self.abrir(base(bancos=BANCOS, investimentos=[INV_CDB]), ui={"maisTela": "bancos"})
        self.js("(Object.assign(T.S.d.indices, {fonte: 'bcb', auto: true, atualizado_em: '2026-10-28T09:00:00-03:00'}), T.render(), true)")  # parados: no aviso (1.56.1)
        self.assertIn("Índices sem atualizar", self.linha("#app .op", "Índices"))
        self.pg.locator("#app .op", has_text="Índices").first.click()
        self.esperar()
        self.assertEqual(self.js("[T.S.ui.tab, T.S.ui.maisTela]"), ["mais", "invest"])
        self.assertTrue(self.visivel("#indices"), "a seção Índices de mercado (Mais › Invest) na tela")
        self.voltar()
        self.assertEqual((self.js("T.S.ui.tab"), self.texto(".cab h1")), ("inicio", "Agora"), "o Voltar volta para a Agora, de onde veio")

    def test_bens_do_inventaria_somam_no_patrimonio(self):
        self.abrir(base(bancos=BANCOS, investimentos=INVS), bens=BENS)
        self.assertEqual(self.rotulo_placar(), "Patrimônio de R$ 44.000")
        self.assertEqual(self.pares(".placar-cols > div")[:2], [["Investido", "R$ 14.000"], ["Bens", "R$ 30.000"]])
        self.assertEqual(self.linha(".hl-row", "Bens da casa"), "Bens da casa 12 itens no InventarIA R$ 30.000 perdem ≈ R$ 4.200/ano")

    def test_bens_desligados_nao_somam_nem_aparecem(self):
        self.abrir(base(bancos=BANCOS, investimentos=INVS, ajustes={"bens": False}), bens=BENS)
        self.assertEqual(self.rotulo_placar(), "Patrimônio de R$ 14.000")
        self.assertIsNone(self.linha(".hl-row", "Bens da casa"))

    def test_esconder_valores_vale_em_todas_as_telas_e_fica_guardado(self):
        self.abrir(base(bancos=BANCOS, investimentos=INVS, lancamentos=LANC))
        self.addCleanup(lambda: self.js("(T.S.oculto = false, localStorage.setItem('gerencia.oculto', 'false'), true)"))
        self.clicar('.cab-linha [data-a="olho"]')
        self.assertEqual(self.rotulo_placar(), "Patrimônio de R$ •••••")
        self.assertNotIn("14.000", self.tela())
        self.ir("caixa")
        self.assertIn("R$ •••••", self.tela())
        self.assertNotIn("5.000", self.tela())
        self.assertEqual(self.js("localStorage.getItem('gerencia.oculto')"), "true")


# ---------------------------------------------------------------------------------------------------------------
class TestMaisBancos(TelaMais):
    def abrir_bancos(self, d=None):
        self.abrir(d or base(bancos=BANCOS), ui={"tab": "mais", "maisTela": "bancos"})

    def banco(self, id_):
        return next(b for b in self.dados()["bancos"] if b["id"] == id_)

    def test_lista_os_bancos_com_pessoas_cartoes_e_investimentos(self):
        self.abrir_bancos(base(bancos=BANCOS, investimentos=INVS))
        # 1.111.0 (o dono: "pode eliminar para sempre essa linha"): sem a linha «2 bancos · 3 contas · 2 cartões» embaixo do título
        self.assertEqual(self.conta("#app .sync"), 0)
        # 1.141.1 (o dono: "só deixa o nome do banco e pronto, menos é mais"): as pessoas, os cartões e os investimentos ficam no Editar banco
        self.assertEqual(self.linha(".banco-row", "Banco Azul"), "B Banco Azul")
        self.assertEqual(self.linha(".banco-row", "Banco Verde"), "B Banco Verde")

    def test_1_157_abrir_tudo_com_um_cartao_so(self):
        """1.157.0 (o dono, com o print de Mais › Bancos: "cade o abrir tudo fechar tudo aqui?"; "se tem expandir, o abrir
        tudo e fechar DEVE APARECER SEMPRE"): a tela tem um cartão só, e o botão aparece ao lado do Procurar."""
        self.abrir_bancos()
        self.assertEqual(self.conta(".mais-painel > .card.dobra"), 1)
        sel = '.busca-linha > .dobrar-tudo[data-cabecas=".card > .mais-head"]'
        self.assertTrue(self.visivel(sel), "com um cartão que fecha, o Abrir tudo à vista")
        self.assertEqual(self.pg.locator(sel).inner_text().strip(), "Fechar tudo")
        self.clicar(sel)
        self.pg.wait_for_function("() => document.querySelector('#bancos.fechada, #bancos > .mais-head[aria-expanded=\"false\"]')")
        self.assertEqual(self.pg.locator(sel).inner_text().strip(), "Abrir tudo")
        self.clicar(sel)  # aberto de novo (o aparelho lembra, e os outros testes usam o cartão)
        self.assertEqual(self.pg.locator(sel).inner_text().strip(), "Fechar tudo")

    def aba(self, v, i=0):
        """Editar banco (1.68.0): as abas de cada pessoa (Conta, Cartões, Global)."""
        self.clicar(f'.folha [data-a="bc-aba"][data-i="{i}"][data-v="{v}"]')

    def test_1_68_abas_conta_cartoes_global(self):
        self.abrir_bancos(base(bancos=BANCOS, investimentos=INVS))
        self.clicar('.banco-row[data-id="b-azul"]')
        self.assertEqual(self.textos('.folha .conta-ed >> nth=0 >> .bc-abas button'), ["Conta", "Cartões", "Global"])
        self.assertEqual(self.textos('.folha .conta-ed >> nth=0 >> .bc-abas button.on'), ["Conta"], "abre na Conta")
        conteudo = lambda: self.js("""[...document.querySelectorAll('.folha .conta-ed')[0].querySelectorAll('[data-nivel], [data-a^="bc-"]:not([data-a="bc-aba"]):not([data-a="bc-rm"]):not([data-a="bc-nivel"]), [data-a="ben-identificar"]')]
            .map(e => e.dataset.nivel || e.dataset.a + (e.dataset.k ? ':' + e.dataset.k : ''))""")  # noqa: E731
        self.assertEqual(conteudo(), ["nivel", "meta_nivel", "ben-identificar"], "Conta: o nível, o próximo nível e os benefícios")
        self.aba("cartoes")
        self.assertEqual(conteudo(), ["bc-debito", "bc-cartao", "cartao_nivel", "bc-adic"], "Cartões: débito, crédito (com o nível e o limite) e o adicional")
        # 1.77.0: o débito e o crédito cada um no seu grupo; o que é do crédito (fecha, vence, nível, limite, adicional) dentro do dele
        grupos = """[...document.querySelectorAll('.folha .conta-ed')[0].querySelectorAll('.bc-grupo')].map(g => [g.dataset.grupo,
            [...g.querySelectorAll('.bc-op [data-fbc], .bc-op [data-nivel], .bc-op [data-a^="bc-"]:not([data-a="bc-nivel"])')].map(e => e.dataset.fbc || e.dataset.nivel || e.dataset.a)])"""
        self.assertEqual(self.js(grupos), [["debito", []], ["credito", ["fechamento", "vencimento", "cartao_nivel", "limite", "bc-adic"]]])
        bx = self.js("[...document.querySelectorAll('.folha .conta-ed')[0].querySelectorAll('.bc-grupo')].map(g => { const r = g.getBoundingClientRect(); return [Math.round(r.left), Math.round(r.right), Math.round(r.top), Math.round(r.bottom)]; })")
        self.assertTrue(bx[0][:2] == bx[1][:2] and bx[1][2] > bx[0][3], f"os dois grupos da mesma largura, um embaixo do outro ({bx})")
        self.aba("global")
        self.assertEqual(conteudo(), ["bc-global:debito_global", "bc-global:credito_global"], "Global: débito e crédito global")
        self.assertEqual(self.textos('.folha .conta-ed >> nth=1 >> .bc-abas button.on'), ["Conta"], "cada pessoa com a sua aba")
        self.assertEqual(self.conta('.folha .conta-ed >> nth=0 >> .bc-abas .bc-ponto'), 1, "o ponto na aba Cartões: tem cartão de crédito")
        self.clicar('.folha [data-a="bc-global"][data-k="debito_global"][data-i="0"]')
        self.assertEqual(self.conta('.folha .conta-ed >> nth=0 >> .bc-abas .bc-ponto'), 2, "e na Global, com um global ligado")
        larg = self.js("[...document.querySelectorAll('.folha .conta-ed')[0].querySelectorAll('.bc-abas button')].map(b => Math.round(b.getBoundingClientRect().width))")
        self.assertEqual(len(set(larg)), 1, f"as abas do mesmo tamanho ({larg})")
        self.clicar('[data-a="b-salvar"]:not([data-mais])')
        self.assertNotIn("_aba", self.banco("b-azul")["contas"][0], "a aba não é gravada")
        self.assertEqual(self.banco("b-azul")["contas"][0]["debito_global"], "USD")

    def test_1_74_campos_que_fecham(self):
        """1.74.0: em Editar banco, Cor, Observação e Página de ofertas fecham num toque no título (fechados, o escolhido ou o
        escrito ao lado). O aparelho lembra. (1.174.0: o Toque para cadastrar saiu do Mais › Bancos)"""
        self.abrir_bancos()
        # (o que fica fechado é do aparelho: não passa para os outros testes desta página)
        self.addCleanup(lambda: self.js("(localStorage.removeItem('gerencia.campos'), T.CAMPOS_F = null, true)"))
        self.clicar('[data-a="banco"][data-id="b-verde"]')
        for k in ("banco-cor", "banco-obs", "banco-ofertas"):
            self.assertEqual(self.conta(f'.folha .dobra-c[data-dobra="{k}"] > .lbl[aria-expanded="true"]'), 1, k)
        self.preencher('#b-obs', "Agência 1234\nGerente Carla")
        self.clicar('.folha .dobra-c[data-dobra="banco-cor"] > .lbl')
        self.clicar('.folha .dobra-c[data-dobra="banco-obs"] > .lbl')
        self.assertEqual(self.conta('.folha [data-a="b-cor"]:visible'), 0, "a cor fechada")
        self.assertEqual(self.conta('.folha .dobra-c[data-dobra="banco-cor"] .cor-val:visible'), 1, "com a cor escolhida ao lado do título")
        self.assertEqual(self.conta('.folha #b-obs:visible'), 0)
        self.js("(T.pintarFolha(), true)")
        self.assertEqual(self.texto('.folha .dobra-c[data-dobra="banco-obs"] .fl-val'), "· Agência 1234", "a primeira linha da observação")
        self.clicar('[data-a="b-salvar"]:not([data-mais])')
        self.assertEqual(self.banco("b-verde")["obs"], "Agência 1234\nGerente Carla", "fechada, a observação continua")
        self.assertEqual(sorted(self.js("JSON.parse(localStorage.getItem('gerencia.campos'))")), ["banco-cor", "banco-obs"], "o aparelho lembra")
        self.js("(T.CAMPOS_F = null, T.render(), true)")
        self.clicar('[data-a="banco"][data-id="b-verde"]')
        self.assertTrue(self.js("document.querySelector('.folha .dobra-c[data-dobra=\"banco-obs\"]').classList.contains('shut')"))
        self.clicar('.folha .dobra-c[data-dobra="banco-obs"] > .lbl')
        self.assertEqual(self.conta('.folha #b-obs:visible'), 1, "abre de novo num toque")

    def test_1_89_campos_de_escolha_fecham_com_o_escolhido(self):
        """1.89.0: nas janelas, todo campo de escolher (os chips, as opções lado a lado, as datas) fecha pelo título, como nos
        outros apps; fechado, o escolhido ao lado (Situação · Pago). O aparelho lembra."""
        self.abrir(base(bancos=BANCOS), ui={"tab": "mais", "maisTela": ""})  # 1.108.0: em Bancos, o + já é o Novo banco
        self.addCleanup(lambda: self.js("(localStorage.removeItem('gerencia.campos'), T.CAMPOS_F = null, true)"))
        self.clicar('#nav [data-a="novo"]')
        self.clicar('#folhas [data-a="lanc-novo"][data-v="despesa"]')
        sit = '.folha .dobra-c[data-dobra="c:Situação"]'
        self.assertEqual(self.conta(sit + ' > .lbl[role="button"][aria-expanded="true"]'), 1, "Situação fecha pelo título")
        self.assertEqual(self.conta(sit + ' .fl-auto:visible'), 0, "aberto, sem o escolhido no título")
        self.clicar(sit + ' > .lbl')
        self.assertTrue(self.js(f"document.querySelector('{sit}').classList.contains('shut')"))
        self.assertEqual(self.conta(sit + ' .seg:visible'), 0, "fechado, as opções somem")
        self.assertRegex(self.texto(sit + ' .fl-auto'), r"^· (Pago|A pagar)$", "fechado, o escolhido ao lado do título")
        # 1.93.2: sem nada escolhido, Nenhum (Sem categoria, Ninguém, Nenhuma), como nos outros apps
        self.assertEqual(self.js("[T.vazioDe('Categoria'), T.vazioDe('Quem paga'), T.vazioDe('Conta'), T.vazioDe('Banco')]"), ["Sem categoria", "Ninguém", "Nenhuma", "Nenhum"])
        data = '.folha .dobra-c[data-dobra="c:Data da compra"], .folha .dobra-c[data-dobra="c:Data"]'
        self.assertEqual(self.conta(data), 1, "a data também fecha")
        self.assertEqual(sorted(self.js("JSON.parse(localStorage.getItem('gerencia.campos'))")), ["c:Situação"], "o aparelho lembra")
        self.clicar(sit + ' > .lbl')
        self.assertEqual(self.conta(sit + ' .seg:visible'), 1, "abre de novo num toque")

    def test_1_108_novo_banco_no_fim_e_no_mais_do_meio(self):
        """PADROES.md: o Adicionar do meio, aqui, cria um banco; 1.111.1 (o dono: "O + da barra também cria nessas telas.
        Tiro de todas?" "Sim"): o Novo banco no fim da lista só com a lista vazia."""
        self.abrir_bancos()
        self.assertEqual(self.conta('#bancos .btn[data-a="banco"]'), 0, "com bancos, sem o Novo banco no fim")
        self.assertEqual(self.pg.get_attribute("#nav .add", "aria-label"), "Adicionar: novo banco")
        self.clicar("#nav .add")
        self.assertEqual(self.folha(), "Novo banco")
        self.abrir_bancos(base(bancos=[]))
        self.assertEqual(self.texto('#bancos .btn[data-a="banco"]'), "Novo banco", "sem nenhum, o Novo banco no fim")

    def test_cadastrar_banco_com_pessoa_e_cartao(self):
        self.abrir_bancos()
        self.clicar("#nav .add")  # 1.111.1: com bancos, o + da barra (Novo banco) cria
        self.assertEqual(self.folha(), "Novo banco")
        self.preencher("#b-nome", "Banco Roxo")
        self.assertEqual(self.pg.input_value('[data-fbc="pessoa"]'), "Ana", "começa com quem está usando o app")
        self.aba("cartoes")
        self.clicar('.folha [data-a="bc-cartao"][data-i="0"]')
        self.preencher('[data-fbc="fechamento"]', "3")
        self.preencher('[data-fbc="vencimento"]', "10")
        self.clicar('[data-a="b-salvar"]:not([data-mais])')
        self.assertIsNone(self.folha(), "salvou e fechou")
        roxo = next(b for b in self.dados()["bancos"] if b["nome"] == "Banco Roxo")
        self.assertEqual([(c["pessoa"], c["cartao"], c["fechamento"], c["vencimento"]) for c in roxo["contas"]], [("Ana", True, 3, 10)])
        self.assertEqual(self.esperar_aviso("Banco"), "Banco cadastrado")
        self.assertIsNotNone(self.linha(".banco-row", "Banco Roxo"), "já aparece na lista")

    def test_1_57_tem_cartao_de_debito(self):
        # cada conta diz se tem cartão de débito (de começo, tem); sem ele, a despesa sem o cartão de crédito é Pix
        self.abrir_bancos()
        self.clicar("#nav .add")  # 1.111.1: com bancos, o + da barra (Novo banco) cria
        self.preencher("#b-nome", "Banco Roxo")
        self.aba("cartoes")
        deb = '.folha [data-a="bc-debito"][data-i="0"]'
        self.assertIn("on", self.pg.get_attribute(deb, "class"), "de começo, com cartão de débito")
        self.assertEqual(self.js("[...document.querySelectorAll('.folha .conta-ed .linha-sw b')].map(b => b.textContent)")[:2],
                         ["Tem cartão de débito?", "Tem cartão de crédito?"], "o débito antes do crédito")
        self.clicar(deb)
        self.assertNotIn("on", self.pg.get_attribute(deb, "class"))
        self.clicar('.folha [data-a="bc-cartao"][data-i="0"]')
        self.clicar('[data-a="b-salvar"]:not([data-mais])')
        roxo = next(b for b in self.dados()["bancos"] if b["nome"] == "Banco Roxo")
        self.assertEqual([(c["debito"], c["cartao"]) for c in roxo["contas"]], [(False, True)])
        self.assertEqual(self.linha(".banco-row", "Banco Roxo"), "B Banco Roxo")
        azul = next(b for b in self.dados()["bancos"] if b["id"] == "b-azul")
        self.assertNotIn("debito", azul["contas"][0], "as de antes continuam com débito, sem nada gravado")
        # ligado de novo, volta a não gravar nada
        self.clicar(f'.banco-row[data-id="{roxo["id"]}"]')
        self.aba("cartoes")
        self.clicar(deb)
        self.clicar('[data-a="b-salvar"]:not([data-mais])')
        self.assertNotIn("debito", next(b for b in self.dados()["bancos"] if b["nome"] == "Banco Roxo")["contas"][0])

    def test_1_62_cartoes_globais(self):
        # débito global e crédito global, cada um com a moeda (Dólar de começo); o de crédito diz se tem adicional
        self.abrir_bancos()
        self.clicar("#nav .add")  # 1.111.1: com bancos, o + da barra (Novo banco) cria
        self.preencher("#b-nome", "Banco Roxo")
        rotulos = lambda: self.js("[...document.querySelectorAll('.folha .conta-ed .linha-sw b')].map(b => b.textContent)")  # noqa: E731
        self.aba("global")
        self.assertEqual(rotulos(), ["Tem cartão de débito global?", "Tem cartão de crédito global?"], "na aba Global")
        self.assertEqual(self.conta(".folha .bc-moeda"), 0, "desligados: sem moeda")
        self.clicar('.folha [data-a="bc-global"][data-k="debito_global"]')
        self.clicar('.folha [data-a="bc-global"][data-k="credito_global"]')
        self.assertEqual(self.textos('.folha .bc-moeda button.on'), ["Dólar", "Dólar"], "de começo, em dólar")
        # 1.77.0: cada um no seu grupo, com a moeda e o adicional dele (o do débito também)
        self.assertEqual(rotulos(), ["Tem cartão de débito global?", "Tem cartão adicional?", "Tem cartão de crédito global?", "Tem cartão adicional?"])
        self.assertEqual(self.js("[...document.querySelectorAll('.folha .bc-grupo')].map(g => [g.dataset.grupo, g.querySelectorAll('.bc-op .bc-moeda').length, g.querySelectorAll('.bc-op [data-a=\"bc-global-adic\"]').length])"),
                         [["debito_global", 1, 1], ["credito_global", 1, 1]], "a moeda e o adicional dentro do grupo de cada cartão")
        # 1.100.0: embaixo da Moeda, a cotação de hoje do Banco Central
        self.pg.wait_for_selector(".folha .bc-cambio")
        self.assertRegex(self.textos(".folha .bc-cambio")[0], r"^Dólar hoje: R\$\s5,0400 · Banco Central, \d\d/\d\d$")
        self.clicar('.folha [data-a="bc-moeda"][data-k="credito_global"][data-v="EUR"]')
        self.assertEqual([t.split(":")[0] for t in self.textos(".folha .bc-cambio")], ["Dólar hoje", "Euro hoje"])
        self.assertFalse(self.pg.evaluate("document.documentElement.scrollWidth > innerWidth"))
        self.clicar('.folha [data-a="bc-global-adic"][data-k="credito_global_adicional"]')
        # 1.74.2: ligado, pede para quem é (logo abaixo, no grupo do crédito global)
        self.assertEqual(self.conta('.folha [data-grupo="credito_global"] .bc-op [data-fbc="credito_global_para"]'), 1, "Para quem, logo abaixo")
        self.preencher('.folha [data-fbc="credito_global_para"]', "Beto")
        self.clicar('.folha [data-a="bc-global-adic"][data-k="debito_global_adicional"]')
        self.assertEqual(self.conta('.folha [data-grupo="debito_global"] .bc-op [data-fbc="debito_global_para"]'), 1, "o débito global também")
        # 1.141.2 (o dono: "o para quem não deveria ficar com recuo organizado?"): no quadro recuado, embaixo da chave
        rec = self.js("""[...document.querySelectorAll('.folha [data-a="bc-global-adic"]')].map(sw => {
            const linha = sw.closest('.linha-sw'), box = linha.nextElementSibling && linha.nextElementSibling.querySelector(':scope > .sub-box');
            return box ? [!!box.querySelector('.bc-para input'), Math.round(box.getBoundingClientRect().left - linha.getBoundingClientRect().left),
              Math.round(linha.closest('.bc-grupo').getBoundingClientRect().right - box.getBoundingClientRect().right)] : null; })""")
        self.assertEqual(rec, [[True, 26, 13], [True, 26, 13]], "o Para quem no quadro recuado, até a borda do grupo")
        self.preencher('.folha [data-fbc="debito_global_para"]', "Ana")
        med = self.js("[...document.querySelectorAll('.folha .bc-moeda')[0].querySelectorAll('button')].map(b => [Math.round(b.getBoundingClientRect().width), Math.round(b.getBoundingClientRect().top)])")
        self.assertTrue(len(med) == 3 and len({w for w, _ in med}) == 1 and len({t for _, t in med}) == 1, f"as moedas lado a lado, do mesmo tamanho ({med})")
        self.clicar('[data-a="b-salvar"]:not([data-mais])')
        roxo = next(b for b in self.dados()["bancos"] if b["nome"] == "Banco Roxo")["contas"][0]
        self.assertEqual({k: roxo.get(k) for k in ("debito_global", "credito_global", "credito_global_adicional", "credito_global_para", "debito_global_adicional", "debito_global_para")},
                         {"debito_global": "USD", "credito_global": "EUR", "credito_global_adicional": True, "credito_global_para": "Beto",
                          "debito_global_adicional": True, "debito_global_para": "Ana"})
        # desligar o crédito global tira a moeda e o adicional
        self.clicar(f'.banco-row[data-id="{next(b for b in self.dados()["bancos"] if b["nome"] == "Banco Roxo")["id"]}"]')
        self.aba("global")
        self.clicar('.folha [data-a="bc-global"][data-k="credito_global"]')
        self.clicar('[data-a="b-salvar"]:not([data-mais])')
        roxo = next(b for b in self.dados()["bancos"] if b["nome"] == "Banco Roxo")["contas"][0]
        self.assertEqual(("credito_global" in roxo, "credito_global_adicional" in roxo, "credito_global_para" in roxo, roxo["debito_global"]), (False, False, False, "USD"))
        self.assertEqual((roxo.get("debito_global_adicional"), roxo.get("debito_global_para")), (True, "Ana"), "o do débito fica")

    def test_nivel_da_conta_do_cartao_e_o_proximo(self):
        # Banco Azul: Ana tem 10.000 (CDB Azul, dela); o próximo nível pede 25.000
        self.abrir_bancos(base(bancos=BANCOS, investimentos=INVS))
        self.clicar('.banco-row[data-id="b-azul"]')
        self.assertEqual(self.texto('.folha .nivel-meta[data-meta="0"]'), "Você tem R$ 10.000 investidos aqui.")
        # 1.188.0 (o dono: "Combobox meio feio, deixa nos padrões mostrando as opções direto na tela"): os níveis em botões
        nv = lambda k, v: f'.folha [data-a="bc-nivel"][data-k="{k}"][data-i="0"][data-v="{v}"]'  # noqa: E731
        self.assertEqual(self.conta(".folha .conta-ed select"), 0, "sem caixa de seleção")
        self.aba("cartoes")
        self.assertEqual(self.conta(".folha .conta-ed select"), 0)
        self.aba("conta")
        self.assertEqual(self.conta(".folha datalist#dl-niveis"), 0)
        self.assertEqual(self.textos('.folha [data-nivel="nivel"][data-i="0"] .chip')[:3], ["Nenhum", "Black", "Platinum"])
        self.assertEqual(self.textos('.folha [data-nivel="nivel"][data-i="0"] .chip.on'), ["Nenhum"])
        self.assertEqual(self.js("[...document.querySelectorAll('.folha [data-nivel=\"nivel\"][data-i=\"0\"] .chip')].every(b => b.querySelector('svg'))"), True, "cada botão com o ícone")
        abrir = lambda k: self.clicar(f'.folha .dobra-c[data-dobra="nivel:0:{k}"] > .lbl')  # noqa: E731  (1.192.0: cada nível fecha pelo título)
        abrir("nivel")
        self.clicar(nv("nivel", "One"))
        self.aba("cartoes")
        abrir("cartao_nivel")
        self.clicar(nv("cartao_nivel", "Gold"))
        self.aba("conta")
        abrir("meta_nivel")
        # Outro: vira texto para escrever um nível fora da lista
        self.clicar(nv("meta_nivel", "__outro"))
        self.pg.wait_for_function("() => document.activeElement && document.activeElement.dataset.fbc === 'meta_nivel'")
        self.preencher('[data-fbc="meta_nivel"][data-i="0"]', "Black Plus")
        self.preencher('[data-fbc="meta_valor"][data-i="0"]', "25.000")
        self.assertEqual(self.texto('.folha .nivel-meta[data-meta="0"]'), "Você tem R$ 10.000 aqui; o Black Plus pede R$ 25.000. Faltam R$ 15.000.", "muda enquanto digita")
        self.clicar('[data-a="b-salvar"]:not([data-mais])')
        c = self.banco("b-azul")["contas"][0]
        self.assertEqual({k: c.get(k) for k in ("nivel", "cartao_nivel", "meta_nivel", "meta_valor")},
                         {"nivel": "One", "cartao_nivel": "Gold", "meta_nivel": "Black Plus", "meta_valor": 25000})
        self.assertNotIn("_outro", c, "o Outro… não é gravado")
        # aberto de novo, o nível escrito entra na lista
        self.clicar('.banco-row[data-id="b-azul"]')
        self.assertEqual(self.textos('.folha [data-nivel="meta_nivel"][data-i="0"] .chip.on'), ["Black Plus"])
        self.voltar()
        self.assertNotIn("nivel", self.banco("b-azul")["contas"][1], "o vazio não é gravado")
        self.assertEqual(self.linha(".banco-row", "Banco Azul"), "B Banco Azul", "1.141.1: na lista, só o nome")
        self.assertEqual(self.js("T.metaNivel(T.S.d.bancos.find(b => b.id === 'b-azul').contas[0], 'b-azul')"),
                         {"nome": "Black Plus", "pede": 25000, "tem": 10000, "falta": 15000})

    def test_conta_antes_do_cartao_limite_e_adicional(self):
        """1.51: o nível, o próximo nível e o que ele pede vêm antes do Tem cartão; com cartão, o limite (e quanto está
        livre, pelas compras ainda não pagas) e os cartões adicionais, com para quem e o limite de cada um."""
        lanc = [{"id": "c1", "tipo": "despesa", "descricao": "Farmácia", "valor": 1200, "data": "2026-11-01", "conta": "k-ana", "cartao": True, "pago": False},
                {"id": "c2", "tipo": "receita", "descricao": "Estorno", "valor": 200, "data": "2026-11-02", "conta": "k-ana", "cartao": True, "pago": False},
                {"id": "c3", "tipo": "despesa", "descricao": "Paga", "valor": 999, "data": "2026-10-01", "conta": "k-ana", "cartao": True, "pago": True}]
        self.abrir_bancos(base(bancos=BANCOS, investimentos=INVS, lancamentos=lanc))
        self.clicar('.banco-row[data-id="b-azul"]')
        ordem = self.js("""(() => { const card = document.querySelector('.folha .conta-ed');
            const pos = el => [...card.querySelectorAll('*')].indexOf(el);
            return [pos(card.querySelector('[data-nivel="nivel"]')), pos(card.querySelector('[data-nivel="meta_nivel"]')), pos(card.querySelector('[data-fbc="meta_valor"]'))]; })()""")
        self.assertEqual(ordem, sorted(ordem), "nível, próximo nível e pede investido (o cartão, na aba Cartões)")
        self.aba("cartoes")
        self.preencher('[data-fbc="limite"][data-i="0"]', "5.000")
        self.assertEqual(self.texto('.folha .limite-disp[data-lim="0"]'), "Usado R$ 1.000; disponível R$ 4.000.", "as compras não pagas menos o estorno")
        self.clicar('.folha [data-a="bc-adic"][data-i="0"]')
        self.preencher('[data-fba="pessoa"][data-i="0"][data-j="0"]', "Beto")
        self.preencher('[data-fba="limite"][data-i="0"][data-j="0"]', "1.500")
        self.clicar('.folha [data-a="bc-adic-add"][data-i="0"]')
        self.preencher('[data-fba="pessoa"][data-i="0"][data-j="1"]', "Carla")
        # 1.141.2: os adicionais no quadro recuado, com a linha fina entre um e outro e o Outro adicional dentro
        self.assertEqual(self.js("""(() => { const box = document.querySelector('.folha [data-grupo="credito"] .sub-op > .sub-box');
            const it = [...box.querySelectorAll(':scope > .adic-item')];
            return [it.length, it.map(x => getComputedStyle(x).borderTopStyle), !!box.querySelector(':scope > [data-a="bc-adic-add"]'),
              Math.round(box.getBoundingClientRect().left - box.closest('.bc-op').getBoundingClientRect().left)]; })()"""),
                         [2, ["none", "solid"], True, 26])
        self.clicar('.folha [data-a="bc-adic-add"][data-i="0"]')  # um vazio: não é gravado
        self.clicar('[data-a="b-salvar"]:not([data-mais])')
        c = self.banco("b-azul")["contas"][0]
        self.assertEqual((c["limite"], [(a["pessoa"], a.get("limite")) for a in c["adicionais"]]), (5000, [("Beto", 1500), ("Carla", None)]))
        # sem cartão, o limite e os adicionais não ficam
        self.clicar('.banco-row[data-id="b-azul"]')
        self.aba("cartoes")
        self.clicar('.folha [data-a="bc-cartao"][data-i="0"]')
        self.assertEqual(self.conta('.folha [data-fbc="limite"][data-i="0"], .folha [data-a="bc-adic"][data-i="0"]'), 0)
        self.clicar('[data-a="b-salvar"]:not([data-mais])')
        c = self.banco("b-azul")["contas"][0]
        self.assertNotIn("limite", c)
        self.assertNotIn("adicionais", c)

    def test_1_74_adicional_com_o_mesmo_limite(self):
        """1.74.3: cada adicional pode ter o mesmo limite do principal: o campo só mostra o do principal, e o limite dele
        não é gravado (fica mesmo_limite); a lista e a IA dizem."""
        self.abrir_bancos(base(bancos=BANCOS))
        self.clicar('.banco-row[data-id="b-azul"]')
        self.aba("cartoes")
        self.preencher('[data-fbc="limite"][data-i="0"]', "8.000")
        self.clicar('.folha [data-a="bc-adic"][data-i="0"]')
        self.preencher('[data-fba="pessoa"][data-i="0"][data-j="0"]', "Beto")
        self.preencher('[data-fba="limite"][data-i="0"][data-j="0"]', "1.500")
        self.assertEqual(self.conta('.folha [data-a="bc-adic-mesmo"][data-j="0"]'), 1, "Mesmo limite do principal, em cada adicional")
        self.clicar('.folha [data-a="bc-adic-mesmo"][data-i="0"][data-j="0"]')
        lim = '.folha [data-fba="limite"][data-i="0"][data-j="0"]'
        self.assertEqual((self.pg.input_value(lim), self.pg.get_attribute(lim, "readonly")), ("8.000", ""), "o do principal, só à mostra")
        self.clicar('[data-a="b-salvar"]:not([data-mais])')
        (a,) = self.banco("b-azul")["contas"][0]["adicionais"]
        self.assertEqual((a["pessoa"], a.get("mesmo_limite"), "limite" in a), ("Beto", True, False))
        self.clicar('.banco-row[data-id="b-azul"]')
        self.aba("cartoes")
        self.clicar('.folha [data-a="bc-adic-mesmo"][data-i="0"][data-j="0"]')
        self.preencher(lim, "2.000")
        self.clicar('[data-a="b-salvar"]:not([data-mais])')
        (a,) = self.banco("b-azul")["contas"][0]["adicionais"]
        self.assertEqual((a.get("limite"), "mesmo_limite" in a), (2000, False), "desligado, o limite dele de novo")

    def test_adicional_desligado_tira_os_adicionais(self):
        self.abrir_bancos(base(bancos=BANCOS))
        self.clicar('.banco-row[data-id="b-azul"]')
        self.aba("cartoes")
        self.clicar('.folha [data-a="bc-adic"][data-i="0"]')
        self.preencher('[data-fba="pessoa"][data-i="0"][data-j="0"]', "Beto")
        self.clicar('.folha [data-a="bc-adic-rm"][data-i="0"][data-j="0"]')
        self.assertEqual(self.conta('.folha [data-fba="pessoa"]'), 0, "a lixeira tira")
        self.clicar('.folha [data-a="bc-adic"][data-i="0"]')
        self.clicar('.folha [data-a="bc-adic"][data-i="0"]')
        self.assertEqual(self.conta('.folha [data-fba="pessoa"]'), 0, "desligar tira todos")
        self.assertEqual(self.texto('.folha .limite-disp[data-lim="0"]'), "", "sem limite, nada")

    def test_meta_de_um_terceiro_conta_os_investimentos_dele(self):
        bancos = [{"id": "b-verde", "nome": "Banco Verde", "cor": "#4CD3A5", "contas": [
            {"id": "k-verde", "pessoa": "Ana", "cartao": False, "fechamento": 1, "vencimento": 10, "meta_nivel": "Prime", "meta_valor": 3000},
            {"id": "k-carla", "pessoa": "Carla", "cartao": False, "fechamento": 1, "vencimento": 10, "meta_nivel": "Prime", "meta_valor": 3000}]}]
        self.abrir_bancos(base(bancos=bancos, investimentos=INVS))
        self.assertEqual(self.js("T.S.d.bancos[0].contas.map(c => T.metaNivel(c, 'b-verde'))"),
                         [{"nome": "Prime", "pede": 3000, "tem": 4000, "falta": 0}, {"nome": "Prime", "pede": 3000, "tem": 2500, "falta": 500}],
                         "Ana: o Tesouro Verde (4.000, dela); Carla: a poupança dela (2.500)")

    # (era a lista do celular do <datalist>, fora do visual do app; agora as sugestões aparecem dentro da janela)
    def test_sugestoes_no_visual_do_app(self):
        self.abrir_bancos(base(bancos=BANCOS))
        self.clicar("#nav .add")  # 1.111.1: com bancos, o + da barra (Novo banco) cria
        self.assertEqual(self.conta('.folha input[list]'), 0, "nenhum campo com a lista do celular")
        self.pg.click("#b-nome")
        self.pg.keyboard.type("bra")
        self.pg.wait_for_selector(".folha .sug-box .sug-op")
        # 1.165.0: da lista oficial dos bancos, com o código
        self.assertEqual(self.textos(".folha .sug-box .sug-op"), ["Banco do Brasil · 001", "Bradesco · 237"], "o que tem o texto em qualquer parte")
        self.pg.click(".folha .sug-op >> nth=1")
        self.assertEqual(self.pg.input_value("#b-nome"), "Bradesco", "o nome, sem o código")
        self.assertEqual(self.js("T.FB.nome"), "Bradesco", "o campo recebe como se fosse digitado")
        self.assertEqual(self.js("T.FB.codigo"), "237")
        self.assertEqual(self.conta(".folha .sug-box"), 0, "escolheu, fecha")
        # a pessoa da conta: as sugestões ficam embaixo da linha do nome
        self.pg.fill('[data-fbc="pessoa"][data-i="0"]', "")
        self.pg.keyboard.type("b")
        self.pg.wait_for_selector(".folha .conta-ed .sug-box")
        self.assertEqual(self.textos(".folha .conta-ed .sug-op"), ["Beto"])
        self.assertTrue(self.js("document.querySelector('.folha .conta-ed .sug-box').previousElementSibling.classList.contains('conta-l')"))
        self.pg.click("#b-obs")
        self.pg.wait_for_function("() => !document.querySelector('.folha .sug-box')")

    def test_banco_sem_nome_nao_salva(self):
        self.abrir_bancos()
        self.clicar("#nav .add")  # 1.111.1: com bancos, o + da barra (Novo banco) cria
        self.clicar('[data-a="b-salvar"]:not([data-mais])')
        self.assertEqual(self.folha(), "Novo banco", "a janela continua aberta")
        self.assertEqual(self.texto(".folha .msg-erro"), "Dê um nome ao banco.")
        self.assertEqual(len(self.dados()["bancos"]), 2)

    def test_banco_com_nome_repetido_nao_salva(self):
        self.abrir_bancos()
        self.clicar("#nav .add")  # 1.111.1: com bancos, o + da barra (Novo banco) cria
        self.preencher("#b-nome", "banco azul")
        self.clicar('[data-a="b-salvar"]:not([data-mais])')
        self.assertEqual(self.texto(".folha .msg-erro"), "Já existe um banco com esse nome.", "sem diferença de maiúsculas")
        self.assertEqual(len(self.dados()["bancos"]), 2)

    def test_dia_do_cartao_so_aceita_numeros_e_fica_dentro_do_mes(self):
        self.abrir_bancos()
        self.clicar('[data-a="banco"][data-id="b-verde"]')
        self.aba("cartoes")
        self.clicar('.folha [data-a="bc-cartao"][data-i="0"]')
        self.digitar('[data-fbc="fechamento"]', "4x5")
        self.assertEqual(self.pg.input_value('[data-fbc="fechamento"]'), "45", "letras não entram")
        self.digitar('[data-fbc="vencimento"]', "12")
        self.clicar('[data-a="b-salvar"]:not([data-mais])')
        c = self.banco("b-verde")["contas"][0]
        self.assertEqual((c["cartao"], c["fechamento"], c["vencimento"]), (True, 31, 12), "dia 45 vira o último dia possível (31)")

    def test_editar_banco_troca_a_cor_e_adiciona_pessoa(self):
        self.abrir_bancos()
        self.clicar('[data-a="banco"][data-id="b-verde"]')
        self.assertEqual(self.folha(), "Editar banco")
        self.clicar('.folha [data-a="b-cor"][data-v="#FF77A9"]')
        self.clicar('.folha [data-a="bc-add"]')
        self.preencher('[data-fbc="pessoa"][data-i="1"]', "Carla")
        self.clicar('[data-a="b-salvar"]:not([data-mais])')
        verde = self.banco("b-verde")
        self.assertEqual((verde["cor"], [c["pessoa"] for c in verde["contas"]]), ("#FF77A9", ["Ana", "Carla"]))
        self.assertEqual(self.esperar_aviso("Banco"), "Banco salvo")
        self.assertEqual(self.js("document.querySelector('[data-a=\"banco\"][data-id=\"b-verde\"] .ini').style.getPropertyValue('--c')"), "#FF77A9",
                         "a cor nova na lista")

    def test_excluir_banco_pede_confirmacao_e_solta_investimentos_e_lancamentos(self):
        lanc = [{"id": "c1", "tipo": "despesa", "descricao": "Farmácia", "valor": 120, "data": "2026-10-01", "conta": "k-ana", "cartao": True, "pago": True}]
        self.abrir_bancos(base(bancos=BANCOS, investimentos=[INV_CDB], lancamentos=lanc))
        self.clicar('[data-a="banco"][data-id="b-azul"]')
        self.clicar('.folha [data-a="b-excluir"]')
        self.assertEqual(self.folha(), "Apagar banco?")
        self.assertIn("1 investimento e 1 lançamento ficam sem banco. Dá para escolher outro depois.", self.folha_texto())
        self.clicar('.folha-pe [data-a="confirmar"]')
        d = self.dados()
        self.assertEqual([b["nome"] for b in d["bancos"]], ["Banco Verde"])
        self.assertEqual(d["investimentos"][0]["banco"], "")
        self.assertEqual((d["lancamentos"][0]["conta"], d["lancamentos"][0]["cartao"]), ("", False), "a compra perde a conta e o cartão que sumiram")
        self.assertEqual(self.esperar_aviso("Banco"), "Banco apagado")

    def test_desfazer_o_banco_apagado_devolve_as_contas_e_os_investimentos(self):
        lanc = [{"id": "c1", "tipo": "despesa", "descricao": "Farmácia", "valor": 120, "data": "2026-10-01", "conta": "k-ana", "cartao": True, "pago": True}]
        self.abrir_bancos(base(bancos=BANCOS, investimentos=[INV_CDB], lancamentos=lanc))
        antes = self.dados()
        self.clicar('[data-a="banco"][data-id="b-azul"]')
        self.clicar('.folha [data-a="b-excluir"]')
        self.clicar('.folha-pe [data-a="confirmar"]')
        self.esperar_aviso("Banco")
        self.clicar('#toast .toast-a')
        self.esperar_aviso("Desfeito")
        d = self.dados()
        for k in ("bancos", "investimentos", "lancamentos"):
            self.assertEqual(d[k], antes[k], k)

    # BUG: a confirmação "Apagar banco?" é aberta de dentro de "Editar banco", mas o Cancelar fecha tudo em vez de voltar
    # para o banco (a regra do AGENTS.md: uma janela aberta de dentro de outra volta para ela no Voltar, no X e no Cancelar).
    # Igual nas outras confirmações abertas de uma janela (Apagar categoria?, Restaurar esta versão?, Apagar lançamento?).
    def test_cancelar_a_exclusao_volta_para_editar_banco_sem_apagar(self):
        self.abrir_bancos()
        self.clicar('[data-a="banco"][data-id="b-azul"]')
        self.clicar('.folha [data-a="b-excluir"]')
        self.clicar('.folha-pe [data-a="fechar"]')
        self.assertEqual(len(self.dados()["bancos"]), 2, "nada apagado")
        self.assertEqual(self.folha(), "Editar banco")


# ---------------------------------------------------------------------------------------------------------------
class TestMaisCaixa(TelaMais):
    def abrir_caixa(self, d):
        self.abrir(d, ui={"tab": "mais", "maisTela": "caixa"})

    def abrir_cats(self, d):
        self.abrir(d, ui={"tab": "mais", "maisTela": "categorias"})

    def test_nova_categoria_de_gasto_com_cor(self):
        # 1.157.0 (o dono: "CATEGORIAS DEVE estar em aba exclusiva, o nova categoria pode sumir pq o botão adicionar lá em cima
        # já deve fazer isto"): a tela Categorias, sem a Nova categoria no fim; o + de baixo cria uma
        self.abrir_cats(base())
        self.assertEqual(self.texto("#app .cab h1"), "Categorias")
        self.assertEqual(self.conta('[data-a="categoria-nova"]'), 0)
        self.assertEqual(self.js("[...document.querySelectorAll('#app .mais-painel > section.card')].map(c => [c.id, c.querySelector('.mais-head h2').textContent])"),
                         [["categorias", "Gastos"], ["categorias-rec", "Recebimentos"]], "os gastos e os recebimentos em cartões separados")
        self.assertEqual(self.pg.get_attribute("#nav .add", "aria-label"), "Adicionar: nova categoria")
        self.clicar("#nav .add")
        self.assertEqual(self.folha(), "Nova categoria")
        self.assertEqual(self.texto('.folha [data-a="cat-tipo"].on'), "Gasto", "a Nova categoria começa em Gasto")
        # 1.142.0 (o dono: "nome acima, tipo embaixo"); 1.201.0: o Limite por mês embaixo do tipo
        self.assertEqual(self.js("[...document.querySelectorAll('#folhas .folha-corpo > .campo')].map(c => c.querySelector('#cat-nome') ? 'nome' : c.querySelector('[data-a=\"cat-tipo\"]') ? 'tipo' : c.querySelector('#cat-limite') ? 'limite' : c.matches('[data-dobra=\"cat-cor\"]') ? 'cor' : '?')"),
                         ["nome", "tipo", "limite", "cor"])
        self.preencher("#cat-nome", "Viagens")
        self.clicar('.folha [data-a="cat-cor"][data-v="#3CCBDA"]')
        self.clicar('[data-a="cat-salvar"]:not([data-mais])')
        self.assertIsNone(self.folha())
        nova = self.dados()["categorias"][-1]
        self.assertEqual((nova["nome"], nova["tipo"], nova["cor"]), ("Viagens", "despesa", "#3CCBDA"))
        self.assertEqual(self.esperar_aviso("Categoria"), "Categoria criada")
        self.assertEqual(self.pg.locator('#categorias [data-a="categoria"]', has_text="Viagens").count(), 1)

    def test_1_157_sem_nenhuma_a_nova_categoria_no_cartao(self):
        # o PADROES.md, «Nova coisa no fim da lista»: sem nenhuma do tipo, a Nova categoria no cartão dele, no tipo dele
        # (os Recebimentos nunca ficam vazios: o Salário é fixo)
        self.abrir_cats(base(categorias=[{"id": "c-x", "nome": "Freela", "tipo": "receita", "cor": "#3CCBDA"}]))
        self.assertEqual(self.conta('#categorias-rec [data-a="categoria-nova"]'), 0)
        self.clicar('#categorias [data-a="categoria-nova"][data-v="despesa"]')
        self.assertEqual(self.texto('.folha [data-a="cat-tipo"].on'), "Gasto")

    def test_1_157_o_salario_e_fixo(self):
        # 1.157.0 (o dono: "ele deve ser fixa (ou seja, não posso eliminar ou alterar o nome da salário)"): o Salário volta
        # quando falta, com o nome de sempre; na janela, o nome travado e sem o Apagar; só a cor muda
        cats = [{"id": "c-salario", "nome": "Ordenado", "tipo": "despesa", "cor": "#3CCBDA"}, {"id": "c-x", "nome": "Mercado", "tipo": "despesa", "cor": "#F2C14E"}]
        self.abrir_cats(base(categorias=cats))
        sal = next(c for c in self.js("T.S.d.categorias") if c["id"] == "c-salario")
        self.assertEqual((sal["nome"], sal["tipo"]), ("Salário", "receita"))
        self.clicar('[data-a="categoria"][data-id="c-salario"]')
        self.assertEqual(self.folha(), "Editar categoria")
        self.assertTrue(self.js("document.querySelector('#cat-nome').readOnly"))
        self.assertEqual(self.conta('.folha [data-a="cat-excluir"]'), 0, "sem o Apagar")
        self.assertIn("Categoria fixa", self.folha_texto())
        self.clicar('.folha [data-a="cat-cor"][data-v="#F2C14E"]')
        self.clicar('[data-a="cat-salvar"]:not([data-mais])')
        c = next(x for x in self.dados()["categorias"] if x["id"] == "c-salario")
        self.assertEqual((c["nome"], c["cor"]), ("Salário", "#F2C14E"))
        # sem o Salário nos dados: volta, antes do primeiro recebimento
        self.abrir_cats(base(categorias=[{"id": "c-x", "nome": "Mercado", "tipo": "despesa", "cor": "#F2C14E"}, {"id": "c-r", "nome": "Freela", "tipo": "receita", "cor": "#62B5FF"}]))
        self.assertEqual([c["id"] for c in self.js("T.S.d.categorias")], ["c-x", "c-salario", "c-r"])

    def test_categoria_sem_nome_nao_salva(self):
        self.abrir_cats(base())
        n = len(self.dados()["categorias"])
        self.clicar("#nav .add")
        self.clicar('.folha [data-a="cat-tipo"][data-v="receita"]')
        self.clicar('[data-a="cat-salvar"]:not([data-mais])')
        self.assertEqual(self.texto(".folha .msg-erro"), "Dê um nome.")
        self.assertEqual(len(self.dados()["categorias"]), n)

    def test_editar_categoria_mostra_quantos_usam_e_troca_nome_e_cor(self):
        lanc = [{"id": "m1", "tipo": "despesa", "descricao": "Feira", "valor": 80, "data": "2026-11-01", "pago": True, "categoria": "c-mercado"}]
        rec = [{"id": "r-m", "tipo": "despesa", "descricao": "Cesta", "valor": 200, "dia": 3, "inicio": "2026-01", "categoria": "c-mercado"}]
        self.abrir_cats(base(lancamentos=lanc, recorrencias=rec))
        self.clicar('[data-a="categoria"][data-id="c-mercado"]')
        self.assertEqual(self.folha(), "Editar categoria")
        self.assertIn("2 lançamentos usam esta categoria.", self.folha_texto())
        self.preencher("#cat-nome", "Supermercado")
        self.clicar('.folha [data-a="cat-cor"][data-v="#F2C14E"]')
        self.clicar('[data-a="cat-salvar"]:not([data-mais])')
        c = next(x for x in self.dados()["categorias"] if x["id"] == "c-mercado")
        self.assertEqual((c["nome"], c["cor"]), ("Supermercado", "#F2C14E"))
        self.assertEqual(self.esperar_aviso("Categoria"), "Categoria salva")

    def test_apagar_categoria_deixa_os_lancamentos_sem_categoria(self):
        lanc = [{"id": "m1", "tipo": "despesa", "descricao": "Feira", "valor": 80, "data": "2026-11-01", "pago": True, "categoria": "c-mercado"},
                {"id": "o1", "tipo": "despesa", "descricao": "Cinema", "valor": 40, "data": "2026-11-01", "pago": True, "categoria": "c-lazer"}]
        rec = [{"id": "r-m", "tipo": "despesa", "descricao": "Cesta", "valor": 200, "dia": 3, "inicio": "2026-01", "categoria": "c-mercado"}]
        self.abrir_cats(base(lancamentos=lanc, recorrencias=rec))
        self.clicar('[data-a="categoria"][data-id="c-mercado"]')
        self.clicar('.folha [data-a="cat-excluir"]')
        self.assertEqual(self.folha(), "Apagar categoria?")
        self.assertIn("Os lançamentos dela ficam sem categoria.", self.folha_texto())
        self.clicar('.folha-pe [data-a="confirmar"]')
        d = self.dados()
        self.assertNotIn("c-mercado", [c["id"] for c in d["categorias"]])
        self.assertEqual([l["categoria"] for l in d["lancamentos"]], ["", "c-lazer"], "só os dela ficam sem categoria")
        self.assertEqual(d["recorrencias"][0]["categoria"], "", "o fixo também")
        self.assertEqual(self.esperar_aviso("Categoria"), "Categoria apagada")

    def test_1_108_novo_fixo_no_fim_e_no_mais_do_meio(self):
        """PADROES.md: o Adicionar do meio, aqui, um fixo (a despesa em Todo mês); o Novo fixo no fim da lista saiu (1.111.1)."""
        self.abrir_caixa(base(bancos=BANCOS, recorrencias=FIXOS))
        # 1.111.1 (o dono: "O + da barra também cria nessas telas. Tiro de todas?" "Sim"): sem o Novo fixo no fim dos fixos
        self.assertEqual(self.conta('#fixos [data-a="fixo-novo"]'), 0)
        self.assertEqual(self.pg.get_attribute("#nav .add", "aria-label"), "Adicionar: novo fixo")
        self.clicar("#nav .add")
        self.assertEqual(self.texto('.folha [data-a="lf-set"][data-k="repete"].on'), "Todo mês")

    def test_fixos_separados_com_o_total_por_mes_e_sem_os_parados(self):
        self.abrir_caixa(base(bancos=BANCOS, recorrencias=FIXOS))
        # 1.157.0 (o dono: "aqui vai virar só fixos, separar recebimentos e gastos em cards diferentes"): um cartão para cada,
        # com o total por mês no título; os de uma vez por ano no cartão deles, com os encerrados no fim
        self.assertEqual(self.texto("#app .cab h1"), "Fixos")
        self.assertEqual(self.conta("#app #categorias"), 0, "as categorias têm a tela delas")
        self.assertEqual(self.js("[...document.querySelectorAll('#app .mais-painel > section.card')].map(c => [c.id, c.querySelector('.mais-head h2').textContent, (c.querySelector('.mais-aside') || {}).textContent || ''])"),
                         [["fixos-rec", "Recebimentos", "R$ 5.000 por mês"], ["fixos", "Gastos", "R$ 1.300 por mês"], ["fixos-ano", "Uma vez por ano", ""]])
        self.assertEqual(self.conta("#app .mais-painel .painel-lead"), 0, "1.163.1 (o dono: \"pode tirar esse texto inutil\"): sem a frase de cima")
        self.assertIn("Todo dia 15 · Banco Azul · Ana · cartão", self.linha("#fixos .banco-row", "Internet"))
        self.assertIn("Todo ano, 1 de fevereiro", self.linha("#fixos-ano .banco-row", "IPTU"))
        self.assertIsNone(self.linha("#app .banco-row", "Academia"), "parou em outubro: sai da lista")
        # (pedido do dono: o encerrado fica no fim, recolhido, e abre num toque)
        self.assertEqual(self.texto('#fixos-ano [data-a="recolher"]'), "Encerrados (1)")
        self.clicar('#fixos-ano [data-a="recolher"]')
        self.assertIn("até out/26", self.linha('#fixos-ano [data-rec="fixos-encerrados"] .banco-row', "Academia"))
        self.clicar('#fixos-ano [data-a="recolher"]')
        self.assertEqual(self.conta('#fixos-ano [data-rec="fixos-encerrados"] .banco-row'), 0, "fecha de novo")

    def test_1_142_o_fixo_da_conta_de_luz_pela_projecao(self):
        """1.142.0 (o dono: "integrei com a conta de luz, mas mostra zero aqui, no caixa mostra a conta de luz"): o fixo de
        R$ 0 ligado à Conta de luz vale o lançamento do mês (a projeção pelo consumo), no valor, nos Gastos e no total;
        sem «R$ -0 por mês»."""
        rec = [{"id": "r-luz", "tipo": "despesa", "descricao": "Luz", "valor": 0.3, "dia": 10, "inicio": "2026-01"}]
        lanc = [{"id": "l-luz", "tipo": "despesa", "descricao": "Luz", "valor": 187.6, "data": "2026-11-10", "pago": False,
                 "recorrencia": "r-luz", "competencia": "2026-11",
                 "obs": "Energia: 40,0 kWh até o dia 2 (R$ 12,51) · projeção do mês: 600,0 kWh (R$ 187,60)"}]
        self.abrir_caixa(base(lancamentos=lanc, recorrencias=rec))
        self.assertIn("R$ 188", self.linha("#fixos .banco-row", "Luz"))
        self.assertIn("projeção", self.linha("#fixos .banco-row", "Luz"))
        self.assertEqual(self.js("document.querySelector('#fixos .mais-aside').textContent"), "R$ 188 por mês")
        # sem o lançamento do mês com a energia: o valor padrão, e o que arredonda para zero sai sem o sinal
        self.abrir_caixa(base(recorrencias=rec))
        self.assertIn("padrão", self.linha("#fixos .banco-row", "Luz"))
        self.assertEqual(self.js("document.querySelector('#fixos .mais-aside').textContent"), "R$ 0 por mês", "sem o «R$ -0»")

    def test_1_143_1_o_valor_da_luz_travado(self):
        """1.143.1 (o dono: "se a despesa é de luz e tá configurado para sincronizar automaticamente, aqui deve bloquear o
        valor"): com a Conta de luz ligada, o valor deste mês do fixo dela não se escreve até ser pago; marcado como pago,
        abre; A pagar de novo, volta o do mês; o Todos os meses não leva a projeção para o valor padrão."""
        rec = [{"id": "r-luz", "tipo": "despesa", "descricao": "Luz", "valor": 0.3, "dia": 10, "inicio": "2026-01"}]
        lanc = [{"id": "l-luz", "tipo": "despesa", "descricao": "Luz", "valor": 187.6, "data": "2026-11-10", "pago": False,
                 "recorrencia": "r-luz", "competencia": "2026-11",
                 "obs": "Energia: 40,0 kWh até o dia 2 (R$ 12,51) · projeção do mês: 600,0 kWh (R$ 187,60)"}]
        self.addCleanup(lambda: self.js("(T.S.luzFixo = '', true)"))
        abrir = lambda lid: (self.js("(T.abrirLancamento(a), true)", lid), self.esperar())
        trava = lambda: self.js("(e => e.readOnly)(document.querySelector('#lf-valor'))")
        # sem a Conta de luz ligada: o valor se escreve como sempre
        self.abrir_caixa(base(lancamentos=lanc, recorrencias=rec))
        self.js("(T.S.luzFixo = '', true)")
        abrir("l-luz")
        self.assertFalse(trava())
        self.assertEqual(self.conta(".folha .lf-luz"), 0)
        self.js("(T.fecharFolha(), true)")
        self.esperar()
        # ligada: travado, com o porquê
        self.js("(T.S.luzFixo = 'r-luz', true)")
        abrir("l-luz")
        self.assertTrue(trava())
        self.assertEqual(self.conta(".folha .pref.travado"), 1)
        self.assertIn("Vem do consumo de energia", self.texto(".folha .lf-luz .ajuda"))
        self.assertEqual(self.js("document.querySelector('#lf-valor').value"), "187,60")
        # Pago: abre para pôr o valor da conta; A pagar de novo: volta o do mês
        self.clicar('.folha [data-a="lf-pago"][data-v="1"]')
        self.assertFalse(trava())
        self.digitar("#lf-valor", "21040")
        self.assertEqual(self.js("T.LF.valor"), 210.4)
        self.clicar('.folha [data-a="lf-pago"][data-v=""]')
        self.assertTrue(trava())
        self.assertEqual(self.js("T.LF.valor"), 187.6)
        # Todos os meses travado: o valor padrão do fixo fica, a projeção do mês também
        self.clicar('.folha-pe [data-a="lf-salvar"][data-v="todos"]')
        d = self.dados()
        self.assertEqual(next(r for r in d["recorrencias"] if r["id"] == "r-luz")["valor"], 0.3)
        self.assertEqual(next(x for x in d["lancamentos"] if x["id"] == "l-luz")["valor"], 187.6)
        # no começo do mês a projeção é zero: travado, salva mesmo assim (o consumo põe o valor depois)
        abrir("l-luz")
        self.js("(T.LF.valor = 0, T.LF.descricao = 'Luz de casa', true)")
        self.clicar('.folha-pe [data-a="lf-salvar"][data-v="este"]')
        self.esperar()
        self.assertEqual(self.js("JSON.stringify(T.LF.erros)"), "{}", "sem o Coloque o valor")
        self.assertEqual(next(x for x in self.dados()["lancamentos"] if x["id"] == "l-luz")["descricao"], "Luz de casa")
        # pago com o valor da conta
        abrir("l-luz")
        self.clicar('.folha [data-a="lf-pago"][data-v="1"]')
        self.digitar("#lf-valor", "19990")
        self.clicar('.folha-pe [data-a="lf-salvar"][data-v="este"]')
        x = next(x for x in self.dados()["lancamentos"] if x["id"] == "l-luz")
        self.assertEqual((x["valor"], x["pago"]), (199.9, True))
        abrir("l-luz")
        self.assertFalse(trava(), "pago: o consumo não muda mais")
        self.js("(T.fecharFolha(), true)")
        self.esperar()
        # 1.144.1 (o dono: "ainda está deixando alterar o valor… se tá configurado o medidor da luz não deveria deixar alterar o
        # valor"): o mês que vem também (o toque no Fixos abre ele), com a estimativa pelo consumo deste mês
        self.clicar('#fixos [data-a="fixo"][data-id="r-luz"]')
        self.esperar()
        self.assertEqual(self.js("T.LF.competencia"), "2026-12")
        self.assertTrue(trava())
        self.assertEqual(self.js("document.querySelector('#lf-valor').value"), "199,90", "a estimativa: o deste mês")
        self.assertIn("quando o mês começar", self.texto(".folha .lf-luz .ajuda"))
        self.assertIn("O valor vem do consumo de energia.", self.texto(".folha .aviso-fixo"))
        self.assertNotIn("Valor padrão", self.texto(".folha .aviso-fixo"))
        self.clicar('.folha [data-a="lf-pago"][data-v="1"]')
        self.assertFalse(trava(), "pago, abre")
        self.clicar('.folha [data-a="lf-pago"][data-v=""]')
        self.assertTrue(trava())
        self.assertEqual(self.js("T.LF.valor"), 199.9)
        self.js("(T.fecharFolha(), true)")
        self.esperar()
        # um mês que passou e ficou a pagar: travado também
        abrir("v:r-luz:2026-10")
        self.assertTrue(trava())
        self.assertIn("Vem do consumo de energia", self.texto(".folha .lf-luz .ajuda"))
        self.js("(T.fecharFolha(), true)")
        self.esperar()
        # um recebimento com o mesmo fixo não é a conta de luz
        self.assertFalse(self.js("T.luzTravada({id: 'x', tipo: 'receita', recorrencia: 'r-luz', pago: false})"))

    def test_tocar_no_fixo_abre_o_do_proximo_mes(self):
        self.abrir_caixa(base(bancos=BANCOS, recorrencias=FIXOS))
        self.clicar('#fixos [data-a="fixo"][data-id="r-alug"]')
        self.assertEqual(self.folha(), "Despesa")
        self.assertEqual(self.js("[T.LF.competencia, T.LF.data, T.LF.valor]"), ["2026-12", "2026-12-10", 1200])
        self.assertEqual([t.strip() for t in self.textos(".folha-pe .btn")], ["", "Salvar só este mês", "Salvar todos os meses"], "1.135.0: a lixeira na frente")


# ---------------------------------------------------------------------------------------------------------------
class TestIntegracoes(TelaMais):
    def abrir_int(self, d=None, bens=None):
        self.abrir(d or base(bancos=BANCOS, investimentos=[INV_CDB]), ui={"tab": "mais", "maisTela": "config", "maisAba": "integracoes"}, bens=bens)
        self.carregou()

    def guardou(self):
        """Espera o campo da Conta de luz ser guardado (250 ms depois do change) e o pedido voltar: o «Guardado» que chega
        depois passa por cima do aviso que o teste lê."""
        self.pg.wait_for_function("!window.GERENCIA_TESTE.enT")
        self.pg.evaluate("async () => { try { await window.GERENCIA_TESTE.enPedido; } catch (e) { /* ok */ } }")
        self.esperar()

    def carregou(self):
        """Espera os cartões das Integrações terminarem de carregar: cada um redesenha a tela (e uma janela aberta) quando
        chega, e um redesenho no meio de um fill do Playwright perde o que foi escrito (a senha que voltava «Nenhum»)."""
        self.pg.wait_for_function("""(() => { const S = window.GERENCIA_TESTE.S;
          return !S.usoPedido && !S.iaPedido && !S.senhasPedido && !S.energiaPedido && !S.cotacoesPedido && !S.cambioPedido
            && !S.avisoPedido && !S.emailsPedido; })()""")
        self.esperar()

    def test_desligar_usar_ia_some_com_os_botoes_de_ia(self):
        self.abrir_int()
        self.clicar('#ia [data-a="ajuste"][data-k="ia"]')
        self.assertFalse(self.dados()["ajustes"]["ia"])
        self.assertEqual(self.conta("#app .sync"), 0, "1.111.0: sem a linha «IA desligada» embaixo do título")
        self.assertIn("A IA lê as faturas e os recibos, ouve você, conversa e atualiza os saldos e os preços das dicas.", self.texto("#ia"))
        self.assertEqual((self.conta("#uso-ia"), self.conta("#ia-ent")), (0, 0), "somem o Uso da IA e a escolha da IA")
        self.ir("caixa")
        self.clicar('#nav [data-a="novo"]')
        self.assertEqual(self.folha(), "Nova despesa")
        self.assertEqual(self.conta(".imp-tile"), 0, "sem Colar mensagem, Fatura e Digitalizar")
        self.clicar('.folha-cab [data-a="fechar"]')
        self.ir("inicio")
        self.clicar('#nav [data-a="novo"]')
        self.assertFalse(self.visivel('.escolhas [data-a="ia"]'), "Ler com IA some do Adicionar")

    # ---- a Memória da IA (1.84.0): o cartão em Integrações, logo depois do IA; uma memória só, compartilhada por todos os apps
    def test_memoria_da_ia(self):
        self.abrir()
        self.ir_mais("config", "integracoes")
        self.pg.wait_for_selector("#memoria-ia .mem-lista .senha-l")
        ids = self.js("[...document.querySelectorAll('#app section.card, #tela section.card, section.card')].map(s => s.id)")
        self.assertEqual(ids.index("memoria-ia"), ids.index("ia") + 1, ids)
        self.assertEqual(self.texto("#memoria-ia h2"), "Memória da IA")
        self.assertEqual(self.texto("#memoria-ia .painel-lead"), "O que você escreve aqui a IA lembra em toda conversa, em todos os apps.")
        self.assertEqual(self.js("[document.querySelectorAll('#memoria-ia .mais-head svg').length > 0, document.querySelectorAll('#memoria-ia .lbl svg').length, [...document.querySelectorAll('#memoria-ia .btn')].every(b => b.querySelector('svg'))]"), [True, 1, True])
        self.assertEqual(self.js("[...document.querySelectorAll('#memoria-ia .senha-l')].map(l => l.querySelector('b').textContent)"), ["Padaria é sempre da categoria Alimentação"])
        self.assertIn("GerencIA · Ana", self.texto("#memoria-ia .senha-l small"))
        self.preencher("#mem-texto", "A feira da casa é sempre no sábado de manhã, e o pão é o da padaria da esquina, nunca o do mercado")
        self.assertTrue(self.js("(() => { const t = document.querySelector('#mem-texto'); return t.scrollHeight <= t.clientHeight + 1 && t.offsetHeight > 60; })()"), "o campo cresce com o texto, sem rolagem dentro dele")
        self.preencher("#mem-texto", "A feira é no sábado")
        self.clicar('#memoria-ia [data-a="mem-add"]')
        self.pg.wait_for_function("document.querySelectorAll('#memoria-ia .senha-l').length === 2")
        self.assertEqual(self.pg.input_value("#mem-texto"), "", "o campo fica vazio para a próxima")
        self.clicar('#memoria-ia [data-a="mem-del"]')
        self.pg.wait_for_function("document.querySelectorAll('#memoria-ia .senha-l').length === 1")
        self.assertEqual(self.js("document.querySelector('#memoria-ia .senha-l b').textContent"), "A feira é no sábado")
        caixa = self.js("[Math.round(document.querySelector('#mem-texto').getBoundingClientRect().height), Math.round(document.querySelector('.mem-salvar').getBoundingClientRect().height)]")
        self.assertEqual(caixa[0], caixa[1], "o campo e o botão com a mesma altura")
        self.assertTrue(self.js("document.documentElement.scrollWidth <= window.innerWidth"), "nada passa da largura")
        # a memória é da IA: com Usar IA desligado, o cartão some
        self.js("(T.S.d.ajustes.ia = false, T.render(), true)")
        self.assertEqual(self.js("document.querySelectorAll('#memoria-ia').length"), 0)

    # ---- Senhas dos PDFs (as senhas ficam no servidor; a tela só vê o nome e o fim escondido)
    def senhas(self):
        return self.js("[...document.querySelectorAll('#senhas-pdf .senha-l')].map(l => [l.querySelector('b').textContent, l.querySelector('small').textContent])")

    def janela_fechada(self):
        """Espera a janela fechar e o Voltar que ela deu no histórico chegar (antes dele, uma janela nova fecharia junto)."""
        # (até 15 s: a senha vai ao servidor antes de a janela fechar, e o GitHub às vezes demora mais que 5 s)
        self.pg.wait_for_function("() => !window.GERENCIA_TESTE.FOLHA && !(history.state && history.state.g)", timeout=15000)
        self.esperar()

    def abrir_senha(self):
        """Abre a Nova senha e espera o foco ir para o Nome (60 ms depois, no computador): um fill nesse meio-tempo
        escrevia a senha no Nome (o teste da senha que voltava «Nenhum» no GitHub)."""
        self.clicar('#senhas-pdf [data-a="senha-nova"]')
        self.pg.wait_for_function("document.activeElement && document.activeElement.id === 'sn-nome'")

    def nova_senha(self, nome, senha):
        self.abrir_senha()
        self.preencher("#sn-nome", nome)
        self.preencher("#sn-senha", senha)
        self.clicar('#folhas [data-a="senha-salvar"]:not([data-mais])')
        self.janela_fechada()

    def test_1_158_o_preco_a_cada_e_quem_recebe(self):
        """1.158.0 (o dono: "poder configurar a cada quanto tempo vai buscar o preço atualizado e também poder definir quem
        vai ser notificado caso haja alteração de valores"): com a IA, o Buscar o preço a cada (de início, Nunca) e, com
        ele, o Avisar no celular com o Quem recebe e o Testar."""
        self.abrir(base(bancos=BANCOS), ui={"tab": "mais", "maisTela": "config", "maisAba": "integracoes"})
        self.pg.wait_for_selector("#energia .en-cada")
        self.carregou()
        self.assertEqual(self.textos('#energia [data-a="en-cada"]'), ["Nunca", "7 dias", "15 dias", "30 dias", "Outro"])
        self.assertEqual(self.textos('#energia [data-a="en-cada"].on'), ["Nunca"])
        self.assertEqual(self.conta('#energia [data-k="en_aviso"]'), 0, "sem o A cada, sem o aviso")
        self.clicar('#energia [data-a="en-cada"][data-v="15"]')
        self.pg.wait_for_selector('#energia [data-k="en_aviso"]')
        self.assertEqual(self.dados()["ajustes"]["en_cada"], 15)
        self.assertEqual(self.pg.locator('#energia [data-k="en_aviso"]').get_attribute("aria-checked"), "false", "o aviso começa desligado")
        self.clicar('#energia [data-k="en_aviso"]')
        self.pg.wait_for_selector('#energia .sub-op .sub-op .quem-p, #energia .sub-op .sub-op .nota')
        self.assertTrue(self.dados()["ajustes"]["en_aviso"])
        self.assertEqual(self.conta('#energia [data-a="aviso-testar"][data-v="energia"]'), 1, "o Testar manda o aviso da luz")
        self.clicar('#energia [data-a="en-cada"][data-v="0"]')
        self.pg.wait_for_function("!document.querySelector('#energia [data-k=\"en_aviso\"]')")
        self.assertEqual(self.dados()["ajustes"]["en_cada"], 0)
        self.abrir(base(bancos=BANCOS, ajustes={"ia": False}), ui={"tab": "mais", "maisTela": "config", "maisAba": "integracoes"})
        self.pg.wait_for_selector("#energia #en-preco")
        self.assertEqual(self.conta("#energia .en-cada"), 0, "sem a IA, a busca não existe")

    def test_1_164_procurar_os_beneficios_sozinho(self):
        """1.164.0 (o dono: "Onde configuro a busca automática a cada x tempo e para quem vai os novos benefícios via
        notificação?"): em Opções › Benefícios, o Procurar sozinho (de início, desligado); ligado, o Horário, o A cada (7, 15
        ou 30 dias) e Quem recebe, num quadro recuado; sem a IA, o cartão some."""
        self.abrir(base(bancos=BANCOS), ui={"tab": "mais", "maisTela": "config", "maisAba": "opcoes"})
        self.pg.wait_for_selector("#op-ben")
        chave = self.pg.locator('#op-ben [data-k="ben_auto"]')
        self.assertEqual(chave.get_attribute("aria-checked"), "false", "de início, desligado")
        self.assertEqual(self.conta("#op-ben [data-ben-hora]"), 0)
        self.clicar('#op-ben [data-k="ben_auto"]')
        self.pg.wait_for_selector("#op-ben [data-ben-hora]")
        self.assertTrue(self.dados()["ajustes"]["ben_auto"])
        self.assertEqual(self.textos('#op-ben [data-a="ben-dias"]'), ["7 dias", "15 dias", "30 dias", "Outro"])
        self.assertEqual(self.textos('#op-ben [data-a="ben-dias"].on'), ["30 dias"])
        self.clicar('#op-ben [data-a="ben-dias"][data-v="7"]')
        self.pg.wait_for_function("() => document.querySelector('#op-ben [data-a=\"ben-dias\"][data-v=\"7\"]').classList.contains('on')")
        self.assertEqual(self.dados()["ajustes"]["ben_dias"], 7)
        self.pg.select_option("#op-ben [data-ben-hora]", "21:30")
        self.pg.locator("#op-ben [data-ben-hora]").dispatch_event("change")
        self.pg.wait_for_function("() => true")
        self.esperar()
        self.assertEqual(self.dados()["ajustes"]["ben_hora"], "21:30")
        self.assertEqual(self.conta('#op-ben [data-a="aviso-testar"][data-v="beneficios"]'), 1, "o Testar manda o aviso dos benefícios")
        self.abrir(base(bancos=BANCOS, ajustes={"ia": False}), ui={"tab": "mais", "maisTela": "config", "maisAba": "opcoes"})
        self.pg.wait_for_selector("#op-caixa, #op-invest, #perda-bens")
        self.assertEqual(self.conta("#op-ben"), 0, "sem a IA, o Procurar sozinho não existe")

    def test_1_201_avisar_da_conta_que_vence(self):
        """1.201.0 (GE-R41, "todas as ideias"): em Opções › Fluxo de caixa, o Avisar no celular (de início, desligado): o Horário e os dias
        antes em botões, com o Outro, e Quem recebe, num quadro recuado."""
        self.abrir(base(bancos=BANCOS), ui={"tab": "mais", "maisTela": "config", "maisAba": "opcoes"})
        self.pg.wait_for_selector("#op-caixa")
        aj = lambda *ks: [self.dados()["ajustes"][k] for k in ks]  # noqa: E731
        on = lambda acao: self.textos(f'#op-caixa [data-a="{acao}"].on')  # noqa: E731
        self.assertEqual(self.pg.locator('#op-caixa [data-k="conta_aviso"]').get_attribute("aria-checked"), "false", "de início, desligado")
        self.assertEqual(self.conta('#op-caixa [data-a="aviso-hora"], #op-caixa [data-a="aviso-pessoa"]'), 0)
        self.clicar('#op-caixa [data-k="conta_aviso"]')
        self.pg.wait_for_selector('#op-caixa .quem-p.on')
        self.assertEqual(aj("conta_aviso", "conta_aviso_para", "conta_aviso_hora", "conta_aviso_dias"), [True, ["person.ana"], "09:00", 1], "começa com quem está usando")
        self.assertEqual(self.textos('#op-caixa .sub-box .lbl, #op-caixa .sub-box .campo > label'), ["Horário", "Quantos dias antes", "Quem recebe"])
        # o horário
        self.assertEqual(self.textos('#op-caixa [data-a="aviso-hora"]'), ["08:00", "09:00", "12:00", "18:00", "Outro"])
        self.assertEqual((on("aviso-hora"), self.conta('#op-caixa select[data-aviso-hora]')), (["09:00"], 0))
        self.clicar('#op-caixa [data-a="aviso-hora"][data-v="18:00"]')
        self.assertEqual((on("aviso-hora"), aj("conta_aviso_hora")), (["18:00"], ["18:00"]))
        self.clicar('#op-caixa [data-a="aviso-hora"]:last-child')
        self.assertEqual((on("aviso-hora"), aj("conta_aviso_hora"), self.pg.locator('#op-caixa select[data-aviso-hora]').input_value()), (["Outro"], ["20:00"], "20:00"))
        self.pg.select_option('#op-caixa select[data-aviso-hora]', "06:30")
        self.esperar()
        self.assertEqual((on("aviso-hora"), aj("conta_aviso_hora")), (["Outro"], ["06:30"]))
        self.clicar('#op-caixa [data-a="aviso-hora"].on')
        self.assertEqual(aj("conta_aviso_hora"), ["06:30"], "tocar no Outro de novo não muda o horário")
        self.js("(T.S.d.ajustes.conta_aviso_hora = '07:15', T.render(), true)")
        self.assertEqual((on("aviso-hora"), self.pg.locator('#op-caixa select[data-aviso-hora]').input_value()), (["Outro"], "07:15"), "o que veio do CorrerIA entra na caixa")
        self.clicar('#op-caixa [data-a="aviso-hora"][data-v="08:00"]')
        self.assertEqual((aj("conta_aviso_hora"), self.conta('#op-caixa select[data-aviso-hora]')), (["08:00"], 0))
        # quantos dias antes
        self.assertEqual((self.textos('#op-caixa [data-a="conta-dias"]'), on("conta-dias")), (["No dia", "1 dia", "2 dias", "3 dias", "5 dias", "Outro"], ["1 dia"]))
        self.clicar('#op-caixa [data-a="conta-dias"][data-v="0"]')
        self.assertEqual((on("conta-dias"), aj("conta_aviso_dias")), (["No dia"], [0]))
        self.esperar_aviso("No dia")
        self.clicar('#op-caixa [data-a="conta-dias"]:last-child')
        campo = self.pg.locator('#op-caixa [data-outro-dias]')
        self.assertEqual((on("conta-dias"), campo.input_value(), campo.get_attribute("aria-label"), self.texto('#op-caixa .outro-n')), (["Outro"], "10", "Quantos dias antes", "dias antes"))
        for v, fica, aviso in (("31", 10, "Use de 1 a 30 dias."), ("0", 10, "Use de 1 a 30 dias."), ("7", 7, "7 dias antes"), ("1", 1, "1 dia antes")):
            with self.subTest(dias=v):
                campo.fill(v)
                campo.dispatch_event("change")
                self.esperar_aviso(aviso)
                self.assertEqual(aj("conta_aviso_dias"), [fica])
        self.assertEqual((on("conta-dias"), self.conta('#op-caixa [data-outro-dias]')), (["1 dia"], 0), "o número de um dos botões marca o botão")
        # quem recebe e o Testar
        self.clicar('#op-caixa [data-a="aviso-pessoa"][data-v="person.beto"]')
        self.assertEqual(aj("conta_aviso_para", "inv_aviso_para"), [["person.ana", "person.beto"], []])
        self.assertEqual(self.conta('#op-caixa [data-a="aviso-testar"][data-v="contas"]:not([disabled])'), 1)
        self.clicar('#op-caixa [data-k="conta_aviso"]')
        self.assertEqual((aj("conta_aviso"), self.conta('#op-caixa .sub-op')), ([False], 0))

    def test_1_201_avisar_do_investimento_que_vence(self):
        """1.201.0 (GE-R03): em Opções › Investimentos, a chave com o Quem recebe; os dias e a hora são fixos, ditos na frase."""
        self.abrir(base(bancos=BANCOS), ui={"tab": "mais", "maisTela": "config", "maisAba": "opcoes"})
        self.pg.wait_for_selector("#op-invest")
        self.assertIn("Os investimentos que vencem: 7 dias antes e no dia, às 9h.", self.texto("#op-invest"))
        self.assertEqual(self.conta('#op-invest .sub-op'), 0, "de início, desligado")
        self.clicar('#op-invest [data-k="inv_aviso"]')
        self.pg.wait_for_selector('#op-invest .quem-p.on')
        self.assertEqual([self.dados()["ajustes"][k] for k in ("inv_aviso", "inv_aviso_para", "conta_aviso", "conta_aviso_para")], [True, ["person.ana"], False, []])
        self.assertEqual(self.textos('#op-invest .sub-box .campo > label, #op-invest .sub-box .lbl'), ["Quem recebe"])
        self.clicar('#op-invest [data-a="aviso-pessoa"][data-v="person.ana"]')
        self.assertEqual(self.dados()["ajustes"]["inv_aviso_para"], [])
        self.assertEqual(self.conta('#op-invest [data-a="aviso-testar"][data-v="investimentos"]'), 1)

    def test_1_101_conta_de_luz_pelo_consumo(self):
        """1.101.0: o cartão Conta de luz: o fixo, o medidor, o preço do kWh (pela IA ou escrito) e o percentual a mais; ligado,
        mostra os dois, o que já deu até hoje e a projeção do mês."""
        fixo = {"id": "r-luz", "tipo": "despesa", "descricao": "Conta de luz", "valor": 200, "dia": 10, "inicio": "2026-01"}
        self.abrir(base(bancos=BANCOS, recorrencias=[fixo]), ui={"tab": "mais", "maisTela": "config", "maisAba": "integracoes"})
        self.pg.wait_for_selector("#energia #en-fixo")
        self.carregou()
        self.assertEqual(self.texto("#energia h2"), "Conta de luz")
        self.assertEqual(self.pg.locator("#energia .sw").get_attribute("aria-checked"), "false")
        self.clicar('#energia [data-a="en-ligar"]')
        self.pg.wait_for_function("document.body.innerText.includes('Antes de ligar, escolha o fixo')")
        self.pg.select_option("#en-fixo", "r-luz")
        self.pg.wait_for_function("document.querySelector('#en-fixo').value === 'r-luz'")
        self.pg.select_option("#en-sensor", "sensor.energia_da_casa")
        self.pg.wait_for_function("document.querySelector('#en-sensor').value === 'sensor.energia_da_casa'")
        self.guardou()
        self.assertEqual(self.conta("#en-conta"), 0)
        # com a IA, o preço vem da busca (e continua um campo que se pode mudar)
        self.clicar('#energia [data-a="en-buscar"]')
        self.pg.wait_for_function("document.body.innerText.includes('Diga a cidade')")
        self.pg.fill("#en-onde", "Cidade Exemplo, EX")
        self.clicar('#energia [data-a="en-buscar"]')
        self.pg.wait_for_function("document.querySelector('#en-preco').value === '0,98'")
        self.assertIn("Distribuidora Exemplo · bandeira verde", self.texto("#en-tarifa"))
        self.pg.fill("#en-extra", "20")
        self.pg.dispatch_event("#en-extra", "change")
        self.guardou()  # o campo é guardado 250 ms depois e a tela é redesenhada: só então o toque no Ligar
        self.clicar('#energia [data-a="en-ligar"]')
        self.pg.wait_for_selector("#en-conta", timeout=15000)
        self.assertEqual(self.pg.locator("#energia .sw").get_attribute("aria-checked"), "true")
        rotulos = self.js("[...document.querySelectorAll('#en-conta span')].map(x => x.textContent.replace(/ \\(dia \\d+\\)/, ''))")
        self.assertEqual(rotulos, ["Até hoje", "Projeção do mês"], "os dois à vista")
        self.assertEqual(self.texto("#en-atual").replace("\xa0", " "), "R$ 141,12")
        self.assertRegex(self.texto("#en-proj").replace("\xa0", " "), r"^R\$ [\d.]+,\d\d$")
        caixas = [self.pg.locator(f"#en-conta > div:nth-child({i})").bounding_box() for i in (1, 2)]
        self.assertEqual(round(caixas[0]["width"]), round(caixas[1]["width"]))
        self.assertEqual(round(self.pg.locator('#energia [data-a="en-atualizar"]').bounding_box()["height"]), 50)
        self.assertFalse(self.pg.evaluate("document.documentElement.scrollWidth > innerWidth"))
        # sem a IA: sem a busca, o campo livre
        self.abrir(base(bancos=BANCOS, recorrencias=[fixo], ajustes={"ia": False}), ui={"tab": "mais", "maisTela": "config", "maisAba": "integracoes"})
        self.pg.wait_for_selector("#energia #en-preco")
        self.assertEqual((self.conta('#energia [data-a="en-buscar"]'), self.conta("#en-onde")), (0, 0))
        self.pg.fill("#en-preco", "1,05")
        self.pg.dispatch_event("#en-preco", "change")
        self.guardou()
        self.assertEqual(self.pg.evaluate("document.querySelector('#toast').textContent"), "Guardado")

    def test_1_133_1_fixo_criado_depois_aparece_na_conta_de_luz(self):
        """1.133.1: o Fixo (a conta de luz) lista os fixos de agora: um fixo criado com as Configurações já abertas aparece,
        pelo nome; uma receita e um que acabou, não."""
        self.abrir(base(bancos=BANCOS), ui={"tab": "mais", "maisTela": "config", "maisAba": "integracoes"})
        self.pg.wait_for_selector("#energia #en-fixo")
        self.carregou()
        self.assertEqual(self.js("[...document.querySelectorAll('#en-fixo option')].map(o => o.textContent)"), ["Escolha"])
        novos = [{"id": "r-luz", "tipo": "despesa", "descricao": "Luz Exemplo", "valor": 0.01, "dia": 10, "inicio": "2026-01"},
                 {"id": "r-agua", "tipo": "despesa", "descricao": "Água", "valor": 80, "dia": 5, "inicio": "2026-01"},
                 {"id": "r-sal", "tipo": "receita", "descricao": "Salário", "valor": 5000, "dia": 5, "inicio": "2026-01"},
                 {"id": "r-velho", "tipo": "despesa", "descricao": "Aluguel antigo", "valor": 900, "dia": 1, "inicio": "2000-01", "fim": "2001-01"}]
        self.js("T.persistir(d => { d.recorrencias.push(...a); })", novos)
        self.esperar()
        self.assertEqual(self.js("[...document.querySelectorAll('#en-fixo option')].map(o => o.textContent)"), ["Escolha", "Água", "Luz Exemplo"])
        self.pg.select_option("#en-fixo", "r-luz")
        # o campo é guardado 250 ms depois e a tela redesenhada: espera aqui, para não cair no meio do teste seguinte
        self.pg.wait_for_function("window.GERENCIA_TESTE.S.energia && window.GERENCIA_TESTE.S.energia.fixo === 'r-luz'")
        self.guardou()
        self.assertEqual(self.pg.locator("#en-fixo").input_value(), "r-luz")

    def test_1_99_cotacoes_da_b3(self):
        """1.99.0: o cartão Cotações da B3: a chave da brapi (só o fim volta), o Atualizar agora e o Tirar a chave; vale sem a IA."""
        papel = dict(INV_CDB, id="p1", tipo="acoes", ticker="BOLA3", qtd=10)
        self.abrir(base(bancos=BANCOS, investimentos=[INV_CDB, papel], ajustes={"ia": False}), ui={"tab": "mais", "maisTela": "config", "maisAba": "integracoes"})
        self.pg.wait_for_selector("#cotacoes #brapi-token")
        self.carregou()
        self.assertEqual(self.texto("#cotacoes h2"), "Cotações da B3")
        self.assertEqual(self.pg.get_attribute("#cotacoes .painel-lead a", "href"), "https://brapi.dev")
        self.clicar('#cotacoes [data-a="cot-salvar"]')
        # o aviso some em 3,2 s: com a máquina ocupada, o texto do aviso (que fica até o próximo) é o que vale
        self.pg.wait_for_function("(document.querySelector('#toast') || {}).textContent?.includes('Cole a chave da brapi')")
        self.pg.fill("#brapi-token", "chave-de-teste-abcd")
        self.js("(T.render(), true)")  # 1.133.1: outro cartão que termina de carregar redesenha a tela; a chave colada fica
        self.assertEqual(self.pg.locator("#brapi-token").input_value(), "chave-de-teste-abcd")
        self.clicar('#cotacoes [data-a="cot-salvar"]')
        self.pg.wait_for_selector("#cot-status")
        self.assertEqual(self.texto("#cot-status"), "Chave ••••abcd · 1 investimento com código · toque em Atualizar agora")
        self.assertNotIn("chave-de-teste", self.pg.inner_text("#cotacoes"))
        caixas = [self.pg.locator(f'#cotacoes [data-a="{a}"]').bounding_box() for a in ("cot-atualizar", "cot-apagar")]
        self.assertEqual((round(caixas[0]["height"]), round(caixas[0]["width"])), (round(caixas[1]["height"]), round(caixas[1]["width"])))
        self.clicar('#cotacoes [data-a="cot-atualizar"]')
        self.pg.wait_for_function("document.querySelector('#cot-status').textContent.includes('atualizado em')")
        self.clicar('#cotacoes [data-a="cot-apagar"]')
        self.pg.wait_for_selector("#cotacoes #brapi-token")
        self.carregou()
        self.assertFalse(self.pg.evaluate("document.documentElement.scrollWidth > innerWidth"))

    def test_senhas_dos_pdfs_comeca_vazio_e_some_sem_ia(self):
        self.abrir_int()
        self.pg.wait_for_selector("#senhas-pdf .nota")
        self.assertEqual(self.texto("#senhas-pdf h2"), "Senhas dos PDFs")
        self.assertEqual(self.texto("#senhas-pdf .nota"), "Nenhuma senha cadastrada.")
        self.assertEqual(self.conta('#senhas-pdf [data-a="senha-nova"]'), 1)
        self.abrir(base(bancos=BANCOS, ajustes={"ia": False}), ui={"tab": "mais", "maisTela": "config", "maisAba": "integracoes"})
        self.assertEqual(self.conta("#senhas-pdf"), 0, "sem a IA, as senhas não servem para nada")

    def test_1_127_1_a_senha_fecha_e_o_nome_nao(self):
        """1.127.1 (o dono, na Nova senha: "opcao de fechar tudo e de retrair aqui"; à pergunta, "Todos menos o nome")."""
        self.abrir_int()
        self.abrir_senha()
        self.assertEqual(self.conta('.folha .campo:has(#sn-nome).dobra-c'), 0, "o nome do que se cria não fecha")
        self.preencher("#sn-senha", "12345")
        self.clicar('.folha .campo:has(#sn-senha) > label')
        self.assertEqual(self.conta('.folha .campo:has(#sn-senha).shut'), 1)
        self.assertEqual(self.texto('.folha .campo:has(#sn-senha) > label .fl-val'), "· ••••", "a senha nunca aparece")
        # 1.157.0 (o dono: "se tem expandir, o abrir tudo e fechar DEVE APARECER SEMPRE"): com um campo só, o botão aparece
        self.assertEqual(self.js("[...document.querySelectorAll('.folha .dobrar-tudo')].filter(b => b.offsetParent).map(b => b.getAttribute('aria-label') || b.textContent.trim())"),
                         ["Abrir tudo"], "um campo só, fechado: o Abrir tudo")
        self.clicar('.folha .campo:has(#sn-senha) > label')  # aberto de novo (o aparelho lembra, e os outros testes escrevem nele)
        self.assertEqual(self.conta('.folha .campo:has(#sn-senha).shut'), 0)

    def test_cadastrar_senha_mostra_so_o_fim(self):
        self.abrir_int()
        self.abrir_senha()
        self.assertEqual(self.folha(), "Nova senha")
        self.pg.wait_for_function("document.activeElement && document.activeElement.id === 'sn-nome'")
        self.preencher("#sn-nome", "CPF da Ana")
        self.preencher("#sn-senha", "12345")
        self.clicar('#folhas [data-a="senha-salvar"]:not([data-mais])')
        self.janela_fechada()
        self.assertEqual(self.esperar_aviso("Senha guardada"), "Senha guardada")
        self.assertEqual(self.senhas(), [["CPF da Ana", "••••45"]])
        self.assertNotIn("12345", self.js("document.body.innerHTML"), "a senha nunca vai para a tela")
        self.nova_senha("Beto", "987")
        self.assertEqual(self.senhas(), [["CPF da Ana", "••••45"], ["Beto", "••••"]], "curta: nada à mostra")
        self.assertEqual(self.cortados("#senhas-pdf .senha-l b"), [])

    def test_1_163_adicionar_e_abrir_outro_na_nova_senha(self):
        """1.163.0 (o PADROES.md, «Adicionar e abrir outro»: vale em toda janela que cria): a Nova senha guarda e fica aberta,
        limpa, sem entrada nova no histórico; o Adicionar verde depois fecha."""
        self.abrir_int()
        self.abrir_senha()
        self.assertEqual(self.textos('#folhas .folha-pe .btn'), ["Adicionar e abrir outro", "Adicionar"])
        h = self.js("history.length")
        self.preencher("#sn-nome", "CPF da Ana")
        self.preencher("#sn-senha", "12345")
        self.clicar('#folhas [data-a="senha-salvar"][data-mais]')
        self.assertEqual(self.esperar_aviso("Adicionado. Pode adicionar o próximo."), "Adicionado. Pode adicionar o próximo.")
        self.assertEqual((self.folha(), self.pg.input_value("#sn-nome"), self.pg.input_value("#sn-senha"), self.js("history.length")),
                         ("Nova senha", "", "", h), "a janela fica, limpa, sem entrada a mais")
        self.assertEqual(self.senhas(), [["CPF da Ana", "••••45"]])
        self.preencher("#sn-nome", "Beto")
        self.preencher("#sn-senha", "98765")
        self.clicar('#folhas [data-a="senha-salvar"]:not([data-mais])')
        self.janela_fechada()
        self.assertEqual(self.senhas(), [["CPF da Ana", "••••45"], ["Beto", "••••65"]])

    def test_sem_senha_nao_salva_e_o_aviso_sai_ao_digitar(self):
        self.abrir_int()
        self.abrir_senha()
        self.preencher("#sn-nome", "CPF da Ana")
        self.clicar('#folhas [data-a="senha-salvar"]:not([data-mais])')
        self.assertEqual(self.texto("#folhas .msg-erro"), "Digite a senha.")
        self.assertEqual(self.folha(), "Nova senha", "continua aberta")
        self.assertEqual(self.pg.input_value("#sn-nome"), "CPF da Ana", "o nome não se perde")
        self.digitar("#sn-senha", "1")
        self.assertEqual(self.conta("#folhas .msg-erro"), 0, "ao digitar, o aviso sai")
        self.assertEqual(self.js("document.activeElement.id"), "sn-senha", "sem perder o cursor")
        self.assertEqual(self.senhas(), [])

    def test_erro_do_servidor_aparece_na_janela(self):
        self.abrir_int()
        self.trocar_api("senhaNova", "async () => { throw new Error('Já são 20 senhas. Apague uma antes.'); }")
        self.abrir_senha()
        self.preencher("#sn-senha", "12345")
        self.clicar('#folhas [data-a="senha-salvar"]:not([data-mais])')
        self.pg.wait_for_selector("#folhas .msg-erro")
        self.assertEqual(self.texto("#folhas .msg-erro"), "Já são 20 senhas. Apague uma antes.")

    def test_apagar_senha(self):
        self.abrir_int()
        self.nova_senha("CPF da Ana", "12345")
        self.nova_senha("Beto", "98765")
        self.clicar('#senhas-pdf [data-a="senha-apagar"]', 1)
        self.esperar_aviso("Senha apagada")
        self.assertEqual(self.senhas(), [["CPF da Ana", "••••45"]])
        self.assertEqual(self.js("document.querySelector('#senhas-pdf [data-a=\"senha-apagar\"]').getAttribute('aria-label')"), "Apagar a senha CPF da Ana")

    def test_voltar_do_celular_fecha_a_nova_senha_e_fica_nas_integracoes(self):
        self.abrir_int()
        self.abrir_senha()
        self.preencher("#sn-senha", "12345")
        self.voltar()
        # 1.110.0 (o PADROES.md, «Mudanças sem salvar»): mudou, o Voltar pergunta antes, e a janela fica
        self.assertEqual(self.js("document.querySelectorAll('.sair-fundo').length"), 1, "Salvar as mudanças?")
        self.assertEqual(self.niveis(), 1, "a janela continua aberta")
        # 1.113.1 (o PADROES.md; o dono: "O voltar deve fechar a tela"): o Voltar de novo, com a pergunta aberta, fecha a
        # janela sem salvar
        self.voltar()
        self.assertEqual((self.js("document.querySelectorAll('.sair-fundo').length"), self.niveis()), (0, 0), "o Voltar de novo fecha a janela")
        # o X com mudança também pergunta; o Descartar fecha sem salvar
        self.abrir_senha()
        self.preencher("#sn-senha", "12345")
        self.clicar('.folha-cab [data-a="fechar"]')
        self.clicar('[data-a="sair-descartar"]')
        self.assertEqual(self.niveis(), 0, "Descartar fecha a janela")
        self.assertEqual((self.js("T.S.ui.maisTela"), self.js("T.S.ui.maisAba")), ("config", "integracoes"), "continua nas Integrações")
        self.assertEqual(self.senhas(), [], "sem salvar")

    def test_salvar_as_mudancas_tocar_fora_continua_e_salvar_salva(self):
        """O PADROES.md, «Mudanças sem salvar»: tocar fora da pergunta continua editando; tocar na caixa da pergunta não
        faz nada; o Salvar dela toca no Salvar da janela."""
        self.abrir_int()
        self.abrir_senha()
        self.preencher("#sn-senha", "12345")
        self.clicar('.folha-cab [data-a="fechar"]')
        self.pg.locator(".sair-caixa h3, .sair-caixa").first.click(position={"x": 5, "y": 5})
        self.esperar()
        self.assertEqual(self.conta(".sair-fundo"), 1, "um toque dentro da caixa não fecha a pergunta")
        self.pg.mouse.click(5, 5)  # fora da pergunta
        self.esperar()
        self.assertEqual((self.conta(".sair-fundo"), self.niveis()), (0, 1), "continua editando, com a janela aberta")
        self.assertEqual(self.pg.input_value("#sn-senha"), "12345")
        self.clicar('.folha-cab [data-a="fechar"]')
        self.clicar('[data-a="sair-salvar"]')
        self.pg.wait_for_function("document.querySelectorAll('#senhas-pdf .senha-l').length === 1")
        self.assertEqual(self.niveis(), 0)

    # ---- CorrerIA (WhatsApp, Claude e Gemini leem e gravam pelas ferramentas)
    def test_correria_comeca_desligado_e_mostra_o_ultimo_uso(self):
        self.abrir_int()
        self.assertEqual(self.texto("#correria h2"), "CorrerIA")
        self.assertIn("Veja e mude as finanças pela Conversa do CorrerIA, pelo WhatsApp ou por outra IA.", self.texto("#correria"))
        self.assertEqual(self.conta("#correria .painel-lead"), 0, "sem o texto de cima (T7)")
        self.assertEqual(self.conta("#correria .status"), 0)
        self.clicar('#correria [data-a="ajuste"][data-k="correria"]')
        self.assertTrue(self.dados()["ajustes"]["correria"])
        self.assertNotRegex(self.texto("#correria"), "Ligad|Desligad|Claude|Gemini")
        self.assertEqual(self.texto("#correria .status"), "Nenhum pedido. Faça um pedido na Conversa do CorrerIA.")
        self.js("(T.S.correriaUltimo = { app: 'CorrerIA', em: new Date(Date.now() - 60000).toISOString() }, T.render(), true)")
        self.assertRegex(self.texto("#correria .status"), r"^CorrerIA perguntou hoje às \d\d:\d\d\.$")
        self.assertFalse(self.js("document.querySelector('#correria .status').classList.contains('manual')"))
        self.js("(T.S.correriaUso = { app: 'Claude', nome: 'lancar', em: new Date().toISOString() }, T.render(), true)")
        self.assertRegex(self.texto("#correria .status"), r"^Claude usou hoje às \d\d:\d\d\.$", "o mais recente")

    def test_correria_sem_a_ia_continua(self):
        self.abrir(base(bancos=BANCOS, ajustes={"ia": False, "correria": True}), ui={"tab": "mais", "maisTela": "config", "maisAba": "integracoes"})
        self.assertEqual(self.conta("#correria"), 1, "as ferramentas não precisam da IA daqui")
        self.assertEqual(self.textos("#correria .status")[-1], "Fotos e PDFs pelo WhatsApp precisam da IA ligada.")

    def test_falar_so_aparece_com_a_ia_ligada(self):
        self.abrir(base(bancos=BANCOS, investimentos=[INV_CDB]))
        self.addCleanup(lambda: self.js("(T.S.voz = null, true)"))
        self.js("(T.S.voz = { pronta: true, nome: 'Fala de teste', opcoes: [] }, T.render(), true)")
        self.assertGreater(self.conta('.cab [data-a="falar"]'), 0, "o microfone no alto")
        self.abrir(base(bancos=BANCOS, investimentos=[INV_CDB], ajustes={"ia": False}))
        self.assertEqual(self.conta('[data-a="falar"]'), 0)

    def test_uso_da_ia_com_hoje_7_dias_e_o_mes(self):
        self.js("(T.S.usoSel = null, true)")
        self.abrir_int()
        self.pg.wait_for_selector("#uso-ia .uso-tile")
        tiles = self.js("[...document.querySelectorAll('#uso-ia .uso-tile')].map(t => [t.querySelector('.uk').textContent, t.querySelector('.v').textContent])")
        self.assertEqual(tiles, [["Hoje", "5"], ["7 dias", "16"], ["Este mês", "38"]])
        self.assertEqual(self.conta("#uso-ia .uso-bar"), 7, "uma barra por dia")
        self.assertEqual(self.conta("#uso-ia .uso-cap"), 0, "o de hoje já está no quadrinho Hoje")
        self.clicar("#uso-ia .uso-bar", 3)
        self.assertEqual(self.js("document.querySelector('#uso-ia .uso-cap').textContent"), "Sex, 30/10: 2 pedidos, 1 com erro.", "tocar num dia mostra o dele")
        # a chamada com erro diz o motivo, embaixo dela
        self.assertEqual(self.js("[...document.querySelectorAll('#uso-ia .uso-ult li')].map(li => (li.querySelector('.uso-motivo') || {}).textContent || '')"),
                         ["", "", "", "", "O Home Assistant recusou o pedido: 429 Too Many Requests: limite de uso atingido"])

    SENSORES = "[...document.querySelectorAll('#sensores > .sub-op > .sub-box.sensor-list .sensor-row code')].map(c => c.textContent)"

    def test_ligar_os_sensores(self):
        self.abrir_int()
        self.assertIn("O que o GerencIA acompanha aparece no Home Assistant, para usar em painéis e automações.", self.texto("#sensores"))
        self.assertEqual(self.conta("#sensores .painel-lead"), 0, "sem o texto de cima (T6)")
        self.assertEqual(self.js(self.SENSORES), [], "desligados: sem a lista")
        self.clicar('#sensores [data-a="ajuste"][data-k="sensores"]')
        self.assertTrue(self.dados()["ajustes"]["sensores"])
        # 1.72.0: como no ResolvIA, Criar sensores e, num quadro embaixo da chave, cada sensor numa linha com o que mostra
        self.assertIn("Criar sensores", self.texto("#sensores"))
        lista = self.js(self.SENSORES)
        self.assertEqual(lista[:3], ["sensor.gerencia_patrimonio", "sensor.gerencia_meu", "sensor.gerencia_terceiros"])
        self.assertIn("binary_sensor.gerencia_conta_vencida", lista)
        # 1.175.0 (sensores.md, SE-GE1 e SE-GE2): o fim do mês e a renda comprometida, depois do que saiu no mês
        i = lista.index("sensor.gerencia_saidas_mes")
        self.assertEqual(lista[i + 1:i + 3], ["sensor.gerencia_saldo_previsto_mes", "sensor.gerencia_renda_comprometida"])
        linhas = self.js("[...document.querySelectorAll('#sensores .sensor-row')].map(r => [r.querySelector('span').textContent, parseFloat(getComputedStyle(r).borderTopWidth)])")
        self.assertTrue(all(t for t, _ in linhas) and linhas[0][1] == 0 and all(b > 0 for _, b in linhas[1:]), linhas)

    # (era bug até a 1.28.0: desligados, a nota do sensor de IA aparecia; ligados, listavam _ia_hoje e _bens mesmo sem a IA e sem o InventarIA)
    def test_sensores_so_falam_dos_que_o_app_cria(self):
        sens = {"corrigir": True, "sensores": True}
        self.abrir_int()
        self.clicar('#sensores [data-a="ajuste"][data-k="sensores"]')
        lista = self.js(self.SENSORES)
        self.assertIn("sensor.gerencia_fatura_banco_azul_beto", lista)
        self.assertIn("sensor.gerencia_ia_hoje", lista)
        self.assertNotIn("sensor.gerencia_bens", lista, "sem o InventarIA, sem o sensor dos bens")
        self.abrir_int(base(bancos=BANCOS, investimentos=[INV_CDB], ajustes=sens), bens=BENS)
        lista = self.js(self.SENSORES)
        self.assertTrue({"sensor.gerencia_ia_hoje", "sensor.gerencia_bens"} <= set(lista), "com o InventarIA, o dos bens")
        self.abrir_int(base(bancos=BANCOS, investimentos=[INV_CDB], ajustes=dict(sens, ia=False)), bens=BENS)
        lista = self.js(self.SENSORES)
        self.assertTrue({"sensor.gerencia_fatura_banco_azul_ana", "sensor.gerencia_fatura_banco_azul_beto", "sensor.gerencia_bens"} <= set(lista), "a fatura de cada cartão")
        self.assertNotIn("sensor.gerencia_ia_hoje", lista, "com a IA desligada, sem o sensor da IA")
        self.assertIn("a fatura do Banco Azul", self.texto("#sensores"))

    # 1.60.0: o nome do sensor da fatura na tela é o mesmo que o servidor cria (acentos, sem pessoa, nome repetido)
    def test_sensor_da_fatura_igual_ao_do_servidor(self):
        import integracao as I
        bancos = [{"id": "b1", "nome": "Banco Ômega", "contas": [{"id": "k-1", "pessoa": "Zé", "cartao": True}, {"id": "k-2", "pessoa": "", "cartao": True},
                                                                 {"id": "k-3", "pessoa": "Ana", "cartao": False}]},
                  {"id": "b2", "nome": "Banco Ômega", "contas": [{"id": "conta-B7", "pessoa": "Zé", "cartao": True}]}]
        self.abrir_int(base(bancos=bancos, ajustes={"corrigir": True, "sensores": True}))
        esperado = [e for e in I.sensores_contas({"bancos": bancos, "lancamentos": [], "recorrencias": []}) if "_fatura_" in e]
        self.assertEqual(esperado, ["sensor.gerencia_fatura_banco_omega_ze", "sensor.gerencia_fatura_banco_omega", "sensor.gerencia_fatura_banco_omega_ze_tab7"])
        self.assertEqual([e for e in self.js(self.SENSORES) if "_fatura_" in e], esperado)

    # (era bug até a 1.28.0: o quadro mandava para Mais › Invest, que não tinha as categorias do InventarIA)
    def test_bens_sem_item_com_valor_nao_manda_para_mais_invest(self):
        vazio = {"ok": True, "hoje": 0, "registrado": 0, "perde_ano": 0, "n": 0, "categorias": [], "comodos": []}
        self.abrir_int(bens=vazio)
        t = self.texto("#bens")
        self.assertIn("R$ 0 em 0 itens do InventarIA no patrimônio.", t)
        self.assertNotIn("perde ou valoriza", t)
        self.ir_mais("config", "opcoes")
        self.assertEqual(self.conta("#perda-bens"), 0, "não há o quadro Valor dos bens por ano")
        self.abrir_int(bens=BENS)
        self.assertIn("Quanto cada categoria perde ou valoriza por ano fica em Opções.", self.texto("#bens"))
        # 1.140.0: o Valor dos bens por ano fica em Configurações › Opções; o Opções do quadro leva até ele
        self.clicar('#bens [data-ancora="perda-bens"]')
        self.assertEqual(self.conta("#perda-bens"), 1)
        self.assertEqual(self.js("T.S.ui.maisAba"), "opcoes")
        self.ir_mais("invest")
        self.assertEqual(self.conta("#perda-bens"), 0, "saiu de Mais › Invest")

    def test_contas_no_cronologia_mostra_quando_foi_usada(self):
        self.abrir_int()
        self.addCleanup(lambda: self.js("(T.S.integracaoUltimo = null, true)"))
        self.assertIn("Nenhum app conectou.", self.texto("#outros-apps"))
        self.js("(T.S.integracaoUltimo = { app: 'CronologIA', em: '2026-11-02T09:15:00-03:00' }, T.render(), true)")
        self.assertIn("CronologIA usou hoje às 09:15.", self.texto("#outros-apps"))

    def test_desligar_o_cronologia_esconde_o_estado_da_ligacao(self):
        self.abrir_int()
        self.clicar('#outros-apps [data-a="ajuste"][data-k="integracao"]')
        self.assertFalse(self.dados()["ajustes"]["integracao"])
        t = self.texto("#outros-apps")
        # 1.167.0: o integracao.json serve também o InventarIA: o cartão diz os dois
        self.assertEqual(self.texto("#outros-apps h2"), "Integrações com outros apps")
        self.assertIn("O InventarIA mostra o valor de hoje dos bens", t)
        self.assertIn("O CronologIA, o InventarIA e o OdisseIA usam os dados daqui.", t)
        self.assertIn("O OdisseIA vê só os nomes das assinaturas", t)  # 1.203.0
        self.assertNotIn("Nenhum app conectou.", t)

    def test_bens_do_inventaria_ligado_mostra_o_total_e_a_perda_em_mais_invest(self):
        self.abrir_int(bens=BENS)
        self.assertIn("R$ 30.000 em 12 itens do InventarIA no patrimônio.", self.texto("#bens"))
        self.assertTrue(self.visivel('#bens [data-a="bens-atualizar"]'))
        self.ir_mais("config", "opcoes")
        self.assertEqual(self.js("[...document.querySelectorAll('#perda-bens .bens-tx input')].map(i => [i.dataset.bensTaxa, i.value])"),
                         [["moveis", "10"], ["eletronicos", "20"]], "a perda por ano de cada categoria, da que vale mais para a que vale menos")

    def test_bens_desligado_some_da_carteira_e_da_perda_de_valor(self):
        self.abrir_int(base(bancos=BANCOS, investimentos=[INV_CDB], ajustes={"bens": False}), bens=BENS)
        self.assertIn("Os itens do InventarIA entram no patrimônio, ao lado dos investimentos.", self.texto("#bens"))
        self.assertEqual(self.conta('#bens [data-a="bens-atualizar"]'), 0)
        self.ir_mais("config", "opcoes")
        self.assertEqual(self.conta("#perda-bens"), 0, "sem bens, sem a tabela de perda de valor")
        self.ir("investimentos")
        self.assertEqual(self.conta(".inv-ro"), 0, "sem o cartão Bens da casa na Carteira")

    def test_inventaria_fora_do_ar_oferece_tentar_de_novo(self):
        self.abrir_int(bens={"ok": False, "motivo": "O InventarIA não respondeu."})
        self.assertIn("O InventarIA não respondeu.", self.texto("#bens"))
        self.assertEqual(self.texto('#bens [data-a="bens-atualizar"]').strip(), "Tentar de novo")


# ---------------------------------------------------------------------------------------------------------------
class TestAparenciaEDados(TelaMais):
    def tema_aqui(self):
        return self.js("localStorage.getItem('gerencia.tema')")

    def test_tema_claro_e_escuro(self):
        self.abrir(base(), ui={"tab": "mais", "maisTela": "config", "maisAba": "aparencia"})
        self.assertIn("Cada aparelho guarda a sua escolha.", self.texto("#tema"))
        self.assertEqual(self.texto("#cor .painel-lead"), "Vale para todos os aparelhos.", "1.82.0: os mesmos textos dos outros apps")
        self.clicar('[data-a="tema"][data-v="claro"]')
        self.assertEqual((self.js("document.documentElement.dataset.theme"), self.tema_aqui()), ("light", '"claro"'))
        self.assertEqual(self.js("document.querySelector('[data-a=\"tema\"][data-v=\"claro\"]').getAttribute('aria-checked')"), "true")
        self.clicar('[data-a="tema"][data-v="escuro"]')
        self.assertEqual((self.js("document.documentElement.dataset.theme"), self.tema_aqui()), ("dark", '"escuro"'))
        self.assertEqual(self.dados()["ajustes"]["tema"], "auto", "o tema é deste aparelho: a casa não muda")

    def test_tema_de_antes_vale_ate_escolher_aqui(self):
        """Quem tinha escolhido o tema antes (gravado nos dados) continua com ele até escolher neste aparelho."""
        self.abrir(base(ajustes={"tema": "claro"}), ui={"tab": "mais", "maisTela": "config", "maisAba": "aparencia"})
        self.assertEqual(self.js("document.documentElement.dataset.theme"), "light")
        self.assertEqual(self.js("document.querySelector('[data-a=\"tema\"][data-v=\"claro\"]').getAttribute('aria-checked')"), "true")
        self.js("(localStorage.setItem('gerencia.tema', '\"escuro\"'), T.aplicarTema(), true)")
        self.assertEqual(self.js("document.documentElement.dataset.theme"), "dark", "o deste aparelho vale mais")
        self.js("(localStorage.setItem('gerencia.tema', '\"lixo\"'), T.aplicarTema(), true)")
        self.assertEqual(self.js("document.documentElement.dataset.theme"), "light", "um valor estranho fica de fora")

    def test_tema_automatico_segue_o_sistema(self):
        self.abrir(base(ajustes={"tema": "escuro"}), ui={"tab": "mais", "maisTela": "config", "maisAba": "aparencia"})
        self.addCleanup(lambda: self.pg.emulate_media(color_scheme="null"))
        fundo = lambda: self.js("getComputedStyle(document.body).backgroundColor")
        self.pg.emulate_media(color_scheme="light")
        escuro_fixo = fundo()
        self.clicar('[data-a="tema"][data-v="auto"]')
        self.assertEqual(self.tema_aqui(), '"auto"')
        claro = fundo()
        self.pg.emulate_media(color_scheme="dark")
        self.esperar()
        escuro = fundo()
        self.assertNotEqual(claro, escuro, "o fundo muda com o tema do sistema")
        self.assertEqual(escuro, escuro_fixo, "no escuro do sistema, igual ao tema Escuro")

    # ---- Cor do app e Cor do dia (o relógio parado em 02/11/2026: a cor do dia é o Laranja)
    def acento(self):
        return self.js("document.documentElement.style.getPropertyValue('--accent')")

    def marcada(self):
        """As etiquetas de cor marcadas (o nome)."""
        return self.js("[...document.querySelectorAll('#cor .tsw[aria-checked=\"true\"]')].map(b => b.textContent.trim())")

    def chave_cor_dia(self):
        return self.js("document.querySelector('#cor [data-a=\"ajuste\"][data-k=\"cor_dia\"]').getAttribute('aria-checked')")

    def test_cor_do_dia_ligada_por_padrao(self):
        self.abrir(base(), ui={"tab": "mais", "maisTela": "config", "maisAba": "aparencia"})
        self.assertEqual(self.linha("#cor .linha-sw", "Cor do dia"), "Cor do dia Muda a cor do app todo dia.")
        self.assertEqual(self.chave_cor_dia(), "true")
        self.assertEqual(self.acento(), "#FFA23E", "02/11/2026: Laranja, no app todo")
        self.assertEqual(self.marcada(), ["Laranja"], "a cor do dia é a marcada")

    def test_quem_ja_tinha_escolhido_uma_cor_tambem_fica_com_a_do_dia(self):
        self.abrir(base(ajustes={"cor": "#8BD45F"}), ui={"tab": "mais", "maisTela": "config", "maisAba": "aparencia"})
        self.assertEqual((self.chave_cor_dia(), self.acento(), self.marcada()), ("true", "#FFA23E", ["Laranja"]))

    def test_cor_do_dia_muda_todo_dia_pela_paleta(self):
        self.abrir(base())
        dias = {"2026-11-02": "#FFA23E", "2026-11-03": "#F2C14E", "2026-11-10": "#FF77A9", "2026-11-11": "#FF5A4F"}
        self.assertEqual({d: self.js("T.corDoDia(T.pData(a))", d) for d in dias}, dias, "Laranja, Ouro; Rosa e de volta ao Vermelho")
        self.assertNotIn("Grafite", [c[0] for c in self.js("T.CORES_DIA")], "sem as neutras")

    def test_cor_do_app(self):
        self.abrir(base(), ui={"tab": "mais", "maisTela": "config", "maisAba": "aparencia"})
        self.clicar('[data-a="cor"][data-v="#8BD45F"]')
        self.assertEqual((self.dados()["ajustes"]["cor"], self.dados()["ajustes"]["cor_dia"]), ("#8BD45F", False), "escolher uma cor desliga a Cor do dia")
        self.assertEqual(self.acento(), "#8BD45F", "a cor vale no app todo")
        self.assertEqual(self.marcada(), ["Verde"])
        self.assertEqual(self.chave_cor_dia(), "false")

    def test_escolher_a_propria_cor_do_dia_tambem_desliga(self):
        self.abrir(base(), ui={"tab": "mais", "maisTela": "config", "maisAba": "aparencia"})
        self.clicar('[data-a="cor"][data-v="#FFA23E"]')
        self.assertEqual((self.dados()["ajustes"]["cor"], self.dados()["ajustes"]["cor_dia"]), ("#FFA23E", False))
        self.assertEqual((self.chave_cor_dia(), self.acento()), ("false", "#FFA23E"), "fica com ela, mesmo amanhã")

    def test_ligar_a_cor_do_dia_volta_para_ela_e_desligar_volta_para_a_escolhida(self):
        self.abrir(base(ajustes={"cor": "#8BD45F", "cor_dia": False}), ui={"tab": "mais", "maisTela": "config", "maisAba": "aparencia"})
        self.assertEqual((self.chave_cor_dia(), self.acento(), self.marcada()), ("false", "#8BD45F", ["Verde"]))
        self.clicar('#cor [data-a="ajuste"][data-k="cor_dia"]')
        self.assertIs(self.dados()["ajustes"]["cor_dia"], True)
        self.assertEqual((self.chave_cor_dia(), self.acento(), self.marcada()), ("true", "#FFA23E", ["Laranja"]))
        self.clicar('#cor [data-a="ajuste"][data-k="cor_dia"]')
        self.assertEqual((self.dados()["ajustes"]["cor_dia"], self.dados()["ajustes"]["cor"]), (False, "#8BD45F"))
        self.assertEqual((self.acento(), self.marcada()), ("#8BD45F", ["Verde"]))

    def mudar_relogio(self, quando):
        self.pg.clock.set_fixed_time(quando)
        self.addCleanup(lambda: self.pg.clock.set_fixed_time("2026-11-02T10:00:00-03:00"))

    def test_a_meia_noite_a_cor_muda_sem_recarregar(self):
        self.abrir(base(), ui={"tab": "mais", "maisTela": "config", "maisAba": "aparencia"})
        self.mudar_relogio("2026-11-02T23:59:00-03:00")
        self.js("(window.dispatchEvent(new Event('focus')), true)")
        self.esperar()
        self.assertEqual(self.acento(), "#FFA23E", "ainda é dia 2")
        self.mudar_relogio("2026-11-03T00:00:30-03:00")
        self.js("(window.dispatchEvent(new Event('focus')), true)")
        self.esperar()
        self.assertEqual((self.acento(), self.marcada()), ("#F2C14E", ["Ouro"]), "dia 3: Ouro, também marcado em Aparência")

    def test_voltar_para_o_app_no_outro_dia_troca_a_cor(self):
        self.abrir(base(bancos=BANCOS))
        self.mudar_relogio("2026-11-04T08:00:00-03:00")
        self.js("(document.dispatchEvent(new Event('visibilitychange')), true)")
        self.esperar()
        self.assertEqual(self.acento(), "#8BD45F", "dia 4: Verde, em qualquer tela")
        self.assertIn('fill="var(--accent)"', self.js("document.querySelector('.app-ic').outerHTML"), "o ícone do app segue a cor")

    def test_com_a_cor_do_dia_desligada_o_dia_nao_muda_a_cor(self):
        self.abrir(base(ajustes={"cor": "#8BD45F", "cor_dia": False}))
        self.mudar_relogio("2026-11-03T00:00:30-03:00")
        self.js("(window.dispatchEvent(new Event('focus')), true)")
        self.esperar()
        self.assertEqual(self.acento(), "#8BD45F")

    def test_criar_backup_avisa_onde_ficou(self):
        self.abrir(base(), ui={"tab": "mais", "maisTela": "config", "maisAba": "dados"})
        self.clicar('[data-a="backup"]')
        self.assertEqual(self.esperar_aviso("Backup"), "Backup salvo em share/gerencia/gerencia-2026-11-02.zip")

    def test_lista_os_backups_da_pasta(self):
        """1.107.0 (PADROES.md): Criar backup e Ver backups lado a lado; a lista na janela Backups."""
        self.abrir(base(), ui={"tab": "mais", "maisTela": "config", "maisAba": "dados"})
        self.assertEqual(self.conta("#backup .bk-row"), 0, "sem a lista no cartão")
        caixas = self.js("[...document.querySelectorAll('#backup .bk-acoes .btn')].map(b => { const r = b.getBoundingClientRect(); return [b.textContent.trim(), Math.round(r.top), Math.round(r.width)]; })")
        self.assertEqual(([c[0] for c in caixas], caixas[0][1:]), (["Criar backup", "Ver backups"], caixas[1][1:]), "lado a lado, do mesmo tamanho")
        self.clicar('[data-a="ver-backups"]')
        self.assertEqual(self.folha(), "Backups")
        self.pg.wait_for_selector(".bk-row")
        linhas = self.js("[...document.querySelectorAll('.bk-row')].map(r => [r.querySelector('b').textContent, r.querySelector('span').textContent])")
        self.assertEqual(len(linhas), 3)
        self.assertEqual(linhas[0], ["02/11/2026 às 07:00", "178 KB · gerencia-2026-11-02-2105.zip"], "o mais novo primeiro")

    def test_restaurar_backup_pede_confirmacao_e_troca_os_dados(self):
        self.trocar_api("restaurarBackup", "async (nome) => { window.__restaurado = nome; return { bancos: [{ id: 'b-lilas', nome: 'Banco Lilás', cor: '#B79BFF', "
                                           "contas: [] }], investimentos: [], lancamentos: [], recorrencias: [] }; }")
        self.abrir(base(bancos=BANCOS), ui={"tab": "mais", "maisTela": "config", "maisAba": "dados"})
        self.clicar('[data-a="ver-backups"]')
        self.pg.wait_for_selector(".bk-row")
        self.clicar('[data-a="bk-restaurar"]')
        self.assertEqual(self.folha(), "Restaurar backup?")
        self.assertIn("gerencia-2026-11-02-2105.zip", self.folha_texto())
        self.assertIsNone(self.js("window.__restaurado || null"), "antes de confirmar, nada muda")
        self.clicar('.folha-pe [data-a="confirmar"]')
        self.assertEqual(self.esperar_aviso("Backup"), "Backup restaurado")
        self.assertEqual(self.js("window.__restaurado"), "gerencia-2026-11-02-2105.zip")
        self.assertEqual([b["nome"] for b in self.dados()["bancos"]], ["Banco Lilás"])

    def test_versoes_anteriores_lista_e_pede_confirmacao_para_restaurar(self):
        self.abrir(base(bancos=BANCOS, investimentos=[INV_CDB]), ui={"tab": "mais", "maisTela": "config", "maisAba": "dados"})
        self.clicar('[data-a="versoes"]')
        self.assertEqual(self.folha(), "Versões anteriores")
        self.pg.wait_for_selector(".versao-row")
        self.assertEqual(self.conta(".versao-row"), 3, "as 3 mais recentes")
        self.assertIn("1 investimento · R$ 10.000 · automática", self.texto(".versao-row"))
        self.clicar('.versao-row [data-a="restaurar"]')
        self.assertEqual(self.folha(), "Restaurar esta versão?")

    def test_apagar_tudo_pede_confirmacao_e_mantem_categorias_e_preferencias(self):
        self.abrir(base(bancos=BANCOS, investimentos=[INV_CDB], lancamentos=LANC, recorrencias=FIXOS, ajustes={"tema": "escuro"}),
                   ui={"tab": "mais", "maisTela": "config", "maisAba": "dados"})
        self.js("T.persistir(d => { d.categorias.push(a); })", {"id": "c-viagens", "nome": "Viagens", "tipo": "despesa", "cor": "#E04B8A"})
        self.esperar()
        self.clicar('[data-a="apagar-tudo"]')
        self.assertEqual(self.folha(), "Apagar tudo?")
        self.assertIn(f"Saem {len(LANC)} lançamentos, {len(FIXOS)} fixos, 1 investimento e 2 bancos. Uma cópia fica em Versões anteriores.", self.folha_texto())
        # 1.82.1: o pedido avisa o servidor (zerar), que guarda a cópia de antes na hora
        self.js("(() => { const s = T.api.save; window.__zerar = []; T.api.save = (c) => { window.__zerar.push(c.zerar === true); return s.call(T.api, c); }; })()")
        self.clicar('.folha-pe [data-a="confirmar"]')
        d = self.dados()
        self.assertEqual((d["bancos"], d["investimentos"], d["lancamentos"], d["recorrencias"]), ([], [], [], []))
        self.assertIn("c-viagens", [c["id"] for c in d["categorias"]], "as categorias continuam")
        self.assertEqual(d["ajustes"]["tema"], "escuro", "as preferências continuam")
        self.assertEqual(self.esperar_aviso("apagado"), "Tudo apagado")
        self.assertEqual(self.js("window.__zerar"), [True])
        self.assertNotIn("_zerar", d)


# ---------------------------------------------------------------------------------------------------------------
class TestDicas(TelaMais):
    def abrir_dicas(self, d, ui=None, assinaturas=True):
        """Abre com estes dados e as dicas que o servidor entregou (o preço do Spotify já conferido na página oficial)."""
        self.abrir(d, ui=ui)
        self.js("(T.S.dicas = a, T.render(), true)", DICAS if assinaturas else dict(DICAS, dicas=[], assinaturas=[]))
        self.esperar()

    def test_dica_de_plano_anual_aparece_no_inicio_com_a_economia_real(self):
        self.abrir_dicas(base(bancos=BANCOS, recorrencias=[SPOTIFY]))
        card = self.linha(".card.dicas", "Dicas")
        self.assertIsNotNone(card, "o quadro de dicas aparece")
        self.assertIn("Spotify no plano anual R$ 239 por ano em vez de R$ 23,90 por mês, 2 meses grátis.", card)
        real = self.js("T.economiaReal(23.9, 239)")
        self.assertGreater(real["real"], 10)
        self.assertEqual(self.js("document.querySelector('.card.dicas .dica-v').firstChild.textContent"), brl0(real["real"]),
                         "a economia real: o desconto menos o que o dinheiro renderia")
        self.assertIn(f"Desconto de {brl0(real['desconto'])} menos {brl0(real['rende'])}", card)
        self.assertIn("Preço conferido em spotify.com em 18/10/2026", card)
        # 1.59.0: Mudar para anual e Agora não dividem a linha, do mesmo tamanho
        ws = self.js("[...document.querySelectorAll('.card.dicas .dica-acoes .btn')].map((b) => Math.round(b.getBoundingClientRect().width))")
        self.assertTrue(len(ws) == 2 and abs(ws[0] - ws[1]) <= 1, ws)

    def test_agora_nao_dispensa_a_dica(self):
        self.abrir_dicas(base(bancos=BANCOS, recorrencias=[SPOTIFY]))
        self.clicar(f'[data-a="dica-fora"][data-v="{DICA_SPOTIFY}"]')
        self.assertEqual(self.dados()["ajustes"]["dicas_fora"], [DICA_SPOTIFY])
        self.assertEqual(self.conta(".card.dicas"), 0)
        self.assertEqual(self.esperar_aviso("Dica"), "Dica dispensada")

    def test_mostrar_dispensadas_traz_a_dica_de_volta(self):
        self.abrir_dicas(base(bancos=BANCOS, recorrencias=[SPOTIFY], ajustes={"dicas_fora": [DICA_SPOTIFY]}), ui={"tab": "mais", "maisTela": "invest"})
        self.assertEqual(self.texto('[data-a="dicas-voltar"]').strip(), "Mostrar dispensadas (1)")
        self.clicar('[data-a="dicas-voltar"]')
        self.assertEqual(self.dados()["ajustes"]["dicas_fora"], [])
        self.assertEqual(self.esperar_aviso("Dicas"), "Dicas de volta")
        self.ir("inicio")
        self.assertIn("Spotify no plano anual", self.texto(".card.dicas"))

    def test_mudar_para_anual_abre_a_janela_com_o_preco_e_a_data(self):
        self.abrir_dicas(base(bancos=BANCOS, recorrencias=[SPOTIFY]))
        self.clicar(f'[data-a="dica-anual"][data-v="{DICA_SPOTIFY}"]')
        self.assertEqual(self.folha(), "Spotify no plano anual")
        self.assertEqual(self.pg.input_value("#da-valor"), "239,00", "o preço da página oficial")
        self.assertEqual(self.pg.input_value("#da-data"), "2026-11-22", "a próxima cobrança, no dia 22")
        self.assertIn("Você economiza", self.texto("#da-eco"))

    def test_confirmar_o_anual_para_o_mensal_e_cria_o_fixo_anual(self):
        self.abrir_dicas(base(bancos=BANCOS, recorrencias=[SPOTIFY]))
        self.clicar(f'[data-a="dica-anual"][data-v="{DICA_SPOTIFY}"]')
        self.clicar('[data-a="da-ok"]')
        self.assertIsNone(self.folha())
        mensal, anual = self.dados()["recorrencias"]
        self.assertEqual(mensal["fim"], "2026-10", "o mensal para antes de novembro")
        self.assertEqual((anual["descricao"], anual["valor"], anual["freq"], anual["inicio"], anual["dia"], anual["conta"], anual["cartao"]),
                         ("Spotify", 239, "anual", "2026-11", 22, "k-ana", True))
        self.assertEqual(self.esperar_aviso("anual"), "Pronto: agora é anual")

    def test_dica_de_categoria_acima_da_media(self):
        self.abrir_dicas(base(lancamentos=RESTAURANTES), assinaturas=False)
        card = self.linha(".card.dicas", "Dicas")
        self.assertIn("Restaurantes acima da média Em outubro foram R$ 900, R$ 450 a mais que a média de julho a setembro.", card)
        self.assertEqual(self.js("document.querySelector('.card.dicas .dica-v').firstChild.textContent"), "+R$ 450")

    def test_ver_categorias_e_agora_nao_da_dica_de_categoria(self):
        self.abrir_dicas(base(lancamentos=RESTAURANTES), assinaturas=False)
        self.clicar('.card.dicas [data-a="dica-cat"]')
        # 1.174.0: as Categorias com o período delas; outubro é o Mês passado
        self.assertEqual(self.js("[T.S.ui.tab, T.S.ui.cxModo, T.S.ui.catPer]"), ["caixa", "categorias", "passado"])
        self.assertIn("Gastos em outubro", self.tela(), "o Caixa por categoria de outubro")
        self.assertEqual(self.textos('#app [data-a="cat-per"].on'), ["Mês passado"])
        self.ir("inicio")
        self.clicar('.card.dicas [data-a="dica-fora"]')
        self.assertEqual(self.esperar_aviso("Dica"), "Dica dispensada")
        self.assertEqual(self.dados()["ajustes"]["dicas_fora"], ["cat:c-restaurantes:2026-10"])
        self.assertEqual(self.conta(".card.dicas"), 0, "sem outra dica, o cartão some")

    def test_dicas_desligadas_nas_opcoes_somem_do_inicio(self):
        self.abrir_dicas(base(bancos=BANCOS, recorrencias=[SPOTIFY], lancamentos=RESTAURANTES, ajustes={"dicas": False}))
        self.assertEqual(self.conta(".card.dicas"), 0)

    def test_com_a_ia_desligada_a_dica_de_categoria_continua(self):
        self.abrir_dicas(base(lancamentos=RESTAURANTES, ajustes={"ia": False}), ui={"tab": "mais", "maisTela": "invest"}, assinaturas=False)
        self.assertIn("Com a IA desligada, os planos anuais não são conferidos.", self.texto("#dicas"))
        self.ir("inicio")
        self.assertIn("Restaurantes acima da média", self.texto(".card.dicas"), "não usa IA")

    # (era bug até a 1.24.0: com a IA desligada a dica de plano anual continuava no Início)
    def test_com_a_ia_desligada_a_dica_de_plano_anual_some_do_inicio(self):
        self.abrir_dicas(base(bancos=BANCOS, recorrencias=[SPOTIFY], ajustes={"ia": False}))
        self.assertNotIn("plano anual", self.tela())

    # (era bug até a 1.28.0: com a IA desligada, o Início dizia que estava conferindo os preços, que só a IA confere)
    def test_com_a_ia_desligada_o_inicio_nao_diz_que_confere_precos(self):
        conferindo = dict(DICAS, dicas=[], assinaturas=[dict(_ASS, status="conferindo", texto="Conferindo na página oficial…")], conferindo=True)
        for ia, quadro in ((True, 1), (False, 0)):
            with self.subTest(ia=ia):
                self.abrir(base(bancos=BANCOS, recorrencias=[SPOTIFY], ajustes={"corrigir": True, "ia": ia}))
                self.js("(T.S.dicas = a, T.render(), true)", conferindo)
                self.assertEqual(self.conta(".card.dicas .dica-conf"), quadro)
        self.assertNotIn("Conferindo", self.tela())


# ---------------------------------------------------------------------------------------------------------------
CLARO = "rgb(250, 250, 250)"  # 1.78.0: o fundo do tema do Home Assistant (fora dele, o do tema padrão)


class TestRelatorioNoTema(TelaMais):
    """O relatório de patrimônio (uma página do servidor) abre no tema que o app está usando; no papel, branco."""
    # o fundo claro da página (cinza bem claro, com os cartões brancos, como no relatório do ResolvIA)

    def url(self, tema):
        self.abrir(base(bancos=BANCOS, ajustes={"tema": tema}))
        self.js("(T.aplicarTema(), true)")
        return self.js("T.relQuery(true)")  # 1.120.0: a parte do relatório na tela do app, no tema dele

    def test_app_escuro_abre_o_relatorio_escuro(self):
        self.assertIn("tema=escuro", self.url("escuro"))

    def test_app_claro_abre_o_relatorio_claro(self):
        self.assertIn("tema=claro", self.url("claro"))

    def fundo(self, tema, impressao=False, esquema="light", ha=None):
        """A cor de fundo do relatório de verdade (gerado pelo server.py) num Chromium."""
        import os
        from tests.base import importar_servidor
        S = importar_servidor()
        d = S.vazio()
        d["investimentos"] = [{"id": "1", "nome": "CDB Azul", "valor": 1000, "indexador": "parado"}]
        arq = os.path.join(pasta_temp(), "relatorio.html")
        with open(arq, "wb") as f:
            f.write(S.gerar_relatorio(d, tema))
        pg = self.ctx.new_page()
        try:
            if ha is not None:  # aberto dentro do Home Assistant, com este modo escuro
                pg.add_init_script(f"window.parent = {{ document: {{ querySelector: s => s === 'home-assistant' ? {{ hass: {{ themes: {{ darkMode: {str(ha).lower()} }} }} }} : null }} }};")
            midia = {"media": "print" if impressao else "screen", "color_scheme": esquema}
            pg.emulate_media(**midia)
            pg.goto("file://" + arq)
            # de novo depois de abrir: o file:// troca o processo da página, e com a medida do app.js (tools/cobertura.py)
            # a sessão do Profiler volta para a mídia de sempre e o papel (print) se perdia
            pg.emulate_media(**midia)
            return pg.evaluate("getComputedStyle(document.body).backgroundColor")
        finally:
            pg.close()

    def test_relatorio_escuro_e_claro_na_tela(self):
        self.assertEqual(self.fundo("escuro"), "rgb(17, 17, 17)")
        self.assertEqual(self.fundo("claro", esquema="dark"), CLARO, "o tema do app vale mais que o do aparelho")

    def test_relatorio_automatico_segue_o_aparelho(self):
        self.assertEqual(self.fundo(None, esquema="dark"), "rgb(17, 17, 17)")
        self.assertEqual(self.fundo(None, esquema="light"), CLARO)

    def test_relatorio_automatico_dentro_do_home_assistant_segue_o_tema_dele(self):
        self.assertEqual(self.fundo(None, esquema="light", ha=True), "rgb(17, 17, 17)", "HA escuro com o aparelho claro")
        self.assertEqual(self.fundo(None, esquema="dark", ha=False), CLARO, "HA claro com o aparelho escuro")

    def test_relatorio_no_celular_nao_corta_o_valor(self):
        """390 px com um valor de milhão: o banco vai embaixo do nome e a página não rola para o lado."""
        import os
        from tests.base import importar_servidor
        S = importar_servidor()
        d = S.vazio()
        d["bancos"] = [{"id": "b", "nome": "Corretora Norte"}]
        d["investimentos"] = [{"id": "1", "nome": "Tesouro Selic 2029 com nome comprido", "banco": "b", "valor": 1218500, "indexador": "parado", "tipo": "tesouro"}]
        arq = os.path.join(pasta_temp(), "relatorio.html")
        with open(arq, "wb") as f:
            f.write(S.gerar_relatorio(d, "escuro"))
        pg = self.ctx.new_page()
        try:
            pg.set_viewport_size({"width": 390, "height": 844})
            pg.goto("file://" + arq)
            self.assertFalse(pg.evaluate("document.documentElement.scrollWidth > document.documentElement.clientWidth"), "nada sai da tela")
            self.assertEqual(pg.inner_text(".inv td small"), "Tesouro · Corretora Norte")
            self.assertFalse(pg.locator(".inv td:nth-child(2)").is_visible(), "a coluna Banco some no celular")
            pg.set_viewport_size({"width": 1100, "height": 800})
            self.assertTrue(pg.locator(".inv td:nth-child(2)").is_visible(), "no computador, a coluna Banco volta")
            self.assertEqual(pg.inner_text(".inv td small"), "Tesouro")
        finally:
            pg.close()

    def test_relatorio_botoes_no_celular(self):
        """390 px: Voltar e Baixar PDF do mesmo tamanho, lado a lado; nada sai da tela. 1.192.0 (o dono: "tirar o de quem é do
        filtro de relatóprios"): a casa toda, sem o Todos, Meus e De terceiros."""
        import os
        from tests.base import importar_servidor
        S = importar_servidor()
        d = S.vazio()
        d["investimentos"] = [{"id": "1", "nome": "CDB Azul", "valor": 1000, "indexador": "parado"},
                              {"id": "2", "nome": "Poupança do Beto", "valor": 1218500, "indexador": "parado", "titular": "terceiros", "terceiro": "Beto"}]
        arq = os.path.join(pasta_temp(), "relatorio.html")
        www = "file:///" + os.path.join(RAIZ, "gerencia", "app", "www", "").replace("\\", "/").lstrip("/")
        with open(arq, "wb") as f:  # com a letra do app, como na página do servidor
            f.write(S.gerar_relatorio(d, "escuro").replace(b"<head>", b'<head><base href="' + www.encode() + b'">', 1))
        pg = self.ctx.new_page()
        try:
            pg.set_viewport_size({"width": 390, "height": 844})
            pg.goto("file://" + arq)
            self.assertFalse(pg.evaluate("document.documentElement.scrollWidth > document.documentElement.clientWidth"))
            caixas = pg.evaluate("[...document.querySelectorAll('.barra a')].map(a => { const r = a.getBoundingClientRect(); return [a.textContent, Math.round(r.width), Math.round(r.top), Math.round(r.height)] })")
            self.assertEqual([c[0] for c in caixas], ["Voltar", "Baixar PDF"])
            self.assertEqual(caixas[0][1:], caixas[1][1:], "mesmo tamanho e alinhados")
            self.assertEqual(pg.evaluate("[...document.querySelectorAll('.barra a > svg.i, section > h2 .hic > svg.i')].length"), 2 + pg.evaluate("document.querySelectorAll('section > h2').length"), "1.72.0: Voltar, Baixar PDF e cada seção com o ícone")
            self.assertEqual(pg.locator("nav").count(), 0)
            self.assertEqual([h.split("\n")[0] for h in pg.locator("h2").all_inner_texts()], ["Seu dinheiro", "De Beto", "Por banco"])
            self.assertEqual(espacos(pg.inner_text(".resumo")), "Patrimônio\nR$ 1.000,00\nDe terceiros\nR$ 1.218.500,00")
            folga = pg.evaluate("""[...document.querySelectorAll('.resumo > div')].map(c => { const r = document.createRange(); r.selectNodeContents(c.querySelector('b'));
              return Math.round(c.getBoundingClientRect().right - r.getBoundingClientRect().right); })""")
            self.assertGreaterEqual(min(folga), 12, f"o número, mesmo de um milhão, dentro do cartão: {folga}")
            # o cabeçalho dos relatórios dos apps: o ícone, o app, o título e a linha de baixo, sem nada cortado
            self.assertEqual(pg.inner_text(".cab h1"), "Relatório")
            self.assertEqual(pg.inner_text(".cab .app"), "GerencIA · finanças")
            self.assertEqual(" ".join(pg.inner_text(".marca").split()), "CorrerIA Code DESENVOLVIMENTO DE SOFTWARES")
            self.assertEqual(pg.evaluate("document.querySelector('main').lastElementChild.className"), "marca", "a marca é a última coisa")
            self.assertNotEqual(pg.evaluate("getComputedStyle(document.querySelector('.marca .raio')).transform"), "none", "o raio inclinado, como no Sobre")
            self.assertTrue(pg.inner_text(".cab p").startswith("2 investimentos · "))
            caixa = pg.evaluate("(c => { const r = c.getBoundingClientRect(), i = c.querySelector('.ic').getBoundingClientRect(); return [r.left, r.right, i.width] })(document.querySelector('.cab'))")
            self.assertEqual(caixa[2], 52, "o ícone inteiro")
            self.assertLessEqual(caixa[1], 390 - 16 + 0.5, "o cabeçalho cabe na tela")
        finally:
            pg.close()

    def test_relatorio_escuro_imprime_em_branco(self):
        self.assertEqual(self.fundo("escuro", impressao=True, esquema="dark"), "rgb(255, 255, 255)")


class TestOpcoesDicas(TelaMais):
    """Mais › Configurações › Opções › Dicas de economia: conferir sozinho no horário e avisar no celular de quem for
    escolhido (as pessoas da casa no Home Assistant), como o aviso de prazos do ResolvIA."""

    PESSOAS = [{"id": "person.ana", "nome": "Ana", "celular": True, "eu": True}, {"id": "person.beto", "nome": "Beto", "celular": False, "eu": False}]

    def trocar_api(self, metodo, js):
        self.js(f"(window.__od_{metodo} = window.__od_{metodo} || T.api.{metodo}, T.api.{metodo} = {js}, true)")
        self.addCleanup(lambda: self.js(f"(T.api.{metodo} = window.__od_{metodo}, T.S.avisoPessoas = undefined, T.S.avisoPedido = null, true)"))

    def abrir_opcoes(self, ajustes=None, pessoas=None):
        self.trocar_api("avisoPessoas", f"async () => ({json.dumps({'pessoas': self.PESSOAS if pessoas is None else pessoas})})")
        self.js("(T.S.avisoPessoas = undefined, T.S.avisoPedido = null, true)")
        self.abrir(base(bancos=BANCOS, ajustes=ajustes or {}))
        self.ir_mais("config", "opcoes")

    def test_com_a_ia_e_as_dicas(self):
        self.abrir_opcoes()
        self.assertEqual(self.textos("#op-dicas .linha-sw b"), ["Conferir sozinho", "Avisar no celular"])
        self.assertEqual(self.texto("#op-dicas .linha-sw span"), "O app confere cada assinatura nova assim que você a põe.")
        self.assertEqual(self.textos("#op-dicas .op-freq button"), ["Toda semana", "A cada 15 dias", "Todo mês", "Outro"])
        self.assertEqual(self.textos("#op-dicas .op-freq button.on"), ["Todo mês"], "começa em todo mês (como antes)")
        self.assertEqual(self.conta("#op-dicas .quem-p"), 0, "o aviso começa desligado")

    def test_some_sem_a_ia_ou_sem_as_dicas(self):
        for ajustes in ({"ia": False}, {"dicas": False}):
            with self.subTest(ajustes=ajustes):
                self.abrir_opcoes(ajustes)
                self.assertEqual(self.conta("#op-dicas"), 0)

    def test_conferir_sozinho_desligado(self):
        self.abrir_opcoes()
        self.clicar('#op-dicas [data-k="dicas_auto"]')
        self.assertIs(self.dados()["ajustes"]["dicas_auto"], False)
        self.assertEqual(self.texto("#op-dicas .linha-sw span"), "O app confere cada assinatura nova assim que você a põe.")
        self.assertEqual(self.conta("#op-dicas .op-freq"), 0)

    def test_de_quanto_em_quanto_tempo(self):
        """Como as escolhas do ResolvIA: toda semana, a cada 15 dias ou todo mês (no lugar do horário, que o app do
        Home Assistant no Android mostrava vazio)."""
        self.abrir_opcoes()
        self.clicar('#op-dicas [data-a="dicas-freq"][data-v="quinzena"]')
        self.assertEqual(self.dados()["ajustes"]["dicas_freq"], "quinzena")
        self.assertEqual(self.textos("#op-dicas .op-freq button.on"), ["A cada 15 dias"])
        self.assertEqual(self.pg.get_attribute('#op-dicas [data-v="quinzena"]', "aria-checked"), "true")
        self.assertEqual(self.conta('#op-dicas input[type="time"]'), 0)
        larguras = self.js("[...document.querySelectorAll('#op-dicas .op-freq button')].map(b => [Math.round(b.getBoundingClientRect().width), b.scrollWidth > b.clientWidth])")
        self.assertEqual(len({l for l, _ in larguras}), 1, f"os três do mesmo tamanho: {larguras}")
        self.assertFalse(any(c for _, c in larguras), "nenhum texto cortado")

    def test_avisar_comeca_com_quem_esta_usando(self):
        self.abrir_opcoes()
        self.clicar('#op-dicas [data-k="dicas_aviso"]')
        self.pg.wait_for_selector("#op-dicas .quem-p.on")
        self.assertIs(self.dados()["ajustes"]["dicas_aviso"], True)
        self.assertEqual(self.dados()["ajustes"]["dicas_para"], ["person.ana"])
        self.assertEqual(self.textos("#op-dicas .quem-p"), ["Ana", "Beto\nsem celular"])
        self.assertEqual(self.textos("#op-dicas .quem-p.on"), ["Ana"])
        self.assertEqual(self.textos("#op-dicas .linha-sw > div > span")[1], "Avisa quando aparece uma dica nova.")

    def test_quem_recebe(self):
        self.abrir_opcoes({"dicas_aviso": True, "dicas_para": ["person.ana"]})
        self.pg.wait_for_selector("#op-dicas .quem-p")
        self.clicar('#op-dicas [data-a="aviso-pessoa"][data-v="person.beto"]')
        self.assertEqual(self.dados()["ajustes"]["dicas_para"], ["person.ana", "person.beto"])
        self.assertEqual(self.texto("#op-dicas .nota"), "Sem celular para Beto: ligue o celular à pessoa no Home Assistant.")
        self.clicar('#op-dicas [data-a="aviso-pessoa"][data-v="person.ana"]')
        self.clicar('#op-dicas [data-a="aviso-pessoa"][data-v="person.beto"]')
        self.assertEqual(self.dados()["ajustes"]["dicas_para"], [])
        self.assertEqual(self.pg.locator("#op-dicas .nota").count(), 0, "ninguém escolhido: sem a frase óbvia")

    def test_testar_no_meu_celular(self):
        self.abrir_opcoes({"dicas_aviso": True, "dicas_para": ["person.ana"]})
        self.trocar_api("avisoTestar", "async () => ({ enviados: 1 })")
        self.pg.wait_for_selector('#op-dicas [data-a="aviso-testar"]:not([disabled])')
        self.clicar('#op-dicas [data-a="aviso-testar"]')
        self.assertEqual(self.esperar_aviso("Aviso"), "Aviso enviado para o seu celular.")

    def test_testar_o_aviso_das_faturas(self):
        # 1.68.0: o Avisar no celular das Faturas por e-mail também tem o Testar no meu celular
        self.trocar_api("avisoTestar", "async (tipo) => { window._tipo = tipo; return { enviados: 1 }; }")
        self.trocar_api("avisoPessoas", f"async () => ({json.dumps({'pessoas': self.PESSOAS})})")
        self.js("(T.S.avisoPessoas = undefined, T.S.avisoPedido = null, true)")
        self.abrir(base(bancos=BANCOS, ajustes={"email": True, "email_aviso": True, "email_para": ["person.ana"]}))
        self.ir_mais("config", "opcoes")
        b = '#op-email [data-a="aviso-testar"]'
        self.pg.wait_for_selector(f'{b}:not([disabled])')
        self.assertEqual(self.texto(b), "Testar no meu celular")
        self.clicar(b)
        self.assertEqual(self.esperar_aviso("Aviso"), "Aviso enviado para o seu celular.")
        self.assertEqual(self.js("window._tipo"), "email", "o aviso das faturas, não o das dicas")

    def test_testar_com_erro_do_servidor(self):
        self.abrir_opcoes({"dicas_aviso": True, "dicas_para": ["person.ana"]})
        self.trocar_api("avisoTestar", "async () => { throw new Error('O Home Assistant não entregou o aviso.') }")
        self.pg.wait_for_selector('#op-dicas [data-a="aviso-testar"]:not([disabled])')
        self.clicar('#op-dicas [data-a="aviso-testar"]')
        self.assertEqual(self.esperar_aviso("entregou"), "O Home Assistant não entregou o aviso.")

    def test_testar_inativo_sem_celular(self):
        sem = [dict(p, celular=False) for p in self.PESSOAS]
        self.abrir_opcoes({"dicas_aviso": True, "dicas_para": ["person.ana"]}, pessoas=sem)
        self.pg.wait_for_selector("#op-dicas .quem-p")
        b = self.pg.locator('#op-dicas [data-a="aviso-testar"]')
        self.assertTrue(b.is_disabled())
        self.assertIsNone(b.get_attribute("title"), "1.171.0: no celular o title não aparece")
        self.assertEqual(self.texto("#op-dicas .op-porque"), "Nenhum celular ligado a você no Home Assistant.")

    def test_fora_do_home_assistant(self):
        self.trocar_api("avisoPessoas", "async () => ({ pessoas: null, erro: 'Fora do Home Assistant não dá para avisar no celular.' })")
        self.js("(T.S.avisoPessoas = undefined, T.S.avisoPedido = null, true)")
        self.abrir(base(bancos=BANCOS, ajustes={"dicas_aviso": True}))
        self.ir_mais("config", "opcoes")
        self.pg.wait_for_function("() => !document.querySelector('#op-dicas .nota').textContent.includes('Procurando')")
        self.assertEqual(self.texto("#op-dicas .nota"), "Fora do Home Assistant não dá para avisar no celular.")
        self.assertTrue(self.pg.locator('#op-dicas [data-a="aviso-testar"]').is_disabled())

    def test_sem_pessoas_e_pedido_que_falha(self):
        self.abrir_opcoes({"dicas_aviso": True}, pessoas=[])
        self.pg.wait_for_function("() => !document.querySelector('#op-dicas .nota').textContent.includes('Procurando')")
        self.assertEqual(self.texto("#op-dicas .nota"), "Nenhuma pessoa da casa no Home Assistant.")
        self.trocar_api("avisoPessoas", "async () => ({ pessoas: null })")
        self.js("(T.S.avisoPessoas = undefined, T.S.avisoPedido = null, T.render(), true)")
        self.pg.wait_for_function("() => !document.querySelector('#op-dicas .nota').textContent.includes('Procurando')")
        self.assertEqual(self.texto("#op-dicas .nota"), "Não consegui ver as pessoas da casa.")
        # 1.192.0: o pedido que nem chegou diz o que houve, com o Tentar de novo
        self.trocar_api("avisoPessoas", "async () => { throw new Error('O GerencIA parou.') }")
        self.js("(T.S.avisoPessoas = undefined, T.S.avisoPedido = null, T.render(), true)")
        self.pg.wait_for_selector('#op-dicas [data-a="falta-de-novo"]')
        self.assertEqual(self.texto("#op-dicas .status"), "O GerencIA parou.")


class TestAtalhosParaMais(TelaMais):
    """Os atalhos do Início para um quadro de Mais abrem a tela (e a aba de Configurações) onde ele está."""

    def atalho(self, ancora):
        self.abrir(base(bancos=BANCOS), ui={"maisTela": "", "maisAba": "aparencia"})
        # o botão entra e é tocado no mesmo passo (a tela pode se redesenhar no meio e levar o botão embora)
        self.js("(document.querySelector('#app').insertAdjacentHTML('beforeend', `<button id=at data-a=tab data-v=mais data-ancora=${a}>x</button>`), document.getElementById('at').click(), true)", ancora)
        self.esperar()
        return self.js("[T.S.ui.maisTela, T.S.ui.maisAba]")

    def test_dicas_abre_mais_invest(self):  # 1.140.0: as Dicas de economia foram para o Invest, depois das Oportunidades
        self.assertEqual(self.atalho("dicas"), ["invest", "aparencia"])
        self.assertTrue(self.visivel("#dicas"))

    def test_indices_abre_mais_invest(self):
        self.assertEqual(self.atalho("indices"), ["invest", "aparencia"])

    def test_ia_abre_configuracoes_nas_integracoes(self):
        self.assertEqual(self.atalho("ia"), ["config", "integracoes"])
        self.assertTrue(self.visivel("#ia"))

    def test_ancora_desconhecida_abre_o_menu(self):
        self.assertEqual(self.atalho("outra"), ["", "aparencia"])
        self.assertEqual(self.conta("#app .menu-row"), 9, "1.157.0: com as Categorias; 1.159.0: com os Gráficos")


class TestMenuMais(TelaMais):
    """Mais é um menu (como no InventarIA): uma linha por função, cada uma com a sua tela, e Configurações e Sobre por último.
    Numa tela, "‹ Mais" no alto, o Voltar do celular e arrastar para a direita voltam ao menu; Mais fica marcado embaixo."""

    LINHAS = [("Bancos", "Quem tem conta e os cartões."), ("Fixos", "Os gastos e recebimentos de todo mês."),
              ("Categorias", "O nome e a cor de cada categoria."),
              ("Índices e oportunidades", "O CDI e a Selic, onde investir e como economizar."), ("Benefícios", "Salas VIP, créditos e vantagens dos seus planos e cartões."),
              ("Gráficos", "Fluxo de caixa, gastos e patrimônio."), ("Relatório", "Patrimônio, benefícios e oportunidades, em PDF."),
              ("Configurações", "Integrações, dados, aparência e opções."), ("Sobre", "CorrerIA Code, os apps e o GitHub.")]
    # tela: (título, os quadros que ela tem)
    TELAS = {"bancos": ("Bancos", ["bancos"]), "caixa": ("Fixos", ["fixos"]), "categorias": ("Categorias", ["categorias", "categorias-rec"]),
             "invest": ("Índices e oportunidades", ["indices", "oportunidades", "dicas"]), "beneficios": ("Benefícios", ["beneficios", "ben-cartoes", "metas"]), "config": ("Configurações", ["outros-apps", "bens", "correria", "ia", "memoria-ia", "falar", "uso-ia", "email", "senhas-pdf", "compras", "energia", "salario-hora", "cotacoes", "sensores"]),
             "sobre": ("Sobre", ["por-que", "os-apps"])}

    def no_menu(self):
        return self.js("[T.S.ui.tab, T.S.ui.maisTela, document.querySelector('#app .cab h1').textContent, !!document.querySelector('#app .menu-list')]") == ["mais", "", "Mais", True]

    def marcada(self):
        return self.js("[...document.querySelectorAll('#nav [aria-current=\"page\"]')].map(e => e.dataset.v)")

    def test_as_linhas_do_menu_na_ordem_com_configuracoes_e_sobre_por_ultimo(self):
        self.abrir(base(bancos=BANCOS))
        self.ir("mais")
        self.assertTrue(self.no_menu())
        linhas = self.js("[...document.querySelectorAll('#app .menu-row')].map(r => [r.querySelector('b').textContent, r.querySelector('.mb > span').textContent])")
        self.assertEqual([tuple(x) for x in linhas], self.LINHAS)
        self.assertEqual(self.js("[...document.querySelectorAll('#app .menu-row')].map(r => r.dataset.v || r.dataset.a)"),
                         ["bancos", "caixa", "categorias", "invest", "beneficios", "graficos", "relatorio", "config", "sobre"])
        self.assertEqual(self.conta("#app .menu-row .mais-ic svg"), 9, "cada linha com o ícone no quadradinho")
        # 1.105.1 (o PADROES.md, o Mais): um cartão, com a linha fina entre as linhas e nenhuma no fim
        caixa = self.js("(() => { const u = getComputedStyle(document.querySelector('#app .menu-list')); const rs = [...document.querySelectorAll('#app .menu-row')].map(r => getComputedStyle(r)); return [u.borderTopWidth, parseFloat(u.borderRadius) > 0, rs[0].borderTopWidth, rs[1].borderTopWidth, rs[rs.length - 1].borderBottomWidth]; })()")
        self.assertEqual(caixa, ["1px", True, "0px", "1px", "0px"])
        # o balão do Conversar é o redondo dos outros apps, sem os pontinhos
        self.assertEqual(self.js("T.P.chat.split('<path').length - 1"), 1)
        self.assertEqual(self.conta("#app .uplink"), 0, "no menu não há ‹ Mais")
        self.assertEqual(self.conta("#app .sync"), 0, "nem a linha embaixo do título")
        self.assertEqual(self.conta("#app .mais-abas"), 0, "as abas ficaram em Configurações")
        self.assertEqual(self.marcada(), ["mais"])
        self.assertEqual(self.conta('#nav [data-v="mais"] svg circle'), 3, "o ícone de Mais são três pontos")

    def test_com_bens_a_linha_do_invest_fica_igual(self):
        # 1.140.0: o Valor dos bens por ano foi para Configurações › Opções; a linha do Invest não fala mais dele
        carro = {"id": "carro", "nome": "Carro", "tipo": "bens", "valor": 30000, "data_valor": "2026-11-02", "indexador": "deprecia", "taxa": 15, "categoria_bem": "veiculos"}
        self.abrir(base(bancos=BANCOS, investimentos=[carro]), ui={"tab": "mais"})
        self.assertEqual(self.linha("#app .menu-row", "Índices"), "Índices e oportunidades O CDI e a Selic, onde investir e como economizar.")

    def test_cada_linha_abre_a_sua_tela_com_mais_no_alto(self):
        self.abrir(base(bancos=BANCOS))
        for tela, (titulo, quadros) in self.TELAS.items():
            with self.subTest(tela):
                self.ir("mais")
                self.clicar(f'#app .menu-row[data-v="{tela}"]')
                self.assertEqual(self.js("[T.S.ui.tab, T.S.ui.maisTela, history.state && history.state.tela]"), ["mais", tela, tela])
                self.assertEqual(self.texto("#app .cab h1"), titulo)
                self.assertEqual(self.texto("#app .cab .uplink").strip(), "Mais")
                self.assertEqual(self.js("[...document.querySelectorAll('#app .mais-painel > section.card')].map(s => s.id)"), quadros)
                self.assertEqual(self.marcada(), ["mais"], "Mais continua marcado embaixo")
                self.assertEqual(self.conta("#app .menu-list"), 0)

    def test_configuracoes_em_abas_e_a_aba_fica_guardada(self):
        self.abrir(base(bancos=BANCOS))
        self.ir_mais("config")
        self.assertEqual([t.strip() for t in self.textos("#app .mais-abas button")], ["Integrações", "Dados", "Aparência", "Opções"])
        for aba, quadros in (("dados", ["exportar", "backup", "importar", "versoes", "onde", "zerar"]), ("aparencia", ["tema", "cor"]),
                             ("opcoes", ["op-inicio", "op-dicas", "op-caixa", "op-invest", "op-oport", "op-ben"])):
            self.clicar(f'#app .mais-abas [data-v="{aba}"]')
            self.assertEqual(self.js("[...document.querySelectorAll('#app .mais-painel > section.card')].map(s => s.id)"), quadros)
            self.assertEqual(self.js("document.querySelector('#app .mais-abas [aria-selected=\"true\"]').dataset.v"), aba)
        self.assertEqual(self.texto("#app .cab h1"), "Configurações", "trocar de aba não troca de tela")
        self.ir("inicio")
        self.ir_mais("config")
        self.assertEqual(self.js("T.S.ui.maisAba"), "opcoes", "volta na última aba")
        self.assertEqual(self.guardado()["maisAba"], "opcoes")

    def test_adicionar_so_com_o_mais(self):
        # 1.58.0, em todos os apps da família: o botão do meio só com o +, o nome no aria-label, no meio da barra
        self.abrir(base(bancos=BANCOS))
        self.assertEqual(self.js("document.querySelector('#nav .add').textContent.trim()"), "")
        self.assertEqual(self.js("document.querySelector('#nav .add').getAttribute('aria-label')"), "Adicionar")
        meio = self.js("""(() => { const c = (e) => { const r = e.getBoundingClientRect(); return r.top + r.height / 2; };
          return Math.abs(c(document.querySelector('#nav .add .pill')) - c(document.querySelector('#nav [data-v="inicio"]'))); })()""")
        self.assertLessEqual(meio, 3, "o + no meio da barra")
        self.clicar('#nav [data-a="novo"]')
        self.assertEqual(self.folha(), "Adicionar")

    def test_atalho_no_celular(self):
        # Opções › Atalho no celular: o caminho do app no Home Assistant e o Copiar; fora do Home Assistant, nada
        self.abrir(base(bancos=BANCOS), ui={"tab": "mais", "maisTela": "config", "maisAba": "opcoes"})
        self.assertEqual(self.conta("#op-atalho"), 0, "fora do Home Assistant, sem o cartão")
        self.js("(T.S.atalho = '/app/a1b2c3d4_gerencia', T.render(), true)")
        self.addCleanup(lambda: self.js("(T.S.atalho = null, true)"))
        self.assertEqual(self.js("document.querySelector('#op-atalho-c').value"), "/app/a1b2c3d4_gerencia")
        self.assertIn("Gerenciar atalhos", self.texto("#op-atalho .passos"))
        self.assertEqual(self.js("[...document.querySelectorAll('#app .mais-painel > section.card')].map(s => s.id).pop()"), "op-atalho", "por último")
        self.clicar('#op-atalho [data-a="copiar"]')
        self.pg.wait_for_function("() => /Copiado|Toque e segure/.test(document.querySelector('#toast') ? document.querySelector('#toast').textContent : '')")
        self.assertEqual(self.js("document.activeElement.id"), "op-atalho-c", "o texto fica selecionado")
        self.assertFalse(self.js("document.documentElement.scrollWidth > innerWidth"), "nada sai da tela")
        self.addCleanup(lambda: self.pg.set_viewport_size({"width": self.LARGURA, "height": self.ALTURA}))
        for w in (390, 320):  # o caminho inteiro à vista, sem cortar
            self.pg.set_viewport_size({"width": w, "height": 844})
            self.assertTrue(self.js("(e => e.scrollWidth <= e.clientWidth)(document.querySelector('#op-atalho-c'))"), f"{w} px: o caminho cortado")

    def test_1_57_1_campos_de_texto_guardam_o_tamanho(self):
        # textareas.js (o mesmo arquivo dos outros apps): aumentado, o campo volta do mesmo tamanho na próxima vez
        self.abrir(base(bancos=BANCOS))
        self.js("""(() => { const t = document.createElement('textarea'); t.id = 'tz-teste'; document.body.append(t); return true; })()""")
        self.pg.wait_for_function("document.getElementById('tz-teste').style.resize === 'vertical'")
        self.js("(document.getElementById('tz-teste').style.height = '230px', true)")
        self.pg.wait_for_timeout(700)
        self.js("(document.getElementById('tz-teste').remove(), true)")
        self.js("""(() => { const t = document.createElement('textarea'); t.id = 'tz-teste'; document.body.append(t); return true; })()""")
        self.pg.wait_for_function("document.getElementById('tz-teste').style.height === '230px'")
        self.js("(document.getElementById('tz-teste').remove(), true)")

    def test_versoes_anteriores_explicam_quando_guardam(self):
        self.abrir(base(bancos=BANCOS), ui={"tab": "mais", "maisTela": "config", "maisAba": "dados"})
        self.assertEqual(self.texto("#versoes .painel-lead"), "O app guarda uma cópia sozinho enquanto você usa e antes de importar, restaurar ou começar do zero.")

    def test_mais_no_alto_volta_ao_menu(self):
        self.abrir(base(bancos=BANCOS))
        self.ir_mais("bancos")
        self.clicar("#app .uplink")
        self.assertTrue(self.no_menu())
        self.pg.wait_for_function("!(history.state && history.state.tela)")
        self.assertEqual(self.marcada(), ["mais"])
        # 1.171.0 (o dono: "O nome resolvia lá embaixo deve ficar com ia colorido igual o correria, vale para todos os apps")
        cores = self.js("""(() => { const c = s => getComputedStyle(document.querySelector(s)).color;
          return [document.querySelector('#app .foot b').textContent, c('#app .foot b .ia') === c('.marca span'), c('#app .foot b .ia') !== c('#app .foot b')]; })()""")
        self.assertEqual(cores, ["GerencIA", True, True], "o «IA» do rodapé na cor da marca")

    def test_voltar_do_celular_volta_ao_menu(self):
        self.abrir(base(bancos=BANCOS))
        for tela in self.TELAS:
            with self.subTest(tela):
                self.ir_mais(tela)
                self.voltar()
                self.assertTrue(self.no_menu())
                self.assertEqual(self.guardado()["maisTela"], "", "o menu fica guardado")

    def test_voltar_com_uma_janela_aberta_fecha_so_a_janela(self):
        self.abrir(base(bancos=BANCOS))
        self.ir_mais("bancos")
        self.clicar('#bancos [data-a="banco"][data-id="b-azul"]')
        self.assertEqual(self.folha(), "Editar banco")
        self.voltar()
        self.assertEqual((self.folha(), self.texto("#app .cab h1")), (None, "Bancos"), "fechou a janela e ficou em Bancos")
        self.clicar('#bancos [data-a="banco"][data-id="b-verde"]')
        self.clicar('.folha-cab [data-a="fechar"]')
        self.assertEqual(self.texto("#app .cab h1"), "Bancos", "o X também fica em Bancos")
        self.voltar()
        self.assertTrue(self.no_menu(), "o Voltar seguinte volta ao menu")

    def test_mais_embaixo_numa_tela_volta_ao_menu(self):
        self.abrir(base(bancos=BANCOS))
        self.ir_mais("caixa")
        self.ir("mais")
        self.assertTrue(self.no_menu())

    def test_sair_pela_barra_de_baixo_e_o_voltar_nao_cai_na_tela(self):
        self.abrir(base(bancos=BANCOS))
        self.ir_mais("invest")
        self.ir("caixa")
        self.pg.wait_for_function("!(history.state && history.state.tela)")
        self.assertEqual(self.texto("#app .cab h1"), "Caixa")
        self.ir("mais")
        self.assertTrue(self.no_menu(), "Mais abre o menu, não a última tela")

    def test_atalho_do_inicio_volta_para_o_inicio_e_mais_no_alto_vai_ao_menu(self):
        self.abrir(base(bancos=BANCOS, investimentos=[INV_CDB]))
        self.js("(Object.assign(T.S.d.indices, {fonte: 'bcb', auto: true, atualizado_em: '2026-10-28T09:00:00-03:00'}), T.render(), true)")  # parados: no aviso (1.56.1)
        self.pg.locator("#app .op", has_text="Índices").first.click()
        self.esperar()
        self.assertEqual(self.texto("#app .cab h1"), "Índices e oportunidades")
        self.clicar("#app .uplink")
        self.assertTrue(self.no_menu())

    def test_caixa_diz_quantos_fixos_e_categorias(self):
        self.abrir(base(bancos=BANCOS, recorrencias=FIXOS), ui={"tab": "mais", "maisTela": "caixa"})
        # 1.111.0 (o dono: "pode eliminar para sempre essa linha… ocupa espaço desnecessário, em todos os apps"): sem a linha
        # «4 fixos · N categorias» (ou «Nenhum fixo») embaixo do título
        self.assertEqual(self.conta("#app .sync"), 0)
        self.abrir(base(bancos=BANCOS), ui={"tab": "mais", "maisTela": "caixa"})
        self.assertEqual(self.conta("#app .sync"), 0)

    def test_relatorio_e_uma_tela_do_mais(self):
        """1.120.0 (o dono: "pq o relatório do inventaria trás e deixa o menu lateral…"; "Igual ao InventarIA"): o
        Relatório de patrimônio é uma tela do Mais, com o ‹ Mais, o Baixar PDF em cima e a parte do servidor embaixo."""
        self.abrir(base(bancos=BANCOS), ui={"tab": "mais"})
        self.clicar('#app .menu-row[data-v="relatorio"]')
        self.assertEqual(self.js("[T.S.ui.tab, T.S.ui.maisTela]"), ["mais", "relatorio"])
        self.assertEqual(self.texto("#app .uplink").strip(), "Mais")
        self.assertEqual(self.texto("#app .rel-tools").strip(), "Baixar PDF")
        self.assertEqual(self.js("document.getElementById('rel-corpo').shadowRoot.querySelector('p').textContent"), "Na prévia, o relatório não abre.")
        self.clicar("#app .uplink")
        self.assertTrue(self.no_menu(), "o ‹ Mais volta ao menu")

    def test_1_189_apontamento_de_horas_no_financeiro(self):
        # o dono: "Apontamento de horas podem aparecer no relatório mediante opção"
        d = base(bancos=BANCOS)
        self.abrir(d, ui={"tab": "mais", "relAba": "graficos"})
        self.clicar('#app .menu-row[data-v="relatorio"]')
        self.assertEqual(self.js("document.querySelectorAll('#app [data-a=relgr-horas]').length"), 0, "sem o Salário por hora, sem a chave")
        d["ajustes"]["hora_on"] = True
        self.abrir(d, ui={"tab": "mais", "relAba": "graficos"})
        self.clicar('#app .menu-row[data-v="relatorio"]')
        self.assertEqual(self.js("document.querySelector('#app [data-a=relgr-horas]').getAttribute('aria-checked')"), "false", "desligada de início")
        self.assertEqual(self.js("document.querySelector('#app .rel-tools a').getAttribute('href')"), "relatorio-graficos.pdf")
        self.assertIn("Apontamento de horas", self.texto("#app .rel-horas"))
        self.clicar('#app [data-a="relgr-horas"]')
        self.assertEqual(self.js("document.querySelector('#app [data-a=relgr-horas]').getAttribute('aria-checked')"), "true")
        self.assertEqual(self.js("document.querySelector('#app .rel-tools a').getAttribute('href')"), "relatorio-graficos.pdf?horas=1", "o PDF com as horas")

    def test_1_143_relatorio_de_oportunidades_e_uma_tela_do_mais(self):
        """1.143.0 (o dono: "dom mesmo jeito que temos o relatório de patrimonio, quero um relatório de oportunidades e
        beneficios"): o Mostrar (Tudo, Benefícios, Oportunidades) nos Filtros. 1.145.0 (o dono: "deixa o relatório como está,
        e a parte do relatório de beneficios deve ficar dentro do relatório… separado por aba"): é a aba Benefícios e
        oportunidades do Relatório."""
        self.abrir(base(bancos=BANCOS), ui={"tab": "mais"})
        self.clicar('#app .menu-row[data-v="relatorio"]')
        self.assertEqual(self.textos("#app .rel-abas [role=tab]"), ["Patrimônio", "Financeiro", "Benefícios e oportunidades"], "1.166.0: a dos gráficos no meio; 1.174.0: chamada Financeiro")
        self.assertEqual(self.js("document.querySelector('#app .rel-abas [aria-selected=true]').dataset.v"), "patrimonio")
        self.clicar('#app .rel-abas [data-v="ob"]')
        self.assertEqual(self.js("[T.S.ui.tab, T.S.ui.maisTela, T.S.ui.relAba, history.state && history.state.tela]"), ["mais", "relatorio", "ob", "relatorio"])
        self.assertEqual(self.texto("#app .cab h1"), "Relatório")
        self.assertEqual(self.js("document.querySelector('#app .rel-abas [aria-selected=true]').dataset.v"), "ob")
        self.assertEqual(self.texto("#app .uplink").strip(), "Mais")
        self.assertEqual(self.textos("#app .rel-quem button"), ["Tudo", "Benefícios", "Oportunidades"])
        self.assertEqual(self.js("[...document.querySelectorAll('#app .rel-quem button')].map(b => b.getAttribute('aria-pressed'))"), ["true", "false", "false"])
        self.assertIn("Baixar PDF", self.texto("#app .rel-tools"))
        self.assertEqual(self.js("document.querySelector('#app .rel-tools a').getAttribute('href')"), "relatorio-oportunidades.pdf?mostrar=tudo")
        self.assertEqual(self.js("document.getElementById('rel-corpo').shadowRoot.querySelector('p').textContent"), "Na prévia, o relatório não abre.")
        self.clicar('#app .rel-quem button[data-v="oportunidades"]')
        self.assertEqual(self.js("document.querySelector('#app .rel-tools a').getAttribute('href')"), "relatorio-oportunidades.pdf?mostrar=oportunidades")
        self.assertEqual(self.js("document.querySelector('#app .rel-quem .on').dataset.v"), "oportunidades")
        self.clicar("#filtros-relob")
        self.assertEqual(self.texto("#filtros-relob .agrupar-val"), "· Oportunidades", "fechado, o Filtros diz o escolhido")
        self.clicar("#filtros-relob")
        for w in (390, 320):
            self.pg.set_viewport_size({"width": w, "height": 700})
            self.pg.wait_for_timeout(200)
            self.pg.evaluate("() => window.semCorte && window.semCorte.conferir(document)")  # 1.185.0: o semcorte.js confere de novo quando a largura muda
            self.assertLessEqual(self.js("document.documentElement.scrollWidth"), w, "o Mostrar cabe")
            self.assertLessEqual(self.js("(b => b.scrollWidth - b.clientWidth)(document.querySelector('#app .rel-quem [data-v=oportunidades] span'))"), 0, "o Oportunidades cabe no botão")
        self.pg.set_viewport_size({"width": self.LARGURA, "height": self.ALTURA})
        # a aba fica guardada: de volta ao Relatório, a mesma; o caminho de antes (relob) abre nela
        self.clicar('#app .rel-abas [data-v="patrimonio"]')
        self.assertEqual(self.js("document.querySelector('#app .rel-tools a').getAttribute('href')"), "relatorio.pdf")
        self.js("T.irPara('mais', null, 'relob')")
        self.assertEqual(self.js("[T.S.ui.maisTela, T.S.ui.relAba]"), ["relatorio", "ob"])
        self.assertIn("relatorio-oportunidades.pdf?", self.js("document.querySelector('#app .rel-tools a').getAttribute('href')"))
        self.clicar("#app .uplink")
        self.assertTrue(self.no_menu())

    def test_nada_passa_da_largura_no_celular_estreito(self):
        self.pg.set_viewport_size({"width": 320, "height": 700})
        self.addCleanup(lambda: self.pg.set_viewport_size({"width": self.LARGURA, "height": self.ALTURA}))
        self.abrir(base(bancos=BANCOS, investimentos=INVS, recorrencias=FIXOS))
        largura = "document.documentElement.scrollWidth"
        self.ir("mais")
        self.assertLessEqual(self.js(largura), 320, "o menu")
        for tela in self.TELAS:
            with self.subTest(tela):
                self.ir_mais(tela)
                self.assertLessEqual(self.js(largura), 320)


class TestMaisSobre(TelaMais):
    """Mais › Sobre, a última linha do menu: quem faz os apps (CorrerIA Code) e por que o nome, os sete apps da família,
    cada um com a sua linha e o link para o GitHub (este marcado com a versão), e Meu GitHub. A mesma página do CronologIA."""

    GH = "https://github.com/diegozapella63"
    APPS = [("CronologIA", "cronologia-ha", "Agenda da família, remédios, rotinas e placar."),
            ("ResolvIA", "resolvia-ha", "Listas de tarefas com prazos, pontos e repetição."),
            ("GerencIA", "gerencia-ha", "Finanças da casa: caixa, cartões e investimentos."),
            ("InventarIA", "inventario-ha", "Inventário da casa: cômodos, itens e valores."),
            ("EconomIA", "economia-ha", "Lista de compras com o melhor preço perto de casa."),
            ("MemorIA", "memoria-ha", "Cadernos de anotação que abrem na hora certa."),
            ("OdisseIA", "odisseia", "Filmes, séries, jogos e livros da casa."),
            ("CorrerIA", "correria-ha", "Pergunte e peça a qualquer app, na Conversa ou no WhatsApp.")]

    def versao(self):
        """A versão do config.yaml (a mesma do app.js e do server.py)."""
        with open(os.path.join(RAIZ, "gerencia", "config.yaml"), encoding="utf-8") as f:
            return re.search(r'^version:\s*"?([\d.]+)', f.read(), re.M).group(1)

    def abrir_sobre(self):
        self.abrir(base(bancos=BANCOS))
        self.ir_mais("sobre")

    def test_a_ultima_linha_do_menu_com_o_icone_de_informacao(self):
        self.abrir(base(bancos=BANCOS))
        self.ir("mais")
        ultima = self.pg.locator("#app .menu-row").last
        self.assertEqual((ultima.get_attribute("data-a"), ultima.get_attribute("data-v")), ("mais-tela", "sobre"))
        self.assertEqual(" ".join(ultima.inner_text().split()), "Sobre CorrerIA Code, os apps e o GitHub.")
        self.assertEqual(self.js("document.querySelector('#app .menu-row[data-v=\"sobre\"] .mais-ic svg').innerHTML"),
                         self.js("(d => (d.innerHTML = T.ic('info'), d.firstChild.innerHTML))(document.createElement('div'))"), "o ícone de informação")

    def test_o_alto_com_o_nome_o_que_faz_e_o_lema(self):
        self.abrir_sobre()
        self.assertEqual(self.js("[T.S.ui.maisTela, history.state && history.state.tela]"), ["sobre", "sobre"])
        self.assertEqual((self.texto("#app .cab h1"), self.texto("#app .uplink").strip()), ("Sobre", "Mais"))
        self.assertEqual((self.conta("#app .sync"), self.conta("#app .foot")), (0, 0), "a versão já está em Este app: sem a linha do alto nem o rodapé")
        self.assertEqual(self.js("document.querySelector('.sb-nome').innerHTML"), "Correr<span>IA</span> Code", "o IA na cor de destaque")
        self.assertEqual(self.js("getComputedStyle(document.querySelector('.sb-nome span')).color"),
                         self.js("getComputedStyle(document.querySelector('.cab .brand span')).color"), "a mesma cor do IA de GerencIA no alto")
        self.assertEqual(self.js("document.querySelector('.sb-oque').textContent"), "desenvolvimento de softwares")
        self.assertEqual(self.js("getComputedStyle(document.querySelector('.sb-oque')).textTransform"), "uppercase")
        self.assertEqual(self.texto(".sb-lema"), "Feito na correria, rodado pela IA.")
        self.assertEqual(self.js("getComputedStyle(document.querySelector('.sb-lema')).fontStyle"), "italic")
        self.assertEqual(self.conta(".sobre-topo .sb-raio svg"), 1, "o raio")

    def test_por_que_correria(self):
        self.abrir_sobre()
        self.assertEqual(self.texto("#por-que .mais-head h2"), "Por que CorrerIA?")
        self.assertEqual(self.texto("#por-que .sb-txt"), "Porque eu sou um programador sem tempo: vivo na correria. Então eu uso a IA para rodar tudo isso aqui. "
                                                         "Ela escreve, testa e publica; eu dou as ideias e reclamo dos botões tortos.")

    def test_os_sete_apps_cada_um_com_a_linha_e_o_github(self):
        self.abrir_sobre()
        self.assertEqual(self.texto("#os-apps .mais-head h2"), "Os apps")
        # 1.193.4: os cartões do Sobre fecham pelo título, e o aparelho lembra; o Fechar tudo fica no alto
        self.js("(T.fechadas().add('os-apps'), T.render(), true)")
        self.addCleanup(lambda: self.js("(T.fechadas().delete('os-apps'), true)"))
        self.assertEqual(self.js("[...document.querySelectorAll('.sb-pagina .card')].map(c => [c.classList.contains('fechada'), c.querySelector('.mais-head').getAttribute('aria-expanded')])"),
                         [[False, 'true'], [True, 'false']])
        self.pg.wait_for_selector(".sb-pagina > .dobrar-linha > .dobrar-tudo:not([hidden])")
        self.clicar("#os-apps .mais-head")
        self.assertTrue(self.js("document.querySelector('#os-apps .sb-apps').offsetHeight > 0"))
        linhas = self.js("[...document.querySelectorAll('#os-apps .sb-app')].map(a => [a.querySelector('.sb-wm').textContent, a.getAttribute('href'), a.querySelector('.mb > span').textContent])")
        self.assertEqual([tuple(x) for x in linhas], [(n, f"{self.GH}/{r}", t) for n, r, t in self.APPS])
        self.assertEqual(self.js("[...document.querySelectorAll('#os-apps .sb-wm')].map(w => w.innerHTML)"),
                         [f"{n[:-2]}<span>IA</span>" for n, _, _ in self.APPS], "o IA de cada nome na cor de destaque, sem espaço no meio")
        self.assertEqual(self.conta("#os-apps .sb-app .mais-ic svg"), 8, "cada app com o seu ícone")

    def test_este_app_marcado_com_a_versao(self):
        self.abrir_sobre()
        v = self.versao()
        self.assertEqual(self.js("T.VERSAO"), v, "a mesma versão do config.yaml")
        aqui = self.pg.locator("#os-apps .sb-app.aqui")
        self.assertEqual(aqui.count(), 1)
        self.assertEqual(aqui.get_attribute("href"), f"{self.GH}/gerencia-ha")
        self.assertEqual(self.textos("#os-apps .sb-aqui"), [f"Este app · v{v}"])

    def test_os_oito_links_abrem_fora_e_meu_github(self):
        self.abrir_sobre()
        links = self.js("[...document.querySelectorAll('#app .sb-pagina a')].map(a => [a.getAttribute('href'), a.target, a.rel])")
        self.assertEqual(links, [[f"{self.GH}/{r}", "_blank", "noopener"] for _, r, _ in self.APPS] + [[self.GH, "_blank", "noopener"]])
        gh = self.pg.locator("#app a.sb-github")
        self.assertEqual((gh.inner_text().strip(), gh.get_attribute("class")), ("Meu GitHub", "btn pri larga sb-github"))
        self.assertEqual(self.js("[...document.querySelectorAll('#app .sb-pagina a')].some(a => a.closest('[data-a]'))"), False, "um toque abre o link, não uma ação do app")

    def test_voltar_e_mais_no_alto_voltam_ao_menu(self):
        self.abrir_sobre()
        self.voltar()
        self.assertEqual(self.js("[T.S.ui.tab, T.S.ui.maisTela, !!document.querySelector('#app .menu-list')]"), ["mais", "", True], "o Voltar do celular")
        self.clicar('#app .menu-row[data-v="sobre"]')
        self.clicar("#app .uplink")
        self.assertEqual(self.js("[T.S.ui.tab, T.S.ui.maisTela, !!document.querySelector('#app .menu-list')]"), ["mais", "", True], "o ‹ Mais")
        self.pg.wait_for_function("!(history.state && history.state.tela)")

    def test_fica_guardado_e_reabre_em_sobre(self):
        self.abrir_sobre()
        self.assertEqual(self.guardado()["maisTela"], "sobre")
        self.abrir(base(bancos=BANCOS), ui={"tab": "mais", "maisTela": "sobre"})
        self.assertEqual(self.texto("#app .cab h1"), "Sobre")

    def test_de_320_px_ao_computador_nada_passa_da_borda(self):
        self.addCleanup(lambda: self.pg.set_viewport_size({"width": self.LARGURA, "height": self.ALTURA}))
        for w in (320, 390, 1280):
            with self.subTest(w):
                self.pg.set_viewport_size({"width": w, "height": 844})
                self.abrir(base(bancos=BANCOS), ui={"tab": "mais", "maisTela": "sobre"})
                self.assertLessEqual(self.js("document.documentElement.scrollWidth"), w)
                fora = self.js("""(() => { const p = document.querySelector('.sb-pagina').getBoundingClientRect();
                  return [...document.querySelectorAll('.sb-pagina .sobre-topo, .sb-pagina .card, .sb-pagina .sb-app, .sb-pagina .sb-github, .sb-pagina .sb-app b')]
                    .filter(x => { const b = x.getBoundingClientRect(); return b.left < p.left - 1 || b.right > p.right + 1; }).length; })()""")
                self.assertEqual(fora, 0)
                gh, card = self.js("[document.querySelector('.sb-github').getBoundingClientRect().width, document.querySelector('#os-apps').getBoundingClientRect().width]")
                self.assertAlmostEqual(gh, card, delta=1, msg="Meu GitHub da largura dos cartões")
                altura, fonte = self.js("(x => [x.getBoundingClientRect().height, parseFloat(getComputedStyle(x).fontSize)])(document.querySelector('.sb-oque'))")
                self.assertLess(altura, fonte * 2, "desenvolvimento de softwares numa linha só")
                self.assertLess(self.js("document.querySelector('.sb-nome').getBoundingClientRect().height"), 60, "CorrerIA Code numa linha só")

    def test_tema_claro_e_escuro(self):
        cores = {}
        for tema in ("claro", "escuro"):
            self.abrir(base(bancos=BANCOS, ajustes={"corrigir": True, "tema": tema}))
            self.ir_mais("sobre")
            cores[tema] = self.js("[getComputedStyle(document.body).backgroundColor, getComputedStyle(document.querySelector('.sobre-topo')).backgroundColor, getComputedStyle(document.querySelector('.sb-nome')).color]")
        self.assertNotEqual(cores["claro"][0], cores["escuro"][0])
        self.assertEqual(cores["claro"][1:], ["rgb(255, 255, 255)", "rgb(18, 24, 32)"], "no claro, o cartão branco e o nome escuro")
        self.assertEqual(cores["escuro"][1:], ["rgb(28, 28, 28)", "rgb(238, 242, 246)"], "no escuro, o cartão escuro (o do tema do Home Assistant) e o nome claro")


class TestNovidadesDaVersao1199(TelaMais):
    """1.199.0 (o dono, com as notas da versão dentro do app: "importante… isso vale para todos os apps?"): no Sobre, logo abaixo do cartão
    da CorrerIA Code, o que mudou na versão que está rodando e, numa linha que dobra, nas cinco de antes (o novidades.py)."""
    NOVAS = [{"versao": "1.199.0", "itens": ["**Caixa**: os gastos contra os do mês passado.", "Um <i>assim</i> e um ** sozinho."]},
             {"versao": "1.198.0", "itens": ["**Fixos**: a busca."]}, {"versao": "1.197.0", "itens": ["O **Falar** pelo Gemini."]}]

    def sobre(self, novas=None):
        limpa = "(delete window.GERENCIA_NOVIDADES, T.S.novidades = null, T.S.novAntes = false, true)"
        self.js(limpa)
        self.addCleanup(lambda: self.js(limpa))
        self.js("(window.GERENCIA_NOVIDADES = a, true)", self.NOVAS if novas is None else novas)
        self.abrir(base(bancos=BANCOS), ui={"tab": "mais", "maisTela": "sobre"})
        self.esperar()

    def test_o_cartao_logo_abaixo_da_correria_code(self):
        self.sobre()
        self.assertEqual(self.js("[...document.querySelectorAll('.sb-pagina > :is(.sobre-topo, .card)')].map(e => e.id || e.classList[0])"), ["sobre-topo", "novidades", "por-que", "os-apps"])
        self.assertEqual(self.texto("#novidades .mais-head h2"), "Novidades da versão")
        self.assertIn('d="m3 11 18-5v12L3 14v-3z"', self.js("document.querySelector('#novidades .mais-ic svg').innerHTML"), "o megafone")
        self.assertEqual(self.textos("#novidades .nov-v"), ["Versão 1.199.0"])
        self.assertEqual(self.js("[...document.querySelectorAll('#novidades .nov-l > li')].map(l => l.innerHTML)"),
                         ["<b>Caixa</b>: os gastos contra os do mês passado.", "Um &lt;i&gt;assim&lt;/i&gt; e um ** sozinho."], "o nome em negrito, e o resto como texto")
        medida = self.js("""(() => { const c = (s, p) => getComputedStyle(document.querySelector('#novidades ' + s), p), v = c('.nov-v'), l = c('.nov-l > li'), u = c('.nov-l');
          const cor = n => { const e = document.createElement('i'); e.style.color = `var(${n})`; document.body.append(e); const x = getComputedStyle(e).color; e.remove(); return x; };
          return [[v.fontSize, v.fontWeight, v.color === cor('--text-2')], [l.fontSize, l.lineHeight, l.color === cor('--text')], u.rowGap, c('.nov-l > li', '::marker').color === cor('--accent-text')]; })()""")
        self.assertEqual(medida, [["14px", "500", True], ["15px", "23.25px", True], "8px", True])

    def test_as_versoes_anteriores_dobram(self):
        self.sobre()
        linha = "#nov-antes"
        self.assertEqual((self.texto(linha), self.js("document.querySelector('#nov-antes').getAttribute('aria-expanded')"), self.conta(".nov-velhas")), ("Versões anteriores", "false", 0))
        fim = "Math.round(document.querySelector('#novidades').getBoundingClientRect().bottom - document.querySelector(a).getBoundingClientRect().bottom)"
        self.assertAlmostEqual(self.js(fim, linha + " > span"), 20, delta=3, msg="fechada, o respiro de sempre no fim do cartão")
        self.clicar(linha)
        self.assertEqual(self.js("document.querySelector('#nov-antes').getAttribute('aria-expanded')"), "true")
        self.assertEqual(self.textos("#novidades .nov-velhas .nov-v"), ["Versão 1.198.0", "Versão 1.197.0"])
        self.assertEqual(self.textos("#novidades .nov-velhas li"), ["Fixos: a busca.", "O Falar pelo Gemini."])
        self.js("(T.render(), true)")
        self.assertEqual(self.conta(".nov-velhas"), 1, "a tela que se desenha de novo não fecha")
        self.clicar(linha)
        self.assertEqual(self.conta(".nov-velhas"), 0)

    def test_fecha_pelo_titulo_como_os_outros(self):
        self.sobre()
        self.addCleanup(lambda: self.js("(T.fechadas().delete('novidades'), true)"))
        self.clicar("#novidades .mais-head")
        self.assertEqual(self.js("[document.querySelector('#novidades').classList.contains('fechada'), document.querySelector('#novidades .nov-l').getClientRects().length]"), [True, 0])
        self.clicar("#novidades .mais-head")
        self.assertEqual(self.js("document.querySelector('#novidades .nov-l').getClientRects().length"), 1)

    def test_uma_versao_so_e_nenhuma(self):
        self.sobre(self.NOVAS[:1])
        self.assertEqual((self.conta("#novidades"), self.conta("#nov-antes")), (1, 0))
        self.sobre([])
        self.assertEqual((self.conta("#novidades"), self.conta("#por-que")), (0, 1), "sem versões, sem o cartão")

    def test_nada_passa_da_largura(self):
        self.addCleanup(lambda: self.pg.set_viewport_size({"width": self.LARGURA, "height": self.ALTURA}))
        comprida = [{"versao": "1.199.0", "itens": ["**Um nome comprido**: https://exemplo.com/um-endereco-que-nao-tem-espaco-nenhum-para-quebrar-a-linha-no-celular"]}] * 2
        for w in (320, 390, 1280):
            self.pg.set_viewport_size({"width": w, "height": 844})
            self.sobre(comprida)
            self.clicar("#nov-antes")
            self.assertLessEqual(self.js("document.documentElement.scrollWidth"), w)
            self.assertEqual(self.js("[...document.querySelectorAll('#novidades *')].filter(e => e.scrollWidth > e.clientWidth + 1 && e.clientWidth).length"), 0, w)

    def test_a_previa_mostra_as_de_verdade(self):
        """O montar_previa.py põe na página o que o servidor diria (o novidades.ler do CHANGELOG.md)."""
        with tempfile.TemporaryDirectory() as pasta:
            saida = os.path.join(pasta, "p.html")
            subprocess.run([sys.executable, os.path.join(RAIZ, "tools", "montar_previa.py"), saida], check=True, capture_output=True)
            with open(saida, encoding="utf-8") as f:
                m = re.search(r"window\.GERENCIA_NOVIDADES = (\[.*?\]);</script>", f.read())
        import novidades
        self.assertEqual(json.loads(m.group(1).replace("<\\/", "</")), novidades.ler())


class TestBackupSozinho1199(TelaMais):
    """1.199.0: a chave Criar backup sozinho no cartão Backup na pasta share, ligada de início; quem faz é o servidor (test_novidades)."""

    def test_a_chave_ligada_de_inicio(self):
        self.abrir(base(), ui={"tab": "mais", "maisTela": "config", "maisAba": "dados"})
        linha = "#backup .linha-sw"
        self.assertEqual(self.js(f"(e => [e.querySelector('b').textContent.trim(), e.querySelector('span').textContent, e.previousElementSibling.matches('.bk-acoes')])(document.querySelector('{linha}'))"),
                         ["Criar backup sozinho", "Um por semana. Ficam os 10 últimos.", True], "embaixo dos botões")
        self.assertIn('d="M16 14v2.2l1.6 1"', self.js(f"document.querySelector('{linha} b svg').innerHTML"), "o calendar-clock")
        self.assertAlmostEqual(self.js(f"document.querySelector('{linha} b').getBoundingClientRect().top - document.querySelector('#backup .bk-acoes').getBoundingClientRect().bottom"), 18, delta=.5)
        chave = f'{linha} .sw[data-k="backup_auto"]'
        self.assertEqual(self.js(f"document.querySelector('{chave}').getAttribute('aria-checked')"), "true")
        self.clicar(chave)
        self.assertEqual((self.dados()["ajustes"]["backup_auto"], self.js(f"document.querySelector('{chave}').getAttribute('aria-checked')")), (False, "false"))
        self.clicar(chave)
        self.assertIs(self.dados()["ajustes"]["backup_auto"], True)

    def test_com_os_dados_que_nao_abriram(self):
        self.abrir(base(), ui={"tab": "mais", "maisTela": "config", "maisAba": "dados"})
        self.assertEqual(self.js("[...document.querySelectorAll('#backup .bk-acoes .btn, #backup .sw')].map(b => b.disabled)"), [False, False, False])
        self.js("(T.S.d.dados = { nao_abriu: true }, T.render(), true)")
        self.assertTrue(self.js("document.querySelector('#backup .sw').disabled"), "como o Criar backup")


class TestNavegacao(TelaMais):
    def setUp(self):
        self.js("(localStorage.removeItem('gerencia.ui'), true)")

    def nova_despesa_com_colar(self):
        """Nova despesa (pelo Adicionar do Caixa) e, por cima dela, Colar mensagem: duas janelas."""
        self.abrir(base(bancos=BANCOS), ui={"tab": "caixa"})
        self.clicar('#nav [data-a="novo"]')
        self.assertEqual(self.folha(), "Nova despesa", "no Caixa, o Adicionar já abre a despesa")
        self.clicar('.imp-tile[data-ini="texto"]')
        self.assertEqual((self.folha(), self.niveis()), ("Colar mensagem", 2))

    def test_janela_aberta_logo_depois_de_fechar_outra_fica_aberta(self):
        """Salvou uma janela e já abriu outra, antes do Voltar que a primeira deu no histórico chegar: a nova fica
        aberta (antes, esse Voltar atrasado fechava a nova), e o Voltar do celular fecha só ela."""
        self.abrir(base(bancos=BANCOS), ui={"tab": "mais", "maisTela": "config", "maisAba": "integracoes"})
        self.js("(T.abrirSenhaNova(), new Promise(r => setTimeout(r, 30)))")
        self.js("(T.fecharFolha(), T.abrirSenhaNova(), new Promise(r => setTimeout(r, 300)))")
        self.assertEqual((self.folha(), self.js("history.state && history.state.g")), ("Nova senha", 1), "aberta e no histórico")
        self.voltar()
        self.pg.wait_for_function("() => !window.GERENCIA_TESTE.FOLHA")
        self.assertEqual((self.js("T.S.ui.maisTela"), self.js("history.state && history.state.tela")), ("config", "config"), "fecha só a janela")
        # fechou também antes do Voltar chegar: nada sobra no histórico e a tela continua
        self.js("(T.abrirSenhaNova(), new Promise(r => setTimeout(r, 30)))")
        self.js("(T.fecharFolha(), T.abrirSenhaNova(), T.fecharFolha(), new Promise(r => setTimeout(r, 300)))")
        self.assertEqual((self.niveis(), self.js("T.S.ui.maisTela"), self.js("history.state && history.state.tela")), (0, "config", "config"))

    def test_menu_de_baixo_troca_de_aba(self):
        self.abrir(base(bancos=BANCOS, investimentos=INVS, lancamentos=LANC))
        for aba, titulo in (("caixa", "Caixa"), ("investimentos", "Investimentos"), ("mais", "Mais"), ("inicio", "Agora")):
            self.ir(aba)
            self.assertEqual(self.js("document.querySelector('.cab h1').textContent"), titulo)
            self.assertEqual(self.js("document.querySelector('#nav [aria-current=\"page\"]').dataset.v"), aba, "a aba aberta fica marcada")

    def test_aba_filtros_e_modos_ficam_guardados(self):
        self.abrir(base(bancos=BANCOS, investimentos=INVS, lancamentos=LANC))
        self.ir("caixa")
        self.clicar('[data-a="cx-modo"][data-v="fluxo"]')
        self.ir("investimentos")
        self.clicar('[data-a="filtro"][data-v="meus"]')
        self.ir_mais("config", "dados")
        g = self.guardado()
        self.assertEqual((g["tab"], g["cxModo"], g["filtro"], g["maisTela"], g["maisAba"]), ("mais", "fluxo", "meus", "config", "dados"))

    def test_descontar_ir_e_ocultar_bens_nao_ficam_guardados(self):
        carro = {"id": "carro", "nome": "Carro", "tipo": "bens", "valor": 30000, "data_valor": "2026-11-02", "indexador": "deprecia", "taxa": 15, "categoria_bem": "veiculos"}
        self.abrir(base(bancos=BANCOS, investimentos=[INV_CDB, carro]), ui={"tab": "investimentos", "gAnos": 10})
        self.clicar('[data-a="g"][data-k="gIR"]')
        self.clicar('[data-a="g"][data-k="gSemBens"]')
        self.assertEqual(self.js("[T.S.ui.gIR, T.S.ui.gSemBens]"), [True, True], "ligados na tela")
        g = self.guardado()
        self.assertNotIn("gIR", g)
        self.assertNotIn("gSemBens", g)
        self.assertEqual(g["gAnos"], 10, "o resto fica guardado")

    def test_voltar_do_celular_fecha_so_a_janela_de_cima(self):
        self.nova_despesa_com_colar()
        self.voltar()
        self.assertEqual((self.folha(), self.niveis()), ("Nova despesa", 1))
        self.voltar()
        self.assertEqual(self.niveis(), 0)

    def test_voltar_com_tres_janelas_fecha_uma_de_cada_vez(self):
        self.nova_despesa_com_colar()
        self.js("(T.abrirFolha(() => ({ titulo: 'Terceira', corpo: '<p>três</p>' }), null, true), true)")
        self.assertEqual((self.folha(), self.niveis()), ("Terceira", 3))
        self.voltar()
        self.assertEqual((self.folha(), self.niveis()), ("Colar mensagem", 2))
        self.voltar()
        self.assertEqual((self.folha(), self.niveis()), ("Nova despesa", 1))
        self.voltar()
        self.assertEqual(self.niveis(), 0)

    def test_x_volta_para_a_janela_de_baixo(self):
        self.nova_despesa_com_colar()
        self.clicar('.folha-cab [data-a="fechar"]')
        self.assertEqual((self.folha(), self.niveis()), ("Nova despesa", 1))

    def test_tocar_fora_volta_para_a_janela_de_baixo(self):
        # 1.130.2: sem o Cancelar no pé; o toque fora fecha só a de cima, como o X
        self.nova_despesa_com_colar()
        self.pg.mouse.click(5, 5)
        self.assertEqual((self.folha(), self.niveis()), ("Nova despesa", 1))

    def test_o_que_foi_digitado_na_janela_de_baixo_continua_ao_voltar(self):
        self.abrir(base(bancos=BANCOS), ui={"tab": "caixa"})
        self.clicar('#nav [data-a="novo"]')
        self.digitar("#lf-valor", "4590")
        self.preencher("#lf-desc", "Padaria do bairro")
        self.clicar('.imp-tile[data-ini="texto"]')
        self.voltar()
        self.assertEqual((self.pg.input_value("#lf-valor"), self.pg.input_value("#lf-desc")), ("45,90", "Padaria do bairro"))

    def test_fundo_escuro_fecha_a_janela(self):
        self.abrir(base(bancos=BANCOS, investimentos=[INV_CDB]))
        self.clicar('#nav [data-a="novo"]')
        self.assertEqual(self.folha(), "Adicionar")
        self.pg.locator("#folhas .veu").click(position={"x": 20, "y": 20})
        self.esperar()
        self.assertEqual(self.niveis(), 0)

    def test_salvar_na_janela_de_cima_fecha_todas(self):
        self.trocar_api("iaLer", "async () => ({ lancamentos: [{ tipo: 'despesa', descricao: 'Padaria', valor: 12.5, data: '2026-11-02', categoria: 'c-restaurantes', "
                                  "parcela_atual: 0, parcelas_total: 0, cartao: false, banco: '', situacao: 'feito', confianca: 'alta' }], investimentos: [] })")
        self.nova_despesa_com_colar()
        self.preencher("#ia-txt", "padaria 12,50")
        self.clicar('[data-a="ia-ler"]')
        self.pg.wait_for_selector('[data-a="ia-salvar"]')
        self.clicar('[data-a="ia-salvar"]')
        self.assertEqual(self.niveis(), 0, "fechou as duas janelas")
        self.assertEqual([(l["descricao"], l["valor"]) for l in self.dados()["lancamentos"]], [("Padaria", 12.5)])
        self.assertEqual(self.esperar_aviso("IA"), "1 lançamento pela IA")

    def test_busca_no_invest_filtra_e_limpa(self):
        self.abrir(base(bancos=BANCOS, investimentos=INVS), ui={"tab": "investimentos"})
        self.preencher("#q", "carla")
        self.assertEqual(self.textos(".inv .inv-nome"), ["Poupança da Carla"], "acha pela pessoa")
        self.preencher("#q", "banco verde")
        self.assertEqual(sorted(self.textos(".inv .inv-nome")), ["Poupança da Carla", "Tesouro Verde"], "acha pelo banco")
        self.preencher("#q", "nada disso")
        self.assertIn("Nada com esse nome. Tente outra palavra.", self.tela())
        self.clicar('[data-a="busca-limpar"]')
        self.assertEqual(self.conta(".inv"), 3)
        self.assertEqual(self.js("document.activeElement.id"), "q", "o cursor continua na busca")

    def test_digitar_na_busca_filtra_a_carteira(self):
        self.abrir(base(bancos=BANCOS, investimentos=INVS), ui={"tab": "investimentos"})
        self.preencher("#q", "cdb")
        self.assertEqual(self.textos(".inv .inv-nome"), ["CDB Azul"])


# ---------------------------------------------------------------------------------------------------------------
class TestComputador(TelaMais):
    """Com 1000 px ou mais: barra lateral, ações no alto à direita e janelas no meio."""
    LARGURA, ALTURA = 1200, 800

    def test_barra_lateral_no_lugar_do_menu_de_baixo(self):
        self.abrir(base(bancos=BANCOS, investimentos=INVS))
        self.assertTrue(self.visivel("#lado"))
        self.assertFalse(self.visivel("#nav"))
        self.assertEqual([t.strip() for t in self.textos(".top-acts .btn, .top-acts .ia-top")], ["Adicionar"], "as ações no alto à direita (1.174.0: sem o Ler com IA, que fica no Adicionar)")
        nomes = self.js("[...document.querySelectorAll('#lado .side-nav .side-link span:first-of-type')].map(s => s.textContent)")
        self.assertEqual(nomes, ["Agora", "Caixa", "Investimentos", "Gráficos", "Relatório", "Mais"],
                         "1.120.0: o Relatório também na barra; 1.127.1: sem o Buscar; 1.145.0: o de oportunidades e benefícios é uma aba do Relatório; 1.159.0: os Gráficos acima dele")
        self.clicar('#lado [data-a="tab"][data-v="mais"]')
        self.assertEqual(self.js("[...document.querySelectorAll('#lado [aria-current=\"page\"]')].map(e => e.textContent.trim())"), ["Mais"], "a seção aberta marcada")
        self.clicar('#app .menu-row[data-v="config"]')
        self.assertEqual(self.js("[...document.querySelectorAll('#lado [aria-current=\"page\"]')].map(e => e.textContent.trim())"), ["Mais"],
                         "numa tela de Mais, Mais continua marcado")
        up, h1 = self.pg.locator("#app .uplink").bounding_box(), self.pg.locator("#app .cab h1").bounding_box()
        self.assertLess(up["y"] + up["height"], h1["y"] + 8, "‹ Mais em cima do título")
        self.assertLess(abs(up["x"] - h1["x"]), 12, "alinhado com o título")

    def test_caixa_na_barra_lateral_sem_o_numero(self):
        # 1.157.0 (o dono: "tira esse cara em vermelho ali"): o Caixa da barra lateral sem o número das contas atrasadas
        self.abrir(base(bancos=BANCOS, lancamentos=LANC))
        self.assertEqual(self.texto('#lado [data-v="caixa"]'), "Caixa")
        self.assertEqual(self.conta('#lado [data-v="caixa"] .side-badge'), 0, "1.192.0: o número em vermelho é só o do Agora")
        self.assertEqual(self.conta('#lado [data-a="buscar"]'), 0, "sem investimentos, sem o Buscar")

    def test_bancos_e_pessoas_na_barra_lateral_abrem_a_carteira_filtrada(self):
        self.abrir(base(bancos=BANCOS, investimentos=INVS))
        self.assertEqual(self.js("[...document.querySelectorAll('#lado [data-a=\"lado-banco\"] .sl-nome')].map(s => s.textContent)"), ["Banco Azul", "Banco Verde"])
        self.clicar('#lado [data-a="lado-banco"][data-v="b-verde"]')
        u = self.js("T.S.ui")
        self.assertEqual((u["tab"], u["filtro"], u["banco"]), ("investimentos", "todos", "b-verde"))
        self.assertEqual(sorted(self.textos(".inv .inv-nome")), ["Poupança da Carla", "Tesouro Verde"])
        self.clicar('#lado [data-a="pessoa"][data-v="Carla"]')
        self.assertEqual(self.textos(".inv .inv-nome"), ["Poupança da Carla"])
        self.assertEqual(self.js("[...document.querySelectorAll('#lado [aria-current=\"page\"]')].map(e => e.querySelector('.sl-nome').textContent)"), ["Carla"],
                         "só a pessoa aberta fica marcada")

    def test_o_nome_inteiro_na_barra_lateral(self):
        """1.193.2 (o dono: "os nomes principais de algo nunca podem ser retraidos… revisar em todos os APPS"): o banco e a pessoa
        de nome comprido passam para a linha de baixo, com o ícone no meio e o valor inteiro."""
        banco = "Banco Cooperativo dos Trabalhadores do Vale"
        self.abrir(base(bancos=[dict(BANCOS[0], nome=banco), *BANCOS[1:]], investimentos=INVS))
        self.assertIn(banco, self.js("[...document.querySelectorAll('#lado [data-a=\"lado-banco\"] .sl-nome')].map(s => s.textContent)"))
        for larga in (False, True):
            if larga:
                self.js("(document.head.insertAdjacentHTML('beforeend', '<style>* { letter-spacing: .3px !important }</style>'), true)")
            self.assertEqual(self.js("""[...document.querySelectorAll('#lado .side-item')].flatMap(l => { const c = l.getBoundingClientRect();
              return [...l.querySelectorAll('span, b')].filter(e => { const r = e.getBoundingClientRect(); return r.width && (e.scrollWidth > e.clientWidth + 1 && getComputedStyle(e).overflowX !== 'visible' || r.right > c.right + 1 || r.bottom > c.bottom + 1); })
                .map(e => e.className + ': ' + e.textContent.trim()); })"""), [], f"nada cortado nem para fora da linha (letra larga: {larga})")

    def test_tecla_barra_abre_a_busca(self):
        self.abrir(base(bancos=BANCOS, investimentos=INVS))
        # 1.195.0 (a tecla / nos 8 apps): com um Procurar na tela, o cursor vai para ele; a dica «/» some com o cursor nele
        self.pg.keyboard.press("/")
        self.esperar()
        self.assertEqual(self.js("[T.S.ui.tab, document.activeElement.id]"), ["inicio", "ini-q"])
        self.js("(document.activeElement.blur(), Object.assign(T.S.ui, { tab: 'mais', maisTela: 'sobre' }), T.render(), true)")
        self.pg.keyboard.press("/")
        self.esperar()
        self.assertEqual(self.js("[T.S.ui.tab, document.activeElement.id]"), ["investimentos", "q"], "sem um Procurar na tela, os Investimentos")
        dica = "getComputedStyle(document.querySelector('#app .busca kbd')).display !== 'none'"
        self.pg.set_viewport_size({"width": 1280, "height": 900})
        self.js("(Object.assign(T.S.ui, { tab: 'investimentos' }), T.render(), document.activeElement.blur(), true)")
        self.esperar()
        antes = self.js(dica)
        self.pg.keyboard.press("/")
        self.assertEqual([antes, self.js("document.activeElement.id"), self.js("document.activeElement.value"), self.js(dica)], [True, "q", "", False])

    def test_janelas_abrem_no_meio_da_tela(self):
        self.abrir(base(bancos=BANCOS, investimentos=INVS))
        self.clicar('.top-acts [data-a="novo"]')
        self.assertEqual(self.folha(), "Adicionar")
        f = self.pg.locator("#folhas .folha").bounding_box()
        meio = 272 + (self.LARGURA - 272) / 2
        self.assertAlmostEqual(f["x"] + f["width"] / 2, meio, delta=20, msg="no meio do espaço ao lado da barra")
        self.assertAlmostEqual(f["y"] + f["height"] / 2, self.ALTURA / 2, delta=40, msg="no meio da altura, não presa embaixo")


class TestAdicionarDoAlto(TelaMais):
    """1.171.0 (o dono: "na verdade em todos os apps o botão de adicionar lá do topo não pode ficar sendo renomeado, deve
    sempre se chamar Adicionar"): em toda tela, o laranja do alto diz só Adicionar, com a ação de cada tela; como o
    botaoAdicionar do CorrerIA, o aria-label diz «Adicionar: <a coisa>» e o title, a coisa (abrindo a escolha, os dois
    «Adicionar»)."""
    LARGURA, ALTURA = 1280, 800

    TELAS = [
        ({"tab": "inicio"}, "Adicionar", "Adicionar", "Adicionar"),
        ({"tab": "caixa"}, "Adicionar: nova despesa", "Nova despesa", "Nova despesa"),
        ({"tab": "caixa", "cxFiltro": "entradas"}, "Adicionar: novo recebimento", "Novo recebimento", "Novo recebimento"),
        ({"tab": "investimentos"}, "Adicionar: novo investimento", "Novo investimento", "Novo investimento"),
        ({"tab": "mais"}, "Adicionar", "Adicionar", "Adicionar"),
        ({"tab": "mais", "maisTela": "bancos"}, "Adicionar: novo banco", "Novo banco", "Novo banco"),
        ({"tab": "mais", "maisTela": "caixa"}, "Adicionar: novo fixo", "Novo fixo", "Nova despesa"),
        ({"tab": "mais", "maisTela": "categorias"}, "Adicionar: nova categoria", "Nova categoria", "Nova categoria"),
        ({"tab": "mais", "maisTela": "invest"}, "Adicionar", "Adicionar", "Adicionar"),
        ({"tab": "mais", "maisTela": "beneficios"}, "Adicionar", "Adicionar", "Adicionar"),  # 1.174.0: escolhe Benefício ou Oportunidade
        ({"tab": "mais", "maisTela": "graficos"}, "Adicionar", "Adicionar", "Adicionar"),
        ({"tab": "mais", "maisTela": "relatorio"}, "Adicionar", "Adicionar", "Adicionar"),
        ({"tab": "mais", "maisTela": "config", "maisAba": "integracoes"}, "Adicionar", "Adicionar", "Adicionar"),
        ({"tab": "mais", "maisTela": "sobre"}, "Adicionar", "Adicionar", "Adicionar"),
    ]

    def test_o_botao_do_alto_diz_sempre_adicionar(self):
        for ui, rotulo, titulo, janela in self.TELAS:
            with self.subTest(**{k: str(v) for k, v in ui.items()}):
                self.abrir(base(bancos=BANCOS, investimentos=INVS, lancamentos=LANC), ui=ui)
                b = self.pg.locator('#app .top-acts [data-a="novo"]')
                self.assertTrue(b.is_visible(), "o botão do alto à vista")
                self.assertEqual(b.inner_text().strip(), "Adicionar", "o texto é sempre Adicionar")
                self.assertEqual((b.get_attribute("aria-label"), b.get_attribute("title")), (rotulo, titulo))
                self.assertEqual((self.pg.get_attribute("#nav .add", "aria-label"), self.pg.get_attribute("#nav .add", "title")), (rotulo, titulo),
                                 "o + da barra (no celular) diz o mesmo")
                b.click()
                self.esperar()
                self.assertEqual(self.folha(), janela, "a ação de cada tela")
                self.js("(T.fecharFolha(true), true)")


# ---------------------------------------------------------------------------------------------------------------
class TestReabrir(TelaMais):
    """O que fica guardado ao fechar e abrir o app de novo (recarrega a página)."""

    @classmethod
    def setUpClass(cls):
        super().setUpClass()
        cls.UI0 = cls.pg.evaluate("window.__UI0")

    def reabrir(self, guardado):
        self.pg.evaluate("u => localStorage.setItem('gerencia.ui', JSON.stringify(u))", guardado)
        self.addCleanup(lambda: self.pg.evaluate("() => localStorage.removeItem('gerencia.ui')"))
        self.pg.evaluate("() => history.replaceState(null, '')")  # a entrada de antes, sem tela de Mais
        self.pg.reload()
        self.pg.wait_for_function("window.GERENCIA_TESTE && window.GERENCIA_TESTE.S && window.GERENCIA_TESTE.S.d")
        self.pg.evaluate("u => { window.__UI0 = u; }", self.UI0)
        self.pg.add_style_tag(content=SEM_ANIMACAO)
        self.esperar()

    def test_reabrir_volta_na_aba_e_nos_modos_guardados(self):
        self.reabrir({"tab": "caixa", "cxModo": "fluxo", "gAnos": 10, "maisTela": "", "maisAba": "dados", "filtro": "terc"})
        u = self.js("T.S.ui")
        self.assertEqual((u["tab"], u["cxModo"], u["gAnos"], u["maisAba"], u["filtro"]), ("caixa", "fluxo", 10, "dados", "terc"))
        self.assertEqual(self.js("document.querySelector('.cab h1').textContent"), "Caixa")
        self.assertEqual(self.js("T.iso(T.hoje())"), "2026-11-02", "o relógio continua parado")

    def test_reabrir_numa_tela_de_mais_volta_nela_e_o_voltar_vai_ao_menu(self):
        self.reabrir({"tab": "mais", "maisTela": "config", "maisAba": "aparencia"})
        self.assertEqual((self.texto(".cab h1"), self.texto(".mais-abas button.on").strip()), ("Configurações", "Aparência"))
        self.voltar()
        self.assertEqual((self.texto(".cab h1"), self.js("T.S.ui.maisTela")), ("Mais", ""))

    def test_quem_estava_numa_aba_antiga_de_mais_cai_no_lugar_novo(self):
        """Até a 1.25, Mais era em abas (maisAba): Dados, Integrações, Aparência e Opções viraram abas de Configurações;
        Bancos, Caixa e Invest, telas do menu."""
        for velha, tela, titulo, aba in (("dados", "config", "Configurações", "dados"), ("opcoes", "config", "Configurações", "opcoes"),
                                         ("invest", "invest", "Índices e oportunidades", "integracoes"), ("bancos", "bancos", "Bancos", "integracoes")):
            with self.subTest(velha):
                self.reabrir({"tab": "mais", "maisAba": velha})
                u = self.js("T.S.ui")
                self.assertEqual((u["maisTela"], u["maisAba"], self.texto(".cab h1")), (tela, aba, titulo))
        self.reabrir({"tab": "caixa", "maisAba": "aparencia"})
        self.assertEqual(self.js("[T.S.ui.tab, T.S.ui.maisTela, T.S.ui.maisAba]"), ["caixa", "", "aparencia"], "fora de Mais, Mais abre no menu")

    def test_reabrir_descontar_ir_e_ocultar_bens_comecam_desligados(self):
        self.reabrir({"tab": "investimentos", "gAnos": 10, "gIR": True, "gSemBens": True})
        self.assertEqual(self.js("[T.S.ui.gIR, T.S.ui.gSemBens, T.S.ui.gAnos]"), [False, False, 10])


# ---------------------------------------------------------------------------------------------------------------
class TestConflitoAvisosENumeros(TelaMais):
    def outro_aparelho_salva(self):
        """Outro aparelho grava um banco a mais (a revisão da prévia sobe; esta tela fica com a velha)."""
        self.js("""T.api.save({ rev: T.S.d.rev, bancos: T.S.d.bancos.concat([{ id: 'b-lilas', nome: 'Banco Lilás', cor: '#B79BFF',
            contas: [{ id: 'k-lilas', pessoa: 'Carla', cartao: false, fechamento: 1, vencimento: 10 }] }]), investimentos: T.S.d.investimentos,
            ajustes: T.S.d.ajustes, exemplo: false, lancamentos: T.S.d.lancamentos, recorrencias: T.S.d.recorrencias, categorias: T.S.d.categorias }).then(() => true)""")

    def cadastrar_banco_roxo(self):
        self.clicar("#nav .add")  # 1.111.1: com bancos, o + da barra (Novo banco) cria
        self.preencher("#b-nome", "Banco Roxo")
        self.clicar('[data-a="b-salvar"]:not([data-mais])')

    def test_conflito_ao_salvar_junta_os_dois(self):
        """1.192.0: não é preciso salvar de novo (os outros casos no test_tela_dois_aparelhos_1192)."""
        self.abrir(base(bancos=BANCOS), ui={"tab": "mais", "maisTela": "bancos"})
        self.outro_aparelho_salva()
        self.cadastrar_banco_roxo()
        self.assertEqual(self.esperar_aviso("Banco"), "Banco cadastrado")
        self.assertIsNone(self.folha())
        self.assertEqual([b["nome"] for b in self.dados()["bancos"]], ["Banco Azul", "Banco Verde", "Banco Lilás", "Banco Roxo"])
        self.assertIsNotNone(self.linha(".banco-row", "Banco Lilás"), "a lista já mostra o que mudou")

    def test_erro_ao_salvar_avisa_e_nao_muda_nada(self):
        self.abrir(base(bancos=BANCOS), ui={"tab": "mais", "maisTela": "config", "maisAba": "integracoes"})
        self.trocar_api("save", "async () => { throw new Error('Sem conexão.'); }")
        self.clicar('#sensores [data-a="ajuste"][data-k="sensores"]')
        self.assertEqual(self.esperar_aviso("salvar"), "Não consegui salvar. Sem conexão.")
        self.assertFalse(self.dados()["ajustes"]["sensores"])
        self.assertEqual(self.pg.get_attribute('#sensores [data-k="sensores"]', "aria-checked"), "false", "a chave continua desligada")

    def test_numeros_longos_cabem_nos_destaques_do_inicio(self):
        self.abrir(base(bancos=BANCOS, investimentos=[dict(INV_CDB, valor=987654321.98), INV_TES]))
        self.assertGreater(self.conta(".hl-n"), 3)
        self.assertEqual(self.cortados(".hl-n"), [], "nenhum número cortado")

    def test_numeros_longos_cabem_na_carteira_sem_cobrir_o_nome(self):
        self.abrir(base(bancos=BANCOS, investimentos=[dict(INV_CDB, valor=987654321.98), INV_TES]), ui={"tab": "investimentos"})
        self.assertEqual(self.js("document.querySelector('.inv-valor').textContent"), "R$ 987.654.321,98")
        self.assertEqual(self.cortados(".inv-valor"), [])
        nome, valor = self.pg.locator(".inv .inv-nome").first.bounding_box(), self.pg.locator(".inv .inv-valor").first.bounding_box()
        self.assertLessEqual(nome["x"] + nome["width"], valor["x"] + 1, "o nome termina antes do valor")

    def test_numeros_grandes_do_placar_nao_se_sobrepoem(self):
        # uma casa com muito dinheiro: 12 milhões investidos e 4,5 milhões em bens
        self.abrir(base(bancos=BANCOS, investimentos=[dict(INV_CDB, valor=12345678.9)]), bens=dict(BENS, hoje=4567890, n=300))
        cols = self.js("""[...document.querySelectorAll('.placar-cols > div')].map(d => { const r = document.createRange(); r.selectNodeContents(d.querySelector('b'));
            const t = r.getBoundingClientRect(), c = d.getBoundingClientRect(); return [t.left, t.right, c.left, c.right]; })""")
        self.assertEqual(len(cols), 3)
        for k, (tl, tr, cl, cr) in enumerate(cols):
            self.assertGreaterEqual(tl, cl - 0.5, f"o número {k + 1} começa dentro da coluna")
            self.assertLessEqual(tr, cr + 0.5, f"o número {k + 1} termina dentro da coluna")
        self.assertLessEqual(self.js("document.querySelector('.placar').scrollWidth"), self.js("document.querySelector('.placar').clientWidth") + 1, "o placar cabe na tela")

    def test_os_dois_numeros_do_par_ficam_do_mesmo_tamanho_e_cabem(self):
        self.abrir(base(bancos=BANCOS, investimentos=[INV_CDB]), bens=dict(BENS, hoje=876543210.55, perde_ano=4321, n=1200))
        self.clicar('.hl-row[data-a="bens"]')
        self.assertEqual(self.folha(), "Bens da casa")
        self.assertIn("Por categoria", self.folha_texto())
        self.js("(T.ajustarTextos(), true)")
        self.assertEqual(self.cortados(".folha .stat-duo b"), [])
        tamanhos = self.js("[...document.querySelectorAll('.folha .stat-duo > div > b')].map(b => getComputedStyle(b).fontSize)")
        self.assertEqual(len(set(tamanhos)), 1, f"Hoje e Perdem por ano do mesmo tamanho ({tamanhos})")


if __name__ == "__main__":
    unittest.main()
