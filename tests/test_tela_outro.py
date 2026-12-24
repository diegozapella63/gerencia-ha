"""1.192.0, a tela: o Outro em toda escolha de tempo (o dono: "todos esses casos deve ter uma opção 'Outros' para que a pessoa
tenha a libverdade total de indicar a cada quantos dias ela quer fazer/ quantas horas, etc..."): o Repetir das contas, a Pausa
das horas, o Renova do benefício, o Período da oportunidade e as três buscas sozinhas das Configurações. Marcado, o Outro abre o
número e a unidade; o título fechado, a lista e os avisos dizem o escolhido; o que foi guardado abre com ele marcado.

O relógio fica em 02/11/2026. Dados inventados (Ana, Beto, Banco Azul...)."""
import itertools
import unittest
from datetime import date, timedelta

from tests.tela_base import BANCOS, base, sync_playwright
from tests.test_tela_layout_1192 import CONTRASTE, _Telas
import calc  # noqa: E402  (a pasta do app entra no caminho pelo tests.base)

SAL = {"id": "r-sal", "tipo": "receita", "descricao": "Salário da Ana", "valor": 8000, "dia": 5, "inicio": "2026-01", "categoria": "c-salario", "conta": "k-ana"}
TRES = {"id": "r-3", "tipo": "despesa", "descricao": "Condomínio", "valor": 300, "dia": 10, "inicio": "2026-08", "freq": "meses", "cada": 3, "conta": "k-verde"}
DOIS_ANOS = {"id": "r-24", "tipo": "despesa", "descricao": "Revisão do carro", "valor": 1200, "dia": 15, "inicio": "2026-03", "freq": "meses", "cada": 24}
HORAS = {"hora_on": True, "hora_fixo": "r-sal", "hora_valor": 50, "hora_mes": 160}
VIP = {"id": "bn-vip", "nome": "Sala VIP", "origem": "conta:k-ana", "tipo": "contagem", "total": 6, "renova": "dias", "cada": 15, "desde": "2026-10-20", "usos": []}
META = {"id": "mt-1", "tipo": "gasto", "origem": "conta:k-ana", "valor": 9000, "periodo": "meses", "cada": 3, "ganha": "Sala VIP"}


def lanc_fixo(ident, ym, data, pago):
    """Uma vez do Condomínio já lançada."""
    return {"id": ident, "tipo": "despesa", "descricao": "Condomínio", "valor": 300, "categoria": "", "conta": "k-verde", "cartao": False, "data": data, "pago": pago, "obs": "",
            "recorrencia": "r-3", "competencia": ym}


# o que não cabe no botão (a letra a menos de 3 px da borda), o que não tem 50 px e o respiro de cima do número
MEDIDAS = """(() => { const fora = [];
  for (const b of document.querySelectorAll('.seg:has(.on) > button')) { if (!b.getClientRects().length || !b.closest('.campo, .sub-box')?.querySelector('.outro-n')) continue;
    const r = document.createRange(); r.selectNodeContents(b); const t = r.getBoundingClientRect(), e = b.getBoundingClientRect();
    if (Math.min(t.left - e.left, e.right - t.right) < 3 || Math.abs(e.height - 50) > 1 || getComputedStyle(b).fontSize !== '14px') fora.push([b.textContent.trim(), Math.round(e.width), Math.round(e.height), getComputedStyle(b).fontSize]); }
  for (const o of document.querySelectorAll('.outro-n')) { const s = o.previousElementSibling.getBoundingClientRect(), p = o.querySelector('.pref').getBoundingClientRect(), c = o.parentElement.getBoundingClientRect();
    if (Math.round(p.top - s.bottom) !== 10 || Math.abs(p.height - 50) > 1 || p.right > c.right + 1) fora.push(['o número', Math.round(p.top - s.bottom), Math.round(p.height)]); }
  return [fora, document.querySelectorAll('.outro-n').length, document.documentElement.scrollWidth <= innerWidth]; })()"""


