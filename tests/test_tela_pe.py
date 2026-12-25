"""1.199.0 (o PADROES.md, «O Salvar sempre à vista»; o dono: "Levar aos 7"): os botões de baixo das janelas presos no fim delas, com o
fundo da janela, a 18 px do último campo e com a linha em cima só enquanto há mais para baixo.

O tests/pe.py, igual nos 8 apps, abre cada janela em 390, 320 e 1280 px. Aqui o pé não rola com o resto (é irmão do que rola): a rolagem,
a linha, a tela baixa e o aviso com a janela aberta se medem nos testes daqui.

Dados inventados (Ana, Beto, Maria Aparecida, Banco Azul...); 02/11/2026."""
import os
import re
import subprocess
import sys
import tempfile
import unittest

from tests.base import RAIZ
from tests.pe import Pe
from tests.tela_base import _ABRIR, BANCOS, Tela, base, sync_playwright

CDB = {"id": "i-cdb", "nome": "CDB Azul", "banco": "b-azul", "tipo": "cdb", "valor": 10000, "data_valor": "2026-10-01", "indexador": "cdi_pct", "taxa": 110,
       "liquidez": "vencimento", "vencimento": "2028-05-10", "titular": "meu", "terceiro": "", "obs": "", "fotos": []}
CAIXINHA = dict(CDB, id="i-cx", nome="Caixinha", banco="b-verde", liquidez="diaria", vencimento=None)
DA_MARIA = dict(CDB, id="i-maria", nome="Poupança", tipo="poupanca", indexador="poupanca", titular="terceiros", terceiro="Maria Aparecida")


def lanc(i, **mais):
    return {"id": i, "tipo": "despesa", "descricao": "Padaria", "valor": 45.5, "categoria": "c-mercado", "conta": "k-verde", "cartao": False,
            "data": "2026-11-05", "pago": False, "obs": "", **mais}


CASA = base(
    bancos=BANCOS, investimentos=[CDB, CAIXINHA, DA_MARIA],
    ajustes={"corrigir": True, "hora_on": True, "hora_fixo": "r-sal", "hora_valor": 50, "hora_mes": 160},
    lancamentos=[lanc("l-1"), lanc("l-2", tipo="receita", descricao="Freela", categoria="c-outros-receb", valor=900), lanc("l-3", descricao="Livro", pago=True, data="2026-11-01"),
                 lanc("l-ap", descricao="Aporte", aporte=True, categoria="c-investimentos", valor=800)],
    recorrencias=[{"id": "r-sal", "tipo": "receita", "descricao": "Salário", "valor": 8000, "dia": 5, "inicio": "2026-01", "categoria": "c-salario"},
                  {"id": "r-net", "tipo": "despesa", "descricao": "Internet", "valor": 119.9, "dia": 10, "inicio": "2026-01", "categoria": "c-contas", "conta": "k-verde"},
                  {"id": "r-sol", "tipo": "despesa", "descricao": "Plano Sol", "valor": 40, "dia": 8, "inicio": "2026-01", "categoria": "c-assinaturas", "conta": "k-ana", "cartao": True}],
    beneficios=[{"id": "bn-vip", "nome": "Sala VIP", "origem": "conta:k-ana", "tipo": "quantidade", "total": 4, "renova": "ano", "desde": "2026-01-01", "usos": []},
                {"id": "bn-mil", "nome": "", "origem": "conta:k-ana", "tipo": "milhas", "programa": "Milhas Sol", "saldo": 12000, "data_saldo": "2026-10-01", "usos": [], "regras": []}],
    metas=[{"id": "mt-1", "tipo": "investido", "origem": "conta:k-ana", "valor": 50000, "ganha": "Sala VIP"}],
    horas=[{"id": "h-1", "data": "2026-10-19", "horas": 8, "obs": ""}, {"id": "h-2", "data": "2026-11-01", "horas": 6, "obs": ""}])
BENS = {"ok": True, "hoje": 12000, "registrado": 15000, "perde_ano": 1700, "n": 4, "versao": "1.17.0",
        "categorias": [{"id": "moveis", "nome": "Móveis", "taxa": 10, "hoje": 12000, "registrado": 15000, "n": 4}], "comodos": [{"id": "sala", "nome": "Sala", "hoje": 12000, "n": 4}]}

