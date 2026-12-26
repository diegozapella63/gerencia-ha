"""ferramentas.py: o que o CorrerIA (WhatsApp, Claude e Gemini) lê e grava no GerencIA. Com a data fixa e dados
inventados (Ana, Banco Azul). As regras são as da tela: parcelas, cartão (paga com a fatura), fixo do mês, aporte."""
import json
import re
import unittest
from datetime import date

from tests.base import importar_servidor
importar_servidor()
import calc  # noqa: E402
import ferramentas as F  # noqa: E402
import graficos  # noqa: E402
from tests.test_integracao import dados as dados_base  # noqa: E402

HOJE = date(2026, 11, 15)


def dados():
    d = dados_base()
    d["categorias"] = calc.categorias_padrao() + d["categorias"]
    d["investimentos"] = [
        {"id": "i1", "nome": "CDB Azul", "banco": "b1", "tipo": "cdb", "valor": 10000, "data_valor": "2026-11-15", "indexador": "cdi_pct", "taxa": 100, "liquidez": "diaria"},
        {"id": "i2", "nome": "Poupança do Beto", "banco": "b1", "tipo": "poupanca", "valor": 800, "data_valor": "2026-11-15", "indexador": "poupanca",
         "taxa": 0, "liquidez": "diaria", "titular": "terceiros", "terceiro": "Beto"},
    ]
    d["indices"] = {"cdi": 10.65, "selic": 10.75, "ipca": 4.5, "tr": 0.1}
    d["ajustes"] = {}
    return d


def chamar(nome, args, d, bens=None):
    return F.chamar(nome, args, d, HOJE, bens=bens)


def json_de(nome, args, d):
    t, mudou = chamar(nome, args, d)
    assert not mudou
    return json.loads(t)


class TestLista(unittest.TestCase):
    def test_formato_do_contrato(self):
        fs = F.lista()
        nomes = [f["nome"] for f in fs]
        self.assertEqual(nomes, ["resumo", "agora", "lancamentos", "comparar_meses", "fora_do_padrao", "previsao_mes", "indicadores", "cotas", "conta_de_luz", "cambio", "projecao", "contas_a_pagar", "investimentos", "cadastros", "bancos_do_brasil", "faturas_do_email", "beneficios", "metas", "gastos_mes", "assinaturas", "imposto_de_renda", "contas_do_ano", "oportunidades", "dicas", "ler_arquivo", "identificar_beneficios", "horas", "conferir_agora", "procurar_beneficios", "beneficios_sozinho", "fazer_backup", "lancar",
                                 "editar_lancamento", "alterar_lancamentos", "apagar_lancamento", "marcar_pago", "atualizar_investimento",
                                 "transferir_investimento", "apagar_investimento", "novo_investimento",
                                 "ajustar_saldo", "lancar_fatura_do_email", "ignorar_fatura_do_email", "editar_fixo", "encerrar_fixo",
                                 "usar_beneficio", "novo_beneficio", "editar_beneficio", "nova_meta", "editar_meta", "novo_programa_milhas", "atualizar_milhas", "nova_categoria", "editar_categoria", "editar_banco", "depreciacao", "regra_remetente", "dispensar_dica", "lancar_horas", "apagar_horas", "nao_trabalhei", "salario_por_hora", "mes_fecha", "avisos_do_que_vence", "guardar_contas_do_ano", "novo_banco", "novo_fixo"])
        for f in fs:
            self.assertRegex(f["nome"], r"^[a-z0-9_]{1,40}$")
            self.assertTrue(f["titulo"] and f["descricao"])
            self.assertEqual((f["entrada"]["type"], f["entrada"]["additionalProperties"]), ("object", False))
            self.assertTrue(set(f["entrada"]["required"]) <= set(f["entrada"]["properties"]), f["nome"])
            self.assertIsInstance(f["grava"], bool)
            self.assertIsInstance(f["apaga"], bool)
        self.assertEqual([f["nome"] for f in fs if f["apaga"]], ["apagar_lancamento", "transferir_investimento", "apagar_investimento", "encerrar_fixo", "editar_beneficio",
                                                                 "editar_meta", "editar_categoria", "regra_remetente", "apagar_horas"])
        self.assertEqual([f["nome"] for f in fs if not f["grava"]], nomes[:27])
        json.dumps(fs)  # vai como JSON

    def test_desconhecida(self):
        with self.assertRaises(LookupError):
            chamar("sacar", {}, dados())


class TestArgumentos(unittest.TestCase):
    def test_o_argumento_que_a_ferramenta_nao_tem_e_erro(self):
        """1.192.0 (FA-L02): era jogado fora calado, e a IA dizia que tinha gravado."""
        for f in F.FERRAMENTAS:
            with self.subTest(f["nome"]), self.assertRaisesRegex(F.ErroFerramenta, r"^Argumento desconhecido: inventado\. Valem: .+\.$"):
                F.conferir_argumentos(f["nome"], {"inventado": "azul"})
        with self.assertRaises(F.ErroFerramenta) as cm:
            F.conferir_argumentos("usar_beneficio", {"beneficio": "b1", "tom": 1, "cor": "azul"})
        campos = list(F.POR_NOME["usar_beneficio"]["entrada"]["properties"])
        self.assertEqual(str(cm.exception), f"Argumento desconhecido: cor, tom. Valem: {', '.join(campos)}.")
        with self.assertRaisesRegex(F.ErroFerramenta, "Valem: nenhum"):
            F.conferir_argumentos("agora", {"cor": "azul"})

    def test_o_que_ela_tem_passa(self):
        for f in F.FERRAMENTAS:
            F.conferir_argumentos(f["nome"], {k: None for k in f["entrada"].get("properties") or {}})
            F.conferir_argumentos(f["nome"], {})
            F.conferir_argumentos(f["nome"], None)
        F.conferir_argumentos("nao_existe", {"cor": "azul"})  # quem diz que ela não existe é o chamar

    def test_pelo_servidor_nada_e_gravado(self):
        S = importar_servidor()
        S.salvar(dict(S.vazio(), bancos=[{"id": "k1", "nome": "Banco Lua", "contas": [{"id": "c1", "pessoa": "Ana"}]}]), versao=False)
        rev = S.ler()["rev"]
        with self.assertRaisesRegex(F.ErroFerramenta, "Argumento desconhecido: parcela_da_vez"):
            S.usar_ferramenta({"nome": "lancar", "argumentos": {"tipo": "despesa", "descricao": "Mercado", "valor": 10, "parcela_da_vez": 2}})
        self.assertEqual((S.ler()["rev"], S.ler()["lancamentos"]), (rev, []))
        self.assertIn("Mercado", S.usar_ferramenta({"nome": "lancar", "argumentos": {"tipo": "despesa", "descricao": "Mercado", "valor": 10}})["texto"])
        self.assertEqual(len(S.ler()["lancamentos"]), 1)


class TestLeitura(unittest.TestCase):
    def test_resumo_e_o_da_ia_do_app(self):
        t, mudou = chamar("resumo", {}, dados())
        self.assertFalse(mudou)
        self.assertIn("Hoje é domingo, 15/11/2026.", t)
        self.assertIn("v:r-net:2026-11 | Internet", t, "com os ids das contas")

    def test_lancamentos_do_mes(self):
        r = json_de("lancamentos", {}, dados())
        self.assertEqual(r["periodo"], {"de": "2026-11-01", "ate": "2026-11-30"})
        por_id = {x.get("id"): x for x in r["lancamentos"]}
        self.assertNotIn("l-pulado", por_id)
        self.assertEqual(por_id["v:r-net:2026-11"]["fixo"], "ainda não lançado", "o fixo do mês, com o id que paga")
        self.assertEqual(por_id["k1"]["conta"], "Banco Azul · Ana · cartão de crédito")
        self.assertEqual(por_id["k1"]["data_caixa"], "2026-12-10", "a compra no cartão sai na fatura")
        self.assertEqual(por_id["l-aj"]["tipo"], "ajuste de saldo")
        # 1.192.0: o estorno da compra no cartão desconta das saídas, não é um recebimento
        self.assertEqual(r["entradas"], 5000 + 3000)
        self.assertEqual((por_id["k3"]["tipo"], por_id["k3"]["situacao"], por_id["k3"]["data_caixa"]), ("estorno", "descontado", "2026-12-10"))
        self.assertAlmostEqual(r["saidas"], sum(x["valor"] for x in r["lancamentos"] if x["tipo"] == "gasto") - 15, places=2)
        self.assertEqual(r["gastos_por_categoria"]["Casa"], 300.46)
        self.assertNotIn("Ajuste", json.dumps(r["gastos_por_categoria"]))
        datas = [x["data"] for x in r["lancamentos"]]
        self.assertEqual(datas, sorted(datas, reverse=True))

    def test_lancamentos_filtros_e_limite(self):
        d = dados()
        r = json_de("lancamentos", {"busca": "mercado"}, d)
        self.assertEqual([x["id"] for x in r["lancamentos"]], ["k1"])
        r = json_de("lancamentos", {"tipo": "receita"}, d)
        self.assertEqual({x["descricao"] for x in r["lancamentos"]}, {"Salário", "Salário fixo", "Estorno"})
        r = json_de("lancamentos", {"categoria": "casa"}, d)
        self.assertEqual({x["descricao"] for x in r["lancamentos"]}, {"Luz", "Internet"})
        r = json_de("lancamentos", {"conta": "Banco Azul", "limite": 2}, d)
        self.assertEqual((r["encontrados"], r["mostrando"]), (3, 2))
        r = json_de("lancamentos", {"de": "2026-10-01", "ate": "2026-10-31"}, d)
        self.assertEqual({x["descricao"] for x in r["lancamentos"]}, {"Atrasada", "Internet", "Salário fixo", "Sem id"})
        with self.assertRaisesRegex(F.ErroFerramenta, "Período grande demais"):
            chamar("lancamentos", {"de": "2024-01-01", "ate": "2026-01-01"}, d)
        with self.assertRaisesRegex(F.ErroFerramenta, "antes do começo"):
            chamar("lancamentos", {"de": "2026-11-10", "ate": "2026-11-01"}, d)
        with self.assertRaisesRegex(F.ErroFerramenta, "Data inválida|De inválida"):
            chamar("lancamentos", {"de": "ontem à noite"}, d)

    def test_contas_a_pagar(self):
        r = json_de("contas_a_pagar", {}, dados())
        ids = [c["id"] for c in r["contas"]]
        self.assertIn("f:cc|2026-12-10", ids, "a fatura do cartão")
        self.assertIn("v:r-net:2026-11", ids)
        f = next(c for c in r["contas"] if c["id"] == "f:cc|2026-12-10")
        self.assertEqual((f["tipo"], f["valor"], f["situacao"]), ("fatura", 125.0, "a pagar"))
        self.assertGreater(r["atrasadas"], 0)

    def test_investimentos_e_cadastros(self):
        d = dados()
        r = json_de("investimentos", {}, d)
        self.assertEqual(r["patrimonio"]["de_outras_pessoas"], 800.0)
        # 1.78.0: o patrimônio da tela: só o seu (investido mais os bens), com os bens da casa do InventarIA
        self.assertEqual(r["patrimonio"]["patrimonio"], r["patrimonio"]["investido"] + r["patrimonio"]["bens"])
        com = json.loads(chamar("investimentos", {}, d, bens={"ok": True, "hoje": 12345.67, "n": 3})[0])["patrimonio"]
        self.assertEqual(com["bens_da_casa"], {"valor_hoje": 12345.67, "itens": 3, "de_onde": "InventarIA, com a depreciação de cada categoria"})
        self.assertAlmostEqual(com["patrimonio"], r["patrimonio"]["patrimonio"] + 12345.67, places=2)
        self.assertIn("R$ 12.345,67", chamar("resumo", {}, d, bens={"ok": True, "hoje": 12345.67, "n": 3})[0])
        i2 = next(i for i in r["investimentos"] if i["id"] == "i2")
        self.assertEqual((i2["de_quem"], i2["banco"], i2["liquidez"]), ("Beto", "Banco Azul", "diária"))
        c = json_de("cadastros", {}, d)
        self.assertEqual(c["contas"], [{"id": "cc", "nome": "Banco Azul · Ana", "banco": "Banco Azul", "pessoa": "Ana", "cartao_de_debito": True,
                                        "cartao_de_credito": {"fecha_dia": 5, "vence_dia": 10}}])
        # 1.183.0 (o dono: "as categorias (e acho que até os bancos tem cores) porque não usar elas aqui"): a cor do banco na
        # conta e no banco, e a da categoria, quando há
        d["bancos"][0]["cor"] = "#62B5FF"
        d.setdefault("categorias", []).append({"id": "cat-exemplo", "nome": "Feira", "tipo": "despesa", "cor": "#8BD45F"})
        cc = json_de("cadastros", {}, d)
        self.assertEqual(cc["contas"][0]["cor"], "#62B5FF")
        self.assertEqual(cc["bancos"][0]["cor"], "#62B5FF")
        self.assertEqual(next(x for x in cc["categorias"] if x["id"] == "cat-exemplo")["cor"], "#8BD45F")
        del d["bancos"][0]["cor"]
        d["categorias"].pop()
        d["bancos"][0]["contas"][0]["debito"] = False
        self.assertFalse(json_de("cadastros", {}, d)["contas"][0]["cartao_de_debito"], "1.57.0: sem cartão de débito")
        del d["bancos"][0]["contas"][0]["debito"]
        # 1.62.0: os cartões globais, cada um com a moeda; o de crédito diz se tem adicional
        d["bancos"][0]["contas"][0].update(debito_global="USD", credito_global="EUR", credito_global_adicional=True)
        g = json_de("cadastros", {}, d)["contas"][0]
        self.assertEqual((g["cartao_de_debito_global"], g["cartao_de_credito_global"]), ({"moeda": "USD", "adicional": False}, {"moeda": "EUR", "adicional": True}))
        d["bancos"][0]["contas"][0].update(debito_global_adicional=True, debito_global_para="Ana")  # 1.77.0: o adicional do débito global
        self.assertEqual(json_de("cadastros", {}, d)["contas"][0]["cartao_de_debito_global"], {"moeda": "USD", "adicional": True, "adicional_para": "Ana"})
        for k in ("debito_global_adicional", "debito_global_para"):
            del d["bancos"][0]["contas"][0][k]
        d["bancos"][0]["contas"][0]["credito_global_para"] = "Beto"
        self.assertEqual(json_de("cadastros", {}, d)["contas"][0]["cartao_de_credito_global"], {"moeda": "EUR", "adicional": True, "adicional_para": "Beto"}, "1.74.2")
        del d["bancos"][0]["contas"][0]["credito_global_para"]
        d["bancos"][0]["contas"][0].update(cartao=True, adicionais=[{"id": "a1", "pessoa": "Beto", "mesmo_limite": True}])
        self.assertEqual(json_de("cadastros", {}, d)["contas"][0]["cartao_de_credito"]["adicionais"], [{"pessoa": "Beto", "limite": "o mesmo do cartão principal"}], "1.74.3")
        del d["bancos"][0]["contas"][0]["adicionais"]
        for k in ("debito_global", "credito_global", "credito_global_adicional"):
            del d["bancos"][0]["contas"][0][k]
        self.assertEqual(c["pessoas_terceiros"], ["Beto"])
        d["bancos"][0]["contas"][0].update(limite=5000, adicionais=[{"id": "a1", "pessoa": "Beto", "limite": 1500}, {"id": "a2", "pessoa": ""}])
        cc = json_de("cadastros", {}, d)["contas"][0]["cartao_de_credito"]
        self.assertEqual(cc, {"fecha_dia": 5, "vence_dia": 10, "limite": 5000, "adicionais": [{"pessoa": "Beto", "limite": 1500}]}, "o limite e os adicionais")
        self.assertIn("cdb", c["tipos_investimento"])
        self.assertEqual(c["fixos"][0]["id"], "r-net")


