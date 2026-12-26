"""Cálculos do GerencIA (espelho dos cálculos de www/app.js).

Taxas são guardadas em porcentagem (13.65 = 13,65% a.a.) e convertidas aqui.
"""
import calendar
import math
import re
import unicodedata
from datetime import date, datetime, timedelta
from decimal import ROUND_HALF_UP, Decimal, InvalidOperation

INDEXADORES = {
    "cdi_pct": "% do CDI",
    "cdi_mais": "CDI +",
    "pre": "Prefixado",
    "ipca_mais": "IPCA +",
    "selic_mais": "Selic +",
    "poupanca": "Poupança",
    "estimado": "Estimado",
    "parado": "Sem rendimento",
    "deprecia": "Perde valor",
}

TIPOS = {
    "cdb": "CDB",
    "lci": "LCI/LCA",
    "tesouro": "Tesouro",
    "poupanca": "Poupança",
    "caixinha": "Caixinha",
    "fundo": "Fundo",
    "acoes": "Ações/FII",
    "ouro": "Ouro",
    "dinheiro": "Dinheiro",
    "bens": "Bens",
    "previdencia": "Previdência",
    "outro": "Outro",
}

# o imposto de renda de cada tipo (como no app.js): reg = tabela regressiva, 15 = 15%, isento, nao = não se aplica
IR_TIPOS = {"cdb": "reg", "lci": "isento", "tesouro": "reg", "poupanca": "isento", "caixinha": "reg", "fundo": "reg", "acoes": "15",
            "ouro": "15", "dinheiro": "isento", "bens": "isento", "previdencia": "nao", "outro": "reg"}

# Indexadores de renda variável/sem rendimento não são corrigidos automaticamente.
SEM_CORRECAO = {"estimado", "parado"}


def parse_data(s):
    if not s:
        return None
    try:
        return datetime.strptime(str(s)[:10], "%Y-%m-%d").date()
    except ValueError:
        return None


def dias_uteis(d0, d1):
    """Dias úteis depois de d0 até d1, inclusive: de segunda a sexta, sem os feriados nacionais (1.165.0, os mesmos do
    feriado(); o diasUteis do app.js faz a mesma conta)."""
    if d0 is None or d1 is None or d1 <= d0:
        return 0
    total = (d1 - d0).days
    semanas, resto = divmod(total, 7)
    n = semanas * 5
    wd = d0.weekday()
    for i in range(1, resto + 1):
        if (wd + i) % 7 < 5:
            n += 1
    for a in range(d0.year, d1.year + 1):
        for s in feriados_do_ano(a):
            f = parse_data(s)
            if f and d0 < f <= d1 and f.weekday() < 5:
                n -= 1
    return n


def num(v, padrao=0.0):
    """Um número; o que não é (e NaN ou infinito, que vêm de um texto como «inf»): o padrão."""
    try:
        x = float(v)
    except (TypeError, ValueError, OverflowError):
        return padrao
    return x if math.isfinite(x) else padrao


def num_br(v, padrao=0.0):
    """Número vindo da IA ou de texto, entendendo o jeito brasileiro: "15.000" = 15000, "15.000,50" = 15000.5,
    "R$ 1.234,56" = 1234.56, "13,65" = 13.65; e também "1,234.56" e "6.50"."""
    if isinstance(v, bool):
        return padrao
    if isinstance(v, (int, float)):
        return num(v, padrao)
    t = re.sub(r"[^\d,.\-]", "", str(v or "").replace("−", "-"))
    if not re.search(r"\d", t):
        return padrao
    neg = t.startswith("-")
    t = t.replace("-", "")
    if "," in t and "." in t:
        dec = "," if t.rfind(",") > t.rfind(".") else "."
        t = t.replace("." if dec == "," else ",", "").replace(dec, ".")
    elif "," in t:
        partes = t.split(",")
        t = t.replace(",", ".") if len(partes) == 2 and len(partes[1]) != 3 else t.replace(",", "") if len(partes) > 2 or len(partes[1]) == 3 else t
    elif "." in t:
        partes = t.split(".")
        # "15.000" e "1.234.567": separador de milhar (três dígitos depois de cada ponto)
        if len(partes) > 2 or (len(partes[1]) == 3 and len(partes[0]) <= 3):
            t = t.replace(".", "")
    try:
        x = float(t)
    except ValueError:
        return padrao
    if not math.isfinite(x):  # 400 dígitos viram infinito
        return padrao
    return -x if neg else x


def taxa_anual(inv, ind):
    """Taxa anual efetiva estimada (decimal) com os índices de hoje."""
    t = num(inv.get("taxa")) / 100
    cdi = num(ind.get("cdi")) / 100
    selic = num(ind.get("selic")) / 100
    ipca = num(ind.get("ipca")) / 100
    tr = num(ind.get("tr")) / 100
    k = inv.get("indexador")
    if k == "cdi_pct":
        return cdi * t
    if k == "cdi_mais":
        return (1 + cdi) * (1 + t) - 1
    if k == "pre":
        return t
    if k == "ipca_mais":
        return (1 + ipca) * (1 + t) - 1
    if k == "selic_mais":
        return (1 + selic) * (1 + t) - 1
    if k == "poupanca":
        mensal = 0.005 if selic > 0.085 else (1 + 0.7 * selic) ** (1 / 12) - 1
        return ((1 + mensal) * (1 + tr)) ** 12 - 1
    if k == "estimado":
        return t
    if k == "deprecia":  # bens: perdem a taxa da categoria por ano (a taxa vem da tabela de Configurações › Opções)
        return -t
    return 0.0


def corrige_valores(data):
    """Mais › Configurações › Opções › Corrigir valores pelo rendimento: só desligada quando é False, como no app.js
    (ajustes.corrigir === false); 1.78.0: antes, um None aqui desligava e a IA via o valor informado, a tela o de hoje."""
    return ((data or {}).get("ajustes") or {}).get("corrigir", True) is not False


def valor_hoje(inv, ind, corrigir=True, hoje=None):
    hoje = hoje or date.today()
    v = num(inv.get("valor"))
    if not corrigir or inv.get("indexador") in SEM_CORRECAO:
        return v
    d0 = parse_data(inv.get("data_valor")) or hoje
    du = dias_uteis(d0, hoje)
    partes = inv.get("partes") if inv.get("indexador") == "deprecia" else None
    if partes:  # bem separado por categoria: cada parte perde a taxa da sua categoria
        return sum(num(p.get("valor")) * (1 - num(p.get("taxa")) / 100) ** (du / 252) for p in partes if isinstance(p, dict))
    return v * (1 + taxa_anual(inv, ind)) ** (du / 252)


def partes_hoje(inv, ind, corrigir=True, hoje=None):
    """As partes de um bem, com o valor de hoje de cada uma: [{"categoria", "valor", "taxa"}] (partesHoje no app.js).
    Um bem sem partes é uma só: a categoria dele (ou "outros"), com o valor de hoje."""
    hoje = hoje or date.today()
    partes = inv.get("partes") if inv.get("indexador") == "deprecia" and isinstance(inv.get("partes"), list) else None
    if partes:
        a = dias_uteis(parse_data(inv.get("data_valor")) or hoje, hoje) / 252 if corrigir else 0
        return [{"categoria": p.get("categoria") or "outros", "valor": num(p.get("valor")) * (1 - num(p.get("taxa")) / 100) ** a,
                 "taxa": num(p.get("taxa"))} for p in partes if isinstance(p, dict)]
    return [{"categoria": inv.get("categoria_bem") or "outros", "valor": valor_hoje(inv, ind, corrigir, hoje), "taxa": -taxa_anual(inv, ind) * 100}]


def definir_valor(inv, novo, data, ind, corrigir=True, hoje=None):
    """O novo valor de hoje de um investimento; um bem separado por categoria divide o valor novo na proporção de hoje. O
    definirValor do app.js."""
    novo = round(novo, 2)
    partes = inv.get("partes") if inv.get("tipo") == "bens" and isinstance(inv.get("partes"), list) else None
    ps = partes_hoje(inv, ind, corrigir, hoje) if partes else []
    if partes and len(ps) == len(partes):
        tot, resto, out = sum(p["valor"] for p in ps), novo, []
        for k, p in enumerate(partes):
            v = resto if k == len(ps) - 1 else (round(ps[k]["valor"] * novo / tot, 2) if tot > 0 else 0)
            resto = round(resto - v, 2)
            out.append(dict(p, valor=v))
        inv["partes"] = out
    inv.update(valor=novo, data_valor=data.isoformat(), atualizado_em=datetime.now().isoformat(timespec="seconds"))


def valor_em(inv, ind, anos, corrigir=True, hoje=None):
    """O valor daqui a `anos` anos, com a taxa de hoje, sem aportes e antes do IR, como na projeção do app (projetar no
    app.js): o que vence é reaplicado na mesma taxa. Um bem separado por categoria muda parte por parte."""
    partes = inv.get("partes") if inv.get("indexador") == "deprecia" else None
    if partes and isinstance(partes, list):
        hoje = hoje or date.today()
        a = dias_uteis(parse_data(inv.get("data_valor")) or hoje, hoje) / 252 if corrigir else 0
        return sum(num(p.get("valor")) * (1 - num(p.get("taxa")) / 100) ** (a + anos) for p in partes if isinstance(p, dict))
    return valor_hoje(inv, ind, corrigir, hoje) * (1 + taxa_anual(inv, ind)) ** anos


def aliquota(ir, dias):
    """A alíquota do IR (aliquota no app.js): na regressiva, 22,5% até 180 dias, 20% até 360, 17,5% até 720 e 15% depois."""
    if ir == "reg":
        return 0.225 if dias <= 180 else 0.2 if dias <= 360 else 0.175 if dias <= 720 else 0.15
    return 0.15 if ir == "15" else 0.0


def renda_reserva(data, hoje=None):
    """Onde o dinheiro de um plano anual renderia (rendaReserva no app.js): o seu investimento de liquidez diária que
    mais rende depois do IR; sem ele, a média dos seus investimentos; sem nada, 100% do CDI. {"r", "ir"}."""
    ind = data.get("indices") or {}
    corrigir = (data.get("ajustes") or {}).get("corrigir", True) is not False
    meus = [i for i in data.get("investimentos") or [] if i.get("titular") != "terceiros"
            and i.get("indexador") not in SEM_CORRECAO and taxa_anual(i, ind) > 0]
    ir_de = lambda i: IR_TIPOS.get(i.get("tipo"), "reg")  # noqa: E731
    liq = [i for i in meus if i.get("liquidez") == "diaria"]
    if liq:
        melhor = liq[0]
        for i in liq[1:]:
            if taxa_anual(i, ind) * (1 - aliquota(ir_de(i), 200)) > taxa_anual(melhor, ind) * (1 - aliquota(ir_de(melhor), 200)):
                melhor = i
        return {"r": taxa_anual(melhor, ind), "ir": ir_de(melhor)}
    if meus:
        vs = [(valor_hoje(i, ind, corrigir, hoje), taxa_anual(i, ind)) for i in meus]
        tot = sum(v for v, _ in vs)
        return {"r": sum(v * r for v, r in vs) / tot if tot > 0 else 0.0, "ir": "reg"}
    return {"r": num(ind.get("cdi")) / 100, "ir": "reg"}


def economia_real(mensal, anual, reserva):
    """Quanto o plano anual economiza de verdade (economiaReal no app.js): o que precisaria estar investido hoje para
    pagar as 12 mensalidades (rendendo na reserva, com o IR) menos o preço do anual."""
    rm = (1 + reserva["r"]) ** (1 / 12) - 1
    pv = sum(mensal / (1 + ((1 + rm) ** k - 1) * (1 - aliquota(reserva["ir"], k * 30.44))) for k in range(12))
    return {"real": pv - anual, "rende": 12 * mensal - pv, "desconto": 12 * mensal - anual}


