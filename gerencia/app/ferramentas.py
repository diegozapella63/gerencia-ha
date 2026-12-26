"""Ferramentas do GerencIA para o Claude e o Gemini, pelo CorrerIA (o MCP da casa): ler as finanças e gravar
(lançar, editar, apagar, marcar como pago, saldos e investimentos, fixos). O CorrerIA lista as ferramentas
(GET /api/integracao/ferramentas) e chama uma (POST {nome, argumentos, pessoa, cliente}); o server.py lê e grava os
dados (com a revisão e as versões automáticas) e aqui ficam as regras, as mesmas da tela (app.js). Só biblioteca padrão.

Cada ferramenta: {nome, titulo, descricao, entrada (JSON Schema), grava, apaga}. chamar() devolve (texto, mudou)."""
import json
import re
import unicodedata
from datetime import date, datetime, timedelta

import assinaturas
import beneficios
import brasilapi
import calc
import cambio
import chat
import contasano
import cotacoes
import bens as bens_mod
import emails
import horas
import imposto
import integracao
import promocoes
import vencimentos

MAX_PERIODO = 400   # dias de uma busca de lançamentos
MAX_LISTA = 1000

TIPOS_INV = {  # tipo: (nome, indexador, taxa, liquidez) — os padrões do app (TIPOS no app.js), menos os bens
    "cdb": ("CDB", "cdi_pct", 100, "vencimento"), "lci": ("LCI/LCA", "cdi_pct", 90, "vencimento"),
    "tesouro": ("Tesouro", "selic_mais", 0, "diaria"), "poupanca": ("Poupança", "poupanca", 0, "diaria"),
    "caixinha": ("Caixinha", "cdi_pct", 100, "diaria"), "fundo": ("Fundo", "cdi_pct", 100, "diaria"),
    "acoes": ("Ações/FII", "estimado", 10, "diaria"), "ouro": ("Ouro", "estimado", 10, "diaria"),
    "dinheiro": ("Dinheiro", "parado", 0, "diaria"), "previdencia": ("Previdência", "cdi_pct", 95, "vencimento"),
    "outro": ("Outro", "pre", 12, "vencimento"),
}
INDEXADORES = {"cdi_pct": "% do CDI", "cdi_mais": "CDI + taxa ao ano", "pre": "prefixado (taxa ao ano)", "ipca_mais": "IPCA + taxa ao ano",
               "selic_mais": "Selic + taxa ao ano", "poupanca": "poupança", "estimado": "estimado (taxa ao ano)", "parado": "sem rendimento"}
CORES_BANCO = ["#62B5FF", "#B99BFF", "#4ED3A6", "#FFA23E", "#FF77A9", "#F2C14E", "#FF8A65", "#3CCBDA", "#FF5A4F", "#8F9BFF", "#8BD45F", "#B5B9C2"]  # 1.91.0: a paleta da família

INSTRUCOES = ("GerencIA: as finanças da casa (caixa, contas a pagar, cartões e faturas, investimentos e patrimônio). Valores em "
              "reais e datas no formato AAAA-MM-DD. Comece por gerencia_resumo; os ids que ele mostra servem nas outras "
              "ferramentas. Uma conta que já está em contas a pagar (fixo ou fatura) se paga com gerencia_marcar_pago, não se "
              "lança de novo. As faturas e contas que chegaram por e-mail (e as fotos e PDFs mandados pelo WhatsApp) e esperam a "
              "conferência estão em gerencia_faturas_do_email. Antes de gravar, diga à pessoa o que vai ser feito.")


class ErroFerramenta(ValueError):
    pass


# ---------------------------------------------------------------- a lista

def _obj(props, obrig=()):
    return {"type": "object", "properties": props, "required": list(obrig), "additionalProperties": False}


_DATA = {"type": "string", "description": "AAAA-MM-DD"}
# 1.135.1 (o dono: "você só colocou o valor e o nome do benefício, nada de 'o que é'… se você tem o contexto, porque não deixar
# escrito no benefício o que é?"): o O que é e o Site do formulário, também pela IA
# 1.139.0: de qual cartão da conta o benefício vem (a sala VIP do crédito), como o Quais cartões da tela
_CARTOES_BEN = {"type": "array", "items": {"type": "string", "enum": ["debito", "credito"]},
                "description": "Só com a origem num banco: de quais cartões da conta vem (debito, credito); vazio, nenhum."}
_DESC_BEN = {"type": "string", "description": "O que é, para que serve e como usar, em uma ou duas frases (até 200 letras), como "
                                              "«Saldo da carteira do Google Play para comprar apps, jogos e assinaturas na loja»."}
_SITE_BEN = {"type": "string", "description": "O site oficial (https://…), se souber; vazio tira."}
_ID = {"type": "string", "description": "O id do lançamento (de gerencia_lancamentos, gerencia_resumo ou gerencia_contas_a_pagar)."}
# 1.165.0 (o dono: «a conta que vence num feriado vai para o próximo dia útil, junto com a regra do fim de semana»)
# 1.206.0: o Abate no imposto, no lançamento e no fixo
_ABATE = {"abate_no_imposto": {"type": "boolean", "description": "Só numa despesa de Saúde ou de Educação: entra no relatório do Imposto de renda. O CPF ou CNPJ de quem recebeu, só na tela."},
          "gasto_de": {"type": "string", "description": "Com o abate_no_imposto: de quem é o gasto (quem se tratou ou estudou)."}}
_FDS = {"type": "string", "enum": ["mantem", "seguinte", "anterior"],
        "description": "Se o dia cai num sábado, domingo ou feriado nacional: mantem (o dia mesmo, o padrão), seguinte (o dia útil "
                       "seguinte) ou anterior (o dia útil anterior)."}
# 1.201.0 (GE-R01): o Limite por mês da categoria de gasto
_LIMITE_CAT = {"type": "number", "minimum": 0, "description": "O Limite por mês da categoria de gasto, em reais: o Agora avisa quando os gastos chegam a 90%."}
# 1.166.0: em que gasto a categoria conta nos indicadores do CorrerIA (o orçamento × realizado com o EconomIA)
_INDICADOR = {"type": "string", "enum": ["automatico", "mercado", "farmacia", "combustivel", "nenhum"],
              "description": "Em que gasto a categoria conta nos indicadores do CorrerIA: automatico (pelo nome da categoria e, senão, "
                             "pela descrição do gasto), mercado, farmacia, combustivel ou nenhum."}
_FIXO = {"type": "string", "description": "O id do fixo (r-...; em gerencia_cadastros) ou o de um mês dele (v:r-...:AAAA-MM)."}

