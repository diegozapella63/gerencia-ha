# Instruções para quem for mexer neste repositório (pessoas ou IAs)

> Leia também o `PADROES.md`: os padrões da família, iguais em todos os apps. Este arquivo diz o que é só deste app e como cada padrão é feito aqui. O que mudou em cada versão (o pedido do dono e os nomes das funções) está no `HISTORICO.md`: procure nele (grep) antes de mexer numa parte; a versão nova entra no fim dele.

GerencIA é um app (add-on) do Home Assistant para as finanças da casa: caixa (recebimentos, despesas, fixos, cartões e faturas), investimentos com projeção, patrimônio, bens do InventarIA e leitura por IA (fatura, print, foto, mensagem ou fala). Faz parte de uma família de apps do mesmo dono, que conversam entre si pelo Home Assistant:

| App | Repositório | O que é |
|---|---|---|
| GerencIA | `diegozapella63/gerencia-ha` (este) | finanças: caixa, investimentos, contas a pagar |
| CronologIA | `diegozapella63/cronologia-ha` | calendário, rotinas, remédios, placar (mostra as contas daqui) |
| ResolvIA | `diegozapella63/resolvia-ha` | listas de tarefas, pontos, repetição |
| InventarIA | `diegozapella63/inventario-ha` | inventário da casa: cômodos e itens com valor (vira "Bens da casa" aqui) |
| CorrerIA | `diegozapella63/correria-ha` | o contato da CorrerIA Code no WhatsApp: as perguntas sobre finanças vêm para cá |

O Home Assistant instala direto do GitHub (`repository.yaml` + `gerencia/config.yaml`), a partir da branch `main`: o que está em `main` é o que os usuários recebem.

No `config.yaml`, `url` aponta para o repositório e o `panel_admin` fica no padrão do Home Assistant (o painel só para administradores): são as finanças da casa (saldos, investimentos, senhas dos PDFs, exportar e Começar do zero); abrir para todos é decisão do dono.

## Estrutura

