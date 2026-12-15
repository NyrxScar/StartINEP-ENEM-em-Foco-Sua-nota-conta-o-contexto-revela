# RUNBOOK — Radar ENEM (produção)

Documento operacional único do Radar ENEM: o que é o serviço, como subir, como saber se está saudável, onde ver logs, o que fazer quando cair e como voltar uma versão. Os procedimentos detalhados de segurança e de incidente da War Room estão em [docs/war-room/RUNBOOK.md](docs/war-room/RUNBOOK.md); este arquivo é o ponto de entrada.

## 1. Descrição do serviço

| Item | Valor |
|---|---|
| O que faz | Posiciona a nota de um participante do ENEM dentro de um recorte comparável (UF, renda, tipo de escola…) com base nos microdados públicos do INEP. Só devolve agregados k-anonimizados (limiar 25). |
| Site | https://radar-web.kindbeach-0c4857e4.southafricanorth.azurecontainerapps.io |
| API | https://radar-api.kindbeach-0c4857e4.southafricanorth.azurecontainerapps.io |
| Health check | `GET /health` na API → `200 {"status":"ok","silver_acessivel":true,...}` |
| Provedor / modelo | Microsoft Azure (Azure for Students), **Azure Container Apps** (PaaS de contêineres, ambiente *Consumption*), região `southafricanorth` |
| Componentes | `radar-web` (nginx, React estático), `radar-api` (FastAPI + DuckDB, silver Parquet embutida na imagem), ACR `radarenem2026` (imagens), Log Analytics (logs do ambiente) |
| Grupo de recursos | `rg-radar-enem` |
| Dono operacional | Admin/Ops (Nyrx) — ver matriz IAM em [docs/war-room/RELATORIO.md](docs/war-room/RELATORIO.md#item-4--matriz-iam-menor-privilégio) |

## 2. Pré-requisitos

- Azure CLI ≥ 2.60 com a extensão `containerapp` (`az extension add -n containerapp --upgrade`) e `az login` feito por quem tem o papel Admin/Ops.
- Docker 24+ (o `az acr build` é bloqueado no plano estudante; o build é local + `docker push`).
- Arquivo local `.azure-deploy-vars.sh` (fora do Git, listado no `.gitignore`) com `RG`, `ACR`, `API_APP`, `WEB_APP`, `API_URL`, `WEB_URL`.
- Para desenvolvimento: Python 3.12+, Node 20+.
- Para publicar a API: a **silver real** em `data/silver` (6 edições, ~167 MB). O `deploy.sh` aborta se encontrar uma silver sintética.
- Barreira de segredos ativa no clone: `git config core.hooksPath .githooks`.

## 3. Variáveis de ambiente (sem valores secretos)

Modelo em [.env.example](.env.example). A API **não usa nenhuma credencial**; os únicos segredos do projeto são de deploy (senha do ACR), e ficam no `.azure-deploy-vars.sh` local e nos *secrets* do Container Apps/GitHub Actions.

| Variável | Onde | Produção | Função |
|---|---|---|---|
| `RADAR_SILVER_ROOT` | API | `/data/silver` | Raiz da camada silver (Parquet particionado) |
| `RADAR_LIMIAR_AGREGACAO` | API | `25` | k-anonimato: grupos menores são suprimidos |
| `RADAR_CACHE_TAMANHO` | API | `256` | Entradas do cache LRU de resultados (0 desliga) — Incremento 6 |
| `RADAR_DOCS_HABILITADO` | API | `false` | Desliga `/docs`, `/redoc`, `/openapi.json` |
| `RADAR_CORS_ORIGENS` | API | URL do site | Origens que o navegador pode usar |
| `RADAR_AMBIENTE_REFERENCIA` | API | `azure` | Rótulo exibido no `/health` |
| `RADAR_ML_HABILITADO` | API | `false` | Modelo de ML opcional |
| `PORT` | API | `8000` | Porta do uvicorn |
| `VITE_API_URL` | Site (build) | URL da API | Fixada no build da imagem `radar-web` |
| `ACR_LOGIN_SERVER`, `ACR_USERNAME`, `ACR_PASSWORD` | GitHub Actions (*secrets*) | — | Push de imagens pelo workflow de atualização de dados |

## 4. Inicialização

**Local, com contêineres (segregação de rede e FS read-only):**
```bash
cp .env.example .env              # opcional; nada obrigatório
docker compose up -d --build      # site http://127.0.0.1:8080 · API http://127.0.0.1:8000
```
**Local, sem contêiner:** ver [COMO_RODAR.md](COMO_RODAR.md).

**Produção (Azure):**
```bash
source .azure-deploy-vars.sh
./deploy.sh status      # o que está no ar (não muda nada)
./deploy.sh api         # build + push + update da API (silver embutida); versão vN automática
./deploy.sh web         # build + push + update do site
```

## 5. Portas expostas

| Porta | Onde | Exposição |
|---|---|---|
| 443 (HTTPS) | Ingress do Container Apps → `radar-web:8080` e `radar-api:8000` | Pública (TLS gerenciado pela Microsoft; HTTP 80 → 301 para HTTPS) |
| 8000 / 8080 | Contêineres | Só atrás do ingress; não acessíveis diretamente (testado: fechadas) |
| 127.0.0.1:8000 / 127.0.0.1:8080 | `docker compose` local | Só loopback |
| 22, 5432, 3306, 6379, 27017 | — | **Não existem**: não há SSH, banco nem cache (testado: fechadas) |

## 6. Health check

```bash
curl -s -w '\n%{http_code}\n' "$API_URL/health"
# 200 {"status":"ok","silver_acessivel":true,"edicoes":[2020,...,2025],"cache":{...}}
# 503 {"status":"degradado","silver_acessivel":false} -> processo vivo, dados ausentes: NÃO reiniciar (ver §9)
curl -s -o /dev/null -w '%{http_code}\n' "$WEB_URL/"      # 200
```
O `HEALTHCHECK` da imagem considera 200 e 503 saudáveis (*liveness*); a diferença entre os dois é sinal de *readiness*.

## 7. Logs

```bash
az containerapp logs show -n "$API_APP" -g "$RG" --tail 100            # últimas linhas
az containerapp logs show -n "$API_APP" -g "$RG" --follow              # ao vivo
az containerapp logs show -n "$API_APP" -g "$RG" --type system         # eventos da plataforma (restart, OOM, escala)
docker logs --tail 50 radar-api                                         # local
```
Consulta KQL no Log Analytics (portal → ambiente → Logs):
```kusto
ContainerAppConsoleLogs_CL
| where ContainerAppName_s == "radar-api" and TimeGenerated > ago(1h)
| where Log_s has " 500 " or Log_s has " 503 "
| project TimeGenerated, Log_s
```

## 8. Monitoramento e alertas

| Sinal | Onde ver | Limiar de alerta |
|---|---|---|
| Disponibilidade e latência de `/health` | Sonda externa (Azure Monitor *availability test* ou UptimeRobot, a cada 5 min) | ≠ 200 **ou** p95 > 3 s por 5 min |
| Taxa de 5xx | Métrica `Requests` do Container App, dividida por `statusCodeCategory` | > 2% em 5 min |
| CPU / memória / réplicas | Portal → `radar-api` → Métricas (`UsageNanoCores`, `WorkingSetBytes`, `Replicas`); local: `docker stats` | CPU > 80% do limite por 10 min |
| Eficiência do cache | `GET /health` → `cache.acertos / (acertos + falhas)` | taxa de acerto < 30% sugere aumentar `RADAR_CACHE_TAMANHO` |
| Custo | Cost Management → budget `radar-enem-mensal` (US$ 25) | 70% / 90% / 100% |

Resposta a alerta: [docs/war-room/RUNBOOK.md §2](docs/war-room/RUNBOOK.md#2-quando-o-alerta-disparar).

## 9. O que fazer quando cair (diagnóstico e recuperação)

**Regra de ouro: coletar evidência antes de reiniciar.**

1. **Detectar:** `curl -i --max-time 15 "$API_URL/health"` e `curl -I "$WEB_URL/"`.
2. **Coletar:** `az containerapp logs show -n "$API_APP" -g "$RG" --tail 100 > incidente-$(date +%F-%H%M).log` e `az containerapp replica list -n "$API_APP" -g "$RG" -o table`.
3. **Classificar e agir:**

| Sintoma | Causa provável | Ação |
|---|---|---|
| `503 silver_acessivel:false` | Imagem sem silver / caminho errado | **Não reiniciar.** Conferir `RADAR_SILVER_ROOT` e a imagem (`radar-api-comdados`); fazer rollback (§10) |
| Timeout, réplica `Running`, CPU no teto | Saturação | `az containerapp update -n "$API_APP" -g "$RG" --max-replicas 4` |
| Conexão recusada / réplica em `CrashLoop` / `OOMKilled` nos logs de sistema | Crash ou memória | Registrar o motivo; `az containerapp revision restart -n "$API_APP" -g "$RG" --revision <rev>`; se repetir após um deploy, rollback (§10) |
| Primeira requisição demora 8–15 s, depois normal | *Cold start* com `min-replicas 0` | Esperado; em avaliação/apresentação use `--min-replicas 1` |
| Site carrega mas mostra erro de API | `VITE_API_URL` ou CORS | Conferir a URL embutida no build e `RADAR_CORS_ORIGENS` |
| Tudo fora, inclusive o portal | Incidente da região Azure | Acompanhar *Azure Status*; recriar em outra região (§11.3) |

4. **Validar:** `/health` = 200, uma consulta real (`POST /v1/analise`) com 200 e o site abrindo.
5. **Registrar:** horário de detecção e de recuperação (MTTR), causa raiz e a linha de log que a provou.

## 10. Atualização e rollback

Cada deploy cria uma tag imutável `vN` no ACR e uma **revisão** nova no Container App. O `aplicar_producao.sh` mantém sempre as duas tags mais recentes, para permitir rollback.

```bash
# Atualizar
./deploy.sh api        # ou web / all

# Rollback para a versão anterior
az acr repository show-tags -n "$ACR" --repository radar-api-comdados -o tsv | sort -V
az containerapp update -n "$API_APP" -g "$RG" --image "$ACR.azurecr.io/radar-api-comdados:v<N-1>"
# ou reativar uma revisão anterior:
az containerapp revision list -n "$API_APP" -g "$RG" -o table
az containerapp revision activate -n "$API_APP" -g "$RG" --revision <revisao-anterior>
```
Código: toda mudança entra por Pull Request na `main`; o rollback de código é `git revert <commit>` + novo deploy.

## 11. Backup e recuperação de dados

### 11.1 O que é preservado e onde

| Ativo | Fonte da verdade | Cópias / backup | RPO | Como restaurar |
|---|---|---|---|---|
| Microdados brutos (raw) | Portal de dados abertos do INEP (público) | Download reproduzível pelo pipeline (`radar-etl`), com SHA-256 no manifesto | — (fonte externa) | `radar-etl atualizar-auto --raiz data` |
| Camada silver (Parquet, 167 MB) | Pipeline determinístico (mesmo zip → mesmo Parquet) | **Cada imagem `radar-api-comdados:vN` no ACR é um snapshot versionado da silver**; commit automático do workflow; cópia local do Admin/Ops | Última imagem publicada | Rollback da imagem (§10) ou extrair: `docker create --name x <img>; docker cp x:/data/silver data/silver; docker rm x` |
| Manifestos de linhagem | `data/_manifests` (SHA-256 da fonte, linhas, data de carga) | Versionados no Git pelo workflow de atualização (`git add -f data/silver data/_manifests`) quando há ingestão nova | última ingestão automática | `git checkout <commit> -- data/_manifests` |
| Código, Dockerfiles, IaC, docs | GitHub (`main` protegida) | Clones dos 4 integrantes | último push | `git clone` |
| Imagens | ACR Basic | 2 últimas tags `vN` por repositório | último deploy | `docker pull` / rollback |
| Configuração do Container App | Azure | Exportar a cada mudança: `az containerapp show -n "$API_APP" -g "$RG" -o yaml > api-app.yaml` (sem segredos) | última exportação | `az containerapp update --yaml api-app.yaml` |
| Segredos de deploy | `.azure-deploy-vars.sh` local | Gerenciador de senhas do Admin/Ops; a senha do ACR pode ser regenerada (`az acr credential renew`) | — | Regenerar e redistribuir |

Não há banco de dados nem dados de usuário: a aplicação é somente leitura, então o pior caso de perda de dados é **reprocessar a partir do INEP**: ~520 MB de download e menos de 1 min de ETL por edição (medido: 38–56 s, pico de 772 MB de RAM).

### 11.2 Rotina

- A cada deploy da API: a imagem nova já é o backup da silver; conferir que a tag anterior continua no ACR.
- Semanal (workflow `atualizar-dados-enem.yml`, segunda 06:00 UTC): verifica o INEP, reprocessa o que mudou e publica a imagem nova no ACR.
- Mensal: `az containerapp show ... -o yaml` da API e do site, guardado com o Admin/Ops.

### 11.3 Recuperação de desastre (perda do grupo de recursos ou da região)

1. `az group create -n rg-radar-enem -l brazilsouth` (ou outra região).
2. Recriar ACR e ambiente: [DEPLOY_AZURE.md](DEPLOY_AZURE.md), passos 1, 2 e 4.
3. Silver: usar a cópia local ou reconstruir pelo pipeline; `./deploy.sh api`; `./deploy.sh web` com a nova `API_URL`.
4. Validar pelo §6. RTO estimado: ~1 h com a silver local ou a imagem do ACR; ~2 h reprocessando as 6 edições do INEP (o download de ~3 GB domina o tempo).

## 12. Custos e limpeza

- Orçamento: US$ 25/mês com alertas em 70/90/100% ([docs/war-room/RUNBOOK.md §4](docs/war-room/RUNBOOK.md#4-custos)).
- Aplicar escala sob demanda, apagar recursos órfãos e coletar o inventário: `./ops/entrega-final/aplicar_producao.sh` (pede confirmação a cada passo).
- Desligar tudo ao fim do semestre: `az group delete --name "$RG" --yes --no-wait` (remova antes o lock `nao-apagar-dados`).
