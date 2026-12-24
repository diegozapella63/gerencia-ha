"""Tela: o texto de um botão nunca é cortado (o PADROES.md; o dono, com o print do Lançamentos e do Recebimento cortados no
celular: "os textos nunca devem cortar nos botões, em todos os apps, coloca no padrão"). Com a letra do celular maior (aqui,
a letra dos botões em 21 px), o semcorte.js (o mesmo arquivo dos outros apps) leva o nome para a linha de baixo, com o
ícone, e, se preciso, diminui a letra até 80%; só então a fileira perde o ícone (1.163.0, o dono: "Botões devem ter
ícone"), e a letra volta ao maior tamanho que cabe sem ele (1.192.0). Com a letra de volta ao normal, os botões voltam ao
de sempre. Dados inventados (Ana, Beto, Banco Azul)."""
import unittest

from tests.tela_base import Tela, base, BANCOS
from tests.test_tela_datas import INV

GRANDE = """() => { const s = document.createElement('style'); s.id = 'letra-grande';
  s.textContent = '.seg > button, .btn, .chip { font-size: 21px !important; }'; document.head.appendChild(s); }"""
NORMAL = "() => { const s = document.getElementById('letra-grande'); if (s) s.remove(); }"
# os botões à vista que cortam o texto (o nome passa da borda do botão ou de uma parte dele) e os que o semcorte.js ajudou.
# 1.163.0: o semCorte.corta também diz sim ao botão que, na linha de baixo, ficou mais alto que antes (para ele seguir aos
# passos seguintes); no último passo isso fica, e o nome está todo à vista: aqui só conta o corte
CORTADOS = """() => [...document.querySelectorAll('.seg > button, .btn, .chip')].filter(b => b.offsetParent && b.textContent.trim()
  && (b.scrollWidth > b.clientWidth + 1 || b.scrollHeight > b.clientHeight + 2 || [...b.querySelectorAll('*')].some(e => !e.closest('svg')
  && e.clientWidth && e.scrollWidth > e.clientWidth + 1))).map(b => b.textContent.replace(/\\s+/g, ' ').trim())"""
AJUDADOS = """(sel) => [...document.querySelectorAll(sel)].filter(b => b.offsetParent).map(b => [b.textContent.replace(/\\s+/g, ' ').trim(),
  ['sc-sem-ic', 'sc-quebra', 'sc-parte'].filter(c => b.classList.contains(c)).join(' '), b.style.fontSize])"""
# o ícone de cada botão à vista: [nome, altura, o ícone à vista]
ICONES = """(sel) => [...document.querySelectorAll(sel)].filter(b => b.offsetParent).map(b => { const s = b.querySelector(':scope > svg');
  return [b.textContent.replace(/\\s+/g, ' ').trim(), b.offsetHeight, !!s && s.getBoundingClientRect().width > 0 && getComputedStyle(s).display !== 'none']; })"""
QUADROS = "() => new Promise(r => requestAnimationFrame(() => requestAnimationFrame(r)))"
# 1.193.1 (o dono: "botões devem ocupar a largura inteira da tela."): numa grade de escolhas, a última sozinha numa linha vai até a borda;
# a dos botões de ação, não. E a fileira de três nomes, de 120 a 420 px: com o ícone à vista, a letra nunca fica com menos de 12 px
GRADE = """(cls) => { const d = document.createElement('div'); d.className = 'seg';
  d.style.cssText = 'display:grid;grid-template-columns:repeat(2,1fr);gap:8px;width:280px;margin:10px;padding:0;border:0';
  d.innerHTML = ['Uma', 'Duas', 'Três', 'Quatro', 'Cinco'].map(n => `<button type="button" class="${cls}">${n}</button>`).join('');
  document.body.prepend(d); window.semCorte.conferir(document);
  const l = [...d.children].map(b => Math.round(b.getBoundingClientRect().width)); d.remove(); return l; }"""
