"""1.150.0, a tela: o Salário por hora (Configurações › Integrações desde a 1.151.0, o cartão Horas do Agora, o Lançar horas, o Ver horas e o salário
travado) e o O mês fecha (Opções › Fluxo de caixa, com o Caixa e o Fim do mês). O relógio da tela fica em 02/11/2026, uma
segunda; no Salário por hora, em 03/11/2026 (02/11 é Finados e, desde a 1.165.0, feriado não é dia útil): novembro de 2026
tem 19 dias úteis (21 de segunda a sexta, menos Finados e a Consciência negra). Dados inventados (Ana, Banco Azul)."""
import unittest

from tests.tela_base import BANCOS, Tela, base, espacos, sync_playwright

FIXOS = [{"id": "r-sal", "tipo": "receita", "descricao": "Salário da Ana", "valor": 1000, "dia": 5, "inicio": "2026-01", "categoria": "c-salario"},
         {"id": "r-bonus", "tipo": "receita", "descricao": "Bônus", "valor": 300, "dia": 20, "inicio": "2026-01"},
         {"id": "r-luz", "tipo": "despesa", "descricao": "Luz", "valor": 200, "dia": 3, "inicio": "2026-01"}]


def ligado(**aj):
    a = {"corrigir": True, "hora_on": True, "hora_fixo": "r-sal", "hora_valor": 50, "hora_mes": 200}
    a.update(aj)
    return base(recorrencias=[dict(r) for r in FIXOS], ajustes=a)


