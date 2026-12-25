"""1.192.0, a tela: as janelas que criam e editam. O nome em primeiro e sempre aberto (o dono: "os nomes principais de algo nunca
podem ser retraidos, pois eles são o minimo básico, revisar em todos os APPS"; "deixar o nome por primeiro").

O relógio fica em 02/11/2026. Dados inventados (Ana, Beto, Banco Azul...)."""
import unittest

from tests.tela_base import BANCOS, base, sync_playwright
from tests.test_tela_layout_1192 import CONTRASTE, _Telas

CDB = {"id": "i-cdb", "nome": "CDB Azul 2028", "banco": "b-azul", "conta": "k-ana", "tipo": "cdb", "valor": 10000, "data_valor": "2026-10-01", "indexador": "cdi_pct",
       "taxa": 110, "liquidez": "vencimento", "vencimento": "2028-05-10", "titular": "meu", "terceiro": "", "obs": "", "fotos": []}
CX = dict(CDB, id="i-cx", nome="Caixinha", liquidez="diaria", vencimento=None)
LUZ = {"id": "r-luz", "tipo": "despesa", "descricao": "Luz", "valor": 150, "dia": 10, "inicio": "2026-01", "conta": "k-verde"}
MERCADO = {"id": "l-1", "tipo": "despesa", "descricao": "Mercado", "valor": 80, "data": "2026-11-01", "pago": True, "conta": "k-verde"}
VIP = {"id": "bn-vip", "nome": "Sala VIP", "origem": "conta:k-ana", "tipo": "contagem", "total": 6, "renova": "ano", "desde": "2026-03-15", "usos": []}
VOA = {"id": "bn-voa", "nome": "Voa Mais", "origem": "", "tipo": "milhas", "pessoa": "Ana", "saldo": 12300, "saldo_em": "2026-10-01", "usos": []}
META = {"id": "mt-1", "tipo": "investido", "origem": "conta:k-ana", "valor": 5000, "ganha": "Anuidade grátis"}
PET = {"id": "c-pet", "nome": "Pet", "tipo": "despesa", "cor": "#FF77A9"}
LIDO = {"sel": True, "nome": "LCI Verde", "banco": "Banco Verde", "tipo": "lci_lca", "valor": 3000, "indexador": "cdi_pct", "taxa": 95, "liquidez": "vencimento", "vencimento": "2029-01-10"}
# cada janela que cria ou edita: o que abre, o campo do nome e se tem o Trazer de mensagem ou imagem
JANELAS = (
    ("T.abrirLancamento(null, { tipo: 'despesa' })", "lf-desc", True), ("T.abrirLancamento(null, { tipo: 'receita' })", "lf-desc", True),
    ("T.abrirLancamento(null, { tipo: 'despesa', aporte: true })", "lf-desc", True), ("T.abrirLancamento('l-1')", "lf-desc", False), ("T.abrirLancamento('v:r-luz:2026-11')", "lf-desc", False),
    ("T.abrirInvestimento(null)", "f-nome", True), ("T.abrirInvestimento('i-cdb')", "f-nome", False),
    ("T.abrirBanco(null)", "b-nome", False), ("T.abrirBanco('b-azul')", "b-nome", False), ("T.abrirCategoria(null, 'despesa')", "cat-nome", False), ("T.abrirCategoria('c-pet')", "cat-nome", False),
    ("T.abrirBeneficio(null)", "fben-nome", True), ("T.abrirBeneficio('bn-vip')", "fben-nome", True), ("T.abrirBeneficio(null, false, { tipo: 'milhas' })", "fben-nome", True),
    ("T.abrirBeneficio('bn-voa')", "fben-nome", True), ("T.abrirMeta(null)", "fmeta-ganha", True), ("T.abrirMeta('mt-1')", "fmeta-ganha", False), ("T.abrirSenhaNova()", "sn-nome", False))


@unittest.skipUnless(sync_playwright, "precisa do playwright")
class _Janelas(_Telas):
    def casa(self, **mais):
        d = dict(bancos=BANCOS, investimentos=[CDB, CX], recorrencias=[LUZ], lancamentos=[MERCADO], beneficios=[VIP, VOA], metas=[META], categorias=[PET])
        d.update(mais)
        return base(**d)

    def janela(self, cod):
        self.js("(T.fecharFolha(true), true)")
        self.pg.wait_for_timeout(260)
        self.js(f"({cod}, true)")
        self.pg.wait_for_timeout(260)  # a janela sobe


