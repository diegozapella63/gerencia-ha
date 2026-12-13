"""Assinaturas em promoção (Mais › Benefícios › Oportunidades), 1.64.0.

1. O catálogo: as assinaturas de vídeo, música e jogos usadas na TV, no celular e no videogame, cada uma com a página
   oficial e onde ela funciona.
2. Os aparelhos da casa vêm do InventarIA (TV Samsung, Xbox, celular Android...): ficam as assinaturas que funcionam
   em algum deles (sem o InventarIA, todas). Todo celular roda o que tem app no Android e no iPhone.
3. Uma vez por dia o app abre a página oficial e, só quando os preços dela mudaram, a IA do Home Assistant lista os
   planos e as promoções. Cada preço só vale se o trecho citado estiver escrito na página, com aquele número (como as
   dicas de economia, em assinaturas.py), e uma promoção só vale se for por tempo limitado (escrito perto do preço) e,
   quando o app sabe o preço de sempre, mais barata que ele.
Só biblioteca padrão do Python.
"""
import hashlib
import json
import re
import urllib.parse
from datetime import date

import assinaturas
import calc

TVS = ("tv_samsung", "tv_lg", "android_tv", "fire_tv", "roku", "apple_tv")
CELULAR = ("android", "ios")
TUDO = TVS + CELULAR + ("xbox", "playstation")

NOMES_APARELHO = {"tv_samsung": "TV Samsung", "tv_lg": "TV LG", "android_tv": "Google TV", "fire_tv": "Fire TV", "roku": "Roku",
                  "apple_tv": "Apple TV", "android": "Android", "ios": "iPhone", "xbox": "Xbox", "playstation": "PlayStation",
                  "switch": "Nintendo Switch"}
TIPOS = {"video": "Vídeo", "musica": "Música", "jogos": "Jogos"}

CATALOGO = [
    # vídeo
    {"id": "netflix", "nome": "Netflix", "tipo": "video", "url": "https://www.netflix.com/br/", "onde": TUDO, "padrao": r"\bnetflix\b"},
    {"id": "prime_video", "nome": "Prime Video", "tipo": "video", "url": "https://www.amazon.com.br/amazonprime", "onde": TUDO,
     "padrao": r"\bprime ?video\b|\bamazon prime\b|\bprime amazon\b"},
    {"id": "disney", "nome": "Disney+", "tipo": "video", "url": "https://www.disneyplus.com/pt-br", "onde": TUDO, "padrao": r"\bdisney\b"},
    {"id": "hbo_max", "nome": "HBO Max", "tipo": "video", "url": "https://www.hbomax.com/br/pt", "onde": TUDO, "padrao": r"\bhbo\b|^max$"},
    {"id": "globoplay", "nome": "Globoplay", "tipo": "video", "url": "https://globoplay.globo.com/assine/", "onde": TVS + CELULAR + ("xbox",),
     "padrao": r"\bglobo ?play\b"},
    {"id": "paramount", "nome": "Paramount+", "tipo": "video", "url": "https://www.paramountplus.com/br/", "onde": TUDO, "padrao": r"\bparamount\b"},
    {"id": "apple_tv", "nome": "Apple TV", "tipo": "video", "url": "https://www.apple.com/br/apple-tv-plus/", "onde": TUDO, "padrao": r"\bapple ?tv\b"},
    {"id": "youtube", "nome": "YouTube Premium", "tipo": "video", "url": "https://www.youtube.com/premium", "onde": TUDO + ("switch",),
     "padrao": r"\byoutube\b|\byt premium\b"},
    {"id": "crunchyroll", "nome": "Crunchyroll", "tipo": "video", "url": "https://www.crunchyroll.com/pt-br/premium", "onde": TUDO,
     "padrao": r"\bcrunchyroll\b"},
    {"id": "viki", "nome": "Rakuten Viki", "tipo": "video", "url": "https://www.viki.com/pass", "onde": TVS + CELULAR, "padrao": r"\bviki\b"},
    {"id": "mubi", "nome": "MUBI", "tipo": "video", "url": "https://mubi.com/pt/br", "onde": TVS + CELULAR, "padrao": r"\bmubi\b"},
    # música
    {"id": "spotify", "nome": "Spotify", "tipo": "musica", "url": "https://www.spotify.com/br-pt/premium/", "onde": TUDO, "padrao": r"\bspotify\b"},
    {"id": "deezer", "nome": "Deezer", "tipo": "musica", "url": "https://www.deezer.com/br/offers", "onde": TUDO, "padrao": r"\bdeezer\b"},
    {"id": "apple_music", "nome": "Apple Music", "tipo": "musica", "url": "https://www.apple.com/br/apple-music/", "onde": TUDO,
     "padrao": r"\bapple ?music\b"},
    {"id": "amazon_music", "nome": "Amazon Music Unlimited", "tipo": "musica", "url": "https://www.amazon.com.br/music/unlimited",
     "onde": TVS + CELULAR, "padrao": r"\bamazon ?music\b"},
    # jogos
    {"id": "game_pass", "nome": "Xbox Game Pass", "tipo": "jogos", "onde": ("xbox", "tv_samsung", "tv_lg", "fire_tv") + CELULAR,
     "url": "https://www.xbox.com/pt-BR/games/store/xbox-game-pass-ultimate/cfq7ttc0khs0", "padrao": r"\bgame ?pass\b|\bxbox\b"},
    {"id": "ps_plus", "nome": "PlayStation Plus", "tipo": "jogos", "url": "https://www.playstation.com/pt-br/ps-plus/", "onde": ("playstation",),
     "padrao": r"\bps ?plus\b|\bplaystation\b|\bpsn\b"},
    {"id": "nintendo", "nome": "Nintendo Switch Online", "tipo": "jogos", "url": "https://www.nintendo.com/pt-br/switch/online/",
     "onde": ("switch",), "padrao": r"\bnintendo\b"},
    {"id": "geforce_now", "nome": "GeForce NOW", "tipo": "jogos", "url": "https://abya.com/gfn/pt-BR",
     "onde": ("tv_samsung", "tv_lg", "android_tv") + CELULAR, "padrao": r"\bgeforce\b|\bgfn\b|\babya\b"},
    {"id": "boosteroid", "nome": "Boosteroid", "tipo": "jogos", "url": "https://boosteroid.com/",
     "onde": ("tv_samsung", "tv_lg", "android_tv") + CELULAR, "padrao": r"\bboosteroid\b"},
    {"id": "blacknut", "nome": "Blacknut", "tipo": "jogos", "url": "https://www.blacknut.com/pt-br",
     "onde": ("tv_samsung", "tv_lg", "android_tv", "fire_tv") + CELULAR, "padrao": r"\bblacknut\b"},
    {"id": "ea_play", "nome": "EA Play", "tipo": "jogos", "url": "https://www.ea.com/pt-br/ea-play", "onde": ("xbox", "playstation"),
     "padrao": r"\bea play\b"},
    {"id": "ubisoft_plus", "nome": "Ubisoft+", "tipo": "jogos", "url": "https://www.ubisoft.com/pt-br/ubisoft-plus", "onde": ("xbox", "playstation"),
     "padrao": r"\bubisoft\b"},
    {"id": "apple_arcade", "nome": "Apple Arcade", "tipo": "jogos", "url": "https://www.apple.com/br/apple-arcade/", "onde": ("ios", "apple_tv"),
     "padrao": r"\bapple ?arcade\b"},
    {"id": "play_pass", "nome": "Google Play Pass", "tipo": "jogos", "url": "https://play.google.com/intl/pt-BR/about/play-pass/",
     "onde": ("android",), "padrao": r"\bplay ?pass\b"},
]
POR_ID = {c["id"]: c for c in CATALOGO}