class TestLancar(unittest.TestCase):
    def test_gasto_simples_pago_pela_data(self):
        d = dados()
        t, mudou = chamar("lancar", {"tipo": "despesa", "descricao": "Padaria", "valor": "12,50", "categoria": "Mercado", "data": "ontem"}, d)
        self.assertTrue(mudou)
        l = d["lancamentos"][-1]
        self.assertEqual((l["descricao"], l["valor"], l["data"], l["categoria"], l["pago"], l["cartao"]), ("Padaria", 12.5, "2026-11-14", "c-mercado", True, False))
        self.assertTrue(t.startswith("Lançado: Padaria · R$ 12,50 · 14/11/2026 · Mercado · pago. id: "))
        chamar("lancar", {"tipo": "receita", "descricao": "Pix do João", "valor": 50, "data": "2026-11-30"}, d)
        l = d["lancamentos"][-1]
        self.assertEqual((l["categoria"], l["pago"]), ("c-outros-receb", False), "sem categoria: Outros; no futuro: a receber")

    def test_no_cartao_segue_a_fatura(self):
        d = dados()
        t, _ = chamar("lancar", {"tipo": "despesa", "descricao": "Posto", "valor": 200, "conta": "Banco Azul · Ana", "cartao": True}, d)
        self.assertFalse(d["lancamentos"][-1]["pago"], "a fatura vence em 10/12")
        self.assertIn("cartão de crédito, fatura de 10/12/2026", t)
        with self.assertRaisesRegex(F.ErroFerramenta, "Diga a conta do cartão"):
            chamar("lancar", {"tipo": "despesa", "descricao": "X", "valor": 1, "cartao": True}, d)

    def test_parcelado(self):
        d = dados()
        antes = len(d["lancamentos"])
        t, _ = chamar("lancar", {"tipo": "despesa", "descricao": "Geladeira", "valor": 250, "parcelas": 10, "parcela_atual": 3,
                                 "data": "2026-11-12", "conta": "cc", "cartao": True}, d)
        novos = d["lancamentos"][antes:]
        self.assertEqual([x["parcela"] for x in novos], [f"{p}/10" for p in range(3, 11)])
        self.assertEqual(novos[1]["data"], "2026-12-12")
        self.assertEqual(len({x["grupo"] for x in novos}), 1)
        self.assertTrue(all(not x["pago"] for x in novos))
        self.assertTrue(t.startswith("Lançadas 8 parcelas de R$ 250,00 (3/10 a 10/10), de 12/11/2026 a 12/06/2027."))
        with self.assertRaisesRegex(F.ErroFerramenta, "parcela_atual"):
            chamar("lancar", {"tipo": "despesa", "descricao": "X", "valor": 1, "parcelas": 3, "parcela_atual": 5}, d)

    def test_parcelado_pelo_total(self):
        """1.192.0: com o valor_total, as parcelas somam o total da compra, com a diferença na última, como na tela."""
        for total, n, cada, ultima in ((100, 3, 33.33, 33.34), (64.35, 3, 21.45, 21.45), (10, 3, 3.33, 3.34), (0.05, 3, 0.01, 0.03), (1234.56, 7, 176.36, 176.40)):
            d = dados()
            antes = len(d["lancamentos"])
            t, _ = chamar("lancar", {"tipo": "despesa", "descricao": "Mercado", "valor": round(total / n, 2) or 0.01, "valor_total": total, "parcelas": n,
                                     "data": "2026-11-12", "conta": "cc", "cartao": True}, d)
            novos = d["lancamentos"][antes:]
            self.assertEqual([x["valor"] for x in novos], [cada] * (n - 1) + [ultima], total)
            self.assertAlmostEqual(sum(x["valor"] for x in novos), total, places=2)
            self.assertEqual(", a última de " in t, cada != ultima, t)
        # da terceira em diante: as que faltam da mesma divisão, e não o total de novo
        d = dados()
        antes = len(d["lancamentos"])
        chamar("lancar", {"tipo": "despesa", "descricao": "Sofá", "valor": 33.33, "valor_total": 100, "parcelas": 3, "parcela_atual": 2,
                          "data": "2026-11-12", "conta": "cc", "cartao": True}, d)
        self.assertEqual([(x["parcela"], x["valor"]) for x in d["lancamentos"][antes:]], [("2/3", 33.33), ("3/3", 33.34)])
        base = {"tipo": "despesa", "descricao": "X", "valor": 1, "conta": "cc", "cartao": True}
        for extra, frase in (({"valor_total": 100}, "só em parcelas"), ({"valor_total": 0, "parcelas": 3}, "inválido"),
                             ({"valor_total": 0.02, "parcelas": 3}, "pequeno demais")):
            with self.assertRaisesRegex(F.ErroFerramenta, frase):
                chamar("lancar", dict(base, **extra), d)
        self.assertEqual(len(d["lancamentos"]), antes + 2, "o que deu erro não entra")

    def test_aporte_e_aviso_de_repetido(self):
        d = dados()
        chamar("lancar", {"tipo": "despesa", "descricao": "Aplicação", "valor": 500, "categoria": "c-investimentos"}, d)
        self.assertTrue(d["lancamentos"][-1]["aporte"])
        t, _ = chamar("lancar", {"tipo": "despesa", "descricao": "aplicação", "valor": 500, "categoria": "Investimentos"}, d)
        self.assertIn("Atenção: já havia um lançamento igual", t)

    def test_erros_dizem_o_que_vale(self):
        d = dados()
        casos = [({"tipo": "gasto", "descricao": "a", "valor": 1}, "tipo: despesa"), ({"tipo": "despesa", "descricao": " ", "valor": 1}, "Falta a descrição"),
                 ({"tipo": "despesa", "descricao": "a", "valor": 0}, "Valor inválido"), ({"tipo": "despesa", "descricao": "a", "valor": 1, "categoria": "Salário"}, "As de gasto: Moradia"),
                 ({"tipo": "despesa", "descricao": "a", "valor": 1, "conta": "Banco Roxo"}, "Conta não encontrada: Banco Roxo. As contas: Banco Azul · Ana (cc)"),
                 ({"tipo": "despesa", "descricao": "a", "valor": 1, "data": "31/02/2026"}, "Data inválida")]
        for args, msg in casos:
            with self.assertRaisesRegex(F.ErroFerramenta, re.escape(msg)):
                chamar("lancar", args, d)
        self.assertEqual(d["lancamentos"], dados()["lancamentos"], "nada gravado")


class TestMudar(unittest.TestCase):
    def test_editar(self):
        d = dados()
        t, _ = chamar("editar_lancamento", {"id": "l-luz", "valor": 200, "categoria": "Contas da casa", "obs": "veio alta"}, d)
        l = next(x for x in d["lancamentos"] if x["id"] == "l-luz")
        self.assertEqual((l["valor"], l["categoria"], l["obs"]), (200, "c-contas", "veio alta"))
        self.assertIn("Antes: Luz · R$ 180,46", t)
        chamar("editar_lancamento", {"id": "k2", "conta": ""}, d)
        k2 = next(x for x in d["lancamentos"] if x["id"] == "k2")
        self.assertEqual((k2["conta"], k2["cartao"]), ("", False), "sem conta, sem cartão")
        with self.assertRaisesRegex(F.ErroFerramenta, "Diga o que muda"):
            chamar("editar_lancamento", {"id": "l-luz"}, d)
        with self.assertRaisesRegex(F.ErroFerramenta, "Não encontrei o lançamento zzz"):
            chamar("editar_lancamento", {"id": "zzz", "valor": 1}, d)
        with self.assertRaisesRegex(F.ErroFerramenta, "fatura de cartão"):
            chamar("editar_lancamento", {"id": "f:cc|2026-12-10", "valor": 1}, d)

    def test_editar_o_fixo_do_mes_so_naquele_mes(self):
        d = dados()
        chamar("editar_lancamento", {"id": "v:r-net:2026-11", "valor": 130}, d)
        x = next(l for l in d["lancamentos"] if l.get("recorrencia") == "r-net")
        self.assertEqual((x["competencia"], x["valor"], x["pago"]), ("2026-11", 130, False))
        self.assertEqual(d["recorrencias"][0]["valor"], 120, "o fixo continua igual")

    def test_apagar(self):
        d = dados()
        t, _ = chamar("apagar_lancamento", {"id": "l-agua"}, d)
        self.assertFalse(any(x["id"] == "l-agua" for x in d["lancamentos"]))
        self.assertTrue(t.startswith("Apagado: Água"))
        t, _ = chamar("apagar_lancamento", {"id": "v:r-net:2026-12"}, d)
        x = next(l for l in d["lancamentos"] if l.get("recorrencia") == "r-net")
        self.assertEqual((x["competencia"], x["pulado"]), ("2026-12", True))
        self.assertTrue(t.startswith("Apagado só deste mês"))
        r = json_de("contas_a_pagar", {"de": "2026-12-01", "ate": "2026-12-31"}, d)
        self.assertNotIn("v:r-net:2026-12", [c["id"] for c in r["contas"]])

    def test_marcar_pago(self):
        d = dados()
        t, _ = chamar("marcar_pago", {"id": "v:r-net:2026-11", "valor": 125}, d)
        x = next(l for l in d["lancamentos"] if l.get("recorrencia") == "r-net")
        self.assertEqual((x["pago"], x["valor"]), (True, 125))
        self.assertTrue(t.startswith("Marcado: Internet · R$ 125,00"))
        t, _ = chamar("marcar_pago", {"id": "v:r-net:2026-11", "pago": False}, d)
        self.assertFalse(x["pago"])
        self.assertTrue(t.startswith("Desfeito: "))
        chamar("marcar_pago", {"id": "v:r-sal:2026-11"}, d)  # recebimento também
        self.assertTrue(next(l for l in d["lancamentos"] if l.get("recorrencia") == "r-sal")["pago"])
        t, _ = chamar("marcar_pago", {"id": "f:cc|2026-12-10"}, d)
        self.assertTrue(t.startswith("Paga: Fatura Banco Azul · Ana · R$ 125,00 · vence 10/12/2026 (3 compras)."))
        self.assertTrue(all(l["pago"] for l in d["lancamentos"] if l["id"] in ("k1", "k2", "k3")))
        with self.assertRaisesRegex(F.ErroFerramenta, "inteira"):
            chamar("marcar_pago", {"id": "f:cc|2026-12-10", "valor": 10}, d)
        with self.assertRaisesRegex(F.ErroFerramenta, "Fatura não encontrada"):
            chamar("marcar_pago", {"id": "f:cc|2030-01-10"}, d)
        chamar("marcar_pago", {"id": "f:cc|2026-12-10", "pago": False}, d)
        t, _ = chamar("marcar_pago", {"id": "f:cc|2026-12-10", "total_no_banco": 1000}, d)
        self.assertRegex(t, r"^Paga: .* · R\$ 1\.000,00 · vence 10/12.*Faltavam R\$ .* aqui: entrou na fatura como Diferença da fatura\.$")
        with self.assertRaisesRegex(F.ErroFerramenta, "já está paga"):
            chamar("marcar_pago", {"id": "f:cc|2026-12-10", "total_no_banco": 900}, d)
        t, _ = chamar("marcar_pago", {"id": "f:cc|2026-12-10", "pago": False}, d)
        self.assertNotIn("1.000,00", t, "desfeita, volta ao total das compras")
        self.assertFalse([l for l in d["lancamentos"] if l.get("dif_fatura")])
        t, _ = chamar("marcar_pago", {"id": "f:cc|2026-12-10", "total_no_banco": 1}, d)
        self.assertIn("Sobravam", t)
        with self.assertRaisesRegex(F.ErroFerramenta, "só numa fatura"):
            chamar("marcar_pago", {"id": "v:r-net:2026-11", "total_no_banco": 10}, d)
        with self.assertRaisesRegex(F.ErroFerramenta, "não se paga"):
            chamar("marcar_pago", {"id": "l-aj"}, d)


class TestInvestimentos(unittest.TestCase):
    def test_saldo_aporte_e_resgate(self):
        d = dados()
        t, _ = chamar("atualizar_investimento", {"id": "i1", "aporte": 3000}, d)
        self.assertEqual((d["investimentos"][0]["valor"], d["investimentos"][0]["data_valor"]), (13000, "2026-11-15"))
        self.assertEqual(t, "Atualizado: CDB Azul: R$ 10.000,00 → R$ 13.000,00 (aporte de R$ 3.000,00).")
        t, _ = chamar("atualizar_investimento", {"id": "i1", "resgate": 1000}, d)
        self.assertIn("resgate de R$ 1.000,00", t)
        chamar("atualizar_investimento", {"id": "i1", "saldo": 0}, d)
        self.assertEqual(d["investimentos"][0]["valor"], 0)
        for args, msg in (({"id": "i1"}, "Mande um só"), ({"id": "i1", "saldo": 1, "aporte": 1}, "Mande um só"),
                          ({"id": "i1", "resgate": 50}, "maior que o valor de hoje"), ({"id": "x", "saldo": 1}, "Investimento não encontrado")):
            with self.assertRaisesRegex(F.ErroFerramenta, msg):
                chamar("atualizar_investimento", args, d)

    def test_bem_com_partes_divide_o_valor(self):
        d = dados()
        d["investimentos"].append({"id": "bem", "nome": "Carro", "tipo": "bens", "indexador": "deprecia", "taxa": 0, "valor": 100,
                                   "data_valor": "2026-11-15", "partes": [{"categoria": "veiculos", "valor": 75, "taxa": 0}, {"categoria": "outros", "valor": 25, "taxa": 0}]})
        chamar("atualizar_investimento", {"id": "bem", "saldo": 200}, d)
        self.assertEqual([p["valor"] for p in d["investimentos"][-1]["partes"]], [150, 50])

    def test_novo(self):
        d = dados()
        t, _ = chamar("novo_investimento", {"nome": "Tesouro Selic", "valor": 500, "tipo": "tesouro", "banco": "Corretora Sol"}, d)
        i = d["investimentos"][-1]
        self.assertEqual((i["indexador"], i["taxa"], i["liquidez"], i["titular"]), ("selic_mais", 0, "diaria", "meu"))
        b = d["bancos"][-1]
        self.assertEqual((b["nome"], i["banco"]), ("Corretora Sol", b["id"]), "banco novo")
        self.assertNotEqual(b["cor"], d["bancos"][0].get("cor"))
        self.assertIn("Tesouro Selic · Corretora Sol · Tesouro", t)
        chamar("novo_investimento", {"nome": "LCI", "valor": 1000, "tipo": "lci", "banco": "banco azul", "taxa": 92, "vencimento": "2028-01-10", "de_quem": "Beto"}, d)
        i = d["investimentos"][-1]
        self.assertEqual((i["banco"], i["taxa"], i["vencimento"], i["titular"], i["terceiro"]), ("b1", 92, "2028-01-10", "terceiros", "Beto"))
        with self.assertRaisesRegex(F.ErroFerramenta, "Tipo inválido"):
            chamar("novo_investimento", {"nome": "X", "valor": 1, "tipo": "bens"}, d)

    def test_ajustar_saldo(self):
        """1.85.0: o Ajustar saldo da tela, pela ferramenta: a diferença vira um lançamento de ajuste, pago hoje."""
        d = dados()
        antes = round(F.calc.caixa(d, HOJE)["saldo"], 2)
        n = len(d["lancamentos"])
        t, mudou = chamar("ajustar_saldo", {"saldo": antes}, d)
        self.assertEqual((t, len(d["lancamentos"])), (f"O saldo já está certo: {F._brl(antes)}.", n))
        t, mudou = chamar("ajustar_saldo", {"saldo": antes + 150.5}, d)
        l = d["lancamentos"][-1]
        self.assertEqual((mudou, l["tipo"], l["descricao"], l["valor"], l["ajuste"], l["pago"], l["data"], l["categoria"]),
                         (True, "receita", "Ajuste de saldo", 150.5, True, True, HOJE.isoformat(), ""))
        self.assertIn("(ajuste de +R$ 150,50)", t)
        self.assertAlmostEqual(F.calc.caixa(d, HOJE)["saldo"], antes + 150.5, places=2)
        chamar("ajustar_saldo", {"saldo": -20}, d)
        self.assertEqual((d["lancamentos"][-1]["tipo"], round(F.calc.caixa(d, HOJE)["saldo"], 2)), ("despesa", -20))
        for ruim in ("mil", None, True, float("nan")):
            with self.assertRaises(F.ErroFerramenta):
                chamar("ajustar_saldo", {"saldo": ruim}, d)

    def test_novo_fixo(self):
        d = dados()
        t, _ = chamar("novo_fixo", {"tipo": "despesa", "descricao": "Academia", "valor": 99.9, "data": "2026-11-20", "categoria": "Saúde"}, d)
        r = d["recorrencias"][-1]
        self.assertEqual((r["dia"], r["inicio"], r["fim"], r["categoria"]), (20, "2026-11", None, "c-saude"))
        self.assertIn(f"id v:{r['id']}:2026-11", t)
        ids = [c["id"] for c in json_de("contas_a_pagar", {}, d)["contas"]]
        self.assertIn(f"v:{r['id']}:2026-11", ids, "já aparece nas contas a pagar")
        chamar("novo_fixo", {"tipo": "despesa", "descricao": "IPVA", "valor": 1500, "data": "2027-03-10", "repete": "anual"}, d)
        self.assertEqual(d["recorrencias"][-1]["freq"], "anual")
        with self.assertRaisesRegex(F.ErroFerramenta, "Falta data"):
            chamar("novo_fixo", {"tipo": "despesa", "descricao": "X", "valor": 1}, d)
        chamar("novo_fixo", {"tipo": "despesa", "descricao": "Aluguel", "valor": 900, "data": "hoje"}, d)
        self.assertEqual(d["recorrencias"][-1]["dia"], HOJE.day, "1.192.0: «hoje» dizia «Falta data.»")


