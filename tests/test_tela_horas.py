"""1.150.0, a tela: o Salário por hora (Configurações › Integrações desde a 1.151.0, o cartão Horas do Agora, o Lançar horas, o Ver horas e o salário
travado) e o O mês fecha (Opções › Fluxo de caixa, com o Caixa e o Fim do mês). O relógio da tela fica em 02/11/2026, uma
segunda; novembro de 2026 tem 21 dias úteis. Dados inventados (Ana, Banco Azul)."""
import unittest

from tests.tela_base import BANCOS, Tela, base, sync_playwright

FIXOS = [{"id": "r-sal", "tipo": "receita", "descricao": "Salário da Ana", "valor": 1000, "dia": 5, "inicio": "2026-01", "categoria": "c-salario"},
         {"id": "r-bonus", "tipo": "receita", "descricao": "Bônus", "valor": 300, "dia": 20, "inicio": "2026-01"},
         {"id": "r-luz", "tipo": "despesa", "descricao": "Luz", "valor": 200, "dia": 3, "inicio": "2026-01"}]


def ligado(**aj):
    a = {"corrigir": True, "hora_on": True, "hora_fixo": "r-sal", "hora_valor": 50, "hora_mes": 200}
    a.update(aj)
    return base(recorrencias=[dict(r) for r in FIXOS], ajustes=a)


