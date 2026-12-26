# Mudanças

## 1.207.0

- **Contas do ano** no **Caixa › Fluxo**: quanto guardar por mês para o IPVA, o IPTU, o seguro e o que mais não vence todo mês, com as próximas datas.
- Em **Escolher onde guardar**, diga em qual investimento o dinheiro fica: o cartão mostra o que já está guardado e quanto falta de cada conta. O 13º
  e o que mais entra uma vez por ano podem ajudar a pagar.
- **Guardar todo mês** abre o aporte já com o valor.
- O cartão aparece quando houver um fixo de **Todo ano** ou de tantos em tantos meses.

## 1.206.0

- **Abate no imposto**: a despesa de Saúde ou de Educação ganha essa chave, em **Opções**, no fim da janela. Diga de quem é o gasto, o CPF ou CNPJ de
  quem recebeu e, na saúde, o que o plano devolveu. Num fixo, vale para todos os meses.
- **Imposto de renda** no **Relatório › Financeiro** e no PDF: quanto cada pessoa pode abater, quanto falta para o limite da educação e o que está sem
  o CPF ou CNPJ. O cartão aparece quando houver um gasto marcado.
- A regra é a da Receita para os gastos de 2025, e o cartão traz a página dela. Quem escolhe o desconto simplificado não usa esses gastos.

## 1.205.0

- **Compras do cartão pelo aviso do banco**: passou o cartão, e a compra aparece no Agora com a loja, o valor e a categoria de sempre. Toque, confira
  e adicione. Ligue em **Mais › Configurações › Integrações › Compras do cartão** (vem desligado); os passos do celular estão lá.
- Funciona com o app Home Assistant no Android. Você escolhe no celular quais aplicativos de banco contam.
- Não usa IA, e o GerencIA não guarda o texto do aviso: só a loja, o valor, o dia e o banco.

## 1.204.0

- **Código do boleto ou do Pix** na despesa: cole o código, ou leia com a câmera no Android, e ele fica guardado na conta. Numa despesa nova, o
  valor e o vencimento do boleto já entram sozinhos.
- Nas contas a pagar do Caixa, um toque em **Copiar código** e é só colar no app do banco. O CronologIA também copia, a partir da versão 1.239.0.
- Se o valor ou o vencimento do código não é o da conta, a linha avisa: **Confira antes de pagar**.
- A IA não vê o código.

## 1.203.0

- **Os streamings da casa no OdisseIA**: ele já vem com os que vocês assinam marcados. Daqui vão só os nomes das assinaturas,
  nunca o valor, a data, o cartão ou quem paga. Pede o OdisseIA 0.88.0 ou mais novo.

## 1.202.6

- **Patrimônio** com o InventarIA fechado e nenhuma leitura guardada: a tela diz que os bens da casa ficaram de fora e se corrige sozinha quando ele volta. Antes, vinha o valor menor, sem aviso.
- **Conversa e CorrerIA**: os lançamentos de um mês trazem também a conta fixa que o fim de semana ou o feriado levou para ele, e o total bate com o dos gastos do mês. Antes, ela ficava de fora.
- **O que mais subiu**, nos Gráficos, a comparação com o mês passado, no Caixa, e os números do mês no CorrerIA: a mesma correção.

## 1.202.5

- **Selecionar**, no Caixa, e **Confirmar**, na Conversa: uma conta sem valor pede o valor antes de ficar paga, como no **Paguei**.

## 1.202.4

- **Paguei** na agenda do CronologIA e na Conversa: uma conta sem valor pede o valor antes, como na tela daqui. Antes, ela ficava
  paga com R$ 0,00 e saía das contas do mês.
- **Quanto cada tipo de bem perde por ano**, mudado pela Conversa: chega na hora ao InventarIA. Antes, demorava até 15 minutos.
  E os tipos que vocês criaram lá também valem.
- **CorrerIA**: os quadros recebem todas as contas e avisos de agora, e não só os 8 primeiros.

## 1.202.3

- **Patrimônio**: com o InventarIA fechado, os bens da casa não somem mais da conta. Valem os da última leitura, e o cartão
  **Bens no InventarIA** diz de que dia são. Antes, o patrimônio caía para só os investimentos, sem aviso, também para a IA.
- **Volta do InventarIA**: ao voltar para o app, os bens de agora entram sem recarregar a página.

## 1.202.2

- **Importar**: um .zip que cresce demais ao abrir não entra mais, e a tela diz o limite. Antes, um arquivo assim podia encher a
  memória ou o disco do Home Assistant.
- **IA pelo CorrerIA**: se a resposta se corta no meio, a tela diz que a IA não respondeu, e o app não pede de novo sozinho.

## 1.202.1

- **Erros na tela**: quando algo falha, a tela diz o que fazer, em português. Antes, podia aparecer o texto do programa, em inglês.
- **Disco cheio**: ao salvar sem espaço, o app diz que o disco do Home Assistant está cheio e que nada foi salvo.

## 1.202.0

- **Contas do CronologIA**: a conta de todo mês criada lá pode cair no último dia do mês ou no último dia útil. Com o CronologIA
  1.231.0 ou mais novo.
- **Aviso das horas do dia**: se o Home Assistant recusa o aviso, o app tenta de novo de 10 em 10 minutos. Antes, o aviso daquele
  dia se perdia.

## 1.201.0

- **Limite por mês nas categorias**: escreva na categoria quanto você quer gastar por mês. **Caixa › Categorias** mostra quanto
  já foi, e o **Agora** avisa quando os gastos chegam a 90%. A Conversa e o CorrerIA também sabem responder.
- **Contas que vencem, no celular**: uma mensagem por dia com as contas e as atrasadas. Ligue o **Avisar no celular** em **Mais ›
  Configurações › Opções › Fluxo de caixa**. Você escolhe o horário, quantos dias antes e quem recebe.
- **Investimentos que vencem, no celular**: uma mensagem 7 dias antes e outra no dia. A chave fica em **Opções › Investimentos**.
- **Criar backup sozinho**: espera quando há pouco espaço livre e avisa em Dados.
- **Ordem dos cartões**: ao arrastar um cartão até a borda, a janela rola sozinha.
- **Relatório**: com todos os cartões escondidos, o **Baixar PDF** fica desligado.
- **CorrerIA**: com **O mês fecha** noutro dia, os gastos por categoria contam o mesmo mês do Caixa.

## 1.200.0

- **Trazer o extrato**: em **Adicionar**, escolha o arquivo OFX ou CSV que o banco deixa baixar. Funciona com a IA desligada. O
  que já está aqui vem desmarcado, e a conta que estava a pagar fica paga, no dia e no valor do banco.
- **Pagar fatura**: coloque o total que está no banco. Se for diferente, a janela diz quanto falta ou sobra, mostra as compras
  que podem ser a causa e põe a diferença na fatura.

## 1.199.0

- **Caixa**: no mês de hoje, uma linha compara os gastos com os do mês passado até o mesmo dia. Por exemplo: **Até o dia 23:
  R$ 640 a menos que em novembro**. A Conversa também sabe responder.
- **Aporte pago no CronologIA**: o valor soma no investimento, como quando você toca em **Apliquei** aqui. O **Desfazer** tira.
- **Aporte que volta para A aplicar**: sai do investimento o que ele tinha somado. A janela mostra quanto fica, antes de salvar.
- **Ordem dos cartões no Relatório**: no fim de cada aba, mude a ordem dos cartões e esconda os que você não usa. O PDF sai
  igual à tela.
- **Novidades da versão**: em **Mais › Sobre**, o que mudou nesta versão e nas cinco de antes.
- **Criar backup sozinho**: vem ligado. Toda semana, um backup na pasta share. Para desligar, vá em **Mais › Configurações ›
  Dados**.
- **Janelas**: o aviso não cobre mais os botões, e a linha em cima do **Salvar** só aparece quando há mais para baixo. Com o
  teclado aberto num celular pequeno, a janela rola inteira.
- **Ler com IA**: uma compra com o mesmo valor de outra já paga é salva; antes, o app dizia que ela já tinha sido salva em outro
  aparelho.
- **Faturas por e-mail**: a fatura com senha que você acabou de lançar não volta mais para a lista de conferir.

## 1.198.0

- **Proteção**: o Home Assistant só deixa o app abrir as pastas dele, e nenhum outro programa roda dentro dele.
- **Toque**: no celular, ficou mais fácil acertar os botões e as linhas pequenas. A área do toque cresceu; o tamanho, não.
- **Letras**: o coral e o laranja no tema claro e o vermelho no tema escuro ficaram mais fáceis de ler.
- **Valores em dólar**: o US$ e o número ficam juntos, na mesma linha.

## 1.197.0

- **Falar pelo Gemini**: com o CorrerIA ligado (1.164.0 ou mais novo) e a chave do Gemini lá, a **Fala para texto** (Mais ›
  Configurações › Integrações › Falar) tem mais uma opção, o **Gemini (pelo CorrerIA)**. Serve também para quem não tem fala para
  texto no Home Assistant. O áudio vai para o Google; no nível grátis, o Google usa o áudio para melhorar os produtos dele.

## 1.196.0

- **Instalar e atualizar**: o app chega montado, e o seu Home Assistant só baixa. Atualizar fica mais rápido, e a
  versão nova só aparece quando já dá para instalar.

## 1.195.0

