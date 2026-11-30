/**
 * `IndicadoresChave` — os numeros de cabecalho de um resultado.
 *
 * Quatro cartoes pastel, cada um com a cor da sua funcao: o percentil (a
 * posição da pessoa) usa o coral e traz um anel que mostra a fracao. Os demais
 * usam as categorias. So entra o que a API mediu.
 */

import { FORMATO_INTEIRO, FORMATO_UMA_CASA } from '@/lib/formato';
import type { ResultadoAnalise } from '@/lib/tipos';

export interface IndicadoresChaveProps {
  resultado: ResultadoAnalise;
}

interface Indicador {
  rotulo: string;
  valor: string;
  unidade?: string;
  nota: string;
  /** Classe de fundo pastel, da mesma familia do destaque ou da categoria. */
  fundo: string;
  /** Classe de cor do numero. */
  tinta: string;
  /** Fracao (0-100) para o anel, quando houver. */
  anel?: number;
  destaque?: boolean;
}

/** Anel de progresso decorativo: mostra o percentil como fracao do circulo. */
function Anel({ valor }: { valor: number }) {
  const raio = 18;
  const circunferencia = 2 * Math.PI * raio;
  const fracao = Math.min(Math.max(valor, 0), 100) / 100;
  return (
    <svg aria-hidden="true" viewBox="0 0 48 48" className="size-12 -rotate-90">
      <circle cx="24" cy="24" r={raio} fill="none" stroke="currentColor" strokeOpacity="0.18" strokeWidth="5" />
      <circle
        cx="24"
        cy="24"
        r={raio}
        fill="none"
        stroke="currentColor"
        strokeWidth="5"
        strokeLinecap="round"
        strokeDasharray={circunferencia}
        strokeDashoffset={circunferencia * (1 - fracao)}
        className="transition-[stroke-dashoffset] duration-700 ease-out"
      />
    </svg>
  );
}

export default function IndicadoresChave({ resultado }: IndicadoresChaveProps) {
  const { distribuicao, percentil, tamanho_amostral: amostra } = resultado;

  const indicadores: Indicador[] = [
    {
      rotulo: 'Seu percentil',
      valor: percentil !== null ? FORMATO_UMA_CASA.format(percentil) : 'suprimido',
      unidade: percentil !== null ? '%' : undefined,
      nota:
        percentil !== null
          ? 'da sua nota para baixo no grupo'
          : 'grupo pequeno demais para divulgar',
      fundo: 'bg-voce-fraco',
      tinta: 'text-voce',
      anel: percentil ?? undefined,
      destaque: true,
    },
    {
      rotulo: 'Tamanho do grupo',
      valor: amostra !== null ? FORMATO_INTEIRO.format(amostra) : 'suprimido',
      nota: amostra !== null ? 'pessoas com nota válida' : 'abaixo do limiar de divulgacao',
      fundo: 'bg-coorte-fraco',
      tinta: 'text-coorte',
    },
    {
      rotulo: 'Mediana do grupo',
      valor:
        distribuicao !== null
          ? FORMATO_UMA_CASA.format(distribuicao.quantis.mediana)
          : 'suprimida',
      nota: 'metade do grupo ficou abaixo',
      fundo: 'bg-serie-4-fraco',
      tinta: 'text-serie-4',
    },
    {
      rotulo: 'Intervalo central',
      valor:
        distribuicao !== null
          ? `${FORMATO_UMA_CASA.format(distribuicao.quantis.q1)}–${FORMATO_UMA_CASA.format(
              distribuicao.quantis.q3,
            )}`
          : 'suprimido',
      nota: 'onde estão os 50% do meio',
      fundo: 'bg-serie-2-fraco',
      tinta: 'text-[#7a5508]',
    },
  ];

  return (
    <dl className="indicadores grid gap-3 sm:grid-cols-2 xl:grid-cols-4">
      {indicadores.map((indicador) => (
        <div
          key={indicador.rotulo}
          className={`${indicador.fundo} ${indicador.destaque ? 'sm:col-span-2 xl:col-span-1' : ''} flex items-start justify-between gap-3 rounded-[var(--radius-cartao)] px-5 py-5 transition-transform duration-300 hover:-translate-y-0.5`}
        >
          <div className="min-w-0">
            <dt className="text-[12px] font-semibold text-ink-80">{indicador.rotulo}</dt>
            <dd className="mt-2">
              <span
                className={`numerico font-display leading-none ${indicador.destaque ? 'text-[44px]' : 'text-[26px]'} ${indicador.tinta}`}
              >
                {indicador.valor}
              </span>
              {indicador.unidade !== undefined && (
                <span className={`ml-0.5 text-base ${indicador.tinta}`}>{indicador.unidade}</span>
              )}
              <span className="mt-1.5 block text-xs text-ink-60">{indicador.nota}</span>
            </dd>
          </div>
          {indicador.anel !== undefined && (
            <span className={`shrink-0 ${indicador.tinta}`}>
              <Anel valor={indicador.anel} />
            </span>
          )}
        </div>
      ))}
    </dl>
  );
}