# ---------------------------------------------------------------- os aparelhos da casa (itens do InventarIA)

_TV = r"(?:tv|televis\w*|smart ?tv|qled|oled|crystal|the frame|nanocell|qned)"
APARELHOS = [
    ("tv_samsung", rf"\b{_TV}\b.*\bsamsung\b|\bsamsung\b.*\b{_TV}\b"),
    ("tv_lg", rf"\b{_TV}\b.*\blg\b|\blg\b.*\b{_TV}\b"),
    ("android_tv", rf"\b(?:google tv|android tv|chromecast|mi box|mi stick|tv box)\b"
                   rf"|\b(?:tcl|philips|sony|bravia|xiaomi|aiwa|toshiba|semp|multilaser|hisense)\b.*\b{_TV}\b"
                   rf"|\b{_TV}\b.*\b(?:tcl|philips|sony|bravia|xiaomi|aiwa|toshiba|semp|multilaser|hisense)\b"),
    ("fire_tv", r"\bfire ?tv\b|\bfire ?stick\b"),
    ("roku", r"\broku\b"),
    ("apple_tv", r"\bapple ?tv\b"),
    ("xbox", r"\bxbox\b"),
    ("playstation", r"\bplaystation\b|\bps ?[345]\b"),
    ("switch", r"\bnintendo\b|\bswitch (?:oled|lite|2)\b"),
    ("ios", r"\biphone\b|\bipad\b"),
    ("android", r"\b(?:galaxy|motorola|moto ?[a-z]\d*|redmi|poco|pixel|realme|oneplus|zenfone|android)\b"
                r"|\b(?:celular|smartphone|tablet)\b.*\b(?:samsung|xiaomi|lg|asus|tcl|nokia)\b"),
]


def aparelhos(itens):
    """{aparelho: [nomes dos itens]}: os aparelhos que rodam assinaturas, pelos nomes dos itens do InventarIA."""
    out = {}
    for it in itens or []:
        nome = str((it or {}).get("nome") or "").strip() if isinstance(it, dict) else ""
        n = assinaturas.normal(nome)
        if not n:
            continue
        for k, padrao in APARELHOS:
            if re.search(padrao, n) and nome not in out.setdefault(k, []):
                out[k].append(nome)
    return {k: v for k, v in out.items() if v}


def cabe(serv, tem):
    """A assinatura funciona em algum aparelho da casa? Todo celular roda o que tem app no Android e no iPhone."""
    onde = set(serv["onde"])
    return bool(onde & set(tem)) or {"android", "ios"} <= onde


def servicos(tem):
    """(as que funcionam nos aparelhos, as que ficam de fora); sem aparelhos (sem o InventarIA), todas."""
    if not tem:
        return list(CATALOGO), []
    dentro = [c for c in CATALOGO if cabe(c, tem)]
    return dentro, [c for c in CATALOGO if c not in dentro]


def nomes_aparelhos(tem):
    """ "TV Samsung, Xbox e celular": os aparelhos, na ordem do catálogo, e o celular no fim (todo mundo tem)."""
    ordem = [NOMES_APARELHO[k] for k in NOMES_APARELHO if k in tem and k not in CELULAR]
    cel = [NOMES_APARELHO[k] for k in CELULAR if k in tem]
    ordem += [f"celular ({' e '.join(cel)})" if cel else "celular"]
    return ordem


def de_quem_paga(d, hoje=None):
    """{id do serviço: valor por mês}: as assinaturas que já estão nos fixos de despesa."""
    ym = (hoje or date.today()).isoformat()[:7]
    out = {}
    for r in d.get("recorrencias") or []:
        if not isinstance(r, dict) or r.get("tipo") == "receita" or not calc.ativa_em(dict(r, freq="mensal"), ym):
            continue
        n = assinaturas.normal(r.get("descricao"))
        for c in CATALOGO:
            if n and re.search(c["padrao"], n):
                out[c["id"]] = round(out.get(c["id"], 0) + calc.mensal_recorrencia(r), 2)
                break
    return out


# ---------------------------------------------------------------- a página

_PRECO_BR = re.compile(r"R\$\s?\d")
_STR_JSON = re.compile(r'"((?:[^"\\\n]|\\.){4,400})"')
_SCRIPT = re.compile(r"<script\b[^>]*>(.*?)</script\s*>", re.S | re.I)
# 1.164.1: o preço partido no HTML (R$ 14<sup>,90</sup> vira «R$ 14 ,90» no texto)
_RS_PARTIDO = re.compile(r"(R\$\s?\d{1,6}) ([.,]\d{2})(?!\d)")
# 1.164.1 (o dono, com a HBO Max em «Sem como conferir»: "Literalmente no site já apareceu e literalmente a IA já trouxe
# ao perguntar"): a página feita em JavaScript guarda o preço num objeto do JSON, sem o R$ junto do número
# ("currencyCode": "BRL", "amount": {"plainText": "19,90"}, "period": "mês"); o preço mensal da HBO Max só estava ali
_J_TXT = r'(?:\{[^{}]{0,240}?"(?:plainText|text|value|formatted|display)"\s*:\s*)?'
_J_STR = r'"((?:[^"\\\n]|\\.){1,80})"'
_J_MOEDA = re.compile(r'"(?:currency|currencyCode|currency_code|priceCurrency|moeda)"\s*:\s*' + _J_TXT + r'"(?:BRL|R\$)"', re.I)
_J_VALOR = re.compile(r'"(amount|price|value|valor|preco|priceAmount|amountValue|(?:amount|price|value)_?in_?cents|cents|centavos)"\s*:\s*'
                      + _J_TXT + r'"?(?:R\$\s?)?(\d{1,5}(?:[.,]\d{1,2})?)(?!\d|[.,]\d)', re.I)