@unittest.skipUnless(sync_playwright, "precisa do playwright")
class _Outro(_Telas):
    def numero(self, v):
        """Digita o número do Outro; a janela se desenha de novo logo depois e o cursor fica nele."""
        self.preencher("#folhas .outro-n input", str(v))
        self.pg.wait_for_timeout(520)
        self.assertTrue(self.js("!!document.activeElement.closest('.outro-n')"), "o cursor continua no número")

    def unidade(self, nome):
        self.clicar(f'#folhas [data-k="cadaUn"][data-v="{nome}"]')

    def salvar(self):
        self.clicar("#folhas .folha-pe .btn.pri")

    def outro(self):
        """O Outro como está na janela: o número, a unidade marcada, o erro e a ajuda (None: não está marcado)."""
        return self.js("""(() => { const o = document.querySelector('#folhas .outro-n'); if (!o) return null; const t = s => o.querySelector(s)?.textContent.trim() || '';
          return [o.querySelector('input').value, t('.seg .on'), t('.msg-erro'), t('.ajuda')]; })()""")

    def fechado(self, nome):
        """O que o título do campo diz fechado (e abre de novo)."""
        titulo = self.pg.locator("#folhas .campo.dobra-c > :is(.lbl, label)").filter(has_text=nome).first
        titulo.click()
        self.esperar()
        t = titulo.locator(".fl-val").inner_text()
        titulo.click()
        self.esperar()
        return t

    def cabe(self, quantos=1):
        """Em cada largura e nos dois temas: nada cortado, 50 px, 10 px até o número e a letra que dá para ler."""
        for w, tema in itertools.product((390, 320, 1000, 1280), ("claro", "escuro")):
            with self.subTest(largura=w, tema=tema):
                self.largura(w)
                self.tema(tema)
                self.pg.wait_for_timeout(200)
                self.assertEqual(self.js(MEDIDAS), [[], quantos, True])
                self.assertEqual(self.pg.evaluate(CONTRASTE, ".campo:has(.outro-n) *, .sub-box:has(.outro-n) *"), [])


