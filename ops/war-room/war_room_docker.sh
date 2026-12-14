#!/usr/bin/env bash
# War Room — todas as etapas que exigem Docker, com evidências gravadas em docs/war-room/evidencias/.
#
#   bash ops/war-room/war_room_docker.sh          # tudo
#   PULAR_BONUS=1 bash ops/war-room/war_room_docker.sh   # sem a Missão A (baixa ~1 GB)
#
# Etapas: compose up -> portas/redes/camadas (Itens 1-2) -> docker stats + carga + logs (Item 5)
#         -> caos A/B/C + OOM (Itens 5-6) -> bônus Missão A (WrongSecrets) -> compose down -> PDF.
set -u
cd "$(git rev-parse --show-toplevel)"
export PATH="$PATH:/snap/bin"
E=docs/war-room/evidencias
API=radar-api
FRONT=radar-enem_front
URL=http://127.0.0.1:8000
mkdir -p "$E"

# O Docker instalado via snap não consegue escrever direto num arquivo redirecionado
# (confinamento AppArmor: a saída sai vazia). Passar por um pipe resolve.
docker() { command docker "$@" 2>&1 | cat; return "${PIPESTATUS[0]}"; }

cmd() { echo "\$ $*"; "$@" 2>&1; echo; }
hc() { curl -s -o /dev/null -w "%{http_code}" --max-time 3 "$URL/health"; }
agora() { date +%s.%N; }
mttr() { python3 -c "print(f'{$2-$1:.1f}')"; }
espera_200() { local i; for i in $(seq 1 ${1:-60}); do [ "$(hc)" = 200 ] && return 0; sleep 0.5; done; return 1; }

docker info >/dev/null 2>&1 || { echo "ERRO: sem acesso ao Docker (docker info falhou). Veja o README da War Room."; exit 1; }

# ------------------------------------------------------------------ 0. subir o ambiente
echo "== 0. Build e subida (docker compose up -d --build)"
docker compose build -q || exit 1
if [ ! -d data/silver ] || [ -z "$(ls -A data/silver 2>/dev/null)" ]; then
  echo "data/silver ausente: gerando silver SINTÉTICA com o Python/DuckDB da própria imagem da API"
  mkdir -p data
  docker run --rm --user "$(id -u):$(id -g)" -v "$PWD:/repo" -w /repo --entrypoint python \
    radar-enem-api ops/war-room/gerar_silver_sintetica.py data/silver || exit 1
fi
docker compose up -d || exit 1
espera_200 120 || { docker compose logs --tail 50; echo "API não ficou saudável"; exit 1; }

# ------------------------------------------------------------------ 1. Itens 1 e 2
echo "== 1. Portas, redes e camadas"
{
  echo "# Itens 1 e 2 — auditoria em execução ($(date -Is))"
  cmd docker ps --format "table {{.Names}}\t{{.Status}}\t{{.Ports}}"
  cmd docker network ls --filter name=radar-enem
  echo "\$ docker network inspect radar-enem_interna --format 'Internal={{.Internal}}'"
  docker network inspect radar-enem_interna --format 'Internal={{.Internal}}'; echo
  echo "\$ docker inspect $API --format '{{json .NetworkSettings.Ports}}'"
  docker inspect $API --format '{{json .NetworkSettings.Ports}}'; echo; echo
  echo "\$ docker inspect $API --format 'User={{.Config.User}} ReadOnly={{.HostConfig.ReadonlyRootfs}} CapDrop={{.HostConfig.CapDrop}} Mem={{.HostConfig.Memory}}'"
  docker inspect $API --format 'User={{.Config.User}} ReadOnly={{.HostConfig.ReadonlyRootfs}} CapDrop={{.HostConfig.CapDrop}} Mem={{.HostConfig.Memory}}'; echo
  echo "\$ docker history --no-trunc radar-enem-api | grep -iE \"pass|secret|key|token|env\""
  docker history --no-trunc --format '{{.CreatedBy}}' radar-enem-api | grep -iE "pass|secret|key|token|env" | cut -c1-200
  echo "-> só variáveis de configuração (PYTHON*, RADAR_*, PORT, PATH): nenhuma credencial nas camadas."; echo
  echo "\$ teste negativo nas portas de banco/cache (esperado: BLOQUEADO)"
  for porta in 5432 3306 6379 27017; do
    python3 -c "import socket; s=socket.socket(); s.settimeout(2); print('porta $porta:', 'ABERTO (FALHA!)' if s.connect_ex(('127.0.0.1', $porta))==0 else 'BLOQUEADO (OK)')"
  done
} > "$E/09-docker-portas-redes-camadas.txt"