def rende_mes(v, r):
    """Quanto rende por mês; bens que perdem valor não entram (0)."""
    return max(0.0, v * ((1 + r) ** (1 / 12) - 1))


# ---------------------------------------------------------------- oportunidades de investimento (Mais › Invest)

# a família de cada indexador, para comparar com o que a pessoa quer e com os investimentos dela:
# pos = em % do CDI, pre = em % ao ano, ipca = em IPCA + %
GRUPO_IDX = {"cdi_pct": "pos", "cdi_mais": "pos", "selic_mais": "pos", "poupanca": "pos", "pre": "pre", "ipca_mais": "ipca"}
# Avisar quando passar de (Mais › Invest › Oportunidades): o ajuste de cada família
ALVO_GRUPO = {"pos": "op_cdi", "pre": "op_pre", "ipca": "op_ipca"}


def equivalente(x, ind, hoje=None):
    """O rendimento de x (uma oportunidade ou um investimento: indexador, taxa, isento, vencimento) como o de um CDB,
    na unidade da família (equivalente no app.js): {"grupo", "valor"}; pos: % do CDI, pre: % ao ano, ipca: IPCA + %.
    Isento de IR (LCI, LCA, poupança): a taxa que um CDB precisaria ter para render o mesmo depois do IR do prazo até o
    vencimento (sem vencimento, 15%). Fora das famílias (ações, bens…), None."""
    grupo = GRUPO_IDX.get(x.get("indexador"))
    if not grupo:
        return None
    hoje = hoje or date.today()
    bruta = taxa_anual(x, ind)
    if x.get("isento"):
        venc = parse_data(x.get("vencimento"))
        bruta = bruta / (1 - aliquota("reg", (venc - hoje).days if venc else 9999))
    cdi, ipca = num(ind.get("cdi")) / 100, num(ind.get("ipca")) / 100
    if grupo == "pos":
        valor = bruta / cdi * 100 if cdi > 0 else 0.0
    elif grupo == "pre":
        valor = bruta * 100
    else:
        valor = ((1 + bruta) / (1 + ipca) - 1) * 100
    return {"grupo": grupo, "valor": round(valor, 2)}


def alvo_de(grupo, ajustes):
    """O que a pessoa quer para a família (Avisar quando passar de); None: não escolheu."""
    v = (ajustes or {}).get(ALVO_GRUPO.get(grupo, ""))
    return float(v) if isinstance(v, (int, float)) and not isinstance(v, bool) else None


def passa_alvo(x, ajustes, ind, hoje=None, investimentos=None):
    """A oportunidade vale o aviso (passaAlvo no app.js)? "alvo": chega ao alvo da família; sem alvo, "meus": rende mais
    que o melhor dos seus investimentos da mesma família; "": não. Um alvo escolhido vale sobre os seus investimentos."""
    eq = equivalente(x, ind, hoje)
    if not eq:
        return ""
    alvo = alvo_de(eq["grupo"], ajustes)
    if alvo is not None:
        return "alvo" if eq["valor"] >= alvo - 1e-9 else ""
    m = comparar_meus(x, investimentos, ind, hoje)
    return "meus" if m and eq["valor"] > m["melhor"]["valor"] + 1e-9 else ""


def anual_do_grupo(grupo, v, ind):
    """A taxa anual (decimal) de um valor na unidade da família: pos, % do CDI; pre, % ao ano; ipca, IPCA + %."""
    cdi, ipca = num(ind.get("cdi")) / 100, num(ind.get("ipca")) / 100
    return v / 100 * cdi if grupo == "pos" else v / 100 if grupo == "pre" else (1 + ipca) * (1 + v / 100) - 1


def rende_um_ano(grupo, v, valor, ind):
    """Quanto valor rende em 1 ano, já sem o IR (o de um CDB de 1 ano, 17,5%), a v na unidade da família
    (rendeUmAno no app.js). Com o equivalente em CDB, vale também para LCI e LCA (que não pagam IR)."""
    return round(num(valor) * anual_do_grupo(grupo, v, ind) * (1 - aliquota("reg", 365)), 2)


def comparar_meus(x, investimentos, ind, hoje=None):
    """A oportunidade perto dos seus investimentos da mesma família (os seus, não os de terceiros; compararMeus no
    app.js): {"n": quantos da família, "abaixo": quantos rendem menos que ela, "melhor": {"nome", "valor"}} ou None."""
    eq = equivalente(x, ind, hoje)
    if not eq:
        return None
    meus = []
    for i in investimentos or []:
        if i.get("titular") == "terceiros" or num(i.get("valor")) <= 0:
            continue
        e = equivalente({**i, "isento": IR_TIPOS.get(i.get("tipo"), "reg") == "isento"}, ind, hoje)
        if e and e["grupo"] == eq["grupo"]:
            meus.append((e["valor"], i.get("nome") or ""))
    if not meus:
        return None
    melhor = max(meus, key=lambda m: m[0])
    return {"n": len(meus), "abaixo": sum(1 for v, _ in meus if v < eq["valor"] - 1e-9), "melhor": {"nome": melhor[1], "valor": melhor[0]}}


# ---------------------------------------------------------------- cor do app (Mais › Configurações › Aparência)

# As cores do app, as mesmas do app.js (CORES_APP) e dos outros apps: o nome, a cor cheia (os fundos) e a da letra (os textos e
# os ícones, no tema claro e no PDF); o azul é o padrão do GerencIA.
CORES_APP = [
    ("Vermelho", "#FF5A4F", "#C42A1F"), ("Coral", "#FF8A65", "#B23909"), ("Laranja", "#FFA23E", "#A34A07"), ("Ouro", "#F2C14E", "#8A6100"),
    ("Verde", "#8BD45F", "#3F7A17"), ("Menta", "#4ED3A6", "#0E7A57"), ("Turquesa", "#3CCBDA", "#0B7285"), ("Azul", "#62B5FF", "#0B67A8"),
    ("Índigo", "#8F9BFF", "#3D4BC2"), ("Lilás", "#B99BFF", "#6D3FD6"), ("Rosa", "#FF77A9", "#BE185D"), ("Grafite", "#B5B9C2", "#4E5560"),
]
COR_PADRAO = "#62B5FF"
# o azul de antes da paleta única da família vira o de agora
CORES_ANTIGAS = {"#56AEFF": "#62B5FF"}


def _neutra(h):
    c = [int(h[i:i + 2], 16) for i in (1, 3, 5)]
    return max(c) - min(c) < 40


# A Cor do dia passa por elas em ordem, uma por dia, sem as neutras (Grafite).
CORES_DIA = [c for c in CORES_APP if not _neutra(c[1])]


def numero_do_dia(hoje):
    """Dias desde 01/01/1970 (no app.js: Math.floor(Date.UTC(ano, mês, dia) / 86400000), com a data local)."""
    return (hoje - date(1970, 1, 1)).days


def cor_do_dia(hoje=None):
    return CORES_DIA[numero_do_dia(hoje or date.today()) % len(CORES_DIA)][1]


def cor_app(ajustes, hoje=None):
    """A cor que vale: a do dia (ligada por padrão; só um False desliga) ou a escolhida, sem nada além de #rrggbb."""
    ajustes = ajustes or {}
    if ajustes.get("cor_dia") is not False:
        return cor_do_dia(hoje)
    c = re.sub(r"[^#0-9A-Fa-f]", "", str(ajustes.get("cor") or ""))[:7]
    return CORES_ANTIGAS.get(c.upper(), c) if re.fullmatch(r"#[0-9A-Fa-f]{6}", c) else COR_PADRAO


def cor_letra(cor):
    """A cor da letra de uma cor do app; a de antes, fora da paleta, usa a da mais próxima (no app.js, letraDaCor)."""
    def rgb(h):
        return [int(h[i:i + 2], 16) for i in (1, 3, 5)]
    c = rgb(cor)
    return min(CORES_APP, key=lambda x: sum((a - b) ** 2 for a, b in zip(rgb(x[1]), c)))[2]


def cores(ajustes):
    """As duas cores que valem, para os relatórios."""
    c = cor_app(ajustes)
    return {"cor": c, "cor_letra": cor_letra(c)}


def fmt_num(x, casas=2):
    """«1.234,50». 1.192.0: a metade sobe, como na tela (44,5 vira 45; o formato do Python ia para o par, 44)."""
    try:
        x = Decimal(str(x)).quantize(Decimal(1).scaleb(-casas), ROUND_HALF_UP)
    except InvalidOperation:  # sem número (nan, inf) ou grande demais
        pass
    s = f"{x:,.{casas}f}"
    return s.replace(",", "X").replace(".", ",").replace("X", ".")


def fmt_pct(x):
    s = fmt_num(x, 2)
    if "," in s:
        s = s.rstrip("0").rstrip(",")
    return s


def fmt_brl(x, casas=2):
    """«R$ 1.234,50». 1.192.0: o negativo com o sinal na frente, «−R$ 5,00», e o que arredonda para zero sem ele, como o brl
    da tela (antes, «R$ -5,00»)."""
    t = fmt_num(x, casas)
    return ("−" if t.startswith("-") and t.strip("-0,.") else "") + "R$ " + t.lstrip("-")


def rotulo_taxa(inv):
    t = num(inv.get("taxa"))
    k = inv.get("indexador")
    if k == "cdi_pct":
        return f"{fmt_pct(t)}% do CDI"
    if k == "cdi_mais":
        return f"CDI + {fmt_pct(t)}% a.a."
    if k == "pre":
        return f"{fmt_pct(t)}% a.a. pré"
    if k == "ipca_mais":
        return f"IPCA + {fmt_pct(t)}% a.a."
    if k == "selic_mais":
        return "Selic" if t == 0 else f"Selic + {fmt_pct(t)}% a.a."
    if k == "poupanca":
        return "Poupança"
    if k == "estimado":
        return f"≈ {fmt_pct(t)}% a.a. estimado"
    if k == "deprecia":  # bens: a taxa da categoria (negativa: valoriza)
        return f"perde {fmt_pct(t)}% a.a." if t > 0 else f"valoriza {fmt_pct(-t)}% a.a." if t < 0 else "mantém o valor"
    return "Sem rendimento"


def dono(inv):
    if inv.get("titular") == "terceiros":
        return (inv.get("terceiro") or "").strip() or "Terceiros"
    return "Meu"


def totais(data, hoje=None):
    ind = data.get("indices", {})
    corrigir = corrige_valores(data)
    total = meu = terc = mes = 0.0
    pessoas = {}
    for inv in data.get("investimentos", []):
        v = valor_hoje(inv, ind, corrigir, hoje)
        r = taxa_anual(inv, ind)
        total += v
        mes += rende_mes(v, r)
        if inv.get("titular") == "terceiros":
            terc += v
            p = dono(inv)
            pessoas[p] = pessoas.get(p, 0) + v
        else:
            meu += v
    return {
        "total": round(total, 2),
        "meu": round(meu, 2),
        "terceiros": round(terc, 2),
        "rende_mes": round(mes, 2),
        "pessoas": {k: round(v, 2) for k, v in pessoas.items()},
        "quantidade": len(data.get("investimentos", [])),
    }


