"""Conta de luz pelo consumo (1.101.0; o dono: "vincular uma conta fixa no gerencia com o consumo de energia… um percentual
fixo a mais"; "tem que mostrar os dois, o atual e o projetado"; "se a IA sabe o valor, faz ela baixar, sem ia ligada deixa
o campo para livre digitação"): o energia.py (os medidores, as estatísticas do Home Assistant, a conta), a escolha
guardada, o fixo do mês com a projeção (só enquanto não está pago), o preço pela IA e a ferramenta do CorrerIA.
O Home Assistant é de mentira; o medidor, o consumo e o preço são inventados."""
import json
import os
import unittest
from datetime import datetime, timedelta
from unittest import mock

from tests.base import WSFalso, importar_servidor
S = importar_servidor()
from tests.test_integracao import dados as dados_base  # noqa: E402
import energia as E  # noqa: E402
import ferramentas as F  # noqa: E402

AGORA = datetime(2026, 11, 16, 12, 0).astimezone()
MED = [{"id": "sensor.energia_da_casa", "nome": "Energia da casa"}]


class Base(unittest.TestCase):
    def setUp(self):
        if os.path.exists(S.ENERGIA_ARQ):
            os.remove(S.ENERGIA_ARQ)
        self.addCleanup(lambda: os.path.exists(S.ENERGIA_ARQ) and os.remove(S.ENERGIA_ARQ))
        antes = S.ler()
        self.addCleanup(lambda: S.salvar(antes, versao=False))
        S.salvar(dados_base(), versao=False)
        self.kwh = [120]
        for nome, val in (("energia_medidores", lambda: MED), ("energia_kwh", lambda sensor, agora: self.kwh[0])):
            p = mock.patch.object(S, nome, val)
            p.start()
            self.addCleanup(p.stop)
        p = mock.patch.object(E, "agora_local", lambda: AGORA)
        p.start()
        self.addCleanup(p.stop)

    def ligar(self, **mais):
        return S.energia_mudar({"fixo": "r-net", "sensor": "sensor.energia_da_casa", "preco": "0,95", "extra": "20%", "ligado": True, **mais})

    def do_mes(self):
        return next((l for l in S.ler()["lancamentos"] if l.get("recorrencia") == "r-net" and l.get("competencia") == "2026-11"), None)


