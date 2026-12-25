"""1.201.0 (GE-R41 e GE-R03): os avisos no celular do que vence: a conta (Configurações › Opções › Fluxo de caixa) e o investimento
(Configurações › Opções › Investimentos). Uma mensagem por dia de cada assunto, e nada avisa duas vezes: a conta, uma vez antes de
vencer (ou no dia) e outra quando atrasa; o investimento, 7 dias antes e no dia. Aqui ficam os ajustes, o que avisar e o texto;
quem manda, e guarda o que já foi, é o server.py (vence_vez). Só biblioteca padrão do Python."""
import re
from datetime import date, timedelta

import avisos
import calc
import integracao

HORA_RE = re.compile(r"([01]\d|2[0-3]):[0-5]\d")
HORA, DIAS, DIAS_ATE = "09:00", 1, 30
INV_DIAS = 7
AJUSTES = {"conta_aviso": False, "conta_aviso_para": [], "conta_aviso_hora": HORA, "conta_aviso_dias": DIAS, "inv_aviso": False, "inv_aviso_para": []}
# de cada assunto: a chave, quem recebe e o horário (o do investimento é fixo) nos ajustes, a tela que o toque abre, o nome do canal
# no Android (a tag e o grupo separam os dois) e o que o Testar manda quando nada vence
ASSUNTOS = {
    "contas": {"on": "conta_aviso", "para": "conta_aviso_para", "hora": "conta_aviso_hora", "caminho": "/caixa", "canal": "Contas que vencem", "tag": "gerencia-contas",
               "nada": {"title": "💸 Contas a pagar", "message": "Nenhuma conta para avisar agora. Quando uma for vencer, o aviso vem assim."}},
    "investimentos": {"on": "inv_aviso", "para": "inv_aviso_para", "hora": "", "caminho": "/investimentos", "canal": "Investimentos que vencem", "tag": "gerencia-investimentos",
                      "nada": {"title": "🏦 Investimentos que vencem", "message": f"Nenhum investimento vence em {INV_DIAS} dias. Quando um for vencer, o aviso vem assim."}},
}
ANTES, DEPOIS = 1, 2  # o que já foi avisado: antes de vencer; a conta que atrasou ou o investimento no dia
MAX_LINHAS = 5
GUARDA = 120  # por quantos dias depois do vencimento a marca fica (a conta atrasada some da lista com 62)
SEMANA = ("Seg", "Ter", "Qua", "Qui", "Sex", "Sáb", "Dom")


def limpar_ajustes(aj):
    """Os ajustes dos dois avisos como valem (o normalizar do server.py)."""
    for a in ASSUNTOS.values():
        aj[a["on"]] = aj.get(a["on"]) is True
        para = aj.get(a["para"]) if isinstance(aj.get(a["para"]), list) else []
        aj[a["para"]] = list(dict.fromkeys(p for p in para if isinstance(p, str) and avisos.PESSOA_RE.match(p)))[:20]
    h, n = str(aj.get("conta_aviso_hora") or ""), aj.get("conta_aviso_dias")
    aj["conta_aviso_hora"] = h if HORA_RE.fullmatch(h) else HORA
    aj["conta_aviso_dias"] = int(n) if isinstance(n, (int, float)) and not isinstance(n, bool) and 0 <= n <= DIAS_ATE and n == int(n) else DIAS


def na_hora(assunto, aj, agora):
    """Já passou do horário do aviso?"""
    return agora.strftime("%H:%M") >= str(aj.get(ASSUNTOS[assunto]["hora"]) or HORA)


def quando(v, hoje):
    """«Hoje», «Amanhã» ou o dia («Seg, 28/12»)."""
    n = (v - hoje).days
    return "Hoje" if n == 0 else "Amanhã" if n == 1 else f"{SEMANA[v.weekday()]}, {v:%d/%m}"


def _texto(emoji, nome, linhas, total=None, fim=()):
    """O aviso: o título com a conta e uma linha por item (até 5 e «e mais 2»), o total das que vencem e, no fim, as atrasadas."""
    n, p = len(linhas) + len(fim), "• " if len(linhas) + len(fim) > 1 else ""
    ate = lambda xs: [p + x for x in xs[:MAX_LINHAS]] + ([f"e mais {len(xs) - MAX_LINHAS}"] if len(xs) > MAX_LINHAS else [])  # noqa: E731
    return {"title": f"{emoji} {nome[0] if n == 1 else f'{nome[1]}: {n}'}",
            "message": "\n".join(ate(linhas) + ([f"Total: {calc.fmt_brl(total)}"] if len(linhas) > 1 and total is not None else []) + ate(list(fim)))}


