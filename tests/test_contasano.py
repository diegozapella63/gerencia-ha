"""1.207.0 (GE-S01, o dono: "e depois todas do gerencia"): quanto guardar por mês para as contas do ano (contasano.py) e as
ferramentas do CorrerIA. Contas e números inventados."""
import json
import unittest
from datetime import date

from tests.base import importar_servidor
S = importar_servidor()
import contasano as C  # noqa: E402
import ferramentas as F  # noqa: E402

HOJE = date(2026, 11, 2)


def fixo(id, desc, valor, dia, inicio, cada=12, **mais):
    return dict({"id": id, "tipo": "despesa", "descricao": desc, "valor": valor, "dia": dia, "inicio": inicio, "fim": None, "categoria": "", "conta": "",
                 "cartao": False}, **({"freq": "anual"} if cada == 12 else {"freq": "meses", "cada": cada} if cada > 1 else {}), **mais)


IPVA, IPTU = fixo("r-ipva", "IPVA", 1800, 20, "2026-01"), fixo("r-iptu", "IPTU", 960, 10, "2026-02")
SEGURO, CLUBE = fixo("r-seg", "Seguro do carro", 1200, 25, "2025-11"), fixo("r-clube", "Taxa do clube", 300, 15, "2026-10", 3)
DECIMO = fixo("r-13", "13º salário", 3000, 20, "2026-12", tipo="receita", descontos=[{"id": "x", "descricao": "INSS", "modo": "pct", "valor": 10, "base": ""}])
COFRE = {"id": "i-cofre", "nome": "Poupança da casa", "tipo": "outro", "valor": 1500, "indexador": "nenhum", "data_valor": "2026-11-02"}


def casa(*fixos, lancs=(), invs=(COFRE,), **ajustes):
    d = S.vazio()
    d.update(lancamentos=list(lancs), recorrencias=[dict(x) for x in fixos], investimentos=[dict(x) for x in invs])
    d["ajustes"].update(ajustes)
    return d


def pago(fx, comp, **mais):
    return dict({"id": "l-" + fx["id"], "tipo": fx["tipo"], "descricao": fx["descricao"], "valor": fx["valor"], "data": f"{comp}-10", "pago": True,
                 "recorrencia": fx["id"], "competencia": comp}, **mais)


class Contas(unittest.TestCase):
    def test_so_o_que_nao_vence_todo_mes(self):
        self.assertIsNone(C.resumo(casa(), HOJE))
        fora = [fixo("r-net", "Internet", 100, 5, "2026-01", 1), fixo("r-ap", "Aporte", 500, 5, "2026-01", aporte=True), fixo("r-v", "Plano", 90, 5, "2026-01", vinculo="r-sal"),
                fixo("r-fim", "Curso", 700, 5, "2025-03", fim="2026-03"), fixo("r-zero", "Taxa", 0, 5, "2026-03"), fixo("r-sem", "Sem mês", 10, 5, None)]
        self.assertIsNone(C.resumo(casa(*fora), HOJE))
        self.assertIsNone(C.resumo(casa(DECIMO, ano_conta=["r-13"]), HOJE), "só com o que entra não há conta")

    def test_quanto_por_mes_e_a_ordem(self):
        r = C.resumo(casa(IPVA, IPTU, SEGURO, CLUBE), HOJE)
        self.assertEqual((r["mes"], r["ano"], r["entra"], r["inv"], r["falta_mes"]), (430, 5160, 0, None, 430))
        self.assertEqual([(x["descricao"], x["data"], x["id"]) for x in r["itens"]],
                         [("Seguro do carro", "2026-11-25", "v:r-seg:2026-11"), ("Taxa do clube", "2027-01-15", "v:r-clube:2027-01"),
                          ("IPVA", "2027-01-20", "v:r-ipva:2027-01"), ("IPTU", "2027-02-10", "v:r-iptu:2027-02")])
        self.assertNotIn("falta", r["itens"][0], "sem onde guardar, não há o que comparar")

    def test_o_guardado_cobre_na_ordem_das_datas(self):
        r = C.resumo(casa(IPVA, IPTU, SEGURO, CLUBE, ano_inv="i-cofre"), HOJE)
        self.assertEqual((r["guardado"], r["guarda"], [x["falta"] for x in r["itens"]]), (1500, 0, [0, 0, 1800, 960]))

    def test_o_13_ajuda_pelo_que_cai_na_conta(self):
        r = C.resumo(casa(IPVA, IPTU, SEGURO, CLUBE, DECIMO, ano_inv="i-cofre", ano_conta=["r-13", "r-sumiu"]), HOJE)
        self.assertEqual((r["mes"], r["entra"]), (205, 2700), "o líquido: 3.000 menos os 10%")
        self.assertEqual([(x["descricao"], x.get("falta")) for x in r["itens"]],
                         [("Seguro do carro", 0), ("13º salário", None), ("Taxa do clube", 0), ("IPVA", 0), ("IPTU", 60)])
        r = C.resumo(casa(IPVA, DECIMO, ano_conta=["r-13"]), HOJE)
        self.assertEqual((r["mes"], r["falta_mes"]), (0, 0), "a entrada cobre tudo")

    def test_o_que_ja_foi_pago_ou_pulado_vai_para_a_proxima(self):
        r = C.resumo(casa(SEGURO, lancs=[pago(SEGURO, "2026-11")]), HOJE)
        self.assertEqual(r["itens"][0]["data"], "2027-11-25")
        r = C.resumo(casa(SEGURO, lancs=[pago(SEGURO, "2026-11", pago=False, pulado=True)]), HOJE)
        self.assertEqual(r["itens"][0]["data"], "2027-11-25")
        r = C.resumo(casa(SEGURO, lancs=[pago(SEGURO, "2026-11", pago=False, valor=1350)]), HOJE)
        self.assertEqual([(x["id"], x["data"], x["valor"]) for x in r["itens"]], [("l-r-seg", "2026-11-10", 1350)], "o valor deste ano")

    def test_os_aportes_para_o_mesmo_lugar_contam(self):
        ap = fixo("r-ap", "Contas do ano", 100, 6, "2026-10", 1, aporte=True, investimento="i-cofre")
        r = C.resumo(casa(IPVA, ap, dict(ap, id="r-outro", investimento="i-x"), dict(ap, id="r-velho", fim="2026-10"), ano_inv="i-cofre"), HOJE)
        self.assertEqual((r["mes"], r["guarda"], r["falta_mes"]), (150, 100, 50))
        self.assertEqual(C.resumo(casa(IPVA, dict(ap, valor=149.5), ano_inv="i-cofre"), HOJE)["falta_mes"], 1, "em reais inteiros, para cima")

    def test_o_investimento_de_outra_pessoa_ou_apagado_nao_vale(self):
        for invs, qual in (((dict(COFRE, titular="terceiros"),), "i-cofre"), ((COFRE,), "i-sumiu")):
            self.assertIsNone(C.resumo(casa(IPVA, invs=invs, ano_inv=qual), HOJE)["inv"])

    def test_os_ajustes_que_chegam_estragados(self):
        aj = {"ano_inv": 3, "ano_conta": "x"}
        C.limpar_ajustes(aj)
        self.assertEqual(aj, {"ano_inv": "", "ano_conta": []})
        aj = {"ano_inv": "i" * 60, "ano_conta": ["a", "a", 4, "", "b" * 41] + [f"r{k}" for k in range(30)]}
        C.limpar_ajustes(aj)
        self.assertEqual((len(aj["ano_inv"]), aj["ano_conta"][:2], len(aj["ano_conta"])), (40, ["a", "r0"], C.ENTRADAS_MAX))
        self.assertEqual(S.normalizar({"ajustes": {"ano_conta": ["r-13"], "ano_inv": "i-cofre"}})["ajustes"]["ano_conta"], ["r-13"])