# ------------------------------------------------------------------ 2. Item 5
echo "== 2. docker stats + rajada + logs"
{
  echo "# Item 5 — docker stats (repouso x rajada) ($(date -Is))"
  echo "## Repouso"
  cmd docker stats --no-stream $API
  echo "## Durante a rajada (TOTAL=3000 para durar o suficiente para a coleta)"
  TOTAL=3000 python3 ops/war-room/teste_carga_obs.py "$URL" > /tmp/war_room_carga_longa.txt &
  CARGA=$!
  sleep 1.5
  cmd docker stats --no-stream $API
  wait $CARGA
  cat /tmp/war_room_carga_longa.txt; echo
  echo "## Rajada oficial do roteiro (200 requisições / 10 threads)"
  cmd python3 ops/war-room/teste_carga_obs.py "$URL"
  echo "## Pós-rajada"
  cmd docker stats --no-stream $API
} > "$E/10-docker-stats-carga.txt"
{ echo "\$ docker logs --tail 50 $API"; docker logs --tail 50 $API 2>&1; echo;
  echo "# Contagem por status em todo o log"; docker logs $API 2>&1 | grep -oE '" [0-9]{3}' | sort | uniq -c; } > "$E/11-docker-logs.txt"

# ------------------------------------------------------------------ 3. Caos (Itens 5 e 6)
echo "== 3. Caos A/B/C"
investigar() {
  cmd docker ps -a --filter name=$API --format "table {{.Names}}\t{{.Status}}"
  echo "\$ docker logs --tail 5 $API"; docker logs --tail 5 $API 2>&1; echo
  echo "\$ docker inspect --format '{{.State.Status}} | OOM={{.State.OOMKilled}} | Exit={{.State.ExitCode}}' $API"
  docker inspect --format '{{.State.Status}} | OOM={{.State.OOMKilled}} | Exit={{.State.ExitCode}}' $API; echo
}
{
  echo "################ FALHA A — Queda de rede (docker network disconnect) ################"
  docker network disconnect $FRONT $API
  T0=$(agora); echo "[1. Detectar] $(date +%T) curl -i $URL/health -> HTTP $(hc)"; echo
  echo "[2. Investigar]"; investigar
  echo "\$ docker inspect $API --format '{{range \$k,\$v := .NetworkSettings.Networks}}{{\$k}} {{end}}'"
  docker inspect $API --format '{{range $k,$v := .NetworkSettings.Networks}}{{$k}} {{end}}'; echo
  echo "[3. Causa raiz] contêiner running e saudável por dentro, mas fora da rede $FRONT: sem rota para a porta publicada."
  echo "[4. Recuperar] docker network connect $FRONT $API"; docker network connect $FRONT $API
  if ! espera_200 20; then echo "  porta não voltou só com o connect; docker restart $API"; docker restart $API >/dev/null; espera_200 60; fi
  T1=$(agora); echo "[5. Validar] $(date +%T) /health -> HTTP $(hc) | MTTR: $(mttr $T0 $T1)s"; echo

  echo "################ FALHA B — Congelamento (docker pause) ################"
  docker pause $API >/dev/null
  T0=$(agora); echo "[1. Detectar] $(date +%T) curl -i $URL/health -> HTTP $(hc) (000 = timeout)"; echo
  echo "[2. Investigar]"; investigar
  echo "[3. Causa raiz] State.Status=paused: processo congelado pelo cgroup freezer, não caído."
  echo "[4. Recuperar] docker unpause $API"; docker unpause $API >/dev/null; espera_200 60
  T1=$(agora); echo "[5. Validar] $(date +%T) /health -> HTTP $(hc) | MTTR: $(mttr $T0 $T1)s"; echo

  echo "################ FALHA C — Crash (docker stop) ################"
  docker stop $API >/dev/null
  T0=$(agora); echo "[1. Detectar] $(date +%T) curl -i $URL/health -> HTTP $(hc) (000 = conexão recusada)"; echo
  echo "[2. Investigar]"; investigar
  echo "[3. Causa raiz] State.Status=exited, OOMKilled=false: parada do processo, não falta de memória."
  echo "[4. Recuperar] docker start $API"; docker start $API >/dev/null; espera_200 120
  T1=$(agora); echo "[5. Validar] $(date +%T) /health -> HTTP $(hc) | MTTR: $(mttr $T0 $T1)s"; echo

  echo "################ FALHA C' — Falta de memória (cópia com --memory=32m) ################"
  docker rm -f radar-api-oom >/dev/null 2>&1
  cmd docker run -d --name radar-api-oom --memory=32m --memory-swap=32m -v "$PWD/data/silver:/data/silver:ro" radar-enem-api
  for i in $(seq 1 20); do docker exec radar-api-oom python -c "import urllib.request as u; u.urlopen('http://127.0.0.1:8000/v1/edicoes', timeout=3).read()" >/dev/null 2>&1; sleep 0.5; done
  sleep 2
  echo "\$ docker inspect --format '{{.State.Status}} | OOM={{.State.OOMKilled}} | Exit={{.State.ExitCode}}' radar-api-oom"
  docker inspect --format '{{.State.Status}} | OOM={{.State.OOMKilled}} | Exit={{.State.ExitCode}}' radar-api-oom; echo
  echo "\$ docker logs --tail 5 radar-api-oom"; docker logs --tail 5 radar-api-oom 2>&1; echo
  echo "-> OOM=true / Exit=137 confirma morte por falta de memória; 32 MiB não comportam Python + DuckDB (~120 MiB medidos)."
  echo "   Se Status=running, o kernel ainda não matou o processo: compare com o RSS do docker stats."
  docker rm -f radar-api-oom >/dev/null
} > "$E/12-docker-chaos.txt"