_J_NOME = re.compile(r'"(?:productName|planName|plan_name|displayName|name|title|nome|plano)"\s*:\s*' + _J_TXT + _J_STR, re.I)
_J_PERIODO = re.compile(r'"(?:period|periodicity|interval|billingPeriod|billing_period|recurrence|periodo|periodicidade)\w*"\s*:\s*'
                        + _J_TXT + _J_STR, re.I)


def _texto_json(s):
    try:
        return str(json.loads(f'"{s}"')).strip()
    except ValueError:
        return ""


def _per_json(p):
    n = assinaturas.normal(p)
    if re.search(r"\b(?:mes|mensal|month|monthly|mo|p1m)\b", n):
        return "/mês"
    if re.search(r"\b(?:ano|anual|year|yearly|annual|annually|yr|p1y|p12m)\b", n):
        return "/ano"
    return ""


def _precos_json(bloco):
    """1.164.1: os objetos de preço em reais do JSON de um <script>: [(nome do plano, valor, período)]. Vale o número com
    os centavos (19,90; 19.9) ou o inteiro de uma chave de centavos (priceInCents: 1990); o inteiro sem centavos fica de
    fora (não dá para saber se são reais ou centavos)."""
    b = bloco.replace('\\"', '"')  # o JSON escrito dentro de uma string do JavaScript
    out = []
    for m in _J_MOEDA.finditer(b):
        perto = list(_J_VALOR.finditer(b, max(0, m.start() - 300), m.end() + 300))
        if not perto:
            continue
        v = min(perto, key=lambda x: abs(x.start() - m.start()))
        chave, tok = v.group(1).lower(), v.group(2)
        if "cent" in chave:
            valor = int(tok) / 100 if tok.isdigit() else 0
        else:
            valor = calc.num_br(tok) if re.search(r"[.,]\d{1,2}$", tok) else 0
        if not 0.5 <= valor <= 10000:
            continue
        ini = min(m.start(), v.start())
        nomes = list(_J_NOME.finditer(b, max(0, ini - 600), ini))
        per = _J_PERIODO.search(b, v.end(), v.end() + 200)
        out.append((_linha(_texto_json(nomes[-1].group(1)), 60) if nomes else "", round(valor, 2),
                    _per_json(_texto_json(per.group(1))) if per else ""))
    return out


def _ja_escrito(nome, valor, texto):
    """O preço daquele plano já está escrito na página (numa linha com o nome dele, o R$ com o valor)?"""
    n = assinaturas.normal(nome)
    return any((not n or n in assinaturas.normal(ln)) and any(abs(x - valor) < 0.006 for x in _rs_valores(ln))
               for ln in str(texto or "").splitlines())


def _rs_valores(t):
    """Os valores escritos com R$ (também r$: o texto de comparar é minúsculo)."""
    return [n for m in re.finditer(r"r\$\s?(\d[\d.,]*\d|\d)", str(t or ""), re.I) for n in assinaturas.numeros(m.group(1))]


def texto_pagina(raw, max_extras=80):
    """O texto da página e, das páginas feitas em JavaScript (o preço vem num JSON dentro de um <script>), os textos
    com R$ escritos lá, uma linha cada. 1.164.1: o preço partido no HTML junto (R$ 14<sup>,90</sup>); e os objetos de
    preço do JSON sem o R$ ("currencyCode": "BRL", "amount": "19,90"), uma linha «<plano> R$ 19,90/mês» cada, quando a
    página ainda não escreve esse preço daquele plano."""
    texto = _RS_PARTIDO.sub(r"\1\2", assinaturas.html_texto(raw))
    vistos, extras, objetos = set(), [], []
    for bloco in _SCRIPT.findall(raw or ""):
        if "BRL" in bloco or "R$" in bloco:
            objetos += _precos_json(bloco)
        for m in _STR_JSON.finditer(bloco):
            s = m.group(1)
            if "R$" not in s and "R\\u0024" not in s:
                continue
            try:
                s = json.loads(f'"{s}"')
            except ValueError:
                continue
            s = re.sub(r"\s+", " ", assinaturas.html_texto(s) if "<" in s else s).strip()
            if _PRECO_BR.search(s) and len(s) <= 300 and s not in vistos and s not in texto:
                vistos.add(s)
                extras.append(s)
            if len(extras) >= max_extras:
                break
    for nome, valor, per in objetos:
        if len(extras) >= max_extras:
            break
        ln = (nome + " " if nome else "") + calc.fmt_brl(valor) + per
        # sem o período, o valor escrito em qualquer linha já basta (o «R$ 100,00 por ano» sem o nome do plano)
        if ln not in vistos and not _ja_escrito(nome if per else "", valor, "\n".join([texto] + extras)):
            vistos.add(ln)
            extras.append(ln)
    return "\n".join([texto] + extras if texto else extras)


def trechos(texto):
    """Só as partes com preço em reais, para mandar pouco texto à IA (e para saber se a página mudou)."""
    return assinaturas.trechos_preco(texto, limite=12000, margem=200, padrao=_PRECO_BR)


# a regra da leitura: mudou, toda página é lida de novo uma vez (1.163.1: o preço de vários meses; uma página que
# tinha ficado em «Sem como conferir» seria pulada pela mesma marca; 1.164.1: o anual parcelado em 12x e o preço do JSON)
LEITURA = "1.164.1"


def assinatura_trechos(t):
    return hashlib.sha1((LEITURA + "\n" + assinaturas.para_comparar(t)).encode()).hexdigest()[:16]


