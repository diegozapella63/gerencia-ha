"""1.187.0 (o dono: "igual fizemos nas cores dos comodos, também termos cores para as pessoas e pets e os botões se entenderem
nessas cores em todos os apps"; a regra: "o tema é o que prevalece… serve somente para o botão"), na tela (a prévia): a cor
de cada pessoa vem do `pessoas` da CronologIA (no state, S.pessoasCor), achada pelo nome (o inteiro sem acento nem
maiúsculas; senão, o primeiro nome que só uma tem). Com cor, o botão da pessoa tem o pontinho na cor dela e, marcado, o fundo
com 18% da cor e a borda na cor; sem cor, fica como antes. O Quem recebe pela `cor` que o servidor põe em cada pessoa. A
régua contra o botão do mesmo papel; o tema não muda; 390 e 1280 px. Pessoas inventadas (Ana, Beto, Carla) e o Rex."""
import json
import os
import tempfile
import unittest

from tests.tela_base import Tela, base, BANCOS, REGUA
from tests.test_tela_invest import INVS

# o Beto é «Beto Souza» na CronologIA (o primeiro nome acha); a Carla não está lá; a Ana tem a cor pelo servidor (Quem recebe)
CRONOLOGIA = [{"nome": "Beto Souza", "cor": "azul"}, {"nome": "Rex", "cor": "ouro"}]
AZUL, ROSA = "rgb(98, 181, 255)", "rgb(255, 119, 169)"
PESSOAS = [{"id": "person.ana", "nome": "Ana", "celular": True, "eu": True, "cor": "rosa"}, {"id": "person.beto", "nome": "Beto", "celular": True, "eu": False}]
BOTAO = """(sel) => { const e = document.querySelector(sel); if (!e) return null; const d = e.querySelector('.bol'), s = getComputedStyle(e);
  return { ponto: d ? getComputedStyle(d).backgroundColor : '', icone: !!e.querySelector('svg'), fundo: s.backgroundColor, borda: s.borderTopColor, letra: s.color }; }"""
TINTA = """([cor, perto, base]) => { const t = document.createElement('span');
  t.style.cssText = `display:block;border-top:1px solid ${cor};background:color-mix(in srgb, ${cor} 18%, ${base})`;
  document.querySelector(perto).append(t); const s = getComputedStyle(t), o = [s.borderTopColor, s.backgroundColor]; t.remove(); return o; }"""
TEMA = "() => [document.documentElement.dataset.theme || '', getComputedStyle(document.documentElement).getPropertyValue('--accent').trim()]"
DO_APP = "(perto) => { const t = document.createElement('span'); t.style.cssText = 'display:block;background:var(--accent)'; document.querySelector(perto).append(t); const c = getComputedStyle(t).backgroundColor; t.remove(); return c; }"


