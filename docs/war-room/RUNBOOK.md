# RUNBOOK — Radar ENEM

Procedimentos operacionais: segurança, resposta a incidente e custos.
Variáveis do Azure: `source .azure-deploy-vars.sh` (arquivo local, fora do Git).

## 1. Segurança no dia a dia

```bash
# Ativar a barreira de segredos (uma vez por clone)
git config core.hooksPath .githooks

# Auditar todo o histórico (local ou via Docker)
gitleaks detect --source . --verbose --redact
docker run --rm -v "$(pwd):/repo" zricethezav/gitleaks:latest detect --source=/repo --verbose --redact

# Conferir que .env não é versionado
git check-ignore -v .env

# Portas e redes dos contêineres
docker compose up -d --build        # Docker via snap: use `sg docker -c "..."` se o grupo ainda não valer na sessão
docker ps --format "table {{.Names}}\t{{.Status}}\t{{.Ports}}"
docker network inspect $(basename "$PWD" | tr 'A-Z' 'a-z')_interna --format '{{.Internal}}'   # esperado: true
docker history --no-trunc radar-api-comdados:v2 | grep -iE "pass|secret|key|token"           # esperado: vazio
```

Se o gitleaks achar uma credencial real no histórico, siga esta ordem:

1. **Revogue** a chave no provedor.
2. Reescreva o histórico com `git filter-repo --replace-text` (ou BFG).
3. Rode `git gc --prune=now --aggressive`.
4. Faça `push --force` combinado com a equipe.

## 2. Quando o alerta disparar

**Alerta:** `/health` ≠ 200 **ou** p95 > 3 s por 5 min, **ou** 5xx > 2% em 5 min.

**Regra de Ouro:** não reinicie nada antes de coletar evidência.

```bash
URL=https://radar-api.kindbeach-0c4857e4.southafricanorth.azurecontainerapps.io
curl -i --max-time 10 $URL/health                                     # 1. Detectar
az containerapp logs show -n "$API_APP" -g "$RG" --tail 50            # 2. Investigar
az containerapp replica list -n "$API_APP" -g "$RG" -o table
az containerapp show -n "$API_APP" -g "$RG" --query "properties.runningStatus"
# Local / Docker:
docker ps -a
docker logs --tail 30 radar-api
docker inspect --format '{{.State.Status}} | OOM={{.State.OOMKilled}} | Exit={{.State.ExitCode}}' radar-api
```

| Sintoma | Causa provável | Ação |
|---|---|---|
| **503** com `silver_acessivel:false` | Dados ausentes na imagem ou no volume | **Não reiniciar.** Conferir `RADAR_SILVER_ROOT` e se a imagem é `radar-api-comdados`; refazer o deploy com a silver |
| Timeout, processo vivo (`paused` / CPU 100%) | Congelamento ou saturação | `docker unpause`; no Azure, aumentar `--max-replicas` / regra de escala HTTP |
| Conexão recusada, `Exited` (137, `OOMKilled=true`) | Crash / falta de memória | Registrar o `ExitCode`/OOM; `docker start radar-api` / `az containerapp revision restart` |
| 502 no site, API ok | Rede entre front e back | `docker network connect <rede_front> radar-api` |

**5. Validar:** `curl -s -o /dev/null -w "%{http_code}" $URL/health` deve retornar `200`. Registre no relatório do incidente o MTTR (detecção → recuperação), a causa raiz e a linha de log que a provou.

## 3. Aplicar correções em produção

```bash
source .azure-deploy-vars.sh

# Desligar /docs, /redoc e /openapi.json (auditoria anti-BOLA).
# Requer uma imagem com o código desta versão: refaça o deploy antes (./deploy.sh).
az containerapp update -n "$API_APP" -g "$RG" --set-env-vars RADAR_DOCS_HABILITADO=false

# Escala sob demanda em vez de réplica fixa
az containerapp update -n "$API_APP" -g "$RG" --min-replicas 0 --max-replicas 4 \
  --scale-rule-name http --scale-rule-type http --scale-rule-http-concurrency 10
az containerapp update -n "$WEB_APP" -g "$RG" --min-replicas 0 --max-replicas 2

# Remover o storage órfão (a silver está embutida na imagem). CONFIRA o nome antes:
az storage account list -g "$RG" -o table
az storage account delete -n <nome-do-storage> -g "$RG"

# Proteger dados contra exclusão (vale até para Owner)
az lock create --name nao-apagar-dados --lock-type CanNotDelete -g "$RG"
```

`min-replicas 0` faz a primeira requisição após um período ocioso demorar alguns segundos (cold start). Use `min-replicas 1` só em período de avaliação ou apresentação.

## 4. Custos

Crie o orçamento mensal de **US$ 25** com alertas em **70%**, 90% e 100%. Pelo portal: *Cost Management → Budgets → + Add*, escopo `rg-radar-enem`, e-mail da equipe. Pela CLI:

```bash
az consumption budget create --budget-name radar-enem-mensal --amount 25 \
  --category cost --time-grain monthly --resource-group "$RG" \
  --start-date 2026-12-01 --end-date 2027-12-31
```

Os destinatários dos alertas são configurados no portal, no próprio budget.

Revisão semanal: `az acr repository show-tags -n "$ACR" --repository radar-api-comdados`. Apague tags antigas e recursos sem uso.

Para encerrar tudo: `az group delete --name "$RG" --yes --no-wait`.
