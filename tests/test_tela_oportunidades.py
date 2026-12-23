"""Tela: oportunidades de investimento (Mais › Invest) e o aviso no celular (Mais › Configurações › Opções), num
Chromium de verdade, sem servidor (a prévia, com as taxas de exemplo do oportDemo). Confere as famílias com o alvo ao
lado, as melhores taxas, o "No alvo", o equivalente em CDB, a comparação com os seus investimentos, quanto rende (em
destaque), as ofertas dos bancos cadastrados (só com a IA; a página pronta pelo nome ou a do banco), o Conferir agora, o horário com o Testar ao lado e quem recebe, como no ResolvIA, e o toque no aviso.
Os cálculos (equivalente, passaAlvo, compararMeus) são conferidos contra o calc.py em tests/test_tela.py.
Dados inventados (Ana, Beto, Banco Sol, Banco Azul, taxas de exemplo)."""
import unittest

from tests.tela_base import base, BANCOS
from tests.test_tela_mais import TelaMais

INVS = [{"id": "i1", "nome": "CDB Lua 2028", "banco": "b-azul", "valor": 5000, "indexador": "cdi_pct", "taxa": 104, "tipo": "cdb", "data_valor": "2026-11-01", "titular": "meu"},
        {"id": "i2", "nome": "Tesouro IPCA+ 2035", "banco": "b-verde", "valor": 3000, "indexador": "ipca_mais", "taxa": 6.2, "tipo": "tesouro", "data_valor": "2026-11-01", "titular": "meu"},
        {"id": "i3", "nome": "Da Carla", "banco": "b-verde", "valor": 900, "indexador": "cdi_pct", "taxa": 200, "tipo": "cdb", "data_valor": "2026-11-01", "titular": "terceiros", "terceiro": "Carla"}]
PAGINA = "https://www.bancosol.exemplo/investimentos"
INVEST = {"tab": "mais", "maisTela": "invest"}
# o banco com a página de ofertas (na prévia, cada banco com página dá três ofertas inventadas do Banco Sol)
SOL = {"id": "b-sol", "nome": "Banco Sol", "cor": "#FFA23E", "ofertas": PAGINA, "contas": [{"id": "k-sol", "pessoa": "Ana", "cartao": False, "fechamento": 1, "vencimento": 10}]}
OPCOES = {"tab": "mais", "maisTela": "config", "maisAba": "opcoes"}


class TelaOport(TelaMais):
    def abrir_invest(self, sol=False, **aj):
        self.abrir(base(bancos=BANCOS + ([SOL] if sol else []), investimentos=INVS, ajustes=dict({"corrigir": True}, **aj)), ui=INVEST)
        self.pg.wait_for_selector("#oportunidades .op-row")

    def grupo(self, g):
        """[(nome, taxa, o que vem embaixo da taxa, quanto rende perto do seu melhor, no alvo)] de uma família."""
        return self.js("""[...document.querySelectorAll(`#oportunidades .op-grupo[data-grupo="${a}"] .op-row`)].map(r => [
            r.querySelector('.op-t b').textContent, r.querySelector('.op-v b').textContent,
            (r.querySelector('.op-v small') || {}).textContent || '', (r.querySelector('.op-dif') || {}).textContent || '',
            r.classList.contains('passa')])""", g)


