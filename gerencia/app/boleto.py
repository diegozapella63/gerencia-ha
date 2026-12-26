"""O código do boleto (1.204.0, a ideia GE-N01): a linha digitável ou o código de barras do boleto do banco e da conta de consumo, e o Pix copia
e cola. Diz o tipo, o valor e o vencimento que o código traz e se os dígitos de conferência batem. Só conta: nada de rede nem de IA.
O app.js faz a mesma conta (`lerCodigo`), para a câmera e para o campo; mudou aqui, mude lá (o tests/test_boleto.py compara os dois)."""
import re
from datetime import date, timedelta

import calc

MAX = 700  # um Pix com o endereço do banco não passa disso


class CodigoErrado(ValueError):
    """O texto não é um código que dá para pagar; a mensagem vai para a tela."""


INCOMPLETO = "Falta um pedaço do código. Copie de novo, do começo ao fim."
NAO_BATE = "Os números do código não batem. Confira ou copie de novo."
NAO_E = "Isso não parece um código de boleto nem de Pix."


def _mod10(s):
    """O dígito de cada campo da linha digitável: 2, 1, 2, 1… da direita para a esquerda, somando os algarismos."""
    t = 0
    for i, c in enumerate(reversed(s)):
        n = int(c) * (2 - i % 2)
        t += n // 10 + n % 10
    return (10 - t % 10) % 10


def _mod11(s, banco):
    """O dígito geral: 2 a 9 da direita para a esquerda. No boleto do banco, 0, 10 e 11 viram 1; na conta de consumo, 10 e 11 viram 0."""
    r = 11 - sum(int(c) * (2 + i % 8) for i, c in enumerate(reversed(s))) % 11
    if banco:
        return 1 if r in (0, 10, 11) else r
    return 0 if r in (10, 11) else r


def _vence(fator):
    """O vencimento pelo fator: dias desde 07/10/1997 até 9999; em 22/02/2025, a contagem recomeçou em 1000. 0000: sem vencimento."""
    f = int(fator)
    return (date(2025, 2, 22) + timedelta(days=f - 1000)).isoformat() if f >= 1000 else None


def _do_banco(d):
    if len(d) == 47:
        campos = (d[0:9], d[9]), (d[10:20], d[20]), (d[21:31], d[31])
        if any(_mod10(c) != int(dv) for c, dv in campos):
            raise CodigoErrado(NAO_BATE)
        barras = d[0:4] + d[32] + d[33:47] + d[4:9] + d[10:20] + d[21:31]
    else:
        barras = d
    if _mod11(barras[:4] + barras[5:], True) != int(barras[4]):
        raise CodigoErrado(NAO_BATE)
    return barras


def _de_consumo(d):
    if d[2] not in "6789":
        raise CodigoErrado(NAO_BATE)
    conta = _mod10 if d[2] in "67" else (lambda s: _mod11(s, False))
    if len(d) == 48:
        blocos = [(d[i:i + 11], d[i + 11]) for i in range(0, 48, 12)]
        if any(conta(b) != int(dv) for b, dv in blocos):
            raise CodigoErrado(NAO_BATE)
        barras = "".join(b for b, _ in blocos)
    else:
        barras = d
    if conta(barras[:3] + barras[4:]) != int(barras[3]):
        raise CodigoErrado(NAO_BATE)
    return barras


def _linha(barras):
    """A linha digitável de um código de barras: é ela que o aplicativo do banco aceita colada."""
    if barras[0] == "8":
        conta = _mod10 if barras[2] in "67" else (lambda s: _mod11(s, False))
        return "".join(b + str(conta(b)) for b in (barras[i:i + 11] for i in range(0, 44, 11)))
    livre = barras[19:]
    c1, c2, c3 = barras[:4] + livre[:5], livre[5:15], livre[15:25]
    return f"{c1}{_mod10(c1)}{c2}{_mod10(c2)}{c3}{_mod10(c3)}{barras[4]}{barras[5:19]}"


