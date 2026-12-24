"""Tela: Benefícios (Mais › Benefícios), num Chromium de verdade, sem servidor (a prévia). Confere o cadastro (nome, de
onde vem, quantidade, saldo ou vantagem, renova, desde e vale até), o Usei (a quantidade desconta 1; o saldo pergunta
quanto), o período que renova, os usos do período, a origem que acabou (fixo ou conta), os avisos do Início, o menu e a
contagem nos fixos e nos bancos. O relógio fica em 02/11/2026. Dados inventados (Ana, Banco Azul, Plano Sol)."""
import unittest

from tests.tela_base import base, BANCOS
from tests.test_tela_mais import TelaMais

FIXO = {"id": "r-sol", "tipo": "despesa", "descricao": "Plano Sol", "valor": 110, "dia": 5, "freq": "mensal", "inicio": "2026-01", "categoria": "c-assinaturas"}
VIP = {"id": "bn-vip", "nome": "Sala VIP", "origem": "conta:k-ana", "tipo": "contagem", "total": 6, "renova": "ano", "desde": "2026-03-15",
       "usos": [{"id": "u1", "data": "2026-04-10", "qtd": 1}, {"id": "u0", "data": "2026-01-10", "qtd": 1}]}
CREDITO = {"id": "bn-cred", "nome": "Créditos de uso", "origem": "fixo:r-sol", "tipo": "saldo", "total": 100, "moeda": "USD", "renova": "mes", "desde": "2026-01-20",
           "usos": [{"id": "u2", "data": "2026-10-25", "qtd": 30}]}
SEGURO = {"id": "bn-seg", "nome": "Seguro viagem", "origem": "conta:k-ana", "tipo": "vantagem", "renova": "nunca", "desde": "2026-01-01"}
BENS = {"tab": "mais", "maisTela": "beneficios"}


class TelaBen(TelaMais):
    def abrir_ben(self, beneficios=(), **mais):
        d = base(bancos=BANCOS, recorrencias=[FIXO], beneficios=list(beneficios))
        d.update(mais)
        self.abrir(d, ui=BENS)

    def origem(self, qual, v):
        """1.135.0: De onde vem: primeiro Nenhum, Conta ou Fixo; a conta em botões, o fixo numa caixa de seleção."""
        self.clicar(f'.folha [data-a="origem-modo"][data-f="{qual}"][data-v="{v.split(":")[0] if v else ""}"]')
        if v.startswith("conta:"):
            self.clicar(f'.folha [data-a="{qual}-origem"][data-v="{v}"]')
        elif v:
            self.pg.select_option(f"#{qual}-origem", v)

    def novo(self, qual="ben-novo"):
        """1.174.0 (o dono: "lá no de cima poder escolher se quer cadastrar beneficio ou oportunidade"): o Adicionar do alto
        abre a escolha; ben-novo é o Benefício, meta-nova a Oportunidade."""
        self.clicar('[data-a="novo"]:visible')
        self.assertEqual(self.folha(), "Adicionar")
        self.clicar(f'#folhas [data-a="{qual}"]')

    def ler_do_novo(self, origem="", tile="texto", meta=False):
        """1.142.0 (o dono: "fazer igual resolvia, o adicionar já mostra lá no topo as opções com IA"): a leitura com IA pelos
        quadrinhos do alto do Novo benefício (ou da Nova oportunidade), com a origem escolhida na janela."""
        TelaBen.novo(self, "meta-nova" if meta else "ben-novo")
        if origem and meta:
            self.clicar(f'.folha [data-a="fmeta-origem"][data-v="{origem}"]')
        elif origem:
            self.origem("fben", origem)
        self.clicar(f'#folhas .imp-tile[data-ini="{tile}"]')

    def linhas(self):
        return self.js("""[...document.querySelectorAll('#beneficios .ben-row, #ben-cartoes .ben-row:not(.achado-row)')].map(r => [r.querySelector('.ben-t b').textContent, r.querySelector('.ben-t > span').textContent,
            (r.querySelector('.ben-v b') || {}).textContent || '', (r.querySelector('.ben-v small') || {}).textContent || ''])""")


class TestLista(TelaBen):
    def test_menu_e_lista_agrupada_pela_origem(self):
        self.abrir(base(bancos=BANCOS), ui={"tab": "mais"})
        self.assertEqual(self.linha(".menu-row", "Benefícios"), "Benefícios Salas VIP, créditos e vantagens dos seus planos e cartões.")
        self.abrir_ben([VIP, CREDITO, SEGURO])
        self.assertEqual(self.texto("#app .cab h1"), "Benefícios")
        self.assertEqual(self.texto("#beneficios .mais-head h2"), "Benefícios Gerais", "1.70.0: o cartão com o cabeçalho, como Oportunidades")
        self.assertGreater(self.js("document.querySelector('#beneficios .mais-head .mais-ic svg').childElementCount"), 0, "com o ícone")
        # 1.161.0: os de uma conta com cartão de crédito ficam no Benefícios de Cartões, um grupo por cartão
        self.assertEqual(self.textos("#beneficios .ben-grupo-cab b"), ["Plano Sol"])
        self.assertEqual(self.textos("#ben-cartoes .ben-grupo-cab b"), ["Banco Azul · Ana"], "1.174.0: o do Beto, sem benefício, não aparece")
        self.assertEqual(self.linhas(), [
            ["Créditos de uso", "US$ 100 por mês · renova em 20/11/2026", "restam US$ 70", "de US$ 100"],
            ["Sala VIP", "6 por ano · renova em 15/03/2027", "restam 5", "de 6"],  # o uso de janeiro foi no período anterior
            ["Seguro viagem", "Vantagem", "", ""]])

    def test_1_74_cada_grupo_fecha(self):
        """1.74.3: cada grupo (a conta, o fixo) fecha num toque no cabeçalho; fechado, quantos ao lado; o aparelho lembra."""
        self.addCleanup(lambda: self.js("(localStorage.removeItem('gerencia.campos'), T.CAMPOS_F = null, true)"))
        self.abrir_ben([VIP, CREDITO, SEGURO])
        g = '#ben-cartoes .ben-grupo.dobra-c[data-dobra="ben-g:conta:k-ana"]'
        self.assertEqual(self.conta(g + ' > .ben-grupo-cab[role="button"]'), 1)
        self.clicar(g + ' > .ben-grupo-cab')
        self.assertEqual(self.conta(g + ' .ben-row:visible'), 0, "as linhas somem")
        self.assertEqual(self.texto(g + ' .fl-val'), "2", "quantos ao lado")
        self.assertEqual(self.conta('#beneficios .ben-grupo[data-dobra="ben-g:fixo:r-sol"] .ben-row:visible'), 1, "os outros grupos ficam")
        self.abrir_ben([VIP, CREDITO, SEGURO])
        self.assertEqual(self.conta(g + '.shut'), 1, "o aparelho lembra")
        self.clicar(g + ' > .ben-grupo-cab')
        self.assertEqual(self.conta(g + ' .ben-row:visible'), 2)

    def test_1_143_1_abrir_e_fechar_tudo(self):
        """1.143.1 (o dono: "opção de abrir e fechar tudo aqui"): no cartão Benefícios, o Fechar tudo dos grupos (já com um);
        sem nenhum benefício, não aparece. E o texto de cima na largura do cartão (o dono: "pq esse corte inútil do texto")."""
        self.addCleanup(lambda: self.js("(localStorage.removeItem('gerencia.campos'), T.CAMPOS_F = null, true)"))
        self.abrir_ben([VIP, CREDITO, SEGURO])
        # 1.157.0: no título do cartão, à direita (numa tela estreita, só o ícone: o nome no aria-label)
        b = "#beneficios > .mais-head > .dobrar-tudo.dt-rot"
        self.pg.wait_for_selector(b + ":not([hidden])")
        # 1.184.1: o nome vem logo depois de o botão aparecer; 1.192.0: a espera já confere, sem ler de novo (a tela pode
        # desenhar outra vez no meio, e o botão novo passa um instante sem o nome)
        self.pg.wait_for_function("(document.querySelector('#beneficios .dt-rot') || {}).ariaLabel === 'Fechar tudo'", timeout=5000)
        self.assertEqual(self.js("getComputedStyle(document.querySelector('#beneficios .painel-lead')).maxWidth"), "none")
        self.clicar(b)
        self.assertEqual(self.conta("#beneficios > .ben-grupo.shut"), 1)
        self.assertEqual(self.conta("#beneficios .ben-row:visible"), 0)
        self.pg.wait_for_function("document.querySelector('#beneficios .dt-rot').getAttribute('aria-label') === 'Abrir tudo'")
        self.assertEqual(self.conta("#ben-cartoes .ben-row:visible"), 2, "o Fechar tudo de um cartão não fecha o outro")
        self.clicar(b)
        self.assertEqual(self.conta("#beneficios > .ben-grupo.shut"), 0)
        self.assertEqual(self.conta("#beneficios .ben-row:visible"), 1)
        self.pg.wait_for_selector("#ben-cartoes > .mais-head > .dobrar-tudo.dt-rot:not([hidden])")
        self.abrir_ben([CREDITO])
        self.pg.wait_for_selector(b + ":not([hidden])")
        self.abrir_ben([])
        self.assertEqual(self.conta(b), 0)

    def test_usei_desconta_um(self):
        self.abrir_ben([VIP])
        self.clicar('[data-a="ben-usar"]')
        self.esperar()
        self.assertEqual(self.esperar_aviso("Sala VIP"), "Sala VIP: restam 4")
        self.assertEqual(self.linhas()[0][2], "restam 4")
        self.assertEqual(self.dados()["beneficios"][0]["usos"][-1]["data"], "2026-11-02")

    def test_saldo_pergunta_quanto(self):
        self.abrir_ben([CREDITO])
        self.clicar('[data-a="ben-usar"]')
        self.assertEqual(self.folha(), "Quanto usou de Créditos de uso?")
        self.clicar('#folhas [data-a="fben-usou"]')
        self.assertEqual(self.esperar_aviso("Diga"), "Diga quanto usou.")
        self.preencher("#fben-usou", "12,50")
        self.clicar('#folhas [data-a="fben-usou"]')
        self.esperar()
        self.assertIsNone(self.folha())
        self.assertEqual(self.linhas()[0][2], "restam US$ 57,50")

    def test_acabou_nao_deixa_usar(self):
        self.abrir_ben([dict(VIP, total=1)])
        self.assertEqual(self.linhas()[0][2], "acabou")
        self.assertTrue(self.pg.is_disabled('[data-a="ben-usar"]'))

    def test_origem_que_acabou(self):
        fixo_fim = dict(FIXO, fim="2026-10")
        self.abrir_ben([CREDITO, dict(VIP, origem="conta:k-sumiu")], recorrencias=[fixo_fim])
        # (pedido do dono: o que acabou fica no fim, recolhido, e abre num toque)
        self.assertEqual(self.texto("#beneficios .vazio"), "Nenhum benefício valendo. Toque em Adicionar.")
        self.assertEqual(self.texto('#beneficios [data-a="recolher"]'), "Encerrados (2)")
        self.assertEqual(self.conta("#beneficios .ben-row"), 0, "fechado por padrão")
        self.clicar('#beneficios [data-a="recolher"]')
        self.assertEqual(self.textos("#beneficios .ben-acabou"), ["o fixo acabou", "a conta saiu"])


class TestCadastro(TelaBen):
    def test_cadastrar_quantidade_ligada_ao_cartao(self):
        self.abrir_ben()
        self.assertEqual(self.texto("#beneficios .vazio"), "Nenhum benefício. Toque em Adicionar.")
        self.novo()
        self.assertEqual(self.folha(), "Novo benefício")
        self.clicar('#folhas [data-a="fben-salvar"]:not([data-mais])')
        self.assertEqual(self.esperar_aviso("Dê"), "Dê um nome ao benefício.")
        self.preencher("#fben-nome", "Sala VIP")
        self.clicar('#folhas [data-a="fben-salvar"]:not([data-mais])')
        self.assertEqual(self.esperar_aviso("Diga"), "Diga quantos.")
        self.origem("fben", "conta:k-ana")
        self.preencher("#fben-total", "6")
        self.preencher("#fben-desde", "2026-03-15")
        self.clicar('#folhas [data-a="fben-salvar"]:not([data-mais])')
        self.esperar()
        b = self.dados()["beneficios"][0]
        self.assertEqual({k: b[k] for k in ("nome", "origem", "tipo", "total", "renova", "desde")},
                         {"nome": "Sala VIP", "origem": "conta:k-ana", "tipo": "contagem", "total": 6, "renova": "ano", "desde": "2026-03-15"})
        self.assertEqual(self.linhas(), [["Sala VIP", "6 por ano · renova em 15/03/2027", "restam 6", "de 6"]])

    def test_saldo_em_dolar_do_fixo_e_vantagem(self):
        self.abrir_ben()
        self.novo()
        self.preencher("#fben-nome", "Créditos de uso")
        self.origem("fben", "fixo:r-sol")
        self.clicar('#folhas [data-a="fben-seg"][data-k="tipo"][data-v="saldo"]')
        self.clicar('#folhas [data-a="fben-seg"][data-k="moeda"][data-v="USD"]')
        self.clicar('#folhas [data-a="fben-seg"][data-k="renova"][data-v="mes"]')
        self.preencher("#fben-total", "100")
        self.clicar('#folhas [data-a="fben-salvar"]:not([data-mais])')
        self.esperar()
        b = self.dados()["beneficios"][0]
        self.assertEqual((b["tipo"], b["moeda"], b["total"], b["renova"]), ("saldo", "USD", 100, "mes"))
        self.novo()  # 1.139.0: com benefícios também (1.174.0: pelo Adicionar)
        self.preencher("#fben-nome", "Seguro viagem")
        self.clicar('#folhas [data-a="fben-seg"][data-k="tipo"][data-v="vantagem"]')
        self.assertEqual(self.conta("#fben-total"), 0, "vantagem não tem quantidade")
        self.clicar('#folhas [data-a="fben-salvar"]:not([data-mais])')
        self.esperar()
        self.assertEqual([(x["nome"], x["tipo"], x.get("total")) for x in self.dados()["beneficios"]], [("Créditos de uso", "saldo", 100), ("Seguro viagem", "vantagem", None)])

    def test_editar_tira_um_uso_e_excluir(self):
        self.abrir_ben([VIP])
        self.clicar('[data-a="ben-editar"]')
        self.assertEqual(self.folha(), "Editar benefício")
        # 1.138.0 (o dono: "o uso em uma opção retraível"): o resumo fora do nome do campo, à vista aberto e fechado
        self.assertEqual(self.texto("#folhas .ben-usos > .lbl > .fl-val"), "· 1 de 6")
        self.assertEqual(self.conta("#folhas .ben-usos.dobra-c .fl-auto"), 0, "sem o «· Nenhum» do campo vazio")
        self.clicar('#folhas [data-a="fben-uso-rm"][data-v="u1"]')
        self.clicar('#folhas [data-a="fben-salvar"]:not([data-mais])')
        self.esperar()
        self.assertEqual(self.linhas()[0][2], "restam 6")
        self.assertEqual([u["id"] for u in self.dados()["beneficios"][0]["usos"]], ["u0"], "o uso do período anterior fica")
        self.clicar('[data-a="ben-editar"]')
        # 1.178.1 (o dono: "Nenhum uso ainda. tira essa info"): sem usos no período, só o título com o «· 0 de 6»
        self.assertNotIn("Nenhum uso ainda", self.texto("#folhas"))
        self.assertEqual(self.texto("#folhas .ben-usos > .lbl"), "Usos deste período· 0 de 6")
        self.assertTrue(self.js("getComputedStyle(document.querySelector('#folhas .ben-usos > .lbl > .fl-val')).display === 'inline'"), "o «· 0 de 6» à vista")
        self.assertEqual(self.conta("#folhas .ben-usos.dobra-c"), 0, "sem nada para abrir, não fecha")
        self.clicar('#folhas [data-a="fben-excluir"]')
        self.clicar('#folhas [data-a="confirmar"]')
        self.esperar()
        self.assertEqual(self.dados()["beneficios"], [])


    def test_de_onde_vem_nenhum_conta_ou_fixo(self):
        """1.135.0 (o dono: "se eu ter vários e varios fixos, vai mostrar 200 linhas aqui no de onde vem?"): primeiro Nenhum,
        Conta ou Fixo; as contas em botões (Banco · Pessoa, com a cor do banco), os fixos numa caixa de seleção."""
        self.abrir_ben()
        self.novo()
        modos = lambda: self.textos('.folha [data-a="origem-modo"]')  # noqa: E731
        self.assertEqual(modos(), ["Nenhum", "Conta", "Fixo"])
        self.assertEqual(self.textos('.folha [data-a="origem-modo"][aria-checked="true"]'), ["Nenhum"], "começa em Nenhum")
        self.assertEqual(self.conta('.folha [data-a="fben-origem"], .folha select#fben-origem'), 0, "com Nenhum, nada embaixo")
        self.clicar('.folha [data-a="origem-modo"][data-v="conta"]')
        self.assertEqual(self.textos('.folha [data-a="fben-origem"]'), ["Banco Azul · Ana", "Banco Azul · Beto", "Banco Verde · Ana"], "conta é conta, sem o cartão")
        self.assertEqual(self.conta('.folha [data-a="fben-origem"][data-v="conta:k-ana"] .bol'), 1, "a conta com a cor do banco")
        self.clicar('.folha [data-a="fben-origem"][data-v="conta:k-ana"]')
        self.assertEqual(self.js("T.FBEN.origem"), "conta:k-ana")
        self.assertEqual(self.js("document.querySelector('.folha [data-a=\"fben-origem\"][data-v=\"conta:k-ana\"]').getAttribute('aria-checked')"), "true")
        self.clicar('.folha #fben-origem-l')
        self.assertEqual(self.texto('.folha #fben-origem-l .fl-val'), "· Banco Azul · Ana", "fechado, a conta ao lado do título")
        self.clicar('.folha #fben-origem-l')
        self.clicar('.folha [data-a="origem-modo"][data-v="fixo"]')
        self.assertEqual(self.js("T.FBEN.origem"), "", "trocar o modo tira a conta")
        self.assertEqual(self.textos('.folha select#fben-origem option'), ["Escolha", "Plano Sol"])
        self.assertEqual(self.pg.get_attribute('.folha select#fben-origem', 'aria-label'), "De onde vem")
        self.pg.select_option("#fben-origem", "fixo:r-sol")
        self.assertEqual(self.js("T.FBEN.origem"), "fixo:r-sol")
        self.assertEqual(self.textos('.folha [data-a="origem-modo"][aria-checked="true"]'), ["Fixo"])
        self.pg.select_option("#fben-origem", "")
        self.assertEqual(self.textos('.folha [data-a="origem-modo"][aria-checked="true"]'), ["Fixo"], "sem escolher, o Fixo fica")
        self.clicar('.folha [data-a="origem-modo"][data-v=""]')
        self.assertEqual(self.conta('.folha select#fben-origem'), 0)

    def test_os_fixos_com_o_procurar(self):
        """1.135.0: com 8 fixos ou mais, a caixa de seleção tem o Procurar (o selectsheet.js)."""
        fixos = [dict(FIXO, id=f"r-{n}", descricao=n) for n in ("Água", "Academia", "Cinema", "Escola", "Gás", "Internet", "Luz", "Música", "Nuvem")]
        self.abrir(base(bancos=BANCOS, recorrencias=fixos), ui=BENS)
        self.novo()
        self.clicar('.folha [data-a="origem-modo"][data-v="fixo"]')
        loc = self.pg.locator(".folha select#fben-origem")
        loc.scroll_into_view_if_needed()
        bx = loc.bounding_box()
        self.pg.mouse.click(bx["x"] + bx["width"] / 2, bx["y"] + bx["height"] / 2)  # o selectsheet.js abre no toque
        self.pg.wait_for_selector(".ss-wrap.in .ss-busca input")
        self.pg.wait_for_timeout(300)
        self.pg.fill(".ss-wrap.in .ss-busca input", "musica")
        self.assertEqual(self.pg.eval_on_selector_all(".ss-opt:not([hidden])", "l => l.map(b => b.textContent.trim())"), ["Música"])
        self.pg.keyboard.press("Enter")
        self.esperar()
        self.assertEqual(self.js("T.FBEN.origem"), "fixo:r-Música")

