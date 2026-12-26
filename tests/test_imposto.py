"""1.206.0 (GE-N03, o dono: "e depois todas do gerencia"): os gastos que abatem no Imposto de renda (imposto.py), o cartão do
Relatório › Financeiro, na página e no PDF, e as ferramentas do CorrerIA. Gente, lugares e números inventados."""
import json
import os
import unittest
from datetime import date

from tests.base import importar_servidor, ler_pdf
S = importar_servidor()
import ferramentas as F  # noqa: E402
import imposto as I  # noqa: E402

HOJE = date(2026, 11, 10)
CPF, CNPJ, NOVO = "52998224725", "11222333000181", "12ABC34501DE35"


def l(id, desc, valor, data, cat, ir=None, pago=True, **mais):
    return dict({"id": id, "tipo": "despesa", "descricao": desc, "valor": valor, "data": data, "categoria": cat, "conta": "", "pago": pago},
                **({"ir": ir} if ir is not None else {}), **mais)


def gasto(quem, doc="", **mais):
    return dict({"quem": quem, "doc": doc}, **mais)


def casa(*lancs, fixos=(), ano=None):
    d = S.vazio()
    d["lancamentos"] = list(lancs)
    d["recorrencias"] = list(fixos)
    return d


ESCOLA = {"id": "r-esc", "tipo": "despesa", "descricao": "Escola Aurora", "valor": 500, "categoria": "c-educacao", "conta": "", "dia": 5,
          "inicio": "2026-01", "fim": None, "ir": gasto("Davi", CNPJ)}


def mes(m, valor=500, **mais):
    return l(f"e{m}", "Escola Aurora", valor, f"2026-{m:02d}-05", "c-educacao", recorrencia="r-esc", competencia=f"2026-{m:02d}", **mais)


class TestConta(unittest.TestCase):
    def test_a_categoria_que_abate(self):
        for cat, quer in (({"id": "c-saude", "nome": "Bem-estar"}, "saude"), ({"id": "c-educacao", "nome": "x"}, "educacao"),
                          ({"id": "c-1", "nome": "Médicos"}, "saude"), ({"id": "c-2", "nome": "Creche do Davi"}, "educacao"),
                          ({"id": "c-3", "nome": "Medicamentos"}, ""), ({"id": "c-4", "nome": "Mercado"}, ""),
                          ({"id": "c-5", "nome": "Educação", "tipo": "receita"}, ""), (None, "")):
            self.assertEqual(I.tipo(cat), quer, cat)

    def test_o_cpf_e_o_cnpj(self):
        for texto, quer in (("529.982.247-25", CPF), ("52998224724", ""), ("111.111.111-11", ""), ("11.222.333/0001-81", CNPJ),
                            ("11222333000182", ""), ("12.abc.345/01de-35", NOVO), ("12ABC34501DE36", ""), ("123", ""), (None, "")):
            self.assertEqual(I.ler_doc(texto), quer, texto)
        self.assertEqual([I.doc_escrito(x) for x in (CPF, NOVO, "")], ["529.982.247-25", "12.ABC.345/01DE-35", ""])

    def test_por_pessoa(self):
        d = casa(l("a", "Dentista Lume", 300, "2026-03-10", "c-saude", gasto("Ana", CPF)),
                 l("b", "Dentista Lume", 200, "2026-04-10", "c-saude", gasto("ana", CPF)),
                 l("c", "Consulta", 400, "2026-05-10", "c-saude", gasto("Beto", volta=150)),
                 l("n1", "Consulta", 90, "2026-05-11", "c-saude"),  # não marcado
                 l("n2", "Consulta", 90, "2026-12-11", "c-saude", gasto("Beto")),  # de um dia que não chegou
                 l("n3", "Consulta", 90, "2026-05-11", "c-saude", gasto("Beto"), pago=False),
                 l("n4", "Consulta", 90, "2026-05-11", "c-saude", gasto("Beto"), pulado=True),
                 l("n5", "Consulta", 90, "2026-05-11", "c-saude", gasto("Beto", volta=90)),  # voltou tudo
                 l("n6", "Mercado", 90, "2026-05-11", "c-mercado", gasto("Beto")),  # mudou de categoria
                 l("n7", "Consulta", 90, "sem data", "c-saude", gasto("Beto")),
                 *[mes(m) for m in range(1, 9)], mes(9, ir=False), mes(10, valor=80, ir=gasto("", "")), fixos=[ESCOLA])
        d["lancamentos"][-2]["ir"] = None  # este mês do fixo não abate
        r = I.resumo(d, HOJE)
        self.assertEqual((r["ano"], r["anos"]), (2026, [2026]))
        self.assertEqual([(p["nome"], p["saude"]["total"], p["educacao"]["total"], p["educacao"]["abate"], p["educacao"]["falta"], p["abate"]) for p in r["pessoas"]],
                         [("Ana", 500, 0, 0, I.LIMITE, 500), ("Beto", 250, 0, 0, I.LIMITE, 250), ("Davi", 0, 4000, I.LIMITE, 0, I.LIMITE),
                          ("Falta dizer de quem", 0, 80, 80, 3481.5, 80)])
        self.assertEqual(r["pessoas"][0]["saude"]["itens"], [{"nome": "Dentista Lume", "doc": CPF, "valor": 500}], "o mesmo CPF, uma linha")
        self.assertEqual((r["sem_doc"], r["abate"]), (["Consulta", "Escola Aurora"], round(830 + I.LIMITE, 2)))
        self.assertEqual(I.linhas(r)[:2] + I.linhas(r)[-1:], [("pessoa", "Ana", "", "R$ 500,00"), ("item", "Dentista Lume", "Saúde · 529.982.247-25", "R$ 500,00"),
                                                              ("nota", "Educação: faltam R$ 3.481,50 para o limite.", "", "")])
        self.assertIn(("nota", "Educação: abate até R$ 3.561,50, o limite por pessoa.", "", ""), I.linhas(r))
        self.assertIn(("item", "Consulta", "Saúde · falta o CPF ou CNPJ", "R$ 250,00"), I.linhas(r))

    def test_o_ano(self):
        d = casa(l("a", "Dentista", 300, "2025-03-10", "c-saude", gasto("Ana")), l("b", "Dentista", 100, "2026-01-10", "c-saude", gasto("Ana")))
        self.assertEqual([I.resumo(d, h)["ano"] for h in (date(2026, 2, 1), date(2026, 5, 31), date(2026, 6, 1), date(2027, 1, 2))], [2025, 2025, 2026, 2026])
        self.assertEqual([I.resumo(d, HOJE, a)["ano"] for a in (2025, 2019, None)], [2025, 2026, 2026])
        self.assertEqual(I.resumo(casa(d["lancamentos"][0]), HOJE)["ano"], 2025, "só há um ano")
        self.assertIsNone(I.resumo(casa(), HOJE))