class TestNomePrimeiro(_Janelas):
    def nome(self, id):
        """[o campo é o primeiro da janela, não fecha, aparece] do nome."""
        return self.js("""(() => { const e = document.getElementById(a), c = e && e.closest('.campo'), corpo = c && c.closest('.folha-corpo');
            return c ? [[...corpo.children].filter(x => !x.matches('.dobrar-linha'))[0] === c, !c.matches('.dobra-c') && !c.querySelector('.lbl[role="button"]'), e.getClientRects().length > 0 && c.getBoundingClientRect().top < innerHeight] : null; })()""", id)

    def test_em_toda_janela_que_cria_ou_edita(self):
        self.abrir(self.casa())
        for w in (390, 1280):
            self.largura(w)
            for cod, id, trazer in JANELAS:
                with self.subTest(janela=cod, largura=w):
                    self.janela(cod)
                    self.assertEqual(self.nome(id), [True, True, True])
                    self.assertEqual(self.conta("#folhas .imp-campo"), int(trazer))
                    # o Fechar tudo não esconde o nome
                    if self.conta("#folhas .folha-cab .dobrar-tudo:not([hidden])"):
                        self.clicar("#folhas .folha-cab .dobrar-tudo")
                        self.assertEqual(self.nome(id), [True, True, True], "com tudo fechado")
                        self.clicar("#folhas .folha-cab .dobrar-tudo")

    def test_a_revisao_do_investimento_que_a_ia_leu(self):
        self.abrir(self.casa())
        self.js("(T.IAS = { dica: 'invest', etapa: 'lendo', texto: '', arquivo: null, invs: [a], itens: [] }, T.abrirFolha(T.montarIA), T.revisarItemInvest(0), true)", LIDO)
        self.pg.wait_for_timeout(260)
        self.assertEqual(self.folha(), "Revisar investimento novo")
        self.assertEqual(self.nome("iae-nome"), [True, True, True])
        self.assertEqual(self.js("[...document.querySelectorAll('#folhas .folha-corpo > .campo')].slice(0, 2).map(c => c.querySelector('label').textContent.trim().split('·')[0])"), ["Nome", "Valor de hoje"])

    def test_o_tab_comeca_no_nome(self):
        """No computador, o Tab depois do X vai para o nome: a ordem é a da tela."""
        self.abrir(self.casa())
        self.largura(1280)
        for cod, id, _ in JANELAS:
            with self.subTest(janela=cod):
                self.janela(cod)
                self.js("(document.querySelector('#folhas .folha-cab [data-a=\"fechar\"]').focus(), true)")
                self.pg.keyboard.press("Tab")
                self.assertEqual(self.js("document.activeElement.id"), id)

    def test_o_proximo_lancamento_comeca_na_descricao(self):
        self.abrir(self.casa(lancamentos=[]))
        self.janela("T.abrirLancamento(null, { tipo: 'despesa' })")
        self.preencher("#lf-desc", "Padaria")
        self.preencher("#lf-valor", "1550")
        self.clicar("#folhas .folha-pe .btn.outro")
        self.assertEqual(self.js("[document.activeElement.id, document.querySelector('#lf-desc').value, document.querySelector('#lf-valor').value]"), ["lf-desc", "", ""])
        self.assertEqual([(x["descricao"], x["valor"]) for x in self.dados()["lancamentos"]], [("Padaria", 15.5)])

    def test_as_linhas_em_volta_do_nome(self):
        """O nome tem a linha fina embaixo e nenhuma em cima; nenhuma linha dobrada entre ele e o que vem depois."""
        self.abrir(self.casa())
        for cod, id, _ in JANELAS:
            with self.subTest(janela=cod):
                self.janela(cod)
                self.assertEqual(self.js("""(() => { const c = document.getElementById(a).closest('.campo'), px = (e, k) => e ? parseFloat(getComputedStyle(e)[k]) : 0, prox = c.nextElementSibling;
                    return [px(c, 'borderTopWidth'), px(c, 'borderBottomWidth') && px(prox, 'borderTopWidth') ? 'dobrada' : '']; })()""", id), [0, ""])

    def test_as_milhas_alinhadas(self):
        """O Saldo e o Nível lado a lado: os títulos na mesma altura e os campos com 50 px."""
        self.abrir(self.casa())
        self.janela("T.abrirBeneficio('bn-voa')")
        self.assertEqual(self.js("""[...document.querySelectorAll('#folhas .duo')].filter(d => d.querySelector('#fben-saldo, #fben-pede')).map(d => { const y = s => [...d.querySelectorAll(s)].map(e => Math.round(e.getBoundingClientRect().top)), t = y('label');
            return [t[0] === t[1], [...d.querySelectorAll('.pref, :scope > div > .inp')].map(e => Math.round(e.getBoundingClientRect().height))]; })"""), [[True, [50, 50]], [True, [50, 50]]])

    def test_da_para_ler_nos_dois_temas(self):
        self.abrir(self.casa())
        for tema in ("claro", "escuro"):
            self.tema(tema)
            for cod, _, _ in JANELAS[:1] + JANELAS[5:7] + JANELAS[11:12]:
                with self.subTest(tema=tema, janela=cod):
                    self.janela(cod)
                    self.assertEqual(self.pg.evaluate(CONTRASTE, "#folhas .folha-corpo > *:nth-child(-n+3) *"), [])