class TestBordas(unittest.TestCase):
    """O que a IA pode mandar torto: cada erro diz o que vale e nada é gravado pela metade."""

    def erro(self, nome, args, msg, d=None):
        d = d if d is not None else dados()
        antes = json.dumps(d, sort_keys=True)
        with self.assertRaisesRegex(F.ErroFerramenta, msg):
            chamar(nome, args, d)
        self.assertEqual(json.dumps(d, sort_keys=True), antes, f"{nome} {args}: nada gravado")

    def test_datas_e_valores(self):
        d = dados()
        chamar("lancar", {"tipo": "despesa", "descricao": "Pão", "valor": "12,50", "data": "amanhã"}, d)
        self.assertEqual((d["lancamentos"][-1]["data"], d["lancamentos"][-1]["valor"]), ("2026-11-16", 12.5))
        self.erro("lancar", {"tipo": "despesa", "descricao": "a", "valor": 2e10}, "Valor grande demais")

    def test_lancamentos_do_periodo_e_detalhes(self):
        d = dados()
        d["lancamentos"] += [{"id": "l-d", "tipo": "despesa", "descricao": "Desconto da luz", "valor": 5, "data": "2026-11-21", "desconto": True, "pai": "l-luz"},
                             {"id": "l-tv", "tipo": "despesa", "descricao": "TV", "valor": 50, "data": "2026-11-08", "parcela": "2/10", "obs": "loja"}]
        r = json_de("lancamentos", {"de": "2026-11-10", "ate": "2026-11-30"}, d)
        nomes = {x["descricao"] for x in r["lancamentos"]}
        self.assertNotIn("Água", nomes, "dia 3: fora do período, mesmo sendo do mês")
        desc = next(x for x in r["lancamentos"] if x["descricao"] == "Desconto da luz")
        self.assertEqual((desc["de"], "id" in desc), ("l-luz", False), "o desconto diz de quem é e não tem id próprio")
        tv = json_de("lancamentos", {"busca": "tv"}, d)["lancamentos"][0]
        self.assertEqual((tv["parcela"], tv["obs"]), ("2/10", "loja"))
        r = json_de("lancamentos", {"categoria": "cas"}, d)
        self.assertEqual({x["descricao"] for x in r["lancamentos"]}, {"Luz", "Internet"}, "sem tipo, também pelo começo do nome")
        self.erro("lancamentos", {"categoria": "Viagem"}, "Categoria não encontrada: Viagem")

    def test_contas_a_pagar_periodo_invalido(self):
        self.erro("contas_a_pagar", {"de": "2026-12-01", "ate": "2026-11-01"}, "Período inválido")

    def test_investimentos_e_fixos_com_detalhes(self):
        d = dados()
        d["investimentos"][0].update(vencimento="2028-01-10", obs="para a reforma")
        d["recorrencias"][0]["fim"] = "2027-06"
        i1 = json_de("investimentos", {}, d)["investimentos"][0]
        self.assertEqual((i1["vencimento"], i1["obs"]), ("2028-01-10", "para a reforma"))
        self.assertEqual(json_de("cadastros", {}, d)["fixos"][0]["ate"], "2027-06")

    def test_parcelas_fora_do_limite(self):
        base = {"tipo": "despesa", "descricao": "Sofá", "valor": 1200}
        self.erro("lancar", dict(base, parcelas=1), "parcelas: de 2 a 120")
        self.erro("lancar", dict(base, parcelas=121), "parcelas: de 2 a 120")
        self.erro("lancar", dict(base, parcelas=3, parcela_atual=4), "parcela_atual: de 1 até o total")

    def test_ids_ruins(self):
        self.erro("editar_lancamento", {"id": " ", "valor": 1}, "Falta o id")
        for lid in ("v:", "v:r-net", "v:r-net:2026-13", "v:r-net:26-1"):
            with self.subTest(lid=lid):
                self.erro("editar_lancamento", {"id": lid, "valor": 1}, "Id inválido")

    def test_editar_cada_campo(self):
        d = dados()
        t, _ = chamar("editar_lancamento", {"id": "l-luz", "descricao": "Conta de luz", "data": "2026-11-22", "pago": True}, d)
        l = next(x for x in d["lancamentos"] if x["id"] == "l-luz")
        self.assertEqual((l["descricao"], l["data"], l["pago"]), ("Conta de luz", "2026-11-22", True))
        chamar("editar_lancamento", {"id": "l-luz", "descricao": "  "}, d)
        self.assertEqual(l["descricao"], "Conta de luz", "descrição vazia: fica a de antes")
        self.erro("editar_lancamento", {"id": "l-luz", "cartao": True}, "Essa conta não tem cartão de crédito", d)
        self.erro("editar_lancamento", {"id": "l-pulado", "valor": 2}, "apagado deste mês", d)
        d["lancamentos"].append({"id": "l-ap", "tipo": "despesa", "descricao": "Aplicação", "valor": 500, "data": "2026-11-09", "aporte": True,
                                 "categoria": "c-investimentos"})
        chamar("editar_lancamento", {"id": "l-ap", "conta": "cc", "cartao": True}, d)
        self.assertIs(d["lancamentos"][-1]["cartao"], False, "aporte nunca vai no cartão")

    def test_marcar_pago_num_aporte_soma_no_investimento(self):
        """1.199.0: como o Pagar da tela: soma no investimento uma vez só, e o desfazer tira; a resposta diz em qual e com quanto fica."""
        d = dados()
        d["investimentos"] = [{"id": "i-sol", "nome": "CDB Sol", "valor": 1000, "indexador": "parado", "tipo": "cdb"}]
        d["lancamentos"].append({"id": "l-ap", "tipo": "despesa", "descricao": "Reserva", "valor": 200, "data": "2026-11-20", "pago": False, "aporte": True})
        t, _ = chamar("marcar_pago", {"id": "l-ap"}, d)
        self.assertIn(" Somou R$ 200,00 em CDB Sol, que fica com R$ 1.200,00. id: l-ap", t)
        t, _ = chamar("marcar_pago", {"id": "l-ap"}, d)
        self.assertNotIn("Somou", t, "já estava pago")
        self.assertEqual(d["investimentos"][0]["valor"], 1200)
        t, _ = chamar("marcar_pago", {"id": "l-ap", "pago": False}, d)
        self.assertIn(" Tirou R$ 200,00 de CDB Sol, que fica com R$ 1.000,00. id: l-ap", t)
        t, _ = chamar("marcar_pago", {"id": "l-luz"}, d)
        self.assertNotIn("investimento", t, "uma conta comum não fala disso")

    def test_marcar_pago_diz_em_qual_investimento(self):
        d = dados()
        d["investimentos"] = [{"id": "i1", "nome": "CDB Sol", "valor": 1000, "indexador": "parado"}, {"id": "i2", "nome": "Tesouro Lua", "valor": 500, "indexador": "parado"},
                              {"id": "i3", "nome": "Da Carla", "valor": 700, "indexador": "parado", "titular": "terceiros", "terceiro": "Carla"}]
        d["lancamentos"].append({"id": "l-ap", "tipo": "despesa", "descricao": "Reserva", "valor": 200, "data": "2026-11-20", "pago": False, "aporte": True})
        valores = lambda: [i["valor"] for i in d["investimentos"]]  # noqa: E731
        for args, msg in (({"id": "l-luz", "investimento": "i1"}, "só num aporte"), ({"id": "l-ap", "investimento": "nada"}, "Investimento não encontrado: nada"),
                          ({"id": "l-ap", "investimento": "i3"}, "Investimento não encontrado: i3")):
            self.erro("marcar_pago", args, msg, d)
        self.assertFalse(next(l for l in d["lancamentos"] if l["id"] == "l-ap")["pago"], "o erro não paga")
        t, _ = chamar("marcar_pago", {"id": "l-ap"}, d)
        self.assertIn("Não somou em nenhum investimento: se a pessoa disser em qual entrou, mande de novo com investimento.", t)
        self.assertEqual(valores(), [1000, 500, 700])
        t, _ = chamar("marcar_pago", {"id": "l-ap", "investimento": "i2"}, d)
        self.assertIn("Somou R$ 200,00 em Tesouro Lua, que fica com R$ 700,00.", t)
        self.erro("marcar_pago", {"id": "l-ap", "investimento": "i1"}, "já somou em outro investimento", d)
        chamar("marcar_pago", {"id": "l-ap", "investimento": "i2"}, d)
        self.assertEqual(valores(), [1000, 700, 700], "no mesmo, não soma outra vez")

    def test_editar_o_pago_de_um_aporte_tambem(self):
        d = dados()
        d["investimentos"] = [{"id": "i1", "nome": "CDB Sol", "valor": 1000, "indexador": "parado"}]
        d["lancamentos"].append({"id": "l-ap", "tipo": "despesa", "descricao": "Reserva", "valor": 200, "data": "2026-11-20", "pago": False, "aporte": True})
        t, _ = chamar("editar_lancamento", {"id": "l-ap", "pago": True, "valor": 250}, d)
        self.assertIn("Somou R$ 250,00 em CDB Sol, que fica com R$ 1.250,00.", t)
        t, _ = chamar("editar_lancamento", {"id": "l-ap", "descricao": "Reserva da casa"}, d)
        self.assertNotIn("Somou", t)
        t, _ = chamar("editar_lancamento", {"id": "l-ap", "pago": False}, d)
        self.assertIn("Tirou R$ 250,00 de CDB Sol, que fica com R$ 1.000,00.", t)

    def test_marcar_pago_bordas(self):
        d = dados()
        self.erro("marcar_pago", {"id": "l-pulado"}, "apagado deste mês", d)
        t, mudou = chamar("marcar_pago", {"id": "v:r-net:2026-12", "pago": False}, d)
        self.assertTrue(t.startswith("Já estava a pagar: Internet"))
        self.assertFalse(any(l.get("competencia") == "2026-12" for l in d["lancamentos"]), "nada criado")
        next(r for r in d["recorrencias"] if r["id"] == "r-net")["valor"] = 0  # 1.202.4: ficava paga com R$ 0,00
        self.erro("marcar_pago", {"id": "v:r-net:2026-12"}, "Internet está sem valor: mande valor", d)
        self.assertIn("R$ 95,00", chamar("marcar_pago", {"id": "v:r-net:2026-12", "valor": 95}, d)[0])

    def test_novo_investimento_bordas(self):
        self.erro("novo_investimento", {"nome": " ", "valor": 1, "tipo": "cdb"}, "Falta o nome")
        self.erro("novo_investimento", {"nome": "X", "valor": 1, "tipo": "cdb", "indexador": "bitcoin"}, "Rendimento inválido")
        d = dados()
        t, _ = chamar("novo_investimento", {"nome": "Reserva", "valor": 100, "tipo": "cdb", "de_quem": "Meu"}, d)
        self.assertEqual((d["investimentos"][-1]["titular"], d["investimentos"][-1]["terceiro"]), ("meu", ""))
        self.assertNotIn(" · de ", t)

    def test_novo_fixo_bordas(self):
        base = {"tipo": "despesa", "descricao": "Academia", "valor": 99, "data": "2026-11-20"}
        self.erro("novo_fixo", dict(base, tipo="gasto"), "tipo: despesa")
        self.erro("novo_fixo", dict(base, descricao=""), "Falta a descrição")
        self.erro("novo_fixo", dict(base, cartao=True), "Diga a conta do cartão de crédito")
        d = dados()
        d["bancos"][0]["contas"].append({"id": "cd", "pessoa": "Beto"})
        self.erro("novo_fixo", dict(base, cartao=True, conta="cd"), "Essa conta não tem cartão de crédito", d)
        chamar("novo_fixo", dict(base, descricao="Aplicação mensal", categoria="c-investimentos", cartao=True, conta="cc"), d)
        r = d["recorrencias"][-1]
        self.assertEqual((r["aporte"], r["cartao"]), (True, False), "aporte: sem cartão, como na tela")


