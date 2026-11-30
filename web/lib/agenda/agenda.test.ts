import { describe, expect, it } from 'vitest';

import { ehEvento, criarRepositorioLocal, CHAVE_ARMAZENAMENTO, criarRepositorioMemoria } from '@/lib/agenda/armazenamento';
import { lembretesVencidos } from '@/lib/agenda/lembretes';
import {
  diasEntre,
  eventosFuturos,
  gradeDoMes,
  proximasProvas,
  validarRascunho,
  type Evento,
  type Rascunho,
} from '@/lib/agenda/modelo';

const base: Evento = {
  id: 'e1',
  nome: 'Simulado de matemática',
  descricao: '',
  data: '2026-06-10',
  hora: '09:00',
  categoria: 'simulado',
  antecedencia: 60,
  criadoEm: '2026-05-01T10:00:00.000Z',
  avisadoEm: null,
};

const rascunho: Rascunho = {
  nome: 'Prova de física',
  descricao: '',
  data: '2026-07-01',
  hora: '14:30',
  categoria: 'prova',
  antecedencia: '15',
};

describe('grade do mês', () => {
  it('tem 42 dias comecando numa segunda-feira', () => {
    const grade = gradeDoMes(2026, 5); // junho de 2026
    expect(grade).toHaveLength(42);
    expect(grade[0]?.getDay()).toBe(1);
  });

  it('cobre o primeiro e o último dia do mês', () => {
    const grade = gradeDoMes(2026, 5);
    expect(grade.some((d) => d.getDate() === 1 && d.getMonth() === 5)).toBe(true);
    expect(grade.some((d) => d.getDate() === 30 && d.getMonth() === 5)).toBe(true);
  });
});

describe('contagem de dias', () => {
  it('conta dias de calendario entre duas datas', () => {
    expect(diasEntre(new Date(2026, 5, 10, 23), new Date(2026, 5, 13, 1))).toBe(3);
    expect(diasEntre(new Date(2026, 5, 13), new Date(2026, 5, 10))).toBe(-3);
  });
});

describe('validação do formulário', () => {
  it('aceita um rascunho correto e normaliza o nome', () => {
    const r = validarRascunho({ ...rascunho, nome: '  Prova de física  ' });
    expect(r.ok).toBe(true);
    if (r.ok) {
      expect(r.dados.nome).toBe('Prova de física');
      expect(r.dados.antecedencia).toBe(15);
    }
  });

  it('recusa nome vazio, horário invalido e categoria desconhecida', () => {
    const r = validarRascunho({ ...rascunho, nome: '   ', hora: '25:00', categoria: 'festa' });
    expect(r.ok).toBe(false);
    if (!r.ok) {
      expect(r.erros.nome).toBeDefined();
      expect(r.erros.hora).toBeDefined();
      expect(r.erros.categoria).toBeDefined();
    }
  });

  it('aceita "nenhuma" como sem lembrete', () => {
    const r = validarRascunho({ ...rascunho, antecedencia: 'nenhuma' });
    expect(r.ok && r.dados.antecedencia).toBe(null);
  });
});

describe('proximidade e provas', () => {
  const eventos: Evento[] = [
    base,
    { ...base, id: 'e2', data: '2026-06-20', categoria: 'estudo' },
    { ...base, id: 'e3', data: '2026-06-25', categoria: 'vestibular' },
    { ...base, id: 'e4', data: '2026-05-01', categoria: 'prova' },
  ];
  const agora = new Date(2026, 5, 5, 12);

  it('lista futuros do mais próximo ao mais distante', () => {
    expect(eventosFuturos(eventos, agora).map((e) => e.id)).toEqual(['e1', 'e2', 'e3']);
  });

  it('separa apenas as provas futuras', () => {
    expect(proximasProvas(eventos, agora).map((e) => e.id)).toEqual(['e1', 'e3']);
  });
});

describe('lembretes', () => {
  it('dispara dentro da janela de antecedência e não depois do horário', () => {
    const evento = { ...base, data: '2026-06-10', hora: '09:00', antecedencia: 60 };
    expect(lembretesVencidos([evento], new Date(2026, 5, 10, 7, 59))).toHaveLength(0);
    expect(lembretesVencidos([evento], new Date(2026, 5, 10, 8, 0))).toHaveLength(1);
    expect(lembretesVencidos([evento], new Date(2026, 5, 10, 9, 1))).toHaveLength(1);
    expect(lembretesVencidos([evento], new Date(2026, 5, 10, 9, 3))).toHaveLength(0);
  });

  it('um lembrete "no horário" dispara perto da hora marcada', () => {
    const evento = { ...base, hora: '09:00', antecedencia: 0 };
    expect(lembretesVencidos([evento], new Date(2026, 5, 10, 8, 59, 45))).toHaveLength(0);
    expect(lembretesVencidos([evento], new Date(2026, 5, 10, 9, 0, 20))).toHaveLength(1);
  });

  it('não repete um lembrete já avisado nem dispara sem antecedência', () => {
    const agora = new Date(2026, 5, 10, 8, 30);
    expect(lembretesVencidos([{ ...base, avisadoEm: 'x' }], agora)).toHaveLength(0);
    expect(lembretesVencidos([{ ...base, antecedencia: null }], agora)).toHaveLength(0);
  });
});

describe('armazenamento local', () => {
  function armazenamentoFalso(conteudo: Record<string, string> = {}) {
    return {
      getItem: (k: string) => conteudo[k] ?? null,
      setItem: (k: string, v: string) => {
        conteudo[k] = v;
      },
    };
  }

  it('grava e le os eventos de volta', () => {
    const storage = armazenamentoFalso();
    const repo = criarRepositorioLocal(storage);
    repo.salvarTodos([base]);
    expect(criarRepositorioLocal(storage).listar()).toEqual([base]);
  });

  it('descarta registros corrompidos sem quebrar', () => {
    const storage = armazenamentoFalso({
      [CHAVE_ARMAZENAMENTO]: JSON.stringify([base, { id: 1, nome: 'ruim' }, null]),
    });
    expect(criarRepositorioLocal(storage).listar()).toEqual([base]);
  });

  it('JSON invalido vira agenda vazia', () => {
    const storage = armazenamentoFalso({ [CHAVE_ARMAZENAMENTO]: '{nao é json' });
    expect(criarRepositorioLocal(storage).listar()).toEqual([]);
    expect(ehEvento({})).toBe(false);
  });

  it('repositorio em memoria isola as copias', () => {
    const repo = criarRepositorioMemoria([base]);
    const lista = repo.listar();
    lista.pop();
    expect(repo.listar()).toHaveLength(1);
  });
});
