/**
 * `BarraLateral` — navegacao principal, em dois estados no desktop.
 *
 * - Expandida (17 rem): icone, nome e descricao de cada secao.
 * - Recolhida (5 rem, so em telas largas): so o icone, centralizado, com um
 *   tooltip com o nome da secao ao passar o mouse ou focar.
 *
 * Em telas menores vira gaveta, sempre expandida, aberta por botao.
 * A largura anima com `grid-template-columns` no texto, para que nada seja
 * cortado durante a transicao: o rotulo recolhe por inteiro e so depois some.
 */

import { ChevronsLeft, ChevronsRight, X } from 'lucide-react';
import { NavLink } from 'react-router-dom';

import { NAVEGACAO } from '@/components/layout/navegacao';
import type { Saude } from '@/lib/tipos';

export interface BarraLateralProps {
  /** Gaveta aberta em telas pequenas. */
  aberta: boolean;
  aoFechar: () => void;
  /** Estado recolhido no desktop. */
  recolhida: boolean;
  aoAlternarRecolhida: () => void;
  saude: Saude | null;
  saudeIndisponivel: boolean;
}

function EstadoServico({ saude, indisponivel, recolhida }: { saude: Saude | null; indisponivel: boolean; recolhida: boolean }) {
  const { cor, texto, detalhe } = indisponivel
    ? { cor: 'bg-[#d16a6a]', texto: 'API inacessível', detalhe: 'Verifique VITE_API_URL.' }
    : saude === null
      ? { cor: 'bg-ink-40', texto: 'Verificando serviço', detalhe: '' }
      : saude.status === 'ok'
        ? {
            cor: 'bg-[#4fb3a1]',
            texto: 'Serviço operacional',
            detalhe:
              saude.edicoes.length > 0
                ? `${saude.edicoes.length} ${saude.edicoes.length === 1 ? 'edição carregada' : 'edições carregadas'}`
                : 'Nenhuma edição carregada',
          }
        : { cor: 'bg-[#e0a458]', texto: 'Serviço degradado', detalhe: 'Base de dados inacessível.' };

  return (
    <>
      {recolhida && (
        <div className="hidden justify-center border-t border-line py-3 lg:flex" title={`${texto}. ${detalhe}`}>
          <span aria-hidden="true" className={`size-2.5 rounded-full ${cor}`} />
          <span className="sr-only">
            {texto}. {detalhe}
          </span>
        </div>
      )}
      <div className={`border-t border-line px-5 py-3 ${recolhida ? 'lg:hidden' : ''}`}>
        <p className="flex items-center gap-2 text-[13px] font-medium text-ink-80">
          <span aria-hidden="true" className={`size-2 rounded-full ${cor}`} />
          {texto}
        </p>
        {detalhe !== '' && <p className="mt-0.5 pl-4 text-xs text-ink-60">{detalhe}</p>}
      </div>
    </>
  );
}

export default function BarraLateral({ aberta, aoFechar, recolhida, aoAlternarRecolhida, saude, saudeIndisponivel }: BarraLateralProps) {
  return (
    <>
      {aberta && (
        <button type="button" aria-label="Fechar navegação" onClick={aoFechar} className="fixed inset-0 z-30 bg-ink/40 backdrop-blur-[1px] lg:hidden" />
      )}

      <nav
        aria-label="Seções do painel"
        data-recolhida={recolhida}
        className={`fixed inset-y-0 left-0 z-40 flex w-[17rem] flex-col border-r border-line bg-paper text-ink-60 transition-[transform,width] duration-300 ease-out lg:sticky lg:top-0 lg:z-10 lg:h-[calc(100dvh-2rem)] lg:translate-x-0 lg:self-start ${
          aberta ? 'translate-x-0' : '-translate-x-full'
        } ${recolhida ? 'lg:w-[5rem]' : 'lg:w-[17rem]'}`}
      >
        <div className={`flex items-center gap-2 px-4 pt-5 pb-4 ${recolhida ? 'lg:flex-col lg:px-2' : 'justify-between'}`}>
          <p className={`flex min-w-0 items-center gap-2 font-display text-[18px] font-semibold tracking-tight text-ink ${recolhida ? 'lg:justify-center' : ''}`}>
            <span aria-hidden="true" className="inline-block size-2.5 shrink-0 rounded-full bg-você" />
            <span className={`${recolhida ? 'lg:sr-only' : ''} truncate`}>StartINEP</span>
          </p>

          <button
            type="button"
            onClick={aoFechar}
            aria-label="Fechar navegação"
            className="rounded-full p-1.5 text-ink-60 transition-colors hover:bg-line hover:text-ink lg:hidden"
          >
            <X size={18} aria-hidden="true" />
          </button>

          <button
            type="button"
            onClick={aoAlternarRecolhida}
            aria-expanded={!recolhida}
            aria-label={recolhida ? 'Expandir barra lateral' : 'Recolher barra lateral'}
            title={recolhida ? 'Expandir menu' : 'Recolher menu'}
            className="hidden size-8 shrink-0 place-items-center rounded-full border border-line-forte bg-surface text-ink-80 transition-colors hover:bg-line/60 lg:grid"
          >
            {recolhida ? <ChevronsRight size={16} aria-hidden="true" /> : <ChevronsLeft size={16} aria-hidden="true" />}
          </button>
        </div>

        <ul className={`flex-1 space-y-1 px-3 ${recolhida ? 'lg:overflow-visible' : 'overflow-y-auto overflow-x-hidden'}`}>
          {NAVEGACAO.map(({ para, rotulo, descricao, icone: Icone }) => (
            <li key={para} className="relative">
              <NavLink
                to={para}
                end={para === '/'}
                onClick={aoFechar}
                className={({ isActive }) =>
                  `group relative flex items-center gap-3 rounded-[14px] py-2 pr-3 pl-2 text-sm transition-colors duration-200 focus-visible:outline-offset-0 ${
                    isActive ? 'bg-ink text-surface' : 'hover:bg-line/60 hover:text-ink'
                  } ${recolhida ? 'lg:justify-center lg:gap-0 lg:px-0' : ''}`
                }
              >
                <span className="grid size-9 shrink-0 place-items-center">
                  <Icone size={19} strokeWidth={1.75} aria-hidden="true" />
                </span>
                <span
                  className={`grid min-w-0 flex-1 overflow-hidden transition-[grid-template-columns,max-height,opacity] duration-300 ease-out grid-cols-[1fr] max-h-40 opacity-100 ${
                    recolhida ? 'lg:grid-cols-[0fr] lg:max-h-0 lg:opacity-0' : ''
                  }`}
                >
                  <span className="min-w-0 overflow-hidden">
                    <span className="block font-medium">{rotulo}</span>
                    <span className="mt-0.5 block text-xs leading-snug opacity-70">{descricao}</span>
                  </span>
                </span>
                {recolhida && (
                  <span
                    aria-hidden="true"
                    className="pointer-events-none absolute top-1/2 left-full z-50 ml-3 hidden -translate-y-1/2 items-center whitespace-nowrap rounded-[10px] bg-ink px-3 py-1.5 text-xs font-medium text-surface opacity-0 shadow-[var(--shadow-elevado)] transition-opacity duration-150 lg:flex group-hover:opacity-100 group-focus-visible:opacity-100"
                  >
                    {rotulo}
                  </span>
                )}
              </NavLink>

            </li>
          ))}
        </ul>

        <EstadoServico saude={saude} indisponivel={saudeIndisponivel} recolhida={recolhida} />
      </nav>
    </>
  );
}
