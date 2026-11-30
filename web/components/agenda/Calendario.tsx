/**
 * Calendario da agenda: visoes mensal, semanal e em lista.
 *
 * Os dias com eventos mostram ate tres pontos coloridos por categoria. A cor
 * nunca aparece sozinha: cada evento tambem traz o rotulo da categoria no texto.
 */

import { ChevronLeft, ChevronRight } from 'lucide-react';

import { cartaoCategoria, pontoCategoria } from '@/components/agenda/categorias';
import {
  tituloDoMes,
  CATEGORIAS,
  chaveData,
  daChave,
  diasDaSemana,
  eventosDoDia,
  eventosFuturos,
  eventosPassados,
  gradeDoMes,
  instanteDoEvento,
  nomeDoMes,
  rotuloContagem,
  diasEntre,
  type Evento,
} from '@/lib/agenda/modelo';

export type Visao = 'mes' | 'semana' | 'lista';
export type FiltroLista = 'proximos' | 'passados' | 'todos';

const DIAS_SEMANA = ['Seg', 'Ter', 'Qua', 'Qui', 'Sex', 'Sáb', 'Dom'];
const DIAS_SEMANA_LONGO = ['segunda', 'terça', 'quarta', 'quinta', 'sexta', 'sábado', 'domingo'];

export interface CalendarioProps {
  eventos: Evento[];
  hoje: Date;
  /** Primeiro dia do mes exibido. */
  mes: Date;
  selecionada: string;
  visao: Visao;
  filtroLista: FiltroLista;
  onSelecionar: (chave: string) => void;
  onMudarMes: (delta: number) => void;
  onVisao: (visao: Visao) => void;
  onFiltroLista: (filtro: FiltroLista) => void;
  onAbrir: (evento: Evento) => void;
}

export default function Calendario(props: CalendarioProps) {
  const { mes, visao } = props;
  const chaveMes = `${mes.getFullYear()}-${mes.getMonth()}`;

  return (
    <section aria-labelledby="calendario-titulo" className="rounded-[var(--radius-cartao)] border border-line bg-surface p-5 shadow-[var(--shadow-cartao)]">
      <header className="mb-5 flex flex-wrap items-center justify-between gap-3">
        <div className="flex items-center gap-2">
          {visao !== 'lista' && (
            <>
              <button
                type="button"
                onClick={() => props.onMudarMes(-1)}
                aria-label={visao === 'mes' ? 'Mês anterior' : 'Semana anterior'}
                className="grid size-9 place-items-center rounded-full border border-line-forte text-ink-80 transition-colors hover:bg-paper"
              >
                <ChevronLeft size={16} aria-hidden="true" />
              </button>
              <button
                type="button"
                onClick={() => props.onMudarMes(1)}
                aria-label={visao === 'mes' ? 'Próximo mês' : 'Próxima semana'}
                className="grid size-9 place-items-center rounded-full border border-line-forte text-ink-80 transition-colors hover:bg-paper"
              >
                <ChevronRight size={16} aria-hidden="true" />
              </button>
            </>
          )}
          <h2 id="calendario-titulo" aria-live="polite" className="ml-2 text-[20px] text-ink">
            {visao === 'lista' ? 'Compromissos' : tituloDoMes(mes)}
          </h2>
        </div>

        <div role="tablist" aria-label="Visão do calendário" className="flex rounded-full border border-line-forte bg-paper p-1">
          {(['mes', 'semana', 'lista'] as Visao[]).map((v) => (
            <button
              key={v}
              type="button"
              role="tab"
              aria-selected={visao === v}
              onClick={() => props.onVisao(v)}
              className={`rounded-full px-4 py-1.5 text-[13px] font-medium transition-colors ${
                visao === v ? 'bg-ink text-surface' : 'text-ink-60 hover:text-ink'
              }`}
            >
              {v === 'mes' ? 'Mês' : v === 'semana' ? 'Semana' : 'Lista'}
            </button>
          ))}
        </div>
      </header>

      {visao === 'mes' && (
        <div key={chaveMes} className="transicao-mes">
          <GradeMensal {...props} />
        </div>
      )}
      {visao === 'semana' && (
        <div key={chaveData(diasDaSemana(props.selecionada ? daChave(props.selecionada) : props.hoje)[0] ?? props.hoje)} className="transicao-mes">
          <VisaoSemana {...props} />
        </div>
      )}
      {visao === 'lista' && <VisaoLista {...props} />}
    </section>
  );
}

