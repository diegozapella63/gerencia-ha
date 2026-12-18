"""1.64.0: as assinaturas em promoção (promocoes.py e o server.py): o catálogo, os aparelhos do InventarIA, a página
oficial lida e conferida (o trecho escrito na página, por tempo limitado e mais barato que o preço de sempre), a IA só
quando a página muda, o aviso no celular, na Agora e no CronologIA. Serviços, itens e preços inventados nas páginas de
mentira (Ana, TV da sala); os nomes do catálogo são os das assinaturas de verdade."""
import json
import os
import re
import unittest
from datetime import date, timedelta
from unittest import mock

from tests.base import ServidorFalso, Servidor, casa_que_ja_usava, importar_servidor, pasta_temp
from tests.test_avisos import Trocar
S = importar_servidor()
import integracao  # noqa: E402
import promocoes as P  # noqa: E402

HOJE = date(2026, 11, 2)
APARELHOS_DE_VERDADE = S.promos_aparelhos  # os testes trocam por aparelhos fixos

PAGINA_PROMO = """<html><head><script>var dados = {"preco": "R$ 49,90 por m\\u00eas no plano Premium", "outro": "sem pre\\u00e7o"};</script></head><body>
<h2>Planos</h2><p>Plano Padrão: R$ 29,90 por mês</p>
<p>Oferta por tempo limitado: Padrão por R$ 9,90 por mês nos 3 primeiros meses, depois R$ 29,90, até 30/11/2099, para novos assinantes</p>
</body></html>"""
PAGINA_SO_PLANOS = "<html><body><p>Plano Básico: R$ 19,90 por mês</p><p>Plano Família: R$ 34,90 por mês</p></body></html>"
PAGINA_SEM_REAIS = "<html><body><p>Plans start at $8.99/month</p></body></html>"


class TestCatalogo(unittest.TestCase):
    def test_cada_assinatura_tem_pagina_oficial_e_onde_funciona(self):
        ids = [c["id"] for c in P.CATALOGO]
        self.assertEqual(len(ids), len(set(ids)))
        self.assertGreaterEqual(len(ids), 25)
        for c in P.CATALOGO:
            self.assertTrue(c["url"].startswith("https://"), c["id"])
            self.assertTrue(set(c["onde"]) <= set(P.NOMES_APARELHO), c["id"])
            self.assertIn(c["tipo"], P.TIPOS)
            re.compile(c["padrao"])
        nomes = {c["nome"] for c in P.CATALOGO}
        self.assertTrue({"YouTube Premium", "Netflix", "Prime Video", "HBO Max", "Disney+", "Rakuten Viki", "Blacknut", "Paramount+",
                         "Crunchyroll", "GeForce NOW", "Globoplay", "Boosteroid", "Xbox Game Pass"} <= nomes, "as que o dono pediu")


class TestAparelhos(unittest.TestCase):
    ITENS = [{"nome": "TV LG 55 polegadas"}, {"nome": "Smart TV Samsung Crystal 50"}, {"nome": "Celular Moto G84"}, {"nome": "PlayStation 5"},
             {"nome": "Geladeira Samsung"}, {"nome": "iPhone 13"}, {"nome": "Fire TV Stick"}, {"nome": "Xbox Series S"}, {"nome": ""}, "lixo",
             {"nome": "Galaxy Tab A8"}, {"nome": "TV Sala TCL"}, {"nome": "Nintendo Switch OLED"}, {"nome": "Apple TV 4K"}, {"nome": "Roku Express"}]

    def test_pelos_nomes_dos_itens(self):
        a = P.aparelhos(self.ITENS)
        self.assertEqual(a, {"tv_lg": ["TV LG 55 polegadas"], "tv_samsung": ["Smart TV Samsung Crystal 50"], "android": ["Celular Moto G84", "Galaxy Tab A8"],
                             "playstation": ["PlayStation 5"], "ios": ["iPhone 13"], "fire_tv": ["Fire TV Stick"], "xbox": ["Xbox Series S"],
                             "android_tv": ["TV Sala TCL"], "switch": ["Nintendo Switch OLED"], "apple_tv": ["Apple TV 4K"], "roku": ["Roku Express"]},
                         "a geladeira Samsung não é TV")
        self.assertEqual(P.aparelhos(None), {})

    def test_as_que_funcionam_nos_aparelhos(self):
        dentro, fora = P.servicos({"tv_lg": ["TV"], "playstation": ["PS5"]})
        ids_d, ids_f = {c["id"] for c in dentro}, {c["id"] for c in fora}
        self.assertTrue({"netflix", "ps_plus", "game_pass", "geforce_now", "ea_play"} <= ids_d)
        self.assertEqual(ids_f, {"nintendo", "apple_arcade", "play_pass"}, "todo celular roda o que tem app no Android e no iPhone")
        self.assertEqual(P.servicos({})[1], [], "sem aparelhos, todas")
        self.assertEqual(P.nomes_aparelhos({"xbox": 1, "tv_samsung": 1, "android": 1}), ["TV Samsung", "Xbox", "celular (Android)"])
        self.assertEqual(P.nomes_aparelhos({"tv_lg": 1}), ["TV LG", "celular"])

    def test_quanto_ja_paga(self):
        d = {"recorrencias": [{"descricao": "Netflix", "valor": 44.9, "inicio": "2026-01", "tipo": "despesa"},
                              {"descricao": "Spotify Família", "valor": 360, "freq": "anual", "inicio": "2026-03", "tipo": "despesa"},
                              {"descricao": "Disney+", "valor": 30, "inicio": "2025-01", "fim": "2026-05", "tipo": "despesa"},
                              {"descricao": "Netflix (reembolso)", "valor": 10, "inicio": "2026-01", "tipo": "receita"}, "x"]}
        self.assertEqual(P.de_quem_paga(d, HOJE), {"netflix": 44.9, "spotify": 30.0}, "o anual por mês; o que acabou e a receita ficam de fora")


class TestPagina(unittest.TestCase):
    def test_texto_com_os_precos_do_javascript(self):
        t = P.texto_pagina(PAGINA_PROMO)
        self.assertIn("Plano Padrão: R$ 29,90 por mês", t)
        self.assertIn("R$ 49,90 por mês no plano Premium", t, "o preço que vem num JSON dentro do <script>")
        self.assertNotIn("sem preço", t)
        self.assertEqual(P.texto_pagina('<script>{"a": "R$ 1,00", "b": "R$ \\x"}</script><p>R$ 1,00</p>').count("R$ 1,00"), 1, "sem repetir")
        self.assertEqual(len(P.texto_pagina("<script>" + ",".join(f'"R$ {i},00"' for i in range(200)) + "</script>", max_extras=5).splitlines()), 5)
        self.assertTrue(P.trechos(t))
        self.assertEqual(P.trechos(P.texto_pagina(PAGINA_SEM_REAIS)), "")
        self.assertEqual(P.assinatura_trechos("A  b"), P.assinatura_trechos("a b"))
        self.assertIn("Netflix", P.prompt(P.POR_ID["netflix"], "R$ 1"))


TEXTO = ("Planos\nPlano Padrão: R$ 29,90 por mês\nPlano Premium: R$ 49,90 por mês\nAnual: 12x R$ 22,90 por mês. Compromisso de 12 meses\n"
         "Oferta por tempo limitado: Padrão por R$ 9,90 por mês nos 3 primeiros meses, depois R$ 29,90, até 30/11/2026, para novos assinantes\n"
         "Black Friday: 3 meses por R$ 59,70 no Premium\nAssine por apenas R$ 29,90 por mês")


