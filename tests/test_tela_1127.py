"""1.127.0: os pedidos do dono desta versão, na tela (dados inventados: Ana, Beto, Banco Azul...).

- "a parte de carteira, evolução, são menus… fazer nesse modelo de opções com opção de retrair e de claro, abrir tudo e
  fechar tudo": a Carteira, a Evolução e a Divisão são seções que fecham, com o Abrir tudo ao lado do Procurar;
- "deve ficar dentro do grupo de filtros": o Ocultar bens e imóveis dentro do Filtros;
- "na aba invest: opção de procurar e de abrir tudo/fechar tudo, aba caixa a mesma coisa, aba bancos a mesma coisa":
  Mais › Bancos, Caixa, Invest e Benefícios com o Procurar e o Abrir tudo;
- "ler com IA na mesma cor do tema"; "borda colada com o titulo"; "texto e icone na mesma linha";
- o Relatório: "criar a parte de filtros igual o padrão das outras telas"; "o baixar pdf deve ficar do lado".
"""
import unittest

from tests.tela_base import base, BANCOS
from tests.test_tela_invest import _TelaInvest, INVS, BENS


class TestInvestSecoes(_TelaInvest):
    def test_carteira_evolucao_e_divisao_sao_secoes_que_fecham(self):
        self.invest(bens=BENS)
        self.assertEqual(self.conta('#app [data-a="inv-modo"]'), 0, "sem o menu Carteira | Evolução | Divisão")
        ids = self.js("[...document.querySelectorAll('#app section.card.inv-sec')].map(c => c.id)")
        self.assertEqual(ids, ["inv-carteira", "inv-evolucao", "inv-aporte", "inv-divisao"])
        # o Abrir tudo à direita do Procurar
        dt = '#app .inv-busca-linha > .dobrar-tudo'
        self.assertEqual(self.conta('#app .inv-busca-linha > .inv-busca'), 1)
        self.pg.wait_for_function("() => { const b = document.querySelector('#app .inv-busca-linha > .dobrar-tudo'); return b && !b.hidden; }")
        self.assertEqual(self.texto(dt), "Fechar tudo")
        self.clicar(dt)
        self.assertEqual(self.js("[...document.querySelectorAll('#app .card.inv-sec')].map(c => c.classList.contains('fechada'))"), [True, True, True, True])
        self.pg.wait_for_function("() => document.querySelector('#app .inv-busca-linha > .dobrar-tudo').textContent.includes('Abrir tudo')")
        # aberta de novo, a Evolução desenha o gráfico
        self.clicar('#inv-evolucao > .rot')
        self.assertFalse(self.js("document.getElementById('inv-evolucao').classList.contains('fechada')"))
        self.assertGreater(self.js("document.querySelectorAll('#ch-evo *').length"), 0, "o gráfico desenhado depois de abrir")
        self.clicar(dt)
        self.clicar(dt)

    def test_ocultar_bens_dentro_do_filtros(self):
        self.invest(bens=BENS)
        self.assertEqual(self.conta('#app .card.alto-lista .filtros-corpo > .filtros-sw > .sem-bens'), 1)
        self.assertEqual(self.conta('#app .sem-bens'), 1, "só dentro do Filtros")
        self.assertGreater(self.conta('#app #inv-carteira .inv-ro'), 0, "os bens na Carteira")
        self.clicar('#app .sem-bens [role="switch"]')
        self.assertTrue(self.js("T.S.ui.gSemBens"))
        self.assertEqual(self.conta('#app #inv-carteira .inv-ro'), 0, "ligado, os bens saem também da Carteira")
        self.clicar('#filtros-invest')
        self.assertIn("Sem bens", self.texto('#app .alto-lista .agrupar-val'))
        self.clicar('#filtros-invest')
        self.clicar('#app .sem-bens [role="switch"]')

    def test_1_145_filtros_ate_o_fim_e_as_chaves_em_duas_colunas(self):
        """1.145.0 (o dono, com o print do Filtros do Investimentos: "espaçamentos fora do padrão, botões que não ficam até o
        final igual os outros padrões"; "em telas maiores a opção de liga e desliga dali deixa em 2 colunas")."""
        self.pg.set_viewport_size({"width": 1450, "height": 900})
        self.addCleanup(lambda: self.pg.set_viewport_size({"width": self.LARGURA, "height": self.ALTURA}))
        self.invest(bens=BENS)
        caixa = lambda sel: self.js(f"[...document.querySelectorAll('{sel}')].map(e => (r => [Math.round(r.top), Math.round(r.bottom), Math.round(r.left), Math.round(r.right)])(e.getBoundingClientRect()))")  # noqa: E731
        seg, = caixa('#app .filtros-corpo .seg')
        chips = caixa('#app .filtros-corpo .fil-chips > .chip')
        self.assertEqual(max(c[3] for c in chips), seg[3], "o último banco vai até o fim da linha, como o Todos, Meus, De terceiros")
        self.assertEqual(len({c[3] - c[2] for c in chips}), 1, "os bancos do mesmo tamanho")
        sw = caixa('#app .filtros-sw > .linha-sw')
        self.assertEqual(len(sw), 2)
        self.assertEqual(sw[0][0], sw[1][0], "as duas chaves lado a lado")
        self.assertEqual(sw[1][3], seg[3])
        # 1.192.0: De quem e Banco são grupos com nome, como nos Gráficos: 8 px do nome aos botões e 16 px entre os grupos
        grupos = caixa('#filtros-invest + .filtros-corpo > *')
        self.assertEqual({b[0] - a[1] for a, b in zip(grupos, grupos[1:])}, {16}, "o mesmo vão de 16 px entre os grupos")
        self.assertEqual(self.vaos_do_nome(), [8, 8], "do nome aos botões")
        # no celular, as chaves uma embaixo da outra e o mesmo vão
        self.pg.set_viewport_size({"width": 390, "height": 800})
        sw = caixa('#app .filtros-sw > .linha-sw')
        self.assertLess(sw[0][1], sw[1][0], "no celular, uma embaixo da outra")
        grupos = caixa('#filtros-invest + .filtros-corpo > *')
        self.assertEqual({b[0] - a[1] for a, b in zip(grupos, grupos[1:])}, {16}, "no celular também")
        self.assertEqual(self.vaos_do_nome(), [8, 8], "no celular também")

    def vaos_do_nome(self):
        return self.js("[...document.querySelectorAll('#filtros-invest + .filtros-corpo > .g-fil-g')].map(g => Math.round(g.children[1].getBoundingClientRect().top - g.children[0].getBoundingClientRect().bottom))")

    def test_filtros_cabem_no_celular(self):
        self.invest(bens=BENS)
        largos = self.js("""(() => { const card = document.querySelector('#app .card.alto-lista'); const R = card.getBoundingClientRect().right;
          return [...card.querySelectorAll('.filtros-corpo > *, .filtros-corpo .seg, .filtros-corpo .linha-sw')]
            .filter(e => e.getBoundingClientRect().right > R + 0.5).map(e => e.className); })()""")
        self.assertEqual(largos, [])
        self.assertLessEqual(self.js("document.documentElement.scrollWidth"), 390)
        # os bancos começam alinhados com os botões de cima e (1.145.0) vão até o fim da linha, como eles
        def borda(sel):
            return self.js(f"(r => [Math.round(r.left), Math.round(r.right)])(document.querySelector('{sel}').getBoundingClientRect())")
        self.assertEqual(borda('#app .filtros-corpo .chips.fil-chips'), borda('#app .filtros-corpo .seg'))