def item(k, **mais):
    return dict({"_k": k, "marcado": True, "tipo": "despesa", "descricao": "Mercado", "valor": 80, "data": "2026-10-29", "conta": "k-ana", "noCartao": True, "categoria": "mercado"}, **mais)


PARCELADA = item(0, descricao="Loja Lua", valor=64.35, data="2026-10-28", parcela_atual=1, parcelas_total=3)
OPC = "#folhas .folha-corpo > .campo[data-opcoes]"


class TestOpcoes(_Janelas):
    """O dono, com o Pular feriados solto entre os campos da rotina do CronologIA: "pular feriado deve ser retraivel, colocar em um
    retraivel Opções no final da tela"; e "sempre vale para todos"."""

    def conferir(self, itens, invs=()):
        self.js("(T.fecharFolha(true), true)")
        self.pg.wait_for_timeout(260)
        self.js("(T.IAS = { dica: 'caixa', etapa: 'revisao', texto: '', arquivo: null, invs: a.invs, itens: a.itens, situacao: 'auto', futuras: true }, T.abrirFolha(T.montarIA), true)",
                {"itens": list(itens), "invs": list(invs)})
        self.pg.wait_for_timeout(260)

    def fechado(self, sel):
        return self.js("(() => { const l = document.querySelector(a + ' > .lbl'), v = l.querySelector('.fl-val'); return [l.parentElement.matches('.shut'), v && getComputedStyle(v).display !== 'none' ? v.textContent.trim() : '']; })()", sel)

    def test_e_o_ultimo_campo_e_diz_o_que_esta_ligado(self):
        self.abrir(self.casa(lancamentos=[]))
        for w in (390, 320, 1280):
            self.largura(w)
            with self.subTest(largura=w):
                self.conferir([PARCELADA, item(1)])
                self.assertEqual(self.js("[...document.querySelector('#folhas .folha-corpo').children].at(-1).matches('[data-opcoes]')"), True, "o último antes do pé")
                self.assertEqual(self.texto(OPC + " > .lbl").split("·")[0].strip(), "Opções")
                self.assertEqual(self.js("[...document.querySelectorAll(a + ' .sw')].map(b => [b.getAttribute('role'), b.getAttribute('aria-checked'), b.getAttribute('aria-label')])", OPC),
                                 [["switch", "true", "Lançar as próximas parcelas"]])
                self.assertEqual(self.fechado(OPC), [False, ""])
                self.clicar(OPC + " > .lbl")
                self.assertEqual(self.fechado(OPC), [True, "· Lançar as próximas parcelas"])
                self.assertEqual(self.conta(OPC + " .sw:visible"), 0)
                self.clicar(OPC + " > .lbl")
                self.clicar(OPC + " .sw")
                self.clicar(OPC + " > .lbl")
                self.assertEqual(self.fechado(OPC), [True, "· Nenhuma"])
                self.clicar(OPC + " > .lbl")

    def test_o_desenho(self):
        """18 px da lista até o título; a chave no quadro recuado, um tom acima da janela; nada passa da largura."""
        self.abrir(self.casa(lancamentos=[]))
        for w in (390, 320, 1000, 1280):
            for tema in ("claro", "escuro"):
                self.largura(w)
                self.tema(tema)
                with self.subTest(largura=w, tema=tema):
                    self.conferir([PARCELADA, item(1)])
                    r = self.js("""(() => { const o = document.querySelector(a), q = o.querySelector('.sub-box'), t = o.querySelector('.lbl'), l = document.querySelector('#folhas .ia-itens').getBoundingClientRect(), b = q.getBoundingClientRect(), c = o.getBoundingClientRect(), k = document.querySelector('#folhas .folha-corpo');
                        return { vao: Math.round(t.getBoundingClientRect().top + parseFloat(getComputedStyle(t).paddingTop) - l.bottom), recuo: Math.round(b.left - c.left), direita: Math.round(c.right - b.right), fundo: getComputedStyle(q).backgroundColor !== getComputedStyle(document.querySelector('#folhas .folha')).backgroundColor, sobra: k.scrollWidth - k.clientWidth }; })()""", OPC)
                    self.assertEqual(r, {"vao": 18, "recuo": 10 if w == 320 else 26, "direita": 0, "fundo": True, "sobra": 0})
                    self.assertEqual(self.pg.evaluate(CONTRASTE, OPC + " *"), [])

    def test_sem_parcela_nao_aparece_e_com_investimento_fica_no_fim(self):
        self.abrir(self.casa(lancamentos=[]))
        self.conferir([item(0)])
        self.assertEqual(self.conta(OPC), 0)
        self.conferir([PARCELADA], [dict(LIDO, marcado=True, _k=1)])
        self.assertEqual(self.textos("#folhas .ia-sec"), ["Lançamentos", "Investimentos"])
        self.assertTrue(self.js("[...document.querySelector('#folhas .folha-corpo').children].at(-1).matches('[data-opcoes]')"), "depois dos investimentos")

    def test_ligada_e_desligada_no_que_grava(self):
        for ligada, esperado in ((True, ["1/3", "2/3", "3/3"]), (False, ["1/3"])):
            with self.subTest(ligada=ligada):
                self.abrir(self.casa(lancamentos=[]))
                self.conferir([PARCELADA])
                if not ligada:
                    self.clicar(OPC + " .sw")
                self.clicar('#folhas .folha-pe [data-a="ia-salvar"]:not([data-mais])')
                self.assertEqual(sorted(x["parcela"] for x in self.dados()["lancamentos"]), esperado)

    def test_a_chave_da_senha_fica_no_campo_dela(self):
        """O Guardar para as próximas faturas é da Senha do PDF: fecha junto, e a senha não aparece com o campo fechado."""
        self.abrir(self.casa())
        self.js("(T.IAS = { dica: 'caixa', etapa: 'entrada', so: 'imagem', texto: '', erro: '', pedeSenha: true, senha: '12345', arquivo: { pdf: true, nome: 'fatura.pdf' }, invs: [], itens: [] }, T.abrirFolha(T.montarIA), true)")
        self.pg.wait_for_timeout(260)
        self.assertEqual(self.conta('#folhas .ia-senha [data-a="ias-guardar"]'), 1)
        self.clicar("#folhas .ia-senha > .lbl")
        self.assertEqual(self.fechado("#folhas .ia-senha"), [True, "· ••••"])
        self.assertEqual(self.conta('#folhas [data-a="ias-guardar"]:visible'), 0)
        self.clicar("#folhas .ia-senha > .lbl")

    def test_nenhuma_chave_solta_nas_janelas(self):
        self.abrir(self.casa())
        abas = ("cartoes", "global")
        for cod in [j[0] for j in JANELAS] + ["T.abrirHoras(null)"]:
            self.janela(cod)
            for aba in abas if "abrirBanco" in cod else ("",):
                if aba:
                    self.js("(document.querySelectorAll('#folhas [data-a=\"bc-aba\"]').forEach(b => b.dataset.v === a && b.click()), true)", aba)
                with self.subTest(janela=cod, aba=aba):
                    self.assertEqual(self.js("[...document.querySelectorAll('#folhas .folha-corpo .sw')].filter(b => !b.closest('.campo')).map(b => b.getAttribute('aria-label'))"), [])


