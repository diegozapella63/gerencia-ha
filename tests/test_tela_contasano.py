"""1.207.0 (GE-S01), na tela: o cartão Contas do ano do Caixa › Fluxo, o Ajustar e o Guardar todo mês; e a conta da tela contra a
do contasano.py. Contas e números inventados; o relógio parado em 02/11/2026."""
import copy
import os
import unittest

from tests.test_contasano import C, CLUBE, COFRE, DECIMO, HOJE, IPTU, IPVA, SEGURO, casa, fixo, pago
from tests.tela_base import BANCOS, Tela, base

FOTOS = os.environ.get("GE_FOTOS", "")
CARTAO = "#cx-contas-ano"
MUITAS = [fixo(f"r-x{k}", f"Anuidade {k}", 120, 5 + k, "2026-04") for k in range(4)]


class ContasAno(Tela):
    def tearDown(self):
        self.pg.set_viewport_size({"width": 390, "height": 844})
        super().tearDown()

    def foto(self, nome, sel=None):
        if FOTOS:
            self.pg.wait_for_timeout(350)
            (self.pg.locator(sel) if sel else self.pg).screenshot(path=f"{FOTOS}/ge-ano-{nome}.png")

    def fluxo(self, *fixos, lancs=(), invs=(COFRE,), **ajustes):
        self.abrir(base(bancos=BANCOS, lancamentos=list(lancs), recorrencias=copy.deepcopy(list(fixos)), investimentos=copy.deepcopy(list(invs)),
                        ajustes={"corrigir": True, **ajustes}), ui={"cxModo": "fluxo"})
        self.ir("caixa")

    def cartao(self):
        return self.pg.inner_text(CARTAO).replace("\u00a0", " ")

    def test_so_com_conta_do_ano(self):
        self.fluxo(fixo("r-net", "Internet", 100, 5, "2026-01", 1))
        self.assertEqual(self.conta(CARTAO), 0)

    def test_quanto_guardar_e_onde(self):
        self.fluxo(IPVA, IPTU, SEGURO, CLUBE, DECIMO)
        t = self.cartao()
        for x in ("Guarde por mês", "R$ 430", "R$ 5.160 por ano", "25 de novembro", "15 de janeiro de 2027 · a cada 3 meses"):
            self.assertIn(x, t)
        self.assertNotIn("guardado", t)
        self.assertNotIn("13º", t, "só entra na conta quando marcado")
        self.assertEqual(self.textos(CARTAO + " .btns .btn"), ["Escolher onde guardar"])
        self.clicar(CARTAO + ' [data-a="ano-ajustar"]')
        self.assertEqual(self.textos('#folhas [data-a="ano-inv"]'), ["Em nenhum", "Poupança da casa"])
        self.clicar('#folhas [data-a="ano-inv"][data-v="i-cofre"]')
        self.clicar('#folhas [data-a="ano-conta"]')
        self.pg.wait_for_function("() => window.GERENCIA_TESTE.S.d.ajustes.ano_conta.length === 1")
        self.foto("janela-390")
        aj = self.dados()["ajustes"]
        self.assertEqual((aj["ano_inv"], aj["ano_conta"]), ("i-cofre", ["r-13"]))
        self.js("(T.fecharFolha(), true)")
        t = self.cartao()
        for x in ("R$ 205", "R$ 5.160 por ano, menos R$ 2.700 que entram", "Já guardado", "R$ 1.500", "faltam R$ 60", "+ R$ 2.700"):
            self.assertIn(x, t)
        self.assertEqual(t.count("já guardado"), 3)
        self.foto("cartao-390", CARTAO)
        for w in (320, 1280):
            self.pg.set_viewport_size({"width": w, "height": 900})
            self.pg.wait_for_function("w => document.documentElement.scrollWidth <= w", arg=w)  # os gráficos de cima se redesenham na largura nova
            self.foto(f"cartao-{w}", CARTAO)
            larg = self.js("(s => [...document.querySelectorAll(s + ' .btns .btn')].map(b => Math.round(b.getBoundingClientRect().width)).concat(document.querySelector(s + ' .btns').clientWidth))(a)", CARTAO)
            self.assertEqual(larg[:2], [280, 280] if w == 1280 else [larg[2]] * 2)
        self.pg.set_viewport_size({"width": 390, "height": 844})
        self.clicar(CARTAO + ' [data-a="ano-ajustar"]')
        self.clicar('#folhas [data-a="ano-inv"][data-v=""]')
        self.clicar('#folhas [data-a="ano-conta"]')
        self.pg.wait_for_function("() => !window.GERENCIA_TESTE.S.d.ajustes.ano_conta.length")
        self.assertEqual(self.dados()["ajustes"]["ano_inv"], "", "o que põe também tira")

    def test_guardar_todo_mes(self):
        self.fluxo(IPVA, ano_inv="i-cofre")
        self.clicar(CARTAO + ' [data-a="ano-guardar"]')
        self.pg.wait_for_selector("#folhas .folha")
        self.assertEqual(self.js("[T.LF.aporte, T.LF.valor, T.LF.repete, T.LF.descricao]"), [True, 150, "mensal", "Contas do ano"])
        self.js("(T.LF.pago = false, T.LF.pagoMexido = true, T.pintarFolha(), true)")
        self.clicar('#folhas .folha-pe [data-a="lf-salvar"]:not([data-mais])')
        self.pg.wait_for_function("() => !window.GERENCIA_TESTE.FOLHA")
        r = self.dados()["recorrencias"][-1]
        self.assertEqual((r["aporte"], r["valor"], r["investimento"]), (True, 150, "i-cofre"))
        self.assertIn("Os seus aportes já guardam R$ 150 por mês.", self.cartao())
        self.assertEqual(self.textos(CARTAO + " .btns .btn"), ["Ajustar"])

    def test_a_linha_abre_a_conta_e_as_outras_ficam_recolhidas(self):
        self.fluxo(IPVA, IPTU, SEGURO, *MUITAS)
        self.assertEqual(self.conta(CARTAO + " .banco-row"), 6)
        self.clicar(CARTAO + ' [data-a="recolher"]')
        self.assertEqual(self.conta(CARTAO + " .banco-row"), 7)
        self.clicar(CARTAO + ' [data-id="v:r-ipva:2027-01"]')
        self.assertIn("IPVA", self.pg.input_value("#folhas #lf-desc"))

    def test_sem_nada_para_escolher_diz_o_que_fazer(self):
        self.fluxo(IPVA, invs=())
        self.clicar(CARTAO + ' [data-a="ano-ajustar"]')
        t = self.folha_texto()
        self.assertIn("Cadastre em Invest onde o dinheiro vai ficar", t)
        self.assertIn("cadastre um recebimento com o Repetir em Todo ano", t)

    def test_a_conta_da_tela_e_a_do_servidor(self):
        ap = fixo("r-ap", "Contas do ano", 100, 6, "2026-10", 1, aporte=True, investimento="i-cofre")
        dois = fixo("r-rev", "Revisão do carro", 900, 31, "2025-04", 24)
        casos = [casa(IPVA, IPTU, SEGURO, CLUBE), casa(IPVA, IPTU, SEGURO, CLUBE, DECIMO, ap, dois, ano_inv="i-cofre", ano_conta=["r-13"]),
                 casa(SEGURO, dois, lancs=[pago(SEGURO, "2026-11")]), casa(SEGURO, IPTU, lancs=[pago(SEGURO, "2026-11", pago=False, valor=1350.55)], ano_inv="i-cofre"),
                 casa(IPVA, DECIMO, ano_conta=["r-13"]), casa(fixo("r-fim", "Curso", 700, 5, "2025-03", fim="2026-03"), DECIMO)]
        for k, d in enumerate(casos):
            self.fluxo(*d["recorrencias"], lancs=d["lancamentos"], ano_inv=d["ajustes"]["ano_inv"], ano_conta=d["ajustes"]["ano_conta"])
            tela = self.js("""(c => c && [c.mes, c.ano, c.entra, c.guardado, c.guarda, c.faltaMes, c.inv ? c.inv.id : '',
                c.itens.map(x => [x.id, x.data, x.valor, x.n, x.entra, x.falta ?? null])])(T.contasDoAno())""")
            r = C.resumo(d, HOJE)
            srv = r and [r["mes"], r["ano"], r["entra"], r["guardado"], r["guarda"], r["falta_mes"], (r["inv"] or {}).get("id", ""),
                         [[x["id"], x["data"], x["valor"], x["meses"], x["entra"], x.get("falta")] for x in r["itens"]]]
            self.assertEqual(tela, srv, k)


if __name__ == "__main__":
    unittest.main()