class TestCartao(TelaOport):
    def test_as_tres_familias_com_as_melhores_taxas(self):
        self.abrir_invest()
        self.assertEqual(self.texto("#oportunidades h2"), "Oportunidades")
        self.assertEqual(self.textos("#oportunidades .op-grupo-h > b"), ["Pós-fixado", "Prefixado", "IPCA+"])
        self.assertEqual(self.grupo("pos"), [["Tesouro Selic 2031", "Selic + 0,09%", "101,5% do CDI", "R$ 28 a menos que o seu melhor", False],
                                             ["Tesouro Reserva 2036", "Selic", "100,7% do CDI", "R$ 37 a menos que o seu melhor", False]],
                         "perto do seu CDB de 104% (o de terceiros, de 200%, não conta como seu)")
        self.assertEqual(self.grupo("pre"), [["Tesouro Prefixado 2032", "13,71% ao ano", "", "", False],
                                             ["Tesouro Prefixado 2029", "13,42% ao ano", "", "", False]], "sem prefixado seu: sem comparação")
        self.assertEqual([r[0] for r in self.grupo("ipca")], ["Tesouro IPCA+ 2032", "Tesouro IPCA+ 2040", "Tesouro IPCA+ com Juros Semestrais 2045"])
        self.assertTrue(self.grupo("ipca")[0][3].endswith("a mais que o seu melhor"))
        self.assertIn("Tesouro Direto: taxas de hoje", self.texto("#oportunidades .dica-quando"))
        # 1.131.1: com as taxas de hoje, a bolinha verde (a dos Índices de mercado), sem o relógio
        self.assertIn("ok", self.pg.get_attribute("#oportunidades .td-st", "class"))
        self.assertEqual(self.js("getComputedStyle(document.querySelector('#oportunidades .td-st .pt')).backgroundColor"),
                         self.js("(() => { const d = document.createElement('i'); d.style.background = 'var(--good)'; document.querySelector('#oportunidades').append(d); "
                                 "const c = getComputedStyle(d).backgroundColor; d.remove(); return c; })()"))
        self.assertEqual(self.conta("#oportunidades .op-nota"), 0, "1.140.0: sem o «Não é recomendação»")

    def test_alvo_marca_o_que_passou_e_fica_guardado(self):
        self.abrir_invest(op_ipca=6.88)
        self.assertEqual([r[4] for r in self.grupo("ipca")], [True, True, False], "igual ao alvo também passa")
        self.assertEqual(self.pg.input_value('[data-op-alvo="op_ipca"]'), "6,88")
        self.pg.fill('[data-op-alvo="op_pre"]', "13,5")
        self.pg.locator('[data-op-alvo="op_pre"]').dispatch_event("change")
        self.esperar()
        self.assertEqual(self.dados()["ajustes"]["op_pre"], 13.5)
        self.assertEqual([r[4] for r in self.grupo("pre")], [True, False])
        self.assertEqual(self.esperar_aviso("Alvo salvo"), "Alvo salvo")
        self.pg.fill('[data-op-alvo="op_pre"]', "")
        self.pg.locator('[data-op-alvo="op_pre"]').dispatch_event("change")
        self.esperar()
        self.assertIsNone(self.dados()["ajustes"]["op_pre"], "vazio: sem alvo")

    def test_alvo_fora_do_que_faz_sentido_volta(self):
        self.abrir_invest(op_cdi=110)
        self.pg.fill('[data-op-alvo="op_cdi"]', "900")
        self.pg.locator('[data-op-alvo="op_cdi"]').dispatch_event("change")
        self.assertEqual(self.esperar_aviso("Use um número"), "Use um número de 50 a 300.")
        self.assertEqual((self.pg.input_value('[data-op-alvo="op_cdi"]'), self.dados()["ajustes"]["op_cdi"]), ("110", 110))
        self.pg.fill('[data-op-alvo="op_cdi"]', "abc")
        self.pg.locator('[data-op-alvo="op_cdi"]').dispatch_event("change")
        self.assertEqual(self.dados()["ajustes"]["op_cdi"], 110)

    def test_ver_mais_e_ver_menos(self):
        self.abrir_invest()
        self.assertEqual(self.conta("#oportunidades .op-todas"), 0, "nenhuma família com mais de 3")
        self.abrir_invest(sol=True)
        self.assertEqual(self.texto("#oportunidades .op-todas"), "Ver mais 2")
        self.clicar('#oportunidades [data-a="op-todas"]')
        self.assertEqual(len(self.grupo("pos")), 5)
        self.assertEqual(self.texto("#oportunidades .op-todas"), "Ver menos")

    def test_1_131_os_grupos_fecham_com_abrir_e_fechar_tudo(self):
        # o dono: os grupos das Oportunidades fecham, com o Abrir tudo e o Fechar tudo
        self.abrir_invest()
        self.assertEqual(self.textos("#oportunidades .op-grupo-h > span"), ["2 ofertas", "2 ofertas", "3 ofertas"])
        self.clicar('#oportunidades [data-a="op-grupo"][data-v="pre"]')
        self.assertEqual(self.grupo("pre"), [], "fechado, sem as linhas")
        self.assertEqual(self.pg.get_attribute('#oportunidades [data-v="pre"]', "aria-expanded"), "false")
        self.assertEqual(len(self.grupo("pos")), 2, "os outros continuam abertos")
        # 1.157.0: o Abrir tudo no título do cartão, à direita (numa tela estreita, só o ícone: o nome no aria-label)
        self.assertEqual(self.conta("#oportunidades > .mais-head > .dobrar-tudo.dt-rot"), 1)
        self.assertEqual(self.pg.get_attribute("#oportunidades .dobrar-tudo", "aria-label"), "Fechar tudo")
        self.clicar("#oportunidades .dobrar-tudo")
        self.pg.wait_for_function("document.querySelectorAll('#oportunidades .op-row').length === 0")
        self.assertEqual(self.pg.get_attribute("#oportunidades .dobrar-tudo", "aria-label"), "Abrir tudo")
        self.assertEqual(self.js("document.querySelector('#oportunidades').classList.contains('fechada')"), False, "o toque no botão não fecha o cartão")
        self.clicar("#oportunidades .dobrar-tudo")
        self.pg.wait_for_function("document.querySelectorAll('#oportunidades .op-grupo.fechado').length === 0")
        self.assertEqual(len(self.grupo("ipca")), 3)

    def test_1_131_o_x_tira_o_alvo(self):
        # o dono: um X para limpar o alvo
        self.abrir_invest(op_pre=13.5)
        self.assertEqual(self.conta('#oportunidades .op-alvo-x'), 1, "só no grupo com alvo")
        self.clicar('#oportunidades [data-a="op-alvo-limpar"][data-k="op_pre"]')
        self.esperar()
        self.assertIsNone(self.dados()["ajustes"]["op_pre"])
        self.assertEqual(self.esperar_aviso("Alvo tirado"), "Alvo tirado")
        self.assertEqual(self.conta('#oportunidades .op-alvo-x'), 0)
        self.assertEqual(self.pg.input_value('[data-op-alvo="op_pre"]'), "")

    def test_ofertas_das_paginas_com_o_equivalente_em_cdb(self):
        self.abrir_invest(sol=True, op_cdi=110)
        pos = self.grupo("pos")
        self.assertEqual(pos[0][:3] + pos[0][4:], ["CDB Banco Sol", "118% do CDI", "", True])
        self.assertTrue(pos[0][3].endswith("a mais que o seu melhor"))
        self.assertEqual(pos[1][:3], ["LCA Banco Sol", "94% do CDI", "como CDB de 113,9%"], "isenta: a LCA de 94% vale um CDB de 113,9% (IR de 17,5% até o vencimento)")
        self.assertIn("bancosol.exemplo · vence 06/11/2028", self.linha("#oportunidades .op-row", "CDB Banco Sol"))
        self.assertEqual(self.texto("#oportunidades .op-bancos"), "Ofertas dos seus bancos: Banco Sol (3 ofertas).")
        self.assertEqual(self.texto("#oportunidades .op-sem"), "Sem página de ofertas: Banco Azul, Banco Verde.")
        cx = self.grupo("pos")[2]
        self.assertEqual(cx[:2], ["Caixinha (Banco Sol)", "112% do CDI"])
        self.assertIn("liquidez diária · clientes Sol Mais", self.linha("#oportunidades .op-row", "Caixinha"), "a condição da taxa")

    def busca(self, status="ok", ofertas=True):
        """1.141.0: o que o servidor devolve com a busca na internet (a prévia não busca: o teste põe na resposta)."""
        self.js("""(T.api._oport0 = T.api._oport0 || T.api.oportunidades, T.api.oportunidades = async () => { const r = T.oportDemo();
            if (a.ofertas) r.ofertas.push({ id: 'of:busca1', nome: 'CDB Banco Lua', origem: 'busca', fonte: 'noticias.exemplo', url: 'https://noticias.exemplo/vitrine',
              produto: 'cdb', emissor: 'Banco Lua', banco: 'Banco Azul', indexador: 'cdi_pct', taxa: 121, isento: false, vencimento: '2028-12-01',
              liquidez: 'vencimento', minimo: 1000, data: '2026-11-01', trecho: 'CDB Banco Lua 121% do CDI' });
            r.busca = { status: a.status, em: new Date().toISOString(), bancos: [{ banco: 'Banco Azul', ofertas: a.ofertas ? 1 : 0 }, { banco: 'Banco Verde', ofertas: 0 }] };
            return r; }, true)""", {"status": status, "ofertas": ofertas})
        self.addCleanup(lambda: self.js("(T.api.oportunidades = T.api._oport0, true)"))

    def test_1_141_ofertas_pela_busca_na_internet(self):
        """1.141.0 (o dono: "se você encontra aqui, pq não encontra dentro do APP?"): os bancos sem página vão para a busca
        na internet; a linha diz quantas cada um teve, e a oferta diz de qual banco e onde foi vista."""
        self.busca()
        self.abrir_invest()
        self.assertEqual(self.texto("#oportunidades .op-busca"), "Pela busca na internet: Banco Azul (1 oferta), Banco Verde (nenhuma oferta).")
        self.assertEqual(self.conta("#oportunidades .op-sem"), 0, "no lugar do Sem página de ofertas")
        self.assertEqual(self.grupo("pos")[0][:2], ["CDB Banco Lua", "121% do CDI"])
        self.assertIn("Banco Azul · vista em noticias.exemplo, 01/11/2026 · vence 01/12/2028", self.linha("#oportunidades .op-row", "CDB Banco Lua"))
        self.clicar('#oportunidades .op-busca [data-a="banco"]')
        self.assertEqual(self.folha(), "Editar banco", "o nome abre o banco")
        self.voltar()

    def test_1_141_a_busca_que_nao_deu(self):
        for st, frase in (("sem_busca", "A IA Para pesquisar na internet não busca na web: escolha outra em Configurações › Integrações."),
                          ("erro_ia", "A IA não respondeu."), ("nao_confere", "As taxas achadas não bateram com as páginas."), ("sem_ofertas", "Nenhuma oferta achada.")):
            self.busca(st, False)
            self.abrir_invest()
            self.assertEqual(self.texto("#oportunidades .op-busca"), "Pela busca na internet: Banco Azul, Banco Verde. " + frase)
            self.assertEqual("erro" in self.pg.get_attribute("#oportunidades .op-busca", "class"), st in ("sem_busca", "erro_ia"))
        self.busca("pendente", False)
        self.abrir_invest()
        self.assertEqual(self.texto("#oportunidades .op-busca"), "Pela busca na internet: Banco Azul, Banco Verde.")

    def test_sem_alvo_vale_o_que_rende_mais_que_os_seus(self):
        self.abrir_invest(sol=True)
        pos = self.grupo("pos")
        self.assertEqual([(r[0], r[4]) for r in pos], [("CDB Banco Sol", True), ("LCA Banco Sol", True), ("Caixinha (Banco Sol)", True)],
                         "acima do seu CDB de 104%")
        self.assertIn("Melhor que os seus", self.linha("#oportunidades .op-row.passa", "CDB Banco Sol"))
        self.assertEqual([r[4] for r in self.grupo("ipca")], [True, True, True], "acima do seu IPCA + 6,20%")
        self.assertEqual([r[4] for r in self.grupo("pre")], [False, False], "sem prefixado seu: nada")
        self.assertIn("Sem alvo, vale o que render mais que os seus.", self.texto("#oportunidades .painel-lead"))

    def test_as_ofertas_vem_dos_bancos(self):
        nubank = {"id": "b-nu", "nome": "Nubank", "cor": "#8A05BE", "contas": [{"id": "k-nu", "pessoa": "Ana", "cartao": False, "fechamento": 1, "vencimento": 10}]}
        self.abrir(base(bancos=[nubank, BANCOS[0]], investimentos=INVS, ajustes={"corrigir": True}), ui=INVEST)
        self.pg.wait_for_selector("#oportunidades .op-row")
        self.assertEqual(self.conta("#op-url, #oportunidades .op-sug, #oportunidades .op-pag"), 0, "sem lista de páginas para pôr à mão")
        self.assertEqual(self.texto("#oportunidades .op-bancos"), "Ofertas dos seus bancos: Nubank (3 ofertas).", "a página pronta do Nubank, pelo nome")
        self.assertEqual(self.texto("#oportunidades .op-sem"), "Sem página de ofertas: Banco Azul.")
        self.assertTrue(self.texto("#oportunidades .painel-lead").startswith("Taxas de hoje do Tesouro Direto e dos seus bancos, perto"))
        # o banco sem página abre o formulário dele, com o campo da página
        self.clicar('#oportunidades .op-sem [data-a="banco"]')
        self.assertEqual(self.folha(), "Editar banco")
        self.assertEqual(self.pg.get_attribute("#b-ofertas", "placeholder"), "https://…")
        self.preencher("#b-ofertas", "não é endereço")
        self.clicar('#folhas [data-a="b-salvar"]:not([data-mais])')
        self.assertEqual(self.texto("#folhas .campo .msg-erro"), "Use o endereço da página, começando com https://")
        self.preencher("#b-ofertas", "bancoazul.exemplo/cdb")
        self.clicar('#folhas [data-a="b-salvar"]:not([data-mais])')
        self.esperar()
        self.assertIsNone(self.folha())
        self.assertEqual(self.dados()["bancos"][1]["ofertas"], "https://bancoazul.exemplo/cdb", "o https:// entra sozinho")
        self.pg.wait_for_function("() => (document.querySelector('#oportunidades .op-bancos') || {}).textContent.includes('Banco Azul (3')")
        self.assertEqual(self.texto("#oportunidades .op-bancos"), "Ofertas dos seus bancos: Nubank (3 ofertas), Banco Azul (3 ofertas).")
        self.assertEqual(self.conta("#oportunidades .op-sem"), 0)
        # no Nubank, a página é a pronta
        self.js("(T.abrirBanco('b-nu'), true)")
        self.assertEqual(self.pg.get_attribute("#b-ofertas", "placeholder"), "Automática: nubank.com.br")
        self.voltar()
        self.abrir(base(bancos=[nubank], ajustes={"corrigir": True, "ia": False}), ui={"tab": "mais", "maisTela": "bancos"})
        self.js("(T.abrirBanco('b-nu'), true)")
        self.assertEqual(self.conta("#b-ofertas"), 0, "sem a IA, sem o campo")

    def test_igual_ao_servidor(self):
        import oportunidades as O  # o tela_base põe gerencia/app no caminho
        nomes = ["Nubank", "Nu", "NuBank Ultravioleta", "Banco Inter", "inter", "Mercado Pago", "PagSeguro", "Pag Bank", "Interamericano", "Banco Coral", "Nuvem", ""]
        self.abrir_invest()
        self.assertEqual(self.js("a.map(n => T.paginaPronta(n))", nomes), [O.pagina_pronta(n) for n in nomes])
        d = {"bancos": [{"id": "b1", "nome": "Nubank"}, {"id": "b2", "nome": "Banco Coral", "ofertas": "https://bancocoral.exemplo/cdb"}, {"id": "b3", "nome": "Banco Lua"},
                        {"id": "b4", "nome": "Nu Pagamentos"}, {"id": "b5", "nome": "Inter", "ofertas": "ftp://inter.co"}, {"id": "b6", "nome": " "}]}
        js = self.js("T.paginasDosBancos(a)", d)
        py = O.paginas_dos_bancos(d)
        self.assertEqual((js["paginas"], [b["nome"] for b in js["sem"]]), py)

    def test_quanto_rende_e_o_nivel_no_banco_da_oferta(self):
        bancos = [dict(BANCOS[0]), {"id": "b-sol", "nome": "Banco Sol", "cor": "#FFA23E", "ofertas": PAGINA, "contas": [
            {"id": "k-sol", "pessoa": "Ana", "cartao": False, "fechamento": 1, "vencimento": 10, "meta_nivel": "Black", "meta_valor": 50000}]}]
        self.abrir(base(bancos=bancos, investimentos=INVS, ajustes={"corrigir": True}), ui=INVEST)
        self.pg.wait_for_selector("#oportunidades .op-row")
        self.assertEqual(self.pg.input_value("[data-op-simular]"), "10.000")
        cdb = self.linha("#oportunidades .op-row", "CDB Banco Sol")
        # 118% do CDI de 13,65% = 16,107% ao ano; menos 17,5% de IR = R$ 1.329 em 1 ano; o seu CDB de 104% renderia R$ 1.171
        self.assertEqual(self.js("[...document.querySelectorAll('#oportunidades .op-row')].filter(r => r.textContent.includes('CDB Banco Sol')).map(r => [...r.querySelectorAll('.op-ganho > *')].map(e => [e.textContent, e.className]))[0]"),
                         [["+R$ 1.329", ""], ["em 1 ano com R$ 10 mil", ""], ["R$ 158 a mais que o seu melhor", "op-dif mais"]],
                         "o rendimento em destaque; a diferença para o seu melhor embaixo, em verde quando é a mais")
        self.assertEqual(self.js("(() => { const r = [...document.querySelectorAll('#oportunidades .op-row')].find(r => r.textContent.includes('CDB Banco Sol')); "
                                 "const g = r.querySelector('.op-ganho'), b = g.querySelector('b'); return [Math.round(g.getBoundingClientRect().width) === Math.round(r.getBoundingClientRect().width), "
                                 "getComputedStyle(b).color === getComputedStyle(r.querySelector('.op-dif')).color, getComputedStyle(b).color !== getComputedStyle(g.querySelector('span')).color]; })()"),
                         [True, True, True], "na largura toda da linha, na cor de destaque")
        self.assertEqual(self.js("[...document.querySelectorAll('#oportunidades .op-dif')].map(e => e.textContent.includes('a mais') === e.classList.contains('mais'))"
                                 ".every(Boolean)"), True, "em verde só o que rende a mais")
        self.assertIn("Faltam R$ 50 mil para o Black no Banco Sol", cdb, "a oferta é do banco onde você tem uma meta de nível")
        self.assertNotIn("Faltam", self.linha("#oportunidades .op-row", "Tesouro Prefixado 2032"), "no Tesouro, não")
        self.pg.fill("[data-op-simular]", "50.000")
        self.pg.locator("[data-op-simular]").dispatch_event("change")
        self.esperar()
        self.assertEqual(self.dados()["ajustes"]["op_simular"], 50000)
        self.assertIn("+R$ 6.644 em 1 ano com R$ 50 mil", self.linha("#oportunidades .op-row", "CDB Banco Sol"))
        self.pg.fill("[data-op-simular]", "5")
        self.pg.locator("[data-op-simular]").dispatch_event("change")
        self.assertEqual(self.esperar_aviso("Use um valor"), "Use um valor a partir de R$ 100.")
        self.assertEqual(self.dados()["ajustes"]["op_simular"], 50000)

    def test_com_a_ia_desligada_so_o_tesouro(self):
        self.abrir_invest(sol=True, ia=False)
        self.assertEqual(self.conta("#oportunidades .op-bancos, #oportunidades .op-sem"), 0)
        self.assertNotIn("Banco Sol", self.texto("#oportunidades"))
        self.assertTrue(self.texto("#oportunidades .painel-lead").startswith("Taxas de hoje do Tesouro Direto, perto"))


