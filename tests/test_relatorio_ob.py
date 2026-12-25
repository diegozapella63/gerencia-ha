"""1.143.0: o Relatório de oportunidades e benefícios (o dono: "dom mesmo jeito que temos o relatório de patrimonio, quero
um relatório de oportunidades e beneficios"): os dados, a página, a parte que a tela mostra e o PDF, com uma casa inventada."""
import html
import json
import re
import unittest
from datetime import date, datetime, timedelta

from tests.base import importar_servidor, ler_pdf
S = importar_servidor()


def casa(hoje=None):
    """Ana e Beto: dois bancos, um clube por assinatura, quatro benefícios (um vencido), um programa de milhas, duas metas,
    cinco ofertas de investimento, duas promoções e uma dica. Tudo inventado."""
    d = S.vazio()
    hoje = hoje or date.today()
    d["indices"].update({"cdi": 14.9, "selic": 15.0, "ipca": 4.6})
    d["bancos"] = [{"id": "b1", "nome": "Banco Sol", "contas": [{"id": "k1", "pessoa": "Ana", "cartao": True, "fechamento": 5, "vencimento": 12,
                     "nivel": "Prata", "cartao_nivel": "Black", "meta_nivel": "Ouro", "meta_valor": 50000}]},
                   {"id": "b2", "nome": "Banco Lua", "contas": [{"id": "k2", "pessoa": "Beto", "cartao": True, "fechamento": 3, "vencimento": 10}]}]
    d["investimentos"] = [{"id": "i1", "nome": "CDB Sol", "banco": "b1", "conta": "k1", "tipo": "cdb", "indexador": "cdi_pct", "taxa": 102,
                           "valor": 32000, "data_valor": hoje.isoformat(), "liquidez": "diaria"}]
    d["recorrencias"] = [{"id": "r1", "descricao": "Clube Lua", "tipo": "despesa", "valor": 39.9, "dia": 10, "freq": "mensal",
                          "inicio": (hoje - timedelta(days=200)).isoformat()[:7], "categoria": ""}]
    d["beneficios"] = [
        {"id": "x1", "nome": "Sala VIP", "origem": "conta:k1", "tipo": "contagem", "total": 4, "renova": "ano", "desde": "2026-01-01",
         "usos": [{"id": "u1", "data": hoje.isoformat(), "qtd": 1}], "descricao": "Acesso às salas VIP dos aeroportos, com um acompanhante."},
        {"id": "x2", "nome": "Crédito no app de corrida", "origem": "conta:k1", "tipo": "saldo", "total": 50, "moeda": "BRL", "renova": "mes",
         "desde": hoje.replace(day=1).isoformat(), "usos": [{"id": "u2", "data": hoje.isoformat(), "qtd": 18.5}]},
        {"id": "x3", "nome": "Frete grátis", "origem": "fixo:r1", "tipo": "vantagem", "renova": "nunca", "descricao": "Entregas sem frete nas lojas do clube."},
        {"id": "x4", "nome": "Cupom vencido", "origem": "", "tipo": "saldo", "total": 20, "renova": "nunca", "validade": (hoje - timedelta(days=3)).isoformat()},
        {"id": "m1", "tipo": "milhas", "nome": "Voa Mais", "pessoa": "Ana", "saldo": 42300, "saldo_em": hoje.isoformat(), "nivel": "Prata",
         "proximo": {"nivel": "Ouro", "pede": 30000, "tem": 18400, "unidade": "milhas"},
         "vencem": [{"qtd": 5000, "data": (hoje + timedelta(days=40)).isoformat()}], "usos": []}]
    d["metas"] = [{"id": "g1", "origem": "conta:k2", "tipo": "gasto", "valor": 3000, "ganha": "Sala VIP ilimitada", "cartoes": ["credito"]},
                  {"id": "g2", "origem": "fixo:r1", "tipo": "plano", "valor": 59.9, "ganha": "Frete grátis em tudo", "plano": "Clube Lua Mais"}]
    ops = [{"id": "t1", "nome": "Tesouro IPCA+ 2032", "indexador": "ipca_mais", "taxa": 7.62, "vencimento": "2032-08-15", "origem": "tesouro"},
           {"id": "t2", "nome": "Tesouro Prefixado 2029", "indexador": "pre", "taxa": 13.4, "vencimento": "2029-01-01", "origem": "tesouro"},
           {"id": "t3", "nome": "Tesouro Selic 2031", "indexador": "selic_mais", "taxa": 0.08, "vencimento": "2031-03-01", "origem": "tesouro"},
           {"id": "p1", "nome": "CDB Banco Sol", "indexador": "cdi_pct", "taxa": 110, "origem": "pagina", "fonte": "Banco Sol", "liquidez": "diaria"},
           {"id": "p2", "nome": "LCI Banco Lua", "indexador": "cdi_pct", "taxa": 95, "origem": "pagina", "fonte": "Banco Lua", "isento": True,
            "vencimento": (hoje + timedelta(days=400)).isoformat()}]
    ins = {"avaliadas": S.oportunidades.avaliar(ops, d), "tesouro_dia": hoje.isoformat(), "ia": True,
           "promos": [{"nome": "Cine Mais", "plano": "Padrão", "preco": 9.9, "meses": 3, "normal": 29.9, "ate": (hoje + timedelta(days=9)).isoformat()},
                      {"nome": "Som Livre", "plano": "Individual", "preco": 11.9, "meses": 1, "normal": 21.9, "onde": "Loja Vento"}],
           "dicas": [{"nome": "Nuvem Casa", "valor": 32.5, "preco_anual": 325, "real": 41.2, "conferido": hoje.isoformat()}]}
    return d, ins


