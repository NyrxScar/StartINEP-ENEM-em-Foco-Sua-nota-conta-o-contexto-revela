/**
 * `EstadoErro` — traduz o envelope de erro da API em uma explicacao acionavel
 * (task 12.4; Req 4.3).
 *
 * Decisoes de projeto:
 *
 * 1. **Ramificacao por `codigo`, nunca por texto.** O cliente (`lib/api.ts`)
 *    preserva `codigo`/`mensagem`/`detalhes` de toda falha — inclusive das que
 *    nao tem envelope, que recebem os codigos sinteticos `ERRO_REDE`,
 *    `TIMEOUT` e `RESPOSTA_INVALIDA`. Aqui cada codigo conhecido vira uma
 *    mensagem em pt-BR que diz o que aconteceu e o que fazer a seguir; a
 *    `mensagem` crua da API e reservada ao caso `default`, para que um codigo
 *    novo no backend apareca na tela em vez de ser engolido.
 * 2. **`detalhes` e lido defensivamente.** O tipo em `lib/tipos.ts`
 *    (`DetalhesRecorteIndisponivel`) descreve a *intencao* do backend, mas em
 *    runtime `detalhes` e `Record<string, unknown>`: um envelope diferente do
 *    esperado nao pode quebrar a renderizacao. Por isso
 *    `edicoes_que_suportam` so e exibida depois de validada como lista de
 *    numeros finitos ({@link edicoesQueSuportam}), e `edicao`/`dimensao`
 *    passam pelos mesmos guardas — sem eles, a mensagem cai para uma versao
 *    generica em vez de imprimir `undefined`.
 * 3. **Nada de detalhe tecnico bruto.** Nenhum caso serializa `detalhes`,
 *    `cause` ou corpo de resposta na tela (Req 4.3: mensagem para a pessoa, nao
 *    despejo de JSON). O `codigo` aparece em uma linha discreta ao final, o
 *    suficiente para um relato de suporte.
 * 4. **Anunciado a tecnologia assistiva**: `role="alert"` na regiao, cabecalho
 *    proprio associado por `aria-labelledby`, e a cor do bloco nunca e o unico
 *    sinal — todo o significado esta no texto.
 */

import { AlertCircle } from 'lucide-react';
import type { ReactNode } from 'react';

import {
  CODIGO_ERRO_REDE,
  CODIGO_RESPOSTA_INVALIDA,
  CODIGO_TIMEOUT,
  type ErroApi,
} from '@/lib/api';
import { enumerarEdicoes, FORMATO_EDICAO } from '@/lib/formato';
import { ROTULOS_DIMENSAO, type Dimensao } from '@/lib/tipos';

export interface EstadoErroProps {
  erro: ErroApi;
}

/**
 * Extrai `detalhes.edicoes_que_suportam` (Req 2.6/4.3) de forma defensiva.
 *
 * Aceita apenas numeros finitos, remove duplicatas e ordena de forma crescente,
 * para que a orientacao exibida seja estavel. Qualquer outra forma (ausente,
 * nao-lista, itens de outro tipo) resulta em lista vazia — e a UI diz que
 * nenhuma edição suporta o recorte em vez de inventar.
 */
export function edicoesQueSuportam(detalhes: Record<string, unknown>): number[] {
  const bruto: unknown = detalhes.edicoes_que_suportam;
  if (!Array.isArray(bruto)) return [];
  const validas = bruto.filter(
    (item): item is number => typeof item === 'number' && Number.isFinite(item),
  );
  return Array.from(new Set(validas)).sort((a, b) => a - b);
}

/** Le `detalhes.edicao` quando presente e numerica. */
function edicaoDe(detalhes: Record<string, unknown>): number | null {
  const bruto: unknown = detalhes.edicao;
  return typeof bruto === 'number' && Number.isFinite(bruto) ? bruto : null;
}

/**
 * Le `detalhes.dimensao` e traduz para o rotulo legivel quando e uma dimensao
 * conhecida; um nome desconhecido e mostrado como veio (o backend e a fonte).
 */
function rotuloDimensaoDe(detalhes: Record<string, unknown>): string | null {
  const bruto: unknown = detalhes.dimensao;
  if (typeof bruto !== 'string') return null;
  const chave = bruto.trim();
  if (chave.length === 0) return null;
  return chave in ROTULOS_DIMENSAO ? ROTULOS_DIMENSAO[chave as Dimensao] : chave;
}

/** Le `detalhes.timeout_ms` (posto pelo cliente) em segundos inteiros. */
function segundosDeEspera(detalhes: Record<string, unknown>): number | null {
  const bruto: unknown = detalhes.timeout_ms;
  if (typeof bruto !== 'number' || !Number.isFinite(bruto) || bruto <= 0) return null;
  return Math.round(bruto / 1000);
}

/** "na edição 2023" quando o envelope diz qual; "nesta edição" quando nao. */
function naEdicao(edicao: number | null): string {
  return edicao === null ? 'nesta edição' : `na edição ${FORMATO_EDICAO.format(edicao)}`;
}

/** Conteudo da mensagem: titulo curto, explicacao e orientacao do que fazer. */
interface Mensagem {
  titulo: string;
  explicacao: ReactNode;
  orientacao: ReactNode;
}

