"""1.204.0, o código do boleto e do Pix (GE-N01): a conta do app.js igual à do boleto.py, o campo da janela, a câmera, a lista e o Copiar código. Os
códigos são montados no test_boleto.py; o relógio da página é 02/11/2026. Tudo inventado."""
import os
import sys
import unittest

sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "gerencia", "app"))
import boleto  # noqa: E402
from tests.test_boleto import de_consumo, do_banco, pix  # noqa: E402
from tests.tela_base import BANCOS, LARGURA, Tela, base  # noqa: E402

FATOR = "1626"  # 10/11/2026
CURSO = {"id": "curso", "tipo": "despesa", "descricao": "Curso de violão", "valor": 123.45, "data": "2026-11-10", "categoria": "c-lazer", "conta": "", "pago": False}
FIXO = {"id": "r-cond", "tipo": "despesa", "descricao": "Condomínio", "valor": 400, "dia": 10, "inicio": "2026-11", "fim": None, "categoria": "c-moradia", "conta": ""}
FOTOS = os.environ.get("FOTOS")


def linha(**k):
    return boleto.ler(do_banco(fator=k.pop("fator", FATOR), **k))["codigo"]


class TelaBoleto(Tela):
    @classmethod
    def setUpClass(cls):
        super().setUpClass()
        cls.pg.emulate_media(reduced_motion="reduce")
        cls.pg.context.grant_permissions(["clipboard-read", "clipboard-write"])

    def copiado(self):
        return self.pg.evaluate("navigator.clipboard.readText()")

    def foto(self, nome):
        if FOTOS:
            self.pg.wait_for_timeout(300)
            self.pg.screenshot(path=os.path.join(FOTOS, f"boleto-{nome}.png"))

    def cabe(self):
        r = self.js(LARGURA)
        self.assertEqual((r["passa"], r["fora"], [x for x in r["cortados"] if x and x != "Fechar tudo"]), (False, [], []))

    def tearDown(self):
        self.pg.set_viewport_size({"width": 390, "height": 844})
        super().tearDown()

    def lanc(self, **quais):
        return [x for x in self.dados()["lancamentos"] if all(x.get(k) == v for k, v in quais.items())]

    def nova(self):
        self.ir("caixa")
        self.clicar('#nav [data-a="novo"]')

    def colar(self, texto):
        if not self.conta("#lf-codigo"):
            self.clicar('#folhas [data-a="lf-cod"]')
        self.pg.fill("#lf-codigo", texto)
        self.pg.wait_for_timeout(550)
        self.esperar()

    def test_a_conta_do_app_js_e_a_do_servidor(self):
        self.abrir(base(bancos=BANCOS))
        certa = linha()
        casos = [do_banco(), certa, f"{certa[:5]}.{certa[5:10]} {certa[10:]}", do_banco(fator="0000", valor=0), de_consumo(), pix(), pix(valor=""), pix(valor="0.00"), pix(nome="JOSÉ"),
                 pix()[:-3], pix().replace("230.00", "930.00"), certa[:-1], certa + "1", "", "pagar a luz", "123", "9" * 800, "https://exemplo.com/" + "9" * 40]
        casos += [boleto.ler(de_consumo(tipo=t))["codigo"] for t in "6789"] + [de_consumo(tipo=t) for t in "789"]
        casos += [x[:i] + str((int(x[i]) + 1) % 10) + x[i + 1:] for x in (certa, boleto.ler(de_consumo())["codigo"], de_consumo(), do_banco()) for i in (2, 3, 5, 12, 25, 32, 40)]
        for t in casos:
            try:
                quer = boleto.ler(t)
            except boleto.CodigoErrado as e:
                quer = {"erro": str(e)}
            self.assertEqual(self.pg.evaluate("t => window.GERENCIA_TESTE.lerCodigo(t)", t), quer, t[:60])
        for l in ({}, {"valor": 120}, {"data": "2026-11-09"}, {"valor": 1, "data": "2026-12-01"}, {"codigo": pix(valor="")}, {"codigo": de_consumo(tipo="7")}, {"codigo": "123"},
                  {"codigo": linha(fator="1630"), "data": "2026-11-16"}, {"codigo": linha(fator="1630"), "data": "2026-11-13"}):
            l = {"codigo": certa, "valor": 123.45, "data": "2026-11-10", **l}
            self.assertEqual(self.pg.evaluate("l => window.GERENCIA_TESTE.avisoCodigo(l)", l).replace("\u00a0", " "), boleto.conferir(l), l)

    def test_a_despesa_nova_pega_o_valor_e_o_dia_do_codigo(self):
        self.abrir(base(bancos=BANCOS))
        self.nova()
        self.assertEqual(self.conta("#lf-codigo"), 0)  # de início, fechado
        self.pg.fill("#lf-desc", "Curso de violão")
        certa = linha()
        self.colar(certa[:-2])
        self.assertIn(boleto.INCOMPLETO, self.folha_texto())
        self.clicar('#folhas [data-a="lf-salvar"].pri')
        self.assertEqual(self.lanc(), [])  # com o código pela metade, não grava
        self.colar(f"{certa[:5]}.{certa[5:10]} {certa[10:]}")
        self.assertEqual(self.pg.input_value("#lf-codigo"), certa)
        self.assertEqual(self.pg.input_value("#lf-valor"), "123,45")
        self.cabe()
        self.foto("nova")
        self.clicar('#folhas [data-a="lf-salvar"].pri')
        x, = self.lanc()
        self.assertEqual((x["valor"], x["data"], x["pago"], x["codigo"]), (123.45, "2026-11-10", False, certa))
        self.assertEqual(self.conta(".lanc-cod .msg-erro"), 0)
        self.clicar(".lanc-cod [data-a=cod-copiar]")
        self.pg.wait_for_function("() => /Código copiado/.test(document.body.innerText)")
        self.assertEqual(self.copiado(), certa)

    def test_o_que_a_pessoa_ja_escreveu_fica_e_a_lista_avisa(self):
        self.abrir(base(bancos=BANCOS, lancamentos=[{**CURSO, "valor": 120}]))
        self.ir("caixa")
        self.clicar('.lanc[data-id="curso"]')
        self.colar(linha())
        self.assertEqual(self.pg.input_value("#lf-valor"), "120,00")
        self.assertIn("Confira antes de pagar: o código é de R$ 123,45.", self.folha_texto().replace("\u00a0", " "))
        self.foto("confere")
        self.clicar('#folhas [data-a="lf-salvar"].pri')
        self.assertIn("Confira antes de pagar", self.texto(".lanc-cod"))
        self.foto("lista")
        self.pg.set_viewport_size({"width": 1280, "height": 900})
        self.esperar()
        self.cabe()
        self.foto("lista-1280")
        self.pg.set_viewport_size({"width": 320, "height": 800})
        self.esperar()
        self.cabe()
        self.pg.set_viewport_size({"width": 390, "height": 844})
        # pago: some da lista e da janela, e o código fica guardado para o desfazer
        self.clicar('.lanc[data-id="curso"] [data-a="lanc-pagar"]')
        self.esperar()
        if self.conta('#folhas .btn.pri'):
            self.clicar('#folhas .btn.pri')
        self.pg.wait_for_function("() => window.GERENCIA_TESTE.S.d.lancamentos[0].pago")
        self.assertEqual(self.conta(".lanc-cod"), 0)
        self.assertTrue(self.lanc()[0]["codigo"])

    def test_no_fixo_so_o_mes_do_codigo_e_apagar_tira(self):
        self.abrir(base(bancos=BANCOS, recorrencias=[FIXO]))
        self.ir("caixa")
        self.clicar('.lanc[data-id^="v:"]')
        self.colar(linha(valor=40000))
        self.clicar('#folhas [data-a="lf-salvar"][data-v="todos"]')
        x, = self.lanc()
        self.assertEqual((x["recorrencia"], x["competencia"], bool(x["codigo"])), ("r-cond", "2026-11", True))
        self.assertNotIn("codigo", self.dados()["recorrencias"][0])
        self.clicar('.lanc[data-id="%s"]' % x["id"])
        self.colar("")
        self.clicar('#folhas [data-a="lf-salvar"][data-v="este"]')
        self.assertNotIn("codigo", self.lanc()[0])

    def test_a_primeira_parcela_e_a_copia_sem_o_codigo(self):
        self.abrir(base(bancos=BANCOS))
        self.nova()
        self.pg.fill("#lf-desc", "Geladeira")
        self.colar(linha())
        self.clicar('#folhas [data-k="repete"][data-v="parcelado"]')
        self.pg.fill('[data-lf="vezes"]', "3")
        self.clicar('#folhas [data-a="lf-salvar"].pri')
        self.assertEqual([bool(x.get("codigo")) for x in self.lanc()], [True, False, False])
        self.js("(T.S.d.lancamentos = [Object.assign(%s, {codigo: '%s'})], T.render(), true)" % (__import__("json").dumps(CURSO), linha()))
        self.js("(T.abrirLancamento('curso'), true)")
        self.clicar('#folhas [data-a="lf-duplicar"]')
        self.assertEqual(self.js("T.LF.codigo"), "")

    def test_sem_o_campo_onde_nao_ha_boleto(self):
        self.abrir(base(bancos=BANCOS))
        self.nova()
        self.assertEqual(self.conta('#folhas [data-a="lf-cod"]'), 1)
        for tipo in ("receita", "aporte"):
            self.clicar(f'#folhas [data-a="lf-tipo"][data-v="{tipo}"]')
            self.assertEqual(self.conta('#folhas [data-a="lf-cod"]'), 0)

    def test_sem_area_de_transferencia(self):
        self.abrir(base(bancos=BANCOS, lancamentos=[{**CURSO, "codigo": linha()}]))
        self.ir("caixa")
        self.js("(Object.defineProperty(window, 'isSecureContext', { value: false, configurable: true }), true)")
        self.pg.evaluate("navigator.clipboard.writeText('nada')")
        self.clicar(".lanc-cod [data-a=cod-copiar]")
        self.pg.wait_for_function("() => /Código copiado/.test(document.body.innerText)")
        self.assertEqual(self.copiado(), linha())
        self.js("(document.execCommand = () => false, true)")
        self.clicar(".lanc-cod [data-a=cod-copiar]")
        self.pg.wait_for_function("() => /Não consegui copiar/.test(document.body.innerText)")
        self.js("(delete document.execCommand, Object.defineProperty(window, 'isSecureContext', { value: true, configurable: true }), true)")

    def test_a_camera(self):
        self.abrir(base(bancos=BANCOS))
        self.js("""(window.__lidos = [], window.BarcodeDetector = class { static async getSupportedFormats() { return ['itf', 'qr_code', 'ean_13']; }
            constructor(o) { window.__formatos = o.formats; } async detect() { return window.__lidos; } }, true)""")
        self.js("""(() => { const c = document.createElement('canvas'); c.width = 320; c.height = 240; c.getContext('2d').fillRect(0, 0, 320, 240);
            window.__gum = navigator.mediaDevices && navigator.mediaDevices.getUserMedia;
            if (!navigator.mediaDevices) Object.defineProperty(navigator, 'mediaDevices', { value: {}, configurable: true });
            navigator.mediaDevices.getUserMedia = async () => { setInterval(() => c.getContext('2d').fillRect(0, 0, 9, 9), 50); return c.captureStream(20); }; return true; })()""")
        self.nova()
        self.clicar('#folhas [data-a="lf-cod"]')
        self.clicar('#folhas [data-a="lf-cod-cam"]')
        self.pg.wait_for_selector("#camera .cam-dica >> text=Enquadre o código de barras ou o QR Code")
        self.assertEqual((self.texto("#camera .cam-titulo"), self.conta("#camera .cam-disparo")), ("Ler o código", 0))
        self.assertEqual(self.pg.evaluate("window.__formatos"), ["itf", "qr_code"])
        self.pg.evaluate("window.__lidos = [{ rawValue: '7891234567895' }]")  # o código do produto do lado não serve
        self.pg.wait_for_timeout(500)
        self.assertEqual(self.conta("#camera"), 1)
        self.pg.evaluate("c => { window.__lidos = [{ rawValue: c }]; }", do_banco(fator=FATOR))
        self.pg.wait_for_selector("#camera", state="detached")
        self.esperar()
        self.assertEqual((self.pg.input_value("#lf-codigo"), self.pg.input_value("#lf-valor")), (linha(), "123,45"))
        # a câmera negada diz o que fazer
        self.js("(navigator.mediaDevices.getUserMedia = async () => { throw Object.assign(new Error('x'), { name: 'NotAllowedError' }); }, true)")
        self.clicar('#folhas [data-a="lf-cod-cam"]')
        self.pg.wait_for_selector("#camera >> text=ou cole o código.")
        self.assertEqual(self.conta('#camera [data-a="cam-galeria"]'), 0)
        self.clicar('#camera [data-a="cam-fechar"]')
        self.js("(window.BarcodeDetector = class { constructor() { throw new Error('sem leitor'); } }, true)")
        self.clicar('#folhas [data-a="lf-cod-cam"]')
        self.pg.wait_for_function("() => /Este navegador não lê códigos/.test(document.body.innerText)")
        self.js("(delete window.BarcodeDetector, true)")


if __name__ == "__main__":
    unittest.main()
