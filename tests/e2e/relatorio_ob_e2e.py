"""1.143.0 (o dono: "dom mesmo jeito que temos o relatório de patrimonio, quero um relatório de oportunidades e beneficios"):
o Relatório de oportunidades e benefícios com o servidor de verdade (dados de exemplo e benefícios inventados): abre de Mais
como uma tela do app, no tema dele, com o cabeçalho dos relatórios (GerencIA · finanças, a contagem e quando) e a CorrerIA
Code no fim; os Filtros (Tudo, Benefícios, Oportunidades) trocam as seções e o nome do PDF, sem empilhar páginas; Baixar
PDF baixa o arquivo de verdade; no computador, na barra lateral. Capturas no escuro (celular) e no claro (computador)."""
import sys, json, re, zlib, shutil, subprocess, urllib.request
from datetime import date, timedelta
from playwright.sync_api import sync_playwright
from _confere import igual, tem, sem, sim
SP = sys.argv[1]; erros = []
B = 'http://localhost:8099/'
def req(p, c=None, m='GET'):
    r = urllib.request.Request(B + p, data=json.dumps(c).encode() if c is not None else None, method=m, headers={'Content-Type': 'application/json'})
    return json.loads(urllib.request.urlopen(r).read())
def textos_pdf(b):
    out = []
    for m in re.finditer(rb"/Length (\d+) /Filter /FlateDecode >>\nstream\n", b):
        ops = zlib.decompress(b[m.end():m.end() + int(m.group(1))])
        out += [re.sub(rb"\\(.)", rb"\1", t).decode('cp1252') for t in re.findall(rb"\(((?:\\.|[^\\)])*)\) Tj", ops)]
    return out