class TestLerComIA(TelaBen):
    """Ler com IA: a IA simulada da prévia (a mesma regra do servidor) lê o texto, a página ou a imagem; a pessoa confere
    (o que já está cadastrado vem desmarcado) e cadastra os escolhidos."""
    TEXTO = "6 acessos à sala VIP por ano\nUS$ 100 em créditos de uso por mês\nFrete grátis\nAnuidade de R$ 1.200,00"

    def ler(self):
        self.clicar('#folhas [data-a="bler-ler"]')
        self.pg.wait_for_function("() => { const s = window.GERENCIA_TESTE.BLER; return !s || s.etapa !== 'lendo'; }")  # milhas: a folha fecha
        self.esperar()

    def itens(self):
        return self.js("""[...document.querySelectorAll('#folhas .bler-it')].map(b => [b.getAttribute('aria-checked') === 'true',
            b.querySelector('.bler-t b').textContent, b.querySelector('.bler-t > span').textContent, (b.querySelector('em') || {}).textContent || ''])""")

    def test_texto_conferir_e_cadastrar(self):
        self.abrir_ben([VIP])
        # 1.142.0: a leitura com IA nos quadrinhos do Novo benefício (1.192.0: depois do Nome) (o Explicar com IA, embaixo); 1.174.0 (o dono: "novo
        # beneficio tira fora, já tem o adicionar lá em cima"): sem o Novo benefício no fim da lista, ele vem do Adicionar
        self.assertEqual(self.textos('#beneficios > .btn'), [])
        self.assertEqual(self.conta('[data-a="ben-ler"]'), 0)
        self.novo()
        self.assertTrue(self.js("document.querySelector('#folhas .folha-corpo .campo + .campo').matches('.imp-campo')"), "a leitura logo depois do Nome")
        self.assertEqual(self.textos('#folhas .imp-tile'), ["Colar mensagem", "Escolher fotos ou PDF", "Digitalizar com\xa0IA"])
        self.assertTrue(self.js("""(() => { const c = [...document.querySelectorAll('#folhas .folha-corpo > *')]; return c.indexOf(document.querySelector('#folhas .ben-explicar')) === c.length - 1; })()"""), "o Explicar no fim")
        self.origem("fben", "conta:k-ana")
        self.clicar('#folhas .imp-tile[data-ini="texto"]')
        self.assertEqual(self.folha(), "Colar mensagem")
        self.assertTrue(self.js("document.querySelector('[data-a=\"bler-ler\"]').disabled"))
        self.assertEqual(self.conta('#folhas [data-a="bler-origem"]'), 0, "a origem vem do Novo benefício")
        self.preencher("#bler-txt", self.TEXTO)
        self.assertFalse(self.js("document.querySelector('[data-a=\"bler-ler\"]').disabled"))
        self.ler()
        self.assertEqual(self.folha(), "Benefícios encontrados")
        self.assertIn("De Banco Azul · Ana.", self.texto("#folhas .da-intro"))
        self.assertEqual(self.itens(), [[False, "Sala VIP", "6 por ano", "já cadastrado"], [True, "Créditos de uso", "US$ 100 por mês", ""],
                                        [True, "Frete grátis", "Vantagem", ""]], "a anuidade é preço, não benefício")
        self.assertEqual(self.texto('#folhas [data-a="bler-salvar"]'), "Adicionar 2")
        self.clicar('#folhas [data-a="bler-marca"][data-v="2"]')
        self.assertEqual(self.texto('#folhas [data-a="bler-salvar"]'), "Adicionar 1")
        self.clicar('#folhas [data-a="bler-salvar"]')
        self.assertEqual(self.esperar_aviso("cadastrado"), "Benefício cadastrado")
        self.assertIsNone(self.folha())
        b = self.dados()["beneficios"][1]
        self.assertEqual({k: v for k, v in b.items() if k != "id"},
                         {"nome": "Créditos de uso", "origem": "conta:k-ana", "tipo": "saldo", "total": 100, "moeda": "USD", "renova": "mes", "desde": "2026-11-02", "usos": []})
        self.assertEqual(self.linhas()[1], ["Créditos de uso", "US$ 100 por mês · renova em 02/12/2026", "restam US$ 100", "de US$ 100"])

    def test_adicionar_e_abrir_outro_no_que_a_ia_leu(self):
        """1.163.0 (o dono: "Nas oportunidades, benefícios, faltou o adicionar e abrir outro em vários lugares"): em
        Benefícios encontrados, o Adicionar e abrir outro grava e volta para a leitura, limpa, com o mesmo De onde vêm; o
        Voltar fica só com a seta. Aberto pelo Novo benefício (que fecha os dois), não aparece."""
        self.abrir_ben([VIP])
        self.js("(T.abrirLerBeneficios('conta:k-ana'), true)")
        self.esperar()
        self.preencher("#bler-txt", self.TEXTO)
        self.ler()
        self.assertEqual(self.folha(), "Benefícios encontrados")
        pe = self.js("""[...document.querySelectorAll('#folhas .folha-pe .btn')].map(b => [b.dataset.a, b.textContent.trim(), !!b.querySelector('svg'),
            Math.round(b.getBoundingClientRect().width)])""")
        self.assertEqual([p[:3] for p in pe], [["bler-voltar", "", True], ["bler-outro", "Adicionar e abrir outro", True], ["bler-salvar", "Adicionar 2", True]])
        self.assertLessEqual(abs(pe[1][3] - pe[2][3]), 1, f"o outro e o Adicionar do mesmo tamanho ({pe})")
        self.clicar('#folhas [data-a="bler-outro"]')
        self.assertEqual(self.esperar_aviso("Adicionado"), "Adicionado. Pode adicionar o próximo.")
        self.assertEqual(self.folha(), "Ler benefícios com IA")
        self.assertEqual(self.pg.input_value("#bler-txt"), "")
        self.assertEqual(self.js("T.BLER.origem"), "conta:k-ana", "o mesmo De onde vêm")
        self.assertEqual(sorted(b["nome"] for b in self.dados()["beneficios"]), ["Créditos de uso", "Frete grátis", "Sala VIP"])
        self.pg.keyboard.press("Escape")
        self.esperar()
        self.assertIsNone(self.folha())
        # pelo Novo benefício, o Adicionar fecha os dois: sem o outro
        self.novo()
        self.clicar('#folhas .imp-tile[data-ini="texto"]')
        self.preencher("#bler-txt", "Seguro viagem")
        self.ler()
        self.assertEqual(self.conta('#folhas .btn.outro'), 0)
        self.assertEqual(self.texto('#folhas .folha-pe [data-a="bler-voltar"]'), "Voltar")

    def test_identificar_beneficios_na_conta_do_banco(self):
        """1.53: em Editar banco, cada conta já salva tem Identificar benefícios: a leitura por IA abre por cima, já com
        a conta em De onde vêm; cadastrar volta para o banco, que mostra quantos a conta tem. Sem a IA, não aparece."""
        self.abrir(base(bancos=BANCOS, recorrencias=[FIXO], beneficios=[VIP]), ui={"tab": "mais", "maisTela": "bancos"})
        self.js("(T.abrirBanco('b-azul'), true)")
        self.esperar()
        self.assertEqual(self.textos('.folha [data-a="ben-identificar"]'), ["Identificar benefícios", "Identificar benefícios"], "uma para cada pessoa")
        self.assertEqual(self.textos('.folha .bc-ben-n'), ["Ver o benefício"], "a Ana já tem a Sala VIP")
        self.clicar('.folha [data-a="bc-add"]')
        self.assertEqual(self.conta('.folha [data-a="ben-identificar"]'), 2, "a conta nova (ainda não salva) não tem o botão")
        self.clicar('.folha [data-a="ben-identificar"][data-v="conta:k-beto"]')
        self.assertEqual(self.folha(), "Ler benefícios com IA")
        self.assertEqual(self.texto('.folha [data-a="bler-origem"].on'), "Banco Azul · Beto", "já com a conta do Beto")
        self.preencher("#bler-txt", self.TEXTO)
        self.ler()
        self.clicar('#folhas [data-a="bler-salvar"]')
        self.assertEqual(self.esperar_aviso("cadastrados"), "3 benefícios cadastrados")
        self.assertEqual(self.folha(), "Editar banco", "volta para o banco")
        self.assertEqual(self.textos('.folha .bc-ben-n'), ["Ver o benefício", "Ver os 3 benefícios"])
        self.assertEqual(self.conta('.folha .conta-ed'), 3, "a pessoa acrescentada continua lá")
        self.abrir(base(bancos=BANCOS, ajustes={"ia": False}), ui={"tab": "mais", "maisTela": "bancos"})
        self.js("(T.abrirBanco('b-azul'), true)")
        self.esperar()
        self.assertEqual(self.conta('.folha [data-a="ben-identificar"]'), 0, "sem a IA, não aparece")

    def test_1_161_beneficios_de_cartoes(self):
        """1.161.0 (o dono: "identificar beneficios deve se chamar Beneficios de Cartões e serve somente para cartões, os
        beneficios de cima devem descontinuar os cartões, chamar de Benefícios Gerais"; "e dai nos beneficios cartões a opção
        Novo Beneficio também"): um grupo por cartão de crédito (a conta sem cartão fica nos Gerais), com os benefícios dele e
        o Identificar (a leitura do Editar banco); o Novo benefício já com Conta. Sem a IA, sem o Identificar; sem cartão,
        sem o cartão."""
        self.abrir_ben([VIP], bancos=[BANCOS[1], BANCOS[0]])
        self.assertEqual(self.js("[...document.querySelectorAll('#app .mais-painel > section.card')].map(s => s.id)"), ["beneficios", "ben-cartoes", "metas"])
        self.assertEqual(self.texto("#ben-cartoes h2"), "Benefícios de Cartões")
        # 1.174.0 (o dono, com o print de um cartão com «Nenhum benefício.»: "se não tem beneficio não tem pq aparecer ali, ele
        # só aparece quando tem"): só o cartão da Ana, que tem a Sala VIP; o do Beto, sem nenhum, não aparece
        self.assertEqual(self.textos("#ben-cartoes .ben-grupo-cab b"), ["Banco Azul · Ana"], "só os cartões com benefício")
        self.assertEqual(self.conta("#ben-cartoes .ben-nada"), 0)
        self.assertEqual(self.conta("#beneficios .ben-row"), 0, "a Sala VIP do cartão saiu dos Gerais")
        self.clicar('#ben-cartoes .ben-id[data-v="conta:k-ana"]')
        self.assertEqual(self.folha(), "Ler benefícios com IA")
        self.assertEqual(self.texto('.folha [data-a="bler-origem"].on'), "Banco Azul · Ana", "já com a conta da Ana")
        self.js("(T.fecharFolha(true), true)")
        # 1.174.0 (o dono: "novo beneficio tira fora, já tem o adicionar lá em cima"): sem o Novo benefício no cartão
        self.assertEqual(self.conta('#ben-cartoes [data-a="ben-novo-cartao"], #ben-cartoes .btn.nova'), 0)
        # sem benefício de cartão: a frase, sem o Abrir tudo
        self.abrir_ben([], bancos=[BANCOS[1], BANCOS[0]])
        self.assertEqual((self.conta("#ben-cartoes .ben-grupo"), self.texto("#ben-cartoes > .vazio")), (0, "Nenhum benefício. Toque em Adicionar."))
        self.assertEqual(self.conta("#ben-cartoes .dt-rot"), 0, "sem grupo, sem o Abrir tudo")
        self.abrir_ben([VIP], ajustes={"ia": False})
        self.assertEqual(self.textos("#ben-cartoes .ben-grupo-cab b"), ["Banco Azul · Ana"], "sem a IA, a lista fica")
        self.assertEqual(self.conta("#ben-cartoes .ben-id, .ben-lote"), 0, "sem o Identificar e o Procurar de todos")
        self.abrir_ben([VIP], bancos=[BANCOS[1]])
        self.assertEqual(self.conta("#ben-cartoes"), 0, "sem cartão, sem o cartão")
        self.assertEqual(self.texto('#beneficios [data-a="recolher"]'), "Encerrados (1)", "o de uma conta que saiu fica nos Gerais, nos encerrados")

    def test_1_161_procurar_de_todos(self):
        """1.161.0 (o dono: "e também uma opção nos beneficios cartões para procurar de todos, igual já temos no pesquisa das
        ias"; "e no beneficio geral também uma opção com IA para pesquisar os benefícios gerais"): Os que faltam (só os sem
        benefício), o andamento, o que achou para conferir (a conferência do Identificar; cadastrado, sai da lista), o
        Descartar; 1.174.0, o Todos no lugar do Escolher quais."""
        self.abrir_ben([VIP])
        # 1.174.0 (o dono: "tirar o escolher quais, deve valer somente Todas as novidades e os que faltam"): o nome e os dois
        # botões das Pesquisas da IA do InventarIA, o Todos e o Os que faltam, nos dois cartões; 1.176.0 (o dono: "os botões os
        # que faltam dentro de beneficios tira de verde, deixa na cor padrão"): os dois com o contorno
        self.assertEqual(self.texto("#ben-cartoes .ben-lote > .lbl"), "Vários de uma vez")
        self.assertEqual(self.texto("#beneficios .ben-lote > .lbl"), "Vários de uma vez", "nos Gerais também")
        for c in ("#ben-cartoes", "#beneficios"):
            self.assertEqual(self.textos(f"{c} .ben-lote > .btns-2 .btn"), ["Todos", "Os que faltam"], c)
            # 1.184.1 (o dono: "arrumar espaçamento… entre o label e os botões"): 8 px entre o nome e os botões
            vao = self.js(f"(() => {{ const l = document.querySelector('{c} .ben-lote > .lbl'), b = document.querySelector('{c} .ben-lote > .btns-2'); return Math.round(b.getBoundingClientRect().top - l.getBoundingClientRect().bottom); }})()")
            self.assertEqual(vao, 8, c)
            self.assertEqual(self.js(f"[...document.querySelectorAll('{c} .ben-lote > .btns-2 .btn')].map(b => b.className)"), ["btn out", "btn out"], c)
        self.assertEqual(self.conta('[data-a="lote-escolher"]'), 0, "sem o Escolher quais")
        self.clicar('#ben-cartoes [data-a="lote-faltam"]')
        self.pg.wait_for_selector("#ben-cartoes .ben-lote-job", timeout=5000)
        self.assertTrue(self.pg.is_disabled('#beneficios [data-a="lote-faltam"]'), "um lote por vez")
        self.pg.wait_for_selector("#ben-cartoes .achado-row", timeout=10000)
        self.assertEqual(self.textos("#ben-cartoes .achado-row .ben-t b"), ["Banco Azul · Beto"], "só o Beto faltava")
        # 1.181.0 (o dono: "deixar essa opção retraivel, conforme os padrões dos apps"): a faixa retrátil, com a contagem
        self.assertEqual((self.texto("#ben-cartoes .ben-achados .av-t"), self.texto("#ben-cartoes .ben-achados .av-n")), ("Para conferir", "1"))
        self.assertTrue(self.js("document.querySelector('#ben-cartoes details.ben-achados').open"), "aberta de início")
        self.assertEqual(self.conta("#beneficios .achado-row"), 0, "o achado do cartão fica no cartão dele")
        self.clicar('#ben-cartoes .achado-row [data-a="achado-ver"]')
        self.assertEqual(self.folha(), "Benefícios encontrados")
        self.clicar('#folhas [data-a="bler-salvar"]')
        self.esperar()
        self.pg.wait_for_function("!document.querySelector('#ben-cartoes .achado-row')", timeout=5000)
        self.assertTrue(any(b["origem"] == "conta:k-beto" for b in self.dados()["beneficios"]), "cadastrado no Beto")
        # o Todos: os cartões todos, também os que já têm benefício; o Para conferir fica em cima do Vários de uma vez
        self.clicar('#ben-cartoes [data-a="lote-todos"]')
        self.pg.wait_for_selector('#ben-cartoes .achado-row [data-v="conta:k-ana"]', timeout=10000)
        self.pg.wait_for_selector('#ben-cartoes .achado-row [data-v="conta:k-beto"]', timeout=10000)
        self.assertEqual(self.texto("#ben-cartoes .ben-achados .av-n"), "2")
        self.assertTrue(self.js("""(() => { const a = document.querySelector('#ben-cartoes .ben-achados'), l = document.querySelector('#ben-cartoes .ben-lote');
            return !!(a.compareDocumentPosition(l) & Node.DOCUMENT_POSITION_FOLLOWING); })()"""), "o Para conferir acima do Vários de uma vez")
        # fechada, o aparelho lembra
        self.clicar("#ben-cartoes .ben-achados > summary")
        self.pg.wait_for_function("!document.querySelector('#ben-cartoes details.ben-achados').open")
        self.assertFalse(self.js("JSON.parse(localStorage.getItem('gerencia.achados-aberto'))"))
        self.clicar("#ben-cartoes .ben-achados > summary")
        self.pg.wait_for_function("document.querySelector('#ben-cartoes details.ben-achados').open")
        for _ in range(2):
            self.clicar('#ben-cartoes .achado-row [data-a="achado-tirar"]')
            self.assertEqual(self.esperar_aviso("Descartado"), "Descartado")
        self.pg.wait_for_function("!document.querySelector('#ben-cartoes .achado-row')", timeout=5000)
        self.clicar('#ben-cartoes [data-a="lote-faltam"]')
        self.assertEqual(self.esperar_aviso("Todos"), "Todos os cartões já têm benefícios.")

    def test_1_176_varios_no_para_ganhar_mais(self):
        """1.176.0 (o dono: "faltou essa opção do varios de uma vez dentro do para ganhar mais"): o Vários de uma vez no fim
        do Para ganhar mais, com o Todos e o Os que faltam (os sem oportunidade), e o Para conferir do que a IA achou."""
        beto = {"id": "mt-beto", "tipo": "investido", "origem": "conta:k-beto", "valor": 1000, "periodo": "mes", "ganha": "Sala VIP"}
        # o que a IA simulada achou fica na página: no fim, sai, para não aparecer nos outros testes
        self.addCleanup(lambda: self.js("(T.api._lb = null, T.S.loteBen = null, true)"))
        self.abrir_ben([VIP], metas=[beto])
        self.assertEqual(self.texto("#metas .ben-lote > .lbl"), "Vários de uma vez")
        self.assertEqual(self.textos("#metas .ben-lote > .btns-2 .btn"), ["Todos", "Os que faltam"])
        self.assertEqual(self.js("[...document.querySelectorAll('#metas .ben-lote > .btns-2 .btn')].map(b => b.className)"), ["btn out", "btn out"])
        self.assertEqual(self.js("document.querySelector('#metas').lastElementChild.className"), "ben-lote", "no fim do cartão")
        # 1.181.0 (o dono: "pode tirar essa info de todos os pontos"): sem a ajuda do «A IA procura… um por um»
        self.assertEqual(self.conta(".ben-lote .ajuda"), 0)
        self.clicar('#metas [data-a="lote-faltam"]')
        self.pg.wait_for_selector("#metas .ben-lote-job", timeout=5000)
        self.pg.wait_for_function("!document.querySelector('#metas .ben-lote-job')", timeout=15000)
        nomes = self.textos("#metas .achado-row .ben-t b")
        self.assertIn("Banco Azul · Ana", nomes, "a Ana tem benefício, mas não tem oportunidade")
        self.assertNotIn("Banco Azul · Beto", nomes, "o Beto já tem oportunidade")
        self.assertEqual(self.texto("#metas .ben-achados .av-n"), str(len(nomes)))
        self.clicar('#metas [data-a="lote-faltam"]')
        self.assertEqual(self.esperar_aviso("Todos"), "Todos já têm oportunidades.")
        self.clicar('#metas [data-a="lote-todos"]')
        self.pg.wait_for_selector('#metas .achado-row [data-v="conta:k-beto"]', timeout=15000)

    def test_so_o_banco_e_o_nivel(self):
        """1.74.0: a conta já diz o banco e o nível: o Ler com IA vale sem print, texto nem página (a IA usa o que sabe deles,
        e a tela pede para conferir); com Nenhum em De onde vêm, não."""
        import beneficios as B
        self.abrir_ben()
        self.assertEqual(self.js("T.BEN_MEMORIA"), B.EXEMPLO_MEMORIA, "o mesmo exemplo inventado do servidor")
        self.abrir(base(bancos=BANCOS, recorrencias=[FIXO]), ui={"tab": "mais", "maisTela": "bancos"})
        self.js("(T.abrirBanco('b-azul'), true)")
        self.esperar()
        self.clicar('.folha [data-a="ben-identificar"][data-v="conta:k-ana"]')
        self.assertEqual(self.folha(), "Ler benefícios com IA")
        self.assertFalse(self.js("document.querySelector('[data-a=\"bler-ler\"]').disabled"), "só a conta já basta")
        self.ler()
        self.assertEqual(self.folha(), "Benefícios encontrados")
        velhos = self.js("T.S.d.beneficios.filter(b => b.origem === 'conta:k-ana' && b.tipo !== 'milhas').length + T.S.d.metas.filter(m => m.origem === 'conta:k-ana').length")
        intro = "Do que a IA achou na internet sobre Banco Azul · Ana: confira no app ou no site antes de cadastrar. Desmarque o que não quiser."
        self.assertEqual(self.texto("#folhas .da-intro"), intro + (f" Ficam no lugar dos {velhos} de agora." if velhos > 1 else " Ficam no lugar do de agora." if velhos else ""),
                         "1.77.0: o Identificar benefícios troca os de antes pelos de agora")
        self.assertEqual([x[:3] for x in self.itens()], [[True, "Nível Ouro", "Pede R$ 250 mil investidos"], [True, "Cashback", "Vantagem"],
                                                         [True, "Sala VIP", "2 por ano"], [True, "Seguro viagem", "Vantagem"]],
                         "1.74.2: o próximo nível da conta primeiro")
        self.assertEqual(self.textos("#folhas .bler-sec"), ["Próximo nível da conta", "Benefícios"])
        self.clicar('#folhas [data-a="bler-salvar"]')
        self.assertEqual(self.esperar_aviso("cadastrados"), "3 benefícios cadastrados" + (f", no lugar dos {velhos} de antes" if velhos > 1 else ", no lugar do de antes" if velhos else "") + "; próximo nível: Ouro")
        self.assertEqual(sorted(b["nome"] for b in self.dados()["beneficios"] if b["origem"] == "conta:k-ana"), ["Cashback", "Sala VIP", "Seguro viagem"], "só os de agora")
        self.assertEqual(self.folha(), "Editar banco")
        self.assertEqual(self.texto('.folha [data-a="bc-nivel"][data-k="meta_nivel"][data-i="0"].on'), "Ouro", "Próximo nível já em Editar banco")
        self.assertEqual(self.pg.input_value('.folha [data-fbc="meta_valor"][data-i="0"]'), "250.000")
        ana = next(c for c in self.dados()["bancos"][0]["contas"] if c["id"] == "k-ana")
        self.assertEqual((ana["meta_nivel"], ana["meta_valor"]), ("Ouro", 250000), "e salvo")
        self.clicar('.folha [data-a="ben-identificar"][data-v="conta:k-ana"]')
        self.ler()
        self.assertEqual(self.itens()[0][:2], [False, "Nível Ouro"], "já igual: desmarcado")
        self.clicar('#folhas [data-a="bler-voltar"]')
        self.origem("bler", "")
        self.assertTrue(self.js("document.querySelector('[data-a=\"bler-ler\"]').disabled"), "com Nenhum, precisa de algo para ler")

    def test_ver_os_beneficios_da_conta(self):
        """1.74.2: em Editar banco, Ver os N benefícios abre a lista da conta por cima: o Usei vale ali, tocar abre para
        editar e volta para a lista; o Voltar volta para o banco."""
        self.abrir(base(bancos=BANCOS, recorrencias=[FIXO], beneficios=[VIP, SEGURO, CREDITO]), ui={"tab": "mais", "maisTela": "bancos"})
        self.js("(T.abrirBanco('b-azul'), true)")
        self.esperar()
        self.assertEqual(self.textos('.folha [data-a="ben-ver"]'), ["Ver os 2 benefícios"], "só a Ana tem")
        self.clicar('.folha [data-a="ben-ver"]')
        self.assertEqual(self.folha(), "Benefícios de Banco Azul · Ana")
        self.assertEqual(self.textos('#folhas .ben-row .ben-t b'), ["Sala VIP", "Seguro viagem"])
        self.clicar('#folhas [data-a="ben-usar"]')
        self.assertEqual(self.esperar_aviso("Sala VIP"), "Sala VIP: restam 4")
        self.assertEqual(self.texto('#folhas .ben-row .ben-v b'), "restam 4", "a lista se refaz")
        self.clicar('#folhas [data-a="ben-editar"]')
        self.assertEqual(self.folha(), "Editar benefício")
        self.clicar('#folhas .folha-cab [data-a="fechar"]')  # 1.130.2: o X (o pé não tem o Cancelar)
        self.assertEqual(self.folha(), "Benefícios de Banco Azul · Ana", "volta para a lista")
        self.clicar('#folhas .folha-cab [data-a="fechar"]')
        self.assertEqual(self.folha(), "Editar banco", "e o Voltar, para o banco")

    def test_o_que_e_cada_um(self):
        """1.75.0: a leitura diz o que é cada benefício e o site; vai para o cadastro, aparece na lista (embaixo do nome) e
        no formulário, com Abrir o site; Explicar com IA preenche um já cadastrado."""
        self.abrir_ben()
        self.js("""(window.__benLer = T.api.beneficiosLer, T.api.beneficiosLer = async () => ({ beneficios: [{ nome: 'Clube Sabor', tipo: 'vantagem', renova: 'nunca',
            descricao: 'Clube de restaurantes: dois pratos pelo preço de um', url: 'https://clube.exemplo.com' }], oportunidades: [] }), true)""")
        self.addCleanup(lambda: self.js("(T.api.beneficiosLer = window.__benLer, true)"))
        self.ler_do_novo()
        self.preencher("#bler-txt", "Clube Sabor")
        self.ler()
        self.assertEqual(self.texto('#folhas .bler-it .ben-desc'), "Clube de restaurantes: dois pratos pelo preço de um")
        self.clicar('#folhas [data-a="bler-salvar"]')
        b = self.dados()["beneficios"][0]
        self.assertEqual((b["descricao"], b["url"]), ("Clube de restaurantes: dois pratos pelo preço de um", "https://clube.exemplo.com"))
        self.assertEqual(self.texto('#beneficios .ben-row .ben-desc'), "Clube de restaurantes: dois pratos pelo preço de um", "na lista, embaixo")
        self.clicar('#app [data-a="ben-editar"]')
        self.assertEqual(self.pg.input_value('#fben-desc'), "Clube de restaurantes: dois pratos pelo preço de um")
        self.assertEqual(self.pg.get_attribute('.folha a.ben-site', "href"), "https://clube.exemplo.com")
        self.assertEqual(self.texto('.folha a.ben-site'), "Abrir clube.exemplo.com")
        self.preencher('#fben-site', "clube.exemplo.com")
        self.clicar('[data-a="fben-salvar"]:not([data-mais])')
        self.assertEqual(self.esperar_aviso("https"), "Use o endereço do site, começando com https://")
        self.preencher('#fben-site', "")
        self.preencher('#fben-desc', "")
        self.clicar('[data-a="fben-explicar"]')
        self.pg.wait_for_function("() => !window.GERENCIA_TESTE.FBEN.explicando")
        self.esperar()
        self.assertEqual(self.pg.input_value('#fben-desc'), "Clube Sabor: benefício de exemplo, explicado pela IA simulada.")
        self.clicar('[data-a="fben-salvar"]:not([data-mais])')
        b = self.dados()["beneficios"][0]
        self.assertEqual((b["descricao"], "url" in b), ("Clube Sabor: benefício de exemplo, explicado pela IA simulada.", False))

    def test_explicar_com_ia_aberto_e_o_erro_escrito(self):
        """1.135.1 (o dono: "cliquei em explicar por IA e nada aconteceu"): com o O que é fechado, o que a IA escreveu abre o
        campo; o que deu errado fica escrito embaixo do botão, e some ao tentar de novo."""
        gp = {"id": "bn-gp", "nome": "Saldo Loja de Apps", "origem": "", "tipo": "saldo", "total": 50, "moeda": "BRL", "renova": "nunca", "desde": "2026-10-01"}
        self.abrir_ben([gp])
        self.clicar('#app [data-a="ben-editar"]')
        self.clicar('.folha .dobra-c:has(#fben-desc) > .lbl')
        self.assertTrue(self.js("!!document.querySelector('.folha .dobra-c.shut #fben-desc')"), "fechado")
        self.js("(window.__explicar = window.GERENCIA_TESTE.api.beneficiosExplicar, true)")
        self.addCleanup(lambda: self.js("(window.GERENCIA_TESTE.api.beneficiosExplicar = window.__explicar, true)"))
        self.js("(window.GERENCIA_TESTE.api.beneficiosExplicar = () => Promise.reject(new Error('A IA não sabe o que é Saldo Loja de Apps.')), true)")
        self.clicar('[data-a="fben-explicar"]')
        self.pg.wait_for_selector('#folhas .msg-ia')
        self.assertEqual(self.texto('#folhas .msg-ia'), "A IA não sabe o que é Saldo Loja de Apps.")
        self.js("(window.GERENCIA_TESTE.api.beneficiosExplicar = c => Promise.resolve({ descricao: 'Saldo para comprar apps e jogos na loja.' }), true)")
        self.clicar('[data-a="fben-explicar"]')
        self.pg.wait_for_function("() => !window.GERENCIA_TESTE.FBEN.explicando")
        self.esperar()
        self.assertEqual(self.js("document.querySelectorAll('#folhas .msg-ia').length"), 0, "o erro sai")
        self.assertFalse(self.js("!!document.querySelector('.folha .dobra-c.shut #fben-desc')"), "o campo abre com o que a IA escreveu")
        self.assertEqual(self.pg.input_value('#fben-desc'), "Saldo para comprar apps e jogos na loja.")

    def test_identificar_beneficios_de_uma_assinatura(self):
        """1.53: um gasto fixo, como uma assinatura, também dá benefícios: no fixo, Identificar benefícios abre a leitura
        por IA já com ele em De onde vêm (a assinatura com o nome dela); cadastrar volta para o fixo."""
        self.abrir(base(bancos=BANCOS, recorrencias=[FIXO], beneficios=[CREDITO]), ui={"tab": "mais", "maisTela": "caixa"})
        self.clicar('#app [data-a="fixo"][data-id="r-sol"]')
        self.assertEqual(self.texto('.folha [data-a="ben-identificar"]'), "Identificar benefícios")
        self.assertEqual(self.texto('.folha .bc-ben-n'), "Ver o benefício", "os Créditos de uso do Plano Sol")
        self.clicar('.folha [data-a="ben-identificar"]')
        self.assertEqual(self.folha(), "Ler benefícios com IA")
        self.assertEqual(self.pg.input_value('.folha select#bler-origem'), "fixo:r-sol", "já com a assinatura")
        self.preencher("#bler-txt", self.TEXTO)
        self.ler()
        # 1.77.0: o Identificar benefícios troca os de antes pelos de agora: vem tudo marcado, e o de mesmo nome continua
        # com os usos de antes
        self.assertEqual(self.itens()[1][:2], [True, "Créditos de uso"], "o já cadastrado também vem marcado (fica no lugar do de antes)")
        self.assertIn("Ficam no lugar do de agora.", self.texto("#folhas .da-intro"))
        self.clicar('#folhas [data-a="bler-salvar"]')
        self.assertEqual(self.esperar_aviso("cadastrados"), "3 benefícios cadastrados, no lugar do de antes")
        self.assertEqual(self.folha(), "Despesa", "volta para o fixo")
        self.assertEqual(self.texto('.folha .bc-ben-n'), "Ver os 3 benefícios", "os de agora, sem repetir")
        cred = [b for b in self.dados()["beneficios"] if b["nome"] == "Créditos de uso"]
        self.assertEqual((len(cred), cred[0]["id"], cred[0]["usos"]), (1, CREDITO["id"], CREDITO.get("usos", [])), "um só, com o id e os usos de antes")
        self.assertEqual({b["origem"] for b in self.dados()["beneficios"]}, {"fixo:r-sol"})

    def test_1_141_de_onde_vem_cada_um(self):
        """1.141.0 (o dono: "sem origem não tem como identificar a origem quando le com IA?"): sem De onde vêm, cada um
        vem com a origem que o texto diz (na conferência, «· de …») e é cadastrado com ela; o que não diz fica sem."""
        self.abrir_ben([])
        self.ler_do_novo()
        self.preencher("#bler-txt", "6 acessos à sala VIP por ano no cartão do Banco Azul da Beto\nUS$ 100 em créditos de uso por mês no Plano Sol\nFrete grátis")
        self.ler()
        self.assertEqual([i[:3] for i in self.itens()], [[True, "Sala VIP", "6 por ano · de Banco Azul · Beto"],
                                                         [True, "Créditos de uso", "US$ 100 por mês · de Plano Sol"], [True, "Frete grátis", "Vantagem"]])
        self.clicar('#folhas [data-a="bler-salvar"]')
        self.assertEqual(self.esperar_aviso("cadastrados"), "3 benefícios cadastrados")
        self.assertEqual([(b["nome"], b["origem"]) for b in self.dados()["beneficios"]],
                         [("Sala VIP", "conta:k-beto"), ("Créditos de uso", "fixo:r-sol"), ("Frete grátis", "")])

    def test_1_141_identificar_so_numa_assinatura(self):
        """1.141.0 (o dono: "deve ser para assinaturas… precisa ter algum indicador de assinatura"): o Identificar
        benefícios só num fixo da categoria Assinaturas; num outro fixo, só o Ver, quando já tem benefícios."""
        luz = {"id": "r-luz", "tipo": "despesa", "descricao": "Conta de luz", "valor": 200, "dia": 10, "freq": "mensal", "inicio": "2026-01", "categoria": "c-casa"}
        nova = {"id": "c-minhas", "nome": "Assinaturas", "cor": "#2f6fd6"}
        mes = {"id": "r-mes", "tipo": "despesa", "descricao": "Clube Lua", "valor": 30, "dia": 3, "freq": "mensal", "inicio": "2026-01", "categoria": "c-minhas"}
        d = base(bancos=BANCOS, recorrencias=[FIXO, luz, mes], beneficios=[CREDITO, dict(SEGURO, id="bn-luz", origem="fixo:r-luz")])
        d["categorias"] = [c for c in d.get("categorias", []) if c.get("id") != "c-assinaturas"] + [nova]
        self.abrir(d, ui={"tab": "mais", "maisTela": "caixa"})
        self.clicar('#app [data-a="fixo"][data-id="r-luz"]')
        self.assertEqual(self.conta('.folha [data-a="ben-identificar"]'), 0, "a conta de luz não é assinatura")
        self.assertEqual(self.texto('.folha .bc-ben-n'), "Ver o benefício", "o que já tem continua à vista")
        self.assertFalse(self.js("parseFloat(getComputedStyle(document.querySelector('.folha .bc-ben-n')).marginTop) > 0"), "sem o vão de cima")
        self.clicar('#folhas .folha-cab [data-a="fechar"]')
        self.clicar('#app [data-a="fixo"][data-id="r-mes"]')
        self.assertEqual(self.texto('.folha [data-a="ben-identificar"]'), "Identificar benefícios", "uma categoria chamada Assinaturas")
        self.assertEqual(self.conta('.folha .bc-ben-n'), 0)

    def test_sem_identificar_num_recebimento_nem_num_lancamento_avulso(self):
        sal = {"id": "r-sal", "tipo": "receita", "descricao": "Salário", "valor": 5000, "dia": 5, "freq": "mensal", "inicio": "2026-01", "categoria": "c-salario"}
        self.abrir(base(bancos=BANCOS, recorrencias=[FIXO, sal]), ui={"tab": "mais", "maisTela": "caixa"})
        self.clicar('#app [data-a="fixo"][data-id="r-sal"]')
        self.assertEqual(self.conta('.folha [data-a="ben-identificar"]'), 0, "recebimento não dá benefício")
        self.js("(T.fecharFolha(true), T.abrirLancamento(null, { tipo: 'despesa' }), true)")
        self.esperar()
        self.assertEqual(self.conta('.folha [data-a="ben-identificar"]'), 0, "um gasto avulso também não")

    def test_imagem_voltar_e_nada_achado(self):
        from tests.test_tela_ia import _SOLTAR
        self.abrir_ben()
        self.ler_do_novo()
        self.preencher("#bler-txt", "Nada que sirva")
        self.ler()
        self.assertEqual((self.folha(), self.texto("#folhas .msg-erro")), ("Colar mensagem", "A IA não achou benefícios nem oportunidades aqui."))
        self.preencher("#bler-txt", "")
        self.assertEqual(self.conta("#folhas .msg-erro"), 0, "digitando, o aviso sai")
        self.pg.evaluate(_SOLTAR, {"como": "colar", "tipo": "png", "nome": "beneficios.png"})
        self.pg.wait_for_selector("#folhas .ia-prev")
        self.assertEqual(self.texto("#folhas .ia-prev b"), "beneficios.png")
        self.ler()
        self.assertEqual([x[1] for x in self.itens()], ["Sala VIP", "Créditos de uso", "Seguro viagem", "Sem anuidade"], "e embaixo a oportunidade")
        self.assertEqual(self.itens()[0][2], "6 por ano · com 1 acompanhante")
        self.clicar('#folhas [data-a="bler-voltar"]')
        self.assertEqual(self.folha(), "Colar mensagem")
        self.assertEqual(self.texto("#folhas .ia-prev b"), "beneficios.png", "a imagem continua")
        self.clicar('#folhas [data-a="bler-arq-rm"]')
        self.assertEqual(self.conta("#folhas .ia-prev"), 0)
        self.voltar()
        self.assertEqual(self.folha(), "Novo benefício", "o Voltar do celular volta para o Novo benefício")
        self.voltar()
        self.assertIsNone(self.folha())
        self.assertEqual(self.dados()["beneficios"], [])

    def test_ia_simulada_igual_a_do_servidor(self):
        import beneficios as B  # o tela_base põe gerencia/app no caminho
        texto = (self.TEXTO + "\nSala VIP liberada\n2 visitas ao lounge ao ano, com 2 acompanhantes\nR$ 50 de bônus\nSeguro celular; Cashback de 1%"
                 "\nAnuidade grátis com R$ 50 mil investidos\nSala VIP gastando R$ 3.000 por mês\nPlano Família por R$ 34,99 por mês\nPlano Anual por R$ 300 por ano")
        self.abrir_ben()
        js = self.js("T.simBeneficios(" + __import__("json").dumps(texto) + ")")
        self.assertEqual(js, B.limpar(B.simulados(texto), texto)[0])
        self.assertEqual(self.js("T.simMetas(" + __import__("json").dumps(texto) + ")"), B.limpar_metas(B.simulados(texto), texto)[0])
        t2 = texto + "\nPróximo nível: Black, a partir de R$ 100 mil investidos"
        self.assertEqual(self.js("T.simBeneficios(" + __import__("json").dumps(t2) + ")"), B.limpar(B.simulados(t2), t2)[0])
        self.assertEqual(self.js("T.simProximo(" + __import__("json").dumps(t2) + ")"), B.limpar_proximo(B.simulados(t2), t2), "1.74.2: o próximo nível")

    def test_oportunidades_na_mesma_leitura(self):
        """1.54: a leitura também acha o que a pessoa ganha a mais cumprindo uma condição; elas vêm embaixo, em
        Oportunidades, marcadas (a mesma condição já cadastrada vem desmarcada), e vão para Mais › Benefícios › Oportunidades."""
        ja = {"id": "mt-ja", "tipo": "gasto", "origem": "conta:k-ana", "valor": 3000, "periodo": "mes", "ganha": "Sala VIP"}
        self.abrir_ben(metas=[ja])
        self.ler_do_novo("conta:k-ana")
        self.preencher("#bler-txt", "Frete grátis\nAnuidade grátis com R$ 50 mil investidos\nSala VIP gastando R$ 3.000 por mês")
        self.ler()
        self.assertEqual(self.folha(), "Benefícios encontrados")
        self.assertEqual(self.texto("#folhas .bler-sec"), "Oportunidades")
        self.assertEqual(self.itens(), [[True, "Frete grátis", "Vantagem", ""], [True, "Sem anuidade", "Investindo R$ 50 mil", ""],
                                        [False, "Sala VIP", "Gastando R$ 3.000 por mês no crédito", "já cadastrado"]])
        self.assertEqual(self.texto('#folhas [data-a="bler-salvar"]'), "Adicionar 2")
        self.clicar('#folhas [data-a="bler-salvar"]')
        self.assertEqual(self.esperar_aviso("cadastrad"), "1 benefício e 1 oportunidade cadastrados")
        m = self.dados()["metas"][1]
        self.assertEqual({k: v for k, v in m.items() if k != "id"},
                         {"tipo": "investido", "origem": "conta:k-ana", "valor": 50000, "ganha": "Sem anuidade", "trecho": "Anuidade grátis com R$ 50 mil investidos"})
        # só oportunidades
        self.assertIsNone(self.folha(), "cadastrou: fecha também o Novo benefício")
        self.ler_do_novo()
        self.preencher("#bler-txt", "Plano Família por R$ 34,99 por mês")
        TestLerComIA.ler(self)
        self.assertEqual(self.folha(), "Oportunidades encontradas")
        self.assertEqual(self.conta("#folhas .bler-sec"), 0, "sem benefícios, sem o título")
        self.assertEqual(self.itens(), [[True, "Plano Família", "Plano Plano Família por R$ 34,99 por mês", ""]])
        self.clicar('#folhas [data-a="bler-meta"][data-v="0"]')
        self.assertTrue(self.js("document.querySelector('[data-a=\"bler-salvar\"]').disabled"), "nada marcado")
        self.clicar('#folhas [data-a="bler-meta"][data-v="0"]')
        self.clicar('#folhas [data-a="bler-salvar"]')
        self.assertEqual(self.esperar_aviso("cadastrada"), "Oportunidade cadastrada")
        # de uma assinatura: um plano que não custa mais que o de agora (R$ 110) não é oportunidade
        self.ler_do_novo("fixo:r-sol")
        self.preencher("#bler-txt", "Plano Básico por R$ 50 por mês\nPlano Família por R$ 150 por mês")
        self.ler()
        self.assertEqual([x[1] for x in self.itens()], ["Plano Família"])

    def test_1_108_o_mais_do_meio_cria_um_beneficio(self):
        """PADROES.md: o Adicionar do meio sabe onde está: em Mais › Benefícios, um benefício novo."""
        self.abrir_ben(ajustes={"corrigir": True, "ia": False})
        # 1.174.0 (o dono: "lá no de cima poder escolher se quer cadastrar beneficio ou oportunidade"): a escolha, com o
        # Benefício e a Oportunidade
        self.assertEqual((self.pg.get_attribute("#nav .add", "aria-label"), self.pg.get_attribute("#nav .add", "title")), ("Adicionar", "Adicionar"))
        self.clicar("#nav .add")
        self.assertEqual(self.folha(), "Adicionar")
        self.assertEqual(self.textos("#folhas .op-t b"), ["Benefício", "Oportunidade"])
        self.clicar('#folhas [data-a="ben-novo"]')
        self.assertEqual(self.folha(), "Novo benefício")
        self.js("(T.fecharFolha(true), true)")
        self.clicar("#nav .add")
        self.clicar('#folhas [data-a="meta-nova"]')
        self.assertEqual(self.folha(), "Nova oportunidade")

    def test_sem_ia_so_cadastrar(self):
        self.abrir_ben(ajustes={"corrigir": True, "ia": False})
        self.assertEqual(self.textos("#beneficios > .btn"), [], "1.174.0: sem o Novo benefício na tela (o Adicionar do alto)")
        self.abrir_ben([VIP], ajustes={"corrigir": True, "ia": False})
        self.assertEqual(self.textos("#beneficios > .btn, #ben-cartoes > .btn"), [], "1.174.0: também com benefícios")
        self.assertEqual(self.conta('[data-a="ben-ler"]'), 0)
        self.novo()
        self.assertEqual(self.conta('#folhas .imp-campo'), 0, "sem a IA, sem os quadrinhos")


