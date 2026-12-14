# Operação Blindagem & War Room — Radar ENEM

Relatório da atividade prática (Bloco 1, Itens 1 a 7 — EaD 4 e EaD 5).
Execução: 14/12/2026. Todas as saídas brutas estão em [`evidencias/`](evidencias/).

**Ambiente usado.** A primeira rodada foi feita sem Docker (evidências 05–07, com psutil e sinais de processo). A segunda rodada usou **Docker real** (`ops/war-room/war_room_docker.sh`, evidências 09–13). Detalhes da primeira rodada:

- Os testes de segurança de código (gitleaks, hook, `.env`) rodaram no repositório real.
- Os testes de carga rodaram em dois alvos: a **API pública no Azure**, que é o ambiente real, e a **API local** (uvicorn) sobre uma camada silver sintética de 121.500 registros (3 edições × 27 UFs × 1.500 linhas). O alvo local foi necessário porque `docker stats` não alcança o Azure.
- `docker stats` foi substituído por uma coleta equivalente via `psutil`: CPU% na janela de 1 s, RSS e tráfego em `lo`.
- `docker pause`/`stop` foram substituídos pelos sinais de processo equivalentes (`SIGSTOP`/`SIGKILL`).

Os comandos Docker originais do roteiro continuam válidos e estão no [RUNBOOK.md](RUNBOOK.md) para a equipe repetir com contêineres.

---

## Fase 1 — Operação Blindagem

### Item 3 — Caça às chaves e barreira shift-left

| Verificação | Resultado | Evidência |
|---|---|---|
| `gitleaks detect` sobre todo o histórico (v8.30.1) | **61 commits, ~2,18 MB, nenhum vazamento** | [01](evidencias/01-gitleaks-historico.txt) |
| Hook `pre-commit` com `gitleaks protect --staged` | Instalado (`.githooks/pre-commit`, versionado) | [.githooks/pre-commit](../../.githooks/pre-commit) |
| Prova de fogo: commit com chave AWS fictícia | **Bloqueado** (exit 1, regra `aws-access-token`) | [02](evidencias/02-prova-de-fogo-pre-commit.txt) |
| `git check-ignore -v .env` | `.gitignore:161:.env` (protegido) | — |
| `.azure-deploy-vars.sh` (tem chave do storage) | Ignorado (`.gitignore:247`) | — |
| Senhas/URIs no código-fonte | Nenhuma encontrada | [03](evidencias/03-portas-e-isolamento.txt) |
| `.env.example` | Criado na raiz, **só nomes de chaves** | [.env.example](../../.env.example) |

**Achado da prova de fogo.** A chave do roteiro, `AKIAIOSFODNN7EXAMPLE`, **não é bloqueada**. Ela é o exemplo oficial da documentação da AWS e está na allowlist padrão do gitleaks. Com uma chave fictícia em formato válido (`AKIAQYLPMN5HH••••••• (mascarada)`), o commit foi abortado. O commit de teste da primeira tentativa foi desfeito localmente e nunca foi enviado.

Como não houve vazamento no histórico, **não é preciso** revogar chaves nem reescrever o histórico com BFG ou `git-filter-repo`.

**Instalação do hook por integrante** (o diretório `.git/hooks` não é versionado):
```bash
git config core.hooksPath .githooks   # usa gitleaks local ou, na falta dele, Docker
```

### Itens 1 e 2 — Portas, redes e camadas

O Radar ENEM **não tem banco de dados nem cache**. A camada silver é um conjunto de arquivos Parquet lidos pelo DuckDB, embutido na API. A superfície pública fica restrita ao frontend (nginx :8080) e à API (:8000), que é pública por design: o navegador chama `VITE_API_URL` diretamente.

- O `docker-compose.yml` do repositório estava **vazio (0 bytes)**. Ele foi reescrito com:
  - portas publicadas apenas em `127.0.0.1`;
  - uma rede `interna` com `internal: true`, para qualquer banco ou cache futuro, sem `ports:`;
  - silver montada `:ro`;
  - `read_only`, `cap_drop: [ALL]` e `no-new-privileges`;
  - limites de memória e CPU.