```
gerencia/config.yaml          versão e opções do app
gerencia/CHANGELOG.md         o que mudou em cada versão (o HA mostra ao atualizar)
gerencia/DOCS.md              manual do usuário (aba Documentação no HA)
gerencia/app/server.py        servidor HTTP (Python, só biblioteca padrão): rotas /api/*, dados, versões, IA, sensores
gerencia/app/calc.py          cálculos (taxas, valor de hoje, totais, caixa, cartão e fatura); espelho do app.js
gerencia/app/integracao.py    conexão com o CronologIA (contas a pagar, pagar, desfazer, nova)
gerencia/app/novidades.py     1.199.0: as Novidades da versão, no Sobre: lê o CHANGELOG.md; igual nos apps em Python (`tools/iguais.py`)
gerencia/app/bens.py          bens do InventarIA, depreciados por categoria
gerencia/app/voz.py           Falar: fala para texto do Home Assistant (WebSocket feito à mão)
gerencia/app/assinaturas.py   dicas de economia com preços conferidos na página oficial
gerencia/app/oportunidades.py oportunidades de investimento: as taxas do Tesouro Direto (tabela Investir do site; reserva:
                              dados abertos do Tesouro Transparente), as ofertas dos bancos cadastrados lidas pela IA (a página
                              pronta pelo nome do banco, PAGINAS_BANCOS, ou a Página de ofertas do banco, `ofertas`; o trecho
                              conferido, só com FGC), o que avisar e os textos; a conta (equivalente, passa_alvo, comparar_meus)
                              fica no calc.py, igual à do app.js
gerencia/app/beneficios.py    benefícios lidos pela IA (print, foto, PDF, texto ou a página oficial): o pedido, o trecho conferido
                              e o número no trecho; a conta do período fica no calc.py (ciclo_beneficio)
gerencia/app/milhas.py        milhas lidas pela IA (print ou foto da conta: saldo, nível, qualificáveis, o que vence; a página oficial:
                              vantagens do nível, o próximo nível, a tabela de troca e como trocar, só com o trecho conferido); a conta
                              do saldo de hoje e do que falta fica no calc.py (milhas_de, metas_milhas), igual à do app.js
gerencia/app/promocoes.py     assinaturas em promoção: o catálogo (vídeo, música e jogos, com a página oficial e onde funcionam), os
                              aparelhos da casa pelos itens do InventarIA, o pedido à IA e o que vale (o trecho na página, por tempo
                              limitado e mais barato que o de sempre); o resto (ler uma vez por dia, a IA só na página que mudou,
                              avisos) no server.py, com o cache em /data/promocoes.json
gerencia/app/cotacoes.py      cotações da B3 pela brapi (ações, fundos imobiliários, ETFs e BDRs): o preço pelo código, com a chave da casa
gerencia/app/internet.py      1.192.0: a saída para a internet dos endereços que a pessoa ou a IA escreve (só http e https, o nome vira
                              IP público antes de abrir, também nos redirecionamentos); nada da rede de casa
gerencia/app/chat.py          Conversar com a IA: resumo dos dados para a IA, ações propostas (lançar, pagar, saldo) e a conversa guardada
gerencia/app/ferramentas.py   as ferramentas do CorrerIA (WhatsApp, Claude e Gemini): ler e gravar com as regras da tela, sem a IA daqui
gerencia/app/central_ia.py    1.169.0: o Claude e o Gemini do CorrerIA nas caixas das IAs (o share/correria/central.json, o pedido, os
                              anexos em base64, os erros; 1.173.0, o pesquisar e o precos_de); feito para ser igual nos apps em
                              Python (`tools/iguais.py`)
gerencia/app/pdfsenha.py      abre PDF com senha (RC4 e AES de 128 e 256 bits, só biblioteca padrão) para a leitura por IA; as
                              senhas ficam em /data/senhas_pdf.json (fora das exportações e dos backups da pasta share)
gerencia/app/extrato.py       1.200.0: o extrato do banco (OFX e CSV), sem IA: o `ler` e o `para_conferir`, que devolve as linhas da conferência
                              do Ler com IA com o `id_banco` a mais; a rota POST /api/extrato
gerencia/app/emails.py        faturas por e-mail: escuta o evento imap_content do Home Assistant (WebSocket aberto, reconecta
                              sozinho), acha o PDF anexado e decide se é fatura; o resto (imap.fetch_part, senhas, IA) no server.py
gerencia/app/pdf.py           PDF feito à mão (Helvetica, A4 em pé ou deitada, fotos JPG) para o Baixar PDF dos relatórios;
                              o mesmo do CorrerIA e do InventarIA (o `tools/iguais.py` confere)
gerencia/app/avisos.py        avisos no celular: as pessoas da casa e os celulares delas (mesma regra do phones.js do ResolvIA), o envio
gerencia/app/vencimentos.py   1.201.0: os avisos no celular da conta e do investimento que vencem: os ajustes, o que avisar e o texto
gerencia/app/brasilapi.py     1.165.0: feriados nacionais e a lista oficial dos bancos da BrasilAPI, guardados em /data (sem internet, a conta e os comuns)
gerencia/app/cambio.py        1.100.0: a PTAX do Banco Central (dólar, euro, libra) para lançar em outra moeda (uma estimativa)
gerencia/app/energia.py       1.101.0: a Conta de luz pelo consumo de um medidor do Home Assistant (o gasto e a projeção do mês)
gerencia/app/boleto.py        1.204.0: o código do boleto e do Pix da conta (`ler`, `conferir`); a mesma conta do `lerCodigo` e do `avisoCodigo` do app.js
gerencia/app/compras.py       1.205.0: a compra do cartão pelo aviso do banco (`ler`, `do_sensor`, `celulares`); quem escuta é a `ESCUTA_COMPRAS` do server.py (a `emails.Escuta` com outro pedido)
gerencia/app/imposto.py       1.206.0: os gastos que abatem no Imposto de renda (`tipo`, `ler_doc`, `ir_de`, `resumo`); a mesma conta do `tipoIR`, do `lerDoc` e do `irDe` do app.js. `LIMITE` e `ANO_REGRA`: conferir na Receita todo ano
gerencia/app/contasano.py     1.207.0: quanto guardar por mês para as contas do ano (`proxima`, `entradas`, `resumo`); a mesma conta do `proximaConta` e do `contasDoAno` do app.js. Os ajustes: `ano_inv` (o investimento) e `ano_conta` (o 13º)
gerencia/app/memoria_ia.py    a Memória da IA da casa (share/familia/memoria_ia.json), igual em todos os apps
gerencia/app/seguranca.py     os cabeçalhos de segurança e a CSP das respostas, iguais nos apps em Python
gerencia/app/www/             a tela: index.html, app.js (JavaScript puro, sem build), styles.css, fontes
gerencia/app/www/selectsheet.js  as caixas de seleção no visual do app: arquivo igual em todos os apps (no ResolvIA e no
                              CronologIA, frontend/src/selectsheet.js); ao mudar, copie para os outros
gerencia/app/www/*.js         os outros componentes da família (abanova, dobrartudo, semcorte, teclas, textareas), iguais em
                              todos os apps (PADROES.md, «Arquivos iguais»; o `tools/iguais.py` confere)
tools/montar_previa.py        gera preview/gerencia-previa.html (o app num arquivo só, com dados de exemplo)
tools/versao.py               sobe a versão nos três lugares de uma vez (patch, minor ou a versão inteira)
tools/cobertura.py            roda os testes e mostra a cobertura do servidor e do app.js (--faltando arquivo: as linhas)
tools/capturas_docs.py        refaz as capturas do README (docs/*.png) a partir da prévia
tests/                        testes (ver tests/README.md): tests/run.sh (servidor e tela), tests/e2e/run.sh (visuais)
docs/                         capturas de tela do README
```

