"""1.186.0, as medidas da skill padroes-tela (o coordenador, com a auditoria _revisao/padroes-fora.md, GerencIA 2 a 7): os
nomes em maiúsculas espaçadas (o resumo do Caixa, o Fim do mês, as linhas do cartão do Caixa, as Horas) como se escrevem; o
nome da opção das Configurações em 600 15px; nada passa da largura em 390 e 320 px. Dados inventados da prévia."""
import unittest

from tests.tela_base import Tela, LARGURA

try:
    from playwright.sync_api import sync_playwright
except ImportError:  # pragma: no cover
    sync_playwright = None

# os papéis medidos num elemento de cada classe posto no #app (o estilo é o da classe, com ou sem dados na tela)
PAPEIS = """(() => { const a = document.querySelector('#app'), w = document.createElement('div');
  w.innerHTML = '<div class="cx-resumo"><div><span>Entradas</span></div></div><div class="fim-hero"><span class="fim-diz">Vai sobrar</span></div>'
    + '<div class="cxv-l"><span class="cxv-k">Entra</span></div><div class="hr-hero"><span class="hr-k">Este mês</span></div>';
  a.append(w);
  const r = ['.cx-resumo span', '.fim-diz', '.cxv-k', '.hr-k'].map(s => (c => [s, c.textTransform, c.letterSpacing, c.fontSize, c.fontWeight].join(' '))(getComputedStyle(w.querySelector(s))));
  w.remove(); return r; })()"""


@unittest.skipUnless(sync_playwright, "precisa do playwright")
class TestPadroes1186(Tela):
    def test_os_nomes_como_se_escrevem(self):
        self.abrir()
        self.assertEqual(self.js(PAPEIS), [".cx-resumo span none normal 13px 400", ".fim-diz none normal 14px 500",
                                           ".cxv-k none normal 14px 500", ".hr-k none normal 14px 500"])

    def test_o_nome_da_opcao_em_600_15px(self):
        self.abrir()
        self.ir_mais("config", "dados")
        b = self.js("[...document.querySelectorAll('#app .opts .ot b')].map(b => (s => s.fontSize + ' ' + s.fontWeight)(getComputedStyle(b)))")
        self.assertTrue(b, "há opções na aba")
        self.assertEqual(set(b), {"15px 600"})

    def test_nada_passa_da_largura_em_390_e_320(self):
        self.abrir()
        for w in (390, 320):
            with self.subTest(w=w):
                self.pg.set_viewport_size({"width": w, "height": 844})
                self.addCleanup(lambda: self.pg.set_viewport_size({"width": self.LARGURA, "height": self.ALTURA}))
                self.pg.wait_for_timeout(300)
                for aba in ("inicio", "caixa"):
                    self.ir(aba)
                    self.assertEqual(self.js(LARGURA), {"passa": False, "fora": [], "cortados": []}, f"{w} px, {aba}")


if __name__ == "__main__":
    unittest.main()
