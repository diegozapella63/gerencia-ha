"""calc.py: números do jeito brasileiro, taxas, valor de hoje, totais, o caixa e a Cor do dia."""
import unittest
from datetime import date, timedelta

from tests.base import INDICES
import calc


class TestDatas(unittest.TestCase):
    def test_parse_data(self):
        self.assertEqual(calc.parse_data("2026-11-02"), date(2026, 11, 2))
        self.assertEqual(calc.parse_data("2026-11-02T10:00:00"), date(2026, 11, 2))
        for ruim in (None, "", "02/11/2026", "2026-13-01"):
            self.assertIsNone(calc.parse_data(ruim))

    def test_dias_uteis(self):
        seg = date(2026, 11, 2)
        self.assertEqual(calc.dias_uteis(seg, date(2026, 11, 6)), 4, "ter a sex")
        self.assertEqual(calc.dias_uteis(seg, date(2026, 11, 9)), 5, "uma semana")
        self.assertEqual(calc.dias_uteis(date(2026, 11, 6), date(2026, 11, 9)), 1, "sex para seg: só a segunda")
        self.assertEqual(calc.dias_uteis(date(2026, 11, 7), date(2026, 11, 8)), 0, "sábado para domingo")
        self.assertEqual(calc.dias_uteis(seg, seg), 0)
        self.assertEqual(calc.dias_uteis(date(2026, 11, 9), seg), 0, "para trás")
        self.assertEqual(calc.dias_uteis(None, seg), 0)
        self.assertEqual(calc.dias_uteis(date(2025, 1, 6), date(2026, 1, 6)), 252, "um ano, sem os fins de semana e os feriados")

    def test_data_mes(self):
        self.assertEqual(calc._data_mes(2026, 13, 5), date(2027, 1, 5), "mês 13 é janeiro do ano seguinte")
        self.assertEqual(calc._data_mes(2026, 0, 5), date(2025, 12, 5), "mês 0 é dezembro do ano anterior")
        self.assertEqual(calc._data_mes(2026, 2, 31), date(2026, 2, 28), "dia limitado ao fim do mês")
        self.assertEqual(calc._data_mes(2028, 2, 31), date(2028, 2, 29), "ano bissexto")
        self.assertEqual(calc._data_mes(2026, 12, 31), date(2026, 12, 31))
        self.assertEqual(calc._data_mes(2026, 5, None), date(2026, 5, 1))
        self.assertEqual(calc._data_mes(2026, 5, 0), date(2026, 5, 1))


class TestNumeros(unittest.TestCase):
    def test_num(self):
        self.assertEqual(calc.num("12.5"), 12.5)
        self.assertEqual(calc.num(None), 0.0)
        self.assertEqual(calc.num("abc", 7), 7)

    def test_num_br(self):
        casos = {
            "15.000": 15000, "15.000,50": 15000.5, "R$ 1.234,56": 1234.56, "13,65": 13.65, "1,234.56": 1234.56,
            "6.50": 6.5, "1.234.567": 1234567, "1,234": 1234, "1,2,3": 123, "1234.567": 1234.567, "-1.234,56": -1234.56,
            "R$ -50": -50, "100.000,00": 100000, "0,5": 0.5, "12.5": 12.5, " 30.350 ": 30350, "2 mil": 2,
        }
        for texto, esperado in casos.items():
            with self.subTest(texto=texto):
                self.assertAlmostEqual(calc.num_br(texto), esperado)
        self.assertEqual(calc.num_br(42), 42.0)
        self.assertEqual(calc.num_br(3.5), 3.5)
        self.assertEqual(calc.num_br(True, 9), 9, "booleano não é número")
        self.assertEqual(calc.num_br("abc", 9), 9)
        self.assertEqual(calc.num_br(None), 0.0)
        self.assertEqual(calc.num_br("R$ ,", 9), 9, "sem dígitos")

    def test_formatos(self):
        self.assertEqual(calc.fmt_num(1234.5), "1.234,50")
        self.assertEqual(calc.fmt_num(1234567.891, 0), "1.234.568")
        self.assertEqual(calc.fmt_num(-12.3), "-12,30")
        self.assertEqual(calc.fmt_pct(110.0), "110")
        self.assertEqual(calc.fmt_pct(13.65), "13,65")
        self.assertEqual(calc.fmt_pct(13.5), "13,5")
        self.assertEqual(calc.fmt_brl(0.5), "R$ 0,50")
        self.assertEqual(calc.fmt_brl(1500, 0), "R$ 1.500")

    def test_r2_arredonda_como_o_app(self):
        self.assertEqual(calc._r2(0.125), 0.13)
        self.assertEqual(calc._r2(10), 10)
        self.assertEqual(calc._r2(1.234), 1.23)
        self.assertEqual(calc._r2(-1.236), -1.24)


class TestTaxas(unittest.TestCase):
    def taxa(self, indexador, taxa=0, ind=INDICES):
        return calc.taxa_anual({"indexador": indexador, "taxa": taxa}, ind)

    def test_cada_indexador(self):
        self.assertAlmostEqual(self.taxa("cdi_pct", 110), 0.1365 * 1.10)
        self.assertAlmostEqual(self.taxa("cdi_mais", 2), 1.1365 * 1.02 - 1)
        self.assertAlmostEqual(self.taxa("pre", 12), 0.12)
        self.assertAlmostEqual(self.taxa("ipca_mais", 6), 1.045 * 1.06 - 1)
        self.assertAlmostEqual(self.taxa("selic_mais", 0), 0.1375)
        self.assertAlmostEqual(self.taxa("estimado", 8), 0.08)
        self.assertAlmostEqual(self.taxa("deprecia", 15), -0.15, msg="bens perdem a taxa da categoria")
        self.assertAlmostEqual(self.taxa("deprecia", -5), 0.05, msg="taxa negativa: valoriza")
        self.assertEqual(self.taxa("parado", 10), 0.0)
        self.assertEqual(self.taxa("inventado", 10), 0.0)

    def test_poupanca(self):
        self.assertAlmostEqual(self.taxa("poupanca"), (1.005 * 1.001) ** 12 - 1, msg="Selic acima de 8,5%: 0,5% ao mês + TR")
        baixa = dict(INDICES, selic=7.0, tr=0)
        self.assertAlmostEqual(self.taxa("poupanca", ind=baixa), 1.049 - 1, places=10, msg="Selic baixa: 70% da Selic")

    def test_indices_ausentes(self):
        self.assertEqual(self.taxa("cdi_pct", 100, {}), 0.0)

    def test_rotulos(self):
        r = lambda k, t=0: calc.rotulo_taxa({"indexador": k, "taxa": t})
        self.assertEqual(r("cdi_pct", 110), "110% do CDI")
        self.assertEqual(r("cdi_mais", 1.5), "CDI + 1,5% a.a.")
        self.assertEqual(r("pre", 12.25), "12,25% a.a. pré")
        self.assertEqual(r("ipca_mais", 6), "IPCA + 6% a.a.")
        self.assertEqual(r("selic_mais"), "Selic")
        self.assertEqual(r("selic_mais", 0.1), "Selic + 0,1% a.a.")
        self.assertEqual(r("poupanca"), "Poupança")
        self.assertEqual(r("estimado", 9), "≈ 9% a.a. estimado")
        self.assertEqual(r("parado"), "Sem rendimento")
        # bens (era bug até a 1.29.0: o relatório dizia "Sem rendimento" num bem, que perde ou ganha a taxa da categoria)
        self.assertEqual(r("deprecia", 15), "perde 15% a.a.")
        self.assertEqual(r("deprecia", -2.5), "valoriza 2,5% a.a.")
        self.assertEqual(r("deprecia", 0), "mantém o valor")


class TestValorHoje(unittest.TestCase):
    D0, HOJE = "2025-01-06", date(2026, 1, 6)  # 252 dias úteis (sem os feriados nacionais, desde a 1.165.0)

    def test_um_ano_de_dias_uteis_rende_a_taxa(self):
        inv = {"valor": 1000, "indexador": "pre", "taxa": 10, "data_valor": self.D0}
        self.assertAlmostEqual(calc.valor_hoje(inv, INDICES, hoje=self.HOJE), 1100)

    def test_sem_correcao(self):
        inv = {"valor": 1000, "indexador": "pre", "taxa": 10, "data_valor": self.D0}
        self.assertEqual(calc.valor_hoje(inv, INDICES, corrigir=False, hoje=self.HOJE), 1000)
        for k in ("estimado", "parado"):
            self.assertEqual(calc.valor_hoje(dict(inv, indexador=k), INDICES, hoje=self.HOJE), 1000, k)

    def test_sem_data_vale_o_informado(self):
        self.assertEqual(calc.valor_hoje({"valor": "500", "indexador": "pre", "taxa": 10}, INDICES), 500)

    def test_bem_perde_valor(self):
        inv = {"valor": 1000, "indexador": "deprecia", "taxa": 20, "data_valor": self.D0}
        self.assertAlmostEqual(calc.valor_hoje(inv, INDICES, hoje=self.HOJE), 800)

    def test_bem_em_partes_cada_uma_com_sua_taxa(self):
        inv = {"valor": 1500, "indexador": "deprecia", "taxa": 10, "data_valor": self.D0,
               "partes": [{"valor": 1000, "taxa": 20}, {"valor": 500, "taxa": 0}, "lixo"]}
        self.assertAlmostEqual(calc.valor_hoje(inv, INDICES, hoje=self.HOJE), 1300)

    def test_partes_so_valem_para_bens(self):
        inv = {"valor": 1000, "indexador": "pre", "taxa": 10, "data_valor": self.D0, "partes": [{"valor": 1, "taxa": 0}]}
        self.assertAlmostEqual(calc.valor_hoje(inv, INDICES, hoje=self.HOJE), 1100)

    def test_rende_mes(self):
        self.assertAlmostEqual(calc.rende_mes(1200, 0.12), 1200 * (1.12 ** (1 / 12) - 1))


class TestValorEm(unittest.TestCase):
    """O valor daqui a uns anos (Relatório de patrimônio: em 1 e em 5 anos), como a projeção do app."""
    D0, HOJE = "2025-01-06", date(2026, 1, 6)  # 252 dias úteis (sem os feriados nacionais, desde a 1.165.0)

    def test_cresce_a_taxa_a_partir_de_hoje(self):
        inv = {"valor": 1000, "indexador": "pre", "taxa": 10, "data_valor": self.D0}
        self.assertAlmostEqual(calc.valor_em(inv, INDICES, 0, hoje=self.HOJE), 1100, msg="0 anos: o valor de hoje")
        self.assertAlmostEqual(calc.valor_em(inv, INDICES, 1, hoje=self.HOJE), 1210)
        self.assertAlmostEqual(calc.valor_em(inv, INDICES, 5, hoje=self.HOJE), 1100 * 1.1 ** 5)

    def test_sem_corrigir_parte_do_ultimo_valor(self):
        inv = {"valor": 1000, "indexador": "pre", "taxa": 10, "data_valor": self.D0}
        self.assertAlmostEqual(calc.valor_em(inv, INDICES, 1, corrigir=False, hoje=self.HOJE), 1100)

    def test_parado_fica_igual_e_estimado_cresce(self):
        self.assertEqual(calc.valor_em({"valor": 300, "indexador": "parado"}, INDICES, 5), 300)
        self.assertAlmostEqual(calc.valor_em({"valor": 300, "indexador": "estimado", "taxa": 9}, INDICES, 1), 327)

    def test_bem_perde_e_bem_que_valoriza_ganha(self):
        self.assertAlmostEqual(calc.valor_em({"valor": 1000, "indexador": "deprecia", "taxa": 20}, INDICES, 1), 800)
        self.assertAlmostEqual(calc.valor_em({"valor": 1000, "indexador": "deprecia", "taxa": -5}, INDICES, 2), 1102.5)

    def test_bem_em_partes_muda_parte_por_parte(self):
        inv = {"valor": 1500, "indexador": "deprecia", "taxa": 10, "data_valor": self.D0,
               "partes": [{"valor": 1000, "taxa": 20}, {"valor": 500, "taxa": -10}, "lixo"]}
        self.assertAlmostEqual(calc.valor_em(inv, INDICES, 1, hoje=self.HOJE), 1000 * 0.8 ** 2 + 500 * 1.1 ** 2)
        self.assertAlmostEqual(calc.valor_em(inv, INDICES, 1, corrigir=False, hoje=self.HOJE), 1000 * 0.8 + 500 * 1.1)
        self.assertEqual(calc.rende_mes(1000, -0.2), 0.0, "bem que perde valor não rende")