_LIDO = "{ tipo: 'despesa', descricao: 'Mercado Sol', valor: 90, data: '2026-11-01', categoria: 'c-mercado', conta: 'k-ana', cartao: true, noCartao: true, marcado: true }"
_INV = "{ nome: 'CDB Lua', banco: 'Banco Lua', tipo: 'cdb', valor: 2000, data_valor: '2026-11-01', indexador: 'cdi_pct', taxa: 100, liquidez: 'diaria', vencimento: '', marcado: true }"
_EMAIL = "T.S.emails = { itens: [{ id: 'e-1', de: 'Nuvem Sol', endereco: 'conta@nuvemsol.com', assunto: 'Sua fatura', data: '2026-11-01', recebido_em: '2026-11-01', arquivo: 'f.pdf', estado: 'lido' }], regras: [] }"
_DICA = ("T.S.dicas = { assinaturas: [], dicas: [{ id: 'd-sol', nome: 'Plano Sol', valor: 40, preco_anual: 390, anual: 390, moeda: 'BRL', fonte: 'https://nuvemsol.com', dominio: 'nuvemsol.com', "
         "dia: 8, origem: 'fixo', cartao: true }] }")
_BEN = "{ on: true, nome: 'Seguro viagem', tipo: 'vantagem', obs: '' }, { on: true, nome: 'Transfer', tipo: 'quantidade', total: 2, renova: 'ano' }"
# as janelas com botões embaixo: o nome dela no teste e como se abre (T, as funções do app)
JANELAS = [
    ("Horizonte da projeção", "T.abrirHorizonte()"),
    ("Alterar 2 lançamentos", "(T.S.lsel = new Set(['l-1', 'l-3']), T.lselAlterar())"),
    ("Período do fluxo", "T.abrirPeriodo()"),
    ("Ordem dos cartões do Agora", "T.abrirOrdemGraficos('agora')"),
    ("Ordem dos cartões dos Gráficos", "T.irPara('mais', null, 'graficos'), T.abrirOrdemGraficos('graficos')"),
    ("Escolher", "T.escolher({ titulo: 'Apagar fixo', texto: 'A Internet sai de quais meses?', opcoes: [{ rotulo: 'Só novembro' }, { rotulo: 'Novembro e os próximos', pri: true }, { rotulo: 'Todos', perigo: true }] })"),
    ("Confirmar", "T.confirmar({ titulo: 'Apagar a Padaria?', texto: 'Ela sai do Caixa.', botao: 'Apagar', perigo: true })"),
    ("Lançar horas", "T.abrirHoras()"),
    ("Editar horas", "T.abrirHoras('h-2')"),
    ("Horas de novembro", "T.abrirVerHoras()"),
    ("Dias sem horas", "T.abrirFolha(T.montarDiasSemHoras)"),
    ("Nova despesa", "T.abrirLancamento(null, { tipo: 'despesa' })"),
    ("Novo recebimento", "T.abrirLancamento(null, { tipo: 'receita' })"),
    ("Novo aporte", "T.novoAporte()"),
    ("Despesa", "T.abrirLancamento('l-1')"),
    ("Despesa fixa do mês", "T.abrirLancamento('v:r-net:2026-11')"),
    ("Confirmar pagamento", "T.abrirPagar('l-1')"),
    ("Confirmar aporte", "T.abrirPagar('l-ap')"),
    ("Pagar fatura", "T.pagarFatura('k-ana|2026-12-12')"),
    ("Ajustar saldo", "T.abrirAjuste()"),
    ("Nova categoria", "T.abrirCategoria('', 'despesa')"),
    ("Editar categoria", "T.abrirCategoria('c-mercado')"),
    ("Falar", "(T.IAS = { dica: 'caixa', etapa: 'voz', rec: 'off', texto: '', itens: [], invs: [], erro: '' }, T.abrirFolha(T.montarIA))"),
    ("Ler com IA", "T.abrirIA('caixa')"),
    ("Escolher fotos ou PDF", "(T.abrirIA('caixa'), T.IAS.so = 'arquivo', T.pintarFolha())"),
    ("Colar mensagem", "T.abrirIA('caixa', 'texto')"),
    ("Trazer o extrato", "T.abrirExtrato()"),
    ("Conferir o extrato", f"(T.abrirExtrato(), Object.assign(T.IAS, {{ etapa: 'revisao', conta: 'k-verde', itens: [{{ ...{_LIDO}, cartao: false, noCartao: false }}] }}), T.pintarFolha())"),
    ("Atualizar investimentos", "T.abrirIA('invest', '', { saldos: true })"),
    ("Conferir o que a IA leu", f"(T.abrirIA('caixa'), Object.assign(T.IAS, {{ etapa: 'revisao', conta: 'k-ana', cartao: true, itens: [{_LIDO}, {{ ...{_LIDO}, descricao: 'Farmácia Lua' }}], invs: [{_INV}] }}), T.pintarFolha())"),
    ("Revisar investimento novo", f"(T.abrirIA('invest'), Object.assign(T.IAS, {{ etapa: 'revisao', invs: [{_INV}] }}), T.revisarItemInvest(0))"),
    ("Plano Sol no plano anual", f"({_DICA}, T.abrirDicaAnual('d-sol'))"),
    ("E-mails deste remetente", f"({_EMAIL}, T.abrirRemetente('e-1'))"),
    ("Nova senha", "T.abrirSenhaNova()"),
    ("Novo banco", "T.abrirBanco()"),
    ("Editar banco", "T.abrirBanco('b-azul')"),
    ("Nova oportunidade", "T.abrirMeta()"),
    ("Editar oportunidade", "T.abrirMeta('mt-1')"),
    ("Novo benefício", "T.abrirBeneficio()"),
    ("Editar benefício", "T.abrirBeneficio('bn-vip')"),
    ("Editar milhas", "T.abrirBeneficio('bn-mil')"),
    ("Benefícios da conta", "T.abrirVerBeneficios('conta:k-ana')"),
    ("Resgatar milhas", "T.usarBeneficio('bn-mil')"),
    ("Ler benefícios com IA", "T.abrirLerBeneficios('conta:k-ana')"),
    ("Benefícios encontrados", f"(T.abrirLerBeneficios('conta:k-ana'), Object.assign(T.BLER, {{ etapa: 'revisao', itens: [{_BEN}] }}), T.pintarFolha())"),
    ("Novo investimento", "T.abrirInvestimento()"),
    ("Editar investimento", "T.abrirInvestimento('i-cdb')"),
    ("Aplicar", "T.abrirAplicar('i-cx')"),
    ("Transferir", "T.abrirTransferir('i-cx')"),
    ("CDI", "T.abrirIndice('cdi')"),
    ("Bens da casa", "T.abrirFolha(T.montarBens)"),
]
# as que não têm botões embaixo (uma lista para tocar) e as que abrem uma das de cima
SEM_PE = {"abrirMesCat", "abrirEscolhaBen", "abrirEscolhaNovo", "abrirMenuEmail", "abrirFixoIA", "abrirEstava", "abrirBackups", "abrirVersoes", "verFoto"}
OUTRAS = {"editarAcaoChat", "confirmarAcaoChat", "abrirChat"}  # a Conversa tem o campo dela embaixo (test_a_conversa_como_era)
FOLHA = "#folhas > .folha"


