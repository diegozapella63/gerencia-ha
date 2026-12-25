"""1.201.0: o que a tela faz com um valor vazio, pela metade ou fora do comum (um dado antigo sem o campo, a resposta de um servidor mais
velho, um número escrito de outro jeito): as funções do app.js chamadas direto, cada uma com o que devolve. Nada quebra nem escreve
«undefined» ou «NaN». Pessoas, bancos e valores inventados."""
import unittest

from tests.tela_base import BANCOS, Tela, base

FIXO = {"id": "r-luz", "tipo": "despesa", "descricao": "Luz do quintal", "valor": 180, "dia": 10, "inicio": "2026-01", "categoria": "c-contas"}


class TestValoresVazios(Tela):
    def confere(self, *casos):
        for expr, esperado in casos:
            with self.subTest(expr=expr[:90]):
                self.assertEqual(self.js(expr), esperado)

    def test_datas_numeros_e_textos(self):
        self.abrir(base(bancos=BANCOS))
        self.confere(
            ("[T.fData(null), T.fDataC(null), T.dataCurta('')]", ["", "", ""]),
            ("[Number.isNaN(T.parseNum()), T.parseNum(' 1.234,5 '), T.parseNum('7.5')]", [True, 1234.5, 7.5]),
            ("T.ic('nao-existe').endsWith('aria-hidden=\"true\"></svg>')", True),
            ("(T.S.oculto = true, [T.numf(10), T.brlCurto(10)])", ["•••••", "R$ •••••"]),
            ("(T.S.oculto = false, [T.numf(10), T.numf(10, 0), T.brlCurto(2500000), T.brlCurto(25000)])", ["10,00", "10", "R$ 2,5 mi", "R$ 25 mil"]),
            ("[T.juntarE([]), T.juntarE(['a']), T.juntarE(['a', 'b', 'c'])]", ["", "a", "a, b e c"]),
            ("[T.fmtPreco(10, 'JPY').trim(), T.fmtPreco(10.5, 'USD')]", ["10", "US$ 10,50"]),
            ("[T.dominioUrl(), T.dominioUrl('https://www.exemplo.com/planos?x=1')]", ["", "exemplo.com"]),
            ("[T.milTokens(), T.milTokens(12), T.milTokens(1234), T.milTokens(2500000)]", ["0", "12", "1 mil", "2,5 mi"]),
            ("[T.corG('#123456'), T.l2mes({ data: '2026-11-05' })]", ["#123456", "de novembro"]),
            ("[null, true, 7.456, '7:30', '8h', '7:75', 'oito', 0, 800].map(T.horasDe)", [None, None, 7.46, 7.5, 8, None, None, None, None]),
        )

    def test_dinheiro_e_partes(self):
        self.abrir(base(bancos=BANCOS))
        self.confere(
            ("[T.somaPartes(), T.somaPartes([{}, { valor: 5 }]), T.parcelaDe(undefined, 3), T.parcelaDe(10, 3)]", [0, 5, 0, 3.33]),
            ("[T.taxaPartes([]), T.taxaPartes([{ valor: 100 }, { valor: 100, taxa: 10 }]), T.taxaPartes([{ taxa: 5 }, { valor: 10, taxa: 4 }])]", [0, 5, 4]),
            ("[{}, { parcela: '3/10' }, { parcela: 'três' }].map(T.numParcela)", [0, 3, 0]),
            ("[T.baseDesc({ valor: 10 }, {}), T.baseDesc({}, {}), T.mensalRec({}), T.mensalRec({ valor: 120, freq: 'anual' })]", [10, 0, 0, 10]),
            ("[{ modo: 'valor' }, { modo: 'pct', valor: 10 }].map(regra => T.regraDesc({ regra }))", ["valor fixo", "10% do bruto"]),
            ("T.regraDesc({ regra: { modo: 'pct', valor: 7.5 }, baseNome: 'comissão' })", "7,5% de comissão"),
            ("[{ titular: 'terceiros' }, { titular: 'terceiros', terceiro: ' Mãe ' }, {}].map(T.dono)", ["Terceiros", "Mãe", "Meu"]),
            ("[T.nomeCartoes(), T.nomeCartoes(['debito', 'credito']), T.nomeCartoes(['debito']), T.nomeCartoes(['credito'])]", ["", "cartões de débito e crédito", "cartão de débito", "cartão de crédito"]),
            ("[T.noCartoes(), T.noCartoes([]), T.noCartoes(['debito']), T.noCartoes(['debito', 'credito'])]", ["no crédito", "na conta", "no débito", "no débito e no crédito"]),
            ("[{ id: 'd:1' }, { id: 'a', desconto: true }, { id: 'a', tipo: 'despesa', vinculo: 'x' }, { id: 'a', tipo: 'despesa', ajuste: true }, { id: 'a', tipo: 'despesa' }].map(l => !!T.podeSel(l))", [False, False, False, False, True]),
            ("T.faturaDe({}, new Date(2026, 10, 5), {})", "2026-12-10"),
            ("[T.textoLimite({}), T.textoLimite({ id: 'k-ana', limite: 1000 })]", ["", "Disponível R$ 1.000."]),
            ("[T.metaNivel({}, 'b-azul'), T.metaNivel({ meta_nivel: 'Black' }, 'b-azul')]", [None, None]),
        )

    def test_taxas(self):
        self.abrir(base(bancos=BANCOS))
        self.confere(
            ("[T.anualGrupo('pos', 100, {}), T.anualGrupo('pre', 12, {}), Math.round(T.anualGrupo('ipca', 6, {}) * 1000) / 1000]", [0, 0.12, 0.06]),
            ("[T.rendeUmAno('pre', 10), T.rendeUmAno('pre', 10, 1000, {})]", [0, 82.5]),
            ("[T.valorOp('outro', 5), T.valorOp('pos', 105), T.valorOp('ipca', 6.5)]", ["", "105% do CDI", "IPCA + 6,50%"]),
            ("[T.equivalente({ indexador: 'estimado' }), T.equivalente({ indexador: 'cdi_pct', taxa: 100, isento: true }, {})]", [None, {"grupo": "pos", "valor": 0}]),
            ("T.equivalente({ indexador: 'cdi_pct', taxa: 94, isento: true }, { cdi: 10 })", {"grupo": "pos", "valor": 110.59}),
            ("(delete T.S.d.ajustes.bens_taxas, ['veiculos', 'nao-existe'].map(T.taxaBem))", [15, 10]),
        )

    def test_nomes_e_escolhas(self):
        self.abrir(base(bancos=BANCOS, recorrencias=[FIXO]))
        self.confere(
            ("['', 'correria.claude', 'ai_task.simulada', 'ai_task.meu_modelo'].map(T.nomeIA)", ["Padrão do Home Assistant", "Claude pelo CorrerIA", "IA simulada (teste)", "meu modelo"]),
            ("[T.textoCodigoBanco({}), T.textoCodigoBanco({ codigo: '000' })]", ["", "Código 000"]),
            ("[T.nomeBancoVisto(), T.nomeBancoVisto('  Cooperativa   do Bairro ')]", ["", "Cooperativa do Bairro"]),
            ("[T.contaDoBanco({ id: 'b-azul' }, true).id, T.contaDoBanco({ id: 'nao-existe' })]", ["k-ana", None]),
            ("[T.nomeOrigem(''), T.cartoesBen({}), T.formOrigem('outro')]", ["", "", None]),
            ("['nada disto', 'Vale para o Banco Azul de Beto', 'cartão do Banco Azul', 'Luz do quintal, todo mês'].map(T.simOrigem)", ["", "conta:k-beto", "conta:k-ana", "fixo:r-luz"]),
            ("(T.S.ui.maisAba = 'nao-existe', T.maisAba())", "integracoes"),
            ("[[2026, 11, 25, 18, 0], [2026, 11, 25, 17, 59], [2026, 11, 26, 18, 0]].map(q => T.horaDeAvisar({ hora_aviso: true }, new Date(...q)))", [True, False, False]),
            ("T.textoCartao({ cartoes: [{ nome: 'Azul', pct: null }] })", ""),
        )

    def test_o_mes_fecha_com_o_ajuste_estranho(self):
        for aj, espera in (({"mes_fecha": "dia", "mes_dia": 99}, ["dia", 10]), ({"mes_fecha": "dia", "mes_dia": 20}, ["dia", 20]), ({"mes_fecha": "salario", "mes_fixo": "nao-existe"}, ["ultimo", 31])):
            with self.subTest(aj=aj):
                self.abrir(base(bancos=BANCOS))
                self.js("(Object.assign(T.S.d.ajustes, a), T.render(), true)", aj)
                self.assertEqual(self.js("[T.fechaCfg().modo, T.fechaCfg().dia]"), espera)

    def test_cota_e_custo(self):
        self.abrir(base(bancos=BANCOS))
        cota = "(h => [(/api-cota (erro|aviso)/.exec(h) || [])[1] || '', (/api-cota-v\">([^<]*)/.exec(h) || [])[1] || '', (/restam [^<]*/.exec(h) || [])[0] || ''])(T.cotaBrapiHtml(a))"
        for c, espera in ((None, ["", "", ""]), ({"limite": 100}, ["", "0 de 100 consultas", "restam 100"]), ({"limite": 100, "usadas": 75}, ["aviso", "75 de 100 consultas", "restam 25"]),
                          ({"limite": 100, "usadas": 95}, ["erro", "95 de 100 consultas", "restam 5"]), ({"limite": 100, "usadas": 10, "restam": 0}, ["erro", "10 de 100 consultas", "restam 0"]),
                          ({"limite": "?", "usadas": "?", "restam": "?"}, ["erro", "0 de 15.000 consultas", "restam 0"])):
            with self.subTest(cota=c):
                self.assertEqual(self.js(cota, c), espera)
        self.confere(
            ("T.custoUso({})", ""),
            ("(h => [h.includes('menos de 1 centavo'), h.includes('uso-custo'), h.includes('uso-agrupar')])(T.custoUso({ today: { custo_usd: .005 }, month: { custo_usd: 2 } }))", [True, False, False]),
            ("[T.cardUsoIAG(null), T.cardUsoIAG({ month: { custo_usd: 2 } })]", ["", ""]),
        )
        tipos = [["caixa", {"usd": 2, "ias": {"claude": {}, "outra": {"usd": .5}}}], ["novo-tipo", {"tokens": 10}], ["vazio", {}]]
        for por, espera in (("linha", [["caixa", 1.5], ["caixa (outra)", 0.5], ["caixa (Claude)", 0], ["novo-tipo", 0]]), ("tipo", [["caixa", 2], ["novo-tipo", 0]]),
                            ("ia", [["IA não anotada", 2], ["Claude pelo CorrerIA", 0]])):
            with self.subTest(por=por):
                self.assertEqual(self.js("T.linhasCustoUso(a.tipos, k => k, a.por).map(x => [x.nome, x.usd])", {"tipos": tipos, "por": por}), espera)
        h = self.js("(T.S.d.ajustes.ia = true, T.cardUsoIAG({ month: { custo_usd: 3, entities: { 'correria.claude': 4, 'ai_task.outra': 9, 'correria.gemini': null }, custo_tipos: { caixa: {}, 'novo-tipo': { usd: 3 } } } }))")
        self.assertIn("IA não anotada · US$ 3,00 (100%)", h)
        self.assertIn("4 pedidos", h, "só os pedidos ao CorrerIA")
        self.assertIn("7 dias: US$ 0,00", h)
        self.assertNotRegex(h, "undefined|NaN")

    def test_o_procurar_de_todos(self):
        self.abrir(base(bancos=BANCOS, recorrencias=[FIXO]))
        self.js("(T.S.d.ajustes.ia = true, T.S.ia = { pronta: true, entidades: [] }, T.loteChegou('caiu'), true)")
        self.assertEqual(self.js("T.S.loteBen"), {"lote": None, "achados": {}})
        for lote, aviso in (({"achou": 1}, "Pronto: 1 para conferir"), ({"achou": 3}, "Pronto: 3 para conferir"), ({"achou": 0}, "A IA não achou benefícios."), ({"erro": "A IA parou."}, "A IA parou.")):
            with self.subTest(lote=lote):
                self.js("(T.S.loteBen = { lote: { andando: true } }, T.loteChegou({ lote: a, achados: {} }), true)", lote)
                self.assertEqual(self.texto("#toast"), aviso)
        bloco = "(T.S.loteBen = { lote: a }, (h => [(/giro mini[^>]*><.span><span>([^<]*)/.exec(h) || [])[1] || '', (/style=\"width:([^\"]*)/.exec(h) || [])[1] || '', h.split(' disabled').length - 1])(T.blocoLote('cartoes')))"
        anda = {"andando": True, "grupo": "cartoes", "total": 0, "feitos": 0, "atual": ""}
        self.assertEqual(self.js(bloco, anda), ["Começando… 0 de 0", "0.0%", 2])
        self.assertEqual(self.js(bloco, dict(anda, grupo="todos", total=4, feitos=1, atual="Banco Azul · Ana")), ["Procurando Banco Azul · Ana… 1 de 4", "25.0%", 2])
        self.assertEqual(self.js(bloco, dict(anda, grupo="contas")), ["", "", 2], "o de outro grupo: só espera")
        self.assertEqual(self.js(bloco, None), ["", "", 0])
        acha = "(T.S.loteBen = { achados: a.achados }, (h => [...new DOMParser().parseFromString(h, 'text/html').querySelectorAll('.achado-row .ben-t span')].map(e => e.textContent))(T.achadosHtml(a.grupo)))"
        achados = {"conta:k-ana": {}, "conta:k-beto": {"beneficios": [{}], "oportunidades": [{}, {}], "proximo": {"nivel": "Black"}}, "conta:nao-existe": {"beneficios": [{}]}}
        self.assertEqual(self.js(acha, {"achados": achados, "grupo": "cartoes"}), ["Achou nada", "Achou 1 benefício e 2 oportunidades e o próximo nível"])
        self.assertEqual(self.js(acha, {"achados": achados, "grupo": "metas"}), ["Achou 1 benefício e 2 oportunidades e o próximo nível"], "no Para ganhar mais, só com oportunidade ou próximo nível")
        self.assertEqual(self.js(acha, {"achados": None, "grupo": "cartoes"}), [])

    def test_o_que_a_ia_leu_no_beneficio_aberto(self):
        self.abrir(base(bancos=BANCOS))
        ler = "(f => [T.aplicarBen(f, a.x), f])(a.f)"
        f = {"tipo": "contagem", "total": "2", "renova": "mes"}
        x = {"tipo": "saldo", "total": 50, "moeda": "USD", "renova": "nunca", "obs": "Só no app", "descricao": "Um crédito", "url": "https://exemplo.com/credito", "origem": "conta:k-ana"}
        novo, fica = self.js(ler, {"f": f, "x": x})
        self.assertEqual(novo, ["tipo", "valor", "moeda", "renova", "desde hoje", "observação", "o que é", "site", "de onde vem"])
        self.assertEqual(fica, {"tipo": "saldo", "total": 50, "moeda": "USD", "renova": "nunca", "desde": "2026-11-02", "obs": "Só no app", "descricao": "Um crédito", "url": "https://exemplo.com/credito", "origem": "conta:k-ana"})
        cheio = {"tipo": "vantagem", "obs": "a", "descricao": "b", "url": "c", "origem": "d"}
        self.assertEqual(self.js(ler, {"f": cheio, "x": dict(x, tipo="vantagem")}), [[], cheio], "o que a pessoa escreveu fica")
        self.assertEqual(self.js(ler, {"f": {"tipo": "contagem", "total": 4, "renova": "ano"}, "x": {"tipo": "contagem", "total": 6, "url": "http://sem-cadeado.com"}})[0], ["quantos"])

    def test_a_previa_antes_de_ter_dados(self):
        self.abrir(base())
        self.confere(
            ("(async () => { const e = await T.apiDemo().energia(); return [e.fixos, e.ia, e.ligado]; })()", [[], True, False]),
            ("(async () => { const c = await T.apiDemo().cotacoes(); return [c.tem, c.papeis]; })()", [False, 0]),
            ("(async () => (await T.apiDemo().state()).usuario)()", "Ana"),
            ("(async () => [await T.apiDemo().beneficiosLote(), await T.apiDemo().beneficiosLoteParar(), await T.apiDemo().beneficiosAchadoTirar('conta:x')])()", [{"lote": None, "achados": {}}] * 3),
            ("(async () => { const x = T.apiDemo(), r = []; r.push(await x.senhas()); await x.senhaNova('', ' ').catch(e => r.push(e.message)); const s = await x.senhaNova('', 'abc'); r.push([s.senhas[0].nome, s.senhas[0].fim]); return r; })()",
             [{"senhas": []}, "Digite a senha.", ["Senha", "••••"]]),
            ("(async () => [(await T.apiDemo().milhasLer({ texto: 'exemplo.com/milhas' })).url, (await T.apiDemo().milhasLer({ texto: 'https://exemplo.com/milhas' })).url])()", ["https://exemplo.com/milhas"] * 2),
        )
        for corpo, recusa in (({"grupo": "cartoes"}, "Todos os cartões já têm benefícios."), ({"grupo": "metas"}, "Todos já têm oportunidades."), ({"grupo": "contas"}, "Todos já têm benefícios."),
                              ({"grupo": "cartoes", "origens": []}, "Escolha pelo menos um.")):
            with self.subTest(corpo=corpo):
                self.assertEqual(self.js("T.apiDemo().beneficiosLoteComecar(a).catch(e => e.message)", corpo), recusa)

    def test_fixos_e_dias(self):
        self.usar(base(bancos=BANCOS, recorrencias=[{"id": "r-x", "tipo": "receita", "descricao": "Bolsa", "valor": 900, "dia": 5, "inicio": "2026-01"},
                                                    {"id": "r-y", "tipo": "despesa", "descricao": "Curso", "dia": 5, "inicio": "2026-01", "vinculo": "r-x"}]))
        self.confere(
            ("['2026-12-25', '2026-12-24', '', null].map(T.feriado)", ["Natal", "", "", ""]),
            ("['seg', 'sex', ''].map(f => T.ajustaFds('2026-12-25', f))", ["2026-12-28", "2026-12-24", "2026-12-25"]),
            ("[{ inicio: '2027-02' }, { inicio: '2026-01', fim: '2026-03' }, { inicio: '2026-01' }, {}].map(r => T.proximaVez({ dia: 5, ...r }))", ["2027-02-05", "", "2026-11-05", ""]),
            ("[{ inicio: '2027-02' }, { inicio: '2026-01' }].map(r => T.proximaYm({ dia: 5, ...r }))", ["2027-02", "2026-12"]),
            ("[T.liquidoFixo(T.S.d.recorrencias[0]), T.nomeVinculo({ vinculo: 'r-x' }), T.nomeVinculo({})]", [900, "Bolsa", "recebimento"]),
            ("[{ vinculo: 'r-x', competencia: '2026-11' }, { vinculo: 'r-x', competencia: '2025-11' }, {}].map(T.dataVinculo)", ["2026-11-05", None, None]),
            ("[-1, 0, 1, 5].map(T.quandoVence)", ["venceu", "hoje", "amanhã", "em 5 dias"]),
        )
        # o dia do fixo mudou: vai junto só o mês que não foi pago nem mudado à mão, daquele mês em diante
        self.assertEqual(self.js("""(() => { const l = (id, o) => Object.assign({ id, recorrencia: 'r', competencia: '2026-12', data: '2026-12-10' }, o),
          d = { lancamentos: [l('a'), l('b', { data: '2026-12-15' }), l('c', { data: undefined }), l('d', { pago: true }), l('e', { pulado: true }), l('f', { competencia: undefined }), l('g', { recorrencia: 'outro' }),
            l('h', { competencia: '2026-09', data: '2026-09-10' })] };
          T.realinharFixo(d, { dia: 10 }, { id: 'r', dia: 20 }, '2026-10'); return d.lancamentos.map(x => (x.data || '').slice(8)); })()"""), ["20", "15", "", "10", "10", "10", "10", "10"])

    def test_o_que_o_app_aprende_e_soma(self):
        self.usar(base(categorias=[{"id": "c-feira", "nome": "Feira"}], lancamentos=[
            {"id": "l1", "descricao": "Banca da esquina", "categoria": "c-feira", "data": "2026-10-01", "valor": 5}, {"id": "l2", "tipo": "despesa", "descricao": "Sem valor", "data": "2026-10-02"}, {"id": "l3", "descricao": "Sem data"}]))
        self.confere(
            ("[['a', 'b', 'b', 'a'], ['b', 'a', 'a'], ['a', 'a', 'b']].map(T.maisComum)", [["a", 2]] * 3),
            ("[T.categoriaAprendida('despesa', 'Banca da esquina'), T.categoriaAprendida('despesa', '123')]", ["c-feira", ""]),
            ("T.gastosCategorias('2026-10')", {"c-feira": 5, "": 0}),
            ("[...T.porCategoria([{ tipo: 'despesa' }, { tipo: 'despesa', valor: 3 }, { tipo: 'receita', valor: 9 }, { tipo: 'despesa', valor: 9, ajuste: true }], 'despesa').values()]", [{"k": "-", "v": 3, "n": 2}]),
            ("[T.totalEmail({}), T.totalEmail({ resultado: { lancamentos: [{ descricao: 'Feira', valor: 100 }, { descricao: 'Troca', valor: 30, tipo: 'receita' }, { descricao: 'Sem valor' }] } })]", [0, 70]),
            ("[{ estado: 'lendo' }, { estado: 'senha' }, { estado: 'erro' }, {}, { resultado: { lancamentos: [{ descricao: 'Feira', valor: 1 }] } }].map(T.resumoEmail)",
             ["lendo com IA…", "o PDF tem senha", "não consegui ler", "0 investimentos", "1 lançamento"]),
            ("T.limiteUsado('k', { lancamentos: [{ valor: 100 }, { valor: 40, tipo: 'receita' }, {}, { valor: 50, pago: true }].map(l => ({ conta: 'k', cartao: true, ...l })) })", 60),
            ("T.textoSobra({ meses: [] })", ""),
        )

    def test_o_limite_por_mes_com_o_que_falta(self):
        gasto = lambda c, v: {"id": "l-" + c, "tipo": "despesa", "descricao": "Compra", "categoria": c, "data": "2026-11-02", "valor": v, "pago": True}  # noqa: E731
        self.usar(base(categorias=[{"id": "c-b", "nome": "Feira", "limite": 100}, {"id": "c-a", "nome": "Casa", "tipo": "despesa", "limite": 100}, {"id": "c-c", "nome": "Sem gasto", "limite": 50}, {"id": "c-d", "nome": "Passou", "limite": 10}],
                       lancamentos=[gasto("c-b", 95), gasto("c-a", 95), gasto("c-d", 20)]))
        self.assertEqual(self.js("T.limitesDoMes().map(x => [x.c.nome, x.v, x.lim])"), [["Passou", 20, 10], ["Casa", 95, 100], ["Feira", 95, 100]], "a que passou mais, antes; no empate, pelo nome")
        self.assertEqual(self.js("[{ limite: 0 }, { limite: 'x' }, { limite: 80, tipo: 'receita' }, null].map(T.limiteCat)"), [0, 0, 0, 0])

    def test_o_aviso_das_contas_com_o_ajuste_de_antes(self):
        self.abrir(base())
        self.assertEqual(self.js("""(() => { const a = T.S.d.ajustes; a.conta_aviso = true; delete a.conta_aviso_hora; delete a.conta_aviso_dias;
          return [...new DOMParser().parseFromString(T.avisoContas(), 'text/html').querySelectorAll('.seg .on')].map(b => b.textContent.trim()); })()"""), ["09:00", "1 dia"])

    def test_o_patrimonio_no_tempo(self):
        ponto = lambda d, t, **m: dict({"d": d, "total": t}, **m)  # noqa: E731
        for historico, campo, espera in (
                ([ponto("2025-11-01", 100), ponto("estragado", 5), {"total": 9}, ponto("2026-11-01", 300, meu=150)], "meu", "Subiu 50% em 12 meses"), ([ponto("2026-10-01", 100), ponto("2026-11-01", 50)], "total", "Caiu 50% em 1 mês"),
                ([ponto("2026-10-01", 100), ponto("2026-11-01", 100)], "total", "Ficou igual em 1 mês"), ([ponto("2026-10-01", 100), ponto("2026-11-01", 100)], "terceiros", None), ([ponto("2026-11-01", 100)], "total", None)):
            with self.subTest(campo=campo, historico=historico):
                self.usar(base(historico=historico))
                self.assertEqual(self.js("(T.variacaoPatrimonio(a) || {}).texto ?? null", campo), espera)
        self.confere(
            ("T.fraseVariacao([])", {"html": "", "tom": ""}),
            ("(T.S.bens = { categorias: [{ hoje: 100 }, { hoje: 100, taxa: 10 }] }, [T.bensEm(0), T.bensEm(12)])", [200, 190]),
            ("(T.S.bens = {}, T.bensEm(5))", 0),
            ("(T.S.bens = null, T.S.d.indices.cdi = 0, (r => [r.pts.length, r.pts[12].valor])(T.projetar([], 1, 100, true)))", [13, 1200]),
            ("(T.S.d = T.normalizar(), [T.S.d.lancamentos, T.S.d.historico, T.S.d.categorias.length > 5])", [[], [], True]),
        )

    def test_a_reserva_e_as_ofertas(self):
        inv = lambda **m: dict({"id": "i-" + str(len(m)), "tipo": "cdb", "indexador": "cdi_pct", "taxa": 100, "valor": 100, "data_valor": "2026-11-01"}, **m)  # noqa: E731
        for invs, espera in (([], "100% do CDI"), ([inv(valor=0)], "seus investimentos"), ([inv(nome="Azul", liquidez="diaria"), inv(nome="Verde", liquidez="diaria", taxa=110)], "Verde"),
                             ([inv(nome="Verde", liquidez="diaria", taxa=110), inv(nome="Azul", liquidez="diaria")], "Verde")):
            with self.subTest(espera=espera):
                self.usar(base(investimentos=invs))
                self.assertEqual(self.js("T.rendaReserva().curto"), espera)
        oferta = "{ indexador: 'cdi_pct', taxa: 105 }"
        self.confere(
            (f"T.compararMeus({oferta}, null, {{ cdi: 10 }})", None),
            (f"T.compararMeus({oferta}, [{{ titular: 'terceiros', valor: 9 }}, {{ valor: 0 }}, {{ valor: 9, tipo: 'cdb', indexador: 'pre', taxa: 9 }}, {{ valor: 9, tipo: 'cdb', indexador: 'cdi_pct', taxa: 100 }}], {{ cdi: 10 }})",
             {"n": 1, "abaixo": 1, "melhor": {"nome": "", "valor": 100}}),
        )

    def test_os_beneficios_e_as_metas(self):
        self.usar(base(bancos=[dict(BANCOS[0], contas=[dict(BANCOS[0]["contas"][0], cartao_nivel="Black", debito=True), {"id": "k-sem", "pessoa": "Beto", "cartao": False}])]))
        self.confere(
            ("(c => [c.inicio, c.fim, c.usado, c.restante, c.ate, c.vencido])(T.cicloBeneficio({ tipo: 'contagem', total: 4, renova: 'mes', desde: '2026-10-15', validade: '2026-11-10', usos: [null, { data: '2026-10-20', qtd: 1 }, { data: '2026-10-21' }, { data: '2026-09-01', qtd: 1 }] }))",
             ["2026-10-15", "2026-11-15", 1, 3, "2026-11-10", False]),
            ("(c => [c.restante, c.ate, c.vencido])(T.cicloBeneficio({ tipo: 'saldo' }))", [0, None, False]),
            ("(m => [m.saldo, m.vence, m.proximo, m.da, m.falta])(T.milhasDe({ usos: [null, { data: '2026-10-01' }], vencem: [null, { qtd: 5 }], resgates: [null, { nome: 'Passagem', milhas: 10 }], proximo: { nivel: 'Ouro' } }))",
             [0, None, None, [], {"nome": "Passagem", "milhas": 10, "trecho": ""}]),
            ("(m => [m.saldo, m.proximo.falta, m.proximo.unidade])(T.milhasDe({ saldo: 100, saldo_em: '2026-10-01', usos: [{ data: '2026-09-01', qtd: 5 }, { data: '2026-10-02', qtd: 30 }], proximo: { nivel: 'Ouro', pede: 10, tem: 4, unidade: 'trechos' } }))", [70, 6, "trechos"]),
            ("[{}, { origem: 'conta:k-ana' }, { origem: 'conta:k-ana', cartoes: ['credito'] }, { origem: 'conta:k-ana', cartoes: ['debito', 'credito'] }].map(T.cartoesBen)", ["", "", "Crédito Black", "Débito e Crédito Black"]),
            ("[{ tipo: 'saldo' }, { tipo: 'saldo', moeda: 'USD' }, { tipo: 'contagem' }].map(b => T.qtdBen(b, 5))", ["R$ 5", "US$ 5", "5"]),
            ("[{ tipo: 'investido' }, { tipo: 'milhas' }, { tipo: 'plano' }, { tipo: 'outro' }].map(m => T.progressoMeta(m).sem)", ["origem"] * 4),
            ("[T.gastoCartao('k-sem'), T.gastoCartao('nada'), T.metasMilhas({}), T.promoNova({})]", [None, None, [], False]),
        )


