"""A tela do chat com a IA (o balão ao lado do microfone): abrir, conversar, ditar, as ações com Confirmar e Editar,
o Voltar do celular, apagar a conversa e o interruptor Usar IA. Na prévia (apiDemo), com respostas de exemplo;
onde precisa, a api é trocada por uma falsa que guarda o que foi enviado. Dados inventados."""
import unittest

from tests.tela_base import Tela, base, BANCOS

JPG = bytes.fromhex("ffd8ffe000104a46494600010100000100010000ffdb004300080606070605080707070909080a0c140d0c0b0b0c1912130f141d1a1f1e1d1a1c1c20242e2720222c231c1c2837292c30313434341f27393d38323c2e333432ffc0000b080001000101011100ffc4001f0000010501010101010100000000000000000102030405060708090a0bffc400b5100002010303020403050504040000017d01020300041105122131410613516107227114328191a1082342b1c11552d1f02433627282090a161718191a25262728292a3435363738393a434445464748494a535455565758595a636465666768696a737475767778797a838485868788898a92939495969798999aa2a3a4a5a6a7a8a9aab2b3b4b5b6b7b8b9bac2c3c4c5c6c7c8c9cad2d3d4d5d6d7d8d9dae1e2e3e4e5e6e7e8e9eaf1f2f3f4f5f6f7f8f9faffda0008010100003f00fbd3ffd9")
LUZ = {"id": "l-luz", "tipo": "despesa", "descricao": "Luz", "valor": 180, "data": "2026-11-20", "categoria": "c-contas"}
CDB = {"id": "i1", "nome": "CDB Azul", "banco": "b-azul", "valor": 1000, "indexador": "parado", "taxa": 0, "tipo": "cdb", "data_valor": "2026-11-02"}


def dados(**mais):
    return base(bancos=BANCOS, lancamentos=[dict(LUZ)], investimentos=[dict(CDB)], **mais)


class TelaChat(Tela):
    def abrir(self, d=None, ui=None, bens=None, conversa=()):
        super().abrir(d if d is not None else dados(), ui, bens)
        self.js("(T.CHAT_DEMO.length = 0, T.CHAT_DEMO.push(...a), true)", list(conversa))

    def abrir_chat(self, onde=".cab-topo"):
        self.clicar(f'{onde} [data-a="chat"]')
        self.pg.wait_for_function("window.GERENCIA_TESTE.CH && window.GERENCIA_TESTE.CH.msgs")
        self.esperar()

    def enviar(self, texto, enter=False):
        self.preencher("#ch-txt", texto)
        if enter:
            self.pg.press("#ch-txt", "Enter")
        else:
            self.clicar('[data-a="ch-enviar"]')
        self.pg.wait_for_function("!window.GERENCIA_TESTE.CH || !window.GERENCIA_TESTE.CH.enviando")
        self.esperar()

    def bolhas(self):
        return [t.strip() for t in self.textos(".ch-msg .ch-bolha")]

    def confirmar(self, n=-1):
        self.pg.locator('[data-a="ch-ok"]').nth(n).click()
        self.esperar()
        self.pg.wait_for_function("!document.querySelector('.ch-acao [data-a=\"ch-ok\"]') || true")
        self.esperar()

    def falsa(self, metodo, js):
        """Troca um método da api por uma função (texto JS); o original volta no fim do teste."""
        self.js(f"(window.__orig_{metodo} = window.__orig_{metodo} || T.api.{metodo}, T.api.{metodo} = {js}, true)")
        self.addCleanup(lambda: self.js(f"(T.api.{metodo} = window.__orig_{metodo}, true)"))


# ---------------------------------------------------------------------------------------------------------------
class TestBotao(TelaChat):
    def test_ao_lado_do_microfone(self):
        self.abrir()
        self.assertEqual([b.get_attribute("data-a") for b in self.pg.locator(".cab-topo button:not(.marca)").all()], ["chat", "falar"])  # 1.122.0: a marca do alto é um botão

    def test_em_todas_as_abas(self):
        self.abrir()
        for aba in ("inicio", "caixa", "investimentos", "mais"):
            self.ir(aba)
            self.assertEqual(self.conta('.cab-topo [data-a="chat"]'), 1, aba)

    def test_some_com_a_ia_desligada(self):
        self.abrir(dados(ajustes={"ia": False}))
        self.assertEqual(self.conta('[data-a="chat"]'), 0)

    def test_no_computador_nas_acoes_do_topo(self):
        self.abrir()
        self.assertEqual(self.conta('.top-acts [data-a="chat"]'), 1)


class TestEnterNoCelular(TelaChat):
    """1.82.5: no celular (o teclado da tela), o Enter da Conversa é uma linha nova e quem envia é o botão."""

    def test_o_enter_vai_para_a_proxima_linha(self):
        self.abrir()
        self.pg.evaluate('() => { window.__mm = window.__mm || window.matchMedia.bind(window); window.matchMedia = (q) => (q === "(hover: none) and (pointer: coarse)" ? { matches: true } : window.__mm(q)); }')
        self.abrir_chat()
        self.assertEqual(self.pg.get_attribute("#ch-txt", "enterkeyhint"), "enter")
        antes = self.pg.locator(".ch-msg").count()
        self.pg.fill("#ch-txt", "linha um")
        self.pg.press("#ch-txt", "Enter")
        self.pg.wait_for_timeout(200)
        self.assertEqual(self.pg.input_value("#ch-txt"), "linha um\n")
        self.assertEqual(self.pg.locator(".ch-msg").count(), antes, "nada foi enviado")
        self.pg.evaluate('() => { window.matchMedia = window.__mm; }')


class TestComputador(TelaChat):
    LARGURA, ALTURA = 1280, 800

    def test_abre_pelo_alto_a_direita(self):
        self.abrir()
        self.abrir_chat(".top-acts")
        self.assertEqual(self.folha(), "Conversa")
        caixa = self.pg.locator("#folhas .folha").bounding_box()
        self.assertLess(caixa["width"], 1280 - 200, "janela no meio, não a tela toda")


# ---------------------------------------------------------------------------------------------------------------
SEIS = ["Como estão minhas finanças este mês?", "Quais contas vencem esta semana?", "Onde eu mais gastei este mês?", "Quanto sobrou este mês?", "Qual é o meu patrimônio hoje?", "Quanto tenho em caixa hoje?"]  # 1.79.0: as 6 da aba Agora


