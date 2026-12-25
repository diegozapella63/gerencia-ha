"""A tela da leitura por IA, da câmera (Digitalizar com IA) e do Falar, testada como quem usa: toca, escolhe, confere.

Roda o app.js de verdade num Chromium (base em tests/tela_base.py: prévia, relógio parado em 02/11/2026 10:00, 390 px).
Para ser rápido e exato, cada teste troca por falsos (em setUp) o que depende do Home Assistant e do aparelho:
  - a IA (api.iaLer): guarda o que foi enviado em window.__ia.pedidos e responde window.__ia.resp (ou o erro __ia.erro);
    com __ia.segura, só responde quando o teste chama soltar_ia(), para ver a tela "lendo";
  - a fala para texto (api.vozTexto), do mesmo jeito, em window.__voz;
  - o microfone (a classe Gravador): quantos segundos e quantas amostras "gravou", em window.__grav;
  - a câmera (navigator.mediaDevices.getUserMedia): um vídeo de um canvas, sem permissão ou com erro, em window.__cam;
  - guardar imagem (api.foto), em window.__fotos.
As funções puras da IA (prepararRevisaoCaixa, aplicarIACaixa, aplicarIAInvest, iaPago, difSaldo, donoDe...) já estão
em tests/test_tela.py; aqui fica o que aparece na tela e o que é gravado depois de tocar nos botões.

Um teste marcado com @unittest.expectedFailure e "BUG:" descreve o comportamento certo (DOCS.md, AGENTS.md) que o app
ainda não tem. Dados sempre inventados (Ana, Beto, Carla, Banco Azul...).
"""
import os
import unittest

from tests.base import RAIZ, iniciar_playwright
from tests.tela_base import Tela, base, BANCOS, INDEX, sync_playwright

JPG = os.path.join(RAIZ, "tests", "e2e", "fixtures", "print.jpg")
PDF = os.path.join(RAIZ, "tests", "e2e", "fixtures", "recibo-teste.pdf")

IA_DESLIGADA = {"corrigir": True, "ia": False}

# investimentos sem rendimento (o valor de hoje é o valor informado: as contas da tela ficam exatas)
CDB = {"id": "cdb-azul", "nome": "CDB Azul", "banco": "b-azul", "valor": 1000, "indexador": "parado", "tipo": "cdb", "data_valor": "2026-11-01", "titular": "meu"}
RESERVA = {"id": "res-verde", "nome": "Reserva Verde", "banco": "b-verde", "valor": 2000, "indexador": "parado", "tipo": "caixinha", "data_valor": "2026-11-01", "titular": "meu"}
CARLA = {"id": "poup-carla", "nome": "Poupança da Carla", "banco": "b-verde", "valor": 500, "indexador": "parado", "tipo": "poupanca",
         "data_valor": "2026-10-01", "titular": "terceiros", "terceiro": "Carla"}
BETO = {"id": "cdb-beto", "nome": "CDB do Beto", "banco": "b-azul", "valor": 700, "indexador": "parado", "tipo": "cdb",
        "data_valor": "2026-10-01", "titular": "terceiros", "terceiro": "Beto"}


def gasto(descricao, valor, **kw):
    """Um lançamento como a IA devolve."""
    it = {"tipo": "despesa", "descricao": descricao, "valor": valor, "data": "2026-11-01", "categoria": "c-mercado",
          "parcela_atual": 0, "parcelas_total": 0, "cartao": False, "banco": "", "situacao": "feito", "confianca": "alta"}
    it.update(kw)
    return it


def recebido(descricao, valor, **kw):
    return gasto(descricao, valor, **dict({"tipo": "receita", "categoria": "c-reembolso"}, **kw))


def inv(nome, valor, **kw):
    """Um investimento como a IA devolve."""
    it = {"nome": nome, "banco": "", "tipo": "cdb", "valor": valor, "aplicado": 0, "data_valor": "2026-11-02", "indexador": "cdi_pct",
          "taxa": 100, "vencimento": "", "liquidez": "vencimento", "existente": "", "confianca": "alta"}
    it.update(kw)
    return it


FEIRA = gasto("Feira do bairro", 45, data="2026-11-01", categoria="c-mercado")
PIX = recebido("Pix do Beto", 150, data="2026-11-02", categoria="c-reembolso")

# um recibo de pagamento inventado: bruto 5.000, INSS 11%, IR 6% e um plano de saúde de 250 (líquido 3.900)
HOLERITE = {"data": "2026-11-05", "creditos": [{"descricao": "Salário base", "valor": 5000}],
            "debitos": [{"descricao": "INSS", "valor": 550, "tipo": "imposto"}, {"descricao": "Imposto de renda", "valor": 300, "tipo": "imposto"},
                        {"descricao": "Plano de saúde", "valor": 250, "tipo": "saude"}],
            "total_creditos": 5000, "total_debitos": 1100, "liquido": 3900}

_FALSOS = r"""async () => {
  const T = window.GERENCIA_TESTE;
  if (!window.__apiOrig) window.__apiOrig = Object.assign({}, T.api);
  Object.assign(T.api, window.__apiOrig);
  (window.__camIv || []).forEach(clearInterval); window.__camIv = [];
  // responde no próximo giro ou, com segura, quando o teste chamar soltar()
  const responder = (q, fim) => new Promise((ok, erro) => {
    const ir = () => { try { ok(fim()); } catch (e) { erro(e); } };
    if (q.segura) q.soltar = ir; else setTimeout(ir, 0);
  });
  // erro: a próxima leitura falha com este texto; com codigo, como o servidor manda (ex.: senha_pdf, PDF com senha);
  // erros: uma lista de [texto, codigo], um para cada leitura, em ordem (depois deles, a resposta)
  const ia = window.__ia = { pedidos: [], resp: { lancamentos: [], investimentos: [] }, erro: '', codigo: '', erros: [], segura: false, soltar: null };
  T.api.iaLer = c => { ia.pedidos.push(JSON.parse(JSON.stringify(c))); return responder(ia, () => {
    const [msg, codigo] = ia.erros.length ? ia.erros.shift() : [ia.erro, ia.codigo];
    if (msg) throw Object.assign(new Error(msg), codigo ? { codigo } : {});
    return JSON.parse(JSON.stringify(ia.resp)); }); };
  const voz = window.__voz = { pedidos: [], texto: 'gastei 45 no mercado hoje', erro: '', segura: false, soltar: null };
  T.api.vozTexto = pcm => { voz.pedidos.push(pcm.length); return responder(voz, () => { if (voz.erro) throw new Error(voz.erro); return { texto: voz.texto, nome: 'Home Assistant Cloud' }; }); };
  const fotos = window.__fotos = [];
  T.api.foto = async jpg => { fotos.push(jpg); return { arquivo: 'foto-' + fotos.length + '.jpg' }; };
  const grav = window.__grav = { seg: 3, n: 3 * 16000, iniciou: 0, parou: 0, cancelou: 0 };
  T.Gravador = class { constructor(f) { this.f = f; } async start() { grav.iniciou++; } segundos() { return grav.seg; }
    stop() { grav.parou++; return new Int16Array(grav.n); } cancel() { grav.cancelou++; } };
  const cam = window.__cam = { modo: 'ok', luz: false, luzes: [], pedidos: [], trilhas: [] };
  if (navigator.mediaDevices) navigator.mediaDevices.getUserMedia = async c => {
    cam.pedidos.push(JSON.parse(JSON.stringify(c)));
    const erro = n => Object.assign(new Error(n), { name: n });
    if (!c.video) throw erro('NotFoundError');
    if (cam.modo !== 'ok') throw erro(cam.modo);
    const cv = document.createElement('canvas'); cv.width = 64; cv.height = 48;
    const g = cv.getContext('2d'); g.fillStyle = '#2a6'; g.fillRect(0, 0, 64, 48);
    const s = cv.captureStream(25), tr = s.getVideoTracks()[0];
    window.__camIv.push(setInterval(() => { g.fillStyle = '#' + (0x100000 + Math.floor(Math.random() * 0xefffff)).toString(16); g.fillRect(0, 0, 8, 8); }, 40));
    if (cam.luz) { tr.getCapabilities = () => ({ torch: true }); tr.applyConstraints = async k => { cam.luzes.push(k.advanced[0].torch); }; }
    cam.trilhas.push(tr);
    return s;
  };
  T.S.voz = { pronta: true, nome: 'Home Assistant Cloud', selecionada: '', opcoes: [
    { id: 'stt.home_assistant_cloud', nome: 'Home Assistant Cloud', idioma: 'pt-BR', preferido: true },
    { id: 'stt.google_ai_stt', nome: 'Google AI STT', idioma: 'pt-BR', preferido: false }] };
  T.S.usoSel = null;
  return true;
}"""

# uma imagem (feita num canvas) ou um PDF, colados (Ctrl+V) ou soltos (arrastar) na janela de cima
_SOLTAR = r"""async (a) => {
  let f;
  if (a.tipo === 'pdf') f = new File(['%PDF-1.4\n% fatura inventada\n%%EOF\n'], a.nome, { type: 'application/pdf' });
  else {
    const cv = document.createElement('canvas'); cv.width = 40; cv.height = 30;
    const g = cv.getContext('2d'); g.fillStyle = '#c33'; g.fillRect(0, 0, 40, 30);
    f = new File([await new Promise(r => cv.toBlob(r, 'image/png'))], a.nome, { type: 'image/png' });
  }
  const dt = new DataTransfer(); dt.items.add(f);
  if (a.como === 'colar') (document.activeElement || document.body).dispatchEvent(new ClipboardEvent('paste', { clipboardData: dt, bubbles: true, cancelable: true }));
  else {
    const alvo = document.querySelector('#folhas .folha');
    alvo.dispatchEvent(new DragEvent('dragover', { dataTransfer: dt, bubbles: true, cancelable: true }));
    alvo.dispatchEvent(new DragEvent('drop', { dataTransfer: dt, bubbles: true, cancelable: true }));
  }
  return true;
}"""


def _limpo(t):
    return " ".join(str(t or "").replace("\xa0", " ").split())


# Um Chromium só para o arquivo todo (cada classe abre a sua página, num contexto novo): bem mais rápido que um por classe.
_NAV = {}


def setUpModule():
    if sync_playwright:
        _NAV["pw"] = iniciar_playwright()
        _NAV["b"] = _NAV["pw"].chromium.launch()


def tearDownModule():
    if _NAV:
        _NAV.pop("b").close()
        _NAV.pop("pw").stop()


class TelaIA(Tela):
    """Base desta área: a página como na Tela (tests/tela_base.py), os falsos da IA, da fala, do microfone e da câmera, e ajudantes.
    INICIO: um script a mais que roda antes do app (por exemplo, para fingir que não há https)."""
    INICIO = ""

    @classmethod
    def setUpClass(cls):
        cls.pw, cls.b = _NAV["pw"], _NAV["b"]
        # "reduzir movimento" do aparelho: as janelas abrem sem animação (o app respeita) e os toques não esperam o fim dela
        cls.ctx = cls.b.new_context(timezone_id="America/Sao_Paulo", locale="pt-BR", viewport={"width": cls.LARGURA, "height": cls.ALTURA}, reduced_motion="reduce")
        cls.pg = cls.ctx.new_page()
        cls.pg.set_default_timeout(5000)
        cls.erros = []
        cls.pg.on("pageerror", lambda e: cls.erros.append(str(e)))
        cls.pg.clock.set_fixed_time("2026-11-02T10:00:00-03:00")
        cls.pg.add_init_script("window.GERENCIA_DEMO = true; window.GERENCIA_TESTE = true;" + cls.INICIO)
        cls.pg.goto(INDEX)
        cls.pg.wait_for_function("window.GERENCIA_TESTE && window.GERENCIA_TESTE.S && window.GERENCIA_TESTE.S.d")
        cls.pg.evaluate("window.__UI0 = JSON.stringify(window.GERENCIA_TESTE.S.ui)")

    @classmethod
    def tearDownClass(cls):
        cls.ctx.close()

    def setUp(self):
        self.pg.evaluate(_FALSOS)

    def abrir(self, d=None, ui=None, bens=None):
        super().abrir(d, ui, bens)
        # a janela do teste anterior some na hora (o app tira o fundo escuro dela 240 ms depois, e ele seguraria o primeiro toque)
        self.js("(T.FOLHA || (document.getElementById('folhas').innerHTML = ''), true)")

    # ---- os falsos
    def responder(self, lanc=(), invs=()):
        """O que a IA vai responder na próxima leitura."""
        self.js("(window.__ia.resp = a, true)", {"lancamentos": list(lanc), "investimentos": list(invs), "entidade": "simulada"})

    def segurar_ia(self):
        self.js("(window.__ia.segura = true)")

    def soltar_ia(self):
        self.js("(window.__ia.segura = false, window.__ia.soltar(), true)")
        self.esperar_ia()

    def pedidos(self):
        """O que a tela mandou para a IA, em ordem."""
        return self.js("window.__ia.pedidos")

    def esperar_ia(self):
        """Espera a IA (ou a fala para texto) responder e a tela se redesenhar."""
        self.pg.wait_for_function("() => { const s = window.GERENCIA_TESTE.IAS; return !s || !['lendo', 'transcrevendo'].includes(s.etapa); }")
        self.esperar()

    # ---- caminhos da tela
    def ler_com_ia(self):
        """Início › Adicionar › Ler com IA."""
        self.clicar('#nav [data-a="novo"]')
        self.clicar('#folhas .op[data-a="ia"]')

    def nova_despesa(self):
        """Caixa › Adicionar: a Nova despesa, com os quadrinhos da IA no alto."""
        self.ir("caixa")
        self.clicar('#nav [data-a="novo"]')

    def novo_investimento(self):
        self.ir("investimentos")
        self.clicar('#nav [data-a="novo"]')

    def colar_e_ler(self, texto):
        self.preencher("#ia-txt", texto)
        self.clicar('#folhas [data-a="ia-ler"]')
        self.esperar_ia()

    def ler(self, lanc=(), invs=(), texto="mensagem do WhatsApp"):
        """Ler com IA uma mensagem colada, com esta resposta da IA, até a conferência."""
        self.responder(lanc, invs)
        self.ler_com_ia()
        self.colar_e_ler(texto)

    def salvar_ia(self):
        """O botão da conferência (Lançar, Salvar, Atualizar): espera gravar e fechar."""
        self.clicar('#folhas [data-a="ia-salvar"]')
        self.pg.wait_for_function("() => !window.GERENCIA_TESTE.IAS")
        self.esperar()

    def galeria(self, sel):
        """Toca num botão que abre a galeria do aparelho; devolve a escolha de arquivo aberta."""
        with self.pg.expect_file_chooser() as fc:
            self.pg.locator(sel).first.click()
        return fc.value

    def escolher(self, sel, arquivo):
        self.galeria(sel).set_files(arquivo)

    def soltar_arquivo(self, como, tipo, nome):
        """Cola (como='colar') ou solta (como='soltar') uma imagem ('png') ou um PDF ('pdf') na janela."""
        self.pg.evaluate(_SOLTAR, {"como": como, "tipo": tipo, "nome": nome})

    def camera_ao_vivo(self):
        self.pg.wait_for_function("() => { const v = document.querySelector('#camera video'); const C = window.GERENCIA_TESTE.CAM;"
                                  " return v && v.videoWidth > 0 && C && C.status === 'ao-vivo'; }")
        self.esperar()

    def fotografar(self, n):
        for _ in range(n):
            self.clicar('#camera [data-a="cam-foto"]')

    def esperar_gravando(self):
        self.pg.wait_for_function("() => { const s = window.GERENCIA_TESTE.IAS; return s && s.etapa === 'voz' && s.rec === 'on'; }")
        self.esperar()

    # ---- leitura da tela
    def desligado(self, sel):
        return self.js("document.querySelector(a).disabled", sel)

    def quadrinhos(self):
        return [_limpo(t) for t in self.textos("#folhas .imp-tile")]

    def nomes(self):
        return [_limpo(t) for t in self.textos("#folhas .ia-item-t b")]

    def detalhes(self):
        return [_limpo(t) for t in self.textos("#folhas .ia-item-t span")]

    def botao_salvar(self):
        return _limpo(self.texto('#folhas [data-a="ia-salvar"]'))

    def lancamentos(self, *campos):
        return [tuple(l.get(c) for c in campos) for l in self.dados()["lancamentos"]]