@unittest.skipUnless(sync_playwright, "precisa do playwright")
class TestSalarioPorHora(Tela):
    def salario(self, ym):
        return self.js("T.S.d.lancamentos.find(l => l.recorrencia === 'r-sal' && l.competencia === a) || null", ym)

    def test_ligar_nas_integracoes(self):
        # 1.151.0 (o dono: "É um processo bem parecido com a parte do da conta de luz"): logo depois da Conta de luz
        self.abrir(base(recorrencias=[dict(r) for r in FIXOS]))
        self.ir_mais("config", "integracoes")
        ids = self.js("[...document.querySelectorAll('#app .mais-painel > section.card')].map(s => s.id)")
        self.assertEqual(ids[ids.index("energia") + 1], "salario-hora")
        self.assertEqual(self.pg.locator("#salario-hora #hr-valor").count(), 0, "desligado: só a chave")
        self.assertIn("Atualizar o fixo pelas horas", self.pg.inner_text("#salario-hora"))
        self.clicar('#salario-hora [data-k="hora_on"]')
        self.assertEqual(self.js("[T.S.d.ajustes.hora_on, T.S.d.ajustes.hora_fixo]"), [True, "r-sal"], "o primeiro recebimento fixo")
        self.assertEqual(self.pg.locator("#hr-fixo option").all_inner_texts(), ["Escolha", "Salário da Ana · todo dia 5", "Bônus · todo dia 20"])
        self.assertEqual(self.pg.input_value("#hr-mes"), "160")
        self.pg.fill("#hr-valor", "52,50")
        self.pg.dispatch_event("#hr-valor", "change")
        self.esperar()
        self.pg.fill("#hr-mes", "180")
        self.pg.dispatch_event("#hr-mes", "change")
        self.esperar()
        self.assertEqual(self.js("[T.S.d.ajustes.hora_valor, T.S.d.ajustes.hora_mes]"), [52.5, 180])
        self.assertIn("as de novembro entram em 5/12", self.pg.inner_text("#salario-hora .comp-ex"))
        self.assertEqual(self.js("T.S.d.recorrencias.find(r => r.id === 'r-sal').valor"), 9450, "o valor padrão: a estimativa vezes a hora")
        self.pg.fill("#hr-valor", "-3")
        self.pg.dispatch_event("#hr-valor", "change")
        self.esperar()
        self.assertIn("R$ 0 a R$ 100.000", self.pg.inner_text("#toast"))
        self.assertEqual(self.js("T.S.d.ajustes.hora_valor"), 52.5)
        self.pg.fill("#hr-mes", "800")
        self.pg.dispatch_event("#hr-mes", "change")
        self.esperar()
        self.assertIn("de 0 a 744 horas", self.pg.inner_text("#toast"))
        self.pg.select_option("#hr-fixo", "r-bonus")
        self.esperar()
        self.assertEqual(self.js("T.S.d.ajustes.hora_fixo"), "r-bonus")
        self.pg.select_option("#hr-fixo", "")
        self.esperar()
        self.assertEqual(self.pg.locator("#salario-hora .comp-ex").count(), 0, "sem fixo, sem a conta")
        self.assertEqual(self.pg.locator("#hr-sals").count(), 0)

    def test_recebido_pelas_integracoes(self):
        # 1.151.0 (o dono: "Eu preciso dizer que eu já recebi, que não"): os dois salários das horas, com o ✓ do Caixa
        self.abrir(ligado())
        self.ir_mais("config", "integracoes")
        conta = self.pg.inner_text("#hr-conta")
        self.assertIn("Horas de novembro", conta)
        self.assertIn("R$ 10.000,00", conta, "pela estimativa: 200 h × R$ 50")
        self.assertEqual([t.strip() for t in self.pg.locator("#hr-sals .hr-sal-k").all_inner_texts()], ["Horas de outubro", "Horas de novembro"])
        self.assertEqual(self.pg.locator("#hr-sals .lanc").count(), 2)
        self.assertIn("A receber", self.pg.inner_text("#hr-sals"))
        self.assertIn("toque no ✓", self.pg.inner_text("#hr-sals"))
        self.clicar('#hr-sals [data-a="lanc-pagar"][data-id="v:r-sal:2026-12"]')
        self.clicar('[data-a="pg-ok"]')
        dez = self.salario("2026-12")
        self.assertTrue(dez["pago"], "recebido pelo ✓")
        self.assertEqual(self.pg.locator('#hr-sals .lanc.feito').count(), 1)
        self.assertEqual(self.pg.locator('#hr-sals [data-a="lanc-pagar"]').count(), 1, "o outro ainda a receber")
        self.clicar('#hr-sals .lanc[data-a="lanc"]:not(.feito)')
        self.assertEqual(self.pg.locator("#lf-valor[readonly]").count(), 1, "o de novembro abre travado")

    def test_1_152_horas_acima_do_fim_do_mes(self):
        # o dono, com o print do Agora: "Horas de dezembro deixa acima do fim de dezembro"; 1.156.0, no computador: "horas de
        # dezembro e fim de dezembro deve ficar um do lado do outro em telas grandes"
        acima = """(() => { const h = document.querySelector('#horas'), f = document.querySelector('#fim-mes');
          const a = h.getBoundingClientRect(), b = f.getBoundingClientRect();
          return [h.parentElement.className, f.parentElement.className, !!(h.compareDocumentPosition(f) & 4),
                  Math.round(b.top - a.bottom), Math.round(b.top - a.top), Math.round(b.left - a.right), Math.round(b.height - a.height)]; })()"""
        for w in (390, 1440):
            with self.subTest(largura=w):
                self.pg.set_viewport_size({"width": w, "height": 900})
                self.abrir(ligado(), ui={"tab": "inicio"})
                pais, pai_f, antes, vao, topo, lado, altura = self.js(acima)
                self.assertEqual((pais, pai_f), ("ini-gf", "ini-gf"), "os dois juntos")
                self.assertTrue(antes, "as Horas antes do Fim do mês")
                if w > 1000:
                    self.assertEqual(self.js("getComputedStyle(document.querySelector('.ini-gf')).gridArea.split(' / ')[0]"), "f",
                                     "no computador, na área do Fim do mês, embaixo do placar")
                    self.assertEqual(topo, 0, "lado a lado, na mesma altura")
                    self.assertTrue(20 <= lado <= 60, f"as Horas à esquerda, o Fim do mês à direita ({lado} px entre eles)")
                    self.assertEqual(altura, 0, "os dois com a altura do maior")
                else:
                    self.assertTrue(0 <= vao <= 24, f"no celular, logo embaixo ({vao} px)")
        self.pg.set_viewport_size({"width": 390, "height": 844})

    def test_cartao_lancar_ver_e_apagar(self):
        self.abrir(ligado())
        self.ir("inicio")
        card = self.pg.inner_text("#horas")
        self.assertIn("Horas de novembro", card)
        self.assertIn("pela estimativa", card.lower())
        self.assertIn("R$ 10.000 no salário de novembro, que entra em 5/12", card)
        self.clicar('#horas [data-a="horas-nova"]')
        self.assertEqual(self.pg.inner_text(".folha-cab"), "Lançar horas")
        self.clicar('[data-a="horas-salvar"]')
        self.assertIn("Coloque as horas", self.pg.inner_text(".folha .msg-erro"))
        self.digitar("#hf-horas", "7:30")
        self.assertIn("1 dia útil, 7,5 h por dia", self.pg.inner_text("#hf-prev"))
        self.digitar("#hf-obs", "Projeto azul")
        self.clicar('[data-a="horas-salvar"]')
        self.assertEqual(self.js("T.S.d.horas.map(x => [x.data, x.horas, x.obs])"), [["2026-11-02", 7.5, "Projeto azul"]])
        dez = self.salario("2026-12")
        self.assertEqual((dez["valor"], dez["pago"]), (7875, False), "7,5 h × 21 dias úteis × R$ 50")
        self.assertIn("Horas: novembro, 7,5 h em 1 dia útil (7,5 h por dia) · previsão de 157,5 h em 21 dias úteis", dez["obs"])
        self.assertIn("previsão do mês", self.pg.inner_text("#horas").lower())
        self.clicar('#horas [data-a="horas-ver"]')
        self.assertIn("Projeto azul", self.pg.inner_text(".hv-lista"))
        self.clicar('[data-a="hv-mes"][data-v="-1"]')
        self.assertIn("Nenhuma hora lançada em outubro", self.pg.inner_text(".folha"))
        self.clicar('.folha [data-a="horas-nova"]')
        self.assertEqual(self.js("T.HF.data"), "2026-10-31", "no mês que passou: o último dia dele")
        self.digitar("#hf-horas", "100")
        self.assertIn("outubro fica com 100 h", self.pg.inner_text("#hf-prev"))
        self.clicar('[data-a="horas-salvar"]')
        self.assertEqual(self.salario("2026-11")["valor"], 5000, "as horas de outubro: o salário de novembro")
        self.clicar('[data-a="hv-mes"][data-v="1"]')
        self.clicar('.hv-lista [data-a="horas-editar"]')
        self.assertEqual(self.pg.inner_text(".folha-cab"), "Editar horas")
        self.digitar("#hf-horas", "8")
        self.clicar('[data-a="horas-salvar"]')
        self.assertEqual(self.js("T.S.d.horas.find(x => x.data === '2026-11-02').horas"), 8)
        self.clicar('.hv-lista [data-a="horas-editar"]')
        self.clicar('.folha-pe [data-a="horas-apagar"]')
        self.assertEqual(self.js("T.S.d.horas.map(x => x.data)"), ["2026-10-31"])

    def test_o_salario_fica_travado(self):
        self.abrir(ligado())
        lid = self.js("(T.aplicarHoras(T.S.d), T.S.d.lancamentos.find(l => l.competencia === '2026-12').id)")
        self.js("T.abrirLancamento(a)", lid)
        self.esperar()
        self.assertTrue(self.pg.locator("#lf-valor").get_attribute("readonly") is not None)
        self.assertIn("Vem das horas de novembro e muda sozinho", self.pg.inner_text(".lf-hora .ajuda"))
        self.assertIn("Pela estimativa de 200 h", self.js("T.ajudaHora({competencia: '2027-01'})"))
        self.clicar('[data-a="lf-pago"][data-v="1"]')
        self.assertEqual(self.js("T.horaTravada(T.LF)"), False, "recebido: o valor fica livre")

    def test_fixo_mostra_o_salario_do_mes(self):
        d = ligado()
        d["horas"] = [{"id": "h1", "data": "2026-10-15", "horas": 120}]
        self.abrir(d)
        self.js("(T.persistir(x => { T.aplicarHoras(x); }), true)")
        self.esperar()
        self.assertEqual(self.salario("2026-11")["valor"], 6000)
        self.assertEqual(self.js("T.horasDoFixo('r-sal').valor"), 6000)
        self.assertIsNone(self.js("T.horasDoFixo('r-luz')"))


