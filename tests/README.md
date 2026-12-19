# Testes do GerencIA

Três camadas, rodando a cada push no GitHub (aba Actions):

| Camada | Onde | Como rodar | O que confere |
|---|---|---|---|
| Unitários e servidor | `tests/test_*.py` (fora `test_tela*`) | `tests/run.sh` (o mesmo que `python3 -m unittest discover -s tests -t .`; `tests/run.sh test_calc.py` roda só um) | cada parte do servidor (`calc.py`, `bens.py`, `voz.py`, `integracao.py`, `ferramentas.py`, `assinaturas.py`, `oportunidades.py`, `beneficios.py`, `milhas.py`, `promocoes.py`, `pdf.py`, `pdfsenha.py`, `emails.py`, `avisos.py`, `chat.py`, `server.py`), a versão igual nos três lugares (`test_versao.py`), nenhuma função do app.js com o nome de outra (`test_app_js.py`), funções e rotas HTTP, com a IA, a fala, o Banco Central e o Home Assistant de mentira |
| Tela | `tests/test_tela*.py` | o mesmo comando (precisa do playwright) | o `app.js` de verdade num Chromium, sem servidor: os cálculos um a um (iguais ao `calc.py`) e o que a pessoa faz em cada área: caixa, investimentos, aplicar/transferir/gráficos, IA/câmera/fala, início/mais/navegação, chat e sistema (o caminho do servidor com um fetch falso, o microfone de verdade do Chromium, arrastar, tema, opções) |
| Visuais | `tests/e2e/*.py` | `tests/e2e/run.sh` (ou `tests/e2e/run.sh fluxo2 bens_e2e`) | o app inteiro com o servidor de verdade: clica, digita, confere e grava capturas |

O GitHub instala o Chromium, o `qpdf` e o `pdftotext` e falha se algum teste for pulado. No computador: `pip install playwright && playwright install chromium` (sem ele, os testes da tela são pulados) e `apt install qpdf poppler-utils` (sem eles, os testes que abrem o PDF num leitor de verdade são pulados). As faturas com senha de `tests/fixtures/pdf_senha` são inventadas (ver o LEIAME de lá).

## Testes da tela (`tests/tela_base.py`)

A página abre por `file://` com `window.GERENCIA_DEMO = true` (a prévia: os dados ficam na memória) e `window.GERENCIA_TESTE = true`. Com isso, o `app.js` entrega qualquer função ou variável de dentro pelo nome: `T.totais(...)`, `T.S` (estado da tela), `T.LF` (formulário aberto), `T.api` (dá para trocar uma função por uma falsa). Fora dos testes isso não existe.

O relógio fica parado em 02/11/2026 10:00 (São Paulo) e a tela tem 390 px. A classe `Tela` tem os ajudantes: `abrir(dados)` (grava os dados e abre na tela Início), `ir("caixa")`, `clicar`, `digitar` (dinheiro entra em centavos: 5990 = 59,90), `preencher`, `texto`, `folha()` (título da janela de cima), `niveis()`, `voltar()` (o Voltar do celular), `dados()`, `aviso()` e `js("expressão com T")`. Cada teste começa com `abrir(...)` com só os dados de que precisa.

## Visuais (`tests/e2e`)

Cada script confere com `tests/e2e/_confere.py` (`igual`, `tem`, `sim`, `perto`, `valores`...): cada verificação imprime `ok ...` ou `FALHOU ...`. O `run.sh` dá o script como falho se aparecer `FALHOU`, uma exceção ou erro de JavaScript (linha `ERROS [...]` não vazia), e mostra quantas verificações passaram. Usa as portas 8099 (GerencIA) e 8098 (InventarIA, para os testes de bens, a partir de `../inventario-ha`): não rode duas baterias ao mesmo tempo, nem junto com as dos outros apps da família (que usam as mesmas portas). Para rodar ao lado de outra, isole a rede: `unshare -n` com o loopback ligado. As capturas ficam em `$E2E_TMP/shots`. Valores que dependem do dia (juros, datas) são conferidos por relação (antes + aporte = depois) ou calculados a partir de hoje.