# ---------------------------------------------------------------------------------------------------------------
class TestJanelaLerComIA(TelaIA):
    """Ler com IA (Início › Adicionar): as opções, o que vai para a IA e o que aparece enquanto ela lê."""

    def test_abre_com_arquivo_camera_falar_e_campo_de_texto(self):
        self.abrir(base(bancos=BANCOS))
        self.ler_com_ia()
        self.assertEqual(self.folha(), "Ler com IA")
        self.assertEqual([_limpo(b) for b in self.textos("#folhas .ia-arq .btn")], ["Fatura, print, foto ou PDF", "Digitalizar com IA", "Falar"])
        self.assertEqual(self.conta("#folhas #ia-txt"), 1, "campo para colar o texto")
        # 1.156.0 (o dono, com o texto embaixo do campo: "tirar esse comentário no ler com ia do gerencia")
        self.assertEqual(self.conta("#folhas .campo:has(> #ia-txt) .ajuda"), 0, "sem o texto de ajuda embaixo do campo")
        self.assertNotIn("Dá para colar um print aqui", self.texto("#folhas"))
        self.assertTrue(self.desligado('#folhas [data-a="ia-ler"]'), "sem texto nem arquivo, Ler com IA fica desligado")

    def test_mensagem_colada_vai_para_a_ia_sem_anexo(self):
        self.abrir(base(bancos=BANCOS))
        self.ler([FEIRA], texto="gastei 45 na feira")
        self.assertEqual(self.pedidos(), [{"modo": "auto", "dica": "caixa", "texto": "gastei 45 na feira"}],
                         "a IA separa sozinha (modo auto), só com o texto")

    def test_enquanto_le_mostra_lendo_sem_botoes(self):
        self.abrir(base(bancos=BANCOS))
        self.responder([FEIRA])
        self.segurar_ia()
        self.ler_com_ia()
        self.preencher("#ia-txt", "gastei 45 na feira")
        self.clicar('#folhas [data-a="ia-ler"]')
        self.assertEqual(self.folha(), "Lendo com IA")
        self.assertIn("Lendo o texto com a IA do Home Assistant…", self.folha_texto())
        self.assertEqual(self.conta("#folhas .folha-pe"), 0, "sem botões enquanto a IA lê")
        self.soltar_ia()
        self.assertEqual(self.folha(), "Conferir lançamentos", "quando a IA responde, vem a conferência")

    def test_imagem_escolhida_vai_como_anexo_jpeg(self):
        self.abrir(base(bancos=BANCOS))
        self.responder([FEIRA])
        self.ler_com_ia()
        self.escolher('#folhas [data-a="ia-arq"]', JPG)
        self.pg.wait_for_selector("#folhas .ia-prev")
        self.assertEqual((self.texto("#folhas .ia-prev b"), self.texto("#folhas .ia-prev small")), ("print.jpg", "Imagem"))
        self.clicar('#folhas [data-a="ia-ler"]')
        self.esperar_ia()
        p = self.pedidos()[0]
        self.assertEqual((p["modo"], p["dica"], p["texto"]), ("auto", "caixa", ""))
        self.assertTrue(p["anexo"]["b64"].startswith("data:image/jpeg;base64,"), "a imagem vai em JPEG")
        self.assertNotIn("anexos", p, "uma imagem só: um anexo")

    def test_pdf_escolhido_vai_como_pdf(self):
        self.abrir(base(bancos=BANCOS))
        self.responder([FEIRA])
        self.segurar_ia()
        self.ler_com_ia()
        self.escolher('#folhas [data-a="ia-arq"]', PDF)
        self.pg.wait_for_selector("#folhas .ia-prev")
        self.assertEqual(self.texto("#folhas .ia-prev small"), "PDF")
        self.clicar('#folhas [data-a="ia-ler"]')
        self.assertIn("Lendo o PDF", self.folha_texto())
        self.soltar_ia()
        self.assertTrue(self.pedidos()[0]["anexo"]["b64"].startswith("data:application/pdf;base64,"), "o PDF vai como PDF, sem virar imagem")

    def test_erro_da_ia_aparece_e_a_mensagem_continua_la(self):
        self.abrir(base(bancos=BANCOS))
        self.js("(window.__ia.erro = 'A IA do Home Assistant não respondeu.', true)")
        self.ler_com_ia()
        self.colar_e_ler("gastei 45 na feira")
        self.assertEqual(self.folha(), "Ler com IA", "volta para a entrada")
        self.assertEqual(self.texto("#folhas .msg-erro"), "Não consegui ler. A IA do Home Assistant não respondeu.")
        self.assertEqual(self.pg.input_value("#ia-txt"), "gastei 45 na feira", "o texto não se perde")

    def test_ia_que_nao_acha_nada_explica(self):
        self.abrir(base(bancos=BANCOS))
        self.ler([], [], texto="bom dia")
        self.assertEqual(self.folha(), "Ler com IA")
        self.assertEqual(self.texto("#folhas .msg-erro"), "A IA não encontrou gasto, recebimento, conta nem investimento. Tente outra imagem ou cole o texto.")

    def test_ia_que_nao_esta_pronta_avisa_onde_ver(self):
        """O aviso leva aonde a IA do Home Assistant fica hoje (até a 1.26 dizia "Mais > IA do Home Assistant", que não existe mais)."""
        self.abrir(base(bancos=BANCOS))
        self.js("(T.S.ia = { pronta: false, motivo: 'Nenhuma IA configurada no Home Assistant.', entidades: [] }, true)")
        self.ler_com_ia()
        self.assertEqual(_limpo(self.texto("#folhas .aviso-fixo")), "Nenhuma IA configurada no Home Assistant. Veja em Mais › Configurações › Integrações.")
        self.clicar('#folhas .folha-cab [data-a="fechar"]')
        self.ir_mais("config", "integracoes")
        self.assertEqual(self.conta("#ia .linha-sw"), 1, "e lá está a IA do Home Assistant")


# ---------------------------------------------------------------------------------------------------------------
class TestSenhaDoPdf(TelaIA):
    """PDF com senha: quando nenhuma senha cadastrada abre, o servidor responde codigo senha_pdf e a janela pede a
    senha (com o cursor nela) e oferece guardar para as próximas faturas."""

    def pdf_com_senha(self, *erros):
        """Escolhe um PDF no Ler com IA e lê; o servidor (falso) responde estes erros, um por leitura, e depois lê."""
        self.abrir(base(bancos=BANCOS))
        self.responder([FEIRA])
        self.js("(window.__ia.erros = a, true)", [list(e) for e in erros])
        self.ler_com_ia()
        self.escolher('#folhas [data-a="ia-arq"]', PDF)
        self.pg.wait_for_selector("#folhas .ia-prev")
        self.clicar('#folhas [data-a="ia-ler"]')
        self.esperar_ia()

    def test_pede_a_senha_com_o_cursor_nela(self):
        self.pdf_com_senha(("Este PDF tem senha.", "senha_pdf"))
        self.assertEqual(self.folha(), "Ler com IA", "continua na entrada, com o PDF escolhido")
        self.assertEqual(self.texto("#folhas .ia-prev b"), "recibo-teste.pdf")
        self.assertEqual(self.texto("#folhas .msg-erro"), "Este PDF tem senha.", "o aviso do servidor, sem o Não consegui ler")
        self.pg.wait_for_function("document.activeElement && document.activeElement.id === 'ia-senha'")
        self.assertEqual(self.texto('#folhas label[for="ia-senha"]'), "Senha do PDF")
        self.assertIn("Guardar para as próximas faturas", self.folha_texto())
        self.assertEqual(self.js("document.querySelector('#folhas [data-a=\"ias-guardar\"]').classList.contains('on')"), True, "guardar vem ligado")

    def test_a_senha_digitada_vai_junto_com_o_nome_do_arquivo(self):
        self.pdf_com_senha(("Este PDF tem senha.", "senha_pdf"))
        self.preencher("#ia-senha", " 12345 ")
        self.clicar('#folhas [data-a="ia-ler"]')
        self.esperar_ia()
        p = self.pedidos()
        self.assertNotIn("senha", p[0], "a primeira leitura vai sem senha (o servidor tenta as cadastradas)")
        self.assertEqual((p[1]["senha"], p[1]["guardar_senha"], p[1]["nome_arquivo"]), ("12345", True, "recibo-teste.pdf"))
        self.assertTrue(p[1]["anexo"]["b64"].startswith("data:application/pdf;base64,"), "o mesmo PDF de novo")
        self.assertEqual(self.folha(), "Conferir lançamentos", "com a senha certa, lê")
        self.assertTrue(self.js("T.S.senhas === undefined"), "a lista das senhas é pedida de novo (a nova entrou)")

    def test_sem_guardar_a_senha_vai_so_desta_vez(self):
        self.pdf_com_senha(("Este PDF tem senha.", "senha_pdf"))
        self.clicar('#folhas [data-a="ias-guardar"]')
        self.assertFalse(self.js("document.querySelector('#folhas [data-a=\"ias-guardar\"]').classList.contains('on')"))
        self.preencher("#ia-senha", "12345")
        self.clicar('#folhas [data-a="ia-ler"]')
        self.esperar_ia()
        self.assertEqual(self.pedidos()[1]["guardar_senha"], False)

    def test_senha_errada_avisa_e_o_aviso_sai_ao_digitar(self):
        self.pdf_com_senha(("Este PDF tem senha.", "senha_pdf"), ("Senha errada para este PDF.", "senha_pdf"))
        self.preencher("#ia-senha", "000")
        self.clicar('#folhas [data-a="ia-ler"]')
        self.esperar_ia()
        self.assertEqual(self.texto("#folhas .msg-erro"), "Senha errada para este PDF.")
        self.assertEqual(self.pg.input_value("#ia-senha"), "000", "a senha digitada continua lá para corrigir")
        self.digitar("#ia-senha", "1")
        self.assertEqual(self.conta("#folhas .msg-erro"), 0, "ao digitar, o aviso sai")
        self.assertEqual(self.js("document.activeElement.id"), "ia-senha", "sem perder o cursor")

    def test_sem_senha_digitada_le_de_novo_sem_senha(self):
        self.pdf_com_senha(("Este PDF tem senha.", "senha_pdf"))
        self.clicar('#folhas [data-a="ia-ler"]')
        self.esperar_ia()
        self.assertNotIn("senha", self.pedidos()[1], "campo vazio: nada de senha")

    def test_trocar_o_pdf_esquece_a_senha(self):
        self.pdf_com_senha(("Este PDF tem senha.", "senha_pdf"))
        self.preencher("#ia-senha", "12345")
        self.clicar('#folhas [data-a="ia-arq-rm"]')
        self.assertEqual((self.conta("#ia-senha"), self.conta("#folhas .msg-erro")), (0, 0), "sem o PDF, some o campo e o aviso")
        self.escolher('#folhas [data-a="ia-arq"]', PDF)
        self.pg.wait_for_selector("#folhas .ia-prev")
        self.assertEqual(self.conta("#ia-senha"), 0, "o PDF novo começa sem pedir a senha")

    def test_outro_erro_continua_como_antes(self):
        self.pdf_com_senha(("A IA do Home Assistant não respondeu.", ""))
        self.assertEqual(self.texto("#folhas .msg-erro"), "Não consegui ler. A IA do Home Assistant não respondeu.")
        self.assertEqual(self.conta("#ia-senha"), 0, "só o erro de senha pede a senha")

    def test_na_fatura_da_nova_despesa_tambem_pede(self):
        self.abrir(base(bancos=BANCOS))
        self.responder([FEIRA])
        self.js("(window.__ia.erros = [['Nenhuma das senhas cadastradas abre este PDF.', 'senha_pdf']], true)")
        self.nova_despesa()
        self.escolher('#folhas [data-a="ia-de"][data-ini="arquivo"]', PDF)
        self.pg.wait_for_selector("#folhas .ia-prev")
        self.clicar('#folhas [data-a="ia-ler"]')
        self.esperar_ia()
        self.assertEqual(self.folha(), "Escolher fotos ou PDF")
        self.assertEqual(self.texto("#folhas .msg-erro"), "Nenhuma das senhas cadastradas abre este PDF.")
        self.preencher("#ia-senha", "12345")
        self.clicar('#folhas [data-a="ia-ler"]')
        self.esperar_ia()
        self.assertEqual(self.pedidos()[1]["senha"], "12345")
        self.assertEqual(self.folha(), "Conferir lançamentos")


# ---------------------------------------------------------------------------------------------------------------
class TestQuadrinhos(TelaIA):
    """Os quadrinhos do alto da Nova despesa e do Novo investimento: cada um abre só aquilo."""

    def test_nova_despesa_tem_os_quatro_quadrinhos(self):
        self.abrir(base(bancos=BANCOS))
        self.nova_despesa()
        self.assertEqual(self.folha(), "Nova despesa")
        self.assertEqual(self.quadrinhos(), ["Colar mensagem", "Escolher fotos ou PDF", "Digitalizar com IA", "Falar"],
                         "com https e fala para texto, nenhum aviso nos quadrinhos")

    def test_novo_investimento_tem_imagem_ou_print_e_atualizar_saldos(self):
        self.abrir(base(bancos=BANCOS, investimentos=[CDB]))
        self.novo_investimento()
        self.assertEqual(self.folha(), "Novo investimento")
        self.assertEqual(self.quadrinhos(), ["Colar mensagem", "Escolher fotos", "Digitalizar com IA", "Falar"])
        self.assertEqual(_limpo(self.texto("#folhas .imp-saldos")), "Atualizar vários investimentos")

    def test_colar_mensagem_abre_so_o_campo_da_mensagem(self):
        self.abrir(base(bancos=BANCOS))
        self.nova_despesa()
        self.clicar('#folhas [data-a="ia-de"][data-ini="texto"]')
        self.assertEqual(self.folha(), "Colar mensagem")
        self.assertEqual(self.conta('#folhas [data-a="ia-arq"], #folhas [data-a="ia-cam"], #folhas [data-a="ia-falar"]'), 0, "sem imagem, câmera nem Falar")
        self.pg.wait_for_function("() => document.activeElement && document.activeElement.id === 'ia-txt'")  # o teclado já abre no campo

    def test_do_novo_investimento_so_vem_investimentos_e_nada_vai_para_o_caixa(self):
        self.abrir(base(bancos=BANCOS, investimentos=[CDB]))
        self.responder([gasto("Taxa de custódia", 12)], [inv("LCI Verde", 2000, banco="Banco Verde", tipo="lci", taxa=95)])
        self.novo_investimento()
        self.clicar('#folhas [data-a="ia-de"][data-ini="texto"]')
        self.colar_e_ler("2.000 na LCI do Banco Verde")
        p = self.pedidos()[0]
        self.assertEqual((p["dica"], p.get("so_invest")), ("invest", True), "a IA só procura investimentos")
        self.assertEqual(self.folha(), "Conferir investimentos")
        self.assertEqual(self.conta('#folhas [data-a="ia-marca"]'), 0, "nenhum lançamento para conferir")
        self.salvar_ia()
        d = self.dados()
        self.assertEqual(d["lancamentos"], [], "nada vai para o caixa")
        self.assertEqual([i["nome"] for i in d["investimentos"]], ["CDB Azul", "LCI Verde"])

    def test_fatura_print_ou_foto_abre_a_galeria_sem_trocar_a_janela(self):
        self.abrir(base(bancos=BANCOS))
        self.nova_despesa()
        escolha = self.galeria('#folhas [data-a="ia-de"][data-ini="arquivo"]')
        self.assertEqual((self.folha(), self.niveis()), ("Nova despesa", 1), "com a galeria aberta, a Nova despesa continua")
        escolha.set_files(JPG)
        self.pg.wait_for_selector("#folhas .ia-prev")
        self.assertEqual((self.folha(), self.niveis()), ("Escolher fotos ou PDF", 2), "escolheu: a leitura abre por cima da Nova despesa")

    def test_colar_imagem_na_nova_despesa_abre_a_leitura_com_ela(self):
        self.abrir(base(bancos=BANCOS))
        self.nova_despesa()
        self.soltar_arquivo("colar", "png", "colada.png")
        self.pg.wait_for_selector("#folhas .ia-prev")
        self.assertEqual((self.folha(), self.niveis()), ("Escolher fotos ou PDF", 2))
        self.assertEqual(self.texto("#folhas .ia-prev b"), "colada.png")

    def test_soltar_pdf_no_novo_investimento_abre_imagem_ou_print(self):
        """No computador: arrastar o PDF para a janela."""
        self.abrir(base(bancos=BANCOS, investimentos=[CDB]))
        self.novo_investimento()
        self.soltar_arquivo("soltar", "pdf", "extrato.pdf")
        self.pg.wait_for_selector("#folhas .ia-prev")
        self.assertEqual((self.folha(), self.niveis()), ("Escolher fotos", 2))
        self.assertEqual((self.texto("#folhas .ia-prev b"), self.texto("#folhas .ia-prev small")), ("extrato.pdf", "PDF"))