class Modulo(unittest.TestCase):
    def test_medidores_pedido_e_resposta(self):
        est = [{"entity_id": "sensor.b", "attributes": {"friendly_name": "Zeta", "device_class": "energy", "state_class": "total_increasing", "unit_of_measurement": "kWh"}},
               {"entity_id": "sensor.a", "attributes": {"device_class": "energy", "state_class": "total", "unit_of_measurement": "Wh"}},
               {"entity_id": "sensor.potencia", "attributes": {"device_class": "power", "state_class": "measurement", "unit_of_measurement": "W"}},
               {"entity_id": "sensor.gas", "attributes": {"device_class": "energy", "state_class": "total", "unit_of_measurement": "m³"}},
               {"entity_id": "light.sala", "attributes": {}}, "ruim", {"entity_id": "sensor.sem"}]
        self.assertEqual(E.medidores(est), [{"id": "sensor.a", "nome": "sensor.a"}, {"id": "sensor.b", "nome": "Zeta"}])
        self.assertEqual(E.medidores(None), [])
        p = E.pedido("sensor.a", AGORA)
        self.assertEqual((p["type"], p["statistic_ids"], p["period"], p["types"], p["units"], p["start_time"][:19]),
                         ("recorder/statistics_during_period", ["sensor.a"], "day", ["change"], {"energy": "kWh"}, "2026-11-01T00:00:00"))
        self.assertEqual(E.kwh_da_resposta({"sensor.a": [{"change": 10.5}, {"change": 2}, {"change": -1}, {"change": None}, {"change": True}, "x"]}, "sensor.a"), 12.5)
        for vazio in ({}, {"sensor.a": []}, {"sensor.a": [{"change": 0}]}, None, {"sensor.a": "x"}):
            self.assertIsNone(E.kwh_da_resposta(vazio, "sensor.a"))

    def test_1_133_2_o_aparelho_e_o_comodo_no_nome(self):
        def med(eid, nome):
            return {"entity_id": eid, "attributes": {"friendly_name": nome, "device_class": "energy", "state_class": "total_increasing", "unit_of_measurement": "kWh"}}
        est = [med("sensor.geladeira_consumo", "Consumo total"), med("sensor.chuveiro_consumo", "Consumo total"),
               med("sensor.tomada_a", "Consumo total"), med("sensor.tomada_b", "Consumo total"),
               med("sensor.forno", "Forno Consumo total"), med("sensor.sem_onde", "Casa")]
        self.assertEqual(E.ids_medidores(est), [x["entity_id"] for x in est])
        onde = {"sensor.geladeira_consumo": ["Geladeira", "Cozinha"], "sensor.chuveiro_consumo": ["Chuveiro", "Banheiro"],
                "sensor.tomada_a": ["Tomada", ""], "sensor.tomada_b": ["Tomada", None], "sensor.forno": ["Forno", "Cozinha"],
                "sensor.sem_onde": "x"}
        self.assertEqual(E.medidores(est, onde), [
            {"id": "sensor.sem_onde", "nome": "Casa"},
            {"id": "sensor.chuveiro_consumo", "nome": "Consumo total · Chuveiro · Banheiro"},
            {"id": "sensor.geladeira_consumo", "nome": "Consumo total · Geladeira · Cozinha"},
            {"id": "sensor.tomada_a", "nome": "Consumo total · Tomada (tomada_a)"},
            {"id": "sensor.tomada_b", "nome": "Consumo total · Tomada (tomada_b)"},
            {"id": "sensor.forno", "nome": "Forno Consumo total · Cozinha"}])
        self.assertEqual([x["nome"] for x in E.medidores(est[:2])],
                         ["Consumo total (chuveiro_consumo)", "Consumo total (geladeira_consumo)"], "sem o onde, o id distingue")
        self.assertEqual(E.rotulo("Sala", "  sala ", "Sala de estar"), "Sala · Sala de estar")
        self.assertEqual(len(E.rotulo("x" * 80, "y" * 30)), 100)

    def test_conta_atual_e_projetada(self):
        c = E.conta(120, 0.95, 20, datetime(2026, 11, 16, 12, 0))
        self.assertEqual(c, {"kwh": 120, "atual": 136.8, "projetado": 264.77, "dia": 16, "dias": 30, "kwh_projetado": 232.3})
        self.assertEqual(E.obs(c), "Energia: 120,0 kWh até o dia 16 (R$ 136,80) · projeção do mês: 232,3 kWh (R$ 264,77)")
        self.assertEqual(E.conta(10, 1, 0, datetime(2026, 11, 1, 6, 0))["projetado"], 300.0, "no primeiro dia, a conta é de um dia inteiro")
        self.assertEqual(E.conta(300, 1, 0, datetime(2026, 11, 30, 23, 59))["projetado"], 300.01)
        self.assertEqual([E.numero(v, 0, 200) for v in ("20%", "0,5", 3, "abc", None, True, 500, "-1", [], {}, float("nan"), float("inf"))],
                         [20.0, 0.5, 3.0, None, None, None, None, None, None, None, None, None])
        self.assertIsNotNone(E.agora_local().tzinfo)


