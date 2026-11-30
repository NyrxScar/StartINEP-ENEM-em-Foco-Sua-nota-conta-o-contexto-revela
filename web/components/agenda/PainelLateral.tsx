/**
 * Painel complementar ao calendario: dia selecionado, proximas provas com a
 * contagem de dias, proximos compromissos, legenda das categorias e o estado
 * das notificacoes do navegador.
 */

import { Bell, BellOff, CalendarPlus } from 'lucide-react';

import { CartaoEvento } from '@/components/agenda/Calendario';
import { pontoCategoria } from '@/components/agenda/categorias';
import Botao from '@/components/ui/Botao';
import { CATEGORIAS, CHAVES_CATEGORIA, daChave, diasEntre, eventosDoDia, eventosFuturos, nomeDoMes, proximasProvas, rotuloContagem, type Evento } from '@/lib/agenda/modelo';

export interface PainelLateralProps {
  eventos: Evento[];
  hoje: Date;
  selecionada: string;
  permissao: NotificationPermission | 'indisponivel';
  onAbrir: (evento: Evento) => void;
  onNovo: () => void;
  onPedirPermissao: () => void;
}

export default function PainelLateral({ eventos, hoje, selecionada, permissao, onAbrir, onNovo, onPedirPermissao }: PainelLateralProps) {
  const agora = new Date();
  const doDia = eventosDoDia(eventos, selecionada);
  const provas = proximasProvas(eventos, agora).slice(0, 3);
  const futuros = eventosFuturos(eventos, agora).slice(0, 4);
  const dataSelecionada = daChave(selecionada);

  return (
    <aside aria-label="Painel de compromissos" className="space-y-5">
      <section aria-labelledby="painel-dia" className="rounded-[var(--radius-cartao)] border border-line bg-surface p-5 shadow-[var(--shadow-cartao)]">
        <div className="mb-3 flex items-start justify-between gap-2">
          <div>
            <h2 id="painel-dia" className="text-[17px] text-ink">Neste dia</h2>
            <p className="text-xs text-ink-60">{dataSelecionada.getDate()} de {nomeDoMes(dataSelecionada)}</p>
          </div>
          <button type="button" onClick={onNovo} aria-label="Adicionar lembrete neste dia" className="grid size-9 place-items-center rounded-full bg-voce text-surface transition-transform hover:scale-105">
            <CalendarPlus size={16} aria-hidden="true" />
          </button>
        </div>
        {doDia.length === 0 ? (
          <p className="text-sm text-ink-60">Nenhum compromisso neste dia.</p>
        ) : (
          <ul className="space-y-2">
            {doDia.map((e, i) => (
              <li key={e.id} className="entrar-item" style={{ animationDelay: `${i * 60}ms` }}>
                <CartaoEvento evento={e} hoje={hoje} onAbrir={onAbrir} />
              </li>
            ))}
          </ul>
        )}
      </section>

      <section aria-labelledby="painel-provas" className="rounded-[var(--radius-cartao)] bg-você-fraco p-5">
        <h2 id="painel-provas" className="mb-3 text-[17px] text-ink">Próximas provas</h2>
        {provas.length === 0 ? (
          <p className="text-sm text-ink-80">Nenhuma prova, simulado ou vestibular marcado.</p>
        ) : (
          <ul className="space-y-2">
            {provas.map((e, i) => {
              const dias = diasEntre(hoje, daChave(e.data));
              const perto = dias <= 7;
              return (
                <li key={e.id}>
                  <button
                    type="button"
                    onClick={() => onAbrir(e)}
                    className={`flex w-full items-center gap-3 rounded-[14px] bg-surface px-4 py-3 text-left transition-transform hover:-translate-y-0.5 ${perto ? 'destaque-proximo' : ''} entrar-item`}
                    style={{ animationDelay: `${i * 70}ms` }}
                  >
                    <span className="shrink-0 text-center">
                      <span className={`block font-display text-[26px] leading-none ${perto ? 'text-voce' : 'text-ink'} tabular-nums`}>{Math.max(dias, 0)}</span>
                      <span className="text-[10px] font-semibold uppercase text-ink-60">{dias === 1 ? 'dia' : 'dias'}</span>
                    </span>
                    <span className="min-w-0">
                      <span className="block truncate font-semibold text-ink">{e.nome}</span>
                      <span className="block text-xs text-ink-60">{CATEGORIAS[e.categoria].rotulo} · {rotuloContagem(dias)}</span>
                    </span>
                  </button>
                </li>
              );
            })}
          </ul>
        )}
      </section>

      <section aria-labelledby="painel-proximos" className="rounded-[var(--radius-cartao)] border border-line bg-surface p-5">
        <h2 id="painel-proximos" className="mb-3 text-[17px] text-ink">Próximos compromissos</h2>
        {futuros.length === 0 ? (
          <p className="text-sm text-ink-60">Nada marcado para os próximos dias.</p>
        ) : (
          <ul className="divide-y divide-line">
            {futuros.map((e) => (
              <li key={e.id}>
                <button type="button" onClick={() => onAbrir(e)} className="flex w-full items-center gap-3 py-2.5 text-left transition-colors hover:text-voce">
                  <span className={`size-2.5 shrink-0 rounded-full ${pontoCategoria(e.categoria)}`} aria-hidden="true" />
                  <span className="min-w-0 flex-1">
                    <span className="block truncate text-sm font-medium text-ink">{e.nome}</span>
                    <span className="block text-xs text-ink-60 tabular-nums">{daChave(e.data).getDate()} de {nomeDoMes(daChave(e.data))} · {e.hora}</span>
                  </span>
                  <span className="shrink-0 text-[12px] text-ink-60">{rotuloContagem(diasEntre(hoje, daChave(e.data)))}</span>
                </button>
              </li>
            ))}
          </ul>
        )}
      </section>

      <section aria-labelledby="painel-categorias" className="rounded-[var(--radius-cartao)] border border-line bg-surface p-5">
        <h2 id="painel-categorias" className="mb-3 text-[15px] text-ink">Categorias</h2>
        <ul className="flex flex-wrap gap-2">
          {CHAVES_CATEGORIA.map((c) => (
            <li key={c} className="inline-flex items-center gap-1.5 rounded-full border border-line px-2.5 py-1 text-xs text-ink-80">
              <span className={`size-2 rounded-full ${pontoCategoria(c)}`} aria-hidden="true" />
              {CATEGORIAS[c].rotulo}
            </li>
          ))}
        </ul>
      </section>

      <section aria-labelledby="painel-avisos" className="rounded-[var(--radius-cartao)] border border-line bg-paper p-5 text-sm">
        <h2 id="painel-avisos" className="mb-2 flex items-center gap-2 text-[15px] text-ink">
          {permissao === 'granted' ? <Bell size={15} aria-hidden="true" /> : <BellOff size={15} aria-hidden="true" />}
          Notificações
        </h2>
        {permissao === 'granted' && <p className="text-ink-80">Ativadas neste navegador. Você recebe um aviso no horário combinado enquanto a página estiver aberta.</p>}
        {permissao === 'default' && (
          <>
            <p className="mb-3 text-ink-80">Autorize para receber avisos do navegador enquanto a página estiver aberta.</p>
            <Botao variante="secundario" onClick={onPedirPermissao}>Ativar notificações</Botao>
          </>
        )}
        {permissao === 'denied' && <p className="text-ink-80">Bloqueadas pelo navegador. Os avisos continuam aparecendo dentro da plataforma.</p>}
        {permissao === 'indisponivel' && <p className="text-ink-80">Este navegador não oferece notificações. Os avisos aparecem dentro da plataforma.</p>}
        <p className="mt-3 border-t border-line pt-3 text-xs text-ink-60">
          Os compromissos ficam guardados neste navegador e neste dispositivo. Eles não são enviados para nenhuma conta.
        </p>
      </section>
    </aside>
  );
}