class TestTotais(unittest.TestCase):
    def dados(self, corrigir=True):
        return {
            "indices": INDICES,
            "ajustes": {"corrigir": corrigir},
            "investimentos": [
                {"valor": 1000, "indexador": "parado"},
                {"valor": 2000, "indexador": "pre", "taxa": 12, "titular": "terceiros", "terceiro": "Mãe"},
                {"valor": 500, "indexador": "parado", "titular": "terceiros", "terceiro": "  "},
                {"valor": 300, "indexador": "parado", "titular": "terceiros", "terceiro": "Mãe"},
            ],
        }

    def test_meu_terceiros_e_pessoas(self):
        t = calc.totais(self.dados(), hoje=date(2026, 11, 2))
        self.assertEqual((t["total"], t["meu"], t["terceiros"], t["quantidade"]), (3800, 1000, 2800, 4))
        self.assertEqual(t["pessoas"], {"Mãe": 2300, "Terceiros": 500})
        self.assertAlmostEqual(t["rende_mes"], round(2000 * (1.12 ** (1 / 12) - 1), 2))


    def test_patrimonio_como_na_tela(self):
        """1.78.0: o patrimônio do placar do Agora (o mesmo do app.js): investido (sem os do tipo Bens) mais os bens
        (os seus e os do InventarIA); o de outras pessoas fica fora; o rende por mês é só dos investimentos."""
        d = {"indices": {}, "ajustes": {}, "investimentos": [
            {"id": "a", "valor": 1000, "indexador": "parado", "tipo": "cdb"},
            {"id": "b", "valor": 40000, "indexador": "parado", "tipo": "bens"},
            {"id": "c", "valor": 800, "indexador": "parado", "tipo": "cdb", "titular": "terceiros", "terceiro": "Mãe"}]}
        p = calc.patrimonio(d, date(2026, 11, 2), bens_casa=2500)
        self.assertEqual((p["patrimonio"], p["investido"], p["bens"], p["bens_da_casa"], p["de_outras_pessoas"]), (43500, 1000, 42500, 2500, 800))
        self.assertEqual(calc.patrimonio(d, date(2026, 11, 2))["patrimonio"], 41000)
        self.assertEqual(calc.patrimonio(d, date(2026, 11, 2), bens_casa=-5)["bens_da_casa"], 0)
    def test_vazio(self):
        self.assertEqual(calc.totais({}), {"total": 0, "meu": 0, "terceiros": 0, "rende_mes": 0, "pessoas": {}, "quantidade": 0})

    def test_dono(self):
        self.assertEqual(calc.dono({"titular": "terceiros", "terceiro": " Ana "}), "Ana")
        self.assertEqual(calc.dono({"titular": "terceiros"}), "Terceiros")
        self.assertEqual(calc.dono({}), "Meu")

    def test_listas_fixas(self):
        self.assertIn("deprecia", calc.INDEXADORES)
        self.assertIn("bens", calc.TIPOS)
        cats = calc.categorias_padrao()
        self.assertEqual(len({c["id"] for c in cats}), len(cats), "ids únicos")
        self.assertEqual({c["tipo"] for c in cats}, {"despesa", "receita"})


class TestContas(unittest.TestCase):
    DADOS = {"bancos": [
        {"id": "b1", "nome": "Banco Azul", "contas": [{"id": "c1", "pessoa": "Ana", "cartao": True, "fechamento": 5, "vencimento": 12}, "lixo", {"sem": "id"}]},
        {"id": "b2", "nome": "Banco Verde", "contas": [{"id": "c2", "cartao": True, "fechamento": 25, "vencimento": 5}, {"id": "c3"}]},
        {"id": "b3", "nome": "Sem contas"},
    ]}

    def test_mapa_e_nome(self):
        m = calc.mapa_contas(self.DADOS)
        self.assertEqual(sorted(m), ["c1", "c2", "c3"])
        self.assertEqual((m["c1"]["banco"], m["c1"]["banco_nome"]), ("b1", "Banco Azul"))
        self.assertEqual(calc.nome_conta(m["c1"]), "Banco Azul · Ana")
        self.assertEqual(calc.nome_conta(m["c3"]), "Banco Verde")
        self.assertEqual(calc.nome_conta(None), "")

    def test_data_do_caixa_no_cartao(self):
        m = calc.mapa_contas(self.DADOS)
        dc = lambda d, conta="c1", cartao=True: calc.data_caixa({"data": d, "conta": conta, "cartao": cartao}, m)
        self.assertEqual(dc("2026-11-03"), date(2026, 11, 12), "antes do fechamento: vence no mês")
        self.assertEqual(dc("2026-11-05"), date(2026, 12, 12), "no dia do fechamento: próxima fatura")
        self.assertEqual(dc("2026-12-20"), date(2027, 1, 12), "virada do ano")
        self.assertEqual(dc("2026-11-10", "c2"), date(2026, 12, 5), "vencimento antes do fechamento: mês seguinte")
        self.assertEqual(dc("2026-11-26", "c2"), date(2027, 1, 5))
        self.assertEqual(dc("2026-11-03", cartao=False), date(2026, 11, 3), "no débito: o próprio dia")
        self.assertEqual(dc("2026-11-03", "c3"), date(2026, 11, 3), "conta sem cartão")
        self.assertIsNone(dc(None))


class TestDespesaLigada(unittest.TestCase):
    """Plano de saúde descontado do salário (vínculo): sai do caixa no dia em que o salário entra, como na tela."""
    DADOS = {"recorrencias": [{"id": "r-sal", "tipo": "receita", "valor": 5000, "dia": 5, "inicio": "2026-01", "fim": "2026-12"}],
             "lancamentos": [{"id": "s-nov", "recorrencia": "r-sal", "competencia": "2026-11", "data": "2026-11-01"},
                             {"id": "s-out", "recorrencia": "r-sal", "competencia": "2026-10", "data": "2026-10-07", "pulado": True}]}

    def dc(self, **l):
        return calc.data_caixa(dict({"tipo": "despesa", "vinculo": "r-sal"}, **l), {}, self.DADOS)

    def test_dia_do_recebimento(self):
        self.assertEqual(self.dc(competencia="2026-11", data="2026-11-20"), date(2026, 11, 1), "o salário lançado (adiantado)")
        self.assertEqual(self.dc(competencia="2026-09", data="2026-09-20"), date(2026, 9, 5), "não lançado: o dia do fixo")
        self.assertEqual(self.dc(data="2026-12-20"), date(2026, 12, 5), "sem competência: o mês da data")
        self.assertEqual(self.dc(competencia="2026-10", data="2026-10-20"), date(2026, 10, 5), "salário pulado: o dia do fixo")

    def test_quando_nao_vale(self):
        self.assertEqual(self.dc(competencia="2027-01", data="2027-01-20"), date(2027, 1, 20), "o fixo acabou: a própria data")
        self.assertEqual(self.dc(competencia="2026-11", data="2026-11-20", tipo="receita"), date(2026, 11, 20), "recebimento não segue vínculo")
        self.assertEqual(calc.data_caixa({"vinculo": "r-sal", "data": "2026-11-20"}, {}), date(2026, 11, 20), "sem os dados: a própria data")
        self.assertEqual(self.dc(vinculo="nada", data="2026-11-20"), date(2026, 11, 20))
        self.assertIsNone(calc.data_vinculo({"vinculo": "r-sal", "data": ""}, self.DADOS))


class TestDescontosERecorrencias(unittest.TestCase):
    def test_descontos_na_fonte(self):
        salario = {"tipo": "receita", "descricao": "Salário", "valor": 5000, "data": "2026-11-05", "conta": "c1", "pago": True,
                   "partes": [{"id": "base", "valor": 4000}],
                   "descontos": [{"descricao": "INSS", "modo": "pct", "valor": 11, "base": "base", "categoria": "c-impostos"},
                                 {"descricao": "Plano", "valor": 250.4}, {"modo": "pct", "valor": 1}, {"valor": 0}, "lixo"]}
        d = calc.descontos_de(salario)
        self.assertEqual([(x["descricao"], x["valor"]) for x in d], [("INSS", 440.0), ("Plano", 250.4), ("Desconto", 50.0)])
        self.assertTrue(all(x["desconto"] and x["tipo"] == "despesa" and x["pai"] == "Salário" and x["pago"] for x in d))
        self.assertEqual(d[0]["categoria"], "c-impostos")

    def test_descontos_so_de_recebimentos(self):
        self.assertEqual(calc.descontos_de({"tipo": "despesa", "descontos": [{"valor": 1}]}), [])
        self.assertEqual(calc.descontos_de({"tipo": "receita", "desconto": True, "descontos": [{"valor": 1}]}), [])
        self.assertEqual(calc.descontos_de({"tipo": "receita", "descontos": "x"}), [])

    def test_ativa_em(self):
        mensal = {"inicio": "2026-03", "fim": "2026-12"}
        self.assertFalse(calc.ativa_em(mensal, "2026-02"))
        self.assertTrue(calc.ativa_em(mensal, "2026-03"))
        self.assertTrue(calc.ativa_em(mensal, "2026-12"))
        self.assertFalse(calc.ativa_em(mensal, "2027-01"))
        anual = {"inicio": "2025-04", "freq": "anual"}
        self.assertTrue(calc.ativa_em(anual, "2027-04"))
        self.assertFalse(calc.ativa_em(anual, "2027-05"))
        self.assertFalse(calc.ativa_em({}, "2026-01"), "sem início: nunca")

    def test_ocorrencias_do_mes(self):
        dados = {
            "lancamentos": [
                {"id": "l1", "descricao": "Mercado", "tipo": "despesa", "valor": 200, "data": "2026-11-03"},
                {"id": "l2", "descricao": "Aluguel pago", "recorrencia": "r1", "competencia": "2026-11", "data": "2026-11-10", "valor": 1500, "tipo": "despesa"},
                {"id": "l3", "descricao": "Outubro", "valor": 1, "data": "2026-10-30"},
                {"id": "l4", "descricao": "Pulado", "valor": 9, "data": "2026-11-04", "pulado": True},
            ],
            "recorrencias": [
                {"id": "r1", "descricao": "Aluguel", "tipo": "despesa", "valor": 1500, "dia": 10, "inicio": "2026-01"},
                {"id": "r2", "descricao": "Internet", "tipo": "despesa", "valor": 100, "dia": 31, "inicio": "2026-01"},
                {"id": "r3", "descricao": "Salário", "tipo": "receita", "valor": 3000, "dia": 5, "inicio": "2026-01", "descontos": [{"descricao": "INSS", "valor": 300}]},
                {"id": "r4", "descricao": "IPTU", "tipo": "despesa", "valor": 800, "dia": 1, "inicio": "2026-02", "freq": "anual"},
            ],
        }
        o = calc.ocorrencias_mes(dados, "2026-11")
        self.assertEqual([x["descricao"] for x in o], ["Mercado", "Aluguel pago", "Internet", "Salário", "INSS"])
        internet = o[2]
        self.assertEqual((internet["data"], internet["pago"], internet["recorrencia"], internet["competencia"]), ("2026-11-30", False, "r2", "2026-11"))


