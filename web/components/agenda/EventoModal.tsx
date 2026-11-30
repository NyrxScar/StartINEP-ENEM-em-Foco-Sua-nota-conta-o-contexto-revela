/**
 * Modal de um compromisso: formulário para criar ou editar, e painel de
 * detalhes com as acoes de editar e excluir (excluir pede confirmacao).
 */

import { CalendarDays, Clock, Pencil, Trash2 } from 'lucide-react';
import { useId, useState } from 'react';

import { cartaoCategoria } from '@/components/agenda/categorias';
import Botao from '@/components/ui/Botao';
import { Campo, Entrada, Selecao } from '@/components/ui/Campo';
import Modal from '@/components/ui/Modal';
import {
  ANTECEDENCIAS,
  CATEGORIAS,
  CHAVES_CATEGORIA,
  daChave,
  nomeDoMes,
  rascunhoDeEvento,
  rascunhoVazio,
  validarRascunho,
  type Categoria,
  type ErrosRascunho,
  type Evento,
  type Rascunho,
} from '@/lib/agenda/modelo';
import type { DadosEvento } from '@/lib/agenda/useAgenda';

export type ModoEvento = 'criar' | 'editar' | 'detalhe';

export interface EventoModalProps {
  aberto: boolean;
  modo: ModoEvento;
  evento: Evento | null;
  dataInicial: Date;
  onFechar: () => void;
  onSalvar: (dados: DadosEvento) => void;
  onExcluir: (evento: Evento) => void;
  onEditar: (evento: Evento) => void;
}

export default function EventoModal(props: EventoModalProps) {
  const { aberto, modo, evento, onFechar } = props;
  const titulo =
    modo === 'criar' ? 'Adicionar lembrete' : modo === 'editar' ? 'Editar compromisso' : (evento?.nome ?? 'Compromisso');

  return (
    <Modal aberto={aberto} aoFechar={onFechar} titulo={titulo} descricao={modo === 'detalhe' ? undefined : 'Os dados ficam salvos neste navegador.'}>
      {modo === 'detalhe' && evento !== null ? (
        <Detalhes evento={evento} onEditar={props.onEditar} onExcluir={props.onExcluir} onFechar={onFechar} />
      ) : (
        <Formulario
          key={`${modo}-${evento?.id ?? 'novo'}-${aberto ? 'a' : 'f'}`}
          evento={modo === 'editar' ? evento : null}
          dataInicial={props.dataInicial}
          onSalvar={props.onSalvar}
          onCancelar={onFechar}
        />
      )}
    </Modal>
  );
}

function Detalhes({ evento, onEditar, onExcluir, onFechar }: { evento: Evento; onEditar: (e: Evento) => void; onExcluir: (e: Evento) => void; onFechar: () => void }) {
  const [confirmando, setConfirmando] = useState(false);
  const antecedencia = ANTECEDENCIAS.find((a) => a.valor === evento.antecedencia)?.rotulo ?? 'Sem lembrete';
  const data = daChave(evento.data);

  return (
    <div className="space-y-5">
      <div className={`${cartaoCategoria(evento.categoria)} rounded-[14px] border-l-[4px] px-4 py-3`}>
        <p className="text-[11px] font-semibold uppercase tracking-wide text-ink-60">{CATEGORIAS[evento.categoria].rotulo}</p>
        <p className="font-display text-[20px] text-ink">{evento.nome}</p>
      </div>

      <dl className="grid gap-3 text-sm sm:grid-cols-2">
        <div className="flex items-center gap-2">
          <CalendarDays size={16} aria-hidden="true" className="text-ink-60" />
          <dd>{data.getDate()} de {nomeDoMes(data)}</dd>
          <dt className="sr-only">Data</dt>
        </div>
        <div className="flex items-center gap-2">
          <Clock size={16} aria-hidden="true" className="text-ink-60" />
          <dd className="tabular-nums">{evento.hora}</dd>
          <dt className="sr-only">Horário</dt>
        </div>
        <div className="sm:col-span-2">
          <dt className="text-[12px] font-semibold text-ink-60">Lembrete</dt>
          <dd>{antecedencia}</dd>
        </div>
        {evento.descricao.length > 0 && (
          <div className="sm:col-span-2">
            <dt className="text-[12px] font-semibold text-ink-60">Descrição</dt>
            <dd className="whitespace-pre-line text-ink-80">{evento.descricao}</dd>
          </div>
        )}
      </dl>

      {confirmando ? (
        <div role="alertdialog" aria-labelledby="confirmar-exclusao" className="entrar-secao rounded-[14px] border border-vinho/30 bg-vinho-fraco p-4">
          <p id="confirmar-exclusao" className="text-sm text-ink">Excluir este compromisso? Essa ação não pode ser desfeita.</p>
          <div className="mt-3 flex flex-wrap gap-2">
            <Botao variante="secundario" onClick={() => setConfirmando(false)}>Cancelar</Botao>
            <button
              type="button"
              onClick={() => onExcluir(evento)}
              className="rounded-full bg-vinho px-5 py-2.5 text-sm font-medium text-surface transition-colors hover:opacity-90"
            >
              Excluir compromisso
            </button>
          </div>
        </div>
      ) : (
        <div className="flex flex-wrap justify-between gap-2 border-t border-line pt-4">
          <button
            type="button"
            onClick={() => setConfirmando(true)}
            className="inline-flex items-center gap-2 rounded-full px-4 py-2 text-sm font-medium text-vinho transition-colors hover:bg-vinho-fraco"
          >
            <Trash2 size={15} aria-hidden="true" /> Excluir
          </button>
          <div className="flex gap-2">
            <Botao variante="secundario" onClick={onFechar}>Fechar</Botao>
            <Botao icone={<Pencil size={14} aria-hidden="true" />} onClick={() => onEditar(evento)}>Editar</Botao>
          </div>
        </div>
      )}
    </div>
  );
}