class TestOportunidades(TelaBen):
    """1.54: Mais › Benefícios › Oportunidades: o que falta para ganhar mais, investindo (a anuidade grátis com R$ 50 mil
    investidos; o próximo nível da conta), gastando no cartão (a sala VIP gastando R$ 3 mil por mês) ou mudando de plano
    (o de 2 TB por R$ 130 em vez de R$ 110). Da mais perto para a mais longe; as que já dão no fim."""
    CDB = {"id": "i-cdb", "nome": "CDB", "banco": "b-azul", "conta": "k-ana", "titular": "meu", "valor": 45000, "data_valor": "2026-11-02", "indexador": "pre", "taxa": 10}
    ANUIDADE = {"id": "mt-anu", "tipo": "investido", "origem": "conta:k-ana", "valor": 50000, "ganha": "Sem anuidade"}
    VIP = {"id": "mt-vip", "tipo": "gasto", "origem": "conta:k-ana", "valor": 3000, "periodo": "mes", "ganha": "Sala VIP"}
    ESPACO = {"id": "mt-2tb", "tipo": "plano", "origem": "fixo:r-sol", "valor": 130, "periodo": "mes", "ganha": "Mais espaço", "plano": "2 TB"}
    CASHBACK = {"id": "mt-cb", "tipo": "gasto", "origem": "conta:k-ana", "valor": 2000, "periodo": "mes", "ganha": "Cashback"}

    def abrir_metas(self, metas=(), **mais):
        import copy
        bancos = copy.deepcopy(BANCOS)
        bancos[0]["contas"][1].update(meta_nivel="Black", meta_valor=100000)  # o próximo nível do Beto, em Editar banco
        compra = lambda dia, v: {"id": "l-" + dia, "tipo": "despesa", "descricao": "Compra", "valor": v, "data": dia, "cartao": True, "conta": "k-ana",  # noqa: E731
                                 "categoria": "c-mercado", "pago": True}
        d = base(bancos=bancos, recorrencias=[FIXO], investimentos=[self.CDB], metas=list(metas),
                 lancamentos=[compra("2026-07-10", 2400), compra("2026-08-10", 2500), compra("2026-09-10", 2600)])  # as faturas de ago, set e out
        d.update(mais)
        self.abrir(d, ui=BENS)

    def metas(self):
        return self.js("""[...document.querySelectorAll('#metas .ben-row')].map(r => [r.querySelector('.ben-t b').textContent, r.querySelector('.ben-t > span').textContent,
            (r.querySelector('.ben-v b') || {}).textContent || '', (r.querySelector('.ben-v small') || {}).textContent || ''])""")

    def test_lista_da_mais_perto_para_a_mais_longe(self):
        self.abrir_metas([self.CASHBACK, self.ESPACO, self.VIP, self.ANUIDADE])
        self.assertEqual(self.texto("#metas .mais-head h2"), "Para ganhar mais", "1.127.0: o cartão com o nome do que tem")
        self.assertEqual(self.metas(), [
            ["Sem anuidade", "Banco Azul · Ana · com R$ 50 mil investidos", "faltam R$ 5.000", "tem R$ 45 mil"],
            ["Sala VIP", "Banco Azul · Ana · gastando R$ 3.000 por mês no crédito", "faltam R$ 500", "média R$ 2.500"],
            ["Mais espaço", "Plano Sol · 2 TB por R$ 130,00 por mês", "+R$ 20,00", "por mês"],
            ["Nível Black", "Banco Azul · Beto · com R$ 100 mil investidos", "faltam R$ 100 mil", "tem R$ 0"],
            ["Cashback", "Banco Azul · Ana · gastando R$ 2.000 por mês no crédito", "Já dá", "média R$ 2.500"]])
        self.assertEqual(self.js("[...document.querySelectorAll('#metas .ben-barra i')].map(i => i.style.width)"), ["90%", "83.3%", "0%", "100%"])
        # o nível abre o banco (é de lá, em Editar banco); as outras, o formulário
        self.clicar('#metas [data-a="banco"]')
        self.assertEqual(self.folha(), "Editar banco")
        self.js("(T.fecharFolha(true), true)")
        self.clicar('#metas [data-a="meta-editar"][data-id="mt-vip"]')
        self.assertEqual(self.folha(), "Editar oportunidade")
        self.assertEqual(self.texto("#fmeta-st"), "Sua média no crédito: R$ 2.500 por mês. Faltam R$ 500.")

    def test_1_137_investindo_com_os_cartoes(self):
        """1.137.0 (o dono: "nas oportunidades o investindo não aparece o cartão para selecionar"): o Quais cartões também no
        Investindo, com o Nenhum de início; a conta sem cartão nenhum não tem o campo."""
        self.abrir_metas(bancos=BANCOS)
        TelaBen.novo(self, "meta-nova")
        self.preencher("#fmeta-ganha", "Cartão Black")
        self.preencher("#fmeta-valor", "50.000")
        self.assertEqual(self.conta('.folha [data-a="fmeta-cartao"]'), 0, "os cartões vêm depois da conta")
        self.clicar('.folha [data-a="fmeta-origem"][data-v="conta:k-ana"]')
        self.assertEqual(self.textos('.folha [data-a="fmeta-cartao"]'), ["Nenhum", "Débito", "Crédito"])
        self.assertEqual(self.textos('.folha [data-a="fmeta-cartao"][aria-checked="true"]'), ["Nenhum"])
        self.clicar('.folha [data-a="fmeta-cartao"][data-v="credito"]')
        self.clicar('.folha [data-a="fmeta-salvar"]:not([data-mais])')
        self.esperar_aviso("cadastrada")
        m = self.dados()["metas"][0]
        self.assertEqual([m["tipo"], m["cartoes"]], ["investido", ["credito"]])
        self.assertEqual(self.metas()[-1][1], "Banco Azul · Ana · com R$ 50 mil investidos · cartão de crédito")
        # o Nenhum não guarda a lista
        self.clicar('#metas [data-a="meta-editar"]')
        self.assertEqual(self.textos('.folha [data-a="fmeta-cartao"][aria-checked="true"]'), ["Crédito"])
        self.clicar('.folha [data-a="fmeta-cartao"][data-v="nenhum"]')
        self.clicar('.folha [data-a="fmeta-salvar"]:not([data-mais])')
        self.esperar_aviso("salva")
        self.assertNotIn("cartoes", self.dados()["metas"][0])
        self.assertEqual(self.metas()[-1][1], "Banco Azul · Ana · com R$ 50 mil investidos")
        # uma conta sem débito nem crédito: sem o campo
        sem = [dict(BANCOS[0]), {"id": "b-roxo", "nome": "Banco Roxo", "contas": [{"id": "k-roxo", "pessoa": "Beto", "cartao": False, "debito": False}]}]
        self.abrir_metas(bancos=sem)
        TelaBen.novo(self, "meta-nova")
        self.clicar('.folha [data-a="fmeta-origem"][data-v="conta:k-roxo"]')
        self.assertEqual(self.conta('.folha #fmeta-cartoes-l'), 0)

    def test_sem_como_saber(self):
        sem_cartao = dict(self.VIP, id="mt-x", origem="conta:k-verde")
        sem_fatura = dict(self.VIP, id="mt-y", origem="conta:k-beto")
        self.abrir_metas([sem_cartao, sem_fatura, dict(self.ANUIDADE, origem="conta:sumiu")], bancos=BANCOS)
        self.assertEqual([m[3] for m in self.metas()], ["A conta não tem esse cartão", "Sem gastos nos últimos 3 meses", "Diga de onde vem"])
        self.assertEqual(self.metas()[2][1], "Conta apagada · com R$ 50 mil investidos")

    def test_vazio(self):
        self.abrir_metas(bancos=BANCOS)
        self.assertEqual(self.texto("#metas .vazio"), "Nenhuma oportunidade. Toque em Adicionar.")
        # 1.142.0: a leitura com IA nos quadrinhos do alto da Nova oportunidade, como no Novo benefício; 1.174.0 (o dono: "botão
        # precisa sair daqui e ser o padrão lá de cima"): sem o Nova oportunidade no cartão, ela vem do Adicionar
        self.assertEqual(self.textos("#metas > .btn"), [])
        self.assertEqual(self.conta('[data-a="meta-ler"]'), 0)
        TelaBen.ler_do_novo(self, meta=True)
        self.assertEqual(self.folha(), "Colar mensagem")
        self.preencher("#bler-txt", "Plano Básico por R$ 50 por mês\nPlano Família por R$ 150 por mês")
        TestLerComIA.ler(self)
        self.assertEqual(self.folha(), "Oportunidades encontradas")
        self.clicar('#folhas [data-a="bler-salvar"]')
        self.assertEqual(self.esperar_aviso("cadastradas"), "2 oportunidades cadastradas")
        self.assertIsNone(self.folha(), "fecha também a Nova oportunidade")
        self.abrir_metas(bancos=BANCOS, ajustes={"corrigir": True, "ia": False})
        self.assertEqual(self.texto("#metas .vazio"), "Nenhuma oportunidade. Toque em Adicionar.")
        self.assertEqual(self.textos("#metas > .btn"), [])

    def test_1_127_1_os_campos_de_texto_fecham(self):
        """1.127.1 (o dono: "pede investido deve estar dentro do retraior"; "faltou opção de retrair aqui", no Plano): todo campo
        com título fecha, também os de texto, com o escrito ao lado; o O que ganha (o nome do que se cria) não fecha."""
        self.abrir_metas(bancos=BANCOS)
        TelaBen.novo(self, "meta-nova")
        self.assertEqual(self.conta('.folha .campo:has(#fmeta-ganha).dobra-c'), 0, "o nome não fecha")
        self.preencher("#fmeta-valor", "50.000")
        self.clicar('.folha .campo:has(#fmeta-valor) > label')
        self.assertEqual(self.conta('.folha .campo:has(#fmeta-valor).dobra-c.shut'), 1, "o Investimento pedido fecha")
        self.assertEqual(self.texto('.folha .campo:has(#fmeta-valor) > label .fl-val'), "· R$ 50.000")
        self.assertNotEqual(self.js("document.activeElement && document.activeElement.id"), "fmeta-valor", "o toque no título não põe o foco no campo")
        self.clicar('.folha .campo:has(#fmeta-valor) > label')
        self.assertEqual(self.conta('.folha .campo:has(#fmeta-valor).shut'), 0)
        self.clicar('.folha [data-a="fmeta-seg"][data-k="tipo"][data-v="plano"]')
        self.assertEqual(self.conta('.folha .campo:has(#fmeta-plano).dobra-c'), 1, "o Plano fecha")
        self.assertEqual(self.conta('.folha .campo:has(#fmeta-valor).dobra-c'), 1, "o Preço do plano fecha")
        self.assertEqual(self.texto('.folha .campo:has(#fmeta-plano) > label .fl-val'), "· Nenhum", "sem nada escrito; sem o (opcional)")
        # com o erro, o campo fica aberto
        self.preencher("#fmeta-valor", "")
        self.preencher("#fmeta-ganha", "Sala VIP")
        self.clicar('.folha .campo:has(#fmeta-valor) > label')
        self.assertEqual(self.conta('.folha .campo:has(#fmeta-valor).shut'), 1)
        self.clicar('.folha [data-a="fmeta-salvar"]:not([data-mais])')
        self.esperar_aviso("Diga o valor")
        self.assertEqual(self.conta('.folha .campo:has(#fmeta-valor).shut'), 0, "com o erro, aberto")
        self.assertEqual(self.js("JSON.parse(localStorage.getItem('gerencia.campos') || '[]').filter(k => /Preço|Pede/.test(k))"), ["c:Preço do plano"], "o aparelho lembra; aberto só pelo erro")
        self.clicar('.folha .campo:has(#fmeta-valor) > label')  # o toque tira do que o aparelho lembra (os outros testes escrevem nele)
        self.assertEqual(self.js("JSON.parse(localStorage.getItem('gerencia.campos') || '[]').filter(k => /Preço|Pede/.test(k))"), [])

    def test_cadastrar_editar_e_apagar(self):
        self.abrir_metas(bancos=BANCOS)
        TelaBen.novo(self, "meta-nova")
        self.assertEqual(self.folha(), "Nova oportunidade")
        origens = lambda: self.textos('.folha [data-a="fmeta-origem"]')  # noqa: E731
        # 1.135.0 (o dono: "qual conta parece estar mostrando cartões, conta é conta"): as contas, só Banco · Pessoa
        self.assertEqual(origens(), ["Banco Azul · Ana", "Banco Azul · Beto", "Banco Verde · Ana"], "investindo: todas as contas")
        self.assertEqual(self.texto(".folha #fmeta-origem-l"), "Qual conta")
        # 1.135.0 (o dono: "deixa a pessoa escrever o que quiser sem sugerir nada")
        self.assertEqual(self.conta('.folha #fmeta-ganha[data-sug], .folha #dl-meta'), 0, "o O que ganha sem sugestões")
        self.clicar('.folha [data-a="fmeta-salvar"]:not([data-mais])')
        self.assertEqual(self.esperar_aviso("Diga"), "Diga o que ganha.")
        self.preencher("#fmeta-ganha", "Sala VIP")
        self.clicar('.folha [data-a="fmeta-seg"][data-k="tipo"][data-v="gasto"]')
        self.assertEqual(origens(), ["Banco Azul · Ana", "Banco Azul · Beto", "Banco Verde · Ana"], "gastando: a conta primeiro (também a sem cartão de crédito)")
        self.assertEqual(self.texto(".folha #fmeta-origem-l"), "Qual conta")
        self.assertEqual(self.conta('.folha [data-a="fmeta-cartao"]'), 0, "os cartões vêm depois da conta")
        self.clicar('.folha [data-a="fmeta-salvar"]:not([data-mais])')
        self.assertEqual(self.esperar_aviso("Diga o valor"), "Diga o valor.")
        self.preencher("#fmeta-valor", "36.000")
        self.clicar('.folha [data-a="fmeta-seg"][data-k="periodo"][data-v="ano"]')
        self.clicar('.folha [data-a="fmeta-salvar"]:not([data-mais])')
        self.assertEqual(self.esperar_aviso("Escolha"), "Escolha a conta.")
        self.clicar('.folha [data-a="fmeta-origem"][data-v="conta:k-ana"]')
        # 1.135.0 (o dono: "pode ter gastos em débito por exemplo"): os cartões da conta, o débito e o crédito; 1.137.0 (o dono:
        # "quais cartões deve ter a opção nenhum, selecionada por padrão"; à pergunta, "Todo gasto da conta")
        cart = lambda: self.textos('.folha [data-a="fmeta-cartao"][aria-checked="true"]')  # noqa: E731
        self.assertEqual(self.texto(".folha #fmeta-cartoes-l"), "Quais cartões")
        self.assertEqual(self.textos('.folha [data-a="fmeta-cartao"]'), ["Nenhum", "Débito", "Crédito"])
        self.assertEqual(cart(), ["Nenhum"], "de início, o Nenhum")
        self.assertEqual(self.texto("#fmeta-st"), "Sua média na conta: R$ 2.500 por mês. Faltam R$ 500.", "R$ 36 mil por ano são R$ 3 mil por mês")
        self.clicar('.folha [data-a="fmeta-cartao"][data-v="credito"]')
        self.assertEqual(cart(), ["Crédito"], "um cartão tira o Nenhum")
        self.assertEqual(self.texto("#fmeta-st"), "Sua média no crédito: R$ 2.500 por mês. Faltam R$ 500.")
        self.preencher("#fmeta-valor", "24.000")
        self.assertEqual(self.texto("#fmeta-st"), "Sua média no crédito: R$ 2.500 por mês. Já dá.", "muda enquanto digita")
        self.clicar('.folha [data-a="fmeta-cartao"][data-v="debito"]')
        self.assertEqual(self.texto("#fmeta-st"), "Sua média no débito e no crédito: R$ 2.500 por mês. Já dá.")
        self.clicar('.folha [data-a="fmeta-cartao"][data-v="credito"]')
        self.assertEqual(self.texto("#fmeta-st"), "Sem gastos nos últimos 3 meses.", "só o débito: nada no débito")
        self.clicar('.folha [data-a="fmeta-cartao"][data-v="debito"]')
        self.assertEqual(cart(), ["Nenhum"], "sem nenhum cartão, volta o Nenhum")
        self.clicar('.folha [data-a="fmeta-cartao"][data-v="debito"]')
        self.clicar('.folha [data-a="fmeta-cartao"][data-v="credito"]')
        self.clicar('.folha [data-a="fmeta-cartao"][data-v="nenhum"]')
        self.assertEqual(cart(), ["Nenhum"], "o Nenhum tira os cartões")
        self.clicar('.folha [data-a="fmeta-cartao"][data-v="debito"]')
        self.clicar('.folha [data-a="fmeta-origem"][data-v="conta:k-verde"]')
        self.assertEqual(self.textos('.folha [data-a="fmeta-cartao"]'), ["Nenhum", "Débito"], "a conta sem cartão de crédito: só o débito")
        self.assertEqual(cart(), ["Débito"])
        self.clicar('.folha [data-a="fmeta-cartao"][data-v="nenhum"]')
        self.clicar('.folha [data-a="fmeta-origem"][data-v="conta:k-ana"]')
        self.assertEqual(cart(), ["Nenhum"])
        self.clicar('.folha [data-a="fmeta-salvar"]:not([data-mais])')
        self.assertEqual(self.esperar_aviso("cadastrada"), "Oportunidade cadastrada")
        m = self.dados()["metas"][0]
        self.assertEqual({k: v for k, v in m.items() if k != "id"},
                         {"tipo": "gasto", "origem": "conta:k-ana", "valor": 24000, "ganha": "Sala VIP", "periodo": "ano", "cartoes": []})
        self.assertEqual(self.metas()[-1], ["Sala VIP", "Banco Azul · Ana · gastando R$ 2.000 por mês na conta", "Já dá", "média R$ 2.500"])
        # mudar para outro plano: o fixo numa caixa de seleção (o dono: "se eu ter vários e varios fixos, vai mostrar 200 linhas")
        self.clicar('#metas [data-a="meta-editar"]')
        self.clicar('.folha [data-a="fmeta-seg"][data-k="tipo"][data-v="plano"]')
        self.assertEqual(origens(), [], "sem botões")
        self.assertEqual(self.textos('.folha select#fmeta-origem option'), ["Escolha", "Plano Sol"])
        self.assertEqual(self.texto(".folha #fmeta-origem-l"), "Qual assinatura")
        self.pg.select_option("#fmeta-origem", "fixo:r-sol")
        self.preencher("#fmeta-plano", "2 TB")
        self.preencher("#fmeta-valor", "130")
        self.clicar('.folha [data-a="fmeta-seg"][data-k="periodo"][data-v="mes"]')
        self.assertEqual(self.texto("#fmeta-st"), "Você paga R$ 110,00 por mês. São R$ 20,00 a mais.")
        self.clicar('.folha [data-a="fmeta-salvar"]:not([data-mais])')
        self.assertEqual(self.esperar_aviso("salva"), "Oportunidade salva")
        self.assertEqual([m["tipo"], m["plano"], m["valor"], "cartoes" in m] if (m := self.dados()["metas"][0]) else None, ["plano", "2 TB", 130, False])
        # 1.135.0 (o dono: "o botão de excluir do editar oportunidade está fora do padrão"): no pé, só a lixeira, antes do Salvar
        self.clicar('#metas [data-a="meta-editar"]')
        self.assertEqual(self.conta('.folha-cab [data-a="fmeta-excluir"]'), 0)
        self.assertEqual(self.pg.eval_on_selector_all('.folha-pe .btn', 'bs => bs.map(b => [b.dataset.a, b.textContent.trim(), b.getAttribute("aria-label")])'),
                         [["fmeta-excluir", "", "Apagar"], ["fmeta-salvar", "Salvar", None]])
        self.clicar('.folha-pe [data-a="fmeta-excluir"]')
        self.assertEqual(self.folha(), "Apagar oportunidade?")
        self.clicar('.folha-pe [data-a="confirmar"]')
        self.assertEqual(self.esperar_aviso("apagada"), "Oportunidade apagada")
        self.assertEqual(self.dados()["metas"], [])