Os dados ficam em `/data/gerencia.json` (com `rev`: um PUT com revisão velha recebe 409 e o estado atual, e a tela refaz a mudança sobre ele, campo a campo: `persistir`, `juntarDado`), versões em `/data/versoes` (as 3 últimas automáticas e as 3 últimas de cada tipo de antes de uma mudança: `antes-de-importar`, `antes-de-restaurar`, `antes-de-apagar`), imagens dos investimentos em `/data/fotos`, a conversa com a IA em `/data/chat.json` (as últimas 60 mensagens; fora do backup), as senhas dos PDFs em `/data/senhas_pdf.json` (fora das exportações e do backup da pasta share; a tela só vê o fim, ••••45), as faturas por e-mail em `/data/emails.json` e os PDFs delas em `/data/emails` (os últimos 30; fora das exportações), as taxas do Tesouro, as ofertas das páginas e o que já foi avisado em `/data/oportunidades.json`, as assinaturas em promoção (cada página lida, `hash` dos preços, planos e promoções; `vistas` e `avisadas` por id `promo:<serviço>:<hash>`) em `/data/promocoes.json` (os benefícios ficam no próprio `gerencia.json`, em `beneficios`: `{id, nome, origem: fixo:<id>|conta:<id>, tipo: contagem|saldo|vantagem, total, moeda, renova: mes|ano|nunca, desde, validade, usos, descricao? (o que é), url? (o site)}`; a conta do período em `calc.ciclo_beneficio`, igual ao app.js; um benefício `tipo: milhas` é um programa de uma pessoa: `{id, tipo: milhas, nome, pessoa, origem?, saldo, saldo_em, nivel, proximo?: {nivel, pede, tem, unidade: milhas|trechos}, vencem: [{qtd, data}], url?, vantagens: [{nome, trecho?}], resgates: [{nome, milhas, trecho?}], como: [texto], usos}` (os usos depois de `saldo_em` descontam; a conta em `calc.milhas_de`, igual ao app.js; o próximo nível vira uma oportunidade, `calc.metas_milhas`); as oportunidades dos benefícios ficam em `metas`: `{id, origem, tipo: investido|gasto|plano, valor, ganha, periodo?: mes|ano, plano?, trecho?}`, e quanto falta em `calc.progresso_meta` (investido na conta, gasto médio no cartão, a diferença do plano), igual ao app.js; o próximo nível de cada conta entra junto, `calc.metas_conta`; cada conta de um banco é `{id, pessoa, cartao, fechamento, vencimento, debito?: false, nivel?, cartao_nivel?, limite?, adicionais?: [{id, pessoa, limite?}], debito_global?: USD|EUR|GBP, debito_global_adicional?: true, debito_global_para?, credito_global?: USD|EUR|GBP, credito_global_adicional?: true, credito_global_para? (para quem é o adicional), meta_nivel?, meta_valor?}` e um investimento guarda a `conta` escolhida, **Banco · Pessoa** quando o banco tem mais de uma) e backups em `/share/gerencia`.

## Rodar no computador

```
cd gerencia/app
GERENCIA_DEV=1 GERENCIA_IA_MOCK=1 GERENCIA_DATA=/tmp/g/data GERENCIA_SHARE=/tmp/g/share GERENCIA_MEDIA=/tmp/g/media python3 server.py
```

Abra `http://localhost:8099`. Em **Carregar exemplo** aparecem dados inventados. A prévia sem servidor: `python3 tools/montar_previa.py` e abra `preview/gerencia-previa.html`.

## Checklist de toda mudança

1. Implementar. Servidor: só biblioteca padrão do Python. Tela: `gerencia/app/www/app.js` (um IIFE; ações por `data-a`, janelas de baixo com `abrirFolha`/`pintarFolha`/`fecharFolha`, gravação com `persistir`). Cálculo novo vale nos dois lados (`calc.py` e `app.js`).
2. Testar: `tests/run.sh` (servidor e tela; a tela precisa do playwright) e os visuais ligados à mudança (`tests/e2e/run.sh nome ...`). Toda mudança ou bug corrigido vem com o teste dele: na tela, em `tests/test_tela_<área>.py` (ver `tests/README.md`); no servidor, no `tests/test_*.py` da parte; num visual, com verificações do `_confere.py`.
3. Subir a versão: `python3 tools/versao.py patch` (correção, 1.23.0 → 1.23.1) ou `minor` (novidade, 1.23.x → 1.24.0). Ela fica escrita em três lugares, `gerencia/config.yaml` (`version:`), `gerencia/app/server.py` (`VERSAO`) e `gerencia/app/www/app.js` (`const VERSAO`), porque cada um é lido sozinho (a imagem só leva a pasta app/; a tela abre direto do arquivo nos testes e na prévia); o `tests/test_versao.py` confere que estão iguais e que o CHANGELOG começa por ela. A cobertura (`python3 tools/cobertura.py`) fica em pelo menos 95% das linhas de cada arquivo.
4. `gerencia/CHANGELOG.md`: nova seção no topo, em português, do ponto de vista de quem usa (o que mudou na tela, não no código).
5. `gerencia/DOCS.md` quando muda o comportamento ou aparece algo novo.
6. `python3 tools/montar_previa.py` e commit também de `preview/gerencia-previa.html`.
7. Commit em `main` com mensagem em português ("GerencIA 1.24.0: ..."), `git pull --rebase` e push no ramo `pronto` (`git push origin HEAD:pronto`): o `main` anda sozinho quando a imagem do app está guardada (`PADROES.md`, **Toda mudança**). O GitHub roda todos os testes a cada push (aba Actions).

