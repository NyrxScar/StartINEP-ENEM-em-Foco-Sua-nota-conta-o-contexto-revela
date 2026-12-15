"""Cache LRU de resultados analiticos (Incremento 6 — melhoria de desempenho).

As rotas analiticas (``/v1/analise``, ``/v1/exploracao`` e ``/v1/comparacao``)
sao funcoes deterministicas da requisicao e da *silver*. Em producao a *silver*
e imutavel durante a vida do processo: ela esta embutida na imagem
(``radar-api-comdados``) ou montada ``:ro``. Por isso o mesmo pedido sempre
gera a mesma resposta, e a varredura DuckDB pode ser feita uma vez so.

Decisoes:

* **Chave canonica.** A chave e a rota mais o JSON da requisicao com chaves
  ordenadas. Assim ``{"uf_prova": "SC", "renda_familiar": "B"}`` e a mesma
  ordem invertida caem na mesma entrada.
* **So sucesso entra no cache.** Excecoes (404, 409, 422...) atravessam o
  cache sem serem gravadas.
* **Limite por quantidade (LRU).** ``RADAR_CACHE_TAMANHO`` entradas, padrao
  256. Cada resultado tem poucos kB, entao o teto de memoria fica em poucos MB.
  ``0`` desliga o cache (usado para medir a linha de base).
* **Invalidacao.** Trocar a *silver* exige um novo deploy ou reinicio do
  contêiner, e o cache nasce vazio em cada processo.
* **Thread-safe.** Os handlers sincronos rodam no *threadpool* do FastAPI;
  um ``Lock`` protege o ``OrderedDict``. A consulta em si roda fora do lock.
* **Single-flight.** Requisicoes iguais e simultaneas esperam o calculo que ja
  esta em andamento, em vez de repetir a mesma varredura (achado do experimento
  do Incremento 6: sem isso, 10 usuarios no mesmo recorte frio geravam 10
  varreduras e o p95 nao melhorava).
"""

from __future__ import annotations

import json
import threading
from collections import OrderedDict
from collections.abc import Callable
from typing import Any, TypeVar

from pydantic import BaseModel

T = TypeVar("T")


class CacheResultados:
    """Cache LRU em memoria, limitado por numero de entradas."""

    def __init__(self, tamanho: int) -> None:
        self._tamanho = max(0, int(tamanho))
        self._dados: OrderedDict[str, Any] = OrderedDict()
        self._lock = threading.Lock()
        self._em_voo: dict[str, threading.Event] = {}
        self.acertos = 0
        self.falhas = 0

    @property
    def habilitado(self) -> bool:
        return self._tamanho > 0

    @staticmethod
    def chave(rota: str, requisicao: BaseModel) -> str:
        """Chave canonica: rota + JSON da requisicao com chaves ordenadas."""
        corpo = json.dumps(requisicao.model_dump(mode="json"), sort_keys=True)
        return f"{rota}|{corpo}"

    def obter_ou_calcular(self, chave: str, calcular: Callable[[], T]) -> tuple[T, bool]:
        """Devolve ``(valor, veio_do_cache)``; calcula e grava em caso de falha.

        *Single-flight*: se outra thread ja esta calculando a mesma chave, esta
        espera o resultado dela em vez de repetir a varredura (evita o *cache
        stampede* quando varios usuarios pedem o mesmo recorte ao mesmo tempo).
        Se o calculo da outra thread falhar, esta tenta de novo por conta propria.
        """
        if not self.habilitado:
            return calcular(), False
        while True:
            with self._lock:
                if chave in self._dados:
                    self._dados.move_to_end(chave)
                    self.acertos += 1
                    return self._dados[chave], True
                evento = self._em_voo.get(chave)
                if evento is None:
                    self._em_voo[chave] = threading.Event()
                    break  # esta thread e a dona do calculo
            evento.wait()  # outra thread calcula; ao acordar, reconsulta o cache
        try:
            valor = calcular()  # fora do lock: a consulta DuckDB pode levar segundos
            with self._lock:
                self.falhas += 1
                self._dados[chave] = valor
                self._dados.move_to_end(chave)
                while len(self._dados) > self._tamanho:
                    self._dados.popitem(last=False)
            return valor, False
        finally:
            with self._lock:
                self._em_voo.pop(chave).set()

    def estatisticas(self) -> dict[str, int]:
        with self._lock:
            return {
                "tamanho_maximo": self._tamanho,
                "entradas": len(self._dados),
                "acertos": self.acertos,
                "falhas": self.falhas,
            }