class TestConversar(TelaChat):
    def test_abre_vazia_com_sugestoes_da_aba(self):
        self.abrir(ui={"tab": "investimentos"})
        self.abrir_chat()
        self.assertEqual(self.folha(), "Conversa")
        self.assertIn("Quanto rende a carteira por mês?", self.textos(".ch-sug .chip"))
        self.assertEqual(self.conta('[data-a="ch-nova"]'), 0, "sem conversa, sem Nova conversa")

    def test_sugestao_vira_pergunta(self):
        self.abrir()
        self.abrir_chat()
        self.clicar('.ch-sug .chip:has-text("Quais contas vencem esta semana?")')
        self.pg.wait_for_function("!window.GERENCIA_TESTE.CH.enviando")
        self.esperar()
        b = self.bolhas()
        self.assertEqual(b[0], "Quais contas vencem esta semana?")
        self.assertIn("Luz: R$ 180,00, 20/11", b[1])

    def test_enviar_com_o_botao_e_com_enter(self):
        self.abrir()
        self.abrir_chat()
        self.enviar("qual o saldo do caixa?")
        self.enviar("e as contas?", enter=True)
        self.assertEqual(self.bolhas()[0::2], ["qual o saldo do caixa?", "e as contas?"])
        self.assertEqual(self.pg.input_value("#ch-txt"), "", "o campo limpa")

    def test_botao_enviar_so_com_texto(self):
        """O botão redondo da direita: com a caixa vazia, o microfone; com texto, o Enviar (como no WhatsApp)."""
        self.abrir()
        self.abrir_chat()
        self.assertEqual(self.pg.get_attribute(".ch-pri", "data-a"), "ch-mic")
        self.preencher("#ch-txt", "  ")
        self.assertEqual(self.pg.get_attribute(".ch-pri", "data-a"), "ch-mic", "só espaços: ainda o microfone")
        self.preencher("#ch-txt", "oi")
        self.assertEqual(self.pg.get_attribute(".ch-pri", "data-a"), "ch-enviar")
        self.assertFalse(self.pg.locator('[data-a="ch-enviar"]').is_disabled())
        self.preencher("#ch-txt", "")
        self.assertEqual(self.pg.get_attribute(".ch-pri", "data-a"), "ch-mic", "apagou: o microfone de novo")
        # sem a fala para texto, o Enviar fica, inativo até ter texto
        self.js("(T.S.voz = { pronta: false }, T.pintarFolha(), true)")
        self.assertTrue(self.pg.locator('[data-a="ch-enviar"]').is_disabled())
        self.preencher("#ch-txt", "oi")
        self.assertFalse(self.pg.locator('[data-a="ch-enviar"]').is_disabled())

    def test_perguntas_prontas(self):
        """As perguntas da conversa vazia viram da pessoa (Editar perguntas, no aparelho) e o ✨ abre a qualquer momento."""
        self.abrir()
        self.abrir_chat()
        self.clicar('[data-a="ch-ed-abrir"]')
        self.assertEqual(self.js("[...document.querySelectorAll('.ch-ed-lin:not(.ch-ed-modelo) > .ch-ed-txt')].map(e => e.value)"), SEIS)
        # 1.79.0: mais 20 modelos, que um toque põe na lista (e sai dos modelos)
        modelos = self.textos(".ch-ed-modelo > span:first-child")
        self.assertEqual(len(modelos), 20)
        self.assertFalse(set(modelos) & set(SEIS))
        self.assertEqual(self.texto(".ch-ed-mais"), "Mais perguntas (20)")
        self.clicar(f'.ch-ed-modelo[data-v="{modelos[0]}"]')
        self.assertEqual(self.js("[...document.querySelectorAll('.ch-ed-lin:not(.ch-ed-modelo) > .ch-ed-txt')].map(e => e.value)")[-1], modelos[0])
        self.assertEqual(self.conta(".ch-ed-modelo"), 19)
        self.clicar('[data-a="ch-ed-tirar"] >> nth=6')
        self.clicar('[data-a="ch-ed-tirar"] >> nth=0')
        self.preencher("#ch-ed-txt", "Quanto sobrou no mês?")
        self.clicar('[data-a="ch-ed-add"]')
        self.assertEqual(self.pg.input_value("#ch-ed-txt"), "", "Adicionar limpa a caixa")
        self.preencher("#ch-ed-txt", "Qual a maior despesa?")
        self.pg.press("#ch-ed-txt", "Enter")
        self.esperar()
        larg = self.js("[...document.querySelectorAll('.ch-ed-bts .btn')].map(b => Math.round(b.getBoundingClientRect().width))")
        self.assertEqual(len(set(larg)), 1, f"Padrão e Pronto do mesmo tamanho ({larg})")
        self.clicar('[data-a="ch-ed-pronto"]')
        esperado = SEIS[1:] + ["Quanto sobrou no mês?", "Qual a maior despesa?"]
        self.assertEqual(self.textos(".ch-sug .chip"), esperado)
        self.assertEqual(self.js("JSON.parse(localStorage.getItem('gerencia.perguntas'))"), esperado, "guardadas no aparelho")
        self.assertEqual(self.conta('[data-a="ch-rapidas"]'), 0, "vazia: as perguntas já estão à vista")
        self.clicar('.ch-sug .chip:has-text("Quais contas vencem esta semana?")')
        self.pg.wait_for_function("!window.GERENCIA_TESTE.CH.enviando")
        self.esperar()
        self.clicar('[data-a="ch-rapidas"]')
        self.assertEqual(self.textos(".ch-rapidas .chip"), esperado, "o ✨ abre as mesmas")
        self.assertEqual(self.pg.get_attribute('[data-a="ch-rapidas"]', "aria-expanded"), "true")
        self.clicar('.ch-rapidas .chip:has-text("Quanto tenho em caixa hoje?")')
        self.pg.wait_for_function("!window.GERENCIA_TESTE.CH.enviando")
        self.esperar()
        self.assertEqual(self.conta(".ch-rapidas"), 0, "perguntar fecha as perguntas")
        self.assertEqual(self.bolhas()[2], "Quanto tenho em caixa hoje?")
        # Padrão: as da aba de novo, nada guardado
        self.clicar('[data-a="ch-rapidas"]')
        self.clicar('.ch-rapidas [data-a="ch-ed-abrir"]')
        self.clicar('[data-a="ch-ed-padrao"]')
        self.clicar('[data-a="ch-ed-pronto"]')
        self.assertEqual(self.textos(".ch-rapidas .chip"), SEIS)
        self.assertIsNone(self.js("localStorage.getItem('gerencia.perguntas')"))

    def test_mudar_e_recolher_as_perguntas(self):
        """1.80.0: em Editar perguntas, um toque numa pergunta muda o texto dela (o Enter só termina; vazia, sai), e Perguntas
        prontas e Mais perguntas fecham pelo título, com a seta; o aparelho lembra."""
        self.abrir()
        self.abrir_chat()
        self.clicar('[data-a="ch-ed-abrir"]')
        self.assertEqual([t.strip() for t in self.textos('[data-a="ch-ed-dobra"]')], ["Perguntas prontas (6)", "Mais perguntas (20)"])
        q = ".ch-ed-lin:not(.ch-ed-modelo) > .ch-ed-txt"
        self.pg.locator(q).nth(1).fill(SEIS[1] + " Hoje")
        self.pg.locator(q).nth(1).press("Enter")
        self.assertEqual(self.pg.locator(q).nth(1).input_value(), SEIS[1] + " Hoje", "o Enter não quebra a linha")
        self.pg.locator(q).nth(2).fill("")
        self.clicar('[data-a="ch-ed-dobra"][data-v="mais"]')
        self.assertEqual((self.conta(".ch-ed-modelo"), self.pg.get_attribute('[data-v="mais"].ch-ed-dobra', "aria-expanded")), (0, "false"))
        self.clicar('[data-a="ch-ed-dobra"][data-v="prontas"]')
        self.assertEqual((self.conta(".ch-ed-txt"), self.conta("#ch-ed-txt")), (0, 0), "as duas fechadas")
        self.assertEqual(sorted(self.js("JSON.parse(localStorage.getItem('gerencia.perguntas-fechadas'))")), ["mais", "prontas"])
        self.clicar('[data-a="ch-ed-dobra"][data-v="prontas"]')
        self.assertEqual(self.pg.locator(q).nth(1).input_value(), SEIS[1] + " Hoje", "fechar e abrir não perde o que mudou")
        self.clicar('[data-a="ch-ed-pronto"]')
        self.assertEqual(self.textos(".ch-sug .chip"), [SEIS[0], SEIS[1] + " Hoje"] + SEIS[3:])
        self.clicar('[data-a="ch-ed-abrir"]')
        self.assertEqual(self.pg.get_attribute('[data-v="mais"].ch-ed-dobra', "aria-expanded"), "false", "o aparelho lembra")
        self.clicar('[data-a="ch-ed-dobra"][data-v="mais"]')
        self.assertEqual(self.conta(".ch-ed-modelo"), 20)
        self.js("(localStorage.removeItem('gerencia.perguntas'), localStorage.removeItem('gerencia.perguntas-fechadas'), true)")

    def test_anexar_foto_e_arquivo(self):
        """O clipe: Tirar foto, Escolher fotos (a galeria, várias) e Escolher arquivo (foto ou PDF); vão junto com a mensagem."""
        self.abrir()
        self.abrir_chat()
        self.clicar('[data-a="ch-menu"]')
        self.assertEqual([t.strip() for t in self.textos(".ch-menu .ch-op")], ["Tirar foto", "Escolher fotos", "Escolher arquivo"])
        self.assertEqual(self.conta(".ch-menu .ch-op svg"), 3, "cada opção com o seu ícone")
        jpg = {"mimeType": "image/jpeg", "buffer": JPG}
        with self.pg.expect_file_chooser() as fc:
            self.clicar('[data-a="ch-galeria"]')
        self.assertTrue(fc.value.is_multiple(), "a galeria deixa escolher várias")
        # 1.91.1: no app do Home Assistant no Android (que perde o que se escolhe com multiple), uma de cada vez
        self.assertEqual(self.js("""(() => { const T = window.GERENCIA_TESTE, antes = T.haAndroid();
          Object.defineProperty(navigator, 'userAgent', { value: 'Mozilla/5.0 (Linux; Android 14) Home Assistant/2026.10.1', configurable: true });
          const no = T.haAndroid(); delete navigator.userAgent; return [antes, no]; })()"""), [False, True])
        self.assertEqual(self.conta(".ch-menu"), 0, "escolher fecha o menu")
        fc.value.set_files(files=[dict(jpg, name="nota.jpg"), dict(jpg, name="nota2.jpg")])
        self.pg.wait_for_function("document.querySelectorAll('.ch-prev').length === 2")
        self.assertEqual(self.pg.get_attribute(".ch-pri", "data-a"), "ch-enviar", "com arquivo, o Enviar")
        self.clicar('[data-a="ch-anexo-rm"] >> nth=1')
        self.assertEqual(self.textos(".ch-prev > span:not(.ia-pdf)"), ["nota.jpg"])
        self.assertFalse(self.js("document.documentElement.scrollWidth > innerWidth"))
        self.clicar('[data-a="ch-enviar"]')
        self.pg.wait_for_function("!window.GERENCIA_TESTE.CH.enviando")
        self.esperar()
        self.assertEqual(self.textos(".ch-msg.eu .ch-anexo"), ["nota.jpg"], "o nome do arquivo na bolha")
        self.assertIn("Li o arquivo", self.bolhas()[1])
        self.assertEqual(self.conta('.ch-acao [data-a="ch-ok"]'), 1, "e o lançamento para confirmar")
        self.assertEqual(self.conta(".ch-prev"), 0, "o arquivo foi junto")
        # 1.132.0 (o dono: "pode enviar vários arquivos de uma vez e não só um por um"): Escolher arquivo, vários; os PDFs
        # junto com as fotos; o Adicionar mais abre o mesmo de novo
        self.clicar('[data-a="ch-menu"]')
        with self.pg.expect_file_chooser() as fc:
            self.clicar('[data-a="ch-arquivo"]')
        self.assertTrue(fc.value.is_multiple(), "Escolher arquivo: vários de uma vez")
        fc.value.set_files(files=[{"name": "fatura.pdf", "mimeType": "application/pdf", "buffer": b"%PDF-1.4 x"},
                                  {"name": "boleto.pdf", "mimeType": "application/pdf", "buffer": b"%PDF-1.4 y"}])
        self.pg.wait_for_function("document.querySelectorAll('.ch-prev .ia-pdf').length === 2")
        self.assertEqual(self.textos(".ch-prev > span:not(.ia-pdf)"), ["fatura.pdf", "boleto.pdf"])
        self.assertEqual(self.texto(".ch-mais"), "Adicionar mais")
        with self.pg.expect_file_chooser() as fc:
            self.clicar('[data-a="ch-mais"]')
        self.assertTrue(fc.value.is_multiple())
        self.assertEqual(fc.value.element.get_attribute("accept"), "image/*,application/pdf", "o mesmo de antes")
        fc.value.set_files(files=[dict(jpg, name="nota.jpg")])
        self.pg.wait_for_function("document.querySelectorAll('.ch-prev').length === 3")
        self.assertEqual(self.conta(".ch-qbt"), 0, "com arquivo, sem as perguntas prontas")
        # até 6: o sétimo não entra e o Adicionar mais some
        with self.pg.expect_file_chooser() as fc:
            self.clicar('[data-a="ch-mais"]')
        fc.value.set_files(files=[dict(jpg, name=f"f{i}.jpg") for i in range(4)])
        self.pg.wait_for_function("document.querySelectorAll('.ch-prev').length === 6")
        self.assertEqual((self.conta(".ch-mais"), self.texto("#toast")), (0, "Até 6 arquivos por mensagem."))
        self.falsa("chatEnviar", "c => (window.__corpo = c, Promise.resolve({ mensagens: [] }))")
        self.clicar('[data-a="ch-enviar"]')
        self.pg.wait_for_function("window.__corpo")
        self.assertEqual([a["nome"] for a in self.js("window.__corpo.anexos")], ["fatura.pdf", "boleto.pdf", "nota.jpg", "f0.jpg", "f1.jpg", "f2.jpg"])

    def test_1_144_colar_a_foto(self):
        """1.144.0 (o dono: "nas conversas não tem como o CTRL V anexar a foto que está no clipboard?"): o Ctrl+V com uma foto
        ou um PDF na área de transferência anexa como o clipe; o texto colado continua indo para a caixa."""
        self.abrir()
        self.abrir_chat()
        colar = """async tipos => {
          const c = document.createElement('canvas'); c.width = c.height = 8; c.getContext('2d').fillRect(0, 0, 8, 8);
          const jpg = await new Promise(r => c.toBlob(r, 'image/jpeg'));
          const dt = new DataTransfer();
          for (const t of tipos) {
            if (t === 'texto') dt.setData('text/plain', 'oi');
            else dt.items.add(t === 'pdf' ? new File(['%PDF-1.4 x'], 'fatura.pdf', {type: 'application/pdf'}) : new File([jpg], 'image.jpg', {type: 'image/jpeg'}));
          }
          const ev = new ClipboardEvent('paste', {clipboardData: dt, bubbles: true, cancelable: true});
          (document.querySelector('#ch-txt') || document.body).dispatchEvent(ev);
          return ev.defaultPrevented;
        }"""
        self.assertFalse(self.pg.evaluate(colar, ["texto"]), "só texto: a caixa recebe")
        self.assertEqual(self.conta(".ch-prev"), 0)
        self.assertTrue(self.pg.evaluate(colar, ["foto"]))
        self.pg.wait_for_function("document.querySelectorAll('.ch-prev').length === 1")
        self.assertTrue(self.pg.evaluate(colar, ["foto", "pdf"]), "uma foto e um PDF de uma vez")
        self.pg.wait_for_function("document.querySelectorAll('.ch-prev').length === 3")
        self.assertEqual(self.conta(".ch-prev .ia-pdf"), 1)
        self.assertEqual(self.pg.get_attribute(".ch-pri", "data-a"), "ch-enviar", "com arquivo, o Enviar")
        self.assertEqual(self.conta(".ch-mais"), 1, "o Adicionar mais continua")
        self.assertEqual(self.js("T.CH.fonte"), "arquivo")
        self.clicar('[data-a="ch-enviar"]')
        self.pg.wait_for_function("!window.GERENCIA_TESTE.CH.enviando")
        self.assertEqual(self.conta(".ch-msg.eu .ch-anexo"), 3, "foram junto com a mensagem")

    def test_falar_junto_com_o_arquivo(self):
        """1.132.0 (o dono: "se eu coloco uma foto mesmo assim puder mandar um áudio junto?"): com arquivo e a caixa vazia, o
        Falar ao lado do Enviar; o que se fala vai junto com os arquivos."""
        self.abrir()
        self.js("(T.S.voz = { pronta: true }, true)")
        self.abrir_chat()
        self.falsa("vozTexto", "() => Promise.resolve({ texto: 'lança essas duas' })")
        self.falsa("chatEnviar", "c => (window.__corpo = c, Promise.resolve({ mensagens: [] }))")
        self.js("""(window.__G = T.Gravador, T.Gravador = class { async start() {} segundos() { return 2; } stop() { return new Int16Array(32000); } cancel() {} }, true)""")
        self.addCleanup(lambda: self.js("(T.Gravador = window.__G, true)"))
        self.assertEqual(self.conta(".ch-falar2"), 0, "sem arquivo, o microfone de sempre")
        self.clicar('[data-a="ch-menu"]')
        with self.pg.expect_file_chooser() as fc:
            self.clicar('[data-a="ch-galeria"]')
        fc.value.set_files(files=[{"name": "a.jpg", "mimeType": "image/jpeg", "buffer": JPG}, {"name": "b.jpg", "mimeType": "image/jpeg", "buffer": JPG}])
        self.pg.wait_for_function("document.querySelectorAll('.ch-prev').length === 2")
        self.assertEqual((self.conta(".ch-falar2"), self.pg.get_attribute(".ch-pri", "data-a")), (1, "ch-enviar"), "o Falar ao lado do Enviar")
        self.assertEqual(self.pg.get_attribute(".ch-falar2", "aria-label"), "Falar: junto com os arquivos")
        self.preencher("#ch-txt", "oi")
        self.assertEqual(self.conta(".ch-falar2"), 0, "escrevendo, só o Enviar")
        self.preencher("#ch-txt", "")
        self.assertEqual(self.conta(".ch-falar2"), 1, "a caixa vazia, o Falar de novo")
        self.clicar(".ch-falar2")
        self.pg.wait_for_function("window.GERENCIA_TESTE.CH.rec === 'on'")
        self.assertEqual((self.conta(".ch-falar2"), self.conta(".ch-prev")), (0, 2), "ouvindo: os arquivos ficam")
        self.clicar('[data-a="ch-mic"]')
        self.pg.wait_for_function("window.__corpo")
        c = self.js("window.__corpo")
        self.assertEqual((c["texto"], c["fala"], [a["nome"] for a in c["anexos"]]), ("lança essas duas", True, ["a.jpg", "b.jpg"]))

    def test_shift_enter_quebra_a_linha(self):
        self.abrir()
        self.abrir_chat()
        self.pg.click("#ch-txt")
        self.pg.keyboard.type("linha 1")
        self.pg.keyboard.press("Shift+Enter")
        self.pg.keyboard.type("linha 2")
        self.assertEqual(self.pg.input_value("#ch-txt"), "linha 1\nlinha 2")
        self.assertEqual(self.conta(".ch-msg"), 0, "não enviou")

    def test_mostra_pensando_enquanto_espera(self):
        self.abrir()
        self.abrir_chat()
        self.falsa("chatEnviar", "() => new Promise(r => { window.__soltar = () => r({ mensagens: [] }); })")
        self.preencher("#ch-txt", "oi")
        self.clicar('[data-a="ch-enviar"]')
        self.assertEqual(self.conta(".ch-pensando"), 1)
        self.assertEqual(self.bolhas()[0], "oi", "a pergunta aparece na hora")
        self.assertTrue(self.pg.locator("#ch-txt").is_enabled())
        self.js("(window.__soltar(), true)")
        self.pg.wait_for_function("!window.GERENCIA_TESTE.CH.enviando")
        self.esperar()
        self.assertEqual(self.conta(".ch-pensando"), 0)

    def test_manda_a_tela_e_a_aba(self):
        self.abrir(ui={"tab": "caixa"})
        self.abrir_chat()
        self.falsa("chatEnviar", "c => (window.__corpo = c, Promise.resolve({ mensagens: [] }))")
        self.enviar("o que é isso?")
        c = self.js("window.__corpo")
        self.assertEqual((c["texto"], c["aba"], c["fala"]), ("o que é isso?", "caixa", False))
        self.assertIn("Caixa", c["tela"])
        self.assertLessEqual(len(c["tela"]), 3000)

    def test_erro_devolve_o_texto_para_o_campo(self):
        self.abrir()
        self.abrir_chat()
        self.falsa("chatEnviar", "() => Promise.reject(new Error('A IA não respondeu.'))")
        self.enviar("quanto gastei?")
        self.assertEqual(self.texto(".ch-pe .msg-erro"), "A IA não respondeu.")
        self.assertEqual(self.pg.input_value("#ch-txt"), "quanto gastei?")
        self.assertEqual(self.conta(".ch-msg"), 0, "a pergunta que não foi sai da conversa")

    def test_conversa_guardada_abre_de_onde_parou(self):
        self.abrir(conversa=[{"id": "m1", "papel": "eu", "texto": "oi"}, {"id": "m2", "papel": "ia", "texto": "Olá, Ana!"}])
        self.abrir_chat()
        self.assertEqual(self.bolhas(), ["oi", "Olá, Ana!"])
        self.assertEqual(self.conta(".ch-sug"), 0)
        corpo = self.pg.locator("#folhas .folha-corpo")
        self.assertGreaterEqual(corpo.evaluate("e => e.scrollTop + e.clientHeight"), corpo.evaluate("e => e.scrollHeight") - 2, "rola até a última mensagem")

    def test_erro_ao_abrir(self):
        self.abrir()
        self.falsa("chat", "() => Promise.reject(new Error('fora do ar'))")
        self.clicar('.cab-topo [data-a="chat"]')
        self.pg.wait_for_selector('#folhas [data-a="falta-de-novo"]')
        self.assertIn("Não consegui abrir a conversa. fora do ar", self.texto("#folhas .vazio"))
        # 1.192.1: o que se escreve vai mesmo assim; se também não for, a frase continua no lugar das mensagens de antes
        self.falsa("chatEnviar", "() => Promise.reject(new Error('A IA não respondeu.'))")
        self.enviar("quanto gastei?")
        self.assertEqual(self.texto(".ch-pe .msg-erro"), "A IA não respondeu.")
        self.assertIn("Não consegui abrir a conversa.", self.texto("#folhas .vazio"))
        self.assertEqual(self.pg.input_value("#ch-txt"), "quanto gastei?")
        # o Tentar de novo traz as mensagens de antes e não apaga o que está escrito
        self.falsa("chat", "async () => ({ mensagens: [{ id: 'm1', papel: 'eu', texto: 'oi' }, { id: 'm2', papel: 'ia', texto: 'Olá, Ana!' }] })")
        self.clicar('#folhas [data-a="falta-de-novo"]')
        self.pg.wait_for_selector("#folhas .ch-msg.ia")
        self.assertEqual(self.bolhas(), ["oi", "Olá, Ana!"])
        self.assertEqual((self.conta("#folhas .vazio"), self.pg.input_value("#ch-txt")), (0, "quanto gastei?"))

    def test_falada_tem_o_microfone_na_bolha(self):
        self.abrir(conversa=[{"id": "m1", "papel": "eu", "texto": "oi", "fala": True}, {"id": "m2", "papel": "eu", "texto": "tchau"}])
        self.abrir_chat()
        self.assertEqual([self.pg.locator(".ch-msg.eu").nth(i).locator(".ic-s").count() for i in range(2)], [1, 0])


