/**
 * `Layout` — casca da aplicacao: barra lateral, cabecalho, conteudo e rodape.
 *
 * Estrutura: uma moldura creme com a barra lateral a esquerda e uma coluna
 * principal (cabecalho discreto, conteudo, rodape). A coluna ocupa a altura da
 * tela, entao em paginas curtas o rodape fica no fim sem posicionamento fixo,
 * e em paginas longas ele vem depois do conteudo, com rolagem natural.
 *
 * Foco e rolagem ao trocar de rota: o foco vai para o conteudo e a pagina volta
 * ao topo. Na carga inicial nada disso acontece (ver o comentario da guarda).
 */

import { useEffect, useRef, useState } from 'react';
import { Outlet, useLocation } from 'react-router-dom';

import AvisosLembrete from '@/components/agenda/AvisosLembrete';
import BarraLateral from '@/components/layout/BarraLateral';
import Cabecalho from '@/components/layout/Cabecalho';
import Rodape from '@/components/layout/Rodape';
import { verificarSaude } from '@/lib/api';
import { usePreferenciaSidebar } from '@/lib/preferenciaSidebar';
import type { Saude } from '@/lib/tipos';

export default function Layout() {
  const [menuAberto, setMenuAberto] = useState(false);
  const [recolhida, alternarRecolhida] = usePreferenciaSidebar();
  const [saude, setSaude] = useState<Saude | null>(null);
  const [saudeIndisponivel, setSaudeIndisponivel] = useState(false);
  const { pathname } = useLocation();
  const principalRef = useRef<HTMLElement>(null);

  useEffect(() => {
    const controlador = new AbortController();
    verificarSaude({ signal: controlador.signal })
      .then((resposta) => {
        setSaude(resposta);
        setSaudeIndisponivel(false);
      })
      .catch(() => {
        if (!controlador.signal.aborted) {
          setSaude(null);
          setSaudeIndisponivel(true);
        }
      });
    return () => controlador.abort();
  }, []);

  // Compara a rota anterior (e nao um sinalizador de primeira montagem), para
  // ser idempotente no modo estrito do React em desenvolvimento.
  const rotaAnterior = useRef(pathname);
  useEffect(() => {
    if (rotaAnterior.current === pathname) return;
    rotaAnterior.current = pathname;
    setMenuAberto(false);
    window.scrollTo({ top: 0 });
    principalRef.current?.focus({ preventScroll: true });
  }, [pathname]);

  return (
    <div className="min-h-dvh bg-paper p-3 lg:p-4">
      <div className="flex min-h-[calc(100dvh-1.5rem)] overflow-clip rounded-[28px] bg-surface shadow-[var(--shadow-cartao)] lg:min-h-[calc(100dvh-2rem)]">
        <a
          href="#conteudo"
          className="sr-only focus:not-sr-only focus:fixed focus:top-4 focus:left-4 focus:z-50 focus:rounded-[var(--radius-controle)] focus:bg-ink focus:px-4 focus:py-2 focus:text-sm focus:text-paper"
        >
          Pular para o conteúdo
        </a>

        <BarraLateral
          aberta={menuAberto}
          aoFechar={() => setMenuAberto(false)}
          recolhida={recolhida}
          aoAlternarRecolhida={alternarRecolhida}
          saude={saude}
          saudeIndisponivel={saudeIndisponivel}
        />

        <div className="flex min-w-0 flex-1 flex-col">
          <Cabecalho aoAbrirMenu={() => setMenuAberto(true)} />

          <main id="conteudo" ref={principalRef} tabIndex={-1} className="flex flex-1 flex-col outline-none">
            <div className="mx-auto w-full max-w-[1320px] flex-1 px-4 py-6 sm:px-7 sm:py-8">
              <div key={pathname} className="entrar-secao">
                <Outlet context={{ saude }} />
              </div>
            </div>
          </main>

          <Rodape />
        </div>
        <AvisosLembrete />
      </div>
    </div>
  );
}