def patrimonio(data, hoje=None, bens_casa=0.0):
    """1.78.0: o patrimônio como a tela mostra (o placar do Agora, igual ao app.js): só o seu, os investimentos (sem os do
    tipo Bens) mais os bens (os do InventarIA, já com o valor de hoje, em bens_casa, e os seus do tipo Bens); o rende
    por mês é só dos investimentos; o dinheiro de outras pessoas fica fora."""
    ind = data.get("indices", {})
    corrigir = corrige_valores(data)
    investido = mes = bens_meus = terc = 0.0
    for inv in data.get("investimentos", []):
        v = valor_hoje(inv, ind, corrigir, hoje)
        if inv.get("titular") == "terceiros":
            terc += v
        elif inv.get("tipo") == "bens":
            bens_meus += v
        else:
            investido += v
            mes += rende_mes(v, taxa_anual(inv, ind))
    bens_t = bens_meus + max(0.0, float(bens_casa or 0))
    return {"patrimonio": round(investido + bens_t, 2), "investido": round(investido, 2), "bens": round(bens_t, 2),
            "bens_da_casa": round(max(0.0, float(bens_casa or 0)), 2), "de_outras_pessoas": round(terc, 2), "rende_mes": round(mes, 2)}


# ---------------------------------------------------------------- caixa (recebimentos e despesas)

CATEGORIAS_PADRAO = [
    ("c-moradia", "Moradia", "despesa", "#62B5FF"),
    ("c-mercado", "Mercado", "despesa", "#4ED3A6"),
    ("c-restaurantes", "Restaurantes", "despesa", "#FFA23E"),
    ("c-transporte", "Transporte", "despesa", "#B99BFF"),
    ("c-contas", "Contas da casa", "despesa", "#F2C14E"),
    ("c-saude", "Saúde", "despesa", "#FF77A9"),
    ("c-educacao", "Educação", "despesa", "#FF8A65"),
    ("c-lazer", "Lazer", "despesa", "#3CCBDA"),
    ("c-assinaturas", "Assinaturas", "despesa", "#FF5A4F"),
    ("c-compras", "Compras", "despesa", "#B5B9C2"),
    ("c-pets", "Pets", "despesa", "#8BD45F"),
    ("c-impostos", "Impostos e taxas", "despesa", "#FFA23E"),
    ("c-outros-gastos", "Outros gastos", "despesa", "#B5B9C2"),
    ("c-investimentos", "Investimentos", "despesa", "#8F9BFF"),
    ("c-salario", "Salário", "receita", "#4ED3A6"),
    ("c-freelance", "Freelance", "receita", "#62B5FF"),
    ("c-rendimentos", "Rendimentos", "receita", "#B99BFF"),
    ("c-vendas", "Vendas", "receita", "#FFA23E"),
    ("c-reembolso", "Reembolso", "receita", "#F2C14E"),
    ("c-outros-receb", "Outros recebimentos", "receita", "#B5B9C2"),
]


def categorias_padrao():
    return [{"id": i, "nome": n, "tipo": t, "cor": c} for i, n, t, c in CATEGORIAS_PADRAO]


# 1.157.0 (o dono: "descontos na fonte deve valer somente para categoria Salário, ele deve ser fixa (ou seja, não posso
# eliminar ou alterar o nome da salário)"): a categoria Salário sempre existe, com esse nome; só a cor muda
SALARIO = "c-salario"


def salario_fixo(cats):
    """Põe o Salário de volta (antes do primeiro recebimento) ou o nome e o tipo dele; mexe na lista e a devolve."""
    sal = next((c for c in cats if isinstance(c, dict) and c.get("id") == SALARIO), None)
    if sal is None:
        padrao = next(c for c in categorias_padrao() if c["id"] == SALARIO)
        k = next((n for n, c in enumerate(cats) if isinstance(c, dict) and c.get("tipo") == "receita"), len(cats))
        cats.insert(k, padrao)
    else:
        sal.update(nome="Salário", tipo="receita")
    return cats


def _data_mes(a, m, dia):
    """Data do dia `dia` no mês (a, m), com m podendo passar de 12; dia limitado ao fim do mês."""
    a += (m - 1) // 12
    m = (m - 1) % 12 + 1
    ult = (date(a + (m == 12), m % 12 + 1, 1) - date(a, m, 1)).days
    return date(a, m, max(1, min(int(dia or 1), ult)))


# 1.165.0 (o dono: «a conta que vence num feriado vai para o próximo dia útil, junto com a regra do fim de semana»): os
# feriados nacionais. A lista vem da BrasilAPI (o brasilapi.py guarda por ano em /data e põe em FERIADOS); o ano que não
# veio é calculado aqui: as datas fixas e, pela Páscoa, o Carnaval, a Sexta-feira Santa e o Corpus Christi. O app nunca
# depende da internet para isso. A mesma conta do feriadosCalculados do app.js.
FERIADOS_FIXOS = (("01-01", "Confraternização mundial"), ("04-21", "Tiradentes"), ("05-01", "Dia do trabalho"),
                  ("09-07", "Independência do Brasil"), ("10-12", "Nossa Senhora Aparecida"), ("11-02", "Finados"),
                  ("11-15", "Proclamação da República"), ("11-20", "Dia da consciência negra"), ("12-25", "Natal"))
FERIADOS_PASCOA = ((-48, "Carnaval"), (-47, "Carnaval"), (-2, "Sexta-feira Santa"), (0, "Páscoa"), (60, "Corpus Christi"))
FERIADOS = {}  # {ano: {AAAA-MM-DD: nome}}: os da BrasilAPI
_FER_CALC = {}