NADA = {"avaliadas": [], "tesouro_dia": "", "promos": [], "dicas": [], "ia": True}


def textos(pdf):
    return [t for p in ler_pdf(pdf) for t in p]


class TestDados(unittest.TestCase):
    def test_tudo(self):
        d, ins = casa(date(2026, 12, 6))
        r = S.dados_relatorio_ob(d, insumos=ins, agora=datetime(2026, 12, 6, 9, 5))
        self.assertEqual(r["gerado"], "06/12/2026 às 09:05")
        self.assertEqual([s["titulo"] for s in r["secoes"]], ["Benefícios", "Milhas", "Para ganhar mais", "Pós-fixado", "Prefixado", "IPCA+",
                                                               "Assinaturas em promoção", "Dicas de economia"])
        ben = r["secoes"][0]
        self.assertEqual(ben["colunas"], ["Benefício", "De onde", "Período", "O que resta"])
        self.assertEqual([l["nome"] for l in ben["linhas"]], ["Crédito no app de corrida", "Sala VIP", "Frete grátis"], "o vencido fica de fora")
        credito = ben["linhas"][0]
        self.assertEqual((credito["valor"], credito["valor_sub"], credito["pct"]), ("restam R$ 31,50", "de R$ 50", 37.0), "a barra: o que já foi usado")
        self.assertEqual(credito["c1"], "Banco Sol · Ana · Black")
        self.assertEqual(ben["linhas"][2]["c1"], "Clube Lua", "o fixo de onde vem")
        self.assertIn("1 benefício encerrado ficou de fora", r["notas"][0])
        mil = r["secoes"][1]["linhas"][0]
        self.assertEqual((mil["nome"], mil["c1"], mil["valor"], mil["sub"]), ("Voa Mais · Ana", "Prata", "42.300", "Ouro: faltam 11.600 milhas"))
        metas = r["secoes"][2]["linhas"]
        self.assertEqual([m["valor"] for m in metas], ["faltam R$ 18.000", "faltam 11.600", "+R$ 20,00 por mês", "Sem como saber"],
                         "o nível do banco e o das milhas entram, como no Para ganhar mais da tela")
        pos = r["secoes"][3]
        self.assertEqual([l["nome"] for l in pos["linhas"]], ["LCI Banco Lua", "CDB Banco Sol", "Tesouro Selic 2031"], "o que mais rende primeiro")
        self.assertEqual((pos["linhas"][0]["tag"], pos["linhas"][0]["c2"]), ("Melhor que os seus", "como CDB de 115,2% do CDI"))
        promo = r["secoes"][6]["linhas"]
        self.assertEqual((promo[0]["valor"], promo[0]["c2"]), ("R$ 9,90", "R$ 29,90 por mês"))
        self.assertIn("em Loja Vento", promo[1]["sub"], "onde a promoção foi vista")
        self.assertEqual(r["secoes"][7]["linhas"][0]["valor"], "R$ 41")
        self.assertEqual(dict(r["resumo"])["Saldo para usar"], "R$ 31,50")
        self.assertEqual(dict(r["resumo"])["Metas que já dão"], "0 de 4")
        self.assertEqual(r["contagem"], "3 benefícios · 1 programa de milhas · 4 metas · 5 ofertas de investimento · 2 promoções")

    def test_so_beneficios_ou_so_oportunidades(self):
        d, ins = casa()
        self.assertEqual([s["titulo"] for s in S.dados_relatorio_ob(d, "beneficios", insumos=ins)["secoes"]], ["Benefícios", "Milhas", "Para ganhar mais"])
        r = S.dados_relatorio_ob(d, "oportunidades", insumos=ins)
        self.assertEqual([s["titulo"] for s in r["secoes"]], ["Pós-fixado", "Prefixado", "IPCA+", "Assinaturas em promoção", "Dicas de economia"])
        self.assertNotIn("Benefícios", dict(r["resumo"]))
        self.assertEqual(S.dados_relatorio_ob(d, "<script>", insumos=ins)["mostrar"], "tudo", "o que não vale é Tudo")

    def test_vazio(self):
        r = S.dados_relatorio_ob(S.vazio(), insumos=NADA)
        self.assertEqual((r["secoes"], r["contagem"], r["resumo"]), ([], "", []))
        self.assertEqual(r["vazio"], "Nenhum benefício nem oportunidade. Cadastre em Mais › Benefícios.")
        self.assertTrue(S.dados_relatorio_ob(S.vazio(), "beneficios", insumos=NADA)["vazio"])
        self.assertTrue(S.dados_relatorio_ob(S.vazio(), "oportunidades", insumos=NADA)["vazio"])
        sem_ia = S.dados_relatorio_ob(S.vazio(), insumos=dict(NADA, ia=False))
        self.assertTrue(any("IA" in n for n in sem_ia["notas"]), "sem a IA, diz que as promoções e as dicas ficam de fora")

    def test_insumos_do_que_a_tela_mostra(self):
        d = S.vazio()
        i = S.insumos_ob(d)
        self.assertEqual(set(i), {"avaliadas", "tesouro_dia", "promos", "dicas", "ia"})
        self.assertIsInstance(i["avaliadas"], list)

    def test_nome_do_arquivo(self):
        hoje = date.today().isoformat()
        self.assertEqual(S.nome_relatorio_ob("tudo"), f"oportunidades-{hoje}.pdf")
        self.assertEqual(S.nome_relatorio_ob("beneficios"), f"oportunidades-{hoje}-beneficios.pdf")
        self.assertEqual(S.nome_relatorio_ob("oportunidades"), f"oportunidades-{hoje}-oportunidades.pdf")
        self.assertEqual(S.nome_relatorio_ob('x"\r\nSet-Cookie: a=1'), f"oportunidades-{hoje}.pdf", "nada do pedido entra no nome")


