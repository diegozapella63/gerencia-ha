"""«Adicionar pelo CorrerIA» (1.121.0), o servidor: o correria.json leva o `tela` (o endereço da tela no navegador, dentro do
Home Assistant, do cabeçalho X-Ingress-Path que o ingress manda a cada pedido da tela; guardado em /data/tela.txt) e os
`novos` (o que dá para criar aqui pela janela de cadastro, na ordem do +). A janela em si (?novo=<tipo>&janela=1) e o caminho
/novo/<tipo> estão no tests/test_tela_novo.py. Dados inventados."""
import json
import os
import re
import stat
import time
import unittest
from unittest import mock

from tests.base import importar_servidor, Servidor

S = importar_servidor()

NOVOS = [("despesa", "Despesa", "receipt"), ("receita", "Recebimento", "banknote"), ("aporte", "Aporte", "piggy-bank"),
         ("investimento", "Investimento", "trending-up"), ("fixo", "Fixo", "repeat"), ("banco", "Banco", "landmark"),
         ("beneficio", "Benefício", "gift"), ("oportunidade", "Oportunidade", "target"), ("categoria", "Categoria", "tag")]
TELA_ANA = "/api/hassio_ingress/AnaCasa_123-xyz"
TELA_NOVA = "/api/hassio_ingress/BetoCasa_987-abc"


class TestCorreriaJson(unittest.TestCase):
    """O servidor de verdade num processo: os pedidos da tela com o cabeçalho do ingress e o arquivo que o CorrerIA lê."""

    def setUp(self):
        self.s = Servidor()
        self.addCleanup(self.s.parar)
        self.arq = os.path.join(self.s.dirs["share"], "correria.json")
        self.tela_txt = os.path.join(self.s.dirs["data"], "tela.txt")

    def ligar(self, correria=True, ia=True):
        _, _, d = self.s.get("/api/state")
        d["ajustes"].update(correria=correria, ia=ia)
        st, _, _ = self.s.put("/api/state", d)
        self.assertEqual(st, 200)

    def publicado(self):
        with open(self.arq, encoding="utf-8") as f:
            return json.load(f)

    def da_tela(self, caminho, ingress):
        return self.s.get(caminho, cabecalhos={"X-Ingress-Path": ingress})

    def test_novos_na_ordem_do_mais_e_sem_tela_antes_de_abrir(self):
        self.ligar()
        p = self.publicado()
        self.assertEqual([(n["tipo"], n["nome"], n["ic"]) for n in p["novos"]], NOVOS, "o que o + cria, na ordem dele")
        self.assertNotIn("tela", p, "o app ainda não foi aberto pelo Home Assistant: sem a chave")
        self.assertFalse(os.path.exists(self.tela_txt))

    def test_os_novos_no_formato_do_contrato(self):
        self.ligar()
        novos = self.publicado()["novos"]
        self.assertLessEqual(len(novos), 12)
        self.assertEqual(len({n["tipo"] for n in novos}), len(novos), "nenhum tipo repetido")
        for n in novos:
            self.assertRegex(n["tipo"], r"^[a-z_]{1,20}$")
            self.assertTrue(0 < len(n["nome"]) <= 30 and "\n" not in n["nome"])
            self.assertRegex(n["ic"], r"^[a-z0-9-]{1,30}$")

    def test_nenhum_novo_depende_de_uma_opcao(self):
        self.ligar(ia=False)
        sem_ia = self.publicado()["novos"]
        _, _, d = self.s.get("/api/state")
        d["ajustes"].update(ia=True, bens=False, dicas=False, integracao=False)
        self.assertEqual(self.s.put("/api/state", d)[0], 200)
        self.assertEqual(self.publicado()["novos"], sem_ia, "Despesa, Recebimento, Aporte… não somem com a IA, os Bens ou o CronologIA")
        self.assertEqual(len(sem_ia), len(NOVOS))

    def test_o_endereco_da_tela_vem_do_ingress(self):
        self.ligar()
        st, _, _ = self.da_tela("/api/rev", TELA_ANA + "/")
        self.assertEqual(st, 200)
        self.assertEqual(self.publicado()["tela"], TELA_ANA, "sem a barra do fim")
        with open(self.tela_txt, encoding="utf-8") as f:
            self.assertEqual(f.read(), TELA_ANA, "guardado para depois de reiniciar")
        if os.name != "nt":  # o Windows não guarda o 600
            self.assertEqual(stat.S_IMODE(os.stat(self.tela_txt).st_mode), 0o600)
        p = self.publicado()
        self.assertEqual((p["chave"], p["ferramentas"], len(p["novos"])), (p["chave"], "/api/integracao/ferramentas", len(NOVOS)), "o resto continua")

    def test_so_grava_de_novo_quando_muda(self):
        self.ligar()
        self.da_tela("/api/state", TELA_ANA)
        # o que o ligar ainda grava em segundo plano termina antes da conta (no GitHub, uma gravação chegou 1 ms depois)
        antes, fim = None, time.time() + 3
        while time.time() < fim and antes != os.stat(self.arq).st_mtime_ns:
            antes = os.stat(self.arq).st_mtime_ns
            time.sleep(0.2)
        self.da_tela("/api/rev", TELA_ANA)
        self.da_tela("/", TELA_ANA)
        self.assertEqual(os.stat(self.arq).st_mtime_ns, antes, "o mesmo endereço: nada a gravar")
        self.da_tela("/api/rev", TELA_NOVA)
        self.assertEqual(self.publicado()["tela"], TELA_NOVA, "o token do ingress mudou: o CorrerIA fica sabendo")
        with open(self.tela_txt, encoding="utf-8") as f:
            self.assertEqual(f.read(), TELA_NOVA)

    def test_cabecalho_que_nao_e_do_ingress_nao_conta(self):
        self.ligar()
        for ruim in ("/api/hassio_ingress/curto", "/api/hassio_ingress/../../etc/passwd", "/outra/coisa/AnaCasa_123",
                     "https://exemplo.com/api/hassio_ingress/AnaCasa_123", "/api/hassio_ingress/Ana Casa 123", ""):
            self.da_tela("/api/rev", ruim)
        self.assertNotIn("tela", self.publicado())
        self.assertFalse(os.path.exists(self.tela_txt))

    def test_os_outros_apps_nao_mudam_o_endereco(self):
        """As rotas das integrações chegam pela rede dos apps, não pelo ingress: um cabeçalho ali não vale."""
        self.ligar(ia=False)
        self.da_tela("/api/rev", TELA_ANA)
        cab = {"Authorization": f"Bearer {self.publicado()['chave']}", "X-App": "CorrerIA", "X-Ingress-Path": TELA_NOVA}
        st, _, _ = self.s.get("/api/integracao/ferramentas", cabecalhos=cab)
        self.assertEqual(st, 200)
        self.assertEqual(self.publicado()["tela"], TELA_ANA)

    def test_desligado_guarda_e_publica_ao_ligar(self):
        self.ligar(False)
        self.da_tela("/api/rev", TELA_ANA)
        self.assertFalse(os.path.exists(self.arq), "CorrerIA desligado: sem o arquivo")
        with open(self.tela_txt, encoding="utf-8") as f:
            self.assertEqual(f.read(), TELA_ANA, "o endereço fica guardado")
        self.ligar(True, ia=False)
        p = self.publicado()
        self.assertEqual((p["tela"], [n["tipo"] for n in p["novos"]]), (TELA_ANA, [n[0] for n in NOVOS]))
        self.ligar(False)
        self.assertFalse(os.path.exists(self.arq))