class TestCaixa(unittest.TestCase):
    HOJE = date(2026, 11, 15)

    def test_saldo_e_movimento(self):
        dados = {
            "bancos": [{"id": "b", "nome": "Banco", "contas": [{"id": "cc", "cartao": True, "fechamento": 5, "vencimento": 10}]}],
            "lancamentos": [
                {"tipo": "receita", "valor": 5000, "data": "2026-11-05", "pago": True, "descontos": [{"valor": 500}]},
                {"tipo": "despesa", "valor": 1200, "data": "2026-11-10", "pago": True},
                {"tipo": "despesa", "valor": 300, "data": "2026-11-20", "pago": True},  # pago para o futuro: não entra no saldo
                {"tipo": "despesa", "valor": 150, "data": "2026-11-12", "pago": False},  # atrasado
                {"tipo": "despesa", "valor": 80, "data": "2026-11-25", "pago": False},
                {"tipo": "receita", "valor": 400, "data": "2026-11-28", "pago": False},
                {"tipo": "despesa", "valor": 90, "data": "2026-10-20", "conta": "cc", "cartao": True, "pago": False},  # fatura de 10/11, atrasada
                {"tipo": "despesa", "valor": 70, "data": "2026-11-08", "conta": "cc", "cartao": True, "pago": True},  # fatura de 10/12
                {"tipo": "receita", "valor": 1000, "data": "2026-11-01", "pago": True, "ajuste": True},  # ajuste: só no saldo
                {"tipo": "despesa", "valor": 999, "data": "2026-11-02", "pago": True, "pulado": True},
            ],
        }
        c = calc.caixa(dados, hoje=self.HOJE)
        self.assertEqual(c["saldo"], 5000 - 500 - 1200 + 1000)
        self.assertEqual(c["entrou_mes"], 5000)
        self.assertEqual(c["saiu_mes"], 1200 + 300 + 500)
        self.assertEqual(c["a_pagar_mes"], 150 + 80 + 90)
        self.assertEqual(c["a_receber_mes"], 400)
        self.assertEqual(c["atrasado"], 150 + 90)

    def test_atrasado_como_nos_avisos_da_tela(self):
        """O atrasado do sensor é o dos avisos da tela (avisosCaixa): sem a despesa vinculada ao salário e sem os descontos
        na fonte (os dois saem com o recebimento), e só dos dois meses do caixa antes deste para cá."""
        dados = {
            "bancos": [{"id": "b", "nome": "Banco", "contas": [{"id": "cc", "cartao": True, "fechamento": 5, "vencimento": 10}]}],
            "recorrencias": [{"id": "r-sal", "tipo": "receita", "descricao": "Salário", "valor": 5000, "dia": 5, "inicio": "2026-11",
                              "descontos": [{"id": "d1", "descricao": "INSS", "valor": 500}]},
                             {"id": "r-plano", "tipo": "despesa", "descricao": "Plano", "valor": 400, "dia": 5, "inicio": "2026-11", "vinculo": "r-sal"}],
            "lancamentos": [
                {"tipo": "despesa", "valor": 150, "data": "2026-11-12", "pago": False},
                {"tipo": "despesa", "valor": 60, "data": "2026-09-03", "pago": False},  # setembro: ainda nos avisos
                {"tipo": "despesa", "valor": 70, "data": "2026-08-28", "pago": False},  # agosto: fora
                {"tipo": "despesa", "valor": 30, "data": "2026-08-20", "conta": "cc", "cartao": True, "pago": False},  # a fatura de 10/09
                {"tipo": "despesa", "valor": 20, "data": "2026-11-02", "pago": False, "vinculo": "r-sal"},
            ],
        }
        self.assertEqual(calc.caixa(dados, hoje=self.HOJE)["atrasado"], 150 + 60 + 30, "o salário de 05/11 não recebido: o plano e o INSS ficam fora")
        dados["ajustes"] = {"mes_fecha": "dia", "mes_dia": 25}  # os meses do caixa vão do dia 26 ao 25: de 26/08 para cá
        self.assertEqual(calc.caixa(dados, hoje=self.HOJE)["atrasado"], 150 + 60 + 70 + 30)
        dados["ajustes"] = {"mes_fecha": "dia", "mes_dia": 10}  # do dia 11 ao 10: de 11/09 para cá
        self.assertEqual(calc.caixa(dados, hoje=self.HOJE)["atrasado"], 150)

    def test_vazio(self):
        self.assertEqual(calc.caixa({}, hoje=self.HOJE), {"saldo": 0, "entrou_mes": 0, "saiu_mes": 0, "a_receber_mes": 0, "a_pagar_mes": 0, "atrasado": 0,
                                                       "mes": "2026-11", "inicio": "2026-11-01", "fim": "2026-11-30"})


class TestCorDoDia(unittest.TestCase):
    """A Cor do dia: as cores do app em ordem, uma por dia, sem as neutras; o dia contado desde 01/01/1970."""

    def test_paleta_sem_as_neutras(self):
        nomes = [c[0] for c in calc.CORES_DIA]
        self.assertEqual(nomes, ["Vermelho", "Coral", "Laranja", "Ouro", "Verde", "Menta", "Turquesa", "Azul", "Índigo", "Lilás", "Rosa"],
                         "as do seletor, na mesma ordem, sem o Grafite")
        self.assertIn(("Grafite", "#B5B9C2", "#4E5560"), calc.CORES_APP, "o Grafite continua para escolher à mão")

    def test_numero_do_dia(self):
        self.assertEqual(calc.numero_do_dia(date(1970, 1, 1)), 0)
        self.assertEqual(calc.numero_do_dia(date(2026, 11, 2)), 20759, "Math.floor(Date.UTC(2026, 10, 2) / 86400000)")

    def test_datas_fixas(self):
        self.assertEqual(calc.cor_do_dia(date(2026, 11, 2)), "#FFA23E", "20759 % 11 = 2: Laranja")
        self.assertEqual(calc.cor_do_dia(date(2026, 11, 3)), "#F2C14E", "amanhã a próxima: Ouro")
        self.assertEqual(calc.cor_do_dia(date(2026, 11, 4)), "#8BD45F", "Verde")

    def test_depois_da_ultima_volta_para_a_primeira(self):
        self.assertEqual(calc.cor_do_dia(date(2026, 11, 10)), "#FF77A9", "Rosa, a última")
        self.assertEqual(calc.cor_do_dia(date(2026, 11, 11)), "#FF5A4F", "Vermelho, a primeira")
        self.assertEqual(calc.cor_do_dia(date(2026, 11, 22)), calc.cor_do_dia(date(2026, 11, 11)), "11 dias depois, a mesma")

    def test_um_ciclo_passa_por_todas_uma_vez(self):
        ciclo = [calc.cor_do_dia(date(2026, 11, 11) + timedelta(days=i)) for i in range(11)]
        self.assertEqual(ciclo, [c[1] for c in calc.CORES_DIA])
        self.assertNotIn("#B5B9C2", [calc.cor_do_dia(date(2026, 1, 1) + timedelta(days=i)) for i in range(400)], "nunca o Grafite")

    def test_ligada_por_padrao(self):
        hoje = date(2026, 11, 2)
        for ajustes in ({}, None, {"cor": "#8BD45F"}, {"cor": "#8BD45F", "cor_dia": True}, {"cor_dia": None}):
            with self.subTest(ajustes=ajustes):
                self.assertEqual(calc.cor_app(ajustes, hoje), "#FFA23E", "só um False desliga, mesmo para quem já tinha escolhido uma cor")

    def test_desligada_fica_a_escolhida(self):
        hoje = date(2026, 11, 2)
        self.assertEqual(calc.cor_app({"cor": "#8BD45F", "cor_dia": False}, hoje), "#8BD45F")
        self.assertEqual(calc.cor_app({"cor_dia": False}, hoje), "#62B5FF", "sem cor escolhida, o azul da paleta da família")
        self.assertEqual(calc.cor_app({"cor": "#ff0000;background:url(x)", "cor_dia": False}, hoje), "#ff0000", "nada além de #rrggbb")
        self.assertEqual(calc.cor_app({"cor": "azul", "cor_dia": False}, hoje), "#62B5FF")

    def test_o_azul_de_antes_vira_o_da_familia(self):
        hoje = date(2026, 11, 2)
        for antiga in ("#56AEFF", "#56aeff"):
            with self.subTest(antiga=antiga):
                self.assertEqual(calc.cor_app({"cor": antiga, "cor_dia": False}, hoje), "#62B5FF")
        self.assertIn(("Azul", "#62B5FF", "#0B67A8"), calc.CORES_APP)


class TestCorDaLetra(unittest.TestCase):
    """1.192.0: cada cor do app tem a cheia (os fundos) e a da letra (os textos no tema claro), as mesmas nos 8 apps."""
    FAMILIA = {"Vermelho": ("#FF5A4F", "#C42A1F"), "Coral": ("#FF8A65", "#B23909"), "Laranja": ("#FFA23E", "#A34A07"), "Ouro": ("#F2C14E", "#8A6100"),
               "Verde": ("#8BD45F", "#3F7A17"), "Menta": ("#4ED3A6", "#0E7A57"), "Turquesa": ("#3CCBDA", "#0B7285"), "Azul": ("#62B5FF", "#0B67A8"),
               "Índigo": ("#8F9BFF", "#3D4BC2"), "Lilás": ("#B99BFF", "#6D3FD6"), "Rosa": ("#FF77A9", "#BE185D"), "Grafite": ("#B5B9C2", "#4E5560")}

    def test_a_tabela_da_familia(self):
        self.assertEqual({n: (c, l) for n, c, l in calc.CORES_APP}, self.FAMILIA)
        for c, l in self.FAMILIA.values():
            self.assertEqual((calc.cor_letra(c), calc.cor_letra(c.lower())), (l, l))

    def test_uma_cor_de_antes_usa_a_da_mais_proxima(self):
        self.assertEqual(calc.cor_letra("#ff0000"), "#C42A1F", "o vermelho puro: a do Vermelho")
        self.assertEqual(calc.cor_letra("#56AEFF"), "#0B67A8", "o azul de antes: a do Azul")
        self.assertEqual(calc.cores({"cor": "#8BD45F", "cor_dia": False}), {"cor": "#8BD45F", "cor_letra": "#3F7A17"})