with sync_playwright() as p:
    b = p.chromium.launch()
    pg = b.new_page(viewport={'width': 390, 'height': 844}, color_scheme='dark', device_scale_factor=2, accept_downloads=True)
    pg.set_default_timeout(8000)
    pg.on('pageerror', lambda e: erros.append(str(e)))
    pg.on('console', lambda m: erros.append(m.text) if m.type == 'error' else None)
    pg.goto(B); pg.wait_for_timeout(800)
    pg.click('[data-a="carregar-exemplo"]'); pg.wait_for_timeout(1500)
    # benefícios inventados na primeira conta do exemplo
    d = req('api/state')
    conta = d['bancos'][0]['contas'][0]['id']
    hoje = date.today()
    d['beneficios'] = [
        {'id': 'x1', 'nome': 'Sala VIP de teste', 'origem': f'conta:{conta}', 'tipo': 'contagem', 'total': 4, 'renova': 'ano', 'desde': f'{hoje.year}-01-01',
         'usos': [{'id': 'u1', 'data': hoje.isoformat(), 'qtd': 1}]},
        {'id': 'x2', 'nome': 'Crédito de teste', 'origem': f'conta:{conta}', 'tipo': 'saldo', 'total': 50, 'moeda': 'BRL', 'renova': 'mes',
         'desde': hoje.replace(day=1).isoformat(), 'usos': []},
        {'id': 'm1', 'tipo': 'milhas', 'nome': 'Voa Teste', 'pessoa': 'Ana', 'saldo': 12000, 'saldo_em': hoje.isoformat(), 'nivel': 'Prata', 'usos': [],
         'vencem': [{'qtd': 2000, 'data': (hoje + timedelta(days=60)).isoformat()}]}]
    req('api/state', d, 'PUT')
    # as taxas do Tesouro (a tabela de exemplo do fixtures), como no Conferir agora das Oportunidades
    req('api/oportunidades/conferir', {}, 'POST')
    for _ in range(60):
        if not req('api/oportunidades').get('conferindo'):
            break
        pg.wait_for_timeout(250)
    pg.reload(); pg.wait_for_timeout(1000)
    pg.click('#nav [data-v="mais"]'); pg.wait_for_timeout(300)
    url0 = pg.url
    pg.click('#app .menu-row[data-v="relatorio"]')
    pg.locator('#rel-corpo .cab h1').wait_for()
    pg.click('#app .rel-abas [data-v="ob"]')  # 1.145.0: uma aba do Relatório
    pg.wait_for_function("() => (document.getElementById('rel-corpo')?.shadowRoot?.querySelector('main.relatorio')?.dataset.escolhas || '').includes('mostrar')")  # 1.173.2: o título é igual nas abas
    pg.wait_for_timeout(300)
    igual(pg.url, url0, 'uma tela do app: a página é a mesma')
    igual(pg.inner_text('#app .cab-linha h1').strip(), 'Relatório', 'o título da tela')
    igual(pg.locator('#app .uplink').inner_text().strip(), 'Mais', 'o ‹ Mais no alto')
    igual(pg.evaluate("getComputedStyle(document.getElementById('rel-corpo').shadowRoot.querySelector('.cab')).backgroundColor"), 'rgb(28, 28, 28)', 'no tema do app (escuro)')
    igual(pg.inner_text('#rel-corpo .cab h1'), 'Relatório', 'o título no cabeçalho (1.173.2: só Relatório)')
    igual(pg.inner_text('#rel-corpo .cab .app'), 'GerencIA · finanças', 'o app')
    sim(re.search(r'2 benefícios · 1 programa de milhas · .*\d\d/\d\d/\d{4} às \d\d:\d\d$', pg.inner_text('#rel-corpo .cab p')), 'a contagem e quando', pg.inner_text('#rel-corpo .cab p'))
    igual(' '.join(pg.inner_text('#rel-corpo .marca').split()), 'CorrerIA Code DESENVOLVIMENTO DE SOFTWARES', 'no fim, a marca da CorrerIA Code')
    titulos = [h.split('\n')[0].strip() for h in pg.locator('#rel-corpo h2 > span').all_inner_texts()]
    sim(titulos[:2] == ['Benefícios', 'Milhas'] and 'Pós-fixado' in titulos, 'os benefícios e as oportunidades', titulos)
    tem(pg.inner_text('#rel-corpo main'), 'Sala VIP de teste', 'o benefício')
    tem(pg.inner_text('#rel-corpo main'), 'restam 3', 'o que resta')
    igual(pg.inner_text('#filtros-relob .agrupar-val'), '· Tudo', '1.192.0: no celular, o Filtros começa fechado, com o escolhido ao lado')
    pg.click('#filtros-relob'); pg.wait_for_timeout(200)
    igual(pg.locator('.rel-quem button').all_inner_texts(), ['Tudo', 'Benefícios', 'Oportunidades'], 'o Mostrar')
    larg = pg.evaluate("[...document.querySelectorAll('.rel-quem button')].map(b => Math.round(b.getBoundingClientRect().width))")
    igual(len(set(larg)), 1, 'os três do mesmo tamanho')
    sim(not pg.evaluate("document.documentElement.scrollWidth > document.documentElement.clientWidth"), 'nada sai da tela (390 px)')
    pg.screenshot(path=f'{SP}/shots/relob-tudo.png', full_page=True)
    # Oportunidades: sem empilhar páginas
    n0 = pg.evaluate('history.length')
    pg.click('.rel-quem button[data-v="oportunidades"]'); pg.wait_for_timeout(1000)
    igual(pg.evaluate('history.length'), n0, 'trocar o filtro não empilha páginas')
    tem(pg.inner_text('#rel-corpo .cab p'), 'Só as oportunidades · ', 'o cabeçalho diz o filtro')
    sem(pg.inner_text('#rel-corpo main'), 'Sala VIP de teste', 'sem os benefícios')
    tem(pg.get_attribute('.rel-tools a.btn', 'download'), '-oportunidades.pdf', 'o nome do PDF acompanha o filtro')
    pg.screenshot(path=f'{SP}/shots/relob-oportunidades.png', full_page=True)
    pg.click('.rel-quem button[data-v="beneficios"]'); pg.wait_for_timeout(1000)
    with pg.expect_download(timeout=30000) as dl:
        pg.click('.rel-tools a.btn')
    arq = dl.value
    igual(arq.suggested_filename, f'oportunidades-{hoje.isoformat()}-beneficios.pdf', 'o PDF baixa com o nome do filtro')
    caminho = f'{SP}/shots/relob.pdf'; arq.save_as(caminho)
    corpo = open(caminho, 'rb').read()
    sim(corpo.startswith(b'%PDF-1.4'), 'é um PDF')
    t = ' | '.join(textos_pdf(corpo))
    for x in ('Relatório', 'Só os benefícios · ', 'Sala VIP de teste', 'Voa Teste · Ana', 'DESENVOLVIMENTO DE SOFTWARES'):
        tem(t, x, f'PDF: {x}')
    sem(t, 'Pós-fixado', 'PDF: só os benefícios')
    if shutil.which('pdftoppm'):
        subprocess.run(['pdftoppm', '-r', '80', '-png', '-l', '1', caminho, f'{SP}/shots/relob-pdf'], check=False)
    pg.go_back(); pg.wait_for_timeout(800)
    sim(pg.locator('#app .menu-list').count() == 1 and pg.locator('#rel-corpo').count() == 0, 'Voltar: de volta ao Mais')
    # no computador: na barra lateral, sem o ‹ Mais, no claro
    pg3 = b.new_page(viewport={'width': 1280, 'height': 900}, color_scheme='light')
    pg3.set_default_timeout(8000)
    pg3.on('pageerror', lambda e: erros.append(str(e)))
    pg3.goto(B); pg3.wait_for_timeout(800)
    igual(pg3.locator('#lado .side-link[data-v="relob"]').count(), 0, 'computador: sem a linha Oportunidades (é uma aba do Relatório)')
    pg3.click('#lado .side-link[data-v="relatorio"]')
    pg3.locator('#rel-corpo .cab h1').wait_for()
    pg3.click('#app .rel-abas [data-v="ob"]')
    pg3.wait_for_function("() => (document.getElementById('rel-corpo')?.shadowRoot?.querySelector('main.relatorio')?.dataset.escolhas || '').includes('mostrar')")
    igual(pg3.inner_text('#lado .side-link[aria-current="page"]').strip(), 'Relatório', 'computador: o Relatório marcado na barra lateral')
    igual(pg3.locator('#app .uplink').is_visible(), False, 'computador: sem o ‹ Mais')
    pg3.click('#lado .side-link[data-v="mais"]'); pg3.wait_for_timeout(400)
    igual(pg3.locator('#app .menu-row[data-v="relatorio"]').is_visible(), False, 'computador: o Mais não repete o relatório')
    pg3.click('#lado .side-link[data-v="relatorio"]')
    pg3.locator('#rel-corpo .cab h1').wait_for(); pg3.wait_for_timeout(300)
    igual(pg3.get_attribute('#app .rel-abas [aria-selected=true]', 'data-v'), 'ob', 'a aba fica guardada')
    pg3.screenshot(path=f'{SP}/shots/relob-computador.png', full_page=True)
    b.close()
print('ERROS', erros)