class TestRepetir(_Outro):
    def nova(self, tipo="despesa", valor="30000", **casa):
        casa.setdefault("bancos", BANCOS)
        self.abrir(base(**casa), ui={"tab": "mais", "maisTela": "caixa"})
        self.js("(T.abrirLancamento(null, { tipo: a }), true)", tipo)
        self.esperar()
        self.preencher("#lf-valor", valor)
        self.preencher("#lf-desc", "Condomínio")
        self.clicar('#folhas [data-k="repete"][data-v="meses"]')

    def test_a_cada_tres_meses(self):
        self.nova()
        self.assertEqual(self.textos('#folhas [data-k="repete"]'), ["Uma vez", "Todo mês", "Todo ano", "Parcelado", "Outro"])
        self.assertTrue(self.js("""document.querySelector('#folhas [data-k="repete"][data-v="meses"] svg').innerHTML === new DOMParser().parseFromString(T.ic('edit'), 'text/html').querySelector('svg').innerHTML"""), "o lápis")
        self.assertEqual(self.outro(), ["3", "Meses", "", "Depois desta, em 2 de fevereiro de 2027."])
        self.assertEqual(self.fechado("Repetir"), "· A cada 3 meses")
        self.numero("6")
        self.assertEqual(self.outro()[3], "Depois desta, em 2 de maio de 2027.")
        self.numero("")
        self.assertEqual((self.outro()[3], self.fechado("Repetir")), ("", "· Nenhum"), "nunca só «Outro»")
        self.numero("3")
        self.salvar()
        self.assertEqual(self.aviso(), "Fixo cadastrado: aparece a cada 3 meses")
        r = self.dados()["recorrencias"][0]
        self.assertEqual((r["freq"], r["cada"], r["inicio"], r["dia"], r["valor"]), ("meses", 3, "2026-11", 2, 300))

    def test_o_que_fica_guardado(self):
        for n, un, fica, aviso in (("2", "anos", ("meses", 24), "a cada 2 anos"), ("1", "anos", ("anual", None), "todo ano"), ("12", "meses", ("anual", None), "todo ano"),
                                   ("1", "meses", (None, None), "todo mês"), ("120", "meses", ("meses", 120), "a cada 10 anos")):
            with self.subTest(n=n, un=un):
                self.nova()
                self.unidade(un)
                self.numero(n)
                self.salvar()
                r = self.dados()["recorrencias"][0]
                self.assertEqual((r.get("freq"), r.get("cada")), fica)
                self.assertEqual(self.aviso(), "Fixo cadastrado: aparece " + aviso)

    def test_fora_da_faixa(self):
        self.nova()
        for n, un, faixa in (("121", "meses", "De 1 a 120 meses."), ("0", "meses", "De 1 a 120 meses."), ("11", "anos", "De 1 a 10 anos."), ("", "anos", "De 1 a 10 anos.")):
            with self.subTest(n=n, un=un):
                self.unidade(un)
                self.numero(n)
                self.assertEqual(self.outro()[2], "", "só avisa ao salvar")
                self.salvar()
                self.assertEqual(self.outro()[2], faixa)
                self.assertEqual(self.dados()["recorrencias"], [])
        self.numero("2")
        self.assertEqual(self.outro()[2], "", "digitando de novo, o aviso sai")
        self.salvar()
        self.assertEqual(self.dados()["recorrencias"][0]["cada"], 24)

    def test_so_algarismos(self):
        self.nova()
        self.numero("a18")
        self.assertEqual(self.outro()[0], "18")

    def test_cabe_em_toda_largura(self):
        self.nova()
        self.cabe()

    def test_o_fim_de_semana_nao_encosta_nas_bordas(self):
        """A 320 px, os nomes do Se cair no fim de semana ou feriado iam em três linhas, da borda de cima à de baixo. 1.192.1: a
        360 e poucos também, com a letra daqui, e a 390 com a do GitHub: até 480 px, dois numa linha e o terceiro embaixo."""
        self.nova()
        for w in (320, 361, 375, 390, 430, 480, 500, 1280):
            with self.subTest(largura=w):
                self.largura(w)
                self.pg.wait_for_timeout(200)
                folgas = self.js("""[...document.querySelectorAll('#folhas [data-k="fds"]')].map(b => { const r = document.createRange(); r.selectNodeContents(b); const t = r.getBoundingClientRect(), e = b.getBoundingClientRect();
                    return [Math.round(e.height), Math.min(t.top - e.top, e.bottom - t.bottom) >= 6]; })""")
                self.assertEqual(folgas, [[50, True]] * 3)

    def test_nos_fixos_o_de_tempos_em_tempos(self):
        self.abrir(base(bancos=BANCOS, recorrencias=[TRES, DOIS_ANOS, dict(TRES, id="r-a", descricao="IPVA", freq="anual"), dict(TRES, id="r-m", descricao="Aluguel", freq=None)]), ui={"tab": "mais", "maisTela": "caixa"})
        self.assertEqual(self.texto("#fixos-outros h2"), "De tempos em tempos")
        linhas = self.textos("#fixos-outros .banco-row")
        self.assertEqual(len(linhas), 2)
        self.assertIn("A cada 3 meses, próxima em 10 de novembro", linhas[0] + linhas[1])
        self.assertIn("A cada 2 anos, próxima em 15 de março de 2028", linhas[0] + linhas[1])
        self.assertEqual((self.textos("#fixos .banco-row b"), self.textos("#fixos-ano .banco-row b")), (["Aluguel"], ["IPVA"]), "os de antes ficam onde estavam")
        self.assertIn("R$ 300", self.texto("#fixos .mais-head"), "o total por mês dos Gastos não junta o de três em três")

    def test_a_proxima_vez_editar_apagar_e_pagar(self):
        self.abrir(base(bancos=BANCOS, recorrencias=[TRES]), ui={"tab": "mais", "maisTela": "caixa"})
        self.clicar('#fixos-outros [data-id="r-3"]')
        self.assertIn("Gasto fixo, a cada 3 meses, dia 10. Valor padrão R$ 300,00. Falta confirmar esta vez.", self.folha_texto())
        self.assertEqual(self.textos("#folhas .folha-pe .btn")[-2:], ["Salvar só esta vez", "Salvar todas as vezes"])
        self.preencher("#lf-valor", "35000")
        self.clicar('#folhas .folha-pe .btn:has-text("Salvar todas as vezes")')
        self.assertEqual(self.dados()["recorrencias"][0], dict(TRES, valor=350, obs="", cartao=False, categoria="") | {k: v for k, v in self.dados()["recorrencias"][0].items() if k not in TRES}, "a frequência fica")
        self.clicar('#fixos-outros [data-id="r-3"]')
        self.clicar("#folhas .folha-pe [data-a='lf-excluir']")
        self.assertIn("Condomínio é um gasto fixo, a cada 3 meses.", self.folha_texto())
        # como nos outros fixos, o toque na linha abre a vez depois deste mês
        self.assertEqual(self.textos('#folhas .folha-pe [data-a="escolha"]'), ["Só o de fevereiro de 2027", "Parar a partir de fevereiro de 2027", "Apagar o fixo"])
        self.clicar('#folhas [data-a="escolha"]')
        self.assertEqual([(x["competencia"], x["pulado"]) for x in self.dados()["lancamentos"]], [("2027-02", True)])
        self.assertEqual(self.js("T.proximaVez(T.S.d.recorrencias[0])"), "2026-11-10", "a de novembro continua")

    def mudar_o_mes(self, data, ident="r-3", **campos):
        """Abre a próxima vez do fixo, leva a data para outro mês e toca em Salvar todas as vezes."""
        self.clicar(f'#fixos-outros [data-id="{ident}"], #fixos-ano [data-id="{ident}"]')
        self.preencher("#lf-data", data)
        self.clicar('#folhas .folha-pe .btn:has-text("Salvar tod")')
        return self.dados()["recorrencias"][0]

    def test_a_data_em_outro_mes_leva_as_proximas_vezes(self):
        """Antes, só o dia mudava: o de fevereiro levado para 20 de março ficava em 20 de fevereiro."""
        self.abrir(base(bancos=BANCOS, recorrencias=[TRES]), ui={"tab": "mais", "maisTela": "caixa"})
        r = self.mudar_o_mes("2027-03-20")
        self.assertEqual((r["inicio"], r["dia"]), ("2026-12", 20), "a de novembro, que falta, também anda um mês")
        self.assertEqual([ym for ym in ("2026-08", "2026-11", "2026-12", "2027-01", "2027-02", "2027-03", "2027-06") if calc.ativa_em(r, ym)], ["2026-12", "2027-03", "2027-06"])
        self.assertEqual(self.dados()["lancamentos"][0] | {"id": ""}, {"id": "", "tipo": "despesa", "descricao": "Condomínio", "valor": 300, "categoria": "", "conta": "k-verde", "cartao": False,
                         "data": "2026-08-10", "pago": False, "obs": "", "recorrencia": "r-3", "competencia": "2026-08"}, "a de agosto, que passou sem pagar, fica no mês dela")
        self.assertEqual(self.js("T.proximaVez(T.S.d.recorrencias[0])"), "2026-12-20")

    def test_o_que_ja_foi_pago_fica_no_mes_dele(self):
        ls = [lanc_fixo("l-ago", "2026-08", "2026-08-10", True), lanc_fixo("l-nov", "2026-11", "2026-11-10", True), lanc_fixo("l-fev", "2027-02", "2027-02-10", False)]
        self.abrir(base(bancos=BANCOS, recorrencias=[dict(TRES, fim="2027-08")], lancamentos=ls), ui={"tab": "mais", "maisTela": "caixa"})
        r = self.mudar_o_mes("2027-03-15")
        self.assertEqual((r["inicio"], r["dia"], r["fim"]), ("2027-03", 15, "2027-09"), "são as mesmas vezes, um mês depois")
        self.assertEqual([(x["id"], x["competencia"], x["data"]) for x in self.dados()["lancamentos"]],
                         [("l-ago", "2026-08", "2026-08-10"), ("l-nov", "2026-11", "2026-11-10"), ("l-fev", "2027-03", "2027-03-15")])
        self.assertEqual(self.js("T.lancamentosEntre('2026-08', '2027-06').map(l => l.dc)"), ["2026-08-10", "2026-11-10", "2027-03-15", "2027-06-15"], "nada em dobro")

    def test_a_ja_paga_adiantada_guarda_a_vez_dela(self):
        self.abrir(base(bancos=BANCOS, recorrencias=[TRES], lancamentos=[lanc_fixo("l-ago", "2026-08", "2026-08-10", True), lanc_fixo("l-fev", "2027-02", "2026-11-01", True)]),
                   ui={"tab": "mais", "maisTela": "caixa"})
        self.js("(T.abrirLancamento('v:r-3:2026-11'), true)")
        self.preencher("#lf-data", "2026-12-10")
        self.clicar('#folhas .folha-pe .btn:has-text("Salvar todas as vezes")')
        self.assertEqual(self.js("T.lancamentosEntre('2026-08', '2027-07').map(l => [l.dc, l.pago])"), [["2026-08-10", True], ["2026-11-01", True], ["2026-12-10", False], ["2027-06-10", False]])

    def test_o_de_todo_ano_muda_de_mes(self):
        self.abrir(base(bancos=BANCOS, recorrencias=[dict(TRES, descricao="IPVA", freq="anual", cada=None, inicio="2027-01")]), ui={"tab": "mais", "maisTela": "caixa"})
        r = self.mudar_o_mes("2027-02-05")
        self.assertEqual((r["inicio"], r["dia"], self.js("T.proximaVez(T.S.d.recorrencias[0])")), ("2027-02", 5, "2027-02-05"))
        # e para antes
        r = self.mudar_o_mes("2026-12-28")
        self.assertEqual((r["inicio"], r["dia"]), ("2026-12", 28))
        self.assertEqual(self.dados()["lancamentos"], [])

    def test_a_ultima_ja_paga_nao_traz_outra(self):
        """Um fixo que acabou, com tudo pago: mudar a data de uma paga muda só ela."""
        self.abrir(base(bancos=BANCOS, recorrencias=[dict(TRES, fim="2026-08")], lancamentos=[lanc_fixo("l-ago", "2026-08", "2026-08-10", True)]))
        self.js("(T.abrirLancamento('l-ago'), true)")
        self.preencher("#lf-data", "2026-09-10")
        self.clicar('#folhas .folha-pe .btn:has-text("Salvar todas as vezes")')
        r = self.dados()["recorrencias"][0]
        self.assertEqual((r["inicio"], r["fim"]), ("2026-08", "2026-08"))
        self.assertEqual([(x["competencia"], x["data"]) for x in self.dados()["lancamentos"]], [("2026-08", "2026-09-10")])

    def test_parar_a_partir_de(self):
        self.abrir(base(bancos=BANCOS, recorrencias=[TRES]), ui={"tab": "mais", "maisTela": "caixa"})
        self.clicar('#fixos-outros [data-id="r-3"]')
        self.clicar("#folhas .folha-pe [data-a='lf-excluir']")
        self.clicar('#folhas [data-a="escolha"]', 1)
        r = self.dados()["recorrencias"][0]
        self.assertEqual(r["fim"], "2027-01")
        self.assertEqual([calc.ativa_em(r, ym) for ym in ("2026-08", "2026-11", "2027-02")], [True, True, False])
        # sem outra vez depois deste mês, vai para os Encerrados, como os de todo mês
        self.assertEqual(self.conta("#fixos-outros"), 0)
        self.clicar('#fixos [data-a="recolher"]')
        self.assertIn("A cada 3 meses, próxima em 10 de novembro · até jan/27", self.texto('#fixos [data-rec="fixos-encerrados"] .banco-row'))

    def test_o_aporte_divide_pelos_meses(self):
        self.abrir(base(bancos=BANCOS, recorrencias=[dict(TRES, aporte=True, valor=900), dict(TRES, id="r-m", freq=None, aporte=True, valor=100)]))
        self.assertEqual(self.js("T.aporteMensal()"), 400)
        self.abrir(base(bancos=BANCOS, recorrencias=[dict(TRES, aporte=True, valor=900)]))
        self.assertIn("<span>A cada 3 meses, dividido por 3, saindo de Banco Verde · Ana.</span>", self.js("T.aporteInfo(300)"))

    def test_os_descontos_da_leitura_repetem_como_o_recebimento(self):
        """Antes, só o recebimento de todo mês criava a despesa ligada a ele; no de todo ano, o conferido na leitura sumia."""
        for repete, freq, cada in (("mensal", None, None), ("anual", "anual", None), ("meses", "meses", 3), ("nao", "sem", None)):
            with self.subTest(repete=repete):
                self.nova("receita", "500000")
                self.js("(Object.assign(T.LF, { repete: a, ligadosNovos: [{ sel: true, descricao: 'Plano de saúde', valor: 250, categoria: '' }] }), T.pintarFolha(), true)", repete)
                self.salvar()
                d = self.dados()
                if repete == "nao":
                    self.assertEqual([(x["descricao"], x["valor"]) for x in d["lancamentos"]], [("Condomínio", 5000), ("Plano de saúde", 250)])
                    continue
                self.assertEqual([(r["descricao"], r.get("freq"), r.get("cada")) for r in d["recorrencias"]], [("Condomínio", freq, cada), ("Plano de saúde", freq, cada)])
                self.assertEqual(d["recorrencias"][1]["vinculo"], d["recorrencias"][0]["id"])


