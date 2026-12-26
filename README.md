# GerencIA para Home Assistant

![GerencIA](gerencia/logo.png)

Um App do Home Assistant para cuidar do **seu dinheiro**: o **caixa do dia a dia** (recebimentos, despesas, fixos, parcelas e faturas de cartão), os **investimentos** com rendimento no padrão de mercado e quanto eles vão render, os **bens da casa** e a **IA**, que lê faturas em PDF, prints e mensagens do WhatsApp e conversa sobre as suas contas.

<p align="center">
  <img src="docs/inicio.png" width="24%" alt="Agora com o placar do patrimônio">
  <img src="docs/caixa.png" width="24%" alt="Fluxo de caixa mensal">
  <img src="docs/invest.png" width="24%" alt="Evolução projetada dos investimentos">
  <img src="docs/chat.png" width="24%" alt="Conversar com a IA">
</p>

## Instalação

Precisa do Home Assistant 2025.8 ou mais novo.

1. No Home Assistant: **Configurações → Aplicativos → Loja de aplicativos**.
2. No menu **⋮ → Repositórios**, adicione:
   ```
   https://github.com/diegozapella63/gerencia-ha
   ```
3. Procure **GerencIA** na loja, toque em **Instalar** e depois em **Iniciar**.
4. Ative **Mostrar na barra lateral**.

Ou adicione o repositório direto pelo botão:

