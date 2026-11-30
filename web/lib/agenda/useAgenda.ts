/**
 * Hooks da agenda.
 *
 * `useEventos` le o repositorio a cada mutacao, em vez de confiar so no estado
 * local. Assim, quando o disparo de lembretes marca um evento como avisado, uma
 * edicao posterior nao reescreve a lista com a versao antiga.
 */

import { useCallback, useEffect, useRef, useState } from 'react';

import type { RepositorioEventos } from '@/lib/agenda/armazenamento';
import { lembretesVencidos, textoDoAviso } from '@/lib/agenda/lembretes';
import type { Evento, Rascunho } from '@/lib/agenda/modelo';
import { validarRascunho } from '@/lib/agenda/modelo';

export type DadosEvento = Omit<Evento, 'id' | 'criadoEm' | 'avisadoEm'>;

function novoId(): string {
  return typeof crypto !== 'undefined' && 'randomUUID' in crypto
    ? crypto.randomUUID()
    : `${Date.now().toString(36)}-${Math.random().toString(36).slice(2, 8)}`;
}

export function useEventos(repositorio: RepositorioEventos) {
  const [eventos, setEventos] = useState<Evento[]>(() => repositorio.listar());

  const recarregar = useCallback(() => setEventos(repositorio.listar()), [repositorio]);

  const criar = useCallback(
    (dados: DadosEvento): Evento => {
      const evento: Evento = {
        ...dados,
        id: novoId(),
        criadoEm: new Date().toISOString(),
        avisadoEm: null,
      };
      const proximos = [...repositorio.listar(), evento];
      repositorio.salvarTodos(proximos);
      setEventos(proximos);
      return evento;
    },
    [repositorio],
  );

  const atualizar = useCallback(
    (id: string, dados: DadosEvento) => {
      const proximos = repositorio.listar().map((e) =>
        // Editar a data ou o horario reabre o lembrete: ele pode ser avisado de novo.
        e.id === id
          ? {
              ...e,
              ...dados,
              avisadoEm:
                e.data === dados.data && e.hora === dados.hora && e.antecedencia === dados.antecedencia
                  ? e.avisadoEm
                  : null,
            }
          : e,
      );
      repositorio.salvarTodos(proximos);
      setEventos(proximos);
    },
    [repositorio],
  );

  const remover = useCallback(
    (id: string) => {
      const proximos = repositorio.listar().filter((e) => e.id !== id);
      repositorio.salvarTodos(proximos);
      setEventos(proximos);
    },
    [repositorio],
  );

  return { eventos, criar, atualizar, remover, recarregar };
}

/** Valida o rascunho e cria ou atualiza o evento. Devolve os erros, se houver. */
export function salvarRascunho(
  eventos: ReturnType<typeof useEventos>,
  rascunho: Rascunho,
  idEditando: string | null,
) {
  const resultado = validarRascunho(rascunho);
  if (!resultado.ok) return resultado;
  if (idEditando === null) eventos.criar(resultado.dados);
  else eventos.atualizar(idEditando, resultado.dados);
  return { ok: true as const };
}

export interface AvisoLembrete {
  id: string;
  texto: string;
}

/**
 * Dispara os lembretes vencidos: avisa dentro da plataforma e, se o usuario
 * tiver autorizado, mostra uma notificacao do navegador. Funciona enquanto a
 * pagina estiver aberta; nao ha worker em segundo plano.
 */
export function useLembretes(repositorio: RepositorioEventos, intervaloMs = 30_000) {
  const [avisos, setAvisos] = useState<AvisoLembrete[]>([]);
  const disparados = useRef(new Set<string>());

  useEffect(() => {
    function verificar() {
      const agora = new Date();
      const vencidos = lembretesVencidos(repositorio.listar(), agora);
      if (vencidos.length === 0) return;

      const marcados = repositorio.listar().map((e) =>
        vencidos.some((v) => v.id === e.id) ? { ...e, avisadoEm: agora.toISOString() } : e,
      );
      repositorio.salvarTodos(marcados);

      const novos: AvisoLembrete[] = [];
      for (const evento of vencidos) {
        if (disparados.current.has(evento.id)) continue;
        disparados.current.add(evento.id);
        novos.push({ id: evento.id, texto: textoDoAviso(evento) });
        notificarNavegador(evento);
      }
      if (novos.length > 0) setAvisos((atuais) => [...atuais, ...novos]);
    }

    verificar();
    const timer = window.setInterval(verificar, intervaloMs);
    return () => window.clearInterval(timer);
  }, [repositorio, intervaloMs]);

  const descartar = useCallback((id: string) => {
    setAvisos((atuais) => atuais.filter((a) => a.id !== id));
  }, []);

  return { avisos, descartar };
}

function notificarNavegador(evento: Evento) {
  if (typeof Notification === 'undefined' || Notification.permission !== 'granted') return;
  try {
    new Notification(evento.nome, { body: textoDoAviso(evento), tag: evento.id });
  } catch {
    // Alguns navegadores exigem um service worker para notificar; o aviso
    // dentro da plataforma continua valendo.
  }
}

/** Pede autorizacao de notificacoes. So deve ser chamada em um gesto do usuario. */
export async function pedirPermissaoNotificacao(): Promise<NotificationPermission | 'indisponivel'> {
  if (typeof Notification === 'undefined') return 'indisponivel';
  if (Notification.permission !== 'default') return Notification.permission;
  return Notification.requestPermission();
}

export function estadoPermissaoNotificacao(): NotificationPermission | 'indisponivel' {
  return typeof Notification === 'undefined' ? 'indisponivel' : Notification.permission;
}