class TestPaginaEPdf(unittest.TestCase):
    def test_pagina(self):
        d, ins = casa()
        h = S.gerar_relatorio_ob(d, "escuro", "oportunidades", insumos=ins).decode()
        self.assertIn('<html lang="pt-BR" data-theme="dark">', h)
        self.assertIn('<span class="wm">Gerenc<b>IA</b></span> · finanças</div><h1>Relatório</h1>', h)  # 1.173.2: só Relatório
        self.assertRegex(h, r"<p>Só as oportunidades · 5 ofertas de investimento · 2 promoções · \d\d/\d\d/\d{4} às \d\d:\d\d</p>")
        self.assertIn('href="relatorio-oportunidades?mostrar=tudo&tema=escuro"', h)
        self.assertIn("class=on aria-current=page>Oportunidades</a>", h)
        self.assertIn(f'href="relatorio-oportunidades.pdf?mostrar=oportunidades" download="oportunidades-{date.today().isoformat()}-oportunidades.pdf"', h)
        self.assertIn("LCI Banco Lua", h)
        self.assertNotIn("Sala VIP", h)
        self.assertIn('<footer class="marca">', h)
        self.assertEqual(h.count(" às "), 1)

    def test_parte_que_a_tela_mostra(self):
        d, ins = casa()
        h = S.gerar_relatorio_ob(d, "claro", "beneficios", parte=True, insumos=ins).decode()
        self.assertTrue(h.startswith("<style>:host"), "só a parte, sem a página: a tela põe num Shadow DOM")
        self.assertNotIn("<html", h)
        esc = json.loads(html.unescape(re.search(r'data-escolhas="([^"]+)"', h).group(1)))
        self.assertEqual(esc, {"mostrar": "beneficios", "pdf": f"oportunidades-{date.today().isoformat()}-beneficios.pdf",
                               "cartoes": ["o_resumo", "beneficios", "milhas", "metas"]}, "1.199.0: os cartões, para a Ordem dos cartões")
        self.assertIn("Sala VIP", h)
        self.assertIn('<span class=obar aria-hidden=true><i style="width:37.0%"></i></span>', h, "a barra do que já foi usado")
        self.assertNotIn("<small></small>", h)
        self.assertNotIn('class="filtro"', h)

    def test_o_r_cifrao_preso_ao_numero(self):
        """1.192.0: nas três páginas, o R$ não fica sozinho no fim da linha; o PDF e o texto das ferramentas seguem com o espaço comum."""
        d, ins = casa()
        for nome, h in (("oportunidades", S.gerar_relatorio_ob(d, None, "tudo", insumos=ins)), ("patrimônio", S.gerar_relatorio(d)), ("financeiro", S.gerar_relatorio_graficos(d))):
            h = h.decode()
            self.assertNotRegex(h, r"R\$ \d", nome)
            if nome != "patrimônio":
                self.assertRegex(h, "R\\$\u00a0\\d", nome)
        self.assertNotIn("\u00a0", json.dumps(S.dados_relatorio_ob(d, insumos=ins), ensure_ascii=False))

    def test_pagina_vazia(self):
        h = S.gerar_relatorio_ob(S.vazio(), None, "tudo", insumos=NADA).decode()
        self.assertIn('<p class="vazio">Nenhum benefício nem oportunidade. Cadastre em Mais › Benefícios.</p>', h)

    def test_pdf(self):
        d, ins = casa()
        pdf = S.gerar_relatorio_ob_pdf(d, "tudo", insumos=ins)
        self.assertTrue(pdf.startswith(b"%PDF-1.4") and pdf.endswith(b"%%EOF\n"))
        t = textos(pdf)
        self.assertNotIn("Relatório de oportunidades e benefícios", t)
        for x in ("Relatório", "Benefícios", "Sala VIP", "Voa Mais · Ana", "LCI Banco Lua",
                  "Cine Mais", "Nuvem Casa", "Melhor que os seus"):
            self.assertIn(x, t)
        self.assertTrue(any("Correr" in x for x in t), "a marca no pé de cada página")
        so = textos(S.gerar_relatorio_ob_pdf(d, "beneficios", insumos=ins))
        self.assertTrue(any(x.startswith("Só os benefícios · ") for x in so))
        self.assertNotIn("LCI Banco Lua", so)
        vazio = textos(S.gerar_relatorio_ob_pdf(S.vazio(), insumos=NADA))
        self.assertIn("Nenhum benefício nem oportunidade. Cadastre em Mais › Benefícios.", vazio)

    def test_pdf_com_muitas_linhas_quebra_a_pagina(self):
        d, ins = casa()
        d["beneficios"] += [{"id": f"y{i}", "nome": f"Benefício {i}", "origem": "conta:k1", "tipo": "vantagem", "renova": "nunca"} for i in range(40)]
        pags = ler_pdf(S.gerar_relatorio_ob_pdf(d, "tudo", insumos=ins))
        self.assertGreater(len(pags), 1)
        self.assertIn("Benefício 39", [t for p in pags for t in p])


