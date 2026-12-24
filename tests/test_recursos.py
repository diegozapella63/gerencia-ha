"""1.167.0 (o dono, na revisão das configurações de todos os apps: «Revisar se as configurações de cada app ativam e
desativam tudo relacionado a ela em todos os apps»; depois, «Sim, todos»): cada chave liga e desliga tudo o que é dela.
O recursos do correria.json, a lista das ferramentas que segue as chaves, as Oportunidades com chave própria (sem busca
nenhuma quando desligadas) e o sensor do uso da IA que some com a IA desligada. Dados inventados."""
import json
import os
import unittest
from unittest import mock

from tests.base import ServidorFalso, importar_servidor

S = importar_servidor()
import ferramentas as F  # noqa: E402


class Trocar:
    """Troca variáveis do server.py durante um teste e devolve as de antes no fim."""

    def __init__(self, caso, **mudar):
        self.antes = {k: getattr(S, k) for k in mudar}
        for k, v in mudar.items():
            setattr(S, k, v)
        caso.addCleanup(lambda: [setattr(S, k, v) for k, v in self.antes.items()])


class _Tudo200(dict):
    def get(self, k, padrao=None):
        return (200, {})


def casa(**aj):
    d = S.vazio()
    d["ajustes"].update(aj)
    return d


def gravar(caso, d):
    S.salvar(d, versao=False)
    caso.addCleanup(lambda: S.salvar(S.vazio(), versao=False))


class TestRecursos(unittest.TestCase):
    def test_cada_recurso_segue_a_sua_chave(self):
        r = S.recursos(casa())
        self.assertEqual(sorted(r), ["beneficios", "dicas", "email", "horas", "ia", "integracao", "oportunidades", "promocoes"])
        self.assertEqual({k for k, v in r.items() if not v}, {"horas", "email"}, "o e-mail e o Salário por hora começam desligados")
        self.assertEqual({k for k, v in S.recursos(casa(oportunidades=False)).items() if not v},
                         {"horas", "email", "oportunidades", "promocoes"}, "as promoções vão junto com as oportunidades")
        self.assertEqual({k for k, v in S.recursos(casa(ia=False)).items() if not v}, {"horas", "email", "ia", "promocoes"},
                         "as promoções precisam da IA para ler as páginas")
        r = S.recursos(casa(hora_on=True, email=True, dicas=False, integracao=False))
        self.assertEqual((r["horas"], r["email"], r["dicas"], r["integracao"], r["beneficios"]), (True, True, False, False, True))

    def test_a_casa_nova_comeca_sem_as_oportunidades(self):
        self.assertFalse(S.casa_nova()["ajustes"]["oportunidades"], "De início, o básico")
        self.assertTrue(S.normalizar({"ajustes": {}})["ajustes"]["oportunidades"], "a casa que já usava fica como estava")

    def test_o_correria_json_diz_o_que_esta_ligado(self):
        gravar(self, casa(correria=True, oportunidades=False))
        self.addCleanup(S.publicar_correria)
        S.publicar_correria(S.ler())
        with open(os.path.join(S.SHARE_DIR, "correria.json"), encoding="utf-8") as f:
            rec = json.load(f)["recursos"]
        self.assertEqual((rec["oportunidades"], rec["promocoes"], rec["beneficios"]), (False, False, True))
        antes = S.publicado(S.ler())
        d = S.ler()
        d["ajustes"]["oportunidades"] = True
        S.salvar(d, versao=False)
        S.publicar_se_mudou(antes, S.ler())
        with open(os.path.join(S.SHARE_DIR, "correria.json"), encoding="utf-8") as f:
            self.assertTrue(json.load(f)["recursos"]["oportunidades"], "ligar de novo regrava o correria.json")


class TestListaDasFerramentas(unittest.TestCase):
    DO_RECURSO = ("horas", "lancar_horas", "apagar_horas", "nao_trabalhei", "dicas", "dispensar_dica", "oportunidades", "regra_remetente",
                  "faturas_do_email", "lancar_fatura_do_email", "ignorar_fatura_do_email", "ler_arquivo",
                  "identificar_beneficios", "procurar_beneficios")

    def nomes(self, **aj):
        return [f["nome"] for f in F.lista(S.recursos(casa(**aj)))]

    def conferir(self, **aj):
        f = next(x for x in F.lista(S.recursos(casa(**aj))) if x["nome"] == "conferir_agora")
        return f["entrada"]["properties"]["o_que"]["enum"], f["descricao"]

    def test_sem_os_recursos_vem_todas(self):
        self.assertEqual([f["nome"] for f in F.lista()], [f["nome"] for f in F.FERRAMENTAS])

    def test_o_que_esta_desligado_sai_da_lista(self):
        tudo = self.nomes(hora_on=True, email=True)
        self.assertEqual([n for n in self.DO_RECURSO if n not in tudo], [])
        sem = self.nomes(dicas=False, oportunidades=False, ia=False)
        self.assertEqual([n for n in self.DO_RECURSO if n in sem], [])
        for n in ("beneficios", "salario_por_hora", "beneficios_sozinho", "resumo", "indicadores"):
            self.assertIn(n, sem, "o que liga a chave e o que não tem chave ficam")

    def test_o_conferir_agora_so_oferece_o_que_esta_ligado(self):
        ops, desc = self.conferir(email=True)
        self.assertEqual(ops, ["dicas", "oportunidades", "promocoes", "cotacoes", "faturas"])
        self.assertEqual(desc, next(x for x in F.FERRAMENTAS if x["nome"] == "conferir_agora")["descricao"], "tudo ligado: o texto de antes")
        ops, desc = self.conferir(oportunidades=False)
        self.assertEqual(ops, ["dicas", "cotacoes"])
        self.assertIn("o_que dicas (os preços das assinaturas) ou cotacoes (os papéis da bolsa).", desc)
        ops, desc = self.conferir(ia=False)
        self.assertEqual(ops, ["cotacoes"])
        self.assertIn("o_que cotacoes (os papéis da bolsa). O resultado", desc)

    def test_as_instrucoes_sem_a_ia_nao_falam_das_faturas(self):
        self.assertIn("gerencia_faturas_do_email", F.instrucoes(S.recursos(casa())))
        t = F.instrucoes(S.recursos(casa(ia=False)))
        self.assertNotIn("faturas_do_email", t)
        self.assertIn("não se lança de novo. Antes de gravar", t)