class TestCampoFechado(_Janelas):
    """Fechado, o campo diz o que está nele, e não uma parte."""

    def valor(self, titulo):
        return self.js("(() => { const l = [...document.querySelectorAll('#folhas .dobra-c > .lbl')].find(x => x.textContent.trim().startsWith(a)), v = l.querySelector('.fl-val'); return v ? v.textContent.trim() : ''; })()", titulo)

    def test_o_horario_das_horas(self):
        self.abrir(self.casa(ajustes={"hora_on": True, "hora_valor": 50}))
        self.janela("T.abrirHoras(null)")
        self.assertEqual(self.valor("Horário"), "· Nenhum", "sem o início e o fim, nem a pausa")
        for ini, fim, pausa, diz in (("07:30", "17:30", "60", "· 07:30 às 17:30, 1 h de pausa"), ("08:00", "12:00", "0", "· 08:00 às 12:00, sem pausa"), ("08:00", "17:15", "90", "· 08:00 às 17:15, 1h30 de pausa")):
            with self.subTest(diz=diz):
                self.preencher("#hf-ini", ini)
                self.preencher("#hf-fim", fim)
                self.clicar(f'#folhas [data-a="hf-pausa"][data-v="{pausa}"]')
                self.clicar("#folhas .hf-horario > .lbl")
                self.assertEqual(self.valor("Horário"), diz)
                # a Pausa é do Horário: fecha junto, e não tem a seta de um campo
                self.assertEqual(self.conta("#folhas .hf-horario > *:visible"), 1)
                self.clicar("#folhas .hf-horario > .lbl")
                self.assertEqual(self.conta("#folhas .hf-horario > .lbl"), 1)

    def test_as_pessoas_do_banco(self):
        self.abrir(self.casa())
        self.janela("T.abrirBanco('b-azul')")
        self.assertEqual(self.valor("Quem tem conta"), "· Ana, Beto")
        self.js("(document.querySelector('#folhas [data-a=\"bc-aba\"][data-v=\"cartoes\"]').click(), true)")
        self.assertEqual(self.valor("Quem tem conta"), "· Ana, Beto", "com a aba Cartões aberta também")
        self.janela("T.abrirBanco(null)")
        self.preencher('#folhas [data-fbc="pessoa"]', "")
        self.clicar("#folhas [data-valor=pessoas] > .lbl")
        self.assertEqual(self.valor("Quem tem conta"), "· Ninguém")
        self.clicar("#folhas [data-valor=pessoas] > .lbl")

    def test_o_mesmo_espaco_antes_do_escolhido(self):
        """No Lançar horas, o «·» ficava a 14 px do título; nos outros campos, a 6 px."""
        self.abrir(self.casa(ajustes={"hora_on": True, "hora_valor": 50}))
        self.janela("T.abrirHoras(null)")
        self.assertEqual(self.js("[...document.querySelectorAll('#folhas .dobra-c > .lbl')].map(l => [getComputedStyle(l).display, l.querySelectorAll('svg').length])"), [["block", 1]] * 4)