class TestPaginas(TelaOport):
    def test_conferir_agora_busca_tudo(self):
        self.abrir_invest()
        self.js("(window.__f = [], true)")
        self.trocar_api("oportConferir", "async f => { window.__f.push(f); return T.oportDemo(); }".replace("T.", "window.GERENCIA_TESTE."))
        self.clicar('#oportunidades [data-a="op-conferir"]')
        self.pg.wait_for_function("() => window.__f.length === 1")
        self.assertEqual(self.js("window.__f"), [True])
        self.trocar_api("oportunidades", "async () => ({ titulos: [], ofertas: [], paginas: [], tesouro: { erro: 'Não consegui ler as taxas do Tesouro Direto.', dia: '2026-10-30' }, conferindo: false })")
        self.js("(T.S.oport = undefined, T.render(), true)")
        self.pg.wait_for_function("() => (document.querySelector('#oportunidades .dica-quando') || {}).textContent.includes('Não consegui')")
        self.assertEqual(self.texto("#oportunidades .dica-quando"), "Não consegui ler as taxas do Tesouro Direto. Taxas de 30/10/2026.")
        self.assertIn("erro", self.pg.get_attribute("#oportunidades .dica-quando", "class"))
        self.assertEqual(self.js("document.querySelectorAll('#oportunidades .td-st .pt').length"), 0, "no erro, o alerta no lugar da bolinha")


    def test_1_164_conferindo_o_banco_da_vez(self):
        """1.164.0 (o dono: "Pq não mostra igual no pesquisas com ia, qual app está verificando e o que falta para acabar?"):
        conferindo, o passo da vez (o Tesouro, um banco, a busca), «2 de 3» e a barra, antes do Conferir agora."""
        self.abrir_invest()
        self.trocar_api("oportunidades", "async () => Object.assign(window.GERENCIA_TESTE.oportDemo(), { conferindo: true, progresso: { atual: 'Banco Sol', feitos: 1, total: 3 } })")
        self.js("(T.S.oport = undefined, T.render(), true)")
        self.pg.wait_for_function("() => !!document.querySelector('#oportunidades .conf-prog')")
        r = self.js("""(() => { const p = document.querySelector('#oportunidades .conf-prog'); return [p.querySelector('p').textContent, p.querySelector('.prog').getAttribute('aria-valuenow'),
            p.nextElementSibling && p.nextElementSibling.dataset.a]; })()""")
        self.assertEqual([" ".join(r[0].split())] + r[1:], ["Conferindo Banco Sol · 2 de 3", "33", "op-conferir"])