@unittest.skipUnless(sync_playwright, "precisa do playwright")
class TestSalarioPorHora(Tela):
    @classmethod
    def setUpClass(cls):
        super().setUpClass()
        cls.pg.clock.set_fixed_time("2026-11-03T10:00:00-03:00")  # uma terça: o dia 2 é Finados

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

    def test_1_191_avisar_no_celular(self):
        """1.191.0 (o dono: "criar configuração de alerta de notificação de apontamento de horas do dia Selecionando quem recebe
        data e hora, enfim o padrão de notificação que já temos"): o Avisar no celular do Salário por hora, como o das
        oportunidades: o Horário, os Dias (os da CronologIA), Quem recebe e o Testar."""
        self.abrir(ligado())
        self.ir_mais("config", "integracoes")
        self.assertEqual(self.pg.locator("#hr-aviso-hora").count(), 0, "desligado: só a chave")
        self.assertIn("Lembra de lançar as horas nos dias e no horário escolhidos.", self.pg.inner_text("#salario-hora"))
        self.clicar('#salario-hora [data-k="hora_aviso"]')
        self.assertTrue(self.js("T.S.d.ajustes.hora_aviso"))
        self.assertEqual(self.pg.input_value("#hr-aviso-hora"), "18:00")
        on = "[...document.querySelectorAll('#salario-hora .wdp')].map(b => b.getAttribute('aria-pressed') === 'true')"
        self.assertEqual(self.js(on), [False, True, True, True, True, True, False], "de segunda a sexta")
        self.assertEqual(self.js("[...document.querySelectorAll('#salario-hora .wdp')].map(b => b.innerText.trim())"), list("DSTQQSS"), "a letra no celular")
        self.assertEqual(self.js("[...document.querySelectorAll('#salario-hora .wdp')].map(b => b.getAttribute('aria-label'))"),
                         ["Domingo", "Segunda", "Terça", "Quarta", "Quinta", "Sexta", "Sábado"])
        self.assertEqual(self.pg.locator('#salario-hora [data-a="aviso-testar"][data-v="horas"]').count(), 1, "o Testar no meu celular")
        self.assertIn("Quem recebe", self.pg.inner_text("#salario-hora"))
        # as medidas: o título a 8 px dos botões (1.192.0: o de todo campo), os 7 com 50 px e da mesma largura, a escolha do padrão
        med = self.js("""(() => { const l = document.getElementById('hr-aviso-dias').getBoundingClientRect(), row = document.querySelector('#salario-hora .wdp-row').getBoundingClientRect();
          const bs = [...document.querySelectorAll('#salario-hora .wdp')], r = bs.map(b => b.getBoundingClientRect()), c = getComputedStyle(bs[1]), d = getComputedStyle(bs[0]);
          return [Math.round(row.top - l.bottom), [...new Set(r.map(x => Math.round(x.height)))], Math.round(Math.max(...r.map(x => x.width)) - Math.min(...r.map(x => x.width))),
                  c.fontSize, c.fontWeight, d.fontWeight, d.borderTopWidth === getComputedStyle(document.getElementById('hr-aviso-hora')).borderTopWidth, Math.round(row.right - document.getElementById('hr-aviso-hora').getBoundingClientRect().right)]; })()""")
        self.assertEqual(med, [8, [50], 0, "14px", "600", "500", True, 0])
        self.clicar('#salario-hora .wdp[data-v="6"]')
        self.assertEqual(self.js("T.S.d.ajustes.hora_aviso_dias"), [1, 2, 3, 4, 5, 6])
        self.assertIn("Dias salvos", self.pg.inner_text("#toast"))
        self.pg.select_option("#hr-aviso-hora", "07:30")
        self.esperar()
        self.assertEqual(self.js("T.S.d.ajustes.hora_aviso_hora"), "07:30")
        for v in (2, 3, 4, 5, 6):
            self.clicar(f'#salario-hora .wdp[data-v="{v}"]')
        self.assertEqual(self.js("T.S.d.ajustes.hora_aviso_dias"), [1])
        self.clicar('#salario-hora .wdp[data-v="1"]')
        self.assertEqual(self.js("T.S.d.ajustes.hora_aviso_dias"), [1], "fica pelo menos um")
        self.assertIn("Escolha pelo menos um dia.", self.pg.inner_text("#toast"))
        self.pg.set_viewport_size({"width": 320, "height": 800})
        self.esperar()
        self.assertFalse(self.js("document.documentElement.scrollWidth > innerWidth"), "a 320 px, nada sai da tela")
        self.pg.set_viewport_size({"width": 1280, "height": 800})
        self.esperar()
        self.assertEqual(self.js("[...document.querySelectorAll('#salario-hora .wdp')].map(b => b.innerText.trim())"),
                         ["Dom", "Seg", "Ter", "Qua", "Qui", "Sex", "Sáb"], "as 3 letras no computador")
        self.assertFalse(self.js("[...document.querySelectorAll('#salario-hora .wdp')].some(b => b.scrollWidth > b.clientWidth)"), "nenhum nome cortado")
        self.pg.set_viewport_size({"width": 390, "height": 844})
        self.esperar()
        self.clicar('#salario-hora [data-k="hora_on"]')
        self.assertEqual(self.pg.locator("#hr-aviso-hora, #salario-hora [data-k='hora_aviso']").count(), 0, "sem o salário por hora, sem o aviso")

    def test_1_157_so_o_que_se_configura(self):
        # o dono, com o print das horas e do Recebido? nas Configurações: "nao faz sentido aparecer isso na config, config serve
        # somente para configurar mesmo"
        self.abrir(ligado())
        self.ir_mais("config", "integracoes")
        cartao = self.pg.inner_text("#salario-hora")
        for fora in ("#hr-conta", "#hr-sals", "#salario-hora .comp-ex", "#salario-hora .lanc"):
            self.assertEqual(self.pg.locator(fora).count(), 0, fora)
        self.assertNotIn("Recebido?", cartao)
        for campo in ("#hr-fixo", "#hr-valor", "#hr-mes"):
            self.assertEqual(self.pg.locator(campo).count(), 1, campo)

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
                self.assertEqual((pais, pai_f), ("ini-c", "ini-c"), "1.177.0: cada um no seu lugar da grade dos cartões de baixo")
                self.assertTrue(antes, "as Horas antes do Fim do mês")
                if w > 1000:
                    self.assertEqual(topo, 0, "lado a lado, na mesma altura")
                    self.assertEqual(lado, 18, "as Horas à esquerda, o Fim do mês à direita, com os 18 px de todo cartão")
                    self.assertEqual(altura, 0, "os dois com a altura do maior")
                else:
                    self.assertTrue(0 <= vao <= 24, f"no celular, logo embaixo ({vao} px)")
        self.pg.set_viewport_size({"width": 390, "height": 844})

    def test_cartao_lancar_ver_e_apagar(self):
        self.abrir(ligado())
        self.ir("inicio")
        card = espacos(self.pg.inner_text("#horas"))
        self.assertIn("Horas de novembro", card)
        self.assertIn("pela estimativa", card.lower())
        self.assertIn("R$ 10.000 no salário de novembro, que entra em 05/12", card)
        self.clicar('#horas [data-a="horas-nova"]')
        self.assertEqual(self.pg.inner_text(".folha-cab"), "Lançar horas")
        # 1.163.0 (o dono: "Aqui tbm faltou :/"): sem as horas, nada da linha do relógio embaixo
        self.assertFalse(self.pg.is_visible("#hf-prev"), "sem a prévia, a linha do relógio some")
        self.assertEqual(self.js("[...document.querySelectorAll('.folha-pe .btn')].map(b => b.textContent.trim())"), ["Adicionar e abrir outro", "Adicionar"])
        self.clicar('[data-a="horas-salvar"]:not([data-mais])')
        self.assertIn("Coloque as horas", self.pg.inner_text(".folha .msg-erro"))
        self.digitar("#hf-horas", "7:30")
        self.assertIn("1 dia útil, 7,5 h por dia", self.pg.inner_text("#hf-prev"))
        self.digitar("#hf-obs", "Projeto azul")
        self.clicar('[data-a="horas-salvar"]:not([data-mais])')
        self.assertEqual(self.js("T.S.d.horas.map(x => [x.data, x.horas, x.obs])"), [["2026-11-03", 7.5, "Projeto azul"]])
        dez = self.salario("2026-12")
        self.assertEqual((dez["valor"], dez["pago"]), (7125, False), "7,5 h × 19 dias úteis × R$ 50")
        self.assertIn("Horas: novembro, 7,5 h em 1 dia útil (7,5 h por dia) · previsão de 142,5 h em 19 dias úteis", dez["obs"])
        self.assertIn("previsão do mês", self.pg.inner_text("#horas").lower())
        self.clicar('#horas [data-a="horas-ver"]')
        self.assertIn("Projeto azul", self.pg.inner_text(".hv-lista"))
        self.clicar('[data-a="hv-mes"][data-v="-1"]')
        self.assertIn("Nenhuma hora lançada em outubro", self.pg.inner_text(".folha"))
        self.clicar('.folha [data-a="horas-nova"]')
        self.assertEqual(self.js("T.HF.data"), "2026-10-31", "no mês que passou: o último dia dele")
        self.digitar("#hf-horas", "100")
        self.assertIn("outubro fica com 100 h", self.pg.inner_text("#hf-prev"))
        self.clicar('[data-a="horas-salvar"]:not([data-mais])')
        self.assertEqual(self.salario("2026-11")["valor"], 5000, "as horas de outubro: o salário de novembro")
        self.clicar('[data-a="hv-mes"][data-v="1"]')
        self.clicar('.hv-lista [data-a="horas-editar"]')
        self.assertEqual(self.pg.inner_text(".folha-cab"), "Editar horas")
        self.digitar("#hf-horas", "8")
        self.clicar('[data-a="horas-salvar"]:not([data-mais])')
        self.assertEqual(self.js("T.S.d.horas.find(x => x.data === '2026-11-03').horas"), 8)
        self.clicar('.hv-lista [data-a="horas-editar"]')
        self.clicar('.folha-pe [data-a="horas-apagar"]')
        self.assertEqual(self.js("T.S.d.horas.map(x => x.data)"), ["2026-10-31"])

    def test_1_189_as_horas_pelo_horario(self):
        # o dono: "comecei 07h30, parei 17h30, 1h de almoço, o tempo você já aponta nele"
        self.abrir(ligado())
        self.ir("inicio")
        self.clicar('#horas [data-a="horas-nova"]')
        self.assertEqual(self.js("[...document.querySelectorAll('.hf-pausa button')].map(b => [b.textContent.trim(), b.classList.contains('on'), !!b.querySelector('svg')])"),
                         [["Sem pausa", False, True], ["30 min", False, True], ["1 h", True, True], ["1h30", False, True], ["Outro", False, True]])
        self.digitar("#hf-ini", "0730")
        self.digitar("#hf-fim", "17:30")
        self.assertEqual(self.pg.input_value("#hf-horas"), "9", "das 07:30 às 17:30, menos 1 h")
        self.clicar('.hf-pausa [data-v="30"]')
        self.assertEqual(self.pg.input_value("#hf-horas"), "9,5")
        self.clicar('[data-a="horas-salvar"]:not([data-mais])')
        self.assertEqual(self.js("T.S.d.horas.map(x => [x.horas, x.ini, x.fim, x.pausa])"), [[9.5, "07:30", "17:30", 30]])
        self.clicar('#horas [data-a="horas-nova"]')
        self.clicar('.hf-pausa [data-v="0"]')
        self.digitar("#hf-ini", "22:00")
        self.digitar("#hf-fim", "6h")
        self.assertEqual(self.pg.input_value("#hf-horas"), "8", "passando da meia-noite")
        self.digitar("#hf-horas", "7")
        self.clicar('[data-a="horas-salvar"]:not([data-mais])')
        self.assertEqual(self.js("T.S.d.horas.map(x => [x.horas, x.ini || ''])")[-1], [7, ""], "as horas à mão: sem o horário")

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
    def test_1_173_1_os_vaos_e_os_nomes_dos_botoes(self):
        """1.173.1 (o dono, com o print do O mês fecha: «Espaçamentos horríveis aqui, textos sobrescrevendo a borda do botão»): o
        O mês fecha a 20 px do Prever o dia a dia, como as outras opções; 10 px da frase para os botões e dos botões para o
        quadro do Dia, na largura dos botões; os nomes cabem sozinhos, em até duas linhas, sem a ajuda do semcorte.js."""
        medir = """() => { const c = document.querySelector('#op-caixa'), r = (s) => { const b = c.querySelector(s).getBoundingClientRect(); return [b.left, b.top, b.right, b.bottom].map(Math.round); };
          const bs = [...c.querySelectorAll('.comp-seg > button')];
          bs.forEach(b => b.classList.remove('sc-quebra', 'sc-sem-ic', 'sc-parte'));
          return {prever: r('.linha-sw'), campo: r('.comp-campo'), titulo: r('.comp-campo > .linha-sw'), seg: r('.comp-seg'), box: r('.sub-box'),
                  cabem: bs.every(b => b.scrollWidth <= b.clientWidth + 1 && b.scrollHeight <= b.clientHeight + 2), quebra: getComputedStyle(bs[1]).whiteSpace}; }"""
        try:
            for w in (390, 360):
                self.pg.set_viewport_size({"width": w, "height": 844})
                self.abrir(base(bancos=BANCOS, ajustes={"mes_fecha": "dia", "mes_dia": 10}), ui={"tab": "mais", "maisTela": "config", "maisAba": "opcoes"})
                self.pg.wait_for_selector("#op-caixa .comp-seg .on")
                m = self.pg.evaluate(medir)
                self.assertEqual(m["campo"][1], m["prever"][3], f"{w} px: o O mês fecha logo depois do Prever, 10 + 10 px como as outras opções ({m})")
                self.assertEqual(m["seg"][1] - m["titulo"][3], 10, f"{w} px: 10 px da frase para os botões ({m})")
                self.assertEqual(m["box"][1] - m["seg"][3], 10, f"{w} px: 10 px dos botões para o quadro do Dia ({m})")
                self.assertEqual((m["box"][0], m["box"][2]), (m["seg"][0], m["seg"][2]), f"{w} px: o quadro do Dia na largura dos botões ({m})")
                self.assertEqual((m["cabem"], m["quebra"]), (True, "normal"), f"{w} px: os nomes cabem sozinhos ({m})")
        finally:
            self.pg.set_viewport_size({"width": self.LARGURA, "height": self.ALTURA})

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
        self.assertIn("O salário que entra em 05/11", self.pg.inner_text("#op-caixa .comp-ex"))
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