class TestAvisosEContagem(TelaBen):
    def test_avisos_do_inicio(self):
        perto = dict(VIP, desde="2025-11-20")  # renova em 20/11/2026: o que sobrou vence em 19/11
        fixo_fim = dict(FIXO, fim="2026-10")
        self.abrir(base(bancos=BANCOS, recorrencias=[fixo_fim], beneficios=[perto, CREDITO]), ui={"tab": "inicio"})
        tela = " ".join(self.tela().split())
        self.assertIn("Benefício para usar Sala VIP (4) até 19/11", tela, "os dois usos foram neste período")
        self.assertIn("Benefício que vai parar Créditos de uso: o fixo Plano Sol acabou", tela)
        self.clicar('[data-a="mais-tela"][data-v="beneficios"]')
        self.assertEqual(self.js("[T.S.ui.tab, T.S.ui.maisTela]"), ["mais", "beneficios"])

    def test_contagem_nos_fixos_e_nos_bancos(self):
        self.abrir(base(bancos=BANCOS, recorrencias=[FIXO], beneficios=[VIP, CREDITO, SEGURO]), ui={"tab": "mais", "maisTela": "caixa"})
        self.assertIn("1 benefício", self.linha("#fixos .banco-row", "Plano Sol"))
        self.abrir(base(bancos=BANCOS, recorrencias=[FIXO], beneficios=[VIP, CREDITO, SEGURO]), ui={"tab": "mais", "maisTela": "bancos"})
        self.assertEqual(self.linha(".banco-row", "Banco Azul"), "B Banco Azul", "1.141.1: nos Bancos, só o nome")



