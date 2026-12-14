"""Testes do cache LRU de resultados analiticos (Incremento 6)."""

from __future__ import annotations

import threading
import time
from collections.abc import Iterator
from pathlib import Path

import pytest
from fastapi.testclient import TestClient

from fixtures_silver import escrever_silver
from radar_api.app import criar_app
from radar_api.cache import CacheResultados
from radar_api.config import Config
from radar_api.modelos import Recorte, RequisicaoAnalise

EDICAO = 2023
CORPO = {
    "edicao": EDICAO,
    "area": "cn",
    "nota": 375.0,
    "recorte": {"filtros": {"tipo_escola": "1"}},
}


def _silver(raiz: Path) -> None:
    escrever_silver(
        raiz,
        EDICAO,
        [{"nota_cn": float(i * 25), "tipo_escola": 1, "cor_raca": 1} for i in range(30)],
    )


@pytest.fixture
def cliente(tmp_path: Path) -> Iterator[TestClient]:
    _silver(tmp_path)
    with TestClient(criar_app(Config(silver_root=tmp_path, limiar_agregacao=25))) as c:
        yield c


# --------------------------------------------------------------------------- #
# Unidade                                                                     #
# --------------------------------------------------------------------------- #
def test_lru_descarta_a_entrada_menos_recente() -> None:
    cache = CacheResultados(2)
    cache.obter_ou_calcular("a", lambda: 1)
    cache.obter_ou_calcular("b", lambda: 2)
    cache.obter_ou_calcular("a", lambda: 99)  # toca "a": "b" vira a mais antiga
    cache.obter_ou_calcular("c", lambda: 3)  # expulsa "b"

    assert cache.obter_ou_calcular("a", lambda: 99) == (1, True)
    assert cache.obter_ou_calcular("b", lambda: 20) == (20, False)
    assert cache.estatisticas()["entradas"] == 2


def test_tamanho_zero_desliga_o_cache() -> None:
    cache = CacheResultados(0)
    chamadas: list[int] = []
    for _ in range(3):
        valor, acerto = cache.obter_ou_calcular("x", lambda: chamadas.append(1) or len(chamadas))
        assert acerto is False
    assert len(chamadas) == 3
    assert cache.habilitado is False


def test_excecao_nao_e_gravada() -> None:
    cache = CacheResultados(4)

    def falhar() -> int:
        raise ValueError("boom")

    with pytest.raises(ValueError):
        cache.obter_ou_calcular("k", falhar)
    assert cache.obter_ou_calcular("k", lambda: 7) == (7, False)


def test_chave_independe_da_ordem_dos_filtros() -> None:
    a = RequisicaoAnalise(
        edicao=2023,
        area="mt",
        nota=600,
        recorte=Recorte(filtros={"uf_prova": "SC", "renda_familiar": "B"}),
    )
    b = RequisicaoAnalise(
        edicao=2023,
        area="mt",
        nota=600,
        recorte=Recorte(filtros={"renda_familiar": "B", "uf_prova": "SC"}),
    )
    assert CacheResultados.chave("/v1/analise", a) == CacheResultados.chave("/v1/analise", b)
    c = a.model_copy(update={"nota": 601})
    assert CacheResultados.chave("/v1/analise", a) != CacheResultados.chave("/v1/analise", c)


def test_concorrencia_mantem_consistencia() -> None:
    cache = CacheResultados(8)
    erros: list[BaseException] = []

    def trabalhar(i: int) -> None:
        try:
            for j in range(200):
                chave = f"k{(i + j) % 12}"
                valor, _ = cache.obter_ou_calcular(chave, lambda chave=chave: chave.upper())
                assert valor == chave.upper()
        except BaseException as e:  # pragma: no cover - so em falha
            erros.append(e)

    threads = [threading.Thread(target=trabalhar, args=(i,)) for i in range(8)]
    for t in threads:
        t.start()
    for t in threads:
        t.join()
    assert not erros
    assert cache.estatisticas()["entradas"] <= 8


# --------------------------------------------------------------------------- #
# Integracao HTTP                                                             #
# --------------------------------------------------------------------------- #
def test_segunda_chamada_igual_vem_do_cache(cliente: TestClient) -> None:
    r1 = cliente.post("/v1/analise", json=CORPO)
    r2 = cliente.post("/v1/analise", json=CORPO)

    assert r1.status_code == r2.status_code == 200
    assert r1.headers["X-Cache"] == "MISS"
    assert r2.headers["X-Cache"] == "HIT"
    assert r1.json() == r2.json()
    assert cliente.get("/health").json()["cache"]["acertos"] == 1


def test_exploracao_e_comparacao_tambem_usam_cache(cliente: TestClient) -> None:
    exp = {"edicao": EDICAO, "area": "cn", "dimensao": "tipo_escola"}
    cmp_ = {"edicoes": [EDICAO], "area": "cn", "nota": 400.0}
    for rota, corpo in (("/v1/exploracao", exp), ("/v1/comparacao", cmp_)):
        assert cliente.post(rota, json=corpo).headers["X-Cache"] == "MISS"
        assert cliente.post(rota, json=corpo).headers["X-Cache"] == "HIT"


def test_erro_nao_e_cacheado(cliente: TestClient) -> None:
    corpo = {**CORPO, "edicao": 2099}
    r1 = cliente.post("/v1/analise", json=corpo)
    r2 = cliente.post("/v1/analise", json=corpo)
    assert r1.status_code == r2.status_code == 404
    assert cliente.get("/health").json()["cache"]["entradas"] == 0


def test_cache_desligado_nao_envia_cabecalho(tmp_path: Path) -> None:
    _silver(tmp_path)
    app = criar_app(Config(silver_root=tmp_path, limiar_agregacao=25, cache_tamanho=0))
    with TestClient(app) as c:
        r = c.post("/v1/analise", json=CORPO)
    assert r.status_code == 200
    assert "X-Cache" not in r.headers


def test_single_flight_calcula_uma_vez_sob_concorrencia() -> None:
    cache = CacheResultados(8)
    chamadas: list[int] = []
    liberar = threading.Event()

    def calcular_lento() -> str:
        chamadas.append(1)
        liberar.wait(timeout=5)
        return "valor"

    resultados: list[tuple[str, bool]] = []
    threads = [
        threading.Thread(
            target=lambda: resultados.append(cache.obter_ou_calcular("k", calcular_lento))
        )
        for _ in range(10)
    ]
    for t in threads:
        t.start()
    time.sleep(0.2)  # todas as threads chegam enquanto a primeira calcula
    liberar.set()
    for t in threads:
        t.join()

    assert len(chamadas) == 1
    assert all(valor == "valor" for valor, _ in resultados)
    assert sum(1 for _, acerto in resultados if not acerto) == 1


def test_single_flight_repete_se_o_dono_falhar() -> None:
    cache = CacheResultados(8)
    comecou = threading.Event()
    liberar = threading.Event()

    def falhar() -> str:
        comecou.set()
        liberar.wait(timeout=5)
        raise RuntimeError("falha no dono")

    erros: list[BaseException] = []

    def dono() -> None:
        try:
            cache.obter_ou_calcular("k", falhar)
        except RuntimeError as e:
            erros.append(e)

    t = threading.Thread(target=dono)
    t.start()
    comecou.wait(timeout=5)
    saida: list[tuple[str, bool]] = []
    t2 = threading.Thread(target=lambda: saida.append(cache.obter_ou_calcular("k", lambda: "ok")))
    t2.start()
    time.sleep(0.1)
    liberar.set()
    t.join()
    t2.join()

    assert len(erros) == 1
    assert saida == [("ok", False)]
