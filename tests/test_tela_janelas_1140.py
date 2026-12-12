"""1.140.0: as janelas no padrão da família (o dono: "revisar o gerencia pois parece que você não aplicou os padrões";
"cadê o separador com qual cartão?"): toda escolha num campo com título, o Abrir tudo com dois campos que fecham, e o
lápis só no que se escreve."""
import unittest

from tests.tela_base import BANCOS, base
from tests.test_tela_mais import TelaMais

INV = {"id": "i1", "nome": "CDB Lua", "banco": "b-azul", "valor": 5000, "indexador": "cdi_pct", "taxa": 104, "tipo": "cdb",
       "data_valor": "2026-11-01", "titular": "meu"}
FIXO = {"id": "r-sol", "tipo": "despesa", "descricao": "Plano Sol", "valor": 110, "dia": 5, "freq": "mensal", "inicio": "2026-01",
        "categoria": "c-assinaturas"}

# O que cada janela tem: as escolhas soltas (sem um campo com título em volta), os campos que fecham, o Abrir tudo e os
# títulos com o lápis.
OLHAR = r"""() => { const T = window.GERENCIA_TESTE, f = document.querySelector('#folhas .folha');
  if (!f) return null;
  const corpo = f.querySelector('.folha-corpo');
  const soltas = [...corpo.querySelectorAll('.seg, .chips, .cores')].filter(g => g.offsetParent && !g.closest('.campo'))
    .map(g => g.textContent.trim().replace(/\s+/g, ' ').slice(0, 40));
  const bt = f.querySelector('.dobrar-tudo');
  return {soltas, dobraveis: corpo.querySelectorAll('.dobra-c').length, abrirTudo: !!(bt && !bt.hidden && bt.offsetParent),
    lapis: [...corpo.querySelectorAll('.campo-ic')].filter(s => T.iconeCampo(s.parentNode.textContent) === 'edit')
      .map(s => { const c = s.parentNode.cloneNode(true); c.querySelectorAll('.fl-val').forEach(x => x.remove());
        return c.textContent.trim().replace(/\s*\(opcional\)$/, ''); })}; }"""
JANELAS = [
    ("Nova despesa", "T.abrirLancamento(null, {tipo: 'despesa'})"),
    ("Novo recebimento", "T.abrirLancamento(null, {tipo: 'receita'})"),
    ("Novo fixo", "T.abrirLancamento(null, {tipo: 'despesa', repete: 'mensal'})"),
    ("Nova categoria", "T.abrirCategoria(null)"),
    ("Editar categoria", "T.abrirCategoria('c-mercado')"),
    ("Novo banco", "T.abrirBanco(null)"),
    ("Nova oportunidade", "T.abrirMeta(null)"),
    ("Novo benefício", "T.abrirBeneficio(null)"),
    ("Novo investimento", "T.abrirInvestimento(null)"),
    ("Aplicar", "T.abrirAplicar('i1')"),
    ("Transferir", "T.abrirTransferir('i1')"),
    ("Horizonte", "T.abrirHorizonte()"),
    ("Período", "T.abrirPeriodo()"),
    ("Ler benefícios", "T.abrirLerBeneficios()"),
]
SO_SE_ESCREVE = {"Nome", "Descrição", "Observação"}