VOA = {"id": "bn-voa", "tipo": "milhas", "nome": "Voa Mais", "pessoa": "Ana", "origem": "conta:k-ana", "saldo": 12300, "saldo_em": "2026-10-01",
       "nivel": "Prata", "proximo": {"nivel": "Ouro", "pede": 25000, "tem": 3200, "unidade": "milhas"},
       "vencem": [{"qtd": 2000, "data": "2026-12-31"}], "resgates": [{"nome": "Cidade A – Cidade B", "milhas": 7500}, {"nome": "Cidade A – Cidade C", "milhas": 12500}],
       "usos": [{"id": "u1", "data": "2026-10-20", "qtd": 1000}]}


class TestMilhas(TelaBen):
    """1.63.0: o tipo Milhas: o programa de uma pessoa, com o saldo, o nível, o que vence e o próximo nível (nas
    Oportunidades); Resgatei desconta; Ler com IA põe no formulário o que leu do print e da página do programa."""

    def test_lista_oportunidade_e_aviso(self):
        self.abrir_ben([VOA, VIP])
        self.assertEqual(self.textos("#beneficios .ben-grupo-cab b"), ["Milhas"], "as milhas em cima")
        self.assertEqual(self.textos("#ben-cartoes .ben-grupo-cab b")[0], "Banco Azul · Ana", "1.161.0: a do cartão, no Benefícios de Cartões")
        self.assertEqual(self.linhas()[0], ["Voa Mais · Ana", "Prata · vencem 2.000 em 31/12/2026 · dá para 1 troca", "11.300", "milhas"])
        meta = self.js("""(() => { const r = [...document.querySelectorAll('#metas .meta-row')].find(x => /Ouro/.test(x.textContent));
            return [r.querySelector('.ben-t b').textContent, r.querySelector('.ben-t > span').textContent, r.querySelector('.ben-v b').textContent, r.querySelector('.ben-v small').textContent]; })()""")
        self.assertEqual(meta, ["Nível Ouro", "Voa Mais · Ana · com 25.000 milhas qualificáveis", "faltam 21.800", "milhas · tem 3.200"])
        self.abrir(base(bancos=BANCOS, recorrencias=[FIXO], beneficios=[VOA]), ui={"tab": "inicio"})
        self.assertIn("Milhas que vencem Voa Mais · Ana: 2.000 em 31/12", " ".join(self.tela().split()))
        # com investimentos, o Início também mostra os avisos dos benefícios (1.63.0)
        inv = {"id": "i1", "nome": "CDB Azul", "banco": "b-azul", "tipo": "cdb", "indexador": "cdi_pct", "taxa": 100, "valor": 1000, "data_valor": "2026-11-01", "inicio": "2026-01-01"}
        self.abrir(base(bancos=BANCOS, recorrencias=[FIXO], beneficios=[VOA], investimentos=[inv]), ui={"tab": "inicio"})
        self.assertIn("Milhas que vencem Voa Mais · Ana: 2.000 em 31/12", " ".join(self.tela().split()))

    def test_resgatei_desconta(self):
        self.abrir_ben([VOA])
        self.assertEqual(self.texto("#beneficios .mil-row .ben-usar"), "Resgatei")
        self.clicar('#beneficios .mil-row [data-a="ben-usar"]')
        self.assertEqual(self.folha(), "Quantas milhas resgatou de Voa Mais · Ana?")
        self.preencher("#fben-usou", "500")
        self.clicar('#folhas [data-a="fben-usou"]')
        self.assertEqual(self.esperar_aviso("Voa Mais"), "Voa Mais · Ana: ficam 10.800 milhas")
        self.assertEqual(self.linhas()[0][2], "10.800")

    def test_cadastrar_lendo_o_print_e_a_pagina(self):
        self.abrir_ben([])
        self.novo()
        self.clicar('#folhas [data-a="fben-seg"][data-k="tipo"][data-v="milhas"]')
        # 1.142.0 (o dono: "não entendi pq editar benefício vira editar milha, é tudo benefício"): o mesmo título
        self.assertEqual(self.folha(), "Novo benefício")
        self.assertEqual(self.js("[...document.querySelectorAll('#folhas .folha-corpo > .campo')].slice(0, 3).map(c => c.matches('.imp-campo') ? 'ia' : c.querySelector('#fben-nome') ? 'nome' : c.querySelector('[data-k=\"tipo\"]') ? 'tipo' : '?')"),
                         ["nome", "ia", "tipo"], "o Nome em primeiro, a leitura e o Tipo nos mesmos lugares")
        self.preencher("#fben-nome", "Voa Mais")
        self.preencher("#fben-pessoa", "Ana")
        # o print da conta (aqui, o texto dele): saldo, nível, qualificáveis e o que vence
        self.clicar('#folhas .imp-tile[data-ini="texto"]')
        self.assertEqual(self.folha(), "Colar mensagem")
        self.assertEqual(self.js("document.querySelectorAll('#folhas [data-a=\"bler-origem\"]').length"), 0, "sem De onde vêm")
        self.preencher("#bler-txt", "Saldo: 12.000 milhas\nNível: Prata\nMilhas qualificáveis: 5.000\n3.000 milhas vencem em 31/01/2027")
        TestLerComIA.ler(self)
        self.assertEqual(self.folha(), "Novo benefício", "volta ao formulário")
        self.assertEqual(self.esperar_aviso("Lido"), "Lido: saldo, nível, qualificáveis, o que vence. Confira e salve.")
        self.assertEqual([self.js(f"document.getElementById('{i}').value") for i in ("fben-saldo", "fben-nivel", "fben-tem", "fben-venc", "fben-venc-data")],
                         ["12.000", "Prata", "5.000", "3.000", "2027-01-31"], "1.192.0: com o ponto de milhar")
        # a página do programa: o próximo nível, as vantagens, a tabela de resgate e como trocar
        self.clicar('#folhas .imp-tile[data-ini="texto"]')
        self.preencher("#bler-txt", "voamais.exemplo/niveis")
        TestLerComIA.ler(self)
        self.assertEqual(self.esperar_aviso("Lido"), "Lido: próximo nível, 2 vantagens, 3 trocas, como trocar. Confira e salve.")
        self.assertEqual(self.js("document.getElementById('fmil-st').textContent"), "Faltam 20.000 milhas qualificáveis para o Ouro.")
        trocas = self.js("[...document.querySelectorAll('#folhas .mil-lista li')].filter(l => l.querySelector('b')).map(l => [...l.children].map(c => c.textContent).join(' '))")
        self.assertEqual(trocas[:3], ["Cidade A – Cidade B 7.500 já dá", "Cidade A – Cidade C 12.500 faltam 500", "Cidade A – Cidade D 30.000 faltam 18.000"])
        self.clicar('#folhas [data-a="fben-salvar"]:not([data-mais])')
        self.esperar()
        b = self.dados()["beneficios"][0]
        self.assertEqual({k: b.get(k) for k in ("tipo", "nome", "pessoa", "saldo", "saldo_em", "nivel", "proximo", "vencem", "url")},
                         {"tipo": "milhas", "nome": "Voa Mais", "pessoa": "Ana", "saldo": 12000, "saldo_em": "2026-11-02", "nivel": "Prata",
                          "proximo": {"nivel": "Ouro", "pede": 25000, "tem": 5000, "unidade": "milhas"}, "vencem": [{"qtd": 3000, "data": "2027-01-31"}],
                          "url": "https://voamais.exemplo/niveis"})
        self.assertEqual((len(b["vantagens"]), [r["milhas"] for r in b["resgates"]], b["como"]),
                         (2, [7500, 12500, 30000], ["Resgate no site ou no app, em Usar milhas"]))
        self.assertEqual(self.linhas()[0], ["Voa Mais · Ana", "Prata · vencem 3.000 em 31/01/2027 · dá para 1 troca", "12.000", "milhas"])

    def test_editar_e_apagar(self):
        self.abrir_ben([dict(VOA, vencem=[{"qtd": 2000, "data": "2026-12-31"}, {"qtd": 700, "data": "2027-03-31"}])])
        self.clicar('#beneficios .mil-row [data-a="ben-editar"]')
        self.assertEqual(self.folha(), "Editar benefício")
        self.assertEqual(self.js("document.querySelectorAll('#folhas [data-a=\"fben-seg\"][data-k=\"tipo\"]').length"), 0, "sem trocar o tipo")
        self.assertEqual(self.conta('#folhas .imp-campo'), 1, "nas milhas, a leitura com IA no alto também ao editar (atualiza o saldo)")
        self.assertEqual(self.js("document.getElementById('fmil-st').textContent"), "Faltam 21.800 milhas qualificáveis para o Ouro.")
        self.assertIn("Hoje: 11.300 milhas, com os resgates.", self.folha_texto())
        self.clicar('#folhas [data-a="fmil-lote-rm"]')
        self.clicar('#folhas [data-a="fben-salvar"]:not([data-mais])')
        self.esperar()
        b = self.dados()["beneficios"][0]
        self.assertEqual((b["vencem"], b["saldo_em"]), ([{"qtd": 2000, "data": "2026-12-31"}], "2026-10-01"), "o saldo não mudou: a data dele fica")
        self.clicar('#beneficios .mil-row [data-a="ben-editar"]')
        self.clicar('#folhas [data-a="fben-excluir"]')
        self.assertIn("Voa Mais · Ana sai da lista, com os resgates.", self.folha_texto())