class TestPessoasCor(Tela):
    def setUp(self):
        self.js("(T.S.pessoasCor = a, true)", CRONOLOGIA)
        self.addCleanup(lambda: self.js("(T.S.pessoasCor = [], true)"))

    def regua(self, novo, ref):
        """A régua da skill, sem o tamanho do ícone (o pontinho não é um ícone desenhado)."""
        return [x for x in self.js(REGUA % (novo, ref)) if not x.startswith("icone")]

    def foto(self, nome):
        self.pg.screenshot(path=os.path.join(os.environ.get("GERENCIA_SHOTS") or tempfile.gettempdir(), nome))

    def test_o_nome_acha_a_cor(self):
        self.abrir()
        self.assertEqual(self.js("['Beto', 'beto souza', 'BÉTO', 'Rex', 'Carla', '', 'Beto Lima'].map(T.corDaPessoa)"),
                         ["#62B5FF", "#62B5FF", "#62B5FF", "#F2C14E", "", "", "#62B5FF"])
        self.js("(T.S.pessoasCor = [{nome: 'Bia Lima', cor: 'verde'}, {nome: 'Bia Rocha', cor: 'lilas'}, {nome: 'Rui', cor: 'roxo'}], true)")
        self.assertEqual(self.js("['Bia', 'Bia Rocha', 'Rui'].map(T.corDaPessoa)"), ["", "#B99BFF", ""], "dois com o mesmo primeiro nome: sem cor; cor fora da paleta: sem cor")
        self.js("(T.S.pessoasCor = undefined, true)")
        self.assertEqual(self.js("T.corDaPessoa('Beto')"), "", "sem a CronologIA, sem cor")

    def test_filtro_de_terceiros(self):
        for largura in (390, 1280):
            with self.subTest(largura=largura):
                self.pg.set_viewport_size({"width": largura, "height": 900})
                self.addCleanup(lambda: self.pg.set_viewport_size({"width": self.LARGURA, "height": self.ALTURA}))
                self.abrir(base(bancos=BANCOS, investimentos=INVS), ui={"tab": "investimentos", "filtro": "terc"})
                tema0 = self.pg.evaluate(TEMA)
                beto, carla = '#app [data-a="pessoa-f"][data-v="Beto"]', '#app [data-a="pessoa-f"][data-v="Carla"]'
                b, c = self.pg.evaluate(BOTAO, beto), self.pg.evaluate(BOTAO, carla)
                self.assertEqual([b["ponto"], b["icone"], c["ponto"], c["icone"]], [AZUL, False, "", True], "o Beto com o pontinho azul; a Carla com o ícone")
                self.assertEqual(self.regua(beto, '#app [data-a="banco-f"][data-v="b-azul"]'), [], "a pessoa igual ao banco (o mesmo papel, com o pontinho)")
                self.clicar(beto)
                b = self.pg.evaluate(BOTAO, beto)
                self.assertEqual([b["borda"], b["fundo"]], self.pg.evaluate(TINTA, [AZUL, "#app .fil-chips", "transparent"]), "marcado: o fundo a 18% e a borda azuis")
                self.assertEqual(self.pg.evaluate(TEMA), tema0, "o tema não muda")
                self.clicar(carla)
                self.assertEqual(self.pg.evaluate(BOTAO, carla)["fundo"], self.pg.evaluate(DO_APP, "#app .fil-chips"), "a Carla, sem cor, marcada na cor do app como antes")
                if largura == 1280:  # a barra lateral: o quadrinho do Beto na cor dele, o da Carla como antes
                    self.assertEqual(self.js("[...document.querySelectorAll('.side-item[data-a=\"pessoa\"] .side-tile')].map(t => [t.textContent, t.classList.contains('terc'), t.style.getPropertyValue('--c')])"),
                                     [["B", False, "#62B5FF"], ["C", True, ""]])
                    # 1.188.0 (o dono: "faltou o R$ da moeda aqui"): os valores da barra lateral com o R$
                    nums = self.js("[...document.querySelectorAll('.side-item .sl-num')].map(e => e.textContent)")
                    self.assertTrue(nums and all(n.startswith("R$ ") for n in nums), nums)
                self.foto(f"pessoas-cor-filtro-{largura}.png")

    def test_grupos_por_dono(self):
        self.abrir(base(bancos=BANCOS, investimentos=INVS), ui={"tab": "investimentos"})
        self.assertEqual(self.js("T.grupos(T.S.d.investimentos, 'dono').filter(g => g.k !== 'Meu').map(g => [g.k, g.cor])"),
                         [["Beto", "#62B5FF"], ["Carla", "var(--c3)"]], "o grupo do Beto na cor dele; o da Carla, a da ordem")

    def test_quem_recebe(self):
        self.js("(window.__od = T.api.avisoPessoas, T.api.avisoPessoas = async () => (a), T.S.avisoPessoas = undefined, T.S.avisoPedido = null, true)", {"pessoas": PESSOAS})
        self.addCleanup(lambda: self.js("(T.api.avisoPessoas = window.__od, T.S.avisoPessoas = undefined, T.S.avisoPedido = null, true)"))
        self.abrir(base(bancos=BANCOS, ajustes={"dicas_aviso": True, "dicas_para": ["person.ana"]}))
        self.ir_mais("config", "opcoes")
        self.pg.wait_for_selector("#op-dicas .quem-p")
        ana, beto = '#op-dicas [data-v="person.ana"]', '#op-dicas [data-v="person.beto"]'
        a, b = self.pg.evaluate(BOTAO, ana), self.pg.evaluate(BOTAO, beto)
        self.assertEqual([a["ponto"], a["icone"], b["ponto"], b["icone"]], [ROSA, False, "", True])
        self.assertEqual([a["borda"], a["fundo"]], self.pg.evaluate(TINTA, [ROSA, "#op-dicas .sub-box", "transparent"]), "a Ana marcada no fundo e na borda rosa")
        self.clicar(beto)
        self.assertEqual(self.regua(ana, beto), [], "a pessoa com cor igual à sem cor (as duas marcadas)")
        self.foto("pessoas-cor-quem-recebe-390.png")


if __name__ == "__main__":
    unittest.main()
