"""Verificações dos testes visuais. Cada uma imprime "ok <o quê>" ou "FALHOU <o quê>: <detalhe>";
o run.sh dá o teste como falho se aparecer qualquer linha FALHOU (o script segue até o fim, para as capturas)."""
import json
import os
import re
import sys
from datetime import date

if os.environ.get("COBERTURA_TELA"):  # a medida da tela (tools/cobertura_tela.py --juntar): as páginas deste script contam
    sys.path.insert(1, os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__)))))
    import tests  # noqa: F401,E402 (o tests/__init__.py liga o tests/cobertura_tela.py)

falhas = []


def espacos(x):
    """1.192.0: na tela, o «R$ 5», o « ·» e o «50 mil» não quebram a linha (o espaço deles é o \\xa0); aqui, como o espaço comum."""
    if isinstance(x, (list, tuple)):
        return type(x)(espacos(i) for i in x)
    return x.replace("\xa0", " ") if isinstance(x, str) else x


def _saida(ok, o_que, detalhe=""):
    if ok:
        print("ok", o_que)
    else:
        falhas.append(o_que)
        print("FALHOU", o_que + (": " + detalhe if detalhe else ""))
    return ok


def igual(obtido, esperado, o_que):
    return _saida(espacos(obtido) == espacos(esperado), o_que, f"veio {obtido!r}, esperado {esperado!r}")


def tem(texto, trecho, o_que):
    return _saida(espacos(trecho) in espacos(texto or ""), o_que, f"{trecho!r} não está em {str(texto)[:160]!r}")


def sem(texto, trecho, o_que):
    return _saida(espacos(trecho) not in espacos(texto or ""), o_que, f"{trecho!r} está em {str(texto)[:160]!r}")


def sim(cond, o_que, detalhe=""):
    return _saida(bool(cond), o_que, str(detalhe))


def estado(pg):
    """Os dados que o servidor tem agora."""
    return json.loads(pg.evaluate("fetch('api/state').then(r=>r.text())"))


def mes(delta=0, hoje=None):
    """AAAA-MM de daqui a delta meses."""
    h = hoje or date.today()
    m = h.year * 12 + h.month - 1 + delta
    return f"{m // 12:04d}-{m % 12 + 1:02d}"


def valores(texto):
    """Os valores em reais de um texto, na ordem ("R$ 1.234,56 → R$ 2.000" -> [1234.56, 2000.0])."""
    return [float(x.replace(".", "").replace(",", ".")) for x in re.findall(r"R\$\s*(\d[\d.]*(?:,\d{1,2})?)", texto or "")]


def valores_s(texto):
    """Como valores, mas com o sinal: "−R$ 1.234", "-R$ 5" e "R$ -367" saem negativos."""
    return [(-1 if (s1 or s2) else 1) * float(n.replace(".", "").replace(",", "."))
            for s1, s2, n in re.findall(r"([−-])?\s*R\$\s*([−-])?\s*(\d[\d.]*(?:,\d{1,2})?)", texto or "")]


def perto(a, b, o_que, tol=0.011):
    return _saida(a is not None and b is not None and abs(a - b) <= tol, o_que, f"veio {a!r}, esperado {b!r}")


def foto(pg, alvo, caminho):
    """A captura de um pedaço da tela (o seletor ou o locator). Redesenhado na hora (o render depois de salvar), tenta de
    novo: é só a imagem, não confere nada."""
    for _ in range(3):
        try:
            (pg.locator(alvo) if isinstance(alvo, str) else alvo).screenshot(path=caminho)
            return
        except Exception:
            pg.wait_for_timeout(400)


def ir_mais(pg, tela, aba=None, espera=400):
    """Abre uma tela de Mais pelo menu, como a pessoa faz: Mais (embaixo, ou na barra lateral no computador), a linha
    (bancos, caixa, invest ou config) e, em Configurações, a aba (integracoes, dados, aparencia ou opcoes)."""
    pg.click('#lado [data-v="mais"]' if pg.locator('#lado [data-v="mais"]').is_visible() else '#nav [data-v="mais"]')
    pg.wait_for_timeout(200)
    pg.click(f'#app .menu-row[data-v="{tela}"]')
    pg.wait_for_timeout(espera)
    if aba:
        pg.click(f'#app .mais-abas [data-a="mais-aba"][data-v="{aba}"]')
        pg.wait_for_timeout(espera)


def data(pg, id_, iso):
    """Escolhe uma data no campo de data (1.52: os atalhos ou o Outra data, o mês e o dia), como a pessoa faz."""
    box = f'[data-dc="{id_}"]'
    atalho = pg.locator(f'{box} .dc-ch .chip[data-v="{iso}"]')
    if atalho.count():
        atalho.first.click()
        pg.wait_for_timeout(200)
        return
    if not pg.locator(f'{box} .cal').count():
        pg.click(f'{box} [data-a="dc-cal"]')
    for _ in range(120):
        dia = pg.locator(f'{box} .cal-d[data-v="{iso}"]')
        if dia.count():
            dia.click()
            pg.wait_for_timeout(200)
            return
        atual = pg.locator(f'{box} .cal-d').first.get_attribute("data-v")
        pg.click(f'{box} [data-a="dc-mes"][data-v="{1 if iso > atual else -1}"]')
    raise AssertionError(f"não achei o dia {iso} no campo {id_}")