if __name__ == "__main__":
    unittest.main()


# 1.64.0: o que /api/promocoes devolve (serviços e preços inventados)
PROMOS = {"ligado": True, "conferindo": False, "atualizado": "2026-11-02T08:01:00-03:00", "inventaria": True, "aparelhos": ["TV LG", "PlayStation", "celular"],
          "promocoes": [{"id": "promo:cine_lua:a", "servico": "cine_lua", "nome": "Cine Lua", "url": "https://example.com/cine-lua", "plano": "Padrão",
                         "preco": 9.9, "meses": 3, "normal": 29.9, "ate": "2026-11-30", "quem": "novos assinantes", "visto": "2026-11-01"},
                        {"id": "promo:nuvem:b", "servico": "nuvem", "nome": "Nuvem Jogos", "url": "https://example.com/nuvem", "plano": "Mensal",
                         "preco": 19.9, "meses": 0, "normal": 39.9, "ate": "", "quem": "", "visto": "2026-10-10", "paga": 39.9}],
          "servicos": [{"id": "cine_lua", "nome": "Cine Lua", "tipo": "video", "url": "https://example.com/cine-lua", "status": "ok", "promocoes": 1},
                       {"id": "nuvem", "nome": "Nuvem Jogos", "tipo": "jogos", "url": "https://example.com/nuvem", "status": "ok", "promocoes": 1},
                       {"id": "tela", "nome": "Tela Azul", "tipo": "video", "url": "https://example.com/tela", "status": "sem_precos", "promocoes": 0},
                       {"id": "som", "nome": "Som Mais", "tipo": "musica", "url": "https://example.com/som", "status": "sem_acesso", "promocoes": 0}],
          "fora": ["Console Online"]}


