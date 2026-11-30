/**
 * Regra dos lembretes, pura e testavel.
 *
 * Um lembrete vence quando o instante atual cai entre `inicio - antecedencia`
 * e o horario do evento, e ainda nao foi avisado. Depois do horario do evento
 * ele nao dispara mais: avisar sobre algo ja acontecido seria ruido.
 */

import { instanteDoEvento, type Evento } from '@/lib/agenda/modelo';

/**
 * Tolerancia depois do horario. O verificador roda a cada 30 s; sem esta folga,
 * um lembrete "no horario" (antecedencia 0) cairia numa janela vazia.
 */
export const TOLERANCIA_MS = 2 * 60_000;

export function lembretesVencidos(eventos: Evento[], agora: Date): Evento[] {
  return eventos.filter((e) => {
    if (e.antecedencia === null || e.avisadoEm !== null) return false;
    const inicio = instanteDoEvento(e).getTime();
    const disparo = inicio - e.antecedencia * 60_000;
    const t = agora.getTime();
    return t >= disparo && t < inicio + TOLERANCIA_MS;
  });
}

/** Texto curto do aviso para um evento. */
export function textoDoAviso(evento: Evento): string {
  return `${evento.nome} ${frasePrazo(evento.antecedencia ?? 0)}, às ${evento.hora}.`;
}

function frasePrazo(minutos: number): string {
  if (minutos === 0) return 'começa agora';
  if (minutos >= 1440) return `começa em ${minutos / 1440} ${minutos / 1440 === 1 ? 'dia' : 'dias'}`;
  if (minutos >= 60) return `começa em ${minutos / 60} ${minutos / 60 === 1 ? 'hora' : 'horas'}`;
  return `começa em ${minutos} minutos`;
}