class TestTextoDaIA(TelaChat):
    def fmt(self, t):
        return self.js("T.fmtIA(a)", t)

    def test_negrito_lista_e_paragrafos(self):
        self.abrir()
        self.assertEqual(self.fmt("Seu saldo é **R$ 10**.\n\nContas:\n- Luz\n- Água\nFim"),
                         "<p>Seu saldo é <b>R$ 10</b>.</p><p>Contas:</p><ul><li>Luz</li><li>Água</li></ul><p>Fim</p>")

    def test_html_da_ia_nao_entra(self):
        self.abrir()
        self.assertEqual(self.fmt('<img src=x onerror="alert(1)"> **<b>oi</b>**'), "<p>&lt;img src=x onerror=&quot;alert(1)&quot;&gt; <b>&lt;b&gt;oi&lt;/b&gt;</b></p>")

    def test_texto_da_pessoa_escapado(self):
        self.abrir(conversa=[{"id": "m1", "papel": "eu", "texto": "<i>oi</i>\nlinha"}])
        self.abrir_chat()
        self.assertEqual(self.pg.locator(".ch-msg.eu .ch-bolha").inner_html(), "&lt;i&gt;oi&lt;/i&gt;<br>linha")


# ---------------------------------------------------------------------------------------------------------------
class TestAcoes(TelaChat):
    def test_lancar_confirmar(self):
        self.abrir()
        self.abrir_chat()
        self.enviar("gastei 45 no mercado")
        self.assertEqual(self.texto(".ch-acao-t"), "Lançar", "o título do cartão")
        # 1.186.0 (o PADROES.md, «Proibido» 1): o título de um grupo, como se escreve, sem as maiúsculas espaçadas
        self.assertEqual(self.js("(s => [s.textTransform, s.letterSpacing, s.fontSize, s.fontWeight])(getComputedStyle(document.querySelector('.ch-acao-t')))"),
                         ["none", "normal", "14px", "500"])
        self.assertIn("Mercado", self.texto(".ch-acao"))
        self.assertIn("hoje · Mercado", self.texto(".ch-acao"))
        self.confirmar()
        l = [x for x in self.dados()["lancamentos"] if x["descricao"] == "Mercado"]
        self.assertEqual([(x["valor"], x["data"], x["pago"], x["categoria"], x["conta"]) for x in l], [(45, "2026-11-02", True, "c-mercado", "k-ana")])
        self.assertEqual(self.textos(".ch-feito"), ["Lançado"])
        self.assertEqual(self.aviso(), "Lançado")
        self.assertEqual(self.conta('[data-a="ch-ok"]'), 0, "confirmado não confirma de novo")

    def test_lancar_no_cartao(self):
        self.abrir()
        self.abrir_chat()
        self.enviar("gastei 80 no mercado no cartão")
        self.assertIn("no cartão", self.texto(".ch-acao"))
        self.confirmar()
        l = next(x for x in self.dados()["lancamentos"] if x["descricao"] == "Mercado")
        self.assertEqual((l["cartao"], l["conta"], l["pago"]), (True, "k-ana", False), "no cartão fica para a fatura")

    def test_lancar_editar_abre_a_conferencia_por_cima_e_volta(self):
        self.abrir()
        self.abrir_chat()
        self.enviar("gastei 45 no mercado")
        self.clicar('[data-a="ch-editar"]')
        self.assertEqual((self.folha(), self.niveis()), ("Conferir lançamentos", 2))
        self.clicar('[data-a="ia-salvar"]')
        self.pg.wait_for_timeout(50)
        self.esperar()
        self.assertEqual((self.folha(), self.niveis()), ("Conversa", 1), "salvar volta para a conversa")
        self.assertEqual(self.textos(".ch-feito"), ["Lançado"])
        self.assertEqual(len([x for x in self.dados()["lancamentos"] if x["descricao"] == "Mercado"]), 1)

    def test_editar_e_voltar_sem_salvar(self):
        self.abrir()
        self.abrir_chat()
        self.enviar("gastei 45 no mercado")
        self.clicar('[data-a="ch-editar"]')
        self.voltar()
        self.assertEqual((self.folha(), self.niveis()), ("Conversa", 1))
        self.assertEqual(self.conta('[data-a="ch-ok"]'), 1, "a ação continua esperando")
        self.assertFalse(any(x["descricao"] == "Mercado" for x in self.dados()["lancamentos"]))

    def test_repetido_abre_a_conferencia_em_vez_de_lancar(self):
        d = dados()
        d["lancamentos"].append({"id": "m0", "tipo": "despesa", "descricao": "Mercado", "valor": 45, "data": "2026-11-02", "pago": True, "categoria": "c-mercado"})
        self.abrir(d)
        self.abrir_chat()
        self.enviar("gastei 45 no mercado")
        self.confirmar()
        self.assertEqual(self.folha(), "Conferir lançamentos", "parece repetido: mostra para conferir")
        self.assertEqual(len([x for x in self.dados()["lancamentos"] if x["descricao"] == "Mercado"]), 1, "não lançou de novo")

    def test_pagar_confirmar_com_outro_valor(self):
        self.abrir()
        self.abrir_chat()
        self.enviar("paguei a luz, 190 reais")
        cartao = self.texto(".ch-acao")
        self.assertIn("vence 20/11 · conta de R$ 180,00", cartao)
        self.assertIn("R$ 190,00", cartao)
        self.confirmar()
        luz = next(x for x in self.dados()["lancamentos"] if x["id"] == "l-luz")
        self.assertEqual((luz["pago"], luz["valor"]), (True, 190))
        self.assertEqual((self.textos(".ch-feito"), self.aviso()), (["Pago"], "Pagamento confirmado"))

    def test_pagar_a_conta_sem_valor_pergunta_quanto(self):
        """1.202.5: o Confirmar da Conversa gravava R$ 0,00."""
        d = dados()
        next(x for x in d["lancamentos"] if x["id"] == "l-luz")["valor"] = 0
        self.abrir(d)
        self.abrir_chat()
        self.enviar("paguei a luz")
        self.confirmar()
        self.assertEqual(self.folha(), "Confirmar pagamento")
        self.assertFalse(next(x for x in self.dados()["lancamentos"] if x["id"] == "l-luz").get("pago"))

    def test_pagar_editar_abre_confirmar_pagamento(self):
        self.abrir()
        self.abrir_chat()
        self.enviar("paguei a luz")
        self.clicar('[data-a="ch-editar"]')
        self.assertEqual((self.folha(), self.niveis(), self.pg.input_value("#pg-v")), ("Confirmar pagamento", 2, "180,00"))
        self.clicar('[data-a="pg-ok"]')
        self.pg.wait_for_timeout(50)
        self.esperar()
        self.assertEqual((self.folha(), self.textos(".ch-feito")), ("Conversa", ["Pago"]))

    def test_pagar_fixo_do_mes_ainda_nao_lancado(self):
        d = base(bancos=BANCOS, recorrencias=[{"id": "r-net", "tipo": "despesa", "descricao": "Internet", "valor": 120, "dia": 25, "inicio": "2026-11", "categoria": "c-contas"}])
        self.abrir(d)
        self.abrir_chat()
        self.enviar("paguei a internet")
        self.confirmar()
        l = [x for x in self.dados()["lancamentos"] if x.get("recorrencia") == "r-net"]
        self.assertEqual([(x["competencia"], x["pago"], x["valor"]) for x in l], [("2026-11", True, 120)])

    def test_pagar_conta_ja_paga_avisa(self):
        self.abrir()
        self.abrir_chat()
        self.enviar("paguei a luz")
        self.js("(T.S.d.lancamentos.find(l => l.id === 'l-luz').pago = true, true)")
        self.confirmar()
        self.assertEqual(self.aviso(), "Essa conta não está mais em aberto.")
        self.assertEqual(self.conta('[data-a="ch-ok"]'), 1)

    def test_pagar_fatura(self):
        d = dados()
        d["lancamentos"].append({"id": "k1", "tipo": "despesa", "descricao": "Farmácia", "valor": 60, "data": "2026-10-28", "conta": "k-ana", "cartao": True})
        self.abrir(d)
        self.abrir_chat()
        self.js("""(T.api.__c = T.api.chatEnviar, T.api.chatEnviar = async c => {
            T.CHAT_DEMO.push({ id: 'e1', papel: 'eu', texto: c.texto }, { id: 'a1', papel: 'ia', texto: 'Marco a fatura.',
              acoes: { pagar: [{ id: 'f:k-ana|2026-11-12', descricao: 'Fatura Banco Azul · Ana', vencimento: '2026-11-12', valor_conta: 60, valor: 60, tipo: 'fatura' }] } });
            return { mensagens: JSON.parse(JSON.stringify(T.CHAT_DEMO)) }; }, true)""")
        self.addCleanup(lambda: self.js("(T.api.chatEnviar = T.api.__c, true)"))
        self.enviar("paguei a fatura do azul")
        self.assertEqual(self.texto(".ch-acao-t"), "Pagar fatura")
        self.confirmar()
        self.assertTrue(next(x for x in self.dados()["lancamentos"] if x["id"] == "k1")["pago"])
        self.assertEqual(self.aviso(), "Fatura paga")

    def test_pagar_fatura_com_outro_valor(self):
        """1.200.0 (GE-R42): a pessoa disse o total do banco, e ele não é o do app: a janela mostra a diferença antes. O Editar abre a mesma."""
        d = dados()
        d["lancamentos"].append({"id": "k1", "tipo": "despesa", "descricao": "Farmácia", "valor": 60, "data": "2026-10-28", "conta": "k-ana", "cartao": True})
        self.abrir(d)
        self.js("""(T.CHAT_DEMO.push({ id: 'a1', papel: 'ia', texto: 'Marco a fatura.', acoes: { pagar: [{ id: 'f:k-ana|2026-11-12',
            descricao: 'Fatura Banco Azul · Ana', vencimento: '2026-11-12', valor_conta: 60, valor: 75.5, tipo: 'fatura' }] } }), true)""")
        self.abrir_chat()
        self.assertIn("conta de R$ 60,00", self.texto(".ch-acao"))
        self.confirmar()
        self.assertEqual((self.folha(), self.pg.input_value("#pf-v")), ("Pagar fatura", "75,50"))
        self.assertIn("Faltam R$ 15,50 aqui.", self.folha_texto())
        self.clicar('.folha-cab [data-a="fechar"]')
        self.assertEqual(self.folha(), "Conversa", "volta para a conversa, nada pago")
        self.clicar('[data-a="ch-editar"]')
        self.assertEqual(self.folha(), "Pagar fatura")
        self.clicar('.folha-pe [data-a="pf-ok"]')
        self.assertEqual((self.folha(), self.aviso()), ("Conversa", "Fatura paga"))
        self.assertEqual(sorted((l["descricao"], l["valor"]) for l in self.dados()["lancamentos"] if l.get("fatura") == "2026-11-12"),
                         [("Diferença da fatura", 15.5), ("Farmácia", 60)])
        self.assertEqual(self.js("T.CHAT_DEMO[0].estado"), {"pagar.0": "feito"})

    def test_um_cartao_por_conta(self):
        self.abrir()
        self.js("""(T.CHAT_DEMO.push({ id: 'a1', papel: 'ia', texto: 'Marco as duas.', acoes: { pagar: [
            { id: 'l-luz', descricao: 'Luz', vencimento: '2026-11-20', valor_conta: 180, valor: 180, tipo: 'conta' },
            { id: 'l-agua', descricao: 'Água', vencimento: '2026-11-21', valor_conta: 90, valor: 90, tipo: 'conta' }] } }), true)""")
        self.abrir_chat()
        self.assertEqual(self.conta(".ch-acao"), 2)
        self.pg.locator('[data-a="ch-ok"]').nth(0).click()
        self.esperar()
        self.pg.wait_for_timeout(50)
        self.assertEqual(self.js("T.CHAT_DEMO[0].estado"), {"pagar.0": "feito"}, "só o primeiro cartão fica pago")
        self.assertEqual(self.conta('[data-a="ch-ok"]'), 1)

    def test_aplicar_no_investimento(self):
        self.abrir()
        self.abrir_chat()
        self.enviar("apliquei 300 no cdb azul")
        self.assertIn("Aplicar em CDB Azul", self.texto(".ch-acao"))
        self.assertIn("R$ 1.000,00 → R$ 1.300,00", self.texto(".ch-acao"))
        self.confirmar()
        self.assertEqual(self.dados()["investimentos"][0]["valor"], 1300)
        self.assertEqual(self.aviso(), "Aporte aplicado")
        self.assertNotIn("→", self.texto(".ch-acao"), "confirmado não recalcula o antes → depois")

    def test_investimento_editar_abre_conferir_investimentos(self):
        self.abrir()
        self.abrir_chat()
        self.enviar("apliquei 300 no cdb azul")
        self.clicar('[data-a="ch-editar"]')
        self.assertEqual((self.folha(), self.niveis()), ("Conferir investimentos", 2))
        self.clicar('[data-a="ia-salvar"]')
        self.pg.wait_for_timeout(50)
        self.esperar()
        self.assertEqual((self.folha(), self.textos(".ch-feito")), ("Conversa", ["Atualizado"]))
        self.assertEqual(self.dados()["investimentos"][0]["valor"], 1300)

    def test_saldo_novo(self):
        self.abrir()
        self.js("""(T.CHAT_DEMO.push({ id: 'a1', papel: 'ia', texto: 'Atualizo.', acoes: { investimentos: [
            { existente: 'i1', nome: 'CDB Azul', banco: '', tipo: 'cdb', valor: 1500, aporte: 0, indexador: 'parado', taxa: 0, vencimento: '', liquidez: 'vencimento', dono: '', confianca: 'alta' }] } }), true)""")
        self.abrir_chat()
        self.assertIn("Saldo de CDB Azul", self.texto(".ch-acao"))
        self.confirmar()
        self.assertEqual((self.dados()["investimentos"][0]["valor"], self.aviso()), (1500, "Investimento atualizado"))

    def test_cartao_feito_ou_deixado_de_lado_vindo_guardado(self):
        acao = {"lancamentos": [{"tipo": "despesa", "descricao": "Feira", "valor": 30, "data": "2026-11-01", "categoria": "c-mercado"}]}
        self.abrir(conversa=[{"id": "a1", "papel": "ia", "texto": "x", "acoes": acao, "estado": {"lancamentos": "feito"}},
                             {"id": "a2", "papel": "ia", "texto": "y", "acoes": acao, "estado": {"lancamentos": "dispensado"}}])
        self.abrir_chat()
        self.assertEqual(self.textos(".ch-feito"), ["Lançado", "Deixado de lado"])
        self.assertEqual(self.conta('[data-a="ch-ok"]'), 0)

    def test_falha_ao_marcar_nao_desfaz_o_que_foi_feito(self):
        self.abrir()
        self.abrir_chat()
        self.enviar("gastei 45 no mercado")
        self.falsa("chatAcao", "() => Promise.reject(new Error('fora'))")
        self.confirmar()
        self.assertEqual(self.textos(".ch-feito"), ["Lançado"], "o cartão fica marcado aqui")
        self.assertTrue(any(x["descricao"] == "Mercado" for x in self.dados()["lancamentos"]))