class TestPromocoes(TelaBen):
    """1.64.0: as assinaturas em promoção no alto das Oportunidades (Mais › Benefícios), conferidas na página oficial pelo
    servidor; a nova entra nos Avisos da Agora; somem sem a IA ou sem as Dicas de economia."""

    def abrir_p(self, promos=PROMOS, ui=BENS, **aj):
        d = base(bancos=BANCOS, recorrencias=[FIXO], beneficios=[VIP])
        d["ajustes"].update(aj)
        self.abrir(d, ui=ui, promos=promos)

    def test_no_alto_das_oportunidades(self):
        self.abrir_p()
        # 1.127.0 (o dono: "assinaturas em promoção e para ganhar mais são seções… nos padrões das outras telas"): dois cartões
        self.assertEqual(self.texto("#promocoes .mais-head h2"), "Assinaturas em promoção")
        self.assertEqual(self.texto("#metas .mais-head h2"), "Para ganhar mais")
        self.assertEqual(self.js("document.getElementById('promocoes').nextElementSibling.id"), "metas", "a promoção logo antes")
        self.assertEqual(self.conta("#metas .ben-grupo-cab"), 0, "sem os grupos de dentro de antes")
        self.assertEqual(self.texto("#metas .painel-lead"), "O que falta para ganhar mais: investindo, gastando ou mudando de plano.")
        linhas = self.js("""[...document.querySelectorAll('#promocoes .promo-row')].map(r => [r.querySelector('.ben-t b').textContent, r.querySelector('.ben-t > span').textContent,
            r.querySelector('.ben-v b').textContent, r.querySelector('.ben-v small').textContent, r.querySelector('a').getAttribute('href'), r.querySelector('a').target])""")
        self.assertEqual([[" ".join(x.split()) for x in l[:4]] + l[4:] for l in linhas], [
            ["Cine Luanova", "Padrão · por 3 meses · novos assinantes · até 30/11", "R$ 9,90", "de R$ 29,90", "https://example.com/cine-lua", "_blank"],
            ["Nuvem Jogos", "Mensal · você paga R$ 39,90", "R$ 19,90", "de R$ 39,90", "https://example.com/nuvem", "_blank"]], "o toque abre a página oficial")
        st = " ".join(self.texto("#promocoes .promo-st").split())
        self.assertEqual(st, "2 assinaturas conferidas hoje, às 08:01. Nos seus aparelhos: TV LG, PlayStation e celular.")
        # 1.138.0 (o dono: "botão conferir agora das assinaturas no botão padrão à direita"): o botão embaixo da linha
        # 1.141.0 (o dono: "sem como conferir deixa acima do conferir agora"): a linha, o Sem como conferir e o botão
        self.assertEqual(self.texto('#promocoes .promo-st + .recolhido[data-rec="promo-sem"] + .dica-btns > .btn.out[data-a="promo-conferir"]'), "Conferir agora")
        # 1.135.0 (o dono: "se é fora dos aparelhos não interessa, pode tirar"): sem o Fora dos seus aparelhos
        self.assertEqual(self.textos("#promocoes .recolhido-t"), ["Sem como conferir (2)"], "recolhidos no fim")
        self.clicar('#promocoes [data-a="recolher"][data-v="promo-sem"]')
        self.assertEqual([" ".join(x.split()) for x in self.textos("#promocoes .promo-sem-l")],
                         ["Tela Azul o preço em reais só aparece no navegador", "Som Mais o site não deixa o app abrir a página"],
                         "1.70.0: o motivo escrito pelo que acontece")
        self.assertEqual(self.texto("#metas .vazio"), "Nenhuma oportunidade. Toque em Adicionar.", "as oportunidades de antes continuam, no cartão delas")
        self.assertEqual(self.js("getComputedStyle(document.querySelector('#promocoes .promo-sem-lista')).gridTemplateColumns.split(' ').length"), 1,
                         "no celular, uma coluna")

    def test_1_141_sem_como_conferir_em_duas_colunas(self):
        """1.141.0 (o dono: "coloca em 2 colunas quando eu abrir de tela grande"): a partir de 1000 px, duas colunas com a
        linha fina em pé entre elas, e o botão logo embaixo."""
        self.pg.set_viewport_size({"width": 1280, "height": 900})
        self.addCleanup(lambda: self.pg.set_viewport_size({"width": self.LARGURA, "height": self.ALTURA}))
        tres = dict(PROMOS, servicos=PROMOS["servicos"] + [{"id": "radio", "nome": "Rádio Lua", "tipo": "musica", "url": "https://example.com/radio",
                                                            "status": "sem_precos", "promocoes": 0}])
        self.abrir_p(tres)
        self.clicar('#promocoes [data-a="recolher"][data-v="promo-sem"]')
        g = self.js("""(() => { const l = [...document.querySelectorAll('#promocoes .promo-sem-l')].map(e => e.getBoundingClientRect());
            const st = [...document.querySelectorAll('#promocoes .promo-sem-l')].map(e => getComputedStyle(e).boxShadow);
            const b = document.querySelector('#promocoes [data-a="promo-conferir"]').getBoundingClientRect();
            return {cols: getComputedStyle(document.querySelector('#promocoes .promo-sem-lista')).gridTemplateColumns.split(' ').length,
                    mesmaLinha: Math.abs(l[0].top - l[1].top) < 2, segunda: l[2].left === l[0].left, sombra: st,
                    botaoDepois: b.top >= Math.max(...l.map(r => r.bottom))}; })()""")
        self.assertEqual((g["cols"], g["mesmaLinha"], g["segunda"], g["botaoDepois"]), (2, True, True, True))
        self.assertNotEqual(g["sombra"][0], "none", "a linha em pé na da esquerda")
        self.assertEqual(g["sombra"][1:], ["none", "none"], "a da direita e a última sozinha, sem")
        self.clicar('#promocoes [data-a="recolher"][data-v="promo-sem"]')

    def test_1_70_achada_pela_busca_da_ia(self):
        """A página não trouxe o preço em reais: a busca da IA achou; a linha diz e o toque abre a página onde ela viu."""
        busca = {"id": "promo:tela:c", "servico": "tela", "nome": "Tela Azul", "url": "https://www.example.com/tela/planos", "plano": "Padrão",
                 "preco": 14.9, "meses": 2, "normal": 34.9, "ate": "", "quem": "", "visto": "2026-11-02", "busca": True}
        servs = [dict(x, status="ok", busca=True, promocoes=1) if x["id"] == "tela" else x for x in PROMOS["servicos"]]
        servs.append({"id": "jogo", "nome": "Jogo Mais", "tipo": "jogos", "url": "https://example.com/jogo", "status": "busca_vazia", "promocoes": 0, "busca": True})
        self.abrir_p(dict(PROMOS, promocoes=[busca] + PROMOS["promocoes"], servicos=servs))
        r = self.js("""(() => { const r = document.querySelector('#promocoes .promo-row'); return [r.querySelector('.ben-t > span').textContent, r.querySelector('a').getAttribute('href')]; })()""")
        self.assertEqual(r, ["Padrão · por 2 meses · pela busca da IA", "https://www.example.com/tela/planos"])
        self.assertIn("3 assinaturas conferidas hoje", " ".join(self.texto("#promocoes .promo-st").split()), "a achada pela busca conta como conferida")
        self.clicar('#promocoes [data-a="recolher"][data-v="promo-sem"]')
        self.assertEqual([" ".join(x.split()) for x in self.textos("#promocoes .promo-sem-l")],
                         ["Som Mais o site não deixa o app abrir a página", "Jogo Mais nem a busca da IA achou o preço por mês"])
        self.clicar('#promocoes [data-a="recolher"][data-v="promo-sem"]')  # recolhe de novo (fica aberto até sair do app)

    def test_1_136_de_parceiro(self):
        """1.136.0 (o dono: "o app passa a aceitar promoção de parceiro… mostrando onde ela foi vista"): a linha diz onde e o
        toque abre a página onde a IA viu; a busca que não deu fica em Sem como conferir."""
        parc = {"id": "promo:som:p:d", "servico": "som", "nome": "Som Mais", "url": "https://loja.exemplo.com/som", "plano": "Individual",
                "preco": 4.9, "meses": 3, "normal": 21.9, "ate": "", "quem": "", "visto": "2026-11-02", "onde": "Loja Exemplo", "parceiro": True}
        self.abrir_p(dict(PROMOS, promocoes=[parc] + PROMOS["promocoes"], parceiros="sem_busca"))
        r = self.js("""(() => { const r = document.querySelector('#promocoes .promo-row'); return [r.querySelector('.ben-t > span').textContent, r.querySelector('a').getAttribute('href')]; })()""")
        self.assertEqual(r, ["Individual · por 3 meses · em Loja Exemplo", "https://loja.exemplo.com/som"])
        self.assertEqual(self.textos("#promocoes .recolhido-t"), ["Sem como conferir (3)"])
        self.clicar('#promocoes [data-a="recolher"][data-v="promo-sem"]')
        self.assertEqual([" ".join(x.split()) for x in self.textos("#promocoes .promo-sem-l")][-1], "Promoções de parceiros a IA não busca na web")
        self.assertEqual(self.conta("#promocoes .promo-sem-l:last-child a"), 0, "sem link")
        self.clicar('#promocoes [data-a="recolher"][data-v="promo-sem"]')

    def test_nenhuma_e_conferindo(self):
        self.abrir_p(dict(PROMOS, promocoes=[], fora=[]))
        self.assertEqual(self.texto("#promocoes .promo-vazio"), "Nenhuma agora.")
        self.assertEqual(self.textos("#promocoes .recolhido-t"), ["Sem como conferir (2)"])
        self.abrir_p(dict(PROMOS, promocoes=[], conferindo=True, atualizado=None, aparelhos=[]))
        self.assertEqual(self.texto("#promocoes .promo-vazio"), "Conferindo as páginas oficiais…")
        self.assertEqual(" ".join(self.texto("#promocoes .promo-st").split()), "Conferindo as páginas oficiais…")
        self.assertEqual(self.js("""(b => [b.disabled, b.textContent.trim()])(document.querySelector('#promocoes [data-a="promo-conferir"]'))"""), [True, "Conferindo…"], "parado enquanto confere")
        self.abrir_p(dict(PROMOS, atualizado="2026-10-30T09:00:00-03:00", aparelhos=[]))
        self.assertEqual(" ".join(self.texto("#promocoes .promo-st").split()), "2 assinaturas conferidas em 30/10.", "sem o InventarIA, sem os aparelhos")

    def test_1_164_a_da_vez_e_quantas_faltam(self):
        """1.164.0 (o dono, com o print do Conferindo as páginas oficiais…: "Pq não mostra igual no pesquisas com ia, qual app
        está verificando e o que falta para acabar?"): enquanto confere, a assinatura da vez, «3 de 8» e a barra do que já foi;
        os aparelhos ficam embaixo."""
        self.abrir_p(dict(PROMOS, conferindo=True, progresso={"atual": "Som Mais", "feitos": 2, "total": 8}))
        r = self.js("""(() => { const p = document.querySelector('#promocoes .conf-prog'), b = p.querySelector('.prog');
            return [p.querySelector('p').textContent.replace(/\\s+/g, ' ').trim(), p.querySelector('b').textContent, b.getAttribute('aria-valuenow'), b.querySelector('i').style.width,
                    [...document.querySelectorAll('#promocoes .promo-st')].map((x) => x.textContent.trim())]; })()""")
        self.assertEqual(r[:4], ["Conferindo Som Mais · 3 de 8", "Som Mais", "25", "25%"])
        self.assertEqual(len(r[4]), 1 if PROMOS.get("aparelhos") else 0)
        self.assertEqual(self.js("""(b => [b.disabled, b.textContent.trim()])(document.querySelector('#promocoes [data-a="promo-conferir"]'))"""), [True, "Conferindo…"])

    def test_conferir_agora(self):
        self.abrir_p()
        self.js("(window.__nConf = 0, T.api.promosConferir = async () => { window.__nConf++; return Object.assign({}, T.S.promos, {conferindo: false, promocoes: []}); }, true)")
        self.clicar('#promocoes [data-a="promo-conferir"]')
        self.pg.wait_for_function("window.__nConf === 1 && !!document.querySelector('#promocoes .promo-vazio')")
        self.assertEqual(self.texto("#promocoes .promo-vazio"), "Nenhuma agora.")

    def test_some_sem_ia(self):
        self.abrir_p(ia=False)
        self.assertEqual(self.js("document.querySelectorAll('#app .promo-grupo').length"), 0)
        self.assertEqual(self.conta("#promocoes"), 0)
        self.abrir_p(dicas=False)
        self.assertEqual(self.js("document.querySelectorAll('#app .promo-grupo').length"), 1, "1.64.2: não dependem das Dicas de economia")

    def test_desligado_no_servidor(self):
        self.abrir_p({"ligado": False})
        self.assertEqual(self.js("document.querySelectorAll('#app .promo-grupo').length"), 0)

    def test_a_nova_vai_para_os_avisos_da_agora(self):
        self.abrir_p(ui={"tab": "inicio"})
        t = " ".join(self.tela().split())
        self.assertIn("Assinatura em promoção Cine Lua: R$ 9,90 por mês por 3 meses", t, "a dos últimos 7 dias")
        self.assertNotIn("Nuvem Jogos", t, "a de antes não")
        self.abrir_p(dict(PROMOS, promocoes=[dict(PROMOS["promocoes"][0]), dict(PROMOS["promocoes"][1], visto="2026-11-02")]), ui={"tab": "inicio"})
        self.assertIn("2 assinaturas em promoção", " ".join(self.tela().split()))
        self.clicar('#app .op[data-v="beneficios"]')
        self.assertEqual(self.js("T.S.ui.maisTela"), "beneficios", "o toque abre os Benefícios")

    def test_o_aviso_do_celular_abre_as_oportunidades(self):
        self.abrir_p(ui={"tab": "inicio"})
        self.js("(T.ROTA_HA = '/promocoes', T.irRotaHA(), true)")
        self.esperar()
        self.assertEqual(self.js("[T.S.ui.tab, T.S.ui.maisTela]"), ["mais", "beneficios"])

    def test_na_previa_vem_o_exemplo(self):
        self.abrir_p(ui=BENS)
        self.js("(T.S.promos = undefined, T.render(), true)")
        self.pg.wait_for_function("!!document.querySelector('#promocoes .promo-row')")
        self.assertEqual(self.textos("#promocoes .promo-row .ben-t b")[1], "Nuvem Jogos", "os serviços inventados da prévia")
        self.js("(T.S.promos = null, true)")