# ---------------------------------------------------------------------------------------------------------------
class TestVoltarParaANovaDespesa(TelaIA):
    """Escolher fotos ou PDF e Falar, abertos da Nova despesa (ou do Novo investimento), voltam para ela. O X, o Cancelar,
    o que foi digitado e o salvar que fecha tudo, a partir do Colar mensagem, estão em test_tela_mais.py (TestNavegacao)."""

    def abrir_fatura(self):
        self.nova_despesa()
        self.escolher('#folhas [data-a="ia-de"][data-ini="arquivo"]', JPG)
        self.pg.wait_for_selector("#folhas .ia-prev")
        self.assertEqual(self.folha(), "Escolher fotos ou PDF")

    def test_voltar_do_celular_na_fatura_volta_para_a_nova_despesa(self):
        self.abrir(base(bancos=BANCOS))
        self.abrir_fatura()
        self.voltar()
        self.assertEqual((self.folha(), self.niveis()), ("Nova despesa", 1))

    def test_x_no_falar_volta_para_o_novo_investimento_e_para_de_gravar(self):
        self.abrir(base(bancos=BANCOS))
        self.novo_investimento()
        self.clicar('#folhas [data-a="ia-de"][data-ini="voz"]')
        self.esperar_gravando()
        self.assertEqual(self.folha(), "Falar")
        self.clicar('#folhas .folha-cab [data-a="fechar"]')
        self.assertEqual((self.folha(), self.niveis()), ("Novo investimento", 1))
        self.assertEqual(self.js("window.__grav.cancelou"), 1, "o microfone para de gravar")


# ---------------------------------------------------------------------------------------------------------------
class TestCamera(TelaIA):
    """Digitalizar com IA: a câmera aqui dentro, até 4 páginas, e o Pronto já lê."""

    def abrir_camera(self):
        self.nova_despesa()
        self.clicar('#folhas [data-a="ia-de"][data-ini="camera"]')

    def test_abre_a_camera_de_tras_ao_vivo(self):
        self.abrir(base(bancos=BANCOS))
        self.abrir_camera()
        self.camera_ao_vivo()
        self.assertEqual(self.texto("#camera .cam-titulo"), "Digitalizar com IA")
        self.assertEqual(self.texto("#camera .cam-dica"), "Enquadre a fatura, a nota ou a lista e toque no botão")
        self.assertTrue(self.desligado('#camera [data-a="cam-pronto"]'), "sem foto, Pronto fica desligado")
        pedido = self.js("window.__cam.pedidos[0]")
        self.assertEqual((pedido["audio"], pedido["video"]["facingMode"]), (False, {"ideal": "environment"}), "a câmera de trás, sem som")

    def test_cada_foto_conta_uma_pagina(self):
        self.abrir(base(bancos=BANCOS))
        self.abrir_camera()
        self.camera_ao_vivo()
        self.fotografar(2)
        self.assertEqual(self.texto("#camera .cam-dica"), "2 páginas. Fotografe outra ou toque em Pronto.")
        self.assertEqual(self.texto("#camera .cam-pronto"), "Pronto (2)")
        self.assertEqual(self.conta("#camera .cam-fotos img"), 2)

    def test_no_maximo_quatro_paginas(self):
        self.abrir(base(bancos=BANCOS))
        self.abrir_camera()
        self.camera_ao_vivo()
        self.fotografar(4)
        self.assertTrue(self.desligado('#camera [data-a="cam-foto"]'), "na quarta, o botão de fotografar desliga")
        self.assertEqual(self.texto("#camera .cam-dica"), "4 páginas. Toque em Pronto.")
        self.js("T.camFoto()")
        self.assertEqual(self.js("T.CAM.fotos.length"), 4, "não passa de 4")
        self.assertEqual((self.conta("#camera .cam-fotos img"), self.texto("#camera .cam-fotos span")), (3, "+1"), "as 3 últimas e quantas mais")

    def test_pronto_manda_as_paginas_numa_leitura_so(self):
        self.abrir(base(bancos=BANCOS))
        self.responder([FEIRA])
        self.abrir_camera()
        self.camera_ao_vivo()
        self.fotografar(3)
        self.clicar('#camera [data-a="cam-pronto"]')
        self.esperar_ia()
        ps = self.pedidos()
        self.assertEqual(len(ps), 1, "uma leitura só")
        self.assertEqual(len(ps[0]["anexos"]), 3, "as 3 páginas juntas")
        self.assertTrue(all(a["b64"].startswith("data:image/jpeg;base64,") for a in ps[0]["anexos"]))
        self.assertNotIn("anexo", ps[0])

    def test_pronto_fecha_a_camera_e_mostra_a_conferencia_sobre_a_nova_despesa(self):
        self.abrir(base(bancos=BANCOS))
        self.responder([FEIRA])
        self.abrir_camera()
        self.camera_ao_vivo()
        self.fotografar(1)
        self.clicar('#camera [data-a="cam-pronto"]')
        self.esperar_ia()
        self.assertEqual(self.conta("#camera"), 0)
        self.assertEqual(self.js("window.__cam.trilhas[0].readyState"), "ended", "a câmera desliga")
        self.assertEqual((self.folha(), self.niveis()), ("Conferir lançamentos", 2), "a IA já leu; a Nova despesa fica embaixo")

    def test_voltar_do_celular_fecha_a_camera_e_desliga(self):
        self.abrir(base(bancos=BANCOS))
        self.abrir_camera()
        self.camera_ao_vivo()
        self.voltar()
        self.assertEqual(self.conta("#camera"), 0)
        self.assertEqual(self.js("window.__cam.trilhas[0].readyState"), "ended", "a câmera desliga")
        self.assertEqual((self.folha(), self.niveis()), ("Nova despesa", 1))

    def test_x_da_camera_fecha_e_volta_para_a_nova_despesa(self):
        self.abrir(base(bancos=BANCOS))
        self.abrir_camera()
        self.camera_ao_vivo()
        self.clicar('#camera [data-a="cam-fechar"]')
        self.assertEqual(self.conta("#camera"), 0)
        self.assertEqual(self.js("window.__cam.trilhas[0].readyState"), "ended")
        self.assertEqual((self.folha(), self.niveis()), ("Nova despesa", 1))

    def test_voltar_depois_de_ler_volta_para_a_nova_despesa(self):
        self.abrir(base(bancos=BANCOS))
        self.responder([FEIRA])
        self.abrir_camera()
        self.camera_ao_vivo()
        self.fotografar(1)
        self.clicar('#camera [data-a="cam-pronto"]')
        self.esperar_ia()
        self.voltar()
        self.assertEqual((self.folha(), self.niveis()), ("Nova despesa", 1), "a conferência ficou no lugar da câmera: um Voltar só")

    def test_camera_do_ler_com_ia_volta_para_ele(self):
        self.abrir(base(bancos=BANCOS))
        self.ler_com_ia()
        self.clicar('#folhas [data-a="ia-cam"]')
        self.camera_ao_vivo()
        self.voltar()
        self.assertEqual(self.conta("#camera"), 0)
        self.assertEqual((self.folha(), self.niveis()), ("Ler com IA", 1))

    def test_sem_permissao_explica_e_oferece_escolher_foto(self):
        self.abrir(base(bancos=BANCOS))
        self.js("(window.__cam.modo = 'NotAllowedError', true)")
        self.abrir_camera()
        self.pg.wait_for_selector("#camera .cam-msg")
        self.assertEqual(self.texto("#camera .cam-msg p"), "Sem permissão para usar a câmera. Libere a câmera para o app do Home Assistant "
                                                           "nas configurações do celular, ou escolha uma foto.")
        self.assertEqual(_limpo(self.texto('#camera [data-a="cam-galeria"]')), "Tirar ou escolher foto")
        self.assertEqual(self.conta('#camera [data-a="cam-foto"]'), 0, "sem o botão de fotografar")

    def test_tirar_ou_escolher_foto_usa_a_camera_do_celular_e_le(self):
        self.abrir(base(bancos=BANCOS))
        self.responder([FEIRA])
        self.js("(window.__cam.modo = 'NotFoundError', true)")
        self.abrir_camera()
        self.pg.wait_for_selector("#camera .cam-msg")
        self.assertEqual(self.texto("#camera .cam-msg p"), "Não consegui abrir a câmera. Você pode escolher uma foto.")
        escolha = self.galeria('#camera [data-a="cam-galeria"]')
        self.assertEqual((escolha.element.get_attribute("capture"), escolha.element.get_attribute("accept")), ("environment", "image/*"),
                         "abre a câmera do celular (ou a galeria)")
        escolha.set_files(JPG)
        self.pg.wait_for_function("() => { const s = window.GERENCIA_TESTE.IAS; return s && s.etapa === 'revisao'; }")
        self.esperar()
        self.assertEqual(self.conta("#camera"), 0)
        self.assertEqual((self.folha(), self.niveis()), ("Conferir lançamentos", 2))
        self.assertTrue(self.pedidos()[0]["anexo"]["b64"].startswith("data:image/jpeg;base64,"))

    def test_lanterna_liga_e_desliga_quando_o_celular_tem(self):
        self.abrir(base(bancos=BANCOS))
        self.js("(window.__cam.luz = true)")
        self.abrir_camera()
        self.camera_ao_vivo()
        self.clicar('#camera [data-a="cam-luz"]')
        self.assertEqual(self.pg.get_attribute('#camera [data-a="cam-luz"]', "aria-pressed"), "true")
        self.clicar('#camera [data-a="cam-luz"]')
        self.assertEqual(self.pg.get_attribute('#camera [data-a="cam-luz"]', "aria-pressed"), "false")
        self.assertEqual(self.js("window.__cam.luzes"), [True, False], "liga e desliga a lanterna do celular")


class TestCameraSemHttps(TelaIA):
    """Sem https (http no navegador), não há câmera aqui: o app explica e oferece tirar ou escolher a foto pelo celular."""
    INICIO = ("Object.defineProperty(window, 'isSecureContext', { value: false, configurable: true });"
              "Object.defineProperty(navigator, 'mediaDevices', { value: undefined, configurable: true });")

    def test_quadrinho_da_camera_avisa_que_precisa_de_https(self):
        self.abrir(base(bancos=BANCOS))
        self.nova_despesa()
        self.assertEqual(self.quadrinhos()[2], "Digitalizar com IA Precisa de endereço seguro")

    def test_camera_explica_e_oferece_tirar_a_foto_pelo_celular(self):
        self.abrir(base(bancos=BANCOS))
        self.responder([FEIRA])
        self.nova_despesa()
        self.clicar('#folhas [data-a="ia-de"][data-ini="camera"]')
        self.assertEqual(self.texto("#camera .cam-msg p"), "A câmera não abre aqui. Escolha uma foto.")
        escolha = self.galeria('#camera [data-a="cam-galeria"]')
        self.assertEqual(escolha.element.get_attribute("capture"), "environment")
        escolha.set_files(JPG)
        self.pg.wait_for_function("() => { const s = window.GERENCIA_TESTE.IAS; return s && s.etapa === 'revisao'; }")
        self.esperar()
        self.assertEqual(self.folha(), "Conferir lançamentos", "a foto escolhida já vai para a IA")


