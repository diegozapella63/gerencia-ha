"""Monta preview/gerencia-previa.html: o app inteiro num arquivo só, com dados de exemplo (window.GERENCIA_DEMO),
para abrir sem servidor (ou publicar como página). Uso: python3 tools/montar_previa.py [saida.html]"""
import base64
import json
import os
import re
import sys

RAIZ = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, os.path.join(RAIZ, "gerencia", "app"))
import novidades  # noqa: E402  (o Sobre › Novidades da versão, do CHANGELOG.md, como o servidor)
W = os.path.join(RAIZ, "gerencia", "app", "www")
SAIDA = sys.argv[1] if len(sys.argv) > 1 else os.path.join(RAIZ, "preview", "gerencia-previa.html")

css = open(os.path.join(W, "styles.css"), encoding="utf-8").read()
js = open(os.path.join(W, "app.js"), encoding="utf-8").read()
# as caixas de seleção no visual do app (o mesmo arquivo dos outros apps), antes do app: o Voltar dela vem primeiro
caixas = open(os.path.join(W, "selectsheet.js"), encoding="utf-8").read()
# os campos de texto que a pessoa aumenta (o mesmo arquivo dos outros apps)
campos = open(os.path.join(W, "textareas.js"), encoding="utf-8").read()
# o Abrir tudo e o Fechar tudo (o mesmo arquivo dos outros apps)
dobrar = open(os.path.join(W, "dobrartudo.js"), encoding="utf-8").read()
# a tela numa aba nova pelo botão do meio (o mesmo arquivo dos outros apps)
abanova = open(os.path.join(W, "abanova.js"), encoding="utf-8").read()
# o texto dos botões que nunca corta (o mesmo arquivo dos outros apps)
semcorte = open(os.path.join(W, "semcorte.js"), encoding="utf-8").read()
# o fundo e os cartões do tema do Home Assistant (o mesmo arquivo dos outros apps)
tema = open(os.path.join(W, "hatema.js"), encoding="utf-8").read()
assert "</script" not in js and "</script" not in caixas and "</script" not in campos and "</script" not in tema and "</script" not in semcorte


def embute(m):
    b64 = base64.b64encode(open(os.path.join(W, "fonts", m.group(1) + ".woff2"), "rb").read()).decode()
    return f'url("data:font/woff2;base64,{b64}") format("woff2")'


css = re.sub(r'url\("fonts/([\w-]+)\.woff2"\) format\("woff2"\), url\("fonts/[\w-]+\.woff"\) format\("woff"\)', embute, css)
assert "fonts/" not in css
versoes = json.dumps(novidades.ler(), ensure_ascii=False).replace("</", "<\\/")
html = f'''<!doctype html>
<html lang="pt-BR">
<meta charset="utf-8">
<meta name="viewport" content="width=device-width, initial-scale=1, viewport-fit=cover">
<title>GerencIA</title>
<meta name="theme-color" content="#111111">
<style>
{css}
</style>
<main id="app" aria-live="polite"></main>
<nav id="nav" aria-label="Menu principal"><div class="in"></div></nav>
<div id="folhas"></div>
<div id="toast" role="status"></div>
<input type="file" id="arquivo" accept=".zip,.json" hidden>
<script>window.GERENCIA_DEMO = true; window.GERENCIA_NOVIDADES = {versoes};</script>
<script>
{caixas}
</script>
<script>
{tema}
</script>
<script>
{campos}
</script>
<script>
{abanova}
</script>
<script>
{dobrar}
</script>
<script>
{semcorte}
</script>
<script>
{js}
</script>
'''
os.makedirs(os.path.dirname(SAIDA), exist_ok=True)
open(SAIDA, "w", encoding="utf-8").write(html)
print(SAIDA, len(html), "bytes")