class TestPausa(_Outro):
    def horas(self, id=None, *lancadas):
        self.abrir(base(bancos=BANCOS, recorrencias=[SAL], ajustes=dict(HORAS), horas=[dict(h) for h in lancadas]))
        self.js("(T.abrirHoras(a), true)", id)
        self.esperar()

    def test_quarenta_e_cinco_minutos(self):
        self.horas()
        self.preencher("#hf-ini", "0730")
        self.preencher("#hf-fim", "1730")
        self.assertEqual(self.pg.input_value("#hf-horas"), "9")
        self.clicar('.hf-pausa [data-v="outro"]')
        self.assertEqual((self.outro(), self.pg.input_value("#hf-horas")), (["45", "Minutos", "", ""], "9,25"))
        self.assertEqual(self.fechado("Horário"), "· 07:30 às 17:30, 45 min de pausa", "com os dois pontos, digitados ou não")
        self.numero("20")
        self.assertEqual(self.pg.input_value("#hf-horas"), "9,67")
        self.numero("")
        self.assertEqual(self.pg.input_value("#hf-horas"), "9,67", "sem o número, as horas ficam")
        self.assertEqual(self.fechado("Horário"), "· 07:30 às 17:30")
        self.salvar()
        self.assertEqual((self.outro()[2], self.dados()["horas"]), ("De 1 a 600 minutos.", []))
        self.unidade("horas")
        self.numero("2")
        self.assertEqual((self.pg.input_value("#hf-horas"), self.fechado("Horário")), ("8", "· 07:30 às 17:30, 2 h de pausa"))
        self.salvar()
        self.assertEqual([(h["horas"], h["pausa"]) for h in self.dados()["horas"]], [(8, 120)])

    def test_as_horas_com_quartos_ficam_como_foram_lancadas(self):
        """Antes, as 9,25 viravam 9,3 no campo: era o 9,3 que ficava gravado, e sem o horário."""
        self.horas()
        self.preencher("#hf-ini", "0730")
        self.preencher("#hf-fim", "1730")
        self.clicar('.hf-pausa [data-v="outro"]')
        self.assertIn("Com estas 9,25 h, novembro fica com 9,3 h", self.folha_texto(), "o total, com uma casa")
        self.salvar()
        self.assertEqual(self.aviso(), "9,25 h lançadas")
        h = self.dados()["horas"][0]
        self.assertEqual((h["horas"], h["ini"], h["fim"], h["pausa"]), (9.25, "07:30", "17:30", 45))
        self.js("(T.abrirHoras(a), true)", h["id"])
        self.assertEqual((self.pg.input_value("#hf-horas"), self.outro()), ("9,25", ["45", "Minutos", "", ""]))
        self.salvar()
        self.assertEqual(self.dados()["horas"], [h], "salvar sem mexer não muda nada")

    def test_a_guardada_abre_marcada(self):
        h = {"id": "h1", "data": "2026-10-30", "horas": 9, "ini": "07:30", "fim": "17:30"}
        for pausa, abre in ((45, ["45", "Minutos", "", ""]), (120, ["2", "Horas", "", ""]), (150, ["150", "Minutos", "", ""]), (60, None), (0, None)):
            with self.subTest(pausa=pausa):
                self.horas("h1", dict(h, pausa=pausa))
                self.assertEqual(self.outro(), abre)
                self.assertEqual(self.conta(".hf-pausa .on"), 1)
                self.js("(T.fecharFolha(true), true)")

    def test_as_horas_a_mao_nao_pedem_a_pausa(self):
        self.horas()
        self.clicar('.hf-pausa [data-v="outro"]')
        self.numero("")
        self.preencher("#hf-horas", "7")
        self.salvar()
        self.assertEqual([(h["horas"], "pausa" in h) for h in self.dados()["horas"]], [(7, False)])

    def test_cabe_em_toda_largura(self):
        self.horas()
        self.clicar('.hf-pausa [data-v="outro"]')
        self.cabe()


