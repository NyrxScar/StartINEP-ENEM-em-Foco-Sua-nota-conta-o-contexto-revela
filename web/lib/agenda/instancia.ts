/** Repositorio unico da agenda na aplicacao (localStorage deste navegador). */
import { criarRepositorioLocal } from '@/lib/agenda/armazenamento';

export const repositorioAgenda = criarRepositorioLocal();
