"""Relatório de patrimônio com o servidor de verdade e o InventarIA ao lado (dados de exemplo, inventados): abre de Mais no
tema do app (1.120.0: numa tela do app, com a barra lateral e o ‹ Mais), com o cabeçalho dos relatórios dos apps (o ícone, GerencIA, a contagem e quando) e, no pé, a CorrerIA Code; a casa toda, sem o
De quem (1.192.0, o dono: "tirar o de quem é do filtro de relatóprios"); os bens (os cadastrados
no GerencIA e os itens do InventarIA) entram em Bens, com Bens no InventarIA ligado, numa linha ou detalhados, e trocar o Detalhar não empilha páginas; Baixar PDF baixa um arquivo de verdade (num quadro, como no Home Assistant, pela página de cima)
(patrimonio-AAAA-MM-DD.pdf), com o mesmo cabeçalho e as colunas Por mês, Em 1 ano e Em 5 anos; Voltar volta ao app. Capturas no escuro (celular) e no claro, e das páginas do PDF quando há o pdftoppm."""
import sys, json, re, zlib, shutil, subprocess, urllib.request
from datetime import date
from playwright.sync_api import sync_playwright
from _confere import igual, tem, sem, sim, valores
SP = sys.argv[1]; erros = []
B = 'http://localhost:8099/'; INV = 'http://127.0.0.1:8098/'
def req(base, p, c=None, m='GET'):
    r = urllib.request.Request(base + p, data=json.dumps(c).encode() if c is not None else None, method=m, headers={'Content-Type': 'application/json'})
    return json.loads(urllib.request.urlopen(r).read())
def st(): return req(B, 'api/state')
def textos_pdf(b):
    out = []
    for m in re.finditer(rb"/Length (\d+) /Filter /FlateDecode >>\nstream\n", b):
        ops = zlib.decompress(b[m.end():m.end() + int(m.group(1))])
        out += [re.sub(rb"\\(.)", rb"\1", t).decode('cp1252') for t in re.findall(rb"\(((?:\\.|[^\\)])*)\) Tj", ops)]
    return out
def caixas(pg, sel):
    return pg.evaluate(f"[...document.querySelectorAll('{sel}')].map(a => {{ const r = a.getBoundingClientRect(); return [a.textContent.trim(), Math.round(r.width), Math.round(r.top)] }})")
# InventarIA com itens inventados (nenhum dado real)
sala = req(INV, 'api/rooms', {'name': 'Sala'}, 'POST')['room']['id']
for nome, cat, val in [('Televisão 55"', 'eletronicos', 3000), ('Sofá 3 lugares', 'moveis', 2500)]:
    req(INV, 'api/items', {'room': sala, 'name': nome, 'cat': cat, 'value': val}, 'POST')