class TestMaisProcurar(_TelaInvest):
    def test_bancos_caixa_invest_e_beneficios_com_procurar_e_abrir_tudo(self):
        for tela in ("bancos", "caixa", "invest", "beneficios"):
            self.abrir(base(bancos=BANCOS, investimentos=INVS))
            self.ir_mais(tela)
            self.assertEqual(self.conta(f'#app .busca-linha input[data-busca="mais-{tela}"]'), 1, tela)
            self.assertEqual(self.pg.get_attribute(f'#app input[data-busca="mais-{tela}"]', "placeholder"), "Procurar")
            self.assertEqual(self.conta('#app .busca-linha > .dobrar-tudo'), 1, tela)

    def test_procurar_esconde_o_que_nao_casa(self):
        self.abrir(base(bancos=BANCOS, investimentos=INVS))
        self.ir_mais("bancos")
        self.preencher('#app input[data-busca="mais-bancos"]', "verde")
        vis = self.js("[...document.querySelectorAll('#app .banco-row')].filter(r => !r.hidden).map(r => r.textContent)")
        self.assertTrue(vis and all("Verde" in t for t in vis), vis)
        self.preencher('#app input[data-busca="mais-bancos"]', "verde banco")
        self.assertEqual(self.js("[...document.querySelectorAll('#app .banco-row')].filter(r => !r.hidden).map(r => r.textContent)"), vis, "1.193.1: as palavras em qualquer ordem")
        self.preencher('#app input[data-busca="mais-bancos"]', "zzzz")
        self.assertFalse(self.js("document.querySelector('#app [data-busca-nada=\"mais-bancos\"]').hidden"), "diz quando nada casa")
        self.preencher('#app input[data-busca="mais-bancos"]', "")
        self.assertTrue(self.js("[...document.querySelectorAll('#app .banco-row')].every(r => !r.hidden)"))

    def test_caixa_fecha_tudo(self):
        self.abrir(base(bancos=BANCOS, investimentos=INVS))
        self.ir_mais("caixa")
        self.pg.wait_for_function("() => { const b = document.querySelector('#app .busca-linha > .dobrar-tudo'); return b && !b.hidden; }")
        self.clicar('#app .busca-linha > .dobrar-tudo')
        self.assertTrue(self.js("[...document.querySelectorAll('#app .mais-painel > section.card')].every(c => c.classList.contains('fechada'))"))
        self.clicar('#app .busca-linha > .dobrar-tudo')