# ---------------------------------------------------------------------------------------------------------------
class TestConferirLancamentos(TelaIA):
    """A conferência do que a IA leu para o caixa: marcar, categoria, conta, cartão, situação, parcelas e salvar."""

    def test_mostra_cada_lancamento_com_o_valor_e_o_total_no_botao(self):
        self.abrir(base(bancos=BANCOS))
        self.ler([FEIRA, PIX])
        self.assertEqual(self.folha(), "Conferir lançamentos")
        self.assertEqual(_limpo(self.texto("#folhas .folha-corpo > p")), "Achei 2 lançamentos. Desmarque o que não quiser.")
        self.assertEqual(self.nomes(), ["Feira do bairro", "Pix do Beto"])
        self.assertEqual(self.detalhes(), ["01/11", "02/11"])
        self.assertEqual([_limpo(t) for t in self.textos("#folhas .ia-item > b")], ["− R$ 45,00", "+ R$ 150,00"])
        self.assertEqual(self.botao_salvar(), "Adicionar 2 · R$ 105", "150 que entram menos 45 que saem")

    def test_salvar_lanca_so_o_que_esta_marcado_e_vai_para_o_caixa(self):
        self.abrir(base(bancos=BANCOS))
        self.ler([FEIRA, PIX])
        self.clicar('#folhas [data-a="ia-marca"]', 1)
        self.assertEqual(self.botao_salvar(), "Adicionar 1 · −R$ 45")
        self.salvar_ia()
        l = self.dados()["lancamentos"]
        self.assertEqual(len(l), 1, "o desmarcado não entra")
        self.assertEqual({k: l[0][k] for k in ("tipo", "descricao", "valor", "data", "categoria", "conta", "cartao", "pago")},
                         {"tipo": "despesa", "descricao": "Feira do bairro", "valor": 45, "data": "2026-11-01", "categoria": "c-mercado",
                          "conta": "k-ana", "cartao": False, "pago": True})
        self.assertEqual(self.aviso(), "1 lançamento pela IA")
        self.assertEqual((self.folha(), self.js("T.S.ui.tab")), (None, "caixa"), "fecha e mostra o caixa")

    def test_adicionar_e_abrir_outro(self):
        """1.163.0 (o dono: "Já falei 200x que vale pra tudo"): na conferência do que a IA leu, o Adicionar e abrir outro
        grava e volta para a leitura, limpa, sem fechar; o Voltar fica só com a seta. Nos saldos, não aparece."""
        self.abrir(base(bancos=BANCOS))
        self.ler([FEIRA, PIX])
        pe = self.js("""[...document.querySelectorAll('#folhas .folha-pe .btn')].map(b => [b.dataset.a, b.textContent.trim(), !!b.querySelector('svg'),
            Math.round(b.getBoundingClientRect().width)])""")
        self.assertEqual([p[:3] for p in pe], [["ia-voltar", "", True], ["ia-outro", "Adicionar e abrir outro", True], ["ia-salvar", "Adicionar 2 · R$ 105", True]])
        self.assertLessEqual(abs(pe[1][3] - pe[2][3]), 1, f"o outro e o Adicionar do mesmo tamanho ({pe})")
        self.clicar('#folhas [data-a="ia-outro"]')
        self.pg.wait_for_function("() => document.getElementById('toast').textContent.includes('Adicionado')")
        self.assertEqual(self.aviso(), "Adicionado. Pode adicionar o próximo.")
        self.assertEqual(self.js("T.IAS && T.IAS.etapa"), "entrada", "a janela fica, na leitura")
        self.assertEqual(self.pg.input_value("#ia-txt"), "")
        self.assertEqual(sorted(self.lancamentos("descricao")), [("Feira do bairro",), ("Pix do Beto",)])
        self.responder([dict(FEIRA, descricao="Padaria da Carla", valor=12)])
        self.colar_e_ler("outra mensagem")
        self.assertEqual(self.folha(), "Conferir lançamentos")
        self.salvar_ia()
        self.assertEqual(len(self.dados()["lancamentos"]), 3)

    def test_parecido_com_um_ja_lancado_vem_desmarcado(self):
        self.abrir(base(bancos=BANCOS, lancamentos=[{"id": "ja", "tipo": "despesa", "descricao": "FEIRA DO BAIRRO LTDA", "valor": 45,
                                                       "data": "2026-11-02", "categoria": "c-mercado", "pago": True}]))
        self.ler([FEIRA, PIX])
        self.assertIn("off", self.pg.get_attribute("#folhas .ia-item >> nth=0", "class"), "a Feira vem desmarcada")
        self.assertEqual(self.detalhes()[0], "01/11 · parece já lançado")
        self.assertEqual(self.botao_salvar(), "Adicionar 1 · R$ 150")

    def test_o_mesmo_valor_de_outra_ja_paga_e_salvo(self):
        """1.199.0: sem fixo na linha lida, um lançamento pago do mesmo valor, em qualquer dia, contava como ela, e o Adicionar recusava com
        «Já foi salvo em outro aparelho.»"""
        self.abrir(base(bancos=BANCOS, lancamentos=[{"id": "ja", "tipo": "despesa", "descricao": "Padaria da Carla", "valor": 25, "data": "2026-10-20",
                                                     "categoria": "c-mercado", "conta": "k-ana", "cartao": False, "pago": True}]))
        self.ler([dict(FEIRA, valor=25)])
        self.assertEqual((self.detalhes(), self.botao_salvar()), (["01/11"], "Adicionar 1 · −R$ 25"))
        self.salvar_ia()
        self.assertEqual((self.aviso(), self.folha()), ("1 lançamento pela IA", None))
        self.assertEqual(sorted(self.lancamentos("descricao", "valor", "data")), [("Feira do bairro", 25, "2026-11-01"), ("Padaria da Carla", 25, "2026-10-20")])

    def test_marcar_todos_e_desmarcar_todos(self):
        self.abrir(base(bancos=BANCOS, lancamentos=[{"id": "ja", "tipo": "despesa", "descricao": "FEIRA DO BAIRRO LTDA", "valor": 45,
                                                       "data": "2026-11-02", "categoria": "c-mercado", "pago": True}]))
        mercado = dict(FEIRA, descricao="Mercado da esquina", valor=80)
        self.ler([FEIRA, PIX, mercado])
        self.assertEqual(self.textos('#folhas [data-a="ia-todos"]'), ["Marcar todos", "Desmarcar todos"], "lado a lado, antes da lista")
        marcar, desmarcar = '#folhas [data-a="ia-todos"][data-v="1"]', '#folhas [data-a="ia-todos"][data-v=""]'
        self.assertTrue(self.pg.locator(marcar).is_disabled(), "tudo o que dá para marcar já está marcado (a Feira parece já lançada)")
        self.clicar(desmarcar)
        self.assertEqual(self.botao_salvar(), "Adicionar 0 · R$ 0")
        self.assertEqual(self.conta("#folhas .ia-item.off"), 3)
        self.assertTrue(self.pg.locator(desmarcar).is_disabled(), "nada marcado: Desmarcar todos fica inativo")
        self.clicar(marcar)
        self.assertEqual(self.botao_salvar(), "Adicionar 2 · R$ 70", "marca todos, menos o que parece já lançado")
        self.assertIn("off", self.pg.get_attribute("#folhas .ia-item >> nth=0", "class"))
        self.clicar('#folhas [data-a="ia-marca"]', 0)  # a pessoa marca o parecido na mão: Marcar todos não desmarca
        self.assertTrue(self.pg.locator(marcar).is_disabled())
        self.assertEqual(self.botao_salvar(), "Adicionar 3 · R$ 25")

    def test_uma_linha_sem_marcar_todos(self):
        self.abrir(base(bancos=BANCOS))
        self.ler([FEIRA])
        self.assertEqual(self.conta('#folhas [data-a="ia-todos"]'), 0)

    def test_trocar_a_categoria_vale_no_lancamento(self):
        self.abrir(base(bancos=BANCOS))
        self.ler([FEIRA])
        self.pg.locator('#folhas [data-iai="categoria"]').first.select_option("c-restaurantes")
        self.esperar()
        self.salvar_ia()
        self.assertEqual(self.lancamentos("descricao", "categoria"), [("Feira do bairro", "c-restaurantes")])

    def test_conta_no_credito_vai_para_a_fatura(self):
        self.abrir(base(bancos=BANCOS))
        self.ler([FEIRA])
        self.pg.locator('#folhas [data-iai="contasel"]').first.select_option("k-ana|c")
        self.esperar()
        self.assertEqual(self.detalhes(), ["01/11 · na fatura"])
        self.salvar_ia()
        self.assertEqual(self.lancamentos("conta", "cartao", "pago"), [("k-ana", True, False)], "na fatura de 12/11, que ainda vai vencer")

    def test_lancar_todos_em_muda_a_conta_de_todas_as_linhas(self):
        self.abrir(base(bancos=BANCOS))
        self.ler([FEIRA, PIX])
        self.clicar('#folhas [data-a="iac-conta"][data-v="k-verde"]')
        self.assertEqual(self.js("[...document.querySelectorAll('#folhas [data-iai=\"contasel\"]')].map(s => s.value)"), ["k-verde", "k-verde"])
        self.salvar_ia()
        self.assertEqual(self.lancamentos("descricao", "conta"), [("Feira do bairro", "k-verde"), ("Pix do Beto", "k-verde")])

    def contas_das_linhas(self):
        return self.js("[...document.querySelectorAll('#folhas [data-iai=\"contasel\"]')].map(s => s.value)")

    def test_banco_que_nao_esta_cadastrado_fica_sem_conta(self):
        # a fatura é do Banco Coral, que não está nos bancos: nada de cair no Banco Azul (o primeiro com cartão)
        self.abrir(base(bancos=BANCOS))
        self.ler([gasto("Anuidade do cartão", 55, banco="Banco Coral S.A.", cartao=True), gasto("Padaria", 20, banco="Banco Coral S.A.", cartao=True)])
        self.assertEqual(self.contas_das_linhas(), ["", ""])
        self.assertEqual(self.texto('#folhas [data-a="iac-conta"].on'), "Sem conta")
        self.assertEqual(self.texto('#folhas [data-a="iac-banco-novo"]'), "Banco Coral S.A.")
        self.assertEqual(self.texto("#folhas .campo .ajuda"), "Banco Coral S.A. não está nos seus bancos.")

    def test_banco_conhecido_pelo_nome_da_lista(self):
        self.abrir(base(bancos=BANCOS))
        self.ler([gasto("Anuidade", 55, banco="Banco Bradesco S.A.", cartao=True)])
        self.assertEqual(self.texto('#folhas [data-a="iac-banco-novo"]'), "Bradesco", "o nome como na lista dos bancos comuns")

    def test_cadastrar_o_banco_ali_ja_escolhe_a_conta_no_cartao(self):
        self.abrir(base(bancos=BANCOS))
        self.ler([gasto("Anuidade do cartão", 55, banco="Banco Coral", cartao=True), gasto("Juros do cartão", 9, banco="Banco Coral", cartao=True),
                  gasto("Feira", 30)])
        self.clicar('#folhas [data-a="iac-banco-novo"]')
        self.assertEqual((self.folha(), self.niveis()), ("Novo banco", 2))
        self.assertEqual(self.pg.input_value("#b-nome"), "Banco Coral")
        self.assertEqual(self.textos('#folhas .bc-abas button.on'), ["Cartões"], "abre nos Cartões: falta o dia que fecha e vence")
        self.assertIn("on", self.pg.get_attribute('#folhas [data-a="bc-cartao"]', "class"), "compras no cartão: já vem com cartão")
        self.preencher('[data-fbc="fechamento"]', "3")
        self.preencher('[data-fbc="vencimento"]', "10")
        self.clicar('#folhas [data-a="b-salvar"]:not([data-mais])')
        self.esperar()
        self.assertEqual((self.folha(), self.niveis()), ("Conferir lançamentos", 1), "volta para a conferência")
        coral = next(b for b in self.dados()["bancos"] if b["nome"] == "Banco Coral")
        k = coral["contas"][0]["id"]
        self.assertEqual(self.contas_das_linhas(), [k + "|c", k + "|c", k], "no cartão; a feira (que a IA viu fora do cartão), no débito")
        self.assertNotIn("não está nos seus bancos", self.texto("#folhas .folha-corpo"))
        self.assertEqual(self.texto('#folhas [data-a="iac-banco-novo"]'), "Banco")
        self.salvar_ia()
        self.assertEqual(self.lancamentos("descricao", "conta", "cartao"), [("Anuidade do cartão", k, True), ("Juros do cartão", k, True), ("Feira", k, False)])

    def test_banco_novo_sem_compras_no_cartao_vem_sem_cartao(self):
        self.abrir(base(bancos=BANCOS))
        self.ler([gasto("Tarifa", 15, banco="Banco Coral")])
        self.clicar('#folhas [data-a="iac-banco-novo"]')
        self.clicar('#folhas [data-a="bc-aba"][data-v="cartoes"]')
        self.assertNotIn("on", self.pg.get_attribute('#folhas [data-a="bc-cartao"]', "class"))
        self.clicar('#folhas [data-a="b-salvar"]:not([data-mais])')
        self.esperar()
        k = next(b for b in self.dados()["bancos"] if b["nome"] == "Banco Coral")["contas"][0]["id"]
        self.assertEqual(self.contas_das_linhas(), [k])

    def test_cancelar_o_banco_volta_para_a_conferencia(self):
        self.abrir(base(bancos=BANCOS))
        self.ler([FEIRA])
        self.assertEqual(self.texto('#folhas [data-a="iac-banco-novo"]'), "Banco", "sem banco visto: + Banco")
        self.clicar('#folhas [data-a="iac-banco-novo"]')
        self.assertEqual(self.pg.input_value("#b-nome"), "")
        self.clicar('#folhas .folha-cab [data-a="fechar"]')  # 1.130.2: o X (o pé não tem o Cancelar)
        self.assertEqual((self.folha(), self.niveis()), ("Conferir lançamentos", 1))
        self.assertEqual(self.contas_das_linhas(), ["k-ana"], "a conta não mudou")
        self.assertEqual(len(self.dados()["bancos"]), 2)

    def test_tudo_pendente_lanca_a_pagar_e_a_receber(self):
        self.abrir(base(bancos=BANCOS))
        self.ler([FEIRA, PIX])
        self.clicar('#folhas [data-a="iac-sit"][data-v="apagar"]')
        self.assertEqual(self.detalhes(), ["01/11 · a pagar", "02/11 · a receber"])
        self.salvar_ia()
        self.assertEqual(self.lancamentos("descricao", "pago"), [("Feira do bairro", False), ("Pix do Beto", False)])

    def test_parcela_lanca_as_proximas_nos_meses_seguintes(self):
        self.abrir(base(bancos=BANCOS))
        self.ler([gasto("Geladeira", 300, data="2026-10-15", categoria="c-compras", parcela_atual=2, parcelas_total=4)])
        self.assertEqual(self.detalhes(), ["15/10 · parcela 2/4"])
        self.assertIn("on", self.pg.get_attribute('#folhas [data-a="iac-futuras"]', "class"), "Lançar as próximas parcelas começa ligado")
        self.salvar_ia()
        l = self.dados()["lancamentos"]
        self.assertEqual([(x["parcela"], x["data"], x["valor"]) for x in l], [("2/4", "2026-10-15", 300), ("3/4", "2026-11-15", 300), ("4/4", "2026-12-15", 300)])
        self.assertEqual(len({x["grupo"] for x in l}), 1, "as parcelas ficam juntas")

    def test_lancamentos_e_investimentos_juntos_salvam_de_uma_vez(self):
        self.abrir(base(bancos=BANCOS))
        self.ler([FEIRA], [inv("Tesouro Selic 2029", 3000, banco="Banco Verde", tipo="tesouro", indexador="selic_mais", taxa=0.1)])
        self.assertEqual(self.folha(), "Conferir o que a IA leu")
        self.assertEqual(_limpo(self.texto("#folhas .folha-corpo > p")), "Achei 1 lançamento e 1 investimento. Desmarque o que não quiser.")
        self.assertEqual([_limpo(t) for t in self.textos("#folhas .ia-sec")], ["Lançamentos", "Investimentos"])
        self.assertEqual(self.botao_salvar(), "Adicionar 2")
        self.salvar_ia()
        d = self.dados()
        self.assertEqual(([l["descricao"] for l in d["lancamentos"]], [i["nome"] for i in d["investimentos"]]), (["Feira do bairro"], ["Tesouro Selic 2029"]))
        self.assertEqual(self.aviso(), "1 lançamento e 1 investimento pela IA")


