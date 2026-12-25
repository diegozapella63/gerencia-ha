"""No computador (1366 px): barra lateral com bancos e pessoas que filtram a Carteira, ações no alto à direita, tecla /,
janelas no meio da tela, esconder valores, Exportar em linhas, Uso da IA (zerado antes da primeira chamada; a fala conta
como Falar) e, a 900 px, as abas de baixo de volta."""
import re, sys, json, urllib.request
from playwright.sync_api import sync_playwright
from _confere import igual, tem, sem, sim, ir_mais
SP = sys.argv[1]; erros = []
B = 'http://localhost:8099/'
def get(p): return json.loads(urllib.request.urlopen(B + p).read())
def post(p, c):
    r = urllib.request.Request(B + p, data=json.dumps(c).encode(), method='POST', headers={'Content-Type': 'application/json'})
    return json.loads(urllib.request.urlopen(r).read())
mil = lambda t: float(re.search(r'([\d.,]+)\s*mil', t.replace('\xa0', ' ')).group(1).replace(',', '.'))
with sync_playwright() as p:
    b = p.chromium.launch()
    pg = b.new_page(viewport={'width': 1366, 'height': 860}, color_scheme='dark', extra_http_headers={'X-Remote-User-Display-Name': 'Ana Souza'})
    pg.set_default_timeout(8000)
    pg.on('pageerror', lambda e: erros.append('PAGEERROR ' + str(e)))
    pg.on('console', lambda m: erros.append(m.text) if m.type == 'error' else None)
    pg.goto(B); pg.wait_for_timeout(800)
    # Uso da IA antes de qualquer chamada: os quadros aparecem zerados
    ir_mais(pg, 'config', 'integracoes', 1200)
    igual(pg.locator('#uso-ia .uso-tile').count(), 3, 'Uso da IA: os três quadros antes da primeira chamada')
    igual([x.strip() for x in pg.locator('#uso-ia .uso-tile .v').all_inner_texts()], ['0', '0', '0'], 'Uso da IA: zerados')
    pg.click('#lado [data-v="inicio"]'); pg.wait_for_timeout(300)
    pg.click('[data-a="carregar-exemplo"]'); pg.wait_for_timeout(1500)
    st = get('api/state')
    igual((pg.locator('#lado').is_visible(), pg.locator('#nav').is_visible(), pg.locator('.cab .brand').is_visible()), (True, False, False), 'barra lateral no lugar das abas de baixo (a marca fica nela)')
    igual(pg.inner_text('.cab .eyebrow').lower(), 'olá, ana', 'cumprimenta pelo primeiro nome')
    lado = pg.inner_text('#lado')
    for t in ('Agora', 'Caixa', 'Investimentos', 'Mais', 'Bancos', 'De terceiros'):
        tem(lado, t, f'barra lateral: {t}')
    igual(pg.locator('#lado [data-v="caixa"] .side-badge').count(), 0, 'barra lateral: o Caixa sem o número das atrasadas (1.157.0)')
    bancos = pg.locator('#lado [data-a="lado-banco"]')
    igual(sorted(bancos.nth(i).get_attribute('data-v') for i in range(bancos.count())), sorted(x['id'] for x in st['bancos']), 'barra lateral: os bancos')
    vs = [mil(t) for t in bancos.all_inner_texts()]
    igual(vs, sorted(vs, reverse=True), 'bancos do maior para o menor')
    terc = sorted({i['terceiro'] for i in st['investimentos'] if i.get('titular') == 'terceiros'})
    igual(sorted(x.split('\n')[1] for x in pg.locator('#lado [data-a="pessoa"]').all_inner_texts()), terc, 'barra lateral: as pessoas de fora')
    # 1.174.0 (o dono: "tirar esse botão ler com ia… ele já aparece no adicionar"): no alto, o Esconder valores e o Adicionar
    igual([x.strip() for x in pg.locator('.top-acts > *').all_inner_texts()][-2:], ['Esconder valores', 'Adicionar'], 'no alto à direita: Esconder valores e Adicionar')
    igual(pg.locator('.top-acts [data-a="ia"]').count(), 0, 'sem o Ler com IA no alto')
    igual([m.get_attribute('data-a') for m in pg.locator('.cab-topo .mic-top').all() if m.is_visible()], [], 'sem os botões redondos do cabeçalho do celular (ficam no alto à direita)')
    # navegação
    pg.click('#lado [data-v="caixa"]'); pg.wait_for_timeout(400)
    tem(pg.inner_text('#lado [aria-current="page"]'), 'Caixa', 'Caixa marcado na barra lateral')
    igual(pg.inner_text('.cab h1'), 'Caixa', 'título grande: Caixa')
    lado_b = pg.locator('.cx-lado').bounding_box(); lista = pg.locator('.cx-lista').bounding_box()
    sim(lista['y'] >= lado_b['y'] + lado_b['height'] - 1, 'no Caixa, o mês/resumo/saldo ficam acima da lista', (lado_b, lista))
    mes_b, res_b, sal_b = (pg.locator(s).bounding_box() for s in ('.cx-lado .mes-nav', '.cx-lado .cx-resumo', '.cx-lado .cx-saldo'))
    sim(mes_b['x'] < res_b['x'] < sal_b['x'], 'na tela grande, mês, Entrou/Saiu/Sobrou e saldo ficam em uma linha só', (mes_b, res_b, sal_b))
    # banco na barra lateral
    nu = [i for i in st['investimentos'] if i.get('banco') == 'b-lua']
    pg.click('#lado [data-a="lado-banco"][data-v="b-lua"]'); pg.wait_for_timeout(400)
    igual(sorted(pg.locator('.inv .inv-nome').all_inner_texts()), sorted(i['nome'] for i in nu), 'Banco Lua na barra: a Carteira só com os do Banco Lua')
    igual(pg.inner_text('#app > .card.alto-lista .filtros-corpo .chip.on >> nth=-1'), 'Banco Lua', 'com o filtro do banco')  # (1.148.0: o Horizonte tem o filtro dele)
    marc = pg.locator('#lado [aria-current="page"]').all_inner_texts()
    sim(len(marc) == 1 and 'Banco Lua' in marc[0], 'só o Banco Lua marcado na barra', marc)
    igual(len(pg.evaluate("getComputedStyle(document.querySelector('.inv-lista')).gridTemplateColumns").split()), 2, 'Carteira em duas colunas')
    pessoa = pg.locator('#lado [data-a="pessoa"] >> nth=1')
    nome = pessoa.inner_text().split('\n')[1]
    pessoa.click(); pg.wait_for_timeout(400)
    marc = pg.locator('#lado [aria-current="page"]').all_inner_texts()
    sim(len(marc) == 1 and nome in marc[0], f'{nome} marcada na barra', marc)
    igual(sorted(pg.locator('.inv .inv-nome').all_inner_texts()), sorted(i['nome'] for i in st['investimentos'] if i.get('terceiro') == nome), f'a Carteira só com os de {nome}')
    igual(pg.locator('[data-a="filtro"][data-v="terc"].on').count(), 1, 'com o filtro De terceiros')
    # tecla /
    pg.click('#lado [data-v="inicio"]'); pg.wait_for_timeout(300)
    pg.keyboard.press('/'); pg.wait_for_timeout(400)
    igual((pg.evaluate("document.activeElement.id"), pg.inner_text('.cab h1')), ('ini-q', 'Agora'), '1.195.0: tecla /: o cursor no Procurar da tela')
    pg.click('#lado [data-v="graficos"]'); pg.wait_for_timeout(500)
    pg.keyboard.press('/'); pg.wait_for_timeout(400)
    igual((pg.evaluate("document.activeElement.id"), pg.inner_text('.cab h1')), ('q', 'Investimentos'), 'tecla / numa tela sem Procurar: abre a Carteira com o cursor na busca')
    pg.keyboard.type('tesouro'); pg.wait_for_timeout(400)
    igual(sorted(pg.locator('.inv .inv-nome').all_inner_texts()), sorted(i['nome'] for i in st['investimentos'] if 'tesouro' in i['nome'].lower()), 'busca: os Tesouros')
    igual(pg.locator('#lado [data-a="buscar"]').count(), 0, '1.127.1: sem o Buscar na barra')
    # Adicionar no alto: janela no meio
    pg.click('#lado [data-v="inicio"]'); pg.wait_for_timeout(300)
    pg.click('.top-acts [data-a="novo"]'); pg.wait_for_timeout(500)
    igual(pg.inner_text('.folha-cab h2'), 'Adicionar', 'Adicionar no alto abre a janela')
    f = pg.locator('.folha').bounding_box()
    cx = f['x'] + f['width'] / 2; cy = f['y'] + f['height'] / 2
    sim(abs(cx - (272 + (1366 - 272) / 2)) <= 2 and abs(cy - 860 / 2) <= 2, 'a janela abre no meio da área ao lado da barra', (cx, cy))
    igual(round(f['width']), 640, 'janela com 640 px de largura')
    pg.keyboard.press('Escape'); pg.wait_for_timeout(400)
    igual(pg.locator('.folha').count(), 0, 'Esc fecha a janela')
    pg.click('.top-acts [data-a="novo"]'); pg.wait_for_timeout(400)
    sim(pg.locator('#folhas .op[data-a="ia"]').count() == 1, 'o Ler com IA no Adicionar'); pg.keyboard.press('Escape'); pg.wait_for_timeout(400)
    # esconder valores
    pg.click('.top-acts [data-a="olho"]'); pg.wait_for_timeout(300)
    num_lado, num_placar = pg.inner_text('#lado .sl-num >> nth=0'), pg.get_attribute('.placar-num', 'aria-label')
    sim(not re.search(r'\d', num_lado) and '•' in num_lado, 'escondido: a barra lateral sem números', num_lado)
    igual(num_placar, 'Patrimônio de R$ •••••', 'escondido: o placar sem números')
    pg.click('.top-acts [data-a="olho"]'); pg.wait_for_timeout(300)
    sim(re.search(r'\d', pg.inner_text('#lado .sl-num >> nth=0')), 'mostrar de novo: os números voltam')
    # Exportar em linhas
    pg.click('#lado [data-v="mais"]'); pg.wait_for_timeout(300)
    igual(pg.locator('#app .menu-row b').all_inner_texts(), ['Bancos', 'Fixos', 'Categorias', 'Índices e oportunidades', 'Benefícios', 'Gráficos', 'Relatório', 'Configurações', 'Sobre'], 'Mais: o menu, com Configurações e Sobre por último')
    igual(pg.inner_text('#lado [aria-current="page"]').strip(), 'Mais', 'Mais marcado na barra lateral')
    pg.screenshot(path=f'{SP}/shots/desk-menu.png')
    ir_mais(pg, 'config', 'dados', 800)
    igual((pg.inner_text('#app .uplink').strip(), pg.inner_text('#app .cab h1'), pg.inner_text('#lado [aria-current="page"]').strip()), ('Mais', 'Configurações', 'Mais'), 'Configurações: ‹ Mais no alto e Mais marcado')
    # 1.160.0 (o dono: "amei a ideia de duas colunas nas config. faz em TODOS os apps na config."): os cartões em duas
    # colunas; 1.160.1 (o dono: "deixar os cards sempre alinhados igual fizemos no ronda… eles sempre 'encerram' junto"): em
    # linhas de dois, os dois de cada linha (abertos) terminando juntos
    pares = """() => { const cs = [...document.querySelectorAll('#app .mais-painel.abas > section.card')].filter(c => c.getClientRects().length)
        .map(c => ({r: c.getBoundingClientRect(), f: c.classList.contains('fechada')}));
      const xs = new Set(cs.map(c => Math.round(c.r.left))).size, ls = {};
      cs.forEach(c => (ls[Math.round(c.r.top)] = ls[Math.round(c.r.top)] || []).push(c));
      const ps = Object.values(ls).filter(l => l.length === 2);
      return [xs, Object.values(ls).every(l => l.length <= 2), ps.filter(l => !l[0].f && !l[1].f).every(l => Math.abs(l[0].r.bottom - l[1].r.bottom) <= 1), ps.length > 0]; }"""
    igual(pg.evaluate(pares), [2, True, True, True], 'Configurações › Dados: em linhas de dois, cada par terminando junto')
    # no cartão de meia largura, nenhum botão passa da borda dele (o Criar backup, os Baixar)
    fora = """() => [...document.querySelectorAll('#app .mais-painel.abas > section.card')].flatMap(p => { const c = p.getBoundingClientRect();
      return [...p.querySelectorAll('.btn')].filter(b => b.getClientRects().length).map(b => b.getBoundingClientRect())
        .filter(r => r.left < c.left - 1 || r.right > c.right + 1).map(() => p.id || p.className); })"""
    for aba in ('integracoes', 'opcoes', 'dados'):
        ir_mais(pg, 'config', aba, 900)
        igual(pg.evaluate(fora), [], f'Configurações › {aba}: os botões dentro do cartão')
        igual(pg.evaluate(pares)[1:3], [True, True], f'Configurações › {aba}: cada par terminando junto')
        pg.screenshot(path=f'{SP}/shots/desk-config-{aba}.png', full_page=True)
    linhas = pg.locator('#exportar .opts > li')
    igual([linhas.nth(i).locator('.ot b').inner_text() for i in range(linhas.count())], ['Lançamentos (CSV)', 'Investimentos (CSV)', 'Dados completos (JSON)', 'Tudo (ZIP)'], 'Exportar: uma linha por arquivo (o relatório tem a sua linha no menu)')
    igual([linhas.nth(i).locator('.btn').inner_text().strip() for i in range(linhas.count())], ['Baixar CSV', 'Baixar CSV', 'Baixar JSON', 'Baixar ZIP'], 'Exportar: o botão de cada um')
    hrefs = [linhas.nth(i).locator('a[href]').get_attribute('href') if linhas.nth(i).locator('a[href]').count() else None for i in range(linhas.count())]
    igual(hrefs, ['api/export/lancamentos', 'api/export/csv', 'api/export/json', 'api/export/zip'], 'Exportar: os endereços')
    igual([urllib.request.urlopen(B + h).status for h in hrefs if h], [200, 200, 200, 200], 'Exportar: os quatro arquivos baixam')
    # Uso da IA: fala conta como Falar
    k0 = get('api/ia/uso')['today'].get('kinds', {})
    post('api/ia/ler', {'modo': 'caixa', 'texto': 'gastei 45 no mercado', 'fala': True})
    post('api/ia/ler', {'modo': 'caixa', 'texto': 'gastei 45 no mercado'})
    k = get('api/ia/uso')['today'].get('kinds', {})
    igual((k.get('fala', 0) - k0.get('fala', 0), k.get('caixa', 0) - k0.get('caixa', 0)), (1, 1), 'Uso da IA: a fala conta como Falar, o texto como ler lançamentos')
    pg.reload(); pg.wait_for_timeout(1000)
    igual(pg.inner_text('.cab h1'), 'Configurações', 'recarregar volta em Configurações')
    pg.click('[data-a="mais-aba"][data-v="integracoes"]'); pg.wait_for_timeout(1000)
    # 1.184.0 (o dono: "tirar fora esse em 7 dias de todos os apps"): sem a lista dos tipos; os dois pedidos nos Últimos pedidos
    igual(pg.locator('.uso-tipos').count(), 0, 'Uso da IA na tela: sem o Em 7 dias')
    ult = pg.locator('#uso-ia details.uso-ult').text_content() or ''
    sim('Falar os lançamentos' in ult and 'Ler lançamentos' in ult, 'Uso da IA na tela: Falar e Ler lançamentos nos Últimos pedidos', ult[:200])
    # tablet: volta às abas de baixo
    pg.set_viewport_size({'width': 900, 'height': 860}); pg.wait_for_timeout(300)
    igual((pg.locator('#lado').is_visible(), pg.locator('#nav').is_visible(), pg.locator('.top-acts').is_visible()), (False, True, False), 'a 900 px: abas de baixo, sem barra lateral nem ações no alto')
    print('ERROS', erros); b.close()