def abre(js):
    return f"() => {{ const T = window.GERENCIA_TESTE; T.fecharFolha(true); T.S.lsel = null; {js}; }}"


@unittest.skipUnless(sync_playwright, "precisa do playwright")
class TestTodasAsJanelas(unittest.TestCase):
    def test_o_pe_de_cada_janela(self):
        """A régua da família (o tests/pe.py), na prévia num arquivo só, com as funções do app à mão."""
        def casa(pg):
            pg.clock.set_fixed_time("2026-11-02T10:00:00-03:00")
            pg.evaluate("window.__UI0 = JSON.stringify(window.GERENCIA_TESTE.S.ui)")
            pg.evaluate(_ABRIR, {"d": CASA, "ui": {}, "bens": BENS, "promos": None})

        with tempfile.TemporaryDirectory() as pasta:
            previa = os.path.join(pasta, "previa.html")
            subprocess.run([sys.executable, os.path.join(RAIZ, "tools", "montar_previa.py"), previa], check=True, capture_output=True)
            with open(previa, encoding="utf-8") as f:
                html = f.read()
            self.assertIn("window.GERENCIA_DEMO = true;", html)
            with open(previa, "w", encoding="utf-8") as f:
                f.write(html.replace("window.GERENCIA_DEMO = true;", "window.GERENCIA_DEMO = true; window.GERENCIA_TESTE = true;", 1))
            pe = Pe("file:///" + previa.replace("\\", "/").lstrip("/"), [(nome, abre(js)) for nome, js in JANELAS], janela=FOLHA, pe=".folha-pe", pronto="#app .card",
                    antes=casa, espera=90, contexto={"reduced_motion": "reduce"})
            erros = pe.medir()
        self.assertEqual(erros, [])
        self.assertEqual(len(pe.vistos), 3 * len(JANELAS))

    def test_nenhuma_janela_fora_da_lista(self):
        """Uma janela nova do app entra na lista daqui: toda função que abre uma está em JANELAS ou não tem botões embaixo."""
        with open(os.path.join(RAIZ, "gerencia", "app", "www", "app.js"), encoding="utf-8") as f:
            linhas = f.read().splitlines()
        nome, abrem = "", set()
        for linha in linhas:
            m = re.match(r"(?:async )?function (\w+)", linha)
            nome = m.group(1) if m else nome
            if "abrirFolha(" in linha and nome != "abrirFolha":
                m = re.search(r"case '[\w-]+': abrirFolha\((\w+)\)", linha)
                abrem.add(m.group(1) if m else nome)
        self.assertGreater(len(abrem), 30)
        daqui = " ".join(js for _, js in JANELAS)
        self.assertEqual(sorted(n for n in abrem if not re.search(rf"\b{n}\b", daqui) and n not in SEM_PE | OUTRAS), [])