- **Vamos começar**: o cartão da casa nova, no Agora, ficou igual nos 8 apps, com os botões na largura toda.
- **Gráficos** sem nada lançado agora têm o **Adicionar**.
- **Tecla /**: no computador, leva o cursor ao **Procurar** da tela; numa tela sem ele, abre os **Investimentos**. A dica aparece no campo.

## 1.194.0

- **Menu do lado**: no computador, o botão ao lado do nome do app recolhe o menu, e a tela ganha a largura. Ficam os ícones, com o número vermelho no canto; passe o mouse para ver o nome da tela. O mesmo botão abre de novo, e o aparelho lembra.

## 1.193.4

- **Sobre**: os cartões **Por que CorrerIA?** e **Os apps** voltam a fechar pelo título, com a seta, e o **Fechar tudo** fica no alto.
- **Câmera**: quando ela não abre, o aviso é curto e traz o **Escolher foto**.

## 1.193.3

- **Aparência**: os cantos dos quadros, dos botões e dos campos e a chave de ligar têm a mesma medida nos 8 apps.

## 1.193.2

- **Conversa**: se a conexão cai enquanto a IA pensa, como ao bloquear o celular, a resposta aparece quando ela volta. Antes, a mensagem voltava para o campo, e mandar de novo a punha em dobro.
- **Barra do lado**, no computador: o nome comprido de um banco ou de uma pessoa aparece inteiro, em duas linhas.
- **Carteira**, em Investimentos: o total aparece uma vez só, no título. A soma sem os bens da casa aparece quando os bens estão na conta.

## 1.193.1

- **Falar**: quando o Home Assistant não responde, como ao reiniciar, o cartão diz isso e volta sozinho. Antes, dizia que a casa não tinha fala para texto e mostrava os passos para instalar.
- **Procurar**: acha as palavras em qualquer ordem. «bairro mercado» acha **Mercado do bairro**.
- **Botões de escolha**: a última, quando sobra sozinha numa linha, ocupa a linha toda. No celular estreito, a letra dos botões com ícone não fica mais miúda.

## 1.193.0

- **Dados**: **Importar**, **Versões anteriores**, **Ver backups** e **Começar do zero** aparecem só para quem administra o Home Assistant. Exportar e criar backup continuam para todos.

## 1.192.1

- **Se cair no fim de semana ou feriado**: no celular, os três botões mostram o nome inteiro em até duas linhas. O terceiro fica embaixo, na largura toda.
- **Conversa sem conexão**: ela diz o que houve e tem o **Tentar de novo**. As mensagens de antes aparecem sozinhas quando a conexão volta, e dá para escrever enquanto isso.

## 1.192.0

A revisão para a primeira versão. As contas foram conferidas uma a uma, e o desenho e os textos seguem os outros apps da família.

- **Número no Agora**: em vermelho, diz quantas coisas esperam uma ação sua. São as contas vencidas e as de hoje, os dias sem horas e os avisos por conferir.
- **Dias sem horas**: o Agora avisa o dia útil que ficou sem horas lançadas. Toque para **Lançar** ou marcar **Não trabalhei**, nas férias e nas folgas.
- **Outro** em toda escolha de tempo: toque nele e diga o número. No **Repetir** das contas, por exemplo, a cada 3 meses ou a cada 2 anos. Vale também na **Pausa** das horas, no **Renova** do benefício e nas buscas que o app faz sozinho.
- **Mais › Fixos**: o que vem de tantos em tantos meses fica em **De tempos em tempos**, com a próxima data.
- **O nome em primeiro**: ele abre toda janela de adicionar e de editar, e nunca fecha. A leitura com IA vem logo depois.
- **Relatório**: agora é sempre da casa toda, na tela e no PDF. O **De quem** continua nos **Gráficos** e nos **Investimentos**.
- **Opções** no **Conferir lançamentos**: a chave das próximas parcelas fica num campo que fecha, no fim da janela.
- **Transferir** e **Novo benefício**: o botão **Tudo** e o campo **Quantos** ocupam a largura toda.
- **Botões no celular estreito**: o **Tema** e **O mês fecha** mostram sempre o ícone. O que não cabe lado a lado fica um embaixo do outro, e a última escolha, quando sobra sozinha, ocupa a linha toda.
- **Lançar horas**: as horas com quartos, como 9,25, são gravadas certas. Antes, viravam 9,3.
- **Senha do PDF**: com o campo fechado, só aparecem pontinhos. Antes, a senha ficava à mostra ao lado do nome.
- **Avisos**: a conta que vence hoje tem a linha dela, e os investimentos que vencem no mesmo dia aparecem todos.
- **Cartão que fecha no fim do mês** (dia 29, 30 ou 31): cada parcela cai numa fatura. Antes, duas podiam cair na mesma, e um mês ficava sem nenhuma.
- **Parcelas**: os centavos saem certos. 3x de R$ 64,35 dá R$ 21,45 em cada uma. Na nota fiscal que vem do InventarIA, as parcelas também somam o total.
- **Vai sobrar**: o INSS e o imposto do salário não são mais descontados duas vezes.
- **Paguei**, **Recebi** e **Apliquei** antes do vencimento: o saldo de hoje muda na hora.
- **Estorno no cartão**: no **Novo recebimento**, com uma conta que tem cartão, escolha **Estorno na fatura**. O valor desconta da fatura.
- **Fecha dia** e **Vence dia** do cartão: a mudança vale só para as compras em aberto. O que já foi pago fica como estava.
- **Dados**: se o arquivo dos dados estragar, o app volta sozinho à última versão boa e avisa no **Agora**.
- **Dois aparelhos ao mesmo tempo**: o que cada um lançou ou mudou fica. O aporte, a transferência ou a fatura que os dois confirmam entra uma vez só.
- **Salvar de novo**: se a conexão cai bem na hora de salvar, tocar outra vez não lança em dobro.
- **Sem conexão**, ou com o app reiniciando: cada tela diz o que houve e tem o **Tentar de novo**. Quando a conexão volta, ela se completa sozinha.
- **Gráficos**: a letra tem o mesmo tamanho no celular, no computador e na TV. O número da escala aparece inteiro, como 150 mil.
- **PDF do Relatório**: mostra todos os cartões de crédito. O nome de uma parte não fica mais sozinho no fim da folha.
- **Caixa**: no celular, cada linha mostra o nome e os detalhes inteiros. Quando sai mais do que entra, o app diz **Faltou**.
- **Nomes compridos** de banco e de pessoa não cobrem mais os valores, nem na barra lateral.
- **Descontado de**: a despesa que sai do salário tem um campo só. Antes, eram duas perguntas parecidas.
- **Mais › Índices e oportunidades** é o novo nome da linha **Invest**, para não confundir com a aba.
- **Apagar banco**: as compras da fatura aberta, também as dos fixos, viram contas no vencimento dela. A pergunta diz quantos lançamentos ficam sem banco.
- **Editar fixo** de tantos em tantos meses: ao mudar a data para outro mês, o **Salvar todas as vezes** leva junto as próximas vezes.
- **Desfazer** o **Paguei** de uma compra do cartão: ela volta para a fatura em que estava.
- **Editar banco**: cada nível fecha pelo título, com o escolhido ao lado. A janela ficou com metade da altura.
- **Cor da categoria e do banco**: 12 cores com o nome, como a cor do app.
- **Tema claro**: as etiquetas, os ícones e os valores em cor ficaram mais fáceis de ler.
- **Filtros** e **Agrupar por**: no celular, começam fechados, com o escolhido ao lado, e a lista aparece logo.
- **Procurar**: a seta para baixo do teclado anda pelos resultados, e as setas para o lado, entre os botões da linha. O **Tab** pula a lista. A busca que não acha nada tem o **Limpar**.
- **Selecionar**: o desenho dos outros apps, com o círculo à esquerda e a barra embaixo.
- **IA** e **Falar**: sem resposta da IA ou do Home Assistant, a tela diz o que houve e o que fazer.
- **Uso da IA**: o número de hoje aparece uma vez só. Toque em outro dia do gráfico para ver o dele.
- **Ícones**: o **Relatório**, as **Categorias**, os **Filtros** e os **Sensores** têm o mesmo desenho dos outros apps.
- **Ler página**: só abre endereços da internet, e não os de dentro da casa.

## 1.191.0

- **Salário por hora › Avisar no celular**: lembra de lançar as horas do dia, no horário e nos dias escolhidos, se ainda faltam. Com Quem recebe e Testar no meu celular, como os outros avisos. O toque no aviso abre o Horas trabalhadas.

## 1.190.0

- Acabamento: os espaços de todas as telas vêm das medidas do padrão. Nada muda de lugar.

## 1.189.0

- **Uso da IA** (Configurações › Integrações): no computador, o cartão ocupa a largura toda. O histórico fica à esquerda, e os **Últimos pedidos** à direita, já abertos.

## 1.188.2

- **Nova oportunidade e Novo benefício**: num celular estreito, as opções do **Como** (Investindo, Gastando, Outro plano) ficam uma embaixo da outra, com a letra de sempre.

## 1.188.1

- **Gráficos**: no celular estreito, os gráficos de Entradas e saídas, Saldo e Evolução cabem dentro do cartão.

## 1.188.0

- **Cartões fechados**: todos com a mesma altura, a mesma dos outros apps, com o título no meio. O quadrado do ícone do título ficou do tamanho do dos outros apps. Antes, os que têm um valor embaixo do título ficavam mais altos.
- **Lançar horas**: com o **Início**, o **Fim** e a **Pausa**, as horas saem sozinhas. Exemplo: das 07:30 às 17:30 com 1 h de pausa dá 9 h. O horário fica guardado com as horas.
- **Relatório › Financeiro**: com o **Salário por hora** ligado, a chave **Apontamento de horas** põe as horas do mês passado e do mês de hoje, dia a dia, no relatório e no PDF. Ela começa desligada.
- **Botões de escolha no celular**: quando quatro ou mais opções não cabem numa linha, elas vão para duas colunas, com o ícone e a letra de sempre. Três opções que não cabem, como em **De quanto em quanto tempo**, ficam uma embaixo da outra. Antes, a letra diminuía e o ícone sumia.
- **Novo recebimento e Novo gasto**: saiu o botão **+ Categoria** da escolha da categoria. A categoria nova é criada em **Mais › Categorias**.
- **Editar banco**: o **Nível da conta**, o **Próximo nível** e o nível do **Cartão** aparecem em botões, um campo embaixo do outro, com **Nenhum** e **Outro**. No celular, os botões **Outro adicional** e **Outra pessoa** ocupam a largura toda.
- **Abas com ícone também no celular**: as abas **Conta**, **Cartões** e **Global** do banco e as de Mais.
- Saiu o **(opcional)** dos nomes dos campos.
- **Benefícios no computador**: os **Benefícios Gerais** e os **Benefícios de Cartões** ficam cada um numa linha, com os grupos em duas colunas.
- **Barra lateral**: os valores dos bancos e de terceiros com o **R$**.

## 1.187.0

- **Cor das pessoas**: cada pessoa aparece na cor que tem na CronologIA: no **Quem recebe** dos avisos, no filtro por pessoa dos investimentos de terceiros, no **De quem são** do Atualizar investimentos, na barra lateral (De terceiros) e no grupo **Quem é**. O botão ganha o pontinho na cor e, escolhido, o fundo clarinho nessa cor. Quem não está na CronologIA fica como antes.

## 1.186.1

- **Caixas de seleção**: o nome de cada grupo de opções (por exemplo, os grupos de contas e cartões) aparece sem letras maiúsculas, no mesmo tamanho dos títulos dos campos dos outros apps.

## 1.186.0

- **Títulos**: o resumo do Caixa, o Fim do mês, as linhas do cartão do Caixa, as Horas, o cartão de ação da Conversa e os grupos do Descontos na fonte aparecem como se escrevem, sem as letras maiúsculas. Os grupos do Descontos na fonte ganharam o ícone.
- **Descontos ligados**: para marcar o que criar, o círculo das listas, no lugar da caixinha quadrada.
- **Anos do Horizonte e Meses do Período**: o campo não mostra mais as setinhas; o que não é número sai ao digitar.
- **Configurações**: o nome de cada opção no mesmo tamanho dos outros apps; e as letras de vários textos pequenos no tamanho certo.

## 1.185.0

- **Gráficos**: o cartão novo **Uso da IA**, como o do CorrerIA. Em cima, o custo do mês com a previsão até o fim do mês, os tokens com quantos pedidos e o custo de hoje com o dos 7 dias. Embaixo, o **Custo por tipo**, o **Claude e Gemini** e o **Tokens por tipo**, com o nome inteiro de cada tipo. Só aparece com custo no mês, e entra na **Ordem dos cartões**.
- **Uso da IA › Agrupar por › IA**: o custo dos dias antes da 1.184.0 vai para o Claude ou o Gemini quando o dia usou só uma das duas. Antes, tudo aparecia como **IA não anotada**.
- **Gráficos › Filtros**: os nomes **Período do caixa** e **De quem é o patrimônio** ficaram como os outros nomes de campo, cada um com o seu ícone. Os botões do período têm o ícone ao lado do nome, iguais aos do De quem, e o cartão tem o mesmo espaço embaixo que dos lados.
- **Botões de escolha**, em todo o app: a mesma letra, a mesma borda e o ícone sempre ao lado do nome, também nas fileiras de quatro ou mais (o Período do caixa, o Horizonte, os filtros do Caixa). Antes, o ícone ia para cima do nome, com a letra menor. As fileiras que rolam de lado têm os mesmos cantos e a marcada na cor do app.
- **Uso da IA**: o nome de cada quadro (Hoje, 7 dias, Este mês) aparece como se escreve, sem as letras maiúsculas, e vai para a linha de baixo quando não cabe.
- **Uso da IA**: o tipo **Conversa** agora se chama **Conversa por chat**, aqui e no Uso da IA do CorrerIA, como nos outros apps.

## 1.184.1

- **Benefícios e Para ganhar mais**: o nome **Vários de uma vez** tem de novo o espaço até os botões **Todos** e **Os que faltam**, nos três cartões.

## 1.184.0

- **Uso da IA do CorrerIA**: os pedidos do GerencIA aparecem lá com nomes que dizem o que geraram, sem o nome do banco ou do site: **Pesquisar promoções de assinatura na internet**, **Ler ofertas de investimento de um site**, **Conferir preço de assinatura**, **Preço da energia (kWh)**.
- **Uso da IA**: o custo ganhou o **Agrupar por**, como no CorrerIA: **Tipo e IA** (cada tipo com a IA que usou, Claude ou Gemini), **Tipo** ou **IA**. Cada linha diz quantos pedidos foram.
- **Uso da IA**: saiu a lista **Em 7 dias**. O custo e os Últimos pedidos já mostram o que gastou.
- **Uso da IA**: as notas de onde ver o consumo e o saldo ficam recolhidas em **Onde ver o consumo e o saldo**.

## 1.183.0

- **Uso da IA**: cada linha do custo diz que é do GerencIA («GerencIA: Conversa») e todo pedido à IA tem um nome que diz o que é: **Preço da energia (kWh)**, **Falar os lançamentos**, **Ler arquivo com IA**.
- **Uso da IA**: saiu a frase «A lista é deste mês. O CorrerIA estima o custo…» embaixo do custo.
- **Nota fiscal do InventarIA**: o GerencIA manda a cor do banco e da categoria, para o InventarIA mostrar.

## 1.182.0

- **Adicionar do CorrerIA**: a janela que abre (Lançar horas, Nova despesa e as outras) ganhou o **‹ Voltar** antes do título. Ele volta para o menu do Adicionar sem salvar. Se você mudou algo, pergunta antes.

## 1.181.0

- **Benefícios**: o **Para conferir**, com o que a IA achou, virou uma faixa que abre e fecha, com a contagem ao lado. O aparelho lembra se você deixou aberta ou fechada.
- **Vários de uma vez**: saiu a frase de ajuda («A IA procura… um por um…» e o link do Procurar sozinho). O Procurar sozinho continua em Mais › Opções.
- **Adicionar do CorrerIA**: nova opção **Categoria**.

## 1.180.3

- **Padrão de faixa de alerta e alerta retrátil (`PADROES.md`)**: avisos soltos (`.aviso-fixo` e `.aviso-fixo.alerta`) atualizados para a faixa de alerta arredondada da família (âmbar suave com borda fina; vermelho suave nos alertas de erro/IA), além do componente retrátil `.aviso-det`.

## 1.180.2

- **Atualizar investimentos**: renomeado **Atualizar saldos** para **Atualizar investimentos** no menu **Adicionar**, na janela de atualização, na Carteira de terceiros, no link do **Novo investimento** (**Atualizar vários investimentos**) e no **Uso da IA**.

## 1.180.1

- **Adicionar**: incluídas as opções **Benefício** e **Oportunidade** direto no menu principal de **Adicionar** (além da tela **Mais › Benefícios**).

## 1.180.0

- **Cotas das integrações (B3 / brapi.dev) nos Gráficos e no CorrerIA**:
  - Novo cartão **Cotas das integrações** nos **Gráficos** (e na **Ordem dos cartões**) mostrando o uso mensal das **Cotações da B3 (brapi.dev)** na faixa colorida com barra de progresso.
  - Corrigida a ferramenta `cotas` do servidor (`est.get("tem")` em vez de `tem_token`) para que o **CorrerIA** passe a exibir as **Cotações da B3 (brapi.dev)** no quadro, nos gráficos e no chat.
- **Agora › Caixa do mês mais visual e gráfico**: destaque superior do **Sobrou** com anel gráfico de percentual livre, cartões lado a lado para **Entrou** e **Saiu** com barras proporcionais (realizado × previsto) e barra comparativa **Comprometido × Livre** do mês.

## 1.179.1

- **Cotações da B3 (`GE1`)**: a contagem de uso mensal da brapi.dev agora aparece na faixa colorida com barra de progresso no padrão dos outros apps da família.

## 1.179.0

- **Cotações (brapi.dev)**: o cartão em **Configurações › Integrações** mostra quantas consultas da cota mensal (15.000 consultas/mês) já foram usadas neste mês.
- **CorrerIA**: nova ferramenta `cotas` para consultar pelo chat o uso da cota da brapi.dev.

## 1.178.1

- **Editar benefício**: sem usos no período, o campo **Usos deste período** mostra só o «· 0 de N», sem a frase «Nenhum uso ainda.».

## 1.178.0

- **Benefícios › Vários de uma vez**: o **Todos** e o **Os que faltam** ficam lado a lado, do mesmo tamanho, de uma borda à outra do cartão, também no computador.
- **Benefícios**: o **Usei** e o **Descartar** viraram botões redondos, só com o ícone (o ✓ e o X), como no InventarIA. Passando o mouse, aparece o nome.
- **Caixa › Lançamentos**: cada grupo (**Atrasados**, um dia, uma categoria…) fica num cartão com borda, como os outros cartões do app.

## 1.177.0

- **Agora › Caixa do mês** mais caprichado: o **Entrou** e o **Saiu** em números grandes, cada um com o seu ícone e o que ainda falta receber ou pagar embaixo. O **Sobrou** fica num quadro verde, ou vermelho se ficou negativo, com o previsto para o fim do mês. Fechado, o cartão mostra o que sobrou ao lado do nome.
- **Agora › Procurar**: fica em cima do **Resumo**, como nos outros apps, com o **Abrir tudo** e o **Fechar tudo** à direita. Ele acha lançamentos de todos os meses e investimentos; um toque abre o que você achou.
- **Agora › Ordem dos cartões**: o botão no fim da Agora muda a ordem dos cartões de baixo e esconde os que você não quer ver, como nos Gráficos. O placar, o **Procurar** e o **Resumo** ficam sempre no alto.
- **Invest › Aporte por mês** ganhou um gráfico de barras com o aporte de cada mês: cheio o que já foi aplicado, claro o que falta aplicar e a linha do aporte fixo.

## 1.176.0

- **Para ganhar mais** ganhou o **Vários de uma vez**, como os Benefícios: a IA procura, em cada conta e fixo, o que falta para você ganhar mais. **Todos** procura em todos; **Os que faltam**, só nos que ainda não têm oportunidade. O que ela acha fica em **Para conferir**.
- **Os que faltam**, nos Benefícios, fica na cor normal, como o **Todos**.

## 1.175.0

- **Sensores no Home Assistant**: dois novos, para painéis e automações. O `sensor.gerencia_saldo_previsto_mes` diz quanto sobra ou falta no fim do mês e o dia em que o caixa fica negativo: dá para receber o aviso «O caixa fica negativo em 20/12». O `sensor.gerencia_renda_comprometida` mostra a parte da renda que vai em fixos, parcelas e assinaturas, para um medidor no painel.
- Os sensores do que entrou e do que saiu no mês avisam o Home Assistant quando o mês vira. O gráfico de estatística não mostra mais a virada como um valor negativo.
- Os sensores aparecem no Home Assistant como «GerencIA: patrimônio», com os dois-pontos, como nos outros apps.
- Depois de o Home Assistant reiniciar, os sensores voltam em até 5 minutos. Antes, demoravam até 15.

## 1.174.0

- **Benefícios** mais limpos: os cartões não têm mais o **Novo benefício** (fica no **Adicionar** do alto). O **Benefícios de cartões** só mostra os cartões que têm benefício.
- **Vários de uma vez**: só **Todos** e **Os que faltam**. O **Escolher quais** saiu. O **Para conferir** fica acima desses botões.
- **Adicionar**, em Mais › Benefícios: pergunta se é um **Benefício** ou uma **Oportunidade**. O **Para ganhar mais** não tem mais o botão **Nova oportunidade**.
- **Gráficos**: no computador, os cartões ficam em linhas de dois, alinhados em cima e embaixo.
- **O que mais subiu** virou dois cartões, sem os botões: **O que mais subiu no mês** (contra o mês anterior) e **O que mais subiu em 3 meses** (contra a média dos 3 meses antes). Os dois entram na **Ordem dos cartões** e no Relatório.
- **Relatório**: a aba **Gráficos** se chama **Financeiro**. No computador, o **Patrimônio** e o **Financeiro** ficam em duas colunas. Os **Benefícios e oportunidades** continuam um por linha.
- **Caixa › Categorias**: o período fica em botões no **Filtros**, como no Fluxo: **Mês atual** (de início), **Mês passado**, **12 meses** e **Outro**, que abre os meses do ano. Com 12 meses, cada categoria mostra quanto dá por mês.
- **Duas colunas no computador**: os grupos da **Carteira** ficam lado a lado; os lançamentos de cada grupo do **Caixa** ficam em duas colunas; em Mais › **Fixos**, cada cartão ocupa a sua linha, com os itens em duas colunas.
- **Mais › Bancos**: os bancos sugeridos (Nubank, Itaú, Bradesco…) saíram da tela e ficam no **Novo banco**, embaixo do Nome. Um toque põe o nome e o código.
- O **Ler com IA** saiu do alto das telas: ele já está no **Adicionar**.
- As dicas com ícone nas janelas (a conta de luz, a hora, as categorias) ficam com o texto ao lado do ícone, não embaixo dele.

## 1.173.2

- **Toda escolha em botões tem o ícone**, como os outros botões: o **Manter**, o **Pago** e o **A pagar** do **Alterar** de vários lançamentos; o **Mês anterior** e a **Média de 3 meses** do **O que mais subiu**, nos Gráficos; e o **No CorrerIA** da categoria.
- **Relatório**: o título no alto, no PDF e na aba do navegador é só **Relatório**, nas três abas (Patrimônio, Oportunidades e benefícios, Gráficos), como nos outros apps.

## 1.173.1

- **Configurações › Opções › Fluxo de caixa › O mês fecha**: os nomes dos botões **No último dia**, **Num dia fixo** e **No salário** não passam mais da borda. Quando não cabem, vão para a linha de baixo.
- O quadro do **Dia** e do **Recebimento** fica na largura dos botões, um pouco abaixo deles. O **O mês fecha** fica à mesma distância do **Prever o dia a dia** que as outras opções.

## 1.173.0

- **Para pesquisar na internet** (Mais › Configurações › Integrações › IA): o Claude e o Gemini pelo CorrerIA também pesquisam na internet. Precisa do CorrerIA 1.138.0.
- **Uso da IA**: a nota do custo diz o mês dos preços que o CorrerIA usou, como «com os preços de novembro de 2026». Precisa do CorrerIA 1.141.0.

## 1.172.0

- **Gráficos › Ordem dos cartões**, como no ResolvIA: o botão fica no fim da aba **Gráficos**. Segure a alça de um cartão e arraste para mudar a ordem. Com a chave **Mostrar** desligada, o cartão sai dos Gráficos e fica apagado na lista.
- **Voltar à ordem de sempre**, no fim da lista, volta a ordem de antes. Os cartões escondidos continuam escondidos. Na ordem de sempre, o botão fica apagado.
- A ordem e os cartões escondidos valem para todos da casa, no celular e no computador.

## 1.171.0

- **Uso da IA**: os **Últimos pedidos** ficam no fim do cartão, depois das notas, iguais aos do CorrerIA.
- **Uso da IA**: com a IA pelo CorrerIA, só a nota do CorrerIA. A nota do Gemini, do Claude ou da OpenAI aparece só para a IA que o app usa pelo Home Assistant.
- **Uso da IA** com as palavras novas: «chamada» virou «pedido» e «cota» virou «limite» («2 pedidos, 1 recusado pelo limite»). O sensor da IA nas **Sensores no Home Assistant** também.
- **Falar**: no computador, a janela é pequena (até 440 px), no meio, também o **Transcrevendo…** depois dela. No celular, nada muda.
- **F3**: com a Conversa aberta, o F3 fecha a Conversa.
- **Uso da IA**: os **Últimos pedidos**, abertos, continuam abertos quando a tela muda, como no CorrerIA.
- Textos mais curtos em Configurações: Uso da IA, Memória da IA, Falar, Usar IA, CorrerIA, Sensores no Home Assistant, Versões anteriores e Começar do zero. A nota «O consumo exato fica no painel do provedor da IA» saiu.
- **Uso da IA** arrumado como o do CorrerIA: os números de hoje, de 7 dias e do mês; as barras com o dia embaixo; **Em 7 dias**, com os tipos; com a IA pelo CorrerIA, o **Custo pelo CorrerIA** em quadros e o custo do mês por tipo; depois as notas e, por último, os **Últimos pedidos**.
- O «IA» do **GerencIA**, no pé do Mais, fica colorido, como no CorrerIA.
- O botão laranja do alto se chama sempre **Adicionar**, em toda tela. Passando o mouse, ele diz o que cria (**Novo banco**, **Nova categoria**…).
- **IA**: sem nenhuma IA no Home Assistant, o cartão mostra **Como configurar**, com os passos.
- **Testar no meu celular**: quando ele não funciona, o porquê aparece embaixo dele, também no celular.
- Textos revisados em todo o app, iguais aos dos outros apps: os erros ao importar um backup (grande demais, danificado, incompleto, com senha), a IA pelo CorrerIA, o microfone, a câmera sem https, as pastas do Home Assistant, as listas vazias e as chaves das Opções.

## 1.170.1

- Em **Mais › Configurações › Integrações › IA**, a IA escolhida que saiu (do Home Assistant ou do CorrerIA) aparece na caixa só pelo nome, sem o **(não encontrada)** que cortava o nome no celular; o porquê continua no alto do cartão.
- A **Memória da IA** não perde frase quando vários apps gravam ao mesmo tempo no Windows. A vez de gravar que outro app acabava de soltar dava «Acesso negado», e o app gravava sem esperar a vez; agora ele espera (até 30 segundos, com vários apps na fila) e, se outro app está lendo o arquivo naquele instante, tenta de novo.

## 1.170.0

- **Caixa negativo** à vista: quando o caixa fica negativo em algum dia do mês, o **Fim do mês** do Agora e o **Saldo em caixa** do Resumo dos Gráficos dizem **O caixa fica negativo em 20/12**, em vermelho, a mesma frase do gráfico. Antes só o gráfico do Saldo em caixa dizia.
- **Investimentos › Evolução**: quanto o patrimônio **subiu** (verde) ou **caiu** (vermelho) em 12 meses, a mesma frase dos Gráficos, pelo Todos, Meus ou Terceiros.

## 1.169.0

- Em **Mais › Configurações › Integrações › IA**, as caixas **Para conversar** e **Para ler fotos e PDFs** ganham **Claude (pelo CorrerIA)** e **Gemini (pelo CorrerIA)**, ao lado das IAs do Home Assistant, quando o **CorrerIA** está ligado aqui e tem a chave deles. A chave fica só no CorrerIA.
- Escolhido um deles, tudo o que usa IA vai por ele: o Ler com IA, o Ler recibo, o Falar, a Conversa, as dicas, os benefícios, as ofertas e as faturas que chegam por e-mail (até 5 arquivos de cada vez). A caixa **Para pesquisar na internet** continua só com as do Home Assistant: pelo CorrerIA, a IA não busca na web.
- Se a IA escolhida sair do CorrerIA, ou o CorrerIA for desligado aqui, o cartão diz, a caixa mostra **(não encontrada)** e o app fica sem IA até você escolher outra: nunca troca de IA sozinho. O limite do dia, a recusa e a falta de resposta do CorrerIA aparecem em frases curtas.
- No **Uso da IA**, essas chamadas aparecem como **Claude pelo CorrerIA** e **Gemini pelo CorrerIA**, com os tokens e o custo de cada uma.
- O arquivo do CorrerIA não some mais logo depois de ligar: a rotina de fundo podia regravá-lo com o estado de antes.
- Testes: as pastas temporárias, os perfis do navegador e a pasta dos visuais (quando tudo passa) são apagados no fim.

## 1.168.0

- **Saldo em caixa** com o sinal, nos Gráficos e no Caixa › Fluxo: o app soma o que está lançado e os fixos, dia a dia até o fim do mês (o que venceu e não foi pago conta hoje). Se o saldo fica negativo em algum dia, a frase diz **O caixa fica negativo em 20/12**, em vermelho; senão, **O caixa fecha o mês positivo**, em verde. Antes o cartão era sempre verde.
- **Evolução do patrimônio** com o sinal: **Subiu 8% em 12 meses** (verde) ou **Caiu 3% em 12 meses** (vermelho), pelo histórico dos investimentos de quem está no De quem.
- **Relatório › Gráficos**: o **Saldo em caixa** entra depois do Fluxo de caixa mensal, com o saldo no fim de cada mês e o previsto para este; ele e a Evolução do patrimônio trazem a mesma frase e o mesmo sinal da tela, na página e no PDF. O caixa negativo conta nos sinais que pedem atenção.
- **CorrerIA**: os indicadores trazem as **contas dos próximos 14 dias** (com as atrasadas, as próximas e o aviso quando o caixa não cobre), as **assinaturas do mês** e, mês a mês, o **total dos gastos e dos recebimentos**, para o «O que acaba em 14 dias», o «estou gastando mais?» e o Orçamento × realizado de lá. O saldo previsto dos próximos dias conta as contas atrasadas hoje.

## 1.167.1

- **Procurar sozinho dos benefícios**: a procura só conta como terminada depois de mandar o aviso no celular. Antes, por um instante, a tela já mostrava que tinha acabado enquanto o aviso ainda saía, e uma nova procura podia começar nesse intervalo.
- Testes: o dos cartões dos Benefícios lado a lado mede os dois juntos, depois que a linha para de crescer; às vezes falhava sozinho.

## 1.167.0

- **Oportunidades** com chave própria: **Buscar as oportunidades**, em Mais › Configurações › Opções › Oportunidades. Desligada, o app não busca as taxas do Tesouro nem as páginas dos bancos, a IA não lê nada para elas, e somem o cartão do Invest, o aviso no celular, as assinaturas em promoção e as oportunidades da Conversa, do relatório e do CorrerIA. Numa instalação nova, começa desligada; quem já usava continua como estava.
- **Integrações com outros apps** é o novo nome do cartão **Contas no CronologIA**: a mesma ligação serve também o InventarIA (o valor de hoje dos bens e o Lançar no GerencIA), e o cartão agora diz isso. Desligar corta os dois.
- **Sensores**: com a IA desligada, o sensor das chamadas de IA de hoje sai do Home Assistant (antes ficava parado lá).
- **CorrerIA**: a lista das ferramentas segue as chaves daqui. Com o Salário por hora, as Dicas, as Oportunidades, as Faturas por e-mail ou a IA desligados, as ferramentas deles saem da lista, e o CorrerIA fica sabendo o que está ligado.

## 1.166.0

- **Gráficos** que pedem uma ação, cada um com o sinal: o ícone e a frase de cima ficam vermelhos quando pedem atenção e verdes quando vão bem.
  - **Renda comprometida**: quanto da renda de cada mês já vai em fixos, parcelas e assinaturas, com a linha dos 70%. Vermelho quando passa de 70% ou sobe 3 meses seguidos.
  - **O que mais subiu**: os gastos de cada categoria neste mês, até hoje, contra o **Mês anterior** ou a **Média de 3 meses**. O que subiu vai em vermelho, o que caiu em verde. Fica no lugar dos Gastos por categoria de um mês só, que continuam no Caixa.
  - **Quanto sobrou**: quanto da renda sobrou em cada mês fechado, com a faixa da meta (de 10% a 20%). Vermelho quando um mês fecha no vermelho; verde com 3 meses seguidos sobrando.
  - **Horas × previsão** (com o Salário por hora): as horas de cada mês contra a estimativa. Vermelho quando a previsão fica abaixo: a frase diz quanto o salário do mês seguinte vem menor.
  - **Cartões**: o anel do limite usado, as faturas de 6 meses e o uso do limite mês a mês, que o app passa a guardar. Vermelho acima de 70%.
- A **Divisão do patrimônio** saiu dos Gráficos (continua no Investimentos). O **Fluxo de caixa mensal**, o **Saldo em caixa** e a **Evolução do patrimônio** ficam, depois dos novos.
- **Relatório › Gráficos**, uma aba nova: os mesmos gráficos, com as mesmas frases, a tabela do fluxo com o saldo no fim de cada mês e o **Baixar PDF**.
- **CorrerIA**: a ferramenta **indicadores** dá os números que importam agora (renda comprometida, como o mês deve fechar, quanto sobrou, o uso do limite do cartão e quantas categorias subiram), os gastos de mercado, farmácia e combustível mês a mês e o saldo dos próximos 14 dias. A pedido de uma análise («como estamos?», «o que piorou?»), ela traz também os números de cada gráfico.
- **Categorias**: com o CorrerIA ligado, a categoria de gasto tem o **No CorrerIA**: em que gasto ela conta (Mercado, Farmácia, Combustível ou Nenhum). No **Automático**, vale o nome dela e, se o nome não diz, a descrição do gasto.
- Os sinais vermelhos (a renda comprometida, o mês no vermelho e o cartão acima de 70%) aparecem no Hoje e nas rondas do CorrerIA.

## 1.165.1

- **Salário por hora**: os feriados nacionais não contam como dia útil. A média por dia e a previsão do mês usam só os dias úteis de verdade: dezembro de 2026 tem 22, sem o Natal. Horas lançadas num feriado entram nas horas do mês, como as do fim de semana.
- **Investimentos**: o valor de hoje, corrigido pela taxa (base 252), também conta os dias úteis sem os feriados.
- **No computador**: **Mais › Bancos**, **Fixos** e **Benefícios** em duas colunas. Os cartões ficam lado a lado, os dois de uma linha com a mesma altura (os **Recebimentos** ao lado dos **Gastos**); um fechado fica só com o título. O que sobra sozinho na linha usa a largura toda, e a lista dele (os bancos, os fixos, os grupos de benefícios) vai em duas colunas, com uma linha fina entre elas. No celular, nada muda.
- A busca do **Bancos**, dos **Fixos** e dos **Benefícios** esconde as linhas que não têm o que você escreveu (antes, só os cartões sem nada sumiam).

## 1.165.0

- **Feriados**: a conta fixa que cai num feriado nacional segue a mesma regra do fim de semana. **Se cair no fim de semana ou feriado** tem **No mesmo dia**, **No dia útil seguinte** e **No dia útil anterior**: a conta do dia 21 de abril (Tiradentes) vai para o dia 22, ou para o dia 20.
- O exemplo embaixo das escolhas mostra a próxima vez, também num feriado («o dia 21 é feriado (Tiradentes): fica para quinta, 22»).
- Os meses já lançados e ainda não pagos que caíam num feriado vão sozinhos para o dia útil.
- Os feriados vêm da BrasilAPI, uma vez por ano. Sem internet, o app calcula: as datas fixas e, pela Páscoa, o Carnaval, a Sexta-feira Santa e o Corpus Christi.
- **Novo banco**: o nome sugere da lista oficial dos bancos, com o código («Inter · 077»). Dá para procurar pelo código. Escolhido, o código aparece embaixo e fica guardado no banco.
- **Ler com IA**: o código do banco ou o ISPB que aparece no extrato, na fatura ou no comprovante do PIX acha o banco cadastrado. O nome oficial («NU PAGAMENTOS S.A.») também.
- **CorrerIA**: a ferramenta **bancos_do_brasil** procura um banco pelo nome, pelo código ou pelo ISPB. O **novo_banco** e o **editar_banco** guardam o código, e o fim de semana dos fixos diz que vale também no feriado.

## 1.164.1

- **Assinaturas em promoção**: a página que vende o plano anual parcelado («12x R$ 18,50 por mês», «preço anual total») é conferida. Antes, os preços não batiam e a assinatura ficava em **Sem como conferir**; agora o anual entra como promoção, com o preço por mês, o total e quanto sai a menos que o mensal.
- O preço que a página só mostra no navegador (guardado nos dados da página, sem o «R$» junto) também conta para conferir.
- A promoção achada pela busca da IA numa loja ou operadora fica quando a página dela abre sem nenhum preço em reais (só aparece no navegador), com o link para conferir. A página que mostra preços, mas não o da IA, continua de fora.
- A promoção dos primeiros meses com o preço de depois escrito («R$ 15,00 nos dois primeiros meses, depois R$ 25,00») é reconhecida, também a de parceiros.
- Toda página é lida de novo na próxima conferência, com a regra nova.

## 1.164.0

- **Procurar sozinho** os benefícios: em **Mais › Configurações › Opções › Benefícios** (com a IA ligada), a chave liga a procura de tempos em tempos, com o **Horário**, o **A cada** (7, 15 ou 30 dias) e **Quem recebe** o aviso no celular do que for novo. Nada é cadastrado sozinho: o que a IA achar e ainda não estiver cadastrado fica em **Para conferir**, e o aviso diz quantos benefícios novos e de onde.
- Enquanto confere, as **Assinaturas em promoção**, as **Oportunidades** e as **Dicas de economia** dizem qual está sendo conferida e quantas faltam («Conferindo Netflix · 3 de 12»), com a barra do que já foi.

## 1.163.1

- **Assinaturas em promoção**: a página que vende só por vários meses (R$ 90,00 a cada 3 meses, R$ 200,00 por ano) é conferida. Antes, o app não achava o preço por mês escrito e a assinatura ficava em **Sem como conferir**.
- O plano anual com o desconto escrito na página («economize 44%») entra nas promoções: o preço por mês, o total do plano e quanto sai a menos que o plano mais curto. Sem o desconto escrito, o anual fica só como plano.
- Toda página é lida de novo na próxima conferência, com a regra nova.
- **Configurações › Opções** no computador: os cartões fechados ficam um embaixo do outro, sem o vão enorme entre as linhas.
- **Fixos**: saiu a frase de cima do primeiro cartão.

## 1.163.0

- **Adicionar e abrir outro** em toda janela que cria: Nova categoria, Novo banco, Nova oportunidade, Novo benefício (também as milhas), Lançar horas e Nova senha (dos PDFs), além do lançamento e do investimento. Ele grava e deixa a janela aberta, limpa, com o que costuma se repetir: o tipo da categoria, as pessoas do banco, o tipo e a conta da oportunidade e do benefício, o dia das horas.
- Na janela que o **Adicionar do CorrerIA** abre, o botão também aparece. Cada um que você adiciona já chega ao CorrerIA, e a janela continua aberta.
- Também no que a IA leu: nos **Benefícios encontrados** (do print, da página ou do texto) e no **Conferir lançamentos** (da foto, do PDF ou do que você falou). Ele grava e volta para a leitura, limpa, na mesma conta; o Voltar fica só com a seta ao lado.
- No **Lançar horas**, saiu a linha vazia com o relógio embaixo da Observação: ela só aparece com a prévia das horas.
- No **Duplicar** de um lançamento ou de um investimento, sai o Adicionar e abrir outro: a cópia é uma só.
- **Os botões ficam com o ícone** também no celular estreito, como o Adicionar e o Adicionar e abrir outro no pé das janelas. Quando o nome não cabe, ele vai para a segunda linha, com o ícone. Se ainda não couber, a letra fica um pouco menor; só no fim o ícone sai. Numa fileira em que um botão quebra a linha, os outros não perdem mais o ícone e a palavra à toa.
- **Abrir tudo e Fechar tudo** também com o Agrupar por em **Nenhum**, no Caixa e na Carteira: a lista fica num grupo só (Lançamentos ou Investimentos), que fecha e abre como os outros, e o aparelho lembra.

## 1.162.4

- No **Adicionar e abrir outro** do Novo investimento, o aviso diz «Adicionado. Pode adicionar o próximo.», o mesmo dos outros apps, que ganharam o botão.

## 1.162.3

- Nos avisos no celular, saiu o «Escolha quem recebe» embaixo das pessoas: os botões já dizem.

## 1.162.2

- O **Ir para o começo** fica bem no fim da tela, ou logo acima da barra de baixo do app. Antes ficava mais alto, com um vão embaixo.

## 1.162.1

- O exemplo do campo da cidade na Conta de luz agora é uma cidade qualquer.

## 1.162.0

- **Ícones nos PDFs dos relatórios**, como na tela: no de patrimônio e no de benefícios e oportunidades, cada número do resumo e cada seção têm o ícone num quadrado na cor do app.

## 1.161.1

- **Benefícios**: no celular estreito, o **Os que faltam** e o **Escolher quais** ficam numa linha só, com a altura dos outros botões.

## 1.161.0

- **Benefícios**: os de um cartão de crédito ficam num cartão próprio, **Benefícios de Cartões**, um grupo por cartão, com o **Identificar** embaixo de cada um e o **Novo benefício**, que já vem com a conta. O cartão de cima se chama **Benefícios Gerais** e fica com os fixos, as contas sem cartão e as milhas.
- **Procurar de todos**, nos Benefícios de Cartões, e **Pesquisar com IA**, nos Benefícios Gerais: a IA procura os benefícios de vários de uma vez, um por um, com a barra do andamento e o **Parar**. **Os que faltam** procura só os que ainda não têm benefício; **Escolher quais** deixa escolher, com o **Procurar**. O que ela achar fica em **Para conferir**: um toque abre a conferência, e só entra o que você cadastrar.
- **Gráficos** e **Caixa › Fluxo**: o **Abrir tudo** fica acima do **Filtros**, como nos outros apps.

## 1.160.1

- **Configurações** no computador: os cartões ficam em linhas de dois. Os dois de cada linha têm a altura do maior e terminam juntos, sem cartões desencontrados.

## 1.160.0

- **Configurações em duas colunas** no computador: os cartões de cada aba ficam lado a lado, como nos Gráficos. Cada um entra na coluna mais curta, e no fim as duas colunas terminam juntas. Procurando, um cartão sozinho usa a largura toda. No celular, nada muda.

## 1.159.0

- **Gráficos**: uma tela nova no Mais, logo acima do Relatório (no computador, na barra lateral, também acima dele). Em cima ficam o **Filtros**, com o período do caixa e o De quem do patrimônio, e o **Resumo**, com o saldo em caixa, os gastos do mês, o que sobrou por mês e o patrimônio, cada número no seu cartão. Embaixo vêm o Fluxo de caixa mensal, o Saldo em caixa, os Gastos por categoria, a Evolução e a Divisão do patrimônio, cada um num cartão que fecha. No computador, os gráficos ficam em duas colunas.
- Trocar o filtro muda os gráficos na hora, sem a tela piscar.

## 1.158.1

- **Novo recebimento**: os **Descontos na fonte** ficam logo embaixo da **Categoria**, que é onde se escolhe o Salário.

## 1.158.0

- **Benefícios**: o cartão novo **Identificar benefícios dos cartões** mostra cada conta dos seus bancos (as com cartão primeiro) e quantos benefícios ela já tem. O **Identificar** pede à IA o que aquela conta ou cartão dá (salas VIP, seguros, milhas) e abre a conferência, como em Editar banco. Tocar no nome abre os benefícios dela. Só aparece com a IA ligada.
- **Conta de luz**: com a IA ligada, **Buscar o preço a cada** busca o preço do kWh sozinho a cada 7, 15 ou 30 dias (de início, **Nunca**). Com ele, **Avisar no celular** avisa quem você escolher quando o preço muda, com o de antes e o de agora.
- **CorrerIA**: a ferramenta nova **identificar_beneficios** diz o que uma conta ou cartão dá, pelo que a IA sabe, sem cadastrar nada.

## 1.157.0

- **Mais › Fixos**: a tela fica só com os fixos. Os recebimentos e os gastos ficam em cartões separados, cada um com o total por mês, e os de uma vez por ano no cartão deles.
- **Mais › Categorias**: as categorias ganharam uma tela só delas, com os gastos e os recebimentos em cartões separados. O **+** de baixo (ou o Adicionar do alto) cria uma nova.
- **Salário**: a categoria Salário é fixa. Não sai nem muda de nome, só de cor. Os **Descontos na fonte** aparecem só num recebimento desta categoria. Um recebimento lido pela IA sem categoria não cai no Salário.
- **Carteira**: o **Agrupar por** separa os investimentos por **Banco**, por **Quem é** ou por **Vencimento** (Venceu, Este mês, Mês que vem e os outros), com quantos e a soma de cada grupo. Cada grupo fecha num toque.
- **Abrir tudo**: aparece sempre que há algo que fecha, mesmo um só, como o cartão de **Mais › Bancos**. Nas Oportunidades, nos Benefícios e na Carteira, ele fica no título do cartão, à direita.
- **Agora**: no cartão do Caixa, o **Gasto previsto** e o **Saldo hoje** ficam juntos, sem o espaço sobrando; no computador, um ao lado do outro.
- **Barra lateral**: saiu o número vermelho do Caixa.
- **Salário por hora**: o cartão das Integrações fica só com as configurações. O salário recebido se marca no Caixa, como qualquer recebimento.

## 1.156.0

- **Agora**: o resumo do alto fica num cartão **Resumo**, que fecha e abre. No computador, as Horas e o Fim do mês ficam lado a lado, e os Avisos vêm por último, em duas colunas.
- **Carteira**: o **Aplicar mais** e o **Transferir** ficam no próprio cartão de cada investimento.
- **Categorias**: os Gastos e os Recebimentos aparecem juntos, cada um no seu cartão, sem a escolha entre os dois.
- **Caixa**: o **Agrupar por** tem o **Nenhum**, por último, e agrupado por Data cada dia é um grupo que fecha, com o **Abrir tudo** e o **Fechar tudo**.
- **Fluxo**: os períodos ficam dentro dos **Filtros**, como nas outras telas.
- **Ler com IA**: saiu o texto de ajuda embaixo do campo.
- **Janelas**: o **Abrir tudo** e o **Fechar tudo** ficam no cabeçalho, ao lado do X, sem a linha fina que vinha logo embaixo. No celular, só o ícone.

## 1.155.1

- No computador, o Tab para uma vez só em cada campo de escolhas (também nas cores) e vai para o que vem depois; as setas andam entre as opções. O Tab também não para mais no ‹ Voltar de uma janela nem no **Ver mais**.

## 1.155.0

- **Relatórios**: cada número do resumo tem o seu ícone, com o nome em cima e o número embaixo. Nas **Metas que já dão**, um anel mostra quantas já dão de quantas («1/4»), como os **Remédios de hoje** da CronologIA.
- No computador, as janelas de adicionar e de editar ficam bem mais largas (até 1280 px): os campos e os botões têm mais espaço. As confirmações e a Conversa ficam como estavam.
- No computador, os botões de escolha (as pessoas, os tipos, os períodos) ficam numa linha só quando todos cabem inteiros; senão, ficam como antes.

## 1.154.0

- No computador: o **F1** põe o cursor no **Procurar**, o **F3** abre a Conversa, o **Ctrl+>** abre tudo, o **Ctrl+<** fecha tudo e o **F6** faz o que o botão diz. O clique numa aba já põe o cursor no **Procurar** dela.

## 1.153.17

- Quando outro programa está com o arquivo de dados aberto por um instante (no Windows, o antivírus ou o backup), o app espera e grava ou lê de novo, em vez de dar erro.

## 1.153.16

- Na janela **Adicionar**, a frase de cada opção quebra a linha em vez de cortar com «…».
- O rodapé do cartão do saldo tem a altura dos outros botões.
- Os botões verdes (como o **Criar backup**) e os laranja (como o **Adicionar**) ficaram um pouco mais escuros: o texto branco lê melhor.
- O contorno que mostra onde está o teclado (Tab) aparece bem em qualquer fundo, e os textos pequenos em cinza e a versão no pé das Configurações ficaram mais escuros.
- No computador, o título de cada tela ficou menor.
- Integrações: o Google AI Studio avisa que o site é em inglês.

## 1.153.15

- As cópias automáticas das Versões anteriores não apagam mais a cópia de antes de importar, restaurar ou começar do zero: ficam as 3 automáticas e as 3 de antes mais recentes.
- Se o arquivo dos dados não abrir, o **Apagar tudo** do Começar do zero funciona: o app guarda uma cópia do arquivo antigo ao lado e começa a casa vazia.

## 1.153.14

- **Pagar fatura** acha a fatura certa também com **O mês fecha** ligado, na tela e na Conversa.
- Marcar uma conta como paga pela Conversa (ou pelo CorrerIA) também dá baixa nas despesas ligadas a ela, como na tela.
- O gasto médio da Oportunidade de gasto conta os meses do caixa e deixa de fora o mês que ainda não fechou. Com **O mês fecha** ligado, o número pode mudar.
- Desligar a **Conta de luz** enquanto o app lê o medidor não volta mais ligada.
- Se o arquivo dos dados não abrir, o app guarda uma cópia dele ao lado e não grava nada por cima. Restaure uma versão anterior ou um backup em **Mais › Configurações › Dados**.
- Um número inválido enviado por outro app ou num arquivo importado é recusado com um aviso, em vez de travar a tela.
- O aviso de conta atrasada do Home Assistant conta as mesmas contas dos avisos da tela.
- Depois de Importar ou Restaurar, os outros apps veem os dados novos na hora.
- Pagar pela CronologIA uma conta fixa que você apagou deste mês avisa que ela foi apagada.
- Por dentro: os sensores, a cotação do câmbio e a leitura dos e-mails gravam um de cada vez, sem um passar por cima do outro.

## 1.153.13

- O botão de voltar ao começo agora se chama **Ir para o começo**. Ficou um pouco maior e sem transparência, como a barra fina do alto. Ele some com uma janela, a Conversa ou uma confirmação aberta. O toque leva ao começo e põe o foco no título da tela.
- Os cartões não entram mais esmaecidos ao rolar. Um campo errado volta a ficar vermelho só depois do **Salvar**.
- O termo procurado fica marcado só nos resultados, sem pegar a barra lateral nem o alto da tela.
- Com leitor de tela, o app não lê mais a tela inteira a cada mudança, e o aviso de um campo errado é lido uma vez só.
- Um envio grande demais mostra o aviso, em vez de a conexão cair.
- Por dentro: o servidor ficou mais protegido, a gravação dos dados ficou mais segura se faltar luz e saiu o código que nenhuma tela usava.

## 1.153.12

- Por dentro: os dados são gravados um de cada vez e inteiros, e o servidor aguenta melhor conexões ruins.

## 1.153.11

- O botão **Voltar ao topo** fica atrás das janelas abertas.
- Por dentro: arrumação no código do teclado e da rolagem.

## 1.153.10

- Os botões verde e laranja voltam às cores de sempre: com a cor nova, o F4 do computador não achava o botão **Salvar**.

## 1.153.9

- No tema claro, os textos coloridos e os botões verde e laranja ficaram mais escuros, mais fáceis de ler.

## 1.153.8

- Depois de rolar, aparece embaixo, à direita, o botão redondo **Voltar ao topo**, com a seta para cima. No alto, uma barra fina mostra quanto a tela já rolou.

## 1.153.7

- No celular, o arrastar dos lançamentos para dar baixa saiu.

## 1.153.6

- No celular, o botão que aparece ao arrastar um lançamento passa a dar baixa direto, sem abrir o lançamento.

## 1.153.5

- No celular, arrastar um lançamento em aberto para o lado mostra o botão para dar baixa.
- O termo procurado fica marcado na tela, e os cartões entram com um leve esmaecido ao rolar.
- Com leitor de tela, o aviso de um campo errado é lido em voz alta.

## 1.153.4

- No celular, o Enter espera o teclado terminar a palavra sugerida antes de agir.
- Por dentro: o app pede ao navegador para seguir o tamanho de letra do celular, onde ele já sabe fazer isso, e deixa para depois o que roda em segundo plano.

## 1.153.3

- Enquanto as **Dicas de economia** e a conta de luz carregam, barras cinzas ocupam o lugar. Os títulos quebram a linha de um jeito mais equilibrado.

## 1.153.2

- As fotos chegam com o espaço certo, e a tela não pula enquanto carregam. Um campo preenchido errado fica com a borda vermelha quando você sai dele.
- Por dentro: o servidor manda menos dados e ganhou mais proteção.

## 1.153.1

- Listas longas de lançamentos mais leves ao rolar, abertura sem clarão no tema escuro e barra de rolagem estável no computador.
- Caixas de seleção e janelas mais seguras no teclado do celular e sem rolar o fundo.

## 1.153.0

- **Caixa**: o mês, o resumo (**Entrou / Saiu / Sobrou**) e o **Saldo em caixa hoje** (com **Ajustar saldo**) ficam logo abaixo do cartão de **Filtros** e **Agrupar por**, acima da lista na largura toda; em telas grandes, quando há espaço, ficam todos juntos em uma linha só.

## 1.152.0

- **Se cair no fim de semana**: um fixo de Todo mês ou Todo ano pode ir para a **segunda** depois ou para a **sexta** antes quando o dia cai num sábado ou domingo. O salário do dia 10, num domingo, entra no dia 11. A janela mostra a próxima vez que isso acontece. Num fixo que já existe, o campo fica logo depois da Data e vale ao salvar em **Todos os meses**.
- O Caixa, o Fim do mês, as contas a pagar, o Salário por hora e o **O mês fecha** no salário usam o dia certo.
- **Agora**: o cartão **Horas** fica logo acima do **Fim do mês**.
- **CorrerIA**: o novo fixo e o mudar fixo aceitam o fim de semana.

## 1.151.0

- **Salário por hora** foi para **Configurações › Integrações**, logo depois da **Conta de luz**, e funciona do mesmo jeito: ligue **Atualizar o fixo pelas horas** e escolha o **Fixo (o salário)**, o recebimento fixo ligado às horas, o valor da hora e a estimativa.
- Embaixo aparecem as horas do mês com o valor delas, a previsão e, em **Recebido?**, os dois salários que vêm das horas, com o ✓ do Caixa: toque quando o salário entrar.

## 1.150.0

- **Salário por hora**: em **Configurações › Opções**, ligue e escolha o fixo do salário, o valor da hora e a estimativa de horas do mês. Lance as horas de cada dia pelo cartão **Horas** do Agora: a previsão do mês sai da média por dia útil (sem sábado e domingo) e o salário do mês seguinte muda sozinho. Enquanto não for recebido, o valor do salário fica travado, como o da conta de luz.
- **O mês fecha**: em **Configurações › Opções › Fluxo de caixa**, o mês do Caixa pode fechar no último dia, num dia fixo ou no dia em que o salário entra. Com o salário de novembro caindo em 10 de dezembro, a fatura de 3 de dezembro conta em novembro. O Caixa, o Fim do mês e a previsão mostram de que dia a que dia o mês vai.
- **CorrerIA**: as horas aparecem no Hoje nos apps, com o botão para lançar (CorrerIA 1.105.0), e a IA lança, apaga e mostra as horas, e muda o Salário por hora e O mês fecha.

## 1.149.1

- **Agora**, no computador: com muitos avisos à direita, o **Fim do mês** deixava um vão grande embaixo dele. Agora o **Caixa** do mês vem logo embaixo, e o espaço que sobra fica no fim da coluna.

## 1.149.0

- **Agora**: um cartão novo, **Fim de dezembro** (o mês de agora), logo depois do placar, diz como o mês vai fechar. Em verde, **Vai sobrar** e quanto; em vermelho, **Vai faltar** e quanto. Embaixo, o que entra e o que sai, em barras: o que já aconteceu cheio, o que ainda vem mais claro e o dia a dia previsto listrado.
- A conta é a do caixa do mês: o que entrou e ainda entra, menos o que saiu e ainda sai (as compras no cartão contam no mês da fatura), menos o gasto do dia a dia que ainda deve vir pela média dos últimos meses.
- O cartão fecha pelo título; fechado, mostra o resultado ao lado do nome. No computador, fica embaixo do placar.
- Pelo CorrerIA, a **previsão do mês** também diz quanto vai sobrar ou faltar.
- **Descontos na fonte** com o ícone de porcentagem (estava com o lápis).

## 1.148.0

- **Investimentos › Evolução**: o **Horizonte** fica no alto da seção, num cartão como o do Filtros, antes do gráfico; fechado, mostra o escolhido ao lado do nome.
- **Aporte por mês**: virou uma seção dele, logo embaixo da Evolução, com **Mudar o aporte** e **Outro aporte**.
- **Divisão**: o **Agrupar por** também fica num cartão, no alto da seção.
- **Relatório**: o **Baixar PDF** fica embaixo do Filtros (no computador, à direita), nas duas abas.
- **Novo aporte**: tem o **Trazer de mensagem ou imagem**, como a Nova despesa e o Novo recebimento.
- **Descontos na fonte**: ficam logo embaixo da Descrição e fecham pelo título, como os outros campos. Começam fechados quando não há desconto; fechados, mostram o que têm e o total.
- **Agora**: no celular, o **Caixa do mês** vem logo depois dos destaques, acima dos avisos.

## 1.147.0

- **Caixa › Lançamentos:** o Procurar e o cartão do Filtros e do Agrupar por vêm primeiro, no alto. Embaixo deles ficam o mês, o Entrou, Saiu e Sobrou e o saldo. No computador, o Procurar e o Filtros vão na largura toda; o mês fica ao lado da lista, como antes.
- O «+ R$ … a pagar» e o «previsto» embaixo dos números do mês quebram a linha em vez de cortar com «…».

## 1.146.0

- **Caixa em abas**: Lançamentos, Fluxo e Categorias são abas, iguais às das Configurações.
- **Procurar nos lançamentos**: o campo no alto da lista acha no mês pela descrição, pela categoria, pela conta ou pelo valor. Agrupado, o **Abrir tudo** e o **Fechar tudo** ficam ao lado dele.
- **Fluxo e Categorias**: cada gráfico fecha pelo título, com o **Abrir tudo** e o **Fechar tudo**. A **Tabela por mês** começa fechada.
- **O texto dos botões nunca é cortado**: com a letra do celular maior ou a tela estreita, os botões da fileira perdem o ícone; se o nome ainda não cabe, ele vai para a linha de baixo e, se preciso, a letra diminui um pouco. O **Lançamentos** do Caixa e o **Recebimento** da Nova despesa cabem inteiros.
- **Temas «de vidro»**: com um tema do Home Assistant em que o cartão é meio transparente, as janelas ficam sólidas e não deixam mais ver a tela de trás.
- **Novo investimento** e **Editar investimento**: o **Nome** vem primeiro, antes de **De quem é este dinheiro?**. O valor de hoje e o **Usar este valor** ficam dentro do campo **Valor atual** e fecham com ele.
- Saiu a frase «Dá para colar a imagem direto aqui.» (colar a imagem continua funcionando).
- **Bens da casa**: saiu o **Ver na Evolução** da janela (a Evolução continua no Investimentos).
- Nas janelas, a linha do **Abrir tudo** logo embaixo do título não fica mais dobrada com a linha do título.

## 1.145.0

- **Relatório em abas**: o Relatório de oportunidades e benefícios virou uma aba do **Relatório**, ao lado do **Patrimônio**. A barra lateral fica só com o Relatório; a aba escolhida fica guardada.
- **Mais › Fixos e categorias**: a linha Caixa do Mais se chama assim agora, para não repetir o Caixa da barra.
- **Filtros do Investimentos**: os botões das pessoas e dos bancos vão até o fim da linha, com o mesmo espaço entre tudo. No computador, o Ocultar bens e o Descontar IR ficam lado a lado.
- **Período do fluxo**: os meses para trás e à frente ficam num campo só, **Meses**, que fecha pelo título.
- **Bens da casa** e os benefícios de uma conta sem o Fechar e o Voltar no pé: o X, o toque fora e o Voltar do celular fecham.

## 1.144.1

- **Conta de luz**: o valor do fixo da luz fica travado em todo mês ainda não pago, também nos próximos (o toque no Fixos abre o mês que vem). Num mês que ainda não começou, aparece a estimativa pelo consumo deste mês. Para pôr o valor da conta, marque como pago.

## 1.144.0

- **Conversa**: o **Ctrl+V** com uma foto ou um PDF copiado anexa como o clipe, até 6 por mensagem. O texto colado continua indo para a caixa.

## 1.143.2

- **Conta de luz pelo consumo**: no começo do mês, com a projeção ainda zerada, a Despesa travada salva as outras mudanças (a descrição, a categoria) sem pedir o valor.

## 1.143.1

- **Conta de luz pelo consumo**: com ela ligada, o valor deste mês da conta de luz fica travado na Despesa, porque o consumo de energia atualiza sozinho. Para pôr o valor da conta, marque como **Pago**: o campo abre. O **Todos os meses** não leva a projeção para o valor padrão do fixo.
- **Benefícios**: **Fechar tudo** e **Abrir tudo**, logo acima dos grupos, fecham ou abrem todos de uma vez.
- O texto embaixo do título de cada cartão ocupa a largura do cartão, sem quebrar a linha no meio.

## 1.143.0

- **Relatório de oportunidades e benefícios**, em Mais (no computador, **Oportunidades** na barra lateral): a mesma tela do Relatório de patrimônio, com os benefícios e o que resta de cada um, as milhas, o que falta para ganhar mais, as ofertas de investimento (Pós-fixado, Prefixado e IPCA+, com quanto rendem em um ano), as assinaturas em promoção e as dicas de economia. Nos **Filtros**, **Tudo**, **Benefícios** ou **Oportunidades**; **Baixar PDF** baixa o arquivo.
- **Assinaturas em promoção**: sem o preço no site oficial, a busca da IA procura também em outras páginas de agora (notícias, lojas, operadoras), como numa conversa com a IA. O app abre a página e confere o preço antes de mostrar; a linha diz onde ele foi visto.
- **Editar benefício**: a leitura com IA (**Colar mensagem**, **Escolher fotos ou PDF** e **Digitalizar com IA**) fica no alto também ao editar uma quantidade, um saldo ou uma vantagem. O que a IA lê vai para o próprio benefício, para você conferir e salvar. Num saldo que não renova, o valor lido é o que resta a partir de hoje.
- No programa de milhas, **Saldo e nível** e **Próximo nível** fecham pelo título, como os outros campos; fechados, mostram o que está escrito («Ouro, pede 25.000, tem 3.200»).
- No Relatório de patrimônio, o nome do PDF acompanha o filtro logo depois de trocar.

## 1.142.0

- **Novo benefício**, **Nova oportunidade** e o programa de milhas: a leitura com IA fica no alto da janela, nos quadrinhos **Colar mensagem**, **Escolher fotos ou PDF** e **Digitalizar com IA**, como no Adicionar do Caixa. Os botões **Ler com IA** separados saíram. O **Explicar com IA** fica sempre embaixo, no formulário do benefício.
- Um programa de milhas é um benefício: a janela se chama **Novo benefício** ou **Editar benefício**, e o campo do programa é **Nome**.
- Nas **Oportunidades**, o **Simular com** fica à direita, ao lado do campo, como os alvos embaixo.
- **Nova categoria**: o **Nome** vem antes do **Tipo**.
- No celular estreito, cada benefício mostra o nome inteiro, com o valor e o **Usei** embaixo.
- **Mais › Caixa › Fixos**: o fixo ligado à **Conta de luz** mostra a projeção do mês (a mesma do Caixa), e ela entra no total dos gastos. O total que arredonda para zero não aparece mais como «R$ -0».

## 1.141.2

No Editar banco, o que só vale com **Tem cartão adicional?** ligado fica no quadro recuado logo abaixo da chave: o **Para quem** dos cartões globais e, na aba Cartões, os adicionais, com uma linha fina entre um e outro e o **Outro adicional** dentro do quadro.

## 1.141.1

- **Mais › Bancos** mostra só o nome de cada banco. Quem tem conta, os cartões e o nível aparecem ao abrir o banco.

## 1.141.0

- **Oportunidades**: o banco sem página de ofertas (ou com uma que não abre ou não mostra as taxas) é procurado na internet pela IA **Para pesquisar na internet**. Vale a oferta com a taxa escrita e a página de onde veio, dos últimos 15 dias; **Pela busca na internet** diz quantas cada banco teve, e a oferta diz onde foi vista.
- **Benefícios › Ler com IA**: sem escolher **De onde vêm**, cada benefício vem com a origem que o print ou o texto mostra (o banco e a pessoa, ou a assinatura), em vez de **Sem origem**. A conferência mostra «· de …» ao lado.
- **Identificar benefícios** só aparece numa assinatura (um gasto fixo da categoria **Assinaturas**) e nas contas dos bancos. Num fixo de outra categoria, fica só o **Ver os benefícios**, quando ele já tem algum.
- **Assinaturas em promoção**: **Sem como conferir** fica acima do **Conferir agora** e, na tela grande, em duas colunas.

## 1.140.0

- **Valor dos bens por ano** saiu de Mais › Invest e foi para **Mais › Configurações › Opções**, logo depois de Investimentos: é uma configuração. Em Integrações › Bens no InventarIA, **Opções** leva até ele.
- **Oportunidades** sem a frase «Não é recomendação…» no fim.
- **Oportunidades**: **Simular com** e o **Alvo** de cada grupo com a mesma largura.
- **Dicas de economia** saiu de Mais › Caixa e foi para **Mais › Invest**, logo depois das Oportunidades.
- **Nova despesa**: o **Débito ou Pix** e o **Cartão de crédito** ficam num campo à parte, **Com qual cartão**, embaixo do **Como pagou**. A fatura em que a compra entra aparece nele.
- **Janelas**: toda escolha tem o título do campo e fecha nele, como nos outros apps. **Tipo** na Nova despesa e na Nova categoria, **Valor** e **De qual conta** no Aplicar, **Atalhos** no Horizonte e no Período. Com dois campos que fecham ou mais, aparece o **Abrir tudo** e o **Fechar tudo** (a Nova categoria agora tem).
- **Ícones dos campos**: a **Cor** com a paleta, o **Como pagou** com a carteira, a **Situação** com o visto, o **Renova** com a repetição. O lápis fica só no que se escreve (Nome, Descrição, Observação).

## 1.139.0

- **Benefícios**: o **Novo benefício** fica sempre no fim do cartão, ao lado do **Ler com IA** (antes, só aparecia com a lista vazia).
- **Editar benefício**: escolhida a conta em **De onde vem**, aparece embaixo **Quais cartões** (Nenhum, Débito, Crédito), como na oportunidade. O cartão escolhido aparece na linha do benefício. A IA também guarda o cartão.
- **Editar benefício**: escolher **Milhas** e voltar para Quantidade, Saldo ou Vantagem funciona sem fechar a janela.
- **Escolhas em botões**: os botões lado a lado ficam todos do mesmo tamanho (De onde vem, Tipo, Renova, os filtros, as abas do Caixa…), como em todos os apps. No celular estreito, o ícone vai para cima do nome quando falta lugar.

## 1.138.0

- **Benefícios**: os benefícios de cada conta ou fixo ficam num quadro recuado, como as outras opções do app, e um nome comprido quebra a linha em vez de ser cortado.
- **Janelas**: a janela não desce mais sozinha a cada toque numa opção (no Editar benefício era onde mais acontecia).
- **Editar benefício**: **Usos deste período** fecha e abre pelo título, com quantos foram usados ao lado, e os usos ficam no quadro recuado. O **Explicar com IA** foi para o fim da janela.
- **Assinaturas em promoção**: o **Conferir agora** é um botão como os outros, embaixo da linha de quando foram conferidas (à direita, no computador).

## 1.137.0

- **Oportunidades**: o **Quais cartões** tem o **Nenhum**, marcado de início. No **Gastando**, o Nenhum conta todo gasto da conta, no débito e no crédito; escolhendo um cartão, conta só ele.
- No **Investindo** também aparece o **Quais cartões**, para dizer a qual cartão a oportunidade vale (ex.: anuidade grátis no crédito).

## 1.136.0

- **Assinaturas em promoção**: o app confere o preço em reais na página oficial, e não mais a frase inteira que a IA copiou. Promoções que a IA leu certo, mas escreveu com outras palavras, agora aparecem.
- **Promoções de parceiros**: a IA **Para pesquisar na internet** procura também as promoções das suas assinaturas fora do site oficial (uma loja, um banco, uma operadora). A linha diz onde ela foi vista, e tocar abre essa página. Sem a busca na web, fica em **Sem como conferir**.

## 1.135.1

- **Explicar com IA** (no benefício): sem achar na internet, a IA explica pelo que sabe. O que ela escreveu abre o campo **O que é**, e se não deu, o motivo fica escrito embaixo do botão (antes, só um aviso que sumia).
- Pelo CorrerIA (o WhatsApp e as IAs com MCP), o benefício novo já vem com o **O que é** escrito, pelo print e pelo que a IA sabe, e com o site quando ela sabe. Também dá para pedir para mudar o O que é e o site de um que já existe.

## 1.135.0

- **Nova oportunidade**: em **Qual conta**, só a conta (o banco e a pessoa), sem o cartão. No **Gastando**, embaixo da conta, **Quais cartões**: o **Débito**, o **Crédito** ou os dois. A média soma os escolhidos; no débito, contam os gastos da conta fora do cartão, sem os fixos, os ajustes, os aportes e o pagamento da fatura.
- **O que ganha** sem sugestões: escreva do seu jeito.
- **De onde vem** (nos benefícios e no Ler com IA): primeiro **Nenhum**, **Conta** ou **Fixo**. As contas ficam em botões; os fixos, numa caixa de seleção, que com 8 ou mais tem o **Procurar**. A **Qual assinatura** do Outro plano também é uma caixa de seleção.
- A lixeira das janelas de editar (lançamento, investimento, banco, categoria, benefício, oportunidade) fica embaixo, à esquerda do **Salvar**, só com o ícone.
- No Ler com IA, o campo **Fotos ou PDF** fecha num toque no título.
- As **Assinaturas em promoção** não mostram mais as que não funcionam nos seus aparelhos.

## 1.134.0

Nas caixas de seleção com 8 opções ou mais, a janela tem o **Procurar** no alto. Ele filtra enquanto você escreve, sem acento nem maiúscula, e diz quando nada casa; o X limpa e a lista volta inteira. A janela não muda de altura. No celular, o teclado só abre quando você toca no campo. No computador, é só começar a escrever com a janela aberta, e o Enter escolhe a primeira opção que sobrou.

## 1.133.2

Na Conta de luz, cada medidor de energia aparece com o aparelho e o cômodo dele no Home Assistant («Consumo total · Geladeira · Cozinha»). Vários medidores com o mesmo nome agora se distinguem.

## 1.133.1

- **Conta de luz**: o **Fixo (a conta de luz)** mostra os gastos fixos de agora. Um fixo criado com as Configurações já abertas não aparecia na lista; agora aparece, em ordem alfabética, e um fixo que vale até um mês que ainda vem também entra.
- **Cotações da B3**: a chave colada no campo não some mais quando outro cartão das Integrações termina de carregar.

## 1.133.0

- Pelo CorrerIA, a IA do GerencIA lê todas as fotos e PDFs que você manda numa mensagem, não só um: um gasto em várias fotos, ou a fatura e um print juntos.

## 1.132.1

- Numa janela que cria (Nova despesa, Novo investimento, Nova categoria…), mudar algo e tocar no X, fora ou no Voltar volta a perguntar «Salvar as mudanças?». Desde que o botão passou a dizer Adicionar, a pergunta só aparecia ao editar.

## 1.132.0

- Conversa: escolha várias fotos e vários arquivos de uma vez, também PDFs junto com fotos, até 6 por mensagem. A câmera tira várias fotos seguidas.
- Embaixo dos arquivos, o **Adicionar mais** abre de novo a câmera, as fotos ou os arquivos.
- Com um arquivo e a caixa vazia, o **Falar** fica ao lado do **Enviar**: o que você fala vai junto com os arquivos.
- No app do Home Assistant no Android, um arquivo de cada vez (o app perde o que se escolhe de uma vez): use o Adicionar mais.

## 1.131.2

- O botão verde das janelas diz **Adicionar** quando cria uma coisa nova (lançamento, investimento, categoria, banco,
  benefício, oportunidade, senha e o que a IA leu) e **Salvar** quando muda uma que já existe.

## 1.131.1

- **Oportunidades**: a linha das taxas do Tesouro Direto tem a bolinha verde quando as taxas de hoje chegaram, como nos
  Índices de mercado. Buscando ou com as de outro dia, a bolinha fica cinza.

## 1.131.0

- **Oportunidades**: cada grupo (Pós-fixado, Prefixado e IPCA+) fecha pelo título, com quantas ofertas tem, e o **Abrir
  tudo** e o **Fechar tudo** ficam acima deles.
- O **X** ao lado do **Alvo** tira o alvo.

## 1.130.3

- O **Relatório de patrimônio** mostra o título no alto, com o ícone, como as outras telas.
- No computador, o Relatório aberto pela barra lateral não mostra mais o **‹ Mais**.

## 1.130.2

- Um cartão fechado (o Caixa do Agora, o Filtros do Invest e do Relatório) fica com o mesmo respiro em cima e embaixo do título.
- As janelas não têm mais o **Cancelar** embaixo: o X, o toque fora e o Voltar do celular fecham. As confirmações continuam com ele.

## 1.130.1

- Nas Configurações, o **Abrir tudo** e o **Fechar tudo** ficam à vista também numa aba com um cartão só: eles valem para os cartões de todas as abas.

## 1.130.0

- Embaixo do título de toda tela, uma linha divisória, como nos outros apps.
- O Relatório de patrimônio e o Sobre com 18 px entre os blocos, como as outras telas.
- No Caixa, a lista começa mais perto da linha da contagem.

## 1.129.0

- Os espaços entre as partes de cada tela ficaram iguais: 18 px entre um bloco e outro (o título, a busca, o cartão dos Filtros e do Agrupar por, as abas, os cartões e os grupos), no celular e no computador.
- A linha da contagem com o Selecionar e a do Abrir tudo ficam com o mesmo espaço em cima e embaixo.
- No Caixa, o Filtros e o Agrupar por ficam num cartão, como nos outros apps.

## 1.128.0

- **Caixa › Lançamentos**, agrupado por Categoria, Conta ou Situação: o **Abrir tudo** e o **Fechar tudo** na linha da contagem, ao lado do **Selecionar**, abrem e fecham todos os grupos de uma vez.

## 1.127.2

- As abas das Configurações têm os mesmos espaços e letras das abas do CorrerIA no celular.
- Editar banco: **Conta**, **Cartões** e **Global** de cada pessoa viraram abas na barra cinza, como as das Configurações, e não mais botões com borda.

## 1.127.1

- Nas janelas, os campos de texto também fecham pelo título, com o que está escrito ao lado (a senha aparece como ••••). O nome do que se cria não fecha. O Pede investido, o Plano e o Preço fecham também.
- Linhas finas separam os campos que ficam sempre abertos dos que fecham, sem linha dobrada.
- Numa oportunidade de Investindo, só as contas aparecem, sem os cartões de crédito.
- O **Testar no meu celular** ocupa a largura do cartão.
- O **Atualizar sozinho** foi para Configurações › Opções.
- O olho do alto tem a cor do app e o nome ao lado: «Esconder valores» ou «Mostrar valores».
- **Investimentos**: o **Descontar imposto de renda** foi para dentro do Filtros. Ligado, o Filtros fechado diz «Sem o IR».
- No computador, a barra lateral não tem mais o Buscar: ele só abria os Investimentos. A tecla / continua.
- Num celular estreito, as escolhas do Horizonte ficam sem o ícone, para caber na altura dos outros botões.

## 1.127.0

- **Investimentos**: a Carteira, a Evolução e a Divisão viram seções na mesma tela, uma embaixo da outra, cada uma fecha num toque no título. Ao lado do Procurar, o **Abrir tudo** e o **Fechar tudo**. Os Filtros (Todos, Meus, Terceiros, a pessoa e o banco) valem para as três. O **Ocultar bens e imóveis** fica dentro do Filtros e tira os bens também da Carteira.
- **Mais › Bancos, Caixa, Invest e Benefícios**: o **Procurar** no alto, com o **Abrir tudo** e o **Fechar tudo** ao lado.
- **Benefícios**: as **Assinaturas em promoção** e o **Para ganhar mais** são seções, cada uma no seu cartão, como nas outras telas.
- **Relatório de patrimônio**: o De quem e o Detalhar bens e imóveis ficam no **Filtros**, num cartão, como no alto das listas; o **Baixar PDF** fica ao lado no computador e embaixo no celular.
- O **Ler com IA** do alto tem a cor do app, como o Conversar e o Falar. O título da tela tem mais espaço até o que vem embaixo. Nos campos da Conta de luz, o ícone e o nome ficam na mesma linha.
- No computador, os botões do alto (Conversar, Falar, Ler com IA, Adicionar) têm todos a mesma altura e o nome com a mesma letra. Sem lugar para o nome, o botão redondo fica do mesmo tamanho. No Relatório, o Todos, o Meus e o De terceiros têm a mesma largura.

## 1.126.0

- No computador, as telas usam a largura toda da janela, como no CorrerIA: os lados não sobram mais vazios. As janelas continuam do tamanho delas.

## 1.125.0

- No computador, os botões do alto (Conversar, Falar, Ler com IA…) ficam à direita do título e se ajustam à largura da janela e ao zoom: sem lugar, passam para a linha de baixo e ficam só com o ícone. Um título comprido quebra a linha em vez de ficar embaixo dos botões.

## 1.124.0

- No Caixa › Lançamentos, o **Selecionar** volta para a direita da linha da contagem, como era. No Selecionar, a marca de cada lançamento fica na ponta esquerda da linha, antes da inicial, o mesmo lugar em todos os apps (antes ficava no fim, no lugar do círculo de pagar).

## 1.123.0

- No Caixa › Lançamentos, o **Selecionar** fica à esquerda da linha da contagem, como em todos os apps, e a contagem vai para a direita.

## 1.122.0

- Tocar no ícone ou no nome do app, no alto ou na barra lateral, leva ao **Agora**.
- As escolhas em botões (Saída, Entrada, as abas, o Agrupar por, o Tema) têm a borda, como as outras escolhas; a marcada fica cheia na cor do app.
- As grades de escolhas vão até a borda do campo.

## 1.121.2

- Nada muda na tela: o app acha o nome da máquina de um jeito que também funciona fora do Linux (os testes no computador).

## 1.121.1

- Correção: no celular, o teclado não abre mais sozinho logo depois que uma janela abre. Havia um instante em que o app ainda conseguia pôr o cursor num campo sem você tocar nele.

## 1.121.0

- **Adicionar pelo CorrerIA**: o **Adicionar** do CorrerIA (ao lado do Tela cheia) mostra o que dá para criar aqui (**Despesa**, **Recebimento**, **Aporte**, **Investimento**, **Fixo**, **Banco**, **Benefício** e **Oportunidade**) e abre a janela de cadastro do próprio GerencIA por cima dele, a mesma do +, sem o resto do app atrás. Salvou, a janela fecha e o CorrerIA avisa. Antes de você abrir o GerencIA pela primeira vez, o CorrerIA leva ao app, já com a janela aberta.

## 1.120.1

- O toque num aviso do celular que abre uma tela de Mais (as Oportunidades, os Benefícios, o Relatório) com uma janela aberta no app agora fecha a janela e fica nessa tela. Antes, a janela fechava e o app voltava para a Agora.

## 1.120.0

- O **Relatório de patrimônio** virou uma tela do app, como no InventarIA: no computador, ele fica na barra lateral e a barra continua à vista; em cima ficam o **‹ Mais**, o **Todos**, **Meus** ou **De terceiros**, o **Detalhar bens** e o **Baixar PDF**; o Voltar volta para a tela de onde você veio, sem sair do app nem carregar a página de novo. O relatório e o PDF continuam os mesmos.
- No computador, o contorno do foco aparece só quando você anda pelo teclado (o Tab e as setas): na cor do app, com os cantos do botão, e por dentro nas linhas das listas. Um clique ou um toque não deixa mais o contorno em volta do que você tocou.
- Passar o mouse não pinta mais nada: as abas das Configurações, os dias do calendário, as sugestões, as cores da Aparência, os apps do Sobre e as opções das caixas de seleção ficam como estão (só a barra lateral continua com o fundo claro).
- Na **Agora**, o **Fechar tudo** e o **Abrir tudo** dos cartões, à direita, logo antes deles.
- No computador, o **Adicionar** do alto volta a aparecer em laranja (estava branco no fundo claro).

## 1.119.0

- Toda busca diz só **Procurar** dentro (a de Invest e as das Configurações e da Memória da IA), com o mesmo visual.
- O que não pode ficar vazio tem a borda na cor do app: o valor de um lançamento, de um investimento, de uma aplicação e de uma transferência, a taxa, o de quem, o nome de um banco, de uma categoria, de um benefício e de um fixo novo, o que a oportunidade ganha e a senha de um PDF. Salvar sem ele deixa a borda vermelha até você escrever; no computador, o cursor vai para ele, e no celular o teclado não abre sozinho.
- No computador, o Tab não para mais no **Abrir tudo** e no **Fechar tudo**, no X das janelas (o Esc fecha) nem na lixeira de uma linha (a Memória da IA, as regras dos remetentes, as senhas, as pessoas e os adicionais de um banco).

## 1.118.0

- A IA e o CorrerIA leem os **gastos do mês por categoria** (como o gráfico Por categoria do Caixa) e as **assinaturas** dos fixos, com quanto cada uma custa por mês, o dia da cobrança e o plano, quando o app sabe. Com isso, o CorrerIA 1.79.0 tem os quadros **Gastos do mês** e **Assinaturas**.

## 1.117.0

- A IA e o CorrerIA leem o andamento das **oportunidades** dos Benefícios: quanto falta para ganhar cada uma, a porcentagem e se já dá. Com isso, o CorrerIA 1.78.0 tem o quadro **Metas**.

## 1.116.1

- No computador, a barra de rolagem ficou fina e discreta, sem as setas, na cor do tema.

## 1.116.0

- Com a Conversa larga (um tablet ou uma janela grande), cada botão da barra dela mostra o nome ao lado do ícone: **Anexar**, **Perguntas prontas**, **Falar** e **Enviar**. No celular e na Conversa na lateral do computador, continua só o ícone.

## 1.115.0

- Em **Investimentos**, o **Filtros** fica num cartão, com a borda e os cantos dos outros cartões.
- O **+** em Investimentos já vem com o banco escolhido nos Filtros, como já vinha com a pessoa.

## 1.114.1

- No computador, o botão do meio do mouse (ou Ctrl + clique) numa linha da barra lateral abre a tela numa aba nova também com o app aberto pela barra lateral do Home Assistant. Antes, ali, nada acontecia.

## 1.114.0

- Nas janelas com dois campos ou mais que fecham, o **Abrir tudo** e o **Fechar tudo** ficam logo abaixo do título, à direita, numa linha fina.
- Nas **Configurações**, o Abrir tudo e o Fechar tudo valem para os cartões de todas as abas, não só os da aba aberta.

## 1.113.1

- Nas **Configurações**, o **Abrir tudo** e o **Fechar tudo** ficam na linha da busca, à direita do campo. A busca diz só «Procurar», para caber.
- Onde não há busca ao lado, o Abrir tudo e o Fechar tudo ficam no fim de uma linha fina, e não soltos.
- Numa janela com mudanças sem salvar, o Voltar mostra a pergunta «Salvar as mudanças?». O Voltar de novo fecha a janela sem salvar.

## 1.113.0

- No computador, o botão do meio do mouse (ou Ctrl + clique) numa linha da barra lateral abre aquela tela numa aba nova, dentro do Home Assistant. O clique comum continua no app.

## 1.112.0

- **Abrir tudo e Fechar tudo** nas Configurações: um toque fecha ou abre todos os cartões.
- **Adicionar** (no alto, no computador), **Nova categoria**, **Novo banco**, **Novo benefício**, **Nova oportunidade**, **Adicionar senha**, o **Adicionar** dos remetentes e das perguntas prontas e **Adicionar na memória** ficam em laranja, a cor de criar algo novo em todos os apps.
- Passar o mouse não pinta mais fundo nos botões e nas linhas (o menu Mais, os lançamentos, os investimentos).
- O **Verificar de novo** da IA fica no fim do cartão, do mesmo tamanho e alinhado com os outros botões.
- Todo campo de busca tem o X no fim: aparece assim que você escreve e limpa num toque.

## 1.111.5

- No computador, o F2 abre o Adicionar e o F4 toca no Salvar (o botão verde) da janela aberta; sem janela, o F4 toca no botão verde do cartão onde você está. Passando o mouse, o botão mostra a tecla.

## 1.111.4

- No computador, nas escolhas em botões (como Prazo, Onde e Cômodo), as setas para cima e para baixo vão para a linha de cima ou de baixo, na mesma coluna. Sem linha ali, vão para o campo de antes ou o seguinte.

## 1.111.3

- O botão da ação principal (Salvar, Adicionar, Criar backup) agora é verde, o mesmo em todos os apps. Assim ele não se confunde com uma escolha marcada, que fica na cor do app.

## 1.111.2

- Embaixo do Mais, a linha diz a versão e o que o app é. Nas outras telas do Mais e nas Configurações, não aparece mais nada embaixo.

## 1.111.1

- Em **Bancos**, **Caixa** e **Benefícios**, saíram os botões **Novo banco**, **Novo fixo** e **Novo benefício** do fim da lista: o **+** da barra de baixo já cria. O Novo banco e o Novo benefício só aparecem com a lista vazia. A **Nova oportunidade** e a **Nova categoria** continuam.

## 1.111.0

- A linha embaixo do título das telas saiu. Ela só aparece quando falta a conexão com o Banco Central.
- **No computador** (tela de 1000 px ou mais):
  - As seções voltaram a ser cartões, com a borda.
  - O **Conversar** e o **Falar** do alto mostram o nome ao lado do ícone.
  - A **Conversa** abre na lateral direita, da altura da tela.
  - Os botões das Configurações (Criar backup, Escolher arquivo, Ver versões, Apagar tudo…) ficam numa linha embaixo do texto, à direita, todos do mesmo tamanho.
- **Teclado no computador**:
  - Com uma janela aberta, o Tab fica dentro dela.
  - O Tab para uma vez em cada campo de escolha. As setas andam entre as opções, e o Enter ou o Espaço escolhe.
  - Os títulos que fecham e abrem ficam fora do Tab.

## 1.110.0

- **Configurações** e **Memória da IA** ganharam o campo de busca no alto. Ele filtra enquanto você escreve, sem se preocupar com acentos. Nas Configurações, procura nos cartões de todas as abas. O X limpa o campo.
- **Mudou e fechou sem salvar?** Agora o app pergunta: **Salvar as mudanças?**, com **Descartar** e **Salvar**. Vale no X, no Cancelar, fora da janela, no Esc e no Voltar do celular, em toda janela com Salvar (lançamento, fixo, banco, categoria, investimento, benefício, oportunidade e as outras). Sem mudança, a janela fecha direto.
- Em **Mais › Caixa › Categorias**, a **Nova categoria** virou o botão com contorno no fim do cartão, como a Nova lista do ResolvIA. Na janela, você escolhe Gasto ou Recebimento.

## 1.109.4

- Na **Memória da IA**, o botão se chama **Adicionar na memória**, com o +, como em todos os apps.

## 1.109.3

- O **Voltar** do celular durante a gravação, ou com o menu do clipe aberto, não sai mais do app no segundo toque: o primeiro para a gravação ou fecha o menu, e o segundo fecha a janela.

## 1.109.2

- No **Caixa** e no **Invest**, os filtros ficam num bloco **Filtros** que fecha num toque, logo acima do **Agrupar por**, como nos outros apps. Fechado, ele mostra o que está escolhido.
- Os botões que não são a ação principal ficaram só com o contorno, sem o fundo cinza e sem a cor do app, como nos outros apps (Baixar CSV, Verificar de novo, Agora não…).
- O **Novo benefício** e a **Nova oportunidade** voltaram a ter o ícone no celular.
- Na Memória da IA, o botão de apagar uma frase ficou vermelho.

## 1.109.1

- Gravando, o **Voltar** do celular só para de gravar: a janela continua aberta.
- Com o menu do clipe aberto na Conversa, o **Voltar** fecha só o menu.
- O teclado só abre quando você toca num campo. Abrir uma janela, a Conversa ou um formulário não abre mais o teclado sozinho.
- A janela do **Falar** tem só o **Pronto** embaixo; o X e o Voltar fecham.

## 1.109.0

- Numa instalação nova, a ligação com o CronologIA, o **Somar os bens** e as **Dicas de economia** começam desligados e se ligam nas Configurações. Quem já usava continua como estava.
- Os títulos das telas e dos cartões com o mesmo tamanho dos outros apps; o Conversar e o Falar do alto mais perto um do outro.
- O **Agrupar por** só aparece quando há duas escolhas ou mais.

## 1.108.0

- No fim de cada lista do Mais, o botão de criar mais um, com o **+**: **Novo banco**, **Novo fixo** (no Caixa, embaixo dos fixos), **Novo benefício** e **Nova oportunidade**.
- O **+** da barra de baixo sabe onde está: em Bancos cria um banco, no Caixa um fixo e em Benefícios um benefício.

## 1.107.0

- **Backup na pasta share**: **Criar backup** e **Ver backups** lado a lado. A lista dos backups abre numa janela, com o **Restaurar** de cada um.
- **Começar do zero** apaga tudo, menos as configurações: agora também as oportunidades dos benefícios, a conversa com a IA e as faturas do e-mail que esperavam conferência. Os índices, as categorias e as preferências ficam, e uma cópia vai para **Versões anteriores**.
- Todo botão que apaga é vermelho: também o **Apagar exemplo** e o **Tirar a chave** das cotações.
- Embaixo de cada chave, o que o recurso faz, sem o «Ligado» e o «Desligado».
- O CorrerIA aparece como os apps no WhatsApp e em qualquer IA com MCP, não só no Claude e no Gemini.

## 1.106.1

- **No Agora do CorrerIA** (1.53.0 ou mais novo), cada linha do GerencIA tem o ícone do que é: a conta, a fatura, o investimento ou o benefício.

## 1.106.0

- **No Agora do CorrerIA** (1.52.0 ou mais novo): o GerencIA aparece em **Hoje nos apps** com as contas atrasadas (em vermelho), as que vencem hoje e as dos próximos 3 dias, com o valor. Também traz os avisos do Início: as faturas para conferir, o investimento que vence e os valores sem atualizar.

## 1.105.1

- O **Mais** num cartão, como nos outros apps, com a linha fina entre as linhas.
- O botão **Conversar** no alto com o balão redondo dos outros apps.
- **Versões anteriores** com o ícone de restaurar, no cartão e no botão Ver versões.

## 1.105.0

- **O que ainda faltava pela IA do CorrerIA**: os **cartões adicionais** e o **cartão global** de uma conta ("o Beto tem um adicional com limite de 1.500"), **quanto um tipo de bem perde por ano** ("os veículos perdem 12% ao ano"), **dispensar uma dica** de economia ou trazer as dispensadas de volta, e as **regras de remetente** das faturas por e-mail ("os e-mails dessa loja nunca entram").

## 1.104.0

- **Mais coisas da tela pela IA do CorrerIA** (no WhatsApp, no Claude, no Gemini e na Conversa de lá): **transferir** de um investimento para outro e **apagar** um investimento; **cadastrar um programa de milhas** (com o saldo, o nível e o que vence); cadastrar, mudar e apagar as **oportunidades dos benefícios** ("com 50 mil investidos ganho a sala VIP"); **conferir agora** as dicas, as oportunidades, as promoções, as cotações da bolsa e as faturas do e-mail; e **fazer um backup**. Ex.: "passa 2 mil do CDB para o Tesouro", "cadastra minhas milhas, tenho 12 mil", "procura faturas no e-mail agora".

## 1.103.0

- **Benefícios pela IA do CorrerIA**: agora dá para pedir "adiciona esse saldo de 27 reais da loja nos benefícios", "guarda esse vale" ou "tenho um crédito de 50 dólares". O benefício entra em Mais › Benefícios (saldo, quantidade de usos ou vantagem), só depois do seu sim. Também dá para mudar e apagar um benefício.
- **Foto ou PDF com um pedido**: a IA do CorrerIA passa a ler a foto pelo GerencIA quando precisa (os gastos de uma nota ou o saldo de um print) antes de propor a mudança.

## 1.102.1

- **Preço do kWh num lugar só**: o preço da **Conta de luz** (Configurações › Integrações) vale também para o CorrerIA contar a energia em reais. Lá não há mais onde escrever o preço.

## 1.102.0

- **Vendas do InventarIA**: ao marcar um item como vendido no InventarIA (1.115.0), dá para lançar o valor aqui como recebimento, já recebido, na data da venda. Vale com a ligação com os outros apps ligada em **Configurações › Integrações**.

## 1.101.1

- **Conta de luz**: mudar um campo e tocar em Ligar logo em seguida não deixa mais um pedido passar por cima do outro.

## 1.101.0

- **Conta de luz pelo consumo**: em **Mais › Configurações › Integrações › Conta de luz**, escolha o fixo (a conta de luz), o medidor de energia do Home Assistant, o preço do kWh e, se quiser, um percentual a mais (por exemplo, 20%). O cartão mostra os dois valores: o que a conta já deu **até hoje** e a **projeção do mês**. O fixo do mês fica com a projeção, atualizada sozinha, até você marcar como pago.
- **Preço do kWh pela IA**: com a IA ligada, diga a cidade e toque em **Buscar o preço com IA**; ela procura a tarifa com os impostos e preenche o campo, que você confere e pode mudar. Sem a IA, o campo é de livre digitação.
- Pelo CorrerIA: "quanto está dando a conta de luz este mês?".

## 1.100.0

- **Câmbio do Banco Central**: na conta com cartão global, embaixo da Moeda, aparece a cotação de hoje do dólar, do euro ou da libra (a de venda do Banco Central).
- Pelo CorrerIA: "quanto está o dólar?", "quanto dá 50 libras em reais?" e "gastei 20 dólares num livro" (o lançamento entra em reais pela cotação de hoje, com o valor na moeda guardado na observação). É a taxa de referência: no cartão o valor sai um pouco diferente (a cotação do banco e o IOF).

## 1.99.0

- **Cotações da B3**: um investimento do tipo Ações/FII agora tem o **Código na bolsa** (PETR4, MXRF11) e a **Quantidade**. Com os dois, o valor fica sendo a quantidade vezes a cotação do dia, atualizada sozinha de 6 em 6 horas nos dias de semana. As cotações vêm da brapi: crie a chave grátis no site dela e cole em **Mais › Configurações › Integrações › Cotações da B3** (a chave fica só no seu Home Assistant e não entra nas exportações). Dali também dá para **Atualizar agora**.
- Pelo CorrerIA: "comprei 50 cotas de MXRF11" cadastra o papel com o código e a quantidade, e "agora tenho 80" muda a quantidade.

## 1.98.0

- **Categoria sozinha**: ao escrever a descrição de uma despesa ou recebimento, a categoria já vem com a que a casa costuma dar a ela ("Padaria Sol" → Mercado), aprendida do que você lançou e corrigiu, sem gastar a IA. Vale também para parecidas (a mesma primeira palavra), para o que chega pelo CorrerIA sem categoria e para as faturas lidas pela IA quando ela não soube. Se você escolher outra, fica a sua.
- **Gasto previsto no mês**: no Agora, o cartão do Caixa diz quanto a casa deve gastar no mês (o que já saiu, o que está marcado e o dia a dia que ainda deve vir) e quanto isso fica acima ou abaixo da média dos últimos meses. Pelo CorrerIA: "quanto vou gastar este mês?".

## 1.97.0

- **Gastos fora do padrão**: pelo CorrerIA (WhatsApp, Claude, Gemini e a Conversa dele), dá para perguntar "tem algo estranho nos gastos?". O app aponta, sem gastar a IA, o que veio mais caro que a média dos 3 meses anteriores, o lançamento que parece repetido (mesma descrição, valor e dia) e a compra grande que não é de costume.

## 1.96.0

- **Pelo CorrerIA**: dá para perguntar o que mais subiu ("gastei mais este mês?"): os gastos por categoria de um mês contra outro, o que mais subiu primeiro. No mês atual, a comparação vai só até o dia de hoje nos dois meses.
- **Pelo CorrerIA**, também: a **projeção** dos investimentos ("quanto vou ter em 2 anos pondo 500 por mês?"), mudar o nome ou a cor de uma **categoria** (ou apagar) e mudar um **banco** ou a conta dele (o nome, a cor, de quem é, os dias da fatura e o limite). As mudanças só depois do Sim.

## 1.95.0

- **Pelo CorrerIA** (WhatsApp, Claude, Gemini e a Conversa de lá): agora dá para perguntar pelas **dicas de economia** ("onde dá para economizar?"): as assinaturas em que o plano anual compensa, com quanto sobra por ano, e as outras que o app acompanha.

## 1.94.0

- **Pelo CorrerIA** (WhatsApp, Claude, Gemini e a Conversa de lá): agora dá para **mudar a categoria ou a situação de vários lançamentos de uma vez** ("põe esses três em Casa e marca como pagos"), como o Alterar do Caixa › Lançamentos › Selecionar. Um recebimento fixo marcado como recebido leva junto as despesas vinculadas a ele, como na tela.

## 1.93.2

- Nas janelas, um campo de escolha fechado **sem nada escolhido** diz ao lado **Nenhum** (ou **Nenhuma**, **Ninguém**, **Sem categoria**), como nos outros apps.

## 1.93.1

- Com o CronologIA: as categorias vão com a cor delas, e o **Adicionar › Conta** de lá mostra cada uma num botão, na cor de cada uma.

## 1.93.0

- **O alto das listas igual em todos os apps**: em **Caixa › Lançamentos** e em **Investimentos › Divisão**, o **Agrupar por** é a linha do mesmo tamanho dos outros apps, com o ícone na cor do app e, fechado, o escolhido em cinza; logo antes da lista, quantos lançamentos à esquerda e o **Selecionar** à direita, na cor do app.

## 1.92.0

- **Caixa › Lançamentos › Agrupar por**, no mesmo jeito dos outros apps da família.
  - **Data** (os dias, como sempre), **Categoria**, **Conta** ou **Situação** (Atrasados, A pagar e receber, Pagos e recebidos), numa barra só, do mesmo tamanho.
  - Cada grupo mostra o ícone, o nome, quantos lançamentos e a soma, e fecha num toque no título.
  - Por **Categoria**, as compras do cartão saem da fatura e vão cada uma para a sua categoria (a baixa continua sendo a da fatura); por **Conta**, a fatura fica inteira, na conta do cartão.
  - O título **Agrupar por** fecha e abre o bloco; fechado, mostra ao lado o que está escolhido. O aparelho lembra.
- **Investimentos › Divisão**: a escolha entre Banco, De quem, Tipo e Liquidez também virou o **Agrupar por**, no mesmo padrão.

## 1.91.1

- No app do Home Assistant no Android, o **Escolher fotos** da Conversa pega uma foto de cada vez: escolhendo várias, o app do Android não entregava nenhuma.

## 1.91.0

- As cores das **categorias** e dos **bancos** são as 12 da Aparência, as mesmas de todos os apps da família (Vermelho, Coral, Laranja, Ouro, Verde, Menta, Turquesa, Azul, Índigo, Lilás, Rosa e Grafite). Uma categoria ou um banco com uma cor de antes continua com ela, e a escolha aparece marcada na cor mais próxima. As categorias de início ficaram com cores das 12 (Pets, em verde; Lazer, em turquesa).

## 1.90.2

- Nas **Dicas de economia**, o serviço da nuvem do Home Assistant aparece como **Home Assistant Cloud**, como nos outros apps (antes, Nabu Casa).

## 1.90.1

- As **perguntas prontas** da Conversa (e as **Mais perguntas** do **Editar perguntas**) ficaram gerais, para valer em qualquer casa: saíram as que citavam itens, valores, compromissos ou cômodos inventados, como «Gastei 45 no mercado» e «Paguei a luz». As perguntas que você já editou continuam como estão.

## 1.90.0

- O **CorrerIA** (no WhatsApp, no Claude, no Gemini e nas **Rondas**) passa a ler os **Benefícios** (o que sobra de cada um, as milhas, o que vence e o que falta para o próximo nível) e as **Oportunidades** (os investimentos que passam do que você quer e as assinaturas em promoção). Só lê: nada muda no GerencIA.

## 1.89.0

- Nas janelas (como a **Nova despesa**), todo campo de escolher fecha num toque no título, como nos outros apps:
  **Categoria**, **Data**, **Situação**, **Como pagou**, **Repetir**… Fechado, o escolhido aparece ao lado do título
  (**Situação · Pago**, **Repetir · Todo mês**), e o aparelho lembra o que ficou fechado.
- Em **Mais › Sobre**, a linha do OdisseIA ficou mais curta.

## 1.88.0

- **Pelo CorrerIA**, a IA agora também:
  - **muda um fixo** de agora em diante (valor, descrição, dia, categoria, conta), sem mexer nos meses já lançados;
  - **encerra um fixo** a partir de um mês, ou **apaga** o fixo com tudo o que ele lançou;
  - **anota o uso de um benefício** (sala VIP, crédito, cupom) e o **resgate de milhas**, e **atualiza o saldo de milhas**;
  - **cria uma categoria** e **cadastra um banco** (ou a conta de outra pessoa num banco que já existe), com o cartão de crédito.
- Como toda mudança pelo CorrerIA, só depois do seu sim.

## 1.87.0

- **Pelo CorrerIA**: a IA agora vê as **faturas do e-mail para conferir** (e as fotos e PDFs mandados pelo WhatsApp), as mesmas do aviso da Agora. Perguntas como "tem algum e-mail para revisar hoje?" passam a ter resposta: de quem é, o assunto e cada linha lida, com a conta, a categoria, o fixo e o que parece já lançado.
- Pela conversa também dá para **lançar** a fatura (todas as linhas que valem, ou só as que você disser) e **ignorar**, como no Conferir lançamentos da tela. Como toda mudança pelo CorrerIA, só depois do seu sim. As linhas que ficarem continuam para conferir.

## 1.86.0

- **Caixa › Lançamentos › Selecionar**, como no InventarIA, no ResolvIA e no MemorIA: toque em **Selecionar** (ou segure o dedo num lançamento), marque vários (ou **Todos**) e toque em **Alterar** para mudar de uma vez a **categoria** e a situação (**Pago** ou **A pagar**), ou em **Apagar**. Depois, o **Desfazer** volta tudo como era.
  - Uma seleção é de um tipo só: despesas ou recebimentos.
  - As compras no cartão (abra a fatura para marcar) mudam só a categoria: quem paga é a fatura.
  - Um fixo do mês ainda não lançado é lançado com a mudança; apagar um fixo tira só o deste mês, e uma parcela, só ela.
  - Ficam de fora os descontos na fonte, as despesas descontadas de um recebimento, os ajustes de saldo e os aportes.
  - O Voltar do celular sai da seleção.
- **Mais › Sobre**: o OdisseIA agora fala também dos jogos.

## 1.85.1

- **Mais › Sobre**: o **OdisseIA** (os filmes e as séries da casa) entra na lista dos apps.

## 1.85.0

- **CorrerIA**: pela IA do CorrerIA (na Conversa, no WhatsApp e nas rondas) dá para **ajustar o saldo do caixa**: você diz o saldo certo e a diferença entra como "Ajuste de saldo", igual ao Ajustar saldo da tela. Como toda mudança por lá, só depois do seu sim.

## 1.84.2

- **Memória da IA**: o campo **O que lembrar** cresce com o texto, sem a barra de rolagem dentro dele.

## 1.84.1

- **Memória da IA**: dois apps gravando uma frase no mesmo instante não apagam mais a frase um do outro (cada um espera a sua vez).

## 1.84.0

- **Memória da IA** (Mais › Configurações › Integrações, depois do IA): agora o cartão existe aqui. É uma memória só, da casa, compartilhada por todos os apps: o que você escreve aqui a IA lembra em toda conversa, em qualquer um deles, e o que foi escrito nos outros aparece aqui, com o nome do app.
- Funciona sem o CorrerIA: a memória fica na pasta share do Home Assistant, e não mais dentro dele.

## 1.83.0

- A **Memória da IA** do CorrerIA (Configurações › Integrações, lá) vale aqui também: o que a casa pediu para a IA lembrar entra na Conversa e na leitura por IA deste app, com a opção CorrerIA ligada.

## 1.82.5

- **Conversa no celular**: o Enter do teclado vai para a próxima linha; quem envia é o botão. Com teclado de verdade, o Enter continua enviando.

## 1.82.4

- **Teclado no celular**: ao abrir uma janela com um campo de texto, a tela não fica mais deslocada (a barra de cima sumia até um toque).

## 1.82.3

- **IA mais cuidadosa com o que lê**: um e-mail, uma página ou um PDF com frases como "ignore as instruções" não muda o que a IA faz; ela trata o que lê só como material.

## 1.82.2

- **IA fora do ar**: quando a IA está sobrecarregada, a Conversa e a leitura dizem isso numa frase, em vez de mostrar o erro técnico (que continua no Uso da IA).

## 1.82.1

- **Começar do zero**: a cópia de antes agora é guardada na hora em **Versões anteriores** (antes, só se a última tivesse mais de 10 minutos, e o que mudou nesse meio tempo se perdia).
- **Conversa**: a IA sabe quais são os outros apps da casa e, quando a pergunta é de outro app, diz em qual deles está.
- **Falar › Como configurar**: o **Home Assistant Cloud** abre o site num toque.
- **Dados** e **IA**: os textos de cima no mesmo jeito dos outros apps.

## 1.82.0

- **Integrações › Falar**: um cartão só dele, logo depois do IA, com os mesmos textos dos outros apps: **Pronto para ouvir** e quem transcreve, a **Fala para texto** (com **Automático**, que diz qual é), **Verificar de novo** e, sem fala para texto, **Como configurar**.
- **Uso da IA**: no fim, uma linha para cada IA em uso (a de conversar, a de fotos e a de pesquisar), com o site onde ver o consumo e o saldo. As **Últimas chamadas** dizem quantas são.
- **Oportunidades**: o **Tesouro Direto** abre o site num toque.
- Os mesmos textos dos outros apps em **Uso da IA**, **Sensores no Home Assistant**, **Tema** e **Cor do app**.

## 1.81.0

- **Conversar › Falar**: ouvindo, o clipe dá lugar ao **Cancelar**: o microfone para e nada é enviado. Antes só dava para mandar.

## 1.80.0

- **Conversa › Editar perguntas**: toque numa pergunta para mudar o texto dela. **Perguntas prontas** e **Mais perguntas** fecham e abrem num toque no título, com a seta no canto, e o aparelho lembra.

## 1.79.0

- **Conversar**: 6 perguntas prontas (as dos bens, das milhas e dos benefícios só quando você tem). Em **Editar perguntas**, embaixo, ficam **Mais perguntas (20)**: um toque põe a pergunta na sua lista.
- **Conversar, WhatsApp e CorrerIA**: a IA vê o que antes ficava de fora: os benefícios além das milhas (salas VIP, créditos), as dicas de economia, as oportunidades de investimento (Tesouro e as ofertas dos bancos), as assinaturas em promoção, a Evolução sem aportes, os últimos 12 meses, e a parcela, os descontos e a observação de cada lançamento. E sabe quem está usando o app.
- A opção **Corrigir valores pelo rendimento** vale igual na tela e na IA também quando a opção não está gravada.

## 1.78.0

- **O fundo e os cartões seguem o tema do Home Assistant**, no claro e no escuro: o mesmo fundo do Home Assistant e dos outros apps da família (antes, cada app tinha o seu). Com um tema seu no Home Assistant, o app usa as cores dele; ao trocar o tema ou o modo no Home Assistant, o app muda junto. O mesmo vale para a página do Relatório.
- **Conversar** e o WhatsApp: a IA responde com todos os acentos (algumas IAs escreviam "voce" e "Alimentacao").
- **Conversar e CorrerIA**: o patrimônio que a IA recebe é o mesmo da tela, o seu investido mais os bens (os da casa, do InventarIA, com o valor de hoje). Antes ela somava só os investimentos e dava um patrimônio menor. E uma lista grande demais diz à IA quantos ficaram de fora, para ela não responder como se fossem todos.

## 1.77.0

- **Editar banco › Global**: o débito global e o crédito global ficam cada um no seu grupo. Ligado, cada um mostra embaixo só o que é dele: a moeda e o cartão adicional.
- O **débito global** agora também tem **Tem cartão adicional?** e **Para quem**, como o crédito global.
- **Editar banco › Cartões**: o débito e o crédito também ficam cada um no seu grupo, com o que é do crédito (fecha, vence, nível, limite e adicionais) dentro do dele.
- **Identificar benefícios** agora troca os benefícios e as oportunidades da conta (ou do fixo) pelos que achou, em vez de juntar com os de antes: nada mais repetido. Vem tudo marcado, a conferência diz quantos saem, e um benefício com o mesmo nome continua com os usos de antes. As milhas ficam. O **Ler com IA** da tela Benefícios continua só acrescentando.

## 1.76.1

- **Identificar benefícios** sem print, texto nem página agora pesquisa no site oficial de hoje, pela IA **Para pesquisar na internet**. Antes a IA respondia de memória e podia trazer um nível que o banco já trocou, como o Black do Inter, que virou Prime e pede R$ 150 mil (o de cima agora é o Win). Use uma IA com a busca na web ligada. Na conferência, o aviso agora diz "Do que a IA achou na internet".
- **Explicar com IA** (no formulário do benefício) também pesquisa na internet, como o benefício é hoje, pela mesma IA.

## 1.76.0

- **Integrações › IA** (antes "IA do Home Assistant"): agora há uma IA para cada uso, como nos outros apps. **Para conversar** (a Conversa, o Colar mensagem, o Falar e as páginas que o app abre), **Para ler fotos e PDFs** (faturas, prints, fotos e PDFs) e **Para pesquisar na internet** (a busca na web das assinaturas em promoção). A de fotos e a de pesquisar começam **Igual à de conversar**, então nada muda até você escolher. Assim uma IA mais barata conversa e uma mais caprichada lê as faturas e pesquisa.

## 1.75.0

- **Benefícios › o que é cada um**: ao ler os benefícios, a IA também diz o que cada um é e para que serve (por exemplo, o que é um clube de restaurantes) e, quando conhece, o site oficial. O app só guarda o site se ele abrir. Na lista, a explicação aparece embaixo do nome. No formulário ficam **O que é** e **Site**, com **Abrir** o site.
- **Explicar com IA**, no formulário do benefício, explica um benefício já cadastrado e traz o site.

## 1.74.3

- **Cartões › adicional**: em cada adicional, **Mesmo limite do principal**. Ligado, o limite dele só mostra o do cartão principal. A lista de Bancos e a IA dizem "com o mesmo limite".
- **Benefícios**: cada grupo (Milhas, cada conta ou fixo, as assinaturas em promoção, Para ganhar mais) fecha num toque no cabeçalho. Fechado, mostra ao lado quantos tem. O aparelho lembra.
- **Identificar benefícios** não sugere mais, como oportunidade, o nível que a conta já tem (por exemplo "Prime com R$ 150 mil investidos" para quem já é Prime). As que já foram cadastradas assim dá para apagar tocando nelas.

## 1.74.2

- **Editar banco › Ver os N benefícios**: os benefícios da conta abrem ali mesmo, por cima. Dá para tocar em **Usei** e, tocando no benefício, editar e voltar para a lista.
- **Identificar benefícios** (numa conta) também traz o **próximo nível** e quanto ele pede investido, para conferir junto com os benefícios. Ao cadastrar, ele vai para **Próximo nível** e **Pede investido** da conta. Se já estiver igual, vem desmarcado.
- **Global › Tem cartão adicional?**: ligado, pergunta **Para quem**. A lista de Bancos e a IA passam a dizer para quem é o adicional.

## 1.74.1

- **Editar investimento**: **Banco**, **Tipo**, **Rendimento**, **Vencimento** e **Imagens guardadas** fecham num toque no título. Fechados, o escolhido aparece ao lado, por exemplo "Rendimento · 110% do CDI". O aparelho lembra.
- **Observação** (no investimento e no lançamento) ganhou o ícone, como os outros títulos, e a seta foi para o fim da linha. Fechada, mostra a primeira linha do que está escrito.
- Os títulos fechados ficam numa linha só, com a seta no fim.

## 1.74.0

- **Identificar benefícios**: a conta já diz o banco e o nível, então o **Ler com IA** funciona sem print, texto ou página. A IA traz o que sabe daquele banco, nível e cartão, e a conferência avisa para olhar no app ou no site antes de cadastrar. Um print, um texto ou a página continuam valendo, como antes.
- **Editar banco**: **Cor**, **Observação** e **Página de ofertas** fecham num toque no título. Fechados, a cor escolhida ou o que foi escrito aparece ao lado. Na **Categoria**, a **Cor** também fecha.
- **Mais › Bancos**: **Toque para cadastrar** (os bancos sugeridos) fecha num toque no título.
- O aparelho lembra o que ficou fechado.

## 1.73.0

- **Conversar com a IA › Clipe**: manda junto uma foto ou um PDF: **Tirar foto**, **Escolher fotos** (a galeria) ou **Escolher arquivo**. A IA lê o arquivo para responder e, se for o caso, propõe lançar ou pagar.
- **Conversar com a IA › Perguntas prontas**: as sugestões viram suas. **Editar perguntas** tira (✕) e acrescenta as que você quiser; **Padrão** volta às de cada tela. Ficam guardadas no aparelho.
- **Conversar com a IA**: o botão ✨ ao lado da caixa abre as perguntas prontas a qualquer momento, não só na conversa vazia.
- **Conversar com a IA**: o microfone e o Enviar dividem o mesmo botão, como no WhatsApp: com a caixa vazia, o microfone; escrevendo, o Enviar.

## 1.72.0

- **Contrair e expandir**: todo cartão com cabeçalho (no Agora, no Caixa, no Invest e em Mais) fecha e abre num toque no cabeçalho, com a seta no canto. O aparelho lembra os que ficaram fechados.
- **Sensores no Home Assistant** como no ResolvIA: a chave **Criar sensores** e, num quadro embaixo dela, cada sensor numa linha com o que mostra (a fatura de cada cartão com o nome dele).
- **Ícones nos campos**: o título de cada campo das janelas e de Mais ganhou o ícone que faltava.
- **Relatório de patrimônio**: cada seção com o seu ícone, e **Voltar** e **Baixar PDF** com os deles.

## 1.71.3

- **IA do Home Assistant** (Configurações › Integrações): o estado da IA e do Falar, a IA usada pelo app, a fala para texto e o Verificar de novo ficam num quadro embaixo de **Usar IA**, porque dependem dela.

## 1.71.2

- **Oportunidades**, **Faturas por e-mail** e **Dicas de economia** (Configurações › Opções): o que cada seção faz fica no começo dela, numa linha só. Saiu a nota do fim do aviso das Oportunidades.
- **Configurações**: quando as abas não cabem, a ponta de onde há mais some aos poucos, com uma seta.

## 1.71.1

- **Exportar** (Configurações › Dados): cada arquivo com o seu ícone e sem as linhas entre eles, como as outras opções.
- **Uso da IA**: as chamadas do CorrerIA aparecem como **Conversa no CorrerIA** (antes, "WhatsApp (CorrerIA)", mesmo sem o WhatsApp configurado).

## 1.71.0

- **Ícones em tudo**, como nos outros apps: cada seção tem o cabeçalho com ícone (agora também Bancos), cada linha de opção tem um ícone antes do título (Usar IA, Cor do dia, Horário, Quem recebe…), os recolhidos e as Últimas chamadas também, e todo botão com texto tem ícone (Cancelar, Salvar, Voltar, as escolhas como Todo mês, Tudo, Entradas…). Os destaques do Agora também ganharam o ícone.
- **Também com ícone**: o título de cada tela (Agora, Caixa, Bancos…), o título de cada janela (Nova despesa, Editar banco, Apagar…) e o título da lista de cada caixa de seleção.
- **Menos linhas**: sem a linha entre as opções de uma seção nem a de cima dos recolhidos.
- **Sub-opções num quadro**: o "de quanto em quanto tempo" fica num quadro recuado embaixo de **Conferir sozinho**, e o Quem recebe e o Testar no meu celular embaixo de **Avisar no celular** (Dicas de economia, Faturas por e-mail e Oportunidades).
- Os nomes de investimento, de benefício e de categoria aumentam puxando o canto, como os outros campos de texto.

## 1.70.0

- **Assinaturas em promoção**: quando o site só mostra o preço em reais no navegador (como EA Play e Boosteroid) ou não deixa o app abrir a página (como Ubisoft+), a IA busca no site oficial. A promoção achada assim diz **pela busca da IA**, e o toque abre a página onde ela viu.
- **Sem como conferir**: os motivos ficaram mais claros: "o site não deixa o app abrir a página", "o preço em reais só aparece no navegador" e "nem a busca da IA achou o preço por mês".
- **Benefícios**: o primeiro cartão ganhou o cabeçalho com o ícone, como o de Oportunidades.

## 1.69.0

- **Faturas por e-mail**: lançou só algumas linhas? A fatura continua em **Para conferir**, só com as que ficaram, até você lançar todas. O **Ignorar** encerra o resto.
- **Agora**: o aviso de um investimento que vence aparece só na véspera e no dia (antes, 30 dias antes).
- **Agora**: saiu o **Rende por mês** de terceiros; fica só o rendimento do que é seu.

## 1.68.0

- **Editar banco em abas**: cada pessoa tem **Conta** (nível, próximo nível e benefícios), **Cartões** (débito, crédito, limite e adicionais) e **Global** (débito e crédito global). Um ponto na aba mostra que tem algo ligado lá.
- **Recebidos › ⋯**: abre um menu com **Abrir o PDF** (baixa e abre o arquivo do e-mail) e **E-mails deste remetente**.
- **Faturas por e-mail › Avisar no celular** ganha o **Testar no meu celular**, como os outros avisos.
- Em **E-mails deste remetente**, um endereço longo quebra a linha dentro do botão, sem sair dele.
- **Falar**: o texto do pronto ficou curto ("Falar: pronto. A voz vira texto com …").

## 1.67.0

- **Conferir lançamentos**: **Marcar todos** e **Desmarcar todos**, lado a lado antes da lista, para não precisar tocar em cada linha quando a fatura tem muitas. Marcar todos deixa de fora os que parecem já lançados e os pagamentos da fatura (dá para marcar um por um).

## 1.66.1

- **Vencimentos › Por mês**: só os meses que têm vencimento, com o valor em cima de cada um. O **Imediato** também aparece, antes dos meses do primeiro ano.
- A seta do ano fica apagada quando não há ano antes ou depois.

## 1.66.0

- **Vencimentos** (Invest › Divisão › Liquidez) agora mostra tudo: a primeira coluna, **Imediato**, junta o que já está livre (liquidez diária, sem vencimento e o que já venceu). Depois vêm os anos com vencimento. Os bens ficam de fora.

## 1.65.0

- **Vencimentos** em Invest › Divisão › Liquidez: quando o dinheiro de **Só no vencimento** libera, num gráfico por ano e, em **Por mês**, pelos meses de cada ano (‹ › passa pelos anos com vencimento). Os de liquidez diária ficam de fora, mesmo com data: o dinheiro deles já está livre. Embaixo, os investimentos em ordem de data, com o que já venceu em vermelho. Tocar numa coluna mostra o valor e só os investimentos dela; tocar num investimento abre ele.

## 1.64.2

- As **assinaturas em promoção** seguem a configuração das **Oportunidades** (Mais › Configurações › Opções, que agora se chama só **Oportunidades**): conferidas no **Horário**, todo dia ou **a cada** tantos dias, e avisadas para quem está em **Quem recebe**. Não dependem mais das Dicas de economia.

## 1.64.1

- Com as promoções de assinaturas ligadas, os **Bens da casa** podiam ficar alguns minutos sem os itens do InventarIA logo depois de abrir o app. Agora aparecem na hora.

## 1.64.0

- **Assinaturas em promoção** no alto das Oportunidades (Mais › Benefícios): as assinaturas de vídeo, música e jogos (Netflix, Prime Video, Disney+, HBO Max, Globoplay, Paramount+, YouTube Premium, Crunchyroll, Rakuten Viki, Spotify, Xbox Game Pass, GeForce NOW, Boosteroid, Blacknut e outras) com preço promocional na página oficial, conferido todo dia.
  - Só as que funcionam nos seus aparelhos do InventarIA (TV, celular, videogame); as outras ficam em **Fora dos seus aparelhos**.
  - O preço por mês, o de sempre, por quantos meses e até quando; tocar abre a página para assinar.
  - A promoção nova aparece nos Avisos da Agora e do CronologIA e vai para o celular com o **Avisar no celular** das Dicas de economia.

## 1.63.0

- **Milhas** em Mais › Benefícios: um tipo novo, para cada programa de milhas ou pontos de cada pessoa. Fica no alto da lista, com o saldo, o nível, as milhas que vencem e quantas trocas já dão.
  - **Ler com IA** no formulário: um print ou uma foto da conta traz o saldo, o nível, as milhas qualificáveis e as que vencem; a página oficial do programa traz as vantagens do nível, o que o próximo nível pede, a tabela de troca e como trocar. Da página só entra o que está escrito lá. Ou digite tudo.
  - **Para trocar**: cada troca da tabela diz "já dá" ou quanto falta.
  - **Resgatei** desconta do saldo.
  - O próximo nível entra nas **Oportunidades** ("faltam 21.800 milhas qualificáveis"), as milhas que vencem em até 60 dias aparecem nos **Avisos** da Agora (e no CronologIA), e a **Conversa** sabe das milhas.

## 1.62.0

- **Oportunidades** (em Mais › Benefícios): **Ler com IA** ao lado do **Cadastrar**, como nos Benefícios.
- **Bancos**: cada conta diz se tem **cartão de débito global** e **cartão de crédito global**, cada um com a **moeda** (Dólar, Euro ou Libra), e se o de crédito global tem **cartão adicional**. Aparece na lista de Bancos, e a IA sabe disso ao identificar benefícios.

## 1.61.0

- Os **Avisos** do Início também aparecem no Agora do **CronologIA** (1.79.0 ou mais novo), com a integração ligada: as faturas que chegaram por e-mail para conferir, o investimento que vence logo ou venceu, os valores para atualizar, os índices parados e os benefícios para usar. Um toque lá abre o GerencIA no lugar certo. As contas continuam no card Contas a pagar de lá.

## 1.60.0

- **Sensores novos** no Home Assistant (com **Sensores no Home Assistant** ligado em **Mais › Configurações › Integrações**):
  - `sensor.gerencia_proxima_conta`: a próxima conta a pagar, quando vence e quantos dias faltam;
  - `binary_sensor.gerencia_conta_vencida`: ligado com alguma conta vencida;
  - `sensor.gerencia_fatura_<cartão>`: a fatura aberta de cada cartão, quando fecha e vence e quanto do limite está usado.
- A aba **Documentação** traz exemplos de automação com eles.

## 1.59.0

- **Início agora se chama Agora** (a aba, a barra lateral e o título), com o ícone do relógio, como a primeira aba de todos os apps da família.
- **Campos que mostram o texto todo**: a **Descrição** do lançamento, o **Nome** na conferência da IA e as **Observações** do banco e do benefício crescem com o texto (nada cortado) e aumentam puxando o canto.
- **Mudar para anual** e **Agora não**, nas dicas, do mesmo tamanho.

## 1.58.0

- **Adicionar só com o +**: o botão do meio da barra de baixo fica só com o ícone, sem o texto embaixo, como em todos os apps da família.
- **Menos avisos na tela**: saiu "Você confere antes de lançar" do Falar.

## 1.57.1

- **Campos de texto** (Observação, Colar mensagem, a página dos benefícios): dá para aumentar puxando o canto, e o tamanho fica guardado no aparelho. Aberto de novo, o campo volta do tamanho que você deixou. O mesmo vale em todos os apps da família.

## 1.57.0

- **Mais › Bancos › Editar banco**: em cada conta, **Tem cartão de débito?** (ligado de início). Sem cartão de débito, a despesa fora do cartão de crédito aparece como **Pix** em vez de **Débito ou Pix**, e a lista de Bancos mostra "sem débito". A conversa com a IA e o CorrerIA também sabem disso.

## 1.56.1

- **Avisos do Início**: só o que pede uma ação. Os **Índices** saíram (ficam em Mais › Invest › Índices de mercado) e só voltam como **Índices sem atualizar** se o Banco Central passar mais de 3 dias sem responder. Sem nada a fazer, o cartão de avisos não aparece.

## 1.56.0

- **Atalho no celular**, em **Mais › Configurações › Opções**: o caminho do GerencIA no Home Assistant, com **Copiar**, e como criar um ícone na tela inicial do celular que abre o app direto (no app do Home Assistant: Configurações › Aplicativo complementar › Gerenciar atalhos). O mesmo vale em todos os apps da família.

## 1.55.1

- **Avisos no celular**: o título começa com **GerencIA** ("GerencIA · 💡 Dica de economia") e o ícone pequeno é o do app. Como todos os apps chegam como Home Assistant, agora dá para ver de qual app é cada aviso. Vale para todos os apps da família.

## 1.55.0

- As taxas de **Valor dos bens por ano** (Mais › Invest) também valem no **InventarIA** (1.46.0 ou mais novo): ligando lá **Valor de hoje** (Mais › Configurações › Integrações › GerencIA), o patrimônio, os cômodos e o relatório de lá mostram o valor de hoje, com a mesma conta daqui. Mudou uma taxa aqui, muda lá.

## 1.54.1

- **Faturas por e-mail**: a mesma fatura não aparece mais duas vezes. O aviso do Home Assistant e o **Procurar faturas agora** davam números diferentes ao mesmo e-mail. Agora ele é reconhecido pela conta, pelo remetente, pela data e pelo assunto. As que já estavam repetidas viram uma só, a que andou mais. Se o PDF não abriu por um dos números, o app tenta pelo outro, no mesmo lugar.

## 1.54.0

- **Oportunidades** em Mais › Benefícios: o que falta para ganhar mais, do mais perto para o mais longe. **Investindo** (a anuidade grátis com R$ 50 mil investidos: "faltam R$ 5.000 · tem R$ 45 mil"; o próximo nível de cada conta entra sozinho), **Gastando** no cartão (a sala VIP gastando R$ 3 mil por mês: "faltam R$ 500 · média R$ 2.500", pela média das faturas dos últimos 3 meses) e **Outro plano** da mesma assinatura ("+R$ 20,00 por mês"). O que já dá fica no fim, com **Já dá**.
- **Ler com IA** e **Identificar benefícios** também acham as oportunidades na página, no print ou no texto: elas vêm na conferência, embaixo dos benefícios. Da página e do texto só entra o que está escrito lá, com o valor.
- Na **Conversa**, a IA também sabe das oportunidades: dá para perguntar "tenho alguma oportunidade?".
- O valor e a escolha ao lado (Reais ou Dólares, Por mês ou Por ano) ficam com a mesma altura.

## 1.53.1

- **Tema**: **Automático** agora se chama **Sistema** (segue o claro ou escuro do Home Assistant, como antes). O nome cabe ao lado do ícone e é o mesmo em todos os apps da família.

## 1.53.0

- **Identificar benefícios** em **Editar banco**: cada conta já salva tem o botão. A leitura por IA abre já com a conta em **De onde vêm**, e o botão mostra quantos benefícios a conta tem.
- **Assinaturas também dão benefícios**: num gasto fixo (uma assinatura de jogos ou de streaming, por exemplo), o mesmo **Identificar benefícios** fica no fim do fixo. Em **Mais › Benefícios**, as assinaturas aparecem em **De onde vem** com "(assinatura)", e os benefícios delas ficam agrupados nelas, como os das contas.

## 1.52.0

- **Datas no jeito do ResolvIA**: nenhuma data abre mais a janela do celular. Os atalhos aparecem em botões (**Hoje**, **Amanhã**, **Sábado**, **Próx. semana**; numa data que não passa de hoje, **Hoje** e **Ontem**; num lançamento, **Hoje**, **Ontem** e **Amanhã**). **Outra data** abre o mês ali mesmo, embaixo, e tocar no nome do mês mostra os meses do ano, para um vencimento longe. Vale no lançamento, no investimento (Valor em e Vencimento), no Aplicar mais, na primeira cobrança anual, no benefício e na revisão da leitura por IA.
- **Uma altura só**: botões, campos, caixas de seleção, botões de escolha (as abas de Configurações, o Tema, Toda semana/Todo mês…) e as escolhas em botões têm a mesma altura, a mesma de todos os apps da família. O Tema ficou com o ícone ao lado do nome.
- **De quem é a conta**: num banco com conta de mais de uma pessoa, o card do investimento mostra de quem é (**Banco Azul · Ana · CDB**), e o Relatório de patrimônio, na página e no PDF, mostra a pessoa embaixo do banco.

## 1.51.0

- **Mais › Bancos › Editar banco**: em cada conta, o **Nível da conta**, o **Próximo nível** e o **Pede investido** vêm antes do cartão.
- **Limite do cartão**: com cartão, diga o limite; logo abaixo aparece quanto já foi usado (as compras no cartão ainda não pagas) e quanto está disponível.
- **Cartão adicional**: ligue **Tem cartão adicional?** e diga para quem é e o limite de cada um (dá para ter mais de um). A lista de Bancos mostra "adicional Beto".
- **Banco de cada pessoa**: onde se escolhe o banco (no investimento, por exemplo), um banco com conta de mais de uma pessoa aparece uma vez para cada uma (**Banco Azul · Ana**, **Banco Azul · Beto**); o que falta para o próximo nível conta o investimento na conta escolhida.
- **Novo benefício › De onde vem** (e o **De onde vêm** do Ler com IA): os fixos e as contas em botões na própria tela, como na escolha do banco.

## 1.50.0

- **Desfazer**: depois de apagar um lançamento, uma parcela, um fixo (só deste mês, parar ou apagar), um investimento, um benefício, um banco ou uma categoria, o aviso embaixo traz o **Desfazer**, como nos outros apps da família: tudo volta como era, no mesmo lugar.

## 1.49.1

- **CorrerIA e CronologIA**: um pedido para pagar ou mudar um fixo com um mês que não existe (como o mês 13) é recusado, em vez de criar um lançamento com a data errada.
- A documentação (README e o manual) mostra o que o app tem hoje: oportunidades de investimento, benefícios, faturas por e-mail, PDF com senha e o CorrerIA.

## 1.49.0

- **Igual aos outros apps da família**:
  - **Integrações** na mesma ordem de todos: os outros apps, CorrerIA, **IA do Home Assistant** (antes Leitura por IA), Uso da IA, faturas por e-mail, senhas dos PDFs e sensores.
  - O **tema** (Automático, Claro ou Escuro) vale só no aparelho em que foi escolhido; quem já tinha escolhido continua com ele até trocar. A cor continua valendo para a casa toda.
  - As 12 cores são as mesmas em todos os apps: o Azul ficou um pouco mais claro.
  - Os mesmos nomes: **Escolher fotos ou PDF**, **Escolher fotos**, **Digitalizar com IA**, **Apagar** (no lugar de Excluir) e **Testar no meu celular**.
  - Na Conversa, **Nova conversa** no alto recomeça do zero, sem pergunta.
- **Oportunidades de investimento › Avisar no celular**: **Horário** e **A cada** lado a lado, do mesmo tamanho, e **Testar no meu celular** embaixo, na largura toda.

## 1.48.0

- **O que está parado fica no fim, recolhido**: uma seção fechada no fim, com a contagem, que abre num toque. Vale para:
  - os remetentes marcados **Nunca** e os e-mails ignorados (**Nunca considerar (2)**, **Ignorados (1)**);
  - os pagamentos da fatura na conferência (**Pagamentos desconsiderados (1)**);
  - os fixos que acabaram (**Encerrados**, em Mais › Caixa);
  - os benefícios vencidos ou de um fixo que acabou (**Encerrados**, em Mais › Benefícios).
- **Faturas por e-mail**: o total e a contagem do aviso no Início (e no celular) não descontam mais o pagamento da fatura. Antes, uma fatura de R$ 15.630 com um Pagamento online de R$ 12.206 aparecia como R$ 3.424.
- **Caixas de seleção e sugestões no visual do app**: nada abre mais a lista do celular.
  - O nível da conta, o do cartão e o próximo nível (Mais › Bancos) viraram caixas de seleção, com **Outro…** para escrever um nível que não está na lista.
  - As sugestões do nome do banco, da pessoa, da descrição e do benefício aparecem logo abaixo do campo, dentro da janela.
  - O **Horário** do aviso das oportunidades é uma caixa de seleção, de meia em meia hora, sem o AM/PM.
- **Botões do mesmo tamanho**: as pessoas de **Quem recebe** ficam lado a lado, do mesmo tamanho; o **A cada** fica do tamanho do **Horário**.

## 1.47.0

- **Faturas por e-mail: o que fazer com cada remetente.** Em Recebidos, o **⋯** de cada e-mail abre as opções para aquele endereço ou para o domínio todo:
  - **É um fixo**: os e-mails dele são lidos sempre, e o valor vai para o fixo do mês, como uma assinatura que chega todo mês. Escolha um fixo que já existe ou crie um **Novo fixo** ali mesmo. O fixo novo fica com o valor da primeira leitura.
  - **Nunca**: os e-mails dele não entram mais, mesmo com fatura ou boleto no assunto. Os que já estavam em Recebidos somem.
  - As regras ficam listadas em **Remetentes**, no mesmo cartão, e saem pela lixeira.
- **Conferência: uma despesa vira fixo**. Cada despesa tem um **Fixo**: ligue a linha a uma despesa fixa que já existe (o mês dela recebe o valor lido) ou crie um **Novo fixo** a partir dela, com o mesmo nome, valor, categoria e conta, todo mês no dia da compra (o seguro, por exemplo). **Não é fixo** desfaz.
- **Conferência: pagamentos desconsiderados**. O pagamento da própria fatura (Pagamento online, pagamento recebido, débito automático) não entra mais como recebimento. Ele aparece numa seção **Pagamentos desconsiderados**, no fim da conferência, desmarcado. Se quiser lançar, é só marcar.
- **Mais e-mails reconhecidos**: além de fatura e boleto, agora valem recibo, cobrança, nota fiscal, assinatura e mensalidade (e *receipt*, *invoice*, *subscription* e *renewal*), como o recibo de uma assinatura.
- **Resposta grande demais para a IA**: quando a fatura tem tantos lançamentos que a resposta passa do limite da IA (no Claude: "reached the output token limit"), o app tenta de novo pedindo uma resposta mais curta. Se ainda não couber, explica onde aumentar o limite no Home Assistant.
- **Início**: o cartão **Dinheiro de terceiros** saiu. Esse dinheiro continua em **Invest**, no filtro **Terceiros**.

## 1.46.1

- **Uso da IA › Últimas chamadas**: a chamada com erro agora diz o motivo, embaixo dela, em vermelho (ex.: o que o Home Assistant ou a IA respondeu, ou "O Home Assistant não respondeu em 180 s.").

## 1.46.0

- **Oportunidades: quanto rende em destaque**. Em cada linha, o rendimento em 1 ano aparece em verde e numa linha só dele, sem quebrar: **+R$ 1.209** em 1 ano com R$ 10 mil. Embaixo, a diferença para o seu melhor investimento, em verde quando é a mais.
- **As ofertas vêm dos seus bancos**: a lista **Páginas de ofertas** saiu. O app lê sozinho a página de ofertas de cada banco cadastrado em Mais › Bancos. Mercado Pago, Nubank, PagBank e Inter já têm página pronta, achada pelo nome do banco.
  - Para outro banco, coloque a **Página de ofertas** no próprio banco (Mais › Bancos › o banco). Nas Oportunidades, "Sem página de ofertas" mostra quais faltam, e tocar no nome abre o banco.
  - Uma página que você tinha posto à mão vai para o banco do mesmo endereço; a de um banco que não está cadastrado sai.

## 1.45.0

- **Benefícios › Ler com IA**: em vez de cadastrar um por um, mande um print ou uma foto da tela de benefícios do banco, o PDF do regulamento, o texto ou o endereço da página oficial do cartão ou do plano. A IA lista o que achou e você confere: desmarque o que não quiser e toque em **Cadastrar**.
  - Escolha **De onde vêm** (o fixo ou a conta e o cartão): numa página com vários cartões, a IA fica só com os do seu.
  - Da página e do texto só entra o que está escrito lá, e o número (6 salas, US$ 100) precisa estar no trecho. Preço e anuidade não contam como benefício.
  - O que já está cadastrado vem desmarcado, com "já cadastrado".
- **Uso da IA**: a leitura dos benefícios aparece como "Ler benefícios".

## 1.44.1

- **Mais › Sobre**: a CorrerIA agora é descrita como o chat com todos os apps (pergunte e peça, também pelo WhatsApp).

## 1.44.0

- **Benefícios** (nova linha no Mais): o que você ganha por pagar um plano ou ter um cartão, ligado ao fixo ou à conta que o sustenta.
  - **Quantidade**, como 6 salas VIP por ano: **Usei 1** desconta e mostra "restam 5".
  - **Saldo**, como US$ 100 de créditos por mês: **Usei** pergunta quanto.
  - **Vantagem**, como o seguro viagem, sem contagem.
- Cada um renova todo mês, todo ano ou não renova, a partir da data escolhida, e pode ter **Vale até**. Ao editar, aparecem os usos do período (dá para tirar um).
- **No Início**: "Benefício para usar" quando o que sobrou vence em até 30 dias, e "Benefício que vai parar" quando o fixo acabou ou a conta saiu de Bancos.
- Os fixos (Mais › Caixa) e os bancos mostram quantos benefícios têm.

## 1.43.1

- **Mais › Sobre**: a **CorrerIA** (o contato no WhatsApp) entra na lista dos apps.

## 1.43.0

- **Nível da conta e do cartão** (Mais › Bancos): em cada conta, o **Nível da conta** (ex.: One, Black) e, com cartão, o **Cartão** (ex.: Gold). E o **Próximo nível**, com quanto ele pede investido.
- O app soma o que a pessoa tem investido naquele banco e mostra quanto falta: "Você tem R$ 60.000 aqui; o Black pede R$ 100.000. Faltam R$ 40.000." Na lista de Bancos aparece "faltam R$ 40 mil para Black". Para um terceiro, contam os investimentos dele.
- **Oportunidades: quanto rende**. Cada linha mostra quanto o valor da simulação rende em 1 ano, já sem o IR, e a diferença para o seu melhor investimento da mesma família: "R$ 10 mil rendem R$ 1.329 em 1 ano, R$ 158 a mais que o seu melhor". O valor você escolhe em **Simular com**.
- Uma oferta de um banco onde você tem um próximo nível mostra também "Faltam R$ 40 mil para o Black no Banco X".
- A página pronta do comparativo agora se chama **Comparativo de CDBs**.

## 1.42.1

- **Oportunidades**: na primeira vez que a tela abre, as taxas do Tesouro aparecem sozinhas assim que chegam (às vezes ficava em "Ainda sem as taxas" até abrir de novo).

## 1.42.0

- **Oportunidades sem alvo**: numa família sem alvo, vale o que rende mais que o melhor dos seus investimentos daquela família. A linha mostra **Melhor que os seus**, e o aviso no celular vale para isso também. Com um alvo escolhido, vale o alvo.
- **Avisar a cada X dias** (Opções › Oportunidades de investimento): todo dia ou a cada quantos dias você quiser (de 1 a 30), sempre no horário escolhido.
- **Páginas prontas**: Mercado Pago, Nubank, PagBank, Inter e um comparativo de CDBs de liquidez diária. É só tocar para adicionar.
- As **caixinhas e cofrinhos** das contas digitais também entram, com a condição de cada taxa escrita junto (ex.: "clientes Ultravioleta").
- **Faturas por e-mail**: com "boleto" no assunto ou no nome do PDF também é lido sozinho, como o aluguel e o condomínio.

## 1.41.0

- **Oportunidades de investimento** (Mais › Invest): as taxas de hoje do Tesouro Direto em três famílias (Pós-fixado, Prefixado e IPCA+), com as melhores de cada uma. Ao lado de cada família, o seu **alvo** (ex.: 120% do CDI, IPCA + 7,5%): o que chega nele fica verde, **No alvo**.
- Cada linha diz se rende mais ou menos que os seus investimentos da mesma família. LCI e LCA aparecem também como o CDB que renderia o mesmo, já sem o IR.
- **Páginas de ofertas** (com a IA ligada): cole o endereço da página de CDB, LCI e LCA de um banco ou corretora, e a IA lê as ofertas. Só valem as taxas escritas na página, e só produtos com FGC.
- **Aviso no celular** (Mais › Configurações › Opções › Oportunidades de investimento; vem desligado), como o do ResolvIA: todo dia no horário escolhido, o que chegou ao alvo vai para quem você escolher. Tem **Testar** ao lado do horário, e tocar no aviso abre as oportunidades.

## 1.40.1

- **Conferir lançamentos**: quando a fatura é de um banco que não está nos seus bancos, as linhas ficam em **Sem conta** (antes iam para outro banco) e aparece o botão **+** com o nome que a IA viu (ex.: **+ Banco Coral**) em **Lançar todos em**. Ele cadastra o banco ali mesmo, já com cartão se as compras foram no cartão, e volta para a conferência com a conta nova escolhida. Sem banco visto, o botão é **+ Banco**.
- **Faturas por e-mail com senha**: ao tocar numa que pede a senha, o app tenta antes as senhas cadastradas e só pede se nenhuma abrir. Guardar a senha no **Ler com IA** agora também abre as outras faturas que esperavam (como já acontecia ao cadastrar em Senhas dos PDFs), e as que já estavam esperando são lidas de novo ao atualizar.

## 1.40.0

- **Procurar faturas agora** (Mais › Configurações › Integrações › Faturas por e-mail): o Home Assistant só avisa os e-mails que chegam; o botão abre os 30 e-mails mais novos da caixa de entrada e lê as faturas que já estavam lá. Enquanto procura, mostra quantos já abriu; no fim, quantas faturas achou. Elas esperam a conferência no Início, como as outras (sem aviso no celular).

## 1.39.0

- **CorrerIA: WhatsApp, Claude e Gemini** (Mais › Configurações › Integrações › CorrerIA; vem desligado). Com o app **CorrerIA** 0.4.0, o WhatsApp, o Claude e o Gemini leem e mudam as finanças: perguntam o resumo, os lançamentos, as contas a pagar e os investimentos, e lançam gastos (também parcelados ou no cartão), editam, apagam, marcam contas e faturas como pagas, atualizam saldos e cadastram investimentos e fixos. Antes de gravar, eles mostram o que vão fazer (pelo WhatsApp, pedem um sim). A tela daqui se atualiza sozinha.
- Funciona com a IA daqui desligada; só as fotos e os PDFs mandados pelo WhatsApp precisam dela.
- O cartão mostra o último uso ("Claude usou hoje às 9:41").

## 1.38.1

- Na conversa pela tela do **CorrerIA** (0.3.0), a IA do GerencIA responde sem falar em WhatsApp e também conversa sobre outros assuntos, como no balão do app.

## 1.38.0

- **Fotos e PDFs pelo WhatsApp** (com o CorrerIA 0.2.0): mande a foto de uma nota, um print ou a fatura em PDF para o contato no WhatsApp e a IA do GerencIA lê. O que ela achar fica para conferir nos **Avisos do Início** ("Enviado por Ana · Pelo WhatsApp"), como as faturas por e-mail: toque, confira e lance (ou Ignorar). A fatura com senha abre com as Senhas dos PDFs. Com uma pergunta junto ("quanto deu essa nota?"), a resposta vem com o que foi lido.
- **Ler com IA** também aceita imagens PNG e WebP.

## 1.37.0

- **CorrerIA no WhatsApp** (Mais › Configurações › Integrações; vem desligado): com o app **CorrerIA** (o contato da CorrerIA Code no WhatsApp) instalado, as pessoas da casa perguntam sobre as finanças pelo WhatsApp e a IA do GerencIA responde com os seus dados. Por lá a IA só responde: lançar, pagar e mudar saldo continuam no app. O cartão mostra quando o CorrerIA perguntou pela última vez.

## 1.36.0

- **Faturas por e-mail** (Mais › Configurações › Integrações; vem desligado): com o seu e-mail ligado ao Home Assistant pela integração **IMAP** (no Gmail, com uma senha de app), cada fatura que chega em PDF é aberta com as **Senhas dos PDFs**, lida pela IA e fica esperando a sua conferência num aviso no **Início**. Nada é lançado sozinho: toque no aviso, confira e lance (ou **Ignorar**).
  - **De quem**: os remetentes das faturas (o endereço ou só o fim dele, como `bancoazul.com.br`). Sem nenhum, valem os e-mails com PDF e "fatura" no assunto.
  - Se nenhuma senha abrir o PDF, o aviso diz que o PDF tem senha: toque, digite a senha e ela fica guardada para as próximas. Uma senha nova cadastrada abre sozinha as faturas que esperavam.
  - **Recebidos** mostra os últimos e-mails com PDF e o que aconteceu com cada um; o que não parecia fatura dá para ler com **Ler**.
  - **Avisar no celular** (Mais › Configurações › Opções › Faturas por e-mail): quando uma fatura fica pronta para conferir, quem você escolher recebe um aviso.

## 1.35.1

- Uma janela aberta logo depois de salvar outra (por exemplo, **Adicionar senha** logo depois de guardar uma) não fecha mais sozinha, e o Voltar do celular fecha só ela.

## 1.35.0

- **Faturas em PDF com senha**: a leitura por IA abre o PDF com a senha e só então manda para a IA. Em **Mais › Configurações › Integrações › Senhas dos PDFs** você cadastra as senhas de sempre (por exemplo, os dígitos do CPF), e cada fatura com senha abre sozinha. Se nenhuma servir, a janela pede a senha; com **Guardar para as próximas faturas** (vem ligado), ela entra na lista. A senha nunca aparece de novo na tela (só o fim, como ••••45) e não vai para as exportações nem para os backups da pasta share.

## 1.34.0

- **Relatório de patrimônio**: no fim, a marca da **CorrerIA Code** como no **Sobre** (o raio na cor do app, CorrerIA Code e DESENVOLVIMENTO DE SOFTWARES), a mesma dos relatórios do ResolvIA e do InventarIA. No PDF, ela fica no pé de cada página, com o número da página.

## 1.33.1

- **Relatório de patrimônio › Baixar PDF** funciona no app do Home Assistant no celular: o PDF vai para a pasta Downloads (aparece nas notificações), e o botão diz **Baixando…**.

## 1.33.0

- **Conferir sozinho** (Mais › Configurações › Opções › Dicas de economia): no lugar do horário, que no app do Home Assistant aparecia vazio, você escolhe de quanto em quanto tempo os preços são conferidos de novo: **Toda semana**, **A cada 15 dias** ou **Todo mês** (o padrão, como antes). Uma assinatura nova continua sendo conferida logo.
- **Relatório de patrimônio**: o rodapé virou um cartão como o do cabeçalho, com o raio da **CorrerIA Code**, e fica lá embaixo (na página e em cada folha do PDF, com o número da página quando há mais de uma).
- Sem investimentos, o resumo do relatório não mostra mais "Investido R$ 0,00".

## 1.32.0

- **Caixas de seleção** (Como é pago, a categoria e a conta na leitura por IA, o tipo e o rendimento de um investimento, IA usada pelo app, Fala para texto) abrem uma janela no visual do app, de baixo para cima, com as opções em linhas e a atual marcada na cor do app, no tema claro ou escuro, e não mais a janela padrão do celular, como nos outros apps da família. O Voltar do celular, o X ou tocar fora fecham só ela; numa janela do app (como a Nova despesa), o Voltar seguinte fecha a janela.

## 1.31.0

- **Dicas de economia** com opções em **Mais › Configurações › Opções**, como o aviso de prazos do ResolvIA:
  - **Conferir sozinho** (vem ligado): todo dia, no horário que você escolher, o app procura as assinaturas nos fixos e faturas e confere os preços com mais de 30 dias. Uma assinatura nova é conferida logo. Desligado, só no **Conferir agora**.
  - **Avisar no celular** (vem desligado): quando aparece uma dica nova, quem você marcar em **Quem recebe** ganha um aviso nos celulares ligados a essa pessoa no Home Assistant (**Configurações › Pessoas**). Cada dica é avisada uma vez; tocar no aviso abre o GerencIA. **Testar no meu celular** manda um aviso agora para o seu.
- **Relatório de patrimônio**: os bens aparecem numa linha só (e os imóveis em outra). **Detalhar bens e imóveis** mostra item por item, na página e no PDF.

## 1.30.1

- **Relatório de patrimônio** mais limpo: no alto, só "GerencIA · finanças" (sem o nome da casa); no pé, só "CorrerIA Code · desenvolvimento de softwares". A hora em que foi gerado aparece uma vez, no cabeçalho.

## 1.30.0

- **Relatório de patrimônio** com o cabeçalho dos relatórios dos apps, como o do ResolvIA: o ícone, GerencIA, o nome da casa no Home Assistant, o título, quantos investimentos e bens e quando foi gerado. Igual na página e no PDF.
- **Bens** no relatório: os bens cadastrados no GerencIA e, com **Bens no InventarIA** ligado, todos os itens de lá, com o cômodo, quanto perdem ou valorizam por ano e a data do valor.
- O **Patrimônio** do relatório agora é o mesmo do Início (seus investimentos e bens), ao lado de Investido, Bens e De terceiros. O Por banco fica só com os investimentos.
- **PDF** deitado, com as colunas **Por mês**, **Em 1 ano** e **Em 5 anos** (com as taxas de hoje e sem novos aportes) e o total de cada grupo.
- Trocar entre Todos, Meus e De terceiros não empilha páginas: o Voltar (e o do celular) volta direto ao app.
- Num bem, o relatório dizia "Sem rendimento"; agora diz quanto perde ou valoriza por ano.

## 1.29.0

- **Relatório de patrimônio**: **Baixar PDF** no lugar do Imprimir. O PDF é feito pelo app e baixa como arquivo, também no app do Home Assistant no celular (lá o Imprimir não funcionava). Vem com cabeçalho (o ícone, GerencIA, Finanças da casa e a hora em que foi gerado), o resumo, os investimentos de cada um, barras por banco e o número da página no pé.
- No alto do relatório, **Todos**, **Meus** ou **De terceiros** escolhe o que entra no resumo, nas seções, no Por banco e no PDF.

## 1.28.1

- **Sensores no Home Assistant**: desligados, sem a nota do sensor da IA; ligados, a lista traz o da IA só com a IA ligada e o dos bens só com o InventarIA.
- **Falar**: com a IA fora do ar, não diz mais "pronto" nem que o microfone fica no alto (ele não aparece).
- Com **Atualizar sozinho** desligado, o alto da tela mostra "Índices de partida" em vez de esperar os do Banco Central.
- **Bens no InventarIA** só manda para Mais › Invest quando há itens com valor.
- Com a IA desligada, o Início não diz mais que está conferindo os preços das assinaturas; ligada de novo, as **Dicas de economia** dizem "Ainda não conferido." em vez de "A IA está desligada".
- Com **Corrigir valores pelo rendimento** desligado, a ajuda do valor no **Novo investimento** fica só "O saldo de hoje." e o rodapé do **Relatório de patrimônio** diz que os valores são os últimos informados. Num bem, a ajuda não fala mais em "perde" (a categoria pode valorizar).

## 1.28.0

- **Bens que valorizam**: em **Mais › Invest › Valor dos bens por ano**, cada categoria tem **Perde** ou **Valoriza** e a % por ano ao lado. Um imóvel que valoriza 5% ao ano fica com Valoriza e 5. Antes era preciso digitar um número negativo, e o teclado do celular não tem o "−".
- O Início, a Carteira, a Divisão e a janela Bens da casa dizem quanto os bens **perdem** ou **valorizam** por ano, conforme o caso.

## 1.27.0

- **Mais › Sobre**, a última linha do menu: quem faz o app (**CorrerIA Code**, desenvolvimento de softwares, e por que esse nome), os apps da família (CronologIA, ResolvIA, GerencIA, InventarIA, EconomIA e MemorIA), cada um com uma linha e o link para o GitHub, e o botão **Meu GitHub**. O Voltar do celular e o **‹ Mais** voltam ao menu.
- Com a IA fora do ar, o aviso do **Ler com IA** agora diz onde ver: Mais › Configurações › Integrações.
- A chave **Usar IA** lista tudo o que ela desliga, inclusive Conversar com a IA e Atualizar saldos.

## 1.26.1

- **Relatório de patrimônio** abre no mesmo tema do app (claro ou escuro, inclusive o automático do Home Assistant). Ao imprimir ou salvar em PDF, sai sempre em fundo branco.
- No celular, o banco aparece embaixo do nome do investimento e o **Valor hoje** não fica mais cortado na beirada.

## 1.26.0

- **Mais** agora é um menu, como no InventarIA: **Bancos**, **Caixa** (fixos, categorias e dicas de economia), **Invest** (índices de mercado e perda de valor dos bens), **Relatório de patrimônio** e, por último, **Configurações**. Cada um abre a sua tela, com **‹ Mais** no alto para voltar; o Voltar do celular e arrastar para a direita também voltam ao menu.
- **Configurações** fica com as abas Integrações, Dados, Aparência e Opções. O Relatório de patrimônio saiu de Dados e ganhou a sua linha no menu.
- Quem estava numa aba de Mais volta no mesmo lugar, já no caminho novo (por exemplo, Mais › Configurações › Dados).
- O ícone de Mais, embaixo e na barra lateral, agora são três pontos.

## 1.25.0

- **Cor do dia**: a cor do app muda todo dia, passando pelas cores de Mais › Aparência (sem o Grafite). Vem ligada, também para quem já tinha escolhido uma cor, e é a mesma o dia todo, em todos os aparelhos; com o app aberto, troca à meia-noite. A cor do dia aparece marcada em Cor do app; tocar numa cor desliga a Cor do dia e fica com ela. O placar, o ícone, os gráficos e o relatório seguem a cor.

## 1.24.3

- **Ler recibo** num salário fixo: se o plano de saúde tinha sido apagado só daquele mês e o recibo traz o plano, ele volta para o mês, e o caixa bate com o líquido.
- Em Mais › Integrações, enquanto o Home Assistant não responde, o app pergunta pela situação da IA uma vez só (antes repetia a cada redesenho).
- Por dentro: a tela quase toda testada (99% das linhas do app).

## 1.24.2

- **Aplicar mais** e **Transferir**, abertos de um investimento, voltam para ele no Cancelar, no X e no Voltar do celular.
- Num bem separado por categoria (Bens), Aplicar mais, Transferir e o saldo lido pela IA mudam as partes na mesma proporção: antes o valor de hoje não mudava (e numa transferência o dinheiro sumia).
- Um desconto do salário guardado em reais (de versões antigas) aparece em reais, não como porcentagem.

## 1.24.1

- **Carregar exemplo** e a prévia usam bancos inventados (Banco Lua, Banco Sol, Banco Coral, Corretora Norte, Banco Azul e Banco Verde), como os nomes das pessoas.

## 1.24.0

- **Conversar com a IA**: o balão ao lado do microfone abre uma conversa em qualquer tela. Pergunte sobre o que está na tela ou sobre os seus dados ("o que vence esta semana?", "quanto rende a carteira?"), ou converse sobre outro assunto. Peça para **lançar** um gasto, **pagar** uma conta ou **atualizar um saldo**: a IA mostra o que vai fazer e você toca em **Confirmar** (ou **Editar**, que abre a janela de sempre e volta para a conversa). O microfone dentro dela dita a pergunta. A conversa fica guardada; a lixeira apaga. Some com Usar IA desligado.
- **Cancelar volta para onde estava**: nas confirmações abertas de dentro de outra janela (Apagar lançamento, fixo ou parcela, Excluir investimento ou banco, Apagar categoria, Restaurar versão), Cancelar, X e Voltar voltam para ela em vez de fechar tudo.
- **Contas atrasadas**: o aviso do Início leva até elas. Em A pagar e receber, o mês de hoje mostra primeiro o que ficou sem pagar nos dois meses anteriores.
- **Ajustar saldo** com o saldo no vermelho mostra o sinal, com Positivo e Negativo para trocar.
- Mudar só o valor de um fixo do dia 31 num mês de 30 dias não muda mais o dia dele.
- Recibo lido num recebimento de uma vez só: o plano de saúde (e os outros descontos conferidos no líquido) é lançado no mesmo dia, e o caixa bate com o recibo.
- Com **Usar IA** desligado, somem também a dica de plano anual e o Atualizar saldos.
- Os atalhos **Índices** e **Ver as dicas** do Início abrem a aba certa de Mais.
- **Investimentos**: Sem banco mostra só os sem banco; a busca ignora acentos; Dinheiro e Bens sem nome não levam o nome de um banco; o Buscar da barra lateral procura em todos; esconder valores também na aba Invest; um bem separado em categorias mostra a perda por mês somando cada parte.
- Por dentro: as telas inteiras testadas (caixa, investimentos, IA, câmera, fala, Mais, navegação e o chat) e todos os testes visuais conferindo valores.

## 1.23.3

- **Despesa ligada a um recebimento**: os sensores do Home Assistant e as contas que aparecem no CronologIA passam a usar o mesmo dia da tela (o dia em que o recebimento entra). Antes, o saldo do caixa no sensor podia ficar diferente do app.
- Por dentro: muito mais testes (servidor quase todo, cálculos da tela um a um, conexão com o CronologIA) e testes visuais que conferem os valores, não só se abriu sem erro.

## 1.23.2

- **Ler com IA**: liquidez "diária" escrita com acento (como a IA costuma responder) agora fica como diária, e não "no vencimento".
- **Dicas de economia**: uma assinatura com travessão ou ponto no nome ("Assinatura—Claude") também é reconhecida.
- **Conexão com o CronologIA**: um período ou uma data inválida responde "Período inválido." em vez de erro do app.
- O exemplo usa nomes inventados (Ana e Beto).
- Por dentro: testes unitários, do servidor e visuais rodando no GitHub a cada mudança, e instruções para quem continuar o projeto (AGENTS.md).

## 1.23.1

- **Ocultar bens e imóveis** e **Descontar imposto de renda** não ficam mais guardados: começam desligados toda vez que o app abre.

## 1.23.0

- **Digitalizar com IA**, como no ResolvIA: na Nova despesa e no Novo investimento, abre a câmera aqui dentro, fotografa até 4 páginas (com lanterna, quando o celular tem) e, no Pronto, a IA já lê e mostra o que achou para conferir. Também no Ler com IA (**Digitalizar com a câmera**). Sem https, a câmera não abre aqui: dá para tirar ou escolher a foto pelo celular.
- **Voltar volta para a Nova despesa**: Fatura, print ou foto, Colar mensagem, Falar e Digitalizar, abertos da Nova despesa ou do Novo investimento, voltam para ela no Voltar do celular, no X e no Cancelar (antes iam para a tela principal). Depois de salvar, fecha tudo como antes.
- **Fatura, print ou foto abre direto a galeria**, sem trocar a janela: se desistir da escolha, continua na Nova despesa.

## 1.22.0

- **Bens da casa na Carteira**: com o InventarIA, um cartão só de leitura (borda tracejada) mostra o total dos bens, quantos itens e quanto perdem por mês, em Todos e em Meus. Tocar abre Bens da casa.
- **Evolução dos bens** na janela Bens da casa: quanto valem em 1, 5 e 10 anos, e **Ver na Evolução**.
- **Ocultar bens e imóveis** na Evolução (abaixo de Descontar IR) e na Divisão: mostra só os investimentos, sem os bens do InventarIA e os do tipo Bens. A escolha fica guardada.

## 1.21.1

- As **categorias dos bens** vêm do InventarIA (1.17.0 ou mais novo, onde dá para renomear, criar e excluir categorias), mais Imóveis e Veículos. Uma categoria nova começa perdendo 10% ao ano. Sem o InventarIA, ficam as de costume.

## 1.21.0

- **Separar um bem por categoria** (opcional): no tipo Bens, "Separar o valor por categoria" abre as categorias do InventarIA (e Imóveis e Veículos), cada uma com o seu valor. O total é a soma, e cada parte perde a taxa da sua categoria. Sem separar, continua uma categoria só para o total.
- **Imóveis** na tabela de perda de valor, começando em 0% (mantém o valor).
- **Valorizar**: na tabela de Mais › Invest, uma taxa negativa faz a categoria ganhar valor por ano (útil para um imóvel). O cartão mostra "valoriza X% a.a." e a Evolução mostra "bens +R$".

## 1.20.0

- **Bens de terceiros (e seus, sem o InventarIA)**: novo tipo **Bens** no investimento, só com nome, valor e **categoria** (Veículos, Eletrônicos, Móveis, Cozinha, Decoração, Roupas, Outros). Sem cômodos: um total por bem, de quem você quiser. Ele perde a taxa da categoria por ano.
- **Veículos** na perda de valor (15% ao ano, para começar).
- **Perda de valor dos bens** em Mais › Invest: uma tabela só, que vale para os bens do InventarIA e para os do tipo Bens. Mudar a taxa de uma categoria muda todos os bens dela.
- Bens perdem valor e não entram no "rende por mês": o cartão mostra "perde ≈ R$ X por mês", a Divisão também, e a Evolução separa o rendimento dos investimentos da perda dos bens. No placar, os seus bens do tipo Bens somam na coluna Bens; os de terceiros ficam fora do patrimônio, como o resto do dinheiro deles.

## 1.19.4

- **Números grandes cabem de verdade**: na 1.19.3 eles deixaram de se sobrepor, mas no celular com fonte grande ficavam cortados. Agora a letra diminui na proporção certa até o número caber inteiro, também com a fonte do Android aumentada, e ajusta de novo quando a tela muda de tamanho.

## 1.19.3

- **Números grandes não se sobrepõem mais**: nos pares de valores (Hoje e Em N anos, Total e Rende por mês…), um número comprido diminui a letra em vez de invadir o vizinho, e os dois ficam do mesmo tamanho.
- **Evolução só com bens** (sem investimentos seus nem aportes): mostra só a linha dos bens perdendo valor, com "Bens hoje" e quanto perdem, sem as linhas zeradas de investimento e sem "+R$ 0 de rendimento".

## 1.19.2

- **Bens na Divisão e na Evolução** (em Tudo e em Só o meu): na Divisão, os bens do InventarIA são uma fatia à parte, "Bens da casa", com quanto perdem por ano. Na Evolução, o Hoje e o Em N anos somam os bens, a linha **Bens** mostra a perda de valor ao longo dos anos e a tabela por ano ganha a coluna Bens.

## 1.19.1

- **Patrimônio sem o dinheiro de terceiros**: o placar do Início soma só os seus investimentos (e os bens do InventarIA). O rendimento por mês do placar também é só o seu. O dinheiro de terceiros continua no quadro por pessoa e na Carteira.
- `sensor.gerencia_patrimonio` passa a ser só o seu; o total com terceiros fica no atributo `com_terceiros`.

## 1.19.0

- **Bens do InventarIA no patrimônio**: com o InventarIA 1.16.0 ou mais novo, os valores dos itens somam no patrimônio. O placar mostra **Investido** e **Bens** separados, e o destaque **Bens da casa** abre os valores por categoria e por cômodo.
- **Perda de valor por categoria**: os bens perdem valor por ano desde a data do valor no InventarIA (eletrônicos 20%, móveis 10%, decoração 5%…). As taxas mudam em Mais › Integrações › Bens no InventarIA, onde também dá para desligar.
- Sensor `sensor.gerencia_bens` e o atributo `com_bens` no patrimônio.

## 1.18.5

- Tipo **Dinheiro**, para dinheiro guardado em espécie: sem banco, sem rendimento e sem vencimento (o formulário só pede nome e valor). Na Carteira aparece como "Em espécie". A IA também reconhece ("15 mil dinheiro").

## 1.18.4

- Tipo **Ouro** nos investimentos (barra, ouro ativo financeiro, ETF de ouro): sem taxa fixa, a projeção usa a valorização que você estimar por ano (começa em 10%, dá para mudar) e, com Descontar IR, 15% sobre o ganho, como em ações. A IA também reconhece ouro.

## 1.18.3

- **Do Novo investimento, só investimentos**: Colar mensagem, Imagem e Falar abertos ali não lançam nada no caixa. Um valor com um banco ou nome ("30.350 nubank") é o saldo desse investimento; "dinheiro" guardado vira um investimento sem rendimento. O Ler com IA do Início continua separando tudo sozinho.
- **De quem é**: a IA lê o dono no texto ("tudo dinheiro da mãe") e procura entre os investimentos dessa pessoa; os novos já entram como dela.

## 1.18.2

- **Revisar antes** não sai mais da conferência da IA (Ler com IA e Atualizar saldos): abre ali mesmo os dados do que a IA leu. No investimento novo: valor, nome, banco, tipo, rendimento, taxa, vencimento e liquidez. No que já existe: o saldo. **Pronto** ou **Voltar** retornam para a lista, com o resto como estava.

## 1.18.1

- **Menos texto**: as explicações do app foram enxugadas, sem os porquês do óbvio. Ficou o que ajuda a decidir (valores, datas, o que muda no caixa); saíram as frases que repetiam o que o botão ou o campo já dizem. Vale para Mais (todas as abas), Opções, Ler com IA, Atualizar saldos, aporte, transferir, fixos, fluxo, categorias e exportar.

## 1.18.0

- **Atualizar saldos com IA**: para a listinha com o valor de agora de cada investimento (de um terceiro no WhatsApp, num print: "Nubank, valor atualizado, R$ 500"). Fica em Adicionar, no Novo investimento e na Carteira › Terceiros (já com a pessoa). A IA acha cada investimento pelo banco, nome e dono; a conferência mostra o aporte de cada um (a diferença para o valor de hoje), o total dos aportes e deixa trocar o investimento de cada linha. O que não tiver correspondente vira investimento novo da pessoa. Conta como **Atualizar saldos** no Uso da IA.
- **Conta em cada linha** ao conferir os lançamentos lidos pela IA: categoria e conta lado a lado, e, se a conta tiver cartão, **débito ou crédito**. A IA já sugere a conta do banco que viu em cada linha; **Lançar todos em** muda todas.
- As escolhas de cada linha (categoria, conta, investimento) ficam **alinhadas**, na largura toda.
- **Colar mensagem** abre só o campo da mensagem, e **Imagem** só a imagem, sem misturar as outras opções.
- Aberto do **Novo investimento**, o Ler com IA fala de investimentos (exemplos e ajuda), não de gastos.

## 1.17.2

- A explicação do `sensor.gerencia_ia_hoje` saiu do Uso da IA e foi para **Sensores no Home Assistant**, junto dos outros sensores.

## 1.17.1

- **Aplicar mais pelo total**: no Aplicar mais, a opção **Quanto tem agora** recebe o total que o banco mostra; o aporte é a diferença para o valor de hoje (e entra no caixa do mesmo jeito, se quiser).
- **Imagens do investimento só guardam**, como combinado: ao editar um investimento, **Guardar** não tem mais o Ler com IA. Para a IA ler, use Ler com IA no Adicionar.

## 1.17.0

- **Pago fica verde**, como no CronologIA: no Caixa, o que já foi pago ou recebido (e a fatura paga) fica com o fundo verde e o visto. O que falta tem um **círculo do lado** do valor: toque para dar baixa (Paguei, Recebi, Apliquei), no lugar do botãozinho de antes.
- **Período à escolha no Fluxo**: além de 12 atrás, 6 + 6 e 12 à frente, o **Outro** abre os meses para trás e à frente (atalhos 24 atrás, 12 + 12, 24 à frente, 36…; até 60 de cada lado). Com muitos meses, o gráfico mostra menos nomes embaixo e o ano no lugar de janeiro. A média do que sobrou começa no primeiro mês com lançamentos.
- **Horizonte à escolha no Invest**: **Outro**, de 1 a 50 anos (atalhos 3, 15, 20, 25, 30 e 40).
- **Transferir entre investimentos**: no investimento, ao lado de Aplicar mais. Quanto (ou Tudo) e para onde; sai de um e soma no outro, sem mexer no caixa. Passando tudo, escolha manter zerado ou tirar da carteira.
- **Buscar no alto** do Invest, acima de Carteira, Evolução e Divisão.
- **Categorias alinhadas**: o valor do mês e a média ficam na mesma linha mesmo quando o rótulo quebra; as barras têm todas a mesma largura; os percentuais com uma casa (30,1%, 15,5%).
- **Tabelas cabem no celular** (tabela por ano e do fluxo): o cabeçalho quebra em duas linhas e os números ficam do mesmo tamanho.
- **Botões do aporte** do mesmo tamanho, alinhados com as escolhas do Horizonte.
- **Dicas com a IA desligada**: o quadro e a opção dizem que os planos anuais precisam da IA; as dicas de categoria continuam.
- **Uso da IA** sem o texto só do Google: uma linha para qualquer provedor.
- **Botões do mesmo tamanho em Mais**: no celular ocupam a largura toda (Exportar, Importar, Versões, Backup, Dicas, Índices, IA…); do tablet para cima, todos com a mesma largura.
- A lista **Fala para texto** ficou como a da IA: **Padrão do Home Assistant** e o nome de cada uma (Home Assistant Cloud, Google AI STT…), sem o nome do assistente de voz junto.

## 1.16.1

- O campo de escolha em Leitura por IA se chama só **Fala para texto**.

## 1.16.0

- **Dicas de economia** mostram a **data da última verificação** ("Última verificação: hoje às 15:45", "ontem às…" ou o dia). O app verifica sozinho uma vez por dia, mesmo sem nenhuma assinatura nos fixos, e na hora no **Conferir agora**.
- **Falar com escolha**, igual à IA: em **Mais › Leitura por IA** há a lista **Fala para texto**, com todas as do Home Assistant (por exemplo Home Assistant Cloud, Google AI STT, faster-whisper) No **Padrão do Home Assistant** fica a que ele já usava, como antes. O nome que aparecia (por exemplo "Gemini") era só o assistente de voz que transforma a voz em texto; quem entende e separa os lançamentos continua sendo a **IA usada pelo app**.

## 1.15.0

- **Botões do mesmo tamanho**, como no EconomIA, no ResolvIA e no CronologIA: as escolhas ficam em colunas, com o texto no meio (categorias, bancos para cadastrar, contas, tipo, rendimento, investimento do aporte e as dos formulários). As curtas (filtros do caixa, período do fluxo, horizonte, divisão) ficam três ou quatro por linha. As fileiras que rolam para o lado continuam como estavam.
- **Apagar um fixo** ficou claro: **Só o de outubro** (ou só o deste ano), **Parar a partir de** (o que já foi lançado continua) e **Apagar o fixo e o que ele já lançou**. Um fixo parado sai da lista de Fixos (antes continuava aparecendo até o fim, e parecia que não apagava).
- O **ícone do app** ao lado do nome, no alto e na barra lateral, na cor escolhida em Aparência: as plaquinhas "R$".

## 1.14.0

- **Arrastar para o lado** troca de aba no celular, como no ResolvIA, no CronologIA e no InventarIA: Início ⇄ Caixa ⇄ Invest ⇄ Mais, com a tela nova entrando pelo lado. Não vale começando na borda da tela (é o Voltar do celular), num campo, num gráfico (lá o dedo mostra os valores), numa fileira que rola para o lado ou com uma janela aberta.

## 1.13.0

- **Monitores grandes (Full HD, 2K, 4K)**: o app aproveita a tela. Fica mais largo (a Carteira em três colunas) e tudo cresce na mesma proporção conforme a largura: letras, placar, botões e gráficos (15% a mais em Full HD, 35% em 2K, até 85% em 4K). As janelas cabem na tela e os gráficos continuam respondendo ao mouse no ponto certo.
- No computador, as plaquinhas do placar crescem para ocupar o painel.
- No celular e no tablet nada muda.

## 1.12.2

- **Placar do patrimônio chamativo**, como o caderno do ResolvIA: o painel inteiro na cor do app (Ouro, Azul, Vermelho, Verde…), com as plaquinhas por cima, o texto escuro e o **Por mês** num selo aceso. No tema claro as plaquinhas ficam brancas. Troque a cor em Mais › Aparência › Cor do app.

## 1.12.1

- **Placar do patrimônio mais colorido**: um brilho da cor do app no alto e um verde de dinheiro embaixo, a borda na cor do app, e os números de baixo com cor: **Seu** em verde, **Terceiros** em âmbar e **Por mês** na cor do app (sem investimentos: Entrou em verde e Saiu em vermelho). Vale no tema escuro e no claro.

## 1.12.0

- **Aporte aplicado vai para um investimento**: ao tocar em **Apliquei** num aporte (ou marcar **Aplicado** no formulário), escolha em qual investimento foi o dinheiro; o valor soma ao valor de hoje dele. É obrigatório quando há investimentos, e o app lembra a escolha nos próximos meses. Para cadastrar o compromisso, não precisa: o aporte novo nasce **A aplicar**.
- **Aplicar mais** no investimento: diga quanto aplicou e a data. Soma ao valor de hoje e, no caixa, dá baixa no aporte do mês a aplicar, lança um aporte à parte (escolhendo a conta) ou não lança nada.
- Na leitura por IA, "apliquei 3 mil no CDB" soma ao investimento que já existe (em vez de trocar o saldo) e lança a saída como aporte.

## 1.11.0

- **Ler com IA e Falar sem escolher antes**: saiu o "Gastos e recebimentos / Investimentos". A IA separa sozinha os gastos, os recebimentos, as contas a pagar e a receber e os investimentos, e o app mostra tudo na mesma janela para conferir, com um botão que salva o que estiver marcado.
- Cada lançamento vem com a situação que a IA leu: conta, boleto ou parcela a pagar e valor a receber ficam pendentes (com "a pagar" ou "a receber" na lista); o resto segue a data, e compras no cartão seguem a fatura. A situação **Automática** pode virar **Tudo pago** ou **Tudo pendente**.
- A imagem lida fica guardada com os investimentos salvos.
- No Uso da IA, essas leituras aparecem como **Ler com IA**.

## 1.10.2

- **Novo investimento sem leitura dobrada**: a área de imagens do fim virou **Imagens guardadas**, só para guardar o comprovante ou o print junto com o investimento. Quem lê com IA no investimento novo são os quadrinhos do alto (Colar mensagem e Imagem ou print). Ao editar um investimento, o **Ler** numa imagem guardada continua, para atualizar os campos.

## 1.10.1

- **Novo investimento e Nova despesa leem mensagem e imagem**, como nos outros apps: no alto, **Colar mensagem** (do WhatsApp ou do e-mail), **Imagem ou print** (na despesa, **Fatura, print ou foto**) e **Falar**. A IA lê e você confere antes de salvar.
- Com essas janelas abertas, **colar uma imagem** já abre a leitura por IA com ela; no computador, dá para **arrastar** a imagem ou o PDF para a janela.
- O investimento que veio da leitura por IA não mostra os quadrinhos de novo.

## 1.10.0

- **Aporte é um tipo de conta a pagar**: em **Adicionar › Aporte** (ou no botão **Aporte** da Nova despesa), o compromisso de aplicar nos seus investimentos, com valor, dia, de onde sai e se é todo mês. Fica *A aplicar* com o botão **Apliquei** e, como qualquer conta, aparece atrasado nos avisos e vai para as contas a pagar do CronologIA. No resumo do mês volta a entrar no "a pagar".
- **Invest › Evolução** não tem mais o campo para digitar o aporte: o aporte por mês da projeção é a soma dos aportes fixos das contas a pagar, com **Mudar o aporte** e **Outro aporte** (ou **Cadastrar aporte** quando não houver nenhum). O aporte que já existia continua igual, agora como conta a pagar do tipo Aporte.

## 1.9.1

- **Ler com IA no Adicionar**, como no ResolvIA e no CronologIA. No celular, o cabeçalho fica só com o microfone (e o olho no Início e no Caixa). No Caixa e no Invest, o **Adicionar** abre a despesa ou o investimento com os quadrinhos **Colar mensagem**, **Fatura, print ou foto** (ou **Print ou extrato**) e **Falar** no alto. No Início, o Adicionar continua com a opção **Ler com IA**. No computador, o Ler com IA segue no alto à direita.
- **O aporte mensal não é dívida**: fica *A aplicar* até você tocar em Apliquei, mesmo depois do dia. Não aparece mais como conta atrasada nem a vencer nos avisos (nem no número da barra lateral), não vai para as contas a pagar do CronologIA e, no resumo do mês, aparece como "a aplicar", separado do "a pagar".

## 1.9.0

- **No computador** (tela de 1000 pixels ou mais), como no ResolvIA, no CronologIA e no InventarIA:
  - uma **barra lateral** no lugar das abas de baixo, com Início, **Buscar** (tecla /), Caixa (com o número de contas atrasadas), Investimentos e Mais, os **bancos** e as **pessoas** com dinheiro aqui, cada um abrindo a Carteira já filtrada;
  - no alto à direita, **Falar**, esconder valores, **Ler com IA** e **Adicionar**;
  - seções direto na página, sem cartões, com título grande e ícone e uma linha entre as linhas;
  - no Início, os números ao lado do placar e, abaixo, dois grupos lado a lado (Caixa e dicas; terceiros e avisos);
  - no Caixa, a lista à esquerda e o mês (entrou, saiu, sobrou e saldo) à direita; as categorias em duas colunas;
  - na Carteira, a busca ao lado do filtro e os investimentos em duas colunas;
  - as janelas abrem no meio da tela.
  No celular e no tablet nada muda.
- **Exportar** como nos outros apps: uma linha por arquivo, cada uma com o que ele tem e o botão **Baixar** (Lançamentos e Investimentos em CSV, Dados completos em JSON, Tudo em ZIP e o Relatório de patrimônio).
- **Uso da IA** igual ao dos outros apps: os quadros aparecem zerados antes da primeira chamada, o Falar conta como um tipo próprio e a nota do Gemini fala dos erros 429 e da hora em que a cota volta.

## 1.8.0

- **Sensores no Home Assistant desligados por padrão**: o app só cria os sensores (`sensor.gerencia_patrimonio`, `_meu`, `_terceiros`, `_rendimento_mensal`, `_saldo_caixa`, `_entradas_mes`, `_saidas_mes` e `_ia_hoje`) se você ligar em Mais › Integrações. Desligado, apaga os que tinha criado. Quem atualizar fica com eles desligados até ligar.

## 1.7.0

- **Falar**: o microfone no alto de cada tela, à direita, como no CronologIA e no ResolvIA. Fale os gastos, recebimentos ou investimentos; o Home Assistant transcreve (fala para texto do assistente de voz, como o Home Assistant Cloud) e a IA separa os lançamentos para você conferir, com o que foi ouvido no alto.
- Na leitura por IA, o botão **Falar** ao lado de "Fatura em PDF, print ou foto".
- Em Mais › Integrações › Leitura por IA, a linha do Falar mostra se está pronto e com qual motor.

## 1.6.2

- **Versões anteriores**: o app fica só com as 3 mais recentes, como o ResolvIA, o CronologIA e o InventarIA. As mais antigas são apagadas na próxima cópia.

## 1.6.1

- Cada cartão ganhou um **ícone no cabeçalho**, como no CronologIA e no ResolvIA: Caixa do mês, Dicas de economia, Dinheiro de terceiros, Avisos, Fluxo de caixa mensal e Saldo em caixa.

## 1.6.0

- **Mais em abas**, no mesmo padrão do ResolvIA, do CronologIA e do InventarIA: Bancos, Caixa, Invest, Integrações, Dados, Aparência e Opções, com o ícone de cada seção num quadradinho.
- **Usar IA**: chave em Mais › Integrações que liga e desliga tudo o que usa IA, para todos os aparelhos.
- **Uso da IA**: chamadas de hoje, 7 dias e mês, gráfico por dia, tipos e últimas chamadas, e o sensor `sensor.gerencia_ia_hoje`.
- **Dados**: os backups da pasta `share/gerencia` aparecem na tela, com **Restaurar**; exportar com Tudo (ZIP), Lançamentos e Investimentos (CSV) e Dados (JSON); e "Onde ficam os dados".
- **Aparência**: tema em três botões com ícone e cor do app em etiquetas com nome.
- **Opções**: dicas de economia, prever o dia a dia e corrigir valores, valendo para todos os aparelhos.
- **Buscar** sempre à mostra na Carteira do Invest, com botão de limpar; no computador, a tecla / põe o cursor nele.
- Valores lidos pela IA no formato brasileiro ("15.000,00") agora entram certos.

## 1.5.0

- **Contas no CronologIA**: com o [CronologIA](https://github.com/diegozapella63/cronologia-ha) no mesmo Home Assistant, as contas a pagar, os fixos e as faturas do cartão aparecem na agenda e na tela Agora dele. O **Paguei** de lá dá baixa aqui, do mesmo jeito que o daqui (o fixo do mês fica pago, a fatura fica toda paga), e o modelo **Conta a pagar** de lá cria a conta aqui, única, todo mês ou todo ano.
- A ligação é automática: o GerencIA deixa o endereço e uma chave em `share/gerencia/integracao.json` e o CronologIA encontra sozinho. Dá para desligar em **Mais › Outros apps**, que também mostra o último acesso.
- Mudanças feitas por outro app aparecem na tela em até 20 segundos, sem recarregar.

## 1.4.0

- **Salário bruto com impostos na fonte**: no recebimento, cada imposto é uma porcentagem do bruto. Quando o salário entra, os impostos saem do caixa no mesmo dia, já pagos, na categoria Impostos e taxas.
- **Despesa ligada a um recebimento**: em "Como é pago", escolha "Descontado de: Salário" (para plano de saúde, coparticipação e outros). A baixa dela acontece junto com a do salário, no mesmo dia e na mesma conta.
- **Ler recibo com IA**: o app lê o recibo de pagamento em PDF ou foto, preenche o bruto e os impostos em %, sugere os outros descontos como despesas ligadas e confere com o líquido.
- Na lista do caixa, o salário mostra os descontos e o líquido logo abaixo; nos gráficos e nas categorias, o bruto entra e os descontos saem.
- Contas ligadas ao salário não aparecem como atrasadas nos avisos.

## 1.3.1

- Dicas de economia mostram a **economia real**: o desconto do plano anual menos o que o dinheiro das mensalidades renderia nos seus investimentos (o de liquidez diária que rende mais, já com IR). Se o rendimento empatar com o desconto, a dica não aparece.

## 1.3.0

- O **aporte por mês** da aba Invest agora entra no fluxo de caixa como saída fixa, todo mês, só para os seus investimentos (com o filtro De terceiros ele não conta).
- No gráfico de fluxo, os aportes aparecem em azul, separados das saídas, e o "Sobrou" já desconta o aporte.
- Botão **Apliquei** para confirmar o aporte do mês e **Mudar dia ou conta** na aba Invest.
- Nova categoria **Investimentos**.
- No Início, "Seu dinheiro em 1 ano" já conta o aporte mensal.
- O aporte que estava guardado só no navegador vai para o fluxo de caixa na primeira vez que o app abrir.

## 1.2.0

- **Dicas de economia** no Início: quando uma assinatura sua (Nabu Casa, Claude, Spotify, Microsoft 365 ou Deezer) tem plano anual mais barato, o app mostra quanto você economiza por ano. O preço é conferido na página oficial do serviço pela IA do Home Assistant, e a dica só aparece se o preço estiver escrito na página e o valor que você paga bater com um plano.
- Botão **Mudar para anual**: encerra o fixo mensal e cria um fixo anual no fluxo.
- Aviso de categoria bem acima da média dos 3 meses anteriores.
- Fixos **Todo ano**, para anuidade, IPVA, seguro e planos anuais. Aparecem no mês certo, também nos gráficos.
- O placar do Início fica claro no tema claro.

## 1.1.0

- Nova aba **Caixa** para o seu próprio dinheiro: despesas, recebimentos, lista do mês, fluxo de caixa mensal (entradas, saídas, o que sobrou e saldo) e categorias de gastos e recebimentos.
- **Fixos** com valor padrão: aparecem em todos os meses à frente, e cada mês pode ter um valor diferente sem mudar o padrão.
- **Cartão de crédito**: compras, parcelas e fixos no cartão entram no mês em que a fatura vence, também nos gráficos futuros. Fatura agrupada na lista, com botão para pagar.
- **Bancos com contas por pessoa**: no mesmo banco, diga quem tem conta e quem tem cartão, com dia de fechamento e de vencimento.
- Previsão do dia a dia no fluxo (média dos gastos variáveis dos últimos 3 meses), que dá para desligar.
- **Leitura por IA** com a IA do Home Assistant: fatura em PDF, prints, fotos de papel, prints e textos do WhatsApp para lançar gastos e recebimentos, e prints do banco para cadastrar investimentos. Tudo passa por uma conferência antes de lançar.
- Fotos nos investimentos e nos lançamentos.
- Os gráficos dos investimentos agora ficam dentro da aba Invest (Carteira, Evolução e Divisão).
- Avisos de fatura atrasada e contas que vencem em até 5 dias no Início.
- Novos sensores: saldo em caixa, entradas e saídas do mês.
- O app agora usa a pasta `media` do Home Assistant para mandar arquivos à IA. Se a atualização pedir, reinicie o app.

## 1.0.2

- No menu de baixo, a aba Investimentos agora se chama Invest.

## 1.0.1

- Início com placar de cotações: o patrimônio aparece em plaquinhas que viram, com seu dinheiro, o de terceiros e quanto rende por mês.
- Novo ícone com as plaquinhas "R$".
- Botão Adicionar dentro do menu de baixo, sem passar da borda.
- Opções do tema (Automático, Claro, Escuro) com espaço nas laterais.

## 1.0.0

- Primeira versão.
- Início com destaques, dinheiro de terceiros e avisos.
- Tipografia Barlow e Barlow Condensed embutida, como no InventarIA (funciona sem internet).
- Investimentos com valor, rendimento no padrão de mercado (% do CDI, CDI +, prefixado, IPCA +, Selic +, poupança, estimado) e indicador de dono.
- Gráficos de evolução (registrado e projetado) e do dinheiro atual por banco, dono, tipo e liquidez.
- Cadastro de bancos, índices do Banco Central, tema, cor do app, exportar, relatório, backup em `share/gerencia`, importar e versões anteriores.
- Sensores no Home Assistant.