# ---------------------------------------------------------------------------------------------------------------
class TestConferirInvestimentos(TelaIA):
    """A conferência dos investimentos lidos: atualizar um que existe ou criar, aporte, dono, Revisar antes e a imagem."""

    DADOS = base(bancos=BANCOS, investimentos=[CDB, CARLA])

    def test_existente_mostra_a_diferenca_de_quanto_para_quanto(self):
        self.abrir(self.DADOS)
        self.ler([], [inv("CDB Azul", 1250, banco="Banco Azul", existente="cdb-azul")])
        self.assertEqual(self.folha(), "Conferir investimentos")
        self.assertEqual(_limpo(self.texto("#folhas .ia-atualiza")), "Aporte de R$ 250,00: R$ 1.000,00 → R$ 1.250,00")
        self.assertEqual(_limpo(self.texto("#folhas .ia-item > b")), "+ R$ 250,00")
        self.assertEqual(self.botao_salvar(), "Adicionar 1")

    def test_salvar_grava_o_saldo_novo_no_existente(self):
        self.abrir(self.DADOS)
        self.ler([], [inv("CDB Azul", 1250, banco="Banco Azul", existente="cdb-azul")])
        self.salvar_ia()
        invs = self.dados()["investimentos"]
        self.assertEqual(len(invs), 2, "não cria outro")
        cdb = next(i for i in invs if i["id"] == "cdb-azul")
        self.assertEqual((cdb["valor"], cdb["data_valor"]), (1250, "2026-11-02"))
        self.assertEqual(self.aviso(), "1 investimento pela IA")
        self.assertEqual(self.js("T.S.ui.tab"), "investimentos", "mostra os Investimentos")

    def test_novo_cria_o_investimento_e_o_banco_que_faltava(self):
        self.abrir(self.DADOS)
        self.ler([], [inv("Tesouro Selic 2029", 3000, banco="Banco Amarelo", tipo="tesouro", indexador="selic_mais", taxa=0.1,
                          liquidez="diaria", vencimento="2029-03-01", aplicado=2900)])
        self.assertEqual(_limpo(self.texto("#folhas .ia-atualiza")), "Novo investimento")
        self.assertEqual(self.detalhes(), ["Banco Amarelo · Tesouro · Selic + 0,1% a.a. · vence 01/03/2029"])
        self.salvar_ia()
        d = self.dados()
        novo = d["investimentos"][-1]
        banco = next(b for b in d["bancos"] if b["nome"] == "Banco Amarelo")
        self.assertEqual({k: novo[k] for k in ("nome", "banco", "tipo", "valor", "indexador", "taxa", "liquidez", "vencimento", "titular", "obs")},
                         {"nome": "Tesouro Selic 2029", "banco": banco["id"], "tipo": "tesouro", "valor": 3000, "indexador": "selic_mais", "taxa": 0.1,
                          "liquidez": "diaria", "vencimento": "2029-03-01", "titular": "meu", "obs": "Valor aplicado: R$ 2.900,00"})

    def test_aplicacao_soma_ao_valor_de_hoje(self):
        self.abrir(self.DADOS)
        self.ler([], [inv("CDB Azul", 0, banco="Banco Azul", existente="cdb-azul", aporte=300)])
        self.assertEqual(_limpo(self.texto("#folhas .ia-atualiza")), "Aplica R$ 300,00 em CDB Azul: R$ 1.000,00 → R$ 1.300,00")
        self.salvar_ia()
        self.assertEqual(next(i["valor"] for i in self.dados()["investimentos"] if i["id"] == "cdb-azul"), 1300)

    def test_revisar_antes_corrige_sem_sair_da_conferencia(self):
        self.abrir(self.DADOS)
        self.ler([], [inv("LCI Verde", 2000, banco="Banco Verde", tipo="lci", taxa=95)])
        self.clicar('#folhas [data-a="iai-revisar"]')
        self.assertEqual(self.folha(), "Revisar investimento novo")
        self.preencher("#iae-nome", "LCI Verde 2029")
        self.preencher("#iae-taxa", "97")
        self.clicar('#folhas [data-a="iae-ok"]')
        self.assertEqual(self.folha(), "Conferir investimentos", "Pronto volta para a lista")
        self.assertEqual(self.nomes(), ["LCI Verde 2029"])
        self.assertIn("97% do CDI", self.detalhes()[0])

    def test_revisar_antes_nao_aceita_sem_valor(self):
        self.abrir(self.DADOS)
        self.ler([], [inv("CDB Azul", 1250, banco="Banco Azul", existente="cdb-azul")])
        self.clicar('#folhas [data-a="iai-revisar"]')
        self.assertEqual(self.folha(), "Revisar CDB Azul")
        self.assertEqual(self.conta("#folhas [data-iae]"), 1, "do que já existe, só o saldo")
        self.digitar("#iae-v", "")
        self.clicar('#folhas [data-a="iae-ok"]')
        self.assertEqual(self.aviso(), "Coloque o valor.")
        self.assertEqual(self.folha(), "Revisar CDB Azul")

    def test_imagem_lida_fica_guardada_no_investimento(self):
        self.abrir(self.DADOS)
        self.responder([], [inv("LCI Verde", 2000, banco="Banco Verde", tipo="lci", taxa=95)])
        self.ler_com_ia()
        self.escolher('#folhas [data-a="ia-arq"]', JPG)
        self.pg.wait_for_selector("#folhas .ia-prev")
        self.clicar('#folhas [data-a="ia-ler"]')
        self.esperar_ia()
        self.salvar_ia()
        self.assertEqual(self.dados()["investimentos"][-1]["fotos"], ["foto-1.jpg"])
        self.assertTrue(self.js("window.__fotos.length === 1 && window.__fotos[0].startsWith('data:image/jpeg')"), "a imagem lida é guardada uma vez")


# ---------------------------------------------------------------------------------------------------------------
class TestAtualizarSaldos(TelaIA):
    """Atualizar saldos: a listinha com o valor de agora; o aporte é a diferença para o valor de hoje."""

    DADOS = base(bancos=BANCOS, investimentos=[CDB, RESERVA, CARLA, BETO])
    SALDOS = [inv("CDB Azul", 1250, banco="Banco Azul", existente="cdb-azul"), inv("Reserva Verde", 1900, banco="Banco Verde", existente="res-verde")]

    def abrir_saldos(self):
        self.clicar('#nav [data-a="novo"]')
        self.clicar('#folhas .op[data-a="ia-saldos"]')

    def test_adicionar_abre_com_de_quem_sao_a_escolher(self):
        self.abrir(self.DADOS)
        self.abrir_saldos()
        self.assertEqual(self.folha(), "Atualizar investimentos")
        self.assertEqual(self.textos('#folhas [data-a="ias-pessoa"]'), ["Vários", "Meus", "Beto", "Carla"])
        self.assertEqual(self.texto('#folhas [data-a="ias-pessoa"].on'), "Vários")
        self.assertEqual(_limpo(self.texto('#folhas [data-a="ia-ler"]')), "Ler os saldos")

    def test_manda_a_lista_como_saldos_da_pessoa_escolhida(self):
        self.abrir(self.DADOS)
        self.responder([], self.SALDOS)
        self.abrir_saldos()
        self.clicar('#folhas [data-a="ias-pessoa"][data-v="meu"]')
        self.colar_e_ler("Banco Azul, valor atualizado, R$ 1.250")
        self.assertEqual(self.pedidos(), [{"modo": "auto", "dica": "invest", "texto": "Banco Azul, valor atualizado, R$ 1.250", "saldos": True, "pessoa": "meu"}])

    def test_conferencia_mostra_aporte_resgate_e_os_totais(self):
        self.abrir(self.DADOS)
        self.responder([], self.SALDOS)
        self.abrir_saldos()
        self.colar_e_ler("Banco Azul 1.250\nReserva Verde 1.900")
        self.assertEqual(self.folha(), "Conferir os saldos")
        self.assertEqual(_limpo(self.texto("#folhas .ia-saldos-res")), "Aportes R$ 250,00 Resgates R$ 100,00")
        self.assertEqual([_limpo(t) for t in self.textos("#folhas .ia-atualiza")],
                         ["Aporte de R$ 250,00: R$ 1.000,00 → R$ 1.250,00", "Resgate de R$ 100,00: R$ 2.000,00 → R$ 1.900,00"])
        self.assertEqual(self.botao_salvar(), "Atualizar 2")

    def test_atualizar_grava_os_saldos_e_avisa_os_aportes(self):
        self.abrir(self.DADOS)
        self.responder([], self.SALDOS)
        self.abrir_saldos()
        self.colar_e_ler("Banco Azul 1.250\nReserva Verde 1.900")
        self.salvar_ia()
        valores = {i["id"]: i["valor"] for i in self.dados()["investimentos"]}
        self.assertEqual((valores["cdb-azul"], valores["res-verde"], len(valores)), (1250, 1900, 4))
        self.assertEqual(self.aviso(), "2 saldos atualizados · aportes R$ 250")

    def test_carteira_de_terceiros_abre_com_a_pessoa_escolhida(self):
        self.abrir(self.DADOS)
        self.ir("investimentos")
        self.clicar('#app [data-a="filtro"][data-v="terc"]')
        self.clicar('#app [data-a="pessoa-f"][data-v="Carla"]')
        self.assertEqual(_limpo(self.texto("#app .ia-saldos-btn")), "Atualizar investimentos de Carla com IA")
        self.clicar("#app .ia-saldos-btn")
        self.assertEqual(self.folha(), "Atualizar investimentos de Carla")
        self.assertEqual(self.texto('#folhas [data-a="ias-pessoa"].on'), "Carla")

    def test_saldo_sem_investimento_igual_vira_novo_da_pessoa(self):
        self.abrir(self.DADOS)
        self.responder([], [inv("Banco Roxo", 600, banco="Banco Roxo", tipo="outro")])
        self.abrir_saldos()
        self.clicar('#folhas [data-a="ias-pessoa"][data-v="Carla"]')
        self.colar_e_ler("Banco Roxo, valor atualizado, R$ 600")
        self.assertEqual(_limpo(self.texto("#folhas .ia-atualiza")), "Novo investimento de Carla, com R$ 600,00")
        self.salvar_ia()
        novo = self.dados()["investimentos"][-1]
        self.assertEqual((novo["valor"], novo["titular"], novo["terceiro"]), (600, "terceiros", "Carla"))


# ---------------------------------------------------------------------------------------------------------------
class TestReciboDePagamento(TelaIA):
    """Ler recibo com IA (Descontos na fonte do recebimento): bruto, impostos em %, plano ligado e o líquido conferido."""

    def ler_recibo(self, holerite=HOLERITE, fixo=False):
        self.js("(window.__ia.resp = { holerite: a, entidade: 'simulada' }, true)", holerite)
        self.nova_despesa()
        self.clicar('#folhas [data-a="lf-tipo"][data-v="receita"]')
        if fixo:
            self.clicar('#folhas [data-a="lf-set"][data-k="repete"][data-v="mensal"]')
        self.abrir_descontos()
        escolha = self.galeria('#folhas [data-a="lf-ler-recibo"]')
        accept = escolha.element.get_attribute("accept")
        escolha.set_files(PDF)
        self.pg.wait_for_function("() => window.__ia.pedidos.length > 0 && !window.GERENCIA_TESTE.LF.lendoRecibo")
        self.esperar()
        return accept

    def test_manda_o_arquivo_no_modo_recibo(self):
        self.abrir(base(bancos=BANCOS))
        accept = self.ler_recibo()
        self.assertEqual(accept, "application/pdf,image/*")
        p = self.pedidos()
        self.assertEqual((len(p), sorted(p[0]), p[0]["modo"]), (1, ["anexo", "modo"], "holerite"))
        self.assertTrue(p[0]["anexo"]["b64"].startswith("data:application/pdf;base64,"))
        self.assertEqual(self.aviso(), "Recibo lido. Confira antes de salvar.")

    def test_preenche_bruto_descricao_categoria_e_data(self):
        self.abrir(base(bancos=BANCOS))
        self.ler_recibo()
        self.assertEqual((self.pg.input_value("#lf-valor"), self.pg.input_value("#lf-desc"), self.pg.input_value("#lf-data")),
                         ("5.000,00", "Salário", "2026-11-05"))
        self.assertEqual(_limpo(self.texto('#folhas [data-a="lf-set"][data-k="categoria"].on')), "Salário")

    def test_impostos_viram_porcentagem_do_bruto(self):
        self.abrir(base(bancos=BANCOS))
        self.ler_recibo()
        self.assertEqual(self.js("[...document.querySelectorAll('#folhas [data-lfd=\"descricao\"]')].map(e => e.value)"), ["INSS", "Imposto de renda"])
        self.assertEqual(self.js("[...document.querySelectorAll('#folhas [data-lfd=\"valor\"]')].map(e => e.value)"), ["11", "6"])
        self.assertEqual([_limpo(t) for t in self.textos("#folhas .desc-v")], ["− R$ 550,00", "− R$ 300,00"])

    def test_confere_com_o_liquido_do_recibo(self):
        self.abrir(base(bancos=BANCOS))
        self.ler_recibo()
        self.assertEqual(_limpo(self.texto("#folhas .desc-res .liq b")), "R$ 3.900,00")
        self.assertEqual(_limpo(self.texto("#folhas .desc-conf")), "Confere com o líquido do recibo: R$ 3.900,00.")

    def test_liquido_diferente_do_recibo_avisa(self):
        self.abrir(base(bancos=BANCOS))
        self.ler_recibo(dict(HOLERITE, liquido=4000))
        self.assertEqual(_limpo(self.texto("#folhas .desc-conf")), "O recibo diz líquido de R$ 4.000,00; aqui deu R$ 3.900,00. Confira os valores.")

    def test_salario_fixo_cria_o_plano_como_despesa_ligada(self):
        self.abrir(base(bancos=BANCOS))
        self.ler_recibo(fixo=True)
        self.assertEqual([_limpo(t) for t in self.textos("#folhas .lig-l")], ["Plano de saúde · nova despesa fixa ligada − R$ 250,00"])
        # 1.186.0 (o PADROES.md, «Proibido» 6): o círculo de marcar itens (26 px, a caixa invisível por cima), marcado na cor do app;
        # e os títulos Impostos e Outros descontos ligados com o ícone, sem as maiúsculas espaçadas, como o nome de um campo
        mk = self.js("""(() => { const w = document.querySelector('#folhas .lig-l .lig-mk'), m = w.querySelector('.mk'), i = w.querySelector('input'), r = m.getBoundingClientRect();
          const t = document.createElement('span'); t.style.color = 'var(--accent)'; w.append(t); const a = getComputedStyle(t).color; t.remove();
          return [Math.round(r.width), Math.round(r.height), getComputedStyle(m).borderTopLeftRadius, getComputedStyle(i).opacity, i.checked, getComputedStyle(m).backgroundColor === a]; })()""")
        self.assertEqual(mk, [26, 26, "50%", "0", True, True])
        self.assertEqual([_limpo(t) for t in self.textos("#folhas .sub-lbl")], ["Impostos", "Outros descontos ligados"])
        self.assertEqual(self.js("[...document.querySelectorAll('#folhas .sub-lbl')].map(e => (s => [s.textTransform, s.fontSize, s.fontWeight, e.querySelectorAll('svg').length].join(' '))(getComputedStyle(e)))"),
                         ["none 14px 500 1"] * 2)
        self.clicar('#folhas [data-a="lf-salvar"]:not([data-mais])')
        recs = self.dados()["recorrencias"]
        sal = next(r for r in recs if r["tipo"] == "receita")
        self.assertEqual((sal["descricao"], sal["valor"], [(x["descricao"], x["modo"], x["valor"]) for x in sal["descontos"]]),
                         ("Salário", 5000, [("INSS", "pct", 11), ("Imposto de renda", "pct", 6)]))
        plano = next(r for r in recs if r["tipo"] == "despesa")
        self.assertEqual((plano["descricao"], plano["valor"], plano["categoria"], plano["vinculo"]), ("Plano de saúde", 250, "c-saude", sal["id"]))

    # (era bug até a 1.24.0: o plano conferido no líquido sumia ao salvar um recebimento de uma vez)
    def test_recibo_avulso_nao_perde_o_plano_que_entrou_no_liquido(self):
        self.abrir(base(bancos=BANCOS))
        self.ler_recibo()
        self.assertEqual(_limpo(self.texto("#folhas .desc-conf")), "Confere com o líquido do recibo: R$ 3.900,00.")
        self.clicar('#folhas [data-a="lf-salvar"]:not([data-mais])')
        d = self.dados()
        planos = [x for x in d["lancamentos"] + d["recorrencias"] if x.get("descricao") == "Plano de saúde"]
        self.assertEqual([p["valor"] for p in planos], [250], "o plano conferido no líquido também é gravado")
        sal = next(x for x in d["lancamentos"] if x["tipo"] == "receita")
        self.assertEqual((planos[0]["data"], planos[0]["conta"], planos[0]["tipo"]), (sal["data"], sal["conta"], "despesa"), "no mesmo dia e na mesma conta")