def _crc16(s):
    """O CRC do fim do Pix (CCITT, começa em FFFF)."""
    r = 0xFFFF
    for b in s.encode("utf-8"):
        r ^= b << 8
        for _ in range(8):
            r = ((r << 1) ^ 0x1021 if r & 0x8000 else r << 1) & 0xFFFF
    return f"{r:04X}"


def _tlv(s):
    """{campo: valor} do Pix: dois números do campo, dois do tamanho e o valor. Para no que não entende: o valor (54) vem antes do nome (59),
    que alguns bancos contam em bytes, e o CRC já disse que o código está inteiro."""
    out, i = {}, 0
    while re.match(r"[0-9]{4}", s[i:i + 4]):
        n = int(s[i + 2:i + 4])
        out[s[i:i + 2]] = s[i + 4:i + 4 + n]
        i += 4 + n
    return out


def _pix(s):
    if not re.search(r"6304[0-9A-Fa-f]{4}$", s):
        raise CodigoErrado(INCOMPLETO)
    if _crc16(s[:-4]) != s[-4:].upper():
        raise CodigoErrado(NAO_BATE)
    campos = _tlv(s)
    v = campos.get("54", "")
    valor = round(float(v), 2) if re.fullmatch(r"\d{1,10}(\.\d{1,2})?", v) else 0
    return {"tipo": "pix", "codigo": s, "valor": valor or None, "vence": None}


def ler(texto):
    """{tipo: "banco" | "consumo" | "pix", codigo: o que se cola no banco, valor ou None, vence: AAAA-MM-DD ou None}. CodigoErrado: não dá."""
    s = " ".join(str(texto or "").split())
    if not s or len(s) > MAX:
        raise CodigoErrado(NAO_E)
    if s.startswith("0002"):
        return _pix(s)
    if re.search(r"[^\d .\-]", s):
        raise CodigoErrado(NAO_E)
    d = re.sub(r"\D", "", s)
    if len(d) < 30:
        raise CodigoErrado(NAO_E)
    if d[0] == "8" and len(d) in (44, 48):
        b = _de_consumo(d)
        # 6 e 8: o valor em reais; 7 e 9: uma quantidade, que não é o valor. O vencimento é opcional e não dá para saber se está lá
        return {"tipo": "consumo", "codigo": _linha(b), "valor": int(b[4:15]) / 100 or None if b[2] in "68" else None, "vence": None}
    if d[0] != "8" and len(d) in (44, 47):
        b = _do_banco(d)
        return {"tipo": "banco", "codigo": _linha(b), "valor": int(b[9:19]) / 100 or None, "vence": _vence(b[5:9])}
    raise CodigoErrado(INCOMPLETO)


def _mesmo_dia(vence, data):
    """O dia do código é o da conta? No fim de semana e no feriado, vale o dia útil do lado."""
    v = date.fromisoformat(vence)
    return str(data or "")[:10] in {d.isoformat() for d in (v, calc.ajusta_fds(v, "seg"), calc.ajusta_fds(v, "sex"))}


def conferir(l):
    """O que dizer antes de pagar o lançamento com código: o que não bate, ou que não deu para conferir. "": está tudo certo."""
    try:
        c = ler(l.get("codigo"))
    except CodigoErrado as e:
        return str(e)
    if c["valor"] is None:
        return f"{'O Pix' if c['tipo'] == 'pix' else 'O código'} não traz o valor. Confira no banco."
    dif = []
    if abs(c["valor"] - calc.num(l.get("valor"))) > 0.005:
        dif.append(f"é de {calc.fmt_brl(c['valor'])}")
    if c["vence"] and not _mesmo_dia(c["vence"], l.get("data")):
        dif.append(f"vence em {date.fromisoformat(c['vence']):%d/%m/%Y}")
    return f"Confira antes de pagar: o código {' e '.join(dif)}." if dif else ""
