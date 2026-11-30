/**
 * Agenda de estudos: calendario (mes, semana, lista), painel lateral e cadastro
 * de lembretes. Os dados ficam no navegador (ver `lib/agenda`).
 */

import { CalendarPlus } from 'lucide-react';
import { useCallback, useEffect, useMemo, useState } from 'react';

import Calendario, { type FiltroLista, type Visao } from '@/components/agenda/Calendario';
import EventoModal, { type ModoEvento } from '@/components/agenda/EventoModal';
import PainelLateral from '@/components/agenda/PainelLateral';
import CabecalhoPagina from '@/components/CabecalhoPagina';
import Botao from '@/components/ui/Botao';
import { chaveData, type Evento } from '@/lib/agenda/modelo';
import { repositorioAgenda } from '@/lib/agenda/instancia';
import { estadoPermissaoNotificacao, pedirPermissaoNotificacao, useEventos, type DadosEvento } from '@/lib/agenda/useAgenda';

interface Aviso {
  texto: string;
  tom: 'sucesso' | 'atencao';
}

export default function Agenda() {
  const { eventos, criar, atualizar, remover } = useEventos(repositorioAgenda);
  const [hoje, setHoje] = useState(() => new Date());
  const [mes, setMes] = useState(() => new Date(new Date().getFullYear(), new Date().getMonth(), 1));
  const [selecionada, setSelecionada] = useState(() => chaveData(new Date()));
  const [visao, setVisao] = useState<Visao>('mes');
  const [filtroLista, setFiltroLista] = useState<FiltroLista>('proximos');
  const [modal, setModal] = useState<{ aberto: boolean; modo: ModoEvento; evento: Evento | null }>({ aberto: false, modo: 'criar', evento: null });
  const [aviso, setAviso] = useState<Aviso | null>(null);
  const [permissao, setPermissao] = useState(estadoPermissaoNotificacao);

  // Mantem "hoje" correto se a pagina ficar aberta depois da meia-noite.
  useEffect(() => {
    const timer = window.setInterval(() => setHoje(new Date()), 60_000);
    return () => window.clearInterval(timer);
  }, []);

  // O aviso de feedback some sozinho.
  useEffect(() => {
    if (aviso === null) return;
    const timer = window.setTimeout(() => setAviso(null), 3500);
    return () => window.clearTimeout(timer);
  }, [aviso]);

  const dataSelecionada = useMemo(() => {
    const [a, m, d] = selecionada.split('-').map(Number);
    return new Date(a ?? 1970, (m ?? 1) - 1, d ?? 1);
  }, [selecionada]);

  const mudarMes = useCallback(
    (delta: number) => {
      if (visao === 'semana') {
        const nova = new Date(dataSelecionada.getFullYear(), dataSelecionada.getMonth(), dataSelecionada.getDate() + delta * 7);
        setSelecionada(chaveData(nova));
        setMes(new Date(nova.getFullYear(), nova.getMonth(), 1));
        return;
      }
      setMes((m) => new Date(m.getFullYear(), m.getMonth() + delta, 1));
    },
    [visao, dataSelecionada],
  );

  const selecionar = useCallback((chave: string) => {
    setSelecionada(chave);
    const [a, m] = chave.split('-').map(Number);
    setMes(new Date(a ?? 1970, (m ?? 1) - 1, 1));
  }, []);

  function abrirNovo() {
    setModal({ aberto: true, modo: 'criar', evento: null });
  }

  function salvar(dados: DadosEvento) {
    if (modal.modo === 'editar' && modal.evento !== null) {
      atualizar(modal.evento.id, dados);
      setAviso({ texto: 'Compromisso atualizado.', tom: 'sucesso' });
    } else {
      criar(dados);
      setAviso({ texto: 'Lembrete adicionado.', tom: 'sucesso' });
    }
    selecionar(dados.data);
    setModal((m) => ({ ...m, aberto: false }));
  }

  function excluir(evento: Evento) {
    remover(evento.id);
    setModal({ aberto: false, modo: 'criar', evento: null });
    setAviso({ texto: `“${evento.nome}” foi excluído.`, tom: 'atencao' });
  }

  async function ativarNotificacoes() {
    const resposta = await pedirPermissaoNotificacao();
    setPermissao(resposta);
  }

  return (
    <>
      <CabecalhoPagina
        titulo="Agenda de estudos"
        descricao="Organize suas provas, simulados, vestibulares e datas importantes em um só lugar."
        acoes={
          <Botao icone={<CalendarPlus size={16} aria-hidden="true" />} onClick={abrirNovo}>
            Adicionar lembrete
          </Botao>
        }
      />

      <div className="grid items-start gap-6 xl:grid-cols-[minmax(0,1fr)_340px]">
        <Calendario
          eventos={eventos}
          hoje={hoje}
          mes={mes}
          selecionada={selecionada}
          visao={visao}
          filtroLista={filtroLista}
          onSelecionar={selecionar}
          onMudarMes={mudarMes}
          onVisao={setVisao}
          onFiltroLista={setFiltroLista}
          onAbrir={(evento) => setModal({ aberto: true, modo: 'detalhe', evento })}
        />

        <PainelLateral
          eventos={eventos}
          hoje={hoje}
          selecionada={selecionada}
          permissao={permissao}
          onAbrir={(evento) => setModal({ aberto: true, modo: 'detalhe', evento })}
          onNovo={abrirNovo}
          onPedirPermissao={ativarNotificacoes}
        />
      </div>

      <EventoModal
        aberto={modal.aberto}
        modo={modal.modo}
        evento={modal.evento}
        dataInicial={dataSelecionada}
        onFechar={() => setModal((m) => ({ ...m, aberto: false }))}
        onSalvar={salvar}
        onExcluir={excluir}
        onEditar={(evento) => setModal({ aberto: true, modo: 'editar', evento })}
      />

      {aviso !== null && (
        <div role="status" className={`destaque-aviso fixed left-1/2 top-5 z-50 -translate-x-1/2 rounded-full px-5 py-2.5 text-sm font-medium shadow-[var(--shadow-elevado)] ${aviso.tom === 'sucesso' ? 'bg-ink text-surface' : 'bg-vinho text-surface'}`}>
          {aviso.texto}
        </div>
      )}
    </>
  );
}