function Formulario({ evento, dataInicial, onSalvar, onCancelar }: { evento: Evento | null; dataInicial: Date; onSalvar: (d: DadosEvento) => void; onCancelar: () => void }) {
  const base = useId();
  const [rascunho, setRascunho] = useState<Rascunho>(() => (evento ? rascunhoDeEvento(evento) : rascunhoVazio(dataInicial)));
  const [erros, setErros] = useState<ErrosRascunho>({});

  const atualizar = (campo: keyof Rascunho, valor: string) => {
    setRascunho((r) => ({ ...r, [campo]: valor }));
    setErros((e) => ({ ...e, [campo]: undefined }));
  };

  function enviar(evento_: React.FormEvent<HTMLFormElement>) {
    evento_.preventDefault();
    const resultado = validarRascunho(rascunho);
    if (!resultado.ok) {
      setErros(resultado.erros);
      return;
    }
    onSalvar(resultado.dados);
  }

  return (
    <form id={`${base}-form`} onSubmit={enviar} noValidate className="space-y-4">
      <Campo id={`${base}-nome`} rotulo="Nome do compromisso" erro={erros.nome}>
        {(p) => (
          <Entrada {...p} value={rascunho.nome} placeholder="Ex.: Simulado de matemática" maxLength={120} onChange={(e) => atualizar('nome', e.target.value)} />
        )}
      </Campo>

      <div className="grid gap-4 sm:grid-cols-3">
        <Campo id={`${base}-data`} rotulo="Data" erro={erros.data}>
          {(p) => <Entrada {...p} type="date" value={rascunho.data} onChange={(e) => atualizar('data', e.target.value)} />}
        </Campo>
        <Campo id={`${base}-hora`} rotulo="Horário" erro={erros.hora}>
          {(p) => <Entrada {...p} type="time" value={rascunho.hora} onChange={(e) => atualizar('hora', e.target.value)} />}
        </Campo>
        <Campo id={`${base}-categoria`} rotulo="Categoria" erro={erros.categoria}>
          {(p) => (
            <Selecao {...p} value={rascunho.categoria} onChange={(e) => atualizar('categoria', e.target.value)}>
              {CHAVES_CATEGORIA.map((c: Categoria) => (
                <option key={c} value={c}>{CATEGORIAS[c].rotulo}</option>
              ))}
            </Selecao>
          )}
        </Campo>
      </div>

      <Campo id={`${base}-antecedência`} rotulo="Lembrar" ajuda="O aviso aparece dentro da plataforma enquanto ela estiver aberta." erro={erros.antecedencia}>
        {(p) => (
          <Selecao {...p} value={rascunho.antecedencia === '' ? 'nenhuma' : rascunho.antecedencia} onChange={(e) => atualizar('antecedencia', e.target.value === 'nenhuma' ? '' : e.target.value)}>
            <option value="nenhuma">Sem lembrete</option>
            {ANTECEDENCIAS.filter((a) => a.valor !== null).map((a) => (
              <option key={a.valor} value={String(a.valor)}>{a.rotulo}</option>
            ))}
          </Selecao>
        )}
      </Campo>

      <Campo id={`${base}-descrição`} rotulo="Descrição (opcional)" erro={erros.descricao}>
        {(p) => (
          <textarea
            {...p}
            rows={3}
            value={rascunho.descricao}
            onChange={(e) => atualizar('descricao', e.target.value)}
            className="w-full rounded-[var(--radius-controle)] border border-line-forte bg-surface px-3 py-2 text-sm text-ink placeholder:text-ink-40 focus:border-coorte"
          />
        )}
      </Campo>

      <div className="flex justify-end gap-2 pt-2">
        <Botao variante="secundario" onClick={onCancelar}>Cancelar</Botao>
        <Botao type="submit">{evento ? 'Salvar alterações' : 'Adicionar lembrete'}</Botao>
      </div>
    </form>
  );
}