# ---------------------------------------------------------------------------------------------------------------
class TestJanela(TelaChat):
    def test_voltar_do_celular_fecha(self):
        self.abrir()
        self.abrir_chat()
        self.voltar()
        self.assertEqual(self.niveis(), 0)

    def test_x_fecha_e_reabrir_mantem_a_conversa(self):
        self.abrir()
        self.abrir_chat()
        self.enviar("oi")
        self.clicar('.folha-cab [data-a="fechar"]')
        self.assertEqual(self.niveis(), 0)
        self.abrir_chat()
        self.assertEqual(self.bolhas()[0], "oi")

    def test_texto_digitado_sobrevive_ao_redesenho(self):
        self.abrir()
        self.abrir_chat()
        self.preencher("#ch-txt", "metade da pergunta")
        self.js("(T.render(), true)")
        self.assertEqual(self.pg.input_value("#ch-txt"), "metade da pergunta")

    def test_nova_conversa_recomeca(self):
        self.abrir(conversa=[{"id": "m1", "papel": "eu", "texto": "oi"}])
        self.abrir_chat()
        self.assertEqual(self.js("document.querySelector('[data-a=\"ch-nova\"]').getAttribute('aria-label')"), "Nova conversa")
        self.clicar('[data-a="ch-nova"]')
        self.pg.wait_for_timeout(30)
        self.esperar()
        self.assertEqual((self.conta(".ch-msg"), self.conta(".ch-sug .chip"), self.js("T.CHAT_DEMO.length")), (0, 6, 0), "as 6 perguntas de novo")
        self.assertEqual(self.folha(), "Conversa", "continua aberto, vazio")

    def test_sem_mensagens_sem_nova_conversa(self):
        self.abrir()
        self.abrir_chat()
        self.assertEqual(self.conta('[data-a="ch-nova"]'), 0)

    def test_nova_conversa_com_erro_avisa(self):
        self.abrir(conversa=[{"id": "m1", "papel": "eu", "texto": "oi"}])
        self.abrir_chat()
        self.js("(window._limpar = T.api.chatLimpar, T.api.chatLimpar = () => Promise.reject(new Error('sem rede')), true)")
        self.addCleanup(lambda: self.js("(T.api.chatLimpar = window._limpar, true)"))
        self.clicar('[data-a="ch-nova"]')
        self.assertIn("Não consegui começar uma nova conversa. sem rede", self.aviso())
        self.assertEqual(self.bolhas(), ["oi"], "a conversa fica")


