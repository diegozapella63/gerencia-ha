"""BrasilAPI (1.165.0): os feriados nacionais e a lista oficial dos bancos (código, ISPB e nome), guardados em /data.
Só biblioteca padrão. O app nunca depende da internet para isso: sem resposta, os feriados saem da conta do calc.py e os
bancos, da lista pequena daqui (COMUNS).

O dono: «a conta que vence num feriado vai para o próximo dia útil, junto com a regra do fim de semana» e «a lista oficial
dos bancos com o código, para escolher na hora de cadastrar e para reconhecer o banco num extrato ou num PIX».
"""
import http.client
import json
import os
import re
import threading
import unicodedata
import urllib.request
from datetime import date, datetime, timedelta

import calc

BASE = os.environ.get("GERENCIA_BRASILAPI", "https://brasilapi.com.br/api")  # GERENCIA_BRASILAPI: só para testes
BANCOS_DIAS = 30        # a lista dos bancos é buscada de novo uma vez por mês
TENTAR_HORAS = 6        # depois de uma falha, espera este tanto para tentar de novo
MAX_BANCOS = 2000

# Os bancos mais comuns, com o nome como a gente fala: valem sem internet e dão o nome amigável na lista oficial.
COMUNS = (
    ("001", "00000000", "Banco do Brasil"), ("004", "07237373", "Banco do Nordeste"), ("021", "28127603", "Banestes"),
    ("033", "90400888", "Santander"), ("041", "92702067", "Banrisul"), ("070", "00000208", "BRB"),
    ("077", "00416968", "Inter"), ("085", "05463212", "Ailos"), ("102", "02332886", "XP Investimentos"),
    ("104", "00360305", "Caixa"), ("121", "10664513", "Agibank"), ("133", "10398952", "Cresol"),
    ("136", "00315557", "Unicred"), ("197", "16501555", "Stone"), ("208", "30306294", "BTG Pactual"),
    ("212", "92894922", "Banco Original"), ("237", "60746948", "Bradesco"), ("260", "18236120", "Nubank"),
    ("290", "08561701", "PagBank"), ("323", "10573521", "Mercado Pago"), ("336", "31872495", "C6 Bank"),
    ("341", "60701190", "Itaú"), ("348", "33264668", "Banco XP"), ("380", "22896431", "PicPay"),
    ("403", "37880206", "Cora"), ("422", "58160789", "Safra"), ("623", "59285411", "Banco Pan"),
    ("655", "59588111", "Banco BV"), ("748", "01181521", "Sicredi"), ("756", "02038232", "Sicoob"),
)
_AMIGAVEL = {c: n for c, _, n in COMUNS}
def _comuns():
    return [{"codigo": c, "ispb": i, "nome": n, "oficial": "", "comum": True} for c, i, n in COMUNS]


LISTA = _comuns()  # a que vale agora (carregar_bancos e atualizar_bancos trocam)
_trava = threading.Lock()


class Erro(Exception):
    pass


def _get(caminho, timeout=15, base=None):
    req = urllib.request.Request(f"{base or BASE}{caminho}", headers={"Accept": "application/json", "User-Agent": "GerencIA/1.0 (Home Assistant)"})
    try:
        with urllib.request.urlopen(req, timeout=timeout) as r:
            return json.loads(r.read(3_000_000).decode("utf-8", "replace"))
    except (OSError, ValueError, http.client.HTTPException) as e:
        raise Erro(f"A BrasilAPI não respondeu: {e}") from e


def _norm(t):
    t = unicodedata.normalize("NFD", str(t or "")).encode("ascii", "ignore").decode().lower()
    return re.sub(r"\s+", " ", re.sub(r"[^a-z0-9]+", " ", t)).strip()


def _ler(arq):
    try:
        with open(arq, encoding="utf-8") as f:
            d = json.load(f)
        return d if isinstance(d, dict) else {}
    except (OSError, ValueError):
        return {}


def _gravar(arq, d):
    tmp = f"{arq}.{os.getpid()}.tmp"
    with open(tmp, "w", encoding="utf-8") as f:
        json.dump(d, f, ensure_ascii=False)
    os.replace(tmp, arq)


def _cedo(iso, horas):
    """True se o carimbo é de menos de `horas` atrás."""
    try:
        return datetime.now() - datetime.fromisoformat(str(iso or "")) < timedelta(hours=horas)
    except ValueError:
        return False


# ---------------------------------------------------------------- feriados