class TestContas1192(unittest.TestCase):
    """1.192.0 (a revisão final das contas): o cartão que fecha no fim do mês, a fatura do que já foi pago, o que é pago antes de
    vencer, o estorno no cartão e os descontos na fonte na previsão do mês."""
    HOJE = date(2026, 12, 23)

    @staticmethod
    def dados(lanc=(), fecha=25, vence=5, rec=(), **mais):
        return dict({"bancos": [{"id": "b", "nome": "Banco Lua", "contas": [
                        {"id": "k", "pessoa": "Ana", "cartao": True, "fechamento": fecha, "vencimento": vence}, {"id": "d", "pessoa": "Ana"}]}],
                     "lancamentos": list(lanc), "recorrencias": list(rec), "categorias": calc.categorias_padrao(), "ajustes": {}}, **mais)

    @staticmethod
    def compra(dia, v=100, **x):
        return dict({"id": f"l-{dia}", "tipo": "despesa", "descricao": "Compra", "valor": v, "data": dia, "conta": "k", "cartao": True, "pago": False}, **x)

    @staticmethod
    def quando(d, l=None):
        """A data do caixa de um lançamento (ou a de todos, pelo id)."""
        m = calc.mapa_contas(d)
        return calc.data_caixa(l, m, d).isoformat() if l else {x["id"]: calc.data_caixa(x, m, d).isoformat() for x in d["lancamentos"]}

    @staticmethod
    def regra_velha(fecha, vence, d):
        """A conta de antes da 1.192.0: sem olhar o tamanho do mês."""
        m = d.month + (1 if d.day >= fecha else 0) + (1 if vence <= fecha else 0)
        return calc._data_mes(d.year, m, vence)

    # ---- GE-F01: a fatura num mês mais curto que o dia do fechamento
    def test_o_fechamento_no_fim_do_mes(self):
        for fecha, vence, casos in (
                (31, 10, {"2026-10-30": "2026-11-10", "2026-10-31": "2026-12-10", "2026-11-29": "2026-12-10", "2026-11-30": "2027-01-10",
                          "2026-12-30": "2027-01-10", "2026-12-31": "2027-02-10", "2027-02-27": "2027-03-10", "2027-02-28": "2027-04-10",
                          "2028-02-28": "2028-03-10", "2028-02-29": "2028-04-10"}),
                (30, 10, {"2026-10-30": "2026-12-10", "2026-10-31": "2026-12-10", "2026-11-29": "2026-12-10", "2026-11-30": "2027-01-10",
                          "2027-02-27": "2027-03-10", "2027-02-28": "2027-04-10", "2028-02-28": "2028-03-10", "2028-02-29": "2028-04-10"}),
                (29, 5, {"2027-02-27": "2027-03-05", "2027-02-28": "2027-04-05", "2028-02-28": "2028-03-05", "2028-02-29": "2028-04-05"}),
                (28, 5, {"2027-02-27": "2027-03-05", "2027-02-28": "2027-04-05", "2028-02-29": "2028-04-05", "2026-12-31": "2027-02-05"}),
                (5, 31, {"2026-11-04": "2026-11-30", "2026-11-05": "2026-12-31", "2027-01-31": "2027-02-28", "2028-01-31": "2028-02-29"})):
            d = self.dados(fecha=fecha, vence=vence)
            for dia, vencimento in casos.items():
                with self.subTest(fecha=fecha, vence=vence, compra=dia):
                    self.assertEqual(self.quando(d, self.compra(dia)), vencimento)

    def test_cada_fatura_pega_um_mes_de_compras(self):
        """Dia a dia, por mais de dois anos (com 28, 29, 30 e 31 dias): a fatura nunca volta e nenhuma fica sem compras."""
        dias = [date(2026, 10, 1) + timedelta(days=k) for k in range(800)]
        for fecha in range(1, 32):
            for vence in (1, 10, 28, 31):
                with self.subTest(fecha=fecha, vence=vence):
                    d = self.dados(fecha=fecha, vence=vence)
                    m = calc.mapa_contas(d)
                    meses = [calc.data_caixa(self.compra(x.isoformat()), m, d).isoformat()[:7] for x in dias]
                    em_ordem = list(dict.fromkeys(meses))
                    self.assertEqual(em_ordem, sorted(set(meses)))
                    self.assertEqual(em_ordem, [calc._ym_mais(em_ordem[0], k) for k in range(len(em_ordem))])
                    self.assertLessEqual(max(meses.count(x) for x in em_ordem), 32)

    def test_uma_parcela_em_cada_fatura(self):
        for compra in ("2026-10-30", "2026-10-31", "2026-11-29", "2026-11-30", "2026-12-28", "2026-12-31", "2027-01-29", "2027-01-30", "2027-02-28", "2028-02-29"):
            c = date.fromisoformat(compra)
            for fecha in (1, 5, 27, 28, 29, 30, 31):
                for vence in (5, 10, 31):
                    with self.subTest(compra=compra, fecha=fecha, vence=vence):
                        ps = [self.compra(calc._data_mes(c.year, c.month + k, c.day).isoformat(), id=f"p{k + 1}", grupo="g", parcela=f"{k + 1}/14") for k in range(14)]
                        meses = [x[:7] for x in self.quando(self.dados(ps, fecha, vence)).values()]
                        self.assertEqual(meses, [calc._ym_mais(meses[0], k) for k in range(14)], "nenhuma fatura com duas parcelas, nenhuma sem")
                        self.assertEqual(meses[0], self.quando(self.dados(fecha=fecha, vence=vence), self.compra(compra))[:7], "a primeira, como uma compra à vista")

    def test_parcelas_lidas_pela_metade_ou_mudadas_a_mao(self):
        """A leitura da fatura começa na parcela atual (3/10, sem a 1ª); a parcela que a pessoa pôs em outro dia segue o dia dela."""
        ps = [self.compra(x, id=f"p{k}", grupo="g", parcela=f"{k}/6") for k, x in ((3, "2027-02-28"), (4, "2027-03-30"), (5, "2027-04-30"), (6, "2027-05-30"))]
        self.assertEqual(list(self.quando(self.dados(ps, 30, 10)).values()), ["2027-04-10", "2027-05-10", "2027-06-10", "2027-07-10"])
        ps[1]["data"] = "2027-03-10"
        self.assertEqual(self.quando(self.dados(ps, 30, 10))["p4"], "2027-04-10", "no dia 10, a fatura que fecha em 30/03")

    def test_as_faturas_ja_pagas_nao_mudam_de_mes(self):
        """Quem já usava o app: o que está pago continua na fatura em que estava; só o que falta pagar do fim do mês se acerta."""
        dias = [date(2026, 1, 1) + timedelta(days=k) for k in range(1100)]
        for fecha, vence in ((1, 10), (5, 12), (25, 5), (28, 5), (29, 5), (30, 10), (31, 10), (0, 0)):
            with self.subTest(fecha=fecha, vence=vence):
                velha = {x.isoformat(): self.regra_velha(fecha or 1, vence or 10, x).isoformat() for x in dias}
                pagas = self.dados([self.compra(x, id=x, pago=True) for x in velha], fecha, vence)
                calc.faturas_antigas(pagas)
                self.assertEqual(self.quando(pagas), velha, "nenhuma mudou")
                self.assertEqual({l["valor"] for l in pagas["lancamentos"]}, {100}, "nem de valor")
                abertas = self.quando(self.dados([self.compra(x, id=x) for x in velha], fecha, vence))
                mudou = [x for x in velha if abertas[x] != velha[x]]
                fim = [x.isoformat() for x in dias if fecha > calc._data_mes(x.year, x.month, 31).day == x.day]
                self.assertEqual(mudou, fim, "só as do último dia de um mês mais curto que o fechamento")

    def test_faturas_antigas_so_nas_compras_pagas_do_cartao(self):
        d = self.dados([self.compra("2026-11-12", id="paga", pago=True), self.compra("2026-11-12", id="aberta"), self.compra("2026-11-12", id="pulada", pago=True, pulado=True),
                        self.compra("2026-11-12", id="debito", pago=True, cartao=False), self.compra("2026-11-12", id="sem cartao", pago=True, conta="d"),
                        self.compra("2026-11-12", id="ja tem", pago=True, fatura="2027-01-05"), self.compra("nada", id="sem data", pago=True)])
        calc.faturas_antigas(d)
        self.assertEqual({l["id"]: l["fatura"] for l in d["lancamentos"] if "fatura" in l}, {"paga": "2026-12-05", "ja tem": "2027-01-05"})
        calc.faturas_antigas({})

    # ---- GE-F11: o que já foi pago não muda quando o Fecha dia muda
    def test_mudar_o_dia_do_fechamento_nao_muda_o_passado(self):
        d = self.dados([{"id": "sal", "tipo": "receita", "descricao": "Salário", "valor": 3000, "data": "2026-11-05", "conta": "k", "pago": True},
                        self.compra("2026-11-12", 500, id="paga", pago=True), self.compra("2026-12-12", 70, id="aberta")])
        calc.faturas_antigas(d)
        antes = calc.pagos_de(d)
        self.assertEqual((calc.caixa(d, self.HOJE)["saldo"], self.quando(d)["aberta"]), (2500, "2027-01-05"))
        d["bancos"][0]["contas"][0]["fechamento"] = 10
        calc.carimbar_pagos(d, antes, self.HOJE)
        self.assertEqual(self.quando(d), {"sal": "2026-11-05", "paga": "2026-12-05", "aberta": "2027-02-05"}, "o dia novo vale para o que está em aberto")
        self.assertEqual(calc.caixa(d, self.HOJE)["saldo"], 2500, "o saldo é o mesmo")

    def test_carimbar_pagos(self):
        d = self.dados([self.compra("2026-11-12", id="a", pago=True), self.compra("2026-12-12", id="b"),
                        {"id": "luz", "tipo": "despesa", "descricao": "Luz", "valor": 90, "data": "2026-12-28", "pago": False}])
        calc.faturas_antigas(d)
        a, b, luz = d["lancamentos"]
        passo = lambda: (calc.carimbar_pagos(d, antes, self.HOJE), [(l.get("fatura"), l.get("pago_em")) for l in d["lancamentos"]])[1]  # noqa: E731
        antes = calc.pagos_de(d)
        self.assertEqual(passo(), [("2026-12-05", None), (None, None), (None, None)], "nada mudou")
        b["pago"] = luz["pago"] = True
        self.assertEqual(passo(), [("2026-12-05", None), ("2027-01-05", "2026-12-23"), (None, "2026-12-23")], "pagos antes de vencer: o dia fica guardado")
        antes = calc.pagos_de(d)
        self.assertEqual(passo()[1:], [("2027-01-05", "2026-12-23"), (None, "2026-12-23")], "gravar de novo não muda")
        del a["fatura"]  # a página aberta antes da atualização grava sem a fatura
        self.assertEqual(passo()[0], ("2026-12-05", None), "a de antes volta")
        a["data"] = "2026-10-02"
        self.assertEqual(passo()[0], ("2026-11-05", None), "a compra que mudou de dia vai para a fatura do dia novo")
        antes = calc.pagos_de(d)
        a["conta"], b["cartao"] = "d", False
        self.assertEqual(passo(), [(None, None), (None, "2026-12-23"), (None, "2026-12-23")], "sem cartão, sem fatura")
        a["pago"], b["pago"], luz["pulado"] = False, False, True
        self.assertEqual(passo(), [(None, None)] * 3, "o que voltou para a pagar não guarda nada")
        novo = self.compra("2026-11-20", id="c", pago=True, fatura="2026-12-05")
        d["lancamentos"].append(novo)
        d["bancos"][0]["contas"][0]["fechamento"] = 10
        self.assertEqual(passo()[3], ("2026-12-05", None), "o Desfazer de um apagado volta para a mesma fatura")
        d["lancamentos"].append({"tipo": "despesa", "valor": 5, "data": "2026-12-01", "pago": True})  # sem o id
        calc.carimbar_pagos(d, {}, self.HOJE)

    def test_desfazer_a_mudanca_de_uma_compra_paga(self):
        """O Fecha dia mudou depois de paga: mudar a compra de dia e desfazer traz de volta a fatura em que ela foi paga."""
        d = self.dados([self.compra("2026-11-12", id="a", pago=True)])
        calc.faturas_antigas(d)
        foto = dict(d["lancamentos"][0])
        d["bancos"][0]["contas"][0]["fechamento"] = 10
        antes = calc.pagos_de(d)
        d["lancamentos"][0]["data"] = "2026-11-20"  # a tela grava o dia novo com a fatura de antes
        calc.carimbar_pagos(d, antes, self.HOJE)
        self.assertEqual(d["lancamentos"][0]["fatura"], "2027-01-05", "o dia novo, com o fechamento de agora")
        antes = calc.pagos_de(d)
        d["lancamentos"][0] = foto
        calc.carimbar_pagos(d, antes, self.HOJE)
        self.assertEqual(d["lancamentos"][0]["fatura"], "2026-12-05")

    # ---- GE-F07: o que é pago antes de vencer sai do saldo na hora
    def test_pago_antes_de_vencer(self):
        d = self.dados([{"id": "sal", "tipo": "receita", "descricao": "Salário", "valor": 3000, "data": "2026-12-05", "pago": True},
                        {"id": "bol", "tipo": "despesa", "descricao": "Boleto", "valor": 900, "data": "2026-12-28", "pago": False},
                        self.compra("2026-12-10", 500, id="fat")])
        antes = calc.pagos_de(d)
        self.assertEqual(calc.caixa(d, self.HOJE)["saldo"], 3000)
        for l in d["lancamentos"]:
            l["pago"] = True
        calc.carimbar_pagos(d, antes, self.HOJE)
        self.assertEqual(calc.caixa(d, self.HOJE)["saldo"], 1600, "o boleto de 28/12 e a fatura de 05/01 já saíram")
        self.assertEqual(self.quando(d), {"sal": "2026-12-05", "bol": "2026-12-28", "fat": "2027-01-05"}, "o mês e a fatura ficam pela data do caixa")
        self.assertEqual(calc.caixa(d, self.HOJE)["saiu_mes"], 900, "a fatura é de janeiro")
        for dia in (date(2026, 12, 28), date(2026, 12, 31), date(2027, 1, 5), date(2027, 1, 6), date(2027, 2, 28)):
            self.assertEqual(calc.caixa(d, dia)["saldo"], 1600, dia)
        # quem acertava pelo Ajustar saldo via o valor sair de novo no vencimento: agora o ajuste não é preciso, e o saldo bate
        self.assertEqual(calc.caixa(d, date(2027, 1, 6))["saldo"], 1600)

    def test_os_pagos_de_antes_sem_o_dia_ficam_como_estavam(self):
        d = self.dados([{"id": "bol", "tipo": "despesa", "descricao": "Boleto", "valor": 900, "data": "2026-12-28", "pago": True}])
        calc.faturas_antigas(d)
        calc.carimbar_pagos(d, calc.pagos_de(d), self.HOJE)
        self.assertNotIn("pago_em", d["lancamentos"][0])
        self.assertEqual([calc.caixa(d, x)["saldo"] for x in (self.HOJE, date(2026, 12, 28))], [0, -900], "sai no dia, como antes")

    def test_recebido_antes_do_dia_entra_ja_com_os_descontos(self):
        d = self.dados([{"id": "sal", "tipo": "receita", "descricao": "Salário", "valor": 5000, "data": "2026-12-30", "pago": True, "pago_em": "2026-12-23",
                         "descontos": [{"descricao": "INSS", "valor": 500}]}])
        self.assertEqual(calc.caixa(d, self.HOJE)["saldo"], 4500)
        self.assertEqual([x["pago_em"] for x in calc.descontos_de(d["lancamentos"][0])], ["2026-12-23"])
        dc = date(2026, 12, 30)
        for em, dia in (("2026-12-23", date(2026, 12, 23)), ("2027-01-03", dc), ("", dc), (None, dc), ("lixo", dc)):
            self.assertEqual(calc.dia_pago({"pago_em": em}, dc), dia, em)
        self.assertIsNone(calc.dia_pago({"pago_em": "2026-12-23"}, None))

    # ---- GE-F06: o estorno no cartão
    def test_o_estorno_desconta_da_fatura(self):
        est = lambda v, **x: self.compra("2026-12-12", v, **dict({"id": "est", "tipo": "receita", "descricao": "Estorno"}, **x))  # noqa: E731
        d = self.dados([self.compra("2026-12-10", 500, id="a"), est(200)])
        self.assertEqual(self.quando(d)["est"], "2027-01-05", "na mesma fatura")
        jan = date(2027, 1, 2)
        c = calc.caixa(d, jan)
        self.assertEqual((c["a_pagar_mes"], c["a_receber_mes"], c["saldo"]), (300, 0, 0), "a fatura de 500 fica em 300, e nada entra na conta")
        self.assertEqual(calc.caixa(d, date(2027, 1, 6))["atrasado"], 300)
        for l in d["lancamentos"]:
            l["pago"] = True
        c = calc.caixa(d, date(2027, 1, 6))
        self.assertEqual((c["saiu_mes"], c["entrou_mes"], c["saldo"]), (300, 0, -300))
        f = calc.fim_do_mes(d, date(2027, 1, 6))
        self.assertEqual((f["saiu"], f["entrou"], round(f["resultado"] + f["dia_a_dia"], 2)), (300, 0, -300))
        p = calc.previsao_mes(d, date(2027, 1, 6))
        self.assertEqual((p["por_dia"], p["media"]), (round(300 / 31, 2), 300), "o gasto de dezembro também é o que ficou")
        self.assertEqual(calc.previsao_mes(d, date(2026, 12, 23))["ate_hoje"], 300)

    def test_o_estorno_maior_que_as_compras_conta_como_entrada(self):
        d = self.dados([self.compra("2026-12-10", 100, id="a"), self.compra("2026-12-12", 250, id="est", tipo="receita", descricao="Estorno")])
        c = calc.caixa(d, date(2027, 1, 2))
        self.assertEqual((c["a_pagar_mes"], c["a_receber_mes"]), (0, 150))
        self.assertEqual(calc.caixa(d, date(2027, 1, 6))["atrasado"], 0, "um crédito não é conta atrasada")
        f = calc.fim_do_mes(d, date(2027, 1, 2))
        self.assertEqual((f["resultado"], f["dia_a_dia"]), (150, 0))
        self.assertEqual([calc.sem_negativo(*x) for x in ((10, 5), (10, 0), (10, -5))], [(10, 5), (10, 0), (15, 0.0)])
        self.assertFalse(calc.estorno({"tipo": "receita"}))
        self.assertFalse(calc.estorno({"tipo": "despesa", "cartao": True}))

    # ---- GE-F03: a previsão do mês desconta o INSS e o imposto uma vez só
    def test_os_descontos_na_fonte_nao_sao_gasto_do_dia_a_dia(self):
        rec = [{"id": "s", "tipo": "receita", "descricao": "Salário", "valor": 10000, "dia": 5, "inicio": "2026-08", "categoria": "c-salario",
                "descontos": [{"id": "x", "descricao": "INSS e imposto", "modo": "pct", "valor": 27.5}]},
               {"id": "a", "tipo": "despesa", "descricao": "Aluguel", "valor": 2000, "dia": 10, "inicio": "2026-08", "categoria": "c-casa"}]
        for hoje in (date(2026, 10, 31), date(2026, 11, 30), date(2026, 12, 1), date(2027, 2, 28), date(2028, 2, 29), date(2026, 12, 31)):
            with self.subTest(hoje=hoje):
                f = calc.fim_do_mes(self.dados(rec=rec), hoje)
                self.assertEqual((f["resultado"], f["dia_a_dia"]), (5250, 0), "10.000 menos 2.750 de descontos e 2.000 de aluguel")
        # com o mercado de todo mês, o dia a dia é só dele
        mercado = [{"id": f"m{k}", "tipo": "despesa", "descricao": "Mercado", "valor": 310, "data": f"2026-{k}-10", "pago": True} for k in ("10", "11")]
        p = calc.previsao_mes(self.dados(mercado, rec=rec), date(2026, 12, 1))
        self.assertEqual((p["por_dia"], p["dia_a_dia"], p["meses_base"]), (round((310 / 31 + 310 / 30) / 3, 2), round((310 / 31 + 310 / 30) / 3 * 30, 2), 3))
        self.assertEqual((p["ate_hoje"], p["marcado"], p["media"]), (0, 2000, round((2000 * 3 + 620) / 3, 2)), "o INSS não é gasto do mês: já saiu do salário")