with sync_playwright() as p:
    b = p.chromium.launch()
    pg = b.new_page(viewport={'width': 390, 'height': 844}, color_scheme='dark', device_scale_factor=2, accept_downloads=True)
    pg.set_default_timeout(8000)
    pg.on('pageerror', lambda e: erros.append(str(e)))
    pg.on('console', lambda m: erros.append(m.text) if m.type == 'error' else None)
    pg.goto(B); pg.wait_for_timeout(800)
    pg.click('[data-a="carregar-exemplo"]'); pg.wait_for_timeout(1500)
    d = st()
    terc = [i for i in d['investimentos'] if i.get('titular') == 'terceiros']
    meus = [i for i in d['investimentos'] if i.get('titular') != 'terceiros' and i.get('tipo') != 'bens']
    bens_aqui = [i for i in d['investimentos'] if i.get('titular') != 'terceiros' and i.get('tipo') == 'bens']
    sim(terc and meus, 'o exemplo tem investimentos meus e de terceiros', (len(meus), len(terc)))
    # de Mais, a linha do relatório: 1.120.0 (o dono: "pq o relatório do inventaria trás e deixa o menu lateral…"; "Igual ao
    # InventarIA"), uma tela do app (o ‹ Mais, a barra lateral no computador), com a parte do servidor no #rel-corpo
    pg.click('#nav [data-v="mais"]'); pg.wait_for_timeout(300)
    url0 = pg.url
    pg.click('#app .menu-row[data-v="relatorio"]')
    pg.locator('#rel-corpo .cab h1').wait_for()
    pg.wait_for_timeout(300)
    igual(pg.url, url0, 'uma tela do app: a página é a mesma')
    igual(pg.locator('#app .uplink').inner_text().strip(), 'Mais', 'o ‹ Mais no alto')
    # 1.130.3 (o dono: "os relatórios também não mostram o titulo, devem mostrar igual as outras abas")
    igual(pg.inner_text('#app .cab-linha h1').strip(), 'Relatório', 'o título da tela, como nas outras abas')
    # 1.145.0: as abas do Relatório, a de patrimônio escolhida; 1.166.0: e a Gráficos, no meio
    igual(pg.locator('#app .rel-abas [role=tab]').all_inner_texts(), ['Patrimônio', 'Financeiro', 'Benefícios e oportunidades'], 'as abas do Relatório (1.174.0: a dos gráficos se chama Financeiro)')
    igual(pg.get_attribute('#app .rel-abas [aria-selected=true]', 'data-v'), 'patrimonio', 'a de patrimônio')
    igual(pg.locator('#app .cab-linha h1 .mais-ic svg').count(), 1, 'o título com o ícone')
    igual(pg.evaluate("getComputedStyle(document.getElementById('rel-corpo').shadowRoot.querySelector('.cab')).backgroundColor"), 'rgb(28, 28, 28)', 'no tema do app (escuro)')
    igual(pg.inner_text('#rel-corpo .cab h1'), 'Relatório', 'título no cabeçalho (1.173.2: só Relatório)')
    igual(pg.inner_text('#rel-corpo .cab .app'), 'GerencIA · finanças', 'o app')
    igual(' '.join(pg.inner_text('#rel-corpo .marca').split()), 'CorrerIA Code DESENVOLVIMENTO DE SOFTWARES', 'no fim, a marca da CorrerIA Code (como no Sobre)')
    sim(re.fullmatch(r'\d+ investimentos em \d+ bancos · \d+ bens · \d\d/\d\d/\d{4} às \d\d:\d\d', pg.inner_text('#rel-corpo .cab p')), 'a contagem e quando', pg.inner_text('#rel-corpo .cab p'))
    igual(pg.locator('#rel-corpo .cab .ic').count(), 1, 'o ícone do app')
    igual(pg.locator('.rel-tools a.btn').inner_text().strip(), 'Baixar PDF', 'o Baixar PDF em cima')
    pg.click('#filtros-relatorio'); pg.wait_for_timeout(200)  # 1.192.0: no celular, o Filtros começa fechado, com o escolhido ao lado
    igual([pg.locator('.rel-tools .rel-quem').count(), pg.locator('.rel-tools .filtros-corpo > *').count()], [0, 1], 'no Filtros, só o Detalhar: sem o De quem')
    igual(pg.locator('#rel-corpo .resumo .rt').all_inner_texts(), ['Patrimônio', 'Investido', 'Bens', 'De terceiros'], 'o resumo, como no Início')
    # 1.155.0 (o dono: "o mesmo vale para resumos dos relatórios, para todos os apps"): cada número com o ícone e o nome em cima
    igual(pg.locator('#rel-corpo .resumo > div > .hic svg').count(), 4, 'um ícone em cada número')
    q = pg.evaluate("(() => { const d = document.querySelector('#rel-corpo').shadowRoot.querySelector('.resumo > div'), r = (s) => d.querySelector(s).getBoundingClientRect(); return [r('.hic').top < r('b').top, Math.abs(r('.hic').top - r('.rt').top) < 12]; })()")
    igual(q, [True, True], 'o ícone e o nome em cima, o número embaixo')
    titulos = [h.split('\n')[0].strip() for h in pg.locator('#rel-corpo h2 > span').all_inner_texts()]
    sim(titulos[0] == 'Seu dinheiro' and titulos[1] in ('Bens', 'Bens e imóveis'), 'o seu dinheiro e os bens primeiro', titulos)
    secao = lambda: pg.locator('#rel-corpo section', has=pg.locator('h2 span', has_text='Bens')).inner_text()
    n_bens = 2 + len(bens_aqui)
    # sem detalhar: os bens numa linha (e os imóveis em outra, quando há)
    tem(secao(), f'{n_bens} itens', 'sem detalhar: os bens numa linha só')
    sem(secao(), 'Televisão', 'sem detalhar: sem os itens')
    igual(pg.get_attribute('.rel-det .sw', 'aria-checked'), 'false', 'Detalhar começa desligado')
    pg.screenshot(path=f'{SP}/shots/relatorio-todos.png', full_page=True)
    n0 = pg.evaluate('history.length')
    pg.click('.rel-det .sw'); pg.wait_for_timeout(1000)
    igual(pg.get_attribute('.rel-det .sw', 'aria-checked'), 'true', 'Detalhar ligado')
    igual(pg.evaluate('history.length'), n0, 'trocar o Detalhar não empilha páginas')
    for nome in ['Televisão 55"', 'Sofá 3 lugares'] + [i['nome'] for i in bens_aqui]:
        tem(secao(), nome, f'Bens detalhados: {nome}')
    tem(secao(), 'perde 20% a.a.', 'Bens: a taxa da categoria')
    tem(pg.get_attribute('.rel-tools a.btn', 'href'), 'detalhar=1', 'o PDF vem detalhado também')
    sim(not pg.evaluate("document.documentElement.scrollWidth > document.documentElement.clientWidth"), 'nada sai da tela (390 px)')
    pg.screenshot(path=f'{SP}/shots/relatorio-todos-detalhado.png', full_page=True)
    pg.click('.rel-det .sw'); pg.wait_for_timeout(800)
    # a casa toda: o seu dinheiro e o de cada pessoa
    for i in meus[:3] + terc:
        tem(pg.inner_text('#rel-corpo main'), i['nome'], f'a casa toda: {i["nome"]}')
    # Baixar PDF
    with pg.expect_download(timeout=30000) as dl:  # um download: o arquivo é feito no servidor e pode passar dos 8 s
        pg.click('.rel-tools a.btn')
    arq = dl.value
    igual(arq.suggested_filename, f'patrimonio-{date.today().isoformat()}.pdf', 'o PDF baixa com a data no nome')
    caminho = f'{SP}/shots/relatorio-baixado.pdf'; arq.save_as(caminho)
    corpo = open(caminho, 'rb').read()
    sim(corpo.startswith(b'%PDF-1.4') and corpo.rstrip().endswith(b'%%EOF'), 'é um PDF')
    t = textos_pdf(corpo)
    igual(t[2:6], ['Gerenc', 'IA', '· finanças', 'Relatório'], 'PDF: o cabeçalho dos relatórios dos apps')
    sim(re.fullmatch(r'\d+ investimentos em \d+ bancos · \d+ bens · \d\d/\d\d/\d{4} às \d\d:\d\d', t[6]), 'PDF: a contagem e quando no cabeçalho', t[6])
    for col in ('Valor hoje', 'Por mês', 'Em 1 ano', 'Em 5 anos'):
        tem(' | '.join(t), col, f'PDF: coluna {col}')
    for i in meus[:3] + terc:
        tem(' | '.join(t), i['nome'][:20], f'PDF: {i["nome"]}')
    tem(' | '.join(t[-5:]), 'Correr | IA |  Code | DESENVOLVIMENTO DE SOFTWARES', 'PDF: o pé da página')
    if shutil.which('pdftoppm'):
        subprocess.run(['pdftoppm', '-r', '80', '-png', caminho, f'{SP}/shots/relatorio-pdf'], check=False)
    # o PDF de todos, direto do servidor: os bens da casa e os cadastrados aqui
    todos = urllib.request.urlopen(B + 'relatorio.pdf?detalhar=1').read()
    open(f'{SP}/shots/relatorio-todos.pdf', 'wb').write(todos)
    t = ' | '.join(textos_pdf(todos))
    for nome in [i['nome'][:20] for i in meus[:3] + terc[:1] + bens_aqui] + ['Televisão 55"', 'Sofá 3 lugares']:
        tem(t, nome, f'PDF de todos: {nome}')
    tem(t, 'Bem | Cômodo | Por ano | Informado em', 'PDF de todos: as colunas dos bens')
    if shutil.which('pdftoppm'):
        subprocess.run(['pdftoppm', '-r', '80', '-png', '-l', '2', f'{SP}/shots/relatorio-todos.pdf', f'{SP}/shots/relatorio-todos-pdf'], check=False)
    # 1.199.0 (o dono: "RELATORIOS DEIXAR TER ORDEM DOS CARTÕES EM TODOS OS APPS"): o botão no fim da aba; a página e o PDF
    # na ordem da casa e sem os escondidos, com o cabeçalho, o Filtros e o Baixar PDF no lugar
    TIT = "[...document.getElementById('rel-corpo').shadowRoot.querySelectorAll('.resumo, h2 > span')].map(e => e.matches('.resumo') ? 'Resumo' : [...e.childNodes].filter(n => n.nodeType === 3).map(n => n.textContent).join('').trim())"
    secoes = lambda: pg.evaluate(TIT)
    def espera_secoes(antes):
        pg.wait_for_function(f"a => JSON.stringify({TIT}) !== a", arg=json.dumps(antes, ensure_ascii=False, separators=(',', ':')))
        return secoes()
    sempre = secoes()
    igual(sempre[:3], ['Resumo', 'Seu dinheiro', sempre[2]], 'a ordem de sempre')
    pg.click('#app .ordem-fim'); pg.wait_for_selector('#folhas .folha.on .ord-linha'); pg.wait_for_timeout(400)
    nomes = pg.locator('#folhas .ord-nome').all_inner_texts()
    igual(nomes[:3], ['Resumo', 'Seu dinheiro', sempre[2]], 'Ordem dos cartões: os cartões da aba, com os nomes dela')
    g, r = (pg.locator(f'#folhas .ord-linha[data-cartao="{c}"] {s}').bounding_box() for c, s in (('bens', '.grip'), ('p_resumo', '.ord-nome')))
    pg.mouse.move(g['x'] + g['width'] / 2, g['y'] + g['height'] / 2); pg.mouse.down()
    pg.mouse.move(g['x'] + g['width'] / 2, r['y'], steps=8); pg.mouse.up()
    nova = espera_secoes(sempre)
    igual(nova[:3], [sempre[2], 'Resumo', 'Seu dinheiro'], 'arrastar: a página na ordem nova, com a janela aberta')
    pg.click('#folhas .ord-linha[data-cartao="terceiros"] .sw')
    menos = espera_secoes(nova)
    igual([x for x in nova if x not in menos] and len(menos) < len(nova), True, 'o Mostrar desligado: o cartão sai da página')
    pg.screenshot(path=f'{SP}/shots/relatorio-ordem.png')
    igual([st()['ajustes']['relatorio_ordem'][:2], st()['ajustes']['relatorio_ocultos']], [['bens', 'p_resumo'], ['terceiros']], 'guardado para todos da casa')
    t = textos_pdf(urllib.request.urlopen(B + 'relatorio.pdf').read())
    igual(t[2:6], ['Gerenc', 'IA', '· finanças', 'Relatório'], 'PDF: o cabeçalho no lugar')
    junto = ' | '.join(t)
    sim(junto.index(sempre[2]) < junto.index('Seu dinheiro'), 'PDF: na mesma ordem')
    for i in terc:
        sem(junto, i['nome'][:20], 'PDF: sem o cartão escondido')
    pg.click('#folhas .ord-voltar')
    volta = espera_secoes(menos)
    igual(volta[:3], sempre[:3], 'Voltar à ordem de sempre: só a ordem; o escondido continua escondido')
    igual(pg.locator('#folhas .ord-voltar').is_disabled(), True, 'na ordem de sempre, o Voltar desligado')
    while pg.locator('#folhas .ord-linha .sw[aria-checked="true"]').count():
        pg.locator('#folhas .ord-linha .sw[aria-checked="true"]').first.click(); pg.wait_for_timeout(250)
    pg.wait_for_function("!document.getElementById('rel-corpo').shadowRoot.querySelector('.resumo, h2 > span')")
    pg.keyboard.press('Escape'); pg.wait_for_function("!document.querySelector('#folhas .folha.on')")
    tem(pg.inner_text('#rel-corpo main'), 'Ordem dos cartões', 'tudo escondido: a frase diz onde mostrar de novo')
    pg.click('#app .ordem-fim'); pg.wait_for_selector('#folhas .folha.on .ord-linha'); pg.wait_for_timeout(400)
    while pg.locator('#folhas .ord-linha .sw[aria-checked="false"]').count():
        pg.locator('#folhas .ord-linha .sw[aria-checked="false"]').first.click(); pg.wait_for_timeout(250)
    pg.wait_for_function(f"a => JSON.stringify({TIT}) === a", arg=json.dumps(sempre, ensure_ascii=False, separators=(',', ':')))
    pg.keyboard.press('Escape'); pg.wait_for_function("!document.querySelector('#folhas .folha.on')")
    igual(st()['ajustes']['relatorio_ocultos'], [], 'e tudo de volta')
    # Voltar: de volta ao menu Mais, de onde o relatório abriu
    pg.go_back(); pg.wait_for_timeout(800)
    sim(pg.locator('#app .menu-list').count() == 1 and pg.locator('#rel-corpo').count() == 0, 'Voltar: de volta ao Mais')
    # num quadro, como no Home Assistant: o app do Home Assistant no Android só baixa o que a página de cima pede, então o
    # Baixar PDF põe o link lá e clica (como o Home Assistant faz com os backups). 1.192.1: numa aba nova, no lugar da resposta
    # do rev (o mesmo endereço, sem o app): trocada a página do app, a conferência dele de tempos em tempos não achava o #app
    ha = b.new_page(viewport={'width': 390, 'height': 844}, color_scheme='dark', accept_downloads=True)
    ha.on('pageerror', lambda e: erros.append(str(e)))
    ha.goto(B + 'api/rev')
    ha.evaluate("""() => { document.documentElement.innerHTML = '<body style="margin:0"><iframe id="ha" src="../relatorio" style="width:390px;height:800px;border:0"></iframe></body>';
      document.addEventListener('click', (e) => { if (e.target.download) window.__top = [e.target.href, e.target.download, e.target.target]; }, true); }""")
    fr = ha.frame_locator('#ha')
    fr.locator('.barra a.pri').wait_for()
    with ha.expect_download(timeout=30000) as dl2:  # um download: o arquivo é feito no servidor e pode passar dos 8 s
        fr.locator('.barra a.pri').click()
    topo = ha.evaluate('window.__top')
    sim(topo and topo[0].endswith('/relatorio.pdf') and topo[1] == f'patrimonio-{date.today().isoformat()}.pdf' and topo[2] == '_blank', 'num quadro: o link vai para a página de cima', topo)
    sim(open(dl2.value.path(), 'rb').read(5) == b'%PDF-', 'num quadro: o PDF baixa', dl2.value.suggested_filename)
    igual(fr.locator('.barra a.pri').inner_text().strip(), 'Baixando…', 'num quadro: diz que está baixando')
    # Bens no InventarIA desligado: os itens de lá saem do relatório (os cadastrados aqui ficam)
    d = st(); d['ajustes']['bens'] = False
    req(B, 'api/state', d, 'PUT')
    h = urllib.request.urlopen(B + 'relatorio?detalhar=1').read().decode()
    sem(h, 'Televisão', 'desligado: sem os itens do InventarIA')
    for i in bens_aqui:
        tem(h, i['nome'], f'desligado: {i["nome"]} (cadastrado aqui) continua')
    # no claro
    pg2 = b.new_page(viewport={'width': 390, 'height': 844}, color_scheme='light', device_scale_factor=2)
    pg2.set_default_timeout(8000)
    pg2.goto(B + 'relatorio?tema=claro&quem=meus'); pg2.wait_for_timeout(400)  # o endereço de antes abre a casa toda
    igual(pg2.evaluate("getComputedStyle(document.body).backgroundColor"), 'rgb(250, 250, 250)', 'claro: o fundo claro do Home Assistant (1.78.0)')
    igual(pg2.evaluate("getComputedStyle(document.querySelector('.cab')).backgroundColor"), 'rgb(255, 255, 255)', 'claro: o cabeçalho branco')
    igual(pg2.locator('nav').count(), 0, 'claro: sem o De quem')
    tem(pg2.inner_text('main'), terc[0]['nome'], 'claro: a casa toda')
    pg2.screenshot(path=f'{SP}/shots/relatorio-claro.png', full_page=True)
    # 1.120.0: no computador, o Relatório na barra lateral (e fora do Mais), com a barra à vista na tela dele; o foco do
    # clique sem o contorno, o do Tab com ele
    d = st(); d['ajustes']['bens'] = True
    req(B, 'api/state', d, 'PUT')  # com os bens de volta, o Detalhar de novo no Filtros
    pg3 = b.new_page(viewport={'width': 1280, 'height': 900}, color_scheme='light')
    pg3.set_default_timeout(8000)
    pg3.on('pageerror', lambda e: erros.append(str(e)))
    pg3.goto(B); pg3.wait_for_timeout(800)
    pg3.click('#lado .side-link[data-v="caixa"]'); pg3.wait_for_timeout(400)
    pg3.click('#lado .side-link[data-v="relatorio"]')
    pg3.locator('#rel-corpo .cab h1').wait_for()
    igual(pg3.inner_text('#lado .side-link[aria-current="page"]').strip(), 'Relatório', 'computador: o Relatório marcado na barra lateral')
    # 1.130.3 (o dono: "pq o gráfico mostra o mais, se ele não veio da sessão mais?"): no computador, sem o ‹ Mais
    igual(pg3.locator('#app .uplink').is_visible(), False, 'computador: sem o ‹ Mais (veio da barra lateral)')
    igual(pg3.inner_text('#app .cab-linha h1').strip(), 'Relatório', 'computador: o título da tela')
    sim(pg3.locator('#lado').is_visible(), 'computador: a barra lateral à vista no relatório')
    # o Voltar volta para a tela de onde saiu (o Caixa), sem sair do app
    pg3.go_back(); pg3.wait_for_timeout(600)
    igual([pg3.locator('#rel-corpo').count(), pg3.get_attribute('#lado .side-link[aria-current="page"]', 'data-v')], [0, 'caixa'], 'computador: o Voltar volta para a tela de onde saiu')
    pg3.click('#lado .side-link[data-v="mais"]'); pg3.wait_for_timeout(400)
    igual(pg3.locator('#app .menu-row[data-v="relatorio"]').is_visible(), False, 'computador: o Mais não repete o Relatório')
    pg3.click('#lado .side-link[data-v="relatorio"]')
    pg3.locator('#rel-corpo .cab h1').wait_for()
    pg3.click('.rel-det .sw'); pg3.wait_for_timeout(600)
    foco = pg3.evaluate("[document.activeElement.tagName, getComputedStyle(document.activeElement).outlineStyle, document.documentElement.dataset.foco]")
    igual(foco[1:], ['none', 'ponteiro'], 'computador: depois do clique, sem o contorno do foco')
    pg3.keyboard.press('Tab'); pg3.wait_for_timeout(400)
    igual(pg3.evaluate("[getComputedStyle(document.activeElement).outlineStyle, getComputedStyle(document.activeElement).outlineWidth, document.documentElement.dataset.foco]"), ['solid', '2px', 'teclado'], 'computador: com o Tab, o contorno')
    pg3.screenshot(path=f'{SP}/shots/relatorio-computador.png')
    # 1.174.0 (o dono: "e separar em duas colunas também, enfim igual os padrões que já temos"; "da para fazer em 2 colunas
    # no patrimonio onde tem cards menores"; "beneficios e oportunidades tem que deixar 1 card por coluna mesmo"): no
    # computador, as seções do Patrimônio e do Financeiro em duas colunas, as duas de uma linha com a mesma altura; o
    # Benefícios e oportunidades, uma por linha
    SECOES = """[...document.getElementById('rel-corpo').shadowRoot.querySelectorAll('main > section, .secoes > section')].map(x => {
      const r = x.getBoundingClientRect(); return [Math.round(r.left), Math.round(r.top), Math.round(r.width), Math.round(r.height)]; })"""
    def colunas(nome, duas):
        sec = pg3.evaluate(SECOES)
        sim(len(sec) >= (2 if duas else 1), f'computador, {nome}: as seções', sec)
        if duas:
            a, b2 = sec[0], sec[1]
            sim(a[1] == b2[1] and a[3] == b2[3] and b2[0] > a[0] + a[2] and abs(a[2] - b2[2]) <= 1, f'computador, {nome}: as duas primeiras lado a lado, da mesma largura e altura', sec[:2])
        else:
            sim(len({x[0] for x in sec}) == 1 and all(x[2] > 800 for x in sec) and all(sec[i + 1][1] > sec[i][1] for i in range(len(sec) - 1)),
                f'computador, {nome}: uma seção por linha, na largura toda', sec)
    pg3.click('.rel-det .sw'); pg3.wait_for_timeout(700)
    colunas('Patrimônio', True)
    pg3.screenshot(path=f'{SP}/shots/relatorio-computador-colunas.png', full_page=True)
    pg3.click('#app .rel-abas [data-v="graficos"]'); pg3.locator('#rel-corpo section').first.wait_for(); pg3.wait_for_timeout(700)
    colunas('Financeiro', True)
    pg3.screenshot(path=f'{SP}/shots/relatorio-computador-financeiro.png', full_page=True)
    pg3.click('#app .rel-abas [data-v="ob"]'); pg3.locator('#rel-corpo section').first.wait_for(); pg3.wait_for_timeout(700)
    colunas('Benefícios e oportunidades', False)
    b.close()
print('ERROS', erros)
