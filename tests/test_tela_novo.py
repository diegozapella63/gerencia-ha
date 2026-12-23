"""«Adicionar pelo CorrerIA» (1.121.0), a tela: o app dentro de um quadro (iframe) da mesma origem, como o CorrerIA abre,
com o servidor de verdade (salva de verdade). Uma página de mentira no mesmo endereço do servidor (o Playwright responde
por ela) põe o quadro e guarda os avisos que chegam dele.

- <tela>/?novo=<tipo>&janela=1: só a janela de cadastro daquele tipo, na página toda; os avisos pronto, salvo (com o nome)
  e fechou; o Adicionar e abrir outro (1.163.0: o aviso adicionado de cada um, a janela aberta e o fechou no fim); a ordem
  {novo: 'fechar'} com e sem mudança; as sub-janelas e a caixa de seleção sem entradas no histórico (o
  history.length da página de cima, que um pushState de dentro do quadro também sobe); um tipo que não há.
- /app/<slug>/novo/<tipo> (o painel do Home Assistant passa o caminho por home-assistant/properties): o app de sempre com a
  janela já aberta e a entrada no histórico de sempre.

O correria.json com o tela e os novos: tests/test_novo_correria.py. Dados inventados (Ana, Beto)."""
import json
import os
import unittest

from tests.base import Servidor, iniciar_playwright
from tests.tela_base import sync_playwright

MOLDURA = """<!doctype html><html><head><meta charset="utf-8"><title>Moldura</title></head><body style="margin:0">
<script>
window.avisos = [];
window.origens = [];  // a origem que o quadro pede em cada aviso (o postMessage desta página, chamado de lá)
const enviar = window.postMessage.bind(window);
window.postMessage = (m, o, ...r) => { origens.push(o); return enviar(m, o, ...r); };
addEventListener('message', e => {
  // pelo postMessage trocado abaixo, o source é esta página (quem chamou a função): basta a origem e o novo
  if (e.origin === location.origin && e.data && e.data.novo) avisos.push(e.data);
});
window.abrir = (q) => {
  const v = document.getElementById('q'); if (v) v.remove();
  avisos.length = 0; origens.length = 0;
  const f = document.createElement('iframe');
  f.id = 'q'; f.name = 'q'; f.src = /^http/.test(q) ? q : '/' + q; f.style.cssText = 'border:0;display:block;width:390px;height:700px';
  document.body.appendChild(f);
};
window.ordem = (m, origem) => document.getElementById('q').contentWindow.postMessage(m, origem || location.origin);
</script></body></html>"""

TITULOS = {"despesa": "Nova despesa", "receita": "Novo recebimento", "aporte": "Novo aporte", "investimento": "Novo investimento",
           "fixo": "Nova despesa", "banco": "Novo banco", "beneficio": "Novo benefício", "oportunidade": "Nova oportunidade",
           "categoria": "Nova categoria"}  # 1.181.0