class TestAltoECampos(_TelaInvest):
    def test_ler_com_ia_na_cor_do_app_e_o_respiro_do_titulo(self):
        self.abrir(base(bancos=BANCOS, investimentos=INVS))
        self.ir("caixa")
        ia = '#app .top-acts [data-a="ia"]'
        if self.conta(ia):
            self.assertIn("mic-top", self.pg.get_attribute(ia, "class"))
            self.assertEqual(self.js("getComputedStyle(document.querySelector(a)).backgroundColor", ia),
                             self.js("getComputedStyle(document.querySelector('#app .top-acts [data-a=\"chat\"], #app .top-acts .mic-top')).backgroundColor"))
        self.assertGreaterEqual(self.js("parseFloat(getComputedStyle(document.querySelector('#app header.cab')).marginBottom)"), 14)

    def test_rotulo_do_campo_com_o_icone_na_mesma_linha(self):
        self.abrir(base(bancos=BANCOS, investimentos=INVS))
        self.js("""(() => { const d = document.createElement('div'); d.className = 'campo'; d.id = 'campo-teste';
          d.innerHTML = '<div class="lbl"><svg class="ic-s" width="18" height="18"></svg>Cidade ou distribuidora com um nome comprido</div>';
          document.getElementById('app').appendChild(d); return true; })()""")
        self.assertEqual(self.js("getComputedStyle(document.querySelector('#campo-teste > .lbl')).display"), "flex", "1.192.0: o título de campo é um só, o .lbl")