LETRAS = """() => { const ruins = [], d = document.createElement('div'); d.className = 'seg'; document.body.prepend(d);
  for (let w = 120; w <= 420; w += 10) {
    d.style.cssText = `display:flex;flex-wrap:nowrap;gap:6px;width:${w}px;margin:10px`;
    d.innerHTML = ['Lançamentos', 'Recebimento', 'Categorias'].map(t => `<button type="button" style="flex:1 1 0;min-width:0;white-space:nowrap;overflow:hidden;` +
      `font-size:14px;padding:0 6px;display:flex;align-items:center;gap:5px"><svg width="17" height="17" style="flex:none"></svg>${t}</button>`).join('');
    window.semCorte.conferir(document);
    for (const b of d.children) { const l = parseFloat(getComputedStyle(b).fontSize), ic = b.firstElementChild.getClientRects().length > 0;
      if (l < 11.15 || (ic && l < 11.99) || b.scrollWidth > b.clientWidth + 1) ruins.push([w, b.textContent, l, ic]); } }
  d.remove(); return ruins; }"""


class TestSemCorte(Tela):
    maxDiff = None

    def grande(self):
        self.pg.evaluate(GRANDE)
        self.addCleanup(lambda: self.pg.evaluate(NORMAL))
        return self.pg.evaluate("() => window.semCorte.conferir(document)")

    def test_o_caixa_com_a_letra_grande(self):
        # 1.146.0: o Lançamentos, o Fluxo e o Categorias viraram abas (as das Configurações); a fileira que cortava fica de
        # exemplo numa barra de escolhas com os nomes compridos, num celular estreito
        self.pg.set_viewport_size({"width": 320, "height": 700})
        self.addCleanup(lambda: self.pg.set_viewport_size({"width": self.LARGURA, "height": self.ALTURA}))
        self.abrir(base(bancos=BANCOS, investimentos=[INV]), ui={"tab": "caixa", "cxModo": "categorias"})
        self.assertEqual(self.pg.evaluate(CORTADOS), [], "com a letra normal, nada corta")
        self.pg.evaluate("""() => { const d = document.createElement('div'); d.className = 'seg'; d.id = 'sc-teste'; d.style.cssText = 'width:280px;flex-wrap:nowrap';
          d.innerHTML = ['Lançamentos', 'Recebimentos'].map(n => `<button style="white-space:nowrap;overflow:hidden"><svg class="ic-s" viewBox="0 0 24 24"></svg>${n}</button>`).join('');
          document.querySelector('#app').prepend(d); }""")
        self.addCleanup(lambda: self.pg.evaluate("() => { const d = document.getElementById('sc-teste'); if (d) d.remove(); }"))
        # 1.165.1: a letra grande, o corte de antes e a conferida numa chamada só. O semcorte.js observa a página e conserta no
        # quadro seguinte: na máquina carregada (a suíte inteira com outra junto), um quadro passava entre duas chamadas, o
        # corte já tinha sido consertado e o «antes» vinha vazio (o teste falhava às vezes e passava sozinho)
        antes, ajudados = self.pg.evaluate(f"() => {{ ({GRANDE})(); return [({CORTADOS})(), window.semCorte.conferir(document)]; }}")
        self.addCleanup(lambda: self.pg.evaluate(NORMAL))
        self.assertIn("Recebimentos", " ".join(antes), "a letra grande cortava o nome")
        self.assertGreater(ajudados, 0)
        self.assertEqual(self.pg.evaluate(CORTADOS), [], "nenhum botão corta")
        fileira = self.pg.evaluate(AJUDADOS, "#sc-teste > button")
        # 1.163.0: primeiro a linha de baixo e a letra menor (uma palavra sozinha só cabe assim), até 80%; o ícone sai só
        # depois disso, e a fileira inteira fica igual
        self.assertTrue(all("sc-quebra" in f[1] and f[2] and 16.8 <= float(f[2][:-2]) <= 21 for f in fileira), f"a letra menor, até 80%: {fileira}")
        # 1.192.0: sem os ícones, a letra é a maior que cabe (ficava em 80%, com lugar sobrando): com o ícone de volta na mesma
        # letra, um nome corta; e, sem ele, 5% a mais também cortaria
        self.assertTrue(all("sc-sem-ic" in f[1] for f in fileira), f"a fileira de dois não cabe com os ícones nem em 80%: {fileira}")
        maior = self.pg.evaluate("""() => { const bs = [...document.querySelectorAll('#sc-teste > button')], corta = () => bs.some(b => b.scrollWidth > b.clientWidth + 1);
          const antes = bs.map(b => b.style.fontSize), sem = corta();
          bs.forEach(b => b.classList.remove('sc-sem-ic')); const com = corta(); bs.forEach(b => b.classList.add('sc-sem-ic'));
          bs.forEach(b => b.style.setProperty('font-size', parseFloat(b.style.fontSize) + 21 * 0.05 + 'px', 'important')); const mais = corta();
          bs.forEach((b, i) => b.style.setProperty('font-size', antes[i], 'important')); return [sem, com, mais, parseFloat(antes[0])]; }""")
        self.assertEqual(maior[:2], [False, True], f"sem o ícone cabe, com ele não: {maior}")
        self.assertTrue(maior[2] or maior[3] == 21, f"a maior letra que cabe: {maior}")
        self.assertEqual(len({(f[1], f[2]) for f in fileira}), 1, f"a fileira igual: {fileira}")
        # a letra volta ao normal: com a largura de novo, tudo volta ao de sempre
        self.pg.evaluate(NORMAL)
        self.pg.evaluate("() => window.semCorte.conferir(document)")
        self.assertTrue(all(not f[1] and not f[2] for f in self.pg.evaluate(AJUDADOS, ".seg > button")), "os botões de volta ao de sempre")

    def test_1_163_o_icone_sai_por_ultimo(self):
        """1.163.0: os passos do semcorte.js numa fileira de nomes compridos, com a letra de sempre: o nome vai para a linha de
        baixo com o ícone, na altura de antes, e nada mais; numa fileira estreita demais, a letra desce até 80% e só então
        o ícone sai."""
        self.abrir(base(bancos=BANCOS))
        def fileira(id_, largura, nomes, medir):
            """Põe a fileira e mede o de antes na mesma chamada. 1.165.1: o semcorte.js observa a página e conserta no quadro
            seguinte; com a máquina carregada, um quadro passava entre duas chamadas e o «antes» já vinha consertado."""
            pos = f"""([id, w, nomes]) => {{ const d = document.createElement('div'); d.className = 'seg'; d.id = id; d.style.cssText = `width:${{w}}px;flex-wrap:nowrap`;
              d.innerHTML = nomes.map(n => `<button style="white-space:nowrap;overflow:hidden"><svg class="ic-s" viewBox="0 0 24 24"></svg>${{n}}</button>`).join('');
              document.querySelector('#app').prepend(d); return ({medir})(); }}"""
            self.addCleanup(lambda: self.pg.evaluate("id => { const d = document.getElementById(id); if (d) d.remove(); }", id_))
            return self.pg.evaluate(pos, [id_, largura, nomes])
        alturas = [h for _, h, _ in fileira("sc-duas", 280, ["Adicionar e abrir outro", "Adicionar"], f"() => ({ICONES})('#sc-duas > button')")]
        letra, ajudados = fileira("sc-estreita", 150, ["Recebimentos", "Lançamentos"],
                                  "() => [parseFloat(getComputedStyle(document.querySelector('#sc-estreita > button')).fontSize), window.semCorte.conferir(document)]")
        self.assertGreater(ajudados, 0)
        self.assertEqual(self.pg.evaluate(CORTADOS), [], "nenhum botão corta")
        self.assertEqual([f[1:] for f in self.pg.evaluate(AJUDADOS, "#sc-duas > button")], [["sc-quebra", ""]] * 2,
                         "só a linha de baixo, com a letra de sempre")
        self.assertEqual(self.pg.evaluate(ICONES, "#sc-duas > button"), [["Adicionar e abrir outro", alturas[0], True], ["Adicionar", alturas[1], True]],
                         "com o ícone e na altura de antes")
        estreita = self.pg.evaluate(AJUDADOS, "#sc-estreita > button")
        self.assertTrue(all(f[1] == "sc-sem-ic sc-quebra sc-parte" and float(f[2][:-2]) == round(letra * 0.8, 2) for f in estreita),
                        f"nem sem o ícone cabe com a letra em 80%: a palavra quebra: {estreita}")

    def test_1_163_o_pe_da_nova_despesa_com_os_icones(self):
        """1.163.0 (o dono, com o print do Adicionar e lançar outro e do Adicionar sem os ícones num celular: "Cadê os ícones no
        botão adicionar? Todo. Botões devem ter ícone"): em 320 e em 390 px, os dois botões do pé com o ícone, do mesmo
        tamanho, nos 50 px da família, sem cortar e sem a ajuda do semcorte.js (o nome vai em duas linhas justas)."""
        for w in (320, 390):
            self.pg.set_viewport_size({"width": w, "height": 700})
            self.addCleanup(lambda: self.pg.set_viewport_size({"width": self.LARGURA, "height": self.ALTURA}))
            self.abrir(base(bancos=BANCOS))
            self.js("(T.abrirLancamento(null, { tipo: 'despesa' }), true)")
            self.esperar()
            self.pg.evaluate("() => window.semCorte.conferir(document)")
            self.assertEqual(self.pg.evaluate(ICONES, "#folhas .folha-pe .btn"), [["Adicionar e lançar outro", 50, True], ["Adicionar", 50, True]], w)
            self.assertEqual(self.pg.evaluate(AJUDADOS, "#folhas .folha-pe .btn"), [["Adicionar e lançar outro", "", ""], ["Adicionar", "", ""]], w)
            larguras = self.js("[...document.querySelectorAll('#folhas .folha-pe .btn')].map(b => Math.round(b.getBoundingClientRect().width))")
            self.assertEqual(larguras[0], larguras[1], f"{w}: os dois do mesmo tamanho")
            self.assertEqual(self.pg.evaluate(CORTADOS), [], w)

    def test_1_193_1_a_ultima_escolha_sozinha_e_a_letra_de_12(self):
        self.abrir(base(bancos=BANCOS))
        larguras = self.pg.evaluate(GRADE, "escolha")
        self.assertEqual((larguras[4], len(set(larguras[:4]))), (280, 1), larguras)
        larguras = self.pg.evaluate(GRADE, "btn")
        self.assertEqual(larguras[4], larguras[0], f"os botões de ação ficam do mesmo tamanho: {larguras}")
        self.assertEqual(self.pg.evaluate(LETRAS), [])

    def test_o_tipo_da_nova_despesa(self):
        self.abrir(base(bancos=BANCOS))
        self.js("(T.abrirLancamento(null, { tipo: 'despesa' }), true)")
        self.esperar()
        self.grande()
        self.assertEqual(self.pg.evaluate(CORTADOS), [], "nenhum botão corta")
        tipo = " ".join(f[0] for f in self.pg.evaluate(AJUDADOS, ".folha .tipo-seg > button"))
        self.assertIn("Recebimento", tipo)

    def test_no_celular_estreito(self):
        self.pg.set_viewport_size({"width": 320, "height": 700})
        self.addCleanup(lambda: self.pg.set_viewport_size({"width": self.LARGURA, "height": self.ALTURA}))
        d = base(bancos=BANCOS, investimentos=[INV])
        for ui in ({"tab": "caixa"}, {"tab": "investimentos"}, {"tab": "mais", "maisTela": "beneficios"},
                   {"tab": "mais", "maisTela": "config", "maisAba": "aparencia"}):
            self.abrir(d, ui=ui)
            self.grande()
            self.assertEqual(self.pg.evaluate(CORTADOS), [], f"{ui}: nenhum botão corta")
            self.pg.evaluate(NORMAL)


if __name__ == "__main__":
    unittest.main()
