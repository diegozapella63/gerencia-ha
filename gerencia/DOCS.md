# GerencIA

Seu dinheiro dentro do Home Assistant: o caixa do dia a dia (o que entra, o que sai, fixos, parcelas e faturas de cartão) e os investimentos (quanto você tem, onde está, de quem é e quanto vai ter daqui a alguns anos).

## Instalar

1. No Home Assistant, abra **Configurações › Aplicativos › Loja de aplicativos**, toque no menu **⋮ › Repositórios** e cole `https://github.com/diegozapella63/gerencia-ha`.
2. Abra **GerencIA**, toque em **Instalar**, depois em **Iniciar**, e ligue **Mostrar na barra lateral**.

O app abre pela barra lateral. Quem já está logado no Home Assistant usa direto, sem outra senha, e o app cumprimenta pelo nome.

**Menu do lado**: no computador, o botão ao lado do nome do app recolhe o menu, e a tela ganha a largura. Ficam os ícones, com o número vermelho no canto; passe o mouse para ver o nome da tela. O mesmo botão abre de novo, e o aparelho lembra.

Numa instalação nova, o que vai além do básico começa desligado e se liga em **Mais › Configurações**: a ligação com o **CronologIA**, o **Somar os bens** do InventarIA, as **Dicas de economia** e as **Oportunidades** de investimento. Quem já usava continua como estava.

Na primeira vez, a Agora mostra **Vamos começar**: cadastrar o salário e os gastos fixos, um investimento, ler uma fatura ou um print com IA, importar um backup ou **ver com dados de exemplo** (depois, **Apagar exemplo** tira tudo).

## Telas

- **Agora** (a primeira aba): o placar com plaquinhas que viram, como num painel de cotações (patrimônio, ou o saldo em caixa se ainda não houver investimentos). O patrimônio é só o seu: seus investimentos e os bens do InventarIA; o dinheiro de terceiros fica de fora. O placar fica na cor do app (Mais › Configurações › Aparência › Cor do app, ou a Cor do dia), com as plaquinhas escuras no tema escuro e brancas no tema claro. Logo embaixo do placar (no computador, ao lado dele) ficam o **Procurar**, com o **Abrir tudo** e o **Fechar tudo** à direita, e o **Resumo** com os destaques dos investimentos. O **Procurar** acha os lançamentos de todos os meses (pela descrição, categoria, conta, valor ou observação, os mais novos primeiro, até 30) e os investimentos (pelo nome, banco, tipo ou dono); um toque abre o lançamento ou o investimento, e o X limpa a busca. Embaixo vêm os cartões, na **Ordem dos cartões** da casa. O **Fim do mês** diz como o mês vai fechar: **Vai sobrar** (em verde) ou **Vai faltar** (em vermelho) e quanto, com o que entra e o que sai em barras (cheio o que já aconteceu, claro o que ainda vem e listrado o dia a dia que ainda deve vir, pela média dos últimos meses; as compras no cartão contam no mês da fatura). Se o caixa fica negativo em algum dia do mês, mesmo que o mês feche no azul, uma linha em vermelho diz quando: **O caixa fica negativo em 20/12** (a frase do Saldo em caixa dos Gráficos). O **Caixa do mês** mostra, em números grandes, o que entrou e o que saiu (com o que ainda falta receber e pagar embaixo) e o que sobrou, num quadro verde, ou vermelho se ficou negativo, com o previsto para o fim do mês; fechado, o que sobrou aparece ao lado do nome. Depois vêm as dicas de economia e os avisos (no Resumo, o **Rende por mês** é só o do que é seu; o de terceiros fica nos Investimentos, no filtro De terceiros). Os avisos são só o que pede uma ação (contas e faturas atrasadas, as que vencem hoje ou em até 5 dias, os dias sem horas, faturas por e-mail para conferir, os investimentos que vencem amanhã ou hoje, valores desatualizados e os índices só quando estão parados há mais de 3 dias). A categoria que chegou a 90% do **Limite por mês** também aparece, com quanto já foi. Sem nada a fazer, o cartão de avisos não aparece. O **número em vermelho** ao lado do Agora, no menu e na barra de baixo, é quanto espera uma ação sua: cada conta vencida ou de hoje, cada dia sem horas e cada aviso por conferir. O que vence nos próximos dias, a categoria perto do limite e o que está num cartão escondido não contam; a promoção, as milhas e o benefício para usar contam até você abrir os Benefícios.
- **Caixa**: seu próprio dinheiro, mês a mês, em três abas (iguais às das Configurações).
  - *Lançamentos*: o mês escolhido dia a dia, com filtro Tudo, Entradas, Saídas e A pagar e receber (no mês de hoje, o que ficou sem pagar nos dois meses anteriores aparece primeiro; é para onde leva o aviso de contas atrasadas). Compras no cartão aparecem juntas na fatura, no dia em que ela vence. Como no CronologIA, o que já foi pago ou recebido fica **verde, com o visto**; o que falta tem um **círculo do lado**: toque nele para dar baixa (Paguei, Recebi, Apliquei).
    **Agrupar por** (embaixo dos filtros): **Data** (os dias, como sempre), **Categoria** (as compras do cartão saem da fatura, cada uma na sua categoria), **Conta** (a fatura inteira, na conta do cartão), **Situação** (Atrasados, A pagar e receber, Pagos e recebidos) ou **Nenhum** (a lista toda num grupo só, **Lançamentos**, com a data em cada linha). Cada grupo mostra quantos e a soma e fecha num toque no título (o **Abrir tudo** e o **Fechar tudo** ficam ao lado do **Procurar**, também no Nenhum); o título **Agrupar por** fecha o bloco e mostra ao lado o escolhido. O aparelho lembra.
    O **Procurar** e o **Filtros** vêm primeiro, no alto; embaixo, o mês (‹ ›), o Entrou, Saiu e Sobrou e o saldo, e depois a lista (no computador, o mês fica à direita da lista, parado ao rolar). O **Procurar** acha no mês os lançamentos pela descrição, pela categoria, pela conta ou pelo valor; o X limpa.
  - *Fluxo*: entradas e saídas por mês, o que sobrou e o saldo em caixa, com o **Último ano**, **Meio a meio** (6 meses para trás e 6 à frente), o **Próximo ano** ou **Outro** (por exemplo 24 meses atrás, 12 + 12 meses ou o número de meses que quiser, até 60 de cada lado, no campo **Meses**, com o para trás e o à frente lado a lado). A média do que sobrou começa no primeiro mês com lançamentos. Cada gráfico e a **Tabela por mês** (que começa fechada) fecham pelo título, com o **Abrir tudo** e o **Fechar tudo** em cima.
  - *Categorias*: para onde foi o dinheiro (gastos) e de onde veio (recebimentos). O período fica em botões no **Filtros**, como no Fluxo: **Mês atual** (de início), **Mês passado**, **12 meses** e **Outro**, que abre os meses do ano para escolher um. Num mês só, cada categoria vem com a média dos 3 meses antes; com 12 meses, com quanto dá por mês. A categoria com **Limite por mês** mostra o gasto e, embaixo, o limite (**de R$ 800**), e a barra é a do limite. Passou, a barra fica vermelha e a linha diz quanto (**R$ 52 acima**).
- **Adicionar**: na Agora, escolha despesa, recebimento, aporte, ler com IA, investimento ou atualizar saldos. No Caixa, o botão abre direto a Nova despesa (com o filtro Entradas, o Novo recebimento); no Invest, o Novo investimento. O botão do alto se chama sempre **Adicionar**, em toda tela; passando o mouse, ele diz o que cria (**Novo banco**, **Nova categoria**…). Um lançamento avulso ou um investimento aberto tem **Duplicar**, que abre uma cópia para salvar como novo. Nas janelas que criam ou editam, o nome (a **Descrição** de um lançamento, **O que ganha** de uma oportunidade) é o primeiro campo e fica sempre aberto; os outros fecham num toque no título. Toda janela que cria (o lançamento, o investimento, a categoria, o banco, a oportunidade, o benefício e as horas) tem, à esquerda do **Adicionar**, o **Adicionar e abrir outro** (no lançamento, **Adicionar e lançar outro**): ele grava e deixa a janela aberta, limpa, com o que costuma se repetir (a conta, o tipo, o banco, as pessoas, o dia), e avisa «Adicionado. Pode adicionar o próximo.». Ao editar e no Duplicar, ele não aparece. Os botões têm sempre o ícone; num celular estreito, o nome que não cabe vai para a segunda linha.
- **Invest**: o **Procurar** fica no alto, com o **Abrir tudo** e o **Fechar tudo** ao lado, e embaixo o **Filtros** (**De quem**: Todos, Meus ou De terceiros, com quantos há de cada um e as pessoas; **Banco**; e as chaves Ocultar bens e imóveis e Descontar IR, lado a lado no computador), que vale para as seções da tela, uma embaixo da outra, cada uma fechando num toque no título: *Carteira* (a lista, com o **Agrupar por** no cartão do Filtros: **Banco**, **De quem**, **Vencimento** (Venceu, Este mês, Mês que vem, Nos próximos 12 meses, Mais tarde e Sem vencimento) ou **Nenhum** (a Carteira toda num grupo só, **Investimentos**); cada grupo mostra quantos e a soma, fecha num toque, e o **Abrir tudo** fica no título da Carteira), *Evolução* (no alto, quanto o patrimônio **subiu** (verde) ou **caiu** (vermelho) em 12 meses, a mesma frase dos Gráficos, pelo Todos, Meus ou De terceiros, sem ela com um banco ou uma pessoa no Filtros; o **Horizonte** num cartão, como o Filtros: 1, 2, 5 ou 10 anos, ou **Outro**, de 1 a 50 anos; embaixo, o registrado e a projeção, com o aporte por mês, o IR e o valor em dinheiro de hoje), *Aporte por mês* (o aporte das contas a pagar do tipo Aporte e o gráfico de barras dos aportes de cada mês, com **Mudar o aporte** e **Outro aporte**) e *Divisão* (**Agrupar por** banco, de quem, tipo ou liquidez, num cartão no alto). Na liquidez, **Vencimentos** mostra quando o dinheiro libera, com o valor de hoje: **Por ano**, a coluna **Imediato** (liquidez diária, mesmo com data, sem vencimento ou já vencido) e quanto vence em cada ano; **Por mês**, os meses com vencimento de um ano, com o Imediato antes dos do primeiro ano (‹ › passa pelos outros anos com vencimento). Os bens ficam de fora e os investimentos em ordem de data; tocar numa coluna mostra o valor dela e só os investimentos dela, e tocar num investimento abre ele.
- **Transferir entre investimentos**: abra um investimento e toque em **Transferir**. Escolha quanto (ou **Tudo**) e para qual investimento: o valor sai de um e soma no outro, sem mexer no caixa. Se passar tudo, dá para manter o investimento zerado na carteira ou tirá-lo.
- O **olho** no alto esconde os valores na Agora, no Caixa e no Invest (cada aparelho lembra a escolha).
- Na Agora, os cartões fecham num toque no título; **Fechar tudo** e **Abrir tudo**, à direita do **Procurar**, fecham ou abrem todos de uma vez.
- **Ordem dos cartões**, no fim da Agora (1.177.0): a mesma janela dos Gráficos, para os cartões de baixo (as Horas, o Fim do mês, o Caixa do mês, as Dicas de economia e os Avisos). Arraste pela alça para mudar a ordem; a chave **Mostrar** tira o cartão da Agora; **Voltar à ordem de sempre**, embaixo, volta só a ordem. O placar, o **Procurar** e o **Resumo** ficam sempre no alto. A ordem vale para todos da casa, no celular e no computador; no computador, os cartões ficam em linhas de dois, e os Avisos e o que fica sozinho numa linha usam a largura toda.
- No celular, **arrastar para o lado** troca de aba: Agora ⇄ Caixa ⇄ Invest ⇄ Mais (não vale começando na borda da tela, num gráfico ou numa fileira que rola para o lado). Numa tela de Mais, arrastar para a direita volta ao menu.
- **Mais** é um menu, como no InventarIA: cada linha abre a sua tela, com **‹ Mais** no alto para voltar (o Voltar do celular também volta ao menu).
  - **Bancos**: bancos, quem tem conta em cada um, quem tem cartão de débito e de crédito (também os globais, com a moeda) e o nível da conta e do cartão.
  - **Fixos**: os recebimentos e os gastos de todo mês, cada um num cartão (os de uma vez por ano num cartão à parte).
  - **Categorias**: o nome e a cor de cada categoria (as 12 cores com o nome, como na Aparência), com os gastos e os recebimentos em cartões separados. O **+** de baixo (ou o Adicionar do alto) cria uma nova. O **Salário** é fixo: muda só a cor, e só ele tem os **Descontos na fonte**. Nas de gasto, o **Limite por mês** (opcional) é quanto você quer gastar por mês: quando os gastos chegam a 90%, o Agora avisa. Vazio, a categoria fica sem limite.
  - **Índices e oportunidades**: o CDI e a Selic, onde investir e como economizar.
  - **Benefícios**: salas VIP, créditos e vantagens dos seus planos e cartões, com o que resta e quando renova, e as oportunidades: o que falta para ganhar mais (a IA e o CorrerIA também leem quanto falta para cada uma).
  - **Gráficos**: o resumo do mês e do patrimônio, os gráficos que pedem uma ação (cada um com o sinal: vermelho, verde ou sem cor) e os do Caixa e dos Investimentos numa tela só (veja abaixo).
  - **Relatório**, em três abas: **Patrimônio** (investimentos e bens por dono, e investimentos por banco), **Financeiro** (os mesmos gráficos da tela Gráficos) e **Benefícios e oportunidades** (os benefícios com o que resta, as milhas, o que falta para ganhar mais, as ofertas de investimento, as assinaturas em promoção e as dicas de economia, com **Tudo**, **Benefícios** ou **Oportunidades** no alto). Cada aba tem o botão **Baixar PDF** e, no fim, a **Ordem dos cartões**.
  - **Configurações**, em abas:
    - *Integrações*, nesta ordem (a mesma dos outros apps): integrações com outros apps (o CronologIA, o InventarIA e o OdisseIA), bens no InventarIA, CorrerIA (WhatsApp e qualquer IA com MCP), **IA** (com a chave **Usar IA** e a IA de cada uso), uso da IA, faturas por e-mail, senhas dos PDFs e sensores no Home Assistant.
    - *Dados*: exportar, backup na pasta share (com os backups da pasta, o Restaurar e o **Criar backup sozinho**), importar, versões anteriores, onde ficam os dados e começar do zero.
    - *Aparência*: tema e cor do app. O tema (Sistema, Claro ou Escuro) vale só no aparelho em que foi escolhido; o fundo e os cartões são os do tema do Home Assistant, os mesmos dos outros apps; a cor vale para a casa toda. As 12 cores são as mesmas dos outros apps da família. Com **Cor do dia** (ligada por padrão), a cor muda todo dia, passando pelas cores do app em ordem (sem o Grafite): a mesma o dia todo e em todos os aparelhos, e com o app aberto ela troca à meia-noite. A cor do dia fica marcada; tocar numa cor desliga a Cor do dia e fica com ela, e ligar de novo volta para a do dia.
    - *Opções*: dicas de economia na Agora, conferir as dicas sozinho e avisar no celular, prever o dia a dia no fluxo, corrigir valores pelo rendimento, quanto cada categoria de bem perde ou valoriza por ano e os avisos no celular: das oportunidades de investimento, das contas e dos investimentos que vencem. Valem para todos os aparelhos.
  - **Sobre**, por último: quem faz o app (**CorrerIA Code**), as **Novidades da versão** (o que mudou nesta e, em **Versões anteriores**, nas cinco de antes), os apps da família, cada um com uma linha e o link para o GitHub, e **Meu GitHub**.
- As **caixas de seleção** (como **Descontado de** ou **Para conversar**) abrem uma janela de baixo para cima com as opções; a atual vem marcada. O Voltar do celular, o **X** ou tocar fora fecham sem mudar nada. No computador, a janela abre no meio da tela, e dá para escolher com as setas e Enter.