class TestOportunidadesDesligadas(unittest.TestCase):
    def setUp(self):
        gravar(self, casa(oportunidades=False, op_aviso=True))

    def test_nada_e_buscado(self):
        with mock.patch.object(S, "_conferir_oport") as oport, mock.patch.object(S, "_conferir_promos") as promos, \
                mock.patch.object(S, "oport_todas") as todas, mock.patch.object(S.urllib.request, "urlopen") as web:
            self.assertEqual(S.oport_estado(S.ler()), {"ligado": False})
            self.assertFalse(S.iniciar_oport(forcar=True, manual=True, esperar=True))
            self.assertFalse(S.iniciar_promos(forcar=True, esperar=True))
            self.assertEqual(S.promos_estado(S.ler()), {"ligado": False})
            self.assertFalse(S.promos_vez(S.ler()))
            self.assertEqual(S.insumos_ob(S.ler())["avaliadas"], [], "nem no relatório")
            self.assertNotIn("Oportunidades de investimento", S.chat_extras(S.ler()), "nem na Conversa e nas rondas")
        for m in (oport, promos, todas, web):
            m.assert_not_called()

    def test_o_correria_ouve_o_motivo(self):
        with self.assertRaises(ValueError) as e:
            S.usar_ferramenta({"nome": "oportunidades", "argumentos": {}})
        self.assertEqual(str(e.exception), S.OPORT_DESLIGADAS)
        self.assertIn("Mais › Configurações › Opções › Oportunidades", S.OPORT_DESLIGADAS)
        with self.assertRaises(ValueError) as e:
            S.conferir_agora("oportunidades")
        self.assertEqual(str(e.exception), S.OPORT_DESLIGADAS)
        with self.assertRaises(ValueError):
            S.conferir_agora("promocoes")

    def test_ligadas_buscam_como_antes(self):
        d = S.ler()
        d["ajustes"]["oportunidades"] = True
        S.salvar(d, versao=False)
        with mock.patch.object(S, "_conferir_oport") as oport:
            self.assertTrue(S.iniciar_oport(forcar=True, manual=True, esperar=True))
        S._oport_conferindo.clear()
        oport.assert_called_once()


class TestSensorDoUsoDaIA(unittest.TestCase):
    def setUp(self):
        self.ha = ServidorFalso({})
        self.ha.rotas = _Tudo200()
        self.addCleanup(self.ha.fechar)
        Trocar(self, TOKEN="t", HA_API=self.ha.url, IA_MOCK=False)
        p = mock.patch.object(S, "publicar_sensores_async")  # só o sensor do uso da IA, sem os outros que o salvar publica
        p.start()
        self.addCleanup(p.stop)
        S._uso_sensor["apagado"] = None

    def pedidos(self, metodo):
        return [x for x in self.ha.pedidos if x[0] == metodo and x[1] == "/states/" + S.USO_SENSOR]

    def test_a_ia_desligada_tira_o_sensor(self):
        gravar(self, casa(sensores=True, ia=False))
        S.publicar_uso_sensor()
        S.publicar_uso_sensor()
        self.assertEqual(len(self.pedidos("DELETE")), 1, "apaga uma vez, não a cada 15 minutos")
        self.assertEqual(self.pedidos("POST"), [])
        d = S.ler()
        d["ajustes"]["ia"] = True
        S.salvar(d, versao=False)
        S.publicar_uso_sensor()
        self.assertEqual(len(self.pedidos("POST")), 1, "ligada de novo, volta")
        self.assertFalse(S._uso_sensor["apagado"])

    def test_sem_os_sensores_nao_mexe(self):
        gravar(self, casa(sensores=False, ia=False))
        S.publicar_uso_sensor()
        self.assertEqual(self.ha.pedidos, [])


if __name__ == "__main__":
    unittest.main()