class TestLimpar(unittest.TestCase):
    def promo(self, **x):
        base = {"plano": "Padrão", "preco": 9.9, "meses": 3, "depois": 29.9, "ate": "2026-11-30", "quem": "novos assinantes",
                "trecho": "Padrão por R$ 9,90 por mês nos 3 primeiros meses"}
        base.update(x)
        return base

    def limpar(self, promos, planos=None, **kw):
        planos = planos if planos is not None else [{"plano": "Padrão", "mensal": 29.9, "trecho": "Plano Padrão: R$ 29,90 por mês"}]
        return P.limpar({"planos": planos, "promocoes": promos}, TEXTO, HOJE, **kw)

    def test_a_promocao_conferida(self):
        lido, rec = self.limpar([self.promo()])
        self.assertEqual(rec, 0)
        self.assertEqual(lido["planos"], [{"plano": "Padrão", "mensal": 29.9}])
        self.assertEqual(lido["promocoes"], [{"plano": "Padrão", "preco": 9.9, "meses": 3, "normal": 29.9, "ate": "2026-11-30", "quem": "novos assinantes",
                                              "trecho": "Padrão por R$ 9,90 por mês nos 3 primeiros meses"}])

    def test_o_que_nao_vale(self):
        lido, rec = self.limpar([
            self.promo(trecho="Padrão por R$ 7,90 por mês", preco=7.9),                       # não está escrito
            self.promo(trecho="12x R$ 22,90 por mês", preco=22.9, meses=12, depois=0),       # o anual de sempre: nada diz que é por tempo limitado
            self.promo(trecho="Assine por apenas R$ 29,90 por mês", preco=29.9, meses=0, depois=0, ate=""),  # não é mais barato
            self.promo(ate="2026-10-01"),                                                     # já acabou
            "lixo", self.promo(preco=0, total=0)])
        self.assertEqual(lido["promocoes"], [])
        self.assertEqual(rec, 2, "o trecho que não está na página e o preço zero")

    def test_o_total_a_data_e_quem_conferidos(self):
        lido, _ = self.limpar([self.promo(plano="Premium", preco=0, total=59.7, meses=3, depois=0, ate="2026-12-31", quem="todo mundo",
                                          trecho="Black Friday: 3 meses por R$ 59,70 no Premium")],
                              planos=[{"plano": "Premium", "mensal": 49.9, "trecho": "Plano Premium: R$ 49,90 por mês"}])
        self.assertEqual(lido["promocoes"], [{"plano": "Premium", "preco": 19.9, "meses": 3, "normal": 49.9, "ate": "", "quem": "",
                                              "trecho": "Black Friday: 3 meses por R$ 59,70 no Premium", "total": 59.7}],
                         "o total dividido pelos meses; a data e o quem que não estão escritos saem")

    def test_o_preco_de_sempre_de_antes_e_os_repetidos(self):
        lido, _ = self.limpar([self.promo(depois=0), self.promo(depois=0)], planos=[], antes={"padrao": 29.9})
        self.assertEqual([(x["normal"], x["preco"]) for x in lido["promocoes"]], [(29.9, 9.9)], "o preço de sempre da leitura anterior; sem repetir")
        lido, _ = self.limpar([self.promo(depois=0, plano="Outro")], planos=[])
        self.assertEqual(lido["promocoes"][0]["normal"], 0, "sem saber o preço de sempre, vale pelo tempo limitado")
        lido, rec = self.limpar([], planos=[{"plano": "X", "mensal": 5, "trecho": "não está"}, {"plano": "Padrão", "mensal": 29.9, "trecho": "Plano Padrão: R$ 29,90"},
                                            {"plano": "padrão", "mensal": 29.9, "trecho": "Plano Padrão: R$ 29,90"}, {"plano": "Y", "mensal": 0}, "z"])
        self.assertEqual((lido["planos"], rec), ([{"plano": "Padrão", "mensal": 29.9}], 1))
        self.assertEqual(P.limpar(None, "", HOJE), ({"planos": [], "promocoes": []}, 0))

    def test_1_136_o_preco_na_pagina_sem_a_frase_igual(self):
        """1.136.0 (o dono: "a conferência passa a procurar o preço (R$ e o número) na página, e não a frase inteira copiada")."""
        lido, rec = self.limpar([self.promo(trecho="Padrão sai R$9,90/mês por 3 meses (oferta)")],
                                planos=[{"plano": "Padrão", "mensal": 29.9, "trecho": "Padrão custa R$29,90 mensais"}])
        self.assertEqual(rec, 0)
        self.assertEqual(lido["planos"], [{"plano": "Padrão", "mensal": 29.9}], "o plano: o R$ 29,90 está na página")
        oferta = TEXTO.splitlines()[4]
        self.assertEqual([(x["preco"], x["meses"], x["normal"], x["ate"], x["trecho"]) for x in lido["promocoes"]],
                         [(9.9, 3, 29.9, "2026-11-30", oferta[:160])], "o trecho vira o pedaço da página com o preço")
        lido, rec = self.limpar([self.promo(trecho="o anual sai R$22,90", preco=22.9, meses=12, depois=0, ate="")], planos=[])
        self.assertEqual((lido["promocoes"], rec), ([], 0), "o preço está na página, mas não diz que é por tempo limitado")
        lido, rec = self.limpar([self.promo(trecho="Padrão por R$ 7,90", preco=7.9)], planos=[{"plano": "Y", "mensal": 7.9, "trecho": "Y R$7,90"}])
        self.assertEqual((lido, rec), ({"planos": [], "promocoes": []}, 2), "o preço que não está na página continua de fora")

    def test_1_136_o_pedaco_da_pagina_com_o_preco(self):
        self.assertTrue(P._trecho_preco(29.9, TEXTO).startswith("Oferta por tempo limitado"), "o que diz que é por tempo limitado primeiro")
        self.assertEqual(P._trecho_preco(49.9, TEXTO), "Plano Premium: R$ 49,90 por mês", "sem ele, o primeiro")
        self.assertEqual(P._trecho_preco(5, TEXTO), "")
        longa = "x" * 300 + " Promoção: R$ 12,90 no primeiro mês " + "y" * 300
        t = P._trecho_preco(12.9, longa)
        self.assertTrue(len(t) <= 160 and "R$ 12,90" in t and t.startswith("Promoção") and not t.endswith("y"), "da linha comprida, só o pedaço em volta do R$")
        self.assertEqual(P._trecho_preco(1.5, "x" * 300 + "R$ 1,50"), "R$ 1,50", "sem espaço antes: do R$")

    def test_textos_e_ids(self):
        x = {"plano": "Padrão", "preco": 9.9, "meses": 3, "normal": 29.9}
        self.assertEqual(P.linha("HBO Max", x), "HBO Max: R$ 9,90 por mês por 3 meses (depois R$ 29,90)")
        self.assertEqual(P.linha("X", {"preco": 5, "meses": 1}), "X: R$ 5,00 por mês por 1 mês")
        self.assertEqual(P.linha("X", {"preco": 5, "onde": "Loja Exemplo"}), "X: R$ 5,00 por mês, em Loja Exemplo", "1.136.0: a de um parceiro diz onde")
        self.assertEqual(P.id_promo("hbo_max", x), P.id_promo("hbo_max", dict(x, plano="padrao")))
        self.assertNotEqual(P.id_promo("hbo_max", x), P.id_promo("hbo_max", dict(x, preco=8.9)))
        self.assertEqual(P.valendo({"promocoes": [{"ate": "2026-11-01"}, {"ate": ""}, {"ate": "2026-12-01"}]}, HOJE), [{"ate": ""}, {"ate": "2026-12-01"}])
        self.assertEqual(P.valendo(None), [])

    def test_a_ia_simulada(self):
        r = P.simulados(TEXTO)
        self.assertEqual([p["plano"] for p in r["planos"]], ["Padrão", "Premium"])
        self.assertEqual(r["promocoes"], [{"plano": "Padrão", "preco": 9.9, "meses": 3, "depois": 29.9, "ate": "2026-11-30", "quem": "novos assinantes",
                                           "trecho": TEXTO.splitlines()[4][:160]}])


# 1.163.1: uma assinatura de jogos inventada, vendida só por vários meses, com o anual «economize» escrito
TEXTO_PERIODO = """Nuvem Jogos
R$ 60,00 / 3 meses
Ou assine anualmente e economize 30%
R$ 140,00 / ano
Jogue os títulos da coleção."""