class TestNovas1104(unittest.TestCase):
    """1.104.0, a auditoria da tela contra as ferramentas: transferir e apagar investimento, as oportunidades dos benefícios
    e o programa de milhas, com as regras da tela."""

    def setUp(self):
        self.d = dados()
        self.d["recorrencias"] = [{"id": "r9", "descricao": "Filmes Mais", "valor": 30, "tipo": "despesa"}]

    def erro(self, nome, args, parte):
        with self.assertRaises(F.ErroFerramenta) as cm:
            chamar(nome, args, self.d)
        self.assertIn(parte, str(cm.exception))

    def test_transferir(self):
        t, mudou = chamar("transferir_investimento", {"de": "i1", "para": "i2", "valor": 1000}, self.d)
        self.assertEqual((t, mudou), ("Transferido R$ 1.000,00 de CDB Azul para Poupança do Beto.", True))
        v = {i["id"]: round(calc.valor_hoje(i, self.d["indices"], calc.corrige_valores(self.d), HOJE), 2) for i in self.d["investimentos"]}
        self.assertEqual(v, {"i1": 9000.0, "i2": 1800.0})
        self.erro("transferir_investimento", {"de": "i1", "para": "i1", "valor": 5}, "mesmo investimento")
        self.erro("transferir_investimento", {"de": "i1", "para": "i2"}, "Diga o valor")
        self.erro("transferir_investimento", {"de": "i1", "para": "i2", "valor": 9000.5}, "passa do que há em CDB Azul hoje (R$ 9.000,00)")
        self.erro("transferir_investimento", {"de": "i1", "para": "i2", "valor": 10, "apagar_origem": True}, "só vale passando tudo")
        self.erro("transferir_investimento", {"de": "zz", "para": "i2", "valor": 10}, "não encontrado (de): zz")
        t = chamar("transferir_investimento", {"de": "i1", "para": "i2", "tudo": True}, self.d)[0]
        self.assertEqual(t, "Transferido R$ 9.000,00 de CDB Azul para Poupança do Beto.")
        self.assertEqual([(i["id"], i["valor"]) for i in self.d["investimentos"]], [("i1", 0), ("i2", 10800.0)], "sem apagar, a origem fica zerada")
        t = chamar("transferir_investimento", {"de": "i2", "para": "i1", "tudo": True, "apagar_origem": True}, self.d)[0]
        self.assertTrue(t.endswith("; Poupança do Beto saiu da lista."), t)
        self.assertEqual([i["id"] for i in self.d["investimentos"]], ["i1"])

    def test_apagar_investimento(self):
        self.assertEqual(chamar("apagar_investimento", {"id": "i2"}, self.d), ("Investimento apagado: Poupança do Beto (R$ 800,00).", True))
        self.assertEqual([i["id"] for i in self.d["investimentos"]], ["i1"])
        self.erro("apagar_investimento", {"id": "i2"}, "Veja os ids em gerencia_investimentos")

    def test_oportunidades_dos_beneficios(self):
        # 1.135.0 (o dono: "conta é conta"): o investido vale também numa conta com cartão
        t = chamar("nova_meta", {"tipo": "investido", "origem": "Banco Azul", "valor": 50000, "ganha": " Sala VIP  ilimitada "}, self.d)[0]
        self.assertEqual(t, "Oportunidade cadastrada em Mais › Benefícios: Sala VIP ilimitada: com R$ 50.000,00 investidos.")
        m = self.d["metas"][0]
        self.assertEqual({k: v for k, v in m.items() if k != "id"}, {"tipo": "investido", "origem": "conta:cc", "valor": 50000.0, "ganha": "Sala VIP ilimitada"})
        self.assertTrue(m["id"].startswith("mt-"))
        t = chamar("nova_meta", {"tipo": "gasto", "origem": "Banco Azul", "valor": 4000, "ganha": "Anuidade grátis"}, self.d)[0]
        # 1.137.0 (o dono: "quais cartões deve ter a opção nenhum, selecionada por padrão"; "Todo gasto da conta")
        self.assertTrue(t.endswith("com R$ 4.000,00 gastos na conta por mês."), t)
        self.assertEqual(self.d["metas"][1]["cartoes"], [], "sem cartoes, nenhum: todo gasto da conta")
        t = chamar("nova_meta", {"tipo": "plano", "origem": "Filmes Mais", "valor": 45, "ganha": "4 telas", "plano": "Família", "periodo": "ano"}, self.d)[0]
        self.assertTrue(t.endswith("4 telas: com R$ 45,00 no plano Família por ano."), t)
        self.assertEqual(self.d["metas"][2]["origem"], "fixo:r9")
        self.assertIn("Sala VIP ilimitada", chamar("beneficios", {}, self.d)[0], "aparece no que a IA lê")
        # 1.117.0 (o dono, ao quadro Metas do CorrerIA: "Sim, cria"): o andamento de cada uma, em números
        ms = json.loads(chamar("metas", {}, self.d)[0])["metas"]
        sala = next(x for x in ms if x["ganha"] == "Sala VIP ilimitada")
        self.assertEqual((sala["tipo"], sala["pede"], sala["ja"]), ("investido", 50000.0, False))
        self.assertEqual(round(sala["pede"] - (sala["tem"] or 0), 2), sala["falta"])
        tela = next(x for x in ms if x["ganha"] == "4 telas")
        self.assertEqual((tela["pede"], tela["por"], tela["plano"]), (3.75, "mês", "Família"), "o plano por ano vira por mês, como na tela")
        self.erro("nova_meta", {"tipo": "plano", "origem": "Banco Azul", "valor": 45, "ganha": "x"}, "o nome de um fixo")
        self.erro("nova_meta", {"tipo": "investido", "origem": "Banco Roxo", "valor": 45, "ganha": "x"}, "o nome de um banco")
        self.erro("nova_meta", {"tipo": "outro", "origem": "Banco Azul", "valor": 45, "ganha": "x"}, "investido, gasto ou plano")
        self.erro("nova_meta", {"tipo": "investido", "origem": "Banco Azul", "valor": 45, "ganha": " "}, "Diga o que ganha")
        self.erro("nova_meta", {"tipo": "gasto", "origem": "Banco Azul", "valor": 45, "ganha": "x", "periodo": "dia"}, "mes, ano ou meses")
        # 1.135.0 (o dono: "pode ter gastos em débito"): os cartões da conta, o débito e o crédito
        self.erro("nova_meta", {"tipo": "gasto", "origem": "Banco Azul", "valor": 45, "ganha": "x", "cartoes": ["pix"]}, "debito, credito, os dois ou vazia")
        self.erro("nova_meta", {"tipo": "gasto", "origem": "Banco Azul", "valor": 45, "ganha": "x", "cartoes": "credito"}, "debito, credito, os dois ou vazia")
        t = chamar("editar_meta", {"meta": "anuidade", "cartoes": ["credito", "debito"]}, self.d)[0]
        self.assertTrue(t.endswith("gastos no débito e no crédito por mês."), t)
        self.assertEqual(self.d["metas"][1]["cartoes"], ["debito", "credito"])
        t = chamar("editar_meta", {"meta": "anuidade", "cartoes": []}, self.d)[0]
        self.assertTrue(t.endswith("gastos na conta por mês."), t)
        self.assertEqual(self.d["metas"][1]["cartoes"], [])
        # 1.137.0 (o dono: "nas oportunidades o investindo não aparece o cartão para selecionar"): no investido também
        t = chamar("editar_meta", {"meta": m["id"], "cartoes": ["debito"]}, self.d)[0]
        self.assertTrue(t.endswith("com R$ 50.000,00 investidos (cartão de débito)."), t)
        self.assertEqual(m["cartoes"], ["debito"])
        self.assertIn("(cartão de débito)", chamar("beneficios", {}, self.d)[0])
        t = chamar("nova_meta", {"tipo": "investido", "origem": "Banco Azul", "valor": 9, "ganha": "Mimo", "cartoes": ["debito", "credito"]}, self.d)[0]
        self.assertTrue(t.endswith("investidos (cartões de débito e crédito)."), t)
        self.d["metas"].pop()
        chamar("editar_meta", {"meta": m["id"], "cartoes": []}, self.d)
        self.assertNotIn("cartoes", m, "o investido sem cartão não guarda a lista")
        self.erro("editar_meta", {"meta": "4 telas", "cartoes": ["debito"]}, "só de uma oportunidade do tipo gasto ou investido")
        self.d["bancos"][0]["contas"][0]["cartao"] = False
        self.erro("nova_meta", {"tipo": "gasto", "origem": "Banco Azul", "valor": 45, "ganha": "x", "cartoes": ["credito"]}, "não tem cartão de crédito")
        self.d["bancos"][0]["contas"][0]["debito"] = False
        t = chamar("nova_meta", {"tipo": "gasto", "origem": "Banco Azul", "valor": 45, "ganha": "Pontos"}, self.d)[0]
        self.assertTrue(t.endswith("gastos na conta por mês."), "a conta sem cartão: todo gasto dela: " + t)
        self.d["metas"].pop()
        del self.d["bancos"][0]["contas"][0]["debito"]
        self.erro("editar_meta", {"meta": "anuidade", "cartoes": ["credito"]}, "não tem cartão de crédito")
        t = chamar("editar_meta", {"meta": "anuidade", "valor": 5000, "periodo": "ano", "ganha": "Anuidade zero"}, self.d)[0]
        self.assertEqual(t, "Oportunidade mudada: Anuidade zero: com R$ 5.000,00 gastos na conta por ano.")
        self.erro("editar_meta", {"meta": m["id"], "periodo": "ano"}, "não tem período")
        self.erro("editar_meta", {"meta": m["id"]}, "Nada a mudar")
        self.erro("editar_meta", {"meta": m["id"], "ganha": ""}, "não pode ficar vazio")
        self.erro("editar_meta", {"meta": "4 telas", "periodo": "semana"}, "mes, ano ou meses")
        self.erro("editar_meta", {"meta": "nada disso", "apagar": True}, "Sala VIP ilimitada (" + m["id"] + ")")
        self.assertEqual(chamar("editar_meta", {"meta": m["id"], "apagar": True}, self.d)[0], "Oportunidade apagada: Sala VIP ilimitada.")
        self.assertEqual([x["ganha"] for x in self.d["metas"]], ["Anuidade zero", "4 telas"])
        self.d["metas"] = [{"id": f"m{i}", "tipo": "investido", "origem": "conta:cc", "valor": 1, "ganha": f"g{i}"} for i in range(F.MAX_METAS)]
        self.erro("nova_meta", {"tipo": "investido", "origem": "Banco Azul", "valor": 45, "ganha": "x"}, "Já há 100")

    def test_programa_de_milhas(self):
        t, mudou = chamar("novo_programa_milhas", {"nome": "Milhas Céu", "pessoa": "Ana", "saldo": 12500, "nivel": "Prata", "observacao": "pelo cartão",
                                                  "vencem": [{"quantidade": 800, "data": "2027-03-10"}, {"quantidade": 300, "data": "2026-12-20"}]}, self.d)
        self.assertEqual((t, mudou), ("Programa de milhas cadastrado: Milhas Céu · Ana, 12.500 milhas; 2 lote(s) com data para vencer.", True))
        b = self.d["beneficios"][0]
        self.assertEqual({k: v for k, v in b.items() if k != "id"}, {
            "tipo": "milhas", "nome": "Milhas Céu", "origem": "", "saldo": 12500, "saldo_em": HOJE.isoformat(), "usos": [], "pessoa": "Ana", "nivel": "Prata",
            "obs": "pelo cartão", "vencem": [{"qtd": 300, "data": "2026-12-20"}, {"qtd": 800, "data": "2027-03-10"}]})
        self.assertIn("Milhas Céu", chamar("beneficios", {}, self.d)[0])
        self.assertIn("13.000", chamar("atualizar_milhas", {"beneficio": "Milhas Céu", "saldo": 13000}, self.d)[0], "o saldo segue pela de sempre")
        self.erro("novo_programa_milhas", {"nome": "milhas ceu", "pessoa": "ana", "saldo": 1}, "Já há o programa «milhas ceu» de ana")
        self.assertIn("Milhas Céu · Beto, 0 milhas.", chamar("novo_programa_milhas", {"nome": "Milhas Céu", "pessoa": "Beto", "saldo": 0}, self.d)[0])
        self.erro("novo_programa_milhas", {"nome": " ", "saldo": 1}, "Diga o programa")
        self.erro("novo_programa_milhas", {"nome": "Pontos Sol", "saldo": -1}, "0 ou mais")
        self.erro("novo_programa_milhas", {"nome": "Pontos Sol", "saldo": 5, "vencem": [{"quantidade": 0, "data": "2027-01-01"}]}, "maior que zero")
        self.d["beneficios"] = [{"id": f"b{i}", "nome": f"n{i}", "tipo": "vantagem"} for i in range(F.MAX_BENEFICIOS)]
        self.erro("novo_programa_milhas", {"nome": "Pontos Sol", "saldo": 5}, "Já há 200")

    def test_1_105_adicionais_e_cartao_global(self):
        t = chamar("editar_banco", {"banco": "Banco Azul", "adicionais": [{"pessoa": "Beto", "limite": 1500}, {"pessoa": " Caio ", "mesmo_limite": True}],
                                    "credito_global": "USD", "credito_global_adicional_para": "Beto", "debito_global": "EUR"}, self.d)[0]
        self.assertEqual(t, "Banco Azul: adicionais: Beto (R$ 1.500,00), Caio com o mesmo limite, cartão de débito global em euro, "
                            "cartão de crédito global em dólar, adicional do crédito global para Beto.")
        c = self.d["bancos"][0]["contas"][0]
        self.assertEqual([{k: v for k, v in x.items() if k != "id"} for x in c["adicionais"]], [{"pessoa": "Beto", "limite": 1500.0}, {"pessoa": "Caio", "mesmo_limite": True}])
        self.assertEqual((c["debito_global"], c["credito_global"], c["credito_global_adicional"], c["credito_global_para"]), ("EUR", "USD", True, "Beto"))
        beto = c["adicionais"][0]["id"]
        chamar("editar_banco", {"banco": "Banco Azul", "adicionais": [{"pessoa": "beto"}]}, self.d)
        self.assertEqual(c["adicionais"], [{"id": beto, "pessoa": "beto"}], "o mesmo adicional continua com o id")
        t = chamar("editar_banco", {"banco": "Banco Azul", "adicionais": [], "credito_global_adicional_para": "", "debito_global": "nenhum"}, self.d)[0]
        self.assertEqual(t, "Banco Azul: sem cartões adicionais, sem cartão de débito global, sem adicional do crédito global.")
        self.assertEqual(("adicionais" in c, "debito_global" in c, "credito_global_adicional" in c, c["credito_global"]), (False, False, False, "USD"))
        self.erro("editar_banco", {"banco": "Banco Azul", "debito_global_adicional_para": "Ana"}, "não tem cartão de débito global")
        self.erro("editar_banco", {"banco": "Banco Azul", "credito_global": "BRL"}, "USD, EUR, GBP ou nenhum")
        self.erro("editar_banco", {"banco": "Banco Azul", "adicionais": [{"pessoa": " "}]}, "cada um com a pessoa")
        self.erro("editar_banco", {"banco": "Banco Azul", "adicionais": [{"pessoa": "Ana"}, {"pessoa": "ana"}]}, "duas vezes")
        self.erro("editar_banco", {"banco": "Banco Azul", "adicionais": "Ana"}, "uma lista")
        c["cartao"] = False
        self.erro("editar_banco", {"banco": "Banco Azul", "adicionais": [{"pessoa": "Ana"}]}, "não tem cartão de crédito")

    def test_1_105_depreciacao(self):
        self.d["investimentos"] += [
            {"id": "b1", "nome": "Carro", "tipo": "bens", "valor": 50000, "data_valor": "2026-11-15", "indexador": "deprecia", "taxa": 15, "categoria_bem": "veiculos"},
            {"id": "b2", "nome": "Sala", "tipo": "bens", "valor": 3000, "data_valor": "2026-11-15", "indexador": "deprecia", "taxa": 12.5, "categoria_bem": "varias",
             "partes": [{"categoria": "moveis", "valor": 1000, "taxa": 10}, {"categoria": "veiculos", "valor": 2000, "taxa": 15}]}]
        self.assertEqual(chamar("depreciacao", {"categoria": "veículos", "taxa": 12}, self.d), ("Veículos: perde 12% por ano.", True))
        inv = {i["id"]: i for i in self.d["investimentos"]}
        self.assertEqual((self.d["ajustes"]["bens_taxas"], inv["b1"]["taxa"], inv["b2"]["taxa"], inv["b2"]["partes"][1]["taxa"]), ({"veiculos": 12.0}, 12.0, 11.33, 12.0))
        self.assertEqual(chamar("depreciacao", {"categoria": "imoveis", "taxa": -4.5}, self.d)[0], "Imóveis: valoriza 4,5% por ano.")
        self.assertEqual(chamar("depreciacao", {"categoria": "Plantas", "taxa": 0}, self.d)[0], "Plantas: mantém o valor.")
        self.erro("depreciacao", {"categoria": "Barcos", "taxa": 5}, "Veículos (12% ao ano)")
        self.erro("depreciacao", {"categoria": "Veículos", "taxa": 150}, "de -50 a 100")
        self.erro("depreciacao", {"categoria": "Veículos", "taxa": True}, "de -50 a 100")

    def test_1_105_regra_de_remetente(self):
        self.assertEqual(chamar("regra_remetente", {}, self.d), ("Nenhuma regra de remetente.", False))
        self.assertEqual(chamar("regra_remetente", {"de": "Cobranca@FilmesMais.com.br", "acao": "fixo", "fixo": "Filmes Mais"}, self.d),
                         ("Os e-mails de cobranca@filmesmais.com.br vão para Filmes Mais.", True))
        self.assertEqual(chamar("regra_remetente", {"de": "@propaganda.com", "acao": "nunca"}, self.d)[0], "Os e-mails de propaganda.com não entram mais.")
        self.assertEqual(self.d["ajustes"]["email_remetentes"], [{"de": "cobranca@filmesmais.com.br", "acao": "fixo", "fixo": "r9"}, {"de": "propaganda.com", "acao": "nunca"}])
        self.assertEqual(chamar("regra_remetente", {}, self.d)[0], "As regras: cobranca@filmesmais.com.br: sempre no fixo Filmes Mais; propaganda.com: nunca entra.")
        chamar("regra_remetente", {"de": "propaganda.com", "acao": "fixo", "fixo": "r9"}, self.d)
        self.assertEqual(len(self.d["ajustes"]["email_remetentes"]), 2, "a regra nova do mesmo remetente troca a de antes")
        self.assertEqual(chamar("regra_remetente", {"de": "propaganda.com", "acao": "tirar"}, self.d)[0], "Regra tirada: propaganda.com.")
        self.erro("regra_remetente", {"de": "propaganda.com", "acao": "tirar"}, "Não há regra para propaganda.com")
        self.erro("regra_remetente", {"de": "loja", "acao": "nunca"}, "depois do @")
        self.erro("regra_remetente", {"de": "loja.com", "acao": "sempre"}, "fixo, nunca ou tirar")
        self.erro("regra_remetente", {"de": "loja.com", "acao": "fixo", "fixo": "Nada"}, "Fixo não encontrado")
        self.d["ajustes"]["email_remetentes"] = [{"de": f"l{i}.com", "acao": "nunca"} for i in range(50)]
        self.erro("regra_remetente", {"de": "loja.com", "acao": "nunca"}, "Já há 50")

    def test_as_do_servidor_nao_sao_daqui(self):
        for nome in ("conferir_agora", "procurar_beneficios", "fazer_backup", "dispensar_dica"):
            with self.assertRaises(LookupError):
                chamar(nome, {}, self.d)


if __name__ == "__main__":
    unittest.main()


class TestNovas188(unittest.TestCase):
    """1.88.0 (o dono: "todas"): mudar e encerrar um fixo, usar um benefício, resgatar e atualizar milhas, criar categoria e
    cadastrar banco ou conta, com as regras da tela."""

    def setUp(self):
        self.d = dados()
        self.d["beneficios"] = [
            {"id": "bn-vip", "nome": "Sala VIP", "tipo": "contagem", "total": 4, "renova": "ano", "desde": "2026-01-01", "usos": []},
            {"id": "bn-cred", "nome": "Crédito de viagem", "tipo": "saldo", "total": 300, "renova": "ano", "desde": "2026-01-01", "usos": []},
            {"id": "bn-van", "nome": "Seguro de viagem", "tipo": "vantagem", "renova": "nunca", "desde": "2026-01-01"},
            {"id": "bn-mil", "nome": "Voa Mais", "tipo": "milhas", "pessoa": "Ana", "saldo": 10000, "saldo_em": "2026-11-01", "usos": []},
        ]

    def gravar(self, _nome, **a):
        t, mudou = chamar(_nome, a, self.d)
        self.assertTrue(mudou)
        return t

    def test_editar_fixo_de_agora_em_diante(self):
        self.d["lancamentos"].append({"id": "m-out", "tipo": "despesa", "descricao": "Internet", "valor": 120, "data": "2026-10-25", "pago": True,
                                      "recorrencia": "r-net", "competencia": "2026-10"})
        t = self.gravar("editar_fixo", id="v:r-net:2026-11", valor=149.9, dia=28, categoria="Casa")
        r = next(x for x in self.d["recorrencias"] if x.get("id") == "r-net")
        self.assertEqual((r["valor"], r["dia"], r["categoria"]), (149.9, 28, "c-casa"))
        self.assertIn("Os meses já lançados ficam como foram", t)
        self.assertEqual(next(x for x in self.d["lancamentos"] if x["id"] == "m-out")["valor"], 120)
        self.gravar("editar_fixo", id="Salário fixo", conta="Banco Azul")
        self.assertEqual(next(x for x in self.d["recorrencias"] if x.get("id") == "r-sal")["conta"], "cc", "pelo nome também")
        for args, erro in (({"id": "r-net"}, "Diga o que muda"), ({"id": "r-nada", "valor": 1}, "Fixo não encontrado"),
                           ({"id": "r-net", "dia": 40}, "dia: de 1 a 31"), ({"id": "r-net", "cartao": True}, "não tem cartão")):
            with self.assertRaisesRegex(F.ErroFerramenta, erro):
                chamar("editar_fixo", args, self.d)

    def test_encerrar_a_partir_de_um_mes_e_apagar_tudo(self):
        self.d["lancamentos"] += [
            {"id": "n-nov", "tipo": "despesa", "descricao": "Internet", "valor": 120, "data": "2026-11-25", "pago": True, "recorrencia": "r-net", "competencia": "2026-11"},
            {"id": "n-dez", "tipo": "despesa", "descricao": "Internet", "valor": 120, "data": "2026-12-25", "pago": False, "recorrencia": "r-net", "competencia": "2026-12"}]
        t = self.gravar("encerrar_fixo", id="r-net", a_partir="2026-12")
        self.assertIn("a partir de 12/2026", t)
        r = next(x for x in self.d["recorrencias"] if x.get("id") == "r-net")
        self.assertEqual(r["fim"], "2026-11")
        self.assertEqual({x["id"] for x in self.d["lancamentos"] if x.get("recorrencia") == "r-net"}, {"n-nov"}, "o de dezembro, não pago, sai")
        self.gravar("encerrar_fixo", id="r-sal")
        self.assertEqual(next(x for x in self.d["recorrencias"] if x.get("id") == "r-sal")["fim"], "2026-10", "sem a_partir: o mês de hoje")
        self.d["lancamentos"].append({"id": "d-plano", "tipo": "despesa", "descricao": "Plano", "valor": 1, "data": "2026-11-05", "vinculo": "r-net"})
        t = self.gravar("encerrar_fixo", id="r-net", apagar_tudo=True)
        self.assertIn("com os 1 meses", t)
        self.assertFalse(any(x.get("id") == "r-net" for x in self.d["recorrencias"]))
        self.assertNotIn("vinculo", next(x for x in self.d["lancamentos"] if x["id"] == "d-plano"))
        self.d["recorrencias"].append({"id": "r-novo", "tipo": "despesa", "descricao": "Academia", "valor": 90, "dia": 3, "inicio": "2026-12"})
        self.gravar("encerrar_fixo", id="r-novo", a_partir="2026-12")
        self.assertFalse(any(x.get("id") == "r-novo" for x in self.d["recorrencias"]), "parado antes de começar: sai")
        with self.assertRaisesRegex(F.ErroFerramenta, "a_partir inválido"):
            chamar("encerrar_fixo", {"id": "r-sal", "a_partir": "2026-13"}, self.d)

    def test_usar_beneficio_e_milhas(self):
        self.assertIn("Restam 3", self.gravar("usar_beneficio", beneficio="sala vip"))
        self.assertIn("Restam R$ 180,00", self.gravar("usar_beneficio", beneficio="bn-cred", quantidade=120, data="2026-11-10"))
        self.assertIn("Ficam 7.500", self.gravar("usar_beneficio", beneficio="Voa Mais", quantidade=2500))
        self.assertEqual([u["data"] for u in self.d["beneficios"][0]["usos"]], ["2026-11-15"], "sem data: hoje")
        self.assertIn("(antes, 7.500)", self.gravar("atualizar_milhas", beneficio="voa mais ana", saldo=12000))
        b = self.d["beneficios"][3]
        self.assertEqual((b["saldo_em"], calc.milhas_de(b, HOJE)["saldo"]), ("2026-11-15", 12000), "o resgate de hoje não desconta de novo do saldo dito")
        for nome, args, erro in (("usar_beneficio", {"beneficio": "Seguro de viagem"}, "vantagem"), ("usar_beneficio", {"beneficio": "bn-cred"}, "o valor usado"),
                                 ("usar_beneficio", {"beneficio": "Nada"}, "Benefício não encontrado"), ("atualizar_milhas", {"beneficio": "bn-vip", "saldo": 1}, "não é um programa"),
                                 ("atualizar_milhas", {"beneficio": "bn-mil", "saldo": -1}, "0 ou mais")):
            with self.assertRaisesRegex(F.ErroFerramenta, erro):
                chamar(nome, args, self.d)

    def test_nova_categoria_e_novo_banco(self):
        t = self.gravar("nova_categoria", nome="Viagens", tipo="despesa")
        c = self.d["categorias"][-1]
        self.assertEqual((c["nome"], c["tipo"], c["id"] in t, c["cor"] in F.CORES_CATEGORIA), ("Viagens", "despesa", True, True))
        self.assertEqual(F._categoria(self.d, "viagens", "despesa"), c["id"], "e já serve para lançar")
        with self.assertRaisesRegex(F.ErroFerramenta, "Já existe"):
            chamar("nova_categoria", {"nome": "viagens", "tipo": "despesa"}, self.d)
        self.gravar("novo_banco", banco="Banco Verde", pessoa="Beto", cartao_de_credito=True, fecha_dia=3, vence_dia=10, limite=5000, cartao_de_debito=False)
        b = self.d["bancos"][-1]
        self.assertEqual((b["nome"], b["contas"][0]["pessoa"], b["contas"][0]["fechamento"], b["contas"][0]["limite"], b["contas"][0]["debito"]),
                         ("Banco Verde", "Beto", 3, 5000, False))
        t = self.gravar("novo_banco", banco="banco azul", pessoa="Beto")
        self.assertIn("Conta acrescentada em Banco Azul", t)
        self.assertEqual([c["pessoa"] for c in self.d["bancos"][0]["contas"]], ["Ana", "Beto"])
        self.assertEqual(F._conta(self.d, "Banco Azul · Beto"), self.d["bancos"][0]["contas"][1]["id"], "e já serve para lançar")
        for args, erro in (({"banco": "Banco Azul", "pessoa": "Ana"}, "já tem a conta"), ({"banco": "Banco Lua", "cartao_de_credito": True}, "fecha_dia e vence_dia"),
                           ({"banco": " "}, "Falta o nome")):
            with self.assertRaisesRegex(F.ErroFerramenta, erro):
                chamar("novo_banco", args, self.d)