class TestOportunidadesDesligadas(TelaOport):
    """1.167.0 (o dono, na revisão das configurações: «Sim, todos»): Buscar as oportunidades, nas Opções, desliga o
    cartão do Invest, o aviso no celular e as assinaturas em promoção."""
    def test_desligar_some_do_invest_e_do_aviso(self):
        self.abrir(base(bancos=BANCOS, ajustes={"op_aviso": True}), ui=OPCOES)
        self.assertIn("Buscar as oportunidades", self.texto("#op-oport"))
        self.assertEqual(self.conta('#op-oport [data-k="op_aviso"]'), 1)
        self.assertEqual(self.conta("#op-oport [data-op-hora]"), 1)
        self.clicar('#op-oport [data-a="ajuste"][data-k="oportunidades"]')
        self.esperar()
        self.assertFalse(self.dados()["ajustes"]["oportunidades"])
        self.assertEqual(self.conta('#op-oport [data-k="op_aviso"]'), 0, "o aviso some junto")
        self.assertEqual(self.conta("#op-oport [data-op-hora]"), 0)
        self.ir_mais("invest")
        self.assertEqual(self.conta("#oportunidades"), 0, "o cartão sai do Invest")
        self.assertEqual(self.conta("#indices"), 1)

    def test_sem_a_ia_so_o_tesouro(self):
        self.abrir(base(bancos=BANCOS, ajustes={"ia": False}), ui=OPCOES)
        t = self.texto('#op-oport')
        self.assertIn("As taxas do Tesouro Direto, com o app aberto", t)
        self.assertNotIn("assinaturas em promoção, com", t)