if __name__ == "__main__":
    unittest.main()


class TestResumoComIcones1155(unittest.TestCase):
    """1.155.0 (o dono: "faltou uns icones nesses cards de resumo, de todos os apps"; "o mesmo vale para resumos dos
    relatórios, para todos os apps"; o PADROES.md, «Os números do resumo» e «Quantos de quantos»): cada número do resumo
    com o ícone e o nome em cima e o número embaixo; o que conta quantos de um total, com o anel."""
    QUADRO = r'<div(?: class="com-anel")?><span class="hic"><svg class="i"[^>]*>.*?</svg></span><span class="rt">([^<]+)</span><b>([^<]+)</b>'

    def test_oportunidades_e_beneficios(self):
        d, ins = casa()
        r = S.dados_relatorio_ob(d, insumos=ins)
        h = S.gerar_relatorio_ob(d, "claro", "tudo", parte=True, insumos=ins).decode()
        achados = re.findall(self.QUADRO, h)
        self.assertEqual([n for n, _ in achados], [n for n, _ in r["resumo"]], "um quadro com ícone para cada número")
        self.assertEqual(dict(achados)["Metas que já dão"], "0", "o número, e o «de 4» no anel")
        self.assertIn('<span class="anel" role="img" aria-label="0 de 4">', h)
        self.assertIn("<b>0/4</b></span></div>", h)
        self.assertEqual(h.count('class="com-anel"'), 1, "o anel só no que conta quantos de quantos")

    def test_patrimonio(self):
        h = S.gerar_relatorio(S.vazio(), "claro").decode()
        self.assertEqual([n for n, _ in re.findall(self.QUADRO, h)], ["Patrimônio"], "1.192.0: sem o De terceiros R$ 0,00")
        self.assertIn(S.svg_rel("wallet"), h, "o Patrimônio com a carteira")
        self.assertNotIn('class="anel', h)

    def test_o_quadro(self):
        todos = S.quadro_resumo("Metas que já dão", "4 de 4")
        self.assertIn('<span class="anel ok" role="img" aria-label="4 de 4">', todos, "verde com todas")
        self.assertNotIn("stroke-dasharray", S.quadro_resumo("Metas que já dão", "0 de 3"), "sem nenhuma, só o fundo")
        self.assertIn('class="anel longo"', S.quadro_resumo("Metas que já dão", "12 de 100"), "a letra menor com mais de 5 letras")
        self.assertIn('class="anel ok"', S.quadro_resumo("X", "0 de 0"), "sem nenhuma, nada falta")
        self.assertIn("<b class=longo>", S.quadro_resumo("Patrimônio", "R$\u00a01.218.500,00"), "um milhão cabe no cartão do celular")
        self.assertIn("<b>R$", S.quadro_resumo("Patrimônio", "R$\u00a0999.999,99"))
        estranho = S.quadro_resumo("<b>", "<script>")
        self.assertIn('<span class="rt">&lt;b&gt;</span><b>&lt;script&gt;</b>', estranho)
        self.assertIn(S.svg_rel("trend"), estranho, "um nome sem ícone próprio fica com o de sempre")

    def test_o_visual(self):
        css = S.CSS_RELATORIO
        self.assertIn(".resumo div{display:grid;grid-template-columns:30px minmax(0,1fr);", css)
        self.assertIn(".resumo div > b{grid-column:1/-1;", css, "o número na largura toda, embaixo")
        self.assertIn(".resumo .com-anel > .anel{grid-column:3;grid-row:2}", css, "o anel ao lado do número")
        self.assertIn(".anel{position:relative;width:44px;height:44px;", css)
