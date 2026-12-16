"""1.166.0 (o dono, no estudo dos gráficos dos apps: «gráficos que realmente importam, que tragam coisas boas ou ruins»): os
Gráficos com o servidor de verdade e uma casa inventada (Ana e Beto, Banco Sol e Banco Lua): primeiro os que levam a uma
ação (Renda comprometida, O que mais subiu, Quanto sobrou e Cartões, cada um com o sinal), depois o Fluxo, o Saldo e a
Evolução; sem a Divisão do patrimônio nem os Gastos por categoria de um mês só. O Relatório › Gráficos mostra os mesmos, e
o Baixar PDF baixa o arquivo. Capturas no escuro (celular) e no claro (computador)."""
import sys, json, re, zlib, urllib.request
from datetime import date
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


def ym_mais(ym, n):
    a, m = int(ym[:4]), int(ym[5:7]) - 1 + n
    return f'{a + m // 12}-{m % 12 + 1:02d}'


hoje = date.today()
ym0 = hoje.isoformat()[:7]
meses = [ym_mais(ym0, -k) for k in range(5, -1, -1)]
dia = f'{min(hoje.day, 28):02d}'
lanc = []
for k, ym in enumerate(meses):  # o mercado sobe neste mês; o restaurante cai
    lanc.append({'id': f'm{k}', 'tipo': 'despesa', 'descricao': 'Supermercado de teste', 'valor': 600 + (300 if ym == ym0 else 10 * k),
                 'data': f'{ym}-01', 'categoria': 'c-mercado', 'conta': 'k-sol', 'cartao': False, 'pago': True})
    lanc.append({'id': f'r{k}', 'tipo': 'despesa', 'descricao': 'Restaurante de teste', 'valor': 150 - 10 * k, 'data': f'{ym}-01',
                 'categoria': 'c-restaurantes', 'conta': 'k-sol', 'cartao': False, 'pago': True})
for n in range(8):  # uma compra em 8 vezes no cartão: o limite usado passa de 70%
    ym = ym_mais(ym0, n - 2)
    lanc.append({'id': f'g{n}', 'tipo': 'despesa', 'descricao': f'Geladeira de teste {n + 1}/8', 'valor': 400, 'data': f'{ym}-02', 'categoria': '',
                 'conta': 'k-lua', 'cartao': True, 'pago': ym < ym0, 'grupo': 'grp-teste', 'parcela': f'{n + 1}/8'})
rec = [{'id': 'r-sal', 'tipo': 'receita', 'descricao': 'Salário de teste', 'valor': 6000, 'categoria': 'c-salario', 'conta': 'k-sol', 'cartao': False,
        'dia': 1, 'freq': 'mensal', 'inicio': meses[0]},
       {'id': 'r-alu', 'tipo': 'despesa', 'descricao': 'Aluguel de teste', 'valor': 1800, 'categoria': '', 'conta': 'k-sol', 'cartao': False,
        'dia': 1, 'freq': 'mensal', 'inicio': meses[0]},
       {'id': 'r-str', 'tipo': 'despesa', 'descricao': 'Streaming de teste', 'valor': 45, 'categoria': 'c-assinaturas', 'conta': 'k-lua', 'cartao': True,
        'dia': 1, 'freq': 'mensal', 'inicio': meses[0]}]
for ym in meses[:-1]:  # os fixos dos meses fechados, lançados e pagos
    for r in rec:
        x = {k: v for k, v in r.items() if k not in ('dia', 'freq', 'inicio')}
        x.update({'id': f"{r['id']}-{ym}", 'data': f'{ym}-01', 'pago': True, 'recorrencia': r['id'], 'competencia': ym})
        lanc.append(x)
bancos = [{'id': 'b-sol', 'nome': 'Banco Sol', 'cor': '#62B5FF', 'contas': [{'id': 'k-sol', 'pessoa': 'Ana', 'cartao': False}]},
          {'id': 'b-lua', 'nome': 'Banco Lua', 'cor': '#B99BFF',
           'contas': [{'id': 'k-lua', 'pessoa': 'Beto', 'cartao': True, 'fechamento': 25, 'vencimento': 5, 'limite': 3000}]}]

