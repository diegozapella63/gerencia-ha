"""A área Caixa na tela (gerencia/app/www/app.js), do jeito que a pessoa usa: tocar, digitar, salvar e conferir.

Nova despesa, Novo recebimento e Novo aporte, editar e apagar, cartão e faturas, parcelas, fixos (todo mês e todo ano),
salário com descontos na fonte, despesa descontada do salário, Paguei/Recebi/Apliquei, Ajustar saldo, a lista do mês
(meses, filtros, números do topo, saldo), Categorias, Fluxo e os avisos de contas no Início.

Os cálculos puros (saldo, resumo do mês, faturas, materializar...) já estão em tests/test_tela.py: aqui é a tela.
O relógio está parado em 02/11/2026 (segunda-feira); o Banco Azul tem os cartões da Ana (fecha 5, vence 12) e do Beto
(fecha 25, vence 5) e o Banco Verde, uma conta da Ana sem cartão (tests/tela_base.py). Dados sempre inventados.

Os testes marcados com @unittest.expectedFailure esperam o certo e falham hoje: são bugs suspeitos (veja o "BUG:").
"""
import unittest
from datetime import date

from tests.tela_base import Tela, base, espacos, BANCOS
import calc  # noqa: E402


def desp(id, descricao, valor, data, pago=False, **mais):
    return dict(id=id, tipo="despesa", descricao=descricao, valor=valor, data=data, pago=pago, **mais)


def rec(id, descricao, valor, data, pago=False, **mais):
    return dict(id=id, tipo="receita", descricao=descricao, valor=valor, data=data, pago=pago, **mais)


def fixo(id, descricao, valor, dia, inicio, tipo="despesa", **mais):
    return dict(id=id, tipo=tipo, descricao=descricao, valor=valor, dia=dia, inicio=inicio, **mais)


LUZ = fixo("r-luz", "Luz", 150, 10, "2026-01", categoria="c-contas")
SAL_FIXO = fixo("r-sal", "Salário", 5000, 5, "2026-01", tipo="receita", conta="k-verde", categoria="c-salario")
PLANO = fixo("r-plano", "Plano de saúde", 400, 20, "2026-01", categoria="c-saude", vinculo="r-sal")
INSS = {"id": "x-inss", "descricao": "INSS", "modo": "pct", "valor": 11, "base": "", "categoria": "c-impostos"}


_PAGINA = {}  # um Chromium só para todas as classes deste arquivo (abrir um por classe custava ~0,6 s cada)


def tearDownModule():
    if _PAGINA:
        _PAGINA["b"].close()
        _PAGINA["pw"].stop()
        _PAGINA.clear()


class Caixa(Tela):
    """Ajudantes da área Caixa (sem testes aqui)."""

    @classmethod
    def setUpClass(cls):
        if not _PAGINA:
            super().setUpClass()
            # "reduzir movimento" do celular: o app tira as animações (styles.css) e o clique não espera a janela parar de subir
            cls.pg.emulate_media(reduced_motion="reduce")
            _PAGINA.update(pw=cls.pw, b=cls.b, ctx=cls.ctx, pg=cls.pg, erros=cls.erros)
        for k, v in _PAGINA.items():
            setattr(cls, k, v)

    @classmethod
    def tearDownClass(cls):
        pass  # o navegador fecha no fim do arquivo (tearDownModule)

    def tearDown(self):
        # a janela que ia se redesenhar sozinha (depois de digitar) não se redesenha no meio do próximo teste
        self.js("(clearTimeout(T.pfT), true)")
        super().tearDown()

    def caixa(self, ui=None, **dados):
        """Abre o app na aba Caixa com os bancos de exemplo e estes dados."""
        # descAberto (os descontos de um recebimento abertos na lista) não está no estado inicial da base: volta fechado
        self.abrir(base(bancos=BANCOS, **dados), ui=dict({"tab": "caixa", "descAberto": None}, **(ui or {})))

    def nova(self, tipo="despesa"):
        """O Adicionar da aba Caixa (abre a Nova despesa) e, se pedir, troca para Recebimento ou Aporte."""
        self.clicar('#nav [data-a="novo"]')
        if tipo != "despesa":
            self.clicar(f'.folha [data-a="lf-tipo"][data-v="{tipo}"]')

    def redesenhar(self):
        """Depois de digitar a data, as vezes ou uma descrição conhecida, a janela se redesenha sozinha logo depois: agora."""
        self.js("(clearTimeout(T.pfT), T.FOLHA && T.pintarFolha(), true)")

    def data(self, valor):
        self.preencher('#lf-data', valor)
        self.redesenhar()

    def salvar(self, alcance=None):
        """Salvar (no fixo: alcance 'este' para Só este mês, 'todos' para Todos os meses)."""
        self.clicar(f'.folha [data-a="lf-salvar"][data-v="{alcance}"]' if alcance else '.folha [data-a="lf-salvar"]:not([data-mais])')

    def situacao(self):
        return self.texto('.folha [data-a="lf-pago"].on')

    def marcados(self, sel):
        """Os botões escolhidos (acesos) na janela."""
        return self.textos(f'.folha {sel}.on')

    def categoria(self, id):
        self.clicar(f'.folha [data-a="lf-set"][data-k="categoria"][data-v="{id}"]')

    def repetir(self, como):
        self.clicar(f'.folha [data-a="lf-set"][data-k="repete"][data-v="{como}"]')

    def lanc(self, id):
        return next(l for l in self.dados()["lancamentos"] if l["id"] == id)

    def lancs(self):
        return sorted(self.dados()["lancamentos"], key=lambda l: (l["data"], l["descricao"]))

    def ids(self):
        """Os lançamentos soltos na lista do caixa, na ordem da tela (sem os de dentro das faturas e dos recebimentos)."""
        return self.js("[...document.querySelectorAll('.cx-lista .lanc[data-a=\"lanc\"]')].map(e => e.dataset.id)")

    def faturas(self):
        return self.textos('.cx-lista .lanc.fatura')

    def mes(self, n):
        """Anda n meses na lista (negativo: para trás)."""
        for _ in range(abs(n)):
            self.clicar(f'[data-a="cx-mes"][data-v="{1 if n > 0 else -1}"]')

    def excluir(self):
        self.clicar('.folha [data-a="lf-excluir"]')

    def opcoes(self):
        return self.textos('.folha-pe [data-a="escolha"]')

    def desfazer(self):
        """O Desfazer do aviso de baixo (depois de um Apagar)."""
        self.assertEqual(self.js("(b => b && b.textContent)(document.querySelector('#toast.on .toast-a'))"), "Desfazer")
        self.clicar('#toast .toast-a')
        self.esperar()

    def escolher(self, rotulo):
        ops = self.opcoes()
        self.assertIn(rotulo, ops, "a opção existe")
        self.clicar('.folha-pe [data-a="escolha"]', ops.index(rotulo))

    def resumo(self):
        """Os números do topo do mês (Entrou, Saiu, Sobrou) e as linhas pequenas embaixo deles."""
        return espacos(self.pg.locator('.cx-resumo > div > b').all_text_contents()), espacos(self.pg.locator('.cx-resumo > div > small').all_text_contents())


# ---------------------------------------------------------------------------------------------------------------
class TestAteOMesmoDia1199(Caixa):
    """1.199.0 (comparar com o mês passado até o mesmo dia): no mês de hoje, no pé do Entrou, Saiu e Sobrou, o total dos gastos até hoje
    contra o do mês passado até o mesmo dia. É a conta do O que mais subiu (o gastosCategorias), a mesma do servidor (calc.ate_mesmo_dia)."""
    NOV = [desp("n1", "Mercado", 2640, "2026-11-10", True, categoria="c-mercado"), desp("n2", "Cinema", 300, "2026-11-28", True, categoria="c-lazer"),
           rec("n3", "Freela", 900, "2026-11-08", True)]
    DEZ = [desp("d1", "Mercado", 2000, "2026-12-05", True, categoria="c-mercado"), desp("d2", "Presente", 500, "2026-12-30", categoria="c-lazer"),
           desp("d3", "Aporte", 800, "2026-12-10", True, categoria="c-investimentos", aporte=True)]

    def setUp(self):
        self.pg.clock.set_fixed_time("2026-12-23T10:00:00-03:00")
        self.addCleanup(lambda: self.pg.clock.set_fixed_time("2026-11-02T10:00:00-03:00"))

    def linha(self):
        return self.js("(e => e && [e.textContent, (e.querySelector('b') || {}).className || ''])(document.querySelector('#app .cx-resumo > .cx-mesmo'))")

    def casa(self, *lancs, **aj):
        d = base(bancos=BANCOS, lancamentos=[*lancs])
        d["ajustes"].update(aj)
        self.abrir(d, ui={"tab": "caixa"})
        # o servidor diz o mesmo
        quando = date.fromisoformat(self.js("T.iso(T.hoje())"))
        self.assertEqual(self.js("T.ateMesmoDia()"), calc.ate_mesmo_dia(self.js("T.S.d"), quando))
        return self.linha()

    def test_menos_mais_e_o_mesmo(self):
        self.assertEqual(self.casa(*self.NOV, *self.DEZ), ["Até o dia 23: R$ 640 a menos que em novembro", "ent"])
        self.assertEqual(self.casa(*self.NOV, *self.DEZ, desp("d4", "Hotel", 1000.4, "2026-12-20", True)), ["Até o dia 23: R$ 360 a mais que em novembro", "sai"])
        self.assertEqual(self.casa(*self.NOV, dict(self.DEZ[0], valor=2640.3)), ["Até o dia 23: o mesmo que em novembro", ""], "a diferença de centavos")
        self.assertEqual(self.casa(*self.NOV), ["Até o dia 23: R$ 2.640 a menos que em novembro", "ent"], "nada gasto em dezembro")

    def test_sem_gasto_no_mes_passado_ate_o_dia_nao_aparece(self):
        self.assertIsNone(self.casa(*self.DEZ))
        self.assertIsNone(self.casa(self.NOV[1], *self.DEZ), "só depois do dia 23")

    def test_so_no_mes_de_hoje(self):
        self.casa(*self.NOV, *self.DEZ)
        for n in (-1, 1):
            self.mes(n)
            self.assertIsNone(self.linha())
            self.mes(-n)
        self.assertIsNotNone(self.linha())

    def test_os_valores_escondidos_e_o_lugar(self):
        self.casa(*self.NOV, *self.DEZ)
        lugar = self.js("""(() => { const r = document.querySelector('.cx-resumo'), p = r.querySelector('.cx-mesmo'), a = r.getBoundingClientRect(), b = p.getBoundingClientRect();
          return [r.lastElementChild === p, Math.abs(a.width - b.width) < 3, getComputedStyle(p).borderLeftWidth, getComputedStyle(p.querySelector('b')).fontSize, getComputedStyle(p).fontSize]; })()""")
        self.assertEqual(lugar, [True, True, "0px", "14px", "14px"], "no pé dos três números, na largura do cartão")
        self.js("(T.S.oculto = true, T.render(), true)")
        self.assertEqual(self.linha()[0], "Até o dia 23: R$ ••••• a menos que em novembro")

    def test_com_o_mes_que_fecha_noutro_dia(self):
        # fecha no dia 25: no dia 23, dezembro ainda é o mês do Caixa; no dia 28, ele já mostra janeiro
        self.assertEqual(self.casa(*self.NOV, *self.DEZ, mes_fecha="dia", mes_dia=25)[1], "ent")
        self.pg.clock.set_fixed_time("2026-12-28T10:00:00-03:00")
        self.assertIsNone(self.casa(*self.NOV, *self.DEZ, mes_fecha="dia", mes_dia=25))

    def test_o_mes_passado_mais_curto(self):
        self.pg.clock.set_fixed_time("2026-03-31T10:00:00-03:00")
        fev = desp("f1", "Mercado", 100, "2026-02-28", True)
        self.assertEqual(self.casa(fev, desp("m1", "Mercado", 40, "2026-03-31", True)), ["Até o dia 31: R$ 60 a menos que em fevereiro", "ent"])


# ---------------------------------------------------------------------------------------------------------------
class TestNovoLancamento(Caixa):
    """Nova despesa, Novo recebimento e Novo aporte: o que já vem preenchido, os erros e o que fica salvo."""

    def test_adicionar_no_caixa_abre_nova_despesa_de_hoje(self):
        self.caixa()
        self.clicar('#nav [data-a="novo"]')
        self.assertEqual(self.folha(), "Nova despesa")
        self.assertEqual(self.pg.input_value('#lf-data'), "2026-11-02", "a data começa em hoje")
        self.assertEqual(self.pg.input_value('#lf-valor'), "", "o valor começa vazio")
        self.assertEqual(self.marcados('[data-a="lf-set"][data-k="repete"]'), ["Uma vez"])

    def test_salvar_sem_valor_mostra_erro_e_nao_lanca(self):
        self.caixa()
        self.nova()
        self.salvar()
        self.assertEqual(self.folha(), "Nova despesa", "a janela continua aberta")
        self.assertEqual(self.textos('.folha .msg-erro'), ["Coloque o valor."])
        self.assertEqual(self.conta('.folha .pref.erro'), 1, "o campo do valor fica marcado")
        self.assertEqual(self.dados()["lancamentos"], [], "nada foi lançado")

    def test_despesa_de_hoje_comeca_paga(self):
        self.caixa()
        self.nova()
        self.assertEqual(self.situacao(), "Pago")
        self.digitar('#lf-valor', '2500')
        self.salvar()
        self.assertTrue(self.dados()["lancamentos"][0]["pago"], "gravada como paga")

    def test_despesa_com_data_futura_fica_a_pagar(self):
        self.caixa()
        self.nova()
        self.data("2026-11-20")
        self.assertEqual(self.situacao(), "A pagar", "vence depois de hoje: a pagar")
        self.digitar('#lf-valor', '9990')
        self.salvar()
        l = self.dados()["lancamentos"][0]
        self.assertEqual((l["data"], l["pago"], l["valor"]), ("2026-11-20", False, 99.9))

    def test_categorias_acompanham_o_tipo(self):
        self.caixa()
        self.nova()
        cats = lambda: self.textos('.folha [data-a="lf-set"][data-k="categoria"]')
        self.assertIn("Mercado", cats(), "na despesa, as categorias de gasto")
        self.assertNotIn("Salário", cats(), "sem as de recebimento")
        self.categoria("c-mercado")
        self.clicar('.folha [data-a="lf-tipo"][data-v="receita"]')
        self.assertEqual(cats(), ["Salário", "Freelance", "Rendimentos", "Vendas", "Reembolso", "Outros recebimentos"], "no recebimento, só as de recebimento")
        self.assertEqual(self.marcados('[data-a="lf-set"][data-k="categoria"]'), [], "a categoria de gasto não passa para o recebimento")

    def test_sem_descricao_usa_o_nome_da_categoria(self):
        self.caixa()
        self.nova()
        self.digitar('#lf-valor', '4590')
        self.assertEqual(self.pg.input_value('#lf-valor'), "45,90", "os números entram como centavos")
        self.categoria("c-mercado")
        self.salvar()
        l = self.dados()["lancamentos"][0]
        self.assertEqual((l["descricao"], l["categoria"], l["valor"]), ("Mercado", "c-mercado", 45.9))
        self.assertEqual(self.aviso(), "Lançado")
        self.assertIsNone(self.folha(), "a janela fecha")

    def test_descricao_mostra_o_texto_todo(self):
        # 1.59.0: a descrição cresce com o texto (nada cortado) e aumenta puxando o canto; o Enter não quebra a linha
        self.caixa()
        self.nova()
        self.assertEqual(self.js("document.querySelector('#lf-desc').tagName"), "TEXTAREA")
        self.preencher('#lf-desc', 'Compra grande no mercado do bairro com as coisas da festa de aniversário da Ana')
        self.pg.press('#lf-desc', 'Enter')
        info = self.js("(() => { const e = document.querySelector('#lf-desc'); return [e.value.includes(String.fromCharCode(10)), e.scrollHeight <= e.clientHeight + 2, e.clientHeight > 50]; })()")
        self.assertEqual(info, [False, True, True], "sem quebra de linha, o texto todo à vista")

    def test_descricao_ja_usada_traz_categoria_e_conta(self):
        self.caixa(lancamentos=[
            desp("l1", "Padaria Sol", 12.5, "2026-10-01", True, categoria="c-mercado", conta="k-beto", cartao=True),
            desp("l2", "Farmácia", 40, "2026-10-20", True, categoria="c-saude", conta="k-verde")])
        self.nova()
        self.assertEqual(self.marcados('[data-a="lf-conta"]'), ["Banco Verde · Ana"], "começa na conta da última despesa")
        self.preencher('#lf-desc', 'padaria sol')
        self.redesenhar()
        self.assertEqual(self.marcados('[data-a="lf-set"][data-k="categoria"]'), ["Mercado"], "a categoria da última Padaria Sol")
        self.assertEqual(self.marcados('[data-a="lf-conta"]'), ["Banco Azul · Beto"], "a conta da última Padaria Sol")
        self.assertEqual(self.marcados('[data-a="lf-cartao"]'), ["Cartão de crédito"], "no cartão, como da outra vez")

    def test_1_98_categoria_aprendida_com_o_uso(self):
        """1.98.0: a categoria que a casa costuma dar à descrição (a mais usada; sem a igual, a da mesma primeira palavra), até a
        pessoa escolher; a conta da tela e a do calc.py são a mesma."""
        import calc
        ls = [desp("a1", "Padaria Sol", 10, "2026-08-01", True, categoria="c-lazer"),
              desp("a2", "Padaria Sol 2/3", 10, "2026-09-01", True, categoria="c-mercado"),
              desp("a3", "Padaria Sol de outubro", 10, "2026-10-01", True, categoria="c-mercado"),
              desp("b1", "Farmácia Sol", 30, "2026-09-02", True, categoria="c-saude"),
              desp("b2", "Farmácia Lua", 30, "2026-09-12", True, categoria="c-saude"),
              desp("b3", "Farmácia Mar", 30, "2026-10-02", True, categoria="c-saude"),
              desp("c1", "Feira", 30, "2026-10-03", True, categoria="c-outros-gastos"),
              desp("d1", "Acerto", 30, "2026-10-04", True, categoria="c-lazer", ajuste=True)]
        self.caixa(lancamentos=ls)
        d = self.dados()
        for desc in ("padaria sol", "Padaria Sol 3/3", "Farmácia Nova", "Feira", "Acerto", "Bar", "", "2026", "Farm"):
            with self.subTest(desc=desc):
                self.assertEqual(self.js("T.categoriaAprendida('despesa', a)", desc), calc.categoria_aprendida(d, "despesa", desc))
        self.assertEqual([calc.categoria_aprendida(d, "despesa", x) for x in ("Padaria Sol 3/3", "Farmácia Nova", "Feira", "Acerto")], ["c-mercado", "c-saude", "", ""])
        self.assertEqual(self.js("T.chaveDescricao(a)", "Luz de Março 2026 (3/10)"), calc.chave_descricao("Luz de Março 2026 (3/10)"))
        self.nova()
        self.preencher('#lf-desc', 'Farmácia Nova')
        self.redesenhar()
        self.assertEqual(self.marcados('[data-a="lf-set"][data-k="categoria"]'), ["Saúde"])
        self.preencher('#lf-desc', 'Padaria Sol')
        self.redesenhar()
        self.assertEqual(self.marcados('[data-a="lf-set"][data-k="categoria"]'), ["Mercado"], "a descrição mudou e ninguém escolheu: a categoria acompanha")
        self.clicar('.folha [data-a="lf-set"][data-k="categoria"][data-v="c-lazer"]')
        self.preencher('#lf-desc', 'Farmácia Nova')
        self.redesenhar()
        self.assertEqual(self.marcados('[data-a="lf-set"][data-k="categoria"]'), ["Lazer"], "a pessoa escolheu: fica a dela")

    def test_1_57_sem_cartao_de_debito_e_pix(self):
        bancos = [dict(BANCOS[0], contas=[dict(BANCOS[0]["contas"][0], debito=False), BANCOS[0]["contas"][1]]), BANCOS[1]]
        self.abrir(base(bancos=bancos), ui={"tab": "caixa"})
        self.nova()
        self.clicar('.folha [data-a="lf-conta"][data-v="k-ana"]')
        self.assertEqual(self.textos('.folha [data-a="lf-cartao"]'), ["Pix", "Cartão de crédito"], "a conta da Ana não tem cartão de débito")
        self.clicar('.folha [data-a="lf-conta"][data-v="k-beto"]')
        self.assertEqual(self.textos('.folha [data-a="lf-cartao"]'), ["Débito ou Pix", "Cartão de crédito"], "a do Beto tem")

    def test_categoria_sem_o_botao_de_nova(self):
        """1.188.0 (o dono, com o print do Novo recebimento: "Tira o nova categoria daqui"): a grade de categorias da
        janela só tem as categorias; a nova é criada em Mais › Categorias."""
        self.caixa()
        self.nova()
        self.assertEqual(self.conta('.folha .chip.add'), 0, "sem o + Categoria")
        self.assertEqual(self.conta('.folha [data-a="lf-cat-nova"]'), 0)
        self.assertGreater(self.conta('.folha [data-a="lf-set"][data-k="categoria"]'), 0, "as categorias continuam")

    def test_novo_aporte_nasce_a_aplicar_e_todo_mes(self):
        self.abrir(base(bancos=BANCOS))
        self.clicar('#nav [data-a="novo"]')
        self.clicar('.escolhas [data-a="aporte-novo"]')
        self.assertEqual(self.folha(), "Novo aporte")
        self.assertEqual(self.situacao(), "A aplicar", "o compromisso nasce a aplicar")
        self.assertEqual(self.marcados('[data-a="lf-set"][data-k="repete"]'), ["Todo mês"])
        self.digitar('#lf-valor', '80000')
        self.salvar()
        d = self.dados()
        self.assertEqual(d["lancamentos"], [], "nada sai do caixa ainda")
        r = d["recorrencias"][0]
        self.assertEqual((r["aporte"], r["valor"], r["dia"], r["inicio"], r["categoria"], r["descricao"]),
                         (True, 800, 2, "2026-11", "c-investimentos", "Aporte nos investimentos"))
        self.assertEqual(self.aviso(), "Aporte cadastrado: todo mês, também na projeção")

    def test_1_148_novo_aporte_com_a_ia(self):
        # o dono, com o print do Novo aporte: "Veja que aporte não trás a parte da IA, deve trazer também"
        self.abrir(base(bancos=BANCOS))
        self.clicar('#nav [data-a="novo"]')
        self.clicar('.escolhas [data-a="aporte-novo"]')
        self.assertEqual(self.folha(), "Novo aporte")
        self.assertTrue(self.conta('.folha .imp-campo[data-modo="caixa"]'),
                        "o Trazer de mensagem ou imagem também no aporte")