class TestNovas190(unittest.TestCase):
    """1.90.0 (as rondas do CorrerIA: "revisa se mais etapas ou ferramentas devem ser integradas"): os benefícios e as
    oportunidades, só leitura."""

    def test_beneficios_com_o_que_sobra_as_milhas_e_o_proximo_nivel(self):
        d = dados()
        self.assertEqual(chamar("beneficios", {}, d), ("Nenhum benefício em Mais › Benefícios.", False))
        d["beneficios"] = [
            {"id": "bn-vip", "nome": "Sala VIP", "tipo": "contagem", "total": 4, "renova": "ano", "desde": "2026-01-01", "usos": [{"data": "2026-03-01", "qtd": 1}]},
            {"id": "bn-mil", "nome": "Voa Mais", "tipo": "milhas", "pessoa": "Ana", "saldo": 12000, "saldo_em": "2026-11-01",
             "vencem": [{"qtd": 2000, "data": "2027-01-10"}], "proximo": {"nivel": "Ouro", "pede": 20000, "tem": 15000}},
        ]
        t, mudou = chamar("beneficios", {}, d)
        self.assertFalse(mudou)
        self.assertIn("Sala VIP |", t)
        self.assertIn("sobram 3 de 4", t)
        self.assertIn("Voa Mais | Ana | 12.000", t)
        self.assertIn("2.000 em 2027-01-10", t)
        self.assertIn("nível Ouro | Voa Mais · Ana | 20.000 qualificáveis | faltam 5.000", t)
        self.assertIn(t, F.chat.resumo(d, HOJE), "o mesmo texto do resumo")

    def test_oportunidades_so_pelo_servidor_e_o_texto(self):
        with self.assertRaises(LookupError):
            chamar("oportunidades", {}, dados())
        x = {"id": "td:a", "nome": "Tesouro IPCA+ 2035", "fonte": "Tesouro Direto", "indexador": "ipca_mais", "taxa": 7.5, "vencimento": "2035-05-15",
             "minimo": 35.2, "eq": {"grupo": "ipca", "valor": 7.5}, "passa": "alvo", "meus": None}
        outras = [dict(x, id=f"td:{k}", nome=f"Tesouro Selic 20{k}", indexador="selic_mais", taxa=0.1, eq={"grupo": "pos", "valor": 100}, passa="") for k in range(29, 34)]
        t = F.texto_oportunidades([x] + outras, [{"nome": "Cine Mais", "preco": 9.9, "meses": 3, "normal": 29.9, "ate": "2026-12-10"}])
        self.assertIn("Investimentos que passam do que a casa quer:\n- Tesouro IPCA+ 2035: IPCA + 7,50% · Tesouro Direto · vence em 15/05/2035 · mínimo R$ 35,20", t)
        self.assertEqual(t.count("Tesouro Selic"), 3, "das que não passam, as três melhores de cada tipo")
        self.assertIn("- Cine Mais: R$ 9,90 por mês por 3 meses (depois R$ 29,90), até 10/12/2026", t)
        t = F.texto_oportunidades([x] + outras, [], so_passam=True)
        self.assertEqual((t.count("Tesouro Selic"), "Nenhuma assinatura em promoção." in t), (0, True))
        t = F.texto_oportunidades(outras, [], ia=False, avisos="O Tesouro Direto ainda não foi lido.")
        self.assertIn("Nenhum investimento passa do que a casa quer agora.", t)
        self.assertIn("pedem o Usar IA ligado", t)
        self.assertTrue(t.endswith("O Tesouro Direto ainda não foi lido."))
        self.assertEqual([f["nome"] for f in F.lista() if not f["grava"]][-7:], ["imposto_de_renda", "contas_do_ano", "oportunidades", "dicas", "ler_arquivo", "identificar_beneficios", "horas"])


class TestAlterarLancamentos(unittest.TestCase):
    """1.94.0 (o dono, às ferramentas que faltavam para o CorrerIA: "pode colocar todas"): o Alterar do Caixa › Selecionar."""

    def test_uma_conta_sem_valor_nao_vira_paga(self):
        """1.202.5: o marcar_pago já pedia o valor (1.202.4), e este não."""
        next(r for r in self.d["recorrencias"] if r["id"] == "r-net")["valor"] = 0
        antes = json.dumps(self.d, sort_keys=True)
        with self.assertRaisesRegex(F.ErroFerramenta, "^Sem valor: Internet.*marcar_pago, dizendo o valor"):
            chamar("alterar_lancamentos", {"ids": ["v:r-net:2026-12"], "pago": True}, self.d)
        self.assertEqual(json.dumps(self.d, sort_keys=True), antes)

    def setUp(self):
        self.d = dados()

    def gravar(self, **a):
        t, mudou = chamar("alterar_lancamentos", a, self.d)
        self.assertTrue(mudou)
        return t

    def lanc(self, lid):
        return next(x for x in self.d["lancamentos"] if x["id"] == lid)

    def test_categoria_e_situacao_de_varios_e_o_fixo_do_mes(self):
        t = self.gravar(ids=["l-luz", "l-agua", "v:r-net:2026-11"], categoria="Casa", pago=True)
        self.assertEqual(t, "3 lançamentos alterados (categoria Casa e pago).")
        self.assertEqual((self.lanc("l-luz")["pago"], self.lanc("l-agua")["categoria"]), (True, "c-casa"))
        fixo = next(x for x in self.d["lancamentos"] if x.get("recorrencia") == "r-net" and x.get("competencia") == "2026-11")
        self.assertEqual((fixo["pago"], fixo["categoria"]), (True, "c-casa"), "o fixo do mês vira lançamento, só ele")
        self.assertIn("já estavam assim", self.gravar(ids=["l-luz", "l-velha"], pago=True))
        self.assertEqual(self.gravar(ids=["l-luz"], pago=True), "Nada mudou: os 1 já estavam assim.")
        self.assertIn("(a receber)", self.gravar(ids=["l-sal"], pago=False))

    def test_a_receita_fixa_leva_as_vinculadas(self):
        self.d["recorrencias"].append({"id": "r-plano", "tipo": "despesa", "descricao": "Plano", "valor": 80, "dia": 5, "inicio": "2026-01", "vinculo": "r-sal"})
        self.d["lancamentos"].append({"id": "l-avulsa", "tipo": "despesa", "descricao": "Avulsa", "valor": 10, "data": "2026-11-02", "vinculo": "r-sal"})
        self.gravar(ids=["v:r-sal:2026-11"], pago=True)
        plano = next(x for x in self.d["lancamentos"] if x.get("recorrencia") == "r-plano")
        self.assertEqual((plano["pago"], plano["cartao"], plano["competencia"]), (True, False, "2026-11"))
        self.assertTrue(self.lanc("l-avulsa")["pago"])
        self.gravar(ids=["v:r-sal:2026-11"], pago=False)
        self.assertFalse(plano["pago"])
        self.assertFalse(self.lanc("l-avulsa")["pago"])

    def test_marcar_pago_e_editar_levam_as_vinculadas(self):
        """«Recebi o salário» pelo CorrerIA (marcar_pago ou editar_lancamento com pago): como o Recebi e o Salvar da tela, o
        plano vinculado sai junto (o saldo fica com o líquido, e o plano não fica em aberto nem atrasado)."""
        self.d["recorrencias"].append({"id": "r-plano", "tipo": "despesa", "descricao": "Plano", "valor": 400, "dia": 5, "inicio": "2026-01", "vinculo": "r-sal"})
        self.d["lancamentos"] = [x for x in self.d["lancamentos"] if x["id"] != "l-sal"]
        saldo0 = calc.caixa(self.d, HOJE)["saldo"]
        chamar("marcar_pago", {"id": "v:r-sal:2026-11", "valor": 5000}, self.d)
        plano = next(x for x in self.d["lancamentos"] if x.get("recorrencia") == "r-plano")
        self.assertEqual((plano["pago"], plano["competencia"], plano["data"]), (True, "2026-11", "2026-11-05"))
        self.assertEqual(round(calc.caixa(self.d, HOJE)["saldo"] - saldo0, 2), 4600, "o salário menos o plano")
        chamar("marcar_pago", {"id": "v:r-sal:2026-11", "pago": False}, self.d)
        self.assertFalse(plano["pago"], "desfeito: o plano volta junto")
        chamar("editar_lancamento", {"id": "v:r-sal:2026-11", "pago": True, "data": "2026-11-06"}, self.d)
        self.assertEqual((plano["pago"], plano["data"]), (True, "2026-11-06"), "no dia em que o salário entrou")

    def test_o_que_vale(self):
        for args, erro in (({"ids": ["l-luz"]}, "Diga o que muda"), ({"ids": []}, "ids"), ({"ids": ["l-luz"], "pago": "sim"}, "true ou false"),
                           ({"ids": ["l-luz", "l-sal"], "pago": True}, "um tipo só"), ({"ids": ["k2"], "pago": True}, "Compras no cartão"),
                           ({"ids": ["l-aj"], "pago": True}, "não mudam assim"), ({"ids": ["l-vin"], "pago": True}, "não mudam assim"),
                           ({"ids": ["l-luz"], "categoria": "Viagem"}, "Categoria não encontrada"), ({"ids": ["nada"], "pago": True}, "Não encontrei")):
            with self.subTest(args=args), self.assertRaisesRegex(F.ErroFerramenta, erro):
                chamar("alterar_lancamentos", args, self.d)
        self.assertIn("1 lançamento alterado", self.gravar(ids=["k2"], categoria="Casa"), "no cartão, só a categoria")


class TestDicas(unittest.TestCase):
    """1.95.0 (o dono, às ferramentas que faltavam para o CorrerIA: "pode seguir neles"): o texto das dicas de economia."""

    def test_as_que_valem_e_as_outras(self):
        subs = [{"chave": "r:a", "nome": "Som Livre Exemplo", "valor": 21.9}, {"chave": "r:b", "nome": "Vídeo Exemplo", "valor": 39.9}]
        vale = [dict(subs[0], preco_anual=219.0, real=38.5, conferido="2026-11-10T08:00:00")]
        t = F.texto_dicas(vale, subs)
        self.assertEqual(t.split("\n"), ["1 dica de economia (pagar o plano anual; o que sobra por ano, já com o que o dinheiro renderia):",
                                         "- Som Livre Exemplo: paga R$ 21,90 por mês; o anual custa R$ 219,00 e sobram uns R$ 38,50 por ano (preço conferido em 10/11/2026)",
                                         "As outras assinaturas que o app acompanha: Vídeo Exemplo (R$ 39,90)."])
        self.assertTrue(F.texto_dicas([], subs).startswith("Nenhuma dica de economia agora."))
        self.assertIn("não achou assinaturas", F.texto_dicas([], []))
        self.assertIn("estão desligadas", F.texto_dicas([], subs, True))
        with self.assertRaises(LookupError):
            chamar("dicas", {}, dados())


class TestCompararMeses(unittest.TestCase):
    """1.96.0 (o dono, às ferramentas que faltavam para o CorrerIA: "pode seguir em todas"): os gastos por categoria de um mês contra outro."""

    def setUp(self):
        self.d = dados()
        self.d["lancamentos"] += [
            {"id": "o1", "tipo": "despesa", "descricao": "Luz de outubro", "valor": 100, "data": "2026-10-10", "categoria": "c-casa"},
            {"id": "o2", "tipo": "despesa", "descricao": "Fim do mês", "valor": 70, "data": "2026-10-28", "categoria": "c-casa"},
            {"id": "o3", "tipo": "despesa", "descricao": "Feira", "valor": 300, "data": "2026-10-05"}]

    def test_o_mes_atual_vai_ate_hoje_nos_dois(self):
        t, mudou = chamar("comparar_meses", {}, self.d)
        self.assertFalse(mudou)
        self.assertEqual(t.split("\n"), ["Gastos de novembro de 2026 (até o dia 15): R$ 191,00; de outubro de 2026 (até o dia 15): R$ 451,00, −58%.",
                                         "Nenhuma categoria subiu.", "Caíram (2):",
                                         "- Sem categoria: R$ 191,00 (antes R$ 351,00; −R$ 160,00)", "- Casa: R$ 0,00 (antes R$ 100,00; −R$ 100,00)"])

    def test_meses_inteiros_o_que_mais_subiu_primeiro(self):
        t = chamar("comparar_meses", {"mes": "2026-10", "com": "2026-09"}, self.d)[0].split("\n")
        self.assertEqual(t[:2], ["Gastos de outubro de 2026: R$ 641,00; de setembro de 2026: R$ 121,00, +430%.", "Subiram (2):"])
        self.assertEqual(t[3], "- Casa: R$ 290,00 (antes R$ 120,00; +R$ 170,00, +142%)")
        self.assertEqual(len(t), 4)
        vazio = {"lancamentos": [], "recorrencias": [], "categorias": []}
        self.assertTrue(chamar("comparar_meses", {"mes": "2026-10"}, vazio)[0].endswith("Nenhum gasto nos dois."))

    def test_o_que_nao_vale(self):
        for args, erro in (({"mes": "outubro"}, "mes: um mês"), ({"com": "2026-13"}, "com: um mês"), ({"mes": "2026-10", "com": "2026-10"}, "o mesmo"),
                           ({"mes": "2026-12"}, "ainda não chegou")):
            with self.assertRaisesRegex(F.ErroFerramenta, erro):
                chamar("comparar_meses", args, self.d)


class TestQuadros1118(unittest.TestCase):
    """1.118.0 (o dono, aos quadros novos do CorrerIA: "Todos"): os gastos do mês por categoria (o gráfico Por categoria do
    Caixa) e as assinaturas dos fixos, em JSON, para os quadros Gastos do mês e Assinaturas."""

    def test_gastos_do_mes_como_o_grafico(self):
        d = dados()
        d["lancamentos"] += [
            {"id": "g1", "tipo": "despesa", "descricao": "Feira", "valor": 300, "data": "2026-11-08", "categoria": "c-mercado"},
            {"id": "g2", "tipo": "despesa", "descricao": "Categoria apagada", "valor": 5, "data": "2026-11-09", "categoria": "c-sumiu"},
            {"id": "g3", "tipo": "despesa", "descricao": "Pulado", "valor": 999, "data": "2026-11-09", "categoria": "c-mercado", "pulado": True},
            {"id": "g4", "tipo": "despesa", "descricao": "Outubro", "valor": 70, "data": "2026-10-28", "categoria": "c-mercado"}]
        r = json_de("gastos_mes", {}, d)
        # o cartão conta pela compra (Mercado e Farmácia), o fixo que falta lançar (Internet) entra, o ajuste e o estorno
        # (recebimento) não; a categoria que não existe mais vai para Sem categoria
        self.assertEqual(r, {"mes": "2026-11", "total": 836.46, "categorias": [
            {"nome": "Casa", "cor": "#62B5FF", "valor": 300.46}, {"nome": "Mercado", "cor": "#4ED3A6", "valor": 300.0},
            {"nome": "Sem categoria", "cor": "", "valor": 236.0}]})
        self.assertEqual(json_de("gastos_mes", {"mes": "2026-10"}, d)["total"], 240.0, "outubro: a Atrasada, a Internet e os 70")
        self.assertEqual(json_de("gastos_mes", {"mes": "2026-12"}, {"lancamentos": [], "recorrencias": [], "categorias": []}),
                         {"mes": "2026-12", "total": 0, "categorias": []})
        for args in ({"mes": "novembro"}, {"mes": "2026-13"}):
            with self.assertRaisesRegex(F.ErroFerramenta, "mes: um mês"):
                chamar("gastos_mes", args, d)

    def test_gastos_com_o_limite_e_o_mes_do_caixa(self):
        """1.201.0: o Limite por mês da categoria vai junto; com O mês fecha no dia 20, 25 de novembro já é dezembro, como na tela."""
        d = dict(dados(), recorrencias=[], ajustes={"mes_fecha": "dia", "mes_dia": 20}, lancamentos=[
            {"id": "a", "tipo": "despesa", "descricao": "Feira", "valor": 300, "data": "2026-11-10", "categoria": "c-mercado"},
            {"id": "b", "tipo": "despesa", "descricao": "Feira", "valor": 90, "data": "2026-11-25", "categoria": "c-mercado"},
            {"id": "c", "tipo": "despesa", "descricao": "Cinema", "valor": 50, "data": "2026-10-25", "categoria": "c-lazer"}])
        next(c for c in d["categorias"] if c["id"] == "c-mercado")["limite"] = 800
        r = json_de("gastos_mes", {}, d)
        self.assertEqual((r["mes"], [(c["nome"], c["valor"], c.get("limite")) for c in r["categorias"]]), ("2026-11", [("Mercado", 300, 800), ("Lazer", 50, None)]))
        self.assertEqual([(c["nome"], c["valor"]) for c in json_de("gastos_mes", {"mes": "2026-12"}, d)["categorias"]], [("Mercado", 90)])

    def test_gastos_ate_12_categorias(self):
        d = dados()
        d["categorias"] = [{"id": f"c{i}", "nome": f"Cat {i}", "tipo": "despesa", "cor": "azul"} for i in range(14)]
        d["recorrencias"] = []
        d["lancamentos"] = [{"id": f"l{i}", "tipo": "despesa", "descricao": "x", "valor": i + 1, "data": "2026-11-03", "categoria": f"c{i}"} for i in range(14)]
        r = json_de("gastos_mes", {"mes": "2026-11"}, d)
        self.assertEqual([c["nome"] for c in r["categorias"]], [f"Cat {i}" for i in range(13, 1, -1)], "da maior para a menor, até 12")
        self.assertEqual((r["total"], r["categorias"][0]["cor"]), (105.0, ""), "o total é o do mês todo; cor só #RRGGBB")

    def test_assinaturas_dos_fixos(self):
        d = dados()
        d["recorrencias"] += [
            {"id": "a1", "tipo": "despesa", "descricao": "Spotify Família", "valor": 34.9, "dia": 12, "inicio": "2026-01", "categoria": "c-lazer"},
            {"id": "a2", "tipo": "despesa", "descricao": "Netflix", "valor": 44.9, "dia": 3, "inicio": "2026-01"},
            {"id": "a3", "tipo": "despesa", "descricao": "Revista da Ana", "valor": 120, "dia": 7, "freq": "anual", "inicio": "2026-03", "categoria": "c-assinaturas"},
            {"id": "a4", "tipo": "despesa", "descricao": "Deezer", "valor": 20, "dia": 7, "inicio": "2025-01", "fim": "2026-10"},
            {"id": "a5", "tipo": "despesa", "descricao": "Disney+", "valor": 30, "dia": 7, "inicio": "2026-12"},
            {"id": "a6", "tipo": "despesa", "descricao": "Academia do Beto", "valor": 99, "dia": 5, "inicio": "2026-01", "categoria": "c-saude"}]
        r = json.loads(F.texto_assinaturas(d, HOJE, {"a1": "Família", "a6": "Plano"}))
        # a que acabou (Deezer) e a que ainda não começou (Disney+) ficam fora; a anual vem por mês, sem o dia; a Academia não é assinatura
        self.assertEqual(r, {"total_mes": 89.8, "assinaturas": [
            {"nome": "Netflix", "valor_mes": 44.9, "dia": 3}, {"nome": "Spotify Família", "valor_mes": 34.9, "dia": 12, "plano": "Família"},
            {"nome": "Revista da Ana", "valor_mes": 10.0}]})
        self.assertEqual(json.loads(F.texto_assinaturas(dados(), HOJE)), {"total_mes": 0, "assinaturas": []})
        # 1.203.0: para o OdisseIA, só os nomes, sem o valor que a pessoa escreveu junto e sem repetir
        self.assertEqual(F.nomes_assinaturas(d, HOJE), ["Netflix", "Revista da Ana", "Spotify Família"])
        d["recorrencias"] += [{"id": "a7", "tipo": "despesa", "descricao": "netflix", "valor": 10, "dia": 1, "inicio": "2026-01"},
                              {"id": "a8", "tipo": "despesa", "descricao": "Disney+ (R$ 43,90)", "valor": 43.9, "dia": 1, "inicio": "2026-01"},
                              {"id": "a9", "tipo": "despesa", "descricao": "HBO Max 29,90", "valor": 29.9, "dia": 1, "inicio": "2026-01"},
                              {"id": "a10", "tipo": "despesa", "descricao": "R$ 12,00", "valor": 12, "dia": 1, "inicio": "2026-01", "categoria": "c-assinaturas"}]
        self.assertEqual(F.nomes_assinaturas(d, HOJE), ["Disney+", "HBO Max", "Netflix", "Revista da Ana", "Spotify Família"])
        self.assertEqual(F.nomes_assinaturas(dados(), HOJE), [])
        with self.assertRaises(LookupError):
            chamar("assinaturas", {}, d)