class TestAvisoNoCelular(TelaOport):
    def test_ligar_comeca_com_quem_esta_usando(self):
        self.abrir(base(bancos=BANCOS), ui=OPCOES)
        self.assertEqual(self.texto("#op-oport h2"), "Oportunidades")
        self.assertIn("As oportunidades que passam, no horário.", self.texto("#op-oport"))
        self.assertEqual(self.conta("#op-hora"), 0)
        self.clicar('#op-oport [data-a="ajuste"][data-k="op_aviso"]')
        self.esperar()
        self.pg.wait_for_function("() => (window.GERENCIA_TESTE.S.d.ajustes.op_para || []).length === 1")
        a = self.dados()["ajustes"]
        self.assertEqual((a["op_aviso"], a["op_para"]), (True, ["person.ana"]))
        self.pg.wait_for_selector("#op-oport .quem-p")
        self.assertEqual(self.pg.input_value("#op-hora"), "10:00")
        self.assertEqual(self.texto('#op-oport [data-a="op-testar"]'), "Testar no meu celular", "o mesmo nome dos outros avisos (padrão da família)")
        self.assertEqual(self.js("[...document.querySelectorAll('#op-oport .op-hora-l > div > label')].map(l => l.textContent)"), ["Horário", "A cada"], "lado a lado")
        # 1.71.2: o que a seção faz fica no começo dela (antes, uma nota no fim do aviso)
        self.assertEqual(" ".join(self.texto("#op-oport .painel-lead").split()), "Avisa quando um investimento chega ao alvo ou, sem alvo, rende mais que os seus, e as assinaturas em promoção. Os alvos ficam em Mais › Índices e oportunidades.")
        self.assertEqual(self.conta("#op-oport .sub-box .nota"), 0, "sem a nota no quadro do aviso")
        self.assertEqual(self.pg.input_value("#op-dias"), "1")

    def test_horario_quem_recebe_e_testar(self):
        self.abrir(base(bancos=BANCOS, ajustes={"op_aviso": True, "op_para": ["person.ana"], "op_cdi": 120}), ui=OPCOES)
        self.pg.wait_for_selector("#op-oport .quem-p")
        self.pg.fill("#op-dias", "3")
        self.pg.locator("#op-dias").dispatch_event("change")
        self.esperar()
        self.assertEqual(self.dados()["ajustes"]["op_dias"], 3)
        self.assertIn("As oportunidades que passam, a cada 3 dias, no horário.", self.texto("#op-oport"))
        self.assertEqual(self.texto("#op-oport .op-dias > span"), "dias")
        self.pg.fill("#op-dias", "90")
        self.pg.locator("#op-dias").dispatch_event("change")
        self.assertEqual(self.esperar_aviso("Use de 1"), "Use de 1 a 30 dias.")
        self.assertEqual((self.pg.input_value("#op-dias"), self.dados()["ajustes"]["op_dias"]), ("3", 3))
        # (era um campo de hora do celular, com AM/PM; agora é a caixa de seleção do app, de meia em meia hora)
        self.assertEqual(self.js("document.querySelector('#op-hora').tagName"), "SELECT")
        self.assertEqual(self.js("[...document.querySelector('#op-hora').options].map(o => o.value).slice(0, 3)"), ["00:00", "00:30", "01:00"])
        self.pg.select_option("#op-hora", "08:30")
        self.esperar()
        self.assertEqual(self.dados()["ajustes"]["op_hora"], "08:30")
        self.clicar('#op-oport [data-a="aviso-pessoa"][data-v="person.beto"]')
        self.esperar()
        self.assertEqual(self.dados()["ajustes"]["op_para"], ["person.ana", "person.beto"])
        # os botões das pessoas e o A cada do mesmo tamanho (o A cada, do tamanho do Horário)
        self.assertEqual(len(set(self.js("[...document.querySelectorAll('#op-oport .quem-p')].map(b => Math.round(b.getBoundingClientRect().width))"))), 1)
        self.assertEqual(self.js("Math.round(document.querySelector('#op-dias').closest('.op-dias').getBoundingClientRect().width) === Math.round(document.querySelector('#op-hora').getBoundingClientRect().width)"), True)
        self.clicar('#op-oport [data-a="op-testar"]')
        self.assertEqual(self.esperar_aviso("prévia"), "Na prévia o aviso não é enviado.")
        self.trocar_api("oportTestar", "async () => ({ enviados: 1, passam: 0 })")
        self.clicar('#op-oport [data-a="op-testar"]')
        self.assertEqual(self.esperar_aviso("celular"), "Aviso enviado para o seu celular (nada no alvo agora).")

    def test_escolher_o_alvo_leva_para_mais_invest(self):
        self.abrir(base(bancos=BANCOS, ajustes={"op_aviso": True, "op_para": ["person.ana"]}), ui=OPCOES)
        self.clicar('#op-oport [data-a="tab"][data-ancora="oportunidades"]')
        self.assertEqual(self.js("[T.S.ui.tab, T.S.ui.maisTela]"), ["mais", "invest"])
        self.pg.wait_for_selector("#oportunidades")

    def test_o_toque_no_aviso_abre_as_oportunidades(self):
        self.abrir(base(bancos=BANCOS), ui={"tab": "inicio"})
        self.js("(T.ROTA_HA = '/oportunidades', T.irRotaHA(), true)")
        self.assertEqual(self.js("[T.S.ui.tab, T.S.ui.maisTela]"), ["mais", "invest"])
        self.pg.wait_for_selector("#oportunidades")
        self.js("(T.ROTA_HA = '/outra', T.irRotaHA(), true)")
        self.assertEqual(self.js("T.S.ui.maisTela"), "invest", "outro caminho não muda nada")
        # 1.61.0: os avisos do GerencIA no Agora do CronologIA abrem o Início ou os Benefícios
        self.js("(T.ROTA_HA = '/beneficios', T.irRotaHA(), true)")
        self.assertEqual(self.js("[T.S.ui.tab, T.S.ui.maisTela]"), ["mais", "beneficios"])
        self.js("(T.ROTA_HA = '/agora', T.irRotaHA(), true)")
        self.assertEqual(self.js("[T.S.ui.tab, T.S.ui.maisTela]"), ["inicio", ""])

    def test_cada_caminho_do_painel_fecha_a_janela_e_abre_a_sua_tela(self):
        """O caminho que chega pelo painel (o toque num aviso, a aba nova da barra lateral) fecha a janela aberta e abre a
        tela dele; /banco/<id> e /pessoa/<nome> abrem a carteira só com o que é daquele banco ou daquela pessoa."""
        invs = [{"id": "i1", "nome": "CDB Azul", "banco": "b-azul", "tipo": "cdb", "valor": 1000, "data_valor": "2026-11-02",
                 "indexador": "parado", "taxa": 0, "liquidez": "diaria", "titular": "meu"},
                {"id": "i2", "nome": "Poupança do Beto", "banco": "b-verde", "tipo": "poupanca", "valor": 500, "data_valor": "2026-11-02",
                 "indexador": "parado", "taxa": 0, "liquidez": "diaria", "titular": "terceiros", "terceiro": "Beto"}]
        self.abrir(base(bancos=BANCOS, investimentos=invs), ui={"tab": "inicio"})
        nomes = lambda: self.textos('#app .inv:not(.inv-ro) .inv-nome')  # noqa: E731
        ir = self.ir_caminho
        # as telas de Mais (sem janela aberta: com ela, veja o teste abaixo)
        self.assertEqual(ir("/relatorio", janela=False), ["mais", "relatorio"])
        self.assertEqual(ir("/relatorio-oportunidades", janela=False), ["mais", "relatorio"])  # 1.143.0; 1.145.0: a aba do Relatório
        self.assertEqual(self.js("T.S.ui.relAba"), "ob")
        self.assertEqual(ir("/relatorio", janela=False), ["mais", "relatorio"])
        self.assertEqual(self.js("T.S.ui.relAba"), "patrimonio", "o /relatorio abre o de patrimônio")
        self.assertEqual(ir("/promocoes", janela=False), ["mais", "beneficios"])
        # as outras, com uma janela aberta
        self.assertEqual(ir("/caixa"), ["caixa", ""])
        self.assertEqual(ir("/mais"), ["mais", ""])
        self.assertEqual(ir("/agora"), ["inicio", ""])
        self.assertEqual(ir("/investimentos"), ["investimentos", ""])
        self.assertEqual(sorted(nomes()), ["CDB Azul", "Poupança do Beto"])
        self.assertEqual(ir("/banco/b-azul"), ["investimentos", ""])
        self.assertEqual(nomes(), ["CDB Azul"], "só o do Banco Azul")
        self.assertEqual(ir("/pessoa/Beto"), ["investimentos", ""])
        self.assertEqual(nomes(), ["Poupança do Beto"], "só o do Beto")
        self.assertEqual(ir("/buscar"), ["investimentos", ""])
        self.assertEqual(sorted(nomes()), ["CDB Azul", "Poupança do Beto"], "o Buscar procura em todos")
        # um nome com % que não decodifica fica como veio (nenhum investimento dessa pessoa)
        self.assertEqual(ir("/pessoa/Ana%"), ["investimentos", ""])
        self.assertEqual(self.js("[T.S.ui.filtro, T.S.ui.pessoa]"), ["terc", "Ana%"])
        self.assertEqual(nomes(), [])

    def ir_caminho(self, caminho, janela=True):
        """O caminho chega pelo painel (com uma janela aberta, o Adicionar, se janela); devolve [aba, tela de Mais]."""
        if janela:
            self.clicar('#nav [data-a="novo"]')
            self.assertIsNotNone(self.folha(), caminho)
        self.js("(T.ROTA_HA = a, T.irRotaHA(), true)", caminho)
        self.esperar()
        self.pg.wait_for_timeout(100)  # o Voltar que fecha a janela chega depois
        self.esperar()
        self.assertIsNone(self.folha(), caminho + ": nenhuma janela aberta")
        return self.js("[T.S.ui.tab, T.S.ui.maisTela]")

    def test_caminho_de_uma_tela_de_mais_com_uma_janela_aberta(self):
        """1.120.1 (era bug): com uma janela aberta, o caminho de uma tela de Mais fecha a janela e fica na tela; antes, o
        Voltar da janela chegava depois do pushState da tela e o popstate devolvia a pessoa para o Agora."""
        self.abrir(base(bancos=BANCOS), ui={"tab": "inicio"})
        for caminho, tela in (("/oportunidades", "invest"), ("/beneficios", "beneficios"), ("/relatorio", "relatorio"),
                              ("/relatorio-oportunidades", "relatorio")):
            self.ir("inicio")
            self.assertEqual(self.ir_caminho(caminho), ["mais", tela], caminho)
            self.pg.wait_for_timeout(300)
            self.assertEqual(self.js("[T.S.ui.tab, T.S.ui.maisTela, history.state && history.state.tela]"), ["mais", tela, tela],
                             caminho + ": a tela continua, com a entrada dela no histórico")
        self.voltar()
        self.assertEqual(self.js("T.S.ui.maisTela"), "", "o Voltar do celular sai da tela de Mais")

    def test_menu_mais_fala_das_oportunidades(self):
        self.abrir(base(bancos=BANCOS), ui={"tab": "mais"})
        self.assertEqual(self.linha(".menu-row", "Índices"), "Índices e oportunidades O CDI e a Selic, onde investir e como economizar.")