class TestFimDeSemana1152(Caixa):
    """1.152.0 (o dono, com o print do Novo recebimento: "Todo dia 10, a partir de dezembro, mas precisamos de opção para
    indicar que se a data cai em final de semana ele deve jogar para a próxima segunda"). 10/01/2027 é um domingo;
    10/04/2027 e 10/07/2027, sábados."""

    def fds(self, v):
        self.clicar(f'.folha [data-a="lf-set"][data-k="fds"][data-v="{v}"]')

    def test_novo_fixo_na_segunda(self):
        self.caixa()
        self.nova("receita")
        self.data("2026-12-10")
        self.digitar('#lf-valor', '500000')
        self.preencher('#lf-desc', 'Salário')
        self.assertEqual(self.conta('.folha .lf-fds'), 0, "Uma vez: sem o fim de semana")
        self.repetir("mensal")
        self.assertEqual(self.marcados('[data-a="lf-set"][data-k="fds"]'), ["No mesmo dia"])
        self.assertNotIn("cai num", self.folha_texto())
        self.fds("seg")
        self.assertIn("Em janeiro de 2027, o dia 10 cai num domingo: fica para segunda, 11.", self.folha_texto())
        self.assertNotIn("Vale ao salvar", self.folha_texto())
        self.salvar()
        r = self.dados()["recorrencias"][0]
        self.assertEqual((r["dia"], r["fds"]), (10, "seg"))
        self.assertEqual(self.js("T.ocorrencia(T.S.d.recorrencias[0], '2027-01').data"), "2027-01-11")
        self.assertEqual(self.js("T.dataFixo(T.S.d.recorrencias[0], '2026-12')"), "2026-12-10", "no meio da semana, o dia mesmo")
        self.assertEqual(self.js("T.ajustaFds('2027-01-10', 'nada')"), "2027-01-10")
        self.mes(2)
        self.assertEqual(self.ids(), [f"v:{r['id']}:2027-01"])

    def test_todo_ano_e_o_fim_do_mes_que_vai_para_o_mes_seguinte(self):
        self.caixa()
        self.nova()
        self.data("2027-01-31")
        self.digitar('#lf-valor', '10000')
        self.repetir("anual")
        self.fds("seg")
        self.assertIn("Em janeiro de 2027, o dia 31 cai num domingo: fica para segunda, 1 de fevereiro.", self.folha_texto())
        self.salvar()
        r = self.dados()["recorrencias"][0]
        self.assertEqual((r["freq"], r["fds"]), ("anual", "seg"))
        # o de janeiro de 2027 cai em fevereiro, e o mês das categorias também o conta em fevereiro
        self.assertEqual(self.js("T.lancamentosCompetencia('2027-02').filter(o => o.recorrencia === a).map(o => o.data)", r["id"]), ["2027-02-01"])
        self.assertEqual(self.js("T.lancamentosCompetencia('2027-01').filter(o => o.recorrencia === a).length", r["id"]), 0)

    def test_o_feriado_1165(self):
        """1.165.0 (o dono: «a conta que vence num feriado vai para o próximo dia útil, junto com a regra do fim de
        semana»): 21/04/2027 (Tiradentes) é uma quarta. A conta dos feriados é a mesma do calc.py."""
        self.caixa()
        self.nova()
        self.data("2027-04-21")
        self.digitar('#lf-valor', '10000')
        self.repetir("mensal")
        self.assertEqual(self.textos('.folha [data-a="lf-set"][data-k="fds"]'), ["No mesmo dia", "No dia útil seguinte", "No dia útil anterior"])
        self.fds("seg")
        self.assertIn("Em abril de 2027, o dia 21 é feriado (Tiradentes): fica para quinta, 22.", self.folha_texto())
        self.fds("sex")
        self.assertIn("Em abril de 2027, o dia 21 é feriado (Tiradentes): fica para terça, 20.", self.folha_texto())
        self.assertEqual(self.js("[T.ajustaFds('2026-04-03', 'sex'), T.ajustaFds('2026-02-15', 'seg'), T.ajustaFds('2027-01-01', 'seg')]"),
                         ["2026-04-02", "2026-02-18", "2027-01-04"], "Sexta-feira Santa, Carnaval, Ano-novo")
        for a in (2023, 2024, 2026, 2030, 2038):
            self.assertEqual(self.js("T.feriadosCalculados(a)", a), calc.feriados_calculados(a), a)
        self.assertEqual(self.js("T.feriado('x')"), "")
        # os da BrasilAPI (o servidor manda) valem no lugar da conta, ano a ano
        self.js("T.definirFeriados({'2027': {'2027-03-03': 'Feriado inventado'}, 'abc': {}, '2028': {}})")
        self.assertEqual(self.js("[T.feriado('2027-03-03'), T.feriado('2027-04-21'), T.feriado('2026-04-21'), Object.keys(T.FERIADOS_API)]"),
                         ["Feriado inventado", "", "Tiradentes", ["2027"]])
        self.js("T.definirFeriados(null)")
        self.assertEqual(self.js("T.feriado('2027-04-21')"), "Tiradentes")

    def test_fixo_que_ja_existe(self):
        abr = desp("m-abr", "Luz", 150, "2027-04-10", recorrencia="r-luz", competencia="2027-04")
        self.caixa(recorrencias=[dict(LUZ)], lancamentos=[abr])
        self.js("(T.abrirLancamento('v:r-luz:2027-01'), true)")
        self.assertEqual(self.marcados('[data-a="lf-set"][data-k="fds"]'), ["No mesmo dia"])
        self.assertEqual(self.pg.locator('.folha .lf-fds .lbl').inner_text(), "Se cair no fim de semana ou feriado")
        self.fds("sex")
        self.assertIn("Em janeiro de 2027, o dia 10 cai num domingo: fica para sexta, 8. Vale no Salvar todos os meses.", self.folha_texto())
        self.salvar("todos")
        self.assertEqual(self.dados()["recorrencias"][0]["fds"], "sex")
        self.assertEqual(self.lanc("m-abr")["data"], "2027-04-09", "o de abril, já lançado e a pagar, vai junto para a sexta")
        self.assertEqual(self.js("T.ocorrencia(T.S.d.recorrencias[0], '2027-01').data"), "2027-01-08")
        self.js("(T.abrirLancamento('v:r-luz:2027-07'), true)")
        t = self.folha_texto()
        self.assertIn("todo dia 10 (no fim de semana ou feriado, no dia útil anterior)", t)
        self.assertIn("Em julho de 2027, o dia 10 cai num sábado: fica para sexta, 9.", t)
        self.assertEqual(self.pg.input_value('#lf-data'), "2027-07-09")
        self.assertEqual(self.marcados('[data-a="lf-set"][data-k="fds"]'), ["No dia útil anterior"])
        # Só este mês não muda o fixo
        self.fds("seg")
        self.salvar("este")
        self.assertEqual(self.dados()["recorrencias"][0]["fds"], "sex")
        # e No mesmo dia, em Todos os meses, tira
        self.js("(T.abrirLancamento('v:r-luz:2027-01'), true)")
        self.fds("")
        self.salvar("todos")
        self.assertNotIn("fds", self.dados()["recorrencias"][0])
        self.assertEqual(self.lanc("m-abr")["data"], "2027-04-10", "o de abril volta para o dia 10")


# ---------------------------------------------------------------------------------------------------------------
PADARIA = desp("l1", "Padaria", 12.5, "2026-11-01", True, conta="k-verde", categoria="c-mercado")


class TestEditarExcluir(Caixa):
    def test_tocar_no_lancamento_abre_para_editar(self):
        self.caixa(lancamentos=[PADARIA])
        self.clicar('.lanc[data-id="l1"]')
        self.assertEqual(self.folha(), "Despesa")
        self.assertEqual((self.pg.input_value('#lf-valor'), self.pg.input_value('#lf-desc'), self.pg.input_value('#lf-data')),
                         ("12,50", "Padaria", "2026-11-01"), "com o que foi lançado")
        self.assertEqual(self.marcados('[data-a="lf-conta"]'), ["Banco Verde · Ana"])
        # 1.135.0 (o dono: "o botão de excluir… está fora do padrão"): a lixeira no pé, à esquerda, só o ícone
        self.assertEqual(self.conta('.folha-cab [data-a="lf-excluir"]'), 0, "sem a lixeira no alto")
        self.assertEqual(self.pg.eval_on_selector_all('.folha-pe .btn', 'bs => bs.map(b => b.dataset.a)'), ["lf-excluir", "lf-duplicar", "lf-salvar"])
        self.assertEqual(self.pg.get_attribute('.folha-pe [data-a="lf-excluir"]', 'aria-label'), "Apagar")
        self.assertEqual(self.conta('.folha [data-k="repete"]'), 0, "sem o Repetir, que é só do lançamento novo")
        self.assertEqual(self.textos('.folha-pe .btn'), ["", "Duplicar", "Salvar"])

    def test_duplicar_abre_uma_nova_igual_e_salva_outra(self):
        self.caixa(lancamentos=[PADARIA])
        self.clicar('.lanc[data-id="l1"]')
        self.clicar('.folha-pe [data-a="lf-duplicar"]')
        self.assertEqual(self.folha(), "Nova despesa")
        self.assertEqual((self.pg.input_value('#lf-valor'), self.pg.input_value('#lf-desc')), ("12,50", "Padaria"))
        self.assertEqual(self.conta('.folha [data-a="lf-excluir"]'), 0, "a cópia ainda não existe: sem a lixeira")
        self.salvar()
        ls = self.dados()["lancamentos"]
        self.assertEqual([(l["descricao"], l["valor"]) for l in ls], [("Padaria", 12.5), ("Padaria", 12.5)])
        self.assertNotEqual(ls[0]["id"], ls[1]["id"])

    def test_editar_muda_o_mesmo_lancamento(self):
        self.caixa(lancamentos=[PADARIA])
        self.clicar('.lanc[data-id="l1"]')
        self.digitar('#lf-valor', '1590')
        self.salvar()
        self.assertEqual([(l["id"], l["valor"], l["descricao"]) for l in self.dados()["lancamentos"]], [("l1", 15.9, "Padaria")], "o mesmo, sem criar outro")
        self.assertEqual(self.aviso(), "Salvo")
        self.assertIn("− R$ 15,90", self.texto('.lanc[data-id="l1"]'))

    def test_excluir_pede_confirmacao_e_apaga(self):
        self.caixa(lancamentos=[PADARIA])
        self.clicar('.lanc[data-id="l1"]')
        self.excluir()
        self.assertEqual(self.folha(), "Apagar lançamento?")
        self.assertIn("Padaria, R$ 12,50.", self.folha_texto())
        self.assertEqual(len(self.dados()["lancamentos"]), 1, "nada apagado antes de confirmar")
        self.clicar('.folha-pe [data-a="confirmar"]')
        self.assertEqual(self.dados()["lancamentos"], [])
        self.assertEqual(self.aviso(), "Lançamento apagado")
        self.assertEqual(self.ids(), [], "sai da lista")

    def test_cancelar_exclusao_nao_apaga(self):
        self.caixa(lancamentos=[PADARIA])
        self.clicar('.lanc[data-id="l1"]')
        self.excluir()
        self.clicar('.folha-pe [data-a="fechar"]')
        self.assertEqual([l["id"] for l in self.dados()["lancamentos"]], ["l1"])
        self.assertEqual(self.ids(), ["l1"])

    # BUG: "Apagar lançamento?" (e "Apagar fixo", "Apagar parcela") abre no lugar da janela do lançamento (confirmar/escolher
    # chamam abrirFolha sem "sobre"), então Cancelar, X e o Voltar do celular fecham tudo. Pelo AGENTS.md, uma janela aberta
    # de dentro de outra volta para ela. Reproduzir: Caixa › tocar num lançamento › lixeira › Cancelar: volta para a tela do
    # caixa, não para a Despesa.
    def test_cancelar_exclusao_volta_para_o_lancamento(self):
        self.caixa(lancamentos=[PADARIA])
        self.clicar('.lanc[data-id="l1"]')
        self.excluir()
        self.clicar('.folha-pe [data-a="fechar"]')
        self.assertEqual(self.folha(), "Despesa", "o Cancelar volta para a janela de onde a confirmação saiu")

    def test_desfazer_pagamento_pelo_formulario(self):
        self.caixa(lancamentos=[PADARIA])
        self.assertEqual(self.conta('.lanc.feito[data-id="l1"] .visto.on'), 1, "pago: verde, com o visto")
        self.clicar('.lanc[data-id="l1"]')
        self.clicar('.folha [data-a="lf-pago"][data-v=""]')
        self.salvar()
        self.assertFalse(self.lanc("l1")["pago"], "voltou para a pagar")
        self.assertEqual(self.conta('button.visto[data-a="lanc-pagar"][data-id="l1"]'), 1, "volta o círculo para dar baixa")
        self.assertIn("Atrasada", self.texto('.lanc[data-id="l1"]'), "era de ontem")


# ---------------------------------------------------------------------------------------------------------------
class TestParcelas(Caixa):
    def parcelar(self, valor, vezes, conta=None, cartao=False):
        self.nova()
        if conta:
            self.clicar(f'.folha [data-a="lf-conta"][data-v="{conta}"]')
        if cartao:
            self.clicar('.folha [data-a="lf-cartao"][data-v="1"]')
        self.digitar('#lf-valor', valor)
        self.preencher('#lf-desc', 'Geladeira')
        self.repetir("parcelado")
        self.digitar('.folha [data-lf="vezes"]', vezes)
        self.redesenhar()
        self.salvar()

    def test_parcelado_mostra_o_valor_de_cada_parcela(self):
        self.caixa()
        self.nova()
        self.digitar('#lf-valor', '100000')
        self.repetir("parcelado")
        self.digitar('.folha [data-lf="vezes"]', '3')
        self.redesenhar()
        self.assertEqual(self.texto('.folha label[for="lf-valor"]'), "Valor total", "o valor digitado é o da compra")
        self.assertIn("3x de R$ 333,33", self.folha_texto())

    def test_parcelas_viram_lancamentos_nos_meses_seguintes(self):
        self.caixa()
        self.parcelar('100000', '3')
        ls = self.lancs()
        self.assertEqual([(l["parcela"], l["data"], l["valor"]) for l in ls],
                         [("1/3", "2026-11-02", 333.33), ("2/3", "2026-12-02", 333.33), ("3/3", "2027-01-02", 333.34)],
                         "uma por mês; a última leva os centavos que sobram")
        self.assertEqual([l["pago"] for l in ls], [True, False, False], "só a de hoje nasce paga")
        self.assertEqual(len({l["grupo"] for l in ls}), 1, "as três são da mesma compra")
        self.assertEqual(self.aviso(), "3 parcelas lançadas")
        self.mes(1)
        self.assertIn("parcela 2/3", self.texto('.cx-lista .lanc[data-a="lanc"]'), "dezembro mostra a parcela 2/3")

    def test_parcelas_fora_de_2_a_120_dao_erro(self):
        self.caixa()
        self.nova()
        self.digitar('#lf-valor', '100000')
        self.repetir("parcelado")
        for vezes in ("1", "121"):
            with self.subTest(vezes=vezes):
                self.digitar('.folha [data-lf="vezes"]', vezes)
                self.redesenhar()
                self.salvar()
                self.assertEqual(self.textos('.folha .msg-erro'), ["De 2 a 120 vezes."])
        self.assertEqual(self.dados()["lancamentos"], [], "nada foi lançado")

    def test_parcelas_no_cartao_entram_uma_em_cada_fatura(self):
        self.caixa()
        self.parcelar('90000', '3', conta="k-ana", cartao=True)
        self.assertTrue(all(l["cartao"] and l["conta"] == "k-ana" for l in self.lancs()), "todas no cartão da Ana")
        for mes, vence in (("novembro", "12/11"), ("dezembro", "12/12"), ("janeiro", "12/01")):
            with self.subTest(mes=mes):
                fat = self.faturas()
                self.assertEqual(len(fat), 1, "uma fatura no mês")
                self.assertIn(f"Ana · vence {vence} · 1 compra", fat[0])
                self.assertIn("− R$ 300,00", fat[0])
            self.mes(1)

    def test_apagar_esta_e_as_proximas_parcelas(self):
        ps = [desp(f"p{k}", "Geladeira", 300, d, k == 1, parcela=f"{k}/3", grupo="g-gel")
              for k, d in ((1, "2026-11-02"), (2, "2026-12-02"), (3, "2027-01-02"))]
        self.caixa(lancamentos=ps)
        self.mes(1)
        self.clicar('.lanc[data-id="p2"]')
        self.excluir()
        self.assertEqual(self.folha(), "Apagar parcela")
        self.assertEqual(self.opcoes(), ["Só esta parcela", "Esta e as próximas"])
        self.escolher("Esta e as próximas")
        self.assertEqual([l["id"] for l in self.dados()["lancamentos"]], ["p1"], "fica só a primeira")
        self.assertEqual(self.aviso(), "Parcelas apagadas")

    def test_apagar_so_esta_parcela(self):
        ps = [desp(f"p{k}", "Geladeira", 300, d, k == 1, parcela=f"{k}/3", grupo="g-gel")
              for k, d in ((1, "2026-11-02"), (2, "2026-12-02"), (3, "2027-01-02"))]
        self.caixa(lancamentos=ps)
        self.mes(1)
        self.clicar('.lanc[data-id="p2"]')
        self.excluir()
        self.assertIn("Geladeira, parcela 2/3.", self.folha_texto())
        self.escolher("Só esta parcela")
        self.assertEqual([l["id"] for l in self.dados()["lancamentos"]], ["p1", "p3"], "a de janeiro continua")
        self.assertEqual(self.aviso(), "Parcela apagada")
        self.assertEqual(self.ids(), [], "dezembro sem a parcela")


# ---------------------------------------------------------------------------------------------------------------
class TestCartao(Caixa):
    def no_cartao(self, conta):
        self.caixa()
        self.nova()
        self.clicar(f'.folha [data-a="lf-conta"][data-v="{conta}"]')
        self.clicar('.folha [data-a="lf-cartao"][data-v="1"]')

    def fatura(self):
        """O texto de ajuda: em que fatura a compra entra."""
        return next((t for t in self.textos('.folha .ajuda') if t.startswith("Entra na fatura")), None)

    def test_compra_no_cartao_diz_em_que_fatura_entra(self):
        self.no_cartao("k-ana")
        self.assertEqual(self.fatura(), "Entra na fatura que vence em 12/11/2026 (fecha dia 5, vence dia 12).")
        self.assertEqual(self.texto('.folha #lf-data-l'), "Data da compra", "no cartão, a data é a da compra")

    def test_compra_no_dia_do_fechamento_vai_para_a_fatura_seguinte(self):
        self.no_cartao("k-ana")
        self.data("2026-11-04")
        self.assertIn("vence em 12/11/2026", self.fatura(), "na véspera do fechamento: esta fatura")
        self.data("2026-11-05")
        self.assertIn("vence em 12/12/2026", self.fatura(), "no dia do fechamento: a seguinte")

    def test_cartao_que_vence_antes_de_fechar_vai_para_o_outro_mes(self):
        self.no_cartao("k-beto")  # fecha dia 25, vence dia 5: a fatura que fecha em novembro vence em dezembro
        self.data("2026-11-02")
        self.assertIn("vence em 05/12/2026", self.fatura())
        self.data("2026-11-25")
        self.assertIn("vence em 05/01/2027", self.fatura(), "no dia do fechamento: a de janeiro")

    def test_compra_no_cartao_fica_a_pagar_ate_a_fatura(self):
        self.no_cartao("k-ana")
        self.assertEqual(self.situacao(), "A pagar", "a fatura de 12/11 ainda não venceu")
        self.digitar('#lf-valor', '4000')
        self.salvar()
        l = self.dados()["lancamentos"][0]
        self.assertEqual((l["conta"], l["cartao"], l["pago"]), ("k-ana", True, False))

    def test_compra_no_cartao_entra_no_caixa_no_mes_da_fatura(self):
        self.no_cartao("k-ana")
        self.data("2026-11-06")
        self.digitar('#lf-valor', '4000')
        self.preencher('#lf-desc', 'Livraria')
        self.salvar()
        self.assertEqual((self.ids(), self.faturas()), ([], []), "em novembro não sai nada")
        self.mes(1)
        fat = self.faturas()
        self.assertEqual(len(fat), 1)
        self.assertIn("Fatura Banco Azul\nAna · vence 12/12 · 1 compra", fat[0])
        self.assertEqual(self.ids(), [], "a compra fica dentro da fatura")


