/* GerencIA · controle de investimentos dentro do Home Assistant */
(() => {
'use strict';

const DEMO = !!window.GERENCIA_DEMO;
// 1.121.0 (o dono, no CorrerIA: "do lado do tela cheia quero um adicionar… ele deveria abrir a tela do próprio app"):
// <tela>/?novo=<tipo>&janela=1 abre só a janela de cadastro daquele tipo, a página toda, num quadro do CorrerIA (NOVOS,
// abrirJanelaNovo). O Voltar é do CorrerIA, que tem a entrada dele: nada entra no histórico, da janela nem das sub-janelas;
// a caixa de seleção (o selectsheet.js) fecha pelo popstate que o back daqui manda, sem sair da página.
const JANELA = new URLSearchParams(location.search).get('janela') === '1';
if (JANELA) {
  const h = window.history;
  h.pushState = h.replaceState = h.go = h.forward = () => {};
  h.back = () => { setTimeout(() => window.dispatchEvent(new PopStateEvent('popstate', { state: null })), 0); };
  document.documentElement.dataset.janela = '1';
}
const noCelular = () => typeof matchMedia === 'function' && matchMedia('(hover: none) and (pointer: coarse)').matches;
const VERSAO = '1.200.0';

// ordem para sugerir cor a um banco novo
const CORES_BANCO = ['#62B5FF', '#B99BFF', '#4ED3A6', '#FFA23E', '#FF77A9', '#F2C14E', '#FF8A65', '#3CCBDA', '#FF5A4F', '#8F9BFF', '#8BD45F', '#B5B9C2'];
// cores do app com nome, em forma de etiqueta: a paleta da família (igual em todos os apps; a do CronologIA). 1.192.0: cada uma
// com a cor cheia (os fundos) e a da letra (os textos e os ícones, no tema claro), as mesmas dos outros apps
const CORES_APP = [
  ['Vermelho', '#FF5A4F', '#C42A1F'], ['Coral', '#FF8A65', '#B23909'], ['Laranja', '#FFA23E', '#A34A07'], ['Ouro', '#F2C14E', '#8A6100'],
  ['Verde', '#8BD45F', '#3F7A17'], ['Menta', '#4ED3A6', '#0E7A57'], ['Turquesa', '#3CCBDA', '#0B7285'], ['Azul', '#62B5FF', '#0B67A8'],
  ['Índigo', '#8F9BFF', '#3D4BC2'], ['Lilás', '#B99BFF', '#6D3FD6'], ['Rosa', '#FF77A9', '#BE185D'], ['Grafite', '#B5B9C2', '#4E5560'],
];
const rgbHex = h => [1, 3, 5].map(i => parseInt(h.slice(i, i + 2), 16));
// 1.91.0 (o padrão da família: uma paleta só, de 12 cores): as cores das categorias e dos bancos são as da Aparência; uma
// cor de antes, fora dela, fica guardada e aparece marcada na mais próxima
const PALETA = CORES_APP.map(([, h]) => h);
const corNaPaleta = h => {
  if (!/^#[0-9a-f]{6}$/i.test(String(h || ''))) return '';
  const c = rgbHex(h), d = x => rgbHex(x).reduce((s, v, i) => s + (v - c[i]) ** 2, 0);
  return PALETA.reduce((m, x) => (d(x) < d(m) ? x : m), PALETA[0]);
};
const letraDaCor = h => CORES_APP.find(c => c[1] === corNaPaleta(h))[2];
// a letra no tema escuro é a cor cheia; a do Vermelho, mais clara, se lê também sobre o fundo clarinho dele
const letraNoEscuro = h => (corNaPaleta(h) === '#FF5A4F' ? '#FF7268' : h);
// Cor do dia (Mais › Configurações › Aparência, ligada por padrão): as cores do app em ordem, uma por dia, sem as neutras (Grafite).
// O dia é a data daqui contada desde 01/01/1970: a mesma cor o dia todo, em todo aparelho (igual ao calc.cor_do_dia).
const neutra = h => { const c = rgbHex(h); return Math.max(...c) - Math.min(...c) < 40; };
const CORES_DIA = CORES_APP.filter(([, h]) => !neutra(h));
const numeroDoDia = (d = new Date()) => Math.floor(Date.UTC(d.getFullYear(), d.getMonth(), d.getDate()) / 86400000);
const corDoDia = (d = new Date()) => CORES_DIA[((numeroDoDia(d) % CORES_DIA.length) + CORES_DIA.length) % CORES_DIA.length][1];
const BANCOS_COMUNS = ['Nubank', 'Itaú', 'Bradesco', 'Banco do Brasil', 'Caixa', 'Santander', 'Inter', 'BTG Pactual',
  'XP', 'C6 Bank', 'Sicredi', 'Sicoob', 'Mercado Pago', 'PicPay', 'Rico', 'Banrisul', 'Safra', 'Viacredi'];
// 1.165.0 (o dono: «a lista oficial dos bancos com o código, para escolher na hora de cadastrar e para reconhecer o banco
// num extrato ou num PIX»): o código, o ISPB e o nome como a gente fala dos mais comuns (os mesmos do brasilapi.COMUNS);
// a lista inteira vem do servidor (BrasilAPI) quando o Novo banco abre
const BANCOS_BR = [['001', '00000000', 'Banco do Brasil'], ['004', '07237373', 'Banco do Nordeste'], ['021', '28127603', 'Banestes'],
  ['033', '90400888', 'Santander'], ['041', '92702067', 'Banrisul'], ['070', '00000208', 'BRB'], ['077', '00416968', 'Inter'],
  ['085', '05463212', 'Ailos'], ['102', '02332886', 'XP Investimentos'], ['104', '00360305', 'Caixa'], ['121', '10664513', 'Agibank'],
  ['133', '10398952', 'Cresol'], ['136', '00315557', 'Unicred'], ['197', '16501555', 'Stone'], ['208', '30306294', 'BTG Pactual'],
  ['212', '92894922', 'Banco Original'], ['237', '60746948', 'Bradesco'], ['260', '18236120', 'Nubank'], ['290', '08561701', 'PagBank'],
  ['323', '10573521', 'Mercado Pago'], ['336', '31872495', 'C6 Bank'], ['341', '60701190', 'Itaú'], ['348', '33264668', 'Banco XP'],
  ['380', '22896431', 'PicPay'], ['403', '37880206', 'Cora'], ['422', '58160789', 'Safra'], ['623', '59285411', 'Banco Pan'],
  ['655', '59588111', 'Banco BV'], ['748', '01181521', 'Sicredi'], ['756', '02038232', 'Sicoob']]
  .map(([codigo, ispb, nome]) => ({ codigo, ispb, nome, oficial: '', comum: true }));

// 1.71.0: o ícone de cada escolha em botões (todo botão com texto tem ícone, padrão da família)
const SEG_IC = { investido: 'wallet', gasto: 'card', plano: 'repeat', mes: 'calendar-days', ano: 'calendar', nunca: 'x', milhas: 'plane', trechos: 'plane',
  contagem: 'list-checks', saldo: 'wallet', vantagem: 'gift', BRL: 'wallet', USD: 'wallet' };
const TIPO_IC = { cdb: 'bank', lci: 'bank', tesouro: 'bank', poupanca: 'wallet', caixinha: 'package', fundo: 'layers', acoes: 'trend', ouro: 'zap',
  dinheiro: 'wallet', bens: 'sofa', previdencia: 'clock', outro: 'dots' };
const TIPOS = [
  { id: 'cdb', nome: 'CDB', ir: 'reg', p: { indexador: 'cdi_pct', taxa: 100, liquidez: 'vencimento' } },
  { id: 'lci', nome: 'LCI/LCA', ir: 'isento', p: { indexador: 'cdi_pct', taxa: 90, liquidez: 'vencimento' } },
  { id: 'tesouro', nome: 'Tesouro', ir: 'reg', p: { indexador: 'selic_mais', taxa: 0, liquidez: 'diaria' } },
  { id: 'poupanca', nome: 'Poupança', ir: 'isento', p: { indexador: 'poupanca', taxa: 0, liquidez: 'diaria' } },
  { id: 'caixinha', nome: 'Caixinha', ir: 'reg', p: { indexador: 'cdi_pct', taxa: 100, liquidez: 'diaria' } },
  { id: 'fundo', nome: 'Fundo', ir: 'reg', p: { indexador: 'cdi_pct', taxa: 100, liquidez: 'diaria' } },
  { id: 'acoes', nome: 'Ações/FII', ir: '15', p: { indexador: 'estimado', taxa: 10, liquidez: 'diaria' } },
  { id: 'ouro', nome: 'Ouro', ir: '15', p: { indexador: 'estimado', taxa: 10, liquidez: 'diaria' } },
  { id: 'dinheiro', nome: 'Dinheiro', ir: 'isento', p: { indexador: 'parado', taxa: 0, liquidez: 'diaria' } },
  { id: 'bens', nome: 'Bens', ir: 'isento', p: { indexador: 'deprecia', taxa: 10, liquidez: 'diaria' } },
  { id: 'previdencia', nome: 'Previdência', ir: 'nao', p: { indexador: 'cdi_pct', taxa: 95, liquidez: 'vencimento' } },
  { id: 'outro', nome: 'Outro', ir: 'reg', p: { indexador: 'pre', taxa: 12, liquidez: 'vencimento' } },
];

const IDX = [
  { id: 'cdi_pct', nome: '% do CDI', suf: '% do CDI', ph: '100', taxa: true },
  { id: 'cdi_mais', nome: 'CDI +', pre: 'CDI +', suf: '% a.a.', ph: '1,5', taxa: true },
  { id: 'pre', nome: 'Prefixado', suf: '% a.a.', ph: '13,5', taxa: true },
  { id: 'ipca_mais', nome: 'IPCA +', pre: 'IPCA +', suf: '% a.a.', ph: '7', taxa: true },
  { id: 'selic_mais', nome: 'Selic +', pre: 'Selic +', suf: '% a.a.', ph: '0', taxa: true, zero: true },
  { id: 'poupanca', nome: 'Poupança' },
  { id: 'estimado', nome: 'Estimado', suf: '% a.a.', ph: '10', taxa: true },
  { id: 'parado', nome: 'Sem rendimento' },
  { id: 'deprecia', nome: 'Perde valor', oculto: true },
];
// perda de valor por ano dos bens, por categoria (as mesmas do InventarIA, e Veículos); muda em Configurações › Opções
const BENS_CATS = [['imoveis', 'Imóveis', 0], ['veiculos', 'Veículos', 15], ['eletronicos', 'Eletrônicos', 20], ['moveis', 'Móveis', 10], ['decoracao', 'Decoração e arte', 5],
  ['colecao', 'Colecionáveis', 0], ['cozinha', 'Cozinha e bar', 10], ['texteis', 'Tapetes e têxteis', 15], ['plantas', 'Plantas', 0], ['livros', 'Livros e jogos', 5],
  ['pets', 'Pets', 15], ['saude', 'Saúde', 10], ['vestuario', 'Roupas e calçados', 25], ['utilidades', 'Utilidades', 10], ['outros', 'Outros', 10]];
// As categorias dos bens são as do InventarIA (lá dá para renomear, criar e excluir), mais Imóveis e Veículos;
// sem o InventarIA, as de costume. Categoria nova começa perdendo 10% ao ano.
function catsBens() {
  const inv = S.bens && S.bens.ok && S.bens.todas && S.bens.todas.length ? S.bens.todas.map(c => [c.id, c.nome, c.taxa]) : null;
  if (!inv) return BENS_CATS;
  const extra = BENS_CATS.filter(([k]) => (k === 'imoveis' || k === 'veiculos') && !inv.some(c => c[0] === k));
  return [...extra, ...inv];
}
const nomeCatBem = k => (catsBens().find(c => c[0] === k) || BENS_CATS.find(c => c[0] === k) || [k, (S.bens && S.bens.categorias || []).find(c => c.id === k)?.nome || 'Outros'])[1];
function taxaBem(k) {
  const v = (S.d.ajustes.bens_taxas || {})[k];
  return v != null && v !== '' && !isNaN(+v) ? +v : ((BENS_CATS.find(c => c[0] === k) || [])[2] ?? 10);
}

const INDICES_PADRAO = { cdi: 13.65, selic: 13.75, ipca: 4.58, tr: 0.17, auto: true, fonte: 'padrao', atualizado_em: null, datas: {}, erro: null };
const AJUSTES_PADRAO = { tema: 'auto', cor: '#62B5FF', cor_dia: true, corrigir: true, sensores: false, sensores_v: 2, ia_entidade: '', ia_fotos: '', ia_pesquisa: '', voz_motor: '', bens: true, bens_taxas: {}, dicas_fora: [], integracao: true, ia: true, dicas: true, prever_dia: true,
  op_cdi: null, op_pre: null, op_ipca: null, op_aviso: false, op_para: [], op_hora: '10:00', op_dias: 1, op_simular: 10000,
  mes_fecha: 'ultimo', mes_dia: 10, mes_fixo: '', hora_on: false, hora_fixo: '', hora_valor: 0, hora_mes: 160, hora_aviso: false, hora_aviso_hora: '18:00', hora_aviso_dias: [1, 2, 3, 4, 5], hora_aviso_para: [], hora_folgas: [], en_cada: 0, en_aviso: false, en_para: [],
  ben_auto: false, ben_dias: 30, ben_hora: '10:00', ben_para: [], oportunidades: true, graficos_ordem: [], graficos_ocultos: [], agora_ordem: [], agora_ocultos: [], relatorio_ordem: [], relatorio_ocultos: [], backup_auto: true, avisos_vistos: [] };

/* ------------------------------------------------------------------ util */
const $ = (s, el = document) => el.querySelector(s);
const $$ = (s, el = document) => [...el.querySelectorAll(s)];
const esc = s => String(s ?? '').replace(/[&<>"']/g, c => ({ '&': '&amp;', '<': '&lt;', '>': '&gt;', '"': '&quot;', "'": '&#39;' }[c]));
const uid = () => Math.random().toString(36).slice(2, 9) + Date.now().toString(36).slice(-4);
const clone = o => structuredClone(o);
const corOk = c => (/^#[0-9a-f]{6}$/i.test(c || '') ? c : null);
const store = {
  get(k, d) { try { const v = localStorage.getItem('gerencia.' + k); return v == null ? d : JSON.parse(v); } catch (e) { return d; } },
  set(k, v) { try { localStorage.setItem('gerencia.' + k, JSON.stringify(v)); } catch (e) { /* sem armazenamento */ } },
};

const hoje = () => { const d = new Date(); d.setHours(0, 0, 0, 0); return d; };
const iso = d => `${d.getFullYear()}-${String(d.getMonth() + 1).padStart(2, '0')}-${String(d.getDate()).padStart(2, '0')}`;
const pData = s => { const m = /^(\d{4})-(\d{2})-(\d{2})/.exec(s || ''); return m ? new Date(+m[1], +m[2] - 1, +m[3]) : null; };
const diasEntre = (a, b) => Math.round((b - a) / 86400000);
const addMeses = (d, m) => { const x = new Date(d); x.setMonth(x.getMonth() + m); return x; };
const fData = d => d ? d.toLocaleDateString('pt-BR') : '';
const fDataC = d => d ? `${String(d.getDate()).padStart(2, '0')}/${String(d.getMonth() + 1).padStart(2, '0')}` : '';
const MESES = ['jan', 'fev', 'mar', 'abr', 'mai', 'jun', 'jul', 'ago', 'set', 'out', 'nov', 'dez'];
const fMesAno = d => `${MESES[d.getMonth()]}/${String(d.getFullYear()).slice(2)}`;

// de segunda a sexta, sem os feriados nacionais (1.165.0, os do feriado()); a mesma conta do calc.dias_uteis
function diasUteis(d0, d1) {
  if (!d0 || !d1 || d1 <= d0) return 0;
  const total = diasEntre(d0, d1);
  let n = Math.floor(total / 7) * 5;
  const wd = (d0.getDay() + 6) % 7; // segunda = 0
  for (let i = 1; i <= total % 7; i++) if ((wd + i) % 7 < 5) n++;
  for (let a = d0.getFullYear(); a <= d1.getFullYear(); a++)
    for (const s of Object.keys(feriadosDoAno(a))) { const f = pData(s); if (f && f > d0 && f <= d1 && f.getDay() > 0 && f.getDay() < 6) n--; }
  return n;
}

const NF2 = new Intl.NumberFormat('pt-BR', { minimumFractionDigits: 2, maximumFractionDigits: 2 });
const NF0 = new Intl.NumberFormat('pt-BR', { maximumFractionDigits: 0 });
const NFP = new Intl.NumberFormat('pt-BR', { maximumFractionDigits: 2 });
const NFC = new Intl.NumberFormat('pt-BR', { notation: 'compact', maximumFractionDigits: 1 });
const OC = '•••••';
// 1.142.0: o que arredonda para zero sai sem o sinal (o «R$ -0 por mês» dos Fixos)
const semMenosZero = (v, c) => Math.abs(v) < (c ? 0.005 : 0.5) ? 0 : v;
// 1.192.0: o «R$» preso ao número (o espaço que não quebra: ele não fica sozinho no fim da linha) e o negativo sempre com o sinal
// na frente, «−R$ 5» (o Caixa escrevia «R$ -5»), como o fmt_brl do calc.py
const RS = 'R$\u00a0', US = 'US$\u00a0';
// o brlFora não esconde: o preço de uma loja ou de um plano (não é da casa) e o que vai para os dados
const brlFora = (v, c = 2) => { const x = semMenosZero(v, c); return (x < 0 ? '−' : '') + RS + (c ? NF2 : NF0).format(Math.abs(x)); };
const brl = (v, c = 2) => S.oculto ? RS + OC : brlFora(v, c);
const numf = (v, c = 2) => S.oculto ? OC : (c ? NF2 : NF0).format(v);
const pct = v => NFP.format(v);
// fatias (categorias, divisão da carteira): sempre uma casa, para os números ficarem do mesmo tamanho
const NF1 = new Intl.NumberFormat('pt-BR', { minimumFractionDigits: 1, maximumFractionDigits: 1 });
const pct1 = v => NF1.format(v);
// 1.192.0: «Sobrou R$ 2.281» ou, no vermelho, «Faltou R$ 49.081»: a palavra diz o sinal, como no Fim do mês («Vai faltar»)
const sobrou = v => [semMenosZero(v, 0) < 0 ? 'Faltou' : 'Sobrou', brl(Math.abs(v), 0)];
// 1.192.0: os pedaços de uma linha com « · » no meio; na quebra, o ponto fica no fim da linha de cima
const junta = l => l.filter(Boolean).join('\u00a0· ').replace(/ · /g, '\u00a0· ');
// 1.192.0: «712» (sem centavos), «1,5 mil», «2,3 mi»: o compacto do graficos.py
const curto = v => { const a = Math.abs(v), t = NFC.format(a < 1000 ? Math.round(a) : a); return (v < 0 && t !== '0' ? '−' : '') + t; };
const compacto = v => S.oculto ? '•••' : curto(v);
// 1.188.0 (o dono, com o print da barra lateral: "faltou o R$ da moeda aqui"): o dinheiro curto com o R$
const brlLado = v => S.oculto ? '•••' : RS + curto(v);
// dinheiro digitado: "100.000", "100000", "1.234,56" ou "1234,5"
const numDinheiro = t => { const s = String(t ?? '').trim().replace(/[\sR$]/g, '').replace('−', '-'); if (!s) return NaN; return parseFloat(s.includes(',') ? s.replace(/\./g, '').replace(',', '.') : /^\d{1,3}(\.\d{3})+$/.test(s) ? s.replace(/\./g, '') : s); };
const parseNum = t => { const s = String(t ?? '').trim().replace(/\s/g, ''); if (!s) return NaN; return parseFloat(s.includes(',') ? s.replace(/\./g, '').replace(',', '.') : s); };
const plural = (n, s, p) => `${n} ${n === 1 ? s : p}`;

/* ------------------------------------------------------------------ ícones */
const P = {
  plane: '<path d="M17.8 19.2 16 11l3.5-3.5C21 6 21.5 4 21 3c-1-.5-3 0-4.5 1.5L13 8 4.8 6.2c-.5-.1-.9.1-1.1.5l-.3.5c-.2.5-.1 1 .3 1.3L9 12l-2 3H4l-1 1 3 2 2 3 1-1v-3l3-2 3.5 5.3c.3.4.8.5 1.3.3l.5-.2c.4-.3.6-.7.5-1.2z"/>',
  gift: '<rect x="3" y="8" width="18" height="4" rx="1"/><path d="M12 8v13"/><path d="M19 12v7a2 2 0 0 1-2 2H7a2 2 0 0 1-2-2v-7"/><path d="M7.5 8a2.5 2.5 0 0 1 0-5C10 3 12 8 12 8s2-5 4.5-5a2.5 2.5 0 0 1 0 5"/>',
  target: '<circle cx="12" cy="12" r="9"/><circle cx="12" cy="12" r="5"/><circle cx="12" cy="12" r="1.4"/>',
  'mic': '<path d="M12 2a3 3 0 0 0-3 3v7a3 3 0 0 0 6 0V5a3 3 0 0 0-3-3Z"/><path d="M19 10v2a7 7 0 0 1-14 0v-2"/><line x1="12" x2="12" y1="19" y2="22"/>',
  'smartphone': '<rect width="14" height="20" x="5" y="2" rx="2" ry="2"/><path d="M12 18h.01"/>',
  // 1.192.0: os desenhos combinados dos 8 apps (a tabela dos ícones do PADROES.md)
  'panel-left-close': '<rect width="18" height="18" x="3" y="3" rx="2"/><path d="M9 3v18"/><path d="m16 15-3-3 3-3"/>',
  'panel-left-open': '<rect width="18" height="18" x="3" y="3" rx="2"/><path d="M9 3v18"/><path d="m14 9 3 3-3 3"/>',
  'clipboard-list': '<rect width="8" height="4" x="8" y="2" rx="1" ry="1"/><path d="M16 4h2a2 2 0 0 1 2 2v14a2 2 0 0 1-2 2H6a2 2 0 0 1-2-2V6a2 2 0 0 1 2-2h2"/><path d="M12 11h4"/><path d="M12 16h4"/><path d="M8 11h.01"/><path d="M8 16h.01"/>',
  'gauge': '<path d="m12 14 4-4"/><path d="M3.34 19a10 10 0 1 1 17.32 0"/>',
  'activity': '<path d="M22 12h-2.48a2 2 0 0 0-1.93 1.46l-2.35 8.36a.25.25 0 0 1-.48 0L9.24 2.18a.25.25 0 0 0-.48 0l-2.35 8.36A2 2 0 0 1 4.49 12H2"/>',
  'tag': '<path d="M12.586 2.586A2 2 0 0 0 11.172 2H4a2 2 0 0 0-2 2v7.172a2 2 0 0 0 .586 1.414l8.704 8.704a2.426 2.426 0 0 0 3.42 0l6.58-6.58a2.426 2.426 0 0 0 0-3.42z"/><circle cx="7.5" cy="7.5" r=".5" fill="currentColor"/>',
  // 1.199.0: o Novidades da versão (o Sobre) e o Criar backup sozinho (Dados)
  megaphone: '<path d="m3 11 18-5v12L3 14v-3z"/><path d="M11.6 16.8a3 3 0 1 1-5.8-1.6"/>',
  'calendar-clock': '<path d="M16 14v2.2l1.6 1"/><path d="M16 2v3"/><path d="M21 7.338V5a2 2 0 00-2-2H5a2 2 0 00-2 2v14a2 2 0 002 2h2.338"/><path d="M3 9h5.859"/><path d="M8 2v3"/><circle cx="16" cy="16" r="6"/>',
  'contrast': '<circle cx="12" cy="12" r="10"/><path d="M12 18a6 6 0 0 0 0-12v12z"/>',
  'palette': '<path d="M12 22a1 1 0 0 1 0-20 10 9 0 0 1 10 9 5 5 0 0 1-5 5h-2.25a1.75 1.75 0 0 0-1.4 2.8l.3.4a1.75 1.75 0 0 1-1.4 2.8z"/><circle cx="13.5" cy="6.5" r=".5" fill="currentColor"/><circle cx="17.5" cy="10.5" r=".5" fill="currentColor"/><circle cx="6.5" cy="12.5" r=".5" fill="currentColor"/><circle cx="8.5" cy="7.5" r=".5" fill="currentColor"/>',
  'blocks': '<path d="M10 22V7a1 1 0 0 0-1-1H4a2 2 0 0 0-2 2v12a2 2 0 0 0 2 2h12a2 2 0 0 0 2-2v-5a1 1 0 0 0-1-1H2"/><rect x="14" y="2" width="8" height="8" rx="1"/>',
  'toggle-right': '<circle cx="15" cy="12" r="3"/><rect width="20" height="14" x="2" y="5" rx="7"/>',
  flag: '<path d="M4 22V4a1 1 0 0 1 .4-.8A6 6 0 0 1 8 2c3 0 5 2 7.333 2q2 0 3.067-.8A1 1 0 0 1 20 4v10a1 1 0 0 1-.4.8A6 6 0 0 1 16 16c-3 0-5-2-8-2a6 6 0 0 0-4 1.528"/>',
  'archive-restore': '<rect width="20" height="5" x="2" y="3" rx="1"/><path d="M4 8v11a2 2 0 0 0 2 2h2"/><path d="M20 8v11a2 2 0 0 1-2 2h-2"/><path d="m9 15 3-3 3 3"/><path d="M12 12v9"/>',
  'sheet': '<rect width="18" height="18" x="3" y="3" rx="2" ry="2"/><line x1="3" x2="21" y1="9" y2="9"/><line x1="3" x2="21" y1="15" y2="15"/><line x1="9" x2="9" y1="9" y2="21"/><line x1="15" x2="15" y1="9" y2="21"/>',
  'braces': '<path d="M8 3H7a2 2 0 0 0-2 2v5a2 2 0 0 1-2 2 2 2 0 0 1 2 2v5c0 1.1.9 2 2 2h1"/><path d="M16 21h1a2 2 0 0 0 2-2v-5c0-1.1.9-2 2-2a2 2 0 0 1-2-2V5a2 2 0 0 0-2-2h-1"/>',
  'database': '<ellipse cx="12" cy="5" rx="9" ry="3"/><path d="M3 5V19A9 3 0 0 0 21 19V5"/><path d="M3 12A9 3 0 0 0 21 12"/>',
  'clipboard-paste': '<path d="M15 2H9a1 1 0 0 0-1 1v2c0 .6.4 1 1 1h6c.6 0 1-.4 1-1V3c0-.6-.4-1-1-1Z"/><path d="M8 4H6a2 2 0 0 0-2 2v14a2 2 0 0 0 2 2h12a2 2 0 0 0 2-2"/><path d="M16 4h2a2 2 0 0 1 2 2v2"/><path d="M11 14h10"/><path d="m17 10 4 4-4 4"/>',
  'chart-column': '<path d="M3 3v16a2 2 0 0 0 2 2h16"/><path d="M18 17V9"/><path d="M13 17V5"/><path d="M8 17v-3"/>',
  'layers': '<path d="M12.83 2.18a2 2 0 0 0-1.66 0L2.6 6.08a1 1 0 0 0 0 1.83l8.58 3.91a2 2 0 0 0 1.66 0l8.58-3.9a1 1 0 0 0 0-1.83z"/><path d="M2 12a1 1 0 0 0 .58.91l8.6 3.91a2 2 0 0 0 1.65 0l8.58-3.9A1 1 0 0 0 22 12"/><path d="M2 17a1 1 0 0 0 .58.91l8.6 3.91a2 2 0 0 0 1.65 0l8.58-3.9A1 1 0 0 0 22 17"/>',
  'receipt': '<path d="M12 17V7"/><path d="M16 8h-6a2 2 0 0 0 0 4h4a2 2 0 0 1 0 4H8"/><path d="M4 3a1 1 0 0 1 1-1 1.3 1.3 0 0 1 .7.2l.933.6a1.3 1.3 0 0 0 1.4 0l.934-.6a1.3 1.3 0 0 1 1.4 0l.933.6a1.3 1.3 0 0 0 1.4 0l.933-.6a1.3 1.3 0 0 1 1.4 0l.934.6a1.3 1.3 0 0 0 1.4 0l.933-.6A1.3 1.3 0 0 1 19 2a1 1 0 0 1 1 1v18a1 1 0 0 1-1 1 1.3 1.3 0 0 1-.7-.2l-.933-.6a1.3 1.3 0 0 0-1.4 0l-.934.6a1.3 1.3 0 0 1-1.4 0l-.933-.6a1.3 1.3 0 0 0-1.4 0l-.933.6a1.3 1.3 0 0 1-1.4 0l-.934-.6a1.3 1.3 0 0 0-1.4 0l-.933.6a1.3 1.3 0 0 1-.7.2 1 1 0 0 1-1-1z"/>',
  home: '<path d="M3 10.5 12 3l9 7.5"/><path d="M5 9.5V20h5v-6h4v6h5V9.5"/>',
  wallet: '<path d="M4 7h14a2 2 0 0 1 2 2v9a2 2 0 0 1-2 2H5a1 1 0 0 1-1-1V7Z"/><path d="M4 7V6a2 2 0 0 1 2-2h10"/><circle cx="16" cy="13.5" r="1.3" fill="currentColor" stroke="none"/>',
  plus: '<path d="M12 5v14M5 12h14"/>',
  chart: '<path d="M4 19h16"/><path d="m5 15 4-5 4 3 6-7"/>',
  sliders: '<path d="M4 7h10M18 7h2M4 17h4M12 17h8"/><circle cx="16" cy="7" r="2"/><circle cx="10" cy="17" r="2"/>',
  // 1.172.0: a Ordem dos cartões dos Gráficos (os desenhos do ResolvIA e do CorrerIA)
  'grip-vertical': '<circle cx="9" cy="12" r="1"/><circle cx="9" cy="5" r="1"/><circle cx="9" cy="19" r="1"/><circle cx="15" cy="12" r="1"/><circle cx="15" cy="5" r="1"/><circle cx="15" cy="19" r="1"/>',
  'sliders-horizontal': '<line x1="21" x2="14" y1="4" y2="4"/><line x1="10" x2="3" y1="4" y2="4"/><line x1="21" x2="12" y1="12" y2="12"/><line x1="8" x2="3" y1="12" y2="12"/><line x1="21" x2="16" y1="20" y2="20"/><line x1="12" x2="3" y1="20" y2="20"/><line x1="14" x2="14" y1="2" y2="6"/><line x1="8" x2="8" y1="10" y2="14"/><line x1="16" x2="16" y1="18" y2="22"/>',
  'rotate-ccw': '<path d="M3 12a9 9 0 1 0 9-9 9.75 9.75 0 0 0-6.74 2.74L3 8"/><path d="M3 3v5h5"/>',
  // Mais (três pontos, como no InventarIA)
  dots: '<circle cx="5" cy="12" r="1.5" fill="currentColor"/><circle cx="12" cy="12" r="1.5" fill="currentColor"/><circle cx="19" cy="12" r="1.5" fill="currentColor"/>',
  search: '<circle cx="11" cy="11" r="7"/><path d="m20 20-3.5-3.5"/>',
  eye: '<path d="M2 12s3.5-7 10-7 10 7 10 7-3.5 7-10 7S2 12 2 12Z"/><circle cx="12" cy="12" r="3"/>',
  eyeOff: '<path d="M3 3l18 18"/><path d="M10.6 5.1A10.5 10.5 0 0 1 12 5c6.5 0 10 7 10 7a17 17 0 0 1-3 3.9"/><path d="M6.6 6.6C3.7 8.4 2 12 2 12s3.5 7 10 7a9.8 9.8 0 0 0 5.4-1.6"/><path d="M9.9 9.9a3 3 0 0 0 4.2 4.2"/>',
  chev: '<path d="m9 6 6 6-6 6"/>',
  back: '<path d="m15 6-6 6 6 6"/>',
  x: '<path d="M6 6l12 12M18 6 6 18"/>',
  user: '<circle cx="12" cy="8" r="4"/><path d="M4 21a8 8 0 0 1 16 0"/>',
  users: '<circle cx="9" cy="8" r="3.5"/><path d="M2.5 20a6.5 6.5 0 0 1 13 0"/><path d="M16 4.5a3.5 3.5 0 0 1 0 7M18 14.5a6.5 6.5 0 0 1 3.5 5.5"/>',
  clock: '<circle cx="12" cy="12" r="9"/><path d="M12 7v5l3 2"/>',
  bank: '<path d="M3 9.5 12 4l9 5.5"/><path d="M5 10v8M9.5 10v8M14.5 10v8M19 10v8M3 20h18"/>',
  refresh: '<path d="M20 11a8 8 0 1 0-2.3 5.7"/><path d="M20 4v7h-7"/>',
  download: '<path d="M12 15V3"/><path d="M21 15v4a2 2 0 0 1-2 2H5a2 2 0 0 1-2-2v-4"/><path d="m7 10 5 5 5-5"/>',
  upload: '<path d="M12 3v12"/><path d="m17 8-5-5-5 5"/><path d="M21 15v4a2 2 0 0 1-2 2H5a2 2 0 0 1-2-2v-4"/>',
  file: '<path d="M14 3H6v18h12V7l-4-4Z"/><path d="M14 3v4h4M9 12h6M9 16h6"/>',
  clip: '<path d="m21.4 11.1-9.2 9.2a6 6 0 0 1-8.5-8.5l8.6-8.6a4 4 0 1 1 5.7 5.7l-8.6 8.6a2 2 0 0 1-2.8-2.8l8-8"/>',
  archive: '<rect x="3" y="4" width="18" height="5" rx="1.5"/><path d="M5 9v10h14V9M10 13h4"/>',
  trash: '<path d="M4 7h16M10 11v6M14 11v6M6 7l1 13h10l1-13M9 7V4h6v3"/>',
  copy: '<rect x="8" y="8" width="12" height="12" rx="2"/><path d="M16 8V5a1 1 0 0 0-1-1H5a1 1 0 0 0-1 1v10a1 1 0 0 0 1 1h3"/>',
  sun: '<circle cx="12" cy="12" r="4"/><path d="M12 2v2M12 20v2M4.9 4.9l1.4 1.4M17.7 17.7l1.4 1.4M2 12h2M20 12h2M4.9 19.1l1.4-1.4M17.7 6.3l1.4-1.4"/>',
  moon: '<path d="M20 14.5A8 8 0 1 1 9.5 4a6.5 6.5 0 0 0 10.5 10.5Z"/>',
  auto: '<circle cx="12" cy="12" r="8"/><path d="M12 4a8 8 0 0 1 0 16Z" fill="currentColor" stroke="none"/>',
  check: '<path d="m5 12.5 4.5 4.5L19 7.5"/>',
  swap: '<path d="M4 8h15l-4-4M20 16H5l4 4"/>',
  lock: '<rect x="5" y="11" width="14" height="10" rx="2"/><path d="M8 11V8a4 4 0 0 1 8 0v3"/>',
  mail: '<rect x="3" y="5" width="18" height="14" rx="2"/><path d="m3.5 7 8.5 6 8.5-6"/>',
  sofa: '<path d="M5 10V7a2 2 0 0 1 2-2h10a2 2 0 0 1 2 2v3"/><path d="M3 18v-6a2 2 0 0 1 4 0v2h10v-2a2 2 0 0 1 4 0v6z"/><path d="M5 18v2M19 18v2"/>',
  alert: '<path d="M12 4 2.5 20h19L12 4Z"/><path d="M12 10v4M12 17h.01"/>',
  trend: '<path d="m3 17 6-6 4 4 8-8"/><path d="M15 7h6v6"/>',
  trendDown: '<path d="m3 7 6 6 4-4 8 8"/><path d="M15 17h6v-6"/>',
  calendar: '<rect x="3.5" y="5" width="17" height="15" rx="2"/><path d="M3.5 10h17M8 3v4M16 3v4"/>',
  percent: '<path d="M19 5 5 19"/><circle cx="7" cy="7" r="2.5"/><circle cx="17" cy="17" r="2.5"/>',
  edit: '<path d="M4 20h4L19 9l-4-4L4 16v4Z"/>',
  fluxo: '<path d="M7 20V5M3 9l4-4 4 4"/><path d="M17 4v15M13 15l4 4 4-4"/>',
  card: '<rect x="3" y="5" width="18" height="14" rx="2.5"/><path d="M3 10h18M7 15h4"/>',
  camera: '<path d="M4 8h3l2-3h6l2 3h3v11H4z"/><circle cx="12" cy="13" r="3.5"/>',
  scan: '<path d="M3 7V5a2 2 0 0 1 2-2h2"/><path d="M17 3h2a2 2 0 0 1 2 2v2"/><path d="M21 17v2a2 2 0 0 1-2 2h-2"/><path d="M7 21H5a2 2 0 0 1-2-2v-2"/><path d="M7 8h8"/><path d="M7 12h10"/><path d="M7 16h6"/>',
  image: '<rect width="18" height="18" x="3" y="3" rx="2"/><circle cx="9" cy="9" r="2"/><path d="m21 15-3.1-3.1a2 2 0 0 0-2.8 0L6 21"/>',
  zap: '<path d="M13 2 4 14h7l-1 8 9-12h-7z"/>',
  ia: '<path d="M12 3l1.8 4.7 4.7 1.8-4.7 1.8L12 16l-1.8-4.7-4.7-1.8 4.7-1.8z"/><path d="M19 15l.8 2.2 2.2.8-2.2.8L19 21l-.8-2.2-2.2-.8 2.2-.8z"/>',
  repeat: '<path d="M17 2l3 3-3 3"/><path d="M4 11V9a4 4 0 0 1 4-4h12"/><path d="M7 22l-3-3 3-3"/><path d="M20 13v2a4 4 0 0 1-4 4H4"/>',
  minus: '<path d="M5 12h14"/>',
  chevL: '<path d="m15 6-6 6 6 6"/>',
  // 1.105.1 (o PADROES.md, o alto das telas): o balão redondo dos outros apps (message-circle), sem os pontinhos
  chat: '<path d="M2.992 16.342a2 2 0 0 1 .094 1.167l-1.065 3.29a1 1 0 0 0 1.236 1.168l3.413-.998a2 2 0 0 1 1.099.092 10 10 0 1 0-4.777-4.719"/>',
  send: '<path d="m22 2-7 20-4-9-9-4 20-7Z"/><path d="M22 2 11 13"/>',  // 1.192.0: o avião de papel dos outros apps (era uma seta)
  // Mais › Sobre (Lucide, como no CronologIA)
  info: '<circle cx="12" cy="12" r="10"/><path d="M12 16v-4"/><path d="M12 8h.01"/>',
  coffee: '<path d="M10 2v2"/><path d="M14 2v2"/><path d="M6 2v2"/><path d="M16 8a1 1 0 0 1 1 1v8a4 4 0 0 1-4 4H7a4 4 0 0 1-4-4V9a1 1 0 0 1 1-1h14a4 4 0 1 1 0 8h-1"/>', // 1.189.0: a Pausa das horas
  hourglass: '<path d="M5 22h14"/><path d="M5 2h14"/><path d="M17 22v-4.172a2 2 0 0 0-.586-1.414L12 12l-4.414 4.414A2 2 0 0 0 7 17.828V22"/><path d="M7 2v4.172a2 2 0 0 0 .586 1.414L12 12l4.414-4.414A2 2 0 0 0 17 6.172V2"/>',
  'calendar-days': '<path d="M8 2v3"/><path d="M16 2v3"/><rect x="3" y="3" width="18" height="18" rx="2"/><path d="M3 9h18"/><path d="M8 13h.01"/><path d="M12 13h.01"/><path d="M16 13h.01"/><path d="M8 17h.01"/><path d="M12 17h.01"/><path d="M16 17h.01"/>',
  'list-checks': '<path d="M13 5h8"/><path d="M13 12h8"/><path d="M13 19h8"/><path d="m3 17 2 2 4-4"/><path d="m3 7 2 2 4-4"/>',
  package: '<path d="M11 21.73a2 2 0 0 0 2 0l7-4A2 2 0 0 0 21 16V8a2 2 0 0 0-1-1.73l-7-4a2 2 0 0 0-2 0l-7 4A2 2 0 0 0 3 8v8a2 2 0 0 0 1 1.73z"/><path d="M12 22V12"/><path d="M3.29 7 12 12l8.71-5"/><path d="m7.5 4.27 9 5.15"/>',
  clapperboard: '<path d="M20.2 6 3 11l-.9-2.4c-.3-1.1.3-2.2 1.3-2.5l13.5-4c1.1-.3 2.2.3 2.5 1.3Z"/><path d="m6.2 5.3 3.1 3.9"/><path d="m12.4 3.4 3.1 4"/><path d="M3 11h18v8a2 2 0 0 1-2 2H5a2 2 0 0 1-2-2Z"/>',
  'book-open': '<path d="M12 7v14"/><path d="M3 18a1 1 0 0 1-1-1V4a1 1 0 0 1 1-1h5a4 4 0 0 1 4 4 4 4 0 0 1 4-4h5a1 1 0 0 1 1 1v13a1 1 0 0 1-1 1h-6a3 3 0 0 0-3 3 3 3 0 0 0-3-3z"/>',
  table: '<path d="M12 3v18"/><rect width="18" height="18" x="3" y="3" rx="2"/><path d="M3 9h18"/><path d="M3 15h18"/>',
  'external-link': '<path d="M15 3h6v6"/><path d="M10 14 21 3"/><path d="M18 13v6a2 2 0 0 1-2 2H5a2 2 0 0 1-2-2V8a2 2 0 0 1 2-2h6"/>',
};
const ic = (n, c = 'ic') => `<svg class="${c}" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="1.9" stroke-linecap="round" stroke-linejoin="round" aria-hidden="true">${P[n] || ''}</svg>`;

/* ------------------------------------------------------------------ campo de data */
// O campo de data da família (o modelo é o Prazo do ResolvIA): atalhos em botões (Hoje, Amanhã, Sábado, Próx. semana;
// Hoje e Ontem numa data que não passa de hoje) e Outra data, que abre o mês ali embaixo, na própria janela (nada da
// janela de data do celular). ‹ e › trocam o mês; tocar no nome do mês mostra os meses do ano (para um vencimento longe).
// O valor fica num campo escondido com o mesmo data-* de antes (data-lf="data", data-f="vencimento"...): escolher
// muda o valor e manda o "input", e quem cuidava do campo continua cuidando.
//   campoData(id, rotulo, valor, liga, { tipo: 'futuro'|'passado'|'livre'|'longe', min, max, opcional, ajuda })
const DC = {}; // por id: as opções do campo e o mês aberto ({mes: 'AAAA-MM', meses: true} ou nada)
const DIAS_INI = ['D', 'S', 'T', 'Q', 'Q', 'S', 'S'];
const DIAS_LONGOS = ['domingo', 'segunda', 'terça', 'quarta', 'quinta', 'sexta', 'sábado'];
const addDias = (d, n) => { const x = new Date(d); x.setDate(x.getDate() + n); return x; };
// os atalhos de cada tipo de data (os que passam do mínimo ou do máximo ficam de fora)
function atalhosData(tipo, h = hoje()) {
  if (tipo === 'passado') return [['Hoje', iso(h)], ['Ontem', iso(addDias(h, -1))]];
  if (tipo === 'livre') return [['Hoje', iso(h)], ['Ontem', iso(addDias(h, -1))], ['Amanhã', iso(addDias(h, 1))]];
  // 1.192.0: o vencimento de um investimento, a validade de um benefício e as milhas que vencem: daqui a meses ou anos
  if (tipo === 'longe') return [['6 meses', 6], ['1 ano', 12], ['2 anos', 24]].map(([t, n]) => [t, iso(maisMesesD(h, n))]);
  const dow = h.getDay(), sab = (6 - dow + 7) % 7 || 7, seg = (1 - dow + 7) % 7 || 7;
  const r = [['Hoje', iso(h)], ['Amanhã', iso(addDias(h, 1))]];
  if (sab > 1) r.push(['Sábado', iso(addDias(h, sab))]);
  if (seg > 1) r.push(['Próx. semana', iso(addDias(h, seg))]);
  return r;
}
// "9 dez" (com o ano quando não é o deste ano): o texto do Outra data com uma data escolhida
function dataCurta(s, h = hoje()) {
  const d = pData(s);
  return d ? `${d.getDate()} ${MESES[d.getMonth()]}${d.getFullYear() !== h.getFullYear() ? ' ' + d.getFullYear() : ''}` : '';
}
const mesDe = s => (/^\d{4}-\d{2}/.test(s || '') ? s.slice(0, 7) : iso(hoje()).slice(0, 7));
function mudaMes(ym, n) { const [y, m] = ym.split('-').map(Number), d = new Date(y, m - 1 + n, 1); return iso(d).slice(0, 7); }
function campoData(id, rotulo, valor, liga, op = {}) {
  const o = DC[id] = Object.assign(DC[id] && DC[id].liga === liga ? { mes: DC[id].mes, meses: DC[id].meses } : {}, { rotulo, liga, tipo: op.tipo || 'futuro', min: op.min || '', max: op.max || '', opcional: !!op.opcional, ajuda: op.ajuda || '' });
  // op.dobra (1.74.1): fecha pelo título, como os outros campos; fechado, a data (ou Sem data) ao lado
  const dobra = op.dobra ? ` dobra-c" data-dobra="${op.dobra}` : '', val = op.dobra ? `<span class="fl-val">· ${/^\d{4}-\d{2}-\d{2}$/.test(valor || '') ? dataCurta(valor) : 'Sem data'}</span>` : '';
  return `<div class="campo dc${dobra}" data-dc="${id}"><div class="lbl" id="${id}-l">${rotulo}${val}</div>${dcCorpo(id, valor)}</div>`;
}
function dcCorpo(id, valor) {
  const o = DC[id], v = /^\d{4}-\d{2}-\d{2}$/.test(valor || '') ? valor : '';
  const dentro = x => (!o.min || x >= o.min) && (!o.max || x <= o.max);
  const at = atalhosData(o.tipo).filter(([, x]) => dentro(x)), rapido = at.some(([, x]) => x === v);
  const outra = v && !rapido;
  return `<input type="hidden" id="${id}" ${o.liga} data-dcv value="${esc(v)}">
    <div class="chips dc-ch" role="group" aria-labelledby="${id}-l">${at.map(([t, x]) => `<button type="button" class="chip${x === v ? ' on' : ''}" aria-pressed="${x === v}" data-a="dc" data-id="${id}" data-v="${x}">${ic('calendar-days', 'ic-s')}${t}</button>`).join('')}
      <button type="button" class="chip dc-outra${outra ? ' on' : ''}" aria-pressed="${outra}" aria-expanded="${!!o.mes}" data-a="dc-cal" data-id="${id}">${ic('calendar', 'ic-s')}<span>${outra ? dataCurta(v) : 'Outra data'}</span></button>
      ${o.opcional && v ? `<button type="button" class="chip" data-a="dc" data-id="${id}" data-v="">${ic('x', 'ic-s')}<span>Sem data</span></button>` : ''}</div>
    ${o.mes ? dcMes(id, v) : ''}${o.ajuda ? `<div class="ajuda">${o.ajuda}</div>` : ''}`;
}
// o mês (ou, tocando no nome, os meses do ano): domingo primeiro, como nos calendários do Brasil
function dcMes(id, v) {
  const o = DC[id], [y, m] = o.mes.split('-').map(Number), hj = iso(hoje());
  const dentro = x => (!o.min || x >= o.min) && (!o.max || x <= o.max);
  const nav = (n, txt, pode) => `<button type="button" class="icbtn cal-nav" data-a="dc-mes" data-id="${id}" data-v="${n}" aria-label="${txt}"${pode ? '' : ' disabled'}>${ic(n < 0 ? 'chevL' : 'chev')}</button>`;
  if (o.meses) {
    const ok = k => (!o.max || `${y}-${String(k + 1).padStart(2, '0')}-01` <= o.max) && (!o.min || iso(new Date(y, k + 1, 0)) >= o.min);
    return `<div class="cal" role="group" aria-label="Escolher o mês">
      <div class="cal-cab">${nav(-12, 'Ano anterior', !o.min || +o.min.slice(0, 4) < y)}<button type="button" class="cal-tit" data-a="dc-meses" data-id="${id}" aria-label="Voltar aos dias">${y}</button>${nav(12, 'Próximo ano', !o.max || +o.max.slice(0, 4) > y)}</div>
      <div class="cal-meses">${MESES.map((t, k) => { const ym = `${y}-${String(k + 1).padStart(2, '0')}`; return `<button type="button" class="cal-m${ym === mesDe(v) && v ? ' on' : ''}${ym === hj.slice(0, 7) ? ' hoje' : ''}" data-a="dc-ir" data-id="${id}" data-v="${ym}"${ok(k) ? '' : ' disabled'}>${t}</button>`; }).join('')}</div></div>`;
  }
  const prim = new Date(y, m - 1, 1), dias = new Date(y, m, 0).getDate(), cels = [];
  for (let i = 0; i < prim.getDay(); i++) cels.push('<span></span>');
  for (let d = 1; d <= dias; d++) {
    const x = `${o.mes}-${String(d).padStart(2, '0')}`, dt = new Date(y, m - 1, d);
    cels.push(`<button type="button" class="cal-d${x === v ? ' on' : ''}${x === hj ? ' hoje' : ''}" data-a="dc" data-id="${id}" data-v="${x}" aria-pressed="${x === v}"${x === hj ? ' aria-current="date"' : ''} aria-label="${DIAS_LONGOS[dt.getDay()]}, ${d} de ${MESES_LONGOS[m - 1]} de ${y}"${dentro(x) ? '' : ' disabled'}>${d}</button>`);
  }
  const antes = iso(addDias(prim, -1)), depois = iso(new Date(y, m, 1));
  return `<div class="cal" role="group" aria-label="Escolher a data">
    <div class="cal-cab">${nav(-1, 'Mês anterior', !o.min || antes >= o.min)}<button type="button" class="cal-tit" data-a="dc-meses" data-id="${id}" aria-live="polite" aria-label="${MESES_LONGOS[m - 1]} de ${y}: escolher o mês">${MESES_LONGOS[m - 1][0].toUpperCase() + MESES_LONGOS[m - 1].slice(1)} de ${y}</button>${nav(1, 'Próximo mês', !o.max || depois <= o.max)}</div>
    <div class="cal-grade">${DIAS_INI.map(t => `<span class="cal-s" aria-hidden="true">${t}</span>`).join('')}${cels.join('')}</div></div>`;
}
// redesenha só o campo (o resto da janela fica como está)
function dcPintar(id) {
  const box = document.querySelector(`[data-dc="${id}"]`), inp = document.getElementById(id);
  if (!box || !DC[id]) return;
  const tinha = box.contains(document.activeElement);
  const lbl = box.querySelector(':scope > .lbl');
  box.replaceChildren();
  if (lbl) box.appendChild(lbl);
  box.insertAdjacentHTML('beforeend', dcCorpo(id, inp ? inp.value : ''));
  if (tinha) dcFoco(id);
}
// o foco fica no campo de data depois de redesenhar: no dia escolhido do mês aberto, ou no botão escolhido
function dcFoco(id) {
  const b = document.querySelector(`[data-dc="${id}"] .cal-d.on, [data-dc="${id}"] .cal-m.on, [data-dc="${id}"] .cal-tit, [data-dc="${id}"] .chip.on`) || document.querySelector(`[data-dc="${id}"] .dc-outra`);
  if (b) b.focus({ preventScroll: true });
}
// escolher uma data: o valor vai para o campo escondido (o "input" de sempre) e o mês fecha
function dcEscolher(id, v) {
  const inp = document.getElementById(id);
  if (!inp || !DC[id]) return;
  DC[id].mes = null; DC[id].meses = false;
  inp.value = v;
  inp.dispatchEvent(new Event('input', { bubbles: true }));
  dcPintar(id);
}
function dcAcao(a, id, v) {
  const o = DC[id], inp = document.getElementById(id);
  if (!o) return;
  if (a === 'dc') return dcEscolher(id, v);
  if (a === 'dc-cal') { o.mes = o.mes ? null : mesDe(inp && inp.value || (o.min > iso(hoje()) ? o.min : o.max && o.max < iso(hoje()) ? o.max : '')); o.meses = false; }
  else if (a === 'dc-mes') o.mes = mudaMes(o.mes, +v);
  else if (a === 'dc-meses') o.meses = !o.meses;
  else if (a === 'dc-ir') { o.mes = v; o.meses = false; }
  dcPintar(id);
  if (a === 'dc-cal' && o.mes) { const c = document.querySelector(`[data-dc="${id}"] .cal`); if (c && c.scrollIntoView) c.scrollIntoView({ block: 'nearest', behavior: 'smooth' }); }
}

/* ------------------------------------------------------------------ estado */
// Até a 1.25, Mais era em abas (maisAba). Agora Mais é um menu: Bancos, Caixa e Invest viraram telas (maisTela) e as
// outras abas ficaram em Configurações. Quem abre o app atualizado volta no mesmo lugar, já no caminho novo.
function uiGuardada() {
  const u = store.get('ui', {});
  if (u && typeof u === 'object' && u.maisTela === undefined && u.maisAba) {
    const tela = ['bancos', 'caixa', 'invest'].includes(u.maisAba) ? u.maisAba : 'config';
    u.maisTela = u.tab === 'mais' ? tela : '';
    if (tela !== 'config') u.maisAba = 'integracoes';
  }
  return u;
}
const S = {
  d: null,
  usuario: null,
  oculto: store.get('oculto', false),
  ui: Object.assign({
    tab: 'inicio', filtro: 'todos', pessoa: null, banco: null, busca: '', buscaAberta: false, cxBusca: '', agoraBusca: '',
    gAnos: 5, gIR: false, gSemBens: false, gAgrup: 'banco', gSel: null, gVenc: '', gVencSel: null,
    cxModo: 'lista', cxMes: null, cxFiltro: 'tudo', cxPeriodo: 'meio', cxAtras: 24, cxFrente: 0, cxSel: null, faturaAberta: null,
    catPer: 'mes', catMes: null,  // 1.174.0: o período das Categorias (o Mês atual de início)
    maisTela: '', maisAba: 'integracoes',
  }, uiGuardada(), { gIR: false, gSemBens: false }), // Descontar IR e Ocultar bens começam desligados toda vez
  ia: null,
  dicas: null,
  bens: null,
};
// 1.121.0: a janela do CorrerIA abre com o que a tela diria de início (o Agora) e não muda a tela guardada do app
if (JANELA) Object.assign(S.ui, { tab: 'inicio', maisTela: '' });
const salvarUI = () => {
  if (JANELA) return;
  const { tab, filtro, gAnos, gAgrup, gVenc, cxModo, cxFiltro, cxPeriodo, cxAtras, cxFrente, catPer, catMes, maisTela, maisAba } = S.ui;
  store.set('ui', { tab, filtro, gAnos, gAgrup, gVenc, cxModo, cxFiltro, cxPeriodo, cxAtras, cxFrente, catPer, catMes, maisTela, maisAba });
};

// 1.157.0 (o dono: "ela deve ser fixa (ou seja, não posso eliminar ou alterar o nome da salário)"): o Salário sempre existe,
// com esse nome (o calc.salario_fixo do servidor); só a cor muda, e os Descontos na fonte são só dele
const SALARIO = 'c-salario';
function salarioFixo(cats) {
  const s = cats.find(c => c && c.id === SALARIO);
  if (s) Object.assign(s, { nome: 'Salário', tipo: 'receita' });
  else { const k = cats.findIndex(c => c && c.tipo === 'receita'); cats.splice(k < 0 ? cats.length : k, 0, clone(CATEGORIAS_PADRAO.find(c => c.id === SALARIO))); }
  return cats;
}
// 1.192.0: os dias marcados com Não trabalhei (o limpar_folgas do horas.py) e os avisos já vistos (o normalizar do server.py)
const limparFolgas = v => [...new Set((Array.isArray(v) ? v : []).filter(x => typeof x === 'string' && /^\d{4}-\d{2}-\d{2}$/.test(x) && iso(pData(x)) === x))].sort().slice(-400);
const limparVistos = v => [...new Set((Array.isArray(v) ? v : []).filter(x => typeof x === 'string' && x && x.length <= 160))].slice(-100);
function normalizar(d) {
  d = d || {};
  const lista = v => Array.isArray(v) ? v : [];
  const ajustes = Object.assign({}, AJUSTES_PADRAO, d.ajustes || {});
  Object.assign(ajustes, { hora_folgas: limparFolgas(ajustes.hora_folgas), avisos_vistos: limparVistos(ajustes.avisos_vistos) });
  return {
    schema: 1, rev: d.rev || 0, exemplo: !!d.exemplo,
    bancos: lista(d.bancos).map(b => Object.assign({}, b, {
      contas: Array.isArray(b.contas) && b.contas.length ? b.contas : [{ id: b.id + '-c1', pessoa: '', cartao: false, fechamento: 1, vencimento: 10 }],
    })),
    lancamentos: lista(d.lancamentos),
    recorrencias: lista(d.recorrencias),
    categorias: salarioFixo(Array.isArray(d.categorias) ? d.categorias : clone(CATEGORIAS_PADRAO)),
    investimentos: Array.isArray(d.investimentos) ? d.investimentos : [],
    beneficios: lista(d.beneficios),
    metas: lista(d.metas),
    horas: lista(d.horas),
    indices: Object.assign({}, INDICES_PADRAO, d.indices || {}),
    ajustes,
    historico: Array.isArray(d.historico) ? d.historico : [],
    pedidos: lista(d.pedidos),  // 1.192.0: os números das últimas gravações (o pedido do persistir)
    dados: d.dados || {},  // 1.192.0: o arquivo dos dados que não abriu ({voltou} ou {nao_abriu}, do servidor)
  };
}

/* ------------------------------------------------------------------ cálculos */
function taxaAnual(inv, I = S.d.indices) {
  const t = (+inv.taxa || 0) / 100, cdi = I.cdi / 100, selic = I.selic / 100, ipca = I.ipca / 100, tr = (I.tr || 0) / 100;
  switch (inv.indexador) {
    case 'cdi_pct': return cdi * t;
    case 'cdi_mais': return (1 + cdi) * (1 + t) - 1;
    case 'pre': return t;
    case 'ipca_mais': return (1 + ipca) * (1 + t) - 1;
    case 'selic_mais': return (1 + selic) * (1 + t) - 1;
    case 'poupanca': {
      const m = selic > 0.085 ? 0.005 : Math.pow(1 + 0.7 * selic, 1 / 12) - 1;
      return Math.pow((1 + m) * (1 + tr), 12) - 1;
    }
    case 'estimado': return t;
    case 'deprecia': return -t;
    default: return 0;
  }
}
const corrige = inv => !['estimado', 'parado'].includes(inv.indexador);
function valorHoje(inv, h = hoje(), d = S.d) {
  const v = +inv.valor || 0;
  if (d.ajustes.corrigir === false || !corrige(inv)) return v;
  const d0 = pData(inv.data_valor) || h;
  // bem separado por categoria: cada parte perde a taxa da sua categoria
  if (inv.indexador === 'deprecia' && inv.partes && inv.partes.length) return partesHoje(inv, h).reduce((a, p) => a + p.v, 0);
  return v * Math.pow(1 + taxaAnual(inv, d.indices), diasUteis(d0, h) / 252);
}
function partesHoje(inv, h = hoje()) {
  const anos = S.d.ajustes.corrigir === false ? 0 : diasUteis(pData(inv.data_valor) || h, h) / 252;
  return (inv.partes || []).map(p => ({ categoria: p.categoria, v: (+p.valor || 0) * Math.pow(1 - (+p.taxa || 0) / 100, anos), r: -(+p.taxa || 0) / 100 }));
}
// a taxa de um bem separado: a média das partes, pesada pelo valor
const taxaPartes = partes => { const t = partes.reduce((a, p) => a + (+p.valor || 0), 0); return t ? round2(partes.reduce((a, p) => a + (+p.valor || 0) * (+p.taxa || 0), 0) / t) : 0; };
// quanto rende por mês; bens que perdem valor não entram (0) — a perda aparece à parte
const rendeMes = (v, r) => Math.max(0, v * (Math.pow(1 + r, 1 / 12) - 1));
const perdeMes = (v, r) => Math.max(0, -v * (Math.pow(1 + r, 1 / 12) - 1));
// bem separado em partes: cada parte perde na sua taxa (a média pesada daria outro número que o da Evolução)
const perdeMesInv = (i, v) => i.tipo === 'bens' && (i.partes || []).length ? partesHoje(i).reduce((a, p) => a + perdeMes(p.v, p.r), 0) : perdeMes(v, taxaAnual(i));
const tipoDe = id => TIPOS.find(t => t.id === id) || TIPOS[TIPOS.length - 1];
const idxDe = id => IDX.find(x => x.id === id) || IDX[0];
const bancoDe = id => S.d.bancos.find(b => b.id === id);
const dono = inv => inv.titular === 'terceiros' ? ((inv.terceiro || '').trim() || 'Terceiros') : 'Meu';
const pessoas = () => [...new Set(S.d.investimentos.filter(i => i.titular === 'terceiros').map(dono))].sort((a, b) => a.localeCompare(b, 'pt-BR'));
// 1.187.0 (o dono: "também termos cores para as pessoas e pets e os botões se entenderem nessas cores em todos os apps"): a cor
// de uma pessoa é a da CronologIA (o `pessoas` de lá, que vem no state: S.pessoasCor), achada pelo nome como no pessoas_cor.py
// (o inteiro sem acento nem maiúsculas; senão, o primeiro nome que só uma tem); sem achar, nenhuma (o botão fica como os outros)
const CORES_ID = ['vermelho', 'coral', 'laranja', 'ouro', 'verde', 'menta', 'turquesa', 'azul', 'indigo', 'lilas', 'rosa', 'grafite'];
const hexDaCor = id => { const i = CORES_ID.indexOf(id); return i < 0 ? '' : CORES_APP[i][1]; };
const dobrarNome = s => semAcento(s).split(/\s+/).filter(Boolean).join(' ');
const corDaPessoa = nome => {
  const n = dobrarNome(nome), L = S.pessoasCor || [];
  if (!n) return '';
  const igual = L.find(p => dobrarNome(p.nome) === n);
  if (igual) return hexDaCor(igual.cor);
  const achou = L.filter(p => dobrarNome(p.nome).split(' ')[0] === n.split(' ')[0]);
  return achou.length === 1 ? hexDaCor(achou[0].cor) : '';
};
// o botão de uma pessoa pelo nome: com cor, o pontinho na cor dela e, marcado, o fundo clarinho nessa cor (.pcor.on)
const chipPessoa = (nome, on, attrs) => { const c = corDaPessoa(nome); return `<button class="chip${on ? ' on' : ''}${c ? ' pcor' : ''}"${attrs}${c ? ` style="--c:${c}"` : ''}>${c ? '<span class="bol"></span>' : ic('user', 'ic-s')}${esc(nome)}</button>`; };
function aliquota(ir, dias) {
  if (ir === 'reg') return dias <= 180 ? 0.225 : dias <= 360 ? 0.2 : dias <= 720 ? 0.175 : 0.15;
  if (ir === '15') return 0.15;
  return 0;
}

function rotuloTaxa(inv) {
  const t = pct(+inv.taxa || 0);
  switch (inv.indexador) {
    case 'cdi_pct': return `${t}% do CDI`;
    case 'cdi_mais': return `CDI + ${t}% a.a.`;
    case 'pre': return `${t}% a.a. pré`;
    case 'ipca_mais': return `IPCA + ${t}% a.a.`;
    case 'selic_mais': return +inv.taxa ? `Selic + ${t}% a.a.` : 'Selic';
    case 'poupanca': return 'Poupança';
    case 'estimado': return `≈ ${t}% a.a. estimado`;
    case 'deprecia': return +inv.taxa > 0 ? `perde ${t}% a.a.` : +inv.taxa < 0 ? `valoriza ${pct(-inv.taxa)}% a.a.` : 'mantém o valor';
    default: return 'Sem rendimento';
  }
}

function totais(lista = S.d.investimentos, d = S.d) {
  const h = hoje();
  let total = 0, meu = 0, terc = 0, mes = 0, wr = 0;
  for (const i of lista) {
    const v = valorHoje(i, h, d), r = taxaAnual(i, d.indices);
    total += v; mes += rendeMes(v, r); wr += v * r;
    if (i.titular === 'terceiros') terc += v; else meu += v;
  }
  return { total, meu, terc, mes, rMed: total ? wr / total : 0 };
}

function porEscopo(esc) {
  const l = S.d.investimentos;
  if (esc === 'meu') return l.filter(i => i.titular !== 'terceiros');
  if (esc === 'terc') return l.filter(i => i.titular === 'terceiros');
  return l;
}

function projetar(lista, anos, aporte, comIR) {
  const h = hoje(), I = S.d.indices, meses = anos * 12;
  const base = lista.flatMap(i => i.indexador === 'deprecia' && i.partes && i.partes.length
    ? partesHoje(i, h).map(p => ({ v: p.v, r: p.r, ir: 'isento', idade: 0 }))
    : [{ v: valorHoje(i, h), r: taxaAnual(i), ir: tipoDe(i.tipo).ir, idade: Math.max(0, diasEntre(pData(i.data_valor) || h, h)) }]);
  const V0 = base.reduce((s, b) => s + b.v, 0);
  const rMed = V0 > 0 ? base.reduce((s, b) => s + b.v * b.r, 0) / V0 : I.cdi / 100;
  const fMed = Math.pow(1 + rMed, 1 / 12);
  const ipcaM = Math.pow(1 + I.ipca / 100, 1 / 12);
  const pts = [];
  for (let m = 0; m <= meses; m++) {
    let bruto = 0, imposto = 0;
    for (const b of base) {
      const vm = b.v * Math.pow(1 + b.r, m / 12);
      bruto += vm;
      if (comIR) imposto += Math.max(0, vm - b.v) * aliquota(b.ir, b.idade + m * 30.44);
    }
    if (aporte > 0) {
      const ap = Math.abs(fMed - 1) < 1e-12 ? aporte * m : aporte * (Math.pow(fMed, m) - 1) / (fMed - 1);
      bruto += ap;
      if (comIR) imposto += Math.max(0, ap - aporte * m) * aliquota('reg', m * 30.44 / 2);
    }
    const valor = bruto - imposto;
    pts.push({ t: addMeses(h, m).getTime(), m, valor, aplicado: V0 + aporte * m, real: valor / Math.pow(ipcaM, m) });
  }
  return { pts, V0, rMed };
}

function registrarHistorico(d) {
  const h = hoje(), t = totais(d.investimentos, d);
  const p = { d: iso(h), total: +t.total.toFixed(2), meu: +t.meu.toFixed(2), terceiros: +t.terc.toFixed(2) };
  d.historico = (d.historico || []).filter(x => x.d !== p.d);
  if (d.investimentos.length || d.historico.length) d.historico.push(p);
  d.historico.sort((a, b) => a.d < b.d ? -1 : 1);
}

/* ------------------------------------------------------------------ exemplo */
function gerarExemplo() {
  const h = hoje();
  const dia = n => iso(new Date(h.getTime() - n * 86400000));
  const futuro = (m, dd = 15) => { const x = addMeses(h, m); x.setDate(dd); return iso(x); };
  const b = (id, nome, cor) => ({ id, nome, cor, obs: '' });
  const bancos = [
    b('b-lua', 'Banco Lua', '#B99BFF'), b('b-sol', 'Banco Sol', '#FFA23E'), b('b-coral', 'Banco Coral', '#FF8A65'),
    b('b-norte', 'Corretora Norte', '#B5B9C2'), b('b-azul', 'Banco Azul', '#62B5FF'), b('b-verde', 'Banco Verde', '#4ED3A6'),
  ];
  const inv = (o) => Object.assign({ id: uid(), obs: '', vencimento: null, terceiro: '', titular: 'meu', criado_em: dia(200) }, o);
  const investimentos = [
    inv({ nome: 'Reserva de emergência', banco: 'b-lua', tipo: 'caixinha', valor: 24380.52, data_valor: dia(17), indexador: 'cdi_pct', taxa: 100, liquidez: 'diaria' }),
    inv({ nome: 'CDB Sol 2028', banco: 'b-sol', tipo: 'cdb', valor: 15000, data_valor: dia(46), indexador: 'cdi_pct', taxa: 112, liquidez: 'vencimento', vencimento: futuro(17, 13) }),
    inv({ nome: 'LCI Coral', banco: 'b-coral', tipo: 'lci', valor: 20000, data_valor: dia(95), indexador: 'cdi_pct', taxa: 94, liquidez: 'vencimento', vencimento: iso(new Date(h.getTime() + 24 * 86400000)) }),
    inv({ nome: 'Tesouro IPCA+ 2035', banco: 'b-norte', tipo: 'tesouro', valor: 18640.1, data_valor: dia(30), indexador: 'ipca_mais', taxa: 7.1, liquidez: 'vencimento', vencimento: '2035-05-15' }),
    inv({ nome: 'Tesouro Selic 2029', banco: 'b-norte', tipo: 'tesouro', valor: 8200, data_valor: dia(30), indexador: 'selic_mais', taxa: 0.05, liquidez: 'diaria', vencimento: '2029-03-01' }),
    inv({ nome: 'Ações e FIIs', banco: 'b-norte', tipo: 'acoes', valor: 12450, data_valor: dia(9), indexador: 'estimado', taxa: 10, liquidez: 'diaria' }),
    inv({ nome: 'Poupança da mãe', banco: 'b-azul', tipo: 'poupanca', valor: 9870.35, data_valor: dia(18), indexador: 'poupanca', taxa: 0, liquidez: 'diaria', titular: 'terceiros', terceiro: 'Mãe' }),
    inv({ nome: 'CDB do Pedro', banco: 'b-verde', tipo: 'cdb', valor: 5300, data_valor: dia(73), indexador: 'cdi_pct', taxa: 105, liquidez: 'vencimento', vencimento: futuro(26, 2), titular: 'terceiros', terceiro: 'Pedro' }),
    inv({ nome: 'Vaquinha da viagem', banco: 'b-lua', tipo: 'caixinha', valor: 2150, data_valor: dia(5), indexador: 'cdi_pct', taxa: 100, liquidez: 'diaria', titular: 'terceiros', terceiro: 'Família' }),
  ];
  contasExemplo(bancos);
  const d = normalizar({ exemplo: true, bancos, investimentos });
  Object.assign(d, caixaExemplo());
  marcarFaturasPagas(d);
  const t = totais(investimentos, d);
  const historico = [];
  for (let k = 9; k >= 1; k--) {
    const fator = Math.pow(1.0108, -k);
    const meu = Math.max(0, (t.meu - 1400 * k) * fator);
    const terc = Math.max(0, (t.terc - 260 * k) * fator);
    historico.push({ d: iso(addMeses(h, -k)), total: +(meu + terc).toFixed(2), meu: +meu.toFixed(2), terceiros: +terc.toFixed(2) });
  }
  d.historico = historico;
  registrarHistorico(d);
  return d;
}

/* ------------------------------------------------------------------ API */
/* 1.192.0 (a revisão final, FA-C01): todo pedido ao servidor sai daqui. Sem rede, o fetch dá um erro do navegador, em inglês
   («Failed to fetch»), e com o app parado ou reiniciando o Home Assistant responde 502: a pessoa lê o que houve e o que fazer.
   semRede: a tela que não carregou diz só o começo (curto), com o Tentar de novo, e carrega sozinha na volta (o quandoVoltar).
   O GerencIA responde em JSON (só o relatório vem numa página, com 200): um erro numa página, ou uma página no lugar dos dados
   («Unexpected token '<'»), é do Home Assistant ou do endereço de fora da casa */
const FORA_DO_AR = { rede: ['Sem conexão com o Home Assistant.', 'Tente de novo.'], app: ['O GerencIA não respondeu.', 'Espere um pouco e tente de novo.'],
  sessao: ['A sessão do Home Assistant expirou.', 'Recarregue a página.'] };
const foraDoAr = k => Object.assign(new Error(FORA_DO_AR[k].join(' ')), { semRede: true, curto: FORA_DO_AR[k][0] });
async function pedir(url, op) {
  let r;
  try { r = await fetch(url, op); } catch (e) { throw e && e.name === 'AbortError' ? e : foraDoAr('rede'); }
  if (!r.ok && !/json/.test(r.headers.get('Content-Type') || '')) throw foraDoAr(r.status === 401 || r.status === 403 ? 'sessao' : 'app');
  return r;
}
// o que não deu certo (antes) e o porquê; sem conexão ou com os dados que não abriram, a frase do porquê já diz tudo
const naoDeu = (antes, e) => e && (e.semRede || e.codigo === 'nao_abriu' || e.codigo === 'so_adm') ? e.message : antes + ' ' + ((e && e.message) || '');
// o que falhou sem conexão se refaz sozinho: a cada 5 segundos, com a tela à vista, e quando o aparelho diz que a rede voltou
const SEM_REDE = { fazer: new Map(), t: null };
function quandoVoltar(nome, fazer) {
  SEM_REDE.fazer.set(nome, fazer);
  if (!SEM_REDE.t) SEM_REDE.t = setInterval(conferirVolta, 5000);
}
function conferirVolta() {
  if (document.hidden || !SEM_REDE.fazer.size) return;
  pedir('api/rev', { cache: 'no-store' }).then(r => {
    if (!r.ok) return;
    const fazer = [...SEM_REDE.fazer.values()];
    SEM_REDE.fazer.clear(); clearInterval(SEM_REDE.t); SEM_REDE.t = null;
    fazer.forEach(f => f());
  }).catch(() => {});
}
window.addEventListener('online', conferirVolta);
document.addEventListener('visibilitychange', conferirVolta);
// 1.192.0: a busca que não acha nada diz o mesmo em toda tela (a frase dos 8 apps), com o Limpar embaixo (o que o X do campo faz)
const nadaAchado = (acao, onde = '') => `Nada com esse nome${onde}. Tente outra palavra.<br><br><button type="button" class="btn out" ${acao}>${ic('x')}Limpar</button>`;
const falhaHtml = (texto, acao) => `<div class="vazio">${esc(texto)}<br><br><button type="button" class="btn out" ${acao}>${ic('refresh')}Tentar de novo</button></div>`;
/* 1.192.0 (a conferência: «cada tela diz o que houve»): o que um cartão ou uma janela pede sozinho e não chegou fica em FALTA, com a frase.
   Antes, um dizia «Nenhuma senha cadastrada.», outro ficava em Carregando… para sempre. O lugar dele mostra a frase com o Tentar de novo, não
   pede de novo a cada desenho e, sem conexão, se completa sozinho na volta. */
const FALTA = new Map();  // o nome do pedido -> { texto, pedir }
function faltou(nome, e, pedir) {
  FALTA.set(nome, { texto: e.semRede ? e.curto : e.message, pedir });
  if (e.semRede) quandoVoltar(nome, () => pedirDeNovo(nome));
}
function pedirDeNovo(nome) {
  const x = FALTA.get(nome);
  FALTA.delete(nome);
  SEM_REDE.fazer.delete(nome);
  if (x) x.pedir();
}
const deNovo = nome => `data-a="falta-de-novo" data-v="${nome}"`;
const faltaCartao = nome => FALTA.has(nome) ? `<div class="status manual">${esc(FALTA.get(nome).texto)}</div>
    <button class="btn out" ${deNovo(nome)}>${ic('refresh')}Tentar de novo</button>` : '';
const faltaJanela = nome => FALTA.has(nome) ? falhaHtml(FALTA.get(nome).texto, deNovo(nome)) : '';
async function jsonOk(r) {
  if (r.ok) return r.json().catch(e => { throw e && e.name === 'AbortError' ? e : foraDoAr('app'); });
  let msg = `Erro ${r.status}`, codigo = '';
  try { const j = await r.json(); msg = j.erro || msg; codigo = j.codigo || ''; } catch (e) { /* sem corpo */ }
  throw Object.assign(new Error(msg), { codigo });
}
const apiServidor = {
  state: () => pedir('api/state', { cache: 'no-store' }).then(jsonOk),
  previsao: () => pedir('api/previsao', { cache: 'no-store', priority: 'low' }).then(jsonOk),
  cambio: () => pedir('api/cambio', { cache: 'no-store', priority: 'low' }).then(jsonOk),
  bancosLista: () => pedir('api/bancos/lista', { priority: 'low' }).then(jsonOk),
  energia: () => pedir('api/energia', { cache: 'no-store', priority: 'low' }).then(jsonOk),
  energiaMudar: c => pedir('api/energia', { method: 'POST', headers: { 'Content-Type': 'application/json' }, body: JSON.stringify(c) }).then(jsonOk),
  cotacoes: () => pedir('api/cotacoes', { cache: 'no-store', priority: 'low' }).then(jsonOk),
  cotacoesMudar: c => pedir('api/cotacoes', { method: 'POST', headers: { 'Content-Type': 'application/json' }, body: JSON.stringify(c) }).then(jsonOk),
  async save(corpo) {
    const r = await pedir('api/state', { method: 'PUT', headers: { 'Content-Type': 'application/json' }, body: JSON.stringify(corpo) });
    if (r.status === 409) { const e = new Error('conflito'); e.conflito = true; e.d = await r.json(); throw e; }
    return jsonOk(r);
  },
  indices: v => pedir('api/indices', { method: 'PUT', headers: { 'Content-Type': 'application/json' }, body: JSON.stringify(v) }).then(jsonOk),
  atualizarIndices: () => pedir('api/indices/atualizar', { method: 'POST' }).then(jsonOk),
  backup: () => pedir('api/backup', { method: 'POST' }).then(jsonOk),
  importar: f => pedir('api/importar', { method: 'POST', headers: { 'X-Nome-Arquivo': encodeURIComponent(f.name) }, body: f }).then(jsonOk),
  versoes: () => pedir('api/versoes', { cache: 'no-store' }).then(jsonOk),
  novidades: () => pedir('api/novidades', { cache: 'no-store' }).then(jsonOk),  // 1.199.0: o Sobre › Novidades da versão
  restaurar: nome => pedir('api/versoes/restaurar', { method: 'POST', headers: { 'Content-Type': 'application/json' }, body: JSON.stringify({ nome }) }).then(jsonOk),
  foto: jpg => pedir('api/fotos', { method: 'POST', headers: { 'Content-Type': 'application/json' }, body: JSON.stringify({ jpg }) }).then(jsonOk),
  iaStatus: () => pedir('api/ia/status', { cache: 'no-store' }).then(jsonOk),
  extrato: corpo => pedir('api/extrato', { method: 'POST', headers: { 'Content-Type': 'application/json' }, body: JSON.stringify(corpo) }).then(jsonOk),
  iaLer: corpo => pedir('api/ia/ler', { method: 'POST', headers: { 'Content-Type': 'application/json' }, body: JSON.stringify(corpo) }).then(jsonOk).finally(() => { S.usoEm = 0; }),
  beneficiosExplicar: corpo => pedir('api/beneficios/explicar', { method: 'POST', headers: { 'Content-Type': 'application/json' }, body: JSON.stringify(corpo) }).then(jsonOk).finally(() => { S.usoEm = 0; }),
  beneficiosLer: corpo => pedir('api/beneficios/ler', { method: 'POST', headers: { 'Content-Type': 'application/json' }, body: JSON.stringify(corpo) }).then(jsonOk).finally(() => { S.usoEm = 0; }),
  // 1.161.0: o Procurar de todos (Benefícios de Cartões e Benefícios Gerais) e o que ele achou para conferir
  beneficiosLote: () => pedir('api/beneficios/lote', { cache: 'no-store' }).then(jsonOk),
  beneficiosLoteComecar: corpo => pedir('api/beneficios/lote', { method: 'POST', headers: { 'Content-Type': 'application/json' }, body: JSON.stringify(corpo) }).then(jsonOk),
  beneficiosLoteParar: () => pedir('api/beneficios/lote/parar', { method: 'POST' }).then(jsonOk),
  beneficiosAchadoTirar: origem => pedir('api/beneficios/achados/tirar', { method: 'POST', headers: { 'Content-Type': 'application/json' }, body: JSON.stringify({ origem }) }).then(jsonOk),
  milhasLer: corpo => pedir('api/milhas/ler', { method: 'POST', headers: { 'Content-Type': 'application/json' }, body: JSON.stringify(corpo) }).then(jsonOk).finally(() => { S.usoEm = 0; }),
  dicas: () => pedir('api/dicas', { cache: 'no-store' }).then(jsonOk),
  bens: () => pedir('api/bens', { cache: 'no-store' }).then(jsonOk),
  usoCartoes: () => pedir('api/graficos/uso', { cache: 'no-store' }).then(jsonOk),  // 1.166.0
  bensAtualizar: () => pedir('api/bens/atualizar', { method: 'POST' }).then(jsonOk),
  iaUso: () => pedir('api/ia/uso', { cache: 'no-store' }).then(jsonOk),
  vozStatus: novo => pedir(`api/voz/status${novo ? '?novo=1' : ''}`, { cache: 'no-store' }).then(jsonOk),
  memoria: () => pedir('api/memoria-ia', { cache: 'no-store' }).then(jsonOk),
  memoriaMudar: c => pedir('api/memoria-ia', { method: 'POST', headers: { 'Content-Type': 'application/json' }, body: JSON.stringify(c) }).then(jsonOk),
  vozTexto: pcm => pedir('api/voz', { method: 'POST', headers: { 'Content-Type': 'application/octet-stream' }, body: pcm }).then(jsonOk),
  backups: () => pedir('api/backups', { cache: 'no-store' }).then(jsonOk),
  restaurarBackup: nome => pedir('api/backups/restaurar', { method: 'POST', headers: { 'Content-Type': 'application/json' }, body: JSON.stringify({ nome }) }).then(jsonOk),
  dicasConferir: () => pedir('api/dicas/conferir', { method: 'POST' }).then(jsonOk),
  oportunidades: () => pedir('api/oportunidades', { cache: 'no-store' }).then(jsonOk),
  oportConferir: forcar => pedir('api/oportunidades/conferir', { method: 'POST', headers: { 'Content-Type': 'application/json' }, body: JSON.stringify({ forcar: forcar !== false }) }).then(jsonOk),
  oportTestar: () => pedir('api/oportunidades/testar', { method: 'POST' }).then(jsonOk),
  promocoes: () => pedir('api/promocoes', { cache: 'no-store' }).then(jsonOk),
  promosConferir: () => pedir('api/promocoes/conferir', { method: 'POST' }).then(jsonOk),
  avisoPessoas: () => pedir('api/avisos/pessoas', { cache: 'no-store' }).then(jsonOk),
  senhas: () => pedir('api/senhas', { cache: 'no-store' }).then(jsonOk),
  senhaNova: (nome, senha) => pedir('api/senhas', { method: 'POST', headers: { 'Content-Type': 'application/json' }, body: JSON.stringify({ nome, senha }) }).then(jsonOk),
  senhaApagar: id => pedir('api/senhas/apagar', { method: 'POST', headers: { 'Content-Type': 'application/json' }, body: JSON.stringify({ id }) }).then(jsonOk),
  avisoTestar: (tipo = '') => pedir('api/avisos/testar', { method: 'POST', headers: { 'Content-Type': 'application/json' }, body: JSON.stringify(tipo ? { tipo } : {}) }).then(jsonOk),
  emails: forcar => pedir('api/emails' + (forcar ? '?forcar=1' : ''), { cache: 'no-store' }).then(jsonOk),
  emailPdf: id => pedir('api/emails/pdf?id=' + encodeURIComponent(id), { cache: 'no-store' }).then(jsonOk),
  emailAcao: (acao, id) => pedir('api/emails/' + acao, { method: 'POST', headers: { 'Content-Type': 'application/json' }, body: JSON.stringify({ id }) }).then(jsonOk),
  emailResto: (id, resto) => pedir('api/emails/resto', { method: 'POST', headers: { 'Content-Type': 'application/json' }, body: JSON.stringify(Object.assign({ id }, resto)) }).then(jsonOk),
  emailProcurar: () => pedir('api/emails/procurar', { method: 'POST', headers: { 'Content-Type': 'application/json' }, body: '{}' }).then(jsonOk),
  chat: () => pedir('api/chat', { cache: 'no-store' }).then(jsonOk),
  chatEnviar: corpo => pedir('api/chat', { method: 'POST', headers: { 'Content-Type': 'application/json' }, body: JSON.stringify(corpo) }).then(jsonOk).finally(() => { S.usoEm = 0; }),
  chatAcao: (id, grupo, estado) => pedir('api/chat/acao', { method: 'POST', headers: { 'Content-Type': 'application/json' }, body: JSON.stringify({ id, grupo, estado }) }).then(jsonOk),
  chatLimpar: () => pedir('api/chat/limpar', { method: 'POST' }).then(jsonOk),
  dadosEntendi: () => pedir('api/dados/entendi', { method: 'POST' }).then(jsonOk),
};
function apiDemo() {
  let d = null;
  const espera = ms => new Promise(r => setTimeout(r, ms));
  return {
    async state() { d = d || gerarExemplo(); return Object.assign(clone(d), { usuario: 'Ana', energia_auto: this._en && this._en.ligado ? this._en.fixo : '' }); },
    async previsao() { return null; },
    // a conta de luz pelo consumo: na prévia, um medidor e um consumo de exemplo (a conta é a do energia.py)
    async energia() {
      const e = this._en = this._en || { ligado: false, fixo: '', sensor: '', preco: 0, extra: 0, onde: '', tarifa: null, ultimo: null, erro: '' };
      return Object.assign({}, e, { fixos: (d ? d.recorrencias : []).filter(r => r.tipo !== 'receita' && !r.fim).map(r => ({ id: r.id, nome: r.descricao })),
        medidores: [{ id: 'sensor.energia_da_casa', nome: 'Energia da casa · Quadro de luz · Lavanderia' }, { id: 'sensor.consumo_geladeira', nome: 'Consumo total · Geladeira · Cozinha' }], disponivel: true, ia: !d || d.ajustes.ia !== false });
    },
    async energiaMudar(c) {
      const e = (await this.energia(), this._en), num = v => Number(String(v).replace(/[^0-9,.]/g, '').replace(',', '.')) || 0;
      if (c.buscar_preco) { if (String(c.onde || '').trim().length < 3) throw new Error('Diga a cidade (ou a distribuidora), como Campinas, SP.'); Object.assign(e, { onde: c.onde.trim(), preco: 0.98, tarifa: { distribuidora: 'Distribuidora Exemplo', bandeira: 'verde', como: '0,76 com os impostos de exemplo', fonte: '' } }); }
      for (const k of ['fixo', 'sensor', 'onde']) if (k in c) e[k] = c[k];
      if ('preco' in c) { const p = num(c.preco); if (c.preco !== '' && !(p >= 0.01 && p <= 10)) throw new Error('O preço do kWh fica entre R$ 0,01 e R$ 10,00.'); e.preco = p; }
      if ('extra' in c) { const x = num(c.extra); if (!(x >= 0 && x <= 200)) throw new Error('O percentual a mais vai de 0 a 200.'); e.extra = x; }
      if ('ligado' in c) { if (c.ligado && !(e.fixo && e.sensor && e.preco)) throw new Error('Antes de ligar, escolha o fixo, o medidor e o preço do kWh.'); e.ligado = !!c.ligado; }
      if (e.ligado) {
        const h = new Date(), dias = new Date(h.getFullYear(), h.getMonth() + 1, 0).getDate(), passou = Math.max(1, h.getDate() - 1 + (h.getHours() * 60 + h.getMinutes()) / 1440), kwh = 120;
        const atual = kwh * e.preco * (1 + e.extra / 100);
        e.ultimo = { kwh, atual: Math.round(atual * 100) / 100, projetado: Math.round(atual * dias / passou * 100) / 100, dia: h.getDate(), dias, kwh_projetado: Math.round(kwh * dias / passou * 10) / 10, pago: false };
      }
      return this.energia();
    },
    // o câmbio: na prévia, cotações de exemplo, sem buscar nada
    async bancosLista() { return { bancos: BANCOS_BR }; },
    async cambio() { const data = new Date().toISOString().slice(0, 10); return { moedas: { USD: { valor: 5.04, data }, EUR: { valor: 5.52, data }, GBP: { valor: 6.41, data } }, buscado_em: data }; },
    // as cotações da B3: na prévia, a chave fica na memória da página e nada é buscado
    async cotacoes() { const t = this._brapi || ''; return { tem: !!t, fim: t ? '••••' + t.slice(-4) : '', atualizado_em: this._brapiEm || '', erro: '', papeis: (d ? d.investimentos : []).filter(i => i.ticker && +i.qtd > 0).length }; },
    async cotacoesMudar(c) {
      if (c.apagar) { this._brapi = ''; this._brapiEm = ''; }
      else if (c.atualizar) this._brapiEm = new Date().toISOString();
      else { const t = String(c.token || '').trim(); if (t.length < 8 || /\s/.test(t)) throw new Error('Cole a chave da brapi (o token do painel dela).'); this._brapi = t; }
      return this.cotacoes();
    },  // a conta é do servidor: na prévia, o cartão fica sem a linha
    async save(c) {
      if (c.rev !== d.rev) { const e = new Error('conflito'); e.conflito = true; e.d = clone(d); throw e; }
      const antes = pagosDe(d);
      for (const k of ['bancos', 'investimentos', 'ajustes', 'exemplo', 'lancamentos', 'recorrencias', 'categorias', 'beneficios', 'metas', 'horas']) if (k in c) d[k] = c[k];
      carimbarPagos(d, antes);
      if (c.substituir_historico) d.historico = c.historico || [];
      d.rev++; registrarHistorico(d); return clone(d);
    },
    async indices(v) {
      let mudou = false;
      for (const k of ['cdi', 'selic', 'ipca', 'tr']) if (k in v && v[k] !== d.indices[k]) { d.indices[k] = v[k]; mudou = true; }
      if (mudou) Object.assign(d.indices, { auto: false, fonte: 'manual', atualizado_em: new Date().toISOString(), erro: null });
      if ('auto' in v) d.indices.auto = !!v.auto;
      return clone(d);
    },
    async atualizarIndices() {
      await espera(700);
      Object.assign(d.indices, INDICES_PADRAO, { auto: d.indices.auto, fonte: 'bcb', atualizado_em: new Date().toISOString() });
      return clone(d);
    },
    async backup() { await espera(400); return { arquivo: `gerencia-${iso(hoje())}.zip`, pasta: 'share/gerencia' }; },
    async importar() { throw new Error('Na prévia não dá para importar arquivos.'); },
    async versoes() {
      const t = totais(d.investimentos, d).total;
      return [0.3, 2, 26].map((h, i) => ({ nome: 'v' + i, quando: new Date(Date.now() - h * 3600000).toISOString(), motivo: 'auto', lancamentos: lancsContados(d), investimentos: d.investimentos.length, total: t * (1 - i * 0.004) }));
    },
    async novidades() { return { versoes: window.GERENCIA_NOVIDADES || [] }; },  // as do CHANGELOG.md, que o montar_previa.py põe na página
    async restaurar() { throw new Error('Na prévia não dá para restaurar versões.'); },
    async foto() { await espera(200); return { arquivo: `demo-${uid()}.jpg` }; },
    async iaStatus() { return { pronta: true, entidades: [{ id: 'ai_task.google_ai_task', nome: 'Google AI Task', imagens: true }], selecionada: '' }; },
    async bens() { return bensDemo(); },
    async usoCartoes() { return usoCartoesDemo(); },
    async bensAtualizar() { return bensDemo(); },
    async dicas() {
      // Na prévia: preços conferidos nas páginas oficiais em 18/10/2026 (no app, o servidor confere de novo a cada 30 dias)
      await espera(250);
      const F = [
        { id: 'nabucasa', nome: 'Home Assistant Cloud', re: /nabu ?casa|home assistant cloud/i, fonte: 'https://www.nabucasa.com/pricing/', dominio: 'nabucasa.com', planos: [{ plano: 'Mensal', moeda: 'USD', mensal: 6.5, anual: 65 }] },
        { id: 'spotify', nome: 'Spotify', re: /spotify/i, fonte: 'https://www.spotify.com/br-pt/premium/', dominio: 'spotify.com', planos: [{ plano: 'Premium Individual', moeda: 'BRL', mensal: 23.9, anual: 239 }, { plano: 'Premium Duo', moeda: 'BRL', mensal: 31.9, anual: 379 }, { plano: 'Premium Família', moeda: 'BRL', mensal: 40.9, anual: 490 }] },
        { id: 'microsoft365', nome: 'Microsoft 365', re: /microsoft ?365|office ?365/i, fonte: 'https://www.microsoft.com/pt-br/microsoft-365/buy/compare-all-microsoft-365-products', dominio: 'microsoft.com', planos: [{ plano: 'Personal', moeda: 'BRL', mensal: 51, anual: 509 }, { plano: 'Family', moeda: 'BRL', mensal: 60, anual: 599 }] },
      ];
      const dolar = 5.04, assinaturas = [], dicas = [];
      const anuais = new Set(d.recorrencias.filter(r => mesesFixo(r) >= 12 && !r.fim).map(r => (F.find(x => x.re.test(r.descricao || '')) || {}).id));
      for (const r of d.recorrencias) {
        if (r.tipo === 'receita' || r.fim) continue;
        const f = F.find(x => x.re.test(r.descricao || ''));
        const n = mesesFixo(r), valor = round2(+r.valor * (n < 12 ? 1 : 12) / n);  // por mês, ou por ano
        if (!f || (n < 12 && anuais.has(f.id))) continue;
        const b = { chave: 'r:' + r.id, rid: r.id, origem: 'fixo', servico: f.id, nome: f.nome, descricao: r.descricao, valor, freq_anual: n >= 12,
          conta: r.conta, cartao: !!r.cartao, categoria: r.categoria, dia: r.dia, fonte: f.fonte, dominio: f.dominio, conferido: '2026-10-18' };
        if (b.freq_anual) { assinaturas.push(Object.assign(b, { status: 'ja_anual', texto: 'Já está no plano anual.' })); continue; }
        const p = f.planos.find(q => { const k = valor / (q.mensal * (q.moeda === 'USD' ? dolar : 1)); return q.moeda === 'USD' ? k >= 0.97 && k <= 1.25 : k >= 0.95 && k <= 1.06; });
        if (!p) { assinaturas.push(Object.assign(b, { status: 'plano_nao_bate', texto: 'O valor que você paga não bate com nenhum plano da página.' })); continue; }
        const pc = 1 - p.anual / (12 * p.mensal), eco = round2(12 * valor * pc);
        if (pc < 0.03 || eco < 10) { assinaturas.push(Object.assign(b, { status: 'sem_vantagem', texto: 'O plano anual custa quase o mesmo que pagar por mês.' })); continue; }
        const x = Object.assign(b, { status: 'ok', texto: 'Dá para economizar no plano anual.', plano: p.plano, moeda: p.moeda, mensal: p.mensal, anual: p.anual, pct: Math.round(pc * 1000) / 10,
          economia_ano: eco, preco_anual: p.moeda === 'BRL' ? p.anual : round2(12 * valor * (1 - pc)), estimado: p.moeda !== 'BRL' });
        assinaturas.push(x);
        dicas.push(Object.assign({ id: 'anual:' + x.chave }, x));
      }
      dicas.sort((a, b) => b.economia_ano - a.economia_ano);
      return { dicas, assinaturas, conferindo: false, catalogo: ['Home Assistant Cloud', 'Claude', 'Spotify', 'Microsoft 365', 'Deezer'], dolar: { valor: dolar, data: '14/10/2026' } };
    },
    async dicasConferir() { await espera(900); return this.dicas(); },
    // oportunidades na prévia: taxas de exemplo do Tesouro Direto (inventadas) e uma página de ofertas de um banco inventado
    async oportunidades() { await espera(200); return oportDemo(); },
    async oportConferir() { await espera(700); return oportDemo(); },
    async oportTestar() { throw new Error('Na prévia o aviso não é enviado.'); },
    // assinaturas em promoção na prévia: serviços e preços inventados
    async promocoes() { await espera(200); return promosDemo(); },
    async promosConferir() { await espera(700); return promosDemo(); },
    // benefícios lidos pela IA na prévia: a IA simulada (igual à do servidor); a página e as imagens viram um exemplo inventado
    async beneficiosLer(c) {
      await espera(600);
      const t = String(c.texto || '').trim(), url = !c.anexo && !c.anexos && /^(https?:\/\/)?(www\.)?[a-z0-9-]+(\.[a-z0-9-]+)+(\/\S*)?$/i.test(t);
      const memoria = !t && !c.anexo && !c.anexos;  // só o banco e o nível: o que a IA "sabe" (um exemplo inventado)
      const fonte = memoria ? BEN_MEMORIA : c.anexo || c.anexos || url ? BEN_EXEMPLO : t, itens = simBeneficios(fonte);
      const prox = String(c.origem || '').startsWith('conta:') ? simProximo(fonte) : null;
      const metas = simMetas(fonte).filter(m => !(prox && m.tipo === 'investido' && m.valor === prox.valor));
      if (!itens.length && !metas.length && !prox) throw new Error('A IA não achou benefícios nem oportunidades aqui.');
      if (!c.origem) for (const x of itens.concat(metas)) {  // 1.141.0: sem De onde vêm, a de cada um pelo nome escrito
        const o = simOrigem([x.nome, x.ganha, x.plano, x.obs, x.trecho].join(' '));
        if (o) Object.assign(x, { origem: o, de: origemBeneficio({ origem: o }).nome });
      }
      return Object.assign({ beneficios: itens, oportunidades: metas, recusados: 0, origem: c.origem || '' }, prox ? { proximo: prox } : {}, memoria ? { memoria: true } : {});
    },
    // 1.161.0: o Procurar de todos na prévia: a IA simulada (o beneficiosLer daqui), um por vez, em segundo plano
    async beneficiosLote() { await espera(100); return clone(this._lb || { lote: null, achados: {} }); },
    async beneficiosLoteComecar(c) {
      await espera(100);
      // 1.176.0: nas metas (o Para ganhar mais), os que faltam são os sem oportunidade
      const lb = this._lb = this._lb || { lote: null, achados: {} }, todas = origensLote(c.grupo), tem = new Set((c.grupo === 'metas' ? S.d.metas : S.d.beneficios).map(b => b.origem));
      const lista = c.origens ? todas.filter(([o]) => c.origens.includes(o)) : todas.filter(([o]) => !tem.has(o) && !lb.achados[o]);
      if (!lista.length) throw new Error(c.origens ? 'Escolha pelo menos um.' : ({ cartoes: 'Todos os cartões já têm benefícios.', metas: 'Todos já têm oportunidades.' })[c.grupo] || 'Todos já têm benefícios.');
      if (!(lb.lote && lb.lote.andando)) {
        const l = lb.lote = { grupo: c.grupo, total: lista.length, feitos: 0, achou: 0, sem: 0, falhou: 0, atual: '', andando: true, erro: '' };
        (async () => {
          for (const [o, nome] of lista) {
            if (l.parar) break;
            l.atual = nome;
            try { lb.achados[o] = Object.assign(await this.beneficiosLer({ origem: o }), { nome, em: new Date().toISOString() }); l.achou++; } catch { l.sem++; }
            l.feitos++;
          }
          delete l.parar;
          Object.assign(l, { andando: false, atual: '', fim: new Date().toISOString() });
        })();
      }
      return clone(lb);
    },
    async beneficiosLoteParar() { const lb = this._lb || { lote: null, achados: {} }; if (lb.lote && lb.lote.andando) lb.lote.parar = true; return clone(lb); },
    async beneficiosAchadoTirar(o) { const lb = this._lb = this._lb || { lote: null, achados: {} }; delete lb.achados[o]; return clone(lb); },
    // o que é um benefício, na prévia: a IA simulada (beneficios.explicado_simulado), sem site
    async beneficiosExplicar(c) { await espera(400); return { descricao: `${String(c.nome || '').trim()}: benefício de exemplo, explicado pela IA simulada.` }; },
    // milhas lidas pela IA na prévia: a IA simulada (igual à do servidor, milhas.simulados); a imagem vira um exemplo inventado
    async milhasLer(c) {
      await espera(600);
      const t = String(c.texto || '').trim(), url = !c.anexo && !c.anexos && /^(https?:\/\/)?(www\.)?[a-z0-9-]+(\.[a-z0-9-]+)+(\/\S*)?$/i.test(t);
      const r = simMilhas(c.anexo || c.anexos ? MILHAS_EXEMPLO : url ? MILHAS_PAGINA : t);
      if (!Object.keys(r).length) throw new Error('A IA não achou milhas aqui.');
      if (url) r.url = /^https?:/i.test(t) ? t : 'https://' + t;
      return Object.assign(r, { recusados: 0 });
    },
    // na prévia não há Home Assistant: as pessoas da casa são inventadas e o aviso não sai
    async avisoPessoas() { return { pessoas: [{ id: 'person.ana', nome: 'Ana', celular: true, eu: true }, { id: 'person.beto', nome: 'Beto', celular: false, eu: false }] }; },
    async avisoTestar() { throw new Error('Na prévia o aviso não é enviado.'); },
    // na prévia as senhas ficam só na memória (inventadas, nunca as de verdade)
    async senhas() { return { senhas: (this._senhas || []).map(x => ({ id: x.id, nome: x.nome, fim: '••••' + (x.senha.length >= 4 ? x.senha.slice(-2) : '') })) }; },
    async senhaNova(nome, senha) { if (!String(senha || '').trim()) throw new Error('Digite a senha.'); (this._senhas = this._senhas || []).push({ id: uid(), nome: nome || 'Senha', senha: String(senha).trim() }); return this.senhas(); },
    async senhaApagar(id) { this._senhas = (this._senhas || []).filter(x => x.id !== id); return this.senhas(); },
    // faturas por e-mail na prévia: sem Home Assistant, a lista fica na memória (vazia; os testes põem e-mails inventados)
    async emails() { const ligado = S.d.ajustes.email === true && iaOn(); return { ligado, conectada: ligado, contas: ligado ? [{ id: 'imap-previa', nome: 'ana@exemplo.com', ok: true }] : null, itens: clone((this._emails || []).filter(it => (regraEmail(it.endereco) || {}).acao !== 'nunca')) }; },
    async emailPdf() { throw new Error('Na prévia não há PDF.'); },
    async emailProcurar() { throw new Error('Na prévia não há caixa de entrada.'); },
    async emailAcao(acao, id) { const it = (this._emails || []).find(x => x.id === id); if (!it) throw new Error('Esse e-mail não está mais aqui.'); it.estado = acao === 'ler' ? 'lendo' : acao === 'feito' ? 'feito' : 'ignorado'; it.erro = ''; if (acao !== 'ler') delete it.resultado; return this.emails(); },
    async emailResto(id, resto) { const it = (this._emails || []).find(x => x.id === id); if (!it || !it.resultado) throw new Error('Esse e-mail não está mais aqui.');
      const r = it.resultado, L = (r.lancamentos || []).filter((_, k) => resto.lancamentos.includes(k)), I = (r.investimentos || []).filter((_, k) => resto.investimentos.includes(k));
      if (!L.length && !I.length) return this.emailAcao('feito', id);
      it.resultado = Object.assign({}, r, { lancamentos: L, investimentos: I }, resto.sem_fixo ? { sem_fixo: true } : {}); return this.emails(); },
    // a conversa com a IA na prévia: guardada na memória, com respostas de exemplo (chatDemo)
    async chat() { return { mensagens: clone(CHAT_DEMO) }; },
    async chatEnviar(c) {
      await espera(500);
      const anexos = (c.anexos || []).map(a => a.nome || 'foto.jpg');
      CHAT_DEMO.push(Object.assign({ id: uid(), papel: 'eu', texto: c.texto, fala: !!c.fala }, anexos.length ? { anexos } : {}), Object.assign({ id: uid(), papel: 'ia' }, chatDemo(c.texto, anexos.length)));
      CHAT_DEMO.splice(0, Math.max(0, CHAT_DEMO.length - 60));
      return { mensagens: clone(CHAT_DEMO) };
    },
    async chatAcao(id, grupo, estado) { const m = CHAT_DEMO.find(x => x.id === id); if (m) m.estado = Object.assign({}, m.estado, { [grupo]: estado }); return { mensagens: clone(CHAT_DEMO) }; },
    async chatLimpar() { CHAT_DEMO.length = 0; return { mensagens: [] }; },
    // a Memória da IA: na prévia, fica na memória da página
    async memoria() { this._mem = this._mem || [{ id: 'm1', texto: 'Padaria é sempre da categoria Alimentação', em: '2026-11-02T09:30:00-0300', app: 'GerencIA', quem: 'Ana' }]; return { lista: clone(this._mem), max: 60 }; },
    async memoriaMudar(c) {
      await this.memoria();
      if (c.acao === 'apagar') this._mem = this._mem.filter(x => x.id !== c.id);
      else {
        const t = String(c.texto || '').replace(/\s+/g, ' ').trim().slice(0, 240);
        if (t.length < 3) throw new Error('Escreva o que é para lembrar.');
        if (!this._mem.some(x => x.texto.toLowerCase() === t.toLowerCase())) this._mem.push({ id: 'm' + Date.now(), texto: t, em: new Date().toISOString(), app: 'GerencIA', quem: 'Ana' });
      }
      return { lista: clone(this._mem), max: 60 };
    },
    async vozStatus() {
      const opcoes = [{ id: 'stt.home_assistant_cloud', nome: 'Home Assistant Cloud', idioma: 'pt-BR', assistentes: ['Home Assistant'], preferido: true },
        { id: 'stt.google_ai_stt', nome: 'Google AI STT', idioma: 'pt-BR', assistentes: ['Gemini'], preferido: false }];
      const sel = opcoes.find(o => o.id === S.d.ajustes.voz_motor);
      return { pronta: true, nome: (sel || opcoes[0]).nome, selecionada: sel ? sel.id : '', opcoes };
    },
    async vozTexto() { await espera(900); return { texto: 'Gastei 45 reais no mercado hoje no cartão do Banco Lua e recebi 150 do João pelo Pix', nome: 'Home Assistant Cloud' }; },
    async iaUso() {
      const dia = k => iso(new Date(hoje().getTime() - (6 - k) * 864e5));
      const rec = [['fala', 'ok', 3.4, 1100, 0], ['caixa', 'ok', 9.2, 2400, 1], ['holerite', 'ok', 7.8, 2100, 1], ['precos', 'ok', 4.1, 1500, 0], ['invest', 'cota', 1.3, 900, 1]]
        .map(([kind, result, seconds, tokens, images], k) => ({ at: new Date(Date.now() - (k * 37 + 6) * 60000).toISOString(), kind, entity: 'ai_task.google_ai_task', result, seconds, tokens, images,
          ...(result === 'ok' ? {} : { error: 'O Home Assistant recusou o pedido: 429 Too Many Requests: limite de uso atingido' }) }));
      return { today: { calls: 5, errors: 0, quota: 1, tokens: 8000, images: 3, kinds: { fala: 1, caixa: 1, holerite: 1, precos: 1, invest: 1 }, entities: {} },
        week: { calls: 16, errors: 1, quota: 1, tokens: 29100, images: 9, kinds: { caixa: 6, precos: 4, fala: 2, holerite: 2, invest: 2 }, entities: { 'ai_task.google_ai_task': 15 } },
        month: { calls: 38, errors: 2, quota: 1, tokens: 71000, images: 22, kinds: {}, entities: { 'ai_task.google_ai_task': 38 } },
        days: [1, 3, 0, 2, 4, 1, 5].map((calls, k) => ({ day: dia(k), calls, errors: k === 3 ? 1 : 0, quota: k === 6 ? 1 : 0 })), recent: rec, sensor: 'sensor.gerencia_ia_hoje' };
    },
    async backups() {
      const b = k => ({ nome: `gerencia-${iso(new Date(hoje().getTime() - k * 864e5))}-2105.zip`, tamanho: 182000 - k * 1500, quando: new Date(Date.now() - k * 864e5 - 3 * 36e5).toISOString() });
      return [b(0), b(7), b(14)];
    },
    async restaurarBackup() { throw new Error('Na prévia não dá para restaurar backups.'); },
    async extrato() {
      await espera(400);
      const dia = n => { const x = new Date(hoje()); x.setDate(x.getDate() - n); return iso(x); };
      const l = (tipo, descricao, valor, n, id_banco) => ({ tipo, descricao, valor, data: dia(n), categoria: '', parcela_atual: 0, parcelas_total: 0, cartao: false, banco: '', situacao: 'feito', confianca: 'alta', id_banco });
      return { lancamentos: [l('receita', 'Pix recebido Beto', 300, 9, 'e1'), l('despesa', 'Mercado Bom Preço', 187.4, 6, 'e2'), l('despesa', 'Farmácia Central', 42.9, 4, 'e3'),
        l('despesa', 'Conta de água', 88.15, 2, 'e4')], investimentos: [] };
    },
    async iaLer(c) {
      await espera(1600);
      if (c.modo === 'holerite') return { holerite: { data: '', creditos: [{ descricao: 'Produção', valor: 4200 }, { descricao: 'Ajuda de custo', valor: 7600 }, { descricao: 'Transporte', valor: 1250 }],
        debitos: [{ descricao: 'INSS', valor: 840, tipo: 'imposto' }, { descricao: 'Taxa administrativa', valor: 587.25, tipo: 'imposto' }, { descricao: 'Plano de saúde titular', valor: 320, tipo: 'saude' }, { descricao: 'Coparticipação', valor: 85.4, tipo: 'saude' }],
        total_creditos: 13050, total_debitos: 1832.65, liquido: 11217.35 }, entidade: 'simulada' };
      if (c.saldos || (c.so_invest && /\d/.test(c.texto || '') && !/apliquei|investi|aplica[çc]/i.test(c.texto || ''))) {
        // na prévia, cada linha com um valor ("30.350 banco lua", "Banco Lua, valor atualizado, R$ 500") acha o investimento pelo banco ou pelo nome
        const linhas = String(c.texto || '').split(/[\n;]+/).map(x => x.trim()).filter(Boolean);
        let dono = c.pessoa || '';
        for (const l of linhas) { const m = l.match(/\b(?:da|do|de)\s+([a-zà-ú]+)\s*$/i); if (m && !/\d/.test(l) && !dono) dono = donoDe(m[1]); }
        const invs = [];
        for (const linha of linhas) {
          const m = linha.match(/(?:r\$\s*)?(\d{1,3}(?:\.\d{3})+(?:,\d{1,2})?|\d+(?:,\d{1,2})?)\s*(mil\b)?/i);
          if (!m) continue;
          const nome = (linha.slice(0, m.index) + ' ' + linha.slice(m.index + m[0].length)).replace(/valor atualizado|saldo|atualizado|r\$/gi, '').replace(/[,:;–-]/g, ' ').replace(/\s+/g, ' ').trim();
          if (!nome) continue;
          const parado = /^(dinheiro|em casa|em espécie|cofre)$/i.test(nome);
          const it = { nome: nome[0].toUpperCase() + nome.slice(1), banco: parado ? '' : nome, tipo: parado ? 'dinheiro' : 'outro', valor: +m[1].replace(/\./g, '').replace(',', '.') * (m[2] ? 1000 : 1), aporte: 0, existente: '',
            dono: dono === 'meu' ? '' : dono, indexador: parado ? 'parado' : 'cdi_pct', taxa: parado ? 0 : 100, liquidez: 'diaria', confianca: 'alta' };
          it.existente = parado ? '' : acharInvSaldo(Object.assign({}, it, { banco: nome }), dono);
          const ex = it.existente && d.investimentos.find(i => i.id === it.existente);
          if (ex) Object.assign(it, { nome: ex.nome, tipo: ex.tipo, indexador: ex.indexador, taxa: ex.taxa, liquidez: ex.liquidez });
          invs.push(it);
        }
        return { lancamentos: [], investimentos: invs, entidade: 'simulada' };
      }
      const hj = iso(hoje()), ont = iso(new Date(hoje().getTime() - 86400000));
      const t = (c.texto || '').toLowerCase();
      // na prévia, a IA "lê" pelo texto: palavras de investimento trazem investimentos, de gasto trazem lançamentos
      let inv = /cdb|tesouro|\blc[ia]\b|invest|apliquei|aplica[çc]|% do cdi|caixinha|rende/.test(t), cx = /gast|receb|pagu|pagar|compr|fatura|pix|mercado|boleto|conta de|sal[áa]rio/.test(t);
      if (!inv && !cx) { inv = c.dica === 'invest'; cx = !inv; }
      const lanc = !cx ? [] : /mercado/.test(t) && /jo[aã]o/.test(t) ? [
        { tipo: 'despesa', descricao: 'Mercado', valor: 45, data: hj, categoria: 'c-mercado', parcela_atual: 0, parcelas_total: 0, cartao: true, banco: 'Banco Lua', situacao: 'feito', confianca: 'alta' },
        { tipo: 'receita', descricao: 'Pix do João', valor: 150, data: hj, categoria: 'c-reembolso', parcela_atual: 0, parcelas_total: 0, cartao: false, banco: '', situacao: 'feito', confianca: 'alta' },
      ] : [
        { tipo: 'despesa', descricao: 'iFood', valor: 64.9, data: ont, categoria: 'c-restaurantes', parcela_atual: 0, parcelas_total: 0, cartao: true, banco: 'Banco Lua', situacao: 'feito', confianca: 'alta' },
        { tipo: 'despesa', descricao: 'Posto Shell', valor: 210, data: ont, categoria: 'c-transporte', parcela_atual: 0, parcelas_total: 0, cartao: true, banco: 'Banco Lua', situacao: 'feito', confianca: 'alta' },
        { tipo: 'despesa', descricao: 'Magazine Luiza', valor: 189.9, data: iso(addMeses(hoje(), -1)), categoria: 'c-compras', parcela_atual: 2, parcelas_total: 6, cartao: true, banco: 'Banco Lua', situacao: '', confianca: 'media' },
        { tipo: 'despesa', descricao: 'IPVA', valor: 1480, data: iso(addMeses(hoje(), 1)), categoria: 'c-impostos', parcela_atual: 0, parcelas_total: 0, cartao: false, banco: '', situacao: 'pendente', confianca: 'alta' },
        { tipo: 'receita', descricao: 'Pix do João', valor: 150, data: hj, categoria: 'c-reembolso', parcela_atual: 0, parcelas_total: 0, cartao: false, banco: '', situacao: 'feito', confianca: 'alta' },
      ];
      const cdb = d.investimentos.find(i => i.tipo === 'cdb');
      const invs = !inv ? [] : [
        { nome: 'CDB Sol 2028', banco: 'Banco Sol', tipo: 'cdb', valor: 15412.37, aplicado: 15000, data_valor: hj, indexador: 'cdi_pct', taxa: 112, vencimento: '2028-03-13', liquidez: 'vencimento', existente: cdb ? cdb.id : '', confianca: 'alta' },
        { nome: 'LCA Banco Mar 2027', banco: 'Banco Mar', tipo: 'lci', valor: 10250, aplicado: 10000, data_valor: hj, indexador: 'cdi_pct', taxa: 93, vencimento: '2027-09-20', liquidez: 'vencimento', existente: '', confianca: 'media' },
      ];
      if (c.modo === 'invest') return { itens: invs.length ? invs : [{ nome: 'CDB Sol 2028', banco: 'Banco Sol', tipo: 'cdb', valor: 15412.37, aplicado: 15000, data_valor: hj, indexador: 'cdi_pct', taxa: 112, vencimento: '2028-03-13', liquidez: 'vencimento', existente: cdb ? cdb.id : '', confianca: 'alta' }], entidade: 'simulada' };
      return { lancamentos: lanc, investimentos: invs, entidade: 'simulada' };
    },
  };
}
const api = DEMO ? apiDemo() : apiServidor;

let fila = Promise.resolve();
/* Desfazer um Apagar: o que a ação tirou volta para o mesmo lugar, o que ela mudou volta como era e o que ela criou
   (a linha que pula um mês de um fixo) sai. O que outro aparelho mudou depois fica. */
const LISTAS_DESFAZER = ['lancamentos', 'recorrencias', 'investimentos', 'bancos', 'beneficios', 'metas', 'categorias', 'horas'];
const fotografia = d => Object.fromEntries(LISTAS_DESFAZER.map(k => [k, clone(d[k] || [])]));
function desfazerPara(d, antes, depois) {
  const igual = (a, b) => JSON.stringify(a) === JSON.stringify(b);
  for (const k of LISTAS_DESFAZER) {
    const porId = l => new Map(l.filter(x => x && x.id != null).map(x => [x.id, x]));
    const A = porId(antes[k]), D = porId(depois[k]);
    d[k] = (d[k] || []).filter(x => !(x && x.id != null && D.has(x.id) && !A.has(x.id) && igual(x, D.get(x.id))));
    antes[k].forEach((x, i) => {
      if (!x || x.id == null) return;
      const j = d[k].findIndex(y => y.id === x.id);
      if (j < 0) { if (!D.has(x.id)) d[k].splice(Math.min(i, d[k].length), 0, clone(x)); }
      else if (!igual(x, D.get(x.id)) && igual(d[k][j], D.get(x.id))) d[k][j] = clone(x);
    });
  }
}

/* 1.192.0: outro aparelho gravou enquanto a pessoa preenchia. A mudança dela é refeita sobre os dados de lá (refeito) e, no que
   ela não mudou aqui (meu igual ao antes), fica o do outro: a janela de editar grava o cadastro inteiro, como estava ao abrir.
   No mesmo campo, vale o de quem salvou por último; uma soma (o Aplicar mais) soma nos dois. */
const CAMPOS_DADOS = ['bancos', 'investimentos', 'ajustes', 'exemplo', 'lancamentos', 'recorrencias', 'categorias', 'beneficios', 'metas', 'horas'];
const mesmoDado = (a, b) => JSON.stringify(a) === JSON.stringify(b);
const comCampos = x => !!x && typeof x === 'object' && !Array.isArray(x);
const comIds = l => Array.isArray(l) && l.every(x => comCampos(x) && x.id != null);
const porId = l => new Map(l.map(x => [x.id, x]));
function juntarDado(antes, meu, dele, refeito, topo) {
  const q = [antes, meu, dele, refeito];
  if (q.every(comIds)) {
    const [A, M, D, R] = q.map(porId);
    // o que o outro tirou de dentro do que a janela gravou inteiro (uma conta do banco), sem mudança daqui, continua fora
    const saiu = x => !topo && !D.has(x.id) && A.has(x.id) && M.has(x.id) && mesmoDado(A.get(x.id), M.get(x.id));
    const out = refeito.filter(x => !saiu(x)).map(x => A.has(x.id) && M.has(x.id) && D.has(x.id) ? juntarDado(A.get(x.id), M.get(x.id), D.get(x.id), x) : x);
    // e o que ele criou lá dentro (mais uma conta no mesmo banco) continua
    if (!topo) out.push(...dele.filter(x => !A.has(x.id) && !R.has(x.id)));
    // o outro apagou justamente o que a pessoa acabou de mudar: volta, com a mudança
    const mudei = meu.filter(x => A.has(x.id) && !mesmoDado(A.get(x.id), x));
    if (mudei.length === 1 && !D.has(mudei[0].id) && !R.has(mudei[0].id)) out.splice(Math.min(meu.indexOf(mudei[0]), out.length), 0, mudei[0]);
    return out;
  }
  if (mesmoDado(refeito, dele)) return dele;
  if (q.every(comCampos)) {
    const out = {};
    for (const k of new Set([...Object.keys(dele), ...Object.keys(refeito)])) {
      const v = juntarDado(antes[k], meu[k], dele[k], refeito[k]);
      if (v !== undefined) out[k] = v;
    }
    return out;
  }
  return mesmoDado(antes, meu) || (typeof meu !== 'number' && mesmoDado(meu, dele)) ? dele : refeito;
}
function juntarMudanca(antes, meu, dele, refeito) {
  if (refeito._zerar || refeito._hist) return refeito;
  // o mesmo fixo do mesmo mês lançado nos dois aparelhos (os dois tocaram em Paguei): fica um só
  const D = porId(dele.lancamentos), doMes = x => x.recorrencia && x.competencia ? x.recorrencia + '|' + x.competencia : '';
  const la = new Map(dele.lancamentos.filter(doMes).map(x => [doMes(x), x.id]));
  for (const x of refeito.lancamentos.filter(x => !D.has(x.id) && la.has(doMes(x)))) {
    const id = la.get(doMes(x));
    refeito.lancamentos = refeito.lancamentos.filter(y => y !== x).map(y => y.id === id ? Object.assign({}, y, x, { id }) : y);
  }
  for (const k of CAMPOS_DADOS) refeito[k] = juntarDado(antes[k], meu[k], dele[k], refeito[k], true);
  return refeito;
}

/* 1.192.0: a gravação que ficou sem resposta (a rede do celular caiu depois de o servidor gravar). A pessoa lê «Tente de novo» e
   toca de novo: sem isto, a despesa entrava duas vezes e a transferência saía em dobro. Cada gravação leva um número (pedido), e o
   servidor guarda os dos últimos; antes da seguinte, a tela pergunta se o que ficou sem resposta está lá. Está e é a mesma mudança:
   é ela, e nada é gravado de novo. Está e é outra: a tela mostra a de antes, e a pessoa confere. */
let PERDIDO = null;  // {id, antes, depois, folha}
const MUDOU_LA = 'Os dados mudaram em outro aparelho. Confira e tente de novo.', ANTES_SALVA = 'A mudança de antes foi salva. Confira e tente de novo.';
// dentro de um mut: a mudança não cabe nos dados de agora (o outro aparelho já fez, ou tirou o que ela mudava). A frase vai no aviso;
// com fecha, a janela fecha; sem, ela continua, desenhada com os dados de agora
const INV_SUMIU = 'Esse investimento foi apagado em outro aparelho.';
const recusar = (frase = MUDOU_LA, fecha = false) => { throw Object.assign(new Error(frase), { recusa: true, fecha }); };
function mesmaMudanca(antes, a, b) {  // os ids novos e a hora do relógio mudam a cada vez: não contam
  const texto = d => JSON.stringify(CAMPOS_DADOS.map(k => d[k] ?? null)), velho = texto(antes);
  const sem = d => {
    let t = texto(d).replace(/"\d{4}-\d\d-\d\dT\d\d:\d\d[^"]*"/g, '"agora"');
    const novos = [...new Set([...t.matchAll(/"(?:id|grupo)":"([^"]+)"/g)].map(m => m[1]))].filter(x => !velho.includes(`"${x}"`));
    novos.forEach((x, n) => { t = t.split(x).join('novo ' + n); });
    return t;
  };
  return sem(a) === sem(b);
}
/* Grava a mudança (mut) e mostra ok. Com desfazer, o aviso ganha o Desfazer (para os Apagar): true volta as listas como
   estavam; uma função é a mudança contrária (1.192.0). calado: o que o app grava sozinho não avisa nada, nem o erro, e só mexe no
   número do Agora. O mut pode rodar mais de uma vez (outro aparelho gravou antes): o que ele soma sai dos dados que recebe, e não
   de uma conta feita fora dele, e o recusar() dele para tudo. */
function persistir(mut, ok, desfazer, calado = false) {
  fila = fila.catch(() => {}).then(async () => {
    const mudar = d => { const n = clone(d); mut(n); if (!n._zerar) aplicarHoras(n); return n; };  // 1.150.0: as horas no salário (o servidor faz o mesmo ao gravar)
    const parar = (frase, dele, fecha = false) => {
      if (dele) { S.d = dele; render(); if (FOLHA && !fecha && !calado) pintarFolha(); }
      if (!calado) toast(frase);
      return fecha;
    };
    const vista = S.d;
    let base = vista, novo, salvo, perdido = calado ? null : PERDIDO;
    // a gravação sem resposta está nos dados do servidor? 'feita': é esta mesma mudança; 'outra': a pessoa confere antes
    const achar = dele => {
      const p = perdido;
      if (!p || !dele.pedidos.includes(p.id)) return '';
      const vi = vista.pedidos.includes(p.id);  // a tela já mostrava a de antes: noutra janela, é uma mudança nova
      PERDIDO = perdido = null;
      if (vi && p.folha !== FOLHA) return '';
      try { if (mesmaMudanca(p.antes, mudar(p.antes), p.depois)) { base = p.antes; salvo = dele; return 'feita'; } } catch (e) { /* não cabe nos dados de antes: é outra */ }
      return vi ? '' : 'outra';
    };
    if (perdido) {
      let dele;
      try { dele = normalizar(await api.state()); } catch (e) { return parar(naoDeu('Não consegui salvar.', e)); }
      if (achar(dele) === 'outra') return parar(ANTES_SALVA, dele);
    }
    if (!salvo) try { novo = mudar(base); } catch (e) { if (!e.recusa) throw e; return parar(e.message, null, e.fecha); }
    for (let vez = 1; !salvo; vez++) {
      const id = uid(), corpo = { rev: base.rev, pedido: id };
      for (const k of CAMPOS_DADOS) corpo[k] = novo[k];
      if (novo._hist) { corpo.substituir_historico = true; corpo.historico = novo._hist; }
      if (novo._zerar) corpo.zerar = true;  // Começar do zero: uma cópia em Versões anteriores antes, sem esperar os 10 minutos
      try { salvo = await api.save(corpo); }
      catch (e) {
        if (!e.conflito) {
          if (!calado) PERDIDO = { id, antes: clone(base), depois: clone(novo), folha: FOLHA };
          return parar(naoDeu('Não consegui salvar.', e));
        }
        const dele = normalizar(e.d), qual = achar(dele);
        if (qual === 'feita') break;
        if (qual === 'outra') return parar(ANTES_SALVA, dele);
        const antes = base, meu = novo;
        base = S.d = dele;
        try { novo = vez < 4 && juntarMudanca(antes, meu, base, mudar(base)); }
        catch (e2) { if (e2.recusa) return parar(e2.message, base, e2.fecha); novo = null; }
        if (!novo) return parar(MUDOU_LA, base);
        if (!novo._zerar) aplicarHoras(novo);
      }
    }
    if (!calado) PERDIDO = null;
    // a resposta perdida: só há Desfazer se ninguém gravou depois dela
    const foto = desfazer === true && (novo || salvo.rev === base.rev + 1) ? fotografia(base) : null;
    S.d = normalizar(salvo);
    if (calado && base === vista) { pintarNav(); pintarLado(); return true; }
    if (JAN.aberta) JAN.salvou = true;  // 1.121.0: a janela do CorrerIA avisa salvo ao fechar
    render();
    if (ok && foto) {
      const depois = fotografia(S.d);
      toast(ok, { rotulo: 'Desfazer', fazer: () => persistir(d => desfazerPara(d, foto, depois), 'Desfeito') });
    } else if (ok) toast(typeof ok === 'function' ? ok() : ok, typeof desfazer === 'function' ? { rotulo: 'Desfazer', fazer: () => persistir(desfazer, 'Desfeito') } : null);
    agendarDicas();
    return true;
  });
  return fila;
}

/* ------------------------------------------------------------------ tema */
function temaHA() {
  // 1.121.0: na janela do CorrerIA, o Home Assistant é a página de cima de todas (a do meio é o CorrerIA)
  for (const w of [window.parent, window.top]) {
    try {
      if (!w || w === window) continue;
      const ha = w.document.querySelector('home-assistant');
      const dm = ha && ha.hass && ha.hass.themes && ha.hass.themes.darkMode;
      if (typeof dm === 'boolean') return dm ? 'dark' : 'light';
    } catch (e) { /* fora do Home Assistant */ }
  }
  return window.matchMedia && matchMedia('(prefers-color-scheme: light)').matches ? 'light' : 'dark';
}
/* 1.193.0 (o combinado dos 8 apps; o dono: "sim para todos"): importar, restaurar e começar do zero são de quem administra o Home
   Assistant. Para os outros, esses cartões e botões não aparecem; sem saber quem é, aparecem, e o servidor decide */
function administra() {
  for (const w of [window.parent, window.top]) {
    try {
      const ha = w && w !== window && w.document.querySelector('home-assistant');
      if (ha && ha.hass && ha.hass.user && ha.hass.user.is_admin === false) return false;
    } catch (e) { /* fora do Home Assistant */ }
  }
  return true;
}
// Na prévia, o modo automático respeita o tema escolhido no visualizador.
const TEMA_HOST = document.documentElement.getAttribute('data-theme');
// a cor que vale agora: a do dia (só um "desligado" explícito desliga) ou a escolhida em Aparência
const corDiaOn = () => S.d.ajustes.cor_dia !== false;
// o azul de antes da paleta única da família vira o de agora (como no calc.py)
const CORES_ANTIGAS = { '#56AEFF': '#62B5FF' };
const corDoApp = () => { if (corDiaOn()) return corDoDia(); const c = corOk(S.d.ajustes.cor); return c ? CORES_ANTIGAS[c.toUpperCase()] || c : AJUSTES_PADRAO.cor; };
let diaDaCor = null; // o dia da cor posta por último
// o tema vale só neste aparelho (padrão da família; começa em Sistema). Quem já tinha escolhido, na versão em que o
// tema valia para a casa toda, fica com aquele até escolher outro aqui.
const TEMAS = ['auto', 'claro', 'escuro'];
const temaAqui = () => { const t = store.get('tema', null); return TEMAS.includes(t) ? t : TEMAS.includes(S.d && S.d.ajustes.tema) ? S.d.ajustes.tema : 'auto'; };
function aplicarTema() {
  if (!S.d) return;
  const a = S.d.ajustes, tema = temaAqui();
  const root = document.documentElement;
  if (DEMO && tema === 'auto') {
    if (TEMA_HOST) root.setAttribute('data-theme', TEMA_HOST); else root.removeAttribute('data-theme');
  } else {
    const t = tema === 'claro' ? 'light' : tema === 'escuro' ? 'dark' : temaHA();
    if (root.dataset.theme !== t) root.dataset.theme = t;
  }
  diaDaCor = numeroDoDia();
  root.style.setProperty('--accent', corDoApp());
  root.style.setProperty('--accent-ink', letraDaCor(corDoApp()));
  root.style.setProperty('--accent-claro', letraNoEscuro(corDoApp()));
  root.dataset.ia = a.ia === false ? 'off' : 'on';
  const meta = $('meta[name="theme-color"]');
  if (meta) meta.content = getComputedStyle(root).getPropertyValue('--bg').trim() || '#111111';
}
if (!DEMO) setInterval(() => { if (S.d && temaAqui() === 'auto') aplicarTema(); }, 2000);
// o relatório (uma página do servidor) abre no mesmo tema que o app está usando agora
/* 1.120.0 (o dono: "pq o relatório do inventaria trás e deixa o menu lateral e quando eu faço isso no do memoria e no do
   resolvia ele faz totalmente diferente?"; à escolha: "Igual ao InventarIA"): Mais › Relatório de patrimônio é uma tela do
   app (S.ui.maisTela 'relatorio'), com a barra lateral e o ‹ Mais: em cima, o Detalhar e o Baixar PDF (o PDF
   continua o do servidor); embaixo, a parte que o servidor faz (relatorio?parte=1) num Shadow DOM só dela (#rel-corpo): o
   visual do relatório não mexe no do app. REL: a escolha, a parte que chegou e as escolhas dela (data-escolhas). */
const REL = { detalhar: false, chave: null, html: '', escolhas: null };
const relQuery = (parte) => {
  const q = new URLSearchParams();
  if (REL.detalhar) q.set('detalhar', '1');
  if (parte) { q.set('parte', '1'); q.set('tema', document.documentElement.dataset.theme === 'light' ? 'claro' : 'escuro'); }
  return q.toString();
};
const REL_AVISO = t => `<p class="rel-aviso">${t}</p>`;
function dadosDaParte(t) {
  const m = /<main\b[^>]*\sdata-escolhas="([^"]*)"/.exec(String(t || ''));
  if (!m) return null;
  try { return JSON.parse(m[1].replace(/&quot;/g, '"').replace(/&#x27;|&#39;/g, "'").replace(/&lt;/g, '<').replace(/&gt;/g, '>').replace(/&amp;/g, '&')); } catch (e) { return null; }
}
// 1.192.0 (o dono: "tirar o de quem é do filtro de relatóprios"): o Relatório é da casa toda, na tela e no PDF; o De quem fica nos
// Gráficos e nas listas. Sem nenhum bem, não sobra o que escolher: só o Baixar PDF
// 1.192.0: com os dados que não abriram, o PDF sairia da casa vazia: desligado, com o porquê no lugar do relatório
const botaoPdf = (href, nome) => S.d.dados.nao_abriu ? `<button class="btn pri" disabled>${ic('download', 'ic-s')}Baixar PDF</button>`
  : `<a class="btn pri" data-a="rel-pdf" href="${href}" download="${esc(nome)}">${ic('download', 'ic-s')}Baixar PDF</a>`;
const temBensRel = () => bensOn() || S.d.investimentos.some(i => i.tipo === 'bens' && i.titular !== 'terceiros');
/* 1.199.0 (o dono: "RELATORIOS DEIXAR TER ORDEM DOS CARTÕES EM TODOS OS APPS"): embaixo de cada aba do Relatório, o botão Ordem
   dos cartões (o dos Gráficos), quando há cartões (escolhas.cartoes: os que têm o que mostrar) */
const corpoRel = R => '<div id="rel-corpo" class="rel-corpo"></div>' + (cartoesRel(R).length ? botaoOrdem('rel-ordem') : '');
const cartoesRel = R => (R.escolhas && R.escolhas.cartoes) || [];
function telaRelatorio() {
  const e = REL.escolhas || { tem_bens: temBensRel(), rotulo_det: 'Detalhar bens', pdf: 'patrimonio.pdf' }, q = relQuery(false);
  const pdf = botaoPdf(`relatorio.pdf${q ? `?${esc(q)}` : ''}`, e.pdf);
  if (!e.tem_bens) return `<div class="rel-tools rel-so-pdf">${pdf}</div>${corpoRel(REL)}`;
  // 1.127.0 (o dono: "o relatório do gerencia está com 3 linhas, criar a parte de filtros igual o padrão das outras telas e
  // principalmente do inventaria"; "o baixar pdf deve ficar do lado igual nos outros apps"): o Detalhar no Filtros, num cartão
  // (o alto das listas), e o Baixar PDF ao lado, com 280 px no computador
  const corpo = `<div class="linha-sw rel-det"><div>${tituloLinha('sofa', esc(e.rotulo_det))}<span>Um bem por linha, no relatório e no PDF.</span></div><button class="sw${REL.detalhar ? ' on' : ''}" data-a="rel-det" role="switch" aria-checked="${REL.detalhar}" aria-label="${esc(e.rotulo_det)}"></button></div>`;
  return `<div class="rel-tools">
    <div class="card alto-lista">${filtrosHtml('relatorio', REL.detalhar ? 'Bens detalhados' : 'Bens resumidos', corpo)}</div>
    ${pdf}
  </div>${corpoRel(REL)}`;
}
/* 1.143.0 (o dono: "do mesmo jeito que temos o relatório de patrimonio, quero um relatório de oportunidades e
   beneficios"): Mais › Relatório de oportunidades e benefícios, a mesma tela (S.ui.maisTela 'relob'): em cima, o Mostrar
   (Tudo, Benefícios, Oportunidades) no Filtros e o Baixar PDF; embaixo, a parte do servidor (relatorio-oportunidades?parte=1). */
const REL_OB = { mostrar: 'tudo', chave: null, html: '', escolhas: null };
const MOSTRAR_OB = [['tudo', 'Tudo', 'layers'], ['beneficios', 'Benefícios', 'gift'], ['oportunidades', 'Oportunidades', 'target']];
const relObQuery = (parte) => {
  const q = new URLSearchParams({ mostrar: REL_OB.mostrar });
  if (parte) q.set('tema', document.documentElement.dataset.theme === 'light' ? 'claro' : 'escuro'), q.set('parte', '1');
  return q.toString();
};
function telaRelatorioOB() {
  const e = REL_OB.escolhas || { mostrar: REL_OB.mostrar, pdf: 'oportunidades.pdf' };
  const corpo = grupoFil('eye', 'Mostrar', segQuem(REL_OB.mostrar, 'relob-mostrar', null, MOSTRAR_OB));
  const val = (MOSTRAR_OB.find(([k]) => k === REL_OB.mostrar) || MOSTRAR_OB[0])[1];
  return `<div class="rel-tools">
    <div class="card alto-lista">${filtrosHtml('relob', val, corpo)}</div>
    ${botaoPdf(`relatorio-oportunidades.pdf?${esc(relObQuery(false))}`, e.pdf)}
  </div>${corpoRel(REL_OB)}`;
}
// 1.166.0: Mais › Relatório › Gráficos, os mesmos dos Gráficos (o servidor desenha pelo graficos.py): o Baixar PDF e a parte
const REL_GR = { chave: null, html: '', escolhas: null, horas: false, larg: 0 };
// 1.192.0: o servidor desenha na largura do cartão do gráfico (sem o respiro; em duas colunas a partir de 900 px, o @container do
// CSS_RELATORIO), para a letra sair com 12 px; a barra de rolagem que aparece não pede tudo de novo
function largGrafRel() {
  const w = ($('#rel-corpo') || {}).clientWidth, l = w ? Math.round((w >= 900 ? (w - 18) / 2 : w) - 34) : 0;
  if (l && Math.abs(l - REL_GR.larg) > 9) REL_GR.larg = l;
  return REL_GR.larg;
}
const relGrQuery = parte => {
  const q = new URLSearchParams();
  if (REL_GR.horas && horasCfg().ligado) q.set('horas', '1');  // 1.189.0
  if (parte) q.set('tema', document.documentElement.dataset.theme === 'light' ? 'claro' : 'escuro'), q.set('parte', '1'), q.set('larg', largGrafRel());
  return q.toString();
};
/* 1.189.0 (o dono: "Apontamento de horas podem aparecer no relatório mediante opção"): com o Salário por hora ligado, o
   Filtros com a chave Apontamento de horas (desligada de início): as horas do mês passado e do mês de hoje, dia a dia, no
   fim da parte e do PDF */
function telaRelatorioGraf() {
  const e = REL_GR.escolhas || { pdf: 'graficos.pdf' }, h = horasCfg().ligado;
  const pdf = botaoPdf(`relatorio-graficos.pdf${h && REL_GR.horas ? '?horas=1' : ''}`, e.pdf);
  if (!h) return `<div class="rel-tools rel-so-pdf">${pdf}</div>${corpoRel(REL_GR)}`;
  const corpo = `<div class="linha-sw rel-det rel-horas"><div>${tituloLinha('clock', 'Apontamento de horas')}<span>As horas lançadas, dia a dia, no relatório e no PDF.</span></div><button class="sw${REL_GR.horas ? ' on' : ''}" data-a="relgr-horas" role="switch" aria-checked="${REL_GR.horas}" aria-label="Apontamento de horas"></button></div>`;
  return `<div class="rel-tools">
    <div class="card alto-lista">${filtrosHtml('relgr', REL_GR.horas ? 'Com as horas' : 'Sem as horas', corpo)}</div>
    ${pdf}
  </div>${corpoRel(REL_GR)}`;
}
// depois de cada render: o #rel-corpo é novo, então a parte vai de novo para ele; pede ao servidor quando a escolha muda
function pintarRelatorio() {
  // a tela de novo quando muda o que ela mostra (o Detalhar, o nome do PDF que o Baixar PDF dá, a Ordem dos cartões)
  const mudou = (a, b) => !a || a.pdf !== b.pdf || !!a.tem_bens !== !!b.tem_bens || !(a.cartoes || []).length !== !(b.cartoes || []).length;
  pintarParteRel(REL, 'patrimonio', 'relatorio', relQuery, mudou);
  pintarParteRel(REL_OB, 'ob', 'relatorio-oportunidades', relObQuery, mudou);
  pintarParteRel(REL_GR, 'graficos', 'relatorio-graficos', relGrQuery, mudou);
}
// 1.145.0: as abas do Relatório (o padrão das abas da família, as mesmas das Configurações)
// 1.174.0 (o dono, com o print das abas do Relatório: "não entendi o gráficos ali, renomear, Financeiro talvez?"): a aba dos
// gráficos se chama Financeiro (o id continua graficos)
const REL_ABAS = [['patrimonio', 'Patrimônio', 'wallet'], ['graficos', 'Financeiro', 'chart-column'], ['ob', 'Benefícios e oportunidades', 'target']];
const relAba = () => ['ob', 'graficos'].includes(S.ui.relAba) ? S.ui.relAba : 'patrimonio';
// 1.147.0 (o dono, com o print do Caixa: "Lançamentos fluxo e categorias são abas, deveria estar no padrão de abas igual
// das configs. Vale para todos os apps"): as abas da família num lugar só (as Configurações, o Relatório e o Caixa)
const abasHtml = (itens, atual, acao, rotulo, cls = '') => `<div class="abas-wrap${cls ? ' ' + cls : ''}"><div class="mais-abas" role="tablist" aria-label="${esc(rotulo)}">${itens.map(([k, n, i]) =>
  `<button role="tab" class="${atual === k ? 'on' : ''}" aria-selected="${atual === k}" data-a="${acao}" data-v="${k}">${ic(i, 'ic-s')}<span>${n}</span></button>`).join('')}</div>
  <span class="abas-fim esq" aria-hidden="true">${ic('back', 'ic-s')}</span><span class="abas-fim dir" aria-hidden="true">${ic('chev', 'ic-s')}</span></div>`;
const abasRelatorio = () => abasHtml(REL_ABAS, relAba(), 'rel-aba', 'Relatórios', 'rel-abas');
// R: a escolha e a parte de um relatório; aba: a do Relatório; url: a página do servidor; mudou: as escolhas novas pedem a tela de novo
function pintarParteRel(R, aba, url, query, mudou) {
  const el = document.getElementById('rel-corpo'), aqui = maisTela() === 'relatorio' && relAba() === aba;
  if (!aqui || !el) { if (!aqui) { R.chave = null; R.falhou = ''; } return; }
  const raiz = el.shadowRoot || el.attachShadow({ mode: 'open' });
  if (DEMO) { raiz.innerHTML = REL_AVISO('Na prévia, o relatório não abre.'); return; }
  const q = query(true), aj = S.d.ajustes, chave = [q, aj.relatorio_ordem, aj.relatorio_ocultos].join('|');  // 1.199.0: e a ordem da casa
  if (R.chave !== chave) {
    R.chave = chave; R.falhou = '';
    if (!R.html) R.html = REL_AVISO('Abrindo o relatório…');
    pedir(url + '?' + q).then(r => (r.ok ? r.text() : jsonOk(r))).then(t => {
      if (R.chave !== chave) return;
      const antes = R.escolhas, escolhas = dadosDaParte(t);
      if (!escolhas) throw foraDoAr('app');  // 1.192.0: outra página no lugar dele (a de entrar, a de um endereço que mudou)
      R.html = t;
      R.escolhas = escolhas;
      if (mudou(antes, escolhas)) render(); else pintarParteRel(R, aba, url, query, mudou);
    }).catch(e => {
      if (R.chave !== chave) return;
      R.html = ''; R.falhou = e.semRede ? e.curto : e.codigo === 'nao_abriu' ? naoAbriu() : 'Não consegui abrir o relatório.';
      if (e.semRede) quandoVoltar('relatorio', relDeNovo);
      pintarParteRel(R, aba, url, query, mudou);
    });
  }
  // 1.192.0 (FA-X08): o que não abriu tem onde tocar; fora do shadow, na página, para o botão ser o de sempre
  if (R.falhou) { raiz.innerHTML = '<slot></slot>'; el.innerHTML = falhaHtml(R.falhou, 'data-a="rel-de-novo"'); return; }
  if (el.firstChild) el.innerHTML = '';
  if (el.parte !== R.html) { el.parte = R.html; raiz.innerHTML = R.html; }
}
function relDeNovo() {
  for (const R of [REL, REL_OB, REL_GR]) if (R.falhou) { R.chave = null; R.falhou = ''; }
  pintarRelatorio();
}
// o Baixar PDF pela página do Home Assistant (o app do Android só baixa o que ela pede); na prévia, o aviso
function baixarPdfRelatorio(ev, a) {
  if (DEMO) { ev.preventDefault(); toast('Na prévia o PDF não é baixado.'); return; }
  try {
    const d = window.top.document, l = d.createElement('a');
    l.href = a.href; l.download = a.getAttribute('download') || ''; l.target = '_blank'; l.style.display = 'none';
    d.body.appendChild(l); l.dispatchEvent(new MouseEvent('click')); d.body.removeChild(l);
    ev.preventDefault();
    toast('Baixando o PDF…');
  } catch (e) { /* outra origem: o link baixa como sempre */ }
}
// Com a Cor do dia, o app aberto troca de cor à meia-noite sem recarregar (confere a cada minuto e ao voltar para ele).
function conferirCorDoDia() {
  if (!S.d || !corDiaOn() || numeroDoDia() === diaDaCor) return;
  if (maisTela() === 'config' && maisAba() === 'aparencia') render(); else aplicarTema();
}
// 1.192.0: e o número do Agora também muda sozinho (virou o dia, passou o horário do aviso das horas, chegou uma promoção)
function cadaMinuto() { conferirCorDoDia(); conferirNumero(); }
setInterval(cadaMinuto, 60000);
window.addEventListener('focus', cadaMinuto);
document.addEventListener('visibilitychange', () => { if (!document.hidden) cadaMinuto(); });
try { matchMedia('(prefers-color-scheme: light)').addEventListener('change', aplicarTema); } catch (e) { /* antigo */ }

/* ------------------------------------------------------------------ peças */
const toastEl = () => $('#toast');
let toastT;
/* O aviso de baixo. Com acao ({rotulo, fazer}), um botão nele (o Desfazer depois de apagar, como nos outros apps da
   família) e mais tempo na tela. */
function toast(msg, acao) {
  const el = toastEl();
  el.innerHTML = `<span class="toast-t">${esc(msg)}</span>${acao ? `<button type="button" class="toast-a">${ic(acao.icone || 'back', 'ic-s')}${esc(acao.rotulo)}</button>` : ''}`;
  el.classList.toggle('com-acao', !!acao);
  el.classList.add('on');
  clearTimeout(toastT);
  const fechar = () => { el.classList.remove('on', 'com-acao'); };
  if (acao) el.querySelector('.toast-a').onclick = () => { clearTimeout(toastT); fechar(); acao.fazer(); };
  toastT = setTimeout(fechar, acao ? 6000 : 3200);
}

// Cabeçalho no padrão EconomIA: marca com "IA" na cor do app, saudação e linha de situação.
function syncInfo() {
  const I = S.d.indices;
  const q = I.atualizado_em ? new Date(I.atualizado_em) : null;
  const hora = q ? q.toLocaleTimeString('pt-BR', { hour: '2-digit', minute: '2-digit' }) : '';
  if (I.erro) return ['erro', 'Sem conexão com o Banco Central'];
  if (I.fonte === 'manual') return ['manual', 'Índices digitados à mão'];
  if (I.fonte === 'bcb' && q) return ['', iso(q) === iso(hoje()) ? `Índices do Banco Central de hoje, ${hora}` : `Índices do Banco Central de ${fDataC(q)}`];
  // com Atualizar sozinho desligado, os do Banco Central não vêm: ficam os de partida
  return ['manual', DEMO ? 'Exemplo com os índices de outubro de 2026' : I.auto === false ? 'Índices de outubro de 2026' : 'Esperando os índices do Banco Central'];
}
// O ícone do app ao lado do nome (no alto e na barra lateral), na cor escolhida em Aparência, como no ResolvIA e no CronologIA:
// as duas plaquinhas "R$" do placar.
const iconeApp = () => `<svg class="app-ic" viewBox="0 0 32 32" aria-hidden="true">
  <rect x="2" y="5" width="13.2" height="22" rx="3.2" fill="var(--accent)"/><rect x="16.8" y="5" width="13.2" height="22" rx="3.2" fill="var(--accent)"/>
  <rect x="2" y="5" width="28" height="11" rx="3.2" fill="#fff" fill-opacity=".16"/>
  <path d="M2 16h2.4M12.8 16h2.4M16.8 16h2.4M27.6 16h2.4" stroke="var(--bg)" stroke-width="1.6"/>
  <text x="8.6" y="23.2" text-anchor="middle" font-family="Barlow Condensed, Arial Narrow, sans-serif" font-weight="700" font-size="18.5" fill="var(--on-accent)">R</text>
  <text x="23.4" y="23.2" text-anchor="middle" font-family="Barlow Condensed, Arial Narrow, sans-serif" font-weight="700" font-size="18.5" fill="var(--on-accent)">$</text></svg>`;
// 1.111.0 (o dono: "pode eliminar para sempre essa linha… ocupa espaço desnecessário, em todos os apps"): a linha embaixo do
// título só aparece sem conexão com o Banco Central
// status: [classe, texto] da linha embaixo do título (sem ele, a dos índices; false, sem a linha);
// volta: numa tela de Mais, o caminho de volta para o menu no alto ("‹ Mais"), como no InventarIA
// 1.71.0 (padrão da família): o título de cada tela com o ícone (o da aba de baixo ou o da linha do Mais), como as seções
const ICONE_TELA = { Agora: 'clock', Caixa: 'fluxo', Investimentos: 'trend', Mais: 'dots', Bancos: 'bank', Fixos: 'repeat', Categorias: 'tag', 'Índices e oportunidades': 'trend', 'Benefícios': 'gift', 'Configurações': 'sliders', Sobre: 'info', 'Relatório': 'clipboard-list', 'Gráficos': 'chart-column' };
function cabecalho(titulo, acoes = '', status = null, volta = false) {
  const [cls, txt] = status || syncInfo();
  return `<header class="cab"><div class="cab-topo"><p class="eyebrow"><button type="button" class="brand marca" data-a="tab" data-v="inicio" tabindex="-1" aria-label="Ir para o Agora" title="Agora">${iconeApp()}Gerenc<span>IA</span></button>${S.usuario ? `<span class="eb-sep"> · </span>Olá, ${esc(S.usuario.split(' ')[0])}` : ''}</p>${botaoChat()}${botaoFalar()}</div>
    ${volta ? `<button class="uplink${volta === 'lateral' ? ' na-lateral' : ''}" data-a="mais-volta">${ic('chevL', 'ic-s')}Mais</button>` : ''}
    ${titulo || acoes ? `<div class="cab-linha"><h1>${ICONE_TELA[titulo] ? `<span class="mais-ic" aria-hidden="true">${ic(ICONE_TELA[titulo])}</span>` : ''}${titulo}</h1>${acoes}</div>` : ''}${acoesTopo(acoes)}</header>
    ${status === null && cls === 'erro' ? `<p class="sync ${cls}"><span class="dot" aria-hidden="true"></span><span>${txt}</span></p>` : ''}`;
}

// No computador, as ações ficam no alto à direita, como no ResolvIA e no CronologIA: Conversar, Falar, esconder valores e Adicionar.
// 1.174.0 (o dono: "tirar esse botão ler com ia no gerencia, ele já aparece no adicionar"): o Ler com IA saiu daqui; fica no
// Adicionar (e o dos investimentos, na tela deles)
function acoesTopo(acoes) {
  const olho = /data-a="olho"/.test(acoes)
    ? `<button class="mic-top olho-top" data-a="olho" aria-label="${S.oculto ? 'Mostrar' : 'Esconder'} valores" title="${S.oculto ? 'Mostrar' : 'Esconder'} valores">${ic(S.oculto ? 'eyeOff' : 'eye')}<span class="top-lbl">${S.oculto ? 'Mostrar' : 'Esconder'} valores</span></button>` : ''; // 1.127.1 (o dono: "esse olho ali coloca na cor do tema e coloca o label")
  return `<div class="top-acts">${botaoChat()}${botaoFalar()}${olho}
    <button class="btn nova" data-a="novo" ${attrsAdicionar()}>${ic('plus', 'ic-s')}Adicionar</button></div>`;
}

// Placar de cotações com plaquinhas que viram (split-flap): o destaque principal do Início.
let PLACAR_ULTIMO = null;
function placar({ cab, data, valor, palavra, cols, texto, rotulo }) {
  const chars = [...valor];
  const sep = ch => ch === '.' || ch === ',';
  const nSep = chars.filter(sep).length;
  const n = (chars.length - nSep) + nSep * 0.32 + (palavra ? 0 : 0.9);
  const vira = PLACAR_ULTIMO !== valor;
  PLACAR_ULTIMO = valor;
  let i = 0;
  const plaquinhas = chars.map((ch, k) => sep(ch)
    ? `<span class="flap ponto"><span>${ch}</span></span>`
    : `<span class="flap${palavra && k >= chars.length - 2 ? ' acento' : ''}" style="--i:${i++}"><span>${esc(ch)}</span></span>`).join('');
  return `<section class="placar${vira ? ' vira' : ''}">
    <div class="placar-cab"><span class="led" aria-hidden="true"></span><span>${cab}</span><span class="dt">${data}</span></div>
    <div class="placar-num" style="--n:${n.toFixed(2)}" role="img" aria-label="${esc(rotulo || valor)}">${palavra ? '' : '<span class="moeda" aria-hidden="true">R$</span>'}${plaquinhas}</div>
    ${texto ? `<p class="placar-txt">${texto}</p>`
      : `<div class="placar-cols">${cols.map(([k, v, ac]) => `<div><span>${k}</span><b${ac ? ` class="${ac === true ? 'acento' : ac}"` : ''}>${v}</b></div>`).join('')}</div>`}
  </section>`;
}

function tagDono(i) {
  return i.titular === 'terceiros'
    ? `<span class="tag terc">${ic('users')}De ${esc(dono(i))}</span>`
    : `<span class="tag meu">${ic('user')}Meu</span>`;
}

function quandoVence(dias) {
  if (dias < 0) return 'venceu';
  if (dias === 0) return 'hoje';
  if (dias === 1) return 'amanhã';
  return `em ${dias} dias`;
}

/* ------------------------------------------------------------------ Início */
function telaInicio() {
  const d = S.d;
  if (!d.investimentos.length && !temCaixa()) return telaBoasVindas();
  const h = hoje();
  const t = totais();
  const olho = `<button class="icbtn" data-a="olho" aria-label="${S.oculto ? 'Mostrar' : 'Esconder'} valores">${ic(S.oculto ? 'eyeOff' : 'eye')}</button>`;
  let html = cabecalho('Agora', olho) + cardDadosAviso();
  if (d.exemplo) html += avisoExemplo();
  // 1.177.0 (o dono: «colocar o botão procurar acima do resumo, igual fizemos nos outros apps, talvez até o abrir e fechar tudo
  // logo acima dele do procurar, bem igual dos apps»; «no agora do inventaria e gerencia, colocar ordem dos cards»): o alto fixo,
  // como no InventarIA (o hero e o hero-side): o placar e, ao lado dele no computador, o Procurar com o Abrir tudo e o Fechar
  // tudo à direita (saiu a linha fina solta do alto, a .agora-dobrar) e o Resumo embaixo dele; depois, os cartões na Ordem dos
  // cartões (o cartoesAgora) e, no fim, o botão dela. Com algo escrito no Procurar, os achados no lugar do Resumo e dos cartões.
  const q = dobraTxt(S.ui.agoraBusca);
  if (!d.investimentos.length) {
    const r = resumoMes(compHoje());
    html += `<div class="ini-g so-caixa">${placar({ cab: 'Saldo em caixa', data: fData(h), valor: numf(saldoCaixa(), 0), rotulo: `Saldo em caixa de ${brl(saldoCaixa(), 0)}`,
      cols: [['Entrou', brl(r.entrou, 0), 'ent'], ['Saiu', brl(r.saiu, 0), 'sai'], [...sobrou(r.sobra), true]] })}<div class="ini-lado">${buscaAgora()}</div></div>`;
    if (q) return html + achadosAgora(q);
    // sem investimentos, o placar é o caixa: sem o Caixa do mês
    return html + cartoesAgora({ horas: cardHoras() || null, fim: cardFimDoMes(), caixa: null, dicas: dicasAgora(), avisos: cardAvisos(avisosAgora(h)) });
  }

  // o patrimônio é só o seu: investimentos seus e, com o InventarIA, os bens da casa (o dinheiro de terceiros fica de fora)
  const B = bensOn() ? S.bens : null;
  // bens: os do InventarIA e os seus cadastrados aqui (tipo Bens, um carro…); perdem valor e não contam como investido
  const meus = porEscopo('meu'), meusInv = meus.filter(i => i.tipo !== 'bens'), tm = totais(meusInv);
  const bensT = (B ? B.hoje : 0) + meus.filter(i => i.tipo === 'bens').reduce((a, i) => a + valorHoje(i), 0), pat = tm.total + bensT;
  const topo = placar({
    cab: 'Patrimônio', data: fData(h), valor: numf(pat, 0), rotulo: `Patrimônio de ${brl(pat, 0)}`,
    cols: bensT > 0 ? [
      ['Investido', brl(tm.total, 0), 'meu'],
      ['Bens', brl(bensT, 0)],
      ['Por mês', (S.oculto ? '' : '+') + brl(tm.mes, 0), true],
    ] : [
      ['Investimentos', String(meusInv.length)],
      ['Bancos', String(new Set(meusInv.map(i => i.banco).filter(Boolean)).size)],
      ['Por mês', (S.oculto ? '' : '+') + brl(tm.mes, 0), true],
    ],
  });
  if (q) return html + `<div class="ini-g">${topo}<div class="ini-lado">${buscaAgora()}</div></div>` + achadosAgora(q);

  // destaques
  const rows = [];
  // 1.69.0: só o rendimento do que é seu (o de terceiros fica no Invest, filtro Terceiros); sem nada seu, sem a linha
  if (tm.total > 0) rows.push(`<button class="hl-row" data-a="inv-modo" data-v="evolucao"><div><div class="hl-k">${ic('trend', 'ic-s')}Rende por mês</div>
    <div class="hl-v">Média de ${pct(tm.rMed * 100)}% a.a.</div></div><div class="hl-n">${brl(tm.mes, 0)}<small>antes do IR</small></div></button>`);
  const fixos = d.investimentos.filter(i => i.indexador !== 'estimado' && i.indexador !== 'parado');
  if (fixos.length) {
    const melhor = fixos.reduce((a, b) => taxaAnual(b) > taxaAnual(a) ? b : a);
    rows.push(`<button class="hl-row" data-a="inv" data-id="${melhor.id}"><div><div class="hl-k">${ic('percent', 'ic-s')}Melhor rendimento</div>
      <div class="hl-v">${esc(melhor.nome)}</div></div><div class="hl-n">${pct(taxaAnual(melhor) * 100)}%<small>${esc(rotuloTaxa(melhor))}</small></div></button>`);
  }
  const comVenc = vencendo(h);
  if (comVenc.length) {
    const { i, dt } = comVenc[0];
    const dias = diasEntre(h, dt);
    rows.push(`<button class="hl-row" data-a="inv" data-id="${i.id}"><div><div class="hl-k">${ic('calendar', 'ic-s')}Vence primeiro</div>
      <div class="hl-v">${esc(i.nome)}</div></div><div class="hl-n${dias <= 30 ? ' alerta' : ''}">${dias <= 90 ? quandoVence(dias) : fData(dt)}<small>${brl(valorHoje(i), 0)}</small></div></button>`);
  }
  if (B) rows.push(`<button class="hl-row" data-a="bens"><div><div class="hl-k">${ic('sofa', 'ic-s')}Bens da casa</div>
      <div class="hl-v">${plural(B.n, 'item', 'itens')} no InventarIA</div></div><div class="hl-n">${brl(B.hoje, 0)}<small>${varAno(B.perde_ano)}</small></div></button>`);
  const pb = {};
  for (const i of d.investimentos) pb[i.banco || ''] = (pb[i.banco || ''] || 0) + valorHoje(i);
  const [bId, bVal] = Object.entries(pb).sort((a, b) => b[1] - a[1])[0] || [];
  if (bVal) {
    rows.push(`<button class="hl-row" data-a="graf-comp" data-v="banco"><div><div class="hl-k">${ic('bank', 'ic-s')}Maior banco</div>
      <div class="hl-v">${esc(bancoDe(bId)?.nome || 'Sem banco')}</div></div><div class="hl-n">${pct(Math.round(bVal / t.total * 100))}%<small>${brl(bVal, 0)}</small></div></button>`);
  }
  const alvo = meus.length ? meus : d.investimentos;
  const apM = aporteMensal();
  const pr = projetar(alvo, 1, apM, false).pts;
  const ganho = pr[12].valor - pr[0].valor;
  rows.push(`<button class="hl-row" data-a="inv-modo" data-v="evolucao"><div><div class="hl-k">${ic('chart', 'ic-s')}${meus.length ? 'Seu dinheiro em 1 ano' : 'Em 1 ano'}</div>
    <div class="hl-v">${apM ? `Com aporte de ${brl(apM, 0)} por mês` : 'Sem novos aportes'}</div></div><div class="hl-n">${brl(pr[12].valor, 0)}<small>+${brl(ganho, 0)}</small></div></button>`);
  // 1.156.0 (o dono, com o print dos destaques do Agora: "deve estar dentro de um card retraivel de resumo"): o cartão
  // Resumo, que fecha pelo título como os outros (o aplicarDobras, pelo id)
  const resumo = `<section class="card flush hl-card" id="ini-resumo"><div class="rot">${rotIc('table')}<span class="rot-t">Resumo</span></div><div class="hl">${rows.join('')}</div></section>`;
  html += `<div class="ini-g">${topo}<div class="ini-lado">${buscaAgora()}${resumo}</div></div>`;

  // o dinheiro de terceiros fica no Invest (filtro Terceiros), fora do Início (desde a 1.47.0)

  // 1.148.0 / 1.149.0 / 1.152.0: as Horas, o Fim do mês, o Caixa do mês e as Dicas, os Avisos por último (a ordem de sempre)
  return html + cartoesAgora({ horas: cardHoras() || null, fim: temCaixa() ? cardFimDoMes() : null, caixa: temCaixa() ? cardCaixaInicio() : null,
    dicas: dicasAgora(), avisos: cardAvisos(avisosAgora(h)) });
}
// os investimentos que ainda vão vencer, o mais perto primeiro
const vencendo = h => S.d.investimentos.map(i => ({ i, dt: pData(i.vencimento) })).filter(x => x.dt && x.dt >= h).sort((a, b) => a.dt - b.dt);
const cardAvisos = av => av.length ? `<div class="card flush avisos"><div class="rot">${rotIc('alert', 'aviso')}<span class="rot-t">Avisos</span></div>${av.map(x => x.html).join('')}</div>` : '';
/* 1.192.0 (o dono, com o print do Agora no menu do lado: "aqui no agora do gerencia, mostrar ops vencidos, se falta apontametno
   de horas em dia que deveria ter horas apontadas (dias de semana)..."; "avisos pendentes de verifcação"; e a regra da família:
   "vamos entender aquele numero que aparece no agora em vermelho por: tudo que eu preciso tomar alguma ação"): os Avisos e o
   número em vermelho do Agora (no menu do lado e na barra de baixo) saem desta lista, e um nunca discorda do outro. Cada aviso
   é {n, html}: n é quanto ele soma no número, 0 no que só avisa (a conta dos próximos dias, a fatura que a IA está lendo). */
function avisosAgora(h = hoje()) {
  if (!S.d || (!S.d.investimentos.length && !temCaixa())) return [];
  return [...avisosEmail(), ...avisosCaixa(h), ...avisosHoras(), ...avisosInv(h), ...avisosBeneficios(h)];
}
// uma linha dos Avisos: o ícone (com a cor), o título, a frase e, no fim, o valor
const aviso = (n, acao, tom, icone, titulo, texto, valor = '') => ({ n, html: `<button class="op" ${acao}><div class="op-ic ${tom}">${ic(icone)}</div>
  <div class="op-t"><b>${titulo}</b><span>${esc(texto)}</span></div>${valor}${ic('chev', 'chev')}</button>` });
// o número: com os Avisos escondidos na Ordem dos cartões, nenhum
const numeroAgora = () => !S.d || cartoesGraf(S.d.ajustes.agora_ocultos, AGORA_IDS).includes('avisos') ? 0 : avisosAgora().reduce((a, x) => a + x.n, 0);
let NUMERO = 0;  // o que está à vista (o pintarNav)
const seloAgora = () => NUMERO ? `<span class="side-badge" aria-hidden="true">${NUMERO > 99 ? '99+' : NUMERO}</span>` : '';
const falaAgora = () => NUMERO ? ` aria-label="Agora: ${NUMERO === 1 ? '1 item precisa' : `${NUMERO} itens precisam`} de atenção"` : '';
// de minuto em minuto e ao voltar para o app (cadaMinuto): o número mudou?
function conferirNumero() {
  if (!S.d || numeroAgora() === NUMERO) return;
  if (S.ui.tab === 'inicio' && !FOLHA) render(); else { pintarNav(); pintarLado(); }
}
// os dos investimentos: os que venceram, os que vencem hoje (os de amanhã avisam, sem contar), os que estão sem atualizar e os
// índices parados. 1.69.0: o que vai vencer só avisa na véspera e no dia; 1.192.0: todos os do dia, e não só o primeiro
function avisosInv(h) {
  const l = S.d.investimentos, nomes = xs => xs.map(i => i.nome).join(', '), do1 = xs => `data-a="inv" data-id="${xs[0].id}"`;
  if (!l.length) return [];
  const av = [], vencidos = l.filter(i => { const v = pData(i.vencimento); return v && v < h; });
  if (vencidos.length) av.push(aviso(vencidos.length, do1(vencidos), 'alerta', 'alert', vencidos.length === 1 ? 'Um investimento venceu' : `${vencidos.length} investimentos venceram`, nomes(vencidos)));
  for (const dias of [0, 1]) {
    const xs = vencendo(h).filter(x => diasEntre(h, x.dt) === dias).map(x => x.i);
    if (xs.length) av.push(aviso(dias ? 0 : xs.length, do1(xs), 'terc', 'calendar', `${xs.length === 1 ? 'Vence' : 'Vencem'} ${quandoVence(dias)}`,
      `${nomes(xs)} · decida para onde vai o dinheiro`, `<div class="op-n">${brl(xs.reduce((a, i) => a + valorHoje(i), 0), 0)}</div>`));
  }
  const velhos = l.filter(i => i.indexador !== 'parado' && diasEntre(pData(i.data_valor) || h, h) > 60);
  if (velhos.length) av.push(aviso(velhos.length, do1(velhos), 'neutro', 'clock', 'Atualize os valores', `${velhos.length === 1 ? velhos[0].nome + ' está' : velhos.length + ' investimentos estão'} sem atualizar há mais de 2 meses`,
    `<div class="op-n">${velhos.length}</div>`));
  // Avisos são só o que pede uma ação (1.56.1): os índices ficam em Mais › Invest e só entram aqui parados há mais de
  // 3 dias (o Banco Central sem responder), para conferir ou digitar à mão; sem nada a fazer, nenhum cartão
  const ind = avisoIndices(S.d.indices, h);
  return ind ? av.concat({ n: 1, html: ind }) : av;
}
// as Dicas existem com o caixa e a opção ligada; sem dica hoje, o cartão fica de fora, mas a Ordem dos cartões o mostra
const dicasAgora = () => temCaixa() && S.d.ajustes.dicas !== false ? cardDicas() : null;
// 1.177.0: o Procurar do Agora, igual aos outros do app (o do Caixa: a lupa, «Procurar» e o X no fim, com algo escrito), com o
// Abrir tudo e o Fechar tudo dos cartões que fecham à direita (o PADROES.md, «Abrir tudo e Fechar tudo»: na linha da busca)
function buscaAgora() {
  const v = S.ui.agoraBusca || '';
  return `<div class="busca-linha ini-busca-linha"><div class="busca ini-busca">${ic('search', 'ic-s')}<input id="ini-q" type="search" data-ui="ini-busca" value="${esc(v)}" placeholder="Procurar" autocomplete="off" enterkeyhint="search" aria-label="Procurar nos lançamentos${S.d.investimentos.length ? ' e nos investimentos' : ''}"><kbd aria-hidden="true">/</kbd>
    ${v ? `<button class="icbtn mini" data-a="ini-busca-limpar" aria-label="Limpar a busca">${ic('x', 'ic-s')}</button>` : ''}</div><button type="button" class="dobrar-tudo" data-cabecas=".card > .rot" data-escopo="#app" data-min="1" hidden></button></div>`;
}
// O que o Procurar acha: os lançamentos (o achaLanc do Caixa) do primeiro mês até o que vem, os mais novos primeiro, e os
// investimentos (o que o Procurar da Carteira olha), cada grupo no seu cartão; um toque abre o lançamento ou o investimento
const AGORA_ACHA = 30;
function achadosAgora(q) {
  const d = S.d, fim = addYm(compHoje(), 1);
  const ini = d.lancamentos.filter(l => !l.pulado).map(l => compYm(dataCaixa(l))).reduce((a, b) => b < a ? b : a, compHoje());
  const ls = temCaixa() ? lancamentosEntre(ini, fim).filter(l => achaLanc(l, q)).sort((a, b) => a.dc < b.dc ? 1 : a.dc > b.dc ? -1 : 0) : [];
  const invs = d.investimentos.filter(i => temTudo(dobraTxt([i.nome, bancoDe(i.banco)?.nome, tipoDe(i.tipo).nome, dono(i), i.obs].join(' ')), q))
    .map(i => ({ i, v: valorHoje(i) })).sort((a, b) => b.v - a.v);
  if (!ls.length && !invs.length) return `<div class="vazio ini-nada">${nadaAchado('data-a="ini-busca-limpar"')}</div>`;
  const C = {};
  if (ls.length) C.lanc = `<section class="card ini-achados" id="ini-achados-lanc"><div class="rot">${rotIc('receipt')}<span class="rot-t">Lançamentos</span><b>${ls.length}</b></div>
    <div class="ini-achados-l">${ls.slice(0, AGORA_ACHA).map(l => linhaLanc(l, false, { data: true, ano: true })).join('')}</div>
    ${ls.length > AGORA_ACHA ? `<p class="nota ini-mais">Os ${AGORA_ACHA} mais recentes de ${ls.length}.</p>` : ''}</section>`;
  if (invs.length) C.inv = `<section class="card ini-achados" id="ini-achados-inv"><div class="rot">${rotIc('wallet')}<span class="rot-t">Investimentos</span><b>${invs.length}</b></div>
    <div class="ini-achados-l">${invs.map(x => cardInv(x.i, x.v)).join('')}</div></section>`;
  return `<div data-resultados>${gradeAgora(Object.keys(C), C)}</div>`;
}
// A grade dos cartões de baixo: no computador, em linhas de dois, os dois com a altura do maior (o mesmo vão das colunas do
// placar e do Resumo); os Avisos na largura toda, com duas colunas por dentro, e o que fica sozinho numa linha também
function gradeAgora(ids, C) {
  let h = '', col = 0;
  ids.forEach((id, k) => {
    const largo = id === 'avisos', so = !largo && col === 0 && (k + 1 >= ids.length || ids[k + 1] === 'avisos');
    h += `<div class="ini-c${largo || so ? ' ini-larga' : ''}" data-agora="${id}">${C[id]}</div>`;
    col = largo || so ? 0 : 1 - col;
  });
  return h ? `<div class="ini-cards">${h}</div>` : '';
}
// Os cartões na Ordem dos cartões, sem os escondidos; null é o cartão que esta casa não tem (fora da janela) e '' o que não
// tem nada hoje (na janela, fora da tela). No fim, o botão da Ordem dos cartões (o dos Gráficos)
function cartoesAgora(C) {
  const aj = S.d.ajustes, oc = new Set(cartoesGraf(aj.agora_ocultos, AGORA_IDS));
  AGORA_VISTOS = ordemGraficos(aj.agora_ordem, AGORA_IDS).filter(id => C[id] != null);
  const ids = graficosAMostrar({ graficos_ordem: aj.agora_ordem, graficos_ocultos: aj.agora_ocultos }, AGORA_IDS).filter(id => C[id]);
  const vazio = !ids.length && AGORA_VISTOS.some(id => oc.has(id) && C[id]) ? '<div class="vazio">Todos os cartões estão escondidos. Mostre algum em Ordem dos cartões.</div>' : '';
  return gradeAgora(ids, C) + vazio + botaoOrdem('agora-ordem');
}

function avisoIndices(I, h) {
  const em = I && I.fonte === 'bcb' && I.auto !== false && I.atualizado_em ? new Date(I.atualizado_em) : null;
  if (!em || isNaN(em) || diasEntre(em, h) <= 3) return '';
  return `<button class="op" data-a="tab" data-v="mais" data-ancora="indices"><div class="op-ic alerta">${ic('trend')}</div>
    <div class="op-t"><b>Índices sem atualizar</b><span>${I.erro ? 'O Banco Central não responde' : 'Sem os do Banco Central'} desde ${fDataC(em)}</span></div>${ic('chev', 'chev')}</button>`;
}
// 1.98.0: a previsão de gastos do mês (a conta é do servidor, calc.previsao_mes; pedida de novo quando os dados mudam)
function pedirPrevisao() {
  if (S.previsaoRev === S.d.rev) return;
  S.previsaoRev = S.d.rev;
  api.previsao().then(p => { S.previsao = p && p.mes === compHoje() ? p : null; if (S.ui.tab === 'inicio' && !FOLHA) render(); })
    .catch(e => { S.previsao = null; if (e.semRede) quandoVoltar('previsao', () => { S.previsaoRev = null; pedirPrevisao(); }); });
}
function linhaPrevisao() {
  const p = S.previsao;
  if (!p || !(p.previsto > 0)) return '';
  const dif = p.media > 0 ? Math.round((p.previsto - p.media) / p.media * 100) : null;
  return `<div class="cx-card-pe cx-prev" id="cx-previsao"><span>Gasto previsto no mês <b>${brl(p.previsto, 0)}</b>${dif == null ? '' : ` · ${Math.abs(dif)}% ${dif >= 0 ? 'acima' : 'abaixo'} da média`}</span></div>`;
}
// 1.149.0 (o dono: "Criar um card bonito com a previsão para o final do mês, se sobrar dinheiro uma cor, se faltar outra, para
// que fique bem evidente no agora se estou indo bem ou não para o mês atual"): o que entra no mês menos o que sai, pela data do
// caixa, e menos o dia a dia que ainda deve vir (o dia_a_dia do calc.previsao_mes, pedido ao servidor); a conta do calc.fim_do_mes
function fimDoMes(ym = compHoje()) {
  const r = resumoMes(ym), p = S.previsao && S.previsao.mes === ym ? S.previsao : null;
  const dia = p ? Math.max(0, +p.dia_a_dia || 0) : 0, ent = r.entrou + r.aEntrar, sai = r.saiu + r.aSair;
  return Object.assign({}, r, { ent, sai, dia, res: round2(ent - sai - dia) });
}
// 1.152.0 (o dono, com o print do Agora: "Horas de dezembro deixa acima do fim de dezembro"): as Horas antes do Fim do mês (1.177.0:
// a ordem de sempre do AGORA_CARTOES; no computador, os dois lado a lado)
function cardFimDoMes() {
  if (!temCaixa()) return '';
  pedirPrevisao();
  const ym = compHoje(), f = fimDoMes(ym), h = hoje();
  if (!f.ent && !f.sai && !f.dia) return '';
  const r0 = Math.round(f.res), cls = r0 < 0 ? 'falta' : 'sobra';
  const diz = r0 > 0 ? 'Vai sobrar' : r0 < 0 ? 'Vai faltar' : 'Fecha no zero', valor = brl(Math.abs(f.res), 0);
  // 1.150.0: com O mês fecha, o mês acaba no dia escolhido (ou no salário)
  const dias = Math.max(0, diasEntre(h, pData(fimComp(ym))));
  const quando = (dias > 1 ? `Faltam ${dias} dias` : dias === 1 ? 'Falta 1 dia' : 'Último dia do mês')
    + (compOn() ? ` · fecha em ${diaMes(fimComp(ym))}${fechaCfg().modo === 'salario' ? ', com o salário' : ''}` : '');
  const escala = Math.max(f.ent, f.sai + f.dia, 1), w = v => `${(Math.max(0, v) / escala * 100).toFixed(2)}%`;
  const partes = l => l.filter(x => x[0] > 0.004).map(x => `${brl(x[0], 0)} ${x[1]}`).join(' · ');
  // 1.170.0: o caixa que fica negativo em algum dia do mês (o caixaDoMes, o sinal do Saldo em caixa), numa linha, em vermelho
  const cm = caixaDoMes(h);
  const linha = (k, nome, total, barras, txt) => `<div class="fim-b ${k}"><div class="fim-bk"><span>${nome}</span><b>${brl(total, 0)}</b></div>
    <div class="fim-trilho" aria-hidden="true">${barras}</div>${txt ? `<small>${txt}</small>` : ''}</div>`;
  return `<div class="card fim-mes ${cls}" id="fim-mes"><div class="rot">${rotIc(r0 < 0 ? 'trendDown' : 'trend', cls)}<span class="rot-t">Fim de ${MESES_LONGOS[+ym.slice(5) - 1]}</span>
      <b class="fim-rv">${r0 ? (r0 > 0 ? '+' : '−') + valor : valor}</b></div>
    <div class="fim-hero"><span class="fim-diz">${diz}</span><b class="fim-v">${valor}</b><span class="fim-q">${quando}</span></div>
    ${linhaCaixaNegativo(cm, 'fim-neg')}
    ${linha('ent', 'Entra', f.ent, `<i class="ja" style="width:${w(f.entrou)}"></i><i class="vem" style="width:${w(f.aEntrar)}"></i>`,
      partes([[f.entrou, 'já entrou'], [f.aEntrar, 'a receber']]))}
    ${linha('sai', 'Sai', f.sai + f.dia, `<i class="ja" style="width:${w(f.saiu)}"></i><i class="vem" style="width:${w(f.aSair)}"></i><i class="dia" style="width:${w(f.dia)}"></i>`,
      partes([[f.saiu, 'já saiu'], [f.aSair, 'a pagar'], [f.dia, 'do dia a dia']]))}</div>`;
}
// 1.170.0: a frase do caixa negativo (a do Saldo em caixa), só quando ele fica negativo: no Agora (o Fim do mês) e no Resumo
// dos Gráficos, com o sinal de ruim
const linhaCaixaNegativo = (cm, cls) => cm && cm.sinal === 'ruim' ? `<span class="${cls} ruim">${ic('alert', 'ic-s')}${cm.texto}</span>` : '';
function cardCaixaInicio() {
  const ym = compHoje(), r = resumoMes(ym), falta = r.sobra < -0.004;
  pedirPrevisao();
  const faixa = compOn() ? `<small class="comp-faixa">${faixaComp(ym)}</small>` : '';
  const entTot = Math.max(0, (+r.entrou || 0) + (+r.aEntrar || 0));
  const saiTot = Math.max(0, (+r.saiu || 0) + (+r.aSair || 0));
  const teto = Math.max(entTot, saiTot, 1);
  const wPct = v => Math.max(0, Math.min(100, Math.round((Math.max(0, +v || 0) / teto) * 1000) / 10));
  const entJa = wPct(r.entrou), entVem = Math.min(100 - entJa, wPct(r.aEntrar));
  const saiJa = wPct(r.saiu), saiVem = Math.min(100 - saiJa, wPct(r.aSair));
  // anel visual de saúde do mês (sobre o total previsto de entradas; se não há entradas, mostra 0%)
  const pctLivre = entTot > 0 ? Math.max(0, Math.min(100, Math.round(((entTot - saiTot) / entTot) * 100))) : (saiTot > 0 ? 0 : 100);
  const pctGasto = entTot > 0 ? Math.min(100, Math.round((saiTot / entTot) * 100)) : (saiTot > 0 ? 100 : 0);
  const circ = 157.08;
  const dash = Math.round(((pctLivre / 100) * circ) * 10) / 10;
  const ringCor = falta || r.previsto < -0.004 ? 'var(--danger)' : pctLivre < 20 ? 'var(--terc)' : 'var(--good)';
  const ringHtml = (entTot > 0 || saiTot > 0)
    ? `<div class="cxv-ring" aria-hidden="true"><svg viewBox="0 0 64 64"><circle class="cxv-rt" cx="32" cy="32" r="25"/><circle class="cxv-rf" cx="32" cy="32" r="25" style="stroke:${ringCor};stroke-dasharray:${dash} ${circ}"/></svg><div class="cxv-rn"><b>${pctLivre}%</b><span>livre</span></div></div>`
    : '';
  const barra = (ja, vem) => `<div class="cxv-bar" aria-hidden="true"><i class="ja" style="width:${ja}%"></i><i class="vem" style="width:${vem}%"></i></div>`;
  const linha = (k, icone, nome, v, sub, extra = '') => `<div class="cxv-l ${k}"><span class="cxv-ic" aria-hidden="true">${ic(icone)}</span>
      <span class="cxv-k">${nome}</span><b class="cxv-v">${v}</b>${sub ? `<small class="cxv-s">${sub}</small>` : ''}${extra}</div>`;
  const balHtml = (entTot > 0 || saiTot > 0)
    ? `<div class="cxv-bal"><div class="cxv-bal-top"><span>Comprometido <b>${pctGasto}%</b></span><span>Livre <b>${pctLivre}%</b></span></div>
        <div class="cxv-bal-track" aria-hidden="true"><i class="sai" style="width:${pctGasto}%"></i><i class="sob" style="width:${Math.max(0, 100 - pctGasto)}%"></i></div></div>`
    : '';
  return `<div class="card cx-card cx-valores${falta ? ' falta' : ''}"><div class="rot">${rotIc('fluxo', falta ? 'falta' : 'sobra')}<span class="rot-t">Caixa de ${MESES_LONGOS[+ym.slice(5) - 1]}${faixa}</span>
      <b class="cx-rv">${brlG(r.sobra)}</b></div>
    <div class="cxv">${linha('ent', 'plus', 'Entrou', brl(r.entrou, 0), r.aEntrar ? `+ ${brl(r.aEntrar, 0)} a receber` : '', barra(entJa, entVem))}
      ${linha('sai', 'minus', 'Saiu', brl(r.saiu, 0), r.aSair ? `+ ${brl(r.aSair, 0)} a pagar` : '', barra(saiJa, saiVem))}
      ${linha('sob', 'wallet', ...sobrou(r.sobra), `previsto ${brlG(r.previsto)}`, ringHtml)}${balHtml}</div>
    <div class="cx-card-pes">${linhaPrevisao()}<button class="cx-card-pe cx-saldo-pe" data-a="tab" data-v="caixa"><span>Saldo hoje <b>${brl(saldoCaixa(), 0)}</b> · ${compOn() ? 'em ' + diaMes(fimComp(ym)) : 'fim do mês'} <b>${brl(saldoPrevisto(ym), 0)}</b></span>${ic('chev', 'chev')}</button></div></div>`;
}
// as contas e as faturas sem pagar, uma por nome. 1.192.0: as de hoje numa linha própria, para o número do Agora (as atrasadas e
// as de hoje) ser o que se lê; as dos próximos 5 dias só avisam
function avisosCaixa(h) {
  if (!temCaixa()) return [];
  const hj = iso(h);
  const pend = lancamentosEntre(addYm(compHoje(), -2), addYm(compHoje(), 1)).filter(l => !l.pago && !l.ajuste && !ehEntrada(l) && !l.vinculo && !l.desconto);
  const nomes = l => l.cartao && contaDe(l.conta)?.cartao ? 'Fatura ' + nomeConta(contaDe(l.conta)) : l.descricao;
  const agrupar = lista => { const m = new Map(); for (const l of lista) { const k = nomes(l); m.set(k, (m.get(k) || 0) + valorSaida(l)); }
    return new Map([...m].filter(x => x[1] > 0.004)); };  // a fatura só com estorno não é conta a pagar
  const linha = (m, n, tom, icone, titulo) => m.size ? [aviso(n, 'data-a="cx-ir" data-v="pendentes"', tom, icone, titulo, [...m.keys()].join(', '),
    `<div class="op-n${tom === 'alerta' ? ' alerta' : ''}">${brl([...m.values()].reduce((a, b) => a + b, 0), 0)}</div>`)] : [];
  const atras = agrupar(pend.filter(l => l.dc < hj)), deHoje = agrupar(pend.filter(l => l.dc === hj)), breve = agrupar(pend.filter(l => l.dc > hj && diasEntre(h, pData(l.dc)) <= 5));
  return [...linha(atras, atras.size, 'alerta', 'alert', atras.size === 1 ? 'Uma conta atrasada' : `${atras.size} contas atrasadas`),
    ...linha(deHoje, deHoje.size, 'terc', 'calendar', deHoje.size === 1 ? 'Uma conta vence hoje' : `${deHoje.size} contas vencem hoje`),
    ...linha(breve, 0, 'terc', 'calendar', 'Vence nos próximos 5 dias')];
}

function avisoExemplo() {
  return `<div class="exemplo"><b>Exemplo.</b> Estes valores são de demonstração. Quando quiser usar com os seus, apague o exemplo e comece a cadastrar.
    <div><button class="btn perigo peq" data-a="apagar-exemplo">${ic('trash', 'ic-s')}Apagar exemplo</button></div></div>`;
}

/* 1.192.0 (a revisão final, FA-X24): o arquivo dos dados estragou. O app voltou sozinho à última versão que abre (o cartão fica até
   alguém da casa tocar em Entendi) ou, sem nenhuma, não grava nada por cima até restaurar, importar ou começar do zero. */
const naoAbriu = () => `Não consegui abrir os dados guardados. Nada foi apagado. ${administra() ? 'Restaure um backup ou importe um arquivo.' : 'Quem administra o Home Assistant pode restaurar uma versão.'}`;
function cardDadosAviso() {
  const a = S.d.dados, q = a.voltou ? new Date(a.voltou) : null, dono = administra();
  if (!a.nao_abriu && (!q || isNaN(q))) return '';
  return `<section class="card dados-aviso" id="dados-aviso"><div class="rot">${rotIc('alert', 'aviso')}<span class="rot-t">Os dados não abriram</span></div>
    ${maisLead(a.nao_abriu ? naoAbriu() : `O arquivo dos dados estragou. Voltei à versão de ${fData(q)}, ${q.toLocaleTimeString('pt-BR', { hour: '2-digit', minute: '2-digit' })}. O que mudou depois dela se perdeu.`)}
    ${a.nao_abriu ? (dono ? `<button class="btn out" data-a="ver-backups">${ic('archive-restore')}Ver backups</button>` : '')
    : dono ? `<div class="btns-2"><button class="btn out" data-a="dados-entendi">${ic('check')}Entendi</button><button class="btn out" data-a="versoes">${ic('archive-restore')}Ver versões</button></div>`
      : `<button class="btn out" data-a="dados-entendi">${ic('check')}Entendi</button>`}</section>`;
}

function telaBoasVindas() {
  if (S.d.dados.nao_abriu) return cabecalho('Agora') + cardDadosAviso();
  return `${cabecalho('Agora')}${cardDadosAviso()}
    ${placar({ cab: 'Bem-vindo', data: fData(hoje()), valor: 'GERENCIA', palavra: true, rotulo: 'GerencIA', texto: 'Seu dinheiro, seus investimentos e quanto eles vão render.' })}
    <section class="card comeco" id="comeco"><div>
      <div class="rot">${rotIc('flag')}<h2 class="rot-t">Vamos começar</h2></div>
      ${maisLead('Comece pelo que entra e sai todo mês e pelos seus investimentos.')}
      <div class="comeco-acts">
        <button class="btn nova" data-a="lanc-novo" data-v="receita">${ic('plus')}Cadastrar salário e gastos fixos</button>
        <button class="btn out" data-a="novo-inv">${ic('wallet')}Cadastrar investimento</button>
        <button class="btn out" data-a="ia" data-v="caixa">${ic('ia')}Ler fatura ou print com IA</button>
        ${administra() ? `<button class="btn out" data-a="importar">${ic('upload')}Importar backup</button>` : ''}
      </div>
      <button class="link" data-a="carregar-exemplo">${ic('eye', 'ic-s')}Ver com dados de exemplo</button>
    </div></section>`;
}

/* ------------------------------------------------------------------ Investimentos */
function listaFiltrada() {
  const u = S.ui;
  let l = porEscopo(u.filtro === 'meus' ? 'meu' : u.filtro === 'terc' ? 'terc' : 'tudo');
  if (u.filtro === 'terc' && u.pessoa) l = l.filter(i => dono(i) === u.pessoa);
  if (u.banco) l = l.filter(i => (i.banco || '-') === u.banco); // "-": Sem banco
  if (u.gSemBens) l = l.filter(i => i.tipo !== 'bens');
  const q = semAcento(u.busca);
  if (q) l = l.filter(i => temTudo(semAcento([i.nome, bancoDe(i.banco)?.nome, tipoDe(i.tipo).nome, dono(i), i.obs].join(' ')), q));
  return l.map(i => ({ i, v: valorHoje(i) })).sort((a, b) => b.v - a.v);
}

// 1.157.0 (o dono, com o print da Carteira: "criar recurso para poder agrupar por Banco, por quem é e por vencimento (este mês,
// venceu, mês que vem etc...)"): o Agrupar por da Carteira, no cartão do Filtros; cada grupo fecha (gerencia.inv-grupos)
const INV_AGRUPAR = [['banco', 'Banco', 'bank'], ['quem', 'De quem', 'user'], ['vencimento', 'Vencimento', 'calendar'], ['nenhum', 'Nenhum', 'x']];
const invAgrupar = () => { const v = store.get('agrupar', {}).invest; return INV_AGRUPAR.some(o => o[0] === v) ? v : 'banco'; };
const VENC_GRUPOS = [['venceu', 'Venceu', 'alert', 'var(--danger)'], ['mes', 'Este mês', 'calendar', 'var(--terc)'], ['prox', 'Mês que vem', 'calendar', 'var(--accent)'],
  ['ano', 'Nos próximos 12 meses', 'calendar', 'var(--accent)'], ['depois', 'Mais tarde', 'calendar', '#B5B9C2'], ['sem', 'Sem vencimento', 'clock', '#B5B9C2']];
function grupoVencimento(i) {
  const v = pData(i.vencimento);
  if (!v) return 'sem';
  const h = hoje();
  if (v < h) return 'venceu';
  const ym = iso(v).slice(0, 7), y0 = ymHoje();
  return ym === y0 ? 'mes' : ym === addYm(y0, 1) ? 'prox' : ym <= addYm(y0, 12) ? 'ano' : 'depois';
}
function gruposCarteira(l, como, bens) {
  const fechados = new Set(store.get('inv-grupos', []));
  const grupo = (id, nome, icone, cor, n, soma, corpo) => {
    const off = fechados.has(id);
    return `<section class="cx-grupo inv-grupo${off ? ' fechado' : ''}"><button class="cx-grupo-h" tabindex="-1" data-a="inv-grupo" data-v="${esc(id)}" aria-expanded="${!off}">
      <span class="ini" style="--c:${cor}">${ic(icone)}</span><span class="cx-grupo-t"><b>${esc(nome)}</b><span>${plural(n, 'investimento', 'investimentos')}</span></span>
      <span class="cx-grupo-v">${brl(soma, 0)}</span></button>${off ? '' : `<div class="inv-lista">${corpo}</div>`}</section>`;
  };
  // 1.163.0: no Nenhum, a Carteira toda num grupo só, Investimentos (os bens da casa dentro dele, no fim)
  if (como === 'nenhum') {
    return '<div class="inv-grupos um">' + grupo('nenhum:todos', 'Investimentos', 'trend', 'var(--accent)', l.length + (bens ? 1 : 0), l.reduce((s, x) => s + x.v, 0) + (bens ? S.bens.hoje || 0 : 0),
      l.map(x => cardInv(x.i, x.v)).join('') + (bens ? cardBensInventaria() : '')) + '</div>';
  }
  const chave = x => como === 'banco' ? x.i.banco || '' : como === 'quem' ? dono(x.i) : grupoVencimento(x.i);
  const info = k => {
    if (como === 'banco') { const b = bancoDe(k); return b ? [b.nome, 'bank', corOk(b.cor) || '#B5B9C2'] : ['Sem banco', 'wallet', '#B5B9C2']; }
    if (como === 'quem') return k === 'Meu' ? ['Meus', 'user', 'var(--accent)'] : [k, 'users', 'var(--terc)'];
    const g = VENC_GRUPOS.find(x => x[0] === k); return [g[1], g[2], g[3]];
  };
  const m = new Map();
  for (const x of l) { const k = chave(x); if (!m.has(k)) m.set(k, []); m.get(k).push(x); }
  const ordem = como === 'vencimento' ? VENC_GRUPOS.map(g => g[0]).filter(k => m.has(k))
    : [...m.keys()].sort((a, b) => (como === 'quem' ? (b === 'Meu') - (a === 'Meu') : (a === '') - (b === '')) || info(a)[0].localeCompare(info(b)[0], 'pt-BR'));
  // 1.174.0 (o dono, com o print da Carteira, Mãe e Bens da casa um embaixo do outro: "colocar em duas colunas"): os grupos
  // numa .inv-grupos, lado a lado no computador; com um grupo só (.um), ele usa a largura toda
  const n = ordem.length + (bens ? 1 : 0);
  return `<div class="inv-grupos${n < 2 ? ' um' : ''}" data-resultados>` + ordem.map(k => { const xs = m.get(k), [nome, icone, cor] = info(k);
    return grupo(como + ':' + (k || '-'), nome, icone, cor, xs.length, xs.reduce((s, x) => s + x.v, 0), xs.map(x => cardInv(x.i, x.v)).join('')); }).join('')
    + (bens ? grupo(como + ':_bens', 'Bens da casa', 'sofa', '#B5B9C2', 1, S.bens.hoje || 0, cardBensInventaria()) : '') + '</div>';
}

function telaInvest() {
  const u = S.ui, d = S.d;
  if (!d.investimentos.length) {
    return `${cabecalho('Investimentos')}<div class="vazio">Nenhum investimento.<br><br>
      <div class="btns"><button class="btn nova" data-a="novo-inv">${ic('plus')}Cadastrar investimento</button>
      <button class="btn out" data-a="ia" data-v="invest">${ic('ia')}Ler print com IA</button></div></div>`;
  }
  const nMeu = porEscopo('meu').length, nTerc = porEscopo('terc').length;
  // 1.127.0 (o dono: "a parte de carteira, evolução, são menus… colocar eles no mesmo padrão dos outros locais… com opção de
  // retrair e de claro, abrir tudo e fechar tudo"): a Carteira, a Evolução e a Divisão são seções (cartões que fecham), e o
  // Filtros vale para as três (o «De quem» dos gráficos é o Todos, Meus e Terceiros dele)
  let html = cabecalho('Investimentos', `<button class="icbtn" data-a="olho" aria-label="${S.oculto ? 'Mostrar' : 'Esconder'} valores">${ic(S.oculto ? 'eyeOff' : 'eye')}</button>`);
  // Buscar no alto, sempre à mostra, como no ResolvIA; no computador, a tecla / põe o cursor nele; à direita, o Abrir tudo
  html += `<div class="busca-linha inv-busca-linha"><div class="busca inv-busca">${ic('search', 'ic-s')}<input id="q" type="search" data-ui="busca" value="${esc(u.busca)}" placeholder="Procurar" autocomplete="off" enterkeyhint="search" aria-label="Procurar por nome, banco ou pessoa"><kbd aria-hidden="true">/</kbd>
    ${u.busca ? `<button class="icbtn mini" data-a="busca-limpar" aria-label="Limpar busca">${ic('x', 'ic-s')}</button>` : ''}</div>
    <button type="button" class="dobrar-tudo" data-cabecas=".card.inv-sec > .rot" data-escopo="#app" data-min="1" hidden></button></div>`;
  // 1.192.0: cada grupo com o nome dele, como nos Gráficos (antes, as pessoas e os bancos em filas soltas)
  let quem = segQuem(u.filtro, 'filtro', { todos: d.investimentos.length, meus: nMeu, terc: nTerc });
  const ps = pessoas();
  if (u.filtro === 'terc' && ps.length > 1) {
    quem += `<div class="chips fil-chips"><button class="chip${!u.pessoa ? ' on' : ''}" data-a="pessoa-f" data-v="">${ic('users', 'ic-s')}Todas as pessoas</button>
      ${ps.map(p => chipPessoa(p, u.pessoa === p, ` data-a="pessoa-f" data-v="${esc(p)}"`)).join('')}</div>`;
  }
  let fil = grupoFil('user', 'De quem', quem);
  const usados = [...new Set(d.investimentos.map(i => i.banco || ''))];
  if (usados.length > 1) {
    fil += grupoFil('bank', 'Banco', `<div class="chips fil-chips"><button class="chip${!u.banco ? ' on' : ''}" data-a="banco-f" data-v="">${ic('bank', 'ic-s')}Todos os bancos</button>
      ${usados.map(id => { const b = bancoDe(id); return `<button class="chip${u.banco === (id || '-') ? ' on' : ''}" data-a="banco-f" data-v="${esc(id || '-')}" style="--c:${corOk(b?.cor) || 'var(--c0)'}"><span class="bol"></span>${esc(b?.nome || 'Sem banco')}</button>`; }).join('')}</div>`);
  }
  // 1.127.0 (o dono: "deve ficar dentro do grupo de filtros"): o Ocultar bens e imóveis, dentro do Filtros
  // 1.145.0 (o dono: "em telas maiores a opção de liga e desliga dali deixa em 2 colunas"): as chaves num grupo só
  fil += `<div class="filtros-sw">${chaveSemBens()}${chaveIR()}</div>`;
  const filVal = [(QUEM_G.find(x => x[0] === u.filtro) || QUEM_G[0])[1], u.filtro === 'terc' && u.pessoa ? u.pessoa : '',
    u.banco ? (u.banco === '-' ? 'Sem banco' : (bancoDe(u.banco) || {}).nome || '') : 'Todos os bancos', u.gSemBens ? 'Sem bens' : '', u.gIR ? 'Sem o IR' : ''].filter(Boolean).join(' · ');
  // 1.115.0 (o dono: "colocar os filtros e o agrupar por dentro de algum card para ficar com as bordas padrões dos apps"): o
  // Filtros num cartão (.card.alto-lista), como no Caixa
  html += `<div class="card alto-lista">${filtrosHtml('invest', filVal, fil)}${agruparHtml('invest', INV_AGRUPAR, invAgrupar(), k => `data-a="inv-agrupar" data-v="${k}"`)}</div>`;
  if (u.filtro === 'terc' && nTerc && iaOn()) html += `<button class="btn out larga ia-saldos-btn" data-a="ia-saldos" data-v="${esc(u.pessoa || '')}">${ic('ia', 'ic-s')}Atualizar investimentos${u.pessoa ? ' de ' + esc(u.pessoa) : ''} com IA</button>`;
  const l = listaFiltrada();
  const soma = l.reduce((s, x) => s + x.v, 0);
  const mes = l.reduce((s, x) => s + rendeMes(x.v, taxaAnual(x.i)), 0);
  // os bens do InventarIA aparecem como um cartão só de leitura (o valor muda lá), nos seus e em Todos
  const q = semAcento(u.busca || '');
  const bensCard = bensOn() && !u.gSemBens && u.filtro !== 'terc' && !u.banco && !u.pessoa && (!q || ['bens da casa', 'inventaria'].some(t => temTudo(t, q)));
  // 1.163.0 (o dono: "Abrir e fechar tudo deve sempre aparecer, mesmo quando marcado nenhum"): no Nenhum, um grupo só
  const como = invAgrupar(), agrupa = !!(l.length || bensCard);
  // o Abrir tudo dos grupos, no título da Carteira, à direita (o PADROES.md: quando ele fecha só o que está dentro de um cartão)
  html += `<section class="card inv-sec" id="inv-carteira"><div class="rot">${rotIc('wallet')}<span class="rot-t">Carteira</span><b>${brl(soma + (bensCard ? S.bens.hoje || 0 : 0), 0)}</b>${agrupa ? '<button type="button" class="dobrar-tudo dt-rot" data-cabecas="#inv-carteira .inv-grupo > .cx-grupo-h" data-escopo="#inv-carteira" hidden></button>' : ''}</div>
    <div class="resumo-lista"><span>${junta([plural(l.length, 'investimento', 'investimentos'), `rende ≈ ${brl(mes, 0)}/mês`, bensCard && `mais ${brl(S.bens.hoje || 0, 0)} em bens`])}</span>${bensCard && S.bens.hoje ? `<b>${brl(soma, 0)}</b>` : ''}</div>
    ${agrupa ? gruposCarteira(l, como, bensCard) : `<div class="vazio">${q ? nadaAchado('data-a="busca-limpar"') : 'Nenhum investimento com esse filtro. Escolha outro em Filtros.'}</div>`}</section>`;
  const g = listaGraf();
  const sec = (id, icone, titulo, corpo, tom = '') => `<section class="card inv-sec" id="inv-${id}"><div class="rot">${rotIc(icone, tom)}<span class="rot-t">${titulo}</span></div>${corpo}</section>`;
  const aporte = sec('aporte', 'repeat', 'Aporte por mês', aporteInfo(escopoFiltro() === 'terc' ? 0 : aporteMensal()));
  if (!g.length && !comBensG()) return html + sec('evolucao', 'trend', 'Evolução', '<div class="vazio">Nada nesse filtro.</div>') + aporte;
  const v = fraseVariacao(g);  // 1.170.0: a frase e o sinal da Evolução do patrimônio dos Gráficos
  return html + sec('evolucao', 'trend', 'Evolução', v.html + grafEvolucao(g), v.tom) + aporte + sec('divisao', 'chart-column', 'Divisão', grafComposicao(g));
}
// o «De quem» dos gráficos sai do Filtros; com um banco ou uma pessoa, só os dele
const escopoFiltro = () => S.ui.filtro === 'meus' ? 'meu' : S.ui.filtro === 'terc' ? 'terc' : 'tudo';
function listaGraf() {
  const u = S.ui;
  let l = porEscopo(escopoFiltro()).filter(i => !(u.gSemBens && i.tipo === 'bens'));
  if (u.filtro === 'terc' && u.pessoa) l = l.filter(i => dono(i) === u.pessoa);
  if (u.banco) l = l.filter(i => (i.banco || '-') === u.banco);
  return l;
}
// 1.127.0: o Abrir tudo e um toque num atalho (o Rende por mês do Agora, o Maior banco) levam à seção, aberta
function focoInvest() {
  const k = S.invFoco;
  S.invFoco = null;
  if (!k || S.ui.tab !== 'investimentos') return;
  const card = document.getElementById('inv-' + k);
  if (!card) return;
  if (card.classList.contains('fechada')) alternarDobra(card.querySelector(':scope > .rot'));
  card.scrollIntoView({ block: 'start' });
}
function cardBensInventaria() {
  const b = S.bens;
  return `<button class="inv inv-ro" data-resultado data-a="bens" style="--c:var(--c4)" aria-label="Bens da casa, do InventarIA, só leitura">
    <div class="inv-top"><div class="inv-nome">Bens da casa</div><div class="inv-valor">${brl(b.hoje)}</div></div>
    <div class="inv-meta"><i></i>InventarIA · ${plural(b.n, 'item', 'itens')}</div>
    <div class="tags"><span class="tag">${ic('lock')}Só leitura</span><span class="tag meu">${ic('user')}Meu</span></div>
    <div class="inv-pe"><span>${b.perde_ano > 0 ? `perde ≈ ${brl(b.perde_ano / 12)} por mês` : b.perde_ano < 0 ? `valoriza ≈ ${brl(-b.perde_ano / 12)} por mês` : 'mantém o valor'}</span><span>o valor muda no InventarIA</span></div>
  </button>`;
}

function cardInv(i, v) {
  const h = hoje();
  const b = bancoDe(i.banco);
  const venc = pData(i.vencimento);
  const dv = pData(i.data_valor);
  let liq;
  if (i.tipo === 'bens' || i.tipo === 'dinheiro') liq = '';
  else if (venc && venc < h) liq = `<span class="tag alerta">${ic('alert')}Venceu ${fData(venc)}</span>`;
  else if (i.liquidez === 'diaria') liq = `<span class="tag">Liquidez diária</span>`;
  else liq = `<span class="tag">${ic('calendar')}${venc ? 'Vence ' + fData(venc) : 'No vencimento'}</span>`;
  const r = taxaAnual(i);
  const velho = dv && diasEntre(dv, h) > 60 && i.indexador !== 'parado';
  // 1.156.0 (o dono, com o print de um investimento da Carteira: "botão de aplicar mais ou transferir deve estar aqui no
  // proprio card"): os dois embaixo do cartão, os mesmos do Editar investimento (o Transferir só com outro investimento)
  const acoes = `<div class="inv-acoes inv-acoes-c"><button class="btn out" data-a="inv-aplicar" data-v="${esc(i.id)}">${ic('plus', 'ic-s')}Aplicar mais</button>
    ${S.d.investimentos.length > 1 ? `<button class="btn out" data-a="inv-transferir" data-v="${esc(i.id)}">${ic('swap', 'ic-s')}Transferir</button>` : ''}</div>`;
  return `<div class="inv-c" data-resultado style="--c:${corOk(b?.cor) || 'var(--line-2)'}"><button class="inv" data-a="inv" data-id="${i.id}">
    <div class="inv-top"><div class="inv-nome">${esc(i.nome)}</div><div class="inv-valor">${brl(v)}</div></div>
    <div class="inv-meta"><i></i>${i.tipo === 'dinheiro' && !b ? 'Em espécie' : i.tipo === 'bens' ? `Bens · ${i.partes && i.partes.length > 1 ? plural(i.partes.length, 'categoria', 'categorias') : esc(nomeCatBem(i.partes && i.partes.length ? i.partes[0].categoria : i.categoria_bem))}` : `${esc(bancoDoInvest(i) || 'Sem banco')} · ${esc(tipoDe(i.tipo).nome)}`}</div>
    <div class="tags"><span class="tag taxa">${esc(rotuloTaxa(i))}</span>${tagDono(i)}${liq}</div>
    <div class="inv-pe"><span>${r > 0 ? `≈ ${brl(rendeMes(v, r))} por mês` : r < 0 ? `perde ≈ ${brl(perdeMesInv(i, v))} por mês` : 'Não rende'}</span>
      <span${velho ? ' style="color:var(--danger)"' : ''}>${dv ? 'valor de ' + fDataC(dv) + (dv.getFullYear() !== h.getFullYear() ? '/' + String(dv.getFullYear()).slice(2) : '') : ''}</span></div>
  </button>${acoes}</div>`;
}

/* ------------------------------------------------------------------ Invest: gráficos */
// os bens da casa (InventarIA) entram na Divisão e na Evolução em Tudo e em Só o meu; perdem valor por categoria
const comBensG = () => bensOn() && escopoFiltro() !== 'terc' && !S.ui.gSemBens && !S.ui.banco;
// a chave só aparece quando há bens (do InventarIA ou do tipo Bens) no que está na tela
const temBensG = () => (bensOn() && escopoFiltro() !== 'terc') || porEscopo(escopoFiltro()).some(i => i.tipo === 'bens');
const chaveSemBens = () => temBensG() ? `<div class="linha-sw sem-bens"><div>${tituloLinha('eye', 'Ocultar bens e imóveis')}<span>Mostra só os investimentos, sem os bens do InventarIA nem os do tipo Bens.</span></div>
      <button class="sw${S.ui.gSemBens ? ' on' : ''}" data-a="g" data-k="gSemBens" data-v="${S.ui.gSemBens ? '' : '1'}" role="switch" aria-checked="${!!S.ui.gSemBens}" aria-label="Ocultar bens e imóveis"></button></div>` : '';
// 1.127.1 (o dono, com o print do Descontar imposto de renda embaixo da Evolução: "colocar na parte dos filtros")
const chaveIR = () => `<div class="linha-sw com-ir"><div>${tituloLinha('percent', 'Descontar imposto de renda')}<span>Tabela regressiva na renda fixa e 15% em ações. LCI, LCA e poupança são isentas.</span></div>
      <button class="sw${S.ui.gIR ? ' on' : ''}" data-a="g" data-k="gIR" data-v="${S.ui.gIR ? '' : '1'}" role="switch" aria-checked="${!!S.ui.gIR}" aria-label="Descontar imposto de renda"></button></div>`;
const bensEm = m => (S.bens.categorias || []).reduce((a, c) => a + c.hoje * Math.pow(1 - (c.taxa || 0) / 100, m / 12), 0);

let CACHE = {};
function grafEvolucao(lista) {
  const u = S.ui;
  const escopo = escopoFiltro();
  const ap = escopo === 'terc' ? 0 : aporteMensal();
  const pj = projetar(lista, u.gAnos, ap, u.gIR);
  CACHE.proj = pj;
  const fim = pj.pts[pj.pts.length - 1];
  const campo = escopo === 'meu' ? 'meu' : escopo === 'terc' ? 'terceiros' : 'total';
  CACHE.hist = S.d.historico.filter(h => h.d < iso(hoje())).map(h => ({ t: pData(h.d).getTime(), v: +h[campo] || 0 }));
  CACHE.bens = comBensG() ? pj.pts.map(p => ({ t: p.t, v: bensEm(p.m) })) : null;
  const b0 = CACHE.bens ? CACHE.bens[0].v : 0, bN = CACHE.bens ? CACHE.bens[CACHE.bens.length - 1].v : 0;
  const soBens = CACHE.soBens = !!CACHE.bens && !lista.length && !ap;
  const lb = lista.filter(i => i.tipo === 'bens'), bi0 = lb.reduce((a, i) => a + valorHoje(i), 0);
  const biN = lb.reduce((a, i) => a + (i.partes && i.partes.length ? partesHoje(i).reduce((x, p) => x + p.v * Math.pow(1 + p.r, u.gAnos), 0)
    : valorHoje(i) * Math.pow(1 + taxaAnual(i), u.gAnos)), 0);
  const rend = fim.valor - fim.aplicado + (bi0 - biN), perdaBens = bi0 - biN;
  // 1.192.0: o número grande fala da linha do gráfico (o investido); os bens do InventarIA, que têm a linha deles, vão embaixo
  const dif = (v, antes, depois) => Math.abs(v) > 0.5 ? `${antes}${v > 0 ? '−' : '+'}${brl(Math.abs(v), 0)}${depois}` : '';
  if (soBens || u.banco || (u.filtro === 'terc' && u.pessoa)) CACHE.hist = [];
  const anosTxt = u.gAnos === 1 ? '1 ano' : `${u.gAnos} anos`;
  // 1.148.0 (o dono: "A opção de Horizonte deve estar acima do gráfico como a primeira coisa no card no modelo padrão de
  // filtros, com a borda e card do filtro"): o Horizonte no alto, no cartão do Filtros (fecha pelo título, como ele)
  const outroAnos = !HZ_FIXOS.includes(u.gAnos);
  const hz = `<div class="chips c5">${HZ_FIXOS.map(a =>
    `<button class="chip${u.gAnos === a ? ' on' : ''}" data-a="g" data-k="gAnos" data-v="${a}">${ic('calendar', 'ic-s')}${a === 1 ? '1 ano' : a + ' anos'}</button>`).join('')}<button class="chip${outroAnos ? ' on' : ''}" data-a="g-anos-outro" aria-label="Outro horizonte">${ic('edit', 'ic-s')}${outroAnos ? u.gAnos + ' anos' : 'Outro'}</button></div>`;
  let html = `<div class="card alto-lista hz-card">${filtrosHtml('horizonte', anosTxt, hz, 'Horizonte', 'calendar')}</div>
  <div class="graf-card">
    <div class="stat-duo"><div><span>${soBens ? 'Bens hoje' : 'Hoje'}</span><b>${brl(soBens ? b0 : pj.pts[0].valor, 0)}</b>${CACHE.bens && !soBens ? `<small class="neutro">mais ${brl(b0, 0)} em bens</small>` : ''}</div>
      <div><span>Em ${anosTxt}${u.gIR && !soBens ? ', líquido' : ''}</span><b>${brl(soBens ? bN : fim.valor, 0)}</b><small${soBens ? ' class="neutro"' : ''}>${soBens ? `perdem ${brl(b0 - bN, 0)}` : `+${brl(rend, 0)} de rendimento${dif(perdaBens, '\u00a0· bens ', '')}`}${CACHE.bens && !soBens ? `<span>mais ${brl(bN, 0)} em bens${dif(b0 - bN, ' (', ')')}</span>` : ''}</small></div></div>
    <div class="chart" id="ch-evo" role="img" aria-label="Evolução do dinheiro: registrado até hoje e projetado para ${anosTxt}"></div>
    <div class="leg">${soBens ? '<span><i class="k" style="--kc:var(--c4)"></i>Bens</span>' : `
      ${CACHE.hist.length ? `<span><i class="k" style="--kc:var(--accent)"></i>Registrado</span>` : ''}
      <span><i class="k tr" style="--kc:var(--accent)"></i>Projetado</span>
      <span><i class="k" style="--kc:var(--c0)"></i>${ap ? 'Investido + aportes' : 'Valor investido'}</span>
      <span><i class="k" style="--kc:var(--c2)"></i>Em dinheiro de hoje</span>
      ${CACHE.bens ? '<span><i class="k" style="--kc:var(--c4)"></i>Bens</span>' : ''}`}
    </div></div>`;
  html += `<p class="nota">Com os índices de hoje (CDI ${pct(S.d.indices.cdi)}%, IPCA ${pct(S.d.indices.ipca)}%): rendimento médio de ${pct(pj.rMed * 100)}% a.a. "Em dinheiro de hoje" desconta a inflação.</p>
  <details class="card tab-ano"><summary>${ic('chev', 'ic-s')}${ic('table', 'ic-s')}Ver tabela por ano</summary>
  <div class="tabela-rola"><table class="tabela"><thead><tr><th>Quando</th>${soBens ? '' : '<th class="n">Projetado</th><th class="n">Rendeu</th><th class="n">Em dinheiro de hoje</th>'}${CACHE.bens ? '<th class="n">Bens</th>' : ''}</tr></thead><tbody>
  ${Array.from({ length: u.gAnos }, (_, k) => pj.pts[(k + 1) * 12]).map(p =>
    `<tr><td>${fMesAno(new Date(p.t))}</td>${soBens ? '' : `<td class="n">${brl(p.valor, 0)}</td><td class="n">${brl(p.valor - p.aplicado, 0)}</td><td class="n">${brl(p.real, 0)}</td>`}${CACHE.bens ? `<td class="n">${brl(bensEm(p.m), 0)}</td>` : ''}</tr>`).join('')}
  </tbody></table></div></details>`;
  return html;
}

const HZ_FIXOS = [1, 2, 5, 10], HZ_MAX = 50;
function abrirHorizonte() {
  const pre = [3, 15, 20, 25, 30, 40];
  abrirFolha(() => ({
    titulo: 'Horizonte da projeção',
    corpo: `<div class="campo"><div class="lbl">Atalhos</div><div class="chips c3" style="margin:0">${pre.map(a => `<button class="chip${S.ui.gAnos === a ? ' on' : ''}" data-a="g-anos-pre" data-v="${a}">${ic('calendar', 'ic-s')}${a} anos</button>`).join('')}</div></div>
      <div class="campo"><label class="lbl" for="hz-anos">Anos</label><input id="hz-anos" class="inp" inputmode="numeric" maxlength="3" autocomplete="off" value="${HZ_FIXOS.includes(S.ui.gAnos) ? 20 : S.ui.gAnos}"><div class="ajuda">De 1 a ${HZ_MAX} anos.</div></div>`,
    pe: `<button class="btn pri larga" data-a="g-anos-ok">${ic('trend')}Ver a projeção</button>`,
  }));
}
function aplicarHorizonte(v) {
  const a = Math.round(+v);
  if (!Number.isFinite(a) || a < 1 || a > HZ_MAX) return toast(`Escolha de 1 a ${HZ_MAX} anos.`);
  S.ui.gAnos = a; salvarUI(); fecharFolha(); render();
}

// O aporte por mês não se digita aqui: vem das contas a pagar do tipo Aporte (o compromisso de aplicar).
// 1.148.0 (o dono: "A parte de aportes coloca em um card novo abaixo da evolução para deixar mais separado e bonito"):
// a seção Aporte por mês, logo embaixo da Evolução
function aporteInfo(ap) {
  if (escopoFiltro() === 'terc') return '<p class="ajuda aporte-terc">Aportes contam só nos seus investimentos.</p>';
  const fx = aportesFixos(), ms = aportesMeses();
  if (!fx.length) {
    // sem aporte fixo, o gráfico só com os aportes já lançados (o Aplicar mais, um aporte avulso)
    return `${ms.length > 1 ? grafAporte(ms, 0) : ''}<p class="ajuda ap-vazio">${ms.length > 1 ? 'Nenhum aporte fixo' : 'Nenhum'}. Cadastre uma conta a pagar do tipo <b>Aporte</b>, todo mês.</p>
      <div class="btns-2"><button class="btn out" data-a="aporte-novo">${ic('plus', 'ic-s')}Cadastrar aporte</button></div>`;
  }
  const r = fx[0], conta = r.conta ? contaDe(r.conta) : null;
  const quando = fx.length > 1 ? `${fx.length} aportes fixos nas contas a pagar` : `${mesesFixo(r) > 1 ? `${quandoFixo(r).replace(/, dia .*$/, '')}, dividido por ${mesesFixo(r)}` : `todo dia ${r.dia}`}${conta ? `, saindo de ${esc(nomeConta(conta))}` : ''}`;
  return `<div class="aporte-info"><b>${brl(ap)}</b><span>${quando[0].toUpperCase() + quando.slice(1)}.</span></div>
    ${ms.length > 1 ? grafAporte(ms, ap) : vazioG('O gráfico aparece depois de 2 meses de aportes.')}
    <div class="btns-2 ap-acoes"><button class="btn" data-a="aporte-ajustar">${ic('edit', 'ic-s')}${fx.length > 1 ? 'Ver os aportes' : 'Mudar o aporte'}</button>
      <button class="btn" data-a="aporte-novo">${ic('plus', 'ic-s')}Outro aporte</button></div>`;
}
// 1.177.0 (o dono, com o print do Aporte por mês: «tem como isto virar um gráfico na verdade? ficou feio só com o valor, meio
// "básico"»): o aporte de cada mês, dos últimos 12 (do primeiro com aporte em diante), no gráfico de barras dos Gráficos (o
// barrasG): cheio o que já foi aplicado, claro o que falta aplicar; a linha tracejada é o aporte por mês dos fixos (sem ela, o
// total do mês de agora em cima da barra)
function aportesMeses(ym = compHoje()) {
  const out = [];
  for (let k = GF.meses - 1; k >= 0; k--) {
    const y = addYm(ym, -k);
    let feito = 0, falta = 0;
    for (const l of lancamentosEntre(y, y)) {
      if (l.ajuste || l.desconto || ehRec(l) || !ehAporte(l)) continue;
      if (l.pago) feito += +l.valor || 0; else falta += +l.valor || 0;
    }
    out.push({ mes: y, feito: round2(feito), falta: round2(falta) });
  }
  const k = out.findIndex(x => x.feito || x.falta);
  return k < 0 ? [] : out.slice(k);
}
function grafAporte(ms, ap) {
  const ult = ms[ms.length - 1], tot = ult.feito + ult.falta;
  return `<div class="graf-card g-novo ap-graf">${svgG(barrasG(ms.map(x => mesCurto(x.mes)), ms.map(x => [[x.feito, 'a'], [x.falta, 'a~']]),
    { ref: ap > 0 ? [ap, brl(ap, 0), 'mut'] : null, topo: ms.map(x => !(ap > 0) && x === ult && tot ? compacto(tot) : ''), destaque: ms.length - 1 }), 'Aporte de cada mês')
    + legG([['a', 'Aplicado'], ['a~', 'A aplicar']].concat(ap > 0 ? [['mut', 'Aporte fixo']] : []))}</div>`;
}

function niceStep(x) {
  const p = Math.pow(10, Math.floor(Math.log10(x)));
  const f = x / p;
  return (f <= 1 ? 1 : f <= 2 ? 2 : f <= 2.5 ? 2.5 : f <= 5 ? 5 : 10) * p;
}

// 1.188.0 (a revisão dos padrões: "os gráficos passam do cartão em 320 px"): a largura do gráfico é a que o cartão tem, com
// 200 px no mínimo (antes, 280: a 320 px de tela, o cartão tem uns 262 e o desenho passava da borda)
function desenharEvolucao() {
  const el = $('#ch-evo');
  if (!el || !CACHE.proj) return;
  const W = Math.max(200, el.clientWidth), H = 236, pr = 10, pt = 22, pb = 26;
  const proj = CACHE.proj.pts;
  const anos = S.ui.gAnos;
  const t0 = proj[0].t;
  let hist = CACHE.hist.filter(p => p.t >= t0 - anos * 365.25 * 86400000);
  if (hist.length > 140) { const passo = Math.ceil(hist.length / 140); hist = hist.filter((_, k) => k % passo === 0 || k === hist.length - 1); }
  const histC = hist.length ? [...hist, { t: t0, v: proj[0].valor }] : [];
  const xMin = histC.length ? histC[0].t : t0, xMax = proj[proj.length - 1].t;
  const soBens = !!CACHE.soBens;
  const vals = soBens ? CACHE.bens.map(p => p.v) : [...proj.flatMap(p => [p.valor, p.aplicado, p.real]), ...histC.map(p => p.v), ...(CACHE.bens || []).map(p => p.v)];
  let lo = Math.min(...vals), hi = Math.max(...vals);
  if (hi - lo < 1) { hi += 1; lo = Math.max(0, lo - 1); }
  const step = niceStep((hi - lo) / 4);
  const yMin = Math.max(0, Math.floor(lo / step) * step), yMax = Math.ceil(hi / step) * step, escala = marcasG(yMin, yMax, step), pl = margemG(escala);
  const X = t => pl + (t - xMin) / ((xMax - xMin) || 1) * (W - pl - pr);
  const Y = v => pt + (1 - (v - yMin) / ((yMax - yMin) || 1)) * (H - pt - pb);
  const linha = (pts, f) => pts.map((p, k) => `${k ? 'L' : 'M'}${X(p.t).toFixed(1)},${Y(f(p)).toFixed(1)}`).join('');

  let g = '';
  for (const [v, t] of escala) {
    const y = Y(v).toFixed(1);
    g += `<line class="grid" x1="${pl}" x2="${W - pr}" y1="${y}" y2="${y}"/><text x="${pl - 6}" y="${(+y + 4).toFixed(1)}" text-anchor="end">${t}</text>`;
  }
  // eixo x
  const marcas = [];
  const span = (xMax - xMin) / (365.25 * 86400000);
  if (span <= 2.5) {
    const passoM = span <= 1.3 ? 3 : 6;
    let d = new Date(xMin); d.setDate(1); d.setMonth(Math.ceil(d.getMonth() / passoM) * passoM);
    while (d.getTime() <= xMax) { if (d.getTime() >= xMin) marcas.push({ t: d.getTime(), txt: fMesAno(d) }); d = addMeses(d, passoM); }
  } else {
    const passoA = span <= 7 ? 1 : Math.ceil(span / 6);
    for (let a = new Date(xMin).getFullYear() + 1; a <= new Date(xMax).getFullYear(); a += passoA) marcas.push({ t: new Date(a, 0, 1).getTime(), txt: String(a) });
  }
  for (const m of marcas) {
    const x = X(m.t);
    if (x < pl + 14 || x > W - 18) continue;
    g += `<text x="${x.toFixed(1)}" y="${H - 6}" text-anchor="middle">${m.txt}</text>`;
  }
  const xh = X(t0).toFixed(1);
  if (histC.length) g += `<line class="hoje" x1="${xh}" x2="${xh}" y1="${pt - 8}" y2="${H - pb}"/><text x="${xh}" y="${pt - 11}" text-anchor="middle">hoje</text>`;
  // área do rendimento (entre aplicado e projetado)
  if (!soBens) {
    const area = linha(proj, p => p.valor) + proj.toReversed().map(p => `L${X(p.t).toFixed(1)},${Y(p.aplicado).toFixed(1)}`).join('') + 'Z';
    g += `<path class="a-proj" d="${area}"/>`;
    g += `<path class="l-apl" d="${linha(proj, p => p.aplicado)}"/>`;
    g += `<path class="l-real" d="${linha(proj, p => p.real)}"/>`;
    if (histC.length) g += `<path class="l-hist" d="${linha(histC, p => p.v)}"/>`;
    g += `<path class="l-proj" d="${linha(proj, p => p.valor)}"/>`;
  }
  if (CACHE.bens) g += `<path class="l-bens${soBens ? ' so' : ''}" d="${linha(CACHE.bens, p => p.v)}"/>`;
  const ult = proj[proj.length - 1], bU = CACHE.bens ? CACHE.bens[CACHE.bens.length - 1] : null;
  if (soBens) g += `<circle class="pt" cx="${X(bU.t).toFixed(1)}" cy="${Y(bU.v).toFixed(1)}" r="4.5" fill="var(--c4)"/><circle class="pt" cx="${X(CACHE.bens[0].t).toFixed(1)}" cy="${Y(CACHE.bens[0].v).toFixed(1)}" r="4.5" fill="var(--c4)"/>`;
  else {
    g += `<circle class="pt" cx="${X(ult.t).toFixed(1)}" cy="${Y(ult.valor).toFixed(1)}" r="4.5" fill="var(--accent)"/>`;
    g += `<circle class="pt" cx="${xh}" cy="${Y(proj[0].valor).toFixed(1)}" r="4.5" fill="var(--accent)"/>`;
  }
  g += `<g id="cross" style="display:none"><line class="cross" y1="${pt}" y2="${H - pb}"/></g>`;

  el.innerHTML = `<svg width="${W}" height="${H}" viewBox="0 0 ${W} ${H}">${g}</svg><div class="tip" style="display:none"></div>`;

  // camada de toque: cruz + dica
  const quadros = [
    ...hist.map(p => ({ t: p.t, hist: p.v })),
    ...proj.map(p => ({ t: p.t, p })),
  ].sort((a, b) => a.t - b.t);
  const svg = $('svg', el), tip = $('.tip', el), cross = $('#cross', el);
  const mostrar = ev => {
    const r = svg.getBoundingClientRect();
    const x = (ev.clientX - r.left) * (W / (r.width || W));
    const t = xMin + (x - pl) / (W - pl - pr) * (xMax - xMin);
    let q = quadros[0];
    for (const c of quadros) if (Math.abs(c.t - t) < Math.abs(q.t - t)) q = c;
    const qx = X(q.t);
    cross.style.display = '';
    $('line', cross).setAttribute('x1', qx); $('line', cross).setAttribute('x2', qx);
    $$('circle.mk', cross).forEach(c => c.remove());
    const bq = q.p && CACHE.bens ? bensEm(q.p.m) : null;
    const pontos = q.p ? [...(soBens ? [] : [[q.p.valor, 'var(--accent)'], [q.p.aplicado, 'var(--c0)'], [q.p.real, 'var(--c2)']]), ...(bq != null ? [[bq, 'var(--c4)']] : [])] : [[q.hist, 'var(--accent)']];
    for (const [v, c] of pontos) {
      const ci = document.createElementNS('http://www.w3.org/2000/svg', 'circle');
      ci.setAttribute('class', 'pt mk'); ci.setAttribute('cx', qx); ci.setAttribute('cy', Y(v)); ci.setAttribute('r', 4.5); ci.setAttribute('fill', c);
      cross.appendChild(ci);
    }
    tip.textContent = '';
    const dt = new Date(q.t);
    const cab = document.createElement('div'); cab.className = 't-d';
    cab.textContent = q.p ? (q.p.m === 0 ? 'Hoje' : `${fMesAno(dt)} · projetado`) : `${fData(dt)} · registrado`;
    tip.appendChild(cab);
    const linhas = q.p
      ? [...(soBens ? [] : [[q.p.valor, 'Projetado', 'var(--accent)', true], [q.p.aplicado, 'Valor investido', 'var(--c0)'], [q.p.real, 'Em dinheiro de hoje', 'var(--c2)']]), ...(bq != null ? [[bq, 'Bens', 'var(--c4)']] : [])]
      : [[q.hist, 'Registrado', 'var(--accent)']];
    for (const [v, n, c, tr] of linhas) {
      const row = document.createElement('div'); row.className = 't-r';
      const k = document.createElement('i'); k.className = 'k' + (tr ? ' tr' : ''); k.style.setProperty('--kc', c);
      const b = document.createElement('b'); b.textContent = brl(v, 0);
      const s = document.createElement('span'); s.textContent = n;
      row.append(k, b, s); tip.appendChild(row);
    }
    tip.style.display = '';
    const tw = tip.offsetWidth;
    tip.style.left = Math.min(Math.max(0, qx > W / 2 ? qx - tw - 12 : qx + 12), W - tw) + 'px';
  };
  const esconder = () => { tip.style.display = 'none'; cross.style.display = 'none'; };
  el.onpointerdown = mostrar;
  el.onpointermove = mostrar;
  el.onpointerleave = esconder;
}

function grupos(lista, agrup) {
  const ps = pessoas();
  const m = new Map();
  for (const i of lista) {
    let k, nome, cor;
    if (agrup === 'banco') { const b = bancoDe(i.banco); k = i.banco || '-'; nome = b?.nome || 'Sem banco'; cor = corOk(b?.cor) || 'var(--c0)'; }
    else if (agrup === 'dono') { k = dono(i); nome = k === 'Meu' ? 'Seu' : k; cor = k === 'Meu' ? 'var(--accent)' : corDaPessoa(k) || `var(--c${(ps.indexOf(k) % 7) + 2})`; }
    else if (agrup === 'tipo') { const ti = TIPOS.findIndex(t => t.id === i.tipo); k = i.tipo || 'outro'; nome = tipoDe(i.tipo).nome; cor = ti >= 0 && ti < 8 ? `var(--c${ti + 1})` : 'var(--c0)'; }
    else { k = i.liquidez === 'diaria' ? 'diaria' : 'venc'; nome = k === 'diaria' ? 'Liquidez diária' : 'Só no vencimento'; cor = k === 'diaria' ? 'var(--c1)' : 'var(--c2)'; }
    const g = m.get(k) || { k, nome, cor, v: 0, n: 0, mes: 0, perde: 0 };
    const v = valorHoje(i);
    g.v += v; g.n++; g.mes += rendeMes(v, taxaAnual(i)); g.perde += perdeMesInv(i, v);
    m.set(k, g);
  }
  return [...m.values()].sort((a, b) => b.v - a.v);
}

function grafComposicao(lista) {
  const u = S.ui;
  const gs = grupos(lista, u.gAgrup);
  if (comBensG()) { gs.push({ k: '_bens', nome: 'Bens da casa', cor: 'var(--c4)', v: S.bens.hoje, n: S.bens.n, mes: 0, bens: true }); gs.sort((a, b) => b.v - a.v); }
  const total = gs.reduce((s, g) => s + g.v, 0) || 1;
  const sel = gs.find(g => g.k === u.gSel);
  const opts = [['banco', 'Banco'], ['dono', 'De quem'], ['tipo', 'Tipo'], ['liq', 'Liquidez']];
  // 1.92.0: o Agrupar por da família (antes, botões soltos)
  // 1.148.0: o Agrupar por no cartão do alto das listas, como o Horizonte da Evolução (o PADROES.md, «O alto das listas»)
  const agr = agruparHtml('divisao', opts.map(([k, n]) => [k, n, { banco: 'bank', dono: 'user', tipo: 'layers', liq: 'clock' }[k]]), u.gAgrup, k => `data-a="g" data-k="gAgrup" data-v="${k}"`);
  let html = agr ? `<div class="card alto-lista">${agr}</div>` : '';
  html += `<div class="graf-card inv-graf">
    <div class="stat-duo no-graf"><div><span>Total</span><b>${brl(total, 0)}</b></div><div><span>Rende por mês</span><b>${brl(gs.reduce((s, g) => s + g.mes, 0), 0)}</b></div></div>
    <div class="pilha-cap">${sel ? `<b>${esc(sel.nome)}</b> · ${brl(sel.v, 0)} · ${pct1(sel.v / total * 100)}%` : ''}</div>
    <div class="pilha" role="img" aria-label="Divisão do dinheiro por ${opts.find(o => o[0] === u.gAgrup)[1].toLowerCase()}">
      ${gs.map(g => `<i data-a="g" data-k="gSel" data-v="${esc(g.k)}" style="--c:${g.cor};flex:${g.v / total} 1 0"></i>`).join('')}</div>
    <div class="comp-lista">${gs.map(g => `<div class="comp${u.gSel === g.k ? ' on' : ''}" data-a="g" data-k="gSel" data-v="${esc(g.k)}" style="--c:${g.cor}">
      <span class="sq"></span><div class="nm"><b>${esc(g.nome)}</b><span class="sub">${g.bens ? `${plural(g.n, 'item', 'itens')} · ${varAno(S.bens.perde_ano)}` : `${plural(g.n, 'investimento', 'investimentos')} · ${g.perde > g.mes ? `perde ≈ ${brl(g.perde - g.mes, 0)}/mês` : `≈ ${brl(g.mes, 0)}/mês`}`}</span></div>
      <div class="vl">${brl(g.v, 0)}<small>${pct1(g.v / total * 100)}%</small></div>
      <div class="barra"><i style="width:${(g.v / gs[0].v * 100).toFixed(1)}%"></i></div></div>`).join('')}</div>
  </div>`;
  return html + (u.gAgrup === 'liq' ? grafVencimentos(lista) : '');
}

// Divisão › Liquidez: quando o dinheiro libera. Por ano, a coluna Imediato (liquidez diária, sem vencimento ou já vencido) e
// cada ano com vencimento; por mês, os meses com vencimento de um ano (e o Imediato antes, no primeiro ano). O valor é o de hoje; embaixo, os investimentos (os imediatos e depois
// em ordem de data). Tocar numa coluna mostra o valor dela e só os investimentos dela; tocar de novo desmarca. Bens ficam de fora.
function grafVencimentos(lista) {
  const u = S.ui, esteAno = String(hoje().getFullYear()), h = iso(hoje());
  const todos = lista.filter(i => i.tipo !== 'bens').map(i => {
    const d = pData(i.vencimento), dia = d ? iso(d) : '';
    return { i, d, v: valorHoje(i), passou: !!d && dia < h, venceHoje: dia === h, imed: i.liquidez === 'diaria' || !d || dia <= h, ano: dia.slice(0, 4), ym: dia.slice(0, 7) };
  });
  const imed = todos.filter(x => x.imed).sort((a, b) => (b.passou - a.passou) || (a.passou ? a.d - b.d : b.v - a.v));
  const itens = todos.filter(x => !x.imed).sort((a, b) => a.d - b.d || b.v - a.v);
  if (!itens.length) return '';
  const anos = [...new Set(itens.map(x => x.ano))], proximo = anos[0];
  const ano = u.gVenc ? (anos.includes(u.gVenc) ? u.gVenc : proximo) : '';
  // por mês, só os meses com vencimento; o Imediato vem antes do primeiro ano (por ano e no Por mês dele), porque é agora
  const comImed = imed.length > 0 && (!ano || ano === proximo);
  const cols = (comImed ? [{ k: 'imediato', rot: 'Imediato', nome: 'Imediato', l: imed }] : [])
    .concat(ano ? [...new Set(itens.filter(x => x.ano === ano).map(x => x.ym))].map(ym => ({ k: ym, rot: MESES[+ym.slice(5) - 1], nome: maiuscula(nomeMes(ym)), l: itens.filter(x => x.ym === ym) }))
      : anos.map(a => ({ k: a, rot: a, nome: a, l: itens.filter(x => x.ano === a) })))
    .map(c => Object.assign(c, { v: c.l.reduce((s, x) => s + x.v, 0) }));
  const denso = cols.length > 8; // muitas colunas: sem o valor em cima, colunas mais juntas e, por ano, o ano com dois números (’27)
  if (denso && !ano) cols.forEach(c => { if (c.k !== 'imediato') c.rot = '’' + c.k.slice(2); });
  const sel = cols.find(c => c.k === u.gVencSel && c.l.length);
  const max = Math.max(1, ...cols.map(c => c.v));
  const mostra = sel ? sel.l : ano ? itens.filter(x => x.ano === ano) : imed.concat(itens);
  const k = anos.indexOf(ano), antes = anos[k - 1], depois = k >= 0 ? anos[k + 1] : undefined;
  const passo = (v, txt, n) => `<button class="icbtn" data-a="g-venc" data-k="ano" data-v="${v || ''}" aria-label="${txt}"${v ? '' : ' disabled'}>${ic(n < 0 ? 'chevL' : 'chev')}</button>`;
  // a coluna Imediato com espaço para o nome; as outras dividem o resto (o gráfico e o eixo com as mesmas colunas)
  const tpl = comImed && cols.length > 1 ? ` style="--cols:${cols.length - 1}"` : '';
  const quando = x => x.passou ? `venceu ${fData(x.d)}` : x.venceHoje ? 'vence hoje' : !x.imed ? `vence ${fData(x.d)}` : x.i.liquidez === 'diaria' ? 'liquidez diária' : 'sem vencimento';
  return `<div class="graf-card venc-card"><h3 class="g-tit">${rotIc('calendar')}<span>Vencimentos</span></h3>
    <div class="chips c2"><button class="chip${ano ? '' : ' on'}" data-a="g-venc" data-k="ano" data-v="">${ic('calendar', 'ic-s')}Por ano</button>
      <button class="chip${ano ? ' on' : ''}" data-a="g-venc" data-k="ano" data-v="${ano || (sel && sel.k !== 'imediato' ? sel.k : proximo)}">${ic('calendar-days', 'ic-s')}Por mês</button></div>
    ${ano ? `<div class="mes-nav venc-nav">${passo(antes, 'Ano anterior com vencimento', -1)}<div class="mes-nome">${ano}</div>${passo(depois, 'Próximo ano com vencimento', 1)}</div>` : ''}
    <div class="venc-cap" aria-live="polite"><b>${esc(sel ? sel.nome : ano || 'Todos')}</b> · ${brl(mostra.reduce((s, x) => s + x.v, 0), 0)} · ${plural(mostra.length, 'investimento', 'investimentos')}</div>
    <div class="venc-chart${denso ? ' denso' : ''}${sel ? ' sel' : ''}" role="group" aria-label="Vencimentos por ${ano ? 'mês de ' + ano : 'ano'}"${tpl}>${cols.map(c =>
      `<button class="venc-bar" data-a="g-venc" data-k="sel" data-v="${c.k}" aria-pressed="${c === sel}" aria-label="${esc(c.nome)}: ${brl(c.v, 0)}, ${plural(c.l.length, 'investimento', 'investimentos')}">${denso ? '' : `<small>${compacto(c.v)}</small>`}<i style="height:${Math.max(3, Math.round(c.v / max * (denso ? 96 : 80)))}%"></i></button>`).join('')}</div>
    <div class="venc-eixo${denso ? ' denso' : ''}" aria-hidden="true"${tpl}>${cols.map(c => `<span${c.k === (ano ? h.slice(0, 7) : esteAno) ? ' class="hoje"' : ''}>${c.rot}</span>`).join('')}</div>
    <div class="venc-lista">${mostra.map(x => { const b = bancoDe(x.i.banco); return `<button class="venc-it" data-a="inv" data-id="${esc(x.i.id)}" style="--c:${corOk(b?.cor) || 'var(--c0)'}">
      <span class="sq"></span><span class="nm"><b>${esc(x.i.nome)}</b><span class="sub">${esc(bancoDoInvest(x.i) || 'Sem banco')} · ${esc(tipoDe(x.i.tipo).nome)}</span></span>
      <span class="vl">${brl(x.v, 0)}<small${x.passou ? ' class="alerta"' : ''}>${quando(x)}</small></span></button>`; }).join('')}</div>
  </div>`;
}

/* ------------------------------------------------------------------ caixa: base */
const CATEGORIAS_PADRAO = [
  ['c-moradia', 'Moradia', 'despesa', '#62B5FF'], ['c-mercado', 'Mercado', 'despesa', '#4ED3A6'],
  ['c-restaurantes', 'Restaurantes', 'despesa', '#FFA23E'], ['c-transporte', 'Transporte', 'despesa', '#B99BFF'],
  ['c-contas', 'Contas da casa', 'despesa', '#F2C14E'], ['c-saude', 'Saúde', 'despesa', '#FF77A9'],
  ['c-educacao', 'Educação', 'despesa', '#FF8A65'], ['c-lazer', 'Lazer', 'despesa', '#3CCBDA'],
  ['c-assinaturas', 'Assinaturas', 'despesa', '#FF5A4F'], ['c-compras', 'Compras', 'despesa', '#B5B9C2'],
  ['c-pets', 'Pets', 'despesa', '#8BD45F'], ['c-impostos', 'Impostos e taxas', 'despesa', '#FFA23E'],
  ['c-outros-gastos', 'Outros gastos', 'despesa', '#B5B9C2'], ['c-investimentos', 'Investimentos', 'despesa', '#8F9BFF'],
  ['c-salario', 'Salário', 'receita', '#4ED3A6'], ['c-freelance', 'Freelance', 'receita', '#62B5FF'],
  ['c-rendimentos', 'Rendimentos', 'receita', '#B99BFF'], ['c-vendas', 'Vendas', 'receita', '#FFA23E'],
  ['c-reembolso', 'Reembolso', 'receita', '#F2C14E'], ['c-outros-receb', 'Outros recebimentos', 'receita', '#B5B9C2'],
].map(([id, nome, tipo, cor]) => ({ id, nome, tipo, cor }));
const MESES_LONGOS = ['janeiro', 'fevereiro', 'março', 'abril', 'maio', 'junho', 'julho', 'agosto', 'setembro', 'outubro', 'novembro', 'dezembro'];
const DIAS_SEMANA = ['dom', 'seg', 'ter', 'qua', 'qui', 'sex', 'sáb'];

const ymDe = s => String(s || '').slice(0, 7);
const ymHoje = () => iso(hoje()).slice(0, 7);
function addYm(ym, n) { const [a, m] = ym.split('-').map(Number); return iso(new Date(a, m - 1 + n, 1)).slice(0, 7); }
function nomeMes(ym, curto) { const [a, m] = ym.split('-').map(Number); return curto ? `${MESES[m - 1]}/${String(a).slice(2)}` : `${MESES_LONGOS[m - 1]} de ${a}`; }
const maiuscula = t => t.charAt(0).toUpperCase() + t.slice(1);
function dataNoMes(ym, dia) {
  const [a, m] = ym.split('-').map(Number);
  const ult = new Date(a, m, 0).getDate();
  return `${ym}-${String(Math.min(Math.max(1, +dia || 1), ult)).padStart(2, '0')}`;
}
const somaMeses = (data, n) => dataNoMes(addYm(ymDe(data), n), +String(data).slice(8, 10));
// 1.165.0 (o dono: «a conta que vence num feriado vai para o próximo dia útil, junto com a regra do fim de semana»): os
// feriados nacionais. O servidor manda os da BrasilAPI (FERIADOS_API, por ano); o ano que não veio é calculado aqui: as
// datas fixas e, pela Páscoa, o Carnaval, a Sexta-feira Santa e o Corpus Christi. A mesma conta do calc.feriados_calculados.
const FERIADOS_FIXOS = [['01-01', 'Confraternização mundial'], ['04-21', 'Tiradentes'], ['05-01', 'Dia do trabalho'],
  ['09-07', 'Independência do Brasil'], ['10-12', 'Nossa Senhora Aparecida'], ['11-02', 'Finados'],
  ['11-15', 'Proclamação da República'], ['11-20', 'Dia da consciência negra'], ['12-25', 'Natal']];
const FERIADOS_PASCOA = [[-48, 'Carnaval'], [-47, 'Carnaval'], [-2, 'Sexta-feira Santa'], [0, 'Páscoa'], [60, 'Corpus Christi']];
let FERIADOS_API = {};
const FER_CALC = new Map();
function pascoa(a) {
  const g = a % 19, b = Math.floor(a / 100), c = a % 100;
  const h = (19 * g + b - Math.floor(b / 4) - Math.floor((b - Math.floor((b + 8) / 25) + 1) / 3) + 15) % 30;
  const l = (32 + 2 * (b % 4) + 2 * Math.floor(c / 4) - h - (c % 4)) % 7, m = Math.floor((g + 11 * h + 22 * l) / 451);
  const n = h + l - 7 * m + 114;
  return iso(new Date(a, Math.floor(n / 31) - 1, (n % 31) + 1));
}
function feriadosCalculados(a) {
  if (!FER_CALC.has(a)) {
    const p = pascoa(a), out = {};
    for (const [x, n] of FERIADOS_PASCOA) out[somaDia(p, x)] = n;
    for (const [md, n] of FERIADOS_FIXOS) if (md !== '11-20' || a >= 2024) out[`${a}-${md}`] = n;  // Tiradentes na Páscoa
    FER_CALC.set(a, out);
  }
  return FER_CALC.get(a);
}
const feriadosDoAno = a => FERIADOS_API[a] || feriadosCalculados(a);
// o nome do feriado nacional no dia (AAAA-MM-DD); '' se não é feriado
const feriado = s => /^\d{4}-\d{2}-\d{2}/.test(String(s || '')) ? feriadosDoAno(+String(s).slice(0, 4))[String(s).slice(0, 10)] || '' : '';
const diaUtil = s => { const w = pData(s).getDay(); return w !== 0 && w !== 6 && !feriado(s); };
// os do servidor: {ano: {AAAA-MM-DD: nome}}; o que não é uma lista de datas fica de fora
function definirFeriados(f) {
  FERIADOS_API = {};
  for (const [a, l] of Object.entries(f && typeof f === 'object' ? f : {}))
    if (/^\d{4}$/.test(a) && l && typeof l === 'object' && Object.keys(l).length) FERIADOS_API[+a] = l;
}
// 1.152.0 (o dono, com o print do Todo dia 10 do salário: "precisamos de opção para indicar que se a data cai em final de
// semana ele deve jogar para a próxima segunda"): o fds do fixo, «seg» ou «sex»; sem ele, o dia fica onde cai. 1.165.0: o
// feriado também: «seg» é o dia útil seguinte e «sex», o dia útil anterior. A mesma conta do calc.data_fixo.
const FDS = ['seg', 'sex'];
const FDS_TXT = { seg: 'no fim de semana ou feriado, no dia útil seguinte', sex: 'no fim de semana ou feriado, no dia útil anterior' };
function ajustaFds(data, fds) {
  if (!FDS.includes(fds)) return data;
  let s = data;
  while (!diaUtil(s)) s = somaDia(s, fds === 'seg' ? 1 : -1);
  return s;
}
const dataFixo = (r, ym) => ajustaFds(dataNoMes(ym, r.dia), r.fds);
const fdsTxt = r => FDS.includes(r && r.fds) ? ` (${FDS_TXT[r.fds]})` : '';
// depois de mudar o dia ou o fim de semana de um fixo: os meses já lançados, a partir de `desde`, ainda não pagos nem pulados
// e no dia que a regra de antes dava, vão para o dia da regra nova (o calc.realinhar)
function realinharFixo(d, antes, r, desde) {
  for (const l of d.lancamentos) {
    if (l.recorrencia !== r.id || !/^\d{4}-\d{2}$/.test(l.competencia || '') || l.competencia < desde || l.pago || l.pulado) continue;
    if (String(l.data || '').slice(0, 10) === dataFixo(antes, l.competencia)) l.data = dataFixo(r, l.competencia);
  }
}
const somaDia = (s, n) => { const x = pData(s); x.setDate(x.getDate() + n); return iso(x); };

// memória por versão dos dados (recalcula só quando S.d muda)
let MEMO = { d: null };
function memo(k, fn) { if (MEMO.d !== S.d) MEMO = { d: S.d }; if (!(k in MEMO)) MEMO[k] = fn(); return MEMO[k]; }

/* 1.150.0 (o dono: "meu salario é do mes, então novembro eu recebo dia 10 de dezembro, mas a fatura do dia 03 de dezembro
   ainda cai na competencia de novembro"): O mês fecha (Configurações › Opções › Fluxo de caixa) no último dia, num dia fixo
   ou no dia em que o salário entra. Com o dia 10, «novembro» vai de 11/11 a 10/12. O mês tem o nome de onde fica a maior
   parte dele: fechando até o dia 15, o mês em que começa; depois, o em que termina. As mesmas contas do calc.fecha_cfg,
   fim_comp, ini_comp e comp_ym. Sem escolha, o mês do calendário, como sempre. */
const FECHA_DIA_PADRAO = 10;
function fechaCfg() {
  return memo('fecha', () => {
    const a = S.d.ajustes;
    if (a.mes_fecha === 'dia') { const d = a.mes_dia; return { modo: 'dia', dia: Number.isInteger(d) && d >= 1 && d <= 28 ? d : FECHA_DIA_PADRAO }; }
    if (a.mes_fecha === 'salario') {
      const r = S.d.recorrencias.find(x => x.id === a.mes_fixo && x.tipo === 'receita');
      if (r) return { modo: 'salario', dia: Math.max(1, Math.min(31, Math.trunc(+r.dia) || 1)), r };
    }
    return { modo: 'ultimo', dia: 31 };
  });
}
const compOn = () => fechaCfg().modo !== 'ultimo';
function fimComp(ym) {
  return memo('fc:' + ym, () => {
    const c = fechaCfg();
    if (c.modo === 'ultimo') return dataNoMes(ym, 31);
    const k = c.dia <= 15 ? addYm(ym, 1) : ym;
    if (c.modo === 'salario') {
      const x = S.d.lancamentos.find(l => l.recorrencia === c.r.id && l.competencia === k && !l.pulado);
      if (x && pData(x.data)) return String(x.data).slice(0, 10);
      return dataFixo(c.r, k);  // 1.152.0: o salário no fim de semana vai para a segunda (ou a sexta)
    }
    return dataNoMes(k, c.dia);
  });
}
const iniComp = ym => somaDia(fimComp(addYm(ym, -1)), 1);
// o mês do caixa (AAAA-MM) de uma data AAAA-MM-DD
function compYm(dt) {
  const ym = ymDe(dt);
  if (!compOn()) return ym;
  for (const k of [addYm(ym, -1), ym]) if (dt <= fimComp(k)) return k;
  return addYm(ym, 1);
}
const compHoje = () => compYm(iso(hoje()));
const diaMes = s => `${s.slice(8, 10)}/${s.slice(5, 7)}`;
const faixaComp = ym => `${diaMes(iniComp(ym))} a ${diaMes(fimComp(ym))}`;

function contas() {
  return memo('contas', () => {
    const out = [];
    for (const b of S.d.bancos) for (const c of b.contas || []) out.push(Object.assign({}, c, { banco: b.id, bancoNome: b.nome, cor: b.cor }));
    return out;
  });
}
const contaDe = id => contas().find(c => c.id === id);
const nomeConta = c => c ? c.bancoNome + (c.pessoa ? ' · ' + c.pessoa : '') : 'Sem conta';
const ehRec = l => l.tipo === 'receita';
const sinal = l => ehRec(l) ? 1 : -1;
// 1.192.0: o estorno é um recebimento no cartão (a compra devolvida): desconta da fatura e não entra na conta. No que entrou e
// saiu do mês, é uma saída a menos; se ele passa das compras, o que sobra conta como entrada (o estorno e o sem_negativo do calc.py)
const ehEstorno = l => ehRec(l) && !!l.cartao;
const ehEntrada = l => ehRec(l) && !ehEstorno(l);
const valorSaida = l => (ehEstorno(l) ? -1 : 1) * (+l.valor || 0);
const semNegativo = (ent, sai) => sai < 0 ? [ent - sai, 0] : [ent, sai];
const catDe = id => S.d.categorias.find(c => c.id === id);
const corCat = l => l.ajuste ? '#B5B9C2' : (corOk(catDe(l.categoria)?.cor) || '#B5B9C2');

function dataCaixa(l) {
  if (l.vinculo && l.tipo !== 'receita') { const dv = dataVinculo(l); if (dv) return dv; }
  if (!l.cartao) return l.data;
  if (l.pago && l.fatura) return l.fatura;  // 1.192.0: a compra paga fica na fatura em que foi paga
  const c = contaDe(l.conta), d = pData(l.data);
  return c && c.cartao && d ? faturaDe(c, d, l, l.grupo ? memo('parcelas', () => primeirasParcelas(S.d)).get(l.grupo) : null) : l.data;
}
// o vencimento da fatura que pega a compra do dia d: do dia do fechamento em diante, a seguinte (o fatura_de do calc.py). 1.192.0:
// num mês mais curto que o dia do fechamento (fecha 31, compra em 30/11), o último dia do mês é o do fechamento; e as parcelas de
// uma compra caem uma em cada fatura: quem diz se é a do mês ou a seguinte é a primeira (o dia 30 vira 28 em fevereiro). A
// parcela que mudou de dia à mão segue a data dela
function faturaDe(c, d, l, primeira) {
  const fech = +c.fechamento || 1, venc = +c.vencimento || 10;
  const fechou = x => x.getDate() >= Math.min(fech, new Date(x.getFullYear(), x.getMonth() + 1, 0).getDate());
  const k = primeira ? numParcela(l) : 0;
  let passou = fechou(d);
  if (k && dataNoMes(addYm(ymDe(iso(primeira.d)), k - primeira.k), primeira.dia) === iso(d)) passou = primeira.d.getDate() === primeira.dia ? fechou(primeira.d) : primeira.dia >= fech;
  return dataNoMes(iso(new Date(d.getFullYear(), d.getMonth() + (passou ? 1 : 0) + (venc <= fech ? 1 : 0), 1)).slice(0, 7), venc);
}
const numParcela = l => +(/^(\d+)\/\d+$/.exec(l.parcela || '') || [])[1] || 0;
// a primeira parcela de cada compra parcelada no cartão: a data, o número e o dia da compra (o maior do grupo)
function primeirasParcelas(d) {
  const out = new Map();
  for (const l of d.lancamentos) {
    const k = l.grupo && l.cartao ? numParcela(l) : 0, x = k ? pData(l.data) : null;
    if (!x) continue;
    const era = out.get(l.grupo), dia = Math.max(x.getDate(), era ? era.dia : 0);
    out.set(l.grupo, !era || k < era.k ? { d: x, k, dia } : { d: era.d, k: era.k, dia });
  }
  return out;
}
// 1.192.0: o dia em que o que está pago mexeu no saldo: o do caixa ou, pago antes de vencer, o em que foi pago (pago_em)
const diaPago = (l, dc = l.dc || dataCaixa(l)) => l.pago_em && l.pago_em < dc ? l.pago_em : dc;
// 1.192.0: a compra paga guarda a fatura em que ficou, e o que é pago antes de vencer, o dia: quem grava isso é o servidor (o
// carimbar_pagos do calc.py); aqui, a mesma conta para a prévia
const chavePago = l => [l.data, l.conta || '', !!l.cartao].join('|');
function faturaEm(l, d, parcelas) {
  const c = l.cartao && d.bancos.flatMap(b => b.contas || []).find(x => x.id === l.conta), dt = pData(l.data);
  return c && c.cartao && dt ? faturaDe(c, dt, l, parcelas.get(l.grupo)) : '';
}
function pagosDe(d) {
  const p = primeirasParcelas(d);
  return new Map(d.lancamentos.filter(l => l.pago).map(l => [l.id, [chavePago(l), l.fatura || faturaEm(l, d, p)]]));
}
function carimbarPagos(d, antes) {
  const hj = iso(hoje()), p = primeirasParcelas(d);
  for (const l of d.lancamentos) {
    if (!l.pago || l.pulado) { delete l.fatura; delete l.pago_em; continue; }
    const era = antes.get(l.id);
    if (era && era[0] === chavePago(l)) { if (era[1] && !l.fatura) l.fatura = era[1]; continue; }
    // a fatura que veio diferente da gravada é a do Desfazer: fica
    if (!l.fatura || (era && l.fatura === era[1])) { const f = faturaEm(l, d, p); if (f) l.fatura = f; else delete l.fatura; }
    if (!l.pago_em && (l.fatura || l.data) > hj) l.pago_em = hj;
  }
}

// 1.98.0: o que o app aprende com o uso, sem a IA (as mesmas contas do calc.py: chave_descricao e categoria_aprendida)
const MES_DESC_RE = /\b(?:de |do |da )?(?:janeiro|fevereiro|marco|abril|maio|junho|julho|agosto|setembro|outubro|novembro|dezembro)\b/g;
const chaveDescricao = t => semAcento(t).replace(MES_DESC_RE, ' ').replace(/[^a-z ]+/g, ' ').split(' ').filter(Boolean).join(' ');
function maisComum(cats) {
  const conta = new Map();
  cats.forEach((c, i) => conta.set(c, [(conta.get(c) || [0])[0] + 1, i]));
  let melhor = null;
  for (const [c, v] of conta) if (!melhor || v[0] > melhor[1][0] || (v[0] === melhor[1][0] && v[1] > melhor[1][1])) melhor = [c, v];
  return [melhor[0], melhor[1][0]];
}
function categoriaAprendida(tipo, descricao) {
  const k = chaveDescricao(descricao);
  if (!k) return '';
  const padrao = tipo === 'receita' ? 'c-outros-receb' : 'c-outros-gastos';
  const cats = new Set(S.d.categorias.filter(c => (c.tipo || 'despesa') === tipo).map(c => c.id));
  const usados = S.d.lancamentos.filter(l => (l.tipo || 'despesa') === tipo && !l.ajuste && cats.has(l.categoria) && l.categoria !== padrao)
    .map(l => [chaveDescricao(l.descricao), l.categoria]);
  const iguais = usados.filter(u => u[0] === k).map(u => u[1]).slice(-12);
  if (iguais.length) return maisComum(iguais)[0];
  const p = k.split(' ')[0];
  if (p.length < 4) return '';
  const parecidos = usados.filter(u => u[0].split(' ')[0] === p).map(u => u[1]).slice(-12);
  if (parecidos.length >= 3) { const [c, n] = maisComum(parecidos); if (n / parecidos.length >= 0.8) return c; }
  return '';
}

function ocorrencia(r, ym) {
  const o = Object.assign({}, r, { id: `v:${r.id}:${ym}`, virtual: true, recorrencia: r.id, competencia: ym, data: dataFixo(r, ym), pago: false });
  delete o.inicio; delete o.fim; delete o.dia; delete o.fds;
  o.dc = dataCaixa(o);
  return o;
}
// 1.192.0 (o dono: "todos esses casos deve ter uma opção 'Outros' para que a pessoa tenha a libverdade total de indicar a cada
// quantos dias ela quer fazer/ quantas horas, etc..."): o Outro do Repetir é o fixo de tantos em tantos meses, guardado com
// freq 'meses' e o cada (24 = a cada 2 anos). As contas são as do calc.py: meses_fixo, repeticao, cada_fixo, ativa_em, ainda_vale
const OUTRO_ATE = { minutos: 600, horas: 10, dias: 365, meses: 120, anos: 10 };  // o número do Outro: de 1 a tanto
const numeroOutro = (v, un) => Number.isInteger(v) && v >= 1 && v <= OUTRO_ATE[un] ? v : 0;
const mesesFixo = r => r.freq === 'anual' ? 12 : r.freq === 'meses' && numeroOutro(r.cada, 'meses') || 1;
const repeticao = n => n === 12 ? { freq: 'anual' } : n > 1 ? { freq: 'meses', cada: n } : {};
const cadaTxt = n => n === 1 ? 'todo mês' : n === 12 ? 'todo ano' : n % 12 ? `a cada ${n} meses` : `a cada ${n / 12} anos`;
const diasTxt = n => n === 1 ? 'todo dia' : `a cada ${n} dias`;
const porTempo = t => t.replace(/^todo /, 'por ');  // depois de um valor: por mês, por ano, a cada 3 meses
// todo dia 10; todo ano em março, dia 10; a cada 3 meses, dia 10
const quandoFixo = r => { const n = mesesFixo(r); return n === 1 ? `todo dia ${r.dia}` : `${cadaTxt(n)}${n % 12 ? '' : ` em ${MESES_LONGOS[+String(r.inicio).slice(5, 7) - 1]}`}, dia ${r.dia}`; };
// A recorrência acontece na competência ym? Todo mês; no mês em que começou, todo ano; ou de tantos em tantos meses, contados do começo.
const difYm = (a, b) => (+b.slice(0, 4) - +a.slice(0, 4)) * 12 + +b.slice(5, 7) - +a.slice(5, 7);  // de um mês ao outro
function ativaEm(r, ym) {
  const ini = r.inicio || '9999-99', n = mesesFixo(r);
  return ini <= ym && !(r.fim && r.fim < ym) && (n === 1 || difYm(ini, ym) % n === 0);
}
/* 1.192.0: a data de um fixo de tantos em tantos meses levada para outro mês, no Salvar todas as vezes: antes, só o dia mudava. As vezes
   que faltam andam a mesma distância. A que já passou sem pagar fica no mês dela, e a que já foi paga, com a data de quando foi. */
function andarFixo(d, antes, r, ymc, salto) {
  const de = ymc < ymHoje() ? ymc : ymHoje(), da = ym => d.lancamentos.find(l => l.recorrencia === r.id && l.competencia === ym);
  let ym = antes.inicio;
  for (let l; ativaEm(antes, ym) && (l = da(ym), ym < de || (l && (l.pago || l.pulado))); ym = addYm(ym, mesesFixo(antes))) {
    if (!l) d.lancamentos.push(materializar(Object.assign(ocorrencia(r, ym), { data: dataFixo(antes, ym) })));
  }
  if (!ativaEm(antes, ym)) return;  // o fixo já acabou: não falta nenhuma
  r.inicio = addYm(ym, salto);
  if (r.fim) r.fim = addYm(r.fim, salto);
  for (const l of d.lancamentos) {
    if (l.recorrencia !== r.id || !(l.competencia >= ym)) continue;
    const vai = addYm(l.competencia, salto);
    if (!l.pago && !l.pulado && String(l.data || '').slice(0, 10) === dataFixo(antes, l.competencia)) l.data = dataFixo(r, vai);
    l.competencia = vai;
  }
}
// o fixo ainda acontece depois do mês ym? 12 meses à frente, ou uma volta inteira do de 2 anos
function aindaVale(r, ym) {
  for (let k = Math.max(12, mesesFixo(r)); k > 0; k--) if (ativaEm(r, addYm(ym, k))) return true;
  return false;
}
function proximaYm(r) {
  let ym = addYm(ymHoje(), 1) < (r.inicio || '') ? r.inicio : addYm(ymHoje(), 1);
  for (let k = 0; k < Math.max(12, mesesFixo(r)) && !ativaEm(r, ym); k++) ym = addYm(ym, 1);
  return ym;
}
// a próxima data do fixo, de hoje em diante; o que acabou não tem
function proximaVez(r) {
  const hj = iso(hoje());
  let ym = ymHoje() < (r.inicio || '') ? r.inicio : ymHoje();
  for (let k = 0; k <= Math.max(12, mesesFixo(r)); k++, ym = addYm(ym, 1)) if (ativaEm(r, ym) && dataFixo(r, ym) >= hj) return dataFixo(r, ym);
  return '';
}
// 2 de fevereiro; 2 de fevereiro de 2028 (o ano, só quando não é este)
const diaExtenso = d => `${+d.slice(8, 10)} de ${MESES_LONGOS[+d.slice(5, 7) - 1]}${d.slice(0, 4) === iso(hoje()).slice(0, 4) ? '' : ` de ${d.slice(0, 4)}`}`;
// Aporte: um tipo de conta a pagar, o compromisso de aplicar nos seus investimentos. Os aportes fixos
// (todo mês, todo ano dividido por 12, ou a cada 3 meses dividido por 3) somam o aporte por mês da projeção na aba Invest.
const recPorId = () => memo('recId', () => new Map(S.d.recorrencias.map(r => [r.id, r])));
const ehAporte = l => !!(l.aporte || (l.recorrencia && recPorId().get(l.recorrencia)?.aporte));
const aportesFixos = () => S.d.recorrencias.filter(r => r.aporte && (!r.fim || r.fim >= ymHoje()));
const aporteMensal = () => round2(aportesFixos().reduce((s, r) => s + mensalRec(r), 0));
function novoAporte() {
  abrirLancamento(null, { tipo: 'despesa', aporte: true, categoria: 'c-investimentos', repete: 'mensal', cartao: false });
}
/* --------- créditos e descontos do recebimento: o bruto entra, impostos e plano descontados na fonte saem no mesmo dia */
const temPartes = l => Array.isArray(l.partes) && l.partes.length > 0;
const temDescontos = l => ehRec(l) && Array.isArray(l.descontos) && l.descontos.length > 0;
const somaPartes = partes => round2((partes || []).reduce((s, p) => s + (+p.valor || 0), 0));
function parteDe(l, id) { return id && temPartes(l) ? l.partes.find(p => p.id === id) : null; }
const baseDesc = (l, x) => { const p = parteDe(l, x.base); return p ? (+p.valor || 0) : (+l.valor || 0); };
const valorDesc = (l, x) => round2(x.modo === 'pct' ? baseDesc(l, x) * (+x.valor || 0) / 100 : (+x.valor || 0));
function descontosDe(l) {
  if (!temDescontos(l) || l.desconto) return [];
  const out = [];
  for (const x of l.descontos) {
    const v = valorDesc(l, x);
    if (!(v > 0)) continue;
    out.push({ id: `d:${l.id}:${x.id}`, pai: l.id, paiDesc: l.descricao, desconto: true, tipo: 'despesa', descricao: x.descricao || 'Desconto',
      valor: v, categoria: x.categoria || '', conta: l.conta || '', cartao: false, data: l.data, dc: l.dc || l.data, pago: !!l.pago, pago_em: l.pago_em,
      competencia: l.competencia || null, regra: x, baseNome: parteDe(l, x.base)?.descricao || '' });
  }
  return out;
}
const totalDescontos = l => round2(descontosDe(l).reduce((s, d) => s + d.valor, 0));
const liquidoDe = l => round2((+l.valor || 0) - totalDescontos(l));
// 1.192.0: o que cai na conta de um recebimento fixo: sem os descontos e sem os gastos que saem dele (o plano de saúde descontado do
// salário), a mesma conta do Caixa e da janela; os Fixos esqueciam os gastos ligados
const ligadosDoFixo = (r, ym = ymHoje()) => S.d.recorrencias.filter(x => x.tipo !== 'receita' && x.vinculo === r.id && ativaEm(x, ym));
const liquidoFixo = r => round2(liquidoDe(r) - ligadosDoFixo(r).reduce((s, x) => s + (+x.valor || 0), 0));
const regraDesc = d => d.regra.modo === 'pct' ? `${pct(+d.regra.valor)}% ${d.baseNome ? 'de ' + d.baseNome : 'do bruto'}` : 'valor fixo';
const NA_FONTE = 'já pago, na fonte';
function comDescontos(lista) { const out = []; for (const l of lista) { out.push(l); for (const d of descontosDe(l)) out.push(d); } return out; }

/* --------- despesa ligada a um recebimento fixo (plano de saúde descontado do salário): a baixa dela vem com a do recebimento */
const recMat = () => memo('recMat', () => { const m = new Map(); for (const l of S.d.lancamentos) if (l.recorrencia && l.competencia) m.set(l.recorrencia + '|' + l.competencia, l); return m; });
const compDe = l => l.competencia || ymDe(l.data);
function dataVinculo(l) {
  const r = recPorId().get(l.vinculo);
  if (!r) return null;
  const ym = compDe(l), m = recMat().get(r.id + '|' + ym);
  return m && !m.pulado ? m.data : (ativaEm(r, ym) ? dataFixo(r, ym) : null);
}
const nomeVinculo = l => recPorId().get(l.vinculo)?.descricao || 'recebimento';
const recebimentosFixos = () => S.d.recorrencias.filter(r => r.tipo === 'receita' && (!r.fim || r.fim >= ymHoje()));
// quando um recebimento fixo muda de situação, as despesas ligadas a ele naquele mês acompanham (mesma data e conta)
function baixaVinculados(d, rec) {
  if (!rec || !rec.recorrencia || rec.tipo !== 'receita') return;
  const ym = rec.competencia || ymDe(rec.data);
  for (const r of d.recorrencias) {
    if (r.tipo === 'receita' || r.vinculo !== rec.recorrencia || !ativaEm(r, ym)) continue;
    const x = d.lancamentos.find(l => l.recorrencia === r.id && l.competencia === ym);
    if (x) { if (!x.pulado) Object.assign(x, { pago: !!rec.pago, data: rec.data, conta: rec.conta || x.conta, cartao: false }); }
    else if (rec.pago) d.lancamentos.push(materializar(Object.assign({}, r, { data: rec.data, recorrencia: r.id, competencia: ym, pago: true, conta: rec.conta || r.conta, cartao: false })));
  }
  for (const x of d.lancamentos) {
    if (x.tipo !== 'receita' && !x.recorrencia && x.vinculo === rec.recorrencia && ymDe(x.data) === ym) Object.assign(x, { pago: !!rec.pago, data: rec.data, conta: rec.conta || x.conta, cartao: false });
  }
}

function feitos() { return memo('feitos', () => new Set(S.d.lancamentos.filter(l => l.recorrencia).map(l => l.recorrencia + '|' + l.competencia))); }

// Tudo o que entra ou sai do caixa entre dois meses (pela data do caixa: no cartão, o vencimento da fatura)
function lancamentosEntre(ymIni, ymFim) {
  return memo(`e:${ymIni}:${ymFim}`, () => {
    const out = [];
    for (const l of S.d.lancamentos) {
      if (l.pulado) continue;
      const dc = dataCaixa(l), ym = compYm(dc);
      if (ym >= ymIni && ym <= ymFim) out.push(Object.assign({ dc }, l));
    }
    const f = feitos();
    // 1.150.0: com O mês fecha, o fixo do mês seguinte pode cair neste (o salário de 10/12 em novembro)
    for (let ym = addYm(ymIni, -2), ate = addYm(ymFim, 1); ym <= ate; ym = addYm(ym, 1)) {
      for (const r of S.d.recorrencias) {
        if (!ativaEm(r, ym) || f.has(r.id + '|' + ym)) continue;
        const o = ocorrencia(r, ym), y = compYm(o.dc);
        if (y >= ymIni && y <= ymFim) out.push(o);
      }
    }
    return comDescontos(out).sort((a, b) => a.dc < b.dc ? -1 : a.dc > b.dc ? 1 : (ehRec(b) - ehRec(a)));
  });
}
// Lançamentos pela data da compra (para as categorias)
function lancamentosCompetencia(ym) {
  return memo('c:' + ym, () => {
    const out = S.d.lancamentos.filter(l => !l.pulado && compYm(String(l.data || '').slice(0, 10)) === ym).map(l => Object.assign({ dc: dataCaixa(l) }, l));
    const f = feitos();
    // o mês antes e o depois: com O mês fecha, ou com o fim de semana levando o fixo para o mês vizinho (1.152.0)
    for (const y of [addYm(ym, -1), ym, addYm(ym, 1)]) {
      for (const r of S.d.recorrencias) {
        if (!ativaEm(r, y) || f.has(r.id + '|' + y)) continue;
        const o = ocorrencia(r, y);
        if (compYm(o.data) === ym) out.push(o);
      }
    }
    return comDescontos(out);
  });
}
function acharLanc(id) {
  if (String(id).startsWith('d:')) return acharLanc(String(id).slice(2, String(id).lastIndexOf(':')));
  if (String(id).startsWith('v:')) {
    const [, rid, ym] = id.split(':');
    const r = S.d.recorrencias.find(x => x.id === rid);
    return r ? ocorrencia(r, ym) : null;
  }
  const l = S.d.lancamentos.find(x => x.id === id);
  return l ? Object.assign({ dc: dataCaixa(l) }, l) : null;
}
function materializar(l, extra) {
  const o = { id: uid(), tipo: l.tipo, descricao: l.descricao, valor: +l.valor || 0, categoria: l.categoria || '', conta: l.conta || '',
    cartao: !!l.cartao, data: l.data, pago: !!l.pago, obs: l.obs || '', recorrencia: l.recorrencia || null, competencia: l.competencia || null };
  if (l.aporte) o.aporte = true;
  if (l.vinculo) o.vinculo = l.vinculo;
  if (temPartes(l)) o.partes = clone(l.partes);
  if (Array.isArray(l.descontos) && l.descontos.length) o.descontos = clone(l.descontos);
  return Object.assign(o, extra || {});
}

function saldoCaixa(ate = iso(hoje())) {
  return memo('s:' + ate, () => {
    let s = 0;
    for (const l of S.d.lancamentos) if (!l.pulado && l.pago && diaPago(l) <= ate) s += sinal(l) * (+l.valor || 0) - totalDescontos(l);
    return s;
  });
}
function resumoMes(ym) {
  let entrou = 0, saiu = 0, aEntrar = 0, aSair = 0;
  for (const l of lancamentosEntre(ym, ym)) {
    if (l.ajuste) continue;
    const v = valorSaida(l);
    if (ehEntrada(l)) { if (l.pago) entrou += v; else aEntrar += v; } else if (l.pago) saiu += v; else aSair += v;
  }
  [entrou, saiu] = semNegativo(entrou, saiu);
  [aEntrar, aSair] = semNegativo(aEntrar, aSair);
  return { entrou, saiu, aEntrar, aSair, sobra: entrou - saiu, previsto: entrou + aEntrar - saiu - aSair };
}
function saldoPrevisto(ym) {
  let s = saldoCaixa(fimComp(ym));
  const ini = addYm(compHoje(), -2);
  if (ym < ini) return s;
  for (const l of lancamentosEntre(ini, ym)) if (!l.pago) s += sinal(l) * (+l.valor || 0);
  return s;
}
function faturasDe(lista) {
  const m = new Map();
  for (const l of lista) {
    if (!l.cartao || !contaDe(l.conta)?.cartao) continue;
    const k = l.conta + '|' + l.dc;
    const f = m.get(k) || { k, conta: l.conta, dc: l.dc, itens: [], total: 0, pago: true };
    f.itens.push(l);
    f.total += (ehRec(l) ? -1 : 1) * (+l.valor || 0);
    if (!l.pago) f.pago = false;
    m.set(k, f);
  }
  return [...m.values()];
}
function temCaixa() { return S.d.lancamentos.length > 0 || S.d.recorrencias.length > 0; }

/* ------------------------------------------------------------------ caixa: exemplo */
function contasExemplo(bancos) {
  const c = (id, pessoa, cartao, fechamento, vencimento) => ({ id, pessoa, cartao, fechamento, vencimento });
  const por = {
    'b-lua': [c('k-lua-ana', 'Ana', true, 3, 10), c('k-lua-beto', 'Beto', true, 28, 5)],
    'b-sol': [c('k-sol-ana', 'Ana', true, 25, 2)],
    'b-coral': [c('k-coral-ana', 'Ana', false, 1, 10)],
    'b-norte': [c('k-norte-ana', 'Ana', false, 1, 10)],
    'b-azul': [c('k-azul-mae', 'Mãe', false, 1, 10)],
    'b-verde': [c('k-verde-beto', 'Beto', false, 1, 10)],
  };
  for (const b of bancos) b.contas = por[b.id] || [c(b.id + '-c1', '', false, 1, 10)];
}

function caixaExemplo() {
  let semente = 11;
  const rnd = () => (semente = (semente * 16807) % 2147483647) / 2147483647;
  const entre = (a, b) => Math.round((a + rnd() * (b - a)) * 100) / 100;
  const hj = iso(hoje()), ymAtual = ymHoje();
  const inicio = addYm(ymAtual, -6);
  const lanc = [], rec = [];
  const L = o => lanc.push(Object.assign({ id: uid(), obs: '', conta: '', cartao: false, recorrencia: null, competencia: null, parcela: null, grupo: null }, o));
  const R = o => { rec.push(Object.assign({ obs: '', fim: null, inicio, cartao: false }, o)); return o.id; };

  L({ tipo: 'receita', descricao: 'Ajuste de saldo', valor: 6200, data: inicio + '-01', pago: true, ajuste: true, categoria: '' });
  const fixos = [
    R({ id: 'r-sal', tipo: 'receita', descricao: 'Salário', valor: 11800, dia: 5, categoria: 'c-salario', conta: 'k-coral-ana',
      descontos: [{ id: 'd-inss', descricao: 'INSS', modo: 'pct', valor: 7, base: '', categoria: 'c-impostos' },
        { id: 'd-taxa', descricao: 'Taxa administrativa', modo: 'pct', valor: 4.5, base: '', categoria: 'c-impostos' }] }),
    R({ id: 'r-plano', tipo: 'despesa', descricao: 'Plano de saúde', valor: 698.46, dia: 5, categoria: 'c-saude', conta: 'k-coral-ana', vinculo: 'r-sal' }),
    R({ id: 'r-alug', tipo: 'despesa', descricao: 'Aluguel', valor: 2300, dia: 10, categoria: 'c-moradia', conta: 'k-coral-ana' }),
    R({ id: 'r-cond', tipo: 'despesa', descricao: 'Condomínio', valor: 680, dia: 10, categoria: 'c-moradia', conta: 'k-coral-ana' }),
    R({ id: 'r-luz', tipo: 'despesa', descricao: 'Conta de luz', valor: 260, dia: 21, categoria: 'c-contas', conta: 'k-coral-ana' }),
    R({ id: 'r-net', tipo: 'despesa', descricao: 'Internet', valor: 119.9, dia: 18, categoria: 'c-contas', conta: 'k-coral-ana' }),
    R({ id: 'r-ingles', tipo: 'despesa', descricao: 'Inglês', valor: 420, dia: 8, categoria: 'c-educacao', conta: 'k-lua-beto', cartao: true }),
    R({ id: 'r-acad', tipo: 'despesa', descricao: 'Academia', valor: 129, dia: 3, categoria: 'c-saude', conta: 'k-lua-ana', cartao: true }),
    R({ id: 'r-stream', tipo: 'despesa', descricao: 'Streaming', valor: 55.9, dia: 15, categoria: 'c-assinaturas', conta: 'k-lua-ana', cartao: true }),
    R({ id: 'r-musica', tipo: 'despesa', descricao: 'Spotify', valor: 23.9, dia: 22, categoria: 'c-assinaturas', conta: 'k-lua-beto', cartao: true }),
    R({ id: 'r-nabu', tipo: 'despesa', descricao: 'Home Assistant Cloud', valor: 34.9, dia: 9, categoria: 'c-assinaturas', conta: 'k-lua-ana', cartao: true }),
    R({ id: 'r-aporte', tipo: 'despesa', descricao: 'Aporte nos investimentos', valor: 800, dia: 6, categoria: 'c-investimentos', conta: 'k-coral-ana', aporte: true }),
    R({ id: 'r-cel', tipo: 'despesa', descricao: 'Celular', valor: 59.99, dia: 14, categoria: 'c-contas', conta: 'k-sol-ana', cartao: true }),
  ];
  // meses passados (e o atual até hoje): ocorrências confirmadas, com variação nos valores que mudam
  for (let ym = inicio; ym <= ymAtual; ym = addYm(ym, 1)) {
    for (const id of fixos) {
      const r = rec.find(x => x.id === id);
      const data = dataNoMes(ym, r.dia);
      if (data > hj) continue;
      let valor = r.valor;
      let extra = r.vinculo ? { vinculo: r.vinculo } : {};
      if (id === 'r-sal') {
        valor = [11800, 12280, 11800, 11530, 12630, 11800, 11800][(+ym.slice(5)) % 7];
        extra = { descontos: clone(r.descontos) };
      }
      if (id === 'r-luz') valor = entre(205, 335);
      const o = Object.assign({ tipo: r.tipo, descricao: r.descricao, valor, categoria: r.categoria, conta: r.conta, cartao: r.cartao, data, recorrencia: r.id, competencia: ym }, extra);
      o.pago = !r.cartao || o.data < addYm(ymAtual, 0) + '-01';
      L(o);
    }
    const dia = d => dataNoMes(ym, d);
    const gastos = [
      [2, 'Mercado', 'c-mercado', 180, 520, 'k-coral-ana', false], [9, 'Mercado', 'c-mercado', 150, 480, 'k-lua-ana', true],
      [16, 'Mercado', 'c-mercado', 160, 430, 'k-coral-ana', false], [26, 'Hortifruti', 'c-mercado', 60, 140, 'k-lua-beto', true],
      [6, 'iFood', 'c-restaurantes', 45, 120, 'k-lua-ana', true], [13, 'Restaurante', 'c-restaurantes', 90, 220, 'k-lua-beto', true],
      [24, 'Padaria', 'c-restaurantes', 25, 60, 'k-coral-ana', false], [7, 'Combustível', 'c-transporte', 180, 260, 'k-sol-ana', true],
      [20, 'Combustível', 'c-transporte', 170, 250, 'k-sol-ana', true], [11, 'Uber', 'c-transporte', 18, 46, 'k-lua-ana', true],
      [17, 'Cinema', 'c-lazer', 60, 140, 'k-lua-beto', true], [23, 'Pet shop', 'c-pets', 120, 220, 'k-lua-beto', true],
      [19, 'Farmácia', 'c-saude', 35, 160, 'k-lua-ana', true],
    ];
    for (const [d, desc, cat, a, b, conta, cartao] of gastos) {
      const data = dia(d);
      if (data > hj) continue;
      const o = { tipo: 'despesa', descricao: desc, valor: entre(a, b), categoria: cat, conta, cartao, data };
      L(o);
    }
  }
  // freelances e reembolsos pontuais
  [[-5, 20, 1800], [-3, 22, 2400], [-1, 19, 1200]].forEach(([k, d, v]) => L({ tipo: 'receita', descricao: 'Freelance', valor: v, categoria: 'c-freelance', conta: 'k-sol-ana', data: dataNoMes(addYm(ymAtual, k), d), pago: true }));
  L({ tipo: 'receita', descricao: 'Reembolso médico', valor: 340, categoria: 'c-reembolso', conta: 'k-coral-ana', data: dataNoMes(addYm(ymAtual, -2), 9), pago: true });
  // geladeira em 10x no cartão do Beto: as parcelas futuras aparecem nas próximas faturas
  const g = 'g-geladeira';
  for (let k = 0; k < 10; k++) {
    L({ tipo: 'despesa', descricao: 'Geladeira', valor: 389.9, categoria: 'c-compras', conta: 'k-lua-beto', cartao: true, data: dataNoMes(addYm(ymAtual, -4 + k), 14), parcela: `${k + 1}/10`, grupo: g, pago: false });
  }
  // seguro do carro: fixo anual
  R({ id: 'r-seguro', tipo: 'despesa', descricao: 'Seguro do carro', valor: 2380, dia: 12, categoria: 'c-transporte', conta: 'k-coral-ana', inicio: addYm(ymAtual, 3), freq: 'anual' });
  // IPTU atrasado (para mostrar o aviso)
  const atras = iso(new Date(hoje().getTime() - 3 * 86400000));
  L({ tipo: 'despesa', descricao: 'IPTU', valor: 212.4, categoria: 'c-impostos', conta: 'k-coral-ana', data: atras, pago: false, parcela: '8/10' });
  return { lancamentos: lanc, recorrencias: rec };
}

function marcarFaturasPagas(d) {
  // depois de montar o exemplo: compras no cartão cuja fatura venceu até hoje ficam pagas
  const antes = S.d;
  S.d = d;
  MEMO = { d: null };
  const hj = iso(hoje());
  for (const l of d.lancamentos) if (l.cartao && !l.ajuste) l.pago = dataCaixa(l) < hj;
  for (const l of d.lancamentos) if (!l.cartao && !l.ajuste && l.descricao !== 'IPTU' && !l.grupo) l.pago = l.data <= hj;
  S.d = antes;
  MEMO = { d: null };
}

/* ------------------------------------------------------------------ Caixa (telas) */
function mesCaixa() { return S.ui.cxMes || compHoje(); }
function navMes(ym) {
  // 1.150.0: com O mês fecha, embaixo do nome, de que dia a que dia ele vai
  const sub = [compOn() ? faixaComp(ym) : '', ym === compHoje() ? '' : 'voltar para hoje'].filter(Boolean).join(' · ');
  return `<div class="mes-nav"><button class="icbtn" data-a="cx-mes" data-v="-1" aria-label="Mês anterior">${ic('chevL')}</button>
    <button class="mes-nome" data-a="cx-mes" data-v="0">${ic('calendar', 'ic-s')}${maiuscula(nomeMes(ym))}${sub ? `<small>${sub}</small>` : ''}</button>
    <button class="icbtn" data-a="cx-mes" data-v="1" aria-label="Próximo mês">${ic('chev')}</button></div>`;
}

const CX_ABAS = [['lista', 'Lançamentos', 'list-checks'], ['fluxo', 'Fluxo', 'fluxo'], ['categorias', 'Categorias', 'tag']];
function telaCaixa() {
  const u = S.ui;
  let html = cabecalho('Caixa', `<button class="icbtn" data-a="olho" aria-label="${S.oculto ? 'Mostrar' : 'Esconder'} valores">${ic(S.oculto ? 'eyeOff' : 'eye')}</button>`);
  html += abasHtml(CX_ABAS, CX_ABAS.some(([k]) => k === u.cxModo) ? u.cxModo : 'lista', 'cx-modo', 'Partes do Caixa', 'cx-abas');
  if (!temCaixa()) {
    return html + `<div class="vazio"><b>Comece pelo que entra e sai todo mês.</b><br><br>
      <div class="btns"><button class="btn nova" data-a="lanc-novo" data-v="despesa">${ic('minus')}Despesa</button>
      <button class="btn out" data-a="lanc-novo" data-v="receita">${ic('plus')}Recebimento</button>
      <button class="btn out" data-a="ia" data-v="caixa">${ic('ia')}Ler com IA</button></div></div>`;
  }
  if (u.cxModo === 'fluxo') return html + caixaFluxo();
  if (u.cxModo === 'categorias') return html + caixaCategorias();
  return html + caixaLista();
}

function resumoCaixaHTML(ym) {
  const r = resumoMes(ym), [nome, valor] = sobrou(r.sobra);
  return `<div class="cx-resumo">
    <div><span>Entrou</span><b class="ent">${brl(r.entrou, 0)}</b>${r.aEntrar ? `<small>+ ${brl(r.aEntrar, 0)} a receber</small>` : ''}</div>
    <div><span>Saiu</span><b class="sai">${brl(r.saiu, 0)}</b>${r.aSair ? `<small>+ ${brl(r.aSair, 0)} a pagar</small>` : ''}</div>
    <div><span>${nome}</span><b>${valor}</b><small>previsto ${brl(r.previsto, 0)}</small></div>${linhaMesmoDia(ym)}</div>`;
}
// 1.199.0: no mês de hoje, os gastos contra os do mês passado até o mesmo dia (o ateMesmoDia), no pé do Entrou, Saiu e Sobrou. Com O
// mês fecha noutro dia, só enquanto o mês do Caixa é o do calendário: a conta é a dos dias 1 até hoje
function linhaMesmoDia(ym) {
  const c = ym === compHoje() && ym === ymHoje() ? ateMesmoDia() : null;
  if (!c) return '';
  const como = c.dif ? `<b class="${c.dif > 0 ? 'sai' : 'ent'}">${brl(Math.abs(c.dif), 0)} a ${c.dif > 0 ? 'mais' : 'menos'}</b> que` : 'o mesmo que';
  return `<p class="cx-mesmo">Até o dia ${c.dia}: ${como} em ${mesLongo(c.antes)}</p>`;
}

function caixaLista() {
  const u = S.ui, ym = mesCaixa(), atual = ym === compHoje(), hj = iso(hoje());
  // 1.147.0 / 1.153.0: o Procurar e o cartão do Filtros e Agrupar por no alto, na largura toda; logo abaixo, o mês, o
  // Entrou/Saiu/Sobrou e o saldo (no computador, em uma linha só quando há espaço) e embaixo a lista na largura toda
  let lado = '<div class="cx-duas"><div class="cx-lado">' + navMes(ym) + resumoCaixaHTML(ym);
  const saldoTxt = atual ? 'Saldo em caixa hoje' : ym < compHoje() ? 'Saldo no fim do mês' : 'Saldo previsto no fim do mês';
  const saldoV = atual ? saldoCaixa() : ym < compHoje() ? saldoCaixa(fimComp(ym)) : saldoPrevisto(ym);
  lado += `<div class="cx-saldo"><div><span>${saldoTxt}</span><b>${brl(saldoV)}</b>${atual ? `<small>${compOn() ? 'Em ' + diaMes(fimComp(ym)) : 'No fim do mês'}: ${brl(saldoPrevisto(ym), 0)}</small>` : ''}</div>
    ${atual ? `<button class="btn peq" data-a="cx-ajuste">${ic('sliders', 'ic-s')}Ajustar saldo</button>` : ''}</div></div><div class="cx-lista" data-resultados>`;
  const CX_F = [['tudo', 'Tudo'], ['entradas', 'Entradas'], ['saidas', 'Saídas'], ['pendentes', 'A pagar e receber']];
  // 1.129.0 (o PADROES.md, «O alto das listas»): o Filtros e o Agrupar por num cartão só (.card.alto-lista)
  const filHtml = filtrosHtml('caixa', (CX_F.find(([k]) => k === u.cxFiltro) || CX_F[0])[1], `<div class="chips c4">${CX_F.map(([k, n]) =>
    `<button class="chip${u.cxFiltro === k ? ' on' : ''}" data-a="cx-filtro" data-v="${k}">${ic({ tudo: 'layers', entradas: 'plus', saidas: 'minus', pendentes: 'clock' }[k], 'ic-s')}${n}</button>`).join('')}</div>`);
  let lista = lancamentosEntre(ym, ym);
  const q = dobraTxt(u.cxBusca);
  if (u.cxFiltro === 'entradas') lista = lista.filter(ehEntrada);
  if (u.cxFiltro === 'saidas') lista = lista.filter(l => !ehEntrada(l));
  if (u.cxFiltro === 'pendentes') {
    lista = lista.filter(l => !l.pago);
    // no mês de hoje, o que ficou para trás sem pagar (os 2 meses que o aviso de atrasadas conta) aparece primeiro
    if (atual) lista = [...lancamentosEntre(addYm(ym, -2), addYm(ym, -1)).filter(l => !l.pago && !l.ajuste && !l.vinculo && !l.desconto && l.dc < hj), ...lista];
  }
  // 1.146.0 (o dono: "Campo buscar"): o que se escreve no Procurar, na descrição, na categoria, na conta, no valor ou na obs
  if (q) lista = lista.filter(l => achaLanc(l, q));
  const faturas = faturasDe(lista);
  const naFatura = new Set(faturas.flatMap(f => f.itens.map(l => l.id)));
  // impostos na fonte e despesas ligadas (plano de saúde) ficam dentro do recebimento; no filtro Saídas aparecem soltos
  const aninha = u.cxFiltro !== 'saidas';
  const ligadosDe = new Map();
  if (aninha) {
    const recs = new Map(lista.filter(l => ehRec(l) && l.recorrencia).map(l => [l.recorrencia + '|' + compDe(l), l.id]));
    for (const x of lista) if (!ehRec(x) && x.vinculo) { const pid = recs.get(x.vinculo + '|' + compDe(x)); if (pid) { if (!ligadosDe.has(pid)) ligadosDe.set(pid, []); ligadosDe.get(pid).push(x); } }
  }
  const dentro = new Set([...ligadosDe.values()].flat().map(x => x.id));
  const pais = new Set(lista.filter(l => temDescontos(l)).map(l => l.id));
  const soltos = lista.filter(l => !naFatura.has(l.id) && !dentro.has(l.id) && !(aninha && l.desconto && pais.has(l.pai)));
  const como = cxAgrupar(), porCat = como === 'categoria', op = { data: como !== 'data', semCat: porCat };
  const sel = selLanc(lista, [...soltos, ...faturas.filter(f => porCat || S.ui.faturaAberta === f.k).flatMap(f => f.itens)]);
  const entradas = [
    ...soltos.map(l => {
      const lig = ligadosDe.get(l.id) || [], ds = aninha && (pais.has(l.id) || lig.length);
      const menos = ds ? totalDescontos(l) + lig.reduce((s2, x) => s2 + (+x.valor || 0), 0) : 0;
      return { dc: l.dc, html: linhaLanc(l, false, op) + (ds ? blocoDescontos(l, lig) : ''), net: sinal(l) * (+l.valor || 0) - menos, ord: ehRec(l) ? 0 : 1, l };
    }),
    // por Categoria, cada compra do cartão vai para a categoria dela; nos outros, a fatura é uma linha só
    ...(porCat ? faturas.flatMap(f => f.itens.map(l => ({ dc: l.data || l.dc, html: linhaLanc(l, 'cartao', op), net: sinal(l) * (+l.valor || 0), ord: 1, l })))
      : faturas.map(f => ({ dc: f.dc, html: linhaFatura(f), net: -f.total, ord: 2, f }))),
  ].sort((a, b) => a.dc < b.dc ? -1 : a.dc > b.dc ? 1 : a.ord - b.ord);
  // o Procurar no alto da lista, com o Abrir tudo e o Fechar tudo ao lado (o PADROES.md, «Abrir tudo e Fechar tudo»);
  // 1.163.0 (o dono: "Abrir e fechar tudo deve sempre aparecer, mesmo quando marcado nenhum"): também no Nenhum
  const dobrar = '<button type="button" class="dobrar-tudo" data-cabecas=".cx-grupo > .cx-grupo-h" data-escopo="#app" data-min="1" hidden></button>';
  const busca = `<div class="busca-linha cx-busca-linha"><div class="busca cx-busca">${ic('search', 'ic-s')}<input id="cx-q" type="search" data-ui="cx-busca" value="${esc(u.cxBusca || '')}" placeholder="Procurar" autocomplete="off" enterkeyhint="search" aria-label="Procurar nos lançamentos"><kbd aria-hidden="true">/</kbd>
    ${u.cxBusca ? `<button class="icbtn mini" data-a="cx-busca-limpar" aria-label="Limpar a busca">${ic('x', 'ic-s')}</button>` : ''}</div>${dobrar}</div>`;
  if (!entradas.length) {
    const mes = nomeMes(ym).split(' ')[0];
    return `${busca}<div class="card alto-lista">${filHtml}</div>${lado}<div class="vazio">${q ? nadaAchado('data-a="cx-busca-limpar"', ` em ${mes}`) : `Nada ${u.cxFiltro === 'tudo' ? 'lançado' : 'com esse filtro'} em ${mes}.<br><br>
      <button class="btn nova" data-a="lanc-novo" data-v="despesa">${ic('plus')}Lançar</button>`}</div></div></div>`;
  }
  let html = `${busca}<div class="card alto-lista">${filHtml}${cxAgruparHtml()}</div>${lado}` + sel.cab;
  return html + gruposCaixa(entradas, como, hj) + sel.pe + '</div></div>';
}

/* --------- Agrupar por (1.92.0; o dono: "do mesmo jeito que criamos esse agrupar por… a gente precisa adicionar ele em
   outros locais"; o modelo é o dos Consumíveis do InventarIA, o mesmo do ResolvIA, do OdisseIA e da CronologIA): o título
   pequeno que fecha o bloco (fechado, o escolhido ao lado), as escolhas numa barra só, do mesmo tamanho; cada grupo com o
   ícone, o nome, quantos e a soma, que fecha pelo título. O aparelho lembra (gerencia.agrupar, gerencia.agrupar-fechado e
   gerencia.cx-grupos). */
// 1.156.0 (o dono, com o print do Agrupar por do Caixa: "ter a opção nenhum no Caixa"): o Nenhum por último (o PADROES.md), a lista
// sem os dias em cima, cada linha com a data. 1.163.0 (o dono: "Abrir e fechar tudo deve sempre aparecer, mesmo quando
// marcado nenhum"): a lista toda num grupo só, Lançamentos, que fecha como os outros (com o Abrir tudo ao lado do Procurar)
const CX_AGRUPAR = [['data', 'Data', 'calendar'], ['categoria', 'Categoria', 'tag'], ['conta', 'Conta', 'bank'], ['situacao', 'Situação', 'clock'], ['nenhum', 'Nenhum', 'x']];
const cxAgrupar = () => { const v = store.get('agrupar', {}).caixa; return CX_AGRUPAR.some(o => o[0] === v) ? v : 'data'; };
// 1.192.0 (quem abre a tela quer ver a lista: no celular, a primeira tela inteira era só dos filtros): na primeira vez, sem a
// barra lateral, o Filtros e o Agrupar por do alto de uma lista começam fechados, com o escolhido ao lado do nome; no
// computador, abertos. Depois do primeiro toque, vale o que o aparelho guardou. O Horizonte, o Agrupar por da Divisão e o do
// Uso da IA ficam dentro do cartão deles, sem lista atrás: abertos
const comLado = () => matchMedia('(min-width: 1000px)').matches;
const NO_CARTAO = ['horizonte', 'divisao', 'uso'];
const altoFechado = (onde, chave) => { const v = store.get(onde, {})[chave]; return v == null ? !comLado() && !NO_CARTAO.includes(chave) : v === true; };
const alternarAlto = (onde, chave) => { const f = store.get(onde, {}); f[chave] = !altoFechado(onde, chave); store.set(onde, f); };
function agruparHtml(chave, opcoes, atual, attrs) {
  if (opcoes.length < 2) return '';  // o PADROES.md: só com duas escolhas ou mais (com uma só, os grupos dela ficam)
  const shut = altoFechado('agrupar-fechado', chave);
  const nome = (opcoes.find(o => o[0] === atual) || opcoes[0])[1];
  return `<div class="agrupar${shut ? ' fechado' : ''}"><button class="agrupar-l" id="agrupar-${chave}" tabindex="-1" data-a="agrupar-dobra" data-v="${chave}" aria-expanded="${!shut}">${ic('layers', 'ic-s')}<span>Agrupar por</span>${shut ? `<span class="agrupar-val">· ${esc(nome)}</span>` : ''}</button>
    ${shut ? '' : `<div class="seg agrupar-seg" role="radiogroup" aria-labelledby="agrupar-${chave}" style="--n:${opcoes.length}">${opcoes.map(([k, n, i]) =>
      `<button class="${k === atual ? 'on' : ''}" role="radio" aria-checked="${k === atual}" ${attrs(k)}>${ic(i, 'ic-s')}<span>${n}</span></button>`).join('')}</div>`}</div>`;
}
// 1.109.2 (PADROES.md, «O alto das listas»: embaixo da busca, o Filtros e o Agrupar por, cada um uma linha que fecha): o
// bloco dos filtros, com o escolhido ao lado do nome quando fechado (o aparelho lembra)
// (1.148.0: o mesmo bloco, com outro nome e ícone, para o Horizonte da Evolução)
function filtrosHtml(chave, val, corpo, titulo = 'Filtros', icone = 'sliders-horizontal') {
  const shut = altoFechado('filtros-fechado', chave);
  return `<div class="agrupar filtros${shut ? ' fechado' : ''}"><button class="agrupar-l" id="filtros-${chave}" tabindex="-1" data-a="filtros-dobra" data-v="${chave}" aria-expanded="${!shut}">${ic(icone, 'ic-s')}<span>${titulo}</span>${shut ? `<span class="agrupar-val">· ${esc(val)}</span>` : ''}</button>
    ${shut ? '' : `<div class="filtros-corpo">${corpo}</div>`}</div>`;
}
const cxAgruparHtml = () => S.lsel ? '' : agruparHtml('caixa', CX_AGRUPAR, cxAgrupar(), k => `data-a="cx-agrupar" data-v="${k}"`);
// 1.174.0 (o dono, com o print do grupo Atrasados: "colocar em duas colunas"): as linhas de cada grupo numa .cx-itens, cada
// uma (com os descontos ou as compras da fatura aberta) numa .cx-it; no computador, em duas colunas; no celular, como antes
function gruposCaixa(entradas, como, hj) {
  const fechados = new Set(store.get('cx-grupos', []));
  const chave = {
    categoria: e => e.l.ajuste ? '_ajuste' : catDe(e.l.categoria) ? e.l.categoria : '',
    conta: e => ((e.f ? e.f.conta : e.l.conta) && contaDe(e.f ? e.f.conta : e.l.conta) ? (e.f ? e.f.conta : e.l.conta) : ''),
    situacao: e => (e.f ? e.f.pago : e.l.pago) ? 'pago' : e.dc < hj ? 'atras' : 'pend',
    data: e => e.dc,
    nenhum: () => 'todos',
  }[como];
  const info = k => {
    // 1.156.0 (o dono, com o print do Agrupar por em Data: "quando é por data não aparece o abrir tudo/fechar tudo"): cada
    // dia é um grupo que fecha, como os outros, na ordem dos dias
    if (como === 'data') { const d = pData(k); return [`${k === hj ? 'Hoje' : DIAS_SEMANA[d.getDay()]}, ${d.getDate()} de ${MESES[d.getMonth()]}`, 'calendar', k === hj ? 'var(--accent)' : '#B5B9C2']; }
    if (como === 'categoria') return k === '_ajuste' ? ['Ajuste de saldo', 'sliders', '#B5B9C2'] : k ? [catDe(k).nome, 'tag', corCat({ categoria: k })] : ['Sem categoria', 'tag', '#B5B9C2'];
    if (como === 'conta') { const c = contaDe(k); return c ? [nomeConta(c), c.cartao ? 'card' : 'bank', corOk(bancoDe(c.banco)?.cor) || '#B5B9C2'] : ['Sem conta', 'wallet', '#B5B9C2']; }
    if (como === 'nenhum') return ['Lançamentos', 'list-checks', 'var(--accent)'];
    return { atras: ['Atrasados', 'alert', 'var(--danger)'], pend: ['A pagar e receber', 'clock', 'var(--terc)'], pago: ['Pagos e recebidos', 'check', 'var(--good)'] }[k];
  };
  const m = new Map();
  for (const e of entradas) { const k = chave(e); if (!m.has(k)) m.set(k, []); m.get(k).push(e); }
  const soma = es => es.reduce((s2, e) => s2 + e.net, 0);
  const ordem = como === 'data' ? [...m.keys()] : como === 'situacao' ? ['atras', 'pend', 'pago'].filter(k => m.has(k))
    : [...m.keys()].sort((a, b) => (a === '') - (b === '') || (como === 'categoria' ? Math.abs(soma(m.get(b))) - Math.abs(soma(m.get(a))) : info(a)[0].localeCompare(info(b)[0], 'pt-BR')));
  return ordem.map(k => {
    const es = m.get(k), [nome, icone, cor] = info(k), net = soma(es), id = como + ':' + (k || '-'), off = fechados.has(id);
    return `<section class="cx-grupo${como === 'data' ? ' dia' : ''}${off ? ' fechado' : ''}"><button class="cx-grupo-h" tabindex="-1" data-a="cx-grupo" data-v="${esc(id)}" aria-expanded="${!off}">
      <span class="ini" style="--c:${cor}">${ic(icone)}</span><span class="cx-grupo-t"><b>${esc(nome)}</b><span>${plural(es.length, 'lançamento', 'lançamentos')}</span></span>
      <span class="cx-grupo-v ${net >= 0 ? 'ent' : 'sai'}">${net >= 0 ? '+' : '−'} ${brl(Math.abs(net), 0)}</span></button>${off ? '' : `<div class="cx-itens">${es.map(e => `<div class="cx-it">${e.html}</div>`).join('')}</div>`}</section>`;
  }).join('');
}

/* --------- Selecionar (1.86.0, como no InventarIA, no ResolvIA e no MemorIA): marcar vários lançamentos e mudar de uma
   vez a categoria e a situação, ou apagar, com o Desfazer. Uma seleção é de um tipo só (despesas ou recebimentos); os
   descontos, as despesas que dão baixa com um recebimento, os ajustes e os aportes ficam de fora (têm regras próprias).
   Um fixo do mês ainda não lançado é lançado com a mudança; apagar um fixo tira só o deste mês, e uma parcela, só ela.
   Vale só para o que está na lista (mudou o mês ou o filtro, sai o que sumiu); o Voltar do celular sai. */
// 1.147.0: o lançamento casa com o Procurar (sem acento nem maiúscula): a descrição, a categoria, a conta, a obs ou o valor
function achaLanc(l, q) {
  const cat = l.ajuste ? 'Ajuste de saldo' : (catDe(l.categoria)?.nome || 'Sem categoria');
  const c = contaDe(l.conta), v = +l.valor || 0;
  const txt = [l.descricao, cat, c ? nomeConta(c) : '', l.obs, brl(v), brl(v, 0), String(v).replace('.', ',')].join(' ');
  return temTudo(dobraTxt(txt), q);
}
const podeSel = l => !String(l.id).startsWith('d:') && !l.desconto && !(l.vinculo && !ehRec(l)) && !l.ajuste && !ehAporte(l);
let LSEL_TIPO = '';
const SEM_MARCA = '<span class="lmarca-vaga" aria-hidden="true"></span>';  // 1.192.0: a coluna da marca, na linha que não se marca
function selLanc(lista, visiveis) {
  const LS = S.lsel;
  if (!LS) {
    LSEL_TIPO = '';
    const n = lista.filter(l => !l.desconto).length;
    // 1.146.0: o Abrir tudo e o Fechar tudo dos grupos foram para o lado do Procurar (o PADROES.md: com um campo de busca, ao lado dele)
    const selBt = lista.some(podeSel) ? `<button class="btn peq" data-a="lsel-comecar">${ic('list-checks', 'ic-s')}Selecionar</button>` : '';
    return { cab: selBt ? `<div class="lsum"><span>${plural(n, 'lançamento', 'lançamentos')}</span>${selBt}</div>` : '', pe: '' };
  }
  const daLista = new Map(lista.filter(podeSel).map(l => [l.id, l]));
  for (const id of [...LS]) if (!daLista.has(id)) LS.delete(id);
  const marcados = [...LS].map(id => daLista.get(id));
  const vis = visiveis.filter(podeSel);
  // nada marcado: qualquer um pode ser o primeiro (e o Todos marca os do tipo do primeiro da lista)
  LSEL_TIPO = marcados.length ? marcados[0].tipo : '';
  const podem = vis.filter(l => l.tipo === (LSEL_TIPO || (vis[0] || {}).tipo));
  S.lselPodem = podem.map(l => l.id);
  const n = LS.size, todos = n > 0 && podem.every(l => LS.has(l.id)), soma = marcados.reduce((s, l) => s + (+l.valor || 0), 0);
  const nome = plural(n, 'lançamento', 'lançamentos');
  return {
    cab: `<div class="lsum sel"><button class="icbtn" data-a="lsel-fim" aria-label="Cancelar seleção">${ic('x')}</button><span class="sel-n">${n ? plural(n, 'selecionado', 'selecionados') : 'Selecionar'}</span>${n ? `<b>${brl(soma)}</b>` : ''}
      <button class="btn peq" data-a="lsel-todos"${podem.length ? '' : ' disabled'}>${ic('list-checks', 'ic-s')}${todos ? 'Nenhum' : 'Todos'}</button></div>`,
    pe: `<div class="selbar"><button class="btn perigo" data-a="lsel-apagar"${n ? '' : ' disabled'}>${ic('trash', 'ic-s')}Apagar</button><button class="btn pri" data-a="lsel-alterar"${n ? '' : ' disabled'}>${ic('edit', 'ic-s')}${n ? 'Alterar ' + nome : 'Alterar'}</button></div>`,
  };
}
const lselMarcados = () => {
  if (!S.lsel) return [];
  return [...S.lsel].map(id => acharLanc(id)).filter(Boolean);
};
function lselComecar(id) {
  S.lsel = new Set(id ? [id] : []);
  try { history.pushState({ lsel: 1 }, ''); } catch (e) { /* sem histórico */ }
  render();
}
function lselFim() {
  if (history.state && history.state.lsel) { try { history.back(); return; } catch (e) { /* ok */ } }
  S.lsel = null;
  render();
}
let LT = null;
const LT_MANTER = '__manter__';
function lselAlterar() {
  const ls = lselMarcados();
  if (!ls.length) return;
  LT = { ids: ls.map(l => l.id), tipo: ls[0].tipo, cat: LT_MANTER, sit: LT_MANTER, cartao: ls.some(l => l.cartao) };
  abrirFolha(() => {
    const rec = LT.tipo === 'receita', n = plural(LT.ids.length, 'lançamento', 'lançamentos');
    const chip = (k, val, rot, extra = '') => `<button class="chip${LT[k] === val ? ' on' : ''}" data-a="lt-set" data-k="${k}" data-v="${esc(val)}"${extra}>${rot}</button>`;
    const cats = S.d.categorias.filter(c => c.tipo === LT.tipo && c.id !== 'c-investimentos');
    let c = `<div class="campo"><div class="lbl">Categoria</div><div class="chips" style="margin:0">${chip('cat', LT_MANTER, `${ic('check', 'ic-s')}Manter`)}${cats.map(k =>
      chip('cat', k.id, `<span class="bol"></span>${esc(k.nome)}`, ` style="--c:${corOk(k.cor) || '#B5B9C2'}"`)).join('')}</div></div>`;
    // no cartão, quem paga é a fatura
    if (!LT.cartao) c += `<div class="campo"><div class="lbl">Situação</div><div class="chips c3" style="margin:0">${chip('sit', LT_MANTER, `${ic('check', 'ic-s')}Manter`)}${chip('sit', 'pago', `${ic('wallet', 'ic-s')}${rec ? 'Recebido' : 'Pago'}`)}${chip('sit', 'aberto', `${ic('clock', 'ic-s')}${rec ? 'A receber' : 'A pagar'}`)}</div></div>`;
    return { titulo: `Alterar ${n}`, icone: 'edit', corpo: c,
      pe: `<button class="btn pri" data-a="lt-ok">${ic('check')}Salvar</button>` };
  });
}
function lselSalvar() {
  const f = LT;
  if (!f) return;
  if (f.cat === LT_MANTER && f.sit === LT_MANTER) { fecharFolha(); return; }
  const ls = f.ids.map(id => acharLanc(id)).filter(Boolean);
  persistir(d => mutLote(d, ls, { categoria: f.cat === LT_MANTER ? null : f.cat, pago: f.sit === LT_MANTER || f.cartao ? null : f.sit === 'pago' }),
    `${plural(ls.length, 'lançamento alterado', 'lançamentos alterados')}`, true).then(ok => { if (!ok) return; fecharFolha(); S.lsel = null; render(); });
}
// a mudança de vários de uma vez: a categoria e a situação; um fixo do mês ainda não lançado é lançado com ela
function mutLote(d, ls, { categoria = null, pago = null }) {
  for (const l of ls) {
    const muda = {};
    if (categoria !== null && (l.categoria || '') !== categoria) muda.categoria = categoria;
    if (pago !== null && !l.cartao && !!l.pago !== pago) muda.pago = pago;
    if (!Object.keys(muda).length) continue;
    let x;
    if (l.virtual) d.lancamentos.push(x = materializar(l, muda));
    else { x = d.lancamentos.find(y => y.id === l.id); if (x) Object.assign(x, muda); }
    if (x && 'pago' in muda) baixaVinculados(d, x);
  }
}
function lselApagar() {
  const ls = lselMarcados();
  if (!ls.length) return;
  const fixos = ls.filter(l => l.recorrencia).length, parcelas = ls.filter(l => l.grupo).length, soma = ls.reduce((s, l) => s + (+l.valor || 0), 0);
  const nota = [fixos ? (fixos === 1 ? 'O fixo sai só deste mês' : 'Os fixos saem só deste mês') : '', parcelas ? (parcelas === 1 ? 'a parcela, só ela' : 'as parcelas, só elas') : ''].filter(Boolean).join('; ');
  confirmar({ titulo: `Apagar ${plural(ls.length, 'lançamento', 'lançamentos')}?`, botao: 'Apagar', perigo: true,
    texto: `<b>${plural(ls.length, 'lançamento', 'lançamentos')}</b>, ${brl(soma)}.${nota ? ' ' + nota.charAt(0).toUpperCase() + nota.slice(1) + '.' : ''} Uma cópia fica em Versões anteriores.`,
    acao: () => persistir(d => apagarLote(d, ls), `${plural(ls.length, 'lançamento apagado', 'lançamentos apagados')}`, true).then(ok => { if (ok) { S.lsel = null; render(); } }) });
}
function apagarLote(d, ls) {
  for (const l of ls) {
    if (l.recorrencia) {
      if (l.virtual) d.lancamentos.push(materializar(l, { pulado: true }));
      else { const x = d.lancamentos.find(y => y.id === l.id); if (x) x.pulado = true; }
    } else d.lancamentos = d.lancamentos.filter(x => x.id !== l.id);
  }
}
// segurar o dedo num lançamento (no celular, o contextmenu) começa o Selecionar com ele marcado, como nos outros apps
document.addEventListener('contextmenu', ev => {
  const row = ev.target.closest && ev.target.closest('.cx-lista .lanc[data-id]');
  if (!row || S.lsel) return;
  const l = acharLanc(row.dataset.id);
  if (!l || !podeSel(l)) return;
  ev.preventDefault();
  try { navigator.vibrate && navigator.vibrate(12); } catch (e) { /* sem vibração */ }
  lselComecar(l.id);
});

// dentroFatura: true (a linha dentro da fatura aberta) ou 'cartao' (1.92.0: a compra do cartão solta, no Agrupar por
// Categoria: com a conta e a data da compra, sem a baixa, que é a da fatura); op.data põe a data na frente (nos outros
// agrupamentos) e op.semCat tira a categoria (no Agrupar por Categoria, o grupo já diz)
function linhaLanc(l, dentroFatura, op = {}) {
  const cat = catDe(l.categoria);
  const nomeCat = l.ajuste ? 'Ajuste de saldo' : (cat?.nome || 'Sem categoria');
  const atras = !l.pago && (l.dc || l.data) < iso(hoje());
  const rec = ehRec(l);
  const conta = dentroFatura !== true && l.conta ? nomeConta(contaDe(l.conta)) + (l.cartao ? ' · cartão' : '') : '';
  // 1.177.0: nos achados do Procurar do Agora (op.ano), a data de outro ano com o ano
  const quando = op.data && !dentroFatura && l.dc ? (op.ano && l.dc.slice(0, 4) !== String(hoje().getFullYear()) ? fData(pData(l.dc)) : fDataC(pData(l.dc)))
    : dentroFatura === 'cartao' ? fDataC(pData(l.data)) : '';
  const extras = [l.parcela ? 'parcela\u00a0' + l.parcela : '', l.recorrencia ? 'fixo' : '', dentroFatura === true ? fDataC(pData(l.data)) : '',
    l.desconto ? 'descontado de ' + (l.paiDesc || 'recebimento') : '', l.vinculo && !ehRec(l) ? 'baixa com ' + nomeVinculo(l) : ''].filter(Boolean);
  const apo = ehAporte(l);
  const estado = op.tag ? `<span class="tag alerta">${op.tag}</span>` : l.pago || dentroFatura || l.desconto || l.vinculo ? '' : `<span class="tag ${atras ? 'alerta' : 'pend'}">${atras ? (rec || apo ? 'Atrasado' : 'Atrasada') : (ehEstorno(l) ? 'A descontar' : rec ? 'A receber' : apo ? 'A aplicar' : 'A pagar')}</span>`;
  // como no CronologIA: o que já foi pago fica verde, com o visto; o que falta tem o círculo do lado para dar baixa
  const baixa = !dentroFatura && !l.desconto && !l.vinculo && !l.ajuste;
  const verbo = rec ? 'Recebi' : apo ? 'Apliquei' : 'Paguei', feito = rec ? 'Recebido' : apo ? 'Aplicado' : 'Pago';
  const LS = S.lsel, pode = LS && podeSel(l) && (!LSEL_TIPO || l.tipo === LSEL_TIPO), on = pode && LS.has(l.id);
  // 1.124.0 (o dono: "o check de seleção de cada linha fique em um lugar só na esquerda"): a marca do Selecionar é o
  // primeiro da linha, antes da inicial; fora da seleção, o visto da baixa continua no fim
  const selMarca = !LS ? '' : pode ? `<span class="lmarca${on ? ' on' : ''}" aria-hidden="true">${ic('check')}</span>` : SEM_MARCA;
  const marca = LS ? ''
    : !baixa ? '' : l.pago ? `<span class="visto on" role="img" aria-label="${feito}" title="${feito}">${ic('check')}</span>`
    : `<button class="visto${atras ? ' atras' : ''}" data-a="lanc-pagar" data-id="${esc(l.id)}" aria-label="${verbo}: ${esc(l.descricao)}" title="${verbo}">${ic('check')}</button>`;
  const acao = !LS ? 'data-a="lanc"' : pode ? `data-a="lsel-marcar" aria-pressed="${on}"` : 'aria-disabled="true"';
  return `<div class="lanc${dentroFatura === true ? ' sub' : ''}${baixa && l.pago ? ' feito' : ''}${LS && !pode ? ' fora' : ''}${on ? ' marcado' : ''}" data-resultado ${acao} data-id="${esc(l.id)}" role="button" tabindex="0">${selMarca}
    <span class="ini${apo ? ' apo' : ''}" style="--c:${corCat(l)}">${apo ? ic('wallet') : esc((l.descricao || '?').slice(0, 1).toUpperCase())}</span>
    <span class="lanc-m"><span class="lanc-t"><b>${esc(l.descricao)}</b><span>${esc(junta([quando, op.semCat ? '' : nomeCat, conta, ...extras]))}</span></span>
    <span class="lanc-d"><b class="${rec ? 'ent' : 'sai'}">${rec ? '+' : '−'} ${brl(+l.valor || 0)}</b>${estado}</span></span>${marca}
  </div>`;
}

// 1.192.0: «Fatura Banco Lua» e embaixo, com a seta de tudo o que abre, «Ana · vence 02/12 · 3 compras» (a 390 px, o nome e a data
// ficavam atrás do «…» e o que sobrava era «toque para ver»); as compras com os estornos, «3 compras e 1 estorno»
function itensFatura(f) {
  const e = f.itens.filter(ehEstorno).length, n = f.itens.length - e;
  return [n ? plural(n, 'compra', 'compras') : '', e ? plural(e, 'estorno', 'estornos') : ''].filter(Boolean).join(' e ');
}
function linhaFatura(f) {
  const c = contaDe(f.conta);
  const aberta = S.ui.faturaAberta === f.k;
  const atras = !f.pago && f.dc < iso(hoje());
  const itens = f.itens.toSorted((a, b) => a.data < b.data ? -1 : 1);
  return `<div class="lanc fatura${aberta ? ' aberta' : ''}${f.pago ? ' feito' : ''}" data-resultado data-a="fatura-abrir" data-v="${esc(f.k)}" role="button" tabindex="0" aria-expanded="${aberta}">${S.lsel ? SEM_MARCA : ''}
    <span class="ini" style="--c:${corOk(bancoDe(c?.banco)?.cor) || '#B5B9C2'}">${ic('card', 'ic-s')}</span>
    <span class="lanc-m"><span class="lanc-t"><b>Fatura ${esc(c ? c.bancoNome : nomeConta(c))}</b><span class="fat-abre">${ic('chev', 'ic-s')}${esc(junta([c?.pessoa, 'vence\u00a0' + fDataC(pData(f.dc)), itensFatura(f).replace(/(\d) /g, '$1\u00a0')]))}</span></span>
    <span class="lanc-d"><b class="${f.total < 0 ? 'ent' : 'sai'}">${f.total < 0 ? '+' : '−'} ${brl(Math.abs(f.total))}</b>${f.pago ? '' : `<span class="tag ${atras ? 'alerta' : 'pend'}">${atras ? 'Atrasada' : 'Aberta'}</span>`}</span></span>
    ${S.lsel ? '' : f.pago ? `<span class="visto on" role="img" aria-label="Paga" title="Paga">${ic('check')}</span>` : `<button class="visto${atras ? ' atras' : ''}" data-a="fatura-pagar" data-v="${esc(f.k)}" aria-label="Paguei a fatura ${esc(nomeConta(c))}" title="Paguei">${ic('check')}</button>`}
  </div>${aberta ? `<div class="fatura-itens">${itens.map(l => linhaLanc(l, true)).join('')}</div>` : ''}`;
}

/* --------- fluxo de caixa */
// Período escolhido: "atrás" conta o mês atual (12 atrás = os últimos 12 meses, com este); "à frente" vem depois dele.
// Sem nenhum mês atrás, o mês atual é o primeiro dos "à frente" (12 à frente = este e os 11 seguintes), como antes.
const PER_MAX = 60;
function mesesFluxo() {
  const p = S.ui.cxPeriodo;
  if (p === 'passado') return [12, 0];
  if (p === 'futuro') return [0, 12];
  if (p === 'outro') {
    const a = Math.max(0, Math.min(PER_MAX, Math.round(+S.ui.cxAtras || 0))), f = Math.max(0, Math.min(PER_MAX, Math.round(+S.ui.cxFrente || 0)));
    if (a + f >= 2) return [a, f];
  }
  return [6, 6];
}
function periodoFluxo() {
  const [at, fr] = mesesFluxo(), a = compHoje();
  return at ? [addYm(a, -(at - 1)), addYm(a, fr)] : [a, addYm(a, fr - 1)];
}
const rotPeriodo = (a, f) => a && f ? `${a} + ${f} meses` : a ? `${a} meses atrás` : `${f} meses à frente`;
function abrirPeriodo() {
  const [a0, f0] = S.ui.cxPeriodo === 'outro' ? mesesFluxo() : [24, 0];
  const pre = [[24, 0], [0, 24], [36, 0], [0, 36], [12, 12], [24, 12]];
  abrirFolha(() => ({
    titulo: 'Período do fluxo',
    // 1.145.0 (o dono: "meses para trás e meses para frente no mesmo 'expandir'"): um campo Meses só, com os dois e a ajuda
    corpo: `<div class="campo"><div class="lbl">Atalhos</div><div class="chips c2" style="margin:0">${pre.map(([a, f]) => `<button class="chip${S.ui.cxPeriodo === 'outro' && a === a0 && f === f0 ? ' on' : ''}" data-a="cx-per-pre" data-v="${a},${f}">${ic('calendar', 'ic-s')}${rotPeriodo(a, f)}</button>`).join('')}</div></div>
      <div class="campo per-meses" data-junta><div class="lbl">Meses</div><div class="duo">
        <div class="pref"><input id="per-atras" class="inp" inputmode="numeric" maxlength="3" autocomplete="off" value="${a0}" aria-label="Meses para trás"><span>para trás</span></div>
        <div class="pref"><input id="per-frente" class="inp" inputmode="numeric" maxlength="3" autocomplete="off" value="${f0}" aria-label="Meses à frente"><span>à frente</span></div></div>
        <div class="ajuda">Para trás conta o mês atual. Até ${PER_MAX} de cada lado.</div></div>`,
    pe: `<button class="btn pri larga" data-a="cx-per-ok">${ic('fluxo')}Ver no fluxo</button>`,
  }));
}
function aplicarPeriodo(a, f) {
  a = Math.round(+a); f = Math.round(+f);
  if (!Number.isFinite(a) || !Number.isFinite(f) || a < 0 || f < 0) return toast('Use números de 0 a ' + PER_MAX + '.');
  if (a > PER_MAX || f > PER_MAX) return toast(`Até ${PER_MAX} meses de cada lado.`);
  if (a + f < 2) return toast('Escolha pelo menos 2 meses.');
  Object.assign(S.ui, { cxPeriodo: 'outro', cxAtras: a, cxFrente: f });
  salvarUI(); fecharFolha(); render();
}
// Gastos do dia a dia: o que não é fixo nem parcela (mercado, restaurante, combustível...)
const ehVariavel = l => !ehEntrada(l) && !l.ajuste && !l.recorrencia && !l.grupo && !l.desconto;
function variaveisDoMes(ym) { return Math.max(0, lancamentosEntre(ym, ym).filter(ehVariavel).reduce((s, l) => s + valorSaida(l), 0)); }
function mediaVariaveis() { const a = compHoje(); return memo('mv', () => [1, 2, 3].reduce((s, k) => s + variaveisDoMes(addYm(a, -k)), 0) / 3); }
function serieFluxo() {
  const [ini, fim] = periodoFluxo();
  const meses = [];
  for (let ym = ini; ym <= fim; ym = addYm(ym, 1)) meses.push(ym);
  const atual = compHoje(), estimar = S.d.ajustes.prever_dia !== false, media = mediaVariaveis();
  let acum = 0;
  return meses.map(ym => {
    let ent = 0, sai = 0, apo = 0;
    for (const l of lancamentosEntre(ym, ym)) { if (l.ajuste) continue; if (ehEntrada(l)) ent += +l.valor || 0; else if (ehAporte(l)) apo += +l.valor || 0; else sai += valorSaida(l); }
    [ent, sai] = semNegativo(ent, sai);
    const est = estimar && ym >= atual ? Math.max(0, media - variaveisDoMes(ym)) : 0;
    acum += est;
    const saldo = ym < atual ? saldoCaixa(fimComp(ym)) : saldoPrevisto(ym) - acum;
    return { ym, ent, sai, apo, est, net: ent - sai - apo - est, prev: ym > atual, atual: ym === atual, saldo };
  });
}
// os períodos do fluxo (o Caixa › Fluxo e os Gráficos): [o nome do escolhido, os botões]
// seg (1.185.0, os Gráficos): os botões do De quem (o .seg, o ícone ao lado do nome), dois por linha no celular
function periodosFluxo(seg = false) {
  const u = S.ui, outroOn = u.cxPeriodo === 'outro';
  const per = [['passado', 'Último ano'], ['meio', 'Meio a meio'], ['futuro', 'Próximo ano'], ['outro', outroOn ? rotPeriodo(...mesesFluxo()) : 'Outro']];
  const bt = ([k, n]) => `<button class="${seg ? '' : 'chip'}${u.cxPeriodo === k ? (seg ? 'on' : ' on') : ''}" data-a="cx-periodo" data-v="${k}"${k === 'outro' ? ' aria-label="Outro período"' : ''}>${ic(k === 'outro' ? 'edit' : 'calendar', 'ic-s')}${n}</button>`;
  return [(per.find(p => p[0] === u.cxPeriodo) || per[1])[1], seg ? `<div class="seg g-per">${per.map(bt).join('')}</div>` : `<div class="chips c4">${per.map(bt).join('')}</div>`];
}
function caixaFluxo() {
  const serie = serieFluxo();
  CACHE.fluxo = serie;
  const [perNome, chipsPer] = periodosFluxo();
  // 1.156.0 (o dono, com o print dos períodos do Fluxo: "isso deve estar dentro de 'filtros' no mesmo padrão dos outros lugares"):
  // os períodos no Filtros (o filtrosHtml, no cartão do alto, como o do Lançamentos); fechado, o período escolhido
  // 1.147.0 (o dono: "Opção de abrir e fechar tudo"): cada gráfico numa seção que fecha (como no Investimentos); 1.161.0: a
  // linha do Abrir tudo antes do Filtros, como nos Gráficos
  let html = '<div class="dobrar-linha cx-dobrar"><button type="button" class="dobrar-tudo" data-cabecas=".card.cx-sec > .rot" data-escopo="#app" hidden></button></div>';
  html += `<div class="card alto-lista per-card">${filtrosHtml('fluxo', perNome, chipsPer)}</div>`;
  html += cxSec('fluxo-mensal', 'chart', 'Fluxo de caixa mensal', corpoFluxo(serie, true));
  const cm = caixaDoMes();
  html += cxSec('saldo-caixa', 'wallet', 'Saldo em caixa', corpoSaldo(serie, cm), tomSinal(cm.sinal));
  html += cxSec('tabela-mes', 'table', 'Tabela por mês', `<div class="tabela-rola"><table class="tabela"><thead><tr><th>Mês</th><th class="n">Entrou</th><th class="n">Saiu</th><th class="n">Sobrou</th><th class="n">Saldo</th></tr></thead><tbody>
  ${serie.map(m => `<tr><td>${nomeMes(m.ym, true)}${m.prev ? ' *' : ''}</td><td class="n">${brl(m.ent, 0)}</td><td class="n">${brl(m.sai, 0)}</td><td class="n">${brl(m.net, 0)}</td><td class="n">${brl(m.saldo, 0)}</td></tr>`).join('')}
  </tbody></table></div><p class="nota">* previsto</p>`, '', true);
  return html;
}
// a média do que sobrou começa no primeiro mês com algum lançamento (num período longo, os meses antes do app não puxam a média para baixo)
function passadoFluxo(serie) {
  const ini = serie.findIndex(m => !m.prev && (m.ent || m.sai || m.apo));
  return ini < 0 ? [] : serie.filter((m, k) => !m.prev && k >= ini);
}
// 1.159.0: o Fluxo de caixa mensal e o Saldo em caixa, os mesmos no Caixa › Fluxo e nos Gráficos (lá, sem a chave do dia a dia)
function corpoFluxo(serie, comChave) {
  const passado = passadoFluxo(serie), futuro = serie.filter(m => m.prev);
  const soma = (l, k) => l.reduce((s, m) => s + m[k], 0), [nome, valor] = sobrou(passado.length ? soma(passado, 'net') / passado.length : 0), frente = soma(futuro, 'net');
  return `<div class="graf-card">
    <div class="stat-duo">${passado.length ? `<div><span>${nome} por mês, em média</span><b>${valor}</b><small>${nomeMes(passado[0].ym, true)} a ${nomeMes(passado[passado.length - 1].ym, true)}</small></div>` : ''}
      ${futuro.length ? `<div><span>Deve ${sobrou(frente)[0] === 'Faltou' ? 'faltar' : 'sobrar'} à frente</span><b>${sobrou(frente)[1]}</b><small>${S.d.ajustes.prever_dia !== false ? 'fixos, parcelas, faturas e dia a dia' : 'fixos, parcelas e faturas já lançados'}</small></div>` : ''}</div>
    <div class="chart" id="ch-fluxo" role="img" aria-label="Entradas e saídas por mês"></div>
    <div class="leg"><span><i class="sw-q" style="--kc:var(--entra)"></i>Entradas</span><span><i class="sw-q" style="--kc:var(--sai)"></i>Saídas</span>
      ${serie.some(m => m.apo > 0) ? '<span><i class="sw-q" style="--kc:var(--apo)"></i>Aportes</span>' : ''}
      ${S.d.ajustes.prever_dia !== false ? '<span><i class="sw-q est"></i>Dia a dia (média)</span>' : ''}<span><i class="pt-q"></i>Sobrou</span><span><i class="sw-q prev"></i>Previsto</span></div>
    ${comChave ? `<div class="sep sep-fluxo"></div>
    <div class="linha-sw sw-fluxo"><div>${tituloLinha('fluxo', 'Prever o dia a dia')}<span>Média dos gastos que não são fixos nem parcelas: ${brl(mediaVariaveis(), 0)} por mês.</span></div>
      ${chave('prever_dia', S.d.ajustes.prever_dia !== false, 'Prever o dia a dia')}</div>` : ''}</div>
    <p class="nota">Compras no cartão entram no mês em que a fatura vence.</p>`;
}
// 1.168.0: com a frase do sinal (o caixaDoMes) no alto
function corpoSaldo(serie, cm) {
  return `<div class="graf-card"><p class="g-txt ${cm.sinal}">${cm.texto}</p>
    <div class="stat-duo"><div><span>Hoje</span><b>${brl(saldoCaixa(), 0)}</b></div>
      <div><span>Em ${nomeMes(serie[serie.length - 1].ym, true)}</span><b>${brl(serie[serie.length - 1].saldo, 0)}</b></div></div>
    <div class="chart" id="ch-saldo" role="img" aria-label="Saldo em caixa no fim de cada mês"></div>
    <div class="leg"><span><i class="k" style="--kc:var(--accent)"></i>Fechado</span><span><i class="k tr" style="--kc:var(--accent)"></i>Previsto</span></div></div>`;
}
// 1.147.0: uma seção do Caixa (um cartão que fecha pelo título; o aparelho lembra), com o gráfico dentro; 1.159.0: nos Gráficos,
// o id começa por g- (o aparelho lembra as fechadas de cada tela) e a classe g-sec
const cxSec = (id, icone, titulo, corpo, tom = '', fechado = false, pre = 'cx-') => `<section class="card cx-sec${pre === 'g-' ? ' g-sec' : ''}" id="${pre}${id}"${fechado ? ' data-fechado' : ''}><div class="rot">${rotIc(icone, tom)}<span class="rot-t">${titulo}</span></div>${corpo}</section>`;

function desenharFluxo() {
  const el = $('#ch-fluxo');
  const serie = CACHE.fluxo;
  if (!el || !serie) return;
  const W = Math.max(200, el.clientWidth), H = 230, pr = 6, pt = 10, pb = 24;
  const max = Math.max(1, ...serie.map(m => Math.max(m.ent, m.sai + m.apo + m.est)));
  const step = niceStep(max / 2), top = Math.ceil(max / step) * step, marcas = marcasG(-top, top, step), pl = margemG(marcas);
  const zero = pt + (H - pt - pb) / 2;
  const Y = v => zero - v / top * ((H - pt - pb) / 2);
  const banda = (W - pl - pr) / serie.length, bw = Math.min(22, banda * 0.62);
  // muitos meses: menos nomes embaixo (o ano no lugar de janeiro) e pontos menores
  // (1.192.0: e de um em um número que cabe no ano, para o ano cair sempre no mesmo mês)
  const longo = serie.length > 12, cabem = serie.length / Math.max(1, Math.floor((W - pl - pr) / 30)), rp = Math.max(1.6, Math.min(4, banda * 0.3));
  const passoN = serie.length <= 7 ? 1 : longo ? [2, 3, 4, 6, 12, 24].find(n => n >= cabem) || 60 : Math.max(2, Math.ceil(cabem));
  let g = '';
  for (const [v, t] of marcas) {
    const y = Y(v).toFixed(1);
    g += `<line class="grid${v === 0 ? ' zero' : ''}" x1="${pl}" x2="${W - pr}" y1="${y}" y2="${y}"/><text x="${pl - 6}" y="${(+y + 4).toFixed(1)}" text-anchor="end">${t}</text>`;
  }
  const r = Math.min(4, bw / 2);
  serie.forEach((m, i) => {
    const x = pl + i * banda + (banda - bw) / 2, cls = m.prev ? ' prev' : '';
    if (m.ent > 0) { const h = zero - Y(m.ent); g += `<path class="b-ent${cls}" d="M${x},${zero - 1}v${-(h - r - 1)}q0,-${r} ${r},-${r}h${bw - 2 * r}q${r},0 ${r},${r}v${h - r - 1}z"/>`; }
    // barra de baixo empilhada: saídas, aportes e dia a dia (o último segmento tem a ponta arredondada)
    const segs = [[m.sai, 'b-sai' + cls], [m.apo, 'b-apo' + cls], [m.est, 'b-est']].filter(sg => sg[0] > 0);
    let acc = 0;
    segs.forEach(([v, c], k) => {
      const y0 = Y(-acc) + (k ? 2 : 1), h = Y(-(acc + v)) - y0;
      acc += v;
      if (h <= 0.5) return;
      if (k === segs.length - 1 && h > r + 1) g += `<path class="${c}" d="M${x},${y0}v${h - r}q0,${r} ${r},${r}h${bw - 2 * r}q${r},0 ${r},-${r}v${-(h - r)}z"/>`;
      else g += `<rect class="${c}" x="${x}" y="${y0}" width="${bw}" height="${h}"/>`;
    });
    const cx = pl + i * banda + banda / 2;
    g += `<circle class="pt-net" cx="${cx.toFixed(1)}" cy="${Y(m.net).toFixed(1)}" r="${rp.toFixed(1)}"/>`;
    const di = i - serie.findIndex(x => x.atual);
    const nomeia = serie.findIndex(x => x.atual) >= 0 ? di % passoN === 0 : i % passoN === 0;
    if (nomeia) g += `<text x="${cx.toFixed(1)}" y="${H - 6}" text-anchor="middle"${m.atual ? ' class="hoje-t"' : ''}>${longo && m.ym.slice(5) === '01' && !m.atual ? m.ym.slice(0, 4) : MESES[+m.ym.slice(5) - 1]}</text>`;
  });
  g += `<rect id="fx-hl" class="hl-banda" x="0" y="${pt}" width="${banda.toFixed(1)}" height="${H - pt - pb}" style="display:none"/>`;
  el.innerHTML = `<svg width="${W}" height="${H}" viewBox="0 0 ${W} ${H}">${g}</svg><div class="tip" style="display:none"></div>`;
  const svg = $('svg', el), tip = $('.tip', el), hl = $('#fx-hl', el);
  const mostrar = ev => {
    const rc = svg.getBoundingClientRect();
    const i = Math.max(0, Math.min(serie.length - 1, Math.floor(((ev.clientX - rc.left) * (W / (rc.width || W)) - pl) / banda)));
    const m = serie[i];
    hl.setAttribute('x', (pl + i * banda).toFixed(1)); hl.style.display = '';
    tip.textContent = '';
    const cab = document.createElement('div'); cab.className = 't-d'; cab.textContent = nomeMes(m.ym) + (m.prev ? ' · previsto' : m.atual ? ' · até agora e previsto' : '');
    tip.appendChild(cab);
    const linhas = [[m.ent, 'Entradas', 'var(--entra)'], [m.sai, m.est ? 'Saídas lançadas' : 'Saídas', 'var(--sai)']];
    if (m.apo) linhas.push([m.apo, 'Aportes', 'var(--apo)']);
    if (m.est) linhas.push([m.est, 'Dia a dia (média)', 'var(--muted)']);
    linhas.push([m.net, 'Sobrou', 'var(--text)']);
    for (const [v, n, c] of linhas) {
      const row = document.createElement('div'); row.className = 't-r';
      const k = document.createElement('i'); k.className = 'k'; k.style.setProperty('--kc', c);
      const b = document.createElement('b'); b.textContent = brl(v, 0);
      const sp = document.createElement('span'); sp.textContent = n;
      row.append(k, b, sp); tip.appendChild(row);
    }
    tip.style.display = '';
    const cx = pl + i * banda + banda / 2, tw = tip.offsetWidth;
    tip.style.left = Math.min(Math.max(0, cx > W / 2 ? cx - tw - 10 : cx + 10), W - tw) + 'px';
  };
  el.onpointerdown = mostrar; el.onpointermove = mostrar;
  el.onpointerleave = () => { tip.style.display = 'none'; hl.style.display = 'none'; };
}

// 1.168.0 (o dono, no estudo dos gráficos: «gráficos que realmente importam, que tragam coisas boas ou ruins»): o sinal do
// Saldo em caixa, o caixa_do_mes do graficos.py. O saldo de cada dia, de hoje ao fim do mês do caixa, pelo que está lançado e
// pelos fixos (o que venceu e não foi pago conta hoje): o primeiro dia negativo é ruim; senão, o mês fecha positivo. fim: o
// saldo no último dia, o mesmo do saldoPrevisto
function caixaDoMes(h = hoje()) {
  const hj = iso(h), ym = compYm(hj), fim = fimComp(ym), mov = new Map(), somar = (dia, v) => mov.set(dia, (mov.get(dia) || 0) + v);
  for (const l of S.d.lancamentos) {
    if (l.pulado || !l.pago) continue;
    const dc = diaPago(l);
    if (dc > hj && dc <= fim) somar(dc, sinal(l) * (+l.valor || 0) - totalDescontos(l));
  }
  for (const l of lancamentosEntre(addYm(ym, -2), ym)) if (!l.pago) somar(l.dc < hj ? hj : l.dc, sinal(l) * (+l.valor || 0));
  let s = saldoCaixa(hj), neg = null;
  for (let d = h; iso(d) <= fim; d = addDias(d, 1)) {
    s += mov.get(iso(d)) || 0;
    if (!neg && round2(s) < -0.004) neg = iso(d);
  }
  return { mes: ym, fim: round2(s), negativo_em: neg, sinal: neg ? 'ruim' : 'bom',
    texto: neg ? `O caixa fica negativo em ${neg.slice(8, 10)}/${neg.slice(5, 7)}` : 'O caixa fecha o mês positivo' };
}
// 1.168.0: quanto o patrimônio subiu ou caiu em 12 meses, pelo histórico (o variacao_patrimonio do graficos.py): o último ponto
// contra o último de um ano antes; com menos de um ano, contra o primeiro (de outro mês). Subiu é bom, caiu é ruim
// 1.170.0: a frase da Evolução do patrimônio, a mesma nos Gráficos e na Evolução do Investimentos: a do variacaoPatrimonio,
// pelo De quem (Todos, Meus ou Terceiros); com um banco ou uma pessoa no Filtros, nenhuma (o histórico é só do De quem)
function fraseVariacao(g) {
  const u = S.ui, v = g.length && !u.banco && !(u.filtro === 'terc' && u.pessoa)
    ? variacaoPatrimonio(u.filtro === 'meus' ? 'meu' : u.filtro === 'terc' ? 'terceiros' : 'total') : null;
  return v ? { html: `<p class="g-txt${v.sinal === 'neutro' ? '' : ' ' + v.sinal}">${v.texto}</p>`, tom: tomSinal(v.sinal) } : { html: '', tom: '' };
}
function variacaoPatrimonio(campo = 'meu') {
  const pts = (S.d.historico || []).filter(p => p && typeof p.d === 'string' && /^\d{4}-\d{2}-\d{2}/.test(p.d))
    .map(p => [p.d.slice(0, 10), +(campo in p ? p[campo] : campo === 'meu' ? p.total : 0) || 0]).sort((a, b) => a[0] < b[0] ? -1 : a[0] > b[0] ? 1 : 0);
  if (pts.length < 2) return null;
  const [fimD, fimV] = pts[pts.length - 1], alvo = (+fimD.slice(0, 4) - 1) + fimD.slice(4);
  const [baseD, baseV] = pts.slice().reverse().find(p => p[0] <= alvo) || pts[0];
  const meses = (+fimD.slice(0, 4) - +baseD.slice(0, 4)) * 12 + +fimD.slice(5, 7) - +baseD.slice(5, 7);
  if (meses < 1 || baseV <= 0) return null;
  const p = um1((fimV - baseV) / baseV * 100), quando = `em ${meses} ${meses === 1 ? 'mês' : 'meses'}`;
  return { pct: p, meses, sinal: p > 0 ? 'bom' : p < 0 ? 'ruim' : 'neutro', texto: p > 0 ? `Subiu ${pctG(p)} ${quando}` : p < 0 ? `Caiu ${pctG(-p)} ${quando}` : `Ficou igual ${quando}` };
}

function desenharSaldo() {
  const el = $('#ch-saldo');
  const serie = CACHE.fluxo;
  if (!el || !serie) return;
  const W = Math.max(200, el.clientWidth), H = 190, pr = 10, pt = 12, pb = 24;
  const vals = serie.map(m => m.saldo);
  let lo = Math.min(0, ...vals), hi = Math.max(...vals, 1);
  const step = niceStep((hi - lo) / 4 || 1);
  lo = Math.floor(lo / step) * step; hi = Math.ceil(hi / step) * step;
  const marcas = marcasG(lo, hi, step), pl = margemG(marcas);
  const X = i => pl + (i + 0.5) * (W - pl - pr) / serie.length;
  const Y = v => pt + (1 - (v - lo) / ((hi - lo) || 1)) * (H - pt - pb);
  let g = '';
  for (const [v, t] of marcas) {
    const y = Y(v).toFixed(1);
    g += `<line class="grid${Math.abs(v) < 1e-9 ? ' zero' : ''}" x1="${pl}" x2="${W - pr}" y1="${y}" y2="${y}"/><text x="${pl - 6}" y="${(+y + 4).toFixed(1)}" text-anchor="end">${t}</text>`;
  }
  const ia = serie.findIndex(m => m.atual);
  const corte = ia >= 0 ? ia : serie.filter(m => !m.prev).length - 1;
  const path = (a, b) => serie.slice(a, b + 1).map((m, k) => `${k ? 'L' : 'M'}${X(a + k).toFixed(1)},${Y(m.saldo).toFixed(1)}`).join('');
  if (corte >= 0) g += `<path class="l-hist" d="${path(0, corte)}"/>`;
  if (corte < serie.length - 1) g += `<path class="l-proj" d="${path(Math.max(0, corte), serie.length - 1)}"/>`;
  const sm = saltoG(MESES, (W - pl - pr) / serie.length), fim = ia >= 0 ? ia : serie.length - 1;  // os meses que cabem, a partir do de agora
  serie.forEach((m, i) => {
    if ((i - fim) % sm === 0) g += `<text x="${X(i).toFixed(1)}" y="${H - 6}" text-anchor="middle"${m.atual ? ' class="hoje-t"' : ''}>${MESES[+m.ym.slice(5) - 1]}</text>`;
  });
  if (corte >= 0) g += `<circle class="pt" cx="${X(corte).toFixed(1)}" cy="${Y(serie[corte].saldo).toFixed(1)}" r="4.5" fill="var(--accent)"/>`;
  g += `<circle class="pt" cx="${X(serie.length - 1).toFixed(1)}" cy="${Y(serie[serie.length - 1].saldo).toFixed(1)}" r="4.5" fill="var(--accent)"/>`;
  g += `<g id="sd-x" style="display:none"><line class="cross" y1="${pt}" y2="${H - pb}"/><circle class="pt" r="4.5" fill="var(--accent)"/></g>`;
  el.innerHTML = `<svg width="${W}" height="${H}" viewBox="0 0 ${W} ${H}">${g}</svg><div class="tip" style="display:none"></div>`;
  const svg = $('svg', el), tip = $('.tip', el), cr = $('#sd-x', el);
  const mostrar = ev => {
    const rc = svg.getBoundingClientRect();
    const i = Math.max(0, Math.min(serie.length - 1, Math.round(((ev.clientX - rc.left) * (W / (rc.width || W)) - pl) / ((W - pl - pr) / serie.length) - 0.5)));
    const m = serie[i], x = X(i);
    cr.style.display = ''; $('line', cr).setAttribute('x1', x); $('line', cr).setAttribute('x2', x);
    $('circle', cr).setAttribute('cx', x); $('circle', cr).setAttribute('cy', Y(m.saldo));
    tip.textContent = '';
    const cab = document.createElement('div'); cab.className = 't-d'; cab.textContent = `Fim de ${nomeMes(m.ym)}${m.prev || m.atual ? ' · previsto' : ''}`;
    const row = document.createElement('div'); row.className = 't-r';
    const b = document.createElement('b'); b.textContent = brl(m.saldo, 0);
    const sp = document.createElement('span'); sp.textContent = 'em caixa';
    row.append(b, sp); tip.append(cab, row);
    tip.style.display = '';
    const tw = tip.offsetWidth;
    tip.style.left = Math.min(Math.max(0, x > W / 2 ? x - tw - 10 : x + 10), W - tw) + 'px';
  };
  el.onpointerdown = mostrar; el.onpointermove = mostrar;
  el.onpointerleave = () => { tip.style.display = 'none'; cr.style.display = 'none'; };
}

/* --------- 1.159.0 (o dono: "no gerencia sentid falta de uma aba gráficos, deve ter também"; "acima do 'Relatório'"): a tela
   Gráficos do Mais (no computador, na barra lateral, acima do Relatório). O Filtros (o período do fluxo e o De quem do
   patrimônio, os mesmos do Caixa › Fluxo e do Investimentos), o Resumo com os números (o PADROES.md, «Os números do resumo»)
   e os gráficos do Caixa e do Investimentos, cada um num cartão que fecha; no computador, em linhas de dois (1.174.0). Trocar o filtro
   desenha a tela de uma vez, sem esperar nada do servidor: nada pisca (o PADROES.md, «Trocar o filtro não pisca»). */
const QUEM_G = [['todos', 'Todos', 'layers'], ['meus', 'Meus', 'user'], ['terc', 'De terceiros', 'users']];
// 1.192.0: as escolhas do De quem, iguais nos Investimentos (com quantos há de cada um) e nos Gráficos, e as do Mostrar do Relatório
function segQuem(atual, acao, conta, opcoes = QUEM_G) {
  const sel = (opcoes.find(o => o[0] === atual) || opcoes[0])[0];
  return `<div class="seg rel-quem">${opcoes.map(([k, n, i]) => `<button class="${sel === k ? 'on' : ''}" data-a="${acao}" data-v="${k}" aria-pressed="${sel === k}">${ic(i, 'ic-s')}<span>${n}</span>${conta ? ` <small>${conta[k]}</small>` : ''}</button>`).join('')}</div>`;
}
// 1.185.0 (o dono, com o print do Filtros dos Gráficos: "titulos fora de padrão esse periodo do caixa horrivel, espaçamentos
// errados no fim do card ali, revisar."): cada grupo do Filtros com o nome de um campo (o ícone e o nome, como o Vários de uma
// vez) e o vão de baixo igual ao dos lados; 1.192.0: também nos Investimentos e no Relatório
const grupoFil = (icone, nome, corpo) => `<div class="g-fil-g" role="group" aria-label="${nome}"><div class="lbl">${ic(icone, 'ic-s')}${nome}</div>${corpo}</div>`;
// o banco e a pessoa do Filtros do Investimentos não valem aqui (esta tela não os mostra)
function semBancoNemPessoa(fn) {
  const { banco, pessoa } = S.ui;
  S.ui.banco = null; S.ui.pessoa = null;
  try { return fn(); } finally { S.ui.banco = banco; S.ui.pessoa = pessoa; }
}
/* --------- 1.166.0 (o dono, no estudo dos gráficos dos apps: «gráficos que realmente importam, que tragam coisas boas ou
   ruins»): os gráficos que levam a uma ação, cada um com o seu sinal (ruim, bom ou neutro): a Renda comprometida, O que mais
   subiu, Quanto sobrou, as Horas × previsão e os Cartões. As contas e os desenhos são os do graficos.py (o Relatório ›
   Gráficos e a ferramenta indicadores do CorrerIA): o dadosGraficos() devolve o mesmo que o dados() de lá (os testes conferem). */
const GF = { renda: 70, subidas: 3, meta: [10, 20], seguidos: 3, cartao: 70, subiuMin: 20, subiuPct: 10, meses: 12, mesesHoras: 6, mesesFatura: 6, ranking: 8 };
const um1 = v => Math.round(v * 10) / 10;
const CAMPOS_MOV = ['renda', 'descontos', 'aportes', 'gastos', 'fixos', 'parcelas', 'assinaturas'];
// os lançamentos de um mês pela data da compra, com os fixos que faltam lançar (o ocorrencias_mes do calc.py)
function ocorrenciasMes(ym) {
  return memo('om:' + ym, () => {
    const f = feitos(), out = S.d.lancamentos.filter(l => String(l.data || '').slice(0, 7) === ym);
    for (const r of S.d.recorrencias) if (ativaEm(r, ym) && !f.has(r.id + '|' + ym)) out.push(ocorrencia(r, ym));
    return comDescontos(out.filter(l => !l.pulado));
  });
}
// o gasto que entra no mês contra mês (o conta_no_mes do calc.py): pela data da compra, até um dia
const contaNoMes = (l, ym, ate = 31) => {
  const dt = String(l.data || '').slice(0, 10), dia = dt.slice(8, 10);
  return dt.slice(0, 7) === ym && /^\d+$/.test(dia) && +dia <= ate && !(l.tipo === 'receita' || l.ajuste || l.aporte || l.vinculo || l.pulado);
};
function gastosCategorias(ym, ate = 31) {
  const out = {};
  for (const l of ocorrenciasMes(ym)) if (contaNoMes(l, ym, ate)) { const k = l.categoria || ''; out[k] = (out[k] || 0) + (+l.valor || 0); }
  return out;
}
/* 1.199.0 (comparar com o mês passado até o mesmo dia, a linha do alto do Caixa): o total dos gastos do mês até hoje contra o do mês
   passado até o mesmo dia, pela conta do O que mais subiu (o gastosCategorias). dif em reais inteiros, como a frase mostra; sem
   gasto no mês passado até esse dia, null. O ate_mesmo_dia do calc.py */
function ateMesmoDia(h = hoje()) {
  const mes = iso(h).slice(0, 7), antes = addYm(mes, -1), dia = h.getDate();
  const soma = ym => round2(Object.values(gastosCategorias(ym, dia)).reduce((s, v) => s + v, 0));
  const anterior = soma(antes);
  if (anterior <= 0) return null;
  const atual = soma(mes), d = atual - anterior;
  return { dia, mes, antes, atual, anterior, dif: Math.sign(d) * Math.floor(Math.abs(d) + 0.5) || 0 };
}
// o que entrou e saiu num mês do caixa: a renda, os descontos na fonte, os aportes e os gastos (fixos, parcelas e assinaturas)
function movMes(ym) {
  return memo('mov:' + ym, () => {
    const m = {};
    for (const k of CAMPOS_MOV) m[k] = 0;
    for (const l of lancamentosEntre(ym, ym)) {
      if (l.ajuste) continue;
      const v = +l.valor || 0;
      if (ehEstorno(l)) m.gastos -= v;
      else if (ehRec(l)) m.renda += v;
      else if (l.desconto) m.descontos += v;
      else if (ehAporte(l)) m.aportes += v;
      else { m.gastos += v; if (l.recorrencia) m[ehAssinatura(l.categoria) ? 'assinaturas' : 'fixos'] += v; else if (l.grupo) m.parcelas += v; }
    }
    [m.renda, m.gastos] = semNegativo(m.renda, m.gastos);
    for (const k of CAMPOS_MOV) m[k] = round2(m[k]);
    return m;
  });
}
// do primeiro mês com algum movimento em diante (os meses antes do app não contam)
const comMovimento = (lista, movs) => { const k = lista.findIndex(x => CAMPOS_MOV.some(c => movs[x.mes][c])); return k < 0 ? [] : lista.slice(k); };
function rendaG(movs, meses) {
  const out = comMovimento(meses.map(y => {
    const m = movs[y], base = round2(m.renda - m.descontos), comp = round2(m.fixos + m.parcelas + m.assinaturas);
    return { mes: y, renda: base, fixos: m.fixos, parcelas: m.parcelas, assinaturas: m.assinaturas, comprometido: comp, pct: base > 0 ? um1(comp / base * 100) : null };
  }), movs);
  const pcts = out.slice(-(GF.subidas + 1)).map(x => x.pct), atual = out.length ? out[out.length - 1].pct : null;
  const sobe = pcts.length === GF.subidas + 1 && !pcts.includes(null) && pcts.every((p, i) => !i || pcts[i - 1] < p);
  const motivo = atual !== null && atual > GF.renda ? 'passou' : sobe ? 'subiu' : '';
  return { meses: out, pct: atual, sinal: motivo ? 'ruim' : 'neutro', motivo };
}
function sobraG(movs, meses) {
  const out = comMovimento(meses.map(y => {
    const m = movs[y], base = round2(m.renda - m.descontos), sobrou = round2(base - m.gastos);
    return { mes: y, renda: base, gastos: m.gastos, aportes: m.aportes, sobrou, pct: base > 0 ? um1(sobrou / base * 100) : null };
  }), movs);
  let seguidos = 0;
  for (let i = out.length - 1; i >= 0 && out[i].sobrou > 0; i--) seguidos++;
  const ult = out[out.length - 1];
  return { meses: out, pct: ult ? ult.pct : null, seguidos, sinal: ult && ult.sobrou < 0 ? 'ruim' : seguidos >= GF.seguidos ? 'bom' : 'neutro' };
}
// a categoria subiu de verdade: pelo menos R$ 20 e 10% a mais que no mês anterior (ou, campo media, que a média de 3 meses)
const subiuDe = (x, campo = 'anterior') => { const base = x[campo], dif = x.atual - base; return dif >= GF.subiuMin && (base <= 0 || dif / base * 100 >= GF.subiuPct); };
function subiuG(h) {
  const ym = iso(h).slice(0, 7), dia = h.getDate(), g = [0, 1, 2, 3].map(k => gastosCategorias(addYm(ym, -k), dia)), ids = new Set();
  g.forEach(o => Object.keys(o).forEach(k => ids.add(k)));
  const itens = [...ids].map(c => {
    const cat = catDe(c) || {};
    return { cat: c, nome: String(cat.nome || '') || 'Sem categoria', cor: corOk(cat.cor) || '', atual: round2(g[0][c] || 0), anterior: round2(g[1][c] || 0),
      media: round2(((g[1][c] || 0) + (g[2][c] || 0) + (g[3][c] || 0)) / 3) };
  });
  itens.sort((a, b) => { const x = semAcento(a.nome), y = semAcento(b.nome); return x < y ? -1 : x > y ? 1 : a.cat < b.cat ? -1 : a.cat > b.cat ? 1 : 0; });
  const subindo = itens.filter(x => subiuDe(x)).length;
  return { mes: ym, dia, itens, subindo, sinal: subindo ? 'ruim' : itens.length ? 'bom' : 'neutro' };
}
function horasG(h) {
  const e = estadoHoras(S.d, h);
  if (!e.pronto) return null;
  const meses = [];
  for (let k = GF.mesesHoras - 1; k >= 0; k--) { const y = addYm(e.mes, -k); meses.push({ mes: y, horas: y === e.mes ? e.horas : horasDoMes(y) }); }
  while (meses.length > 1 && !meses[0].horas) meses.shift();
  meses[meses.length - 1].previsao = e.previsao;
  let dif = e.fonte === 'media' ? round2(e.previsao - e.estimativa) : 0;
  if (Math.abs(dif) < 0.5) dif = 0;
  return { meses, estimativa: e.estimativa, valor: e.valor, previsao: e.previsao, fonte: e.fonte, para: e.para, dif_h: dif, dif_valor: round2(dif * e.valor),
    sinal: dif < 0 ? 'ruim' : dif > 0 ? 'bom' : 'neutro' };
}
// o limite usado: as compras do cartão ainda não pagas (as parcelas que vêm também), a conta do sensor da fatura
function usoCartao(cid) {
  let s = 0;
  for (const l of S.d.lancamentos) if (l.conta === cid && l.cartao && !l.pago && !l.pulado && !l.ajuste) s += (ehRec(l) ? -1 : 1) * (+l.valor || 0);
  return Math.max(0, round2(s));
}
function cartoesG(h) {
  const ym = iso(h).slice(0, 7), meses = [], cs = contas().filter(c => c.cartao), tot = {};
  for (let k = 2 - GF.mesesFatura; k < 2; k++) meses.push(addYm(ym, k));
  for (const c of cs) { tot[c.id] = {}; for (const m of meses) tot[c.id][m] = 0; }
  for (let y = addYm(meses[0], -2); y <= meses[meses.length - 1]; y = addYm(y, 1)) {
    for (const l of ocorrenciasMes(y)) {
      if (!Object.prototype.hasOwnProperty.call(tot, l.conta) || !l.cartao || l.ajuste) continue;
      const k = String(dataCaixa(l) || '').slice(0, 7);
      if (k in tot[l.conta]) tot[l.conta][k] += (ehRec(l) ? -1 : 1) * (+l.valor || 0);
    }
  }
  const out = [];
  for (const c of cs) {
    const lim = round2(+c.limite || 0), usado = usoCartao(c.id), fat = meses.map(m => ({ mes: m, total: round2(tot[c.id][m]) }));
    if (lim <= 0 && !fat.some(f => f.total)) continue;
    out.push({ id: c.id, nome: nomeConta(c), limite: Math.max(0, lim), usado, pct: lim > 0 ? um1(usado / lim * 100) : null, faturas: fat });
  }
  const pcts = out.map(x => x.pct).filter(p => p !== null), pior = pcts.length ? Math.max(...pcts) : null;
  return { cartoes: out, pior, sinal: pior !== null && pior > GF.cartao ? 'ruim' : 'neutro' };
}
function dadosGraficos(h = hoje()) {
  return memo('graf:' + iso(h), () => {
    const ym = compYm(iso(h)), meses = [], movs = {};
    for (let k = GF.meses; k >= 0; k--) meses.push(addYm(ym, -k));
    for (const y of meses) movs[y] = movMes(y);
    return { mes: ym, renda: rendaG(movs, meses.slice(1)), sobra: sobraG(movs, meses.slice(0, -1)), subiu: subiuG(h), horas: horasG(h), cartoes: cartoesG(h) };
  });
}
// os textos (os texto_* do graficos.py)
const brlG = (v, c = 0) => brl(v, c);
const pctG = v => pct(v) + '%';
const mesLongo = ym => MESES_LONGOS[+ym.slice(5, 7) - 1];
const mesCurto = ym => MESES[+ym.slice(5, 7) - 1];
function textoRenda(r) {
  const m = r.meses[r.meses.length - 1];
  if (!m || m.pct === null) return '';
  const base = `${brlG(m.comprometido)} de ${brlG(m.renda)} em fixos, parcelas e assinaturas`;
  return r.motivo === 'passou' ? `${base}: passou de ${pctG(GF.renda)} da renda` : r.motivo === 'subiu' ? `${base}: subiu ${GF.subidas} meses seguidos` : base;
}
function textoSobra(s) {
  const m = s.meses[s.meses.length - 1];
  if (!m) return '';
  if (m.sobrou < 0) return `${maiuscula(mesLongo(m.mes))} fechou no vermelho: faltaram ${brlG(-m.sobrou)}`;
  return `Em ${mesLongo(m.mes)}, sobrou ${brlG(m.sobrou)}${m.pct !== null ? ` (${pctG(m.pct)} da renda)` : ''}${s.seguidos >= GF.seguidos ? `; ${s.seguidos} meses seguidos sobrando` : ''}`;
}
function textoHorasG(h) {
  const para = mesLongo(h.para);
  if (h.dif_h < 0) return `Previsão de ${fmtH(h.previsao)} h, ${fmtH(-h.dif_h)} h abaixo da estimativa: o salário de ${para} vem ${brlG(-h.dif_valor)} menor`;
  if (h.dif_h > 0) return `Previsão de ${fmtH(h.previsao)} h, ${fmtH(h.dif_h)} h acima da estimativa: o salário de ${para} vem ${brlG(h.dif_valor)} maior`;
  return `Previsão de ${fmtH(h.previsao)} h para uma estimativa de ${fmtH(h.estimativa)} h`;
}
function textoCartao(c) {
  const x = c.cartoes.filter(y => y.pct !== null).reduce((a, y) => (!a || y.pct > a.pct ? y : a), null);
  return x ? `${x.nome}: ${brlG(x.usado)} de ${brlG(x.limite)}${x.pct > GF.cartao ? `, passou de ${pctG(GF.cartao)}` : ''}` : '';
}
const textoSubiu = (s, campo = 'anterior') => s.itens.filter(x => subiuDe(x, campo)).sort((a, b) => (b.atual - b[campo]) - (a.atual - a[campo])).slice(0, 3).map(x => `${x.nome} +${brlG(x.atual - x[campo])}`).join(', ');

/* os desenhos (os do graficos.py): uma lista de formas, depois o SVG. 1.192.0 (a revisão final): cada gráfico é desenhado
   depois de ir para a tela, na largura do cartão e com a letra sempre de 12 px (antes, uma figura de 360 que esticava: 7,5 px
   no celular e 21 na TV). A margem da escala é a do número mais largo (antes, fixa: «150 mil» saía «50 mil»), e o mês e o
   número que não cabem são pulados */
const COR_PILHA = { fixos: '#62B5FF', parcelas: '#FFA23E', assinaturas: '#B99BFF' };
const COR_G = { a: 'var(--accent)', ruim: 'var(--danger)', bom: 'var(--good)', mut: 'var(--muted)', linha: 'var(--line)', txt: 'var(--text)' };
const corG = c => COR_G[c] || COR_PILHA[c] || c;
const LETRA_G = 12;
let LAPIS = null;
function medirG(texto, forte = false) {
  if (!LAPIS) LAPIS = document.createElement('canvas').getContext('2d');
  LAPIS.font = `${forte ? 700 : 500} ${LETRA_G}px ${getComputedStyle(document.body).fontFamily}`;
  return LAPIS.measureText(texto).width;
}
const cortarG = (t, larg) => { t = String(t); if (medirG(t) <= larg) return t; while (t && medirG(t + '…') > larg) t = t.slice(0, -1); return t.trimEnd() + '…'; };
// de quantos em quantos os textos cabem lado a lado, cada um num vão (1: todos)
const saltoG = (textos, vao) => Math.max(1, Math.ceil((Math.max(0, ...textos.filter(Boolean).map(t => medirG(t, true))) + 4) / vao));
// a margem da escala: a do número mais largo ([valor, texto]; o da referência também), com o espaço até o gráfico
const margemG = (marcas, ref = '') => Math.ceil(Math.max(medirG(ref, true), ...marcas.map(m => medirG(m[1])))) + 8;
const marcasG = (de, ate, st, fmt = eixo) => Array.from({ length: Math.round((ate - de) / st) + 1 }, (_, k) => [de + k * st, fmt(de + k * st, st)]);
// o número da escala, com as casas que o passo pede (de 2,5 em 2,5: «2,5», e não «2»), para ser o valor da linha
const UNIDADES = [[1e9, ' bi'], [1e6, ' mi'], [1e3, ' mil'], [1, '']];
const NFE = [0, 1, 2, 3].map(c => new Intl.NumberFormat('pt-BR', { maximumFractionDigits: c }));
function eixoG(v, st) {
  const a = Math.abs(v), [u, nome] = UNIDADES.find(x => a >= x[0] - 1e-6) || UNIDADES[3], x = st / u;
  const casas = [0, 1, 2].findIndex(c => Math.abs(x * 10 ** c - Math.round(x * 10 ** c)) < 1e-6);
  return (v < -1e-9 ? '−' : '') + NFE[casas < 0 ? 3 : casas].format(a / u) + nome;
}
const eixo = (v, st) => S.oculto ? '•••' : eixoG(v, st);
const eixoPct = (v, st) => eixoG(v, st) + '%';
const eixoH = (v, st) => eixoG(v, st) + ' h';
const barrasG = (rotulos, pilhas, o = {}) => W => {
  const H = o.H || 170, pr = 6, pt = 16, pb = 20, n = Math.max(1, rotulos.length), f = [], ref = o.ref;
  const mx = Math.max(...pilhas.map(p => p.reduce((s, x) => s + x[0], 0)), ref ? ref[0] : 0, 1), st = niceStep(mx / 3), alto = Math.ceil(mx / st) * st;
  const y = v => pt + (1 - v / alto) * (H - pt - pb), marcas = marcasG(0, alto, st, o.eixo), pl = margemG(marcas, ref ? ref[1] : '');
  for (const [v, t] of marcas) {
    f.push(['lin', pl, y(v), W - pr, y(v), 'linha', 1, false]);
    if (!ref || Math.abs(y(v) - y(ref[0])) >= LETRA_G) f.push(['txt', pl - 6, y(v) + 4, t, LETRA_G, 'mut', 'direita', false]);  // o número que encostaria no da referência sai
  }
  const banda = (W - pl - pr) / n, bw = Math.min(22, banda * 0.62), somas = [];
  pilhas.forEach((p, i) => {
    const x = pl + i * banda + (banda - bw) / 2;
    let acc = 0;
    for (const [val, cor] of p) {
      if (val <= 0) continue;
      const y0 = y(acc + val), y1 = y(acc), prev = cor.endsWith('~');  // a cor com ~ no fim: a parte prevista, mais clara
      f.push(['ret', x, y0, bw, Math.max(0.5, y1 - y0), prev ? cor.slice(0, -1) : cor, 0, (o.tracejar || []).includes(i) || prev ? 0.45 : 1]);
      acc += val;
    }
    somas.push(acc);
  });
  if (ref) { f.push(['lin', pl, y(ref[0]), W - pr, y(ref[0]), ref[2], 1.4, true]); f.push(['txt', pl - 6, y(ref[0]) + 4, ref[1], LETRA_G, ref[2], 'direita', true]); }
  const topo = o.topo || [], fim = o.destaque === undefined ? n - 1 : o.destaque, sm = saltoG(rotulos, banda), stp = saltoG(topo, banda);
  rotulos.forEach((r, i) => {
    const xc = pl + (i + 0.5) * banda;
    if (topo[i] && (i - fim) % stp === 0) f.push(['txt', xc, y(somas[i]) - 4, topo[i], LETRA_G, 'txt', 'centro', true, true]);  // com o fundo do cartão atrás, para a linha não cortar o número
    if ((i - fim) % sm === 0) f.push(['txt', xc, H - 6, r, LETRA_G, i === o.destaque ? 'txt' : 'mut', 'centro', i === o.destaque]);
  });
  return { w: W, h: H, formas: f };
};
// a barra para a direita quando subiu (vermelha, a que conta no sinal; cinza, a que subiu pouco) e para a esquerda (verde) quando caiu
const divergenteG = (itens, campo) => W => {
  const lh = 24, pt = 4, H = pt + lh * Math.max(1, itens.length) + 4, difs = itens.map(i => i.atual - i[campo]);
  const tanto = difs.map(v => (v > 0 ? '+' : v < 0 ? '−' : '') + brl(Math.abs(v), 0));
  const x0 = Math.min(Math.max(...itens.map(i => medirG(i.nome))), W * 0.4) + 12, x1 = W - Math.max(...tanto.map(t => medirG(t, true))) - 12;
  const meio = (x0 + x1) / 2, mx = Math.max(...difs.map(Math.abs), 1), f = [['lin', meio, pt, meio, H - 4, 'linha', 1, false]];
  itens.forEach((i, k) => {
    const dif = difs[k], yc = pt + k * lh + lh / 2, w = (x1 - x0) / 2 * Math.abs(dif) / mx, cor = dif < 0 ? 'bom' : subiuDe(i, campo) ? 'ruim' : 'mut';
    f.push(['txt', 0, yc + 4, cortarG(i.nome, x0 - 8), LETRA_G, 'txt', 'esquerda', false]);
    if (w >= 0.5) f.push(['ret', dif > 0 ? meio : meio - w, yc - 6, w, 12, cor, 3, 1]);
    f.push(['txt', W, yc + 4, tanto[k], LETRA_G, cor, 'direita', true]);
  });
  return { w: W, h: H, formas: f };
};
const linhaG = (rotulos, valores, o = {}) => W => {
  const H = o.H || 170, faixa = o.faixa, pr = 8, pt = 12, pb = 20, n = Math.max(1, rotulos.length), f = [];
  const vs = valores.filter(v => v !== null);
  let lo = Math.min(...vs, 0, faixa ? faixa[0] : 0), hi = Math.max(...vs, faixa ? faixa[1] : 1, 1);
  const st = niceStep((hi - lo) / 3 || 1);
  lo = Math.floor(lo / st) * st; hi = Math.ceil(hi / st) * st;
  const marcas = marcasG(lo, hi, st, o.eixo || eixoPct), pl = margemG(marcas);
  const y = v => pt + (1 - (v - lo) / ((hi - lo) || 1)) * (H - pt - pb), x = i => pl + (i + 0.5) * (W - pl - pr) / n;
  if (faixa) f.push(['ret', pl, y(faixa[1]), W - pl - pr, y(faixa[0]) - y(faixa[1]), 'bom', 0, 0.14]);
  for (const [v, t] of marcas) {
    const zero = Math.abs(v) < 1e-9;
    f.push(['lin', pl, y(v), W - pr, y(v), zero ? 'mut' : 'linha', zero ? 1.2 : 1, false]);
    f.push(['txt', pl - 6, y(v) + 4, t, LETRA_G, 'mut', 'direita', false]);
  }
  let trecho = [];
  valores.concat([null]).forEach((val, i) => {
    if (val === null) { if (trecho.length > 1) f.push(['cam', trecho, 'a', 2]); trecho = []; } else trecho.push([x(i), y(val)]);
  });
  valores.forEach((val, i) => { if (val !== null) f.push(['cir', x(i), y(val), 3.6, (o.cores || {})[i] || 'a']); });
  const sm = saltoG(rotulos, (W - pl - pr) / n);
  rotulos.forEach((r, i) => { if ((i - n + 1) % sm === 0) f.push(['txt', x(i), H - 6, r, LETRA_G, 'mut', 'centro', false]); });
  return { w: W, h: H, formas: f };
};
function anelG(p, cor) {
  const raio = 26, esp = 7, c = raio + esp, f = [['anel', c, c, raio, esp, 100, 'linha']];
  if (p) f.push(['anel', c, c, raio, esp, Math.min(100, p), cor]);
  f.push(['txt', c, c + 5, pct(um1(p || 0)) + '%', 13, 'txt', 'centro', true]);
  return { w: 2 * c, h: 2 * c, formas: f };
}
const n1 = v => Math.round(v * 10) / 10;
// o lugar de um gráfico na página; o desenharGraficos o desenha na largura do cartão (o anel tem o tamanho dele)
const DESENHOS = new Map();
function svgG(desenho, rotulo, cls = '') {
  if (typeof desenho !== 'function') return svgDe(desenho, rotulo, cls);
  const k = 'g' + DESENHOS.size;
  DESENHOS.set(k, () => svgDe(desenho(Math.max(200, $(`[data-des="${k}"]`).clientWidth)), rotulo, cls));
  return `<div class="g-des" data-des="${k}"></div>`;
}
function svgDe(g, rotulo, cls = '') {
  const p = [];
  for (const s of g.formas) {
    const k = s[0];
    if (k === 'lin') p.push(`<line x1="${n1(s[1])}" y1="${n1(s[2])}" x2="${n1(s[3])}" y2="${n1(s[4])}" stroke="${corG(s[5])}" stroke-width="${s[6]}"${s[7] ? ' stroke-dasharray="5 4"' : ''}/>`);
    else if (k === 'txt') p.push(`<text x="${n1(s[1])}" y="${n1(s[2])}" font-size="${s[4]}" fill="${corG(s[5])}" text-anchor="${{ esquerda: 'start', centro: 'middle', direita: 'end' }[s[6]]}"${s[7] ? ' font-weight="700"' : ''}${s[8] ? ' stroke="var(--card)" stroke-width="4" stroke-linejoin="round" paint-order="stroke"' : ''}>${esc(String(s[3]))}</text>`);
    else if (k === 'ret') p.push(`<rect x="${n1(s[1])}" y="${n1(s[2])}" width="${n1(s[3])}" height="${n1(s[4])}" rx="${s[6]}" fill="${corG(s[5])}"${s[7] !== 1 ? ` opacity="${s[7]}"` : ''}/>`);
    else if (k === 'cam') p.push(`<polyline points="${s[1].map(([a, b]) => `${n1(a)},${n1(b)}`).join(' ')}" fill="none" stroke="${corG(s[2])}" stroke-width="${s[3]}" stroke-linejoin="round" stroke-linecap="round"/>`);
    else if (k === 'cir') p.push(`<circle cx="${n1(s[1])}" cy="${n1(s[2])}" r="${s[3]}" fill="${corG(s[4])}"/>`);
    else if (k === 'anel') {
      const [, cx, cy, r, e, pc, cor] = s, comp = 2 * Math.PI * r;
      p.push(`<circle cx="${cx}" cy="${cy}" r="${r}" fill="none" stroke="${corG(cor)}" stroke-width="${e}"${pc < 100 ? ` stroke-dasharray="${(comp * pc / 100).toFixed(2)} ${comp.toFixed(2)}" stroke-linecap="round" transform="rotate(-90 ${cx} ${cy})"` : ''}/>`);
    }
  }
  return `<svg class="g-svg${cls ? ' ' + cls : ''}" viewBox="0 0 ${g.w} ${Math.round(g.h)}" role="img" aria-label="${esc(rotulo)}">${p.join('')}</svg>`;
}
const legG = itens => `<div class="leg">${itens.map(([c, t]) => `<span><i class="sw-q" style="--kc:${c.endsWith('~') ? `color-mix(in srgb, ${corG(c.slice(0, -1))} 45%, transparent)` : corG(c)}"></i>${t}</span>`).join('')}</div>`;
const tomSinal = s => s === 'ruim' ? 'falta' : s === 'bom' ? 'bom' : '';
const corpoG = (sinal, texto, miolo, nota) => `<div class="graf-card g-novo">${texto ? `<p class="g-txt${sinal === 'ruim' || sinal === 'bom' ? ' ' + sinal : ''}">${esc(texto)}</p>` : ''}${miolo}</div>${nota ? `<p class="nota">${nota}</p>` : ''}`;
const vazioG = t => `<div class="vazio g-vazio">${t}</div>`;
// as seções novas dos Gráficos (a ordem do Relatório › Gráficos)
function secoesGraficos() {
  const g = dadosGraficos();
  const h = {};  // 1.172.0: um cartão por id (a Ordem dos cartões)
  const r = g.renda, ms = r.meses;
  h.renda = cxSec('renda', 'percent', 'Renda comprometida', corpoG(r.sinal, textoRenda(r), ms.filter(x => x.pct !== null).length < 2 ? vazioG('O gráfico aparece depois de 2 meses de renda.')
    : svgG(barrasG(ms.map(x => mesCurto(x.mes)), ms.map(x => x.renda > 0 ? [[x.fixos / x.renda * 100, 'fixos'], [x.parcelas / x.renda * 100, 'parcelas'], [x.assinaturas / x.renda * 100, 'assinaturas']] : []),
      { eixo: eixoPct, ref: [GF.renda, pctG(GF.renda), 'ruim'], topo: ms.map(x => x.pct !== null ? NF0.format(x.pct) + '%' : ''), destaque: ms.length - 1 }), 'Renda comprometida por mês')
      + legG([['fixos', 'Fixos'], ['parcelas', 'Parcelas'], ['assinaturas', 'Assinaturas']]),
  `Da renda de cada mês (menos os descontos na fonte). Vermelho: passou de ${pctG(GF.renda)} ou subiu ${GF.subidas} meses seguidos.`), tomSinal(r.sinal), false, 'g-');
  h.subiu = secaoSubiu(g.subiu, 'anterior');
  h.subiu3 = secaoSubiu(g.subiu, 'media');  // 1.174.0
  const s = g.sobra, ss = s.meses, seg = s.seguidos >= GF.seguidos ? ss.length - s.seguidos : ss.length, cores = {};
  ss.forEach((x, i) => { cores[i] = x.sobrou < 0 ? 'ruim' : i >= seg ? 'bom' : 'a'; });
  h.sobra = cxSec('sobra', 'wallet', 'Quanto sobrou', corpoG(s.sinal, textoSobra(s), ss.filter(x => x.pct !== null).length < 2 ? vazioG('O gráfico aparece depois de 2 meses fechados.')
    : svgG(linhaG(ss.map(x => mesCurto(x.mes)), ss.map(x => x.pct), { faixa: GF.meta, cores }), 'Quanto sobrou da renda por mês')
      + legG([['a', 'Da renda'], ['bom', `Meta: ${pctG(GF.meta[0])} a ${pctG(GF.meta[1])}`]]),
  'Os meses fechados: a renda menos os gastos (os aportes contam como sobra).'), tomSinal(s.sinal), false, 'g-');
  const hr = g.horas;
  if (hr) {
    const mh = hr.meses;
    h.horas = cxSec('horas', 'clock', 'Horas × previsão', corpoG(hr.sinal, textoHorasG(hr), svgG(barrasG(mh.map(x => mesCurto(x.mes)),
      mh.map(x => [[x.horas, 'a']].concat('previsao' in x ? [[Math.max(0, x.previsao - x.horas), 'a~']] : [])),
      { eixo: eixoH, ref: [hr.estimativa, fmtH(hr.estimativa) + ' h', 'mut'], topo: mh.map(x => fmtH('previsao' in x ? x.previsao : x.horas)), destaque: mh.length - 1 }), 'Horas por mês')
      + legG([['a', 'Horas'], ['a~', 'Previsão'], ['mut', 'Estimativa']]),
    `No mês de agora, a previsão pela média dos dias úteis. A hora vale ${brlG(hr.valor, 2)}.`), tomSinal(hr.sinal), false, 'g-');
  }
  const c = g.cartoes;
  if (c.cartoes.length) {
    const uso = (S.usoCartoes && S.usoCartoes.meses) || {};
    const miolo = c.cartoes.map(x => {
      const pts = Object.keys(uso).sort().filter(m => uso[m] && typeof uso[m][x.id] === 'number').slice(-GF.meses).map(m => [m, uso[m][x.id]]);
      const anel = x.pct !== null ? svgG(anelG(x.pct, x.pct > GF.cartao ? 'ruim' : 'a'), `${x.nome}: ${pct(x.pct)}% do limite`, 'g-anel') : '';
      return `<div class="g-cartao">${anel}<div class="g-cartao-t"><b>${esc(x.nome)}</b><span>${x.limite ? `${brlG(x.usado)} de ${brlG(x.limite)}` : 'Sem limite cadastrado'}</span></div></div>
        ${svgG(barrasG(x.faturas.map(f => mesCurto(f.mes)), x.faturas.map(f => [[Math.max(0, f.total), 'a']]), { H: 120, topo: x.faturas.map(f => f.total ? compacto(f.total) : ''), destaque: GF.mesesFatura - 2, tracejar: [GF.mesesFatura - 1] }), `Faturas de ${x.nome}`)}
        ${pts.length < 2 ? '' : svgG(linhaG(pts.map(([m]) => mesCurto(m)), pts.map(([, p]) => p), { H: 110, cores: Object.fromEntries(pts.map(([, p], i) => [i, p > GF.cartao ? 'ruim' : 'a'])) }), `Uso do limite de ${x.nome}`)}`;
    }).join('<div class="sep g-sep"></div>');
    h.cartoes = cxSec('cartoes', 'card', 'Cartões', corpoG(c.sinal, textoCartao(c) || 'Cadastre o limite em Bancos para ver o uso', miolo,
      `O limite usado: as compras ainda não pagas, as parcelas que vêm também. Vermelho: passou de ${pctG(GF.cartao)}.`), tomSinal(c.sinal), false, 'g-');
  }
  return h;
}
// O que mais subiu: contra o mês anterior ou contra a média de 3 meses (cada um até o mesmo dia). 1.174.0 (o dono, com o
// print do cartão com a escolha: "sem esse botão, deve ser dois cards, o que mais subiu no mês anterior e a média dos últimos
// 3 meses"): um cartão para cada comparação, cada um com o seu sinal (o subiu, contra o mês anterior; o subiu3, a média)
function secaoSubiu(s, campo) {
  const media = campo === 'media', dif = x => x.atual - x[campo];
  let rank = s.itens.filter(x => Math.abs(dif(x)) >= 0.5).sort((a, b) => dif(b) - dif(a) || (a.nome < b.nome ? -1 : a.nome > b.nome ? 1 : 0));
  if (rank.length > GF.ranking) { const manter = new Set(rank.slice().sort((a, b) => Math.abs(dif(b)) - Math.abs(dif(a))).slice(0, GF.ranking)); rank = rank.filter(x => manter.has(x)); }
  const mes = mesLongo(s.mes), n = s.itens.filter(x => subiuDe(x, campo)).length, sinal = n ? 'ruim' : s.itens.length ? 'bom' : 'neutro';
  const texto = n ? `${plural(n, 'categoria subiu', 'categorias subiram')}${n > 3 ? '. As 3 maiores' : ''}: ${textoSubiu(s, campo)}` : 'Nenhuma categoria subiu mais de R$ 20 e 10%';
  return cxSec(media ? 'subiu3' : 'subiu', 'trend', media ? 'O que mais subiu em 3 meses' : 'O que mais subiu no mês', corpoG(sinal, texto,
    rank.length ? svgG(divergenteG(rank, campo), 'Gastos por categoria contra ' + (media ? 'a média de 3 meses' : 'o mês anterior')) + legG([['ruim', 'Subiu'], ...(rank.some(x => dif(x) > 0 && !subiuDe(x, campo)) ? [['mut', 'Subiu pouco']] : []), ['bom', 'Caiu']])
      : vazioG(`Nenhuma mudança nos gastos de ${mes} até o dia ${s.dia}.`),
  `${maiuscula(mes)} até o dia ${s.dia}, contra ${media ? 'a média dos 3 meses antes' : 'o mês anterior'} até o mesmo dia. Pela data da compra. Vermelho: subiu pelo menos R$ 20 e 10%.`), tomSinal(sinal), false, 'g-');
}
// o uso do limite mês a mês (o /data/cartoes_uso.json que o servidor guarda)
function carregarUsoCartoes() {
  api.usoCartoes().then(r => { S.usoCartoes = r; if (maisTela() === 'graficos') render(); })
    .catch(e => { S.usoCartoes = { meses: {} }; if (e.semRede) quandoVoltar('usoCartoes', carregarUsoCartoes); });
}
// 1.166.0: em que gasto a categoria conta nos indicadores do CorrerIA (o indicador_de do graficos.py, pelo nome)
const IND_RE = {
  mercado: /\b(?:supermercados?|mercados?|hortifruti|sacolao|atacadao|atacadista|padaria|acougue|quitanda)\b/,
  farmacia: /\b(?:farmacias?|drogarias?|remedios?)\b/,
  combustivel: /\b(?:combustivel|combustiveis|gasolina|etanol|diesel|posto|abastecimento)\b/,
};
const IND_NOMES = [['', 'Automático'], ['mercado', 'Mercado'], ['farmacia', 'Farmácia'], ['combustivel', 'Combustível'], ['nenhum', 'Nenhum']];
const indicadorPeloNome = nome => { const t = semAcento(nome); return Object.keys(IND_RE).find(k => t && IND_RE[k].test(t)) || ''; };
const numG = (icone, nome, valor, sub = '', tom = '') => `<div class="g-num${tom ? ' ' + tom : ''}"><span class="g-num-ic" aria-hidden="true">${ic(icone)}</span><span class="g-num-n">${nome}</span><b>${valor}</b>${sub ? `<small>${sub}</small>` : ''}</div>`;
function telaGraficos() {
  if (S.cotacoes === undefined && !S.cotacoesPedido && !FALTA.has('cotacoes')) carregarCotacoes();
  const u = S.ui, d = S.d, temInv = d.investimentos.length > 0 || bensOn();
  const olho = `<button class="icbtn" data-a="olho" aria-label="${S.oculto ? 'Mostrar' : 'Esconder'} valores">${ic(S.oculto ? 'eyeOff' : 'eye')}</button>`;
  let html = cabecalho(MAIS_TELAS.graficos, olho, false, 'lateral');
  if (!temCaixa() && !d.investimentos.length) return html + `<div class="vazio">Os gráficos aparecem com o primeiro lançamento no Caixa ou o primeiro investimento.<div class="btns"><button class="btn nova" data-a="novo" ${attrsAdicionar()}>${ic('plus')}Adicionar</button></div></div>`;
  const serie = serieFluxo();
  CACHE.fluxo = serie;
  const [perNome, chipsPer] = periodosFluxo(true);
  const quem = QUEM_G.find(q => q[0] === u.filtro) || QUEM_G[0];
  const fil = (temCaixa() ? grupoFil('calendar', 'Período do caixa', chipsPer) : '') + (temInv ? grupoFil('user', 'De quem', segQuem(u.filtro, 'filtro')) : '');
  // 1.161.0 (o dono, com o print dos Gráficos: "abrir e fechar tudo acima dos filtros, que é o padrão dos outros apps"): a
  // linha fina do Abrir tudo antes do cartão do Filtros
  html += '<div class="dobrar-linha g-dobrar"><button type="button" class="dobrar-tudo" data-cabecas="#app .card.g-sec > .rot" data-escopo="#app" hidden></button></div>';
  html += `<div class="card alto-lista g-filtros">${filtrosHtml('graficos', [temCaixa() ? perNome : '', temInv ? quem[1] : ''].filter(Boolean).join(' · '), fil)}</div>`;
  return semBancoNemPessoa(() => {
    const g = temInv ? listaGraf() : [], bens = temInv && comBensG() ? S.bens.hoje || 0 : 0;
    const pat = g.reduce((s, i) => s + valorHoje(i), 0) + bens;
    const ym = compHoje(), r = resumoMes(ym), passado = passadoFluxo(serie);
    // o Resumo: um cartão por número, com o ícone e o nome em cima e o número embaixo
    let nums = '';
    const cm = temCaixa() ? caixaDoMes() : null;  // 1.168.0: o sinal e a frase do Saldo em caixa; 1.170.0: no Resumo também
    if (temCaixa()) {
      nums += numG('wallet', 'Saldo em caixa', brl(saldoCaixa(), 0), `No fim de ${MESES_LONGOS[+ym.slice(5) - 1]}: ${brl(saldoPrevisto(ym), 0)}${linhaCaixaNegativo(cm, 'g-num-neg')}`);
      nums += numG('minus', `Saiu em ${MESES_LONGOS[+ym.slice(5) - 1]}`, brl(r.saiu, 0), r.aSair ? `+ ${brl(r.aSair, 0)} a pagar` : '');
      const [nome, valor] = sobrou(passado.length ? passado.reduce((s, m) => s + m.net, 0) / passado.length : 0);
      if (passado.length) nums += numG('fluxo', `${nome} por mês`, valor, `Média de ${nomeMes(passado[0].ym, true)} a ${nomeMes(passado[passado.length - 1].ym, true)}`);
    }
    if (temInv) nums += numG('trend', quem[0] === 'terc' ? 'De terceiros' : 'Patrimônio', brl(pat, 0), `${plural(g.length, 'investimento', 'investimentos')}${bens ? ' e os bens da casa' : ''}`);
    const C = { resumo: cxSec('resumo', 'layers', 'Resumo', `<div class="g-nums">${nums}</div>`, '', false, 'g-') };  // 1.172.0: um por id
    if (temCaixa()) {
      // 1.166.0: primeiro os que levam a uma ação (com o sinal); O que mais subiu no lugar dos Gastos por categoria de um mês só
      Object.assign(C, secoesGraficos());
      C.fluxo = cxSec('fluxo', 'chart', 'Fluxo de caixa mensal', corpoFluxo(serie, false), '', false, 'g-');
      C.saldo = cxSec('saldo', 'wallet', 'Saldo em caixa', corpoSaldo(serie, cm), tomSinal(cm.sinal), false, 'g-');
    }
    if (temInv) {
      const sec = (id, icone, titulo, corpo, tom = '') => `<section class="card inv-sec g-sec" id="g-${id}"><div class="rot">${rotIc(icone, tom)}<span class="rot-t">${titulo}</span></div>${corpo}</section>`;
      if (!g.length && !comBensG()) C.evolucao = sec('evolucao', 'trend', 'Evolução do patrimônio', '<div class="vazio">Nada nesse filtro.</div>');
      else {
        // 1.168.0: «subiu ou caiu N% em 12 meses», do De quem escolhido, com o sinal (o Relatório: os seus)
        const v = fraseVariacao(g);
        C.evolucao = sec('evolucao', 'trend', 'Evolução do patrimônio', v.html + grafEvolucao(g), v.tom);  // 1.166.0: sem a Divisão (fica no Investimentos)
      }
    }
    if (S.cotacoes && S.cotacoes.tem && S.cotacoes.cota) {
      const b3Html = `<div class="g-cota-item"><div class="g-cota-nome"><b>Cotações da B3 (brapi.dev)</b><small>${S.cotacoes.papeis ? plural(S.cotacoes.papeis, 'investimento com código', 'investimentos com código') : 'Chave ativa'}</small></div>${cotaBrapiHtml(S.cotacoes.cota)}</div>`;
      C.cotas = `<section class="card inv-sec g-sec" id="g-cotas"><div class="rot">${rotIc('gauge')}<span class="rot-t">Cotas das integrações</span></div>${b3Html}</section>`;
    }
    const usoH = cardUsoIAG(S.uso);  // 1.185.0: o Uso da IA, só com custo neste mês
    if (usoH) C.uso_ia = usoH;
    return html + cartoesGraficos(C);
  });
}
/* 1.172.0 (o dono: «falei para você fazer a ordem dos cards igual do resolvia que fica direto na aba lá embaixo num botão
   ordem dos cards»; «Tem que ficar na aba no botão lá debaixo»; «No resolvia também opção de inativar um card»; «E em todos
   os apps onde fizemos a ordem dos cards também deve ter o botão voltar ao original, o mesmo do resolvia»): a Ordem dos
   cartões do ResolvIA 2.165.3 (o _renderOrderSheet). Os cartões na ordem de sempre, com o ícone e o nome da linha da janela;
   a ordem e os escondidos ficam nos ajustes (graficos_ordem, graficos_ocultos), os mesmos em todo aparelho. As contas são as
   do calc.py (cartoes_graficos, ordem_graficos, graficos_a_mostrar). */
const botaoOrdem = acao => `<button type="button" class="ordem-fim" data-a="${acao}">${ic('sliders-horizontal')}Ordem dos cartões</button>`;
const GRAF_CARTOES = [['resumo', 'layers', 'Resumo'], ['renda', 'percent', 'Renda comprometida'], ['subiu', 'trend', 'O que mais subiu no mês'],
  ['subiu3', 'trend', 'O que mais subiu em 3 meses'],
  ['sobra', 'wallet', 'Quanto sobrou'], ['horas', 'clock', 'Horas × previsão'], ['cartoes', 'card', 'Cartões'],
  ['fluxo', 'chart', 'Fluxo de caixa mensal'], ['saldo', 'wallet', 'Saldo em caixa'], ['evolucao', 'trend', 'Evolução do patrimônio'],
  ['cotas', 'gauge', 'Cotas das integrações'], ['uso_ia', 'ia', 'Uso da IA']];
const GRAF_IDS = GRAF_CARTOES.map(c => c[0]);
// 1.177.0 (o dono: «no agora do inventaria e gerencia, colocar ordem dos cards, igual tem no cronologia, resolvia»): os cartões
// do Agora que mudam de ordem, o calc.AGORA_CARTOES (o placar, o Procurar e o Resumo ficam fixos no alto); a ordem e os
// escondidos em agora_ordem e agora_ocultos, com as mesmas funções e a mesma janela (o ordCfg do InventarIA 1.193.0)
const AGORA_CARTOES = [['horas', 'clock', 'Horas do mês'], ['fim', 'trend', 'Fim do mês'], ['caixa', 'fluxo', 'Caixa do mês'],
  ['dicas', 'percent', 'Dicas de economia'], ['avisos', 'alert', 'Avisos']];
const AGORA_IDS = AGORA_CARTOES.map(c => c[0]);
let AGORA_VISTOS = [];
/* 1.199.0 (o dono: "RELATORIOS DEIXAR TER ORDEM DOS CARTÕES EM TODOS OS APPS"): os cartões de cada aba do Relatório, o
   calc.REL_CARTOES: os números (o Resumo), cada gráfico e cada lista. As três abas numa lista só (relatorio_ordem,
   relatorio_ocultos); a janela mostra e muda os da aba aberta, e a página e o PDF, feitos no servidor, seguem a mesma ordem */
const REL_CARTOES = {
  patrimonio: [['p_resumo', 'layers', 'Resumo'], ['dinheiro', 'trend', 'Seu dinheiro'], ['bens', 'sofa', 'Bens'], ['terceiros', 'user', 'De terceiros'], ['bancos', 'bank', 'Por banco']],
  graficos: [['g_resumo', 'layers', 'Resumo'], ...GRAF_CARTOES.filter(([id]) => !['resumo', 'cotas', 'uso_ia'].includes(id)), ['apontamento', 'clock', 'Apontamento de horas']],
  ob: [['o_resumo', 'layers', 'Resumo'], ['beneficios', 'gift', 'Benefícios'], ['milhas', 'plane', 'Milhas'], ['metas', 'trend', 'Para ganhar mais'], ['pos', 'percent', 'Pós-fixado'],
    ['pre', 'calendar', 'Prefixado'], ['ipca', 'trend', 'IPCA+'], ['promos', 'percent', 'Assinaturas em promoção'], ['dicas', 'wallet', 'Dicas de economia']],
};
const REL_IDS = Object.values(REL_CARTOES).flat().map(c => c[0]);
function ordRel() {
  const R = { patrimonio: REL, graficos: REL_GR, ob: REL_OB }[relAba()], meus = REL_CARTOES[relAba()];
  // o cartão dos bens com o nome que ele tem no relatório
  const cartoes = R.escolhas && R.escolhas.imoveis ? meus.map(c => (c[0] === 'bens' ? ['bens', 'sofa', 'Bens e imóveis'] : c)) : meus;
  return { cartoes, ids: REL_IDS, meus: meus.map(c => c[0]), vistos: cartoesRel(R), ordem: 'relatorio_ordem', ocultos: 'relatorio_ocultos',
    nota: 'A ordem desta aba e quais cartões aparecem, na tela e no PDF, para todos da casa.' };
}
// meus: os que o Voltar à ordem de sempre põe no lugar (os da aba aberta do Relatório; no Agora e nos Gráficos, todos)
const ordCfg = q => q === 'relatorio' ? ordRel() : q === 'agora'
  ? { cartoes: AGORA_CARTOES, ids: AGORA_IDS, meus: AGORA_IDS, vistos: AGORA_VISTOS, ordem: 'agora_ordem', ocultos: 'agora_ocultos', nota: 'A ordem do Agora e quais cartões aparecem, para todos da casa.' }
  : { cartoes: GRAF_CARTOES, ids: GRAF_IDS, meus: GRAF_IDS, vistos: GRAF_VISTOS, ordem: 'graficos_ordem', ocultos: 'graficos_ocultos', nota: 'A ordem dos Gráficos e quais cartões aparecem, para todos da casa.' };
// os ids guardados que existem, sem repetir (um desconhecido sai)
const cartoesGraf = (lista, todos = GRAF_IDS) => Array.isArray(lista) ? lista.filter((id, i, a) => todos.includes(id) && a.indexOf(id) === i) : [];
// a ordem guardada primeiro; um cartão que ela não tem (um novo) vai para o fim
function ordemGraficos(salva, todos = GRAF_IDS) {
  const fica = cartoesGraf(salva, todos);
  return fica.concat(todos.filter(id => !fica.includes(id)));
}
// na ordem da casa, sem os escondidos (um novo entra ligado)
function graficosAMostrar(aj, todos = GRAF_IDS) {
  const oc = new Set(cartoesGraf(aj && aj.graficos_ocultos, todos));
  return ordemGraficos(aj && aj.graficos_ordem, todos).filter(id => !oc.has(id));
}
// o cartão solto no lugar de outro, na ordem inteira (os que não estão na janela não saem do lugar)
function moverGrafico(ordem, id, para) {
  const ids = ordem.slice(), i = ids.indexOf(id), j = ids.indexOf(para);
  if (i < 0 || j < 0 || i === j) return ids;
  ids.splice(i, 1);
  ids.splice(j, 0, id);
  return ids;
}
// A aba: os cartões na Ordem dos cartões, sem os escondidos; um cartão sem nada para mostrar segue a regra dele (C não o
// tem). O Resumo vai na largura toda e os outros em linhas de dois: um grupo antes e outro depois do Resumo, quando ele não
// vem primeiro. 1.174.0 (o dono, com o print dos Gráficos: "cards desalinahdos, considerar igual dos outors apps"): sem o
// mosaico; na .g-pares, como o .g-grid do ResolvIA, os dois de uma linha com a altura do maior
// No fim da aba, o botão da Ordem dos cartões (o .now-order do ResolvIA). GRAF_VISTOS: os que a aba tem, para a janela.
let GRAF_VISTOS = [];
function cartoesGraficos(C) {
  GRAF_VISTOS = ordemGraficos(S.d.ajustes.graficos_ordem).filter(id => C[id]);
  let h = '', mos = '';
  const fecha = () => { if (mos) h += `<div class="g-pares g-cartoes">${mos}</div>`; mos = ''; };
  for (const id of graficosAMostrar(S.d.ajustes).filter(x => C[x])) {
    if (id === 'resumo' || id === 'uso_ia') { fecha(); h += C[id]; } else mos += C[id];  // 1.185.0: o Uso da IA também na largura toda
  }
  fecha();
  return (h || '<div class="vazio">Todos os cartões estão escondidos. Mostre algum em Ordem dos cartões.</div>')
    + botaoOrdem('graf-ordem');
}
// A janela: a frase do ResolvIA, uma linha por cartão (o ícone, o nome, a alça e a chave Mostrar; o desligado fica apagado)
// e, sempre no fim, o Voltar à ordem de sempre (na ordem de sempre, desativado); ele volta só a ordem
// 1.177.0: q = 'agora', a do Agora (o ordCfg); a lista leva o q (data-q), para a chave, a alça e o Voltar à ordem de sempre
// 1.199.0: q = 'relatorio', a da aba aberta do Relatório; o Voltar à ordem de sempre no pé da janela, sempre à vista
function abrirOrdemGraficos(q = 'graficos') {
  abrirFolha(() => {
    const cfg = ordCfg(q), aj = S.d.ajustes, ordem = ordemGraficos(aj[cfg.ordem], cfg.ids), oc = new Set(cartoesGraf(aj[cfg.ocultos], cfg.ids));
    const vistos = ordem.filter(id => cfg.vistos.includes(id));
    const linhas = vistos.map(id => {
      const [, icone, nome] = cfg.cartoes.find(c => c[0] === id), off = oc.has(id);
      return `<li class="ord-linha${off ? ' off' : ''}" data-cartao="${id}"><span class="mais-ic" aria-hidden="true">${ic(icone)}</span><b class="ord-nome">${nome}</b>`
        + (vistos.length > 1 ? `<button type="button" class="icbtn grip" data-arrasta="graf" tabindex="-1" aria-label="Arrastar ${nome}" title="Arrastar para mudar a ordem">${ic('grip-vertical')}</button>` : '')
        + `<button type="button" class="sw${off ? '' : ' on'}" data-a="graf-mostrar" data-v="${id}" data-q="${q}" role="switch" aria-checked="${!off}" aria-label="Mostrar ${nome}"></button></li>`;
    }).join('');
    return { titulo: 'Ordem dos cartões', icone: 'grip-vertical',
      corpo: `<p class="da-intro ord-nota">${cfg.nota}</p><ol class="ord-lista" data-q="${q}">${linhas}</ol>`,
      pe: `<button type="button" class="btn out ord-voltar" data-a="graf-ordem-voltar" data-q="${q}"${ordem.filter(id => cfg.meus.includes(id)).join() === cfg.meus.join() ? ' disabled' : ''}>${ic('rotate-ccw')}Voltar à ordem de sempre</button>` };
  });
}
function mostrarGrafico(id, q = 'graficos') {
  const cfg = ordCfg(q);
  if (!cfg.ids.includes(id)) return;
  persistir(d => {
    const oc = cartoesGraf(d.ajustes[cfg.ocultos], cfg.ids);
    d.ajustes[cfg.ocultos] = oc.includes(id) ? oc.filter(x => x !== id) : oc.concat(id);
  });
}
function soltarGrafico(id, para, q = 'graficos') {
  const cfg = ordCfg(q);
  persistir(d => {
    const nova = moverGrafico(ordemGraficos(d.ajustes[cfg.ordem], cfg.ids), id, para);
    d.ajustes[cfg.ordem] = nova.join() === cfg.ids.join() ? [] : nova;
  });
}
// só a ordem (o escondido continua escondido) e só a da janela: no Relatório, as outras duas abas ficam como estão
function voltarOrdem(q) {
  const cfg = ordCfg(q);
  persistir(d => {
    let k = 0;
    const nova = ordemGraficos(d.ajustes[cfg.ordem], cfg.ids).map(id => (cfg.meus.includes(id) ? cfg.meus[k++] : id));
    d.ajustes[cfg.ordem] = nova.join() === cfg.ids.join() ? [] : nova;
  });
}
/* O PADROES.md, «Mudar a ordem é arrastar e soltar»: a alça (o .grip com o data-arrasta) leva a linha, as outras abrem espaço
   e o soltar grava a ordem nova. Pelo ponteiro (o dedo e o mouse), como o _cardDragStart do ResolvIA. */
function arrastarLinha(ev, grip) {
  const linha = grip.closest('[data-cartao]');
  if (!linha || ev.button > 0) return;
  const linhas = [...linha.parentElement.children].filter(x => x.hasAttribute('data-cartao'));
  const de = linhas.indexOf(linha);
  if (linhas.length < 2) return;
  ev.preventDefault();
  const rects = linhas.map(r => r.getBoundingClientRect()), meios = rects.map(r => r.top + r.height / 2);
  const st = { y: ev.clientY, alvo: de };
  try { grip.setPointerCapture(ev.pointerId); } catch (e) { /* sem captura */ }
  linha.classList.add('arrastando');
  linhas.forEach((r, i) => i !== de && r.classList.add('abrindo'));
  const mover = e => {
    const dy = e.clientY - st.y;
    linha.style.transform = `translateY(${dy}px)`;
    let t = 0;
    for (let i = 0; i < linhas.length; i++) if (i !== de && meios[i] < meios[de] + dy) t++;
    st.alvo = t;
    linhas.forEach((r, i) => {
      if (i === de) return;
      const vai = de < t && i > de && i <= t ? -1 : t < de && i >= t && i < de ? 1 : 0;
      r.style.transform = vai ? `translateY(${rects[i + vai].top - rects[i].top}px)` : '';
    });
  };
  const fim = () => {
    grip.removeEventListener('pointermove', mover); grip.removeEventListener('pointerup', fim); grip.removeEventListener('pointercancel', fim);
    linhas.forEach(r => { r.style.transform = ''; r.classList.remove('arrastando', 'abrindo'); });
    if (st.alvo !== de) soltarGrafico(linha.dataset.cartao, linhas[st.alvo].dataset.cartao, linha.parentElement.dataset.q);
  };
  grip.addEventListener('pointermove', mover); grip.addEventListener('pointerup', fim); grip.addEventListener('pointercancel', fim);
}
document.addEventListener('pointerdown', ev => { const g = ev.target.closest && ev.target.closest('.grip[data-arrasta]'); if (g) arrastarLinha(ev, g); });
// no computador, os cartões em duas colunas, em mosaico (o mosaico() do InventarIA): cada um na coluna mais curta, sem buraco
// embaixo de um baixo; no fim, o último de cada coluna estica até o mais comprido. As linhas da grade têm 2 px e cada cartão
// ocupa as linhas da altura dele. 1.160.0 (o dono: "amei a ideia de duas colunas nas config. faz em TODOS os apps na
// config."): as Configurações (cada aba e os cartões de todas na busca) em duas colunas; 1.160.1 (o dono: "deixar os cards
// sempre alinhados igual fizemos no ronda… eles sempre 'encerram' junto"): sem o mosaico, na .g-pares, em linhas de dois (o
// CSS: os dois de uma linha com a altura do maior); aqui só o .mos-um, o cartão que a busca deixou sozinho na largura toda
// 1.174.0: os Gráficos também na .g-pares (saiu o mosaico)
function mosaicoG() {
  document.querySelectorAll('#app .g-pares').forEach(g => g.classList.toggle('mos-um', [...g.children].filter(c => !c.hidden).length < 2));
}

/* --------- categorias */
// 1.156.0 (o dono, com o print do Categorias: "gastos e recebimento deixa visivel sempre, tira essa opção e deixa em cards"):
// os Gastos e os Recebimentos por categoria, cada um no seu cartão, os dois sempre à vista (saiu a escolha do tipo), com o
// Abrir tudo e o Fechar tudo dos dois
// 1.174.0 (o dono, com o print dos períodos do Fluxo: "na aba caixa nas categorias ter algo assim também, melhor que aquele
// de data, o padrão neste caso deve ser Mês atual"): o período em botões no Filtros, como o do Fluxo, no lugar do mês do
// alto (o navMes): o Mês atual (de início), o Mês passado, os 12 meses até este (com ele) e o Outro, um mês escolhido na
// grade dos meses (abrirMesCat). Quatro, como no Fluxo: com cinco, no celular, o «Mês passado» quebrava no meio
const CAT_PER = [['mes', 'Mês atual'], ['passado', 'Mês passado'], ['12', '12 meses'], ['outro', 'Outro']];
const ymOk = v => /^\d{4}-(0[1-9]|1[0-2])$/.test(v || '');
function periodoCat() {
  const a = compHoje(), p = S.ui.catPer;
  if (p === 'passado') return [addYm(a, -1), addYm(a, -1)];
  if (p === '12') return [addYm(a, -11), a];
  if (p === 'outro' && ymOk(S.ui.catMes)) return [S.ui.catMes, S.ui.catMes];
  return [a, a];
}
function caixaCategorias() {
  const [de, ate] = periodoCat(), p = CAT_PER.some(([k]) => k === S.ui.catPer) && (S.ui.catPer !== 'outro' || ymOk(S.ui.catMes)) ? S.ui.catPer : 'mes';
  const rot = k => k === 'outro' && p === 'outro' ? maiuscula(nomeMes(de)) : CAT_PER.find(x => x[0] === k)[1];
  const chips = `<div class="chips c4">${CAT_PER.map(([k]) => `<button class="chip${p === k ? ' on' : ''}" data-a="cat-per" data-v="${k}"${k === 'outro' ? ' aria-label="Outro mês"' : ''}>${ic(k === 'outro' ? 'edit' : 'calendar', 'ic-s')}${rot(k)}</button>`).join('')}</div>`;
  return '<div class="dobrar-linha cx-dobrar"><button type="button" class="dobrar-tudo" data-cabecas=".card.cx-sec > .rot" data-escopo="#app" hidden></button></div>'
    + `<div class="card alto-lista per-card">${filtrosHtml('categorias', rot(p), chips)}</div>`
    + cxCategoriasTipo(de, 'despesa', 'cx-', ate) + cxCategoriasTipo(de, 'receita', 'cx-', ate);
}
// o Outro: o ano com os 12 meses (os nomes do campo de data, o .cal-meses); o toque num mês fica com ele
let CAT_ANO = 0;
function abrirMesCat() {
  CAT_ANO = +(ymOk(S.ui.catMes) && S.ui.catPer === 'outro' ? S.ui.catMes : compHoje()).slice(0, 4);
  abrirFolha(() => {
    const y = CAT_ANO, on = S.ui.catPer === 'outro' && ymOk(S.ui.catMes) ? S.ui.catMes : '', hj = compHoje();
    const nav = (n, txt) => `<button type="button" class="icbtn cal-nav" data-a="cat-ano" data-v="${n}" aria-label="${txt}">${ic(n < 0 ? 'chevL' : 'chev')}</button>`;
    return { titulo: 'Escolher o mês', icone: 'calendar',
      corpo: `<div class="cal" role="group" aria-label="Escolher o mês"><div class="cal-cab">${nav(-1, 'Ano anterior')}<span class="cal-tit">${y}</span>${nav(1, 'Próximo ano')}</div>
        <div class="cal-meses">${MESES.map((t, k) => { const ym = `${y}-${String(k + 1).padStart(2, '0')}`;
          return `<button type="button" class="cal-m${ym === on ? ' on' : ''}${ym === hj ? ' hoje' : ''}" data-a="cat-mes" data-v="${ym}" aria-pressed="${ym === on}" aria-label="${MESES_LONGOS[k]} de ${y}">${t}</button>`; }).join('')}</div></div>` };
  });
}
function cxCategoriasTipo(ym, tipo, pre = 'cx-', ate = ym) {
  const u = S.ui, gasto = tipo === 'despesa';
  const id = gasto ? 'por-categoria' : 'por-recebimento', titulo = gasto ? 'Gastos por categoria' : 'Recebimentos por categoria';
  const agrupar = lista => {
    const m = new Map();
    for (const l of lista) {
      if (l.ajuste || l.tipo !== tipo) continue;
      const k = l.categoria || '-';
      const g = m.get(k) || { k, v: 0, n: 0 };
      g.v += +l.valor || 0; g.n++;
      m.set(k, g);
    }
    return m;
  };
  // 1.174.0: de um mês (ym) até outro (ate); com vários, a soma deles e quanto dá por mês, sem a média dos 3 meses antes
  const meses = [];
  for (let m = ym; m <= ate; m = addYm(m, 1)) meses.push(m);
  const mesL = m => MESES_LONGOS[+m.slice(5) - 1], um = meses.length === 1;
  const quando = um ? `em ${mesL(ym)}` : ym.slice(0, 4) === ate.slice(0, 4) ? `de ${mesL(ym)} a ${mesL(ate)}` : `de ${nomeMes(ym, true)} a ${nomeMes(ate, true)}`;
  const atual = agrupar(meses.flatMap(m => lancamentosCompetencia(m)));
  const ant = um ? [1, 2, 3].map(k => agrupar(lancamentosCompetencia(addYm(ym, -k)))) : [];
  let gs = [...atual.values()].sort((a, b) => b.v - a.v);
  const total = gs.reduce((s, g) => s + g.v, 0);
  if (!gs.length) return cxSec(id, 'chart-column', titulo, `<div class="vazio">Nenhum ${gasto ? 'gasto' : 'recebimento'} ${quando}.</div>`, '', false, pre);
  if (gs.length > 8) {
    const resto = gs.slice(7);
    gs = gs.slice(0, 7).concat([{ k: '_outras', v: resto.reduce((s, g) => s + g.v, 0), n: resto.reduce((s, g) => s + g.n, 0), outras: resto.length }]);
  }
  const chave = g => `${tipo}:${g.k}`, sel = gs.find(g => chave(g) === u.cxSel);
  const nome = g => g.k === '_outras' ? `Outras (${g.outras})` : g.k === '-' ? 'Sem categoria' : (catDe(g.k)?.nome || 'Sem categoria');
  const cor = g => g.k === '_outras' || g.k === '-' ? 'var(--c0)' : (corOk(catDe(g.k)?.cor) || 'var(--c0)');
  return cxSec(id, 'chart-column', titulo, `<div class="graf-card">
    <div class="stat-duo no-graf"><div><span>${gasto ? 'Gastos' : 'Recebimentos'} ${quando}</span><b>${brl(total, 0)}</b></div>
      ${um ? `<div><span>Média dos 3 meses antes</span><b>${brl(ant.reduce((s, m) => s + [...m.values()].reduce((a, g) => a + g.v, 0), 0) / 3, 0)}</b></div>`
        : `<div><span>Por mês</span><b>${brl(total / meses.length, 0)}</b></div>`}</div>
    <div class="pilha-cap">${sel ? `<b>${esc(nome(sel))}</b> · ${brl(sel.v, 0)} · ${pct1(sel.v / total * 100)}%` : ''}</div>
    <div class="pilha" role="img" aria-label="Divisão por categoria">${gs.map(g => `<i data-a="cx-sel" data-t="${tipo}" data-v="${esc(g.k)}" style="--c:${cor(g)};flex:${g.v / total} 1 0"></i>`).join('')}</div>
    <div class="comps">${gs.map(g => {
      const media = g.k === '_outras' || !um ? null : ant.reduce((s, m) => s + (m.get(g.k)?.v || 0), 0) / 3;
      const dif = media ? (g.v - media) / media * 100 : null;
      return `<div class="comp${u.cxSel === chave(g) ? ' on' : ''}" data-a="cx-sel" data-t="${tipo}" data-v="${esc(g.k)}" style="--c:${cor(g)}">
        <span class="sq"></span><div class="nm"><b>${esc(nome(g))}</b><span class="sub">${plural(g.n, 'lançamento', 'lançamentos')}${media ? ` · média ${brl(media, 0)}` : !um ? ` · ${brl(g.v / meses.length, 0)} por mês` : ''}</span></div>
        <div class="vl">${brl(g.v, 0)}<small>${pct1(g.v / total * 100)}%${dif != null && Math.abs(dif) >= 10 ? ` · ${dif > 0 ? '▲' : '▼'} ${pct(Math.round(Math.abs(dif)))}%` : ''}</small></div>
        <div class="barra"><i style="width:${(g.v / gs[0].v * 100).toFixed(1)}%"></i></div></div>`;
    }).join('')}</div></div>
    ${gasto ? '<p class="nota">Pela data da compra.</p>' : ''}`, '', false, pre);
}

/* ------------------------------------------------------------------ Caixa: formulários */
const round2 = v => Math.round((+v || 0) * 100) / 100;
function ultimaConta(tipo) {
  const l = S.d.lancamentos.filter(x => x.tipo === tipo && x.conta && !x.ajuste && !ehEstorno(x)).sort((a, b) => a.data < b.data ? 1 : -1)[0];
  if (l) return { conta: l.conta, cartao: !!l.cartao };
  const c = contas().find(x => tipo === 'despesa' && x.cartao) || contas()[0];
  return { conta: c?.id || '', cartao: false };
}

// aberta de dentro de outra janela (Apagar fixo do formulário, por exemplo), fica por cima dela: Cancelar, X e Voltar voltam
// para a de baixo; escolher uma opção fecha todas e faz
function escolher({ titulo, texto, opcoes }) {
  abrirFolha(() => ({
    titulo,
    corpo: `<p class="conf-txt">${texto}</p>`,
    pe: `<div class="pe-col">${opcoes.map((o, i) => `<button class="btn${o.perigo ? ' perigo' : o.pri ? ' pri' : ''}" data-a="escolha" data-v="${i}">${ic(o.icone || (o.perigo ? 'trash' : o.pri ? 'check' : 'chev'), 'ic-s')}${o.rotulo}</button>`).join('')}
      <button class="btn" data-a="fechar">${ic('x')}Cancelar</button></div>`,
  }), null, !!FOLHA);
  FOLHA.opcoes = opcoes;
}

// 1.174.0 (o dono: "lá no de cima poder escolher se quer cadastrar beneficio ou oportunidade"): o Adicionar de Mais ›
// Benefícios, no lugar do Novo benefício e do Nova oportunidade do fim dos cartões
function abrirEscolhaBen() {
  abrirFolha(() => ({
    titulo: 'Adicionar',
    corpo: `<div class="escolhas">
      <button class="op" data-a="ben-novo"><span class="op-ic ok">${ic('gift')}</span><span class="op-t"><b>Benefício</b><span>Crédito, vantagem, seguro ou milhas de um plano, conta ou cartão</span></span>${ic('chev', 'chev')}</button>
      <button class="op" data-a="meta-nova"><span class="op-ic neutro">${ic('trend')}</span><span class="op-t"><b>Oportunidade</b><span>O que falta para ganhar mais: investindo, gastando ou mudando de plano</span></span>${ic('chev', 'chev')}</button>
    </div>`,
  }));
}
function abrirEscolhaNovo() {
  abrirFolha(() => ({
    titulo: 'Adicionar',
    corpo: `<div class="escolhas">
      <button class="op" data-a="lanc-novo" data-v="despesa"><span class="op-ic alerta">${ic('minus')}</span><span class="op-t"><b>Despesa</b><span>Conta, compra, gasto fixo ou parcelado</span></span>${ic('chev', 'chev')}</button>
      <button class="op" data-a="lanc-novo" data-v="receita"><span class="op-ic ok">${ic('plus')}</span><span class="op-t"><b>Recebimento</b><span>Salário, freelance, pix recebido</span></span>${ic('chev', 'chev')}</button>
      ${estadoHoras().pronto ? `<button class="op" data-a="horas-nova"><span class="op-ic ok">${ic('clock')}</span><span class="op-t"><b>Horas trabalhadas</b><span>As horas de um dia, para o salário por hora</span></span>${ic('chev', 'chev')}</button>` : ''}
      <button class="op" data-a="aporte-novo"><span class="op-ic apo">${ic('wallet')}</span><span class="op-t"><b>Aporte</b><span>Compromisso de aplicar nos seus investimentos</span></span>${ic('chev', 'chev')}</button>
      <button class="op" data-a="ia" data-v="caixa"><span class="op-ic">${ic('ia')}</span><span class="op-t"><b>Ler com IA</b><span>Fatura em PDF, print, foto de papel ou texto do WhatsApp</span></span>${ic('chev', 'chev')}</button>
      <button class="op" data-a="extrato"><span class="op-ic neutro">${ic('sheet')}</span><span class="op-t"><b>Trazer o extrato</b><span>O arquivo OFX ou CSV que o banco deixa baixar</span></span>${ic('chev', 'chev')}</button>
      <button class="op" data-a="novo-inv"><span class="op-ic neutro">${ic('wallet')}</span><span class="op-t"><b>Investimento</b><span>CDB, Tesouro, poupança, ações</span></span>${ic('chev', 'chev')}</button>
      ${S.d.investimentos.length ? `<button class="op" data-a="ia-saldos" data-v=""><span class="op-ic">${ic('ia')}</span><span class="op-t"><b>Atualizar investimentos</b><span>Lista com o valor de agora de cada investimento; a IA calcula os aportes</span></span>${ic('chev', 'chev')}</button>` : ''}
      <button class="op" data-a="ben-novo"><span class="op-ic ok">${ic('gift')}</span><span class="op-t"><b>Benefício</b><span>Crédito, vantagem, seguro ou milhas de um plano, conta ou cartão</span></span>${ic('chev', 'chev')}</button>
      <button class="op" data-a="meta-nova"><span class="op-ic neutro">${ic('trend')}</span><span class="op-t"><b>Oportunidade</b><span>O que falta para ganhar mais: investindo, gastando ou mudando de plano</span></span>${ic('chev', 'chev')}</button>
    </div>`,
  }));
}

/* ------------------------------------------------------------------ Salário por hora */
// 1.150.0 (o dono: "criar um recurso de poder definir que o recebimento é por hora corrida, então eu vou ter um fixo que é
// salário, nas configs (bem parecido com o que fizemos na parte da luz) eu vou indicar quanto ganho por hora. E conforme eu
// for aumentando as horas, o valor do salário vai aumentando automaticamente"; "fazer isso ser ativado via parâmetro, eu
// poder associar a qual fixo se refere a este processo, a estimativa de horas padrão do mês, exemplo 200 horas"; "a projeção
// financeira deve levar em médias as horas em dias úteis"): as mesmas contas do horas.py (estado, aplicar), que o servidor
// também faz ao gravar. As horas de um mês viram o salário do mês seguinte (as de dezembro, o que entra em 10/1); no mês de
// agora, a previsão é a média por dia útil já passado vezes os dias úteis do mês (sábado, domingo e feriados fora); sem horas, a
// estimativa. O salário fica com o valor das horas enquanto não é recebido (horaTravada, como a conta de luz).
const HORAS_EST = 160, HORAS_MAX = 744, HORAS_OBS_RE = /(?:^| · )?Horas: .*$/;
function horasDe(v) {
  if (v == null || typeof v === 'boolean') return null;
  let n;
  if (typeof v === 'number') n = v;
  else {
    const t = String(v).trim().toLowerCase().replace(/\s/g, ''), m = /^(\d{1,3})(?:h|:)(\d{1,2})?(?:min|m)?$/.exec(t);
    if (m) { const mi = +(m[2] || 0); if (mi >= 60) return null; n = +m[1] + mi / 60; } else n = parseNum(t);
  }
  if (!Number.isFinite(n)) return null;
  n = round2(n);
  return n > 0 && n <= HORAS_MAX ? n : null;
}
// «7,5», «172» (uma casa, sem o «,0»): o mesmo do fmt_h do horas.py
const fmtH = h => { const t = (Math.floor(round2(h) * 10 + 0.5) / 10).toFixed(1).replace('.', ','); return t.endsWith(',0') ? t.slice(0, -2) : t; };
// 1.192.0: as horas de uma linha como foram lançadas («9,25»: 7:30 às 17:30 com 45 min de pausa); o mesmo do fmt_lance do horas.py
const horasTxt = h => String(round2(h)).replace('.', ',');
const nomeMesH = ym => MESES_LONGOS[+ym.slice(5, 7) - 1];
const diasUteisTxt = n => `${n} ${n === 1 ? 'dia útil' : 'dias úteis'}`;
function horasCfg(d = S.d) {
  const a = d.ajustes, e = a.hora_mes;
  return { ligado: a.hora_on === true, fixo: String(a.hora_fixo || ''), valor: +a.hora_valor || 0, estimativa: e == null || e === '' || !Number.isFinite(+e) ? HORAS_EST : +e };
}
const listaHoras = (d = S.d) => (d.horas || []).filter(x => x && typeof x === 'object');
function horasDoMes(ym, d = S.d) { let s = 0; for (const x of listaHoras(d)) if (String(x.data || '').slice(0, 7) === ym) s += +x.horas || 0; return round2(s); }
function uteisAte(a, m, ate) { let n = 0; for (let dia = 1; dia <= ate; dia++) if (diaUtil(iso(new Date(a, m - 1, dia)))) n++; return n; }
function fixoHoras(d, c) { return d.recorrencias.find(r => r.id === c.fixo && r.tipo === 'receita') || null; }
function entraHoras(d, r, ym) {
  const x = d.lancamentos.find(l => l.recorrencia === r.id && l.competencia === ym && !l.pulado);
  return x && pData(x.data) ? String(x.data).slice(0, 10) : dataFixo(r, ym);
}
function estadoHoras(d = S.d, h = hoje()) {
  const c = horasCfg(d), r = fixoHoras(d, c), ym = iso(h).slice(0, 7), a = h.getFullYear(), m = h.getMonth() + 1;
  const total = uteisAte(a, m, new Date(a, m, 0).getDate()), feitas = horasDoMes(ym, d);
  const hojeTem = listaHoras(d).some(x => String(x.data || '') === iso(h));
  const passados = uteisAte(a, m, h.getDate() - 1) + (diaUtil(iso(h)) && hojeTem ? 1 : 0);
  let media = 0, previsao, fonte = 'estimativa';
  if (feitas > 0 && passados > 0) { media = round2(feitas / passados); previsao = round2(Math.max(feitas, feitas / passados * total)); fonte = 'media'; }
  else previsao = round2(Math.max(feitas, c.estimativa));
  const ant = addYm(ym, -1), hAnt = horasDoMes(ant, d), para = addYm(ym, 1);
  return Object.assign({}, c, { mes: ym, horas: feitas, uteis: passados, uteis_mes: total, media, previsao, fonte,
    fixo_nome: r ? String(r.descricao || '') : '', pronto: !!(c.ligado && r && c.valor > 0), para, entra: r ? entraHoras(d, r, para) : '',
    atual: round2(feitas * c.valor), projetado: round2(previsao * c.valor), anterior: { mes: ant, horas: hAnt, valor: round2(hAnt * c.valor) } });
}
function obsPrevisaoHoras(e) {
  const m = nomeMesH(e.mes);
  if (e.fonte === 'media') return `Horas: ${m}, ${fmtH(e.horas)} h em ${diasUteisTxt(e.uteis)} (${fmtH(e.media)} h por dia) · previsão de ${fmtH(e.previsao)} h em ${diasUteisTxt(e.uteis_mes)}`;
  if (e.horas > 0) return `Horas: ${m}, ${fmtH(e.horas)} h até agora · previsão de ${fmtH(e.previsao)} h pela estimativa`;
  return `Horas: ${m}, previsão de ${fmtH(e.previsao)} h pela estimativa`;
}
const obsFinalHoras = (ym, h) => `Horas: ${nomeMesH(ym)}, ${fmtH(h)} h`;
// põe as horas no salário: o deste mês (as do mês passado) e o do mês seguinte (a previsão), enquanto não forem recebidos;
// e o valor padrão do fixo, a estimativa vezes a hora (os meses mais à frente). true se mudou.
function aplicarHoras(d, h = hoje()) {
  const e = estadoHoras(d, h);
  if (!e.pronto) return false;
  const r = fixoHoras(d, e), alvos = [];
  if (e.anterior.horas > 0) alvos.push([e.mes, e.anterior.horas, obsFinalHoras(e.anterior.mes, e.anterior.horas)]);
  alvos.push([e.para, e.previsao, obsPrevisaoHoras(e)]);
  let mudou = false;
  for (const [ym, hh, obs] of alvos) {
    if (!ativaEm(r, ym)) continue;
    let x = d.lancamentos.find(l => l.recorrencia === r.id && l.competencia === ym);
    if (x && (x.pago || x.pulado)) continue;
    if (!x) { x = materializar(ocorrencia(r, ym)); d.lancamentos.push(x); mudou = true; }
    const valor = round2(hh * e.valor), resto = String(x.obs || '').replace(HORAS_OBS_RE, '').replace(/^[ ·]+|[ ·]+$/g, '');
    const novoObs = (resto ? resto + ' · ' : '') + obs;
    if (x.valor !== valor || x.obs !== novoObs) { x.valor = valor; x.obs = novoObs; mudou = true; }
  }
  const padrao = round2(e.estimativa * e.valor);
  if (padrao > 0 && (+r.valor || 0) !== padrao) { r.valor = padrao; mudou = true; }
  return mudou;
}
// o mês ainda não recebido do fixo do salário por hora: o valor vem das horas (como a conta de luz, luzTravada)
// (deste mês em diante: um mês passado ainda não recebido fica livre)
function horaTravada(f) {
  const c = horasCfg();
  return c.ligado && !!c.fixo && !!f.id && f.tipo === 'receita' && f.recorrencia === c.fixo && !f.pago && (f.competencia || ymDe(f.data)) >= ymHoje();
}
function ajudaHora(f) {
  const mh = addYm(f.competencia || ymDe(f.data), -1), e = estadoHoras();
  const de = mh <= e.mes ? `Vem das horas de ${nomeMesH(mh)} e muda sozinho.` : `Pela estimativa de ${fmtH(e.estimativa)} h.`;
  return `${de} Para pôr o valor que entrou, marque como recebido.`;
}
// o salário deste mês do fixo, com as horas do mês passado (o cardFixos mostra ele no lugar do valor padrão)
const horasDoFixo = rid => horasCfg().ligado && rid === horasCfg().fixo ? S.d.lancamentos.find(l => l.recorrencia === rid && l.competencia === ymHoje() && !l.pulado && /(?:^| · )Horas: /.test(l.obs || '')) : null;

// 1.192.0 (o dono: "se falta apontametno de horas em dia que deveria ter horas apontadas (dias de semana)"): os dias úteis sem
// nenhuma hora lançada, a mesma conta do dias_sem_horas do horas.py, com o de hoje depois do Horário do aviso das horas
function horaDeAvisar(a, agora) {
  if (a.hora_aviso !== true || !(a.hora_aviso_dias || [1, 2, 3, 4, 5]).includes(agora.getDay())) return false;
  const [h, m] = String(a.hora_aviso_hora || '18:00').split(':').map(Number);
  return agora.getHours() * 60 + agora.getMinutes() >= h * 60 + m;
}
function diasSemHoras(agora = new Date()) {
  const d = S.d, c = horasCfg(d), r = fixoHoras(d, c), ls = listaHoras(d).filter(x => x.data), com = new Set(ls.map(x => String(x.data).slice(0, 10)));
  if (!(c.ligado && r && c.valor > 0 && com.size)) return [];
  const hj = iso(agora), ym = hj.slice(0, 7), x = d.lancamentos.find(l => l.recorrencia === r.id && l.competencia === ym);
  // os do mês passado também, enquanto o salário deles (o deste mês) não foi recebido nem pulado
  const aberto = ativaEm(r, ym) && !(x && (x.pago || x.pulado)), ate = horaDeAvisar(d.ajustes, agora) ? somaDia(hj, 1) : hj;
  // acima de 24 h numa linha é o total da semana ou do mês: ele cobre os outros dias
  const totais = new Set(ls.filter(l => +l.horas > 24).map(l => String(l.data).slice(0, 7))), fora = new Set([...com, ...(d.ajustes.hora_folgas || [])]), primeiro = [...com].sort()[0], out = [];
  for (let s = `${aberto ? addYm(ym, -1) : ym}-01`; s < ate; s = somaDia(s, 1)) if (s > primeiro && !fora.has(s) && !totais.has(s.slice(0, 7)) && diaUtil(s)) out.push(s);
  return out;
}
const diaCurtoH = s => `${DIAS_SEMANA[pData(s).getDay()]}., ${diaMes(s)}`;
const diaLongoH = s => { const dt = pData(s); return `${maiuscula(DIAS_SEMANA[dt.getDay()])}, ${dt.getDate()} de ${MESES[dt.getMonth()]}`; };
function avisosHoras() {
  const l = diasSemHoras(), n = l.length;
  return n ? [aviso(n, 'data-a="horas-dias"', 'alerta', 'clock', plural(n, 'dia sem horas', 'dias sem horas'), junta([...l.slice(0, 5).map(diaCurtoH), n > 5 ? `mais ${n - 5}` : '']))] : [];
}
// a janela do aviso: um dia por linha. Lançar abre o Lançar horas naquele dia, por cima; Não trabalhei tira o dia da conta (a
// folga, em hora_folgas), sem mudar a previsão nem o salário. Sem mais nenhum dia, a janela fecha
function montarDiasSemHoras() {
  const l = diasSemHoras(), bt = (a, s, i, t) => `<button class="btn out" data-a="${a}" data-v="${s}" aria-label="${t}: ${diaCurtoH(s)}">${ic(i)}${t}</button>`;
  return { titulo: 'Dias sem horas', icone: 'clock',
    corpo: l.map(s => `<div class="hd-dia"><b>${diaLongoH(s)}</b><div class="btns-2">${bt('horas-nova', s, 'plus', 'Lançar')}${bt('horas-folga', s, 'coffee', 'Não trabalhei')}</div></div>`).join('') || '<p class="nota">Nenhum dia sem horas.</p>',
    pe: l.length > 1 ? `<button class="btn out larga" data-a="horas-folga">${ic('coffee')}Não trabalhei nos ${l.length} dias</button>` : '' };
}
const tirarFolgas = (d, dias) => { d.ajustes.hora_folgas = limparFolgas(d.ajustes.hora_folgas).filter(s => !dias.includes(s)); };
function naoTrabalhei(dias) {
  if (!dias.length) return;
  persistir(d => { d.ajustes.hora_folgas = limparFolgas([...(d.ajustes.hora_folgas || []), ...dias]); },
    dias.length === 1 ? `Não trabalhei em ${diaMes(dias[0])}` : `Não trabalhei em ${dias.length} dias`, d => tirarFolgas(d, dias))
    .then(ok => { if (ok && FOLHA && FOLHA.montar === montarDiasSemHoras && !diasSemHoras().length) fecharFolha(); });
}

// o cartão do Agora: a previsão do mês, quanto dá no salário, o que já foi lançado e os botões
function cardHoras() {
  const e = estadoHoras();
  if (!e.pronto) return '';
  const nm = nomeMesH(e.mes), falta = Math.max(0, round2(e.previsao - e.horas)), w = e.previsao > 0 ? Math.min(100, e.horas / e.previsao * 100) : 0;
  return `<div class="card hr-card" id="horas"><div class="rot">${rotIc('clock')}<span class="rot-t">Horas de ${nm}</span><b class="hr-rv">${fmtH(e.previsao)} h</b></div>
    <div class="hr-hero"><span class="hr-k">${e.fonte === 'media' ? 'Previsão do mês' : 'Pela estimativa'}</span><b class="hr-v">${fmtH(e.previsao)} h</b>
      <span class="hr-q"><b>${brl(e.projetado, 0)}</b> no salário de ${nm}, que entra em ${diaMes(e.entra)}</span></div>
    <div class="fim-trilho hr-trilho" aria-hidden="true"><i class="ja" style="width:${w.toFixed(2)}%"></i></div>
    <div class="hr-bk"><span>${fmtH(e.horas)} h lançadas</span>${falta ? `<span>faltam ${fmtH(falta)} h</span>` : ''}</div>
    <div class="cx-resumo hr-nums"><div><span>Lançadas</span><b>${fmtH(e.horas)} h</b><small>${brl(e.atual, 0)}</small></div>
      <div><span>Por dia útil</span><b>${e.media ? fmtH(e.media) + ' h' : '–'}</b><small>${e.uteis} de ${e.uteis_mes} dias</small></div>
      <div><span>Estimativa</span><b>${fmtH(e.estimativa)} h</b><small>${brl(round2(e.estimativa * e.valor), 0)}</small></div></div>
    <div class="btns-2 hr-bts"><button class="btn nova" data-a="horas-nova">${ic('plus')}Lançar horas</button><button class="btn out" data-a="horas-ver">${ic('list-checks')}Ver horas</button></div></div>`;
}

// Lançar horas: as horas, o dia (até hoje) e a observação; embaixo, como o mês fica com elas
let HF = null;
function abrirHoras(id, ym, sobre) {
  const x = id ? listaHoras().find(y => y.id === id) : null;
  if (id && !x) { toast('Essa linha de horas não existe mais.'); return; }
  const hj = iso(hoje()), data = x ? x.data : pData(ym) ? ym : ym && ym < hj.slice(0, 7) ? dataNoMes(ym, 31) : hj;  // 1.192.0: ou o dia
  const pausa = x && x.pausa != null ? +x.pausa : 60, outro = !PAUSAS.some(([v]) => v === pausa);
  HF = { id: x ? x.id : null, horas: x ? horasTxt(x.horas) : '', data, obs: x ? x.obs || '' : '', erro: '',
    ini: x && x.ini || '', fim: x && x.fim || '', pausa, outro, ...naUnidade(outro ? pausa : 45, ['minutos', 'horas']) };
  abrirFolha(montarHoras, () => { HF = null; }, sobre);
}
/* 1.189.0 (o dono: "horas trabalhadas podem ser calculadas com hora início e com pausa almoço — exemplo: comecei 07h30,
   parei 17h30, 1h de almoço, o tempo você já aponta nele"): com o Início e o Fim, as Horas saem do horário menos a pausa
   (o Fim antes do Início passa da meia-noite). «7:30», «7h30», «0730» e «7» valem. */
const PAUSAS = [[0, 'Sem pausa', 'x'], [30, '30 min', 'coffee'], [60, '1 h', 'coffee'], [90, '1h30', 'coffee']];
const pausaTxt = n => n < 60 ? `${n} min` : `${Math.floor(n / 60)}${n % 60 ? 'h' + String(n % 60).padStart(2, '0') : ' h'}`;
// 1.192.0: a pausa em minutos: a pronta ou a do Outro (f.outro); com o número fora da faixa, null, e as horas não mudam
const pausaDe = f => f.outro ? cadaForm(f) || null : +f.pausa || 0;
function minDe(v) {
  const m = /^(\d{1,2})(?:[:h]?(\d{2}))?h?$/.exec(String(v || '').trim().toLowerCase().replace(/\s/g, ''));
  if (!m) return null;
  const h = +m[1], mi = +(m[2] || 0);
  return h < 24 && mi < 60 ? h * 60 + mi : null;
}
const hhmm = n => `${String(Math.floor(n / 60)).padStart(2, '0')}:${String(n % 60).padStart(2, '0')}`;
function horasDoHorario(f) {
  const a = minDe(f.ini), b = minDe(f.fim), p = pausaDe(f);
  if (a == null || b == null || p == null) return null;
  const d = (b > a ? b - a : b - a + 1440) - p;
  return d > 0 ? round2(d / 60) : null;
}
// o Horas segue o horário, sem desenhar a folha de novo (o cursor fica no campo)
function seguirHorario() {
  const n = horasDoHorario(HF);
  if (n == null) return;
  HF.horas = horasTxt(n);
  const el = $('#hf-horas');
  if (el && document.activeElement !== el) el.value = HF.horas;
}
function previaHoras() {
  const f = HF, n = horasDe(f.horas), ym = ymDe(f.data);
  if (!n || !pData(f.data)) return '';
  const d2 = Object.assign({}, S.d, { horas: listaHoras().filter(y => y.id !== f.id).concat([{ id: '_', data: f.data, horas: n }]) }), c = horasCfg();
  if (ym === ymHoje()) {
    const e = estadoHoras(d2);
    return `Com estas ${horasTxt(n)} h, ${nomeMesH(ym)} fica com <b>${fmtH(e.horas)} h em ${diasUteisTxt(e.uteis)}</b>${e.media ? `, ${fmtH(e.media)} h por dia` : ''}. Previsão de ${fmtH(e.previsao)} h, ${brl(e.projetado, 0)} no salário de ${nomeMesH(ym)}.`;
  }
  const t = horasDoMes(ym, d2);
  return `Com estas ${horasTxt(n)} h, ${nomeMesH(ym)} fica com <b>${fmtH(t)} h</b>, ${brl(round2(t * c.valor), 0)} no salário de ${nomeMesH(ym)}.`;
}
function montarHoras() {
  const f = HF, p = previaHoras();
  const corpo = `<div class="campo"><label for="hf-horas">Horas</label><div class="pref grande hr-pref${f.erro ? ' erro' : ''}"><input id="hf-horas" data-hf="horas" aria-required="true" inputmode="decimal" autocomplete="off" placeholder="8" value="${esc(f.horas)}"><span>h</span></div>
      ${f.erro ? `<div class="msg-erro">${esc(f.erro)}</div>` : '<div class="ajuda">Como 8, 7,5 ou 7:30.</div>'}</div>
    <div class="campo hf-horario" data-valor="horario"><div class="lbl">Horário</div><div class="duo">
      <div class="pref"><span>Início</span><input id="hf-ini" data-hf="ini" inputmode="numeric" autocomplete="off" maxlength="5" placeholder="07:30" value="${esc(f.ini)}" aria-label="Início"></div>
      <div class="pref"><span>Fim</span><input id="hf-fim" data-hf="fim" inputmode="numeric" autocomplete="off" maxlength="5" placeholder="17:30" value="${esc(f.fim)}" aria-label="Fim"></div></div>
      <div class="sub-lbl">${ic('coffee', 'ic-s')}Pausa</div>
      <div class="seg mini hf-pausa" role="radiogroup" aria-label="Pausa">${PAUSAS.map(([v, t, i]) => { const on = !f.outro && +f.pausa === v; return `<button type="button" class="${on ? 'on' : ''}" role="radio" aria-checked="${on}" data-a="hf-pausa" data-v="${v}">${ic(i, 'ic-s')}${t}</button>`; }).join('')}
        ${btOutro(f.outro, `role="radio" aria-checked="${!!f.outro}" data-a="hf-pausa" data-v="outro"`, cadaForm(f) && pausaTxt(cadaForm(f)))}</div>
      ${f.outro ? outroForm(f, 'hf', 'hf-pausa', ['minutos', 'horas'], { antes: '', erro: f.erroCada }) : ''}
      <div class="ajuda">Com o início e o fim, as horas saem sozinhas.</div></div>
    ${campoData('hf-data', 'Dia', f.data, 'data-hf="data"', { tipo: 'passado', max: iso(hoje()) })}
    <div class="campo"><label for="hf-obs">Observação</label><textarea id="hf-obs" class="inp grow" rows="1" data-hf="obs" maxlength="200" placeholder="Ex.: projeto, cliente">${esc(f.obs)}</textarea></div>
    <p class="comp-ex hr-prev" id="hf-prev"${p ? '' : ' hidden'}>${ic('clock', 'ic-s')}<span>${p}</span></p>`;
  return { titulo: f.id ? 'Editar horas' : 'Lançar horas', icone: 'clock', corpo,
    pe: `${f.id ? lixeiraPe('horas-apagar') : botaoOutro('horas-salvar')}<button class="btn pri larga" data-a="horas-salvar">${ic(f.id ? 'check' : 'plus')}${f.id ? 'Salvar' : 'Adicionar'}</button>` };
}
function salvarHoras(eOutro) {
  const f = HF, n = horasDe(f.horas), outro = !f.id && !!eOutro;
  if (n == null) { f.erro = 'Coloque as horas, como 8, 7,5 ou 7:30.'; pintarFolha(); return; }
  if (!pData(f.data) || f.data > iso(hoje())) { f.erro = 'Escolha um dia até hoje.'; pintarFolha(); return; }
  const obs = String(f.obs || '').replace(/\s+/g, ' ').trim().slice(0, 200), id = f.id;
  // 1.189.0: o horário fica junto, para a próxima edição (só quando as horas são as dele)
  const a = minDe(f.ini), b = minDe(f.fim), hor = a != null && b != null && horasDoHorario(f) === n ? { ini: hhmm(a), fim: hhmm(b), pausa: pausaDe(f) } : {};
  if (a != null && b != null && pausaDe(f) == null) { f.erroCada = true; pintarFolha(); return; }
  persistir(d => {
    d.horas = listaHoras(d);
    const o = Object.assign({ id: id || uid(), data: f.data, horas: n }, hor, obs ? { obs } : {}), i = id ? d.horas.findIndex(y => y.id === id) : -1;
    if (i >= 0) d.horas[i] = o; else d.horas.push(o);
  }, id ? 'Horas salvas' : outro ? ADICIONADO : `${horasTxt(n)} h lançadas`, true).then(ok => {
    if (!ok) return;
    // 1.192.0: por cima dos Dias sem horas, volta para eles; lançado o último, os dois fecham
    if (!outro) { const de = PILHA[PILHA.length - 1]; fecharFolha(false, !(de && de.montar === montarDiasSemHoras && !diasSemHoras().length)); return; }
    HF = { id: null, horas: '', data: f.data, obs: f.obs, erro: '', ini: '', fim: '', pausa: f.pausa, outro: f.outro, cada: f.cada, cadaUn: f.cadaUn };  // 1.163.0: as próximas no mesmo dia e com a mesma observação
    depoisDoOutro('#hf-horas');
  });
}
function apagarHoras() {
  const id = HF && HF.id;
  if (!id) return;
  persistir(d => { d.horas = listaHoras(d).filter(y => y.id !== id); }, 'Horas apagadas', true).then(ok => { if (ok) fecharFolha(false, true); });
}

// Ver horas: as linhas de um mês, com o total, a média por dia útil e o salário
let HV = null;
function abrirVerHoras() { HV = { ym: ymHoje() }; abrirFolha(montarVerHoras, () => { HV = null; }); }
function montarVerHoras() {
  const ym = HV.ym, atual = ym === ymHoje(), c = horasCfg(), tot = horasDoMes(ym), [a, m] = ym.split('-').map(Number);
  const e = atual ? estadoHoras() : null, uteis = uteisAte(a, m, new Date(a, m, 0).getDate());
  const r = fixoHoras(S.d, c), entra = r ? entraHoras(S.d, r, addYm(ym, 1)) : '';
  const linhas = listaHoras().filter(x => String(x.data).slice(0, 7) === ym).sort((x, y) => String(y.data).localeCompare(String(x.data)));
  // 1.192.0: os dias marcados com Não trabalhei, no meio das horas, com o Desfazer (o dia com horas mostra as horas)
  const folgas = (S.d.ajustes.hora_folgas || []).filter(s => s.slice(0, 7) === ym && !linhas.some(x => x.data === s)).map(s => ({ data: s, folga: true }));
  const nums = atual
    ? `<div><span>Lançadas</span><b>${fmtH(tot)} h</b><small>${brl(e.atual, 0)}</small></div><div><span>Por dia útil</span><b>${e.media ? fmtH(e.media) + ' h' : '–'}</b><small>${e.uteis} de ${e.uteis_mes} dias</small></div>
      <div><span>Previsão</span><b>${fmtH(e.previsao)} h</b><small>${brl(e.projetado, 0)}</small></div>`
    : `<div><span>Lançadas</span><b>${fmtH(tot)} h</b><small>${linhas.length} ${linhas.length === 1 ? 'linha' : 'linhas'}</small></div><div><span>Por dia útil</span><b>${tot ? fmtH(round2(tot / uteis)) + ' h' : '–'}</b><small>${uteis} dias úteis</small></div>
      <div><span>No salário</span><b>${brl(round2(tot * c.valor), 0)}</b>${entra ? `<small>entra em ${diaMes(entra)}</small>` : ''}</div>`;
  const corpo = `<div class="mes-nav hv-nav"><button class="icbtn" data-a="hv-mes" data-v="-1" aria-label="Mês anterior">${ic('chevL')}</button>
      <div class="mes-nome">${ic('calendar', 'ic-s')}${maiuscula(nomeMes(ym))}</div>
      <button class="icbtn" data-a="hv-mes" data-v="1" aria-label="Próximo mês"${atual ? ' disabled' : ''}>${ic('chev')}</button></div>
    <div class="cx-resumo hr-nums">${nums}</div>
    ${linhas.length ? '' : `<p class="nota">Nenhuma hora lançada em ${nomeMesH(ym)}.</p>`}
    ${linhas.length || folgas.length ? `<div class="hv-lista">${[...linhas, ...folgas].sort((x, y) => String(y.data).localeCompare(String(x.data))).map(x => x.folga
      ? `<div class="op"><span class="op-ic neutro">${ic('coffee')}</span><span class="op-t"><b>${diaLongoH(x.data)}</b><span>Não trabalhei</span></span><button class="btn peq" data-a="horas-folga-tirar" data-v="${x.data}" aria-label="Desfazer: ${diaCurtoH(x.data)}">${ic('back', 'ic-s')}Desfazer</button></div>`
      : `<button class="op" data-a="horas-editar" data-id="${esc(x.id)}"><span class="op-ic ok">${ic('clock')}</span>
      <span class="op-t"><b>${diaLongoH(x.data)}</b>${x.obs ? `<span>${esc(x.obs)}</span>` : ''}</span><span class="op-n ent">${horasTxt(x.horas)} h</span>${ic('chev', 'chev')}</button>`).join('')}</div>` : ''}`;
  return { titulo: `Horas de ${nomeMesH(ym)}`, icone: 'clock', corpo,
    pe: `<button class="btn nova larga" data-a="horas-nova" data-v="${ym}">${ic('plus')}Lançar horas</button>` };
}

// 1.151.0 (o dono: "Onde é que está a parte da configuração onde eu… digo a qual contas a receber ele está vinculado?… Eu
// preciso dizer que eu já recebi, que não. No caso da conta de luz… Eu quero também fazer a conta atrelada"; "É um processo
// bem parecido com a parte do da conta de luz"): Configurações › Integrações › Salário por hora, logo depois da Conta de
// luz e do mesmo jeito: a chave, o fixo (o salário), o valor da hora e a estimativa
function cardSalarioHora() {
  const c = horasCfg(), recs = recebimentosFixos();
  let corpo = linhaChave('hora_on', c.ligado, 'Atualizar o fixo pelas horas', 'O salário de cada mês fica com o valor das horas até ser recebido.');
  if (c.ligado) {
    const v = c.fixo;
    const fixo = recs.length ? `<div class="campo">${rotuloCampo('repeat', 'Fixo (o salário)', 'hr-fixo')}<select class="inp" id="hr-fixo" data-hora="fixo">
        <option value=""${recs.some(r => r.id === v) ? '' : ' selected'}>Escolha</option>${recs.map(r => `<option value="${esc(r.id)}"${r.id === v ? ' selected' : ''}>${esc(r.descricao || 'Recebimento')} · todo dia ${+r.dia || 1}</option>`).join('')}</select></div>`
      : `<p class="nota">Cadastre o salário como um recebimento fixo, em Mais › Fixos, para escolher aqui.</p>`;
    corpo += subOpcoes(`${fixo}<div class="hr-2"><div class="campo">${rotuloCampo('wallet', 'Valor da hora', 'hr-valor')}<div class="pref"><span>R$</span><input id="hr-valor" data-hora="valor" inputmode="decimal" autocomplete="off" placeholder="0,00" value="${c.valor ? NF2.format(c.valor) : ''}"></div></div>
        <div class="campo">${rotuloCampo('calendar', 'Estimativa', 'hr-mes')}<div class="pref"><input id="hr-mes" data-hora="mes" inputmode="decimal" autocomplete="off" placeholder="${HORAS_EST}" value="${fmtH(c.estimativa)}" aria-label="Estimativa de horas do mês"><span>h</span></div></div></div>`);
    // 1.157.0 (o dono, com o print das horas e do Recebido? nas Configurações: "nao faz sentido aparecer isso na config, config
    // serve somente para configurar mesmo"): as horas do mês, a previsão e o Recebido? ficam no Agora e no Caixa
    // 1.191.0 (o dono: "criar configuração de alerta de notificação de apontamento de horas do dia Selecionando quem recebe
    // data e hora, enfim o padrão de notificação que já temos"): o Avisar no celular, como o das oportunidades: o Horário,
    // os Dias, Quem recebe e o Testar
    const aviso = S.d.ajustes.hora_aviso === true;
    corpo += linhaChave('hora_aviso', aviso, 'Avisar no celular', 'Lembra de lançar as horas nos dias e no horário escolhidos.');
    if (aviso) corpo += subOpcoes(avisoHoras());
  }
  return `<section class="card" id="salario-hora">${maisCab('clock', 'Salário por hora')}
    ${maisLead('As horas que você lança viram o valor de um recebimento fixo.')}
    ${corpo}</section>`;
}
const DIAS_NOME = ['Domingo', 'Segunda', 'Terça', 'Quarta', 'Quinta', 'Sexta', 'Sábado'];
function avisoHoras() {
  const a = S.d.ajustes, hora = a.hora_aviso_hora || '18:00', dias = new Set(a.hora_aviso_dias || [1, 2, 3, 4, 5]);
  // o horário numa caixa de seleção do app (de meia em meia hora), como o das oportunidades
  const horas = Array.from({ length: 48 }, (_, k) => `${String(k >> 1).padStart(2, '0')}:${k % 2 ? '30' : '00'}`);
  if (!horas.includes(hora)) horas.push(hora), horas.sort();
  // os dias como os da CronologIA: a letra no celular; no computador, as 3 letras, quando cabem (o cartão tem meia largura e
  // «Domingo» não cabe em um sétimo dele); fica pelo menos um
  return `<div class="campo"><label for="hr-aviso-hora">${ic('clock', 'ic-s')}Horário</label><select id="hr-aviso-hora" class="inp" data-hora-aviso-hora>${horas.map(x => `<option value="${x}"${x === hora ? ' selected' : ''}>${x}</option>`).join('')}</select></div>
    <div class="campo"><div class="lbl" id="hr-aviso-dias">${ic('calendar', 'ic-s')}Dias</div><div class="wdp-row" role="group" aria-labelledby="hr-aviso-dias">${DIAS_NOME.map((n, i) =>
      `<button type="button" class="wdp${dias.has(i) ? ' on' : ''}" data-a="hora-aviso-dia" data-v="${i}" aria-pressed="${dias.has(i)}" aria-label="${n}"><span class="wdp-l" aria-hidden="true">${'DSTQQSS'[i]}</span><span class="wdp-n">${n.slice(0, 3)}</span></button>`).join('')}</div></div>
    ${quemRecebe('hora_aviso_para', true, 'horas')}`;
}
function salvarCampoHora(el) {
  const k = el.dataset.hora;
  if (k === 'fixo') { persistir(d => { d.ajustes.hora_fixo = el.value; }, el.value ? 'Fixo do salário escolhido' : 'Sem fixo'); return; }
  const txt = String(el.value || '').trim(), n = txt ? parseNum(txt.replace(/^R\$\s*/i, '')) : 0;
  const [lim, chave, msg] = k === 'valor' ? [100000, 'hora_valor', 'Valor da hora salvo'] : [HORAS_MAX, 'hora_mes', 'Estimativa salva'];
  if (!Number.isFinite(n) || n < 0 || n > lim) { toast(k === 'valor' ? 'Use um valor de R$ 0 a R$ 100.000.' : `Use de 0 a ${HORAS_MAX} horas.`); render(); return; }
  if (round2(n) === round2(S.d.ajustes[chave] ?? (k === 'mes' ? HORAS_EST : 0))) return;
  persistir(d => { d.ajustes[chave] = round2(n); }, msg);
}

/* --------- lançamento */
let LF = null;
function abrirLancamento(id, preset) {
  const l = id ? acharLanc(id) : null;
  if (id && !l) { toast('Esse lançamento não existe mais.'); return; }
  if (l) {
    LF = { id: l.id, virtual: !!l.virtual, recorrencia: l.recorrencia || null, competencia: l.competencia || null, grupo: l.grupo || null,
      parcela: l.parcela || null, ajuste: !!l.ajuste, tipo: l.tipo, valor: +l.valor || 0, descricao: l.descricao || '', categoria: l.categoria || '',
      data: l.data, pago: !!l.pago, pagoMexido: true, conta: l.conta || '', cartao: !!l.cartao, obs: l.obs || '', obsAberta: !!l.obs,
      repete: 'nao', vezes: 12, cada: '3', cadaUn: 'meses', erros: {}, catsNovas: [],
      partes: clone(l.partes || []), descontos: clone(l.descontos || []), descAberto: String(id).startsWith('d:'), recibo: null, lendoRecibo: false,
      vinculo: l.vinculo || '', ligadosNovos: [], aporte: ehAporte(l), pagoOrig: !!l.pago, valorOrig: +l.valor || 0,
      faturaPaga: l.pago && l.fatura ? [chavePago(l), l.fatura] : null,
      investimento: l.investimento || (l.recorrencia && recPorId().get(l.recorrencia)?.investimento) || '',
      fds: (l.recorrencia && recPorId().get(l.recorrencia)?.fds) || '' };
    if (luzTravada(LF) && LF.virtual && (LF.competencia || '') > ymHoje()) { const m = luzDoMes(LF.recorrencia); if (m) LF.valor = LF.valorOrig = +m.valor || 0; }
  } else {
    const tipo = preset?.tipo || 'despesa';
    LF = Object.assign({ id: null, tipo, valor: 0, descricao: '', categoria: '', data: iso(hoje()), pago: true, pagoMexido: false,
      obs: '', obsAberta: false, repete: 'nao', vezes: 10, cada: '3', cadaUn: 'meses', erros: {}, catsNovas: [],
      partes: [], descontos: [], descAberto: false, recibo: null, lendoRecibo: false, vinculo: '', ligadosNovos: [], pagoOrig: false, investimento: '', fds: '' }, ultimaConta(tipo), preset || {});
  }
  abrirFolha(montarFormLanc, null, !!PF);  // a compra vista ao pagar a fatura: por cima, e o Voltar volta para ela
}

/* 1.199.0 (o aporte pago no CronologIA soma no investimento): a conta do aporte é uma só, aqui e no integracao.py (o aplicado e o
   somar_aporte). O lançamento guarda em qual investimento entrou (investimento) e quanto somou (aplicado): pagar de novo não soma
   outra vez, e voltar para a aplicar tira só isso. O que a tela pagou antes da 1.199.0 não tem o aplicado: vale o valor dele */
const aplicadoDe = l => (l.aplicado != null ? Math.max(0, +l.aplicado || 0) : l.pago && l.investimento ? +l.valor || 0 : 0);
// x: o lançamento, já como ficou; tinha: o que ele já tinha somado (o aplicadoDe de antes de mudar); inv: em qual investimento
function somarAporte(d, x, tinha, inv) {
  const quanto = x.pago ? +x.valor || 0 : 0, dif = round2(quanto - tinha);
  if (x.pago) Object.assign(x, { investimento: inv.id, aplicado: quanto }); else delete x.aplicado;
  if (dif && inv) definirValor(inv, Math.max(0, round2(valorHoje(inv, hoje(), d) + dif)), iso(hoje()));
  const r = x.pago && x.recorrencia && d.recorrencias.find(y => y.id === x.recorrencia);
  if (r) r.investimento = inv.id;
}
// no formulário, o aplicado que volta para a aplicar: quanto sai do investimento
function ajudaDesfazAporte(f) {
  const x = f.aporte && f.pagoOrig && !f.pago ? S.d.lancamentos.find(l => l.id === f.id) : null, v = x ? aplicadoDe(x) : 0;
  const inv = v ? S.d.investimentos.find(i => i.id === x.investimento) : null;
  return inv ? `<div class="ajuda">${esc(inv.nome)}: ${brl(valorHoje(inv))} → ${brl(Math.max(0, valorHoje(inv) - v))}.</div>` : '';
}
// Aporte aplicado: para onde foi o dinheiro. No cadastro do compromisso (a aplicar) não precisa;
// para dar como aplicado, sim (se houver investimentos), e o valor soma a ele.
function invsDoAporte() { return porEscopo('meu'); }
function campoInvestimentoAporte(o, chave = 'lf-inv') {
  const lista = invsDoAporte();
  if (!lista.length) return `<div class="campo"><div class="lbl">Em qual investimento</div><p class="ajuda" style="margin:0">Cadastre o investimento em Invest primeiro.</p></div>`;
  if (!o.investimento && lista.length === 1) o.investimento = lista[0].id;
  const sel = lista.find(i => i.id === o.investimento);
  return `<div class="campo"><div class="lbl">Em qual investimento</div><div class="chips" style="margin:0">
    ${lista.map(i => `<button class="chip${o.investimento === i.id ? ' on' : ''}" data-a="${chave}" data-v="${esc(i.id)}" style="--c:${corOk(bancoDe(i.banco)?.cor) || 'var(--c0)'}"><span class="bol"></span>${esc(i.nome)}</button>`).join('')}</div>
    ${o.erroInv ? `<div class="msg-erro">${esc(o.erroInv)}</div>` : ''}
    ${sel ? `<div class="ajuda">${esc(sel.nome)}: ${brl(valorHoje(sel))} → ${brl(valorHoje(sel) + (+o.valor || 0))}.</div>` : ''}</div>`;
}

// Adicionar › Nova despesa e Novo investimento: trazer de mensagem, arquivo ou fala, em quadrinhos tracejados
// logo depois do nome, como no ResolvIA e no CronologIA (Ler com IA mora aqui, não no cabeçalho).
// 1.142.0 (o dono: "ta meio confuso o novo beneficio, hora aparece explicar com IA hora aparece LER com IA, fazer igual
// resolvia, o adicionar já mostra lá no topo as opções com IA"): também no Novo benefício (modo ben), nas milhas (milhas)
// e na Nova oportunidade (metas), sempre no mesmo lugar; a leitura dos benefícios (abrirLerBeneficios) abre por cima da janela
const MODOS_BEN = ['ben', 'milhas', 'metas'];
function tilesIA(modo) {
  // 1.200.0 (GE-R04): o extrato por arquivo não usa a IA: aparece também com ela desligada
  const ext = modo === 'caixa' ? `<button type="button" class="link imp-saldos" data-a="extrato" data-sobre="1">${ic('sheet', 'ic-s')}Trazer o extrato</button>` : '';
  if (!iaOn()) return ext && `<div class="campo imp-campo sem-ia">${ext}</div>`;
  const ben = MODOS_BEN.includes(modo), pdf = modo === 'caixa' || ben, voz = !ben && vozPronta();
  const t = (inicio, icone, txt, nota) => `<button type="button" class="imp-tile" data-a="ia-de" data-v="${modo}" data-ini="${inicio}">${ic(icone)}<span>${txt}${nota ? `<small>${nota}</small>` : ''}</span></button>`;
  return `<div class="campo imp-campo" data-modo="${modo}"><div class="lbl">Trazer de mensagem ou imagem</div>
    <div class="imp-tiles${voz ? ' quatro' : ''}">${t('texto', 'clipboard-paste', 'Colar mensagem')}${t('arquivo', modo === 'caixa' ? 'receipt' : 'image', pdf ? 'Escolher fotos ou PDF' : 'Escolher fotos')}${t('camera', 'scan', 'Digitalizar com\u00a0IA', camOk() ? '' : 'Precisa de endereço seguro')}${voz ? t('voz', 'mic', 'Falar') : ''}</div>
    ${modo === 'invest' && S.d.investimentos.length && !(F && F.id) ? `<button type="button" class="link imp-saldos" data-a="ia-saldos" data-sobre="1" data-v="${esc(F && F.titular === 'terceiros' ? F.terceiro || '' : '')}">${ic('ia', 'ic-s')}Atualizar vários investimentos</button>` : ''}${ext}</div>`;
}

// 1.143.1 (o dono: "se a despesa é de luz e tá configurado para sincronizar automaticamente, aqui deve bloquear o valor"):
// com a Conta de luz ligada, o valor deste mês do fixo dela vem do consumo e muda sozinho até ser pago (atualizar_energia)
// 1.144.1 (o dono: "ainda está deixando alterar o valor da [conta de luz]… se tá configurado o medidor da luz não deveria
// deixar alterar o valor"): todo mês ainda não pago do fixo, também os próximos (o toque no Fixos abre o mês que vem)
function luzTravada(f) {
  return !!S.luzFixo && !!f.id && f.tipo !== 'receita' && f.recorrencia === S.luzFixo && !f.pago;
}
// o lançamento deste mês do fixo da luz, com a projeção que o atualizar_energia escreve
const luzDoMes = rid => S.d.lancamentos.find(l => l.recorrencia === rid && l.competencia === ymHoje() && !l.pulado && /(?:^| · )Energia: /.test(l.obs || ''));
// 1.192.0: o Repetir da janela: o que se repete, de quantos em quantos meses, e os nomes de cada caso no pé e nos avisos
const repeteFixo = f => ['mensal', 'anual', 'meses'].includes(f.repete);
const mesesForm = f => f.repete === 'anual' ? 12 : f.repete === 'meses' && cadaForm(f) || 1;
const nomesFixo = n => n === 1 ? ['deste mês', 'Salvar só este mês', 'Salvar todos os meses', 'este mês'] : n === 12 ? ['deste ano', 'Salvar só este ano', 'Salvar todos os anos', 'este ano']
  : ['desta vez', 'Salvar só esta vez', 'Salvar todas as vezes', 'esta vez'];
// 1.192.0 (o PADROES.md, «O Outro em toda escolha de tempo»): o Outro, com o lápis, no fim das opções; marcado, o número e, quando
// há mais de uma, a unidade em botões, logo abaixo. O data-diz é o escolhido em palavras: o título fechado nunca diz só «Outro»
const btOutro = (on, attrs, diz) => `<button type="button" class="${on ? 'on' : ''}" ${on && diz != null ? `data-diz="${esc(diz || 'Nenhum')}" ` : ''}${attrs}>${ic('edit', 'ic-s')}Outro</button>`;
function numOutro(valor, attrs, { antes = 'A cada', depois = '', unidades = '', erro = '', ajuda = '' } = {}) {
  const campo = `<div class="pref${erro ? ' erro' : ''}">${antes ? `<span>${antes}</span>` : ''}<input inputmode="numeric" maxlength="3" autocomplete="off" value="${esc(String(valor || ''))}" ${attrs}>${depois ? `<span>${depois}</span>` : ''}</div>`;
  return `<div class="outro-n">${unidades ? `<div class="duo">${campo}<div><div class="seg mini" role="radiogroup" aria-label="Unidade">${unidades}</div></div></div>` : campo}${erro ? `<div class="msg-erro">${erro}</div>` : ''}${ajuda ? `<div class="ajuda">${ajuda}</div>` : ''}</div>`;
}
// numa janela: f.cada é o que foi digitado e f.cadaUn a unidade (form: o data- do campo; acao: a dos botões). cadaForm dá o
// número como fica guardado (em minutos, dias ou meses; 0: fora da faixa) e naUnidade faz o caminho de volta (24 meses: 2 anos)
const UN_VALE = { horas: 60, anos: 12 };
const cadaForm = f => numeroOutro(/^\d+$/.test(f.cada) ? +f.cada : 0, f.cadaUn) * (UN_VALE[f.cadaUn] || 1);
const faixaOutro = un => `De 1 a ${OUTRO_ATE[un]} ${un}.`;
function naUnidade(n, uns) {
  const [un, maior] = uns;
  return UN_VALE[maior] && n % UN_VALE[maior] === 0 ? { cada: String(n / UN_VALE[maior]), cadaUn: maior } : { cada: String(n), cadaUn: un };
}
function outroForm(f, form, acao, uns, { antes = 'A cada', erro = false, ajuda = '' } = {}) {
  const un = u => `<button type="button" class="${f.cadaUn === u ? 'on' : ''}" role="radio" aria-checked="${f.cadaUn === u}" data-a="${acao}" data-k="cadaUn" data-v="${u}">${ic(uns[0] === 'minutos' ? 'clock' : 'calendar', 'ic-s')}${maiuscula(u)}</button>`;
  return numOutro(f.cada, `id="${form}-cada" data-${form}="cada" aria-label="${antes ? 'A cada quantos' : f.cadaUn === 'horas' ? 'Quantas' : 'Quantos'} ${f.cadaUn}"`,
    { antes, unidades: uns.map(un).join(''), erro: erro ? faixaOutro(f.cadaUn) : '', ajuda });
}
const digitarCada = (f, el) => { f.cada = el.value = el.value.replace(/\D/g, '').slice(0, 3); pintarFolhaDepois(); };
// nas Configurações, que gravam na hora: tocar no Outro começa em 10 dias, e o número grava ao sair dele (data-outro-dias)
function escolhaDias(k, acao, prontas, vale, rotulo, antes = '', cls = '') {
  const outro = !prontas.some(([v]) => v === vale);
  return `<div class="seg mini${cls}" data-sc-grade role="radiogroup" aria-label="${rotulo}">${prontas.map(([v, t]) =>
    `<button class="${v === vale ? 'on' : ''}" role="radio" aria-checked="${v === vale}" data-a="${acao}" data-v="${v}">${ic(v ? 'calendar' : 'x', 'ic-s')}${t}</button>`).join('')}${
    btOutro(outro, `role="radio" aria-checked="${outro}" data-a="${acao}" data-v="${outro ? vale : 10}"`)}</div>${
    outro ? numOutro(vale, `data-outro-dias="${k}" aria-label="A cada quantos dias"`, { antes, depois: vale === 1 ? 'dia' : 'dias' }) : ''}`;
}
// 1.152.0: Se cair no fim de semana, no fixo novo (Todo mês, Todo ano, Outro) e no que já existe (vale no Salvar todos os meses).
// O exemplo é a próxima vez que o dia cai num sábado, domingo ou feriado (1.165.0), a partir do mês da data.
function campoFds(f, r) {
  const v = FDS.includes(f.fds) ? f.fds : '', passo = r ? mesesFixo(r) : mesesForm(f);
  const dia = r ? +r.dia || 1 : +String(f.data).slice(8, 10) || 1, ym0 = ymDe(f.data);
  const b = (k, icone, txt) => `<button class="${v === k ? 'on' : ''}" data-a="lf-set" data-k="fds" data-v="${k}">${ic(icone, 'ic-s')}${txt}</button>`;
  let ex = '';
  for (let k = 0; v && !ex && k < (passo > 1 ? 8 : 12); k++) {
    const ym = addYm(ym0, k * passo), d0 = dataNoMes(ym, dia), w = pData(d0).getDay(), fer = feriado(d0);
    if (diaUtil(d0)) continue;
    const d1 = ajustaFds(d0, v), ano = ym.slice(0, 4) !== iso(hoje()).slice(0, 4) ? ` de ${ym.slice(0, 4)}` : '';
    ex = `Em ${MESES_LONGOS[+ym.slice(5) - 1]}${ano}, o dia ${+d0.slice(8)} ${fer && w !== 0 && w !== 6 ? `é feriado (${fer})` : `cai num ${DIAS_LONGOS[w]}`}: fica para ${DIAS_LONGOS[pData(d1).getDay()]}, ${+d1.slice(8)}${d1.slice(0, 7) !== d0.slice(0, 7) ? ` de ${MESES_LONGOS[+d1.slice(5, 7) - 1]}` : ''}.`;
  }
  const mudou = r && v !== (FDS.includes(r.fds) ? r.fds : '');
  return `<div class="campo lf-fds"><div class="lbl">Se cair no fim de semana ou feriado</div><div class="seg mini" style="margin:0">
    ${b('', 'calendar', 'No mesmo dia')}${b('seg', 'chev', 'No dia útil seguinte')}${b('sex', 'back', 'No dia útil anterior')}</div>
    ${ex || mudou ? `<div class="ajuda">${ex}${ex && mudou ? ' ' : ''}${mudou ? `Vale no ${nomesFixo(passo)[2]}.` : ''}</div>` : ''}</div>`;
}
function montarFormLanc() {
  const f = LF, rec = f.tipo === 'receita', hj = iso(hoje());
  const cats = [...S.d.categorias, ...f.catsNovas].filter(c => c.tipo === f.tipo);
  const conta = contaDe(f.conta);
  const vinc = !rec && f.vinculo ? recPorId().get(f.vinculo) : null;
  const noCartao = !vinc && f.cartao && conta?.cartao;
  // a compra paga que não mudou de dia, de conta nem de cartão continua na fatura em que foi paga
  const dc = noCartao && f.pago && f.faturaPaga && f.faturaPaga[0] === chavePago(f) ? f.faturaPaga[1] : dataCaixa({ data: f.data, conta: f.conta, cartao: noCartao, grupo: f.grupo, parcela: f.parcela });
  if (!f.pagoMexido) f.pago = !f.id && !rec && f.aporte ? false : dc <= hj;
  const r = f.recorrencia ? S.d.recorrencias.find(x => x.id === f.recorrencia) : null;
  const err = k => f.erros[k] ? ' erro' : '';
  const msg = k => f.erros[k] ? `<div class="msg-erro">${f.erros[k]}</div>` : '';
  const apo = !rec && !!f.aporte;
  const titulo = f.ajuste ? 'Ajuste de saldo' : f.confirmando ? 'Confirmar recebimento' : f.id ? (rec ? 'Recebimento' : apo ? 'Aporte' : 'Despesa') : (rec ? 'Novo recebimento' : apo ? 'Novo aporte' : 'Nova despesa');
  // 1.192.0 (o dono: "os nomes principais de algo nunca podem ser retraidos, pois eles são o minimo básico, revisar em todos
  // os APPS"; "deixar o nome por primeiro"): em toda janela, o nome (aqui, a Descrição) antes do Trazer e do resto
  const sugest = [...new Set(S.d.lancamentos.filter(l => l.tipo === f.tipo && !l.ajuste).map(l => l.descricao))].slice(-60);
  let c = `<div class="campo"><label for="lf-desc">Descrição</label><textarea id="lf-desc" class="inp grow" rows="1" data-lf="descricao" placeholder="${rec ? 'Ex.: Salário, Pix do João' : apo ? 'Ex.: Aporte nos investimentos, Tesouro do mês' : 'Ex.: Mercado, Aluguel, iFood'}" data-sug="dl-desc" autocomplete="off">${esc(f.descricao)}</textarea>
    <datalist id="dl-desc">${sugest.map(n => `<option value="${esc(n)}">`).join('')}</datalist></div>`;
  // 1.148.0 (o dono, com o print do Novo aporte: "Veja que aporte não trás a parte da IA, deve trazer também"): também no
  // Novo aporte (a leitura do caixa já entende «apliquei 500 no CDB»: a saída como aporte e o investimento)
  if (!f.id && !f.ajuste) c += tilesIA('caixa');
  if (!f.id) {
    // 1.140.0 (o dono: "revisar o gerencia pois parece que você não aplicou os padrões"): toda escolha num campo com título
    c += `<div class="campo"><div class="lbl">Tipo</div><div class="seg tipo-seg" style="margin:0"><button class="${!rec && !apo ? 'on sai-on' : ''}" data-a="lf-tipo" data-v="despesa">${ic('minus', 'ic-s')}Despesa</button>
      <button class="${rec ? 'on ent-on' : ''}" data-a="lf-tipo" data-v="receita">${ic('plus', 'ic-s')}Recebimento</button>
      <button class="${apo ? 'on apo-on' : ''}" data-a="lf-tipo" data-v="aporte">${ic('wallet', 'ic-s')}Aporte</button></div></div>`;
    if (apo) c += `<div class="aviso-fixo">${ic('wallet', 'ic-s')}<span>${repeteFixo(f) ? 'Entra no aporte por mês da projeção.' : 'Para entrar na projeção, escolha Todo mês.'}</span></div>`;
  }
  const nomesR = r && nomesFixo(mesesFixo(r));
  if (r && r.aporte) c += `<div class="aviso-fixo">${ic('wallet', 'ic-s')}<span>Aporte nos seus investimentos, ${quandoFixo(r)}${fdsTxt(r)}. Valor padrão ${brl(r.valor)}; ele soma o aporte por mês da projeção na aba Invest.</span></div>`;
  else if (r && r.vinculo && !rec) c += `<div class="aviso-fixo">${ic('repeat', 'ic-s')}<span>Gasto fixo, descontado de ${esc(recPorId().get(r.vinculo)?.descricao || 'um recebimento')} ${cadaTxt(mesesFixo(r))}. Valor padrão ${brl(r.valor)}.</span></div>`;
  else if (r) c += `<div class="aviso-fixo">${ic('repeat', 'ic-s')}<span>${rec ? 'Recebimento' : 'Gasto'} fixo, ${quandoFixo(r)}${fdsTxt(r)}. ${!rec && r.id === S.luzFixo ? 'O valor vem do consumo de energia.' : rec && horasCfg().ligado && r.id === horasCfg().fixo ? 'O valor vem das horas que você lança.' : `Valor padrão ${brl(r.valor)}.`} ${f.virtual ? `Falta confirmar ${nomesR[3]}.` : ''}</span></div>`;
  if (f.parcela) c += `<div class="aviso-fixo">${ic('calendar', 'ic-s')}<span>Parcela ${esc(f.parcela)}</span></div>`;
  const comPartes = false;
  const brutoTxt = rec && (f.descontos.length || f.descAberto) ? 'bruto' : '';
  const rotValor = f.repete === 'parcelado' ? 'Valor total' : comPartes ? 'Bruto (soma dos créditos)'
    : ['Valor', brutoTxt, r ? nomesR[0] : ''].filter(Boolean).join(' ');
  c += comPartes
    ? `<div class="campo"><div class="lbl">${rotValor}</div><div class="pref grande lido"><span>R$</span><b id="lf-bruto">${NF2.format(somaPartes(f.partes))}</b></div>${msg('valor')}</div>`
    : luzTravada(f)
      ? `<div class="campo lf-luz"><label for="lf-valor">${rotValor}</label><div class="pref grande travado"><span>R$</span><input id="lf-valor" readonly aria-readonly="true" inputmode="none" value="${f.valor ? NF2.format(f.valor) : ''}" placeholder="0,00">${ic('lock', 'ic-s')}</div>
        <div class="ajuda com-ic">${ic('zap', 'ic-s')}<span>${(f.competencia || '') > ymHoje() ? 'Estimativa pelo consumo deste mês. O valor entra sozinho quando o mês começar.' : 'Vem do consumo de energia e muda sozinho.'} Para pôr o valor da conta, marque como pago.</span></div></div>`
    : horaTravada(f)
      ? `<div class="campo lf-luz lf-hora"><label for="lf-valor">${rotValor}</label><div class="pref grande travado"><span>R$</span><input id="lf-valor" readonly aria-readonly="true" inputmode="none" value="${f.valor ? NF2.format(f.valor) : ''}" placeholder="0,00">${ic('lock', 'ic-s')}</div>
        <div class="ajuda com-ic">${ic('clock', 'ic-s')}<span>${ajudaHora(f)}</span></div></div>`
      : `<div class="campo"><label for="lf-valor">${rotValor}</label><div class="pref grande${err('valor')}"><span>R$</span><input id="lf-valor" data-lf="valor" aria-required="true" inputmode="numeric" value="${f.valor ? NF2.format(f.valor) : ''}" placeholder="0,00"></div>${msg('valor')}</div>`;
  if (!f.ajuste && !apo) {
    c += `<div class="campo"><div class="lbl">Categoria</div><div class="chips" style="margin:0">${cats.map(k =>
      `<button class="chip${f.categoria === k.id ? ' on' : ''}" data-a="lf-set" data-k="categoria" data-v="${k.id}" style="--c:${corOk(k.cor) || '#B5B9C2'}"><span class="bol"></span>${esc(k.nome)}</button>`).join('')}</div>`;
    // 1.188.0 (o dono, com o print do Novo recebimento: "Tira o nova categoria daqui"): sem o + Categoria; a categoria
    // nova é criada em Mais › Categorias
    c += `</div>`;
  }
  // 1.158.1 (o dono, com o print do Novo recebimento: "deve aparecer abaixo da categoria e nao acima"): os Descontos na fonte
  // só valem no Salário, então vêm logo depois da Categoria
  c += secaoDescontos(f);
  c += campoData('lf-data', noCartao ? (rec ? 'Data do estorno' : 'Data da compra') : 'Data', f.data, 'data-lf="data"', { tipo: 'livre' }) + (r && !f.ajuste ? campoFds(f, r) : '') + `
    <div class="campo"><div class="lbl">Situação</div>${vinc ? `<p class="vinc-st">${ic('repeat', 'ic-s')}Baixa com ${esc(vinc.descricao)}</p>` : `<div class="seg mini" style="margin:0">
      <button class="${f.pago ? 'on' : ''}" data-a="lf-pago" data-v="1">${ic('check', 'ic-s')}${rec ? (noCartao ? 'Descontado' : 'Recebido') : apo ? 'Aplicado' : 'Pago'}</button>
      <button class="${!f.pago ? 'on' : ''}" data-a="lf-pago" data-v="">${ic('clock', 'ic-s')}${rec ? (noCartao ? 'A descontar' : 'A receber') : apo ? 'A aplicar' : 'A pagar'}</button></div>`}${ajudaDesfazAporte(f)}</div>`;
  if (apo && f.pago && !f.pagoOrig) c += campoInvestimentoAporte(f);
  const recsFixos = rec || apo || f.ajuste ? [] : recebimentosFixos();
  if (recsFixos.length || vinc) {
    c += `<div class="campo"><label for="lf-vinc">Descontado de</label><select id="lf-vinc" class="inp" data-lfv="1">
      <option value="">Nenhum recebimento</option>${recsFixos.map(x => `<option value="${esc(x.id)}"${f.vinculo === x.id ? ' selected' : ''}>${esc(x.descricao)} (dia ${x.dia})</option>`).join('')}</select>
      ${vinc ? `<div class="ajuda">Fica pago junto com ${esc(vinc.descricao)}.</div>` : ''}</div>`;
  }
  if (!vinc) {
  c += `<div class="campo"><div class="lbl">${rec ? 'Onde entrou' : apo ? 'De onde sai' : 'Como pagou'}</div><div class="chips" style="margin:0">
    <button class="chip${!f.conta ? ' on' : ''}" data-a="lf-conta" data-v="">${ic('x', 'ic-s')}Sem conta</button>
    ${contas().map(k => `<button class="chip${f.conta === k.id ? ' on' : ''}" data-a="lf-conta" data-v="${k.id}" style="--c:${corOk(k.cor) || '#B5B9C2'}"><span class="bol"></span>${esc(nomeConta(k))}</button>`).join('')}</div></div>`;
  // 1.140.0 (o dono: "cadê o separador com qual cartão?"): o débito ou o cartão num campo à parte, com o título
  // 1.192.0: no recebimento, o mesmo campo diz se entrou na conta ou se é o estorno de uma compra no cartão
  if (!apo && conta?.cartao && !(rec && (f.ajuste || r))) {
    c += `<div class="campo lf-cartao-campo"><div class="lbl">${rec ? 'Na conta ou na fatura' : 'Com qual cartão'}</div><div class="seg mini" style="margin:0"><button class="${!f.cartao ? 'on' : ''}" data-a="lf-cartao" data-v="">${ic('wallet', 'ic-s')}${rec ? 'Entrou na conta' : semCartao(conta)}</button>
      <button class="${f.cartao ? 'on' : ''}" data-a="lf-cartao" data-v="1">${ic('card', 'ic-s')}${rec ? 'Estorno na fatura' : 'Cartão de crédito'}</button></div>`;
    if (noCartao) c += `<div class="ajuda">${rec ? 'Desconta da' : 'Entra na'} fatura que vence em <b>${fData(pData(dc))}</b> (fecha dia ${conta.fechamento}, vence dia ${conta.vencimento}).</div>`;
    c += `</div>`;
  }
  }
  if (!f.id) {
    const outro = f.repete === 'meses', nCada = cadaForm(f);
    c += `<div class="campo"><div class="lbl">Repetir</div><div class="seg mini" style="margin:0">
      <button class="${f.repete === 'nao' ? 'on' : ''}" data-a="lf-set" data-k="repete" data-v="nao">${ic('calendar')}Uma vez</button>
      <button class="${f.repete === 'mensal' ? 'on' : ''}" data-a="lf-set" data-k="repete" data-v="mensal">${ic('repeat')}Todo mês</button>
      <button class="${f.repete === 'anual' ? 'on' : ''}" data-a="lf-set" data-k="repete" data-v="anual">${ic('repeat')}Todo ano</button>
      <button class="${f.repete === 'parcelado' ? 'on' : ''}" data-a="lf-set" data-k="repete" data-v="parcelado">${ic('card')}Parcelado</button>
      ${btOutro(outro, 'data-a="lf-set" data-k="repete" data-v="meses"', nCada && maiuscula(cadaTxt(nCada)))}</div>`;
    if (f.repete === 'mensal') c += `<div class="ajuda">Todo dia ${+f.data.slice(8, 10)}, a partir de ${MESES_LONGOS[+f.data.slice(5, 7) - 1]}.</div>`;
    if (f.repete === 'anual') c += `<div class="ajuda">Todo ano em ${+f.data.slice(8, 10)} de ${MESES_LONGOS[+f.data.slice(5, 7) - 1]}.</div>`;
    if (outro) c += outroForm(f, 'lf', 'lf-set', ['meses', 'anos'], { erro: f.erros.cada, ajuda: nCada && pData(f.data) ? `Depois desta, em ${diaExtenso(somaMeses(f.data, nCada))}.` : '' });
    if (f.repete === 'parcelado') {
      const n = +f.vezes || 0;
      c += `<div class="duo duo-vezes"><div class="pref${err('vezes')}"><input data-lf="vezes" inputmode="numeric" value="${f.vezes || ''}" placeholder="10"><span>vezes</span></div>
        <div class="ajuda" style="margin:0;align-self:center">${n >= 2 && f.valor ? `${n}x de <b>${brl(parcelaDe(f.valor, n))}</b>` : ''}</div></div>${msg('vezes')}`;
    }
    c += `</div>`;
    if (repeteFixo(f)) c += campoFds(f, null);
  }
  c += `<div class="campo">${botaoObs(f, 'lf-obs')}
    ${f.obsAberta ? `<textarea class="inp obs-txt" data-lf="obs" rows="3" placeholder="Algo para lembrar">${esc(f.obs)}</textarea>` : ''}</div>`;
  // um gasto fixo, como uma assinatura, também dá benefícios. 1.141.0 (o dono: "se eu gastar 2 reais de comida aparecer
  // identificar benefícios… deve ser para assinaturas"; "precisa ter algum indicador de assinatura"): o Identificar só
  // no fixo da categoria Assinaturas; o Ver os benefícios, também noutro fixo que já tem algum
  if (r && !rec && !r.aporte && iaOn()) {
    const bens = botaoBen('fixo:' + r.id, ehAssinatura(f.categoria));
    if (bens) c += `<div class="campo">${bens}</div>`;
  }
  const lix = f.id ? lixeiraPe('lf-excluir') : '';
  let pe;
  // 1.131.2 (o dono: "os botões verdes de gravar, devem mostrar Adicionar, se de fato estou adicionando, se não deve mostrar
  // SALVAR"): o novo e o duplicado com o Adicionar; 1.163.0: o Adicionar e lançar outro só no novo (no duplicado, não)
  if (!f.id) pe = `${f.duplicando ? '' : botaoOutro('lf-salvar', 'Adicionar e lançar outro')}<button class="btn pri" data-a="lf-salvar">${ic('plus')}Adicionar</button>`;
  else if (f.recorrencia) pe = `${lix}<button class="btn" data-a="lf-salvar" data-v="este">${ic('calendar-days')}${(nomesR || nomesFixo(1))[1]}</button><button class="btn pri" data-a="lf-salvar" data-v="todos">${ic('calendar')}${(nomesR || nomesFixo(1))[2]}</button>`;
  else pe = `${lix}<button class="btn" data-a="lf-duplicar">${ic('copy', 'ic-s')}Duplicar</button><button class="btn pri" data-a="lf-salvar">${ic('check')}Salvar</button>`;
  return { titulo, corpo: c, pe };
}

// 1.192.0: a parcela em centavos inteiros (64,35 × 100 dá 6434,999…, e 3x saía 21,44, 21,44 e 21,47); a sobra fica na última
const parcelaDe = (v, n) => Math.floor(Math.round((+v || 0) * 100) / n) / 100;
function salvarLanc(alcance, eOutro) {
  const f = LF, travada = luzTravada(f) || horaTravada(f);
  f.erros = {};
  if (!(f.valor > 0) && !travada) f.erros.valor = 'Coloque o valor.';  // travado, o valor vem do consumo (zero no começo do mês)
  if (!f.id && f.repete === 'parcelado' && !(+f.vezes >= 2 && +f.vezes <= 120)) f.erros.vezes = 'De 2 a 120 vezes.';
  if (!f.id && f.repete === 'meses' && !cadaForm(f)) f.erros.cada = true;
  if (!pData(f.data)) f.erros.valor = f.erros.valor || 'Data inválida.';
  const aplicando = f.tipo !== 'receita' && !!f.aporte && !!f.pago && !f.pagoOrig;
  f.erroInv = aplicando && invsDoAporte().length && !invsDoAporte().some(i => i.id === f.investimento) ? 'Escolha em qual investimento o aporte foi aplicado.' : '';
  if (f.erroInv) f.erros.investimento = f.erroInv;
  if (Object.keys(f.erros).length) { pintarFolha(); return; }
  const rec = f.tipo === 'receita';
  const cats = [...S.d.categorias, ...f.catsNovas];
  const apo = !rec && !!f.aporte, noCartao = !apo && !!f.cartao && !!contaDe(f.conta)?.cartao;
  const base = {
    tipo: f.tipo, descricao: f.descricao.trim() || (apo ? 'Aporte nos investimentos' : rec && noCartao ? 'Estorno' : cats.find(c => c.id === f.categoria)?.nome || (rec ? 'Recebimento' : 'Despesa')),
    valor: round2(f.valor), categoria: f.ajuste ? '' : apo ? 'c-investimentos' : f.categoria, conta: f.conta || '',
    cartao: noCartao, data: f.data, pago: !!f.pago, obs: (f.obs || '').trim(),
  };
  if (apo) base.aporte = true;
  const invAp = aplicando ? S.d.investimentos.find(i => i.id === f.investimento) : null;
  if (apo && invAp) base.investimento = invAp.id;
  if (rec && f.repete !== 'parcelado') {
    const ld = limparDescontos(f);
    if (ld.partes.length) { base.partes = ld.partes; base.valor = somaPartes(ld.partes); }
    if (ld.descontos.length) base.descontos = ld.descontos;
  }
  if (!rec && !apo && f.vinculo && recPorId().get(f.vinculo)) {
    const rr = recPorId().get(f.vinculo);
    Object.assign(base, { vinculo: f.vinculo, conta: rr.conta || base.conta, cartao: false, pago: !!recMat().get(f.vinculo + '|' + ymDe(f.data))?.pago });
  }
  const semDesc = o => { if (!base.partes) delete o.partes; if (!base.descontos) delete o.descontos; if (!base.vinculo) delete o.vinculo; return o; };
  let recFinal = null, ridRec = rec ? f.recorrencia : null;
  const catsNovas = f.catsNovas.filter(c => c.id === f.categoria);
  const novo = !f.id;
  persistir(d => {
    let salto = 0;
    d.categorias.push(...catsNovas);
    if (apo && !d.categorias.some(c => c.id === 'c-investimentos')) d.categorias.push(clone(CATEGORIAS_PADRAO.find(c => c.id === 'c-investimentos')));
    const inv = invAp && d.investimentos.find(i => i.id === invAp.id);
    if (invAp) {
      if (!novo) conferirAporte(d, f);
      if (!inv) recusar(INV_SUMIU);
    }
    // o que entra no investimento agora: a parcela paga (a primeira) ou o valor todo
    const aplicar = x => { if (inv && x && x.pago) somarAporte(d, x, 0, inv); };
    if (novo) {
      if (repeteFixo(f)) {
        const r = { id: 'r-' + uid(), tipo: base.tipo, descricao: base.descricao, valor: base.valor, categoria: base.categoria, conta: base.conta,
          cartao: base.cartao, obs: base.obs, dia: +f.data.slice(8, 10), inicio: ymDe(f.data), fim: null };
        Object.assign(r, repeticao(mesesForm(f)));
        if (FDS.includes(f.fds)) r.fds = f.fds;
        if (base.partes) r.partes = clone(base.partes);
        if (base.descontos) r.descontos = clone(base.descontos);
        if (base.vinculo) r.vinculo = base.vinculo;
        if (apo) r.aporte = true;
        if (invAp) r.investimento = invAp.id;
        d.recorrencias.push(r);
        const mat = Object.assign({}, base, { recorrencia: r.id, competencia: ymDe(f.data) });
        if (base.pago) d.lancamentos.push(recFinal = materializar(mat)); else recFinal = mat;
        aplicar(recFinal);
        if (rec) ridRec = r.id;
      } else if (f.repete === 'parcelado') {
        const n = +f.vezes, cada = parcelaDe(base.valor, n), g = 'g-' + uid();
        for (let k = 0; k < n; k++) {
          d.lancamentos.push(Object.assign({}, base, { id: uid(), valor: k === n - 1 ? round2(base.valor - cada * (n - 1)) : cada,
            data: somaMeses(f.data, k), parcela: `${k + 1}/${n}`, grupo: g, pago: k === 0 ? base.pago : false }));
        }
        aplicar(d.lancamentos.at(-n));
      } else {
        d.lancamentos.push(Object.assign({ id: uid() }, base));
        aplicar(d.lancamentos.at(-1));
        // recebimento de uma vez só (recibo lido): o plano de saúde e os outros descontos conferidos no líquido viram
        // despesas no mesmo dia e na mesma conta, para o caixa bater com o recibo
        if (rec) for (const n of (f.ligadosNovos || []).filter(x => x.sel && x.valor > 0)) {
          d.lancamentos.push({ id: uid(), tipo: 'despesa', descricao: n.descricao, valor: round2(n.valor), categoria: n.categoria || '', conta: base.conta || '', cartao: false,
            data: base.data, pago: !!base.pago, obs: '' });
        }
      }
      if (rec && ridRec && recFinal) { criarLigados(d, f, ridRec, recFinal); baixaVinculados(d, recFinal); }
      return;
    }
    if (f.recorrencia && alcance === 'todos') {
      const r = d.recorrencias.find(x => x.id === f.recorrencia), antes = r ? clone(r) : null, ymc = f.competencia || ymDe(f.data);
      // um fixo do dia 31 aparece no dia 30 num mês de 30 dias (e o do sábado, na segunda): se a data não mudou, o dia do
      // fixo continua o mesmo
      const igual = r && dataFixo(r, ymc) === f.data, dia = igual ? r.dia : +f.data.slice(8, 10);
      const mudouData = r && f.data !== (f.virtual ? dataFixo(r, ymc) : d.lancamentos.find(y => y.id === f.id)?.data);
      if (mudouData && mesesFixo(r) > 1) salto = difYm(ymc, ymDe(f.data));
      if (r) semDesc(Object.assign(r, { descricao: base.descricao, valor: travada ? r.valor : base.valor, categoria: base.categoria, conta: base.conta, cartao: base.cartao, obs: base.obs, dia },
        base.partes ? { partes: clone(base.partes) } : {}, base.descontos ? { descontos: clone(base.descontos) } : {}, base.vinculo ? { vinculo: base.vinculo } : {}));
      if (r) {
        if (FDS.includes(f.fds)) r.fds = f.fds; else delete r.fds;
        // 1.152.0: mudou o dia ou o fim de semana: este mês (se a data era a do fixo) e os já lançados e não pagos seguem
        if (salto) andarFixo(d, antes, r, ymc, salto);
        else if (antes.dia !== r.dia || (antes.fds || '') !== (r.fds || '')) {
          if (igual) base.data = dataFixo(r, ymc);
          realinharFixo(d, antes, r, ymc);
        }
      }
    }
    const mat = Object.assign({}, base, { recorrencia: f.recorrencia, competencia: salto ? addYm(f.competencia, salto) : f.competencia });
    if (f.virtual) {
      if (alcance === 'este' || base.pago) d.lancamentos.push(recFinal = materializar(mat)); else recFinal = mat;
    } else {
      const x = d.lancamentos.find(y => y.id === f.id), tinha = x && apo ? aplicadoDe(x) : 0;
      if (x) semDesc(Object.assign(x, base));
      if (tinha && !x.pago) somarAporte(d, x, tinha, d.investimentos.find(i => i.id === x.investimento));  // voltou para a aplicar
      recFinal = x;
    }
    aplicar(recFinal);
    if (rec && ridRec && recFinal) { criarLigados(d, f, ridRec, recFinal); baixaVinculados(d, recFinal); }
  }, novo ? (repeteFixo(f) ? (apo ? `Aporte cadastrado: ${cadaTxt(mesesForm(f))}, também na projeção` : `Fixo cadastrado: aparece ${cadaTxt(mesesForm(f))}`) : f.repete === 'parcelado' ? `${f.vezes} parcelas lançadas` : 'Lançado') : 'Salvo').then(ok => {
    if (!ok) return;
    if (eOutro) {
      LF = Object.assign({}, LF, { id: null, valor: 0, descricao: '', obs: '', obsAberta: false, repete: 'nao', erros: {}, pagoMexido: false, catsNovas: [], partes: [], descontos: [], descAberto: false, recibo: null, ligadosNovos: [], recorrencia: null, virtual: false });
      depoisDoOutro('#lf-desc');
    } else fecharFolha();
  });
}

function excluirLanc() {
  const f = LF;
  const removerReal = (d, id) => { d.lancamentos = d.lancamentos.filter(x => x.id !== id); };
  if (f.recorrencia) {
    // apagar um fixo: só esta vez, parar daqui para frente (fica o que já foi) ou apagar o fixo inteiro com o que ele lançou
    const ym = f.competencia, rid = f.recorrencia;
    const passo = mesesFixo(S.d.recorrencias.find(x => x.id === rid) || {}), anual = passo === 12;
    const lancados = S.d.lancamentos.filter(x => x.recorrencia === rid && !x.pulado).length;
    const mes = passo > 1 ? nomeMes(ym) : MESES_LONGOS[+ym.slice(5) - 1];
    escolher({
      titulo: 'Apagar fixo', texto: `<b>${esc(f.descricao)}</b> é ${f.tipo === 'receita' ? 'um recebimento' : 'um gasto'} fixo, ${cadaTxt(passo)}. O que você quer apagar?`,
      opcoes: [
        { rotulo: anual ? `Só o de ${ym.slice(0, 4)}` : `Só o de ${mes}`, acao: () => persistir(d => {
          if (f.virtual) d.lancamentos.push(materializar(Object.assign({}, f, { recorrencia: rid, competencia: ym }), { pulado: true }));
          else { const x = d.lancamentos.find(y => y.id === f.id); if (x) x.pulado = true; }
        }, anual ? 'Apagado deste ano' : 'Apagado deste mês', true) },
        { rotulo: `Parar a partir de ${mes}`, acao: () => persistir(d => {
          const r = d.recorrencias.find(x => x.id === rid);
          if (r) { if (ym <= r.inicio) d.recorrencias = d.recorrencias.filter(x => x.id !== r.id); else r.fim = addYm(ym, -1); }
          d.lancamentos = d.lancamentos.filter(x => !(x.recorrencia === rid && x.competencia >= ym && !x.pago));
        }, 'Fixo encerrado: o que já foi lançado continua', true) },
        { rotulo: lancados ? `Apagar o fixo e o que ele já lançou (${lancados})` : 'Apagar o fixo', perigo: true, acao: () => persistir(d => {
          d.recorrencias = d.recorrencias.filter(x => x.id !== rid);
          d.lancamentos = d.lancamentos.filter(x => x.recorrencia !== rid);
          // despesas descontadas deste recebimento ficam por conta própria
          for (const x of [...d.recorrencias, ...d.lancamentos]) if (x.vinculo === rid) delete x.vinculo;
        }, 'Fixo apagado', true) },
      ],
    });
  } else if (f.grupo) {
    escolher({
      titulo: 'Apagar parcela', texto: `<b>${esc(f.descricao)}</b>, parcela ${esc(f.parcela || '')}.`,
      opcoes: [
        { rotulo: 'Só esta parcela', acao: () => persistir(d => removerReal(d, f.id), 'Parcela apagada', true) },
        { rotulo: 'Esta e as próximas', perigo: true, acao: () => persistir(d => { d.lancamentos = d.lancamentos.filter(x => !(x.grupo === f.grupo && x.data >= f.data)); }, 'Parcelas apagadas', true) },
      ],
    });
  } else {
    confirmar({ titulo: 'Apagar lançamento?', texto: `<b>${esc(f.descricao)}</b>, ${brl(f.valor)}. Uma cópia fica em Versões anteriores.`, botao: 'Apagar', perigo: true,
      acao: () => persistir(d => removerReal(d, f.id), 'Lançamento apagado', true) });
  }
}

/* --------- confirmar pagamento, fatura e ajuste */
let PG = null;
// chat: aberto pelo Editar de uma conta que a IA propôs pagar (por cima da conversa, e volta para ela)
function abrirPagar(id, chat, valor) {
  const l = acharLanc(id);
  if (!l) return;
  const r = l.recorrencia ? S.d.recorrencias.find(x => x.id === l.recorrencia) : null;
  PG = { l, valor: valor > 0 ? valor : +l.valor || 0, inv: l.investimento || r?.investimento || '', chat: chat || null };
  if (PG.inv && !S.d.investimentos.some(i => i.id === PG.inv)) PG.inv = '';
  abrirFolha(() => ({
    titulo: ehRec(l) ? 'Confirmar recebimento' : ehAporte(l) ? 'Confirmar aporte' : 'Confirmar pagamento',
    corpo: `<p class="da-intro"><b style="color:var(--text)">${esc(l.descricao)}</b> · ${fData(pData(l.dc || l.data))}${r ? ` · fixo, padrão ${brl(r.valor)}` : ''}</p>
      <div class="campo"><label for="pg-v">Quanto ${ehRec(l) ? 'entrou' : ehAporte(l) ? 'você aplicou' : 'saiu'}</label><div class="pref grande"><span>R$</span><input id="pg-v" data-pg="valor" inputmode="numeric" value="${NF2.format(PG.valor)}"></div>
      ${r ? `<div class="ajuda">${mesesFixo(r) > 1 ? 'As próximas vezes' : 'Os próximos meses'} continuam com ${brl(r.valor)}.</div>` : ''}</div>
      ${ehAporte(l) ? campoInvestimentoAporte({ get investimento() { return PG.inv; }, set investimento(x) { PG.inv = x; }, valor: PG.valor, erroInv: PG.erroInv }, 'pg-inv') : ''}`,
    pe: `<button class="btn pri" data-a="pg-ok">${ic('check')}${ehRec(l) ? 'Recebi' : ehAporte(l) ? 'Apliquei' : 'Paguei'}</button>`,
  }), null, !!chat);
}
function confirmarPagar() {
  const { l, valor } = PG;
  if (!(valor > 0)) { toast('Coloque o valor.'); return; }
  const apo = ehAporte(l), inv0 = apo && PG.inv ? S.d.investimentos.find(i => i.id === PG.inv) : null;
  if (apo && !inv0 && invsDoAporte().length) { PG.erroInv = 'Escolha em qual investimento o aporte foi aplicado.'; pintarFolha(); return; }
  const chat = PG.chat;
  persistir(d => mutPagar(d, l, valor, inv0), ehRec(l) ? 'Recebimento confirmado' : inv0 ? `Aplicado em ${inv0.nome}` : apo ? 'Aporte confirmado' : 'Pagamento confirmado')
    .then(ok => { if (!ok) return; if (chat) { fecharFolha(false, true); marcarAcaoChat(chat.id, chat.chave); } else fecharFolha(); });
}
// 1.192.0: o mesmo aporte (o lançamento, ou o fixo do mês) confirmado nos dois aparelhos somava duas vezes no investimento
function conferirAporte(d, l) {
  const x = d.lancamentos.find(y => l.recorrencia ? y.recorrencia === l.recorrencia && y.competencia === l.competencia : y.id === l.id);
  if (x && x.pago && !x.pulado) recusar('Esse aporte já foi confirmado em outro aparelho.', true);
}
// paga (ou recebe) um lançamento, ou o fixo do mês ainda não lançado; com investimento, o aporte soma nele
function mutPagar(d, l, valor, inv0) {
  let x;
  if (inv0) { conferirAporte(d, l); if (!d.investimentos.some(i => i.id === inv0.id)) recusar(INV_SUMIU); }
  if (l.virtual) d.lancamentos.push(x = materializar(l, { valor: round2(valor), pago: true }));
  else { x = d.lancamentos.find(y => y.id === l.id); if (x) Object.assign(x, { pago: true, valor: round2(valor) }); }
  baixaVinculados(d, x);
  if (inv0 && x) somarAporte(d, x, aplicadoDe(l), d.investimentos.find(i => i.id === inv0.id));
}
// a fatura pela chave (conta|vencimento): no mês do caixa do vencimento (com O mês fecha no dia 10, a de 05/12 é de novembro)
function faturaPorChave(k) {
  const dc = String(k).split('|')[1] || '';
  if (!pData(dc)) return null;
  const ym = compYm(dc.slice(0, 10));
  return faturasDe(lancamentosEntre(ym, ym)).find(x => x.k === k);
}
/* 1.200.0 (GE-R42): a janela confere a fatura com o banco. O Total no banco já vem com o do app; com outro, ela diz quanto falta ou
   sobra aqui e mostra as compras, e a diferença entra na fatura como um lançamento (dif_fatura; a dif_da_fatura do integracao.py) */
let PF = null;
// chat: a fatura que a IA propôs pagar (por cima da conversa, e volta para ela), com o valor que a pessoa disse
function pagarFatura(k, chat, valor) {
  const f0 = faturaPorChave(k);
  if (!f0) return;
  const dc = pData(k.split('|')[1]);
  if (!(f0.total > 0)) {  // só o que o cartão devolve: nada a conferir
    confirmar({
      titulo: 'Pagar fatura', botao: 'Paguei a fatura',
      texto: `Fatura <b>${esc(nomeConta(contaDe(f0.conta)))}</b> que vence em ${fData(dc)}: <b>${brl(f0.total)}</b> em ${itensFatura(f0)}. Todas ficam pagas.`,
      acao: () => persistir(d => mutPagarFatura(d, k, null), 'Fatura paga', true),
    });
    return;
  }
  PF = { k, valor: round2(valor > 0 ? valor : f0.total), compras: false, chat: chat || null };
  abrirFolha(() => {
    const f = faturaPorChave(k) || f0;
    return {
      titulo: 'Pagar fatura',
      corpo: `<p class="da-intro"><b style="color:var(--text)">${esc(nomeConta(contaDe(f.conta)))}</b> · vence em ${fData(dc)}<br>${brl(f.total)} em ${itensFatura(f)}</p>
        <div class="campo"><label for="pf-v">Total no banco</label><div class="pref grande"><span>R$</span><input id="pf-v" data-pf="valor" inputmode="numeric" value="${NF2.format(PF.valor)}"></div>
          <div id="pf-dif">${difFaturaHTML(f)}</div></div>`,
      pe: `<button class="btn pri" data-a="pf-ok">${ic('check')}Paguei a fatura</button>`,
    };
  }, () => { PF = null; }, !!chat);
}
const difFatura = f => PF.valor > 0 ? round2(PF.valor - f.total) : 0;
function difFaturaHTML(f) {
  const dif = difFatura(f), v = Math.abs(dif);
  if (!dif) return '';
  const itens = f.itens.toSorted((x, y) => x.data < y.data ? -1 : 1), pode = dif < 0 ? sobrasFatura(itens, v) : new Set();
  const lista = [...itens.filter(l => pode.has(l)), ...itens.filter(l => !pode.has(l))];
  return `<div class="ajuda">${dif > 0 ? (v < 2 ? 'Falta' : 'Faltam') : (v < 2 ? 'Sobra' : 'Sobram')} <b>${brl(v)}</b> aqui. Ao pagar, essa diferença entra na fatura.</div>
    <button type="button" class="btn larga pf-ver" data-a="pf-compras" aria-expanded="${PF.compras}">${ic('card')}${PF.compras ? 'Esconder as compras' : 'Ver as compras'}</button>
    ${PF.compras ? `<div class="pf-compras">${lista.map(l => linhaLanc(l, true, { tag: pode.has(l) ? 'Pode ser esta' : '' })).join('')}</div>` : ''}`;
}
// o que pode estar sobrando na fatura: a compra repetida (a segunda) e a que tem o valor que sobra
function sobrasFatura(itens, v) {
  const ls = itens.filter(l => !ehRec(l));
  return new Set(ls.filter((l, i) => pareceLancado(ls.slice(0, i), l) || Math.abs((+l.valor || 0) - v) < 0.01));
}
// paga a fatura inteira; com o total do banco (banco), a diferença entra nela. Pela chave: o mut pode rodar de novo sobre o que
// outro aparelho gravou (S.d já é o de lá), e o total é o dessa hora
function mutPagarFatura(d, k, banco) {
  const f = faturaPorChave(k);
  if (!f || f.itens.every(l => l.pago)) recusar('Essa fatura não está mais em aberto.', true);
  for (const l of f.itens) {
    if (l.pago) continue;
    if (l.virtual) d.lancamentos.push(materializar(l, { pago: true }));
    else { const x = d.lancamentos.find(y => y.id === l.id); if (x) x.pago = true; }
  }
  const dif = banco > 0 ? round2(banco - f.total) : 0;
  if (!dif) return;
  const tipo = dif > 0 ? 'despesa' : 'receita', cat = dif > 0 ? 'c-outros-gastos' : 'c-outros-receb';
  d.lancamentos.push({ id: uid(), tipo, descricao: 'Diferença da fatura', valor: Math.abs(dif), categoria: d.categorias.some(c => c.id === cat) ? cat : '',
    conta: f.conta, cartao: true, data: diaNaFatura(contaDe(f.conta), f.dc), pago: true, fatura: f.dc, dif_fatura: true, obs: '' });
}
// o último dia, até hoje, que cai na fatura que vence em dc (o dia_na_fatura do calc.py)
function diaNaFatura(c, dc) {
  const v = pData(dc), hj = hoje();
  for (const de of [v < hj ? v : hj, v])
    for (let n = 0; n < 75; n++) { const d = new Date(de.getFullYear(), de.getMonth(), de.getDate() - n); if (faturaDe(c, d) === dc) return iso(d); }
  return dc;
}
function confirmarFatura() {
  const { k, valor, chat } = PF;
  if (!(valor > 0)) { toast('Coloque o total que está no banco.'); return; }
  persistir(d => mutPagarFatura(d, k, valor), 'Fatura paga', true)
    .then(ok => { if (!ok) return; if (chat) { fecharFolha(false, true); marcarAcaoChat(chat.id, chat.chave); } else fecharFolha(); });
}
let AJ = null;
// o saldo pode estar negativo: o campo mostra o sinal, e Positivo/Negativo troca (no teclado numérico do celular não há "−")
const ajTexto = () => (AJ.neg && AJ.abs ? '-' : '') + (AJ.abs || AJ.neg ? NF2.format(AJ.abs) : '');
function abrirAjuste() {
  const v = round2(saldoCaixa());
  AJ = { abs: Math.abs(v), neg: v < 0, get valor() { return this.neg ? -this.abs : this.abs; } };
  abrirFolha(() => ({
    titulo: 'Ajustar saldo',
    corpo: `<div class="campo"><label for="aj-v">Quanto você tem em conta hoje, somando tudo</label><div class="pref grande"><span>R$</span><input id="aj-v" data-aj="valor" inputmode="numeric" value="${ajTexto()}"></div>
      <div class="seg aj-sinal">${[['+', 'Positivo'], ['-', 'Negativo']].map(([k, n]) => `<button class="${(k === '-') === AJ.neg ? 'on' : ''}" data-a="aj-sinal" data-v="${k}">${ic(k === '-' ? 'minus' : 'plus', 'ic-s')}${n}</button>`).join('')}</div>
      <div class="ajuda">A diferença entra como "Ajuste de saldo", fora das entradas, saídas e categorias.</div></div>`,
    pe: `<button class="btn pri" data-a="aj-ok">${ic('sliders')}Ajustar</button>`,
  }));
}
function confirmarAjuste() {
  const alvo = AJ.valor, falta = () => round2(alvo - saldoCaixa());
  if (Math.abs(falta()) < 0.01) { fecharFolha(); toast('O saldo já está certo.'); return; }
  persistir(d => {
    const dif = falta();  // com o que outro aparelho gravou agora (S.d já é o dele)
    if (Math.abs(dif) >= 0.01) d.lancamentos.push({ id: uid(), tipo: dif > 0 ? 'receita' : 'despesa', descricao: 'Ajuste de saldo', valor: Math.abs(dif), categoria: '', conta: '', cartao: false,
      data: iso(hoje()), pago: true, ajuste: true, obs: '' });
  }, 'Saldo ajustado').then(ok => { if (ok) fecharFolha(); });
}

/* --------- categoria */
let FC = null;
// uma categoria nova: a próxima cor que nenhuma usa
function categoriaNova(tipo) {
  const usadas = S.d.categorias.map(x => x.cor);
  return { id: null, nome: '', tipo: tipo || 'despesa', cor: CORES_BANCO.find(x => !usadas.includes(x)) || CORES_BANCO[0] };
}
// 1.166.0: em que gasto a categoria conta nos indicadores do CorrerIA (mercado, farmácia e combustível, mês a mês); o
// Automático vai pelo nome dela e, se o nome não diz, pela descrição de cada gasto
function campoIndicador() {
  const v = FC.indicador || '', k0 = indicadorPeloNome(FC.nome), auto = k0 && IND_NOMES.find(([k]) => k === k0);
  return `<div class="campo"><div class="lbl">No CorrerIA</div><div class="chips cat-ind">${IND_NOMES.map(([k, n]) =>
    `<button class="chip${v === k ? ' on' : ''}" data-a="cat-ind" data-v="${k}" aria-pressed="${v === k}">${ic(k === '' ? 'auto' : k === 'nenhum' ? 'x' : 'chart-column', 'ic-s')}${k === '' && auto ? `${n} (${auto[1]})` : n}</button>`).join('')}</div>
    <div class="ajuda com-ic">${ic('info', 'ic-s')}<span>Em que gasto ela conta nos números que o CorrerIA compara mês a mês.</span></div></div>`;
}
function abrirCategoria(id, tipo) {
  const c = id && S.d.categorias.find(x => x.id === id);
  FC = c ? clone(c) : categoriaNova(tipo);
  FC.erro = '';
  abrirFolha(() => {
    const n = FC.id ? S.d.lancamentos.filter(l => l.categoria === FC.id).length + S.d.recorrencias.filter(r => r.categoria === FC.id).length : 0;
    const fixa = FC.id === SALARIO;
    return {
      titulo: FC.id ? 'Editar categoria' : 'Nova categoria',
      // 1.142.0 (o dono: "nome acima, tipo embaixo")
      corpo: `${fixa ? `<div class="campo"><label for="cat-nome">Nome</label><div class="pref travado"><input id="cat-nome" readonly aria-readonly="true" value="Salário">${ic('lock', 'ic-s')}</div>
          <div class="ajuda com-ic">${ic('info', 'ic-s')}<span>Categoria fixa: os Descontos na fonte valem só nela. Muda só a cor.</span></div></div>`
        : `<div class="campo"><label for="cat-nome">Nome</label><textarea id="cat-nome" rows="1" class="inp grow${FC.erro ? ' erro' : ''}" data-fc="nome" aria-required="true" placeholder="${FC.tipo === 'despesa' ? 'Ex.: Farmácia, Viagens' : 'Ex.: Aluguel recebido'}" autocomplete="off">${esc(FC.nome)}</textarea>${FC.erro ? `<div class="msg-erro">${FC.erro}</div>` : ''}</div>`}
        ${FC.id ? '' : `<div class="campo"><div class="lbl">Tipo</div><div class="seg" style="margin:0"><button class="${FC.tipo === 'despesa' ? 'on' : ''}" data-a="cat-tipo" data-v="despesa">${ic('minus')}Gasto</button><button class="${FC.tipo === 'receita' ? 'on' : ''}" data-a="cat-tipo" data-v="receita">${ic('plus')}Recebimento</button></div></div>`}
        <div class="campo dobra-c" data-dobra="cat-cor"><div class="lbl">Cor<span class="fl-val cor-val" style="--c:${FC.cor}" aria-hidden="true"></span></div>${etiquetasCor(corNaPaleta(FC.cor), 'cat-cor', 'Cor da categoria')}</div>
        ${S.d.ajustes.correria === true && FC.tipo === 'despesa' ? campoIndicador() : ''}
        ${n ? `<p style="color:var(--muted);margin:0">${plural(n, 'lançamento usa', 'lançamentos usam')} esta categoria.</p>` : ''}`,
      pe: `${FC.id && !fixa ? lixeiraPe('cat-excluir') : ''}${FC.id ? '' : botaoOutro('cat-salvar')}<button class="btn pri" data-a="cat-salvar">${FC.id ? `${ic('check')}Salvar` : `${ic('plus')}Adicionar`}</button>`,
    };
  });
}

/* ------------------------------------------------------------------ imagens e leitura por IA */
const DEMO_FOTOS = {};
const fotoSrc = n => DEMO ? (DEMO_FOTOS[n] || '') : 'fotos/' + encodeURIComponent(n);

function lerArquivo(file) {
  return new Promise((res, rej) => { const r = new FileReader(); r.onload = () => res(r.result); r.onerror = () => rej(new Error('Não consegui ler o arquivo.')); r.readAsDataURL(file); });
}
async function imagemJPG(file, max = 1600) {
  const url = URL.createObjectURL(file);
  try {
    const img = await new Promise((res, rej) => { const i = new Image(); i.onload = () => res(i); i.onerror = () => rej(new Error('Não consegui abrir a imagem.')); i.src = url; });
    const k = Math.min(1, max / Math.max(img.naturalWidth, img.naturalHeight));
    const cv = document.createElement('canvas');
    cv.width = Math.max(1, Math.round(img.naturalWidth * k)); cv.height = Math.max(1, Math.round(img.naturalHeight * k));
    const g = cv.getContext('2d'); g.fillStyle = '#fff'; g.fillRect(0, 0, cv.width, cv.height); g.drawImage(img, 0, 0, cv.width, cv.height);
    return cv.toDataURL('image/jpeg', 0.86);
  } finally { URL.revokeObjectURL(url); }
}
function escolherArquivo(accept, capture) {
  return new Promise(res => {
    const inp = document.createElement('input');
    inp.type = 'file'; inp.accept = accept; inp.style.display = 'none';
    if (capture) inp.setAttribute('capture', 'environment');
    inp.onchange = () => { res(inp.files && inp.files[0]); inp.remove(); };
    document.body.appendChild(inp); inp.click();
  });
}
async function enviarFoto(file) {
  const jpg = await imagemJPG(file);
  const r = await api.foto(jpg);
  if (DEMO) DEMO_FOTOS[r.arquivo] = jpg;
  return r.arquivo;
}

// o rendimento em palavras, ao lado do título fechado: 110% do CDI, CDI + 1,5% a.a., Prefixado 13,5% a.a., Poupança
function rendTexto(ix, taxa) {
  if (!ix.taxa || taxa === '' || taxa == null || isNaN(taxa)) return ix.nome;
  const t = String(taxa).replace('.', ',');
  return ix.pre ? `${ix.pre} ${t}${ix.suf}` : ix.id === 'cdi_pct' ? `${t}${ix.suf}` : `${ix.nome} ${t}${ix.suf}`;
}
// Observação do lançamento e do investimento (1.74.1): o título com o ícone e a seta no fim, como os campos que fecham;
// fechada, a primeira linha ao lado
function botaoObs(f, acao) {
  const t = String(f.obs || '').trim().split('\n')[0];
  return `<button class="abre ttl${f.obsAberta ? ' on' : ''}" data-a="${acao}" aria-expanded="${!!f.obsAberta}">${ic(iconeCampo('Observação'), 'ic-s campo-ic')}<span>Observação</span>${!f.obsAberta && t ? `<span class="fl-val">· ${esc(t)}</span>` : ''}</button>`;
}

/* --------- imagens no formulário de investimento */
// Imagens guardadas com o investimento: só guardar, sem IA (como combinado). Quem lê com IA é o Ler com IA do Adicionar.
function fotosFormHTML() {
  const fotos = F.fotos || [];
  return `<div class="campo dobra-c" data-dobra="inv-fotos"><div class="lbl">Imagens guardadas${fotos.length ? `<span class="fl-val">· ${plural(fotos.length, 'imagem', 'imagens')}</span>` : ''}</div><div class="fotos">
    ${fotos.map(n => `<div class="foto"><img src="${fotoSrc(n)}" alt="Imagem do investimento" width="96" height="96" loading="lazy" decoding="async" data-a="foto-ver" data-v="${esc(n)}">
      <button class="foto-x" data-a="f-foto-rm" data-v="${esc(n)}" aria-label="Tirar foto da lista">${ic('x', 'ic-s')}</button></div>`).join('')}
    <button class="foto add" data-a="f-foto-add">${ic('camera')}<span>Guardar</span></button></div>
    <div class="ajuda">Comprovante, print ou extrato.</div></div>`;
}
function verFoto(n) {
  abrirFolha(() => ({ titulo: 'Imagem', corpo: `<img class="foto-grande" src="${fotoSrc(n)}" alt="Imagem do investimento" decoding="async" fetchpriority="high">` }), null, true);
}
function bancoPorNome(nome, d = S.d) {
  const n = semAcento(nome);
  if (!n) return null;
  return d.bancos.find(b => semAcento(b.nome) === n) || d.bancos.find(b => semAcento(b.nome).includes(n) || n.includes(semAcento(b.nome)));
}
const semAcento = s => String(s || '').normalize('NFD').replace(/[̀-ͯ]/g, '').toLowerCase().trim();

/* --------- leitor por IA (caixa e investimentos) */
let IAS = null;
/* ------------------------------------------------------------------ Falar (como no CronologIA e no ResolvIA) */
// O microfone grava PCM cru, 16 kHz, 16 bits, mono (o que a fala para texto do Home Assistant recebe, igual ao Assist).
// O servidor manda para o assistente de voz preferido e o texto passa pela mesma leitura por IA de uma mensagem colada.
const VOZ_TAXA = 16000, VOZ_MAX_S = 120;
class Gravador {
  constructor(aoNivel) { this.aoNivel = aoNivel; this.pedacos = []; this.total = 0; this.taxa = VOZ_TAXA; }
  async start() {
    const md = navigator.mediaDevices;
    if (!md || !md.getUserMedia) throw Object.assign(new Error('sem api'), { name: 'NoApi' });
    this.stream = await md.getUserMedia({ audio: { channelCount: 1, echoCancellation: true, noiseSuppression: true, autoGainControl: true } });
    const AC = window.AudioContext || window.webkitAudioContext;
    try { this.ctx = new AC({ sampleRate: VOZ_TAXA }); } catch (e) { this.ctx = new AC(); } // alguns navegadores só gravam na taxa deles: reamostra no fim
    if (this.ctx.state === 'suspended') await this.ctx.resume().catch(() => {});
    this.taxa = this.ctx.sampleRate;
    this.src = this.ctx.createMediaStreamSource(this.stream);
    this.no = this.ctx.createScriptProcessor(4096, 1, 1);
    this.no.onaudioprocess = e => {
      const d = e.inputBuffer.getChannelData(0);
      this.pedacos.push(new Float32Array(d));
      this.total += d.length;
      let s = 0;
      for (let i = 0; i < d.length; i += 4) s += d[i] * d[i];
      if (this.aoNivel) this.aoNivel(Math.min(1, Math.sqrt(s / (d.length / 4)) * 5));
    };
    this.src.connect(this.no);
    this.no.connect(this.ctx.destination); // a saída fica muda; só mantém o nó rodando
  }
  segundos() { return this.total / this.taxa; }
  stop() {
    this._fechar();
    const tudo = new Float32Array(this.total);
    let o = 0;
    for (const c of this.pedacos) { tudo.set(c, o); o += c.length; }
    this.pedacos = [];
    const k = this.taxa / VOZ_TAXA, n = Math.floor(tudo.length / k), out = new Int16Array(n);
    for (let i = 0; i < n; i++) {
      // a média de cada janela: um passa-baixa simples quando o navegador gravou a 44,1/48 kHz
      const a = Math.floor(i * k), b = Math.max(a + 1, Math.min(tudo.length, Math.floor((i + 1) * k)));
      let s = 0;
      for (let j = a; j < b; j++) s += tudo[j];
      const v = Math.max(-1, Math.min(1, s / (b - a)));
      out[i] = v < 0 ? v * 0x8000 : v * 0x7fff;
    }
    return out;
  }
  cancel() { this._fechar(); this.pedacos = []; this.total = 0; }
  _fechar() {
    try { if (this.no) this.no.onaudioprocess = null; if (this.src) this.src.disconnect(); if (this.no) this.no.disconnect(); } catch (e) { /* já fechado */ }
    if (this.stream) for (const t of this.stream.getTracks()) t.stop();
    if (this.ctx && this.ctx.state !== 'closed') this.ctx.close().catch(() => {});
    this.stream = null; this.no = null; this.src = null;
  }
}
// na prévia, sem microfone: finge que ouviu, para mostrar o caminho todo
class GravadorSimulado {
  constructor(aoNivel) { this.aoNivel = aoNivel; this.t0 = 0; }
  async start() { this.t0 = Date.now(); this.iv = setInterval(() => this.aoNivel && this.aoNivel(0.2 + Math.random() * 0.6), 120); }
  segundos() { return (Date.now() - this.t0) / 1000; }
  stop() { clearInterval(this.iv); return new Int16Array(Math.round(VOZ_TAXA * Math.max(1, this.segundos()))); }
  cancel() { clearInterval(this.iv); }
}
function erroMicrofone(err) {
  const n = (err && err.name) || '';
  if (n === 'NotAllowedError' || n === 'SecurityError') return 'O microfone está bloqueado para o Home Assistant. Libere no cadeado ao lado do endereço ou, no celular, nas permissões do app.';
  if (n === 'NotFoundError' || n === 'OverconstrainedError') return 'Não achei um microfone neste aparelho.';
  if (n === 'NotReadableError') return 'O microfone está sendo usado por outro app. Feche o outro e tente de novo.';
  if (n === 'NoApi') return window.isSecureContext === false
    ? 'O microfone só funciona com o Home Assistant num endereço seguro (https), como o do Home Assistant Cloud.'
    : 'Este navegador não deixa usar o microfone aqui.';
  console.error('Microfone:', err);  // 1.192.0: a frase do navegador vem em inglês: fica no registro da tela
  return 'Não consegui abrir o microfone. Tente de novo.';
}

const vozPronta = () => iaOn() && !!(S.voz && S.voz.pronta) && (DEMO || !S.ia || S.ia.pronta !== false);
function carregarVoz(novo) {
  if (!iaOn()) { S.voz = null; return Promise.resolve({ pronta: false }); }
  FALTA.delete('voz');
  return api.vozStatus(novo === true).then(v => (S.voz = v), e => {
    S.voz = null;
    if (e.semRede) faltou('voz', e, carregarVoz); else S.voz = { pronta: false, fora: true, motivo: e.message };
    return { pronta: false, motivo: e.message };
  }).then(v => { if (!FOLHA) render(); return v; });
}
// a situação da IA: pedida ao abrir o Mais e no Verificar de novo (um pedido de cada vez)
function carregarIA() {
  FALTA.delete('ia');
  if (!S.iaPedido) {
    S.iaPedido = api.iaStatus().then(st => (S.ia = st), e => { faltou('ia', e, carregarIA); return { pronta: false, motivo: e.message }; })
      .then(st => { S.iaPedido = null; if (S.ui.tab === 'mais') render(); return st; });
  }
  return S.iaPedido;
}
// o Uso da IA, das Configurações e dos Gráficos: de novo depois de 30 s; nos Gráficos, desenha de novo só se o cartão mudou
const usoVelho = () => iaOn() && !S.usoPedido && !FALTA.has('uso') && (!S.uso || Date.now() - (S.usoEm || 0) > 30000);
function carregarUso() {
  const antes = maisTela() === 'graficos' ? cardUsoIAG(S.uso) : null;
  S.usoPedido = true;
  api.iaUso().then(u => { S.uso = u; }, e => { if (!S.uso) faltou('uso', e, carregarUso); })
    .then(() => { S.usoPedido = false; S.usoEm = Date.now(); if (maisTela() === 'graficos' ? cardUsoIAG(S.uso) !== antes : S.ui.tab === 'mais') render(); });
}
const botaoFalar = () => vozPronta() ? `<button class="mic-top" data-a="falar" aria-label="Falar: adicionar lançamento falando" title="Falar">${ic('mic')}<span class="top-lbl">Falar</span></button>` : '';

let GRAV = null, gravTimer = null, gravNivel = 0;
async function comecarFala() {
  if (GRAV || !IAS) return;
  Object.assign(IAS, { etapa: 'voz', rec: 'starting', secs: 0, erro: '' });
  pintarFolha();
  const g = DEMO && !(navigator.mediaDevices && navigator.mediaDevices.getUserMedia) ? new GravadorSimulado(l => (gravNivel = l)) : new Gravador(l => (gravNivel = l));
  GRAV = g;
  try { await g.start(); }
  catch (err) {
    g.cancel();
    if (GRAV === g) GRAV = null;
    if (DEMO) { // na prévia, sem permissão de microfone: segue simulado
      const sim = new GravadorSimulado(l => (gravNivel = l)); GRAV = sim; await sim.start();
    } else { if (IAS && IAS.etapa === 'voz') { IAS.rec = 'off'; IAS.erro = erroMicrofone(err); pintarFolha(); } return; }
  }
  if (!IAS || IAS.etapa !== 'voz') { if (GRAV) GRAV.cancel(); GRAV = null; return; }
  IAS.rec = 'on'; pintarFolha();
  clearInterval(gravTimer);
  gravTimer = setInterval(() => {
    if (!GRAV) return clearInterval(gravTimer);
    const secs = GRAV.segundos();
    const m = $('.voz-mic'), t = $('.voz-tempo');
    if (m) m.style.setProperty('--lvl', gravNivel.toFixed(2));
    if (t) t.textContent = `${Math.floor(secs / 60)}:${String(Math.floor(secs % 60)).padStart(2, '0')}`;
    if (secs >= VOZ_MAX_S) terminarFala();
  }, 120);
}
function pararFala() { clearInterval(gravTimer); if (GRAV) GRAV.cancel(); GRAV = null; }
async function terminarFala() {
  const g = GRAV;
  if (!g || !IAS) return;
  clearInterval(gravTimer); GRAV = null;
  const pcm = g.stop();
  if (pcm.length < VOZ_TAXA * 0.4) { IAS.rec = 'off'; IAS.erro = 'Não ouvi nada. Toque no microfone e fale.'; pintarFolha(); return; }
  IAS.etapa = 'transcrevendo'; IAS.erro = ''; pintarFolha();
  try {
    const r = await api.vozTexto(pcm);
    if (!IAS) return;
    IAS.texto = r.texto; IAS.ouvido = r.texto;
    iaLer();
  } catch (e) {
    if (!IAS) return;
    Object.assign(IAS, { etapa: 'voz', rec: 'off', erro: e.message || 'Não consegui transcrever.' });
    pintarFolha();
  }
}
function telaFala() {
  const s = IAS, on = s.rec === 'on', v = S.voz || {};
  const ex = s.dica === 'invest' ? '<i>“Apliquei 2 mil num CDB do Inter a 110% do CDI, vence em março de 2028”</i> ou <i>“Paguei a luz, 180 reais”</i>'
    : '<i>“Gastei 45 no mercado hoje no cartão do Nubank”</i>, <i>“Tenho que pagar o IPVA dia 10”</i> ou <i>“Apliquei 2 mil no CDB do Inter”</i>';
  return {
    titulo: 'Falar', falar: true,  // 1.171.0: a janela pequena no computador (o .falar do pintarFolha)
    corpo: `<div class="voz${on ? ' on' : ''}">
        <button class="voz-mic" style="--lvl:0" data-a="fala-mic" aria-label="${on ? 'Pronto: enviar o que falei' : 'Começar a falar'}"><span class="voz-anel"></span>${ic(on ? 'check' : 'mic')}</button>
        <div class="voz-estado">${on ? `<b>Ouvindo…</b> <span class="voz-tempo">0:00</span>` : s.rec === 'starting' ? 'Abrindo o microfone…' : 'Toque no microfone e fale'}</div>
        <p class="voz-dica">${on ? 'Toque de novo quando terminar.' : `Por exemplo: ${ex}.`}</p>
      </div>
      ${s.erro ? `<div class="msg-erro">${esc(s.erro)}</div>` : ''}`,
    // 1.109.1 (o dono: "tirar o botão cancelar dessa parte em todos os apps"): só o Pronto; o X e o Voltar fecham
    pe: `<button class="btn pri" data-a="fala-ok"${on ? '' : ' disabled'}>${ic('check', 'ic-s')}Pronto</button>`,
  };
}
const ouvidoHTML = s => s.ouvido ? `<div class="ouvido">${ic('mic', 'ic-s')}<span>“${esc(s.ouvido)}”</span></div>` : '';

/* ------------------------------------------------------------------ Conversar com a IA (o balão ao lado do microfone) */
// A conversa fica guardada no app (as últimas mensagens). A IA vê os dados e o que está na tela aberta. Quando a pessoa pede
// para lançar, pagar ou atualizar um saldo, a IA propõe e o cartão da ação pede Confirmar; Editar abre a janela de sempre
// (a conferência da leitura por IA ou a de pagar) por cima da conversa, e volta para ela.
let CH = null, CHG = null, chTimer = null;
const chatPronto = () => iaOn() && (DEMO || !S.ia || S.ia.pronta !== false);
const botaoChat = () => chatPronto() ? `<button class="mic-top" data-a="chat" aria-label="Conversar com a IA" title="Conversar com a IA">${ic('chat')}<span class="top-lbl">Conversar</span></button>` : '';
// as primeiras de cada aba (as outras vêm de perguntasDoApp)
const CH_SUGESTOES = {
  caixa: ['Onde eu mais gastei este mês?', 'Quais contas ainda faltam pagar este mês?'],
  investimentos: ['Quanto rende a carteira por mês?', 'O que vence primeiro nos investimentos?', 'Qual investimento rende mais?'],
  mais: ['O que dá para fazer neste app?'],
};
/* Perguntas prontas: as da aba até a pessoa editar (Editar perguntas, guardadas no aparelho em gerencia.perguntas);
   na conversa vazia ficam à vista, e o ✨ ao lado da caixa abre as mesmas a qualquer momento */
const PERG = 'gerencia.perguntas';
/* 1.79.0: 6 perguntas à vista (as da aba primeiro) e, em Editar perguntas, mais 20 modelos (um toque põe); as dos bens
   da casa, das milhas e dos benefícios só quando o app tem. 1.90.1 (o dono: "tem algumas muito específicas"): só perguntas
   que valem em qualquer casa, sem valores, contas ou itens inventados */
function perguntasDoApp() {
  const d = S.d || {}, ben = d.beneficios || [], q = (t, ok = true) => (ok ? [t] : []);
  const milhas = ben.some(b => b && b.tipo === 'milhas'), outros = ben.some(b => b && b.tipo !== 'milhas');
  return [
    'Como estão minhas finanças este mês?', 'Quais contas vencem esta semana?', 'Onde eu mais gastei este mês?', 'Quanto sobrou este mês?',
    'Qual é o meu patrimônio hoje?', 'Quanto tenho em caixa hoje?', 'Tem alguma conta atrasada?',
    'Quanto está a fatura do cartão?', 'Quais são os meus gastos fixos?', 'Quanto gastei em cada categoria este mês?', 'Quanto eu recebi este mês?',
    'Quais compras parceladas ainda faltam?', 'Quanto rende a carteira por mês?', 'O que vence primeiro nos investimentos?', 'Qual investimento rende mais?',
    'Quanto tenho com liquidez diária?', ...q('Quanto valem os bens da casa?', bensOn()), ...q('Quantas milhas eu tenho?', milhas),
    ...q('Quais benefícios eu ainda não usei?', outros), 'Quanto posso gastar até o fim do mês?', 'Compara este mês com o anterior',
    'Qual categoria subiu mais?', 'Quanto gasto por mês com as contas da casa?', 'Me dá três dicas para gastar menos', 'Quanto vou ter daqui a um ano?',
    'Quais contas ainda faltam pagar este mês?', 'Qual foi o maior gasto do mês?', 'Tem alguma assinatura que eu possa cortar?', 'Quanto guardo de outras pessoas?',
  ];
}
const perguntasPadrao = () => [...new Set([...(CH_SUGESTOES[S.ui.tab] || []), ...perguntasDoApp()])].slice(0, 6);
const perguntasModelos = () => { const at = perguntasPadrao(); return perguntasDoApp().filter(t => !at.includes(t)).slice(0, 20); };
function perguntasChat() {
  try {
    const v = JSON.parse(localStorage.getItem(PERG) || 'null');
    if (Array.isArray(v)) return v.filter(x => typeof x === 'string' && x.trim());
  } catch (e) { /* sem o armazenamento do aparelho: as da aba */ }
  return perguntasPadrao();
}
function guardarPerguntas(lista) {
  try { if (lista == null) localStorage.removeItem(PERG); else localStorage.setItem(PERG, JSON.stringify(lista)); } catch (e) { /* modo privado */ }
}
// 1.80.0: em Editar perguntas, Perguntas prontas e Mais perguntas fecham num toque no título, com a seta no canto (o
// aparelho lembra, em gerencia.perguntas-fechadas); de início, as duas abertas. Um toque numa pergunta muda o texto dela.
function edFechadas() {
  const v = store.get('perguntas-fechadas', []);
  return new Set(Array.isArray(v) ? v : []);
}
function edDobrar(k) {
  const f = edFechadas();
  if (f.has(k)) f.delete(k); else f.add(k);
  store.set('perguntas-fechadas', [...f]);
}
const edCab = (k, icone, titulo, fechada, cls = '') => `<button type="button" class="ch-ed-h ch-ed-dobra${cls}" data-a="ch-ed-dobra" data-v="${k}" aria-expanded="${!fechada}">${ic(icone, 'ic-s')}<span>${titulo}</span><span class="ch-ed-seta" aria-hidden="true">${ic('chev', 'ic-s')}</span></button>`;
function blocoPerguntas() {
  const ed = CH.editando;
  const F = edFechadas();
  if (ed) return `<div class="ch-ed">${edCab('prontas', 'edit', `Perguntas prontas (${ed.lista.length})`, F.has('prontas'))}
      ${F.has('prontas') ? '' : `${ed.lista.map((q, i) => `<div class="ch-ed-lin"><textarea class="ch-ed-txt" data-ch-ed="${i}" rows="${Math.min(4, Math.max(1, Math.ceil(q.length / 32)))}" maxlength="120" enterkeyhint="done" data-size="off" aria-label="Mudar “${esc(q)}”">${esc(q)}</textarea><button class="icbtn" data-a="ch-ed-tirar" data-v="${i}" aria-label="Tirar “${esc(q)}”" title="Tirar">${ic('x')}</button></div>`).join('')}
      <div class="ch-ed-nova"><input id="ch-ed-txt" class="inp" data-ch="rascunho" maxlength="120" placeholder="Nova pergunta" aria-label="Nova pergunta" enterkeyhint="done" value="${esc(ed.rascunho || '')}">
        <button class="btn nova" data-a="ch-ed-add">${ic('plus')}Adicionar</button></div>`}
      ${((mais) => mais.length ? `${edCab('mais', 'ia', `Mais perguntas (${mais.length})`, F.has('mais'), ' ch-ed-mais')}
        ${F.has('mais') ? '' : mais.map(q => `<button class="ch-ed-lin ch-ed-modelo" data-a="ch-ed-por" data-v="${esc(q)}" aria-label="Pôr “${esc(q)}”"><span>${esc(q)}</span><span class="ch-ed-mais-ic">${ic('plus')}</span></button>`).join('')}` : '')(
        perguntasModelos().filter(q => !ed.lista.includes(q)))}
      <div class="ch-ed-bts"><button class="btn" data-a="ch-ed-padrao">${ic('refresh')}Padrão</button><button class="btn pri" data-a="ch-ed-pronto">${ic('check')}Pronto</button></div></div>`;
  const lista = perguntasChat();
  return `${lista.length ? `<div class="ch-sug">${lista.map(t => `<button class="chip" data-a="ch-sug" data-v="${esc(t)}">${ic('ia', 'ic-s')}${esc(t)}</button>`).join('')}</div>` : ''}
    <button class="ch-ed-abrir" data-a="ch-ed-abrir">${ic('edit', 'ic-s')}Editar perguntas</button>`;
}
function perguntaNova() {
  const ed = CH && CH.editando, t = ed && (ed.rascunho || '').trim();
  if (!t) return;
  ed.lista.push(t); ed.rascunho = ''; pintarFolha();
  const inp = $('#ch-ed-txt'); if (inp) inp.focus();
}
// Tirar foto, Escolher fotos e Escolher arquivo: até 6 fotos e PDFs, que vão junto com a próxima mensagem; 1.132.0 (o dono:
// "Não tem como no chat mandar várias fotos de uma vez?"; "pode enviar vários arquivos de uma vez e não só um por um"):
// vários de uma vez, os PDFs junto com as fotos, e o Adicionar mais traz outro do mesmo jeito
const CH_MAX_ARQ = 6;
async function anexarChat(files) {
  if (!CH) return;
  for (const f of files) {
    if (CH.anexos.length >= CH_MAX_ARQ) { toast(`Até ${CH_MAX_ARQ} arquivos por mensagem.`); break; }
    const a = await arquivoIA(f);
    if (!a || !CH) continue;
    CH.anexos.push(a);
  }
  if (CH) { CH.erro = ''; pintarFolha(1e9); }
}
function fotosNoChat(fotos) {
  if (!CH) return;
  const cabem = CH_MAX_ARQ - CH.anexos.length, n0 = CH.anexos.length;
  if (fotos.length > cabem) toast(`Até ${CH_MAX_ARQ} arquivos por mensagem.`);
  fotos.slice(0, Math.max(0, cabem)).forEach((f, i) => CH.anexos.push({ nome: `Foto ${n0 + i + 1}.jpg`, pdf: false, dataUrl: f }));
  CH.erro = ''; pintarFolha(1e9);
}
function anexoDe(fonte) {
  if (!CH) return;
  CH.menu = false; CH.fonte = fonte; pintarFolha();
  if (fonte === 'camera') abrirCamera(fotosNoChat);
  else escolherVarios(fonte === 'galeria' ? 'image/*' : 'image/*,application/pdf').then(anexarChat);
}
// 1.91.1 (o dono, no ResolvIA: "Escolher fotos abre, escolho a foto, mas nada acontece"): o app do Home Assistant no Android
// perde o que se escolhe com multiple; lá, uma foto de cada vez
const haAndroid = () => /Home Assistant\//.test(navigator.userAgent) && /Android/.test(navigator.userAgent);
function escolherVarios(accept) {
  return new Promise(res => {
    const inp = document.createElement('input');
    inp.type = 'file'; inp.accept = accept; inp.multiple = !haAndroid(); inp.style.display = 'none';
    inp.onchange = () => { res([...(inp.files || [])]); inp.remove(); };
    document.body.appendChild(inp); inp.click();
  });
}
function abrirChat() {
  if (CH) return;
  CH = { msgs: null, texto: '', enviando: false, erro: '', rec: 'off', anexos: [], fonte: '', menu: false, rapidas: false, editando: null };
  FALTA.delete('chat');
  abrirFolha(montarChat, () => { pararDitado(); CH = null; FALTA.delete('chat'); SEM_REDE.fazer.delete('chat'); });
  carregarChat();
}
// 1.192.1: as mensagens de antes que não vieram: a frase na janela, com o Tentar de novo, e sozinha na volta da conexão (antes, a
// Conversa parecia nova, e a frase ficava ali depois que a conexão voltava)
function carregarChat() {
  const s = CH;
  api.chat().then(r => { if (CH !== s || s.msgs) return; s.msgs = r.mensagens || []; pintarFolha(1e9); focarChat(); })
    .catch(e => { if (CH !== s || s.msgs) return; faltou('chat', e.semRede ? e : new Error(naoDeu('Não consegui abrir a conversa.', e).trim()), carregarChat); pintarFolha(); });
}
// no celular o teclado só abre quando a pessoa toca no campo (senão cobre a conversa)
function focarChat() { requestAnimationFrame(() => { const t = $('#ch-txt'); if (t && !matchMedia('(pointer: coarse)').matches) t.focus(); }); }
function ajustarAlturaChat(t) { t.style.height = 'auto'; t.style.height = Math.min(t.scrollHeight, 132) + 'px'; }
// o que a IA escreve: **negrito**, listas com "- " e parágrafos; nada de HTML vindo dela
function fmtIA(t) {
  let html = '', lista = false;
  for (const l of esc(t || '').replace(/\*\*(.+?)\*\*/g, '<b>$1</b>').split('\n')) {
    const m = /^\s*[-•*]\s+(.*)$/.exec(l);
    if (m) { if (!lista) { html += '<ul>'; lista = true; } html += `<li>${m[1]}</li>`; continue; }
    if (lista) { html += '</ul>'; lista = false; }
    if (l.trim()) html += `<p>${l}</p>`;
  }
  return html + (lista ? '</ul>' : '');
}
const CH_FEITO = { lancamentos: 'Lançado', investimentos: 'Atualizado', pagar: 'Pago' };
// feito: o cartão já confirmado não recalcula o antes → depois (o valor de hoje já mudou)
function linhasAcaoChat(g, lista, feito) {
  const li = (t, sub, v, cls) => `<li><span>${t}${sub ? `<small>${sub}</small>` : ''}</span><b${cls ? ` class="${cls}"` : ''}>${v}</b></li>`;
  if (g === 'lancamentos') return lista.map(it => li(esc(it.descricao) + (it.parcelas_total ? ` · ${it.parcela_atual}/${it.parcelas_total}` : ''),
    [it.data === iso(hoje()) ? 'hoje' : fData(pData(it.data)), catDe(it.categoria)?.nome, it.cartao ? (it.tipo === 'receita' ? 'estorno no cartão' : 'no cartão') : '', it.situacao === 'pendente' ? (it.tipo === 'receita' ? 'a receber' : 'a pagar') : ''].filter(Boolean).map(esc).join(' · '),
    brl(it.valor), it.tipo === 'receita' ? 'ent' : 'sai')).join('');
  if (g === 'investimentos') return lista.map(it => {
    const ex = it.existente && S.d.investimentos.find(i => i.id === it.existente);
    if (ex && it.aporte > 0 && !(it.valor > 0)) return li(`Aplicar em ${esc(ex.nome)}`, feito ? '' : `${brl(valorHoje(ex))} → ${brl(valorHoje(ex) + it.aporte)}`, '+ ' + brl(it.aporte), 'ent');
    if (ex) return li(`Saldo de ${esc(ex.nome)}`, feito ? '' : `hoje ${brl(valorHoje(ex))}`, brl(it.valor));
    return li(`Novo: ${esc(it.nome)}`, esc([it.banco, rotuloTaxa(it)].filter(Boolean).join(' · ')), brl(it.valor || it.aporte));
  }).join('');
  return lista.map(it => li(esc(it.descricao), `vence ${fDataC(pData(it.vencimento))}${Math.abs(it.valor - it.valor_conta) > 0.005 ? ` · conta de ${brl(it.valor_conta)}` : ''}`, brl(it.valor), 'sai')).join('');
}
function cartaoAcaoChat(m, g, i) {
  const chave = i == null ? g : `${g}.${i}`;
  const est = (m.estado || {})[chave];
  const lista = i == null ? m.acoes[g] : [m.acoes[g][i]];
  const titulo = g === 'pagar' ? (lista[0].tipo === 'fatura' ? 'Pagar fatura' : 'Pagar conta') : g === 'lancamentos' ? (lista.length > 1 ? `Lançar ${lista.length}` : 'Lançar') : 'Investimentos';
  const pe = est === 'feito' ? `<p class="ch-feito">${ic('check', 'ic-s')}${CH_FEITO[g]}</p>` : est === 'dispensado' ? '<p class="ch-feito off">Deixado de lado</p>'
    : `<div class="ch-bts"><button class="btn" data-a="ch-editar" data-id="${esc(m.id)}" data-g="${chave}">${ic('edit')}Editar</button><button class="btn pri" data-a="ch-ok" data-id="${esc(m.id)}" data-g="${chave}">${ic('check')}Confirmar</button></div>`;
  return `<div class="ch-acao${est ? ' ' + est : ''}" data-g="${chave}"><p class="ch-acao-t">${titulo}</p><ul class="ch-itens">${linhasAcaoChat(g, lista, est === 'feito')}</ul>${pe}</div>`;
}
function acoesChatHTML(m) {
  const a = m.acoes || {};
  return [a.lancamentos?.length ? cartaoAcaoChat(m, 'lancamentos') : '', a.investimentos?.length ? cartaoAcaoChat(m, 'investimentos') : '',
    ...(a.pagar || []).map((_, i) => cartaoAcaoChat(m, 'pagar', i))].join('');
}
function montarChat() {
  const s = CH, on = s.rec === 'on', ocupado = on || s.rec === 'starting' || s.rec === 'transcrevendo';
  let corpo;
  if (!s.msgs) corpo = faltaJanela('chat') || '<div class="ia-lendo"><span class="giro"></span><p>Abrindo a conversa…</p></div>';
  else {
    const vazio = s.msgs.length ? '' : `<div class="ch-vazio"><p>Pergunte sobre o que está na tela, peça para lançar, pagar ou atualizar um saldo, ou converse sobre outro assunto.</p>
      ${blocoPerguntas()}</div>`;
    const msgs = s.msgs.map(m => m.papel === 'eu'
      ? `<div class="ch-msg eu"><div class="ch-bolha">${(m.anexos || []).map(n => `<span class="ch-anexo">${ic('file', 'ic-s')}${esc(n)}</span>`).join('')}${m.fala ? ic('mic', 'ic-s') : ''}${esc(m.texto).replace(/\n/g, '<br>')}</div></div>`
      : `<div class="ch-msg ia"><div class="ch-bolha">${fmtIA(m.texto)}</div>${acoesChatHTML(m)}</div>`).join('');
    corpo = `<div class="ch-lista">${vazio}${msgs}${s.enviando ? '<div class="ch-msg ia"><div class="ch-bolha ch-pensando" aria-label="Pensando"><span></span><span></span><span></span></div></div>' : ''}</div>`;
  }
  const ph = on ? 'Ouvindo… toque no visto quando terminar' : s.rec === 'starting' ? 'Abrindo o microfone…' : s.rec === 'transcrevendo' ? 'Transcrevendo…' : 'Escreva para a IA';
  // o clipe (Tirar foto, Escolher fotos, Escolher arquivo) à esquerda; o ✨ das perguntas prontas com a conversa andando;
  // o botão redondo da direita: o microfone com a caixa vazia (ouvindo, o visto), o Enviar com texto ou arquivo;
  // 1.81.0: ouvindo, o clipe dá lugar ao Cancelar (o microfone para e nada é transcrito nem enviado)
  const rap = !ocupado && s.msgs && s.msgs.length && !s.anexos.length, aberto = rap && (s.rapidas || s.editando);
  const menu = s.menu && !ocupado ? `<div class="ch-menu" role="menu">
      <button class="ch-op" role="menuitem" data-a="ch-camera">${ic('camera')}Tirar foto</button>
      <button class="ch-op" role="menuitem" data-a="ch-galeria">${ic('image')}Escolher fotos</button>
      <button class="ch-op" role="menuitem" data-a="ch-arquivo">${ic('file')}Escolher arquivo</button></div>` : '';
  const prev = s.anexos.length ? `<div class="ch-prevs">${s.anexos.map((a, i) => `<div class="ch-prev">${a.pdf ? `<span class="ia-pdf">${ic('file')}</span>` : `<img src="${a.dataUrl}" alt="" width="36" height="36" decoding="async">`}<span>${esc(a.nome)}</span><button class="icbtn" data-a="ch-anexo-rm" data-v="${i}" aria-label="Tirar ${esc(a.nome)}" tabindex="-1">${ic('x')}</button></div>`).join('')}${s.anexos.length < CH_MAX_ARQ && !ocupado ? `<button class="ch-mais" data-a="ch-mais">${ic('plus', 'ic-s')}<span>Adicionar mais</span></button>` : ''}</div>` : '';
  const pe = `<div class="ch-pe">${aberto ? `<div class="ch-rapidas">${blocoPerguntas()}</div>` : ''}${menu}${prev}${s.erro ? `<div class="msg-erro">${esc(s.erro)}</div>` : ''}<div class="ch-campo">
        ${on ? `<button class="icbtn ch-cancelar" data-a="ch-mic-cancelar" aria-label="Cancelar: não enviar o que falei" title="Cancelar">${ic('x')}<span class="cb-n">Cancelar</span></button>` : ''}
        ${ocupado ? '' : `<button class="icbtn ch-clip${s.menu ? ' on' : ''}" data-a="ch-menu" aria-label="Anexar" title="Anexar" aria-expanded="${s.menu ? 'true' : 'false'}"${s.enviando ? ' disabled' : ''}>${ic('clip')}<span class="cb-n">Anexar</span></button>`}
        <textarea id="ch-txt" data-ch="texto" rows="1" data-size="off" enterkeyhint="${noCelular() ? 'enter' : 'send'}" aria-label="Mensagem para a IA" placeholder="${ph}"${ocupado ? ' disabled' : ''}>${esc(s.texto)}</textarea>
        ${rap ? `<button class="icbtn ch-qbt${aberto ? ' on' : ''}" data-a="ch-rapidas" aria-label="Perguntas prontas" title="Perguntas prontas" aria-expanded="${aberto ? 'true' : 'false'}">${ic('ia')}<span class="cb-n">Perguntas prontas</span></button>` : ''}
        ${botaoFalar2()}${botaoChat1()}</div></div>`;
  return {
    titulo: 'Conversa',
    cab: s.msgs && s.msgs.length ? `<button class="icbtn" data-a="ch-nova" aria-label="Nova conversa" title="Nova conversa">${ic('edit')}</button>` : '',
    corpo, pe,
    depois: el => { const t = $('#ch-txt', el); if (t) ajustarAlturaChat(t); },
  };
}
// com um arquivo e a caixa vazia, o Falar ao lado do Enviar (o dono: "se eu coloco uma foto mesmo assim puder mandar um
// áudio junto?"): o que se fala vai junto com os arquivos
function botaoFalar2() {
  const s = CH;
  return s && vozPronta() && s.rec === 'off' && s.anexos.length && !s.texto.trim()
    ? `<button class="icbtn ch-mic ch-falar2" data-a="ch-mic" aria-label="Falar: junto com os arquivos" title="Falar"${s.enviando ? ' disabled' : ''}>${ic('mic')}<span class="cb-n">Falar</span></button>` : '';
}
function botaoChat1() {
  const s = CH, on = s.rec === 'on', ocupado = on || s.rec === 'starting' || s.rec === 'transcrevendo';
  if (vozPronta() && (ocupado || (!s.texto.trim() && !s.anexos.length)))
    return `<button class="icbtn ch-mic ch-pri${on ? ' on' : ''}" data-a="ch-mic" aria-label="${on ? 'Pronto: enviar o que falei' : 'Falar'}"${s.rec === 'transcrevendo' || s.enviando || s.rec === 'starting' ? ' disabled' : ''}>${ic(on ? 'check' : 'mic')}<span class="cb-n">${on ? 'Pronto' : 'Falar'}</span></button>`;
  return `<button class="icbtn ch-env ch-pri" data-a="ch-enviar" aria-label="Enviar"${s.enviando || ocupado || !(s.texto.trim() || s.anexos.length) ? ' disabled' : ''}>${ic('send')}<span class="cb-n">Enviar</span></button>`;
}
// o texto da tela que a pessoa está vendo vai junto: "sobre o que está aqui" funciona
function textoTela() {
  const app = $('#app');
  return app ? app.innerText.replace(/[ \t]+/g, ' ').replace(/\n\s*\n+/g, '\n').trim().slice(0, 3000) : '';
}
/* 1.193.2 (a revisão final): a resposta que se perde no caminho (o celular bloqueou com a IA pensando, a rede trocou, o endereço de
   fora da casa cortou a espera): o servidor já fez o que foi pedido e guardou. A tela manda de novo, com o mesmo número, e ele faz
   uma vez só (o uma_vez.py). Se nem assim vier, o texto volta para o campo, e o Enviar leva o mesmo número */
const CHAT_ESPERAS = [600, 1800, 4000];
let chatPerdida = null;  // {oQue, pedido}: a mensagem que ficou sem resposta
async function chatMandar(corpo) {
  const oQue = JSON.stringify([corpo.texto, (corpo.anexos || []).map(a => [a.nome, a.b64.length])]);
  const pedido = chatPerdida && chatPerdida.oQue === oQue ? chatPerdida.pedido : Date.now().toString(36) + Math.random().toString(36).slice(2);
  for (let i = 0; ; i++) {
    try {
      const r = await api.chatEnviar({ ...corpo, pedido });
      chatPerdida = null;
      return r;
    } catch (e) {
      chatPerdida = e.semRede ? { oQue, pedido } : null;
      if (!e.semRede || e.curto === FORA_DO_AR.sessao[0] || i >= CHAT_ESPERAS.length) throw e;
      await new Promise(ok => setTimeout(ok, CHAT_ESPERAS[i]));
    }
  }
}
async function enviarChat(texto, fala) {
  const s = CH;
  texto = String(texto || '').trim();
  const anexos = s ? s.anexos : [];
  if (!s || s.enviando || !(texto || anexos.length) || !(s.msgs || FALTA.has('chat'))) return;
  const antes = s.msgs, temp = { id: 'enviando', papel: 'eu', texto, fala: !!fala, anexos: anexos.map(a => a.nome) };
  Object.assign(s, { msgs: [...antes || [], temp], enviando: true, erro: '', texto: '', anexos: [], menu: false, rapidas: false, editando: null });
  pintarFolha(1e9);
  try {
    const corpo = { texto, tela: textoTela(), aba: S.ui.tab, fala: !!fala };
    if (anexos.length) corpo.anexos = anexos.map(a => ({ nome: a.nome, b64: a.dataUrl }));
    const r = await chatMandar(corpo);
    if (CH !== s) return;
    s.msgs = r.mensagens || [];
  } catch (e) {
    if (CH !== s) return;
    s.msgs = antes && s.msgs.filter(m => m !== temp);  // as de antes não tinham vindo: a frase continua ali
    s.texto = texto; // o que foi escrito (ou falado) volta para o campo, para mandar de novo
    if (anexos.length) s.anexos = anexos;
    s.erro = e.message || 'Não consegui falar com a IA.';
  }
  s.enviando = false;
  pintarFolha(1e9);
}
async function comecarDitado() {
  if (!CH || CHG || CH.rec !== 'off') return;
  Object.assign(CH, { rec: 'starting', erro: '' });
  pintarFolha();
  const s = CH;
  let g = DEMO && !(navigator.mediaDevices && navigator.mediaDevices.getUserMedia) ? new GravadorSimulado() : new Gravador();
  CHG = g;
  try { await g.start(); }
  catch (err) {
    g.cancel(); CHG = null;
    if (!DEMO) { if (CH === s) { s.rec = 'off'; s.erro = erroMicrofone(err); pintarFolha(); } return; }
    g = new GravadorSimulado(); CHG = g; await g.start(); // na prévia, sem microfone: segue simulado
  }
  if (CH !== s || CHG !== g) { g.cancel(); if (CHG === g) CHG = null; return; }
  s.rec = 'on'; pintarFolha();
  clearInterval(chTimer);
  chTimer = setInterval(() => {
    if (!CHG) return clearInterval(chTimer);
    const sec = CHG.segundos(), t = $('#ch-txt');
    if (t) t.placeholder = `Ouvindo… ${Math.floor(sec / 60)}:${String(Math.floor(sec % 60)).padStart(2, '0')} · toque no visto quando terminar`;
    if (sec >= VOZ_MAX_S) terminarDitado();
  }, 250);
}
function pararDitado() { clearInterval(chTimer); if (CHG) CHG.cancel(); CHG = null; }
async function terminarDitado() {
  const g = CHG, s = CH;
  if (!g || !s) return;
  clearInterval(chTimer); CHG = null;
  const pcm = g.stop();
  if (pcm.length < VOZ_TAXA * 0.4) { s.rec = 'off'; s.erro = 'Não ouvi nada. Toque no microfone e fale.'; pintarFolha(); return; }
  s.rec = 'transcrevendo'; pintarFolha();
  try {
    const r = await api.vozTexto(pcm);
    if (CH !== s) return;
    s.rec = 'off';
    if (!String(r.texto || '').trim()) { s.erro = 'Não ouvi nada. Toque no microfone e fale.'; pintarFolha(); return; }
    enviarChat(r.texto, true);
  } catch (e) {
    if (CH !== s) return;
    s.rec = 'off'; s.erro = e.message || 'Não consegui transcrever.'; pintarFolha();
  }
}
// ---- as ações que a IA propôs: Confirmar faz direto; Editar abre a janela de sempre por cima da conversa
function acaoChat(mid, chave) {
  const m = CH && (CH.msgs || []).find(x => x.id === mid);
  const [g, i] = String(chave || '').split('.');
  if (!m || !m.acoes || !(m.acoes[g] || []).length || (m.estado || {})[chave]) return null;
  const lista = i == null ? m.acoes[g] : [m.acoes[g][+i]].filter(Boolean);
  return lista.length ? { m, g, chave, lista } : null;
}
function marcarAcaoChat(mid, chave) {
  const marcarAqui = () => { const m = CH && (CH.msgs || []).find(x => x.id === mid); if (m) { m.estado = Object.assign({}, m.estado, { [chave]: 'feito' }); pintarFolha(); } };
  marcarAqui();
  return api.chatAcao(mid, chave, 'feito').then(r => { if (CH && r && r.mensagens) { CH.msgs = r.mensagens; pintarFolha(); } }).catch(() => { /* feito nos dados; o cartão fica marcado aqui */ });
}
// os lançamentos e investimentos propostos passam pelo mesmo caminho da leitura por IA (conta, categoria, repetidos, parcelas)
function iasDoChat(a) {
  IAS = { dica: a.g === 'investimentos' ? 'invest' : 'caixa', etapa: 'revisao', rec: 'off', arquivo: null, texto: '', erro: '', conta: '', cartao: false,
    situacao: 'auto', futuras: true, ouvido: '', saldos: false, pessoa: '', soInvest: false, so: '',
    itens: a.g === 'lancamentos' ? clone(a.lista).map(it => Object.assign({ marcado: true }, it)) : [],
    invs: a.g === 'investimentos' ? clone(a.lista).map(it => Object.assign({ marcado: true }, it, { dono: donoDe(it.dono) })) : [],
    chat: { id: a.m.id, chave: a.chave }, vistos: iaVistos() };
  if (IAS.itens.length) prepararRevisaoCaixa();
  return IAS;
}
function editarAcaoChat(mid, chave) {
  const a = acaoChat(mid, chave);
  if (!a) return;
  if (a.g === 'pagar') { if (!a.lista[0].id.startsWith('f:') && acharLanc(a.lista[0].id)) abrirPagar(a.lista[0].id, { id: mid, chave }, a.lista[0].valor); else pagarDoChat(a, true); return; }
  iasDoChat(a);
  abrirFolha(montarIA, () => { IAS = null; }, true);
}
function confirmarAcaoChat(mid, chave) {
  const a = acaoChat(mid, chave);
  if (!a) return;
  if (a.g === 'pagar') { pagarDoChat(a); return; }
  const s = iasDoChat(a);
  // parece repetido (já tem um igual lançado): mostra a conferência em vez de lançar direto
  if (s.itens.some(i => i.dup)) { abrirFolha(montarIA, () => { IAS = null; }, true); return; }
  const ml = s.itens.filter(i => i.marcado), mi = s.invs.filter(i => i.marcado);
  const msg = ml.length ? (ml.length > 1 ? `${ml.length} lançamentos lançados` : 'Lançado') : mi.length > 1 ? 'Investimentos atualizados' : mi[0]?.aporte > 0 && !(mi[0]?.valor > 0) ? 'Aporte aplicado' : 'Investimento atualizado';
  persistir(d => { conferirRepetidos(d, s, ml, mi); if (ml.length) aplicarIACaixa(d, ml); if (mi.length) aplicarIAInvest(d, mi); }, msg)
    .then(ok => {
      // 1.192.0: o outro aparelho já lançou uma parte: a conferência abre com o que falta marcado
      if (!ok && IAS === s && [...s.itens, ...s.invs].some(i => i.dup)) { abrirFolha(montarIA, () => { IAS = null; }, true); return; }
      if (IAS === s) IAS = null;
      if (ok) marcarAcaoChat(mid, chave);
    });
}
// na prévia, sem IA: respostas de exemplo com os dados da tela (como a IA simulada do servidor, chat.simulado)
const CHAT_DEMO = [];
function chatDemo(texto, anexos = 0) {
  const t = semAcento(texto), hj = iso(hoje()), ym = hj.slice(0, 7);
  // com um arquivo e sem pedido conhecido, a nota de exemplo (como o chat.simulado do servidor)
  if (anexos && !/\b(paguei|apliquei|investi|guardei|gastei|comprei)\b|saldo d/.test(t)) return { texto: 'Li o arquivo: uma compra de **R$ 45,00** no mercado. Confira e confirme.',
    acoes: { lancamentos: [{ tipo: 'despesa', descricao: 'Mercado', valor: 45, data: hj, categoria: 'c-mercado', parcela_atual: 0, parcelas_total: 0, cartao: false, banco: '', situacao: 'feito', confianca: 'alta' }] } };
  const valor = (x => x ? parseNum(x[1]) * (x[2] ? 1000 : 1) : 0)(/(\d+(?:[.,]\d{1,2})?)\s*(mil\b)?/.exec(t));
  const abertas = lancamentosEntre(addYm(ym, -1), addYm(ym, 1)).filter(l => !l.pago && l.tipo !== 'receita' && !l.ajuste);
  const conta = /\bpaguei\b/.test(t) && abertas.find(l => t.includes(semAcento(l.descricao)));
  if (conta) {
    const v = (x => x ? parseNum(x[1]) : 0)(/(\d+(?:[.,]\d{1,2})?)/.exec(t.split(semAcento(conta.descricao))[1] || ''));
    return { texto: `Certo: marco **${conta.descricao}** como paga. Confira e confirme.`,
      acoes: { pagar: [{ id: conta.id, descricao: conta.descricao, vencimento: conta.dc || conta.data, valor_conta: +conta.valor, valor: v || +conta.valor, tipo: conta.recorrencia ? 'fixo' : 'conta' }] } };
  }
  const inv = /\b(apliquei|investi|guardei)\b/.test(t) && S.d.investimentos.find(i => semAcento(i.nome).split(/\s+/).some(w => w.length > 3 && t.includes(w)));
  if (inv && valor) return { texto: `Anotei o aporte em **${inv.nome}**. Confira e confirme.`,
    acoes: { investimentos: [{ existente: inv.id, nome: inv.nome, banco: '', tipo: inv.tipo, valor: 0, aporte: valor, indexador: inv.indexador, taxa: inv.taxa, vencimento: '', liquidez: inv.liquidez || 'vencimento', dono: '', confianca: 'alta' }] } };
  if (/\b(gastei|comprei|paguei)\b/.test(t) && valor) {
    const m = /\b(?:no|na|em|de|do|da)\s+([a-z]+)/.exec(t), nome = m ? m[1][0].toUpperCase() + m[1].slice(1) : 'Gasto';
    return { texto: `Lanço **${nome}**, ${brl(valor)}. Confira e confirme.`,
      acoes: { lancamentos: [{ tipo: 'despesa', descricao: nome, valor, data: hj, categoria: /mercado/.test(t) ? 'c-mercado' : 'c-outros-gastos', parcela_atual: 0, parcelas_total: 0,
        cartao: /cartao/.test(t), banco: '', situacao: 'feito', confianca: 'alta' }] } };
  }
  if (/saldo|caixa|quanto (eu )?tenho/.test(t)) return { texto: `O saldo do caixa hoje é **${brl(saldoCaixa())}**.` };
  if (/vence|a pagar|\bcontas\b/.test(t)) {
    const prox = abertas.filter(l => (l.dc || l.data) >= hj).sort((x, y) => (x.dc || x.data).localeCompare(y.dc || y.data)).slice(0, 5);
    return { texto: prox.length ? 'As próximas contas:\n' + prox.map(l => `- ${l.descricao}: ${brl(+l.valor)}, ${fDataC(pData(l.dc || l.data))}`).join('\n') : 'Não tem conta a pagar nos próximos dias.' };
  }
  return { texto: 'Na prévia eu respondo só exemplos. No app, a IA do Home Assistant responde sobre o seu caixa, as contas e os investimentos, lança, marca contas pagas, atualiza saldos e conversa sobre outros assuntos.' };
}
function pagarDoChat(a, editar) {
  const it = a.lista[0];
  if (it.id.startsWith('f:')) {
    const f = faturaPorChave(it.id.slice(2));
    if (!f || f.itens.every(l => l.pago)) { toast('Essa fatura não está mais em aberto.'); return; }
    // o valor que a pessoa disse não é o da fatura (ou ela tocou em Editar): a janela mostra a diferença antes
    if (editar || (it.valor > 0 && Math.abs(it.valor - f.total) > 0.005)) { pagarFatura(f.k, { id: a.m.id, chave: a.chave }, it.valor); return; }
    persistir(d => mutPagarFatura(d, f.k, null), 'Fatura paga', true).then(ok => { if (ok) marcarAcaoChat(a.m.id, a.chave); });
    return;
  }
  const l = acharLanc(it.id);
  if (!l || l.pago) { toast('Essa conta não está mais em aberto.'); return; }
  // aporte: precisa dizer em qual investimento foi aplicado, como no Apliquei do caixa
  if (ehAporte(l) && invsDoAporte().length) { abrirPagar(it.id, { id: a.m.id, chave: a.chave }, it.valor); return; }
  persistir(d => mutPagar(d, l, it.valor > 0 ? it.valor : +l.valor || 0, null), ehRec(l) ? 'Recebimento confirmado' : 'Pagamento confirmado')
    .then(ok => { if (ok) marcarAcaoChat(a.m.id, a.chave); });
}

function abrirIA(modo, inicio, opts) {
  ABERTOS.delete('ia-fora');  // cada conferência começa com os pagamentos desconsiderados fechados
  // a IA separa sozinha lançamentos (gastos, recebimentos, a pagar e a receber) e investimentos: não se escolhe antes.
  // Atualizar saldos (opts.saldos): uma listinha com o saldo de agora de cada investimento; o aporte é a diferença.
  IAS = { dica: modo === 'invest' ? 'invest' : 'caixa', etapa: inicio === 'voz' ? 'voz' : 'entrada', rec: inicio === 'voz' ? 'starting' : 'off', arquivo: null, texto: '', itens: [], invs: [], erro: '', conta: '', cartao: false,
    situacao: 'auto', futuras: true, ouvido: '', saldos: !!(opts && opts.saldos), pessoa: (opts && opts.pessoa) || '',
    // aberto do Novo investimento: só investimentos (nada vai para o caixa)
    soInvest: !!(opts && opts.soInvest),
    // veio de Colar mensagem ou de Imagem: a janela mostra só aquilo (sem misturar as outras opções)
    so: inicio === 'texto' || inicio === 'arquivo' ? inicio : inicio === 'camera' || inicio === 'colado' ? 'arquivo' : '' };
  if (!S.ia && !DEMO) api.iaStatus().then(s => { S.ia = s; if (IAS && FOLHA) pintarFolha(); }).catch(() => {});
  abrirFolha(montarIA, () => { pararFala(); IAS = null; }, !!(opts && opts.sobre));
  if (inicio === 'voz') comecarFala();
  if (inicio === 'arquivo') escolherArquivo('image/*,application/pdf').then(iaPegarArquivo);
  if (inicio === 'texto') setTimeout(() => { const t = $('#ia-txt'); if (t) t.focus(); }, 80);
}
// 1.200.0 (GE-R04): o arquivo que o banco deixa baixar, sem IA (o servidor lê: extrato.py). As linhas caem na conferência do Ler com IA
function abrirExtrato(sobre) {
  ABERTOS.delete('ia-fora');
  ABERTOS.delete('ia-rep');
  IAS = { extrato: true, dica: 'caixa', etapa: 'entrada', rec: 'off', arquivo: null, texto: '', itens: [], invs: [], erro: '', conta: '', cartao: false,
    situacao: 'auto', futuras: true, ouvido: '', saldos: false, pessoa: '', soInvest: false, so: '' };
  abrirFolha(montarIA, () => { IAS = null; }, sobre);
}
const entradaExtrato = () => ({
  titulo: 'Trazer o extrato', icone: 'sheet',
  corpo: `<p class="da-intro curta">No site do banco, abra o extrato ou a fatura e baixe em OFX. Se não houver OFX, baixe em CSV.</p>
    ${IAS.erro ? `<div class="msg-erro">${esc(IAS.erro)}</div>` : ''}`,
  pe: `<button class="btn pri" data-a="ext-arq">${ic('upload')}Escolher o arquivo</button>`,
});
async function extratoPegar(file) {
  const s = IAS;
  if (!file || !s) return;
  Object.assign(s, { etapa: 'lendo', erro: '' });
  pintarFolha();
  try {
    if (file.size > 3 * 1024 * 1024) throw new Error('O arquivo é grande demais. Baixe um período menor.');
    const r = await api.extrato({ b64: await lerArquivo(file), nome: file.name || '' });
    if (IAS === s) iaResultado(r);
  } catch (e) {
    if (IAS === s) { Object.assign(s, { etapa: 'entrada', erro: naoDeu('Não consegui ler o arquivo.', e) }); pintarFolha(); }
  }
}
function montarIA() {
  const s = IAS;
  if (s.extrato && s.etapa === 'entrada') return entradaExtrato();
  if (s.extrato && s.etapa === 'lendo') return { titulo: 'Trazer o extrato', icone: 'sheet', corpo: `<div class="ia-lendo"><span class="giro"></span><p>Lendo o arquivo…</p></div>` };
  if (s.etapa === 'voz') return telaFala();
  if (s.etapa === 'transcrevendo') return { titulo: 'Falar', falar: true, corpo: `<div class="ia-lendo"><span class="giro"></span><p>Transcrevendo o que você disse…</p></div>` };
  if (s.etapa === 'revisao' && s.ouvido) { const r = revisaoIA(); r.corpo = ouvidoHTML(s) + r.corpo; return r; }
  if (s.etapa === 'lendo') return { titulo: 'Lendo com IA', corpo: `<div class="ia-lendo"><span class="giro"></span><p>Lendo ${s.arquivo ? (s.arquivo.pdf ? 'o PDF' : 'a imagem') : 'o texto'} com a IA do Home Assistant…<br>Pode levar até um minuto.</p></div>` };
  if (s.etapa === 'item') return revisarItemHTML();
  if (s.etapa === 'revisao') return revisaoIA();
  const aviso = S.ia && S.ia.pronta === false ? `<div class="aviso-fixo alerta">${ic('alert', 'ic-s')}<span>${esc(S.ia.motivo || 'A IA não está pronta.')} Veja em Mais › Configurações › Integrações.</span></div>` : '';
  const arq = s.arquivo;
  if (s.saldos) return entradaSaldos(aviso);
  // aberto do Novo investimento (ou do Invest): os textos falam de investimentos; a IA continua separando sozinha
  const inv = s.dica === 'invest';
  const prevArq = arq ? `<div class="ia-arq">${prevArquivo(arq)}</div>` : '';
  const pe = `<button class="btn pri" data-a="ia-ler"${!arq && !s.texto.trim() ? ' disabled' : ''}>${ic('ia', 'ic-s')}Ler com IA</button>`;
  const erro = s.erro ? `<div class="msg-erro">${esc(s.erro)}</div>` : '';
  if (s.so === 'texto') return {
    titulo: 'Colar mensagem',
    corpo: `${aviso}${prevArq}<div class="campo"><label for="ia-txt">Mensagem</label>
        <textarea id="ia-txt" class="inp" data-ias="texto" rows="8" placeholder="${inv ? 'Ex.: “Apliquei 2 mil num CDB do Inter a 110% do CDI, vence em março de 2028” ou o e-mail da corretora' : 'Ex.: “gastei 45 no mercado”, “recebi 300 do João”, “boleto do IPVA vence dia 10”'}">${esc(s.texto)}</textarea>
      </div>${erro}`,
    pe };
  if (s.so === 'arquivo') return {
    titulo: inv ? 'Escolher fotos' : 'Escolher fotos ou PDF',
    corpo: `${aviso}${prevArq || `<div class="ia-arq"><button class="btn larga" data-a="ia-arq">${ic('image')}${inv ? 'Escolher o print do banco, a foto ou o PDF' : 'Escolher a fatura, o print ou a foto'}</button>${botaoCam()}</div>`}
      <p class="ajuda colar">Dá também para colar a imagem aqui.</p>${erro}${campoSenhaPdf()}`,
    pe };
  return {
    titulo: inv ? 'Ler investimento com IA' : 'Ler com IA',
    corpo: `${aviso}${campoArq(!arq && vozPronta() ? 'Fotos, PDF ou fala' : 'Fotos ou PDF', arq, `${arq ? prevArquivo(arq)
        : `<button class="btn larga" data-a="ia-arq">${ic('image')}${inv ? 'Print do banco, extrato ou PDF' : 'Fatura, print, foto ou PDF'}</button>${botaoCam()}`}
        ${!arq && vozPronta() ? `<button class="btn larga em-baixo" data-a="ia-falar">${ic('mic')}Falar</button>` : ''}`)}
      <div class="campo"><label for="ia-txt">Ou cole o texto</label>
        <textarea id="ia-txt" class="inp" data-ias="texto" rows="6" placeholder="${inv ? 'Ex.: “Apliquei 2 mil num CDB do Inter a 110% do CDI, vence em março de 2028”, e-mail da corretora, nota de aplicação ou extrato'
          : 'Ex.: mensagens do WhatsApp (“gastei 45 no mercado”, “recebi 300 do João”, “boleto do IPVA vence dia 10”, “apliquei 2 mil no CDB do Inter”), fatura, extrato ou e-mail do banco'}">${esc(s.texto)}</textarea></div>
      ${s.erro ? `<div class="msg-erro">${esc(s.erro)}</div>` : ''}${campoSenhaPdf()}`,
    pe: `<button class="btn pri" data-a="ia-ler"${!arq && !s.texto.trim() ? ' disabled' : ''}>${ic('ia', 'ic-s')}Ler com IA</button>`,
  };
}
function prevArquivo(arq, tirar = 'ia-arq-rm') {
  const n = (arq.paginas || []).length;
  return `<div class="ia-prev">${arq.pdf ? `<span class="ia-pdf">${ic('file')}</span>` : `<img src="${arq.dataUrl}" alt="" width="44" height="44" decoding="async">`}
    <span><b>${esc(arq.nome)}</b><small>${arq.pdf ? 'PDF' : n > 1 ? `${n} páginas` : 'Imagem'}</small></span><button class="icbtn" data-a="${tirar}" aria-label="Tirar arquivo">${ic('x')}</button></div>`;
}
const botaoCam = () => `<button class="btn larga em-baixo" data-a="ia-cam">${ic('scan')}Digitalizar com IA</button>`;
// 1.135.0 (o dono: "a parte da IA e fotos deve ser retraivel tambem"): as fotos e o PDF do Ler com IA num campo que fecha pelo
// título; fechado, o nome do arquivo escolhido
const campoArq = (titulo, arq, corpo) => `<div class="campo"><div class="lbl">${titulo}${arq ? `<span class="fl-val">· ${esc(arq.nome)}</span>` : ''}</div><div class="ia-arq">${corpo}</div></div>`;
const donosSaldos = () => [['', 'Vários'], ['meu', 'Meus'], ...pessoas().map(p => [p, p])];
function entradaSaldos(aviso) {
  const s = IAS, arq = s.arquivo;
  const de = s.pessoa === 'meu' ? 'seus investimentos' : s.pessoa ? `os investimentos de ${esc(s.pessoa)}` : 'os investimentos de cada um';
  return {
    titulo: s.pessoa && s.pessoa !== 'meu' ? `Atualizar investimentos de ${esc(s.pessoa)}` : 'Atualizar investimentos',
    corpo: `${aviso}<p class="da-intro curta">O valor de agora de cada investimento. O aporte é a diferença para o valor de hoje.</p>
      <div class="campo"><div class="lbl">De quem são</div><div class="chips" style="margin:0">${donosSaldos().map(([k, n]) =>
        k && k !== 'meu' ? chipPessoa(n, s.pessoa === k, ` data-a="ias-pessoa" data-v="${esc(k)}"`) : `<button class="chip${s.pessoa === k ? ' on' : ''}" data-a="ias-pessoa" data-v="${esc(k)}">${ic(k === 'varios' ? 'users' : 'user', 'ic-s')}${esc(n)}</button>`).join('')}</div></div>
      ${campoArq('Fotos ou PDF', arq, arq ? prevArquivo(arq) : `<button class="btn larga" data-a="ia-arq">${ic('image')}Escolher fotos ou PDF</button>${botaoCam()}`)}
      <div class="campo"><label for="ia-txt">Ou cole a lista</label>
        <textarea id="ia-txt" class="inp" data-ias="texto" rows="6" placeholder="Ex.:&#10;Nubank, valor atualizado, R$ 500&#10;Serasa, valor atualizado, R$ 600">${esc(s.texto)}</textarea>
      </div>
      ${s.erro ? `<div class="msg-erro">${esc(s.erro)}</div>` : ''}`,
    pe: `<button class="btn pri" data-a="ia-ler"${!arq && !s.texto.trim() ? ' disabled' : ''}>${ic('ia', 'ic-s')}Ler os saldos</button>`,
  };
}
// o dono que a IA leu ("mãe") como está nos investimentos ("Mãe"); "" é da própria pessoa
function donoDe(n) {
  const k = semAcento(n);
  if (!k || ['meu', 'minha', 'eu'].includes(k)) return '';
  return pessoas().find(p => semAcento(p) === k) || String(n).trim().replace(/^./, c => c.toUpperCase());
}
// quando a IA não achou o investimento, tenta pelo banco ou pelo nome, entre os do dono escolhido (só se houver um)
function acharInvSaldo(it, pessoa) {
  const doDono = i => !pessoa || (pessoa === 'meu' ? i.titular !== 'terceiros' : i.titular === 'terceiros' && i.terceiro === pessoa);
  const n = semAcento(it.banco || it.nome);
  if (!n) return '';
  const cands = S.d.investimentos.filter(doDono).filter(i => { const b = semAcento(bancoDe(i.banco)?.nome); return (b && (b === n || b.includes(n) || n.includes(b))) || semAcento(i.nome).includes(n); });
  return cands.length === 1 ? cands[0].id : '';
}
// a imagem (em JPG) ou o PDF escolhido, colado ou arrastado, pronto para a IA; null se não serve
async function arquivoIA(file) {
  if (!file) return null;
  const pdf = file.type === 'application/pdf' || /\.pdf$/i.test(file.name);
  if (!pdf && !/^image\//.test(file.type)) { toast('Envie uma imagem ou um PDF.'); return null; }
  if (file.size > 15 * 1024 * 1024) { toast('O arquivo passa de 15 MB, o máximo para a IA ler.'); return null; }
  try {
    const dataUrl = pdf ? await lerArquivo(file) : await imagemJPG(file);
    return { nome: file.name || (pdf ? 'arquivo.pdf' : 'imagem.jpg'), pdf, dataUrl, foto: null };
  } catch (e) { toast(e.message); return null; }
}
async function iaPegarArquivo(file) {
  const a = await arquivoIA(file);
  if (!a || !IAS) return;
  IAS.arquivo = a;
  IAS.erro = ''; IAS.pedeSenha = false; IAS.senha = '';
  pintarFolha();
}
// as fotos tiradas na hora (Digitalizar com IA) já vão para a leitura, como no ResolvIA
function iaUsarFotos(fotos) {
  if (!IAS || !fotos.length) return;
  IAS.arquivo = { nome: fotos.length > 1 ? 'Fotos da câmera' : 'Foto da câmera', pdf: false, dataUrl: fotos[0], paginas: fotos, foto: null };
  IAS.erro = '';
  iaLer();
}

/* --------- Digitalizar com IA: a câmera aqui dentro, como no ResolvIA (várias páginas viram uma leitura só) */
let CAM = null;
const CAM_MAX = 4;
const camOk = () => !!(navigator.mediaDevices && navigator.mediaDevices.getUserMedia);
async function abrirCamera(aoUsar) {
  fecharCamera(true);
  CAM = { status: 'abrindo', fotos: [], luz: false, temLuz: false, aoUsar, h: nivel() + 1 };
  marcarHist(CAM.h);
  pintarCamera();
  if (!camOk()) {
    CAM.status = 'erro';
    CAM.erro = window.isSecureContext === false
      ? 'A câmera não abre aqui. Escolha uma foto.'
      : 'Este navegador não deixa usar a câmera aqui. Dá para tirar a foto pelo celular e escolher.';
    pintarCamera();
    return;
  }
  try {
    const stream = await navigator.mediaDevices.getUserMedia({ audio: false, video: { facingMode: { ideal: 'environment' }, width: { ideal: 1920 }, height: { ideal: 1440 } } });
    if (!CAM) { stream.getTracks().forEach(t => t.stop()); return; }
    const tr = stream.getVideoTracks()[0];
    const caps = tr && tr.getCapabilities ? tr.getCapabilities() : {};
    Object.assign(CAM, { stream, status: 'ao-vivo', temLuz: !!caps.torch });
    pintarCamera();
    const v = $('#camera video');
    if (v) { v.srcObject = stream; v.play().catch(() => {}); }
  } catch (e) {
    if (!CAM) return;
    const negado = e && (e.name === 'NotAllowedError' || e.name === 'SecurityError');
    CAM.status = 'erro';
    CAM.erro = negado ? 'Sem permissão para usar a câmera. Libere a câmera para o app do Home Assistant nas configurações do celular, ou escolha uma foto.'
      : 'Não consegui abrir a câmera. Você pode escolher uma foto.';
    pintarCamera();
  }
}
function pintarCamera() {
  let el = $('#camera');
  if (!CAM) { if (el) el.remove(); return; }
  if (!el) {
    el = document.createElement('div');
    el.id = 'camera'; el.className = 'cam'; el.setAttribute('role', 'dialog'); el.setAttribute('aria-label', 'Digitalizar com IA');
    el.innerHTML = '<video playsinline muted autoplay></video><div class="cam-ui"></div>';
    document.body.appendChild(el);
  }
  const c = CAM, n = c.fotos.length;
  $('.cam-ui', el).innerHTML = `<div class="cam-top"><button class="cam-btn" data-a="cam-fechar" aria-label="Fechar">${ic('x')}</button><span class="cam-titulo">Digitalizar com IA</span>
      ${c.temLuz ? `<button class="cam-btn${c.luz ? ' on' : ''}" data-a="cam-luz" aria-label="Lanterna" aria-pressed="${c.luz}">${ic('zap')}</button>` : '<span class="cam-btn vazio"></span>'}</div>
    ${c.status === 'erro' ? `<div class="cam-msg">${ic('camera')}<p>${esc(c.erro)}</p><button class="btn pri" data-a="cam-galeria">${ic('image')}Tirar ou escolher foto</button></div>`
      : `<div class="cam-moldura"><i></i><i></i><i></i><i></i></div>
    <p class="cam-dica">${c.status === 'abrindo' ? 'Abrindo a câmera…' : n ? `${plural(n, 'página', 'páginas')}. ${n < CAM_MAX ? 'Fotografe outra ou toque em Pronto.' : 'Toque em Pronto.'}` : 'Enquadre a fatura, a nota ou a lista e toque no botão'}</p>`}
    ${c.status === 'erro' ? '' : `<div class="cam-baixo"><div class="cam-fotos">${c.fotos.slice(-3).map(f => `<img src="${f}" alt="" width="44" height="44" decoding="async">`).join('')}${n > 3 ? `<span>+${n - 3}</span>` : ''}</div>
      <button class="cam-disparo" data-a="cam-foto" aria-label="Fotografar"${c.status !== 'ao-vivo' || n >= CAM_MAX ? ' disabled' : ''}><span></span></button>
      <button class="cam-pronto" data-a="cam-pronto"${n ? '' : ' disabled'}>${ic('check', 'ic-s')}Pronto${n ? ` (${n})` : ''}</button></div>`}`;
}
function fecharCamera(semHistorico) {
  if (!CAM) return;
  if (CAM.stream) CAM.stream.getTracks().forEach(t => t.stop());
  CAM = null;
  pintarCamera();
  if (!semHistorico) voltarHist(nivel());
}
function camFoto() {
  const v = $('#camera video');
  if (!CAM || !v || !v.videoWidth || CAM.fotos.length >= CAM_MAX) return;
  const k = Math.min(1, 1600 / Math.max(v.videoWidth, v.videoHeight));
  const cv = document.createElement('canvas');
  cv.width = Math.round(v.videoWidth * k); cv.height = Math.round(v.videoHeight * k);
  cv.getContext('2d').drawImage(v, 0, 0, cv.width, cv.height);
  CAM.fotos.push(cv.toDataURL('image/jpeg', 0.86));
  try { if (navigator.vibrate) navigator.vibrate(15); } catch (e) { /* ok */ }
  const fl = document.createElement('div'); fl.className = 'cam-flash'; $('#camera').appendChild(fl); setTimeout(() => fl.remove(), 400);
  pintarCamera();
}
function camPronto() {
  if (!CAM || !CAM.fotos.length) return;
  const { fotos, aoUsar } = CAM;
  // a folha da leitura entra no lugar da câmera no histórico (sem voltar e avançar de novo)
  const h = CAM.h; fecharCamera(true);
  aoUsar(fotos);
  if (nivel() < h) voltarHist(nivel());
}
async function camLuz() {
  const tr = CAM && CAM.stream && CAM.stream.getVideoTracks()[0];
  if (!tr) return;
  try { await tr.applyConstraints({ advanced: [{ torch: !CAM.luz }] }); CAM.luz = !CAM.luz; } catch (e) { CAM.temLuz = false; }
  pintarCamera();
}
function camGaleria() {
  const aoUsar = CAM && CAM.aoUsar;
  fecharCamera();
  if (!aoUsar) return;
  escolherArquivo('image/*', true).then(async f => {
    if (!f) return;
    try { aoUsar([await imagemJPG(f)]); } catch (e) { toast(e.message); }
  });
}

async function iaLer() {
  const s = IAS;
  s.erro = ''; s.etapa = 'lendo'; pintarFolha();
  try {
    const corpo = { modo: 'auto', dica: s.dica, texto: s.texto };
    if (s.saldos) Object.assign(corpo, { saldos: true, pessoa: s.pessoa || '' });
    else if (s.soInvest) corpo.so_invest = true;
    if (s.ouvido && !s.arquivo) corpo.fala = true;
    if (s.arquivo && (s.arquivo.paginas || []).length > 1) corpo.anexos = s.arquivo.paginas.map(b64 => ({ b64 }));
    else if (s.arquivo) corpo.anexo = { b64: s.arquivo.dataUrl };
    if (s.arquivo && s.arquivo.pdf && s.pedeSenha && (s.senha || '').trim()) Object.assign(corpo, { senha: s.senha.trim(), guardar_senha: s.guardarSenha !== false, nome_arquivo: s.arquivo.nome });
    const r = await api.iaLer(corpo);
    if (s.pedeSenha && corpo.senha && corpo.guardar_senha) S.senhas = undefined;  // a senha nova entrou na lista
    if (!IAS) return;
    iaResultado(r);
  } catch (e) {
    if (!IAS) return;
    // PDF com senha: a folha pede a senha (e oferece guardar para as próximas faturas)
    if (e.codigo === 'senha_pdf') { s.pedeSenha = true; s.etapa = 'entrada'; s.erro = e.message; pintarFolha(); setTimeout(() => { const i = $('#ia-senha'); if (i) i.focus(); }, 60); return; }
    s.etapa = 'entrada'; s.erro = naoDeu('Não consegui ler.', e); pintarFolha();
  }
}
// o que a IA leu vai para a conferência (também a fatura que chegou por e-mail e já foi lida no servidor)
function iaResultado(r) {
  const s = IAS;
  const lanc = s.saldos || s.soInvest ? [] : r.lancamentos || [], invs = r.investimentos || [];
  for (const it of invs) {
    it.dono = donoDe(it.dono);
    if (s.saldos) it.aporte = 0;
    if (!it.existente && (s.saldos || s.soInvest)) it.existente = acharInvSaldo(it, s.pessoa || it.dono);
  }
  if (!lanc.length && !invs.length) { s.etapa = 'entrada'; s.erro = s.saldos ? 'A IA não encontrou nenhum saldo. Tente outro print ou cole a lista.' : s.soInvest ? 'A IA não encontrou investimento. Tente outra imagem ou cole o texto.' : 'A IA não encontrou gasto, recebimento, conta nem investimento. Tente outra imagem ou cole o texto.'; pintarFolha(); return; }
  s.itens = lanc.map((it, k) => Object.assign({ marcado: true, _k: k }, it)); // _k: a linha na leitura (a fatura que fica para conferir)
  s.invs = invs.map((it, k) => Object.assign({ marcado: true, _k: k }, it));
  s.vistos = iaVistos();
  if (s.itens.length) prepararRevisaoCaixa();
  s.etapa = 'revisao';
  pintarFolha();
}
// o campo da senha do PDF, quando o PDF tem senha e nenhuma cadastrada abriu
function campoSenhaPdf() {
  const s = IAS;
  if (!s.pedeSenha || !s.arquivo || !s.arquivo.pdf) return '';
  return `<div class="campo ia-senha"><label for="ia-senha">Senha do PDF</label>
      <input id="ia-senha" class="inp" data-ias="senha" value="${esc(s.senha || '')}" autocomplete="off" autocapitalize="off" spellcheck="false" placeholder="Ex.: os primeiros dígitos do CPF">
      ${linhaChave('ias-guardar', s.guardarSenha !== false, 'Guardar para as próximas faturas', 'As próximas faturas com essa senha abrem sozinhas.', 'ias-guardar')}</div>`;
}
// a conta de um banco: no cartão, a que tem cartão (se houver); senão a primeira
const contaDoBanco = (b, cartao) => { const cs = contas().filter(c => c.banco === b.id); return (cartao && cs.find(c => c.cartao)) || cs[0] || null; };
// o nome do banco que a IA viu, como na lista dos bancos comuns ("Banco Bradesco S.A." -> "Bradesco")
function nomeBancoVisto(nome) {
  const n = semAcento(nome);
  return BANCOS_COMUNS.find(x => n.includes(semAcento(x))) || String(nome || '').replace(/\s+/g, ' ').trim().slice(0, 30);
}
// o crédito na fatura que é o pagamento dela (não é recebimento): Pagamento online, pagamento recebido, pagto, débito
// automático; a IA marca (pagamento_fatura) ou o nome diz, num recebimento no cartão ou numa fatura de cartão (igual ao calc.py)
const RE_PAG_FATURA = /^(pagamento|pagto|pgto)\b|debito automatico|pagamento (recebido|online|da fatura|de fatura|efetuado)/;
const cartaoMaioria = l => l.filter(x => x && x.cartao).length > l.length / 2;
const ehPagamentoFatura = (x, cartao) => x.pagamento_fatura === true || (x.tipo === 'receita' && (!!x.cartao || cartao) && RE_PAG_FATURA.test(semAcento(x.descricao)));
function semPagamentosFatura(lanc) {
  const l = (lanc || []).filter(x => x && typeof x === 'object'), m = cartaoMaioria(l);
  return l.filter(x => !ehPagamentoFatura(x, m));
}
// a linha lida é igual a um destes lançamentos (o mesmo valor, até 2 dias de diferença e o mesmo começo do nome), ou ao fixo do mês já pago.
// 1.200.0: a mesma parcela da mesma compra, até 20 dias e uns centavos (a primeira vem com os que sobram; igual ao parece_lancado do
// ferramentas.py); e o id do banco (id_banco, do extrato): igual, é o mesmo; diferente, com o mesmo desenho, é outro
const desenhoId = id => id.replace(/[0-9a-f]/gi, '0');
const mesmoId = (l, it) => !!it.id_banco && l.id_banco === it.id_banco;
const outroId = (l, it) => !!it.id_banco && !!l.id_banco && !mesmoId(l, it) && desenhoId(l.id_banco) === desenhoId(it.id_banco);
const mesmoNome = (a, b) => semAcento(a).slice(0, 4) === semAcento(b).slice(0, 4);
const diasDaLinha = (l, it) => Math.abs(diasEntre(pData(l.data) || hoje(), pData(it.data) || hoje()));
function mesmoLancamento(l, it, ate) {
  if (l.tipo !== it.tipo) return false;
  const falta = Math.abs((+l.valor || 0) - it.valor);
  if (mesmoId(l, it)) return falta < 0.01 || diasDaLinha(l, it) <= 5;
  const vez = !!it.parcelas_total && l.parcela === `${it.parcela_atual}/${it.parcelas_total}`;
  return falta < (vez ? 0.105 : 0.01) && mesmoNome(l.descricao, it.descricao) && !outroId(l, it) && diasDaLinha(l, it) <= (vez ? 20 : ate);
}
const pareceLancado = (ls, it) => ls.some(l => mesmoLancamento(l, it, 2));
/* No extrato, cada linha procura o lançamento dela aqui, e cada lançamento explica uma linha só (duas compras iguais no mesmo dia são
   duas). O que já está pago, ou é compra no cartão, é «já lançado» (dup; ja: o nome daqui). O que estava a pagar ou a receber (o fixo do
   mês, a conta de água) leva a baixa (estava), em vez de entrar de novo; o aporte não: quem confirma escolhe o investimento.
   Na ordem: o id do banco; o nome e o valor, no dia e até 2 dias; só o valor, com outro nome (o banco escreve «PAG BOLETO NET», a casa,
   «Internet»), até 3 dias, ou até 10 no fixo e no que está a pagar; e o fixo que muda de valor (a luz), pelo nome. conta: a do
   extrato, quando o arquivo diz o banco */
const NOME_COMUM = /^(conta|boleto|fatura|mensal|pagamento|parcela|cartao)$/;
const nomeDentro = (nome, linha) => { const n = chaveDescricao(linha); return chaveDescricao(nome).split(' ').some(p => p.length > 3 && !NOME_COMUM.test(p) && n.includes(p)); };
function acharNoApp(itens, noCartao, conta) {
  if (!itens.length) return;
  const yms = itens.map(i => ymDe(i.data)).sort(), usados = new Set(), espera = l => !l.pago && !l.cartao;
  const ls = S.d.lancamentos.filter(l => !l.pulado).concat(lancamentosEntre(addYm(yms[0], -1), addYm(yms[yms.length - 1], 1)).filter(o => o.virtual));
  const serve = (l, it) => l.tipo === it.tipo && !!l.cartao === noCartao && !(conta && l.conta && l.conta !== conta) && !outroId(l, it);
  const quase = (l, it) => !(+l.valor > 0) || (it.valor > l.valor * 0.6 && it.valor < l.valor * 1.7);
  const regras = [
    (l, it) => mesmoId(l, it) && mesmoLancamento(l, it, 5),
    (l, it) => mesmoLancamento(l, it, 0),
    (l, it) => mesmoLancamento(l, it, 2),
    (l, it) => l.tipo === it.tipo && Math.abs(liquidoDe(l) - it.valor) < 0.01 && serve(l, it) && diasDaLinha(l, it) <= (l.recorrencia || espera(l) ? 10 : 3),
    (l, it) => !!l.recorrencia && l.tipo === 'despesa' && espera(l) && quase(l, it) && serve(l, it) && nomeDentro(l.descricao, it.descricao) && diasDaLinha(l, it) <= 10,
  ];
  for (const regra of regras) for (const it of itens) {
    if (it.dup || it.estava) continue;
    const l = ls.filter(x => !usados.has(x) && regra(x, it)).sort((x, y) => diasDaLinha(x, it) - diasDaLinha(y, it))[0];
    if (!l) continue;
    usados.add(l);
    if (!espera(l) || ehAporte(l) || it.situacao === 'pendente') Object.assign(it, { dup: true, marcado: false, ja: l.descricao });
    else Object.assign(it, { estava: l, categoria: l.categoria || it.categoria, conta: l.conta || it.conta });
  }
}
const contaDaLinha = (d, l) => d.lancamentos.find(y => y.id === l.id || (l.recorrencia && y.recorrencia === l.recorrencia && y.competencia === l.competencia));
// a baixa: fica pago no dia e no valor do banco (com descontos ou partes, o valor dele já é o que caiu). false: a conta saiu nesse meio tempo
function darBaixa(d, it) {
  const l = it.estava, mud = Object.assign({ pago: true, data: it.data, categoria: it.categoria, conta: it.conta || '' }, temDescontos(l) || temPartes(l) ? {} : { valor: it.valor },
    it.id_banco ? { id_banco: it.id_banco } : {});
  let x = contaDaLinha(d, l);
  if (x) Object.assign(x, mud);
  else if (l.virtual) d.lancamentos.push(x = materializar(l, mud));
  else return false;
  baixaVinculados(d, x);
  return true;
}
function abrirEstava(k) {
  const it = IAS && IAS.itens[k], l = it && it.estava;
  if (!l) return;
  const op = (v, icone, t, sub) => `<button class="op" data-a="ia-estava-usar" data-i="${k}" data-v="${v}"><div class="op-ic">${ic(icone)}</div><div class="op-t"><b>${t}</b><span>${sub}</span></div>${!v === !!it.separado ? ic('check', 'chev') : ''}</button>`;
  abrirFolha(() => ({
    titulo: ehRec(l) ? 'Estava a receber' : 'Estava a pagar', icone: 'clock',
    corpo: `<p class="da-intro junta">${esc(it.descricao)} · ${brl(it.valor)}</p><div class="ia-fixos">
      ${op('1', 'check', `É ${esc(l.descricao)}, de ${fDataC(pData(l.data))}`, ehRec(l) ? 'Fica como recebido.' : 'Fica como pago.')}
      ${op('', 'plus', 'Lançar separado', 'Vira outro lançamento.')}</div>`,
  }), null, true);
}
// na fatura, a parcela 3/10 vem com o dia da compra, dois meses antes: a data dela é a da vez. O fim é a compra mais nova das outras
// linhas (igual ao datas_das_parcelas do ferramentas.py)
function datasDasParcelas(itens) {
  const fim = pData(itens.filter(i => !(i.parcela_atual > 1)).map(i => i.data).sort().pop());
  if (fim) for (const it of itens) {
    if (!(it.parcela_atual > 1) || diasEntre(pData(it.data), fim) <= 31) continue;
    const vez = somaMeses(it.data, it.parcela_atual - 1);
    if (diasEntre(fim, pData(vez)) <= 31) it.data = vez;
  }
}
// no extrato da conta, o pagamento da fatura do cartão: com o cartão no app, as compras já contam. Pelo nome (a fatura do celular não
// é essa) ou pelo total de uma fatura daqui
const RE_PAGOU_FATURA = /^(pag\w*|pgto) (da |de )?fatura$|\b(pag\w*|pgto|gastos|deb\w*)\b.*\bcartao (de )?cred|\bfatura\b.*\bcartao\b/;
function pagouFatura(it, faturas) {
  return it.tipo === 'despesa' && contas().some(c => c.cartao) && (RE_PAGOU_FATURA.test(semAcento(it.descricao))
    || faturas.some(f => Math.abs(f.total - it.valor) < 0.01 && Math.abs(diasEntre(pData(f.dc), pData(it.data))) <= 10));
}
const fixoLancado = (ls, it) => !!it.fixo && ls.some(l => l.recorrencia === it.fixo && l.competencia === it.fixoMes && !l.pulado && l.pago && Math.abs((+l.valor || 0) - it.valor) < 0.01);
/* 1.192.0: a mesma leitura (a fatura do e-mail, a foto da Conversa) conferida em dois aparelhos. O que o outro lançou depois que a
   conferência abriu aqui (vistos: o que havia nessa hora) não entra de novo: a linha fica desmarcada, e a pessoa confere; se era tudo,
   está feito. */
const iaVistos = () => ({ lanc: new Set(S.d.lancamentos.map(l => l.id)), inv: new Map(S.d.investimentos.map(i => [i.id, valorHoje(i)])) });
function conferirRepetidos(d, s, ml, mi) {
  if (!s.vistos) return;
  const novos = d.lancamentos.filter(l => !s.vistos.lanc.has(l.id));
  const lancou = it => pareceLancado(novos, it) || fixoLancado(d.lancamentos, it) || (it.estava && !it.separado && !!(contaDaLinha(d, it.estava) || {}).pago);
  const aplicou = it => {
    const ex = it.existente && d.investimentos.find(i => i.id === it.existente);
    if (ex) return it.aporte > 0 && !(it.valor > 0) && Math.abs(valorHoje(ex) - s.vistos.inv.get(ex.id) - it.aporte) < 0.01;  // o saldo lido não soma: pode gravar de novo
    return d.investimentos.some(i => !s.vistos.inv.has(i.id) && semAcento(i.nome) === semAcento(it.nome) && Math.abs((+i.valor || 0) - it.valor) < 0.01);
  };
  const rep = [...ml.filter(it => !it.dup && lancou(it)), ...mi.filter(it => !it.dup && aplicou(it))];
  if (!rep.length) return;
  for (const it of rep) Object.assign(it, { dup: true, marcado: false });
  if (rep.length < ml.length + mi.length) recusar();
  recusar('Já foi salvo em outro aparelho.', true);
}
function prepararRevisaoCaixa() {
  const s = IAS;
  datasDasParcelas(s.itens);
  const cartao = s.itens.filter(i => i.cartao).length > s.itens.length / 2;
  const nomeBanco = (s.itens.find(i => i.banco) || {}).banco;
  const b = bancoPorNome(nomeBanco);
  const cs = contas();
  // a IA viu um banco que não está cadastrado (a fatura de um banco que ainda não está em Bancos): fica sem conta, com
  // o botão para cadastrar ali mesmo, em vez de cair noutro banco
  s.bancoNovo = nomeBanco && !b ? nomeBancoVisto(nomeBanco) : '';
  s.cartaoMaioria = cartao;
  const conta = b ? contaDoBanco(b, cartao) : s.bancoNovo ? null : (cartao ? cs.find(c => c.cartao) : null) || cs[0];
  s.conta = conta?.id || '';
  s.cartao = cartao && !!conta?.cartao;
  const yms = s.itens.map(i => ymDe(i.data)).sort(), daConta = !!s.extrato && !cartao;
  const faturas = daConta ? faturasDe(lancamentosEntre(addYm(yms[0], -1), addYm(yms[yms.length - 1], 1))) : [];
  for (const it of s.itens) {
    // cada linha com a sua conta: a do banco que a IA viu nela (no cartão, se ela viu compra no cartão e a conta tem
    // cartão); um banco que não está cadastrado, sem conta; sem banco, a de todos
    const bi = bancoPorNome(it.banco);
    const ci = bi && contaDoBanco(bi, it.cartao);
    it.conta = (ci || (it.banco && !bi ? null : conta))?.id || '';
    // 1.192.0: a receita no cartão é o estorno (desconta da fatura); o pagamento da própria fatura, não
    it.noCartao = !ehPagamentoFatura(it, cartao) && !!contaDe(it.conta)?.cartao && (ci ? it.cartao === true : s.cartao && it.cartao !== false);
    if (!it.categoria || it.categoria === 'c-outros-receb' || it.categoria === 'c-outros-gastos') it.categoria = categoriaAprendida(it.tipo, it.descricao) || it.categoria;  // 1.98.0
    if (!it.categoria) it.categoria = it.tipo === 'receita' ? 'c-outros-receb' : 'c-outros-gastos';
    // 1.157.0: o Salário (fixo, sempre lá) não é a sobra de um recebimento que a IA não soube dizer
    if (!S.d.categorias.some(c => c.id === it.categoria)) it.categoria = S.d.categorias.find(c => c.tipo === it.tipo && c.id !== SALARIO)?.id || '';
    it.dup = !s.extrato && pareceLancado(S.d.lancamentos, it);
    if (it.dup) it.marcado = false;
    // o pagamento da própria fatura (a IA marca, ou o nome diz: Pagamento online, pagamento recebido...): fica desmarcado, no fim
    it.desconsiderado = ehPagamentoFatura(it, cartao) || (daConta && pagouFatura(it, faturas));
    if (it.desconsiderado) it.marcado = false;
  }
  if (s.extrato) acharNoApp(s.itens.filter(i => !i.desconsiderado), cartao, b ? s.conta : '');
  // a fatura de um remetente ligado a um fixo (Sempre é um fixo): a primeira despesa vai para o fixo do mês, na
  // conta e na categoria dele; já lançada e paga com o mesmo valor, parece já lançada
  const r = s.fixoEmail && S.d.recorrencias.find(x => x.id === s.fixoEmail), alvo = r && s.itens.find(i => i.tipo === 'despesa');
  if (alvo) {
    Object.assign(alvo, { fixo: r.id, fixoNome: r.descricao, fixoMes: ymDe(alvo.data) });
    alvo.dup = fixoLancado(S.d.lancamentos, alvo);
    if (r.categoria && S.d.categorias.some(c => c.id === r.categoria)) alvo.categoria = r.categoria;
    if (r.conta && contaDe(r.conta)) { alvo.conta = r.conta; alvo.noCartao = !!r.cartao && !!contaDe(r.conta).cartao; }
    alvo.marcado = !alvo.dup;
  }
}
// Conferir o que a IA leu: lançamentos e investimentos juntos, um botão salva tudo o que estiver marcado
function revisaoIA() {
  const s = IAS, nl = s.itens.length, ni = s.invs.length;
  const ml = s.itens.filter(i => i.marcado), mi = s.invs.filter(i => i.marcado);
  const achou = [nl ? plural(nl, 'lançamento', 'lançamentos') : '', ni ? plural(ni, 'investimento', 'investimentos') : ''].filter(Boolean).join(' e ');
  const ja = s.extrato ? s.itens.filter(i => i.dup && !i.desconsiderado).length : 0;
  let corpo = `<p class="da-intro curta">Achei <b style="color:var(--text)">${s.saldos ? plural(ni, 'saldo', 'saldos') : achou}</b>${ja ? `, ${ja === nl ? (nl > 1 ? 'todos já lançados' : 'já lançado') : plural(ja, 'já lançado', 'já lançados')}` : ''}.${ja && ja === nl ? '' : ' Desmarque o que não quiser.'}</p>`;
  if (nl) corpo += `${ni ? `<h3 class="ia-sec">${ic('fluxo', 'ic-s')}Lançamentos</h3>` : ''}${revisaoCaixa()}`;
  if (ni) corpo += `${nl ? `<h3 class="ia-sec">${ic('wallet', 'ic-s')}Investimentos</h3>` : ''}${revisaoInvest()}`;
  if (s.itens.some(i => i.parcelas_total > i.parcela_atual)) corpo += campoOpcoes(linhaChave('iac-futuras', s.futuras, 'Lançar as próximas parcelas', 'Aparecem nas faturas dos próximos meses.', 'iac-futuras'));
  const total = ml.reduce((a, i) => a + (i.tipo === 'receita' ? i.valor : -i.valor), 0);
  const n = ml.length + mi.length;
  const rot = s.saldos ? `Atualizar ${n}` : nl && !ni ? `Adicionar ${n}\u00a0· ${total < 0 ? '−' : ''}${brl(Math.abs(total), 0)}` : `Adicionar ${n}`;  // 1.131.2
  return { titulo: s.saldos ? 'Conferir os saldos' : nl && ni ? 'Conferir o que a IA leu' : nl ? 'Conferir lançamentos' : 'Conferir investimentos', corpo,
    // 1.163.0 (o dono: "Já falei 200x que vale pra tudo"): o Adicionar e abrir outro também no que a IA leu (grava e volta
    // para a leitura, limpa); não nos saldos (atualiza), na fatura do e-mail (tem o Ignorar) nem no que veio da Conversa.
    // Com ele, o Voltar fica só com a seta, para os dois do mesmo tamanho caberem
    pe: s.email ? `<button class="btn" data-a="email-ignorar">${ic('x')}Ignorar</button><button class="btn pri" data-a="ia-salvar"${n ? '' : ' disabled'}>${ic(s.saldos ? 'check' : 'plus')}${rot}</button>`
      : s.saldos || s.chat ? `<button class="btn" data-a="ia-voltar">${ic('back')}Voltar</button><button class="btn pri" data-a="ia-salvar"${n ? '' : ' disabled'}>${ic(s.saldos ? 'check' : 'plus')}${rot}</button>`
      : `<button class="btn so-ic" data-a="ia-voltar" aria-label="Voltar" title="Voltar">${ic('back')}</button>${botaoOutro('ia-outro').replace('data-mais="1"', `data-mais="1"${n ? '' : ' disabled'}`)}<button class="btn pri" data-a="ia-salvar"${n ? '' : ' disabled'}>${ic('plus')}${rot}</button>` };
}
// o lançamento fica pago ou pendente: Automática segue o que a IA viu (conta a pagar, a receber) e, sem isso, a data
function iaPago(it, data) {
  const s = IAS;
  if (s.situacao === 'pago') return true;
  if (s.situacao === 'apagar') return false;
  // compra no cartão segue a fatura (paga quando a fatura vence), não o que a IA achou
  const cartao = iaNoCartao(it);
  if (!cartao && it.situacao === 'feito') return true;
  if (!cartao && it.situacao === 'pendente') return false;
  return dataCaixa({ data, conta: it.conta, cartao }) <= iso(hoje());
}
// no cartão: cada linha escolhe a conta e, se ela tiver cartão, se foi no cartão de crédito; o Lançar todos em muda todas
const podeCartaoIA = it => it.tipo === 'despesa' || (!!it.cartao && !it.desconsiderado);  // a receita, só o estorno
function iaNoCartao(it) {
  return !!it.noCartao && !!contaDe(it.conta)?.cartao;
}
function opcoesContaIA(it) {
  const v = it.conta ? it.conta + (iaNoCartao(it) ? '|c' : '') : '';
  const op = (val, txt) => `<option value="${val}"${val === v ? ' selected' : ''}>${esc(txt)}</option>`;
  // 1.192.0: o tipo primeiro («Crédito · Banco Lua · Ana»): é o que se confere aqui, e num nome comprido era o que o campo cortava
  const nome = (c, tipo) => (tipo ? tipo + ' · ' : '') + nomeConta(c);
  return op('', 'Sem conta') + contas().map(c => op(c.id, nome(c, c.cartao && it.tipo === 'despesa' ? (c.debito === false ? 'Pix' : 'Débito') : ''))
    + (c.cartao ? op(c.id + '|c', nome(c, it.tipo === 'despesa' ? 'Crédito' : 'Estorno')) : '')).join('');
}
function revisaoCaixa() {
  const s = IAS;
  // o Lançar todos em fica marcado quando todas as linhas estão na mesma conta
  const todas = [...new Set(s.itens.map(i => i.conta || ''))], uma = todas.length === 1 ? todas[0] : null;
  const conta = uma != null ? contaDe(uma) : null, desp = s.itens.filter(i => i.tipo === 'despesa');
  const todasCartao = desp.length && desp.every(iaNoCartao), nenhumaCartao = desp.every(i => !iaNoCartao(i));
  return `<div class="campo"><div class="lbl">Lançar todos em</div><div class="chips" style="margin:0">
      <button class="chip${uma === '' ? ' on' : ''}" data-a="iac-conta" data-v="">${ic('x', 'ic-s')}Sem conta</button>
      ${contas().map(k => `<button class="chip${uma === k.id ? ' on' : ''}" data-a="iac-conta" data-v="${k.id}" style="--c:${corOk(k.cor) || '#B5B9C2'}"><span class="bol"></span>${esc(nomeConta(k))}</button>`).join('')}
      <button class="chip add" data-a="iac-banco-novo">${ic('plus', 'ic-s')}${esc(s.bancoNovo || 'Banco')}</button></div>
      ${s.bancoNovo ? `<div class="ajuda">${esc(s.bancoNovo)} não está nos seus bancos.</div>` : ''}
      ${conta?.cartao && desp.length ? `<div class="seg mini sob"><button class="${nenhumaCartao ? 'on' : ''}" data-a="iac-cartao" data-v="">${ic('wallet', 'ic-s')}${semCartao(conta)}</button><button class="${todasCartao ? 'on' : ''}" data-a="iac-cartao" data-v="1">${ic('card', 'ic-s')}Cartão de crédito</button></div>` : ''}</div>
    ${s.extrato ? '' : `<div class="campo"><div class="lbl">Situação</div><div class="seg mini" style="margin:0">
      <button class="${s.situacao === 'auto' ? 'on' : ''}" data-a="iac-sit" data-v="auto">${ic('auto')}Automática</button>
      <button class="${s.situacao === 'pago' ? 'on' : ''}" data-a="iac-sit" data-v="pago">${ic('check')}Tudo pago</button>
      <button class="${s.situacao === 'apagar' ? 'on' : ''}" data-a="iac-sit" data-v="apagar">${ic('clock')}Tudo pendente</button></div>
      ${s.situacao === 'auto' ? `<div class="ajuda">Contas a pagar e a receber ficam pendentes; o resto, pela data.</div>` : ''}</div>`}
    ${(() => {
    // os pagamentos da própria fatura (Pagamento online, pagamento recebido...) ficam no fim, desmarcados: não são recebimento
    const linha = (it, k) => {
      const cats = S.d.categorias.filter(c => c.tipo === it.tipo);
      return `<div class="ia-item${it.marcado ? '' : ' off'}">
        <button class="ia-check${it.marcado ? ' on' : ''}" data-a="ia-marca" data-i="${k}" aria-label="${it.marcado ? 'Desmarcar' : 'Marcar'}">${it.marcado ? ic('check', 'ic-s') : ''}</button>
        <div class="ia-item-t"><b>${esc(it.descricao)}</b>
          <span>${fDataC(pData(it.data))}${it.parcelas_total ? ` · parcela ${it.parcela_atual}/${it.parcelas_total}` : ''}${iaNoCartao(it) ? ' · na fatura' : iaPago(it, it.data) ? '' : ` · <b class="ia-pend">${it.tipo === 'receita' ? 'a receber' : 'a pagar'}</b>`}${it.dup ? ` · <em>${!it.ja ? 'parece já lançado' : mesmoNome(it.ja, it.descricao) ? 'já lançado' : `já lançado como ${esc(it.ja)}`}</em>` : ''}${it.confianca === 'baixa' ? ' · <em>confira</em>' : ''}</span>
          ${it.estava ? `<button class="ia-fixo" data-a="ia-estava" data-i="${k}">${ic(it.separado ? 'plus' : 'clock', 'ic-s')}${it.separado ? 'Separado de' : ehRec(it) ? 'Estava a receber:' : 'Estava a pagar:'} ${esc(it.estava.descricao)}, ${fDataC(pData(it.estava.data))}</button>`
            : it.fixo ? `<button class="ia-fixo" data-a="ia-fixo" data-i="${k}">${ic('repeat', 'ic-s')}${it.fixo === 'novo' ? `Novo fixo · todo dia ${diaDe(it.data)}` : `Fixo ${esc(it.fixoNome)} · ${nomeMes(it.fixoMes, true)}`}</button>`
            : it.tipo === 'despesa' && !it.parcelas_total ? `<button class="ia-fixar" data-a="ia-fixo" data-i="${k}">${ic('repeat', 'ic-s')}Fixo</button>` : ''}</div>
        <b class="${it.tipo === 'receita' ? 'ent' : 'sai'}">${it.tipo === 'receita' ? '+' : '−'} ${brl(it.valor)}</b>
        <div class="ia-item-x dois">
          <select class="inp ia-cat" data-iai="categoria" data-i="${k}" aria-label="Categoria">${cats.map(c => `<option value="${c.id}"${c.id === it.categoria ? ' selected' : ''}>${esc(c.nome)}</option>`).join('')}</select>
          <select class="inp ia-cat" data-iai="contasel" data-i="${k}" aria-label="Conta">${opcoesContaIA(it)}</select></div></div>`;
    };
    const ks = s.itens.map((it, k) => k), fora = ks.filter(k => s.itens[k].desconsiderado);
    // Marcar todos e Desmarcar todos (com muitas linhas, uma por uma não dá): marcar deixa de fora os que parecem já lançados
    // e os pagamentos da fatura, que a pessoa marca um por um se quiser
    const princ = s.itens.filter(i => !i.desconsiderado), marcaveis = princ.filter(i => !i.dup);
    const todos = princ.length > 1 ? `<div class="btns-2 ia-todos"><button class="btn out" data-a="ia-todos" data-v="1"${marcaveis.every(i => i.marcado) ? ' disabled' : ''}>${ic('check', 'ic-s')}Marcar todos</button>
      <button class="btn out" data-a="ia-todos" data-v=""${s.itens.some(i => i.marcado) ? '' : ' disabled'}>${ic('x', 'ic-s')}Desmarcar todos</button></div>` : '';
    // no extrato, os já lançados vão para o fim, fechados: à vista fica o que é novo
    const jaLa = k => !!s.extrato && s.itens[k].dup, vista = ks.filter(k => !s.itens[k].desconsiderado && !jaLa(k)), rep = ks.filter(k => !s.itens[k].desconsiderado && jaLa(k));
    return `${vista.length ? `${todos}<div class="ia-itens">${vista.map(k => linha(s.itens[k], k)).join('')}</div>` : ''}`
      + recolhido('ia-rep', 'Já lançados', rep.length, () => `<div class="ia-itens">${rep.map(k => linha(s.itens[k], k)).join('')}</div>`, 'check')
      + recolhido('ia-fora', 'Pagamentos desconsiderados', fora.length, `<div class="ajuda topo">${fora.some(k => s.itens[k].tipo === 'despesa') ? 'A fatura já conta pelas compras dela. Marque se quiser lançar também o pagamento.'
        : 'O pagamento da fatura não é recebimento. Marque se quiser lançar.'}</div>
        <div class="ia-itens">${fora.map(k => linha(s.itens[k], k)).join('')}</div>`);
    })()}`;
}
// salva o que estiver marcado nos dois grupos de uma vez
async function salvarIA(eOutro) {
  const s = IAS, outro = !!eOutro && !s.saldos && !s.email && !s.chat;
  const ml = s.itens.filter(i => i.marcado), mi = s.invs.filter(i => i.marcado);
  if (!ml.length && !mi.length) return;
  // a imagem lida fica guardada com os investimentos salvos
  if (mi.length && s.arquivo && !s.arquivo.pdf && !s.arquivo.foto) {
    try { const r = await api.foto(s.arquivo.dataUrl); s.arquivo.foto = r.arquivo; if (DEMO) DEMO_FOTOS[r.arquivo] = s.arquivo.dataUrl; } catch (e) { /* salva sem a imagem */ }
  }
  let msg = [ml.length ? plural(ml.length, 'lançamento', 'lançamentos') : '', mi.length ? plural(mi.length, 'investimento', 'investimentos') : ''].filter(Boolean).join(' e ') + (s.extrato ? ' do extrato' : ' pela IA');
  if (s.saldos) { const ap = mi.map(difSaldo).filter(x => x && x.dif > 0).reduce((a, x) => a + x.dif, 0); msg = `${plural(mi.length, 'saldo atualizado', 'saldos atualizados')}${ap > 0 ? ` · aportes ${brl(ap, 0)}` : ''}`; }
  persistir(d => {
    conferirRepetidos(d, s, ml, mi);
    if (ml.length) aplicarIACaixa(d, ml);
    if (mi.length) aplicarIAInvest(d, mi);
  }, outro ? ADICIONADO : msg).then(ok => {
    if (!ok) return;
    if (outro && IAS === s) {
      // a leitura de novo, limpa, com o que se repete (a conta, o cartão, a situação, as parcelas e de quem é)
      IAS = Object.assign({}, s, { etapa: 'entrada', rec: 'off', arquivo: null, texto: '', itens: [], invs: [], erro: '', ouvido: '' });
      return depoisDoOutro(s.extrato ? '#folhas [data-a="ext-arq"]' : '#ia-txt');
    }
    // 1.69.0: a fatura do e-mail fica para conferir até lançar todas as linhas, só com as que ficaram (sem as que parecem
    // já lançadas e os pagamentos da fatura); o Ignorar encerra o resto
    if (s.email) {
      const resto = { lancamentos: s.itens.filter(i => !i.marcado && !i.dup && !i.desconsiderado).map(i => i._k), investimentos: s.invs.filter(i => !i.marcado).map(i => i._k) };
      resto.sem_fixo = !!s.itens.find(i => i.fixo && i.marcado); // o fixo (ou um novo) já lançado: o resto não vai para ele
      (resto.lancamentos.length || resto.investimentos.length ? api.emailResto(s.email, resto) : api.emailAcao('feito', s.email))
        .then(r => { S.emails = r; render(); }).catch(() => {});
    }
    if (s.chat) { fecharFolha(false, true); marcarAcaoChat(s.chat.id, s.chat.chave); return; } // aberta do chat: volta para a conversa
    fecharFolha();
    if (ml.length) { S.ui.tab = 'caixa'; S.ui.cxModo = 'lista'; } else S.ui.tab = 'investimentos';
    render();
  });
}
function aplicarIACaixa(d, itens) {
  const s = IAS;
  {
    const antes = S.d;
    for (const it of itens) {
      if (it.estava && !it.separado && darBaixa(d, it)) continue;
      const cartao = iaNoCartao(it);
      const base = { tipo: it.tipo, descricao: it.descricao, valor: it.valor, categoria: it.categoria, conta: it.conta || '', cartao, obs: '' };
      // aplicação nos investimentos vira uma saída do tipo Aporte
      if (it.tipo === 'despesa' && it.categoria === 'c-investimentos') Object.assign(base, { aporte: true, cartao: false });
      const pago = data => iaPago(it, data), doBanco = it.id_banco ? { id_banco: it.id_banco } : {};
      if (it.fixo === 'novo') {
        // o fixo novo, feito da linha: todo mês no dia da data, desde o mês dela
        const r = { id: 'r-' + uid(), tipo: 'despesa', descricao: String(it.descricao).slice(0, 60), valor: it.valor, categoria: it.categoria, conta: it.conta || '', cartao,
          obs: '', dia: diaDe(it.data), inicio: ymDe(it.data), fim: null };
        d.recorrencias.push(r);
        lancarNoFixo(d, Object.assign({}, it, { fixo: r.id }), cartao, pago);
        continue;
      }
      if (it.fixo && d.recorrencias.some(r => r.id === it.fixo)) { lancarNoFixo(d, it, cartao, pago); continue; }
      if (it.parcelas_total && it.parcela_atual) {
        const g = 'g-' + uid();
        const ultimo = s.futuras ? it.parcelas_total : it.parcela_atual;
        for (let p = it.parcela_atual; p <= ultimo; p++) {
          const data = somaMeses(it.data, p - it.parcela_atual);
          d.lancamentos.push(Object.assign({ id: uid() }, base, { data, parcela: `${p}/${it.parcelas_total}`, grupo: g, pago: p === it.parcela_atual ? pago(data) : false }, p === it.parcela_atual ? doBanco : {}));
        }
      } else d.lancamentos.push(Object.assign({ id: uid() }, base, { data: it.data, pago: pago(it.data) }, doBanco));
    }
    S.d = antes;
  }
}
// diferença entre o saldo que a IA leu e o valor de hoje do investimento: o aporte (ou o resgate, se for menos)
function difSaldo(it) {
  const ex = it.existente && S.d.investimentos.find(i => i.id === it.existente);
  if (!ex || !(it.valor > 0) || (it.aporte > 0 && !IAS.saldos)) return null;
  return { ex, antes: round2(valorHoje(ex)), dif: round2(it.valor - valorHoje(ex)) };
}
function opcoesInvSaldo(sel) {
  const meus = S.d.investimentos.filter(i => i.titular !== 'terceiros'), grupos = [['Meus', meus], ...pessoas().map(p => [p, S.d.investimentos.filter(i => i.titular === 'terceiros' && i.terceiro === p)])];
  const op = i => `<option value="${esc(i.id)}"${i.id === sel ? ' selected' : ''}>${esc(i.nome)}${bancoDe(i.banco) ? ' · ' + esc(bancoDe(i.banco).nome) : ''}</option>`;
  return `<option value=""${!sel ? ' selected' : ''}>Novo investimento</option>${grupos.filter(g => g[1].length).map(([n, l]) => `<optgroup label="${esc(n)}">${l.map(op).join('')}</optgroup>`).join('')}`;
}
function revisaoInvest() {
  const s = IAS;
  const difs = s.invs.filter(i => i.marcado).map(difSaldo).filter(Boolean);
  const ap = difs.filter(x => x.dif > 0).reduce((a, x) => a + x.dif, 0), rs = difs.filter(x => x.dif < 0).reduce((a, x) => a - x.dif, 0);
  const donoNovo = it => s.pessoa && s.pessoa !== 'meu' ? s.pessoa : s.pessoa === 'meu' ? '' : it.dono || '';
  return `${difs.length ? `<div class="ia-saldos-res"><span>Aportes <b class="ent">${brl(ap)}</b></span>${rs > 0.005 ? `<span>Resgates <b class="sai">${brl(rs)}</b></span>` : ''}</div>`
      : ''}
    <div class="ia-itens">${s.invs.map((it, k) => {
      const ex = it.existente && S.d.investimentos.find(i => i.id === it.existente), df = difSaldo(it);
      const linha = df ? (df.dif > 0.005 ? `Aporte de <b>${brl(df.dif)}</b>: ${brl(df.antes)} → ${brl(it.valor)}` : df.dif < -0.005 ? `Resgate de <b>${brl(-df.dif)}</b>: ${brl(df.antes)} → ${brl(it.valor)}` : `Sem mudança: ${brl(it.valor)}`)
        : ex && it.aporte > 0 && !(it.valor > 0) ? `Aplica ${brl(it.aporte)} em ${esc(ex.nome)}: ${brl(valorHoje(ex))} → ${brl(valorHoje(ex) + it.aporte)}` : ex ? `Atualiza ${esc(ex.nome)}: ${brl(valorHoje(ex))} → ${brl(it.valor)}` : '';
      const direita = df ? `<b class="${df.dif > 0.005 ? 'ent' : df.dif < -0.005 ? 'sai' : ''}">${df.dif > 0.005 ? '+ ' : df.dif < -0.005 ? '− ' : ''}${brl(Math.abs(df.dif))}</b>` : `<b>${brl(it.aporte > 0 && !(it.valor > 0) ? it.aporte : it.valor)}</b>`;
      return `<div class="ia-item${it.marcado ? '' : ' off'}">
        <button class="ia-check${it.marcado ? ' on' : ''}" data-a="ia-marca-inv" data-i="${k}" aria-label="${it.marcado ? 'Desmarcar' : 'Marcar'}">${it.marcado ? ic('check', 'ic-s') : ''}</button>
        <div class="ia-item-t"><b>${esc(s.saldos ? [it.banco, it.banco && semAcento(it.nome) === semAcento(it.banco) ? '' : it.nome].filter(Boolean).join(' · ') || it.nome : it.nome)}</b>
          ${s.saldos ? '' : `<span>${esc([it.banco, tipoDe(it.tipo).nome, rotuloTaxa(it), it.vencimento ? 'vence ' + fData(pData(it.vencimento)) : ''].filter(Boolean).join(' · '))}</span>`}</div>
        ${direita}
        <div class="ia-item-x">
          <select class="inp ia-cat" data-iav="existente" data-i="${k}" aria-label="Investimento">${opcoesInvSaldo(it.existente)}</select>
          ${linha ? `<span class="ia-atualiza">${linha}</span>` : `<span class="ia-atualiza novo">Novo investimento${donoNovo(it) ? ` de ${esc(donoNovo(it))}` : ''}${s.saldos || s.soInvest ? `, com ${brl(it.valor)}` : ''}</span>`}
          ${it.dup ? '<span><em>Já foi salvo em outro aparelho</em></span>' : it.confianca === 'baixa' ? '<span><em>Confira os números</em></span>' : ''}
          <button class="link" data-a="iai-revisar" data-i="${k}">${ic('edit', 'ic-s')}Revisar antes</button></div></div>`;
    }).join('')}</div>`;
}
const donoIA = it => IAS.pessoa && IAS.pessoa !== 'meu' ? IAS.pessoa : IAS.pessoa === 'meu' ? '' : it.dono || '';
function aplicarIAInvest(d, itens) {
  const s = IAS, hj = iso(hoje());
  const foto = s.arquivo?.foto;
  {
    for (const it of itens) {
      const ex = it.existente && d.investimentos.find(i => i.id === it.existente);
      if (ex) {
        // "apliquei 3 mil no CDB": a IA manda o aporte sem o saldo, e ele soma ao valor de hoje
        const valor = it.aporte > 0 && !(it.valor > 0) ? round2(valorHoje(ex) + it.aporte) : it.valor;
        definirValor(ex, valor, it.aporte > 0 && !(it.valor > 0) ? hj : it.data_valor || hj);
        if (!ex.vencimento && it.vencimento) ex.vencimento = it.vencimento;
        if (foto) ex.fotos = [...(ex.fotos || []), foto];
        continue;
      }
      let b = bancoPorNome(it.banco, d);
      if (!b && it.banco) { b = { id: 'b-' + uid(), nome: it.banco, cor: CORES_BANCO.find(c => !d.bancos.some(x => x.cor === c)) || CORES_BANCO[0], obs: '', contas: [] }; d.bancos.push(b); }
      d.investimentos.push({ id: uid(), nome: it.nome, banco: b?.id || '', tipo: it.tipo, valor: it.valor, data_valor: it.data_valor || hj,
        indexador: it.indexador, taxa: ['poupanca', 'parado'].includes(it.indexador) ? 0 : it.taxa, liquidez: it.liquidez, vencimento: it.vencimento || null,
        titular: donoIA(it) ? 'terceiros' : 'meu', terceiro: donoIA(it), obs: it.aplicado ? `Valor aplicado: ${brlFora(it.aplicado).replace(/\u00a0/g, ' ')}` : '', fotos: foto ? [foto] : [],
        criado_em: new Date().toISOString(), atualizado_em: new Date().toISOString() });
    }
  }
}
// Revisar antes: corrige o que a IA leu sem sair da conferência (Voltar ou Pronto voltam para a lista)
function revisarItemInvest(k) {
  IAS.edit = { k, r: Object.assign({}, IAS.invs[k]) };
  IAS.etapa = 'item';
  pintarFolha();
}
function revisarItemHTML() {
  const r = IAS.edit.r, ex = r.existente && S.d.investimentos.find(i => i.id === r.existente), ix = idxDe(r.indexador);
  const valor = `<div class="campo"><label for="iae-v">${ex ? 'Saldo de agora' : 'Valor de hoje'}</label><div class="pref grande"><span>R$</span><input id="iae-v" data-iae="valor" inputmode="numeric" value="${r.valor ? NF2.format(r.valor) : ''}" placeholder="0,00"></div>
      ${ex ? `<div class="ajuda">${esc(ex.nome)}: ${brl(valorHoje(ex))} hoje.</div>` : ''}</div>`;
  let corpo = valor;
  if (!ex) corpo = `<div class="campo"><label for="iae-nome">Nome</label><textarea id="iae-nome" class="inp grow" rows="1" data-iae="nome" autocomplete="off">${esc(r.nome)}</textarea></div>
      ${valor}
      <div class="campo"><label for="iae-banco">Banco</label><input id="iae-banco" class="inp" data-iae="banco" value="${esc(r.banco)}" data-sug="dl-iae-bancos" autocomplete="off">
        <datalist id="dl-iae-bancos">${[...new Set([...S.d.bancos.map(b => b.nome), ...BANCOS_COMUNS])].map(n => `<option value="${esc(n)}">`).join('')}</datalist></div>
      <div class="campos-2"><div class="campo"><label for="iae-tipo">Tipo</label><select id="iae-tipo" class="inp" data-iae="tipo">${TIPOS.map(t => `<option value="${t.id}"${t.id === r.tipo ? ' selected' : ''}>${esc(t.nome)}</option>`).join('')}</select></div>
        <div class="campo"><label for="iae-idx">Rendimento</label><select id="iae-idx" class="inp" data-iae="indexador">${IDX.filter(x => !x.oculto || x.id === r.indexador).map(x => `<option value="${x.id}"${x.id === r.indexador ? ' selected' : ''}>${esc(x.nome)}</option>`).join('')}</select></div></div>
      ${ix.taxa ? `<div class="campo"><label for="iae-taxa">Taxa (${esc(ix.suf)})</label><input id="iae-taxa" class="inp" data-iae="taxa" inputmode="decimal" value="${r.taxa || r.taxa === 0 ? String(r.taxa).replace('.', ',') : ''}" placeholder="${ix.ph}"></div>` : ''}
      <div class="campo"><div class="lbl">Liquidez</div><div class="seg mini" style="margin:0"><button class="${r.liquidez === 'diaria' ? 'on' : ''}" data-a="iae-liq" data-v="diaria">${ic('calendar-days')}Diária</button><button class="${r.liquidez !== 'diaria' ? 'on' : ''}" data-a="iae-liq" data-v="vencimento">${ic('calendar')}No vencimento</button></div></div>
      ${campoData('iae-venc', 'Vencimento', r.vencimento || '', 'data-iae="vencimento"', { tipo: 'longe', opcional: true })}`;
  return { titulo: ex ? `Revisar ${esc(ex.nome)}` : 'Revisar investimento novo', corpo,
    pe: `<button class="btn" data-a="iae-voltar">${ic('back')}Voltar</button><button class="btn pri" data-a="iae-ok">${ic('check')}Pronto</button>` };
}
document.addEventListener('paste', ev => {
  if (!iaOn()) return;
  // 1.144.0 (o dono: "nas conversas não tem como o CTRL V anexar a foto que está no clipboard?"): com a Conversa aberta,
  // as fotos e os PDFs colados vão junto da próxima mensagem (como o clipe); o texto colado continua indo para a caixa
  const fs = [...(ev.clipboardData?.files || [])].filter(x => /^image\//.test(x.type) || x.type === 'application/pdf');
  if (fs.length && CH && FOLHA && FOLHA.montar === montarChat) {
    ev.preventDefault();
    if (CH.rec !== 'on' && CH.rec !== 'starting' && CH.rec !== 'transcrevendo') { CH.fonte = CH.fonte || 'arquivo'; anexarChat(fs); }
    return;
  }
  const f = fs[0];
  if (!f) return;
  if (IAS && IAS.etapa === 'entrada') { ev.preventDefault(); iaPegarArquivo(f); return; }
  if (BLER && BLER.etapa === 'entrada' && FOLHA && FOLHA.montar === montarLerBeneficios) { ev.preventDefault(); blerPegarArquivo(f); return; }
  // com a Nova despesa ou o Novo investimento aberto, colar uma imagem já abre a leitura por IA com ela
  if (!IAS && FOLHA && $('#folhas .imp-campo')) {
    ev.preventDefault();
    if (MODOS_BEN.includes(modoTiles())) { benDe('', modoTiles(), f); return; }  // 1.142.0
    { const inv = FOLHA.montar === montarFormInv; abrirIA(inv ? 'invest' : 'caixa', 'colado', { soInvest: inv, sobre: true }); }
    iaPegarArquivo(f);
  }
});

// No computador, dá para arrastar a imagem ou o PDF para a janela (Nova despesa, Novo investimento ou Ler com IA)
// 1.142.0: de qual janela são os quadrinhos à vista (caixa, invest, ben, milhas, metas)
const modoTiles = () => { const c = FOLHA && $('#folhas .imp-campo'); return c ? c.dataset.modo || '' : ''; };
const blerSolta = () => BLER && BLER.etapa === 'entrada' && FOLHA && FOLHA.montar === montarLerBeneficios;
const podeSoltar = () => iaOn() && FOLHA && ((IAS && IAS.etapa === 'entrada') || blerSolta() || (!IAS && $('#folhas .imp-campo')));
document.addEventListener('dragover', ev => {
  if (podeSoltar() && [...(ev.dataTransfer?.types || [])].includes('Files')) { ev.preventDefault(); ev.dataTransfer.dropEffect = 'copy'; }
});
document.addEventListener('drop', ev => {
  if (!podeSoltar()) return;
  const f = [...(ev.dataTransfer?.files || [])].find(x => /^image\//.test(x.type) || x.type === 'application/pdf');
  if (!f) return;
  ev.preventDefault();
  if (blerSolta()) { blerPegarArquivo(f); return; }
  if (!IAS && MODOS_BEN.includes(modoTiles())) { benDe('', modoTiles(), f); return; }  // 1.142.0
  if (!IAS) { const inv = FOLHA.montar === montarFormInv; abrirIA(inv ? 'invest' : 'caixa', 'colado', { soInvest: inv, sobre: true }); }
  iaPegarArquivo(f);
});

/* ------------------------------------------------------------------ Mais: categorias, fixos, IA e bancos com pessoas */
/* ------------------------------------------------------------------ dicas de economia */
// Assinaturas conferidas na página oficial (feito no servidor, com a IA do Home Assistant)
// e categorias acima da média (dos seus próprios lançamentos).
let dicasTimer = null, dicasPedido = null, dicasAgenda = null;
// 1.192.0: as dicas, as oportunidades e as promoções que não chegaram: o que havia continua na tela, e o Conferir agora volta a ser tocado
// (ficava em Conferindo…, desligado, até recarregar o app)
function naoConferiu(nome, e, pediu, carregar) {
  if (S[nome]) { S[nome].conferindo = false; if (pediu !== undefined) toast(e.message); }
  if (!S[nome] || e.semRede) faltou(nome, e, () => carregar());
  if (!FOLHA && S.ui.tab === 'mais') render();
}
function carregarDicas(forcar) {
  if (dicasPedido && !forcar) return dicasPedido;
  dicasPedido = (forcar ? api.dicasConferir() : api.dicas()).then(r => {
    S.dicas = r;
    clearTimeout(dicasTimer);
    if (r.conferindo) dicasTimer = setTimeout(() => carregarDicas(), 6000);
    if (!FOLHA && (S.ui.tab === 'inicio' || S.ui.tab === 'mais')) render();
  }).catch(e => naoConferiu('dicas', e, forcar, carregarDicas)).finally(() => { dicasPedido = null; });
  return dicasPedido;
}
function agendarDicas() { clearTimeout(dicasAgenda); dicasAgenda = setTimeout(() => carregarDicas(), 1200); }

const SIMBOLO = { BRL: 'R$', USD: 'US$', EUR: '€', GBP: '£' };
const fmtPreco = (v, moeda) => `${SIMBOLO[moeda] || ''}\u00a0${Math.abs(v - Math.round(v)) < 0.005 ? NF0.format(Math.round(v)) : NF2.format(v)}`;
const juntarE = l => l.length > 1 ? l.slice(0, -1).join(', ') + ' e ' + l[l.length - 1] : (l[0] || '');
function mesesGratis(x) {
  const m = (12 * x.mensal - x.anual) / x.mensal, r = Math.round(m);
  return r >= 1 && Math.abs(m - r) < 0.12 ? r : 0;
}

// Economia real do plano anual: o desconto menos o que o dinheiro das mensalidades renderia nos seus investimentos.
// O dinheiro sai mês a mês, então vale o investimento seu com liquidez diária que rende mais (líquido de IR);
// sem nenhum com liquidez diária, a média dos seus investimentos; sem investimentos, 100% do CDI.
function rendaReserva() {
  return memo('reserva', () => {
    const meus = porEscopo('meu').filter(i => !['estimado', 'parado'].includes(i.indexador) && taxaAnual(i) > 0);
    const liquida = i => taxaAnual(i) * (1 - aliquota(tipoDe(i.tipo).ir, 200));
    const liq = meus.filter(i => i.liquidez === 'diaria');
    if (liq.length) {
      const i = liq.reduce((a, b) => liquida(b) > liquida(a) ? b : a);
      return { r: taxaAnual(i), ir: tipoDe(i.tipo).ir, onde: `em ${i.nome} (${rotuloTaxa(i)})`, curto: i.nome };
    }
    if (meus.length) {
      const V = meus.reduce((s, i) => s + valorHoje(i), 0);
      const r = V > 0 ? meus.reduce((s, i) => s + valorHoje(i) * taxaAnual(i), 0) / V : 0;
      return { r, ir: 'reg', onde: `na média dos seus investimentos (${pct(r * 100)}% a.a.)`, curto: 'seus investimentos' };
    }
    return { r: (+S.d.indices.cdi || 0) / 100, ir: 'reg', onde: `a 100% do CDI (${pct(+S.d.indices.cdi || 0)}% a.a.)`, curto: '100% do CDI' };
  });
}
function economiaReal(mensal, anual) {
  const rs = rendaReserva(), rm = Math.pow(1 + rs.r, 1 / 12) - 1;
  let pv = 0; // quanto precisa estar investido hoje para pagar as 12 mensalidades
  for (let k = 0; k < 12; k++) pv += mensal / (1 + (Math.pow(1 + rm, k) - 1) * (1 - aliquota(rs.ir, k * 30.44)));
  return { real: pv - anual, rende: 12 * mensal - pv, desconto: 12 * mensal - anual, rs };
}
const realDe = x => memo('real:' + x.id + ':' + x.valor + ':' + x.preco_anual, () => economiaReal(x.valor, x.preco_anual));

function dicaCategoria() {
  return memo('dicaCat', () => {
    const ym = addYm(ymHoje(), -1), ant = [1, 2, 3].map(k => addYm(ym, -k));
    const tot = m => {
      const o = {};
      for (const l of lancamentosCompetencia(m)) if (!l.ajuste && !ehRec(l) && !ehAporte(l) && !l.desconto && l.categoria) o[l.categoria] = (o[l.categoria] || 0) + (+l.valor || 0);
      return o;
    };
    const atual = tot(ym), antes = ant.map(tot);
    let melhor = null;
    for (const [cat, v] of Object.entries(atual)) {
      const vs = antes.map(o => o[cat] || 0);
      if (vs.filter(x => x > 0).length < 2) continue;
      const media = vs.reduce((a, b) => a + b, 0) / 3, dif = v - media;
      if (v >= media * 1.25 && dif >= 150 && (!melhor || dif > melhor.dif)) melhor = { cat, v, media, dif, ym, ant };
    }
    return melhor ? Object.assign(melhor, { id: `cat:${melhor.cat}:${ym}` }) : null;
  });
}

function dicasVisiveis() {
  const fora = new Set(S.d.ajustes.dicas_fora || []);
  // os planos anuais vêm do preço conferido pela IA: com Usar IA desligado, ficam só as dicas de categoria
  const subs = (iaOn() && S.dicas && S.dicas.dicas || []).filter(x => !fora.has(x.id) && realDe(x).real >= 10)
    .sort((a, b) => realDe(b).real - realDe(a).real);
  const cat = dicaCategoria();
  return { subs, cat: cat && !fora.has(cat.id) ? cat : null };
}

function linhaDicaAssinatura(x) {
  const mg = mesesGratis(x);
  const quando = x.conferido ? fData(pData(x.conferido)) : '';
  return `<div class="dica">
    <div class="dica-cab"><span class="dica-ic">${ic('percent')}</span>
      <div class="dica-t"><b>${esc(x.nome)} no plano anual</b>
        <span>${fmtPreco(x.anual, x.moeda)} por ano em vez de ${fmtPreco(x.mensal, x.moeda)} por mês, ${mg ? (mg === 1 ? '1 mês grátis' : mg + ' meses grátis') : pct(x.pct) + '% a menos'}.</span></div>
      <div class="dica-v">${x.estimado ? '<i>cerca de</i>' : ''}${brl(realDe(x).real, 0)}<small>por ano</small></div></div>
    <div class="dica-calc">${ic('wallet', 'ic-s')}<span>Desconto de ${brl(realDe(x).desconto, 0)} menos ${brl(realDe(x).rende, 0)} que o dinheiro das mensalidades renderia ${esc(realDe(x).rs.onde)}, já com IR.</span></div>
    <div class="dica-fonte">${ic('check', 'ic-s')}<span>Preço conferido em <a href="${esc(x.fonte)}" target="_blank" rel="noopener">${esc(x.dominio)}</a>${quando ? ' em ' + quando : ''}${x.origem === 'fixo' ? '' : ' · cobrança das suas faturas'}</span></div>
    <div class="dica-acoes"><button class="btn peq pri" data-a="dica-anual" data-v="${esc(x.id)}">${ic('calendar', 'ic-s')}Mudar para anual</button><button class="btn peq" data-a="dica-fora" data-v="${esc(x.id)}">${ic('x', 'ic-s')}Agora não</button></div>
  </div>`;
}

function linhaDicaCategoria(c) {
  const k = catDe(c.cat);
  const per = `${MESES_LONGOS[+c.ant[2].slice(5) - 1]} a ${MESES_LONGOS[+c.ant[0].slice(5) - 1]}`;
  return `<div class="dica">
    <div class="dica-cab"><span class="dica-ic alerta">${ic('trend')}</span>
      <div class="dica-t"><b>${esc(k?.nome || 'Categoria')} acima da média</b>
        <span>Em ${MESES_LONGOS[+c.ym.slice(5) - 1]} foram ${brl(c.v, 0)}, ${brl(c.dif, 0)} a mais que a média de ${per}.</span></div>
      <div class="dica-v alerta">+${brl(c.dif, 0)}<small>no mês</small></div></div>
    <div class="dica-fonte">${ic('fluxo', 'ic-s')}<span>Pelos seus lançamentos</span></div>
    <div class="dica-acoes"><button class="btn peq out" data-a="dica-cat" data-v="${esc(c.ym)}">${ic('list-checks', 'ic-s')}Ver categorias</button><button class="btn peq" data-a="dica-fora" data-v="${esc(c.id)}">${ic('x', 'ic-s')}Agora não</button></div>
  </div>`;
}

// 1.164.0 (o dono, com o print do Conferindo as páginas oficiais…: "Pq não mostra igual no pesquisas com ia, qual app está
// verificando e o que falta para acabar?"): enquanto confere, a da vez («Conferindo Netflix · 3 de 8») e a barra do que
// já foi, como as Pesquisas da IA do InventarIA; o servidor manda o progresso ({atual, feitos, total})
function progConf(p) {
  if (!p || !p.total) return '';
  const n = Math.min(p.total, (+p.feitos || 0) + 1), pct = Math.round(((+p.feitos || 0) / p.total) * 100);
  return `<div class="conf-prog" aria-live="polite"><p><span class="giro mini" aria-hidden="true"></span><span>Conferindo <b>${esc(p.atual || '')}</b> · ${n} de ${p.total}</span></p>
    <div class="prog" role="progressbar" aria-label="Progresso" aria-valuemin="0" aria-valuemax="100" aria-valuenow="${pct}"><i style="width:${pct}%"></i></div></div>`;
}
function cardDicas() {
  if (!temCaixa() || S.d.ajustes.dicas === false) return '';
  const { subs, cat } = dicasVisiveis();
  // os preços só são conferidos com a IA: desligada, o servidor só abre as páginas e não confere nada
  const conferindo = iaOn() && S.dicas && S.dicas.conferindo && (S.dicas.assinaturas || []).some(a => a.status === 'conferindo');
  if (!subs.length && !cat) {
    return conferindo ? `<div class="card dicas"><div class="rot">${rotIc('percent', 'bom')}<span class="rot-t">Dicas de economia</span></div>
      <div class="dica-conf"><span class="giro"></span>Conferindo os preços das suas assinaturas nas páginas oficiais…</div></div>` : '';
  }
  const total = subs.reduce((s, x) => s + realDe(x).real, 0);
  return `<div class="card dicas"><div class="rot">${rotIc('percent', 'bom')}<span class="rot-t">Dicas de economia</span>${total ? `<b>${subs.length > 1 ? 'até ' : ''}${brl(total, 0)} por ano</b>` : ''}</div>
    ${subs.slice(0, 3).map(linhaDicaAssinatura).join('')}${cat ? linhaDicaCategoria(cat) : ''}
    ${subs.length > 3 ? `<button class="link" data-a="tab" data-v="mais" data-ancora="dicas">${ic('chev', 'ic-s')}Ver as ${subs.length} dicas</button>` : ''}</div>`;
}

// 1.140.0 (o dono: "dicas de economia tira do caixa e manda para oportunidades"): em Mais › Invest, depois das Oportunidades
function cardDicasMais() {
  const st = S.dicas;
  const catalogo = (st && st.catalogo) || ['Home Assistant Cloud', 'Claude', 'Spotify', 'Microsoft 365', 'Deezer'];
  const fora = (S.d.ajustes.dicas_fora || []).length;
  const subs = (st && st.assinaturas) || [];
  let h = `<section class="card" id="dicas">${maisCab('percent', 'Dicas de economia')}
    ${maisLead(`Assinaturas dos fixos e faturas com plano anual mais barato, pelo preço da página oficial. Reconhece ${esc(juntarE(catalogo))}.`)}`;
  if (S.d.ajustes.dicas === false) return h + `<div class="status manual">Desligadas em Mais › Configurações › Opções.</div></section>`;
  // conferir o plano anual depende da IA; as dicas de categoria acima da média, não
  if (!iaOn()) return h + `<div class="status manual">Com a IA desligada, os planos anuais não são conferidos.</div></section>`;
  if (!st && FALTA.has('dicas')) return h + faltaCartao('dicas') + '</section>';
  if (!st) h += `<p class="sr-only">Carregando…</p><div class="skeleton" aria-busy="true" aria-hidden="true"><div class="skel-bar" style="width:52%"></div><div class="skel-bar" style="width:86%"></div></div>`;
  else if (!subs.length) h += `<div class="status manual">Nenhuma dessas assinaturas nos seus fixos ou faturas.</div>`;
  else {
    h += subs.map(a => {
      const er = a.status === 'ok' ? economiaReal(a.valor, a.preco_anual) : null;
      const txt = !er ? a.texto : er.real >= 10
        ? `No plano anual você economiza ${a.estimado ? 'cerca de ' : ''}${brl(er.real, 0)} por ano, já descontando o que o dinheiro renderia ${er.rs.onde}.`
        : `O anual tem ${brl(er.desconto, 0)} de desconto, mas o dinheiro rendendo ${er.rs.onde} daria quase o mesmo. Não vale trocar.`;
      const quando = a.conferido && !['conferindo', 'ja_anual'].includes(a.status) ? ` Conferido em ${fData(pData(a.conferido))}.` : '';
      const mesmoNome = semAcento(a.descricao) === semAcento(a.nome);
      return `<div class="ass-row"><span class="ini" style="--c:${corCat(a)}">${esc((a.nome || '?').slice(0, 1))}</span>
        <div class="op-t"><b>${esc(a.descricao)}</b><span>${brl(a.valor)} ${a.freq_anual ? 'por ano' : 'por mês'}${mesmoNome ? '' : ' · ' + esc(a.nome)}${a.origem === 'lancamentos' ? ' · nas faturas' : ''}</span><span class="ass-st ${a.status === 'ok' ? 'ok' : ''}">${esc(txt)}${quando}</span></div></div>`;
    }).join('');
  }
  // quando o app procurou assinaturas e conferiu os preços pela última vez (sozinho, uma vez por dia, ou no Conferir agora)
  if (st && st.conferindo && st.progresso) h += progConf(st.progresso);
  else if (st) h += `<p class="dica-quando">${ic('clock', 'ic ic-s')}<span>${st.conferindo ? 'Conferindo agora…' : st.atualizado ? `Última verificação: ${quandoLongo(st.atualizado)}.` : 'Ainda não verificado. Toque em Conferir agora.'}</span></p>`;
  h += `<div class="dica-btns"><button class="btn out" data-a="dicas-conferir"${st && st.conferindo ? ' disabled' : ''}>${ic('refresh')}${st && st.conferindo ? 'Conferindo…' : 'Conferir agora'}</button>
    ${fora ? `<button class="btn" data-a="dicas-voltar">${ic('eye')}Mostrar dispensadas (${fora})</button>` : ''}</div>`;
  if (st && st.dolar && st.dolar.valor) h += `<p class="nota solta">Planos em dólar: dólar do Banco Central (${brl(st.dolar.valor)} em ${esc(st.dolar.data || '')}) mais IOF e câmbio do cartão.</p>`;
  return h + `</section>`;
}

// "hoje às 15:45", "ontem às 09:10", "28/10 às 14:20"
function quandoLongo(isoTxt) {
  const d = new Date(isoTxt);
  if (!Number.isFinite(d.getTime())) return '';
  const hm = d.toLocaleTimeString('pt-BR', { hour: '2-digit', minute: '2-digit' });
  const k = iso(d), hj = iso(hoje()), on = iso(new Date(hoje().getTime() - 864e5));
  return k === hj ? `hoje às ${hm}` : k === on ? `ontem às ${hm}` : `${fDataC(d)}${d.getFullYear() !== hoje().getFullYear() ? '/' + d.getFullYear() : ''} às ${hm}`;
}

/* --------- mudar para o plano anual */
let DA = null;
function abrirDicaAnual(id) {
  const x = ((S.dicas && S.dicas.dicas) || []).find(d => d.id === id);
  if (!x) { toast('Essa dica não está mais disponível.'); return; }
  const hj = iso(hoje());
  let data = dataNoMes(ymHoje(), x.dia);
  if (data <= hj) data = dataNoMes(addYm(ymHoje(), 1), x.dia);
  DA = { x, valor: x.preco_anual, data, erro: '', vistos: new Set(S.d.recorrencias.map(r => r.id)) };
  abrirFolha(montarDicaAnual);
}
function ecoDA() {
  const e = economiaReal(DA.x.valor, +DA.valor || 0);
  if (e.desconto <= 0.005) return 'Com esse valor, o anual não sai mais barato.';
  if (e.real <= 0.005) return `O desconto é de ${brl(e.desconto)}, mas deixar o dinheiro rendendo ${esc(e.rs.onde)} e pagar por mês sai melhor.`;
  return `Você economiza <b>${brl(e.real)}</b> por ano: ${brl(e.desconto)} de desconto menos ${brl(e.rende)} que o dinheiro renderia ${esc(e.rs.onde)}, já com IR.`;
}
function montarDicaAnual() {
  const { x } = DA, mes = MESES_LONGOS[+DA.data.slice(5, 7) - 1];
  const corpo = `<p class="da-intro">Troque para o plano anual em <a href="${esc(x.fonte)}" target="_blank" rel="noopener">${esc(x.dominio)}</a> e confirme aqui: ${x.origem === 'fixo' ? 'o fixo mensal para e entra um anual.' : 'entra um fixo anual.'}</p>
    <div class="cmp-anual"><div><span>Hoje</span><b>${brl(x.valor)}</b><small>por mês · ${brl(12 * x.valor, 0)} por ano</small></div>
      <div><span>No anual</span><b>${fmtPreco(x.anual, x.moeda)}</b><small>por ano, na página oficial</small></div></div>
    <div class="campo"><label for="da-valor">Valor da cobrança anual</label><div class="pref grande${DA.erro ? ' erro' : ''}"><span>R$</span><input id="da-valor" data-da="valor" aria-required="true" inputmode="numeric" value="${DA.valor ? NF2.format(DA.valor) : ''}"></div>
      <div class="ajuda">${x.estimado ? `Estimado no câmbio de hoje: ${fmtPreco(x.anual, x.moeda)}.` : `Preço da página oficial.`}</div>${DA.erro ? `<div class="msg-erro">${DA.erro}</div>` : ''}</div>
    ${campoData('da-data', 'Primeira cobrança anual', DA.data, 'data-da="data"', { ajuda: `Todo ano em ${mes}${x.cartao ? ', na fatura do cartão' : ''}.` })}
    <div class="eco-linha" id="da-eco">${ecoDA()}</div>`;
  return { titulo: `${esc(x.nome)} no plano anual`, corpo, pe: `<button class="btn pri" data-a="da-ok">${ic('calendar')}Mudar para anual</button>` };
}
function confirmarDicaAnual() {
  const { x, vistos } = DA;
  if (!(DA.valor > 0)) { DA.erro = 'Coloque o valor.'; pintarFolha(); return; }
  if (!pData(DA.data)) { DA.erro = 'Data inválida.'; pintarFolha(); return; }
  const ym = ymDe(DA.data);
  persistir(d => {
    const r = x.rid ? d.recorrencias.find(y => y.id === x.rid) : null, nome = semAcento((r || x).descricao || x.nome);
    // 1.192.0: a mesma dica confirmada nos dois aparelhos deixava dois anuais
    if (d.recorrencias.some(y => !vistos.has(y.id) && y.freq === 'anual' && semAcento(y.descricao) === nome)) recusar('Essa assinatura já mudou para anual em outro aparelho.', true);
    if (x.rid && !r) recusar('Essa dica não está mais disponível.', true);
    if (r) {
      if (ym <= r.inicio) d.recorrencias = d.recorrencias.filter(y => y.id !== r.id); else r.fim = addYm(ym, -1);
      d.lancamentos = d.lancamentos.filter(l => !(l.recorrencia === r.id && l.competencia >= ym && !l.pago));
    }
    const base = r || x;
    d.recorrencias.push({ id: 'r-' + uid(), tipo: 'despesa', descricao: base.descricao || x.nome, valor: round2(DA.valor), categoria: base.categoria || '',
      conta: base.conta || '', cartao: !!base.cartao, obs: '', dia: +DA.data.slice(8, 10), inicio: ym, fim: null, freq: 'anual' });
  }, 'Pronto: agora é anual').then(ok => { if (ok) { fecharFolha(); carregarDicas(); } });
}

/* --------- formulário: créditos e descontos do recebimento */
const DESC_RAPIDOS = [
  ['INSS', 'pct', 'c-impostos'], ['Imposto de renda', 'pct', 'c-impostos'], ['Taxa administrativa', 'pct', 'c-impostos'], ['Outro imposto', 'pct', 'c-impostos'],
];
// despesas ligadas a este recebimento (no formulário): as já cadastradas e as que a IA achou no recibo
function ligadosDoForm(f) {
  const out = [];
  if (f.recorrencia) {
    const ym = f.competencia || ymDe(f.data);
    for (const r of S.d.recorrencias) {
      if (r.tipo === 'receita' || r.vinculo !== f.recorrencia || !ativaEm(r, ym)) continue;
      const m = recMat().get(r.id + '|' + ym);
      if (m && m.pulado) continue;
      out.push({ descricao: r.descricao, valor: +(m ? m.valor : r.valor) || 0, existe: true });
    }
  }
  (f.ligadosNovos || []).forEach((n, i) => { if (!out.some(o => semAcento(o.descricao) === semAcento(n.descricao))) out.push(Object.assign({ i }, n)); else if (n.sel) { const o = out.find(o2 => semAcento(o2.descricao) === semAcento(n.descricao)); o.valor = n.valor; o.atualiza = true; } });
  return out;
}
const NFP4 = new Intl.NumberFormat('pt-BR', { maximumFractionDigits: 4 });
const lfComo = f => ({ id: 'lf', tipo: 'receita', valor: f.valor, descontos: f.descontos });
function resumoDescHTML(f) {
  const l = lfComo(f), lig = ligadosDoForm(f).filter(o => o.existe || o.sel).reduce((s2, o) => s2 + o.valor, 0);
  const desc = round2(totalDescontos(l) + lig), liq = round2((+f.valor || 0) - desc);
  let h = `<div><span>Bruto</span><b>${brl(+f.valor || 0)}</b></div><div><span>Descontos</span><b class="sai">− ${brl(desc)}</b></div>
    <div class="liq"><span>Líquido</span><b>${brl(liq)}</b><small>cai na conta</small></div>`;
  if (f.recibo && f.recibo.liquido) {
    const ok = Math.abs(liq - f.recibo.liquido) < 0.05;
    h += `<p class="desc-conf ${ok ? 'ok' : 'erro'}">${ic(ok ? 'check' : 'alert', 'ic-s')}${ok ? `Confere com o líquido do recibo: ${brl(f.recibo.liquido)}.` : `O recibo diz líquido de ${brl(f.recibo.liquido)}; aqui deu ${brl(liq)}. Confira os valores.`}</p>`;
  }
  return h;
}
// 1.148.0 (o dono, com o print do Novo recebimento: "A parte de desconto da fonte deve ficar abaixo da descrição e no mesmo
// padrao de retrair"): um campo que fecha pelo título, logo depois da Descrição; vazio, começa fechado (data-fechado), com
// «· Nenhum» ao lado; com descontos, fechado diz quais e quanto (o #lf-desc-val, que o atualizarDescontosVivo acompanha)
function descValTxt(f) {
  const lig = ligadosDoForm(f).filter(o => o.existe || o.sel);
  const nomes = [...f.descontos.map(x => (x.descricao || '').trim() || 'Desconto'), ...lig.map(o => o.descricao)];
  if (!nomes.length) return 'Nenhum';
  const desc = round2(totalDescontos(lfComo(f)) + lig.reduce((s2, o) => s2 + o.valor, 0));
  return `${nomes.join(', ')} · − ${brl(desc)}`;
}
function secaoDescontos(f) {
  if (f.tipo !== 'receita' || f.repete === 'parcelado' || f.ajuste) return '';
  // 1.157.0 (o dono: "descontos na fonte deve valer somente para categoria Salário"): os de antes, em outra, continuam à vista
  if (f.categoria !== SALARIO && !f.descontos.length) return '';
  const lig = ligadosDoForm(f), vazio = !f.descontos.length && !lig.length;
  const l = lfComo(f);
  let h = `<div class="campo dobra-c desc-sec" data-dobra="lf-descontos"${vazio ? ' data-fechado' : ''}>
    <div class="lbl">${ic('percent', 'ic-s campo-ic')}Descontos na fonte<span class="fl-val" id="lf-desc-val">· ${esc(descValTxt(f))}</span></div>
    <div class="desc-box"><div class="desc-cab"><div class="sub-lbl">${ic('receipt', 'ic-s')}Impostos</div>
    <button class="btn peq out" data-a="lf-ler-recibo"${f.lendoRecibo ? ' disabled' : ''}>${f.lendoRecibo ? '<span class="giro mini"></span>Lendo…' : ic('ia', 'ic-s') + 'Ler recibo com IA'}</button></div>`;
  h += f.descontos.map((x, i) => `<div class="desc-ed2">
    <input class="inp" data-lfd="descricao" data-i="${i}" value="${esc(x.descricao)}" placeholder="Ex.: INSS" aria-label="Nome do imposto" autocomplete="off">
    ${x.modo === 'fixo' // um desconto em reais (de dados antigos): fica em reais
      ? `<div class="pref"><span>R$</span><input data-lfd="valor" data-i="${i}" inputmode="numeric" value="${x.valor ? NF2.format(x.valor) : ''}" placeholder="0,00" aria-label="Valor do desconto"></div>`
      : `<div class="pref"><input data-lfd="valor" data-i="${i}" inputmode="decimal" value="${x.valor ? NFP4.format(x.valor) : ''}" placeholder="0" aria-label="Porcentagem do bruto"><span>%</span></div>`}
    <button class="icbtn" data-a="lf-desc-rm" data-v="${i}" tabindex="-1" aria-label="Tirar imposto">${ic('x')}</button>
    <b class="desc-v" id="lfd-v-${i}">− ${brl(valorDesc(l, x))}</b></div>`).join('');
  h += `<div class="chips desc-rapidos">${DESC_RAPIDOS.map(([n], k) => [n, k]).filter(([n]) => n === 'Outro imposto' || !f.descontos.some(x => semAcento(x.descricao) === semAcento(n))).map(([n, k]) =>
    `<button class="chip add" data-a="lf-desc-add" data-v="${k}">${ic('plus', 'ic-s')}${n}</button>`).join('')}</div>`;
  h += `<div class="ajuda">Porcentagem do bruto, lançada em Impostos e taxas.</div>`;
  h += `<div class="sub-lbl">${ic('repeat', 'ic-s')}Outros descontos ligados</div>`;
  if (lig.length) {
    h += lig.map(o => `<div class="lig-l">${o.existe ? ic('repeat', 'ic-s') : `<label class="lig-mk"><input type="checkbox" data-lfn="${o.i}"${o.sel ? ' checked' : ''} aria-label="Criar ${esc(o.descricao)}"><span class="mk" aria-hidden="true">${ic('check')}</span></label>`}
      <span>${esc(o.descricao)}${o.existe ? (o.atualiza ? ' · valor do recibo neste mês' : '') : f.recorrencia || repeteFixo(f) ? ' · nova despesa fixa ligada' : ' · despesa no mesmo dia'}</span><b>− ${brl(o.valor)}</b></div>`).join('');
  }
  h += `<div class="ajuda">${f.recorrencia || repeteFixo(f)
    ? 'Outros descontos (plano de saúde…): na despesa, em "Descontado de", escolha este recebimento.'
    : 'Para ligar outros descontos, o recebimento precisa ser fixo (Repetir: Todo mês).'}</div>`;
  if (!vazio) h += `<div class="desc-res" id="lf-desc-res">${resumoDescHTML(f)}</div>`;
  return h + '</div></div>';
}

function atualizarDescontosVivo() {
  const f = LF, l = lfComo(f);
  if (f.partes.length) { f.valor = somaPartes(f.partes); const b = $('#lf-bruto'); if (b) b.textContent = NF2.format(f.valor); }
  f.descontos.forEach((x, i) => { const e = $('#lfd-v-' + i); if (e) e.textContent = '− ' + brl(valorDesc(l, x)); });
  const r = $('#lf-desc-res'); if (r) r.innerHTML = resumoDescHTML(f);
  const v = $('#lf-desc-val'); if (v) v.textContent = '· ' + descValTxt(f);
}
function addDesconto(k) {
  const [n, modo, cat] = DESC_RAPIDOS[k] || DESC_RAPIDOS[DESC_RAPIDOS.length - 1];
  LF.descontos.push({ id: 'd-' + uid(), descricao: n === 'Outro imposto' ? '' : n, modo, valor: 0, base: '', categoria: cat });
  LF.descAberto = true;
  pintarFolha();
}
function trocarModoDesc(i, modo) {
  const x = LF.descontos[i];
  if (!x || x.modo === modo) return;
  const l = lfComo(LF), v = valorDesc(l, x);
  if (modo === 'pct') { const b = +LF.valor || 0; x.valor = b > 0 ? Math.round(v / b * 1e6) / 1e4 : 0; x.base = ''; }
  else x.valor = v;
  x.modo = modo;
  pintarFolha();
}
// imposto em % do bruto: um percentual redondo (1 casa) quando reproduz o valor; senão o percentual exato (até 4 casas)
function pctDoBruto(v, bruto) {
  if (!(bruto > 0) || !(v > 0)) return 0;
  const p1 = Math.round(v / bruto * 1000) / 10;
  if (p1 > 0 && Math.abs(round2(bruto * p1 / 100) - v) <= 0.011) return p1;
  return Math.round(v / bruto * 1e6) / 1e4;
}
function aplicarRecibo(h) {
  const bruto = round2(h.total_creditos || h.creditos.reduce((s, c) => s + (+c.valor || 0), 0));
  const descontos = h.debitos.filter(dv => dv.tipo === 'imposto')
    .map(dv => ({ id: 'd-' + uid(), descricao: dv.descricao, modo: 'pct', valor: pctDoBruto(dv.valor, bruto), base: '', categoria: 'c-impostos' }));
  const ligadosNovos = h.debitos.filter(dv => dv.tipo !== 'imposto')
    .map(dv => ({ descricao: dv.descricao, valor: round2(dv.valor), categoria: dv.tipo === 'saude' ? 'c-saude' : 'c-outros-gastos', sel: true }));
  Object.assign(LF, { partes: [], valor: bruto, descontos, ligadosNovos, descAberto: true, recibo: { liquido: h.liquido || 0 } });
  if (!LF.id && h.data) LF.data = h.data;
  if (!LF.descricao) LF.descricao = 'Salário';
  if (!LF.categoria) LF.categoria = 'c-salario';
}
async function lerRecibo() {
  const file = await escolherArquivo('application/pdf,image/*');
  if (!file) return;
  const pdf = file.type === 'application/pdf' || /\.pdf$/i.test(file.name);
  if (!pdf && !/^image\//.test(file.type)) { toast('Envie o recibo em PDF ou imagem.'); return; }
  LF.lendoRecibo = true; pintarFolha();
  try {
    const b64 = pdf ? await lerArquivo(file) : await imagemJPG(file);
    const r = await api.iaLer({ modo: 'holerite', anexo: { b64 } });
    const h = r.holerite || {};
    if (!(h.total_creditos > 0) && !(h.creditos || []).length) { toast('A IA não achou o valor bruto nesse arquivo.'); return; }
    aplicarRecibo(h);
    toast('Recibo lido. Confira antes de salvar.');
  } catch (e) { toast(naoDeu('Não consegui ler o recibo.', e)); }
  finally { if (LF) { LF.lendoRecibo = false; pintarFolha(); } }
}
function criarLigados(d, f, rid, rec) {
  const ym = rec.competencia || ymDe(rec.data);
  for (const n of (f.ligadosNovos || []).filter(x => x.sel && x.valor > 0)) {
    const r = d.recorrencias.find(x => x.tipo !== 'receita' && x.vinculo === rid && !x.fim && semAcento(x.descricao) === semAcento(n.descricao));
    if (r) {
      if (Math.abs((+r.valor || 0) - n.valor) < 0.005) continue;
      const m = d.lancamentos.find(l => l.recorrencia === r.id && l.competencia === ym);
      // o recibo traz o plano: se ele tinha sido apagado só deste mês, volta (senão o caixa não bate com o líquido)
      if (m) { m.valor = n.valor; if (m.pulado) { delete m.pulado; m.pago = !!rec.pago; } }
      else d.lancamentos.push(materializar(Object.assign({}, r, { valor: n.valor, data: rec.data, recorrencia: r.id, competencia: ym, pago: !!rec.pago, conta: rec.conta || r.conta, cartao: false })));
    } else {
      // 1.192.0: repete como o recebimento de que é descontada (o de todo ano, o de 3 em 3 meses)
      d.recorrencias.push(Object.assign({ id: 'r-' + uid(), tipo: 'despesa', descricao: n.descricao, valor: n.valor, categoria: n.categoria, conta: rec.conta || '', cartao: false,
        obs: '', dia: +String(rec.data).slice(8, 10) || 1, inicio: ym, fim: null, vinculo: rid }, repeticao(mesesFixo(d.recorrencias.find(x => x.id === rid) || {}))));
    }
  }
}
function limparDescontos(f) {
  const partes = [], ids = new Set();
  const descontos = f.descontos.filter(x => +x.valor > 0).map(x => ({ id: x.id, descricao: (x.descricao || '').trim() || 'Desconto', modo: x.modo === 'pct' ? 'pct' : 'fixo',
    valor: x.modo === 'pct' ? Math.round(+x.valor * 1e4) / 1e4 : round2(x.valor), base: x.modo === 'pct' && ids.has(x.base) ? x.base : '', categoria: x.categoria || '' }));
  return { partes, descontos };
}
function linhaDesc(d) {
  const cat = catDe(d.categoria);
  return `<div class="lanc sub" data-a="lanc" data-id="${esc(d.id)}" role="button" tabindex="0">
    <span class="ini" style="--c:${corCat(d)}">${esc((d.descricao || '?').slice(0, 1).toUpperCase())}</span>
    <span class="lanc-m"><span class="lanc-t"><b>${esc(d.descricao)}</b><span>${esc(junta([cat?.nome || 'Sem categoria', regraDesc(d), d.pago ? NA_FONTE : 'na fonte']))}</span></span>
    <span class="lanc-d"><b class="sai">− ${brl(d.valor)}</b></span></span></div>`;
}
function linhaLigada(x) {
  const cat = catDe(x.categoria);
  return `<div class="lanc sub" data-a="lanc" data-id="${esc(x.id)}" role="button" tabindex="0">
    <span class="ini" style="--c:${corCat(x)}">${esc((x.descricao || '?').slice(0, 1).toUpperCase())}</span>
    <span class="lanc-m"><span class="lanc-t"><b>${esc(x.descricao)}</b><span>${esc(junta([cat?.nome || 'Sem categoria', x.recorrencia ? 'fixo' : '', x.pago ? 'já pago, descontado' : 'baixa junto']))}</span></span>
    <span class="lanc-d"><b class="sai">− ${brl(+x.valor || 0)}</b></span></span></div>`;
}
function blocoDescontos(l, ligados = []) {
  const ds = descontosDe(l);
  const n = ds.length + ligados.length;
  if (!n) return '';
  const aberto = S.ui.descAberto === l.id;
  const soma = ds.reduce((s2, d) => s2 + d.valor, 0) + ligados.reduce((s2, x) => s2 + (+x.valor || 0), 0);
  return `<button class="desc-tog${aberto ? ' on' : ''}" data-a="desc-abrir" data-v="${esc(l.id)}" aria-expanded="${aberto}">${ic('chev', 'ic-s')}<span>${n === 1 ? '1 desconto' : n + ' descontos'} · líquido ${brl(liquidoDe(l) - ligados.reduce((s2, x) => s2 + (+x.valor || 0), 0))}</span><b>− ${brl(soma)}</b></button>`
    + (aberto ? `<div class="desc-itens">${ds.map(linhaDesc).join('')}${ligados.map(linhaLigada).join('')}</div>` : '');
}

function cardCategorias() {
  const grupo = tipo => S.d.categorias.filter(c => c.tipo === tipo).map(c =>
    `<button class="chip" data-a="categoria" data-id="${esc(c.id)}" style="--c:${corOk(c.cor) || '#B5B9C2'}"><span class="bol"></span>${esc(c.nome)}</button>`).join('');
  // 1.157.0 (o dono: "CATEGORIAS DEVE estar em aba exclusiva, o nova categoria pode sumir pq o botão adicionar lá em cima já
  // deve fazer isto"): a tela Categorias, os gastos e os recebimentos em cartões separados (como os Fixos); a Nova categoria
  // só sem nenhuma (o PADROES.md, «Nova coisa no fim da lista»)
  const card = (id, tipo, ic_, titulo, lead) => {
    const n = S.d.categorias.filter(c => c.tipo === tipo).length;
    return `<section class="card" id="${id}">${maisCab(ic_, titulo, n ? String(n) : '')}${lead ? maisLead(lead) : ''}
      ${n ? `<div class="chips" style="margin:0">${grupo(tipo)}</div>` : `<button class="btn nova larga" data-a="categoria-nova" data-v="${tipo}">${ic('plus')}Nova categoria</button>`}</section>`;
  };
  return card('categorias', 'despesa', 'trendDown', 'Gastos', 'Toque numa categoria para mudar o nome ou a cor.') + card('categorias-rec', 'receita', 'trend', 'Recebimentos', '');
}
// só os que ainda vão acontecer (um fixo parado some da lista; o que ele já lançou continua no caixa)
const fixosAtivos = () => S.d.recorrencias.filter(r => aindaVale(r, ymHoje()));
function cardFixos() {
  const ativos = fixosAtivos();
  // os que acabaram (o último mês já passou): no fim, recolhidos
  const encerrados = S.d.recorrencias.filter(r => !ativos.includes(r) && r.fim).sort((a, b) => String(b.fim).localeCompare(String(a.fim)));
  if (!ativos.length && !encerrados.length) return '';
  // 1.192.0: no de tantos em tantos meses, a próxima vez (o mês dela não se lê no «a cada 3 meses»)
  const quando = r => (mesesFixo(r) === 12 ? `Todo ano, ${r.dia} de ${MESES_LONGOS[+String(r.inicio).slice(5) - 1]}` : mesesFixo(r) === 1 ? `Todo dia\u00a0${r.dia}`
    : `${maiuscula(cadaTxt(mesesFixo(r)))}, ${proximaVez(r) ? 'próxima em ' + diaExtenso(proximaVez(r)) : `dia\u00a0${r.dia}`}`) + fdsTxt(r) + (r.fim ? ` · até ${nomeMes(r.fim, true)}` : '');
  // 1.142.0 (o dono: "integrei com a conta de luz, mas mostra zero aqui, no caixa mostra a conta de luz"): o fixo da Conta de
  // luz vale o que o lançamento do mês diz (a projeção pelo consumo, a mesma do Caixa), não o valor padrão
  const luzMes = r => luzDoMes(r.id), horaMes = r => horasDoFixo(r.id);
  const valorFixo = r => { const m = mesesFixo(r) === 1 && (luzMes(r) || horaMes(r)); return m ? +m.valor || 0 : +r.valor || 0; };
  const linha = r => `<button class="banco-row" data-a="fixo" data-id="${esc(r.id)}"><span class="ini" style="--c:${corCat(r)}">${esc((r.descricao || '?').slice(0, 1).toUpperCase())}</span>
    <div class="op-t"><b>${esc(r.descricao)}</b><span>${esc(junta([quando(r), r.conta && nomeConta(contaDe(r.conta)), r.conta && r.cartao && 'cartão', nBeneficios('fixo:' + r.id) && plural(nBeneficios('fixo:' + r.id), 'benefício', 'benefícios')]))}</span></div>
    <span class="op-n ${r.tipo === 'receita' ? 'ent' : 'sai'}">${brl(valorFixo(r), 0)}<small>${mesesFixo(r) > 1 ? (mesesFixo(r) === 12 ? 'por ano' : 'por vez') : luzMes(r) ? (luzMes(r).pago ? 'este mês' : 'projeção') : horaMes(r) ? (horaMes(r).pago ? 'este mês' : 'pelas horas') : temDescontos(r) || (ehRec(r) && ligadosDoFixo(r).length) ? 'líquido ' + brl(liquidoFixo(r), 0) : 'padrão'}</small></span>${ic('chev', 'chev')}</button>`;
  const mensais = ativos.filter(r => mesesFixo(r) === 1), anuais = ativos.filter(r => mesesFixo(r) === 12), outros = ativos.filter(r => ![1, 12].includes(mesesFixo(r)));
  const rec = mensais.filter(r => r.tipo === 'receita'), des = mensais.filter(r => r.tipo !== 'receita');
  const soma = l => l.reduce((s, r) => s + valorFixo(r), 0);
  // 1.157.0 (o dono, com o print dos Fixos: "separar recebimentos e gastos em cards diferentes"): um cartão para cada; os de
  // uma vez por ano no cartão deles, e os encerrados no fim do último, recolhidos
  const cartoes = [];
  if (rec.length) cartoes.push(['fixos-rec', 'trend', 'Recebimentos', brl(soma(rec), 0) + ' por mês', rec]);
  if (des.length) cartoes.push(['fixos', 'trendDown', 'Gastos', brl(soma(des), 0) + ' por mês', des]);
  if (outros.length) cartoes.push(['fixos-outros', 'repeat', 'De tempos em tempos', '', outros]);  // 1.192.0: a cada 3 meses, a cada 2 anos
  if (anuais.length) cartoes.push(['fixos-ano', 'calendar', 'Uma vez por ano', '', anuais]);
  if (!cartoes.length) cartoes.push(['fixos', 'repeat', 'Fixos', '', []]);
  return cartoes.map(([id, i, t, meta, l], k) => `<section class="card" id="${id}">${maisCab(i, t, meta)}
    ${l.map(linha).join('')}
    ${k === cartoes.length - 1 ? recolhido('fixos-encerrados', 'Encerrados', encerrados.length, encerrados.map(linha).join('')) : ''}</section>`).join('');
}
function cardIA() {
  const on = iaOn();
  const chaveIA = linhaChave('ia', on, 'Usar IA', 'A IA lê as faturas e os recibos, ouve você, conversa e atualiza os saldos e os preços das dicas.');
  const cab = `<section class="card" id="ia">${maisCab('ia', 'IA')}
    ${maisLead('Usa a IA do Home Assistant ou o Claude e o Gemini pelo CorrerIA.')}
    ${chaveIA}`;
  if (!on) return cab + `</section>`;
  const s = S.ia;
  let st;
  if (DEMO) st = ['', 'Na prévia, a leitura por IA é simulada.'];
  else if (!s) st = FALTA.has('ia') ? ['erro', esc(FALTA.get('ia').texto)] : ['manual', 'Verificando a IA do Home Assistant…'];
  else if (s.pronta) st = ['', `Pronta. Usando ${s.selecionada ? esc((s.entidades.find(e => e.id === s.selecionada) || {}).nome || s.selecionada) : 'a IA padrão do Home Assistant'}.`];
  else st = ['erro', esc(s.motivo || 'A IA não está pronta.')];
  const ents = (s && s.entidades) || [];
  // 1.76.0: a IA de cada uso, como nos outros apps (a de fotos e a de pesquisar vazias são a de conversar)
  // 1.169.0: com o CorrerIA ligado, o Claude e o Gemini de lá também; a escolhida que saiu fica na caixa e a IA fica sem
  // uso até escolher outra
  // 1.170.1: na caixa, só o nome da que saiu (o «(não encontrada)» cortava o nome a 390 px); o porquê fica no alto do cartão
  // 1.173.0 (o dono: «no inventaria não deveria aparecer no para pesquisar na internet o Claude pelo Correria?»; «Sim, Claude
  // ou Gemini»): na de pesquisar, o Claude e o Gemini de lá só com o CorrerIA que pesquisa (o pesquisar das entidades, do
  // central.json); com o CorrerIA antigo, que não busca na web, ficam fora dela
  const aj = S.d.ajustes, opIA = (k, primeira, soImagem, pesquisa) => {
    const lista = pesquisa ? ents.filter(e => !e.central || e.pesquisar) : ents, sel = aj[k] || '';
    return `<option value="">${primeira}</option>${lista.map(e => `<option value="${esc(e.id)}"${e.id === sel ? ' selected' : ''}${soImagem && !e.imagens ? ' disabled' : ''}>${esc(e.nome)}${soImagem && !e.imagens ? ' (só texto)' : ''}</option>`).join('')}`
      + (sel && !lista.some(e => e.id === sel) ? `<option value="${esc(sel)}" selected>${esc(nomeIA(sel))}</option>` : '');
  };
  // 1.171.0 (os textos da família, «sim, pode seguir»): sem nenhuma IA no Home Assistant, o Como configurar dos outros apps
  const como = !DEMO && s && s.sem_ia ? `<div class="passos-box"><b>Como configurar</b><ol class="passos">
      <li>No Home Assistant, abra Configurações › Dispositivos e serviços › Adicionar integração.</li>
      <li>Escolha a IA: Anthropic para o Claude, OpenAI, Google Gemini ou Ollama, que roda em casa e é de graça. Cole a chave quando o Home Assistant pedir.</li>
      <li>Na integração, adicione uma tarefa de IA. Para ler fotos, escolha um modelo que entenda imagens.</li>
      <li>Volte aqui, toque em Verificar de novo e escolha essa IA na lista.</li></ol></div>` : '';
  // 1.71.3: tudo o que depende de Usar IA fica no quadro recuado, logo abaixo dela
  return cab + subOpcoes(`<div class="status ${st[0]}">${st[1]}</div>${como}
    <div class="campo"><label class="lbl" for="ia-ent">${ic('chat', 'ic-s')}Para conversar</label><select id="ia-ent" class="inp" data-ajuste-sel="ia_entidade" aria-label="IA para conversar">${opIA('ia_entidade', 'Padrão do Home Assistant')}</select></div>
    <div class="campo"><label class="lbl" for="ia-fotos">${ic('camera', 'ic-s')}Para ler fotos e PDFs</label><select id="ia-fotos" class="inp" data-ajuste-sel="ia_fotos" aria-label="IA para ler fotos e PDFs">${opIA('ia_fotos', 'Igual à de conversar', true)}</select></div>
    <div class="campo"><label class="lbl" for="ia-pesquisa">${ic('search', 'ic-s')}Para pesquisar na internet</label><select id="ia-pesquisa" class="inp" data-ajuste-sel="ia_pesquisa" aria-label="IA para pesquisar na internet">${opIA('ia_pesquisa', 'Igual à de conversar', false, true)}</select></div>
    <p class="nota solta">${ents.some(e => e.central && e.pesquisar) ? 'Para pesquisar, as IAs do Home Assistant precisam da busca na web ligada lá.' : 'Para pesquisar, a IA precisa da busca na web ligada no Home Assistant.'}</p>`)
    // 1.112.0 (o dono: "Botões devem ter a mesma largura"): o Verificar de novo fora do quadro recuado, como os outros botões
    + `<button class="btn out pe" data-a="ia-verificar">${ic('refresh')}Verificar de novo</button></section>`;
}

/* --------- Falar (1.82.0): um cartão só dele, depois do IA, com os mesmos textos dos outros apps da família (antes, duas
   linhas dentro do IA): quem transcreve, a Fala para texto para escolher e o Verificar de novo */
// 1.84.0: a Memória da IA (Integrações, depois do IA): uma lista só, da casa, compartilhada por todos os apps (fica na
// pasta share); escrever uma frase, ver a lista, apagar
function carregarMemoria() {
  api.memoria().then(r => { S.mem = r; }, e => faltou('mem', e, carregarMemoria)).then(() => { if (!FOLHA) render(); });
}
function cardMemoria() {
  if (!S.mem && !S.memPedida) { S.memPedida = true; carregarMemoria(); }
  const m = S.mem, lista = (m && m.lista) || [];
  const quando = x => { const t = /^(\d{4})-(\d\d)-(\d\d)T(\d\d):(\d\d)/.exec(x.em || ''); return [t ? `${t[3]}/${t[2]}/${t[1]} ${t[4]}:${t[5]}` : '', x.app, x.quem].filter(Boolean).join(' · '); };
  return `<section class="card" id="memoria-ia">${maisCab('ia', 'Memória da IA')}
    ${maisLead('O que você escreve aqui a IA lembra em toda conversa, em todos os apps.')}
    <div class="campo"><label class="lbl" for="mem-texto">${ic('edit', 'ic-s')}O que lembrar</label>
      <textarea id="mem-texto" class="inp" rows="1" maxlength="240" placeholder="Padaria é sempre Alimentação"></textarea></div>
    <button class="btn nova larga mem-salvar" data-a="mem-add">${ic('plus', 'ic-s')}Adicionar na memória</button>
    ${lista.length > 1 ? campoBusca('mem', 'Procurar na memória') : ''}
    ${!m ? faltaCartao('mem') || '<p class="painel-lead mem-vazio">Carregando…</p>' : lista.length ? `<div class="mem-lista">${lista.map(x => `<div class="senha-l"><span><b>${esc(x.texto)}</b><small>${esc(quando(x))}</small></span>
      <button class="icbtn" data-a="mem-del" data-v="${esc(x.id)}" tabindex="-1" aria-label="Apagar">${ic('trash')}</button></div>`).join('')}</div>` : ''}
  </section>`;
}
// 1.197.0 (o dono, com a lista de ideias: "Os 8 juntos / Pode fazer essa sessão inteira"): o Gemini do CorrerIA na Fala para
// texto; a tela diz para onde o áudio vai
const FALA_GOOGLE = 'O áudio vai para o Google. No nível grátis, o Google usa o áudio para melhorar os produtos dele.';
function cardFalar() {
  const v = S.voz, s = S.ia, falas = (v && v.opcoes) || [], motor = S.d.ajustes.voz_motor || '';
  // o microfone só aparece com a IA pronta (vozPronta): com ela fora do ar, não diz que está pronto
  const st = DEMO ? ['', 'Pronto para ouvir', 'Na prévia, a fala é simulada.'] : !v ? (FALTA.has('voz') ? ['erro', esc(FALTA.get('voz').texto), ''] : ['manual', 'Verificando…', ''])
    : v.pronta && s && s.pronta === false ? ['manual', 'Sem fala para texto', 'Só com a IA pronta.']
    : v.pronta ? ['', 'Pronto para ouvir', `Transcreve com ${esc(v.nome || 'a fala para texto do Home Assistant')}.${v.escolha_sumiu ? ' O escolhido não foi encontrado: usando o automático.' : ''}`]
    : ['erro', 'Sem fala para texto', esc(v.motivo || '')];
  const auto = !motor && v && v.pronta && v.nome ? `: ${esc(v.nome)}` : '';
  return `<section class="card" id="falar">${maisCab('mic', 'Falar')}
    ${maisLead('Quem transforma a sua fala em texto, na Conversa.')}
    <div class="status ${st[0]}"><span><b>${st[1]}</b>${st[2] ? ` · ${st[2]}` : ''}</span></div>
    ${falas.length ? `<div class="campo"><label class="lbl" for="voz-motor">${ic('mic', 'ic-s')}Fala para texto</label><select id="voz-motor" class="inp" data-ajuste-sel="voz_motor" aria-label="Fala para texto">
      <option value="">Automático${auto}</option>${falas.map(o => `<option value="${esc(o.id)}"${o.id === motor ? ' selected' : ''}>${esc(o.nome)}</option>`).join('')}</select>${motor === 'correria.gemini' && !v.escolha_sumiu ? `<p class="ajuda">${FALA_GOOGLE}</p>` : ''}</div>` : ''}
    ${DEMO ? '' : `<button class="btn out" data-a="voz-verificar">${ic('refresh')}Verificar de novo</button>`}
    ${v && !v.pronta && !v.fora && !DEMO ? `<div class="passos-box"><b>Como configurar</b><ol class="passos">
      <li>Com o ${site('https://www.nabucasa.com/', 'Home Assistant Cloud')}, a fala para texto já vem pronta.</li>
      <li>Sem ele, instale o app Whisper e aceite a integração que o Home Assistant oferecer. Ele é de graça e roda em casa.</li>
      <li>Volte aqui, toque em Verificar de novo e escolha o motor na lista.</li></ol></div>` : ''}
  </section>`;
}

/* --------- Faturas por e-mail: a integração IMAP do Home Assistant (o Gmail, com uma senha de app) avisa cada e-mail
   novo; o servidor pega o PDF da fatura, abre com as Senhas dos PDFs e lê com a IA. A fatura lida espera a conferência
   (um aviso no Início); nada é lançado sozinho. */
const emailOn = () => S.d.ajustes.email === true && iaOn();
// a lista vale também para o que chega pelo WhatsApp (o CorrerIA): uma foto ou PDF lido fica para conferir no Início
const pendentesOn = () => iaOn() && (S.d.ajustes.email === true || S.d.ajustes.correria === true);
const doEmail = it => it.origem !== 'whatsapp';
const EMAIL_PEND = ['conferir', 'senha', 'lendo', 'erro'];
const EMAIL_ST = { lendo: 'Lendo…', conferir: 'Para conferir', senha: 'Precisa da senha', erro: 'Não li', fora: 'Não é fatura', feito: 'Lançada', ignorado: 'Ignorada' };
function aplicarEmails(r) {
  S.emails = r;
  clearTimeout(S.emailsTimer);
  // alguma sendo lida pela IA, ou procurando na caixa de entrada: olha de novo daqui a pouco
  if (r && (r.procura || {}).rodando) S.emailsTimer = setTimeout(() => carregarEmails(), 2500);
  else if (r && (r.itens || []).some(x => x.estado === 'lendo')) S.emailsTimer = setTimeout(() => carregarEmails(), 4000);
  render();
  return r;
}
function carregarEmails(forcar) {
  if (!pendentesOn()) { S.emails = null; return Promise.resolve(null); }
  if (S.emailsPedido) return S.emailsPedido;
  const falhou = e => {
    if (!S.emails) faltou('emails', e, carregarEmails); else if (e.semRede) quandoVoltar('emails', () => carregarEmails());
    return S.emails || null;
  };
  S.emailsPedido = api.emails(forcar).then(r => r, falhou).then(r => { S.emailsPedido = null; return aplicarEmails(r); });
  return S.emailsPedido;
}
function emailAcao(acao, id, msg) {
  return api.emailAcao(acao, id).then(r => { if (msg) toast(msg); return aplicarEmails(r); }).catch(e => toast(e.message));
}
const emailsPendentes = () => (pendentesOn() && S.emails && S.emails.itens ? S.emails.itens.filter(x => EMAIL_PEND.includes(x.estado) && (emailOn() || !doEmail(x))) : []);
// o total e a contagem da fatura, sem o pagamento da própria fatura (fica desmarcado na conferência)
function totalEmail(it) {
  return semPagamentosFatura((it.resultado || {}).lancamentos).reduce((a, x) => a + (x.tipo === 'receita' ? -1 : 1) * (+x.valor || 0), 0);
}
function resumoEmail(it) {
  if (it.estado === 'lendo') return 'lendo com IA…';
  if (it.estado === 'senha') return 'o PDF tem senha';
  if (it.estado === 'erro') return it.erro || 'não consegui ler';
  const r = it.resultado || {}, l = semPagamentosFatura(r.lancamentos), v = r.investimentos || [];
  return (r.lancamentos || []).length ? plural(l.length, 'lançamento', 'lançamentos') : plural(v.length, 'investimento', 'investimentos');
}
// no Início, junto dos avisos: cada fatura que chegou e ainda não foi lançada nem ignorada
function avisosEmail() {
  return emailsPendentes().map(it => {
    const t = it.estado === 'conferir' ? totalEmail(it) : 0;
    const cls = it.estado === 'erro' ? ' alerta' : it.estado === 'senha' ? ' neutro' : ' terc';
    return { n: it.estado === 'lendo' ? 0 : 1, html: `<button class="op" data-a="email-abrir" data-v="${esc(it.id)}"${it.estado === 'lendo' ? ' disabled' : ''}><div class="op-ic${cls}">${ic(it.estado === 'senha' ? 'lock' : it.estado === 'erro' ? 'alert' : doEmail(it) ? 'mail' : 'chat')}</div>
      <div class="op-t">${doEmail(it) ? `<b>Fatura ${esc(it.de || it.endereco)}</b><span>Por e-mail · ${esc(resumoEmail(it))}</span>`
        : `<b>Enviado por ${esc(it.de)}</b><span>Pelo WhatsApp · ${esc(resumoEmail(it))}</span>`}</div>
      ${t > 0 ? `<div class="op-n">${brl(t, 0)}</div>` : ''}${it.estado === 'lendo' ? '<span class="giro peq"></span>' : ic('chev', 'chev')}</button>` };
  });
}
// tocar no aviso: a conferência do que a IA leu; com senha, o PDF com o campo da senha; com erro, lê de novo
function abrirEmail(id) {
  const it = ((S.emails && S.emails.itens) || []).find(x => x.id === id);
  if (!it || it.estado === 'lendo') return;
  if (it.estado === 'erro') { emailAcao('ler', id, 'Lendo de novo'); return; }
  abrirIA('caixa');
  Object.assign(IAS, { email: id, so: 'arquivo', fixoEmail: it.resultado && it.resultado.sem_fixo ? '' : fixoDoEmail(it) }); // o fixo já foi lançado: o resto não é o fixo
  if (it.estado === 'conferir') { iaResultado(clone(it.resultado)); return; }
  IAS.erro = 'Abrindo o PDF…';
  pintarFolha();
  api.emailPdf(id).then(r => {
    if (!IAS || IAS.email !== id) return;
    // primeiro com as senhas cadastradas (uma pode ter entrado depois que o e-mail chegou); só pede a senha se nenhuma abrir
    Object.assign(IAS, { arquivo: { nome: r.nome, pdf: true, dataUrl: r.b64 }, pedeSenha: false, erro: '' });
    iaLer();
  }).catch(e => { if (IAS && IAS.email === id) { IAS.erro = e.message; pintarFolha(); } });
}
function cardEmail() {
  const a = S.d.ajustes, on = a.email === true;
  if (on && S.emails === undefined) carregarEmails(true);
  const E = S.emails;
  let h = `<section class="card" id="email">${maisCab('mail', 'Faturas por e-mail')}
    ${linhaChave('email', on, 'Ler as faturas do e-mail', on && E && E.conectada ? 'Recebendo os e-mails pelo Home Assistant.' : 'A IA lê as faturas em PDF que chegam no e-mail e deixa para você conferir no Agora.')}`;
  if (!on) return h + '</section>';
  // a conta de e-mail é a integração IMAP do Home Assistant
  const C = E ? E.contas : undefined;
  if (!E) h += faltaCartao('emails') || `<div class="status manual">Procurando as contas de e-mail…</div>`;
  else if (!C) h += `<div class="status manual">Não consegui ver as contas de e-mail do Home Assistant.</div>`;
  else if (!C.length) h += `<div class="status manual">Nenhuma conta de e-mail no Home Assistant. Adicione a integração IMAP: no Gmail, imap.gmail.com, porta 993, com uma senha de app.</div>`;
  else h += `<div class="status${C.every(c => c.ok) && E.conectada ? '' : ' manual'}">${C.map(c => esc(c.nome) + (c.ok ? '' : ' (com erro no Home Assistant)')).join(' · ')}${E.conectada ? '' : ' · conectando…'}</div>`
    + procurarEmail(E);
  const de = a.email_de || [];
  h += `<div class="campo email-campo"><label for="email-de">${ic('mail', 'ic-s')}De quem</label>
    ${de.length ? `<div class="chips email-de">${de.map(r => `<button class="chip on" data-a="email-de-rm" data-v="${esc(r)}" aria-label="Tirar ${esc(r)}">${esc(r)}${ic('x', 'ic-s')}</button>`).join('')}</div>` : ''}
    <div class="email-add"><input id="email-de" class="inp" placeholder="Ex.: bancoazul.com.br" autocomplete="off" autocapitalize="off" spellcheck="false" inputmode="email" enterkeyhint="done"><button class="btn nova" data-a="email-de-add">${ic('plus')}Adicionar</button></div>
    <div class="ajuda">${de.length ? 'Só os e-mails desses remetentes.' : 'Sem nenhum, os e-mails com PDF e “fatura”, “boleto”, “recibo” ou “assinatura” no assunto.'}</div></div>`;
  // as regras: os fixos à vista; Nunca considerar e os e-mails ignorados ficam no fim, recolhidos
  const R = a.email_remetentes || [], regra = r => `<div class="email-l"><span><b>${esc(r.de)}</b>
      <small>${r.acao === 'nunca' ? 'Nunca considerar' : 'Fixo: ' + esc((S.d.recorrencias.find(x => x.id === r.fixo) || {}).descricao || 'que saiu')}</small></span>
      <button class="icbtn" data-a="email-regra-rm" data-v="${esc(r.de)}" tabindex="-1" aria-label="Tirar a regra de ${esc(r.de)}">${ic('trash', 'ic-s')}</button></div>`;
  const fixas = R.filter(r => r.acao === 'fixo'), nunca = R.filter(r => r.acao === 'nunca');
  if (fixas.length) h += `<div class="campo email-regras"><div class="lbl">${ic('users', 'ic-s')}Remetentes</div>${fixas.map(regra).join('')}</div>`;
  const todos = ((E && E.itens) || []).filter(doEmail), L = todos.filter(x => x.estado !== 'ignorado').slice(0, 5), ign = todos.filter(x => x.estado === 'ignorado').slice(0, 10);
  if (L.length) h += `<h3 class="ia-sec">Recebidos</h3><div class="emails">${L.map(linhaEmail).join('')}</div>`;
  h += recolhido('email-ignorados', 'Ignorados', ign.length, `<div class="emails">${ign.map(linhaEmail).join('')}</div>`)
    + recolhido('email-nunca', 'Nunca considerar', nunca.length, `<div class="email-regras">${nunca.map(regra).join('')}</div>`);
  return h + '</section>';
}
// Procurar faturas agora: abre os e-mails mais novos da caixa de entrada (o Home Assistant só avisa os que chegam)
function procurarEmail(E) {
  if (!(E.contas || []).some(c => c.ok)) return '';
  const P = E.procura || {};
  if (P.rodando) return `<button class="btn out larga email-procurar" disabled>${ic('search', 'ic-s')}Procurando… ${P.vistos} de ${P.total}</button>
    <div class="ajuda">${esc(P.etapa || '')}</div>`;
  const fim = !P.fim ? 'Abre os 30 e-mails mais novos e lê as faturas que achar.'
    : P.erro ? esc(P.erro)
      : P.achados ? `Achei ${plural(P.achados, 'fatura', 'faturas')} nos ${P.vistos} e-mails mais novos.`
        : P.pdfs ? `Nenhuma fatura nos ${P.vistos} e-mails mais novos; ${P.pdfs === 1 ? 'o PDF que achei está' : 'os PDFs que achei estão'} em Recebidos.`
          : `Nenhum PDF nos ${P.vistos} e-mails mais novos.`;
  return `<button class="btn out larga email-procurar" data-a="email-procurar">${ic('search', 'ic-s')}Procurar faturas agora</button><div class="ajuda">${fim}</div>`;
}
function linhaEmail(it) {
  const ler = ['fora', 'erro', 'ignorado'].includes(it.estado);
  const dt = pData(String(it.data || it.recebido_em || '').slice(0, 10)), rg = regraEmail(it.endereco), fx = rg && rg.acao === 'fixo' && S.d.recorrencias.find(r => r.id === rg.fixo);
  return `<div class="email-l"><span><b>${esc(it.de || it.endereco)}</b><small>${junta([esc(it.assunto || it.arquivo), dt && fDataC(dt)])}</small>${fx ? `<small class="email-fixo">${ic('repeat', 'ic-s')}${esc(fx.descricao)}</small>` : ''}</span>
    ${ler ? `<button class="btn out peq" data-a="email-ler" data-v="${esc(it.id)}">${ic('ia', 'ic-s')}Ler</button>` : `<em class="email-st st-${it.estado}">${EMAIL_ST[it.estado]}</em>`}
    <button class="icbtn" data-a="email-menu" data-v="${esc(it.id)}" aria-label="Mais de ${esc(it.endereco || it.de || 'este e-mail')}">${ic('dots')}</button></div>`;
}
// Recebidos › ⋯ (1.68.0): um menu com Abrir o PDF (o arquivo do e-mail, baixado e aberto pelo celular) e E-mails deste
// remetente (as regras), que abre por cima e volta para o menu no Voltar
function abrirMenuEmail(id) {
  const it = ((S.emails && S.emails.itens) || []).find(x => x.id === id);
  if (!it) return;
  abrirFolha(() => ({
    titulo: esc(it.de || it.endereco || 'E-mail'),
    corpo: `${it.assunto ? `<p class="nota email-menu-ass">${esc(it.assunto)}</p>` : ''}<div class="email-menu">
      <a class="btn larga" href="api/emails/arquivo?id=${encodeURIComponent(it.id)}" download="${esc(it.arquivo || 'fatura.pdf')}" target="_blank" rel="noopener">${ic('file', 'ic-s')}Abrir o PDF</a>
      ${it.endereco ? `<button class="btn larga" data-a="email-remetente" data-v="${esc(it.id)}">${ic('mail', 'ic-s')}E-mails deste remetente</button>` : ''}</div>`,
  }));
}
/* As regras por remetente (Recebidos › ⋯): Sempre é um fixo (lido todo mês; o valor vai para o fixo do mês, que pode
   ser criado ali) ou Nunca considerar (nem entra). Iguais ao emails.regra do servidor: a mais precisa vale. */
function regraEmail(endereco, regras = S.d.ajustes.email_remetentes || []) {
  const de = String(endereco || '').toLowerCase();
  const casa = r => !!r && (de === r || de.endsWith('@' + r) || de.endsWith('.' + r));
  return regras.filter(r => r && casa(r.de)).sort((a, b) => b.de.length - a.de.length)[0] || null;
}
let FREM = null;
function abrirRemetente(id) {
  const it = ((S.emails && S.emails.itens) || []).find(x => x.id === id);
  if (!it || !it.endereco) return;
  const end = it.endereco, dom = end.includes('@') ? end.split('@')[1] : '', rg = regraEmail(end);
  // o nome do fixo novo: o do remetente ("Nuvem Sol <...>") ou o do domínio (nuvemsol.com → Nuvemsol)
  const nome = it.de && it.de !== end ? it.de : (dom.split('.')[0] || end).replace(/^./, c => c.toUpperCase());
  FREM = { id, end, dom, estado: it.estado, de: rg ? rg.de : end, acao: rg ? rg.acao : '', fixo: (rg && rg.fixo) || '', novoNome: nome.slice(0, 60), novoValor: '', erro: '',
    dia: +(pData(String(it.data || it.recebido_em || '').slice(0, 10)) || hoje()).getDate(), ym: ymDe(String(it.data || it.recebido_em || '')) || ymHoje() };
  abrirFolha(montarRemetente, () => { FREM = null; }, !!FOLHA); // do menu do ⋯: por cima dele
}
function montarRemetente() {
  const f = FREM, fixos = fixosAtivos().filter(r => r.tipo !== 'receita');
  const txt = { '': 'Lido quando o assunto fala de fatura, boleto, recibo ou assinatura.', fixo: 'Lido sempre, e o valor vai para o fixo do mês.', nunca: 'Não entra, mesmo com fatura ou boleto no assunto.' }[f.acao];
  return {
    titulo: 'E-mails deste remetente',
    corpo: `<div class="campo"><div class="lbl">Vale para</div><div class="chips" style="margin:0">
        <button class="chip${f.de === f.end ? ' on' : ''}" data-a="frem-de" data-v="${esc(f.end)}">${ic('mail', 'ic-s')}${quebraEnd(f.end)}</button>
        ${f.dom ? `<button class="chip${f.de === f.dom ? ' on' : ''}" data-a="frem-de" data-v="${esc(f.dom)}">${ic('layers', 'ic-s')}Todo o ${quebraEnd(f.dom)}</button>` : ''}</div></div>
      <div class="campo"><div class="lbl">O que fazer</div><div class="seg" style="margin:0" role="radiogroup" aria-label="O que fazer">
        ${[['', 'Normal'], ['fixo', 'É um fixo'], ['nunca', 'Nunca']].map(([v, t]) => `<button class="${f.acao === v ? 'on' : ''}" data-a="frem-acao" data-v="${v}" role="radio" aria-checked="${f.acao === v}">${ic({ '': 'check', fixo: 'repeat', nunca: 'x' }[v], 'ic-s')}${t}</button>`).join('')}</div>
        <div class="ajuda">${txt}</div></div>
      ${f.acao === 'fixo' ? `<div class="campo"><label for="frem-fixo">Fixo</label><select id="frem-fixo" class="inp" data-frem="fixo">
          <option value=""${f.fixo ? '' : ' selected'}>Escolha o fixo</option>${fixos.map(r => `<option value="${esc(r.id)}"${r.id === f.fixo ? ' selected' : ''}>${esc(r.descricao)}${+r.valor ? ' · ' + brl(+r.valor) : ''}</option>`).join('')}
          <option value="novo"${f.fixo === 'novo' ? ' selected' : ''}>+ Novo fixo</option></select></div>
        ${f.fixo === 'novo' ? `<div class="campo frem-novo"><label for="frem-nome">Nome do fixo</label><input id="frem-nome" class="inp${f.erro && !String(f.novoNome || '').trim() ? ' erro' : ''}" data-frem="novoNome" aria-required="true" value="${esc(f.novoNome)}" autocomplete="off" maxlength="60">
          <div class="ajuda">Todo dia ${f.dia}, em Assinaturas. O valor vem da leitura do e-mail.</div></div>` : ''}` : ''}
      ${f.erro ? `<div class="msg-erro">${esc(f.erro)}</div>` : ''}`,
    pe: `<button class="btn pri" data-a="frem-salvar">${ic('check')}Salvar</button>`,
  };
}
function salvarRemetente() {
  const f = FREM;
  if (f.acao === 'fixo' && !f.fixo) { f.erro = 'Escolha o fixo.'; pintarFolha(); return; }
  if (f.acao === 'fixo' && f.fixo === 'novo' && !f.novoNome.trim()) { f.erro = 'Escreva o nome do fixo.'; pintarFolha(); return; }
  // o fixo novo: uma despesa de todo mês, em Assinaturas, no dia do e-mail; o valor vem da primeira leitura
  const novo = f.acao === 'fixo' && f.fixo === 'novo' ? { id: 'r-' + uid(), tipo: 'despesa', descricao: f.novoNome.trim().slice(0, 60), valor: 0,
    categoria: S.d.categorias.some(c => c.id === 'c-assinaturas') ? 'c-assinaturas' : (S.d.categorias.find(c => c.tipo === 'despesa') || {}).id || '',
    conta: '', cartao: false, obs: '', dia: f.dia, inicio: /^\d{4}-\d{2}$/.test(f.ym) ? f.ym : ymHoje(), fim: null } : null;
  const fixo = novo ? novo.id : f.fixo, nomeFx = novo ? novo.descricao : (S.d.recorrencias.find(r => r.id === fixo) || {}).descricao || '';
  const regra = f.acao === 'fixo' ? { de: f.de, acao: 'fixo', fixo } : f.acao === 'nunca' ? { de: f.de, acao: 'nunca' } : null;
  const ler = f.acao === 'fixo' && ['fora', 'erro', 'ignorado'].includes(f.estado), id = f.id;
  const msg = f.acao === 'nunca' ? `Os e-mails de ${f.de} não entram mais` : f.acao === 'fixo' ? `Os e-mails de ${f.de} vão para ${nomeFx}` : 'Pronto';
  persistir(d => {
    if (novo) d.recorrencias.push(novo);
    d.ajustes.email_remetentes = (d.ajustes.email_remetentes || []).filter(r => r.de !== f.end && r.de !== f.dom);
    if (regra) d.ajustes.email_remetentes.push(regra);
  }, msg).then(ok => {
    if (!ok) return;
    fecharFolha();
    if (ler) emailAcao('ler', id, ''); else carregarEmails(true);
  });
}
// Conferência: uma despesa vira fixo (o Fixo da linha): um fixo que já existe (o mês dele recebe o valor) ou um novo,
// feito da própria linha (nome, valor, categoria, conta e o dia da data); Não é fixo desfaz
const diaDe = data => +String(data || '').slice(8, 10) || 1;
function abrirFixoIA(k) {
  const it = IAS && IAS.itens[k];
  if (!it) return;
  const fixos = fixosAtivos().filter(r => r.tipo !== 'receita'), perto = semAcento(it.descricao).slice(0, 5);
  // o fixo de nome parecido vem primeiro
  fixos.sort((a, b) => (semAcento(b.descricao).startsWith(perto) ? 1 : 0) - (semAcento(a.descricao).startsWith(perto) ? 1 : 0));
  const op = (v, icone, t, sub) => `<button class="op" data-a="ia-fixo-usar" data-i="${k}" data-v="${esc(v)}"><div class="op-ic">${ic(icone)}</div><div class="op-t"><b>${t}</b><span>${sub}</span></div>${it.fixo === v ? ic('check', 'chev') : ''}</button>`;
  abrirFolha(() => ({
    titulo: 'Despesa fixa',
    corpo: `<p class="da-intro junta">${esc(it.descricao)} · ${brl(it.valor)}</p><div class="ia-fixos">
      ${op('novo', 'plus', 'Novo fixo', `${esc(it.descricao)} · ${brl(it.valor)} todo dia ${diaDe(it.data)}`)}
      ${fixos.map(r => op(r.id, 'repeat', esc(r.descricao), `${+r.valor ? brl(+r.valor) + ' · ' : ''}todo dia ${r.dia}`)).join('')}
      ${it.fixo ? op('', 'x', 'Não é fixo', 'Lança só este.') : ''}</div>`,
  }), null, true);
}
function usarFixoIA(k, v) {
  const it = IAS && IAS.itens[k];
  if (!it) return;
  const r = v && v !== 'novo' && S.d.recorrencias.find(x => x.id === v);
  if (!v) { delete it.fixo; delete it.fixoNome; delete it.fixoMes; }
  else Object.assign(it, { fixo: r ? r.id : 'novo', fixoNome: r ? r.descricao : it.descricao, fixoMes: ymDe(it.data) });
  if (r && r.categoria && S.d.categorias.some(c => c.id === r.categoria)) it.categoria = r.categoria;
  if (r && r.conta && contaDe(r.conta)) { it.conta = r.conta; it.noCartao = !!r.cartao && !!contaDe(r.conta).cartao; }
  fecharFolha(false, true);
}
// a fatura de um remetente ligado a um fixo: o fixo (se ainda existe e está ativo)
function fixoDoEmail(it) {
  const rg = it && it.endereco ? regraEmail(it.endereco) : null;
  return rg && rg.acao === 'fixo' && fixosAtivos().some(r => r.id === rg.fixo) ? rg.fixo : '';
}
// o que a IA leu vai para o fixo do mês: o mês já lançado muda o valor (e fica pago, se for); senão, o mês é lançado.
// Um fixo sem valor (criado pelo e-mail) fica com o valor lido, e sem conta, com a conta do lançamento.
function lancarNoFixo(d, it, cartao, pago) {
  const r = d.recorrencias.find(x => x.id === it.fixo), ym = it.fixoMes || ymDe(it.data), pg = pago(it.data);
  if (!(+r.valor > 0)) r.valor = it.valor;
  if (!r.conta && it.conta) Object.assign(r, { conta: it.conta, cartao });
  const m = d.lancamentos.find(l => l.recorrencia === r.id && l.competencia === ym);
  if (m) {
    Object.assign(m, { valor: it.valor, conta: it.conta || m.conta, cartao, categoria: it.categoria || m.categoria });
    if (!m.pago) Object.assign(m, { pago: pg, data: it.data });
    if (it.id_banco) m.id_banco = it.id_banco;
    delete m.pulado;
  } else d.lancamentos.push(materializar(Object.assign({}, r, { valor: it.valor, data: it.data, recorrencia: r.id, competencia: ym, pago: pg, conta: it.conta || '', cartao, categoria: it.categoria || r.categoria }), it.id_banco ? { id_banco: it.id_banco } : {}));
}
function emailDeAdicionar() {
  const i = $('#email-de'), v = String(i ? i.value : '').trim().toLowerCase().replace(/^.*<([^>]+)>.*$/, '$1').replace(/\s+/g, '').replace(/^@/, '');
  if (!v) { if (i) i.focus(); return; }
  if (i) i.value = '';
  persistir(d => { const l = d.ajustes.email_de || []; if (!l.includes(v)) d.ajustes.email_de = [...l, v].slice(0, 20); });
}

/* Senhas dos PDFs: as faturas com senha (ex.: os dígitos do CPF) abrem sozinhas na leitura por IA. As senhas ficam
   no servidor, fora das exportações; a tela só vê o nome e o fim (••••45). */
// 1.99.0: Cotações da B3 (a brapi): a chave da casa (só o fim volta para a tela), quando atualizou e o Atualizar agora
// 1.101.0 (o dono: "vincular uma conta fixa… com o consumo de energia… configurar isso na tela de config… um percentual fixo a
// mais"; "tem que mostrar os dois, o atual e o projetado"; "se a IA sabe o valor, faz ela baixar"): Conta de luz pelo consumo
// 1.133.1 (o dono, com o print do Fixo da conta de luz só com o «Escolha»): os fixos saem dos dados de agora (S.d), não do
// S.energia, que é lido uma vez: um fixo criado depois de abrir as Configurações não aparecia. Os de despesa que valem
// neste mês ou depois (sem o que acabou), pelo nome; o escolhido fica, mesmo acabado.
function fixosDeLuz(escolhido) {
  const ym = ymHoje();
  return (S.d.recorrencias || []).filter(r => r.id && r.tipo !== 'receita' && (!(r.fim && r.fim < ym) || r.id === escolhido))
    .map(r => ({ id: r.id, nome: r.descricao || 'Fixo' })).sort((a, b) => a.nome.localeCompare(b.nome, 'pt-BR'));
}
function cardEnergia() {
  if (S.energia === undefined && !FALTA.has('energia')) carregarEnergia();
  const E = S.energia;
  let corpo;
  if (!E && FALTA.has('energia')) corpo = faltaCartao('energia');
  else if (!E) corpo = `<p class="sr-only">Carregando…</p><div class="skeleton" aria-busy="true" aria-hidden="true"><div class="skel-bar" style="width:48%"></div><div class="skel-bar" style="width:84%"></div></div>`;
  else if (!E.disponivel) corpo = `<div class="status manual">Só dentro do Home Assistant.</div>`;
  else {
    const op = (lista, v, vazio) => `<option value=""${v ? '' : ' selected'}>${vazio}</option>` + lista.map(x => `<option value="${esc(x.id)}"${x.id === v ? ' selected' : ''}>${esc(x.nome)}</option>`).join('');
    const u = E.ultimo, k = v => Number(v).toLocaleString('pt-BR', { minimumFractionDigits: 1, maximumFractionDigits: 1 });
    const T = E.tarifa, R = S.enRasc || {};  // o que está sendo escrito e ainda não foi guardado não some num redesenho
    corpo = `<div class="linha-sw"><div>${tituloLinha('zap', 'Atualizar o fixo pelo consumo')}<span>A conta de luz do mês acompanha o seu consumo até ser paga.</span></div>
        <button class="sw${E.ligado ? ' on' : ''}" data-a="en-ligar" role="switch" aria-checked="${!!E.ligado}" aria-label="Atualizar o fixo pelo consumo"></button></div>
      ${subOpcoes(`<div class="campo">${rotuloCampo('repeat', 'Fixo (a conta de luz)', 'en-fixo')}<select class="inp" id="en-fixo" data-en="fixo">${op(fixosDeLuz(E.fixo), E.fixo, 'Escolha')}</select></div>
        <div class="campo">${rotuloCampo('zap', 'Medidor de energia', 'en-sensor')}<select class="inp" id="en-sensor" data-en="sensor">${op(E.medidores || [], E.sensor, (E.medidores || []).length ? 'Escolha' : 'Nenhum medidor no Home Assistant')}</select></div>
        <div class="en-2"><div class="campo">${rotuloCampo('wallet', 'Preço do kWh', 'en-preco')}<input class="inp" id="en-preco" data-en="preco" inputmode="decimal" autocomplete="off" placeholder="Ex.: 0,95" value="${esc(R.preco != null ? R.preco : E.preco ? String(E.preco).replace('.', ',') : '')}"></div>
          <div class="campo">${rotuloCampo('percent', 'A mais (%)', 'en-extra')}<input class="inp" id="en-extra" data-en="extra" inputmode="decimal" autocomplete="off" placeholder="Ex.: 20" value="${esc(R.extra != null ? R.extra : E.extra ? String(E.extra).replace('.', ',') : '')}"></div></div>
        ${iaOn() ? `<div class="campo">${rotuloCampo('home', 'Cidade ou distribuidora', 'en-onde')}<input class="inp" id="en-onde" autocomplete="off" placeholder="Ex.: Campinas, SP" value="${esc(R.onde != null ? R.onde : E.onde || '')}"></div>
          <button class="btn out" data-a="en-buscar"${S.enBuscando ? ' disabled' : ''}>${ic('ia')}${S.enBuscando ? 'Buscando…' : 'Buscar o preço com IA'}</button>
          ${T ? `<p class="nota" id="en-tarifa">${esc([T.distribuidora, T.bandeira ? 'bandeira ' + T.bandeira : '', T.como].filter(Boolean).join(' · '))}${T.fonte ? ' · ' + site(T.fonte, 'fonte') : ''}. Confira com a sua conta.</p>` : ''}
          ${opcoesPrecoLuz()}`
        : `<p class="nota">Da conta de luz: o total dividido pelos kWh.</p>`}`)}
      ${u ? `<div class="en-conta" id="en-conta"><div><span>Até hoje (dia ${u.dia})</span><b id="en-atual">${brl(u.atual)}</b><small>${k(u.kwh)} kWh</small></div>
        <div><span>Projeção do mês</span><b id="en-proj">${brl(u.projetado)}</b><small>${k(u.kwh_projetado)} kWh</small></div></div>${u.pago ? `<p class="nota">O fixo deste mês já está pago: o valor dele não muda.</p>` : ''}` : ''}
      ${E.erro ? `<div class="status manual" id="en-erro">${esc(E.erro)}</div>` : ''}
      ${E.ligado ? `<button class="btn out pe" data-a="en-atualizar">${ic('refresh')}Atualizar agora</button>` : ''}`;
  }
  return `<section class="card" id="energia">${maisCab('zap', 'Conta de luz')}
    ${maisLead('O consumo do mês de um medidor do Home Assistant vira o valor da conta de luz: o que já deu e a projeção.')}
    ${corpo}</section>`;
}
// 1.158.0 (o dono: "poder configurar a cada quanto tempo vai buscar o preço atualizado e também poder definir quem vai ser
// notificado caso haja alteração de valores"): o A cada da busca sozinha (en_cada; o servidor busca na rotina) e, com
// ele, o Avisar no celular de quem recebe quando o preço do kWh muda (en_aviso, en_para)
const EN_CADA = [[0, 'Nunca'], [7, '7 dias'], [15, '15 dias'], [30, '30 dias']];
function opcoesPrecoLuz() {
  const a = S.d.ajustes, cada = numeroOutro(a.en_cada, 'dias');
  let h = `<div class="campo en-cada">${rotuloCampo('refresh', 'Buscar o preço a cada')}${escolhaDias('en_cada', 'en-cada', EN_CADA, cada, 'Buscar o preço a cada')}</div>`;
  if (cada) {
    h += linhaChave('en_aviso', a.en_aviso === true, 'Avisar no celular', 'Avisa quando o preço do kWh muda.');
    if (a.en_aviso === true) h += subOpcoes(quemRecebe('en_para', true, 'energia'));
  }
  return h;
}
function carregarEnergia() {
  if (S.energiaPedido) return;
  S.energiaPedido = api.energia().then(r => { S.energia = r; S.luzFixo = r.ligado ? r.fixo || '' : ''; }, e => faltou('energia', e, carregarEnergia))
    .then(() => { S.energiaPedido = null; if (S.ui.maisTela === 'config') render(); });
}
let enT = null, enPedido = null;  // o campo que espera para ser guardado e o pedido a caminho (os testes esperam os dois)
function energiaAcao(corpo, ok) {
  return enPedido = api.energiaMudar(corpo).then(r => { S.energia = r; S.luzFixo = r.ligado ? r.fixo || '' : ''; for (const k of Object.keys(corpo)) delete (S.enRasc || {})[k === 'buscar_preco' ? 'preco' : k]; if (ok) toast(r.erro || ok); if (!DEMO) return api.state().then(d => { S.d = normalizar(d); }); })
    .catch(e => { toast(e.message || 'Não deu certo.'); }).then(() => { S.enBuscando = false; render(); });
}
function cotaBrapiHtml(cota) {
  if (!cota || !cota.limite) return '';
  const u = Math.max(0, Number(cota.usadas) || 0);
  const lim = Math.max(1, Number(cota.limite) || 15000);
  const rest = Math.max(0, Number(cota.restam != null ? cota.restam : lim - u) || 0);
  const pct = Math.min(100, Math.round((u * 100) / lim));
  const tom = pct >= 90 || rest === 0 ? ' erro' : pct >= 70 ? ' aviso' : '';
  return `<div class="api-cota${tom}"><div class="api-cota-top"><span class="api-cota-k">Usado neste mês</span><b class="api-cota-v">${u.toLocaleString('pt-BR')} de ${lim.toLocaleString('pt-BR')} consultas</b><span class="api-cota-r">restam ${rest.toLocaleString('pt-BR')}</span></div><div class="api-cota-bar" aria-hidden="true"><i style="width:${pct}%"></i></div></div>`;
}
function cardCotacoes() {
  if (S.cotacoes === undefined && !FALTA.has('cotacoes')) carregarCotacoes();
  const C = S.cotacoes;
  const brapi = site('https://brapi.dev', 'brapi');
  let corpo;
  if (!C) corpo = faltaCartao('cotacoes') || `<div class="status manual">Carregando…</div>`;
  else if (!C.tem) corpo = `<div class="campo">${rotuloCampo('lock', 'Chave da brapi', 'brapi-token')}
      <input class="inp" id="brapi-token" type="password" autocomplete="off" value="${esc(S.cotRasc || '')}" placeholder="Cole a chave aqui">
      <div class="ajuda">Grátis, criada no site da ${brapi}.</div></div>
    <button class="btn out" data-a="cot-salvar">${ic('check')}Salvar e testar</button>`;
  else {
    const quando = C.atualizado_em ? 'atualizado em ' + fData(pData(String(C.atualizado_em).slice(0, 10))) : 'toque em Atualizar agora';
    const cotaHtml = cotaBrapiHtml(C.cota);
    corpo = `<div class="status${C.erro ? ' manual' : ''}" id="cot-status">Chave ${esc(C.fim)} · ${C.papeis ? (C.papeis === 1 ? '1 investimento com código' : C.papeis + ' investimentos com código') + ' · ' + quando : 'nenhum investimento com código'}${C.erro ? '<br>' + esc(C.erro) : ''}</div>
      ${cotaHtml}
      <div class="inv-acoes pe"><button class="btn out" data-a="cot-atualizar"${C.papeis ? '' : ' disabled'}>${ic('refresh')}Atualizar agora</button>
        <button class="btn perigo" data-a="cot-apagar">${ic('trash')}Tirar a chave</button></div>`;
  }
  return `<section class="card" id="cotacoes">${maisCab('trend', 'Cotações da B3')}
    ${maisLead(`Ações e fundos com o código e a quantidade ficam com o valor do dia, pela ${brapi}.`)}
    ${corpo}</section>`;
}
function carregarCotacoes() {
  if (S.cotacoesPedido) return;
  S.cotacoesPedido = api.cotacoes().then(r => { S.cotacoes = r; }, e => faltou('cotacoes', e, carregarCotacoes))
    .then(() => { S.cotacoesPedido = null; if (S.ui.maisTela === 'config' || S.ui.maisTela === 'graficos') render(); });
}
function cotacoesAcao(corpo, ok) {
  return api.cotacoesMudar(corpo).then(r => { S.cotacoes = r; if (r.tem) S.cotRasc = ''; toast(r.erro || ok); if (!DEMO) return api.state().then(d => { S.d = normalizar(d); }); })
    .catch(e => toast(e.message)).then(() => render());
}
function cardSenhas() {
  if (S.senhas === undefined && !FALTA.has('senhas')) carregarSenhas();
  const L = S.senhas;
  const linhas = !L ? faltaCartao('senhas') || `<div class="status manual">Carregando…</div>`
    : !L.length ? `<p class="nota" style="margin:0">Nenhuma senha cadastrada.</p>`
    : `<div class="senhas">${L.map(x => `<div class="senha-l">${ic('lock', 'ic-s')}<span><b>${esc(x.nome)}</b><small>${esc(x.fim)}</small></span>
        <button class="icbtn" data-a="senha-apagar" data-v="${esc(x.id)}" tabindex="-1" aria-label="Apagar a senha ${esc(x.nome)}">${ic('trash')}</button></div>`).join('')}</div>`;
  return `<section class="card" id="senhas-pdf">${maisCab('lock', 'Senhas dos PDFs')}
    ${maisLead('As faturas com senha abrem sozinhas na leitura por IA.')}
    ${linhas}
    <button class="btn nova pe" data-a="senha-nova">${ic('plus')}Adicionar senha</button></section>`;
}
function carregarSenhas() {
  if (S.senhasPedido) return;
  S.senhasPedido = api.senhas().then(r => { S.senhas = r.senhas || []; }, e => faltou('senhas', e, carregarSenhas))
    .then(() => { S.senhasPedido = null; if (S.ui.maisTela === 'config') render(); });
}
let FS = null;
function abrirSenhaNova() {
  FS = { nome: '', senha: '', erro: '' };
  abrirFolha(() => ({
    titulo: 'Nova senha',
    corpo: `<div class="campo"><label for="sn-nome">Nome</label><input id="sn-nome" class="inp" data-fs="nome" value="${esc(FS.nome)}" placeholder="Ex.: CPF da Ana" autocomplete="off"></div>
      <div class="campo"><label for="sn-senha">Senha</label><input id="sn-senha" class="inp${FS.erro ? ' erro' : ''}" data-fs="senha" aria-required="true" value="${esc(FS.senha)}" autocomplete="off" autocapitalize="off" spellcheck="false" placeholder="Ex.: 5 primeiros dígitos do CPF"></div>
      ${FS.erro ? `<div class="msg-erro">${esc(FS.erro)}</div>` : ''}`,
    pe: `${botaoOutro('senha-salvar')}<button class="btn pri" data-a="senha-salvar">${ic('plus')}Adicionar</button>`,
  }), () => { FS = null; });
  setTimeout(() => { const i = $('#sn-nome'); if (i) i.focus(); }, 60);
}
// 1.163.0: o Adicionar e abrir outro (outro) guarda e deixa a janela aberta, limpa
function salvarSenhaNova(outro) {
  if (!FS) return;
  if (!FS.senha.trim()) { FS.erro = 'Digite a senha.'; pintarFolha(); return; }
  api.senhaNova(FS.nome.trim(), FS.senha.trim()).then(r => {
    S.senhas = r.senhas;
    if (!outro) { fecharFolha(); render(); toast('Senha guardada'); return; }
    FS = { nome: '', senha: '', erro: '' };
    render(); toast(ADICIONADO); depoisDoOutro('#sn-nome');
  }, e => { if (FS) { FS.erro = e.message; pintarFolha(); } });
}

// sem o cartão de crédito: Débito ou Pix; numa conta sem cartão de débito (Mais › Bancos), só Pix
// 1.62.0: os cartões globais de cada conta (débito e crédito, cada um na sua moeda; o de crédito com ou sem adicional)
const MOEDAS_GLOBAL = [['USD', 'Dólar'], ['EUR', 'Euro'], ['GBP', 'Libra']];
// Editar banco (1.68.0): o que cada pessoa tem no banco, em abas: Conta (o nível, o próximo nível e os benefícios),
// Cartões (débito, crédito e adicionais) e Global (débito e crédito global); a aba fica até fechar a janela. Um ponto na
// aba diz que tem algo ligado lá (o crédito ou um global), para não ficar escondido.
function abasConta(c, i) {
  const aba = c._aba || 'conta';
  const tem = { conta: false, cartoes: !!c.cartao, global: !!(c.debito_global || c.credito_global) };
  return `<div class="seg mini bc-abas" role="tablist" aria-label="Conta de ${esc(c.pessoa || 'quem')}">${[['conta', 'Conta'], ['cartoes', 'Cartões'], ['global', 'Global']].map(([v, t]) =>
    `<button type="button" role="tab" class="${aba === v ? 'on' : ''}" aria-selected="${aba === v}" data-a="bc-aba" data-i="${i}" data-v="${v}">${ic({ conta: 'bank', cartoes: 'card', global: 'plane' }[v], 'ic-s')}${t}${tem[v] ? '<i class="bc-ponto" aria-hidden="true"></i>' : ''}</button>`).join('')}</div>`;
}
// 1.77.0: cada cartão num grupo (o quadro com o fundo), com a chave no alto e, ligada, o que é só dele embaixo: no
// global, a moeda e o adicional (o do débito também, com para quem é). 1.141.2 (o dono: "sub opções exemplo o para quem
// não deveria ficar com recuo organizado?"): o que só vale com o Tem cartão adicional ligado fica no quadro recuado
// (o subOpcoes), também os adicionais da aba Cartões, com a linha fina entre um e outro
const grupoCartao = (g, cab, corpo) => `<div class="bc-grupo" data-grupo="${g}">${cab}${corpo ? `<div class="bc-op">${corpo}</div>` : ''}</div>`;
// 1.100.0: a cotação de hoje da moeda do cartão global (a PTAX de venda do Banco Central), embaixo da Moeda
function carregarCambio() {
  if (S.cambioPedido) return;
  S.cambioPedido = api.cambio().then(r => r, e => { if (e.semRede) quandoVoltar('cambio', () => { S.cambioPedido = null; carregarCambio(); }); return null; }).then(r => { S.cambio = r || { moedas: {} };
    document.querySelectorAll('.bc-moeda-c').forEach(c => { const on = c.querySelector('.bc-moeda .on'); if (on && !c.querySelector('.bc-cambio')) c.insertAdjacentHTML('beforeend', linhaCambio(on.dataset.v)); });
  });
}
function linhaCambio(cod) {
  if (S.cambio === undefined) carregarCambio();
  const m = S.cambio && S.cambio.moedas && S.cambio.moedas[cod];
  if (!m || !m.valor) return '';
  const d = String(m.data || '');
  return `<p class="nota bc-cambio" data-moeda="${cod}">${esc((MOEDAS_GLOBAL.find(([v]) => v === cod) || [])[1] || cod)} hoje: ${Number(m.valor).toLocaleString('pt-BR', { style: 'currency', currency: 'BRL', minimumFractionDigits: 4 })} · Banco Central${d.length >= 10 ? ', ' + d.slice(8, 10) + '/' + d.slice(5, 7) : ''}</p>`;
}
function campoGlobal(c, i, k, rotulo) {
  const on = !!c[k], nome = k === 'debito_global' ? 'débito' : 'crédito', ak = k + '_adicional', pk = k + '_para';
  return grupoCartao(k, `<div class="linha-sw"><div>${tituloLinha('plane', rotulo)}</div><button class="sw${on ? ' on' : ''}" data-a="bc-global" data-k="${k}" data-i="${i}" aria-label="${rotulo.replace('?', '')}"></button></div>`,
    on ? `<div class="campo bc-moeda-c"><div class="lbl bc-moeda-l">Moeda</div><div class="seg mini bc-moeda" role="radiogroup" aria-label="Moeda do ${nome} global">${MOEDAS_GLOBAL.map(([v, t]) =>
      `<button type="button" class="${c[k] === v ? 'on' : ''}" role="radio" aria-checked="${c[k] === v}" data-a="bc-moeda" data-k="${k}" data-i="${i}" data-v="${v}">${ic('wallet', 'ic-s')}${t}</button>`).join('')}</div>${linhaCambio(c[k])}</div>
      <div class="linha-sw"><div>${tituloLinha('users', 'Tem cartão adicional?')}</div><button class="sw${c[ak] ? ' on' : ''}" data-a="bc-global-adic" data-k="${ak}" data-i="${i}" aria-label="Tem cartão adicional do ${nome} global"></button></div>
      ${c[ak] ? subOpcoes(`<div class="campo bc-para"><div class="lbl">Para quem</div><input class="inp" data-fbc="${pk}" data-i="${i}" value="${esc(c[pk] || '')}" placeholder="Nome, ex.: Beto" data-sug="dl-pessoas" autocomplete="off" aria-label="Para quem é o adicional do ${nome} global"></div>`) : ''}` : '');
}
const semCartao = k => (k && k.debito === false ? 'Pix' : 'Débito ou Pix');
const pessoasContas = () => [...new Set(S.d.bancos.flatMap(b => (b.contas || []).map(c => c.pessoa)).filter(Boolean))];
// quanto a pessoa da conta tem investido no banco: os investimentos ligados à conta (escolhida por pessoa); os de antes,
// sem a conta, pelos de um terceiro com o nome dela, senão os seus
function investidoNaConta(c, bancoId, d = S.d) {
  const terc = new Set(d.investimentos.filter(i => i.titular === 'terceiros').map(i => semAcento(i.terceiro)));
  const p = semAcento(c.pessoa), deTerc = p && terc.has(p);
  const contasDoBanco = new Set(((d.bancos.find(b => b.id === bancoId) || {}).contas || []).map(k => k.id));
  return d.investimentos.filter(i => i.banco === bancoId && (i.conta && contasDoBanco.has(i.conta) ? i.conta === c.id
    : deTerc ? i.titular === 'terceiros' && semAcento(i.terceiro) === p : i.titular !== 'terceiros'))
    .reduce((s, i) => s + valorHoje(i), 0);
}
/* Onde se escolhe o banco: um botão por pessoa quando o banco tem mais de uma conta (Banco · Ana, Banco · Beto), senão
   um por banco. [{banco, conta, nome, cor}] */
function opcoesBanco(bancos = S.d.bancos) {
  return bancos.flatMap(b => {
    const cs = (b.contas || []).filter(c => c && c.id);
    return cs.length > 1 ? cs.map(c => ({ banco: b.id, conta: c.id, nome: b.nome + (c.pessoa ? ' · ' + c.pessoa : ''), cor: b.cor }))
      : [{ banco: b.id, conta: cs[0] ? cs[0].id : '', nome: b.nome, cor: b.cor }];
  });
}
// a conta de um investimento: a escolhida; nos de antes, num banco com várias pessoas, a do terceiro dono dele, senão a de
// quem usa o app (ou a primeira)
function contaDoInvest(f, bancos = S.d.bancos) {
  const b = bancos.find(x => x.id === f.banco), cs = (b && b.contas) || [];
  if (f.conta && cs.some(c => c.id === f.conta)) return f.conta;
  if (cs.length <= 1) return cs[0] ? cs[0].id : '';
  const quem = semAcento(f.titular === 'terceiros' ? f.terceiro : (S.usuario || '').split(' ')[0]);
  return (cs.find(c => quem && semAcento(c.pessoa) === quem) || cs[0]).id;
}
// o banco de um investimento como aparece no card e no relatório: com a pessoa da conta quando o banco tem mais de uma
// (Banco Azul · Ana); igual ao calc.banco_do_invest
function bancoDoInvest(i, bancos = S.d.bancos) {
  const b = bancos.find(x => x.id === i.banco);
  if (!b) return '';
  const cs = (b.contas || []).filter(c => c && c.id), k = cs.length > 1 && cs.find(c => c.id === contaDoInvest(i, bancos));
  return b.nome + (k && k.pessoa ? ' · ' + k.pessoa : '');
}
// o próximo nível da conta (o nome e quanto ele pede): {nome, pede, tem, falta} ou null
function metaNivel(c, bancoId) {
  const pede = +c.meta_valor || 0;
  if (!c.meta_nivel || !(pede > 0)) return null;
  const tem = investidoNaConta(c, bancoId);
  return { nome: c.meta_nivel, pede, tem, falta: Math.max(0, pede - tem) };
}
// 1.192.0: o brlCurtoFora não esconde (o que um banco ou um cartão pede para dar o nível); o brlCurto, o dinheiro da casa, sim
const brlCurto = v => S.oculto ? RS + OC : brlCurtoFora(v);
const brlCurtoFora = v => v >= 1e6 ? `${RS}${(v / 1e6).toLocaleString('pt-BR', { maximumFractionDigits: 1 })}\u00a0mi` : v >= 1e4 ? `${RS}${Math.round(v / 1000)}\u00a0mil` : brlFora(v, 0);
const NIVEIS_SUG = ['Black', 'Platinum', 'Gold', 'Infinite', 'Signature', 'Ultravioleta', 'Personnalité', 'Prime', 'Select', 'Estilo', 'Exclusive', 'One', 'Win'];
/* Inativos no fim, recolhidos (padrão de todos os apps da família): o que está inativo, encerrado ou ignorado de
   propósito fica numa seção no fim, fechada, com o nome e a contagem; abre num toque (a escolha vale até sair do app) */
const ABERTOS = new Set();
function recolhido(id, titulo, n, corpo, icone = 'archive') {
  if (!n) return '';
  const on = ABERTOS.has(id);  // 1.71.0: a seta e o ícone antes do nome, como as outras linhas
  return `<div class="recolhido${on ? ' on' : ''}" data-rec="${id}"><button type="button" class="recolhido-t" data-a="recolher" data-v="${id}" aria-expanded="${on}">${ic('chev', 'ic-s')}${ic(icone, 'ic-s')}${esc(titulo)} (${n})</button>
    ${on ? `<div class="recolhido-c">${typeof corpo === 'function' ? corpo() : corpo}</div>` : ''}</div>`;
}
/* Sugestões no visual do app, no lugar da lista do celular (<datalist>, que no Android abre fora do padrão): o campo com
   data-sug="<id do datalist>" mostra logo abaixo, dentro da janela, até 6 sugestões que combinam com o que foi digitado.
   Tocar numa preenche o campo (com os eventos input e change de sempre); sair do campo ou escolher fecha. */
let SUG = null; // {inp, box}
function sugFechar() { if (SUG) { SUG.box.remove(); SUG = null; } }
function sugMostrar(inp) {
  const dl = document.getElementById(inp.dataset.sug), q = semAcento(inp.value);
  const ops = dl ? [...new Set([...dl.options].map(o => o.value))].filter(v => v && semAcento(v) !== q && (!q || semAcento(v).includes(q))).slice(0, 6) : [];
  if (!ops.length) { sugFechar(); return; }
  if (!SUG || SUG.inp !== inp || !SUG.box.isConnected) {
    sugFechar();
    const box = document.createElement('div');
    box.className = 'sug-box'; box.setAttribute('role', 'listbox');
    // embaixo do campo (ou da linha dele, quando o campo divide a linha com um botão)
    (inp.closest('.conta-l, .pref') || inp).insertAdjacentElement('afterend', box);
    SUG = { inp, box };
  }
  SUG.box.innerHTML = ops.map(v => `<button type="button" class="sug-op" role="option" data-sugv="${esc(v)}">${esc(v)}</button>`).join('');
}
document.addEventListener('focusin', e => { if (e.target.matches && e.target.matches('input[data-sug], textarea[data-sug]')) sugMostrar(e.target); });
document.addEventListener('input', e => { if (e.target.matches && e.target.matches('input[data-sug], textarea[data-sug]')) sugMostrar(e.target); });
// 1.186.0 (o PADROES.md, «Proibido» 5): os campos de número são de texto; o que não é dígito sai ao digitar
document.addEventListener('input', e => { if (e.target.matches && e.target.matches('#hz-anos, #per-atras, #per-frente')) { const d = e.target.value.replace(/\D/g, ''); if (d !== e.target.value) e.target.value = d; } });
document.addEventListener('focusout', e => { if (SUG && e.target === SUG.inp) setTimeout(() => { if (SUG && document.activeElement !== SUG.inp) sugFechar(); }, 120); });
// o toque na sugestão não tira o foco do campo (pointerdown), e o campo recebe o valor como se fosse digitado
document.addEventListener('pointerdown', e => {
  const b = e.target.closest && e.target.closest('.sug-op');
  if (!b || !SUG) return;
  e.preventDefault();
  const inp = SUG.inp;
  inp.value = b.dataset.sugv;
  sugFechar();
  inp.dispatchEvent(new Event('input', { bubbles: true }));
  inp.dispatchEvent(new Event('change', { bubbles: true }));
  sugFechar();
}, true);
// o nível (da conta, do cartão, o próximo) em botões, com o Outro para escrever um que não está na lista; um nível escrito
// antes que não está na lista entra nela
// 1.192.0 (a revisão: com duas pessoas, o Editar banco passava de quatro telas, quase todas de níveis): os níveis seguem em
// botões na janela (o dono, na 1.188.0: "mostrando as opções direto na tela") e cada um é um campo que fecha pelo título,
// como os outros; no Editar banco ele começa fechado, com o escolhido ao lado, e no Novo banco, aberto
const nivelQueFecha = (c, i, k, nome) => `<div class="nivel-c campo dobra-c" data-dobra="nivel:${i}:${k}"${FB.id ? ' data-fechado' : ''}><div class="lbl">${nome}</div>${campoNivel(c, i, k, nome)}</div>`;
function campoNivel(c, i, k, rotulo) {
  const v = String(c[k] || '');
  if ((c._outro || {})[k]) return `<input class="inp" data-fbc="${k}" data-i="${i}" value="${esc(v)}" placeholder="Escreva o nível" autocomplete="off" maxlength="30" aria-label="${rotulo}">`;
  // 1.188.0 (o dono, com o print do Editar banco: "Combobox meio feio, deixa nos padrões mostrando as opções direto na
  // tela"): os níveis em botões, com o Nenhum e o Outro
  const ops = !v || NIVEIS_SUG.includes(v) ? NIVEIS_SUG : [v, ...NIVEIS_SUG];
  const icn = k === 'cartao_nivel' ? 'card' : 'gift';
  const bt = (val, nome, icone) => `<button type="button" class="chip${val === v ? ' on' : ''}" role="radio" aria-checked="${val === v}" data-a="bc-nivel" data-k="${k}" data-i="${i}" data-v="${esc(val)}">${ic(icone, 'ic-s')}${esc(nome)}</button>`;
  return `<div class="chips c2 niveis" role="radiogroup" aria-label="${rotulo}" data-nivel="${k}" data-i="${i}">${bt('', 'Nenhum', 'x')}${ops.map(n => bt(n, n, icn)).join('')}${bt('__outro', 'Outro', 'edit')}</div>`;
}

// um endereço de e-mail (ou um domínio) longo quebra a linha depois do @ e dos pontos, sem sair do botão
const quebraEnd = t => esc(t).replace(/([@.])/g, '$1<wbr>');
let FB = null;
// sobre: aberto por cima de outra janela (o + Banco do Conferir lançamentos), volta para ela ao salvar ou cancelar
// um banco novo: a próxima cor livre e, em Quem tem conta, as pessoas (de início, quem usa o app; no Adicionar e abrir
// outro, as do banco de antes)
function bancoNovo(nome, pessoas) {
  const usadas = S.d.bancos.map(x => x.cor);
  const eu = S.usuario ? S.usuario.split(' ')[0] : (pessoasContas()[0] || '');
  return { id: null, nome: nome || '', cor: CORES_BANCO.find(c => !usadas.includes(c)) || CORES_BANCO[0], obs: '',
    contas: (pessoas && pessoas.length ? pessoas : [eu]).map(p => ({ id: 'k-' + uid(), pessoa: p, cartao: false, fechamento: '', vencimento: '' })) };
}
// 1.165.0: a lista oficial dos bancos (a do servidor, ou a dos comuns até ela chegar), os comuns primeiro
const bancosBr = () => S.bancosBr || BANCOS_BR;
const bancoBrPorCodigo = c => bancosBr().find(b => b.codigo === c) || null;
// pelo nome igual (o amigável ou o oficial); senão o nome de um comum dentro do nome («Inter da Ana»), o mais comprido
function bancoBrPorNome(nome) {
  const n = semAcento(nome).replace(/[^a-z0-9]+/g, ' ').trim(), so = t => semAcento(t).replace(/[^a-z0-9]+/g, ' ').trim();
  if (!n) return null;
  const igual = bancosBr().find(b => so(b.nome) === n || (b.oficial && so(b.oficial) === n));
  if (igual) return igual;
  const dentro = bancosBr().filter(b => b.comum && ` ${n} `.includes(` ${so(b.nome)} `));
  return dentro.sort((a, b) => b.nome.length - a.nome.length)[0] || null;
}
function carregarBancosBr() {
  if (S.bancosBr || S.bancosBrPedido) return;
  S.bancosBrPedido = true;
  api.bancosLista().then(r => {
    const l = (Array.isArray(r && r.bancos) ? r.bancos : []).filter(b => b && /^\d{3}$/.test(b.codigo) && b.nome);
    if (!l.length) return;
    S.bancosBr = [...l.filter(b => b.comum), ...l.filter(b => !b.comum)];
    const dl = document.getElementById('dl-b');
    if (dl) dl.innerHTML = opcoesBancosBr();
  }).catch(() => {}).finally(() => { S.bancosBrPedido = false; });
}
// as sugestões do nome: «Inter · 077» (escolher guarda o código) e os comuns que não têm código (Rico, Viacredi)
function opcoesBancosBr() {
  const l = bancosBr(), nomes = new Set(l.map(b => semAcento(b.nome)));
  return [...l.map(b => `${b.nome} · ${b.codigo}`), ...BANCOS_COMUNS.filter(x => !nomes.has(semAcento(x)))].map(x => `<option value="${esc(x)}">`).join('');
}
const textoCodigoBanco = f => f.codigo ? `Código ${f.codigo}${(bancoBrPorCodigo(f.codigo) || {}).oficial ? ` · ${bancoBrPorCodigo(f.codigo).oficial}` : ''}` : '';
// o nome escrito ou escolhido: «Inter · 077» fica só Inter e guarda o código; um nome da lista também guarda
function bancoNomeDigitado(el) {
  const m = /^(.+) · (\d{3})$/.exec(el.value.trim()), o = m ? bancoBrPorCodigo(m[2]) : bancoBrPorNome(el.value);
  if (m) el.value = m[1];
  FB.nome = el.value;
  if (o) Object.assign(FB, { codigo: o.codigo, ispb: o.ispb || '' }); else { delete FB.codigo; delete FB.ispb; }
  const p = $('.folha .banco-cod');
  if (p) p.textContent = textoCodigoBanco(FB);
}
function abrirBanco(id, nome, sobre) {
  const b = id && S.d.bancos.find(x => x.id === id);
  FB = b ? clone(b) : bancoNovo(nome);
  const o = !b && nome ? bancoBrPorNome(nome) : null;
  if (o) Object.assign(FB, { codigo: o.codigo, ispb: o.ispb || '' });
  carregarBancosBr();
  if (!FB.contas || !FB.contas.length) FB.contas = bancoNovo().contas;
  FB.erro = ''; FB.erroOf = '';
  abrirFolha(() => {
    const n = FB.id ? S.d.investimentos.filter(i => i.banco === FB.id).length : 0;
    return {
      titulo: FB.id ? 'Editar banco' : 'Novo banco',
      corpo: `<div class="campo"><label for="b-nome">Nome</label><input id="b-nome" class="inp${FB.erro ? ' erro' : ''}" data-fb="nome" aria-required="true" value="${esc(FB.nome)}" placeholder="Ex.: o nome do seu banco" data-sug="dl-b" autocomplete="off">
          <datalist id="dl-b">${opcoesBancosBr()}</datalist>${FB.erro ? `<div class="msg-erro">${FB.erro}</div>` : ''}<p class="ajuda banco-cod">${esc(textoCodigoBanco(FB))}</p>${FB.id ? '' : sugestoesBanco()}</div>
        <div class="campo dobra-c" data-dobra="banco-cor"><div class="lbl">Cor<span class="fl-val cor-val" style="--c:${FB.cor}" aria-hidden="true"></span></div>${etiquetasCor(corNaPaleta(FB.cor), 'b-cor', 'Cor do banco')}</div>
        <div class="campo" data-valor="pessoas"><div class="lbl">Quem tem conta neste banco</div>
          ${FB.contas.map((c, i) => `<div class="conta-ed">
            <div class="conta-l"><input class="inp" data-fbc="pessoa" data-i="${i}" value="${esc(c.pessoa || '')}" placeholder="Nome, ex.: Ana" data-sug="dl-pessoas" autocomplete="off" aria-label="Nome da pessoa">
              ${FB.contas.length > 1 ? `<button class="icbtn" data-a="bc-rm" data-i="${i}" tabindex="-1" aria-label="Tirar esta pessoa">${ic('trash', 'ic-s')}</button>` : ''}</div>
            ${abasConta(c, i)}
            ${(c._aba || 'conta') === 'conta' ? `${nivelQueFecha(c, i, 'nivel', 'Nível da conta')}
            ${nivelQueFecha(c, i, 'meta_nivel', 'Próximo nível')}
            <div class="nivel-c campo"><div class="lbl">Investimento pedido</div><div class="pref"><span>R$</span><input inputmode="decimal" data-fbc="meta_valor" data-i="${i}" value="${typeof c.meta_valor === 'number' ? NF0.format(c.meta_valor) : esc(c.meta_valor || '')}" placeholder="0" aria-label="Investimento pedido"></div></div>
            <p class="ajuda nivel-meta" data-meta="${i}">${textoMeta(c, FB.id)}</p>
            ${botaoBenConta(c)}` : ''}
            ${c._aba === 'cartoes' ? `${grupoCartao('debito', `<div class="linha-sw"><div>${tituloLinha('card', 'Tem cartão de débito?')}</div><button class="sw${c.debito !== false ? ' on' : ''}" data-a="bc-debito" data-i="${i}" aria-label="Tem cartão de débito"></button></div>`)}
            ${grupoCartao('credito', `<div class="linha-sw"><div>${tituloLinha('card', 'Tem cartão de crédito?')}</div><button class="sw${c.cartao ? ' on' : ''}" data-a="bc-cartao" data-i="${i}" aria-label="Tem cartão de crédito"></button></div>`,
            c.cartao ? `<div class="duo"><div><div class="lbl">Fecha dia</div><div class="pref"><input inputmode="numeric" data-fbc="fechamento" data-i="${i}" aria-label="Fecha dia" value="${c.fechamento || ''}" placeholder="3"></div></div>
              <div><div class="lbl">Vence dia</div><div class="pref"><input inputmode="numeric" data-fbc="vencimento" data-i="${i}" aria-label="Vence dia" value="${c.vencimento || ''}" placeholder="10"></div></div></div>
            ${FB.id ? '<p class="ajuda">Mudar o dia vale para as compras em aberto. As já pagas ficam na fatura delas.</p>' : ''}
            ${nivelQueFecha(c, i, 'cartao_nivel', 'Nível do cartão')}
            <div class="duo nivel-l"><div><div class="lbl">Limite</div><div class="pref"><span>R$</span><input inputmode="decimal" data-fbc="limite" data-i="${i}" value="${typeof c.limite === 'number' ? NF0.format(c.limite) : esc(c.limite || '')}" placeholder="0" aria-label="Limite do cartão"></div></div></div>
            <p class="ajuda limite-disp" data-lim="${i}">${textoLimite(c)}</p>
            <div class="linha-sw"><div>${tituloLinha('users', 'Tem cartão adicional?')}</div><button class="sw${(c.adicionais || []).length ? ' on' : ''}" data-a="bc-adic" data-i="${i}" aria-label="Tem cartão adicional"></button></div>
            ${(c.adicionais || []).length ? subOpcoes(`${c.adicionais.map((a, j) => `<div class="adic-item"><div class="duo nivel-l adic"><div><div class="lbl">Para quem</div><input class="inp" data-fba="pessoa" data-i="${i}" data-j="${j}" value="${esc(a.pessoa || '')}" placeholder="Nome, ex.: Beto" data-sug="dl-pessoas" autocomplete="off" aria-label="Para quem é o adicional"></div>
              <div><div class="lbl">Limite</div><div class="adic-l"><div class="pref${a.mesmo_limite ? ' ro' : ''}"><span>R$</span><input inputmode="decimal" data-fba="limite" data-i="${i}" data-j="${j}" value="${a.mesmo_limite ? (numDinheiro(c.limite) > 0 ? NF0.format(numDinheiro(c.limite)) : '') : typeof a.limite === 'number' ? NF0.format(a.limite) : esc(a.limite || '')}" placeholder="${a.mesmo_limite ? 'o do principal' : '0'}"${a.mesmo_limite ? ' readonly aria-readonly="true"' : ''} aria-label="Limite do adicional"></div>
                <button class="icbtn" data-a="bc-adic-rm" data-i="${i}" data-j="${j}" tabindex="-1" aria-label="Tirar este adicional">${ic('trash', 'ic-s')}</button></div></div></div>
            <div class="linha-sw adic-mesmo"><div>${tituloLinha('card', 'Mesmo limite do principal')}</div><button class="sw${a.mesmo_limite ? ' on' : ''}" data-a="bc-adic-mesmo" data-i="${i}" data-j="${j}" aria-label="Mesmo limite do cartão principal"></button></div></div>`).join('')}
            <button class="chip add adic-add" data-a="bc-adic-add" data-i="${i}">${ic('plus', 'ic-s')}Outro adicional</button>`) : ''}` : '')}` : ''}
            ${c._aba === 'global' ? `${campoGlobal(c, i, 'debito_global', 'Tem cartão de débito global?')}
            ${campoGlobal(c, i, 'credito_global', 'Tem cartão de crédito global?')}` : ''}
          </div>`).join('')}
          <button class="chip add" data-a="bc-add">${ic('plus', 'ic-s')}Outra pessoa</button>
          <datalist id="dl-pessoas">${pessoasContas().map(p => `<option value="${esc(p)}">`).join('')}</datalist></div>
        <div class="campo dobra-c" data-dobra="banco-obs"><div class="lbl">Observação${(FB.obs || '').trim() ? `<span class="fl-val">· ${esc(FB.obs.trim().split('\n')[0])}</span>` : ''}</div>
          <textarea id="b-obs" class="inp grow" rows="1" data-fb="obs" placeholder="Agência, conta, gerente…" autocomplete="off" aria-label="Observação">${esc(FB.obs || '')}</textarea></div>
        ${iaOn() ? `<div class="campo dobra-c" data-dobra="banco-ofertas"><div class="lbl">Página de ofertas${(FB.ofertas || '').trim() ? `<span class="fl-val">· ${esc(dominioUrl(FB.ofertas.trim()))}</span>` : ''}</div>
          <input id="b-ofertas" class="inp${FB.erroOf ? ' erro' : ''}" data-fb="ofertas" aria-label="Página de ofertas" type="url" inputmode="url" autocomplete="off" autocapitalize="off" spellcheck="false" value="${esc(FB.ofertas || '')}"
            placeholder="${paginaPronta(FB.nome) ? 'Automática: ' + esc(dominioUrl(paginaPronta(FB.nome))) : 'https://…'}">
          ${FB.erroOf ? `<div class="msg-erro">${FB.erroOf}</div>` : '<p class="ajuda">As taxas desta página entram nas Oportunidades.</p>'}</div>` : ''}
        ${n ? `<p style="color:var(--muted);margin:0">${plural(n, 'investimento usa', 'investimentos usam')} este banco.</p>` : ''}`,
      pe: `${FB.id ? lixeiraPe('b-excluir') : ''}${FB.id || sobre ? '' : botaoOutro('b-salvar')}<button class="btn pri" data-a="b-salvar">${FB.id ? `${ic('check')}Salvar` : `${ic('plus')}Adicionar`}</button>`,
    };
  }, null, sobre);
}
// o banco cadastrado do Conferir lançamentos: as linhas sem conta vão para ele (no cartão, se a IA viu compra no cartão)
function usarBancoNaRevisao(b) {
  const s = IAS;
  if (!s || !s.itens) return;
  for (const it of s.itens) {
    if (it.conta) continue;
    const doBanco = bancoPorNome(it.banco)?.id === b.id;
    const c = contaDoBanco(b, doBanco ? it.cartao : s.cartaoMaioria);
    if (!c) continue;
    it.conta = c.id;
    it.noCartao = !it.desconsiderado && !!c.cartao && (doBanco ? it.cartao === true : s.cartaoMaioria && it.cartao !== false);
  }
  const c = contaDoBanco(b, s.cartaoMaioria);
  if (c) Object.assign(s, { conta: c.id, cartao: s.cartaoMaioria && !!c.cartao });
  s.bancoNovo = '';
}
// o limite do cartão: o que está usado são as compras ainda não pagas nele (também as parcelas que ainda vêm), menos os
// estornos; o resto está disponível (como no app do banco, aproximado pelo que foi lançado aqui)
function limiteUsado(contaId, d = S.d) {
  return Math.max(0, d.lancamentos.filter(l => l.conta === contaId && l.cartao && !l.pago && !l.pulado && !l.ajuste)
    .reduce((s, l) => s + (l.tipo === 'receita' ? -1 : 1) * (+l.valor || 0), 0));
}
function textoLimite(c) {
  const lim = numDinheiro(c.limite) || 0;
  if (!(lim > 0)) return '';
  const usado = limiteUsado(c.id), livre = lim - usado;
  return usado > 0 ? `Usado ${brl(usado, 0)}; ${livre >= 0 ? `disponível ${brl(livre, 0)}` : `passou ${brl(-livre, 0)} do limite`}.` : `Disponível ${brl(lim, 0)}.`;
}
// "Você tem R$ 60 mil aqui; o Black pede R$ 100 mil. Faltam R$ 40 mil." (no formulário, enquanto digita)
function textoMeta(c, bancoId) {
  const pede = numDinheiro(c.meta_valor) || 0;
  if (!bancoId || !c.meta_nivel || !(pede > 0)) return bancoId ? `Você tem ${brl(investidoNaConta(c, bancoId), 0)} investidos aqui.` : '';
  const tem = investidoNaConta(c, bancoId), falta = pede - tem;
  return `Você tem ${brl(tem, 0)} aqui; o ${esc(c.meta_nivel)} pede ${brl(pede, 0)}. ${falta > 0 ? `Faltam ${brl(falta, 0)}.` : 'Já dá.'}`;
}
function salvarBanco(eOutro) {
  const nome = (FB.nome || '').trim();
  if (!nome) { FB.erro = 'Dê um nome ao banco.'; pintarFolha(); return; }
  if (S.d.bancos.some(b => b.id !== FB.id && b.nome.toLowerCase() === nome.toLowerCase())) { FB.erro = 'Já existe um banco com esse nome.'; pintarFolha(); return; }
  // a página de ofertas do banco (o endereço sem o https:// ganha o https://)
  let ofertas = String(FB.ofertas || '').trim();
  if (ofertas && !/^[a-z]+:/i.test(ofertas) && /^(www\.)?[a-z0-9-]+(\.[a-z0-9-]+)+(\/\S*)?$/i.test(ofertas)) ofertas = 'https://' + ofertas;
  FB.erroOf = ofertas && !(URL_OFERTAS.test(ofertas) && ofertas.length <= 400) ? 'Use o endereço da página, começando com https://' : '';
  if (FB.erroOf) { pintarFolha(); return; }
  const dia = (v, p) => Math.min(31, Math.max(1, parseInt(v, 10) || p));
  const b = { id: FB.id || 'b-' + uid(), nome, cor: FB.cor, obs: (FB.obs || '').trim(),
    contas: FB.contas.map(c => {
      const k = { id: c.id, pessoa: (c.pessoa || '').trim(), cartao: !!c.cartao, fechamento: dia(c.fechamento, 1), vencimento: dia(c.vencimento, 10) };
      if (c.debito === false) k.debito = false; // sem cartão de débito (de começo, tem: como antes da 1.57.0)
      for (const g of ['debito_global', 'credito_global']) if (MOEDAS_GLOBAL.some(([v]) => v === c[g])) k[g] = c[g];
      // 1.74.2: o adicional do crédito global e para quem é; 1.77.0: o do débito global também
      for (const g of ['debito_global', 'credito_global']) {
        if (k[g] && c[g + '_adicional']) k[g + '_adicional'] = true;
        if (k[g + '_adicional'] && String(c[g + '_para'] || '').trim()) k[g + '_para'] = String(c[g + '_para']).trim().slice(0, 30);
      }
      const txt = x => String(x || '').trim().slice(0, 30);
      if (txt(c.nivel)) k.nivel = txt(c.nivel);
      if (k.cartao && txt(c.cartao_nivel)) k.cartao_nivel = txt(c.cartao_nivel);
      const lim = Math.round((numDinheiro(c.limite) || 0) * 100) / 100;
      if (k.cartao && lim > 0) k.limite = lim;
      const adic = k.cartao ? (c.adicionais || []).map(a => {
        const x = { id: a.id || 'a-' + uid(), pessoa: String(a.pessoa || '').trim().slice(0, 40) };
        const la = Math.round((numDinheiro(a.limite) || 0) * 100) / 100;
        if (a.mesmo_limite) x.mesmo_limite = true;  // 1.74.3: divide o limite do cartão principal
        else if (la > 0) x.limite = la;
        return x;
      }).filter(a => a.pessoa) : [];
      if (adic.length) k.adicionais = adic;
      const pede = Math.round((numDinheiro(c.meta_valor) || 0) * 100) / 100;
      if (txt(c.meta_nivel) && pede > 0) Object.assign(k, { meta_nivel: txt(c.meta_nivel), meta_valor: pede });
      return k;
    }) };
  if (ofertas) b.ofertas = ofertas;
  if (/^\d{3}$/.test(FB.codigo || '')) { b.codigo = FB.codigo; if (/^\d{8}$/.test(FB.ispb || '')) b.ispb = FB.ispb; }  // 1.165.0
  const naRevisao = !FB.id && PILHA.length && PILHA[PILHA.length - 1].montar === montarIA && IAS;
  const outro = !FB.id && !naRevisao && !!eOutro;
  persistir(d => { const k = d.bancos.findIndex(x => x.id === b.id); if (k >= 0) d.bancos[k] = b; else d.bancos.push(b); }, FB.id ? 'Banco salvo' : outro ? ADICIONADO : 'Banco cadastrado')
    .then(ok => {
      if (!ok) return;
      if (outro) {  // 1.163.0: o próximo com as mesmas pessoas
        FB = Object.assign(bancoNovo('', b.contas.map(c => c.pessoa).filter(Boolean)), { erro: '', erroOf: '' });
        depoisDoOutro('#b-nome');
      } else if (naRevisao) { usarBancoNaRevisao(b); fecharFolha(false, true); } else fecharFolha();
      if (S.oport !== undefined) carregarOport();  // um banco novo ou outra página: as ofertas dele
    });
}

/* ------------------------------------------------------------------ Mais: um menu, como no InventarIA */
// Mais abre um menu: cada função tem a sua linha e a sua tela (Bancos, Caixa, Invest), o Relatório de patrimônio abre
// direto, depois Configurações, com as abas Integrações, Dados, Aparência e Opções, e Sobre por último.
// A tela aberta fica em S.ui.maisTela ('' é o menu); a aba de Configurações, em S.ui.maisAba.
const MAIS_TELAS = { bancos: 'Bancos', caixa: 'Fixos', categorias: 'Categorias', invest: 'Índices e oportunidades', beneficios: 'Benefícios', graficos: 'Gráficos', relatorio: 'Relatório', config: 'Configurações', sobre: 'Sobre' };
const CONFIG_ABAS = [
  ['integracoes', 'Integrações', 'blocks'], ['dados', 'Dados', 'archive'], ['aparencia', 'Aparência', 'palette'], ['opcoes', 'Opções', 'toggle-right'],
];
const maisTela = () => S.ui.tab === 'mais' && Object.keys(MAIS_TELAS).includes(S.ui.maisTela) ? S.ui.maisTela : '';
const maisAba = () => CONFIG_ABAS.some(([k]) => k === S.ui.maisAba) ? S.ui.maisAba : 'integracoes';
const iaOn = () => S.d.ajustes.ia !== false;
// cabeçalho de seção: o ícone num quadradinho no tom da cor do app e o título grande
// the header of a card: an icon tile (like the CronologIA and the ResolvIA), the title and, on the right, a number
const rotIc = (icone, tom = '') => `<span class="rot-ic ${tom}" aria-hidden="true">${ic(icone)}</span>`;
const maisCab = (icone, titulo, aside = '', extra = '') => `<div class="mais-head"><span class="mais-ic" aria-hidden="true">${ic(icone)}</span>${aside ? `<div class="mais-t"><h2>${titulo}</h2><b class="mais-aside">${aside}</b></div>` : `<h2>${titulo}</h2>`}${extra}</div>`;
// 1.157.0 (o dono: "o abrir tudo daqui também deve ficar no titulo na direita… padrão que vale para todos os apps que já tem o
// abrir tudo dentro de um card"): o Abrir tudo do que está dentro de um cartão vai no título dele, à direita, antes da seta
const dobrarRot = (cabecas, escopo) => `<button type="button" class="dobrar-tudo dt-rot" data-cabecas="${cabecas}" data-escopo="${escopo}" data-min="1" hidden></button>`;
const maisLead = t => `<p class="painel-lead">${t}</p>`;
const chave = (k, on, rotulo, acao = 'ajuste', fora = false) => `<button class="sw${on ? ' on' : ''}" data-a="${acao}" data-k="${k}" role="switch" aria-checked="${on}" aria-label="${esc(rotulo)}"${fora ? ' disabled' : ''}></button>`;
const DESLIGADAS_PADRAO = new Set(['dicas_aviso', 'email', 'email_aviso', 'correria', 'op_aviso', 'hora_on', 'en_aviso', 'ben_auto', 'hora_aviso']);
// 1.71.0 (padrão da família): toda linha com título tem um ícone pequeno antes dele
const ICONE_LINHA = { 'ias-guardar': 'lock', 'iac-futuras': 'card', ia: 'ia', email: 'mail', op_aviso: 'send', en_aviso: 'send', sensores: 'activity', cor_dia: 'calendar', dicas: 'percent',
  prever_dia: 'fluxo', corrigir: 'refresh', dicas_auto: 'clock', dicas_aviso: 'send', email_aviso: 'send', oportunidades: 'target', bens: 'sofa', correria: 'zap', integracao: 'calendar-days', hora_on: 'clock', ben_auto: 'ia', hora_aviso: 'send', backup_auto: 'calendar-clock' };
const tituloLinha = (icone, titulo) => `<b>${ic(icone, 'ic-s')}${titulo}</b>`;
// 1.192.0: o título de um campo é um só em toda tela (PADROES.md: 14 px, peso 500, na cor secundária, com o ícone de 18 px);
// o tituloLinha, claro e forte, é o nome de uma linha com a chave. Com o id, é o <label> do campo
const rotuloCampo = (icone, titulo, id) => id ? `<label for="${id}">${ic(icone, 'ic-s')}${titulo}</label>` : `<div class="lbl">${ic(icone, 'ic-s')}${titulo}</div>`;
const linhaChave = (k, on, titulo, texto, acao, fora) => `<div class="linha-sw"><div>${tituloLinha(ICONE_LINHA[k] || 'toggle-right', titulo)}<span>${texto}</span></div>${chave(k, on, titulo, acao, fora)}</div>`;
const TAG_SW = 'M8 0h20a2 2 0 0 1 2 2v16a2 2 0 0 1-2 2H8L0 13V7z', FURO_SW = 'M9.7 10a2.7 2.7 0 1 0-5.4 0a2.7 2.7 0 1 0 5.4 0z';
// 1.192.0: a escolha de uma cor é uma só (a do app, na Aparência, a da categoria e a do banco): as 12 etiquetas com o nome
// embaixo, a escolhida com o contorno e o ✓ (antes, nas janelas, eram bolinhas sem o nome)
const etiquetasCor = (atual, acao, rotulo) => `<div class="tag-cores" role="radiogroup" aria-label="${rotulo}">${CORES_APP.map(([n, hex]) =>
  `<button type="button" class="tsw${atual === hex ? ' on' : ''}" role="radio" aria-checked="${atual === hex}" style="--a:${hex}" data-a="${acao}" data-v="${hex}">
    <svg viewBox="-5 -5 40 30" aria-hidden="true"><path class="sw-ring" d="${TAG_SW}"/><path class="sw-gap" d="${TAG_SW}"/><path class="sw-fill" d="${TAG_SW}${FURO_SW}"/><path class="sw-check" d="m14.6 10.3 3.2 3.2 6.5-6.9"/></svg>
    <span>${n}</span></button>`).join('')}</div>`;
// a etiqueta marcada: a da cor que vale agora (com a Cor do dia, a do dia)
function corAppAtual() {
  const [r, g, b] = rgbHex(corDoApp().toUpperCase());
  let melhor = null, dist = 1e9;
  for (const [, hex] of CORES_APP) { const [r2, g2, b2] = rgbHex(hex); const dd = Math.abs(r - r2) + Math.abs(g - g2) + Math.abs(b - b2); if (dd < dist) { dist = dd; melhor = hex; } }
  return dist <= 24 ? melhor : null;
}

/* 1.110.0 (o PADROES.md, «Busca rápida»; o dono: "busca rápida de uma config, vale para todos os apps"; "busca rápida de
   memórias cadastradas"; "deixar o buscar igual os outros apps, direto num campo em cima"): o campo fica sempre no alto e
   filtra enquanto se escreve, sem acento nem maiúscula; o X limpa. Nas Configurações, com algo escrito, os cartões de todas
   as abas. BUSCA: o que está escrito em cada busca (config, mem). */
const BUSCA = {};
const dobraTxt = t => String(t == null ? '' : t).normalize('NFD').replace(/[\u0300-\u036f]/g, '').toLowerCase().replace(/\s+/g, ' ').trim();
// 1.193.1: as palavras em qualquer ordem («chave casa» acha «Chave da casa»), como nos outros apps; txt e q já sem acento nem maiúscula
const temTudo = (txt, q) => q.split(' ').every(p => txt.includes(p));
const temBusca = k => !!dobraTxt(BUSCA[k]);
// 1.113.1 (o dono: "Deixa o abrir e o fechar ao lado da busca"): lado, o que vai na mesma linha, à direita do campo.
// 1.119.0 (o PADROES.md, «Toda busca igual»; o dono: "o padrão pode ser sempre procurar, não precisa ser procurar XXXXX"):
// dentro, só «Procurar»; o ph é o nome para o leitor de tela («Procurar na memória»)
const campoBusca = (k, ph, lado = '') => {
  const campo = `<div class="busca busca-rapida">${ic('search', 'ic-s')}<input type="search" data-ui="busca-${k}" data-busca="${k}" value="${esc(BUSCA[k] || '')}" placeholder="Procurar" autocomplete="off" enterkeyhint="search" aria-label="${esc(ph)}"><kbd aria-hidden="true">/</kbd>
    <button class="icbtn mini" data-a="busca-x" data-v="${k}" aria-label="Limpar a busca"${BUSCA[k] ? '' : ' hidden'}>${ic('x', 'ic-s')}</button></div>`;
  return `${lado ? `<div class="busca-linha">${campo}${lado}</div>` : campo}
  <div class="vazio busca-nada" data-busca-nada="${k}" hidden>${nadaAchado(`data-a="busca-x" data-v="${k}"`)}</div>`;
};
// esconde o que não casa sem desenhar de novo (o teclado não fecha)
function aplicarBuscas() {
  for (const inp of document.querySelectorAll('#app input[data-busca]')) {
    const k = inp.dataset.busca, q = dobraTxt(BUSCA[k]);
    const x = inp.parentNode.querySelector('[data-a="busca-x"]');
    if (x) x.hidden = !BUSCA[k];
    if (k.startsWith('mais-')) {
      const algum = buscaNasLinhas(q);
      const nada = document.querySelector(`#app [data-busca-nada="${k}"]`);
      if (nada) nada.hidden = !q || algum;
      continue;
    }
    const alvos = k === 'config' ? [...document.querySelectorAll('#app .mais-painel.abas > section.card, #app .mais-painel.config-tudo > section.card')]
      : k === 'mem' ? [...document.querySelectorAll('#memoria-ia .mem-lista > .senha-l')] : [];
    let algum = false;
    for (const a of alvos) { const ok = !q || temTudo(dobraTxt(a.textContent), q); a.hidden = !ok; if (ok) algum = true; }
    const nada = document.querySelector(`#app [data-busca-nada="${k}"]`);
    if (nada) nada.hidden = !q || algum;
  }
  if (maisTela() === 'config') mosaicoG();  // o cartão que a busca deixou sozinho, na largura toda
}
document.addEventListener('input', ev => {
  const inp = ev.target.closest && ev.target.closest('#app input[data-busca]');
  if (!inp) return;
  const k = inp.dataset.busca, antes = temBusca(k);
  BUSCA[k] = inp.value;
  // nas Configurações, o primeiro caractere (e o campo vazio de novo) troca a aba pelos cartões de todas
  if (k === 'config' && antes !== temBusca(k)) render(); else aplicarBuscas();
});
// 1.111.2 (o dono: "Coloca a versão e objetivo e não coisas técnicas"): o nome, a versão e o que o app é (a linha do Sobre), só embaixo do menu Mais
// 1.171.0 (o dono: "O nome resolvia lá embaixo deve ficar com ia colorido igual o correria, vale para todos os apps")
const maisPe = () => `<p class="foot"><b>Gerenc<span class="ia">IA</span></b><br>${DEMO ? 'Prévia' : `v${VERSAO}`} · Finanças da casa: caixa, cartões e investimentos.</p>`;
function telaMais() {
  const tela = maisTela();
  if (!tela) return menuMais();
  const d = S.d;
  let status = ['', `GerencIA ${VERSAO}`], corpo;
  if (tela === 'bancos') {
    const cs = d.bancos.flatMap(b => b.contas || []);
    status = ['', d.bancos.length ? `${plural(d.bancos.length, 'banco', 'bancos')} · ${plural(cs.length, 'conta', 'contas')} · ${plural(cs.filter(c => c.cartao).length, 'cartão', 'cartões')}` : 'Nenhum banco'];
    // 1.165.1 (o dono, com o print do computador: «em telas grandes deixar em duas colunas»): o .g-duas do CSS, também nos
    // Fixos («mesma coisa aqui») e nos Benefícios («a aba de beneficios também»)
    corpo = `<div class="mais-painel g-duas">${maisBancos()}</div>`;
  } else if (tela === 'caixa') {
    const n = fixosAtivos().length;
    status = ['', n ? plural(n, 'fixo', 'fixos') : 'Nenhum fixo'];
    corpo = `<div class="mais-painel g-duas g-linhas">${maisCaixa()}</div>`;  // 1.174.0: cada cartão na sua linha
  } else if (tela === 'categorias') {  // 1.157.0 (o dono: "CATEGORIAS DEVE estar em aba exclusiva")
    status = ['', plural(d.categorias.length, 'categoria', 'categorias')];
    corpo = `<div class="mais-painel">${cardCategorias()}</div>`;
  } else if (tela === 'invest') {
    status = syncInfo();
    corpo = `<div class="mais-painel">${maisInvest()}</div>`;
  } else if (tela === 'beneficios') {
    const n = d.beneficios.length;
    status = ['', n ? plural(n, 'benefício', 'benefícios') : 'Nenhum benefício'];
    // 1.188.0 (o dono, com o print do computador: "deixe cada um em uma linha e os beneficios deixa em 2 colunas para melhor
    // aproveitamento"): os Benefícios Gerais e os de Cartões cada um na sua linha, os grupos de dentro em duas colunas
    corpo = `<div class="mais-painel g-duas g-linhas">${maisBeneficios()}</div>`;
  } else if (tela === 'graficos') {  // 1.159.0
    return telaGraficos();
  } else if (tela === 'relatorio') { // 1.120.0: o relatório é uma tela do app; 1.130.3: com o título, como as outras, e o
    // ‹ Mais só no celular (no computador ele vem da barra lateral, não do Mais)
    // 1.145.0 (o dono: "deixa o relatório como está, e a parte do relatório de beneficios deve ficar dentro do relatório…
    // separado por aba"): o de patrimônio e o de benefícios e oportunidades são as duas abas da mesma tela
    return `${cabecalho(MAIS_TELAS.relatorio, '', false, 'lateral')}${abasRelatorio()}${relAba() === 'ob' ? telaRelatorioOB() : relAba() === 'graficos' ? telaRelatorioGraf() : telaRelatorio()}`;
  } else if (tela === 'sobre') { // a versão já está em "Este app": sem a linha embaixo do título nem o rodapé
    return `${cabecalho('Sobre', '', false, true)}<div class="mais-painel sb-pagina">${maisSobre()}</div>`;
  } else {
    const aba = maisAba();
    if (aba === 'integracoes') status = !iaOn() ? ['manual', 'IA desligada'] : DEMO ? ['', 'IA simulada na prévia'] : !S.ia ? (FALTA.has('ia') ? ['erro', FALTA.get('ia').texto] : ['manual', 'Verificando a IA…']) : S.ia.pronta ? ['', 'IA pronta'] : ['erro', S.ia.motivo || 'IA não está pronta'];
    const fns = { integracoes: maisIntegracoes, dados: maisDados, aparencia: maisAparencia, opcoes: maisOpcoes };
    // 1.112.0 (o dono: "Em todas as telas de configurações, algum atalho para expandir e retrair TUDO"): o botão do
    // dobrartudo.js (o mesmo em todos os apps), à direita, na linha da busca (1.113.1)
    const busca = campoBusca('config', 'Procurar',
      '<button type="button" class="dobrar-tudo" data-cabecas=".card > .mais-head, .card > .rot" data-escopo=".mais-painel" data-todas hidden></button>');
    if (temBusca('config') || S.cfgTodas) return `${cabecalho(MAIS_TELAS[tela], '', status, true)}${busca}<div class="mais-painel config-tudo g-pares">${CONFIG_ABAS.map(([k]) => fns[k]()).join('')}</div>`;
    const painel = fns[aba]();
    corpo = `${busca}${abasHtml(CONFIG_ABAS, aba, 'mais-aba', 'Seções de Configurações', 'cfg')}
      <div class="mais-painel abas g-pares" role="tabpanel" aria-label="${CONFIG_ABAS.find(([k]) => k === aba)[1]}">${painel}</div>`;
  }
  // 1.127.0 (o dono: "na aba invest: opção de procurar e de abrir tudo/fechar tudo, aba caixa a mesma coisa, aba bancos a
  // mesma coisa"; nos Benefícios também): o campo no alto, com o Abrir tudo à direita; procura nas linhas dos cartões
  if (BUSCA_MAIS[tela]) corpo = campoBusca('mais-' + tela, BUSCA_MAIS[tela],
    '<button type="button" class="dobrar-tudo" data-cabecas=".card > .mais-head" data-escopo=".mais-painel" hidden></button>') + corpo;
  return `${cabecalho(MAIS_TELAS[tela], '', status, true)}${corpo}`;
}
const BUSCA_MAIS = { bancos: 'Procurar nos bancos', caixa: 'Procurar nos fixos', categorias: 'Procurar nas categorias', invest: 'Procurar nos índices, oportunidades e dicas', beneficios: 'Procurar nos benefícios' };
// o que a busca de uma tela do Mais esconde: a linha que não casa; o grupo e o cartão sem nenhuma (o título do cartão casando,
// o cartão fica inteiro)
const RESULTADOS = '.banco-row, .ben-row, .idx-row, .ass-row, .op, .chip[data-a="categoria"], .chip[data-a="banco-sug"]';  // 1.192.0: a seta para baixo do Procurar anda por elas
const LINHAS_BUSCA = '.banco-row, .ben-row, .idx-row, .ass-row, .op, .bens-tx, .chip[data-a="categoria"], .chip[data-a="banco-sug"], .linha-sw';
function buscaNasLinhas(q) {
  let algum = false;
  for (const l of document.querySelectorAll('#app .mais-painel')) { l.setAttribute('data-resultados', ''); for (const x of l.querySelectorAll(RESULTADOS)) x.setAttribute('data-resultado', ''); }
  for (const card of document.querySelectorAll('#app .mais-painel > section.card')) {
    const cab = card.querySelector(':scope > .mais-head');
    const inteiro = !q || (cab && temTudo(dobraTxt(cab.textContent), q));
    let tem = inteiro;
    for (const l of card.querySelectorAll(LINHAS_BUSCA)) { const ok = inteiro || temTudo(dobraTxt(l.textContent), q); l.hidden = !ok; if (ok) tem = true; }
    for (const gr of card.querySelectorAll('.ben-grupo, .op-grupo, .chips, .recolhido')) gr.hidden = !inteiro && !gr.querySelector(`${LINHAS_BUSCA.split(', ').map(x => x + ':not([hidden])').join(', ')}`);
    card.hidden = !tem;
    if (tem) algum = true;
  }
  return algum;
}

/* --------- o menu: uma linha por função (o ícone no quadradinho dos títulos das seções), Configurações e Sobre por último */
function menuMais() {
  const linhas = [
    ['bancos', 'bank', 'Bancos', 'Quem tem conta e os cartões.'],
    // 1.145.0 (o dono, com o Caixa da barra lateral e o do Mais: "o caixa está duplicado ali"): os ajustes do Caixa têm o nome deles
    // 1.157.0 (o dono, com o print de Fixos e categorias: "aqui vai virar só fixos"; "CATEGORIAS DEVE estar em aba exclusiva")
    ['caixa', 'repeat', 'Fixos', 'Os gastos e recebimentos de todo mês.'],
    ['categorias', 'tag', 'Categorias', 'O nome e a cor de cada categoria.'],
    // 1.192.0: o nome do que há na tela (Invest é a aba dos seus investimentos)
    ['invest', 'trend', MAIS_TELAS.invest, 'O CDI e a Selic, onde investir e como economizar.'],
    ['beneficios', 'gift', 'Benefícios', 'Salas VIP, créditos e vantagens dos seus planos e cartões.'],
    ['graficos', 'chart-column', 'Gráficos', 'Fluxo de caixa, gastos e patrimônio.'],
    ['relatorio', 'clipboard-list', 'Relatório', 'Patrimônio, benefícios e oportunidades, em PDF.'],
    ['config', 'sliders', 'Configurações', 'Integrações, dados, aparência e opções.'],
    ['sobre', 'info', 'Sobre', 'CorrerIA Code, os apps e o GitHub.'],
  ];
  return `${cabecalho('Mais', '', false)}
    <nav aria-label="Mais"><ul class="menu-list">${linhas.map(([k, i, t, s]) => `<li${k === 'relatorio' || k === 'graficos' ? ' class="na-lateral"' : ''}><button class="menu-row" data-a="mais-tela" data-v="${k}">
      <span class="mais-ic" aria-hidden="true">${ic(i)}</span><span class="mb"><b>${t}</b><span>${s}</span></span>${ic('chev', 'chev')}</button></li>`).join('')}</ul></nav>
    ${maisPe()}`;
}

/* --------- Sobre: quem faz os apps (CorrerIA Code), os apps da família, cada um com a sua linha e o link para o
   GitHub, e Meu GitHub. A mesma página nos apps da família (como no about.js do CronologIA): só muda qual é "Este app". */
const GITHUB = 'https://github.com/diegozapella63';
// os apps, na ordem: [nome, repositório, ícone, a linha sobre ele]
const PRODUTOS = [
  ['CronologIA', 'cronologia-ha', 'calendar-days', 'Agenda da família, remédios, rotinas e placar.'],
  ['ResolvIA', 'resolvia-ha', 'list-checks', 'Listas de tarefas com prazos, pontos e repetição.'],
  ['GerencIA', 'gerencia-ha', 'wallet', 'Finanças da casa: caixa, cartões e investimentos.'],
  ['InventarIA', 'inventario-ha', 'package', 'Inventário da casa: cômodos, itens e valores.'],
  ['EconomIA', 'economia-ha', 'receipt', 'Lista de compras com o melhor preço perto de casa.'],
  ['MemorIA', 'memoria-ha', 'book-open', 'Cadernos de anotação que abrem na hora certa.'],
  ['OdisseIA', 'odisseia', 'clapperboard', 'Filmes, séries, jogos e livros da casa.'],
  ['CorrerIA', 'correria-ha', 'chat', 'Pergunte e peça a qualquer app, na Conversa ou no WhatsApp.'],
];
// "GerencIA" com o "IA" na cor de destaque, numa peça só (o nome não quebra)
const marcaNome = n => `<span class="sb-wm">${n.slice(0, -2)}<span>${n.slice(-2)}</span></span>`;
const linkFora = (href, corpo, cls) => `<a class="${cls}" href="${href}" target="_blank" rel="noopener">${corpo}</a>`;
/* 1.199.0 (o dono, com as notas da versão dentro do app: "importante… isso vale para todos os apps?"): o Novidades da versão, logo
   abaixo do cartão da CorrerIA Code: o que o CHANGELOG.md diz da que está rodando (o novidades.py) e, numa linha que dobra, das cinco
   de antes. A tela pede quando abre o Sobre e guarda; sem versões, sem o cartão. Sem conexão, pede de novo na volta */
function carregarNovidades() {
  if (S.novidades) return;
  S.novidades = [];
  const doSobre = () => { if (maisTela() === 'sobre') render(); };
  api.novidades().then(r => { S.novidades = r.versoes || []; if (S.novidades.length) doSobre(); }, e => {
    if (e.semRede) quandoVoltar('novidades', () => { S.novidades = null; doSobre(); }); else S.novidades = null;
  });
}
// «**Nome**: o que mudou», com o nome em negrito; um ** sem par sai como veio
const negrito = t => { const p = esc(t).split('**'); return p.length % 2 ? p.map((x, i) => (i % 2 ? `<b>${x}</b>` : x)).join('') : esc(t); };
const versaoNova = v => `<h3 class="nov-v">Versão ${esc(v.versao)}</h3><ul class="nov-l">${v.itens.map(t => `<li>${negrito(t)}</li>`).join('')}</ul>`;
function cardNovidades() {
  carregarNovidades();
  const [esta, ...antes] = S.novidades || [], ab = !!S.novAntes;
  return !esta ? '' : `<section class="card" id="novidades">${maisCab('megaphone', 'Novidades da versão')}${versaoNova(esta)}${!antes.length ? '' : `<div class="agrupar nov-antes${ab ? '' : ' fechado'}">
      <button type="button" class="agrupar-l" id="nov-antes" tabindex="-1" data-a="nov-antes" aria-expanded="${ab}">${ic('archive-restore', 'ic-s')}<span>Versões anteriores</span></button>
      ${ab ? `<div class="nov-velhas">${antes.map(versaoNova).join('')}</div>` : ''}</div>`}</section>`;
}
function maisSobre() {
  const app = r => r === 'gerencia-ha';
  return `<div class="dobrar-linha"><button type="button" class="dobrar-tudo" data-cabecas=".card > .mais-head" data-escopo=".sb-pagina" data-min="1" hidden></button></div>
    <div class="sobre-topo">
      <span class="sb-raio" aria-hidden="true">${ic('zap')}</span>
      <h2 class="sb-nome">Correr<span>IA</span> Code</h2>
      <p class="sb-oque">desenvolvimento de softwares</p>
      <p class="sb-lema">Feito na correria, rodado pela IA.</p>
    </div>
    ${cardNovidades()}
    <section class="card" id="por-que">${maisCab('hourglass', 'Por que CorrerIA?')}
      <p class="sb-txt">Porque eu sou um programador sem tempo: vivo na correria. Então eu uso a IA para rodar tudo isso aqui. Ela escreve, testa e publica; eu dou as ideias e reclamo dos botões tortos.</p></section>
    <section class="card" id="os-apps">${maisCab('layers', 'Os apps')}
      <ul class="sb-apps" aria-label="Os apps">${PRODUTOS.map(([n, repo, i, linha]) => `<li>${linkFora(`${GITHUB}/${repo}`,
        `<span class="mais-ic" aria-hidden="true">${ic(i)}</span><span class="mb"><b>${marcaNome(n)}${app(repo) ? `<em class="sb-aqui">Este app · v${VERSAO}</em>` : ''}</b><span>${linha}</span></span>${ic('external-link', 'sb-ext')}`,
        `sb-app${app(repo) ? ' aqui' : ''}`)}</li>`).join('')}</ul></section>
    ${linkFora(GITHUB, `${ic('external-link', 'ic-s')}Meu GitHub`, 'btn pri larga sb-github')}`;
}

/* --------- Bancos */
function maisBancos() {
  const d = S.d;
  // a tela já se chama Bancos: o quadro vai sem título, como as telas de uma coisa só do InventarIA
  let h = `<section class="card" id="bancos">${maisCab('bank', 'Bancos')}${maisLead('Quem tem conta em cada banco e os cartões, com fechamento e vencimento.')}`;
  // 1.141.1 (o dono: "essas infos são desnecessárias aqui, só deixa o nome do banco e pronto, menos é mais"): o resto fica no Editar banco
  for (const b of d.bancos)
    h += `<button class="banco-row" data-a="banco" data-id="${b.id}"><span class="ini" style="--c:${corOk(b.cor) || '#B5B9C2'}">${esc((b.nome || '?').slice(0, 1).toUpperCase())}</span>
      <div class="op-t"><b>${esc(b.nome)}</b></div>${ic('chev', 'chev')}</button>`;
  // 1.111.1 (o dono: "O + da barra também cria nessas telas. Tiro de todas?" "Sim"): o Novo banco só sem nenhum banco
  if (!d.bancos.length) h += `<button class="btn nova larga pe-banco" data-a="banco">${ic('plus')}Novo banco</button>`;
  // 1.174.0 (o dono, com o print do Toque para cadastrar: "essa opção aqui deve aparecer no adicionar e não aqui direto"):
  // os bancos sugeridos saíram daqui; ficam no Novo banco, embaixo do Nome (sugestoesBanco)
  return h + `</section>`;
}
// os bancos comuns que ainda não estão cadastrados: um toque põe o nome (e o código) no Novo banco
function sugestoesBanco() {
  const tem = n => S.d.bancos.some(b => semAcento(b.nome || '') === semAcento(n));
  const sug = BANCOS_COMUNS.filter(n => !tem(n)).slice(0, 10);
  return sug.length ? `<div class="chips banco-sug" role="group" aria-label="Bancos comuns">${sug.map(n => { const on = semAcento(FB.nome || '') === semAcento(n);
    return `<button type="button" class="chip${on ? ' on' : ''}" aria-pressed="${on}" data-a="b-sug" data-v="${esc(n)}">${ic('bank', 'ic-s')}${esc(n)}</button>`; }).join('')}</div>` : '';
}

/* --------- Caixa: fixos, categorias e dicas */
function maisCaixa() {
  return cardFixos() || `<section class="card" id="fixos">${maisCab('repeat', 'Fixos')}${maisLead('Ao lançar, escolha Repetir: Todo mês, Todo ano ou Outro.')}
    <button class="btn nova larga" data-a="fixo-novo">${ic('plus')}Novo fixo</button></section>`;
}

/* --------- Invest: índices de mercado */
function maisInvest() {
  const I = S.d.indices;
  const quando = I.atualizado_em ? new Date(I.atualizado_em) : null;
  const st = I.erro ? ['erro', `${esc(I.erro)}. Usando os últimos valores.`]
    : I.fonte === 'manual' ? ['manual', `Valores digitados à mão${quando ? ' em ' + fData(quando) : ''}.`]
      : I.fonte === 'bcb' && quando ? ['', `Atualizado pelo Banco Central em ${fData(quando)} às ${quando.toLocaleTimeString('pt-BR', { hour: '2-digit', minute: '2-digit' })}.`]
        : ['manual', 'Valores de outubro de 2026. Toque em Atualizar agora.'];
  return `<section class="card" id="indices">${maisCab('trend', 'Índices de mercado')}
    ${maisLead('Toque num valor para mudar à mão.')}
    ${[['cdi', 'CDI', 'Taxa DI, ao ano'], ['selic', 'Selic', 'Meta do Copom, ao ano'], ['ipca', 'IPCA', 'Inflação dos últimos 12 meses'], ['tr', 'TR', 'Taxa referencial, ao mês (poupança)']].map(([k, n, s]) =>
      `<button class="idx-row" data-a="indice" data-v="${k}"><div><b>${n}</b><span>${s}</span></div><span class="vl">${pct(+I[k] || 0)}%</span>${ic('chev', 'chev')}</button>`).join('')}
    <div class="status ${st[0]}">${st[1]}</div>
    <button class="btn out pe-status" data-a="indices-atualizar">${ic('refresh')}Atualizar agora</button></section>${cardOportunidades()}${cardDicasMais()}`;
}
// perda de valor por ano, por categoria: vale para os bens do InventarIA e para os investimentos do tipo Bens (de terceiros, um carro…);
// 1.140.0 (o dono: "isso é config, manda lá para config"): em Configurações › Opções, depois de Investimentos
function cardPerdaBens() {
  const catsInv = i => i.partes && i.partes.length ? i.partes.map(p => p.categoria) : [i.categoria_bem || 'outros'];
  const usadas = new Set([...S.d.investimentos.filter(i => i.tipo === 'bens').flatMap(catsInv),
    ...(bensOn() ? S.bens.categorias.map(c => c.id) : [])]);
  if (!usadas.size) return '';
  const valor = k => S.d.investimentos.filter(i => i.tipo === 'bens').reduce((a, i) => a + (i.partes && i.partes.length
      ? partesHoje(i).filter(p => p.categoria === k).reduce((x, p) => x + p.v, 0) : (i.categoria_bem || 'outros') === k ? valorHoje(i) : 0), 0)
    + (bensOn() ? (S.bens.categorias.find(c => c.id === k)?.hoje || 0) : 0);
  const cats = [...usadas].sort((a, b) => valor(b) - valor(a));
  // cada categoria perde ou valoriza (um imóvel, por exemplo) uma % por ano; gravado com sinal: negativa é valorizar
  const dir = (k, v, t) => { const on = v < 0 ? t < 0 : t >= 0; return `<button type="button" class="${on ? 'on' : ''}" data-a="bens-dir" data-k="${esc(k)}" data-v="${v}" aria-pressed="${on}">${ic(v < 0 ? 'trend' : 'minus', 'ic-s')}${v < 0 ? 'Valoriza' : 'Perde'}</button>`; };
  return `<section class="card" id="perda-bens">${maisCab('sofa', 'Valor dos bens por ano')}
    ${maisLead('Quanto cada categoria perde ou valoriza por ano.')}
    <div class="bens-taxas">${cats.map(k => { const t = taxaBem(k), n = esc(nomeCatBem(k)); return `<div class="bens-tx"><span>${n}<small>${brl(valor(k), 0)}</small></span>
      <span class="bens-ctl"><span class="seg tx-dir" role="group" aria-label="${n}: perde ou valoriza">${dir(k, 1, t)}${dir(k, -1, t)}</span>
      <span class="pref mini"><input data-bens-taxa="${esc(k)}" inputmode="decimal" value="${String(Math.abs(t)).replace('.', ',')}" aria-label="${t < 0 ? 'Valorização' : 'Perda'} por ano de ${n}, em %"><span>%</span></span></span></div>`; }).join('')}</div></section>`;
}
/* --------- Oportunidades de investimento: as taxas do Tesouro Direto e as ofertas das páginas escolhidas (lidas pela IA
   no servidor), comparadas com o alvo de cada família e com os seus investimentos. A conta é a mesma do calc.py
   (equivalente, passa_alvo e comparar_meus); o aviso no celular fica em Mais › Configurações › Opções. */
const GRUPO_IDX = { cdi_pct: 'pos', cdi_mais: 'pos', selic_mais: 'pos', poupanca: 'pos', pre: 'pre', ipca_mais: 'ipca' };
const ALVO_GRUPO = { pos: 'op_cdi', pre: 'op_pre', ipca: 'op_ipca' };
const GRUPOS_OP = [['pos', 'Pós-fixado'], ['pre', 'Prefixado'], ['ipca', 'IPCA+']];
const r2 = v => Math.round(v * 100) / 100;
// o rendimento como o de um CDB, na unidade da família (pos: % do CDI; pre: % ao ano; ipca: IPCA + %); isento de IR: a
// taxa que um CDB precisaria ter para render o mesmo depois do IR do prazo até o vencimento (sem vencimento, 15%)
function equivalente(x, I = S.d.indices, h = hoje()) {
  const grupo = GRUPO_IDX[x.indexador];
  if (!grupo) return null;
  let bruta = taxaAnual(x, I);
  if (x.isento) { const v = pData(x.vencimento); bruta = bruta / (1 - aliquota('reg', v ? diasEntre(h, v) : 9999)); }
  const cdi = (+I.cdi || 0) / 100, ipca = (+I.ipca || 0) / 100;
  const valor = grupo === 'pos' ? (cdi > 0 ? bruta / cdi * 100 : 0) : grupo === 'pre' ? bruta * 100 : ((1 + bruta) / (1 + ipca) - 1) * 100;
  return { grupo, valor: r2(valor) };
}
const alvoDe = (grupo, aj = S.d.ajustes) => { const v = aj[ALVO_GRUPO[grupo]]; return typeof v === 'number' ? v : null; };
// vale o aviso? 'alvo': chega ao alvo da família; sem alvo, 'meus': rende mais que o melhor dos seus da família; '': não
function passaAlvo(x, aj = S.d.ajustes, I = S.d.indices, h = hoje(), invs = S.d.investimentos) {
  const eq = equivalente(x, I, h);
  if (!eq) return '';
  const alvo = alvoDe(eq.grupo, aj);
  if (alvo != null) return eq.valor >= alvo - 1e-9 ? 'alvo' : '';
  const m = compararMeus(x, invs, I, h);
  return m && eq.valor > m.melhor.valor + 1e-9 ? 'meus' : '';
}
// perto dos seus investimentos da mesma família (os seus, não os de terceiros): {n, abaixo, melhor: {nome, valor}} ou null
function compararMeus(x, invs = S.d.investimentos, I = S.d.indices, h = hoje()) {
  const eq = equivalente(x, I, h);
  if (!eq) return null;
  const meus = [];
  for (const i of invs || []) {
    if (i.titular === 'terceiros' || !((+i.valor || 0) > 0)) continue;
    const e = equivalente(Object.assign({}, i, { isento: tipoDe(i.tipo).ir === 'isento' }), I, h);
    if (e && e.grupo === eq.grupo) meus.push([e.valor, i.nome || '']);
  }
  if (!meus.length) return null;
  const melhor = meus.reduce((a, m) => m[0] > a[0] ? m : a);
  return { n: meus.length, abaixo: meus.filter(m => m[0] < eq.valor - 1e-9).length, melhor: { nome: melhor[1], valor: melhor[0] } };
}
// a taxa anual (decimal) de um valor na unidade da família, e quanto valor rende em 1 ano sem o IR de um CDB de 1 ano
// (anual_do_grupo e rende_um_ano no calc.py)
const anualGrupo = (grupo, v, I = S.d.indices) => { const cdi = (+I.cdi || 0) / 100, ipca = (+I.ipca || 0) / 100; return grupo === 'pos' ? v / 100 * cdi : grupo === 'pre' ? v / 100 : (1 + ipca) * (1 + v / 100) - 1; };
const rendeUmAno = (grupo, v, valor, I = S.d.indices) => r2((+valor || 0) * anualGrupo(grupo, v, I) * (1 - aliquota('reg', 365)));
// como o banco escreve (taxa_txt e valor_txt no oportunidades.py)
// casas = 0: inteiro quando dá, senão uma casa (113,9% do CDI)
const numOp = (v, casas = 2) => casas === 0 ? (Math.abs(v - Math.round(v)) < 0.05 ? String(Math.round(v)) : v.toFixed(1).replace('.', ',')) : v.toFixed(casas).replace('.', ',');
function taxaOp(x) {
  const t = +x.taxa || 0;
  return { selic_mais: t > 0.004 ? `Selic + ${numOp(t)}%` : 'Selic', pre: `${numOp(t)}% ao ano`, ipca_mais: `IPCA + ${numOp(t)}%`,
    cdi_pct: `${numOp(t, 0)}% do CDI`, cdi_mais: `CDI + ${numOp(t)}%` }[x.indexador] || '';
}
const valorOp = (grupo, v) => ({ pos: `${numOp(v, 0)}% do CDI`, pre: `${numOp(v)}% ao ano`, ipca: `IPCA + ${numOp(v)}%` }[grupo] || '');
let oportPedido = null, oportTimer = null, OP_TODAS = false;
function carregarOport(forcar) {
  if (oportPedido && forcar === undefined) return oportPedido;
  oportPedido = (forcar === undefined ? api.oportunidades() : api.oportConferir(forcar)).then(r => {
    S.oport = r;
    clearTimeout(oportTimer);
    if (r.conferindo) oportTimer = setTimeout(() => carregarOport(), 2500);
    if (!FOLHA && maisTela() === 'invest') render();
  }).catch(e => naoConferiu('oport', e, forcar, carregarOport))
    .finally(() => { oportPedido = null; });
  return oportPedido;
}
// 1.141.0: o que a busca na internet achou, em palavras (ok: quantas de cada banco, na linha)
const ST_BUSCA = { sem_ofertas: 'Nenhuma oferta achada.', nao_confere: 'As taxas achadas não bateram com as páginas.',
  sem_busca: 'A IA Para pesquisar na internet não busca na web: escolha outra em Configurações › Integrações.', erro_ia: 'A IA não respondeu.', sem_ia: 'Sem IA no Home Assistant.' };
const ST_PAGINA = { ok: '', sem_ofertas: 'nenhuma oferta', nao_confere: 'as taxas não bateram', sem_acesso: 'a página não abriu',
  erro_ia: 'a IA não respondeu', sem_ia: 'sem IA no Home Assistant', ia_desligada: 'IA desligada', pendente: 'falta ler' };
// as ofertas vêm dos bancos cadastrados: a página pronta do banco, achada pelo nome, ou a Página de ofertas dele
// (igual ao oportunidades.py: PAGINAS_BANCOS, pagina_pronta e paginas_dos_bancos)
const PAGINAS_BANCOS = [
  ['Mercado Pago', ['mercado pago', 'mercadopago'], 'https://www.mercadopago.com.br/cofrinhos'],
  ['Nubank', ['nubank', 'nu', 'nu pagamentos', 'nu bank'], 'https://nubank.com.br/nu/caixinhas'],
  ['PagBank', ['pagbank', 'pag bank', 'pagseguro', 'pag seguro'], 'https://pagbank.com.br/cdb'],
  ['Inter', ['inter'], 'https://inter.co/pra-voce/investimentos/meu-porquinho/'],
];
const URL_OFERTAS = /^https?:\/\/[^\s/$.?#][^\s]*$/i;
function paginaPronta(nome) {
  const n = semAcento(nome).replace(/[^a-z0-9]+/g, ' ').trim().replace(/^banco /, '');
  const x = PAGINAS_BANCOS.find(([, nomes]) => nomes.some(a => n === a || n.startsWith(a + ' ')));
  return x ? x[2] : '';
}
function paginasDosBancos(d = S.d) {
  const paginas = [], sem = [], vistas = new Set();
  for (const b of d.bancos || []) {
    const nome = String(b.nome || '').trim();
    if (!nome) continue;
    const proprio = String(b.ofertas || '').trim(), url = URL_OFERTAS.test(proprio) && proprio.length <= 400 ? proprio : paginaPronta(nome);
    if (!url) sem.push({ id: b.id, nome });
    else if (!vistas.has(url) && paginas.length < 10) { vistas.add(url); paginas.push({ banco: nome, url }); }
  }
  return { paginas, sem };
}
const dominioUrl = url => String(url || '').replace(/^https?:\/\/(www\.)?/i, '').split(/[/?#]/)[0];
function linhaOport(x) {
  const eq = equivalente(x), passa = passaAlvo(x), m = compararMeus(x);
  // 1.141.0: a da busca na internet diz o banco e onde foi vista, com a data
  const sub = [x.origem === 'tesouro' ? 'Tesouro Direto' : x.origem === 'busca' ? `${x.banco} · vista em ${x.fonte}${x.data ? ', ' + fData(pData(x.data)) : ''}` : x.fonte, x.vencimento ? `vence ${fData(pData(x.vencimento))}` : '',
    x.origem !== 'tesouro' && x.liquidez === 'diaria' ? 'liquidez diária' : '', x.condicao || ''].filter(Boolean).join(' · ');
  const extra = x.isento ? `como CDB de ${eq.grupo === 'pos' ? numOp(eq.valor, 0) + '%' : valorOp(eq.grupo, eq.valor)}` : ['selic_mais', 'cdi_mais'].includes(x.indexador) ? valorOp('pos', eq.valor) : '';
  const meus = !m ? '' : m.abaixo === m.n ? (m.n === 1 ? 'Mais que o seu' : `Mais que os seus ${m.n}`) : !m.abaixo ? (m.n === 1 ? 'Menos que o seu' : 'Menos que os seus')
    : `Mais que ${m.abaixo} dos seus ${m.n}`;
  // quanto o valor da simulação rende em 1 ano aqui, perto do seu melhor; e a meta de nível no banco da oferta
  const valor = +S.d.ajustes.op_simular || 10000, ganho = rendeUmAno(eq.grupo, eq.valor, valor), dif = m ? ganho - rendeUmAno(eq.grupo, m.melhor.valor, valor) : 0;
  // o rendimento em destaque (o foco da linha), na largura toda; embaixo, a diferença para o seu melhor
  const ganhoH = `<div class="op-ganho"><b>+${esc(brl(ganho, 0))}</b><span>em 1 ano com ${esc(brlCurto(valor))}</span>${m && Math.abs(dif) >= 1
    ? `<span class="op-dif${dif > 0 ? ' mais' : ''}">${esc(brl(Math.abs(dif), 0))} ${dif > 0 ? 'a mais' : 'a menos'} que o seu melhor</span>` : ''}</div>`;
  const b = x.origem === 'pagina' ? bancoPorNome(x.emissor) : x.origem === 'busca' ? bancoPorNome(x.banco) : null;
  const meta = b && (b.contas || []).map(c => metaNivel(c, b.id)).find(z => z && z.falta > 0);
  return `<div class="op-row${passa ? ' passa' : ''}"><div class="op-t"><b>${esc(x.nome)}</b><span>${esc(sub)}</span>${meus && !m ? `<span class="op-meus">${meus}</span>` : ''}</div>
    <div class="op-v"><b>${esc(taxaOp(x))}</b>${extra ? `<small>${esc(extra)}</small>` : ''}${passa ? `<em class="op-tag">${ic('check', 'ic-s')}${passa === 'meus' ? 'Melhor que os seus' : 'No alvo'}</em>` : ''}</div>
    ${ganhoH}${meta ? `<div class="op-nivel">${ic('trend', 'ic-s')}Faltam ${esc(brlCurto(meta.falta))} para o ${esc(meta.nome)} no ${esc(b.nome)}</div>` : ''}</div>`;
}
function inputAlvo(grupo) {
  const k = ALVO_GRUPO[grupo], v = alvoDe(grupo), val = v == null ? '' : String(v).replace('.', ',');
  const inp = `<input id="op-alvo-${k}" data-op-alvo="${k}" inputmode="decimal" value="${val}" placeholder="—" aria-label="Alvo ${GRUPOS_OP.find(g => g[0] === grupo)[1]}">`;
  // o X tira o alvo (o dono: um X para limpar o campo), só com um alvo salvo
  const x = val ? `<button type="button" class="op-alvo-x" tabindex="-1" data-a="op-alvo-limpar" data-k="${k}" aria-label="Tirar o alvo">${ic('x', 'ic-s')}</button>` : '';
  return `<span class="op-alvo"><label class="op-alvo-t" for="op-alvo-${k}">Alvo</label><span class="pref mini">${grupo === 'ipca' ? `<span>IPCA +</span>${inp}<span>%</span>` : `${inp}<span>${grupo === 'pos' ? '% do CDI' : '% ao ano'}</span>`}${x}</span></span>`;
}
function cardOportunidades() {
  if (!oportOn()) return '';  // 1.167.0: desligadas (Configurações › Opções › Oportunidades), somem do Invest e da busca
  const O = S.oport;
  if (O === undefined && !FALTA.has('oport')) carregarOport();
  const ops = O ? [...(O.titulos || []), ...(iaOn() ? O.ofertas || [] : [])] : [];
  let h = `<section class="card" id="oportunidades">${maisCab('target', 'Oportunidades', '', dobrarRot('.op-grupo .op-grupo-h', '#oportunidades'))}
    ${maisLead(`Taxas de hoje do ${site('https://www.tesourodireto.com.br/', 'Tesouro Direto')}${iaOn() ? ' e dos seus bancos' : ''}, perto do seu alvo e dos seus investimentos. Sem alvo, vale o que render mais que os seus.`)}`;
  if (!O && FALTA.has('oport')) return h + faltaCartao('oport') + '</section>';
  h += `
    <label class="op-sim"><span>Simular com</span><span class="pref mini larga"><span>R$</span><input data-op-simular inputmode="decimal" value="${NF0.format(+S.d.ajustes.op_simular || 10000)}" aria-label="Valor da simulação, em reais"></span></label>`;
  let escondidas = 0;
  // os grupos fecham pelo título, e o Abrir tudo e o Fechar tudo no título do cartão (o aparelho lembra)
  const fechados = new Set(store.get('op-grupos', []));
  for (const [g, nome] of GRUPOS_OP) {
    const lista = ops.map(x => [x, equivalente(x)]).filter(([, e]) => e && e.grupo === g).sort((a, b) => b[1].valor - a[1].valor || a[0].nome.localeCompare(b[0].nome)).map(([x]) => x);
    const off = fechados.has(g), mostrar = off ? [] : OP_TODAS ? lista : lista.slice(0, 3);
    escondidas += off ? 0 : lista.length - mostrar.length;
    h += `<div class="op-grupo${off ? ' fechado' : ''}" data-grupo="${g}"><div class="op-grupo-cab"><button type="button" class="op-grupo-h" tabindex="-1" data-a="op-grupo" data-v="${g}" aria-expanded="${!off}">${ic({ pos: 'percent', pre: 'calendar', ipca: 'trend' }[g], 'ic ic-s')}<b>${nome}</b><span>${plural(lista.length, 'oferta', 'ofertas')}</span></button>${inputAlvo(g)}</div>${mostrar.map(linhaOport).join('')}</div>`;
  }
  if (escondidas || OP_TODAS) h += `<button class="link op-todas" data-a="op-todas">${ic('chev', 'ic-s')}${OP_TODAS ? 'Ver menos' : `Ver mais ${escondidas}`}</button>`;
  const T = (O && O.tesouro) || {}, quando = T.em ? new Date(T.em) : null;
  const st = !O ? 'Buscando as taxas do Tesouro Direto…' : T.erro ? `${T.erro}${T.dia ? ` Taxas de ${fData(pData(T.dia))}.` : ''}`
    : O.conferindo && !quando ? 'Buscando as taxas do Tesouro Direto…' : !quando ? 'Ainda sem as taxas do Tesouro Direto.'
      : T.dia && T.dia !== iso(hoje()) ? `Tesouro Direto: taxas de ${fData(pData(T.dia))}.` : `Tesouro Direto: taxas de hoje, às ${quando.toLocaleTimeString('pt-BR', { hour: '2-digit', minute: '2-digit' })}.`;
  // 1.131.1 (o dono: "coloca o icone de verde se conseguiu atualizar, igual a parte de indices de mercado"): a bolinha
  // verde com as taxas de hoje, cinza buscando ou com as de outro dia, e o alerta no erro
  const tdOk = !T.erro && quando && (!T.dia || T.dia === iso(hoje()));
  h += `<p class="dica-quando td-st${T.erro ? ' erro' : tdOk ? ' ok' : ''}">${T.erro ? ic('alert', 'ic ic-s') : '<span class="pt" aria-hidden="true"></span>'}<span>${esc(st)}</span></p>`;
  if (iaOn()) {
    // as ofertas dos bancos cadastrados (Mais › Bancos): quantas cada um tem; o banco sem página abre o formulário dele
    const { paginas, sem } = paginasDosBancos(), lidas = (O && O.paginas) || [];
    const st = p => { const l = lidas.find(x => x.url === p.url) || { status: 'pendente', ofertas: 0 };
      return l.status === 'ok' ? plural(l.ofertas, 'oferta', 'ofertas') : l.status === 'pendente' && O && O.conferindo ? 'lendo…' : ST_PAGINA[l.status] || ''; };
    if (paginas.length) h += `<p class="dica-quando op-bancos">${ic('bank', 'ic ic-s')}<span>Ofertas dos seus bancos: ${paginas.map(p => `${esc(p.banco)} (${esc(st(p))})`).join(', ')}.</span></p>`;
    // 1.141.0 (o dono: "se você encontra aqui, pq não encontra dentro do APP?"): o banco sem página, ou com uma que não
    // abre ou não mostra as taxas, vai para a busca na internet (pela IA Para pesquisar na internet); o nome abre o banco
    const B = O && O.busca, nomeBanco = n => { const b = (S.d.bancos || []).find(x => String(x.nome || '').trim() === n);
      return b ? `<button class="link-in" data-a="banco" data-id="${esc(b.id)}">${esc(n)}</button>` : esc(n); };
    if (B && (B.bancos || []).length) {
      const por = x => B.status === 'ok' ? ` (${x.ofertas ? plural(x.ofertas, 'oferta', 'ofertas') : 'nenhuma oferta'})` : '';
      const geral = B.status === 'pendente' ? (O.conferindo ? ' Buscando…' : '') : ST_BUSCA[B.status] ? ' ' + ST_BUSCA[B.status] : '';
      h += `<p class="dica-quando op-busca${B.status === 'sem_busca' || B.status === 'erro_ia' ? ' erro' : ''}">${ic('search', 'ic ic-s')}<span>Pela busca na internet: ${B.bancos.map(x => nomeBanco(x.banco) + por(x)).join(', ')}.${esc(geral)}</span></p>`;
    } else if (sem.length) h += `<p class="dica-quando op-sem">${ic('bank', 'ic ic-s')}<span>Sem página de ofertas: ${sem.map(b => `<button class="link-in" data-a="banco" data-id="${esc(b.id)}">${esc(b.nome)}</button>`).join(', ')}.</span></p>`;
    if (!paginas.length && !sem.length) h += `<p class="dica-quando op-bancos">${ic('bank', 'ic ic-s')}<span>As ofertas vêm dos seus bancos (Mais › Bancos).</span></p>`;
  }
  if (O && O.conferindo) h += progConf(O.progresso);
  h += `<button class="btn out" data-a="op-conferir"${O && O.conferindo ? ' disabled' : ''}>${ic('refresh')}${O && O.conferindo ? 'Conferindo…' : 'Conferir agora'}</button>`;
  return h + '</section>';
}
// o aviso no celular (como o aviso de prazos do ResolvIA): o horário, Testar ao lado e quem recebe
function opcoesOport() {
  const a = S.d.ajustes, on = oportOn(), aviso = on && a.op_aviso === true;
  let h = `<section class="card" id="op-oport">${maisCab('target', 'Oportunidades')}
    ${maisLead(`Avisa quando um investimento chega ao alvo ou, sem alvo, rende mais que os seus${iaOn() ? ', e as assinaturas em promoção' : ''}. Os alvos ficam em <button class="link-in" data-a="tab" data-v="mais" data-ancora="oportunidades">Mais › Índices e oportunidades</button>.`)}
    ${linhaChave('oportunidades', on, 'Buscar as oportunidades', `As taxas do Tesouro Direto${iaOn() ? ', as ofertas dos seus bancos e as assinaturas em promoção' : ''}, com o app aberto em Mais › Índices e oportunidades e no horário do aviso.`)}
    ${on ? linhaChave('op_aviso', aviso, 'Avisar no celular', aviso && (a.op_dias || 1) > 1 ? `As oportunidades que passam, a cada ${a.op_dias} dias, no horário.` : 'As oportunidades que passam, no horário.') : ''}`;
  if (aviso) {
    const quem = quemRecebe('op_para', false), P = S.avisoPessoas, eu = P && P.pessoas ? P.pessoas.find(p => p.eu) : null;
    const porque = !P || !P.pessoas ? '' : !eu ? 'Sua conta não está ligada a uma pessoa no Home Assistant (Configurações › Pessoas).' : !eu.celular ? 'Nenhum celular ligado a você no Home Assistant.' : '';
    // o horário numa caixa de seleção do app (de meia em meia hora), sem o AM/PM do relógio do celular
    const hora = a.op_hora || '10:00', horas = Array.from({ length: 48 }, (_, k) => `${String(k >> 1).padStart(2, '0')}:${k % 2 ? '30' : '00'}`);
    if (!horas.includes(hora)) horas.push(hora), horas.sort();
    h += subOpcoes(`<div class="op-hora-l campo"><div><label for="op-hora">${ic('clock', 'ic-s')}Horário</label><select id="op-hora" class="inp" data-op-hora>${horas.map(x => `<option value="${x}"${x === hora ? ' selected' : ''}>${x}</option>`).join('')}</select></div>
      <div><label for="op-dias">${ic('repeat', 'ic-s')}A cada</label><span class="pref mini larga op-dias"><input id="op-dias" data-op-dias inputmode="numeric" value="${a.op_dias || 1}" aria-label="Avisar a cada quantos dias"><span>${(a.op_dias || 1) > 1 ? 'dias' : 'dia'}</span></span></div></div>${quem}
      <button class="btn out op-testar" data-a="op-testar"${eu && eu.celular ? '' : ' disabled'}>${ic('send')}Testar no meu celular</button>${porque ? `<p class="nota op-porque">${esc(porque)}</p>` : ''}`);
  }
  return h + '</section>';
}
// 1.164.0 (o dono: "Onde configuro a busca automática a cada x tempo e para quem vai os novos benefícios via notificação?"):
// o Procurar sozinho dos benefícios, como o aviso das oportunidades: o Horário, o A cada, Quem recebe e o Testar
const BEN_DIAS = [[7, '7 dias'], [15, '15 dias'], [30, '30 dias']];
function opcoesBen() {
  if (!iaOn()) return '';
  const a = S.d.ajustes, on = a.ben_auto === true, dias = numeroOutro(a.ben_dias, 'dias') || 30;
  let h = `<section class="card" id="op-ben">${maisCab('gift', 'Benefícios')}
    ${maisLead('A IA procura o que cada cartão, conta e fixo dá. O que for novo fica em Mais › Benefícios para conferir.')}
    ${linhaChave('ben_auto', on, 'Procurar sozinho', on ? `${maiuscula(diasTxt(dias))}, a IA procura benefícios novos e avisa quem você escolheu.` : 'De tempos em tempos, a IA procura benefícios novos e avisa no celular.')}`;
  if (on) {
    const hora = a.ben_hora || '10:00', horas = Array.from({ length: 48 }, (_, k) => `${String(k >> 1).padStart(2, '0')}:${k % 2 ? '30' : '00'}`);
    if (!horas.includes(hora)) horas.push(hora), horas.sort();
    h += subOpcoes(`<div class="campo"><label for="ben-hora">${ic('clock', 'ic-s')}Horário</label><select id="ben-hora" class="inp" data-ben-hora>${horas.map(x => `<option value="${x}"${x === hora ? ' selected' : ''}>${x}</option>`).join('')}</select></div>
      <div class="campo ben-dias">${rotuloCampo('repeat', 'A cada')}${escolhaDias('ben_dias', 'ben-dias', BEN_DIAS, dias, 'Procurar a cada')}</div>
      ${quemRecebe('ben_para', true, 'beneficios')}`);
  }
  return h + '</section>';
}
const linhaChaveIdx = I => `<div class="linha-sw idx-sw"><div>${tituloLinha('refresh', 'Atualizar sozinho')}<span>O CDI, a Selic, o IPCA e a TR ficam sempre em dia.</span></div>
  <button class="sw${I.auto ? ' on' : ''}" data-a="indices-auto" role="switch" aria-checked="${!!I.auto}" aria-label="Atualizar sozinho"></button></div>`;

/* --------- Benefícios: o que você ganha por pagar um plano (um fixo) ou ter uma conta ou um cartão (Mais › Bancos):
   salas VIP (quantidade), créditos (saldo) ou vantagens. Cada um renova todo mês, todo ano, de tantos em tantos dias ou meses
   (1.192.0) ou não renova; Usei desconta. As contas são as do calc.py (passo_beneficio, renova_txt, ciclo_beneficio e origem_beneficio). */
function passoBeneficio(b) {  // ['meses', 1], ['dias', 15]…; vazio, no que não renova
  if (b.renova === 'mes' || b.renova === 'ano') return ['meses', b.renova === 'mes' ? 1 : 12];
  const n = ['dias', 'meses'].includes(b.renova) && numeroOutro(b.cada, b.renova);
  return n ? [b.renova, n] : [];
}
const renovaTxt = b => { const [un, n] = passoBeneficio(b); return !n ? '' : un === 'dias' ? diasTxt(n) : cadaTxt(n); };
const somaDias = (d, n) => { const x = new Date(d); x.setDate(x.getDate() + n); return x; };
function maisMesesD(d, n) { const m = d.getMonth() + n, a = d.getFullYear() + Math.floor(m / 12), mm = ((m % 12) + 12) % 12; const ult = new Date(a, mm + 1, 0).getDate(); return new Date(a, mm, Math.min(d.getDate(), ult)); }
function cicloBeneficio(b, h = hoje()) {
  const ancora = pData(b.desde) || h, [un, passo] = passoBeneficio(b);
  let inicio = ancora, fim = null;
  if (un === 'dias') { inicio = somaDias(ancora, Math.max(0, Math.floor(diasEntre(ancora, h) / passo)) * passo); fim = somaDias(inicio, passo); }
  else if (passo) { let k = 0; while (maisMesesD(ancora, (k + 1) * passo) <= h) k++; inicio = maisMesesD(ancora, k * passo); fim = maisMesesD(ancora, (k + 1) * passo); }
  let usado = 0;
  for (const u of b.usos || []) { const d = pData(u && u.data); if (d && d >= inicio && (!fim || d < fim)) usado += +u.qtd || 0; }
  const validade = pData(b.validade), ates = [fim ? somaDias(fim, -1) : null, validade].filter(Boolean);
  const ate = ates.length ? ates.reduce((a, x) => (x < a ? x : a)) : null, conta = ['contagem', 'saldo'].includes(b.tipo);
  return { inicio: iso(inicio), fim: fim ? iso(fim) : null, usado: r2(usado), restante: conta ? r2(Math.max(0, (+b.total || 0) - usado)) : null,
    ate: ate ? iso(ate) : null, vencido: !!(validade && validade < h) };
}
// a origem pelo nome escrito, na prévia (a regra do beneficios.origem_pelo_nome do servidor): o fixo mais comprido; senão o
// banco, com a conta da pessoa citada ou a primeira
function simOrigem(texto) {
  const nrm = x => ' ' + semAcento(x).replace(/[^a-z0-9]+/g, ' ').trim() + ' ', t = nrm(texto);
  const fx = fixosBen('').filter(([, n]) => nrm(n).length >= 6 && t.includes(nrm(n))).sort((a, b) => b[1].length - a[1].length)[0];
  if (fx) return fx[0];
  let ach = null;
  for (const b of S.d.bancos) {
    const n = nrm(b.nome).replace(/^ banco /, ' '), ks = (b.contas || []).filter(k => k.id);
    if (n.length >= 5 && ks.length && t.includes(n) && (!ach || n.length > ach[0].length)) ach = [n, ks];
  }
  if (!ach) return '';
  return 'conta:' + (ach[1].find(k => k.pessoa && t.includes(nrm(k.pessoa))) || ach[1][0]).id;
}
function origemBeneficio(b, d = S.d) {
  const o = String(b.origem || '');
  if (o.startsWith('fixo:')) {
    const r = d.recorrencias.find(x => x.id === o.slice(5));
    if (!r) return { tipo: 'fixo', nome: 'Fixo apagado', ativa: false };
    return { tipo: 'fixo', nome: r.descricao || 'Fixo', ativa: aindaVale(r, ymHoje()) };
  }
  if (o.startsWith('conta:')) {
    for (const bc of d.bancos) for (const c of bc.contas || []) if (c.id === o.slice(6)) {
      return { tipo: 'conta', nome: (bc.nome || 'Banco') + (c.pessoa ? ' · ' + c.pessoa : '') + (c.cartao && c.cartao_nivel ? ' · ' + c.cartao_nivel : c.nivel ? ' · ' + c.nivel : ''), ativa: true };
    }
    return { tipo: 'conta', nome: 'Conta apagada', ativa: false };
  }
  return { tipo: '', nome: '', ativa: true };
}
/* Milhas (1.63.0): um benefício do tipo milhas é um programa de milhas ou pontos de uma pessoa: o saldo (do print
   ou digitado, em saldo_em; os resgates depois dele descontam), as que vencem, o nível e o próximo (quanto pede, quanto
   tem), o cartão que acumula (origem) e, lidos da página oficial, as vantagens do nível, a tabela de resgate e como
   trocar. A mesma conta do calc.py (milhas_de, metas_milhas). */
function milhasDe(b, h = hoje()) {
  const desde = pData(b.saldo_em);
  let resgatado = 0;
  for (const u of b.usos || []) { const d = pData(u && u.data); if (d && (!desde || d >= desde)) resgatado += +u.qtd || 0; }
  const saldo = Math.max(0, Math.round((+b.saldo || 0) - resgatado));
  const lotes = (b.vencem || []).map(v => ({ qtd: Math.round(+(v && v.qtd) || 0), data: v && v.data })).filter(v => v.qtd > 0 && pData(v.data) && pData(v.data) >= h)
    .sort((a, c) => String(a.data).localeCompare(String(c.data)));
  const p = b.proximo || {}, pede = Math.round(+p.pede || 0), tem = Math.round(+p.tem || 0);
  const proximo = p.nivel && pede > 0 ? { nivel: String(p.nivel), pede, tem, falta: Math.max(0, pede - tem), pct: Math.round(Math.min(100, Math.max(0, tem) / pede * 100) * 10) / 10,
    ja: tem >= pede, unidade: p.unidade === 'trechos' ? 'trechos' : 'milhas' } : null;
  const trocas = (b.resgates || []).filter(r => r && r.nome && +r.milhas > 0).map(r => ({ nome: String(r.nome), milhas: Math.round(+r.milhas), trecho: String(r.trecho || '') }))
    .sort((a, c) => a.milhas - c.milhas);
  return { saldo, vence: lotes[0] || null, proximo, da: trocas.filter(r => r.milhas <= saldo), falta: trocas.find(r => r.milhas > saldo) || null };
}
const ehMilhas = b => b && b.tipo === 'milhas';
const nomeMilhas = b => (b.nome || 'Milhas') + (b.pessoa ? ' · ' + b.pessoa : '');
// o próximo nível de cada programa também é uma oportunidade (como o próximo nível de uma conta)
function metasMilhas(d = S.d) {
  return (d.beneficios || []).filter(b => ehMilhas(b) && b.id).map(b => ({ b, p: milhasDe(b).proximo })).filter(x => x.p)
    .map(({ b, p }) => ({ id: 'milhas:' + b.id, origem: b.origem || '', tipo: 'milhas', valor: p.pede, ganha: p.nivel, nivel: true, milhas: b.id }));
}
/* Oportunidades (Mais › Benefícios): o que falta para ganhar mais. investido: ter um valor no banco (a anuidade grátis
   com R$ 50 mil investidos; o próximo nível da conta, de Editar banco); gasto: gastar um valor por mês no cartão (a sala
   VIP gastando R$ 3 mil); plano: um plano mais caro do mesmo fixo (o de 2 TB por R$ 120 em vez de R$ 100). A conta é a
   mesma do calc.py (progresso_meta, gasto_cartao, investido_na_conta). */
// o gasto médio por mês no cartão: as faturas dos 3 meses antes deste (pelo vencimento), sem o pagamento da fatura; um
// estorno desconta; só os meses com fatura entram na média (sem nenhuma, null)
function gastoCartao(contaId, h = hoje(), meses = 3) {
  const c = contaDe(contaId);
  if (!c || !c.cartao) return null;
  return gastoNaConta(contaId, ['credito'], h, meses);
}
/* 1.135.0 (o dono: "pq nao necessariamente gastando em cartão só que da oportunidade, pode ter gastos em débito por exemplo"):
   o gasto médio por mês nos cartões escolhidos da conta. Crédito: as compras no cartão, sem o pagamento da própria fatura (um
   estorno desconta). Débito: as despesas da conta fora do cartão, sem os fixos, os aportes, os ajustes, os descontos e o
   pagamento da fatura. Só os meses com algum gasto entram na média; sem nenhum, null. Os meses são os do caixa, do começo ao
   fim (com O mês fecha, o de agora ainda não fechou e fica de fora). (gasto_conta no calc.py) */
const DEBITO_FORA = l => !!(l.ajuste || ehAporte(l) || l.recorrencia || l.vinculo || l.desconto || l.pagamento_fatura === true || RE_PAG_FATURA.test(semAcento(l.descricao || '')));
function gastoNaConta(contaId, cartoes, h = hoje(), meses = 3) {
  const ym = compYm(iso(h)), por = new Map(), cred = cartoes.includes('credito'), deb = cartoes.includes('debito');
  for (const l of lancamentosEntre(addYm(ym, -meses), addYm(ym, -1))) {
    if (l.conta !== contaId) continue;
    let s;
    if (l.cartao) { if (!cred || ehPagamentoFatura(l, true)) continue; s = ehRec(l) ? -1 : 1; }
    else { if (!deb || ehRec(l) || DEBITO_FORA(l)) continue; s = 1; }
    const m = compYm(l.dc);
    por.set(m, (por.get(m) || 0) + s * (+l.valor || 0));
  }
  return por.size ? r2([...por.values()].reduce((a, b) => a + b, 0) / por.size) : null;
}
// os cartões de uma oportunidade, só os que a conta tem; uma de gasto de antes da 1.135.0 (sem a lista), o crédito; a lista
// vazia (1.137.0) é o Nenhum: no gasto, todo gasto da conta
const CARTOES_META = ['debito', 'credito'];
const cartoesDaConta = c => CARTOES_META.filter(x => x === 'credito' ? !!(c && c.cartao) : !!c && c.debito !== false);
const listaCartoes = m => Array.isArray(m.cartoes) ? m.cartoes : m.tipo === 'gasto' ? ['credito'] : [];
function cartoesMeta(m, c) {
  const q = listaCartoes(m);
  return CARTOES_META.filter(x => q.includes(x) && cartoesDaConta(c).includes(x));
}
const noCartoes = q => { q = q || ['credito']; return !q.length ? 'na conta' : q.includes('debito') ? (q.includes('credito') ? 'no débito e no crédito' : 'no débito') : 'no crédito'; };
// 1.137.0: os cartões de uma oportunidade de investido (só para lembrar a qual cartão ela vale)
const nomeCartoes = q => !(q || []).length ? '' : q.length > 1 ? 'cartões de débito e crédito' : q[0] === 'debito' ? 'cartão de débito' : 'cartão de crédito';
const mensalRec = r => (+r.valor || 0) / mesesFixo(r);
// o próximo nível de cada conta (Próximo nível e Investimento pedido, em Editar banco) também é uma oportunidade de investir
function metasConta(d = S.d) {
  return d.bancos.flatMap(b => (b.contas || []).filter(c => c && c.id && c.meta_nivel && +c.meta_valor > 0)
    .map(c => ({ id: 'nivel:' + c.id, origem: 'conta:' + c.id, tipo: 'investido', valor: +c.meta_valor, ganha: String(c.meta_nivel), nivel: true })));
}
// {tem, pede, falta, pct, ja (já dá), sem (sem como saber: origem, cartao ou faturas)}
const mesesMeta = m => mesesFixo({ freq: m.periodo === 'ano' ? 'anual' : m.periodo, cada: m.cada });  // de quantos meses é o valor
function progressoMeta(m, d = S.d, h = hoje()) {
  const o = String(m.origem || ''), pede = (+m.valor || 0) / (m.tipo === 'gasto' || m.tipo === 'plano' ? mesesMeta(m) : 1);
  const out = { tem: null, pede: r2(pede), falta: r2(pede), pct: 0, ja: false, sem: '' };
  if (m.tipo === 'investido' || m.tipo === 'gasto') {
    const c = o.startsWith('conta:') ? contaDe(o.slice(6)) : null;
    if (!c) return Object.assign(out, { sem: 'origem' });
    let tem;
    if (m.tipo === 'investido') tem = investidoNaConta(c, c.banco, d);
    else {
      // 1.137.0 (o dono: "quais cartões deve ter a opção nenhum, selecionada por padrão"; à pergunta, "Todo gasto da conta")
      const q = cartoesMeta(m, c), todos = !listaCartoes(m).length;
      if (!todos && !q.length) return Object.assign(out, { sem: 'cartao' });
      tem = gastoNaConta(c.id, todos ? CARTOES_META : q, h);
      if (tem == null) return Object.assign(out, { sem: 'faturas' });
    }
    return Object.assign(out, { tem: r2(tem), falta: r2(Math.max(0, pede - tem)), pct: pede > 0 ? Math.round(Math.min(100, Math.max(0, tem) / pede * 100) * 10) / 10 : 0, ja: tem >= pede });
  }
  if (m.tipo === 'milhas') {
    const b = (d.beneficios || []).find(x => x.id === m.milhas), p = b ? milhasDe(b, h).proximo : null;
    if (!p) return Object.assign(out, { sem: 'origem' });
    return Object.assign(out, { tem: p.tem, pede: p.pede, falta: p.falta, pct: p.pct, ja: p.ja });
  }
  if (m.tipo === 'plano') {
    const r = o.startsWith('fixo:') ? d.recorrencias.find(x => x.id === o.slice(5)) : null;
    if (!r) return Object.assign(out, { sem: 'origem' });
    const tem = mensalRec(r);
    return Object.assign(out, { tem: r2(tem), falta: r2(Math.max(0, pede - tem)), ja: pede <= tem });
  }
  return Object.assign(out, { sem: 'origem' });
}
const MOEDA_BEN = { BRL: 'R$', USD: 'US$' };
// 1.192.0: o saldo em dinheiro de um benefício também some com o olho fechado
const qtdBen = (b, v) => b.tipo === 'saldo' ? `${MOEDA_BEN[b.moeda] || 'R$'}\u00a0${S.oculto ? OC : NF2.format(v).replace(/,00$/, '')}` : NF0.format(v);
const nBeneficios = origem => S.d.beneficios.filter(b => b.origem === origem).length;
// 1.139.0: o cartão de que o benefício vem (Crédito Black, Débito), na linha dele
function cartoesBen(b) {
  const c = String(b.origem || '').startsWith('conta:') ? contaDe(b.origem.slice(6)) : null, q = c && Array.isArray(b.cartoes) ? cartoesMeta(b, c) : [];
  return q.map(x => x === 'debito' ? 'Débito' : 'Crédito' + (c.cartao_nivel ? ' ' + c.cartao_nivel : '')).join(' e ');
}
// 1.178.0 (o dono: «botão usei deixa somente o icone, e deixa arrendondado, igual o inventaria, mesma coisa ali para o
// descartar»): o botão da linha redondo, só com o ícone (o .ia-b.so-ic do InventarIA); o nome no aria-label e no title
const botaoRedondo = (a, icone, nome, attrs = '', cls = '') =>
  `<button type="button" class="btn peq out redondo${cls}" data-a="${a}" ${attrs} aria-label="${nome}" title="${nome}">${ic(icone)}<span class="bt-t">${nome}</span></button>`;
function linhaBeneficio(b) {
  const c = cicloBeneficio(b), conta = c.restante != null;
  const sub = [conta ? `${qtdBen(b, +b.total || 0)} ${porTempo(renovaTxt(b))}`.trim() : 'Vantagem', cartoesBen(b),
    c.vencido ? `venceu em ${fData(pData(b.validade))}` : c.fim ? `renova em ${fData(pData(c.fim))}` : c.ate ? `vale até ${fData(pData(c.ate))}` : '', b.obs || ''].filter(Boolean).join(' · ');
  const pct = conta && +b.total > 0 ? Math.min(100, (c.usado / +b.total) * 100) : 0;
  return `<div class="ben-row${c.vencido ? ' vencido' : ''}"><button class="ben-t" data-a="ben-editar" data-id="${esc(b.id)}"><b>${esc(b.nome)}</b><span>${esc(sub)}</span>${b.descricao ? `<small class="ben-desc">${esc(b.descricao)}</small>` : ''}
      ${conta ? `<span class="ben-barra" aria-hidden="true"><i style="width:${pct.toFixed(1)}%"></i></span>` : ''}</button>
    ${conta ? `<div class="ben-v"><b>${c.restante > 0 ? 'restam ' + esc(qtdBen(b, c.restante)) : 'acabou'}</b><small>de ${esc(qtdBen(b, +b.total || 0))}</small></div>
      ${botaoRedondo('ben-usar', 'check', b.tipo === 'saldo' ? 'Usei' : 'Usei 1', `data-id="${esc(b.id)}"${c.restante > 0 && !c.vencido ? '' : ' disabled'}`, ' ben-usar')}` : ''}</div>`;
}
// uma linha de Milhas: o programa e a pessoa, o nível, o que vence e quantas trocas já dão; o saldo e o Resgatei
function linhaMilhas(b) {
  const m = milhasDe(b);
  const sub = [b.nivel || '', m.vence ? `vencem ${NF0.format(m.vence.qtd)} em ${fData(pData(m.vence.data))}` : '',
    m.da.length ? (m.da.length === 1 ? 'dá para 1 troca' : `dá para ${m.da.length} trocas`) : ''].filter(Boolean).join(' · ');
  return `<div class="ben-row mil-row"><button class="ben-t" data-a="ben-editar" data-id="${esc(b.id)}"><b>${esc(nomeMilhas(b))}</b><span>${esc(sub || 'Milhas')}</span></button>
    <div class="ben-v"><b>${esc(NF0.format(m.saldo))}</b><small>milhas</small></div>
    <button class="btn peq out ben-usar" data-a="ben-usar" data-id="${esc(b.id)}"${m.saldo > 0 ? '' : ' disabled'}>${ic('check', 'ic-s')}Resgatei</button></div>`;
}
// 1.138.0 (o dono: "as sub opções informações devem ficar com aumento de recuo igual os outros padrões"): as linhas de cada
// grupo no quadro recuado (o «Itens dentro de um campo» do PADROES.md)
const caixaBen = linhas => `<div class="sub-op ben-sub"><div class="sub-box ben-box">${linhas}</div></div>`;
const semBeneficio = fora => `<p class="vazio">Nenhum benefício${fora.length ? ' valendo' : ''}. Toque em Adicionar.</p>`;
function maisBeneficios() {
  pedirLoteBen();
  // os vencidos e os de um fixo que acabou ou de uma conta que saiu: no fim, recolhidos (as milhas ficam sempre em cima)
  const encerrado = b => !ehMilhas(b) && (cicloBeneficio(b).vencido || (!!b.origem && !origemBeneficio(b).ativa));
  // 1.161.0: os de uma conta com cartão de crédito ficam no Benefícios de Cartões
  const geral = b => !ehDeCartao(b);
  const M = S.d.beneficios.filter(ehMilhas), L = S.d.beneficios.filter(b => !ehMilhas(b) && !encerrado(b) && geral(b)), fora = S.d.beneficios.filter(b => encerrado(b) && geral(b));
  let h = `<section class="card" id="beneficios">${maisCab('gift', 'Benefícios Gerais', '', L.length || M.length ? dobrarRot('#beneficios > .ben-grupo > .ben-grupo-cab', '#beneficios') : '')}${maisLead('O que você ganha por pagar um plano ou ter uma conta: créditos, vantagens e milhas. Toque no ✓ para descontar.')}`;
  if (!L.length && !M.length) h += semBeneficio(fora);
  // 1.143.1 (o dono: "opção de abrir e fechar tudo aqui"): os grupos de dentro do cartão, com o Abrir tudo no título (1.157.0)
  // 1.74.3: cada grupo (as milhas, cada conta ou fixo) fecha num toque no cabeçalho; fechado, quantos ao lado
  if (M.length) h += `<div class="ben-grupo dobra-c" data-dobra="ben-g:milhas"><div class="ben-grupo-cab">${ic('plane', 'ic-s')}<b>Milhas</b><span class="fl-val">${M.length}</span></div>${caixaBen(M.map(linhaMilhas).join(''))}</div>`;
  h += porOrigemBen(L);
  // 1.174.0 (o dono, com o print dos Benefícios: "novo beneficio tira fora, já tem o adicionar lá em cima"): sem o Novo
  // benefício no fim (o Adicionar do alto, nesta tela, abre o Novo benefício)
  return h + blocoLote('gerais')
    + recolhido('ben-encerrados', 'Encerrados', fora.length, porOrigemBen(fora)) + '</section>' + cardCartoesBen(encerrado) + cardMetas();
}
// os benefícios por origem (o fixo, a conta), com o aviso quando o fixo acabou ou a conta saiu
function porOrigemBen(lista) {
  const grupos = new Map();
  for (const b of lista) { const k = b.origem || ''; if (!grupos.has(k)) grupos.set(k, []); grupos.get(k).push(b); }
  return [...grupos.values()].map(g => {
    const o = origemBeneficio(g[0]);
    return `<div class="ben-grupo dobra-c" data-dobra="ben-g:${esc(g[0].origem || '')}"><div class="ben-grupo-cab">${ic(o.tipo === 'fixo' ? 'repeat' : o.tipo === 'conta' ? 'card' : 'gift', 'ic-s')}<b>${esc(o.nome || 'Sem origem')}</b>
      ${!o.ativa ? `<em class="ben-acabou">${o.tipo === 'fixo' ? 'o fixo acabou' : 'a conta saiu'}</em>` : ''}<span class="fl-val">${g.length}</span></div>${caixaBen(g.map(linhaBeneficio).join(''))}</div>`;
  }).join('');
}
/* 1.161.0 (o dono: "identificar beneficios deve se chamar Beneficios de Cartões e serve somente para cartões, os beneficios
   de cima devem descontinuar os cartões, chamar de Benefícios Gerais"; "e dai nos beneficios cartões a opção Novo Beneficio
   também"; "e também uma opção nos beneficios cartões para procurar de todos, igual já temos no pesquisa das ias"; "e no
   beneficio geral também uma opção com IA para pesquisar os benefícios gerais"): um grupo por cartão de crédito, com os
   benefícios dele e o Identificar (o mesmo do Editar banco, só com a IA); o Novo benefício já com a conta do cartão; o
   Procurar de todos (blocoLote); os encerrados no fim. A 1.158.0 punha aqui todas as contas, com e sem cartão. */
const contasCartaoBen = () => contas().filter(c => c.cartao);
const ehDeCartao = b => { const o = String(b.origem || ''); return o.startsWith('conta:') && !!(contaDe(o.slice(6)) || {}).cartao; };
// 1.174.0 (o dono, com o print de um cartão com «Nenhum benefício.»: "se não tem beneficio não tem pq aparecer ali, ele só
// aparece quando tem"): só os cartões com benefício valendo; os outros, pelo Todos e Os que faltam ou pelo Adicionar
function cardCartoesBen(encerrado) {
  const cs = contasCartaoBen(), L = S.d.beneficios.filter(b => !ehMilhas(b) && ehDeCartao(b));
  if (!cs.length) return '';
  const vale = L.filter(b => !encerrado(b)), fora = L.filter(encerrado);
  const comBen = cs.filter(c => vale.some(b => b.origem === 'conta:' + c.id));
  const grupos = comBen.map(c => {
    const o = 'conta:' + c.id, l = vale.filter(b => b.origem === o);
    const id = iaOn() ? `<div class="ben-id-pe"><button class="btn peq out ben-id" data-a="ben-identificar" data-v="${esc(o)}">${ic('ia', 'ic-s')}Identificar</button></div>` : '';
    return `<div class="ben-grupo dobra-c" data-dobra="ben-g:${esc(o)}"><div class="ben-grupo-cab">${ic('card', 'ic-s')}<b>${esc(origemBeneficio({ origem: o }).nome)}</b><span class="fl-val">${l.length}</span></div>${caixaBen(l.map(linhaBeneficio).join('') + id)}</div>`;
  }).join('');
  return `<section class="card" id="ben-cartoes">${maisCab('card', 'Benefícios de Cartões', '', comBen.length ? dobrarRot('#ben-cartoes > .ben-grupo > .ben-grupo-cab', '#ben-cartoes') : '')}${maisLead('O que cada cartão de crédito dá: salas VIP, seguros, milhas e créditos. Toque no ✓ para descontar.')}
    ${grupos || semBeneficio(fora)}${blocoLote('cartoes')}${recolhido('ben-cartoes-encerrados', 'Encerrados', fora.length, porOrigemBen(fora))}</section>`;
}
// as origens de cada grupo do Procurar de todos, como o origens_lote do servidor: cartoes, as contas com cartão; gerais, as
// contas sem cartão e os fixos de gasto
function origensLote(grupo) {
  // 1.176.0: metas, o Para ganhar mais, todas as contas e os fixos
  const cs = contas().filter(c => grupo === 'metas' || !!c.cartao === (grupo === 'cartoes')).map(c => ['conta:' + c.id, nomeOrigem('conta:' + c.id)]);
  return grupo === 'cartoes' ? cs : cs.concat(fixosBen(''));
}
// o Procurar de todos: o estado vem do servidor (o lote de agora e o que ele achou para conferir); enquanto anda, de 1,5 em 1,5 s
let LOTE_T = 0;
function pedirLoteBen(forcar) {
  if (!iaOn() || (S.loteBen && !forcar)) return;
  S.loteBen = S.loteBen || { lote: null, achados: {} };
  api.beneficiosLote().then(loteChegou).catch(() => {});
}
function loteChegou(r) {
  const andava = !!(S.loteBen && S.loteBen.lote && S.loteBen.lote.andando);
  S.loteBen = r && typeof r === 'object' ? r : { lote: null, achados: {} };
  const l = S.loteBen.lote;
  clearTimeout(LOTE_T);
  if (l && l.andando) LOTE_T = setTimeout(() => api.beneficiosLote().then(loteChegou).catch(() => {}), 1500);
  else if (andava && l) toast(l.erro || (l.achou ? (l.achou === 1 ? 'Pronto: 1 para conferir' : `Pronto: ${l.achou} para conferir`) : 'A IA não achou benefícios.'));
  if (S.ui.tab === 'mais' && S.ui.maisTela === 'beneficios' && !FOLHA) render();
}
function loteComecar(corpo) {
  api.beneficiosLoteComecar(corpo).then(loteChegou).catch(e => toast(e.message));
}
// o bloco do Procurar de todos: o que a IA achou para conferir, o Todos e o Os que faltam e o andamento com o Parar
// 1.174.0 (o dono: "para conferir deve ficar acima do procurar de todos"; "tirar o escolher quais, deve valer somente Todas as
// novidades e os que faltam"): o Para conferir em cima; os dois botões das Pesquisas da IA do InventarIA (o loteHtml), com o
// nome Vários de uma vez nos dois cartões; o Escolher quais e a janela dele saíram
function blocoLote(grupo) {
  if (!iaOn() || !origensLote(grupo).length) return '';
  const l = (S.loteBen || {}).lote, anda = !!(l && l.andando), aqui = anda && (l.grupo === grupo || l.grupo === 'todos');
  const job = aqui ? `<div class="ben-lote-job" aria-live="polite"><p><span class="giro mini"></span><span>${esc(l.atual ? `Procurando ${l.atual}…` : 'Começando…')} ${l.feitos} de ${l.total}</span></p>
      <span class="ben-barra" role="progressbar" aria-label="Andamento" aria-valuemin="0" aria-valuemax="${l.total}" aria-valuenow="${l.feitos}"><i style="width:${(l.total ? l.feitos / l.total * 100 : 0).toFixed(1)}%"></i></span>
      <button class="btn out" data-a="lote-parar">${ic('x')}Parar</button></div>` : '';
  // 1.181.0 (o dono, com o print da frase: "pode tirar essa info de todos os pontos"): sem a ajuda do «A IA procura… um por um»
  // e o link do Procurar sozinho (fica em Mais › Opções)
  return `${achadosHtml(grupo)}<div class="ben-lote" data-grupo="${grupo}"><div class="lbl">${ic('ia', 'ic-s')}Vários de uma vez</div>
    <div class="btns-2"><button class="btn out" data-a="lote-todos" data-v="${grupo}"${anda ? ' disabled' : ''}>${ic('list-checks')}Todos</button><button class="btn out" data-a="lote-faltam" data-v="${grupo}"${anda ? ' disabled' : ''}>${ic('ia')}Os que faltam</button></div>
    ${job}</div>`;
}
// o que o Procurar de todos achou e ainda não foi conferido: o toque no nome abre a conferência (a mesma do Identificar)
function achadosHtml(grupo) {
  // 1.176.0: no Para ganhar mais, só os que acharam oportunidade ou o próximo nível
  const a = (S.loteBen || {}).achados || {}, ok = new Set(origensLote(grupo).map(([o]) => o));
  const ks = Object.keys(a).filter(o => ok.has(o) && (grupo !== 'metas' || (a[o].oportunidades || []).length || a[o].proximo));
  if (!ks.length) return '';
  const linhas = ks.map(o => {
    const r = a[o], nb = (r.beneficios || []).length, nm = (r.oportunidades || []).length;
    const sub = [nb ? plural(nb, 'benefício', 'benefícios') : '', nm ? plural(nm, 'oportunidade', 'oportunidades') : '', r.proximo ? 'o próximo nível' : ''].filter(Boolean).join(' e ');
    return `<div class="ben-row achado-row"><button class="ben-t" data-a="achado-ver" data-v="${esc(o)}"><b>${esc(nomeOrigem(o) || r.nome || 'Sem nome')}</b><span>${esc('Achou ' + (sub || 'nada'))}</span></button>
      ${botaoRedondo('achado-tirar', 'x', 'Descartar', `data-v="${esc(o)}"`)}</div>`;
  }).join('');
  // 1.181.0 (o dono, com o print: "deixar essa opção retraivel, conforme os padrões dos apps"): a faixa de alerta retrátil
  // (PADROES.md), aberta de início (o que a IA achou fica à vista), com a contagem na pílula; o aparelho lembra
  return `<details class="aviso-det ben-achados"${store.get('achados-aberto', true) ? ' open' : ''}><summary>${ic('alert', 'ic-s')}<span class="av-t">Para conferir</span><span class="av-n">${ks.length}</span><svg class="av-ch" viewBox="0 0 24 24" aria-hidden="true"><path d="m6 9 6 6 6-6"/></svg></summary>
    <div class="av-corpo">${caixaBen(linhas)}</div></details>`;
}
function conferirAchado(o) {
  const r = ((S.loteBen || {}).achados || {})[o];
  if (!r) return;
  abrirLerBeneficios(o, false, '', true);
  BLER.achado = o;
  blerResposta(BLER, r);
  pintarFolha();
}
function tirarAchado(o) {
  api.beneficiosAchadoTirar(o).then(r => { loteChegou(r); toast('Descartado'); }).catch(e => toast(e.message));
}
// Oportunidades: as cadastradas (ou achadas pela IA na leitura) e o próximo nível de cada conta; as que faltam, da mais
// perto para a mais longe; depois as sem como saber e as que já dão
const MSG_SEM_META = { origem: 'Diga de onde vem', cartao: 'A conta não tem esse cartão', faturas: 'Sem gastos nos últimos 3 meses' };
function condMeta(m, p) {
  if (m.tipo === 'investido') return `com ${brlCurtoFora(p.pede)} investidos${(Array.isArray(m.cartoes) && m.cartoes.length) ? ' · ' + nomeCartoes(m.cartoes) : ''}`;
  if (m.tipo === 'gasto') return `gastando ${brlCurtoFora(p.pede)} por mês ${noCartoes(m.cartoes)}`;
  if (m.tipo === 'milhas') { const b = S.d.beneficios.find(x => x.id === m.milhas), u = b && milhasDe(b).proximo; return `com ${NF0.format(p.pede)} ${u ? u.unidade : 'milhas'} qualificáveis`; }
  return `${m.plano ? m.plano + ' ' : ''}por ${brlFora(p.pede)} por mês`;
}
function linhaMeta(m) {
  const p = progressoMeta(m), o = origemBeneficio(m), mb = m.tipo === 'milhas' ? S.d.beneficios.find(x => x.id === m.milhas) : null;
  const sub = [mb ? nomeMilhas(mb) : o.nome || 'Sem origem', condMeta(m, p)].join(' · ');
  const barra = p.tem != null && m.tipo !== 'plano' ? `<span class="ben-barra" aria-hidden="true"><i style="width:${p.pct}%"></i></span>` : '';
  const un = mb ? (milhasDe(mb).proximo || {}).unidade || 'milhas' : '';
  const quanto = m.tipo === 'gasto' ? 'média ' + brlCurto(p.tem || 0) : mb ? `tem ${NF0.format(p.tem || 0)}` : 'tem ' + brlCurto(p.tem || 0);
  if (mb) {  // milhas: faltam 14.500 milhas, tem 12.300; o toque abre o programa
    const v = p.ja ? `<b class="meta-ja">${ic('check', 'ic-s')}Já dá</b><small>${esc(quanto)}</small>` : `<b>faltam ${esc(NF0.format(p.falta))}</b><small>${esc(un)} · ${esc(quanto)}</small>`;
    return `<div class="ben-row meta-row${p.ja ? ' ja' : ''}"><button class="ben-t" data-a="ben-editar" data-id="${esc(mb.id)}"><b>${esc('Nível ' + m.ganha)}</b><span>${esc(sub)}</span>${barra}</button>
    <div class="ben-v">${v}</div></div>`;
  }
  const v = p.sem ? `<small>${esc(MSG_SEM_META[p.sem])}</small>`
    : p.ja ? `<b class="meta-ja">${ic('check', 'ic-s')}Já dá</b>${m.tipo !== 'plano' ? `<small>${esc(quanto)}</small>` : ''}`
    : m.tipo === 'plano' ? `<b>+${esc(brl(p.falta))}</b><small>por mês</small>` : `<b>faltam ${esc(brlCurto(p.falta))}</b><small>${esc(quanto)}</small>`;
  const banco = m.nivel ? (contaDe(String(m.origem).slice(6)) || {}).banco : '';
  const acao = m.nivel ? `data-a="banco" data-id="${esc(banco)}"` : `data-a="meta-editar" data-id="${esc(m.id)}"`;
  return `<div class="ben-row meta-row${p.ja ? ' ja' : ''}"><button class="ben-t" ${acao}><b>${esc(m.nivel ? 'Nível ' + m.ganha : m.ganha)}</b><span>${esc(sub)}</span>${barra}</button>
    <div class="ben-v">${v}</div></div>`;
}
/* --------- Assinaturas em promoção (1.64.0): as assinaturas de vídeo, música e jogos que funcionam nos aparelhos do
   InventarIA, com o preço conferido na página oficial (o servidor lê uma vez por dia; promocoes.py). Ficam no alto das
   Oportunidades; a nova (dos últimos 7 dias) entra também nos Avisos da Agora. Vêm com as Dicas de economia e a IA. */
// 1.167.0: as Oportunidades ligam e desligam também as assinaturas em promoção
const oportOn = () => S.d.ajustes.oportunidades !== false;
const promosOn = () => iaOn() && oportOn();  // 1.64.2: a frequência e o aviso são os das oportunidades (Mais › Configurações › Opções)
// 1.70.0: os motivos escritos pelo que acontece (o site que recusa o app; o preço que só aparece no navegador); a busca da IA
// tenta antes de cair aqui
const ST_PROMO = { sem_acesso: 'o site não deixa o app abrir a página', sem_precos: 'o preço em reais só aparece no navegador', erro_ia: 'a IA não respondeu',
  nao_confere: 'os preços não bateram com a página', sem_ia: 'sem IA no Home Assistant', ia_desligada: 'IA desligada', pendente: 'falta conferir',
  busca_vazia: 'nem a busca da IA achou o preço por mês', sem_busca: 'a IA não busca na web' };
let promosPedido = null, promosTimer = null;
function carregarPromos(forcar) {
  if (promosPedido && !forcar) return promosPedido;
  const antes = S.promos;
  promosPedido = (forcar ? api.promosConferir() : api.promocoes()).then(r => {
    if (!forcar && S.promos !== antes) return;  // mudou enquanto esperava (os testes trocam): a resposta atrasada não volta
    S.promos = r;
    clearTimeout(promosTimer);
    if (r && r.conferindo) promosTimer = setTimeout(() => carregarPromos(), 3000);
    if (!FOLHA && (S.ui.tab === 'inicio' || maisTela() === 'beneficios')) render(); else conferirNumero();
  }).catch(e => naoConferiu('promos', e, forcar, carregarPromos)).finally(() => { promosPedido = null; });
  return promosPedido;
}
const promoNova = (x, h = hoje()) => !!x.visto && diasEntre(pData(x.visto), h) < 7;
const mesesTxt = m => m ? `por ${m} ${m === 1 ? 'mês' : 'meses'}` : '';
function linhaPromo(x) {
  // 1.163.1: o plano de vários meses com o desconto escrito na página («no plano de 12 meses · R$ 200,00 · 44% a menos»)
  const per = x.periodo ? [`no plano de ${x.meses} meses`, x.total ? brlFora(x.total) : '', x.pct ? `${x.pct}% a menos` : ''] : [mesesTxt(x.meses)];
  const sub = [x.plano, ...per, x.quem, x.ate ? 'até ' + fDataC(pData(x.ate)) : '', x.paga ? `você paga ${brl(x.paga)}` : '',
    x.onde ? 'em ' + x.onde : x.busca ? 'pela busca da IA' : ''].filter(Boolean).join(' · ');  // 1.70.0: não conferida na página (o site só mostra no navegador); 1.136.0: a de um parceiro diz onde
  return `<div class="ben-row promo-row"><a class="ben-t" href="${esc(x.url)}" target="_blank" rel="noopener"><b>${esc(x.nome)}${promoNova(x) ? '<i class="promo-nova">nova</i>' : ''}</b><span>${esc(sub)}</span></a>
    <div class="ben-v"><b>${esc(brlFora(x.preco))}</b><small>${x.normal ? 'de ' + esc(brlFora(x.normal)) : 'por mês'}</small></div></div>`;
}
function blocoPromos() {
  const P = S.promos;
  if (P === undefined && !FALTA.has('promos')) carregarPromos();
  if (!P && promosOn() && FALTA.has('promos')) return `<section class="card promo-grupo" id="promocoes">${maisCab('percent', 'Assinaturas em promoção')}${faltaCartao('promos')}</section>`;
  if (!P || !P.ligado) return '';
  const lista = P.promocoes || [], servs = P.servicos || [];
  const sem = servs.filter(x => !['ok', 'pendente'].includes(x.status)), lidas = servs.filter(x => x.status === 'ok').length;
  if (P.parceiros && !['ok', 'pendente'].includes(P.parceiros)) sem.push({ nome: 'Promoções de parceiros', status: P.parceiros });  // 1.136.0
  const quando = P.atualizado ? new Date(P.atualizado) : null;
  const hora = quando ? quando.toLocaleTimeString('pt-BR', { hour: '2-digit', minute: '2-digit' }) : '';
  const st = P.conferindo ? 'Conferindo as páginas oficiais…' : !quando ? 'Ainda não conferidas.'
    : `${plural(lidas, 'assinatura conferida', 'assinaturas conferidas')} ${iso(quando) === iso(hoje()) ? 'hoje, às ' + hora : 'em ' + fDataC(quando)}.`;
  const ap = (P.aparelhos || []).length ? ` Nos seus aparelhos: ${juntarE(P.aparelhos)}.` : '';
  // 1.127.0 (o dono: "assinaturas em promoção e para ganhar mais são seções… nos padrões das outras telas"): um cartão
  let h = `<section class="card promo-grupo" id="promocoes">${maisCab('percent', 'Assinaturas em promoção', lista.length ? String(lista.length) : '')}
    ${lista.length ? lista.map(linhaPromo).join('') : `<p class="vazio promo-vazio">${P.conferindo && !quando ? 'Conferindo as páginas oficiais…' : 'Nenhuma agora.'}</p>`}
    ${P.conferindo && P.progresso ? progConf(P.progresso) + (ap ? `<p class="dica-quando promo-st">${ic('home', 'ic ic-s')}<span>${esc(ap.trim())}</span></p>` : '')
      : `<p class="dica-quando promo-st">${ic(P.conferindo ? 'refresh' : 'clock', 'ic ic-s')}<span>${esc(st + ap)}</span></p>`}`;
  // 1.141.0 (o dono: "sem como conferir deixa acima do conferir agora, e coloca em 2 colunas quando eu abrir de tela
  // grande"): o recolhido antes do botão, e a lista dele numa grade (duas colunas a partir de 1000 px)
  h += recolhido('promo-sem', 'Sem como conferir', sem.length, `<div class="promo-sem-lista">${sem.map(x => `<p class="promo-sem-l">${x.url ? `<a href="${esc(x.url)}" target="_blank" rel="noopener">${esc(x.nome)}</a>` : esc(x.nome)} <small>${esc(ST_PROMO[x.status] || '')}</small></p>`).join('')}</div>`, 'alert');
  h += `<div class="dica-btns promo-btns"><button class="btn out" data-a="promo-conferir"${P.conferindo ? ' disabled' : ''}>${ic('refresh')}${P.conferindo ? 'Conferindo…' : 'Conferir agora'}</button></div>`;
  return h + '</section>';
}
function promosDemo() {
  const h = hoje(), d = n => iso(new Date(h.getTime() + n * 86400000));
  const S1 = { id: 'cine_lua', nome: 'Cine Lua', url: 'https://example.com/cine-lua' }, S2 = { id: 'nuvem_jogos', nome: 'Nuvem Jogos', url: 'https://example.com/nuvem-jogos' };
  return { ligado: true, conferindo: false, atualizado: new Date(h.getTime() - 2 * 3600000).toISOString(), inventaria: true, aparelhos: ['TV LG', 'PlayStation', 'celular'],
    promocoes: [Object.assign({ id: 'promo:cine_lua:1', servico: S1.id, plano: 'Padrão', preco: 9.9, meses: 3, normal: 29.9, ate: d(20), quem: 'novos assinantes', visto: d(0) }, S1),
      Object.assign({ id: 'promo:nuvem_jogos:1', servico: S2.id, plano: 'Mensal', preco: 19.9, meses: 0, normal: 39.9, ate: '', quem: '', visto: d(-12), paga: 39.9 }, S2),
      { id: 'promo:som_mais:p:1', servico: 'som_mais', nome: 'Som Mais', url: 'https://example.com/loja-exemplo', plano: 'Individual', preco: 4.9, meses: 3, normal: 21.9,
        ate: '', quem: '', onde: 'Loja Exemplo', parceiro: true, visto: d(-2) }],
    parceiros: 'ok',
    servicos: [Object.assign({ tipo: 'video', status: 'ok', promocoes: 1 }, S1), Object.assign({ tipo: 'jogos', status: 'ok', promocoes: 1 }, S2),
      { id: 'som_mais', nome: 'Som Mais', tipo: 'musica', url: 'https://example.com/som-mais', status: 'ok', promocoes: 0 },
      { id: 'tela_azul', nome: 'Tela Azul', tipo: 'video', url: 'https://example.com/tela-azul', status: 'sem_precos', promocoes: 0 }],
    fora: ['Console Online'] };
}
function cardMetas() {
  const L = S.d.metas.concat(metasConta(), metasMilhas()).map(m => ({ m, p: progressoMeta(m) }));
  const ordem = x => x.p.ja ? 2 : x.p.sem ? 1 : 0;
  L.sort((a, b) => ordem(a) - ordem(b) || b.p.pct - a.p.pct || a.p.falta - b.p.falta);
  const promos = promosOn() ? blocoPromos() : '';
  const metas = L.length ? L.map(x => linhaMeta(x.m)).join('') : '<p class="vazio">Nenhuma oportunidade. Toque em Adicionar.</p>';
  // 1.174.0 (o dono, com o print do Para ganhar mais: "botão precisa sair daqui e ser o padrão lá de cima e dai lá no de cima
  // poder escolher se quer cadastrar beneficio ou oportunidade"): sem o Nova oportunidade; o Adicionar do alto escolhe
  // 1.176.0 (o dono: "faltou essa opção do varios de uma vez dentro do para ganhar mais"): o Vários de uma vez, como nos
  // outros dois cartões, com o Para conferir das oportunidades que a IA achou
  return `${promos}<section class="card" id="metas">${maisCab('trend', 'Para ganhar mais', L.length ? String(L.length) : '')}${maisLead('O que falta para ganhar mais: investindo, gastando ou mudando de plano.')}
    ${metas}${blocoLote('metas')}</section>`;
}
// o formulário: o que ganha, como (investindo, gastando, outro plano), de onde vem (a conta e os cartões dela, ou o fixo) e o valor
let FMETA = null;
function textoProgMeta(f) {
  const v = Math.round((numDinheiro(f.valor) || 0) * 100) / 100;
  if (!(v > 0) || !f.origem) return '';
  const p = progressoMeta(Object.assign({}, f, periodoForm(f), { valor: v }));
  if (p.sem) return MSG_SEM_META[p.sem] + '.';
  if (f.tipo === 'plano') return `Você paga ${brl(p.tem)} por mês. ${p.ja ? 'Já paga isso.' : `São ${brl(p.falta)} a mais.`}`;
  return `${f.tipo === 'gasto' ? 'Sua média ' + noCartoes(f.cartoes) : 'Você tem aqui'}: ${brl(p.tem, 0)}${f.tipo === 'gasto' ? ' por mês' : ''}. ${p.ja ? 'Já dá.' : `Faltam ${brl(p.falta, 0)}.`}`;
}
const metaNova = () => ({ id: null, tipo: 'investido', origem: '', valor: '', periodo: 'mes', cada: '3', cadaUn: 'meses', ganha: '', plano: '' });
// 1.192.0: o período do valor, da janela para o guardado: por mês, por ano ou, no Outro, de quantos meses (R$ 5.000 a cada 3 meses)
const periodoForm = f => { const r = f.periodo === 'meses' ? repeticao(cadaForm(f)) : { freq: f.periodo === 'ano' ? 'anual' : '' }; return r.cada ? { periodo: 'meses', cada: r.cada } : { periodo: r.freq === 'anual' ? 'ano' : 'mes' }; };
function abrirMeta(id) {
  const m = id && S.d.metas.find(x => x.id === id);
  FMETA = Object.assign(metaNova(), m ? clone(m) : {});
  if (FMETA.periodo === 'meses') Object.assign(FMETA, mesesMeta(FMETA) > 1 ? naUnidade(FMETA.cada, ['meses', 'anos']) : { periodo: 'mes', cada: '3' });
  // 1.137.0: a nova começa no Nenhum; uma de gasto de antes, sem a lista, no crédito
  if (!Array.isArray(FMETA.cartoes)) FMETA.cartoes = m ? listaCartoes(m) : [];
  FMETA.erro = '';
  abrirFolha(() => {
    const f = FMETA, conta = f.origem.startsWith('conta:') ? contaDe(f.origem.slice(6)) : null;
    const seg = (k, opts, fim = '') => `<div class="seg mini" role="radiogroup">${opts.map(([v, t]) => `<button type="button" class="${f[k] === v ? 'on' : ''}" role="radio" aria-checked="${f[k] === v}" data-a="fmeta-seg" data-k="${k}" data-v="${v}">${ic(SEG_IC[v] || 'chev', 'ic-s')}${t}</button>`).join('')}${fim}</div>`;
    const outro = f.periodo === 'meses', nCada = cadaForm(f);
    const rot = { investido: 'Investimento pedido', gasto: 'Gasto pedido', plano: 'Preço do plano' }[f.tipo];
    return {
      titulo: f.id ? 'Editar oportunidade' : 'Nova oportunidade',
      corpo: `<div class="campo"><label for="fmeta-ganha">O que ganha</label><input id="fmeta-ganha" class="inp${f.erro === 'ganha' ? ' erro' : ''}" data-fmeta="ganha" aria-required="true" value="${esc(f.ganha)}" autocomplete="off"></div>
        ${f.id ? '' : tilesIA('metas')}
        <div class="campo"><div class="lbl">Como</div>${seg('tipo', [['investido', 'Investindo'], ['gasto', 'Gastando'], ['plano', 'Outro plano']])}</div>
        ${f.tipo === 'plano' ? `<div class="campo"><div class="lbl" id="fmeta-origem-l">Qual assinatura<span class="fl-val">· ${esc(f.origem ? origemBeneficio({ origem: f.origem }).nome : 'Nenhuma')}</span></div>${selectFixos(f.origem, 'fmeta-origem', 'Qual assinatura')}</div>`
          : `<div class="campo"><div class="lbl" id="fmeta-origem-l">Qual conta</div>${chipsContas(f.origem, 'fmeta-origem')}</div>`}
        ${f.tipo !== 'plano' && conta && cartoesDaConta(conta).length ? `<div class="campo"><div class="lbl" id="fmeta-cartoes-l">Quais cartões</div>${chipsCartoes(f, conta)}</div>` : ''}
        ${f.tipo === 'plano' ? `<div class="campo"><label for="fmeta-plano">Plano</label><input id="fmeta-plano" class="inp" data-fmeta="plano" value="${esc(f.plano || '')}" placeholder="Ex.: 2 TB" autocomplete="off"></div>` : ''}
        <div class="campo"><label for="fmeta-valor">${rot}</label>
          <div class="pref${f.erro === 'valor' ? ' erro' : ''}"><span>R$</span><input id="fmeta-valor" inputmode="decimal" data-fmeta="valor" aria-required="true" value="${esc(typeof f.valor === 'number' ? NF2.format(f.valor).replace(/,00$/, '') : String(f.valor ?? ''))}" placeholder="${f.tipo === 'investido' ? '50.000' : f.tipo === 'gasto' ? '3.000' : '120'}"></div>
          ${f.tipo === 'investido' ? '' : seg('periodo', [['mes', 'Por mês'], ['ano', 'Por ano']],
            btOutro(outro, `role="radio" aria-checked="${outro}" data-a="fmeta-seg" data-k="periodo" data-v="meses"`, nCada && maiuscula(porTempo(cadaTxt(nCada)))))
            + (outro ? outroForm(f, 'fmeta', 'fmeta-seg', ['meses', 'anos'], { erro: f.erro === 'cada' }) : '')}
          <div class="ajuda" id="fmeta-st" aria-live="polite">${esc(textoProgMeta(f))}</div></div>`,
      pe: `${f.id ? lixeiraPe('fmeta-excluir') : botaoOutro('fmeta-salvar')}<button class="btn pri" data-a="fmeta-salvar">${f.id ? `${ic('check')}Salvar` : `${ic('plus')}Adicionar`}</button>`,
    };
  });
}
// a conta ou o fixo escolhido; numa conta, os cartões ficam só os que ela tem (nenhum deles: o Nenhum)
function origemMeta(v) {
  const f = FMETA; f.origem = v || '';
  if (f.tipo === 'plano' || !f.origem.startsWith('conta:')) return;
  const c = contaDe(f.origem.slice(6));
  if (c) f.cartoes = cartoesMeta(f, c);
}
// Quais cartões (Investindo e Gastando; 1.137.0): o Nenhum, marcado de início, e o débito e o crédito que a conta tem; o Nenhum
// tira os outros, e sem nenhum cartão volta o Nenhum
function chipsCartoes(f, c, acao = 'fmeta-cartao') {
  const tem = cartoesDaConta(c), q = cartoesMeta(f, c);
  const bt = (v, nome, on, icone) => `<button type="button" class="chip${on ? ' on' : ''}" role="checkbox" aria-checked="${on}" data-a="${acao}" data-v="${v}">${ic(icone, 'ic-s')}${esc(nome)}</button>`;
  return `<div class="chips" role="group" style="margin:0">${bt('nenhum', 'Nenhum', !q.length, 'x')}${tem.map(x => bt(x, x === 'debito' ? 'Débito' : 'Crédito' + (c.cartao_nivel ? ' ' + c.cartao_nivel : ''), q.includes(x), 'card')).join('')}</div>`;
}
function salvarMeta(eOutro) {
  const f = FMETA, ganha = String(f.ganha || '').trim().slice(0, 60), valor = Math.round((numDinheiro(f.valor) || 0) * 100) / 100;
  if (!ganha) { f.erro = 'ganha'; pintarFolha(); toast('Diga o que ganha.'); return; }
  if (!(valor > 0)) { f.erro = 'valor'; pintarFolha(); toast('Diga o valor.'); return; }
  if (f.tipo !== 'investido' && f.periodo === 'meses' && !cadaForm(f)) { f.erro = 'cada'; pintarFolha(); return; }
  if (!f.origem) { toast(f.tipo === 'plano' ? 'Escolha a assinatura.' : 'Escolha a conta.'); return; }
  const c = f.tipo !== 'plano' ? contaDe(f.origem.slice(6)) : null, q = c ? cartoesMeta(f, c) : [];
  const m = { id: f.id || 'mt-' + uid(), tipo: f.tipo, origem: f.origem, valor, ganha };
  if (f.tipo === 'gasto' || q.length) m.cartoes = q;
  if (f.tipo !== 'investido') Object.assign(m, periodoForm(f));
  if (f.tipo === 'plano' && String(f.plano || '').trim()) m.plano = String(f.plano).trim().slice(0, 40);
  if (f.trecho) m.trecho = f.trecho;
  const outro = !f.id && !!eOutro;
  persistir(d => { const k = d.metas.findIndex(x => x.id === m.id); if (k >= 0) d.metas[k] = m; else d.metas.push(m); }, f.id ? 'Oportunidade salva' : outro ? ADICIONADO : 'Oportunidade cadastrada')
    .then(ok => {
      if (!ok) return;
      if (!outro) { fecharFolha(false, true); return; }
      // 1.163.0: a próxima com o mesmo Como, a mesma conta (ou assinatura), os cartões e o período
      FMETA = Object.assign(metaNova(), { tipo: f.tipo, origem: f.origem, periodo: f.periodo, cada: f.cada, cadaUn: f.cadaUn, cartoes: (f.cartoes || []).slice(), erro: '' });
      depoisDoOutro('#fmeta-ganha');
    });
}
// os avisos do Início: o que sobrou para usar e vence em até 30 dias, e o que vai parar porque o pagamento acabou.
// 1.192.0: a promoção, as milhas e o benefício para usar não têm o que resolver aqui: somam no número do Agora até a pessoa abrir
// os Benefícios (o verAvisos guarda em avisos_vistos, que vale em todos os aparelhos) e de novo quando mudam. A chave de cada um
// diz qual é e até quando (ou o preço, no id da promoção)
function avisosBeneficios(h) {
  const av = [], hj = h, usar = [], param = [], vistos = new Set(S.d.ajustes.avisos_vistos), porVer = l => l.filter(x => !vistos.has(x.k)).length;
  for (const b of S.d.beneficios) {
    if (ehMilhas(b)) continue;
    const c = cicloBeneficio(b, hj), o = origemBeneficio(b);
    if (!o.ativa && b.origem) param.push(`${b.nome}: ${o.tipo === 'fixo' ? 'o fixo ' + o.nome + ' acabou' : 'a conta saiu de Bancos'}`);
    else if (c.restante > 0 && !c.vencido && c.ate && diasEntre(hj, pData(c.ate)) <= 30) usar.push({ k: `usar:${b.id}:${c.ate}`, t: `${b.nome} (${qtdBen(b, c.restante)}) até ${fDataC(pData(c.ate))}` });
  }
  const linha = (n, icone, tom, titulo, itens, chaves = []) => Object.assign(aviso(n, 'data-a="mais-tela" data-v="beneficios"', tom, icone, titulo, itens.join(', ')), { chaves });
  // milhas que vencem em até 60 dias (1.63.0)
  const vencem = S.d.beneficios.filter(ehMilhas).map(b => ({ b, v: milhasDe(b, hj).vence })).filter(x => x.v && diasEntre(hj, pData(x.v.data)) <= 60)
    .map(({ b, v }) => ({ k: `milhas:${b.id}:${v.data}`, t: `${nomeMilhas(b)}: ${NF0.format(v.qtd)} em ${fDataC(pData(v.data))}` }));
  // assinaturas em promoção que apareceram nos últimos 7 dias (1.64.0)
  if (promosOn() && S.promos === undefined && !FALTA.has('promos')) carregarPromos();
  const novas = promosOn() && S.promos && S.promos.ligado ? (S.promos.promocoes || []).filter(x => promoNova(x, hj)) : [];
  if (novas.length) {
    const n = new Set(novas.map(x => x.nome)).size, k = x => String(x.id || `promo:${x.nome}:${x.preco}`);
    av.push(linha(new Set(novas.filter(x => !vistos.has(k(x))).map(x => x.nome)).size, 'percent', '', n === 1 ? 'Assinatura em promoção' : `${n} assinaturas em promoção`,
      novas.slice(0, 5).map(x => `${x.nome}: ${brlFora(x.preco)} por mês${x.meses ? ' ' + mesesTxt(x.meses) : ''}`), novas.map(k)));
  }
  const datas = (l, ...r) => { if (l.length) av.push(linha(porVer(l), ...r, l.map(x => x.t), l.map(x => x.k))); };
  datas(vencem, 'plane', 'terc', vencem.length === 1 ? 'Milhas que vencem' : `Milhas que vencem em ${vencem.length} programas`);
  datas(usar, 'gift', 'terc', usar.length === 1 ? 'Benefício para usar' : `${usar.length} benefícios para usar`);
  if (param.length) av.push(linha(param.length, 'alert', 'alerta', param.length === 1 ? 'Benefício que vai parar' : `${param.length} benefícios que vão parar`, param));
  return av;
}
// abriu os Benefícios: o que estava nos Avisos fica visto. Grava calado; a mesma chave só vai de novo depois de um minuto (sem
// conexão, ela tenta outra vez num desenho seguinte)
const VENDO = new Map();
function verAvisos() {
  const vistos = new Set(S.d.ajustes.avisos_vistos), agora = Date.now();
  const novas = avisosBeneficios(hoje()).flatMap(x => x.chaves).filter(k => !vistos.has(k) && !(agora - VENDO.get(k) < 60000));
  if (!novas.length) return;
  novas.forEach(k => VENDO.set(k, agora));
  persistir(d => { d.ajustes.avisos_vistos = limparVistos([...(d.ajustes.avisos_vistos || []), ...novas]); }, '', null, true);
}
// de onde vem: os fixos de despesa e as contas e cartões dos bancos (a origem que saiu continua na lista)
// 1.135.0 (o dono: "qual conta parece estar mostrando cartões, conta é conta"; "se eu ter vários e varios fixos, vai mostrar 200
// linhas aqui no de onde vem?"): a conta em botões, só Banco · Pessoa, com a cor do banco; o fixo numa caixa de seleção (com o
// Procurar a partir de 8). so: quais contas; nenhum: o Nenhum na frente (o Cartão que acumula das milhas)
const nomeContaBen = k => k.bancoNome + (k.pessoa ? ' · ' + k.pessoa : '');
function chipsContas(atual, acao, so = null, nenhum = false) {
  const ks = contas().filter(k => !so || 'conta:' + k.id === atual || so(k));
  const bt = (v, t, cor) => `<button type="button" class="chip${v === (atual || '') ? ' on' : ''}" role="radio" aria-checked="${v === (atual || '')}" data-a="${acao}" data-v="${esc(v)}"${cor ? ` style="--c:${cor}"` : ''}>${cor ? '<span class="bol"></span>' : ic('x', 'ic-s')}${esc(t)}</button>`;
  const saiu = String(atual || '').startsWith('conta:') && !contaDe(atual.slice(6)) ? bt(atual, origemBeneficio({ origem: atual }).nome, '#B5B9C2') : '';  // a conta que saiu continua
  if (!ks.length && !nenhum && !saiu) return '<p class="ajuda" style="margin:0">Cadastre a conta em Mais › Bancos.</p>';
  return `<div class="chips origem-ch" role="radiogroup" style="margin:0">${nenhum ? bt('', 'Nenhum') : ''}${ks.map(k => bt('conta:' + k.id, nomeContaBen(k), corOk(k.cor) || '#B5B9C2')).join('')}${saiu}</div>`;
}
// os fixos de gasto (sem os aportes) que valem de agora em diante, e o escolhido mesmo que tenha acabado
function fixosBen(atual) {
  const o = fixosAtivos().filter(r => r.tipo !== 'receita' && !r.aporte).map(r => ['fixo:' + r.id, r.descricao]);
  if (atual && atual.startsWith('fixo:') && !o.some(([v]) => v === atual)) o.push([atual, origemBeneficio({ origem: atual }).nome]);
  return o.sort((a, b) => a[1].localeCompare(b[1], 'pt-BR'));
}
function selectFixos(atual, acao, nome) {
  const o = fixosBen(atual);
  if (!o.length) return '<p class="ajuda" style="margin:0">Sem fixos de gasto. Cadastre em Mais › Fixos.</p>';
  return `<select class="inp" id="${acao}" data-origem-sel="${acao}" aria-label="${esc(nome)}"><option value="">Escolha</option>${o.map(([v, t]) => `<option value="${esc(v)}"${v === atual ? ' selected' : ''}>${esc(t)}</option>`).join('')}</select>`;
}
// De onde vem: primeiro Nenhum, Conta ou Fixo, e embaixo a escolha (o modo fica na janela enquanto nada foi escolhido)
const modoOrigem = f => f.origemModo != null ? f.origemModo : String(f.origem || '').startsWith('conta:') ? 'conta' : String(f.origem || '').startsWith('fixo:') ? 'fixo' : '';
function escolhaOrigem(f, qual, titulo) {
  const m = modoOrigem(f), acao = qual + '-origem';
  const val = nomeOrigem(f.origem) || 'Nenhum';
  return `<div class="campo"><div class="lbl" id="${acao}-l">${titulo}<span class="fl-val">· ${esc(val)}</span></div>
    <div class="seg mini" role="radiogroup">${[['', 'Nenhum', 'x'], ['conta', 'Conta', 'bank'], ['fixo', 'Fixo', 'repeat']].map(([v, t, i]) =>
      `<button type="button" class="${m === v ? 'on' : ''}" role="radio" aria-checked="${m === v}" data-a="origem-modo" data-f="${qual}" data-v="${v}">${ic(i, 'ic-s')}${t}</button>`).join('')}</div>
    ${m === 'conta' ? `<div class="origem-esc">${chipsContas(f.origem, acao)}</div>` : m === 'fixo' ? `<div class="origem-esc">${selectFixos(f.origem, acao, titulo)}</div>` : ''}</div>`;
}
const nomeOrigem = v => { const k = String(v || '').startsWith('conta:') && contaDe(v.slice(6)); return k ? nomeContaBen(k) : v ? origemBeneficio({ origem: v }).nome : ''; };
const formOrigem = q => q === 'fben' ? FBEN : q === 'bler' ? BLER : q === 'fmeta' ? FMETA : null;
// 1.135.0 (o dono: "o botão de excluir do editar oportunidade está fora do padrão"): o Apagar de uma janela fica no pé, só a
// lixeira, à esquerda do Salvar (o nome no aria-label e no title), como nos outros apps
const lixeiraPe = acao => `<button class="btn perigo so-ic" data-a="${acao}" aria-label="Apagar" title="Apagar">${ic('trash')}</button>`;
// 1.163.0 (o dono: "Tem vários locais que ainda não aparece o Adicionar e abrir outro"; o PADROES.md, «Adicionar e abrir
// outro»): no pé de toda janela que cria (o lançamento, o investimento, a categoria, o banco, a oportunidade, o benefício e
// as horas), com contorno, à esquerda do Adicionar verde e do mesmo tamanho. Não aparece ao editar, no Duplicar nem no
// banco que se cadastra por cima do Conferir lançamentos (volta para ele). Também na janela do CorrerIA (depoisDoOutro)
const ADICIONADO = 'Adicionado. Pode adicionar o próximo.';
const botaoOutro = (acao, nome = 'Adicionar e abrir outro') => `<button class="btn outro" data-a="${acao}" data-mais="1">${ic('plus')}${nome}</button>`;
// depois do Adicionar e abrir outro, a janela já com o próximo (limpa, com o que se repete): desenhada de novo, sem entrada
// nova no histórico, com o cursor no primeiro campo. Na janela do CorrerIA (JANELA), a página em volta fica sabendo de cada
// um (adicionado, com o nome) e a janela continua aberta; fechar depois só deles avisa fechou (o salvo é do Adicionar verde)
function depoisDoOutro(foco) {
  if (JAN.aberta) {
    const nome = nomeDoNovo();
    avisarFora(Object.assign({ novo: 'adicionado', tipo: JAN.tipo }, nome ? { nome } : {}));
    JAN.salvou = false;
    JAN.ids = idsDasListas();
  }
  pintarFolha();
  const el = foco && $(foco);
  if (el) el.focus();
}
// o formulário: nome, de onde vem, tipo, quanto, renova, desde, vale até e os usos do período
let FBEN = null;
const SUG_BEN = ['Sala VIP', 'Créditos de uso', 'Seguro viagem', 'Cashback', 'Frete grátis', 'Streaming', 'Milhas'];
// Milhas no formulário: os campos do próximo nível e do próximo lote que vence ficam soltos (prox_*, venc_*) enquanto edita
const SUG_MILHAS = ['AAdvantage', 'ConnectMiles', 'Esfera', 'LATAM Pass', 'Livelo', 'Smiles', 'TAP Miles&Go', 'TudoAzul'];
function soltarMilhas(f) {
  const p = f.proximo || {}, lotes = (f.vencem || []).toSorted((a, c) => String(a.data).localeCompare(String(c.data)));
  return Object.assign(f, { prox_nivel: p.nivel || '', prox_pede: p.pede || '', prox_tem: p.tem || '', prox_unidade: p.unidade === 'trechos' ? 'trechos' : 'milhas',
    venc_qtd: lotes[0] ? lotes[0].qtd : '', venc_data: lotes[0] ? lotes[0].data : '', vencem_mais: lotes.slice(1), saldo_antes: f.saldo });
}
const numInt = v => Math.round(numDinheiro(v) || 0);
function corpoMilhas(f, seg, depoisDoNome) {
  const m = milhasDe({ saldo: numInt(f.saldo), saldo_em: numInt(f.saldo) !== numInt(f.saldo_antes) ? iso(hoje()) : f.saldo_em, usos: f.usos, resgates: f.resgates,
    proximo: { nivel: f.prox_nivel, pede: numInt(f.prox_pede), tem: numInt(f.prox_tem), unidade: f.prox_unidade } });
  const p = m.proximo, mil = v => String(v ?? '') === '' ? '' : NF0.format(numInt(v));
  const inp = (id, k, val, ph, extra = '') => `<input id="${id}" class="inp" inputmode="numeric" data-milhar data-fben="${k}" value="${esc(mil(val))}" placeholder="${ph}"${extra}>`;
  const resg = (f.usos || []).filter(u => { const d = pData(u.data), de = pData(f.saldo_em); return d && (!de || d >= de); });
  // 1.192.0: fechada, a lista diz quantos tem (dizia «Nenhum»)
  const lista = (rot, itens) => itens.length ? `<div class="campo"><div class="lbl">${rot}<span class="fl-val">· ${itens.length}</span></div><ul class="mil-lista">${itens.join('')}</ul></div>` : '';
  return `<div class="campo"><label for="fben-nome">Nome</label><textarea id="fben-nome" rows="1" class="inp grow${f.erro === 'nome' ? ' erro' : ''}" data-fben="nome" aria-required="true" placeholder="Nome do programa" data-sug="dl-mil" autocomplete="off">${esc(f.nome)}</textarea>
      <datalist id="dl-mil">${SUG_MILHAS.map(x => `<option value="${esc(x)}">`).join('')}</datalist></div>
    ${depoisDoNome}
    <div class="campo"><label for="fben-pessoa">De quem</label><input id="fben-pessoa" class="inp" data-fben="pessoa" value="${esc(f.pessoa || '')}" placeholder="Ex.: Ana" data-sug="dl-mil-p" autocomplete="off">
      <datalist id="dl-mil-p">${pessoasContas().map(x => `<option value="${esc(x)}">`).join('')}</datalist></div>
    <div class="campo" data-junta><div class="lbl">Saldo e nível</div><div class="duo"><div><label for="fben-saldo">Saldo</label><div class="pref${f.erro === 'saldo' ? ' erro' : ''}">${inp('fben-saldo', 'saldo', f.saldo, '12.300')}<span>milhas</span></div></div>
      <div><label for="fben-nivel">Nível</label><input id="fben-nivel" class="inp" data-fben="nivel" value="${esc(f.nivel || '')}" placeholder="Ex.: Prata" autocomplete="off"></div></div>
      ${resg.length ? `<div class="ajuda">Hoje: ${esc(NF0.format(m.saldo))} milhas, com os resgates.</div>` : ''}</div>
    <div class="campo" data-junta><div class="lbl">Próximo nível</div><div class="duo"><div><label for="fben-prox">Nível</label><input id="fben-prox" class="inp" data-fben="prox_nivel" value="${esc(f.prox_nivel || '')}" placeholder="Ex.: Ouro" autocomplete="off"></div>
      <div><div class="lbl">O que se junta</div>${seg('prox_unidade', [['milhas', 'Milhas'], ['trechos', 'Trechos']])}</div></div>
      <div class="duo"><div><label for="fben-pede">Pede</label>${inp('fben-pede', 'prox_pede', f.prox_pede, '25.000', ' data-rot="pede"')}</div><div><label for="fben-tem">Você tem</label>${inp('fben-tem', 'prox_tem', f.prox_tem, '3.200', ' data-rot="tem"')}</div></div>
      ${p ? `<div class="ajuda" id="fmil-st">${p.ja ? 'Já dá para o ' + esc(p.nivel) + '.' : `Faltam ${esc(NF0.format(p.falta))} ${p.unidade} qualificáveis para o ${esc(p.nivel)}.`}</div>` : ''}</div>
    <div class="campo"><label for="fben-venc">Milhas que vencem</label>${inp('fben-venc', 'venc_qtd', f.venc_qtd, '2.000')}</div>
    ${campoData('fben-venc-data', 'Vencem em', f.venc_data || '', 'data-fben="venc_data"', { tipo: 'longe', opcional: true })}
    ${(f.vencem_mais || []).length ? `<div class="chips mil-lotes">${f.vencem_mais.map((v, k) => `<button type="button" class="chip" data-a="fmil-lote-rm" data-v="${k}" aria-label="Tirar ${esc(NF0.format(v.qtd))} em ${esc(fData(pData(v.data)))}">${esc(NF0.format(v.qtd))} em ${esc(fData(pData(v.data)))}${ic('x', 'ic-s')}</button>`).join('')}</div>` : ''}
    <div class="campo"><div class="lbl">Cartão que acumula</div>${chipsContas(f.origem, 'fben-origem', k => !!k.cartao, true)}</div>
    <div class="campo"><label for="fben-url">Página do programa</label><input id="fben-url" class="inp" type="url" inputmode="url" data-fben="url" value="${esc(f.url || '')}" placeholder="https://…" autocomplete="off"></div>
    ${lista('Do seu nível', (f.vantagens || []).map(v => `<li>${esc(v.nome)}</li>`))}
    ${lista('Para trocar', (f.resgates || []).toSorted((a, c) => a.milhas - c.milhas).map(r => `<li class="${r.milhas <= m.saldo ? 'da' : ''}"><span>${esc(r.nome)}</span><b>${esc(NF0.format(r.milhas))}</b>
      <small>${r.milhas <= m.saldo ? 'já dá' : 'faltam ' + esc(NF0.format(r.milhas - m.saldo))}</small></li>`))}
    ${lista('Como trocar', (f.como || []).map(t => `<li>${esc(t)}</li>`))}
    <div class="campo"><label for="fben-obs">Observação</label><textarea id="fben-obs" class="inp grow" rows="1" data-fben="obs" placeholder="Ex.: 2 pontos por dólar no cartão" autocomplete="off">${esc(f.obs || '')}</textarea></div>
    ${resg.length ? `<div class="campo"><div class="lbl">Resgates depois do saldo<span class="fl-val">· ${resg.length}</span></div>${resg.map(u => `<div class="ben-uso"><span>${fData(pData(u.data))}</span><b>${esc(NF0.format(+u.qtd || 0))}</b><button class="icbtn" data-a="fben-uso-rm" data-v="${esc(u.id)}" aria-label="Tirar este resgate">${ic('x', 'ic-s')}</button></div>`).join('')}</div>` : ''}`;
}
// 1.192.0: o Renova na janela: o guardado de tantos em tantos dias ou meses abre com o Outro marcado; renovaForm volta ao guardado
function soltarRenova(f) {
  const [un, n] = passoBeneficio(f);
  return Object.assign(f, n && f.renova === un ? { renova: 'outro', ...naUnidade(n, [un]) } : { renova: n ? f.renova : 'nunca', cada: '6', cadaUn: 'meses' });
}
function renovaForm(f) {
  if (f.renova !== 'outro') return { renova: f.renova };
  const n = cadaForm(f);
  if (f.cadaUn === 'meses' && (n === 1 || n === 12)) return { renova: n === 1 ? 'mes' : 'ano' };
  return n ? { renova: f.cadaUn, cada: n } : { renova: 'nunca' };
}
// sobre: aberto por cima de outra janela (a lista dos benefícios de uma conta, em Editar banco), volta para ela
// um benefício novo (ini: o que já vem escolhido)
function beneficioNovo(ini) {
  const f = Object.assign({ id: null, nome: '', origem: '', tipo: 'contagem', total: '', moeda: 'BRL', renova: 'ano', desde: iso(hoje()), validade: '', obs: '', usos: [] }, ini || {});
  return Object.assign(ehMilhas(f) ? soltarMilhas(f) : f.cada ? f : soltarRenova(f), { era: '', erro: '' });
}
function abrirBeneficio(id, sobre = false, ini = null) {
  const b = id && S.d.beneficios.find(x => x.id === id);
  // 1.161.0: o Novo benefício dos Benefícios de Cartões já vem com Conta em De onde vem (e o cartão, quando há um só)
  FBEN = b ? clone(b) : beneficioNovo(ini);
  if (b) {
    FBEN.era = b.tipo;  // 1.139.0: o tipo de antes (um programa de milhas já salvo não troca de tipo)
    if (ehMilhas(FBEN)) soltarMilhas(FBEN); else soltarRenova(FBEN);
    FBEN.erro = '';
  }
  abrirFolha(() => {
    const f = FBEN, conta = f.tipo !== 'vantagem', c = f.id && !ehMilhas(f) ? cicloBeneficio({ ...f, ...renovaForm(f) }) : null;
    const seg = (k, opts, fim = '') => `<div class="seg mini" role="radiogroup">${opts.map(([v, t]) => `<button type="button" class="${f[k] === v ? 'on' : ''}" role="radio" aria-checked="${f[k] === v}" data-a="fben-seg" data-k="${k}" data-v="${v}">${ic(SEG_IC[v] || 'chev', 'ic-s')}${t}</button>`).join('')}${fim}</div>`;
    const outro = f.renova === 'outro';
    const tipos = `<div class="campo"><div class="lbl">Tipo</div>${seg('tipo', [['contagem', 'Quantidade'], ['saldo', 'Saldo'], ['vantagem', 'Vantagem'], ['milhas', 'Milhas']])}</div>`;
    // 1.142.0 (o dono: "fazer igual resolvia, o adicionar já mostra lá no topo as opções com IA"; "se explicar tem outra
    // finalidade, deixa ele sempre lá embaixo, mas a busca com IA deve ficar sempre acima"): a leitura com IA no alto (ao
    // criar e nas milhas, onde ela atualiza o saldo), o Explicar com IA embaixo; e (o dono: "não entendi pq editar benefício
    // vira editar milha, é tudo benefício") o mesmo título para todo tipo, com o Nome e o Tipo nos mesmos lugares
    // 1.143.0 (o dono: "deixa habilitado ali da ia também para vantagem saldo e quantidade"): no Editar benefício também, de
    // todo tipo; o que a IA lê vai para o formulário, para conferir e salvar (como nas milhas: aplicarBen). 1.192.0: logo
    // depois do Nome, que passou a ser o primeiro de toda janela
    const titulo = f.id ? 'Editar benefício' : 'Novo benefício', ia = tilesIA(ehMilhas(f) ? 'milhas' : 'ben');
    if (ehMilhas(f)) {
      return { titulo,
        // 1.139.0 (o dono: "quando seleciono milha a tela buga e não deixa eu alterar o tipo de volta até fechar e abrir"):
        // o Tipo some só num programa de milhas já salvo; um benefício que virou Milhas na janela pode voltar
        corpo: corpoMilhas(f, seg, ia + (f.era === 'milhas' ? '' : tipos)),
        pe: `${f.id ? lixeiraPe('fben-excluir') : botaoOutro('fben-salvar')}<button class="btn pri" data-a="fben-salvar">${f.id ? `${ic('check')}Salvar` : `${ic('plus')}Adicionar`}</button>` };
    }
    const usos = (f.usos || []).filter(u => { const d = pData(u.data); return c && d && d >= pData(c.inicio) && (!c.fim || d < pData(c.fim)); });
    return {
      titulo,
      corpo: `<div class="campo"><label for="fben-nome">Nome</label><textarea id="fben-nome" rows="1" class="inp grow${f.erro === 'nome' ? ' erro' : ''}" data-fben="nome" aria-required="true" placeholder="Ex.: Sala VIP" data-sug="dl-ben" autocomplete="off">${esc(f.nome)}</textarea>
          <datalist id="dl-ben">${SUG_BEN.map(x => `<option value="${esc(x)}">`).join('')}</datalist></div>
        ${ia}
        ${tipos}
        ${escolhaOrigem(f, 'fben', 'De onde vem')}
        ${campoCartoesBen(f)}
        ${conta ? `<div class="campo"><label for="fben-total">${f.tipo === 'saldo' ? 'Valor' : 'Quantos'}</label>${f.tipo === 'saldo' ? '<div class="duo">' : ''}
            <div class="pref${f.erro === 'total' ? ' erro' : ''}">${f.tipo === 'saldo' ? `<span>${MOEDA_BEN[f.moeda] || 'R$'}</span>` : ''}<input id="fben-total" inputmode="decimal" data-fben="total" value="${esc(String(f.total ?? '').replace('.', ','))}" placeholder="${f.tipo === 'saldo' ? '100' : '6'}"></div>
            ${f.tipo === 'saldo' ? seg('moeda', [['BRL', 'Reais'], ['USD', 'Dólares']]) + '</div>' : ''}</div>
          <div class="campo"><div class="lbl">Renova</div>${seg('renova', [['mes', 'Todo mês'], ['ano', 'Todo ano'], ['nunca', 'Não renova']],
            btOutro(outro, `role="radio" aria-checked="${outro}" data-a="fben-seg" data-k="renova" data-v="outro"`, maiuscula(renovaTxt(renovaForm(f)))))}
            ${outro ? outroForm(f, 'fben', 'fben-seg', ['dias', 'meses'], { erro: f.erro === 'cada' }) : ''}</div>` : ''}
        ${campoData('fben-desde', conta && f.renova !== 'nunca' ? 'Renova a partir de' : 'Desde', f.desde || '', 'data-fben="desde"', { tipo: 'livre' })}
        ${campoData('fben-validade', 'Vale até', f.validade || '', 'data-fben="validade"', { tipo: 'longe', opcional: true })}
        <div class="campo"><label for="fben-obs">Observação</label><textarea id="fben-obs" class="inp grow" rows="1" data-fben="obs" placeholder="Ex.: com 1 acompanhante" autocomplete="off">${esc(f.obs || '')}</textarea></div>
        ${campoSobreBen(f)}
        ${f.id && conta ? `<div class="campo ben-usos"${usos.length ? '' : ' data-sem-dobra'}><div class="lbl">Usos deste período<span class="fl-val fl-fixo">· ${esc(qtdBen(f, c.usado))} de ${esc(qtdBen(f, +f.total || 0))}</span></div>${usos.length ? caixaBen(usos.map(u => `<div class="ben-uso"><span>${fData(pData(u.data))}</span><b>${esc(qtdBen(f, +u.qtd || 0))}</b><button class="icbtn" data-a="fben-uso-rm" data-v="${esc(u.id)}" tabindex="-1" aria-label="Tirar este uso">${ic('x', 'ic-s')}</button></div>`).join('')) : ''}</div>` : ''}${/* 1.178.1 (o dono: "Nenhum uso ainda. tira essa info"): sem usos, só o título com o «· 0 de N», sem a frase e sem fechar */ ''}
        ${botaoExplicar(f)}`,
      pe: `${f.id ? lixeiraPe('fben-excluir') : botaoOutro('fben-salvar')}<button class="btn pri" data-a="fben-salvar">${f.id ? `${ic('check')}Salvar` : `${ic('plus')}Adicionar`}</button>`,
    };
  }, null, sobre);
}
// 1.74.2: os benefícios de uma conta (ou de um fixo), por cima de Editar banco: tocar abre para editar; o Usei vale ali
function abrirVerBeneficios(origem) {
  abrirFolha(() => {
    const l = S.d.beneficios.filter(b => b.origem === origem);
    return {
      titulo: `Benefícios de ${esc(origemBeneficio({ origem }).nome)}`, icone: 'gift', lista: true,
      corpo: l.length ? `<div class="ben-lista ben-ver">${l.map(b => ehMilhas(b) ? linhaMilhas(b) : linhaBeneficio(b)).join('')}</div>` : '<p class="nota" style="margin:0">Nenhum benefício. Toque em Identificar.</p>',
      pe: `<button class="btn" data-a="ben-identificar" data-v="${esc(origem)}">${ic('ia', 'ic-s')}Identificar</button>`,  // 1.145.0: sem o Voltar no pé
    };
  }, null, true);
}
// 1.75.0: o que é o benefício (para que serve) e o site oficial; Explicar com IA (botaoExplicar) preenche os dois
function campoSobreBen(f) {
  const site = /^https:\/\/\S+$/.test(String(f.url || '').trim()) ? String(f.url).trim() : '';
  return `<div class="campo"><label for="fben-desc">O que é</label><textarea id="fben-desc" class="inp grow" rows="2" data-fben="descricao" placeholder="Para que serve, como usar" autocomplete="off">${esc(f.descricao || '')}</textarea></div>
    <div class="campo"><label for="fben-site">Site</label><input id="fben-site" class="inp" data-fben="url" type="url" inputmode="url" autocomplete="off" autocapitalize="off" spellcheck="false" value="${esc(f.url || '')}" placeholder="https://…">
      ${site ? `<a class="link ben-site" href="${esc(site)}" target="_blank" rel="noopener">${ic('external-link', 'ic-s')}Abrir ${esc(dominioUrl(site))}</a>` : ''}</div>`;
}
// 1.138.0 (o dono: "colocar a parte da IA abaixo e o uso em uma opção retraível"): o Explicar com IA no fim da janela
// 1.139.0 (o dono: "pq no benefício quando seleciono a conta com cartão ele não mostra?"): escolhida a conta, embaixo, os
// cartões dela (Quais cartões, o mesmo da oportunidade): o benefício pode ser de um cartão (a sala VIP do crédito)
const contaBen = f => String(f.origem || '').startsWith('conta:') ? contaDe(f.origem.slice(6)) : null;
function campoCartoesBen(f) {
  const c = contaBen(f);
  return c && cartoesDaConta(c).length ? `<div class="campo"><div class="lbl" id="fben-cartoes-l">Quais cartões</div>${chipsCartoes(f, c, 'fben-cartao')}</div>` : '';
}
function botaoExplicar(f) {
  return `${iaOn() ? `<button type="button" class="btn out larga ben-explicar" data-a="fben-explicar"${f.explicando ? ' disabled' : ''}>${ic('ia', 'ic-s')}${f.explicando ? 'Perguntando à IA…' : f.descricao ? 'Explicar de novo com IA' : 'Explicar com IA'}</button>
      ${f.erroIA && !f.explicando ? `<p class="ajuda msg-ia" role="alert">${esc(f.erroIA)}</p>` : ''}` : ''}`;
}
// 1.135.1 (o dono: "cliquei em explicar por IA e nada aconteceu"): o que a IA escreveu abre o campo (fechado, só aparecia ao
// lado do título) e vem à vista; o que deu errado fica escrito embaixo do botão, e não só no aviso que some
function abrirCampoDe(sel) {
  const el = $(sel), c = el && el.closest('.dobra-c.shut'), t = c && c.querySelector(':scope > .lbl');
  if (t) alternarCampo(t);
  return el;
}
async function explicarBeneficio() {
  const f = FBEN, nome = String((f && f.nome) || '').trim();
  if (!f || f.explicando) return;
  if (!nome) { f.erro = 'nome'; pintarFolha(); toast('Dê um nome ao benefício.'); return; }
  f.explicando = true; f.erroIA = ''; pintarFolha();
  let ok = false, comSite = false;
  try {
    const r = await api.beneficiosExplicar({ nome, origem: f.origem || '' });
    if (FBEN !== f) return;
    f.descricao = r.descricao || f.descricao;
    if (r.url) f.url = r.url;
    ok = true; comSite = !!r.url;
    toast(r.url ? 'Explicado, com o site. Confira e salve.' : 'Explicado. Confira e salve.');
  } catch (e) {
    if (FBEN === f) f.erroIA = e.message || 'A IA não respondeu. Tente de novo.';
  }
  if (FBEN !== f) return;
  f.explicando = false; pintarFolha();
  if (ok) {
    if (comSite) abrirCampoDe('#fben-site');
    const el = abrirCampoDe('#fben-desc');
    if (el) el.scrollIntoView({ block: 'nearest' });
  } else {
    const m = $('#folhas .msg-ia');
    if (m) m.scrollIntoView({ block: 'nearest' });
  }
}
// Milhas: o saldo mudou, a data dele vira hoje (os resgates de antes já estão no saldo novo)
function salvarMilhas(eOutro) {
  const f = FBEN, nome = String(f.nome || '').trim().slice(0, 40), saldo = numInt(f.saldo);
  if (!nome) { f.erro = 'nome'; pintarFolha(); toast('Diga o programa.'); return; }
  const b = { id: f.id || 'bn-' + uid(), tipo: 'milhas', nome, origem: f.origem || '', saldo, saldo_em: saldo !== numInt(f.saldo_antes) || !f.saldo_em ? iso(hoje()) : f.saldo_em, usos: (f.usos || []).slice(-200) };
  for (const k of ['pessoa', 'nivel', 'obs']) if (String(f[k] || '').trim()) b[k] = String(f[k]).trim().slice(0, k === 'obs' ? 80 : 40);
  const url = String(f.url || '').trim();
  if (/^https?:\/\/\S+$/i.test(url)) b.url = url.slice(0, 300);
  if (String(f.prox_nivel || '').trim() && numInt(f.prox_pede) > 0) b.proximo = { nivel: String(f.prox_nivel).trim().slice(0, 30), pede: numInt(f.prox_pede), tem: numInt(f.prox_tem), unidade: f.prox_unidade === 'trechos' ? 'trechos' : 'milhas' };
  const lotes = (numInt(f.venc_qtd) > 0 && f.venc_data ? [{ qtd: numInt(f.venc_qtd), data: f.venc_data }] : []).concat(f.vencem_mais || []);
  if (lotes.length) b.vencem = lotes.sort((a, c) => String(a.data).localeCompare(String(c.data))).slice(0, 6);
  for (const k of ['vantagens', 'resgates', 'como']) if ((f[k] || []).length) b[k] = f[k].slice(0, k === 'como' ? 5 : 15);
  gravarBeneficio(f, b, eOutro);
}
// grava o benefício (ou o programa de milhas); no Adicionar e abrir outro (1.163.0), o próximo com o mesmo tipo e o mesmo De
// onde vem (os cartões, a moeda e o Renova também)
function gravarBeneficio(f, b, eOutro) {
  const outro = !f.id && !!eOutro;
  persistir(d => { const k = d.beneficios.findIndex(x => x.id === b.id); if (k >= 0) d.beneficios[k] = b; else d.beneficios.push(b); }, f.id ? 'Benefício salvo' : outro ? ADICIONADO : 'Benefício cadastrado')
    .then(ok => {
      if (!ok) return;
      if (!outro) { fecharFolha(false, true); return; }
      FBEN = beneficioNovo(Object.assign({ tipo: f.tipo, origem: f.origem || '' }, f.origemModo != null ? { origemModo: f.origemModo } : {},
        Array.isArray(f.cartoes) ? { cartoes: f.cartoes.slice() } : {}, ehMilhas(f) ? {} : { moeda: f.moeda, renova: f.renova, cada: f.cada, cadaUn: f.cadaUn }));
      depoisDoOutro('#fben-nome');
    });
}
function salvarBeneficio(eOutro) {
  if (ehMilhas(FBEN)) { salvarMilhas(eOutro); return; }
  const f = FBEN, nome = String(f.nome || '').trim().slice(0, 60), conta = f.tipo !== 'vantagem', total = Math.round((numDinheiro(f.total) || 0) * 100) / 100;
  if (!nome) { f.erro = 'nome'; pintarFolha(); toast('Dê um nome ao benefício.'); return; }
  if (conta && !(total > 0)) { f.erro = 'total'; pintarFolha(); toast(f.tipo === 'saldo' ? 'Diga o valor.' : 'Diga quantos.'); return; }
  if (conta && f.renova === 'outro' && !cadaForm(f)) { f.erro = 'cada'; pintarFolha(); return; }
  const b = { id: f.id || 'bn-' + uid(), nome, origem: f.origem || '', tipo: f.tipo, ...(conta ? renovaForm(f) : { renova: 'nunca' }), desde: f.desde || iso(hoje()), usos: (f.usos || []).slice(-200) };
  if (conta) b.total = total;
  if (f.tipo === 'saldo') b.moeda = f.moeda === 'USD' ? 'USD' : 'BRL';
  if (f.validade) b.validade = f.validade;
  if (String(f.obs || '').trim()) b.obs = String(f.obs).trim().slice(0, 80);
  if (String(f.descricao || '').trim()) b.descricao = String(f.descricao).trim().slice(0, 200);
  const site = String(f.url || '').trim();
  if (site && !/^https:\/\/\S+$/.test(site)) { f.erro = 'url'; pintarFolha(); toast('Use o endereço do site, começando com https://'); return; }
  if (site) b.url = site.slice(0, 300);
  const cb = contaBen(f), qc = cb ? cartoesMeta(f, cb) : [];
  if (qc.length) b.cartoes = qc;
  gravarBeneficio(f, b, eOutro);
}
// Usei: a quantidade desconta 1 na hora; o saldo pergunta quanto
function usarBeneficio(id) {
  const b = S.d.beneficios.find(x => x.id === id);
  if (!b) return;
  const mil = ehMilhas(b), resta = q => mil ? `${NF0.format(Math.max(0, milhasDe(b).saldo - q))} milhas` : qtdBen(b, Math.max(0, cicloBeneficio(b).restante - q));
  const lancar = qtd => persistir(d => { const x = d.beneficios.find(y => y.id === id); if (x) x.usos = (x.usos || []).concat([{ id: 'u-' + uid(), data: iso(hoje()), qtd }]).slice(-200); },
    `${mil ? nomeMilhas(b) : b.nome}: ${mil ? 'ficam' : 'restam'} ${resta(qtd)}`).then(ok => { if (ok && FOLHA) pintarFolha(); return ok; });  // a lista de uma conta, aberta
  if (mil) {  // Resgatei: quantas milhas
    FBEN = { usar: id, valor: '' };
    abrirFolha(() => ({ titulo: `Quantas milhas resgatou de ${esc(nomeMilhas(b))}?`, corpo: `<div class="campo"><label for="fben-usou">Milhas</label><div class="pref"><input id="fben-usou" inputmode="numeric" data-milhar data-fben="valor" value="${esc(FBEN.valor)}" placeholder="0"><span>milhas</span></div>
      <div class="ajuda">Tem ${esc(NF0.format(milhasDe(b).saldo))}.</div></div>`,
      pe: `<button class="btn pri" data-a="fben-usou">${ic('minus')}Descontar</button>` }));
    setTimeout(() => { const i = $('#fben-usou'); if (i) i.focus(); }, 60);
    FBEN.lancar = lancar;
    return;
  }
  if (b.tipo !== 'saldo') { lancar(1); return; }
  FBEN = { usar: id, valor: '' };
  abrirFolha(() => ({ titulo: `Quanto usou de ${esc(b.nome)}?`, corpo: `<div class="campo"><label for="fben-usou">Valor</label><div class="pref"><span>${MOEDA_BEN[b.moeda] || 'R$'}</span><input id="fben-usou" inputmode="decimal" data-fben="valor" value="${esc(FBEN.valor)}" placeholder="0"></div>
      <div class="ajuda">Restam ${esc(qtdBen(b, cicloBeneficio(b).restante))}.</div></div>`,
    pe: `<button class="btn pri" data-a="fben-usou">${ic('minus')}Descontar</button>` }));
  setTimeout(() => { const i = $('#fben-usou'); if (i) i.focus(); }, 60);
  FBEN.lancar = lancar;
}

/* --------- Ler benefícios com IA: um print, uma foto, um PDF, o texto ou o endereço da página oficial do plano ou do
   cartão (beneficios.py no servidor). A IA lista; da página e do texto, só fica o que está escrito lá. A pessoa confere
   e cadastra os escolhidos (depois dá para mudar cada um no formulário). */
let BLER = null;
// origem: já com De onde vêm escolhido (o Identificar benefícios de uma conta, em Editar banco, abre por cima dele)
// foco 'metas' (1.62.0): aberto das Oportunidades; a leitura é a mesma (acha os dois), só o título muda
// troca (1.77.0): o Identificar benefícios (de uma conta ou de um fixo) troca os que ela tinha pelos que achou agora
// so (1.142.0): aberto pelos quadrinhos de uma janela (o Novo benefício, as milhas, a Nova oportunidade), só aquilo:
// texto (Colar mensagem) ou arquivo (as fotos ou o PDF); o que se cadastra fecha também a janela de baixo
function abrirLerBeneficios(origem = '', sobre = false, foco = '', troca = false, so = '') {
  BLER = { etapa: 'entrada', origem, texto: '', arquivo: null, itens: [], metas: [], erro: '', foco, troca, so, form: !!so };
  if (!S.ia && !DEMO) api.iaStatus().then(s => { S.ia = s; if (BLER && FOLHA) pintarFolha(); }).catch(() => {});
  abrirFolha(montarLerBeneficios, () => { BLER = null; }, sobre);
  if (so === 'texto') setTimeout(() => { const t = $('#bler-txt'); if (t) t.focus(); }, 80);
}
// 1.142.0: os quadrinhos do Novo benefício, das milhas e da Nova oportunidade: a leitura abre por cima da janela, só com o
// que foi escolhido (como a Nova despesa), com a origem que a janela já tem; colado ou arrastado (arquivo), já com ele
function benDe(ini, modo, arquivo) {
  const foco = modo === 'ben' ? '' : modo, form = modo === 'metas' ? FMETA : FBEN;
  const origem = modo === 'milhas' ? '' : (form && form.origem) || '';
  // 1.143.0: no Editar benefício, a leitura preenche o benefício aberto em vez de cadastrar outro
  const edita = modo === 'ben' && form && form.id ? form : null;
  const abrir = so => { abrirLerBeneficios(origem, true, foco, false, so); if (edita && BLER) BLER.edita = edita; };
  if (arquivo) { abrir('arquivo'); blerPegarArquivo(arquivo); return; }
  if (ini === 'arquivo') { escolherArquivo('image/*,application/pdf').then(f => { if (!f || !FOLHA) return; abrir('arquivo'); blerPegarArquivo(f); }); return; }
  if (ini === 'camera') { abrirCamera(fotos => { abrir('arquivo'); blerFotos(fotos); }); return; }
  abrir('texto');
}
// Identificar benefícios de uma conta (em Editar banco) ou de um fixo, como uma assinatura (no fixo): a IA lê o print,
// o PDF ou a página do cartão ou do plano, já com ele em De onde vêm; com quantos ele já tem. Só com a IA ligada.
// 1.141.0: a categoria Assinaturas (a c-assinaturas, ou uma com esse nome) é o que diz que o fixo é uma assinatura
const ehAssinatura = cat => cat === 'c-assinaturas' || semAcento((S.d.categorias.find(c => c.id === cat) || {}).nome) === 'assinaturas';
function botaoBen(origem, identificar = true) {
  if (!iaOn()) return '';
  const n = (S.d.beneficios || []).filter(b => b.origem === origem).length;
  // 1.74.2: os cadastrados abrem ali mesmo, por cima (Ver os N benefícios)
  return `${identificar ? `<button type="button" class="btn out larga bc-ben" data-a="ben-identificar" data-v="${esc(origem)}">${ic('ia', 'ic-s')}Identificar benefícios</button>` : ''}${n ? `<button type="button" class="btn out larga bc-ben-n" data-a="ben-ver" data-v="${esc(origem)}">${ic('gift', 'ic-s')}${n === 1 ? 'Ver o benefício' : `Ver os ${n} benefícios`}</button>` : ''}`;
}
// em Editar banco, só nas contas já salvas
const botaoBenConta = c => c.id && contas().some(k => k.id === c.id) ? botaoBen('conta:' + c.id) : '';
const subBen = x => [x.tipo === 'vantagem' ? 'Vantagem' : `${qtdBen(x, +x.total || 0)} ${porTempo(renovaTxt(x))}`.trim(), x.obs || ''].filter(Boolean).join(' · ');
function montarLerBeneficios() {
  const s = BLER, arq = s.arquivo;
  // 1.74.0: sem print, texto nem página, só a conta ou o fixo de De onde vêm: a IA usa o que sabe dele (o banco e o nível)
  const soOrigem = !arq && !s.texto.trim() && !!s.origem && s.foco !== 'milhas';
  if (s.etapa === 'lendo') return { titulo: 'Lendo com IA', corpo: `<div class="ia-lendo"><span class="giro"></span><p>${soOrigem ? `Procurando os benefícios de ${esc(origemBeneficio({ origem: s.origem }).nome)}` : `Lendo ${arq ? (arq.pdf ? 'o PDF' : 'a imagem') : /^\S+\.\S+$/.test(s.texto.trim()) ? 'a página' : 'o texto'}`} com a IA do Home Assistant…<br>Pode levar até um minuto.</p></div>` };
  if (s.etapa === 'revisao') {
    const n = s.itens.filter(x => x.on).length + s.metas.filter(x => x.on).length + (s.proximo && s.proximo.on ? 1 : 0), de = s.origem ? origemBeneficio({ origem: s.origem }).nome : '';
    const item = (acao, k, x, nome, sub) => `<button type="button" class="bler-it${x.on ? ' on' : ''}" role="checkbox" aria-checked="${x.on}" data-a="${acao}" data-v="${k}">
          <span class="bler-ck" aria-hidden="true">${x.on ? ic('check', 'ic-s') : ''}</span><span class="bler-t"><b>${esc(nome)}</b><span>${esc(sub)}</span>${x.descricao ? `<small class="ben-desc">${esc(x.descricao)}</small>` : ''}${x.ja && !(s.troca && s.origem) ? '<em>já cadastrado</em>' : ''}</span></button>`;
    return {
      titulo: s.itens.length ? 'Benefícios encontrados' : s.metas.length ? 'Oportunidades encontradas' : 'Próximo nível encontrado',
      corpo: `<p class="da-intro junta">${s.memoria ? `Do que a IA achou na internet${de ? ` sobre ${esc(de)}` : ''}: confira no app ou no site antes de cadastrar. ` : de ? `De ${esc(de)}. ` : ''}Desmarque o que não quiser.${s.troca && velhosBen(s.origem) ? ` Ficam no lugar ${velhosBen(s.origem) === 1 ? 'do de agora' : `dos ${velhosBen(s.origem)} de agora`}.` : ''}</p>
        ${s.proximo ? `${s.itens.length || s.metas.length ? '<div class="lbl bler-sec">Próximo nível da conta</div>' : ''}<div class="bler-lista">${item('bler-prox', 0, s.proximo, 'Nível ' + s.proximo.nivel, 'Pede ' + brlCurtoFora(+s.proximo.valor || 0) + ' investidos')}</div>${s.itens.length ? '<div class="lbl bler-sec">Benefícios</div>' : ''}` : ''}
        ${s.itens.length ? `<div class="bler-lista">${s.itens.map((x, k) => item('bler-marca', k, x, x.nome, subBen(x) + deLido(x))).join('')}</div>` : ''}
        ${s.metas.length ? `${s.itens.length ? '<div class="lbl bler-sec">Oportunidades</div>' : ''}<div class="bler-lista">${s.metas.map((x, k) => item('bler-meta', k, x, x.ganha, subMetaLida(x) + deLido(x))).join('')}</div>` : ''}`,
      // 1.163.0 (o dono: "Nas oportunidades, benefícios, faltou o adicionar e abrir outro em vários lugares"): o outro também
      // no que a IA leu, menos no que veio do Novo benefício (fecha os dois) e no achado da busca (um só); com ele, o Voltar
      // (volta para o que foi lido) fica só com a seta, à esquerda, para os dois do mesmo tamanho caberem
      pe: s.form || s.achado
        ? `<button class="btn" data-a="bler-voltar">${ic('back')}Voltar</button><button class="btn pri" data-a="bler-salvar"${n ? '' : ' disabled'}>${ic('plus')}Adicionar${n ? ' ' + n : ''}</button>`
        : `<button class="btn so-ic" data-a="bler-voltar" aria-label="Voltar" title="Voltar">${ic('back')}</button>${botaoOutro('bler-outro').replace('data-mais="1"', `data-mais="1"${n ? '' : ' disabled'}`)}<button class="btn pri" data-a="bler-salvar"${n ? '' : ' disabled'}>${ic('plus')}Adicionar${n ? ' ' + n : ''}</button>`,
    };
  }
  const aviso = S.ia && S.ia.pronta === false ? `<div class="aviso-fixo alerta">${ic('alert', 'ic-s')}<span>${esc(S.ia.motivo || 'A IA não está pronta.')} Veja em Mais › Configurações › Integrações.</span></div>` : '';
  const mil = s.foco === 'milhas';  // 1.63.0: as milhas (aberto do formulário delas): o print da conta ou a página do programa
  const ph = mil ? 'Ex.: https://… (a página do programa: níveis, como trocar)' : 'Ex.: https://… (a página dos benefícios do cartão ou do plano)';
  const erro = s.erro ? `<div class="msg-erro">${esc(s.erro)}</div>` : '';
  const botoesArq = `<button class="btn larga" data-a="bler-arq">${ic('image')}Escolher fotos ou PDF</button><button class="btn larga em-baixo" data-a="bler-cam">${ic('scan')}Digitalizar com IA</button>`;
  const pe = `<button class="btn pri" data-a="bler-ler"${!arq && !s.texto.trim() && !(soOrigem && !s.so) ? ' disabled' : ''}>${ic('ia', 'ic-s')}Ler com IA</button>`;
  // 1.142.0: aberto pelos quadrinhos de uma janela, só aquilo (como a Nova despesa); a origem vem da janela
  if (s.so === 'texto') return { titulo: 'Colar mensagem', pe,
    corpo: `${aviso}${arq ? `<div class="ia-arq">${prevArquivo(arq, 'bler-arq-rm')}</div>` : ''}<div class="campo"><label for="bler-txt">Mensagem ou endereço da página</label>
        <textarea id="bler-txt" class="inp" data-bler="texto" rows="8" placeholder="${ph}">${esc(s.texto)}</textarea></div>${erro}` };
  if (s.so === 'arquivo') return { titulo: 'Escolher fotos ou PDF', pe,
    corpo: `${aviso}<div class="ia-arq">${arq ? prevArquivo(arq, 'bler-arq-rm') : botoesArq}</div>
      <p class="ajuda colar">Dá também para colar a imagem aqui.</p>${erro}` };
  return {
    titulo: mil ? 'Ler milhas com IA' : s.foco === 'metas' ? 'Ler oportunidades com IA' : 'Ler benefícios com IA',
    corpo: `${aviso}${mil ? '' : escolhaOrigem(s, 'bler', 'De onde vêm')}
      ${campoArq('Fotos ou PDF', arq, arq ? prevArquivo(arq, 'bler-arq-rm') : botoesArq)}
      <div class="campo"><label for="bler-txt">Ou cole o texto ou o endereço da página</label>
        <textarea id="bler-txt" class="inp" data-bler="texto" rows="4" placeholder="${ph}">${esc(s.texto)}</textarea></div>
      ${erro}`,
    pe,
  };
}
async function blerPegarArquivo(file) {
  const a = await arquivoIA(file);
  if (!a || !BLER) return;
  BLER.arquivo = a; BLER.erro = '';
  pintarFolha();
}
function blerFotos(fotos) {
  if (!BLER || !fotos.length) return;
  BLER.arquivo = { nome: fotos.length > 1 ? 'Fotos da câmera' : 'Foto da câmera', pdf: false, dataUrl: fotos[0], paginas: fotos, foto: null };
  blerLer();
}
async function blerLer() {
  const s = BLER;
  if (!s || (!s.arquivo && !s.texto.trim() && !(s.origem && s.foco !== 'milhas'))) return;
  s.erro = ''; s.etapa = 'lendo'; pintarFolha();
  try {
    const corpo = { origem: s.origem, texto: s.texto.trim() };
    if (s.arquivo && (s.arquivo.paginas || []).length > 1) corpo.anexos = s.arquivo.paginas.map(b64 => ({ b64 }));
    else if (s.arquivo) corpo.anexo = { b64: s.arquivo.dataUrl };
    if (s.foco === 'milhas') {  // as milhas lidas vão para o formulário, para conferir e salvar
      const f = FBEN;
      const r = await api.milhasLer(Object.assign(corpo, { programa: (f && f.nome) || '', nivel: (f && f.nivel) || '' }));
      if (BLER !== s || FBEN !== f) return;
      const novo = aplicarMilhas(f, r);
      fecharFolha(false, true);
      toast(novo.length ? 'Lido: ' + novo.join(', ') + '. Confira e salve.' : 'Nada novo nessa leitura.');
      return;
    }
    const r = await api.beneficiosLer(corpo);
    if (BLER !== s) return;
    if (s.edita) {  // 1.143.0: o Editar benefício, embaixo, fica com o que a IA leu (o do mesmo nome, ou o primeiro)
      const f = s.edita, x = lidoDoBen(r.beneficios || [], f.nome);
      if (FBEN !== f) return;
      if (!x) { s.etapa = 'entrada'; s.erro = 'A IA não achou um benefício nessa leitura.'; pintarFolha(); return; }
      const novo = aplicarBen(f, x), de = semAcento(x.nome) === semAcento(f.nome) ? '' : ` de ${x.nome}`;
      fecharFolha(false, true);
      toast(novo.length ? `Lido${de}: ${novo.join(', ')}. Confira e salve.` : 'Nada novo nessa leitura.');
      return;
    }
    blerResposta(s, r);
  } catch (e) {
    if (BLER !== s) return;
    s.etapa = 'entrada'; s.erro = e.message;
  }
  pintarFolha();
}
// o que a IA leu vai para a conferência (também o que o Procurar de todos achou, 1.161.0)
function blerResposta(s, r) {
    s.memoria = !!r.memoria;
    // o próximo nível da conta e quanto pede (vai para Editar banco); já igual, vem desmarcado
    const kc = String(s.origem).startsWith('conta:') && contas().find(k => k.id === String(s.origem).slice(6));
    s.proximo = r.proximo && kc ? Object.assign({}, r.proximo, { on: !(kc.meta_nivel === r.proximo.nivel && +kc.meta_valor === +r.proximo.valor) }) : null;
    if (s.proximo && !s.proximo.on) s.proximo.ja = true;
    // o que já está cadastrado (mesmo nome, mesma origem) vem desmarcado; 1.77.0: com De onde vêm, o que achou fica no
    // lugar do que ela já tinha (os de antes saem), então vem tudo marcado
    const troca = !!(s.troca && s.origem);
    // 1.141.0: sem De onde vêm, cada um vem com a origem que a IA (ou o nome) achou
    const deOnde = x => s.origem || x.origem || '';
    s.itens = (r.beneficios || []).map(x => {
      const ja = S.d.beneficios.some(b => semAcento(b.nome) === semAcento(x.nome) && (b.origem || '') === deOnde(x));
      return Object.assign({}, x, { ja, on: troca || !ja });
    });
    // as oportunidades (o que ganha a mais cumprindo uma condição): a mesma condição já cadastrada vem desmarcada
    // um plano que não custa mais que o de agora não é oportunidade (a IA às vezes traz os mais baratos da página)
    s.metas = (r.oportunidades || []).filter(x => !(x.tipo === 'plano' && deOnde(x).startsWith('fixo:') && progressoMeta(Object.assign({}, x, { origem: deOnde(x) })).ja)).map(x => {
      const ja = S.d.metas.some(m => m.tipo === x.tipo && +m.valor === +x.valor && (m.origem || '') === deOnde(x));
      return Object.assign({}, x, { ja, on: troca || !ja });
    });
    s.etapa = 'revisao';
}
// 1.143.0: no Editar benefício, o lido do mesmo nome (ou um nome dentro do outro); senão o primeiro
function lidoDoBen(itens, nome) {
  const n = semAcento(nome), mesmo = x => semAcento(x.nome) === n, dentro = x => { const m = semAcento(x.nome); return !!n && !!m && (m.includes(n) || n.includes(m)); };
  return itens.find(mesmo) || itens.find(dentro) || itens[0] || null;
}
// o que a IA leu entra no benefício aberto: o tipo, o total, a moeda e o renova quando ela achou o número (uma vantagem lida
// não apaga o total de antes); a condição, o que é, o site e de onde vem só onde estavam vazios. Um saldo que não renova
// conta o que resta a partir de hoje (o valor lido é o de agora). Devolve o que mudou, em palavras
function aplicarBen(f, x) {
  const novo = [], vazio = k => !String(f[k] || '').trim();
  if (x.tipo !== 'vantagem' && +x.total > 0) {
    if (f.tipo !== x.tipo) { f.tipo = x.tipo; novo.push('tipo'); }
    if (numDinheiro(f.total) !== +x.total) { f.total = +x.total; novo.push(x.tipo === 'saldo' ? 'valor' : 'quantos'); }
    if (x.tipo === 'saldo' && x.moeda && (f.moeda || 'BRL') !== x.moeda) { f.moeda = x.moeda; novo.push('moeda'); }
    if (x.renova && f.renova !== x.renova) { f.renova = x.renova; novo.push('renova'); }
    if (f.tipo === 'saldo' && f.renova === 'nunca' && novo.includes('valor') && f.desde !== iso(hoje())) { f.desde = iso(hoje()); novo.push('desde hoje'); }
  }
  if (x.obs && vazio('obs')) { f.obs = String(x.obs).slice(0, 80); novo.push('observação'); }
  if (x.descricao && vazio('descricao')) { f.descricao = String(x.descricao).slice(0, 200); novo.push('o que é'); }
  if (/^https:\/\/\S+$/.test(x.url || '') && vazio('url')) { f.url = String(x.url).slice(0, 300); novo.push('site'); }
  if (x.origem && vazio('origem')) { f.origem = x.origem; novo.push('de onde vem'); }
  return novo;
}
// o que a IA leu das milhas entra no formulário (o print traz saldo, nível, qualificáveis e o que vence; a página traz o
// próximo nível, as vantagens, a tabela de resgate e como trocar); devolve o que mudou, em palavras
function aplicarMilhas(f, r) {
  const novo = [];
  if (r.programa && !String(f.nome || '').trim()) f.nome = r.programa;
  if (+r.saldo > 0) { f.saldo = Math.round(+r.saldo); novo.push('saldo'); }
  if (r.nivel) { f.nivel = r.nivel; novo.push('nível'); }
  if (r.proximo && r.proximo.nivel) { f.prox_nivel = r.proximo.nivel; f.prox_pede = Math.round(+r.proximo.pede || 0); f.prox_unidade = r.proximo.unidade === 'trechos' ? 'trechos' : 'milhas'; novo.push('próximo nível'); }
  if (+r.qualificaveis > 0) { f.prox_tem = Math.round(+r.qualificaveis); if (!novo.includes('próximo nível')) novo.push('qualificáveis'); }
  if ((r.vencem || []).length) {
    const l = r.vencem.toSorted((a, c) => String(a.data).localeCompare(String(c.data)));
    f.venc_qtd = l[0].qtd; f.venc_data = l[0].data; f.vencem_mais = l.slice(1); novo.push('o que vence');
  }
  if ((r.vantagens || []).length) { f.vantagens = r.vantagens; novo.push(plural(r.vantagens.length, 'vantagem', 'vantagens')); }
  if ((r.resgates || []).length) { f.resgates = r.resgates; novo.push(plural(r.resgates.length, 'troca', 'trocas')); }
  if ((r.como || []).length) { f.como = r.como; novo.push('como trocar'); }
  if (r.url && !f.url) f.url = r.url;
  return novo;
}
// 1.141.0: de onde vem o que foi lido sem De onde vêm ("· de Banco Azul · Ana"); com a origem escolhida, nada (está no alto)
function deLido(x) {
  if (BLER && BLER.origem || !x.origem) return '';
  const o = origemBeneficio({ origem: x.origem });
  return ' · de ' + (o.ativa ? o.nome : x.de || o.nome);
}
// a oportunidade lida, em palavras: Investindo R$ 50 mil; Gastando R$ 3 mil por mês; Plano 2 TB por R$ 34,99 por mês
function subMetaLida(x) {
  const por = x.periodo === 'ano' ? ' por ano' : ' por mês';
  if (x.tipo === 'investido') return 'Investindo ' + brlCurtoFora(+x.valor || 0);
  if (x.tipo === 'gasto') return 'Gastando ' + brlCurtoFora(+x.valor || 0) + por + ' ' + noCartoes(x.cartoes);
  return (x.plano ? 'Plano ' + x.plano + ' por ' : 'Outro plano por ') + brlFora(+x.valor || 0) + por;
}
// 1.77.0: os benefícios e as oportunidades que uma conta ou um fixo já tem (as milhas ficam: são um programa à parte);
// o Identificar benefícios troca todos pelos que achou agora
const velhosBen = origem => origem ? (S.d.beneficios || []).filter(b => b.origem === origem && b.tipo !== 'milhas').length + (S.d.metas || []).filter(m => m.origem === origem).length : 0;
function salvarLerBeneficios(eOutro) {
  const s = BLER, hj = iso(hoje()), troca = !!(s.troca && s.origem), outro = !!eOutro && !s.form && !s.achado;
  // um benefício com o mesmo nome continua com os usos e o desde de antes
  const antes = troca ? new Map((S.d.beneficios || []).filter(b => b.origem === s.origem && b.tipo !== 'milhas').map(b => [semAcento(b.nome), b])) : new Map();
  const novos = s.itens.filter(x => x.on).map(x => {
    const v = antes.get(semAcento(x.nome));
    const b = { id: v ? v.id : 'bn-' + uid(), nome: String(x.nome).slice(0, 60), origem: s.origem || x.origem || '', tipo: x.tipo, renova: x.tipo === 'vantagem' ? 'nunca' : x.renova, desde: (v && v.desde) || hj, usos: v && Array.isArray(v.usos) ? v.usos : [] };
    if (x.tipo !== 'vantagem') b.total = +x.total || 0;
    if (x.tipo === 'saldo') b.moeda = x.moeda === 'USD' ? 'USD' : 'BRL';
    if (x.obs) b.obs = String(x.obs).slice(0, 80);
    if (x.descricao) b.descricao = String(x.descricao).slice(0, 200);  // 1.75.0: o que é e o site
    if (/^https:\/\/\S+$/.test(x.url || '')) b.url = String(x.url).slice(0, 300);
    return b;
  });
  const metas = s.metas.filter(x => x.on).map(x => {
    const m = { id: 'mt-' + uid(), tipo: x.tipo, origem: s.origem || x.origem || '', valor: +x.valor || 0, ganha: String(x.ganha).slice(0, 60) };
    if (x.tipo !== 'investido') m.periodo = x.periodo === 'ano' ? 'ano' : 'mes';
    if (x.tipo === 'plano' && x.plano) m.plano = String(x.plano).slice(0, 40);
    if (x.trecho) m.trecho = String(x.trecho).slice(0, 160);
    return m;
  });
  const prox = s.proximo && s.proximo.on && String(s.origem).startsWith('conta:') ? { id: String(s.origem).slice(6), nivel: String(s.proximo.nivel).slice(0, 30), valor: +s.proximo.valor || 0 } : null;
  if (!novos.length && !metas.length && !prox) return;
  const nb = novos.length, nm = metas.length, sairam = troca && (nb || nm) ? velhosBen(s.origem) : 0;
  let ok = !nm ? (nb === 1 ? 'Benefício cadastrado' : `${nb} benefícios cadastrados`) : !nb ? (nm === 1 ? 'Oportunidade cadastrada' : `${nm} oportunidades cadastradas`)
    : `${plural(nb, 'benefício', 'benefícios')} e ${plural(nm, 'oportunidade', 'oportunidades')} cadastrados`;
  if (sairam) ok += `, no lugar ${sairam === 1 ? 'do de antes' : `dos ${sairam} de antes`}`;
  if (prox) ok = nb || nm ? `${ok}; próximo nível: ${prox.nivel}` : `Próximo nível: ${prox.nivel}`;
  const nivelNa = c => { if (c) { c.meta_nivel = prox.nivel; c.meta_valor = prox.valor; } };
  persistir(d => {
    // 1.77.0: com De onde vêm (e algo a cadastrar), os de antes daquela conta ou daquele fixo saem
    if (troca && (nb || nm)) {
      d.beneficios = d.beneficios.filter(b => !(b.origem === s.origem && b.tipo !== 'milhas'));
      d.metas = d.metas.filter(m => m.origem !== s.origem);
    }
    d.beneficios.push(...novos); d.metas.push(...metas);
    if (prox) for (const b of d.bancos) nivelNa((b.contas || []).find(c => c.id === prox.id));
  }, outro ? ADICIONADO : ok).then(r => {
    if (!r) return;
    if (prox && FB && FB.contas) nivelNa(FB.contas.find(c => c.id === prox.id));  // Editar banco, aberto embaixo, já com ele
    if (outro && BLER === s) {
      // a leitura de novo, limpa, com o mesmo De onde vêm e o mesmo foco (benefícios, oportunidades ou milhas)
      BLER = { etapa: 'entrada', origem: s.origem, texto: '', arquivo: null, itens: [], metas: [], erro: '', foco: s.foco, troca: false, so: s.so, form: false };
      return depoisDoOutro('#bler-txt');
    }
    if (s.achado) api.beneficiosAchadoTirar(s.achado).then(loteChegou).catch(() => {});  // 1.161.0: conferido, sai da lista
    fecharFolha(false, !s.form);  // 1.142.0: lido pelos quadrinhos do Novo benefício (ou da Nova oportunidade): fecha os dois
  });
}
// as milhas na prévia: a IA simulada, como a do servidor (milhas.simulados); o print e a página são exemplos inventados
const MILHAS_EXEMPLO = 'Programa Voa Mais\nSaldo: 12.300 milhas\nNível: Prata\nMilhas qualificáveis: 3.200\n2.000 milhas vencem em 30/06/2027';
const MILHAS_PAGINA = 'Ouro: 25.000 milhas qualificáveis\nBagagem extra de 23 kg\nEmbarque com prioridade\nCidade A – Cidade B: 7.500 milhas\nCidade A – Cidade C: 12.500 milhas\nCidade A – Cidade D: 30.000 milhas\nResgate no site ou no app, em Usar milhas';
function simMilhas(texto) {
  const out = {}, vant = [], res = [], como = [], venc = [];
  for (let ln of String(texto || '').split(/[\n;•]+/)) {
    ln = ln.trim();
    const n = semAcento(ln).replace(/[^a-z0-9: ]+/g, ' ').replace(/\s+/g, ' ').trim(), num = ln.match(/(\d{1,3}(?:\.\d{3})+|\d+)/), v = num ? +num[1].replace(/\./g, '') : 0;
    if (!n) continue;
    if (n.startsWith('programa ')) out.programa = ln.split(' ').slice(1).join(' ').trim();
    else if (n.startsWith('saldo') && v) out.saldo = v;
    else if (n.startsWith('nivel')) out.nivel = ln.split(':').pop().trim();
    else if (n.startsWith('milhas qualificav') && ln.includes(':') && v) out.qualificaveis = v;
    else if (n.includes('vencem') && v) { const d = ln.match(/(\d{2})\/(\d{2})\/(\d{4})/); if (d) venc.push({ qtd: v, data: `${d[3]}-${d[2]}-${d[1]}` }); }
    else if (n.includes('qualificav') && ln.includes(':') && v) out.proximo = { nivel: ln.split(':')[0].trim(), pede: v, unidade: n.includes('trecho') ? 'trechos' : 'milhas', trecho: ln.slice(0, 120) };
    else if (/\bmilhas\b/.test(n) && ln.includes(':') && v) res.push({ nome: ln.split(':')[0].trim(), milhas: v, trecho: ln.slice(0, 120) });
    else if (/^(resgate|troque|para trocar)/.test(n)) como.push(ln);
    else if (/bagagem|prioridade|sala vip|upgrade|assento|embarque/.test(n)) vant.push({ nome: ln.slice(0, 60), trecho: ln.slice(0, 120) });
  }
  if (venc.length) out.vencem = venc;
  if (vant.length) out.vantagens = vant;
  if (res.length) out.resgates = res.sort((a, b) => a.milhas - b.milhas);
  if (como.length) out.como = como;
  return out;
}
// a IA simulada da prévia: uma linha por benefício, como a do servidor (beneficios.simulados)
// o que a IA simulada "sabe" de um banco (o mesmo exemplo inventado do servidor, beneficios.EXEMPLO_MEMORIA)
const BEN_MEMORIA = 'Cashback de 1% nas compras no cartão\n2 acessos à sala VIP por ano\nSeguro viagem internacional\nPróximo nível: Ouro, a partir de R$ 250 mil investidos';
const BEN_EXEMPLO = '6 acessos à sala VIP por ano, com 1 acompanhante\nUS$ 100 em créditos de uso por mês\nSeguro viagem internacional\nAnuidade grátis com R$ 50 mil investidos';
// a linha que é uma condição para ganhar mais (investindo, gastando no cartão, um plano mais caro): oportunidade, não benefício
// o próximo nível da conta (1.74.2): "Próximo nível: Ouro, a partir de R$ 250 mil investidos" (beneficios.simulados)
const PROX_RE = /^pr[oó]ximo n[ií]vel:\s*([^,]+)/i;
function simProximo(texto) {
  for (let ln of String(texto || '').split(/[\n;•]+/)) {
    ln = ln.trim();
    const p = ln.match(PROX_RE), din = ln.match(/R\$\s?([\d.,]+)(\s*mil\b)?/);
    if (p && din) return { nivel: p[1].trim(), valor: numDinheiro(din[1]) * (din[2] ? 1000 : 1), trecho: ln.slice(0, 100) };
  }
  return null;
}
const ehLinhaMeta = (ln, n) => !PROX_RE.test(ln) && /R\$\s?[\d.,]+/.test(ln) && /\binvestid|\baplicad|\bgastando\b|\bgastar\b|^plano\b/.test(n);
function simMetas(texto) {
  const out = [];
  for (let ln of String(texto || '').split(/[\n;•]+/)) {
    ln = ln.trim();
    const n = semAcento(ln).replace(/[^a-z0-9]+/g, ' ').trim();
    if (!ehLinhaMeta(ln, n)) continue;
    const din = ln.match(/R\$\s?([\d.,]+)(\s*mil\b)?/), v = numDinheiro(din[1]) * (din[2] ? 1000 : 1);
    const tipo = /\binvestid|\baplicad/.test(n) ? 'investido' : /\bgast/.test(n) ? 'gasto' : 'plano';
    const ganha = /anuidade/.test(n) ? 'Sem anuidade' : /sala vip/.test(n) ? 'Sala VIP' : ln.replace(/\s*(por|com|gastando|gastar|a partir de)\s+R\$.*$/i, '').trim() || 'Benefício';
    const m = { tipo, valor: v, ganha: ganha.slice(0, 40), trecho: ln.slice(0, 100) };
    if (tipo !== 'investido') m.periodo = /\bpor ano\b|\bao ano\b/.test(n) ? 'ano' : 'mes';
    if (tipo === 'plano') m.plano = ln.replace(/\s+por\s+R\$.*$/i, '').trim().slice(0, 40);
    out.push(m);
  }
  return out;
}
function simBeneficios(texto) {
  const out = [];
  for (let ln of String(texto || '').split(/[\n;•]+/)) {
    ln = ln.trim();
    const n = semAcento(ln).replace(/[^a-z0-9]+/g, ' ').trim();
    if (ehLinhaMeta(ln, n) || PROX_RE.test(ln)) continue;  // a condição para ganhar mais é uma oportunidade (simMetas); o próximo nível, simProximo
    if (!n || /\b(anuidade|tarifa|mensalidade|preco)\b/.test(n)) continue;  // preço não é benefício
    const renova = /\bpor ano\b|\bao ano\b|\banua/.test(n) ? 'ano' : /\bpor mes\b|\bao mes\b|\bmensa/.test(n) ? 'mes' : 'nunca';
    const cond = ln.match(/com \d+ acompanhantes?/), qtd = n.match(/\b(\d+)\s+(acessos?|entradas?|usos?|visitas?)\b/), din = ln.match(/(US\$|R\$)\s?([\d.,]+)/);
    let b;
    if (/sala vip|lounge/.test(n)) b = qtd ? { nome: 'Sala VIP', tipo: 'contagem', total: +qtd[1], renova } : { nome: 'Sala VIP', tipo: 'vantagem', renova: 'nunca' };
    else if (din) b = { nome: /credito/.test(n) ? 'Créditos de uso' : 'Saldo', tipo: 'saldo', total: numDinheiro(din[2]), moeda: din[1] === 'US$' ? 'USD' : 'BRL', renova };
    else if (/seguro/.test(n)) b = { nome: /viagem/.test(n) ? 'Seguro viagem' : 'Seguro', tipo: 'vantagem', renova: 'nunca' };
    else if (/cashback/.test(n)) b = { nome: 'Cashback', tipo: 'vantagem', renova: 'nunca' };
    else if (/frete/.test(n)) b = { nome: 'Frete grátis', tipo: 'vantagem', renova: 'nunca' };
    else continue;
    if (cond) b.obs = cond[0];
    b.trecho = ln.slice(0, 100);
    out.push(b);
  }
  return out;
}

// o sensor da fatura de cada cartão (sensor.gerencia_fatura_banco_azul_ana): igual ao _id_cartao do integracao.py
function sensoresFatura() {
  const usados = new Set();
  return contas().filter(c => c.cartao).map(c => {
    const base = semAcento(nomeConta(c)).replace(/[^a-z0-9]+/g, '_').replace(/^_+|_+$/g, '') || 'cartao';
    const s = usados.has(base) ? `${base}_${String(c.id).toLowerCase().replace(/[^a-z0-9]/g, '').slice(-4)}` : base;
    usados.add(s);
    return ['sensor.gerencia_fatura_' + s, `a fatura do ${nomeConta(c)}: quando fecha e vence e o limite usado`];
  });
}
/* --------- Integrações: outros apps, IA, uso da IA e sensores */
function maisIntegracoes() {
  const a = S.d.ajustes, sens = a.sensores === true;
  // só os sensores que o servidor cria: o da IA com Usar IA ligado; o dos bens com o InventarIA respondendo. Como no
  // ResolvIA (1.72.0): a chave Criar sensores e, num quadro embaixo dela, cada sensor numa linha com o que mostra
  const lista = [
    ['sensor.gerencia_patrimonio', 'o patrimônio (com os bens nos atributos)'],
    ['sensor.gerencia_meu', 'o seu dinheiro'],
    ['sensor.gerencia_terceiros', 'o dinheiro de terceiros'],
    ['sensor.gerencia_rendimento_mensal', 'quanto rende por mês'],
    ['sensor.gerencia_saldo_caixa', 'o saldo em caixa'],
    ['sensor.gerencia_entradas_mes', 'o que entrou no mês'],
    ['sensor.gerencia_saidas_mes', 'o que saiu no mês'],
    ['sensor.gerencia_saldo_previsto_mes', 'quanto sobra ou falta no fim do mês e quando o caixa fica negativo'],
    ['sensor.gerencia_renda_comprometida', 'a parte da renda que vai em fixos, parcelas e assinaturas'],
    ['sensor.gerencia_proxima_conta', 'a próxima conta a pagar, com as dos 30 dias'],
    ['binary_sensor.gerencia_conta_vencida', 'ligado com uma conta vencida'],
    ...sensoresFatura(),
    ...(a.bens !== false && S.bens && S.bens.ok ? [['sensor.gerencia_bens', 'os bens da casa, com o valor de hoje']] : []),
    ...(iaOn() ? [['sensor.gerencia_ia_hoje', 'pedidos à IA hoje, com erros, limite e tokens estimados']] : []),
  ];
  // a ordem da família: os outros apps › CorrerIA › IA › Falar › Uso da IA › (as faturas por e-mail) › Sensores
  return cardOutrosApps(a) + cardBens(a) + cardCorreria(a) + cardIA() + (iaOn() ? cardMemoria() + cardFalar() + cardUsoIA() + cardEmail() + cardSenhas() : '') + cardEnergia() + cardSalarioHora() + cardCotacoes() + `
    <section class="card" id="sensores">${maisCab('activity', 'Sensores no Home Assistant')}
      ${linhaChave('sensores', sens, 'Criar sensores', 'O que o GerencIA acompanha aparece no Home Assistant, para usar em painéis e automações.')}
      ${sens ? `<div class="sub-op"><div class="sub-box sensor-list">${lista.map(([e, o]) => `<div class="sensor-row"><code>${e}</code><span>${esc(o)}</span></div>`).join('')}</div></div>` : ''}
    </section>`;
}

/* --------- Uso da IA (igual ao do InventarIA): hoje, 7 dias e o mês, gráfico por dia e as últimas chamadas */
// 1.183.0 (o dono: "tudo que chama a IA precisa ter um nome claro do que é"; "vale para todos os apps"): cada tipo diz o que é
const USO_TIPO = { beneficios: 'Ler benefícios', energia: 'Preço da energia (kWh)', milhas: 'Ler milhas', ofertas: 'Ler ofertas de investimento', promocoes: 'Promoções de assinaturas', caixa: 'Ler lançamentos', invest: 'Ler investimentos', holerite: 'Ler recibo de pagamento', precos: 'Conferir preço de assinatura', fala: 'Falar os lançamentos', voz: 'Passar a fala para texto', ler: 'Ler arquivo com IA', saldos: 'Atualizar investimentos', chat: 'Conversa por chat', whatsapp: 'Conversa no CorrerIA' };
const USO_RES = { ok: '', cota: 'recusado pelo limite', erro: 'erro' };  // 1.171.0: «cota» vira «limite»
const DIA_SEM = ['dom', 'seg', 'ter', 'qua', 'qui', 'sex', 'sáb'];
const milTokens = n => { n = +n || 0; return n >= 1e6 ? `${(n / 1e6).toLocaleString('pt-BR', { maximumFractionDigits: 1 })} mi` : n >= 1000 ? `${Math.round(n / 1000)} mil` : String(Math.round(n)); };
function quandoCurto(isoTxt) {
  const dt = new Date(isoTxt);
  if (isNaN(dt)) return '';
  const hm = dt.toLocaleTimeString('pt-BR', { hour: '2-digit', minute: '2-digit' });
  const k = iso(dt), hj = iso(hoje()), on = iso(new Date(hoje().getTime() - 864e5));
  return k === hj ? `hoje ${hm}` : k === on ? `ontem ${hm}` : `${k.slice(8, 10)}/${k.slice(5, 7)} ${hm}`;
}
// 1.169.0: o Claude e o Gemini do CorrerIA (central_ia.py): o mesmo nome em todos os apps
const IA_CENTRAL = { 'correria.claude': 'Claude pelo CorrerIA', 'correria.gemini': 'Gemini pelo CorrerIA' };
const usd = v => US + (v >= 0.01 ? v.toFixed(2) : v.toFixed(4)).replace('.', ',');
function nomeIA(id) {
  if (!id || id === 'padrão do Home Assistant') return 'Padrão do Home Assistant';
  if (IA_CENTRAL[id]) return IA_CENTRAL[id];
  const e = ((S.ia && S.ia.entidades) || []).find(x => x.id === id);
  return e ? e.nome : id === 'ai_task.simulada' ? 'IA simulada (teste)' : id.replace(/^[a-z_]+\./, '').replace(/_/g, ' ');
}
// 1.82.0: onde ver o consumo e o saldo de cada IA em uso (a de conversar, a de fotos e a de pesquisar), como nos outros apps
const site = (href, texto) => `<a href="${href}" target="_blank" rel="noopener noreferrer">${texto}</a>`;
const PROVEDORES_IA = [
  [/google|gemini/, () => `Gemini: veja o consumo e o limite no ${site('https://aistudio.google.com/', 'Google AI Studio')}, em Dashboard › Usage. O saldo fica em Billing.`],  // 1.171.0 (T4)
  [/openai|chatgpt|gpt/, () => `OpenAI: veja o consumo e o custo em ${site('https://platform.openai.com/usage', 'platform.openai.com/usage')}.`],
  [/anthropic|claude/, () => `Claude: veja o consumo e o custo no ${site('https://platform.claude.com/usage', 'Claude Console')}. O saldo fica em ${site('https://platform.claude.com/settings/billing', 'Billing')}.`],
];
// 1.169.0: o Claude e o Gemini pelo CorrerIA usam a chave de lá: o consumo e o limite de cada app ficam no CorrerIA.
// 1.171.0 (o dono: "quando coloquei as opções DIRETO na ia ele deixou somente aquele informativo lá embaixo, que é o certo
// … ajustar em todos os apps"): as IAs em uso são as de cada uso, como o ia_ent do servidor (a de ler fotos e a de
// pesquisar, vazias, são a de conversar). Todas pelo CorrerIA: só a nota do CorrerIA (as chamadas de antes não contam). A
// nota de cada provedor só para a IA que o app chama pelo Home Assistant; sem provedor conhecido, nenhuma (T5)
function provedoresIA(u) {
  const ents = ((S.ia && S.ia.entidades) || []).filter(e => !e.central), aj = S.d.ajustes;
  const conv = aj.ia_entidade || '', emUso = [conv, aj.ia_fotos || conv, aj.ia_pesquisa || conv];
  const todas = emUso.every(id => IA_CENTRAL[id]) ? emUso : [...emUso, ...((u && u.recent) || []).map(c => c.entity)];
  const central = todas.some(id => IA_CENTRAL[id]) ? '<p class="nota uso-nota">Claude e Gemini pelo CorrerIA: o consumo e o custo ficam no Uso da IA do CorrerIA; o limite de cada app, em Chaves para os apps.</p>' : '';
  const ids = todas.filter(id => !IA_CENTRAL[id]);
  if (!ids.length) return ondeVer(central);
  const de = id => { const e = ents.find(x => x.id === id); return e ? `${e.id} ${e.nome}` : (id || ''); };
  const acha = t => PROVEDORES_IA.filter(([re]) => re.test(String(t).toLowerCase()));
  let achados = acha(ids.map(de).join(' '));
  if (!achados.length) {  // na padrão do Home Assistant: o provedor das IAs de lá, se for um só
    const todos = new Set(ents.flatMap(e => acha(`${e.id} ${e.nome}`)));
    if (todos.size === 1) achados = [...todos];
  }
  return ondeVer(central + achados.map(([, nota]) => `<p class="nota uso-nota">${nota()}</p>`).join(''));
}
// 1.184.0 (o dono: "coloca isso dentro de uma sessão de informação retrátil para não aparecer sempre sem necessidade"): as notas de onde ver o consumo numa dobra, fechada de início
const ondeVer = notas => (notas ? `<details class="uso-onde"${S.usoOndeAberto ? ' open' : ''}><summary>${ic('chev', 'ic-s')}${ic('info', 'ic-s')}Onde ver o consumo e o saldo</summary>${notas}</details>` : '');
// 1.171.0 (o dono: "organizar isso aqui, olha a zona"): o custo dos pedidos pelo CorrerIA em três quadros, como os de cima,
// e a lista do mês por tipo, como o custoUso do CorrerIA; sem custo, nada
const usdCurto = n => n > 0 && n < 0.01 ? `menos de ${US}0,01` : US + (Math.round(n * 100) / 100).toFixed(2).replace('.', ',');
// 1.183.0 (o dono: "A lista é deste mês. O CorrerIA estima o custo… pode tirar isso de todos os apps"; "tem que aparecer
// App: XXX"): sem a nota embaixo, e cada linha com o nome do app, como no CorrerIA
// 1.184.0 (o dono, com o print do Custo pelo CorrerIA: "as opções de agrupar que ficaram excelentes no correria também precisam estar aqui, porque aqui também temos uso de IA específicos no app, claro que aqui onde for por App não precisa"): as linhas do mês, uma por tipo e IA (os pedidos de antes, sem a IA, ficam como «IA não anotada»), e o
// Agrupar por do CorrerIA sem o App (já é o próprio app): Tipo e IA, Tipo ou IA
const USO_IA_NOME = { claude: 'Claude', gemini: 'Gemini' };
function linhasCustoUso(tipos, nomeTipo, por) {
  const g = {};
  const somar = (k, ia, usd, tokens, chamadas) => {
    const nome = por === 'ia' ? (USO_IA_NOME[ia] ? `${USO_IA_NOME[ia]} pelo CorrerIA` : 'IA não anotada')
      : por === 'tipo' || !ia ? nomeTipo(k) : `${nomeTipo(k)} (${USO_IA_NOME[ia] || ia})`;
    const x = g[nome] || (g[nome] = { nome, usd: 0, tokens: 0, chamadas: 0 });
    x.usd += usd; x.tokens += tokens; x.chamadas += chamadas;
  };
  for (const [k, t] of tipos) {
    let u = +t.usd || 0, tk = +t.tokens || 0, ch = +t.chamadas || 0;
    for (const [ia, x] of Object.entries(t.ias || {})) {
      somar(k, ia, +x.usd || 0, +x.tokens || 0, +x.chamadas || 0);
      u -= +x.usd || 0; tk -= +x.tokens || 0; ch -= +x.chamadas || 0;
    }
    if (u > 0.0000005 || tk > 0) somar(k, '', Math.max(0, u), Math.max(0, tk), Math.max(0, ch));
  }
  return Object.values(g).sort((a, b) => b.usd - a.usd);
}
const USO_AGRUPAR = [['linha', 'Tipo e IA', 'list-checks'], ['tipo', 'Tipo', 'layers'], ['ia', 'IA', 'ia']];
const pedidosUso = n => (n > 0 ? ` · ${n} ${n === 1 ? 'pedido' : 'pedidos'}` : '');
// 1.184.0: o Agrupar por do custo fica no mesmo lugar da tela ao trocar (o dono, no CorrerIA: "quando clico no agrupar por
// ele fica mudando o scroll da tela e sobe pra cima")
function semPularUso(fazer) {
  const el = () => document.querySelector('#uso-ia .uso-agrupar'), a = el(), y0 = a ? a.getBoundingClientRect().top : null;
  fazer();
  const b = el();
  if (y0 != null && b) { const d = Math.round(b.getBoundingClientRect().top - y0); if (Math.abs(d) >= 2) window.scrollBy(0, d); }
}
function custoUso(u) {
  const v = [u.today, u.week, u.month].map(t => (t && t.custo_usd) || 0);
  if (!v.some(n => n > 0)) return '';
  const quadro = (k, n) => `<div class="uso-tile din"><span class="uk">${k}</span>${n > 0 && n < 0.01 ? '<span class="v">US$ 0</span><span class="s">menos de 1 centavo</span>' : `<span class="v">${usdCurto(n)}</span>`}</div>`;
  const tipos = Object.entries((u.month && u.month.custo_tipos) || {});
  const guardado = store.get('agrupar', {}).uso, por = USO_AGRUPAR.some(([k]) => k === guardado) ? guardado : 'linha';
  const linhas = linhasCustoUso(tipos, k => `GerencIA: ${USO_TIPO[k] || k}`, por);
  return `<div class="uso-sec">${ic('wallet', 'ic-s')}Custo pelo CorrerIA</div>
    <div class="uso-tiles">${quadro('Hoje', v[0])}${quadro('7 dias', v[1])}${quadro('Este mês', v[2])}</div>
    ${tipos.length ? `<div class="alto-lista uso-agrupar">${agruparHtml('uso', USO_AGRUPAR, por, k => `data-a="uso-por" data-v="${k}"`)}</div>` : ''}
    ${linhas.length ? `<ul class="uso-custo" aria-label="Custo neste mês">${linhas.map(x => `<li><b>${esc(x.nome)}</b><span class="v">${usdCurto(x.usd)}</span><span class="t">${milTokens(x.tokens)} tokens${pedidosUso(x.chamadas)}</span></li>`).join('')}</ul>` : ''}`;
}
function cardUsoIA() {
  const u = S.uso;
  let corpo;
  if (!u) corpo = faltaCartao('uso') || `<div class="status manual">Carregando…</div>`;
  else if (!u.today || !(u.days || []).length) corpo = `<div class="status manual">Sem dados de uso ainda.</div>`;
  else {
    const hojeK = u.days[u.days.length - 1].day;
    if (!S.usoSel || !u.days.some(x => x.day === S.usoSel)) S.usoSel = hojeK;
    const diaSem = k => DIA_SEM[new Date(k + 'T12:00:00').getDay()];
    const diaLongo = k => k === hojeK ? 'Hoje' : `${maiuscula(diaSem(k))}, ${k.slice(8, 10)}/${k.slice(5, 7)}`;
    const sub = t => t.quota ? `<span class="s alerta">${t.quota} ${t.quota > 1 ? 'recusados' : 'recusado'} pelo limite</span>` : t.errors ? `<span class="s alerta">${t.errors} com erro</span>` : `<span class="s">≈ ${milTokens(t.tokens)} tokens</span>`;
    const tile = (k, t) => `<div class="uso-tile"><span class="uk">${k}</span><span class="v">${t.calls || 0}</span>${sub(t)}</div>`;
    const max = Math.max(1, ...u.days.map(x => x.calls || 0));
    const barras = u.days.map(x => {
      const h = x.calls ? Math.max(4, Math.round(x.calls / max * 100)) : 0;
      const lab = `${diaLongo(x.day)}: ${plural(x.calls || 0, 'pedido', 'pedidos')}${x.errors ? `, ${x.errors} com erro` : ''}${x.quota ? `, ${x.quota} ${x.quota > 1 ? 'recusados' : 'recusado'} pelo limite` : ''}`;
      return `<button class="uso-bar" data-a="uso-dia" data-v="${esc(x.day)}" aria-pressed="${x.day === S.usoSel}" aria-label="${esc(lab)}" title="${esc(lab)}"><i style="height:${h}%"></i></button>`;
    }).join('');
    const sel = u.days.find(x => x.day === S.usoSel);
    const recentes = (u.recent || []).map(c => {
      const res = USO_RES[c.result] ?? c.result;
      return `<li><b>${esc(USO_TIPO[c.kind] || c.kind)}</b><span>${esc(nomeIA(c.entity))}</span>${res ? `<span class="r-erro">${esc(res)}</span>` : ''}
        <span class="t">${esc(String(c.seconds).replace('.', ','))} s · ≈ ${milTokens(c.tokens)} tokens${c.images ? ` · ${plural(c.images, 'anexo', 'anexos')}` : ''}${c.custo_usd > 0 ? ` · ${usd(c.custo_usd)}` : ''} · ${esc(quandoCurto(c.at))}</span>${c.error ? `<span class="uso-motivo">${esc(c.error)}</span>` : ''}</li>`;
    }).join('');
    // 1.189.0 (o dono: "Uso da IA nas configurações deixar em uma linha só ela inteira separando histórico e consultas em 2
    // colunas para melhor organização, vale para todos os apps"): no computador, o cartão na largura toda das Configurações,
    // o histórico (os números, as barras, o custo e as notas) à esquerda e os Últimos pedidos à direita, abertos de início
    const ultAberto = S.usoAberto ?? matchMedia('(min-width: 1000px)').matches;
    corpo = `<div class="uso-cols"><div class="uso-hist"><div class="uso-tiles">${tile('Hoje', u.today)}${tile('7 dias', u.week)}${tile('Este mês', u.month)}</div>
      <div class="uso-chart" role="group" aria-label="Pedidos à IA nos últimos 7 dias">${barras}</div>
      <div class="uso-dias" aria-hidden="true">${u.days.map(x => `<span>${x.day === hojeK ? 'hoje' : diaSem(x.day)}</span>`).join('')}</div>
      ${/* 1.192.0: só do outro dia escolhido: os números de hoje já estão no quadrinho */ sel.day === hojeK ? '' : `<p class="uso-cap" aria-live="polite">${diaLongo(sel.day)}: <b>${plural(sel.calls || 0, 'pedido', 'pedidos')}</b>${sel.errors ? `, ${sel.errors} com erro` : ''}${sel.quota ? `, ${sel.quota} ${sel.quota > 1 ? 'recusados' : 'recusado'} pelo limite` : ''}.</p>`}
      ${/* 1.184.0: sem o Em 7 dias (o dono: "agora que tem o agrupar que mostra token e número de pedidos, isso aqui me pareceu desnecessário… tirar fora esse em 7 dias de todos os apps") */ ''}
      ${custoUso(u)}
      ${provedoresIA(u)}</div>
      <div class="uso-cons"><details class="uso-ult"${ultAberto ? ' open' : ''}><summary>${ic('chev', 'ic-s')}${ic('clock', 'ic-s')}Últimos pedidos${(u.recent || []).length ? ` (${u.recent.length})` : ''}</summary><ul>${recentes || '<li>Nenhum pedido.</li>'}</ul></details></div></div>`;
    // 1.171.0 (o dono, com o print do Uso da IA do CorrerIA: "organizar isso aqui, olha a zona"; "gostei, pode seguir assim no
    // uso da ia para todos os apps"): como o cardUso do CorrerIA, cada parte com o título dela e o seu vão: os números, as
    // barras com o dia embaixo, Em 7 dias com os tipos, o Custo pelo CorrerIA (só com custo), as notas e os Últimos pedidos
    // 1.171.0 (o dono: "esse ultimas chamadas está fora do padrão do correria, alem disso deixa ele lá no final, abaixo do
    // ultimo texto informativo"): os Últimos pedidos por último no cartão, depois das notas, como no CorrerIA
  }
  // 1.171.0 (T3 da revisão de textos): o texto de cima diz para que serve; o «≈» dos números já diz que é estimado
  return `<section class="card" id="uso-ia">${maisCab('chart-column', 'Uso da IA')}
    ${maisLead('Quantas vezes o app usou a IA, dia a dia.')}
    ${corpo}</section>`;
}

/* 1.185.0 (o dono: "na tela de gráficos do gerencia também ter o uso da IA igual você tá fazendo no inventaria e correria"): o
   cartão Uso da IA dos Gráficos, o do CorrerIA 1.152.2 (o cardUsoIAG) e o do InventarIA 1.207.0. Em cima, o custo do mês (com
   a previsão até o fim do mês), os tokens com os pedidos ao CorrerIA e o de hoje (com os 7 dias); embaixo, meio a meio (numa
   tela estreita, um embaixo do outro), o Custo por tipo (no lugar do Custo por app do CorrerIA: aqui é um app só) e o Claude e
   o Gemini; o Tokens por tipo sozinho embaixo dos dois, na largura do cartão, com o nome inteiro (o dono, no CorrerIA: "tokens
   por tipo deixa sozinho abaixo dos dois para não cortar os nomes"). Os nomes são os do custo do Uso da IA («GerencIA: …»
   e o Agrupar por › IA); as cores, só as do tema. Sem custo neste mês (ou com a IA desligada), sem o cartão. Os números são os do
   Uso da IA (S.uso, o /api/ia/uso), lidos ao abrir os Gráficos (no render). */
function cardUsoIAG(u) {
  const m = u && u.month, tipos = Object.entries((m && m.custo_tipos) || {});
  if (!iaOn() || !m || !(+m.custo_usd > 0) || !tipos.length) return '';
  const agora = new Date(), nDias = new Date(agora.getFullYear(), agora.getMonth() + 1, 0).getDate();
  const tokens = tipos.reduce((s, [, t]) => s + (+t.tokens || 0), 0);
  // os pedidos ao CorrerIA neste mês (as entidades dele, também pelo nome)
  const central = e => !!IA_CENTRAL[e] || Object.values(IA_CENTRAL).includes(e);
  const pedidos = Object.entries(m.entities || {}).reduce((s, [e, n]) => s + (central(e) ? +n || 0 : 0), 0);
  const tile = (k, v, s) => `<div class="uso-tile din"><span class="uk">${k}</span><span class="v">${esc(v)}</span><span class="s">${s}</span></div>`;
  const soma = val => Object.entries(tipos.reduce((g, [k, t]) => { const n = `GerencIA: ${USO_TIPO[k] || k}`; g[n] = (g[n] || 0) + val(t); return g; }, {}))
    .filter(([, v]) => v > 0).sort((a, b) => b[1] - a[1]);
  const barra = (n, max) => `<span class="iag-bar" aria-hidden="true"><i style="width:${max > 0 ? Math.max(n > 0 ? 3 : 0, Math.round(n / max * 100)) : 0}%"></i></span>`;
  const nomeIAG = k => esc(k).replace(/\S*-\S*/g, w => `<span class="iag-nq">${w}</span>`);  // o que tem hífen fica inteiro
  const barras = (rot, lin, fmt) => `<ul class="iag-barras" aria-label="${rot}">${lin.map(([k, v]) => `<li><span class="iag-n">${nomeIAG(k)}</span>${barra(v, lin[0][1])}<span class="iag-v">${fmt(v)}</span></li>`).join('')}</ul>`;
  // cada bloco com o título de um grupo dentro do cartão (o .lbl com o ícone, como o do Filtros)
  const bloco = (icone, titulo, corpo, cls = '') => `<div class="iag-b${cls}"><div class="lbl">${ic(icone, 'ic-s')}${titulo}</div>${corpo}</div>`;
  const porIA = linhasCustoUso(tipos, k => k, 'ia').filter(x => x.usd > 0), totIA = porIA.reduce((s, x) => s + x.usd, 0) || 1;
  const corIA = n => (n.startsWith('Claude') ? 'iag-c' : n.startsWith('Gemini') ? 'iag-gem' : 'iag-o');
  const mes = +m.custo_usd || 0;
  return cxSec('uso_ia', 'ia', 'Uso da IA', `<div class="uso-tiles iag-ts">${tile('Custo do mês', usdCurto(mes), `previsão: ${usdCurto(mes / agora.getDate() * nDias)}`)}${tile('Tokens do mês', milTokens(tokens), plural(pedidos, 'pedido', 'pedidos'))}${tile('Hoje', usdCurto(+(u.today && u.today.custo_usd) || 0), `7 dias: ${usdCurto(+(u.week && u.week.custo_usd) || 0)}`)}</div>
    <div class="iag-graf">
      ${bloco('wallet', 'Custo por tipo', barras('Custo por tipo', soma(t => +t.usd || 0), usdCurto))}
      ${bloco('ia', 'Claude e Gemini', `<div class="iag-div" aria-hidden="true">${porIA.map(x => `<i class="${corIA(x.nome)}" style="flex:${Math.max(1, Math.round(x.usd / totIA * 100))}"></i>`).join('')}</div>
        <ul class="iag-leg">${porIA.map(x => `<li><i class="${corIA(x.nome)}" aria-hidden="true"></i><span>${esc(x.nome)} · ${usdCurto(x.usd)} (${Math.round(x.usd / totIA * 100)}%)</span></li>`).join('')}</ul>`)}
      ${bloco('chart', 'Tokens por tipo', barras('Tokens por tipo', soma(t => +t.tokens || 0), milTokens), ' iag-larga')}
    </div>`, '', false, 'g-');
}

/* --------- Dados */
function maisDados() {
  // Exportar como no InventarIA, no ResolvIA e no CronologIA: uma linha por arquivo, o que ele tem e o botão
  // 1.192.0: com os dados que não abriram, o Exportar e o Criar backup guardariam a casa vazia: desligados, com o porquê em cima
  const ruim = S.d.dados.nao_abriu, dono = administra(), criar = `<button class="btn pri" data-a="backup"${ruim ? ' disabled' : ''}>${ic('archive')}Criar backup</button>`;
  const exp = (fmt, icone, titulo, texto, rotulo) => `<li><div class="ot">${tituloLinha(icone, titulo)}<span>${texto}</span></div>${DEMO || ruim
    ? `<button class="btn peq" data-a="demo-arq"${ruim ? ' disabled' : ''}>${ic('download', 'ic-s')}${rotulo}</button>`
    : `<a class="btn peq" href="api/export/${fmt}" download>${ic('download', 'ic-s')}${rotulo}</a>`}</li>`;
  return `${ruim ? `<section class="card" id="nao-abriu">${maisCab('alert', 'Os dados não abriram')}
      ${maisLead(naoAbriu())}${maisLead('Até lá, o Exportar e o Criar backup ficam desligados, para não guardar uma cópia vazia.')}</section>
    ` : ''}<section class="card" id="exportar">${maisCab('download', 'Exportar')}
            <ul class="opts">
        ${exp('lancamentos', 'receipt', 'Lançamentos (CSV)', 'Um lançamento por linha, para Excel ou Google Planilhas.', 'Baixar CSV')}
        ${exp('csv', 'trend', 'Investimentos (CSV)', 'Um investimento por linha.', 'Baixar CSV')}
        ${exp('json', 'braces', 'Dados completos (JSON)', 'Todos os campos.', 'Baixar JSON')}
        ${exp('zip', 'archive', 'Tudo (ZIP)', `Dados, planilhas e imagens.${dono ? ' É o que o Importar traz de volta.' : ''} As chaves das Integrações não vão junto.`, 'Baixar ZIP')}
      </ul></section>
    <section class="card" id="backup">${maisCab('archive', 'Backup na pasta share')}
      ${maisLead('Cópia completa em <code>share/gerencia</code>. Os backups do Home Assistant também incluem o GerencIA.')}
      ${dono ? `<div class="btns-2 bk-acoes">${criar}<button class="btn" data-a="ver-backups">${ic('archive-restore')}Ver backups</button></div>` : criar}
      ${linhaChave('backup_auto', S.d.ajustes.backup_auto !== false, 'Criar backup sozinho', 'Um por semana. Ficam os 10 últimos.', undefined, ruim)}</section>
    ${dono ? `<section class="card" id="importar">${maisCab('upload', 'Importar')}
      ${maisLead('Um .zip ou .json exportado pelo GerencIA. Antes, o app guarda uma cópia do que existe hoje.')}
      <button class="btn" data-a="importar">${ic('upload')}Escolher arquivo</button></section>
    <section class="card" id="versoes">${maisCab('archive-restore', 'Versões anteriores')}
      ${maisLead('O app guarda uma cópia sozinho enquanto você usa e antes de importar, restaurar ou começar do zero.')}
      <button class="btn" data-a="versoes">${ic('archive-restore')}Ver versões</button></section>` : ''}
    <section class="card" id="onde">${maisCab('database', 'Onde ficam os dados')}
      ${maisLead('Na pasta <code>/data</code> do app, que entra no backup do Home Assistant. Sem internet, só os índices, a IA e as dicas param.')}</section>
    ${dono ? `<section class="card" id="zerar">${maisCab('trash', 'Começar do zero')}
      ${maisLead('Apaga os lançamentos, os fixos, os investimentos, os bancos, os benefícios, a conversa com a IA e as faturas do e-mail para conferir. As configurações ficam. Antes, o app guarda uma cópia em Versões anteriores.')}
      <button class="btn perigo" data-a="apagar-tudo">${ic('trash')}Apagar tudo</button></section>` : ''}`;
}
const tamanhoTxt = n => n >= 1048576 ? `${(n / 1048576).toLocaleString('pt-BR', { maximumFractionDigits: 1 })} MB` : `${Math.max(1, Math.round(n / 1024))} KB`;

/* --------- Aparência */
function maisAparencia() {
  const a = S.d.ajustes, cor = corAppAtual(), tema = temaAqui();
  return `<section class="card" id="tema">${maisCab('contrast', 'Tema')}
      ${maisLead('Cada aparelho guarda a sua escolha.')}
      <div class="seg temas" role="radiogroup" aria-label="Tema">${[['auto', 'Sistema', 'smartphone'], ['claro', 'Claro', 'sun'], ['escuro', 'Escuro', 'moon']].map(([k, n, i]) =>
        `<button role="radio" aria-checked="${tema === k}" class="${tema === k ? 'on' : ''}" data-a="tema" data-v="${k}">${ic(i)}<span>${n}</span></button>`).join('')}</div></section>
    <section class="card" id="cor">${maisCab('palette', 'Cor do app')}
      ${maisLead('Vale para todos os aparelhos.')}
      ${linhaChave('cor_dia', corDiaOn(), 'Cor do dia', 'Muda a cor do app todo dia.')}
      ${etiquetasCor(cor, 'cor', 'Cor do app')}</section>`;
}

/* --------- Opções: o jeito de o app funcionar, para a casa toda */
function maisOpcoes() {
  const a = S.d.ajustes;
  return `<section class="card" id="op-inicio">${maisCab('clock', 'Agora')}
      ${linhaChave('dicas', a.dicas !== false, 'Dicas de economia', iaOn() ? 'No Agora, os planos anuais mais baratos e as categorias acima da média.'
        : 'No Agora, as categorias acima da média. Os planos anuais precisam da IA.')}</section>
    ${opcoesDicas()}
    ${opcoesEmail()}
    <section class="card" id="op-caixa">${maisCab('fluxo', 'Fluxo de caixa')}
      ${linhaChave('prever_dia', a.prever_dia !== false, 'Prever o dia a dia', `Os próximos meses somam a média do dia a dia, ${brl(mediaVariaveis(), 0)} por mês, além dos fixos, das parcelas e das faturas.`)}
      ${opcoesFecha()}</section>
    <section class="card" id="op-invest">${maisCab('wallet', 'Investimentos')}
      ${linhaChave('corrigir', a.corrigir !== false, 'Corrigir valores pelo rendimento', 'Mostra quanto cada investimento vale hoje, pelo rendimento. A renda variável fica com o último valor que você pôs.')}
      ${linhaChaveIdx(S.d.indices)}</section>
    ${cardPerdaBens()}
    ${opcoesOport()}
    ${opcoesBen()}
    ${opcoesAtalho()}`;
}
/* 1.150.0: O mês fecha (no Fluxo de caixa): no último dia, num dia fixo ou no dia em que o salário entra. Embaixo, de que
   dia a que dia vai o mês de agora e o que isso muda. */
const FECHA_OPS = [['ultimo', 'No último dia', 'calendar'], ['dia', 'Num dia fixo', 'calendar-days'], ['salario', 'No salário', 'wallet']];
function opcoesFecha() {
  const a = S.d.ajustes, modo = ['dia', 'salario'].includes(a.mes_fecha) ? a.mes_fecha : 'ultimo';
  const seg = `<div class="seg comp-seg" role="radiogroup" aria-label="O mês fecha">${FECHA_OPS.map(([k, n, i]) =>
    `<button class="${k === modo ? 'on' : ''}" role="radio" aria-checked="${k === modo}" data-a="comp-modo" data-v="${k}">${ic(i, 'ic-s')}${n}</button>`).join('')}</div>`;
  let h = `<div class="comp-campo"><div class="linha-sw sem-sw"><div>${tituloLinha('calendar-days', 'O mês fecha')}<span>O Caixa, o Fluxo e o Fim do mês contam o mês até esse dia.</span></div></div>${seg}`;
  if (modo === 'ultimo') return h + '</div>';
  let sub = '';
  if (modo === 'dia') {
    const d = fechaCfg().dia;
    sub = `<div class="campo">${rotuloCampo('calendar', 'Dia', 'comp-dia')}<select class="inp" id="comp-dia" data-comp="dia" aria-label="Dia em que o mês fecha">${
      Array.from({ length: 28 }, (_, k) => k + 1).map(n => `<option value="${n}"${n === d ? ' selected' : ''}>Dia ${n}</option>`).join('')}</select></div>`;
  } else {
    const recs = recebimentosFixos(), v = a.mes_fixo || '';
    sub = recs.length ? `<div class="campo">${rotuloCampo('repeat', 'Recebimento', 'comp-rec')}<select class="inp" id="comp-rec" data-comp="fixo" aria-label="Recebimento do salário">
        <option value=""${recs.some(r => r.id === v) ? '' : ' selected'}>Escolha</option>${recs.map(r => `<option value="${esc(r.id)}"${r.id === v ? ' selected' : ''}>${esc(r.descricao || 'Recebimento')} · todo dia ${+r.dia || 1}</option>`).join('')}</select></div>`
      : `<p class="nota">Cadastre o salário como um recebimento fixo, em Mais › Fixos, para escolher aqui.</p>`;
  }
  if (compOn()) {
    const ym = compHoje(), fim = fimComp(ym), nm = MESES_LONGOS[+ym.slice(5) - 1];
    sub += `<p class="comp-ex">${ic('info', 'ic-s')}<span>Agora: <b>${maiuscula(nm)}, de ${faixaComp(ym)}</b>. ${fechaCfg().modo === 'salario'
      ? `O salário que entra em ${diaMes(fim)} paga o que vence até lá: entra em ${nm}.` : `O que vence até ${diaMes(fim)} entra em ${nm}.`}</span></p>`;
  }
  return h + subOpcoes(sub) + '</div>';
}
// Atalho no celular (igual em todos os apps da família): o caminho do app no Home Assistant, para um ícone na tela inicial
// que abre o app direto (Atalho fixado do app do Home Assistant no Android). Fora do Home Assistant, não aparece.
function opcoesAtalho() {
  if (!S.atalho) return '';
  return `<section class="card" id="op-atalho">${maisCab('smartphone', 'Atalho no celular')}
    ${maisLead('Um ícone na tela inicial do celular que abre o GerencIA direto.')}
    <ol class="passos"><li>No app do Home Assistant: <b>Configurações › Aplicativo complementar › Gerenciar atalhos</b>.</li><li>Em <b>Atalho fixado</b>, escolha o tipo <b>Painel</b> e cole o <b>Caminho</b> abaixo.</li></ol>
    <div class="campo"><label class="lbl" for="op-atalho-c">Caminho</label><div class="copiar"><input id="op-atalho-c" class="inp" readonly value="${esc(S.atalho)}"><button class="btn out" data-a="copiar" data-v="op-atalho-c">${ic('copy', 'ic-s')}Copiar</button></div></div></section>`;
}
// Copiar: em http o navegador não deixa (sem área de transferência): o texto fica selecionado e o aviso explica
async function copiarCampo(id) {
  const inp = document.getElementById(id);
  if (!inp) return;
  inp.focus(); inp.select();
  try {
    if (!navigator.clipboard) throw new Error('sem área de transferência');
    await navigator.clipboard.writeText(inp.value);
    toast('Copiado');
  } catch (e) { toast('Toque e segure no texto para copiar'); }
}

/* Dicas de economia: conferir sozinho (todo dia, no horário) e avisar no celular, como o aviso de prazos do ResolvIA:
   o aviso vai para as pessoas escolhidas, nos celulares ligados a elas no Home Assistant (Configurações › Pessoas).
   Os planos anuais são conferidos pela IA: sem ela (ou com as dicas desligadas), a seção some. */
function opcoesDicas() {
  const a = S.d.ajustes;
  if (a.dicas === false || !iaOn()) return '';
  const auto = a.dicas_auto !== false, aviso = a.dicas_aviso === true, freq = DICAS_FREQ[a.dicas_freq] ? a.dicas_freq : numeroOutro(a.dicas_freq, 'dias') || 'mes';
  let h = `<section class="card" id="op-dicas">${maisCab('percent', 'Dicas de economia')}
    ${maisLead('A IA confere as assinaturas e mostra no Agora onde dá para economizar.')}
    ${linhaChave('dicas_auto', auto, 'Conferir sozinho', 'O app confere cada assinatura nova assim que você a põe.')}`;
  // de quanto em quanto tempo, como as escolhas do ResolvIA (a assinatura nova é conferida logo)
  if (auto) h += subOpcoes(escolhaDias('dicas_freq', 'dicas-freq', Object.entries(DICAS_FREQ).map(([k, [t]]) => [k, t]), freq, 'De quanto em quanto tempo', 'A cada', ' op-freq'));
  h += linhaChave('dicas_aviso', aviso, 'Avisar no celular', 'Avisa quando aparece uma dica nova.');
  if (aviso) h += subOpcoes(quemRecebe());
  return h + '</section>';
}
// Faturas por e-mail: o aviso no celular quando uma fatura fica pronta para conferir (como o das dicas)
function opcoesEmail() {
  if (!emailOn()) return '';
  const aviso = S.d.ajustes.email_aviso === true;
  return `<section class="card" id="op-email">${maisCab('mail', 'Faturas por e-mail')}
    ${maisLead('A IA lê a fatura que chega por e-mail e deixa para você conferir no Agora.')}
    ${linhaChave('email_aviso', aviso, 'Avisar no celular', 'Avisa quando uma fatura do e-mail fica pronta para conferir.')}
    ${aviso ? subOpcoes(quemRecebe('email_para', true, 'email')) : ''}</section>`;
}
// 1.71.0 (padrão da família): o que só vale com a chave de cima ligada fica num quadro recuado, logo abaixo dela
const subOpcoes = corpo => `<div class="sub-op"><div class="sub-box">${corpo}</div></div>`;
// 1.192.0 (o dono, com o Pular feriados solto na rotina do CronologIA: "pular feriado deve ser retraivel, colocar em um retraivel
// Opções no final da tela"; "sempre vale para todos"): numa janela, a chave que não é de um campo fica no campo Opções, o último
// antes do pé, no quadro recuado; fechado, ele diz as que estão ligadas
const campoOpcoes = linhas => `<div class="campo" data-opcoes><div class="lbl">Opções</div>${subOpcoes(linhas)}</div>`;
const DICAS_FREQ = { semana: ['Toda semana', 7], quinzena: ['A cada 15 dias', 15], mes: ['Todo mês', 30] };
// 1.192.0: a frequência das dicas é uma das três ou, no Outro, os dias (os de uma das três voltam a ser ela)
const freqDicas = v => DICAS_FREQ[v] ? v : Object.keys(DICAS_FREQ).find(k => DICAS_FREQ[k][1] === +v) || +v;
function quemRecebe(chave = 'dicas_para', testar = true, tipo = '') {
  const P = S.avisoPessoas;
  if (P === undefined && !FALTA.has('pessoas')) carregarPessoasAviso();
  const para = new Set(S.d.ajustes[chave] || []);
  const eu = P && P.pessoas ? P.pessoas.find(p => p.eu) : null;
  const porque = !P || !P.pessoas ? (P && P.erro) || '' : !eu ? 'Sua conta não está ligada a uma pessoa no Home Assistant (Configurações › Pessoas).' : !eu.celular ? 'Nenhum celular ligado a você no Home Assistant.' : '';
  let h = `<div class="campo"><label>${ic('users', 'ic-s')}Quem recebe</label>`;
  if (P === undefined) h += faltaCartao('pessoas') || `<p class="nota">Procurando as pessoas da casa…</p>`;
  else if (!P || !P.pessoas) h += `<p class="nota">${esc((P && P.erro) || 'Não consegui ver as pessoas da casa.')}</p>`;
  else if (!P.pessoas.length) h += `<p class="nota">Nenhuma pessoa da casa no Home Assistant.</p>`;
  else {
    // 1.192.0: os botões das pessoas de todo o app (o .chip, com a cor de cada uma), o «sem celular» embaixo do nome
    h += `<div class="chips c2">${P.pessoas.map(p => { const c = hexDaCor(p.cor), on = para.has(p.id); return `<button class="chip quem-p${on ? ' on' : ''}${c ? ' pcor' : ''}" data-a="aviso-pessoa" data-k="${chave}" data-v="${esc(p.id)}" aria-pressed="${on}"${c ? ` style="--c:${c}"` : ''}>${c ? '<span class="bol"></span>' : ic('user', 'ic-s')}<span>${esc(p.nome)}${p.celular ? '' : '<small>sem celular</small>'}</span></button>`; }).join('')}</div>`;
    const sem = P.pessoas.filter(p => para.has(p.id) && !p.celular).map(p => p.nome);
    if (sem.length) h += `<p class="nota">Sem celular para ${esc(juntarE(sem))}: ligue o celular à pessoa no Home Assistant.</p>`;
  }
  // 1.171.0 (a skill textos, regra 6): o porquê do Testar desligado numa nota embaixo, com os textos do CorrerIA (no celular o
  // title não aparece)
  return h + '</div>' + (testar ? `<button class="btn out op-testar" data-a="aviso-testar"${tipo ? ` data-v="${tipo}"` : ''}${eu && eu.celular ? '' : ' disabled'}>${ic('send')}Testar no meu celular</button>${porque ? `<p class="nota op-porque">${esc(porque)}</p>` : ''}` : '');
}
function carregarPessoasAviso() {
  if (S.avisoPedido) return S.avisoPedido;
  S.avisoPedido = api.avisoPessoas().then(r => (S.avisoPessoas = r), e => { faltou('pessoas', e, carregarPessoasAviso); return { pessoas: null }; })
    .then(r => { S.avisoPedido = null; if (S.ui.maisTela === 'config') render(); return r; });
  return S.avisoPedido;
}

/* ------------------------------------------------------------------ folhas (bottom sheets) */
// Cada folha (e a câmera) ocupa um nível no histórico: o Voltar do celular fecha só o de cima.
// Uma folha aberta "por cima" (Escolher fotos ou PDF a partir da Nova despesa) volta para a de baixo ao fechar.
let FOLHA = null, PILHA = [];
const nivelHist = () => { try { return (history.state && history.state.g) || 0; } catch (e) { return 0; } };
const nivel = () => (CAM ? CAM.h : FOLHA ? FOLHA.h : 0);
// O Voltar que o app pede (history.go) chega depois, num popstate. Uma folha aberta antes disso (salvou uma e já abriu
// outra) marcaria o histórico na entrada velha e o popstate a fecharia: ela espera o Voltar chegar para marcar a dela.
let VOLTA = null, MARCAR = null, VOLTA_T = 0, TELA_PEND = false;  // TELA_PEND: a entrada de uma tela de Mais espera o Voltar que o app pediu
const nivelAgora = () => (VOLTA !== null ? VOLTA : nivelHist());
function voltarHist(h) {
  if (MARCAR !== null && h < MARCAR) MARCAR = null;  // a folha que esperava já fechou: nada a marcar
  const g = nivelAgora();
  if (g <= h) return;
  try { history.go(h - g); } catch (e) { return; }
  VOLTA = h;
  clearTimeout(VOLTA_T);
  VOLTA_T = setTimeout(chegouVolta, 1000);  // se o popstate não vier
}
function chegouVolta() {
  clearTimeout(VOLTA_T);
  VOLTA = null;
  const m = MARCAR;
  MARCAR = null;
  if (m !== null && nivel() >= m) marcarHist(m);
  // 1.120.1: a tela de Mais aberta enquanto o Voltar não chegava (o caminho do painel com uma janela aberta) ganha a entrada agora
  if (TELA_PEND) { TELA_PEND = false; marcarTela(); return true; }
  return m !== null;
}
function marcarHist(h) {
  if (VOLTA !== null) { MARCAR = h; return; }
  // a entrada de agora já é desse nível (a câmera acabou de fechar e a folha entra no lugar dela): só troca
  try { if (nivelHist() >= h) history.replaceState({ folha: 1, g: h }, ''); else history.pushState({ folha: 1, g: h }, ''); } catch (e) { /* ok */ }
}
// 1.199.0: o que rola na janela: o corpo dela (o pé fica preso embaixo) ou, com a tela baixa (o teclado aberto), ela inteira
const rolaFolha = el => { const c = $('.folha-corpo', el); return c && getComputedStyle(c).overflowY === 'visible' ? c.parentElement : c; };
function abrirFolha(montar, aoFechar, sobre) {
  const root = $('#folhas');
  for (const k in DC) delete DC[k]; // uma janela nova abre com os meses dos campos de data fechados
  if (sobre && FOLHA) {
    const c = rolaFolha(root);
    FOLHA.scroll = c ? c.scrollTop : 0;
    PILHA.push(FOLHA);
    FOLHA = { montar, aoFechar, h: FOLHA.h + 1 };
    pintarFolha(0);
    marcarHist(FOLHA.h);
    return;
  }
  fecharFolha(true);
  root.innerHTML = `<div class="veu" data-a="fechar"></div><section class="folha" role="dialog" aria-modal="true" tabindex="-1"></section>`;
  FOLHA = { montar, aoFechar, h: Math.max(1, nivelAgora()) };
  pintarFolha();
  requestAnimationFrame(() => { $('.veu', root).classList.add('on'); $('.folha', root).classList.add('on'); });
  marcarHist(FOLHA.h);
}
// 1.71.0 (padrão da família): o título de toda janela com o ícone, como as seções. A janela pode dizer o seu (icone);
// senão, vem das palavras do título (a primeira regra que bate)
const ICONE_FOLHA = [[/^Apagar/, 'trash'], [/^Restaurar|^Versões/, 'archive-restore'], [/^Importar/, 'upload'], [/Falar/, 'mic'],
  [/^Conversa$/, 'chat'], [/^Colar/, 'clipboard-paste'], [/^Escolher fotos|^Imagem/, 'image'], [/IA|^Lendo/, 'ia'],
  [/^Confirmar/, 'check'], [/fatura|^Pagar/, 'card'], [/saldo/i, 'wallet'], [/categoria/, 'tag'], [/banco/i, 'bank'],
  [/oportunidade/i, 'target'], [/milhas/i, 'plane'], [/benefício/i, 'gift'], [/^Aplicar/, 'plus'], [/^Transferir/, 'swap'],
  [/^Horizonte/, 'trend'], [/^Período/, 'calendar'], [/^Adicionar/, 'plus'], [/^Revisar|^Conferir/, 'list-checks'],
  [/remetente|E-mail|@/, 'mail'], [/fix[oa]/, 'repeat'], [/senha/i, 'lock'], [/^Bens/, 'sofa'], [/investimento|Aporte|aporte/, 'trend'],
  [/recebimento|Recebimento/, 'plus'], [/despesa|Despesa|parcela/, 'minus'], [/plano anual/, 'percent']];
// e a janela de uma caixa de seleção (selectsheet.js), com o ícone do que se escolhe (sem um, o do título da caixa)
const ICONE_CAIXA = { 'lf-vinc': 'receipt', categoria: 'tag', contasel: 'bank', existente: 'trend', 'iae-tipo': 'layers', 'iae-idx': 'percent',
  'frem-fixo': 'repeat', 'op-hora': 'clock', nivel: 'gift', cartao_nivel: 'card', 'ia-ent': 'chat', 'ia-fotos': 'camera', 'ia-pesquisa': 'search' };
if (window.__selectSheet) window.__selectSheet.icon = sel => {
  const k = ICONE_CAIXA[sel.id] || ICONE_CAIXA[sel.dataset.iai] || ICONE_CAIXA[sel.dataset.iav] || ICONE_CAIXA[sel.dataset.fbcs];
  return k ? ic(k) : null;
};
// 1.72.0: o título de cada campo de uma janela (e de Mais) com o ícone pequeno antes, pelas palavras dele, quando o
// campo ainda não traz o seu (o padrão da família: todo título de linha com ícone)
const ICONE_CAMPO = [[/^opções$/i, 'toggle-right'], [/^cor\b/i, 'palette'], [/^repetir|^a cada/i, 'repeat'], [/^o que se junta/i, 'plane'], [/^pede$/i, 'target'], [/^você tem$/i, 'check'], [/^nível do cartão/i, 'card'], [/^lançar todos/i, 'bank'], [/^no correria/i, 'chart-column'], [/^nível|^próximo nível/i, 'gift'], [/^descont/i, 'percent'], [/como pagou|onde entrou|de onde sai|^no caixa/i, 'wallet'], [/^situação/i, 'check'],
  [/^liquidez/i, 'clock'], [/^vale para/i, 'mail'], [/^valor em/i, 'calendar'], [/^o que fazer/i, 'list-checks'], [/fim de semana/i, 'calendar'],
  [/^atalhos/i, 'zap'], [/ganha/i, 'gift'], [/investi/i, 'trend'], [/de onde v/i, 'bank'], [/a partir de|vale até/i, 'calendar'],
  [/^renova/i, 'repeat'], [/^imagens/i, 'image'], [/^como\b(?!\s+(é|pagou))/i, 'blocks'], [/^fotos/i, 'image'], [/^o que é/i, 'info'], [/senha/i, 'lock'], [/milhas/i, 'plane'], [/taxa|%|índice/i, 'percent'], [/página|endereço|link|^site/i, 'external-link'],
  [/cole|mensagem/i, 'clipboard-paste'], [/valor|quanto|r\$|rendimento|cobrança|saldo|limite|preço|moeda/i, 'wallet'],
  [/meses|anos|data|vence|venc|fecha|dia\b|quando|período/i, 'calendar'], [/hor[aá]/i, 'clock'], [/banco|conta\b/i, 'bank'],
  [/cartão|cartões|fatura/i, 'card'], [/fixo|repet|parcela|assinatura/i, 'repeat'], [/de quem|pessoa|titular|quem/i, 'user'],
  [/categoria/i, 'tag'], [/tipo|grupo/i, 'blocks'], [/caminho/i, 'smartphone'], [/e-mail|remetente/i, 'mail'], [/nível/i, 'gift']];
const iconeCampo = t => (ICONE_CAMPO.find(([re]) => re.test(String(t || ''))) || [0, 'edit'])[1];
function iconesCampos(raiz) {
  // 1.192.0: e o dos campos lado a lado (Fecha dia e Vence dia, Saldo e Nível, Para quem e Limite)
  for (const l of raiz.querySelectorAll('.campo > label, .campo > .lbl, .campo .duo > div > label, .campo .duo > div > .lbl, label.lbl')) {
    if (l.querySelector('svg') || !l.textContent.trim() || l.closest('.linha-sw, .opts, .seg')) continue;
    l.insertAdjacentHTML('afterbegin', ic(iconeCampo(l.textContent), 'ic-s campo-ic'));
  }
}
const iconeFolha = t => (ICONE_FOLHA.find(([re]) => re.test(String(t || '').replace(/<[^>]*>/g, ''))) || [0, 'edit'])[1];
function pintarFolha(scrollPara) {
  if (!FOLHA) return;
  const el = $('#folhas .folha');
  const corpoAnt = rolaFolha(el);
  const scroll = typeof scrollPara === 'number' ? scrollPara : corpoAnt ? corpoAnt.scrollTop : 0;
  const f = FOLHA.montar();
  const foco = focoDe(el);  // 1.111.0: desenhada de novo, a janela devolve o foco do teclado para o mesmo lugar
  el.classList.toggle('folha-chat', FOLHA.montar === montarChat);  // 1.111.0: no computador, a Conversa na lateral
  const veu = $('#folhas .veu');
  if (veu) veu.classList.toggle('chat-veu', FOLHA.montar === montarChat);
  // 1.182.0 (o dono, com o print do Lançar horas aberto pelo Adicionar do CorrerIA: "o botão voltar daqui deveria voltar a tela anterior do adicionar"): na
  // janela que o CorrerIA abre, o ‹ Voltar antes do título (como no ResolvIA e na Nota fiscal do InventarIA), fora do Tab:
  // fecha como o X (com a pergunta, se mudou algo) e o CorrerIA volta ao menu do Adicionar. Só na primeira: a sub-janela
  // volta para ela pelo X
  const voltaJan = JANELA && JAN.tipo && !PILHA.length
    ? `<button class="icbtn folha-volta" data-a="folha-voltar" tabindex="-1" aria-label="Voltar" title="Voltar">${ic('back')}</button>` : '';
  el.innerHTML = `<div class="folha-cab">${voltaJan}<h2><span class="folha-ic" aria-hidden="true">${ic(f.icone || iconeFolha(f.titulo))}</span><span class="folha-tt">${f.titulo}</span></h2>${f.cab || ''}<button class="icbtn" data-a="fechar" tabindex="-1" aria-label="Fechar">${ic('x')}</button></div>
    <div class="folha-corpo">${f.corpo}</div>${f.pe ? `<div class="folha-pe">${f.pe}</div>` : ''}`;
  // 1.155.0 (o dono: "em telas maiores essas telas de adicionar de todos os apps poderiam ter largura pelo menos o dobro
  // maior, até para ter mais espaço para os botões"): a janela com campos (adicionar, editar) fica larga no computador; as
  // confirmações, as listas (Backups, Versões) e a Conversa, como estão
  el.classList.toggle('larga', FOLHA.montar !== montarChat && !!el.querySelector('.folha-corpo .campo'));
  // 1.171.0 (o dono: "a tela do falar pode ficar bem menor, para todos os apps"): o Falar (e o Transcrevendo… depois dele),
  // passo da janela Ler com IA, até 440 px no computador; no celular, como antes
  el.classList.toggle('falar', !!f.falar);
  iconesCampos(el);
  aplicarCampos(el);
  if (f.depois) f.depois(el);
  // 1.138.0 (o dono: "conforme vou clicando nas opções dos benefícios o scroll vai se mexendo sozinho para baixo"): a rolagem
  // volta depois de os campos fecharem e de a linha do Abrir tudo entrar; antes, a linha entrava no quadro seguinte e o
  // navegador, para segurar o que estava à vista, descia a janela a cada toque
  if (window.dobrarTudo) window.dobrarTudo.rotular(document);
  rolaFolha(el).scrollTop = scroll;
  if (FOLHA.foto === undefined) { FOLHA.salva = salvarDaFolha(el); FOLHA.foto = FOLHA.salva ? fotoFolha(el) : null; }  // 1.110.0
  if (foco) voltarFoco(el, foco);
  else if (FOLHA.foco === undefined && teclado()) { FOLHA.foco = true; if (!el.contains(document.activeElement)) el.focus({ preventScroll: true }); }  // o Tab começa na janela
  recusados(el);
  ovSync();
}
/* 1.119.0 (o PADROES.md, «Campo obrigatório»; o dono: "o foco deve ir para o campo obrigatório quando rodado em desktop, no
   celular nunca ir para o campo automático, pois isso iria disparar o teclado do celular"): o campo que o Salvar recusou (o
   .erro, nele ou no .pref dele) ganha o aria-invalid, que sai assim que a pessoa escreve; logo depois de um Salvar (o toque
   num botão do pé ou cheio da janela, ou o Enter num campo dela), no computador o foco vai para o primeiro recusado, à
   vista; no celular, nunca o foco (abriria o teclado): só a rolagem até ele, quando está fora da tela */
let SALVOU = false;
const salvou = () => { SALVOU = true; setTimeout(() => { SALVOU = false; }, 0); };
document.addEventListener('click', e => { if (e.target.closest && e.target.closest('.folha .folha-pe button, .folha .btn.pri')) salvou(); }, true);
document.addEventListener('keydown', e => { if (e.key === 'Enter' && !e.isComposing && e.keyCode !== 229 && e.target.matches && e.target.matches('.folha input, .folha textarea')) salvou(); }, true);
document.addEventListener('input', e => {
  const t = e.target;
  if (!t || !t.getAttribute || t.getAttribute('aria-invalid') !== 'true') return;
  t.removeAttribute('aria-invalid');
  t.classList.remove('erro');
  const p = t.closest('.pref');
  if (p) p.classList.remove('erro');
}, true);
function recusados(el) {
  const campos = [...el.querySelectorAll('input.erro, textarea.erro, select.erro, .pref.erro')].map(e => (e.matches('.pref') ? e.querySelector('input') : e)).filter(Boolean);
  for (const c of campos) c.setAttribute('aria-invalid', 'true');
  if (!campos.length || !SALVOU) return;
  SALVOU = false;
  focarRecusado(campos[0]);
}
function focarRecusado(c, win = window) {
  if (win.matchMedia && win.matchMedia('(hover: hover) and (pointer: fine)').matches) {
    c.focus({ preventScroll: true });
    c.scrollIntoView({ block: 'center' });
    return 'foco';
  }
  const r = c.getBoundingClientRect();
  if (r.top < 0 || r.bottom > (win.innerHeight || 0)) { c.scrollIntoView({ block: 'center' }); return 'rolou'; }
  return '';
}
/* 1.111.0 (o dono: "fui tentando usar tab… muda da tela atrás, focando nas opções da barra lateral, temos que melhorar para
   uso no computador"): o teclado de verdade; o elemento com o foco dentro da janela, para pôr de novo depois de desenhar */
const teclado = () => matchMedia('(hover: hover) and (pointer: fine)').matches;
const FOCO_SEL = 'a[href], button, input, select, textarea, [tabindex]';
function focoDe(caixa) {
  const a = document.activeElement;
  if (!a || a === document.body || !caixa.contains(a) || a === caixa) return null;
  return { id: a.id, a: a.dataset && a.dataset.a, v: a.dataset && a.dataset.v, i: [...caixa.querySelectorAll(FOCO_SEL)].indexOf(a) };
}
function voltarFoco(caixa, f) {
  const sel = f.id ? '#' + CSS.escape(f.id) : f.a ? `[data-a="${CSS.escape(f.a)}"]${f.v != null ? `[data-v="${CSS.escape(f.v)}"]` : ''}` : '';
  const el = (sel && caixa.querySelector(sel)) || (f.i >= 0 ? caixa.querySelectorAll(FOCO_SEL)[f.i] : null);
  if (el && el !== document.activeElement) el.focus({ preventScroll: true });
}
/* 1.109.3 (o dono: "na primeira vez que eu clico em voltar até funciona, na segunda ele sai"): o que abre por cima de uma
   janela (o microfone do Falar e da Conversa, o menu do clipe, as perguntas prontas) ganha uma entrada no histórico quando
   abre, no toque; o Voltar que a tira só para a gravação ou fecha o menu. Pôr a entrada depois do Voltar não serve: o Chrome
   pula a entrada posta sem um toque, e o Voltar seguinte sairia do app. */
let OV_VOLTA = false;
const ovQuer = () => !!(FOLHA && !CAM && (GRAV || CHG || (CH && FOLHA.montar === montarChat && (CH.menu || CH.rapidas || CH.editando))));
function ovSync() {
  if (!FOLHA || CAM || VOLTA !== null || nivelHist() !== FOLHA.h) return;
  const tem = !!(history.state && history.state.ov), quer = ovQuer();
  if (quer && !tem) { try { history.pushState({ folha: 1, g: FOLHA.h, ov: 1 }, ''); } catch (e) { /* ok */ } }
  else if (!quer && tem && !OV_VOLTA) { OV_VOLTA = true; try { history.back(); } catch (e) { OV_VOLTA = false; } }
}
/* 1.110.0 (o PADROES.md, «Mudanças sem salvar»; o dono: "se eu altero algo e clico em fechar ou voltar, deve perguntar se
   quero mesmo descartar sem salvar ou salvar as alterações"): a janela com Salvar (o botão cheio do pé que começa por Salvar)
   guarda a foto dos campos ao abrir (FOLHA.foto, no primeiro pintarFolha); mudou, o X, o Cancelar, o fundo, o Esc e o Voltar
   mostram «Salvar as mudanças?», por cima da janela e sem entrada no histórico. No Voltar, o app volta para a entrada da
   janela com o history.forward() (PULA_POP: o popstate dele não conta); o Voltar com a pergunta aberta fecha a janela sem salvar. */
let SAIR = false, PULA_POP = 0;
const ESCOLHA_SEL = ':is(.chips, .seg, .imp-tiles, .escolhas, .cores) :is(.on, [aria-pressed="true"], [aria-checked="true"])';
function fotoFolha(el) {
  const c = el && el.querySelector('.folha-corpo');
  if (!c) return '';
  return JSON.stringify([...c.querySelectorAll(`input, textarea, select, ${ESCOLHA_SEL}, .sw`)].filter(x => x.type !== 'file' && !x.dataset.busca)
    .map(x => x.matches('input, textarea, select') ? (x.type === 'checkbox' || x.type === 'radio' ? x.checked : x.value)
      : x.matches('.sw') ? x.classList.contains('on') : `${x.dataset.a || ''}:${x.dataset.v || x.dataset.k || x.textContent.trim()}`));
}
// 1.132.1: o botão que grava diz Salvar ou, numa janela que cria, Adicionar (1.131.2); o «Adicionar e lançar outro» fica por último
const salvarDaFolha = el => {
  const bs = el ? [...el.querySelectorAll('.folha-pe .btn.pri')].filter(x => /^(Salvar|Adicionar)\b/.test(x.textContent.trim())) : [];
  const b = bs.find(x => !/ e /.test(x.textContent.trim())) || bs[0];
  return b ? b.dataset.a : '';
};
const mudouFolha = () => !!(FOLHA && FOLHA.foto && FOLHA.foto !== fotoFolha($('#folhas .folha')));
function pintarSair() {
  const root = $('#folhas'), velho = root && $('.sair-fundo', root);
  if (velho) velho.remove();
  if (!SAIR || !root) return;
  root.insertAdjacentHTML('beforeend', `<div class="sair-fundo" data-a="sair-ficar"><div class="sair-caixa" role="alertdialog" aria-modal="true" aria-labelledby="sair-t" data-a="sair-nada">
    <h2 id="sair-t"><span class="folha-ic" aria-hidden="true">${ic('alert')}</span>Salvar as mudanças?</h2>
    <p>Você mudou e não salvou.</p>
    <div class="btns-2"><button class="btn perigo" data-a="sair-descartar">${ic('x')}Descartar</button><button class="btn pri" data-a="sair-salvar">${ic('check')}Salvar</button></div></div></div>`);
}
// o X, o Cancelar, o fundo e o Esc: com mudança, pergunta antes (true: a pergunta abriu)
function guardaFolha() {
  if (!mudouFolha()) return false;
  SAIR = true; pintarSair();
  return true;
}
function sairDaPergunta(acao) {
  SAIR = false; pintarSair();
  if (acao === 'descartar' && FOLHA) { FOLHA.foto = null; fecharFolha(false, true); }
  else if (acao === 'salvar' && FOLHA) { const b = $(`#folhas .folha-pe .btn.pri[data-a="${FOLHA.salva}"]`); if (b) b.click(); }
}

// umNivel: o X, o Cancelar, o fundo escuro e o Voltar fecham só a folha de cima; o resto (salvou, trocou de tela) fecha todas
function fecharFolha(semHistorico, umNivel) {
  if (!FOLHA) return;
  if (SAIR) { SAIR = false; pintarSair(); }
  if (umNivel && PILHA.length) {
    const cb = FOLHA.aoFechar;
    FOLHA = PILHA.pop();
    pintarFolha(FOLHA.scroll || 0);
    if (!semHistorico) voltarHist(FOLHA.h);
    if (cb) cb();
    return;
  }
  const root = $('#folhas');
  const veu = $('.veu', root), fo = $('.folha', root);
  const cbs = [FOLHA, ...PILHA.toReversed()].map(f => f.aoFechar).filter(Boolean);
  FOLHA = null; PILHA = [];
  if (veu) veu.classList.remove('on');
  if (fo) fo.classList.remove('on');
  setTimeout(() => { if (!FOLHA) root.replaceChildren(); }, 240);
  if (!semHistorico) voltarHist(nivel());
  cbs.forEach(cb => cb());
  if (JAN.aberta) janelaFechou();  // 1.121.0
}
window.addEventListener('popstate', () => {
  if (JANELA) return;  // 1.121.0: na janela do CorrerIA não há entradas no histórico (o Voltar é dele)
  if (PULA_POP) { PULA_POP--; return; }  // 1.110.0: o history.forward() que voltou para a entrada da janela
  // o Voltar que o app pediu chegou; uma folha aberta enquanto isso marca a entrada dela agora
  if (VOLTA !== null && chegouVolta()) return;
  // 1.109.1 (o PADROES.md; o dono: "se eu clico em voltar enquanto está gravando não deve sair do app, só deve parar de
  // gravar"; "se cliquei no botão anexos e clico em voltar, ele deve fechar a parte de anexos e não sair da tela"): saiu a
  // entrada do microfone ou do menu (ovSync): só para a gravação ou fecha o menu, e a janela continua aberta
  if (OV_VOLTA) { OV_VOLTA = false; return; }
  if (FOLHA && !CAM && nivelHist() === FOLHA.h && !(history.state && history.state.ov) && ovQuer()) {
    if (GRAV) { pararFala(); if (IAS && IAS.etapa === 'voz') IAS.rec = 'off'; }
    if (CHG) { pararDitado(); if (CH) CH.rec = 'off'; }
    if (CH) Object.assign(CH, { menu: false, rapidas: false, editando: null });
    pintarFolha();
    return;
  }
  const lsel = !!(history.state && history.state.lsel);
  if (!lsel && S.lsel && !FOLHA) { S.lsel = null; render(); }
  else if (lsel && !S.lsel && !FOLHA && !CAM) { try { history.back(); } catch (e) { /* ok */ } return; }
  const alvo = nivelHist();
  if (CAM && CAM.h > alvo) fecharCamera(true);
  // 1.110.0: na janela com mudança, o Voltar abre a pergunta; 1.113.1 (o dono: "O voltar deve fechar a tela"): com a pergunta
  // aberta, o Voltar fecha a janela sem salvar
  if (!CAM && FOLHA && FOLHA.h === alvo + 1 && !SAIR && mudouFolha()) {
    SAIR = true; pintarSair();
    PULA_POP++;
    try { history.forward(); } catch (e) { PULA_POP--; }
    return;
  }
  while (FOLHA && FOLHA.h > alvo) fecharFolha(true, true);
  if (nivel() < alvo) voltarHist(nivel()); // entradas que sobraram de folhas já fechadas
  // as telas de Mais (marcarTela): saiu da entrada da tela aberta, volta para onde se estava;
  // caiu na entrada de uma tela que já não está aberta (sobrou), volta mais uma
  if (alvo || FOLHA || CAM || !S.d) return;
  const t = histTela(), agora = maisTela();
  if (t && t !== agora) { try { history.back(); } catch (e) { /* ok */ } }
  else if (!t && agora) {
    const de = TELA_DE;
    TELA_DE = null;
    TELA_VISTA = '';
    S.ui.maisTela = '';
    if (de) S.ui.tab = de;
    salvarUI();
    render();
    window.scrollTo(0, 0);
  }
});

// como escolher: de dentro de outra janela, fica por cima dela e o Cancelar volta para ela
function confirmar({ titulo, texto, botao, perigo, acao }) {
  abrirFolha(() => ({
    titulo,
    corpo: `<p class="conf-txt">${texto}</p>`,
    pe: `<button class="btn" data-a="fechar">${ic('x')}Cancelar</button><button class="btn ${perigo ? 'perigo' : 'pri'}" data-a="confirmar">${ic(perigo ? 'trash' : 'check')}${botao}</button>`,
  }), null, !!FOLHA);
  FOLHA.confirmar = acao;
}

/* --------- investimento */
let F = null;
function novoForm(base) {
  const t = tipoDe(base?.tipo || 'cdb');
  return Object.assign({
    id: null, nome: '', banco: S.d.bancos[0]?.id || '', tipo: t.id, valor: 0, data_valor: iso(hoje()),
    indexador: t.p.indexador, taxa: t.p.taxa, liquidez: t.p.liquidez, vencimento: '', titular: 'meu', terceiro: '', obs: '',
    obsAberta: false, idxEditado: false, dataEditada: false, bancosNovos: [], novoBanco: null, erros: {}, original: null, fotos: [], categoria_bem: 'outros',
  }, base || {});
}

function abrirInvestimento(id, preset) {
  const inv = id && S.d.investimentos.find(i => i.id === id);
  if (inv) {
    F = novoForm(Object.assign(clone(inv), { original: inv, obsAberta: !!inv.obs, idxEditado: true, dataEditada: true, bancosNovos: [], erros: {}, vencimento: inv.vencimento || '' }));
    if (inv.partes && inv.partes.length) Object.assign(F, { dividir: true, partes: Object.fromEntries(inv.partes.map(p => [p.categoria, +p.valor || 0])) });
  } else {
    F = novoForm(preset);
  }
  abrirFolha(montarFormInv);
}

// Aplicar num investimento já cadastrado: soma ao valor de hoje e, se quiser, lança no caixa como aporte
// (dando baixa no aporte do mês, quando houver um a aplicar, ou como um aporte à parte).
let AP = null;
function aportesPendentes() {
  const h = iso(hoje());
  // o aporte deste mês (ou o do mês passado, se ficou para trás) ainda a aplicar; o do mês que vem não
  return lancamentosEntre(addYm(ymHoje(), -1), ymHoje()).filter(l => ehAporte(l) && !l.pago && (l.competencia || ymDe(l.data)) <= ymHoje())
    .sort((a, b) => Math.abs(diasEntre(pData(a.data), pData(h))) - Math.abs(diasEntre(pData(b.data), pData(h))));
}
function abrirAplicar(invId) {
  const inv = S.d.investimentos.find(i => i.id === invId);
  if (!inv) return;
  const pend = inv.titular === 'terceiros' ? [] : aportesPendentes();
  const conta = (contas().find(c => c.id === ultimaConta('despesa').conta && !c.cartao) || contas().find(c => !c.cartao) || contas()[0])?.id || '';
  AP = { inv: invId, modo: 'aplicou', valor: 0, total: 0, data: iso(hoje()), destino: pend[0] ? pend[0].id : inv.titular === 'terceiros' ? 'nenhum' : 'novo', conta, erro: '' };
  abrirFolha(montarAplicar, null, !!FOLHA); // aberto do investimento: Cancelar, X e Voltar voltam para ele
  requestAnimationFrame(() => { const v = $('#ap-v'); if (v) v.focus(); });
}
function montarAplicar() {
  const a = AP, inv = S.d.investimentos.find(i => i.id === a.inv);
  if (!inv) return { titulo: 'Aplicar', corpo: '' };
  const pend = inv.titular === 'terceiros' ? [] : aportesPendentes();
  const atual = valorHoje(inv);
  const chip = (v, txt) => `<button class="chip${a.destino === v ? ' on' : ''}" data-a="ap-destino" data-v="${esc(v)}">${ic(v === 'novo' ? 'plus' : 'wallet', 'ic-s')}${txt}</button>`;
  const pl = pend.find(l => l.id === a.destino);
  return {
    titulo: `Aplicar em ${esc(inv.nome)}`,
    // às vezes só se sabe o total novo (o app do banco mostra o saldo): o aporte é a diferença para o valor de hoje
    corpo: `<div class="campo"><div class="lbl">Valor</div><div class="seg ap-modo" style="margin:0"><button class="${a.modo !== 'total' ? 'on' : ''}" data-a="ap-modo" data-v="aplicou">${ic('wallet')}Quanto apliquei</button>
        <button class="${a.modo === 'total' ? 'on' : ''}" data-a="ap-modo" data-v="total">${ic('chart')}Quanto tem agora</button></div></div>
      <div class="campo"><label for="ap-v">${a.modo === 'total' ? 'Quanto tem agora, no total' : 'Quanto você aplicou'}</label><div class="pref grande${a.erro ? ' erro' : ''}"><span>R$</span><input id="ap-v" data-ap="${a.modo === 'total' ? 'total' : 'valor'}" aria-required="true" inputmode="numeric" value="${a.modo === 'total' ? (a.total ? NF2.format(a.total) : '') : (a.valor ? NF2.format(a.valor) : '')}" placeholder="0,00"></div>
        ${a.erro ? `<div class="msg-erro">${esc(a.erro)}</div>` : ''}
        <div class="ajuda" id="ap-ajuda">${aplicarAjuda(atual)}</div></div>
      ${campoData('ap-data', 'Data', a.data, 'data-ap="data"', { tipo: 'passado', max: iso(hoje()) })}
      <div class="campo"><div class="lbl">No caixa</div><div class="chips" style="margin:0">
        ${pend.map(l => chip(l.id, `Baixa no ${esc(l.descricao.toLowerCase().startsWith('aporte') ? 'aporte' : l.descricao)} de ${MESES_LONGOS[+String(l.competencia || l.data).slice(5, 7) - 1]} (${brl(+l.valor || 0, 0)})`)).join('')}
        ${chip('novo', pend.length ? 'Lançar à parte' : 'Lançar como aporte')}${chip('nenhum', 'Não lançar')}</div>
        ${pl ? `<div class="ajuda">Sai de ${esc(nomeConta(contaDe(pl.conta)) || 'sem conta')}.</div>` : inv.titular === 'terceiros' && a.destino === 'nenhum' ? '<div class="ajuda">Dinheiro de terceiros não mexe no caixa.</div>' : ''}
        </div>${a.destino === 'novo' ? `<div class="campo ap-conta-campo"><div class="lbl">De qual conta</div><div class="chips" style="margin:0">${contas().map(k => `<button class="chip${a.conta === k.id ? ' on' : ''}" data-a="ap-conta" data-v="${k.id}" style="--c:${corOk(k.cor) || '#B5B9C2'}"><span class="bol"></span>${esc(nomeConta(k))}</button>`).join('')}</div></div>` : ''}`,
    pe: `<button class="btn pri" data-a="ap-ok">${ic('check')}Aplicar${a.valor ? ' ' + brl(a.valor, 0) : ''}</button>`,
  };
}
const l2mes = l => `de ${MESES_LONGOS[+String(l.competencia || l.data).slice(5, 7) - 1]}`;
function aplicarAjuda(atual) {
  if (AP.modo === 'total') {
    if (!(AP.total > 0)) return `Hoje: ${brl(atual)}. O aporte é a diferença.`;
    return AP.total > atual + 0.005 ? `Aporte de <b>${brl(AP.total - atual)}</b>: de ${brl(atual)} para ${brl(AP.total)}.`
      : `É menos que os ${brl(atual)} de hoje. Para corrigir o valor, edite o investimento.`;
  }
  return AP.valor > 0 ? `${brl(atual)} → <b>${brl(atual + AP.valor)}</b>.` : `Hoje: ${brl(atual)}.`;
}
function confirmarAplicar() {
  const a = AP, inv0 = S.d.investimentos.find(i => i.id === a.inv);
  if (!inv0) { AP = null; fecharFolha(); toast(INV_SUMIU); return; }
  if (a.modo === 'total' && a.total > 0 && !(a.valor > 0)) { a.erro = `O total precisa ser maior que os ${brl(valorHoje(inv0))} de hoje.`; pintarFolha(); return; }
  if (!(a.valor > 0)) { a.erro = a.modo === 'total' ? 'Coloque o total.' : 'Coloque o valor.'; pintarFolha(); return; }
  const pl = aportesPendentes().find(l => l.id === a.destino);
  const hj = iso(hoje());
  let posto = a.valor;
  persistir(d => {
    const inv = d.investimentos.find(i => i.id === a.inv);
    if (!inv) recusar(INV_SUMIU, true);
    if (pl) conferirAporte(d, pl);
    const antes = valorHoje(inv, hoje(), d);
    posto = round2(a.modo === 'total' ? a.total - antes : a.valor);  // o total de agora: o aporte é a diferença para o que o outro deixou
    if (!(posto > 0.005)) recusar();
    definirValor(inv, a.modo === 'total' ? round2(a.total) : round2(antes + a.valor), hj);
    if (pl) {
      const feito = { valor: posto, pago: true, investimento: inv.id, aplicado: posto };  // 1.199.0: o aplicado, para o Desfazer saber quanto tirar
      if (pl.virtual) d.lancamentos.push(materializar(pl, feito));
      else { const x = d.lancamentos.find(y => y.id === pl.id); if (x) Object.assign(x, feito); }
      const r = pl.recorrencia && d.recorrencias.find(x => x.id === pl.recorrencia);
      if (r && !r.investimento) r.investimento = inv.id;
    } else if (a.destino === 'novo') {
      if (!d.categorias.some(c => c.id === 'c-investimentos')) d.categorias.push(clone(CATEGORIAS_PADRAO.find(c => c.id === 'c-investimentos')));
      d.lancamentos.push({ id: uid(), tipo: 'despesa', aporte: true, descricao: `Aporte: ${inv.nome}`, valor: posto, categoria: 'c-investimentos',
        conta: a.conta || '', cartao: false, data: a.data || hj, pago: (a.data || hj) <= hj, obs: '', investimento: inv.id, aplicado: posto });
    }
  }, () => `Aplicado ${brl(posto, 0)} em ${inv0.nome}`).then(ok => { if (ok) { AP = null; fecharFolha(); } });
}

// O novo valor de hoje de um investimento. Num bem separado por categoria, o valor de hoje é a soma das partes: elas
// mudam na mesma proporção (senão Aplicar e Transferir não mudariam nada nele, ou o dinheiro sumiria).
function definirValor(inv, novo, data) {
  novo = round2(novo);
  const ps = inv.tipo === 'bens' && Array.isArray(inv.partes) && inv.partes.length ? partesHoje(inv) : null;
  if (ps) {
    const tot = ps.reduce((a, p) => a + p.v, 0);
    let resto = novo;
    inv.partes = inv.partes.map((p, k) => {
      const v = k === ps.length - 1 ? resto : tot > 0 ? round2(ps[k].v * novo / tot) : 0;
      resto = round2(resto - v);
      return Object.assign({}, p, { valor: v });
    });
  }
  Object.assign(inv, { valor: novo, data_valor: data || iso(hoje()), atualizado_em: new Date().toISOString() });
}
// Transferir de um investimento para outro: sai do valor de hoje de um e soma no do outro. O caixa não muda.
let TR = null;
function abrirTransferir(invId) {
  const inv = S.d.investimentos.find(i => i.id === invId);
  if (!inv) return;
  TR = { de: invId, para: '', valor: 0, apagar: false, erro: '' };
  abrirFolha(montarTransferir, () => { TR = null; }, !!FOLHA);
  requestAnimationFrame(() => { const v = $('#tr-v'); if (v) v.focus(); });
}
function transferirAjuda() {
  const de = S.d.investimentos.find(i => i.id === TR.de), para = S.d.investimentos.find(i => i.id === TR.para);
  if (!de) return '';
  const a = valorHoje(de);
  if (!(TR.valor > 0)) return `Hoje: ${brl(a)}.`;
  return `${esc(de.nome)} fica com <b>${brl(Math.max(0, a - TR.valor))}</b>${para ? ` e ${esc(para.nome)} passa de ${brl(valorHoje(para))} para <b>${brl(valorHoje(para) + TR.valor)}</b>` : ''}.`;
}
function montarTransferir() {
  const t = TR, de = S.d.investimentos.find(i => i.id === t.de);
  if (!de) return { titulo: 'Transferir', corpo: '' };
  const atual = round2(valorHoje(de)), tudo = t.valor > 0 && Math.abs(t.valor - atual) < 0.005;
  // os do mesmo dono primeiro
  const outros = S.d.investimentos.filter(i => i.id !== de.id)
    .sort((a, b) => ((a.titular === 'terceiros') !== (de.titular === 'terceiros')) - ((b.titular === 'terceiros') !== (de.titular === 'terceiros')) || a.nome.localeCompare(b.nome, 'pt-BR'));
  const para = outros.find(i => i.id === t.para);
  const dono = i => i.titular === 'terceiros' ? (i.terceiro || 'terceiros') : '';
  return {
    titulo: `Transferir de ${esc(de.nome)}`,
    corpo: `<div class="campo"><label for="tr-v">Quanto</label><div class="pref grande${t.erro === 'valor' ? ' erro' : ''}"><span>R$</span><input id="tr-v" data-tr="valor" aria-required="true" inputmode="numeric" value="${t.valor ? NF2.format(t.valor) : ''}" placeholder="0,00"></div>
        ${t.erro === 'valor' ? `<div class="msg-erro">${t.valor > atual ? `Passa do valor de hoje (${brl(atual)}).` : 'Coloque o valor.'}</div>` : ''}
        <div class="chips sob"><button class="chip${tudo ? ' on' : ''}" data-a="tr-tudo">${ic('layers', 'ic-s')}Tudo (${brl(atual, 0)})</button></div>
        <div class="ajuda" id="tr-ajuda">${transferirAjuda()}</div></div>
      <div class="campo"><div class="lbl">Para qual investimento</div>
        <div class="chips tr-para${t.erro === 'para' ? ' erro' : ''}" style="margin:0">${outros.map(i => { const b = bancoDe(i.banco);
          return `<button class="chip${t.para === i.id ? ' on' : ''}" data-a="tr-para" data-v="${esc(i.id)}" style="--c:${corOk(b?.cor) || '#B5B9C2'}"><span class="bol"></span><span>${esc(i.nome)}${dono(i) ? ` <small>· ${esc(dono(i))}</small>` : ''}</span></button>`; }).join('')}</div>
        ${t.erro === 'para' ? '<div class="msg-erro">Escolha para onde vai o dinheiro.</div>' : ''}
        ${para && (para.titular === 'terceiros') !== (de.titular === 'terceiros') ? `<div class="ajuda">${de.titular === 'terceiros' ? 'Sai de um dinheiro de terceiros e entra num seu.' : 'Sai de um dinheiro seu e entra num de terceiros.'} </div>` : ''}</div>
      ${tudo ? `<div class="campo"><div class="lbl">${esc(de.nome)} fica zerado</div><div class="chips c2" style="margin:0">
        <button class="chip${!t.apagar ? ' on' : ''}" data-a="tr-apagar" data-v="">${ic('wallet', 'ic-s')}Manter na carteira</button>
        <button class="chip${t.apagar ? ' on' : ''}" data-a="tr-apagar" data-v="1">${ic('archive', 'ic-s')}Tirar da carteira</button></div>
        ${t.apagar ? '<div class="ajuda">Uma cópia fica em Mais › Configurações › Dados › Versões anteriores.</div>' : ''}</div>` : ''}
      <p class="nota cola">Não mexe no caixa.</p>`,
    pe: `<button class="btn pri" data-a="tr-ok">${ic('swap')}Transferir${t.valor ? ' ' + brl(t.valor, 0) : ''}</button>`,
  };
}
function confirmarTransferir() {
  const t = TR, de0 = S.d.investimentos.find(i => i.id === t.de), para0 = S.d.investimentos.find(i => i.id === t.para);
  if (!de0) { fecharFolha(); toast(INV_SUMIU); return; }
  const atual = round2(valorHoje(de0));
  if (!(t.valor > 0) || t.valor > atual + 0.005) { t.erro = 'valor'; pintarFolha(); return; }
  if (!para0) { t.erro = 'para'; pintarFolha(); return; }
  const tudo = Math.abs(t.valor - atual) < 0.005, apagar = tudo && t.apagar;
  const hj = iso(hoje()), agora = new Date().toISOString();
  persistir(d => {
    const de = d.investimentos.find(i => i.id === t.de), para = d.investimentos.find(i => i.id === t.para);
    if (!de) recusar(INV_SUMIU, true);
    const tem = round2(valorHoje(de, hoje(), d));
    if (!para || t.valor > tem + 0.005) recusar();  // o outro já passou o dinheiro, ou apagou o destino
    const resta = Math.max(0, round2(tem - t.valor));
    definirValor(para, round2(valorHoje(para, hoje(), d) + t.valor), hj);
    if (apagar && resta < 0.005) d.investimentos = d.investimentos.filter(i => i.id !== de.id);
    else definirValor(de, resta, hj);
  }, `Transferido ${brl(t.valor, 0)} de ${de0.nome} para ${para0.nome}`).then(ok => { if (ok) { TR = null; F = null; fecharFolha(); } });
}

// Bens: uma categoria para o total, ou (se quiser) o valor separado pelas categorias do InventarIA, cada uma com a sua perda por ano
const varAno = v => v > 0.5 ? `perdem ≈ ${brl(v, 0)}/ano` : v < -0.5 ? `valorizam ≈ ${brl(-v, 0)}/ano` : 'mantêm o valor';
const rotPerda = t => t > 0 ? `Perde ${pct(t)}% por ano` : t < 0 ? `Valoriza ${pct(-t)}% por ano` : 'Mantém o valor';
function camposBens(f) {
  if (f.dividir) {
    const soma = Object.values(f.partes || {}).reduce((a, v) => a + (+v || 0), 0);
    return `<div class="campo"><div class="lbl">Valor por categoria</div><div class="bens-partes">${catsBens().map(([k, n]) =>
      `<label class="bens-tx"><span>${esc(n)}<small>${rotPerda(taxaBem(k))}</small></span><span class="pref mini larga"><span>R$</span><input data-fparte="${k}" inputmode="numeric" value="${f.partes && f.partes[k] ? NF2.format(f.partes[k]) : ''}" placeholder="0,00" aria-label="Valor em ${esc(n)}"></span></label>`).join('')}</div>
      <div class="ajuda" id="partes-soma">Total: <b>${brl(soma)}</b>. As taxas ficam em Configurações › Opções.</div>
      <button type="button" class="link" data-a="f-dividir" data-v="">${ic('tag', 'ic-s')}Usar uma categoria só</button></div>`;
  }
  const cs = catsBens(), extra = f.categoria_bem && !cs.some(c => c[0] === f.categoria_bem) ? [[f.categoria_bem, nomeCatBem(f.categoria_bem)]] : [];
  return `<div class="campo"><div class="lbl">Categoria</div><div class="chips" style="margin:0">${[...cs, ...extra].map(([k, n]) =>
      `<button class="chip${(f.categoria_bem || 'outros') === k ? ' on' : ''}" data-a="f-set" data-k="categoria_bem" data-v="${k}">${ic('sofa', 'ic-s')}${n}</button>`).join('')}</div>
      <div class="ajuda">${rotPerda(taxaBem(f.categoria_bem || 'outros'))}. As taxas ficam em Configurações › Opções.</div>
      <button type="button" class="link" data-a="f-dividir" data-v="1">${ic('tag', 'ic-s')}Separar o valor por categoria</button></div>`;
}

// 1.99.0: um papel da bolsa (ação, fundo imobiliário, ETF, BDR): com o código e a quantidade, o valor é a quantidade vezes a
// cotação do dia, que o servidor busca na brapi (a chave fica em Configurações › Integrações › Cotações da B3)
const limparTicker = v => { let t = String(v || '').toUpperCase().replace(/[^A-Z0-9]/g, ''); if (/^[A-Z]{4}[0-9]{1,2}F$/.test(t)) t = t.slice(0, -1); return /^(?=.*[A-Z])[A-Z0-9]{4,8}$/.test(t) ? t : ''; };
const qtdPapel = v => { const n = typeof v === 'string' ? parseNum(v) : +v; return n > 0 && n < 1e9 ? Math.round(n * 1e6) / 1e6 : 0; };
function camposPapel(f, erro) {
  const c = f.original && f.original.cotacao, t = limparTicker(f.ticker);
  const dica = t && qtdPapel(f.qtd) ? (c && c.preco && limparTicker(f.original.ticker) === t
    ? `${esc(t)} a ${brl(c.preco)}: o valor acompanha a cotação.` : 'O valor acompanha a cotação, com a chave posta em Configurações › Integrações › Cotações da B3.')
    : 'Com o código e a quantidade, o valor se atualiza sozinho pela cotação.';
  return `<div class="campo papel" id="f-papel"><div class="papel-2">
      <div>${rotuloCampo('trend', 'Código na bolsa', 'f-ticker')}<input id="f-ticker" class="inp" data-f="ticker" value="${esc(f.ticker || '')}" placeholder="Ex.: PETR4" autocomplete="off" autocapitalize="characters" maxlength="8"></div>
      <div>${rotuloCampo('layers', 'Quantidade', 'f-qtd')}<input id="f-qtd" class="inp" data-f="qtd" inputmode="decimal" value="${f.qtd ? String(f.qtd).replace('.', ',') : ''}" placeholder="0" autocomplete="off"></div></div>
    ${erro || ''}<div class="ajuda" id="aj-papel">${dica}</div></div>`;
}
function montarFormInv() {
  const f = F;
  const ix = idxDe(f.indexador);
  const bancos = [...S.d.bancos, ...f.bancosNovos];
  const ps = pessoas();
  const err = k => f.erros[k] ? ' erro' : '';
  const msg = k => f.erros[k] ? `<div class="msg-erro">${f.erros[k]}</div>` : '';
  const titulo = f.id ? 'Editar investimento' : f.duplicando ? 'Duplicar investimento' : 'Novo investimento';
  const aplicar = f.id ? `<div class="inv-aplicar"><div class="inv-acoes"><button class="btn out" data-a="inv-aplicar" data-v="${esc(f.id)}">${ic('plus', 'ic-s')}Aplicar mais</button>
    ${S.d.investimentos.length > 1 ? `<button class="btn out" data-a="inv-transferir" data-v="${esc(f.id)}">${ic('swap', 'ic-s')}Transferir</button>` : ''}</div>
</div>` : '';
  // dinheiro em espécie e bens: sem banco, sem rendimento, sem vencimento (bens perdem a taxa da categoria)
  const especie = f.tipo === 'dinheiro' || f.tipo === 'bens', oculto = especie ? ' hidden' : '';
  // 1.146.0 (o dono: "Nome bota acima de quem é"): o nome primeiro, como nas outras janelas (1.192.0: também antes do Trazer,
  // do Aplicar mais e do Transferir)
  let c = `<div class="campo"><label for="f-nome">Nome</label><textarea id="f-nome" rows="1" class="inp grow" data-f="nome" placeholder="${f.tipo === 'bens' ? 'Ex.: Carro da mãe' : especie ? 'Ex.: Dinheiro em casa' : 'Ex.: CDB 2028'}" autocomplete="off">${esc(f.nome)}</textarea></div>
    ${aplicar}${!f.id && !f.duplicando && !f.daIA ? tilesIA('invest') : ''}
    <div class="campo"><div class="lbl">De quem</div>
    <div class="seg dono-seg">
      <button class="${f.titular !== 'terceiros' ? 'on' : ''}" data-a="f-set" data-k="titular" data-v="meu">${ic('user', 'ic-s')}Meu</button>
      <button class="${f.titular === 'terceiros' ? 'on terc' : ''}" data-a="f-set" data-k="titular" data-v="terceiros">${ic('users', 'ic-s')}De terceiros</button></div>`;
  if (f.titular === 'terceiros') {
    c += `<input class="inp${err('terceiro')}" data-f="terceiro" aria-required="true" value="${esc(f.terceiro)}" placeholder="De quem? Ex.: Mãe, Pedro, condomínio" autocomplete="off">${msg('terceiro')}`;
    if (ps.length) c += `<div class="chips sob">${ps.map(p => `<button class="chip${f.terceiro === p ? ' on' : ''}" data-a="f-set" data-k="terceiro" data-v="${esc(p)}">${ic('user', 'ic-s')}${esc(p)}</button>`).join('')}</div>`;
  }
  c += `</div>
    <div class="campo dobra-c" data-dobra="inv-banco"${oculto}><div class="lbl">Banco${(() => { const atual = f.banco ? contaDoInvest(f, bancos) : null, o = opcoesBanco(bancos).find(o => f.banco === o.banco && (!o.conta || o.conta === atual)); return o ? `<span class="fl-val">· ${esc(o.nome)}</span>` : ''; })()}</div><div class="chips" style="margin:0">
      ${(() => { const atual = f.banco ? contaDoInvest(f, bancos) : null; return opcoesBanco(bancos).map(o => `<button class="chip${f.banco === o.banco && (!o.conta || o.conta === atual) ? ' on' : ''}" data-a="f-banco" data-v="${o.banco}" data-conta="${o.conta}" style="--c:${corOk(o.cor) || '#B5B9C2'}"><span class="bol"></span>${esc(o.nome)}</button>`).join(''); })()}
      <button class="chip add" data-a="f-nb">${ic('plus', 'ic-s')}Banco</button></div>`;
  if (f.novoBanco) {
    c += `<div class="novo-banco">
      <input class="inp${err('nb')}" data-f="nb-nome" aria-required="true" value="${esc(f.novoBanco.nome)}" placeholder="Nome do banco ou corretora" data-sug="dl-bancos" autocomplete="off">${msg('nb')}
      <datalist id="dl-bancos">${BANCOS_COMUNS.map(n => `<option value="${esc(n)}">`).join('')}</datalist>
      ${etiquetasCor(corNaPaleta(f.novoBanco.cor), 'f-nbcor', 'Cor do banco')}
      <button class="btn out" data-a="f-nbok">${ic('check')}Usar este banco</button></div>`;
  }
  c += `</div>
    <div class="campo dobra-c" data-dobra="inv-tipo"><div class="lbl">Tipo${(TIPOS.find(t => t.id === f.tipo) || {}).nome ? `<span class="fl-val">· ${esc(TIPOS.find(t => t.id === f.tipo).nome)}</span>` : ''}</div><div class="chips" style="margin:0">${TIPOS.map(t =>
      `<button class="chip${f.tipo === t.id ? ' on' : ''}" data-a="f-tipo" data-v="${t.id}">${ic(TIPO_IC[t.id] || 'wallet', 'ic-s')}${t.nome}</button>`).join('')}</div></div>
    <div class="campo"><label for="f-valor">Valor atual</label>
        <div class="pref${err('valor')}"><span>R$</span><input id="f-valor" data-f="valor" aria-required="true" inputmode="numeric" value="${f.valor ? NF2.format(f.valor) : ''}" placeholder="0,00"${f.tipo === 'bens' && f.dividir ? ' readonly aria-readonly="true" title="A soma das categorias"' : ''}></div>
        ${msg('valor')}<div class="ajuda" id="aj-valor"></div></div>
    ${campoData('f-data', 'Valor em', f.data_valor, 'data-f="data_valor"', { tipo: 'passado', max: iso(hoje()) })}
    ${f.tipo === 'acoes' ? camposPapel(f, msg('ticker')) : ''}
    ${f.tipo === 'bens' ? camposBens(f) : ''}
    <div class="campo dobra-c" data-dobra="inv-rend"${oculto}><div class="lbl">Rendimento${ix.nome ? `<span class="fl-val">· ${esc(rendTexto(ix, f.taxa))}</span>` : ''}</div><div class="chips">${IDX.filter(x => !x.oculto || x.id === f.indexador).map(x =>
      `<button class="chip${f.indexador === x.id ? ' on' : ''}" data-a="f-idx" data-v="${x.id}">${ic('percent', 'ic-s')}${x.nome}</button>`).join('')}</div>
      ${ix.taxa ? `<div class="pref${err('taxa')}">${ix.pre ? `<span>${ix.pre}</span>` : ''}<input data-f="taxa" aria-required="true" inputmode="decimal" value="${f.taxa === '' || f.taxa == null ? '' : String(f.taxa).replace('.', ',')}" placeholder="${ix.ph}"><span>${ix.suf}</span></div>` : ''}
      ${msg('taxa')}<div class="ajuda" id="aj-taxa"></div></div>
    <div class="campo"${oculto}><div class="lbl">Liquidez</div><div class="seg" style="margin:0">
      <button class="${f.liquidez === 'diaria' ? 'on' : ''}" data-a="f-set" data-k="liquidez" data-v="diaria">${ic('calendar-days')}Diária</button>
      <button class="${f.liquidez !== 'diaria' ? 'on' : ''}" data-a="f-set" data-k="liquidez" data-v="vencimento">${ic('calendar')}No vencimento</button></div></div>
    ${oculto ? '' : campoData('f-venc', 'Vencimento', f.vencimento || '', 'data-f="vencimento"', { tipo: 'longe', opcional: true, dobra: 'inv-venc' })}
    ${fotosFormHTML()}
    <div class="campo">${botaoObs(f, 'f-obs')}
      ${f.obsAberta ? `<textarea class="inp obs-txt" data-f="obs" rows="3" placeholder="Algo para lembrar sobre este investimento">${esc(f.obs)}</textarea>` : ''}</div>`;
  const pe = f.id
    ? `${lixeiraPe('f-excluir')}<button class="btn" data-a="f-duplicar">${ic('copy', 'ic-s')}Duplicar</button><button class="btn pri" data-a="f-salvar">${ic('check')}Salvar</button>`
    : `${f.duplicando ? '' : botaoOutro('f-salvar')}<button class="btn pri" data-a="f-salvar">${ic('plus')}Adicionar</button>`;
  return { titulo, corpo: c, pe, depois: ajudasForm };
}

function ajudasForm() {
  if (!F) return;
  const I = S.d.indices;
  const inv = { indexador: F.indexador, taxa: F.taxa };
  const r = taxaAnual(inv);
  const ix = idxDe(F.indexador);
  const aj = $('#aj-taxa');
  if (aj) {
    let t = '';
    const ok = !ix.taxa || (F.taxa !== '' && !isNaN(F.taxa));
    if (F.indexador === 'parado') t = 'O valor fica parado, sem render.';
    else if (F.indexador === 'estimado') t = ok ? `Estimativa sua, ≈ <b>${pct(r * 100)}% a.a.</b> Entra na projeção, mas o valor de hoje não é corrigido sozinho.` : 'Quanto você espera que renda por ano.';
    else if (ok) {
      const base = { cdi_pct: `CDI de ${pct(I.cdi)}%`, cdi_mais: `CDI de ${pct(I.cdi)}%`, ipca_mais: `IPCA de ${pct(I.ipca)}%`, selic_mais: `Selic de ${pct(I.selic)}%`, poupanca: `Selic de ${pct(I.selic)}% e TR de ${pct(I.tr)}% a.m.`, pre: 'taxa fixa' }[F.indexador];
      t = `≈ <b>${pct(r * 100)}% ao ano</b> hoje, com ${base}`;
    }
    if (ok && r > 0 && F.valor > 0) t += ` · rende ≈ <b>${brl(rendeMes(F.valor, r))}</b> por mês`;
    aj.innerHTML = t;
  }
  const av = $('#aj-valor');
  if (av) {
    let t = '';
    const o = F.original;
    if (o && corrige(F) && S.d.ajustes.corrigir !== false && F.data_valor && F.data_valor < iso(hoje())) {
      const est = valorHoje({ valor: F.valor, data_valor: F.data_valor, indexador: F.indexador, taxa: F.taxa });
      if (est - F.valor >= 0.01) t = `Hoje: ≈ <b>${brl(est)}</b>, corrigido desde ${fData(pData(F.data_valor))}. <button class="link" data-a="f-usar-est">${ic('check', 'ic-s')}Usar este valor</button>`;
    } else if (F.tipo === 'bens' && F.dividir) t = 'A soma das categorias abaixo.';
    // com Corrigir valores pelo rendimento desligado, o valor de hoje não muda sozinho
    else if (!o && F.tipo === 'bens') t = S.d.ajustes.corrigir !== false ? 'O valor de hoje; a taxa da categoria conta daqui para a frente.' : 'O valor de hoje.';
    else if (!o && corrige(F)) t = S.d.ajustes.corrigir !== false ? 'O saldo de hoje; o rendimento conta daqui para a frente.' : 'O saldo de hoje.';
    av.innerHTML = t;
  }
}

function salvarInvestimento(eOutro) {
  const f = F;
  f.erros = {};
  if (f.tipo === 'bens' && f.dividir) f.valor = round2(Object.values(f.partes || {}).reduce((a, v) => a + (+v || 0), 0));
  const ix = idxDe(f.indexador);
  const ticker = f.tipo === 'acoes' ? limparTicker(f.ticker) : '', qtd = ticker ? qtdPapel(f.qtd) : 0;
  if (f.tipo === 'acoes' && String(f.ticker || '').trim() && !ticker) f.erros.ticker = 'O código é como PETR4 ou MXRF11.';
  else if (ticker && !qtd) f.erros.ticker = 'Coloque a quantidade.';
  if (!(f.valor > 0) && !(ticker && qtd)) f.erros.valor = 'Coloque o valor.';
  if (ix.taxa && (f.taxa === '' || f.taxa == null || isNaN(f.taxa))) f.erros.taxa = 'Coloque a taxa.';
  if (f.titular === 'terceiros' && !String(f.terceiro || '').trim()) f.erros.terceiro = 'Diga de quem é.';
  if (Object.keys(f.erros).length) { pintarFolha(); toast('Falta preencher ' + Object.keys(f.erros).length + (Object.keys(f.erros).length === 1 ? ' campo' : ' campos')); return; }
  const bancos = [...S.d.bancos, ...f.bancosNovos];
  const nomeBanco = bancos.find(b => b.id === f.banco)?.nome || '';
  const inv = {
    id: f.id || uid(),
    nome: (f.nome || '').trim() || `${tipoDe(f.tipo).nome}${nomeBanco && f.tipo !== 'dinheiro' && f.tipo !== 'bens' ? ' ' + nomeBanco : ''}`,
    banco: f.tipo === 'dinheiro' || f.tipo === 'bens' ? '' : f.banco || '', conta: f.tipo === 'dinheiro' || f.tipo === 'bens' || !f.banco ? '' : contaDoInvest(f, bancos), tipo: f.tipo, valor: Math.round(f.valor * 100) / 100, data_valor: f.data_valor || iso(hoje()),
    indexador: f.indexador, taxa: ix.taxa ? +f.taxa : 0, liquidez: f.liquidez, vencimento: f.vencimento || null,
    // bens: a taxa vem da tabela de perda por categoria (Configurações › Opções)
    ...(f.tipo === 'bens' ? { indexador: 'deprecia', taxa: taxaBem(f.categoria_bem || 'outros'), categoria_bem: f.categoria_bem || 'outros', liquidez: 'diaria', vencimento: null } : {}),
    ...(f.tipo === 'bens' && f.dividir ? (() => {
      const partes = Object.keys(f.partes || {}).filter(k => +f.partes[k] > 0).map(k => ({ categoria: k, valor: round2(+f.partes[k]), taxa: taxaBem(k) }));
      return partes.length ? { partes, valor: round2(partes.reduce((a, p) => a + p.valor, 0)), taxa: taxaPartes(partes), categoria_bem: partes.length === 1 ? partes[0].categoria : 'varias' } : {};
    })() : { partes: undefined }),
    titular: f.titular === 'terceiros' ? 'terceiros' : 'meu', terceiro: f.titular === 'terceiros' ? String(f.terceiro).trim() : '',
    ...(ticker && qtd ? { ticker, qtd, ...(f.original?.cotacao && limparTicker(f.original.ticker) === ticker ? { cotacao: f.original.cotacao } : {}) } : {}),
    obs: (f.obs || '').trim(), fotos: (f.fotos || []).slice(), criado_em: f.original?.criado_em || new Date().toISOString(), atualizado_em: new Date().toISOString(),
  };
  const novosBancos = f.bancosNovos.filter(b => b.id === inv.banco || S.d.investimentos.some(i => i.banco === b.id));
  const editando = !!f.id;
  persistir(d => {
    d.bancos.push(...novosBancos.map(({ id, nome, cor }) => ({ id, nome, cor, obs: '' })));
    const k = d.investimentos.findIndex(i => i.id === inv.id);
    if (k >= 0) d.investimentos[k] = inv; else d.investimentos.push(inv);
  }, editando ? 'Investimento salvo' : (eOutro ? ADICIONADO : 'Investimento cadastrado')).then(ok => {
    if (!ok) return;
    if (eOutro) {
      F = novoForm({ banco: inv.banco, tipo: inv.tipo, titular: inv.titular, terceiro: inv.terceiro, indexador: inv.indexador, taxa: inv.taxa, liquidez: inv.liquidez });
      depoisDoOutro('#f-nome');
    } else fecharFolha();
  });
}

/* --------- índice */
function abrirIndice(k) {
  const nomes = { cdi: ['CDI', '% a.a.'], selic: ['Selic', '% a.a.'], ipca: ['IPCA em 12 meses', '%'], tr: ['TR', '% a.m.'] };
  const [n, suf] = nomes[k];
  abrirFolha(() => ({
    titulo: n,
    corpo: `<div class="campo"><label for="i-v">Valor</label><div class="pref"><input id="i-v" inputmode="decimal" value="${String(S.d.indices[k]).replace('.', ',')}"><span>${suf}</span></div>
      <div class="ajuda">Mudar à mão desliga a atualização pelo Banco Central.</div></div>`,
    pe: `<button class="btn pri" data-a="i-salvar" data-v="${k}">${ic('check')}Salvar</button>`,
  }));
}

/* --------- backups (1.107.0, PADROES.md: "o restaurar backup deve estar dentro de um botão de backups, igual o ver versões") */
// a lista para a janela, um pedido de cada vez; o que não veio (sem conexão) fica escrito nela (FALTA), e não «Nenhum backup»
function pedirBackups() {
  if (S.backups != null || S.bkPedido) return;
  S.bkPedido = true;
  FALTA.delete('backups');
  api.backups().then(b => { S.backups = b; }, e => faltou('backups', e, pedirBackups)).then(() => { S.bkPedido = false; if (FOLHA) pintarFolha(); });
}
function abrirBackups() {
  abrirFolha(() => {
    const bks = S.backups;
    return {
      titulo: 'Backups', icone: 'archive',
      corpo: !DEMO && bks == null ? faltaJanela('backups') || '<p style="color:var(--muted)">Carregando…</p>'
        : !(bks || []).length ? '<p style="color:var(--muted)">Nenhum backup. Toque em Criar backup.</p>'
          : bks.slice(0, 10).map(b => {
            const dt = new Date(b.quando);
            return `<div class="versao-row bk-row"><div><b>${fData(dt)} às ${dt.toLocaleTimeString('pt-BR', { hour: '2-digit', minute: '2-digit' })}</b><span>${tamanhoTxt(b.tamanho)} · ${esc(b.nome)}</span></div>
              <button class="btn peq" data-a="bk-restaurar" data-v="${esc(b.nome)}">${ic('archive-restore', 'ic-s')}Restaurar</button></div>`;
          }).join(''),
    };
  });
  if (!DEMO) pedirBackups();
}

/* --------- versões */
// 1.192.0: o Começar do zero conta tudo o que sai (antes, só os investimentos e os bancos: quem usa só o Caixa lia «0 e 0»)
const lancsContados = d => d.lancamentos.filter(l => !l.pulado).length;
function oQueSai(d) {
  const l = [[lancsContados(d), 'lançamento', 'lançamentos'], [d.recorrencias.length, 'fixo', 'fixos'], [d.investimentos.length, 'investimento', 'investimentos'],
    [d.bancos.length, 'banco', 'bancos'], [d.beneficios.length, 'benefício', 'benefícios'], [d.metas.length, 'oportunidade', 'oportunidades']].filter(x => x[0]).map(x => plural(...x));
  if (d.horas.length) l.push('as horas lançadas');
  return l.length ? `${l.length === 1 && /^1 /.test(l[0]) ? 'Sai' : 'Saem'} ${juntarE(l)}.` : 'Não há nada cadastrado.';
}
// e cada versão diz o que tem dentro: os lançamentos primeiro
const oQueTem = v => [v.lancamentos && plural(v.lancamentos, 'lançamento', 'lançamentos'), v.investimentos && plural(v.investimentos, 'investimento', 'investimentos'), v.investimentos && brl(v.total, 0)].filter(Boolean);
function abrirVersoes() {
  let lista = null;
  const pedir = () => api.versoes().then(l => { lista = l; }, e => faltou('versoes', e, pedir)).then(() => { if (FOLHA) pintarFolha(); });
  FALTA.delete('versoes');
  abrirFolha(() => ({
    titulo: 'Versões anteriores',
    corpo: lista == null ? faltaJanela('versoes') || '<p style="color:var(--muted)">Carregando…</p>'
      : !lista.length ? '<p style="color:var(--muted)">Nenhuma versão anterior. A primeira aparece depois que você mudar alguma coisa.</p>'
        : lista.map(v => {
          const q = v.quando ? new Date(v.quando) : null;
          const motivo = { 'antes-de-importar': 'antes de importar', 'antes-de-restaurar': 'antes de restaurar', 'antes-de-apagar': 'antes de começar do zero' }[v.motivo] || 'automática';
          return `<div class="versao-row"><div><b>${q ? fData(q) + ' às ' + q.toLocaleTimeString('pt-BR', { hour: '2-digit', minute: '2-digit' }) : esc(v.nome)}</b>
            <span>${junta([...(oQueTem(v).length ? oQueTem(v) : ['vazia']), motivo])}</span></div>
            <button class="btn peq" data-a="restaurar" data-v="${esc(v.nome)}">${ic('archive-restore', 'ic-s')}Restaurar</button></div>`;
        }).join(''),
  }));
  pedir();
}

/* ------------------------------------------------------------------ render */
const ABAS = [
  ['inicio', 'Agora', 'clock'], ['caixa', 'Caixa', 'fluxo'], ['add', 'Adicionar', 'plus'],
  ['investimentos', 'Invest', 'wallet'], ['mais', 'Mais', 'dots'],
];
// 1.171.0 (o dono: "na verdade em todos os apps o botão de adicionar lá do topo não pode ficar sendo renomeado, deve sempre
// se chamar Adicionar"): o laranja do alto e o + da barra dizem sempre Adicionar, com a ação de cada tela (o case 'novo');
// como o botaoAdicionar do CorrerIA, quando o toque cria uma coisa só, o aria-label diz «Adicionar: <a coisa>» e o title, a
// coisa; quando abre a escolha (Agora, Mais e as outras telas), os dois «Adicionar»
function coisaNova() {
  const t = S.ui.tab === 'mais' && S.ui.maisTela;
  if (t) return { bancos: 'Novo banco', caixa: 'Novo fixo', categorias: 'Nova categoria' }[t] || '';  // 1.174.0: nos Benefícios, a escolha
  if (S.ui.tab === 'investimentos') return 'Novo investimento';
  if (S.ui.tab === 'caixa') return S.ui.cxFiltro === 'entradas' ? 'Novo recebimento' : 'Nova despesa';
  return '';
}
function attrsAdicionar() {
  const c = coisaNova();
  return c ? `aria-label="Adicionar: ${c.toLowerCase()}" title="${c}"` : 'aria-label="Adicionar" title="Adicionar"';
}
function pintarNav() {
  NUMERO = numeroAgora();
  $('#nav .in').innerHTML = ABAS.map(([k, n, i]) => k === 'add'
    ? `<button class="add" data-a="novo" ${attrsAdicionar()}><span class="pill">${ic('plus')}</span></button>`
    : `<button class="${S.ui.tab === k ? 'on' : ''}" data-a="tab" data-v="${k}" ${S.ui.tab === k ? 'aria-current="page"' : ''}${k === 'inicio' ? falaAgora() : ''}>${ic(i)}${n}${k === 'inicio' ? seloAgora() : ''}</button>`).join('');
}

// Computador (1000 px ou mais): barra lateral no lugar das abas de baixo, como no ResolvIA, no CronologIA e no InventarIA.
// Seções, Buscar (tecla /), os bancos e as pessoas com dinheiro aqui; cada um abre a Carteira já filtrada.
function irBuscar() {
  // como o Buscar dos outros apps: procura em todos os investimentos
  Object.assign(S.ui, { tab: 'investimentos', filtro: 'todos', pessoa: null, banco: null });
  salvarUI(); render(); window.scrollTo(0, 0);
  const q = $('#q'); if (q) q.focus();
}
/* 1.194.0 (o dono: "os menus dos 8 apps com opção de retrair o menu da direita quando aberto em tela grande"): o botão ao lado do nome
   recolhe a barra para só os ícones das telas, e a tela ganha a largura; o aparelho lembra. O lado-curto do body só vale com a
   barra à vista (styles.css) */
let CURTO = store.get('ladoCurto', false) === true;
const vestirLado = () => document.body.classList.toggle('lado-curto', CURTO);
const dicaLado = nome => CURTO ? ` title="${nome}"` : '';
const dobraLado = () => { const n = CURTO ? 'Abrir o menu' : 'Recolher o menu'; return `<button type="button" class="side-dobra" data-a="lado-dobrar" tabindex="-1" aria-label="${n}" title="${n}">${ic(CURTO ? 'panel-left-open' : 'panel-left-close')}</button>`; };
function dobrarLado() {
  CURTO = !CURTO;
  store.set('ladoCurto', CURTO);
  vestirLado(); pintarLado();
  window.dispatchEvent(new Event('resize'));  // as colunas, os números e os gráficos na largura nova
}
vestirLado();
function pintarLado() {
  let el = $('#lado');
  if (!el) { el = document.createElement('aside'); el.id = 'lado'; el.setAttribute('aria-label', 'Menu'); document.body.prepend(el); }
  const d = S.d, u = S.ui, tab = u.tab;
  // com um banco ou uma pessoa aberta, só ele fica marcado (como a lista aberta no ResolvIA)
  const naCarteira = tab === 'investimentos';
  const itemAberto = naCarteira && ((u.banco && u.filtro === 'todos') || (u.filtro === 'terc' && u.pessoa && !u.banco));
  // 1.113.0 (o dono: "Só pressionar Scroll do meio no menu lateral deveria abrir uma nova página"): o data-caminho do abanova.js
  const noRel = tab === 'mais' && (maisTela() === 'relatorio' || maisTela() === 'graficos');
  const link = (k, n, i) => `<button class="side-link" data-a="tab" data-v="${k}" data-caminho="/${k === 'inicio' ? 'agora' : k}"${tab === k && !(k === 'investimentos' && itemAberto) && !(k === 'mais' && noRel) ? ' aria-current="page"' : ''}${k === 'inicio' ? falaAgora() : ''}${dicaLado(n)}>${ic(i)}<span>${n}</span>${k === 'inicio' ? seloAgora() : ''}</button>`;
  let h = `<div class="side-alto"><button type="button" class="side-brand marca" data-a="tab" data-v="inicio" tabindex="-1" aria-label="Ir para o Agora" title="Agora">${iconeApp()}${CURTO ? '' : 'Gerenc<span>IA</span>'}</button>${dobraLado()}</div><nav class="side-nav" aria-label="Seções">
    ${link('inicio', 'Agora', 'clock')}
    ${/* 1.127.1 (o dono: "eliminar o Buscar do gerencia… pq ele nada mais abre do que os investimentos"): sem o Buscar; a tecla / continua */ ''}
    ${/* 1.157.0 (o dono, com o print do Caixa na barra lateral: "tira esse cara em vermelho ali"): sem o número das atrasadas */ ''}    ${link('caixa', 'Caixa', 'fluxo')}
    ${link('investimentos', 'Investimentos', 'wallet')}
    ${/* 1.120.0 (o PADROES.md, «Tela grande»: o Relatório na barra lateral; o Mais não repete) */ ''}<button class="side-link" data-a="mais-tela" data-v="graficos" data-caminho="/graficos"${maisTela() === 'graficos' ? ' aria-current="page"' : ''}${dicaLado('Gráficos')}>${ic('chart-column')}<span>Gráficos</span></button>
    <button class="side-link" data-a="mais-tela" data-v="relatorio" data-caminho="/relatorio"${maisTela() === 'relatorio' ? ' aria-current="page"' : ''}${dicaLado('Relatório')}>${ic('clipboard-list')}<span>Relatório</span></button>
    ${/* 1.145.0: o Relatório de oportunidades e benefícios é uma aba do Relatório (sem a linha Oportunidades) */ ''}
    ${link('mais', 'Mais', 'dots')}</nav>`;
  const pb = new Map();
  for (const i of d.investimentos) pb.set(i.banco || '', (pb.get(i.banco || '') || 0) + valorHoje(i));
  const bancos = [...pb].sort((a, b) => b[1] - a[1]);
  if (bancos.length) {
    h += `<div class="side-h"><span>Bancos</span><small>${bancos.length}</small></div><div class="side-lista">${bancos.map(([id, v]) => {
      const b = bancoDe(id), on = naCarteira && u.banco === (id || '-') && u.filtro === 'todos';
      return `<button class="side-item" data-a="lado-banco" data-v="${esc(id || '-')}" data-caminho="/banco/${encodeURIComponent(id || '-')}"${on ? ' aria-current="page"' : ''}><span class="side-tile" style="--c:${corOk(b?.cor) || 'var(--c0)'}">${esc((b?.nome || '?').slice(0, 1).toUpperCase())}</span><span class="sl-nome">${esc(b?.nome || 'Sem banco')}</span><span class="sl-num">${brlLado(v)}</span></button>`;
    }).join('')}</div>`;
  }
  const ps = pessoas();
  if (ps.length) {
    h += `<div class="side-h"><span>De terceiros</span><small>${ps.length}</small></div><div class="side-lista">${ps.map(p => {
      const v = d.investimentos.filter(i => i.titular === 'terceiros' && dono(i) === p).reduce((s2, i) => s2 + valorHoje(i), 0);
      const on = naCarteira && u.filtro === 'terc' && u.pessoa === p && !u.banco;
      return `<button class="side-item" data-a="pessoa" data-v="${esc(p)}" data-caminho="/pessoa/${esc(encodeURIComponent(p))}"${on ? ' aria-current="page"' : ''}><span class="side-tile${corDaPessoa(p) ? '' : ' terc'}"${corDaPessoa(p) ? ` style="--c:${corDaPessoa(p)}"` : ''}>${esc(p.slice(0, 1).toUpperCase())}</span><span class="sl-nome">${esc(p)}</span><span class="sl-num">${brlLado(v)}</span></button>`;
    }).join('')}</div>`;
  }
  h += `<p class="side-foot">GerencIA ${VERSAO}${DEMO ? ' · prévia' : ''}</p>`;
  el.innerHTML = h;
}

// Números grandes que não cabem diminuem até caber. Pela proporção (largura que cabe ÷ largura do texto), em até 4 passos:
// funciona também quando o celular aumenta as letras (fonte grande no Android), em que o tamanho medido não é o aplicado.
function ajustarTextos() {
  const els = $$('.stat-duo b, .inv-valor, .hl-n, .cxv-v, .inv-sec > .rot > b');  // 1.177.0: os números do Caixa do mês
  els.forEach(el => { el.style.fontSize = ''; });
  for (const el of els) {
    for (let n = 0; n < 4 && el.scrollWidth > el.clientWidth + 1; n++) {
      const atual = parseFloat(el.style.fontSize) || parseFloat(getComputedStyle(el).fontSize);
      el.style.fontSize = Math.max(12, atual * (el.clientWidth / el.scrollWidth) * 0.97).toFixed(2) + 'px';
    }
  }
  // 1.192.0: os três valores embaixo do placar encolhem juntos, até a soma das colunas caber no painel
  $$('.placar-cols').forEach(g => {
    const bs = $$('b', g), soma = () => [...g.children].reduce((s, e) => s + e.offsetWidth, 0);
    bs.forEach(b => { b.style.fontSize = ''; });
    for (let fs = 19; fs >= 12 && soma() > g.clientWidth + 1; fs--) bs.forEach(b => { b.style.fontSize = fs + 'px'; });
  });
  // Vencimentos com muitas colunas (muitos anos, 320 px). 1.192.0: a letra não desce de 12 px (chegava a 9): os nomes do eixo
  // que não cabem ficam um sim, um não, e os valores em cima das colunas saem (tocar na coluna mostra os dois)
  $$('.venc-card').forEach(c => {
    const nomes = $$('.venc-eixo span', c), hoje = Math.max(0, nomes.findIndex(e => e.classList.contains('hoje')));
    c.classList.remove('um-sim', 'sem-valor');
    nomes.forEach(e => e.classList.remove('pula'));
    if (nomes.some(e => e.scrollWidth > e.clientWidth + 1)) {  // o de hoje e o Imediato (que tem a largura dele) nunca saem
      c.classList.add('um-sim');
      nomes.forEach((e, k) => e.classList.toggle('pula', (k - hoje) % 2 !== 0 && e.textContent !== 'Imediato'));
    }
    if ($$('.venc-bar small', c).some(e => e.scrollWidth > e.parentElement.clientWidth + 1)) c.classList.add('sem-valor');
  });
  // os dois números de cada par ficam do mesmo tamanho (o menor dos dois)
  $$('.stat-duo').forEach(duo => {
    const bs = $$('b', duo).filter(b => b.parentElement.parentElement === duo && b.style.fontSize);
    if (!bs.length) return;
    const fs = Math.min(...bs.map(b => parseFloat(b.style.fontSize)));
    $$('b', duo).filter(b => b.parentElement.parentElement === duo).forEach(b => { b.style.fontSize = fs + 'px'; });
  });
}
function desenharGraficos() {
  for (const [k, desenhar] of DESENHOS) { const el = $(`[data-des="${k}"]`); if (el) el.innerHTML = desenhar(); }
  if (S.ui.tab === 'investimentos' && $('#ch-evo')) desenharEvolucao();
  if (S.ui.tab === 'caixa' && S.ui.cxModo === 'fluxo') { desenharFluxo(); desenharSaldo(); }
  if (maisTela() === 'graficos') {  // 1.159.0: os gráficos e, depois deles (a altura de cada cartão), o mosaico
    desenharFluxo(); desenharSaldo();
    if ($('#ch-evo')) desenharEvolucao();
    mosaicoG();
  }
  if (maisTela() === 'config') mosaicoG();  // 1.160.0: as Configurações em duas colunas
}
try { document.fonts.ready.then(() => { ajustarTextos(); desenharGraficos(); }); } catch (e) { /* ok */ }

// 1.71.2 (padrão da família): quando as abas não cabem, a ponta de onde há mais some aos poucos, com uma seta; o tamanho
// de cada aba é acompanhado (muda quando a fonte do app termina de carregar)
let OLHO_ABAS = null;
function marcarAbas() {
  const t = $('.abas-wrap > .mais-abas');
  if (!t) return;
  t.parentElement.classList.toggle('tem-esq', t.scrollLeft > 2);
  t.parentElement.classList.toggle('tem-dir', t.scrollLeft + t.clientWidth < t.scrollWidth - 2);
  if (window.ResizeObserver && (!OLHO_ABAS || OLHO_ABAS.t !== t)) {
    if (OLHO_ABAS) OLHO_ABAS.ro.disconnect();
    const ro = new ResizeObserver(() => marcarAbas());
    ro.observe(t);
    t.querySelectorAll('button').forEach(b => ro.observe(b));
    OLHO_ABAS = { t, ro };
  }
}
document.addEventListener('scroll', ev => { if (ev.target.classList && ev.target.classList.contains('mais-abas')) marcarAbas(); }, true);
/* 1.72.0 (padrão da família): toda seção (cartão com cabeçalho) fecha e abre num toque no cabeçalho, com a seta no
   canto; o aparelho lembra as fechadas (a chave é o id do cartão, o data-card ou o título) */
const DOBRA_KEY = 'gerencia.fechadas';
let FECHADAS = null;
function fechadas() {
  if (!FECHADAS) { try { FECHADAS = new Set(JSON.parse(localStorage.getItem(DOBRA_KEY) || '[]')); } catch (e) { FECHADAS = new Set(); } }
  return FECHADAS;
}
const chaveDobra = card => {
  const t = card && card.querySelector(':scope > .mais-head h2, :scope > .rot .rot-t');
  return card ? card.id || (card.dataset && card.dataset.card) || (t ? t.textContent.trim() : '') : '';
};
function aplicarDobras(raiz = document) {
  const f = fechadas();
  for (const cab of raiz.querySelectorAll('.card > .mais-head, .card > .rot')) {
    const card = cab.parentElement, k = chaveDobra(card);
    if (!k) continue;
    // 1.147.0: um cartão com data-fechado começa fechado (a Tabela por mês do Fluxo); aberto, fica guardado como «+chave»
    const off = card.hasAttribute('data-fechado') ? !f.has('+' + k) : f.has(k);
    card.classList.add('dobra');
    card.classList.toggle('fechada', off);
    cab.setAttribute('role', 'button');
    cab.tabIndex = -1;  // 1.111.0 (o dono: "o tab foca em expandir/retrair, quando nunca deveria")
    cab.setAttribute('aria-expanded', off ? 'false' : 'true');
  }
}
function alternarDobra(cab) {
  const card = cab.parentElement, k0 = chaveDobra(card);
  if (!k0) return;
  const k = card.hasAttribute('data-fechado') ? '+' + k0 : k0;
  const f = fechadas();
  if (f.has(k)) f.delete(k); else f.add(k);
  try { localStorage.setItem(DOBRA_KEY, JSON.stringify([...f])); } catch (e) { /* janela anônima: só por agora */ }
  aplicarDobras();
  ajustarTextos();
  desenharGraficos();
}
const cabDobra = ev => {
  const cab = ev.target.closest && ev.target.closest('.card.dobra > .mais-head, .card.dobra > .rot');
  return cab && !ev.target.closest('button, a, input, select, textarea, label, summary, [data-a]') ? cab : null;
};
document.addEventListener('click', ev => { const cab = cabDobra(ev); if (cab) alternarDobra(cab); });
document.addEventListener('keydown', ev => {
  if (ev.key !== 'Enter' && ev.key !== ' ') return;
  const cab = cabDobra(ev);
  if (cab) { ev.preventDefault(); alternarDobra(cab); }
});

/* 1.74.0: um campo de uma janela ou de uma tela (Cor, Observação, Página de ofertas, Toque para cadastrar) também fecha
   num toque no título (.dobra-c, o título é o primeiro .lbl); fechado, o escolhido ou o escrito ao lado (.fl-val) */
const CAMPOS_KEY = 'gerencia.campos';
let CAMPOS_F = null;
function camposFechados() {
  if (!CAMPOS_F) { try { CAMPOS_F = new Set(JSON.parse(localStorage.getItem(CAMPOS_KEY) || '[]')); } catch (e) { CAMPOS_F = new Set(); } }
  return CAMPOS_F;
}
/* 1.89.0 (o dono: "esse adicionar com essas opçõezinhas de retrair tem que mostrar o que foi selecionado do ladinho"):
   nas janelas, todo campo de escolher (os chips, as opções lado a lado, os quadrinhos, as datas) fecha pelo título,
   como nos outros apps; fechado, o escolhido vai ao lado (.fl-val.fl-auto, lido dos botões marcados), menos quando o
   campo já diz o seu (a .fl-val dele) */
const SUB_C = 'small, .sub, .badge, .ajuda';
const textoBotao = b => [...b.childNodes].filter(n => n.nodeType === 3 || (n.nodeType === 1 && !n.matches(SUB_C) && n.tagName !== 'svg'))
  .map(n => n.textContent).join(' ').replace(/\s+/g, ' ').trim();
// 1.192.0: um campo com várias partes diz, fechado, o que elas formam: «07:30 às 17:30, 1 h de pausa» (dizia só a pausa) e as
// pessoas de um banco (dizia a primeira e o nome da aba aberta)
const DIZ_CAMPO = {
  horario: () => {
    const p = pausaDe(HF), a = minDe(HF.ini), b = minDe(HF.fim);
    return a == null || b == null ? '' : `${hhmm(a)} às ${hhmm(b)}${p == null ? '' : `, ${p ? pausaTxt(p) + ' de' : 'sem'} pausa`}`;
  },
  pessoas: () => [...new Set(FB.contas.map(k => String(k.pessoa || '').trim()).filter(Boolean))].join(', '),
};
function valorCampo(c) {
  const diz = DIZ_CAMPO[c.dataset.valor];
  if (diz) return diz();
  if (c.hasAttribute('data-opcoes')) return [...c.querySelectorAll('.sw.on')].map(b => b.getAttribute('aria-label')).join(', ');
  const meu = el => el.closest('.campo') === c && !el.closest('.lbl, .outro-n') && !el.matches('.sw');  // 1.192.0: o número do Outro já está no data-diz
  // 1.143.0 (o dono, com o print das milhas: "também deve ficar retraivel"): um campo que junta vários (Saldo e nível,
  // Próximo nível) diz o escrito em cada um, com a unidade e o rótulo curto (data-rot): «Ouro, pede 25.000, tem 3.200»
  if (c.hasAttribute('data-junta')) return [...c.querySelectorAll('input.inp, input[inputmode]')].filter(meu).map(i => {
    const t = String(i.value || '').trim(), n = i.inputMode === 'numeric' ? numInt(t) : NaN, v = n > 0 ? NF0.format(n) : t, pre = i.closest('.pref'), sp = pre && pre.querySelector(':scope > span');
    if (!v) return '';
    const antes = sp && sp.compareDocumentPosition(i) & Node.DOCUMENT_POSITION_FOLLOWING;
    return [i.dataset.rot, antes ? sp.textContent.trim() : '', v, sp && !antes ? sp.textContent.trim() : ''].filter(Boolean).join(' ');
  }).filter(Boolean).join(', ');
  const v = [...c.querySelectorAll('.on, [aria-pressed="true"], [aria-checked="true"]')]
    .filter(b => meu(b) && b.matches('button, .chip, .op, [role="radio"]'))
    .map(b => b.dataset.diz || textoBotao(b) || b.getAttribute('title') || b.getAttribute('aria-label') || '').filter(Boolean);
  return [...new Set([textoCampo(c), ...v].filter(Boolean))].join(', ');
}
// 1.127.1: o escrito num campo de texto (com o R$ da frente); a senha nunca aparece
function textoCampo(c) {
  const meu = el => el.closest('.campo') === c && !el.closest('.lbl, .outro-n');
  const i = [...c.querySelectorAll('input:not([type="hidden"]):not([type="checkbox"]):not([type="radio"]):not([type="file"]), textarea, select')].find(meu);
  const lido = !i && [...c.querySelectorAll('.pref > b')].find(meu);
  const v = i ? String(i.tagName === 'SELECT' ? ((i.selectedOptions || [])[0] || {}).textContent || '' : i.value || '').replace(/\s+/g, ' ').trim() : lido ? lido.textContent.trim() : '';
  if (!v) return '';
  if (i && (i.type === 'password' || i.id === 'sn-senha' || i.id === 'ia-senha')) return '••••';
  const pre = (i || lido).closest('.pref'), sp = pre && pre.querySelector(':scope > span');
  return (sp ? sp.textContent.trim() + ' ' : '') + v;
}
// 1.127.1 (o dono, na Nova senha: "opcao de fechar tudo e de retrair aqui"; à pergunta, "Todos menos o nome"): numa janela,
// todo campo com título fecha, também os de texto, menos o nome do que se cria (o PADROES.md: "O nome do que se cria não fecha")
const NOME_CAMPO = '#lf-valor, #sn-nome, #b-nome, #cat-nome, #fmeta-ganha, #frem-nome, #iae-nome, #f-nome, #lf-desc, [data-fben="nome"]';
const nomeDoTitulo = t => [...t.childNodes].filter(n => n.nodeType === 3 || (n.nodeType === 1 && !n.matches('.fl-val, .opc') && n.tagName !== 'svg')).map(n => n.textContent).join('').trim();
// sem nada escolhido: «Sem categoria», «Ninguém» (Quem…), «Nenhuma» (uma palavra feminina) ou «Nenhum», como nos outros apps
function vazioDe(titulo) {
  const t = String(titulo || '').trim();
  if (/^categoria/i.test(t)) return 'Sem categoria';
  if (/^quem\b/i.test(t)) return 'Ninguém';
  return /^(opç|notas?|observaç|lista|cor\b|fotos?|imagens?|descriç|data|hora|frequência|conta|pessoa|forma|parcela|situaç|moeda|trazer|senha|página|milhas|quantidade|taxa|qual conta|de qual conta|para qual conta)/i.test(t) ? 'Nenhuma' : 'Nenhum';
}
function camposDeEscolha(raiz) {
  for (const c of raiz.querySelectorAll('.folha .campo:not(.dobra-c)')) {
    const t = c.querySelector(':scope > .lbl, :scope > label');
    if (!t || c.hasAttribute('data-sem-dobra') || c.parentElement.closest('.campo') || c.querySelector(NOME_CAMPO)) continue;
    const nome = nomeDoTitulo(t);
    if (!nome) continue;
    t.classList.add('lbl');  // o <label> do campo de texto vira o título que fecha, como o .lbl
    c.classList.add('dobra-c');
    c.dataset.dobra = 'c:' + nome;
  }
  for (const c of raiz.querySelectorAll('.dobra-c')) {
    const t = c.querySelector(':scope > .lbl');
    if (!t || t.querySelector(':scope > .fl-val:not(.fl-auto)')) continue;
    // 1.93.2 (o dono: "quando retraído sem selecionar nada deve estar como nenhum… em todos os apps")
    const nome = nomeDoTitulo(t);
    const v = valorCampo(c) || (c.classList.contains('dc') ? 'Sem data' : vazioDe(nome)), span = t.querySelector(':scope > .fl-auto');  // 1.192.0: a data vazia, «Sem data»
    if (span) span.textContent = '· ' + v;
    else t.insertAdjacentHTML('beforeend', `<span class="fl-val fl-auto">· ${esc(v)}</span>`);
  }
}
function aplicarCampos(raiz = document) {
  const f = camposFechados();
  camposDeEscolha(raiz);
  for (const c of raiz.querySelectorAll('.dobra-c')) {
    const t = c.querySelector(':scope > .lbl, :scope > .ben-grupo-cab'), k = c.dataset.dobra;
    if (!t || !k) continue;
    // 1.148.0: um campo com data-fechado começa fechado (o Descontos na fonte vazio); aberto, fica guardado como «+chave»
    const off = (c.hasAttribute('data-fechado') ? !f.has('+' + k) : f.has(k)) && !c.querySelector('.erro, [aria-invalid="true"], .msg-erro');  // com erro, aberto
    c.classList.toggle('shut', off);
    t.setAttribute('role', 'button');
    t.tabIndex = -1;
    t.setAttribute('aria-expanded', off ? 'false' : 'true');
  }
  linhasFixas(raiz);
}
/* 1.127.1 (o dono: "deve ter a linha separadora acima e no final dos campos que nunca retraem (normalmente a descrição)…
   vale para qualquer outro app, é um padrão"): numa janela, o trecho do que nunca fecha (o tipo, o valor, a descrição) entre
   dois campos que fecham tem a linha fina acima (.fixo-ini) e no fim (.fixo-fim); no começo ou no fim da janela, só a do
   lado de dentro */
function linhasFixas(raiz) {
  const corpos = raiz.matches && raiz.matches('.folha-corpo') ? [raiz] : [...raiz.querySelectorAll('.folha-corpo')];
  for (const corpo of corpos) {
    const filhos = [...corpo.children].filter(e => !e.matches('datalist, .dobrar-linha, script, template') && getComputedStyle(e).display !== 'none');
    for (const e of filhos) e.classList.remove('fixo-ini', 'fixo-fim');
    // o que fecha: o campo que fecha pelo título e o que abre num botão dele (a Observação)
    const dobra = e => e.matches('.dobra-c, .campo:has(> .abre)');
    // o dono: "só tem que cuidar para não duplicar as linhas… aqui na parte de cima já tem a linha então não é para criar outra"
    const borda = (e, lado) => parseFloat(getComputedStyle(e)[lado]) > 0;
    filhos.forEach((e, i) => {
      if (dobra(e) || !e.matches('.campo')) return;
      let a = i, z = i;
      while (a > 0 && !dobra(filhos[a - 1])) a--;
      while (z < filhos.length - 1 && !dobra(filhos[z + 1])) z++;
      if (a > 0 && !borda(filhos[a - 1], 'borderBottomWidth')) filhos[a].classList.add('fixo-ini');
      if (z < filhos.length - 1 && !borda(filhos[z + 1], 'borderTopWidth')) filhos[z].classList.add('fixo-fim');
    });
  }
}
function alternarCampo(t) {
  const c = t.parentElement, k = (c.hasAttribute('data-fechado') ? '+' : '') + c.dataset.dobra, f = camposFechados();
  if (f.has(k)) f.delete(k); else f.add(k);
  try { localStorage.setItem(CAMPOS_KEY, JSON.stringify([...f])); } catch (e) { /* janela anônima: só por agora */ }
  aplicarCampos();
}
const tituloCampo = ev => ev.target.closest && !ev.target.closest('button, a, input, select, textarea, [data-a]') ? ev.target.closest('.dobra-c > .lbl, .dobra-c > .ben-grupo-cab') : null;
document.addEventListener('click', ev => { const t = tituloCampo(ev); if (t) { ev.preventDefault(); alternarCampo(t); } });  // o <label> não põe o foco no campo (o teclado do celular)
document.addEventListener('keydown', ev => {
  if (ev.key !== 'Enter' && ev.key !== ' ') return;
  const t = tituloCampo(ev);
  if (t) { ev.preventDefault(); alternarCampo(t); }
});

function render() {
  if (!S.d) return;
  aplicarTema();
  const telas = { inicio: telaInicio, caixa: telaCaixa, investimentos: telaInvest, mais: telaMais };
  if (S.lsel && !(S.ui.tab === 'caixa' && S.ui.cxModo === 'lista' && temCaixa())) S.lsel = null;
  if (maisTela() !== 'config') for (const k of Object.keys(BUSCA)) if (k !== 'mais-' + maisTela()) delete BUSCA[k];  // 1.110.0: a busca é da tela de onde se saiu
  const foco = document.activeElement && document.activeElement.dataset && document.activeElement.dataset.ui;
  const pos = foco ? document.activeElement.selectionStart : null;
  DESENHOS.clear();
  $('#app').innerHTML = (telas[S.ui.tab] || telaInicio)();
  aplicarDobras();
  aplicarCampos($('#app'));
  iconesCampos($('#app'));
  pintarNav();
  pintarLado();
  marcarTela();
  desenharGraficos();
  { const t = $('.mais-abas'), on = t && $('button.on', t); if (on) { const l = on.offsetLeft - 8, r = on.offsetLeft + on.offsetWidth + 8; if (l < t.scrollLeft) t.scrollLeft = l; else if (r > t.scrollLeft + t.clientWidth) t.scrollLeft = r - t.clientWidth; } }
  marcarAbas();
  ajustarTextos();
  requestAnimationFrame(ajustarTextos);
  // um pedido de cada vez: enquanto a resposta não chega, redesenhar Mais não pede de novo
  if (S.ui.tab === 'mais' && !S.ia && !S.iaPedido && !DEMO && iaOn() && !FALTA.has('ia')) carregarIA();
  // 1.185.0: o Uso da IA dos Gráficos lê o mesmo uso das Configurações
  if ((maisTela() === 'graficos' || (maisTela() === 'config' && (maisAba() === 'integracoes' || temBusca('config')))) && usoVelho()) carregarUso();
  if (maisTela() === 'config' && (maisAba() === 'dados' || temBusca('config')) && !FALTA.has('backups')) pedirBackups();
  if (foco) { const el = $(`[data-ui="${foco}"]`); if (el) { el.focus(); try { el.setSelectionRange(pos, pos); } catch (e) { /* ok */ } } }
  aplicarBuscas();  // 1.110.0
  focoInvest();  // 1.127.0
  pintarRelatorio();  // 1.120.0
  if (FOLHA) pintarFolha();
  if (maisTela() === 'beneficios') verAvisos();  // 1.192.0
}

// Uma tela de Mais ocupa uma entrada no histórico ({ tela }): o Voltar do celular (ou do navegador) volta para onde
// se estava, o menu (ou a aba do atalho que abriu a tela). Saindo da tela de outro jeito (‹ Mais, a barra de baixo,
// arrastar), a entrada dela é desfeita, para o Voltar seguinte não cair nela. As janelas (folhas) ficam por cima.
let TELA_VISTA = '', TELA_DE = null;
const histTela = () => { try { return (history.state && history.state.tela) || ''; } catch (e) { return ''; } };
function marcarTela() {
  if (FOLHA || CAM) return;
  if (VOLTA !== null) { TELA_PEND = true; return; }  // o pushState antes do Voltar pendente: o Voltar o desfaria
  const agora = maisTela(), antes = TELA_VISTA;
  TELA_VISTA = agora;
  if (agora === antes) return;
  try {
    if (agora) { if (histTela()) history.replaceState({ tela: agora }, ''); else history.pushState({ tela: agora }, ''); }
    else if (histTela() === antes) history.back();
  } catch (e) { /* ok */ }
}
// um atalho para um quadro de Mais (Índices, Dicas...) abre a tela (e a aba de Configurações) onde ele está
const MAIS_ANCORA = { indices: ['invest'], oportunidades: ['invest'], 'op-oport': ['config', 'opcoes'], 'op-ben': ['config', 'opcoes'], 'perda-bens': ['config', 'opcoes'], dicas: ['invest'], fixos: ['caixa'], categorias: ['categorias'], ia: ['config', 'integracoes'], bens: ['config', 'integracoes'] };
function irPara(tab, ancora, tela = '') {
  if (tela === 'relob') { S.ui.relAba = 'ob'; tela = 'relatorio'; }  // 1.145.0: a aba Benefícios e oportunidades do Relatório
  const de = S.ui.tab, antes = maisTela();
  S.ui.tab = tab;
  S.ui.maisTela = tab === 'mais' && Object.keys(MAIS_TELAS).includes(tela) ? tela : '';
  const agora = maisTela();
  if (!agora) TELA_DE = null;
  else if (agora !== antes) TELA_DE = (antes || de === 'mais') ? null : de; // do menu (ou de outra tela de Mais), o Voltar vai ao menu
  salvarUI();
  render();
  if (entraDe) { // arrastou para o lado: a tela nova entra pelo lado para onde o dedo foi
    const d = entraDe;
    entraDe = 0;
    const app = $('#app');
    if (app.animate && !matchMedia('(prefers-reduced-motion: reduce)').matches) {
      app.animate([{ opacity: 0, transform: `translateX(${d > 0 ? 40 : -40}px)` }, { opacity: 1, transform: 'none' }], { duration: 280, easing: 'cubic-bezier(0.2, 0.8, 0.2, 1)' });
    }
  }
  if (ancora) { const el = document.getElementById(ancora); if (el) { el.scrollIntoView({ block: 'start' }); return; } }
  window.scrollTo(0, 0);
}

/* ------------------------------------------------------------------ eventos */
document.addEventListener('click', ev => {
  const el = ev.target.closest('[data-a]');
  if (!el) return;
  const a = el.dataset.a, v = el.dataset.v, id = el.dataset.id;
  switch (a) {
    case 'tab': { // a barra de baixo (Mais abre o menu) ou um atalho para um quadro de Mais
      const al = v === 'mais' && MAIS_ANCORA[el.dataset.ancora];
      if (al && al[1]) S.ui.maisAba = al[1];
      irPara(v, el.dataset.ancora, al ? al[0] : '');
      break;
    }
    case 'mais-tela': irPara('mais', null, v); break;
    case 'lado-dobrar': dobrarLado(); break;
    case 'mais-volta': irPara('mais'); break;
    case 'dc': case 'dc-cal': case 'dc-mes': case 'dc-meses': case 'dc-ir': dcAcao(a, id, v || ''); break;
    case 'novo':
      // 1.108.0 (PADROES.md: "o Adicionar do meio sabe onde está"): em Mais › Bancos, um banco; em Mais › Benefícios, um benefício
      // 1.157.0 (o dono: "o nova categoria pode sumir pq o botão adicionar lá em cima já deve fazer isto"): em Categorias, uma
      if (S.ui.tab === 'mais' && S.ui.maisTela === 'bancos') abrirBanco(null);
      else if (S.ui.tab === 'mais' && S.ui.maisTela === 'categorias') abrirCategoria(null, 'despesa');
      else if (S.ui.tab === 'mais' && S.ui.maisTela === 'beneficios') abrirEscolhaBen();  // 1.174.0: benefício ou oportunidade
      else if (S.ui.tab === 'mais' && S.ui.maisTela === 'caixa') abrirLancamento(null, { tipo: 'despesa', repete: 'mensal' });
      // 1.115.0 (o dono: "se eu clico em adicionar dentro da lista de compras ele deve já sugerir por padrão… vale para todos
      // os apps"): o banco escolhido nos Filtros também vem junto
      else if (S.ui.tab === 'investimentos') abrirInvestimento(null, Object.assign({}, S.ui.filtro === 'terc' && S.ui.pessoa ? { titular: 'terceiros', terceiro: S.ui.pessoa } : {},
        S.ui.banco && S.ui.banco !== '-' && bancoDe(S.ui.banco) ? { banco: S.ui.banco } : {}));
      else if (S.ui.tab === 'caixa') abrirLancamento(null, { tipo: S.ui.cxFiltro === 'entradas' ? 'receita' : 'despesa' });
      else abrirEscolhaNovo();
      break;
    case 'novo-inv': abrirInvestimento(null); break;
    case 'lanc-novo': abrirLancamento(null, { tipo: v === 'receita' ? 'receita' : 'despesa' }); break;
    // 1.108.0 (PADROES.md: Nova <coisa> no fim da lista): a Nova despesa já em Todo mês
    case 'fixo-novo': abrirLancamento(null, { tipo: 'despesa', repete: 'mensal' }); break;
    case 'lanc': abrirLancamento(id); break;
    case 'lsel-comecar': lselComecar(); break;
    case 'lsel-fim': lselFim(); break;
    case 'lsel-marcar': if (S.lsel) { if (S.lsel.has(id)) S.lsel.delete(id); else S.lsel.add(id); render(); } break;
    case 'lsel-todos': { const P = S.lselPodem || [], todos = P.length && P.every(x => S.lsel.has(x)); S.lsel = new Set(todos ? [] : P); render(); break; }
    case 'lsel-alterar': lselAlterar(); break;
    case 'lsel-apagar': lselApagar(); break;
    case 'lt-set': if (LT) { LT[el.dataset.k] = v; pintarFolha(); } break;
    case 'lt-ok': lselSalvar(); break;
    case 'lanc-pagar': {
      const l = acharLanc(id);
      if (l && ehRec(l) && (temPartes(l) || temDescontos(l))) { abrirLancamento(id); Object.assign(LF, { pago: true, pagoMexido: true, descAberto: true, confirmando: true }); pintarFolha(); }
      else abrirPagar(id);
      break;
    }
    case 'pg-ok': confirmarPagar(); break;
    case 'inv-aplicar': abrirAplicar(v); break;
    case 'inv-transferir': abrirTransferir(v); break;
    case 'tr-para': TR.para = v; if (TR.erro === 'para') TR.erro = ''; pintarFolha(); break;
    case 'tr-tudo': { const de = S.d.investimentos.find(i => i.id === TR.de); if (de) { TR.valor = round2(valorHoje(de)); TR.erro = ''; } pintarFolha(); break; }
    case 'tr-apagar': TR.apagar = !!v; pintarFolha(); break;
    case 'tr-ok': confirmarTransferir(); break;
    case 'ap-destino': AP.destino = v; pintarFolha(); break;
    case 'ap-modo': if (AP.modo !== v) { Object.assign(AP, { modo: v, valor: 0, total: 0, erro: '' }); pintarFolha(); requestAnimationFrame(() => { const x = $('#ap-v'); if (x) x.focus(); }); } break;
    case 'ap-conta': AP.conta = v; pintarFolha(); break;
    case 'ap-ok': confirmarAplicar(); break;
    case 'pg-inv': PG.inv = v; PG.erroInv = ''; pintarFolha(); break;
    case 'lf-inv': LF.investimento = v; LF.erroInv = ''; delete LF.erros.investimento; pintarFolha(); break;
    case 'fatura-abrir': S.ui.faturaAberta = S.ui.faturaAberta === v ? null : v; render(); break;
    case 'fatura-pagar': pagarFatura(v); break;
    case 'pf-ok': confirmarFatura(); break;
    case 'pf-compras': PF.compras = !PF.compras; pintarFolha(); break;
    case 'cx-ajuste': abrirAjuste(); break;
    case 'aj-ok': confirmarAjuste(); break;
    case 'aj-sinal': if (AJ) { AJ.neg = v === '-'; pintarFolha(); } break;
    case 'cx-modo': S.ui.cxModo = v; S.ui.cxSel = null; salvarUI(); render(); break;
    case 'cx-mes': S.ui.cxMes = +v === 0 ? null : addYm(mesCaixa(), +v); S.ui.faturaAberta = null; S.ui.cxSel = null; render(); break;
    case 'comp-modo': {
      // 1.150.0: no salário, sem escolha, o primeiro recebimento fixo
      const fx = v === 'salario' && !recebimentosFixos().some(r => r.id === S.d.ajustes.mes_fixo) ? (recebimentosFixos()[0] || {}).id || '' : null;
      persistir(d => { d.ajustes.mes_fecha = v; if (fx !== null) d.ajustes.mes_fixo = fx; },
        { ultimo: 'O mês fecha no último dia', dia: 'O mês fecha num dia fixo', salario: 'O mês fecha no salário' }[v]).then(ok => { if (ok) { S.ui.cxMes = null; S.previsaoRev = null; render(); } });
      break;
    }
    case 'cx-filtro': S.ui.cxFiltro = v; salvarUI(); render(); break;
    case 'cx-agrupar': store.set('agrupar', { ...store.get('agrupar', {}), caixa: v }); render(); break;
    case 'inv-agrupar': store.set('agrupar', { ...store.get('agrupar', {}), invest: v }); render(); break;
    case 'inv-grupo': { const f = new Set(store.get('inv-grupos', [])); f.has(v) ? f.delete(v) : f.add(v); store.set('inv-grupos', [...f]); render(); break; }
    case 'uso-por': { const g = store.get('agrupar', {}); g.uso = v; store.set('agrupar', g); semPularUso(render); break; }  // 1.184.0
    case 'agrupar-dobra': { alternarAlto('agrupar-fechado', v); if (v === 'uso') { semPularUso(render); break; } render(); break; }
    case 'nov-antes': S.novAntes = !S.novAntes; render(); break;  // 1.199.0: as Versões anteriores do Novidades da versão
    case 'filtros-dobra': alternarAlto('filtros-fechado', v); render(); break;
    case 'cx-grupo': { const f = new Set(store.get('cx-grupos', [])); f.has(v) ? f.delete(v) : f.add(v); store.set('cx-grupos', [...f]); render(); break; }
    case 'cx-periodo': if (v === 'outro') abrirPeriodo(); else { S.ui.cxPeriodo = v; salvarUI(); render(); } break;
    case 'cat-per': if (v === 'outro') abrirMesCat(); else if (CAT_PER.some(([k]) => k === v)) { S.ui.catPer = v; S.ui.cxSel = null; salvarUI(); render(); } break;  // 1.174.0
    case 'cat-ano': CAT_ANO += +v; pintarFolha(); break;
    case 'cat-mes': if (ymOk(v)) { Object.assign(S.ui, { catPer: 'outro', catMes: v, cxSel: null }); salvarUI(); fecharFolha(); render(); } break;
    case 'cx-per-pre': aplicarPeriodo(...v.split(',')); break;
    case 'cx-per-ok': aplicarPeriodo($('#per-atras').value, $('#per-frente').value); break;
    case 'g-anos-outro': abrirHorizonte(); break;
    case 'g-anos-pre': aplicarHorizonte(v); break;
    case 'g-anos-ok': aplicarHorizonte($('#hz-anos').value); break;
    case 'mais-aba': S.ui.maisAba = v; salvarUI(); render(); { const t = $('.mais-abas'); if (t && t.getBoundingClientRect().top < 0) t.scrollIntoView({ block: 'start' }); } break;
    case 'uso-dia': S.usoSel = v; render(); break;
    case 'bk-restaurar':
      confirmar({ titulo: 'Restaurar backup?', texto: `Os dados de agora são trocados pelos do backup <b>${esc(v)}</b>. Antes, o app guarda uma cópia do que existe hoje em Versões anteriores.`, botao: 'Restaurar',
        acao: () => api.restaurarBackup(v).then(d => { S.d = normalizar(d); if (FOLHA) fecharFolha(); render(); toast('Backup restaurado'); }).catch(e => toast(naoDeu('Não consegui restaurar.', e))) });
      break;
    // 1.156.0: os Gastos e os Recebimentos por categoria juntos na tela; a parte tocada guarda de qual dos dois é (data-t)
    case 'cx-sel': { const k = `${el.dataset.t || 'despesa'}:${v}`; S.ui.cxSel = S.ui.cxSel === k ? null : k; render(); break; }
    case 'cx-ir': S.ui.cxModo = 'lista'; S.ui.cxMes = null; S.ui.cxFiltro = v || 'tudo'; irPara('caixa'); break;
    case 'inv-modo': S.invFoco = v; if (S.ui.tab !== 'investimentos') irPara('investimentos'); else render(); break;
    case 'escolha': { const o = FOLHA && FOLHA.opcoes && FOLHA.opcoes[+v]; fecharFolha(); if (o) o.acao(); break; }
    case 'fixo': { const r = S.d.recorrencias.find(x => x.id === id); if (r) abrirLancamento(`v:${r.id}:${proximaYm(r)}`); break; }
    case 'dica-anual': abrirDicaAnual(v); break;
    case 'aporte-ajustar': { const fx = aportesFixos(); if (fx.length === 1) abrirLancamento(`v:${fx[0].id}:${proximaYm(fx[0])}`); else irPara('mais', 'fixos', 'caixa'); break; }
    case 'aporte-novo': novoAporte(); break;
    case 'dica-fora': persistir(d => { d.ajustes.dicas_fora = [...new Set([...(d.ajustes.dicas_fora || []), v])].slice(-200); }, 'Dica dispensada'); break;
    // 1.174.0: as Categorias com o seu período; o mês da dica no Outro (ou o Mês atual e o Mês passado, quando é um deles)
    case 'dica-cat': S.ui.cxModo = 'categorias'; Object.assign(S.ui, v === compHoje() ? { catPer: 'mes' } : v === addYm(compHoje(), -1) ? { catPer: 'passado' } : { catPer: 'outro', catMes: v }); salvarUI(); irPara('caixa'); break;
    case 'dicas-conferir': if (S.dicas) S.dicas.conferindo = true; render(); carregarDicas(true); break;
    case 'op-conferir': if (S.oport) S.oport.conferindo = true; render(); carregarOport(true); break;
    case 'op-todas': OP_TODAS = !OP_TODAS; render(); break;
    case 'op-grupo': { const f = new Set(store.get('op-grupos', [])); f.has(v) ? f.delete(v) : f.add(v); store.set('op-grupos', [...f]); render(); break; }
    case 'op-alvo-limpar': { const k = el.dataset.k; if (FAIXA_ALVO[k] && S.d.ajustes[k] != null) persistir(d => { d.ajustes[k] = null; }, 'Alvo tirado'); break; }
    case 'promo-conferir': if (S.promos) S.promos.conferindo = true; render(); carregarPromos(true); break;
    case 'op-testar': api.oportTestar().then(r => toast(r.passam ? 'Aviso enviado para o seu celular.' : 'Aviso enviado para o seu celular (nada no alvo agora).'), e => toast(e.message)); break;
    case 'dicas-voltar': persistir(d => { d.ajustes.dicas_fora = []; }, 'Dicas de volta'); break;
    case 'dicas-freq': persistir(d => { d.ajustes.dicas_freq = freqDicas(v); }); break;
    case 'en-cada': persistir(d => { d.ajustes.en_cada = Number(v) || 0; }); break;
    case 'ben-dias': persistir(d => { d.ajustes.ben_dias = Number(v) || 30; }, `A cada ${v} dias`); break;
    case 'aviso-pessoa': { const k = ['email_para', 'op_para', 'en_para', 'ben_para', 'hora_aviso_para'].includes(el.dataset.k) ? el.dataset.k : 'dicas_para'; persistir(d => { const p = new Set(d.ajustes[k] || []); if (p.has(v)) p.delete(v); else p.add(v); d.ajustes[k] = [...p]; }); break; }
    case 'email-abrir': abrirEmail(v); break;
    case 'email-ignorar': { const id = IAS && IAS.email; fecharFolha(); if (id) emailAcao('ignorar', id, 'Fatura ignorada'); break; }
    case 'email-ler': emailAcao('ler', v, 'Lendo com IA'); break;
    case 'email-procurar': el.disabled = true; api.emailProcurar().then(aplicarEmails, e => { el.disabled = false; toast(e.message); }); break;
    case 'email-de-add': emailDeAdicionar(); break;
    case 'email-de-rm': persistir(d => { d.ajustes.email_de = (d.ajustes.email_de || []).filter(x => x !== v); }); break;
    case 'email-remetente': abrirRemetente(v); break;
    case 'email-menu': abrirMenuEmail(v); break;
    case 'recolher': if (ABERTOS.has(v)) ABERTOS.delete(v); else ABERTOS.add(v); if (el.closest('#folhas')) pintarFolha(); else render(); break;
    case 'email-regra-rm': persistir(d => { d.ajustes.email_remetentes = (d.ajustes.email_remetentes || []).filter(r => r.de !== v); }, 'Regra tirada').then(ok => { if (ok) carregarEmails(true); }); break;
    case 'frem-de': if (FREM) { FREM.de = v; pintarFolha(); } break;
    case 'frem-acao': if (FREM) { FREM.acao = v; FREM.erro = ''; pintarFolha(); } break;
    case 'frem-salvar': if (FREM) salvarRemetente(); break;
    case 'aviso-testar': el.disabled = true; api.avisoTestar(v).then(() => toast('Aviso enviado para o seu celular.'), e => toast(e.message)).finally(() => { el.disabled = false; }); break;
    case 'da-ok': confirmarDicaAnual(); break;
    case 'categoria': abrirCategoria(id); break;
    case 'categoria-nova': abrirCategoria(null, v); break;
    case 'cat-tipo': FC.tipo = v; pintarFolha(); break;
    case 'cat-cor': FC.cor = v; pintarFolha(); break;
    case 'cat-ind': FC.indicador = v; pintarFolha(); break;  // 1.166.0: o No CorrerIA
    case 'graf-ordem': abrirOrdemGraficos(); break;  // 1.172.0: Gráficos › Ordem dos cartões
    case 'agora-ordem': abrirOrdemGraficos('agora'); break;  // 1.177.0: Agora › Ordem dos cartões
    case 'graf-mostrar': mostrarGrafico(v, el.dataset.q); break;
    case 'rel-ordem': abrirOrdemGraficos('relatorio'); break;  // 1.199.0: a da aba aberta do Relatório
    case 'graf-ordem-voltar': voltarOrdem(el.dataset.q); break;
    case 'cat-salvar': {
      const nome = FC.id === SALARIO ? 'Salário' : (FC.nome || '').trim(), outro = !FC.id && !!el.dataset.mais;
      if (!nome) { FC.erro = 'Dê um nome.'; pintarFolha(); break; }
      const c = { id: FC.id || 'c-' + uid(), nome, tipo: FC.tipo, cor: FC.cor };
      if (FC.indicador && FC.tipo === 'despesa') c.indicador = FC.indicador;  // 1.166.0
      persistir(d => { const k = d.categorias.findIndex(x => x.id === c.id); if (k >= 0) d.categorias[k] = c; else d.categorias.push(c); }, FC.id ? 'Categoria salva' : outro ? ADICIONADO : 'Categoria criada')
        .then(ok => {
          if (!ok) return;
          if (!outro) { fecharFolha(); return; }
          FC = Object.assign(categoriaNova(c.tipo), { erro: '' });  // 1.163.0: a próxima do mesmo tipo
          depoisDoOutro('#cat-nome');
        });
      break;
    }
    case 'cat-excluir': {
      const alvo = FC.id;
      if (alvo === SALARIO) break;  // 1.157.0: o Salário é fixo
      confirmar({ titulo: 'Apagar categoria?', texto: 'Os lançamentos dela ficam sem categoria.', botao: 'Apagar', perigo: true,
        acao: () => persistir(d => { d.categorias = d.categorias.filter(c => c.id !== alvo); for (const l of [...d.lancamentos, ...d.recorrencias]) if (l.categoria === alvo) l.categoria = ''; }, 'Categoria apagada', true) });
      break;
    }
    // formulário de lançamento
    case 'lf-tipo': {
      const apo = v === 'aporte', tipo = v === 'receita' ? 'receita' : 'despesa';
      LF.tipo = tipo; LF.categoria = apo ? 'c-investimentos' : ''; LF.pagoMexido = false; Object.assign(LF, ultimaConta(tipo));
      if (apo && !LF.aporte && LF.repete === 'nao') LF.repete = 'mensal';
      if (!apo && LF.aporte && LF.repete === 'mensal') LF.repete = 'nao';
      LF.aporte = apo;
      if (tipo === 'receita' || apo) { LF.cartao = false; LF.vinculo = ''; }
      pintarFolha(); break;
    }
    case 'cot-salvar': cotacoesAcao({ token: ($('#brapi-token') || {}).value || '' }, 'Chave guardada'); break;
    case 'cot-atualizar': toast('Buscando as cotações…'); cotacoesAcao({ atualizar: true }, 'Cotações atualizadas'); break;
    case 'cot-apagar': cotacoesAcao({ apagar: true }, 'Chave tirada'); break;
    case 'en-ligar': { const v = id => ($(id) || {}).value, on = !!(S.energia && S.energia.ligado);  // o que está escrito vai junto: o campo pode ainda não ter sido guardado
      energiaAcao(on ? { ligado: false } : { fixo: v('#en-fixo') || '', sensor: v('#en-sensor') || '', preco: v('#en-preco') || '', extra: v('#en-extra') || '', ligado: true }, on ? 'Desligado' : 'Ligado'); break; }
    case 'en-atualizar': toast('Lendo o medidor…'); energiaAcao({ atualizar: true }, 'Conta de luz atualizada'); break;
    case 'en-buscar': { const onde = ($('#en-onde') || {}).value || ''; if (S.energia) S.energia.onde = onde; S.enBuscando = true; render(); energiaAcao({ buscar_preco: true, onde }, 'Preço do kWh preenchido'); break; }
    case 'lf-set': LF[el.dataset.k] = v; if (el.dataset.k === 'categoria') LF.catAuto = false; if (el.dataset.k === 'cadaUn') delete LF.erros.cada; pintarFolha(); break;
    case 'lf-pago': LF.pago = !!v; LF.pagoMexido = true; if ((luzTravada(LF) || horaTravada(LF)) && 'valorOrig' in LF) LF.valor = LF.valorOrig; pintarFolha(); break;
    case 'lf-conta': LF.conta = v; if (!contaDe(v)?.cartao) LF.cartao = false; LF.pagoMexido = LF.id ? LF.pagoMexido : false; pintarFolha(); break;
    case 'lf-cartao': LF.cartao = !!v; if (!LF.id) LF.pagoMexido = false; pintarFolha(); break;
    case 'lf-obs': LF.obsAberta = !LF.obsAberta; pintarFolha(); break;
    case 'lf-desc-add': addDesconto(+v); break;
    case 'lf-desc-rm': LF.descontos.splice(+v, 1); pintarFolha(); break;
    case 'lf-desc-modo': trocarModoDesc(+el.dataset.i, v); break;
    case 'lf-ler-recibo': lerRecibo(); break;
    case 'desc-abrir': S.ui.descAberto = S.ui.descAberto === v ? null : v; render(); break;
    case 'lf-salvar': salvarLanc(v, !!el.dataset.mais); break;
    case 'lf-duplicar': LF = Object.assign({}, LF, { id: null, virtual: false, recorrencia: null, competencia: null, grupo: null, parcela: null, repete: 'nao', pagoMexido: false, duplicando: true }); pintarFolha(); break;
    case 'lf-excluir': excluirLanc(); break;
    // imagens e IA
    case 'falar': if (!vozPronta()) break; abrirIA(S.ui.tab === 'investimentos' ? 'invest' : 'caixa', 'voz'); break;
    case 'ia-falar': comecarFala(); break;
    case 'fala-mic': if (IAS && IAS.rec === 'on') terminarFala(); else comecarFala(); break;
    case 'chat': if (chatPronto()) abrirChat(); break;
    case 'ch-enviar': if (CH) enviarChat(CH.texto); break;
    case 'ch-sug': if (CH) enviarChat(v); break;
    case 'ch-rapidas': if (CH) { Object.assign(CH, { rapidas: !(CH.rapidas || CH.editando), editando: null, menu: false }); pintarFolha(1e9); } break;
    case 'ch-ed-abrir': if (CH) { Object.assign(CH, { editando: { lista: perguntasChat().slice(), rascunho: '' }, menu: false }); pintarFolha(); } break;
    case 'ch-ed-tirar': if (CH && CH.editando) { CH.editando.lista.splice(+v, 1); pintarFolha(); } break;
    case 'ch-ed-por': if (CH && CH.editando && v && !CH.editando.lista.includes(v)) { CH.editando.lista.push(v); pintarFolha(); } break;
    case 'ch-ed-add': perguntaNova(); break;
    case 'ch-ed-dobra': if (CH && CH.editando) { edDobrar(v); pintarFolha(); } break;
    case 'ch-ed-padrao': if (CH) { guardarPerguntas(null); CH.editando = { lista: perguntasPadrao().slice(), rascunho: '' }; pintarFolha(); } break;
    case 'ch-ed-pronto': if (CH && CH.editando) {
      // uma pergunta mudada vale como ficou; uma apagada até ficar vazia sai
      const ed = CH.editando, t = (ed.rascunho || '').trim(), lista = ed.lista.map(q => String(q || '').trim()).filter(Boolean).concat(t ? [t] : []);
      guardarPerguntas(lista.join('\n') === perguntasPadrao().join('\n') ? null : lista);  // as da aba: seguem a aba
      CH.editando = null; pintarFolha();
    } break;
    case 'ch-menu': if (CH) { CH.menu = !CH.menu; if (CH.menu) CH.rapidas = false; pintarFolha(1e9); } break;
    case 'ch-camera': anexoDe('camera'); break;
    case 'ch-galeria': anexoDe('galeria'); break;
    case 'ch-arquivo': anexoDe('arquivo'); break;
    case 'ch-mais': if (CH) anexoDe(CH.fonte || 'galeria'); break;
    case 'ch-anexo-rm': if (CH) { CH.anexos.splice(+v, 1); pintarFolha(); } break;
    case 'ch-mic': if (CH && CH.rec === 'on') terminarDitado(); else comecarDitado(); break;
    case 'ch-mic-cancelar': if (CH && CH.rec === 'on') { pararDitado(); Object.assign(CH, { rec: 'off', erro: '' }); pintarFolha(); } break;
    case 'ch-ok': confirmarAcaoChat(id, el.dataset.g); break;
    case 'ch-editar': editarAcaoChat(id, el.dataset.g); break;
    case 'ch-nova':
      if (CH) api.chatLimpar().then(r => { if (CH) { Object.assign(CH, { msgs: r.mensagens || [], erro: '' }); pintarFolha(); } }).catch(e => toast(naoDeu('Não consegui começar uma nova conversa.', e)));
      break;
    case 'fala-ok': terminarFala(); break;
    case 'ia': if (!iaOn()) { toast('A IA está desligada. Para usar, ligue em Mais › Configurações › Integrações.'); break; } abrirIA(v); break;
    case 'ia-saldos': if (!iaOn()) { toast('A IA está desligada. Para usar, ligue em Mais › Configurações › Integrações.'); break; } abrirIA('invest', null, { saldos: true, pessoa: v || '', sobre: !!el.dataset.sobre }); break;
    case 'ias-pessoa': IAS.pessoa = v; pintarFolha(); break;
    case 'ia-de': {
      if (!iaOn()) break;
      if (MODOS_BEN.includes(v)) { benDe(el.dataset.ini, v); break; }  // 1.142.0: o Novo benefício, as milhas e a Nova oportunidade
      const ini = el.dataset.ini, o = { soInvest: v === 'invest', sobre: true };
      if (ini === 'voz' && !vozPronta()) break;
      // a galeria abre direto, sem trocar a janela: se desistir, continua na Nova despesa
      if (ini === 'arquivo') { escolherArquivo('image/*,application/pdf').then(f => { if (!f || !FOLHA) return; abrirIA(v, 'colado', o); iaPegarArquivo(f); }); break; }
      if (ini === 'camera') { abrirCamera(fotos => { abrirIA(v, 'camera', o); iaUsarFotos(fotos); }); break; }
      abrirIA(v, ini, o); break;
    }
    case 'ia-cam': abrirCamera(iaUsarFotos); break;
    case 'cam-fechar': fecharCamera(); break;
    case 'cam-foto': camFoto(); break;
    case 'cam-pronto': camPronto(); break;
    case 'cam-luz': camLuz(); break;
    case 'cam-galeria': camGaleria(); break;
    case 'ia-arq': escolherArquivo('image/*,application/pdf').then(iaPegarArquivo); break;
    case 'ia-arq-rm': IAS.arquivo = null; IAS.pedeSenha = false; IAS.senha = ''; IAS.erro = ''; pintarFolha(); break;
    case 'ias-guardar': IAS.guardarSenha = IAS.guardarSenha === false; pintarFolha(); break;
    case 'senha-nova': abrirSenhaNova(); break;
    case 'senha-salvar': salvarSenhaNova(!!el.dataset.mais); break;
    case 'senha-apagar': api.senhaApagar(v).then(r => { S.senhas = r.senhas; render(); toast('Senha apagada'); }, e => toast(e.message)); break;
    case 'ia-ler': iaLer(); break;
    case 'extrato': abrirExtrato(!!el.dataset.sobre); break;
    case 'ext-arq': escolherArquivo('').then(extratoPegar); break;  // sem filtro: no celular, o OFX ficava apagado na lista
    case 'ia-voltar': IAS.etapa = 'entrada'; pintarFolha(); break;
    case 'ia-marca': { const it = IAS.itens[+el.dataset.i]; it.marcado = !it.marcado; pintarFolha(); break; }
    case 'ia-todos': for (const it of IAS.itens) it.marcado = v ? it.marcado || (!it.desconsiderado && !it.dup) : false; pintarFolha(); break;
    case 'ia-marca-inv': { const it = IAS.invs[+el.dataset.i]; it.marcado = !it.marcado; pintarFolha(); break; }
    case 'ia-salvar': salvarIA(); break;
    case 'ia-outro': salvarIA(true); break;
    case 'ia-fixo': abrirFixoIA(+el.dataset.i); break;
    case 'ia-fixo-usar': usarFixoIA(+el.dataset.i, v); break;
    case 'ia-estava': abrirEstava(+el.dataset.i); break;
    case 'ia-estava-usar': { const it = IAS && IAS.itens[+el.dataset.i]; if (it) it.separado = !v; fecharFolha(false, true); break; }
    case 'iac-conta': IAS.conta = v; if (!contaDe(v)?.cartao) IAS.cartao = false;
      for (const it of IAS.itens) { it.conta = v; it.noCartao = podeCartaoIA(it) && IAS.cartao && !!contaDe(v)?.cartao && it.cartao !== false; }
      pintarFolha(); break;
    case 'iac-cartao': IAS.cartao = !!v; for (const it of IAS.itens) it.noCartao = podeCartaoIA(it) && !!v && !!contaDe(it.conta)?.cartao; pintarFolha(); break;
    case 'iac-banco-novo': // compras no cartão: o banco novo já vem com cartão
      abrirBanco(null, IAS.bancoNovo || '', true);
      if (IAS.cartaoMaioria && FB) { FB.contas[0].cartao = true; FB.contas[0]._aba = 'cartoes'; pintarFolha(); } // abre nos Cartões: falta o dia que fecha e vence
      break;
    case 'iac-sit': IAS.situacao = v; pintarFolha(); break;
    case 'iac-futuras': IAS.futuras = !IAS.futuras; pintarFolha(); break;

    case 'iai-revisar': revisarItemInvest(+el.dataset.i); break;
    case 'iae-liq': IAS.edit.r.liquidez = v; pintarFolha(); break;
    case 'iae-voltar': IAS.edit = null; IAS.etapa = 'revisao'; pintarFolha(); break;
    case 'iae-ok': { const r = IAS.edit.r; if (!(r.valor > 0)) { toast('Coloque o valor.'); break; }
      r.nome = String(r.nome || '').trim() || r.banco || 'Investimento'; r.taxa = Number(String(r.taxa ?? '').replace(',', '.')) || 0;
      IAS.invs[IAS.edit.k] = Object.assign(r, { marcado: true, confianca: 'alta' }); IAS.edit = null; IAS.etapa = 'revisao'; pintarFolha(); break; }
    case 'mem-add':
    case 'mem-del':
      api.memoriaMudar(a === 'mem-add' ? { acao: 'nova', texto: ($('#mem-texto') || {}).value || '' } : { acao: 'apagar', id: el.dataset.v })
        .then(r => { S.mem = r; render(); toast(a === 'mem-add' ? 'A IA vai lembrar' : 'Apagado da memória'); }).catch(e => toast(e.message));
      break;
    case 'falta-de-novo': pedirDeNovo(v); if (FOLHA) pintarFolha(); else render(); break;
    case 'voz-verificar': S.voz = null; carregarVoz(true).then(x => toast(x.pronta ? 'Fala para texto atualizada' : (x.motivo || 'Sem fala para texto'))); render(); break;
    case 'ia-verificar': S.ia = null; carregarVoz(); carregarIA().then(st => toast(st.pronta ? 'IA pronta' : (st.motivo || 'IA não está pronta'))); render(); break;
    case 'f-foto-add':
      escolherArquivo('image/*').then(async file => {
        if (!file) return;
        try { const n = await enviarFoto(file); F.fotos = [...(F.fotos || []), n]; pintarFolha(); } catch (e) { toast(naoDeu('Não consegui enviar a imagem.', e)); }
      });
      break;
    case 'f-foto-rm': F.fotos = (F.fotos || []).filter(n => n !== v); pintarFolha(); break;
    case 'foto-ver': verFoto(v); break;
    case 'inv': abrirInvestimento(id); break;
    case 'olho': S.oculto = !S.oculto; store.set('oculto', S.oculto); render(); break;
    case 'busca-limpar': S.ui.busca = ''; render(); { const q = $('#q'); if (q) q.focus(); } break;
    case 'cx-busca-limpar': S.ui.cxBusca = ''; render(); { const q = $('#cx-q'); if (q) q.focus(); } break;
    case 'ini-busca-limpar': S.ui.agoraBusca = ''; render(); { const q = $('#ini-q'); if (q) q.focus(); } break;  // 1.177.0
    case 'busca-x': { // 1.110.0: o X limpa o campo e a lista volta inteira
      const tudo = v === 'config' && temBusca(v);
      delete BUSCA[v];
      if (tudo) render(); else { const i = $(`#app input[data-busca="${v}"]`); if (i) i.value = ''; aplicarBuscas(); }
      break;
    }
    case 'filtro': S.ui.filtro = v; S.ui.pessoa = null; salvarUI(); render(); break;
    case 'pessoa-f': S.ui.pessoa = v || null; render(); break;
    case 'banco-f': S.ui.banco = v || null; render(); break;
    case 'buscar': irBuscar(); break;
    case 'lado-banco': Object.assign(S.ui, { filtro: 'todos', pessoa: null, banco: v, busca: '' }); irPara('investimentos'); break;
    case 'pessoa': S.ui.filtro = 'terc'; S.ui.pessoa = v; S.ui.banco = null; irPara('investimentos'); break;
    case 'graf-comp': S.invFoco = 'divisao'; Object.assign(S.ui, { gAgrup: v, filtro: 'todos', pessoa: null, banco: null }); salvarUI(); irPara('investimentos'); break;
    case 'g': {
      const k = el.dataset.k;
      if (k === 'gAnos') S.ui.gAnos = +v;
      else if (k === 'gIR') S.ui.gIR = !!v;
      else if (k === 'gSemBens') S.ui.gSemBens = !!v;
      else if (k === 'gSel') S.ui.gSel = S.ui.gSel === v ? null : v;
      else { S.ui[k] = v; if (k === 'gAgrup') S.ui.gSel = null; }
      salvarUI(); render(); break;
    }
    case 'g-venc': // Vencimentos: Por ano (''), Por mês ou ‹ › (o ano), ou tocar numa coluna (sel: marca e desmarca)
      if (el.dataset.k === 'sel') S.ui.gVencSel = S.ui.gVencSel === v ? null : v;
      else { S.ui.gVenc = v; S.ui.gVencSel = null; }
      salvarUI(); render(); break;
    case 'carregar-exemplo': {
      const ex = gerarExemplo();
      persistir(d => { d.bancos = ex.bancos; d.investimentos = ex.investimentos; d.lancamentos = ex.lancamentos; d.recorrencias = ex.recorrencias; d.categorias = ex.categorias; d.exemplo = true; d._hist = ex.historico; }, 'Exemplo carregado');
      break;
    }
    case 'copiar': copiarCampo(v); break;
    case 'apagar-exemplo':
      confirmar({ titulo: 'Apagar exemplo?', texto: 'Os dados de demonstração saem.', botao: 'Apagar exemplo', perigo: true,
        acao: () => persistir(d => { d.bancos = []; d.investimentos = []; d.lancamentos = []; d.recorrencias = []; d.beneficios = []; d.categorias = clone(CATEGORIAS_PADRAO); d.exemplo = false; d._hist = []; }, 'Exemplo apagado') });
      break;
    case 'apagar-tudo':
      confirmar({ titulo: 'Apagar tudo?', texto: `${oQueSai(S.d)} Uma cópia fica em Versões anteriores.`, botao: 'Apagar tudo', perigo: true,
        acao: () => persistir(d => { d.bancos = []; d.investimentos = []; d.lancamentos = []; d.recorrencias = []; d.beneficios = []; d.metas = []; d.horas = []; d.exemplo = false; d._hist = []; d._zerar = true; }, 'Tudo apagado').then(ok => { if (ok) { S.emails = undefined; carregarEmails(); } }) });  // _zerar (1.82.1): o servidor guarda a cópia de antes na hora
      break;
    case 'tema': store.set('tema', v); aplicarTema(); render(); break;  // só neste aparelho
    // escolher uma cor desliga a Cor do dia e fica com ela
    case 'cor': Object.assign(S.d.ajustes, { cor: v, cor_dia: false }); aplicarTema(); render(); persistir(d => { Object.assign(d.ajustes, { cor: v, cor_dia: false }); }); break;
    case 'ajuste': {
      // as chaves vêm ligadas por padrão; as de DESLIGADAS_PADRAO (o aviso no celular), desligadas
      const k = el.dataset.k; const nv = DESLIGADAS_PADRAO.has(k) ? S.d.ajustes[k] !== true : S.d.ajustes[k] === false;
      persistir(d => {
        d.ajustes[k] = nv;
        // 1.150.0: ligou o salário por hora sem fixo: começa com o primeiro recebimento fixo
        if (k === 'hora_on' && nv && !d.recorrencias.some(r => r.id === d.ajustes.hora_fixo && r.tipo === 'receita')) {
          const r = d.recorrencias.find(x => x.tipo === 'receita'); if (r) d.ajustes.hora_fixo = r.id;
        }
      }).then(ok => {
        if (!ok) return;
        FALTA.clear();  // a chave muda o que a tela pede
        if (k === 'ia') { S.ia = null; S.uso = null; S.emails = undefined; carregarVoz(); render(); }
        if (k === 'dicas') carregarDicas();
        if (k === 'oportunidades') { S.oport = undefined; S.promos = undefined; render(); }
        if (k === 'email' || k === 'correria') { S.emails = undefined; carregarEmails(k === 'email'); }
        if (k === 'correria') { S.ia = null; carregarVoz(); render(); }  // 1.169.0: o Claude e o Gemini do CorrerIA vêm e vão nas caixas das IAs; 1.197.0: e no Falar
        // ligou o aviso sem ninguém escolhido: começa com quem está usando o app
        const para = { dicas_aviso: 'dicas_para', email_aviso: 'email_para', op_aviso: 'op_para', en_aviso: 'en_para', ben_auto: 'ben_para', hora_aviso: 'hora_aviso_para' }[k];
        if (para && nv && !(S.d.ajustes[para] || []).length) carregarPessoasAviso().then(r => {
          const eu = r && r.pessoas && r.pessoas.find(p => p.eu);
          if (eu && !(S.d.ajustes[para] || []).length) persistir(d => { d.ajustes[para] = [eu.id]; });
        });
        if (k === 'bens') carregarBens();
      });
      break;
    }
    case 'banco': abrirBanco(id); break;
    case 'hora-aviso-dia': {  // 1.191.0: os dias do aviso das horas; fica pelo menos um
      const i = +v, ds = new Set(S.d.ajustes.hora_aviso_dias || [1, 2, 3, 4, 5]);
      if (ds.has(i) && ds.size === 1) { toast('Escolha pelo menos um dia.'); break; }
      if (ds.has(i)) ds.delete(i); else ds.add(i);
      persistir(d => { d.ajustes.hora_aviso_dias = [...ds].sort((x, y) => x - y); }, 'Dias salvos');
      break;
    }
    case 'horas-nova': abrirHoras(null, v || null, !!(FOLHA && [montarVerHoras, montarDiasSemHoras].includes(FOLHA.montar))); break;
    case 'horas-dias': abrirFolha(montarDiasSemHoras); break;
    case 'horas-folga': naoTrabalhei(v ? [v] : diasSemHoras()); break;
    case 'horas-folga-tirar': persistir(d => tirarFolgas(d, [v]), 'Desfeito'); break;
    case 'horas-editar': abrirHoras(id, null, !!(FOLHA && FOLHA.montar === montarVerHoras)); break;
    case 'horas-ver': abrirVerHoras(); break;
    case 'horas-salvar': salvarHoras(!!el.dataset.mais); break;
    case 'horas-apagar': apagarHoras(); break;
    case 'hf-pausa': if (HF) {
      if (el.dataset.k) HF.cadaUn = v; else { HF.outro = v === 'outro'; if (!HF.outro) HF.pausa = +v; }
      HF.erroCada = false; seguirHorario(); pintarFolha();
    } break;
    case 'hv-mes': if (HV) { const n = addYm(HV.ym, +v || 0); if (n <= ymHoje()) { HV.ym = n; pintarFolha(); } } break;
    case 'bens': abrirFolha(montarBens); break;
    case 'bens-atualizar': S.bens = null; render(); if (FOLHA) pintarFolha(); carregarBens(true); break;
    case 'bens-dir': { const t = taxaBem(el.dataset.k), v = Math.abs(t) * +el.dataset.v; if (v !== t && Math.abs(t)) salvarTaxaBem(el.dataset.k, v); else if (!Math.abs(t)) { el.parentNode.querySelectorAll('button').forEach(x => { x.classList.toggle('on', x === el); x.setAttribute('aria-pressed', x === el); }); } break; }
    case 'b-sug': {  // 1.174.0: um banco comum no Novo banco
      const o = bancoBrPorNome(v);
      FB.nome = v; FB.erro = '';
      if (o) Object.assign(FB, { codigo: o.codigo, ispb: o.ispb || '' }); else { delete FB.codigo; delete FB.ispb; }
      pintarFolha(); break;
    }
    case 'indice': abrirIndice(v); break;
    case 'indices-auto': api.indices({ auto: !S.d.indices.auto }).then(d => { S.d = normalizar(d); render(); }).catch(e => toast(e.message)); break;
    case 'indices-atualizar':
      el.disabled = true; el.innerHTML = `${ic('refresh')}Buscando…`;
      api.atualizarIndices().then(d => { S.d = normalizar(d); render(); toast(S.d.indices.erro ? 'Banco Central não respondeu. Mantive os valores.' : 'Índices atualizados'); })
        .catch(e => { toast(naoDeu('Não consegui atualizar.', e)); render(); });
      break;
    case 'relatorio': irPara('mais', null, 'relatorio'); break;
    case 'graficos': irPara('mais', null, 'graficos'); break;  // 1.159.0  // 1.120.0: a tela do relatório
    case 'rel-det': REL.detalhar = !REL.detalhar; render(); break;
    case 'relgr-horas': REL_GR.horas = !REL_GR.horas; render(); break;  // 1.189.0
    case 'relob-mostrar': REL_OB.mostrar = v; render(); break;  // 1.143.0
    case 'rel-aba': S.ui.relAba = ['ob', 'graficos'].includes(v) ? v : 'patrimonio'; salvarUI(); render(); break;  // 1.145.0; 1.166.0: Gráficos
    case 'rel-pdf': baixarPdfRelatorio(ev, el); break;
    case 'demo-arq': toast('Na prévia os arquivos não são baixados.'); break;
    case 'backup': api.backup().then(r => { toast(`Backup salvo em ${r.pasta}/${r.arquivo}`); S.backups = null; render(); }).catch(e => toast(naoDeu('Não consegui criar o backup.', e))); break;
    case 'importar': $('#arquivo').click(); break;
    case 'versoes': abrirVersoes(); break;
    case 'dados-entendi': api.dadosEntendi().then(() => { S.d.dados = {}; render(); }).catch(e => toast(e.message)); break;
    case 'rel-de-novo': relDeNovo(); break;
    case 'ver-backups': abrirBackups(); break;
    case 'restaurar':
      confirmar({ titulo: 'Restaurar esta versão?', texto: 'Os dados de agora são trocados por essa versão. Uma cópia de hoje fica guardada.', botao: 'Restaurar',
        acao: () => api.restaurar(v).then(d => { S.d = normalizar(d); render(); toast('Versão restaurada'); }).catch(e => toast(e.message)) });
      break;
    case 'fechar': if (!guardaFolha()) fecharFolha(false, true); break;  // 1.110.0: com mudança, pergunta antes
    case 'folha-voltar': if (!guardaFolha()) fecharFolha(false, true); break;  // 1.182.0: o ‹ da janela do CorrerIA, como o X
    case 'sair-ficar': sairDaPergunta(); break;
    case 'sair-nada': break;
    case 'sair-descartar': sairDaPergunta('descartar'); break;
    case 'sair-salvar': sairDaPergunta('salvar'); break;
    case 'confirmar': { const fn = FOLHA && FOLHA.confirmar; fecharFolha(); if (fn) fn(); break; }

    // formulário de investimento
    case 'f-banco': F.banco = v; F.conta = el.dataset.conta || ''; pintarFolha(); break;
    case 'f-set':
      F[el.dataset.k] = v;
      if (el.dataset.k === 'titular' && v === 'terceiros') setTimeout(() => { const i = $('[data-f="terceiro"]'); if (i && !i.value) i.focus(); }, 30);
      pintarFolha(); break;
    case 'f-dividir': F.dividir = !!v; if (v && !F.partes) F.partes = F.valor ? { [F.categoria_bem || 'outros']: F.valor } : {}; pintarFolha(); break;
    case 'f-tipo': {
      F.tipo = v;
      const p = tipoDe(v).p;
      if (!F.id) { F.liquidez = p.liquidez; if (!F.idxEditado) { F.indexador = p.indexador; F.taxa = p.taxa; } }
      // dinheiro e bens têm rendimento próprio; saindo deles, volta o de costume do tipo
      if (v === 'bens' || v === 'dinheiro' || ['deprecia', 'parado'].includes(F.indexador)) Object.assign(F, { indexador: p.indexador, taxa: p.taxa, liquidez: p.liquidez });
      pintarFolha(); break;
    }
    case 'f-idx': {
      if (F.indexador !== v) {
        F.indexador = v; F.idxEditado = true;
        const ix = idxDe(v);
        F.taxa = ix.taxa ? (v === 'cdi_pct' ? 100 : v === 'selic_mais' ? 0 : '') : 0;
        delete F.erros.taxa;
      }
      pintarFolha();
      const t = $('[data-f="taxa"]'); if (t && t.value === '') t.focus();
      break;
    }
    case 'f-obs': F.obsAberta = !F.obsAberta; pintarFolha(); break;
    case 'f-nb': F.novoBanco = F.novoBanco ? null : { nome: '', cor: CORES_BANCO.find(c => ![...S.d.bancos, ...F.bancosNovos].some(b => b.cor === c)) || CORES_BANCO[0] }; pintarFolha(); if (F.novoBanco) $('[data-f="nb-nome"]').focus(); break;
    case 'f-nbcor': F.novoBanco.cor = v; pintarFolha(); break;
    case 'f-nbok': {
      const nome = (F.novoBanco.nome || '').trim();
      if (!nome) { F.erros.nb = 'Dê um nome.'; pintarFolha(); break; }
      const existe = S.d.bancos.find(b => b.nome.toLowerCase() === nome.toLowerCase());
      if (existe) F.banco = existe.id;
      else { const nb = { id: 'b-' + uid(), nome, cor: F.novoBanco.cor }; F.bancosNovos.push(nb); F.banco = nb.id; }
      F.novoBanco = null; delete F.erros.nb; pintarFolha(); break;
    }
    case 'f-usar-est': {
      F.valor = Math.round(valorHoje({ valor: F.valor, data_valor: F.data_valor, indexador: F.indexador, taxa: F.taxa }) * 100) / 100;
      F.data_valor = iso(hoje()); pintarFolha(); break;
    }
    case 'f-salvar': salvarInvestimento(!!el.dataset.mais); break;
    case 'f-duplicar':
      F = Object.assign(F, { id: null, original: null, duplicando: true, nome: F.nome ? F.nome + ' (cópia)' : '' });
      pintarFolha(); break;
    case 'f-excluir': {
      const alvo = F.id, nome = F.nome;
      confirmar({ titulo: 'Apagar investimento?', texto: `<b>${esc(nome)}</b> sai da lista e dos gráficos. Uma cópia fica em Versões anteriores.`, botao: 'Apagar', perigo: true,
        acao: () => persistir(d => { d.investimentos = d.investimentos.filter(i => i.id !== alvo); }, 'Investimento apagado', true) });
      break;
    }

    // banco
    case 'b-cor': FB.cor = v; pintarFolha(); break;
    case 'b-salvar': salvarBanco(!!el.dataset.mais); break;
    case 'bc-aba': if (FB && FB.contas[+el.dataset.i]) { FB.contas[+el.dataset.i]._aba = v; pintarFolha(); } break;
    case 'ben-novo': abrirBeneficio(null); break;
    case 'lote-faltam': loteComecar({ grupo: v }); break;
    case 'lote-todos': loteComecar({ grupo: v, origens: origensLote(v).map(([o]) => o) }); break;  // 1.174.0
    case 'lote-parar': api.beneficiosLoteParar().then(loteChegou).catch(e => toast(e.message)); break;
    case 'achado-ver': conferirAchado(v); break;
    case 'achado-tirar': tirarAchado(v); break;
    case 'ben-editar': abrirBeneficio(id, !!el.closest('#folhas')); break;
    case 'ben-usar': usarBeneficio(id); break;
    case 'ben-identificar': abrirLerBeneficios(v, true, '', true); break;
    case 'ben-ver': abrirVerBeneficios(v); break;
    case 'meta-nova': abrirMeta(null); break;
    case 'meta-editar': abrirMeta(id); break;
    case 'fmeta-seg': if (FMETA) {
      FMETA[el.dataset.k] = v; FMETA.erro = '';
      // Investindo e Gastando são da conta: a conta fica; o Outro plano é de um fixo
      if (el.dataset.k === 'tipo' && !FMETA.origem.startsWith(v === 'plano' ? 'fixo:' : 'conta:')) FMETA.origem = '';
      origemMeta(FMETA.origem); pintarFolha();
    } break;
    case 'fmeta-origem': if (FMETA) { origemMeta(v); pintarFolha(); } break;
    case 'fmeta-cartao': if (FMETA) {
      const c = contaDe(FMETA.origem.slice(6)), q = cartoesMeta(FMETA, c), n = v === 'nenhum' ? [] : q.includes(v) ? q.filter(x => x !== v) : q.concat(v);
      FMETA.cartoes = CARTOES_META.filter(x => n.includes(x)); pintarFolha();
    } break;
    case 'origem-modo': { const f = formOrigem(el.dataset.f); if (f) { f.origemModo = v; if (!v || !String(f.origem || '').startsWith(v + ':')) f.origem = ''; pintarFolha(); } break; }
    case 'fmeta-salvar': salvarMeta(!!el.dataset.mais); break;
    case 'fmeta-excluir': { const f = FMETA; confirmar({ titulo: 'Apagar oportunidade?', texto: `${esc(f.ganha)} sai da lista.`, botao: 'Apagar', perigo: true,
      acao: () => persistir(d => { d.metas = d.metas.filter(x => x.id !== f.id); }, 'Oportunidade apagada', true) }); break; }
    case 'bler-meta': if (BLER && BLER.metas[+v]) { BLER.metas[+v].on = !BLER.metas[+v].on; pintarFolha(); } break;
    case 'bler-prox': if (BLER && BLER.proximo) { BLER.proximo.on = !BLER.proximo.on; pintarFolha(); } break;
    case 'bler-arq': escolherArquivo('image/*,application/pdf').then(blerPegarArquivo); break;
    case 'bler-cam': abrirCamera(blerFotos); break;
    case 'bler-arq-rm': if (BLER) { BLER.arquivo = null; BLER.erro = ''; pintarFolha(); } break;
    case 'bler-ler': blerLer(); break;
    case 'bler-marca': if (BLER && BLER.itens[+v]) { BLER.itens[+v].on = !BLER.itens[+v].on; pintarFolha(); } break;
    case 'bler-voltar': if (BLER) { BLER.etapa = 'entrada'; BLER.erro = ''; pintarFolha(); } break;
    case 'bler-salvar': salvarLerBeneficios(); break;
    case 'bler-outro': salvarLerBeneficios(true); break;
    case 'fben-origem': if (FBEN) { FBEN.origem = v; FBEN.origemModo = null; pintarFolha(); } break;
    case 'fben-cartao': if (FBEN) {
      const c = contaBen(FBEN), q = cartoesMeta(FBEN, c), n = v === 'nenhum' ? [] : q.includes(v) ? q.filter(x => x !== v) : q.concat(v);
      FBEN.cartoes = CARTOES_META.filter(x => n.includes(x)); pintarFolha();
    } break;
    case 'bler-origem': if (BLER) { BLER.origem = v; BLER.origemModo = null; pintarFolha(); } break;
    case 'fben-seg': if (FBEN) { FBEN[el.dataset.k] = v; FBEN.erro = ''; if (el.dataset.k === 'tipo' && v === 'milhas' && FBEN.prox_unidade == null) soltarMilhas(FBEN); pintarFolha(); } break;
    case 'fmil-lote-rm': if (FBEN) { FBEN.vencem_mais = (FBEN.vencem_mais || []).filter((_, k) => k !== +v); pintarFolha(); } break;
    case 'fben-salvar': salvarBeneficio(!!el.dataset.mais); break;
    case 'fben-explicar': explicarBeneficio(); break;
    case 'fben-uso-rm': if (FBEN) { FBEN.usos = (FBEN.usos || []).filter(u => u.id !== v); pintarFolha(); } break;
    case 'fben-usou': if (FBEN && FBEN.lancar) { const q = Math.round((numDinheiro(FBEN.valor) || 0) * 100) / 100; if (!(q > 0)) { toast('Diga quanto usou.'); break; } const f = FBEN.lancar; fecharFolha(false, true); f(q); } break;
    case 'fben-excluir': { const f = FBEN, mil = ehMilhas(f); confirmar({ titulo: mil ? 'Apagar milhas?' : 'Apagar benefício?', texto: `${esc(mil ? nomeMilhas(f) : f.nome)} sai da lista, com os ${mil ? 'resgates' : 'usos'}.`, botao: 'Apagar', perigo: true,
      acao: () => persistir(d => { d.beneficios = d.beneficios.filter(x => x.id !== f.id); }, mil ? 'Milhas apagadas' : 'Benefício apagado', true) }); break; }
    case 'bc-add': FB.contas.push({ id: 'k-' + uid(), pessoa: '', cartao: false, fechamento: '', vencimento: '' }); pintarFolha(); break;
    case 'bc-rm': FB.contas.splice(+el.dataset.i, 1); pintarFolha(); break;
    case 'bc-cartao': { const c = FB.contas[+el.dataset.i]; c.cartao = !c.cartao; pintarFolha(); break; }
    case 'bc-global': { const c = FB.contas[+el.dataset.i], k = el.dataset.k; if (c[k]) delete c[k]; else c[k] = 'USD'; pintarFolha(); break; }
    case 'bc-moeda': { FB.contas[+el.dataset.i][el.dataset.k] = v; pintarFolha(); break; }
    case 'bc-global-adic': { const c = FB.contas[+el.dataset.i], k = el.dataset.k || 'credito_global_adicional'; c[k] = !c[k]; pintarFolha(); break; }
    case 'bc-debito': { const c = FB.contas[+el.dataset.i]; if (c.debito === false) delete c.debito; else c.debito = false; pintarFolha(); break; }
    case 'bc-adic': { const c = FB.contas[+el.dataset.i]; c.adicionais = (c.adicionais || []).length ? [] : [{ id: 'a-' + uid(), pessoa: '', limite: '' }]; pintarFolha(); break; }
    case 'bc-nivel': {
      const k = el.dataset.k, i = el.dataset.i, c = FB && FB.contas[+i];
      if (!c) break;
      if (el.dataset.v === '__outro') {
        // Outro: o campo vira texto, para escrever o nível
        c._outro = Object.assign({}, c._outro, { [k]: true });
        c[k] = '';
        pintarFolha();
        setTimeout(() => { const t = $(`[data-fbc="${k}"][data-i="${i}"]`); if (t) t.focus(); }, 60);
        break;
      }
      c[k] = el.dataset.v;
      pintarFolha();
      break;
    }
    case 'bc-adic-add': { const c = FB.contas[+el.dataset.i]; (c.adicionais = c.adicionais || []).push({ id: 'a-' + uid(), pessoa: '', limite: '' }); pintarFolha(); break; }
    case 'bc-adic-rm': { const c = FB.contas[+el.dataset.i]; c.adicionais.splice(+el.dataset.j, 1); pintarFolha(); break; }
    case 'bc-adic-mesmo': { const a = FB.contas[+el.dataset.i].adicionais[+el.dataset.j]; a.mesmo_limite = !a.mesmo_limite; pintarFolha(); break; }
    case 'b-excluir': {
      // 1.192.0: a janela conta tudo o que fica sem banco, e a compra do cartão fica no vencimento da fatura dela (sem o cartão,
      // valeria o dia da compra: a fatura aberta virava contas atrasadas e a paga mudava de mês no Caixa)
      const alvo = FB.id, ks = new Set((S.d.bancos.find(b => b.id === alvo)?.contas || []).map(c => c.id)), doBanco = l => !l.pulado && ks.has(l.conta);
      const ls = S.d.lancamentos.filter(doBanco), compras = new Map(ls.filter(l => l.cartao).map(l => [l.id, dataCaixa(l)]));
      // e o fixo que já caiu numa fatura (a compra dele não está lançada) vira a conta do vencimento dela
      const doFixo = lancamentosEntre(addYm(compHoje(), -2), addYm(compHoje(), 3)).filter(l => l.virtual && l.cartao && ks.has(l.conta) && l.data <= iso(hoje()) && l.dc !== l.data);
      const ns = [S.d.investimentos.filter(i => i.banco === alvo).length, ls.length, S.d.recorrencias.filter(doBanco).length];
      const o = [['investimento', 'investimentos'], ['lançamento', 'lançamentos'], ['fixo', 'fixos']].map((x, k) => ns[k] && plural(ns[k], ...x)).filter(Boolean);
      confirmar({ titulo: 'Apagar banco?', texto: o.length ? `${juntarE(o)} ${ns.reduce((a, b) => a + b, 0) === 1 ? 'fica' : 'ficam'} sem banco. Dá para escolher outro depois.${doFixo.length || ls.some(l => l.cartao && !l.pago) ? ' As compras da fatura aberta viram contas a pagar no vencimento dela.' : ''}` : 'O banco sai da lista.', botao: 'Apagar', perigo: true,
        acao: () => persistir(d => {
          d.bancos = d.bancos.filter(b => b.id !== alvo);
          d.investimentos.forEach(i => { if (i.banco === alvo) i.banco = ''; });
          for (const l of doFixo) {
            if (d.lancamentos.some(x => x.recorrencia === l.recorrencia && x.competencia === l.competencia)) continue;
            const x = materializar(l);
            compras.set(x.id, l.dc);
            d.lancamentos.push(x);
          }
          for (const l of d.lancamentos) {
            const v = ks.has(l.conta) && compras.get(l.id);
            if (v && v !== l.data) { l.obs = [l.obs, `Compra de ${fData(pData(l.data))}`].filter(Boolean).join(' · '); l.data = v; }
          }
          for (const l of [...d.lancamentos, ...d.recorrencias]) if (ks.has(l.conta)) { l.conta = ''; l.cartao = false; }
        }, 'Banco apagado', true) });
      break;
    }

    // índice
    case 'i-salvar': {
      const val = parseNum($('#i-v').value);
      if (isNaN(val)) { toast('Valor inválido'); break; }
      api.indices({ [v]: val }).then(d => { S.d = normalizar(d); fecharFolha(); render(); toast('Índice atualizado'); }).catch(e => toast(e.message));
      break;
    }
    default: break;
  }
});

document.addEventListener('input', ev => {
  const el = ev.target;
  // 1.192.0: um número inteiro grande (as milhas) com o ponto de milhar enquanto digita, como o dinheiro
  if (el.dataset.milhar != null) { const dig = el.value.replace(/\D/g, '').slice(0, 10); el.value = dig ? NF0.format(+dig) : ''; }
  if (el.id === 'en-preco' || el.id === 'en-extra' || el.id === 'en-onde') { (S.enRasc = S.enRasc || {})[el.id.slice(3)] = el.value; return; }
  if (el.id === 'brapi-token') { S.cotRasc = el.value; return; }  // 1.133.1: a chave meio colada não some quando outro cartão termina de carregar
  if (el.dataset.ch === 'texto' && CH) {
    CH.texto = el.value;
    ajustarAlturaChat(el);
    // o microfone vira Enviar ao escrever (e volta com a caixa vazia), sem redesenhar a janela
    const b = $('.ch-pri'), novo = botaoChat1();
    if (b && !novo.includes(`data-a="${b.dataset.a}"`)) b.outerHTML = novo;
    else if (b && b.dataset.a === 'ch-enviar') b.disabled = CH.enviando || !(CH.texto.trim() || CH.anexos.length);
    const f2 = $('.ch-falar2'), quer2 = botaoFalar2();
    if (f2 && !quer2) f2.remove();
    else if (!f2 && quer2 && $('.ch-pri')) $('.ch-pri').insertAdjacentHTML('beforebegin', quer2);
    return;
  }
  if (el.dataset.ch === 'rascunho' && CH && CH.editando) { CH.editando.rascunho = el.value; return; }
  if (el.dataset.chEd != null && CH && CH.editando) { CH.editando.lista[+el.dataset.chEd] = el.value; return; }
  if (el.dataset.fparte && F) {
    const dig = el.value.replace(/\D/g, '').slice(0, 13), v = dig ? parseInt(dig, 10) / 100 : 0;
    F.partes = Object.assign({}, F.partes, { [el.dataset.fparte]: v });
    el.value = dig ? NF2.format(v) : '';
    F.valor = round2(Object.values(F.partes).reduce((a, x) => a + (+x || 0), 0)); delete F.erros.valor;
    const vi = $('[data-f="valor"]'); if (vi) vi.value = F.valor ? NF2.format(F.valor) : '';
    const ps = $('#partes-soma'); if (ps) ps.innerHTML = `Total: <b>${brl(F.valor)}</b>. As taxas ficam em Configurações › Opções.`;
    return;
  }
  if (el.dataset.f && F) {
    const k = el.dataset.f;
    if (k === 'valor') {
      const dig = el.value.replace(/\D/g, '').slice(0, 13);
      F.valor = dig ? parseInt(dig, 10) / 100 : 0;
      el.value = dig ? NF2.format(F.valor) : '';
      if (F.original && !F.dataEditadaAgora && F.data_valor !== iso(hoje())) { F.data_valor = iso(hoje()); const dv = $('#f-data'); if (dv) { dv.value = F.data_valor; dcPintar('f-data'); } }
      delete F.erros.valor;
    } else if (k === 'taxa') { const n = parseNum(el.value); F.taxa = isNaN(n) ? '' : n; }
    else if (k === 'nb-nome') F.novoBanco.nome = el.value;
    else if (k === 'data_valor') { F.data_valor = el.value; F.dataEditadaAgora = true; }
    else F[k] = el.value;
    ajudasForm();
    return;
  }
  if (el.dataset.fb === 'nome' && FB) { bancoNomeDigitado(el); return; }
  if (el.dataset.fb && FB) { FB[el.dataset.fb] = el.value; return; }
  if (el.dataset.frem && FREM) {
    FREM[el.dataset.frem] = el.value; FREM.erro = '';
    if (el.dataset.frem === 'fixo') pintarFolha();
    return;
  }
  if (el.dataset.bler && BLER) {
    BLER[el.dataset.bler] = el.value;
    const b = $('[data-a="bler-ler"]'); if (b) b.disabled = !BLER.arquivo && !BLER.texto.trim();
    if (BLER.erro) { BLER.erro = ''; $('.folha .msg-erro')?.remove(); }
    return;
  }
  if (el.dataset.fmeta === 'cada' && FMETA) { digitarCada(FMETA, el); FMETA.erro = ''; return; }
  if (el.dataset.fmeta && FMETA) {
    FMETA[el.dataset.fmeta] = el.value;
    if (FMETA.erro && el.dataset.fmeta === FMETA.erro) { FMETA.erro = ''; el.classList.remove('erro'); el.parentElement.classList.remove('erro'); }
    const st = $('#fmeta-st'); if (st && el.dataset.fmeta === 'valor') st.textContent = textoProgMeta(FMETA);
    return;
  }
  if (el.dataset.fben === 'cada' && FBEN) { digitarCada(FBEN, el); FBEN.erro = ''; return; }
  if (el.dataset.fben && FBEN) { FBEN[el.dataset.fben] = el.value; if (FBEN.erro && el.dataset.fben === FBEN.erro) { FBEN.erro = ''; el.classList.remove('erro'); el.parentElement.classList.remove('erro'); } return; }
  if (el.dataset.fbcs && FB) {
    const k = el.dataset.fbcs, i = el.dataset.i, c = FB.contas[+i];
    if (!c) return;
    if (el.value === '__outro') {
      // Outro…: o campo vira texto, para escrever o nível
      c._outro = Object.assign({}, c._outro, { [k]: true });
      c[k] = '';
      pintarFolha();
      setTimeout(() => { const t = $(`[data-fbc="${k}"][data-i="${i}"]`); if (t) t.focus(); }, 60);
      return;
    }
    c[k] = el.value;
    const m = document.querySelector(`.nivel-meta[data-meta="${i}"]`);
    if (m && k === 'meta_nivel') m.innerHTML = textoMeta(c, FB.id);
    return;
  }
  if (el.dataset.fbc && FB) {
    const k = el.dataset.fbc, c = FB.contas[+el.dataset.i];
    if (['pessoa', 'nivel', 'cartao_nivel', 'meta_nivel', 'meta_valor', 'limite', 'credito_global_para', 'debito_global_para'].includes(k)) c[k] = el.value;
    else { c[k] = el.value.replace(/\D/g, '').slice(0, 2); el.value = c[k]; }
    // a meta do nível muda enquanto digita (sem redesenhar a janela, para não perder o teclado)
    const m = document.querySelector(`.nivel-meta[data-meta="${el.dataset.i}"]`);
    if (m && ['pessoa', 'meta_nivel', 'meta_valor'].includes(k)) m.innerHTML = textoMeta(c, FB.id);
    const lm = document.querySelector(`.limite-disp[data-lim="${el.dataset.i}"]`);
    if (lm && k === 'limite') lm.innerHTML = textoLimite(c);
    return;
  }
  if (el.dataset.fba && FB) { const a = FB.contas[+el.dataset.i].adicionais[+el.dataset.j]; if (!(el.dataset.fba === 'limite' && a.mesmo_limite)) a[el.dataset.fba] = el.value; return; }
  if (el.dataset.fc && FC) { FC[el.dataset.fc] = el.value; return; }
  if (el.dataset.fs && FS) {
    FS[el.dataset.fs] = el.value;
    // ao digitar, o aviso de antes sai (sem repintar, para não perder o cursor)
    if (FS.erro) { FS.erro = ''; $('.folha .msg-erro')?.remove(); $('#sn-senha')?.classList.remove('erro'); }
    return;
  }
  if (el.dataset.ias === 'senha' && IAS && IAS.erro) { IAS.erro = ''; $('.folha .msg-erro')?.remove(); }  // digitando a senha, o aviso de antes sai
  if (el.dataset.ias && IAS) { IAS[el.dataset.ias] = el.value; const b = $('[data-a="ia-ler"]'); if (b) b.disabled = !IAS.arquivo && !IAS.texto.trim(); return; }
  if (el.dataset.iai === 'contasel' && IAS) { const it = IAS.itens[+el.dataset.i], [c, cart] = el.value.split('|'); it.conta = c; it.noCartao = cart === 'c'; pintarFolha(); return; }
  if (el.dataset.iai && IAS) { IAS.itens[+el.dataset.i][el.dataset.iai] = el.value; return; }
  if (el.dataset.iav && IAS) { IAS.invs[+el.dataset.i][el.dataset.iav] = el.value; pintarFolha(); return; }
  if (el.dataset.iae && IAS && IAS.edit) {
    const r = IAS.edit.r, k = el.dataset.iae;
    if (k === 'valor') { const dig = el.value.replace(/\D/g, '').slice(0, 13); r.valor = dig ? parseInt(dig, 10) / 100 : 0; el.value = dig ? NF2.format(r.valor) : ''; return; }
    r[k] = el.value;
    // trocar o tipo traz o rendimento e a liquidez de costume; trocar o rendimento mostra ou esconde a taxa
    if (k === 'tipo') Object.assign(r, tipoDe(el.value).p);
    if (k === 'tipo' || k === 'indexador') pintarFolha();
    return;
  }
  if (el.dataset.tr && TR) {
    const dig = el.value.replace(/\D/g, '').slice(0, 13);
    const antes = TR.valor;
    TR.valor = dig ? parseInt(dig, 10) / 100 : 0; if (TR.erro === 'valor') TR.erro = '';
    el.value = dig ? NF2.format(TR.valor) : '';
    const de = S.d.investimentos.find(i => i.id === TR.de), aj = $('#tr-ajuda'), b = $('[data-a="tr-ok"]');
    const atual = de ? round2(valorHoje(de)) : 0, era = Math.abs(antes - atual) < 0.005, e = Math.abs(TR.valor - atual) < 0.005;
    if (era !== e) { pintarFolha(); const v = $('#tr-v'); if (v) { v.focus(); v.setSelectionRange(v.value.length, v.value.length); } return; }
    if (aj) aj.innerHTML = transferirAjuda();
    if (b) b.textContent = 'Transferir' + (TR.valor ? ' ' + brl(TR.valor, 0) : '');
    return;
  }
  if (el.dataset.hf === 'cada' && HF) { digitarCada(HF, el); HF.erroCada = false; seguirHorario(); return; }
  if (el.dataset.hf && HF) {
    HF[el.dataset.hf] = el.value;
    if (el.dataset.hf === 'ini' || el.dataset.hf === 'fim') seguirHorario();
    if (HF.erro) { HF.erro = ''; const m = $('#folhas .msg-erro'); if (m) m.outerHTML = '<div class="ajuda">Como 8, 7,5 ou 7:30.</div>'; }
    const pv = $('#hf-prev'), t = previaHoras();
    if (pv) { pv.hidden = !t; pv.querySelector('span').innerHTML = t; }
    return;
  }
  if (el.dataset.ap && AP) {
    if (el.dataset.ap === 'valor' || el.dataset.ap === 'total') {
      const dig = el.value.replace(/\D/g, '').slice(0, 13), n = dig ? parseInt(dig, 10) / 100 : 0;
      const inv = S.d.investimentos.find(i => i.id === AP.inv), aj = $('#ap-ajuda'), b = $('[data-a="ap-ok"]');
      if (el.dataset.ap === 'total') { AP.total = n; AP.valor = inv ? Math.max(0, round2(n - valorHoje(inv))) : 0; } else AP.valor = n;
      AP.erro = '';
      el.value = dig ? NF2.format(n) : '';
      if (inv && aj) aj.innerHTML = aplicarAjuda(valorHoje(inv));
      if (b) b.textContent = 'Aplicar' + (AP.valor ? ' ' + brl(AP.valor, 0) : '');
    } else AP.data = el.value;
    return;
  }
  if (el.dataset.aj && AJ) {
    // um "-" digitado deixa negativo; apagar o "-" (com números no campo) deixa positivo; campo vazio mantém o sinal
    const dig = el.value.replace(/\D/g, '').slice(0, 13);
    if (/[-−]/.test(el.value)) AJ.neg = true; else if (dig && AJ.neg && !el.value.startsWith('-')) AJ.neg = false;
    AJ.abs = dig ? parseInt(dig, 10) / 100 : 0;
    el.value = dig ? ajTexto() : (AJ.neg ? '-' : '');
    document.querySelectorAll('[data-a="aj-sinal"]').forEach(b => b.classList.toggle('on', (b.dataset.v === '-') === AJ.neg));
    return;
  }
  if (el.dataset.pf && PF) {  // o total do banco: o que falta ou sobra muda embaixo, sem sair do campo
    const dig = el.value.replace(/\D/g, '').slice(0, 13), f = faturaPorChave(PF.k);
    PF.valor = dig ? parseInt(dig, 10) / 100 : 0;
    el.value = dig ? NF2.format(PF.valor) : '';
    if (f) $('#pf-dif').innerHTML = difFaturaHTML(f);
    return;
  }
  if (el.dataset.pg && PG) {
    const alvo = PG;
    const dig = el.value.replace(/\D/g, '').slice(0, 13);
    alvo.valor = dig ? parseInt(dig, 10) / 100 : 0;
    el.value = dig ? NF2.format(alvo.valor) : '';
    return;
  }
  if (el.dataset.da && DA) {
    if (el.dataset.da === 'valor') {
      const dig = el.value.replace(/\D/g, '').slice(0, 11);
      DA.valor = dig ? parseInt(dig, 10) / 100 : 0;
      el.value = dig ? NF2.format(DA.valor) : '';
    } else DA.data = el.value;
    DA.erro = '';
    const e = $('#da-eco'); if (e) e.innerHTML = ecoDA();
    return;
  }
  if (el.dataset.lfp && LF) {
    const p = LF.partes[+el.dataset.i]; if (!p) return;
    if (el.dataset.lfp === 'valor') { const dig = el.value.replace(/\D/g, '').slice(0, 13); p.valor = dig ? parseInt(dig, 10) / 100 : 0; el.value = dig ? NF2.format(p.valor) : ''; }
    else p.descricao = el.value;
    atualizarDescontosVivo(); return;
  }
  if (el.dataset.lfd && LF) {
    const x = LF.descontos[+el.dataset.i]; if (!x) return;
    if (el.dataset.lfd === 'valor') {
      if (x.modo === 'pct') { const n = parseNum(el.value); x.valor = isNaN(n) ? 0 : Math.min(100, Math.max(0, n)); }
      else { const dig = el.value.replace(/\D/g, '').slice(0, 11); x.valor = dig ? parseInt(dig, 10) / 100 : 0; el.value = dig ? NF2.format(x.valor) : ''; }
    } else x.descricao = el.value;
    atualizarDescontosVivo(); return;
  }
  if (el.dataset.lfv && LF) { LF.vinculo = el.value; pintarFolha(); return; }
  if (el.dataset.lfn != null && LF && el.type === 'checkbox') { const n = (LF.ligadosNovos || [])[+el.dataset.lfn]; if (n) n.sel = el.checked; atualizarDescontosVivo(); return; }
  if (el.dataset.lfds && LF) {
    const x = LF.descontos[+el.dataset.i]; if (!x) return;
    x[el.dataset.lfds] = el.value;
    atualizarDescontosVivo(); return;
  }
  if (el.dataset.lf && LF) {
    const k = el.dataset.lf;
    if (k === 'valor') {
      const dig = el.value.replace(/\D/g, '').slice(0, 13);
      LF.valor = dig ? parseInt(dig, 10) / 100 : 0;
      el.value = dig ? NF2.format(LF.valor) : '';
      delete LF.erros.valor;
      if (LF.descontos.length) atualizarDescontosVivo();
      if (LF.repete === 'parcelado') pintarFolhaDepois();
    } else if (k === 'vezes') { LF.vezes = el.value.replace(/\D/g, '').slice(0, 3); el.value = LF.vezes; delete LF.erros.vezes; pintarFolhaDepois(); }
    else if (k === 'cada') { digitarCada(LF, el); delete LF.erros.cada; }
    else if (k === 'descricao') {
      LF.descricao = el.value;
      // 1.98.0: enquanto a pessoa não escolhe, a categoria segue o que a casa costuma dar a essa descrição (catAuto); a conta, a do igual
      if (!LF.id && !LF.aporte && (!LF.categoria || LF.catAuto)) {
        const igual = S.d.lancamentos.filter(l => l.tipo === LF.tipo && semAcento(l.descricao) === semAcento(el.value)).pop();
        const cat = categoriaAprendida(LF.tipo, el.value) || (igual ? igual.categoria : '');
        const mudou = cat !== (LF.categoria || '') || (igual && !LF.contaAuto);
        if (cat || LF.catAuto) { LF.categoria = cat; LF.catAuto = !!cat; }
        if (igual && !LF.contaAuto) { LF.conta = igual.conta; LF.cartao = !!igual.cartao; LF.contaAuto = true; }
        if (mudou) pintarFolhaDepois();
      }
    } else if (k === 'data') { LF.data = el.value; if (!LF.id || !LF.pagoMexido) LF.pagoMexido = false; pintarFolhaDepois(); }
    else LF[k] = el.value;
    return;
  }
  if (el.dataset.ui === 'busca') { S.ui.busca = el.value; render(); return; }
  if (el.dataset.ui === 'cx-busca') { S.ui.cxBusca = el.value; render(); return; }
  if (el.dataset.ui === 'ini-busca') { S.ui.agoraBusca = el.value; render(); return; }  // 1.177.0: o Procurar do Agora
});

// Arrastar para o lado troca de aba no celular, como no ResolvIA, no CronologIA e no InventarIA: Início ⇄ Caixa ⇄ Invest ⇄ Mais
// (numa tela de Mais, para a direita volta ao menu).
// Não vale começando na borda da tela (é o Voltar do celular), num campo, num gráfico (lá o dedo mostra os valores),
// numa fileira que rola para o lado, com uma janela aberta ou no computador (lá há a barra lateral).
const ABAS_ARRASTE = ['inicio', 'caixa', 'investimentos', 'mais'];
let arraste = null, entraDe = 0;
document.addEventListener('touchstart', ev => {
  arraste = null;
  if (!S.d || FOLHA || !ev.touches || ev.touches.length !== 1 || matchMedia('(min-width: 1000px)').matches) return;
  const t = ev.touches[0];
  if (t.clientX < 24 || t.clientX > window.innerWidth - 24) return;
  for (let el = ev.target instanceof Element ? ev.target : ev.target.parentElement; el && el !== document.body; el = el.parentElement) {
    if (el.matches('input, textarea, select, [contenteditable], [data-noswipe], .chart, #nav')) return;
    const st = getComputedStyle(el);
    if ((st.overflowX === 'auto' || st.overflowX === 'scroll') && el.scrollWidth > el.clientWidth + 2) return;
  }
  arraste = { x: t.clientX, y: t.clientY, at: Date.now() };
}, { passive: true });
document.addEventListener('touchend', ev => {
  const s = arraste;
  arraste = null;
  if (!s || FOLHA || !ev.changedTouches || !ev.changedTouches.length) return;
  const t = ev.changedTouches[0], dx = t.clientX - s.x, dy = t.clientY - s.y;
  if (Math.abs(dx) < 70 || Math.abs(dx) < Math.abs(dy) * 2 || Date.now() - s.at > 800) return;
  const d = dx < 0 ? 1 : -1; // dedo para a esquerda: a próxima aba
  // numa tela de Mais (Bancos, Configurações...), arrastar para a direita volta para o menu
  if (maisTela()) { if (d < 0) { entraDe = d; irPara('mais'); } return; }
  const i = ABAS_ARRASTE.indexOf(S.ui.tab), j = i + d;
  if (i < 0 || j < 0 || j >= ABAS_ARRASTE.length) return;
  entraDe = d;
  irPara(ABAS_ARRASTE[j]);
}, { passive: true });
document.addEventListener('touchcancel', () => { arraste = null; }, { passive: true });

document.addEventListener('keydown', ev => {
  if (ev.key === 'Escape' && CAM) fecharCamera();
  else if (ev.key === 'Escape' && SAIR) sairDaPergunta();
  else if (ev.key === 'Escape' && FOLHA) { if (!guardaFolha()) fecharFolha(false, true); }
  if (ev.key === '/' && !FOLHA && !ev.ctrlKey && !ev.metaKey && !/^(INPUT|TEXTAREA|SELECT)$/.test(document.activeElement?.tagName || '')) {
    // 1.195.0 (a tecla / nos 8 apps): o Procurar da tela em que a pessoa está; sem ele, o dos investimentos
    const q = [...document.querySelectorAll('#app input[type="search"]')].find(i => i.offsetParent);
    if (q) { ev.preventDefault(); q.focus(); } else if (S.d && S.d.investimentos.length) { ev.preventDefault(); irBuscar(); }
  }
  if (ev.key === 'Escape' && document.activeElement?.id === 'q' && S.ui.busca) { S.ui.busca = ''; render(); }
  if (ev.key === 'Escape' && document.activeElement?.id === 'cx-q' && S.ui.cxBusca) { S.ui.cxBusca = ''; render(); }
  if (ev.key === 'Escape' && document.activeElement?.id === 'ini-q' && S.ui.agoraBusca) { S.ui.agoraBusca = ''; render(); }
  if ((ev.key === 'Enter' || ev.key === ' ') && ev.target.matches && ev.target.matches('div[role="button"][data-a]')) { ev.preventDefault(); ev.target.click(); }
  // 1.82.5: no celular (o teclado da tela), o Enter da Conversa vai para a próxima linha e quem envia é o botão
  if (ev.key === 'Enter' && !ev.shiftKey && !ev.isComposing && ev.target.id === 'ch-txt' && CH && !noCelular()) { ev.preventDefault(); enviarChat(CH.texto); }
  if (ev.key === 'Enter' && ev.target.id === 'email-de') { ev.preventDefault(); emailDeAdicionar(); }
  if (ev.key === 'Enter' && !ev.isComposing && ev.target.id === 'ch-ed-txt') { ev.preventDefault(); perguntaNova(); }
  if (ev.key === 'Enter' && !ev.isComposing && ev.target.dataset && ev.target.dataset.chEd != null) { ev.preventDefault(); ev.target.blur(); }
  // um texto de uma linha numa caixa que mostra tudo (1.59.0): o Enter não quebra a linha
  if (ev.key === 'Enter' && !ev.shiftKey && ev.target.matches && ev.target.matches('textarea.grow')) { ev.preventDefault(); return; }
  if (ev.key === 'Enter' && ev.target.dataset && (ev.target.dataset.opAlvo || ev.target.matches('[data-op-simular], [data-op-dias]'))) { ev.preventDefault(); ev.target.blur(); return; }
  if (ev.key === 'Enter' && ev.target.matches && ev.target.matches('#per-atras, #per-frente, #hz-anos')) { ev.preventDefault(); const ok = $('.folha-pe .btn.pri'); if (ok) ok.click(); }
});
document.addEventListener('change', ev => {
  const el = ev.target;
  // um instante depois: o toque que tirou o foco do campo (o Ligar, o Buscar) acontece antes de a tela ser redesenhada
  if (el.dataset.en) { const k = el.dataset.en, v = el.value; enT = setTimeout(() => { enT = null; energiaAcao({ [k]: v }, 'Guardado'); }, 250); return; }
  if (el.dataset.bensTaxa) {
    // a % vai com o Perde ou Valoriza escolhido ao lado; digitar um número negativo também vira Valoriza
    const k = el.dataset.bensTaxa, n = Number(String(el.value).replace(',', '.').replace('−', '-')) || 0;
    const val = el.closest('.bens-tx')?.querySelector('[data-a="bens-dir"][data-v="-1"]')?.classList.contains('on');
    salvarTaxaBem(k, n < 0 ? n : val ? -n : n);
    return;
  }
  if (el.dataset.origemSel) { const f = formOrigem(el.dataset.origemSel.split('-')[0]); if (f) { if (f === FMETA) origemMeta(el.value); else { f.origem = el.value; f.origemModo = el.value ? null : 'fixo'; } pintarFolha(); } return; }
  if (el.dataset.opAlvo) { salvarAlvoOport(el); return; }
  if (el.dataset.hora) { salvarCampoHora(el); return; }
  if (el.dataset.comp) {
    const k = el.dataset.comp === 'dia' ? 'mes_dia' : 'mes_fixo', v = k === 'mes_dia' ? parseInt(el.value, 10) : el.value;
    persistir(d => { d.ajustes[k] = v; }, k === 'mes_dia' ? `O mês fecha no dia ${v}` : 'Recebimento escolhido').then(ok => { if (ok) { S.ui.cxMes = null; S.previsaoRev = null; render(); } });
    return;
  }
  if (el.matches('[data-op-simular]')) {
    const v = Math.round((numDinheiro(el.value) || 0) * 100) / 100;
    if (!(v >= 100 && v <= 1e8)) { toast('Use um valor a partir de R$ 100.'); el.value = NF0.format(+S.d.ajustes.op_simular || 10000); return; }
    if (v !== +S.d.ajustes.op_simular) persistir(d => { d.ajustes.op_simular = v; }, 'Simulação com ' + brl(v, 0));
    return;
  }
  if (el.dataset.outroDias) {
    const k = el.dataset.outroDias, n = numeroOutro(/^\d+$/.test(el.value.trim()) ? +el.value : 0, 'dias');
    if (!n) { toast('Use de 1 a 365 dias.'); el.value = S.d.ajustes[k]; return; }
    if (n !== S.d.ajustes[k]) persistir(d => { d.ajustes[k] = k === 'dicas_freq' ? freqDicas(n) : n; }, maiuscula(diasTxt(n)));
    return;
  }
  if (el.matches('[data-op-dias]')) {
    const n = parseInt(el.value, 10);
    if (!(n >= 1 && n <= 30)) { toast('Use de 1 a 30 dias.'); el.value = S.d.ajustes.op_dias || 1; return; }
    if (n !== (S.d.ajustes.op_dias || 1)) persistir(d => { d.ajustes.op_dias = n; }, n === 1 ? 'Todo dia' : `A cada ${n} dias`);
    return;
  }
  if (el.matches('[data-hora-aviso-hora]')) { const v = el.value; if (/^([01]\d|2[0-3]):[0-5]\d$/.test(v)) persistir(d => { d.ajustes.hora_aviso_hora = v; }, 'Horário salvo'); return; }
  if (el.matches('[data-op-hora]')) { const v = el.value; if (/^([01]\d|2[0-3]):[0-5]\d$/.test(v)) persistir(d => { d.ajustes.op_hora = v; }, 'Horário salvo'); return; }
  if (el.matches('[data-ben-hora]')) { const v = el.value; if (/^([01]\d|2[0-3]):[0-5]\d$/.test(v)) persistir(d => { d.ajustes.ben_hora = v; }, 'Horário salvo'); return; }
  if (el.dataset.ajusteSel) {
    const k = el.dataset.ajusteSel, v = el.value, fala = k === 'voz_motor';
    const msg = { voz_motor: 'Fala para texto escolhida', ia_entidade: 'IA para conversar escolhida', ia_fotos: 'IA para ler fotos e PDFs escolhida', ia_pesquisa: 'IA para pesquisar na internet escolhida' }[k] || 'IA escolhida';
    persistir(d => { d.ajustes[k] = v; }, msg).then(() => { if (fala) carregarVoz(); else S.ia = null; render(); });
  }
});
// o alvo de uma família (Mais › Invest › Oportunidades): vazio = sem alvo; fora do que faz sentido, volta ao que era
const FAIXA_ALVO = { op_cdi: [50, 300], op_pre: [1, 60], op_ipca: [0, 30] };
function salvarAlvoOport(el) {
  const k = el.dataset.opAlvo, txt = String(el.value || '').trim();
  const n = parseNum(txt), v = txt ? Math.round(n * 100) / 100 : null, [lo, hi] = FAIXA_ALVO[k];
  if (v != null && !(v >= lo && v <= hi)) { toast(`Use um número de ${numOp(lo, 0)} a ${numOp(hi, 0)}.`); el.value = S.d.ajustes[k] == null ? '' : String(S.d.ajustes[k]).replace('.', ','); return; }
  if (v === (S.d.ajustes[k] ?? null)) return;
  persistir(d => { d.ajustes[k] = v; }, v == null ? 'Alvo tirado' : 'Alvo salvo');
}
// a % por ano de uma categoria de bens (negativa: valoriza, como um imóvel); vale também para os bens cadastrados aqui
function salvarTaxaBem(k, v) {
  v = Math.max(-50, Math.min(100, Math.round((+v || 0) * 100) / 100));
  persistir(d => {
    d.ajustes.bens_taxas = Object.assign({}, d.ajustes.bens_taxas, { [k]: v });
    for (const i of d.investimentos) {
      if (i.tipo !== 'bens') continue;
      if (i.partes && i.partes.length) { let mud = false; for (const p of i.partes) if (p.categoria === k) { p.taxa = v; mud = true; } if (mud) i.taxa = taxaPartes(i.partes); }
      else if ((i.categoria_bem || 'outros') === k) i.taxa = v;
    }
  }, v < 0 ? `Valoriza ${pct(-v)}% por ano` : v > 0 ? `Perde ${pct(v)}% por ano` : 'Mantém o valor').then(ok => { if (ok) { carregarBens(); render(); } });
}
let pfT;
function pintarFolhaDepois() {
  clearTimeout(pfT);
  pfT = setTimeout(() => {
    const ativo = document.activeElement, sel = ativo && ativo.dataset && (ativo.dataset.lf ? `[data-lf="${ativo.dataset.lf}"]` : ativo.id ? `#${ativo.id}` : null);
    const pos = ativo && ativo.selectionStart, dc = ativo && ativo.closest && ativo.closest('[data-dc]');
    pintarFolha();
    if (dc) dcFoco(dc.dataset.dc);
    else if (sel) { const e = $(sel); if (e) { e.focus(); try { e.setSelectionRange(pos, pos); } catch (x) { /* ok */ } } }
  }, 450);
}

$('#arquivo').addEventListener('change', ev => {
  const f = ev.target.files && ev.target.files[0];
  ev.target.value = '';
  if (!f) return;
  confirmar({
    titulo: 'Importar arquivo?', texto: `Os dados de agora são trocados pelos de <b>${esc(f.name)}</b>. Antes, o app guarda uma cópia do que existe hoje.`, botao: 'Importar',
    acao: () => api.importar(f).then(d => { S.d = normalizar(d); irPara('inicio'); toast('Dados importados'); }).catch(e => toast(naoDeu('Não consegui importar.', e))),
  });
});

document.addEventListener('visibilitychange', () => {
  if (!document.hidden && !FOLHA && !DEMO) api.state().then(d => { S.d = normalizar(d); render(); }).catch(() => {});
});
let rz;
window.addEventListener('resize', () => { clearTimeout(rz); rz = setTimeout(() => { desenharGraficos(); ajustarTextos(); if (relAba() === 'graficos') pintarRelatorio(); }, 150); });

/* ------------------------------------------------------------------ outros apps */
/* --------- bens da casa, do InventarIA: somam no patrimônio e perdem valor por categoria */
const bensOn = () => S.d.ajustes.bens !== false && !!(S.bens && S.bens.ok && S.bens.n);
function carregarBens(forcar) {
  if (S.d.ajustes.bens === false) { S.bens = null; return; }
  (forcar ? api.bensAtualizar() : api.bens()).then(r => { S.bens = r; if (!FOLHA || FOLHA.montar === montarBens) { if (FOLHA) pintarFolha(); render(); } })
    .catch(e => {
      S.bens = { ok: false, motivo: e.semRede ? e.curto : e.message };
      if (e.semRede) quandoVoltar('bens', () => carregarBens());
      if (FOLHA && FOLHA.montar === montarBens) pintarFolha(); else if (!FOLHA && maisTela() === 'config') render();
    });
}
function cardBens(a) {
  const b = S.bens, on = a.bens !== false;
  let h = `<section class="card" id="bens">${maisCab('sofa', 'Bens no InventarIA')}
    ${maisLead('Os valores dos itens do InventarIA, somados no patrimônio.')}
    ${linhaChave('bens', on, 'Somar os bens', on && b && b.ok ? `${brl(b.hoje, 0)} em ${plural(b.n, 'item', 'itens')} do InventarIA no patrimônio.` : 'Os itens do InventarIA entram no patrimônio, ao lado dos investimentos.')}`;
  if (!on) return h + '</section>';
  if (!b) return h + `<div class="status manual">Procurando o InventarIA…</div></section>`;
  if (!b.ok) return h + `<div class="status manual">${esc(b.motivo || 'O InventarIA não respondeu.')}</div>
    <button class="btn out" data-a="bens-atualizar">${ic('refresh')}Tentar de novo</button></section>`;
  // sem itens com valor no InventarIA, o Valor dos bens por ano (Configurações › Opções) não tem as categorias dele
  h += `${bensOn() ? '<p class="nota antes">Quanto cada categoria perde ou valoriza por ano fica em <button class="link-in" data-a="tab" data-v="mais" data-ancora="perda-bens">Opções</button>.</p>' : ''}
    <button class="btn out" data-a="bens-atualizar">${ic('refresh')}Atualizar do InventarIA</button></section>`;
  return h;
}
function montarBens() {
  const b = S.bens;
  if (!b || !b.ok) return { titulo: 'Bens da casa', corpo: `<div class="status manual">${esc((b && b.motivo) || 'Procurando o InventarIA…')}</div>` };
  const linha = (n, sub, v) => `<div class="bens-l"><span><b>${esc(n)}</b><small>${sub}</small></span><b>${brl(v, 0)}</b></div>`;
  return {
    titulo: 'Bens da casa',
    corpo: `<div class="stat-duo rente"><div><span>Hoje</span><b>${brl(b.hoje, 0)}</b><small>registrado ${brl(b.registrado, 0)}</small></div>
        <div><span>${b.perde_ano < 0 ? 'Valorizam por ano' : 'Perdem por ano'}</span><b>${brl(Math.abs(b.perde_ano), 0)}</b></div></div>
      <div class="bens-evo">${[1, 5, 10].map(a => `<div><span>Em ${a === 1 ? '1 ano' : a + ' anos'}</span><b>${brl(bensEm(a * 12), 0)}</b></div>`).join('')}</div>
      <h3 class="ia-sec">Por categoria</h3>${b.categorias.map(c => linha(c.nome, `${plural(c.n, 'item', 'itens')} · ${c.taxa > 0 ? `−${pct(c.taxa)}% ao ano` : c.taxa < 0 ? `+${pct(-c.taxa)}% ao ano` : 'mantém o valor'}`, c.hoje)).join('')}
      <h3 class="ia-sec">Por cômodo</h3>${b.comodos.map(c => linha(c.nome, plural(c.n, 'item', 'itens'), c.hoje)).join('')}
      <p class="nota">O valor de hoje dos bens do InventarIA. Mude em Configurações › Opções quanto cada categoria perde ou ganha por ano.</p>`,
    // 1.145.0 (o dono: "pode tirar o botão fechar"): o X, o toque fora e o Voltar fecham
    pe: `<button class="btn pri" data-a="bens-atualizar">${ic('refresh', 'ic-s')}Atualizar</button>`,
  };
}
// prévia: bens inventados (nenhum dado real)
// a prévia: taxas inventadas do Tesouro Direto e, para cada banco com página de ofertas, três ofertas do Banco Sol (inventado)
function oportDemo() {
  const t = (nome, indexador, taxa, vencimento) => ({ id: 'td:' + semAcento(nome).replace(/[^a-z0-9]+/g, '-'), nome, origem: 'tesouro', fonte: 'Tesouro Direto', produto: 'tesouro',
    indexador, taxa, isento: false, vencimento, liquidez: 'diaria', minimo: 0 });
  const titulos = [t('Tesouro Selic 2031', 'selic_mais', 0.09, '2031-03-01'), t('Tesouro Reserva 2036', 'selic_mais', 0, '2036-01-01'),
    t('Tesouro Prefixado 2029', 'pre', 13.42, '2029-01-01'), t('Tesouro Prefixado 2032', 'pre', 13.71, '2032-01-01'),
    t('Tesouro IPCA+ 2032', 'ipca_mais', 7.04, '2032-08-15'), t('Tesouro IPCA+ 2040', 'ipca_mais', 6.88, '2040-08-15'), t('Tesouro IPCA+ com Juros Semestrais 2045', 'ipca_mais', 6.81, '2045-05-15')];
  const ofertas = [];
  const paginas = paginasDosBancos().paginas.map(({ banco, url }, k) => {
    const dominio = dominioUrl(url);
    ofertas.push({ id: 'of:demo' + k + 'a', nome: 'CDB Banco Sol', origem: 'pagina', fonte: dominio, url, produto: 'cdb', emissor: 'Banco Sol', indexador: 'cdi_pct', taxa: 118, isento: false, vencimento: '2028-11-06', liquidez: 'vencimento', minimo: 1000 },
      { id: 'of:demo' + k + 'b', nome: 'LCA Banco Sol', origem: 'pagina', fonte: dominio, url, produto: 'lca', emissor: 'Banco Sol', indexador: 'cdi_pct', taxa: 94, isento: true, vencimento: '2027-11-08', liquidez: 'vencimento', minimo: 1000 },
      { id: 'of:demo' + k + 'c', nome: 'Caixinha (Banco Sol)', origem: 'pagina', fonte: dominio, url, produto: 'conta', emissor: 'Banco Sol', condicao: 'clientes Sol Mais', indexador: 'cdi_pct', taxa: 112, isento: false, vencimento: '', liquidez: 'diaria', minimo: 0 });
    return { banco, url, dominio, status: 'ok', ofertas: 3, em: new Date().toISOString() };
  });
  return { titulos, ofertas: iaOn() ? ofertas : [], paginas: iaOn() ? paginas : [], tesouro: { dia: iso(hoje()), em: new Date().toISOString(), erro: null, fonte: 'investir' }, conferindo: false, atualizado: new Date().toISOString() };
}
// 1.166.0: na prévia, o uso do limite dos cartões dos últimos meses (inventado)
function usoCartoesDemo() {
  const meses = {}, cs = contas().filter(c => c.cartao && +c.limite > 0);
  [31.5, 38.2, 44.9, 52.4, 61.8].forEach((p, i) => { const m = addYm(ymHoje(), i - 5); meses[m] = {}; cs.forEach((c, k) => { meses[m][c.id] = um1(p * (1 - k * 0.3)); }); });
  return { meses };
}
function bensDemo() {
  const cats = [['eletronicos', 'Eletrônicos', 20, 14200, 6], ['moveis', 'Móveis', 10, 18600, 9], ['cozinha', 'Cozinha e bar', 10, 5400, 12], ['decoracao', 'Decoração e arte', 5, 3900, 7]];
  const tx = S.d.ajustes.bens_taxas || {};
  const categorias = cats.map(([id, nome, t, v, n]) => { const taxa = tx[id] != null ? +tx[id] : t; return { id, nome, taxa, registrado: v, hoje: round2(v * Math.pow(1 - taxa / 100, 1.4)), n }; });
  const hojeT = categorias.reduce((a, c) => a + c.hoje, 0);
  return { ok: true, hoje: round2(hojeT), registrado: cats.reduce((a, c) => a + c[3], 0), perde_ano: round2(categorias.reduce((a, c) => a + c.hoje * c.taxa / 100, 0)), n: cats.reduce((a, c) => a + c[4], 0),
    categorias, comodos: [{ id: 'sala', nome: 'Sala', hoje: round2(hojeT * 0.45), n: 14 }, { id: 'cozinha', nome: 'Cozinha', hoje: round2(hojeT * 0.25), n: 12 }, { id: 'quarto', nome: 'Quarto', hoje: round2(hojeT * 0.3), n: 8 }], versao: '1.16.0' };
}

function quandoUsou(u, verbo = 'usou') {
  if (!u || !u.em) return '';
  const dt = new Date(u.em), hj = iso(hoje()) === iso(dt);
  return `${esc(u.app)} ${verbo} ${hj ? 'hoje' : 'em ' + fData(dt)} às ${dt.toLocaleTimeString('pt-BR', { hour: '2-digit', minute: '2-digit' })}.`;
}
// O CorrerIA junta os apps da casa no WhatsApp, no Claude e no Gemini: eles leem e gravam pelas ferramentas (sem a IA
// daqui); as fotos e os PDFs mandados pelo WhatsApp vêm para a leitura por IA daqui (com a IA ligada)
function cardCorreria(a) {
  const lig = a.correria === true;
  // o último uso: uma ferramenta (Claude usou…) ou uma pergunta com foto ou PDF (CorrerIA perguntou…)
  const ult = [S.correriaUso, S.correriaUltimo].filter(u => u && u.em).sort((x, y) => (y.em > x.em ? 1 : -1))[0];
  const quando = ult ? quandoUsou(ult, ult === S.correriaUso ? 'usou' : 'perguntou') : '';
  return `<section class="card" id="correria">${maisCab('chat', 'CorrerIA')}
    ${linhaChave('correria', lig, 'Usar com o CorrerIA', 'Veja e mude as finanças pela Conversa do CorrerIA, pelo WhatsApp ou por outra IA.')}
    ${lig ? `<div class="status${quando ? '' : ' manual'}">${quando || 'Nenhum pedido. Faça um pedido na Conversa do CorrerIA.'}</div>` : ''}
    ${lig && !iaOn() ? '<div class="status manual">Fotos e PDFs pelo WhatsApp precisam da IA ligada.</div>' : ''}</section>`;
}
function cardOutrosApps(a) {
  const lig = a.integracao !== false, quando = quandoUsou(S.integracaoUltimo);
  return `<section class="card" id="outros-apps">${maisCab('calendar', 'Integrações com outros apps')}
    ${maisLead('O CronologIA mostra as contas a pagar e as faturas na agenda e dá baixa com o Paguei. O InventarIA mostra o valor de hoje dos bens e lança aqui o que você vendeu.')}
    ${linhaChave('integracao', lig, 'Compartilhar com os outros apps', 'O CronologIA e o InventarIA usam os dados daqui.')}
    ${lig ? `<div class="status${quando ? '' : ' manual'}">${quando || 'Nenhum app conectou.'}</div>` : ''}</section>`;
}
// Mudanças feitas por outro app (Paguei no CronologIA) aparecem sem precisar recarregar.
if (!DEMO) setInterval(() => {
  if (document.hidden || FOLHA || !S.d) return;
  pedir('api/rev', { cache: 'no-store' }).then(jsonOk).then(r => {
    S.integracaoUltimo = r.integracao_ultimo || null;
    S.correriaUltimo = r.correria_ultimo || null;
    S.correriaUso = r.correria_uso || null;
    S.luzFixo = r.energia_auto || '';
    if (pendentesOn() && r.emails !== S.emailsCarimbo) { S.emailsCarimbo = r.emails; carregarEmails(); }  // chegou fatura por e-mail ou foto pelo WhatsApp
    if ((r.rev !== S.d.rev || JSON.stringify(r.dados || {}) !== JSON.stringify(S.d.dados)) && !FOLHA) return api.state().then(d => { S.d = normalizar(d); render(); });
  }).catch(() => {});
}, 20000);

/* ------------------------------------------------------------------ início */
async function iniciar() {
  pintarNav();
  try {
    const st = await api.state();
    S.usuario = st.usuario || null;
    S.integracaoUltimo = st.integracao_ultimo || null;
    S.correriaUltimo = st.correria_ultimo || null;
    S.correriaUso = st.correria_uso || null;
    S.atalho = st.atalho || null;
    S.luzFixo = st.energia_auto || '';
    definirFeriados(st.feriados);  // 1.165.0: os da BrasilAPI
    S.pessoasCor = Array.isArray(st.pessoas_cor) ? st.pessoas_cor : [];  // 1.187.0: as cores das pessoas (CronologIA)
    S.d = normalizar(st);
    if (Object.keys(S.d.dados).length) S.ui.tab = 'inicio';  // 1.192.0: o cartão dos dados que não abriram fica no Agora
  } catch (e) {
    $('#app').classList.add('falhou');  // 1.121.0: na janela do CorrerIA também
    $('#app').innerHTML = e.semRede ? falhaHtml(e.curto, 'data-recarregar')
      : `<div class="vazio">Não consegui abrir os dados.<br>${esc(e.message)}<br><br><button class="btn out" data-recarregar>${ic('refresh')}Tentar de novo</button></div>`;
    if (e.semRede) quandoVoltar('abrir', () => location.reload());
    $('#app [data-recarregar]').addEventListener('click', () => location.reload());  // sem onclick: a CSP só roda os scripts do app
    return;
  }
  if (S.ui.tab === 'graficos') { S.ui.tab = 'investimentos'; S.invFoco = 'evolucao'; }
  if (!['inicio', 'caixa', 'investimentos', 'mais'].includes(S.ui.tab)) S.ui.tab = 'inicio';
  delete S.ui.invModo; delete S.ui.gEscopo;  // 1.127.0: sem o menu; o «De quem» sai do Filtros
  S.ui.cxMes = null; S.ui.faturaAberta = null; S.ui.cxSel = null;
  S.ui.busca = ''; S.ui.buscaAberta = false; S.ui.gSel = null; S.ui.cxBusca = ''; S.ui.agoraBusca = '';
  render();
  irRotaHA();
  if (JANELA) abrirJanelaNovo();
  carregarDicas();
  carregarVoz();
  carregarBens();
  carregarUsoCartoes();
  carregarEmails();
}
// O toque num aviso do celular abre /app/<app>/oportunidades: o painel do Home Assistant (2026.2 ou mais novo) carrega a
// tela e passa o caminho por mensagem (como no InventarIA); a tela vai para Mais › Invest › Oportunidades.
let ROTA_HA = null, ROTA_HA_VISTA = null;
function irRotaHA() {
  if (!S.d || !ROTA_HA) return;
  const r = ROTA_HA;
  ROTA_HA = null;
  if (r === '/oportunidades') { if (FOLHA) fecharFolha(); irPara('mais', 'oportunidades', 'invest'); }
  // 1.61.0: o toque num aviso do GerencIA no Agora do CronologIA: os Avisos do Início ou os Benefícios
  else if (r === '/agora') { if (FOLHA) fecharFolha(); irPara('inicio'); }
  else if (r === '/beneficios') { if (FOLHA) fecharFolha(); irPara('mais', null, 'beneficios'); }
  else if (r === '/horas') { if (FOLHA) fecharFolha(); abrirHoras(null, null, false); }  // 1.191.0: o aviso das horas do dia
  else if (r === '/promocoes') { if (FOLHA) fecharFolha(); irPara('mais', 'metas', 'beneficios'); }  // 1.64.0: o aviso no celular
  // 1.113.0: as telas da barra lateral (a aba nova do botão do meio do mouse)
  else if (['/caixa', '/investimentos', '/mais'].includes(r)) { if (FOLHA) fecharFolha(); irPara(r.slice(1)); }
  else if (r === '/graficos') { if (FOLHA) fecharFolha(); irPara('mais', null, 'graficos'); }  // 1.159.0
  else if (r === '/relatorio') { if (FOLHA) fecharFolha(); S.ui.relAba = 'patrimonio'; irPara('mais', null, 'relatorio'); }  // 1.120.0
  else if (r === '/relatorio-oportunidades') { if (FOLHA) fecharFolha(); irPara('mais', null, 'relob'); }  // 1.143.0; 1.145.0: a aba
  else if (r === '/buscar') { if (FOLHA) fecharFolha(); irBuscar(); }
  // 1.121.0: o Adicionar do CorrerIA sem o endereço da tela leva a /app/<slug>/novo/<tipo>: o app abre como sempre, com a
  // janela de cadastro daquele tipo já aberta (com a entrada no histórico de sempre); um tipo que não há só abre o app
  else if (r.startsWith('/novo/')) { if (temNovo(r.slice(6))) { if (FOLHA) fecharFolha(); NOVOS[r.slice(6)][0](); } }
  else {
    const m = /^\/(banco|pessoa)\/(.+)$/.exec(r);
    if (!m) return;
    let v = m[2];
    try { v = decodeURIComponent(v); } catch (e) { /* como veio */ }
    if (FOLHA) fecharFolha();
    if (m[1] === 'banco') Object.assign(S.ui, { filtro: 'todos', pessoa: null, banco: v, busca: '' });
    else Object.assign(S.ui, { filtro: 'terc', pessoa: v, banco: null });
    irPara('investimentos');
  }
}
/* «Adicionar pelo CorrerIA» (1.121.0; o contrato está no AGENTS.md do CorrerIA). O que dá para criar pela janela de
   cadastro, na ordem do NOVOS do server.py (que vai no correria.json): como abre e as listas onde o novo entra (o nome
   dele vai no aviso salvo). Na janela (?novo=<tipo>&janela=1), os avisos vão só para a página em volta, com a origem
   daqui: pronto (a janela desenhada), salvo (fechou depois de salvar, com o nome) e fechou (o X, o Cancelar, o Descartar;
   um tipo que não há: erro tipo); a ordem dela, {novo: 'fechar'}, é o mesmo que tocar no X. 1.163.0 (o dono, com o print
   de uma janela aberta pelo Adicionar do CorrerIA: "Tem vários locais que ainda não aparece o Adicionar e abrir outro"):
   o Adicionar e abrir outro também aqui; cada um avisa adicionado (com o nome) e a janela fica aberta, limpa; fechar
   depois só deles avisa fechou, porque a página em volta já soube de cada um (depoisDoOutro). */
const NOVOS = {
  despesa: [() => abrirLancamento(null, { tipo: 'despesa' }), ['lancamentos', 'recorrencias']],
  receita: [() => abrirLancamento(null, { tipo: 'receita' }), ['lancamentos', 'recorrencias']],
  aporte: [novoAporte, ['recorrencias', 'lancamentos']],
  investimento: [() => abrirInvestimento(null), ['investimentos']],
  fixo: [() => abrirLancamento(null, { tipo: 'despesa', repete: 'mensal' }), ['recorrencias', 'lancamentos']],
  banco: [() => abrirBanco(null), ['bancos']],
  beneficio: [() => abrirBeneficio(null), ['beneficios']],
  oportunidade: [() => abrirMeta(null), ['metas']],
  categoria: [() => abrirCategoria(null, 'despesa'), ['categorias']],  // 1.181.0
  horas: [() => abrirHoras(null), ['horas']],  // 1.150.0: só com o salário por hora pronto (o servidor também só oferece assim)
};
const temNovo = t => Object.prototype.hasOwnProperty.call(NOVOS, t) && (t !== 'horas' || estadoHoras().pronto);
const JAN = { tipo: JANELA ? new URLSearchParams(location.search).get('novo') || '' : '', aberta: false, salvou: false, ids: null };
// o que cada lista tem agora (o nome do que for criado depois é o do que não estava aqui)
const idsDasListas = () => Object.fromEntries(LISTAS_DESFAZER.map(k => [k, new Set((S.d[k] || []).map(x => x && x.id))]));
function avisarFora(msg) {
  if (window.parent === window) return false;
  try { window.parent.postMessage(msg, location.origin); return true; } catch (e) { return false; }
}
function abrirJanelaNovo() {
  const t = JAN.tipo;
  if (!temNovo(t)) { avisarFora({ novo: 'fechou', tipo: t, erro: 'tipo' }); return; }
  JAN.ids = idsDasListas();
  NOVOS[t][0]();
  JAN.aberta = true;
  requestAnimationFrame(() => avisarFora({ novo: 'pronto', tipo: t }));
}
// o nome do que foi criado: o último novo na primeira lista do tipo que tem um
function nomeDoNovo() {
  for (const k of NOVOS[JAN.tipo][1]) {
    const novos = (S.d[k] || []).filter(x => x && !JAN.ids[k].has(x.id));
    const x = novos[novos.length - 1];
    if (x) return String(x.descricao || x.nome || x.ganha || (x.horas ? horasTxt(x.horas) + ' h' : '')).trim();
  }
  return '';
}
// a janela fechou (as sub-janelas voltam para ela e não contam): depois do que ainda está gravando, avisa uma vez
function janelaFechou() {
  setTimeout(() => fila.then(() => {
    if (FOLHA || !JAN.aberta) return;
    JAN.aberta = false;
    const nome = JAN.salvou ? nomeDoNovo() : '';
    avisarFora(JAN.salvou ? Object.assign({ novo: 'salvo', tipo: JAN.tipo }, nome ? { nome } : {}) : { novo: 'fechou', tipo: JAN.tipo });
  }), 0);
}
// a ordem da página em volta (só dela e da mesma origem): fecha o que abriu por último, como o X (com a pergunta «Salvar as
// mudanças?» se mudou algo); com a pergunta aberta, fecha sem salvar, como o Voltar do PADROES.md
function janelaOrdem(e) {
  if (e.source !== window.parent || e.origin !== location.origin || !e.data || e.data.novo !== 'fechar') return;
  if (window.__selectSheet && window.__selectSheet.isOpen()) history.back();
  else if (SAIR) sairDaPergunta('descartar');
  else if (CAM) fecharCamera();
  else if (FOLHA && !guardaFolha()) fecharFolha(false, true);
}
if (JANELA) window.addEventListener('message', janelaOrdem);
if (window.parent !== window && !DEMO && !JANELA) {
  window.addEventListener('message', e => {
    if (e.source !== window.parent || (e.origin && e.origin !== location.origin) || !e.data || e.data.type !== 'home-assistant/properties') return;
    const p = String((e.data.route && e.data.route.path) || '').replace(/\/+$/, '');
    if (p === ROTA_HA_VISTA) return;
    ROTA_HA_VISTA = p;
    ROTA_HA = p;
    irRotaHA();
  });
  try { window.parent.postMessage({ type: 'home-assistant/subscribe-properties' }, '*'); } catch (e) { /* fora do Home Assistant */ }
}
// Só nos testes (tests/test_tela*.py abrem a página com window.GERENCIA_TESTE = true): qualquer função ou variável
// daqui de dentro pelo nome (GERENCIA_TESTE.totais, GERENCIA_TESTE.S, GERENCIA_TESTE.IAS = ...). No app, nada disso existe.
if (window.GERENCIA_TESTE === true) {
  const ler = nome => { try { return eval(nome); } catch (e) { return undefined; } }; // eslint-disable-line no-eval
  window.GERENCIA_TESTE = new Proxy({}, {
    get: (_, k) => typeof k === 'string' && /^[A-Za-z_$][\w$]*$/.test(k) && k !== 'then' ? ler(k) : undefined,
    set: (_, k, v) => { if (/^[A-Za-z_$][\w$]*$/.test(k)) eval(`${k} = v`); return true; }, // eslint-disable-line no-eval
  });
}
iniciar();
// 1.111.0: o Tab preso na janela de cima e as setas nas escolhas, no computador (o teclas.js, o mesmo em todos os apps)
// 1.112.0: o Abrir tudo e o Fechar tudo; 1.114.0, nas janelas também, numa linha no alto (o dono: "faltou o abrir tudo e
// fechar tudo dentro das telas de cadastro")
if (window.dobrarTudo) window.dobrarTudo.observar(document, { janelas: [{ janela: '.folha-corpo', topo: '.folha-cab', cabecas: '.dobra-c > [aria-expanded], .campo > .abre.ttl' }] });  // o botão no .folha-cab, antes do X
// 1.114.0 (o dono: "nas telas de configurações o abrir tudo e fechar vale para todas as abas"): por um instante, as
// Configurações desenham os cartões de todas as abas, e o Abrir tudo e o Fechar tudo tocam em todos
document.addEventListener('dobrartudo-todas', (e) => { S.cfgTodas = !!e.detail.liga; render(); });
// 1.146.0 (o dono: "os textos nunca devem cortar nos botões, em todos os apps"): sem o ícone, a linha de baixo, a letra menor
if (window.semCorte) window.semCorte.observar(document, { botoes: '.seg > button, .btn, .chip' });
if (window.abaNova) window.abaNova.ligar(document); // 1.113.0: a tela numa aba nova pelo botão do meio do mouse
// 1.171.0: os Últimos pedidos abertos continuam abertos quando a tela se desenha de novo (como o S.usoAberto do CorrerIA).
// 1.192.0: guarda só no toque do título: o que já nasce aberto também dispara o toggle, e ficava como se a pessoa tivesse aberto
document.addEventListener('click', ev => {
  const s = ev.target.closest && ev.target.closest('details > summary'), det = s && s.parentElement;
  if (!det || ev.defaultPrevented) return;
  const abre = !det.open;
  if (det.classList.contains('uso-onde')) S.usoOndeAberto = abre;  // 1.184.0
  else if (det.classList.contains('uso-ult')) S.usoAberto = abre;
  else if (det.classList.contains('ben-achados')) store.set('achados-aberto', abre);
});
if (window.tecladoComputador) window.tecladoComputador({ raiz: () => document, janelas: '#folhas .folha, .sair-caixa', grupos: '.chips, .seg, .imp-tiles, .escolhas, .cores, [role=radiogroup], [role=group]', adicionar: JANELA ? '' : '#nav [data-a="novo"]' });  // 1.121.0: na janela do CorrerIA, sem o F2
// 1.171.0 (o dono: "se eu aperto f3 ele abre o conversa, mas quando aperto f3 de novo ele não fecha a conversa, ajustar,
// para todos os apps"): o teclas.js (igual em todos os apps) abre pelo Conversar e, com uma janela aberta, deixa a tecla
// passar; aqui, com a Conversa por cima, o F3 fecha pelo mesmo caminho do X dela (o 'fechar' das ações)
document.addEventListener('keydown', ev => {
  if (ev.key !== 'F3' || ev.shiftKey || ev.ctrlKey || ev.altKey || ev.metaKey || ev.repeat || ev.defaultPrevented) return;
  if (!FOLHA || FOLHA.montar !== montarChat || SAIR || (window.__selectSheet && window.__selectSheet.isOpen())) return;
  ev.preventDefault();
  if (!guardaFolha()) fecharFolha(false, true);
});
})();

// O teclado do celular: ao abrir uma janela, o campo recebe o foco enquanto ela ainda sobe, e o navegador rola as páginas
// em volta do app (a do Home Assistant) para "mostrar" o campo: a barra de cima some e a janela fica fora do lugar, até
// um toque. Aqui, quando um campo de texto recebe o foco (e quando o teclado muda a altura da tela), as páginas em volta
// voltam para o começo. A página do próprio app não é tocada. O mesmo código em todos os apps da família (teclado.js).
(function (win) {
  if (!win || win.__tecladoCalmo) return;
  win.__tecladoCalmo = true;
  // Nada abre o teclado sozinho (o dono: "tira de todos os apps essa merda de recurso de abrir automático o teclado"):
  // no celular, o foco num campo de texto só vem do toque da pessoa nele. O foco que o app põe (ao abrir uma janela, a
  // Conversa, um formulário) só vale se a pessoa já estava escrevendo: um campo com o foco agora ou há menos de 1 s.
  const fino = win.matchMedia && win.matchMedia("(hover: none) and (pointer: coarse)");
  const P = win.HTMLElement && win.HTMLElement.prototype;
  if (fino && fino.matches && P && P.focus) {
    let escrevendo = null, saiu = 0, toque = null, toqueEm = 0;
    const texto = (t) => {
      if (!t || !t.tagName || t.disabled || t.readOnly) return false;
      if (t.isContentEditable || t.tagName === "TEXTAREA") return true;
      return t.tagName === "INPUT" && /^(text|search|email|number|tel|url|password|)$/.test((t.getAttribute("type") || "").toLowerCase());
    };
    const alvo = (e) => (e.composedPath && e.composedPath()[0]) || e.target;
    const pode = () => !!escrevendo || Date.now() - saiu < 1000;
    // o toque foi no campo, no rótulo dele ou numa área de escrever (data-escrever: a folha do MemorIA, que põe o cursor ali)
    const tocou = (t) => {
      if (!toque || Date.now() - toqueEm > 1500) return false;
      if (toque === t || (t.contains && t.contains(toque))) return true;
      const r = toque.closest && toque.closest("label");
      return !!(r && (r.contains(t) || (r.htmlFor && r.htmlFor === t.id))) || !!(toque.closest && toque.closest("[data-escrever]"));
    };
    win.addEventListener("pointerdown", (e) => { toque = alvo(e); toqueEm = Date.now(); }, true);
    win.addEventListener("focusin", (e) => {
      const t = alvo(e);
      if (!texto(t)) { escrevendo = null; return; }
      // o foco que o navegador põe sozinho (a primeira caixa de uma janela que abre) também sai
      if (!pode() && !tocou(t)) { t.blur(); return; }
      escrevendo = t;
    }, true);
    // só a saída do campo em que a pessoa escrevia abre o prazo de 1 s: o foco que o navegador pôs e saiu (acima) não abre
    win.addEventListener("focusout", (e) => { const t = alvo(e); if (texto(t)) { if (t === escrevendo) saiu = Date.now(); escrevendo = null; } }, true);
    const focar = P.focus;
    P.focus = function () {
      if (texto(this) && !pode() && !tocou(this)) return;
      return focar.apply(this, arguments);
    };
  }
  const voltar = () => {
    for (const w of [win.parent, win.top]) {
      try {
        if (!w || w === win) continue;
        const el = w.document && w.document.scrollingElement;
        if (w.scrollY || (el && el.scrollTop)) w.scrollTo(0, 0);
      } catch (e) { /* outra origem: não dá para mexer */ }
    }
  };
  let ate = 0;
  const ciclo = () => { voltar(); if (Date.now() < ate) win.setTimeout(ciclo, 60); };
  win.addEventListener("focusin", (e) => {
    const t = (e.composedPath && e.composedPath()[0]) || e.target;
    if (!t || !/^(INPUT|TEXTAREA)$/.test(t.tagName || "")) return;
    const parado = Date.now() >= ate;
    ate = Date.now() + 900; // a janela sobe em 0,3 s e o teclado, logo depois
    if (parado) ciclo();
  }, true);
  if (win.visualViewport) win.visualViewport.addEventListener("resize", voltar);
})(window);