# ---------------------------------------------------------------------------------------------------------------
class TestIADesligada(TelaIA):
    """Usar IA desligado (Mais › Configurações › Integrações): tudo o que usa IA some. O que já está em test_tela_mais.py (quadrinhos,
    Ler com IA do Adicionar, microfone, Uso da IA, dicas) e em test_tela_invest.py (Atualizar saldos da Carteira, Ler print)
    não se repete aqui."""

    def visivel(self, sel):
        return self.conta(sel) > 0 and self.pg.locator(sel).first.is_visible()

    def test_descontos_na_fonte_sem_ler_recibo_com_ia(self):
        self.abrir(base(bancos=BANCOS, ajustes=IA_DESLIGADA))
        self.nova_despesa()
        self.clicar('#folhas [data-a="lf-tipo"][data-v="receita"]')
        self.abrir_descontos()
        self.assertTrue(self.visivel('#folhas [data-lfd], #folhas [data-a="lf-desc-add"]'), "os impostos na fonte continuam")
        self.assertFalse(self.visivel('#folhas [data-a="lf-ler-recibo"]'), "sem Ler recibo com IA")

    def test_colar_imagem_na_nova_despesa_nao_abre_a_leitura(self):
        self.abrir(base(bancos=BANCOS, ajustes=IA_DESLIGADA))
        self.nova_despesa()
        self.soltar_arquivo("colar", "png", "colada.png")
        self.esperar()
        self.assertEqual((self.folha(), self.niveis()), ("Nova despesa", 1))

    # (era bug até a 1.24.0)
    def test_adicionar_sem_atualizar_saldos(self):
        self.abrir(base(bancos=BANCOS, investimentos=[CDB], ajustes=IA_DESLIGADA))
        self.clicar('#nav [data-a="novo"]')
        self.assertEqual(self.folha(), "Adicionar")
        self.assertFalse(self.visivel('#folhas .escolhas [data-a="ia-saldos"]'))


class TestIADesligadaNoComputador(TelaIA):
    """No computador (1000 px ou mais), o Ler com IA fica no alto à direita; com a IA desligada, some."""
    LARGURA, ALTURA = 1366, 860

    def test_com_ia_desligada_o_alto_fica_sem_ler_com_ia(self):
        self.abrir(base(bancos=BANCOS, investimentos=[CDB], ajustes=IA_DESLIGADA))
        self.assertTrue(self.pg.locator('#app .top-acts [data-a="novo"]').is_visible(), "as ações do alto à direita estão na tela")
        self.assertFalse(self.pg.locator('#app .top-acts [data-a="ia"]').is_visible())

# ---------------------------------------------------------------------------------------------------------------
class TestFalar(TelaIA):
    """Falar: o microfone do alto grava, a fala para texto transcreve e a IA lê como uma mensagem."""

    def falar(self):
        self.clicar('#app .cab-topo [data-a="falar"]')
        self.esperar_gravando()

    def test_microfone_do_alto_abre_falar_ja_ouvindo(self):
        self.abrir(base(bancos=BANCOS))
        self.falar()
        self.assertEqual(self.folha(), "Falar")
        self.assertIn("Ouvindo…", self.texto("#folhas .voz-estado"))
        self.assertFalse(self.desligado('#folhas [data-a="fala-ok"]'), "Pronto liga enquanto grava")
        self.assertEqual(self.js("window.__grav.iniciou"), 1)
        self.assertNotIn("Você confere", self.texto("#folhas"), "1.58.0: sem o aviso que só incha a tela")
        # 1.109.1 (o dono: "tirar o botão cancelar dessa parte em todos os apps"): só o Pronto embaixo
        self.assertEqual([t.strip() for t in self.textos("#folhas .folha-pe .btn")], ["Pronto"])

    def test_1_109_1_voltar_so_para_de_gravar(self):
        """1.109.1 (o PADROES.md; o dono: "se eu clico em voltar enquanto está gravando não deve sair do app, só deve parar de
        gravar"): o Voltar do celular para a gravação e a janela do Falar continua aberta."""
        self.abrir(base(bancos=BANCOS))
        self.falar()
        self.assertIn("Ouvindo…", self.texto("#folhas .voz-estado"))
        self.pg.go_back()
        self.pg.wait_for_function("!document.querySelector('#folhas .voz-estado') || !document.querySelector('#folhas .voz-estado').textContent.includes('Ouvindo')")
        self.assertEqual(self.folha(), "Falar", "a janela continua aberta")
        self.assertEqual(self.js("window.__grav.cancelou"), 1, "o microfone para de gravar")
        self.pg.go_back()
        self.pg.wait_for_function("!document.querySelector('#folhas .folha')")

    def test_pronto_mostra_transcrevendo(self):
        self.abrir(base(bancos=BANCOS))
        self.js("(window.__voz.segura = true)")
        self.falar()
        self.clicar('#folhas [data-a="fala-ok"]')
        self.assertEqual(self.folha(), "Falar")
        self.assertEqual(self.texto("#folhas .ia-lendo p"), "Transcrevendo o que você disse…")
        self.js("(window.__voz.segura = false, window.__voz.soltar(), true)")
        self.esperar_ia()

    def test_o_que_foi_ouvido_vai_para_a_ia_como_fala(self):
        self.abrir(base(bancos=BANCOS))
        self.responder([FEIRA])
        self.falar()
        self.clicar('#folhas [data-a="fala-ok"]')
        self.esperar_ia()
        self.assertEqual(self.js("window.__voz.pedidos"), [3 * 16000], "o áudio gravado vai para a fala para texto")
        self.assertEqual(self.pedidos(), [{"modo": "auto", "dica": "caixa", "texto": "gastei 45 no mercado hoje", "fala": True}])

    def test_conferencia_mostra_o_que_foi_ouvido(self):
        self.abrir(base(bancos=BANCOS))
        self.responder([FEIRA])
        self.falar()
        self.clicar('#folhas [data-a="fala-ok"]')
        self.esperar_ia()
        self.assertEqual(self.folha(), "Conferir lançamentos")
        self.assertEqual(_limpo(self.texto("#folhas .ouvido")), "“gastei 45 no mercado hoje”")

    def test_fala_curta_demais_pede_para_falar_de_novo(self):
        self.abrir(base(bancos=BANCOS))
        self.js("(window.__grav.n = 4000, true)")  # um quarto de segundo
        self.falar()
        self.clicar('#folhas [data-a="fala-ok"]')
        self.assertEqual(self.texto("#folhas .msg-erro"), "Não ouvi nada. Toque no microfone e fale.")
        self.assertEqual(self.texto("#folhas .voz-estado"), "Toque no microfone e fale")
        self.assertTrue(self.desligado('#folhas [data-a="fala-ok"]'))
        self.assertEqual(self.js("window.__voz.pedidos"), [], "nada vai para a fala para texto")

    def test_erro_ao_transcrever_aparece(self):
        self.abrir(base(bancos=BANCOS))
        self.js("(window.__voz.erro = 'A fala para texto do Home Assistant não respondeu.', true)")
        self.falar()
        self.clicar('#folhas [data-a="fala-ok"]')
        self.esperar_ia()
        self.assertEqual(self.folha(), "Falar")
        self.assertEqual(self.texto("#folhas .msg-erro"), "A fala para texto do Home Assistant não respondeu.")
        self.assertEqual(self.texto("#folhas .voz-estado"), "Toque no microfone e fale", "dá para tentar de novo")
        self.assertEqual(self.pedidos(), [], "nada vai para a IA")

    def test_para_sozinho_em_dois_minutos(self):
        self.abrir(base(bancos=BANCOS))
        self.responder([FEIRA])
        self.js("(window.__grav.seg = 120, true)")
        self.clicar('#app .cab-topo [data-a="falar"]')
        self.pg.wait_for_function("() => window.__voz.pedidos.length === 1")
        self.esperar_ia()
        self.assertEqual(self.js("window.__grav.parou"), 1, "terminou sem tocar em Pronto")
        self.assertEqual(self.folha(), "Conferir lançamentos")

    def test_sem_fala_para_texto_o_microfone_some(self):
        self.abrir(base(bancos=BANCOS))
        self.js("(T.S.voz = { pronta: false, motivo: 'Nenhuma fala para texto no Home Assistant.' }, T.render(), true)")
        self.assertEqual(self.conta('#app [data-a="falar"]'), 0, "sem o microfone no alto")
        self.nova_despesa()
        self.assertEqual(self.quadrinhos(), ["Colar mensagem", "Escolher fotos ou PDF", "Digitalizar com IA"], "sem o quadrinho Falar")

    def test_mensagens_de_erro_do_microfone_explicam_o_que_fazer(self):
        self.abrir(base())
        m = self.js("['NotAllowedError', 'NotFoundError', 'NotReadableError', 'NoApi'].map(n => T.erroMicrofone({ name: n }))")
        self.assertEqual(m[0], "O microfone está bloqueado para o Home Assistant. Libere no cadeado ao lado do endereço ou, no celular, nas permissões do app.")
        self.assertEqual(m[1], "Não achei um microfone neste aparelho.")
        self.assertEqual(m[2], "O microfone está sendo usado por outro app. Feche o outro e tente de novo.")
        self.assertEqual(m[3], "Este navegador não deixa usar o microfone aqui.",
                         "sem https: explica onde abrir")