# ---------------------------------------------------------------------------------------------------------------
class TestFixos(Caixa):
    """Repetir todo mês ou todo ano: o fixo, o mês antes de lançado (v:<fixo>:<AAAA-MM>), pagar, editar e apagar."""

    def abrir_fixo(self, ym="2026-11", id="r-luz"):
        self.clicar(f'.lanc[data-id="v:{id}:{ym}"]')

    def test_todo_mes_cria_o_fixo_com_dia_e_inicio(self):
        self.caixa()
        self.nova()
        self.data("2026-11-10")
        self.digitar('#lf-valor', '15000')
        self.preencher('#lf-desc', 'Luz')
        self.repetir("mensal")
        self.assertIn("Todo dia 10, a partir de novembro.", self.folha_texto())
        self.salvar()
        d = self.dados()
        r = d["recorrencias"][0]
        self.assertEqual((r["descricao"], r["valor"], r["dia"], r["inicio"], r.get("fim"), r.get("freq")), ("Luz", 150, 10, "2026-11", None, None))
        self.assertEqual(d["lancamentos"], [], "a pagar: o mês fica como fixo, sem lançamento")
        self.assertEqual(self.aviso(), "Fixo cadastrado: aparece todo mês")
        self.assertEqual(self.ids(), [f"v:{r['id']}:2026-11"], "e já aparece no caixa de novembro")

    def test_fixo_pago_no_cadastro_ja_lanca_o_mes(self):
        self.caixa()
        self.nova()
        self.digitar('#lf-valor', '120000')
        self.preencher('#lf-desc', 'Aluguel')
        self.repetir("mensal")
        self.salvar()
        d = self.dados()
        r, l = d["recorrencias"][0], d["lancamentos"][0]
        self.assertEqual((l["recorrencia"], l["competencia"], l["pago"], l["valor"]), (r["id"], "2026-11", True, 1200))
        self.assertEqual(self.ids(), [l["id"]], "o fixo de novembro não aparece duas vezes")

    def test_fixo_aparece_antes_de_lancado_neste_mes_e_nos_seguintes(self):
        self.caixa(recorrencias=[LUZ])
        linha = self.texto('.lanc[data-id="v:r-luz:2026-11"]')
        self.assertIn("Contas da casa · fixo", linha)
        self.assertIn("A pagar", linha)
        for ym in ("2026-11", "2026-12", "2027-01"):
            with self.subTest(ym=ym):
                self.assertEqual(self.ids(), [f"v:r-luz:{ym}"])
            self.mes(1)
        self.assertEqual(self.dados()["lancamentos"], [], "sem lançar nada")

    def test_todo_ano_aparece_so_no_mes_da_data(self):
        self.caixa()
        self.nova()
        self.data("2026-12-15")
        self.digitar('#lf-valor', '180000')
        self.preencher('#lf-desc', 'IPVA')
        self.repetir("anual")
        self.assertIn("Todo ano em 15 de dezembro.", self.folha_texto())
        self.salvar()
        r = self.dados()["recorrencias"][0]
        self.assertEqual((r["freq"], r["dia"], r["inicio"]), ("anual", 15, "2026-12"))
        self.assertEqual(self.aviso(), "Fixo cadastrado: aparece todo ano")
        meses = []
        for _ in range(14):  # de novembro de 2026 a dezembro de 2027
            meses.append(self.ids())
            self.mes(1)
        self.assertEqual([k for k, ids in enumerate(meses) if ids], [1, 13], "só nos dezembros")
        self.assertEqual(meses[13], [f"v:{r['id']}:2027-12"])

    def test_fixo_aberto_mostra_que_o_mes_nao_foi_confirmado(self):
        self.caixa(recorrencias=[LUZ])
        self.abrir_fixo()
        self.assertEqual(self.folha(), "Despesa")
        t = self.folha_texto()
        self.assertIn("Gasto fixo, todo dia 10. Valor padrão R$ 150,00. Falta confirmar este mês.", t)
        self.assertEqual(self.texto('.folha label[for="lf-valor"]'), "Valor deste mês")
        self.assertEqual(self.textos('.folha-pe .btn'), ["", "Salvar só este mês", "Salvar todos os meses"], "1.135.0: a lixeira na frente, só o ícone")

    def test_pagar_fixo_com_outro_valor_nao_muda_o_padrao(self):
        self.caixa(recorrencias=[LUZ])
        self.clicar('button.visto[data-id="v:r-luz:2026-11"]')
        self.assertEqual(self.folha(), "Confirmar pagamento")
        self.assertIn("Os próximos meses continuam com R$ 150,00.", self.folha_texto())
        self.digitar('#pg-v', '18000')
        self.clicar('.folha-pe [data-a="pg-ok"]')
        d = self.dados()
        l = d["lancamentos"][0]
        self.assertEqual((l["valor"], l["pago"], l["recorrencia"], l["competencia"], l["data"]), (180, True, "r-luz", "2026-11", "2026-11-10"))
        self.assertEqual(d["recorrencias"][0]["valor"], 150, "o valor padrão continua")
        self.mes(1)
        self.assertIn("− R$ 150,00", self.texto('.lanc[data-id="v:r-luz:2026-12"]'), "dezembro com o padrão")

    def test_salvar_so_este_mes_nao_muda_o_padrao(self):
        self.caixa(recorrencias=[LUZ])
        self.abrir_fixo()
        self.digitar('#lf-valor', '12000')
        self.salvar("este")
        d = self.dados()
        l = d["lancamentos"][0]
        self.assertEqual((l["valor"], l["recorrencia"], l["competencia"], l["pago"]), (120, "r-luz", "2026-11", False))
        self.assertEqual(d["recorrencias"][0]["valor"], 150, "o padrão continua")
        self.assertEqual(self.ids(), [l["id"]], "o mês lançado fica no lugar do fixo")

    def test_salvar_todos_os_meses_muda_os_proximos(self):
        self.caixa(recorrencias=[LUZ])
        self.abrir_fixo()
        self.digitar('#lf-valor', '17000')
        self.salvar("todos")
        d = self.dados()
        self.assertEqual(d["recorrencias"][0]["valor"], 170, "o valor padrão mudou")
        self.assertEqual(d["lancamentos"], [], "sem lançar nada")
        self.mes(1)
        self.assertIn("− R$ 170,00", self.texto('.lanc[data-id="v:r-luz:2026-12"]'))

    def test_mudar_o_dia_em_todos_os_meses_muda_o_dia_do_fixo(self):
        self.caixa(recorrencias=[LUZ])
        self.abrir_fixo()
        self.data("2026-11-20")
        self.salvar("todos")
        self.assertEqual(self.dados()["recorrencias"][0]["dia"], 20)
        self.mes(1)
        self.assertEqual(self.pg.locator('.cx-grupo.dia .cx-grupo-t b').all_text_contents(), ["dom, 20 de dez"], "dezembro no dia 20")

    # (era bug até a 1.24.0: o fixo do dia 31 virava do dia 30 ao salvar num mês de 30 dias)
    def test_mudar_so_o_valor_de_um_fixo_do_dia_31_num_mes_de_30_dias_mantem_o_dia(self):
        self.caixa(recorrencias=[fixo("r-alug", "Aluguel", 1500, 31, "2026-01", categoria="c-moradia")])
        self.abrir_fixo(id="r-alug")
        self.digitar('#lf-valor', '160000')
        self.salvar("todos")
        r = self.dados()["recorrencias"][0]
        self.assertEqual(r["valor"], 1600)
        self.assertEqual(r["dia"], 31, "só o valor mudou: o aluguel continua no dia 31 (31/12, 31/01...)")

    def test_apagar_fixo_oferece_tres_escolhas(self):
        self.caixa(recorrencias=[LUZ], lancamentos=[desp("l-out", "Luz", 140, "2026-10-10", True, recorrencia="r-luz", competencia="2026-10")])
        self.abrir_fixo()
        self.excluir()
        self.assertEqual(self.folha(), "Apagar fixo")
        self.assertEqual(self.opcoes(), ["Só o de novembro", "Parar a partir de novembro", "Apagar o fixo e o que ele já lançou (1)"])
        self.assertEqual(len(self.dados()["recorrencias"]), 1, "nada muda antes de escolher")

    def test_apagar_so_este_mes_pula_o_mes(self):
        self.caixa(recorrencias=[LUZ])
        self.abrir_fixo()
        self.excluir()
        self.escolher("Só o de novembro")
        self.assertEqual(self.ids(), [], "novembro sem a Luz")
        d = self.dados()
        l = d["lancamentos"][0]
        self.assertEqual((l["recorrencia"], l["competencia"], l["pulado"]), ("r-luz", "2026-11", True))
        self.assertEqual(len(d["recorrencias"]), 1, "o fixo continua")
        self.assertEqual(self.aviso(), "Apagado deste mês")
        self.mes(1)
        self.assertEqual(self.ids(), ["v:r-luz:2026-12"], "dezembro continua com a Luz")

    def test_parar_a_partir_do_mes_mantem_o_que_ja_foi_pago(self):
        luz = fixo("r-luz", "Luz", 150, 10, "2026-09", categoria="c-contas")
        pagos = [desp("l-set", "Luz", 140, "2026-09-10", True, recorrencia="r-luz", competencia="2026-09"),
                 desp("l-out", "Luz", 160, "2026-10-10", True, recorrencia="r-luz", competencia="2026-10")]
        dez = desp("l-dez", "Luz", 155, "2026-12-10", False, recorrencia="r-luz", competencia="2026-12")
        self.caixa(recorrencias=[luz], lancamentos=pagos + [dez])
        self.mes(1)
        self.clicar('.lanc[data-id="l-dez"]')
        self.excluir()
        self.escolher("Parar a partir de dezembro")
        d = self.dados()
        self.assertEqual(d["recorrencias"][0]["fim"], "2026-11", "o último mês é novembro")
        self.assertEqual(sorted(l["id"] for l in d["lancamentos"]), ["l-out", "l-set"],
                         "setembro e outubro, pagos, continuam; o de dezembro, ainda a pagar, sai junto com o fixo")
        self.assertEqual(self.aviso(), "Fixo encerrado: o que já foi lançado continua")
        self.assertEqual(self.ids(), [], "dezembro sem a Luz")
        self.mes(-1)
        self.assertEqual(self.ids(), ["v:r-luz:2026-11"], "novembro ainda tem")

    def test_apagar_o_fixo_e_o_que_ele_lancou(self):
        self.caixa(recorrencias=[LUZ], lancamentos=[
            desp("l-out", "Luz", 160, "2026-10-10", True, recorrencia="r-luz", competencia="2026-10"),
            desp("l-merc", "Mercado", 80, "2026-11-01", True)])
        self.abrir_fixo()
        self.excluir()
        self.escolher("Apagar o fixo e o que ele já lançou (1)")
        d = self.dados()
        self.assertEqual(d["recorrencias"], [])
        self.assertEqual([l["id"] for l in d["lancamentos"]], ["l-merc"], "o resto do caixa fica")
        self.assertEqual(self.aviso(), "Fixo apagado")
        self.assertEqual(self.ids(), ["l-merc"])

    def test_apagar_fixo_anual_so_deste_ano(self):
        ipva = fixo("r-ipva", "IPVA", 1200, 15, "2025-11", freq="anual", categoria="c-impostos")
        self.caixa(recorrencias=[ipva])
        self.clicar('.lanc[data-id="v:r-ipva:2026-11"]')
        self.excluir()
        self.assertEqual(self.folha(), "Apagar fixo")
        self.assertIn("IPVA é um gasto fixo, todo ano.", self.folha_texto())
        self.assertEqual(self.opcoes(), ["Só o de 2026", "Parar a partir de novembro de 2026", "Apagar o fixo"])
        self.escolher("Só o de 2026")
        self.assertEqual(self.aviso(), "Apagado deste ano")
        l = self.dados()["lancamentos"][0]
        self.assertEqual((l["recorrencia"], l["competencia"], l["pulado"]), ("r-ipva", "2026-11", True))
        self.assertEqual(self.ids(), [], "novembro sem o IPVA")

    def test_parar_um_fixo_no_mes_em_que_comecou_apaga_o_fixo(self):
        novo = fixo("r-acad", "Academia", 120, 10, "2026-11", categoria="c-saude")
        self.caixa(recorrencias=[novo])
        self.clicar('.lanc[data-id="v:r-acad:2026-11"]')
        self.excluir()
        self.escolher("Parar a partir de novembro")
        self.assertEqual(self.dados()["recorrencias"], [], "nada ficou antes de novembro: o fixo sai")
        self.assertEqual(self.ids(), [])

    def test_so_deste_mes_num_fixo_ja_lancado_marca_o_lancamento_como_pulado(self):
        nov = desp("l-nov", "Luz", 150, "2026-11-10", False, recorrencia="r-luz", competencia="2026-11", categoria="c-contas")
        self.caixa(recorrencias=[LUZ], lancamentos=[nov])
        self.clicar('.lanc[data-id="l-nov"]')
        self.excluir()
        self.escolher("Só o de novembro")
        l = self.dados()["lancamentos"]
        self.assertEqual([(x["id"], x.get("pulado")) for x in l], [("l-nov", True)], "o mesmo lançamento, pulado")
        self.assertEqual(self.ids(), [])

    def test_recebimento_fixo_apagado_solta_o_gasto_descontado_dele(self):
        self.caixa(recorrencias=[SAL_FIXO, PLANO])
        self.clicar('.lanc[data-id="v:r-sal:2026-11"]')
        self.excluir()
        self.assertIn("um recebimento fixo, todo mês", self.folha_texto())
        self.escolher("Apagar o fixo")
        d = self.dados()
        self.assertEqual([r["id"] for r in d["recorrencias"]], ["r-plano"])
        self.assertNotIn("vinculo", d["recorrencias"][0], "o plano de saúde fica por conta própria")

    def test_fixo_parado_sai_da_lista_de_fixos(self):
        self.caixa(recorrencias=[LUZ, fixo("r-net", "Internet", 99.9, 20, "2026-01", categoria="c-contas")])
        self.ir_mais("caixa")
        self.assertEqual(self.conta('#fixos .banco-row'), 2)
        self.clicar('#fixos .banco-row[data-id="r-luz"]')  # abre o do próximo mês (dezembro)
        self.excluir()
        self.escolher("Parar a partir de dezembro")
        fixos = self.textos('#fixos .banco-row')
        self.assertEqual(len(fixos), 1, "a Luz parada sai da lista")
        self.assertIn("Internet", fixos[0])


# ---------------------------------------------------------------------------------------------------------------
SALARIO = rec("l-sal", "Salário", 5000, "2026-11-02", True, conta="k-verde", categoria="c-salario", descontos=[INSS])


class TestDesfazer(Caixa):
    """Depois de apagar, o aviso tem o Desfazer (como nos outros apps da família): volta tudo como era."""

    def test_lancamento_volta_no_mesmo_lugar(self):
        mercado = desp("l2", "Mercado", 80, "2026-11-03", True)
        self.caixa(lancamentos=[PADARIA, mercado])
        antes = self.dados()["lancamentos"]
        self.clicar('.lanc[data-id="l1"]')
        self.excluir()
        self.clicar('.folha-pe [data-a="confirmar"]')
        self.assertEqual([l["id"] for l in self.dados()["lancamentos"]], ["l2"])
        self.desfazer()
        self.assertEqual(self.dados()["lancamentos"], antes, "o mesmo lançamento, na mesma posição")
        self.assertEqual(self.aviso(), "Desfeito")
        self.assertEqual(self.js("document.querySelector('#toast .toast-a')"), None, "o Desfeito não tem outro Desfazer")
        self.assertIn("l1", self.ids())

    def abrir_fixo(self, ym="2026-11", id="r-luz"):
        self.clicar(f'.lanc[data-id="v:{id}:{ym}"]')

    def test_fixo_so_deste_mes_e_parar(self):
        self.caixa(recorrencias=[LUZ])
        self.abrir_fixo()
        self.excluir()
        self.escolher("Só o de novembro")
        self.assertEqual(len(self.dados()["lancamentos"]), 1, "a linha que pula o mês")
        self.desfazer()
        self.assertEqual(self.dados()["lancamentos"], [], "a linha que pulava o mês sai")
        self.assertEqual(self.ids(), ["v:r-luz:2026-11"])
        self.abrir_fixo()
        self.excluir()
        self.escolher("Parar a partir de novembro")
        self.desfazer()
        self.assertEqual(self.dados()["recorrencias"][0].get("fim"), LUZ.get("fim"), "o fixo volta a valer")

    def test_o_que_mudou_depois_fica(self):
        mercado = desp("l2", "Mercado", 80, "2026-11-03", True)
        self.caixa(lancamentos=[PADARIA, mercado])
        self.clicar('.lanc[data-id="l1"]')
        self.excluir()
        self.clicar('.folha-pe [data-a="confirmar"]')
        # outro aparelho muda o Mercado antes do Desfazer
        self.js("(T.persistir(d => { d.lancamentos.find(l => l.id === 'l2').valor = 99; }), true)")
        self.esperar()
        self.desfazer()
        d = {l["id"]: l["valor"] for l in self.dados()["lancamentos"]}
        self.assertEqual(d, {"l1": 12.5, "l2": 99}, "a Padaria volta e o Mercado fica com o valor novo")

    def test_aviso_comum_sem_desfazer_e_some(self):
        self.caixa(lancamentos=[PADARIA])
        self.js("(T.toast('Salvo'), true)")
        self.assertEqual(self.aviso(), "Salvo")
        self.assertEqual(self.js("document.getElementById('toast').classList.contains('com-acao')"), False)


