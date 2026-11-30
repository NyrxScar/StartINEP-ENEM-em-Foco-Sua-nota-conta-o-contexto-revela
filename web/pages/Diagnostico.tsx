/**
 * Diagnostico — a rota de entrada e o coracao do produto.
 *
 * Toda a maquinaria de estado vive em `PainelAnalise`; esta pagina emoldura a
 * entrada com o slogan do produto e oferece o dialogo que explica o que e um
 * recorte. A explicacao fica em um modal, e nao no corpo da pagina, porque e
 * leitura opcional.
 */

import { CircleHelp } from 'lucide-react';
import { useState } from 'react';

import PainelAnalise from '@/components/PainelAnalise';
import Botao from '@/components/ui/Botao';
import Modal from '@/components/ui/Modal';
import { ROTULOS_DIMENSAO } from '@/lib/tipos';

/**
 * Cartao-herói: o slogan do produto em lugar estrategico. A curva e decorativa
 * (ilustra "a nota sempre e lida dentro de uma distribuicao") e nao e dado,
 * por isso fica oculta a tecnologia assistiva.
 */
function Heroi({ onExplicar }: { onExplicar: () => void }) {
  return (
    <section
      aria-labelledby="heroi-titulo"
      className="relative mb-7 overflow-hidden rounded-[var(--radius-cartao)] bg-voce px-6 py-8 text-surface sm:px-10 sm:py-10"
    >
      <svg
        aria-hidden="true"
        viewBox="0 0 640 200"
        preserveAspectRatio="none"
        className="pointer-events-none absolute inset-x-0 bottom-0 h-40 w-full opacity-30"
      >
        <path
          d="M0 180 C 120 180, 200 150, 260 110 S 360 20, 400 20 S 500 150, 640 180"
          fill="none"
          stroke="currentColor"
          strokeWidth="2"
          vectorEffect="non-scaling-stroke"
        />
        <path
          d="M0 180 C 120 180, 200 150, 260 110 S 360 20, 400 20 S 500 150, 640 180 L640 200 L0 200 Z"
          fill="currentColor"
          fillOpacity="0.12"
        />
      </svg>

      <div className="relative max-w-2xl">
        <p className="mb-3 text-[12px] font-semibold uppercase tracking-[0.14em] text-surface/85">
          StartINEP · ENEM em Foco
        </p>
        <h1
          id="heroi-titulo"
          className="text-[clamp(2rem,4.6vw,3.1rem)] leading-[1.08] text-surface"
        >
          Sua nota conta, o contexto revela.
        </h1>
        <p className="prosa mt-4 text-[15px] leading-relaxed text-surface/90">
          Informe sua nota do ENEM, escolha a área e um recorte comparavel para ver sua
          posição na distribuicao. Os resultados sao sempre agregados: nenhuma resposta
          individual e exibida.
        </p>
        <div className="mt-6">
          <Botao
            variante="branco"
            icone={<CircleHelp size={15} strokeWidth={1.75} />}
            onClick={onExplicar}
          >
            O que e um recorte?
          </Botao>
        </div>
      </div>
    </section>
  );
}

export default function Diagnostico() {
  const [explicando, setExplicando] = useState(false);

  return (
    <>
      <Heroi onExplicar={() => setExplicando(true)} />

      <PainelAnalise />

      <Modal
        aberto={explicando}
        aoFechar={() => setExplicando(false)}
        titulo="O que e um recorte"
        descricao="O grupo de pessoas com quem sua nota e comparada."
        rodape={<Botao onClick={() => setExplicando(false)}>Entendi</Botao>}
      >
        <div className="prosa space-y-3 text-ink-80">
          <p>
            Um percentil so significa alguma coisa quando voce sabe percentil{' '}
            <em>de quem</em>. Estar acima de 80% de todos os participantes do país e
            estar acima de 80% de quem fez a prova nas mesmas condicoes que você são
            leituras diferentes — e a segunda costuma ser a util.
          </p>
          <p>
            O recorte e como você monta esse grupo. Cada filtro aplicado estreita a
            comparacao, e todos valem ao mesmo tempo: escolher Nordeste e escola
            publica compara sua nota apenas com quem atende as duas condicoes.
          </p>
          <p>Os recortes disponíveis dependem do que cada edição publicou:</p>
          <ul className="list-disc space-y-1 pl-5">
            {Object.values(ROTULOS_DIMENSAO).map((rotulo) => (
              <li key={rotulo}>{rotulo}</li>
            ))}
          </ul>
          <p>
            Duas regras que a ferramenta nao abre mao: nada e estimado quando a
            edição não publicou o dado, e grupos pequenos demais não tem
            distribuição divulgada, para que ninguem possa ser identificado a
            partir dos agregados.
          </p>
        </div>
      </Modal>
    </>
  );
}