class TestDepoisDeReiniciar(unittest.TestCase):
    """O endereço guardado em /data/tela.txt vale depois de reiniciar (o _tela_ler, na subida do servidor)."""

    def setUp(self):
        self.addCleanup(lambda: os.path.exists(S.TELA_ARQ) and os.remove(S.TELA_ARQ))
        self.addCleanup(S.TELA.update, v=S.TELA["v"])

    def escrever(self, t):
        with open(S.TELA_ARQ, "w", encoding="utf-8") as f:
            f.write(t)

    def test_le_o_guardado(self):
        self.escrever(TELA_ANA + "\n")
        self.assertEqual(S._tela_ler(), TELA_ANA)

    def test_sem_arquivo_ou_estragado(self):
        if os.path.exists(S.TELA_ARQ):
            os.remove(S.TELA_ARQ)
        self.assertEqual(S._tela_ler(), "")
        self.escrever("/api/outra-coisa/123456789")
        self.assertEqual(S._tela_ler(), "", "o que não é um endereço do ingress fica de fora")

    def test_o_cabecalho_novo_do_home_assistant(self):
        """O X-Forwarded-Prefix (só ele no Home Assistant 2027.12) vale quando o X-Ingress-Path não vem."""
        antes = S.TELA["v"]
        self.addCleanup(lambda: S.TELA.update(v=antes))
        S.TELA["v"] = ""
        self.assertTrue(S.anotar_tela({"X-Forwarded-Prefix": TELA_ANA + "/"}))
        self.assertEqual(S.TELA["v"], TELA_ANA)
        self.assertFalse(S.anotar_tela({"X-Ingress-Path": TELA_ANA, "X-Forwarded-Prefix": TELA_NOVA}), "com os dois, o de sempre")
        self.assertFalse(S.anotar_tela({"X-Forwarded-Prefix": "/outro"}))

    def test_nao_consegue_guardar_e_segue(self):
        """Sem conseguir gravar o tela.txt (a pasta virou outra coisa), o pedido da tela segue e o endereço vale até reiniciar."""
        avisos = []
        orig_log, orig_arq = S.log, S.TELA_ARQ
        S.log = lambda *a: avisos.append(" ".join(map(str, a)))
        S.TELA_ARQ = os.path.join(S.DATA_DIR, "nao-existe", "tela.txt")
        try:
            S.TELA["v"] = ""
            self.assertTrue(S.anotar_tela({"X-Ingress-Path": TELA_ANA}))
            self.assertEqual(S.TELA["v"], TELA_ANA)
            self.assertFalse(S.anotar_tela({"X-Ingress-Path": TELA_ANA}), "o mesmo de novo: nada")
        finally:
            S.log, S.TELA_ARQ = orig_log, orig_arq
        self.assertTrue(any(a.startswith("Não guardei o endereço da tela") for a in avisos), avisos)

    def test_correria_json_que_falha_nao_derruba_o_pedido(self):
        avisos = []
        orig_log, orig_pub = S.log, S.publicar_correria
        S.log = lambda *a: avisos.append(" ".join(map(str, a)))

        def quebra(d=None):
            raise RuntimeError("disco cheio")
        S.publicar_correria = quebra
        try:
            with S.TRAVA:
                d = S.ler()
                d["ajustes"]["correria"] = True
                S.salvar(d, versao=False)
            S.TELA["v"] = ""
            self.assertTrue(S.anotar_tela({"X-Ingress-Path": TELA_NOVA}))
        finally:
            S.log, S.publicar_correria = orig_log, orig_pub
            with S.TRAVA:
                d = S.ler()
                d["ajustes"]["correria"] = False
                S.salvar(d, versao=False)
        self.assertIn("CorrerIA: não gravei o endereço da tela: disco cheio", avisos)