class TestRelatorioFiltros(_TelaInvest):
    CARRO = dict(id="i-carro", nome="Carro", tipo="bens", valor=40000, indexador="deprecia", taxa=15, data_valor="2026-10-30")

    def relatorio(self, *mais, bens=None):
        self.abrir(base(bancos=BANCOS, investimentos=INVS + list(mais)), bens=bens)
        if self.LARGURA >= 1000:  # no computador, o Relatório fica na barra lateral
            self.clicar('#lado .side-link[data-v="relatorio"]')
        else:
            self.ir_mais("relatorio")

    def test_filtros_num_cartao_e_o_pdf_embaixo_no_celular(self):
        self.relatorio(self.CARRO)
        # 1.192.0 (o dono: "tirar o de quem é do filtro de relatóprios"): no Filtros, só o Detalhar
        self.assertEqual(self.conta('#app .rel-tools > .card.alto-lista > .agrupar.filtros .filtros-corpo > *'), 1)
        self.assertEqual(self.texto('#app .rel-tools .filtros-corpo > .linha-sw.rel-det > div').split("\n"), ["Detalhar bens", "Um bem por linha, no relatório e no PDF."])
        card = self.js("(() => { const r = document.querySelector('#app .rel-tools > .card').getBoundingClientRect(); return [r.left, r.right, r.bottom]; })()")
        pdf = self.js("(() => { const r = document.querySelector('#app [data-a=\"rel-pdf\"]').getBoundingClientRect(); return [r.left, r.right, r.top]; })()")
        self.assertAlmostEqual(pdf[0], card[0], delta=1)
        self.assertAlmostEqual(pdf[1], card[1], delta=1)
        self.assertGreaterEqual(pdf[2], card[2], "no celular, o Baixar PDF embaixo do Filtros")
        # fechado, o escolhido ao lado do nome
        for liga, href, val in ((True, "relatorio.pdf?detalhar=1", "· Bens detalhados"), (False, "relatorio.pdf", "· Bens resumidos")):
            self.clicar('#app [data-a="rel-det"]')
            self.assertEqual(self.js("document.querySelector('#app [data-a=\"rel-det\"]').getAttribute('aria-checked')"), str(liga).lower())
            self.assertEqual(self.js("document.querySelector('#app [data-a=\"rel-pdf\"]').getAttribute('href')"), href)
            self.clicar('#filtros-relatorio')
            self.assertEqual(self.texto('#app .rel-tools .agrupar-val'), val)
            self.clicar('#filtros-relatorio')

    def test_1192_sem_bens_so_o_baixar_pdf(self):
        self.relatorio()
        self.assertEqual((self.conta('#app .rel-tools.rel-so-pdf > a.btn.pri[data-a="rel-pdf"]'), self.conta('#app .rel-tools > *')), (1, 1), "sem o que escolher, sem o Filtros")
        self.relatorio(dict(self.CARRO, titular="terceiros", terceiro="Beto"))
        self.assertEqual(self.conta('#app .rel-tools > *'), 1, "o carro do Beto fica na parte dele: nada para detalhar")
        self.relatorio(bens=BENS)
        self.assertEqual(self.conta('#app .rel-tools [data-a="rel-det"]'), 1, "com os bens do InventarIA")


class TestRelatorioComputador(TestRelatorioFiltros):
    LARGURA = 1400
    ALTURA = 900

    def test_filtros_num_cartao_e_o_pdf_embaixo_no_celular(self):  # noqa: D102 (no computador, é o teste de baixo)
        pass

    def test_no_computador_o_pdf_embaixo_a_direita(self):
        # 1.148.0 (o dono: "Coloca o baixar PDF abaixo dos filtros"): embaixo do cartão, à direita, com 280 px, nas duas abas
        for aba in ("patrimonio", "ob"):
            with self.subTest(aba=aba):
                self.relatorio(self.CARRO)
                if aba == "ob":
                    self.clicar('#app [data-a="rel-aba"][data-v="ob"]')
                card = self.js("(() => { const r = document.querySelector('#app .rel-tools > .card').getBoundingClientRect(); return [r.right, r.bottom]; })()")
                pdf = self.js("(() => { const r = document.querySelector('#app [data-a=\"rel-pdf\"]').getBoundingClientRect(); return [r.right, r.top, r.width]; })()")
                self.assertAlmostEqual(pdf[0], card[0], delta=1, msg="alinhado pela direita com o Filtros")
                self.assertAlmostEqual(pdf[1] - card[1], 18, delta=1, msg="embaixo do Filtros, a 18 px")
                self.assertAlmostEqual(pdf[2], 280, delta=1)


