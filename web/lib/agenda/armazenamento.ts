/**
 * Armazenamento da agenda.
 *
 * Hoje os eventos vivem no `localStorage` do navegador: ficam neste navegador e
 * neste dispositivo, sem conta de usuario. A interface `RepositorioEventos` e o
 * unico ponto de contato com a persistencia; uma futura integracao com backend
 * troca a implementacao por uma que chame a API, sem tocar em telas ou regras.
 */

import { CHAVES_CATEGORIA, type Evento } from '@/lib/agenda/modelo';

export const CHAVE_ARMAZENAMENTO = 'startinep.agenda.v1';

export interface RepositorioEventos {
  listar(): Evento[];
  salvarTodos(eventos: Evento[]): void;
}

/** Garante a forma do dado lido; registros corrompidos sao descartados. */
export function ehEvento(valor: unknown): valor is Evento {
  if (typeof valor !== 'object' || valor === null) return false;
  const e = valor as Record<string, unknown>;
  return (
    typeof e.id === 'string' &&
    typeof e.nome === 'string' &&
    typeof e.descricao === 'string' &&
    typeof e.data === 'string' &&
    /^\d{4}-\d{2}-\d{2}$/.test(e.data) &&
    typeof e.hora === 'string' &&
    /^\d{2}:\d{2}$/.test(e.hora) &&
    typeof e.categoria === 'string' &&
    CHAVES_CATEGORIA.includes(e.categoria as Evento['categoria']) &&
    (e.antecedencia === null || typeof e.antecedencia === 'number') &&
    typeof e.criadoEm === 'string' &&
    (e.avisadoEm === null || typeof e.avisadoEm === 'string')
  );
}

/** Repositorio sobre um `Storage` (por padrao o `localStorage`). Nunca lanca. */
export function criarRepositorioLocal(
  storage: Pick<Storage, 'getItem' | 'setItem'> | null = typeof localStorage === 'undefined'
    ? null
    : localStorage,
): RepositorioEventos {
  return {
    listar() {
      if (storage === null) return [];
      try {
        const bruto = storage.getItem(CHAVE_ARMAZENAMENTO);
        if (bruto === null) return [];
        const dados: unknown = JSON.parse(bruto);
        return Array.isArray(dados) ? dados.filter(ehEvento) : [];
      } catch {
        // JSON invalido ou armazenamento bloqueado (modo privado): a agenda
        // comeca vazia em vez de quebrar a pagina.
        return [];
      }
    },
    salvarTodos(eventos) {
      if (storage === null) return;
      try {
        storage.setItem(CHAVE_ARMAZENAMENTO, JSON.stringify(eventos));
      } catch {
        // Cota cheia ou armazenamento bloqueado: os dados continuam na memoria
        // da sessao; a interface avisa quando isso importar.
      }
    },
  };
}

/** Repositorio em memoria, usado em testes. */
export function criarRepositorioMemoria(iniciais: Evento[] = []): RepositorioEventos {
  let atuais = [...iniciais];
  return {
    listar: () => [...atuais],
    salvarTodos: (eventos) => {
      atuais = [...eventos];
    },
  };
}