class TestSalario(Caixa):
    """Salário pelo bruto, impostos na fonte e a despesa descontada do salário (vínculo)."""

    def salario_com_inss(self):
        self.caixa()
        self.nova("receita")
        self.digitar('#lf-valor', '500000')
        self.abrir_descontos()
        self.clicar('.folha [data-a="lf-desc-add"][data-v="0"]')  # INSS
        self.digitar('.folha [data-lfd="valor"][data-i="0"]', '11')

    def test_descontos_na_fonte_mostram_bruto_e_liquido(self):
        self.salario_com_inss()
        self.assertEqual(self.texto('.folha label[for="lf-valor"]'), "Valor bruto")
        self.assertEqual(self.pg.input_value('.folha [data-lfd="descricao"][data-i="0"]'), "INSS")
        self.assertEqual(self.texto('#lfd-v-0'), "− R$ 550,00", "11% de 5.000")
        self.assertEqual(self.texto('#lf-desc-res').split("\n"),
                         ["Bruto", "R$ 5.000,00", "Descontos", "− R$ 550,00", "Líquido", "R$ 4.450,00", "cai na conta"])

    def test_1_158_1_descontos_embaixo_da_categoria_e_fecham(self):
        # o dono, com o print do Novo recebimento: "A parte de desconto da fonte deve ficar abaixo da descrição e no mesmo
        # padrao de retrair"
        self.caixa()
        self.nova("receita")
        # 1.157.0 (o dono: "descontos na fonte deve valer somente para categoria Salário"): sem o Salário, sem o campo
        self.assertEqual(self.conta('.folha .desc-sec'), 0, "sem categoria")
        self.clicar('.folha [data-a="lf-set"][data-k="categoria"][data-v="c-freelance"]')
        self.assertEqual(self.conta('.folha .desc-sec'), 0, "noutra categoria")
        self.clicar('.folha [data-a="lf-set"][data-k="categoria"][data-v="c-salario"]')
        self.assertEqual(self.conta('.folha .desc-sec'), 1, "no Salário")
        ordem = self.js("[...document.querySelectorAll('.folha-corpo > *')].map(e => e.querySelector('#lf-valor, #lf-desc')?.id || (e.querySelector('[data-k=\"categoria\"]') ? 'cat' : '') || (e.matches('.desc-sec') ? 'desc' : '')).filter(Boolean)")
        # 1.158.1 (o dono: "deve aparecer abaixo da categoria e nao acima"): logo depois da Categoria
        self.assertLess(ordem.index("lf-desc"), ordem.index("cat"), ordem)
        self.assertEqual(ordem.index("desc") - ordem.index("cat"), 1, ordem)
        self.assertEqual(self.conta('.folha .desc-sec.shut'), 1, "vazio, começa fechado")
        self.assertEqual(self.conta('.folha [data-a="lf-desc-add"]:visible'), 0)
        self.assertEqual(self.js("getComputedStyle(document.querySelector('#lf-desc-val')).display"), "inline", "fechado, diz o que tem")
        self.assertEqual(self.texto('#lf-desc-val'), "· Nenhum")
        self.assertEqual(self.js("document.querySelector('.folha .desc-sec > .lbl').getAttribute('aria-expanded')"), "false")
        self.assertEqual(self.conta('.folha .desc-sec > .lbl svg'), 1, "com o ícone, como os outros campos")
        self.digitar('#lf-valor', '500000')
        self.abrir_descontos()
        self.assertEqual(self.conta('.folha .desc-sec.shut'), 0)
        self.clicar('.folha [data-a="lf-desc-add"][data-v="0"]')  # INSS
        self.digitar('.folha [data-lfd="valor"][data-i="0"]', '11')
        self.clicar('.folha .desc-sec > .lbl')  # fecha
        self.assertEqual(self.conta('.folha .desc-sec.shut'), 1)
        self.assertEqual(self.texto('#lf-desc-val'), "· INSS · − R$ 550,00", "fechado, quais e quanto")
        self.clicar('.folha .desc-sec > .lbl')  # e abre de novo
        self.assertEqual(self.conta('.folha .desc-sec.shut'), 0)

    def test_tirar_um_imposto_e_mudar_o_nome(self):
        self.salario_com_inss()
        self.clicar('.folha [data-a="lf-desc-add"][data-v="1"]')
        self.assertEqual(self.conta('.folha [data-a="lf-desc-rm"]'), 2)
        self.preencher('.folha [data-lfd="descricao"][data-i="1"]', "IR na fonte")
        self.clicar('.folha [data-a="lf-desc-rm"][data-v="0"]')  # tira o INSS
        self.assertEqual(self.conta('.folha [data-a="lf-desc-rm"]'), 1)
        self.assertEqual(self.pg.input_value('.folha [data-lfd="descricao"][data-i="0"]'), "IR na fonte", "fica o outro, com o nome escrito")
        self.digitar('.folha [data-lfd="valor"][data-i="0"]', '150')
        self.assertEqual(self.texto('#lf-desc-res').split("\n")[3], "− R$ 5.000,00", "a porcentagem para em 100%")
        self.digitar('.folha [data-lfd="valor"][data-i="0"]', '15')
        self.assertEqual(self.texto('#lf-desc-res').split("\n")[3], "− R$ 750,00", "15% de 5.000")
        self.salvar()
        self.assertEqual([x["descricao"] for x in self.dados()["lancamentos"][0]["descontos"]], ["IR na fonte"])

    def test_imposto_fica_salvo_como_porcentagem_do_bruto(self):
        self.salario_com_inss()
        self.salvar()
        l = self.dados()["lancamentos"][0]
        self.assertEqual(l["valor"], 5000, "o recebimento é o bruto")
        self.assertEqual([{k: x[k] for k in ("descricao", "modo", "valor", "categoria")} for x in l["descontos"]],
                         [{"descricao": "INSS", "modo": "pct", "valor": 11, "categoria": "c-impostos"}])

    def test_salario_na_lista_mostra_bruto_descontos_e_liquido(self):
        self.caixa(lancamentos=[SALARIO])
        self.assertEqual(self.ids(), ["l-sal"], "o imposto não aparece solto")
        self.assertIn("+ R$ 5.000,00", self.texto('.lanc[data-id="l-sal"]'), "o salário pelo bruto")
        self.assertEqual(self.texto('.desc-tog').split("\n"), ["1 desconto · líquido R$ 4.450,00", "− R$ 550,00"])
        self.clicar('.desc-tog')
        self.assertIn("INSS\nImpostos e taxas · 11% do bruto · já pago, na fonte\n− R$ 550,00", self.texto('.desc-itens .lanc'))

    def test_imposto_sai_do_caixa_no_mesmo_dia(self):
        self.caixa(lancamentos=[SALARIO])
        self.assertEqual(self.resumo()[0], ["R$ 5.000", "R$ 550", "R$ 4.450"], "entrou o bruto, saiu o imposto")
        self.assertIn("R$ 4.450,00", self.texto('.cx-saldo'), "no saldo de hoje, o líquido")
        self.assertEqual(espacos(self.pg.locator('.cx-grupo.dia .cx-grupo-v').all_text_contents()), ["+ R$ 4.450"], "no mesmo dia do salário")

    def test_despesa_descontada_do_salario_tem_baixa_com_ele(self):
        self.caixa(recorrencias=[SAL_FIXO])
        self.nova()
        self.assertEqual(self.pg.locator('#lf-vinc option').all_text_contents(),
                         ["Nenhum recebimento", "Salário (dia 5)"])
        self.pg.select_option('#lf-vinc', 'r-sal')
        self.esperar()
        self.assertEqual(self.texto('.folha .vinc-st'), "Baixa com Salário")
        self.assertEqual(self.conta('.folha [data-a="lf-pago"]'), 0, "sem Pago e A pagar: segue o salário")
        self.assertEqual(self.conta('.folha [data-a="lf-conta"]'), 0, "sem conta: sai da conta do salário")
        self.digitar('#lf-valor', '40000')
        self.preencher('#lf-desc', 'Plano de saúde')
        self.salvar()
        l = self.dados()["lancamentos"][0]
        self.assertEqual((l["vinculo"], l["conta"], l["pago"], l["cartao"]), ("r-sal", "k-verde", False, False), "o salário de novembro ainda não entrou")

    def test_receber_o_salario_da_baixa_na_despesa_ligada(self):
        self.caixa(recorrencias=[SAL_FIXO, PLANO])
        self.clicar('button.visto[data-id="v:r-sal:2026-11"]')
        self.assertEqual(self.folha(), "Confirmar recebimento")
        self.clicar('.folha-pe [data-a="pg-ok"]')
        plano = [l for l in self.dados()["lancamentos"] if l.get("recorrencia") == "r-plano"]
        self.assertEqual([(l["pago"], l["data"], l["conta"], l["competencia"]) for l in plano], [(True, "2026-11-05", "k-verde", "2026-11")],
                         "pago no dia e na conta do salário")
        self.assertEqual(self.aviso(), "Recebimento confirmado")

    def test_despesa_ligada_fica_dentro_do_salario(self):
        self.caixa(recorrencias=[SAL_FIXO, PLANO], lancamentos=[
            rec("l-sal", "Salário", 5000, "2026-11-02", True, conta="k-verde", categoria="c-salario", recorrencia="r-sal", competencia="2026-11"),
            desp("l-plano", "Plano de saúde", 400, "2026-11-02", True, conta="k-verde", categoria="c-saude", recorrencia="r-plano", competencia="2026-11", vinculo="r-sal")])
        self.assertEqual(self.ids(), ["l-sal"], "o plano não aparece solto")
        self.assertEqual(self.texto('.desc-tog').split("\n"), ["1 desconto · líquido R$ 4.600,00", "− R$ 400,00"])
        self.clicar('.desc-tog')
        self.assertIn("Plano de saúde\nSaúde · fixo · já pago, descontado", self.texto('.desc-itens .lanc'))
        self.assertIn("R$ 4.600,00", self.texto('.cx-saldo'))

    def test_receber_salario_com_descontos_abre_o_formulario(self):
        self.caixa(recorrencias=[dict(SAL_FIXO, descontos=[INSS])])
        self.clicar('button.visto[data-id="v:r-sal:2026-11"]')
        self.assertEqual(self.folha(), "Confirmar recebimento")
        self.assertEqual(self.situacao(), "Recebido")
        self.assertIn("Líquido\nR$ 4.450,00", self.texto('#lf-desc-res'), "o líquido para conferir com o que caiu na conta")
        self.salvar("este")
        l = self.dados()["lancamentos"][0]
        self.assertEqual((l["pago"], l["valor"], l["competencia"], [x["descricao"] for x in l["descontos"]]), (True, 5000, "2026-11", ["INSS"]))


# ---------------------------------------------------------------------------------------------------------------
NET = desp("l-net", "Internet", 99.9, "2026-11-20", False, conta="k-verde", categoria="c-contas")


class TestPagar(Caixa):
    """O círculo do lado do valor: Paguei, Recebi, Apliquei."""

    def test_circulo_abre_confirmar_pagamento(self):
        self.caixa(lancamentos=[NET])
        self.assertIn("A pagar", self.texto('.lanc[data-id="l-net"]'))
        self.clicar('button.visto[data-id="l-net"]')
        self.assertEqual(self.folha(), "Confirmar pagamento")
        self.assertIn("Internet · 20/11/2026", self.folha_texto())
        self.assertEqual(self.pg.input_value('#pg-v'), "99,90", "com o valor lançado")
        self.assertEqual(self.textos('.folha-pe .btn'), ["Paguei"], "1.130.2: sem o Cancelar no pé")

    def test_paguei_com_outro_valor_fica_pago_e_verde(self):
        self.caixa(lancamentos=[NET])
        self.clicar('button.visto[data-id="l-net"]')
        self.digitar('#pg-v', '10500')
        self.clicar('.folha-pe [data-a="pg-ok"]')
        l = self.lanc("l-net")
        self.assertEqual((l["pago"], l["valor"], l["data"]), (True, 105, "2026-11-20"), "pago com o valor certo, na mesma data")
        self.assertIsNone(self.folha())
        self.assertEqual(self.aviso(), "Pagamento confirmado")
        self.assertEqual(self.conta('.lanc.feito[data-id="l-net"] .visto.on'), 1, "verde, com o visto")
        self.assertNotIn("A pagar", self.texto('.lanc[data-id="l-net"]'))

    def test_pagar_sem_valor_avisa(self):
        self.caixa(lancamentos=[NET])
        self.clicar('button.visto[data-id="l-net"]')
        self.digitar('#pg-v', '')
        self.clicar('.folha-pe [data-a="pg-ok"]')
        self.assertEqual(self.aviso(), "Coloque o valor.")
        self.assertEqual(self.folha(), "Confirmar pagamento", "a janela continua aberta")
        self.assertFalse(self.lanc("l-net")["pago"])

    def test_recebimento_pendente_pede_recebi(self):
        self.caixa(lancamentos=[rec("l-fr", "Freela", 400, "2026-11-28", False, categoria="c-freelance")])
        self.assertIn("A receber", self.texto('.lanc[data-id="l-fr"]'))
        btn = self.pg.locator('button.visto[data-id="l-fr"]')
        self.assertEqual(btn.get_attribute("aria-label"), "Recebi: Freela")
        self.clicar('button.visto[data-id="l-fr"]')
        self.assertEqual(self.folha(), "Confirmar recebimento")
        self.assertIn("Quanto entrou", self.folha_texto())
        self.assertEqual(self.textos('.folha-pe .btn'), ["Recebi"])
        self.clicar('.folha-pe [data-a="pg-ok"]')
        self.assertTrue(self.lanc("l-fr")["pago"])
        self.assertEqual(self.aviso(), "Recebimento confirmado")

    def test_aporte_aplicado_soma_no_investimento(self):
        inv = {"id": "i-cdb", "nome": "CDB Azul", "banco": "b-azul", "valor": 10000, "indexador": "parado", "tipo": "cdb", "data_valor": "2026-11-02"}
        ap = fixo("r-ap", "Aporte", 800, 6, "2026-01", aporte=True, categoria="c-investimentos")
        self.caixa(recorrencias=[ap], investimentos=[inv])
        self.assertIn("A aplicar", self.texto('.lanc[data-id="v:r-ap:2026-11"]'))
        self.clicar('button.visto[data-id="v:r-ap:2026-11"]')
        self.assertEqual(self.folha(), "Confirmar aporte")
        self.assertEqual(self.marcados('[data-a="pg-inv"]'), ["CDB Azul"], "o único investimento já vem escolhido")
        self.assertIn("CDB Azul: R$ 10.000,00 → R$ 10.800,00.", self.folha_texto())
        self.clicar('.folha-pe [data-a="pg-ok"]')
        d = self.dados()
        self.assertEqual(d["investimentos"][0]["valor"], 10800, "o aporte soma ao investimento")
        l = d["lancamentos"][0]
        self.assertEqual((l["pago"], l["valor"], l["investimento"], l["competencia"]), (True, 800, "i-cdb", "2026-11"))
        self.assertEqual(self.aviso(), "Aplicado em CDB Azul")


# ---------------------------------------------------------------------------------------------------------------
class TestAjusteSaldo(Caixa):
    """Ajustar saldo: a diferença para o saldo do banco vira um lançamento de ajuste."""

    def com_mil(self):
        self.caixa(lancamentos=[rec("l-sal", "Salário", 1000, "2026-11-01", True, categoria="c-salario")])
        self.clicar('[data-a="cx-ajuste"]')

    def ajustes(self):
        return [l for l in self.dados()["lancamentos"] if l.get("ajuste")]

    def test_ajuste_para_mais_lanca_entrada_de_ajuste(self):
        self.com_mil()
        self.assertEqual(self.folha(), "Ajustar saldo")
        self.assertEqual(self.pg.input_value('#aj-v'), "1.000,00", "começa com o saldo de hoje")
        self.digitar('#aj-v', '125000')
        self.clicar('.folha-pe [data-a="aj-ok"]')
        aj = self.ajustes()
        self.assertEqual([(l["tipo"], l["valor"], l["pago"], l["data"], l["descricao"]) for l in aj], [("receita", 250, True, "2026-11-02", "Ajuste de saldo")])
        self.assertIsNone(self.folha())
        self.assertEqual(self.aviso(), "Saldo ajustado")
        self.assertIn("R$ 1.250,00", self.texto('.cx-saldo'))

    def test_ajuste_para_menos_lanca_saida_de_ajuste(self):
        self.com_mil()
        self.digitar('#aj-v', '80000')
        self.clicar('.folha-pe [data-a="aj-ok"]')
        self.assertEqual([(l["tipo"], l["valor"]) for l in self.ajustes()], [("despesa", 200)])
        self.assertIn("R$ 800,00", self.texto('.cx-saldo'))

    def test_ajuste_igual_ao_saldo_nao_lanca_nada(self):
        self.com_mil()
        self.clicar('.folha-pe [data-a="aj-ok"]')
        self.assertEqual(self.aviso(), "O saldo já está certo.")
        self.assertEqual(self.ajustes(), [])
        self.assertIsNone(self.folha())

    def test_ajuste_fica_fora_das_entradas_saidas_e_categorias(self):
        self.com_mil()
        self.digitar('#aj-v', '125000')
        self.clicar('.folha-pe [data-a="aj-ok"]')
        self.assertEqual(self.resumo()[0], ["R$ 1.000", "R$ 0", "R$ 1.000"], "Entrou continua R$ 1.000")
        aj = self.ajustes()[0]
        self.assertIn("Ajuste de saldo", self.texto(f'.lanc[data-id="{aj["id"]}"]'))
        self.assertEqual(self.conta(f'.lanc[data-id="{aj["id"]}"] .visto'), 0, "sem círculo nem visto")
        self.clicar('[data-a="cx-modo"][data-v="categorias"]')
        self.assertEqual(self.textos('#cx-por-recebimento .comp .nm b'), ["Salário"], "o ajuste não entra nas categorias")

    # (era bug até a 1.24.0: o saldo negativo aparecia sem o sinal)
    def test_ajuste_com_saldo_negativo_mostra_o_sinal(self):
        self.caixa(lancamentos=[desp("l-al", "Aluguel", 500, "2026-11-01", True)])
        self.clicar('[data-a="cx-ajuste"]')
        self.assertIn(self.pg.input_value('#aj-v'), ("-500,00", "−500,00"), "o saldo de hoje é −R$ 500,00, não R$ 500,00")
        self.assertEqual(self.texto('[data-a="aj-sinal"].on'), "Negativo")

    def test_ajuste_negativo_pelo_botao_e_pelo_sinal(self):
        self.caixa(lancamentos=[desp("l-al", "Aluguel", 500, "2026-11-01", True)])
        self.clicar('[data-a="cx-ajuste"]')
        self.digitar('#aj-v', '30000')
        self.assertEqual(self.pg.input_value('#aj-v'), "-300,00", "o sinal continua ao redigitar")
        self.clicar('[data-a="aj-ok"]')
        aj = self.ajustes()[0]
        self.assertEqual((aj["tipo"], aj["valor"]), ("receita", 200), "de −500 para −300: entra 200")

    def test_ajuste_positivo_quando_estava_negativo(self):
        self.caixa(lancamentos=[desp("l-al", "Aluguel", 500, "2026-11-01", True)])
        self.clicar('[data-a="cx-ajuste"]')
        self.clicar('[data-a="aj-sinal"][data-v="+"]')
        self.digitar('#aj-v', '10000')
        self.clicar('[data-a="aj-ok"]')
        aj = self.ajustes()[0]
        self.assertEqual((aj["tipo"], aj["valor"]), ("receita", 600), "de −500 para +100: entra 600")


# ---------------------------------------------------------------------------------------------------------------
FARM = desp("l-farm", "Farmácia", 90, "2026-10-20", False, conta="k-ana", cartao=True, categoria="c-saude")
POSTO = desp("l-posto", "Posto", 210, "2026-10-28", False, conta="k-ana", cartao=True, categoria="c-transporte")
LIVRO = desp("l-livro", "Livraria", 60, "2026-10-10", False, conta="k-beto", cartao=True, categoria="c-educacao")


class TestFaturas(Caixa):
    def test_compras_no_cartao_viram_uma_fatura_por_cartao_e_vencimento(self):
        self.caixa(lancamentos=[FARM, POSTO, LIVRO])
        fat = self.faturas()
        self.assertEqual(len(fat), 2, "uma fatura por cartão")
        self.assertIn("Fatura Banco Azul\nBeto · vence 05/11 · 1 compra", fat[0])
        self.assertIn("− R$ 60,00", fat[0])
        self.assertIn("Fatura Banco Azul\nAna · vence 12/11 · 2 compras", fat[1])
        self.assertIn("− R$ 300,00", fat[1])
        self.assertIn("Aberta", fat[1])
        self.assertEqual(self.ids(), [], "as compras ficam dentro das faturas")
        self.assertEqual(self.pg.locator('.cx-grupo.dia .cx-grupo-t b').all_text_contents(), ["qui, 5 de nov", "qui, 12 de nov"], "no dia do vencimento")

    def test_abrir_fatura_mostra_as_compras(self):
        self.caixa(lancamentos=[FARM, POSTO])
        self.clicar('.lanc.fatura')
        itens = self.textos('.fatura-itens .lanc')
        self.assertEqual(len(itens), 2)
        self.assertIn("Farmácia\nSaúde · 20/10", itens[0], "com a data da compra")
        self.assertIn("Posto\nTransporte · 28/10", itens[1])
        self.assertEqual(self.pg.get_attribute('.lanc.fatura', 'aria-expanded'), "true", "a seta para baixo e o aria dizem que está aberta")
        self.clicar('.lanc.fatura')
        self.assertEqual(self.conta('.fatura-itens'), 0, "tocar de novo fecha")
        self.assertEqual(self.pg.get_attribute('.lanc.fatura', 'aria-expanded'), "false")

    def test_pagar_fatura_confirma_o_total(self):
        self.caixa(lancamentos=[FARM, POSTO])
        self.clicar('button.visto[data-a="fatura-pagar"]')
        self.assertEqual(self.folha(), "Pagar fatura")
        self.assertIn("Banco Azul · Ana · vence em 12/11/2026\nR$ 300,00 em 2 compras", self.folha_texto())
        self.assertEqual((self.pg.input_value("#pf-v"), self.texto("#pf-dif")), ("300,00", ""), "o Total no banco já vem com o do app")
        self.assertEqual(self.textos('.folha-pe .btn'), ["Paguei a fatura"])
        self.assertFalse(any(l["pago"] for l in self.dados()["lancamentos"]), "nada pago antes de confirmar")

    def test_pagar_fatura_marca_todas_as_compras(self):
        self.caixa(lancamentos=[FARM, POSTO, LIVRO])
        self.clicar('button.visto[data-a="fatura-pagar"][data-v="k-ana|2026-11-12"]')
        self.clicar('.folha-pe [data-a="pf-ok"]')
        pagos = {l["id"]: l["pago"] for l in self.dados()["lancamentos"]}
        self.assertEqual(pagos, {"l-farm": True, "l-posto": True, "l-livro": False}, "só as compras daquela fatura")
        self.assertEqual(self.aviso(), "Fatura paga")
        self.assertEqual(self.conta('.lanc.fatura.feito .visto.on'), 1, "a fatura fica verde, com o visto")

    def test_fixo_no_cartao_e_pago_com_a_fatura(self):
        stream = fixo("r-stream", "Streaming", 55.9, 15, "2026-01", conta="k-ana", cartao=True, categoria="c-assinaturas")
        self.caixa(recorrencias=[stream], lancamentos=[FARM])
        self.assertIn("vence 12/11 · 2 compras", self.faturas()[0], "a assinatura de outubro entra na fatura de novembro")
        self.assertIn("− R$ 145,90", self.faturas()[0])
        self.clicar('button.visto[data-a="fatura-pagar"]')
        self.clicar('.folha-pe [data-a="pf-ok"]')
        d = self.dados()
        st = [l for l in d["lancamentos"] if l.get("recorrencia") == "r-stream"]
        self.assertEqual([(l["competencia"], l["data"], l["pago"], l["cartao"], l["valor"]) for l in st], [("2026-10", "2026-10-15", True, True, 55.9)])
        self.assertTrue(self.lanc("l-farm")["pago"])
        self.assertEqual(d["recorrencias"][0]["valor"], 55.9, "o fixo continua igual")

    # ---- 1.200.0 (GE-R42): a fatura conferida com o total do banco
    def total_do_banco(self, v):
        self.pg.fill("#pf-v", v)
        self.pg.dispatch_event("#pf-v", "input")
        self.esperar()

    def test_faltam_na_fatura(self):
        self.caixa(lancamentos=[FARM, POSTO])
        self.clicar('button.visto[data-a="fatura-pagar"]')
        self.total_do_banco("33490")
        self.assertEqual(self.pg.input_value("#pf-v"), "334,90")
        self.assertEqual(self.texto("#pf-dif .ajuda"), "Faltam R$ 34,90 aqui. Ao pagar, essa diferença entra na fatura.")
        self.assertEqual(self.conta(".pf-compras"), 0)
        self.clicar('[data-a="pf-compras"]')
        self.assertEqual(self.pg.input_value("#pf-v"), "334,90", "o que foi digitado continua")
        self.assertEqual(self.textos(".pf-compras .lanc-t b"), ["Farmácia", "Posto"], "pela data da compra")
        self.assertEqual(self.conta(".pf-compras .tag"), 0, "faltando, nenhuma é suspeita")
        self.assertEqual(self.texto('[data-a="pf-compras"]'), "Esconder as compras")
        self.clicar('.folha-pe [data-a="pf-ok"]')
        d = self.dados()
        dif = next(l for l in d["lancamentos"] if l.get("dif_fatura"))
        self.assertEqual({k: dif[k] for k in ("tipo", "descricao", "valor", "categoria", "conta", "cartao", "data", "pago", "fatura")},
                         {"tipo": "despesa", "descricao": "Diferença da fatura", "valor": 34.9, "categoria": "c-outros-gastos", "conta": "k-ana",
                          "cartao": True, "data": "2026-11-02", "pago": True, "fatura": "2026-11-12"})
        self.assertTrue(all(l["pago"] for l in d["lancamentos"]))
        self.assertIn("− R$ 334,90", self.faturas()[0], "a fatura fica com o total do banco")
        # o Desfazer do aviso leva os dois
        self.clicar("#toast button")
        d = self.dados()
        self.assertEqual({l["id"]: l["pago"] for l in d["lancamentos"]}, {"l-farm": False, "l-posto": False})

    def test_sobram_na_fatura_e_mostra_a_que_pode_ser(self):
        dobro = desp("l-dobro", "Farmacia Sol", 90, "2026-10-21", False, conta="k-ana", cartao=True, categoria="c-saude")
        pao = desp("l-pao", "Padaria", 12, "2026-10-19", False, conta="k-ana", cartao=True, categoria="c-mercado")
        self.caixa(lancamentos=[pao, FARM, dobro, POSTO])
        self.clicar('button.visto[data-a="fatura-pagar"]')
        self.total_do_banco("31200")
        self.assertEqual(self.texto("#pf-dif .ajuda"), "Sobram R$ 90,00 aqui. Ao pagar, essa diferença entra na fatura.")
        self.clicar('[data-a="pf-compras"]')
        self.assertEqual(self.textos(".pf-compras .lanc-t b"), ["Farmácia", "Farmacia Sol", "Padaria", "Posto"], "na frente, as que valem o que sobra")
        self.assertEqual(self.textos(".pf-compras .tag"), ["Pode ser esta", "Pode ser esta"])
        self.total_do_banco("40000")
        self.assertEqual(self.texto("#pf-dif .ajuda"), "Sobram R$ 2,00 aqui. Ao pagar, essa diferença entra na fatura.")
        self.assertEqual(self.textos(".pf-compras .lanc-t b")[0], "Farmacia Sol", "a repetida, mesmo com outro valor sobrando")
        self.total_do_banco("40100")
        self.assertIn("Sobra R$ 1,00 aqui.", self.texto("#pf-dif .ajuda"))
        self.clicar('.folha-pe [data-a="pf-ok"]')
        dif = next(l for l in self.dados()["lancamentos"] if l.get("dif_fatura"))
        self.assertEqual((dif["tipo"], dif["valor"], dif["categoria"], dif["cartao"]), ("receita", 1, "c-outros-receb", True), "um estorno: desconta da fatura")
        self.assertIn("− R$ 401,00", self.faturas()[0])

    def test_a_compra_abre_por_cima_e_volta_para_a_fatura(self):
        self.caixa(lancamentos=[FARM, POSTO])
        self.clicar('button.visto[data-a="fatura-pagar"]')
        self.total_do_banco("21000")
        self.clicar('[data-a="pf-compras"]')
        self.clicar('.pf-compras .lanc[data-id="l-farm"]')
        self.assertEqual(self.folha(), "Despesa")
        self.clicar('.folha-cab [data-a="fechar"]')
        self.assertEqual((self.folha(), self.pg.input_value("#pf-v")), ("Pagar fatura", "210,00"), "o total digitado continua")
        self.assertEqual(self.conta(".pf-compras .lanc"), 2, "e a lista aberta")

    def test_total_vazio_e_a_paga_em_outro_aparelho(self):
        self.caixa(lancamentos=[FARM])
        self.clicar('button.visto[data-a="fatura-pagar"]')
        self.total_do_banco("")
        self.assertEqual(self.texto("#pf-dif"), "", "sem número, nada a dizer")
        self.clicar('.folha-pe [data-a="pf-ok"]')
        self.assertEqual(self.aviso(), "Coloque o total que está no banco.")
        self.assertFalse(self.lanc("l-farm")["pago"])
        self.assertEqual(self.js("(() => { try { T.mutPagarFatura(T.S.d, 'k-ana|2027-05-12', 10); return ''; } catch (e) { return e.message; } })()"),
                         "Essa fatura não está mais em aberto.")

    def test_a_diferenca_sem_as_categorias_e_o_dia_dela(self):
        """Sem a Outros (apagada), a diferença fica sem categoria. O dia é o último, até hoje, que cai na fatura."""
        self.caixa(lancamentos=[FARM])
        r = self.js("""(() => { const d = JSON.parse(JSON.stringify(T.S.d)); d.categorias = [];
            T.mutPagarFatura(d, 'k-ana|2026-11-12', 100); return d.lancamentos.find(l => l.dif_fatura); })()""")
        self.assertEqual((r["categoria"], r["valor"], r["data"]), ("", 10, "2026-11-02"))
        self.assertEqual(self.js("T.diaNaFatura(T.contaDe('k-ana'), '2026-10-12')"), "2026-10-04", "a de antes: o dia antes de fechar")
        self.assertEqual(self.js("T.diaNaFatura(T.contaDe('k-ana'), '2027-01-12')"), "2027-01-04", "a que nem abriu")
        self.assertEqual(self.js("T.diaNaFatura(T.contaDe('k-ana'), '2026-10-30')"), "2026-10-30", "um vencimento que o cartão não tem")

    def test_so_estorno_paga_sem_conferir(self):
        self.caixa(lancamentos=[rec("e1", "Estorno", 50, "2026-10-20", False, conta="k-ana", cartao=True)])
        self.clicar('button.visto[data-a="fatura-pagar"]')
        self.assertEqual((self.folha(), self.conta("#pf-v")), ("Pagar fatura", 0))
        self.clicar('.folha-pe [data-a="confirmar"]')
        self.assertTrue(self.lanc("e1")["pago"])


