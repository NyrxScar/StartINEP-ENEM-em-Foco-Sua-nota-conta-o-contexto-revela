/**
 * Classes Tailwind por categoria. Ficam escritas por extenso para que o
 * Tailwind encontre cada uma no build.
 */

import type { Categoria } from '@/lib/agenda/modelo';

const PONTOS: Record<Categoria, string> = {
  prova: 'bg-voce',
  simulado: 'bg-serie-2',
  vestibular: 'bg-serie-3',
  inscricao: 'bg-coorte',
  resultado: 'bg-serie-4',
  estudo: 'bg-ink-80',
  outro: 'bg-ink-40',
};

const CARTOES: Record<Categoria, string> = {
  prova: 'border-você bg-você-fraco',
  simulado: 'border-serie-2 bg-serie-2-fraco',
  vestibular: 'border-serie-3 bg-serie-3-fraco',
  inscricao: 'border-coorte bg-coorte-fraco',
  resultado: 'border-serie-4 bg-serie-4-fraco',
  estudo: 'border-ink-80 bg-line/50',
  outro: 'border-ink-40 bg-paper',
};

export const pontoCategoria = (c: Categoria) => PONTOS[c];
export const cartaoCategoria = (c: Categoria) => CARTOES[c];