@unittest.skipUnless(sync_playwright, "precisa do playwright")
class TestOMesFecha(Tela):
    def test_num_dia_e_no_salario(self):
        d = base(recorrencias=[dict(r) for r in FIXOS], lancamentos=[
            {"id": "l1", "tipo": "despesa", "descricao": "Fatura", "valor": 300, "data": "2026-11-03", "pago": False}])
        self.abrir(d)
        self.ir_mais("config", "opcoes")
        self.clicar('#op-caixa [data-a="comp-modo"][data-v="dia"]')
        self.assertEqual(self.js("[T.S.d.ajustes.mes_fecha, T.fechaCfg().dia]"), ["dia", 10])
        self.assertIn("Agora: Outubro, de 11/10 a 10/11", self.pg.inner_text("#op-caixa .comp-ex"))
        self.pg.select_option("#comp-dia", "20")
        self.esperar()
        self.assertEqual(self.js("T.S.d.ajustes.mes_dia"), 20)
        self.assertIn("Agora: Novembro, de 21/10 a 20/11", self.pg.inner_text("#op-caixa .comp-ex"))
        self.clicar('#op-caixa [data-a="comp-modo"][data-v="salario"]')
        self.assertEqual(self.js("T.S.d.ajustes.mes_fixo"), "r-sal", "sem escolha: o primeiro recebimento fixo")
        self.assertIn("O salário que entra em 5/11", self.pg.inner_text("#op-caixa .comp-ex"))
        self.pg.select_option("#comp-rec", "r-bonus")
        self.esperar()
        self.assertEqual(self.js("[T.S.d.ajustes.mes_fixo, T.fechaCfg().dia]"), ["r-bonus", 20])
        self.js("(T.S.d.investimentos = [{id: 'i1', nome: 'Tesouro', tipo: 'tesouro', valor: 1000, taxa: 10, indice: 'pre', data_valor: '2026-10-01', banco: ''}], T.render(), true)")
        self.ir("inicio")
        self.assertIn("21/10 a 20/11", self.pg.inner_text(".cx-card .comp-faixa"))
        self.ir("caixa")
        self.assertIn("21/10 a 20/11", self.pg.inner_text(".mes-nav .mes-nome"))
        self.clicar('.mes-nav [data-a="cx-mes"][data-v="1"]')
        self.assertIn("voltar para hoje", self.pg.inner_text(".mes-nav .mes-nome"))
        self.ir_mais("config", "opcoes")
        self.clicar('#op-caixa [data-a="comp-modo"][data-v="ultimo"]')
        self.assertEqual(self.pg.locator("#op-caixa .comp-ex").count(), 0)
        self.assertFalse(self.js("T.compOn()"))

    def test_no_salario_sem_recebimento(self):
        self.abrir(base(recorrencias=[dict(FIXOS[2])]))
        self.ir_mais("config", "opcoes")
        self.clicar('#op-caixa [data-a="comp-modo"][data-v="salario"]')
        self.assertIn("Cadastre o salário como um recebimento fixo", self.pg.inner_text("#op-caixa"))
        self.assertFalse(self.js("T.compOn()"), "sem o recebimento, o mês fecha no último dia")

    def test_pagar_fatura_do_mes_do_caixa(self):
        """Com o mês fechando no dia 10, a fatura de 05/12 é do caixa de novembro: o Pagar (e o pagar pela conversa) acha
        a fatura pelo mês do caixa, não pelo do calendário (antes, o Pagar não fazia nada e a conversa dizia que não estava
        em aberto)."""
        compra = lambda i, dia, v: {"id": i, "tipo": "despesa", "descricao": "Mercado", "valor": v, "data": dia, "conta": "k-beto",  # noqa: E731
                                    "cartao": True, "pago": False, "categoria": "c-mercado"}
        self.abrir(base(bancos=BANCOS, ajustes={"corrigir": True, "mes_fecha": "dia", "mes_dia": 10}, lancamentos=[
            compra("l-1", "2026-10-26", 120), compra("l-2", "2026-11-20", 80), compra("l-3", "2026-11-26", 50)]))
        self.assertEqual(self.js("T.compYm('2026-12-05')"), "2026-11")
        self.js("(T.pagarFatura('k-beto|2026-12-05'), true)")
        self.esperar()
        self.assertEqual(self.folha(), "Pagar fatura")
        self.assertIn("R$ 200,00 em 2 compras", self.folha_texto())
        self.clicar('.folha-pe [data-a="confirmar"]')
        self.assertEqual({l["id"]: l["pago"] for l in self.dados()["lancamentos"]}, {"l-1": True, "l-2": True, "l-3": False})
        self.js("(T.api.chatAcao = async () => ({}), true)")
        self.js("(T.pagarDoChat({lista: [{id: 'f:k-beto|2027-01-05', valor: 0}], m: {id: 'm1'}, chave: 'pagar'}), true)")
        self.esperar()
        self.assertEqual(self.aviso(), "Fatura paga")
        self.assertTrue(all(l["pago"] for l in self.dados()["lancamentos"]), "a de 05/01 é do caixa de dezembro")
        self.js("(T.pagarDoChat({lista: [{id: 'f:k-beto', valor: 0}], m: {id: 'm1'}, chave: 'pagar'}), true)")
        self.assertEqual(self.aviso(), "Essa fatura não está mais em aberto.", "um id sem o vencimento")


if __name__ == "__main__":
    unittest.main()