class TestAltoMesmaAltura(_TelaInvest):
    """o dono, com o print do alto: "os botoes tem tamanhos diferentes (altura diferente)"."""
    LARGURA = 1400
    ALTURA = 900

    def test_todo_botao_do_alto_com_50_px(self):
        self.abrir(base(bancos=BANCOS, investimentos=INVS))
        for tela in ("caixa", "investimentos"):
            self.clicar(f'#lado .side-link[data-v="{tela}"]')  # no computador, pela barra lateral
            alt = self.js("[...document.querySelectorAll('#app .top-acts > *')].filter(b => b.offsetParent).map(b => Math.round(b.getBoundingClientRect().height))")
            self.assertGreaterEqual(len(alt), 3, tela)
            self.assertEqual(set(alt), {50}, tela)
            letras = self.js("[...document.querySelectorAll('#app .top-acts .top-lbl, #app .top-acts .btn.nova')].filter(b => b.offsetParent).map(b => getComputedStyle(b).fontSize + ' ' + getComputedStyle(b).fontWeight)")
            self.assertEqual(set(letras), {"14px 600"}, tela)

    def test_filtro_do_relatorio_do_mesmo_tamanho(self):
        self.abrir(base(bancos=BANCOS, investimentos=INVS))
        self.clicar('#lado .side-link[data-v="relatorio"]')
        self.clicar('#app [data-a="rel-aba"][data-v="ob"]')  # 1.192.0: o De quem saiu; o Mostrar tem o mesmo desenho
        larg = self.js("[...document.querySelectorAll('#app .rel-quem button')].map(b => Math.round(b.getBoundingClientRect().width))")
        self.assertEqual((len(larg), len(set(larg))), (3, 1), larg)


class TestPares1163(_TelaInvest):
    """1.163.1 (o dono, com as Opções no computador: "no gerencia os cards estão com espaçamentos ridículos")."""
    LARGURA = 1600
    ALTURA = 900

    def test_cartoes_fechados_sem_vao_a_mais(self):
        self.abrir(base(bancos=BANCOS, investimentos=INVS))
        self.clicar('#lado .side-link[data-v="mais"]')
        self.clicar('#app [data-a="mais-tela"][data-v="config"]')
        self.clicar('#app .mais-abas [data-v="opcoes"]')
        self.clicar('#app .busca-linha .dobrar-tudo')  # Fechar tudo
        vaos = self.js("""(() => { const c = [...document.querySelectorAll('#app .mais-painel.g-pares > section.card')].filter(x => x.offsetParent);
          const r = c.map(x => x.getBoundingClientRect()); const v = [];
          for (let i = 2; i < r.length; i += 2) v.push(Math.round(r[i].top - r[i - 2].bottom));
          return [c.every(x => x.classList.contains('fechada')), v]; })()""")
        self.assertTrue(vaos[0], "todos fechados")
        self.assertGreaterEqual(len(vaos[1]), 1)
        self.assertEqual(set(vaos[1]), {18}, "18 px entre as linhas, como entre os outros blocos")


class TestOlhoEIR(_TelaInvest):
    """1.127.1 (o dono: "esse olho ali coloca na cor do tema e coloca o label"; o Descontar imposto de renda: "colocar na parte dos filtros")."""
    LARGURA = 1400
    ALTURA = 900

    def test_o_olho_com_o_nome_e_a_cor_do_conversar(self):
        self.abrir(base(bancos=BANCOS, investimentos=INVS))
        self.clicar('#lado .side-link[data-v="investimentos"]')
        # 1.174.0: o Ler com IA saiu do alto; a cor é a do Conversar
        olho, chat = '#app .top-acts [data-a="olho"]', '#app .top-acts [data-a="chat"]'
        self.assertEqual(self.texto(olho), "Esconder valores")
        cor = "(s) => { const c = getComputedStyle(document.querySelector(s)); return [c.backgroundColor, c.color]; }"
        self.assertEqual(self.pg.evaluate(cor, olho), self.pg.evaluate(cor, chat))
        self.clicar(olho)
        self.assertEqual(self.texto(olho), "Mostrar valores")
        self.clicar(olho)

    def test_descontar_ir_dentro_do_filtros(self):
        self.invest(ui={"sec": "evolucao"})
        self.assertEqual(self.conta('#app .filtros-corpo [data-k="gIR"]'), 1, "no Filtros")
        self.assertEqual(self.conta('#app #inv-evolucao [data-k="gIR"]'), 0, "não mais embaixo da Evolução")
        self.clicar('#app [data-k="gIR"]')
        self.clicar('#filtros-invest')  # fechado, o escolhido ao lado do título
        self.assertIn("Sem o IR", self.texto('#app .alto-lista .agrupar-val'))
        self.clicar('#filtros-invest')
        self.clicar('#app [data-k="gIR"]')