function GradeMensal({ eventos, hoje, mes, selecionada, onSelecionar, onAbrir }: CalendarioProps) {
  const dias = gradeDoMes(mes.getFullYear(), mes.getMonth());
  const hojeChave = chaveData(hoje);

  return (
    <div>
      <div role="row" className="mb-2 grid grid-cols-7 gap-1 text-center text-[11px] font-semibold uppercase tracking-wide text-ink-60">
        {DIAS_SEMANA.map((d) => (
          <span key={d}>{d}</span>
        ))}
      </div>

      <div role="grid" aria-label={nomeDoMes(mes)} className="grid grid-cols-7 gap-1">
        {dias.map((dia) => {
          const chave = chaveData(dia);
          const doMes = dia.getMonth() === mes.getMonth();
          const doDia = eventosDoDia(eventos, chave);
          const ehHoje = chave === hojeChave;
          const selecionado = chave === selecionada;
          return (
            <button
              key={chave}
              type="button"
              role="gridcell"
              aria-selected={selecionado}
              aria-current={ehHoje ? 'date' : undefined}
              aria-label={`${dia.getDate()} de ${nomeDoMes(dia)}${ehHoje ? ', hoje' : ''}${
                doDia.length > 0 ? `, ${doDia.length} compromisso${doDia.length > 1 ? 's' : ''}` : ''
              }`}
              onClick={() => onSelecionar(chave)}
              className={`selecao-pulso relative flex min-h-[64px] flex-col items-start gap-1 rounded-[14px] p-1.5 text-left text-[13px] transition-colors sm:min-h-[84px] sm:p-2 ${
                selecionado
                  ? 'bg-ink text-surface'
                  : doDia.length > 0
                    ? 'bg-paper hover:bg-line/70'
                    : 'hover:bg-paper'
              } ${doMes ? '' : 'opacity-40'} ${ehHoje && !selecionado ? 'ring-2 ring-você ring-inset' : ''}`}
            >
              <span className={`font-semibold ${ehHoje && !selecionado ? 'text-voce' : ''}`}>{dia.getDate()}</span>
              <span className="mt-auto flex flex-wrap gap-1">
                {doDia.slice(0, 3).map((e) => (
                  <span
                    key={e.id}
                    aria-hidden="true"
                    className={`size-1.5 rounded-full ${selecionado ? 'bg-surface' : pontoCategoria(e.categoria)}`}
                  />
                ))}
                {doDia.length > 3 && (
                  <span aria-hidden="true" className={`text-[10px] ${selecionado ? 'text-surface' : 'text-ink-60'}`}>+{doDia.length - 3}</span>
                )}
              </span>
            </button>
          );
        })}
      </div>

      <ListaDoDia eventos={eventos} chave={selecionada} hoje={hoje} onAbrir={onAbrir} />
    </div>
  );
}

function ListaDoDia({ eventos, chave, hoje, onAbrir }: { eventos: Evento[]; chave: string; hoje: Date; onAbrir: (e: Evento) => void }) {
  const doDia = eventosDoDia(eventos, chave);
  const data = daChave(chave);
  return (
    <div className="mt-5 border-t border-line pt-4">
      <p className="mb-3 text-[13px] font-semibold text-ink-80">
        <span className="capitalize">{DIAS_SEMANA_LONGO[(data.getDay() + 6) % 7]}</span>, {data.getDate()} de {nomeDoMes(data)}
      </p>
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
    </div>
  );
}

function VisaoSemana({ eventos, hoje, selecionada, onSelecionar, onAbrir }: CalendarioProps) {
  const dias = diasDaSemana(daChave(selecionada));
  const hojeChave = chaveData(hoje);
  return (
    <div className="grid gap-3 md:grid-cols-7">
      {dias.map((dia) => {
        const chave = chaveData(dia);
        const doDia = eventosDoDia(eventos, chave);
        const selecionado = chave === selecionada;
        return (
          <div key={chave} className={`rounded-[14px] border p-2.5 ${selecionado ? 'border-ink bg-paper' : 'border-line bg-surface'}`}>
            <button
              type="button"
              onClick={() => onSelecionar(chave)}
              aria-pressed={selecionado}
              className="mb-2 flex w-full items-baseline justify-between text-left"
            >
              <span className="text-[12px] capitalize text-ink-60">{DIAS_SEMANA[(dia.getDay() + 6) % 7]}</span>
              <span className={`text-[18px] font-semibold ${chave === hojeChave ? 'text-voce' : 'text-ink'}`}>{dia.getDate()}</span>
            </button>
            {doDia.length === 0 ? (
              <p className="text-xs text-ink-40">—</p>
            ) : (
              <ul className="space-y-1.5">
                {doDia.map((e) => (
                  <li key={e.id}>
                    <button
                      type="button"
                      onClick={() => onAbrir(e)}
                      className={`${cartaoCategoria(e.categoria)} w-full rounded-[10px] border-l-[3px] px-2 py-1.5 text-left text-[12px] transition-transform hover:-translate-y-0.5`}
                    >
                      <span className="block font-semibold tabular-nums">{e.hora}</span>
                      <span className="block truncate">{e.nome}</span>
                    </button>
                  </li>
                ))}
              </ul>
            )}
          </div>
        );
      })}
    </div>
  );
}