class TestForaDoPadrao(unittest.TestCase):
    """1.97.0 (o dono, ao «Algo estranho»: "pode fazer todos"): o que foge do costume nos gastos do mês, sem a IA."""

    def base(self):
        ls = []
        for i, (m, luz) in enumerate((("08", 100), ("09", 110), ("10", 90))):
            ls += [{"id": f"l{i}", "tipo": "despesa", "descricao": f"Luz de {['agosto', 'setembro', 'outubro'][i]}", "valor": luz, "data": f"2026-{m}-10"},
                   {"id": f"m{i}", "tipo": "despesa", "descricao": "Mercado", "valor": 80, "data": f"2026-{m}-05"},
                   {"id": f"n{i}", "tipo": "despesa", "descricao": "Mercado", "valor": 60, "data": f"2026-{m}-20"}]
        return {"lancamentos": ls, "recorrencias": [], "categorias": [], "bancos": [], "investimentos": []}

    def test_nada_fora_do_padrao(self):
        d = self.base()
        d["lancamentos"].append({"id": "a", "tipo": "despesa", "descricao": "Luz de novembro", "valor": 105, "data": "2026-11-10"})
        t, mudou = chamar("fora_do_padrao", {}, d)
        self.assertFalse(mudou)
        self.assertEqual(t, "Nada fora do padrão nos gastos de novembro de 2026 (até o dia 15).")

    def test_mais_caro_repetido_e_compra_grande(self):
        d = self.base()
        d["lancamentos"] += [
            {"id": "a", "tipo": "despesa", "descricao": "Luz de novembro", "valor": 150, "data": "2026-11-10"},
            {"id": "b", "tipo": "despesa", "descricao": "Padaria Pão Bom", "valor": 18.5, "data": "2026-11-12"},
            {"id": "c", "tipo": "despesa", "descricao": "Padaria Pão Bom", "valor": 18.5, "data": "2026-11-12"},
            {"id": "d", "tipo": "despesa", "descricao": "Geladeira nova 1/10", "valor": 900, "data": "2026-11-03"},
            {"id": "e", "tipo": "despesa", "descricao": "Bala", "valor": 2, "data": "2026-11-04"},
            {"id": "f", "tipo": "despesa", "descricao": "Bala", "valor": 2, "data": "2026-11-04"},
            {"id": "g", "tipo": "despesa", "descricao": "Mercado", "valor": 500, "data": "2026-11-20"},
            {"id": "h", "tipo": "receita", "descricao": "Salário extra", "valor": 5000, "data": "2026-11-05"},
            {"id": "i", "tipo": "despesa", "descricao": "Acerto", "valor": 5000, "data": "2026-11-05", "ajuste": True}]
        t = chamar("fora_do_padrao", {}, d)[0].split("\n")
        self.assertEqual(t, ["Fora do padrão nos gastos de novembro de 2026 (até o dia 15): 3.",
                             "Mais caro que o costume (1):",
                             "- Luz de novembro: R$ 150,00 (a média de 3 meses é R$ 100,00; +R$ 50,00, +50%)",
                             "Parece repetido (1):",
                             "- Padaria Pão Bom: 2 vezes de R$ 18,50 em 12/11",
                             "Compra grande, fora do costume (1):",
                             "- Geladeira nova 1/10: R$ 900,00 em 03/11 (uma compra de costume fica perto de R$ 80,00)"])

    def test_pouco_para_comparar(self):
        d = {"lancamentos": [{"id": "a", "tipo": "despesa", "descricao": "Sofá", "valor": 3000, "data": "2026-11-03"},
                             {"id": "b", "tipo": "despesa", "descricao": "Luz", "valor": 300, "data": "2026-11-03"},
                             {"id": "c", "tipo": "despesa", "descricao": "Luz", "valor": 100, "data": "2026-10-03"},
                             {"id": "x", "tipo": "despesa", "descricao": "2026", "valor": 9, "data": "2026-11-03"}], "recorrencias": [], "categorias": []}
        self.assertTrue(chamar("fora_do_padrao", {}, d)[0].startswith("Nada fora do padrão"), "um mês só de histórico e menos de 5 compras: não acusa")
        self.assertEqual(F._chave_gasto("Luz de Outubro 2026 (3/10)"), "luz")


class TestLote2(unittest.TestCase):
    """1.98.0 (o dono, às ideias com a IA: "pode seguir no lote 2"): a categoria aprendida com o uso e a previsão do mês, sem a IA."""

    def casa(self):
        ls = []
        for m in ("08", "09", "10"):
            ls += [{"id": f"m{m}", "tipo": "despesa", "descricao": "Mercado Bom", "valor": 300, "data": f"2026-{m}-10", "categoria": "c-mercado"},
                   {"id": f"p{m}", "tipo": "despesa", "descricao": "Sofá 1/3", "valor": 200, "data": f"2026-{m}-12", "grupo": "g1"},
                   {"id": f"f{m}", "tipo": "despesa", "descricao": "Internet", "valor": 100, "data": f"2026-{m}-05", "recorrencia": "r1", "competencia": f"2026-{m}"},
                   {"id": f"s{m}", "tipo": "receita", "descricao": "Salário", "valor": 5000, "data": f"2026-{m}-05"}]
        ls += [{"id": "n1", "tipo": "despesa", "descricao": "Mercado Bom", "valor": 150, "data": "2026-11-10", "categoria": "c-mercado"},
               {"id": "n2", "tipo": "despesa", "descricao": "Dentista", "valor": 250, "data": "2026-11-25"},
               {"id": "n3", "tipo": "despesa", "descricao": "Acerto", "valor": 999, "data": "2026-11-03", "ajuste": True}]
        return {"lancamentos": ls, "categorias": calc.categorias_padrao(), "bancos": [], "investimentos": [],
                "recorrencias": [{"id": "r1", "tipo": "despesa", "descricao": "Internet", "valor": 100, "dia": 20, "inicio": "2026-08", "freq": "mensal"}]}

    def test_previsao_do_mes(self):
        d = self.casa()
        p = calc.previsao_mes(d, HOJE)
        # até o dia 15: o mercado (150); marcado: o dentista (250) e a internet do dia 20 (100); o dia a dia: 300 por mês de mercado
        self.assertEqual((p["ate_hoje"], p["marcado"], p["meses_base"], p["media"]), (150.0, 350.0, 3, 600.0))
        por_dia = (300 / 31 + 300 / 30 + 300 / 31) / 3
        self.assertAlmostEqual(p["dia_a_dia"], round(por_dia * 15, 2), places=2)
        self.assertAlmostEqual(p["previsto"], round(500 + por_dia * 15, 2), places=2)
        t, mudou = chamar("previsao_mes", {}, d)
        self.assertFalse(mudou)
        linhas = t.split("\n")
        self.assertEqual(linhas.pop(0), "Fim de novembro de 2026: vai faltar R$ 646,77 (entra R$ 0,00, sai R$ 500,00 e mais R$ 146,77 do dia a dia).",
                         "1.149.0: primeiro, como o mês fecha; sem salário em novembro, falta tudo o que sai")
        self.assertEqual(linhas[0], "Previsão de gastos de novembro de 2026: R$ 646,77.")
        self.assertEqual(linhas[1:3], ["- Até hoje (dia 15): R$ 150,00", "- Já marcado até o fim do mês (fixos, parcelas e contas lançadas): R$ 350,00"])
        self.assertEqual(linhas[3], "- Dia a dia que ainda deve vir (R$ 9,78 por dia, a média de 3 meses, em 15 dias): R$ 146,77")
        self.assertEqual(linhas[4], "A média dos últimos 3 meses foi R$ 600,00, 8% acima.")
        vazio = {"lancamentos": [{"id": "x", "tipo": "despesa", "descricao": "Pão", "valor": 10, "data": "2026-11-02"}], "recorrencias": [], "categorias": []}
        self.assertEqual(chamar("previsao_mes", {}, vazio)[0].split("\n")[-1], "Sem meses anteriores para comparar: a previsão é só o que já saiu e o que está marcado.")
        jan = calc.previsao_mes(d, date(2027, 1, 31))
        self.assertEqual((jan["mes"], jan["meses_base"], jan["dia_a_dia"]), ("2027-01", 3, 0.0), "janeiro olha dezembro (a internet fixa), novembro e outubro; no último dia, nada por vir")
        um = dict(vazio, lancamentos=vazio["lancamentos"] + [{"id": "y", "tipo": "despesa", "descricao": "Pão", "valor": 310, "data": "2026-10-02"}])
        self.assertIn("a média de 1 mês, em 15 dias", chamar("previsao_mes", {}, um)[0])
        self.assertIn("O mês anterior com gastos somou R$ 310,00, 48% abaixo.", chamar("previsao_mes", {}, um)[0])

    def test_1_149_fim_do_mes(self):
        """1.149.0 (o dono: "Criar um card bonito com a previsão para o final do mês, se sobrar dinheiro uma cor, se faltar outra"):
        o que entra menos o que sai no mês, pela data do caixa, com os descontos na fonte e o dia a dia que ainda deve vir."""
        d = self.casa()
        d["bancos"] = [{"id": "b1", "nome": "Banco Azul", "contas": [{"id": "k1", "pessoa": "Ana", "cartao": True, "fechamento": 1, "vencimento": 8}]}]
        d["lancamentos"] += [
            {"id": "s11", "tipo": "receita", "descricao": "Salário", "valor": 5000, "data": "2026-11-05", "pago": True,
             "descontos": [{"id": "x1", "descricao": "INSS", "modo": "pct", "valor": 10}]},
            {"id": "b11", "tipo": "receita", "descricao": "Bico", "valor": 300, "data": "2026-11-28"},
            {"id": "c11", "tipo": "despesa", "descricao": "Tênis", "valor": 400, "data": "2026-11-10", "conta": "k1", "cartao": True},
            {"id": "z11", "tipo": "despesa", "descricao": "Pulado", "valor": 77, "data": "2026-11-12", "pulado": True}]
        f = calc.fim_do_mes(d, HOJE)
        # entra: 5.000 pago e 300 a receber; sai: o INSS (500, pago com o salário), o mercado, o dentista e a internet (500 a
        # pagar); o tênis no cartão vai para a fatura de dezembro; o acerto e o pulado ficam de fora
        self.assertEqual((f["entrou"], f["a_receber"], f["saiu"], f["a_pagar"]), (5000.0, 300.0, 500.0, 500.0))
        self.assertEqual((f["entra"], f["sai"], f["mes"], f["dia"], f["dias_mes"]), (5300.0, 1000.0, "2026-11", 15, 30))
        self.assertAlmostEqual(f["resultado"], round(5300 - 1000 - f["dia_a_dia"], 2), places=2)
        self.assertEqual(f["dia_a_dia"], calc.previsao_mes(d, HOJE)["dia_a_dia"])
        t = chamar("previsao_mes", {}, d)[0].split("\n")[0]
        self.assertEqual(t, "Fim de novembro de 2026: vai sobrar R$ 4.153,23 (entra R$ 5.300,00, sai R$ 1.000,00 e mais R$ 146,77 do dia a dia).")
        zero = {"lancamentos": [{"id": "a", "tipo": "receita", "descricao": "Venda", "valor": 80, "data": "2026-11-02", "pago": True},
                                {"id": "b", "tipo": "despesa", "descricao": "Conserto", "valor": 80, "data": "2026-11-03", "pago": True}],
                "recorrencias": [], "categorias": []}
        self.assertEqual(chamar("previsao_mes", {}, zero)[0].split("\n")[0], "Fim de novembro de 2026: fecha no zero (entra R$ 80,00, sai R$ 80,00).")

    def test_lancar_sem_categoria_usa_a_que_a_casa_costuma_dar(self):
        d = self.casa()
        chamar("lancar", {"tipo": "despesa", "descricao": "Mercado Bom 12/11", "valor": 20}, d)
        self.assertEqual(d["lancamentos"][-1]["categoria"], "c-mercado")
        chamar("lancar", {"tipo": "despesa", "descricao": "Cinema", "valor": 20}, d)
        self.assertEqual(d["lancamentos"][-1]["categoria"], "c-outros-gastos", "sem costume: Outros, como antes")
        chamar("lancar", {"tipo": "despesa", "descricao": "Mercado Bom", "valor": 20, "categoria": "Lazer"}, d)
        self.assertEqual(d["lancamentos"][-1]["categoria"], "c-lazer", "a que a pessoa disse vale")
        self.assertEqual(calc.categoria_aprendida(d, "receita", "Mercado Bom"), "")
        its = F.linhas_email(d, {"lancamentos": [{"descricao": "MERCADO BOM", "valor": 9, "tipo": "despesa", "categoria": "c-outros-gastos"},
                                                 {"descricao": "Mercado Bom", "valor": 9, "tipo": "despesa", "categoria": "c-saude"}]}, hoje=HOJE)
        self.assertEqual([i["categoria"] for i in its][:2], ["c-mercado", "c-saude"])

    def test_1_192_o_estorno_no_cartao(self):
        """Lançar e mudar um recebimento no cartão (a compra devolvida): vai para a fatura, e o saldo da conta não muda."""
        d = dados()
        saldo, m = calc.caixa(d, HOJE)["saldo"], calc.mapa_contas(d)
        t, _ = chamar("lancar", {"tipo": "receita", "descricao": "Estorno da loja", "valor": 40, "conta": "cc", "cartao": True}, d)
        l = d["lancamentos"][-1]
        self.assertEqual((l["cartao"], l["pago"], calc.data_caixa(l, m, d)), (True, False, date(2026, 12, 10)))
        self.assertIn("Banco Azul · Ana (cartão de crédito, fatura de 10/12/2026) · a descontar", t)
        fat = lambda: next(c["valor"] for c in json_de("contas_a_pagar", {}, d)["contas"] if c["id"] == "f:cc|2026-12-10")  # noqa: E731
        self.assertEqual((fat(), calc.caixa(d, HOJE)["saldo"]), (125 - 40, saldo))
        chamar("editar_lancamento", {"id": l["id"], "cartao": False, "pago": True}, d)
        self.assertEqual((l["cartao"], fat(), calc.caixa(d, HOJE)["saldo"]), (False, 125, saldo + 40), "entrou na conta: um recebimento comum")
        chamar("editar_lancamento", {"id": l["id"], "cartao": True}, d)
        self.assertEqual((l["cartao"], fat()), (True, 85))
        with self.assertRaisesRegex(F.ErroFerramenta, "Diga a conta do cartão"):
            chamar("lancar", {"tipo": "receita", "descricao": "Estorno", "valor": 1, "cartao": True}, d)
        with self.assertRaisesRegex(F.ErroFerramenta, "não tem cartão"):
            d["bancos"][0]["contas"].append({"id": "c-sem", "pessoa": "Beto"})
            chamar("editar_lancamento", {"id": "l-sal", "conta": "c-sem", "cartao": True}, d)

    def test_1_192_mudar_o_dia_de_uma_compra_paga(self):
        """A resposta conta a fatura do dia novo (dizia a de antes, e a tela mostrava a outra)."""
        d = dados()
        x = {"id": "c-paga", "tipo": "despesa", "descricao": "Livraria", "valor": 50, "categoria": "", "conta": "cc", "cartao": True, "data": "2026-11-08",
             "pago": True, "fatura": "2026-12-10"}
        d["lancamentos"].append(x)
        agora, antes = chamar("editar_lancamento", {"id": "c-paga", "data": "2026-09-10"}, d)[0].split(" Antes: ")
        self.assertIn("fatura de 10/12/2026", antes)
        self.assertIn(f"fatura de {calc.fatura_de(calc.mapa_contas(d)['cc'], date(2026, 9, 10)).strftime('%d/%m/%Y')}", agora)
        x["fatura"] = "2026-12-10"
        self.assertIn("fatura de 10/12/2026", chamar("editar_lancamento", {"id": "c-paga", "obs": "presente"}, d)[0].split(" Antes: ")[0], "sem mudar o dia, fica a fatura em que foi paga")

    def test_1_192_o_estorno_na_fatura_do_email(self):
        d = dados()
        res = {"lancamentos": [{"descricao": "Loja Azul", "valor": 100, "tipo": "despesa", "cartao": True, "banco": "Banco Azul", "data": "2026-11-08"},
                               {"descricao": "Estorno Loja Azul", "valor": 30, "tipo": "receita", "cartao": True, "banco": "Banco Azul", "data": "2026-11-09"},
                               {"descricao": "Pagamento recebido", "valor": 900, "tipo": "receita", "cartao": True, "banco": "Banco Azul", "pagamento_fatura": True},
                               {"descricao": "Pix do João", "valor": 50, "tipo": "receita", "cartao": False, "banco": "Banco Azul", "data": "2026-11-10"}]}
        its = F.linhas_email(d, res, hoje=HOJE)
        self.assertEqual([(i["no_cartao"], i["desconsiderado"]) for i in its], [(True, False), (True, False), (False, True), (False, False)])
        antes = len(d["lancamentos"])
        F.lancar_email(d, {"id": "e1", "estado": "conferir", "de": "Banco Azul", "resultado": res}, {}, hoje=HOJE)
        self.assertEqual([(l["descricao"], l["cartao"], l["pago"]) for l in d["lancamentos"][antes:]],
                         [("Loja Azul", True, False), ("Estorno Loja Azul", True, False), ("Pix do João", False, True)])

    def test_1_201_a_parcela_com_o_dia_da_compra(self):
        """A fatura traz a parcela 3/10 com o dia da compra, dois meses antes: ela é a de agora, e a da fatura seguinte já está lançada."""
        def fatura(parcela, *outras):
            return {"lancamentos": [{"descricao": "Loja Azul", "valor": 100, "tipo": "despesa", "cartao": True, "banco": "Banco Azul", "data": "2026-09-08", "parcela_atual": parcela, "parcelas_total": 10}]
                    + [{"descricao": n, "valor": v, "tipo": "despesa", "cartao": True, "banco": "Banco Azul", "data": dt} for n, v, dt in outras]}
        d, antes = dados(), len(dados()["lancamentos"])
        res = fatura(3, ("Padaria", 12, "2026-11-09"))
        self.assertEqual([(i["data"], i["dup"]) for i in F.linhas_email(d, res, hoje=HOJE)], [("2026-11-08", False), ("2026-11-09", False)])
        F.lancar_email(d, {"id": "e1", "estado": "conferir", "de": "Banco Azul", "resultado": res}, {}, hoje=HOJE)
        self.assertEqual([(l["parcela"], l["data"]) for l in d["lancamentos"][antes:] if l["descricao"] == "Loja Azul"][:2], [("3/10", "2026-11-08"), ("4/10", "2026-12-08")])
        its = F.linhas_email(d, fatura(4, ("Farmácia", 20, "2026-12-07")), hoje=date(2026, 12, 15))
        self.assertEqual([(i["data"], i["dup"]) for i in its], [("2026-12-08", True), ("2026-12-07", False)])
        # sem outra compra na fatura, não há com o que comparar; e a que já vem com o dia da vez fica como está
        self.assertEqual([i["data"] for i in F.linhas_email(dados(), fatura(3), hoje=HOJE)], ["2026-09-08"])
        self.assertEqual([i["data"] for i in F.linhas_email(dados(), fatura(3, ("Padaria", 12, "2026-09-20")), hoje=HOJE)], ["2026-09-08", "2026-09-20"])