if __name__ == "__main__":
    unittest.main()


class TestCamposIguais1140(TelaOport):
    """1.140.0 (o dono: "deixa os campos com mesmo tamanho"): o Simular com e o Alvo de cada família com a mesma largura,
    com ou sem alvo (o X dentro do campo), no celular estreito, no de sempre e no computador, sem passar do cartão."""
    def medir(self):
        return self.js("""(() => { const card = document.querySelector('#oportunidades').getBoundingClientRect();
          return [...document.querySelectorAll('#oportunidades .op-sim .pref, #oportunidades .op-alvo .pref')].map(p => {
            const r = p.getBoundingClientRect(), i = p.querySelector('input');
            return [Math.round(r.width), r.left >= card.left - 0.5 && r.right <= card.right + 0.5, i.scrollWidth <= i.clientWidth + 1, Math.round(r.right)]; }); })()""")

    def test_mesma_largura(self):
        for w in (320, 390, 1280):
            self.pg.set_viewport_size({"width": w, "height": 900})
            self.addCleanup(lambda: self.pg.set_viewport_size({"width": self.LARGURA, "height": self.ALTURA}))
            for aj in ({}, {"op_cdi": 105.5, "op_pre": 13.25, "op_ipca": 6.88}):
                self.abrir_invest(**aj)
                m = self.medir()
                self.assertEqual(len(m), 4, "o Simular com e os três alvos")
                self.assertEqual(len({x[0] for x in m}), 1, f"{w}px {aj}: todos do mesmo tamanho ({m})")
                self.assertTrue(all(x[1] for x in m), f"{w}px {aj}: nenhum passa do cartão ({m})")
                self.assertTrue(all(x[2] for x in m), f"{w}px {aj}: o número cabe no campo ({m})")
                self.assertEqual(len({x[3] for x in m}), 1, f"{w}px {aj}: um embaixo do outro, à direita ({m})")
                # 1.142.0 (o dono: "coloca o simular com lá na direita também, igual o de baixo"): o nome junto do campo
                g = self.js("""(() => { const s = document.querySelector('#oportunidades .op-sim'), n = s.querySelector('span').getBoundingClientRect(),
                  p = s.querySelector('.pref').getBoundingClientRect(), c = document.querySelector('#oportunidades').getBoundingClientRect();
                  return [Math.round(p.left - n.right), Math.round(n.left - c.left), Math.round(n.top + n.height / 2 - (p.top + p.height / 2))]; })()""")
                self.assertTrue(6 <= g[0] <= 14, f"{w}px: o Simular com logo antes do campo ({g})")
                if w > 320:
                    self.assertGreater(g[1], 60, f"{w}px: longe da esquerda do cartão ({g})")
                self.assertLessEqual(abs(g[2]), 1, f"{w}px: na altura do campo ({g})")