with sync_playwright() as p:
    b = p.chromium.launch()
    pg = b.new_page(viewport={'width': 390, 'height': 844}, color_scheme='dark', device_scale_factor=2, accept_downloads=True)
    pg.set_default_timeout(8000)
    pg.on('pageerror', lambda e: erros.append(str(e)))
    pg.on('console', lambda m: erros.append(m.text) if m.type == 'error' else None)
    d = req('api/state')
    d.update({'lancamentos': lanc, 'recorrencias': rec, 'bancos': bancos, 'exemplo': False})
    req('api/state', d, 'PUT')
    igual(sorted(req('api/graficos/uso')), ['meses'], 'o uso do limite mês a mês (o log da rotina)')
    pg.goto(B); pg.wait_for_timeout(1000)
    pg.click('#nav [data-v="mais"]'); pg.wait_for_timeout(300)
    pg.click('#app .menu-row[data-v="graficos"]'); pg.wait_for_timeout(600)
    ids = pg.evaluate("[...document.querySelectorAll('#app section.card.g-sec')].map(c => c.id)")
    igual(ids, ['g-resumo', 'g-renda', 'g-subiu', 'g-subiu3', 'g-sobra', 'g-cartoes', 'g-fluxo', 'g-saldo'], 'primeiro os que levam a uma ação')
    sem(' '.join(ids), 'g-divisao', 'sem a Divisão do patrimônio')
    igual(pg.get_attribute('#g-cartoes .rot-ic', 'class'), 'rot-ic falta', 'o cartão passou de 70%: vermelho')
    tem(pg.inner_text('#g-cartoes .g-txt'), 'Banco Lua · Beto: R$ 2.400 de R$ 3.000, passou de 70%', 'o pior cartão')
    tem(pg.inner_text('#g-subiu .g-txt'), 'Mercado +R$', 'o mercado subiu')
    # 1.168.0: o Saldo em caixa com o sinal e a frase (o salário do mês cobre o aluguel)
    igual(pg.get_attribute('#g-saldo .rot-ic', 'class'), 'rot-ic bom', 'o caixa fecha o mês positivo: verde')
    igual(pg.inner_text('#g-saldo .g-txt.bom'), 'O caixa fecha o mês positivo', 'a frase do Saldo em caixa')
    # 1.174.0 (o dono: "sem esse botão, deve ser dois cards, o que mais subiu no mês anterior e a média dos últimos 3 meses")
    igual(pg.locator('#app [data-a="g-subiu"]').count(), 0, 'sem a escolha')
    igual([pg.inner_text('#g-subiu .rot-t'), pg.inner_text('#g-subiu3 .rot-t')], ['O que mais subiu no mês', 'O que mais subiu em 3 meses'], 'um cartão para cada comparação')
    sim(pg.locator('#g-renda svg.g-svg rect').count() > 6, 'a renda comprometida, em pilhas')
    sim(pg.locator('#g-sobra svg.g-svg circle').count() >= 2, 'quanto sobrou, mês a mês')
    sim(not pg.evaluate("document.documentElement.scrollWidth > document.documentElement.clientWidth"), 'nada sai da tela (390 px)')
    pg.screenshot(path=f'{SP}/shots/graficos-celular.png', full_page=True)
    tem(pg.inner_text('#g-subiu3 .nota'), 'a média dos 3 meses antes', 'contra a média de 3 meses')
    # o Relatório › Gráficos: os mesmos, desenhados pelo servidor
    pg.click('#nav [data-v="mais"]'); pg.wait_for_timeout(300)
    pg.click('#app .menu-row[data-v="relatorio"]')
    pg.click('#app .rel-abas [data-v="graficos"]')
    pg.wait_for_function("() => (document.getElementById('rel-corpo')?.shadowRoot?.querySelector('main.relatorio')?.dataset.escolhas || '').includes('graficos')")  # 1.173.2: o título é igual nas abas
    pg.wait_for_timeout(300)
    igual(pg.inner_text('#rel-corpo .cab h1'), 'Relatório', 'o título no cabeçalho (1.173.2: só Relatório)')
    titulos = [h.split('\n')[0].strip() for h in pg.locator('#rel-corpo h2 > span').all_inner_texts()]
    igual(titulos, ['Renda comprometida', 'O que mais subiu no mês', 'O que mais subiu em 3 meses', 'Quanto sobrou', 'Cartões', 'Fluxo de caixa mensal', 'Saldo em caixa'], 'na ordem da tela')
    tem(pg.inner_text('#rel-corpo main'), 'Banco Lua · Beto: R$ 2.400 de R$ 3.000, passou de 70%', 'o mesmo texto da tela')
    tem(pg.inner_text('#rel-corpo main'), 'O caixa fecha o mês positivo', 'a mesma frase do Saldo em caixa')
    sim(pg.locator('#rel-corpo svg.graf').count() >= 5, 'os gráficos em SVG')
    pg.screenshot(path=f'{SP}/shots/graficos-relatorio.png', full_page=True)
    with pg.expect_download(timeout=30000) as dl:
        pg.click('.rel-tools a.btn')
    arq = dl.value
    igual(arq.suggested_filename, f'graficos-{hoje.isoformat()}.pdf', 'o PDF baixa')
    caminho = f'{SP}/shots/graficos.pdf'; arq.save_as(caminho)
    corpo = open(caminho, 'rb').read()
    sim(corpo.startswith(b'%PDF-1.4'), 'é um PDF')
    t = ' | '.join(textos_pdf(corpo))
    for x in ('Relatório', 'Renda comprometida', 'O que mais subiu', 'Quanto sobrou', 'Cartões', 'Fluxo de caixa mensal', 'Saldo em caixa',
              'O caixa fecha o mês positivo', 'Atenção'):
        tem(t, x, f'PDF: {x}')
    # no computador, no claro: duas colunas
    pg3 = b.new_page(viewport={'width': 1280, 'height': 900}, color_scheme='light')
    pg3.set_default_timeout(8000)
    pg3.on('pageerror', lambda e: erros.append(str(e)))
    pg3.goto(B); pg3.wait_for_timeout(800)
    pg3.click('#lado .side-link[data-v="graficos"]'); pg3.wait_for_timeout(800)
    xs = pg3.evaluate("[...new Set([...document.querySelectorAll('#app .g-pares.g-cartoes > .card')].map(c => Math.round(c.getBoundingClientRect().left)))].length")
    igual(xs, 2, 'computador: em duas colunas')
    pg3.screenshot(path=f'{SP}/shots/graficos-computador.png', full_page=True)
    b.close()
print('ERROS', erros)
