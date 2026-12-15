#!/usr/bin/env bash
# Experimento Antes × Depois do Incremento 6 (itens 10–12 do checklist).
#
# ANTES  = imagem da API SEM cache   (RADAR_CACHE_TAMANHO=0, mesmo código do main)
# DEPOIS = imagem da API COM cache   (RADAR_CACHE_TAMANHO=256, padrão)
# As duas rodam com os MESMOS limites do Azure Container Apps (0,5 vCPU / 1 GiB)
# sobre a mesma silver, montada read-only.
#
# Uso:  SILVER=$PWD/data/silver_escala ops/desempenho/experimento_docker.sh > saida.txt
#       (Docker via snap: rode dentro de `sg docker -c "..."`)
set -euo pipefail
export LC_ALL=C
TMPD=$(mktemp -d)
# Docker via snap não escreve direto em arquivos redirecionados (AppArmor), só em
# pipes: toda saída do cliente docker passa por `| cat`.
cd "$(dirname "$0")/../.."
SILVER="${SILVER:-$PWD/data/silver}"
IMG=radar-api:inc6
PORTA=18000

echo "# Experimento Incremento 6 — $(date -Iseconds)"
echo "# Host: $(nproc) CPUs, $(free -h | awk '/Mem:/{print $2}') RAM | silver: $SILVER ($(du -sh "$SILVER" | cut -f1), $(find "$SILVER" -name '*.parquet' | wc -l) arquivos Parquet)"
docker build -q -t "$IMG" api/ >/dev/null
echo "# Imagem: $IMG ($(docker image inspect "$IMG" --format '{{.Id}}' | cut -c8-19))"

rodar() {
  local rotulo=$1 cache=$2
  docker rm -f radar-bench >/dev/null 2>&1 || true
  docker run -d --name radar-bench --cpus 0.5 --memory 1g --read-only --tmpfs /tmp --cap-drop ALL \
    -e RADAR_CACHE_TAMANHO="$cache" -e RADAR_AMBIENTE_REFERENCIA=bench-docker \
    -v "$SILVER":/data/silver:ro -p 127.0.0.1:$PORTA:8000 "$IMG" >/dev/null
  until curl -sf "http://127.0.0.1:$PORTA/health" >/dev/null; do sleep 0.5; done
  echo
  echo "################ $rotulo (RADAR_CACHE_TAMANHO=$cache) ################"
  echo "-- docker stats em repouso"
  docker stats --no-stream --format "table {{.Name}}\t{{.CPUPerc}}\t{{.MemUsage}}\t{{.NetIO}}" radar-bench | cat
  # coleta docker stats em paralelo durante o benchmark
  ( while true; do docker stats --no-stream --format "{{.CPUPerc}}\t{{.MemUsage}}\t{{.NetIO}}" radar-bench </dev/null 2>/dev/null | cat; done ) > "$TMPD/stats-$cache.txt" &
  local coletor=$!
  python3 ops/desempenho/benchmark_consulta.py "http://127.0.0.1:$PORTA" "$rotulo"
  kill $coletor 2>/dev/null; wait $coletor 2>/dev/null || true
  echo "-- docker stats durante o benchmark (pico de CPU e de memória)"
  echo "   amostras: $(wc -l < "$TMPD/stats-$cache.txt") (CPU% | MEM | NET I/O)"
  sort -t$'\t' -k1 -g -r "$TMPD/stats-$cache.txt" | head -1 | sed 's/^/   pico CPU: /'
  sort -t$'\t' -k2 -h -r "$TMPD/stats-$cache.txt" | head -1 | sed 's/^/   pico MEM: /'
  echo "-- /health (estatísticas do cache)"
  curl -s "http://127.0.0.1:$PORTA/health"; echo
  echo "-- docker logs (últimas 4 linhas)"
  docker logs --tail 4 radar-bench 2>&1 | cat
  docker rm -f radar-bench >/dev/null
}

rodar "ANTES — sem cache" 0
rodar "DEPOIS — com cache LRU" 256