PROMPT = """Você lê a página oficial de {nome} ({url}). Abaixo estão os trechos da página com preços em reais.
Responda só com JSON válido, sem texto antes ou depois:
{{"planos": [{{"plano": "nome do plano", "mensal": 29.9, "total": 0, "meses": 1, "trecho": "..."}}],
 "promocoes": [{{"plano": "nome do plano", "preco": 9.9, "total": 0, "meses": 3, "depois": 29.9, "ate": "AAAA-MM-DD",
   "quem": "para quem vale, curto", "trecho": "..."}}]}}
Regras:
- planos: o preço de sempre de cada plano (o número escrito; não calcule): "mensal" é o preço por mês; o plano que a
  página só vende por vários meses (R$ 90,00 / 3 meses, R$ 200,00 / ano) vem com "mensal": 0, o preço em "total" e os
  meses em "meses" (o anual, 12). Cada período é um plano. O anual parcelado (12x R$ 18,50) também tem "meses": 12, com o
  total anual escrito em "total" (sem ele, a parcela em "mensal").
- promocoes: só preços promocionais por tempo limitado: os primeiros meses mais baratos, um desconto até uma data, Black
  Friday. O plano anual ou semestral de sempre fica em planos, nem teste grátis é promoção.
- preco: o preço por mês na promoção, como está escrito; se a página só escrever o total, deixe 0 e ponha o total em "total".
- meses: por quantos meses vale o preço (0 se não disser); depois: o preço depois da promoção, se escrito (senão 0);
  ate: até quando dá para assinar, se escrito (senão ""); quem: novos assinantes, quem volta... se escrito (senão "").
- trecho: copie exatamente o pedaço da página com o preço (até 160 caracteres).
Use só números escritos nos trechos; não use preços que você conhece de memória. Sem promoção, "promocoes": [].

Trechos da página:
<<<
{trechos}
>>>"""


def prompt(serv, t):
    return PROMPT.format(nome=serv["nome"], url=serv["url"], trechos=t)


# 1.70.0: a página não abriu (o site recusa o app) ou não trouxe o preço em reais (só aparece no navegador, depois dos
# scripts): a IA busca na web. 1.143.0 (o dono, com a resposta de uma conversa com a IA sobre uma assinatura de jogos e o app dizendo
# "nem a busca da IA achou o preço por mês": a mesma pergunta do 1.141.0, "se você encontra aqui, pq não encontra dentro do
# APP?"): primeiro o site oficial e, sem o preço lá (o site que só mostra no navegador), as outras páginas de hoje
# (notícias, lojas, operadoras); cada preço com a página dele, que o app abre para conferir (o servidor, promo_busca).
PROMPT_BUSCA = """Use a busca na web agora. Procure os preços em reais das assinaturas de {nome} no Brasil, como estão hoje:
primeiro no site oficial ({url} ou outra página do mesmo site); se lá o preço não aparecer, em outras páginas atuais
(notícias desta semana, lojas, operadoras, comparadores).
Responda só com JSON válido, sem texto antes ou depois:
{{"fonte": "o endereço da página oficial, se você abriu uma",
 "planos": [{{"plano": "nome do plano", "mensal": 29.9, "fonte": "o endereço da página onde você viu", "trecho": "..."}}],
 "promocoes": [{{"plano": "nome do plano", "preco": 9.9, "total": 0, "meses": 3, "depois": 29.9, "ate": "AAAA-MM-DD",
   "quem": "para quem vale, curto", "fonte": "o endereço da página onde você viu", "trecho": "..."}}]}}
Regras:
- Só preços em reais (R$) que você viu hoje numa página, nunca de memória; o site oficial vale mais que as outras.
- planos: o preço de sempre de cada plano pago mês a mês (o número escrito; não calcule).
- promocoes: só preços promocionais por tempo limitado que valem hoje: os primeiros meses mais baratos, um desconto até
  uma data, Black Friday. Uma promoção que já acabou não entra. O plano anual ou semestral de sempre não é promoção, nem
  teste grátis.
- preco: o preço por mês na promoção, como está escrito; se a página só escrever o total, deixe 0 e ponha o total em "total".
- meses, depois, ate e quem: como estão escritos (senão 0 ou "").
- fonte: o endereço completo (https) da página de cada preço, como está no navegador.
- trecho: copie exatamente o pedaço da página com o preço em reais (até 160 caracteres), com as palavras em volta
  (como "oferta por tempo limitado" ou "até 30/11").
Se não conseguir buscar na web, responda {{"erro": "sem_busca"}}. Sem preço em reais em nenhuma página, "planos": [] e
"promocoes": []."""


def prompt_busca(serv):
    return PROMPT_BUSCA.format(nome=serv["nome"], url=serv["url"])


def _dominio(url):
    """O site de um endereço: www.ea.com/pt-br → ea.com; globoplay.globo.com → globo.com; loja.exemplo.com.br → exemplo.com.br."""
    host = (urllib.parse.urlparse(str(url or "")).hostname or "").lower().rstrip(".")
    partes = host.split(".")
    n = 3 if len(partes) >= 3 and partes[-1] == "br" and partes[-2] in ("com", "net", "org", "gov", "art", "tv") else 2
    return ".".join(partes[-n:]) if len(partes) >= n else ""


def fonte_oficial(serv, fonte):
    """A fonte que a IA deu é uma página do site do serviço (https, o mesmo site do endereço do catálogo)?"""
    u = urllib.parse.urlparse(str(fonte or "").strip())
    host = (u.hostname or "").lower()
    base = _dominio(serv["url"])
    return u.scheme == "https" and bool(base) and (host == base or host.endswith("." + base))


def limpar_busca(parsed, serv, hoje=None, antes=None, so_https=True):
    """O que a busca da IA achou. Cada plano e cada promoção com a página dele (a "fonte" de cada um, ou a de cima): os
    trechos sem R$ ou sem uma página https ficam fora; o resto com as mesmas regras da página (o número no trecho, por
    tempo limitado, mais barata), com os trechos de cada página fazendo as vezes dela. 1.143.0: o que veio de fora do site
    do serviço (uma notícia, uma loja) fica, com "onde" (o site) e "fonte" (a página, que o servidor abre para conferir o
    preço). Devolve ({planos, promocoes}, recusados, fonte): a fonte do site oficial, se houver, senão a primeira."""
    p = parsed if isinstance(parsed, dict) else {}
    topo = str(p.get("fonte") or "").strip()[:300]
    por, recusados = {}, 0
    for k in ("planos", "promocoes"):
        for x in (p.get(k) if isinstance(p.get(k), list) else [])[:16]:
            if not isinstance(x, dict):
                continue
            f = str(x.get("fonte") or topo).strip()[:300]
            u = urllib.parse.urlparse(f)
            if u.scheme not in (("https",) if so_https else ("https", "http")) or not u.hostname or not _PRECO_BR.search(str(x.get("trecho") or "")):
                recusados += 1
                continue
            por.setdefault(f, {"planos": [], "promocoes": []})[k].append(x)
    out = {"planos": [], "promocoes": []}
    fontes = sorted(por, key=lambda f: not fonte_oficial(serv, f))  # o site oficial primeiro: os planos dele valem
    for f in fontes:
        grupo = por[f]
        texto = "\n\n".join(_linha(x.get("trecho"), 200) for x in grupo["planos"] + grupo["promocoes"])  # uma linha cada
        lido, rec = limpar(grupo, texto, hoje, de_sempre(out["planos"], antes))
        recusados += rec
        host = urllib.parse.urlparse(f).hostname or ""
        de_fora = {} if fonte_oficial(serv, f) else {"onde": host if re.fullmatch(r"[\d.]+", host) else _dominio(f) or host, "fonte": f}
        for y in lido["planos"]:
            if all(_chave_plano(y) != _chave_plano(z) for z in out["planos"]):
                out["planos"].append({**y, **de_fora})
        vistos = {(assinaturas.normal(z["plano"]), z["preco"], z["meses"]) for z in out["promocoes"]}
        out["promocoes"] += [{**y, **de_fora} for y in lido["promocoes"] if (assinaturas.normal(y["plano"]), y["preco"], y["meses"]) not in vistos]
    oficial = next((f for f in fontes if fonte_oficial(serv, f)), fontes[0] if fontes else "")
    return out, recusados, oficial