class TestBeneficios1103(unittest.TestCase):
    """1.103.0: cadastrar, mudar e apagar um benefício pela IA («adiciona esse saldo de 27 reais da loja nos benefícios»),
    com as regras do salvarBeneficio da tela."""

    def setUp(self):
        self.d = dados()
        self.d["beneficios"] = []

    def test_novo_saldo(self):
        t, mudou = chamar("novo_beneficio", {"nome": "  Crédito na  Loja Azul ", "tipo": "saldo", "total": 27, "descricao": " Crédito para  gastar na loja. "}, self.d)
        self.assertEqual((t, mudou), ("Benefício cadastrado em Mais › Benefícios: Crédito na Loja Azul: R$ 27,00. O que é: Crédito para gastar na loja.", True))
        b = self.d["beneficios"][0]
        self.assertTrue(b["id"].startswith("bn-"))
        self.assertEqual({k: v for k, v in b.items() if k != "id"}, {"nome": "Crédito na Loja Azul", "origem": "", "tipo": "saldo", "renova": "nunca",
                                                                      "desde": HOJE.isoformat(), "usos": [], "total": 27.0, "moeda": "BRL",
                                                                      "descricao": "Crédito para gastar na loja."})
        self.assertIn("Crédito na Loja Azul", chamar("beneficios", {}, self.d)[0], "aparece no que a IA lê")
        self.assertIn("Restam R$ 20,00", chamar("usar_beneficio", {"beneficio": "Crédito na Loja Azul", "quantidade": 7}, self.d)[0])

    def test_1_139_cartoes_da_conta(self):
        """1.139.0: o benefício que vem de um cartão da conta (a sala VIP do crédito), como o Quais cartões da tela."""
        t = chamar("novo_beneficio", {"nome": "Sala VIP", "tipo": "contagem", "total": 4, "origem": "Banco Azul", "cartoes": ["credito"],
                                       "descricao": "Acesso às salas dos aeroportos."}, self.d)[0]
        self.assertIn("4 usos, no cartão de crédito", t)
        b = self.d["beneficios"][0]
        self.assertEqual((b["origem"], b["cartoes"]), ("conta:cc", ["credito"]))
        chamar("editar_beneficio", {"beneficio": "Sala VIP", "cartoes": ["credito", "debito"]}, self.d)
        self.assertEqual(b["cartoes"], ["debito", "credito"])
        chamar("editar_beneficio", {"beneficio": "Sala VIP", "cartoes": []}, self.d)
        self.assertNotIn("cartoes", b, "vazio: nenhum")
        with self.assertRaises(F.ErroFerramenta):
            chamar("novo_beneficio", {"nome": "Frete", "tipo": "vantagem", "cartoes": ["credito"], "descricao": "Frete grátis."}, self.d)
        with self.assertRaises(F.ErroFerramenta):
            chamar("editar_beneficio", {"beneficio": "Sala VIP", "cartoes": ["pix"]}, self.d)
        self.d["bancos"][0]["contas"][0]["cartao"] = False
        with self.assertRaises(F.ErroFerramenta):
            chamar("editar_beneficio", {"beneficio": "Sala VIP", "cartoes": ["credito"]}, self.d)

    def test_contagem_vantagem_e_origem(self):
        t = chamar("novo_beneficio", {"nome": "Sala VIP", "tipo": "contagem", "total": 6, "renova": "ano", "validade": "31/12/2027", "origem": "Banco Azul",
                                       "observacao": "Com 1 acompanhante", "descricao": "Acesso às salas dos aeroportos."}, self.d)[0]
        self.assertEqual(t, "Benefício cadastrado em Mais › Benefícios: Sala VIP: 6 usos, renova todo ano, vale até 31/12/2027. O que é: Acesso às salas dos aeroportos.")
        b = self.d["beneficios"][0]
        self.assertEqual((b["total"], b["renova"], b["validade"], b["obs"], b["descricao"], "moeda" in b), (6.0, "ano", "2027-12-31", "Com 1 acompanhante", "Acesso às salas dos aeroportos.", False))
        self.assertTrue(b["origem"] == "" or b["origem"].startswith("conta:"))
        t = chamar("novo_beneficio", {"nome": "Seguro viagem", "tipo": "vantagem", "total": 5, "renova": "mes", "descricao": "Seguro nas viagens.",
                                       "site": "https://azul.exemplo.com/seguro"}, self.d)[0]
        self.assertEqual(t, "Benefício cadastrado em Mais › Benefícios: Seguro viagem: vantagem. O que é: Seguro nas viagens.")
        self.assertEqual(self.d["beneficios"][1]["url"], "https://azul.exemplo.com/seguro", "o site, como o do formulário")
        self.assertEqual(("total" in self.d["beneficios"][1], self.d["beneficios"][1]["renova"]), (False, "nunca"))
        t = chamar("novo_beneficio", {"nome": "Crédito em dólar", "tipo": "saldo", "total": 100, "moeda": "USD", "renova": "mes", "origem": "fixo:r-1", "descricao": "Créditos"}, self.d)[0]
        self.assertIn("US$ 100,00, renova todo mês", t)
        self.assertEqual(self.d["beneficios"][2]["origem"], "fixo:r-1")
        self.assertEqual(F._origem_beneficio(self.d, "não existe"), "")

    def test_erros(self):
        base = {"nome": "Vale", "tipo": "saldo", "total": 10, "descricao": "Vale da loja"}
        for args, parte in ((dict(base, nome=" "), "Falta o nome"), (dict(base, tipo="cupom"), "tipo: saldo"), ({"nome": "Vale", "tipo": "saldo", "descricao": "x"}, "Falta o total: o valor"),
                            ({"nome": "Vale", "tipo": "contagem", "descricao": "x"}, "quantos usos"), (dict(base, moeda="EUR"), "moeda"), (dict(base, renova="semana"), "renova"),
                            (dict(base, validade="31/02/2027"), "inválida"), (dict(base, total=0), "inválido"),
                            # 1.135.1 (o dono: "se você tem o contexto, porque não deixar escrito no benefício o que é?")
                            ({"nome": "Vale", "tipo": "saldo", "total": 10}, "Falta a descricao"), (dict(base, descricao="  "), "Falta a descricao"),
                            (dict(base, site="vale.exemplo.com"), "site: o endereço")):
            with self.assertRaises(F.ErroFerramenta) as cm:
                chamar("novo_beneficio", args, self.d)
            self.assertIn(parte, str(cm.exception), args)
        self.assertEqual(self.d["beneficios"], [])
        chamar("novo_beneficio", base, self.d)
        with self.assertRaisesRegex(F.ErroFerramenta, "Já há um benefício «vale»"):
            chamar("novo_beneficio", dict(base, nome="vale"), self.d)
        self.d["beneficios"] = [{"id": f"bn-{i}", "nome": f"B{i}", "tipo": "vantagem"} for i in range(200)]
        with self.assertRaisesRegex(F.ErroFerramenta, "Já há 200"):
            chamar("novo_beneficio", dict(base, nome="Mais um"), self.d)

    def test_editar_e_apagar(self):
        chamar("novo_beneficio", {"nome": "Vale", "tipo": "saldo", "total": 10, "validade": "2027-01-10", "observacao": "x", "descricao": "Vale"}, self.d)
        t, mudou = chamar("editar_beneficio", {"beneficio": "Vale", "nome": "Vale presente", "total": 50, "moeda": "USD", "renova": "ano", "validade": "", "observacao": "",
                                               "descricao": ""}, self.d)
        self.assertEqual((t, mudou), ("Benefício mudado: Vale presente: US$ 50,00, renova todo ano.", True))
        b = self.d["beneficios"][0]
        self.assertEqual(("validade" in b, "obs" in b, "descricao" in b, b["total"]), (False, False, False, 50.0))
        # 1.135.1: o O que é e o site também pela IA (antes, só pela tela)
        t = chamar("editar_beneficio", {"beneficio": "Vale presente", "descricao": "Vale para gastar na loja.", "site": "https://loja.exemplo.com"}, self.d)[0]
        self.assertEqual(t, "Benefício mudado: Vale presente: US$ 50,00, renova todo ano. O que é: Vale para gastar na loja.")
        self.assertEqual((b["descricao"], b["url"]), ("Vale para gastar na loja.", "https://loja.exemplo.com"))
        chamar("editar_beneficio", {"beneficio": "Vale presente", "site": ""}, self.d)
        self.assertNotIn("url", b)
        f = next(x for x in F.lista() if x["nome"] == "novo_beneficio")
        self.assertEqual(f["entrada"]["required"], ["nome", "tipo", "descricao"], "a IA escreve o que é")
        for args, parte in (({"beneficio": "Vale presente"}, "Nada a mudar"), ({"beneficio": "Vale presente", "nome": ""}, "não pode ficar vazio"), ({"beneficio": "Outro", "total": 1}, "não encontrado")):
            with self.assertRaises(F.ErroFerramenta) as cm:
                chamar("editar_beneficio", args, self.d)
            self.assertIn(parte, str(cm.exception))
        self.d["beneficios"].append({"id": "bn-m", "tipo": "milhas", "nome": "Milhas Azul", "saldo": 10})
        with self.assertRaisesRegex(F.ErroFerramenta, "programa de milhas"):
            chamar("editar_beneficio", {"beneficio": "Milhas Azul", "total": 5}, self.d)
        self.assertEqual(chamar("editar_beneficio", {"beneficio": "Vale presente", "apagar": True}, self.d)[0], "Benefício apagado: Vale presente.")
        self.assertEqual([x["id"] for x in self.d["beneficios"]], ["bn-m"])
        f = next(x for x in F.lista() if x["nome"] == "editar_beneficio")
        self.assertTrue(f["grava"] and f["apaga"])


class TestArquivoLido(unittest.TestCase):
    """1.103.0: o texto do que a IA daqui leu de uma foto ou PDF (a ferramenta ler_arquivo, que fica com o server.py)."""

    def test_so_pelo_servidor(self):
        with self.assertRaises(LookupError):
            chamar("ler_arquivo", {}, dados())
        f = next(x for x in F.lista() if x["nome"] == "ler_arquivo")
        self.assertEqual((f["grava"], f["anexo"]), (False, ["image/jpeg", "image/png", "application/pdf"]))

    def test_beneficios(self):
        t = F.texto_arquivo_lido("beneficios", {"beneficios": [{"nome": "Crédito na Loja Azul", "tipo": "saldo", "total": 27, "moeda": "BRL", "renova": "nunca",
                                                                  "descricao": "Crédito para gastar na loja", "url": "https://loja.exemplo.com", "origem": "conta:k1", "de": "Banco Azul · Ana"},
                                                                 {"nome": "Créditos de uso", "tipo": "saldo", "total": 100, "moeda": "USD", "renova": "mes"},
                                                                 {"nome": "Sala VIP", "tipo": "contagem", "total": 6, "renova": "ano"}, {"nome": "Seguro viagem", "tipo": "vantagem"}]})
        self.assertEqual(t.split("\n"), ["Benefícios lidos do arquivo (nada foi cadastrado; para cadastrar, gerencia_novo_beneficio, um para cada, com o que é em descricao e, quando houver, a origem):",
                                         "- Crédito na Loja Azul: R$ 27,00 [tipo saldo]; o que é: Crédito para gastar na loja; site: https://loja.exemplo.com; origem: conta:k1 (Banco Azul · Ana)", "- Créditos de uso: US$ 100,00, renova todo mês [tipo saldo]",
                                         "- Sala VIP: 6 (contagem), renova todo ano [tipo contagem]", "- Seguro viagem: vantagem [tipo vantagem]"])
        self.assertEqual(F.texto_arquivo_lido("beneficios", {}), "A IA não achou benefícios no arquivo.")

    def test_lancamentos(self):
        lanc = [{"descricao": "Padaria", "valor": 25, "tipo": "despesa", "data": "2026-11-10"}, {"descricao": "", "valor": 100, "tipo": "receita"},
                {"descricao": "Sofá", "valor": 300, "tipo": "despesa", "parcela_atual": 2, "parcelas_total": 10}]
        t = F.texto_arquivo_lido("lancamentos", {"lancamentos": lanc, "investimentos": [{"nome": "CDB Azul", "aporte": 500}]})
        self.assertEqual(t.split("\n"), ["Lido do arquivo (nada foi lançado; para lançar, gerencia_lancar):", "- Padaria: R$ 25,00 (gasto, 10/11/2026)",
                                         "- Sem descrição: R$ 100,00 (recebimento)", "- Sofá: R$ 300,00 (gasto, parcela 2/10)", "- investimento CDB Azul: R$ 500,00"])
        self.assertIn("- e mais 5", F.texto_arquivo_lido("lancamentos", {"lancamentos": lanc[:1] * 25}))
        self.assertIn("leia de novo com o_que beneficios", F.texto_arquivo_lido("lancamentos", {}))