class TestPeriodo1163(unittest.TestCase):
    """1.163.1 (o dono, com a página de uma assinatura de jogos e o app dizendo «Sem como conferir»: "Não faz sentido dizer
    que não tem como conferir, pois eu digitando na IA ele me trouxe que os 200 reais por ano está 44% off")."""

    def test_os_precos_com_o_periodo(self):
        self.assertEqual(P.periodos(TEXTO_PERIODO), [(60.0, 3, "R$ 60,00 / 3 meses"), (140.0, 12, "R$ 140,00 / ano")])
        self.assertEqual(P.periodos("R$ 99,90 por 6 meses\nR$ 19,90/mês\nR$ 50,00 no semestre\nR$ 5,00 hoje"),
                         [(99.9, 6, "R$ 99,90 por 6 meses"), (19.9, 1, "R$ 19,90/mês"), (50.0, 6, "R$ 50,00 no semestre")])

    def test_o_preco_por_mes_que_a_ia_calculou(self):
        lido, rec = P.limpar({"planos": [{"plano": "Nuvem Jogos", "mensal": 20, "trecho": "R$ 20,00 por mês"}]}, TEXTO_PERIODO, HOJE)
        self.assertEqual(rec, 0, "o preço de 3 meses está na página")
        self.assertEqual(lido["planos"], [{"plano": "Nuvem Jogos", "mensal": 20.0, "total": 60.0, "meses": 3, "pct": 0, "trecho": "R$ 60,00 / 3 meses"}])
        self.assertEqual(lido["promocoes"], [])

    def test_o_anual_com_o_desconto_escrito(self):
        ia = {"planos": [{"plano": "Nuvem Jogos", "mensal": 0, "total": 60, "meses": 3, "trecho": "x"},
                         {"plano": "Nuvem Jogos anual", "mensal": 0, "total": 140, "meses": 12, "trecho": "x"}]}
        lido, rec = P.limpar(ia, TEXTO_PERIODO, HOJE)
        self.assertEqual(rec, 0)
        self.assertEqual([(x["plano"], x["mensal"], x["pct"]) for x in lido["planos"]], [("Nuvem Jogos", 20.0, 0), ("Nuvem Jogos anual", 11.67, 30)])
        self.assertEqual(lido["promocoes"], [{"plano": "Nuvem Jogos anual", "preco": 11.67, "meses": 12, "normal": 20.0, "ate": "", "quem": "",
                                              "trecho": "R$ 140,00 / ano", "total": 140.0, "pct": 30, "periodo": True}])
        self.assertEqual(P.linha("Nuvem Jogos", lido["promocoes"][0]),
                         "Nuvem Jogos: R$ 11,67 por mês no plano de 12 meses (R$ 140,00), 30% a menos")
        self.assertEqual(P.linha("Nuvem Jogos", dict(lido["promocoes"][0], pct=0, onde="Loja Exemplo")),
                         "Nuvem Jogos: R$ 11,67 por mês no plano de 12 meses (R$ 140,00), em Loja Exemplo")

    def test_sem_o_desconto_escrito_fica_so_nos_planos(self):
        texto = TEXTO_PERIODO.replace("Ou assine anualmente e economize 30%", "Ou assine anualmente")
        ia = {"planos": [{"plano": "Mensal", "mensal": 20, "trecho": "x"}, {"plano": "Anual", "mensal": 11.67, "total": 140, "meses": 12, "trecho": "x"}]}
        lido, _ = P.limpar(ia, texto, HOJE)
        self.assertEqual([x["plano"] for x in lido["planos"]], ["Mensal", "Anual"])
        self.assertEqual(lido["promocoes"], [], "o anual de sempre não é promoção")
        lido, _ = P.limpar(ia, texto.replace("R$ 140,00", "R$ 230,00"), HOJE)
        self.assertEqual([x["plano"] for x in lido["planos"]], ["Mensal"], "o total que não está na página sai")

    def test_o_que_nao_confere(self):
        ia = {"planos": [{"plano": "A", "mensal": 0, "total": 75, "meses": 3, "trecho": "x"},   # outro total
                         {"plano": "B", "mensal": 0, "total": 60, "meses": 6, "trecho": "x"},   # outros meses
                         {"plano": "C", "mensal": 25, "trecho": "x"}]}                          # nenhum preço da página é 25 vezes os meses
        lido, rec = P.limpar(ia, TEXTO_PERIODO, HOJE)
        self.assertEqual((lido["planos"], rec), ([], 3))
        mais_caro = TEXTO_PERIODO.replace("R$ 140,00", "R$ 230,00")
        lido, _ = P.limpar({"planos": [{"plano": "M", "mensal": 0, "total": 60, "meses": 3}, {"plano": "Anual", "mensal": 0, "total": 230, "meses": 12}]}, mais_caro, HOJE)
        self.assertEqual(lido["promocoes"], [], "o anual que não sai mais barato por mês")

    def test_a_pagina_e_lida_de_novo_com_a_regra_nova(self):
        import hashlib
        self.assertNotEqual(P.assinatura_trechos("a"), hashlib.sha1(b"a").hexdigest()[:16])
        self.assertIn(P.LEITURA, ("1.164.1",))


# 1.164.1: uma assinatura de vídeo inventada com o anual parcelado em 12x na página (R$ sem o espaço) e o preço mensal só
# num objeto do JSON, sem o R$ junto do número (como a página de uma assinatura de verdade, feita em JavaScript)
PAGINA_PARCELADO = """<html><body><h2>Escolha o plano</h2>
<p>Anual parcelado Economize 25%</p><p>Mensal</p>
<div>Essencial 12x R$17,40 /mês Compromisso de 12 meses. Preço anual total: R$ 208,80.</div>
<div>Completo 12x R$ 27,60 /mês Compromisso de 12 meses. Preço anual total: R$ 331,20.</div>
<script>window.__DADOS__ = {"Mensal": [
 {"productName": {"richTextHtml": "<p>Essencial</p>", "plainText": "Essencial"}, "price": {"format": "{{currency}} {{amount}}/{{period}}",
  "currencyCode": "BRL", "amount": {"richTextHtml": "<p>23,20</p>", "plainText": "23,20"}, "period": {"plainText": "m\\u00eas"}}},
 {"productName": {"plainText": "Completo"}, "price": {"currencyCode": "BRL", "amount": {"plainText": "36,80"}, "period": {"plainText": "m\\u00eas"}}}],
 "Anual": [{"productName": {"plainText": "Essencial"}, "price": {"currencyCode": "BRL", "amount": {"plainText": "17,40"}, "period": {"plainText": "m\\u00eas"}}}]};</script>
</body></html>"""
IA_PARCELADO = {"planos": [{"plano": "Essencial", "mensal": 0, "total": 208.8, "meses": 12, "trecho": "x"},
                           {"plano": "Completo", "mensal": 27.6, "total": 0, "meses": 12, "trecho": "x"},   # a parcela, sem o total
                           {"plano": "Essencial", "mensal": 23.2, "trecho": "Essencial R$ 23,20/mês"},
                           {"plano": "Completo", "mensal": 36.8, "trecho": "x"}]}
# a promoção de um parceiro (uma operadora inventada) que a busca achou fora do site oficial
FONTE_OPERADORA = "https://www.operadora.exemplo.com.br/apps/jogos"
OFERTA_OPERADORA = {"plano": "Blacknut", "preco": 17.4, "meses": 2, "depois": 31.8, "ate": "", "quem": "", "fonte": FONTE_OPERADORA,
                    "trecho": "Blacknut por R$ 17,40/mês nos dois primeiros meses, depois R$ 31,80/mês"}