def conferir_de_fora(lido, paginas, serv):
    """1.143.0: o que a busca achou fora do site oficial, conferido nas páginas abertas (paginas: {fonte: (endereço final,
    texto) ou None, quando não abriu}). A página que abre com preços em reais e sem o preço da IA sai; a que tem o preço
    e redireciona para o site do serviço vira dele (sem o onde); a que não abre fica, com o trecho que a IA copiou.
    1.164.1 (o dono: "como pode você não encontrar via app se na primeira pergunta nós encontramos?"): a que abre sem
    nenhum preço em reais (feita em JavaScript, a do login) não dá para conferir e fica também, com a página dela.
    Devolve (lido, quantos saíram)."""
    fora = 0

    def vale(x, *valores):
        nonlocal fora
        pg = paginas.get(x.get("fonte")) if x.get("onde") else None
        if not pg:
            return x
        final, texto = pg
        if not _PRECO_BR.search(texto or ""):
            return x
        if not any(v and _trecho_preco(v, texto) for v in valores):
            fora += 1
            return None
        if fonte_oficial(serv, final):
            return {k: v for k, v in x.items() if k not in ("onde", "fonte")}
        return x
    # 1.163.1: o plano de vários meses é conferido pelo total escrito (R$ 200,00 / ano) ou pelo preço por mês
    planos = [y for y in (vale(x, x.get("total"), x["mensal"]) for x in lido["planos"]) if y]
    promos = [y for y in (vale(x, x.get("total"), x["preco"]) for x in lido["promocoes"]) if y]
    return {"planos": planos, "promocoes": promos}, fora


# 1.136.0 (o dono, com a promoção da Disney+ no Omelete Shop: "o app passa a aceitar promoção de parceiro… mostrando onde
# ela foi vista"; "ou usar a IA se a IA é capaz de saber o preço"): uma busca na web só, para todas as assinaturas dos
# aparelhos, das promoções vendidas por parceiros (lojas, operadoras, bancos). Fica o que tem o preço em reais no
# trecho, por tempo limitado e mais barato que o preço de sempre (as mesmas regras do limpar, com o trecho como página).
PROMPT_PARCEIROS = """Use a busca na web agora. Procure as promoções que valem hoje no Brasil destas assinaturas, também as
vendidas por parceiros (lojas, operadoras de celular e internet, bancos, cartões, clubes de vantagens):
{nomes}.
Responda só com JSON válido, sem texto antes ou depois:
{{"promocoes": [{{"servico": "o nome da assinatura, como na lista", "onde": "quem vende (a loja, a operadora...)",
   "fonte": "o endereço da página onde você viu", "plano": "nome do plano", "preco": 9.9, "total": 0, "meses": 3,
   "depois": 29.9, "ate": "AAAA-MM-DD", "quem": "para quem vale, curto", "trecho": "..."}}]}}
Regras:
- Só o que você viu hoje numa página, com o preço em reais (R$); nunca preços de memória.
- Só preços promocionais por tempo limitado e mais baratos que o de sempre: os primeiros meses mais baratos, um
  desconto até uma data, Black Friday. O plano anual de sempre não é promoção, nem teste grátis, sorteio ou cashback.
- preco: o preço por mês na promoção, como está escrito; se a página só escrever o total, deixe 0 e ponha o total em "total".
- meses, depois, ate e quem: como estão escritos (senão 0 ou "").
- trecho: copie o pedaço da página com o preço em reais (até 160 caracteres), com as palavras em volta (como "oferta por
  tempo limitado" ou "até 30/11").
Se não conseguir buscar na web, responda {{"erro": "sem_busca"}}. Sem promoção, "promocoes": []."""
MAX_PARCEIROS = 20


def prompt_parceiros(servs):
    return PROMPT_PARCEIROS.format(nomes=", ".join(s["nome"] for s in servs))


def limpar_parceiros(parsed, servs, hoje=None, refs=None):
    """As promoções de parceiros que a busca achou: a assinatura pelo nome (das que funcionam nos aparelhos), a fonte em
    https, o trecho com o preço em reais conferido como uma página (limpar). refs: {id: {plano normalizado: preço de
    sempre}} das páginas oficiais. Cada uma com servico, fonte e onde (quem vende; vazio no site oficial)."""
    p = parsed if isinstance(parsed, dict) else {}
    out, vistos = [], set()
    for x in (p.get("promocoes") if isinstance(p.get("promocoes"), list) else [])[:40]:
        if not isinstance(x, dict):
            continue
        n = assinaturas.normal(x.get("servico"))
        serv = next((s for s in servs if n and re.search(s["padrao"], n)), None)
        fonte = str(x.get("fonte") or "").strip()[:300]
        u = urllib.parse.urlparse(fonte)
        trecho = _linha(x.get("trecho"), 200)
        if not serv or u.scheme != "https" or not u.hostname or not _PRECO_BR.search(trecho):
            continue
        lido, _ = limpar({"promocoes": [x]}, trecho, hoje, (refs or {}).get(serv["id"]))
        for y in lido["promocoes"]:
            chave = (serv["id"], assinaturas.normal(y["plano"]), y["preco"], y["meses"])
            if chave in vistos:
                continue
            vistos.add(chave)
            onde = "" if fonte_oficial(serv, fonte) else (_linha(x.get("onde"), 40) or _dominio(fonte))
            out.append({**y, "servico": serv["id"], "fonte": fonte, "onde": onde})
    return sorted(out, key=lambda y: y["preco"])[:MAX_PARCEIROS]