def feriados_da_api(ano, **kw):
    """{AAAA-MM-DD: nome} dos feriados nacionais do ano, pela BrasilAPI."""
    d = _get(f"/feriados/v1/{int(ano)}", **kw)
    out = {}
    for x in d if isinstance(d, list) else []:
        dt, nome = str((x or {}).get("date") or "") if isinstance(x, dict) else "", str((x or {}).get("name") or "").strip() if isinstance(x, dict) else ""
        if re.fullmatch(rf"{int(ano)}-\d\d-\d\d", dt) and nome and dt not in out:
            out[dt] = nome[:60]
    if len(out) < 5:
        raise Erro("A BrasilAPI não trouxe os feriados.")
    return dict(sorted(out.items()))


def anos_precisa(hoje):
    """O ano de hoje e, em dezembro, o que vem."""
    return [hoje.year] + ([hoje.year + 1] if hoje.month == 12 else [])


def carregar_feriados(arq):
    """Põe os anos guardados em calc.FERIADOS."""
    anos = _ler(arq).get("anos")
    calc.FERIADOS = {int(a): l for a, l in (anos.items() if isinstance(anos, dict) else [])
                     if re.fullmatch(r"\d{4}", str(a)) and isinstance(l, dict) and l}
    return calc.FERIADOS


def atualizar_feriados(arq, hoje=None, base=None):
    """Busca uma vez cada ano que falta (o de hoje e, em dezembro, o próximo); falhou, tenta de novo depois de TENTAR_HORAS.
    Devolve os anos buscados agora."""
    hoje = hoje or date.today()
    with _trava:
        c = _ler(arq)
        anos = c.get("anos") if isinstance(c.get("anos"), dict) else {}
        faltam = [a for a in anos_precisa(hoje) if not anos.get(str(a))]
        if not faltam or _cedo(c.get("falhou_em"), TENTAR_HORAS):
            return []
        feitos, falhou = [], False
        for a in faltam:
            try:
                anos[str(a)] = feriados_da_api(a, base=base)
                feitos.append(a)
            except Erro:
                falhou = True
        c = {"anos": {k: anos[k] for k in sorted(anos)[-6:]}, "buscado_em": datetime.now().isoformat(timespec="seconds")}
        if falhou:
            c["falhou_em"] = c["buscado_em"]
        _gravar(arq, c)
    carregar_feriados(arq)
    return feitos


def feriados_para_tela(hoje=None):
    """{ano: {data: nome}} do ano passado ao próximo, como a tela recebe (o que veio da BrasilAPI)."""
    hoje = hoje or date.today()
    return {str(a): calc.FERIADOS[a] for a in range(hoje.year - 1, hoje.year + 2) if a in calc.FERIADOS}


def proximos_feriados(hoje=None, n=5):
    """[(data, nome)] dos próximos n feriados nacionais, a partir de hoje."""
    hoje = hoje or date.today()
    out = []
    for a in (hoje.year, hoje.year + 1):
        out += [(date.fromisoformat(k), v) for k, v in calc.feriados_do_ano(a).items() if k >= hoje.isoformat()]
    return out[:n]


# ---------------------------------------------------------------- bancos

def _arrumar(nome):
    """O nome oficial (BCO DO BRASIL S.A.) do jeito de ler: Banco do Brasil S.A.; as siglas ficam."""
    pal = []
    for i, p in enumerate(str(nome or "").replace("BCO ", "BANCO ").split()):
        low = p.lower()
        if low in ("do", "da", "de", "dos", "das", "e") and i:
            pal.append(low)
        elif len(p.strip(".-/")) <= 3 or any(ch.isdigit() for ch in p) or "." in p.strip("."):
            pal.append(p)
        else:
            pal.append(p[:1].upper() + p[1:].lower())
    return " ".join(pal)[:60]


def bancos_da_api(**kw):
    """[{codigo, ispb, nome, oficial}] pela BrasilAPI (só os que têm código); o nome dos comuns é o amigável."""
    d = _get("/banks/v1", timeout=kw.pop("timeout", 30), **kw)
    out, vistos = [], set()
    for x in d[:MAX_BANCOS] if isinstance(d, list) else []:
        if not isinstance(x, dict) or isinstance(x.get("code"), bool) or not isinstance(x.get("code"), int) or not 0 < x["code"] < 1000:
            continue
        cod, ispb = f"{x['code']:03d}", re.sub(r"\D", "", str(x.get("ispb") or ""))[:8].zfill(8)
        oficial = str(x.get("name") or x.get("fullName") or "").strip()[:80]
        if cod in vistos or not oficial:
            continue
        vistos.add(cod)
        out.append({"codigo": cod, "ispb": ispb, "nome": _AMIGAVEL.get(cod) or _arrumar(oficial), "oficial": oficial, "comum": cod in _AMIGAVEL})
    if len(out) < 20:
        raise Erro("A BrasilAPI não trouxe os bancos.")
    return sorted(out, key=lambda b: b["codigo"])