# do fim do conteúdo (o último filho à vista) ao primeiro botão, e a linha em cima dos botões, no começo e no fim da rolagem
_MEDE = """async () => {
  const quadro = () => new Promise(r => requestAnimationFrame(() => requestAnimationFrame(r)));
  const f = [...document.querySelectorAll('#folhas > .folha')].pop(), c = f && f.querySelector('.folha-corpo'), p = f && f.querySelector('.folha-pe');
  if (!p) return null;
  // a cor da linha: "rgba(0, 0, 0, 0)" ou, no meio da animação, "oklab(0 0 0 / 0)", quando ela não aparece
  const linha = async y => { c.scrollTop = y; await quadro(); await quadro(); return !/[,/] 0\\)$/.test(getComputedStyle(p).borderTopColor); };
  const alto = c.scrollHeight - c.clientHeight, cima = await linha(0), baixo = await linha(alto);
  const fim = Math.max(...[...c.children].filter(e => e.getClientRects().length && e.getBoundingClientRect().height).map(e => e.getBoundingClientRect().bottom));
  const b = Math.min(...[...p.querySelectorAll('.btn')].filter(e => e.getClientRects().length).map(e => e.getBoundingClientRect().top));
  return { alto, cima, baixo, vao: Math.round(b - fim), pe: Math.round(innerHeight - p.getBoundingClientRect().bottom), fundo: getComputedStyle(p).backgroundColor === getComputedStyle(f).backgroundColor };
}"""


class _Janelas(Tela):
    def janela(self, js):
        self.js(f"(T.fecharFolha(true), T.S.lsel = null, {js}, true)")
        self.pg.wait_for_function("() => { const f = document.querySelector('#folhas > .folha.on'); return !!f && getComputedStyle(f).transform === 'none'; }")

    def medir(self):
        return self.pg.evaluate(_MEDE)