class TestParcelado1164(unittest.TestCase):
    """1.164.1 (o dono, com a HBO Max e o Blacknut em «Sem como conferir — os preços não bateram com a página»:
    "Literalmente no site já apareceu e literalmente a IA já trouxe ao perguntar"; "E o blacknut trouxe também, como pode
    você não encontrar via app se na primeira pergunta nós encontramos?"). Preços, planos e páginas inventados."""

    def test_o_preco_do_json_sem_o_rs(self):
        t = P.texto_pagina(PAGINA_PARCELADO)
        self.assertIn("Essencial R$ 23,20/mês", t)
        self.assertIn("Completo R$ 36,80/mês", t)
        self.assertNotIn("Essencial R$ 17,40/mês", t, "o preço que a página já escreve para aquele plano não se repete")
        self.assertEqual(P._trecho_preco(23.2, t), "Essencial R$ 23,20/mês")

        def js(s):
            return P.texto_pagina(f"<p>Planos</p><script>{s}</script>")
        self.assertIn("Plano Família R$ 31,80/ano", js('{"name": "Plano Família", "priceInCents": 3180, "currency": "BRL", "interval": "year"}'))
        self.assertIn("R$ 31,80", js('{"price": 31.8, "priceCurrency": "BRL"}'))
        self.assertIn("R$ 31,80", js('{\\"price\\": \\"31,80\\", \\"currency\\": \\"R$\\"}'), "o JSON dentro de uma string do JavaScript")
        self.assertNotIn("R$", js('{"price": 3180, "currency": "BRL"}'), "o inteiro sem centavos (reais ou centavos?) fica de fora")
        self.assertNotIn("R$", js('{"price": "31,80", "currency": "USD"}'), "outra moeda")
        self.assertIn("Plano R$ 14,90 /mês", P.texto_pagina("<p>Plano R$ 14<sup>,90</sup>/mês</p>"), "o preço partido no HTML")

    def test_o_anual_parcelado_em_12x(self):
        t = P.texto_pagina(PAGINA_PARCELADO)
        pers = [(v, m) for v, m, _ in P.periodos(t)]
        self.assertIn((208.8, 12), pers, "12x R$17,40 (sem o espaço depois do R$): R$ 208,80 em 12 meses")
        self.assertIn((331.2, 12), pers)
        self.assertEqual([(v, m) for v, m, _ in P.periodos("Preço anual total: R$ 208,80\nTotal semestral de R$ 99,00\nR$ 17.40 per month\nR$ 208.80/year")],
                         [(208.8, 12), (99.0, 6), (17.4, 1), (208.8, 12)], "o período antes do preço; em inglês")
        lido, rec = P.limpar(IA_PARCELADO, t, HOJE)
        self.assertEqual(rec, 0)
        self.assertEqual([(x["plano"], x["mensal"], x.get("meses"), x.get("pct")) for x in lido["planos"]],
                         [("Essencial", 17.4, 12, 25), ("Completo", 27.6, 12, 25), ("Essencial", 23.2, None, None), ("Completo", 36.8, None, None)],
                         "cada período é um plano, com o mesmo nome; o desconto escrito na aba «Anual parcelado»")
        self.assertEqual([(x["preco"], x["normal"], x["total"], x["pct"], x["periodo"]) for x in lido["promocoes"]],
                         [(17.4, 23.2, 208.8, 25, True), (27.6, 36.8, 331.2, 25, True)], "comparado com o mensal do mesmo plano")
        self.assertEqual(P.linha("HBO Max", lido["promocoes"][0]), "HBO Max: R$ 17,40 por mês no plano de 12 meses (R$ 208,80), 25% a menos")
        self.assertEqual(P.de_sempre(lido["planos"], {"outro": 9.5}), {"outro": 9.5, "essencial": 23.2, "completo": 36.8}, "o de sempre é o mensal")
        lido, rec = P.limpar({"planos": [dict(IA_PARCELADO["planos"][0], total=250)]}, t, HOJE)
        self.assertEqual((lido["planos"], rec), ([], 1), "o total que a página não escreve continua de fora")

    def test_sem_o_mensal_vale_o_desconto_escrito(self):
        so_html = re.sub(r"<script>.*?</script>", "", PAGINA_PARCELADO, flags=re.S)
        lido, _ = P.limpar({"planos": IA_PARCELADO["planos"][:2]}, P.texto_pagina(so_html), HOJE)
        self.assertEqual([(x["preco"], x["normal"], x["pct"]) for x in lido["promocoes"]], [(17.4, 0, 25), (27.6, 0, 25)])
        lido, _ = P.limpar({"planos": IA_PARCELADO["planos"][:2]}, P.texto_pagina(so_html.replace(" Economize 25%", "")), HOJE)
        self.assertEqual((len(lido["planos"]), lido["promocoes"]), (2, []), "sem o desconto escrito, o anual fica só nos planos")
        en = "Yearly Installments (Save 25%)\nMonthly\nEssencial 12x R$17.40/month. Annual total: R$208.80"
        lido, rec = P.limpar({"planos": IA_PARCELADO["planos"][:1]}, en, HOJE)
        self.assertEqual((rec, [(x["preco"], x["pct"]) for x in lido["promocoes"]]), (0, [(17.4, 25)]), "a página em inglês")

    def test_a_pagina_de_fora_sem_preco_nenhum_fica(self):
        serv = P.POR_ID["blacknut"]
        lido, rec, _ = P.limpar_busca({"planos": [], "promocoes": [OFERTA_OPERADORA]}, serv, HOJE)
        self.assertEqual((rec, [(x["preco"], x["normal"], x["onde"]) for x in lido["promocoes"]]), (0, [(17.4, 31.8, "exemplo.com.br")]))
        f = FONTE_OPERADORA
        casca = P.texto_pagina('<html><body><div id="app"></div><script src="/app.js"></script></body></html>')
        self.assertEqual(P.conferir_de_fora(lido, {f: (f, casca)}, serv), (lido, 0), "a página feita em JavaScript, sem preço nenhum: fica")
        ok, fora = P.conferir_de_fora(lido, {f: ("https://www.blacknut.com/pt-br/login", "Entrar\nSenha")}, serv)
        self.assertEqual((ok["promocoes"][0]["fonte"], fora), (f, 0), "a que vai para o login do site oficial: fica, com a página de onde veio")
        ok, fora = P.conferir_de_fora(lido, {f: (f, "Plano Controle R$ 49,90/mês")}, serv)
        self.assertEqual((ok["promocoes"], fora), ([], 1), "a página com preços em reais, sem o da IA: sai")
        ok, fora = P.conferir_de_fora(lido, {f: (f, "Blacknut: R$17,40/mês nos 2 primeiros meses")}, serv)
        self.assertEqual((len(ok["promocoes"]), fora), (1, 0), "o preço na página (R$17,40, sem o espaço)")

    def test_parceiros_com_o_preco_de_depois(self):
        servs = [P.POR_ID["blacknut"]]
        base = dict(OFERTA_OPERADORA, servico="Blacknut", onde="Operadora Exemplo")
        for trecho in (OFERTA_OPERADORA["trecho"],
                       "Blacknut: 2 meses por R$ 17,40/mês, depois R$ 31,80/mês",
                       "Blacknut R$17,40/mês por 2 meses para novos usuários; depois R$31,80/mês"):
            lista = P.limpar_parceiros({"promocoes": [dict(base, trecho=trecho)]}, servs, HOJE, {"blacknut": {"combo": 63.6}})
            self.assertEqual([(x["preco"], x["normal"], x["onde"]) for x in lista], [(17.4, 31.8, "Operadora Exemplo")], trecho)
        for trecho in ("Blacknut R$ 17,40/mês, 31,80 pontos no clube",   # o de depois sem o R$
                       "Blacknut R$ 17,40/mês"):                        # nada diz que é por tempo limitado
            self.assertEqual(P.limpar_parceiros({"promocoes": [dict(base, trecho=trecho)]}, servs, HOJE), [], trecho)


class AvisosFalso:
    def __init__(self):
        self.enviados = []

    def pessoas(self, forcar=False):
        return [{"id": "person.ana", "nome": "Ana", "user_id": "u-ana", "celulares": ["mobile_app_ana"]}]

    def enviar(self, alvos, texto, tag, grupo="gerencia-dicas", canal="Dicas de economia", caminho=""):
        self.enviados.append((alvos, texto, tag, caminho, grupo, canal))
        return len(alvos)


# 1.70.0: o que a "busca da IA" devolve (inventado): a página da Paramount+ só mostra o preço em reais no navegador
BUSCA_PARAMOUNT = {"fonte": "https://www.paramountplus.com/br/planos/",
                   "planos": [{"plano": "Essencial", "mensal": 24.9, "trecho": "Essencial R$ 24,90/mês"},
                              {"plano": "Premium", "mensal": 8.99, "trecho": "Premium $8.99/month"}],
                   "promocoes": [{"plano": "Essencial", "preco": 12.45, "meses": 3, "depois": 24.9, "ate": "", "quem": "",
                                  "trecho": "Oferta por tempo limitado: Essencial por R$ 12,45/mês nos 3 primeiros meses, depois R$ 24,90"}]}


