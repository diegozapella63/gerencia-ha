"""Tela: as escolhas em botões (.seg) com os botões do mesmo tamanho, lado a lado, sem texto cortado nem passando da borda
(o PADROES.md, «Escolhas em botões»; o dono, com o print do De onde vem e do Tipo do Editar benefício: "e esses botões
tortos? o que já combinamos?"). Nas telas e nas janelas, no celular, no celular estreito e no computador. Dados inventados
(Ana, Beto, Banco Azul). 1.192.0: com o Outro, há grupos de cinco; os que não cabem numa linha ficam em 3 + 2 ou 2 + 2 + 1, como
o Agrupar por do Caixa desde a 1.187.1, e o Tipo do lançamento, no celular, em 2 + 1: iguais em cada linha, e toda linha cheia
até a borda («sem vão no fim da linha»)."""
import unittest

from tests.tela_base import Tela, base, BANCOS
from tests.test_tela_datas import INV

MEDIR = """() => [...document.querySelectorAll('.seg:not(.bc-abas)')].filter(s => s.offsetParent).map(s => {
  const bs = [...s.children].filter(b => b.tagName === 'BUTTON' && b.offsetParent);
  const sr = s.getBoundingClientRect(), qs = bs.map(b => b.getBoundingClientRect()), linhas = [];
  for (const q of qs) { const varias = bs.length === 3 || bs.length === 5, l = varias ? linhas.find(x => Math.abs(x[0].top - q.top) < 3) : linhas[0]; l ? l.push(q) : linhas.push([q]); }
  const mesma = l => Math.max(...l.map(q => q.width)) - Math.min(...l.map(q => q.width)) <= 1.5, fim = Math.max(...qs.map(q => q.right));
  return { onde: bs.map(b => b.textContent.replace(/\\s+/g, ' ').trim()).join(' | '),
    iguais: linhas.every(l => mesma(l) && (linhas.length < 2 || Math.max(...l.map(q => q.right)) > fim - 1.5)),
    cortados: bs.filter(b => b.scrollWidth > b.clientWidth + 1 || b.scrollHeight > b.clientHeight + 2).map(b => b.textContent.trim()),
    fora: bs.some(b => b.getBoundingClientRect().right > sr.right + 1) };
})"""


class TestSegIguais(Tela):
    maxDiff = None

    def conferir(self, onde):
        for s in self.pg.evaluate(MEDIR):
            self.assertTrue(s["iguais"], f"{onde}: {s['onde']}: os botões do mesmo tamanho")
            self.assertEqual(s["cortados"], [], f"{onde}: {s['onde']}: sem texto cortado")
            self.assertFalse(s["fora"], f"{onde}: {s['onde']}: dentro da borda")

    def todas(self):
        d = base(bancos=BANCOS, investimentos=[INV])
        for aba in ("integracoes", "dados", "aparencia", "opcoes"):
            self.abrir(d, ui={"tab": "mais", "maisTela": "config", "maisAba": aba})
            self.conferir(f"Configurações › {aba}")
        for tela in ("bancos", "invest", "caixa", "beneficios", "graficos", "relatorio"):
            self.abrir(d, ui={"tab": "mais", "maisTela": tela})
            self.conferir(f"Mais › {tela}")
        for tab in ("inicio", "caixa", "investimentos"):
            self.abrir(d, ui={"tab": tab})
            self.conferir(tab)
        for abrir, onde in (("T.abrirLancamento(null, { tipo: 'despesa' })", "Nova despesa"),
                            ("T.abrirLancamento(null, { tipo: 'despesa', repete: 'mensal' })", "Novo fixo"),
                            ("T.abrirInvestimento(null)", "Novo investimento"), ("T.abrirInvestimento('i-cdb')", "Editar investimento"),
                            ("T.abrirBanco('b-azul')", "Editar banco"), ("T.abrirBeneficio(null)", "Novo benefício"),
                            ("(T.abrirBeneficio(null), T.FBEN.origem = 'conta:k-ana', T.pintarFolha())", "Novo benefício, da conta"),
                            ("(T.abrirBeneficio(null), T.FBEN.tipo = 'milhas', T.pintarFolha())", "Novo benefício, milhas"),
                            ("(T.abrirMeta(null), T.FMETA.tipo = 'gasto', T.pintarFolha())", "Nova oportunidade")):
            self.abrir(d)
            self.js(f"({abrir}, true)")
            self.esperar()
            self.conferir(onde)

    def tamanho(self, w, h):
        self.pg.set_viewport_size({"width": w, "height": h})
        self.addCleanup(lambda: self.pg.set_viewport_size({"width": self.LARGURA, "height": self.ALTURA}))

    def test_celular(self):
        self.todas()

    def test_celular_estreito(self):
        self.tamanho(320, 700)
        self.todas()

    def test_computador(self):
        self.tamanho(1280, 860)
        self.todas()


if __name__ == "__main__":
    unittest.main()