# ---------------------------------------------------------------- o que a IA leu, conferido

# o que diz que é por tempo limitado (perto do preço, na página)
_LIMITADA = re.compile(r"promo|oferta|black ?friday|cyber|desconto|\d+ ?% off|\boff\b|tempo limitado|so ate|somente ate|"
                       r"valid[oa] ate|ate o dia|primeiro mes|primeiros \d+ meses|\d+ primeiros meses|nos primeiros|metade do preco|"
                       r"primeiros meses|primeiros (?:dois|duas|tres|quatro|cinco|seis) meses|limited time|first (?:\w+ )?months?")
_MESES = ("janeiro", "fevereiro", "marco", "abril", "maio", "junho", "julho", "agosto", "setembro", "outubro", "novembro", "dezembro")
BARATA = 0.92  # a promoção custa no máximo 92% do preço de sempre


def _linha(v, n=60):
    return re.sub(r"\s+", " ", str(v or "")).strip()[:n]


def _perto(trecho_cmp, texto, margem=120):
    """A linha da página com o trecho e a de cima (o "Black Friday" escrito acima do preço); o trecho que passa de uma
    linha, com um pedaço em volta."""
    linhas = [assinaturas.para_comparar(x) for x in str(texto or "").splitlines()]
    for i, ln in enumerate(linhas):
        if trecho_cmp in ln:
            return " ".join(linhas[max(0, i - 1):i + 1])
    cmp = " ".join(linhas)
    i = cmp.find(trecho_cmp)
    return cmp[max(0, i - margem):i + len(trecho_cmp) + margem] if i >= 0 else trecho_cmp


def _data_escrita(d, perto):
    """A data está escrita perto do preço (30/11, 30/11/2026 ou 30 de novembro)?"""
    n = assinaturas.normal(perto)
    return bool(re.search(rf"\b0?{d.day}/0?{d.month}\b", perto) or re.search(rf"\b0?{d.day} de {_MESES[d.month - 1]}\b", n))


_RS_VALOR = re.compile(r"R\$\s?(\d[\d.,]*\d|\d)")
# 1.163.1 (o dono, com a página de uma assinatura de jogos com o plano de 3 meses e o anual «economize 44%» e o app
# dizendo «Sem como conferir»: "Não faz sentido dizer que não tem como conferir, pois eu digitando na IA ele me trouxe
# que os 200 reais por ano está 44% off"): o preço de vários meses (R$ 200,00 / ano, R$ 90,00 por 3 meses) e o desconto
# que a página escreve junto (economize 44%, -44%, 44% off)
# 1.164.1: também em inglês (R$18.50/month, per year), como na página da HBO Max para quem já entrou
_PERIODO = re.compile(r"^\s*(?:/|por|a cada|no|ao|cada|per|every|a)?\s*(?:(\d{1,2})\s*(?:mes(?:es)?|months?)\b|(ano|anual|year\b|yr\b|yearly|annually)|"
                      r"(semestre|semestral)|(trimestre|trimestral)|(mes|mensal|month|monthly|mo)\b)")
_PCT = re.compile(r"(?:econom\w*|desconto|poupe|salve|save|ganhe)\D{0,25}?(\d{1,2}) ?%|(?:^|[\s(])-\s?(\d{1,2}) ?%|(\d{1,2}) ?% ?(?:off|de desconto|a menos|mais barato)")
# 1.164.1 (o dono, com a HBO Max em «Sem como conferir» e a página com «12x R$ X /mês» e «Preço anual total: R$ Y»):
# o parcelado (12x R$ X: 12 meses) e o período escrito logo antes do preço
_PARCELAS = re.compile(r"\b(\d{1,2}) ?x(?: de)?$")
_ANTES = re.compile(r"\b(?:(anual|ano|annual|yearly|year)|(semestral|semestre)|(trimestral|trimestre))(?: total)?(?: de| por| of)?$")
_PER_PALAVRAS = {12: r"anual|anualmente|ano|12 meses|annual|annually|yearly|year", 6: r"semestral|semestre|6 meses",
                 3: r"trimestral|trimestre|3 meses"}



def _trecho_preco(valor, texto):
    """1.136.0 (o dono: "a conferência passa a procurar o preço (R$ e o número) na página, e não a frase inteira
    copiada"): o pedaço da página com esse valor em reais (até 160 caracteres em volta do R$), de preferência o que diz
    que é por tempo limitado perto dele; sem o valor na página, ""."""
    achados = []
    for ln in str(texto or "").splitlines():
        for m in _RS_VALOR.finditer(ln):
            if any(abs(n - valor) < 0.006 for n in assinaturas.numeros(m.group(1))):
                a = max(0, min(m.start() - 70, len(ln) - 160))  # a linha que cabe, inteira
                if a:  # começa e termina numa palavra inteira
                    sp = ln.find(" ", a, m.start())
                    a = sp + 1 if sp >= 0 else m.start()
                t = ln[a:a + 160]
                if a + 160 < len(ln) and t.rfind(" ") > m.end() - a:
                    t = t[:t.rfind(" ")]
                achados.append(_linha(t, 160))
                break
    for t in achados:
        if _LIMITADA.search(assinaturas.normal(_perto(assinaturas.para_comparar(t), texto))):
            return t
    return achados[0] if achados else ""


def periodos(texto):
    """Os preços em reais da página escritos com o período logo depois: [(valor, meses, linha)]. 1.164.1: também o
    parcelado (12x R$ 18,50: R$ 222,00 em 12 meses) e o período escrito logo antes (preço anual total: R$ 222,00)."""
    out = []
    for ln in str(texto or "").splitlines():
        for m in _RS_VALOR.finditer(ln):
            nums = sorted(assinaturas.numeros(m.group(1)))
            if not nums:
                continue
            antes = assinaturas.normal(ln[max(0, m.start() - 40):m.start()])
            x = _PARCELAS.search(antes)
            if x and 2 <= int(x.group(1)) <= 36:
                out.append((round(nums[-1] * int(x.group(1)), 2), int(x.group(1)), _linha(ln, 200)))
            p = _PERIODO.match(assinaturas.normal(ln[m.end():m.end() + 30]))
            a = None if p else _ANTES.search(antes)
            if p:
                meses = int(p.group(1)) if p.group(1) else 12 if p.group(2) else 6 if p.group(3) else 3 if p.group(4) else 1
            elif a:
                meses = 12 if a.group(1) else 6 if a.group(2) else 3
            else:
                continue
            if 1 <= meses <= 36:
                out.append((nums[-1], meses, _linha(ln, 200)))
    return out