- Teste negativo nas portas 5432, 3306, 6379 e 27017: **BLOQUEADO (OK)** em todas.
- Dockerfiles: nenhuma instrução `ENV`/`ARG` com `pass|secret|key|token`. A API roda como usuário `radar` (uid 1001) e o web como `nginx-unprivileged`.
- **Em execução (Docker):** `docker ps` mostra as portas só em `127.0.0.1`; a rede `radar-enem_interna` tem `Internal=true`; a API roda com `User=radar ReadOnly=true CapDrop=[ALL]`; e o `docker history` não tem credenciais. Evidência: [09](evidencias/09-docker-portas-redes-camadas.txt).
- **Achado:** no Docker instalado via snap, `security_opt: no-new-privileges` deixava os contêineres em loop de restart (exit 255, "operation not permitted"). A opção foi removida do compose, com o motivo comentado.

Evidência: [03](evidencias/03-portas-e-isolamento.txt).

### Item 4 — Matriz IAM (menor privilégio)

Nenhum integrante usa a conta root/Owner da assinatura no dia a dia. Equipe: Nyrx, Pedro Silva, Benvenutti e Gabriel Xavier.

| Identidade / Papel | Responsável | Recursos autorizados | Acesso mínimo (Azure RBAC) | Negado explicitamente |
|---|---|---|---|---|
| Admin / Ops | Nyrx | Assinatura, ACR, Container Apps, segredos | `Contributor` no `rg-radar-enem`; `AcrPush` | Apagar ou alterar dados brutos do ENEM (lock `CanNotDelete`) |
| Dev Backend | Pedro Silva | Repositório GitHub, logs | Push em branch (PR obrigatório na `main`); `Reader` + `Log Analytics Reader` | Acesso direto à silver de produção e aos segredos (`.azure-deploy-vars.sh`) |
| Eng. de Dados | Benvenutti | Camadas raw/bronze e silver | `Storage Blob/File Data Contributor` só no storage de dados | Alterar firewall, RBAC/IAM ou billing |
| SRE / FinOps | Gabriel Xavier | Monitoramento, alertas, custos e budget | `Monitoring Contributor` + `Cost Management Contributor` | Criar, alterar ou apagar recursos de computação e dados |
| App Service Account (`radar-api`, managed identity) | Serviço automatizado | Silver (somente leitura) | `Storage File Data Reader`; contêiner com usuário não-root e FS read-only | `DROP`/`DELETE`/`UPDATE` (a silver é montada `:ro`) e escrita em disco |

**Regra de Deny explícito** ([politica-deny-explicito.json](politica-deny-explicito.json), 10 linhas, no formato de política IAM):

```json
{
  "Version": "2012-10-17",
  "Statement": [{
    "Sid": "NegarExclusaoDadosRadarENEM",
    "Effect": "Deny",
    "Principal": { "AWS": "arn:aws:iam::*:role/dev-*" },
    "Action": ["rds:DeleteDBInstance", "s3:DeleteObject", "s3:DeleteBucket", "s3:PutLifecycleConfiguration"],
    "Resource": ["arn:aws:rds:*:*:db:radar-enem-*", "arn:aws:s3:::radar-enem-processed", "arn:aws:s3:::radar-enem-processed/*"]
  }]
}
```

Um `Deny` sempre vence qualquer `Allow`, então nem um papel com permissão ampla consegue apagar esses recursos. No Azure, que é a nuvem do projeto, o equivalente é um *resource lock*. Ele bloqueia a exclusão inclusive para quem tem papel `Owner`:

```bash
az lock create --name nao-apagar-dados --lock-type CanNotDelete \
  --resource-group rg-radar-enem --resource-name <storage-silver> \
  --resource-type Microsoft.Storage/storageAccounts
```

### Item 4 — Auditoria anti-BOLA (OWASP API1)