class TestAVista(_Janelas):
    def test_a_18_do_ultimo_campo_e_a_linha_so_com_mais_para_baixo(self):
        self.abrir(CASA, bens=BENS)
        rolam = 0
        for w, h in ((390, 844), (320, 568), (1280, 720)):
            self.pg.set_viewport_size({"width": w, "height": h})
            for nome, js in JANELAS:
                with self.subTest(nome, largura=w):
                    self.janela(js)
                    m = self.medir()
                    self.assertAlmostEqual(m["vao"], 18, delta=1, msg=str(m))
                    self.assertTrue(m["fundo"], m)
                    self.assertEqual((m["cima"], m["baixo"]), (m["alto"] > 1, False), m)  # a linha só com mais para baixo (1 px é o arredondamento)
                    rolam += m["alto"] > 1
        self.assertGreater(rolam, 30, "janelas compridas entre as medidas")
        self.pg.set_viewport_size({"width": self.LARGURA, "height": self.ALTURA})

    def test_a_conversa_como_era(self):
        self.abrir(CASA)
        self.js("(T.abrirChat(), true)")
        self.pg.wait_for_selector("#folhas .folha.on .ch-pe")
        self.assertTrue(self.js("!/[,/] 0\\)$/.test(getComputedStyle(document.querySelector('#folhas .folha-pe')).borderTopColor)"), "o campo de escrever com a linha dele")

    def test_a_tela_baixa_rola_inteira(self):
        """O celular deitado ou o teclado aberto: a janela rola inteira, com o título no alto e os botões no fim."""
        self.abrir(CASA)
        self.pg.set_viewport_size({"width": 740, "height": 360})
        try:
            self.janela("T.abrirLancamento(null, { tipo: 'despesa' })")
            m = self.js("""(() => { const f = document.querySelector('#folhas > .folha'), p = f.querySelector('.folha-pe'), c = f.querySelector('.folha-cab');
              const antes = p.getBoundingClientRect().top; f.scrollTop = 99999;
              const b = p.querySelector('.btn.pri').getBoundingClientRect(), t = c.getBoundingClientRect();
              return { fora: antes > innerHeight, botao: b.top > 0 && b.bottom <= innerHeight, titulo: Math.round(t.top - f.getBoundingClientRect().top), rola: T.rolaFolha(f) === f }; })()""")
            self.assertEqual(m, {"fora": True, "botao": True, "titulo": 0, "rola": True})
            # a janela que se desenha de novo (o toque numa escolha) continua onde estava
            self.js("(T.pintarFolha(), true)")
            self.assertGreater(self.js("document.querySelector('#folhas > .folha').scrollTop"), 200)
            self.assertEqual(self.js("(T.fecharFolha(true), T.abrirChat(), getComputedStyle(document.querySelector('#folhas > .folha')).overflowY)"), "visible", "a Conversa, não: a dela é a lista das mensagens")
        finally:
            self.pg.set_viewport_size({"width": self.LARGURA, "height": self.ALTURA})
        self.js("(T.fecharFolha(true), true)")
        self.janela("T.abrirLancamento(null, { tipo: 'despesa' })")
        self.assertTrue(self.js("T.rolaFolha(document.querySelector('#folhas > .folha')) === document.querySelector('#folhas .folha-corpo')"))

    AVISO = """(() => { const t = document.getElementById('toast').getBoundingClientRect(), bs = [...document.querySelectorAll('#folhas .folha-pe .btn')].map(b => b.getBoundingClientRect());
      return { alto: t.top < innerHeight / 2, cobre: bs.some(b => t.bottom > b.top && t.top < b.bottom && t.right > b.left && t.left < b.right) }; })()"""

    def test_o_aviso_nunca_cobre_os_botoes(self):
        self.abrir(CASA)
        try:
            for w, h, alto in ((390, 844, True), (320, 568, True), (1000, 700, False), (1280, 720, False), (1920, 1080, False)):
                self.pg.set_viewport_size({"width": w, "height": h})
                for js in ("T.abrirLancamento(null, { tipo: 'despesa' })", "T.abrirSenhaNova()"):
                    self.janela(js)
                    for acao in ("", ", { rotulo: 'Desfazer', fazer: () => {} }"):
                        with self.subTest(largura=w, js=js, acao=bool(acao)):
                            self.js(f"(T.toast('Lançamento salvo'{acao}), true)")
                            self.pg.wait_for_timeout(260)
                            self.assertEqual(self.js(self.AVISO), {"alto": alto, "cobre": False})
                self.js("(T.fecharFolha(true), T.toast('Lançamento salvo'), true)")
                self.pg.wait_for_function("() => !document.querySelector('#folhas > .folha')")
                self.assertFalse(self.js("document.getElementById('toast').getBoundingClientRect().top < innerHeight / 2"), "sem janela, embaixo como sempre")
        finally:
            self.pg.set_viewport_size({"width": self.LARGURA, "height": self.ALTURA})


if __name__ == "__main__":
    unittest.main()
