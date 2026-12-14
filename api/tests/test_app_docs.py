"""RADAR_DOCS_HABILITADO liga/desliga /docs, /redoc e /openapi.json.

Auditoria anti-BOLA (Operacao Blindagem): em producao a documentacao
interativa nao deve publicar o esquema da API.
"""

from __future__ import annotations

from pathlib import Path

import pytest
from fastapi.testclient import TestClient

from radar_api.app import criar_app
from radar_api.config import Config

ROTAS_DOCS = ("/docs", "/redoc", "/openapi.json")


@pytest.mark.parametrize("rota", ROTAS_DOCS)
def test_docs_habilitado_por_padrao(tmp_path: Path, rota: str) -> None:
    with TestClient(criar_app(Config(silver_root=tmp_path))) as cliente:
        assert cliente.get(rota).status_code == 200


@pytest.mark.parametrize("rota", ROTAS_DOCS)
def test_docs_desligado_responde_404(tmp_path: Path, rota: str) -> None:
    config = Config(silver_root=tmp_path, docs_habilitado=False)
    with TestClient(criar_app(config)) as cliente:
        assert cliente.get(rota).status_code == 404
        # As rotas de negocio continuam no ar.
        assert cliente.get("/health").status_code in (200, 503)


def test_docs_desligado_via_ambiente(tmp_path: Path, monkeypatch: pytest.MonkeyPatch) -> None:
    monkeypatch.setenv("RADAR_DOCS_HABILITADO", "false")
    assert Config(silver_root=tmp_path).docs_habilitado is False