def _pct_perto(linha, texto, meses=0):
    """O desconto escrito na linha do preço ou na de cima (economize 44%): o número, ou 0. 1.164.1: sem ele, o do
    período do plano escrito numa linha curta, sem preço (a aba «Anual parcelado · Economize 25%» em cima dos planos)."""
    m = _PCT.search(calc._sem_acento(_perto(assinaturas.para_comparar(linha), texto)).lower())
    if m:
        return int(next(g for g in m.groups() if g))
    pal = _PER_PALAVRAS.get(meses) or rf"{meses} meses"
    for ln in str(texto or "").splitlines() if meses >= 2 else []:
        n = calc._sem_acento(ln).lower()
        if len(n) <= 80 and "r$" not in n and re.search(rf"\b(?:{pal})\b", n) and (m := _PCT.search(n)):
            return int(next(g for g in m.groups() if g))
    return 0


def _chave_plano(y):
    """Cada período é um plano: o Standard mensal e o Standard anual, com o mesmo nome, são dois (1.164.1)."""
    return assinaturas.normal(y.get("plano")), int(y.get("meses") or 1)


def _sem_periodo(nome):
    """O nome do plano sem o período: «Standard anual» e «Standard» são o mesmo plano em períodos diferentes."""
    n = re.sub(r"\b(?:\d+ meses|\d+ ?x|plano|anual|anuais|mensal|semestral|trimestral|parcelado|ano|mes|meses|annual|yearly|"
               r"monthly|installments?)\b", " ", assinaturas.normal(nome))
    return re.sub(r"\s+", " ", n).strip()


def _mais_curto(y, planos):
    """O plano para comparar o de vários meses: o mais curto do mesmo nome (o Standard mensal para o Standard anual);
    sem ele, o mais curto da página, se for um só. Nenhum: None."""
    menores = [z for z in planos if (z.get("meses") or 1) < y["meses"]]
    mesmo = [z for z in menores if _sem_periodo(z["plano"]) == _sem_periodo(y["plano"])]
    for grupo in (mesmo, menores):
        if grupo:
            curto = min(z.get("meses") or 1 for z in grupo)
            c = [z for z in grupo if (z.get("meses") or 1) == curto]
            if len(c) == 1 or grupo is mesmo:
                return c[0]
    return None


def de_sempre(planos, antes=None):
    """{plano normalizado: o preço por mês de sempre} dos planos lidos, sobre os de antes; com o mesmo nome, o do plano
    mensal vale mais que o preço por mês do plano de vários meses (1.164.1)."""
    ref = dict(antes or {})
    ps = [y for y in planos or [] if isinstance(y, dict) and y.get("mensal")]
    for y in sorted(ps, key=lambda y: -int(y.get("meses") or 1)):
        ref[assinaturas.normal(y.get("plano"))] = y["mensal"]
    return ref


def _plano_periodo(mensal, total, meses, pers):
    """O plano de vários meses que a página confirma: o total escrito com o período (os meses da IA, se ela disse), ou o
    preço por mês que a IA calculou vezes os meses de um preço da página. Devolve (total, meses, linha) ou None."""
    for v, m, ln in pers:
        if m < 2:
            continue
        if total > 0 and abs(v - total) < 0.006 and (not meses or meses == m):
            return v, m, ln
        if total <= 0 and mensal > 0 and abs(v - mensal * m) <= 0.01 * m:
            return v, m, ln
    return None


def limpar(parsed, texto, hoje=None, antes=None):
    """Fica só com o que a página confirma. antes: {plano normalizado: preço de sempre} de uma leitura anterior (a
    página da promoção às vezes não mostra o preço de sempre). Devolve ({planos, promocoes}, recusados)."""
    hoje = hoje or date.today()
    p = parsed if isinstance(parsed, dict) else {}
    cmp = assinaturas.para_comparar(texto)
    recusados = 0
    planos, pers = [], periodos(texto)
    for x in (p.get("planos") if isinstance(p.get("planos"), list) else [])[:16]:
        if not isinstance(x, dict):
            continue
        v = round(calc.num_br(x.get("mensal")), 2)
        total, meses = round(calc.num_br(x.get("total")), 2), int(calc.num_br(x.get("meses")))
        if v <= 0 and total <= 0:
            continue
        extra = {}
        if v <= 0 or meses >= 2 or (not assinaturas.confere(str(x.get("trecho") or ""), v, cmp) and not _trecho_preco(v, texto)):
            achou = _plano_periodo(v, total, meses, pers)
            if not achou:
                recusados += 1
                continue
            total, meses, ln = achou
            v = round(total / meses, 2)
            extra = {"total": total, "meses": meses, "pct": _pct_perto(ln, texto, meses), "trecho": ln[:160]}
        nome = _linha(x.get("plano"), 50) or "Plano"
        if all(_chave_plano({"plano": nome, **extra}) != _chave_plano(y) for y in planos):
            planos.append({"plano": nome, "mensal": v, **extra})
    ref = de_sempre(planos, antes)
    promos, vistos = [], set()
    for x in (p.get("promocoes") if isinstance(p.get("promocoes"), list) else [])[:16]:
        if not isinstance(x, dict):
            continue
        trecho = _linha(x.get("trecho"), 200)
        tc = assinaturas.para_comparar(trecho)
        preco, total = round(calc.num_br(x.get("preco")), 2), round(calc.num_br(x.get("total")), 2)
        if (len(tc) < 3 or tc not in cmp) and (preco > 0 or total > 0):
            # 1.136.0: a IA não copiou o trecho igual à página: vale o pedaço da página com o preço em reais
            trecho = _trecho_preco(preco if preco > 0 else total, texto) or trecho
            tc = assinaturas.para_comparar(trecho)
        meses = int(calc.num_br(x.get("meses")))
        nums = assinaturas.numeros(trecho)
        if not (1 <= meses <= 36 and any(abs(n - meses) < 0.01 for n in nums)):
            meses = 0
        if preco <= 0 and total > 0 and meses:
            preco, por_total = round(total / meses, 2), total
        else:
            por_total = 0
        if preco <= 0 or len(tc) < 3 or tc not in cmp or not any(abs(n - (por_total or preco)) < 0.006 for n in nums):
            recusados += 1
            continue
        perto = _perto(tc, texto)
        ate = calc.parse_data(str(x.get("ate") or "")[:10])
        if ate and ate < hoje:
            continue  # já acabou
        ate = ate if ate and _data_escrita(ate, perto) else None
        plano = _linha(x.get("plano"), 50)
        depois = round(calc.num_br(x.get("depois")), 2)
        if depois and not any(abs(n - depois) < 0.006 for n in assinaturas.numeros(perto)):
            depois = 0
        # 1.164.1 (o dono: "E o blacknut trouxe também"): o preço dos primeiros meses com o de depois escrito em reais
        # («R$ 9,90/mês nos dois primeiros meses, depois R$ 19,90») também diz que é por tempo limitado
        intro = depois > preco and any(abs(n - depois) < 0.006 for n in _rs_valores(perto))
        if not ate and not intro and not _LIMITADA.search(assinaturas.normal(perto)):
            continue  # não diz que é por tempo limitado: o plano de sempre
        normal = depois or ref.get(assinaturas.normal(plano)) or (min(ref.values()) if len(ref) == 1 else 0)
        if normal and preco > normal * BARATA:
            continue  # não é mais barato que o de sempre
        quem = _linha(x.get("quem"), 60)
        if quem and assinaturas.para_comparar(quem) not in cmp:
            quem = ""
        chave = (assinaturas.normal(plano), preco, meses)
        if chave in vistos:
            continue
        vistos.add(chave)
        promos.append({"plano": plano, "preco": preco, "meses": meses, "normal": round(normal, 2), "ate": ate.isoformat() if ate else "",
                       "quem": quem, "trecho": trecho[:160], **({"total": por_total} if por_total else {})})
    # 1.163.1: o plano de vários meses com o desconto escrito na página (economize 44%) também entra, com o preço por
    # mês, o total e o desconto; o de sempre dele é o do plano mais curto. Sem o desconto escrito, fica só nos planos.
    # 1.164.1: o de sempre é o mais curto do mesmo nome (o Standard mensal para o Standard anual parcelado em 12x); sem
    # um plano mais curto para comparar, vale o desconto escrito (de pelo menos 8%)
    for y in planos:
        if not y.get("pct") or (y.get("meses") or 1) < 2:
            continue
        curto = _mais_curto(y, planos)
        normal = curto["mensal"] if curto else 0
        chave = (assinaturas.normal(y["plano"]), y["mensal"], y["meses"])
        if (y["mensal"] > normal * BARATA if normal else y["pct"] < round((1 - BARATA) * 100)) or chave in vistos:
            continue
        vistos.add(chave)
        promos.append({"plano": y["plano"], "preco": y["mensal"], "meses": y["meses"], "normal": normal, "ate": "", "quem": "",
                       "trecho": y["trecho"], "total": y["total"], "pct": y["pct"], "periodo": True})
    return {"planos": planos, "promocoes": sorted(promos, key=lambda y: y["preco"])}, recusados