# ---------------------------------------------------------------------------------------------------------------
LISTA = [
    rec("l-sal", "Salário", 5000, "2026-11-01", True, conta="k-verde", categoria="c-salario"),
    rec("l-freela", "Freela", 400, "2026-11-28", False, categoria="c-freelance"),
    desp("l-alug", "Aluguel", 1200, "2026-11-01", True, categoria="c-moradia"),
    desp("l-net", "Internet", 99.9, "2026-11-20", False, categoria="c-contas", conta="k-verde"),
    desp("l-luz", "Luz", 150, "2026-10-30", False, categoria="c-contas"),
    desp("l-merc", "Mercado", 300, "2026-11-02", True, categoria="c-mercado"),
]


class TestListaCaixa(Caixa):
    """A lista do mês: navegar, filtros, números do topo, dias e saldo."""

    def test_mudar_de_mes_e_voltar_para_hoje(self):
        self.caixa(lancamentos=LISTA)
        self.assertEqual(self.texto('.mes-nome'), "Novembro de 2026", "abre no mês de hoje")
        self.mes(1)
        self.assertEqual(self.texto('.mes-nome'), "Dezembro de 2026\nvoltar para hoje")
        self.assertIn("Nada lançado em dezembro.", self.tela())
        self.mes(-2)
        self.assertEqual(self.ids(), ["l-luz"], "outubro")
        self.clicar('.mes-nome')
        self.assertEqual(self.texto('.mes-nome'), "Novembro de 2026")

    def test_numeros_do_topo_batem_com_os_lancamentos(self):
        self.caixa(lancamentos=LISTA)
        b, small = self.resumo()
        self.assertEqual(b, ["R$ 5.000", "R$ 1.500", "R$ 3.500"], "entrou 5.000; saiu 1.200 + 300; sobrou 3.500")
        self.assertEqual(small, ["+ R$ 400 a receber", "+ R$ 100 a pagar", "previsto R$ 3.800"], "a Luz de outubro não conta em novembro")

    def test_filtros_tudo_entradas_saidas_e_a_pagar(self):
        self.caixa(lancamentos=LISTA)
        casos = (("entradas", ["l-sal", "l-freela"]), ("saidas", ["l-alug", "l-merc", "l-net"]), ("pendentes", ["l-luz", "l-net", "l-freela"]),  # a Luz de outubro, atrasada, vem primeiro
                 ("tudo", ["l-sal", "l-alug", "l-merc", "l-net", "l-freela"]))
        for filtro, esperado in casos:
            with self.subTest(filtro=filtro):
                self.clicar(f'[data-a="cx-filtro"][data-v="{filtro}"]')
                self.assertEqual(self.ids(), esperado)

    def test_filtro_escolhido_fica_guardado(self):
        self.caixa(lancamentos=LISTA)
        self.clicar('[data-a="cx-filtro"][data-v="entradas"]')
        self.ir("inicio")
        self.ir("caixa")
        self.assertEqual(self.textos('[data-a="cx-filtro"].on'), ["Entradas"])
        self.assertEqual(self.js("T.store.get('ui', {}).cxFiltro"), "entradas", "guardado para quando o app abrir de novo")

    def test_lista_agrupa_por_dia_com_a_soma_do_dia(self):
        self.caixa(lancamentos=LISTA)
        self.assertEqual(self.pg.locator('.cx-grupo.dia .cx-grupo-t b').all_text_contents(), ["dom, 1 de nov", "Hoje, 2 de nov", "sex, 20 de nov", "sáb, 28 de nov"])
        self.assertEqual(espacos(self.pg.locator('.cx-grupo.dia .cx-grupo-v').all_text_contents()), ["+ R$ 3.800", "− R$ 300", "− R$ 100", "+ R$ 400"])

    def test_saldo_de_hoje_do_fim_do_mes_e_dos_outros_meses(self):
        self.caixa(lancamentos=LISTA)
        self.assertEqual(self.texto('.cx-saldo').split("\n"), ["Saldo em caixa hoje", "R$ 3.500,00", "No fim do mês: R$ 3.650", "Ajustar saldo"],
                         "fim do mês: 3.500 + 400 − 99,90 − 150 (a Luz atrasada)")
        self.mes(-1)
        self.assertEqual(self.texto('.cx-saldo').split("\n"), ["Saldo no fim do mês", "R$ 0,00"], "mês passado: sem Ajustar saldo")
        self.mes(2)
        self.assertEqual(self.texto('.cx-saldo').split("\n"), ["Saldo previsto no fim do mês", "R$ 3.650,10"])


# ---------------------------------------------------------------------------------------------------------------
CATS = [
    desp("c1", "Aluguel", 1200, "2026-11-01", True, categoria="c-moradia"),
    desp("c2", "Feira", 200, "2026-11-01", True, categoria="c-mercado"),
    desp("c3", "Mercado", 100, "2026-11-02", True, categoria="c-mercado"),
    desp("c4", "Posto", 100, "2026-11-06", False, categoria="c-transporte", conta="k-ana", cartao=True),  # fatura de dezembro
    rec("c5", "Salário", 5000, "2026-11-01", True, categoria="c-salario"),
    rec("c6", "Freela", 500, "2026-11-01", True, categoria="c-freelance"),
]


class TestCategorias(Caixa):
    def comps(self, card="#cx-por-categoria"):
        """Cada categoria de um cartão: nome, valor do mês e a porcentagem (com a variação, se houver)."""
        return self.js("[...document.querySelectorAll(a + ' .comp')].map(c => [c.querySelector('.nm b').textContent, "
                       "c.querySelector('.vl').firstChild.textContent, c.querySelector('.vl small').textContent])", card)

    def test_gastos_e_recebimentos_por_categoria(self):
        # 1.156.0 (o dono: "gastos e recebimento deixa visivel sempre, tira essa opção e deixa em cards"): os dois cartões
        self.caixa(ui={"cxModo": "categorias"}, lancamentos=CATS)
        self.assertEqual(self.conta('[data-a="cx-cat-tipo"]'), 0, "sem a escolha Gastos ou Recebimentos")
        self.assertEqual(self.js("[...document.querySelectorAll('#app section.card.cx-sec')].map(s => [s.id, s.querySelector('.rot-t').textContent])"),
                         [["cx-por-categoria", "Gastos por categoria"], ["cx-por-recebimento", "Recebimentos por categoria"]])
        self.assertEqual(self.comps(), [["Moradia", "R$ 1.200", "75,0%"], ["Mercado", "R$ 300", "18,8%"], ["Transporte", "R$ 100", "6,3%"]])
        self.assertIn("2 lançamentos", self.textos('#cx-por-categoria .comp .sub')[1])
        self.assertEqual(espacos(self.pg.locator('#cx-por-categoria .stat-duo b').first.text_content()), "R$ 1.600", "gastos em novembro")
        self.assertEqual(self.comps("#cx-por-recebimento"), [["Salário", "R$ 5.000", "90,9%"], ["Freelance", "R$ 500", "9,1%"]])
        self.assertEqual(self.pg.locator('#cx-por-recebimento .stat-duo span').first.text_content(), "Recebimentos em novembro")
        self.assertEqual(self.conta('#cx-por-recebimento .nota'), 0, "o Pela data da compra só nos gastos")
        # o Abrir tudo e o Fechar tudo dos dois cartões
        dt = '#app .cx-dobrar > .dobrar-tudo'
        self.pg.wait_for_function("() => { const b = document.querySelector('#app .cx-dobrar > .dobrar-tudo'); return b && !b.hidden; }")
        self.clicar(dt)
        self.assertEqual(self.js("[...document.querySelectorAll('#app section.card.cx-sec')].map(s => s.classList.contains('fechada'))"), [True, True])
        self.clicar(dt)
        self.assertEqual(self.js("[...document.querySelectorAll('#app section.card.cx-sec')].map(s => s.classList.contains('fechada'))"), [False, False])

    def test_categorias_contam_pela_data_da_compra(self):
        self.caixa(ui={"cxModo": "categorias"}, lancamentos=[CATS[3]])
        self.assertEqual([c[0] for c in self.comps()], ["Transporte"], "compra de novembro no cartão: novembro, mesmo com a fatura em dezembro")
        self.assertIn("Pela data da compra.", self.tela())
        self.clicar('[data-a="cat-per"][data-v="outro"]')
        self.clicar('#folhas [data-a="cat-mes"][data-v="2026-12"]')
        self.assertIn("Nenhum gasto em dezembro.", self.tela())

    def test_o_periodo_em_botoes_1174(self):
        """1.174.0 (o dono, com o print dos períodos do Fluxo: "na aba caixa nas categorias ter algo assim também, melhor que
        aquele de data, o padrão neste caso deve ser Mês atual"): o período no Filtros, em botões, no lugar do mês do alto."""
        lanc = CATS + [desp("o1", "Mercado", 400, "2026-10-10", True, categoria="c-mercado"),
                       desp("s1", "Mercado", 200, "2026-09-10", True, categoria="c-mercado"),
                       desp("v1", "Mercado", 900, "2025-06-10", True, categoria="c-mercado")]
        self.caixa(ui={"cxModo": "categorias"}, lancamentos=lanc)
        self.assertEqual(self.conta('#app .mes-nav'), 0, "sem o mês do alto")
        self.assertEqual(self.textos('#app [data-a="cat-per"]'), ["Mês atual", "Mês passado", "12 meses", "Outro"], "quatro, como no Fluxo")
        self.assertEqual(self.textos('#app [data-a="cat-per"].on'), ["Mês atual"], "de início, o mês atual")
        self.assertEqual(self.conta('#app [data-a="cat-per"] .ic-s'), 4, "cada botão com o ícone")
        duo = lambda: self.textos('#cx-por-categoria .stat-duo > div')  # noqa: E731
        self.assertEqual(duo()[0].split("\n"), ["Gastos em novembro", "R$ 1.600"])
        self.clicar('#app [data-a="cat-per"][data-v="passado"]')
        self.assertEqual(duo()[0].split("\n"), ["Gastos em outubro", "R$ 400"])
        self.assertIn("Nenhum recebimento em outubro.", self.texto('#cx-por-recebimento'))
        self.clicar('#app [data-a="cat-per"][data-v="12"]')
        self.assertEqual([d.split("\n") for d in duo()], [["Gastos de dez/25 a nov/26", "R$ 2.200"], ["Por mês", "R$ 183"]],
                         "com vários meses, a soma e quanto dá por mês, no lugar da média dos 3 meses antes; o de junho de 2025 fica de fora")
        self.assertEqual(self.comps()[1][:2], ["Mercado", "R$ 900"])
        self.assertIn("4 lançamentos · R$ 75 por mês", self.textos('#cx-por-categoria .comp .sub'))
        self.assertEqual(self.js("T.periodoCat()"), ["2025-12", "2026-11"])
        self.js("(T.S.ui.catPer = 'outro', T.S.ui.catMes = null, T.render(), true)")
        self.assertEqual(self.textos('#app [data-a="cat-per"].on'), ["Mês atual"], "o Outro sem mês é o Mês atual")
        self.clicar('#app [data-a="cat-per"][data-v="12"]')
        self.assertEqual(self.js("JSON.parse(localStorage.getItem('gerencia.ui')).catPer"), "12", "o aparelho lembra")
        # o Outro: um mês escolhido na grade do ano
        self.clicar('#app [data-a="cat-per"][data-v="outro"]')
        self.assertEqual(self.folha(), "Escolher o mês")
        self.clicar('#folhas [data-a="cat-ano"][data-v="-1"]')
        self.clicar('#folhas [data-a="cat-mes"][data-v="2025-06"]')
        self.assertIsNone(self.folha())
        self.assertEqual(self.textos('#app [data-a="cat-per"].on'), ["Junho de 2025"], "o botão diz o mês escolhido")
        self.assertEqual(duo()[0].split("\n"), ["Gastos em junho", "R$ 900"])
        self.clicar('#app [data-a="cat-per"][data-v="outro"]')
        self.assertEqual(self.conta('#folhas .cal-m.on[data-v="2025-06"]'), 1, "a grade abre no ano do mês escolhido, com ele marcado")
        self.js("(T.fecharFolha(true), true)")
        self.clicar('#app [data-a="cat-per"][data-v="mes"]')
        self.assertEqual(self.textos('#app [data-a="cat-per"]')[3], "Outro", "de volta ao nome Outro")

    def test_media_dos_3_meses_antes(self):
        lanc = [desp(f"m{m}", "Mercado", v, f"2026-{m:02d}-10", True, categoria="c-mercado") for m, v in ((8, 300), (9, 600), (10, 900), (11, 300))]
        self.caixa(ui={"cxModo": "categorias"}, lancamentos=lanc)
        self.assertEqual(espacos(self.pg.locator('#app .stat-duo b').all_text_contents()), ["R$ 300", "R$ 600"], "novembro e a média de agosto a outubro")
        self.assertEqual(self.textos('.comp .sub'), ["1 lançamento · média R$ 600"])
        self.assertEqual(self.comps()[0][2], "100,0% · ▼ 50%", "metade da média")

    def test_mais_de_8_categorias_juntam_o_resto_em_outras(self):
        """Com mais de 8, as 7 maiores e «Outras (n)»; sem categoria, em «Sem categoria»; acima da média, ▲."""
        cats = ["c-moradia", "c-mercado", "c-transporte", "c-saude", "c-contas", "c-restaurantes", "c-compras", "c-impostos", "c-educacao"]
        lanc = [desp(f"g{k}", f"Gasto {k}", 1000 - 100 * k, "2026-11-03", True, categoria=c) for k, c in enumerate(cats)]
        lanc.append(desp("g-sem", "Sem nada", 50, "2026-11-03", True))
        lanc.append(desp("g-out", "Aluguel de outubro", 500, "2026-10-03", True, categoria="c-moradia"))
        self.caixa(ui={"cxModo": "categorias"}, lancamentos=lanc)
        comps = self.comps()
        self.assertEqual(len(comps), 8)
        self.assertEqual(comps[-1][:2], ["Outras (3)", "R$ 550"], "Impostos (300), Educação (200) e Sem categoria (50)")
        self.assertEqual(comps[0][2], "18,3% · ▲ 500%", "a moradia de novembro contra a média dos 3 meses (500 / 3)")
        self.clicar('.comp[data-v="_outras"]')
        self.assertEqual(self.texto('.pilha-cap'), "Outras (3) · R$ 550 · 10,1%")
        self.assertIn("Nenhum recebimento em novembro.", self.texto('#cx-por-recebimento'), "o cartão dos recebimentos, vazio")

    def test_lancamento_sem_categoria_fica_em_sem_categoria(self):
        self.caixa(ui={"cxModo": "categorias"}, lancamentos=[desp("s1", "Sem nada", 50, "2026-11-03", True),
                                                             desp("s2", "Presente", 30, "2026-11-03", True, categoria="c-que-saiu")])
        self.assertEqual([c[0] for c in self.comps()], ["Sem categoria", "Sem categoria"], "sem categoria e com uma que foi apagada")

    def test_tocar_numa_categoria_mostra_o_valor(self):
        self.caixa(ui={"cxModo": "categorias"}, lancamentos=CATS)
        self.assertEqual(self.texto('.pilha-cap'), "")
        self.clicar('.comp[data-v="c-mercado"]')
        self.assertEqual(self.texto('.pilha-cap'), "Mercado · R$ 300 · 18,8%")
        self.assertEqual(self.conta('.comp.on[data-v="c-mercado"]'), 1)
        # 1.156.0: cada cartão com a sua parte tocada; tocar num recebimento solta a do gasto
        self.clicar('#cx-por-recebimento .comp[data-v="c-salario"]')
        self.assertEqual(self.texto('#cx-por-recebimento .pilha-cap'), "Salário · R$ 5.000 · 90,9%")
        self.assertEqual(self.texto('#cx-por-categoria .pilha-cap'), "")
        self.clicar('#cx-por-recebimento .comp[data-v="c-salario"]')
        self.assertEqual(self.conta('.comp.on'), 0, "o segundo toque solta")


