"""Benefícios lidos pela IA com o servidor de verdade (tema escuro e claro, celular e computador): a página dos
benefícios de um cartão inventado (servida aqui mesmo) lida pela IA simulada, a conferência (a anuidade fica de fora),
o cadastro ligado à conta e ao cartão, a lista com Cadastrar e Ler com IA lado a lado e do mesmo tamanho, e nada
passando da largura. Banco, cartão e pessoas inventados."""
import json
import sys
import threading
import urllib.request
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from playwright.sync_api import sync_playwright
from _confere import igual, tem, sim, estado, ir_mais

def foto(pg, sel, caminho):
    """A captura de um cartão; redesenhado na hora (o render depois de salvar), tenta de novo: é só a imagem, não confere nada."""
    for _ in range(3):
        try:
            pg.locator(sel).screenshot(path=caminho)
            return
        except Exception:
            pg.wait_for_timeout(400)

SP = sys.argv[1]
B = "http://localhost:8099/"
erros = []
PAGINA = """<html><head><title>Cartão Coral Black</title></head><body><h1>Benefícios do cartão Coral Black</h1><ul>
<li>6 acessos à sala VIP por ano, com 1 acompanhante</li><li>US$ 100 em créditos de uso por mês no app parceiro</li>
<li>Seguro viagem internacional para toda a família</li><li>Anuidade de R$ 1.200,00</li>
<li>Anuidade grátis com R$ 50 mil investidos</li></ul></body></html>""".encode()


class Pagina(BaseHTTPRequestHandler):
    def log_message(self, *a):
        pass

    def do_GET(self):
        self.send_response(200)
        self.send_header("Content-Type", "text/html; charset=utf-8")
        self.send_header("Content-Length", str(len(PAGINA)))
        self.end_headers()
        self.wfile.write(PAGINA)


srv = ThreadingHTTPServer(("127.0.0.1", 0), Pagina)
threading.Thread(target=srv.serve_forever, daemon=True).start()
URL = f"http://127.0.0.1:{srv.server_address[1]}/coral-black"


def req(p, c=None, m="GET"):
    r = urllib.request.Request(B + p, data=json.dumps(c).encode() if c is not None else None, method=m, headers={"Content-Type": "application/json"})
    return json.loads(urllib.request.urlopen(r).read())


# um banco inventado com a conta da Ana e o cartão Black
d = req("api/state")
d["bancos"] = [{"id": "b-coral", "nome": "Banco Coral", "cor": "#FF7A59", "contas": [
    {"id": "k-ana", "pessoa": "Ana", "cartao": True, "cartao_nivel": "Black", "fechamento": 5, "vencimento": 12}]}]
req("api/state", d, "PUT")