class TestLinhasFixas(_TelaInvest):
    """1.127.1 (o dono, na Nova despesa: "deve ter a linha separadora acima e no final dos campos que nunca retraem (normalmente
    a descrição)"; "só tem que cuidar para não duplicar as linhas… aqui na parte de cima já tem a linha")."""

    LINHAS = """[...document.querySelector('#folhas .folha-corpo').children].filter(e => e.offsetParent).map(e => [
        (e.querySelector(':scope > .lbl, :scope > label, :scope > .abre') || {textContent: e.className.split(' ')[0]}).textContent.split('·')[0].trim(),
        getComputedStyle(e).borderTopWidth !== '0px', getComputedStyle(e).borderBottomWidth !== '0px'])"""

    def test_nova_despesa_uma_linha_em_cima_e_uma_no_fim(self):
        self.abrir(base(bancos=BANCOS))
        self.ir("caixa")
        self.clicar('#nav [data-a="novo"]')
        linhas = self.js(self.LINHAS)
        por = {n: (cima, baixo) for n, cima, baixo in linhas}
        self.assertEqual(por["Trazer de mensagem ou imagem"], (False, True), "a linha que já existia")
        self.assertEqual(por["Tipo"], (False, False), "sem outra linha logo embaixo dela (1.140.0: o Tipo é um campo que fecha)")
        self.assertEqual(por["Descrição"], (False, True), "a linha no fim dos que nunca fecham")
        self.assertEqual(por["Categoria"], (False, False))
        self.assertEqual(por["Observação"], (False, False), "a Observação abre no botão dela: não é um campo fixo")
        # nenhuma linha dobrada: duas linhas seguidas (a de baixo de um e a de cima do seguinte)
        for (n1, _, baixo), (n2, cima, _) in zip(linhas, linhas[1:]):
            self.assertFalse(baixo and cima, f"linha dobrada entre {n1} e {n2}")

    def test_o_bloco_logo_no_alto_sem_a_linha_de_cima(self):
        """O nome (que nunca fecha) logo depois do Fechar tudo, que já tem a linha: só a do fim."""
        self.abrir(base(bancos=BANCOS), ui={"tab": "mais", "maisTela": "bancos"})
        self.clicar('#app [data-a="banco"]')
        linhas = self.js(self.LINHAS)
        self.assertFalse(linhas[0][1], "o primeiro sem a linha de cima")
        for (n1, _, baixo), (n2, cima, _) in zip(linhas, linhas[1:]):
            self.assertFalse(baixo and cima, f"linha dobrada entre {n1} e {n2}")
        self.assertTrue(any(baixo for _, _, baixo in linhas), "a linha embaixo do bloco que nunca fecha")


class TestTestarNaLargura(_TelaInvest):
    """1.127.1 (o dono: "testar no meu celular o botão não deveria ser a largura como é nos outros apps?")."""
    LARGURA = 1400
    ALTURA = 900

    def test_o_testar_na_largura_do_quadro(self):
        self.abrir(base(bancos=BANCOS, ajustes={"op_aviso": True, "op_para": ["person.ana"]}), ui={"tab": "mais", "maisTela": "config", "maisAba": "opcoes"})
        self.pg.wait_for_selector("#op-oport .op-testar")
        larg = self.js("""[...document.querySelectorAll('.op-testar')].filter(b => b.offsetParent).map(b => {
            const p = b.parentElement, c = getComputedStyle(p);
            return [Math.round(b.getBoundingClientRect().width), Math.round(p.clientWidth - parseFloat(c.paddingLeft) - parseFloat(c.paddingRight))]; })""")
        self.assertTrue(larg, "algum Testar à vista")
        for b, q in larg:
            self.assertEqual(b, q, larg)


