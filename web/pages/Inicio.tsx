/**
 * Pagina inicial institucional: apresenta o StartINEP, o que ele faz, as
 * secoes disponiveis e os limites de privacidade. Nao faz consultas a API.
 */

import { ArrowRight, CalendarDays, ChartColumnBig, Database, GitCompareArrows, LayoutDashboard, School } from 'lucide-react';
import { Link } from 'react-router-dom';

const SECOES = [
  { para: '/diagnostico', titulo: 'Diagnóstico', texto: 'Sua nota dentro de um recorte comparável.', icone: LayoutDashboard, cor: 'bg-você-fraco text-você' },
  { para: '/escolas', titulo: 'Perfil de escola', texto: 'Nota por tipo, rede e localização.', icone: School, cor: 'bg-coorte-fraco text-coorte' },
  { para: '/panorama', titulo: 'Panorama ENEM', texto: 'O que cada edição publica.', icone: ChartColumnBig, cor: 'bg-serie-2-fraco text-[#7a5508]' },
  { para: '/comparativo', titulo: 'Comparar edições', texto: 'A mesma nota ao longo dos anos.', icone: GitCompareArrows, cor: 'bg-serie-3-fraco text-serie-3' },
  { para: '/explorador', titulo: 'Explorador de dados', texto: 'Quebrar uma área por qualquer dimensão.', icone: Database, cor: 'bg-serie-4-fraco text-serie-4' },
  { para: '/agenda', titulo: 'Agenda de estudos', texto: 'Provas, simulados e datas importantes.', icone: CalendarDays, cor: 'bg-você-fraco text-você' },
] as const;

export default function Inicio() {
  return (
    <div className="space-y-10">
      <section aria-labelledby="inicio-titulo" className="grid items-center gap-8 rounded-[var(--radius-cartao)] bg-voce px-6 py-8 text-surface sm:px-10 md:grid-cols-[1.2fr_1fr]">
        <div>
          <p className="mb-3 text-[12px] font-semibold uppercase tracking-[0.14em] text-surface/85">StartINEP · ENEM em Foco</p>
          <h1 id="inicio-titulo" className="text-[clamp(2rem,4.2vw,3rem)] leading-[1.06] text-surface">
            Sua nota conta, o contexto revela.
          </h1>
          <p className="prosa mt-4 text-[16px] leading-relaxed text-surface/90">
            Uma nota isolada diz pouco. O StartINEP mostra onde ela se posiciona entre os participantes do mesmo recorte, com números agregados dos microdados públicos do INEP.
          </p>
          <div className="mt-7 flex flex-wrap gap-3">
            <Link to="/diagnostico" className="inline-flex items-center gap-2 rounded-full bg-surface px-6 py-3 text-sm font-medium text-ink shadow-[0_2px_10px_rgb(46_38_32/0.12)] transition-transform hover:-translate-y-0.5">
              Descobrir minha posição <ArrowRight size={15} aria-hidden="true" />
            </Link>
            <Link to="/explorador" className="inline-flex items-center gap-2 rounded-full border border-surface/60 px-6 py-3 text-sm font-medium text-surface transition-colors hover:bg-surface/10">
              Explorar os dados do ENEM
            </Link>
            <a href="#como-funciona" className="inline-flex items-center gap-2 rounded-full px-4 py-3 text-sm font-medium text-surface underline-offset-4 hover:underline">
              Conhecer a plataforma
            </a>
          </div>
        </div>

        <ul className="grid gap-3 text-sm text-surface/95" aria-label="Princípios do projeto">
          {['Nenhuma resposta individual é exibida.', 'Grupos pequenos não são divulgados.', 'Nada é estimado para edições que não publicaram o dado.', 'Não há ranking de escolas.'].map((item) => (
            <li key={item} className="flex gap-3 rounded-[var(--radius-controle)] bg-surface/10 px-4 py-3">
              <span aria-hidden="true" className="mt-2 size-1.5 shrink-0 rounded-full bg-surface" />
              {item}
            </li>
          ))}
        </ul>
      </section>

      <section aria-labelledby="secoes-titulo">
        <h2 id="secoes-titulo" className="mb-5 text-[24px] text-ink">O que você encontra aqui</h2>
        <ul className="grid gap-4 sm:grid-cols-2 xl:grid-cols-3">
          {SECOES.map((s) => (
            <li key={s.para}>
              <Link to={s.para} className="group flex h-full items-start gap-4 rounded-[var(--radius-cartao)] border border-line bg-surface p-5 shadow-[var(--shadow-cartao)] transition-all duration-300 hover:-translate-y-0.5 hover:shadow-[var(--shadow-cartao-hover)]">
                <span className={`${s.cor} grid size-11 shrink-0 place-items-center rounded-[14px]`}>
                  <s.icone size={20} aria-hidden="true" strokeWidth={1.75} />
                </span>
                <span className="min-w-0">
                  <span className="block font-semibold text-ink group-hover:text-voce">{s.titulo}</span>
                  <span className="mt-1 block text-sm text-ink-60">{s.texto}</span>
                </span>
              </Link>
            </li>
          ))}
        </ul>
      </section>

      <section id="como-funciona" aria-labelledby="como-titulo" className="grid gap-6 md:grid-cols-2">
        <div>
          <h2 id="como-titulo" className="mb-5 text-[24px] text-ink">Como funciona</h2>
          <ol className="space-y-4">
            {[
              ['Informe sua nota ou escolha uma exploração', 'Digite sua nota de 0 a 1000 ou escolha uma área e uma dimensão para explorar.'],
              ['Selecione a edição e os filtros disponíveis', 'Cada edição publica recortes diferentes. A plataforma mostra só os que existem.'],
              ['Consulte os resultados agregados', 'Percentil, mediana e distribuição do grupo, calculados sobre os microdados.'],
              ['Entenda sua posição no grupo', 'Sua nota é lida dentro de quem fez a prova nas mesmas condições.'],
            ].map(([titulo, texto], i) => (
              <li key={titulo} className="flex gap-4">
                <span className="grid size-9 shrink-0 place-items-center rounded-full bg-voce-fraco font-display text-[15px] text-voce">{i + 1}</span>
                <span>
                  <span className="block font-semibold text-ink">{titulo}</span>
                  <span className="mt-0.5 block text-sm text-ink-60">{texto}</span>
                </span>
              </li>
            ))}
          </ol>
        </div>

        <div className="rounded-[var(--radius-cartao)] border border-line bg-surface p-6 shadow-[var(--shadow-cartao)]" aria-labelledby="privacidade-titulo">
          <h2 id="privacidade-titulo" className="mb-4 text-[24px] text-ink">Privacidade e transparência</h2>
          <ul className="space-y-3 text-sm text-ink-80">
            {[
              'Nenhuma resposta individual é exibida.',
              'Os resultados são sempre agregados.',
              'Grupos pequenos podem ter informações suprimidas.',
              'Não existe ranking de escolas.',
              'Não estimamos dados que a edição não publicou.',
            ].map((item) => (
              <li key={item} className="flex gap-3">
                <span aria-hidden="true" className="mt-2 size-1.5 shrink-0 rounded-full bg-coorte" />
                {item}
              </li>
            ))}
          </ul>
        </div>
      </section>

      <p className="prosa border-l-2 border-line-forte pl-4 text-sm text-ink-60">
        Projeto acadêmico, sem vínculo institucional com o INEP. Os dados vêm dos microdados públicos do ENEM. Os compromissos da agenda ficam guardados apenas neste navegador.
      </p>
    </div>
  );
}