class TestBeneficios1138(TelaBen):
    """1.138.0: a janela do benefício não pula ao tocar nas escolhas; o Explicar com IA no fim; os Usos deste período com o
    resumo fora do nome; as linhas de cada grupo no quadro recuado."""

    def quadros(self):
        self.js("new Promise(r => requestAnimationFrame(() => requestAnimationFrame(r)))")

    def test_a_janela_nao_pula_ao_tocar_nas_escolhas(self):
        """O dono: "conforme vou clicando nas opções dos benefícios o scroll vai se mexendo sozinho para baixo"."""
        self.abrir_ben([VIP, CREDITO, SEGURO])
        self.clicar('[data-a="ben-editar"]')
        lugar = "[Math.round(document.querySelector('#fben-obs').getBoundingClientRect().top), document.querySelector('#folhas .folha-corpo').scrollTop]"
        for alvo in (150, 400):
            self.js(f"(document.querySelector('#folhas .folha-corpo').scrollTop = {alvo}, true)")
            self.quadros()
            antes = self.js(lugar)
            for v in ("mes", "ano", "mes"):
                # o toque pelo próprio botão: o clique do Playwright rola a janela até ele quando ele está na beirada
                self.js(f"""(document.querySelector('#folhas [data-a="fben-seg"][data-k="renova"][data-v="{v}"]').click(), true)""")
                self.quadros()
                self.assertEqual(self.js(lugar), antes, f"rolada em {alvo}, o toque em {v} deixa a janela onde estava")

    def test_explicar_no_fim_e_os_usos(self):
        """O dono: "colocar a parte da IA abaixo e o uso em uma opção retraível"."""
        self.addCleanup(lambda: self.js("(localStorage.removeItem('gerencia.campos'), T.CAMPOS_F = null, true)"))
        self.abrir_ben([VIP])
        self.clicar('[data-a="ben-editar"]')
        ordem = self.js("[...document.querySelector('#folhas .folha-corpo').children].map(x => x.matches('.ben-usos') ? 'usos' : x.matches('.ben-explicar') ? 'ia' : '').filter(Boolean)")
        self.assertEqual(ordem, ["usos", "ia"], "o Explicar com IA depois dos usos, no fim")
        u = '#folhas .ben-usos.dobra-c'
        self.assertEqual(self.texto(u + ' > .lbl > .fl-val'), "· 1 de 6")
        self.clicar(u + ' > .lbl')
        self.assertEqual(self.conta(u + '.shut'), 1, "fecha pelo título")
        self.assertEqual(self.conta(u + ' .ben-uso:visible'), 0)
        self.assertEqual(self.texto(u + ' > .lbl > .fl-val'), "· 1 de 6", "fechado, o resumo ao lado")
        self.clicar(u + ' > .lbl')
        self.assertEqual(self.conta(u + ' .ben-uso:visible'), 1)

    def test_os_grupos_no_quadro_recuado(self):
        """O dono: "as sub opções informações devem ficar com aumento de recuo igual os outros padrões"."""
        self.abrir_ben([VIP, CREDITO, SEGURO])
        g = '#ben-cartoes .ben-grupo[data-dobra="ben-g:conta:k-ana"]'
        self.assertEqual(self.conta(g + ' > .sub-op > .sub-box > .ben-row'), 2)
        recuo = self.js(f"document.querySelector('{g} .sub-box').getBoundingClientRect().left - document.querySelector('{g} > .ben-grupo-cab').getBoundingClientRect().left")
        self.assertGreaterEqual(recuo, 20, "recuado, como as sub-opções")
        self.assertEqual(self.js(f"[...document.querySelectorAll('{g} .ben-row')].map(r => getComputedStyle(r).borderBottomWidth)"), ["1px", "0px"], "a linha entre uma e outra, sem a do fim")
        self.assertEqual(self.conta('#beneficios .ben-grupo > .ben-row'), 0, "nenhuma linha solta")

    def test_1_142_no_celular_estreito(self):
        """1.142.0: em 320 px, o nome na linha toda (quebrava letra por letra) e o valor e o Usei embaixo, à direita; em 390 px,
        tudo numa linha, como antes."""
        for w, quebra in ((320, True), (390, False)):
            self.pg.set_viewport_size({"width": w, "height": 900})
            self.addCleanup(lambda: self.pg.set_viewport_size({"width": self.LARGURA, "height": self.ALTURA}))
            self.abrir_ben([VIP, CREDITO, SEGURO])
            m = self.js("""[...document.querySelectorAll('.mais-painel .ben-box .ben-row')].filter(r => r.querySelector('.ben-usar')).map(r => {
              const t = r.querySelector('.ben-t').getBoundingClientRect(), u = r.querySelector('.ben-usar').getBoundingClientRect(), x = r.getBoundingClientRect();
              return [Math.round(t.width), u.top >= t.bottom - 1, Math.round(x.right - u.right), document.documentElement.scrollWidth <= innerWidth]; })""")
            self.assertEqual(len(m), 2)
            for t_w, embaixo, dir_, cabe in m:
                self.assertEqual(embaixo, quebra, f"{w}px: o Usei {'embaixo' if quebra else 'ao lado'} ({m})")
                self.assertGreaterEqual(t_w, 70 if not quebra else 180, f"{w}px: o nome com lugar ({m})")
                self.assertLessEqual(dir_, 1, f"{w}px: o Usei à direita ({m})")
                self.assertTrue(cabe)


class TestBeneficios1138Largo(TelaBen):
    LARGURA = 1400

    def test_conferir_agora_a_direita(self):
        """O dono: "botão conferir agora das assinaturas no botão padrão à direita"."""
        d = base(bancos=BANCOS, recorrencias=[FIXO], beneficios=[VIP])
        self.abrir(d, ui=BENS, promos=PROMOS)
        r = self.js("""(() => { const b = document.querySelector('#promocoes [data-a="promo-conferir"]').getBoundingClientRect(),
            c = document.querySelector('#promocoes').getBoundingClientRect(); return [Math.round(b.width), Math.round(c.right - b.right), Math.round(b.height)]; })()""")
        self.assertEqual(r[0], 280)
        self.assertLess(r[1], 40, "à direita do cartão")
        self.assertEqual(r[2], 50)


class TestBeneficios1139(TelaBen):
    """1.139.0: as escolhas em botões do mesmo tamanho; o Tipo volta depois de escolher Milhas num benefício salvo."""

    def test_milhas_e_volta(self):
        """O dono: "quando seleciono milha a tela buga e não deixa eu alterar o tipo de volta até fechar e abrir"."""
        self.abrir_ben([VIP])
        self.clicar('#app [data-a="ben-editar"]')
        self.clicar('#folhas [data-a="fben-seg"][data-k="tipo"][data-v="milhas"]')
        self.assertEqual(self.folha(), "Editar benefício")
        self.assertEqual(self.conta('#folhas [data-a="fben-seg"][data-k="tipo"][data-v="contagem"]'), 1, "o Tipo continua")
        self.assertEqual(self.conta('#folhas .imp-campo'), 1)
        self.clicar('#folhas [data-a="fben-seg"][data-k="tipo"][data-v="contagem"]')
        self.assertEqual(self.folha(), "Editar benefício")
        self.assertEqual(self.conta("#folhas .imp-campo"), 1, "1.143.0: a leitura com IA no alto também ao editar")
        self.assertEqual(self.pg.input_value("#fben-nome"), "Sala VIP")
        self.assertEqual(self.pg.input_value("#fben-total"), "6", "o que estava continua")
        self.clicar('#folhas [data-a="fben-salvar"]:not([data-mais])')
        self.esperar()
        b = self.dados()["beneficios"][0]
        self.assertEqual((b["tipo"], b["total"]), ("contagem", 6))
        self.assertEqual(self.erros, [])

    def test_programa_de_milhas_salvo_sem_o_tipo(self):
        mil = {"id": "bn-mil", "tipo": "milhas", "nome": "Voa Mais", "pessoa": "Ana", "origem": "", "saldo": 1000, "saldo_em": "2026-10-01", "usos": []}
        self.abrir_ben([mil])
        self.clicar('#app [data-a="ben-editar"]')
        self.assertEqual(self.folha(), "Editar benefício")
        self.assertEqual(self.conta('#folhas [data-a="fben-seg"][data-k="tipo"]'), 0, "um programa salvo não troca de tipo")

    def test_escolhas_do_mesmo_tamanho(self):
        """O dono, com o print do De onde vem e do Tipo: "e esses botões tortos? o que já combinamos?"."""
        self.abrir_ben([VIP])
        self.clicar('#app [data-a="ben-editar"]')
        ws = self.js("[...document.querySelectorAll('#folhas .seg:not(.bc-abas)')].map(s => [...s.children].map(b => Math.round(b.getBoundingClientRect().width)))")
        self.assertTrue(ws)
        for w in ws:
            self.assertLessEqual(max(w) - min(w), 1, w)

    def test_cartoes_da_conta(self):
        """O dono: "pq no benefício quando seleciono a conta com cartão ele não mostra?": os cartões da conta embaixo, como na
        oportunidade."""
        self.abrir_ben([VIP])
        self.clicar('#app [data-a="ben-editar"]')
        self.assertEqual(self.textos('#folhas [data-a="fben-cartao"]'), ["Nenhum", "Débito", "Crédito"])
        self.assertEqual(self.textos('#folhas [data-a="fben-cartao"].on'), ["Nenhum"], "o Nenhum de início")
        self.clicar('#folhas [data-a="fben-cartao"][data-v="credito"]')
        self.assertEqual(self.textos('#folhas [data-a="fben-cartao"].on'), ["Crédito"])
        self.clicar('#folhas [data-a="fben-salvar"]:not([data-mais])')
        self.esperar()
        self.assertEqual(self.dados()["beneficios"][0]["cartoes"], ["credito"])
        self.assertIn("Crédito", self.texto('#ben-cartoes .ben-row .ben-t span'), "a linha diz o cartão")
        # outra conta: só os cartões dela; sem conta, o campo some
        self.clicar('#app [data-a="ben-editar"]')
        self.clicar('#folhas [data-a="fben-origem"][data-v="conta:k-verde"]')
        self.assertEqual(self.textos('#folhas [data-a="fben-cartao"]'), ["Nenhum", "Débito"])
        self.assertEqual(self.textos('#folhas [data-a="fben-cartao"].on'), ["Nenhum"], "o crédito da outra não vale aqui")
        self.clicar('#folhas [data-a="origem-modo"][data-f="fben"][data-v=""]')
        self.assertEqual(self.conta('#folhas [data-a="fben-cartao"]'), 0)
        self.assertEqual(self.erros, [])


class TestEditarComIA1143(TelaBen):
    """1.143.0 (o dono: "deixa habilitado ali da ia também para vantagem saldo e quantidade"): no Editar benefício, de todo
    tipo, os quadrinhos da leitura com IA no alto; o que a IA lê vai para o formulário, para conferir e salvar."""

    def ler(self, texto):
        self.clicar('#folhas [data-a="ia-de"][data-ini="texto"]')
        self.assertEqual(self.folha(), "Colar mensagem")
        self.preencher("#bler-txt", texto)
        self.clicar('#folhas [data-a="bler-ler"]')
        self.pg.wait_for_function("() => { const s = window.GERENCIA_TESTE.BLER; return !s || s.etapa !== 'lendo'; }")
        self.esperar()

    def test_quantos_lidos_no_beneficio_aberto(self):
        self.abrir_ben([VIP])
        self.clicar('#app [data-a="ben-editar"]')
        self.assertEqual(self.folha(), "Editar benefício")
        self.assertTrue(self.js("document.querySelector('#folhas .folha-corpo .campo + .campo').matches('.imp-campo')"), "a leitura logo depois do Nome")
        self.ler("10 acessos à sala VIP por ano, com 1 acompanhante")
        self.assertEqual(self.folha(), "Editar benefício", "volta para o benefício, sem cadastrar outro")
        self.assertEqual(self.esperar_aviso("Lido"), "Lido: quantos, observação. Confira e salve.")
        self.assertEqual(self.pg.input_value("#fben-total"), "10")
        self.assertEqual(self.pg.input_value("#fben-obs"), "com 1 acompanhante")
        self.assertEqual(len(self.dados()["beneficios"]), 1, "nada salvo antes do Salvar")
        self.clicar('#folhas [data-a="fben-salvar"]:not([data-mais])')
        self.esperar()
        b = self.dados()["beneficios"]
        self.assertEqual(len(b), 1)
        self.assertEqual((b[0]["id"], b[0]["total"], b[0]["desde"], len(b[0]["usos"])), ("bn-vip", 10, "2026-03-15", 2), "os usos e o desde ficam")
        self.assertEqual(self.erros, [])

    def test_saldo_lido_conta_de_hoje(self):
        saldo = {"id": "bn-loja", "nome": "Saldo da loja de teste", "origem": "", "tipo": "saldo", "total": 40, "moeda": "BRL", "renova": "nunca",
                 "desde": "2026-05-01", "usos": [{"id": "u9", "data": "2026-06-10", "qtd": 15}]}
        self.abrir_ben([saldo])
        self.clicar('#app [data-a="ben-editar"]')
        self.ler("Saldo de R$ 12,50 para usar")
        self.assertEqual(self.esperar_aviso("Lido"), "Lido de Saldo: valor, desde hoje. Confira e salve.")
        self.assertEqual(self.pg.input_value("#fben-total"), "12,5")
        self.assertEqual(self.pg.input_value("#fben-nome"), "Saldo da loja de teste", "o nome fica")
        self.clicar('#folhas [data-a="fben-salvar"]:not([data-mais])')
        self.esperar()
        b = self.dados()["beneficios"][0]
        self.assertEqual((b["total"], b["desde"]), (12.5, "2026-11-02"))
        self.assertEqual(self.js("T.cicloBeneficio(T.S.d.beneficios[0]).restante"), 12.5, "o que resta é o lido")

    def test_vantagem_lida_nao_apaga_o_total(self):
        self.abrir_ben([VIP])
        self.clicar('#app [data-a="ben-editar"]')
        self.ler("Acesso à sala VIP")
        self.assertEqual(self.esperar_aviso("Nada"), "Nada novo nessa leitura.")
        self.assertEqual(self.pg.input_value("#fben-total"), "6")
        self.assertEqual(self.folha(), "Editar benefício")

    def test_nada_lido_fica_na_leitura(self):
        self.abrir_ben([VIP])
        self.clicar('#app [data-a="ben-editar"]')
        self.ler("Próximo nível: Ouro, a partir de R$ 250 mil investidos")
        self.assertEqual(self.folha(), "Colar mensagem")
        self.assertIn("A IA não achou um benefício nessa leitura.", self.folha_texto())

    def test_o_novo_benefício_continua_cadastrando(self):
        self.abrir_ben([VIP])
        self.novo()
        self.ler("2 acessos à sala VIP por ano")
        self.assertEqual(self.folha(), "Benefícios encontrados", "no Novo benefício, a lista para cadastrar")

    def test_milhas_campos_que_fecham(self):
        """O dono, com o print das milhas (Saldo, Nível, Próximo nível, Conta, Pede, Você tem): "também deve ficar retraivel"."""
        mil = {"id": "bn-mil", "tipo": "milhas", "nome": "Voa Teste", "pessoa": "Ana", "origem": "", "saldo": 12300, "saldo_em": "2026-10-01",
               "nivel": "Prata", "proximo": {"nivel": "Ouro", "pede": 25000, "tem": 3200, "unidade": "milhas"}, "usos": []}
        self.abrir_ben([mil])
        self.clicar('#app [data-a="ben-editar"]')
        for nome, val in [("Saldo e nível", "· 12.300 milhas, Prata"), ("Próximo nível", "· Ouro, pede 25.000, tem 3.200")]:
            sel = f'#folhas .dobra-c[data-dobra="c:{nome}"]'
            self.assertEqual(self.conta(sel), 1, nome)
            self.clicar(sel + " > .lbl")
            self.assertTrue(self.js(f"document.querySelector('{sel}').classList.contains('shut')"), nome)
            self.assertEqual(self.texto(sel + " > .lbl > .fl-val"), val)
            self.assertFalse(self.js(f"document.querySelector('{sel} #fben-saldo, {sel} #fben-pede')?.offsetParent"), "fechado, os campos somem")
        self.clicar('#folhas .dobra-c[data-dobra="c:Saldo e nível"] > .lbl')
        self.preencher("#fben-saldo", "9.000")
        self.clicar('#folhas .dobra-c[data-dobra="c:Saldo e nível"] > .lbl')
        self.assertEqual(self.texto('#folhas .dobra-c[data-dobra="c:Saldo e nível"] > .lbl > .fl-val'), "· 9.000 milhas, Prata", "o que foi escrito")
        self.assertEqual(self.erros, [])
