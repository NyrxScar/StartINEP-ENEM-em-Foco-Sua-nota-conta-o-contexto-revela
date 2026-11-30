/**
 * Modelo da agenda de estudos: tipos, categorias, datas e validacao.
 *
 * Tudo aqui e puro (sem React, sem armazenamento), para ser testado isoladamente
 * e reutilizado quando a agenda ganhar um backend. Datas sao "de parede": um dia
 * `AAAA-MM-DD` e um horario `HH:mm` no fuso do navegador, sem conversao de UTC.
 */

export const CATEGORIAS = {
  prova: { rotulo: 'Prova', cor: 'voce' },
  simulado: { rotulo: 'Simulado', cor: 'serie-2' },
  vestibular: { rotulo: 'Vestibular', cor: 'serie-3' },
  inscricao: { rotulo: 'Inscrição', cor: 'coorte' },
  resultado: { rotulo: 'Resultado', cor: 'serie-4' },
  estudo: { rotulo: 'Estudo', cor: 'ink-80' },
  outro: { rotulo: 'Outro', cor: 'ink-40' },
} as const;

export type Categoria = keyof typeof CATEGORIAS;
export const CHAVES_CATEGORIA = Object.keys(CATEGORIAS) as Categoria[];

/** Categorias que contam como "prova" no painel de proximas provas. */
export const CATEGORIAS_PROVA: readonly Categoria[] = ['prova', 'simulado', 'vestibular'];

/** Antecedencias oferecidas para o lembrete, em minutos. `null` = sem lembrete. */
export const ANTECEDENCIAS: { valor: number | null; rotulo: string }[] = [
  { valor: null, rotulo: 'Sem lembrete' },
  { valor: 0, rotulo: 'No horário' },
  { valor: 5, rotulo: '5 minutos antes' },
  { valor: 15, rotulo: '15 minutos antes' },
  { valor: 60, rotulo: '1 hora antes' },
  { valor: 1440, rotulo: '1 dia antes' },
];

export interface Evento {
  id: string;
  nome: string;
  descricao: string;
  /** `AAAA-MM-DD` */
  data: string;
  /** `HH:mm` */
  hora: string;
  categoria: Categoria;
  antecedencia: number | null;
  criadoEm: string;
  /** Quando o aviso dentro da plataforma foi emitido; `null` = ainda nao. */
  avisadoEm: string | null;
}

/** Dados digitados no formulário, antes de validar. */
export interface Rascunho {
  nome: string;
  descricao: string;
  data: string;
  hora: string;
  categoria: string;
  antecedencia: string;
}

export type CamposRascunho = keyof Rascunho;
export type ErrosRascunho = Partial<Record<CamposRascunho, string>>;

const PADRAO_DATA = /^\d{4}-\d{2}-\d{2}$/;
const PADRAO_HORA = /^([01]\d|2[0-3]):[0-5]\d$/;

const pad = (n: number) => String(n).padStart(2, '0');

/** Chave `AAAA-MM-DD` de uma data local. */
export function chaveData(data: Date): string {
  return `${data.getFullYear()}-${pad(data.getMonth() + 1)}-${pad(data.getDate())}`;
}

/** Converte `AAAA-MM-DD` em data local ao inicio do dia. */
export function daChave(chave: string): Date {
  const [ano, mes, dia] = chave.split('-').map(Number);
  return new Date(ano ?? 1970, (mes ?? 1) - 1, dia ?? 1);
}

/** Instante do evento no fuso local. */
export function instanteDoEvento(evento: Pick<Evento, 'data' | 'hora'>): Date {
  const [ano, mes, dia] = evento.data.split('-').map(Number);
  const [h, m] = evento.hora.split(':').map(Number);
  return new Date(ano ?? 1970, (mes ?? 1) - 1, dia ?? 1, h ?? 0, m ?? 0);
}

/** Diferenca em dias de calendario entre duas datas (b - a), sem efeito de horario de verao. */
export function diasEntre(a: Date, b: Date): number {
  const ua = Date.UTC(a.getFullYear(), a.getMonth(), a.getDate());
  const ub = Date.UTC(b.getFullYear(), b.getMonth(), b.getDate());
  return Math.round((ub - ua) / 86_400_000);
}

/** Segunda-feira da semana que contem a data. */
export function inicioDaSemana(data: Date): Date {
  const deslocamento = (data.getDay() + 6) % 7;
  return new Date(data.getFullYear(), data.getMonth(), data.getDate() - deslocamento);
}

/** 42 dias (6 semanas) comecando na segunda anterior ao dia 1 do mes. */
export function gradeDoMes(ano: number, mes: number): Date[] {
  const inicio = inicioDaSemana(new Date(ano, mes, 1));
  return Array.from(
    { length: 42 },
    (_, i) => new Date(inicio.getFullYear(), inicio.getMonth(), inicio.getDate() + i),
  );
}