# ---------------------------------------------------------------------------------------------------------------
class TestCardsDaIAEmMais(TelaIA):
    """Mais › Configurações › Integrações: IA do Home Assistant (a chave, a situação, qual IA) e os tipos do Uso da IA (os números e o gráfico por dia
    estão em test_tela_mais.py)."""

    def integracoes(self):
        self.ir_mais("config", "integracoes")
        self.pg.wait_for_selector("#uso-ia .uso-tiles")
        self.esperar()

    def test_leitura_por_ia_mostra_a_chave_ligada_e_a_situacao(self):
        self.abrir(base(bancos=BANCOS))
        self.integracoes()
        self.assertEqual((self.texto("#ia .linha-sw b"), self.texto("#ia .linha-sw span")), ("Usar IA", "A IA lê as faturas e os recibos, ouve você, conversa e atualiza os saldos e os preços das dicas."))
        self.assertEqual(self.pg.get_attribute('#ia [data-a="ajuste"][data-k="ia"]', "aria-checked"), "true")
        self.assertEqual(self.textos("#ia .status, #falar .status"), ["Na prévia, a leitura por IA é simulada.", "Pronto para ouvir · Na prévia, a fala é simulada."])
        self.assertEqual(self.conta("#app .sync"), 0, "1.111.0: sem a linha «IA simulada na prévia» embaixo do título")

    def test_ia_sem_anexos_aparece_como_so_texto_e_a_escolha_fica_gravada(self):
        self.abrir(base(bancos=BANCOS))
        self.integracoes()
        ia = ("(T.S.ia = { pronta: true, selecionada: '', entidades: [{ id: 'ai_task.ia_azul', nome: 'IA Azul', imagens: true },"
              " { id: 'ai_task.ia_texto', nome: 'IA Texto', imagens: false }] }, T.render(), true)")
        self.js(ia)
        # 1.76.0: a IA de cada uso, como nos outros apps; a que não lê fotos não serve para ler fotos e PDFs
        self.assertEqual(self.texto("#ia h2"), "IA")
        self.assertEqual(self.textos("#ia .campo .lbl")[:3], ["Para conversar", "Para ler fotos e PDFs", "Para pesquisar na internet"])
        self.assertEqual(self.textos("#ia-ent option"), ["Padrão do Home Assistant", "IA Azul", "IA Texto"])
        self.assertEqual(self.textos("#ia-fotos option"), ["Igual à de conversar", "IA Azul", "IA Texto (só texto)"])
        self.assertEqual(self.js("[...document.querySelectorAll('#ia-fotos option')].map(o => o.disabled)"), [False, False, True])
        self.assertEqual(self.textos("#ia-pesquisa option"), ["Igual à de conversar", "IA Azul", "IA Texto"])
        self.pg.select_option("#ia-ent", "ai_task.ia_texto")
        self.esperar()
        self.assertEqual(self.dados()["ajustes"]["ia_entidade"], "ai_task.ia_texto")
        self.assertEqual(self.aviso(), "IA para conversar escolhida")
        self.js(ia)  # trocar de IA busca o estado de novo
        self.pg.select_option("#ia-fotos", "ai_task.ia_azul")
        self.esperar()
        self.assertEqual(self.aviso(), "IA para ler fotos e PDFs escolhida")
        self.js(ia)
        self.pg.select_option("#ia-pesquisa", "ai_task.ia_azul")
        self.esperar()
        self.assertEqual(self.aviso(), "IA para pesquisar na internet escolhida")
        a = self.dados()["ajustes"]
        self.assertEqual((a["ia_entidade"], a["ia_fotos"], a["ia_pesquisa"]), ("ai_task.ia_texto", "ai_task.ia_azul", "ai_task.ia_azul"))

    def test_uso_da_ia_o_consumo_de_cada_ia_em_uso(self):
        """1.82.0: no fim do Uso da IA, uma linha para cada IA em uso (a de conversar, a de fotos e a de pesquisar), com
        o site do consumo e do saldo, como nos outros apps; 1.171.0: sem saber o provedor, nenhuma nota (T5), e os Últimos
        pedidos por último no cartão, depois das notas (o dono: "deixa ele lá no final, abaixo do ultimo texto
        informativo"), como no CorrerIA."""
        self.abrir(base(bancos=BANCOS, ajustes={"ia_entidade": "ai_task.google_ai_task", "ia_fotos": "ai_task.claude_ai_task"}))
        self.integracoes()
        ias = "[{ id: 'ai_task.google_ai_task', nome: 'Google AI Task', imagens: true }, { id: 'ai_task.claude_ai_task', nome: 'Claude AI Task', imagens: true }, { id: 'ai_task.casa', nome: 'IA da casa', imagens: true }]"
        self.js(f"(T.S.ia = {{ pronta: true, selecionada: '', entidades: {ias} }}, T.render(), true)")
        self.assertEqual(self.texto("#uso-ia .painel-lead"), "Quantas vezes o app usou a IA, dia a dia.", "o mesmo texto dos outros apps")
        self.assertEqual(self.js("[...document.querySelectorAll('#uso-ia .uso-nota')].map(e => e.textContent.replace(/\\s+/g, ' ').trim())"), ["Gemini: veja o consumo e o limite no Google AI Studio, em Dashboard › Usage. O saldo fica em Billing.",
                                                           "Claude: veja o consumo e o custo no Claude Console. O saldo fica em Billing."])
        # 1.184.0 (o dono: "coloca isso dentro de uma sessão de informação retrátil para não aparecer sempre sem necessidade")
        self.assertEqual(self.js("(d => [d.open, d.querySelector('summary').textContent.trim()])(document.querySelector('#uso-ia details.uso-onde'))"),
                         [False, "Onde ver o consumo e o saldo"], "as notas numa dobra, fechada de início")
        self.assertEqual(self.js("[...document.querySelectorAll('#uso-ia .uso-nota a')].map(a => [a.textContent, a.href, a.target])"),
                         [["Google AI Studio", "https://aistudio.google.com/", "_blank"], ["Claude Console", "https://platform.claude.com/usage", "_blank"],
                          ["Billing", "https://platform.claude.com/settings/billing", "_blank"]])
        self.assertRegex(_limpo(self.texto("#uso-ia .uso-ult summary")), r"^Últimos pedidos \(\d+\)$")
        # 1.189.0: o histórico numa coluna (.uso-hist) e os Últimos pedidos na outra (.uso-cons)
        self.assertEqual(self.js("(d => [d.parentElement.className, d.parentElement.previousElementSibling.className, d.parentElement.previousElementSibling.lastElementChild.className, d.nextElementSibling])(document.querySelector('#uso-ia details.uso-ult'))"),
                         ["uso-cons", "uso-hist", "uso-onde", None], "os Últimos pedidos por último, depois das notas")
        # 1.189.0 (o dono: "Uso da IA nas configurações deixar em uma linha só ela inteira separando histórico e consultas em 2
        # colunas"): no computador, o cartão na largura toda, o histórico à esquerda e os Últimos pedidos à direita, abertos
        LAY = """(() => { const c = document.querySelector('#uso-ia'), g = c.parentElement.getBoundingClientRect(), b = c.getBoundingClientRect();
          const h = c.querySelector('.uso-hist').getBoundingClientRect(), u = c.querySelector('.uso-cons').getBoundingClientRect();
          return [Math.round(b.width - g.width), Math.round(u.left - h.right), Math.round(h.top - u.top), Math.abs(h.width - u.width) <= 1, c.querySelector('.uso-ult').open]; })()"""
        self.assertFalse(self.js(LAY)[4], "no celular, os Últimos pedidos fechados, embaixo do histórico")
        self.pg.set_viewport_size({"width": 1366, "height": 860})
        try:
            self.js("(T.S.usoAberto = undefined, T.render(), true)")
            self.assertEqual(self.js(LAY), [0, 18, 0, True, True], "computador: o Uso da IA na largura toda, em duas colunas, os Últimos pedidos abertos")
            # 1.192.0: o que nasce aberto não conta como aberto pela pessoa (na largura do celular, volta a começar fechado); o toque no título, sim
            self.pg.wait_for_timeout(120)
            self.assertTrue(self.js("T.S.usoAberto === undefined"))
            self.pg.click("#uso-ia .uso-ult > summary")
            self.assertEqual(self.js("(T.render(), [T.S.usoAberto, document.querySelector('#uso-ia .uso-ult').open])"), [False, False])
            self.pg.click("#uso-ia .uso-ult > summary")
            self.assertEqual(self.js("(T.render(), [T.S.usoAberto, document.querySelector('#uso-ia .uso-ult').open])"), [True, True])
        finally:
            self.pg.set_viewport_size({"width": self.LARGURA, "height": self.ALTURA})
            self.js("(T.S.usoAberto = false, T.render(), true)")
        resumo = self.js("""(s => { const i = s.querySelectorAll('svg'); return [getComputedStyle(s).display, i.length, i[1].innerHTML.includes('M12 7v5l3 2')]; })(document.querySelector('#uso-ia .uso-ult summary'))""")
        self.assertEqual(resumo, ["inline-flex", 2, True], "a seta e o relógio, como no CorrerIA")
        self.assertFalse(self.js("document.documentElement.scrollWidth > innerWidth"), "nada sai da tela")
        # na padrão do Home Assistant: com as IAs de lá de um provedor só, o dele; com mais de um, só onde fica
        self.js("(T.S.d.ajustes.ia_entidade = '', T.S.d.ajustes.ia_fotos = '', T.S.uso.recent = [], T.render(), true)")
        self.assertEqual(self.js("[...document.querySelectorAll('#uso-ia .uso-nota')].map(e => e.textContent.replace(/\\s+/g, ' ').trim())"), [], "sem saber o provedor, nenhuma nota (T5)")
        self.js("(T.S.ia.entidades = T.S.ia.entidades.slice(0, 1), T.render(), true)")
        self.assertEqual(len(self.js("[...document.querySelectorAll('#uso-ia .uso-nota')].map(e => e.textContent.replace(/\\s+/g, ' ').trim())")), 1)
        self.assertIn("Google AI Studio", " ".join(self.js("[...document.querySelectorAll('#uso-ia .uso-nota')].map(e => e.textContent.replace(/\\s+/g, ' ').trim())")))

    def test_claude_e_gemini_pelo_correria_nas_caixas_e_no_uso(self):
        """1.169.0: com o CorrerIA ligado, o Claude e o Gemini de lá nas caixas de conversar e de fotos (não na de pesquisar
        com o CorrerIA antigo, que não busca na web: 1.173.0); a escolhida que saiu fica só com o nome, e o motivo no cartão;
        no Uso da IA, «Claude pelo CorrerIA», o custo e onde ver o consumo."""
        self.abrir(base(bancos=BANCOS, ajustes={"correria": True}))
        self.integracoes()
        ias = ("[{ id: 'ai_task.ia_azul', nome: 'IA Azul', imagens: true }, { id: 'correria.claude', nome: 'Claude (pelo CorrerIA)', imagens: true, central: true },"
               " { id: 'correria.gemini', nome: 'Gemini (pelo CorrerIA)', imagens: true, central: true }]")
        self.js(f"(T.S.ia = {{ pronta: true, selecionada: '', entidades: {ias} }}, T.render(), true)")
        self.assertEqual(self.textos("#ia-ent option"), ["Padrão do Home Assistant", "IA Azul", "Claude (pelo CorrerIA)", "Gemini (pelo CorrerIA)"])
        self.assertEqual(self.textos("#ia-fotos option"), ["Igual à de conversar", "IA Azul", "Claude (pelo CorrerIA)", "Gemini (pelo CorrerIA)"])
        self.assertEqual(self.textos("#ia-pesquisa option"), ["Igual à de conversar", "IA Azul"])
        self.assertEqual(self.texto("#ia .nota"), "Para pesquisar, a IA precisa da busca na web ligada no Home Assistant.")
        self.pg.select_option("#ia-ent", "correria.claude")
        self.esperar()
        self.assertEqual(self.dados()["ajustes"]["ia_entidade"], "correria.claude")
        # o Claude saiu do CorrerIA (ou a opção foi desligada): a caixa mostra a escolhida só pelo nome (1.170.1: o
        # «(não encontrada)» cortava o nome a 390 px), e o cartão diz
        msg = "O Claude pelo CorrerIA não está mais disponível. Ligue em Mais › Configurações › Integrações › CorrerIA e confira as Chaves para os apps no CorrerIA."
        self.js("(T.S.ia = { pronta: false, motivo: a, selecionada: 'correria.claude', entidades: [{ id: 'ai_task.ia_azul', nome: 'IA Azul', imagens: true }] }, T.render(), true)", msg)
        self.assertEqual(self.textos("#ia-ent option"), ["Padrão do Home Assistant", "IA Azul", "Claude pelo CorrerIA"])
        # a do Home Assistant que saiu, nas três caixas: também só o nome (o porquê no alto do cartão: no visual central_e2e)
        self.js("(T.S.d.ajustes.ia_entidade = 'ai_task.ia_verde', T.S.d.ajustes.ia_fotos = 'ai_task.ia_roxa', T.S.d.ajustes.ia_pesquisa = 'ai_task.ia_lilas',"
                " T.S.ia = { pronta: false, motivo: 'A IA escolhida não está mais no Home Assistant.', selecionada: 'ai_task.ia_verde',"
                " entidades: [{ id: 'ai_task.ia_azul', nome: 'IA Azul', imagens: true }] }, T.render(), true)")
        self.assertEqual(self.textos("#ia-ent option"), ["Padrão do Home Assistant", "IA Azul", "ia verde"])
        self.assertEqual(self.textos("#ia-fotos option"), ["Igual à de conversar", "IA Azul", "ia roxa"])
        self.assertEqual(self.textos("#ia-pesquisa option"), ["Igual à de conversar", "IA Azul", "ia lilas"])
        self.js("(T.S.d.ajustes.ia_entidade = 'correria.claude', T.S.d.ajustes.ia_fotos = '', T.S.d.ajustes.ia_pesquisa = '', T.render(), true)")
        self.assertEqual(self.js("document.querySelector('#ia-ent').value"), "correria.claude", "nunca outra no lugar")
        self.assertEqual(self.js("T.nomeIA('ai_task.que_saiu')"), "que saiu")  # o motivo no cartão: no visual central_e2e (a prévia diz outra coisa)
        # o Uso da IA: o nome, o custo da chamada e a nota do CorrerIA (sem as do Claude Console e do Google AI Studio)
        uso = {"today": {"calls": 2, "errors": 0, "quota": 0, "tokens": 1500}, "week": {"calls": 2, "kinds": {"ler": 2}}, "month": {"calls": 2},
               "days": [{"day": "2026-11-02", "calls": 2}],
               "recent": [{"at": "2026-11-02T09:00:00-03:00", "kind": "ler", "entity": "correria.claude", "result": "ok", "seconds": 3.1, "tokens": 1500, "images": 1, "custo_usd": 0.0042},
                          {"at": "2026-11-02T08:00:00-03:00", "kind": "chat", "entity": "correria.gemini", "result": "ok", "seconds": 1, "tokens": 900, "custo_usd": 0.25}]}
        self.js("(T.S.uso = a, T.S.usoEm = Date.now(), T.render(), true)", uso)
        self.clicar("#uso-ia .uso-ult summary")
        ult = [_limpo(x) for x in self.textos("#uso-ia .uso-ult ul li")]
        self.assertIn("Claude pelo CorrerIA", ult[0])
        self.assertIn("1 anexo · US$ 0,0042 ·", ult[0])
        self.assertIn("Gemini pelo CorrerIA", ult[1])
        self.assertIn("· US$ 0,25 ·", ult[1])
        self.assertEqual(self.js("[...document.querySelectorAll('#uso-ia .uso-nota')].map(e => e.textContent.replace(/\\s+/g, ' ').trim())"), ["Claude e Gemini pelo CorrerIA: o consumo e o custo ficam no Uso da IA do CorrerIA; o limite de cada app, em Chaves para os apps."])
        # 1.171.0 (o dono: "quando coloquei as opções DIRETO na ia ele deixou somente aquele informativo lá embaixo, que é o
        # certo … ajustar em todos os apps"): todas as IAs em uso pelo CorrerIA, só a nota dele, mesmo com um pedido de antes
        # ao Gemini do Home Assistant
        self.js("(T.S.uso.recent.push({ at: '2026-11-01T08:00:00-03:00', kind: 'chat', entity: 'ai_task.google_ai_task', result: 'ok', seconds: 1, tokens: 500 }), T.render(), true)")
        self.assertTrue(self.js("document.querySelector('#uso-ia details.uso-ult').open"), "a tela se desenha de novo: os Últimos pedidos abertos continuam abertos (como no CorrerIA)")
        self.assertEqual(self.js("[...document.querySelectorAll('#uso-ia .uso-nota')].map(e => e.textContent.replace(/\\s+/g, ' ').trim())"), ["Claude e Gemini pelo CorrerIA: o consumo e o custo ficam no Uso da IA do CorrerIA; o limite de cada app, em Chaves para os apps."])
        self.js("(T.S.d.ajustes.ia_pesquisa = 'ai_task.ia_azul', T.render(), true)")
        self.assertEqual(self.js("[...document.querySelectorAll('#uso-ia .uso-nota')].map(e => e.textContent.replace(/\\s+/g, ' ').trim())"), ["Claude e Gemini pelo CorrerIA: o consumo e o custo ficam no Uso da IA do CorrerIA; o limite de cada app, em Chaves para os apps.", "Gemini: veja o consumo e o limite no Google AI Studio, em Dashboard › Usage. O saldo fica em Billing."], "a de pesquisar pelo Home Assistant: o Gemini de antes conta")
        self.js("(T.S.d.ajustes.ia_pesquisa = '', T.S.d.ajustes.ia_entidade = 'ai_task.google_ai_task', T.render(), true)")
        self.assertEqual(len(self.js("[...document.querySelectorAll('#uso-ia .uso-nota')].map(e => e.textContent.replace(/\\s+/g, ' ').trim())")), 2, "com uma do Home Assistant também, a nota dela")
        self.assertFalse(self.js("document.documentElement.scrollWidth > innerWidth"), "nada sai da tela")

    def test_1_173_0_pesquisar_na_internet_pelo_correria(self):
        """1.173.0 (o dono: «no inventaria não deveria aparecer no para pesquisar na internet o Claude pelo Correria?»; «Sim,
        Claude ou Gemini»): com o CorrerIA que pesquisa (o pesquisar das entidades, do central.json), o Claude e o Gemini
        de lá também na caixa Para pesquisar na internet, com o mesmo nome das outras caixas; sem ele, fora, e a escolhida
        que saiu fica só com o nome."""
        self.abrir(base(bancos=BANCOS, ajustes={"correria": True}))
        self.integracoes()
        ias = lambda p: ("[{ id: 'ai_task.ia_azul', nome: 'IA Azul', imagens: true },"
                         f" {{ id: 'correria.claude', nome: 'Claude pelo CorrerIA', imagens: true, central: true{p} }},"
                         f" {{ id: 'correria.gemini', nome: 'Gemini pelo CorrerIA', imagens: true, central: true{p} }}]")
        self.js(f"(T.S.ia = {{ pronta: true, selecionada: '', entidades: {ias(', pesquisar: true')} }}, T.render(), true)")
        todas = ["IA Azul", "Claude pelo CorrerIA", "Gemini pelo CorrerIA"]
        self.assertEqual(self.textos("#ia-pesquisa option"), ["Igual à de conversar"] + todas)
        self.assertEqual(self.textos("#ia-ent option")[1:], todas, "o mesmo nome nas três caixas")
        self.assertEqual(self.textos("#ia-fotos option")[1:], todas)
        self.assertEqual(self.texto("#ia .nota"), "Para pesquisar, as IAs do Home Assistant precisam da busca na web ligada lá.")
        self.pg.select_option("#ia-pesquisa", "correria.gemini")
        self.esperar()
        self.assertEqual((self.dados()["ajustes"]["ia_pesquisa"], self.aviso()), ("correria.gemini", "IA para pesquisar na internet escolhida"))
        # o CorrerIA antigo (sem o pesquisar): os dois fora da caixa de pesquisar e a escolhida só com o nome (o motivo no alto
        # do cartão vem do ia_status: no test_central_ia)
        msg = "O Gemini pelo CorrerIA não está mais disponível. Ligue em Mais › Configurações › Integrações › CorrerIA e confira as Chaves para os apps no CorrerIA."
        self.js(f"(T.S.ia = {{ pronta: false, motivo: a, selecionada: '', entidades: {ias('')} }}, T.render(), true)", msg)
        self.assertEqual(self.textos("#ia-pesquisa option"), ["Igual à de conversar", "IA Azul", "Gemini pelo CorrerIA"])
        self.assertEqual(self.js("document.querySelector('#ia-pesquisa').value"), "correria.gemini", "nunca outra no lugar")
        self.assertEqual(self.textos("#ia-ent option")[1:], todas, "nas outras caixas, como antes")
        self.assertEqual(self.texto("#ia .nota"), "Para pesquisar, a IA precisa da busca na web ligada no Home Assistant.")
        self.assertFalse(self.js("document.documentElement.scrollWidth > innerWidth"), "nada sai da tela")

    def test_ligar_o_correria_le_a_ia_de_novo(self):
        """1.169.0: ligar ou desligar o CorrerIA busca as IAs de novo (o Claude e o Gemini de lá vêm e vão)."""
        self.abrir(base(bancos=BANCOS))
        self.integracoes()
        self.js("(T.S.ia = { pronta: true, selecionada: '', entidades: [] }, true)")
        self.clicar('#correria [data-a="ajuste"][data-k="correria"]')
        self.esperar()
        self.assertTrue(self.dados()["ajustes"]["correria"])
        self.assertIsNone(self.js("T.S.ia"), "a IA é lida de novo")

    def test_o_tesouro_direto_abre_num_toque(self):
        """1.82.0: onde a tela fala de um site, o nome abre o site."""
        self.abrir(base(bancos=BANCOS), ui={"tab": "mais", "maisTela": "invest"})
        self.assertEqual(self.js("[...document.querySelectorAll('#oportunidades .painel-lead a')].map(a => [a.textContent, a.href, a.target])"),
                         [["Tesouro Direto", "https://www.tesourodireto.com.br/", "_blank"]])

    def test_uso_da_ia_organizado_como_o_do_correria(self):
        """1.171.0 (o dono, com o print do Uso da IA do CorrerIA: "organizar isso aqui, olha a zona"; "gostei, pode seguir assim
        no uso da ia para todos os apps"): as partes na ordem do CorrerIA, cada uma com o título dela e o seu vão; o custo em
        quadros e a lista do mês por tipo em linhas."""
        import os, tempfile
        self.abrir(base(bancos=BANCOS))
        self.integracoes()
        uso = {"today": {"calls": 3, "errors": 0, "quota": 0, "tokens": 1500, "custo_usd": 0.004},
               "week": {"calls": 5, "kinds": {"ler": 4, "chat": 1}, "custo_usd": 0.09},
               "month": {"calls": 40, "tokens": 12500, "custo_usd": 0.25,
                         "custo_tipos": {"chat": {"usd": 0.004, "tokens": 1900}, "ler": {"usd": 0.246, "tokens": 27300}}},
               "days": [{"day": f"2026-11-0{d}", "calls": d % 4} for d in range(1, 8)],
               "recent": [{"at": "2026-11-07T09:00:00-03:00", "kind": "ler", "entity": "ai_task.google_ai_task", "result": "ok", "seconds": 2, "tokens": 800}]}
        # usoSel: o dia que um teste de antes, na mesma página, tenha escolhido
        self.js("(T.S.d.ajustes.ia_entidade = 'ai_task.google_ai_task', T.S.uso = a, T.S.usoSel = null, T.S.usoEm = Date.now(), T.render(), true)", uso)
        partes = self.js("""[...document.querySelectorAll('#uso-ia :is(.uso-tiles, .uso-chart, .uso-dias, .uso-cap, .uso-sec, .uso-tipos, .uso-agrupar, .uso-custo, .uso-onde, .uso-ult)')]
          .map(e => e.classList[0] === 'uso-sec' ? e.textContent.trim().slice(0, 12) : e.classList.contains('uso-agrupar') ? 'uso-agrupar' : e.classList[0])""")
        # 1.184.0 (o dono: "tirar fora esse em 7 dias de todos os apps"): sem o Em 7 dias; o Agrupar por antes da lista do custo
        self.assertEqual(partes, ["uso-tiles", "uso-chart", "uso-dias", "Custo pelo C", "uso-tiles", "uso-agrupar", "uso-custo",
                                  "uso-onde", "uso-ult"])
        self.assertEqual(self.js("[...document.querySelectorAll('#uso-ia .uso-tile.din')].map(t => t.innerText.replace(/\\s+/g, ' ').trim())"),
                         ["Hoje US$ 0 menos de 1 centavo", "7 dias US$ 0,09", "Este mês US$ 0,25"])
        # 1.185.0 (o PADROES.md, «Proibido» 1): o nome do quadro como se escreve, em 13px cinza, sem as maiúsculas espaçadas
        self.assertEqual(self.js("(s => [s.textTransform, s.letterSpacing, s.fontSize, s.fontWeight])(getComputedStyle(document.querySelector('#uso-ia .uso-tile .uk')))"), ["none", "normal", "13px", "400"])
        linhas = [_limpo(x) for x in self.textos("#uso-ia .uso-custo li")]
        self.assertEqual(len(linhas), 2)
        self.assertTrue(linhas[0].endswith("US$ 0,25 27 mil tokens") and linhas[1].endswith("menos de US$ 0,01 2 mil tokens"), linhas)
        # 1.183.0 (o dono: "tem que aparecer App: XXX"; "tudo que chama a IA precisa ter um nome claro do que é")
        self.assertEqual(self.textos("#uso-ia .uso-custo li b"), ["GerencIA: Ler arquivo com IA", "GerencIA: Conversa por chat"])
        vaos = self.js("""(() => { const q = s => document.querySelector(s), cs = s => getComputedStyle(q(s)), secs = document.querySelectorAll('#uso-ia .uso-sec');
          return [cs('#uso-ia .uso-sec').marginTop, cs('#uso-ia .uso-sec').marginBottom, cs('#uso-ia .uso-sec').fontWeight, !!q('#uso-ia .uso-sec svg'),
                  cs('#uso-ia .uso-tile.din .v').fontSize, cs('#uso-ia .uso-tile.din .v').whiteSpace, cs('#uso-ia .uso-ult').marginTop,
                  getComputedStyle(q('#uso-ia .uso-custo li')).display, getComputedStyle(q('#uso-ia .uso-custo li')).paddingTop]; })()""")
        self.assertEqual(vaos, ["16px", "8px", "600", True, "20px", "nowrap", "10px", "grid", "8px"])
        # 1.184.0 (o dono: "as opções de agrupar que ficaram excelentes no correria também precisam estar aqui… claro que aqui
        # onde for por App não precisa"): Tipo e IA, Tipo e IA; com a IA de cada pedido e quantos pedidos
        self.assertEqual(self.textos("#uso-ia .uso-agrupar .agrupar-seg button"), ["Tipo e IA", "Tipo", "IA"])
        self.js("""(T.S.uso.month.custo_tipos = { ler: { usd: 0.3, tokens: 30000, chamadas: 5, ias: { claude: { usd: 0.2, tokens: 20000, chamadas: 3 }, gemini: { usd: 0.1, tokens: 10000, chamadas: 2 } } },
          chat: { usd: 0.05, tokens: 5000, chamadas: 2, ias: { gemini: { usd: 0.04, tokens: 4000, chamadas: 1 } } } }, T.render(), true)""")
        self.assertEqual(self.textos("#uso-ia .uso-custo li b"), ["GerencIA: Ler arquivo com IA (Claude)", "GerencIA: Ler arquivo com IA (Gemini)", "GerencIA: Conversa por chat (Gemini)", "GerencIA: Conversa por chat"])
        self.assertEqual(_limpo(self.textos("#uso-ia .uso-custo li .t")[0]), "20 mil tokens · 3 pedidos")
        self.clicar('#uso-ia [data-a="uso-por"][data-v="ia"]')
        self.assertEqual(self.textos("#uso-ia .uso-custo li b"), ["Claude pelo CorrerIA", "Gemini pelo CorrerIA", "IA não anotada"])
        self.assertEqual(_limpo(self.textos("#uso-ia .uso-custo li .t")[1]), "14 mil tokens · 3 pedidos", "o Gemini dos dois tipos somado")
        self.clicar('#uso-ia [data-a="uso-por"][data-v="tipo"]')
        self.assertEqual(self.textos("#uso-ia .uso-custo li b"), ["GerencIA: Ler arquivo com IA", "GerencIA: Conversa por chat"])
        self.assertEqual(self.js("JSON.parse(localStorage.getItem('gerencia.agrupar') || '{}').uso"), "tipo", "o aparelho lembra")
        self.clicar('#uso-ia .uso-agrupar .agrupar-l')
        self.assertEqual(_limpo(self.texto("#uso-ia .uso-agrupar .agrupar-val")), "· Tipo", "fechado, o escolhido ao lado")
        self.assertEqual(self.conta("#uso-ia .uso-agrupar .agrupar-seg"), 0)
        self.clicar('#uso-ia .uso-agrupar .agrupar-l')
        self.clicar('#uso-ia [data-a="uso-por"][data-v="linha"]')
        # 1.183.0 (o dono: "A lista é deste mês. O CorrerIA estima o custo… pode tirar isso de todos os apps"): sem a nota,
        # nem com o mês dos preços
        self.js("(T.S.uso.month.precos_de = '2026-11', T.render(), true)")
        self.assertEqual(self.js("document.querySelectorAll('#uso-ia .custo-nota').length"), 0)
        self.assertNotIn("estima o custo", self.texto("#uso-ia"))
        self.pg.set_viewport_size({"width": 390, "height": 1400})
        try:
            self.pg.locator("#uso-ia").screenshot(path=os.path.join(os.environ.get("GERENCIA_SHOTS") or tempfile.gettempdir(), "uso-ia-390.png"))
        finally:
            self.pg.set_viewport_size({"width": self.LARGURA, "height": self.ALTURA})

    def test_uso_da_ia_sem_dados_com_erro_e_sem_cota(self):
        self.abrir(base(bancos=BANCOS))
        self.integracoes()
        self.js("(T.S.uso = { today: null, days: [] }, T.S.usoEm = Date.now(), T.render(), true)")
        self.assertEqual(self.texto("#uso-ia .status"), "Sem dados de uso ainda.")
        uso = {"today": {"calls": 3, "errors": 1, "quota": 0, "tokens": 900},
               "week": {"calls": 5, "errors": 0, "quota": 2, "tokens": 1500, "kinds": {}},
               "month": {"calls": 9, "errors": 0, "quota": 1, "tokens": 2700},
               "days": [{"day": "2026-11-01", "calls": 2, "errors": 1, "quota": 1}, {"day": "2026-11-02", "calls": 3, "errors": 1, "quota": 0}],
               "recent": [{"at": "2026-11-02T09:00:00-03:00", "kind": "outro_tipo", "entity": "ai_task.ia_da_casa", "result": "falhou",
                           "seconds": 2.5, "tokens": 800, "images": 2, "error": "A IA não respondeu a tempo."}]}
        self.js("(T.S.uso = a, T.S.usoEm = Date.now(), T.render(), true)", uso)
        tiles = self.js("[...document.querySelectorAll('#uso-ia .uso-tile')].map(t => [t.querySelector('.uk').textContent, t.querySelector('.v').textContent, t.querySelector('.s').textContent])")
        self.assertEqual(tiles, [["Hoje", "3", "1 com erro"], ["7 dias", "5", "2 recusados pelo limite"], ["Este mês", "9", "1 recusado pelo limite"]])
        self.assertEqual(self.conta("#uso-ia .uso-cap"), 0, "o de hoje já está no quadrinho Hoje")
        self.assertEqual(self.js("document.querySelector('#uso-ia .uso-chart').getAttribute('aria-label')"), "Pedidos à IA nos últimos 7 dias")
        self.clicar('#uso-ia [data-a="uso-dia"][data-v="2026-11-01"]')
        self.assertEqual(_limpo(self.texto("#uso-ia .uso-cap")), "Dom, 01/11: 2 pedidos, 1 com erro, 1 recusado pelo limite.")
        self.assertEqual(self.conta("#uso-ia .uso-tipos"), 0, "1.184.0: sem o Em 7 dias")
        self.clicar("#uso-ia .uso-ult summary")  # abre os Últimos pedidos
        ult = _limpo(self.texto("#uso-ia .uso-ult ul li"))
        self.assertTrue(ult.startswith("outro_tipo"), ult)
        self.assertIn("2,5 s", ult)
        self.assertIn("2 anexos", ult)
        self.assertIn("A IA não respondeu a tempo.", ult)
        self.js("(T.S.uso.recent = [], T.render(), true)")
        self.assertEqual(_limpo(self.texto("#uso-ia .uso-ult summary")), "Últimos pedidos")
        self.assertEqual(self.js("document.querySelector('#uso-ia .uso-ult li').textContent"), "Nenhum pedido.")

    def test_sem_o_em_7_dias(self):
        """1.184.0 (o dono: "agora que tem o agrupar que mostra token e número de pedidos, isso aqui me pareceu desnecessário…
        tirar fora esse em 7 dias de todos os apps"): sem a lista dos tipos da semana."""
        self.abrir(base(bancos=BANCOS))
        self.integracoes()
        self.assertEqual(self.conta("#uso-ia .uso-tipos"), 0)
        self.assertNotIn("Em 7 dias", self.texto("#uso-ia"))