class TestNovas196(unittest.TestCase):
    """1.96.0: a projeção dos investimentos e mudar categoria e banco (o que a tela faz em Mais › Invest, Caixa e Bancos)."""

    def setUp(self):
        self.d = dados()

    def test_projecao(self):
        t, mudou = chamar("projecao", {}, self.d)
        self.assertFalse(mudou)
        self.assertEqual(t.split("\n"), ["Hoje: R$ 10.000,00. Em 12 meses (1 ano), sem aportes: R$ 11.065,00 (+R$ 1.065,00), antes do IR, com a taxa de hoje de cada um.",
                                         "- CDB Azul: R$ 10.000,00 → R$ 11.065,00 (100% do CDI)"])
        t = chamar("projecao", {"meses": 24, "aporte_mensal": 500}, self.d)[0].split("\n")
        self.assertTrue(t[0].startswith("Hoje: R$ 10.000,00. Em 24 meses (2 anos), sem aportes: R$ 12.243,42"))
        self.assertEqual(t[1], "Com R$ 500,00 por mês: R$ 25.488,09 (R$ 12.000,00 de aportes e R$ 1.244,67 do que eles rendem, pela taxa média de 10,7% ao ano).")
        self.assertIn("Em 1 mês, sem", chamar("projecao", {"meses": 1}, self.d)[0])
        self.assertEqual(chamar("projecao", {}, {"investimentos": []})[0], "Nenhum investimento seu cadastrado para projetar.")
        self.assertIn("Com R$ 100,00 por mês", chamar("projecao", {"aporte_mensal": 100}, {"investimentos": []})[0])
        with self.assertRaisesRegex(F.ErroFerramenta, "de 1 a 480"):
            chamar("projecao", {"meses": 999}, self.d)

    def test_editar_categoria(self):
        self.assertEqual(chamar("editar_categoria", {"categoria": "Casa", "nome": "Lar", "cor": "verde"}, self.d), ("Categoria mudada (Lar): Casa → Lar, cor Verde.", True))
        c = next(x for x in self.d["categorias"] if x["id"] == "c-casa")
        self.assertEqual((c["nome"], c["cor"]), ("Lar", "#8BD45F"))
        for args, erro in (({"categoria": "Nada"}, "não encontrada"), ({"categoria": "c-casa"}, "Diga o que muda"), ({"categoria": "c-casa", "nome": " "}, "vazio"),
                           ({"categoria": "c-casa", "cor": "bege"}, "cor: Vermelho"), ({"categoria": "c-casa", "nome": "Mercado"}, "Já existe")):
            with self.assertRaisesRegex(F.ErroFerramenta, erro):
                chamar("editar_categoria", args, self.d)
        self.d["categorias"].append({"id": "c-lar2", "nome": "Lar", "tipo": "receita"})
        with self.assertRaisesRegex(F.ErroFerramenta, "diga o tipo"):
            chamar("editar_categoria", {"categoria": "lar", "cor": "Azul"}, self.d)
        self.assertEqual(chamar("editar_categoria", {"categoria": "lar", "tipo": "receita", "apagar": True}, self.d)[0], "Categoria apagada: Lar.")
        self.assertEqual(chamar("editar_categoria", {"categoria": "c-casa", "apagar": True}, self.d)[0], "Categoria apagada: Lar. 2 lançamentos ficaram sem categoria.")
        self.assertEqual(next(x for x in self.d["lancamentos"] if x["id"] == "l-luz")["categoria"], "")
        self.assertTrue(next(f for f in F.lista() if f["nome"] == "editar_categoria")["apaga"])

    def test_1_201_o_limite_por_mes(self):
        limite = lambda i: next(x for x in self.d["categorias"] if x["id"] == i).get("limite")  # noqa: E731
        self.assertEqual(chamar("editar_categoria", {"categoria": "Casa", "limite": 800}, self.d), ("Categoria mudada (Casa): limite de R$ 800,00 por mês.", True))
        self.assertEqual(limite("c-casa"), 800)
        t, _ = chamar("nova_categoria", {"nome": "Passeios", "tipo": "despesa", "limite": "1.250,50"}, self.d)
        self.assertTrue(t.startswith("Categoria criada: Passeios (gasto, limite de R$ 1.250,50 por mês). id: c-"), t)
        self.assertEqual(self.d["categorias"][-1]["limite"], 1250.5)
        cats = {c["nome"]: c.get("limite") for c in json_de("cadastros", {}, self.d)["categorias"]}
        self.assertEqual((cats["Casa"], cats["Passeios"], cats["Lazer"]), (800, 1250.5, None))
        self.assertEqual(chamar("editar_categoria", {"categoria": "Casa", "limite": 0}, self.d)[0], "Categoria mudada (Casa): sem limite.")
        self.assertIsNone(limite("c-casa"))
        for args, erro in (({"categoria": "Casa", "limite": -1}, "Limite inválido"), ({"categoria": "Casa", "limite": "muito"}, "Limite inválido"),
                           ({"categoria": "c-salario", "limite": 10}, "só para as categorias de gasto")):
            with self.assertRaisesRegex(F.ErroFerramenta, erro):
                chamar("editar_categoria", args, self.d)
        n = len(self.d["categorias"])
        with self.assertRaisesRegex(F.ErroFerramenta, "só para as categorias de gasto"):
            chamar("nova_categoria", {"nome": "Bicos", "tipo": "receita", "limite": 10}, self.d)
        self.assertEqual(len(self.d["categorias"]), n, "com o erro, nada é criado")

    def test_1_157_o_salario_e_fixo(self):
        # 1.157.0 (o dono: "não posso eliminar ou alterar o nome da salário"): só a cor muda
        self.d["categorias"] = [c for c in self.d["categorias"] if c["id"] != "c-sal"]  # o Salário de antes, repetido no exemplo
        for args in ({"categoria": "c-salario", "nome": "Ordenado"}, {"categoria": "Salário", "tipo": "receita", "apagar": True}):
            with self.assertRaisesRegex(F.ErroFerramenta, "categoria fixa: dá para mudar só a cor"):
                chamar("editar_categoria", args, self.d)
        self.assertEqual(chamar("editar_categoria", {"categoria": "c-salario", "nome": "Salário", "cor": "Verde"}, self.d)[1], True)
        c = next(x for x in self.d["categorias"] if x["id"] == "c-salario")
        self.assertEqual((c["nome"], c["cor"]), ("Salário", "#8BD45F"))

    def test_editar_banco(self):
        t = chamar("editar_banco", {"banco": "banco azul", "nome": "Banco Anil", "cor": "Rosa", "obs": "o de sempre", "fecha_dia": 8, "vence_dia": 15, "limite": 3000}, self.d)[0]
        self.assertEqual(t, "Banco Anil: nome Banco Anil, cor Rosa, observação, fecha dia 8, vence dia 15, limite R$ 3.000,00.")
        b = self.d["bancos"][0]
        self.assertEqual((b["cor"], b["contas"][0]["fechamento"], b["contas"][0]["vencimento"], b["contas"][0]["limite"]), ("#FF77A9", 8, 15, 3000.0))
        self.assertEqual(chamar("editar_banco", {"banco": "b1", "conta": "Ana", "pessoa": "Beto", "cartao_de_credito": False}, self.d)[0], "Banco Anil: a conta é de Beto, sem cartão de crédito.")
        b["contas"].append({"id": "k2", "pessoa": "Ana", "cartao": False})
        self.assertEqual(chamar("editar_banco", {"banco": "b1", "conta": "k2", "pessoa": ""}, self.d)[0], "Banco Anil: a conta fica sem pessoa.")
        self.d["bancos"].append({"id": "b2", "nome": "Banco Verde", "contas": []})
        for args, erro in (({"banco": "Nada"}, "não encontrado"), ({"banco": "b1"}, "Diga o que muda"), ({"banco": "b1", "nome": ""}, "vazio"),
                           ({"banco": "b1", "nome": "Banco Verde"}, "Já existe"), ({"banco": "b1", "limite": 10}, "Diga a conta de Banco Anil"),
                           ({"banco": "b1", "conta": "k2"}, "o que muda na conta"), ({"banco": "b1", "conta": "k2", "pessoa": "Beto"}, "já tem a conta de Beto"),
                           ({"banco": "b1", "conta": "k2", "limite": 10}, "não tem cartão")):
            with self.assertRaisesRegex(F.ErroFerramenta, erro):
                chamar("editar_banco", args, self.d)


class TestAgora1106(unittest.TestCase):
    """1.106.0 (o dono, no CorrerIA: "colocar algumas coisas do tipo agora com os dados da tela cheia, para que o correria vire
    uma centralzinha de infos"): o agora, as contas e os avisos do Início em linhas curtas."""

    def test_as_contas_e_os_avisos(self):
        d = dados()
        d["lancamentos"] += [{"id": "h1", "tipo": "despesa", "descricao": "Gás", "valor": 90, "data": "2026-11-15", "pago": False},
                             {"id": "h2", "tipo": "despesa", "descricao": "Condomínio", "valor": 700, "data": "2026-11-16", "pago": False},
                             {"id": "h3", "tipo": "despesa", "descricao": "Seguro", "valor": 80, "data": "2026-11-18", "pago": False},
                             {"id": "h4", "tipo": "despesa", "descricao": "Paga", "valor": 10, "data": "2026-11-15", "pago": True}]
        avisos = [{"tipo": "email", "titulo": "Fatura Banco Azul", "texto": "Por e-mail · 3 lançamentos"}, {"tipo": "venceu", "titulo": "Um investimento venceu", "texto": "CDB"},
                  {"tipo": "valores", "titulo": "Atualize os valores"}, {"tipo": "x"}]
        r = json.loads(F.texto_agora(d, HOJE, avisos))
        self.assertEqual([(l["texto"], l.get("tom")) for l in r["linhas"]], [
            ("Internet", "atrasado"), ("Atrasada", "atrasado"), ("Internet", "atrasado"), ("Um investimento venceu", "atrasado"),
            ("Gás", "hoje"), ("Fatura Banco Azul", "hoje"), ("Atualize os valores", None), ("Condomínio", None), ("Seguro", None)])
        self.assertEqual(r["linhas"][0]["detalhe"], "atrasada · R$ 120,00 · venceu 25/09")
        self.assertEqual((r["linhas"][4]["detalhe"], r["linhas"][7]["detalhe"]), ("vence hoje · R$ 90,00", "vence amanhã · R$ 700,00"))
        self.assertEqual(r["total"], 9)
        d["lancamentos"] += [{"id": f"m{k}", "tipo": "despesa", "descricao": f"Parcela {k}", "valor": 10, "data": "2026-11-15", "pago": False} for k in range(40)]
        muitas = json.loads(F.texto_agora(d, HOJE, avisos))
        self.assertEqual((len(muitas["linhas"]), muitas["total"]), (40, 49), "1.202.4: eram 8, e um quadro do CorrerIA dizia que não havia nada")
        self.assertEqual([l["tipo"] for l in r["linhas"]], ["conta", "conta", "conta", "oportunidade", "conta", "fatura", "oportunidade", "conta", "conta"],
                         "1.106.1: o que é cada linha, para o ícone no CorrerIA")
        self.assertEqual(next(l for l in json.loads(F.texto_agora(d, HOJE, [{"tipo": "erro", "titulo": "Algo falhou"}]))["linhas"] if l["texto"] == "Algo falhou")["tipo"], "aviso")
        self.assertEqual(json.loads(F.texto_agora(dados(), HOJE))["total"], 3, "sem os avisos")
        with self.assertRaises(LookupError):
            chamar("agora", {}, dados())
        self.assertFalse(next(f for f in F.lista() if f["nome"] == "agora")["grava"])

    def test_1_201_a_categoria_perto_do_limite(self):
        """Só informa: vai no fim, sem o tom, e só a partir de 90%."""
        d = dict(dados(), recorrencias=[], lancamentos=[
            {"id": "a", "tipo": "despesa", "descricao": "Feira", "valor": 852, "data": "2026-11-10", "categoria": "c-mercado", "pago": True},
            {"id": "b", "tipo": "despesa", "descricao": "Cinema", "valor": 95, "data": "2026-11-11", "categoria": "c-lazer", "pago": True},
            {"id": "c", "tipo": "despesa", "descricao": "Luz", "valor": 50, "data": "2026-11-16", "categoria": "c-casa", "pago": False}])
        for c in d["categorias"]:
            if c["id"] in ("c-mercado", "c-lazer", "c-casa"):
                c["limite"] = {"c-mercado": 800, "c-lazer": 100, "c-casa": 500}[c["id"]]
        self.assertEqual(json.loads(F.texto_agora(d, HOJE))["linhas"], [
            {"texto": "Luz", "detalhe": "vence amanhã · R$ 50,00", "tipo": "conta"},
            {"texto": "Mercado passou do limite", "detalhe": "R$ 852 de R$ 800 neste mês", "tipo": "aviso"},
            {"texto": "Lazer perto do limite", "detalhe": "R$ 95 de R$ 100 neste mês", "tipo": "aviso"}])



class TestFimDeSemana1152(unittest.TestCase):
    """1.152.0 (o dono: "precisamos de opção para indicar que se a data cai em final de semana ele deve jogar para a
    próxima segunda"): o fim_de_semana no novo_fixo e no editar_fixo. 10/01/2027 é um domingo."""

    def test_novo_fixo_e_editar(self):
        d = dados()
        t, _ = chamar("novo_fixo", {"tipo": "despesa", "descricao": "Aluguel", "valor": 3000, "data": "2026-12-10", "fim_de_semana": "segunda"}, d)
        r = d["recorrencias"][-1]
        self.assertEqual(r["fds"], "seg")
        self.assertIn("todo dia 10 (no fim de semana ou feriado, no dia útil seguinte)", t)
        jan = next(c for c in json_de("contas_a_pagar", {"de": "2027-01-01", "ate": "2027-01-31"}, d)["contas"] if c["id"] == f"v:{r['id']}:2027-01")
        self.assertEqual(jan["vencimento"], "2027-01-11")
        fixo = next(x for x in json_de("cadastros", {}, d)["fixos"] if x["id"] == r["id"])
        self.assertEqual(fixo["fim_de_semana"], "seguinte")
        # um mês já lançado (a pagar) vai junto para a sexta
        d["lancamentos"].append({"id": "m-jan", "tipo": "despesa", "descricao": "Aluguel", "valor": 3000, "data": "2027-01-11", "pago": False,
                                 "recorrencia": r["id"], "competencia": "2027-01"})
        t, mudou = chamar("editar_fixo", {"id": r["id"], "fim_de_semana": "anterior"}, d)
        self.assertTrue(mudou)
        self.assertEqual(r["fds"], "sex")
        self.assertIn("(no fim de semana ou feriado, no dia útil anterior)", t)
        self.assertEqual(next(x for x in d["lancamentos"] if x["id"] == "m-jan")["data"], "2027-01-08")
        chamar("editar_fixo", {"id": r["id"], "fim_de_semana": "mantem"}, d)
        self.assertNotIn("fds", r)
        self.assertEqual(next(x for x in d["lancamentos"] if x["id"] == "m-jan")["data"], "2027-01-10")
        self.assertNotIn("fim_de_semana", next(x for x in json_de("cadastros", {}, d)["fixos"] if x["id"] == r["id"]))
        chamar("novo_fixo", {"tipo": "despesa", "descricao": "Condomínio", "valor": 900, "data": "2026-12-05", "fim_de_semana": "mantem"}, d)
        self.assertNotIn("fds", d["recorrencias"][-1])
        for nome, a in (("novo_fixo", {"tipo": "despesa", "descricao": "X", "valor": 1, "data": "2026-12-05", "fim_de_semana": "domingo"}),
                        ("editar_fixo", {"id": r["id"], "fim_de_semana": "talvez"})):
            with self.assertRaisesRegex(F.ErroFerramenta, "mantem, seguinte .* ou anterior"):
                chamar(nome, a, d)

    def test_o_fixo_que_vai_para_o_mes_vizinho(self):
        """1.202.6: o dia 31 num sábado cai na segunda do mês seguinte, e o dia 1º num feriado, no mês anterior: o lancamentos deixava
        os dois fora, e o total dele não batia com o do gastos_mes."""
        d = dict(dados_base(), lancamentos=[], recorrencias=[
            {"id": "r1", "tipo": "despesa", "descricao": "Aluguel", "valor": 1000, "dia": 31, "inicio": "2026-10", "fds": "seg"},
            {"id": "r2", "tipo": "despesa", "descricao": "Internet", "valor": 100, "dia": 1, "inicio": "2026-10", "fds": "sex"}])
        vistos = []
        for n in range(11):
            ym = calc._ym_mais("2026-10", n)
            a, m = int(ym[:4]), int(ym[5:])
            r = json_de("lancamentos", {"de": f"{ym}-01", "ate": calc._data_mes(a, m, 31).isoformat()}, d)
            self.assertEqual(r["saidas"], json_de("gastos_mes", {"mes": ym}, d)["total"], ym)
            vistos += [(x["id"], x["data"]) for x in r["lancamentos"]]
            if ym == "2026-11":
                self.assertEqual([(x["descricao"], x["data"]) for x in r["lancamentos"]], [("Aluguel", "2026-11-30"), ("Aluguel", "2026-11-03")])
        self.assertEqual(len(vistos), len({i for i, _dt in vistos}), "nenhum sai em dois meses")
        inteiro = json_de("lancamentos", {"de": "2026-10-01", "ate": "2027-08-31"}, d)["lancamentos"]
        self.assertEqual(sorted((x["id"], x["data"]) for x in inteiro), sorted(vistos), "o período todo é a soma dos meses, sem repetir")
        # o mês já lançado no lugar do previsto: uma vez só, na data dele
        d["lancamentos"].append({"id": "m-out", "tipo": "despesa", "descricao": "Aluguel", "valor": 1000, "data": "2026-11-03", "recorrencia": "r1", "competencia": "2026-10"})
        r = json_de("lancamentos", {"de": "2026-11-01", "ate": "2026-11-30"}, d)
        self.assertEqual(([x["id"] for x in r["lancamentos"]], r["saidas"]), (["v:r1:2026-11", "m-out"], json_de("gastos_mes", {"mes": "2026-11"}, d)["total"]))

    def test_o_fixo_do_mes_vizinho_em_todas_as_contas_do_mes(self):
        """1.202.6: Comparar meses, O que mais subiu, o fora do padrão, os números do mês do CorrerIA, as assinaturas e os 12 meses da
        Conversa contam o fixo no mês da data dele: em novembro, o aluguel de 31/10 (sábado) cai no dia 3 e o de novembro, no dia 30."""
        d = dict(dados_base(), lancamentos=[], recorrencias=[
            {"id": "r1", "tipo": "despesa", "descricao": "Aluguel", "valor": 1000, "dia": 31, "inicio": "2026-10", "fds": "seg"},
            {"id": "r2", "tipo": "despesa", "descricao": "Internet", "valor": 100, "dia": 1, "inicio": "2026-10", "fds": "sex"}])
        for n in range(11):
            ym = calc._ym_mais("2026-10", n)
            total = json_de("gastos_mes", {"mes": ym}, d)["total"]
            self.assertEqual(sum(calc.gastos_categorias(d, ym).values()), total, ym)
            self.assertEqual(sum(v for _k, _desc, v, _dt, _fixo in F._despesas_do_mes(d, ym, 31)), total, ym)
            self.assertEqual(graficos.gastos_indicadores(d, ym)["gasto_total"], total, ym)
        self.assertEqual(sum(calc.gastos_categorias(d, "2026-11").values()), 2000)
        self.assertEqual(sum(calc.gastos_categorias(d, "2026-11", 10).values()), 1000)

    def test_o_feriado_1165(self):
        """1.165.0 (o dono: «a conta que vence num feriado vai para o próximo dia útil, junto com a regra do fim de
        semana»): 21/04/2027 (Tiradentes) é uma quarta; segunda e sexta, as palavras de antes, ainda valem."""
        d = dados()
        chamar("novo_fixo", {"tipo": "despesa", "descricao": "Aluguel", "valor": 3000, "data": "2026-12-21", "fim_de_semana": "seguinte"}, d)
        r = d["recorrencias"][-1]
        abr = next(c for c in json_de("contas_a_pagar", {"de": "2027-04-01", "ate": "2027-04-30"}, d)["contas"] if c["id"] == f"v:{r['id']}:2027-04")
        self.assertEqual(abr["vencimento"], "2027-04-22")
        chamar("editar_fixo", {"id": r["id"], "fim_de_semana": "sexta"}, d)
        self.assertEqual(r["fds"], "sex")
        for f in F.FERRAMENTAS:
            if f["nome"] in ("novo_fixo", "editar_fixo"):
                self.assertIn("feriado", f["entrada"]["properties"]["fim_de_semana"]["description"])
        self.assertIn("feriado", F.POR_NOME["cadastros"]["descricao"])