if __name__ == "__main__":
    unittest.main()


class TestContaDoInvestimento(unittest.TestCase):
    """De quem é a conta de um investimento num banco com várias pessoas (igual ao contaDoInvest e bancoDoInvest do app.js)."""
    BANCOS = [{"id": "az", "nome": "Banco Azul", "contas": [{"id": "ka", "pessoa": "Ana"}, {"id": "kb", "pessoa": "Beto"}]},
              {"id": "vd", "nome": "Banco Verde", "contas": [{"id": "kv", "pessoa": "Ana"}]}]

    def test_a_conta_escolhida(self):
        self.assertEqual(calc.conta_do_invest({"banco": "az", "conta": "kb"}, self.BANCOS), "kb")
        self.assertEqual(calc.banco_do_invest({"banco": "az", "conta": "kb"}, self.BANCOS), "Banco Azul · Beto")

    def test_os_de_antes_pelo_dono_ou_por_quem_usa(self):
        self.assertEqual(calc.conta_do_invest({"banco": "az", "titular": "terceiros", "terceiro": "BETO"}, self.BANCOS), "kb", "o terceiro dono")
        self.assertEqual(calc.conta_do_invest({"banco": "az"}, self.BANCOS, "Beto Souza"), "kb", "quem usa o app")
        self.assertEqual(calc.conta_do_invest({"banco": "az", "conta": "sumiu"}, self.BANCOS), "ka", "a conta que saiu: a primeira")
        self.assertEqual(calc.banco_do_invest({"banco": "az", "titular": "terceiros", "terceiro": "Mãe"}, self.BANCOS), "Banco Azul · Ana")

    def test_com_uma_conta_so_o_banco(self):
        self.assertEqual(calc.banco_do_invest({"banco": "vd", "conta": "kv"}, self.BANCOS), "Banco Verde", "sem repetir a pessoa")
        self.assertEqual(calc.conta_do_invest({"banco": "vd"}, self.BANCOS), "kv")
        self.assertEqual(calc.conta_do_invest({"banco": "x"}, [{"id": "x", "nome": "Sem contas"}]), "")
        self.assertEqual(calc.banco_do_invest({"banco": "x"}, [{"id": "x", "nome": "Sem contas"}]), "Sem contas")
        self.assertEqual(calc.banco_do_invest({"banco": "nao-tem"}, self.BANCOS), "")
        self.assertEqual(calc.banco_do_invest({"banco": "az", "conta": "kb"}, [{"id": "az", "nome": "Banco Azul", "contas": [{"id": "ka"}, {"id": "kb"}]}]),
                         "Banco Azul", "conta sem o nome da pessoa")