# as fileiras de botões de escolha que não vão de um lado ao outro do campo. As que dividem a linha com outra coisa (o Perde ou
# Valoriza ao lado do %) ficam de fora, e a última linha de uma grade pode ter menos botões, do mesmo tamanho dos de cima
FILEIRAS_CURTAS = """(() => {
  const ve = e => e.getClientRects().length > 0 && getComputedStyle(e).visibility !== 'hidden', q = e => e.getBoundingClientRect(), sai = [];
  const raiz = [...document.querySelectorAll('#folhas .folha')].at(-1) || document.querySelector('#app');
  for (const f of raiz.querySelectorAll('.seg, .chips, [role="radiogroup"]')) {
    const bs = [...f.querySelectorAll('button')].filter(ve), p = f.parentElement;
    if (!ve(f) || !bs.length || [...p.children].some(x => x !== f && ve(x) && Math.min(q(x).bottom, q(f).bottom) - Math.max(q(x).top, q(f).top) > 6)) continue;
    const c = getComputedStyle(p), larg = p.clientWidth - parseFloat(c.paddingLeft) - parseFloat(c.paddingRight);
    const linha = bs.filter(b => Math.abs(q(b).top - q(bs[0]).top) < 8), vai = Math.max(...linha.map(b => q(b).right)) - Math.min(...linha.map(b => q(b).left));
    if (q(f).width < larg - 2 || vai < larg - 14) sai.push([bs[0].textContent.trim().slice(0, 24), Math.round(vai), Math.round(larg)]);
  }
  return sai; })()"""