def carregar_bancos(arq):
    """Põe em LISTA a lista guardada (ou a pequena daqui)."""
    global LISTA
    ls = _ler(arq).get("bancos")
    ok = [b for b in ls if isinstance(b, dict) and re.fullmatch(r"\d{3}", str(b.get("codigo") or "")) and b.get("nome")] if isinstance(ls, list) else []
    LISTA = ok or _comuns()
    return LISTA


def atualizar_bancos(arq, base=None):
    """Busca a lista uma vez por mês (falhou: de novo depois de TENTAR_HORAS). True se buscou agora."""
    with _trava:
        c = _ler(arq)
        if (c.get("bancos") and _cedo(c.get("buscado_em"), BANCOS_DIAS * 24)) or _cedo(c.get("falhou_em"), TENTAR_HORAS):
            return False
        try:
            c = {"bancos": bancos_da_api(base=base), "buscado_em": datetime.now().isoformat(timespec="seconds")}
        except Erro:
            c["falhou_em"] = datetime.now().isoformat(timespec="seconds")
            _gravar(arq, c)
            return False
        _gravar(arq, c)
    carregar_bancos(arq)
    return True


def por_codigo(cod, lista=None):
    """O banco da lista pelo código (1 a 3 dígitos: 1, 001, 077) ou pelo ISPB (8 dígitos); None se não há."""
    v = re.sub(r"\D", "", str(cod or ""))
    if not v or len(v) not in (1, 2, 3, 8):
        return None
    lista = LISTA if lista is None else lista
    if len(v) == 8:
        return next((b for b in lista if b.get("ispb") == v), None)
    return next((b for b in lista if b.get("codigo") == v.zfill(3)), None)


def por_nome(nome, lista=None):
    """O banco da lista pelo nome: igual ao amigável ou ao oficial; senão o nome amigável de um comum dentro do nome
    («Inter da Ana»), o mais comprido. None se não há."""
    n = _norm(nome)
    if not n:
        return None
    lista = LISTA if lista is None else lista
    igual = next((b for b in lista if n in (_norm(b.get("nome")), _norm(b.get("oficial")))), None)
    if igual:
        return igual
    dentro = [b for b in lista if b.get("comum") and re.search(rf"(^| ){re.escape(_norm(b['nome']))}( |$)", n)]
    return max(dentro, key=lambda b: len(b["nome"])) if dentro else None


def procurar(texto, lista=None, n=10):
    """Os bancos da lista pelo código, pelo ISPB ou por parte do nome (amigável ou oficial)."""
    lista = LISTA if lista is None else lista
    t = _norm(texto)
    if not t:
        return []
    if re.fullmatch(r"\d+", t.replace(" ", "")):
        b = por_codigo(t, lista)
        return [b] if b else []
    pal = t.split()
    return [b for b in lista if all(p in _norm(f"{b.get('nome')} {b.get('oficial')}") for p in pal)][:n]


def cadastrado(bancos, nome="", codigo=""):
    """O banco cadastrado (de d["bancos"]) que é o da lista pelo código ou ISPB visto num extrato ou PIX, ou pelo nome
    oficial (BANCO INTER → o Inter cadastrado). None se não há."""
    oficial = por_codigo(codigo) if codigo else None
    oficial = oficial or (por_nome(nome) if nome else None)
    if not oficial:
        return None
    for b in bancos or []:
        if isinstance(b, dict) and (b.get("codigo") == oficial["codigo"] or (oficial.get("ispb") and b.get("ispb") == oficial["ispb"])):
            return b
    for b in bancos or []:
        if isinstance(b, dict) and not b.get("codigo") and por_nome(b.get("nome")) is not None and por_nome(b.get("nome"))["codigo"] == oficial["codigo"]:
            return b
    return None


def linha(b, cadastrados=()):
    """077 · Inter (BANCO INTER) · ISPB 00416968 · cadastrado como «Inter da Ana»."""
    t = f"{b['codigo']} · {b['nome']}"
    if b.get("oficial") and _norm(b["oficial"]) != _norm(b["nome"]):
        t += f" ({b['oficial']})"
    if b.get("ispb"):
        t += f" · ISPB {b['ispb']}"
    meu = cadastrado(cadastrados, codigo=b["codigo"])
    return t + (f" · cadastrado como «{meu.get('nome')}»" if meu else "")