class Servidor(Base):
    def test_1_133_1_os_fixos_que_valem_pelo_nome(self):
        """1.133.1: os fixos de despesa que valem neste mês ou depois, pelo nome; o que acabou sai, menos o escolhido."""
        d = S.ler()
        d["recorrencias"] += [
            {"id": "r-agua", "tipo": "despesa", "descricao": "Água", "valor": 80, "dia": 5, "inicio": "2026-01", "fim": "2099-12"},
            {"id": "r-velho", "tipo": "despesa", "descricao": "Aluguel antigo", "valor": 900, "dia": 1, "inicio": "2000-01", "fim": "2001-01"},
            {"id": "r-luz", "tipo": "despesa", "descricao": "Luz Exemplo", "valor": 0.01, "dia": 10, "inicio": "2026-01"}]
        S.salvar(d, versao=False)
        nomes = [f["nome"] for f in S.energia_estado()["fixos"]]
        self.assertEqual(nomes, ["Água", "Internet", "Luz Exemplo"], "pelo nome; o que acabou sai; a receita não entra")
        S.energia_mudar({"fixo": "r-velho"})
        self.assertIn("Aluguel antigo", [f["nome"] for f in S.energia_estado()["fixos"]], "o escolhido fica, mesmo acabado")

    def test_escolher_ligar_e_o_fixo_do_mes(self):
        e = S.energia_estado()
        self.assertEqual((e["ligado"], e["fixos"], e["medidores"], e["ultimo"]), (False, [{"id": "r-net", "nome": "Internet"}], MED, None))
        for corpo, frase in (({"ligado": True}, "Antes de ligar"), ({"fixo": "nao-existe"}, "um fixo que exista"), ({"fixo": "r-sal"}, "um fixo que exista"),
                             ({"sensor": "light.sala"}, "um medidor de energia"), ({"preco": "50"}, "entre R$ 0,01 e R$ 10,00"), ({"extra": "900"}, "de 0 a 200")):
            with self.assertRaises(ValueError) as cm:
                S.energia_mudar(corpo)
            self.assertIn(frase, str(cm.exception))
        self.assertIsNone(self.do_mes())
        rev = S.ler()["rev"]
        e = self.ligar()
        self.assertEqual((e["ligado"], e["preco"], e["extra"], e["erro"]), (True, 0.95, 20.0, ""))
        self.assertEqual(e["ultimo"], {"kwh": 120.0, "atual": 136.8, "projetado": 264.77, "dia": 16, "dias": 30, "kwh_projetado": 232.3, "mes": "2026-11", "pago": False})
        x = self.do_mes()
        self.assertEqual((x["valor"], x["pago"], x["descricao"], x["categoria"]), (264.77, False, "Internet", "c-casa"), "o fixo do mês fica com a projeção")
        self.assertEqual(x["obs"], "Energia: 120,0 kWh até o dia 16 (R$ 136,80) · projeção do mês: 232,3 kWh (R$ 264,77)")
        self.assertEqual(S.ler()["rev"], rev + 1)
        self.assertEqual(next(r for r in S.ler()["recorrencias"] if r.get("id") == "r-net")["valor"], 120, "o fixo dos outros meses não muda")
        S.atualizar_energia()
        self.assertEqual(S.ler()["rev"], rev + 1, "sem mudança, não regrava")
        self.kwh[0] = 150
        S.atualizar_energia()
        x = self.do_mes()
        self.assertEqual((x["valor"], x["obs"].count("Energia:")), (330.97, 1), "o consumo andou: o valor e a linha são trocados")
        self.assertEqual(len([l for l in S.ler()["lancamentos"] if l.get("recorrencia") == "r-net"]), 1)

    def test_desligar_enquanto_le_o_medidor(self):
        """Uma trava só e ler-mudar-gravar: desligar a Conta de luz (ou outro pedido trocar o preço) enquanto a rotina lê o
        medidor fica como a pessoa deixou (antes, a rotina gravava por cima o energia.json lido antes e a conta voltava
        ligada), e a leitura de antes da mudança não muda nada."""
        def preco_novo():
            c = S._energia_ler()
            c["preco"] = 1.5
            S._energia_gravar(c)
        self.ligar()
        valor = self.do_mes()["valor"]
        for muda, esperado in ((lambda: S.energia_mudar({"ligado": False}), {"ligado": False, "preco": 0.95}),
                               (preco_novo, {"ligado": True, "preco": 1.5})):
            with self.subTest(esperado=esperado):
                self.ligar()
                antes = S._energia_ler()

                def ler_medidor(sensor, agora, muda=muda):
                    muda()  # muda enquanto o Home Assistant responde
                    return 999
                with mock.patch.object(S, "energia_kwh", ler_medidor):
                    S.atualizar_energia()
                c = S._energia_ler()
                self.assertEqual({k: c.get(k) for k in esperado}, esperado, "fica o que mudou")
                self.assertEqual((c.get("ultimo"), c.get("em")), (antes.get("ultimo"), antes.get("em")), "a leitura de antes da mudança não vale")
                self.assertEqual(self.do_mes()["valor"], valor, "o fixo não muda")

    def test_pago_nao_muda_e_os_erros(self):
        self.ligar()
        d = S.ler()
        x = next(l for l in d["lancamentos"] if l.get("recorrencia") == "r-net")
        x.update(pago=True, obs="paga no dia 20")
        S.salvar(d, versao=False)
        self.kwh[0] = 400
        e = S.atualizar_energia()
        self.assertEqual((self.do_mes()["valor"], self.do_mes()["obs"], e["ultimo"]["pago"], e["ultimo"]["kwh"]), (264.77, "paga no dia 20", True, 400.0), "pago: o valor fica; o atual e o projetado continuam à vista")
        self.kwh[0] = None
        self.assertEqual(S.atualizar_energia()["erro"], "O medidor ainda não tem consumo guardado neste mês.")
        with mock.patch.object(S, "energia_kwh", side_effect=RuntimeError("x")):
            self.assertEqual(S.atualizar_energia()["erro"], "Não consegui ler o medidor no Home Assistant agora.")
        self.kwh[0] = 10
        d = S.ler()
        d["recorrencias"] = [r for r in d["recorrencias"] if r.get("id") != "r-net"]
        S.salvar(d, versao=False)
        self.assertIn("não existe mais", S.atualizar_energia()["erro"])
        S.energia_mudar({"ligado": False})
        self.assertFalse(S.atualizar_energia()["ligado"])
        self.assertFalse(S.energia_na_hora())
        with mock.patch.object(S, "atualizar_energia", side_effect=RuntimeError("x")):
            S.energia_sem_erro()

    def test_de_tempos_em_tempos_e_a_obs_de_antes(self):
        d = S.ler()
        d["lancamentos"].append({"id": "l-net", "tipo": "despesa", "descricao": "Internet", "valor": 120, "data": "2026-11-25", "pago": False, "recorrencia": "r-net",
                                 "competencia": "2026-11", "obs": "plano novo"})
        S.salvar(d, versao=False)
        self.ligar(extra="")
        x = self.do_mes()
        self.assertEqual((x["id"], x["valor"]), ("l-net", 220.65))
        self.assertTrue(x["obs"].startswith("plano novo · Energia: 120,0 kWh"), "o que a pessoa escreveu fica")
        self.assertFalse(S.energia_na_hora())
        c = S._energia_ler()
        c["em"] = "2026-01-01T00:00:00"
        S._energia_gravar(c)
        self.assertTrue(S.energia_na_hora())
        c["em"] = "ruim"
        S._energia_gravar(c)
        self.assertTrue(S.energia_na_hora())
        with open(S.ENERGIA_ARQ, "w", encoding="utf-8") as f:
            f.write("[1]")
        self.assertEqual(S._energia_ler(), {})

    def test_preco_pela_ia_ou_escrito(self):
        d = S.ler()
        d["ajustes"]["ia"] = False
        S.salvar(d, versao=False)
        with self.assertRaises(ValueError) as cm:
            S.energia_mudar({"buscar_preco": True, "onde": "Cidade Exemplo, EX"})
        self.assertIn("A IA está desligada: escreva o preço", str(cm.exception))
        self.assertEqual(S.energia_mudar({"preco": "1,10"})["preco"], 1.1, "sem a IA, o campo é livre")
        d = S.ler()
        d["ajustes"]["ia"] = True
        S.salvar(d, versao=False)
        with self.assertRaises(ValueError) as cm:
            S.energia_mudar({"buscar_preco": True, "onde": "x"})
        self.assertIn("Diga a cidade", str(cm.exception))
        resposta = {"service_response": {"data": json.dumps({"preco_kwh": 0.87, "sem_impostos": 0.7, "distribuidora": "Luz Exemplo", "bandeira": "verde",
                                                               "como": "0,70 com os impostos", "fonte": "https://luz.exemplo/tarifas"})}}
        with mock.patch.object(S, "IA_MOCK", False), mock.patch.object(S, "ia_chamar", return_value=resposta) as ia:
            e = S.energia_mudar({"buscar_preco": True, "onde": "  Cidade   Exemplo, EX "})
            self.assertIn("Cidade Exemplo, EX", ia.call_args[0][1]["instructions"])
            self.assertIn("com o ICMS, o PIS e a COFINS", ia.call_args[0][1]["instructions"])
        self.assertEqual((e["preco"], e["onde"], e["tarifa"]["distribuidora"], e["tarifa"]["fonte"], e["tarifa"]["sem_impostos"]), (0.87, "Cidade Exemplo, EX", "Luz Exemplo", "https://luz.exemplo/tarifas", 0.7))
        for ruim in ({"service_response": {"data": '{"erro": "sem_tarifa"}'}}, {"service_response": {"data": '{"preco_kwh": 900}'}}, None):
            with mock.patch.object(S, "IA_MOCK", False), mock.patch.object(S, "ia_chamar", return_value=ruim), self.assertRaises(ValueError) as cm:
                S.energia_mudar({"buscar_preco": True, "onde": "Cidade Exemplo"})
            self.assertIn("não achou o preço do kWh", str(cm.exception))
        with mock.patch.object(S, "IA_MOCK", False), mock.patch.object(S, "ia_chamar", side_effect=S.ErroHA("fora do ar")), self.assertRaises(ValueError):
            S.energia_mudar({"buscar_preco": True, "onde": "Cidade Exemplo"})
        self.assertEqual(S._energia_ler()["preco"], 0.87, "o que falhou não troca o preço")
        with mock.patch.object(S, "IA_MOCK", True):
            self.ligar()
            e = S.energia_mudar({"buscar_preco": True, "onde": "Cidade Exemplo"})
        self.assertEqual((e["preco"], e["ultimo"]["atual"]), (0.98, 141.12), "ligado: a conta já sai com o preço novo")

    def test_1_158_o_preco_sozinho_e_o_aviso(self):
        """1.158.0 (o dono: "poder configurar a cada quanto tempo vai buscar o preço atualizado e também poder definir quem
        vai ser notificado caso haja alteração de valores")."""
        def ajustes(**aj):
            d = S.ler()
            d["ajustes"].update(aj)
            S.salvar(d, versao=False)
            return S.ler()["ajustes"]
        self.assertEqual(ajustes(ia=True, en_cada=7, en_aviso=True, en_para=["person.ana", "person.ana", "luz", 3])["en_para"], ["person.ana"])
        self.assertEqual(ajustes(en_cada=9)["en_cada"], 9, "1.192.0: o Outro aceita o número livre")
        for ruim in (-1, 366, 7.5, True, "7"):
            self.assertEqual(ajustes(en_cada=ruim)["en_cada"], 0, "fora de 1 a 365 dias, nunca")
        self.assertEqual(ajustes(en_cada=30, en_aviso="sim")["en_aviso"], False)
        ajustes(en_cada=7, en_aviso=True)
        self.assertFalse(S.energia_preco_na_hora(), "sem a cidade, não busca")
        with mock.patch.object(S, "IA_MOCK", True):
            self.ligar(onde="Cidade Exemplo, EX")  # 0,95; a IA simulada acha 0,98
        self.assertTrue(S.energia_preco_na_hora(), "nunca buscou")
        enviados = []
        pessoas = [{"id": "person.ana", "celulares": ["mobile_app_ana"]}, {"id": "person.beto", "celulares": ["mobile_app_beto"]}]
        enviar = lambda alvos, texto, tag, **k: enviados.append((alvos, texto, tag, k)) or len(alvos)  # noqa: E731
        with mock.patch.object(S.AVISOS, "pessoas", return_value=pessoas), mock.patch.object(S.AVISOS, "enviar", side_effect=enviar), \
                mock.patch.object(S, "IA_MOCK", True):
            self.assertEqual(S.energia_preco_auto(), 1)
            self.assertEqual(enviados[0][0], ["mobile_app_ana"], "só quem foi escolhido")
            self.assertEqual(enviados[0][1]["message"], "O kWh foi de R$ 0,95 para R$ 0,98 (Distribuidora Exemplo). A conta de luz já usa o novo.")
            self.assertEqual((enviados[0][2], enviados[0][3]), ("gerencia-kwh", {"grupo": "gerencia-kwh", "canal": "Conta de luz"}))
            u = S._energia_ler()["ultimo"]
            self.assertEqual((S._energia_ler()["preco"], u["atual"], self.do_mes()["valor"]), (0.98, 141.12, u["projetado"]), "a conta já usa o novo")
            self.assertFalse(S.energia_preco_na_hora(), "acabou de buscar")
            self.assertTrue(S.energia_preco_na_hora(datetime.now() + timedelta(days=7, minutes=1)), "7 dias depois")
            self.assertEqual(S.energia_preco_auto(), 0, "o mesmo preço: nada de aviso")
            S.energia_mudar({"preco": "0,5"})
            ajustes(en_aviso=False)
            self.assertEqual(S.energia_preco_auto(), 0, "sem o Avisar, só troca o preço")
            self.assertEqual((S._energia_ler()["preco"], len(enviados)), (0.98, 1))
            ajustes(en_aviso=True, en_para=[])
            S.energia_mudar({"preco": "0,5"})
            self.assertEqual(S.energia_preco_auto(), 0, "sem ninguém escolhido")
        with mock.patch.object(S, "IA_MOCK", False), mock.patch.object(S, "ia_chamar", side_effect=S.ErroHA("fora do ar")):
            c = S._energia_ler()
            c.update(preco_auto_em="2026-01-01T00:00:00", tarifa=None)
            S._energia_gravar(c)
            self.assertTrue(S.energia_preco_na_hora())
            self.assertEqual(S.energia_preco_auto(), 0, "a IA fora do ar: fica o preço de antes")
            self.assertFalse(S.energia_preco_na_hora(), "e não tenta de novo a cada minuto")
        c = S._energia_ler()
        c["preco_auto_em"] = "estragado"
        S._energia_gravar(c)
        self.assertTrue(S.energia_preco_na_hora(), "uma data que não abre conta como nunca")
        ajustes(en_cada=0)
        self.assertFalse(S.energia_preco_na_hora(), "Nunca")
        ajustes(en_cada=15, ia=False)
        self.assertFalse(S.energia_preco_na_hora(), "sem a IA")

    def test_1_102_1_o_preco_do_kwh_vai_para_o_correria(self):
        """1.102.1: o preço do kWh é escrito só aqui; com a opção CorrerIA ligada, vai no correria.json, e o CorrerIA usa."""
        d = S.ler()
        d.setdefault("ajustes", {})["correria"] = True
        S.salvar(d, versao=False)
        self.addCleanup(lambda: S.CORRERIA.publicar(False))
        S.publicar_correria()
        ler = lambda: json.load(open(S.CORRERIA.arq_share, encoding="utf-8"))  # noqa: E731
        self.assertNotIn("kwh_preco", ler(), "sem o preço, nada")
        S.energia_mudar({"preco": "0,95"})
        self.assertEqual(ler()["kwh_preco"], 0.95)
        S.energia_mudar({"extra": "10"})
        self.assertEqual(ler()["kwh_preco"], 0.95)
        S.energia_mudar({"preco": "1,10"})
        self.assertEqual(ler()["kwh_preco"], 1.1)
        S.energia_mudar({"preco": ""})
        self.assertNotIn("kwh_preco", ler())
        # o arquivo do CorrerIA que não dá para gravar não impede de guardar o preço
        with mock.patch.object(S, "publicar_correria", side_effect=OSError("sem a pasta")), mock.patch.object(S, "log") as log:
            S.energia_mudar({"preco": "0,80"})
        self.assertEqual(S.energia_estado()["preco"], 0.8)
        self.assertIn("kWh", str(log.call_args[0][0]))

    def test_ferramenta_e_rotas(self):
        t = S.usar_ferramenta({"nome": "conta_de_luz", "argumentos": {}})["texto"]
        self.assertIn("está desligada", t)
        self.ligar()
        t = S.usar_ferramenta({"nome": "conta_de_luz", "argumentos": {}})["texto"].split("\n")
        self.assertEqual(t[:4], ["Internet, pelo consumo de energia deste mês:", "- Até hoje (dia 16 de 30): 120,0 kWh, R$ 136,80", "- Projeção do mês: 232,3 kWh, R$ 264,77",
                                 "Conta: kWh × R$ 0,9500 + 20%."])
        self.assertEqual(t[4], "O fixo deste mês fica com a projeção até ser pago.")
        with self.assertRaises(LookupError):
            F.chamar("conta_de_luz", {}, dados_base())
        self.assertEqual(F.texto_conta_de_luz({"ligado": True, "ultimo": None, "erro": ""}, {}), "Ainda não há consumo lido neste mês.")
        self.assertIn("já está pago", F.texto_conta_de_luz({"ligado": True, "fixo": "x", "preco": 1, "extra": 0, "erro": "Aviso.",
                                                           "ultimo": {"kwh": 1, "atual": 1, "projetado": 2, "dia": 1, "dias": 30, "kwh_projetado": 2, "pago": True}}, {}))
        from tests.base import Servidor as Srv
        s = Srv(env={"GERENCIA_ENERGIA_MOCK": json.dumps({"medidores": MED, "kwh": 50})})
        self.addCleanup(s.parar)
        e = s.get("/api/energia")[2]
        self.assertEqual((e["ligado"], e["medidores"], e["disponivel"]), (False, MED, True))
        st, _, r = s.post("/api/energia", {"ligado": True})
        self.assertEqual((st, r["erro"]), (400, "Antes de ligar, escolha o fixo, o medidor e o preço do kWh."))


    def test_1_143_1_o_valor_do_mes_travado(self):
        """1.143.1 (o dono: "se a despesa é de luz e tá configurado para sincronizar automaticamente, aqui deve bloquear o
        valor"): o /api/state diz o fixo (energia_auto, só ligada) e o editar_lancamento não muda o valor deste mês dele
        sem o pago."""
        from datetime import date
        self.assertEqual(S.energia_auto(), "")
        self.ligar()
        self.assertEqual(S.energia_auto(), "r-net")
        hoje = date(2026, 11, 16)
        d = S.ler()
        x = self.do_mes()
        for args in ({"id": x["id"], "valor": 99}, {"id": x["id"], "valor": 99, "pago": False}, {"id": "v:r-net:2026-11", "valor": 99}):
            with self.assertRaises(F.ErroFerramenta) as cm:
                F.chamar("editar_lancamento", args, d, hoje=hoje, luz="r-net")
            self.assertIn("vem do consumo de energia", str(cm.exception))
        F.chamar("editar_lancamento", {"id": x["id"], "descricao": "Luz"}, d, hoje=hoje, luz="r-net")  # sem o valor, muda
        # 1.144.1: o mês que vem também (o valor entra pelo consumo quando o mês começa)
        with self.assertRaises(F.ErroFerramenta):
            F.chamar("editar_lancamento", {"id": "v:r-net:2026-12", "valor": 99}, d, hoje=hoje, luz="r-net")
        F.chamar("editar_lancamento", {"id": "v:r-net:2026-12", "valor": 99, "pago": True}, d, hoje=hoje, luz="r-net")  # pago, muda
        t, _ = F.chamar("editar_lancamento", {"id": x["id"], "valor": 201.3, "pago": True}, d, hoje=hoje, luz="r-net")
        self.assertIn("201,30", t)
        F.chamar("editar_lancamento", {"id": x["id"], "valor": 205}, d, hoje=hoje, luz="r-net")  # já pago, muda
        F.chamar("editar_lancamento", {"id": x["id"], "valor": 206, "pago": False}, d, hoje=hoje)  # desligada, muda
        # pelo servidor: o deste mês de verdade
        ym = date.today().strftime("%Y-%m")
        d = S.ler()
        d["lancamentos"].append({"id": "l-mes", "tipo": "despesa", "descricao": "Internet", "valor": 50, "data": ym + "-25", "pago": False,
                                 "recorrencia": "r-net", "competencia": ym})
        S.salvar(d, versao=False)
        with self.assertRaises(F.ErroFerramenta):
            S.usar_ferramenta({"nome": "editar_lancamento", "argumentos": {"id": "l-mes", "valor": 70}})
        S.usar_ferramenta({"nome": "editar_lancamento", "argumentos": {"id": "l-mes", "valor": 70, "pago": True}})
        self.assertEqual(next(l for l in S.ler()["lancamentos"] if l["id"] == "l-mes")["valor"], 70)
        S.energia_mudar({"ligado": False})
        self.assertEqual(S.energia_auto(), "")
        from tests.base import Servidor as Srv
        s = Srv(env={"GERENCIA_ENERGIA_MOCK": json.dumps({"medidores": MED, "kwh": 50})})
        self.addCleanup(s.parar)
        self.assertEqual((s.get("/api/state")[2]["energia_auto"], s.get("/api/rev")[2]["energia_auto"]), ("", ""))