class TestRenova(_Outro):
    BENS = {"tab": "mais", "maisTela": "beneficios"}

    def test_a_cada_quinze_dias(self):
        self.abrir(base(bancos=BANCOS), ui=self.BENS)
        self.js("(T.abrirBeneficio(null), true)")
        self.preencher("#fben-nome", "Sala VIP")
        self.preencher("#fben-total", "6")
        self.assertEqual(self.textos('#folhas [data-k="renova"]'), ["Todo mês", "Todo ano", "Não renova", "Outro"])
        self.clicar('#folhas [data-k="renova"][data-v="outro"]')
        self.assertEqual((self.outro(), self.fechado("Renova")), (["6", "Meses", "", ""], "· A cada 6 meses"))
        self.unidade("dias")
        self.numero("500")
        self.assertEqual(self.fechado("Renova"), "· Nenhum")
        self.salvar()
        self.assertEqual((self.outro()[2], self.dados()["beneficios"]), ("De 1 a 365 dias.", []))
        self.numero("15")
        self.salvar()
        b = self.dados()["beneficios"][0]
        self.assertEqual((b["renova"], b["cada"], sorted(b)), ("dias", 15, ["cada", "desde", "id", "nome", "origem", "renova", "tipo", "total", "usos"]))
        self.assertIn("6 a cada 15 dias · renova em 17/11/2026", self.texto(".ben-row"))

    def test_a_guardada_abre_marcada_e_troca(self):
        self.abrir(base(bancos=BANCOS, beneficios=[VIP]), ui=self.BENS)
        self.assertIn("6 a cada 15 dias · Crédito · renova em 04/11/2026".replace(" · Crédito", ""), self.texto(".ben-row"))
        self.clicar('[data-a="ben-editar"][data-id="bn-vip"]')
        self.assertEqual(self.outro(), ["15", "Dias", "", ""])
        self.unidade("meses")
        self.numero("12")
        self.salvar()
        b = self.dados()["beneficios"][0]
        self.assertEqual((b["renova"], "cada" in b), ("ano", False), "12 meses são o todo ano")
        self.clicar('[data-a="ben-editar"][data-id="bn-vip"]')
        self.assertIsNone(self.outro())
        self.clicar('#folhas [data-k="renova"][data-v="nunca"]')
        self.salvar()
        self.assertEqual(self.dados()["beneficios"][0]["renova"], "nunca")

    def test_o_proximo_comeca_igual(self):
        self.abrir(base(bancos=BANCOS), ui=self.BENS)
        self.js("(T.abrirBeneficio(null), true)")
        self.preencher("#fben-nome", "Lavagem")
        self.preencher("#fben-total", "2")
        self.clicar('#folhas [data-k="renova"][data-v="outro"]')
        self.numero("4")
        self.clicar('#folhas .folha-pe .btn:has-text("Adicionar e abrir outro")')
        self.assertEqual((self.outro(), self.pg.input_value("#fben-nome")), (["4", "Meses", "", ""], ""))

    def test_cabe_em_toda_largura(self):
        self.abrir(base(bancos=BANCOS, beneficios=[VIP]), ui=self.BENS)
        self.js("(T.abrirBeneficio('bn-vip'), true)")
        self.cabe()