class TestBusca(unittest.TestCase):
    def test_a_fonte_tem_de_ser_do_site_do_servico(self):
        ea = {"url": "https://www.ea.com/pt-br/ea-play"}
        self.assertTrue(P.fonte_oficial(ea, "https://www.ea.com/pt-br/ea-play"))
        self.assertTrue(P.fonte_oficial(ea, "https://help.ea.com/br/artigo"))
        self.assertTrue(P.fonte_oficial({"url": "https://globoplay.globo.com/assine/"}, "https://ajuda.globo.com/planos"), "o mesmo site, outro endereço")
        self.assertTrue(P.fonte_oficial({"url": "https://loja.exemplo.com.br/x"}, "https://www.exemplo.com.br/planos"))
        self.assertFalse(P.fonte_oficial({"url": "https://loja.exemplo.com.br/x"}, "https://outro.com.br/planos"), "com.br: o site é exemplo.com.br")
        for f in ("https://tecnoblog.net/ea-play-preco", "http://www.ea.com/pt-br", "https://ea.com.golpe.net/x", "", "ea.com/pt-br"):
            self.assertFalse(P.fonte_oficial(ea, f), f)
        self.assertFalse(P.fonte_oficial({"url": ""}, "https://ea.com"))

    def test_o_que_a_busca_achou_conferido(self):
        lido, rec, fonte = P.limpar_busca(BUSCA_PARAMOUNT, P.POR_ID["paramount"], HOJE)
        self.assertEqual(fonte, "https://www.paramountplus.com/br/planos/")
        self.assertEqual(lido["planos"], [{"plano": "Essencial", "mensal": 24.9}], "o de dólar fica de fora")
        self.assertEqual([(x["preco"], x["meses"], x["normal"]) for x in lido["promocoes"]], [(12.45, 3, 24.9)])
        self.assertEqual(rec, 1)
        self.assertEqual(P.limpar_busca("lixo", P.POR_ID["paramount"], HOJE), ({"planos": [], "promocoes": []}, 0, ""))

    def test_1_143_fora_do_site_oficial_com_onde_foi_visto(self):
        """1.143.0 (o dono: a promoção de uma assinatura de jogos que a IA achou numa conversa e o app não, "nem a busca da IA achou o preço por
        mês"): sem o preço no site oficial, a busca traz o de outras páginas (uma notícia, uma loja), com onde foi visto."""
        lido, rec, fonte = P.limpar_busca(dict(BUSCA_PARAMOUNT, fonte="https://comparador.exemplo/paramount"), P.POR_ID["paramount"], HOJE)
        self.assertEqual((fonte, rec), ("https://comparador.exemplo/paramount", 1), "o de dólar continua fora")
        self.assertEqual(lido["planos"], [{"plano": "Essencial", "mensal": 24.9, "onde": "comparador.exemplo", "fonte": "https://comparador.exemplo/paramount"}])
        self.assertEqual([(x["preco"], x["onde"]) for x in lido["promocoes"]], [(12.45, "comparador.exemplo")])
        # cada preço com a página dele: o site oficial vale mais (o plano repetido fica o dele) e vem primeiro
        misto = {"planos": [{"plano": "Essencial", "mensal": 26.9, "fonte": "https://noticias.exemplo.com.br/paramount", "trecho": "Essencial sai por R$ 26,90 por mês"},
                            {"plano": "Essencial", "mensal": 24.9, "fonte": "https://www.paramountplus.com/br/planos/", "trecho": "Essencial R$ 24,90/mês"},
                            {"plano": "Premium", "mensal": 34.9, "fonte": "http://noticias.exemplo.com.br/x", "trecho": "Premium R$ 34,90"},
                            {"plano": "Premium", "mensal": 34.9, "trecho": "Premium R$ 34,90"}],
                 "promocoes": [{"plano": "Essencial", "preco": 9.9, "meses": 2, "fonte": "https://loja.exemplo.com.br/oferta",
                                "trecho": "Oferta por tempo limitado: Paramount+ Essencial por R$ 9,90 nos 2 primeiros meses"},
                               {"plano": "Essencial", "preco": 9.9, "meses": 2, "fonte": "https://outra.exemplo.com/oferta",
                                "trecho": "Promoção: Essencial por R$ 9,90 nos 2 primeiros meses"}]}
        lido, rec, fonte = P.limpar_busca(misto, P.POR_ID["paramount"], HOJE)
        self.assertEqual(fonte, "https://www.paramountplus.com/br/planos/")
        self.assertEqual(lido["planos"], [{"plano": "Essencial", "mensal": 24.9}], "o do site oficial; sem https nem página: fora")
        self.assertEqual(rec, 2)
        self.assertEqual([(x["preco"], x["normal"], x["onde"]) for x in lido["promocoes"]], [(9.9, 24.9, "exemplo.com.br")], "a repetida, uma vez")
        lido, rec, _ = P.limpar_busca(dict(misto, fonte=""), P.POR_ID["paramount"], HOJE, so_https=False)
        self.assertEqual(rec, 1, "nos testes (so_https desligado), o http vale")
        self.assertIn("primeiro no site oficial (https://www.paramountplus.com/br/", P.prompt_busca(P.POR_ID["paramount"]))
        self.assertIn("notícias desta semana", P.prompt_busca(P.POR_ID["paramount"]))

    def test_1_143_conferido_na_pagina_de_fora(self):
        lido, _, _ = P.limpar_busca(dict(BUSCA_PARAMOUNT, fonte="https://comparador.exemplo/paramount"), P.POR_ID["paramount"], HOJE)
        f = "https://comparador.exemplo/paramount"
        ok, fora = P.conferir_de_fora(lido, {f: (f, "Essencial: R$ 24,90 por mês\nOferta: R$ 12,45 nos 3 primeiros meses")}, P.POR_ID["paramount"])
        self.assertEqual((len(ok["planos"]), len(ok["promocoes"]), fora), (1, 1, 0), "o preço está na página")
        ok, fora = P.conferir_de_fora(lido, {f: (f, "Essencial: R$ 29,90 por mês")}, P.POR_ID["paramount"])
        self.assertEqual((ok, fora), ({"planos": [], "promocoes": []}, 2), "a página abre sem o preço: sai")
        ok, fora = P.conferir_de_fora(lido, {f: None}, P.POR_ID["paramount"])
        self.assertEqual((ok, fora), (lido, 0), "a que não abre fica, com o trecho da IA")
        ok, _ = P.conferir_de_fora(lido, {f: ("https://www.paramountplus.com/br/planos/", "R$ 24,90 e R$ 12,45")}, P.POR_ID["paramount"])
        self.assertEqual(ok["planos"], [{"plano": "Essencial", "mensal": 24.9}], "redirecionou para o site oficial: é dele")
        self.assertNotIn("onde", ok["promocoes"][0])
        self.assertIn("Use a busca na web agora.", P.prompt_busca(P.POR_ID["paramount"]))
        self.assertIn("https://www.paramountplus.com/br/", P.prompt_busca(P.POR_ID["paramount"]))


# 1.136.0: o que a busca das promoções de parceiros devolve (lojas e endereços inventados; os nomes, os do catálogo)
PARCEIROS = {"promocoes": [
    {"servico": "Disney+", "onde": "Loja Exemplo", "fonte": "https://loja.exemplo.com.br/disney", "plano": "Padrão", "preco": 14.95, "meses": 3,
     "depois": 0, "ate": "", "quem": "", "trecho": "Oferta por tempo limitado: Disney+ Padrão por R$ 14,95 por mês nos 3 primeiros meses"},
    {"servico": "disney plus", "onde": "Outra Loja", "fonte": "https://outra.exemplo.com/d", "plano": "padrão", "preco": 14.95, "meses": 3,
     "trecho": "Promoção: Padrão por R$ 14,95 nos 3 primeiros meses"},                                  # a mesma: uma vez só
    {"servico": "Spotify", "onde": "", "fonte": "https://www.spotify.com/br-pt/premium/", "plano": "Individual", "preco": 5.9, "meses": 2,
     "trecho": "Oferta: Individual por R$ 5,90 nos 2 primeiros meses"},                                 # no site oficial: sem o onde
    {"servico": "Netflix", "onde": "", "fonte": "https://banco.exemplo.com/netflix", "plano": "Padrão", "preco": 9.9, "meses": 3,
     "trecho": "Black Friday: Netflix Padrão por R$ 9,90 por mês nos 3 primeiros meses"},              # o onde vazio: o site
    {"servico": "Cine Lua", "fonte": "https://x.exemplo.com", "preco": 1, "trecho": "Oferta R$ 1,00"},   # não é do catálogo
    {"servico": "HBO Max", "fonte": "http://x.exemplo.com", "preco": 1, "trecho": "Oferta R$ 1,00"},    # sem https
    {"servico": "HBO Max", "fonte": "https://x.exemplo.com", "preco": 1, "trecho": "Oferta 1,00"},       # sem R$
    {"servico": "HBO Max", "fonte": "https://x.exemplo.com", "plano": "Básico", "preco": 29.9, "trecho": "HBO Max Básico R$ 29,90 por mês"},  # o de sempre
    {"servico": "Nintendo Switch Online", "fonte": "https://x.exemplo.com", "plano": "Individual", "preco": 1, "trecho": "Oferta R$ 1,00"},  # fora dos aparelhos
    "lixo"]}


class TestParceiros(unittest.TestCase):
    def test_conferidas_pelo_trecho(self):
        servs = [P.POR_ID[k] for k in ("disney", "spotify", "netflix", "hbo_max")]
        lista = P.limpar_parceiros(PARCEIROS, servs, HOJE, {"disney": {"padrao": 29.9}})
        self.assertEqual([(x["servico"], x["preco"], x["meses"], x["normal"], x["onde"]) for x in lista],
                         [("spotify", 5.9, 2, 0, ""), ("netflix", 9.9, 3, 0, "exemplo.com"), ("disney", 14.95, 3, 29.9, "Loja Exemplo")])
        self.assertEqual(lista[-1]["fonte"], "https://loja.exemplo.com.br/disney")
        self.assertEqual(P.limpar_parceiros("lixo", servs, HOJE), [])
        self.assertEqual(P.limpar_parceiros({"promocoes": "x"}, servs, HOJE), [])
        self.assertEqual(len(P.limpar_parceiros({"promocoes": [dict(PARCEIROS["promocoes"][0], preco=1 + i / 100, trecho=f"Oferta: Padrão por R$ {1 + i / 100:.2f}".replace(".", ","))
                                                               for i in range(30)]}, servs, HOJE)), P.MAX_PARCEIROS)
        pr = P.prompt_parceiros(servs)
        self.assertIn("Disney+, Spotify, Netflix, HBO Max.", pr)
        self.assertIn("Use a busca na web agora.", pr)


