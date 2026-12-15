#!/usr/bin/env bash
# =============================================================================
# aplicar_producao.sh — aplica no Azure as pendências da Entrega Final e coleta
# as evidências dos itens 4, 7, 11 e 18 do checklist.
#
# Quem roda: papel Admin/Ops (precisa de `az login` e do .azure-deploy-vars.sh).
# Cada passo que muda ou apaga algo pede confirmação (s/N).
#
#   ./ops/entrega-final/aplicar_producao.sh            # tudo, com confirmações
#   ./ops/entrega-final/aplicar_producao.sh inventario # só lê e grava evidências
#
# Saída: docs/entrega-final/evidencias/18-azure-*.txt
# =============================================================================
set -euo pipefail
cd "$(dirname "$0")/../.."
source .azure-deploy-vars.sh
command -v az >/dev/null || { echo "Azure CLI (az) não encontrado"; exit 1; }
EVID=docs/entrega-final/evidencias
API_URL="${API_URL:-https://$(az containerapp show -n "$API_APP" -g "$RG" --query properties.configuration.ingress.fqdn -o tsv)}"

confirmar() { read -r -p "$1 [s/N] " r; [[ "$r" =~ ^[sS]$ ]]; }

inventario() {
  local arq=$1
  {
    echo "# Inventário do grupo $RG — $(date -Iseconds)"
    echo; echo "## Recursos ativos"; az resource list -g "$RG" -o table
    echo; echo "## Container Apps (imagem, réplicas, CPU/memória)"
    for app in "$API_APP" "$WEB_APP"; do
      az containerapp show -n "$app" -g "$RG" --query "{app:name, imagem:properties.template.containers[0].image, cpu:properties.template.containers[0].resources.cpu, memoria:properties.template.containers[0].resources.memory, minReplicas:properties.template.scale.minReplicas, maxReplicas:properties.template.scale.maxReplicas, estado:properties.runningStatus}" -o table
    done
    echo; echo "## Variáveis de ambiente da API (nomes e valores não sensíveis)"
    az containerapp show -n "$API_APP" -g "$RG" --query "properties.template.containers[0].env[].{nome:name, valor:value}" -o table
    echo; echo "## Tags no ACR"
    for repo in $(az acr repository list -n "$ACR" -o tsv); do echo "$repo: $(az acr repository show-tags -n "$ACR" --repository "$repo" -o tsv | tr '\n' ' ')"; done
    echo; echo "## Storage accounts"; az storage account list -g "$RG" -o table
    echo; echo "## Locks"; az lock list -g "$RG" -o table
    echo; echo "## Budgets"; az consumption budget list -o table 2>&1 || echo "(assinatura sem suporte a budgets via CLI)"
    echo; echo "## Verificação externa"
    for r in /health /docs /openapi.json; do curl -s -o /dev/null -m 60 -w "%{http_code}  $API_URL$r\n" "$API_URL$r"; done
  } 2>&1 | tee "$arq"
}

inventario "$EVID/18-azure-inventario-antes.txt"
[ "${1:-}" = "inventario" ] && exit 0

# --- 1. Nova imagem da API (cache LRU do Incremento 6) -------------------------
# TRAVA: a silver embutida PRECISA ser a real (6 edições, ~167 MB). Uma silver
# sintética de teste em data/silver iria para produção.
n_ed=$(find data/silver -maxdepth 1 -name 'ano=*' | wc -l)
tam=$(du -sm data/silver | cut -f1)
if [ "$n_ed" -lt 6 ] || [ "$tam" -lt 100 ]; then
  echo "!! data/silver tem $n_ed edições / ${tam} MB: não parece a silver real. Pulei o deploy da API."
elif confirmar "Publicar nova imagem da API (cache + docs desligados) com ./deploy.sh api?"; then
  ./deploy.sh api
fi

# --- 2. Desligar /docs, /redoc e /openapi.json (pendência da auditoria anti-BOLA)
if confirmar "Definir RADAR_DOCS_HABILITADO=false na API?"; then
  az containerapp update -n "$API_APP" -g "$RG" --set-env-vars RADAR_DOCS_HABILITADO=false RADAR_CACHE_TAMANHO=256 -o none
fi

# --- 3. Escala sob demanda (FinOps) --------------------------------------------
if confirmar "Escala sob demanda: API min 0/max 4 (HTTP 10 conexões) e site min 0/max 2?"; then
  az containerapp update -n "$API_APP" -g "$RG" --min-replicas 0 --max-replicas 4 \
    --scale-rule-name http --scale-rule-type http --scale-rule-http-concurrency 10 -o none
  az containerapp update -n "$WEB_APP" -g "$RG" --min-replicas 0 --max-replicas 2 -o none
fi

# --- 4. Remover recursos ociosos -----------------------------------------------
for stg in $(az storage account list -g "$RG" --query "[].name" -o tsv); do
  if confirmar "Apagar o storage account ÓRFÃO '$stg' (a silver está embutida na imagem)?"; then
    az storage account delete -n "$stg" -g "$RG" --yes
  fi
done
em_uso_api=$(az containerapp show -n "$API_APP" -g "$RG" --query "properties.template.containers[0].image" -o tsv | sed 's/.*://')
em_uso_web=$(az containerapp show -n "$WEB_APP" -g "$RG" --query "properties.template.containers[0].image" -o tsv | sed 's/.*://')
for repo in $(az acr repository list -n "$ACR" -o tsv); do
  manter=$em_uso_api; [ "$repo" = radar-web ] && manter=$em_uso_web
  # Mantém as duas versões vN mais recentes (a atual + uma para rollback) e a tag em uso.
  recentes=$(az acr repository show-tags -n "$ACR" --repository "$repo" -o tsv | grep -E '^v[0-9]+$' | sed 's/^v//' | sort -n | tail -2 | sed 's/^/v/')
  for tag in $(az acr repository show-tags -n "$ACR" --repository "$repo" -o tsv); do
    [ "$tag" = "$manter" ] && continue
    echo "$recentes" | grep -qx "$tag" && continue
    # radar-api (base) é só camada de build da radar-api-comdados: mantém a mesma tag em uso
    [ "$repo" = radar-api ] && [ "$tag" = "$em_uso_api" ] && continue
    if confirmar "Apagar a tag antiga $repo:$tag do ACR?"; then
      az acr repository delete -n "$ACR" --image "$repo:$tag" --yes -o none
    fi
  done
done

# --- 5. Proteções e orçamento ---------------------------------------------------
if confirmar "Criar lock CanNotDelete no grupo $RG?"; then
  az lock create --name nao-apagar-dados --lock-type CanNotDelete -g "$RG" -o none
fi
if confirmar "Criar budget mensal de US\$ 25 no grupo $RG?"; then
  az consumption budget create --budget-name radar-enem-mensal --amount 25 --category cost \
    --time-grain monthly --resource-group "$RG" --start-date "$(date +%Y-%m-01)" --end-date 2027-12-31 \
    || echo "(budget não suportado nesta assinatura: acompanhar o saldo em Microsoft Azure Sponsorships)"
fi

inventario "$EVID/18-azure-inventario-depois.txt"
echo
echo "Feito. Tire também um print do portal (Grupo de recursos $RG → Visão geral) e"
echo "salve em docs/entrega-final/img/azure-recursos.png. Depois: python3 ops/entrega-final/gerar_pdf.py"