FERRAMENTAS = [
    {"nome": "resumo", "titulo": "Resumo das finanças", "grava": False,
     "descricao": "Visão geral de hoje: contas no banco e cartões, saldo do caixa e o movimento do mês, contas a pagar (atrasadas "
                  "e dos próximos 45 dias), lançamentos dos últimos 45 dias, fixos, investimentos, patrimônio e as categorias. "
                  "Comece por aqui: os ids servem nas outras ferramentas.",
     "entrada": _obj({})},
    {"nome": "agora", "titulo": "O que vale agora", "grava": False,
     "descricao": "Em poucas linhas, o que precisa de atenção agora: as contas atrasadas, as que vencem hoje e nos próximos 3 dias, "
                  "os dias sem horas (com o Salário por hora ligado), "
                  "os avisos da Agora (faturas para conferir, investimento que vence, valores sem atualizar) e os sinais vermelhos "
                  "dos Gráficos (renda comprometida, mês no vermelho, cartão perto do limite). Para os ids e os "
                  "detalhes, use gerencia_resumo ou gerencia_contas_a_pagar.",
     "entrada": _obj({})},
    {"nome": "lancamentos", "titulo": "Buscar lançamentos", "grava": False,
     "descricao": "Gastos e recebimentos de um período (pela data da compra ou do recebimento), com os totais e os gastos por "
                  "categoria. Os fixos que ainda não foram lançados entram também (o id começa com v:). Sem período, o mês atual.",
     "entrada": _obj({"de": _DATA, "ate": _DATA,
                      "busca": {"type": "string", "description": "Parte da descrição ou da observação."},
                      "categoria": {"type": "string", "description": "Id ou nome da categoria."},
                      "tipo": {"type": "string", "enum": ["despesa", "receita"]},
                      "conta": {"type": "string", "description": "Id ou nome do banco/conta."},
                      "limite": {"type": "integer", "minimum": 1, "maximum": MAX_LISTA, "description": "Padrão: 200."}})},
    # 1.96.0 (o dono, às ferramentas que faltavam para o CorrerIA: "pode seguir em todas")
    {"nome": "comparar_meses", "titulo": "Comparar meses", "grava": False,
     "descricao": "Os gastos por categoria de um mês contra outro (sem mês, o atual contra o anterior), com o que mais subiu "
                  "primeiro. No mês atual, os dois vão só até o dia de hoje, para a comparação ser justa.",
     "entrada": _obj({"mes": {"type": "string", "description": "AAAA-MM. Padrão: o mês atual."},
                      "com": {"type": "string", "description": "AAAA-MM. Padrão: o mês anterior ao primeiro."}})},
    # 1.97.0 (o dono, ao «Algo estranho»: "pode fazer todos")
    {"nome": "fora_do_padrao", "titulo": "Gastos fora do padrão", "grava": False,
     "descricao": "O que foge do costume nos gastos deste mês, sem IA: o que veio mais caro que a média dos 3 meses anteriores, o "
                  "lançamento que parece repetido (mesma descrição, valor e dia) e a compra grande que não é de costume. A primeira "
                  "linha diz quantos.",
     "entrada": _obj({})},
    {"nome": "previsao_mes", "titulo": "Previsão do mês", "grava": False,
     "descricao": "Como o mês deve fechar, sem IA: se vai sobrar ou faltar dinheiro no fim do mês (o que entra menos o que sai, com o "
                  "dia a dia que ainda deve vir), e quanto a casa deve gastar: o que já saiu, o que já está marcado até o fim do mês "
                  "(fixos, parcelas e contas lançadas) e o dia a dia, pela média dos últimos meses; com a média deles para comparar.",
     "entrada": _obj({})},
    # 1.166.0 (o estudo dos gráficos dos apps: o CorrerIA monta os gráficos da casa e analisa a pedido)
    {"nome": "indicadores", "titulo": "Indicadores e gráficos", "grava": False,
     "descricao": "A fonte para os pedidos de análise, «como estamos», «o que piorou» e «o que melhorou» nas finanças, sem IA, em "
                  "JSON: os números que importam agora, cada um com o sinal (ruim, bom ou neutro): a renda comprometida com fixos, "
                  "parcelas e assinaturas (%), como o mês deve fechar (R$), quanto sobrou da renda no mês passado (%), o uso do "
                  "limite do cartão mais usado (%) e quantas categorias de gasto subiram; os gastos de mercado, farmácia e "
                  "combustível mês a mês (12 meses, e de quais categorias vêm); o saldo em caixa previsto dos próximos 14 dias. "
                  "Com graficos: true, também os números de cada gráfico da tela Gráficos, para escrever a análise.",
     "entrada": _obj({"graficos": {"type": "boolean", "description": "true: junta os números de cada gráfico (para uma análise)."}})},
    {"nome": "cotas", "titulo": "Cotas das integrações", "grava": False,
     "descricao": "Quanto da cota gratuita das APIs configuradas no GerencIA já foi usado (brapi.dev).",
     "entrada": _obj({})},
    {"nome": "conta_de_luz", "titulo": "Conta de luz pelo consumo", "grava": False,
     "descricao": "Quanto a conta de luz deste mês já deu até hoje e a projeção do mês inteiro, pelo medidor de energia do Home "
                  "Assistant ligado a um fixo (Mais › Configurações › Integrações › Conta de luz). Só lê.",
     "entrada": _obj({})},
    {"nome": "cambio", "titulo": "Câmbio do Banco Central", "grava": False,
     "descricao": "A cotação de hoje do dólar, do euro e da libra (a PTAX de venda do Banco Central). Com valor e moeda, "
                  "converte para reais; com moeda BRL e para (USD, EUR ou GBP), de reais para a moeda. É a taxa de referência: "
                  "no cartão ou na conta global sai um pouco diferente (a cotação do banco e o IOF).",
     "entrada": _obj({"valor": {"type": "number", "exclusiveMinimum": 0},
                      "moeda": {"type": "string", "enum": ["USD", "EUR", "GBP", "BRL"], "description": "A moeda do valor."},
                      "para": {"type": "string", "enum": ["USD", "EUR", "GBP"], "description": "Só com moeda BRL: para qual converter."}})},
    {"nome": "projecao", "titulo": "Projeção dos investimentos", "grava": False,
     "descricao": "Quanto os seus investimentos viram daqui a tantos meses, com a taxa de hoje de cada um, antes do IR (a projeção "
                  "da tela); com aporte_mensal, soma o que você põe todo mês, rendendo pela taxa média. Sem os bens e sem o dinheiro "
                  "de outras pessoas.",
     "entrada": _obj({"meses": {"type": "integer", "minimum": 1, "maximum": 480, "description": "Padrão: 12."},
                      "aporte_mensal": {"type": "number", "minimum": 0, "description": "Quanto entra por mês (opcional)."}})},
    {"nome": "contas_a_pagar", "titulo": "Contas a pagar", "grava": False,
     "descricao": "Contas, fixos e faturas de cartão a pagar (e as já pagas) num período, com as atrasadas dos últimos 2 meses. "
                  "Sem período, de hoje a 45 dias. O id serve em gerencia_marcar_pago.",
     "entrada": _obj({"de": _DATA, "ate": _DATA})},
    {"nome": "investimentos", "titulo": "Investimentos", "grava": False,
     "descricao": "Cada investimento (e bem) com o valor de hoje, o rendimento, o vencimento, a liquidez e de quem é; e os totais "
                  "do patrimônio.",
     "entrada": _obj({})},
    {"nome": "cadastros", "titulo": "Cadastros", "grava": False,
     "descricao": "Contas de banco (com o cartão de crédito: dia de fechamento e de vencimento), categorias, bancos (com o código "
                  "oficial), fixos (o fim_de_semana: no sábado, domingo ou feriado nacional, o dia útil seguinte ou o anterior), as "
                  "pessoas dos investimentos de terceiros, os tipos de investimento e os rendimentos aceitos.",
     "entrada": _obj({})},
    # 1.165.0 (o dono: «a lista oficial dos bancos com o código, para escolher na hora de cadastrar e para reconhecer o banco num
    # extrato ou num PIX»)
    {"nome": "bancos_do_brasil", "titulo": "Bancos do Brasil (lista oficial)", "grava": False,
     "descricao": "Procura na lista oficial dos bancos (a da BrasilAPI) pelo nome, pelo código (260, 001) ou pelo ISPB (8 dígitos): "
                  "o código, o nome, o nome oficial, o ISPB e se já está cadastrado aqui. Serve para saber de qual banco é um código "
                  "visto num extrato, boleto ou PIX.",
     "entrada": _obj({"busca": {"type": "string", "description": "O nome, o código ou o ISPB."}}, ["busca"])},
    # 1.87.0 (o dono: "Tem algum email para revisar hj?" e a IA não achou): as faturas do e-mail que esperam a conferência
    {"nome": "faturas_do_email", "titulo": "Faturas do e-mail para conferir", "grava": False,
     "descricao": "As faturas, contas e recibos que chegaram por e-mail (ou por foto e PDF pelo WhatsApp), foram lidos pela IA do "
                  "GerencIA e esperam a conferência (o aviso Fatura do e-mail para conferir): de quem, o assunto, quando chegou e cada "
                  "linha lida (o número, a descrição, o valor, a data, a categoria, a conta, se vai para um fixo e se parece já lançada). "
                  "Use para \"tem e-mail para revisar?\", \"chegou alguma fatura?\".",
     "entrada": _obj({})},
    # 1.90.0 (o dono: "revisa se mais etapas ou ferramentas devem ser integradas nas rondas"): Mais › Benefícios e as
    # Oportunidades, só leitura
    {"nome": "beneficios", "titulo": "Benefícios e milhas", "grava": False,
     "descricao": "Mais › Benefícios: cada benefício (sala VIP, crédito, cupom, vantagem) com o que sobra no período e até quando; "
                  "as milhas de cada pessoa (o saldo de hoje, o nível, o que vence e as trocas que já dão); e as oportunidades dos "
                  "benefícios (o que falta para o próximo nível ou para ganhar mais). "
                  "Use para \"quantas salas VIP eu tenho?\", \"minhas milhas vencem?\".",
     "entrada": _obj({})},
    # 1.117.0 (o dono, ao quadro Metas do CorrerIA: "Sim, cria"): o andamento de cada oportunidade dos benefícios, em números
    {"nome": "metas", "titulo": "Metas dos benefícios", "grava": False,
     "descricao": "Mais › Benefícios › Oportunidades: o que falta para ganhar mais (investindo na conta, gastando pela conta, mudando "
                  "de plano, o próximo nível das milhas), cada uma com quanto tem, quanto pede, quanto falta, a porcentagem e se já dá. "
                  "Use para \"quanto falta para a sala VIP?\", \"já dá a anuidade grátis?\".",
     "entrada": _obj({})},
    # 1.118.0 (o dono, aos quadros novos do CorrerIA: "Todos"): os gastos do mês por categoria e as assinaturas, em números
    {"nome": "gastos_mes", "titulo": "Gastos do mês por categoria", "grava": False,
     "descricao": "Os gastos de um mês por categoria, como o gráfico Por categoria do Caixa: pela data da compra (a compra no cartão "
                  "conta uma vez, não de novo na fatura), com os fixos que ainda não foram lançados e sem os ajustes de saldo; da "
                  "maior para a menor, até 12, e o total do mês. Sem mês, o atual. Use para \"quanto gastei este mês?\", \"onde "
                  "mais gastei em outubro?\".",
     "entrada": _obj({"mes": {"type": "string", "description": "AAAA-MM. Padrão: o mês atual."}})},
    {"nome": "assinaturas", "titulo": "Assinaturas", "grava": False,
     "descricao": "As assinaturas da casa que estão nos fixos de despesa e valem agora (as da categoria Assinaturas e as que o app "
                  "reconhece pelo nome, como nas dicas de economia e nas promoções): quanto cada uma custa por mês (a anual dividida "
                  "por 12), o dia da cobrança e o plano, quando o app sabe, da mais cara para a mais barata, e o total por mês. "
                  "Use para \"quanto gasto com assinaturas?\".",
     "entrada": _obj({})},
    {"nome": "imposto_de_renda", "titulo": "Gastos que abatem no imposto", "grava": False,
     "descricao": "Os gastos de saúde e de educação já pagos que a casa marcou como Abate no imposto, de um ano, por pessoa: quanto abate, "
                  "quanto falta para o limite da educação e de quem falta o CPF ou CNPJ. Sem ano, o da próxima declaração. Diga sempre "
                  "de que ano é a regra e a página da Receita. Para marcar um gasto, gerencia_editar_lancamento com abate_no_imposto.",
     "entrada": _obj({"ano": {"type": "integer", "minimum": 2000, "maximum": 2100, "description": "O ano dos gastos (não o da declaração)."}})},
    {"nome": "contas_do_ano", "titulo": "Quanto guardar para as contas do ano", "grava": False,
     "descricao": "As contas que não vencem todo mês (IPVA, IPTU, seguro, matrícula): quanto guardar por mês, quanto já está guardado, "
                  "as próximas com a data e quanto falta de cada uma. Use para \"quanto preciso guardar para o IPVA?\".",
     "entrada": _obj({})},
    {"nome": "oportunidades", "titulo": "Oportunidades de investimento e assinaturas em promoção", "grava": False,
     "descricao": "Mais › Oportunidades: os títulos do Tesouro Direto e as ofertas das páginas dos bancos cadastrados, com o equivalente "
                  "em CDB, se passam do que a casa quer e como ficam perto dos investimentos dela (as que passam primeiro); e as "
                  "assinaturas de vídeo, música e jogos em promoção nos aparelhos da casa. Use para \"tem algum investimento bom?\", "
                  "\"alguma assinatura em promoção?\".",
     "entrada": _obj({"so_as_que_passam": {"type": "boolean", "description": "Só as que passam do que a casa quer (sem as outras do Tesouro)."}})},
    # 1.95.0 (o dono, às ferramentas que faltavam para o CorrerIA: "pode seguir neles"): as Dicas da tela
    {"nome": "dicas", "titulo": "Dicas de economia", "grava": False,
     "descricao": "As dicas de economia das assinaturas da casa (as que o app achou nos fixos e nas faturas): quanto sobra por ano "
                  "pagando o plano anual, com o preço conferido na página oficial, e as assinaturas que ele acompanha. Só lê o que "
                  "já foi conferido. Use para \"onde dá para economizar?\".",
     "entrada": _obj({})},
    # 1.103.0: a foto ou o PDF da conversa, lido pela IA daqui (o CorrerIA manda o arquivo em anexo, fora dos argumentos)
    {"nome": "ler_arquivo", "titulo": "Ler a foto ou o PDF", "grava": False, "anexo": ["image/jpeg", "image/png", "application/pdf"],
     "descricao": "Lê as fotos, os prints ou os PDFs que a pessoa mandou (todos da mensagem) e devolve o que achou, sem gravar nada. o_que lancamentos (padrão): "
                  "os gastos, os recebimentos e os investimentos de uma nota, um comprovante ou uma fatura. o_que beneficios: um saldo, "
                  "um crédito, um vale, um cupom ou os benefícios de um cartão ou plano. Depois, proponha a mudança com gerencia_lancar, "
                  "gerencia_novo_beneficio ou a que couber.",
     "entrada": _obj({"o_que": {"type": "string", "enum": ["lancamentos", "beneficios"]}})},
    # 1.158.0: o Identificar benefícios dos cartões de Mais › Benefícios (o mesmo do Editar banco)
    {"nome": "identificar_beneficios", "titulo": "Identificar os benefícios de um cartão", "grava": False,
     "descricao": "A IA daqui pesquisa o que um cartão ou uma conta dá (salas VIP, seguros, milhas), pelo banco e pelo nível que "
                  "estão no GerencIA, sem gravar nada. conta: o nome do banco, ou «Banco · Pessoa». Depois, proponha "
                  "gerencia_novo_beneficio para cada um, com a origem.",
     "entrada": _obj({"conta": {"type": "string"}}, ["conta"])},
    # 1.150.0: o Salário por hora (as que gravam ficam com as outras dele, mais abaixo)
    {"nome": "horas", "titulo": "Horas trabalhadas", "grava": False,
     "descricao": "O Salário por hora: as horas lançadas no mês (com o id de cada linha), a média por dia útil, a previsão do mês "
                  "e quanto vai no salário, que entra no mês seguinte; e os dias sem horas e os marcados com Não trabalhei. Sem mês, o de agora.",
     "entrada": _obj({"mes": {"type": "string", "description": "AAAA-MM. Padrão: o mês de agora."}})},
    {"nome": "conferir_agora", "titulo": "Conferir agora", "grava": True,
     "descricao": "Manda o app conferir de novo, agora, em segundo plano (os botões Conferir e Atualizar da tela): o_que dicas (os preços "
                  "das assinaturas), oportunidades (as taxas e as ofertas de investimento), promocoes (as assinaturas em promoção), cotacoes "
                  "(os papéis da bolsa) ou faturas (procurar faturas no e-mail). O resultado aparece depois, na ferramenta de leitura de cada um.",
     "entrada": _obj({"o_que": {"type": "string", "enum": ["dicas", "oportunidades", "promocoes", "cotacoes", "faturas"]}}, ["o_que"])},
    # 1.161.0: o Procurar de todos de Mais › Benefícios (Benefícios de Cartões e Benefícios Gerais)
    {"nome": "procurar_beneficios", "titulo": "Procurar os benefícios de todos", "grava": True,
     "descricao": "Manda a IA daqui procurar, em segundo plano, os benefícios de vários de uma vez, como o Identificar de cada um: "
                  "grupo cartoes (as contas com cartão de crédito) ou gerais (os fixos e as contas sem cartão). quais: os nomes "
                  "(«Banco · Pessoa» ou o nome do fixo); sem quais, os que ainda não têm benefício. Nada é cadastrado: o que a IA "
                  "achar fica em Mais › Benefícios para a pessoa conferir.",
     "entrada": _obj({"grupo": {"type": "string", "enum": ["cartoes", "gerais"]}, "quais": {"type": "array", "items": {"type": "string"}}}, ["grupo"])},
    # 1.164.0: o Procurar sozinho dos benefícios (Configurações › Opções › Benefícios)
    {"nome": "beneficios_sozinho", "titulo": "Procurar benefícios sozinho", "grava": True,
     "descricao": "Liga, desliga ou ajusta o Procurar sozinho dos benefícios: no horário, a cada 7, 15 ou 30 dias, a IA procura o "
                  "que cada cartão, conta e fixo dá; o que for novo fica em Mais › Benefícios para conferir e vai para o celular "
                  "de quem recebe (as pessoas são escolhidas na tela). Sem nada, diz como está.",
     "entrada": _obj({"ligado": {"type": "boolean"}, "a_cada": {"type": "integer", "minimum": 1, "maximum": 365, "description": "De quantos em quantos dias."},
                      "horario": {"type": "string", "description": "HH:MM, de meia em meia hora (10:00, 10:30)."}})},
    {"nome": "fazer_backup", "titulo": "Fazer backup", "grava": True,
     "descricao": "Salva um backup dos dados do GerencIA na pasta share do Home Assistant (o Backup de Mais › Configurações › Dados). "
                  "Com sozinho, só liga ou desliga o Criar backup sozinho, um por semana. "
                  "Restaurar, importar e começar do zero, só pela tela.",
     "entrada": _obj({"sozinho": {"type": "boolean", "description": "Liga (true) ou desliga (false) o Criar backup sozinho, sem fazer um agora."}})},
    {"nome": "lancar", "titulo": "Lançar gasto ou recebimento", "grava": True,
     "descricao": "Lança um gasto (despesa) ou um recebimento (receita). Compra parcelada: valor de cada parcela, parcelas e "
                  "parcela_atual (as próximas entram nos meses seguintes). Sem pago, fica pago se a data já passou (no cartão de "
                  "crédito, segue a fatura). Para pagar uma conta que já existe, use gerencia_marcar_pago.",
     "entrada": _obj({"tipo": {"type": "string", "enum": ["despesa", "receita"]},
                      "descricao": {"type": "string", "description": "Curta, como a pessoa escreveria."},
                      "valor": {"type": "number", "exclusiveMinimum": 0, "description": "Em reais; em parcelas, o valor de cada uma."},
                      "valor_total": {"type": "number", "exclusiveMinimum": 0,
                                      "description": "Só em parcelas, o total da compra: o app divide, e a diferença dos centavos fica na última."},
                      "moeda": {"type": "string", "enum": ["USD", "EUR", "GBP"],
                                "description": "Só quando o valor está em dólar, euro ou libra: vira reais pela cotação de hoje do Banco Central."},
                      "data": {"type": "string", "description": "AAAA-MM-DD; sem data, hoje. Em parcelas, a data da parcela atual."},
                      "categoria": {"type": "string", "description": "Id ou nome da categoria (do mesmo tipo)."},
                      "conta": {"type": "string", "description": "Id ou nome do banco/conta."},
                      "cartao": {"type": "boolean", "description": "No cartão de crédito da conta. Numa receita, é o estorno de uma "
                                                                   "compra: desconta da fatura, não entra na conta."},
                      "parcelas": {"type": "integer", "minimum": 2, "maximum": 120},
                      "parcela_atual": {"type": "integer", "minimum": 1, "maximum": 120},
                      "pago": {"type": "boolean"},
                      **_ABATE, "obs": {"type": "string"}}, ["tipo", "descricao", "valor"])},
    {"nome": "editar_lancamento", "titulo": "Editar lançamento", "grava": True,
     "descricao": "Muda um lançamento (só o que vier). Num fixo, muda só o daquele mês. O valor deste mês da conta de luz, "
                  "com a Conta de luz ligada, vem do consumo: só muda junto com o pago.",
     "entrada": _obj({"id": _ID, "descricao": {"type": "string"}, "valor": {"type": "number", "exclusiveMinimum": 0}, "data": _DATA,
                      "categoria": {"type": "string"}, "conta": {"type": "string", "description": "Id ou nome; vazio tira a conta."},
                      "cartao": {"type": "boolean"}, "pago": {"type": "boolean"},
                      **_ABATE, "obs": {"type": "string"}}, ["id"])},
    # 1.94.0 (o dono, às ferramentas que faltavam para o CorrerIA: "pode colocar todas"): o Alterar do Caixa › Selecionar
    {"nome": "alterar_lancamentos", "titulo": "Alterar vários lançamentos", "grava": True,
     "descricao": "Muda de uma vez a categoria e/ou a situação (pago ou a pagar; numa receita, recebido ou a receber) de vários "
                  "lançamentos, como o Alterar do Caixa › Lançamentos › Selecionar: todos do mesmo tipo (só despesas ou só receitas); "
                  "num fixo, só o daquele mês. Uma compra no cartão não muda a situação (quem paga é a fatura).",
     "entrada": _obj({"ids": {"type": "array", "minItems": 1, "maxItems": 200, "items": _ID}, "categoria": {"type": "string"},
                      "pago": {"type": "boolean"}}, ["ids"])},
    {"nome": "apagar_lancamento", "titulo": "Apagar lançamento", "grava": True, "apaga": True,
     "descricao": "Apaga um lançamento. Num fixo, apaga só o daquele mês (o fixo continua nos outros). Numa compra parcelada, "
                  "só aquela parcela.",
     "entrada": _obj({"id": _ID}, ["id"])},
    {"nome": "marcar_pago", "titulo": "Marcar como pago", "grava": True,
     "descricao": "Marca uma conta, um fixo ou uma fatura de cartão como paga (ou um recebimento como recebido); com pago "
                  "false, desfaz. valor: o que foi pago, se diferente. Numa fatura, que se paga inteira, total_no_banco: se o total do "
                  "banco não é o do app, a diferença entra na fatura. Um aporte pago já soma no investimento, e o desfeito tira o "
                  "que somou (a resposta diz em qual): não some de novo com gerencia_atualizar_investimento.",
     "entrada": _obj({"id": {"type": "string", "description": "O id de gerencia_contas_a_pagar (fatura: f:...; fixo: v:...) ou de um lançamento."},
                      "pago": {"type": "boolean", "description": "Padrão: true."},
                      "valor": {"type": "number", "exclusiveMinimum": 0},
                      "total_no_banco": {"type": "number", "exclusiveMinimum": 0, "description": "Só numa fatura: o total dela no banco."},
                      "investimento": {"type": "string", "description": "Só num aporte: o id do investimento em que ele entrou. Sem ele, o de "
                                                                        "sempre desse fixo ou o único da pessoa."}}, ["id"])},
    {"nome": "atualizar_investimento", "titulo": "Atualizar investimento", "grava": True,
     "descricao": "Muda o valor de um investimento: o saldo de agora, ou um aporte (soma ao valor de hoje), ou um resgate "
                  "(tira), ou, num papel da bolsa, a quantidade de agora. Um só.",
     "entrada": _obj({"id": {"type": "string", "description": "O id do investimento."},
                      "saldo": {"type": "number", "minimum": 0}, "aporte": {"type": "number", "exclusiveMinimum": 0},
                      "resgate": {"type": "number", "exclusiveMinimum": 0},
                      "quantidade": {"type": "number", "exclusiveMinimum": 0, "description": "Num papel da bolsa (com código): quantas ações ou cotas a "
                                                                                           "pessoa tem agora. O valor é a quantidade vezes a cotação."}}, ["id"])},
    # 1.104.0 (a auditoria da tela contra as ferramentas; o dono: "pode fazer o gerencia"): o Transferir e o Apagar da ficha
    {"nome": "transferir_investimento", "titulo": "Transferir entre investimentos", "grava": True, "apaga": True,
     "descricao": "Passa um valor de um investimento para outro (o Transferir da ficha): tira do de origem e soma no de destino, "
                  "pelo valor de hoje. Com tudo true, passa tudo; e apagar_origem true tira o de origem da lista (só passando tudo).",
     "entrada": _obj({"de": {"type": "string", "description": "O id do investimento de origem."},
                      "para": {"type": "string", "description": "O id do investimento de destino."},
                      "valor": {"type": "number", "exclusiveMinimum": 0}, "tudo": {"type": "boolean"},
                      "apagar_origem": {"type": "boolean"}}, ["de", "para"])},
    {"nome": "apagar_investimento", "titulo": "Apagar investimento", "grava": True, "apaga": True,
     "descricao": "Apaga um investimento (sai da lista e dos gráficos; uma cópia fica em Versões anteriores). Para um resgate, use "
                  "gerencia_atualizar_investimento.",
     "entrada": _obj({"id": {"type": "string", "description": "O id do investimento."}}, ["id"])},
    {"nome": "novo_investimento", "titulo": "Novo investimento", "grava": True,
     "descricao": "Cadastra um investimento. Sem rendimento, o padrão do tipo (CDB: 100% do CDI). de_quem vazio: da própria "
                  "pessoa; com um nome, de outra pessoa (fica fora do patrimônio dela).",
     "entrada": _obj({"nome": {"type": "string"}, "valor": {"type": "number", "minimum": 0, "description": "O valor de hoje."},
                      "tipo": {"type": "string", "enum": list(TIPOS_INV)}, "banco": {"type": "string", "description": "O nome do banco ou corretora."},
                      "indexador": {"type": "string", "enum": list(INDEXADORES)},
                      "taxa": {"type": "number", "description": "Pelo indexador: 110 (% do CDI), 6.5 (IPCA + 6,5% a.a.), 13 (prefixado)."},
                      "vencimento": _DATA, "liquidez": {"type": "string", "enum": ["diaria", "vencimento"]},
                      "de_quem": {"type": "string"},
                      "codigo": {"type": "string", "description": "Numa ação, fundo imobiliário, ETF ou BDR: o código na bolsa (PETR4, MXRF11). Com a "
                                                                  "quantidade, o valor se atualiza sozinho pela cotação (com a chave da brapi posta no app)."},
                      "quantidade": {"type": "number", "exclusiveMinimum": 0, "description": "Quantas ações ou cotas, junto com o codigo."}}, ["nome", "tipo"])},
    # 1.85.0 (o dono: "pode criar" as ferramentas que faltavam para as rondas do CorrerIA): o Ajustar saldo do Caixa da tela
    {"nome": "ajustar_saldo", "titulo": "Ajustar o saldo do caixa", "grava": True,
     "descricao": "Acerta o saldo do caixa com o que a pessoa diz que tem de verdade (o saldo de hoje está em gerencia_resumo). "
                  "A diferença entra como um lançamento \"Ajuste de saldo\", fora das entradas, das saídas e das categorias, como o "
                  "Ajustar saldo da tela. Use só quando a pessoa disser o saldo certo: nunca para lançar um gasto.",
     "entrada": _obj({"saldo": {"type": "number", "description": "O saldo certo de agora, em reais (pode ser negativo)."}}, ["saldo"])},
    {"nome": "lancar_fatura_do_email", "titulo": "Lançar fatura do e-mail", "grava": True,
     "descricao": "Lança o que a IA leu de uma fatura do e-mail (de gerencia_faturas_do_email), como o Conferir lançamentos da tela: "
                  "sem linhas, as que a tela já marca (fora as que parecem já lançadas e o pagamento da própria fatura). A linha que "
                  "vai para um fixo entra no fixo do mês. As linhas que ficarem continuam para conferir.",
     "entrada": _obj({"id": {"type": "string", "description": "O id da fatura em gerencia_faturas_do_email."},
                      "linhas": {"type": "array", "items": {"type": "integer", "minimum": 1}, "description": "Os números das linhas a lançar."},
                      "conta": {"type": "string", "description": "Id ou nome da conta, para todas as linhas (sem ela, a que a tela escolhe)."},
                      "pago": {"type": "boolean", "description": "Tudo pago (true) ou tudo pendente (false); sem ele, pela data e pelo que a IA leu."}},
                     ["id"])},
    {"nome": "ignorar_fatura_do_email", "titulo": "Ignorar fatura do e-mail", "grava": True,
     "descricao": "Tira uma fatura do e-mail da conferência sem lançar nada (o Ignorar da tela).",
     "entrada": _obj({"id": {"type": "string", "description": "O id da fatura em gerencia_faturas_do_email."}}, ["id"])},
    # 1.88.0 (o dono: "todas", das que faltavam): o que a tela faz e a IA não fazia
    {"nome": "editar_fixo", "titulo": "Mudar um fixo", "grava": True,
     "descricao": "Muda um fixo de agora em diante (o valor, a descrição, o dia, o fim de semana, a categoria, a conta): os meses que ainda não foram "
                  "lançados seguem o novo; os já lançados ficam como foram. O abate_no_imposto vale para todos os meses do fixo. Para mudar só um mês, use gerencia_editar_lancamento.",
     "entrada": _obj({"id": _FIXO, "descricao": {"type": "string"}, "valor": {"type": "number", "exclusiveMinimum": 0},
                      "dia": {"type": "integer", "minimum": 1, "maximum": 31}, "fim_de_semana": _FDS,
                      "categoria": {"type": "string"},
                      "conta": {"type": "string", "description": "Id ou nome; vazio tira a conta."}, "cartao": {"type": "boolean"}, **_ABATE}, ["id"])},
    {"nome": "encerrar_fixo", "titulo": "Encerrar ou apagar um fixo", "grava": True, "apaga": True,
     "descricao": "Para um fixo a partir de um mês: o que foi lançado antes continua, e os meses dali em diante que não foram pagos "
                  "saem. Com apagar_tudo, apaga o fixo e tudo o que ele já lançou (como o Apagar fixo da tela).",
     "entrada": _obj({"id": _FIXO, "a_partir": {"type": "string", "description": "AAAA-MM; sem ele, o mês de hoje."},
                      "apagar_tudo": {"type": "boolean"}}, ["id"])},
    {"nome": "usar_beneficio", "titulo": "Usar um benefício ou resgatar milhas", "grava": True,
     "descricao": "Anota o uso de um benefício de Mais › Benefícios (sala VIP, crédito, cupom...: os de gerencia_resumo): numa "
                  "contagem desconta 1 (ou a quantidade), num saldo desconta o valor; num programa de milhas, as milhas resgatadas.",
     "entrada": _obj({"beneficio": {"type": "string", "description": "O id ou o nome do benefício (ou do programa de milhas)."},
                      "quantidade": {"type": "number", "exclusiveMinimum": 0, "description": "Contagem: padrão 1. Saldo: o valor usado. Milhas: as resgatadas."},
                      "data": _DATA}, ["beneficio"])},
    {"nome": "novo_beneficio", "titulo": "Novo benefício", "grava": True,
     "descricao": "Cadastra um benefício em Mais › Benefícios, para usar depois: um saldo ou crédito (um vale, um cupom, o crédito de "
                  "uma loja: tipo saldo, com o valor em total), uma quantidade de usos (acessos à sala VIP, diárias: tipo contagem, com "
                  "quantos em total) ou uma vantagem sem conta (seguro, frete grátis: tipo vantagem). É o que a pessoa pede com "
                  "«adiciona esse saldo», «guarda esse crédito», «tenho um vale de…». Não é um lançamento do caixa. Escreva sempre "
                  "em descricao o que é e como usar, pelo que a pessoa mandou (o print, a mensagem) e pelo que você sabe; num print "
                  "com mais de um benefício (um saldo e uma vantagem, por exemplo), um cadastro para cada.",
     "entrada": _obj({"nome": {"type": "string", "description": "O nome do benefício, como «Crédito na Google Store»."},
                      "tipo": {"type": "string", "enum": ["saldo", "contagem", "vantagem"]},
                      "total": {"type": "number", "exclusiveMinimum": 0, "description": "Saldo: o valor. Contagem: quantos. Vantagem: não tem."},
                      "moeda": {"type": "string", "enum": ["BRL", "USD"], "description": "Só num saldo; padrão BRL."},
                      "renova": {"type": "string", "enum": ["mes", "ano", "dias", "meses", "nunca"], "description": "De quanto em quanto tempo volta ao total; padrão nunca. dias e meses: de tantos em tantos, com o cada."},
                      "cada": {"type": "integer", "minimum": 1, "maximum": 365, "description": "Com renova dias ou meses: de quantos em quantos (até 365 dias ou 120 meses; 24 meses = a cada 2 anos)."},
                      "validade": {"type": "string", "description": "AAAA-MM-DD: até quando vale (se tiver)."},
                      "origem": {"type": "string", "description": "De onde vem, se vier de um banco ou de um fixo cadastrado: o nome dele."},
                      "cartoes": _CARTOES_BEN,
                      "observacao": {"type": "string"}, "descricao": _DESC_BEN, "site": _SITE_BEN}, ["nome", "tipo", "descricao"])},
    {"nome": "editar_beneficio", "titulo": "Mudar ou apagar um benefício", "grava": True, "apaga": True,
     "descricao": "Muda um benefício de Mais › Benefícios (o nome, o total, a moeda, quando renova, a validade, a observação, o que é "
                  "e o site, os cartões da conta) ou apaga (apagar true). Para anotar um uso, é o gerencia_usar_beneficio.",
     "entrada": _obj({"beneficio": {"type": "string", "description": "O id ou o nome do benefício."}, "nome": {"type": "string"},
                      "total": {"type": "number", "exclusiveMinimum": 0}, "moeda": {"type": "string", "enum": ["BRL", "USD"]},
                      "renova": {"type": "string", "enum": ["mes", "ano", "dias", "meses", "nunca"]}, "cada": {"type": "integer", "minimum": 1, "maximum": 365, "description": "Com renova dias ou meses: de quantos em quantos (até 365 dias ou 120 meses; 24 meses = a cada 2 anos)."},
                      "validade": {"type": "string", "description": "AAAA-MM-DD; vazio tira."}, "observacao": {"type": "string"},
                      "cartoes": _CARTOES_BEN, "descricao": _DESC_BEN, "site": _SITE_BEN, "apagar": {"type": "boolean"}}, ["beneficio"])},
    {"nome": "nova_meta", "titulo": "Nova oportunidade de benefício", "grava": True,
     "descricao": "Cadastra uma oportunidade em Mais › Benefícios: o que a pessoa ganha se chegar a um valor. tipo investido (ter "
                  "tanto investido numa conta), gasto (gastar tanto pela conta por mês, por ano ou em tantos meses: todo gasto da conta, ou só no débito, "
                  "no crédito ou nos dois: cartoes) ou plano (uma assinatura em que o plano acima custa tanto). O app mostra quanto falta.",
     "entrada": _obj({"tipo": {"type": "string", "enum": ["investido", "gasto", "plano"]},
                      "origem": {"type": "string", "description": "O nome do banco (investido e gasto) ou do fixo (plano)."},
                      "valor": {"type": "number", "exclusiveMinimum": 0}, "ganha": {"type": "string", "description": "O que ganha, como «Sala VIP ilimitada»."},
                      "periodo": {"type": "string", "enum": ["mes", "ano", "meses"], "description": "No gasto e no plano; padrão mes. meses: com o cada."},
                      "cada": {"type": "integer", "minimum": 2, "maximum": 120, "description": "Com periodo meses: de quantos meses é o valor (R$ 5.000 a cada 3 meses: 3)."},
                      "plano": {"type": "string", "description": "No tipo plano: o nome do plano acima."},
                      "cartoes": {"type": "array", "items": {"type": "string", "enum": ["debito", "credito"]},
                                  "description": "Os cartões da conta: no gasto, os que contam; no investido, a qual cartão vale. Vazio "
                                                 "ou sem mandar: nenhum (no gasto, todo gasto da conta)."}},
                     ["tipo", "origem", "valor", "ganha"])},
    {"nome": "editar_meta", "titulo": "Mudar ou apagar uma oportunidade", "grava": True, "apaga": True,
     "descricao": "Muda o valor, o que ganha ou o período de uma oportunidade de Mais › Benefícios, ou apaga (apagar true). As de agora "
                  "estão em gerencia_beneficios.",
     "entrada": _obj({"meta": {"type": "string", "description": "O id, ou o que ganha."}, "valor": {"type": "number", "exclusiveMinimum": 0},
                      "ganha": {"type": "string"}, "periodo": {"type": "string", "enum": ["mes", "ano", "meses"]}, "cada": {"type": "integer", "minimum": 2, "maximum": 120, "description": "Com periodo meses: de quantos meses é o valor (R$ 5.000 a cada 3 meses: 3)."},
                      "cartoes": {"type": "array", "items": {"type": "string", "enum": ["debito", "credito"]},
                                  "description": "No gasto e no investido; vazio: nenhum (no gasto, todo gasto da conta)."},
                      "apagar": {"type": "boolean"}}, ["meta"])},
    {"nome": "novo_programa_milhas", "titulo": "Novo programa de milhas", "grava": True,
     "descricao": "Cadastra um programa de milhas ou pontos de uma pessoa em Mais › Benefícios, com o saldo de hoje. Depois, o saldo muda "
                  "pelo gerencia_atualizar_milhas e os resgates pelo gerencia_usar_beneficio.",
     "entrada": _obj({"nome": {"type": "string", "description": "O programa, como «Milhas Azul»."}, "pessoa": {"type": "string"},
                      "saldo": {"type": "integer", "minimum": 0}, "nivel": {"type": "string", "description": "O nível de agora, se tiver."},
                      "vencem": {"type": "array", "maxItems": 6, "description": "As milhas que vencem.",
                                 "items": _obj({"quantidade": {"type": "integer", "minimum": 1}, "data": {"type": "string", "description": "AAAA-MM-DD"}}, ["quantidade", "data"])},
                      "observacao": {"type": "string"}}, ["nome", "saldo"])},
    {"nome": "atualizar_milhas", "titulo": "Atualizar o saldo de milhas", "grava": True,
     "descricao": "Põe o saldo de hoje de um programa de milhas (o que a pessoa vê no app do programa).",
     "entrada": _obj({"beneficio": {"type": "string", "description": "O id ou o nome do programa de milhas."},
                      "saldo": {"type": "integer", "minimum": 0}}, ["beneficio", "saldo"])},
    {"nome": "nova_categoria", "titulo": "Nova categoria", "grava": True,
     "descricao": "Cria uma categoria de gasto (despesa) ou de recebimento (receita), com uma cor da paleta.",
     "entrada": _obj({"nome": {"type": "string"}, "tipo": {"type": "string", "enum": ["despesa", "receita"]}, "limite": _LIMITE_CAT}, ["nome", "tipo"])},
    {"nome": "editar_categoria", "titulo": "Mudar ou apagar categoria", "grava": True, "apaga": True,
     "descricao": "Muda o nome, a cor, o Limite por mês ou o «No CorrerIA» (indicador) de uma categoria, ou apaga (os lançamentos dela ficam sem categoria). As categorias de "
                  "agora estão em gerencia_cadastros.",
     "entrada": _obj({"categoria": {"type": "string", "description": "O id ou o nome."}, "tipo": {"type": "string", "enum": ["despesa", "receita"], "description": "Só se há duas com o mesmo nome."},
                      "nome": {"type": "string", "description": "O nome novo."}, "cor": {"type": "string", "enum": [c[0] for c in calc.CORES_APP]},
                      "limite": dict(_LIMITE_CAT, description=_LIMITE_CAT["description"] + " 0 tira o limite."),
                      "indicador": _INDICADOR, "apagar": {"type": "boolean"}}, ["categoria"])},
    {"nome": "editar_banco", "titulo": "Mudar banco ou conta", "grava": True,
     "descricao": "Muda o nome, a cor ou a observação de um banco e, numa conta dele, de quem é, os dias da fatura do cartão, o "
                  "limite, os cartões adicionais (a lista inteira de agora; vazia tira todos) e o cartão global de débito ou de "
                  "crédito (a moeda, ou nenhum; e para quem é o adicional dele). Apagar um banco ou uma conta, só pela tela (Mais › Bancos).",
     "entrada": _obj({"banco": {"type": "string", "description": "O id ou o nome do banco."}, "nome": {"type": "string", "description": "O nome novo do banco."},
                      "codigo": {"type": "string", "description": "O código oficial do banco (260, 001; vazio tira)."},
                      "cor": {"type": "string", "enum": [c[0] for c in calc.CORES_APP]}, "obs": {"type": "string"},
                      "conta": {"type": "string", "description": "O id da conta ou de quem é (só para mudar a conta; com uma conta só, não precisa)."},
                      "pessoa": {"type": "string", "description": "De quem a conta passa a ser."},
                      "cartao_de_credito": {"type": "boolean"}, "fecha_dia": {"type": "integer", "minimum": 1, "maximum": 31},
                      "vence_dia": {"type": "integer", "minimum": 1, "maximum": 31}, "limite": {"type": "number", "exclusiveMinimum": 0},
                      "adicionais": {"type": "array", "maxItems": 8, "description": "Os cartões adicionais do cartão de crédito.",
                                     "items": _obj({"pessoa": {"type": "string"}, "limite": {"type": "number", "exclusiveMinimum": 0},
                                                    "mesmo_limite": {"type": "boolean", "description": "Divide o limite do cartão principal."}}, ["pessoa"])},
                      "debito_global": {"type": "string", "enum": ["USD", "EUR", "GBP", "nenhum"]},
                      "credito_global": {"type": "string", "enum": ["USD", "EUR", "GBP", "nenhum"]},
                      "debito_global_adicional_para": {"type": "string", "description": "Para quem é o adicional do débito global; vazio tira."},
                      "credito_global_adicional_para": {"type": "string", "description": "Para quem é o adicional do crédito global; vazio tira."}}, ["banco"])},
    {"nome": "depreciacao", "titulo": "Taxa de um tipo de bem", "grava": True,
     "descricao": "Muda quanto um tipo de bem perde por ano (Configurações › Opções › Valor dos bens por ano): a taxa em % ao ano, de -50 a 100; negativa valoriza, "
                  "como um imóvel. Vale para os bens da casa (do InventarIA) e os cadastrados aqui.",
     "entrada": _obj({"categoria": {"type": "string", "description": "O tipo de bem, como Veículos, Eletrônicos ou Imóveis."},
                      "taxa": {"type": "number", "minimum": -50, "maximum": 100}}, ["categoria", "taxa"])},
    {"nome": "regra_remetente", "titulo": "Regra de um remetente de e-mail", "grava": True, "apaga": True,
     "descricao": "As regras das Faturas por e-mail: os e-mails de um remetente (o endereço, ou a parte depois do @) vão sempre para um "
                  "fixo (acao fixo, com o nome do fixo), nunca entram (acao nunca) ou a regra sai (acao tirar). Sem acao, só lista as regras.",
     "entrada": _obj({"de": {"type": "string", "description": "O endereço ou o domínio, como loja.com.br."},
                      "acao": {"type": "string", "enum": ["fixo", "nunca", "tirar"]}, "fixo": {"type": "string", "description": "O id ou o nome do fixo."}})},
    {"nome": "dispensar_dica", "titulo": "Dispensar uma dica de economia", "grava": True,
     "descricao": "Dispensa uma dica de economia (ela não aparece mais), pelo nome da assinatura como está em gerencia_dicas; ou, com "
                  "voltar_todas true, traz de volta as dispensadas.",
     "entrada": _obj({"assinatura": {"type": "string"}, "voltar_todas": {"type": "boolean"}})},
    # 1.150.0 (o dono: "também criar no agora do correria a opção de colocar as horas trabalhadas"): o Salário por hora e o
    # O mês fecha de Mais › Configurações › Opções
    {"nome": "lancar_horas", "titulo": "Lançar horas trabalhadas", "grava": True,
     "descricao": "Lança as horas de um dia no Salário por hora (só com ele ligado). O salário do mês seguinte muda sozinho.",
     "entrada": _obj({"horas": {"type": "string", "description": "Como a pessoa disse: 8, 7,5, 7:30 ou 7h30."},
                      "data": {"type": "string", "description": "AAAA-MM-DD, hoje ou ontem; até hoje. Padrão: hoje."},
                      "obs": {"type": "string", "description": "Projeto, cliente… (até 200 letras)."}}, ["horas"])},
    {"nome": "apagar_horas", "titulo": "Apagar horas lançadas", "grava": True, "apaga": True,
     "descricao": "Apaga uma linha de horas do Salário por hora, pelo id (de gerencia_horas) ou pela data, quando o dia tem uma só.",
     "entrada": _obj({"id": {"type": "string"}, "data": {"type": "string", "description": "AAAA-MM-DD."}})},
    # 1.192.0: o Não trabalhei da janela Dias sem horas (e o Desfazer dele, no Ver horas)
    {"nome": "nao_trabalhei", "titulo": "Marcar dias em que não trabalhou", "grava": True,
     "descricao": "O Não trabalhei do Salário por hora: tira os dias dos dias sem horas (folga, férias). Não muda a previsão nem o "
                  "salário. Com desfazer, os dias voltam a contar.",
     "entrada": _obj({"datas": {"type": "array", "items": {"type": "string"}, "minItems": 1, "maxItems": 62,
                                "description": "AAAA-MM-DD, hoje ou ontem; até hoje."},
                      "desfazer": {"type": "boolean"}}, ["datas"])},
    {"nome": "salario_por_hora", "titulo": "Ligar ou ajustar o Salário por hora", "grava": True,
     "descricao": "Liga ou desliga o Salário por hora e muda o fixo de recebimento que vem das horas, o valor da hora e a "
                  "estimativa de horas do mês (o que vale antes de lançar).",
     "entrada": _obj({"ligado": {"type": "boolean"}, "fixo": {"type": "string", "description": "Id ou nome do fixo de recebimento."},
                      "valor_hora": {"type": "number", "minimum": 0}, "estimativa_mes": {"type": "number", "minimum": 0, "maximum": 744}})},
    {"nome": "mes_fecha", "titulo": "Quando o mês do caixa fecha", "grava": True,
     "descricao": "O dia em que o mês do caixa fecha (o O mês fecha das Opções): no último dia (o de sempre), num dia fixo ou no dia "
                  "em que o salário entra. Fechando no dia 10, «novembro» vai de 11/11 a 10/12.",
     "entrada": _obj({"modo": {"type": "string", "enum": ["ultimo", "dia", "salario"]},
                      "dia": {"type": "integer", "minimum": 1, "maximum": 28, "description": "Com o modo dia."},
                      "recebimento": {"type": "string", "description": "Com o modo salario: o id ou o nome do fixo de recebimento."}}, ["modo"])},
    # 1.201.0 (GE-R41 e GE-R03): o Avisar no celular do Fluxo de caixa e o dos Investimentos (Configurações › Opções)
    {"nome": "avisos_do_que_vence", "titulo": "Avisos do que vence", "grava": True,
     "descricao": "Liga, desliga ou ajusta o Avisar no celular do que vence: as contas (no horário, tantos dias antes, com as atrasadas no "
                  "fim) ou os investimentos (7 dias antes e no dia). Quem recebe é escolhido na tela. Só com o assunto, ou sem nada, diz como está.",
     "entrada": _obj({"assunto": {"type": "string", "enum": ["contas", "investimentos"]}, "ligado": {"type": "boolean"},
                      "horario": {"type": "string", "description": "Só nas contas: HH:MM (09:00)."},
                      "dias_antes": {"type": "integer", "minimum": 0, "maximum": vencimentos.DIAS_ATE, "description": "Só nas contas: quantos dias antes de vencer (0: no dia)."}})},
    {"nome": "guardar_contas_do_ano", "titulo": "Ajustar as contas do ano", "grava": True,
     "descricao": "Diz em qual investimento fica o dinheiro guardado para as contas do ano e quais entradas de uma vez por ano, como o 13º, "
                  "ajudam a pagar. Os ids estão em gerencia_contas_do_ano e gerencia_investimentos.",
     "entrada": _obj({"investimento": {"type": "string", "description": "Id do investimento, ou nenhum."},
                      "entradas": {"type": "array", "items": {"type": "string"}, "maxItems": contasano.ENTRADAS_MAX,
                                   "description": "A lista completa dos fixos de recebimento que contam (id ou nome); vazia, nenhum."}})},
    {"nome": "novo_banco", "titulo": "Cadastrar banco ou conta", "grava": True,
     "descricao": "Cadastra um banco com a conta de uma pessoa, ou acrescenta a conta de outra pessoa num banco que já existe; com o "
                  "cartão de crédito (o dia em que a fatura fecha e o dia em que vence), se houver.",
     "entrada": _obj({"banco": {"type": "string", "description": "O nome do banco."}, "pessoa": {"type": "string", "description": "De quem é a conta."},
                      "codigo": {"type": "string", "description": "O código oficial do banco (260, 001; veja gerencia_bancos_do_brasil). "
                                                                  "Sem ele, vem da lista pelo nome, quando acha."},
                      "cartao_de_credito": {"type": "boolean"}, "fecha_dia": {"type": "integer", "minimum": 1, "maximum": 31},
                      "vence_dia": {"type": "integer", "minimum": 1, "maximum": 31}, "limite": {"type": "number", "exclusiveMinimum": 0},
                      "cartao_de_debito": {"type": "boolean", "description": "Padrão: true."}}, ["banco"])},
    {"nome": "novo_fixo", "titulo": "Novo fixo", "grava": True,
     "descricao": "Cadastra um gasto ou recebimento que se repete: todo mês, todo ano ou de tantos em tantos meses, como aluguel, "
                  "salário, IPVA ou o condomínio de 3 em 3 meses. Aparece nas contas a pagar quando chega a vez.",
     "entrada": _obj({"tipo": {"type": "string", "enum": ["despesa", "receita"]}, "descricao": {"type": "string"},
                      "valor": {"type": "number", "exclusiveMinimum": 0},
                      "data": {"type": "string", "description": "A primeira vez (AAAA-MM-DD): o dia vale para as próximas."},
                      "repete": {"type": "string", "enum": ["mensal", "anual", "meses"], "description": "Padrão: mensal. meses: de tantos em tantos meses, com o cada."},
                      "cada": {"type": "integer", "minimum": 2, "maximum": 120, "description": "Com repete meses: de quantos em quantos meses (24 = a cada 2 anos)."},
                      "fim_de_semana": _FDS,
                      "categoria": {"type": "string"}, "conta": {"type": "string"}, "cartao": {"type": "boolean"}, **_ABATE},
                     ["tipo", "descricao", "valor", "data"])},
]
POR_NOME = {f["nome"]: f for f in FERRAMENTAS}


