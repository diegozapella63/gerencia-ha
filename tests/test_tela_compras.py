"""1.205.0 (GE-N02), na tela: as compras do cartão pelo aviso do banco no Agora, a conferência e o cartão das Integrações.
Celulares, lojas e valores inventados."""
import os
import unittest

from tests.tela_base import Tela
from tests.test_tela_email import INTEG, TelaEmail as _TelaEmail, email, lanc

FOTOS = os.environ.get("GE_FOTOS", "")
CELS = [{"ent": "sensor.a_last_notification", "nome": "Celular da Ana", "pessoa": "Ana"}, {"ent": "sensor.b_last_notification", "nome": "Celular do Beto", "pessoa": ""}]


def compras(*linhas):
    return email(9, "conferir", "Compras do cartão", assunto="", origem="celular", endereco="", arquivo="",
                 resultado={"lancamentos": list(linhas) or [dict(lanc("Padaria Lume", 25.9, ""), banco="Banco Lua", situacao="feito", pessoa="Ana"),
                                                            dict(lanc("Farmácia Aurora", 40, ""), banco="Banco Lua", situacao="feito", pessoa="Ana")], "investimentos": []})


class Compras(_TelaEmail):
    def tearDown(self):
        self.pg.set_viewport_size({"width": 390, "height": 844})
        super().tearDown()

    def foto(self, nome, sel=None):
        if FOTOS:
            (self.pg.locator(sel) if sel else self.pg).screenshot(path=f"{FOTOS}/ge-compras-{nome}.png")

    def com(self, itens=(), ui=None, cels=CELS, **aj):
        self.js("(T.api._celulares = a, true)", cels)
        self.abrir_com(itens, ui=ui, **dict({"email": False, "ia": False, "compras": True, "compras_fora": []}, **aj))

    def test_no_agora_e_a_conferencia(self):
        self.com([compras(), email(1, "conferir")])
        self.assertEqual(self.avisos(), [["Compras do cartão", "Para conferir · 2 lançamentos", "R$ 66"]], "sem a IA; a fatura do e-mail não")
        self.foto("agora")
        self.js("(T.api.__acoes = [], T.api.__feito = T.api.emailAcao, T.api.emailAcao = function (...x) { T.api.__acoes.push(x); return T.api.__feito.apply(this, x); }, true)")
        self.addCleanup(lambda: self.js("(T.api.emailAcao = T.api.__feito, true)"))
        self.clicar('[data-a="email-abrir"]')
        self.assertEqual((self.folha(), self.textos("#folhas .folha-pe .btn")), ("Conferir lançamentos", ["Ignorar", "Adicionar 2 · −R$ 66"]))
        self.foto("conferir")
        antes = len(self.dados()["lancamentos"])
        self.clicar('#folhas [data-a="ia-salvar"]')
        self.pg.wait_for_function("() => window.GERENCIA_TESTE.api.__acoes.length")
        self.assertEqual(self.js("T.api.__acoes"), [["feito", "e00000000009", 2]], "com quantas a pessoa viu")
        novos = self.dados()["lancamentos"][antes:]
        self.assertEqual([(x["descricao"], x["valor"]) for x in novos], [("Padaria Lume", 25.9), ("Farmácia Aurora", 40)])
        self.assertEqual(self.estados()[0], "feito")
        self.assertIn("do cartão", self.js("document.querySelector('.toast, #toast').textContent"))

    def test_ignorar(self):
        self.com([compras()])
        self.clicar('[data-a="email-abrir"]')
        self.clicar('#folhas [data-a="email-ignorar"]')
        self.esperar()
        self.assertEqual((self.estados(), self.avisos()), (["ignorado"], []))
        self.com([compras()], compras=False)
        self.assertEqual(self.avisos(), [], "desligado, nada aparece")

    def test_a_conta_de_quem_e_o_celular(self):
        self.com([])
        r = self.js("(T.S.d.bancos.push({id: 'bz', nome: 'Banco Zeta', cor: '#3366cc', contas: [{id: 'z1', pessoa: 'Beto', cartao: true}, {id: 'z2', pessoa: 'Ana', cartao: true}]}), T.limparMemo && T.limparMemo(),"
                    " [['Ana Maria', true], ['', true], ['Davi', true]].map(([p, c]) => T.contaDoBanco({id: 'bz'}, c, p).id))")
        self.assertEqual(r, ["z2", "z1", "z1"])

    def test_o_cartao_das_integracoes(self):
        self.com([], ui=INTEG, compras=False)
        self.assertEqual((self.texto("#compras h2"), self.js("document.querySelectorAll('#compras .linha-sw').length")), ("Compras do cartão", 1))
        self.clicar('#compras [data-k="compras"]')
        self.esperar()
        self.assertTrue(self.dados()["ajustes"]["compras"])
        self.assertEqual(self.js("[...document.querySelectorAll('#compras .sub-op .linha-sw b')].map(b => b.textContent)"), ["Celular da Ana", "Celular do Beto"])
        self.assertFalse(self.js("!!document.querySelector('#compras .passos')"), "os passos ficam fechados")
        self.clicar('#compras [data-k="sensor.b_last_notification"]')
        self.pg.wait_for_function("() => document.querySelector('#compras [data-k=\"sensor.b_last_notification\"]').getAttribute('aria-checked') === 'false'")
        self.assertEqual(self.dados()["ajustes"]["compras_fora"], ["sensor.b_last_notification"])
        self.clicar('#compras [data-a="recolher"]')
        self.assertEqual(self.js("document.querySelectorAll('#compras .passos li').length"), 4)
        for w in (390, 320, 1280):
            self.pg.set_viewport_size({"width": w, "height": 844})
            self.assertTrue(self.js("document.documentElement.scrollWidth <= innerWidth"), w)
            self.foto(f"cartao-{w}", "#compras")
        self.com([], ui=INTEG, cels=[])
        self.assertIn("Como configurar", self.texto("#compras"))
        self.foto("passos", "#compras")


del Tela, _TelaEmail

if __name__ == "__main__":
    unittest.main()