## Arquivos iguais em todos os apps

A lista fica em `tools/iguais.py` e as regras, em **Arquivos iguais** e **Os apps conversam** do `PADROES.md`.

## Como os apps conversam

Pela pasta `/share` do Home Assistant. Mudar um formato aqui exige mudar o outro app junto.

- **CronologIA → GerencIA, as cores das pessoas** (1.187.0): o `pessoas` (`[{nome, pet, cor}]`, cada um com uma das 12 cores) do `share/cronologia/integracao.json` (`CRONOLOGIA_ARQ`; `GERENCIA_CRONOLOGIA` nos testes), lido pelo `pessoas_cor.py` (o mesmo arquivo no InventarIA, no OdisseIA, no EconomIA e no CorrerIA; nunca mude só aqui). O `/api/avisos/pessoas` põe a `cor` em cada pessoa achada pelo nome (o inteiro sem acento nem maiúsculas; senão, o primeiro nome que só uma tem); o `/api/state` leva a lista (`pessoas_cor`: `[{nome, cor}]`) e a tela acha o dono de um investimento de terceiros pela mesma regra (`corDaPessoa`; `hexDaCor` troca o id pela cor da paleta). Sem o arquivo, sem o campo ou sem achar, o botão fica como antes.
- **GerencIA → CronologIA**: este app grava `share/gerencia/integracao.json` (`url`, `ip_url`, `chave`) e responde em `/api/integracao/contas` (com os `avisos` da Agora, sem as contas, de `integracao.avisos`, e o `painel`, `/app/<slug>`: o toque abre `<painel>/agora` ou `/beneficios`), `/pagar`, `/desfazer` e `/nova` com `Authorization: Bearer <chave>` (`integracao.py`). Desligado em **Mais › Configurações › Integrações**, o arquivo some e as rotas respondem 401. Um fixo do mês tem sempre o id `v:<fixo>:<AAAA-MM>`, lançado ou não; uma fatura, `f:<conta>|<vencimento>`. O arquivo diz `paga_com_data: true`: o `/pagar` aceita a `data` (de hoje até 60 dias atrás). A lista das contas diz o que o `/nova` aceita em `repete` e em `no_mes` (1.202.0: `ultimo_dia` e `ultimo_dia_util`, que viram o fixo do dia 31, sem ou com o `fds` «sex»): o CronologIA só oferece o que está nela. Um aporte pago por ali soma no investimento e o Desfazer tira: o lançamento guarda em qual entrou (`investimento`) e quanto somou (`aplicado`), e a conta é uma só, o `integracao.somar_aporte` e o `somarAporte` do app.js (1.199.0).
- **GerencIA → OdisseIA** (1.203.0): o `integracao.json` diz `assinaturas: "/api/integracao/assinaturas"` e a rota responde `{versao, assinaturas: [nome]}` (`ferramentas.nomes_assinaturas`): **só os nomes** dos fixos que são assinatura e valem neste mês, nunca valor (nem o escrito no nome), data, conta, cartão ou quem paga. O OdisseIA casa cada nome com um streaming.
- **CorrerIA → GerencIA**: com **Mais › Configurações › Integrações › CorrerIA** ligado, este app grava `share/gerencia/correria.json` (`app`, `nome`, `assunto`, `url`, `ip_url`, `chave`, `ferramentas`, `recursos` (1.167.0, `server.recursos`: o que está ligado; a lista das ferramentas segue as chaves, `ferramentas.lista(rec)`) e, com a IA ligada, `rota` e `anexos`; chave própria em `/data/correria.key`). O contrato é o mesmo para todos os apps da família (ver o CONTRATO.md do CorrerIA). **Ferramentas** (sem a IA daqui; o CorrerIA as usa no WhatsApp e como servidor MCP do Claude e do Gemini): `GET /api/integracao/ferramentas` → `{instrucoes, ferramentas: [{nome, titulo, descricao, entrada (JSON Schema), grava, apaga}]}` e `POST` `{nome, argumentos, pessoa, cliente}` → `{texto}` (400 `{erro}` dizendo o que vale; 404 ferramenta desconhecida), com as regras em `ferramentas.py` (as mesmas da tela: parcelas, cartão pela fatura, fixo do mês `v:<fixo>:<AAAA-MM>`, fatura `f:<conta>|<vencimento>`); uma gravação sobe a `rev` e a tela vê pelo `/api/rev` (`correria_uso`: o último uso). **Conversa** (só com a IA ligada; hoje só para fotos e PDFs, e como reserva): `POST /api/integracao/conversa` (`{texto, historico, pessoa, canal: whatsapp|correria, anexo?: {tipo, nome, b64}}` → `{resposta}`, sem ações, pelo `chat.instrucoes_whatsapp`; com anexo, `conversa_anexo` lê como o Ler com IA e o que achar vira um pendente `origem: whatsapp` na lista das faturas por e-mail, `/data/emails.json`, para conferir na Agora).
- **Central do CorrerIA** (1.169.0; o contrato «Central do CorrerIA (v1)» do CONTRATO.md do CorrerIA): com o CorrerIA ligado aqui, o `share/correria/central.json` põe o Claude e o Gemini de lá nas caixas de conversar e de fotos (`correria.claude`, `correria.gemini`; na de pesquisar, 1.173.0, só com o `gerar.pesquisar` do central.json: o `ia_pesquisar` põe a IA no pedido e manda `"pesquisar": true`, sem anexos) e o app pede por `POST <url><gerar.rota>` (o `ip_url` só quando o `url` não atende) com a chave do `correria.json` daqui e `X-App: gerencia`; tudo no `central_ia.py` (`opcoes`, `gerar`, `anexos`), chamado só pelo `ia_chamar` do server.py, o caminho único de toda chamada à IA (`_anexos_media` para o Home Assistant). A escolhida que saiu nunca vira outra (`ia_status` diz, `ErroCentral` na chamada).
- **InventarIA → GerencIA**: o InventarIA grava `share/inventario/integracao.json` e este app lê `/api/integracao/itens` e `/comodos` (`bens.py`, cache de 10 min; sem resposta, a última leitura, de `/data/bens_lidos.json`, com o `aviso`). Só lê; nada muda lá. Patrimônio = investimentos meus + bens (os de terceiros ficam fora).
- **GerencIA → InventarIA** (Valor de hoje): o `share/gerencia/integracao.json` leva a `depreciacao` (`bens.taxas`: `{categoria: % ao ano}`, as de Configurações › Opções › Valor dos bens por ano; sem Bens da casa, não vai), regravado quando a taxa muda (`publicar_integracao`). Com a opção ligada lá, o InventarIA mostra o valor de hoje com a mesma conta do `bens.valor_hoje`.
- **Home Assistant**: IA pela ação `ai_task.generate_data` para a leitura, as dicas e o chat (anexos em `/media/gerencia/ia-temp`, apagados depois; no chat a IA devolve `{resposta, lancamentos, pagar, investimentos}` e a tela confirma cada ação com as funções da leitura por IA e do Pagar), fala para texto (`voz.py`, que também tem a `ConexaoWS` usada pelo `emails.py`), faturas por e-mail (`emails.py`: assina `imap_content` pelo WebSocket, pega o PDF com `imap.fetch_part?return_response` e lista as contas com `config_entries/get` do domínio `imap`; o **Procurar faturas agora** (`email_procurar`) abre os 30 mais novos com `imap.fetch?return_response`: o "uid" da integração é o número da mensagem na pasta (1 é o mais antigo), então `_ultimo_email` acha o último dobrando e dividindo ao meio, e cada um com PDF vai para o `email_chegou(..., avisar=False)`; com a IA simulada (testes), `/api/emails/simular` faz um e-mail chegar), aviso das dicas nos celulares das pessoas escolhidas (`avisos.py`: `notify.mobile_app_*`, achados pelos rastreadores de cada `person.*` e o aparelho no registro, como no ResolvIA), sensores opcionais, índices do Banco Central (CDI, Selic, IPCA, TR) a cada 12 h e o aviso das oportunidades de investimento no horário escolhido (`rotina_oport`; o toque abre `/app/<app>/oportunidades`, que o painel passa à tela por `home-assistant/properties`).