class TestTiposDaTela(unittest.TestCase):
    def test_os_mesmos_tipos_no_app_js(self):
        """O NOVOS do app.js (como cada janela abre) tem os tipos do correria.json, na mesma ordem (o tests/test_tela_novo.py
        abre cada um)."""
        with open(os.path.join(os.path.dirname(S.__file__), "www", "app.js"), encoding="utf-8") as f:
            fonte = f.read()
        bloco = fonte.split("const NOVOS = {", 1)[1].split("\n};", 1)[0]
        self.assertEqual(re.findall(r"^  ([a-z_]+): \[", bloco, re.M), [n["tipo"] for n in S.NOVOS] + [S.NOVO_HORAS["tipo"]])


class TestPublicarOEstadoDeAgora(unittest.TestCase):
    """1.169.0 (o GitHub: «correria.json não existe» logo depois de ligar): a rotina lia o estado, demorava e gravava o
    arquivo com o de antes por cima do que o Salvar tinha acabado de gravar; quem publica lê o que está gravado na hora."""

    def gravar(self, **aj):
        d = S.vazio()
        d["ajustes"].update(aj)
        S.salvar(d, versao=False)
        return S.ler()

    def test_a_rotina_com_o_estado_de_antes_nao_apaga_o_arquivo(self):
        self.addCleanup(lambda: (self.gravar(), S.publicar_correria(), S.publicar_integracao()))
        velho = self.gravar(correria=False, integracao=False)
        S.publicar_correria(velho)
        S.publicar_integracao(velho)
        self.assertFalse(os.path.exists(S.CORRERIA.arq_share))
        novo = self.gravar(correria=True, integracao=True)  # o Salvar da tela, enquanto a rotina ainda está com o de antes
        S.publicar_correria(novo)
        S.publicar_correria(velho)  # a rotina, que tinha lido antes do Salvar
        S.publicar_integracao(velho)
        self.assertTrue(os.path.isfile(S.CORRERIA.arq_share), "o correria.json fica")
        self.assertTrue(os.path.isfile(S.CONEXAO.arq_share), "o integracao.json também")

    def test_a_taxa_de_um_bem_mudada_pela_conversa_vai_na_hora(self):
        """1.202.4: esperava a rotina, até 15 minutos, e o InventarIA mostrava outro Valor de hoje; e o tipo de bem criado lá era
        recusado («Tipo de bem não encontrado»)."""
        self.addCleanup(lambda: (self.gravar(), S.publicar_correria(), S.publicar_integracao()))
        S.publicar_integracao(self.gravar(correria=True, integracao=True))
        de_la = {"ok": True, "todas": [{"id": "instrumentos", "nome": "Instrumentos", "taxa": 10}, {"id": "veiculos", "nome": "Carros", "taxa": 15}]}
        usa = lambda **a: S.usar_ferramenta({"nome": "depreciacao", "argumentos": a})["texto"]  # noqa: E731
        with mock.patch.object(S, "bens_estado", return_value=de_la):
            with self.assertRaisesRegex(S.ferramentas.ErroFerramenta, r"Barcos. Os de agora: .*Carros \(15% ao ano\).*Instrumentos \(10% ao ano\)"):
                usa(categoria="Barcos", taxa=5)
            self.assertEqual(usa(categoria="Instrumentos", taxa=4), "Instrumentos: perde 4% por ano.")
            self.assertEqual(usa(categoria="Carros", taxa=12), "Carros: perde 12% por ano.")
        with open(S.CONEXAO.arq_share, encoding="utf-8") as f:
            dep = json.load(f)["depreciacao"]
        self.assertEqual((dep["instrumentos"], dep["veiculos"]), (4, 12))
        with mock.patch.object(S, "bens_estado", return_value={"ok": False, "motivo": "O InventarIA não respondeu."}):
            self.assertEqual(usa(categoria="veículos", taxa=15), "Veículos: perde 15% por ano.", "sem ele, os de costume")


if __name__ == "__main__":
    unittest.main()
