"""benchmark_consulta.py — Experimento de desempenho do Incremento 6 (itens 9–12).

Mede a consulta representativa do Radar ENEM, ``POST /v1/analise``: o percentil
de uma nota de Matemática dentro de um recorte socioeconômico (renda familiar +
tipo de escola), sem filtro de UF. Sem UF não há partition pruning por estado,
então a consulta varre a edição inteira e é a rota mais cara do produto.

Fases:
  1. Sequencial: N execuções idênticas (padrão 5), com o tempo de cada uma e o
     cabeçalho X-Cache.
  2. Rajada: R requisições em T threads (padrão 50/10), alternando 5 recortes
     socioeconômicos diferentes, como 5 usuários repetindo as consultas mais
     comuns. Mede throughput, média e p95.

Uso (só biblioteca padrão):
    python3 ops/desempenho/benchmark_consulta.py [BASE_URL] [rotulo]
"""

import json
import os
import statistics
import sys
import time
import urllib.error
import urllib.request
from concurrent.futures import ThreadPoolExecutor

BASE = (sys.argv[1] if len(sys.argv) > 1 else "http://127.0.0.1:8000").rstrip("/")
ROTULO = sys.argv[2] if len(sys.argv) > 2 else "execucao"
EDICAO = int(os.environ.get("EDICAO", "2023"))
N_SEQ = int(os.environ.get("N_SEQ", "5"))
N_RAJADA = int(os.environ.get("N_RAJADA", "50"))
THREADS = int(os.environ.get("THREADS", "10"))

CONSULTA = {
    "edicao": EDICAO,
    "area": "mt",
    "nota": 650,
    "recorte": {"filtros": {"renda_familiar": "B", "tipo_escola": "2"}},
}
VARIANTES = [
    {**CONSULTA, "recorte": {"filtros": {"renda_familiar": r, "tipo_escola": "2"}}}
    for r in ("A", "B", "C", "D", "E")
]


def post(corpo):
    dados = json.dumps(corpo).encode()
    req = urllib.request.Request(
        BASE + "/v1/analise", data=dados, headers={"content-type": "application/json"}
    )
    t0 = time.perf_counter()
    try:
        with urllib.request.urlopen(req, timeout=60) as r:
            r.read()
            return r.status, (time.perf_counter() - t0) * 1000, r.headers.get("X-Cache", "-")
    except urllib.error.HTTPError as e:
        return e.code, (time.perf_counter() - t0) * 1000, "-"
    except Exception:
        return 0, (time.perf_counter() - t0) * 1000, "-"


print(f"== {ROTULO} | alvo {BASE} | POST /v1/analise")
print(f"   consulta: {json.dumps(CONSULTA, ensure_ascii=False)}")
seq = []
for i in range(1, N_SEQ + 1):
    status, ms, cache = post(CONSULTA)
    seq.append(ms)
    print(f"   exec {i}: HTTP {status} | {ms:8.1f} ms | X-Cache: {cache}")
print(
    f"   sequencial: média {statistics.mean(seq):.1f} ms | mediana {statistics.median(seq):.1f} ms"
    f" | 1ª {seq[0]:.1f} ms | demais (média) {statistics.mean(seq[1:] or seq):.1f} ms"
)

inicio = time.perf_counter()
with ThreadPoolExecutor(max_workers=THREADS) as ex:
    res = list(ex.map(lambda i: post(VARIANTES[i % len(VARIANTES)]), range(N_RAJADA)))
dur = time.perf_counter() - inicio
tempos = sorted(ms for _, ms, _ in res)
codigos = {}
for s, _, _ in res:
    codigos[s] = codigos.get(s, 0) + 1
hits = sum(1 for *_, c in res if c == "HIT")
p95 = tempos[min(len(tempos) - 1, int(len(tempos) * 0.95))]
print(
    f"   rajada {N_RAJADA} reqs / {THREADS} threads: {dur:.2f} s ({N_RAJADA / dur:.1f} req/s)"
    f" | média {statistics.mean(tempos):.1f} ms | p95 {p95:.1f} ms | máx {tempos[-1]:.1f} ms"
    f" | HTTP {dict(sorted(codigos.items()))} | HITs {hits}"
)