def _contas(d, hoje, feitas):
    """As contas que vencem nos próximos tantos dias (0: só hoje) e que ninguém avisou, com todas as atrasadas no fim. Nada novo, nada:
    uma conta atrasada avisa uma vez só e depois vai junto das outras. A lista é a do CronologIA (integracao.listar): sem as pagas."""
    abertas = [c for c in integracao.listar(d, hoje, hoje + timedelta(days=d["ajustes"].get("conta_aviso_dias", DIAS)), hoje)["contas"] if not c["pago"]]
    chave = lambda c: f"{c['id']}|{c['vencimento']}"  # noqa: E731
    vencem = [c for c in abertas if not c["atrasada"] and not feitas.get(chave(c))]
    atrasadas = [c for c in abertas if c["atrasada"]]
    if not vencem and all(feitas.get(chave(c)) == DEPOIS for c in atrasadas):
        return None
    linha = lambda c, antes: f"{antes}: {c['descricao']}, {calc.fmt_brl(c['valor'])}"  # noqa: E731
    dia = lambda c: date.fromisoformat(c["vencimento"])  # noqa: E731
    return (_texto("💸", ("Conta a pagar", "Contas a pagar") if vencem else ("Conta atrasada", "Contas atrasadas"),
                   [linha(c, quando(dia(c), hoje)) for c in vencem], sum(c["valor"] for c in vencem),
                   [linha(c, f"Atrasada desde {dia(c):%d/%m}") for c in atrasadas]),
            {**{chave(c): ANTES for c in vencem}, **{chave(c): DEPOIS for c in atrasadas}})


def _investimentos(d, hoje, feitas):
    """Os investimentos que vencem em até 7 dias (a primeira vez) e os que vencem hoje, com o valor de hoje."""
    linhas, marcas, ind, corrigir = [], {}, d.get("indices") or {}, calc.corrige_valores(d)
    for i in d.get("investimentos") or []:
        v = calc.parse_data(i.get("vencimento"))
        n = (v - hoje).days if v else -1
        k, etapa = f"{i.get('id')}|{v}", ANTES if n else DEPOIS
        if 0 <= n <= INV_DIAS and feitas.get(k, 0) < etapa:
            linhas.append((n, f"{quando(v, hoje)}: {i.get('nome') or 'Investimento'}, {calc.fmt_brl(calc.valor_hoje(i, ind, corrigir, hoje))}"))
            marcas[k] = etapa
    return (_texto("🏦", ("Investimento que vence", "Investimentos que vencem"), [x for _, x in sorted(linhas)]), marcas) if linhas else None


def o_que_avisar(assunto, d, hoje, feitas=None):
    """(o texto, as marcas a guardar) do que é novo, ou None. feitas: {"id|vencimento": ANTES ou DEPOIS}; vazio, tudo o que há (o Testar)."""
    return (_contas if assunto == "contas" else _investimentos)(d, hoje, feitas or {})


def guardar(feitas, hoje):
    """Só as marcas que podem voltar a aparecer."""
    corte = (hoje - timedelta(days=GUARDA)).isoformat()
    return {k: v for k, v in feitas.items() if k.rsplit("|", 1)[-1] >= corte}


def como_esta(aj, assunto):
    """«ligado, às 09:00, 1 dia antes», para o CorrerIA."""
    a = ASSUNTOS[assunto]
    if aj.get(a["on"]) is not True:
        return "desligado"
    n = aj.get("conta_aviso_dias", DIAS)
    antes = f"{INV_DIAS} dias antes e no dia" if assunto != "contas" else "no dia" if not n else f"{n} dia{'' if n == 1 else 's'} antes"
    return f"ligado, às {aj.get(a['hora']) or HORA}, {antes}" + ("" if aj.get(a["para"]) else ". Ninguém recebe: escolha quem na tela, em Configurações › Opções")