class TestLimiteDaCategoria1201(Caixa):
    """1.201.0 (GE-R01, "todas as ideias"): o Limite por mês na janela da categoria de gasto; no Caixa › Categorias, quanto dele já foi, com a
    barra do limite; no Agora, uma linha a partir de 90%, fora do número vermelho, e o toque abre a categoria."""

    comps = TestCategorias.comps

    def avisos(self):
        """Os avisos do limite: quanto cada um soma no número, o título e a frase."""
        return self.js("T.avisosLimite().map(x => { const e = document.createElement('div'); e.innerHTML = x.html; return [x.n, e.querySelector('b').textContent, e.querySelector('.op-t span').textContent]; })")

    def limites(self, **por):
        """Põe o limite nas categorias (mercado=800) e pinta de novo."""
        self.js("(T.S.d.categorias.forEach(c => { const v = a[c.id.slice(2)]; if (v) c.limite = v; }), T.render(), true)", por)

    def barra(self, cat):
        return self.js("(e => [e.classList.contains('passou'), e.querySelector('.barra i').style.width])(document.querySelector(`#cx-por-categoria .comp[data-v=\"${a}\"]`))", cat)

    def test_a_linha_diz_quanto_do_limite_ja_foi(self):
        self.caixa(ui={"cxModo": "categorias"}, lancamentos=CATS)
        self.limites(mercado=400, transporte=80, salario=9000)
        self.assertEqual(self.comps(), [["Moradia", "R$ 1.200", "75,0%"], ["Mercado", "R$ 300", "de R$ 400"], ["Transporte", "R$ 100", "de R$ 80 · R$ 20 acima"]],
                         "sem limite, a linha de sempre")
        self.assertEqual([self.barra(k) for k in ("c-moradia", "c-mercado", "c-transporte")], [[False, "100%"], [False, "75%"], [True, "100%"]], "a barra é a do limite")
        self.assertEqual(self.js("['.barra i', '.vl small b'].map((s, i) => getComputedStyle(document.querySelector('.comp.passou ' + s))[i ? 'color' : 'backgroundColor'])"),
                         self.js("(() => { const e = document.createElement('i'); e.style.color = 'var(--danger)'; document.body.append(e); const c = getComputedStyle(e).color; e.remove(); return [c, c]; })()"))
        self.assertEqual(self.comps("#cx-por-recebimento")[0], ["Salário", "R$ 5.000", "90,9%"], "recebimento não tem limite")
        self.limites(transporte=99.6)
        self.assertEqual(self.comps()[2][2], "de R$ 100 · R$ 0,40 acima", "menos de um real, com os centavos")
        self.clicar('#app [data-a="cat-per"][data-v="12"]')
        self.assertEqual(self.comps()[1][2], "18,8%", "com 12 meses, a linha é a de sempre: o limite é por mês")
        self.assertEqual(self.conta('.comp.passou'), 0)

    def test_a_que_tem_limite_nunca_vai_para_outras(self):
        cats = ["c-moradia", "c-mercado", "c-transporte", "c-saude", "c-contas", "c-restaurantes", "c-compras", "c-impostos", "c-educacao", "c-pets"]
        self.caixa(ui={"cxModo": "categorias"}, lancamentos=[desp(f"g{k}", f"Gasto {k}", 1000 - 90 * k, "2026-11-03", True, categoria=c) for k, c in enumerate(cats)])
        self.assertEqual([c[0] for c in self.comps()][-1], "Outras (3)")
        self.limites(educacao=400)
        self.assertEqual([c[0] for c in self.comps()][-2:], ["Educação", "Outras (2)"])
        self.limites(pets=400)
        self.assertEqual([c[0] for c in self.comps()][-3:], ["Impostos e taxas", "Educação", "Pets"], "sobrou uma só: fica com o nome dela")

    def test_o_limite_na_janela(self):
        self.caixa()
        self.js("(T.abrirCategoria('c-mercado'), true)")
        campo = '.folha [data-fc="limite"]'
        self.assertEqual(self.pg.locator(campo).input_value(), "")
        self.assertIn("O Agora avisa quando os gastos do mês chegam a 90%.", self.folha_texto())
        self.pg.fill(campo, "1.250,50")
        self.clicar('.folha [data-a="cat-salvar"]')
        lim = lambda i: self.js("(T.S.d.categorias.find(c => c.id === a) || {}).limite", i)  # noqa: E731
        self.assertEqual(lim("c-mercado"), 1250.5)
        self.js("(T.abrirCategoria('c-mercado'), true)")
        self.assertEqual(self.pg.locator(campo).input_value(), "1.250,50", "com os centavos")
        self.pg.fill(campo, "800")
        self.clicar('.folha [data-a="cat-salvar"]')
        self.js("(T.abrirCategoria('c-mercado'), true)")
        self.assertEqual((lim("c-mercado"), self.pg.locator(campo).input_value()), (800, "800"))
        self.pg.fill(campo, "")
        self.clicar('.folha [data-a="cat-salvar"]')
        self.assertIsNone(lim("c-mercado"), "vazio tira o limite")
        # a de recebimento não tem o campo, e a nova guarda o limite junto
        self.js("(T.abrirCategoria('c-freelance'), true)")
        self.assertEqual(self.conta(campo), 0)
        self.js("(T.fecharFolha(true), T.abrirCategoria(null, 'despesa'), true)")
        self.pg.fill('#cat-nome', "Passeios")
        self.pg.fill(campo, "300")
        self.clicar('.folha [data-a="cat-salvar"]')
        self.assertEqual(self.js("(c => [c.nome, c.limite])(T.S.d.categorias[T.S.d.categorias.length - 1])"), ["Passeios", 300])

    def test_no_agora_a_partir_de_90_por_cento(self):
        quantos = "[T.numeroAgora(), document.querySelectorAll('.card.avisos .op').length]"
        self.caixa(lancamentos=CATS)
        self.js("(T.irPara('inicio'), true)")
        antes = self.js(quantos)
        self.limites(mercado=334, moradia=1200, transporte=80, salario=100)
        self.assertEqual(self.avisos(), [
            [0, "Transporte passou do limite", "R$ 100 de R$ 80 neste mês"], [0, "Moradia chegou ao limite", "R$ 1.200 de R$ 1.200 neste mês"]], "300 de 334 é 89,8%")
        self.assertEqual(self.js(quantos), [antes[0], antes[1] + 2], "fora do número vermelho")
        self.limites(mercado=333)
        self.assertEqual(self.avisos()[2], [0, "Mercado perto do limite", "R$ 300 de R$ 333 neste mês"])
        self.assertEqual(self.js("T.limitesDoMes().map(x => [x.c.id, x.v, x.lim])"),
                         [[x["id"], x["gasto"], x["limite"]] for x in calc.limites_do_mes(self.js("T.S.d"), date(2026, 11, 2)) if x["perto"]], "a conta do servidor")
        # o toque abre a categoria no Caixa, com o cartão aberto
        self.js("(T.fechadas().add('cx-por-categoria'), true)")
        self.clicar('[data-a="cat-limite"][data-v="c-mercado"]')
        self.assertEqual(self.js("[T.S.ui.tab, T.S.ui.cxModo]"), ["caixa", "categorias"])
        self.assertEqual(self.conta('#cx-por-categoria:not(.fechada) .comp.on[data-v="c-mercado"]'), 1)
        self.assertEqual(self.texto('#cx-por-categoria .pilha-cap'), "Mercado · R$ 300 · 18,8%")

    def test_o_mes_e_o_do_caixa(self):
        """Com O mês fecha no dia 10, 2 de novembro é outubro."""
        self.caixa(ui={"cxModo": "categorias"}, ajustes={"mes_fecha": "dia", "mes_dia": 10}, lancamentos=[
            desp("a", "Feira", 95, "2026-10-20", True, categoria="c-mercado"), desp("b", "Feira", 500, "2026-10-05", True, categoria="c-mercado")])
        self.limites(mercado=100)
        self.assertEqual(self.comps(), [["Mercado", "R$ 95", "de R$ 100"]])
        self.assertEqual(self.avisos(), [[0, "Mercado perto do limite", "R$ 95 de R$ 100 neste mês"]])
        self.assertEqual(self.js("T.limitesDoMes().map(x => x.v)"), [x["gasto"] for x in calc.limites_do_mes(self.js("T.S.d"), date(2026, 11, 2))])


# ---------------------------------------------------------------------------------------------------------------
class TestFluxo(Caixa):
    """Fluxo: períodos prontos e Outro (com a validação), a tabela por mês e Prever o dia a dia."""

    def meses_da_tabela(self):
        return [t.strip() for t in self.pg.locator('.tabela tbody tr td:first-child').all_text_contents()]

    def fluxo(self, lancamentos, prever=True):
        self.caixa(ui={"cxModo": "fluxo"}, ajustes={"corrigir": True, "prever_dia": prever}, lancamentos=lancamentos)

    def test_1_156_periodo_dentro_do_filtros(self):
        # o dono, com o print dos períodos do Fluxo: "isso deve estar dentro de 'filtros' no mesmo padrão dos outros lugares"
        self.fluxo([desp("f1", "Feira", 100, "2026-11-01", True)])
        self.assertEqual(self.textos('#app .card.alto-lista.per-card .filtros-corpo .chips.c4 .chip'), ["Último ano", "Meio a meio", "Próximo ano", "Outro"],
                         "os períodos dentro do Filtros, no cartão do alto")
        self.assertEqual(self.texto('#filtros-fluxo'), "Filtros")
        self.clicar('[data-a="cx-periodo"][data-v="futuro"]')
        self.clicar('#filtros-fluxo')
        self.assertEqual(self.conta('#app .per-card .chips'), 0, "fechado, sem os botões")
        self.assertEqual(self.texto('#filtros-fluxo .agrupar-val'), "· Próximo ano", "fechado, o período escolhido ao lado")
        self.clicar('#filtros-fluxo')
        self.assertEqual(self.textos('[data-a="cx-periodo"].on'), ["Próximo ano"])

    def outro(self, atras, frente):
        self.clicar('[data-a="cx-periodo"][data-v="outro"]')
        self.pg.fill('#per-atras', atras)
        self.pg.fill('#per-frente', frente)
        self.clicar('.folha-pe [data-a="cx-per-ok"]')

    def test_periodos_prontos(self):
        self.fluxo([rec("l1", "Salário", 5000, "2026-11-01", True)])
        casos = (("meio", "Meio a meio", "jun/26", "mai/27 *"), ("passado", "Último ano", "dez/25", "nov/26"), ("futuro", "Próximo ano", "nov/26", "out/27 *"))
        for k, rotulo, primeiro, ultimo in casos:
            with self.subTest(periodo=rotulo):
                self.clicar(f'[data-a="cx-periodo"][data-v="{k}"]')
                self.assertEqual(self.textos('[data-a="cx-periodo"].on'), [rotulo])
                m = self.meses_da_tabela()
                self.assertEqual((len(m), m[0], m[-1]), (12, primeiro, ultimo), "12 meses; * nos previstos")
                self.assertEqual(self.conta('#ch-fluxo .pt-net'), 12, "um ponto por mês no gráfico")

    def test_outro_com_atalho(self):
        self.fluxo([rec("l1", "Salário", 5000, "2026-11-01", True)])
        self.clicar('[data-a="cx-periodo"][data-v="outro"]')
        self.assertEqual(self.folha(), "Período do fluxo")
        self.assertEqual(self.textos('.folha [data-a="cx-per-pre"]'), ["24 meses atrás", "24 meses à frente", "36 meses atrás", "36 meses à frente", "12 + 12 meses", "24 + 12 meses"])
        self.clicar('.folha [data-a="cx-per-pre"][data-v="24,0"]')
        self.assertIsNone(self.folha())
        self.assertEqual(self.textos('[data-a="cx-periodo"].on'), ["24 meses atrás"], "o botão mostra o período escolhido")
        m = self.meses_da_tabela()
        self.assertEqual((len(m), m[0], m[-1]), (24, "dez/24", "nov/26"), "para trás conta o mês atual")

    def test_outro_com_meses_digitados(self):
        self.fluxo([rec("l1", "Salário", 5000, "2026-11-01", True)])
        self.outro("12", "12")
        self.assertIsNone(self.folha())
        self.assertEqual(self.textos('[data-a="cx-periodo"].on'), ["12 + 12 meses"])
        m = self.meses_da_tabela()
        self.assertEqual((len(m), m[0], m[-1]), (24, "dez/25", "nov/27 *"))

    def test_outro_com_periodo_invalido_avisa_e_nao_muda(self):
        self.fluxo([rec("l1", "Salário", 5000, "2026-11-01", True)])
        self.clicar('[data-a="cx-periodo"][data-v="outro"]')
        # 1.186.0: os campos são de texto e o que não é dígito sai ao digitar: «-1» e «x» viram «1» e nada (1 mês só)
        casos = (("0", "1", "Escolha pelo menos 2 meses."), ("61", "0", "Até 60 meses de cada lado."), ("-1", "x", "Escolha pelo menos 2 meses."))
        for atras, frente, msg in casos:
            with self.subTest(atras=atras, frente=frente):
                self.pg.fill('#per-atras', atras)
                self.pg.fill('#per-frente', frente)
                self.clicar('.folha-pe [data-a="cx-per-ok"]')
                self.assertEqual(self.aviso(), msg)
                self.assertEqual(self.folha(), "Período do fluxo", "a janela continua aberta para corrigir")
        self.clicar('.folha-cab [data-a="fechar"]')
        self.assertEqual(self.textos('[data-a="cx-periodo"].on'), ["Meio a meio"], "o período continua o de antes")
        self.assertEqual(len(self.meses_da_tabela()), 12)

    def test_tabela_do_fluxo_bate_com_o_mes(self):
        self.fluxo([rec("l1", "Salário", 5000, "2026-11-01", True), desp("l2", "Aluguel", 1200, "2026-11-01", True),
                    desp("l3", "Internet", 99.9, "2026-11-20", False)], prever=False)
        nov = self.js("[...document.querySelectorAll('.tabela tbody tr')].map(r => [...r.cells].map(c => c.textContent)).find(r => r[0] === 'nov/26')")
        self.assertEqual(nov, ["nov/26", "R$ 5.000", "R$ 1.300", "R$ 3.700", "R$ 3.700"],
                         "entrou 5.000; saiu 1.200 + 99,90 (a pagar conta); sobrou e saldo 3.700")

    def test_media_do_que_sobrou_comeca_no_primeiro_mes_com_lancamentos(self):
        self.fluxo([rec("l1", "Freela", 1000, "2026-10-05", True), rec("l2", "Salário", 2000, "2026-11-01", True),
                    desp("l3", "Aluguel", 500, "2026-11-01", True)], prever=False)
        self.clicar('[data-a="cx-periodo"][data-v="passado"]')
        self.assertEqual(self.texto('#app .stat-duo').split("\n")[:3], ["Sobrou por mês, em média", "R$ 1.250", "out/26 a nov/26"],
                         "(1.000 + 1.500) / 2: os meses antes de outubro, vazios, não puxam a média")

    def test_prever_dia_a_dia_pode_ser_desligado(self):
        self.fluxo([desp(f"m{m}", "Mercado", v, f"2026-{m:02d}-10", True, categoria="c-mercado") for m, v in ((8, 300), (9, 600), (10, 900))])
        self.assertIn("Média dos gastos que não são fixos nem parcelas: R$ 600 por mês.", self.tela())
        self.assertIn("Dia a dia (média)", self.texto('#app .leg'))
        self.clicar('[data-a="ajuste"][data-k="prever_dia"]')
        self.assertIs(self.dados()["ajustes"]["prever_dia"], False, "vale para todos os aparelhos")
        self.assertNotIn("Dia a dia (média)", self.texto('#app .leg'))
        self.assertIn("fixos, parcelas e faturas já lançados", self.texto('#app .stat-duo'))


# ---------------------------------------------------------------------------------------------------------------
class TestAvisos(Caixa):
    """Os avisos do caixa no Início: atrasadas, as que vencem em até 5 dias e o caminho até elas."""

    def inicio(self, **dados):
        self.abrir(base(bancos=BANCOS, **dados), ui={"descAberto": None})

    def avisos(self):
        return self.textos('#app .op[data-a="cx-ir"]')

    def test_conta_atrasada_aparece_nos_avisos(self):
        self.inicio(lancamentos=[desp("l-luz", "Luz", 150, "2026-10-30", False), desp("l-merc", "Mercado", 80, "2026-10-29", True)])
        av = self.avisos()
        self.assertEqual(len(av), 1)
        self.assertIn("Uma conta atrasada\nLuz", av[0])
        self.assertIn("R$ 150", av[0])

    def test_conta_que_vence_em_ate_5_dias_aparece_nos_avisos(self):
        self.inicio(lancamentos=[desp("l-net", "Internet", 99.9, "2026-11-06", False), desp("l-agua", "Água", 80, "2026-11-08", False)])
        av = self.avisos()
        self.assertEqual(len(av), 1)
        self.assertIn("Vence nos próximos 5 dias\nInternet", av[0])
        self.assertIn("R$ 100", av[0])
        self.assertNotIn("Água", av[0], "a de daqui a 6 dias fica de fora")

    def test_fatura_atrasada_aparece_pelo_nome_da_fatura(self):
        self.inicio(lancamentos=[desp("l1", "Farmácia", 90, "2026-09-20", False, conta="k-ana", cartao=True),
                                 desp("l2", "Posto", 60, "2026-09-25", False, conta="k-ana", cartao=True)])
        av = self.avisos()
        self.assertEqual(len(av), 1)
        self.assertIn("Uma conta atrasada\nFatura Banco Azul · Ana", av[0], "uma fatura, não duas compras")
        self.assertIn("R$ 150", av[0])
        self.ir("caixa")
        self.mes(-1)
        self.assertIn("Atrasada", self.faturas()[0], "a fatura de 12/10 está atrasada")

    def test_aporte_atrasado_aparece_nos_avisos(self):
        self.inicio(recorrencias=[fixo("r-ap", "Aporte", 800, 1, "2026-11", aporte=True, categoria="c-investimentos")])
        av = self.avisos()
        self.assertEqual(len(av), 1)
        self.assertIn("Uma conta atrasada\nAporte", av[0], "o aporte é um compromisso, como as contas")

    def test_tocar_no_aviso_abre_o_caixa_em_a_pagar_e_receber(self):
        self.inicio(lancamentos=[desp("l-net", "Internet", 99.9, "2026-11-01", False), desp("l-merc", "Mercado", 80, "2026-11-01", True)])
        self.clicar('#app .op[data-a="cx-ir"]')
        self.assertEqual(self.js("T.S.ui.tab"), "caixa")
        self.assertEqual(self.textos('[data-a="cx-filtro"].on'), ["A pagar e receber"])
        self.assertEqual(self.ids(), ["l-net"])

    def test_1_56_1_os_indices_so_quando_pedem_uma_acao(self):
        # os índices não são um aviso: ficam em Mais › Invest; sem nada a fazer, nenhum cartão de Avisos
        self.inicio(investimentos=[{"id": "cdb-azul", "nome": "CDB Azul", "banco": "b-azul", "valor": 1000, "indexador": "parado", "tipo": "cdb", "data_valor": "2026-11-01", "titular": "meu"}])
        indices = lambda **x: self.js("(Object.assign(T.S.d.indices, a), T.render(), true)", x)
        indices(fonte="bcb", auto=True, atualizado_em="2026-11-02T09:00:00-03:00", erro=None)
        self.assertEqual(self.conta('#app .op[data-ancora="indices"]'), 0, "índices em dia: fora dos Avisos")
        self.assertNotIn("Avisos", self.textos("#app .rot-t"), "nada a fazer: sem o cartão")
        indices(atualizado_em="2026-10-31T09:00:00-03:00")
        self.assertEqual(self.conta('#app .op[data-ancora="indices"]'), 0, "há 2 dias: ainda em dia")
        # do Banco Central, mas parados há mais de 3 dias: aí sim, para conferir
        indices(atualizado_em="2026-10-28T09:00:00-03:00", erro="Sem resposta do Banco Central")
        self.assertEqual(self.textos('#app .op[data-ancora="indices"]'), ["Índices sem atualizar\nO Banco Central não responde desde 28/10"])
        self.assertIn("Avisos", self.textos("#app .rot-t"))
        self.clicar('#app .op[data-ancora="indices"]')
        self.assertEqual(self.js("T.S.ui.maisTela"), "invest", "toca e abre Mais › Invest, nos índices")
        self.inicio(investimentos=[{"id": "cdb-azul", "nome": "CDB Azul", "banco": "b-azul", "valor": 1000, "indexador": "parado", "tipo": "cdb", "data_valor": "2026-11-01", "titular": "meu"}])
        indices(fonte="manual", atualizado_em="2026-09-01T09:00:00-03:00", erro=None)
        self.assertEqual(self.conta('#app .op[data-ancora="indices"]'), 0, "digitados à mão: nunca")

    # (era bug até a 1.24.0: o aviso abria o mês de hoje, sem a conta atrasada do mês passado)
    def test_tocar_no_aviso_mostra_a_conta_atrasada_do_mes_passado(self):
        self.inicio(lancamentos=[desp("l-luz", "Luz", 150, "2026-10-30", False)])
        self.clicar('#app .op[data-a="cx-ir"]')
        self.assertIn("l-luz", self.ids(), "a conta do aviso aparece no caixa")