if __name__ == "__main__":
    unittest.main()


class TestJanelas1145(_TelaInvest):
    """1.145.0: o dono, com o print dos Bens da casa: "pode tirar o botão fechar"; com o do Período do fluxo: "meses para trás
    e meses para frente no mesmo 'expandir'"."""

    def test_bens_da_casa_sem_o_fechar(self):
        self.invest(bens=BENS)
        self.js("T.abrirFolha(T.montarBens)")
        self.pg.wait_for_selector('.folha-pe [data-a="bens-atualizar"]')
        self.assertEqual(self.js("[...document.querySelectorAll('.folha-pe .btn')].map(b => b.dataset.a)"), ["bens-atualizar"], "só o Atualizar no pé")
        larg = self.js("(() => { const p = document.querySelector('.folha-pe'), b = p.querySelector('.btn'), cs = getComputedStyle(p); return [Math.round(b.getBoundingClientRect().width), Math.round(p.clientWidth - parseFloat(cs.paddingLeft) - parseFloat(cs.paddingRight))]; })()")
        self.assertEqual(larg[0], larg[1], "na largura da janela")
        self.clicar('.folha-cab [data-a="fechar"]')
        self.pg.wait_for_function("!document.querySelector('.folha')")

    def test_os_beneficios_da_conta_sem_o_voltar_no_pe(self):
        self.invest()
        self.js("T.abrirVerBeneficios('conta:nenhuma')")
        self.pg.wait_for_selector('.folha-pe [data-a="ben-identificar"]')
        self.assertEqual(self.js("[...document.querySelectorAll('.folha-pe .btn')].map(b => b.dataset.a)"), ["ben-identificar"])

    def test_periodo_os_meses_num_campo_so(self):
        self.invest()
        self.js("T.abrirPeriodo()")
        self.pg.wait_for_selector('.folha .per-meses #per-atras')
        self.assertEqual(self.conta('.folha .per-meses #per-frente'), 1, "os dois no mesmo campo")
        self.assertEqual(self.conta('.folha .campo:has(#per-atras)'), 1)
        self.assertIn("Até 60 de cada lado", self.texto('.folha .per-meses .ajuda'), "a ajuda é do campo e fecha junto")
        self.clicar('.folha .per-meses > [aria-expanded]')
        self.assertTrue(self.js("document.querySelector('.folha .per-meses').classList.contains('fechado') || !document.querySelector('#per-atras').offsetParent"), "fecha pelo título")
        self.assertEqual(self.texto('.folha .per-meses .fl-val').strip(), "· 24 para trás, 0 à frente", "fechado, os dois ao lado do título")
        self.clicar('.folha .per-meses > [aria-expanded]')
        # 1.186.0 (o PADROES.md, «Proibido» 5): campos de texto, sem as setas do navegador; o que não é dígito sai ao digitar
        self.assertEqual(self.js("[...document.querySelectorAll('#per-atras, #per-frente')].map(e => [e.type, e.inputMode, e.className])"), [['text', 'numeric', 'inp']] * 2)
        self.pg.fill('#per-atras', '')
        self.pg.type('#per-atras', '1a2')
        self.assertEqual(self.pg.input_value('#per-atras'), '12')
        self.pg.fill('#per-atras', '12')
        self.pg.fill('#per-frente', '12')
        self.pg.press('#per-frente', 'Enter')
        self.pg.wait_for_function("!document.querySelector('.folha')")
        self.assertEqual(self.js("[T.S.ui.cxPeriodo, T.S.ui.cxAtras, T.S.ui.cxFrente]"), ["outro", 12, 12])

