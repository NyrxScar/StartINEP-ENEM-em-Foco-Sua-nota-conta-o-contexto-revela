/**
 * Avisos de lembretes vencidos, exibidos sobre qualquer pagina enquanto o
 * StartINEP estiver aberto. Montado uma vez, no layout.
 */

import { X } from 'lucide-react';

import { repositorioAgenda } from '@/lib/agenda/instancia';
import { useLembretes } from '@/lib/agenda/useAgenda';

export default function AvisosLembrete() {
  const { avisos, descartar } = useLembretes(repositorioAgenda);
  if (avisos.length === 0) return null;

  return (
    <div className="pointer-events-none fixed inset-x-3 bottom-3 z-50 flex flex-col items-end gap-2 sm:inset-x-auto sm:right-5 sm:bottom-5 sm:w-96" role="status" aria-live="polite">
      {avisos.map((aviso) => (
        <div
          key={aviso.id}
          className="destaque-aviso pointer-events-auto flex w-full items-start gap-3 rounded-[var(--radius-cartao)] border border-voce/25 bg-surface p-4 shadow-[var(--shadow-elevado)]"
        >
          <span aria-hidden="true" className="mt-1.5 size-2.5 shrink-0 rounded-full bg-você" />
          <p className="min-w-0 flex-1 text-sm text-ink">
            <strong className="block text-[12px] font-semibold uppercase tracking-wide text-você">Lembrete</strong>
            {aviso.texto}
          </p>
          <button
            type="button"
            onClick={() => descartar(aviso.id)}
            aria-label="Dispensar aviso"
            className="-m-1 rounded-full p-1 text-ink-60 transition-colors hover:bg-paper hover:text-ink"
          >
            <X size={15} aria-hidden="true" />
          </button>
        </div>
      ))}
    </div>
  );
}