class TestPeriodo(_Outro):
    BENS = {"tab": "mais", "maisTela": "beneficios"}

    def test_o_gasto_a_cada_tres_meses(self):
        self.abrir(base(bancos=BANCOS, recorrencias=[SAL]), ui=self.BENS)
        self.js("(T.abrirMeta(null), true)")
        self.preencher("#fmeta-ganha", "Sala VIP")
        self.assertEqual(self.conta('#folhas [data-k="periodo"]'), 0, "o investido não tem período")
        self.clicar('#folhas [data-k="tipo"][data-v="gasto"]')
        self.clicar('#folhas [data-a="fmeta-origem"][data-v="conta:k-ana"]')
        self.preencher("#fmeta-valor", "9000")
        self.assertEqual(self.textos('#folhas [data-k="periodo"]'), ["Por mês", "Por ano", "Outro"])
        self.clicar('#folhas [data-k="periodo"][data-v="meses"]')
        self.assertEqual((self.outro(), self.fechado("Gasto pedido")), (["3", "Meses", "", ""], "· R$ 9000, A cada 3 meses"))
        self.numero("200")
        self.salvar()
        self.assertEqual((self.outro()[2], self.dados()["metas"]), ("De 1 a 120 meses.", []))
        self.numero("3")
        self.salvar()
        m = self.dados()["metas"][0]
        self.assertEqual((m["periodo"], m["cada"], m["valor"]), ("meses", 3, 9000))
        self.assertIn("R$ 3.000 por mês", self.texto("#metas"), "a lista mostra por mês")

    def test_a_guardada_abre_marcada(self):
        self.abrir(base(bancos=BANCOS, metas=[dict(META, cada=24)]), ui=self.BENS)
        self.js("(T.abrirMeta('mt-1'), true)")
        self.assertEqual(self.outro(), ["2", "Anos", "", ""])
        self.numero("1")
        self.salvar()
        m = self.dados()["metas"][0]
        self.assertEqual((m["periodo"], "cada" in m), ("ano", False))

    def test_cabe_em_toda_largura(self):
        self.abrir(base(bancos=BANCOS, metas=[META]), ui=self.BENS)
        self.js("(T.abrirMeta('mt-1'), true)")
        self.cabe()