## Como o dono gosta (interface)

- Tudo em português do Brasil, sem palavras em inglês na tela.
- **Menos é mais**: textos curtos, sem explicar o óbvio, sem avisos repetidos.
- Botões lado a lado com o mesmo tamanho e alinhados; números nunca cortados nem por cima uns dos outros (`ajustarTextos` diminui a fonte quando não cabe).
- **Mais** é um menu, não uma tela de ajustes (como no InventarIA): cada função tem a sua linha e a sua tela (`MAIS_TELAS`: Bancos, Fixos, Categorias, Índices e oportunidades, Benefícios, Gráficos e Relatório, este com abas) e **Configurações** (abas Integrações, Dados, Aparência, Opções) vem por último, seguida só do **Sobre** (o mesmo dos outros apps). Nada de misturar uma função do app com as configurações. A tela aberta fica em `S.ui.maisTela` (`''` é o menu) e ocupa uma entrada no histórico (`marcarTela`): o Voltar do celular, o **‹ Mais** no alto e arrastar para a direita voltam ao menu.
- O que depende da IA respeita o interruptor **Usar IA** (desligado: some, inclusive as dicas). O que depende de uma integração só aparece com ela ligada.
- Uma janela aberta de dentro de outra (Fatura, print ou foto a partir da Nova despesa; uma confirmação como Apagar lançamento; o Editar do chat) volta para ela no Voltar do celular, no X e no Cancelar (`abrirFolha(..., sobre)`).
- Interruptores de análise (Descontar IR, Ocultar bens) começam desligados toda vez; filtros e abas ficam guardados.
- Em http (sem https) não há câmera nem microfone: explicar e oferecer escolher a foto.
- Celular primeiro (390 px); com 1000 px ou mais, barra lateral. Tema claro e escuro.
- Relatórios (a página e o PDF) com o cabeçalho dos apps, o mesmo do ResolvIA: um cartão com a faixa na cor do app, o ícone, Gerenc**IA** (o IA na cor) · finanças, o título, a contagem e quando (a hora só ali); no fim, a marca da CorrerIA Code como no **Sobre**, a mesma do ResolvIA e do InventarIA (o raio no quadrado inclinado na cor do app, Correr**IA** Code e DESENVOLVIMENTO DE SOFTWARES; no PDF, no pé de cada folha, com a página). Nada repetido (sem o nome da casa). No app do Home Assistant no Android a página não imprime: o PDF é feito pelo servidor e baixado.
- **Inativos no fim, recolhidos**: o que está inativo, cancelado, encerrado, arquivado ou ignorado de propósito (por uma opção, como Nunca considerar) fica numa seção no fim da lista, recolhida por padrão, com o nome e a contagem (ex.: **Arquivados (3)**); abre num toque. Vale para todos os apps da família. Aqui: `recolhido(id, titulo, n, corpo)` no app.js (aberto só até sair do app, em `ABERTOS`).
- **Caixas de seleção no visual do app**: nenhuma janela nativa do celular. Toda caixa de seleção abre pelo selectsheet.js; sugestões de texto (no lugar do `<datalist>`) e horários (sem AM/PM) também no visual do app; a caixa fechada igual aos outros campos (altura, cantos, seta), no claro e no escuro. Aqui: `data-sug="<id do datalist>"` no campo (a lista `.sug-box` embaixo dele), nunca `list=`.
- Dados de exemplo e de testes sempre inventados (Ana, Beto, bancos e valores fictícios): nunca nomes, bancos, investimentos ou valores reais do dono.

