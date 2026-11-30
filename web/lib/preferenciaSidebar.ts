/**
 * Preferencia de largura da barra lateral (expandida ou recolhida), guardada no
 * navegador. Sem preferencia salva, recolhe em telas menores que 1280 px, onde
 * o espaco para o conteudo ficaria apertado.
 */

import { useCallback, useState } from 'react';

const CHAVE = 'startinep.sidebar.recolhida';

function lerPreferencia(): boolean {
  try {
    const valor = localStorage.getItem(CHAVE);
    if (valor === '1') return true;
    if (valor === '0') return false;
  } catch {
    // Armazenamento bloqueado: usa o padrao por largura de tela.
  }
  return typeof window !== 'undefined' && window.innerWidth < 1280;
}

export function usePreferenciaSidebar(): [boolean, () => void] {
  const [recolhida, definir] = useState(lerPreferencia);

  const alternar = useCallback(() => {
    definir((atual) => {
      const proximo = !atual;
      try {
        localStorage.setItem(CHAVE, proximo ? '1' : '0');
      } catch {
        // Sem persistencia: a escolha vale so para esta sessao.
      }
      return proximo;
    });
  }, []);

  return [recolhida, alternar];
}