class TestConferirOsCampos(TelaIA):
    """1.192.0: em Conferir lançamentos, a categoria e a conta de cada linha com 50 px (tinham 33), uma embaixo da outra no celular, e a conta
    com o tipo primeiro, que era o que o campo cortava."""

    def campos(self):
        return self.js("[...document.querySelectorAll('#folhas .ia-item-x select')].map(e => { const r = e.getBoundingClientRect(); return [r.left, r.top, r.width, r.height].map(Math.round); })")

    def test_o_tipo_primeiro_e_os_campos_inteiros(self):
        self.abrir(base(bancos=BANCOS))
        self.ler([dict(FEIRA, cartao=True, banco="Banco Azul"), dict(PIX, situacao="pendente")])
        nomes = self.js("[...document.querySelector('#folhas [data-iai=\"contasel\"]').options].map(o => o.textContent)")
        self.assertEqual(nomes[:3], ["Sem conta", "Débito · Banco Azul · Ana", "Crédito · Banco Azul · Ana"])
        self.assertIn("Banco Verde · Ana", nomes, "sem cartão, só o nome")
        cat, conta, *_ = self.campos()
        self.assertEqual((cat[3], conta[3], cat[2]), (50, 50, conta[2]))
        self.assertGreaterEqual(conta[1], cat[1] + 50 + 8, "no celular, a conta embaixo da categoria")
        self.assertEqual(self.js("""[...document.querySelectorAll('#folhas [data-iai="contasel"]')].map(s => { const c = document.createElement('canvas').getContext('2d'), e = getComputedStyle(s); c.font = e.fontWeight + ' ' + e.fontSize + ' ' + e.fontFamily;
            return c.measureText(s.selectedOptions[0].textContent).width < s.clientWidth - 40; })"""), [True, True], "o nome da conta cabe no campo")
        self.pg.set_viewport_size({"width": 900, "height": 900})
        self.addCleanup(lambda: self.pg.set_viewport_size({"width": self.LARGURA, "height": self.ALTURA}))
        cat, conta, *_ = self.campos()
        self.assertEqual((cat[1], cat[2], cat[3]), (conta[1], conta[2], conta[3]), "na tela larga, lado a lado")
        self.assertGreater(conta[0], cat[0] + cat[2])

    def test_a_pagar_na_linha_da_data(self):
        self.abrir(base(bancos=BANCOS))
        self.ler([dict(FEIRA, situacao="pendente")])
        self.assertEqual(self.texto("#folhas .ia-item-t > span"), "01/11 · a pagar", "o «·» não fica sozinho no fim da linha")
        self.assertEqual(self.js("(e => e.getClientRects().length)(document.querySelector('#folhas .ia-item-t > span > .ia-pend'))"), 1)

    def test_o_credito_escolhido_vai_para_a_fatura(self):
        self.abrir(base(bancos=BANCOS))
        self.ler([FEIRA])
        self.pg.locator('#folhas [data-iai="contasel"]').first.select_option(label="Crédito · Banco Azul · Ana")
        self.esperar()
        self.salvar_ia()
        self.assertEqual([(x["conta"], x["cartao"]) for x in self.dados()["lancamentos"]], [("k-ana", True)])



if __name__ == "__main__":
    unittest.main()