Um clique ou uma leitura que não acha o que procura desiste em 8 s (o `set_default_timeout(8000)` de cada página ou contexto; o padrão do Playwright é 30 s); um download espera até 30 s, com o motivo ao lado. No GitHub, os visuais rodam em 3 máquinas ao mesmo tempo: `E2E_PARTE=k E2E_PARTES=n tests/e2e/run.sh` roda um script a cada n, a partir do k-ésimo.

## Peças que ajudam (`tests/base.py`)

- `Servidor()`: sobe o `server.py` num processo, numa porta livre, com pastas temporárias, a IA e a fala simuladas e o Banco Central desligado; `get`, `post`, `put` devolvem `(status, cabeçalhos, corpo)`.
- `importar_servidor()`: importa o `server.py` com as mesmas pastas temporárias, para testar as funções direto.
- `ServidorFalso(rotas)`: um servidor HTTP de mentira (o InventarIA, o Home Assistant, o Banco Central, a página de preços) que guarda os pedidos.
- `WSFalso(responder)`: a API WebSocket do Home Assistant, só o bastante para o `voz.py` e a escuta dos e-mails (`emails.Escuta`).

## Cobertura

`python3 tools/cobertura.py` roda os testes (e diz quais deram problema) e mostra quanto de cada arquivo do servidor foi percorrido (inclusive o `server.py` que os testes HTTP sobem em outro processo) e do `app.js` nos testes da tela (pelo Profiler do Chromium: linhas e funções); `--faltando server.py` ou `--faltando app.js` lista as linhas que nenhum teste passou. Só biblioteca padrão (e o playwright, para a tela). Os testes visuais não entram nessa conta (Aplicar, Transferir e a conversa com o servidor de verdade estão neles). A meta é pelo menos 95% das linhas em cada arquivo, com testes que conferem o resultado (não só passam pela linha).

A tela tem a medida da família: `python3 tools/cobertura_tela.py` roda os `tests/test_tela*.py` e mostra as linhas, os caminhos e as funções do `app.js` (`--linhas` e `--funcoes`: o que falta; `--minimo 95` falha abaixo disso). Quem mede é o `tests/cobertura_tela.py` (igual nos apps em Python), ligado pelo `tests/__init__.py` quando há `COBERTURA_TELA=<pasta>` no ambiente; com ela, o `tela_base.py` abre a página por um servidor local numa porta livre (a medida só conta o que vem por http) e o `_confere.py` liga a medida nos visuais. Para juntar os dois: `COBERTURA_TELA=<pasta> tests/run.sh "test_tela*.py"`, `COBERTURA_TELA=<pasta> tests/e2e/run.sh` e `python3 tools/cobertura_tela.py --juntar <pasta>`. Sem a variável, nada muda.

## Variáveis do servidor para testar

`GERENCIA_DEV=1` (aceita qualquer endereço), `GERENCIA_IA_MOCK=1` (IA e fala simuladas), `GERENCIA_FONTES_MOCK=<pasta>` (páginas de preço das assinaturas, ver `tests/e2e/fixtures/fontes`), `GERENCIA_DOLAR=5.04`, `GERENCIA_BCB=<url>` (Banco Central), `GERENCIA_TESOURO=<url>` e `GERENCIA_TESOURO_DADOS=<url>` (o Tesouro Direto: a tabela Investir e os dados abertos; nos testes, um endereço que não responde ou `tests/e2e/fixtures/tesouro-investir.csv`), `GERENCIA_PROMOS_BASE=<url>` (as páginas das assinaturas em promoção viram `<url><id>`; nos testes, um endereço que não responde), `GERENCIA_DATA`, `GERENCIA_SHARE`, `GERENCIA_MEDIA`, `GERENCIA_INVENTARIO` (o integracao.json do InventarIA), `GERENCIA_CRONOLOGIA` (1.187.0: o integracao.json da CronologIA, com as cores das pessoas), `GERENCIA_URL_INTERNA` e `GERENCIA_PORTA`.

Dados de exemplo e de testes sempre inventados: nada de nomes, bancos ou valores reais de ninguém.