class TestConfiguracoes(_Outro):
    LUZ = "(T.api._en = { ligado: true, fixo: '', sensor: '', preco: 0.98, extra: 10, onde: '', tarifa: null, ultimo: null, erro: '' }, T.S.energia = undefined, T.S.energiaPedido = null, true)"
    TELAS = (("en_cada", "#energia .en-cada", "integracoes", 7), ("ben_dias", "#op-ben .ben-dias", "opcoes", 7), ("dicas_freq", "#op-dicas .sub-box", "opcoes", "semana"))

    def ver(self, aba, sel, **aj):
        self.abrir(base(bancos=BANCOS, ajustes=dict({"ben_auto": True}, **aj)))
        self.js(self.LUZ)
        self.em(tab="mais", maisTela="config", maisAba=aba)
        self.pg.wait_for_selector(sel)

    def digitar_dias(self, chave, v):
        i = self.pg.locator(f'[data-outro-dias="{chave}"]')
        i.fill(v)
        i.press("Tab")
        self.esperar()

    def test_o_outro_comeca_em_dez_dias_e_o_numero_grava(self):
        for chave, sel, aba, sete in self.TELAS:
            with self.subTest(chave=chave):
                self.ver(aba, sel)
                self.assertEqual(self.textos(f"{sel} .seg > button")[-1], "Outro")
                self.assertEqual(self.conta(f"{sel} .outro-n"), 0)
                self.clicar(f"{sel} .seg > button:last-child")
                self.assertEqual((self.dados()["ajustes"][chave], self.pg.input_value(f"{sel} .outro-n input"), self.textos(f"{sel} .seg > .on")), (10, "10", ["Outro"]))
                self.clicar(f"{sel} .seg > button:last-child")
                self.digitar_dias(chave, "45")
                self.assertEqual((self.dados()["ajustes"][chave], self.aviso()), (45, "A cada 45 dias"))
                self.clicar(f"{sel} .seg > button:last-child")
                self.assertEqual(self.dados()["ajustes"][chave], 45, "tocar de novo no Outro não volta para 10")
                for ruim in ("0", "366", "", "x"):
                    self.digitar_dias(chave, ruim)
                    self.assertEqual((self.dados()["ajustes"][chave], self.aviso(), self.pg.input_value(f"{sel} .outro-n input")), (45, "Use de 1 a 365 dias.", "45"), ruim)
                self.digitar_dias(chave, "1")
                self.assertEqual((self.dados()["ajustes"][chave], self.aviso(), self.texto(f"{sel} .outro-n .pref")[-3:]), (1, "Todo dia", "dia"))
                self.digitar_dias(chave, "7")
                self.assertEqual((self.dados()["ajustes"][chave], self.conta(f"{sel} .outro-n")), (sete, 0), "7 dias é uma das prontas: ela fica marcada")

    def test_o_guardado_abre_marcado(self):
        for chave, sel, aba, _ in self.TELAS:
            with self.subTest(chave=chave):
                self.ver(aba, sel, **{chave: 45})
                self.assertEqual((self.textos(f"{sel} .seg > .on"), self.pg.input_value(f"{sel} .outro-n input")), (["Outro"], "45"))
        self.assertIn("A cada 45 dias, a IA procura", self.js("T.S.d.ajustes.ben_dias = 45, T.opcoesBen()"))
        self.ver("integracoes", "#energia .en-cada", en_cada=0)
        self.assertEqual(self.textos("#energia .en-cada .on"), ["Nunca"])

    def test_cabe_em_toda_largura(self):
        for aba, sel, quantos in (("integracoes", "#energia .en-cada", 1), ("opcoes", "#op-ben .ben-dias", 2)):
            with self.subTest(aba=aba):
                self.ver(aba, sel, en_cada=45, ben_dias=45, dicas_freq=45)
                self.cabe(quantos)


