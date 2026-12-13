"""GerencIA 1.164.0 (o dono, com o print do Conferindo as páginas oficiais…: "Pq não mostra igual no pesquisas com ia, qual
app está verificando e o que falta para acabar?"): enquanto confere, as promoções, as oportunidades e as dicas dizem a da vez
e quantas faltam ({atual, feitos, total}); acabou, o progresso some. Casa inventada: nenhum dado do dono."""
import os
import tempfile
import unittest

from tests.base import casa_que_ja_usava, importar_servidor
from tests.test_avisos import Trocar

S = importar_servidor()
import promocoes as P  # noqa: E402


class TestPromocoes(unittest.TestCase):
    def setUp(self):
        casa_que_ja_usava(S.DATA_DIR)
        arq = os.path.join(tempfile.mkdtemp(), "promocoes.json")
        self.vistos = []

        def le(s, d, velho=None):
            self.vistos.append(dict(S._promos_prog))
            self.estado = S.promos_estado(S.ler(), disparar=False)
            return {"em": S.agora_iso(), "status": "ok", "planos": [], "promocoes": []}

        def parceiros(dentro, d, lidas, velho=None):
            self.vistos.append(dict(S._promos_prog))
            return {"em": S.agora_iso(), "status": "ok", "promocoes": []}
        Trocar(self, PROMOS_ARQ=arq, ler_pagina_promo=le, promo_parceiros=parceiros,
               promos_aparelhos=lambda d: ({"tv_lg": ["TV da sala"]}, True))

    def test_a_da_vez_e_quantas_faltam(self):
        dentro = P.servicos({"tv_lg": ["TV da sala"]})[0]
        S._promos_conferindo.set()
        S._conferir_promos(forcar=True)
        n = len(dentro) + 1
        self.assertEqual(self.vistos, [{"atual": s["nome"], "feitos": i, "total": n} for i, s in enumerate(dentro)]
                         + [{"atual": "Promoções de parceiros", "feitos": n - 1, "total": n}])
        self.assertEqual(self.estado["progresso"]["total"], n, "a tela vê o progresso enquanto confere")
        self.assertEqual(S._promos_prog, {}, "acabou: o progresso some")
        self.assertNotIn("progresso", S.promos_estado(S.ler(), disparar=False))


class TestOportunidades(unittest.TestCase):
    def setUp(self):
        casa_que_ja_usava(S.DATA_DIR)
        arq = os.path.join(tempfile.mkdtemp(), "oportunidades.json")
        self.vistos = []
        guarda = lambda: self.vistos.append(dict(S._oport_prog))  # noqa: E731

        def tesouro(c):
            guarda()
            return c

        def pagina(url, d):
            guarda()
            return {"em": S.agora_iso(), "status": "sem_ofertas", "ofertas": []}

        def busca(d, bancos, velho=None):
            guarda()
            return {"em": S.agora_iso(), "status": "ok", "bancos": bancos, "ofertas": []}
        Trocar(self, OPORT_ARQ=arq, atualizar_tesouro=tesouro, ler_pagina_ofertas=pagina, buscar_ofertas=busca)
        d = S.ler()
        d["ajustes"]["ia"] = True
        d["bancos"] = [{"id": "b1", "nome": "Banco Coral", "ofertas": "https://coral.exemplo.com/ofertas", "contas": []},
                       {"id": "b2", "nome": "Banco Sem Página", "contas": []}]
        S.salvar(d)

    def test_o_tesouro_cada_banco_e_a_busca(self):
        Trocar(self, ia_ligada=lambda d: True)
        S._oport_conferindo.set()
        S._conferir_oport(forcar=True)
        self.assertEqual([v["atual"] for v in self.vistos][:2], ["Tesouro Direto", "Banco Coral"])
        self.assertEqual([v["feitos"] for v in self.vistos][:2], [0, 1])
        self.assertTrue(all(v["total"] == 3 for v in self.vistos), self.vistos)
        if len(self.vistos) > 2:
            self.assertEqual(self.vistos[2], {"atual": "Busca na internet", "feitos": 2, "total": 3})
        self.assertEqual(S._oport_prog, {}, "acabou: o progresso some")


class TestDicas(unittest.TestCase):
    def setUp(self):
        casa_que_ja_usava(S.DATA_DIR)
        self.vistos = []

        def fonte(serv, d):
            self.vistos.append(dict(S._dicas_prog))
            self.estado = S.dicas_estado(S.ler(), disparar=False)
            return {"status": "ok", "planos": [], "conferido": S.agora_iso()}
        Trocar(self, DICAS_ARQ=os.path.join(tempfile.mkdtemp(), "dicas.json"), conferir_fonte=fonte,
               assinaturas_do_usuario=lambda d: [{"servico": k, "freq_anual": False, "valor": 20.0, "chave": k, "descricao": k.title()} for k in ("deezer", "spotify")])

    def test_cada_assinatura(self):
        S._conferindo.set()
        Trocar(self, avisar_dicas=lambda d, silencioso=False: 0)
        S._conferir(True)
        self.assertEqual([(v["feitos"], v["total"]) for v in self.vistos], [(0, 2), (1, 2)])
        self.assertEqual({v["atual"] for v in self.vistos}, {S.assinaturas.POR_ID["deezer"]["curto"], S.assinaturas.POR_ID["spotify"]["curto"]})
        self.assertEqual(self.estado["progresso"]["total"], 2, "a tela vê o progresso enquanto confere")
        self.assertEqual(S._dicas_prog, {})


if __name__ == "__main__":
    unittest.main()