/** Sete dias da semana (segunda a domingo) que contem a data. */
export function diasDaSemana(data: Date): Date[] {
  const inicio = inicioDaSemana(data);
  return Array.from(
    { length: 7 },
    (_, i) => new Date(inicio.getFullYear(), inicio.getMonth(), inicio.getDate() + i),
  );
}

/** Valida o formulário e devolve o evento normalizado, ou os erros por campo. */
export function validarRascunho(
  rascunho: Rascunho,
): { ok: true; dados: Omit<Evento, 'id' | 'criadoEm' | 'avisadoEm'> } | { ok: false; erros: ErrosRascunho } {
  const erros: ErrosRascunho = {};
  const nome = rascunho.nome.trim();
  const descricao = rascunho.descricao.trim();

  if (nome.length === 0) erros.nome = 'Dê um nome ao compromisso.';
  else if (nome.length > 80) erros.nome = 'Use até 80 caracteres.';

  if (descricao.length > 300) erros.descricao = 'Use até 300 caracteres.';

  if (!PADRAO_DATA.test(rascunho.data) || Number.isNaN(daChave(rascunho.data).getTime())) {
    erros.data = 'Informe uma data válida.';
  }

  if (!PADRAO_HORA.test(rascunho.hora)) erros.hora = 'Informe um horário válido, como 08:30.';

  if (!CHAVES_CATEGORIA.includes(rascunho.categoria as Categoria)) {
    erros.categoria = 'Escolha uma categoria.';
  }

  let antecedencia: number | null = null;
  if (rascunho.antecedencia !== '' && rascunho.antecedencia !== 'nenhuma') {
    const numero = Number(rascunho.antecedencia);
    const existe = ANTECEDENCIAS.some((a) => a.valor === numero);
    if (!Number.isFinite(numero) || !existe) erros.antecedencia = 'Escolha uma antecedência da lista.';
    else antecedencia = numero;
  }

  if (Object.keys(erros).length > 0) return { ok: false, erros };

  return {
    ok: true,
    dados: {
      nome,
      descricao,
      data: rascunho.data,
      hora: rascunho.hora,
      categoria: rascunho.categoria as Categoria,
      antecedencia,
    },
  };
}

/** Rascunho vazio, com a data de hoje e um horario padrao. */
export function rascunhoVazio(data: Date): Rascunho {
  return {
    nome: '',
    descricao: '',
    data: chaveData(data),
    hora: '09:00',
    categoria: 'estudo',
    antecedencia: '15',
  };
}

/** Rascunho preenchido a partir de um evento existente. */
export function rascunhoDeEvento(evento: Evento): Rascunho {
  return {
    nome: evento.nome,
    descricao: evento.descricao,
    data: evento.data,
    hora: evento.hora,
    categoria: evento.categoria,
    antecedencia: evento.antecedencia === null ? 'nenhuma' : String(evento.antecedencia),
  };
}

/** Eventos de um dia, ordenados por horario. */
export function eventosDoDia(eventos: Evento[], chave: string): Evento[] {
  return eventos.filter((e) => e.data === chave).sort((a, b) => a.hora.localeCompare(b.hora));
}

/** Eventos a partir de agora, do mais proximo ao mais distante. */
export function eventosFuturos(eventos: Evento[], agora: Date): Evento[] {
  return eventos
    .filter((e) => instanteDoEvento(e) >= agora)
    .sort((a, b) => instanteDoEvento(a).getTime() - instanteDoEvento(b).getTime());
}

/** Eventos ja passados, do mais recente ao mais antigo. */
export function eventosPassados(eventos: Evento[], agora: Date): Evento[] {
  return eventos
    .filter((e) => instanteDoEvento(e) < agora)
    .sort((a, b) => instanteDoEvento(b).getTime() - instanteDoEvento(a).getTime());
}

/** Provas (prova, simulado, vestibular) que ainda vao acontecer, do mais proximo. */
export function proximasProvas(eventos: Evento[], agora: Date): Evento[] {
  return eventosFuturos(
    eventos.filter((e) => CATEGORIAS_PROVA.includes(e.categoria)),
    agora,
  );
}

/** Rotulo legivel de quantos dias faltam para um evento. */
export function rotuloContagem(dias: number): string {
  if (dias === 0) return 'hoje';
  if (dias === 1) return 'amanhã';
  if (dias === -1) return 'ontem';
  if (dias > 0) return `em ${dias} dias`;
  return `há ${Math.abs(dias)} dias`;
}

const NOMES_MESES = [
  'janeiro', 'fevereiro', 'março', 'abril', 'maio', 'junho',
  'julho', 'agosto', 'setembro', 'outubro', 'novembro', 'dezembro',
];

/** "março de 2026" — para frases. */
export function nomeDoMes(data: Date): string {
  return `${NOMES_MESES[data.getMonth()] ?? ''} de ${data.getFullYear()}`;
}

/** "Março de 2026" — para titulos: so a primeira letra em maiuscula. */
export function tituloDoMes(data: Date): string {
  const texto = nomeDoMes(data);
  return texto.charAt(0).toUpperCase() + texto.slice(1);
}