**Atalhos no computador**: o **F2** abre o Adicionar; o **F4** toca no botão verde (o **Salvar**, o **Adicionar**) da janela aberta ou, sem janela, no do cartão onde você está. Passando o mouse no botão, ele mostra a tecla. O **F1** põe o cursor no **Procurar** da janela aberta ou da tela; a tecla **/** faz o mesmo na tela e, sem o campo ali, abre os **Investimentos**; o **F3** abre a Conversa e, com ela aberta, fecha; o **Ctrl+>** é o **Abrir tudo**, o **Ctrl+<** é o **Fechar tudo** e o **F6** faz o que o botão diz. No computador, o clique numa aba já põe o cursor no **Procurar** dela. O Tab passa pelos campos e botões, mas não pelo **Abrir tudo**, pelo **Fechar tudo**, pelo X das janelas (o **Esc** fecha) nem pela lixeira de uma linha.

**Campo obrigatório**: o que não pode ficar vazio (o valor, o nome) tem a borda na cor do app. Tocar em **Adicionar** ou **Salvar** com ele vazio deixa a borda vermelha até você escrever; no computador, o cursor vai para ele; no celular, o teclado não abre sozinho.

- **No celular**: o teclado só abre quando você toca num campo. Gravando, o Voltar do celular só para de gravar; com o menu do clipe aberto na Conversa, ele fecha só o menu. A janela do **Falar** tem só o **Pronto**: o X fecha sem mandar nada. No computador, ela é pequena (até 440 px de largura), no meio.

### No computador

Com a tela larga (1000 pixels ou mais, como no ResolvIA, no CronologIA e no InventarIA), as Configurações ficam em duas colunas (e também os cartões do **Bancos** e dos **Benefícios**, lado a lado; o que sobra sozinho na linha usa a largura toda, com a lista dele em duas colunas; nos **Fixos**, cada cartão fica na sua linha, com os itens em duas colunas). Os grupos da **Carteira** ficam lado a lado, e os lançamentos de cada grupo do **Caixa**, em duas colunas, e as abas de baixo viram uma **barra lateral**: Agora (com o número em vermelho), Caixa, Investimentos, Gráficos, Relatório e Mais, e embaixo os **bancos** e as **pessoas** com dinheiro aqui, cada um abrindo a Carteira já filtrada. No alto à direita ficam **Conversar com a IA**, **Falar**, esconder valores e **Adicionar**. As seções ficam direto na página, com título grande; na Agora, os destaques ficam ao lado do placar; no Caixa, o mês fica à direita da lista; na Carteira, os investimentos ficam em duas colunas. As janelas abrem no meio da tela. Em monitores grandes (Full HD, 2K, 4K) o app fica mais largo, com a Carteira em três colunas, e tudo cresce na mesma proporção, para aproveitar a tela. No celular e no tablet nada muda.

## Caixa

No mês de hoje, embaixo do **Entrou**, **Saiu** e **Sobrou**, uma linha compara os gastos com os do mês passado até o mesmo dia: **Até o dia 23: R$ 640 a menos que em novembro**, em verde, ou **a mais**, em vermelho. A conta é a do **O que mais subiu**, dos Gráficos, com todas as categorias juntas: vale a data de cada compra, também no cartão, e ficam de fora os aportes, os ajustes de saldo e os descontos do salário. Sem gasto no mês passado até esse dia, a linha não aparece. A Conversa e o CorrerIA dizem o mesmo número.

### Selecionar

Na lista de **Lançamentos**, toque em **Selecionar** (ou segure o dedo num lançamento) e marque vários; **Todos** marca os do mês que estão na tela. Com eles marcados:

- **Alterar** muda de uma vez a **Categoria** e a **Situação** (Pago ou A pagar; Recebido ou A receber). Tudo começa em **Manter**: só muda o que você escolher.
- **Apagar** tira todos. Um fixo sai só daquele mês e uma parcela, só ela.

Depois, o **Desfazer** do aviso volta tudo como era. Uma seleção é de um tipo só (despesas ou recebimentos). As compras no cartão aparecem com a fatura aberta e mudam só a categoria (quem paga é a fatura). Os descontos na fonte, as despesas descontadas de um recebimento, os ajustes de saldo e os aportes ficam de fora. O Voltar do celular sai da seleção.

### Fixos

Para apagar um fixo, abra ele (no caixa ou em Mais › Fixos) e toque na lixeira: **só o daquele mês** (ou ano), **parar a partir dali** (o que já foi lançado continua no caixa) ou **apagar o fixo e o que ele já lançou**. Um fixo parado sai da lista de Fixos.

**Desfazer**: depois de apagar (um lançamento, uma parcela, um fixo, um investimento, um benefício, um banco ou uma categoria), o aviso embaixo traz o **Desfazer** por alguns segundos: tudo volta como era, no mesmo lugar. O que mudou depois em outro aparelho continua.

**Dois aparelhos ao mesmo tempo**: o que cada um lançou ou mudou fica. Se os dois mudaram o mesmo campo, vale o que foi salvo por último.

Ao lançar uma despesa ou recebimento, escolha **Repetir: Todo mês**. O fixo aparece em todos os meses à frente, inclusive nos gráficos, com o valor padrão.

Para o que vence uma vez por ano (anuidade, IPVA, seguro, plano anual), escolha **Todo ano**: o fixo aparece só no mês da data escolhida, todo ano.

Para o que vence de tempos em tempos (uma taxa a cada 3 meses, a revisão do carro a cada 2 anos), escolha **Outro** e diga de quantos em quantos **Meses** ou **Anos**. O app conta a partir da data escolhida e mostra a vez seguinte. Em **Mais › Fixos**, eles ficam em **De tempos em tempos**, com a próxima data.

**Se cair no fim de semana ou feriado**: num fixo (Todo mês, Todo ano ou Outro), escolha o que acontece quando o dia cai num sábado, domingo ou feriado nacional. **No mesmo dia** deixa como está; **No dia útil seguinte** leva para o próximo dia útil (o salário do dia 10 num domingo entra no dia 11; a conta do dia 21 de abril, Tiradentes, no dia 22); **No dia útil anterior** traz para o dia útil antes. Embaixo, o app mostra a próxima vez que isso acontece. Os feriados vêm da BrasilAPI, uma vez por ano; sem internet, o app calcula (as datas fixas e, pela Páscoa, o Carnaval, a Sexta-feira Santa e o Corpus Christi). Num fixo que já existe, o campo fica logo depois da Data e vale no **Salvar todos os meses**; os meses já lançados e ainda não pagos vão junto para o dia novo.

**Contas do ano**: no **Caixa › Fluxo**, o cartão soma os gastos fixos de **Todo ano** e os de tantos em tantos meses e diz quanto guardar por mês. Uma conta de R$ 1.800 por ano pede R$ 150 por mês; uma de R$ 300 a cada 3 meses, R$ 100. Embaixo ficam as próximas, por data: toque numa para mudar o valor.

- **Escolher onde guardar** (depois, **Ajustar**): o investimento em que o dinheiro fica, como a poupança. O cartão mostra quanto há lá, quais contas o valor já cobre, na ordem das datas, e quanto falta das outras.
- **O que ajuda a pagar**: o 13º ou outro recebimento fixo de **Todo ano**. Marcado, o que cai na conta desconta do valor por mês.
- **Guardar todo mês** abre um aporte fixo com o valor que falta. Os aportes para esse investimento já contam.
- O valor do ano que vem é o do ano passado, até você corrigir. Ficam de fora os aportes e o que já sai descontado do salário.

Quando o valor real de um mês for diferente (um salário maior, uma conta de luz menor), toque no lançamento, troque o valor e toque em **Salvar só este mês**. O valor padrão continua o mesmo para os próximos meses. Para mudar o padrão, toque em **Salvar todos os meses** ou abra **Mais › Fixos**.

### Salário bruto, impostos e descontos

Cadastre o salário pelo **valor bruto** (o que você tem a receber), de preferência como fixo (Repetir: Todo mês), na categoria **Salário**, e abra o campo **Descontos na fonte**, logo embaixo da Categoria. Ele aparece só na categoria Salário, que é fixa: não sai nem muda de nome, só de cor. Ele fecha pelo título, como os outros campos; fechado, mostra os descontos e o total.

- **Impostos na fonte**: cada imposto é uma porcentagem do bruto (INSS, imposto de renda, taxa administrativa…). Quando o salário entra, o imposto sai do caixa no mesmo dia, já pago, na categoria Impostos e taxas. Se o bruto mudar num mês, os impostos acompanham.
- **Plano de saúde e outros descontos**: cadastre como uma despesa normal (pode ser fixa) e, em **Descontado de**, escolha o **Salário**. A baixa dela depende do salário: quando ele for confirmado, a despesa fica paga no mesmo dia e na mesma conta. Se o valor mudar num mês (uma coparticipação, por exemplo), edite só aquele mês.
- **Ler recibo com IA**: mande o PDF ou a foto do recibo (holerite, contracheque ou recibo de produção). O app preenche o bruto, transforma os impostos em porcentagem do bruto, sugere os outros descontos como despesas fixas ligadas (num recebimento de uma vez só, como despesas no mesmo dia e na mesma conta) e confere se o resultado bate com o líquido do recibo.

Na lista do caixa, o salário mostra o bruto e, logo abaixo, os descontos e o líquido. Os gráficos e as categorias mostram o bruto como entrada e os impostos e o plano como saídas.

### Parcelas

Escolha **Repetir: Parcelado** e o número de parcelas. Cada parcela entra no mês certo, também nas faturas futuras.

### Cartão de crédito

Em Bancos e Caixa, o **+** da barra de baixo cria um banco e um fixo; nos Benefícios, ele pergunta se é um **Benefício** ou uma **Oportunidade**. O **Novo banco** aparece no fim da lista só quando ela está vazia. No **Novo banco**, embaixo do Nome, ficam os bancos comuns que ainda não estão cadastrados (Nubank, Itaú, Bradesco…): um toque põe o nome e o código. No benefício e na oportunidade, a leitura com IA fica logo abaixo do nome, nos quadrinhos **Colar mensagem**, **Escolher fotos ou PDF** e **Digitalizar com IA**, como no Adicionar do Caixa.

Em **Mais › Bancos**, diga quem tem conta em cada banco e se a pessoa tem cartão, com o dia em que a fatura fecha e o dia em que vence. Exemplo: Banco Lua, Ana com cartão (fecha dia 3, vence dia 10) e Beto com cartão (fecha dia 28, vence dia 5). A lista mostra só o nome de cada banco; o resto aparece ao abrir o banco. No **Novo banco**, o nome sugere da lista oficial dos bancos (a da BrasilAPI, buscada uma vez por mês), com o código: escreva o nome ou o código (260) e toque na sugestão. O código fica guardado e serve para a leitura com IA achar o banco num extrato ou num PIX.

Nas janelas de editar (um lançamento, um investimento, um banco, uma categoria, um benefício, uma oportunidade), a lixeira fica embaixo, à esquerda do **Salvar**, só com o ícone. Nas janelas (como a **Nova despesa**), todo campo de escolher fecha num toque no título: **Tipo**, **Categoria**, **Data**, **Situação**, **Como pagou**, **Com qual cartão** (débito ou cartão de crédito, numa conta com cartão), **Repetir**… Com dois campos que fecham ou mais, o **Abrir tudo** e o **Fechar tudo** aparecem logo embaixo do título da janela. Fechado, o escolhido aparece ao lado (**Situação · Pago**). Em **Editar banco**, **Cor**, **Observação**, **Página de ofertas** e cada **Nível** também fecham num toque no título (fechados, a cor, o nível ou o que foi escrito aparece ao lado; os níveis já começam fechados), como o **Toque para cadastrar** em **Mais › Bancos** e, no investimento, **Banco**, **Tipo**, **Rendimento**, **Vencimento** e **Imagens guardadas**; o aparelho lembra. Cada pessoa tem três abas: **Conta** (o nível, o próximo nível e o **Identificar benefícios**), **Cartões** (débito, crédito com os dias, o nível do cartão, o limite e os adicionais) e **Global** (débito e crédito global). Um ponto na aba mostra que tem algo ligado lá (o cartão de crédito ou um global). O banco cadastrado pelo **+** do Conferir lançamentos, com compras no cartão, já abre em **Cartões**.

**Tem cartão de débito?** vem ligado em cada conta. Numa conta sem cartão de débito (desligado), a despesa fora do cartão de crédito aparece como **Pix** em vez de **Débito ou Pix**.

Cada adicional pode ter **Mesmo limite do principal**: ligado, ele divide o limite do cartão principal (o campo só mostra o do principal).

**Tem cartão de débito global?** e **Tem cartão de crédito global?** (desligados de começo) dizem se a conta tem os cartões para gastar fora do país. Cada um fica no seu grupo e, ligado, mostra embaixo só o que é dele: a **Moeda** (Dólar, Euro ou Libra; começa em Dólar) e se **tem cartão adicional** e, ligado, **para quem** (no débito global também). Na aba **Cartões**, o débito e o crédito também ficam cada um no seu grupo, com o que é do crédito (fecha, vence, nível, limite e adicionais) dentro do dele. A IA (o Identificar benefícios, a Conversa e o CorrerIA) sabe disso.

Em cada conta dá para dizer também o **Nível da conta** (ex.: One, Black) e o **Próximo nível**, com quanto ele pede investido. O app soma o que a pessoa tem investido naquele banco (os investimentos escolhidos nessa conta; os de antes, sem conta escolhida, vão para a conta de quem é dono) e mostra quanto falta ("Você tem R$ 60.000 aqui; o Black pede R$ 100.000. Faltam R$ 40.000.").

Com cartão, a conta pede também o **Nível do cartão** (ex.: Gold) e o **Limite**. Logo abaixo aparece quanto do limite já foi usado (as compras no cartão ainda não pagas) e quanto está disponível ("Usado R$ 1.200; disponível R$ 3.800."). Em **Tem cartão adicional?**, diga para quem é cada adicional e, se quiser, o limite dele; **Outro adicional** acrescenta mais um.

Onde se escolhe um banco (no investimento, por exemplo), um banco com conta de mais de uma pessoa aparece uma vez para cada uma: **Banco Azul · Ana** e **Banco Azul · Beto**. O card do investimento e o Relatório de patrimônio mostram de quem é a conta (no relatório, embaixo do banco).

Uma compra no cartão entra no mês em que a fatura vence, não no dia da compra. Compras feitas no dia do fechamento ou depois vão para a fatura seguinte. Isso vale para compras avulsas, parcelas e fixos: uma assinatura fixa no cartão aparece nas faturas e no fluxo dos próximos meses. Para pagar a fatura inteira, toque nela na lista.

**Pagar fatura** pergunta o **Total no banco**, já preenchido com o total do app. Se o banco mostra outro valor, escreva o de lá: o app diz quanto falta ou sobra aqui, e **Ver as compras** mostra a fatura, com **Pode ser esta** na compra repetida e na que tem o valor que sobra. Ao pagar com o total diferente, a diferença entra na fatura como **Diferença da fatura**, que se edita e se apaga como outro lançamento. O **Desfazer** do aviso tira o pagamento e a diferença.

Num mês mais curto que o dia do fechamento (o cartão fecha dia 31, e é novembro), a fatura fecha no último dia do mês, e as parcelas de uma compra caem uma em cada fatura. Mudar o **Fecha dia** ou o **Vence dia** em Bancos vale para as compras em aberto; o que já foi pago fica na fatura em que foi pago.

**Estorno**: quando a loja devolve uma compra feita no cartão, use **Adicionar › Recebimento**, escolha a conta em **Onde entrou** e, em **Na conta ou na fatura**, marque **Estorno na fatura**. Ele desconta da fatura e não entra no saldo. Na leitura de uma fatura com IA, o estorno já vem assim.

### Código do boleto e do Pix

Na despesa a pagar, abra **Código do boleto ou do Pix** (perto do fim da janela) e cole o código. No Android, com o app num endereço https, dá para usar o **Ler com a câmera**. Servem a linha digitável do boleto do banco, a das contas de água, luz e impostos, e o Pix copia e cola.

- Numa despesa nova, o valor e o vencimento do boleto entram sozinhos. O que você já escreveu não muda.
- No Caixa, a conta que falta pagar ganha o **Copiar código**: depois é só colar no app do banco. No CronologIA (a partir da 1.239.0), também.
- **Confira antes de pagar** aparece quando o valor ou o vencimento do código não é o da conta. As contas de água, luz e impostos não trazem o vencimento, e um Pix pode vir sem o valor.
- Num fixo, o código vale só para aquele mês. Numa compra parcelada, só para a primeira parcela.
- O app confere os números, não quem recebe: olhe o nome no app do banco antes de confirmar.
- A IA não vê o código. O CorrerIA só sabe que ele está guardado.

### Gastos que abatem no imposto

Na despesa da categoria **Saúde** ou **Educação** (ou de uma categoria sua com um desses nomes, como Médicos, Dentista, Escola ou Creche), abra **Opções**, no fim da janela, e ligue **Abate no imposto**. Diga **De quem é o gasto** e o **CPF ou CNPJ de quem recebeu**; o app confere os números. Na saúde, escreva também o que **o plano devolveu**. No próximo gasto com o mesmo nome, a pessoa e o CPF ou CNPJ já vêm escritos.

- Num fixo (a escola, o plano de saúde), o **Salvar todos os meses** marca também os já lançados, e o **Salvar só este mês** marca ou desmarca só aquele. Numa compra parcelada, vale para todas as parcelas.
- O cartão **Imposto de renda** fica em **Relatório › Financeiro** e no PDF. Por pessoa, ele mostra uma linha para cada CPF ou CNPJ, o total que abate, quanto falta para o limite da educação e o que está sem o CPF ou CNPJ.
- Entra só o que já foi pago, pelo dia do gasto. De janeiro a maio, o cartão mostra os gastos do ano passado, os da declaração daquele ano; depois, os deste ano. Com gastos de mais de um ano, escolha o ano nos **Filtros**.
- As regras são as da Receita para os gastos de 2025. A saúde não tem limite. A educação abate até R$ 3.561,50 por pessoa, e o que passa não serve para outra. Remédio e vacina de farmácia, idiomas, material, uniforme e transporte não abatem. A regra pode mudar de um ano para o outro: confira na [página da Receita](https://www.gov.br/receitafederal/pt-br/assuntos/meu-imposto-de-renda/preenchimento/manual-mir/pagamentos-ou-doacoes/despesas-dedutiveis).
- Quem escolhe o desconto simplificado não usa esses gastos. O app soma e organiza; guarde os recibos e as notas.
- Pelo CorrerIA dá para marcar um gasto, dizer de quem é e perguntar quanto já dá para abater. O CPF ou CNPJ fica só na tela: a IA não vê.

### Aporte

O aporte é um **tipo de conta a pagar**: o compromisso de aplicar nos seus investimentos. Em **Adicionar › Aporte** (ou em Nova despesa, no botão **Aporte**), diga o valor, o dia, de onde sai e se é **Todo mês**. Ele entra no fluxo de caixa como as outras contas, na categoria Investimentos e em azul no gráfico, com **A aplicar** e o botão **Apliquei**. Se passar do dia sem aplicar, aparece como atrasado nos avisos e nas contas a pagar do CronologIA, como qualquer compromisso.

- O **aporte por mês da projeção**, em **Invest › Aporte por mês** (a seção embaixo da Evolução), é a soma dos aportes fixos (todo mês; os de todo ano contam divididos por 12, e os de 3 em 3 meses, por 3). Ali não se digita: aparece o valor, com **Mudar o aporte** e **Outro aporte**. Embaixo do valor, um gráfico de barras mostra o aporte de cada mês dos últimos 12, a partir do primeiro com aporte: cheio o que já foi aplicado, claro o que falta aplicar, e a linha tracejada é o aporte fixo. Ele conta os aportes fixos e os avulsos (como o **Aplicar mais**) e aparece depois de 2 meses com aporte. Sem aporte cadastrado, a projeção é sem aporte.
- Um aporte de uma vez só é um compromisso daquele mês e não entra no aporte por mês da projeção.
- Vale só para o seu dinheiro: com o filtro *De terceiros*, o aporte não entra na projeção.
- O aporte novo nasce **A aplicar**: para cadastrar o compromisso não precisa dizer o investimento.
- O **Novo aporte** também tem o **Trazer de mensagem ou imagem**, com a IA ligada.
- Para dar como aplicado (no **Apliquei** da lista, ou marcando **Aplicado** no formulário), diga **em qual investimento** foi o dinheiro e quanto: o valor soma ao valor de hoje desse investimento. O app lembra o investimento para os próximos meses. Se um mês for diferente, o padrão continua o mesmo.
- Um aporte aplicado que volta para **A aplicar**, no formulário, tira do investimento o que tinha somado. Embaixo da **Situação** aparece quanto fica, antes de salvar.
- Pago no CronologIA ou pelo CorrerIA, o aporte também soma no investimento (veja [Contas no CronologIA](#contas-no-cronologia)).

**Aplicar mais num investimento**: ao abrir um investimento já cadastrado, toque em **Aplicar mais**, diga quanto e a data. Se você só sabe o total que o banco mostra agora, escolha **Quanto tem agora**: o aporte é a diferença entre esse total e o valor de hoje. O valor soma ao de hoje e, no caixa, dá para dar baixa no aporte do mês que estiver a aplicar, lançar como um aporte à parte (de qual conta saiu) ou não lançar. Na leitura por IA, "apliquei 3 mil no CDB do Banco Sol" também soma ao CDB que já existe e lança a saída como aporte.

### Datas

Nenhuma data abre a janela do celular. Os atalhos ficam em botões: **Hoje**, **Amanhã**, **Sábado** e **Próx. semana** (num lançamento, **Hoje**, **Ontem** e **Amanhã**; numa data que não passa de hoje, como o **Valor em** de um investimento, **Hoje** e **Ontem**; num vencimento ou numa validade, **6 meses**, **1 ano** e **2 anos**). **Outra data** abre o mês ali embaixo: ‹ e › trocam o mês, e tocar no nome do mês mostra os meses do ano (para um vencimento daqui a anos). Numa data opcional, **Sem data** tira a data.

### Dia a dia

No gráfico de fluxo, os meses à frente somam os fixos, as parcelas e as faturas já lançadas. Com **Prever o dia a dia** ligado, eles somam também a média dos gastos variáveis dos últimos 3 meses (mercado, restaurante, combustível), para a previsão não ficar otimista demais.

### Acertar o saldo

O que você marca como pago ou recebido antes do vencimento sai do saldo (ou entra nele) no mesmo dia; o mês, as categorias e a fatura continuam na data do vencimento.

Se o saldo do app não bater com o do banco, use **Ajustar saldo** na aba Caixa. O app lança a diferença como ajuste. Saldo no vermelho: o campo mostra o sinal, e **Positivo** e **Negativo** trocam (o teclado numérico do celular não tem o "−").

### Avisar no celular da conta que vence

Em **Mais › Configurações › Opções › Fluxo de caixa**, ligue **Avisar no celular** (vem desligado). Escolha o **Horário**, **Quantos dias antes** (**No dia**, 1, 2, 3 ou 5 dias e, no **Outro**, até 30) e **Quem recebe**. Chega uma mensagem por dia, com todas as contas juntas:

- uma conta só: **Amanhã: Aluguel, R$ 1.500,00**;
- várias: uma linha para cada uma e o **Total**;
- as atrasadas, no fim: **Atrasada desde 20/12: Luz, R$ 180,00**.

Cada conta avisa uma vez antes de vencer e outra vez se atrasar. As atrasadas de antes vão junto quando há uma conta nova para avisar; sem nada novo, nenhuma mensagem. O que já foi pago fica de fora, também a fatura. Se o aviso não chegou (o Home Assistant estava fora do ar), a conta vai no do dia seguinte. O toque abre o **Caixa**, e o **Testar no meu celular** manda um aviso agora.

Para os investimentos, a chave fica em **Opções › Investimentos**: uma mensagem 7 dias antes de vencer e outra no dia, às 9h, com o nome e o valor de hoje. O toque abre os **Investimentos**.

## Dicas de economia

O app procura assinaturas nos seus fixos e nas cobranças que se repetem nas faturas e confere se o plano anual sai mais barato. Hoje ele reconhece Home Assistant Cloud, Claude, Spotify, Microsoft 365 e Deezer.

A dica só aparece quando dá para confirmar na origem:

1. O app abre a página oficial de preços do serviço, a partir do seu Home Assistant.
2. A IA do Home Assistant lista os planos da página, com o preço mensal e o anual.
3. O app só aceita um preço se o trecho citado pela IA estiver escrito na página, com aquele número.
4. O valor que você paga precisa bater com o preço mensal de um único plano. Em planos em dólar, o app compara com o dólar do Banco Central, com folga para o IOF e o câmbio do cartão.

Na Agora, a dica mostra a **economia real** por ano: o desconto do plano anual menos o que o dinheiro das mensalidades renderia se ficasse investido. Para isso o app usa os seus investimentos e as taxas cadastradas: o que você tem com liquidez diária e rende mais, já com IR (o dinheiro sai mês a mês, então precisa poder ser resgatado). Sem nenhum com liquidez diária, usa a média dos seus investimentos; sem investimentos, 100% do CDI. Se o rendimento empatar com o desconto, a dica não aparece. A dica também mostra a fonte e a data em que o preço foi conferido. Em planos em dólar, a economia em reais é estimada pelo que você paga hoje. Toque em **Mudar para anual** depois de trocar o plano no site do serviço: o fixo mensal para e entra um fixo anual no seu fluxo. **Agora não** esconde a dica (**Mostrar dispensadas**, em Mais › Índices e oportunidades, traz de volta).

O app também avisa quando uma categoria fica bem acima da sua média dos 3 meses anteriores, pelos seus próprios lançamentos.

Com **Conferir sozinho** ligado (o padrão, em **Mais › Configurações › Opções › Dicas de economia**), o app procura as assinaturas nos fixos e faturas uma vez por dia e confere os preços de novo na página oficial **toda semana**, **a cada 15 dias**, **todo mês** (o padrão) ou no prazo do **Outro** (de 1 a 365 dias), sempre a partir das 8h; a data da última verificação aparece no quadro. Uma assinatura nova é conferida logo. Desligado, só quando você toca em **Mais › Índices e oportunidades › Dicas de economia › Conferir agora**, que confere na hora e onde também aparece o motivo quando uma assinatura não vira dica (sem plano anual, valor que não bate com nenhum plano, página que não abriu).

**Avisar no celular** (na mesma tela, desligado por padrão) manda um aviso quando aparece uma dica nova: só as que valem a pena (a mesma economia real da Agora, de R$ 10 por ano ou mais) e que você não dispensou. Cada dica é avisada uma vez; se ela sumir e voltar, é avisada de novo. O aviso vai para as pessoas marcadas em **Quem recebe**, nos celulares ligados a cada uma no Home Assistant (**Configurações › Pessoas**, os aparelhos da pessoa com o app Home Assistant), como o aviso de prazos do ResolvIA. Ao ligar, já vem marcado quem está usando o app. Com o CronologIA instalado, cada pessoa aparece na cor que tem lá (o pontinho no botão e, escolhida, o fundo clarinho nessa cor); a mesma cor vale para o dono dos investimentos de terceiros (o filtro por pessoa, o **De quem são**, a barra lateral e o **Agrupar por › De quem**), achado pelo nome. Quem não está no CronologIA fica como antes. **Testar no meu celular** manda um aviso agora para os seus celulares. O que aparece no **Conferir agora** você já está vendo, então não vira aviso.

## IA

O app usa a IA configurada no Home Assistant (ação `ai_task.generate_data`) para ler:

- fatura do cartão em PDF;
- print ou foto de papel (nota, recibo, extrato);
- print do WhatsApp ou texto colado da conversa;
- print do banco ou da corretora, para cadastrar investimentos.

Na Agora, toque em **Adicionar › Ler com IA**. No Caixa e no Invest, o **Adicionar** abre a despesa ou o investimento com os quadrinhos **Colar mensagem** (do WhatsApp, do e-mail), **Escolher fotos ou PDF** (no investimento, **Escolher fotos** do app do banco), **Digitalizar com IA** e **Falar** logo abaixo do nome, como no ResolvIA e no CronologIA. **Digitalizar com IA** abre a câmera aqui dentro: fotografe até 4 páginas (a lanterna aparece quando o celular tem) e toque em **Pronto**; a IA já lê e mostra o que achou. A câmera só abre com o Home Assistant num endereço com https (como o do Home Assistant Cloud) ou no app do celular, com a câmera liberada; sem isso, dá para tirar ou escolher a foto pelo celular. **Voltar**, o X e o Cancelar voltam para a Nova despesa (ou o Novo investimento); depois de salvar, fecha tudo. Cada quadrinho abre só aquilo: **Colar mensagem** só tem o campo da mensagem; **Imagem** só a imagem. Aberto do **Novo investimento**, a IA só procura investimentos (nada vai para o caixa): um valor com um banco ou nome ("30.350 nubank") é o saldo dele, e o dono vem do texto ("tudo dinheiro da mãe"). Com essa janela aberta, dá também para colar a imagem direto ou, no computador, arrastar a imagem ou o PDF para ela. No computador, o **Ler com IA** também fica no alto à direita. Envie o arquivo ou cole o texto (dá para colar uma imagem direto). O campo **Fotos ou PDF** fecha num toque no título; fechado, o nome do arquivo escolhido aparece ao lado.

Não precisa dizer o que é: a IA separa sozinha os **gastos**, os **recebimentos**, as **contas a pagar e a receber** e os **investimentos**. Na mesma janela, o app mostra o que encontrou para você conferir: os lançamentos (desmarque o que não quiser, ou use **Marcar todos** e **Desmarcar todos**, que ficam antes da lista: marcar deixa de fora os que parecem já lançados e os pagamentos da fatura; em cada linha, troque a categoria e a conta; se a conta tiver cartão, escolha **Débito** ou **Crédito**, que vêm antes do nome do banco. A IA já sugere a conta do banco que viu em cada linha, e **Lançar todos em** muda todas de uma vez; se o banco que ela viu não está nos seus bancos, as linhas ficam sem conta e o botão **+** com o nome que ela viu (ex.: **+ Banco Coral**) cadastra o banco ali mesmo e já escolhe a conta nova) e os investimentos (os que já existem têm o valor atualizado). Um botão salva tudo o que estiver marcado. Numa fatura com parcelas, o app lança também as próximas; para lançar só a deste mês, desligue em **Opções**, no fim da janela.

O código do banco ou o ISPB que aparece no extrato, na fatura ou no comprovante do PIX (e o nome oficial, como «NU PAGAMENTOS S.A.») acha o banco cadastrado.

A **Situação** começa em **Automática**: o que a IA viu como conta, boleto ou parcela a pagar, ou valor que ainda vai receber, fica pendente; o resto segue a data. Compras no cartão seguem a fatura. Dá para trocar para **Tudo pago** ou **Tudo pendente**.

Para funcionar, é preciso ter uma integração de IA com **Tarefa de IA** no Home Assistant (por exemplo Google Gemini, OpenAI ou Anthropic). Para ler imagem e PDF, a IA precisa aceitar anexos. Se ela não aceitar o PDF, o app tenta de novo mandando só o texto do arquivo. Sem nenhuma IA no Home Assistant, o cartão **IA** (**Mais › Configurações › Integrações › IA**) mostra **Como configurar**, com os passos. Em **Mais › Configurações › Integrações › IA** dá para ver se ela está pronta e escolher a IA de cada uso:

- **Para conversar**: a Conversa, o Colar mensagem, o Falar e as páginas que o app abre (preços, ofertas, benefícios). "Padrão do Home Assistant" usa a IA preferida definida lá.
- **Para ler fotos e PDFs**: faturas, prints, fotos e PDFs (no Ler com IA, na Conversa e pelo WhatsApp). Começa **Igual à de conversar**.
- **Para pesquisar na internet**: a busca na web das assinaturas em promoção. Começa **Igual à de conversar**; escolha uma IA com a busca na web ligada no Home Assistant, ou o Claude ou o Gemini pelo CorrerIA (veja abaixo).

Assim uma IA mais barata, como o Claude Haiku ou o Gemini Flash-Lite, conversa, e uma mais caprichada lê as faturas e pesquisa.

**Claude e Gemini pelo CorrerIA** (1.169.0): com o **CorrerIA** ligado aqui (**Mais › Configurações › Integrações › CorrerIA**) e, no app CorrerIA, a chave do Claude ou do Gemini com **Os apps podem usar estas chaves** ligado, as caixas **Para conversar** e **Para ler fotos e PDFs** mostram também **Claude (pelo CorrerIA)** e **Gemini (pelo CorrerIA)**, ao lado das IAs do Home Assistant. A chave fica só no CorrerIA: o GerencIA pede por ele, com a chave da ligação dele com o CorrerIA, e as fotos e os PDFs vão junto (até 5 de cada vez, 20 MB ao todo). Tudo o que usa IA vai pela escolhida: o Ler com IA, o Ler recibo, o Falar, a Conversa, as dicas, os benefícios, as milhas, as ofertas e as faturas que chegam por e-mail. Com o CorrerIA 1.138.0 ou mais novo, a caixa **Para pesquisar na internet** também mostra os dois (1.173.0): o Claude pesquisa com a busca na web dele e o Gemini com a Busca do Google. Com **Igual à de conversar** e o Claude ou o Gemini pelo CorrerIA para conversar, a pesquisa também busca na web. Com um CorrerIA mais antigo, a IA de lá não busca na web e a caixa **Para pesquisar na internet** não mostra os dois; se o Claude ou o Gemini estava escolhido nela, o cartão diz que a IA escolhida não está mais disponível. O limite de pedidos de cada app (o padrão é 200 por dia) fica no CorrerIA, em **Configurações › Integrações › Chaves para os apps**. Se o CorrerIA for desligado aqui ou a chave sair de lá, o cartão diz que a IA escolhida não está mais disponível, a caixa mostra só o nome dela e o app fica sem IA até você escolher outra: nunca troca de IA sozinho. Os avisos: «Limite do dia no CorrerIA, tente em …», «O CorrerIA não deixou: confira Chaves para os apps no CorrerIA», «O CorrerIA recusou o pedido: …» e «A IA pelo CorrerIA não respondeu». No **Uso da IA**, essas chamadas aparecem como **Claude pelo CorrerIA** e **Gemini pelo CorrerIA**, com os tokens e o custo estimado (em dólar) que o CorrerIA informa; o consumo de todos os apps fica no **Uso da IA** do CorrerIA.

### Trazer o extrato

Quase todo banco deixa baixar o extrato da conta e a fatura do cartão num arquivo **OFX** ou **CSV**, no site ou no app do banco. O GerencIA lê esse arquivo sem IA, também com o **Usar IA** desligado, e não guarda o arquivo.

1. Toque em **Adicionar › Trazer o extrato** (ou em **Trazer o extrato**, na Nova despesa) e escolha o arquivo.
2. Confira o que veio, como no Ler com IA: a conta, a categoria (a que a casa costuma usar para aquele nome) e o que fica marcado.
3. Toque em **Adicionar**. Para trazer o arquivo de outro banco em seguida, use **Adicionar e abrir outro**.

- O que já está no app vem desmarcado, como **já lançado**. O app reconhece pelo número que o banco dá a cada lançamento ou, sem ele, pelo valor, pelo nome e pela data. Dá para trazer o mesmo período de novo sem repetir nada.
- Uma conta, um fixo ou um recebimento que estava pendente aqui aparece com **Estava a pagar** (ou **Estava a receber**) e o nome. Ao adicionar, a conta que já existia fica paga, no dia e no valor do banco, sem um lançamento novo. Se forem duas coisas diferentes, toque nessa linha e escolha **Lançar separado**.
- O pagamento da fatura do cartão vem desmarcado, em **Pagamentos desconsiderados**: as compras já estão na fatura.
- O arquivo pode ter até 3 MB e 1.000 lançamentos. Se o app não entender o arquivo, a janela diz o que faltou e deixa escolher outro.

### Faturas com senha

Muitos bancos mandam a fatura num PDF com senha (de costume, parte do CPF). O app abre o PDF com a senha antes de mandar para a IA, então a IA recebe o arquivo já aberto.

- Em **Mais › Configurações › Integrações › Senhas dos PDFs**, toque em **Adicionar senha** e cadastre as senhas de sempre, com um nome para lembrar de quem é (até 20); **Adicionar e abrir outro** guarda e deixa a janela aberta para a próxima. Cada fatura com senha tenta todas sozinha.
- Se nenhuma servir, a janela da leitura avisa e pede a **Senha do PDF**. Com **Guardar para as próximas faturas** (vem ligado), a senha que abriu entra na lista com o nome do arquivo.
- Depois de cadastrada, a senha não aparece mais: a lista mostra só o nome e o fim (••••45). Para trocar, apague e cadastre de novo.
- As senhas ficam só neste Home Assistant, em `/data/senhas_pdf.json`: entram no backup do Home Assistant, mas não nas exportações nem nos backups da pasta share.
- Abre as proteções comuns de PDF (RC4 e AES de 128 e 256 bits), com a senha de abrir ou a do dono. Se mesmo com a senha certa o app não conseguir abrir, ele avisa; mande um print da fatura.

### Faturas por e-mail

O app lê sozinho as faturas que chegam no seu e-mail, pelo Home Assistant. Nada é lançado sem você conferir.

1. No Home Assistant, adicione a integração **IMAP** (Configurações › Dispositivos e serviços › Adicionar integração › IMAP) com o seu e-mail. No Gmail: ative a verificação em duas etapas, crie uma **senha de app** na sua Conta Google e use servidor `imap.gmail.com`, porta `993`, o seu e-mail como usuário e a senha de app (16 letras, sem espaços). A busca padrão (os não lidos) serve.
2. No GerencIA, em **Mais › Configurações › Integrações › Faturas por e-mail**, ligue **Ler as faturas do e-mail**. A conta de e-mail do Home Assistant aparece logo abaixo.
3. Em **De quem**, adicione os remetentes das faturas: o endereço (`fatura@bancoazul.com.br`) ou só o fim dele (`bancoazul.com.br`). Sem nenhum, valem os e-mails com PDF e uma destas palavras no assunto ou no nome do arquivo: fatura, boleto, recibo, cobrança, nota fiscal, assinatura, mensalidade (ou *receipt*, *invoice*, *subscription*, *renewal*). Com algum, valem só os desses remetentes.

Quando chega um e-mail com PDF de um desses remetentes, o app pega o PDF, abre com as **Senhas dos PDFs** e manda para a IA. A fatura lida aparece nos **Avisos** do **Agora** ("Fatura Banco Azul · Por e-mail · 4 lançamentos"). Toque para conferir, como na leitura por IA: as compras que parecem já lançadas vêm desmarcadas. **Adicionar** grava o que está marcado: se ficou alguma linha desmarcada (fora as que parecem já lançadas e os pagamentos da fatura), a fatura continua em **Para conferir** só com elas, até lançar todas; **Ignorar** encerra a fatura sem lançar o resto.

- Se nenhuma senha cadastrada abrir o PDF, o aviso diz "o PDF tem senha": toque (o app tenta de novo as senhas cadastradas), digite a senha se pedir e leia. Com **Guardar para as próximas faturas**, ela entra nas senhas. Uma senha nova, cadastrada ou guardada na leitura, abre sozinha as outras faturas que esperavam.
- Se a leitura der erro (o Home Assistant não respondeu, por exemplo), tocar no aviso lê de novo.
- **Procurar faturas agora**, no mesmo cartão: o Home Assistant só avisa os e-mails que chegam depois de ligar; para as faturas que já estão na caixa de entrada, o botão abre os 30 e-mails mais novos (de cada conta) e segue com os que têm PDF como se tivessem acabado de chegar: os de fatura são lidos e esperam a conferência na Agora (sem aviso no celular) e os outros ficam em Recebidos. Pode levar uns minutos; o botão mostra quantos já abriu. Os que já estavam no app não entram de novo: o mesmo e-mail é reconhecido pela conta, pelo remetente, pela data e pelo assunto, mesmo que tenha chegado pelo aviso do Home Assistant.
- **Recebidos**, no mesmo cartão, mostra os últimos 5 e-mails com PDF: **Para conferir**, **Precisa da senha**, **Lançada**, **Ignorada**, **Não é fatura**... Os que não pareciam fatura (ou foram ignorados) têm **Ler**.
- O **⋯** de cada e-mail recebido abre **Abrir o PDF** (o arquivo do e-mail, que o celular baixa e abre) e **E-mails deste remetente**, que diz o que fazer com aquele remetente (o endereço, ou **Todo o** domínio): **Normal** (como os outros), **É um fixo** (lido sempre, mesmo fora do **De quem** e sem as palavras no assunto; na conferência, a despesa vai para o fixo do mês, na conta e na categoria dele, e um mês já lançado só muda o valor; escolha o fixo ou crie um **Novo fixo**, que fica com o valor da primeira leitura) ou **Nunca** (os e-mails dele não entram, mesmo com fatura ou boleto no assunto; os que já estavam somem dos Recebidos e da Agora). As regras aparecem em **Remetentes** (as de **Nunca considerar** no fim, recolhidas) e saem pela lixeira.
- Numa fatura de cartão, o pagamento da própria fatura (Pagamento online, pagamento recebido, débito automático) não é recebimento: fica em **Pagamentos desconsiderados**, no fim da conferência, desmarcado. Marque se quiser lançar.
- Na conferência (de uma fatura, print ou foto), cada despesa tem um **Fixo**: ligue a linha a uma despesa fixa que já existe (o mês dela recebe o valor, sem lançamento solto) ou crie um **Novo fixo** a partir dela (o mesmo nome, valor, categoria e conta, todo mês no dia da compra, a partir daquele mês). **Não é fixo** desfaz. As parcelas não têm essa opção.
- Uma fatura com muitos lançamentos pode passar do limite de tamanho da resposta da IA (no Claude: "reached the output token limit"). O app tenta de novo pedindo uma resposta curta; se ainda passar, aumente o máximo de tokens da resposta na tarefa de IA do Claude (Configurações › Dispositivos e serviços › Anthropic › a tarefa de IA › engrenagem, com as configurações recomendadas desligadas). O raciocínio da IA também gasta desse limite.
- **Avisar no celular**, em **Mais › Configurações › Opções › Faturas por e-mail** (vem desligado): quando uma fatura fica pronta para conferir, quem você marcar em **Quem recebe** ganha um aviso nos celulares ligados a essa pessoa no Home Assistant. **Testar no meu celular** manda agora para o seu celular o aviso da última fatura para conferir (ou um exemplo). Quando ele não funciona (a sua conta não está ligada a uma pessoa no Home Assistant, ou não há celular ligado a você), o porquê aparece embaixo dele.
- O Home Assistant avisa um e-mail por vez (o mais novo da busca). Se chegarem dois juntos, o mais antigo pode não aparecer: leia pelo **Ler com IA**.
- Os e-mails ficam em `/data/emails.json` e os PDFs em `/data/emails`, só os últimos 30 e fora das exportações. Lançada ou ignorada, a cópia do PDF é apagada.
- O mesmo e-mail não entra duas vezes (o Home Assistant manda o último de novo quando reinicia).

### Compras do cartão pelo aviso do banco

Passou o cartão, o banco avisou no celular, e a compra aparece no **Agora** para conferir. Nada é lançado sem você confirmar, e não usa IA. Vem desligado.

1. No GerencIA, em **Mais › Configurações › Integrações › Compras do cartão**, ligue **Trazer as compras do aviso do banco**.
2. No celular Android, abra o app do Home Assistant em **Configurações › Aplicativo complementar › Gerenciar sensores**, ligue **Última notificação** e deixe o app ler os avisos.
3. Na lista de permissão desse sensor, marque só os aplicativos dos bancos (e o de mensagens, se o seu banco avisa por SMS). Sem a lista, o celular contaria os avisos de todos os aplicativos.
4. O celular aparece no cartão depois do próximo aviso do banco. Cada um tem uma chave: desligue o que não deve contar.

- As compras se juntam num aviso só do **Agora** («Compras do cartão · Para conferir · 3 lançamentos»). Toque nele: cada uma vem com a loja, o valor, o dia, a categoria que essa loja costuma ter e a conta do banco do aviso; com mais de uma conta no mesmo banco, a da pessoa do celular. **Adicionar** lança as marcadas; **Ignorar** tira todas.
- Entram as compras aprovadas no crédito e no débito, também as parceladas. Ficam de fora a compra negada, o estorno, a fatura, o Pix, a propaganda e a compra em outra moeda (o valor em reais só vem na fatura).
- Quando o extrato ou a fatura chega depois, a compra já lançada aparece como **já lançada** e não entra duas vezes.
- O mesmo cartão em dois celulares da casa conta uma vez só, quando o aviso traz o final do cartão.
- O GerencIA guarda a loja, o valor, o dia e o banco; o texto do aviso, não. O Home Assistant guarda o texto no histórico do sensor por 10 dias, como o de qualquer sensor.
- Cada banco escreve do seu jeito. Se um aviso não virar compra, ou vier com o nome da loja errado, mande um print dele (sem o número do cartão).
- No iPhone, o app do Home Assistant não conta os avisos dos outros aplicativos.

### Atualizar saldos

Quando chega uma listinha com o valor de agora de cada investimento (por exemplo, de um terceiro, no WhatsApp: "Banco Lua, valor atualizado, R$ 500 / Serasa, valor atualizado, R$ 600"), use **Atualizar saldos**: em **Adicionar** (na Agora), no **Novo investimento** (o link embaixo dos quadrinhos) ou na **Carteira › De terceiros**, que já abre com a pessoa escolhida. Diga de quem são (Meus, uma pessoa ou Vários), cole a lista ou mande o print. A IA acha cada investimento pelo banco, pelo nome e pelo dono, e a conferência mostra, para cada um, o **aporte**: a diferença entre o saldo novo e o valor de hoje (ou o resgate, se for menos), com o total no alto. Dá para trocar para qual investimento vai cada linha; o que não tiver correspondente vira um investimento novo da pessoa. **Revisar antes** corrige os dados de uma linha sem sair da conferência. **Atualizar** grava os saldos novos de uma vez.

Os arquivos enviados ficam em `media/gerencia/ia-temp` só durante a leitura.

## Falar

O microfone fica no alto de cada tela, à direita. Toque, fale e toque de novo quando terminar (até 2 minutos). Por exemplo: "gastei 45 no mercado hoje no cartão do Banco Lua e recebi 300 do João pelo Pix". O Home Assistant transcreve com a fala para texto do assistente de voz preferido (Configurações › Assistentes de voz; com o Home Assistant Cloud já vem pronta) e a IA separa sozinha os gastos, os recebimentos, as contas a pagar e a receber e os investimentos, como numa mensagem colada. Você confere antes de lançar, com o que foi ouvido no alto.

- O microfone só aparece com a IA ligada e uma fala para texto. Em **Mais › Configurações › Integrações › Falar** (um cartão só dele, logo depois do IA, igual ao dos outros apps) aparece se está **Pronto para ouvir** e com quem transcreve; sem fala para texto, o cartão mostra **Como configurar**.
- **Fala para texto**: uma lista, como a da IA, com as falas para texto do Home Assistant (Home Assistant Cloud, Google AI STT, faster-whisper…). Em **Automático** (que diz qual é) fica a que o Home Assistant usa no assistente de voz principal (Configurações › Assistentes de voz). Se a escolhida sumir, o app volta ao automático. Com o **CorrerIA** ligado e a chave do Gemini lá, a **Fala para texto** tem também o **Gemini (pelo CorrerIA)**. O áudio vai para o Google; no nível grátis, o Google usa o áudio para melhorar os produtos dele.
- São duas peças: a **fala para texto** só transforma a voz em texto; quem entende o texto é a IA **Para conversar**, a mesma do Colar mensagem. Trocar uma não muda a outra.
- O navegador precisa deixar usar o microfone: abra o Home Assistant pelo endereço com https (como o do Home Assistant Cloud) ou pelo app do celular, e permita o microfone.
- O áudio vai direto para o Home Assistant e não fica guardado no app.

## Conversar com a IA

O balão ao lado do microfone abre uma conversa com a IA, a qualquer momento e em qualquer tela. Ela vê os seus dados (caixa, contas a pagar, fixos, lançamentos recentes, investimentos e patrimônio) e o que está na tela aberta, então dá para perguntar "quanto gastei com mercado este mês?", "o que vence esta semana?" ou "quanto rende a minha carteira?". Também conversa sobre outros assuntos.

Com a conversa vazia, aparecem as **perguntas prontas** da tela aberta: é só tocar. Depois, o botão ✨ ao lado da caixa abre as mesmas a qualquer momento. Em **Editar perguntas**, toque numa pergunta para mudar o texto, o ✕ tira uma pergunta e **Adicionar** põe outra (aí valem para todas as telas); **Padrão** volta às de cada tela. Embaixo, **Mais perguntas (20)**: um toque põe a pergunta na lista. **Perguntas prontas** e **Mais perguntas** fecham e abrem num toque no título. Fica tudo guardado no aparelho.

A IA vê os mesmos números da tela (o patrimônio, o caixa, os gastos até hoje contra os do mês passado, o valor de hoje de cada investimento) e também os benefícios, as dicas de economia, as oportunidades de investimento, as assinaturas em promoção, a Evolução sem aportes e os últimos 12 meses.

O **clipe**, à esquerda da caixa, manda junto fotos e PDFs, até 6 por mensagem: **Tirar foto** (a câmera do Digitalizar com IA, várias fotos seguidas), **Escolher fotos** (a galeria, várias de uma vez) ou **Escolher arquivo** (fotos e PDFs, vários de uma vez; o PDF com senha abre com as senhas cadastradas). Embaixo dos arquivos, o **Adicionar mais** abre o mesmo de novo. No computador, o **Ctrl+V** com uma foto ou um PDF copiado também anexa (o texto colado vai para a caixa, como sempre). Com um arquivo e a caixa vazia, o **Falar** fica ao lado do **Enviar**: o que você fala vai junto com os arquivos. No app do Home Assistant no Android, a galeria e os arquivos vêm um de cada vez (o app perde o que se escolhe de uma vez); use o Adicionar mais para o seguinte. A IA lê o arquivo para responder ("quanto deu essa nota?") e, se for o caso, propõe lançar ou pagar, com o mesmo cartão para confirmar. Na conversa fica só o nome do arquivo.

E ela faz, sempre pedindo confirmação: peça para **lançar** um gasto ou recebimento ("gastei 45 no mercado no cartão"), **pagar** uma conta que já está no app ("paguei a luz, 190 reais"; vale também para o fixo do mês e a fatura do cartão) ou **atualizar um saldo** e **aplicar** num investimento ("apliquei 500 na reserva"). A resposta traz um cartão com o que vai ser feito:

- **Confirmar** faz na hora, com as mesmas regras da leitura por IA (conta, categoria, cartão e fatura, parcelas). Se parecer repetido, abre a conferência antes.
- **Editar** abre a janela de sempre (a conferência da leitura por IA ou o Confirmar pagamento) por cima da conversa; salvar ou o Voltar do celular voltam para ela.

O microfone dentro da conversa (o botão redondo da direita, com a caixa vazia; escrevendo, ele vira o Enviar) dita a pergunta (precisa de uma fala para texto no Home Assistant, como no Falar). Ouvindo, ele vira o **Pronto** (manda o que foi dito) e o clipe dá lugar ao **Cancelar** (para o microfone sem mandar nada). A conversa fica guardada no app (as últimas 60 mensagens): fechou, abre de onde parou; **Nova conversa**, no alto, recomeça do zero. O Voltar do celular fecha a conversa. Usa a mesma IA de Ler com IA e respeita a chave **Usar IA**: desligada, o balão some.

## Imagens

Investimentos podem guardar imagens (comprovante, print do banco, extrato): no formulário, toque em **Guardar** em **Imagens guardadas**. Essa área só guarda; no investimento novo, quem lê com IA são os quadrinhos logo abaixo do nome (**Colar mensagem** e **Escolher fotos**), e a imagem lida também fica guardada. Ao editar um investimento também: **Guardar** só guarda a imagem, sem IA. Para a IA ler, use **Ler com IA** no Adicionar. As imagens ficam em `/data/fotos` e entram no backup.

## Rendimento no padrão de mercado

| Escolha | Exemplo | Como calcula |
|---|---|---|
| % do CDI | 110% do CDI | CDI × 110% |
| CDI + | CDI + 1,5% a.a. | (1 + CDI) × (1 + 1,5%) − 1 |
| Prefixado | 13,5% a.a. | taxa fixa |
| IPCA + | IPCA + 7% a.a. | (1 + IPCA) × (1 + 7%) − 1 |
| Selic + | Selic + 0,05% a.a. | (1 + Selic) × (1 + 0,05%) − 1 |
| Poupança | — | 0,5% ao mês + TR (com Selic acima de 8,5%) |
| Estimado | 10% a.a. | sua estimativa (ações, FIIs, ouro); não corrige o valor sozinho |
| Sem rendimento | — | o valor fica parado |

**Dinheiro em espécie**: escolha o tipo Dinheiro; o formulário só pede nome e valor (sem banco, sem rendimento).

**Ouro**: escolha o tipo Ouro. Ele vem com Estimado de 10% a.a.; troque pela valorização que você espera. Com Descontar IR, 15% sobre o ganho. Atualize o valor com a cotação de vez em quando (ou pelo Atualizar saldos).

O valor de hoje é estimado a partir do último valor informado, contando dias úteis (base 252, sem os fins de semana e os feriados nacionais). Atualize o valor de vez em quando com o saldo do banco; o app avisa quando passa de 2 meses.

Os índices (CDI, Selic, IPCA 12 meses e TR) vêm do Banco Central a cada 12 horas e ficam em **Mais › Índices e oportunidades › Índices de mercado**, onde também dá para digitar à mão. Eles só aparecem nos Avisos da Agora se o Banco Central passar mais de 3 dias sem responder (**Índices sem atualizar**).

## Benefícios

Em **Mais › Benefícios**, o que você ganha por pagar um plano ou ter um cartão: salas VIP, créditos, seguro viagem… Cada benefício fica ligado ao que o sustenta: um **fixo** (a assinatura) ou uma **conta** de Mais › Bancos (com o nível da conta ou do cartão), e a lista fica agrupada assim. Cada grupo fecha num toque no título; **Fechar tudo** e **Abrir tudo**, logo acima dos grupos, fecham ou abrem todos. Em **De onde vem**, escolha **Nenhum**, **Conta** ou **Fixo**: as contas aparecem em botões (o banco e a pessoa, com a cor do banco); os fixos, numa caixa de seleção, que com 8 ou mais tem o **Procurar**. Com uma conta escolhida, **Quais cartões** diz de qual cartão dela o benefício vem (**Nenhum**, de início, **Débito** ou **Crédito**); o cartão aparece na linha do benefício.

- **Benefícios Gerais** e **Benefícios de Cartões**: os benefícios de uma conta com cartão de crédito ficam no cartão **Benefícios de Cartões**, um grupo por cartão, com o **Identificar** embaixo de cada um (só com a IA ligada; abre o **Ler com IA** já com a conta em **De onde vêm**, o mesmo do Editar banco, abaixo). Só aparecem os cartões que têm benefício; para cadastrar um, use o **Adicionar** do alto. Os outros (os fixos, as contas sem cartão, os sem origem e as milhas) ficam em **Benefícios Gerais**.
- **Vários de uma vez**, no fim dos Benefícios de Cartões, dos Benefícios Gerais e do **Para ganhar mais**, só com a IA ligada: a IA procura, um por um e em segundo plano, o que cada cartão (ou cada fixo e cada conta sem cartão) dá, como o Identificar; no Para ganhar mais, em todas as contas e fixos, o que cada um pede para você ganhar mais. **Todos** procura em todos; **Os que faltam**, só nos que ainda não têm benefício (no Para ganhar mais, oportunidade). Enquanto procura, a barra mostra quantos já foram, e o **Parar** guarda os já procurados. Nada é cadastrado sozinho: o que ela acha fica em **Para conferir** (uma faixa que abre e fecha, com a contagem; o aparelho lembra), acima do Vários de uma vez, um por conta ou fixo (com **Procurar sozinho**, em **Mais › Configurações › Opções › Benefícios**, a IA procura de tempos em tempos, no **Horário** e **A cada** 7, 15 ou 30 dias (ou de 1 a 365, no **Outro**), e avisa no celular de **Quem recebe** quantos benefícios novos achou e de onde; o que já está cadastrado não volta para conferir); tocar abre a conferência do Identificar (o que ela achou fica no lugar do que a conta já tinha), e o **X** redondo à direita (**Descartar**) tira da lista. Três falhas seguidas da IA param a procura, com o porquê.
- **Tipo**: **Quantidade** (ex.: 6 salas VIP por ano; o **✓** redondo à direita, o **Usei 1**, desconta e mostra "restam 5"), **Saldo** (ex.: US$ 100 de créditos por mês; o **✓**, o **Usei**, pergunta quanto) ou **Vantagem** (sem contagem).
- **Renova** todo mês, todo ano, de tantos em tantos dias ou meses (no **Outro**) ou não renova, a partir da data em **Renova a partir de** (o aniversário do plano ou do cartão): no dia, o que foi usado zera. **Vale até** (opcional) é o último dia do benefício.
- Toque no nome para editar: em **Usos deste período** (que fecha pelo título, com quantos foram usados ao lado), dá para tirar um que foi lançado por engano. O **Explicar com IA** fica no fim da janela.
- **Identificar benefícios** (só com a IA ligada): em **Editar banco**, em cada conta, e no fim de uma assinatura (um gasto fixo da categoria **Assinaturas**), abre o **Ler com IA** já com a conta ou o fixo em **De onde vêm**; embaixo do botão, quantos benefícios ele já tem. Num fixo de outra categoria (a conta de luz, o mercado), o botão não aparece; o **Ver os N benefícios** continua quando o fixo já tem algum. O que ele acha fica **no lugar** do que a conta ou o fixo já tinha: os benefícios e as oportunidades de antes saem (as milhas ficam), e um benefício com o mesmo nome continua com os usos de antes; por isso vem tudo marcado, e a conferência diz quantos saem. Ao cadastrar, volta para o banco ou para o fixo. O **Ler com IA** da tela Benefícios, com um print de um benefício só, acrescenta, sem tirar nada. Sem print, texto nem página, o **Ler com IA** pede à IA **Para pesquisar na internet** (Integrações › IA) o que o site oficial diz hoje do banco, do nível e do cartão da conta (ou do plano do fixo); a conferência avisa para olhar no app ou no site antes de cadastrar. Os bancos trocam os nomes e os valores dos níveis, então use uma IA com a busca na web ligada: sem ela, a IA responde de memória e pode trazer um nível que já mudou. Numa conta, a leitura também traz o **próximo nível** e quanto ele pede investido; marcado, vai para **Próximo nível** e **Investimento pedido**. A leitura também diz o que é cada benefício e para que serve, e o site oficial quando a IA conhece (só fica se abrir); no formulário do benefício, **O que é** e **Site** (com **Abrir** o site) e **Explicar com IA** (pesquisa na internet como ele é hoje, pela IA **Para pesquisar na internet**; sem achar, a IA **Para conversar** explica pelo que sabe), para os já cadastrados. O que a IA escreveu abre o campo **O que é**; se não deu, o motivo fica escrito embaixo do botão. Embaixo, **Ver os N benefícios** abre os benefícios da conta ali mesmo (o **Usei** vale ali; tocar abre para editar).
- **Ler com IA** (só com a IA ligada), nos quadrinhos logo abaixo do nome, no **Novo benefício** (colar uma imagem ou soltar o arquivo na janela também lê): em vez de cadastrar um por um, mande um print ou uma foto da tela de benefícios do app do banco, o PDF do regulamento, cole o texto ou o endereço da página oficial do cartão ou do plano. Escolha antes o **De onde vem** do Novo benefício (o fixo ou a conta): numa página com vários cartões ou níveis, a IA fica só com os do seu. Sem escolher, cada benefício vem com a origem que o print ou o texto mostra (o banco e a pessoa, ou o nome da assinatura); na conferência, aparece «· de Banco Azul · Ana» ao lado. O que não diz de onde vem fica sem origem, e dá para escolher depois no benefício. Da página e do texto só entra o que está escrito lá, e a quantidade ou o valor precisa estar no trecho (senão o benefício entra como vantagem, sem o número); preço e anuidade não contam. Na conferência, desmarque o que não quiser (o que já está cadastrado vem desmarcado) e toque em **Adicionar**: cada um renova a partir de hoje, e dá para ajustar depois. Depois de adicionar, fecha também o Novo benefício. No **Editar benefício** (quantidade, saldo ou vantagem), os mesmos quadrinhos ficam no mesmo lugar, e o que a IA lê vai para o próprio benefício, para conferir e salvar: o do mesmo nome, ou o primeiro que ela achou. Entram o tipo, **Quantos** ou o **Valor** e o **Renova** quando a IA achou o número (uma vantagem lida não apaga o número de antes), e a observação, o que é, o site e de onde vem só onde estavam vazios. Num saldo que não renova, o valor lido é o que resta hoje: o **Desde** passa para hoje, e os usos de antes ficam guardados sem contar. O aviso diz o que mudou. O **Explicar com IA** é outra coisa: fica sempre embaixo, no formulário de um benefício, e diz o que ele é. Páginas que só mostram os benefícios dentro do app do banco, ou depois do login, não dão para ler: mande um print.
- **Na Agora**: "Benefício para usar" quando o que sobrou vence em até 30 dias (antes de renovar ou da validade), e "Benefício que vai parar" quando o fixo acabou ou a conta saiu de Bancos.
- Os fixos (Mais › Fixos) e os bancos mostram quantos benefícios têm.

### Milhas

Em **Cadastrar**, o tipo **Milhas** é um programa de milhas ou pontos de uma pessoa (cada pessoa com o seu). Os programas ficam no alto da lista, no grupo **Milhas**: o saldo, o nível, as milhas que vencem primeiro e quantas trocas já dão.

- No tipo **Milhas** (o título continua **Novo benefício** ou **Editar benefício**): **Nome** do programa, **De quem** e **Saldo e nível**. O saldo é o de hoje: ao mudar, os resgates de antes saem da conta.
- **Próximo nível**: o nome, quanto ele pede (**Milhas** ou **Trechos**) e quanto você já tem; embaixo, quanto falta. Como os outros campos, **Saldo e nível** e **Próximo nível** fecham pelo título; fechados, mostram o que está escrito.
- **Milhas que vencem** e quando. Os lotes que vencem depois (lidos pela IA) ficam embaixo, com o X para tirar.
- **Cartão que acumula** (opcional): a conta de Mais › Bancos com cartão.
- **Ler com IA** (só com a IA ligada), nos quadrinhos logo abaixo do nome, também ao editar:
  - um **print** ou uma **foto** da tela do programa (no app ou no site) traz o saldo, o nível, as milhas qualificáveis e as que vencem;
  - a **página oficial** do programa (o endereço) ou um texto colado trazem as vantagens do nível, o que o próximo nível pede, a tabela de troca e como trocar. Só entra o que está escrito lá, com o número no trecho.
  - O que a IA leu vai para o formulário: confira e salve. O saldo de um programa não sai de uma página pública: vem do print ou digitado.
- **Para trocar**: as trocas da tabela, da mais barata para a mais cara, cada uma com "já dá" ou quanto falta.
- **Resgatei** pergunta quantas milhas saíram e desconta do saldo; os resgates aparecem no formulário e dá para tirar um lançado por engano.
- O próximo nível aparece nas **Oportunidades** ("faltam 21.800 · tem 3.200"); tocar nele abre o programa.
- **Na Agora**: "Milhas que vencem" quando um lote vence em até 60 dias (também no CronologIA, com a integração ligada).
- Na **Conversa**, a IA sabe o saldo, o nível, o que vence e as trocas que já dão.

### Oportunidades (nos Benefícios)

Embaixo dos benefícios, **Oportunidades** mostra o que falta para ganhar mais, do mais perto para o mais longe:

- **Investindo**: ter um valor no banco (ex.: anuidade grátis com R$ 50 mil investidos). Conta o que a pessoa da conta tem investido no banco, como no card do investimento: "faltam R$ 5.000 · tem R$ 45 mil". Em **Quais cartões**, diga a qual cartão a oportunidade vale (ex.: anuidade grátis no crédito), ou deixe em **Nenhum**. O **Próximo nível** de cada conta (Mais › Bancos › Editar banco) entra sozinho; tocar nele abre o banco.
- **Gastando**: gastar um valor por mês pela conta (ex.: sala VIP gastando R$ 3 mil por mês). Escolha a conta e, embaixo, em **Quais cartões**, o que conta: **Nenhum** (de início) é todo gasto da conta, no débito e no crédito; ou só o **Débito**, só o **Crédito** ou os dois. No crédito, conta as faturas dos 3 meses antes deste, sem o pagamento da própria fatura (um estorno desconta); no débito, os gastos da conta fora do cartão, sem os fixos, os ajustes, os aportes e o pagamento da fatura. Com os dois, a média é a soma: "faltam R$ 500 · média R$ 2.500". O valor pedido por ano, ou a cada tantos meses, vira por mês.
- **Outro plano**: um plano mais caro da mesma assinatura (ex.: o de 2 TB por R$ 130 em vez de R$ 110): "+R$ 20,00 por mês".
- O que já dá fica no fim, com **Já dá**. Sem como saber, a linha diz o porquê (a conta não tem esse cartão, sem gastos nos últimos 3 meses).
- **Nova oportunidade** (no **Adicionar** do alto, em **Oportunidade**): o que ganha (do seu jeito, sem sugestões), como (Investindo, Gastando ou Outro plano), a conta (com os cartões, no Investindo e no Gastando) ou a assinatura (numa caixa de seleção, com o **Procurar** quando há muitas), e o valor (no Gastando e no Outro plano, por mês, por ano ou, no **Outro**, a cada tantos meses ou anos); embaixo, quanto você tem e quanto falta. Toque numa para mudar; a lixeira fica embaixo, à esquerda do **Salvar**.
- A leitura com IA (os quadrinhos logo abaixo do nome na **Nova oportunidade** e no **Novo benefício**) e **Identificar benefícios** também acham as oportunidades na página, no print ou no texto do banco ou do plano: elas vêm na conferência, embaixo dos benefícios, em **Oportunidades**. Da página e do texto só entra o que está escrito lá, com o valor no trecho. Numa assinatura, a IA sabe quanto você paga e traz só os planos mais caros.
- Na **Conversa**, a IA também vê as oportunidades e quanto falta para cada uma.

### Assinaturas em promoção

Com a IA ligada, as Oportunidades começam por **Assinaturas em promoção**: as assinaturas de vídeo, música e jogos (Netflix, Prime Video, Disney+, HBO Max, Globoplay, Paramount+, Apple TV, YouTube Premium, Crunchyroll, Rakuten Viki, MUBI, Spotify, Deezer, Apple Music, Amazon Music, Xbox Game Pass, PlayStation Plus, Nintendo Switch Online, GeForce NOW, Boosteroid, Blacknut, EA Play, Ubisoft+, Apple Arcade e Google Play Pass) com preço promocional na página oficial.

- **Nos seus aparelhos**: com o InventarIA (e **Somar os bens** ligado), o app olha os itens da casa (a TV Samsung ou LG, a Google TV, o Fire TV, o Xbox, o PlayStation, o Nintendo Switch, o celular Android ou o iPhone) e fica só com as assinaturas que funcionam neles. Todo celular conta: o que tem app no Android e no iPhone sempre entra. As que não funcionam em nenhum ficam de fora. Sem o InventarIA, todas.
- **Só a página oficial**, de quanto em quanto tempo você escolhe em **Mais › Configurações › Opções › Oportunidades**: com o **Avisar no celular** ligado, no **Horário**, todo dia ou **a cada** tantos dias; desligado, quando você abre a tela e a última conferência passou desse tanto de dias. O app abre a página de cada uma, e a IA lista os planos e as promoções. O app confere o preço em reais na página (a frase pode vir com outras palavras), e só vale o preço por tempo limitado (Black Friday, os primeiros meses mais baratos, até uma data) e mais barato que o preço de sempre. A IA só é chamada quando os preços da página mudaram desde a última vez.
- **Busca da IA**: alguns sites só mostram o preço em reais no navegador, depois de rodar os scripts (o app recebe a página sem preço, ou em dólar ou euro), e outros não deixam o app abrir a página. Para esses, a IA **Para pesquisar na internet** busca na web (a IA precisa ter a busca na web ligada, como a do Google): primeiro no site oficial do serviço e, sem o preço lá, em outras páginas de agora (notícias, lojas, operadoras, comparadores). Só vale o que tem o preço em reais no trecho, com as mesmas regras da página. O preço visto fora do site oficial é conferido: o app abre a página e procura o valor; se ela abre sem ele, o preço fica de fora. A linha diz **pela busca da IA** e, fora do site oficial, onde foi visto (**em exemplo.com.br**); tocar abre a página onde a IA viu. A busca é feita de 3 em 3 dias, no máximo.
- **Promoções de parceiros**: a mesma IA **Para pesquisar na internet** procura, de 3 em 3 dias, as promoções das suas assinaturas fora do site oficial (uma loja, um banco, uma operadora). Valem as mesmas regras: o preço em reais no trecho que a IA viu, por tempo limitado e mais barato que o de sempre. A linha diz onde ela foi vista (**em Loja Exemplo**), e tocar abre essa página. Uma promoção igual à do site oficial aparece uma vez só.
- **Planos de vários meses**: a página que vende por 3 meses ou por ano («R$ 200,00 / ano») também é conferida, pelo total escrito. O plano anual com o desconto escrito na página («economize 44%») aparece como promoção, com o preço por mês, o total e quanto sai a menos que o plano mais curto («no plano de 12 meses · R$ 200,00 · 44% a menos»). Sem o desconto escrito, o anual de sempre não é promoção.
- Cada promoção mostra o preço por mês, o de sempre ("de R$ 29,90"), o plano, por quantos meses, para quem vale e até quando, se a página disser, e quanto você paga hoje, se a assinatura está nos fixos. **nova** marca as que apareceram nos últimos 7 dias. Tocar abre a página oficial para assinar.
- Embaixo: quantas foram conferidas e quando, os seus aparelhos, **Sem como conferir (n)** e o botão **Conferir agora**. Enquanto confere, a linha diz qual assinatura está sendo conferida e quantas faltam («Conferindo Netflix · 3 de 12»), com a barra do que já foi; as Oportunidades (o Tesouro Direto, cada banco e a busca na internet) e as Dicas de economia mostram o mesmo. Em **Sem como conferir** (duas colunas na tela grande) ficam as que não deu para conferir, com o motivo: o site não deixa o app abrir a página, o preço em reais só aparece no navegador (e a IA não busca na web), ou nem a busca da IA achou o preço por mês (como um serviço que só vende por 3 meses ou por ano). Sem a busca na web, **Promoções de parceiros** também fica ali.
- A promoção nova também aparece nos **Avisos** da Agora (e no Agora do CronologIA) por 7 dias e, com o **Avisar no celular** das Oportunidades ligado, vai para quem está em **Quem recebe**, uma vez cada, junto com as oportunidades de investimento. Tocar no aviso abre as Oportunidades.
- As promoções costumam valer para quem assina pela primeira vez ou volta depois de cancelar: confira na página antes de assinar.

## Oportunidades de investimento

**Buscar as oportunidades** (Mais › Configurações › Opções › Oportunidades; ligado, menos numa instalação nova): desligado, o app não busca o Tesouro nem as páginas dos bancos, a IA não lê nada para elas, e somem o cartão do Invest, o **Avisar no celular**, as **Assinaturas em promoção**, a ferramenta **oportunidades** do CorrerIA e as oportunidades da Conversa e do relatório.

Em **Mais › Índices e oportunidades › Oportunidades**, as taxas de hoje do **Tesouro Direto** (Selic, Prefixado e IPCA+; Renda+ e Educa+ ficam de fora), separadas em três famílias: **Pós-fixado** (em % do CDI), **Prefixado** (% ao ano) e **IPCA+**. Em cada família aparecem as 3 melhores (**Ver mais** mostra todas).

- **Alvo**: ao lado do nome de cada família, a taxa que você quer (ex.: 120% do CDI, 15% ao ano, IPCA + 7,5%). O que chega ao alvo fica verde, com **No alvo**. Sem alvo, vale o que rende mais que o melhor dos seus investimentos daquela família (**Melhor que os seus**); sem investimento seu na família, nada. O **X** ao lado tira o alvo.
- Cada família fecha pelo título; o **Abrir tudo** e o **Fechar tudo** ficam acima delas.
- **Como um CDB**: LCI e LCA não pagam IR, então aparecem também como o CDB que renderia o mesmo depois do IR do prazo até o vencimento (sem vencimento, 15%). Ex.: uma LCA de 94% do CDI que vence em pouco mais de um ano vale um CDB de 113,9%. O Tesouro Selic aparece também em % do CDI. O alvo compara com esse valor.
- **Quanto rende** (em verde, em cada linha): quanto o valor de **Simular com** (R$ 10 mil de início; o campo fica à direita, alinhado com os alvos) rende em 1 ano, já sem o IR (o de um CDB de 1 ano; LCI e LCA pelo equivalente em CDB), e a diferença para o seu melhor investimento da mesma família (os seus, não os de terceiros). Uma oferta de um banco onde você marcou um próximo nível (Mais › Bancos) mostra quanto falta para ele.
- **Ofertas dos seus bancos** (só com a IA ligada): o app lê a página de ofertas de cada banco cadastrado em **Mais › Bancos**. **Mercado Pago**, **Nubank**, **PagBank** e **Inter** já têm página pronta, achada pelo nome do banco; para outro banco, coloque o endereço em **Página de ofertas**, no próprio banco (no Nubank e nos outros com página pronta, o campo diz **Automática**, e um endereço ali vale no lugar da pronta). Nas Oportunidades, "Ofertas dos seus bancos" mostra quantas ofertas cada um tem, e "Sem página de ofertas" mostra os bancos sem página: tocar no nome abre o banco. A IA lista as ofertas; cada taxa só vale se estiver escrita na página. Entram CDB, RDB, LC, LCI, LCA e as caixinhas e cofrinhos das contas, com a condição de cada taxa (ex.: "clientes Ultravioleta"); fundos, debêntures, CRI e CRA ficam de fora. Páginas que só mostram as taxas dentro do app do banco, ou depois do login, não dão para ler.
- **Busca na internet** (só com a IA ligada): o banco sem página, ou com uma página que não abre ou não mostra as taxas, vai para a IA **Para pesquisar na internet** (Integrações › IA), que procura as ofertas dele publicadas nos últimos 15 dias (a vitrine do banco, uma notícia). Cada oferta só vale com a taxa escrita no trecho e a página de onde veio; o app abre essa página e, se ela abrir e não tiver o trecho, a oferta fica de fora. A busca é uma vez por dia (ou no **Conferir agora**). Nas Oportunidades, **Pela busca na internet** diz quantas ofertas cada banco teve, e cada oferta diz o banco, onde foi vista e quando. Sem uma IA com a busca na web ligada no Home Assistant, a linha avisa.
- As taxas do Tesouro vêm da tabela **Investir** do site do Tesouro Direto (se ela não abrir, dos dados abertos do Tesouro Transparente, do dia útil anterior) e valem uma hora; as páginas são lidas uma vez por dia. **Conferir agora** busca tudo de novo.
- **Avisar no celular** (Mais › Configurações › Opções › Oportunidades; vem desligado; vale também para as assinaturas em promoção): no **Horário** escolhido (10:00 de início), todo dia ou **a cada** tantos dias (de 1 a 30), o que chegou ao alvo (ou, sem alvo, rende mais que os seus) vai para o celular de quem foi escolhido em **Quem recebe**, como o aviso de prazos do ResolvIA (os celulares ligados a cada pessoa no Home Assistant). Cada oportunidade é avisada uma vez; de novo só se a taxa subir (0,10 no prefixado e no IPCA+, 1 ponto no % do CDI) ou se ela sair e voltar ao alvo. **Testar no meu celular** manda agora para o seu celular. Tocar no aviso abre as oportunidades.

## Recolhidos no fim

O que está parado (encerrado, vencido ou ignorado de propósito) fica numa seção fechada no fim, com a contagem, que abre num toque: **Nunca considerar** e **Ignorados** (Faturas por e-mail), **Pagamentos desconsiderados** (na conferência), **Encerrados** (Mais › Fixos e Mais › Benefícios). Ao sair do app, elas voltam a ficar fechadas.

## Uso da IA

Em **Mais › Configurações › Integrações**, a chave **Usar IA** liga e desliga tudo o que usa IA: Ler com IA, Ler recibo, Falar, Conversar com a IA, Atualizar saldos e a conferência de preços das dicas. Desligada, os botões somem nos aparelhos todos, e as dicas de plano anual também (o preço é conferido pela IA); as dicas de categoria acima da média e o **Trazer o extrato** continuam, porque não usam IA.

Logo abaixo, **Uso da IA** mostra quantas vezes o app usou a IA (os pedidos de hoje, dos últimos 7 dias e do mês), com um gráfico por dia (toque numa barra para ver o dia), no mesmo jeito do CorrerIA e dos outros apps (1.184.0: sem a lista Em 7 dias). O Home Assistant não informa tokens nem custo, então o app estima os tokens pelo tamanho do texto; pelo CorrerIA, vêm os tokens de verdade e o custo de cada pedido, e o cartão ganha o **Custo pelo CorrerIA**: o de hoje, dos 7 dias e do mês, e o do mês por tipo (como «GerencIA: Ler arquivo com IA» ou «GerencIA: Conversa por chat», 1.185.0), com quantos pedidos. O **Agrupar por** (1.184.0) junta essa lista por **Tipo e IA** (cada tipo com a IA, Claude ou Gemini), **Tipo** ou **IA**; o aparelho lembra a escolha. Os pedidos de antes da 1.184.0 não anotavam a IA: vão para a IA do dia quando o dia usou só o Claude ou só o Gemini pelo CorrerIA; com as duas, ou sem saber, aparecem como «IA não anotada» (1.185.0). A nota embaixo diz com os preços de que mês o CorrerIA estimou o custo, como «com os preços de novembro de 2026» (1.173.0; precisa do CorrerIA 1.141.0). Depois, recolhidas em **Onde ver o consumo e o saldo** (1.184.0), para cada IA em uso (a de conversar, a de fotos e a de pesquisar), o site onde ver o consumo e o saldo (o Google AI Studio, o Claude Console ou o da OpenAI); com todas pelo CorrerIA, só a nota do CorrerIA (o consumo e o custo no Uso da IA dele; o limite de cada app, em Chaves para os apps). No fim do cartão, **Últimos pedidos**, recolhidos (o que deu erro ou foi recusado pelo limite mostra o motivo, embaixo dele). No computador, o cartão ocupa a largura toda: tudo isso à esquerda e os Últimos pedidos à direita, já abertos (1.189.0).

## Sensores

Com **Criar sensores** ligado (em Mais › Configurações › Integrações › Sensores no Home Assistant; vem desligado), o app cria os sensores abaixo; a lista deles aparece num quadro embaixo da chave:

- `sensor.gerencia_patrimonio`: o seu patrimônio, sem o dinheiro de terceiros (atributos `seu`, `de_terceiros`, `com_terceiros`, `investimentos` e, com o InventarIA, `com_bens`)
- `sensor.gerencia_meu`
- `sensor.gerencia_terceiros` (atributo `por_pessoa`)
- `sensor.gerencia_rendimento_mensal`
- `sensor.gerencia_saldo_caixa`
- `sensor.gerencia_entradas_mes` (atributo `a_receber`)
- `sensor.gerencia_saidas_mes` (atributos `a_pagar` e `atrasado`)
- `sensor.gerencia_saldo_previsto_mes` (1.175.0): quanto sobra (positivo) ou falta (negativo) no fim do mês do caixa, o mesmo do **Fim do mês** da Agora, com `negativo_em` (o primeiro dia em que o caixa fica negativo, ou vazio), `mes`, `entra`, `sai` e `dia_a_dia` (o gasto do dia a dia que ainda deve vir)
- `sensor.gerencia_renda_comprometida` (1.175.0): a parte da renda do mês que vai em fixos, parcelas e assinaturas, em %, a mesma da **Renda comprometida** dos Gráficos, com `detalhe` e `sinal` (`ruim` quando passa de 70% ou sobe 3 meses seguidos); sem movimento no mês, fica desconhecido
- `sensor.gerencia_ia_hoje` (com a IA ligada; desligar a IA tira o sensor do Home Assistant): pedidos à IA de hoje, com erros, recusados pelo limite, tokens estimados, por tipo, últimos 7 dias e mês
- `sensor.gerencia_bens` (com o InventarIA): os bens da casa, já com a perda de valor (atributos `registrado`, `perde_por_ano` e `itens`)
- `sensor.gerencia_proxima_conta`: o valor da próxima conta a pagar (hoje ou depois), com `descricao`, `vencimento`, `dias` (quantos faltam), `tipo` (conta, fixo ou fatura), `conta`, `categoria`, `vence_hoje` (quantas), `a_pagar_7_dias` e `proximas` (as dos próximos 30 dias); sem nada a pagar, fica desconhecido
- `binary_sensor.gerencia_conta_vencida`: ligado com alguma conta vencida e não paga (dos últimos 2 meses), com `quantidade`, `total` e `contas`
- `sensor.gerencia_fatura_<cartão>` (um por cartão de crédito, pelo nome do banco e da pessoa: `sensor.gerencia_fatura_banco_azul_ana`): a fatura aberta, a que pega uma compra de hoje, com `fecha`, `vence`, `dias_para_fechar`, `fechada` (a que já fechou e falta pagar: `valor` e `vence`) e, com o limite preenchido em Mais › Bancos, `limite`, `usado` (as compras ainda não pagas), `disponivel` e `uso_limite` (%)

Eles são atualizados a cada alteração e a cada 15 minutos. Quando o Home Assistant reinicia, ele esquece os sensores: o app confere a cada 5 minutos e, se sumiram, manda todos de novo na hora. O `entradas_mes` e o `saidas_mes` levam o `last_reset` no começo do mês do caixa (1.175.0): o gráfico de estatística do Home Assistant não mostra a virada do mês como um valor negativo.

Exemplos de automação:

```yaml
# às 9h, um dia antes de vencer, um aviso no celular com o seu texto (o pronto fica em Opções › Fluxo de caixa)
triggers:
  - trigger: time
    at: "09:00:00"
conditions:
  - condition: template
    value_template: "{{ state_attr('sensor.gerencia_proxima_conta', 'dias') == 1 }}"
actions:
  - action: notify.mobile_app_celular_da_ana
    data:
      title: "Vence amanhã: {{ state_attr('sensor.gerencia_proxima_conta', 'descricao') }}"
      message: "R$ {{ states('sensor.gerencia_proxima_conta') }}"
```

```yaml
# o cartão passou de 80% do limite
triggers:
  - trigger: numeric_state
    entity_id: sensor.gerencia_fatura_banco_azul_ana
    attribute: uso_limite
    above: 80
actions:
  - action: notify.mobile_app_celular_da_ana
    data:
      message: "O cartão já usou {{ state_attr('sensor.gerencia_fatura_banco_azul_ana', 'uso_limite') }}% do limite."
```

```yaml
# o caixa vai ficar negativo antes do fim do mês
triggers:
  - trigger: state
    entity_id: sensor.gerencia_saldo_previsto_mes
    attribute: negativo_em
conditions:
  - condition: template
    value_template: "{{ state_attr('sensor.gerencia_saldo_previsto_mes', 'negativo_em') not in [none, ''] }}"
actions:
  - action: notify.mobile_app_celular_da_ana
    data:
      message: "O caixa fica negativo em {{ as_timestamp(state_attr('sensor.gerencia_saldo_previsto_mes', 'negativo_em')) | timestamp_custom('%d/%m') }}."
```

## Bens no InventarIA

Com o **InventarIA** (1.16.0 ou mais novo) no mesmo Home Assistant, os valores dos itens dele entram no patrimônio como **bens**: o placar da Agora mostra o total, com **Investido** e **Bens** separados, e os destaques têm **Bens da casa**, que abre os valores por categoria e por cômodo. Na **Carteira**, em Todos e em Meus, um cartão só de leitura mostra o total dos bens do InventarIA (o valor muda lá); a janela Bens da casa mostra quanto valem em 1, 5 e 10 anos. Para ver só os investimentos, ligue **Ocultar bens e imóveis** no Filtros do Investimentos (como o Descontar IR, começa desligado toda vez que o app abre). No Invest, em Tudo e em Só o meu, os bens também aparecem na **Divisão** (uma fatia à parte) e na **Evolução** (embaixo do Hoje e do Em N anos, que são só o investido, com a linha Bens perdendo valor e a coluna Bens na tabela por ano).

Cada categoria **perde** ou **valoriza** uma % por ano (de costume, veículos perdem 15%, eletrônicos 20%, móveis 10%, cozinha 10%, decoração 5%, roupas 25%; imóveis mantêm o valor), contada desde a data em que o valor do item mudou no InventarIA. Em **Mais › Configurações › Opções › Valor dos bens por ano**, cada categoria tem **Perde** ou **Valoriza** e a % ao lado: um imóvel que valoriza 5% ao ano fica com Valoriza e 5. A Agora, a Carteira, a Divisão e a Evolução mostram quanto os bens perdem ou ganham; em **Mais › Configurações › Integrações › Bens no InventarIA** dá para desligar **Somar os bens**.

**No InventarIA**: as mesmas taxas vão para lá. Ligando **Valor de hoje** no InventarIA (**Mais > Configurações > Integrações > GerencIA**, 1.46.0 ou mais novo), o patrimônio, os cômodos e o relatório de lá mostram o valor de hoje, com a mesma conta daqui. Mudou uma taxa aqui, muda lá.

**Bens de terceiros, ou seus sem o InventarIA**: em **Adicionar › Investimento**, tipo **Bens**. Só nome, valor e categoria (por exemplo, "Carro da mãe", Veículos): um total, sem cômodos. Ele perde a taxa da categoria por ano, a mesma da tabela. Os de terceiros não entram no seu patrimônio; os seus somam na coluna Bens do placar. Se quiser, **Separar o valor por categoria** divide o total pelas categorias (Imóveis, Veículos, Eletrônicos, Móveis…), e cada parte perde a taxa da sua. As categorias são as do InventarIA (as que você renomeou ou criou lá aparecem aqui), mais Imóveis e Veículos; uma categoria nova começa perdendo 10% ao ano, e dá para trocar para Valoriza na mesma tabela.

**Com o InventarIA fechado** (uma atualização, o Home Assistant subindo), o patrimônio segue com os bens da última leitura. O cartão **Bens no InventarIA** e a janela **Bens da casa** dizem de que dia são os valores, e o relatório e a IA também. Sem nenhuma leitura guardada, aparece **Sem os bens da casa: o InventarIA não respondeu.** embaixo do patrimônio. Quando ele volta, os valores de agora entram sozinhos em até um minuto, ou na hora no **Atualizar do InventarIA**.

**Imóveis**: começam em 0% (mantêm o valor). A construção se desgasta, mas o terreno não, e o preço de mercado costuma acompanhar a inflação ou subir, dependendo do lugar. Na tabela, uma taxa **negativa** faz a categoria **valorizar** por ano. A ligação é automática, pela chave que o InventarIA grava em `share/inventario`; nada muda lá. Os valores são lidos a cada 10 minutos (ou na hora, em **Atualizar**).

## Contas no CronologIA

O [CronologIA](https://github.com/diegozapella63/cronologia-ha) é o app de agenda da mesma família. Com os dois instalados no mesmo Home Assistant:

- as contas a pagar (com o **Copiar código**, quando há), os fixos e as faturas do cartão aparecem no calendário do CronologIA, no dia do vencimento, e no card **Contas a pagar** da tela Agora (atrasadas primeiro);
- **Paguei** no CronologIA dá baixa aqui: o fixo do mês vira um lançamento pago, a fatura fica toda paga e uma conta avulsa fica paga. Uma conta sem valor pede o valor aqui antes (1.202.4). **Desfazer** volta para "a pagar";
- um **aporte** pago lá também soma no investimento, como o **Apliquei** daqui, uma vez só, e o **Desfazer** tira o que somou. Ele entra no investimento já marcado no aporte ou, sem nenhum marcado, no único que você tem. Com mais de um e nenhum marcado, a conta fica paga e o investimento não muda: diga qual é uma vez, no **Apliquei**, e o app lembra nos próximos meses;
- os **Avisos** da Agora (as faturas que chegaram por e-mail ou pelo WhatsApp para conferir, os investimentos que vencem hoje ou amanhã ou que já venceram, os valores para atualizar, os índices parados e os benefícios para usar) aparecem no card **Avisos do GerencIA** da Agora do CronologIA; um toque lá abre o GerencIA na Agora ou nos Benefícios. As contas atrasadas e as que vencem logo ficam só no card Contas a pagar de lá;
- o modelo **Conta a pagar** do CronologIA cria a conta aqui: única (lançamento a pagar) ou fixa: todo mês, todo ano ou, no **Outro**, de tantos em tantos meses.

Recebimentos, ajustes de saldo e despesas descontadas do salário não aparecem como contas. Os aportes aparecem, porque são compromissos (contas a pagar do tipo Aporte).

A ligação não pede configuração. Ao iniciar, o GerencIA grava em `share/gerencia/integracao.json` o endereço dele na rede interna dos apps e uma chave, e o CronologIA (que lê a pasta `share`) usa essa chave para chamar o GerencIA. Quem já consegue ler a pasta `share` também lê os backups do GerencIA que ficam lá, então a chave não abre nada novo. O mesmo arquivo serve o **InventarIA**: o **Valor de hoje** dos bens (com a perda por ano daqui) e o **Lançar no GerencIA** de uma venda. Por isso o cartão se chama **Integrações com outros apps**. Para cortar a ligação, desligue o **Compartilhar com os outros apps** em **Mais › Configurações › Integrações › Integrações com outros apps**: o arquivo é apagado e a chave deixa de valer, para o CronologIA e para o InventarIA. O mesmo cartão mostra quando o CronologIA usou a ligação pela última vez.

O **OdisseIA** também usa esse arquivo: ele pergunta os nomes das assinaturas de agora (os fixos que o app reconhece como assinatura e os da categoria **Assinaturas**) para marcar os streamings da casa no **O que ver hoje**. Vão só os nomes, nunca o valor, a data, o cartão ou quem paga.

Rotas usadas pelo CronologIA (todas com `Authorization: Bearer <chave>`):

| Método | Rota | O que faz |
| --- | --- | --- |
| GET | `/api/integracao/contas?de=AAAA-MM-DD&ate=AAAA-MM-DD` | Contas do período e as atrasadas dos últimos 2 meses: `{id, tipo: conta\|fixo\|fatura, descricao, valor, vencimento, pago, atrasada, categoria, conta}`, as categorias de gasto e, em `repete` e `no_mes`, o que o `/nova` aceita. |
| POST | `/api/integracao/pagar` | `{id, valor?, data?}`: dá baixa, e um aporte soma no investimento. `data` é o dia em que a conta foi paga, de hoje até 60 dias atrás; sem ela, hoje. O `integracao.json` diz que aceita a data com `"paga_com_data": true`. |
| POST | `/api/integracao/desfazer` | `{id}`: volta para a pagar e tira do investimento o que o aporte somou. |
| POST | `/api/integracao/nova` | `{descricao, valor, vencimento, repete: nao\|mensal\|anual\|meses, cada?, no_mes?, categoria?}`. Com `repete: meses`, `cada` diz de quantos em quantos meses (de 1 a 120). Com `mensal` ou `meses`, `no_mes` é `ultimo_dia` ou `ultimo_dia_util`; sem ele, vale o dia do vencimento. Com `tipo: receita` e `pago: true`, um recebimento já recebido (a venda de um item do InventarIA). |
| GET | `/api/integracao/assinaturas` | Usada pelo OdisseIA: `{versao, assinaturas: [nome, …]}`, só os nomes das assinaturas que valem neste mês. |

## Conta de luz pelo consumo

Em **Mais › Configurações › Integrações › Conta de luz** o app liga um fixo (a sua conta de luz) a um medidor de energia do Home Assistant (um sensor que soma o consumo, em kWh, como o do painel Energia). Escolha o fixo, o medidor (cada um aparece com o aparelho e o cômodo dele no Home Assistant; com muitos, o **Procurar** no alto da lista acha pelo nome), o **Preço do kWh** e, se quiser, o **A mais (%)**, para o que o medidor não vê (iluminação pública, outras cobranças, uma parte da casa sem medição). A conta é: kWh do mês × preço × (1 + o percentual).

O cartão mostra os dois valores: **Até hoje** (o que já foi consumido neste mês) e a **Projeção do mês** (o mesmo ritmo até o último dia). O fixo deste mês fica com a projeção, atualizada algumas vezes por dia, e a observação do lançamento guarda os dois; depois de pago, o valor não muda mais. O valor fica travado na Despesa (com o cadeado) em todo mês ainda não pago desse fixo, também nos próximos: para pôr o valor que veio na conta, marque como **Pago** e o campo abre. Num mês que ainda não começou, o campo mostra a estimativa pelo consumo deste mês; o valor certo entra sozinho quando o mês começar. Em **Mais › Fixos**, a linha desse fixo mostra o valor do mês com **projeção** embaixo (depois de pago, **este mês**), e ele entra no total dos gastos.

O preço do kWh: com a IA ligada, escreva a cidade (ou a distribuidora) e toque em **Buscar o preço com IA**: a IA de pesquisar na internet procura a tarifa residencial com os impostos e a bandeira do mês e preenche o campo. Confira com a sua conta (o total dividido pelos kWh) e mude se precisar. Sem a IA, é só escrever o preço.

Em **Buscar o preço a cada**, escolha de quanto em quanto tempo o app faz essa busca sozinho: **Nunca** (de início), **7 dias**, **15 dias**, **30 dias** ou **Outro** (de 1 a 365 dias). A conta do mês já usa o preço novo. Com um prazo escolhido, ligue **Avisar no celular** e escolha **Quem recebe**: quando o preço muda (pelo menos um centavo), essas pessoas recebem o aviso com o preço de antes e o de agora. **Testar no meu celular** manda um aviso de exemplo para você. Se a busca falha, o preço de antes fica, e o app tenta de novo no prazo seguinte.

## Salário por hora

Para quem recebe pelas horas trabalhadas. Funciona como a Conta de luz: em **Mais › Configurações › Integrações › Salário por hora**, logo depois da Conta de luz, ligue **Atualizar o fixo pelas horas** e escolha o **Fixo (o salário)**, o recebimento fixo a que as horas ficam ligadas (cadastrado em Caixa › Fixos), o **Valor da hora** e a **Estimativa** de horas do mês (160 de início; por exemplo, 200).

**Avisar no celular** (no mesmo cartão, com o Atualizar o fixo pelas horas ligado): lembra de lançar as horas do dia. Escolha o **Horário**, os **Dias** da semana (de segunda a sexta, de início) e **Quem recebe**. No horário, se as horas de hoje ainda não foram lançadas (e o dia não está marcado com **Não trabalhei**), o aviso chega uma vez; o toque abre o Horas trabalhadas. **Testar no meu celular** manda o aviso agora para o seu celular.

O cartão fica só com essas configurações. Para dizer que o salário entrou, use o ✓ dele no Caixa, como em qualquer recebimento.

As horas de um mês viram o salário do mês seguinte: as de novembro entram no salário que cai em dezembro. No **Agora**, o cartão **Horas** (logo antes do Fim do mês) mostra a previsão do mês, quanto ela dá no salário e quando ele entra. **Lançar horas** pede as horas do dia (8, 7,5 ou 7:30), o dia (até hoje) e uma observação; com o **Início**, o **Fim** e a **Pausa** (sem pausa, 30 min, 1 h, 1h30 ou, no **Outro**, quantos minutos ou horas foram), as horas saem sozinhas: das 07:30 às 17:30 com 1 h de pausa dá 9 h; embaixo, já mostra como o mês fica com elas. **Ver horas** lista as linhas de cada mês, com o total e a média; um toque numa linha muda ou apaga.

**Dias sem horas**: o dia útil que passou sem nenhuma hora lançada aparece nos **Avisos** do Agora (**2 dias sem horas**) e soma no número em vermelho. Toque na linha: cada dia tem **Lançar**, que abre o Lançar horas naquele dia, e **Não trabalhei** (férias, folga, emenda de feriado), que tira o dia da conta sem mudar a previsão nem o salário. No **Ver horas**, o dia marcado aparece com o **Desfazer**. Contam os dias deste mês até ontem e, enquanto o salário das horas do mês passado não foi recebido, os do mês passado; o de hoje entra depois do **Horário** do Avisar no celular, se ele está ligado. Ficam de fora os dias antes da sua primeira hora lançada e o mês com mais de 24 h numa linha só (o total da semana ou do mês).

Em **Mais › Relatório › Financeiro**, a chave **Apontamento de horas** (desligada de início) põe as horas do mês passado e do mês de hoje, dia a dia, com o total e o que dá no salário, no relatório e no PDF.

A previsão usa a média por dia útil: as horas lançadas divididas pelos dias úteis que já passaram (de segunda a sexta, sem os feriados nacionais; hoje só conta se já tem horas), vezes os dias úteis do mês. Lançou 75 horas em 10 dias úteis num mês de 22? São 7,5 h por dia e 165 h no mês. Antes da primeira hora do mês, vale a estimativa.

O salário do mês seguinte fica com a previsão e muda sozinho a cada lançamento; o deste mês fica com as horas do mês passado. Como na conta de luz, o valor fica travado (com o cadeado) enquanto o salário não for recebido: para pôr o valor que entrou, marque como **Recebido**. O valor padrão do fixo vira a estimativa vezes o valor da hora.

No CorrerIA 1.105.0, a linha **Horas** do **Hoje nos apps** tem o botão **Adicionar**, que abre o Lançar horas daqui sem sair de lá. A IA também lança ("lança 8 horas hoje"), apaga, mostra as horas do mês e os dias sem horas, marca o dia em que você não trabalhou e muda o valor da hora e a estimativa.

## O mês fecha

Em **Mais › Configurações › Opções › Fluxo de caixa**, **O mês fecha** diz até que dia vai o mês do Caixa: **No último dia** (o de sempre), **Num dia fixo** (de 1 a 28) ou **No salário** (o dia em que o recebimento escolhido entra). Assim, se o salário de novembro cai em 10 de dezembro, a fatura de 3 de dezembro ainda é de novembro: com o dia 10, «novembro» vai de 11/11 a 10/12.

Até o dia 15, o mês vai do dia seguinte do mês anterior até esse dia do mês que vem (com o dia 10, novembro vai até 10/12); do 16 em diante, termina no próprio mês (com o dia 20, novembro vai de 21/10 a 20/11). No salário, o fim é o dia em que o salário daquele mês entrou (ou, ainda sem o lançamento, o dia do fixo). O **Caixa** (o mês, o que entrou e saiu, o saldo no fim), o **Fim do mês** do Agora, a previsão de gastos e o **Limite por mês** das categorias contam o mês assim, e embaixo do nome do mês aparece de que dia a que dia ele vai.

## Câmbio do Banco Central

Na conta de um banco com **cartão de débito ou crédito global**, embaixo da Moeda aparece a cotação de hoje (dólar, euro ou libra): é a cotação de venda que o Banco Central publica, sem chave nem cadastro. Pelo CorrerIA dá para perguntar a cotação, converter um valor e lançar um gasto dito em outra moeda: ele entra em reais pela cotação de hoje e a observação guarda o valor na moeda. No cartão o valor da fatura sai um pouco diferente (a cotação do banco e o IOF): confira quando a fatura chegar.

## Cotações da B3

Para ações, fundos imobiliários, ETFs e BDRs. No investimento do tipo **Ações/FII**, preencha o **Código na bolsa** (como PETR4 ou MXRF11) e a **Quantidade**: o valor passa a ser a quantidade vezes a cotação, e você não precisa mais atualizar à mão. Cada papel é um investimento.

As cotações vêm da [brapi](https://brapi.dev). Crie uma conta grátis lá, copie a chave (o token do painel) e cole em **Mais › Configurações › Integrações › Cotações da B3 › Salvar e testar**. O app busca de 6 em 6 horas nos dias de semana (uma consulta por código, até 40 códigos; o plano grátis dá 15 mil consultas por mês) e o **Atualizar agora** busca na hora. A chave fica só no seu Home Assistant (a tela mostra só o fim dela) e não entra nas exportações nem nos backups da pasta share. As cotações do plano grátis têm atraso; servem para acompanhar o patrimônio, não para negociar. Sem a chave, o investimento continua como antes, com o valor que você informa.

## O que o app aprende com o uso

Sem gastar a IA, só com o que já está lançado:

- **Categoria**: ao escrever a descrição de um lançamento novo, a categoria vem com a mais usada nos últimos com a mesma descrição (o mês, os números e os acentos não contam: "Luz de outubro" e "Luz de novembro" são a mesma). Sem nenhum igual, vale a dos que começam pela mesma palavra, se quase todos concordam. Corrigir a categoria de um lançamento ensina o app; os deixados em Outros não ensinam nada. Enquanto você não escolhe, a categoria acompanha o que você escreve; depois que escolhe, fica a sua.
- **Gasto previsto no mês** (Agora, no cartão do Caixa, para quem tem investimentos cadastrados; logo acima do **Saldo hoje** e, no computador, os dois na mesma linha): soma o que já saiu, o que está marcado até o fim do mês (fixos, parcelas e contas lançadas) e o dia a dia que ainda deve vir, pela média por dia dos gastos soltos dos últimos 3 meses (sem os descontos na fonte, que já saem do salário). Ao lado, quanto fica acima ou abaixo da média desses meses.

## CorrerIA (WhatsApp e qualquer IA com MCP)

O [CorrerIA](https://github.com/diegozapella63/correria-ha) é um app da mesma família que junta os apps da casa no **WhatsApp** (o contato da CorrerIA Code) e em **qualquer IA com MCP** (o Claude, o Gemini, o ChatGPT…). Com **Mais › Configurações › Integrações › CorrerIA** ligado (vem desligado), eles leem e mudam as finanças pelo GerencIA, com os seus dados:

- **Ler**: o resumo de hoje (com os gastos até hoje contra os do mês passado), os lançamentos de um período (com os gastos por categoria), os **gastos de um mês contra outro** (o que mais subiu), os **gastos do mês por categoria** (como o gráfico Por categoria do Caixa, com o **Limite por mês** de cada uma), a **previsão de gastos do mês** (o que já saiu, o que está marcado e o dia a dia que ainda deve vir, contra a média), os **gastos fora do padrão** do mês (o que veio mais caro que o costume, o que parece lançado duas vezes e a compra grande que não é de costume; sem gastar a IA), a **projeção** dos investimentos (com ou sem aporte mensal), as contas a pagar e as faturas, os investimentos, os cadastros (contas, cartões, categorias, fixos), as **faturas do e-mail para conferir** (com as fotos e PDFs do WhatsApp: as mesmas do aviso da Agora, linha por linha), os **benefícios** (o que sobra de cada um, as milhas, o que vence e o que falta para o próximo nível) e as **oportunidades** (os investimentos que passam do que você quer e as assinaturas em promoção, como em Mais › Oportunidades) as **dicas de economia** das assinaturas (quanto sobra por ano no plano anual) e as **assinaturas** dos fixos (quanto cada uma custa por mês, o dia e o plano, quando o app sabe). Ex.: "quanto gastei com mercado em outubro?", "o que vence esta semana?", "tem algum e-mail para revisar hoje?", "minhas milhas vencem?", "tem algo estranho nos gastos?".
- **Gravar**: lançar um gasto ou recebimento (também parcelado ou no cartão), editar ou apagar um lançamento (num fixo, só o daquele mês), **mudar a categoria ou a situação de vários de uma vez** (como o Selecionar do Caixa), mudar ou apagar uma categoria (também o **Limite por mês**), mudar um banco ou a conta dele, marcar uma conta, um fixo ou a fatura como paga (ou desfazer; um aporte soma no investimento, e a diferença para o total do banco entra na fatura), atualizar o saldo de um investimento (saldo, aporte ou resgate), cadastrar um investimento, cadastrar um fixo, ajustar o saldo do caixa, **mudar um fixo** de agora em diante, **encerrar ou apagar um fixo**, **usar um benefício** (ou resgatar milhas), **atualizar o saldo de milhas**, **cadastrar um programa de milhas**, **transferir de um investimento para outro** e **apagar um investimento**, **cadastrar, mudar ou apagar uma oportunidade dos benefícios** (o que você ganha investindo ou gastando tanto), **conferir agora** as dicas, as oportunidades, as promoções, as cotações da bolsa ou as faturas do e-mail, **fazer um backup** na pasta share e ligar ou desligar o **Criar backup sozinho**, ligar, desligar ou ajustar o **Avisar no celular** das contas e dos investimentos que vencem, mudar os **cartões adicionais** e o **cartão global** de uma conta, mudar **quanto um tipo de bem perde por ano**, **dispensar uma dica** (ou trazer as dispensadas de volta), criar e tirar as **regras de remetente** das faturas por e-mail, **criar uma categoria**, **cadastrar um banco ou conta** e **lançar ou ignorar uma fatura do e-mail** (como o Conferir lançamentos da tela: todas as linhas que valem ou só as que você disser; as que ficarem continuam para conferir). Ex.: "lança 45,90 de mercado no cartão do Banco Azul", "paguei a internet".
- Antes de gravar, a IA conectada mostra o que vai fazer; pelo WhatsApp, o CorrerIA pede um **sim**. A tela daqui se atualiza sozinha, e as versões automáticas (Mais › Configurações › Dados) guardam como estava.
- **Fotos e PDFs pelo WhatsApp** (precisa da IA ligada aqui): uma foto de nota, um print ou uma fatura em PDF são lidos como no Ler com IA; várias fotos e PDFs da mesma mensagem (até 6) vão juntos (o PDF com senha abre com as Senhas dos PDFs). O que a IA achar fica para conferir nos **Avisos da Agora** ("Enviado por Ana · Pelo WhatsApp · 4 lançamentos"), junto das faturas por e-mail: toque para conferir e **Adicionar** ou **Ignorar**. Áudio chega como texto (o CorrerIA ouve antes).
- **Benefícios**: "adiciona esse saldo de 27 reais da loja nos benefícios", "guarda esse vale de 50" ou "tenho 6 acessos à sala VIP por ano" cadastram em Mais › Benefícios (um saldo, uma quantidade de usos ou uma vantagem), já com o **O que é** escrito (e o site, quando a IA sabe); também dá para mudar (também o O que é e o site), apagar e anotar um uso. Num print com mais de um benefício, um cadastro para cada. Uma foto que vem com um pedido desses é lida pela IA daqui antes (precisa da IA ligada).
- Quem pode usar é escolhido no CorrerIA: as pessoas com o WhatsApp cadastrado e quem conectou uma IA com MCP (aprovado no painel do Home Assistant).
- O cartão mostra o último uso ("Claude usou hoje às 9:41"). Desligado, o arquivo `share/gerencia/correria.json` (o endereço e uma chave só do CorrerIA) é apagado e a chave deixa de valer.
- **Adicionar pelo CorrerIA**: o **Adicionar** do CorrerIA (ao lado do Tela cheia) mostra o que dá para criar aqui (**Despesa**, **Recebimento**, **Aporte**, **Investimento**, **Fixo**, **Banco**, **Benefício**, **Oportunidade** e **Categoria**) e abre a janela de cadastro do GerencIA por cima dele, a mesma do +, com o que ela diria na Agora. Salvou, a janela fecha e o CorrerIA avisa. O **Adicionar e abrir outro** também aparece: cada um que você adiciona já chega ao CorrerIA, e a janela continua aberta, limpa, para o próximo. O **‹** antes do título (1.182.0) volta para o menu do Adicionar. O ‹, o X, o Cancelar, o Voltar e o Esc fecham sem salvar (com a pergunta **Salvar as mudanças?**, se você mudou algo). Para isso, o GerencIA guarda o endereço da tela dele no Home Assistant (em `/data/tela.txt`) e o põe no `correria.json`: antes de você abrir o GerencIA pela primeira vez, o CorrerIA leva ao app, já com a janela aberta.

### O que está ligado (`recursos`)

O `correria.json` leva os `recursos`, `{id: true|false}`, com os mesmos nomes em todos os apps, e é gravado de novo quando
uma dessas chaves muda:

| id | Chave daqui |
|---|---|
| `horas` | **Salário por hora** (Integrações; `hora_on`) |
| `beneficios` | sem chave: sempre `true` |
| `oportunidades` | **Buscar as oportunidades** (Opções › Oportunidades; `oportunidades`) |
| `promocoes` | sem chave própria: as Oportunidades e a IA ligadas |
| `email` | **Faturas por e-mail** (Integrações; `email`) |
| `dicas` | **Dicas de economia** (Opções; `dicas`) |
| `integracao` | **Integrações com outros apps** (Integrações; `integracao`) |
| `ia` | **Usar IA** (Integrações; `ia`) |

A lista das ferramentas deixa de fora as do que está desligado: `horas` (horas, lancar_horas, apagar_horas, nao_trabalhei), `dicas`
(dicas, dispensar_dica), `oportunidades`, `email` (regra_remetente) e `ia` (as faturas para conferir, ler_arquivo,
identificar_beneficios e procurar_beneficios); o **conferir_agora** só oferece o que está ligado, e sem a IA as instruções
não falam das faturas para conferir. Chamada assim mesmo, a ferramenta diz por quê e onde ligar.

### Indicadores e gráficos (a ferramenta `indicadores`)

O CorrerIA lê os números que importam agora pela ferramenta **indicadores** (só leitura, sem a IA daqui), em JSON: a fonte
para os pedidos de **análise**, «como estamos», «o que piorou». As rondas e o Hoje do CorrerIA a chamam sem os gráficos.

- `itens`: `[{id, titulo, valor, unidade, sinal: "ruim"|"bom"|"neutro", detalhe}]`, só os que têm dados:

  | id | O que é | Sinal |
  |---|---|---|
  | `renda_comprometida_pct` | % da renda do mês (menos os descontos na fonte) em fixos, parcelas e assinaturas | ruim acima de 70% ou subindo 3 meses seguidos |
  | `saldo_previsto_mes` | R$ que sobram (ou faltam, negativo) no fim do mês do caixa | ruim se negativo, senão bom |
  | `poupanca_pct` | % da renda que sobrou no último mês fechado | ruim se negativo, bom com 3 meses seguidos sobrando |
  | `cartao_uso_pct` | % do limite usado no cartão mais usado | ruim acima de 70% |
  | `categorias_subindo` | quantas categorias de gasto subiram (R$ 20 e 10%) contra o mês anterior, até o mesmo dia | ruim se alguma |
  | `contas_14_dias` | R$ das contas a pagar até daqui a 14 dias, as atrasadas também (as do Contas a pagar do CronologIA: fixos, contas e faturas); o `detalhe` diz quantas atrasaram, o dia em que o caixa fica negativo e as 3 próximas | ruim com alguma atrasada ou se o caixa não cobre (o `saldo_previsto` fica negativo), senão bom |
  | `assinaturas_mes` | R$ das assinaturas do mês (os fixos da categoria Assinaturas, pela data da cobrança); o `detalhe` traz as maiores | neutro |

- `mensal`: 12 meses (do primeiro com gastos), `[{mes: "AAAA-MM", renda_comprometida_pct, poupanca_pct, mercado, farmacia,
  combustivel, gasto_total, receita_total, cartao_uso_pct}]` (o mês de agora com `parcial: true`, até hoje). `mercado`,
  `farmacia` e `combustivel` são os gastos (R$, pela data da compra) que o CorrerIA compara com as compras do EconomIA;
  `gasto_total` e `receita_total` (1.168.0) são todos os gastos (sem os aportes e os ajustes) e todos os recebimentos do
  mês, pela data e até o mesmo dia (o «estou gastando mais?» e o Orçamento × realizado do CorrerIA).
- De que categorias vem o mercado, a farmácia e o combustível (1.168.0: a lista `categorias` saiu da resposta, o CorrerIA
  não a lia), quem decide é a categoria. Em **Mais › Caixa › Categorias**, a categoria de gasto tem o **No CorrerIA** (com o CorrerIA ligado):
  **Automático**, **Mercado**, **Farmácia**, **Combustível** ou **Nenhum** (também pela ferramenta `editar_categoria`,
  argumento `indicador`). No Automático, vale o nome da categoria (mercado, supermercado, hortifruti, padaria, açougue…;
  farmácia, drogaria, remédio; combustível, gasolina, etanol, diesel, posto…) e, se o nome não diz, a descrição do gasto
  (assim, «Drogaria Vida» em Saúde conta como farmácia). Nenhum tira a categoria até da descrição.
- `saldo_previsto`: `{atrasado, dias: [{dia, saldo}]}`, o saldo em caixa de hoje e de cada um dos próximos 14 dias (1.168.0:
  o que venceu e não foi pago, dos dois meses antes para cá, conta hoje, como no saldo previsto do fim do mês).
- Com `graficos: true` (conta como uso do CorrerIA): também `graficos: [{id, titulo, pergunta, sinal, serie}]`, os números
  de cada gráfico dos Gráficos (no máximo 24 pontos, arredondados): `renda_comprometida`, `o_que_mais_subiu`,
  `quanto_sobrou`, `horas`, `cartoes`, `fluxo`, `saldo_caixa`, `patrimonio` e `uso_limite` (os que têm dados). O
  `saldo_caixa` (1.168.0) traz o saldo no fim de cada mês fechado e, no último ponto, o previsto (`previsto: true` e, quando
  o caixa fica negativo antes do fim do mês, `negativo_em`); o `saldo_caixa` e o `patrimonio` vêm com o sinal da tela. Só números e os nomes que já
  estão no app (categorias, bancos e pessoas).

Os sinais vermelhos da renda comprometida, do mês no vermelho e do cartão acima de 70% vão também no **agora** (o Hoje do
CorrerIA, como os avisos) e no **resumo** (as rondas e a Conversa), sem canal novo.

O CorrerIA usa, com `Authorization: Bearer <chave>`:

| Método | Rota | O que faz |
|---|---|---|
| GET | `/api/integracao/ferramentas` | `{instrucoes, ferramentas: [{nome, titulo, descricao, entrada (JSON Schema), grava, apaga}]}`. |
| POST | `/api/integracao/ferramentas` | `{nome, argumentos, pessoa: {id, nome}, cliente}` → `{texto}`; argumento inválido: 400 `{erro}` (diz o que vale). |
| POST | `/api/integracao/conversa` | Só com a IA ligada: `{texto, historico, pessoa, canal, anexo?: {tipo, nome, b64}, anexos?: [os mesmos]}` → `{resposta}`. O `correria.json` diz os tipos de anexo (`anexos`: PDF, JPG, PNG e WebP) e quantos arquivos lê de uma vez (`anexos_max`: 6). |

O `correria.json` leva também a `tela` (o endereço da tela no navegador, `/api/hassio_ingress/<token>`, do cabeçalho `X-Ingress-Path`; sem saber ainda, sem ela) e os `novos` (`[{tipo, nome, ic}]`: `despesa`, `receita`, `aporte`, `investimento`, `fixo`, `banco`, `beneficio` e `oportunidade`). `<tela>/?novo=<tipo>&janela=1` abre só a janela daquele tipo, sem entradas no histórico, e avisa a página em volta (`window.parent`, da mesma origem) com `{novo: "pronto"|"salvo"|"fechou", tipo, nome?}` (um tipo que não há: `fechou` com `erro: "tipo"`); a página em volta fecha com `{novo: "fechar"}`, como o X. `/app/<slug>/novo/<tipo>` abre o app com a janela já aberta.

## Procurar nas configurações e Salvar as mudanças?

No alto de **Mais › Configurações**, o campo **Procurar** procura nos cartões de todas as abas enquanto você escreve (sem se preocupar com acentos); o X limpa e as abas voltam.

**Abrir tudo e Fechar tudo**: na linha do campo de busca das Configurações, à direita, um toque fecha todos os cartões abertos, de todas as abas (**Fechar tudo**), ou abre todos (**Abrir tudo**); o aparelho lembra, como no toque em cada um. Nas janelas com dois campos que fecham ou mais, o mesmo fica logo abaixo do título, à direita.

Numa janela com **Salvar**, se você mudou algo e fecha pelo X, pelo Cancelar, fora da janela, pelo Esc ou pelo Voltar do celular, o app pergunta **Salvar as mudanças?**: **Descartar** fecha sem salvar e **Salvar** salva como o botão da janela. Tocar fora da pergunta continua editando; o Voltar de novo fecha sem salvar.

## Memória da IA

Em **Mais › Configurações › Integrações › Memória da IA** (com o Usar IA ligado) você escreve o que a IA deve lembrar em toda conversa: "o café é sempre o da marca azul", "a feira é no sábado". É **uma memória só, da casa, compartilhada por todos os apps** da família: o que você escreve aqui vale na Conversa e na leitura por IA dos outros apps, e o que foi escrito neles aparece aqui, com o nome do app. Cada frase tem o **Apagar**. São até 60 frases de 240 letras. Com duas frases ou mais, o campo **Procurar na memória** filtra as frases enquanto você escreve.

A memória fica na pasta share do Home Assistant (`share/familia/memoria_ia.json`), fora dos apps: funciona com um app só instalado, e não precisa do CorrerIA. Ela não entra no Exportar nem no Começar do zero de um app (é de todos); apague as frases pelo cartão.

## Dados e backup

- Tudo fica em `/data/gerencia.json`, que entra nos backups do Home Assistant. As imagens dos investimentos ficam em `/data/fotos`, e as senhas dos PDFs em `/data/senhas_pdf.json` (fora das exportações e dos backups da pasta share).
- **Criar backup** (Mais › Configurações › Dados) salva um `.zip` em `share/gerencia`, com os dados e as imagens. Ao lado, o **Ver backups** abre a lista dos últimos da pasta, cada um com **Restaurar**.
- **Criar backup sozinho**, no mesmo cartão, vem ligado: um por semana. Ficam os 10 últimos da pasta, os que o app criou e os que você criou no botão. Um arquivo que você renomeou não é apagado. Com menos de 2 GB livres no Home Assistant, ele espera, e uma frase embaixo dos botões diz isso; o **Criar backup** continua valendo.
- Se o app não consegue gravar na pasta share, o **Criar backup** fica desligado, com o motivo embaixo.
- **Importar**, **Versões anteriores**, **Ver backups** e **Começar do zero** são só de quem administra o Home Assistant. Para as outras pessoas da casa, eles não aparecem.
- **Importar** traz de volta um `.zip` ou `.json` exportado pelo GerencIA; antes, o app guarda uma cópia do que existe hoje.
- O app guarda uma versão a cada 10 minutos de uso e antes de importar, restaurar ou começar do zero, e fica com as 3 automáticas e as 3 de antes mais recentes, como os outros apps (uma cópia automática nunca tira a de antes de uma mudança).
- Se o arquivo dos dados estragar (a luz que caiu no meio de uma gravação, o cartão com defeito), o GerencIA guarda uma cópia dele ao lado (`gerencia.json.ruim-20261222-221000`, que ele nunca apaga), volta sozinho à versão anterior mais nova que abre e avisa no alto do **Agora**: **Os dados não abriram**, com o **Entendi** e o **Ver versões**. Sem nenhuma versão que abra, nada é gravado por cima até você restaurar um backup, importar um arquivo ou começar do zero; até lá, o Exportar e o Criar backup ficam desligados.
- **Exportar** (Mais › Configurações › Dados), uma linha por arquivo, cada uma com o que ele tem: **Lançamentos (CSV)**, um lançamento por linha, com os fixos e os descontos do salário; **Investimentos (CSV)**, um investimento por linha; **Dados completos (JSON)**; **Tudo (ZIP)**, com os dados, as duas planilhas e as imagens, que o Importar traz de volta. Os CSV abrem no Excel e no Google Planilhas (separados por ponto e vírgula).
- **Gráficos** (linha própria em Mais, logo acima do Relatório; no computador, na barra lateral, também acima dele): em cima,
  o **Filtros**, com o período do caixa (**Último ano**, **Meio a meio**, **Próximo ano** ou **Outro**, o mesmo do Caixa › Fluxo) e
  **De quem**, no patrimônio (**Todos**, **Meus** ou **De terceiros**, o mesmo do Investimentos). Depois, o **Resumo**, com um
  número em cada cartão: o **Saldo em caixa** (e o previsto no fim do mês), o que **Saiu** no mês (e o que falta pagar), o que
  **Sobrou por mês** em média e o **Patrimônio**. Embaixo, cada gráfico num cartão que fecha. Primeiro os que pedem uma
  ação, cada um com uma frase em cima e o ícone na cor do sinal (vermelho quando pede atenção, verde quando vai bem):
  - **Renda comprometida**: em cada um dos últimos 12 meses, quanto da renda (menos os descontos na fonte) já vai em
    **fixos**, **parcelas** e **assinaturas**, em pilhas, com o % em cima e a linha dos 70%. Vermelho quando passa de 70% ou
    sobe 3 meses seguidos.
  - **O que mais subiu no mês** e **O que mais subiu em 3 meses**, dois cartões: os gastos de cada categoria neste mês, até
    hoje, contra o mês anterior e contra a média dos 3 meses antes (os dois até o mesmo dia), em barras para a direita
    (subiu: em vermelho pelo menos R$ 20 e 10%, em cinza quando subiu menos) e para a esquerda (caiu, em verde). Vermelho quando uma categoria subiu pelo menos R$ 20 e 10%. Fica no lugar dos Gastos por categoria de um mês só (que
    continuam no Caixa › Categorias).
  - **Quanto sobrou**: quanto da renda sobrou em cada mês fechado (os aportes contam como sobra), numa linha, com a faixa da
    meta (de 10% a 20%). Vermelho quando o mês passado fechou no vermelho; verde com 3 meses seguidos sobrando.
  - **Horas × previsão** (com o **Salário por hora** ligado): as horas de cada mês contra a estimativa e, no mês de agora, a
    previsão. Vermelho quando a previsão fica abaixo da estimativa: o salário do mês seguinte vem menor (a frase diz quanto,
    pela hora).
  - **Cartões**: em cada cartão, um anel com o limite usado (as compras ainda não pagas, as parcelas que vêm também), as
    faturas de 6 meses (a última, a que ainda está aberta) e o uso do limite mês a mês. Vermelho quando passa de 70%. O uso
    mês a mês aparece com 2 meses guardados: o app anota o uso de cada cartão a cada 15 minutos, quando muda, em
    `/data/cartoes_uso.json` (só o % e os valores, por 36 meses).
  Depois, o **Fluxo de caixa mensal**, o **Saldo em caixa** e a **Evolução do patrimônio** (com o Horizonte), que mostram
  para onde as coisas vão. O **Saldo em caixa** (também no Caixa › Fluxo) tem o sinal: o app soma, dia a dia até o fim do
  mês do caixa, o que está lançado e os fixos (o que venceu e não foi pago conta hoje); se o saldo fica negativo em algum
  dia, a frase diz **O caixa fica negativo em 20/12**, em vermelho; senão, **O caixa fecha o mês positivo**, em verde. O
  caixa negativo aparece também no **Resumo** (embaixo do Saldo em caixa) e no **Fim do mês** do Agora. A
  **Evolução do patrimônio** diz quanto o patrimônio **subiu** (verde) ou **caiu** (vermelho) em 12 meses, pelo histórico
  dos investimentos de quem está no De quem (com menos de um ano de histórico, desde o primeiro mês); a mesma frase fica na
  Evolução do Investimentos. A **Divisão do patrimônio** saiu dos Gráficos (fica no Investimentos). **Abrir tudo** e **Fechar
  tudo** ficam à direita, acima dos cartões. No computador, os gráficos ficam em linhas de dois, os dois de uma linha com a mesma altura. Trocar o filtro muda os
  gráficos na hora, sem a tela piscar.
  - **Uso da IA** (1.185.0, com a IA ligada e custo neste mês pelo CorrerIA), o do CorrerIA, na largura toda: em cima, o
    **Custo do mês** (com a previsão até o fim do mês, pela média dos dias até hoje), os **Tokens do mês** (com quantos
    pedidos ao CorrerIA) e o custo de **Hoje** (com o dos últimos 7 dias); embaixo, o **Custo por tipo** e o **Claude e
    Gemini** (a parte de cada IA, e a **IA não anotada**), lado a lado no computador, e o **Tokens por tipo** sozinho, na
    largura do cartão. Os nomes são os do Uso da IA das Configurações («GerencIA: Ler arquivo com IA»). Sem custo no mês, o
    cartão não aparece. Fecha num toque no título, sem mudar o lugar da tela.
  - **Ordem dos cartões** (1.172.0, como no ResolvIA): o botão no fim da aba abre a lista dos cartões que a aba tem, cada um
    com o ícone, o nome, a alça e a chave **Mostrar**. Segure a alça e arraste o cartão para outro lugar (perto da borda, a janela rola
    sozinha); ao soltar, a aba fica nessa ordem. Com a chave desligada, o cartão sai dos Gráficos e fica na lista com o nome apagado. **Voltar à
    ordem de sempre**, embaixo, volta só a ordem: os escondidos continuam escondidos. Na ordem de sempre, o botão
    fica apagado. A ordem e os escondidos valem para todos da casa, no celular e no computador. Um cartão sem nada para mostrar
    (as Horas sem o Salário por hora, os Cartões sem cartão) não aparece, como antes. O Resumo fica sempre na largura toda.
- **Relatório** (linha própria em Mais; no computador, na barra lateral), em três abas, **Patrimônio**, **Financeiro** e **Benefícios e oportunidades**; a aba escolhida fica guardada no aparelho. No computador, as seções do Patrimônio e do Financeiro ficam em duas colunas, as duas de uma linha com a mesma altura; o Benefícios e oportunidades fica com uma seção por linha.
- **Financeiro**, a aba do meio do Relatório: os mesmos gráficos da tela Gráficos, com as mesmas contas e frases, e o **Baixar PDF**. O resumo traz o saldo em caixa, o que saiu no mês, a renda comprometida, quanto sobrou e o uso do limite do cartão mais usado; depois, o **Imposto de renda** (quando há gastos marcados) e os gráficos com o sinal (**Atenção** ou **Bom**), o **Fluxo de caixa mensal** numa tabela (o que entrou, saiu e sobrou em cada mês fechado, com o saldo em caixa no fim dele), o **Saldo em caixa** (o saldo no fim de cada mês fechado e o previsto para o fim deste, com a frase e o sinal da tela) e a **Evolução do patrimônio** (os seus investimentos, com quanto subiu ou caiu em 12 meses). No PDF, dois gráficos por linha.
- **Patrimônio**, a primeira aba: uma tela do app, como as outras, com o **‹ Mais** no alto e a barra lateral à vista no computador; em cima, o **Filtros** (com o **Detalhar bens**, para quem tem bens), num cartão, e embaixo dele o **Baixar PDF** (no computador, à direita); o Voltar volta para a tela de onde você veio. O cabeçalho é o dos relatórios dos outros apps (o ícone, GerencIA, quantos investimentos e bens e quando foi gerado); no fim, a marca da **CorrerIA Code**, como no **Sobre** (no PDF, no pé de cada página). O relatório é da casa toda. O resumo traz o **Patrimônio** (o mesmo da Agora: seus investimentos e bens), **Investido**, **Bens** e, com dinheiro de outras pessoas aqui, **De terceiros**. Depois vêm o seu dinheiro, os **Bens** (os cadastrados aqui e, com **Bens no InventarIA** ligado, os itens de lá), o dinheiro de cada pessoa e o **Por banco** (só os investimentos). Os bens aparecem numa linha só, e os imóveis em outra, com o total, quanto mudam por ano e as projeções; **Detalhar bens e imóveis** (começa desligado) mostra item por item, com o cômodo, quanto perde ou valoriza por ano pela categoria e a data do valor, na página e no PDF. **Baixar PDF** baixa o relatório num arquivo (`patrimonio-AAAA-MM-DD.pdf`), com a página deitada e as colunas **Por mês**, **Em 1 ano** e **Em 5 anos** (com as taxas de hoje, sem novos aportes e reaplicando o que vence, antes do IR), o total de cada grupo e o número das páginas; funciona também no app do Home Assistant no celular. A página abre no mesmo tema do app (claro ou escuro); o PDF e o papel são sempre brancos, com os mesmos ícones da tela.
- **Benefícios e oportunidades**, a segunda aba do Relatório: a mesma tela da aba Patrimônio, com o **Filtros** (**Tudo**, **Benefícios** ou **Oportunidades**) e, embaixo dele, o **Baixar PDF**. O resumo traz quantos benefícios, o saldo para usar, as milhas, as metas que já dão, os investimentos no alvo, as promoções e o que sobra com as dicas. Depois vêm os **Benefícios** valendo, com de onde vêm, o período e o que resta (a barra mostra o que já foi usado; os vencidos ficam de fora, com uma nota), as **Milhas** (o nível, o que vence e o saldo), o **Para ganhar mais** (o que falta em cada meta, como na tela Benefícios), as ofertas de investimento por grupo (**Pós-fixado**, **Prefixado** e **IPCA+**, com a taxa, quanto R$ 10.000 rendem em um ano e a comparação com o seu melhor), as **Assinaturas em promoção** e as **Dicas de economia** (essas duas, com a IA ligada). **Baixar PDF** baixa o arquivo `oportunidades-AAAA-MM-DD.pdf` (com `-beneficios` ou `-oportunidades` quando filtrado), com a página deitada e o número das páginas. A página abre no tema do app; o PDF é sempre branco, com os mesmos ícones da tela.
- **Ordem dos cartões do Relatório** (1.199.0), no fim de cada aba: a mesma janela dos Gráficos, com os cartões daquela aba. Arraste pela alça para mudar a ordem; a chave **Mostrar** tira o cartão. O PDF sai igual à tela; com todos os cartões escondidos, o **Baixar PDF** fica desligado. O cabeçalho, o **Filtros** e o **Baixar PDF** ficam sempre no alto. A ordem e os escondidos valem para todos da casa e não mexem nos da tela Gráficos. As pessoas do **De terceiros** e os meses do **Apontamento de horas** mudam de lugar juntos.
- **Começar do zero** (o **Apagar tudo**) apaga tudo, menos as configurações: os lançamentos, os fixos, os investimentos, os bancos, os benefícios (com as oportunidades deles), a conversa com a IA e as faturas do e-mail que esperavam conferência. Os índices, as categorias e as preferências continuam, e uma cópia fica em Versões anteriores. Com o arquivo dos dados estragado, o Apagar tudo também funciona: o arquivo antigo fica numa cópia ao lado (`gerencia.json.ruim-<quando>`).

## Atalho no celular

Para abrir o GerencIA direto da tela inicial do celular (Android), sem passar pelo menu do Home Assistant: em **Mais › Configurações › Opções › Atalho no celular**, toque em **Copiar** ao lado do **Caminho** (algo como `/app/a1b2c3d4_gerencia`). No app do Home Assistant, abra **Configurações › Aplicativo complementar › Gerenciar atalhos** e, em **Atalho fixado**, escolha o tipo **Painel**, cole o caminho, dê o nome e adicione à tela inicial. O mesmo cartão existe em todos os apps da família.

## Avisos

Projeções usam os índices de hoje mantidos no período, e a previsão do caixa usa os fixos, parcelas e médias lançados. São estimativas, não promessas.

**Aba nova pela barra lateral**: no computador, o botão do meio do mouse (ou Ctrl + clique) numa linha da barra lateral abre aquela tela numa aba nova do navegador, dentro do Home Assistant.

## Segurança

O Home Assistant só deixa o GerencIA abrir as pastas dele (`/data`, `share/gerencia` e `media/gerencia`), a Memória da IA (`share/familia`) e os avisos que os outros apps deixam em `share`. Nenhum outro programa roda dentro do app.