class TestRelatorio(unittest.TestCase):
    def setUp(self):
        self.hoje = date.today()
        a = self.hoje.year - 1
        self.d = casa(l("a", "Dentista <Lume>", 300, f"{a}-03-10", "c-saude", gasto("Ana", CPF)), l("b", "Escola Aurora", 700, f"{a}-04-10", "c-educacao", gasto("Davi")),
                      l("c", "Consulta", 250, f"{self.hoje.year}-01-01", "c-saude", gasto("Beto")))
        self.a = a

    def test_na_pagina_e_no_pdf(self):
        h = S.gerar_relatorio_graficos(self.d, parte=True, ano_ir=self.a).decode().replace("\u00a0", " ")
        self.assertIn(f"Imposto de renda {self.a + 1}</span>", h)
        self.assertIn("<td>Dentista &lt;Lume&gt;<small>Saúde · 529.982.247-25</small></td><td class=n>R$ 300,00</td>", h)
        self.assertIn(f'href="{I.PAGINA}" target="_blank" rel="noopener"', h)
        self.assertIn("a regra dos gastos de 2025", h)
        self.assertNotIn("Beto", h)
        esc = json.loads(h.split('data-escolhas="')[1].split('"')[0].replace("&quot;", '"'))
        self.assertEqual((esc["ano_ir"], esc["anos_ir"], "imposto" in esc["cartoes"]), (self.a, [self.a + 1, self.a], True))
        tx = [t for pg in ler_pdf(S.gerar_relatorio_graficos_pdf(self.d, ano_ir=self.a)) for t in pg]
        tx = [t.replace("\u00a0", " ") for t in tx]
        for t in (f"Imposto de renda {self.a + 1}", "Dentista <Lume>", "Saúde · 529.982.247-25", "R$ 700,00", "Educação: faltam R$ 2.861,50 para o limite."):
            self.assertIn(t, tx)
        self.assertNotIn("Beto", tx)

    def test_sem_nada_marcado_o_cartao_nao_existe(self):
        d = casa(l("a", "Dentista", 300, f"{self.a}-03-10", "c-saude"))
        h = S.gerar_relatorio_graficos(d, parte=True).decode()
        self.assertNotIn("Imposto de renda", h)
        self.assertIn("&quot;anos_ir&quot;: []", h)
        self.assertFalse(any("Imposto de renda" in t for pg in ler_pdf(S.gerar_relatorio_graficos_pdf(d)) for t in pg))
        d = dict(self.d, ajustes=dict(self.d["ajustes"], relatorio_ocultos=["imposto"]))
        self.assertNotIn("Imposto de renda", S.gerar_relatorio_graficos(d).decode())

    def test_muita_gente_vai_em_mais_de_uma_parte(self):
        d = casa(*[l(f"x{i}", f"Consulta {chr(65 + i % 26)}{chr(65 + i // 26)}", 10 + i, f"{self.a}-03-10", "c-saude", gasto(f"Pessoa {i % 7}")) for i in range(60)])
        pgs = ler_pdf(S.gerar_relatorio_graficos_pdf(d, ano_ir=self.a))
        tx = [t for pg in pgs for t in pg]
        self.assertTrue(any(t.endswith("(continuação)") for t in tx))
        self.assertEqual(sum(t.startswith("Consulta ") for t in tx), 60, "nenhuma linha se perde")
        self.assertEqual(sum(t.startswith("Quem escolhe o desconto simplificado") for t in tx), 1)

    def test_o_ano_do_pedido(self):
        self.assertEqual([S._ano_ir({"ano": [x]}) for x in ("2025", "abc", "")] + [S._ano_ir({})], [2025, None, None, None])