**Padrão da família**: as regras de todos os apps estão no `PADROES.md` (igual nos 8 repositórios; leia antes de mexer). Como cada uma é feita aqui:
- Ícones: `tituloLinha(ícone, título)` e `ICONE_LINHA` (o `linhaChave` já põe), `recolhido(..., ícone)`, `ICONE_TELA` (o título das telas), `icone` na janela ou `ICONE_FOLHA` (pelas palavras do título), `ICONE_CAIXA` (o `window.__selectSheet.icon`) e `subOpcoes(corpo)` (o quadro das sub-opções); o `tests/test_tela_icones.py` confere as telas e as janelas. Os cartões já têm a borda: aqui não há linha no fim das seções.
- Contrair e expandir: `aplicarDobras` (a cada `render`, em todo `.card > .mais-head` e `.card > .rot`) e `alternarDobra`; a chave é o id do cartão, o `data-card` ou o título, em `gerencia.fechadas` no localStorage. Os campos sem ícone ganham um pelas palavras do título (`ICONE_CAMPO`, `iconesCampos`).
- Janelas de adicionar e editar: o nome abre a lista e nunca fecha (`NOME_CAMPO`); a chave solta vai no campo **Opções**, o último (`campoOpcoes`); o campo de várias partes diz, fechado, o que elas formam (`DIZ_CAMPO`). Escolha de tempo termina no **Outro** (`btOutro`, `numOutro`, `outroForm`; a faixa em `OUTRO_ATE`) (1.192.0)
- Integrações: o **Falar** é o `cardFalar` (1.82.0: um cartão só dele, depois do IA, com os textos dos outros apps: Pronto para ouvir · Transcreve com…, a Fala para texto com Automático, Verificar de novo e Como configurar), o Uso da IA termina com o `provedoresIA` (uma linha por IA em uso, com o site do consumo) e `site(href, texto)` faz o nome de um site abrir o site (o Tesouro Direto nas Oportunidades); `ia_ent(d, uso)` no server.py (`ajustes.ia_entidade` conversar, `ia_fotos` e `ia_pesquisa`): um texto vai pela de conversar, um anexo pela de fotos, a busca das promoções (`promo_busca`) pela de pesquisar. Aqui, depois do Uso da IA, vêm as Faturas por e-mail e as Senhas dos PDFs (só com a IA ligada).
- **Aparência**: o tema vale no aparelho (começa em Sistema; aqui, `localStorage` `gerencia.tema`, e o `ajustes.tema` de antes vale até escolher); o fundo e os cartões são os do tema do Home Assistant (`hatema.js`, igual em todos os apps: publica `--ha-bg-light`, `--ha-card-light`, `--ha-bg-dark` e `--ha-card-dark`, as do modo de agora lidas do Home Assistant e as do outro, do tema padrão dele; os cinzas, como linhas e campos, saem do cartão misturado com o texto, `color-mix`, nunca uma cor fixa puxada para a cor do app); a cor do app vale para a casa toda; uma paleta só, de 12 cores (Vermelho, Coral, Laranja, Ouro, Verde, Menta, Turquesa, Azul, Índigo, Lilás, Rosa, Grafite; `CORES_APP` no app.js e no calc.py); a Cor do dia é a mesma em todos os apps (as 11 sem o Grafite, pelo número do dia).

