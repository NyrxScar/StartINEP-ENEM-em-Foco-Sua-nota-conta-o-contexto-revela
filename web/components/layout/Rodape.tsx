/**
 * `Rodape` — compacto: identidade, procedencia, limites e links, em tres faixas
 * de altura contida. Fica depois do conteudo, nunca competindo com ele.
 */

import { Link } from 'react-router-dom';

import { NAVEGACAO } from '@/components/layout/navegacao';

export default function Rodape() {
  return (
    <footer className="mt-auto border-t border-line bg-surface px-4 py-5 sm:px-7">
      <div className="flex flex-col gap-4 lg:flex-row lg:items-center lg:justify-between">
        <p className="flex flex-wrap items-baseline gap-x-3 text-sm">
          <span className="font-display font-semibold text-ink">StartINEP</span>
          <span className="text-ink-60">Sua nota conta, o contexto revela.</span>
        </p>

        <nav aria-label="Links do rodapé">
          <ul className="flex flex-wrap gap-x-4 gap-y-1 text-xs">
            {NAVEGACAO.map((item) => (
              <li key={item.para}>
                <Link to={item.para} className="text-ink-60 underline-offset-4 transition-colors hover:text-ink hover:underline">
                  {item.rotulo}
                </Link>
              </li>
            ))}
          </ul>
        </nav>
      </div>

      <div className="mt-3 flex flex-col gap-1 border-t border-line pt-3 text-xs text-ink-60 lg:flex-row lg:justify-between">
        <p>
          Dados agregados dos microdados públicos do ENEM (INEP/MEC, Licença Aberta). Projeto acadêmico, sem vínculo institucional com o INEP.
        </p>
        <p>Não identificamos participantes, não publicamos ranking de escolas e não divulgamos grupos pequenos.</p>
      </div>
    </footer>
  );
}