class TestServidor(unittest.TestCase):
    def setUp(self):
        casa_que_ja_usava(S.DATA_DIR)
        self.falso = ServidorFalso({"/netflix": (200, PAGINA_PROMO), "/hbo_max": (200, PAGINA_SO_PLANOS), "/paramount": (200, PAGINA_SEM_REAIS)})
        self.addCleanup(self.falso.fechar)
        self.av = AvisosFalso()
        arq = os.path.join(pasta_temp(), "promocoes.json")
        Trocar(self, IA_MOCK=True, PROMOS_BASE=self.falso.url + "/", PROMOS_ARQ=arq, AVISOS=self.av,
               promos_aparelhos=lambda d: ({"tv_lg": ["TV da sala"], "playstation": ["PS5"]}, True))
        d = S.ler()
        d["ajustes"].update(op_aviso=True, op_para=["person.ana"])  # 1.64.2: o aviso das oportunidades
        d["recorrencias"] = [{"id": "r1", "descricao": "Netflix", "valor": 44.9, "inicio": "2026-01", "tipo": "despesa", "dia": 5}]
        S.salvar(d)

    def test_confere_avisa_e_mostra(self):
        S._conferir_promos(avisar=True)
        est = S.promos_estado(S.ler(), disparar=False)
        self.assertTrue(est["ligado"] and est["inventaria"])
        self.assertEqual(est["aparelhos"], ["TV LG", "PlayStation", "celular"])
        self.assertEqual(set(est["fora"]), {"Nintendo Switch Online", "Apple Arcade", "Google Play Pass"})
        st = {x["id"]: x["status"] for x in est["servicos"]}
        self.assertEqual((st["netflix"], st["hbo_max"], st["paramount"], st["disney"]), ("ok", "ok", "sem_precos", "sem_acesso"))
        self.assertEqual(len(est["promocoes"]), 1)
        p = est["promocoes"][0]
        self.assertEqual((p["nome"], p["preco"], p["meses"], p["normal"], p["quem"], p["paga"], p["visto"], p["url"]),
                         ("Netflix", 9.9, 3, 29.9, "novos assinantes", 44.9, date.today().isoformat(), P.POR_ID["netflix"]["url"]),
                         "a página que abre no toque é a oficial; você paga vem dos fixos")
        self.assertEqual(len(self.av.enviados), 1)
        alvos, texto, tag, caminho, grupo, canal = self.av.enviados[0]
        self.assertEqual((alvos, texto["title"], texto["message"], tag, caminho, grupo, canal),
                         (["mobile_app_ana"], "🏷️ Assinatura em promoção", "• Netflix: R$ 9,90 por mês por 3 meses (depois R$ 29,90)",
                          "gerencia-promocoes", "/promocoes", "gerencia-oportunidades", "Assinaturas em promoção"))
        self.assertEqual(S.avisar_promos(S.ler()), 0, "cada promoção, uma vez")
        # a CronologIA e a Agora: a dos últimos 7 dias
        rec = S.promos_recentes(S.ler())
        av = integracao.avisos(S.ler(), [], date.today(), rec)
        self.assertIn({"id": "promocoes", "tipo": "beneficio", "caminho": "/beneficios", "titulo": "Assinatura em promoção",
                       "texto": "Netflix: R$ 9,90 por mês por 3 meses"}, av)

    def test_1_70_busca_da_ia_quando_a_pagina_nao_traz_o_preco(self):
        S._conferir_promos()
        st = {k: v["status"] for k, v in S.promos_ler()["servicos"].items()}
        self.assertEqual((st["paramount"], st["disney"]), ("sem_precos", "sem_acesso"), "a IA simulada sem a página da busca: não busca")
        self.falso.rotas["/paramount-busca"] = (200, json.dumps(BUSCA_PARAMOUNT))
        self.falso.rotas["/disney-busca"] = (200, json.dumps({"fonte": "https://www.disneyplus.com/pt-br/planos", "planos": [], "promocoes": []}))
        S._conferir_promos(forcar=True)
        lidas = S.promos_ler()["servicos"]
        self.assertEqual((lidas["paramount"]["status"], lidas["paramount"]["via"], lidas["paramount"]["fonte"]), ("ok", "busca", BUSCA_PARAMOUNT["fonte"]))
        self.assertEqual((lidas["disney"]["status"], lidas["disney"]["via"]), ("busca_vazia", "busca"), "a busca não achou o preço por mês")
        est = S.promos_estado(S.ler(), disparar=False)
        p = next(x for x in est["promocoes"] if x["servico"] == "paramount")
        self.assertEqual((p["preco"], p["url"], p.get("busca")), (12.45, BUSCA_PARAMOUNT["fonte"], True), "o toque abre a página onde a IA viu")
        sv = {x["id"]: x for x in est["servicos"]}
        self.assertTrue(sv["paramount"].get("busca"))
        self.assertNotIn("busca", sv["netflix"])
        # a busca de 3 em 3 dias (gasta mais a IA); a página que abre, todo dia
        ontem = (date.today() - timedelta(days=1)).isoformat() + "T08:00:00"
        self.assertFalse(S._promo_velha(dict(lidas["paramount"], em=ontem)))
        self.assertTrue(S._promo_velha(dict(lidas["netflix"], em=ontem)))
        tres = (date.today() - timedelta(days=3)).isoformat() + "T08:00:00"
        self.assertTrue(S._promo_velha(dict(lidas["disney"], em=tres)))
        # 1.143.0: fora do site oficial, a página é aberta para conferir o preço (aqui, a do servidor de mentira)
        noticia = self.falso.url + "/noticia"
        fora = {"planos": [{"plano": "Padrão", "mensal": 39.9, "fonte": noticia, "trecho": "Disney+ Padrão custa R$ 39,90 por mês"}],
                "promocoes": [{"plano": "Padrão", "preco": 19.9, "meses": 3, "fonte": noticia,
                               "trecho": "Oferta por tempo limitado: Disney+ Padrão por R$ 19,90 nos 3 primeiros meses"}]}
        self.falso.rotas["/disney-busca"] = (200, json.dumps(fora))
        self.falso.rotas["/noticia"] = (200, "<p>Disney+ Padrão custa R$ 39,90 por mês.</p><p>Oferta por tempo limitado: Disney+ Padrão por R$ 19,90 nos 3 primeiros meses.</p>")
        lida = S.ler_pagina_promo(P.POR_ID["disney"], S.ler())
        self.assertEqual((lida["status"], lida["planos"][0]["onde"], lida["promocoes"][0]["onde"]), ("ok", "127.0.0.1", "127.0.0.1"))
        S.promos_gravar(dict(S.promos_ler(), servicos=dict(S.promos_ler()["servicos"], disney=lida)))
        p = next(x for x in S.promos_estado(S.ler(), disparar=False)["promocoes"] if x["servico"] == "disney")
        self.assertEqual((p["url"], p["onde"], "fonte" in p), (noticia, "127.0.0.1", False), "o toque abre a página onde foi vista")
        self.assertIn(", em 127.0.0.1", P.linha(p["nome"], p))
        self.falso.rotas["/noticia"] = (200, "<p>Disney+ Padrão custa R$ 44,90 por mês.</p>")
        self.assertEqual(S.ler_pagina_promo(P.POR_ID["disney"], S.ler())["status"], "nao_confere", "a página abre sem o preço: não confere")
        # a resposta estragada: fica o motivo de antes
        self.falso.rotas["/paramount-busca"] = (200, "não é JSON")
        self.assertEqual(S.ler_pagina_promo(P.POR_ID["paramount"], S.ler())["status"], "sem_precos")

    def test_1_164_o_anual_parcelado_e_a_pagina_de_fora_sem_preco(self):
        """1.164.1: a página oficial com o anual em 12x e o mensal só no JSON vira promoção (não «não bateram»); a busca
        com a página de fora feita em JavaScript (sem preço nenhum) fica."""
        resposta = {"planos": [IA_PARCELADO["planos"][0], IA_PARCELADO["planos"][2]]}
        Trocar(self, IA_MOCK=False, ia_disponivel=lambda d: True, ia_chamar=lambda *a, **k: {"service_response": {"data": json.dumps(resposta)}})
        self.falso.rotas["/hbo_max"] = (200, PAGINA_PARCELADO)
        lida = S.ler_pagina_promo(P.POR_ID["hbo_max"], S.ler())
        self.assertEqual((lida["status"], [(x["preco"], x["normal"], x["pct"]) for x in lida["promocoes"]]), ("ok", [(17.4, 23.2, 25)]))
        Trocar(self, IA_MOCK=True)
        loja = self.falso.url + "/loja-js"
        self.falso.rotas["/blacknut"] = (200, "<html><body><div id='app'></div></body></html>")
        self.falso.rotas["/blacknut-busca"] = (200, json.dumps({"planos": [], "promocoes": [dict(OFERTA_OPERADORA, fonte=loja)]}))
        self.falso.rotas["/loja-js"] = (200, "<html><body><div id='app'></div><script src='/app.js'></script></body></html>")
        lida = S.ler_pagina_promo(P.POR_ID["blacknut"], S.ler())
        self.assertEqual((lida["status"], [(x["preco"], x["onde"]) for x in lida["promocoes"]]), ("ok", [(17.4, "127.0.0.1")]))
        self.falso.rotas["/loja-js"] = (200, "<p>Plano Controle R$ 49,90/mês</p>")
        self.assertEqual(S.ler_pagina_promo(P.POR_ID["blacknut"], S.ler())["status"], "nao_confere", "a página com preços, sem o da IA: não confere")

    def test_1_70_busca_com_a_ia_de_verdade(self):
        pedidos, resposta = [], {"v": json.dumps(BUSCA_PARAMOUNT)}

        def chamar(tipo, payload, n, timeout=None, pesquisar=False):
            pedidos.append((tipo, payload))
            if isinstance(resposta["v"], Exception):
                raise resposta["v"]
            return {"service_response": {"data": resposta["v"]}}
        Trocar(self, IA_MOCK=False, ia_disponivel=lambda d: True, ia_chamar=chamar)
        d = S.ler()
        d["ajustes"]["ia_entidade"] = "ai_task.casa"
        lida = S.ler_pagina_promo(P.POR_ID["paramount"], d, {"planos": [{"plano": "Essencial", "mensal": 24.9}]})
        self.assertEqual((lida["status"], lida["via"], len(lida["promocoes"])), ("ok", "busca", 1))
        self.assertEqual((pedidos[0][0], pedidos[0][1]["task_name"], pedidos[0][1]["entity_id"]), ("promocoes", "GerencIA: Pesquisar promoções de assinatura na internet", "ai_task.casa"),
                         "a de pesquisar vazia: a de conversar")
        d["ajustes"]["ia_pesquisa"] = "ai_task.pesquisa"  # 1.76.0: a busca na web vai pela IA Para pesquisar na internet
        S.ler_pagina_promo(P.POR_ID["paramount"], d, {"planos": [{"plano": "Essencial", "mensal": 24.9}]})
        self.assertEqual(pedidos[-1][1]["entity_id"], "ai_task.pesquisa")
        d["ajustes"]["ia_pesquisa"] = ""
        self.assertIn("Use a busca na web agora.", pedidos[0][1]["instructions"])
        resposta["v"] = '{"erro": "sem_busca"}'
        self.assertEqual(S.ler_pagina_promo(P.POR_ID["paramount"], d)["status"], "sem_precos", "a IA que não busca na web: o motivo de antes")
        resposta["v"] = S.ErroHA("caiu")
        velho = {"planos": [{"plano": "A", "mensal": 1}]}
        self.assertEqual(S.ler_pagina_promo(P.POR_ID["disney"], d, velho)["planos"], velho["planos"], "não abriu e a busca falhou: os planos de antes")
        del d["ajustes"]["ia_entidade"]
        resposta["v"] = None
        Trocar(self, ia_chamar=lambda *a, **k: {})
        self.assertEqual(S.ler_pagina_promo(P.POR_ID["paramount"], d)["status"], "sem_precos", "a IA sem resposta")

    def test_1_136_promocoes_de_parceiros(self):
        """1.136.0 (o dono: "o app passa a aceitar promoção de parceiro… mostrando onde ela foi vista"; "ou usar a IA se a IA é
        capaz de saber o preço"): uma busca na web só, para as assinaturas dos aparelhos."""
        S._conferir_promos()
        c = S.promos_ler()
        self.assertEqual((c["parceiros"]["status"], c["parceiros"]["promocoes"]), ("sem_busca", []), "a IA simulada sem a página da busca: não busca")
        self.assertEqual(S.promos_estado(S.ler(), disparar=False)["parceiros"], "sem_busca")
        self.falso.rotas["/parceiros"] = (200, json.dumps(PARCEIROS))
        S._conferir_promos(forcar=True, avisar=True)
        est = S.promos_estado(S.ler(), disparar=False)
        self.assertEqual(est["parceiros"], "ok")
        par = [x for x in est["promocoes"] if x.get("parceiro")]
        self.assertEqual(sorted((x["servico"], x["preco"], x.get("onde", ""), x["url"], bool(x.get("busca"))) for x in par),
                         [("disney", 14.95, "Loja Exemplo", "https://loja.exemplo.com.br/disney", False),
                          ("spotify", 5.9, "", "https://www.spotify.com/br-pt/premium/", True)],
                         "a da Netflix é a mesma da página oficial: uma vez só; o toque abre onde a IA viu")
        self.assertTrue(all(x["visto"] == date.today().isoformat() for x in par), "entram como novas")
        self.assertNotIn("fonte", par[0])
        msg = self.av.enviados[-1][1]["message"]
        self.assertIn("• Disney+: R$ 14,95 por mês por 3 meses, em Loja Exemplo", msg)
        # a busca de 3 em 3 dias; a que falhou, depois de 6 horas, com as de antes
        ontem = (date.today() - timedelta(days=1)).isoformat() + "T08:00:00"
        self.assertFalse(S._parceiros_velha(dict(S.promos_ler()["parceiros"], em=ontem)))
        self.assertFalse(S._parceiros_velha({"em": ontem, "status": "sem_busca"}))
        self.assertTrue(S._parceiros_velha({"em": ontem, "status": "erro_ia"}))
        self.assertTrue(S._parceiros_velha(None))
        self.falso.rotas["/parceiros"] = (200, "não é JSON")
        velho = S.promos_ler()["parceiros"]
        r = S.promo_parceiros([P.POR_ID["disney"]], S.ler(), {}, velho)
        self.assertEqual((r["status"], r["promocoes"]), ("erro_ia", velho["promocoes"]))

    def test_1_136_parceiros_com_a_ia_de_verdade(self):
        pedidos, resposta = [], {"v": json.dumps(PARCEIROS)}

        def chamar(tipo, payload, n, timeout=None, pesquisar=False):
            pedidos.append((tipo, payload))
            if isinstance(resposta["v"], Exception):
                raise resposta["v"]
            return {"service_response": {"data": resposta["v"]}}
        Trocar(self, IA_MOCK=False, ia_disponivel=lambda d: True, ia_chamar=chamar)
        d = S.ler()
        d["ajustes"]["ia_pesquisa"] = "ai_task.pesquisa"
        lidas = {"disney": {"planos": [{"plano": "Padrão", "mensal": 29.9}, "x"]}}
        r = S.promo_parceiros([P.POR_ID["disney"], P.POR_ID["netflix"]], d, lidas)
        self.assertEqual((r["status"], [(x["servico"], x["normal"]) for x in r["promocoes"]]), ("ok", [("netflix", 0), ("disney", 29.9)]))
        self.assertEqual((pedidos[0][1]["task_name"], pedidos[0][1]["entity_id"]), ("GerencIA: Pesquisar promoções de parceiros na internet", "ai_task.pesquisa"))
        self.assertIn("Disney+, Netflix.", pedidos[0][1]["instructions"])
        d["ajustes"]["ia_pesquisa"] = ""
        resposta["v"] = '{"erro": "sem_busca"}'
        self.assertEqual(S.promo_parceiros([P.POR_ID["disney"]], d, {})["status"], "sem_busca")
        self.assertNotIn("entity_id", pedidos[-1][1], "sem IA escolhida: a padrão do Home Assistant")
        resposta["v"] = S.ErroHA("caiu")
        self.assertEqual(S.promo_parceiros([P.POR_ID["disney"]], d, {})["status"], "erro_ia")
        Trocar(self, ia_chamar=lambda *a, **k: {})
        self.assertEqual(S.promo_parceiros([P.POR_ID["disney"]], d, {})["status"], "erro_ia", "a IA sem resposta")

    def test_a_ia_so_le_a_pagina_que_mudou(self):
        S._conferir_promos()
        with mock.patch.object(P, "simulados", wraps=P.simulados) as sim:
            S._conferir_promos()
            self.assertEqual(sim.call_count, 0, "lidas hoje: nem abre")
            S._conferir_promos(forcar=True)
            self.assertEqual(sim.call_count, 0, "abriu de novo, mas os preços são os mesmos: sem a IA")
            self.falso.rotas["/netflix"] = (200, PAGINA_PROMO.replace("R$ 9,90", "R$ 8,90"))
            S._conferir_promos(forcar=True)
            self.assertEqual(sim.call_count, 1, "a página mudou: a IA lê")
        self.assertEqual(S.promos_estado(S.ler(), disparar=False)["promocoes"][0]["preco"], 8.9)
        with mock.patch.object(P, "simulados", side_effect=ValueError("caiu")):
            self.falso.rotas["/netflix"] = (200, PAGINA_PROMO.replace("R$ 9,90", "R$ 7,90"))
            S._conferir_promos(forcar=True)
        lidas = S.promos_ler()["servicos"]
        self.assertEqual((lidas["netflix"]["status"], lidas["netflix"]["planos"]), ("erro_ia", [{"plano": "Padrão", "mensal": 29.9}]),
                         "a IA falhou: guarda os preços de sempre")
        with mock.patch.object(P, "simulados", return_value={"planos": [{"plano": "X", "mensal": 5, "trecho": "não está"}]}):
            self.falso.rotas["/netflix"] = (200, PAGINA_PROMO.replace("R$ 9,90", "R$ 6,90"))
            S._conferir_promos(forcar=True)
        self.assertEqual(S.promos_ler()["servicos"]["netflix"]["status"], "nao_confere")

    def test_ia_de_verdade(self):
        pedidos = []

        def chamar(tipo, payload, n, timeout=None, pesquisar=False):
            pedidos.append((tipo, payload))
            return {"service_response": {"data": json.dumps(P.simulados(P.texto_pagina(PAGINA_PROMO)))}}
        Trocar(self, IA_MOCK=False, ia_disponivel=lambda d: True, ia_chamar=chamar)
        d = S.ler()
        d["ajustes"]["ia_entidade"] = "ai_task.casa"
        lida = S.ler_pagina_promo(P.POR_ID["netflix"], d)
        self.assertEqual((lida["status"], len(lida["promocoes"])), ("ok", 1))
        self.assertEqual((pedidos[0][0], pedidos[0][1]["task_name"], pedidos[0][1]["entity_id"]), ("promocoes", "GerencIA: Ler promoções de assinatura de um site", "ai_task.casa"))
        Trocar(self, ia_chamar=lambda *a, **k: {})
        self.assertEqual(S.ler_pagina_promo(P.POR_ID["netflix"], d)["status"], "erro_ia", "a IA sem resposta")
        Trocar(self, ia_disponivel=lambda d: False)
        self.assertEqual(S.ler_pagina_promo(P.POR_ID["netflix"], d, {"planos": [{"plano": "A", "mensal": 1}]}),
                         {"em": mock.ANY, "status": "sem_ia", "planos": [{"plano": "A", "mensal": 1}], "promocoes": []}, "sem IA, nem abre a página")

    def test_desligado_sem_ia(self):
        for aj in ({"ia": False},):
            d = S.ler()
            d["ajustes"].update(aj)
            S.salvar(d)
            self.assertEqual(S.promos_estado(S.ler()), {"ligado": False}, aj)
            self.assertEqual(S.promos_recentes(S.ler()), [])
            self.assertEqual(S.avisar_promos(S.ler()), 0)
            self.assertFalse(S.promos_vez(S.ler()))
            S._conferir_promos()
            self.assertEqual(S.promos_ler(), {}, "nem confere")
            d = S.ler()
            d["ajustes"].update(ia=True)
            S.salvar(d)
        d = S.ler()
        d["ajustes"]["dicas"] = False
        S.salvar(d)
        self.assertTrue(S.promos_estado(S.ler(), disparar=False)["ligado"], "1.64.2: não dependem das Dicas de economia")

    def test_sem_aviso_ligado_so_anota_e_quem_nao_tem_celular(self):
        d = S.ler()
        d["ajustes"]["op_aviso"] = False
        S.salvar(d)
        S._conferir_promos(avisar=True)
        self.assertEqual(self.av.enviados, [])
        self.assertEqual(len(S.promos_ler()["avisadas"]), 1, "anotada: ligando depois, não chega a antiga")
        Trocar(self, _celulares_de=lambda para: (_ for _ in ()).throw(RuntimeError("sem HA")))
        c = S.promos_ler()
        c["avisadas"] = {}
        S.promos_gravar(c)
        d["ajustes"]["op_aviso"] = True
        S.salvar(d)
        self.assertEqual(S.avisar_promos(S.ler()), 0, "sem ver as pessoas: tenta de novo depois")

    def test_no_horario_e_a_cada_tantos_dias_das_oportunidades(self):
        """1.64.2: com o Avisar no celular das oportunidades, no Horário, a cada tantos dias (A cada)."""
        chamadas = []
        Trocar(self, iniciar_promos=lambda **k: chamadas.append(k) or True, hora_do_aviso_oport=lambda d, agora=None: True)
        self.assertTrue(S.promos_vez(S.ler()))
        self.assertEqual(chamadas, [{"forcar": True, "avisar": True}], "lê as páginas de novo e avisa")
        c = S.promos_ler()
        c["dia"] = date.today().isoformat()
        S.promos_gravar(c)
        self.assertFalse(S.promos_vez(S.ler()), "hoje já foi")
        d = S.ler()
        d["ajustes"]["op_dias"] = 3
        S.salvar(d)
        c["dia"] = (date.today() - timedelta(days=2)).isoformat()
        S.promos_gravar(c)
        self.assertFalse(S.promos_vez(S.ler()), "a cada 3 dias: há 2, ainda não")
        c["dia"] = (date.today() - timedelta(days=3)).isoformat()
        S.promos_gravar(c)
        self.assertTrue(S.promos_vez(S.ler()))
        Trocar(self, hora_do_aviso_oport=lambda d, agora=None: False)
        c["dia"] = ""
        S.promos_gravar(c)
        self.assertFalse(S.promos_vez(S.ler()), "antes do horário")
        Trocar(self, hora_do_aviso_oport=lambda d, agora=None: True)
        d["ajustes"]["op_aviso"] = False
        S.salvar(d)
        self.assertFalse(S.promos_vez(S.ler()), "sem o aviso das oportunidades, só quando alguém olha")

    def test_iniciar_e_velhas(self):
        S._promos_conferindo.set()
        self.assertFalse(S.iniciar_promos(), "já está conferindo")
        S._promos_conferindo.clear()
        self.assertTrue(S.iniciar_promos(esperar=True))
        self.assertFalse(S._promos_conferindo.is_set())
        self.assertTrue(S._promo_velha(None))
        self.assertTrue(S._promo_velha({"em": S.agora_iso(), "status": "ok"}, forcar=True))
        self.assertFalse(S._promo_velha({"em": S.agora_iso(), "status": "ok"}))
        self.assertTrue(S._promo_velha({"em": "2020-01-01T10:00:00", "status": "ok"}))
        self.assertFalse(S._promo_velha({"em": S.agora_iso(), "status": "sem_acesso"}), "o erro espera 6 horas")
        self.assertTrue(S._promo_velha({"em": "2020-01-01T10:00:00", "status": "sem_acesso"}))
        ontem = (date.today() - timedelta(days=1)).isoformat() + "T10:00:00"
        self.assertTrue(S._promo_velha({"em": ontem, "status": "ok"}), "todo dia: a de ontem")
        self.assertFalse(S._promo_velha({"em": ontem, "status": "ok"}, dias=3), "a cada 3 dias: a de ontem ainda vale")
        self.assertTrue(S._promo_velha({"em": "x", "status": "ok"}))
        est = S.promos_estado(S.ler())
        self.assertTrue(est["ligado"])
        with open(S.PROMOS_ARQ, "w") as f:
            f.write("[]")
        self.assertEqual(S.promos_ler(), {})

    def test_os_aparelhos_do_inventaria(self):
        Trocar(self, promos_aparelhos=APARELHOS_DE_VERDADE)
        d = S.ler()
        S._aparelhos.update(em=0.0)
        with mock.patch.object(S.BENS, "ler", return_value={"itens": [{"nome": "Xbox Series S"}]}) as ler:
            self.assertEqual(S.promos_aparelhos(d), ({"xbox": ["Xbox Series S"]}, True))
            self.assertEqual(ler.call_args.kwargs, {"guardar": False}, "1.64.1: sem trocar o que os Bens da casa guardaram")
            self.assertEqual(S.promos_aparelhos(d), ({"xbox": ["Xbox Series S"]}, True))
            self.assertEqual(ler.call_count, 1, "guardados por 10 minutos")
        S._aparelhos.update(em=0.0)
        with mock.patch.object(S.BENS, "ler", side_effect=RuntimeError("sem InventarIA")):
            self.assertEqual(S.promos_aparelhos(d), ({}, False))
        S._aparelhos.update(em=0.0)
        d["ajustes"]["bens"] = False
        self.assertEqual(S.promos_aparelhos(d), ({}, False), "Somar os bens desligado: sem o InventarIA")

    def test_erro_ao_conferir_nao_derruba(self):
        Trocar(self, ler=lambda: (_ for _ in ()).throw(RuntimeError("disco")))
        S._conferir_promos(avisar=True)
        self.assertFalse(S._promos_conferindo.is_set())


class TestRota(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.srv = Servidor()

    @classmethod
    def tearDownClass(cls):
        cls.srv.parar()

    def test_estado_e_conferir(self):
        st, _, r = self.srv.get("/api/promocoes")
        self.assertEqual((st, r["ligado"]), (200, True))
        self.assertEqual(len(r["servicos"]), len(P.CATALOGO), "sem o InventarIA, todas")
        st, _, r = self.srv.post("/api/promocoes/conferir", {})
        self.assertEqual(st, 200)
        self.assertIn("conferindo", r)