**Teclado no celular** (1.82.4): no fim do `app.js`, o `tecladoCalmo` (o mesmo código do `teclado.js` dos outros apps): com o foco num campo de texto, ou quando o teclado muda a altura da tela, as páginas em volta do app (a do Home Assistant) voltam para o começo; a página do próprio app não é tocada.

## Regras deste app

O que o dono pediu e ainda vale só aqui (entre parênteses, a versão de origem; o detalhe no `HISTORICO.md`):

- A categoria **Salário** (`c-salario`) é fixa: não se renomeia nem se apaga (volta no `normalizar`; a ferramenta `editar_categoria` também recusa); o desconto na fonte só vale nela, logo abaixo da Categoria (1.157.0, 1.158.1)
- Tudo o que a tela faz precisa de ferramenta para o CorrerIA; ficam só na tela de propósito: senhas dos PDFs, chaves, restaurar, importar, **Começar do zero** e apagar banco (1.104.0, 1.105.0, 1.96.0)
- A ferramenta `agora` não conta como uso (o CorrerIA a lê a cada minuto) (1.106.0)
- Com a **Conta de luz** ligada, o valor do fixo da luz é travado em todo mês não pago, na tela (`luzTravada`) e no `editar_lancamento` (`_trava_luz`), e mostra a projeção pelo consumo (1.143.1, 1.144.1, 1.101.0)
- O preço do kWh se escreve só na **Conta de luz** daqui; o CorrerIA lê do `correria.json` (1.102.1)
- **Salário por hora** (config em Integrações, não em Opções): ligado, o valor do fixo do salário vem das horas (mês recebido) e da previsão, travado como o da luz; `horas.py` e o app.js fazem a mesma conta (1.150.0, 1.151.0, 1.157.0); os dias úteis sem horas (`dias_sem_horas`/`diasSemHoras`) vão para os Avisos do Agora, e o **Não trabalhei** guarda a folga em `hora_folgas`, sem mudar a previsão nem o salário (1.192.0)
- O dia de um fixo sempre sai de `calc.data_fixo`/`dataFixo` (fim de semana ou feriado: mesmo dia, dia útil seguinte ou anterior, o `fds`), nunca do dia cru; mudar a regra realinha os meses não pagos (1.152.0, 1.165.0)
- O fixo de tantos em tantos meses guarda `freq: "meses"` e `cada` (2 a 120); de quanto em quanto tempo ele cai se pergunta ao `meses_fixo`/`mesesFixo`, nunca ao `freq` (1.192.0)
- Feriados e bancos da BrasilAPI (`brasilapi.py`, cache em `/data`); sem internet, a conta do `calc.py`/`app.js` e a lista `COMUNS`/`BANCOS_BR`: o app nunca depende da rede para isso (1.165.0)
- Caixa, previsão e fim do mês usam a competência configurada (`mes_fecha`, `fim_comp`/`fimComp`), igual no calc.py e no app.js (1.150.0)
- O **Limite por mês** é da categoria de gasto (`limite`) e conta como o Gastos por categoria: o mês do caixa, pela data da compra (`limites_do_mes`/`limitesDoMes`); o aviso do Agora só informa (1.201.0)
- **O que vence, no celular** (`vencimentos.py`, `vence_vez`): uma mensagem por dia de cada assunto; a conta avisa uma vez antes de vencer e outra quando atrasa, e o que já foi fica em `/data/vence_aviso.json` (1.201.0)
- Casa nova começa no básico: `casa_nova()` com integração, bens e dicas desligados; casa com arquivo antigo fica com os padrões ligados (1.109.0)
- **Começar do zero** apaga tudo menos as configurações: também as metas, a conversa e as faturas do e-mail com os PDFs (`zerar_extras`; os `vistos` ficam); grava por cima mesmo com o `gerencia.json` que não abre (1.107.0, 1.153.15)
- **Benefícios** são dois cartões: **Benefícios Gerais** (sem os de conta com cartão) e **Benefícios de Cartões**, cada um com Novo benefício e Procurar de todos; o achado vai para **Para conferir** (1.161.0)
- Oportunidade de gasto com a lista `cartoes` vazia é o Nenhum: conta todo gasto da conta (débito e crédito); o crédito soma as compras, não o pagamento da fatura (1.137.0)
- **Caixa › Selecionar**: fora os `d:`, as despesas com `vinculo`, os ajustes e os aportes; uma seleção é de um tipo só; a marca fica à esquerda; apagar um fixo do mês só o pula (1.86.0, 1.124.0)
- Nova despesa sem categoria usa a mais usada nas últimas 12 com a mesma descrição; Outros e ajustes não ensinam (1.98.0)
- **Agora**: o alto fixo (o placar e, ao lado no computador, o Procurar com o Abrir tudo à direita e o Resumo, que fecha); embaixo, os cartões na **Ordem dos cartões** do fim do Agora (`agora_ordem`, `agora_ocultos`; o `AGORA_CARTOES` dos dois lados): Horas, Fim do mês, Caixa do mês, Dicas e Avisos, em linhas de dois no computador, os Avisos na largura toda em duas colunas; o Fim do mês é verde se sobra e vermelho se falta; o Caixa do mês em números grandes, como um extrato (1.156.0, 1.148.0, 1.149.0, 1.177.0)
- **O número em vermelho do Agora** (no menu do lado e na barra de baixo) é «tudo que eu preciso tomar alguma ação»: sai da mesma lista dos Avisos (`avisosAgora`), e cada aviso novo diz quanto soma (`n`; 0 no que só avisa). O que não tem o que resolver no app (promoção, milhas, benefício para usar) conta até a pessoa abrir os Benefícios (`avisos_vistos`, no servidor). O Caixa fica sem número (1.157.0, 1.192.0)
- **Gráficos** e **Relatório** ficam na barra lateral e no Mais (a linha do Mais some a partir de 1000 px); o Relatório é uma tela com abas (patrimônio, oportunidades e benefícios) e o PDF vem do servidor (1.145.0, 1.159.0, 1.120.0); é sempre da casa toda, sem o De quem (1.192.0)
- **Gráficos › Ordem dos cartões** no fim da própria aba, nunca em Configurações (a janela do ResolvIA: a alça, a chave Mostrar e o Voltar à ordem de sempre); a ordem e os escondidos nos ajustes `graficos_ordem` (vazia: a de sempre) e `graficos_ocultos`, a conta em `calc.ordem_graficos` e no `ordemGraficos`; um cartão novo entra no `GRAF_CARTOES` dos dois lados (1.172.0). No fim de cada aba do **Relatório**, a mesma janela, com os cartões da aba: uma lista só para as três (`relatorio_ordem`, `relatorio_ocultos`), o `REL_CARTOES` dos dois lados, e a página e o PDF na mesma ordem (1.199.0)
- Ações da brapi só no investimento tipo `acoes` (`ticker`, `qtd`); a chave fica só em `/data/brapi.json` (600), fora do `gerencia.json`, das exportações e da tela; o mesmo para `energia.json` e `beneficios_achados.json` (1.99.0, 1.101.0, 1.161.0)
- **O código do boleto** (`codigo`) fica só no lançamento, nunca no fixo, e nunca vai para uma IA: as ferramentas do CorrerIA dizem só que ele está guardado e o que não bate; pôr e tirar é na tela (1.204.0)
- **As compras pelo aviso do banco** ficam num item só do `emails.json` (`origem: "celular"`), na mesma conferência das faturas. O texto do aviso nunca se guarda nem vai para uma IA; `vistas` diz quantas a pessoa viu, para a que entrou com a janela aberta não se perder (1.205.0)
- **O Abate no imposto** é o `ir` (`quem`, `doc`, `volta`) do lançamento ou do fixo; num mês do fixo, `ir: null` é não abater. O CPF ou CNPJ (`doc`) só aparece na tela e no Relatório: nenhuma ferramenta do CorrerIA o mostra nem recebe (1.206.0)
- Lançar com `moeda` USD, EUR ou GBP converte pela PTAX do Banco Central e escreve a conversão na obs; sem a cotação, pede o valor em reais (1.100.0)
- **Promoções**: vale também a de parceiro (com a página e o trecho com R$ onde foi vista) e o plano de vários meses com desconto escrito; o preço se confere pelo R$ na página, não pela frase copiada (1.136.0, 1.163.1, 1.164.1)

## Conversa com o dono

Respostas curtas, em português. Ao terminar uma mudança: o que mudou, a versão e se está publicado. Ele usa o app do Home Assistant no Android: pense no Voltar do celular, no teclado e na câmera.