class TestParidade(_Outro):
    """As contas da tela são as do servidor (calc.py), mês a mês e dia a dia."""

    def test_os_fixos(self):
        fixos = [{"id": "r", "valor": 300, "dia": 31, "inicio": ini, "fim": fim, "freq": f, "cada": c} for ini, fim, (f, c) in itertools.product(
            ("2026-08", "2026-12", "2025-02", "torto"), (None, "2027-05"), ((None, None), ("mensal", None), ("anual", None), ("meses", 2), ("meses", 5), ("meses", 24), ("meses", 120), ("meses", 0), ("meses", 121), ("meses", "3"), ("meses", 2.5)))]
        meses = [calc._ym_mais("2026-01", k) for k in range(40)]
        tela = self.js("a.fixos.map(r => [a.meses.map(ym => T.ativaEm(r, ym)), T.aindaVale(r, '2026-11'), T.mesesFixo(r), Math.round(T.mensalRec(r) * 1e6)])", {"fixos": fixos, "meses": meses})
        self.assertEqual(tela, [[[calc.ativa_em(r, ym) for ym in meses], calc.ainda_vale(r, "2026-11"), calc.meses_fixo(r), round(calc.mensal_recorrencia(r) * 1e6)] for r in fixos])
        ns = list(range(1, 121))
        self.assertEqual(self.js("a.map(n => [T.cadaTxt(n), T.porTempo(T.cadaTxt(n))])", ns), [[calc.cada_meses(n), calc.por_tempo(calc.cada_meses(n))] for n in ns])

    def test_os_beneficios(self):
        usos = [{"data": "2026-10-30", "qtd": 2}, {"data": "2026-11-01", "qtd": 1}]
        bens = [{"id": "b", "tipo": "contagem", "total": 6, "desde": desde, "renova": r, "cada": c, "usos": usos} for desde, (r, c) in itertools.product(
            ("2026-10-20", "2026-01-31", "2027-02-01", ""), (("mes", None), ("ano", None), ("nunca", None), ("dias", 1), ("dias", 13), ("dias", 45), ("dias", 365), ("meses", 2), ("meses", 18), ("meses", 120), ("dias", 0), ("dias", 366), ("meses", None), ("meses", "6")))]
        dias = [(date(2026, 10, 25) + timedelta(days=k * 37)).isoformat() for k in range(14)]
        tela = self.js("a.bens.map(b => [T.renovaTxt(b), a.dias.map(d => T.cicloBeneficio(b, T.pData(d)))])", {"bens": bens, "dias": dias})
        self.assertEqual(tela, [[calc.renova_txt(b), [calc.ciclo_beneficio(b, date.fromisoformat(d)) for d in dias]] for b in bens])

    def test_as_oportunidades(self):
        d = base(bancos=BANCOS, recorrencias=[SAL])
        self.abrir(d)
        metas = [dict(META, tipo=t, origem="fixo:r-sal" if t == "plano" else "conta:k-ana", periodo=p, cada=c) for t, (p, c) in itertools.product(("gasto", "plano", "investido"), (("mes", None), ("ano", None), ("meses", 3), ("meses", 24), ("meses", 0), ("meses", None)))]
        hoje = date(2026, 11, 2)
        self.assertEqual(self.js("a.map(m => T.progressoMeta(m).pede)", metas), [calc.progresso_meta(m, d, hoje)["pede"] for m in metas])


if __name__ == "__main__":
    unittest.main()