with sync_playwright() as p:
    b = p.chromium.launch()
    pg = b.new_page(viewport={"width": 390, "height": 844}, device_scale_factor=2, color_scheme="dark")
    pg.set_default_timeout(8000)
    pg.on("pageerror", lambda e: erros.append("PAGEERROR " + str(e)))
    pg.on("console", lambda m: erros.append(m.text) if m.type == "error" else None)
    pg.goto(B)
    pg.wait_for_timeout(600)
    ir_mais(pg, "beneficios")
    # 1.142.0 (o dono: "fazer igual resolvia, o adicionar já mostra lá no topo as opções com IA"): a leitura com IA nos
    # quadrinhos do alto do Novo benefício, e o Explicar com IA embaixo. 1.174.0 (o dono: "novo beneficio tira fora, já tem o
    # adicionar lá em cima"; "botão precisa sair daqui e ser o padrão lá de cima e dai lá no de cima poder escolher se quer
    # cadastrar beneficio ou oportunidade"): nenhum botão de novo nos cartões; o Adicionar abre a escolha
    igual(pg.evaluate("[...document.querySelectorAll('#beneficios > .btn, #ben-cartoes > .btn, #metas > .btn')].map(b => b.textContent.trim())"),
          [], "sem o Novo benefício e o Nova oportunidade nos cartões")
    def novo(qual):
        pg.click('[data-a="novo"]:visible')
        pg.wait_for_selector(f'#folhas [data-a="{qual}"]')
        igual(pg.evaluate("[...document.querySelectorAll('#folhas .op-t b')].map(b => b.textContent)"), ["Benefício", "Oportunidade"], "o Adicionar: Benefício ou Oportunidade")
        pg.click(f'#folhas [data-a="{qual}"]')

    novo("ben-novo")
    pg.wait_for_selector('#folhas .imp-campo')
    ordem = pg.evaluate("[...document.querySelectorAll('#folhas .folha-corpo > *')].map(c => c.querySelector('#fben-nome') ? 'nome' : c.matches('.imp-campo') ? 'ia' : c.matches('.ben-explicar') ? 'explicar' : '').filter(Boolean)")
    igual(ordem, ["nome", "ia", "explicar"], "o Nome em primeiro, a leitura depois dele, o Explicar no fim")
    pg.screenshot(path=f"{SP}/shots/ben-novo-escuro.png")
    pg.click('[data-a="origem-modo"][data-v="conta"]')  # 1.135.0: Nenhum, Conta ou Fixo; depois a conta
    pg.click('[data-a="fben-origem"][data-v="conta:k-ana"]')
    pg.click('#folhas .imp-tile[data-ini="texto"]')
    pg.wait_for_selector("#bler-txt")
    igual(pg.inner_text("#folhas .folha-cab h2").strip(), "Colar mensagem", "o Colar mensagem por cima do Novo benefício")
    pg.fill("#bler-txt", URL)
    pg.locator("#bler-txt").dispatch_event("input")
    pg.screenshot(path=f"{SP}/shots/ben-ler-escuro.png")
    pg.click('#folhas [data-a="bler-ler"]')
    pg.wait_for_selector("#folhas .bler-it", timeout=15000)
    itens = pg.evaluate("[...document.querySelectorAll('#folhas .bler-it')].map(b => b.innerText.replace(/\\s+/g, ' ').trim())")
    igual(itens, ["Sala VIP 6 por ano · com 1 acompanhante", "Créditos de uso US$ 100 por mês", "Seguro viagem Vantagem", "Sem anuidade Investindo R$ 50 mil"],
          "a página lida pela IA: a anuidade fica de fora; a anuidade grátis com R$ 50 mil investidos vem em Oportunidades (1.54)")
    tem(pg.inner_text("#folhas .bler-sec"), "Oportunidades", "as oportunidades embaixo dos benefícios")
    tem(pg.inner_text("#folhas .da-intro"), "De Banco Coral · Ana · Black.", "de onde vêm")
    pg.screenshot(path=f"{SP}/shots/ben-conferir-escuro.png")
    pg.click('#folhas [data-a="bler-salvar"]')
    pg.wait_for_timeout(800)
    igual(pg.locator("#folhas .folha").count(), 0, "cadastrou: fecha também o Novo benefício")
    bs = estado(pg)["beneficios"]
    igual([(x["nome"], x["origem"], x["tipo"], x.get("total"), x.get("moeda"), x["renova"]) for x in bs],
          [("Sala VIP", "conta:k-ana", "contagem", 6, None, "ano"), ("Créditos de uso", "conta:k-ana", "saldo", 100, "USD", "mes"),
           ("Seguro viagem", "conta:k-ana", "vantagem", None, None, "nunca")], "os três cadastrados no servidor, ligados ao cartão")
    igual(pg.locator(".mais-painel .ben-grupo .ben-row").count(), 3, "a lista com os três (1.161.0: os do cartão, no Benefícios de Cartões)")
    foto(pg, ".mais-painel", f"{SP}/shots/ben-lista-escuro.png")
    mt = estado(pg)["metas"]
    igual([(x["tipo"], x["origem"], x["valor"], x["ganha"]) for x in mt], [("investido", "conta:k-ana", 50000, "Sem anuidade")], "a oportunidade, no servidor")
    igual(pg.evaluate("[...document.querySelectorAll('#metas .ben-row')].map(r => r.innerText.replace(/\\s+/g, ' ').trim())"),
          ["Sem anuidade Banco Coral · Ana · Black · com R$ 50 mil investidos faltam R$ 50 mil tem R$ 0"], "Oportunidades: quanto falta")
    foto(pg, "#metas", f"{SP}/shots/ben-oportunidades-escuro.png")
    novo("meta-nova")
    pg.wait_for_selector('#folhas .imp-campo')
    igual(pg.evaluate("document.querySelector('#folhas .folha-corpo > .campo + .campo').matches('.imp-campo')"), True, "a Nova oportunidade com a leitura logo depois do O que ganha")
    pg.screenshot(path=f"{SP}/shots/ben-nova-oportunidade-escuro.png")
    pg.click('#folhas .folha-cab [data-a="fechar"]')
    pg.wait_for_timeout(300)
    uso = req("api/ia/uso")
    tem(json.dumps(uso, ensure_ascii=False), "beneficios", "conta no Uso da IA")
    pg.close()

    for nome, vp, esquema in (("claro-320", {"width": 320, "height": 800}, "light"), ("computador", {"width": 1280, "height": 900}, "light")):
        pg = b.new_page(viewport=vp, device_scale_factor=2, color_scheme=esquema)
        pg.set_default_timeout(8000)
        pg.on("pageerror", lambda e: erros.append("PAGEERROR " + str(e)))
        pg.goto(B)
        pg.wait_for_timeout(500)
        ir_mais(pg, "beneficios")
        largura = pg.evaluate("[document.documentElement.scrollWidth, innerWidth]")
        sim(largura[0] <= largura[1], f"{nome}: nada passa da largura", largura)
        corta = pg.evaluate("[...document.querySelectorAll('.mais-painel .btn')].filter(b => b.getClientRects().length && b.scrollWidth > b.clientWidth + 1).map(b => b.textContent.trim())")
        igual(corta, [], f"{nome}: os botões sem cortar")
        foto(pg, "#beneficios", f"{SP}/shots/ben-lista-{nome}.png")
        foto(pg, "#metas", f"{SP}/shots/ben-oportunidades-{nome}.png")
        pg.click('[data-a="novo"]:visible')
        pg.screenshot(path=f"{SP}/shots/ben-adicionar-{nome}.png")
        pg.click('#folhas [data-a="ben-novo"]')
        pg.wait_for_selector('#folhas .imp-campo')
        corta = pg.evaluate("[...document.querySelectorAll('#folhas .imp-tile')].filter(b => b.scrollWidth > b.clientWidth + 1).map(b => b.textContent.trim())")
        igual(corta, [], f"{nome}: os quadrinhos sem cortar")
        pg.screenshot(path=f"{SP}/shots/ben-novo-{nome}.png")
        pg.click('[data-a="origem-modo"][data-v="conta"]')
        pg.click('[data-a="fben-origem"][data-v="conta:k-ana"]')
        pg.click('#folhas .imp-tile[data-ini="texto"]')
        pg.wait_for_selector("#bler-txt")
        pg.fill("#bler-txt", "6 acessos à sala VIP por ano\nFrete grátis")
        pg.locator("#bler-txt").dispatch_event("input")
        pg.click('#folhas [data-a="bler-ler"]')
        pg.wait_for_selector("#folhas .bler-it", timeout=15000)
        largura = pg.evaluate("[document.documentElement.scrollWidth, innerWidth]")
        sim(largura[0] <= largura[1], f"{nome}: a conferência cabe", largura)
        igual(pg.evaluate("[...document.querySelectorAll('#folhas .bler-it')].map(b => [b.getAttribute('aria-checked'), (b.querySelector('em') || {}).textContent || ''])"),
              [["false", "já cadastrado"], ["true", ""]], f"{nome}: o que já está cadastrado vem desmarcado")
        pg.screenshot(path=f"{SP}/shots/ben-conferir-{nome}.png")
        pg.close()
    print("ERROS", erros)
    b.close()
srv.shutdown()