# 1.167.0 (o dono, na revisão das configurações: «Sim, todos»): a lista segue as chaves, como o toolList do ResolvIA. A
# ferramenta de um recurso desligado (o recursos do correria.json, server.recursos) sai da lista; o pedido dela continua
# recusado no servidor. Sem os recursos, todas.
DO_RECURSO = {"horas": "horas", "lancar_horas": "horas", "apagar_horas": "horas", "nao_trabalhei": "horas", "dicas": "dicas", "dispensar_dica": "dicas",
              "oportunidades": "oportunidades", "regra_remetente": "email", "faturas_do_email": "ia",
              "lancar_fatura_do_email": "ia", "ignorar_fatura_do_email": "ia", "ler_arquivo": "ia",
              "identificar_beneficios": "ia", "procurar_beneficios": "ia"}
# o que o conferir_agora confere e o que cada um precisa ligado
CONFERIR = {"dicas": ("os preços das assinaturas", ("ia", "dicas")),
            "oportunidades": ("as taxas e as ofertas de investimento", ("ia", "oportunidades")),
            "promocoes": ("as assinaturas em promoção", ("promocoes",)), "cotacoes": ("os papéis da bolsa", ()),
            "faturas": ("procurar faturas no e-mail", ("email",))}
_INSTR_FATURAS = ("As faturas e contas que chegaram por e-mail (e as fotos e PDFs mandados pelo WhatsApp) e esperam a "
                  "conferência estão em gerencia_faturas_do_email. ")


def _desc_conferir(ops):
    itens = [f"{o} ({CONFERIR[o][0]})" for o in ops]
    return ("Manda o app conferir de novo, agora, em segundo plano (os botões Conferir e Atualizar da tela): o_que "
            + (", ".join(itens[:-1]) + " ou " if len(itens) > 1 else "") + itens[-1]
            + ". O resultado aparece depois, na ferramenta de leitura de cada um.")


def lista(rec=None):
    rec = rec or {}
    saida = []
    for f in FERRAMENTAS:
        if rec.get(DO_RECURSO.get(f["nome"], "")) is False:
            continue
        f = dict(f, apaga=bool(f.get("apaga")))
        if f["nome"] == "conferir_agora":
            ops = [o for o, (_t, precisa) in CONFERIR.items() if all(rec.get(p) is not False for p in precisa)]
            f["descricao"] = _desc_conferir(ops)
            f["entrada"] = _obj({"o_que": {"type": "string", "enum": ops}}, ["o_que"])
        saida.append(f)
    return saida


def instrucoes(rec=None):
    """As instruções para o CorrerIA: sem a IA, nada de faturas para conferir."""
    return INSTRUCOES.replace(_INSTR_FATURAS, "") if (rec or {}).get("ia") is False else INSTRUCOES


# ---------------------------------------------------------------- ajudantes

def _norm(t):
    return "".join(c for c in unicodedata.normalize("NFD", str(t or "")) if unicodedata.category(c) != "Mn").lower().strip()


def _brl(v):
    return calc.fmt_brl(v)


def _dm(iso):
    return f"{iso[8:10]}/{iso[5:7]}/{iso[:4]}" if iso and len(iso) >= 10 else (iso or "")


def _json(v):
    return json.dumps(v, ensure_ascii=False, separators=(",", ":"))


def _data(v, hoje, campo="data", padrao=True):
    s = str(v or "").strip().lower()
    if s == "hoje" or (not s and padrao):  # 1.192.0: o «hoje» vale também onde a data é obrigatória (dizia «Falta data.»)
        return hoje
    if not s:
        raise ErroFerramenta(f"Falta {campo}.")
    if s == "ontem":
        return hoje - timedelta(days=1)
    if s == "amanha" or s == "amanhã":
        return hoje + timedelta(days=1)
    m = re.fullmatch(r"(\d{1,2})/(\d{1,2})/(\d{4})", s)
    try:
        return date(int(m.group(3)), int(m.group(2)), int(m.group(1))) if m else date.fromisoformat(s[:10])
    except ValueError:
        raise ErroFerramenta(f"{campo.capitalize()} inválida: {v}. Use AAAA-MM-DD.") from None


def _valor(v, campo="valor", zero=False):
    # 1.201.0: um texto que não é número é inválido também onde o zero vale (virava 0)
    x = calc.num_br(v, None) if isinstance(v, str) else calc.num(v, None) if v is not None else None
    if x is None or x != x or (x < 0 if zero else x <= 0):
        raise ErroFerramenta(f"{campo.capitalize()} inválido: {v}.")
    if x > 1e10:
        raise ErroFerramenta(f"{campo.capitalize()} grande demais.")
    return round(float(x), 2)


def _texto(v, n=120):
    return re.sub(r"\s+", " ", str(v or "")).strip()[:n]


def _categoria(d, v, tipo):
    """Pelo id ou pelo nome; sem nada, Outros gastos / Outros recebimentos (se existirem)."""
    cats = [c for c in d.get("categorias", []) if c.get("tipo", "despesa") == tipo]
    if v is None or str(v).strip() == "":
        padrao = "c-outros-gastos" if tipo == "despesa" else "c-outros-receb"
        return padrao if any(c.get("id") == padrao for c in cats) else ""
    n = _norm(v)
    c = (next((c for c in cats if c.get("id") == v), None) or next((c for c in cats if _norm(c.get("nome")) == n), None)
         or next((c for c in cats if n and n in _norm(c.get("nome"))), None))
    if not c:
        nomes = ", ".join(f"{c.get('nome')} ({c.get('id')})" for c in cats)
        raise ErroFerramenta(f"Categoria não encontrada: {v}. As de {'gasto' if tipo == 'despesa' else 'recebimento'}: {nomes}.")
    return c["id"]


def _conta(d, v):
    """Pelo id, pelo nome (Banco · pessoa) ou só pelo banco, se for uma conta só."""
    if v is None or str(v).strip() == "":
        return ""
    contas = calc.mapa_contas(d)
    if v in contas:
        return v
    n = _norm(v)
    iguais = [k for k, c in contas.items() if _norm(calc.nome_conta(c)) == n] or \
             [k for k, c in contas.items() if _norm(c.get("banco_nome")) == n] or \
             [k for k, c in contas.items() if n and n in _norm(calc.nome_conta(c))]
    if len(iguais) == 1:
        return iguais[0]
    todas = ", ".join(f"{calc.nome_conta(c)} ({k})" for k, c in contas.items()) or "nenhuma cadastrada"
    raise ErroFerramenta(("Mais de uma conta com esse nome" if iguais else f"Conta não encontrada: {v}") + f". As contas: {todas}.")


def _nome_cat(d, cid):
    return next((c.get("nome", "") for c in d.get("categorias", []) if c.get("id") == cid), "")


def _situacao(l):
    if calc.estorno(l):
        return "descontado" if l.get("pago") else "a descontar"
    rec = l.get("tipo") == "receita"
    return ("recebido" if rec else "pago") if l.get("pago") else ("a receber" if rec else "a pagar")


def _descrever(d, l, contas=None):
    """Uma linha para a resposta: Mercado · R$ 45,90 · 08/11/2026 · Mercado · Banco Lua · Ana (cartão, fatura de 10/12) · pago."""
    contas = contas if contas is not None else calc.mapa_contas(d)
    partes = [l.get("descricao") or "Sem descrição", _brl(calc.num(l.get("valor"))), _dm(l.get("data"))]
    if l.get("parcela"):
        partes[0] += f" ({l['parcela']})"
    cat = _nome_cat(d, l.get("categoria"))
    if cat:
        partes.append(cat)
    c = contas.get(l.get("conta"))
    if c:
        nome = calc.nome_conta(c)
        if l.get("cartao") and c.get("cartao"):
            dc = calc.data_caixa(l, contas, d)
            nome += f" (cartão de crédito, fatura de {_dm(dc.isoformat())})" if dc else " (cartão de crédito)"
        partes.append(nome)
    partes.append(_situacao(l))
    return " · ".join(partes)


def _pago_pela_data(d, l, hoje):
    dc = calc.data_caixa(l, calc.mapa_contas(d), d)
    return bool(dc and dc <= hoje)


# ---------------------------------------------------------------- leitura

def _lancamentos(d, a, hoje):
    de = _data(a.get("de"), hoje.replace(day=1), "de") if a.get("de") else hoje.replace(day=1)
    ate = _data(a.get("ate"), hoje, "ate") if a.get("ate") else calc._data_mes(hoje.year, hoje.month, 31)
    if ate < de:
        raise ErroFerramenta("O fim do período vem antes do começo.")
    if (ate - de).days > MAX_PERIODO:
        raise ErroFerramenta(f"Período grande demais (até {MAX_PERIODO} dias).")
    tipo = a.get("tipo") if a.get("tipo") in ("despesa", "receita") else None
    cat = _categoria(d, a["categoria"], tipo or "despesa") if a.get("categoria") and tipo else None
    if a.get("categoria") and not tipo:  # sem tipo: a categoria pode ser dos dois
        n = _norm(a["categoria"])
        achadas = [c.get("id") for c in d.get("categorias", []) if c.get("id") == a["categoria"] or _norm(c.get("nome")) == n]
        if not achadas:
            achadas = [c.get("id") for c in d.get("categorias", []) if n in _norm(c.get("nome"))]
        if not achadas:
            raise ErroFerramenta(f"Categoria não encontrada: {a['categoria']}.")
        cat = set(achadas)
    conta = _conta(d, a.get("conta")) if a.get("conta") else None
    busca = _norm(a.get("busca"))
    limite = max(1, min(int(calc.num(a.get("limite"), 200) or 200), MAX_LISTA))
    contas = calc.mapa_contas(d)
    achados = []
    for l in calc.ocorrencias_periodo(d, de, ate):  # 1.202.6: com o fixo que a regra do dia útil traz do mês vizinho, como o gastos_mes
        if tipo and l.get("tipo", "despesa") != tipo:
            continue
        if cat and l.get("categoria") not in (cat if isinstance(cat, set) else {cat}):
            continue
        if conta and l.get("conta") != conta:
            continue
        if busca and busca not in _norm(l.get("descricao")) and busca not in _norm(l.get("obs")):
            continue
        achados.append(l)
    achados.sort(key=lambda l: (str(l.get("data") or ""), str(l.get("descricao") or "")), reverse=True)
    entradas = saidas = 0.0
    por_cat = {}
    for l in achados:
        if l.get("ajuste"):
            continue
        v = calc.num(l.get("valor"))
        if calc.estorno(l):
            saidas -= v
        elif l.get("tipo") == "receita":
            entradas += v
        else:
            saidas += v
            nome = _nome_cat(d, l.get("categoria")) or "Sem categoria"
            por_cat[nome] = por_cat.get(nome, 0) + v
    entradas, saidas = calc.sem_negativo(entradas, saidas)
    itens = []
    for l in achados[:limite]:
        virtual = bool(l.get("recorrencia")) and l.get("id") in (None, "", l.get("recorrencia"))  # o fixo ainda não lançado
        it = {"id": f"v:{l['recorrencia']}:{l['competencia']}" if virtual else (l.get("id") or ""),
              "data": l.get("data"), "tipo": "ajuste de saldo" if l.get("ajuste") else "desconto" if l.get("desconto") else
              "aporte" if l.get("aporte") else "estorno" if calc.estorno(l) else "recebimento" if l.get("tipo") == "receita" else "gasto",
              "descricao": l.get("descricao") or "", "valor": round(calc.num(l.get("valor")), 2),
              "categoria": _nome_cat(d, l.get("categoria")), "situacao": _situacao(l)}
        c = contas.get(l.get("conta"))
        if c:
            it["conta"] = calc.nome_conta(c) + (" · cartão de crédito" if l.get("cartao") and c.get("cartao") else "")
            dc = calc.data_caixa(l, contas, d)
            if dc and dc.isoformat() != it["data"]:
                it["data_caixa"] = dc.isoformat()
        for k in ("parcela", "obs"):
            if l.get(k):
                it[k] = l[k]
        if l.get("recorrencia"):
            it["fixo"] = "ainda não lançado" if virtual else True
        if l.get("desconto"):
            it["de"] = l.get("pai") or ""
            it.pop("id")
        itens.append(it)
    return _json({"periodo": {"de": de.isoformat(), "ate": ate.isoformat()}, "encontrados": len(achados), "mostrando": len(itens),
                  "entradas": round(entradas, 2), "saidas": round(saidas, 2),
                  "gastos_por_categoria": {k: round(v, 2) for k, v in sorted(por_cat.items(), key=lambda x: -x[1])},
                  "lancamentos": itens})


MESES_NOME = ("janeiro", "fevereiro", "março", "abril", "maio", "junho", "julho", "agosto", "setembro", "outubro", "novembro", "dezembro")


def _gastos_do_mes(d, ym, ate_dia):
    """{categoria: total} das despesas de um mês até um dia (sem os ajustes de saldo, os aportes, o pagamento de fatura e os pulados)."""
    out = {}
    for cid, v in calc.gastos_categorias(d, ym, ate_dia).items():  # 1.166.0: a mesma conta do O que mais subiu
        nome = _nome_cat(d, cid) or "Sem categoria"
        out[nome] = out.get(nome, 0.0) + v
    return out


def _comparar_meses(d, a, hoje):
    """1.96.0: os gastos por categoria de um mês contra outro, o que mais subiu primeiro."""
    def ym_de(v, campo):
        s = str(v or "").strip()
        if not re.match(r"^\d{4}-(0[1-9]|1[0-2])$", s):
            raise ErroFerramenta(f"{campo}: um mês, AAAA-MM.")
        return s
    agora = hoje.isoformat()[:7]
    mes = ym_de(a["mes"], "mes") if a.get("mes") else agora
    com = ym_de(a["com"], "com") if a.get("com") else integracao.add_ym(mes, -1)
    if mes == com:
        raise ErroFerramenta("Os dois meses são o mesmo.")
    if max(mes, com) > agora:
        raise ErroFerramenta("Um mês que ainda não chegou não tem gastos para comparar.")
    parcial = agora in (mes, com)
    dia = hoje.day if parcial else 31
    g1, g2 = _gastos_do_mes(d, mes, dia), _gastos_do_mes(d, com, dia)
    t1, t2 = sum(g1.values()), sum(g2.values())

    def nome(ym):
        return f"{MESES_NOME[int(ym[5:7]) - 1]} de {ym[:4]}" + (f" (até o dia {dia})" if parcial else "")

    def pct(v, antes):
        return f", {'+' if v >= antes else '−'}{abs(round((v - antes) / antes * 100))}%" if antes else ""
    linhas = [f"Gastos de {nome(mes)}: {_brl(t1)}; de {nome(com)}: {_brl(t2)}{pct(t1, t2)}."]
    if not g1 and not g2:
        return linhas[0] + " Nenhum gasto nos dois."
    dif = sorted(((g1.get(c, 0.0) - g2.get(c, 0.0), c) for c in set(g1) | set(g2)), key=lambda x: (-x[0], x[1]))
    subiu = [(v, c) for v, c in dif if v >= 0.005]
    caiu = [(v, c) for v, c in reversed(dif) if v <= -0.005]
    if subiu:
        linhas.append(f"Subiram ({len(subiu)}):")
        linhas += [f"- {c}: {_brl(g1.get(c, 0))} (antes {_brl(g2.get(c, 0))}; +{_brl(v)}{pct(g1.get(c, 0), g2.get(c, 0))})" for v, c in subiu[:10]]
    else:
        linhas.append("Nenhuma categoria subiu.")
    if caiu:
        linhas.append(f"Caíram ({len(caiu)}):")
        linhas += [f"- {c}: {_brl(g1.get(c, 0))} (antes {_brl(g2.get(c, 0))}; −{_brl(-v)})" for v, c in caiu[:10]]
    return "\n".join(linhas)


MAIS_CARO, MAIS_CARO_MIN = 1.3, 20.0     # 30% acima da média e pelo menos R$ 20 a mais
GRANDE, GRANDE_MIN, GRANDE_BASE = 3.0, 200.0, 5   # 3 vezes a mediana das compras, pelo menos R$ 200, com 5 compras para comparar


def _br_data(dt):
    return f"{dt[8:10]}/{dt[5:7]}"


def _chave_gasto(texto):
    """A descrição sem o que muda de um mês para outro: o mês, os números (a parcela 3/10, o ano) e a pontuação."""
    return calc.chave_descricao(texto)


def _despesas_do_mes(d, ym, ate_dia):
    """As despesas de um mês até um dia, uma a uma (as mesmas do _gastos_do_mes): [(chave, descrição, valor, data, fixo)]."""
    out = []
    for l in calc.ocorrencias_da_data(d, ym):
        dt = str(l.get("data") or "")[:10]
        if dt[:7] != ym or int(dt[8:10] or 0) > ate_dia or l.get("tipo") == "receita" or l.get("ajuste") or l.get("aporte") or l.get("vinculo") or l.get("pulado"):
            continue
        desc = " ".join(str(l.get("descricao") or "").split())
        k, v = _chave_gasto(desc), calc.num(l.get("valor"))
        if k and v > 0:
            out.append((k, desc, v, dt, bool(l.get("recorrencia"))))
    return out