class TestCasaPelaMetade(Tela):
    """Os dados sem os campos que vieram depois (o valor, a conta, a cor, a data do valor…) abrem em todas as telas: nenhum erro e nada de
    «undefined» ou «NaN» escrito."""
    CASA = {
        "bancos": [{"id": "b-x", "nome": "Banco Azul"}, {"id": "b-y", "nome": "Banco Verde", "cor": "verde", "contas": [{"id": "k-y", "cartao": True, "fechamento": 5, "vencimento": 12}]}],
        "categorias": [{"id": "c-x", "nome": "Feira", "limite": 10}, {"id": "c-y", "nome": "Bolsa", "tipo": "receita"}],
        "lancamentos": [
            {"id": "l1", "tipo": "despesa", "descricao": "Sem valor", "data": "2026-11-02"}, {"id": "l2", "tipo": "despesa", "descricao": "Feira", "valor": 20, "categoria": "c-x", "data": "2026-11-01", "pago": True},
            {"id": "l3", "tipo": "despesa", "descricao": "No cartão", "cartao": True, "conta": "k-y", "data": "2026-10-20"}, {"id": "l4", "tipo": "receita", "descricao": "Troca", "valor": 5, "cartao": True, "conta": "k-y", "data": "2026-10-21"},
            {"id": "l5", "tipo": "despesa", "descricao": "De uma conta apagada", "valor": 10, "conta": "nada", "categoria": "nada", "data": "2026-10-30", "pago": True},
            {"id": "l6", "tipo": "receita", "ajuste": True, "descricao": "Ajuste", "data": "2026-10-01", "pago": True}, {"id": "l7", "tipo": "receita", "descricao": "Bolsa", "valor": 900, "categoria": "c-y", "data": "2026-11-05"}],
        "recorrencias": [{"id": "r1", "tipo": "despesa", "descricao": "Fixo sem valor", "dia": 5, "inicio": "2026-01"}, {"id": "r2", "tipo": "receita", "descricao": "Aluguel da vaga", "valor": 100, "dia": 8, "inicio": "2026-01", "fim": "2026-12"}],
        "investimentos": [{"id": "i1", "nome": "Sem nada"}, {"id": "i2", "nome": "Bens", "tipo": "bens", "indexador": "deprecia", "valor": 50, "partes": [{"categoria": "veiculos"}, {"categoria": "outros", "valor": 50}]},
                          {"id": "i3", "nome": "De alguém", "titular": "terceiros", "valor": 10, "vencimento": "2026-11-20"}, {"id": "i4", "nome": "CDB", "tipo": "cdb", "indexador": "cdi_pct", "taxa": 100, "valor": 1000, "banco": "b-y"}],
        "beneficios": [{"id": "x1", "nome": "Sala", "tipo": "vantagem"}, {"id": "x2", "tipo": "milhas"}, {"id": "x3", "nome": "Acessos", "tipo": "contagem"}, {"id": "x4", "nome": "Crédito", "tipo": "saldo", "origem": "conta:nada"}],
        "metas": [{"id": "m1", "tipo": "gasto", "ganha": "Anuidade grátis"}, {"id": "m2", "tipo": "plano", "ganha": "Um mês"}, {"id": "m3", "tipo": "investido", "origem": "conta:k-y", "valor": 100, "ganha": "Cartão Black"}],
        "historico": [{"d": "2026-09-01"}, {"d": "2026-10-01", "total": 900}],
    }
    MAIS = ("bancos", "caixa", "categorias", "invest", "beneficios", "graficos", "relatorio", "sobre")
    TELAS = ([{"tab": "inicio"}, {"tab": "caixa", "cxModo": "fluxo"}, {"tab": "caixa", "cxModo": "categorias"}, {"tab": "mais"}] + [{"tab": "mais", "maisTela": t} for t in MAIS]
             + [{"tab": "mais", "maisTela": "config", "maisAba": a} for a in ("integracoes", "opcoes", "aparencia", "dados")])
    AGRUPAR = [({"tab": "caixa", "cxModo": "lista"}, "caixa", g) for g in ("data", "categoria", "conta", "situacao", "nenhum")] + [({"tab": "investimentos"}, "invest", g) for g in ("banco", "quem", "vencimento", "nenhum")]

    def test_todas_as_telas_abrem(self):
        self.abrir(base())
        self.js("(T.S.d = T.normalizar(Object.assign({}, T.S.d, a)), true)", self.CASA)
        for ui, onde, como in [(u, "", "") for u in self.TELAS] + self.AGRUPAR:
            with self.subTest(como=como, **ui):
                self.js("(T.fecharFolha(true), T.store.set('agrupar', a.onde ? { [a.onde]: a.como } : {}), Object.assign(T.S.ui, { maisTela: '' }, a.ui), T.render(), true)", {"ui": ui, "onde": onde, "como": como})
                self.esperar()
                texto = self.pg.inner_text("#app")
                self.assertGreater(len(texto), 40)
                self.assertNotRegex(texto, r"undefined|NaN|\bnull\b|\[object|Infinity")
                erros, self.erros[:] = list(self.erros), []
                self.assertEqual(erros, [])


if __name__ == "__main__":
    unittest.main()