/** Mapeia o `codigo` do envelope para a mensagem exibida. */
export function mensagemDe(erro: ErroApi): Mensagem {
  const { detalhes } = erro;
  const edicao = edicaoDe(detalhes);

  switch (erro.codigo) {
    case 'RECORTE_INDISPONIVEL': {
      const dimensao = rotuloDimensaoDe(detalhes);
      const suportam = edicoesQueSuportam(detalhes);
      return {
        titulo: 'Este recorte não está disponível nesta edição',
        explicacao: (
          <p>
            {dimensao !== null
              ? `O recorte por ${dimensao} não existe nos dados publicados ${naEdicao(edicao)}, `
              : `Um dos recortes escolhidos não existe nos dados publicados ${naEdicao(edicao)}, `}
            portanto não há como comparar sua nota dentro dele. Cada edição publica um
            conjunto diferente de variaveis, e nada aqui e preenchido por estimativa.
          </p>
        ),
        orientacao:
          suportam.length > 0 ? (
            <p>
              Este recorte esta disponivel{' '}
              {suportam.length === 1 ? 'na edição' : 'nas edições'}{' '}
              {enumerarEdicoes(suportam)}. Troque a edição para usa-lo, ou remova o
              filtro e compare com um grupo mais amplo.
            </p>
          ) : (
            <p>
              Nenhuma edição disponível na base publica este recorte. Remova o filtro
              para comparar sua nota com um grupo mais amplo.
            </p>
          ),
      };
    }

    case 'EDICAO_SEM_NOTAS':
      return {
        titulo: 'Esta edição não tem notas publicadas',
        explicacao: (
          <p>
            Os microdados {naEdicao(edicao)} trazem inscricoes e perfil, mas ainda nao
            trazem as notas das provas. Sem notas não existe distribuição para calcular
            sua posição.
          </p>
        ),
        orientacao: <p>Escolha uma edição com notas publicadas para ver seu percentil.</p>,
      };

    case 'PERFIL_NOTA_NAO_COMBINAVEL':
      return {
        titulo: 'Nesta edição perfil e notas não podem ser cruzados',
        explicacao: (
          <p>
            {naEdicao(edicao).charAt(0).toUpperCase() + naEdicao(edicao).slice(1)} o perfil
            socioeconomico e as notas foram publicados de forma que não permite ligar um
            ao outro pessoa por pessoa. Cruzar os dois produziria um número sem
            sustentacao nos dados, e por isso a consulta e recusada em vez de aproximada.
          </p>
        ),
        orientacao: (
          <p>
            Remova os filtros de perfil (renda, escolaridade, cor/raca) e mantenha apenas
            recortes de localizacao ou escola, ou escolha outra edição.
          </p>
        ),
      };

    case 'EDICAO_AUSENTE':
      return {
        titulo: 'Edição não disponível na base',
        explicacao: (
          <p>
            Os dados {naEdicao(edicao)} nao estao carregados nesta instalação, portanto
            não há o que consultar.
          </p>
        ),
        orientacao: <p>Escolha uma das edições listadas no formulário.</p>,
      };

    case CODIGO_ERRO_REDE:
      return {
        titulo: 'Não conseguimos falar com a API',
        explicacao: (
          <p>
            A requisição não chegou ao serviço de análise. Isso costuma ser conexão
            interrompida ou a API fora do ar — não há nada de errado com sua nota nem
            com o recorte escolhido.
          </p>
        ),
        orientacao: (
          <p>Confira sua conexão e envie o formulário novamente em alguns instantes.</p>
        ),
      };

    case CODIGO_TIMEOUT: {
      const segundos = segundosDeEspera(detalhes);
      return {
        titulo: 'A consulta demorou mais do que o esperado',
        explicacao: (
          <p>
            A API não respondeu
            {segundos !== null ? ` em ${FORMATO_EDICAO.format(segundos)} segundos` : ' em tempo'}
            , entao a requisição foi encerrada. O serviço pode estar sobrecarregado neste
            momento.
          </p>
        ),
        orientacao: <p>Tente enviar novamente; se persistir, volte mais tarde.</p>,
      };
    }

    case CODIGO_RESPOSTA_INVALIDA:
      return {
        titulo: 'A API respondeu de forma inesperada',
        explicacao: (
          <p>
            A resposta chegou, mas não no formato que este site sabe interpretar, entao
            preferimos não exibir nenhum número a exibir um número duvidoso.
          </p>
        ),
        orientacao: <p>Tente novamente; se continuar, avise a equipe responsavel.</p>,
      };

    // Qualquer codigo fora do mapa (ex.: NOTA_FORA_INTERVALO, AREA_INVALIDA,
    // REQUISICAO_INVALIDA, MANIFESTO_*, CAPACIDADE_INDETERMINADA, ou um codigo
    // novo no backend): a mensagem do envelope e exibida como veio, para que
    // nada seja silenciosamente descartado.
    default:
      return {
        titulo: 'Não foi possível concluir a análise',
        explicacao: <p>{erro.mensagem}</p>,
        orientacao: <p>Ajuste os dados do formulário e tente novamente.</p>,
      };
  }
}

export default function EstadoErro({ erro }: EstadoErroProps) {
  const { titulo, explicacao, orientacao } = mensagemDe(erro);

  return (
    <section
      role="alert"
      aria-labelledby="estado-erro-titulo"
      className="overflow-hidden rounded-[var(--radius-controle)] border border-[#e3bcc6] bg-surface"
    >
      <div className="flex items-start gap-3 border-l-2 border-vinho bg-vinho-fraco/60 px-5 py-4">
        <AlertCircle
          size={18}
          aria-hidden="true"
          strokeWidth={1.75}
          className="mt-0.5 shrink-0 text-vinho"
        />
        <div className="min-w-0">
          <h2 id="estado-erro-titulo" className="text-[16px] text-ink">
            {titulo}
          </h2>
          <div className="prosa mt-2 space-y-2 text-sm leading-relaxed text-ink-80">
            {explicacao}
            {orientacao}
          </div>
        </div>
      </div>
      <p className="border-t border-line px-5 py-2 text-xs text-ink-40">
        Codigo do erro: {erro.codigo}
      </p>
    </section>
  );
}