def id_promo(sid, x):
    return "promo:" + sid + ":" + hashlib.sha1(repr((assinaturas.normal(x.get("plano")), x["preco"], x.get("meses") or 0)).encode()).hexdigest()[:10]


def valendo(lida, hoje=None):
    """As promoções de uma leitura que ainda valem (a data de até quando não passou)."""
    hoje = (hoje or date.today()).isoformat()
    return [x for x in (lida or {}).get("promocoes") or [] if not x.get("ate") or x["ate"] >= hoje]


def linha(nome, x):
    """ "HBO Max: R$ 9,90 por mês por 3 meses (depois R$ 29,90)"; o plano de vários meses com o desconto: "Nuvem Jogos:
    R$ 11,67 por mês no plano de 12 meses (R$ 140,00), 30% a menos"."""
    if x.get("periodo"):
        t = f"{nome}: {calc.fmt_brl(x['preco'])} por mês no plano de {x['meses']} meses ({calc.fmt_brl(x.get('total') or 0)})"
        return t + (f", {x['pct']}% a menos" if x.get("pct") else "") + (f", em {x['onde']}" if x.get("onde") else "")
    t = f"{nome}: {calc.fmt_brl(x['preco'])} por mês"
    if x.get("meses"):
        t += f" por {x['meses']} {'mês' if x['meses'] == 1 else 'meses'}"
    if x.get("normal"):
        t += f" (depois {calc.fmt_brl(x['normal'])})"
    if x.get("onde"):
        t += f", em {x['onde']}"  # 1.136.0: a de um parceiro diz onde
    return t


TEXTOS = {
    "pendente": "ainda não conferida",
    "sem_acesso": "o site não deixa o app abrir a página",
    "sem_precos": "o preço em reais só aparece no navegador",
    "erro_ia": "a IA não conseguiu ler",
    "nao_confere": "a IA citou preços que não estão na página",
    "ia_desligada": "a IA está desligada",
    "sem_ia": "sem IA no Home Assistant",
    "busca_vazia": "nem a busca da IA achou o preço por mês",
}

# ---------------------------------------------------------------- a IA simulada (testes e desenvolvimento)

_SIM_PLANO = re.compile(r"^(?:Plano )?(.+?): R\$ ?(\d+,\d{2}) por m[eê]s$", re.I)
_SIM_PROMO = re.compile(r"^(?:Oferta|Promoção|Black Friday)[^:]*: (.+?) por R\$ ?(\d+,\d{2}) por m[eê]s(?: nos (\d+) primeiros meses)?"
                        r"(?:, depois R\$ ?(\d+,\d{2}))?(?:, até (\d{2})/(\d{2})/(\d{4}))?(?:, para (.+?))?\.?$", re.I)


def simulados(texto):
    """A IA de mentira: "Plano Básico: R$ 29,90 por mês" é um plano; "Oferta: Básico por R$ 9,90 por mês nos 3
    primeiros meses, depois R$ 29,90, até 30/11/2026, para novos assinantes" é uma promoção."""
    out = {"planos": [], "promocoes": []}
    for ln in str(texto or "").splitlines():
        ln = ln.strip()
        m = _SIM_PROMO.match(ln)
        if m:
            out["promocoes"].append({"plano": m.group(1), "preco": calc.num_br(m.group(2)), "meses": int(m.group(3) or 0),
                                     "depois": calc.num_br(m.group(4)) if m.group(4) else 0,
                                     "ate": f"{m.group(7)}-{m.group(6)}-{m.group(5)}" if m.group(5) else "",
                                     "quem": m.group(8) or "", "trecho": ln[:160]})
            continue
        m = _SIM_PLANO.match(ln)
        if m:
            out["planos"].append({"plano": m.group(1), "mensal": calc.num_br(m.group(2)), "trecho": ln[:120]})
    return out