class Real(unittest.TestCase):
    def test_o_consumo_pelas_estatisticas_do_home_assistant(self):
        def responder(c):
            return [{"id": c["id"], "type": "result", "success": True, "result": {"sensor.e": [{"start": 1, "end": 2, "change": 4.5}, {"change": 5.5}]}}]
        ws = WSFalso(responder)
        self.addCleanup(ws.fechar)
        with mock.patch.object(S, "HA_WS", ws.url), mock.patch.object(S, "TOKEN", "token-teste"):
            self.assertEqual(S.energia_kwh("sensor.e", AGORA), 10.0)
        pedido = next(m for m in (json.loads(x[2]) for x in ws.recebido if x[0] == 1) if m.get("type") == "recorder/statistics_during_period")
        self.assertEqual((pedido["statistic_ids"], pedido["period"]), (["sensor.e"], "day"))
        est = [{"entity_id": "sensor.e", "attributes": {"friendly_name": "Medidor", "device_class": "energy", "state_class": "total", "unit_of_measurement": "kWh"}}]
        with mock.patch.object(S, "ha_request", return_value=est):
            self.assertEqual(S.energia_medidores(), [{"id": "sensor.e", "nome": "Medidor"}])
        with mock.patch.object(S, "ha_request", side_effect=S.ErroHA("x")):
            self.assertEqual(S.energia_medidores(), [])
        # 1.133.2: o aparelho e o cômodo, num pedido só (o modelo do Home Assistant)
        pedidos = []

        def ha(metodo, caminho, corpo=None):
            pedidos.append((metodo, caminho, corpo))
            return est if caminho == "/states" else '{"sensor.e": ["Geladeira", "Cozinha"], "ruim": "x"}'
        with mock.patch.object(S, "ha_request", side_effect=ha):
            self.assertEqual(S.energia_medidores(), [{"id": "sensor.e", "nome": "Medidor · Geladeira · Cozinha"}])
        self.assertEqual((pedidos[1][0], pedidos[1][1], pedidos[1][2]["variables"]), ("POST", "/template", {"ids": ["sensor.e"]}))
        self.assertIn("area_name(e)", pedidos[1][2]["template"])
        with mock.patch.object(S, "ha_request", side_effect=lambda m, c, b=None: est if c == "/states" else (_ for _ in ()).throw(S.ErroHA("sem modelo"))):
            self.assertEqual(S.energia_medidores(), [{"id": "sensor.e", "nome": "Medidor"}], "sem o modelo, o nome de sempre")
        with mock.patch.object(S, "ha_request", side_effect=lambda m, c, b=None: est if c == "/states" else {"sensor.e": ["Aparelho", ""]}):
            self.assertEqual(S.energia_medidores(), [{"id": "sensor.e", "nome": "Medidor · Aparelho"}])
        self.assertEqual(S.energia_onde([]), {})
        with mock.patch.object(S, "ENERGIA_MOCK", "ruim"):
            self.assertIsNone(S._energia_mock())
        with mock.patch.object(S, "ENERGIA_MOCK", json.dumps({"medidores": [{"id": "sensor.x", "nome": "X"}, 1], "kwh": 7})):
            self.assertEqual((S.energia_medidores(), S.energia_kwh("sensor.x", AGORA)), ([{"id": "sensor.x", "nome": "X"}], 7))