class TestDitar(TelaChat):
    def test_sem_voz_sem_microfone(self):
        self.abrir()
        self.js("(T.S.voz = { pronta: false }, true)")
        self.addCleanup(lambda: self.js("(T.S.voz = { pronta: true }, true)"))
        self.abrir_chat()
        self.assertEqual(self.conta('[data-a="ch-mic"]'), 0)

    def test_ditar_manda_como_fala(self):
        self.abrir()
        self.js("(T.S.voz = { pronta: true }, true)")
        self.abrir_chat()
        self.falsa("vozTexto", "() => Promise.resolve({ texto: 'gastei 45 no mercado' })")
        self.js("""(window.__G = T.Gravador, T.Gravador = class { async start() {} segundos() { return 2; } stop() { return new Int16Array(32000); } cancel() {} }, true)""")
        self.addCleanup(lambda: self.js("(T.Gravador = window.__G, true)"))
        self.clicar('[data-a="ch-mic"]')
        self.pg.wait_for_function("window.GERENCIA_TESTE.CH.rec === 'on'")
        self.esperar()
        self.assertTrue(self.pg.locator("#ch-txt").is_disabled(), "enquanto ouve, o campo espera")
        self.assertIn("Ouvindo", self.pg.get_attribute("#ch-txt", "placeholder"))
        self.clicar('[data-a="ch-mic"]')
        self.pg.wait_for_function("window.GERENCIA_TESTE.CH.msgs.length >= 2 && !window.GERENCIA_TESTE.CH.enviando")
        self.esperar()
        self.assertEqual(self.bolhas()[0], "gastei 45 no mercado")
        self.assertEqual(self.js("T.CHAT_DEMO[0].fala"), True)

    def test_microfone_bloqueado_explica(self):
        self.abrir()
        self.js("(T.S.voz = { pronta: true }, true)")
        self.abrir_chat()
        self.js("""(window.__G = T.Gravador, window.__D = T.DEMO, T.Gravador = class { async start() { throw Object.assign(new Error('x'), { name: 'NotAllowedError' }); } cancel() {} }, true)""")
        self.addCleanup(lambda: self.js("(T.Gravador = window.__G, true)"))
        # na prévia ele seguiria com o simulado; aqui vale a mensagem do app (DEMO não muda; só confere o texto do erro)
        self.assertIn("O microfone está bloqueado", self.js("T.erroMicrofone({ name: 'NotAllowedError' })"))

    def test_nada_ouvido(self):
        self.abrir()
        self.js("(T.S.voz = { pronta: true }, true)")
        self.abrir_chat()
        self.js("""(window.__G = T.Gravador, T.Gravador = class { async start() {} segundos() { return 0; } stop() { return new Int16Array(10); } cancel() {} }, true)""")
        self.addCleanup(lambda: self.js("(T.Gravador = window.__G, true)"))
        self.clicar('[data-a="ch-mic"]')
        self.pg.wait_for_function("window.GERENCIA_TESTE.CH.rec === 'on'")
        self.clicar('[data-a="ch-mic"]')
        self.assertEqual(self.texto(".ch-pe .msg-erro"), "Não ouvi nada. Toque no microfone e fale.")
        self.assertEqual(self.conta(".ch-msg"), 0)

    def test_cancelar_enquanto_ouve_nao_manda_nada(self):
        """1.81.0: ouvindo, o clipe dá lugar ao Cancelar: o microfone para, nada é transcrito nem enviado."""
        self.abrir()
        self.js("(T.S.voz = { pronta: true }, window.__cancelou = 0, window.__ouviu = 0, true)")
        self.abrir_chat()
        self.falsa("vozTexto", "() => (window.__ouviu++, Promise.resolve({ texto: 'não era para ir' }))")
        self.js("""(window.__G = T.Gravador, T.Gravador = class { async start() {} segundos() { return 2; } stop() { return new Int16Array(32000); } cancel() { window.__cancelou++; } }, true)""")
        self.addCleanup(lambda: self.js("(T.Gravador = window.__G, true)"))
        self.assertEqual((self.conta('[data-a="ch-mic-cancelar"]'), self.conta(".ch-clip")), (0, 1), "sem ouvir: o clipe, sem o Cancelar")
        self.clicar('[data-a="ch-mic"]')
        self.pg.wait_for_function("window.GERENCIA_TESTE.CH.rec === 'on'")
        self.esperar()
        self.assertEqual((self.conta('[data-a="ch-mic-cancelar"]'), self.conta(".ch-clip")), (1, 0), "ouvindo: o Cancelar no lugar do clipe")
        self.assertEqual(self.pg.get_attribute('[data-a="ch-mic-cancelar"]', "aria-label"), "Cancelar: não enviar o que falei")
        lados = self.js("['[data-a=\"ch-mic-cancelar\"]', '[data-a=\"ch-mic\"]'].map(s => { const b = document.querySelector(s).getBoundingClientRect(); return [Math.round(b.width), Math.round(b.height)]; })")
        self.assertEqual(lados[0], lados[1], "o Cancelar e o Pronto do mesmo tamanho")
        self.clicar('[data-a="ch-mic-cancelar"]')
        self.esperar()
        self.assertEqual((self.js("T.CH.rec"), self.js("T.CHG"), self.js("window.__cancelou"), self.js("window.__ouviu")), ("off", None, 1, 0))
        self.assertEqual((self.conta(".ch-msg"), self.conta(".ch-pe .msg-erro")), (0, 0), "nada foi enviado, e sem aviso de erro")
        self.assertEqual((self.conta('[data-a="ch-mic-cancelar"]'), self.conta(".ch-clip"), self.pg.get_attribute(".ch-pri", "data-a")), (0, 1, "ch-mic"), "a caixa volta ao normal")
        self.assertFalse(self.pg.locator("#ch-txt").is_disabled())
        # 1.109.1 (o PADROES.md; o dono: "se eu clico em voltar enquanto está gravando não deve sair do app, só deve parar de
        # gravar"; "se cliquei no botão anexos e clico em voltar, ele deve fechar a parte de anexos e não sair da tela")
        self.clicar('[data-a="ch-mic"]')
        self.pg.wait_for_function("window.GERENCIA_TESTE.CH.rec === 'on'")
        self.pg.go_back()
        self.pg.wait_for_function("window.GERENCIA_TESTE.CH && window.GERENCIA_TESTE.CH.rec === 'off'")
        self.assertEqual((self.js("window.__cancelou"), self.js("window.__ouviu"), self.conta(".ch-clip")), (2, 0, 1), "o Voltar para a gravação; a Conversa continua")
        self.clicar('[data-a="ch-menu"]')
        self.assertEqual(self.conta(".ch-menu"), 1)
        self.pg.go_back()
        self.pg.wait_for_function("!document.querySelector('.ch-menu')")
        self.assertTrue(self.js("!!window.GERENCIA_TESTE.CH"), "o Voltar fecha o menu do clipe; a Conversa continua")
        self.js("(document.querySelector('[data-a=\"ch-mic-cancelar\"]') || { click() {} }).click()")  # sem ouvir, nada acontece
        self.assertEqual(self.js("T.CH.rec"), "off")

    def test_fechar_enquanto_ouve_desliga_o_microfone(self):
        self.abrir()
        self.js("(T.S.voz = { pronta: true }, window.__cancelou = 0, true)")
        self.abrir_chat()
        self.js("""(window.__G = T.Gravador, T.Gravador = class { async start() {} segundos() { return 1; } stop() { return new Int16Array(0); } cancel() { window.__cancelou++; } }, true)""")
        self.addCleanup(lambda: self.js("(T.Gravador = window.__G, true)"))
        self.clicar('[data-a="ch-mic"]')
        self.pg.wait_for_function("window.GERENCIA_TESTE.CH.rec === 'on'")
        # 1.109.1 (o dono: "se eu clico em voltar enquanto está gravando não deve sair do app, só deve parar de gravar"):
        # o Voltar desliga o microfone e a Conversa continua; o Voltar seguinte fecha
        self.voltar()
        self.assertEqual((self.niveis(), self.js("window.__cancelou"), self.js("T.CHG")), (1, 1, None))
        self.voltar()
        self.assertEqual(self.niveis(), 0)


if __name__ == "__main__":
    unittest.main()