class TestOportunidadesDosBeneficios(unittest.TestCase):
    """1.54: Mais › Benefícios › Oportunidades: quanto falta para ganhar mais. Dados inventados (Ana, Beto, Banco Azul)."""
    HOJE = date(2026, 11, 2)
    BANCOS = [{"id": "b-azul", "nome": "Banco Azul", "contas": [
        {"id": "k-ana", "pessoa": "Ana", "cartao": True, "fechamento": 5, "vencimento": 12},
        {"id": "k-beto", "pessoa": "Beto", "cartao": True, "fechamento": 25, "vencimento": 5, "meta_nivel": "Black", "meta_valor": 100000},
        {"id": "k-sem", "pessoa": "Ana", "cartao": False, "meta_nivel": "Prime", "meta_valor": 0}]}]

    def dados(self, lanc=(), rec=(), invs=()):
        return {"indices": dict(INDICES), "ajustes": {"corrigir": True}, "bancos": self.BANCOS, "lancamentos": list(lanc),
                "recorrencias": list(rec), "investimentos": list(invs)}

    @staticmethod
    def compra(dia, v, **x):
        return dict({"id": f"l-{dia}", "tipo": "despesa", "valor": v, "data": dia, "cartao": True, "conta": "k-ana", "descricao": "Compra"}, **x)

    def test_gasto_medio_no_cartao_pelas_faturas_dos_3_meses_antes(self):
        d = self.dados([self.compra("2026-07-10", 2400), self.compra("2026-08-10", 2500), self.compra("2026-09-10", 2600),  # faturas de ago, set e out
                        self.compra("2026-08-15", 100, tipo="receita", descricao="Estorno da loja"),  # desconta na de setembro
                        self.compra("2026-08-20", 2500, tipo="receita", descricao="Pagamento recebido"),  # o pagamento da fatura não conta
                        self.compra("2026-09-20", 300, pulado=True), self.compra("2026-10-10", 9000)])  # pulado; a fatura deste mês
        self.assertEqual(calc.gasto_cartao(d, "k-ana", self.HOJE), round((2400 + 2400 + 2600) / 3, 2))
        self.assertIsNone(calc.gasto_cartao(d, "k-beto", self.HOJE), "sem faturas")
        self.assertIsNone(calc.gasto_cartao(d, "k-sem", self.HOJE), "sem cartão")
        self.assertEqual(calc.gasto_cartao(self.dados([self.compra("2026-09-10", 1000)]), "k-ana", self.HOJE), 1000, "só os meses com fatura")

    def test_gasto_no_debito_e_no_credito(self):
        """1.135.0 (o dono: "pq nao necessariamente gastando em cartão só que da oportunidade, pode ter gastos em débito")."""
        deb = lambda dia, v, **x: dict({"id": f"d-{dia}", "tipo": "despesa", "valor": v, "data": dia, "conta": "k-ana", "descricao": "Padaria"}, **x)  # noqa: E731
        rec = [{"id": "r-net", "tipo": "despesa", "descricao": "Internet", "valor": 120, "freq": "mensal", "inicio": "2026-01", "dia": 5, "conta": "k-ana"}]
        d = self.dados([self.compra("2026-09-10", 2600),  # a fatura de outubro
                        deb("2026-08-03", 300), deb("2026-10-05", 500),
                        deb("2026-10-06", 200, ajuste=True), deb("2026-10-07", 900, aporte=True), deb("2026-10-08", 400, descricao="Pagamento da fatura"),
                        deb("2026-10-09", 50, tipo="receita"), deb("2026-09-01", 100, conta="k-beto"), deb("2026-11-01", 999)], rec)
        self.assertEqual(calc.gasto_conta(d, "k-ana", ["debito"], self.HOJE), 400.0, "agosto 300 e outubro 500, sem o fixo, o ajuste, o aporte e a fatura")
        self.assertEqual(calc.gasto_conta(d, "k-ana", ["credito"], self.HOJE), 2600.0)
        self.assertEqual(calc.gasto_conta(d, "k-ana", ["debito", "credito"], self.HOJE), round((300 + 3100) / 2, 2))
        self.assertIsNone(calc.gasto_conta(d, "k-beto", ["credito"], self.HOJE))
        P = lambda **m: calc.progresso_meta(m, d, self.HOJE)  # noqa: E731
        self.assertEqual(P(tipo="gasto", origem="conta:k-ana", valor=1000, cartoes=["debito"])["tem"], 400)
        self.assertEqual(P(tipo="gasto", origem="conta:k-sem", valor=1000, cartoes=["debito"])["sem"], "faturas", "a conta sem cartão, no débito")
        self.assertEqual(calc.cartoes_da_conta({"cartao": True}), ["debito", "credito"])
        self.assertEqual(calc.cartoes_da_conta({"cartao": True, "debito": False}), ["credito"])
        self.assertEqual(calc.cartoes_da_conta(None), [])
        self.assertEqual(calc.cartoes_meta({}, {"cartao": False}), [], "sem nada, o crédito, que a conta não tem")
        self.assertEqual(calc.cartoes_meta({"cartoes": ["credito", "debito"]}, {"cartao": True}), ["debito", "credito"])
        self.assertEqual([calc.no_cartoes(q) for q in (None, ["debito"], ["debito", "credito"])], ["no crédito", "no débito", "no débito e no crédito"])
        # 1.137.0 (o dono: "quais cartões deve ter a opção nenhum"; "Todo gasto da conta"): a lista vazia é o Nenhum
        self.assertEqual(calc.no_cartoes([]), "na conta")
        self.assertEqual([calc.nome_cartoes(q) for q in (None, ["debito"], ["credito"], ["debito", "credito"])],
                         ["", "cartão de débito", "cartão de crédito", "cartões de débito e crédito"])
        self.assertEqual([calc.lista_cartoes(m) for m in ({"tipo": "gasto"}, {"tipo": "investido"}, {"tipo": "gasto", "cartoes": []})], [["credito"], [], []])
        self.assertEqual(P(tipo="gasto", origem="conta:k-ana", valor=1000, cartoes=[])["tem"], P(tipo="gasto", origem="conta:k-ana", valor=1000, cartoes=["debito", "credito"])["tem"])
        self.assertEqual(P(tipo="gasto", origem="conta:k-sem", valor=1000, cartoes=[])["sem"], "faturas", "o Nenhum não pede cartão")
        self.assertEqual(P(tipo="gasto", origem="conta:k-sem", valor=1000)["sem"], "cartao", "a de antes, sem a lista: o crédito")

    def test_investido_gasto_e_plano(self):
        invs = [{"id": "i1", "banco": "b-azul", "conta": "k-ana", "titular": "meu", "valor": 45000, "data_valor": "2026-11-02", "indexador": "pre", "taxa": 10}]
        rec = [{"id": "r-sol", "descricao": "Plano Sol", "valor": 100, "freq": "mensal", "inicio": "2026-01"},
               {"id": "r-lua", "descricao": "Plano Lua", "valor": 600, "freq": "anual", "inicio": "2026-03"}]
        d = self.dados([self.compra("2026-09-10", 2500)], rec, invs)
        P = lambda **m: calc.progresso_meta(m, d, self.HOJE)  # noqa: E731
        self.assertEqual(P(tipo="investido", origem="conta:k-ana", valor=50000),
                         {"tem": 45000, "pede": 50000, "falta": 5000, "pct": 90.0, "ja": False, "sem": ""}, "o exemplo: 45 mil de 50 mil")
        self.assertEqual(P(tipo="gasto", origem="conta:k-ana", valor=3000),
                         {"tem": 2500, "pede": 3000, "falta": 500, "pct": 83.3, "ja": False, "sem": ""}, "o outro: 2.500 de 3 mil")
        self.assertEqual(P(tipo="gasto", origem="conta:k-ana", valor=24000, periodo="ano")["pede"], 2000, "por ano vira por mês")
        self.assertTrue(P(tipo="gasto", origem="conta:k-ana", valor=2000)["ja"])
        self.assertEqual(P(tipo="plano", origem="fixo:r-sol", valor=120), {"tem": 100, "pede": 120, "falta": 20, "pct": 0.0, "ja": False, "sem": ""})
        self.assertEqual(P(tipo="plano", origem="fixo:r-lua", valor=720, periodo="ano")["falta"], 10, "o anual, por mês")
        self.assertTrue(P(tipo="plano", origem="fixo:r-sol", valor=90)["ja"], "o outro plano não custa mais")
        for m, sem in ((dict(tipo="investido", origem="conta:sumiu", valor=1), "origem"), (dict(tipo="gasto", origem="conta:k-sem", valor=1), "cartao"),
                       (dict(tipo="gasto", origem="conta:k-beto", valor=1), "faturas"), (dict(tipo="plano", origem="conta:k-ana", valor=1), "origem"),
                       (dict(tipo="outro", origem="conta:k-ana", valor=1), "origem")):
            with self.subTest(m=m):
                self.assertEqual(P(**m)["sem"], sem)
        self.assertEqual(calc.metas_conta(d), [{"id": "nivel:k-beto", "origem": "conta:k-beto", "tipo": "investido", "valor": 100000, "ganha": "Black", "nivel": True}],
                         "o próximo nível da conta (sem o valor, não)")

    def test_investido_dos_de_antes_pela_pessoa(self):
        invs = [{"id": "i2", "banco": "b-azul", "titular": "meu", "valor": 1000, "data_valor": "2026-11-02", "indexador": "pre", "taxa": 10},
                {"id": "i3", "banco": "b-azul", "titular": "terceiros", "terceiro": "Beto", "valor": 7000, "data_valor": "2026-11-02", "indexador": "pre", "taxa": 10}]
        d = self.dados(invs=invs)
        self.assertEqual(calc.investido_na_conta(self.BANCOS[0]["contas"][0], "b-azul", d, self.HOJE), 1000, "os seus, sem a conta")
        self.assertEqual(calc.investido_na_conta(self.BANCOS[0]["contas"][1], "b-azul", d, self.HOJE), 7000, "os do terceiro com o nome da conta")


class TestAteOMesmoDia(unittest.TestCase):
    """1.199.0 (a linha do alto do Caixa): o total dos gastos do mês até hoje contra o do mês passado até o mesmo dia."""

    def casa(self, *gastos, **mais):
        """gastos: (a data, o valor[, os campos a mais])."""
        return dict({"bancos": [], "categorias": [], "recorrencias": [], "ajustes": {}, "lancamentos": [
            dict({"id": f"l{k}", "tipo": "despesa", "descricao": "Compra", "valor": g[1], "data": g[0], "pago": True, "categoria": "c1" if k % 2 else ""}, **(g[2] if len(g) > 2 else {}))
            for k, g in enumerate(gastos)]}, **mais)

    def test_menos_mais_e_o_mesmo(self):
        hoje = date(2026, 12, 23)
        base = [("2026-11-05", 1000), ("2026-11-23", 1780), ("2026-11-24", 900)]  # o de depois do dia 23 não conta
        for agora, dif in ((2140, -640), (3000, 220), (2780, 0), (2780.4, 0), (2779.5, -1), (2780.5, 1)):
            with self.subTest(agora=agora):
                m = calc.ate_mesmo_dia(self.casa(*base, ("2026-12-10", agora)), hoje)
                self.assertEqual((m["dia"], m["mes"], m["antes"], m["atual"], m["anterior"], m["dif"]), (23, "2026-12", "2026-11", agora, 2780, dif))
        self.assertEqual(calc.ate_mesmo_dia(self.casa(*base), hoje)["dif"], -2780, "nada gasto neste mês")

    def test_sem_gasto_no_mes_passado_ate_o_dia(self):
        hoje = date(2026, 12, 23)
        self.assertIsNone(calc.ate_mesmo_dia(self.casa(), hoje))
        self.assertIsNone(calc.ate_mesmo_dia(self.casa(("2026-12-10", 100), ("2026-11-24", 900)), hoje), "só depois do dia 23")

    def test_o_que_conta_e_a_conta_do_que_mais_subiu(self):
        """Pela data da compra (a do cartão também), sem os recebimentos, os ajustes, os aportes, os vinculados e os pulados; os fixos
        do mês que faltam lançar entram. É a soma do gastos_categorias."""
        hoje = date(2026, 12, 23)
        d = self.casa(("2026-11-05", 100), ("2026-11-10", 40, {"cartao": True, "conta": "cc", "pago": False}), ("2026-11-06", 7000, {"tipo": "receita"}),
                      ("2026-11-06", 70, {"ajuste": True}), ("2026-11-06", 71, {"aporte": True}), ("2026-11-06", 72, {"vinculo": "x"}), ("2026-11-06", 73, {"pulado": True}),
                      ("2026-12-01", 200), recorrencias=[{"id": "r", "tipo": "despesa", "descricao": "Internet", "valor": 120, "dia": 10, "inicio": "2026-12"}])
        m = calc.ate_mesmo_dia(d, hoje)
        self.assertEqual((m["anterior"], m["atual"], m["dif"]), (140, 320, 180))
        self.assertEqual(m["atual"], sum(calc.gastos_categorias(d, "2026-12", 23).values()))

    def test_na_virada_do_ano_e_no_dia_31(self):
        m = calc.ate_mesmo_dia(self.casa(("2026-12-03", 100), ("2027-01-02", 30)), date(2027, 1, 5))
        self.assertEqual((m["mes"], m["antes"], m["dif"]), ("2027-01", "2026-12", -70))
        m = calc.ate_mesmo_dia(self.casa(("2027-02-28", 100), ("2027-03-31", 150)), date(2027, 3, 31))
        self.assertEqual((m["dia"], m["dif"]), (31, 50), "o mês passado mais curto vai até o fim dele")

    def test_hoje_e_o_do_relogio(self):
        h = date.today()
        antes = (h.replace(day=1) - timedelta(days=1)).replace(day=1)
        self.assertEqual(calc.ate_mesmo_dia(self.casa((antes.isoformat(), 50), (h.isoformat(), 80)))["dif"], 30)