# ---------------------------------------------------------------------------------------------------------------
class TestContas1192(Caixa):
    """1.192.0 (a revisão final das contas): os centavos das parcelas, o estorno no cartão, o que é pago antes de vencer, a fatura do
    que já foi pago e o cartão que fecha no fim do mês, na tela; e a mesma conta nos dois lados (o app.js e o calc.py)."""

    def bancos(self, fecha=31, vence=10):
        b = [dict(x, contas=[dict(c) for c in x["contas"]]) for x in BANCOS]
        b[0]["contas"][0].update(fechamento=fecha, vencimento=vence)
        return b

    def saldo(self):
        return round(self.js("T.saldoCaixa()"), 2)

    # ---- GE-F02
    def test_a_parcela_em_centavos_inteiros(self):
        for total, vezes, cada in ((64.35, 3, 21.45), (1100.10, 6, 183.35), (100, 3, 33.33), (0.29, 2, 0.14), (1.15, 5, 0.23), (4.35, 1, 4.35)):
            with self.subTest(total=total, vezes=vezes):
                self.assertEqual(self.js("T.parcelaDe(a[0], a[1])", [total, vezes]), cada)
        self.caixa()
        self.nova()
        self.digitar('#lf-valor', '6435')
        self.preencher('#lf-desc', 'Livros')
        self.repetir("parcelado")
        self.digitar('.folha [data-lf="vezes"]', '3')
        self.redesenhar()
        self.assertIn("3x de R$ 21,45", self.folha_texto())
        self.salvar()
        self.assertEqual([l["valor"] for l in self.lancs()], [21.45, 21.45, 21.45])

    # ---- GE-F06
    def test_o_estorno_na_fatura(self):
        self.caixa(lancamentos=[desp("c1", "Tênis", 500, "2026-11-03", conta="k-ana", cartao=True)])
        self.nova("receita")
        self.clicar('.folha [data-a="lf-conta"][data-v="k-verde"]')
        self.assertEqual(self.conta('.folha .lf-cartao-campo'), 0, "a conta sem cartão não pergunta")
        self.clicar('.folha [data-a="lf-conta"][data-v="k-ana"]')
        self.assertEqual(self.textos('.folha .lf-cartao-campo button'), ["Entrou na conta", "Estorno na fatura"])
        self.assertEqual(self.marcados('[data-a="lf-cartao"]'), ["Entrou na conta"], "um recebimento comum, como sempre")
        self.clicar('.folha [data-a="lf-cartao"][data-v="1"]')
        self.assertEqual(self.texto('.folha .lf-cartao-campo .ajuda'), "Desconta da fatura que vence em 12/11/2026 (fecha dia 5, vence dia 12).")
        self.assertEqual(self.texto('.folha #lf-data-l'), "Data do estorno")
        self.assertEqual(self.situacao(), "A descontar", "como a compra: até a fatura")
        self.digitar('#lf-valor', '20000')
        self.salvar()
        e = next(l for l in self.dados()["lancamentos"] if l["tipo"] == "receita")
        self.assertEqual((e["descricao"], e["conta"], e["cartao"], e["pago"], e["valor"]), ("Estorno", "k-ana", True, False, 200))
        fat = self.faturas()
        self.assertEqual(len(fat), 1)
        self.assertIn("Ana · vence 12/11 · 1 compra e 1 estorno", fat[0])
        self.assertIn("− R$ 300,00", fat[0])
        self.assertEqual(self.ids(), [], "o estorno fica dentro da fatura")
        self.assertEqual(self.resumo()[0][:2], ["R$ 0", "R$ 0"], "nada entrou e nada saiu")
        self.assertEqual(self.js("(r => [r.aEntrar, r.aSair])(T.resumoMes('2026-11'))"), [0, 300])
        # pagar a fatura: sai o que sobrou dela
        self.clicar('button.visto[data-a="fatura-pagar"]')
        self.assertIn("R$ 300,00 em 1 compra e 1 estorno", self.folha_texto())

    def test_o_estorno_maior_que_as_compras(self):
        self.caixa(lancamentos=[desp("c1", "Tênis", 100, "2026-11-03", conta="k-ana", cartao=True), rec("e1", "Estorno", 250, "2026-11-04", conta="k-ana", cartao=True)])
        self.assertIn("+ R$ 150,00", self.faturas()[0], "um crédito")
        self.assertEqual(self.js("(r => [r.aEntrar, r.aSair])(T.resumoMes('2026-11'))"), [150, 0])
        self.assertEqual(self.js("T.avisosCaixa(T.hoje()).length"), 0, "não é conta a pagar")

    def test_o_estorno_ao_editar_e_no_recebimento_fixo(self):
        self.caixa(lancamentos=[rec("e1", "Estorno", 50, "2026-11-04", conta="k-ana", cartao=True), rec("p1", "Pix", 80, "2026-11-01", True, conta="k-ana")],
                   recorrencias=[fixo("r-alu", "Aluguel do quarto", 900, 5, "2026-01", tipo="receita", conta="k-ana")])
        self.clicar('.lanc.fatura')
        self.clicar('.lanc[data-id="e1"]')
        self.assertEqual(self.marcados('[data-a="lf-cartao"]'), ["Estorno na fatura"])
        self.clicar('.folha [data-a="lf-cartao"][data-v=""]')
        self.assertEqual(self.situacao(), "A receber")
        self.salvar()
        self.assertFalse(self.lanc("e1")["cartao"], "virou um recebimento na conta")
        self.clicar('.lanc[data-id="v:r-alu:2026-11"]')
        self.assertEqual(self.conta('.folha .lf-cartao-campo'), 0, "o recebimento de todo mês entra na conta")

    # ---- GE-F07
    def test_pago_antes_de_vencer_sai_do_saldo_na_hora(self):
        self.caixa(lancamentos=[rec("s", "Salário", 3000, "2026-11-01", True), desp("bol", "Boleto", 900, "2026-11-20"),
                                desp("c1", "Tênis", 500, "2026-11-10", conta="k-ana", cartao=True)])
        self.assertEqual(self.saldo(), 3000)
        self.clicar('button.visto[data-id="bol"]')
        self.clicar('.folha-pe [data-a="pg-ok"]')
        self.assertEqual((self.saldo(), self.lanc("bol")["pago_em"]), (2100, "2026-11-02"))
        self.mes(1)
        self.clicar('button.visto[data-a="fatura-pagar"]')
        self.clicar('.folha-pe [data-a="pf-ok"]')
        c1 = self.lanc("c1")
        self.assertEqual((self.saldo(), c1["pago_em"], c1["fatura"]), (1600, "2026-11-02", "2026-12-12"))
        self.assertEqual(self.js("[T.saldoCaixa('2026-11-20'), T.saldoCaixa('2026-12-12'), T.saldoCaixa('2027-01-31')]"), [1600, 1600, 1600], "não sai de novo no vencimento")
        self.assertIn("vence 12/12", self.faturas()[0], "a fatura continua no mês dela")
        self.mes(-1)
        self.clicar('.lanc[data-id="bol"]')  # tocou sem querer: volta para a pagar
        self.clicar('.folha [data-a="lf-pago"][data-v=""]')
        self.salvar()
        self.assertEqual((self.saldo(), "pago_em" in self.lanc("bol")), (2500, False))

    # ---- GE-F11
    def test_mudar_o_fecha_dia_nao_muda_o_que_ja_foi_pago(self):
        self.caixa(lancamentos=[rec("s", "Salário", 3000, "2026-10-01", True), desp("c1", "Tênis", 500, "2026-10-03", True, conta="k-ana", cartao=True),
                                             desp("c2", "Livro", 70, "2026-11-04", conta="k-ana", cartao=True)])
        self.assertEqual((self.saldo(), self.lanc("c1")["fatura"]), (2500, "2026-10-12"))
        d = self.dados()
        d["bancos"][0]["contas"][0]["fechamento"] = 2
        self.js("T.persistir(n => { n.bancos = a; })", d["bancos"])
        self.esperar()
        self.assertEqual(self.saldo(), 2500, "o que foi pago não muda")
        self.assertEqual(self.js("T.S.d.lancamentos.map(l => T.dataCaixa(l))"), ["2026-10-01", "2026-10-12", "2026-12-12"], "o que falta pagar segue o dia novo")

    def test_a_frase_do_fecha_dia_so_no_banco_que_ja_existe(self):
        self.caixa()
        ajudas = lambda: [t for t in self.textos('.folha .ajuda') if "Mudar o dia" in t]  # noqa: E731
        self.js("(T.abrirBanco('b-azul'), T.FB.contas.forEach(c => { c._aba = 'cartoes'; }), T.pintarFolha(), true)")
        self.esperar()
        self.assertEqual(ajudas(), ["Mudar o dia vale para as compras em aberto. As já pagas ficam na fatura delas."] * 2, "uma em cada cartão")
        self.js("(T.fecharFolha(true), T.abrirBanco('', 'Banco Mar'), T.FB.contas.forEach(c => { c._aba = 'cartoes'; c.cartao = true; }), T.pintarFolha(), true)")
        self.esperar()
        self.assertEqual((self.conta('.folha [data-fbc="fechamento"]'), ajudas()), (1, []), "no banco novo, nada foi pago")

    # ---- GE-F01 e o espelho dos dois lados
    def test_a_mesma_fatura_nos_dois_lados(self):
        lanc = []
        for n, (dia, vezes) in enumerate((("2026-10-31", 14), ("2026-11-30", 14), ("2026-11-29", 5), ("2027-01-30", 14), ("2027-02-28", 14), ("2026-12-31", 14), ("2028-02-29", 3))):
            a, m, dd = (int(x) for x in dia.split("-"))
            lanc += [desp(f"p{n}-{k}", "Compra", 10, calc._data_mes(a, m + k, dd).isoformat(), conta="k-ana", cartao=True, grupo=f"g{n}", parcela=f"{k + 1}/{vezes}")
                     for k in range(vezes)]
        for n, dia in enumerate(("2026-10-30", "2026-10-31", "2026-11-29", "2026-11-30", "2026-12-30", "2026-12-31", "2027-02-27", "2027-02-28", "2028-02-28", "2028-02-29")):
            lanc += [desp(f"a{n}", "Avulsa", 10, dia, conta="k-ana", cartao=True), rec(f"e{n}", "Estorno", 5, dia, conta="k-ana", cartao=True),
                     desp(f"q{n}", "Paga", 10, dia, True, conta="k-ana", cartao=True, fatura="2026-12-10")]
        lanc[3]["data"] = "2027-01-09"  # mudou à mão
        del lanc[14:16]  # as primeiras parcelas não estão aqui (lidas de uma fatura pela metade)
        for fecha, vence in ((31, 10), (30, 10), (29, 5), (28, 28), (5, 12), (1, 31)):
            with self.subTest(fecha=fecha, vence=vence):
                d = base(bancos=self.bancos(fecha, vence), lancamentos=lanc)
                self.usar(d)
                m = calc.mapa_contas(d)
                self.assertEqual(self.js("Object.fromEntries(T.S.d.lancamentos.map(l => [l.id, T.dataCaixa(l)]))"),
                                 {l["id"]: calc.data_caixa(l, m, d).isoformat() for l in lanc})

    def test_as_mesmas_somas_nos_dois_lados(self):
        """O saldo e o mês com o estorno, o pago antes de vencer e o salário recebido antes, na tela e no servidor."""
        lanc = [rec("s", "Salário", 5000, "2026-11-28", True, pago_em="2026-11-02", categoria="c-salario", descontos=[INSS]),
                desp("bol", "Boleto", 900, "2026-11-20", True, pago_em="2026-11-02"), desp("luz", "Luz", 130, "2026-11-25"),
                desp("c1", "Tênis", 500, "2026-11-03", conta="k-ana", cartao=True), rec("e1", "Estorno", 200, "2026-11-04", conta="k-ana", cartao=True),
                desp("c2", "Livro", 40, "2026-10-20", True, conta="k-ana", cartao=True, fatura="2026-11-12", pago_em="2026-11-01"),
                rec("e2", "Estorno", 90, "2026-10-21", True, conta="k-ana", cartao=True, fatura="2026-11-12")]
        d = base(bancos=self.bancos(5, 12), lancamentos=lanc)
        self.usar(d)
        hoje = calc.parse_data("2026-11-02")
        c = calc.caixa(d, hoje)
        r = self.js("Object.assign({ saldo: T.saldoCaixa() }, T.resumoMes('2026-11'))")
        self.assertEqual([round(r[k], 2) for k in ("saldo", "entrou", "saiu", "aEntrar", "aSair")],
                         [c[k] for k in ("saldo", "entrou_mes", "saiu_mes", "a_receber_mes", "a_pagar_mes")])
        self.assertEqual((c["saldo"], c["saiu_mes"], c["a_pagar_mes"]), (5000 - 550 - 900 - 40, 550 + 900 + 40 - 90, 130 + 500 - 200))



if __name__ == "__main__":
    unittest.main()


# ---------------------------------------------------------------------------------------------------------------
MERC = desp("l-merc", "Mercado do bairro", 80, "2026-11-01", True, conta="k-verde", categoria="c-mercado")
FREELA = rec("l-free", "Freela", 700, "2026-11-03", False, conta="k-verde", categoria="c-salario")


class TestSelecionar(Caixa):
    """1.86.0: Caixa › Lançamentos › Selecionar (como no InventarIA, no ResolvIA e no MemorIA)."""

    def comecar(self):
        self.clicar('[data-a="lsel-comecar"]')

    def test_alterar_a_categoria_e_a_situacao_de_varios_com_desfazer(self):
        self.caixa(lancamentos=[PADARIA, MERC, NET, FREELA], recorrencias=[LUZ])
        self.assertEqual(self.texto('.lsum'), "5 lançamentos\nSelecionar", "com o fixo do mês")
        self.comecar()
        self.assertEqual(self.texto('.lsum .sel-n'), "Selecionar")
        self.assertEqual(self.conta('.selbar [disabled]'), 2, "Apagar e Alterar só com algum marcado")
        # 1.124.0 (o dono: "o check de seleção de cada linha fique em um lugar só na esquerda"): a marca é o primeiro da linha
        self.assertTrue(self.pg.evaluate("""() => {
            const r = document.querySelector('.lanc[data-id="l1"]');
            const m = r.querySelector('.lmarca'), i = r.querySelector('.ini');
            return r.firstElementChild === m && m.getBoundingClientRect().left < i.getBoundingClientRect().left;
        }"""), "a marca na ponta esquerda, antes da inicial")
        self.clicar('.lanc[data-id="l1"]')
        self.assertIsNone(self.folha(), "selecionando, o toque marca (não abre)")
        self.assertEqual(self.conta('.lanc.fora[data-id="l-free"]'), 1, "uma seleção é de um tipo só")
        self.clicar('.lanc[data-id="v:r-luz:2026-11"]')
        self.clicar('.lanc[data-id="l-net"]')
        self.assertEqual(self.texto('.lsum .sel-n'), "3 selecionados")
        self.assertIn("R$ 262,40", self.texto('.lsum'), "a soma dos marcados")
        self.clicar('[data-a="lsel-alterar"]')
        self.assertEqual(self.folha(), "Alterar 3 lançamentos")
        self.assertEqual(self.marcados('[data-a="lt-set"]'), ["Manter", "Manter"], "tudo começa em Manter")
        # 1.173.2 (o dono: «nao temos algum padrão que todos os botões tem que ter icones?»): cada escolha com o ícone (as
        # categorias, com a bolinha da cor)
        self.assertEqual(self.js("[...document.querySelectorAll('.folha [data-a=\"lt-set\"]')].filter(b => !b.querySelector('svg, .bol')).map(b => b.textContent)"), [])
        self.assertEqual(self.conta('.folha [data-k="cat"][data-v="c-salario"]'), 0, "só as categorias de despesa")
        self.clicar('.folha [data-a="lt-set"][data-k="cat"][data-v="c-contas"]')
        self.clicar('.folha [data-a="lt-set"][data-k="sit"][data-v="pago"]')
        self.clicar('.folha [data-a="lt-ok"]')
        self.assertEqual(self.aviso(), "3 lançamentos alterados")
        ls = {l["id"]: l for l in self.dados()["lancamentos"]}
        self.assertEqual((ls["l1"]["categoria"], ls["l-net"]["categoria"], ls["l-net"]["pago"]), ("c-contas", "c-contas", True))
        luz = next(l for l in ls.values() if l.get("recorrencia") == "r-luz")
        self.assertEqual((luz["categoria"], luz["pago"], luz["competencia"]), ("c-contas", True, "2026-11"), "o fixo do mês é lançado com a mudança")
        self.assertEqual(ls["l-merc"]["categoria"], "c-mercado", "o que não foi marcado fica")
        self.assertEqual(self.conta('.lsum.sel'), 0, "depois de alterar, a seleção acaba")
        self.desfazer()
        ls = {l["id"]: l for l in self.dados()["lancamentos"]}
        self.assertEqual((ls["l1"]["categoria"], ls["l-net"]["categoria"], ls["l-net"]["pago"]), ("c-mercado", "c-contas", False))
        self.assertFalse(any(l.get("recorrencia") == "r-luz" for l in ls.values()), "o fixo volta a não estar lançado")

    def test_todos_nenhum_e_o_voltar(self):
        self.caixa(lancamentos=[PADARIA, MERC, FREELA])
        self.comecar()
        self.clicar('[data-a="lsel-todos"]')
        self.assertEqual(self.texto('.lsum .sel-n'), "2 selecionados", "Todos: os do tipo do primeiro")
        self.assertIn("Nenhum", self.texto('[data-a="lsel-todos"]'))
        self.clicar('[data-a="lsel-todos"]')
        self.assertEqual(self.texto('.lsum .sel-n'), "Selecionar")
        self.clicar('.lanc[data-id="l-free"]')
        self.assertEqual(self.conta('.lanc.fora'), 2, "marcado um recebimento, as despesas ficam de fora")
        self.voltar()
        self.assertEqual(self.conta('.lsum.sel'), 0, "o Voltar do celular sai")
        self.assertEqual(self.conta('button.visto[data-a="lanc-pagar"]'), 1, "e voltam os círculos")
        # segurar o dedo começa com ele marcado
        self.pg.dispatch_event('.lanc[data-id="l-merc"]', "contextmenu")
        self.assertEqual(self.texto('.lsum .sel-n'), "1 selecionado")
        self.clicar('[data-a="lsel-fim"]')
        self.assertEqual(self.conta('.lsum.sel'), 0)
        # dentro da seleção, uma janela e o Voltar fecham só ela
        self.comecar()
        self.clicar('.lanc[data-id="l1"]')
        self.clicar('[data-a="lsel-alterar"]')
        self.voltar()
        self.assertEqual((self.folha(), self.texto('.lsum .sel-n')), (None, "1 selecionado"))
        self.ir("inicio")
        self.ir("caixa")
        self.assertEqual(self.conta('.lsum.sel'), 0, "saindo do Caixa, a seleção acaba")
        self.assertEqual(self.erros, [])

    def test_apagar_varios_com_fixo_e_parcela(self):
        par = desp("l-p2", "Sofá", 300, "2026-11-08", False, conta="k-verde", categoria="c-compras", grupo="g-1", parcela="2/3")
        par3 = desp("l-p3", "Sofá", 300, "2026-12-08", False, conta="k-verde", categoria="c-compras", grupo="g-1", parcela="3/3")
        self.caixa(lancamentos=[PADARIA, MERC, par, par3], recorrencias=[LUZ])
        self.comecar()
        for i in ("l1", "l-p2", "v:r-luz:2026-11"):
            self.clicar(f'.lanc[data-id="{i}"]')
        self.clicar('[data-a="lsel-apagar"]')
        self.assertEqual(self.folha(), "Apagar 3 lançamentos?")
        self.assertIn("R$ 462,50. O fixo sai só deste mês; a parcela, só ela.", self.folha_texto())
        self.clicar('.folha-pe [data-a="confirmar"]')
        self.assertEqual(self.aviso(), "3 lançamentos apagados")
        ls = self.dados()["lancamentos"]
        self.assertEqual(sorted(l["id"] for l in ls if not l.get("pulado")), ["l-merc", "l-p3"], "a outra parcela fica")
        self.assertEqual([(l["recorrencia"], l["competencia"]) for l in ls if l.get("pulado")], [("r-luz", "2026-11")])
        self.assertEqual(len(self.dados()["recorrencias"]), 1, "o fixo continua")
        self.desfazer()
        self.assertEqual(sorted(l["id"] for l in self.dados()["lancamentos"]), ["l-merc", "l-p2", "l-p3", "l1"])

    def test_o_mais_com_o_filtro_entradas_abre_um_recebimento(self):
        """O PADROES.md, «O Adicionar sabe onde está»: no Caixa filtrado em Entradas, o + já abre um recebimento."""
        self.caixa(lancamentos=[PADARIA, FREELA], ui={"cxFiltro": "entradas"})
        self.clicar('#nav [data-a="novo"]')
        self.assertEqual(self.folha(), "Novo recebimento")
        self.clicar('.folha-cab [data-a="fechar"]')
        self.clicar('[data-a="cx-filtro"][data-v="saidas"]')
        self.clicar('#nav [data-a="novo"]')
        self.assertEqual(self.folha(), "Nova despesa")

    def test_desmarcar_e_apagar_dois_fixos_e_duas_parcelas(self):
        """Um segundo toque desmarca; os fixos (um ainda não lançado, um já lançado) saem só deste mês e as parcelas, só elas."""
        net_fixo = fixo("r-net", "Internet", 99.9, 20, "2026-01", categoria="c-contas")
        net_nov = desp("l-net-nov", "Internet", 99.9, "2026-11-20", False, recorrencia="r-net", competencia="2026-11", categoria="c-contas")
        p1 = desp("l-p1", "Sofá", 300, "2026-11-08", False, conta="k-verde", categoria="c-compras", grupo="g-1", parcela="1/3")
        p2 = desp("l-p2", "Mesa", 200, "2026-11-09", False, conta="k-verde", categoria="c-compras", grupo="g-2", parcela="1/2")
        self.caixa(lancamentos=[PADARIA, net_nov, p1, p2], recorrencias=[LUZ, net_fixo])
        self.comecar()
        self.clicar('.lanc[data-id="l1"]')
        self.assertEqual(self.texto('.lsum .sel-n'), "1 selecionado")
        self.clicar('.lanc[data-id="l1"]')
        self.assertEqual(self.texto('.lsum .sel-n'), "Selecionar", "o segundo toque desmarca")
        for i in ("v:r-luz:2026-11", "l-net-nov", "l-p1", "l-p2"):
            self.clicar(f'.lanc[data-id="{i}"]')
        self.clicar('[data-a="lsel-apagar"]')
        self.assertIn("Os fixos saem só deste mês; as parcelas, só elas.", self.folha_texto())
        self.clicar('.folha-pe [data-a="confirmar"]')
        self.assertEqual(self.aviso(), "4 lançamentos apagados")
        ls = {l["id"]: l for l in self.dados()["lancamentos"]}
        self.assertTrue(ls["l-net-nov"]["pulado"], "o fixo já lançado fica pulado")
        self.assertEqual([l["competencia"] for l in ls.values() if l.get("recorrencia") == "r-luz"], ["2026-11"], "a Luz do mês, pulada")
        self.assertNotIn("l-p1", ls)
        self.assertNotIn("l-p2", ls)
        self.assertEqual(self.ids(), ["l1"])

    def test_a_conta_sem_valor_nao_vira_paga(self):
        """1.202.5: a do Paguei já pedia o valor; a de vários de uma vez entrava com R$ 0,00."""
        self.caixa(lancamentos=[PADARIA, dict(MERC, pago=False, valor=0)])
        self.comecar()
        self.clicar('[data-a="lsel-todos"]')
        self.clicar('[data-a="lsel-alterar"]')
        self.clicar('.folha [data-a="lt-set"][data-k="sit"][data-v="pago"]')
        self.clicar('.folha [data-a="lt-ok"]')
        self.assertEqual(self.aviso(), f"{MERC['descricao']} está sem valor. Coloque o valor antes.")
        self.assertFalse(next(l for l in self.dados()["lancamentos"] if l["id"] == MERC["id"])["pago"])
        self.assertIsNotNone(self.folha(), "a janela fica, para mudar só a categoria")

    def test_compras_do_cartao_mudam_so_a_categoria(self):
        self.caixa(lancamentos=[FARM, POSTO])
        self.comecar()
        self.assertEqual(self.conta('button.visto'), 0, "selecionando, sem o Paguei da fatura")
        self.clicar('.lanc.fatura')
        self.clicar('[data-a="lsel-todos"]')
        self.assertEqual(self.texto('.lsum .sel-n'), "2 selecionados", "as compras da fatura aberta")
        self.clicar('[data-a="lsel-alterar"]')
        self.assertEqual(self.conta('.folha [data-k="sit"]'), 0, "no cartão, quem paga é a fatura")
        self.clicar('.folha [data-a="lt-set"][data-k="cat"][data-v="c-saude"]')
        self.clicar('.folha [data-a="lt-ok"]')
        self.assertEqual({l["categoria"] for l in self.dados()["lancamentos"]}, {"c-saude"})
        self.assertFalse(any(l["pago"] for l in self.dados()["lancamentos"]))
        # nada a mudar: fecha sem gravar
        self.comecar()
        self.clicar('.lanc[data-id="l-farm"]')  # a fatura continua aberta
        self.clicar('[data-a="lsel-alterar"]')
        self.clicar('.folha [data-a="lt-ok"]')
        self.assertIsNone(self.folha())