def pascoa(a):
    """O domingo de Páscoa do ano (o cálculo de Meeus, o gregoriano)."""
    g = a % 19
    b, c = divmod(a, 100)
    h = (19 * g + b - b // 4 - (b - (b + 8) // 25 + 1) // 3 + 15) % 30
    i, k = divmod(c, 4)
    l = (32 + 2 * (b % 4) + 2 * i - h - k) % 7
    m = (g + 11 * h + 22 * l) // 451
    mes, dia = divmod(h + l - 7 * m + 114, 31)
    return date(a, mes, dia + 1)


def feriados_calculados(a):
    """{AAAA-MM-DD: nome} dos feriados nacionais do ano, sem internet (o Dia da consciência negra a partir de 2024)."""
    if a not in _FER_CALC:
        p = pascoa(a)
        out = {(p + timedelta(days=x)).isoformat(): n for x, n in FERIADOS_PASCOA}
        out.update({f"{a}-{md}": n for md, n in FERIADOS_FIXOS if md != "11-20" or a >= 2024})  # Tiradentes na Páscoa
        _FER_CALC[a] = dict(sorted(out.items()))
    return _FER_CALC[a]


def feriados_do_ano(a):
    return FERIADOS.get(a) or feriados_calculados(a)


def feriado(d):
    """O nome do feriado nacional no dia (date ou AAAA-MM-DD); "" se não é feriado."""
    s = d.isoformat() if isinstance(d, date) else str(d or "")[:10]
    return feriados_do_ano(int(s[:4])).get(s, "") if re.fullmatch(r"\d{4}-\d{2}-\d{2}", s) else ""


def dia_util(d):
    return d.weekday() < 5 and not feriado(d)


# 1.152.0 (o dono, com o print do Todo dia 10 do salário: "precisamos de opção para indicar que se a data cai em final de
# semana ele deve jogar para a próxima segunda"): o fixo guarda o fds, «seg» ou «sex»; sem ele, o dia fica onde cai.
# 1.165.0: o feriado também: «seg» é o dia útil seguinte e «sex», o dia útil anterior. A mesma conta do dataFixo do app.js.
FDS = ("seg", "sex")
FDS_TXT = {"seg": "no fim de semana ou feriado, no dia útil seguinte", "sex": "no fim de semana ou feriado, no dia útil anterior"}


def ajusta_fds(d, fds):
    """O dia num sábado, domingo ou feriado vai para o dia útil seguinte («seg») ou para o anterior («sex»)."""
    if fds not in FDS:
        return d
    passo = timedelta(days=1 if fds == "seg" else -1)
    while not dia_util(d):
        d += passo
    return d


def _so_fds(d, fds):
    """A regra de antes da 1.165.0 (só o sábado e o domingo), para achar os meses lançados por ela."""
    wd = d.weekday()
    if wd < 5 or fds not in FDS:
        return d
    return d + timedelta(days=7 - wd) if fds == "seg" else d - timedelta(days=wd - 4)


def realinhar_feriados(data, desde):
    """1.165.0: os meses já lançados de um fixo com o fds, a partir de `desde` (AAAA-MM), ainda não pagos nem pulados e no
    dia que a regra só do fim de semana dava, que caem num feriado, vão para o dia útil (como o realinhar). Quantos mudaram."""
    fixos = {r.get("id"): r for r in data.get("recorrencias", []) if isinstance(r, dict) and fds_de(r)}
    n = 0
    for l in data.get("lancamentos", []) if fixos else []:
        r, ym = fixos.get(l.get("recorrencia")), str(l.get("competencia") or "")
        if not r or not re.fullmatch(r"\d{4}-\d{2}", ym) or ym < desde or l.get("pago") or l.get("pulado"):
            continue
        velho, novo = _so_fds(_data_mes(int(ym[:4]), int(ym[5:7]), r.get("dia")), r["fds"]).isoformat(), data_fixo_ym(r, ym).isoformat()
        if novo != velho and str(l.get("data") or "")[:10] == velho:
            l["data"] = novo
            n += 1
    return n


def data_fixo(r, a, m):
    """O dia em que o fixo `r` cai no mês (a, m): o dia dele, no fim do mês se o mês é mais curto, e o fim de semana."""
    return ajusta_fds(_data_mes(a, m, r.get("dia")), r.get("fds"))


def data_fixo_ym(r, ym):
    return data_fixo(r, int(ym[:4]), int(ym[5:7]))


def fds_de(r):
    return r.get("fds") if r.get("fds") in FDS else ""


def realinhar(data, antes, r, desde):
    """Depois de mudar o dia ou o fim de semana de um fixo: os meses dele já lançados, a partir de `desde` (AAAA-MM), ainda
    não pagos nem pulados e no dia que a regra de antes dava, passam para o dia da regra nova (o salário do mês seguinte
    que as horas lançam, a conta de luz). Quantos mudaram. O realinharFixo do app.js."""
    n = 0
    for l in data.get("lancamentos", []):
        ym = str(l.get("competencia") or "")
        if (l.get("recorrencia") != r.get("id") or not re.fullmatch(r"\d{4}-\d{2}", ym) or ym < desde or l.get("pago")
                or l.get("pulado") or str(l.get("data") or "")[:10] != data_fixo_ym(antes, ym).isoformat()):
            continue
        novo = data_fixo_ym(r, ym).isoformat()
        if novo != l.get("data"):
            l["data"] = novo
            n += 1
    return n


class Contas(dict):
    """O mapa_contas, com a primeira parcela de cada compra parcelada no cartão ({grupo: (a data, o número, o dia da compra)}),
    para o data_caixa. O primeirasParcelas do app.js."""
    parcelas = {}


def _num_parcela(l):
    m = re.match(r"(\d+)/\d+$", str(l.get("parcela") or ""))
    return int(m[1]) if m else None


def _primeiras_parcelas(data):
    out = {}
    for l in data.get("lancamentos", []):
        g = l.get("grupo") if l.get("cartao") else None
        k, d = (_num_parcela(l), parse_data(l.get("data"))) if g else (None, None)
        if k and d:
            era = out.get(g)
            # o dia da compra é o maior do grupo: a parcela de fevereiro de uma compra do dia 30 fica no 28
            dia = max(d.day, era[2]) if era else d.day
            out[g] = (d, k, dia) if not era or k < era[1] else (era[0], era[1], dia)
    return out


def mapa_contas(data):
    """Contas de cada banco, por id. Cada conta é de uma pessoa e pode ter cartão de crédito."""
    contas = Contas()
    contas.parcelas = _primeiras_parcelas(data)
    for b in data.get("bancos", []):
        for c in b.get("contas") or []:
            if isinstance(c, dict) and c.get("id"):
                contas[c["id"]] = dict(c, banco=b.get("id"), banco_nome=b.get("nome", ""))
    return contas


def conta_do_invest(inv, bancos, usuario=""):
    """A conta de um investimento: a escolhida; nos de antes, num banco com várias pessoas, a do terceiro dono dele, senão
    a de quem usa o app (ou a primeira). Igual ao contaDoInvest do app.js."""
    b = next((x for x in bancos or [] if isinstance(x, dict) and x.get("id") == inv.get("banco")), None)
    cs = [c for c in (b or {}).get("contas") or [] if isinstance(c, dict) and c.get("id")]
    if inv.get("conta") and any(c["id"] == inv["conta"] for c in cs):
        return inv["conta"]
    if len(cs) <= 1:
        return cs[0]["id"] if cs else ""
    quem = _sem_acento(inv.get("terceiro") if inv.get("titular") == "terceiros" else (usuario or "").split(" ")[0])
    return next((c for c in cs if quem and _sem_acento(c.get("pessoa")) == quem), cs[0])["id"]


def banco_e_pessoa(inv, bancos, usuario=""):
    """(o banco, de quem é a conta) de um investimento; a pessoa só quando o banco tem conta de mais de uma ("" senão)."""
    b = next((x for x in bancos or [] if isinstance(x, dict) and x.get("id") == inv.get("banco")), None)
    if not b:
        return "", ""
    cs = [c for c in b.get("contas") or [] if isinstance(c, dict) and c.get("id")]
    k = next((c for c in cs if c["id"] == conta_do_invest(inv, bancos, usuario)), None) if len(cs) > 1 else None
    return b.get("nome", ""), (k or {}).get("pessoa") or ""


def banco_do_invest(inv, bancos, usuario=""):
    """O banco de um investimento no card: com a pessoa da conta quando o banco tem mais de uma (Banco Azul · Ana).
    Igual ao bancoDoInvest do app.js."""
    b, p = banco_e_pessoa(inv, bancos, usuario)
    return b + (f" · {p}" if p else "")


def nome_conta(c):
    if not c:
        return ""
    return c.get("banco_nome", "") + (f" · {c['pessoa']}" if c.get("pessoa") else "")


def data_vinculo(l, data):
    """Despesa ligada a um recebimento fixo (plano de saúde descontado do salário): o dia em que o recebimento
    daquele mês entra (o lançado, se já foi lançado; senão o dia do fixo). Igual ao dataVinculo do app.js."""
    r = next((x for x in data.get("recorrencias", []) if x.get("id") == l.get("vinculo")), None)
    ym = str(l.get("competencia") or l.get("data") or "")[:7]
    if not r or not re.fullmatch(r"\d{4}-\d{2}", ym):
        return None
    m = next((x for x in data.get("lancamentos", []) if x.get("recorrencia") == r.get("id") and x.get("competencia") == ym), None)
    if m and not m.get("pulado"):
        return parse_data(m.get("data"))
    return data_fixo_ym(r, ym) if ativa_em(r, ym) else None


def _fecha_vence(c):
    return int(num(c.get("fechamento")) or 1), int(num(c.get("vencimento")) or 10)


def _vencimento(c, d, passou):
    """O vencimento da fatura de uma compra do dia `d`: a que fecha no mês dela ou, se o fechamento já passou, a seguinte."""
    fech, venc = _fecha_vence(c)
    return _data_mes(d.year, d.month + (1 if passou else 0) + (1 if venc <= fech else 0), venc)


def _fechou(c, d):
    # 1.192.0: num mês mais curto que o dia do fechamento (fecha 31, compra em 30/11), o último dia do mês é o do fechamento
    return d.day >= min(_fecha_vence(c)[0], calendar.monthrange(d.year, d.month)[1])


def fatura_de(c, d, l=None, primeira=None):
    """O vencimento da fatura que pega a compra do dia `d` no cartão da conta `c`: do dia do fechamento em diante, a seguinte.
    1.192.0: as parcelas de uma compra caem uma em cada fatura, e quem diz se é a do mês ou a seguinte é a primeira (o
    Contas.parcelas): o dia 30 vira 28 em fevereiro, e o fechamento do dia 31 vira 30 em novembro. A parcela que mudou de dia
    à mão segue a data dela. O faturaDe do app.js."""
    k = _num_parcela(l) if primeira else None
    if k:
        d0, k0, dia = primeira
        if _data_mes(d0.year, d0.month + k - k0, dia) == d:
            return _vencimento(c, d, _fechou(c, d0) if d0.day == dia else dia >= _fecha_vence(c)[0])
    return _vencimento(c, d, _fechou(c, d))


def dia_na_fatura(c, dc, hoje):
    """O último dia, até hoje, que cai na fatura do cartão `c` que vence em `dc` (o diaNaFatura do app.js)."""
    for de in (min(dc, hoje), dc):
        for n in range(75):
            if fatura_de(c, de - timedelta(days=n)) == dc:
                return de - timedelta(days=n)
    return dc


def data_caixa(l, contas, data=None):
    """Dia em que o dinheiro sai ou entra: no cartão, o vencimento da fatura que pega a compra (na paga, o da fatura em que foi
    paga); uma despesa ligada a um recebimento fixo, o dia em que ele entra (precisa dos dados em `data`)."""
    if data is not None and l.get("vinculo") and l.get("tipo") != "receita":
        dv = data_vinculo(l, data)
        if dv:
            return dv
    d = parse_data(l.get("data"))
    if not l.get("cartao"):
        return d
    paga = parse_data(l.get("fatura")) if l.get("pago") else None
    if paga:
        return paga
    c = contas.get(l.get("conta"))
    if not d or not c or not c.get("cartao"):
        return d
    return fatura_de(c, d, l, getattr(contas, "parcelas", {}).get(l.get("grupo")))


def dia_pago(l, dc):
    """1.192.0: o dia em que um lançamento pago mexeu no saldo: o do caixa (`dc`) ou, pago antes do vencimento, o em que foi
    pago (pago_em). O mês, as categorias e a fatura seguem a data do caixa. O diaPago do app.js."""
    p = parse_data(l.get("pago_em"))
    return min(dc, p) if dc and p else dc


def estorno(l):
    """Um recebimento no cartão: a compra devolvida, que desconta da fatura e não entra na conta. No que entrou e saiu do mês, é
    uma saída a menos (1.192.0). O ehEstorno do app.js."""
    return l.get("tipo") == "receita" and bool(l.get("cartao"))


def sem_negativo(ent, sai):
    """(entrou, saiu): a saída que o estorno deixou negativa (ele maior que as compras) conta como entrada."""
    return (ent - sai, 0.0) if sai < 0 else (ent, sai)


# 1.192.0: mudar o Fecha dia do cartão não mexe no que já foi pago. A compra paga guarda a fatura em que ficou (fatura, o
# vencimento dela), e o que é pago antes de vencer guarda o dia (pago_em), para sair do saldo já. O salvar do server.py compara
# com o que estava gravado: só o que passou a pago, ou o pago que mudou de data, de conta ou de cartão, ganha a fatura de agora.
# Se ele chega com outra fatura que não a gravada, é a de antes voltando (o Desfazer), e vale ela.
def _chave_pago(l):
    return str(l.get("data") or "")[:10], l.get("conta") or "", bool(l.get("cartao"))


def pagos_de(data):
    """{id: (a data, a conta e o cartão; a fatura)} do que está pago."""
    return {l["id"]: (_chave_pago(l), l.get("fatura") or "") for l in data.get("lancamentos", [])
            if l.get("pago") and isinstance(l.get("id"), str)}


def faturas_antigas(data):
    """As compras pagas antes da 1.192.0 não diziam a fatura: ganham a da conta de então (sem olhar o fim do mês nem as
    parcelas), e nenhuma muda de mês."""
    contas = mapa_contas(data)
    for l in data.get("lancamentos", []):
        if l.get("pago") and l.get("cartao") and not l.get("fatura") and not l.get("pulado"):
            c, d = contas.get(l.get("conta")), parse_data(l.get("data"))
            if d and c and c.get("cartao"):
                l["fatura"] = _vencimento(c, d, d.day >= _fecha_vence(c)[0]).isoformat()


def carimbar_pagos(data, antes, hoje=None):
    """Ao gravar: a fatura e o pago_em do que mudou desde `antes` (o pagos_de do que estava gravado). O carimbarPagos do app.js."""
    hoje, contas = hoje or date.today(), mapa_contas(data)
    for l in data.get("lancamentos", []):
        if not l.get("pago") or l.get("pulado"):
            l.pop("fatura", None)
            l.pop("pago_em", None)
            continue
        era = antes.get(l.get("id")) if isinstance(l.get("id"), str) else None
        if era and era[0] == _chave_pago(l):
            if era[1] and not l.get("fatura"):  # a página aberta antes da atualização grava sem ela
                l["fatura"] = era[1]
            continue
        if not l.get("fatura") or (era and l["fatura"] == era[1]):
            l.pop("fatura", None)
            if l.get("cartao") and (contas.get(l.get("conta")) or {}).get("cartao") and parse_data(l.get("data")):
                l["fatura"] = data_caixa(l, contas, data).isoformat()
        dc = data_caixa(l, contas, data)
        if dc and dc > hoje and not l.get("pago_em"):
            l["pago_em"] = hoje.isoformat()


def _r2(v):
    """Arredonda como o app (Math.round)."""
    return math.floor(v * 100 + 0.5) / 100 if v >= 0 else -math.floor(-v * 100 + 0.5) / 100


def descontos_de(l):
    """Descontos na fonte de um recebimento (impostos, plano...): saídas no mesmo dia, ligadas ao bruto."""
    if l.get("tipo") != "receita" or l.get("desconto") or not isinstance(l.get("descontos"), list):
        return []
    partes = {p.get("id"): num(p.get("valor")) for p in (l.get("partes") or []) if isinstance(p, dict)}
    out = []
    for x in l["descontos"]:
        if not isinstance(x, dict):
            continue
        if x.get("modo") == "pct":
            base = partes.get(x.get("base"), num(l.get("valor"))) if x.get("base") else num(l.get("valor"))
            v = _r2(base * num(x.get("valor")) / 100)
        else:
            v = _r2(num(x.get("valor")))
        if v > 0:
            out.append({"tipo": "despesa", "descricao": x.get("descricao") or "Desconto", "valor": v,
                        "categoria": x.get("categoria", ""), "conta": l.get("conta", ""), "cartao": False,
                        "data": l.get("data"), "pago": bool(l.get("pago")), "pago_em": l.get("pago_em"), "desconto": True,
                        "pai": l.get("descricao", "")})
    return out


# 1.192.0 (o dono: "todos esses casos deve ter uma opção 'Outros' para que a pessoa tenha a libverdade total de indicar a
# cada quantos dias ela quer fazer/ quantas horas, etc..."): o Outro do Repetir é o fixo de tantos em tantos meses, guardado
# com freq "meses" e o cada (24 = a cada 2 anos). O todo mês (sem freq) e o todo ano (anual) continuam como eram. O mesmo
# formato vale no /api/integracao/nova (o CronologIA).
REPETE = ("nao", "mensal", "anual", "meses")
OUTRO_ATE = {"dias": 365, "meses": 120}  # a faixa do número do Outro: de 1 a tanto


def numero_outro(un, n):
    """O número do Outro (un: dias ou meses), inteiro e na faixa; fora dela, um ValueError que diz qual é."""
    n = 0 if isinstance(n, (bool, str)) else num(n)
    if not 1 <= n <= OUTRO_ATE[un] or n != int(n):
        raise ValueError(f"De 1 a {OUTRO_ATE[un]} {un}.")
    return int(n)


def cada_meses(n):
    """todo mês, todo ano, a cada 3 meses, a cada 2 anos. O cadaTxt do app.js."""
    if n in (1, 12):
        return "todo ano" if n == 12 else "todo mês"
    return f"a cada {n // 12} anos" if n % 12 == 0 else f"a cada {n} meses"


def por_tempo(t):
    """Depois de um valor, «por mês» no lugar de «todo mês»: 6 usos por ano, 6 usos a cada 6 meses. O porTempo do app.js."""
    return re.sub("^todo ", "por ", t)


def meses_fixo(r):
    """De quantos em quantos meses o fixo acontece: 1 (todo mês), 12 (todo ano) ou o cada do Outro. O mesesFixo do app.js."""
    if r.get("freq") == "anual":
        return 12
    try:
        return numero_outro("meses", r.get("cada")) if r.get("freq") == "meses" else 1
    except ValueError:
        return 1


def repeticao(repete, cada=None):
    """O que o fixo guarda do Repetir: {} (mensal), {"freq": "anual"} ou {"freq": "meses", "cada": N}. De 1 em 1 e de 12 em 12
    meses são o todo mês e o todo ano de sempre; fora da faixa, um ValueError que diz qual é."""
    n = numero_outro("meses", cada) if repete == "meses" else 12 if repete == "anual" else 1
    return {} if n == 1 else {"freq": "anual"} if n == 12 else {"freq": "meses", "cada": n}


def quando_fixo(r):
    """Quando o fixo acontece: todo dia 10; todo ano, dia 10/03; a cada 3 meses, dia 10; a cada 2 anos, dia 10/03."""
    n, dia = meses_fixo(r), r.get("dia")
    if n == 1:
        return f"todo dia {dia}"
    return f"{cada_meses(n)}, dia {dia}" + (f"/{str(r.get('inicio') or '')[5:7]}" if n % 12 == 0 else "")


def ativa_em(r, ym):
    """A recorrência acontece na competência `ym`? Todo mês; no mês do início, todo ano; ou de tantos em tantos meses,
    contados do início."""
    ini = str(r.get("inicio") or "9999-99")
    if ini > ym or (r.get("fim") and str(r["fim"]) < ym):
        return False
    n = meses_fixo(r)
    if n == 1:
        return True
    try:
        return ((int(ym[:4]) - int(ini[:4])) * 12 + int(ym[5:7]) - int(ini[5:7])) % n == 0
    except ValueError:  # um início estragado não acontece em mês nenhum
        return False


def ainda_vale(r, ym):
    """O fixo ainda acontece depois do mês `ym`? Olha 12 meses à frente, ou uma volta inteira do de 2 anos. O aindaVale do app.js."""
    return any(ativa_em(r, _ym_mais(ym, k)) for k in range(1, max(12, meses_fixo(r)) + 1))


def ocorrencias_mes(data, ym):
    """Lançamentos reais mais as ocorrências das recorrências (gastos fixos) da competência `ym`."""
    reais = [l for l in data.get("lancamentos", []) if str(l.get("data") or "")[:7] == ym]
    feitos = {(l.get("recorrencia"), l.get("competencia")) for l in data.get("lancamentos", []) if l.get("recorrencia")}
    a, m = int(ym[:4]), int(ym[5:7])
    out = list(reais)
    for r in data.get("recorrencias", []):
        if not ativa_em(r, ym) or (r.get("id"), ym) in feitos:
            continue
        o = dict(r)
        o.update({"data": data_fixo(r, a, m).isoformat(), "pago": False, "recorrencia": r.get("id"), "competencia": ym})
        out.append(o)
    vivos = [l for l in out if not l.get("pulado")]
    return vivos + [d for l in vivos for d in descontos_de(l)]


# 1.150.0 (o dono: "meu salario é do mes, então novembro eu recebo dia 10 de dezembro, mas a fatura do dia 03 de dezembro
# ainda cai na competencia de novembro, então entende que para o financeiro, o fluxo de caixa etc. ainda é meu salário de
# novembro que vai pagar essa divida do dia 03. Como podemos resolver isto?"): o mês do caixa pode fechar num dia fixo ou no
# dia em que o salário entra. Com o dia 10, «novembro» vai de 11/11 a 10/12: a fatura de 3/12 e o salário de 10/12 entram
# nele. O mês tem o nome de onde fica a maior parte dele: fechando até o dia 15, o mês em que começa; depois, o em que
# termina. Sem escolha, o mês fecha no último dia, como sempre. As mesmas contas do fimComp e do compYm do app.js.
FECHA_MODOS = ("ultimo", "dia", "salario")
FECHA_DIA_PADRAO = 10


def fecha_cfg(data):
    """(o modo, o dia, o fixo do salário) do mês do caixa; sem o fixo do salário, o último dia."""
    a = data.get("ajustes") or {}
    modo = a.get("mes_fecha") if a.get("mes_fecha") in FECHA_MODOS else "ultimo"
    if modo == "dia":
        d = a.get("mes_dia")
        return ("dia", int(d) if isinstance(d, int) and not isinstance(d, bool) and 1 <= d <= 28 else FECHA_DIA_PADRAO, None)
    if modo == "salario":
        r = next((x for x in data.get("recorrencias", []) if isinstance(x, dict) and x.get("id") == a.get("mes_fixo")
                  and x.get("tipo") == "receita"), None)
        if r:
            return ("salario", max(1, min(31, int(num(r.get("dia"), 1)))), r)
    return ("ultimo", 31, None)


def _ym_de(ym):
    return int(ym[:4]), int(ym[5:7])


def fim_comp(data, ym, cfg=None):
    """O último dia do mês `ym` do caixa (com o dia em que fecha)."""
    modo, dia, r = cfg or fecha_cfg(data)
    a, m = _ym_de(ym)
    if modo == "ultimo":
        return _data_mes(a, m, 31)
    k = _ym_mais(ym, 1) if dia <= 15 else ym
    if modo == "salario":
        x = next((l for l in data.get("lancamentos", []) if l.get("recorrencia") == r.get("id") and l.get("competencia") == k
                  and not l.get("pulado")), None)
        dt = parse_data(x.get("data")) if x else None
        if dt:
            return dt
        return data_fixo_ym(r, k)  # 1.152.0: o salário no fim de semana vai para a segunda (ou a sexta)
    return _data_mes(*_ym_de(k), dia)


def ini_comp(data, ym, cfg=None):
    """O primeiro dia do mês `ym` do caixa: o dia seguinte ao fim do anterior."""
    return fim_comp(data, _ym_mais(ym, -1), cfg) + timedelta(days=1)


def comp_ym(data, dt, cfg=None):
    """O mês do caixa (AAAA-MM) de uma data."""
    cfg = cfg or fecha_cfg(data)
    ym = dt.isoformat()[:7]
    if cfg[0] == "ultimo":
        return ym
    for k in (_ym_mais(ym, -1), ym):
        if dt <= fim_comp(data, k, cfg):
            return k
    return _ym_mais(ym, 1)


def ocorrencias_periodo(data, ini, fim):
    """As ocorrências (ocorrencias_mes) com a data (a da compra ou do fixo) entre ini e fim, os dois inclusive."""
    # 1.152.0: o mês antes e o depois também, porque o fim de semana pode levar um fixo para o mês vizinho (o dia 31 num
    # sábado, na segunda depois); os lançamentos de cada mês só aparecem no mês deles, então nada se repete
    out, ym, ate = [], _ym_mais(ini.isoformat()[:7], -1), _ym_mais(fim.isoformat()[:7], 1)
    while ym <= ate:
        for l in ocorrencias_mes(data, ym):
            dt = parse_data(l.get("data"))
            if dt and ini <= dt <= fim:
                out.append(l)
        ym = _ym_mais(ym, 1)
    return out


def ocorrencias_da_data(data, ym):
    """As ocorrências com a data dentro do mês `ym` (AAAA-MM), também o fixo que o dia útil trouxe do mês vizinho. O ocorrencias_mes
    vai pela competência. O ocorrenciasDaData do app.js."""
    a, m = _ym_de(ym)
    return ocorrencias_periodo(data, date(a, m, 1), _data_mes(a, m, 31))


# 1.98.0 (o dono, às ideias com a IA: "pode seguir no lote 2"): o que o app aprende com o uso, sem a IA.
_MES_DESC_RE = re.compile(r"\b(?:de |do |da )?(?:janeiro|fevereiro|marco|abril|maio|junho|julho|agosto|setembro|outubro|novembro|dezembro)\b")
APRENDE_ULTIMOS, APRENDE_MIN, APRENDE_PARTE = 12, 3, 0.8


def chave_descricao(texto):
    """A descrição sem o que muda de um mês para outro: os acentos, o mês, os números (a parcela 3/10, o ano) e a pontuação.
    A mesma conta do chaveDescricao do app.js."""
    t = "".join(c for c in unicodedata.normalize("NFD", str(texto or "")) if unicodedata.category(c) != "Mn").lower().strip()
    return " ".join(re.sub(r"[^a-z ]+", " ", _MES_DESC_RE.sub(" ", t)).split())


def _mais_comum(cats):
    conta = {}
    for i, c in enumerate(cats):
        n, _ = conta.get(c, (0, 0))
        conta[c] = (n + 1, i)
    c = max(conta, key=lambda k: conta[k])  # a mais usada; no empate, a usada por último
    return c, conta[c][0]


def categoria_aprendida(data, tipo, descricao):
    """A categoria que a casa costuma dar a um lançamento com esta descrição ("" sem costume): a mais usada nos 12 últimos
    com a mesma chave; sem nenhum, a dos que começam pela mesma palavra (4 letras ou mais), se pelo menos 3 e 80% deles
    concordam. Os Outros (o padrão de quem não escolheu) e os ajustes não ensinam nada. Igual ao categoriaAprendida do app.js."""
    k = chave_descricao(descricao)
    if not k:
        return ""
    padrao = "c-outros-receb" if tipo == "receita" else "c-outros-gastos"
    cats = {c.get("id") for c in data.get("categorias", []) if c.get("tipo", "despesa") == tipo}
    usados = [(chave_descricao(l.get("descricao")), l.get("categoria")) for l in data.get("lancamentos", [])
              if l.get("tipo", "despesa") == tipo and not l.get("ajuste") and l.get("categoria") in cats and l.get("categoria") != padrao]
    iguais = [c for ch, c in usados if ch == k][-APRENDE_ULTIMOS:]
    if iguais:
        return _mais_comum(iguais)[0]
    p = k.split()[0]
    if len(p) < 4:
        return ""
    parecidos = [c for ch, c in usados if ch.split()[:1] == [p]][-APRENDE_ULTIMOS:]
    if len(parecidos) >= APRENDE_MIN:
        c, n = _mais_comum(parecidos)
        if n / len(parecidos) >= APRENDE_PARTE:
            return c
    return ""


def _conta_no_gasto(l):
    # 1.192.0: sem os descontos na fonte (o INSS e o imposto do salário): já saem no fim_do_mes, e não são gasto do dia a dia
    return not (l.get("tipo") == "receita" or l.get("ajuste") or l.get("aporte") or l.get("vinculo") or l.get("pulado") or l.get("desconto"))


def _gasto(l):
    """O que o lançamento soma nos gastos da previsão: o estorno da compra devolvida desconta (1.192.0)."""
    if estorno(l) and not l.get("pulado"):
        return -num(l.get("valor"))
    return num(l.get("valor")) if _conta_no_gasto(l) else 0.0


def conta_no_mes(l, ym, ate_dia=31):
    """O gasto entra no mês contra mês (comparar_meses, O que mais subiu): uma despesa com a data da compra no mês ym, até o
    dia ate_dia, sem os ajustes de saldo, os aportes, o que sai com um recebimento (vinculo) e os pulados. O contaNoMes do app.js."""
    dt = str(l.get("data") or "")[:10]
    if dt[:7] != ym or not dt[8:10].isdigit() or int(dt[8:10]) > ate_dia:
        return False
    return not (l.get("tipo") == "receita" or l.get("ajuste") or l.get("aporte") or l.get("vinculo") or l.get("pulado"))


def gastos_categorias(data, ym, ate_dia=31):
    """1.166.0: {id da categoria ("" sem): total} dos gastos do mês até um dia (o conta_no_mes). O gastosCategorias do app.js."""
    out = {}
    for l in ocorrencias_da_data(data, ym):
        if conta_no_mes(l, ym, ate_dia):
            k = l.get("categoria") or ""
            out[k] = out.get(k, 0.0) + num(l.get("valor"))
    return out


LIMITE_PERTO = 0.9  # 1.201.0: a partir de 90% do Limite por mês, o Agora avisa


def limite_cat(c):
    """1.201.0 (GE-R01): o Limite por mês de uma categoria de gasto, em reais (0: sem). O limiteCat do app.js."""
    v = c.get("limite")
    ok = c.get("tipo", "despesa") != "receita" and isinstance(v, (int, float)) and not isinstance(v, bool) and 0 < v <= 1e10
    return _r2(v) if ok else 0


def gastos_comp(data, ym):
    """{id da categoria ("" sem): total} dos gastos do mês do caixa `ym`, pela data da compra: o Gastos por categoria do Caixa ›
    Categorias (o lancamentosCompetencia e o porCategoria do app.js), com os fixos que faltam lançar e sem os ajustes de saldo."""
    cfg, out = fecha_cfg(data), {}
    for l in ocorrencias_periodo(data, ini_comp(data, ym, cfg), fim_comp(data, ym, cfg)):
        if l.get("tipo") == "despesa" and not l.get("ajuste"):
            k = l.get("categoria") or ""
            out[k] = out.get(k, 0.0) + num(l.get("valor"))
    return out


def limites_do_mes(data, hoje=None):
    """1.201.0 (GE-R01): as categorias com limite, da que está mais perto dele (ou mais acima) para a mais longe: [{"id", "nome",
    "gasto", "limite", "perto"}], com o gasto do mês do caixa de hoje; perto: chegou a 90%. O limitesDoMes do app.js."""
    cats = [c for c in data.get("categorias") or [] if isinstance(c, dict) and limite_cat(c)]
    if not cats:
        return []
    g = gastos_comp(data, comp_ym(data, hoje or date.today()))
    out = [{"id": c.get("id"), "nome": str(c.get("nome") or ""), "gasto": _r2(g.get(c.get("id"), 0.0)), "limite": limite_cat(c)} for c in cats]
    for x in out:
        x["perto"] = x["gasto"] >= x["limite"] * LIMITE_PERTO
    return sorted(out, key=lambda x: (-x["gasto"] / x["limite"], x["nome"]))


def limite_como(x):
    """«passou do limite», «chegou ao limite» ou «perto do limite», de um item do limites_do_mes. O avisosLimite do app.js."""
    return ("passou do" if x["gasto"] > x["limite"] else "chegou ao" if x["gasto"] == x["limite"] else "perto do") + " limite"


def ate_mesmo_dia(data, hoje=None):
    """1.199.0: o total dos gastos do mês até hoje contra o do mês passado até o mesmo dia, pela conta do O que mais subiu (o
    gastos_categorias): {"dia", "mes", "antes", "atual", "anterior", "dif"}; dif em reais inteiros, como a frase mostra (menos que
    um real é o mesmo). None sem gasto no mês passado até esse dia. O ateMesmoDia do app.js."""
    hoje = hoje or date.today()
    mes, antes = hoje.isoformat()[:7], _data_mes(hoje.year, hoje.month - 1, 1).isoformat()[:7]
    anterior = _r2(sum(gastos_categorias(data, antes, hoje.day).values()))
    if anterior <= 0:
        return None
    atual = _r2(sum(gastos_categorias(data, mes, hoje.day).values()))
    return {"dia": hoje.day, "mes": mes, "antes": antes, "atual": atual, "anterior": anterior,
            "dif": int(math.copysign(math.floor(abs(atual - anterior) + 0.5), atual - anterior))}


def previsao_mes(data, hoje=None):
    """Quanto a casa deve gastar no mês: o que já saiu até hoje, o que já está marcado até o fim do mês (fixos, parcelas e
    contas lançadas) e o dia a dia que ainda deve vir (a média por dia dos gastos soltos, sem fixos nem parcelas, dos últimos
    3 meses com gasto, vezes os dias que faltam). Sem os ajustes, os aportes, os descontos na fonte, o pagamento de fatura e os
    pulados. 1.150.0: o mês é o do caixa (fecha no dia escolhido em O mês fecha; sem escolha, o mês do calendário)."""
    hoje = hoje or date.today()
    cfg = fecha_cfg(data)
    ym = comp_ym(data, hoje, cfg)
    ini, fim = ini_comp(data, ym, cfg), fim_comp(data, ym, cfg)
    dias_mes = (fim - ini).days + 1
    ate, marcado = 0.0, 0.0
    for l in ocorrencias_periodo(data, ini, fim):
        v = _gasto(l)
        if v and parse_data(l.get("data")) <= hoje:
            ate += v
        else:
            marcado += v
    totais, por_dia = [], []
    for k in (1, 2, 3):
        y = _ym_mais(ym, -k)
        i, f = ini_comp(data, y, cfg), fim_comp(data, y, cfg)
        tot = solto = 0.0
        for l in ocorrencias_periodo(data, i, f):
            v = _gasto(l)
            tot += v
            if not l.get("recorrencia") and not l.get("grupo"):
                solto += v
        if tot > 0:
            totais.append(tot)
            por_dia.append(max(0.0, solto) / ((f - i).days + 1))
    dia_a_dia = (sum(por_dia) / len(por_dia)) * max(0, (fim - hoje).days) if por_dia else 0.0
    return {"mes": ym, "inicio": ini.isoformat(), "fim": fim.isoformat(), "dia": (hoje - ini).days + 1, "dias_mes": dias_mes,
            "ate_hoje": _r2(ate), "marcado": _r2(marcado), "dia_a_dia": _r2(dia_a_dia),
            "por_dia": _r2(sum(por_dia) / len(por_dia)) if por_dia else 0.0, "previsto": _r2(ate + marcado + dia_a_dia),
            "meses_base": len(totais), "media": _r2(sum(totais) / len(totais)) if totais else 0.0}


def fim_do_mes(data, hoje=None):
    """1.149.0 (o dono: "Criar um card bonito com a previsão para o final do mês, se sobrar dinheiro uma cor, se faltar outra"):
    o que entra no mês (o que já entrou e o que falta receber) menos o que sai (o que já saiu, o que falta pagar e os
    descontos na fonte), pela data do caixa, e menos o dia a dia que ainda deve vir (o do previsao_mes). Positivo, sobra;
    negativo, falta. A mesma conta do fimDoMes do app.js (o cartão do Agora). 1.150.0: o mês do caixa (fecha_cfg)."""
    hoje = hoje or date.today()
    cfg = fecha_cfg(data)
    ym = comp_ym(data, hoje, cfg)
    ini, fim = ini_comp(data, ym, cfg), fim_comp(data, ym, cfg)
    cartoes = mapa_contas(data)
    r = {"entrou": 0.0, "a_receber": 0.0, "saiu": 0.0, "a_pagar": 0.0}
    for l in _vistos(data, ini, fim):
        if l.get("ajuste"):
            continue
        dc = data_caixa(l, cartoes, data)
        if not dc or not ini <= dc <= fim:
            continue
        v, pago = num(l.get("valor")), bool(l.get("pago"))
        if estorno(l):
            r["saiu" if pago else "a_pagar"] -= v
        elif l.get("tipo") == "receita":
            r["entrou" if pago else "a_receber"] += v
        else:  # os descontos na fonte já vêm do ocorrencias_mes, como saídas
            r["saiu" if pago else "a_pagar"] += v
    r["entrou"], r["saiu"] = sem_negativo(r["entrou"], r["saiu"])
    r["a_receber"], r["a_pagar"] = sem_negativo(r["a_receber"], r["a_pagar"])
    dia = previsao_mes(data, hoje)["dia_a_dia"]
    entra, sai = r["entrou"] + r["a_receber"], r["saiu"] + r["a_pagar"]
    out = {k: _r2(x) for k, x in r.items()}
    out.update(mes=ym, inicio=ini.isoformat(), fim=fim.isoformat(), dia=(hoje - ini).days + 1, dias_mes=(fim - ini).days + 1,
               entra=_r2(entra), sai=_r2(sai), dia_a_dia=dia, resultado=_r2(entra - sai - dia))
    return out


def _vistos(data, ini, fim):
    """As ocorrências que podem cair no caixa entre ini e fim: as dos meses de ini até fim e as dos dois meses antes (o
    cartão empurra a saída para frente)."""
    out, ym, ate = [], _ym_mais(ini.isoformat()[:7], -2), _ym_mais(fim.isoformat()[:7], 1)  # 1.152.0: e o mês depois (o fds)
    while ym <= ate:
        out += ocorrencias_mes(data, ym)
        ym = _ym_mais(ym, 1)
    return out


def caixa(data, hoje=None):
    """Saldo em caixa (os pagos até hoje, pelo dia_pago) e o movimento do mês atual. Ajustes só entram no saldo. 1.150.0:
    o mês do caixa (fecha_cfg). O atrasado é o dos avisos da tela (avisosCaixa): as contas não pagas que venceram, dos
    dois meses do caixa antes deste para cá, sem as despesas vinculadas a um recebimento e sem os descontos na fonte
    (os dois saem junto com o recebimento)."""
    hoje = hoje or date.today()
    hi = hoje.isoformat()
    cfg = fecha_cfg(data)
    ym = comp_ym(data, hoje, cfg)
    ini, fim = ini_comp(data, ym, cfg), fim_comp(data, ym, cfg)
    ini_atraso = ini_comp(data, _ym_mais(ym, -2), cfg)
    cartoes = mapa_contas(data)
    r = {"saldo": 0.0, "entrou_mes": 0.0, "saiu_mes": 0.0, "a_receber_mes": 0.0, "a_pagar_mes": 0.0, "atrasado": 0.0}
    for l in data.get("lancamentos", []):
        if l.get("pulado"):
            continue
        dc = data_caixa(l, cartoes, data)
        if l.get("pago") and dc and dia_pago(l, dc).isoformat() <= hi:
            r["saldo"] += num(l.get("valor")) * (1 if l.get("tipo") == "receita" else -1)
            r["saldo"] -= sum(d["valor"] for d in descontos_de(l))
    # movimento do mês: competências deste mês e dos dois anteriores (o cartão empurra a saída para frente)
    for l in _vistos(data, ini_atraso, fim):
        if l.get("ajuste"):
            continue
        dc = data_caixa(l, cartoes, data)
        if not dc:
            continue
        v = num(l.get("valor")) * (-1 if estorno(l) else 1)
        rec = l.get("tipo") == "receita" and not estorno(l)
        pago = bool(l.get("pago"))
        if not pago and not rec and not l.get("vinculo") and not l.get("desconto") and ini_atraso <= dc < hoje:
            r["atrasado"] += v
        if not ini <= dc <= fim:
            continue
        if rec:
            r["entrou_mes" if pago else "a_receber_mes"] += v
        else:
            r["saiu_mes" if pago else "a_pagar_mes"] += v
    r["entrou_mes"], r["saiu_mes"] = sem_negativo(r["entrou_mes"], r["saiu_mes"])
    r["a_receber_mes"], r["a_pagar_mes"] = sem_negativo(r["a_receber_mes"], r["a_pagar_mes"])
    r["atrasado"] = max(0.0, r["atrasado"])
    out = {k: round(x, 2) for k, x in r.items()}
    out.update(mes=ym, inicio=ini.isoformat(), fim=fim.isoformat())
    return out


# ---------------------------------------------------------------- benefícios (Mais › Benefícios)

def mais_meses(d, n):
    """A mesma data n meses depois; o dia vai até o último do mês (31/01 + 1 mês = 28/02)."""
    m = d.month - 1 + n
    a, m = d.year + m // 12, m % 12 + 1
    return date(a, m, min(d.day, calendar.monthrange(a, m)[1]))


def renovacao(renova, cada=None):
    """O que o benefício guarda do Renova: {"renova": "mes" | "ano" | "nunca"} ou, no Outro (1.192.0), {"renova": "dias" |
    "meses", "cada": N}. De 1 em 1 e de 12 em 12 meses são o mes e o ano; fora da faixa, um ValueError que diz qual é."""
    if renova not in OUTRO_ATE:
        return {"renova": renova if renova in ("mes", "ano") else "nunca"}
    n = numero_outro(renova, cada)
    return {"renova": {1: "mes", 12: "ano"}[n]} if renova == "meses" and n in (1, 12) else {"renova": renova, "cada": n}


def passo_beneficio(b):
    """De quanto em quanto tempo o benefício renova: ("meses", 1), ("dias", 15)… ou None, no que não renova."""
    r = b.get("renova")
    if r in ("mes", "ano"):
        return "meses", 1 if r == "mes" else 12
    try:
        return (r, numero_outro(r, b.get("cada"))) if r in OUTRO_ATE else None
    except ValueError:
        return None


def renova_txt(b):
    """todo mês, todo ano, a cada 6 meses, a cada 15 dias; vazio no que não renova. O renovaTxt do app.js."""
    un, n = passo_beneficio(b) or ("", 0)
    return cada_meses(n) if un == "meses" else "todo dia" if n == 1 else f"a cada {n} dias" if n else ""


def ciclo_beneficio(b, hoje=None):
    """O período de agora de um benefício (cicloBeneficio no app.js): começa em "desde" e renova todo mês, todo ano, de
    tantos em tantos dias ou meses, ou nunca. {"inicio", "fim" (a próxima renovação, ou None), "usado" (os usos do período), "restante" (contagem e
    saldo; vantagem: None), "ate" (o último dia para usar o que sobrou: antes de renovar ou da validade), "vencido"}."""
    hoje = hoje or date.today()
    ancora = parse_data(b.get("desde")) or hoje
    un, passo = passo_beneficio(b) or ("", 0)
    if un == "dias":
        inicio = ancora + timedelta(days=max(0, (hoje - ancora).days // passo) * passo)
        fim = inicio + timedelta(days=passo)
    elif passo:
        k = 0
        while mais_meses(ancora, (k + 1) * passo) <= hoje:
            k += 1
        inicio, fim = mais_meses(ancora, k * passo), mais_meses(ancora, (k + 1) * passo)
    else:
        inicio, fim = ancora, None
    usado = 0.0
    for u in b.get("usos") or []:
        d = parse_data((u or {}).get("data")) if isinstance(u, dict) else None
        if d and d >= inicio and (fim is None or d < fim):
            usado += num(u.get("qtd"))
    validade = parse_data(b.get("validade"))
    ates = [x for x in (fim - timedelta(days=1) if fim else None, validade) if x]
    ate = min(ates) if ates else None
    conta = b.get("tipo") in ("contagem", "saldo")
    return {"inicio": inicio.isoformat(), "fim": fim.isoformat() if fim else None, "usado": round(usado, 2),
            "restante": round(max(0.0, num(b.get("total")) - usado), 2) if conta else None,
            "ate": ate.isoformat() if ate else None, "vencido": bool(validade and validade < hoje)}


def milhas_de(b, hoje=None):
    """Milhas (1.63.0; milhasDe no app.js): o saldo de hoje (o do print ou digitado em "saldo_em", menos os resgates
    depois dele), o próximo lote que vence, o próximo nível ({nivel, pede, tem, falta, pct, ja, unidade}) e as trocas
    da tabela que já dão (da) e a primeira que ainda não dá (falta)."""
    hoje = hoje or date.today()
    desde = parse_data(b.get("saldo_em"))
    resgatado = 0.0
    for u in b.get("usos") or []:
        d = parse_data(u.get("data")) if isinstance(u, dict) else None
        if d and (desde is None or d >= desde):
            resgatado += num(u.get("qtd"))
    saldo = max(0, round(num(b.get("saldo")) - resgatado))
    lotes = []
    for v in b.get("vencem") or []:
        d = parse_data(v.get("data")) if isinstance(v, dict) else None
        q = round(num(v.get("qtd"))) if isinstance(v, dict) else 0
        if d and q > 0 and d >= hoje:
            lotes.append({"qtd": q, "data": d.isoformat()})
    lotes.sort(key=lambda x: x["data"])
    p = b.get("proximo") if isinstance(b.get("proximo"), dict) else {}
    pede, tem = round(num(p.get("pede"))), round(num(p.get("tem")))
    proximo = None
    if p.get("nivel") and pede > 0:
        proximo = {"nivel": str(p["nivel"]), "pede": pede, "tem": tem, "falta": max(0, pede - tem),
                   "pct": math.floor(min(100.0, max(0.0, tem) / pede * 100) * 10 + 0.5) / 10, "ja": tem >= pede,
                   "unidade": "trechos" if p.get("unidade") == "trechos" else "milhas"}
    trocas = sorted(({"nome": str(r["nome"]), "milhas": round(num(r.get("milhas"))), "trecho": str(r.get("trecho") or "")}
                     for r in b.get("resgates") or [] if isinstance(r, dict) and r.get("nome") and num(r.get("milhas")) > 0),
                    key=lambda r: r["milhas"])
    return {"saldo": saldo, "vence": lotes[0] if lotes else None, "proximo": proximo,
            "da": [r for r in trocas if r["milhas"] <= saldo], "falta": next((r for r in trocas if r["milhas"] > saldo), None)}


def metas_milhas(data, hoje=None):
    """O próximo nível de cada programa de milhas (metasMilhas no app.js) vira uma oportunidade nos Benefícios."""
    out = []
    for b in data.get("beneficios") or []:
        if isinstance(b, dict) and b.get("tipo") == "milhas" and b.get("id"):
            p = milhas_de(b, hoje)["proximo"]
            if p:
                out.append({"id": "milhas:" + b["id"], "origem": str(b.get("origem") or ""), "tipo": "milhas", "valor": p["pede"],
                            "ganha": p["nivel"], "nivel": True, "milhas": b["id"]})
    return out


def _ym_mais(ym, n):
    a, m = int(ym[:4]), int(ym[5:7]) - 1 + n
    return f"{a + m // 12:04d}-{m % 12 + 1:02d}"


def investido_na_conta(c, banco_id, data, hoje=None):
    """Quanto a pessoa da conta tem investido no banco (investidoNaConta no app.js): os investimentos ligados à conta;
    os de antes, sem a conta, pelos de um terceiro com o nome dela, senão os seus."""
    invs = data.get("investimentos") or []
    terc = {_sem_acento(i.get("terceiro")) for i in invs if i.get("titular") == "terceiros"}
    p = _sem_acento(c.get("pessoa"))
    de_terc = bool(p) and p in terc
    banco = next((b for b in data.get("bancos") or [] if b.get("id") == banco_id), {}) or {}
    do_banco = {k.get("id") for k in banco.get("contas") or [] if isinstance(k, dict)}
    ind, corrigir = data.get("indices", {}), corrige_valores(data)
    soma = 0.0
    for i in invs:
        if i.get("banco") != banco_id:
            continue
        if i.get("conta") and i["conta"] in do_banco:
            ok = i["conta"] == c.get("id")
        elif de_terc:
            ok = i.get("titular") == "terceiros" and _sem_acento(i.get("terceiro")) == p
        else:
            ok = i.get("titular") != "terceiros"
        if ok:
            soma += valor_hoje(i, ind, corrigir, hoje)
    return soma


def gasto_cartao(data, conta_id, hoje=None, meses=3):
    """O gasto médio por mês no cartão de crédito da conta (gastoCartao no app.js); sem o cartão, None."""
    c = mapa_contas(data).get(conta_id)
    if not c or not c.get("cartao"):
        return None
    return gasto_conta(data, conta_id, ["credito"], hoje, meses)


CARTOES_META = ("debito", "credito")


def cartoes_da_conta(c):
    """Os cartões que a conta tem: o débito (sem o «debito: false») e o crédito (com o cartão)."""
    if not c:
        return []
    return [x for x in CARTOES_META if (bool(c.get("cartao")) if x == "credito" else c.get("debito") is not False)]


def lista_cartoes(m):
    """A lista dos cartões de uma oportunidade (listaCartoes no app.js): a de gasto de antes da 1.135.0, sem a lista, o crédito;
    a lista vazia (1.137.0) é o Nenhum."""
    q = m.get("cartoes")
    return q if isinstance(q, list) else ["credito"] if m.get("tipo") == "gasto" else []


def cartoes_meta(m, c):
    """Os cartões de uma oportunidade, só os que a conta tem (cartoesMeta no app.js)."""
    q = lista_cartoes(m)
    tem = cartoes_da_conta(c)
    return [x for x in CARTOES_META if x in q and x in tem]


def no_cartoes(q):
    """«no débito», «no crédito», «no débito e no crédito» ou, sem cartão (1.137.0), «na conta» (noCartoes no app.js)."""
    q = ["credito"] if q is None else q
    if not q:
        return "na conta"
    return "no débito e no crédito" if "debito" in q and "credito" in q else "no débito" if "debito" in q else "no crédito"


def nome_cartoes(q):
    """1.137.0: os cartões de uma oportunidade de investido (nomeCartoes no app.js)."""
    q = q or []
    return "" if not q else "cartões de débito e crédito" if len(q) > 1 else "cartão de débito" if q[0] == "debito" else "cartão de crédito"


def _fora_do_debito(l):
    return bool(l.get("ajuste") or l.get("aporte") or l.get("recorrencia") or l.get("vinculo") or l.get("desconto")
                or l.get("pagamento_fatura") is True or _PAG_FATURA.search(_sem_acento(l.get("descricao"))))


def gasto_conta(data, conta_id, cartoes, hoje=None, meses=3):
    """1.135.0 (o dono: "pq nao necessariamente gastando em cartão só que da oportunidade, pode ter gastos em débito por
    exemplo"): o gasto médio por mês nos cartões escolhidos da conta (gastoNaConta no app.js), nos `meses` meses antes deste
    pela data do caixa. Crédito: as compras no cartão (pelo vencimento da fatura), sem o pagamento da própria fatura; um
    estorno desconta. Débito: as despesas da conta fora do cartão, sem os fixos, os aportes, os ajustes, os descontos e o
    pagamento da fatura. Só os meses com algum gasto entram na média; sem nenhum, None. Os meses são os do caixa (com O mês
    fecha no dia 10, «outubro» vai de 11/10 a 10/11), como na tela."""
    hoje = hoje or date.today()
    contas = mapa_contas(data)
    cred, deb = "credito" in cartoes, "debito" in cartoes
    cfg = fecha_cfg(data)
    ym = comp_ym(data, hoje, cfg)
    ini, fim = ini_comp(data, _ym_mais(ym, -meses), cfg), fim_comp(data, _ym_mais(ym, -1), cfg)
    por_mes = {}
    for l in _vistos(data, ini, fim):  # a compra de um mês cai na fatura até dois meses depois
        if l.get("conta") != conta_id:
            continue
        if l.get("cartao"):
            if not cred or e_pagamento_fatura(l, True):
                continue
            sinal = -1 if l.get("tipo") == "receita" else 1
        else:
            if not deb or l.get("tipo") == "receita" or _fora_do_debito(l):
                continue
            sinal = 1
        dc = data_caixa(l, contas, data)
        if dc and ini <= dc <= fim:
            m = comp_ym(data, dc, cfg)
            por_mes[m] = por_mes.get(m, 0.0) + sinal * num(l.get("valor"))
    return round(sum(por_mes.values()) / len(por_mes), 2) if por_mes else None


def mensal_recorrencia(r):
    """Quanto um fixo custa por mês (o anual dividido por 12; o de 3 em 3 meses, por 3)."""
    return num(r.get("valor")) / meses_fixo(r)


def metas_conta(data):
    """O próximo nível de cada conta (Editar banco: Próximo nível e Pede investido) vira uma oportunidade de investir."""
    out = []
    for b in data.get("bancos") or []:
        for c in b.get("contas") or []:
            if isinstance(c, dict) and c.get("id") and c.get("meta_nivel") and num(c.get("meta_valor")) > 0:
                out.append({"id": "nivel:" + c["id"], "origem": "conta:" + c["id"], "tipo": "investido", "valor": num(c["meta_valor"]),
                            "ganha": str(c["meta_nivel"]), "nivel": True})
    return out


def periodo_meta(periodo, cada=None):
    """O que a oportunidade guarda do Período: {"periodo": "mes" | "ano"} ou, no Outro (1.192.0), {"periodo": "meses", "cada": N}."""
    r = repeticao({"ano": "anual"}.get(periodo, periodo), cada)
    return {"periodo": "meses", "cada": r["cada"]} if "cada" in r else {"periodo": "ano" if r else "mes"}


def meses_meta(m):
    """De quantos meses é o valor de um gasto ou de um plano: 1 (por mês), 12 (por ano) ou o cada do Outro."""
    return meses_fixo({"freq": {"ano": "anual"}.get(m.get("periodo"), m.get("periodo")), "cada": m.get("cada")})


def progresso_meta(m, data, hoje=None):
    """Quanto falta para uma oportunidade (progressoMeta no app.js). investido: o que a conta tem no banco; gasto: o gasto
    médio por mês no cartão (o valor por ano, ou a cada 3 meses, vira por mês); plano: quanto o plano custa a mais por mês que o fixo de
    agora. {"tem", "pede", "falta", "pct", "ja" (já dá), "sem" (sem como saber: "origem", "cartao", "faturas")}."""
    tipo, o = m.get("tipo"), str(m.get("origem") or "")
    pede = num(m.get("valor"))
    if tipo in ("gasto", "plano"):
        pede /= meses_meta(m)
    out = {"tem": None, "pede": _r2(pede), "falta": _r2(pede), "pct": 0.0, "ja": False, "sem": ""}
    if tipo in ("investido", "gasto"):
        conta = mapa_contas(data).get(o[6:]) if o.startswith("conta:") else None
        if not conta:
            out["sem"] = "origem"
            return out
        if tipo == "investido":
            tem = investido_na_conta(conta, conta.get("banco"), data, hoje)
        else:
            # 1.137.0 (o dono: "quais cartões deve ter a opção nenhum, selecionada por padrão"; "Todo gasto da conta")
            q, todos = cartoes_meta(m, conta), not lista_cartoes(m)
            if not todos and not q:
                out["sem"] = "cartao"
                return out
            tem = gasto_conta(data, conta["id"], list(CARTOES_META) if todos else q, hoje)
            if tem is None:
                out["sem"] = "faturas"
                return out
        out.update(tem=_r2(tem), falta=_r2(max(0.0, pede - tem)), pct=math.floor(min(100.0, max(0.0, tem) / pede * 100) * 10 + 0.5) / 10 if pede > 0 else 0.0, ja=tem >= pede)
        return out
    if tipo == "milhas":  # o próximo nível de um programa de milhas (metas_milhas): as qualificáveis que a pessoa tem
        b = next((x for x in data.get("beneficios") or [] if isinstance(x, dict) and x.get("id") == m.get("milhas")), None)
        p = milhas_de(b, hoje)["proximo"] if b else None
        if not p:
            out["sem"] = "origem"
            return out
        out.update(tem=p["tem"], pede=p["pede"], falta=p["falta"], pct=p["pct"], ja=p["ja"])
        return out
    if tipo == "plano":
        r = next((x for x in data.get("recorrencias") or [] if x.get("id") == o[5:]), None) if o.startswith("fixo:") else None
        if not r:
            out["sem"] = "origem"
            return out
        tem = mensal_recorrencia(r)
        out.update(tem=_r2(tem), falta=_r2(max(0.0, pede - tem)), ja=pede <= tem)
        return out
    out["sem"] = "origem"
    return out


def origem_beneficio(b, data, hoje=None):
    """De onde vem o benefício (origemBeneficio no app.js): {"tipo": "fixo" | "conta" | "", "nome", "ativa"}. Um fixo
    que não acontece mais (ainda_vale), ou uma conta que saiu de Bancos, não está mais ativa."""
    hoje = hoje or date.today()
    o = str(b.get("origem") or "")
    if o.startswith("fixo:"):
        r = next((x for x in data.get("recorrencias") or [] if x.get("id") == o[5:]), None)
        if not r:
            return {"tipo": "fixo", "nome": "Fixo apagado", "ativa": False}
        return {"tipo": "fixo", "nome": r.get("descricao") or "Fixo", "ativa": ainda_vale(r, hoje.isoformat()[:7])}
    if o.startswith("conta:"):
        for bc in data.get("bancos") or []:
            for c in bc.get("contas") or []:
                if c.get("id") == o[6:]:
                    nome = bc.get("nome") or "Banco"
                    nome += f" · {c['pessoa']}" if c.get("pessoa") else ""
                    nome += f" · {c['cartao_nivel']}" if c.get("cartao") and c.get("cartao_nivel") else f" · {c['nivel']}" if c.get("nivel") else ""
                    return {"tipo": "conta", "nome": nome, "ativa": True}
        return {"tipo": "conta", "nome": "Conta apagada", "ativa": False}
    return {"tipo": "", "nome": "", "ativa": True}


# ---------------------------------------------------------------- o pagamento da própria fatura (igual ao app.js)
# O crédito na fatura do cartão que é o pagamento dela (Pagamento online, pagamento recebido, débito automático) não é
# recebimento: a conferência deixa desmarcado, no fim, e o total da fatura (o aviso no Início e no celular) não conta.
_PAG_FATURA = re.compile(r"^(pagamento|pagto|pgto)\b|debito automatico|pagamento (recebido|online|da fatura|de fatura|efetuado)")


def _sem_acento(t):
    return "".join(c for c in unicodedata.normalize("NFD", str(t or "")) if unicodedata.category(c) != "Mn").lower().strip()


def cartao_maioria(lanc):
    """A leitura é de uma fatura de cartão: mais da metade das linhas no cartão."""
    return sum(1 for x in lanc if isinstance(x, dict) and x.get("cartao")) > len(lanc) / 2


def e_pagamento_fatura(x, cartao=False):
    """A IA marcou (pagamento_fatura) ou o nome diz, num recebimento no cartão (ou numa fatura de cartão)."""
    if x.get("pagamento_fatura") is True:
        return True
    return x.get("tipo") == "receita" and (bool(x.get("cartao")) or cartao) and bool(_PAG_FATURA.search(_sem_acento(x.get("descricao"))))


def sem_pagamentos_fatura(lanc):
    """As linhas lidas, sem o pagamento da própria fatura."""
    lanc = [x for x in lanc or [] if isinstance(x, dict)]
    m = cartao_maioria(lanc)
    return [x for x in lanc if not e_pagamento_fatura(x, m)]


# 1.172.0 (o dono: «falei para você fazer a ordem dos cards igual do resolvia que fica direto na aba lá embaixo num botão
# ordem dos cards»): os cartões dos Gráficos, na ordem de sempre (o GRAF_CARTOES do app.js). A Ordem dos cartões guarda nos
# ajustes a ordem (graficos_ordem; vazia, a de sempre) e os escondidos (graficos_ocultos), os mesmos em todo aparelho.
# 1.174.0: o subiu3, o O que mais subiu contra a média de 3 meses, no seu cartão
# 1.185.0: o uso_ia, o Uso da IA (o custo do mês pelo CorrerIA), no fim
GRAF_CARTOES = ("resumo", "renda", "subiu", "subiu3", "sobra", "horas", "cartoes", "fluxo", "saldo", "evolucao", "cotas", "uso_ia")
# 1.177.0 (o dono: «no agora do inventaria e gerencia, colocar ordem dos cards, igual tem no cronologia, resolvia»): os cartões
# do Agora que mudam de ordem (o AGORA_CARTOES do app.js; o placar, o Procurar e o Resumo ficam fixos no alto), guardados em
# agora_ordem e agora_ocultos, com as mesmas funções
AGORA_CARTOES = ("horas", "fim", "caixa", "dicas", "avisos")
# 1.199.0 (o dono: «RELATORIOS DEIXAR TER ORDEM DOS CARTÕES EM TODOS OS APPS»): os cartões de cada aba do Relatório (o
# REL_CARTOES do app.js), na ordem de sempre: os números (o resumo de cada aba), cada gráfico e cada lista. As três abas numa
# lista só, em relatorio_ordem e relatorio_ocultos, com as mesmas funções; o PDF sai igual à tela
REL_CARTOES = {"patrimonio": ("p_resumo", "dinheiro", "bens", "terceiros", "bancos"),
               "graficos": ("g_resumo", "renda", "subiu", "subiu3", "sobra", "horas", "cartoes", "fluxo", "saldo", "evolucao", "imposto", "apontamento"),
               "ob": ("o_resumo", "beneficios", "milhas", "metas", "pos", "pre", "ipca", "promos", "dicas")}
REL_TODOS = tuple(x for aba in REL_CARTOES.values() for x in aba)


def cartoes_graficos(lista, todos=GRAF_CARTOES):
    """Os ids guardados que existem, sem repetir (um desconhecido sai)."""
    return list(dict.fromkeys(x for x in lista if isinstance(x, str) and x in todos)) if isinstance(lista, list) else []


def ordem_graficos(salva, todos=GRAF_CARTOES):
    """A ordem guardada primeiro; um cartão que ela não tem (um novo) vai para o fim (o ordemGraficos do app.js)."""
    fica = cartoes_graficos(salva, todos)
    return fica + [x for x in todos if x not in fica]


def graficos_a_mostrar(ajustes, todos=GRAF_CARTOES):
    """Os cartões dos Gráficos na ordem da casa, sem os escondidos (um novo entra ligado)."""
    aj = ajustes if isinstance(ajustes, dict) else {}
    ocultos = set(cartoes_graficos(aj.get("graficos_ocultos"), todos))
    return [x for x in ordem_graficos(aj.get("graficos_ordem"), todos) if x not in ocultos]


def relatorio_a_mostrar(ajustes, aba):
    """Os cartões de uma aba do Relatório na ordem da casa, sem os escondidos."""
    aj = ajustes if isinstance(ajustes, dict) else {}
    return graficos_a_mostrar({"graficos_ordem": aj.get("relatorio_ordem"), "graficos_ocultos": aj.get("relatorio_ocultos")}, REL_CARTOES[aba])