class TestLimiteDaCategoria(unittest.TestCase):
    """1.201.0: o Limite por mês da categoria de gasto, com os gastos do mês do caixa (os mesmos do Caixa › Categorias)."""

    CATS = [{"id": "c1", "nome": "Mercado", "tipo": "despesa", "limite": 800}, {"id": "c2", "nome": "Lazer", "limite": 100}, {"id": "c3", "nome": "Casa", "tipo": "despesa"},
            {"id": "c4", "nome": "Extra", "tipo": "receita", "limite": 50}, {"id": "c5", "nome": "Aulas", "tipo": "despesa", "limite": 100}, "lixo"]

    def casa(self, *gastos, **mais):
        """gastos: (a data, o valor, a categoria[, os campos a mais])."""
        return dict({"bancos": [], "categorias": self.CATS, "recorrencias": [], "ajustes": {}, "lancamentos": [
            dict({"id": f"l{k}", "tipo": "despesa", "descricao": "Compra", "valor": g[1], "data": g[0], "pago": True, "categoria": g[2]}, **(g[3] if len(g) > 3 else {}))
            for k, g in enumerate(gastos)]}, **mais)

    def test_o_que_vale_como_limite(self):
        for v, vale in ((800, 800), (99.999, 100), (0, 0), (-5, 0), (True, 0), ("800", 0), (None, 0), (float("inf"), 0), (float("nan"), 0), (1e11, 0)):
            with self.subTest(limite=v):
                self.assertEqual(calc.limite_cat({"tipo": "despesa", "limite": v}), vale)
        self.assertEqual([calc.limite_cat(c) for c in self.CATS[:4]], [800, 100, 0, 0], "sem o tipo é gasto; um recebimento não tem limite")

    def test_da_que_esta_mais_perto_para_a_mais_longe(self):
        d = self.casa(("2026-12-05", 700, "c1"), ("2026-12-06", 20, "c1", {"cartao": True, "conta": "cc", "pago": False}), ("2026-12-08", 130, "c2"), ("2026-11-30", 500, "c1"),
                      ("2026-12-09", 90, "c1", {"ajuste": True}), ("2026-12-09", 90, "c1", {"pulado": True}), ("2026-12-10", 60, "c4", {"tipo": "receita"}), ("2026-12-10", 999, "c3"))
        self.assertEqual(calc.limites_do_mes(d, date(2026, 12, 23)), [
            {"id": "c2", "nome": "Lazer", "gasto": 130, "limite": 100, "perto": True},
            {"id": "c1", "nome": "Mercado", "gasto": 720, "limite": 800, "perto": True},
            {"id": "c5", "nome": "Aulas", "gasto": 0, "limite": 100, "perto": False}], "a compra no cartão conta no dia dela; 90% já avisa")
        d["lancamentos"][0]["valor"] = 699.99
        self.assertFalse(calc.limites_do_mes(d, date(2026, 12, 23))[1]["perto"], "um centavo antes dos 90%")
        self.assertEqual(calc.limites_do_mes({"categorias": [self.CATS[2]]}, date(2026, 12, 23)), [], "nenhuma com limite")
        self.assertEqual(calc.limites_do_mes({}), [])

    def test_o_mes_e_o_do_caixa(self):
        """Com O mês fecha no dia 10, 5 de dezembro é novembro; o fixo que falta lançar entra."""
        d = self.casa(("2026-12-05", 90, "c2"), ("2026-12-11", 40, "c2"), ajustes={"mes_fecha": "dia", "mes_dia": 10},
                      recorrencias=[{"id": "r", "tipo": "despesa", "descricao": "Feira", "valor": 300, "dia": 15, "inicio": "2026-12", "categoria": "c1"}])
        gasto = lambda hoje: {x["nome"]: x["gasto"] for x in calc.limites_do_mes(d, hoje)}  # noqa: E731
        self.assertEqual(gasto(date(2026, 12, 9)), {"Lazer": 90, "Aulas": 0, "Mercado": 0})
        self.assertEqual(gasto(date(2026, 12, 11)), {"Lazer": 40, "Aulas": 0, "Mercado": 300})
        self.assertEqual(calc.gastos_comp(d, "2026-11"), {"c2": 90})

    def test_como_esta(self):
        como = lambda g: calc.limite_como({"gasto": g, "limite": 100})  # noqa: E731
        self.assertEqual([como(95), como(100), como(100.01)], ["perto do limite", "chegou ao limite", "passou do limite"])


class TestDefinirValor(unittest.TestCase):
    """O valor novo de um investimento (o definirValor do app.js), do CorrerIA e do aporte pago."""

    def test_o_valor_e_a_data(self):
        inv = {"id": "i", "nome": "CDB Sol", "valor": 100, "indexador": "parado"}
        calc.definir_valor(inv, 250.129, date(2026, 11, 15), INDICES, True, date(2026, 11, 15))
        self.assertEqual((inv["valor"], inv["data_valor"]), (250.13, "2026-11-15"))
        self.assertRegex(inv["atualizado_em"], r"^\d{4}-\d\d-\d\dT")

    def test_um_bem_separado_divide_na_proporcao(self):
        inv = {"id": "b", "tipo": "bens", "nome": "Casa montada", "valor": 300, "indexador": "deprecia", "data_valor": "2026-11-15",
               "partes": [{"categoria": "outros", "valor": 100, "taxa": 10}, {"categoria": "imoveis", "valor": 200, "taxa": 0}]}
        calc.definir_valor(inv, 600, date(2026, 11, 15), INDICES, True, date(2026, 11, 15))
        self.assertEqual([p["valor"] for p in inv["partes"]], [200, 400])
        self.assertEqual(inv["valor"], 600)
        inv["partes"].append("lixo")
        calc.definir_valor(inv, 900, date(2026, 11, 15), INDICES, True, date(2026, 11, 15))
        self.assertEqual((inv["valor"], [p["valor"] for p in inv["partes"][:2]]), (900, [200, 400]), "com uma parte estragada, só o total")


class TestSalarioFixo1157(unittest.TestCase):
    """1.157.0 (o dono: "ele deve ser fixa (ou seja, não posso eliminar ou alterar o nome da salário)"): o Salário volta e fica
    com o nome e o tipo de sempre."""

    def test_volta_antes_do_primeiro_recebimento(self):
        cats = [{"id": "c-x", "nome": "Mercado", "tipo": "despesa"}, {"id": "c-r", "nome": "Freela", "tipo": "receita"}]
        self.assertIs(calc.salario_fixo(cats), cats)
        self.assertEqual([c["id"] for c in cats], ["c-x", "c-salario", "c-r"])
        self.assertEqual((cats[1]["nome"], cats[1]["tipo"]), ("Salário", "receita"))
        so_gastos = [{"id": "c-x", "nome": "Mercado", "tipo": "despesa"}]
        self.assertEqual([c["id"] for c in calc.salario_fixo(so_gastos)], ["c-x", "c-salario"], "sem recebimento, no fim")

    def test_o_nome_e_o_tipo_de_sempre(self):
        cats = [{"id": "c-salario", "nome": "Ordenado", "tipo": "despesa", "cor": "#3CCBDA"}]
        calc.salario_fixo(cats)
        self.assertEqual(cats, [{"id": "c-salario", "nome": "Salário", "tipo": "receita", "cor": "#3CCBDA"}], "a cor fica")