class TestFerramentas(unittest.TestCase):
    def pede(self, d, nome, **a):
        return F.chamar(nome, a, d, HOJE)[0]

    def test_marcar_e_tirar(self):
        d = casa(l("a", "Dentista", 300, "2026-03-10", "c-saude", gasto("Ana", CPF)), l("m", "Mercado", 50, "2026-03-10", "c-mercado"), mes(2), fixos=[dict(ESCOLA)])
        por = {x["id"]: x for x in d["lancamentos"]}
        self.pede(d, "editar_lancamento", id="a", gasto_de="Beto")
        self.assertEqual(por["a"]["ir"], {"quem": "Beto", "doc": CPF}, "o CPF que ele tinha fica")
        self.pede(d, "editar_lancamento", id="a", abate_no_imposto=False)
        self.assertNotIn("ir", por["a"])
        with self.assertRaisesRegex(F.ErroFerramenta, "categoria Saúde ou Educação"):
            self.pede(d, "editar_lancamento", id="m", descricao="Feira", abate_no_imposto=True)
        self.assertEqual(por["m"]["descricao"], "Mercado", "o que não vale não muda nada")
        self.pede(d, "editar_lancamento", id="e2", abate_no_imposto=False)
        self.assertIsNone(por["e2"]["ir"], "num mês do fixo, não abater é só daquele mês")
        self.pede(d, "editar_lancamento", id="v:r-esc:2026-03", abate_no_imposto=True, gasto_de="Carla")
        self.assertEqual(d["lancamentos"][-1]["ir"], gasto("Carla", CNPJ))
        self.pede(d, "lancar", tipo="despesa", descricao="Exame", valor=90, categoria="c-saude", abate_no_imposto=True, gasto_de="Ana")
        self.assertEqual(d["lancamentos"][-1]["ir"], gasto("Ana"))
        self.pede(d, "lancar", tipo="despesa", descricao="Óculos", valor=90, categoria="c-saude", parcelas=3, abate_no_imposto=True)
        self.assertEqual([x["ir"] for x in d["lancamentos"][-3:]], [gasto("")] * 3)

    def test_no_fixo(self):
        d = casa(mes(2), fixos=[dict(ESCOLA)])
        self.assertIn("abate no imposto", self.pede(d, "editar_fixo", id="r-esc", gasto_de="Carla"))
        self.assertEqual(d["recorrencias"][0]["ir"], gasto("Carla", CNPJ))
        self.assertEqual(I.resumo(d, HOJE)["pessoas"][0]["nome"], "Carla", "vale para os meses já lançados")
        self.pede(d, "editar_fixo", id="r-esc", abate_no_imposto=False)
        self.assertIsNone(I.resumo(d, HOJE))
        self.pede(d, "novo_fixo", tipo="despesa", descricao="Plano Solaris", valor=400, data="2026-12-10", categoria="c-saude", abate_no_imposto=True, gasto_de="Ana")
        self.assertEqual(d["recorrencias"][-1]["ir"], gasto("Ana"))

    def test_a_leitura_sem_nenhum_numero(self):
        d = casa(l("a", "Dentista", 300, "2026-03-10", "c-saude", gasto("Ana", CPF)), l("b", "Creche", 80, "2026-03-10", "c-educacao", gasto("Davi")))
        t = self.pede(d, "imposto_de_renda")
        r = json.loads(t)
        self.assertEqual((r["ano_dos_gastos"], r["declaracao_de"], r["abate_ao_todo"], r["falta_o_cpf_ou_cnpj_de"]), (2026, 2027, 380, ["Creche"]))
        self.assertEqual(r["pessoas"][1], {"nome": "Davi", "saude": 0, "educacao": 80, "educacao_que_abate": 80, "falta_para_o_limite_da_educacao": 3481.5, "quem_recebeu": ["Creche"]})
        self.assertNotIn(CPF, t)
        self.assertNotIn("529.982", t)
        for nome, a in (("lancamentos", {"mes": "2026-03"}), ("resumo", {})):  # nem nas outras
            self.assertNotIn(CPF, self.pede(d, nome, **a))
        self.assertIn("Nenhum gasto de 2024", self.pede(d, "imposto_de_renda", ano=2024))
        self.assertIn("fim da despesa de Saúde ou de Educação", self.pede(casa(), "imposto_de_renda"))


if __name__ == "__main__":
    unittest.main()