@unittest.skipUnless(sync_playwright, "precisa do playwright")
class TestJanelaDoCorreria(unittest.TestCase):
    maxDiff = None

    @classmethod
    def setUpClass(cls):
        cls.s = Servidor()
        cls.pw = iniciar_playwright()
        cls.b = cls.pw.chromium.launch()
        cls.ctx = cls.b.new_context(timezone_id="America/Sao_Paulo", locale="pt-BR", viewport={"width": 390, "height": 700})
        cls.ctx.set_default_timeout(8000)
        cls.moldura = cls.s.url + "/moldura.html"
        cls.ctx.route(cls.moldura, lambda r: r.fulfill(status=200, content_type="text/html; charset=utf-8", body=MOLDURA))
        cls.pg = cls.ctx.new_page()
        cls.erros = []
        cls.pg.on("pageerror", lambda e: cls.erros.append(str(e)))
        cls.pg.goto(cls.moldura)

    @classmethod
    def tearDownClass(cls):
        cls.b.close()
        cls.pw.stop()
        cls.s.parar()

    def setUp(self):
        self.gravar(lancamentos=[], recorrencias=[], bancos=[], investimentos=[], beneficios=[], metas=[])

    def tearDown(self):
        erros, self.erros[:] = list(self.erros), []
        self.assertEqual(erros, [], "nenhum erro na página")

    # ---- ajudantes
    def gravar(self, **campos):
        _, _, d = self.s.get("/api/state")
        d.update(campos)
        self.assertEqual(self.s.put("/api/state", d)[0], 200)

    def dados(self):
        return self.s.get("/api/state")[2]

    def abrir(self, q, espera="pronto"):
        self.pg.evaluate("q => abrir(q)", q)
        if espera:
            self.esperar_aviso(espera)

    def avisos(self):
        return self.pg.evaluate("() => JSON.parse(JSON.stringify(avisos))")

    def esperar_aviso(self, novo, n=1):
        self.pg.wait_for_function("([novo, n]) => avisos.filter(a => a.novo === novo).length >= n", arg=[novo, n])

    @property
    def fr(self):
        """O quadro (o app) de agora: cada abrir põe um novo."""
        return self.pg.wait_for_selector("#q", state="attached").content_frame()

    def ordem(self, m=None):
        self.pg.evaluate("m => ordem(m)", m or {"novo": "fechar"})
        self.pg.wait_for_timeout(80)

    def titulo(self):
        """O título da janela do quadro, ou None (sem janela)."""
        return self.fr.evaluate("() => { const f = document.querySelector('#folhas .folha.on'); return f ? f.querySelector('.folha-cab h2').innerText.trim() : null; }")

    def historico(self):
        return self.pg.evaluate("() => history.length")

    def visivel(self, sel):
        return self.fr.evaluate("s => { const e = document.querySelector(s); return !!e && getComputedStyle(e).display !== 'none' && e.getClientRects().length > 0; }", sel)

    # ---- a janela só do cadastro
    def test_so_a_janela_na_pagina_toda_e_salva_de_verdade(self):
        h0 = self.historico()
        self.abrir("?novo=despesa&janela=1")
        self.assertEqual(self.avisos(), [{"novo": "pronto", "tipo": "despesa"}])
        self.assertEqual(self.titulo(), "Nova despesa")
        for sel in ("#app", "#nav", "#folhas .veu"):
            self.assertFalse(self.visivel(sel), f"{sel}: sem o app atrás, sem a barra de baixo, sem a sombra escura")
        caixa = self.fr.evaluate("() => { const r = document.querySelector('#folhas .folha').getBoundingClientRect(); return [r.left, r.top, r.width, r.height]; }")
        self.assertEqual(caixa, [0, 0, 390, 700], "a página é a janela")
        fundo = self.fr.evaluate("() => [getComputedStyle(document.body).backgroundColor, getComputedStyle(document.querySelector('#folhas .folha')).backgroundColor, getComputedStyle(document.querySelector('#folhas .folha')).borderRadius]")
        self.assertEqual(fundo[0], fundo[1], "o fundo da página é o do cartão")
        self.assertEqual(fundo[2], "0px")
        self.fr.locator("#lf-valor").click()
        self.fr.locator("#lf-valor").press_sequentially("3250")
        self.fr.locator("#lf-desc").fill("Feira da Ana")
        self.fr.locator('.folha-pe .btn.pri[data-a="lf-salvar"]').click()
        self.esperar_aviso("salvo")
        self.assertEqual(self.avisos(), [{"novo": "pronto", "tipo": "despesa"}, {"novo": "salvo", "tipo": "despesa", "nome": "Feira da Ana"}])
        l = [x for x in self.dados()["lancamentos"] if x["descricao"] == "Feira da Ana"]
        self.assertEqual([(x["tipo"], x["valor"]) for x in l], [("despesa", 32.5)], "gravado no servidor")
        self.assertIsNone(self.titulo(), "a janela fechou")
        self.assertEqual(self.historico(), h0, "nenhuma entrada no histórico")

    def test_fechar_sem_mudanca(self):
        self.abrir("?novo=receita&janela=1")
        self.assertEqual(self.titulo(), "Novo recebimento")
        self.ordem()
        self.esperar_aviso("fechou")
        self.assertEqual(self.avisos(), [{"novo": "pronto", "tipo": "receita"}, {"novo": "fechou", "tipo": "receita"}])
        self.assertIsNone(self.titulo())

    def test_fechar_com_mudanca_pergunta_e_a_segunda_fecha_sem_salvar(self):
        self.abrir("?novo=despesa&janela=1")
        self.fr.locator("#lf-desc").fill("Padaria do Beto")
        self.ordem()
        self.assertTrue(self.visivel(".sair-caixa"), "a pergunta «Salvar as mudanças?»")
        self.assertIn("Salvar as mudanças?", self.fr.locator(".sair-caixa").inner_text())
        self.assertEqual(self.titulo(), "Nova despesa", "a janela continua atrás da pergunta")
        self.assertEqual([a["novo"] for a in self.avisos()], ["pronto"], "ainda não fechou")
        self.ordem()
        self.esperar_aviso("fechou")
        self.assertEqual(self.avisos()[-1], {"novo": "fechou", "tipo": "despesa"})
        self.assertFalse(any(x["descricao"] == "Padaria do Beto" for x in self.dados()["lancamentos"]), "nada salvo")

    def test_1_182_o_voltar_do_alto_volta_ao_adicionar(self):
        """1.182.0 (o dono, com o print do Lançar horas aberto pelo Adicionar do CorrerIA: "o botão voltar daqui deveria voltar
        a tela anterior do adicionar"): a janela do CorrerIA com o ‹ Voltar antes do título, fora do Tab; sem mudança, avisa
        fechou (o CorrerIA volta ao menu); com mudança, a pergunta antes; a sub-janela não tem o ‹."""
        self.abrir("?novo=despesa&janela=1")
        cab = self.fr.evaluate("""() => [...document.querySelector('#folhas .folha-cab').children].map((e) => e.tagName === 'H2' ? 'h2'
            : (e.getAttribute('aria-label') || e.className))""")
        self.assertEqual(cab[0], "Voltar", "o ‹ primeiro, antes do título")
        self.assertEqual(cab[1], "h2")
        self.assertEqual(cab[-1], "Fechar")
        b = self.fr.locator('.folha-cab [data-a="folha-voltar"]')
        self.assertEqual(b.get_attribute("tabindex"), "-1", "fora do Tab")
        caixa = self.fr.evaluate("() => { const r = document.querySelector('.folha-volta').getBoundingClientRect(); return [Math.round(r.width), Math.round(r.height), r.left >= 0]; }")
        self.assertEqual(caixa, [44, 44, True], "44 px, dentro da tela")
        self.fr.locator(".imp-tile").first.click()
        self.assertNotEqual(self.titulo(), "Nova despesa", "a sub-janela abre por cima")
        self.assertEqual(self.fr.locator('.folha-cab [data-a="folha-voltar"]').count(), 0, "a sub-janela sem o ‹: o X volta para a de baixo")
        self.ordem()
        self.assertEqual(self.titulo(), "Nova despesa")
        b.click()
        self.esperar_aviso("fechou")
        self.assertEqual(self.avisos(), [{"novo": "pronto", "tipo": "despesa"}, {"novo": "fechou", "tipo": "despesa"}])
        self.assertIsNone(self.titulo())
        # com mudança: a pergunta «Salvar as mudanças?»; o Descartar fecha sem salvar
        self.abrir("?novo=despesa&janela=1")
        self.fr.locator("#lf-desc").fill("Mercado da Ana")
        self.fr.locator('.folha-cab [data-a="folha-voltar"]').click()
        self.assertTrue(self.visivel(".sair-caixa"), "a pergunta antes de voltar")
        self.assertEqual([a["novo"] for a in self.avisos()], ["pronto"])
        self.fr.locator('.sair-caixa [data-a="sair-descartar"]').click()
        self.esperar_aviso("fechou")
        self.assertFalse(any(x["descricao"] == "Mercado da Ana" for x in self.dados()["lancamentos"]), "nada salvo")

    def test_o_x_e_o_descartar_avisam_fechou(self):
        self.abrir("?novo=banco&janela=1")
        self.fr.locator('.folha-cab [data-a="fechar"]').click()
        self.esperar_aviso("fechou")
        self.assertEqual(self.avisos()[-1], {"novo": "fechou", "tipo": "banco"})
        self.abrir("?novo=banco&janela=1")
        self.fr.locator("#b-nome").fill("Banco Azul")
        self.fr.locator('.folha-cab [data-a="fechar"]').click()
        self.fr.locator('.sair-caixa [data-a="sair-descartar"]').click()
        self.esperar_aviso("fechou")
        self.assertEqual(self.avisos(), [{"novo": "pronto", "tipo": "banco"}, {"novo": "fechou", "tipo": "banco"}])
        self.assertEqual(self.dados()["bancos"], [])

    def test_a_pergunta_salvar_avisa_salvo(self):
        self.abrir("?novo=banco&janela=1")
        self.fr.locator("#b-nome").fill("Banco Verde")
        self.ordem()
        self.fr.locator('.sair-caixa [data-a="sair-salvar"]').click()
        self.esperar_aviso("salvo")
        self.assertEqual(self.avisos()[-1], {"novo": "salvo", "tipo": "banco", "nome": "Banco Verde"})
        self.assertEqual([b["nome"] for b in self.dados()["bancos"]], ["Banco Verde"])

    def test_ordem_so_da_pagina_em_volta_e_da_mesma_origem(self):
        self.abrir("?novo=despesa&janela=1")
        self.ordem({"novo": "abrir"})
        self.ordem({"tipo": "despesa"})
        self.fr.evaluate("() => window.postMessage({novo: 'fechar'}, location.origin)")  # do próprio quadro, não da página em volta
        # da página em volta, mas dizendo outra origem (como chegaria de outro site)
        self.pg.evaluate("() => document.getElementById('q').contentWindow.dispatchEvent(new MessageEvent('message', {data: {novo: 'fechar'}, origin: 'https://outro.exemplo', source: window}))")
        self.pg.wait_for_timeout(100)
        self.assertEqual(self.titulo(), "Nova despesa", "só a ordem fechar, só da página em volta e da mesma origem")
        self.assertEqual([a["novo"] for a in self.avisos()], ["pronto"])
        self.pg.evaluate("() => document.getElementById('q').contentWindow.dispatchEvent(new MessageEvent('message', {data: {novo: 'fechar'}, origin: location.origin, source: window}))")
        self.esperar_aviso("fechou")
        self.assertEqual(self.pg.evaluate("() => [...new Set(origens)]"), [self.s.url], "os avisos só para a mesma origem")

    def test_sub_janela_e_caixa_de_selecao_sem_historico(self):
        # um recebimento fixo faz aparecer a caixa «Descontado de» na Nova despesa
        self.gravar(recorrencias=[{"id": "r-sal", "tipo": "receita", "descricao": "Salário da Ana", "valor": 5000, "dia": 5, "inicio": "2026-01", "fim": None}])
        h0 = self.historico()
        self.abrir("?novo=despesa&janela=1")
        self.fr.locator('.imp-tile[data-ini="texto"]').click()
        self.assertEqual(self.titulo(), "Colar mensagem", "a sub-janela abre por cima")
        self.assertEqual(self.historico(), h0)
        self.ordem()
        self.assertEqual(self.titulo(), "Nova despesa", "o fechar fecha só a de cima, como o X")
        self.assertEqual([a["novo"] for a in self.avisos()], ["pronto"])
        # o selectsheet.js deixa a caixa sem pointer-events: o toque cai no que está embaixo, e ele acha a caixa pela posição
        self.fr.locator("#lf-vinc").click(force=True)
        self.fr.wait_for_selector(".ss-wrap .ss-opt")
        self.assertEqual(self.historico(), h0, "a caixa de seleção também sem entrada")
        self.fr.locator(".ss-wrap .ss-opt", has_text="Salário da Ana").click()
        self.fr.wait_for_function("() => document.getElementById('lf-vinc') && document.getElementById('lf-vinc').value === 'r-sal'")
        self.fr.wait_for_selector(".ss-wrap", state="detached")
        self.assertEqual(self.titulo(), "Nova despesa", "escolher fecha só a caixa")
        self.fr.locator("#lf-vinc").click(force=True)
        self.fr.wait_for_selector(".ss-wrap .ss-opt")
        self.ordem()
        self.fr.wait_for_selector(".ss-wrap", state="detached")
        self.assertEqual(self.titulo(), "Nova despesa", "com a caixa aberta, o fechar fecha só a caixa")
        self.assertEqual(self.historico(), h0)
        self.fr.locator('.folha-cab [data-a="fechar"]').click()
        self.fr.locator('.sair-caixa [data-a="sair-descartar"]').click()
        self.esperar_aviso("fechou")
        self.assertEqual(self.historico(), h0, "nenhuma entrada do começo ao fim")

    def test_tipo_que_nao_ha(self):
        self.abrir("?novo=nave&janela=1", espera="fechou")
        self.assertEqual(self.avisos(), [{"novo": "fechou", "tipo": "nave", "erro": "tipo"}])
        self.assertIsNone(self.titulo())
        self.abrir("?janela=1", espera="fechou")
        self.assertEqual(self.avisos(), [{"novo": "fechou", "tipo": "", "erro": "tipo"}])

    def test_cada_novo_do_correria_json_abre_a_sua_janela(self):
        _, _, d = self.s.get("/api/state")
        d["ajustes"]["correria"] = True
        self.assertEqual(self.s.put("/api/state", d)[0], 200)
        with open(os.path.join(self.s.dirs["share"], "correria.json"), encoding="utf-8") as f:
            novos = json.load(f)["novos"]
        self.assertEqual([n["tipo"] for n in novos], list(TITULOS))
        for n in novos:
            self.abrir(f"?novo={n['tipo']}&janela=1")
            self.assertEqual((n["tipo"], self.titulo()), (n["tipo"], TITULOS[n["tipo"]]))
            self.assertEqual(self.avisos(), [{"novo": "pronto", "tipo": n["tipo"]}])
            self.ordem()
            self.esperar_aviso("fechou")

    def test_salva_o_fixo_e_o_beneficio_com_o_nome(self):
        self.abrir("?novo=fixo&janela=1")
        self.assertEqual(self.fr.locator('.folha [data-a="lf-set"][data-k="repete"].on').get_attribute("data-v"), "mensal", "a Nova despesa já em Todo mês")
        self.fr.locator("#lf-valor").click()
        self.fr.locator("#lf-valor").press_sequentially("9990")
        self.fr.locator("#lf-desc").fill("Internet da casa")
        self.fr.locator('.folha-pe .btn.pri[data-a="lf-salvar"]').click()
        self.esperar_aviso("salvo")
        self.assertEqual(self.avisos()[-1], {"novo": "salvo", "tipo": "fixo", "nome": "Internet da casa"})
        self.assertEqual([(r["descricao"], r["valor"]) for r in self.dados()["recorrencias"]], [("Internet da casa", 99.9)])
        self.abrir("?novo=beneficio&janela=1")
        self.fr.locator("#fben-nome").fill("Sala VIP da Ana")
        self.fr.locator("#fben-total").fill("4")
        self.fr.locator('.folha-pe [data-a="fben-salvar"]:not([data-mais])').click()
        self.esperar_aviso("salvo")
        self.assertEqual(self.avisos()[-1], {"novo": "salvo", "tipo": "beneficio", "nome": "Sala VIP da Ana"})

    def test_1_163_o_adicionar_e_abrir_outro_avisa_cada_um(self):
        """1.163.0 (o dono, com o print de uma janela aberta pelo Adicionar do CorrerIA: "Tem vários locais que ainda não
        aparece o Adicionar e abrir outro"): também na janela; cada um avisa adicionado (com o nome), a janela fica aberta e
        limpa, sem entrada no histórico; fechar depois só deles avisa fechou (a página em volta já soube de cada um)."""
        h0 = self.historico()
        self.abrir("?novo=despesa&janela=1")
        outro = self.fr.locator('.folha-pe .btn.outro[data-a="lf-salvar"]')
        self.assertEqual(outro.inner_text().strip(), "Adicionar e lançar outro")
        for valor, nome in (("3250", "Feira da Ana"), ("1200", "Padaria do Beto")):
            self.fr.locator("#lf-valor").click()
            self.fr.locator("#lf-valor").press_sequentially(valor)
            self.fr.locator("#lf-desc").fill(nome)
            outro.click()
            self.esperar_aviso("adicionado", 1 if nome == "Feira da Ana" else 2)
            self.assertEqual(self.avisos()[-1], {"novo": "adicionado", "tipo": "despesa", "nome": nome})
            self.assertEqual(self.titulo(), "Nova despesa", "a janela continua aberta")
            self.assertEqual(self.fr.input_value("#lf-desc"), "", "limpa")
        self.assertEqual(sorted(x["descricao"] for x in self.dados()["lancamentos"]), ["Feira da Ana", "Padaria do Beto"], "gravados no servidor")
        self.assertEqual(self.historico(), h0, "nenhuma entrada no histórico")
        self.ordem()
        self.esperar_aviso("fechou")
        self.assertEqual([a["novo"] for a in self.avisos()], ["pronto", "adicionado", "adicionado", "fechou"], "sem o salvo: já soube de cada um")
        self.assertIsNone(self.titulo())
        # depois de um outro, o Adicionar verde avisa salvo com o nome do último (não o do primeiro)
        self.abrir("?novo=banco&janela=1")
        self.fr.locator("#b-nome").fill("Banco Azul")
        self.fr.locator('.folha-pe .btn.outro[data-a="b-salvar"]').click()
        self.esperar_aviso("adicionado")
        self.fr.locator("#b-nome").fill("Banco Verde")
        self.fr.locator('.folha-pe .btn.pri[data-a="b-salvar"]').click()
        self.esperar_aviso("salvo")
        self.assertEqual(self.avisos(), [{"novo": "pronto", "tipo": "banco"}, {"novo": "adicionado", "tipo": "banco", "nome": "Banco Azul"},
                                         {"novo": "salvo", "tipo": "banco", "nome": "Banco Verde"}])
        self.assertIsNone(self.titulo(), "o verde fecha")
        self.assertEqual(sorted(b["nome"] for b in self.dados()["bancos"]), ["Banco Azul", "Banco Verde"])

    # ---- /app/<slug>/novo/<tipo>
    def test_caminho_novo_abre_o_app_com_a_janela(self):
        self.abrir("", espera=None)
        self.fr.wait_for_selector('#nav [data-a="novo"]')
        h0 = self.historico()
        self.pg.evaluate("() => ordem({type: 'home-assistant/properties', route: {prefix: '/app/teste', path: '/novo/receita'}}, '*')")
        self.fr.wait_for_function("() => !!document.querySelector('#folhas .folha.on')")
        self.assertEqual(self.titulo(), "Novo recebimento")
        self.assertTrue(self.visivel("#nav"), "o app de sempre, com a barra de baixo")
        self.assertTrue(self.visivel("#app"))
        self.assertEqual(self.historico(), h0 + 1, "a entrada no histórico de sempre")
        self.assertEqual(self.avisos(), [], "fora da janela, nenhum aviso para a página em volta")
        self.pg.evaluate("() => history.back()")  # o Voltar (a entrada é do quadro, no histórico da página toda)
        self.fr.wait_for_function("() => !document.querySelector('#folhas .folha.on')")
        self.assertIsNone(self.titulo(), "o Voltar fecha a janela")
        self.pg.evaluate("() => ordem({type: 'home-assistant/properties', route: {prefix: '/app/teste', path: '/novo/nave'}}, '*')")
        self.pg.wait_for_timeout(150)
        self.assertIsNone(self.titulo(), "um tipo que não há só abre o app")


if __name__ == "__main__":
    unittest.main()