class TestFimDeSemana1152(unittest.TestCase):
    """1.152.0 (o dono, com o print do Todo dia 10: "precisamos de opção para indicar que se a data cai em final de semana
    ele deve jogar para a próxima segunda"): o fds do fixo. 10/01/2027 é um domingo; 31/01/2026 e 28/02/2026, sábados;
    01/02/2026, um domingo. Dados inventados."""

    def test_ajusta_fds(self):
        dom, sab, qui = date(2027, 1, 10), date(2027, 1, 9), date(2026, 12, 10)
        self.assertEqual(calc.ajusta_fds(dom, "seg"), date(2027, 1, 11))
        self.assertEqual(calc.ajusta_fds(sab, "seg"), date(2027, 1, 11))
        self.assertEqual(calc.ajusta_fds(dom, "sex"), date(2027, 1, 8))
        self.assertEqual(calc.ajusta_fds(sab, "sex"), date(2027, 1, 8))
        self.assertEqual(calc.ajusta_fds(qui, "seg"), qui, "no meio da semana, o dia mesmo")
        self.assertEqual(calc.ajusta_fds(dom, ""), dom)
        self.assertEqual(calc.ajusta_fds(dom, "outro"), dom)

    def test_data_fixo(self):
        r = {"id": "r1", "dia": 10, "fds": "seg"}
        self.assertEqual(calc.data_fixo_ym(r, "2027-01"), date(2027, 1, 11))
        self.assertEqual(calc.data_fixo_ym(r, "2026-12"), date(2026, 12, 10))
        self.assertEqual(calc.data_fixo_ym({"dia": 31, "fds": "seg"}, "2026-01"), date(2026, 2, 2), "para o mês seguinte")
        self.assertEqual(calc.data_fixo_ym({"dia": 31}, "2026-01"), date(2026, 1, 31))
        self.assertEqual(calc.fds_de(r), "seg")
        self.assertEqual(calc.fds_de({"fds": "x"}), "")
        self.assertEqual(calc.data_vinculo({"vinculo": "r1", "competencia": "2027-01"}, {"recorrencias": [dict(r, inicio="2026-01")], "lancamentos": []}),
                         date(2027, 1, 11), "o plano de saúde descontado do salário vai junto")

    def dados(self, *fixos):
        return {"recorrencias": [dict(r, inicio="2025-12", tipo="despesa", valor=10) for r in fixos], "lancamentos": [], "bancos": [], "ajustes": {}}

    def test_ocorrencias_do_mes_e_do_periodo(self):
        d = self.dados({"id": "r10", "dia": 10, "fds": "seg"}, {"id": "r31", "dia": 31, "fds": "seg"}, {"id": "r1", "dia": 1, "fds": "sex"})
        jan27 = {o["recorrencia"]: o["data"] for o in calc.ocorrencias_mes(d, "2027-01")}
        self.assertEqual(jan27["r10"], "2027-01-11")
        per = lambda a, b: sorted((o["recorrencia"], o["competencia"], o["data"]) for o in calc.ocorrencias_periodo(d, a, b))
        jan26 = per(date(2026, 1, 1), date(2026, 1, 31))
        self.assertIn(("r1", "2026-02", "2026-01-30"), jan26, "o do dia 1 de fevereiro (domingo) volta para a sexta de janeiro")
        self.assertNotIn("r31", [x[0] for x in jan26], "o 31 de janeiro (sábado) vai para fevereiro")
        fev26 = per(date(2026, 2, 1), date(2026, 2, 28))
        self.assertIn(("r31", "2026-01", "2026-02-02"), fev26)
        self.assertNotIn(("r31", "2026-02", "2026-03-02"), fev26, "o de fevereiro (28, sábado) vai para março")
        self.assertIn(("r1", "2026-03", "2026-02-27"), fev26, "o de março (1, domingo) volta para a sexta de fevereiro")
        self.assertIn(("r1", "2026-02", "2026-01-30"), jan26)
        self.assertEqual(len([x for x in per(date(2026, 1, 1), date(2026, 12, 31)) if x[0] == "r31"]), 12, "nenhum repetido")

    def test_o_mes_fecha_no_salario(self):
        d = self.dados()
        d["recorrencias"] = [{"id": "r-sal", "tipo": "receita", "descricao": "Salário", "valor": 100, "dia": 10, "fds": "seg", "inicio": "2026-01"}]
        d["ajustes"] = {"mes_fecha": "salario", "mes_fixo": "r-sal"}
        self.assertEqual(calc.fim_comp(d, "2026-12"), date(2027, 1, 11), "o salário de janeiro, na segunda")
        self.assertEqual(calc.ini_comp(d, "2027-01"), date(2027, 1, 12))
        self.assertEqual(calc.comp_ym(d, date(2027, 1, 11)), "2026-12")

    def test_realinhar(self):
        antes = {"id": "r10", "dia": 10}
        r = dict(antes, fds="seg")
        d = {"lancamentos": [
            {"id": "a", "recorrencia": "r10", "competencia": "2027-01", "data": "2027-01-10"},
            {"id": "b", "recorrencia": "r10", "competencia": "2027-01", "data": "2027-01-10", "pago": True},
            {"id": "c", "recorrencia": "r10", "competencia": "2027-01", "data": "2027-01-15"},
            {"id": "d", "recorrencia": "r10", "competencia": "2026-01", "data": "2026-01-10"},
            {"id": "e", "recorrencia": "r10", "competencia": "2027-01", "data": "2027-01-10", "pulado": True},
            {"id": "f", "recorrencia": "outro", "competencia": "2027-01", "data": "2027-01-10"},
            {"id": "g", "recorrencia": "r10", "competencia": "2027-02", "data": "2027-02-10"}]}
        self.assertEqual(calc.realinhar(d, antes, r, "2026-12"), 1)
        self.assertEqual({l["id"]: l["data"] for l in d["lancamentos"]},
                         {"a": "2027-01-11", "b": "2027-01-10", "c": "2027-01-15", "d": "2026-01-10", "e": "2027-01-10", "f": "2027-01-10",
                          "g": "2027-02-10"}, "só o não pago, no dia da regra de antes; fevereiro (quarta) fica")


class TestFeriados1165(unittest.TestCase):
    """1.165.0 (o dono: «a conta que vence num feriado vai para o próximo dia útil, junto com a regra do fim de semana»): os
    feriados nacionais (sem internet, pela conta: as datas fixas e, pela Páscoa, o Carnaval, a Sexta-feira Santa e o Corpus
    Christi) e o fds do fixo pulando o feriado. 21/04/2026 (Tiradentes) é uma terça; 03/04/2026, a Sexta-feira Santa."""

    def tearDown(self):
        calc.FERIADOS = {}

    def test_pascoa(self):
        for a, md in {2000: (4, 23), 2019: (4, 21), 2024: (3, 31), 2026: (4, 5), 2027: (3, 28), 2038: (4, 25), 2285: (3, 22)}.items():
            self.assertEqual(calc.pascoa(a), date(a, *md), a)

    def test_os_feriados_de_2026_como_os_da_brasilapi(self):
        f = calc.feriados_calculados(2026)
        self.assertEqual(f, {"2026-01-01": "Confraternização mundial", "2026-02-16": "Carnaval", "2026-02-17": "Carnaval",
                             "2026-04-03": "Sexta-feira Santa", "2026-04-05": "Páscoa", "2026-04-21": "Tiradentes",
                             "2026-05-01": "Dia do trabalho", "2026-06-04": "Corpus Christi", "2026-09-07": "Independência do Brasil",
                             "2026-10-12": "Nossa Senhora Aparecida", "2026-11-02": "Finados", "2026-11-15": "Proclamação da República",
                             "2026-11-20": "Dia da consciência negra", "2026-12-25": "Natal"})
        self.assertEqual(list(f), sorted(f), "em ordem")
        self.assertNotIn("2023-11-20", calc.feriados_calculados(2023), "a Consciência negra é nacional desde 2024")
        self.assertEqual(calc.feriados_calculados(2030)["2030-04-21"], "Tiradentes", "Tiradentes no domingo de Páscoa")

    def test_feriado_e_dia_util(self):
        self.assertEqual(calc.feriado(date(2026, 4, 21)), "Tiradentes")
        self.assertEqual(calc.feriado("2026-12-25T10:00"), "Natal")
        self.assertEqual(calc.feriado(date(2026, 4, 22)), "")
        for ruim in (None, "", "ontem", "2026-4-21"):
            self.assertEqual(calc.feriado(ruim), "")
        self.assertFalse(calc.dia_util(date(2026, 4, 21)))
        self.assertFalse(calc.dia_util(date(2026, 4, 25)), "sábado")
        self.assertTrue(calc.dia_util(date(2026, 4, 22)))

    def test_os_dias_uteis_sem_os_feriados(self):
        """1.165.0 (o Salário por hora e o rendimento dos investimentos, base 252): o feriado nacional em dia de semana não é
        dia útil; o do fim de semana não sai duas vezes."""
        self.assertEqual(calc.dias_uteis(date(2025, 1, 6), date(2025, 12, 24)), 245, "252 de segunda a sexta, menos 7 feriados")
        self.assertEqual(calc.dias_uteis(date(2026, 12, 24), date(2026, 12, 28)), 1, "o Natal (sexta): só a segunda")
        self.assertEqual(calc.dias_uteis(date(2026, 11, 13), date(2026, 11, 16)), 1, "15/11 é domingo: só a segunda")
        self.assertEqual(calc.dias_uteis(date(2026, 11, 2), date(2026, 11, 3)), 1, "o dia de partida (Finados) não entra")
        self.assertEqual(calc.dias_uteis(date(2026, 12, 31), date(2027, 1, 4)), 1, "na virada do ano: 1º de janeiro de 2027 é sexta")
        self.assertEqual(calc.dias_uteis(date(2026, 4, 20), date(2026, 4, 21)), 0, "só Tiradentes")
        calc.FERIADOS = {2026: {"2026-12-24": "Feriado inventado"}}
        self.assertEqual(calc.dias_uteis(date(2026, 12, 23), date(2026, 12, 28)), 2, "os da BrasilAPI: o 24 sai, o 25 fica")

    def test_os_da_brasilapi_valem_no_lugar_da_conta(self):
        calc.FERIADOS = {2026: {"2026-03-19": "Feriado inventado"}}
        self.assertEqual(calc.feriado(date(2026, 3, 19)), "Feriado inventado")
        self.assertEqual(calc.feriado(date(2026, 4, 21)), "", "o ano que veio da BrasilAPI vale inteiro")
        self.assertEqual(calc.feriado(date(2027, 4, 21)), "Tiradentes", "o ano que não veio, pela conta")
        self.assertEqual(calc.feriados_do_ano(2027), calc.feriados_calculados(2027))

    def test_o_fixo_pula_o_feriado(self):
        self.assertEqual(calc.ajusta_fds(date(2026, 4, 21), "seg"), date(2026, 4, 22), "Tiradentes: a quarta")
        self.assertEqual(calc.ajusta_fds(date(2026, 4, 21), "sex"), date(2026, 4, 20))
        self.assertEqual(calc.ajusta_fds(date(2026, 4, 3), "sex"), date(2026, 4, 2), "Sexta-feira Santa: a quinta")
        self.assertEqual(calc.ajusta_fds(date(2026, 4, 4), "sex"), date(2026, 4, 2), "o sábado depois da Sexta-feira Santa também")
        self.assertEqual(calc.ajusta_fds(date(2026, 2, 15), "seg"), date(2026, 2, 18), "domingo de Carnaval: a quarta de Cinzas")
        self.assertEqual(calc.ajusta_fds(date(2027, 1, 1), "seg"), date(2027, 1, 4), "1º de janeiro na sexta: a segunda")
        self.assertEqual(calc.ajusta_fds(date(2026, 4, 21), ""), date(2026, 4, 21), "No mesmo dia")
        self.assertEqual(calc.data_fixo_ym({"dia": 21, "fds": "seg"}, "2026-04"), date(2026, 4, 22))
        self.assertEqual(calc.data_fixo_ym({"dia": 2, "fds": "seg"}, "2026-11"), date(2026, 11, 3), "Finados")
        self.assertIn("feriado", calc.FDS_TXT["seg"])

    def test_realinhar_feriados(self):
        d = {"recorrencias": [{"id": "r21", "dia": 21, "fds": "seg"}, {"id": "r-sem", "dia": 21}],
             "lancamentos": [
                 {"id": "a", "recorrencia": "r21", "competencia": "2026-04", "data": "2026-04-21"},
                 {"id": "b", "recorrencia": "r21", "competencia": "2026-04", "data": "2026-04-21", "pago": True},
                 {"id": "c", "recorrencia": "r21", "competencia": "2026-04", "data": "2026-04-15"},
                 {"id": "d", "recorrencia": "r21", "competencia": "2026-03", "data": "2026-03-23"},
                 {"id": "e", "recorrencia": "r-sem", "competencia": "2026-04", "data": "2026-04-21"},
                 {"id": "f", "recorrencia": "r21", "competencia": "2025-04", "data": "2025-04-21"},
                 {"id": "g", "recorrencia": "r21", "competencia": "2026-04", "data": "2026-04-21", "pulado": True},
                 {"id": "h", "recorrencia": "r21", "competencia": "x", "data": "2026-04-21"}]}
        self.assertEqual(calc.realinhar_feriados(d, "2026-01"), 1)
        self.assertEqual({l["id"]: l["data"] for l in d["lancamentos"]},
                         {"a": "2026-04-22", "b": "2026-04-21", "c": "2026-04-15", "d": "2026-03-23", "e": "2026-04-21",
                          "f": "2025-04-21", "g": "2026-04-21", "h": "2026-04-21"},
                         "só o não pago no dia da regra só do fim de semana; o antes de desde fica")
        self.assertEqual(calc.realinhar_feriados(d, "2026-01"), 0, "uma vez só")
        self.assertEqual(calc.realinhar_feriados({"recorrencias": [], "lancamentos": d["lancamentos"]}, "2026-01"), 0)