class TestJanelas1140(TelaMais):
    def abrir_janela(self, js):
        self.js(f"({js}, true)")
        self.pg.wait_for_selector("#folhas .folha .folha-corpo")
        self.pg.wait_for_timeout(150)  # o dobrartudo.js põe o botão no quadro seguinte
        return self.js(f"({OLHAR})()")

    def fechar_janela(self):
        for _ in range(3):
            if not self.js("!!T.FOLHA"):
                return
            self.js("(T.fecharFolha(true), true)")
            self.pg.wait_for_timeout(80)

    def test_toda_escolha_num_campo_com_titulo(self):
        self.abrir(base(bancos=BANCOS, investimentos=[INV], recorrencias=[FIXO]), ui={"tab": "mais"})
        for nome, js in JANELAS:
            with self.subTest(janela=nome):
                o = self.abrir_janela(js)
                self.assertIsNotNone(o, nome)
                self.assertEqual(o["soltas"], [], f"{nome}: escolha sem o título do campo")
                if o["dobraveis"] >= 2:
                    self.assertTrue(o["abrirTudo"], f"{nome}: {o['dobraveis']} campos que fecham e sem o Abrir tudo")
                self.assertLessEqual(set(o["lapis"]), SO_SE_ESCREVE, f"{nome}: o lápis numa escolha")
                self.fechar_janela()

    def test_1_156_abrir_tudo_no_cabecalho_da_janela(self):
        # o dono, com as duas linhas no alto de uma janela (a do cabeçalho e a fina do Abrir tudo): "gostei da ideia 1, pode
        # seguir"; "isso que mandei das linhas no topo vale para todos os apps"
        self.abrir(base(bancos=BANCOS), ui={"tab": "mais"})
        self.abrir_janela("T.abrirLancamento(null, {tipo: 'despesa'})")
        r = self.js("""(() => { const cab = document.querySelector('#folhas .folha-cab'), b = cab.querySelector(':scope > .dobrar-tudo.dt-cab');
          const x = cab.querySelector('[data-a="fechar"]'), h = cab.querySelector('h2');
          return {tem: !!b, antes: !!b && b.nextElementSibling === x, rotulo: b && b.getAttribute('aria-label'),
            linha: document.querySelectorAll('#folhas .dobrar-linha.dt-janela').length,
            mesma: !!b && Math.abs(b.getBoundingClientRect().top + b.offsetHeight / 2 - (x.getBoundingClientRect().top + x.offsetHeight / 2)) < 4,
            depois: !!b && b.getBoundingClientRect().left >= h.getBoundingClientRect().right}; })()""")
        self.assertTrue(r["tem"], "o botão no cabeçalho da janela")
        self.assertTrue(r["antes"], "logo antes do X")
        self.assertIn(r["rotulo"], ("Fechar tudo", "Abrir tudo"))
        self.assertEqual(r["linha"], 0, "sem a linha fina embaixo do cabeçalho")
        self.assertTrue(r["mesma"], "na mesma linha do X")
        self.assertTrue(r["depois"], "à direita do título")
        self.clicar('#folhas .folha-cab > .dobrar-tudo')
        self.assertEqual(self.js("[...document.querySelectorAll('#folhas .dobra-c')].filter(c => !c.classList.contains('shut')).length"), 0,
                         "o Fechar tudo fecha os campos")
        self.clicar('#folhas .folha-cab > .dobrar-tudo')  # aberto de novo: o aparelho lembra, e os outros testes esperam os campos abertos
        self.fechar_janela()

    def test_nova_categoria_com_o_tipo_e_o_abrir_tudo(self):
        self.abrir(base(), ui={"tab": "mais"})
        o = self.abrir_janela("T.abrirCategoria(null)")
        self.assertTrue(o["abrirTudo"])
        tipo = self.pg.locator("#folhas .dobra-c", has=self.pg.locator('[data-a="cat-tipo"]'))
        self.assertEqual(tipo.count(), 1)
        self.assertIn("Tipo", tipo.locator(".lbl").first.inner_text())
        # a Cor com a paleta, não o lápis
        self.assertEqual(self.js("T.iconeCampo('Cor')"), "palette")
        tipo.locator(".lbl").first.click()
        self.assertIn("Gasto", tipo.locator(".fl-val").inner_text())

    def test_com_qual_cartao_num_campo_a_parte(self):
        self.abrir(base(bancos=BANCOS), ui={"tab": "mais"})
        self.abrir_janela("T.abrirLancamento(null, {tipo: 'despesa'})")
        self.js("(T.LF.conta = 'k-ana', T.pintarFolha(), true)")
        cartao = self.pg.locator("#folhas .campo.lf-cartao-campo")
        self.assertEqual(cartao.count(), 1)
        self.assertIn("Com qual cartão", cartao.locator(".lbl").inner_text())
        self.assertEqual(cartao.locator('[data-a="lf-cartao"]').count(), 2)
        # o Como pagou fica só com as contas
        pagou = self.pg.locator("#folhas .campo", has=self.pg.locator('[data-a="lf-conta"]'))
        self.assertEqual(pagou.locator('[data-a="lf-cartao"]').count(), 0)
        self.assertEqual(self.js("T.iconeCampo('Com qual cartão')"), "card")
        self.assertEqual(self.js("T.iconeCampo('Como pagou')"), "wallet")
        # no cartão, a fatura embaixo, no mesmo campo
        cartao.locator('[data-a="lf-cartao"][data-v="1"]').click()
        self.assertIn("Entra na fatura", self.pg.locator("#folhas .campo.lf-cartao-campo .ajuda").inner_text())
        # uma conta sem cartão: o campo some
        self.js("(T.LF.conta = 'k-verde', T.LF.cartao = false, T.pintarFolha(), true)")
        self.assertEqual(self.pg.locator("#folhas .campo.lf-cartao-campo").count(), 0)

    def test_aplicar_com_a_conta_num_campo_a_parte(self):
        self.abrir(base(bancos=BANCOS, investimentos=[INV]), ui={"tab": "mais"})
        self.abrir_janela("T.abrirAplicar('i1')")
        self.pg.locator('#folhas [data-a="ap-destino"][data-v="novo"]').click()
        conta = self.pg.locator("#folhas .campo.ap-conta-campo")
        self.assertIn("De qual conta", conta.locator(".lbl").inner_text())
        self.assertGreater(conta.locator('[data-a="ap-conta"]').count(), 0)


if __name__ == "__main__":
    unittest.main()