[![Adicionar o repositório ao Home Assistant](https://my.home-assistant.io/badges/supervisor_add_addon_repository.svg)](https://my.home-assistant.io/redirect/supervisor_add_addon_repository/?repository_url=https%3A%2F%2Fgithub.com%2Fdiegozapella63%2Fgerencia-ha)

O Home Assistant baixa o app já montado. As atualizações aparecem sozinhas, com o botão **Atualizar**.

## O que tem

- **Agora** com um placar de plaquinhas que viram, como num painel de cotações, na cor do app: o seu patrimônio (investimentos e bens) e quanto rende por mês, com o caixa do mês, o gasto previsto no mês, as dicas e os avisos logo abaixo. No menu, um número em vermelho diz quanto espera uma ação sua.
- **Caixa do mês**: quanto entrou, quanto saiu, o que falta pagar e o saldo previsto para o fim do mês.
- **Recebimentos e despesas** com categoria, conta e cartão de cada pessoa, e o **Selecionar** para mudar ou apagar vários de uma vez. A categoria vem sozinha, pelo que a casa costuma lançar. O **Agrupar por** junta por data, categoria, conta ou situação.
- **Fixos** todo mês, todo ano ou de tantos em tantos meses, com valor padrão: o salário pode vir maior ou menor num mês sem mudar o padrão.
- **Salário bruto** com impostos na fonte e descontos (como o plano de saúde), preenchido pelo **Ler recibo** com IA.
- **Cartão de crédito**: compras, parcelas e fixos entram no mês em que a fatura vence, também nos gráficos dos próximos meses.
- **Bancos com contas por pessoa**: "Banco Lua: Ana com cartão (fecha dia 3, vence dia 10) e Beto com cartão (fecha dia 28, vence dia 5)". No cartão global, a cotação do dia do dólar, do euro ou da libra, pelo Banco Central.
- **Fluxo de caixa** mês a mês, com entradas, saídas, o que sobrou, saldo e previsão do dia a dia.
- **Categorias** de gastos e de recebimentos, com um **limite por mês** nas que você quiser: o Agora avisa quando os gastos chegam a 90%.
- **Investimentos** com rendimento no padrão de mercado (% do CDI, CDI +, prefixado, IPCA +, Selic +, poupança) e índices do Banco Central.
- **Cotações da B3**: com o código na bolsa e a quantidade, o valor das ações e dos fundos imobiliários se atualiza sozinho.
- **Aplicar mais** e **Transferir** entre investimentos, e **Atualizar saldos** de vários de uma vez, por uma lista ou um print.
- **Meu ou de terceiros**: de quem é cada dinheiro, com o total por pessoa.
- **Código do boleto e do Pix** guardado na conta, pronto para copiar, com o valor e o vencimento conferidos.
- **Gastos que abatem no imposto**: marque a despesa de Saúde ou de Educação, e o Relatório soma por pessoa, com o limite da educação e o que falta do CPF ou CNPJ.
- **Contas do ano**: quanto guardar por mês para o IPVA, o IPTU e o seguro, com o que já está guardado e o que o 13º cobre.
- **Evolução projetada** de 1 a 50 anos, com desconto de IR e valor em dinheiro de hoje. O aporte por mês vem das contas a pagar do tipo **Aporte**, o compromisso de aplicar todo mês.
- **Bens da casa**: com o [InventarIA](https://github.com/diegozapella63/inventario-ha) e o **Somar os bens** ligado, os itens entram no patrimônio, perdendo valor por categoria. Um item vendido lá pode virar um recebimento aqui. Um carro ou um imóvel, seu ou de terceiros, entra como investimento do tipo **Bens**.
- **Leitura por IA**: fatura em PDF, print, foto de papel (também pela câmera, no **Digitalizar com IA**) ou texto do WhatsApp viram lançamentos, e print do banco vira investimento. Você confere tudo antes de lançar. Lê a IA do Home Assistant (Claude, OpenAI, Gemini ou Ollama) ou o Claude e o Gemini pelo CorrerIA.
- **Extrato do banco**: o arquivo OFX ou CSV que o banco deixa baixar vira lançamentos, sem IA. O que já está no app fica de fora, e a conta que estava a pagar recebe a baixa.
- **Falar**: o microfone no alto de cada tela. Fale os gastos e recebimentos; o Home Assistant transcreve e a IA separa os lançamentos para você conferir.
- **Conversar com a IA**: o balão ao lado do microfone. Pergunte sobre o que está na tela ou sobre o seu dinheiro, ou peça para lançar, pagar uma conta ou atualizar um saldo: a IA mostra e você confirma. A **Memória da IA** é uma só, da casa, compartilhada por todos os apps da família.
- **Usar IA**: uma chave liga e desliga tudo o que usa IA; o **Uso da IA** mostra quantas vezes o app usou a IA, dia a dia, e, com o Claude e o Gemini pelo CorrerIA, o custo.
- **Dicas de economia**: quando uma assinatura tem plano anual mais barato, com o preço conferido na página oficial do serviço.
- **Oportunidades de investimento**: as taxas do Tesouro Direto e as ofertas dos bancos que você cadastrou (a IA lê a página de ofertas de cada um), comparadas com o que você já tem, com aviso no celular no horário escolhido, e as **assinaturas em promoção** (vídeo, música e jogos) que funcionam nos aparelhos da casa.
- **Benefícios** dos cartões e planos (salas VIP, créditos, vantagens): quanto ainda resta no período. A IA lê o regulamento, um print ou a página oficial e cadastra. As **milhas** de cada pessoa: o saldo de hoje, o que vence, o próximo nível e o que já dá para trocar.
- **Faturas por e-mail**: com a integração IMAP do Home Assistant, as faturas, recibos e assinaturas em PDF que chegam por e-mail aparecem na Agora para conferir. Cada remetente pode virar **Nunca considerar**, **É um fixo** ou **Novo fixo**.
- **Compras do cartão pelo aviso do banco**: no Android, a compra aprovada aparece no Agora com a loja e o valor, para conferir. Sem IA.
- **Conta de luz pelo consumo**: o fixo da luz acompanha o medidor de energia do Home Assistant, com o valor até hoje e a projeção do mês.
- **Avisos no celular** (cada um com a sua chave): as contas que vencem e as atrasadas, os investimentos que vencem, uma dica de economia nova, uma fatura do e-mail pronta para conferir, as oportunidades de investimento, as assinaturas em promoção, os benefícios novos dos cartões, as horas do dia que ainda não foram lançadas e o preço da luz que mudou.
- **PDF com senha**: as senhas das faturas ficam guardadas aqui e abrem as próximas sozinhas.
- **CorrerIA**: com o [CorrerIA](https://github.com/diegozapella63/CorrerIA-ha), as finanças no WhatsApp e em qualquer IA com MCP (perguntar, lançar, pagar, atualizar saldos, conferir as faturas do e-mail, os benefícios e as oportunidades; os **indicadores**, com as contas dos próximos 14 dias e as assinaturas do mês, e os números de cada gráfico, para pedir uma análise) e nas **Rondas** das finanças, do mês e do patrimônio. As contas de hoje aparecem nos **Gráficos** do CorrerIA, e o saldo do mês num quadro de lá.
- **Imagens** nos investimentos (comprovante, print do banco).
- **Sensores** no Home Assistant, se quiser: patrimônio, seu dinheiro, de terceiros, rendimento, saldo em caixa, entradas e saídas do mês, bens, uso da IA, a próxima conta, a conta vencida e a fatura de cada cartão (com o uso do limite).
- **Integrações com outros apps**: com o [CronologIA](https://github.com/diegozapella63/cronologia-ha) instalado, as contas a pagar e as faturas aparecem na agenda, com o **Paguei** que dá baixa aqui e soma o aporte no investimento; o InventarIA usa a mesma ligação para o valor de hoje dos bens e para lançar aqui uma venda. Liga em **Mais › Configurações › Integrações**.
- **Mais**, um menu: Bancos, Fixos, Categorias, Índices e oportunidades (com as dicas de economia), Benefícios, Gráficos (com o sinal de cada um: renda comprometida, o que mais subiu, quanto sobrou, horas, cartões, saldo em caixa e patrimônio), Relatório (Patrimônio, Financeiro e Benefícios e oportunidades, cada um com **Baixar PDF** e a sua **Ordem dos cartões**), Configurações e Sobre (com as **Novidades da versão**), na mesma ordem dos outros apps da família.
- **Tema claro e escuro** (escolhido em cada aparelho) e **Cor do dia**: a cor do app muda todo dia, ou fica a que você escolher entre as 12 cores da família.
- **No computador**, uma barra lateral com as seções, os bancos e as pessoas, as telas em duas colunas e as janelas no meio da tela, como nos outros apps.
- **Dados**: exportação em CSV, JSON e ZIP, backup em `share/gerencia` (também sozinho, um por semana), importar, versões anteriores e começar do zero.

Mais detalhes em [gerencia/DOCS.md](gerencia/DOCS.md).

## Seus dados

Seus lançamentos e investimentos ficam no seu Home Assistant, em um arquivo aberto (JSON), e entram nos backups do Home Assistant. Com a IA ligada, o que você manda ler ou pergunta vai para a IA que você escolheu. Este repositório tem apenas o código do app.

## Estrutura

```
repository.yaml               repositório de apps
gerencia/                     o app (config, Dockerfile, ícone, documentação)
gerencia/app/server.py        servidor (só biblioteca padrão do Python)
gerencia/app/calc.py          cálculos de rendimento e de caixa
gerencia/app/assinaturas.py   dicas de economia conferidas na origem
gerencia/app/integracao.py    contas a pagar para o CronologIA
gerencia/app/bens.py          bens do InventarIA
gerencia/app/voz.py           Falar (fala para texto do Home Assistant)
gerencia/app/chat.py          Conversar com a IA (o que a IA vê, as ações e a conversa guardada)
gerencia/app/oportunidades.py oportunidades de investimento (Tesouro Direto e as ofertas dos bancos)
gerencia/app/beneficios.py    benefícios lidos pela IA
gerencia/app/emails.py        faturas por e-mail (o evento imap_content do Home Assistant)
gerencia/app/extrato.py       lê o extrato do banco (OFX e CSV), sem IA
gerencia/app/boleto.py        lê e confere o código do boleto e do Pix
gerencia/app/imposto.py       os gastos que abatem no Imposto de renda, por pessoa
gerencia/app/contasano.py     quanto guardar por mês para as contas do ano
gerencia/app/pdfsenha.py      abre PDF com senha (só biblioteca padrão)
gerencia/app/pdf.py           o PDF dos relatórios (patrimônio, oportunidades e benefícios)
gerencia/app/avisos.py        avisos no celular das pessoas da casa
gerencia/app/internet.py      abre uma página da internet (nada da rede da casa)
gerencia/app/ferramentas.py   as ferramentas do CorrerIA
gerencia/app/central_ia.py    o Claude e o Gemini pelo CorrerIA (igual nos apps em Python)
gerencia/app/www/             interface (HTML, CSS e JavaScript, sem etapa de build)
tools/montar_previa.py        gera preview/gerencia-previa.html (o app num arquivo só, com dados de exemplo)
tools/capturas_docs.py        refaz as imagens de docs/ a partir da prévia
tools/versao.py               sobe a versão nos três lugares de uma vez
tools/cobertura.py            roda os testes e mostra a cobertura do servidor e da tela
tests/                        testes unitários, do servidor e visuais
docs/                         imagens deste README
```

## Desenvolvimento

```bash
cd gerencia/app
GERENCIA_DEV=1 GERENCIA_DATA=./.data GERENCIA_SHARE=./.share GERENCIA_MEDIA=./.media \
  python3 server.py                                  # abre em http://127.0.0.1:8099
```

Fora do Home Assistant, `GERENCIA_IA_MOCK=1` simula a IA, `GERENCIA_FONTES_MOCK=<pasta>` usa páginas de preço salvas (`<serviço>.html`) e `GERENCIA_DOLAR=5.04` fixa o dólar.

Testes: `tests/run.sh` (servidor e tela) e `tests/e2e/run.sh` (visuais) (ver [tests/README.md](tests/README.md)). Como trabalhar no projeto (checklist de cada mudança, versão, testes e como os apps conversam): [AGENTS.md](AGENTS.md).

## Créditos

Fontes [Barlow](https://fonts.google.com/specimen/Barlow) e [Barlow Condensed](https://fonts.google.com/specimen/Barlow+Condensed) (SIL Open Font License). Índices da [API de séries do Banco Central](https://dadosabertos.bcb.gov.br/).
