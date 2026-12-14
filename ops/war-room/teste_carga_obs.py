"""teste_carga_obs.py — Rajada concorrente mista (200 requisições / 10 threads).

Operação War Room, Desafio 2.1 (Item 5). Só biblioteca padrão do Python.

Uso:
    python3 ops/war-room/teste_carga_obs.py                      # API local (127.0.0.1:8000)
    python3 ops/war-room/teste_carga_obs.py https://<url-da-api> # API pública

Mistura rotas válidas (2xx) e inválidas (4xx) para provar que a aplicação
continua observável sob pressão: os erros precisam aparecer nos logs.
"""

import os
import statistics
import sys
import time
import urllib.error
import urllib.request
from concurrent.futures import ThreadPoolExecutor

BASE_URL = (sys.argv[1] if len(sys.argv) > 1 else os.environ.get("BASE_URL", "http://127.0.0.1:8000")).rstrip("/")
TOTAL = int(os.environ.get("TOTAL", "200"))
THREADS = int(os.environ.get("THREADS", "10"))

ROTAS = [
    "/health",                         # 200: liveness/readiness
    "/v1/edicoes",                     # 200: rota principal (catálogo)
    "/v1/edicoes/2023/capacidade",     # 200 local / 404 se a edição não existir
    "/rota-inexistente-404",           # 404 proposital
    "/v1/edicoes/abc/capacidade",      # 422 proposital (validação)
]


def chamar(i):
    rota = ROTAS[i % len(ROTAS)]
    t0 = time.perf_counter()
    try:
        with urllib.request.urlopen(BASE_URL + rota, timeout=10) as r:
            r.read()
            return (r.status, (time.perf_counter() - t0) * 1000)
    except urllib.error.HTTPError as e:
        return (e.code, (time.perf_counter() - t0) * 1000)
    except Exception:
        return (0, (time.perf_counter() - t0) * 1000)  # 0 = timeout/conexão recusada


inicio = time.perf_counter()
with ThreadPoolExecutor(max_workers=THREADS) as ex:
    resultados = list(ex.map(chamar, range(TOTAL)))
duracao = time.perf_counter() - inicio

status_count = {}
for code, _ in resultados:
    status_count[code] = status_count.get(code, 0) + 1
tempos = sorted(t for _, t in resultados)
p95 = tempos[int(len(tempos) * 0.95)]
faixas = {"2xx": 0, "4xx": 0, "5xx": 0, "falha": 0}
for code, n in status_count.items():
    chave = f"{code // 100}xx" if code else "falha"
    faixas[chave] = faixas.get(chave, 0) + n

print(f"Alvo: {BASE_URL} | {TOTAL} reqs / {THREADS} threads em {duracao:.2f}s ({TOTAL / duracao:.1f} req/s)")
print("Status HTTP:", dict(sorted(status_count.items())))
print("Faixas:", faixas)
print(f"Media: {statistics.mean(tempos):.1f} ms | p95: {p95:.1f} ms | Max: {max(tempos):.1f} ms")