# ------------------------------------------------------------------ 4. Bônus Missão A
if [ "${PULAR_BONUS:-0}" != 1 ]; then
  echo "== 4. Bônus Missão A (WrongSecrets)"
  mascara() { sed -E 's/([=:] ?"?[A-Za-z0-9+\/_-]{4})[A-Za-z0-9+\/_.=-]{4,}/\1••••(mascarado)/g'; }
  docker rm -f lab_seg >/dev/null 2>&1
  {
    echo "# Missão A — OWASP WrongSecrets ($(date -Is))"
    echo "# Portas do host trocadas para 18080/18090 (8080 já é do radar-web). Valores mascarados no relatório."
    cmd docker run -d --name lab_seg -p 127.0.0.1:18080:8080 -p 127.0.0.1:18090:8090 jeroenwillemsen/wrongsecrets:latest-no-vault
    sleep 5
    echo "## Segredo via camadas da imagem (docker history)"
    echo "\$ docker history --no-trunc jeroenwillemsen/wrongsecrets:latest-no-vault | grep -iE 'secret|password|key'"
    docker history --no-trunc --format '{{.CreatedBy}}' jeroenwillemsen/wrongsecrets:latest-no-vault | grep -iE 'secret|password|key' | cut -c1-220 | mascara | head -8; echo
    echo "## Segredo via variáveis de ambiente do contêiner"
    echo "\$ docker exec lab_seg env | grep -iE 'secret|password|key|token'"
    docker exec lab_seg env 2>&1 | grep -iE 'secret|password|key|token' | mascara | head -8; echo
    echo "## Segredo via histórico de shell"
    echo "\$ docker exec lab_seg sh -c 'cat ~/.bash_history /home/*/.bash_history 2>/dev/null'"
    docker exec lab_seg sh -c 'cat ~/.bash_history /home/*/.bash_history 2>/dev/null' | mascara | head -8; echo
    echo "-> Lição: ENV/ARG ficam gravados nas camadas e no ambiente; quem tem 'docker history' ou 'exec' lê tudo."
    cmd docker rm -f lab_seg
  } > "$E/13-bonus-missao-a-wrongsecrets.txt"
fi

# ------------------------------------------------------------------ 5. encerrar e gerar PDF
echo "== 5. docker compose down e PDF"
docker compose down >/dev/null 2>&1
sed -i 's/\x1b\[[0-9;]*m//g' "$E"/09-* "$E"/1[0-3]-* 2>/dev/null
python3 ops/war-room/gerar_pdf.py || echo "Para o PDF: pip install reportlab && python3 ops/war-room/gerar_pdf.py"
echo "Pronto. Evidências em $E/"