function VisaoLista({ eventos, hoje, filtroLista, onFiltroLista, onAbrir }: CalendarioProps) {
  const agora = new Date();
  const lista =
    filtroLista === 'proximos'
      ? eventosFuturos(eventos, agora)
      : filtroLista === 'passados'
        ? eventosPassados(eventos, agora)
        : [...eventos].sort((a, b) => instanteDoEvento(a).getTime() - instanteDoEvento(b).getTime());

  const grupos = new Map<string, Evento[]>();
  for (const e of lista) grupos.set(e.data, [...(grupos.get(e.data) ?? []), e]);

  return (
    <div>
      <div role="radiogroup" aria-label="Filtrar compromissos" className="mb-4 flex flex-wrap gap-2">
        {([
          ['proximos', 'Próximos'],
          ['passados', 'Passados'],
          ['todos', 'Todos'],
        ] as [FiltroLista, string][]).map(([valor, rotulo]) => (
          <button
            key={valor}
            type="button"
            role="radio"
            aria-checked={filtroLista === valor}
            onClick={() => onFiltroLista(valor)}
            className={`rounded-full border px-4 py-1.5 text-[13px] font-medium transition-colors ${
              filtroLista === valor ? 'border-ink bg-ink text-surface' : 'border-line-forte text-ink-80 hover:bg-paper'
            }`}
          >
            {rotulo}
          </button>
        ))}
      </div>

      {grupos.size === 0 ? (
        <p className="rounded-[14px] border border-dashed border-line-forte px-5 py-8 text-center text-sm text-ink-60">
          {filtroLista === 'passados' ? 'Nenhum compromisso passado.' : 'Nenhum compromisso por enquanto. Adicione um lembrete.'}
        </p>
      ) : (
        <div className="space-y-5">
          {[...grupos.entries()].map(([data, itens]) => (
            <section key={data} aria-label={`Compromissos de ${daChave(data).getDate()} de ${nomeDoMes(daChave(data))}`}>
              <h3 className="mb-2 text-[13px] font-semibold text-ink-80">
                {daChave(data).getDate()} de {nomeDoMes(daChave(data))}
              </h3>
              <ul className="space-y-2">
                {itens.map((e, i) => (
                  <li key={e.id} className="entrar-item" style={{ animationDelay: `${i * 50}ms` }}>
                    <CartaoEvento evento={e} hoje={hoje} onAbrir={onAbrir} />
                  </li>
                ))}
              </ul>
            </section>
          ))}
        </div>
      )}
    </div>
  );
}

/** Cartao de um compromisso: categoria, nome, horario e contagem de dias. */
export function CartaoEvento({ evento, hoje, onAbrir }: { evento: Evento; hoje: Date; onAbrir: (e: Evento) => void }) {
  const dias = diasEntre(hoje, daChave(evento.data));
  const proximaProva = dias >= 0 && dias <= 7 && (evento.categoria === 'prova' || evento.categoria === 'simulado' || evento.categoria === 'vestibular');
  return (
    <button
      type="button"
      onClick={() => onAbrir(evento)}
      className={`${cartaoCategoria(evento.categoria)} group flex w-full items-center gap-3 rounded-[14px] border-l-[4px] px-4 py-3 text-left transition-transform hover:-translate-y-0.5 ${proximaProva ? 'destaque-proximo' : ''}`}
    >
      <span className="min-w-0 flex-1">
        <span className="block text-[11px] font-semibold uppercase tracking-wide text-ink-60">
          {CATEGORIAS[evento.categoria].rotulo} · {evento.hora}
        </span>
        <span className="block truncate text-[15px] font-semibold text-ink">{evento.nome}</span>
      </span>
      <span className="shrink-0 rounded-full bg-surface px-2.5 py-1 text-[12px] font-medium text-ink-80">
        {rotuloContagem(dias)}
      </span>
    </button>
  );
}