class TestLarguraToda(_Janelas):
    """O dono: "botões devem ocupar a largura inteira da tela."""
    TELAS = (dict(tab="caixa", cxModo="lista"), dict(tab="caixa", cxModo="fluxo"), dict(tab="caixa", cxModo="categorias"), dict(tab="investimentos", sec="lista"), dict(tab="investimentos", sec="evolucao"),
             dict(tab="mais", maisTela="graficos"), dict(tab="mais", maisTela="relatorio", relAba="ob"), dict(tab="mais", maisTela="config", maisAba="aparencia"),
             dict(tab="mais", maisTela="config", maisAba="opcoes"), dict(tab="mais", maisTela="config", maisAba="integracoes"), dict(tab="mais", maisTela="config", maisAba="dados"))
    MAIS = ("T.abrirTransferir('i-cdb')", "T.abrirAplicar('i-cdb')", "T.abrirHoras(null)", "T.abrirPeriodo()", "T.abrirMesCat()")

    def test_nas_janelas(self):
        self.abrir(self.casa(ajustes={"hora_on": True, "hora_valor": 50}))
        for cod in [j[0] for j in JANELAS] + list(self.MAIS):
            self.janela(cod)
            for w in (390, 320, 1000, 1280):
                with self.subTest(janela=cod, largura=w):
                    self.largura(w)
                    self.pg.wait_for_timeout(60)  # as fileiras se arrumam na largura nova
                    self.assertEqual(self.js(FILEIRAS_CURTAS), [])

    def test_nas_telas(self):
        self.abrir(self.casa(ajustes={"hora_on": True, "hora_valor": 50}))
        for w in (390, 320, 1000, 1280):
            self.largura(w)
            for ui in self.TELAS:
                with self.subTest(tela=ui, largura=w):
                    self.em(**ui)
                    self.assertEqual(self.js(FILEIRAS_CURTAS), [])

    def test_o_campo_sozinho_na_linha(self):
        """No Novo benefício, o Quantos ocupava metade da linha, com a outra metade vazia; com o Valor, a moeda fica ao lado."""
        self.abrir(self.casa())
        for w in (390, 1280):
            self.largura(w)
            with self.subTest(largura=w):
                self.janela("T.abrirBeneficio(null)")
                larg = "['#fben-nome', '.pref:has(#fben-total)'].map(s => Math.round(document.querySelector('#folhas ' + s).getBoundingClientRect().width))"
                nome, total = self.js(larg)
                self.assertEqual(total, nome)
                self.clicar('#folhas [data-k="tipo"][data-v="saldo"]')
                nome, total = self.js(larg)
                self.assertEqual(self.js("[...document.querySelectorAll('#folhas [data-k=\"moeda\"]')].map(b => b.textContent.trim())"), ["Reais", "Dólares"])
                self.assertLess(total, nome / 2, "o valor e a moeda dividem a linha")

    def test_o_tudo_da_transferencia(self):
        """Sozinho na linha, parava em 280 px."""
        self.abrir(self.casa())
        for w in (390, 320, 1280):
            self.largura(w)
            with self.subTest(largura=w):
                self.janela("T.abrirTransferir('i-cdb')")
                self.assertEqual(self.js("(q => [Math.round(q('.pref').width - q('[data-a=\"tr-tudo\"]').width), Math.round(q('[data-a=\"tr-tudo\"]').height) >= 44])(s => document.querySelector('#folhas .folha-corpo > .campo ' + s).getBoundingClientRect())"),
                                 [0, True], "a mesma largura do valor em cima")
                self.clicar('#folhas [data-a="tr-tudo"]')
                self.assertEqual(self.conta('#folhas [data-a="tr-tudo"].on'), 1)


if __name__ == "__main__":
    unittest.main()