def _fora_do_padrao(d, hoje):
    """1.97.0: o que foge do costume nos gastos do mês, só com a conta (sem a IA): mais caro que a média dos 3 meses anteriores,
    repetido (descrição, valor e dia iguais) e a compra grande que não é de costume."""
    ym = hoje.isoformat()[:7]
    agora = _despesas_do_mes(d, ym, hoje.day)
    antes = [_despesas_do_mes(d, integracao.add_ym(ym, -i), 31) for i in (1, 2, 3)]
    por_mes = []
    for m in antes:
        t = {}
        for k, _, v, _, _ in m:
            t[k] = t.get(k, 0.0) + v
        por_mes.append(t)
    soma, nome = {}, {}
    for k, desc, v, _, _ in agora:
        soma[k] = soma.get(k, 0.0) + v
        nome.setdefault(k, desc)
    caro = []
    for k, v in soma.items():
        vs = [t[k] for t in por_mes if k in t]
        if len(vs) < 2:
            continue
        media = sum(vs) / len(vs)
        if v >= media * MAIS_CARO and v - media >= MAIS_CARO_MIN:
            caro.append((v - media, f"- {nome[k]}: {_brl(v)} (a média de {len(vs)} meses é {_brl(media)}; +{_brl(v - media)}, +{round((v - media) / media * 100)}%)"))
    vistos, rep = {}, []
    for k, desc, v, dt, _ in agora:
        vistos.setdefault((k, round(v, 2), dt), []).append(desc)
    for (k, v, dt), ls in vistos.items():
        if len(ls) > 1 and v >= 5:
            rep.append((dt, f"- {ls[0]}: {len(ls)} vezes de {_brl(v)} em {_br_data(dt)}"))
    base = sorted(v for m in antes for _, _, v, _, _ in m)
    grande = []
    if len(base) >= GRANDE_BASE:
        mediana = base[len(base) // 2] if len(base) % 2 else (base[len(base) // 2 - 1] + base[len(base) // 2]) / 2
        conhecidas = set().union(*por_mes) if por_mes else set()
        for k, desc, v, dt, fixo in agora:
            if not fixo and k not in conhecidas and v >= GRANDE_MIN and v >= mediana * GRANDE:
                grande.append((-v, f"- {desc}: {_brl(v)} em {_br_data(dt)} (uma compra de costume fica perto de {_brl(mediana)})"))
    n = len(caro) + len(rep) + len(grande)
    mes = f"{MESES_NOME[hoje.month - 1]} de {hoje.year} (até o dia {hoje.day})"
    if not n:
        return f"Nada fora do padrão nos gastos de {mes}."
    linhas = [f"Fora do padrão nos gastos de {mes}: {n}."]
    for titulo, ls in (("Mais caro que o costume", sorted(caro, key=lambda x: -x[0])), ("Parece repetido", sorted(rep)), ("Compra grande, fora do costume", sorted(grande))):
        if ls:
            linhas.append(f"{titulo} ({len(ls)}):")
            linhas += [t for _, t in ls[:10]]
    return "\n".join(linhas)


def _previsao_mes(d, hoje):
    """1.98.0: a previsão de gastos do mês, pela conta do calc.previsao_mes (a mesma do cartão do Agora)."""
    p = calc.previsao_mes(d, hoje)
    # 1.150.0: o mês do caixa (O mês fecha); fora do dia 1, com o começo e o fim
    mes = f"{MESES_NOME[int(p['mes'][5:7]) - 1]} de {p['mes'][:4]}"
    if p["inicio"][8:] != "01":
        mes += f" (de {_dm(p['inicio'])[:5]} a {_dm(p['fim'])[:5]})"
    falta = p["dias_mes"] - p["dia"]
    # 1.149.0: primeiro, como o mês fecha (o cartão Fim do mês do Agora, calc.fim_do_mes)
    f = calc.fim_do_mes(d, hoje)
    res = round(f["resultado"])
    fecha = "fecha no zero" if not res else f"vai {'sobrar' if res > 0 else 'faltar'} {_brl(abs(f['resultado']))}"
    sai = f"sai {_brl(f['sai'])}" + (f" e mais {_brl(f['dia_a_dia'])} do dia a dia" if f["dia_a_dia"] else "")
    linhas = [f"Fim de {mes}: {fecha} (entra {_brl(f['entra'])}, {sai}).",
              f"Previsão de gastos de {mes}: {_brl(p['previsto'])}.",
              f"- Até hoje (dia {p['dia']}): {_brl(p['ate_hoje'])}",
              f"- Já marcado até o fim do mês (fixos, parcelas e contas lançadas): {_brl(p['marcado'])}"]
    if p["meses_base"] and falta:
        linhas.append(f"- Dia a dia que ainda deve vir ({_brl(p['por_dia'])} por dia, a média de {p['meses_base']} "
                      f"{'mês' if p['meses_base'] == 1 else 'meses'}, em {falta} {'dia' if falta == 1 else 'dias'}): {_brl(p['dia_a_dia'])}")
    if p["meses_base"]:
        dif = p["previsto"] - p["media"]
        pct = f", {abs(round(dif / p['media'] * 100))}% {'acima' if dif >= 0 else 'abaixo'}" if p["media"] else ""
        linhas.append((f"A média dos últimos {p['meses_base']} meses foi" if p["meses_base"] > 1 else "O mês anterior com gastos somou") + f" {_brl(p['media'])}{pct}.")
    else:
        linhas.append("Sem meses anteriores para comparar: a previsão é só o que já saiu e o que está marcado.")
    return "\n".join(linhas)


AGORA_MAX = 40  # 1.106.0: as linhas do agora (1.202.4: eram 8, e um quadro do CorrerIA dizia que não havia nada do que ficou de fora)
AGORA_DIAS = 3
AVISO_TOM = {"erro": "atrasado", "senha": "atrasado", "venceu": "atrasado", "email": "hoje", "whatsapp": "hoje", "compra": "hoje", "vence": "hoje"}
# 1.106.1 (o dono, no CorrerIA: "faltou ícones"): o que é cada aviso, para o ícone de cada linha no Agora do CorrerIA
AVISO_TIPO = {"email": "fatura", "senha": "fatura", "whatsapp": "fatura", "compra": "fatura", "venceu": "oportunidade", "vence": "oportunidade", "valores": "oportunidade",
              "indices": "oportunidade", "beneficio": "beneficio", "beneficio_para": "beneficio"}


SINAL_TIPO = {"renda": "aviso", "sobra": "saldo", "cartao": "aviso"}  # 1.166.0: o ícone de cada sinal no Hoje do CorrerIA


def texto_agora(d, hoje, avisos=(), sinais=()):
    """1.106.0 (o dono, no CorrerIA: "colocar algumas coisas do tipo agora com os dados da tela cheia, para que o correria vire
    uma centralzinha de infos"): o que vale agora, em linhas curtas, para o Agora do CorrerIA: {linhas: [{texto, detalhe?,
    tom?: atrasado|hoje}], total}. As contas atrasadas, as de hoje e as dos próximos dias (as do integracao.listar, as mesmas
    do CronologIA) e os avisos do Início (o integracao.avisos, que o server.py passa)."""
    itens = []
    for c in integracao.listar(d, hoje, hoje + timedelta(days=AGORA_DIAS), hoje)["contas"]:
        if c["pago"]:
            continue
        v, valor = date.fromisoformat(c["vencimento"]), _brl(c["valor"])
        if c.get("atrasada"):
            itens.append((0, c["vencimento"], {"texto": c["descricao"], "detalhe": f"atrasada · {valor} · venceu {_dm(c['vencimento'])[:5]}", "tom": "atrasado", "tipo": "conta"}))
        elif v == hoje:
            itens.append((1, c["vencimento"], {"texto": c["descricao"], "detalhe": f"vence hoje · {valor}", "tom": "hoje", "tipo": "conta"}))
        else:
            itens.append((3, c["vencimento"], {"texto": c["descricao"], "detalhe": f"vence {'amanhã' if v == hoje + timedelta(days=1) else _dm(c['vencimento'])[:5]} · {valor}", "tipo": "conta"}))
    for a in avisos or ():
        tom = AVISO_TOM.get(a.get("tipo"), "")
        if a.get("titulo"):
            itens.append((0 if tom == "atrasado" else 2, "~", {"texto": str(a["titulo"]), **({"detalhe": str(a["texto"])} if a.get("texto") else {}), **({"tom": tom} if tom else {}),
                                                        "tipo": AVISO_TIPO.get(a.get("tipo"), "aviso")}))
    for s in sinais or ():  # 1.166.0: os sinais vermelhos dos Gráficos (graficos.sinais), depois das contas de hoje
        itens.append((2, "~g", {"texto": s["titulo"], "detalhe": s["texto"], "tom": "atrasado", "tipo": SINAL_TIPO.get(s["id"], "aviso")}))
    e = horas.estado(d, hoje)
    if e["pronto"]:
        # 1.150.0 (o dono: "também criar no agora do correria a opção de colocar as horas trabalhadas"): o novo abre o
        # Lançar horas do GerencIA pelo Adicionar do CorrerIA
        faltam = horas.dias_sem_horas(d, hoje)
        if faltam:  # 1.192.0: a linha dos Avisos do Agora, com os dias
            itens.append((0, "~h", {"texto": _dias_sem_horas(len(faltam)), "detalhe": _lista_dias(faltam), "tom": "atrasado", "tipo": "horas"}))
        det = (f"{horas.fmt_h(e['horas'])} h lançadas · previsão de {horas.fmt_h(e['previsao'])} h · {_brl(e['projetado'])}"
               if e["horas"] else f"nenhuma hora lançada · estimativa de {horas.fmt_h(e['previsao'])} h")
        sem = calc.dia_util(hoje) and horas.falta_hoje(d, hoje.isoformat())
        itens.append((1 if sem else 2, "~h", {"texto": f"Horas de {horas.nome_mes(e['mes'])}", "detalhe": ("hoje sem horas · " if sem else "") + det,
                                              **({"tom": "hoje"} if sem else {}), "tipo": "horas", "novo": "horas"}))
    for x in calc.limites_do_mes(d, hoje):  # 1.201.0 (GE-R01): a que chegou a 90% do Limite por mês; só informa (sem tom)
        if x["perto"]:
            itens.append((3, "~l", {"texto": f"{x['nome']} {calc.limite_como(x)}", "detalhe": f"{calc.fmt_brl(x['gasto'], 0)} de {calc.fmt_brl(x['limite'], 0)} neste mês", "tipo": "aviso"}))
    itens.sort(key=lambda x: (x[0], x[1]))
    return _json({"linhas": [x[2] for x in itens[:AGORA_MAX]], "total": len(itens)})


def _dias_sem_horas(n):
    return "1 dia sem horas" if n == 1 else f"{n} dias sem horas"


def _lista_dias(dias, n=5):
    """1.192.0: «seg, 21/12 · ter, 22/12», os n primeiros e quantos mais."""
    return " · ".join([_dia_h(x) for x in dias[:n]] + ([f"mais {len(dias) - n}"] if len(dias) > n else []))


def _contas_a_pagar(d, a, hoje):
    de = _data(a.get("de"), hoje, "de") if a.get("de") else hoje
    ate = _data(a.get("ate"), hoje, "ate") if a.get("ate") else hoje + timedelta(days=45)
    try:
        r = integracao.listar(d, de, ate, hoje)
    except ValueError as e:
        raise ErroFerramenta(str(e)) from None
    out = []
    for c in r["contas"]:
        it = {"id": c["id"], "tipo": c["tipo"], "descricao": c["descricao"], "valor": c["valor"], "vencimento": c["vencimento"],
              "situacao": "paga" if c["pago"] else "atrasada" if c.get("atrasada") else "a pagar"}
        for k in ("categoria", "conta"):
            if c.get(k):
                it[k] = c[k]
        if c.get("itens"):
            it["compras"] = c["itens"]
        if c.get("codigo"):  # 1.204.0: o código do boleto nunca vai para a IA, só que ele está guardado e o que não bate
            it["codigo_do_boleto"] = c.get("codigo_aviso") or "Guardado: copie nas Contas a pagar do GerencIA ou do CronologIA."
        out.append(it)
    abertas = [c for c in out if c["situacao"] != "paga"]
    return _json({"hoje": hoje.isoformat(), "a_pagar": round(sum(c["valor"] for c in abertas), 2),
                  "atrasadas": round(sum(c["valor"] for c in abertas if c["situacao"] == "atrasada"), 2), "contas": out})


def _investimentos(d, hoje, bens=None):
    ind, corrigir = d.get("indices", {}), calc.corrige_valores(d)
    bancos = {b.get("id"): b.get("nome", "") for b in d.get("bancos", [])}
    out = []
    for i in d.get("investimentos", []):
        it = {"id": i.get("id"), "nome": i.get("nome", ""), "banco": bancos.get(i.get("banco"), ""), "tipo": i.get("tipo", ""),
              "de_quem": "meu" if i.get("titular") != "terceiros" else (i.get("terceiro") or "terceiros"),
              "valor_hoje": round(calc.valor_hoje(i, ind, corrigir, hoje), 2), "valor_informado": round(calc.num(i.get("valor")), 2),
              "informado_em": i.get("data_valor") or "", "rendimento": calc.rotulo_taxa(i),
              "liquidez": "diária" if i.get("liquidez") == "diaria" else "no vencimento"}
        if i.get("vencimento"):
            it["vencimento"] = i["vencimento"]
        if i.get("obs"):
            it["obs"] = i["obs"]
        if cotacoes.limpar_ticker(i.get("ticker")):  # 1.99.0: um papel da bolsa
            it.update(codigo=i["ticker"], quantidade=cotacoes.quantidade(i.get("qtd")))
            if isinstance(i.get("cotacao"), dict) and i["cotacao"].get("preco"):
                it["cotacao"] = i["cotacao"]["preco"]
        out.append(it)
    # 1.78.0: o patrimônio da tela (o placar do Agora): o seu, investido mais os bens (os do InventarIA, com o valor de
    # hoje); antes, a soma dos investimentos (com os de outras pessoas no total)
    casa = bens.get("hoje") or 0 if isinstance(bens, dict) and bens.get("ok") and bens.get("n") and d.get("ajustes", {}).get("bens") is not False else 0
    p = calc.patrimonio(d, hoje, casa)
    pat = {"patrimonio": p["patrimonio"], "investido": p["investido"], "bens": p["bens"], "de_outras_pessoas": p["de_outras_pessoas"],
           "rende_por_mes": p["rende_mes"], "como": "o da tela: só o seu, investido mais os bens; o rende por mês é antes do IR"}
    if casa:
        pat["bens_da_casa"] = {"valor_hoje": p["bens_da_casa"], "itens": bens.get("n"), "de_onde": "InventarIA, com a depreciação de cada categoria"}
    if d.get("ajustes", {}).get("bens") is not False and bens_mod.frase_aviso(bens):  # 1.202.3
        pat["aviso"] = bens_mod.frase_aviso(bens)
    return _json({"patrimonio": pat, "investimentos": out})


def _cadastros(d):
    contas = []
    # 1.183.0 (o dono, com o print da Nota fiscal do InventarIA: "as categorias (e acho que até os bancos tem cores) porque não
    # usar elas aqui igual fizemos nos outros apps?"): a cor do banco em cada conta, a da categoria e a do banco, para quem
    # escolhe por aqui (o InventarIA pelo CorrerIA) mostrar o pontinho na cor
    cor_banco = {b.get("id"): b.get("cor") for b in d.get("bancos", []) if isinstance(b, dict) and b.get("cor")}
    for k, c in calc.mapa_contas(d).items():
        it = {"id": k, "nome": calc.nome_conta(c), "banco": c.get("banco_nome", "")}
        if cor_banco.get(c.get("banco")):
            it["cor"] = cor_banco[c.get("banco")]
        if c.get("pessoa"):
            it["pessoa"] = c["pessoa"]
        it["cartao_de_debito"] = c.get("debito") is not False
        if c.get("cartao"):
            it["cartao_de_credito"] = {"fecha_dia": c.get("fechamento"), "vence_dia": c.get("vencimento")}
            if calc.num(c.get("limite"), 0) > 0:
                it["cartao_de_credito"]["limite"] = round(calc.num(c.get("limite")), 2)
            adic = [{"pessoa": a.get("pessoa"), **({"limite": "o mesmo do cartão principal"} if a.get("mesmo_limite") is True else
                                                   {"limite": round(calc.num(a.get("limite")), 2)} if calc.num(a.get("limite"), 0) > 0 else {})}
                    for a in (c.get("adicionais") or []) if isinstance(a, dict) and a.get("pessoa")]
            if adic:
                it["cartao_de_credito"]["adicionais"] = adic
        if c.get("debito_global"):
            it["cartao_de_debito_global"] = {"moeda": c["debito_global"], "adicional": c.get("debito_global_adicional") is True}
            if c.get("debito_global_adicional") is True and c.get("debito_global_para"):  # 1.77.0
                it["cartao_de_debito_global"]["adicional_para"] = str(c["debito_global_para"])
        if c.get("credito_global"):
            it["cartao_de_credito_global"] = {"moeda": c["credito_global"], "adicional": c.get("credito_global_adicional") is True}
            if c.get("credito_global_adicional") is True and c.get("credito_global_para"):
                it["cartao_de_credito_global"]["adicional_para"] = str(c["credito_global_para"])
        contas.append(it)
    fixos = []
    for r in d.get("recorrencias", []):
        it = {"id": r.get("id"), "descricao": r.get("descricao", ""), "tipo": r.get("tipo", "despesa"), "valor": round(calc.num(r.get("valor")), 2),
              "dia": r.get("dia"), "repete": {1: "mensal", 12: "anual"}.get(calc.meses_fixo(r), "meses"), "desde": r.get("inicio")}
        if it["repete"] == "meses":
            it["cada"] = calc.meses_fixo(r)
        if calc.fds_de(r):
            it["fim_de_semana"] = {"seg": "seguinte", "sex": "anterior"}[calc.fds_de(r)]
        if r.get("fim"):
            it["ate"] = r["fim"]
        if r.get("categoria"):
            it["categoria"] = _nome_cat(d, r["categoria"])
        fixos.append(it)
    terceiros = sorted({i.get("terceiro") for i in d.get("investimentos", []) if i.get("titular") == "terceiros" and i.get("terceiro")})
    return _json({"contas": contas, "categorias": [{"id": c.get("id"), "nome": c.get("nome", ""), "tipo": c.get("tipo", "despesa"), **({"cor": c["cor"]} if c.get("cor") else {}),
                                                  **({"limite": calc.limite_cat(c)} if calc.limite_cat(c) else {})}
                                                 for c in d.get("categorias", [])],
                  "bancos": [{"id": b.get("id"), "nome": b.get("nome", ""), **({"codigo": b["codigo"]} if b.get("codigo") else {}),
                              **({"cor": b["cor"]} if b.get("cor") else {})} for b in d.get("bancos", [])], "fixos": fixos,
                  "pessoas_terceiros": terceiros, "tipos_investimento": {k: v[0] for k, v in TIPOS_INV.items()}, "rendimentos": INDEXADORES})


# ---------------------------------------------------------------- gravação

def _fmt_moeda(v, cod):
    return f"{cambio.MOEDAS[cod][1]} {calc.fmt_num(v, 2)}"


def _cotacao_de(moedas, cod):
    c = (moedas or {}).get(cod) or {}
    if not c.get("valor"):
        raise ErroFerramenta(f"Sem a cotação do {cambio.MOEDAS[cod][0].lower()} do Banco Central agora: diga o valor em reais.")
    return c


def _em_reais(a, moedas):
    """1.100.0: o lançamento dito em dólar, euro ou libra vira reais pela PTAX de hoje; a obs guarda o valor na moeda."""
    cod = cambio.moeda(a.get("moeda"))
    if cod not in cambio.MOEDAS:
        raise ErroFerramenta("moeda: USD, EUR ou GBP (em reais, não mande a moeda).")
    c = _cotacao_de(moedas, cod)
    v = _valor(a.get("valor"))
    nota = f"{_fmt_moeda(v, cod)} a R$ {calc.fmt_num(c['valor'], 4)} (Banco Central, {_dm(c['data'])[:5]})"
    obs = _texto(a.get("obs"), 400)
    return {**{k: x for k, x in a.items() if k != "moeda"}, "valor": round(v * c["valor"], 2), "obs": (obs + " · " if obs else "") + nota}


def texto_conta_de_luz(e, d):
    """O atual e o projetado da conta de luz do mês (a ferramenta conta_de_luz; quem lê o medidor é o server.py)."""
    if not e.get("ligado"):
        return "A conta de luz pelo consumo está desligada: liga em Mais › Configurações › Integrações › Conta de luz (o fixo, o medidor e o preço do kWh)."
    u = e.get("ultimo")
    if not u:
        return e.get("erro") or "Ainda não há consumo lido neste mês."
    fixo = next((r.get("descricao") for r in d.get("recorrencias", []) if r.get("id") == e.get("fixo")), "") or "o fixo"
    k = lambda v: calc.fmt_num(v, 1)  # noqa: E731
    out = [f"{fixo}, pelo consumo de energia deste mês:",
           f"- Até hoje (dia {u['dia']} de {u['dias']}): {k(u['kwh'])} kWh, {_brl(u['atual'])}",
           f"- Projeção do mês: {k(u['kwh_projetado'])} kWh, {_brl(u['projetado'])}",
           f"Conta: kWh × R$ {calc.fmt_num(e.get('preco') or 0, 4)}" + (f" + {calc.fmt_num(e.get('extra') or 0, 0)}%" if e.get("extra") else "") + "."]
    out.append("O fixo deste mês já está pago: o valor dele não muda." if u.get("pago") else "O fixo deste mês fica com a projeção até ser pago.")
    if e.get("erro"):
        out.append(e["erro"])
    return "\n".join(out)


def texto_cambio(moedas, a):
    """As cotações de hoje e, com valor, a conversão (a ferramenta cambio; quem busca a PTAX é o server.py)."""
    if not moedas:
        raise ErroFerramenta("O Banco Central não respondeu agora: tente daqui a pouco.")
    linhas = [f"- {cambio.MOEDAS[k][0]}: R$ {calc.fmt_num(moedas[k]['valor'], 4)} ({_dm(moedas[k]['data'])})" for k in cambio.MOEDAS if k in moedas]
    out = []
    if a.get("valor") is not None:
        v = _valor(a.get("valor"))
        cod = cambio.moeda(a.get("moeda") or "USD")
        if cod == "BRL":
            para = cambio.moeda(a.get("para") or "USD")
            if para not in cambio.MOEDAS:
                raise ErroFerramenta("para: USD, EUR ou GBP.")
            c = _cotacao_de(moedas, para)
            out.append(f"{_brl(v)} são {_fmt_moeda(v / c['valor'], para)} pela cotação de {_dm(c['data'])}.")
        elif cod in cambio.MOEDAS:
            c = _cotacao_de(moedas, cod)
            out.append(f"{_fmt_moeda(v, cod)} são {_brl(v * c['valor'])} pela cotação de {_dm(c['data'])}.")
        else:
            raise ErroFerramenta("moeda: USD, EUR, GBP ou BRL.")
    out += ["Cotação de venda do Banco Central (PTAX):"] + linhas
    out.append("No cartão ou na conta global o valor sai um pouco diferente (a cotação do banco e o IOF).")
    return "\n".join(out)


def _lancar(d, a, hoje):
    tipo = a.get("tipo")
    if tipo not in ("despesa", "receita"):
        raise ErroFerramenta("tipo: despesa (gasto) ou receita (recebimento).")
    desc = _texto(a.get("descricao"))
    if not desc:
        raise ErroFerramenta("Falta a descrição.")
    valor = _valor(a.get("valor"))
    data = _data(a.get("data"), hoje)
    # 1.98.0: sem categoria no pedido, a que a casa costuma dar a essa descrição (aprendida do que já foi lançado e corrigido)
    sem_cat = a.get("categoria") is None or str(a.get("categoria")).strip() == ""
    cat = (calc.categoria_aprendida(d, tipo, desc) if sem_cat else "") or _categoria(d, a.get("categoria"), tipo)
    conta = _conta(d, a.get("conta"))
    contas = calc.mapa_contas(d)
    cartao = a.get("cartao") is True  # numa receita, o estorno (1.192.0)
    if cartao and not (contas.get(conta) or {}).get("cartao"):
        raise ErroFerramenta("Essa conta não tem cartão de crédito." if conta else "Diga a conta do cartão de crédito.")
    base = {"tipo": tipo, "descricao": desc, "valor": valor, "categoria": cat, "conta": conta, "cartao": cartao, "obs": _texto(a.get("obs"), 500)}
    if tipo == "despesa" and cat == "c-investimentos":  # aplicação nos investimentos: uma saída do tipo Aporte
        base.update(aporte=True, cartao=False)
    _abate(d, a, base, {})
    total = int(calc.num(a.get("parcelas"), 0) or 0)
    atual = int(calc.num(a.get("parcela_atual"), 1) or 1)
    if total and not 2 <= total <= 120:
        raise ErroFerramenta("parcelas: de 2 a 120.")
    if total and not 1 <= atual <= total:
        raise ErroFerramenta("parcela_atual: de 1 até o total de parcelas.")
    # 1.192.0: com o total da compra (a nota do InventarIA manda), as parcelas somam o total, como na tela: R$ 100,00 em 3 vezes
    # entrava como 3 de R$ 33,33. Os centavos da diferença ficam na última
    ultima = valor
    if a.get("valor_total") is not None:
        if not total:
            raise ErroFerramenta("valor_total: só em parcelas. Sem parcelas, use valor.")
        cents = round(_valor(a.get("valor_total"), "valor_total") * 100)
        if cents < total:
            raise ErroFerramenta("valor_total: pequeno demais para tantas parcelas.")
        valor = base["valor"] = cents // total / 100
        ultima = round((cents - cents // total * (total - 1)) / 100, 2)
    iguais = [x for x in d.get("lancamentos", []) if not x.get("pulado") and x.get("data") == data.isoformat()
              and abs(calc.num(x.get("valor")) - valor) < 0.005 and _norm(x.get("descricao")) == _norm(desc)]
    novos = []
    if total:
        grupo = "g-" + integracao.uid()
        for p in range(atual, total + 1):
            dt = calc._data_mes(data.year, data.month + (p - atual), data.day).isoformat()
            novos.append(dict(base, id=integracao.uid(), data=dt, parcela=f"{p}/{total}", grupo=grupo, pago=False))
        novos[-1]["valor"] = ultima
        novos[0]["pago"] = a["pago"] if isinstance(a.get("pago"), bool) else _pago_pela_data(d, novos[0], hoje)
    else:
        l = dict(base, id=integracao.uid(), data=data.isoformat())
        l["pago"] = a["pago"] if isinstance(a.get("pago"), bool) else _pago_pela_data(d, l, hoje)
        novos.append(l)
    d["lancamentos"].extend(novos)
    if len(novos) == 1:
        txt = "Lançado: " + _descrever(d, novos[0], contas) + f". id: {novos[0]['id']}"
    else:
        txt = (f"Lançadas {len(novos)} parcelas de {_brl(valor)}{'' if ultima == valor else f', a última de {_brl(ultima)}'} "
               f"({novos[0]['parcela']} a {novos[-1]['parcela']}), de "
               f"{_dm(novos[0]['data'])} a {_dm(novos[-1]['data'])}. A primeira: " + _descrever(d, novos[0], contas)
               + ". ids: " + ", ".join(x["id"] for x in novos))
    if iguais:
        txt += f"\nAtenção: já havia um lançamento igual (id {iguais[0].get('id')}). Se foi engano, apague um deles."
    return txt


def _achar_lanc(d, lid):
    lid = str(lid or "").strip()
    if not lid:
        raise ErroFerramenta("Falta o id.")
    if lid.startswith("f:"):
        raise ErroFerramenta("Isso é uma fatura de cartão: mude as compras dela, uma a uma.")
    try:
        return integracao._achar(d, lid)
    except LookupError:
        raise ErroFerramenta(f"Não encontrei o lançamento {lid}. Busque o id com gerencia_lancamentos.") from None
    except ValueError:
        raise ErroFerramenta(f"Id inválido: {lid}.") from None


def _real(d, l):
    """O lançamento que fica nos dados: um fixo ainda não lançado vira lançamento daquele mês."""
    if l.get("virtual"):
        x = integracao._materializar(l, pago=False)
        d["lancamentos"].append(x)
        return x
    return l


def _trava_luz(d, a, luz, hoje):
    """1.143.1 (o dono: "se a despesa é de luz e tá configurado para sincronizar automaticamente, aqui deve bloquear o
    valor"): com a Conta de luz ligada, o valor deste mês do fixo dela vem do consumo e muda sozinho até ser pago; como na
    tela, o valor só muda junto com o pago."""
    if "valor" not in a:
        return
    l = _achar_lanc(d, a.get("id"))
    pago = a["pago"] is True if "pago" in a else bool(l.get("pago"))
    # 1.144.1 (o dono: "ainda está deixando alterar o valor… se tá configurado o medidor da luz não deveria deixar alterar o
    # valor"): todo mês ainda não pago do fixo, também os próximos (o valor entra pelo consumo quando o mês começa)
    if l.get("recorrencia") == luz and l.get("tipo") != "receita" and not pago:
        raise ErroFerramenta("O valor da conta de luz vem do consumo de energia e muda sozinho até ser pago. Para pôr "
                             "o valor da conta, mande pago: true junto (ou use marcar_pago com o valor).")


def _trava_horas(d, a, hoje):
    """1.150.0: o salário por hora, como a luz: o valor de um mês ainda não recebido vem das horas; só muda junto com o pago."""
    if "valor" not in a:
        return
    l = _achar_lanc(d, a.get("id"))
    if horas.travado(d, l, hoje) and not (a.get("pago") is True):
        raise ErroFerramenta("O valor desse salário vem das horas lançadas e muda sozinho até ser recebido. Para pôr o valor "
                             "que entrou, mande pago: true junto (ou use marcar_pago com o valor).")


def _abate(d, a, l, fixo):
    """1.206.0: o Abate no imposto pelo CorrerIA, no lançamento l (o fixo: o dele). O CPF ou CNPJ que ele já tem fica."""
    if "abate_no_imposto" not in a and "gasto_de" not in a:
        return
    ir = imposto.ir_de(l, {l.get("recorrencia"): fixo})
    if a.get("abate_no_imposto", bool(ir) or "gasto_de" in a) is not True:
        l["ir"] = None
        if not fixo.get("ir"):
            l.pop("ir")
        return
    if l.get("tipo") == "receita" or not imposto.tipo(next((c for c in d.get("categorias", []) if c.get("id") == l.get("categoria")), None)):
        raise ErroFerramenta("abate_no_imposto: só numa despesa da categoria Saúde ou Educação.")
    l["ir"] = {"quem": "", "doc": "", **(ir or {}), **({"quem": _texto(a["gasto_de"], 60)} if "gasto_de" in a else {})}


def _editar(d, a, hoje):
    l = _achar_lanc(d, a.get("id"))
    contas = calc.mapa_contas(d)
    antes = _descrever(d, l, contas)
    novo = {}
    if "descricao" in a:
        novo["descricao"] = _texto(a["descricao"]) or l.get("descricao", "")
    if "valor" in a:
        novo["valor"] = _valor(a["valor"])
    if "data" in a:
        novo["data"] = _data(a["data"], hoje).isoformat()
    if "categoria" in a:
        novo["categoria"] = _categoria(d, a["categoria"], l.get("tipo", "despesa"))
    if "conta" in a:
        novo["conta"] = _conta(d, a["conta"])
    if "obs" in a:
        novo["obs"] = _texto(a["obs"], 500)
    if "pago" in a:
        novo["pago"] = a["pago"] is True
    if "cartao" in a or "conta" in novo:
        cartao = (a.get("cartao") if "cartao" in a else l.get("cartao")) is True
        conta = novo.get("conta", l.get("conta"))
        if cartao and not (contas.get(conta) or {}).get("cartao"):
            if "cartao" in a:
                raise ErroFerramenta("Essa conta não tem cartão de crédito.")
            cartao = False
        novo["cartao"] = cartao
    if not novo and "abate_no_imposto" not in a and "gasto_de" not in a:
        raise ErroFerramenta("Diga o que muda (descricao, valor, data, categoria, conta, cartao, pago, abate_no_imposto, gasto_de ou obs).")
    if l.get("pulado"):
        raise ErroFerramenta("Esse lançamento foi apagado deste mês.")
    fixo = next((r for r in d["recorrencias"] if r.get("id") and r["id"] == l.get("recorrencia")), {})
    _abate(d, a, dict(l, **novo), fixo)  # o que não vale, antes de mudar
    x = _real(d, l)
    estava, tinha = bool(x.get("pago")), integracao.aplicado(x)
    if any(k in novo and (novo[k] or "") != (x.get(k) or "") for k in ("data", "conta", "cartao")):
        x.pop("fatura", None)  # 1.192.0: a compra paga que mudou de dia ou de cartão vai para a fatura de agora
    x.update(novo)
    _abate(d, a, x, fixo)
    if x.get("aporte"):
        x["cartao"] = False
    if "pago" in novo and integracao.e_aporte(d, x):
        integracao.somar_aporte(d, x, estava, tinha, hoje)
    _baixa_vinculados(d, x)  # como o Salvar da tela: o recebimento fixo leva junto as despesas vinculadas (o plano de saúde)
    return f"Alterado: {_descrever(d, x, contas)}. Antes: {antes}." + _texto_aporte(d, x, estava, tinha, hoje) + f" id: {x['id']}"


def _texto_aporte(d, x, estava, tinha, hoje):
    """1.199.0: o que o aporte marcado (ou desfeito) fez no investimento, para a resposta dizer."""
    if not integracao.e_aporte(d, x):
        return ""
    inv = next((i for i in d.get("investimentos", []) if i.get("id") and i["id"] == x.get("investimento")), None)
    dif = round(integracao.aplicado(x) - tinha, 2)
    if inv and dif:
        fica = calc.valor_hoje(inv, d.get("indices", {}), calc.corrige_valores(d), hoje)
        return f" {'Somou' if dif > 0 else 'Tirou'} {_brl(abs(dif))} {'em' if dif > 0 else 'de'} {inv.get('nome', '')}, que fica com {_brl(fica)}."
    if x.get("pago") and not estava and not inv and any(i.get("titular") != "terceiros" for i in d.get("investimentos", [])):
        return " Não somou em nenhum investimento: se a pessoa disser em qual entrou, mande de novo com investimento."
    return ""


def texto_dicas(valem, assinaturas, desligadas=False):
    """1.95.0: as dicas de economia para a IA: as que valem (o plano anual, com o que sobra por ano) e as assinaturas achadas."""
    if desligadas:
        return "As dicas de economia estão desligadas no GerencIA (Mais › Configurações › Opções)."
    if not assinaturas:
        return "O GerencIA não achou assinaturas nos fixos nem nas faturas: sem dicas por enquanto."
    L = []
    if valem:
        L.append(f"{len(valem)} {'dica' if len(valem) == 1 else 'dicas'} de economia (pagar o plano anual; o que sobra por ano, já com o que o dinheiro renderia):")
        L += [f"- {x['nome']}: paga {_brl(x['valor'])} por mês; o anual custa {_brl(x['preco_anual'])} e sobram uns {_brl(x['real'])} por ano"
              + (f" (preço conferido em {_dm(str(x['conferido'])[:10])})" if x.get("conferido") else "") for x in valem[:10]]
    else:
        L.append("Nenhuma dica de economia agora.")
    resto = [a for a in assinaturas if not any(v.get("chave") == a.get("chave") for v in valem)]
    if resto:
        L.append("As outras assinaturas que o app acompanha: " + "; ".join(f"{a['nome']} ({_brl(a['valor'])})" for a in resto[:12]) + ".")
    return "\n".join(L)


def _baixa_vinculados(d, rec):
    """baixaVinculados do app.js: a receita fixa recebida (ou desfeita) leva junto as despesas fixas e avulsas vinculadas a ela
    no mesmo mês (o mesmo dia, a mesma conta, fora do cartão)."""
    if not rec or not rec.get("recorrencia") or rec.get("tipo") != "receita":
        return
    ym = rec.get("competencia") or str(rec.get("data") or "")[:7]
    pago = bool(rec.get("pago"))
    for r in d.get("recorrencias", []):
        if r.get("tipo") == "receita" or r.get("vinculo") != rec["recorrencia"] or not calc.ativa_em(r, ym):
            continue
        x = next((y for y in d["lancamentos"] if y.get("recorrencia") == r.get("id") and y.get("competencia") == ym), None)
        if x:
            if not x.get("pulado"):
                x.update(pago=pago, data=rec.get("data"), conta=rec.get("conta") or x.get("conta", ""), cartao=False)
        elif pago:
            d["lancamentos"].append(integracao._materializar(dict(r, data=rec.get("data"), recorrencia=r["id"], competencia=ym),
                                                             pago=True, conta=rec.get("conta") or r.get("conta", ""), cartao=False))
    for x in d["lancamentos"]:
        if x.get("tipo") != "receita" and not x.get("recorrencia") and x.get("vinculo") == rec["recorrencia"] and str(x.get("data") or "")[:7] == ym:
            x.update(pago=pago, data=rec.get("data"), conta=rec.get("conta") or x.get("conta", ""), cartao=False)


def _alterar_lote(d, a, hoje):
    """O Alterar do Caixa › Selecionar (lselAlterar e mutLote do app.js): a categoria e a situação de vários, de um tipo só."""
    ids = a.get("ids")
    if not isinstance(ids, list) or not ids:
        raise ErroFerramenta("ids: a lista dos ids (de gerencia_lancamentos).")
    if "categoria" not in a and "pago" not in a:
        raise ErroFerramenta("Diga o que muda: categoria e/ou pago.")
    if "pago" in a and not isinstance(a["pago"], bool):
        raise ErroFerramenta("pago é true ou false.")
    ls = [_achar_lanc(d, i) for i in dict.fromkeys(str(x) for x in ids)]
    nao = [l for l in ls if str(l.get("id")).startswith("d:") or l.get("desconto") or (l.get("vinculo") and l.get("tipo") != "receita")
           or l.get("ajuste") or l.get("aporte") or l.get("pulado")]
    if nao:
        raise ErroFerramenta("Estes não mudam assim (desconto, despesa vinculada a um recebimento, ajuste, aporte ou apagado do mês): "
                             + "; ".join(_descrever(d, l) for l in nao) + ".")
    tipos = {l.get("tipo", "despesa") for l in ls}
    if len(tipos) > 1:
        raise ErroFerramenta("Uma seleção é de um tipo só: mande só despesas ou só receitas.")
    tipo = tipos.pop()
    if "pago" in a and any(l.get("cartao") for l in ls):
        raise ErroFerramenta("Compras no cartão não mudam a situação (quem paga é a fatura): tire-as do pedido ou mude só a categoria.")
    if a.get("pago") and (sem := [l for l in ls if not l.get("pago") and not (l.get("valor") or 0) > 0]):  # 1.202.5: entravam com R$ 0,00
        raise ErroFerramenta("Sem valor: " + "; ".join(_descrever(d, l) for l in sem) + ". Marque cada um com gerencia_marcar_pago, dizendo o valor.")
    cat = _categoria(d, a["categoria"], tipo) if "categoria" in a else None
    n = 0
    for l in ls:
        muda = {}
        if cat is not None and (l.get("categoria") or "") != cat:
            muda["categoria"] = cat
        if "pago" in a and bool(l.get("pago")) != a["pago"]:
            muda["pago"] = a["pago"]
        if not muda:
            continue
        x = integracao._materializar(l, **muda) if l.get("virtual") else l
        if l.get("virtual"):
            d["lancamentos"].append(x)
        else:
            x.update(muda)
        if "pago" in muda:
            _baixa_vinculados(d, x)
        n += 1
    if not n:
        return f"Nada mudou: os {len(ls)} já estavam assim."
    o_que = " e ".join(([f"categoria {next((c.get('nome') for c in d['categorias'] if c.get('id') == cat), cat) or 'sem categoria'}"] if cat is not None else [])
                       + ([("recebido" if a["pago"] else "a receber") if tipo == "receita" else ("pago" if a["pago"] else "a pagar")] if "pago" in a else []))
    return f"{n} {'lançamento alterado' if n == 1 else 'lançamentos alterados'} ({o_que})" + (f"; {len(ls) - n} já estavam assim." if n < len(ls) else ".")


def _apagar(d, a, hoje):
    l = _achar_lanc(d, a.get("id"))
    txt = _descrever(d, l)
    if l.get("recorrencia"):  # num fixo, só o daquele mês: a ocorrência fica marcada como pulada (como no app)
        x = integracao._materializar(l, pulado=True) if l.get("virtual") else l
        if l.get("virtual"):
            d["lancamentos"].append(x)
        x["pulado"] = True
        return f"Apagado só deste mês (o fixo continua nos outros): {txt}"
    d["lancamentos"] = [x for x in d["lancamentos"] if x.get("id") != l.get("id")]
    return f"Apagado: {txt}"


def _marcar_pago(d, a, hoje):
    cid = str(a.get("id") or "").strip()
    pago = a.get("pago") is not False
    valor = _valor(a["valor"]) if a.get("valor") not in (None, "", 0) else None
    banco = _valor(a["total_no_banco"], "total_no_banco") if pago and a.get("total_no_banco") not in (None, "", 0) else None
    if cid.startswith("f:"):
        try:
            f = integracao._achar_fatura(d, cid)
        except (LookupError, ValueError):
            raise ErroFerramenta(f"Fatura não encontrada: {cid}. Veja em gerencia_contas_a_pagar.") from None
        if valor is not None:
            raise ErroFerramenta("Uma fatura se paga inteira (sem valor). Para mudar um valor, edite a compra. Se o total do banco é outro, mande "
                                 "total_no_banco.")
        if banco and f["pago"]:
            raise ErroFerramenta("Essa fatura já está paga. Para mudar o total, desfaça antes (pago false) e marque de novo.")
        antes = len(d["lancamentos"])
        integracao.pagar(d, cid, None, pago=pago, hoje=hoje)
        dif = integracao.dif_da_fatura(d, f, banco, hoje) if banco else 0
        if len(d["lancamentos"]) < antes:  # o desfeito tirou a diferença: a fatura volta ao total das compras
            f = integracao._achar_fatura(d, cid)
        return (f"{'Paga' if pago else 'Voltou para a pagar'}: {f['descricao']} · {_brl(f['valor'] + dif)} · vence {_dm(f['vencimento'])} ({f['itens']} compras)."
                + (f" {'Faltavam' if dif > 0 else 'Sobravam'} {_brl(abs(dif))} aqui: entrou na fatura como Diferença da fatura." if dif else ""))
    if banco:
        raise ErroFerramenta("total_no_banco: só numa fatura.")
    l = _achar_lanc(d, cid)
    if l.get("pulado"):
        raise ErroFerramenta("Esse lançamento foi apagado deste mês.")
    if l.get("ajuste") or l.get("desconto"):
        raise ErroFerramenta("Esse lançamento não se paga.")
    estava, tinha, inv = bool(l.get("pago")), integracao.aplicado(l), str(a.get("investimento") or "").strip()
    if inv and pago:
        if not integracao.e_aporte(d, l):
            raise ErroFerramenta("investimento: só num aporte.")
        if not any(i.get("id") == inv and i.get("titular") != "terceiros" for i in d.get("investimentos", [])):
            raise ErroFerramenta(f"Investimento não encontrado: {inv}. Veja os ids em gerencia_investimentos.")
        if tinha and inv != l.get("investimento"):
            raise ErroFerramenta("Esse aporte já somou em outro investimento. Desfaça antes (pago false) e marque de novo.")
    if pago and not (valor or l.get("valor") or 0) > 0:  # 1.202.4: entrava com R$ 0,00
        raise ErroFerramenta(f"{l.get('descricao')} está sem valor: mande valor (quanto foi pago).")
    x = integracao._marcar(d, l, pago, valor if pago else None, hoje=hoje, investimento=inv or None)
    if x is None:
        return f"Já estava a pagar: {_descrever(d, l)}."
    _baixa_vinculados(d, x)  # o salário recebido leva junto o plano vinculado (o mutPagar da tela)
    return ("Marcado: " if pago else "Desfeito: ") + _descrever(d, x) + "." + _texto_aporte(d, x, estava, tinha, hoje) + f" id: {x['id']}"


def _atualizar_inv(d, a, hoje):
    iid = str(a.get("id") or "").strip()
    inv = next((i for i in d.get("investimentos", []) if i.get("id") == iid), None)
    if not inv:
        raise ErroFerramenta(f"Investimento não encontrado: {iid}. Veja os ids em gerencia_investimentos.")
    dados = [k for k in ("saldo", "aporte", "resgate", "quantidade") if a.get(k) is not None]
    if len(dados) != 1:
        raise ErroFerramenta("Mande um só: saldo (o de agora), aporte, resgate ou, num papel da bolsa, quantidade.")
    ind, corrigir = d.get("indices", {}), calc.corrige_valores(d)
    antes = round(calc.valor_hoje(inv, ind, corrigir, hoje), 2)
    if dados[0] == "quantidade":  # 1.99.0: um papel da bolsa: a quantidade de agora; o valor é ela vezes a última cotação
        q = cotacoes.quantidade(a["quantidade"])
        if not cotacoes.limpar_ticker(inv.get("ticker")):
            raise ErroFerramenta("Esse investimento não tem código da bolsa: mande saldo, aporte ou resgate.")
        if not q:
            raise ErroFerramenta("quantidade: quantas ações ou cotas, um número maior que zero.")
        inv["qtd"] = q
        preco = (inv.get("cotacao") or {}).get("preco")
        if preco:
            calc.definir_valor(inv, round(q * preco, 2), hoje, ind, corrigir, hoje)
            return f"Atualizado: {inv.get('nome', '')}: {q:g} de {inv['ticker']} a {_brl(preco)} = {_brl(round(q * preco, 2))} (antes {_brl(antes)})."
        return f"Atualizado: {inv.get('nome', '')}: {q:g} de {inv['ticker']}. O valor entra na próxima atualização das cotações."
    k = dados[0]
    v = _valor(a[k], k, zero=k == "saldo")
    novo = v if k == "saldo" else antes + v if k == "aporte" else antes - v
    if novo < 0:
        raise ErroFerramenta(f"O resgate é maior que o valor de hoje ({_brl(antes)}).")
    calc.definir_valor(inv, novo, hoje, ind, corrigir, hoje)
    dif = round(novo - antes, 2)
    obs = "sem mudança" if abs(dif) < 0.005 else f"{'aporte' if dif > 0 else 'resgate'} de {_brl(abs(dif))}"
    return f"Atualizado: {inv.get('nome', '')}: {_brl(antes)} → {_brl(novo)} ({obs})."


def _inv(d, v, campo="id"):
    iid = str(v or "").strip()
    inv = next((i for i in d.get("investimentos", []) if i.get("id") == iid), None)
    if not inv:
        raise ErroFerramenta(f"Investimento não encontrado ({campo}): {iid}. Veja os ids em gerencia_investimentos.")
    return inv


def _transferir_inv(d, a, hoje):
    """O confirmarTransferir do app.js: o valor sai de um e entra no outro, pelo valor de hoje; passando tudo, a origem pode sair."""
    de, para = _inv(d, a.get("de"), "de"), _inv(d, a.get("para"), "para")
    if de is para:
        raise ErroFerramenta("A origem e o destino são o mesmo investimento.")
    ind, corrigir = d.get("indices", {}), calc.corrige_valores(d)
    atual = round(calc.valor_hoje(de, ind, corrigir, hoje), 2)
    if a.get("tudo") is True and a.get("valor") is None:
        v = atual
    elif a.get("valor") is None:
        raise ErroFerramenta("Diga o valor, ou tudo true.")
    else:
        v = _valor(a.get("valor"))
    if not v > 0 or v > atual + 0.005:
        raise ErroFerramenta(f"O valor passa do que há em {de.get('nome', '')} hoje ({_brl(atual)}).")
    tudo = abs(v - atual) < 0.005
    if a.get("apagar_origem") is True and not tudo:
        raise ErroFerramenta("apagar_origem só vale passando tudo.")
    calc.definir_valor(para, round(calc.valor_hoje(para, ind, corrigir, hoje) + v, 2), hoje, ind, corrigir, hoje)
    if tudo and a.get("apagar_origem") is True:
        d["investimentos"] = [i for i in d["investimentos"] if i is not de]
        fim = f"; {de.get('nome', '')} saiu da lista"
    else:
        calc.definir_valor(de, 0 if tudo else round(atual - v, 2), hoje, ind, corrigir, hoje)
        fim = ""
    return f"Transferido {_brl(v)} de {de.get('nome', '')} para {para.get('nome', '')}{fim}."


def _apagar_inv(d, a, hoje):
    inv = _inv(d, a.get("id"))
    valor = round(calc.valor_hoje(inv, d.get("indices", {}), calc.corrige_valores(d), hoje), 2)
    d["investimentos"] = [i for i in d["investimentos"] if i is not inv]
    return f"Investimento apagado: {inv.get('nome', '')} ({_brl(valor)})."


def _ajustar_saldo(d, a, hoje):
    """O Ajustar saldo da tela (confirmarAjuste no app.js): a diferença para o saldo dito vira um lançamento de ajuste, pago hoje."""
    v = a.get("saldo")
    if isinstance(v, bool) or not isinstance(v, (int, float)) or v != v or abs(v) > 1e11:
        raise ErroFerramenta("saldo precisa ser um número, em reais (o saldo certo de agora).")
    antes = round(calc.caixa(d, hoje)["saldo"], 2)
    dif = round(float(v) - antes, 2)
    if abs(dif) < 0.01:
        return f"O saldo já está certo: {_brl(antes)}."
    d["lancamentos"].append({"id": integracao.uid(), "tipo": "receita" if dif > 0 else "despesa", "descricao": "Ajuste de saldo", "valor": abs(dif),
                             "categoria": "", "conta": "", "cartao": False, "data": hoje.isoformat(), "pago": True, "ajuste": True, "obs": ""})
    return f"Saldo ajustado: {_brl(antes)} → {_brl(round(float(v), 2))} (ajuste de {'+' if dif > 0 else '-'}{_brl(abs(dif))})."


def _novo_inv(d, a, hoje):
    nome = _texto(a.get("nome"), 80)
    if not nome:
        raise ErroFerramenta("Falta o nome.")
    tipo = a.get("tipo")
    if tipo not in TIPOS_INV:
        raise ErroFerramenta("Tipo inválido. Use: " + ", ".join(TIPOS_INV) + ".")
    _, idx_p, taxa_p, liq_p = TIPOS_INV[tipo]
    idx = a.get("indexador") or idx_p
    if idx not in INDEXADORES:
        raise ErroFerramenta("Rendimento inválido. Use: " + ", ".join(INDEXADORES) + ".")
    taxa = 0 if idx in ("poupanca", "parado") else (calc.num(a.get("taxa")) if a.get("taxa") is not None else (taxa_p if idx == idx_p else 0))
    liq = a.get("liquidez") if a.get("liquidez") in ("diaria", "vencimento") else liq_p
    venc = _data(a.get("vencimento"), hoje, "vencimento").isoformat() if a.get("vencimento") else None
    # 1.99.0: um papel da bolsa: o código e a quantidade (o valor vem da cotação; sem ela ainda, o que a pessoa disse ou zero)
    ticker = cotacoes.limpar_ticker(a.get("codigo")) if a.get("codigo") else ""
    qtd = cotacoes.quantidade(a.get("quantidade")) if a.get("quantidade") is not None else 0
    if a.get("codigo") and not ticker:
        raise ErroFerramenta("codigo: o código na bolsa, como PETR4 ou MXRF11.")
    if bool(ticker) != bool(qtd):
        raise ErroFerramenta("Num papel da bolsa, mande o codigo e a quantidade juntos.")
    if a.get("valor") is None and not ticker:
        raise ErroFerramenta("Falta o valor de hoje.")
    valor = _valor(a.get("valor"), zero=True) if a.get("valor") is not None else 0
    banco_nome = _texto(a.get("banco"), 60)
    b = None
    if banco_nome:
        n = _norm(banco_nome)
        b = next((x for x in d["bancos"] if _norm(x.get("nome")) == n), None) or \
            next((x for x in d["bancos"] if _norm(x.get("nome")) and (_norm(x.get("nome")) in n or n in _norm(x.get("nome")))), None)
        if not b:
            usadas = {x.get("cor") for x in d["bancos"]}
            b = {"id": "b-" + integracao.uid(), "nome": banco_nome, "cor": next((c for c in CORES_BANCO if c not in usadas), CORES_BANCO[0]),
                 "obs": "", "contas": []}
            d["bancos"].append(b)
    dono = _texto(a.get("de_quem"), 60)
    if _norm(dono) in ("meu", "minha", "eu", "proprio", "propria"):
        dono = ""
    agora = datetime.now().isoformat(timespec="seconds")
    inv = {"id": integracao.uid(), "nome": nome, "banco": b["id"] if b else "", "tipo": tipo, "valor": valor, "data_valor": hoje.isoformat(),
           "indexador": idx, "taxa": taxa, "liquidez": liq, "vencimento": venc, "titular": "terceiros" if dono else "meu", "terceiro": dono,
           "obs": "", "fotos": [], "criado_em": agora, "atualizado_em": agora}
    if ticker:
        inv.update(ticker=ticker, qtd=qtd)
    d["investimentos"].append(inv)
    return (f"Cadastrado: {nome}{' · ' + b['nome'] if b else ''} · {TIPOS_INV[tipo][0]} · {calc.rotulo_taxa(inv)} · {_brl(valor)}"
            + (f" · {qtd:g} de {ticker} (o valor acompanha a cotação, com a chave da brapi posta no app)" if ticker else "")
            + (f" · vence {_dm(venc)}" if venc else "") + (f" · de {dono}" if dono else "") + f". id: {inv['id']}")


FDS_ARG = {"mantem": "", "seguinte": "seg", "anterior": "sex", "segunda": "seg", "sexta": "sex"}  # segunda e sexta: as de antes


def _fds(v):
    """1.152.0: o fim_de_semana das ferramentas virando o fds do fixo («» o dia mesmo, «seg» ou «sex»); 1.165.0: o dia útil
    seguinte ou o anterior (o feriado também)."""
    v = str(v or "").strip().lower()
    if v not in FDS_ARG:
        raise ErroFerramenta("fim_de_semana: mantem, seguinte (o dia útil seguinte) ou anterior (o dia útil anterior).")
    return FDS_ARG[v]


def _quando_fixo(r):
    """Todo dia 10 (no fim de semana ou feriado, no dia útil seguinte); todo ano em 10/03; a cada 3 meses, dia 10."""
    base = (f"todo ano em {int(calc.num(r.get('dia'), 1)):02d}/{str(r.get('inicio') or '')[5:7]}" if calc.meses_fixo(r) == 12
            else calc.quando_fixo(r))
    f = calc.fds_de(r)
    return base + (f" ({calc.FDS_TXT[f]})" if f else "")


def _novo_fixo(d, a, hoje):
    tipo = a.get("tipo")
    if tipo not in ("despesa", "receita"):
        raise ErroFerramenta("tipo: despesa (gasto) ou receita (recebimento).")
    desc = _texto(a.get("descricao"))
    if not desc:
        raise ErroFerramenta("Falta a descrição.")
    valor = _valor(a.get("valor"))
    data = _data(a.get("data"), hoje, padrao=False)
    cat = _categoria(d, a.get("categoria"), tipo)
    conta = _conta(d, a.get("conta"))
    cartao = tipo == "despesa" and a.get("cartao") is True
    if cartao and not (calc.mapa_contas(d).get(conta) or {}).get("cartao"):
        raise ErroFerramenta("Essa conta não tem cartão de crédito." if conta else "Diga a conta do cartão de crédito.")
    repete, cada = a.get("repete") or "mensal", a.get("cada")
    if repete not in ("mensal", "anual", "meses"):
        raise ErroFerramenta("repete: mensal, anual ou meses (de tantos em tantos meses, com o cada).")
    if repete == "mensal" and cada not in (None, "", 1):  # 1.192.0: o cada sem o meses: o fixo ficava de todo mês, calado
        repete = "meses"
    if repete == "anual" and cada not in (None, "", 1, 12):
        raise ErroFerramenta("repete anual é todo ano, sem o cada: a cada 2 anos é repete meses com cada 24.")
    try:
        freq = calc.repeticao(repete, cada)
    except ValueError:
        raise ErroFerramenta("cada: de 2 a 120 meses (24 = a cada 2 anos).") from None
    r = {"id": "r-" + integracao.uid(), "tipo": tipo, "descricao": desc, "valor": valor, "categoria": cat, "conta": conta, "cartao": cartao,
         "obs": "", "dia": data.day, "inicio": data.isoformat()[:7], "fim": None, **freq}
    if a.get("fim_de_semana") is not None and _fds(a["fim_de_semana"]):
        r["fds"] = _fds(a["fim_de_semana"])
    if tipo == "despesa" and cat == "c-investimentos":
        r.update(aporte=True, cartao=False)
    _abate(d, a, r, {})
    d["recorrencias"].append(r)
    return (f"Fixo cadastrado: {desc} · {_brl(valor)} · {_quando_fixo(r)}, a partir de {_dm(data.isoformat())}"
            + (f" · {_nome_cat(d, cat)}" if cat else "") + f". O deste mês: id v:{r['id']}:{data.isoformat()[:7]}.")


# ---------------------------------------------------------------- fixos, benefícios, categorias e bancos (1.88.0)

def _fixo(d, v):
    v = str(v or "").strip()
    rid = v.split(":")[1] if v.startswith("v:") and v.count(":") == 2 else v
    r = next((x for x in d.get("recorrencias", []) if x.get("id") == rid), None)
    if not r:
        n = _norm(v)
        achados = [x for x in d.get("recorrencias", []) if n and _norm(x.get("descricao")) == n]
        r = achados[0] if len(achados) == 1 else None
    if not r:
        fixos = ", ".join(f"{x.get('descricao')} ({x.get('id')})" for x in d.get("recorrencias", [])) or "nenhum"
        raise ErroFerramenta(f"Fixo não encontrado: {v}. Os fixos: {fixos}.")
    return r


def _ym_de(v, hoje):
    s = str(v or "").strip()
    if not s:
        return hoje.isoformat()[:7]
    if not re.fullmatch(r"\d{4}-\d{2}", s[:7]) or not 1 <= int(s[5:7]) <= 12:
        raise ErroFerramenta(f"a_partir inválido: {v}. Use AAAA-MM.")
    return s[:7]


def _editar_fixo(d, a, hoje):
    r = _fixo(d, a.get("id"))
    antes = dict(r)
    mud = []
    if a.get("descricao") not in (None, ""):
        r["descricao"] = _texto(a["descricao"], 60)
        mud.append("descrição")
    if a.get("valor") is not None:
        c = horas.config(d)
        if c["ligado"] and c["fixo"] == r.get("id"):
            raise ErroFerramenta("O valor desse fixo vem das horas: mude o valor da hora ou a estimativa do mês em gerencia_salario_por_hora.")
        r["valor"] = _valor(a["valor"])
        mud.append("valor")
    if a.get("dia") is not None:
        dia = int(calc.num(a["dia"], 0))
        if not 1 <= dia <= 31:
            raise ErroFerramenta("dia: de 1 a 31.")
        r["dia"] = dia
        mud.append("dia")
    if a.get("fim_de_semana") is not None:
        f = _fds(a["fim_de_semana"])
        if f:
            r["fds"] = f
        else:
            r.pop("fds", None)
        mud.append("fim de semana")
    if a.get("categoria") is not None:
        r["categoria"] = _categoria(d, a["categoria"], r.get("tipo", "despesa"))
        mud.append("categoria")
    if a.get("conta") is not None:
        r["conta"] = _conta(d, a["conta"])
        if not r["conta"]:
            r["cartao"] = False
        mud.append("conta")
    if isinstance(a.get("cartao"), bool):
        if a["cartao"] and not (calc.mapa_contas(d).get(r.get("conta")) or {}).get("cartao"):
            raise ErroFerramenta("A conta desse fixo não tem cartão de crédito.")
        r["cartao"] = a["cartao"] and r.get("tipo") == "despesa"
        mud.append("cartão")
    if "abate_no_imposto" in a or "gasto_de" in a:
        _abate(d, a, r, {})
        mud.append("abate no imposto")
    if not mud:
        raise ErroFerramenta("Diga o que muda: descricao, valor, dia, fim_de_semana, categoria, conta, cartao, abate_no_imposto ou gasto_de.")
    if (antes.get("dia"), calc.fds_de(antes)) != (r.get("dia"), calc.fds_de(r)):
        calc.realinhar(d, antes, r, hoje.isoformat()[:7])  # 1.152.0: os meses já lançados e não pagos vão para o dia novo
    quando = "todo ano" if calc.meses_fixo(r) == 12 else calc.quando_fixo(r)
    if calc.fds_de(r):
        quando += f" ({calc.FDS_TXT[calc.fds_de(r)]})"
    return (f"Fixo mudado ({', '.join(mud)}): {r.get('descricao')} · {_brl(calc.num(r.get('valor')))} · {quando}"
            + (f" · {_nome_cat(d, r.get('categoria'))}" if r.get("categoria") else "") + ". Os meses já lançados ficam como foram.")


def _encerrar_fixo(d, a, hoje):
    r = _fixo(d, a.get("id"))
    rid = r["id"]
    if a.get("apagar_tudo") is True:
        n = len([x for x in d["lancamentos"] if x.get("recorrencia") == rid and not x.get("pulado")])
        d["recorrencias"] = [x for x in d["recorrencias"] if x.get("id") != rid]
        d["lancamentos"] = [x for x in d["lancamentos"] if x.get("recorrencia") != rid]
        for x in d["recorrencias"] + d["lancamentos"]:  # as despesas descontadas deste recebimento ficam por conta própria
            if x.get("vinculo") == rid:
                x.pop("vinculo", None)
        return f"Fixo apagado: {r.get('descricao')}" + (f", com os {n} meses que ele já tinha lançado." if n else ".")
    ym = _ym_de(a.get("a_partir"), hoje)
    if ym <= (r.get("inicio") or ""):
        d["recorrencias"] = [x for x in d["recorrencias"] if x.get("id") != rid]
    else:
        y, m = int(ym[:4]), int(ym[5:7]) - 1
        r["fim"] = f"{y - (m == 0):04d}-{(m - 1) % 12 + 1 if m else 12:02d}"
    d["lancamentos"] = [x for x in d["lancamentos"] if not (x.get("recorrencia") == rid and (x.get("competencia") or "") >= ym and not x.get("pago"))]
    return f"Fixo encerrado: {r.get('descricao')} não aparece mais a partir de {ym[5:]}/{ym[:4]}. O que já foi lançado antes continua."


def _ym_mes(v, hoje):
    s = str(v or "").strip()
    if not s:
        return hoje.isoformat()[:7]
    if not re.fullmatch(r"\d{4}-\d{2}", s[:7]) or not 1 <= int(s[5:7]) <= 12:
        raise ErroFerramenta(f"mes inválido: {v}. Use AAAA-MM.")
    return s[:7]


def _sem_horas(d):
    c = horas.config(d)
    if not c["ligado"]:
        raise ErroFerramenta("O Salário por hora está desligado: ligue em Mais › Configurações › Integrações (ou com gerencia_salario_por_hora).")
    if not horas._fixo(d, c):
        raise ErroFerramenta("Falta escolher o fixo do salário (gerencia_salario_por_hora com fixo).")
    if c["valor"] <= 0:
        raise ErroFerramenta("Falta o valor da hora (gerencia_salario_por_hora com valor_hora).")
    return c


def _dia_h(iso):
    dt = date.fromisoformat(iso)
    return f"{DIAS_SEMANA_CURTO[dt.weekday()]}, {_dm(iso)[:5]}"


DIAS_SEMANA_CURTO = ["seg", "ter", "qua", "qui", "sex", "sáb", "dom"]


def _horas(d, a, hoje):
    """1.150.0: o Ver horas da tela, em texto."""
    c = horas.config(d)
    if not c["ligado"]:
        return "O Salário por hora está desligado (Mais › Configurações › Integrações). Com ele, um fixo de recebimento vem das horas lançadas."
    ym, e, r = _ym_mes(a.get("mes"), hoje), horas.estado(d, hoje), horas._fixo(d, c)
    linhas = sorted((x for x in horas.lances(d) if str(x.get("data") or "")[:7] == ym), key=lambda x: x["data"])
    tot = horas.do_mes(d, ym)
    out = [f"Salário por hora: {_brl(c['valor'])} a hora, estimativa de {horas.fmt_h(c['estimativa'])} h por mês"
           + (f", no fixo {r.get('descricao')} ({r['id']})." if r else ". Falta escolher o fixo do salário.")]
    entra = horas._entra(d, r, calc._ym_mais(ym, 1)) if r else ""
    quando = f" (entra em {_dm(entra)})" if entra else ""
    if ym == e["mes"]:
        out.append(f"Horas de {horas.nome_mes(ym)}: {horas.fmt_h(e['horas'])} h em {e['uteis']} de {e['uteis_mes']} dias úteis"
                   + (f", {horas.fmt_h(e['media'])} h por dia útil." if e["media"] else "."))
        out.append(f"Previsão do mês: {horas.fmt_h(e['previsao'])} h ({'pela média' if e['fonte'] == 'media' else 'pela estimativa'}), "
                   f"{_brl(e['projetado'])} no salário de {horas.nome_mes(ym)}{quando}.")
    else:
        out.append(f"Horas de {horas.nome_mes(ym)} de {ym[:4]}: {horas.fmt_h(tot)} h, {_brl(calc._r2(tot * c['valor']))} no salário{quando}.")
    if linhas:
        out.append("Lançadas:")
        out += [f"- {_dia_h(x['data'])}: {horas.fmt_lance(x['horas'])} h" + (f" · {x['obs']}" if x.get("obs") else "") + f" · id: {x['id']}" for x in linhas]
    else:
        out.append("Nenhuma hora lançada nesse mês.")
    # 1.192.0: o que a tela mostra nos Avisos do Agora e no Ver horas
    faltam = [x for x in horas.dias_sem_horas(d, hoje) if x[:7] == ym]
    if faltam:
        out.append(f"{_dias_sem_horas(len(faltam))}: {_lista_dias(faltam, 62)}.")
    livres = sorted(x for x in horas.folgas(d) if x[:7] == ym)
    if livres:
        out.append(f"Não trabalhei: {_lista_dias(livres, 62)}.")
    return "\n".join(out)


def _lancar_horas(d, a, hoje):
    c = _sem_horas(d)
    h = horas.horas_de(a.get("horas"))
    if h is None:
        raise ErroFerramenta(f"Horas inválidas: {a.get('horas')}. Como 8, 7,5 ou 7:30, até {horas.MAX_HORAS}.")
    dia = _data(a.get("data"), hoje)
    if dia > hoje:
        raise ErroFerramenta("Só dá para lançar horas até hoje.")
    o = {"id": integracao.uid(), "data": dia.isoformat(), "horas": h}
    obs = _texto(a.get("obs"), horas.MAX_OBS)
    if obs:
        o["obs"] = obs
    d.setdefault("horas", []).append(o)
    d["horas"] = horas.limpar_lances(d["horas"])
    horas.aplicar(d, hoje, integracao.uid)
    e = horas.estado(d, hoje)
    ym = o["data"][:7]
    tot = horas.do_mes(d, ym)
    fim = (f" Previsão de {horas.nome_mes(ym)}: {horas.fmt_h(e['previsao'])} h, {_brl(e['projetado'])} no salário."
           if ym == e["mes"] else f" Total de {horas.nome_mes(ym)}: {horas.fmt_h(tot)} h, {_brl(calc._r2(tot * c['valor']))}.")
    return f"Lançadas {horas.fmt_lance(h)} h em {_dia_h(o['data'])}." + fim + f" id: {o['id']}"


def _apagar_horas(d, a, hoje):
    ls = horas.lances(d)
    if a.get("id"):
        x = next((y for y in ls if y.get("id") == str(a["id"])), None)
        if not x:
            raise ErroFerramenta(f"Horas não encontradas: {a['id']}. Veja os ids em gerencia_horas.")
    elif a.get("data"):
        dia = _data(a["data"], hoje).isoformat()
        achados = [y for y in ls if y.get("data") == dia]
        if not achados:
            raise ErroFerramenta(f"Nenhuma hora lançada em {_dm(dia)}.")
        if len(achados) > 1:
            raise ErroFerramenta(f"{_dm(dia)} tem {len(achados)} linhas: diga o id (" + ", ".join(f"{horas.fmt_lance(y['horas'])} h: {y['id']}" for y in achados) + ").")
        x = achados[0]
    else:
        raise ErroFerramenta("Diga o id (de gerencia_horas) ou a data.")
    d["horas"] = [y for y in ls if y is not x]
    horas.aplicar(d, hoje, integracao.uid)
    return f"Apagadas {horas.fmt_lance(x['horas'])} h de {_dia_h(x['data'])}."


def _nao_trabalhei(d, a, hoje):
    """1.192.0: o Não trabalhei e o Desfazer dele. As folgas ficam nos ajustes das horas (horas.limpar_folgas)."""
    _sem_horas(d)
    v = a.get("datas") if isinstance(a.get("datas"), list) else [a.get("datas")]
    v = [x for x in v if x not in (None, "")]
    if not v:
        raise ErroFerramenta("Falta dizer os dias (datas).")
    dias = sorted({_data(x, hoje, "data", padrao=False) for x in v})
    livres = horas.folgas(d)
    if a.get("desfazer") is True:
        mud = [x.isoformat() for x in dias if x.isoformat() in livres]
        if not mud:
            raise ErroFerramenta("Nenhum desses dias está como Não trabalhei. Veja os dias em gerencia_horas.")
        d["ajustes"]["hora_folgas"] = horas.limpar_folgas(sorted(livres - set(mud)))
        return f"Desfeito o Não trabalhei: {_lista_dias(mud, 62)}."
    if dias[-1] > hoje:
        raise ErroFerramenta("Só dá para marcar até hoje.")
    com = {str(x.get("data") or "")[:10] for x in horas.lances(d)}
    fora = [f"{_dia_h(x.isoformat())} ({'com horas lançadas' if x.isoformat() in com else 'fim de semana ou feriado'})"
            for x in dias if x.isoformat() in com or not calc.dia_util(x)]
    mud = [x.isoformat() for x in dias if x.isoformat() not in com and calc.dia_util(x)]
    if not mud:
        raise ErroFerramenta(f"Nada para marcar: {', '.join(fora)}.")
    d["ajustes"]["hora_folgas"] = horas.limpar_folgas(sorted(livres | set(mud)))
    return f"Não trabalhei: {_lista_dias(mud, 62)}." + (f" Ficaram de fora: {', '.join(fora)}." if fora else "")


def _salario_por_hora(d, a, hoje):
    aj = d.setdefault("ajustes", {})
    mud = []
    if a.get("fixo") not in (None, ""):
        r = _fixo(d, a["fixo"])
        if r.get("tipo") != "receita":
            raise ErroFerramenta(f"{r.get('descricao')} é um gasto: escolha um fixo de recebimento.")
        aj["hora_fixo"] = r["id"]
        mud.append(f"fixo {r.get('descricao')}")
    if a.get("valor_hora") is not None:
        v = calc.num(a["valor_hora"], -1)
        if not 0 <= v <= horas.MAX_VALOR:
            raise ErroFerramenta("valor_hora inválido.")
        aj["hora_valor"] = calc._r2(v)
        mud.append(f"hora a {_brl(v)}")
    if a.get("estimativa_mes") is not None:
        v = calc.num(a["estimativa_mes"], -1)
        if not 0 <= v <= horas.MAX_MES:
            raise ErroFerramenta("estimativa_mes: de 0 a 744 horas.")
        aj["hora_mes"] = calc._r2(v)
        mud.append(f"estimativa de {horas.fmt_h(v)} h")
    if isinstance(a.get("ligado"), bool):
        aj["hora_on"] = a["ligado"]
        if a["ligado"] and not aj.get("hora_fixo"):
            r = next((x for x in d.get("recorrencias", []) if x.get("tipo") == "receita"), None)
            if r:
                aj["hora_fixo"] = r["id"]
        mud.append("ligado" if a["ligado"] else "desligado")
    if not mud:
        raise ErroFerramenta("Diga o que muda: ligado, fixo, valor_hora ou estimativa_mes.")
    horas.aplicar(d, hoje, integracao.uid)
    e = horas.estado(d, hoje)
    fim = (f" Previsão de {horas.nome_mes(e['mes'])}: {horas.fmt_h(e['previsao'])} h, {_brl(e['projetado'])} no salário."
           if e["pronto"] else (" Falta o fixo ou o valor da hora." if e["ligado"] else ""))
    return f"Salário por hora: {', '.join(mud)}." + fim


def _mes_fecha(d, a, hoje):
    aj = d.setdefault("ajustes", {})
    modo = str(a.get("modo") or "")
    if modo not in calc.FECHA_MODOS:
        raise ErroFerramenta("modo: ultimo, dia ou salario.")
    if modo == "dia":
        dia = int(calc.num(a.get("dia"), calc.FECHA_DIA_PADRAO))
        if not 1 <= dia <= 28:
            raise ErroFerramenta("dia: de 1 a 28.")
        aj["mes_dia"] = dia
    if modo == "salario":
        v = a.get("recebimento") or aj.get("mes_fixo") or aj.get("hora_fixo")
        if not v:
            raise ErroFerramenta("Diga o fixo de recebimento (recebimento).")
        r = _fixo(d, v)
        if r.get("tipo") != "receita":
            raise ErroFerramenta(f"{r.get('descricao')} é um gasto: escolha um fixo de recebimento.")
        aj["mes_fixo"] = r["id"]
    aj["mes_fecha"] = modo
    p = calc.previsao_mes(d, hoje)
    como = {"ultimo": "no último dia", "dia": f"no dia {aj.get('mes_dia')}", "salario": "no dia em que o salário entra"}[modo]
    return (f"O mês do caixa fecha {como}. O mês de agora ({MESES_NOME[int(p['mes'][5:7]) - 1]}) vai de {_dm(p['inicio'])} "
            f"a {_dm(p['fim'])}.")


def _guardar_ano(d, a, hoje):
    """1.207.0: o Ajustar das Contas do ano (o abrirContasAno da tela)."""
    aj = d.setdefault("ajustes", {})
    if a.get("investimento") is None and a.get("entradas") is None:
        raise ErroFerramenta("Diga o investimento, as entradas ou os dois.")
    if a.get("investimento") is not None:
        inv = None if _norm(a["investimento"]) in ("nenhum", "") else _inv(d, a["investimento"], "investimento")
        if inv and inv.get("titular") == "terceiros":
            raise ErroFerramenta(f"{inv.get('nome')} é de outra pessoa: escolha um investimento da casa.")
        aj["ano_inv"] = inv["id"] if inv else ""
    if a.get("entradas") is not None:
        podem = {x["fixo"]: x for x in contasano.entradas(d, hoje)}
        ids = [_fixo(d, v)["id"] for v in a["entradas"]]
        ruim = next((i for i in ids if i not in podem), None)
        if ruim:
            raise ErroFerramenta(f"{_fixo(d, ruim).get('descricao')} não é um recebimento de uma vez por ano.")
        aj["ano_conta"] = list(dict.fromkeys(ids))
    r = contasano.resumo(d, hoje)
    if not r:
        return "Guardado. Falta cadastrar as contas do ano, como o IPVA e o IPTU: fixos com o Repetir em Todo ano."
    return f"Guardado. Para as contas do ano, {_brl(r['mes'])} por mês." + (f" Em {r['inv'].get('nome')} já há {_brl(r['guardado'])}." if r["inv"] else "")


def _ben_sozinho(d, a, hoje):
    """1.164.0: a chave, o A cada e o Horário do Procurar sozinho dos benefícios (o opcoesBen da tela)."""
    aj = d.setdefault("ajustes", {})
    mud = []
    if a.get("a_cada") is not None:
        try:
            aj["ben_dias"] = calc.numero_outro("dias", a["a_cada"])
        except ValueError:
            raise ErroFerramenta("a_cada: de 1 a 365 dias.") from None
        mud.append(f"a cada {aj['ben_dias']} dias")
    if a.get("horario") is not None:
        h = str(a["horario"]).strip()
        if not re.fullmatch(r"([01]\d|2[0-3]):(00|30)", h):
            raise ErroFerramenta("horario: HH:MM, de meia em meia hora (10:00, 10:30).")
        aj["ben_hora"] = h
        mud.append(f"às {h}")
    if isinstance(a.get("ligado"), bool):
        aj["ben_auto"] = a["ligado"]
        mud.append("ligado" if a["ligado"] else "desligado")
    como = (f"ligado, a cada {aj.get('ben_dias') or 30} dias, às {aj.get('ben_hora') or '10:00'}" if aj.get("ben_auto") is True
            else "desligado")
    ia = "" if aj.get("ia") is not False else " A IA está desligada: ligue o Usar IA em Configurações › Integrações."
    if not mud:
        return f"O Procurar sozinho dos benefícios está {como}." + ia
    return f"Procurar sozinho dos benefícios: {', '.join(mud)}. Agora está {como}." + ia


def _avisos_vence(d, a, hoje=None):
    """1.201.0: a chave, o Horário e o Quantos dias antes dos avisos do que vence (as mesmas da tela)."""
    aj, so = d.setdefault("ajustes", {}), a.get("assunto")
    if so not in (None, "", *vencimentos.ASSUNTOS):
        raise ErroFerramenta("assunto: contas ou investimentos.")
    nome = {"contas": "Contas que vencem", "investimentos": "Investimentos que vencem"}
    if _muda_avisos(a):
        if not so:
            raise ErroFerramenta("Diga o assunto: contas ou investimentos.")
        if so != "contas" and (a.get("horario") is not None or a.get("dias_antes") is not None):
            raise ErroFerramenta("O horário e os dias antes valem só para as contas. O investimento avisa 7 dias antes e no dia, às 9h.")
        if a.get("horario") is not None and not vencimentos.HORA_RE.fullmatch(str(a["horario"]).strip()):
            raise ErroFerramenta("horario: HH:MM (09:00).")
        n = a.get("dias_antes")
        if n is not None and (not isinstance(n, int) or isinstance(n, bool) or not 0 <= n <= vencimentos.DIAS_ATE):
            raise ErroFerramenta(f"dias_antes: de 0 a {vencimentos.DIAS_ATE}.")
        if a.get("horario") is not None:
            aj["conta_aviso_hora"] = str(a["horario"]).strip()
        if n is not None:
            aj["conta_aviso_dias"] = n
        if isinstance(a.get("ligado"), bool):
            aj[vencimentos.ASSUNTOS[so]["on"]] = a["ligado"]
    return "\n".join(f"{nome[k]}: {vencimentos.como_esta(aj, k)}." for k in ([so] if so else nome))


def _muda_avisos(a):
    return isinstance(a.get("ligado"), bool) or a.get("horario") is not None or a.get("dias_antes") is not None


def _beneficio(d, v):
    v = str(v or "").strip()
    bs = [b for b in d.get("beneficios", []) if isinstance(b, dict)]
    b = next((x for x in bs if x.get("id") == v), None)
    if not b:
        n = _norm(v)
        achados = [x for x in bs if n and (_norm(x.get("nome")) == n or _norm(f"{x.get('nome')} {x.get('pessoa') or ''}") == n)] or \
                  [x for x in bs if n and n in _norm(f"{x.get('nome')} {x.get('pessoa') or ''}")]
        b = achados[0] if len(achados) == 1 else None
    if not b:
        nomes = ", ".join(f"{x.get('nome')}{' · ' + x['pessoa'] if x.get('pessoa') else ''} ({x.get('id')})" for x in bs) or "nenhum cadastrado"
        raise ErroFerramenta(f"Benefício não encontrado: {v}. Os de Mais › Benefícios: {nomes}.")
    return b


def _usar_beneficio(d, a, hoje):
    b = _beneficio(d, a.get("beneficio"))
    data = _data(a.get("data"), hoje)
    if b.get("tipo") == "vantagem":
        raise ErroFerramenta(f"{b.get('nome')} é uma vantagem: não tem o que descontar.")
    milhas = b.get("tipo") == "milhas"
    if b.get("tipo") == "contagem" and a.get("quantidade") is None:
        qtd = 1.0
    elif a.get("quantidade") is None:
        raise ErroFerramenta("Diga a quantidade: " + ("as milhas resgatadas." if milhas else "o valor usado."))
    else:
        qtd = _valor(a.get("quantidade"), "quantidade")
    if milhas:
        qtd = float(round(qtd))
    b["usos"] = (b.get("usos") or []) + [{"id": "u-" + integracao.uid(), "data": data.isoformat(), "qtd": qtd}]
    b["usos"] = b["usos"][-200:]
    if milhas:
        m = calc.milhas_de(b, hoje)
        return f"Resgate anotado em {b.get('nome')}{' · ' + b['pessoa'] if b.get('pessoa') else ''}: {calc.fmt_num(qtd, 0)} milhas. Ficam {calc.fmt_num(m['saldo'], 0)}."
    cb = calc.ciclo_beneficio(b, hoje)
    resto = _brl(cb["restante"] or 0) if b.get("tipo") == "saldo" else calc.fmt_num(cb["restante"] or 0, 0)
    return f"Uso anotado em {b.get('nome')} ({_dm(data.isoformat())}). Restam {resto} neste período."


# 1.103.0 (o dono, com a foto de um crédito e «adiciona esse saldo… na parte de benefícios pendentes para usar», que a IA não
# sabia fazer): cadastrar, mudar e apagar um benefício, com as regras do salvarBeneficio da tela
MAX_BENEFICIOS = 200


def _origem_beneficio(d, v):
    """«fixo:<id>» ou «conta:<id>» pelo nome de um fixo ou de um banco cadastrado; vazio fica sem origem."""
    v = _texto(v, 80)
    if not v:
        return ""
    if re.fullmatch(r"(fixo|conta):[A-Za-z0-9_-]+", v):
        return v
    n = _norm(v)
    fixos = [r for r in d.get("recorrencias", []) if isinstance(r, dict) and _norm(r.get("descricao")) == n]
    if len(fixos) == 1:
        return "fixo:" + fixos[0]["id"]
    b = _banco_por_nome(d, v)
    contas = [c for c in (b.get("contas") or []) if isinstance(c, dict) and c.get("id")] if b else []
    if contas:
        return "conta:" + contas[0]["id"]
    return ""


def _campos_beneficio(b, a, hoje, d=None):
    conta = b["tipo"] != "vantagem"
    if "cartoes" in a:
        o = str(b.get("origem") or "")
        if a.get("cartoes") and not o.startswith("conta:"):
            raise ErroFerramenta("Os cartões são só de um benefício que vem de um banco (origem).")
        q = _cartoes(a, calc.mapa_contas(d or {}).get(o[6:])) if o.startswith("conta:") else []
        if q:
            b["cartoes"] = q
        else:
            b.pop("cartoes", None)
    if "total" in a and conta:
        b["total"] = _valor(a.get("total"), "total")
    if conta and not (b.get("total") or 0) > 0:
        raise ErroFerramenta("Falta o total: " + ("o valor do saldo." if b["tipo"] == "saldo" else "quantos usos."))
    if not conta:
        b.pop("total", None)
    if b["tipo"] == "saldo":
        if "moeda" in a and a.get("moeda") not in ("BRL", "USD"):
            raise ErroFerramenta("moeda: BRL ou USD.")
        b["moeda"] = a.get("moeda") or b.get("moeda") or "BRL"
    else:
        b.pop("moeda", None)
    if "renova" in a and a.get("renova") not in ("mes", "ano", "dias", "meses", "nunca"):
        raise ErroFerramenta("renova: mes, ano, dias ou meses (com o cada) ou nunca.")
    renova = (a.get("renova") or b.get("renova") or "nunca") if conta else "nunca"
    if a.get("cada") is not None and renova not in calc.OUTRO_ATE:
        raise ErroFerramenta("cada: só com renova dias ou meses.")
    try:
        nova = calc.renovacao(renova, a["cada"] if a.get("cada") is not None else b.get("cada") if renova == b.get("renova") else None)
    except ValueError as e:
        raise ErroFerramenta(f"cada: {str(e)[0].lower()}{str(e)[1:]}") from None
    b.pop("cada", None)
    b.update(nova)
    if "validade" in a:
        if _texto(a.get("validade")):
            b["validade"] = _data(a.get("validade"), hoje, "validade", padrao=False).isoformat()
        else:
            b.pop("validade", None)
    if "observacao" in a:
        if _texto(a.get("observacao"), 80):
            b["obs"] = _texto(a.get("observacao"), 80)
        else:
            b.pop("obs", None)
    if "descricao" in a:
        if _texto(a.get("descricao"), 200):
            b["descricao"] = _texto(a.get("descricao"), 200)
        else:
            b.pop("descricao", None)
    if "site" in a:
        site = str(a.get("site") or "").strip()
        if not site:
            b.pop("url", None)
        elif beneficios.SITE_RE.fullmatch(site) and len(site) <= 300:
            b["url"] = site
        else:
            raise ErroFerramenta("site: o endereço do site, começando com https://")


def _texto_beneficio(b):
    if b["tipo"] == "vantagem":
        quanto = "vantagem"
    elif b["tipo"] == "saldo":
        quanto = ("US$ " + calc.fmt_num(b["total"], 2)) if b.get("moeda") == "USD" else _brl(b["total"])
    else:
        quanto = calc.fmt_num(b["total"], 0) + (" uso" if b["total"] == 1 else " usos")
    renova = f", renova {calc.renova_txt(b)}" if calc.renova_txt(b) else ""
    cart = calc.nome_cartoes(b.get("cartoes"))
    return (f"{b['nome']}: {quanto}{renova}{', no ' + cart if cart else ''}{', vale até ' + _dm(b['validade']) if b.get('validade') else ''}"
            + (f". O que é: {b['descricao'].rstrip('.')}" if b.get("descricao") else ""))


def _novo_beneficio(d, a, hoje):
    nome = _texto(a.get("nome"), 60)
    if not nome:
        raise ErroFerramenta("Falta o nome do benefício.")
    if a.get("tipo") not in ("saldo", "contagem", "vantagem"):
        raise ErroFerramenta("tipo: saldo (um valor para gastar), contagem (uma quantidade de usos) ou vantagem.")
    if not _texto(a.get("descricao"), 200):
        raise ErroFerramenta("Falta a descricao: o que é, para que serve e como usar, pelo que a pessoa mandou e pelo que você sabe.")
    bs = d.setdefault("beneficios", [])
    if len(bs) >= MAX_BENEFICIOS:
        raise ErroFerramenta(f"Já há {MAX_BENEFICIOS} benefícios cadastrados.")
    if any(isinstance(x, dict) and x.get("tipo") != "milhas" and _norm(x.get("nome")) == _norm(nome) for x in bs):
        raise ErroFerramenta(f"Já há um benefício «{nome}». Para mudar, use gerencia_editar_beneficio.")
    b = {"id": "bn-" + integracao.uid(), "nome": nome, "origem": _origem_beneficio(d, a.get("origem")), "tipo": a["tipo"],
         "renova": "nunca", "desde": hoje.isoformat(), "usos": []}
    _campos_beneficio(b, a, hoje, d)
    bs.append(b)
    return f"Benefício cadastrado em Mais › Benefícios: {_texto_beneficio(b)}."


def _editar_beneficio(d, a, hoje):
    b = _beneficio(d, a.get("beneficio"))
    if a.get("apagar") is True:
        d["beneficios"] = [x for x in d.get("beneficios", []) if x is not b]
        return f"Benefício apagado: {b.get('nome')}."
    if b.get("tipo") == "milhas":
        raise ErroFerramenta(f"{b.get('nome')} é um programa de milhas: o saldo muda pelo gerencia_atualizar_milhas.")
    if not any(k in a for k in ("nome", "total", "moeda", "renova", "cada", "validade", "observacao", "descricao", "site", "cartoes")):
        raise ErroFerramenta("Nada a mudar: mande nome, total, moeda, renova, validade, observacao, descricao, site ou cartoes (ou apagar true).")
    if "nome" in a:
        nome = _texto(a.get("nome"), 60)
        if not nome:
            raise ErroFerramenta("O nome não pode ficar vazio.")
        b["nome"] = nome
    b.setdefault("tipo", "contagem")
    _campos_beneficio(b, a, hoje, d)
    return f"Benefício mudado: {_texto_beneficio(b)}."


def texto_arquivo_lido(o_que, r):
    """O que a IA daqui leu do arquivo, em texto, para a IA do CorrerIA propor a mudança (nada foi gravado)."""
    if o_que == "beneficios":
        out = []
        for b in (r.get("beneficios") or [])[:12]:
            if b.get("tipo") == "vantagem":
                quanto = "vantagem"
            elif b.get("tipo") == "saldo":
                quanto = ("US$ " + calc.fmt_num(b.get("total") or 0, 2)) if b.get("moeda") == "USD" else _brl(b.get("total") or 0)
            else:
                quanto = calc.fmt_num(b.get("total") or 0, 0) + " (contagem)"
            renova = f", renova {calc.renova_txt(b)}" if calc.renova_txt(b) else ""
            out.append(f"- {b.get('nome')}: {quanto}{renova} [tipo {b.get('tipo')}]" + (f"; o que é: {b['descricao']}" if b.get("descricao") else "")
                       + (f"; site: {b['url']}" if b.get("url") else "")
                       # 1.141.0: de onde vem (a conta ou o fixo), com o código para a origem do gerencia_novo_beneficio
                       + (f"; origem: {b['origem']} ({b.get('de') or ''})" if b.get("origem") else ""))
        if not out:
            return "A IA não achou benefícios no arquivo."
        return ("Benefícios lidos do arquivo (nada foi cadastrado; para cadastrar, gerencia_novo_beneficio, um para cada, com o que é "
                "em descricao e, quando houver, a origem):\n" + "\n".join(out))
    lanc, invs = r.get("lancamentos") or [], r.get("investimentos") or []
    out = [f"- {x.get('descricao') or 'Sem descrição'}: {_brl(float(x.get('valor') or 0))} ({'recebimento' if x.get('tipo') == 'receita' else 'gasto'}"
           + (f", {_dm(x['data'])}" if x.get("data") else "") + (f", parcela {x['parcela_atual']}/{x['parcelas_total']}" if x.get("parcelas_total") else "") + ")"
           for x in lanc[:20]]
    out += [f"- investimento {x.get('nome') or ''}: {_brl(float(x.get('valor') or x.get('aporte') or 0))}" for x in invs[:5]]
    if len(lanc) > 20:
        out.append(f"- e mais {len(lanc) - 20}")
    if not out:
        return ("Não há gastos, recebimentos nem investimentos no arquivo. Se for um saldo, um crédito, um vale ou um benefício, leia de novo "
                "com o_que beneficios ou cadastre com gerencia_novo_beneficio pelo que a pessoa disse.")
    return "Lido do arquivo (nada foi lançado; para lançar, gerencia_lancar):\n" + "\n".join(out)


MAX_METAS = 100
SEM_COMO = {"origem": "a conta ou o fixo de onde vem saiu", "cartao": "a conta não tem esse cartão", "faturas": "ainda sem gastos nos últimos 3 meses"}


def _metas(d, hoje):
    """1.117.0: as oportunidades de Mais › Benefícios (as cadastradas, o próximo nível das contas e o das milhas) com o
    andamento de cada uma: o calc.progresso_meta, o mesmo da tela. {metas: [{id, ganha, tipo, pede, tem, falta, pct, ja,
    periodo?, plano?, programa?, sem_como_saber?}]}; o gasto e o plano por ano (ou a cada 3 meses) viram por mês, como na tela."""
    ms = [m for m in d.get("metas", []) if isinstance(m, dict)] + calc.metas_conta(d) + calc.metas_milhas(d, hoje)
    mil = {b.get("id"): b for b in d.get("beneficios", []) if isinstance(b, dict) and b.get("id")}
    out = []
    for m in ms[:60]:
        pr = calc.progresso_meta(m, d, hoje)
        it = {"id": m.get("id"), "ganha": str(m.get("ganha") or ""), "tipo": m.get("tipo"), "pede": pr["pede"], "tem": pr["tem"], "falta": pr["falta"],
              "pct": pr["pct"], "ja": pr["ja"]}
        if m.get("tipo") == "milhas":
            it["programa"] = str(mil.get(m.get("milhas"), {}).get("nome") or "")
        elif m.get("tipo") in ("gasto", "plano"):
            it["por"] = "mês"
        if m.get("plano"):
            it["plano"] = m["plano"]
        if pr["sem"]:
            it["sem_como_saber"] = SEM_COMO.get(pr["sem"], pr["sem"])
        out.append(it)
    return _json({"metas": out})


_COR = re.compile(r"^#[0-9a-fA-F]{6}$")


def _gastos_mes(d, a, hoje):
    """1.118.0: os gastos de um mês por categoria, como o gráfico Por categoria do Caixa (o caixaCategorias do app.js): as
    ocorrências da competência (o calc.gastos_comp, igual ao lancamentosCompetencia: a compra no cartão pela data dela,
    os fixos que faltam lançar e os descontos dos recebimentos), só as despesas e sem os ajustes de saldo. A categoria que
    não existe mais conta como Sem categoria. {mes, total, categorias: [{nome, cor, valor, limite?}]}: da maior para a menor, até 12
    (o total é o do mês todo); cor é a da categoria (#RRGGBB, o corOk), ou "" sem categoria. 1.201.0: o Limite por mês de cada
    uma e, com O mês fecha noutro dia, o mês do caixa, como na tela (era o do calendário)."""
    ym = str(a.get("mes") or "").strip() or calc.comp_ym(d, hoje)
    if not re.match(r"^\d{4}-(0[1-9]|1[0-2])$", ym):
        raise ErroFerramenta("mes: um mês, AAAA-MM.")
    cats = {c.get("id"): c for c in d.get("categorias", []) if isinstance(c, dict) and c.get("id")}
    soma = {}
    for k, v in calc.gastos_comp(d, ym).items():
        k = k if k in cats else ""
        soma[k] = soma.get(k, 0.0) + v
    out = []
    for k, v in sorted(soma.items(), key=lambda kv: -kv[1])[:12]:
        c = cats.get(k) or {}
        cor = str(c.get("cor") or "")
        out.append({"nome": str(c.get("nome") or "").strip() or "Sem categoria", "cor": cor if _COR.match(cor) else "", "valor": round(v, 2),
                    **({"limite": calc.limite_cat(c)} if calc.limite_cat(c) else {})})
    return _json({"mes": ym, "total": round(sum(soma.values()), 2), "categorias": out})


def _e_assinatura(d, r):
    """O fixo é uma assinatura? A da categoria Assinaturas (c-assinaturas, a que o app usa ao cadastrar uma promoção como
    fixo) ou o nome que o app reconhece: o catálogo das dicas (assinaturas.CATALOGO) e o das promoções (promocoes.CATALOGO,
    o promocoes.de_quem_paga)."""
    cat = next((c for c in d.get("categorias", []) if isinstance(c, dict) and c.get("id") == r.get("categoria")), None)
    if r.get("categoria") == "c-assinaturas" or (cat and _norm(cat.get("nome")) == "assinaturas"):
        return True
    if assinaturas.identificar(r.get("descricao")):
        return True
    n = assinaturas.normal(r.get("descricao"))
    return bool(n) and any(re.search(c["padrao"], n) for c in promocoes.CATALOGO)


def assinaturas_de_agora(d, hoje):
    """Os fixos de despesa que são assinaturas e valem agora (começou e não acabou, como o promocoes.de_quem_paga; sem os aportes)."""
    ym = hoje.isoformat()[:7]
    return [r for r in d.get("recorrencias", []) if isinstance(r, dict) and r.get("tipo") != "receita" and not r.get("aporte")
            and calc.ativa_em(dict(r, freq="mensal"), ym) and _e_assinatura(d, r)]


_VALOR_NO_NOME = re.compile(r"(?:R\$|US\$|€)\s*\d[\d.,]*|\b\d[\d.]*,\d{2}\b")


def nomes_assinaturas(d, hoje):
    """1.203.0: só os nomes das assinaturas de agora, para o OdisseIA saber quais streamings a casa paga (/api/integracao/assinaturas).
    Nunca o valor (nem o que a pessoa escreveu no nome), a data, a conta, o cartão ou quem paga."""
    nomes = {}
    for r in assinaturas_de_agora(d, hoje):
        n = re.sub(r"\s+", " ", _VALOR_NO_NOME.sub(" ", str(r.get("descricao") or ""))).strip(" -·,;:()")[:80]
        if n:
            nomes.setdefault(_norm(n), n)
    return [nomes[k] for k in sorted(nomes)]


def texto_assinaturas(d, hoje, planos=None):
    """1.118.0: as assinaturas nos fixos de despesa que valem agora (começou e não acabou, como o promocoes.de_quem_paga;
    sem os aportes), em JSON: {total_mes, assinaturas: [{nome, valor_mes, dia?, plano?}]}, da mais cara para a mais barata.
    valor_mes: o calc.mensal_recorrencia (a anual dividida por 12); dia: o da cobrança, só nas de todo mês; plano: o que as dicas
    acharam na página oficial (planos: {id do fixo: plano}, do dicas_estado do server.py)."""
    planos = planos or {}
    out = []
    for r in assinaturas_de_agora(d, hoje):
        it = {"nome": str(r.get("descricao") or "").strip() or "Assinatura", "valor_mes": round(calc.mensal_recorrencia(r), 2)}
        dia = int(calc.num(r.get("dia")))
        if calc.meses_fixo(r) == 1 and 1 <= dia <= 31:
            it["dia"] = dia
        if planos.get(r.get("id")):
            it["plano"] = str(planos[r["id"]])
        out.append(it)
    out.sort(key=lambda x: (-x["valor_mes"], _norm(x["nome"])))
    return _json({"total_mes": round(sum(x["valor_mes"] for x in out), 2), "assinaturas": out})


def _meta(d, v):
    v = str(v or "").strip()
    ms = [m for m in d.get("metas", []) if isinstance(m, dict)]
    m = next((x for x in ms if x.get("id") == v), None)
    if not m:
        achadas = [x for x in ms if _norm(v) and _norm(x.get("ganha")) == _norm(v)] or [x for x in ms if _norm(v) and _norm(v) in _norm(x.get("ganha"))]
        m = achadas[0] if len(achadas) == 1 else None
    if not m:
        nomes = ", ".join(f"{x.get('ganha')} ({x.get('id')})" for x in ms) or "nenhuma cadastrada"
        raise ErroFerramenta(f"Oportunidade não encontrada: {v}. As de Mais › Benefícios: {nomes}.")
    return m


def _cartoes(a, conta):
    """1.135.0: os cartões de uma oportunidade (o débito e o crédito da conta); 1.137.0: vazio ou sem mandar, nenhum (no gasto,
    todo gasto da conta), como a tela de início."""
    tem = calc.cartoes_da_conta(conta)
    q = a.get("cartoes")
    if q is None:
        return []
    if not isinstance(q, list) or any(x not in calc.CARTOES_META for x in q):
        raise ErroFerramenta("cartoes: uma lista com debito, credito, os dois ou vazia (nenhum).")
    fora = [x for x in q if x not in tem]
    if fora:
        raise ErroFerramenta(f"Essa conta não tem {'cartão de crédito' if 'credito' in fora else 'débito'}.")
    return [x for x in calc.CARTOES_META if x in q]


def _periodo(a, m):
    """O período de um gasto ou de um plano, conferido: por mês, por ano ou (1.192.0, o Outro) de tantos meses, com o cada."""
    p = a.get("periodo") or m.get("periodo") or "mes"
    if p not in ("mes", "ano", "meses"):
        raise ErroFerramenta("periodo: mes, ano ou meses (com o cada).")
    if a.get("cada") is not None and p != "meses":
        raise ErroFerramenta("cada: só com periodo meses.")
    try:
        novo = calc.periodo_meta(p, a["cada"] if a.get("cada") is not None else m.get("cada"))
    except ValueError:
        raise ErroFerramenta("cada: de 2 a 120 meses.") from None
    m.pop("cada", None)
    m.update(novo)


def _texto_meta(m):
    cart = calc.nome_cartoes(m.get("cartoes")) if m["tipo"] == "investido" else ""
    quanto = _brl(m["valor"]) + {"investido": " investidos" + (f" ({cart})" if cart else ""), "gasto": " gastos " + calc.no_cartoes(m.get("cartoes")), "plano": " no plano" + (f" {m['plano']}" if m.get("plano") else "")}[m["tipo"]]
    por = f" {calc.por_tempo(calc.cada_meses(calc.meses_meta(m)))}" if m.get("periodo") else ""
    return f"{m['ganha']}: com {quanto}{por}"


def _nova_meta(d, a, hoje):
    """O salvarMeta do app.js: o que se ganha chegando a um valor (investido na conta, gasto na conta, o plano acima do fixo)."""
    tipo = a.get("tipo")
    if tipo not in ("investido", "gasto", "plano"):
        raise ErroFerramenta("tipo: investido, gasto ou plano.")
    ganha = _texto(a.get("ganha"), 60)
    if not ganha:
        raise ErroFerramenta("Diga o que ganha.")
    valor = _valor(a.get("valor"))
    origem = _origem_beneficio(d, a.get("origem"))
    quer = "fixo:" if tipo == "plano" else "conta:"
    if not origem.startswith(quer):
        raise ErroFerramenta("origem: o nome de um fixo cadastrado (a assinatura)." if tipo == "plano" else "origem: o nome de um banco cadastrado em Bancos.")
    # 1.135.0 (o dono: "conta é conta"): o investido vale em toda conta; o gasto, nos cartões que a conta tem
    cartoes = _cartoes(a, calc.mapa_contas(d).get(origem[6:])) if tipo != "plano" else []
    ms = d.setdefault("metas", [])
    if len(ms) >= MAX_METAS:
        raise ErroFerramenta(f"Já há {MAX_METAS} oportunidades cadastradas.")
    m = {"id": "mt-" + integracao.uid(), "tipo": tipo, "origem": origem, "valor": valor, "ganha": ganha}
    if tipo == "gasto" or cartoes:
        m["cartoes"] = cartoes
    if tipo != "investido":
        _periodo(a, m)
    if tipo == "plano" and _texto(a.get("plano"), 40):
        m["plano"] = _texto(a.get("plano"), 40)
    ms.append(m)
    return f"Oportunidade cadastrada em Mais › Benefícios: {_texto_meta(m)}."


def _editar_meta(d, a, hoje):
    m = _meta(d, a.get("meta"))
    if a.get("apagar") is True:
        d["metas"] = [x for x in d.get("metas", []) if x is not m]
        return f"Oportunidade apagada: {m.get('ganha')}."
    if not any(k in a for k in ("valor", "ganha", "periodo", "cada", "cartoes")):
        raise ErroFerramenta("Nada a mudar: mande valor, ganha, periodo ou cartoes (ou apagar true).")
    if "cartoes" in a:
        if m.get("tipo") not in ("gasto", "investido"):
            raise ErroFerramenta("Os cartões são só de uma oportunidade do tipo gasto ou investido.")
        o = str(m.get("origem") or "")
        q = _cartoes(a, calc.mapa_contas(d).get(o[6:]) if o.startswith("conta:") else None)
        if q or m.get("tipo") == "gasto":
            m["cartoes"] = q
        else:  # o investido sem cartão não guarda a lista, como a tela
            m.pop("cartoes", None)
    if "valor" in a:
        m["valor"] = _valor(a.get("valor"))
    if "ganha" in a:
        ganha = _texto(a.get("ganha"), 60)
        if not ganha:
            raise ErroFerramenta("O que ganha não pode ficar vazio.")
        m["ganha"] = ganha
    if "periodo" in a or "cada" in a:
        if m.get("tipo") == "investido":
            raise ErroFerramenta("Uma oportunidade do tipo investido não tem período.")
        _periodo(a, m)
    return f"Oportunidade mudada: {_texto_meta(m)}."


def _novo_programa_milhas(d, a, hoje):
    """O salvarMilhas do app.js, num programa novo: o nome, de quem é, o saldo de hoje, o nível e o que vence."""
    nome = _texto(a.get("nome"), 40)
    if not nome:
        raise ErroFerramenta("Diga o programa.")
    saldo = calc.num(a.get("saldo"), -1)
    if isinstance(a.get("saldo"), bool) or saldo < 0:
        raise ErroFerramenta("saldo: as milhas de hoje, 0 ou mais.")
    pessoa = _texto(a.get("pessoa"), 40)
    bs = d.setdefault("beneficios", [])
    if len(bs) >= MAX_BENEFICIOS:
        raise ErroFerramenta(f"Já há {MAX_BENEFICIOS} benefícios cadastrados.")
    if any(isinstance(x, dict) and x.get("tipo") == "milhas" and _norm(x.get("nome")) == _norm(nome) and _norm(x.get("pessoa")) == _norm(pessoa) for x in bs):
        raise ErroFerramenta(f"Já há o programa «{nome}»{' de ' + pessoa if pessoa else ''}. Para o saldo, use gerencia_atualizar_milhas.")
    b = {"id": "bn-" + integracao.uid(), "tipo": "milhas", "nome": nome, "origem": "", "saldo": int(round(saldo)), "saldo_em": hoje.isoformat(), "usos": []}
    if pessoa:
        b["pessoa"] = pessoa
    if _texto(a.get("nivel"), 40):
        b["nivel"] = _texto(a.get("nivel"), 40)
    if _texto(a.get("observacao"), 80):
        b["obs"] = _texto(a.get("observacao"), 80)
    lotes = []
    for l in a.get("vencem") if isinstance(a.get("vencem"), list) else []:
        q = calc.num((l or {}).get("quantidade"), 0) if isinstance(l, dict) else 0
        if not q > 0:
            raise ErroFerramenta("vencem: cada um com quantidade (maior que zero) e data.")
        lotes.append({"qtd": int(round(q)), "data": _data(l.get("data"), hoje, "data", padrao=False).isoformat()})
    if lotes:
        b["vencem"] = sorted(lotes, key=lambda x: x["data"])[:6]
    bs.append(b)
    return (f"Programa de milhas cadastrado: {nome}{' · ' + pessoa if pessoa else ''}, {calc.fmt_num(b['saldo'], 0)} milhas"
            + (f"; {len(b.get('vencem', []))} lote(s) com data para vencer" if lotes else "") + ".")


def _atualizar_milhas(d, a, hoje):
    b = _beneficio(d, a.get("beneficio"))
    if b.get("tipo") != "milhas":
        raise ErroFerramenta(f"{b.get('nome')} não é um programa de milhas.")
    saldo = calc.num(a.get("saldo"), -1)
    if saldo < 0:
        raise ErroFerramenta("saldo: as milhas de hoje, 0 ou mais.")
    antes = calc.milhas_de(b, hoje)["saldo"]
    # o saldo dito já tem os resgates de hoje: eles não descontam de novo (o milhas_de tira os de saldo_em em diante)
    hoje_ja = sum(calc.num(u.get("qtd")) for u in b.get("usos") or [] if isinstance(u, dict) and (calc.parse_data(u.get("data")) or date.min) >= hoje)
    b.update(saldo=int(round(saldo + hoje_ja)), saldo_em=hoje.isoformat())
    return f"Saldo de {b.get('nome')}{' · ' + b['pessoa'] if b.get('pessoa') else ''}: {calc.fmt_num(saldo, 0)} milhas (antes, {calc.fmt_num(antes, 0)})."


CORES_CATEGORIA = ["#FF5A4F", "#FF8A65", "#FFA23E", "#F2C14E", "#8BD45F", "#4ED3A6", "#3CCBDA", "#62B5FF", "#8F9BFF", "#B99BFF", "#FF77A9"]


def _nova_categoria(d, a, hoje):
    tipo = a.get("tipo")
    if tipo not in ("despesa", "receita"):
        raise ErroFerramenta("tipo: despesa (gasto) ou receita (recebimento).")
    nome = _texto(a.get("nome"), 40)
    if not nome:
        raise ErroFerramenta("Falta o nome da categoria.")
    cats = d.setdefault("categorias", [])
    igual = next((c for c in cats if _norm(c.get("nome")) == _norm(nome) and c.get("tipo", "despesa") == tipo), None)
    if igual:
        raise ErroFerramenta(f"Já existe a categoria {igual.get('nome')} ({igual.get('id')}).")
    usadas = [str(c.get("cor") or "").upper() for c in cats]
    cor = min(CORES_CATEGORIA, key=lambda x: (usadas.count(x.upper()), CORES_CATEGORIA.index(x)))
    c = {"id": "c-" + integracao.uid(), "nome": nome, "tipo": tipo, "cor": cor}
    if a.get("limite") is not None:
        _por_limite(c, a["limite"])
    cats.append(c)
    return (f"Categoria criada: {nome} ({'gasto' if tipo == 'despesa' else 'recebimento'}"
            + (f", limite de {_brl(c['limite'])} por mês" if c.get("limite") else "") + f"). id: {c['id']}")


def _por_limite(c, v):
    """1.201.0 (GE-R01): o Limite por mês na categoria (0 tira)."""
    if c.get("tipo", "despesa") != "despesa":
        raise ErroFerramenta("O limite vale só para as categorias de gasto.")
    c["limite"] = _valor(v, "limite", zero=True)
    if not c["limite"]:
        del c["limite"]


def _cor(v):
    c = next((h for n, h, _ in calc.CORES_APP if _norm(n) == _norm(v)), None)
    if not c:
        raise ErroFerramenta("cor: " + ", ".join(c[0] for c in calc.CORES_APP) + ".")
    return c


def _editar_categoria(d, a, hoje):
    """1.96.0: o nome, a cor ou apagar uma categoria (Mais › Categorias): apagada, os lançamentos e os fixos dela ficam sem."""
    cats = d.setdefault("categorias", [])
    v, n = str(a.get("categoria") or "").strip(), _norm(a.get("categoria"))
    tipo = a.get("tipo") if a.get("tipo") in ("despesa", "receita") else None
    achadas = [c for c in cats if c.get("id") == v] or [c for c in cats if _norm(c.get("nome")) == n and (not tipo or c.get("tipo", "despesa") == tipo)]
    if not achadas:
        raise ErroFerramenta(f"Categoria não encontrada: {v or '(vazio)'}. Veja as de agora em gerencia_cadastros.")
    if len(achadas) > 1:
        raise ErroFerramenta(f"Há duas categorias {achadas[0].get('nome')}: diga o tipo (despesa ou receita).")
    c = achadas[0]
    if c.get("id") == calc.SALARIO and (a.get("apagar") is True or (a.get("nome") is not None and _texto(a.get("nome"), 40) != "Salário")):
        raise ErroFerramenta("O Salário é uma categoria fixa: dá para mudar só a cor.")
    if a.get("apagar") is True:
        usam = 0
        for l in d.get("lancamentos", []) + d.get("recorrencias", []):
            if l.get("categoria") == c.get("id"):
                l["categoria"] = ""
                usam += 1
        cats.remove(c)
        return f"Categoria apagada: {c.get('nome')}." + (f" {usam} {'lançamento ficou' if usam == 1 else 'lançamentos ficaram'} sem categoria." if usam else "")
    mudou = []
    if a.get("nome") is not None:
        nome = _texto(a.get("nome"), 40)
        if not nome:
            raise ErroFerramenta("O nome novo está vazio.")
        if any(x is not c and _norm(x.get("nome")) == _norm(nome) and x.get("tipo", "despesa") == c.get("tipo", "despesa") for x in cats):
            raise ErroFerramenta(f"Já existe a categoria {nome}.")
        mudou.append(f"{c.get('nome')} → {nome}")
        c["nome"] = nome
    if a.get("cor") is not None:
        c["cor"] = _cor(a["cor"])
        mudou.append("cor " + next(n for n, h, _ in calc.CORES_APP if h == c["cor"]))
    if a.get("limite") is not None:
        _por_limite(c, a["limite"])
        mudou.append(f"limite de {_brl(c['limite'])} por mês" if c.get("limite") else "sem limite")
    if a.get("indicador") is not None:
        if a["indicador"] not in _INDICADOR["enum"]:
            raise ErroFerramenta("indicador: " + ", ".join(_INDICADOR["enum"]) + ".")
        if c.get("tipo", "despesa") != "despesa":
            raise ErroFerramenta("O «No CorrerIA» vale só para as categorias de gasto.")
        if a["indicador"] == "automatico":
            c.pop("indicador", None)
        else:
            c["indicador"] = a["indicador"]
        mudou.append("no CorrerIA: " + {"automatico": "pelo nome", "mercado": "mercado", "farmacia": "farmácia",
                                         "combustivel": "combustível", "nenhum": "nenhum"}[a["indicador"]])
    if not mudou:
        raise ErroFerramenta("Diga o que muda: nome, cor, limite, indicador ou apagar.")
    return f"Categoria mudada ({c.get('nome')}): " + ", ".join(mudou) + "."


DA_CONTA_1105 = ("adicionais", "debito_global", "credito_global", "debito_global_adicional_para", "credito_global_adicional_para")
MOEDAS_GLOBAL = {"USD": "dólar", "EUR": "euro", "GBP": "libra"}


def _cartoes_da_conta(c, a):
    """1.105.0: os cartões adicionais e o cartão global de uma conta, como o salvarBanco do app.js."""
    mudou = []
    if a.get("adicionais") is not None:
        if not isinstance(a["adicionais"], list):
            raise ErroFerramenta("adicionais: uma lista de {pessoa, limite ou mesmo_limite}; vazia tira todos.")
        if a["adicionais"] and not c.get("cartao"):
            raise ErroFerramenta("Essa conta não tem cartão de crédito: mande cartao_de_credito true junto.")
        antes = {_norm(x.get("pessoa")): x.get("id") for x in c.get("adicionais") or [] if isinstance(x, dict)}
        novos = []
        for x in a["adicionais"][:8]:
            pessoa = _texto((x or {}).get("pessoa"), 40) if isinstance(x, dict) else ""
            if not pessoa:
                raise ErroFerramenta("adicionais: cada um com a pessoa.")
            if any(_norm(n["pessoa"]) == _norm(pessoa) for n in novos):
                raise ErroFerramenta(f"adicionais: {pessoa} aparece duas vezes.")
            n = {"id": antes.get(_norm(pessoa)) or "a-" + integracao.uid(), "pessoa": pessoa}
            if x.get("mesmo_limite") is True:
                n["mesmo_limite"] = True
            elif x.get("limite") is not None:
                n["limite"] = _valor(x.get("limite"), "limite")
            novos.append(n)
        if novos:
            c["adicionais"] = novos
            mudou.append("adicionais: " + ", ".join(n["pessoa"] + (" com o mesmo limite" if n.get("mesmo_limite") else f" ({_brl(n['limite'])})" if n.get("limite") else "") for n in novos))
        else:
            c.pop("adicionais", None)
            mudou.append("sem cartões adicionais")
    for g, rot in (("debito_global", "débito global"), ("credito_global", "crédito global")):
        if a.get(g) is not None:
            if a[g] == "nenhum":
                for k in (g, g + "_adicional", g + "_para"):
                    c.pop(k, None)
                mudou.append(f"sem cartão de {rot}")
            elif a[g] in MOEDAS_GLOBAL:
                c[g] = a[g]
                mudou.append(f"cartão de {rot} em {MOEDAS_GLOBAL[a[g]]}")
            else:
                raise ErroFerramenta(f"{g}: USD, EUR, GBP ou nenhum.")
        k = g + "_adicional_para"
        if a.get(k) is not None:
            para = _texto(a.get(k), 30)
            if para and not c.get(g):
                raise ErroFerramenta(f"Essa conta não tem cartão de {rot}: mande {g} com a moeda junto.")
            if para:
                c[g + "_adicional"], c[g + "_para"] = True, para
                mudou.append(f"adicional do {rot} para {para}")
            elif c.get(g + "_adicional"):
                c.pop(g + "_adicional", None)
                c.pop(g + "_para", None)
                mudou.append(f"sem adicional do {rot}")
    return mudou


def _depreciacao(d, a, hoje, bens=None):
    """O salvarTaxaBem do app.js: a % por ano de um tipo de bem, que vale também nos bens cadastrados aqui. 1.202.4: com os
    tipos do InventarIA (bens, o bens_estado do server.py), que recusava o que a casa criou lá."""
    aj = d.setdefault("ajustes", {})
    taxas = dict({x["id"]: x["taxa"] for x in (bens or {}).get("todas") or []}, **bens_mod.taxas(aj))
    nomes = dict(bens_mod.NOMES_PADRAO, **{x["id"]: x["nome"] for x in (bens or {}).get("todas") or []})
    for i in d.get("investimentos", []):
        if i.get("tipo") == "bens":
            for k in [i.get("categoria_bem")] + [p.get("categoria") for p in i.get("partes") or [] if isinstance(p, dict)]:
                if isinstance(k, str) and k and k != "varias":
                    nomes.setdefault(k, k)
    for k in taxas:
        nomes.setdefault(k, k)
    v = str(a.get("categoria") or "").strip()
    k = v if v in nomes else next((x for x, n in nomes.items() if _norm(n) == _norm(v)), None) \
        or next((x for x, n in nomes.items() if _norm(v) and _norm(v) in _norm(n)), None)
    if not k:
        raise ErroFerramenta(f"Tipo de bem não encontrado: {v or '(vazio)'}. Os de agora: " + "; ".join(f"{n} ({calc.fmt_num(taxas.get(x, 0), 2).rstrip('0').rstrip(',')}% ao ano)" for x, n in nomes.items()) + ".")
    t = a.get("taxa")
    if isinstance(t, bool) or not isinstance(t, (int, float)) or not -50 <= t <= 100:
        raise ErroFerramenta("taxa: a % ao ano, de -50 a 100 (negativa valoriza).")
    t = round(float(t), 2)
    aj["bens_taxas"] = dict(aj.get("bens_taxas") or {}, **{k: t})
    for i in d.get("investimentos", []):
        if i.get("tipo") != "bens":
            continue
        partes = [p for p in i.get("partes") or [] if isinstance(p, dict)]
        if partes:
            if any(p.get("categoria") == k for p in partes):
                for p in partes:
                    if p.get("categoria") == k:
                        p["taxa"] = t
                tot = sum(calc.num(p.get("valor")) for p in partes)
                i["taxa"] = round(sum(calc.num(p.get("valor")) * calc.num(p.get("taxa")) for p in partes) / tot, 2) if tot else 0
        elif (i.get("categoria_bem") or "outros") == k:
            i["taxa"] = t
    pct = calc.fmt_num(abs(t), 2).rstrip("0").rstrip(",")
    return f"{nomes[k]}: " + (f"valoriza {pct}% por ano." if t < 0 else f"perde {pct}% por ano." if t > 0 else "mantém o valor.")


def _regra_remetente(d, a, hoje):
    """As regras por remetente das Faturas por e-mail (o salvarRemetente e o Tirar da tela): Sempre é um fixo ou Nunca considerar."""
    aj = d.setdefault("ajustes", {})
    regras = [r for r in aj.get("email_remetentes") or [] if isinstance(r, dict) and r.get("de")]
    fixos = {r.get("id"): r.get("descricao", "") for r in d.get("recorrencias", []) if isinstance(r, dict)}

    def lista():
        if not regras:
            return "Nenhuma regra de remetente."
        return "As regras: " + "; ".join(f"{r['de']}: " + (f"sempre no fixo {fixos.get(r.get('fixo')) or r.get('fixo')}" if r.get("acao") == "fixo" else "nunca entra") for r in regras) + "."
    acao = a.get("acao")
    if acao is None and not a.get("de"):
        return lista()
    de = emails.limpar_remetente(a.get("de"))
    if not de or "." not in de:
        raise ErroFerramenta("de: o endereço do remetente ou a parte depois do @ (como loja.com.br).")
    if acao not in ("fixo", "nunca", "tirar"):
        raise ErroFerramenta("acao: fixo, nunca ou tirar.")
    tinha = any(r["de"] == de for r in regras)
    regras = [r for r in regras if r["de"] != de]
    if acao == "tirar":
        if not tinha:
            raise ErroFerramenta(f"Não há regra para {de}. " + lista())
        aj["email_remetentes"] = regras
        return f"Regra tirada: {de}."
    if len(regras) >= 50:
        raise ErroFerramenta("Já há 50 regras de remetente.")
    if acao == "fixo":
        fx = _fixo(d, a.get("fixo"))
        regras.append({"de": de, "acao": "fixo", "fixo": fx["id"]})
        txt = f"Os e-mails de {de} vão para {fx.get('descricao', '')}."
    else:
        regras.append({"de": de, "acao": "nunca"})
        txt = f"Os e-mails de {de} não entram mais."
    aj["email_remetentes"] = regras
    return txt


def _editar_banco(d, a, hoje):
    """1.96.0: o banco (nome, cor, observação) e uma conta dele (de quem é, o cartão e os dias da fatura, o limite), como Mais › Bancos."""
    b = next((x for x in d.get("bancos", []) if x.get("id") == a.get("banco")), None) or _banco_por_nome(d, a.get("banco"))
    if not b:
        raise ErroFerramenta(f"Banco não encontrado: {a.get('banco') or '(vazio)'}. Veja os de agora em gerencia_cadastros.")
    mudou = []
    if a.get("nome") is not None:
        nome = _texto(a.get("nome"), 40)
        if not nome:
            raise ErroFerramenta("O nome novo está vazio.")
        if any(x is not b and _norm(x.get("nome")) == _norm(nome) for x in d.get("bancos", [])):
            raise ErroFerramenta(f"Já existe o banco {nome}.")
        mudou.append(f"nome {nome}")
        b["nome"] = nome
    if a.get("codigo") is not None:  # 1.165.0: o código oficial
        if str(a["codigo"]).strip():
            oficial = _codigo_banco(a["codigo"])
            b.update(codigo=oficial["codigo"], ispb=oficial.get("ispb") or "")
            mudou.append(f"código {oficial['codigo']}")
        else:
            b.pop("codigo", None)
            b.pop("ispb", None)
            mudou.append("sem código")
    if a.get("cor") is not None:
        b["cor"] = _cor(a["cor"])
        mudou.append("cor " + next(n for n, h, _ in calc.CORES_APP if h == b["cor"]))
    if a.get("obs") is not None:
        b["obs"] = _texto(a.get("obs"), 200)
        mudou.append("observação")
    da_conta = [k for k in ("pessoa", "cartao_de_credito", "fecha_dia", "vence_dia", "limite") + DA_CONTA_1105 if a.get(k) is not None]
    if da_conta or a.get("conta"):
        contas = [c for c in b.get("contas") or [] if isinstance(c, dict)]
        v = str(a.get("conta") or "").strip()
        c = next((x for x in contas if x.get("id") == v), None) or next((x for x in contas if v and _norm(x.get("pessoa")) == _norm(v)), None) \
            or (contas[0] if len(contas) == 1 and not v else None)
        if not c:
            raise ErroFerramenta(f"Diga a conta de {b.get('nome')}: " + "; ".join(f"{x.get('pessoa') or 'sem pessoa'} ({x.get('id')})" for x in contas) + ".")
        if not da_conta:
            raise ErroFerramenta("Diga o que muda na conta: pessoa, cartao_de_credito, fecha_dia, vence_dia, limite, adicionais ou o cartão global.")
        if a.get("pessoa") is not None:
            pessoa = _texto(a.get("pessoa"), 40)
            if any(x is not c and _norm(x.get("pessoa")) == _norm(pessoa) for x in contas):
                raise ErroFerramenta(f"{b.get('nome')} já tem a conta {'de ' + pessoa if pessoa else 'sem pessoa'}.")
            c["pessoa"] = pessoa
            mudou.append(f"a conta é de {pessoa}" if pessoa else "a conta fica sem pessoa")
        if a.get("cartao_de_credito") is not None:
            c["cartao"] = a["cartao_de_credito"] is True
            mudou.append("com cartão de crédito" if c["cartao"] else "sem cartão de crédito")
        for k, campo, rot in (("fecha_dia", "fechamento", "fecha dia"), ("vence_dia", "vencimento", "vence dia")):
            if a.get(k) is not None:
                c[campo] = min(31, max(1, int(calc.num(a.get(k), 1) or 1)))
                mudou.append(f"{rot} {c[campo]}")
        if a.get("limite") is not None:
            c["limite"] = _valor(a.get("limite"), "limite")
            mudou.append(f"limite {_brl(c['limite'])}")
        if any(a.get(k) is not None for k in ("fecha_dia", "vence_dia", "limite")) and not c.get("cartao"):
            raise ErroFerramenta("Essa conta não tem cartão de crédito: mande cartao_de_credito true junto.")
        mudou += _cartoes_da_conta(c, a)
    if not mudou:
        raise ErroFerramenta("Diga o que muda: nome, cor, obs ou, na conta, pessoa, cartao_de_credito, fecha_dia, vence_dia ou limite.")
    return f"{b.get('nome')}: " + ", ".join(mudou) + "."


def _projecao(d, a, hoje):
    """1.96.0: os seus investimentos daqui a tantos meses (calc.valor_em, a projeção da tela), com o aporte de cada mês pela taxa média."""
    meses = int(calc.num(a.get("meses"), 12) or 12)
    if not 1 <= meses <= 480:
        raise ErroFerramenta("meses: de 1 a 480.")
    aporte = _valor(a.get("aporte_mensal"), "aporte_mensal", zero=True) if a.get("aporte_mensal") is not None else 0.0
    ind, corrigir = d.get("indices", {}), calc.corrige_valores(d)
    meus = [i for i in d.get("investimentos", []) if i.get("titular") != "terceiros" and i.get("tipo") != "bens"]
    if not meus and not aporte:
        return "Nenhum investimento seu cadastrado para projetar."
    linhas, hoje_t, depois_t = [], 0.0, 0.0
    for i in meus:
        v0, v1 = calc.valor_hoje(i, ind, corrigir, hoje), calc.valor_em(i, ind, meses / 12, corrigir, hoje)
        hoje_t, depois_t = hoje_t + v0, depois_t + v1
        linhas.append((v1, f"- {i.get('nome', '')}: {_brl(v0)} → {_brl(v1)} ({calc.rotulo_taxa(i)})"))
    taxa = (sum(calc.valor_hoje(i, ind, corrigir, hoje) * calc.taxa_anual(i, ind) for i in meus) / hoje_t) if hoje_t else calc.taxa_anual({"indexador": "cdi", "taxa": 100}, ind)
    quando = f"{meses} {'mês' if meses == 1 else 'meses'}" + (f" ({meses // 12} {'ano' if meses == 12 else 'anos'})" if meses % 12 == 0 else "")
    out = [f"Hoje: {_brl(hoje_t)}. Em {quando}, sem aportes: {_brl(depois_t)} (+{_brl(depois_t - hoje_t)}), antes do IR, com a taxa de hoje de cada um."]
    if aporte:
        m = (1 + taxa) ** (1 / 12) - 1
        dos_aportes = aporte * (((1 + m) ** meses - 1) / m if m else meses)
        out.append(f"Com {_brl(aporte)} por mês: {_brl(depois_t + dos_aportes)} ({_brl(aporte * meses)} de aportes e {_brl(dos_aportes - aporte * meses)} do que eles rendem, pela taxa média de {f'{taxa * 100:.1f}'.replace('.', ',')}% ao ano).")
    out += [t for _, t in sorted(linhas, key=lambda x: -x[0])[:15]]
    return "\n".join(out)


def _codigo_banco(v):
    """1.165.0: o banco da lista oficial pelo código ou pelo ISPB de um argumento; erro se não há."""
    b = brasilapi.por_codigo(v)
    if not b:
        raise ErroFerramenta(f"Código de banco desconhecido: {v}. Procure em gerencia_bancos_do_brasil.")
    return b


def _bancos_do_brasil(d, a, hoje):
    """1.165.0: a lista oficial dos bancos, pelo nome, pelo código ou pelo ISPB."""
    achados = brasilapi.procurar(a.get("busca"))
    if not achados:
        return f"Nenhum banco na lista oficial com «{_texto(a.get('busca'), 60)}»."
    return "\n".join(brasilapi.linha(b, d.get("bancos")) for b in achados)


def _novo_banco(d, a, hoje):
    nome = _texto(a.get("banco"), 40)
    if not nome:
        raise ErroFerramenta("Falta o nome do banco.")
    pessoa = _texto(a.get("pessoa"), 40)
    cartao = a.get("cartao_de_credito") is True
    dia = lambda v, p: min(31, max(1, int(calc.num(v, p) or p)))  # noqa: E731
    if cartao and (a.get("fecha_dia") is None or a.get("vence_dia") is None):
        raise ErroFerramenta("Com cartão de crédito, diga fecha_dia e vence_dia (os dias da fatura).")
    conta = {"id": "k-" + integracao.uid(), "pessoa": pessoa, "cartao": cartao, "fechamento": dia(a.get("fecha_dia"), 1), "vencimento": dia(a.get("vence_dia"), 10)}
    if a.get("cartao_de_debito") is False:
        conta["debito"] = False
    if cartao and a.get("limite") is not None:
        conta["limite"] = _valor(a.get("limite"), "limite")
    bancos = d.setdefault("bancos", [])
    b = next((x for x in bancos if _norm(x.get("nome")) == _norm(nome)), None)
    if b:
        if any(_norm(c.get("pessoa")) == _norm(pessoa) for c in b.get("contas") or []):
            raise ErroFerramenta(f"{b.get('nome')} já tem a conta {'de ' + pessoa if pessoa else 'sem pessoa'}. Para mudar o cartão, use a tela (Mais › Bancos).")
        b.setdefault("contas", []).append(conta)
        txt = f"Conta acrescentada em {b.get('nome')}"
    else:
        usadas = [str(x.get("cor") or "").upper() for x in bancos]
        cor = min(CORES_BANCO, key=lambda x: (usadas.count(x.upper()), CORES_BANCO.index(x)))
        novo = {"id": "b-" + integracao.uid(), "nome": nome, "cor": cor, "obs": "", "contas": [conta]}
        oficial = _codigo_banco(a.get("codigo")) if a.get("codigo") else brasilapi.por_nome(nome)
        if oficial:  # 1.165.0: o código oficial, para reconhecer o banco num extrato ou num PIX
            novo.update(codigo=oficial["codigo"], ispb=oficial.get("ispb") or "")
        bancos.append(novo)
        txt = f"Banco cadastrado: {nome}" + (f" (código {oficial['codigo']})" if oficial else "")
    return (txt + (f", de {pessoa}" if pessoa else "") + (f", com cartão de crédito (fecha dia {conta['fechamento']}, vence dia {conta['vencimento']})" if cartao else "")
            + f". id da conta: {conta['id']}")


# ---------------------------------------------------------------- chamar

# ---------------------------------------------------------------- as faturas do e-mail (1.87.0)
# As linhas como o Conferir lançamentos da tela as mostra (prepararRevisaoCaixa, iaPago e aplicarIACaixa no app.js): a conta
# pelo banco que a IA viu, o cartão, a categoria, o que parece já lançado, o pagamento da própria fatura e o fixo do remetente.
EMAIL_ESTADO = {"conferir": "para conferir", "lendo": "a IA ainda está lendo",
                "senha": "o PDF tem senha (cadastre em Mais › Configurações › Integrações › Senhas dos PDFs)", "erro": "não consegui ler"}
RE_PAG_FATURA = re.compile(r"^(pagamento|pagto|pgto)\b|debito automatico|pagamento (recebido|online|da fatura|de fatura|efetuado)")


def _banco_por_nome(d, nome):
    n = _norm(nome)
    if not n:
        return None
    bs = [b for b in d.get("bancos", []) if isinstance(b, dict) and _norm(b.get("nome"))]
    return next((b for b in bs if _norm(b.get("nome")) == n), None) or next((b for b in bs if _norm(b["nome"]) in n or n in _norm(b["nome"])), None)


def _conta_do_banco(contas, b, cartao, pessoa=""):
    """pessoa (1.205.0): de quem é o celular do aviso; a conta dela primeiro. O contaDoBanco do app.js."""
    cs = [k for k, c in contas.items() if c.get("banco") == b.get("id")]
    if pessoa:
        cs.sort(key=lambda k: _norm(contas[k].get("pessoa")).split(" ")[0] != _norm(pessoa).split(" ")[0])
    return (cartao and next((k for k in cs if contas[k].get("cartao")), None)) or (cs[0] if cs else "")


def datas_das_parcelas(its):
    """1.200.0: na fatura, a parcela 3/10 vem com o dia da compra, dois meses antes: a data dela é a da vez. O fim é a compra mais nova
    das outras linhas. O datasDasParcelas do app.js."""
    fim = max((i["data"] for i in its if i["parcela_atual"] <= 1), default="")
    if not fim:
        return
    fim = date.fromisoformat(fim)
    for i in its:
        dia = date.fromisoformat(i["data"])
        if i["parcela_atual"] > 1 and (fim - dia).days > 31:
            vez = calc._data_mes(dia.year, dia.month + i["parcela_atual"] - 1, dia.day)
            if (vez - fim).days <= 31:
                i["data"] = vez.isoformat()


def parece_lancado(ls, it, hoje):
    """A linha lida é igual a um destes lançamentos: o valor, o começo do nome e até 2 dias de diferença; na mesma parcela da mesma
    compra, até 20 dias e uns centavos (a primeira vem com os que sobram). O pareceLancado do app.js."""
    parcela = f"{it['parcela_atual']}/{it['parcelas_total']}" if it.get("parcelas_total") else ""
    di = date.fromisoformat(it["data"])
    for l in ls:
        vez = bool(parcela) and l.get("parcela") == parcela
        if (l.get("tipo") == it["tipo"] and abs(calc.num(l.get("valor")) - it["valor"]) < (0.105 if vez else 0.01)
                and abs(((calc.parse_data(l.get("data")) or hoje) - di).days) <= (20 if vez else 2)
                and _norm(l.get("descricao"))[:4] == _norm(it["descricao"])[:4]):
            return True
    return False


def linhas_email(d, resultado, fixo="", hoje=None):
    """As linhas lidas de uma fatura, prontas para lançar como na tela (cada uma com o número na leitura, _k)."""
    hoje = hoje or date.today()
    contas, its = calc.mapa_contas(d), []
    for k, x in enumerate((resultado or {}).get("lancamentos") or []):
        if not isinstance(x, dict) or calc.num(x.get("valor"), 0) <= 0:
            continue
        tipo = "receita" if x.get("tipo") == "receita" else "despesa"
        its.append({"_k": k, "tipo": tipo, "descricao": _texto(x.get("descricao")) or ("Recebimento" if tipo == "receita" else "Despesa"),
                    "valor": round(calc.num(x.get("valor"), 0), 2), "data": (calc.parse_data(x.get("data")) or hoje).isoformat(),
                    "categoria": str(x.get("categoria") or ""), "cartao": x.get("cartao"), "banco": str(x.get("banco") or ""),
                    "situacao": x.get("situacao") or "", "pessoa": str(x.get("pessoa") or ""), "parcela_atual": int(calc.num(x.get("parcela_atual"), 0) or 0),
                    "parcelas_total": int(calc.num(x.get("parcelas_total"), 0) or 0), "pagamento_fatura": x.get("pagamento_fatura") is True})
    datas_das_parcelas(its)
    maioria = sum(1 for i in its if i["cartao"]) > len(its) / 2
    nome_banco = next((i["banco"] for i in its if i["banco"]), "")
    b, lista = _banco_por_nome(d, nome_banco), list(contas)
    if b:
        conta = _conta_do_banco(contas, b, maioria)
    elif nome_banco:  # um banco que não está cadastrado: sem conta, em vez de cair noutro banco
        conta = ""
    else:
        conta = (next((k for k in lista if contas[k].get("cartao")), "") if maioria else "") or (lista[0] if lista else "")
    no_cartao_todas = maioria and bool((contas.get(conta) or {}).get("cartao"))
    cats = {c.get("id"): c for c in d.get("categorias", [])}
    for it in its:
        bi = _banco_por_nome(d, it["banco"])
        ci = _conta_do_banco(contas, bi, it["cartao"], it["pessoa"]) if bi else ""
        it["conta"] = ci or ("" if it["banco"] and not bi else conta) or ""
        tem = bool((contas.get(it["conta"]) or {}).get("cartao"))
        it["desconsiderado"] = it["pagamento_fatura"] or (it["tipo"] == "receita" and (bool(it["cartao"]) or maioria)
                                                          and bool(RE_PAG_FATURA.search(_norm(it["descricao"]))))
        # 1.192.0: a receita no cartão é o estorno (desconta da fatura); o pagamento da própria fatura, não
        it["no_cartao"] = not it["desconsiderado"] and tem and (it["cartao"] is True if ci else no_cartao_todas and it["cartao"] is not False)
        if not it["categoria"] or it["categoria"] in ("c-outros-receb", "c-outros-gastos"):  # 1.98.0: a IA não soube: o costume da casa
            it["categoria"] = calc.categoria_aprendida(d, it["tipo"], it.get("descricao")) or it["categoria"]
        if not it["categoria"]:
            it["categoria"] = "c-outros-receb" if it["tipo"] == "receita" else "c-outros-gastos"
        if it["categoria"] not in cats:
            it["categoria"] = next((c.get("id") for c in d.get("categorias", []) if c.get("tipo", "despesa") == it["tipo"]), "")
        it["dup"] = parece_lancado(d.get("lancamentos", []), it, hoje)
        it["fixo"] = ""
    r = next((x for x in d.get("recorrencias", []) if fixo and x.get("id") == fixo), None)
    alvo = r and next((i for i in its if i["tipo"] == "despesa"), None)
    if alvo:  # o remetente é um fixo (Sempre é um fixo): a primeira despesa vai para o fixo do mês, na conta e na categoria dele
        ym = alvo["data"][:7]
        m = next((l for l in d.get("lancamentos", []) if l.get("recorrencia") == r["id"] and l.get("competencia") == ym and not l.get("pulado")), None)
        alvo.update(fixo=r["id"], fixo_nome=r.get("descricao", ""), fixo_mes=ym,
                    dup=bool(m and m.get("pago") and abs(calc.num(m.get("valor")) - alvo["valor"]) < 0.01))
        if r.get("categoria") in cats:
            alvo["categoria"] = r["categoria"]
        if r.get("conta") in contas:
            alvo["conta"], alvo["no_cartao"] = r["conta"], bool(r.get("cartao")) and bool(contas[r["conta"]].get("cartao"))
    return its


def _pago_email(d, it, data, hoje, contas, pago=None):
    if isinstance(pago, bool):
        return pago
    if not it["no_cartao"] and it["situacao"] in ("feito", "pendente"):
        return it["situacao"] == "feito"
    dc = calc.data_caixa({"data": data, "conta": it["conta"], "cartao": it["no_cartao"]}, contas, d)
    return bool(dc and dc <= hoje)


def texto_faturas_email(d, itens, regras_fixo, hoje=None):
    """A lista das faturas do e-mail que esperam a conferência. itens: as do email_publico do server.py; regras_fixo: o
    fixo de cada uma (id do e-mail -> id do fixo, ou "")."""
    hoje = hoje or date.today()
    if not itens:
        return "Nenhuma fatura do e-mail (nem foto ou PDF do WhatsApp) esperando a conferência."
    contas = calc.mapa_contas(d)
    L = [f"{len(itens)} {'fatura' if len(itens) == 1 else 'faturas'} esperando a conferência:"]
    for it in itens:
        de = it.get("de") or it.get("endereco") or ("WhatsApp" if it.get("origem") == "whatsapp" else "e-mail")
        quando = _dm(str(it.get("recebido_em") or it.get("data") or "")[:10])
        L.append(f"\n- id {it['id']}: {de}{' (pelo WhatsApp)' if it.get('origem') == 'whatsapp' else ' (pelo aviso do banco)' if it.get('origem') == 'celular' else ''}"
                 + (f", «{it['assunto']}»" if it.get("assunto") else "") + (f", chegou em {quando}" if quando else "")
                 + f" · {EMAIL_ESTADO.get(it.get('estado'), it.get('estado'))}" + (f" ({it['erro']})" if it.get("estado") == "erro" and it.get("erro") else ""))
        if it.get("estado") != "conferir":
            continue
        res = it.get("resultado") or {}
        linhas = linhas_email(d, res, "" if res.get("sem_fixo") else regras_fixo.get(it["id"], ""), hoje)
        for i in linhas:
            c = contas.get(i["conta"])
            extra = [_nome_cat(d, i["categoria"]), (calc.nome_conta(c) + (" (cartão de crédito)" if i["no_cartao"] else "")) if c else "sem conta"]
            if i["parcelas_total"]:
                extra.append(f"parcela {i['parcela_atual']}/{i['parcelas_total']}")
            if i["fixo"]:
                extra.append(f"vai para o fixo {i['fixo_nome']} de {i['fixo_mes'][5:]}/{i['fixo_mes'][:4]}")
            if i["dup"]:
                extra.append("parece já lançado")
            if i["desconsiderado"]:
                extra.append("é o pagamento da própria fatura (não se lança)")
            L.append(f"  {i['_k'] + 1}. {'+' if i['tipo'] == 'receita' else '−'} {i['descricao']} · {_brl(i['valor'])} · {_dm(i['data'])} · "
                     + " · ".join(x for x in extra if x))
        invs = [x for x in res.get("investimentos") or [] if isinstance(x, dict)]
        if invs:
            L.append(f"  E {len(invs)} {'investimento' if len(invs) == 1 else 'investimentos'} (esses se conferem na tela).")
    L.append("\nPara lançar: gerencia_lancar_fatura_do_email (com os números das linhas, ou sem eles para as que valem); para tirar "
             "da conferência sem lançar: gerencia_ignorar_fatura_do_email.")
    return "\n".join(L)


def lancar_email(d, it, a, fixo="", hoje=None):
    """Lança as linhas de uma fatura do e-mail (it: a do email_publico, em conferir). Devolve (texto, as linhas que ficam
    para conferir, sem_fixo)."""
    hoje = hoje or date.today()
    res = it.get("resultado") or {}
    linhas = linhas_email(d, res, "" if res.get("sem_fixo") else fixo, hoje)
    pedidas = a.get("linhas")
    if pedidas is not None:
        if not isinstance(pedidas, list) or not all(isinstance(n, int) and not isinstance(n, bool) for n in pedidas):
            raise ErroFerramenta("linhas: uma lista com os números das linhas (1, 2, …).")
        validos = {i["_k"] + 1 for i in linhas}
        fora = [n for n in pedidas if n not in validos]
        if fora:
            raise ErroFerramenta(f"Essa fatura não tem a linha {fora[0]}. As linhas: {', '.join(str(n) for n in sorted(validos))}.")
        escolhidas = [i for i in linhas if i["_k"] + 1 in pedidas]
    else:
        escolhidas = [i for i in linhas if not i["dup"] and not i["desconsiderado"]]
    if not escolhidas:
        raise ErroFerramenta("Nenhuma linha para lançar: as que a IA leu parecem já lançadas ou são o pagamento da fatura. "
                             "Diga os números das linhas, se quiser lançar mesmo assim, ou ignore a fatura.")
    contas = calc.mapa_contas(d)
    if a.get("conta") not in (None, ""):
        conta = _conta(d, a.get("conta"))
        for i in escolhidas:
            i["conta"], i["no_cartao"] = conta, i["no_cartao"] and bool(contas[conta].get("cartao"))
    pago = a.get("pago") if isinstance(a.get("pago"), bool) else None
    feitos = []
    for i in escolhidas:
        base = {"tipo": i["tipo"], "descricao": i["descricao"], "valor": i["valor"], "categoria": i["categoria"], "conta": i["conta"],
                "cartao": i["no_cartao"], "obs": ""}
        if i["tipo"] == "despesa" and i["categoria"] == "c-investimentos":
            base.update(aporte=True, cartao=False)
        if i["fixo"]:
            r = next(x for x in d["recorrencias"] if x["id"] == i["fixo"])
            ym, pg = i["fixo_mes"], _pago_email(d, i, i["data"], hoje, contas, pago)
            if not calc.num(r.get("valor")) > 0:
                r["valor"] = i["valor"]
            if not r.get("conta") and i["conta"]:
                r.update(conta=i["conta"], cartao=base["cartao"])
            m = next((l for l in d["lancamentos"] if l.get("recorrencia") == r["id"] and l.get("competencia") == ym), None)
            if m:
                m.update(valor=i["valor"], conta=i["conta"] or m.get("conta", ""), cartao=base["cartao"], categoria=i["categoria"] or m.get("categoria", ""))
                if not m.get("pago"):
                    m.update(pago=pg, data=i["data"])
                m.pop("pulado", None)
            else:
                m = {"id": integracao.uid(), "tipo": r.get("tipo", "despesa"), "descricao": r.get("descricao", i["descricao"]), "valor": i["valor"],
                     "categoria": i["categoria"] or r.get("categoria", ""), "conta": i["conta"], "cartao": base["cartao"], "data": i["data"],
                     "pago": pg, "obs": r.get("obs", ""), "recorrencia": r["id"], "competencia": ym}
                d["lancamentos"].append(m)
            feitos.append(m)
            continue
        if i["parcelas_total"] and i["parcela_atual"]:
            g = "g-" + integracao.uid()
            d0 = date.fromisoformat(i["data"])
            for p in range(i["parcela_atual"], i["parcelas_total"] + 1):  # as próximas parcelas também (o padrão da tela)
                dt = calc._data_mes(d0.year, d0.month + (p - i["parcela_atual"]), d0.day).isoformat()
                l = dict(base, id=integracao.uid(), data=dt, parcela=f"{p}/{i['parcelas_total']}", grupo=g,
                         pago=_pago_email(d, i, dt, hoje, contas, pago) if p == i["parcela_atual"] else False)
                d["lancamentos"].append(l)
                if p == i["parcela_atual"]:
                    feitos.append(l)
        else:
            l = dict(base, id=integracao.uid(), data=i["data"], pago=_pago_email(d, i, i["data"], hoje, contas, pago))
            d["lancamentos"].append(l)
            feitos.append(l)
    lancadas = {i["_k"] for i in escolhidas}
    resto = [i["_k"] for i in linhas if i["_k"] not in lancadas and not i["dup"] and not i["desconsiderado"]]
    invs = [k for k, x in enumerate(res.get("investimentos") or []) if isinstance(x, dict)]
    txt = f"Lançado {'das compras do cartão' if it.get('origem') == 'celular' else 'da fatura de ' + (it.get('de') or 'e-mail')}:\n" + "\n".join("- " + _descrever(d, l, contas) for l in feitos)
    txt += (f"\nFicam para conferir {len(resto)} {'linha' if len(resto) == 1 else 'linhas'}." if resto
            else ("" if it.get("origem") == "celular" else "\nA fatura saiu da conferência.") if not invs else "")
    if invs:
        txt += f"\nOs {len(invs)} investimentos lidos continuam para conferir na tela."
    return txt, {"lancamentos": resto, "investimentos": invs}, any(i["fixo"] for i in escolhidas)


def texto_beneficios(d, hoje):
    """A ferramenta beneficios: o mesmo texto do resumo."""
    L = chat.beneficios_linhas(d, hoje)
    return "\n".join(L).strip() if L else "Nenhum benefício em Mais › Benefícios."


def texto_oportunidades(avaliadas, promos, so_passam=False, ia=True, avisos=""):
    """A ferramenta oportunidades (o server.py junta o que foi lido): os investimentos que passam do que a casa quer
    primeiro, as três melhores de cada família que não passam (sem so_passam) e as assinaturas em promoção."""
    import oportunidades as op
    import promocoes
    passam = [x for x in avaliadas if x.get("passa")]
    outras, vistos = [], {}
    if not so_passam:
        for x in avaliadas:
            if not x.get("passa") and vistos.get(x["eq"]["grupo"], 0) < 3:
                vistos[x["eq"]["grupo"]] = vistos.get(x["eq"]["grupo"], 0) + 1
                outras.append(x)

    def linha(x):
        t = f"- {op.linha_aviso(x)} · {x.get('fonte') or ''}"
        if x.get("vencimento"):
            t += f" · vence em {_dm(x['vencimento'])}"
        if x.get("minimo"):
            t += f" · mínimo {_brl(x['minimo'])}"
        return t

    L = ["Investimentos que passam do que a casa quer:" if passam else "Nenhum investimento passa do que a casa quer agora."]
    L += [linha(x) for x in passam]
    if outras:
        L.append("Outros, os melhores de cada tipo:")
        L += [linha(x) for x in outras]
    if not ia:
        L.append("As ofertas dos bancos e as assinaturas em promoção pedem o Usar IA ligado no GerencIA.")
    elif promos:
        L.append("Assinaturas em promoção:")
        L += [f"- {promocoes.linha(x['nome'], x)}" + (f", até {_dm(x['ate'])}" if x.get("ate") else "") for x in promos]
    else:
        L.append("Nenhuma assinatura em promoção.")
    if avisos:
        L.append(avisos)
    return "\n".join(L)


def conferir_argumentos(nome, argumentos):
    """1.192.0: o que a ferramenta não tem não é jogado fora calado (a IA dizia que gravou): ela lê o erro e tenta de novo."""
    campos = (POR_NOME.get(nome) or {}).get("entrada", {}).get("properties")
    if campos is None or not isinstance(argumentos, dict):
        return
    sobra = sorted(set(argumentos) - set(campos))
    if sobra:
        raise ErroFerramenta(f"Argumento desconhecido: {', '.join(sobra)}. Valem: {', '.join(campos) or 'nenhum'}.")


def chamar(nome, argumentos, d, hoje=None, bens=None, extras="", moedas=None, luz=""):
    """Roda a ferramenta nos dados d (as de gravar mudam d). Devolve (texto para a IA, mudou). bens (1.78.0): os bens
    da casa do InventarIA, como a tela (o bens_estado do server.py), para o patrimônio ser o mesmo da tela."""
    hoje = hoje or date.today()
    f = POR_NOME.get(str(nome or ""))
    if not f:
        raise LookupError(f"Ferramenta desconhecida: {nome}.")
    a = argumentos if isinstance(argumentos, dict) else {}
    for k in ("lancamentos", "recorrencias", "investimentos", "bancos", "categorias"):
        d.setdefault(k, [])
    if nome == "lancar" and a.get("moeda") not in (None, "", "BRL"):
        a = _em_reais(a, moedas)
    if nome == "resumo":
        return chat.resumo(d, hoje, bens, extras), False
    if nome == "lancamentos":
        return _lancamentos(d, a, hoje), False
    if nome == "contas_a_pagar":
        return _contas_a_pagar(d, a, hoje), False
    if nome == "comparar_meses":
        return _comparar_meses(d, a, hoje), False
    if nome == "previsao_mes":
        return _previsao_mes(d, hoje), False
    if nome == "fora_do_padrao":
        return _fora_do_padrao(d, hoje), False
    if nome == "projecao":
        return _projecao(d, a, hoje), False
    if nome == "investimentos":
        return _investimentos(d, hoje, bens), False
    if nome == "cadastros":
        return _cadastros(d), False
    if nome == "bancos_do_brasil":
        return _bancos_do_brasil(d, a, hoje), False
    if nome == "beneficios":
        return texto_beneficios(d, hoje), False
    if nome == "metas":
        return _metas(d, hoje), False
    if nome == "gastos_mes":
        return _gastos_mes(d, a, hoje), False
    if nome == "horas":
        return _horas(d, a, hoje), False
    if nome == "imposto_de_renda":  # 1.206.0
        return _json(imposto.texto(d, hoje, int(a["ano"]) if a.get("ano") else None)), False
    if nome == "contas_do_ano":  # 1.207.0
        return _json(contasano.texto(d, hoje)), False
    if nome.endswith("_email") or nome in ("agora", "indicadores", "cotas", "oportunidades", "dicas", "assinaturas","cambio", "conta_de_luz", "ler_arquivo", "identificar_beneficios", "procurar_beneficios", "conferir_agora", "fazer_backup", "dispensar_dica"):  # ficam com o server.py (as faturas do e-mail, as páginas lidas)
        raise LookupError(f"{nome}: só pelo servidor.")
    if nome == "regra_remetente" and a.get("acao") is None and not a.get("de"):
        return _regra_remetente(d, a, hoje), False  # só lista as regras
    if nome == "avisos_do_que_vence" and not _muda_avisos(a):
        return _avisos_vence(d, a), False  # só diz como está
    if nome == "editar_lancamento" and luz:
        _trava_luz(d, a, luz, hoje)
    if nome == "editar_lancamento":
        _trava_horas(d, a, hoje)
    faz = {"lancar": _lancar, "editar_lancamento": _editar, "alterar_lancamentos": _alterar_lote, "apagar_lancamento": _apagar, "marcar_pago": _marcar_pago,
           "atualizar_investimento": _atualizar_inv, "novo_investimento": _novo_inv, "novo_fixo": _novo_fixo,
           "ajustar_saldo": _ajustar_saldo, "editar_fixo": _editar_fixo, "encerrar_fixo": _encerrar_fixo, "usar_beneficio": _usar_beneficio,
           "novo_beneficio": _novo_beneficio, "editar_beneficio": _editar_beneficio,
           "depreciacao": lambda d, a, hoje: _depreciacao(d, a, hoje, bens), "regra_remetente": _regra_remetente,
           "transferir_investimento": _transferir_inv, "apagar_investimento": _apagar_inv, "nova_meta": _nova_meta, "editar_meta": _editar_meta,
           "novo_programa_milhas": _novo_programa_milhas,
           "atualizar_milhas": _atualizar_milhas, "nova_categoria": _nova_categoria, "novo_banco": _novo_banco,
           "editar_categoria": _editar_categoria, "editar_banco": _editar_banco,
           "lancar_horas": _lancar_horas, "apagar_horas": _apagar_horas, "nao_trabalhei": _nao_trabalhei, "salario_por_hora": _salario_por_hora, "mes_fecha": _mes_fecha,
           "beneficios_sozinho": _ben_sozinho, "avisos_do_que_vence": _avisos_vence,
           "guardar_contas_do_ano": _guardar_ano}[nome]
    texto = faz(d, a, hoje)
    horas.aplicar(d, hoje, integracao.uid)  # 1.150.0: o salário pelas horas, como a tela (um fixo mudado, um mês recebido)
    return texto, True