São seis rotas de negócio, todas de leitura de agregados k-anonimizados (limiar 25), sem dado individual. **Não há rota de debug, exportação bruta ou admin** (`/admin`, `/debug`, `/export`, `/.env` → 404 em produção). Porém **`/docs`, `/redoc` e `/openapi.json` estavam públicos**, expondo o esquema completo da API.

A proteção foi implementada: com `RADAR_DOCS_HABILITADO=false`, as três rotas passam a responder 404. Há 7 testes novos, e a suíte completa passou (258 testes). Para valer em produção, falta aplicar a variável no Azure (ver o [RUNBOOK](RUNBOOK.md#3-aplicar-correções-em-produção)).

Evidência: [04](evidencias/04-auditoria-anti-bola.txt).

---

## Fase 2 — War Room

### Item 5 — Telemetria sob rajada (`ops/war-room/teste_carga_obs.py`)

O script usa só a biblioteca padrão. Ele mistura `/health`, `/v1/edicoes` e `/v1/edicoes/2023/capacidade` (2xx) com uma rota inexistente (404) e uma edição inválida (422).

**Comparativo local** (API uvicorn, 1 processo):

| Métrica | Repouso | Rajada (200 reqs / 10 threads) | Rajada sustentada (2.000 reqs) | Diagnóstico |
|---|---|---|---|---|
| CPU (%) | 0,0 | 168 (pico) | 110–114 | Um worker satura ~1 núcleo; a CPU é o primeiro gargalo |
| Memória (RSS) | 86,1 MiB | 136,5 MiB | 117,6 MiB | Estável e sem vazamento; muito abaixo de 1 GiB |
| NET I/O (lo, por s) | 0,3 kB | 21,9 kB | 530–672 kB | Proporcional ao throughput |
| Latência média / p95 | — | 61,7 / 458,2 ms | 23,5 / 60,5 ms | O p95 da rajada curta inclui o aquecimento do DuckDB |
| HTTP 2xx / 4xx / 5xx | — | 120 / 80 / 0 | 1.200 / 800 / 0 | Todos os erros aparecem nos logs |

Throughput: 160 req/s na rajada curta e 423 req/s na sustentada. Os logs reais mostram 120 linhas `200`, 40 `404` e 40 `422`. Evidências: [05](evidencias/05-carga-local-metricas.txt) e [06](evidencias/06-logs-reais-pos-carga.txt).

**Produção (Azure Container Apps, `southafricanorth`), 200 reqs / 10 threads:**

| Métrica | Valor |
|---|---|
| HTTP | 107 × 2xx, 80 × 4xx, 0 × 5xx, **13 timeouts (>10 s)** |
| Latência | média 2.223 ms, **p95 10.718 ms**, máx. 11.439 ms |
| Latência sem carga, por rota | ~1,1 s em **todas** as rotas, inclusive 404 (RTT ~360 ms + handshake TLS) |

**Diagnóstico.** O custo base de ~1,1 s vem da rede: a região fica na África do Sul e os usuários estão no Brasil. Sob 10 conexões simultâneas, a réplica única de 0,5 vCPU satura e 6,5% das requisições estouram o tempo, sem gerar 5xx. Nenhum erro foi silencioso. Evidências: [05b](evidencias/05b-carga-api-publica-azure.txt) e [05c](evidencias/05c-latencia-por-rota-azure.txt).

### Itens 5 e 6 — Engenharia do caos e MTTR

Três falhas foram injetadas. Nas três, a evidência foi coletada **antes** de recuperar (Regra de Ouro). A íntegra está em [07](evidencias/07-chaos-engineering.txt).

| Falha | Sintoma na detecção | Evidência que provou a causa | Recuperação | MTTR* |
|---|---|---|---|---|
| B — Congelamento (`SIGSTOP` ≈ `docker pause`) | `/health` → timeout (HTTP 000) | `ps` com STAT `T`; processo vivo, log parado | `kill -CONT` (≈ `docker unpause`) | 3,1 s |
| C — Crash (`SIGKILL` ≈ `docker stop`/OOM) | Conexão recusada | Processo inexistente, porta fechada, log sem `Shutting down` (morte abrupta) | Subir de novo (≈ `docker start`) | 1,0 s |
| D — Volume de dados perdido | **HTTP 503** `silver_acessivel:false` | Processo vivo + 503: o problema é o dado, não o processo | Restaurar o volume | 0,1 s |

\* O MTTR foi medido num exercício automatizado. Numa escala humana real, entra o tempo de alguém perceber e investigar. A falha D mostra por que reiniciar no escuro não resolve: o contêiner voltaria a responder 503.

### Item 6 — Alerta operacional

| Campo | Especificação |
|---|---|
| Métrica monitorada | Disponibilidade e latência de `GET /health` (sonda externa) + taxa de HTTP 5xx da API |
| Limiar / janela | `/health` ≠ 200 **ou** p95 > 3 s por **5 min** consecutivos; **ou** 5xx > 2% das requisições em 5 min |
| Impacto no usuário | Painéis do site não carregam ou ficam > 10 s carregando (timeout); comparações e diagnósticos indisponíveis |
| Ação imediata | Seguir o [RUNBOOK.md](RUNBOOK.md#2-quando-o-alerta-disparar): 1) coletar `az containerapp logs show` + estado da réplica **antes** de reiniciar; 2) 503 → verificar a silver na imagem/volume; timeout → verificar CPU/réplicas e escalar; sem resposta → `az containerapp revision restart`; 3) validar `/health` = 200 e registrar o MTTR |

### Item 7 — FinOps

Estimativa mensal (30 dias), em **preço de tabela USD**. A região South Africa North pode ser mais cara; confirme no Azure Pricing Calculator. Taxas usadas no Container Apps Consumption: vCPU ativa US$ 0,000024/s, vCPU ociosa US$ 0,000003/s, memória US$ 0,000003/GiB·s, com uma franquia mensal de 180 mil vCPU·s e 360 mil GiB·s.

| Serviço / Recurso | Camada | Tier / Config. | Custo/mês (est.) | Risco de ociosidade | Medida de contenção |
|---|---|---|---|---|---|
| `radar-api` (Container Apps) | Backend | 0,5 vCPU / 1 GiB, min 1 / max 2 réplicas | ~US$ 11,7 ocioso · até ~US$ 38,9 ativo 24/7 | **Alto**: `min-replicas 1` cobra 24/7, mesmo sem acesso | `--min-replicas 0` fora do período de uso; `max-replicas 4` com regra HTTP de 10 conexões simultâneas para os picos |
| `radar-web` (Container Apps) | Frontend | 0,25 vCPU / 0,5 GiB, min 1 | ~US$ 5,8 ocioso · até ~US$ 19,4 | **Alto**: um nginx 24/7 só para servir arquivos estáticos | Migrar para Azure Static Web Apps (tier Free, US$ 0) ou `min-replicas 0` |
| Storage Account + File Share | Dados | Standard_LRS | < US$ 1 | **Órfão**: criado no Passo 3 e **nunca usado**, porque a silver foi embutida na imagem | **Apagar** a conta de armazenamento |
| Azure Container Registry | Imagens | Basic (10 GB) | ~US$ 5 | Médio: tags antigas (`v1`, `v2`, base sem dados) acumulam | Manter só as tags em uso; `az acr repository delete` nas antigas |
| Log Analytics (do ambiente ACA) | Observabilidade | Pay-as-you-go | ~US$ 0 (até 5 GB/mês grátis) | Baixo; cresce com o volume de logs | Retenção de 30 dias; não logar corpo de requisição |

**Veredito.** A arquitetura está **superdimensionada em memória e em tempo ligado**: a API usa ~120 MiB de 1 GiB, e os dois apps ficam ligados 24/7 com tráfego quase nulo. Ao mesmo tempo, está **subdimensionada em elasticidade**: uma réplica de 0,5 vCPU satura com 10 usuários simultâneos. No Container Apps, CPU e memória andam juntas (0,25/0,5, 0,5/1, …), então a correção certa é escalar horizontalmente sob demanda, não aumentar a réplica.

Total estimado hoje: ~US$ 22/mês, ou seja, o crédito de US$ 100 do Azure for Students acaba em ~4,5 meses. Com as medidas acima, a estimativa cai para ~US$ 5–6/mês, praticamente só o ACR.

**Alerta de orçamento:** budget de **US$ 25/mês** no `rg-radar-enem`, com alertas em **70%** (US$ 17,50), 90% e 100% para o e-mail da equipe (comando no RUNBOOK). Se a assinatura de estudante não aceitar budgets, acompanhe o saldo em *Microsoft Azure Sponsorships* toda semana.

---

## Rodada com Docker (evidências 09–13)

**docker stats** (radar-api com `cpus: 0.5` e `mem_limit: 1g`, os mesmos limites do Azure):

| Métrica | Repouso | Durante a rajada | Diagnóstico |
|---|---|---|---|
| CPU | 0,17% | **50,08%** | Bate no teto de 0,5 vCPU: a CPU limita o throughput |
| Memória | 52,5 MiB / 1 GiB | 86,4 MiB / 1 GiB | Folga de mais de 10×: memória superdimensionada |
| NET I/O | 15,7 kB / 1,03 kB | 41,1 kB / 25,4 kB | Proporcional às requisições |
| Latência média / p95 | — | 27,2 / 130,4 ms (200 reqs) | Com CPU limitada, o throughput cai de 423 para ~199 req/s |
| HTTP 2xx / 4xx / 5xx | — | 120 / 80 / 0 | Todos visíveis no `docker logs` (1.922 × 200, 640 × 404, 640 × 422) |

**Caos com contêineres reais:**

| Falha | Prova | MTTR |
|---|---|---|
| A — `docker network disconnect` | `running (healthy)`, mas só na rede `radar-enem_interna`; `/health` → 000 | 0,7 s |
| B — `docker pause` | `Up (Paused)`; inspect: `paused` | 3,4 s |
| C — `docker stop` | `Exited (0)`, `OOM=false`, log com "Shutting down" | 3,1 s |
| C' — `--memory=32m` | **`OOM=true`, `Exit=137`** | — |

**Bônus — Missão A (WrongSecrets):** foram extraídos 3 segredos: `argBasedPassword` (build-arg nas camadas, via `docker history`), `DOCKER_ENV_PASSWORD` e `WRONGSECRETS_MCP_SECRET` (ENV, via `docker exec env`). Evidência: [13](evidencias/13-bonus-missao-a-wrongsecrets.txt).

## Bônus — Missão B (histórico Git)

Num repositório de teste, uma senha fictícia foi commitada e removida no commit seguinte. O `git log -p` provou que ela continuava recuperável. Depois de `git filter-repo --replace-text` e `git gc --prune=now --aggressive`, restaram 0 ocorrências. Evidência: [08](evidencias/08-bonus-missao-b-historico.txt).

## PDF de entrega

[Radar_ENEM_Operacao_Blindagem_War_Room.pdf](Radar_ENEM_Operacao_Blindagem_War_Room.pdf), gerado por `python3 ops/war-room/gerar_pdf.py`.

## Próximos passos recomendados (produção)

As medidas abaixo vêm dos achados desta operação. Os comandos estão no [RUNBOOK](RUNBOOK.md#3-aplicar-correções-em-produção) e são aplicados no Azure pelo papel Admin/Ops:

1. Publicar a nova imagem da API e definir `RADAR_DOCS_HABILITADO=false`.
2. Apagar o Storage Account órfão e trocar `min-replicas 1` por escala sob demanda (de ~US$ 22 para ~US$ 5–6/mês).
3. Criar o budget de US$ 25/mês, com alertas em 70%, 90% e 100%.
4. Aplicar o lock `CanNotDelete` nos recursos de dados.