class Ferramentas(unittest.TestCase):
    def pede(self, nome, d, **a):
        return F.chamar(nome, a, d, HOJE)

    def test_ler(self):
        t, mudou = self.pede("contas_do_ano", casa(IPVA, SEGURO, DECIMO, ano_inv="i-cofre", ano_conta=["r-13"]))
        r = json.loads(t)
        self.assertFalse(mudou)
        self.assertEqual((r["guardar_por_mes"], r["contas_por_ano"], r["onde_guarda"]["guardado"]), (25, 3000, 1500))
        self.assertEqual([(x["descricao"], x["repete"], x.get("falta"), x.get("entra")) for x in r["proximas"]],
                         [("Seguro do carro", "todo ano", 0, None), ("13º salário", "todo ano", None, True), ("IPVA", "todo ano", 0, None)])
        self.assertEqual([(x["fixo"], x["conta"]) for x in r["entradas_que_podem_ajudar"]], [("r-13", True)])
        r = json.loads(self.pede("contas_do_ano", casa(IPVA))[0])
        self.assertEqual((r["onde_guarda"], "falta" in r["proximas"][0]), ("não escolhido", False))
        self.assertIn("Nenhuma conta", self.pede("contas_do_ano", casa())[0])

    def test_ajustar(self):
        d = casa(IPVA, DECIMO)
        t, mudou = self.pede("guardar_contas_do_ano", d, investimento="i-cofre")
        self.assertTrue(mudou)
        self.assertRegex(t, r"^Guardado\. Para as contas do ano, R\$.150,00 por mês\. Em Poupança da casa já há R\$.1\.500,00\.$")
        self.pede("guardar_contas_do_ano", d, entradas=["13º salário", "r-13"])
        self.assertEqual((d["ajustes"]["ano_inv"], d["ajustes"]["ano_conta"]), ("i-cofre", ["r-13"]))
        self.pede("guardar_contas_do_ano", d, investimento="nenhum", entradas=[])
        self.assertEqual((d["ajustes"]["ano_inv"], d["ajustes"]["ano_conta"]), ("", []))
        self.assertIn("Falta cadastrar", self.pede("guardar_contas_do_ano", casa(DECIMO), entradas=["r-13"])[0])

    def test_o_que_a_ferramenta_recusa(self):
        d = casa(IPVA, invs=(dict(COFRE, titular="terceiros"),))
        for a, msg in (({}, "Diga o investimento"), ({"investimento": "i-x"}, "não encontrado"), ({"investimento": "i-cofre"}, "é de outra pessoa"),
                       ({"entradas": ["r-ipva"]}, "IPVA não é um recebimento"), ({"entradas": ["r-x"]}, "Fixo não encontrado")):
            with self.assertRaises(F.ErroFerramenta) as e:
                self.pede("guardar_contas_do_ano", d, **a)
            self.assertIn(msg, str(e.exception))


if __name__ == "__main__":
    unittest.main()