GAS = desp("l-gas", "Gás", 60, "2026-11-01", False, conta="k-verde", categoria="c-contas")


class TestAgruparPor(Caixa):
    """1.92.0: Caixa › Lançamentos › Agrupar por, no padrão da família (o dos Consumíveis do InventarIA): Data (os dias, como
    sempre), Categoria, Conta e Situação; cada grupo com o ícone, o nome, quantos e a soma, que fecha pelo título; o título
    Agrupar por fecha o bloco, com o escolhido ao lado; o aparelho lembra."""

    def test_categoria_conta_situacao_e_o_que_fecha(self):
        self.caixa(lancamentos=[PADARIA, MERC, NET, FREELA, FARM, GAS], recorrencias=[LUZ])
        self.assertEqual(self.textos('.agrupar-seg button'), ["Data", "Categoria", "Conta", "Situação", "Nenhum"], "1.156.0: o Nenhum por último")
        self.assertEqual(self.texto('.agrupar-seg .on'), "Data")
        self.assertGreater(self.conta('.cx-grupo.dia'), 0, "Data: os dias, cada um num grupo que fecha (1.156.0)")
        self.assertEqual(self.conta('.cx-grupo:not(.dia)'), 0)
        # Categoria: as compras do cartão saem da fatura, cada uma na sua categoria; a maior soma primeiro
        self.clicar('[data-a="cx-agrupar"][data-v="categoria"]')
        self.assertEqual(self.conta('.cx-grupo.dia'), 0)
        nomes = self.textos('.cx-grupo-t b')
        self.assertEqual(nomes[0], self.js("T.catDe('c-salario').nome"), "a maior soma primeiro (o Freela)")
        self.assertIn(self.js("T.catDe('c-saude').nome"), nomes, "a farmácia do cartão na categoria dela")
        self.assertEqual(self.conta('.lanc.fatura'), 0, "sem a fatura")
        farm = '.lanc[data-id="l-farm"]'
        self.assertIn("Banco Azul · Ana · cartão", self.texto(farm), "a compra solta diz o cartão")
        self.assertEqual(self.conta(farm + ' .visto'), 0, "a baixa é a da fatura")
        self.assertEqual(self.conta('.lanc.sub'), 0)
        contas = self.js("T.catDe('c-contas').nome")
        g = self.js(f"[...document.querySelectorAll('.cx-grupo')].findIndex(s => s.querySelector('.cx-grupo-t b').textContent === {contas!r})")
        self.assertEqual(self.textos('.cx-grupo')[g].split("\n")[1:3], ["3 lançamentos", "− R$ 310"], "quantos e a soma")
        self.assertIn("20/11", self.texto('.lanc[data-id="l-net"]'), "a data na linha, sem o dia em cima")
        # Conta
        self.clicar('[data-a="cx-agrupar"][data-v="conta"]')
        self.assertEqual(self.textos('.cx-grupo-t b'), ["Banco Azul · Ana", "Banco Verde · Ana", "Sem conta"])
        self.assertEqual(self.conta('.lanc.fatura'), 1, "a fatura inteira, na conta do cartão")
        # Situação
        self.clicar('[data-a="cx-agrupar"][data-v="situacao"]')
        self.assertEqual(self.textos('.cx-grupo-t b'), ["Atrasados", "A pagar e receber", "Pagos e recebidos"])
        self.assertEqual(self.conta('.cx-grupo:first-of-type .lanc'), 1, "o Gás de ontem")
        # um grupo fecha pelo título
        self.clicar('.cx-grupo-h[data-v="situacao:pago"]')
        self.assertEqual(self.conta('.lanc[data-id="l1"]'), 0)
        self.assertEqual(self.js("document.querySelector('.cx-grupo-h[data-v=\"situacao:pago\"]').getAttribute('aria-expanded')"), "false")
        # o bloco fecha pelo título, com o escolhido ao lado; o aparelho lembra
        self.clicar('[data-a="agrupar-dobra"][data-v="caixa"]')
        self.assertEqual(self.conta('.agrupar-seg'), 0)
        self.assertEqual(self.texto('.agrupar-val'), "· Situação")
        self.assertEqual(self.js("[JSON.parse(localStorage.getItem('gerencia.agrupar')).caixa, JSON.parse(localStorage.getItem('gerencia.agrupar-fechado')).caixa, JSON.parse(localStorage.getItem('gerencia.cx-grupos'))]"),
                         ["situacao", True, ["situacao:pago"]])
        self.clicar('[data-a="agrupar-dobra"][data-v="caixa"]')
        self.clicar('.cx-grupo-h[data-v="situacao:pago"]')
        self.assertEqual(self.conta('.lanc[data-id="l1"]'), 1)
        # selecionando, o bloco sai; nos grupos, o toque marca
        self.clicar('[data-a="lsel-comecar"]')
        self.assertEqual(self.conta("#agrupar-caixa"), 0, "o Agrupar por sai (o Filtros, 1.109.2, também é um .agrupar e fica)")
        self.clicar('.lanc[data-id="l1"]')
        self.assertEqual(self.texto('.lsum .sel-n'), "1 selecionado")
        self.clicar('[data-a="lsel-fim"]')
        # 1.156.0 (o dono: "ter a opção nenhum no Caixa"): a lista sem os dias em cima, a data em cada linha. 1.163.0 (o dono:
        # "Abrir e fechar tudo deve sempre aparecer, mesmo quando marcado nenhum"): num grupo só, Lançamentos, que fecha,
        # com o Abrir tudo ao lado do Procurar
        self.clicar('[data-a="cx-agrupar"][data-v="nenhum"]')
        self.assertEqual(self.textos('.cx-grupo-t b'), ["Lançamentos"])
        n = self.conta('.cx-grupo .lanc')
        self.assertRegex(self.texto('.cx-grupo-t span'), r"^\d+ lançamentos$", "quantos, como nos outros grupos")
        self.assertIn("20/11", self.texto('.lanc[data-id="l-net"]'), "a data na linha")
        self.assertEqual(self.conta('.lanc.fatura'), 1, "a fatura, uma linha só")
        b = '#app .cx-busca-linha > .dobrar-tudo'
        self.pg.wait_for_selector(b + ':not([hidden])')
        self.assertEqual(self.pg.get_attribute(b, "title"), "Fechar tudo")
        self.clicar(b)
        self.pg.wait_for_function("document.querySelectorAll('.cx-grupo.fechado').length === 1")
        self.assertEqual(self.conta('.lanc'), 0, "fechado, sem as linhas")
        self.assertEqual(self.js("JSON.parse(localStorage.getItem('gerencia.cx-grupos'))"), ["nenhum:todos"], "o aparelho lembra")
        self.pg.wait_for_function("document.querySelector('#app .cx-busca-linha > .dobrar-tudo').title === 'Abrir tudo'")
        self.clicar('.cx-grupo-h[data-v="nenhum:todos"]')
        self.assertEqual(self.conta('.cx-grupo .lanc'), n, "o título abre de novo")
        # de volta à Data
        self.clicar('[data-a="cx-agrupar"][data-v="data"]')
        self.assertGreater(self.conta('.cx-grupo.dia'), 0)
        self.assertEqual(self.conta('.cx-grupo:not(.dia)'), 0)

    def test_ajuste_sem_categoria_e_categoria_apagada(self):
        """Por Categoria: o ajuste de saldo num grupo dele, o que não tem categoria (ou tem uma que foi apagada) em Sem
        categoria; por Conta, o ajuste sem conta em Sem conta."""
        ajuste = rec("l-aj", "Ajuste de saldo", 30, "2026-11-01", True, ajuste=True)
        feira = desp("l-sc", "Feira", 40, "2026-11-01", True, conta="k-verde")
        presente = desp("l-vc", "Presente", 70, "2026-11-01", True, conta="k-verde", categoria="c-que-saiu")
        self.caixa(lancamentos=[ajuste, feira, presente, PADARIA])
        self.clicar('[data-a="cx-agrupar"][data-v="categoria"]')
        grupos = {t.split("\n")[0]: t for t in self.textos('.cx-grupo')}
        self.assertIn("Ajuste de saldo", grupos)
        self.assertIn("Sem categoria", grupos)
        self.assertIn("2 lançamentos", grupos["Sem categoria"], "a Feira e o Presente")
        self.clicar('[data-a="cx-agrupar"][data-v="conta"]')
        self.assertEqual(self.textos('.cx-grupo-t b'), ["Banco Verde · Ana", "Sem conta"])

    def test_filtros_fecham_com_o_escolhido_ao_lado(self):
        self.caixa(lancamentos=[PADARIA, FREELA])
        self.clicar('[data-a="cx-filtro"][data-v="entradas"]')
        self.assertEqual(self.ids(), ["l-free"])
        self.clicar('[data-a="filtros-dobra"][data-v="caixa"]')
        self.assertEqual(self.conta('[data-a="cx-filtro"]'), 0, "fechado, sem os botões")
        self.assertIn("Entradas", self.texto('#filtros-caixa'))
        self.assertEqual(self.ids(), ["l-free"], "o filtro continua valendo")
        self.assertEqual(self.js("JSON.parse(localStorage.getItem('gerencia.filtros-fechado')).caixa"), True, "o aparelho lembra")
        self.clicar('[data-a="filtros-dobra"][data-v="caixa"]')
        self.assertEqual(self.conta('[data-a="cx-filtro"]'), 4)

    def test_por_categoria_a_selecao_vale_nas_compras_do_cartao(self):
        self.caixa(lancamentos=[FARM, MERC])
        self.clicar('[data-a="cx-agrupar"][data-v="categoria"]')
        self.clicar('[data-a="lsel-comecar"]')
        self.clicar('[data-a="lsel-todos"]')
        self.assertEqual(self.texto('.lsum .sel-n'), "2 selecionados", "a compra do cartão também")


class TestCaixaAbasEBusca(Caixa):
    """1.146.0 (o dono, com o print do Caixa: "Lançamentos fluxo e categorias são abas, deveria estar no padrão de abas igual
    das configs"; "Campo buscar"; no Fluxo: "Opção de abrir e fechar tudo"): as abas da família (as mesmas das
    Configurações); o Procurar dos lançamentos com o Fechar tudo ao lado; no Fluxo e no Categorias, os gráficos em seções
    que fecham."""

    def test_abas_iguais_as_das_configuracoes(self):
        self.caixa(lancamentos=[PADARIA])
        self.assertEqual(self.textos('#app .cx-abas .mais-abas [role="tab"]'), ["Lançamentos", "Fluxo", "Categorias"])
        self.assertEqual(self.conta('#app > .seg [data-a="cx-modo"]'), 0, "sem a barra de escolhas de antes")
        self.assertEqual(self.js("document.querySelector('.cx-abas [aria-selected=\"true\"]').dataset.v"), "lista")
        self.clicar('[data-a="cx-modo"][data-v="fluxo"]')
        self.assertEqual(self.js("document.querySelector('.cx-abas [aria-selected=\"true\"]').dataset.v"), "fluxo")
        # o mesmo visual das abas das Configurações
        estilo = "(s => [s.backgroundColor, s.borderTopWidth, s.borderRadius])(getComputedStyle(document.querySelector('.mais-abas')))"
        caixa = self.js(estilo)
        self.ir_mais("config")
        self.assertEqual(self.js(estilo), caixa)

    def test_procurar_nos_lancamentos(self):
        self.caixa(lancamentos=[PADARIA, MERC, NET, FREELA, GAS])
        self.assertEqual(self.js("document.getElementById('cx-q').placeholder"), "Procurar")
        self.assertEqual(self.js("document.getElementById('cx-q').getAttribute('aria-label')"), "Procurar nos lançamentos")
        self.preencher('#cx-q', 'padaria')
        self.assertEqual(self.ids(), ["l1"], "pela descrição, sem maiúscula")
        self.assertEqual(self.js("document.activeElement && document.activeElement.id"), "cx-q", "o campo continua com o foco")
        self.preencher('#cx-q', 'gas')
        self.assertEqual(self.ids(), ["l-gas"], "sem acento")
        self.preencher('#cx-q', '99,90')
        self.assertEqual(self.ids(), ["l-net"], "pelo valor")
        self.preencher('#cx-q', 'bairro MERCADO')
        self.assertEqual(self.ids(), ["l-merc"], "1.193.1: as palavras em qualquer ordem")
        self.preencher('#cx-q', self.js("T.catDe('c-mercado').nome").lower())
        self.assertEqual(sorted(self.ids()), ["l-merc", "l1"], "pela categoria")
        self.preencher('#cx-q', 'zzz')
        self.assertEqual(self.ids(), [])
        self.assertIn("Nada com esse nome em novembro. Tente outra palavra.", self.tela())
        self.clicar('.cx-busca [data-a="cx-busca-limpar"]')
        self.assertEqual(len(self.ids()), 5, "o X limpa")
        # agrupado, o Fechar tudo dos grupos fica ao lado do Procurar, fora da linha do Selecionar
        self.clicar('[data-a="cx-agrupar"][data-v="categoria"]')
        self.pg.wait_for_function("() => { const b = document.querySelector('#app .cx-busca-linha > .dobrar-tudo'); return b && !b.hidden; }")
        self.assertEqual(self.conta('.lsum .dobrar-tudo'), 0)
        self.clicar('#app .cx-busca-linha > .dobrar-tudo')
        self.assertEqual(self.conta('.cx-grupo:not(.fechado)'), 0, "fecha todos os grupos")
        self.clicar('#app .cx-busca-linha > .dobrar-tudo')
        self.assertEqual(self.conta('.cx-grupo.fechado'), 0)
        # 1.156.0 (o dono, com o print do Agrupar por em Data: "quando é por data não aparece o abrir tudo/fechar tudo"): os
        # dias são grupos que fecham, com o Abrir tudo e o Fechar tudo ao lado do Procurar
        self.clicar('[data-a="cx-agrupar"][data-v="data"]')
        self.pg.wait_for_function("() => { const b = document.querySelector('#app .cx-busca-linha > .dobrar-tudo'); return b && !b.hidden; }")
        dias = self.textos('.cx-grupo.dia .cx-grupo-t b')
        self.assertEqual(dias, sorted(dias, key=lambda t: int(t.split(", ")[1].split(" ")[0])), "na ordem dos dias")
        self.clicar('#app .cx-busca-linha > .dobrar-tudo')
        self.assertEqual(self.conta('.cx-grupo.dia:not(.fechado)'), 0, "o Fechar tudo fecha os dias")
        self.assertEqual(self.conta('.lanc'), 0, "fechados, sem as linhas")
        self.clicar('#app .cx-busca-linha > .dobrar-tudo')
        self.assertEqual(self.conta('.cx-grupo.dia.fechado'), 0)
        # o Esc limpa
        self.preencher('#cx-q', 'padaria')
        self.pg.locator('#cx-q').press("Escape")
        self.esperar()
        self.assertEqual(len(self.ids()), 5)

    def test_1_147_o_procurar_e_os_filtros_no_alto(self):
        """1.147.0 (o dono: "O procurar e filtros deve ficar acima, o dezembro ali e o entrou e saiu abaixo")."""
        topo = "(s => { const e = document.querySelector(s); return e ? e.getBoundingClientRect().top : null; })"
        caixa = "(s => { const r = document.querySelector(s).getBoundingClientRect(); return [r.left, r.top, r.right, r.bottom]; })"
        self.caixa(lancamentos=[PADARIA, MERC, FREELA])
        # no celular, um embaixo do outro: o Procurar, o Filtros, o mês, o Entrou e Saiu, o saldo e a lista
        ordem = [self.js(f"{topo}({s!r})") for s in ('#app .cx-busca-linha', '#app .card.alto-lista', '#app .mes-nav', '#app .cx-resumo', '#app .cx-saldo', '#app .cx-lista .lanc')]
        self.assertEqual(ordem, sorted(ordem), ordem)
        card, mes = self.js(f"{caixa}('#app .card.alto-lista')"), self.js(f"{caixa}('#app .mes-nav')")
        self.assertAlmostEqual(mes[1] - card[3], 8, delta=1, msg="o mês, linha sem cartão, 8 px depois do Filtros")
        # sem nada no mês, também
        self.caixa(ui={"cxMes": "2026-08"}, lancamentos=[PADARIA])
        ordem = [self.js(f"{topo}({s!r})") for s in ('#app .cx-busca-linha', '#app .card.alto-lista', '#app .mes-nav', '#app .vazio')]
        self.assertEqual(ordem, sorted(ordem), ordem)
        # no computador (1.153.0): Procurar, Filtros/Agrupar por, o bloco do mês (tudo numa linha só quando cabe) e a lista abaixo, na largura toda
        self.pg.set_viewport_size({"width": 1280, "height": 900})
        self.addCleanup(lambda: self.pg.set_viewport_size({"width": self.LARGURA, "height": self.ALTURA}))
        self.caixa(lancamentos=[PADARIA, MERC, FREELA])
        busca, card = self.js(f"{caixa}('#app .cx-busca-linha')"), self.js(f"{caixa}('#app .card.alto-lista')")
        lado, lista = self.js(f"{caixa}('#app .cx-lado')"), self.js(f"{caixa}('#app .cx-lista')")
        mes, resumo, saldo = (self.js(f"{caixa}({s!r})") for s in ('#app .mes-nav', '#app .cx-resumo', '#app .cx-saldo'))
        self.assertLess(busca[3], card[1])
        self.assertAlmostEqual(card[0], lado[0], delta=1)
        self.assertAlmostEqual(card[2], lado[2], delta=1, msg="o bloco do mês na largura toda, logo abaixo do Filtros")
        self.assertAlmostEqual(card[0], lista[0], delta=1)
        self.assertAlmostEqual(card[2], lista[2], delta=1, msg="a lista na largura toda abaixo do bloco do mês")
        self.assertGreaterEqual(lado[1], card[3], "o mês logo abaixo do Filtros")
        self.assertGreaterEqual(lista[1], lado[3], "a lista abaixo do mês, resumo e saldo")
        self.assertLess(mes[2], resumo[0] + 1, "na tela grande, mês à esquerda do Entrou/Saiu/Sobrou")
        self.assertLess(resumo[2], saldo[0] + 1, "na tela grande, Entrou/Saiu/Sobrou à esquerda do saldo")
        self.assertLess(abs((mes[1] + mes[3]) / 2 - (saldo[1] + saldo[3]) / 2), 16, "mês, resumo e saldo alinhados na mesma linha")

    def test_fluxo_e_categorias_em_secoes_que_fecham(self):
        self.caixa(ui={"cxModo": "fluxo"}, lancamentos=[PADARIA, FREELA])
        self.assertEqual(self.textos('#app .cx-sec > .rot .rot-t'), ["Fluxo de caixa mensal", "Saldo em caixa", "Tabela por mês"])
        self.assertEqual(self.js("document.getElementById('cx-tabela-mes').classList.contains('fechada')"), True, "a tabela começa fechada")
        dt = '#app .cx-dobrar > .dobrar-tudo'
        self.pg.wait_for_function(f"() => {{ const b = document.querySelector({dt!r}); return b && !b.hidden; }}")
        # 1.161.0: a linha do Abrir tudo antes do Filtros (o padrão dos outros apps)
        self.assertTrue(self.js("document.querySelector('#app .cx-dobrar').compareDocumentPosition(document.querySelector('#app .per-card')) & Node.DOCUMENT_POSITION_FOLLOWING"),
                        "o Abrir tudo acima do Filtros")
        self.clicar(dt)
        self.assertEqual(self.conta('#app .cx-sec:not(.fechada)'), 0, "Fechar tudo")
        self.clicar(dt)
        self.assertEqual(self.conta('#app .cx-sec.fechada'), 0, "Abrir tudo, também a tabela")
        self.assertEqual(self.conta('#ch-fluxo .pt-net'), 12, "o gráfico desenhado de novo")
        guardadas = "JSON.parse(localStorage.getItem('gerencia.fechadas') || '[]')"
        self.assertIn("+cx-tabela-mes", self.js(guardadas), "a tabela aberta fica guardada")
        self.clicar('#cx-tabela-mes > .rot')
        self.assertEqual(self.js("document.getElementById('cx-tabela-mes').classList.contains('fechada')"), True)
        self.assertNotIn("+cx-tabela-mes", self.js(guardadas))
        self.clicar('[data-a="cx-modo"][data-v="categorias"]')
        self.assertEqual(self.textos('#app .cx-sec > .rot .rot-t'), ["Gastos por categoria", "Recebimentos por categoria"])
