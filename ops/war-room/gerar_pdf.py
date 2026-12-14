"""Gera o PDF da Operação Blindagem & War Room a partir das evidências.

Uso (na raiz do repositório):
    pip install reportlab
    python3 ops/war-room/gerar_pdf.py

Preencha RESPONSAVEIS abaixo com os nomes da equipe antes de gerar a versão final.
"""

import re
import textwrap
from pathlib import Path

from reportlab.lib import colors
from reportlab.lib.enums import TA_CENTER
from reportlab.lib.pagesizes import A4
from reportlab.lib.styles import ParagraphStyle, getSampleStyleSheet
from reportlab.lib.units import cm
from reportlab.pdfbase import pdfmetrics
from reportlab.pdfbase.ttfonts import TTFont
from reportlab.platypus import (
    KeepTogether, PageBreak, Paragraph, SimpleDocTemplate, Spacer, Table, TableStyle,
)

# ---------------------------------------------------------------- dados da equipe
RESPONSAVEIS = {
    "Admin / Ops": "Nyrx",
    "Dev Backend": "Pedro Silva",
    "Eng. de Dados": "Benvenutti",
    "SRE / FinOps": "Gabriel Xavier",
}
EQUIPE = "Nyrx, Pedro Silva, Benvenutti e Gabriel Xavier"
URL_SITE = "https://radar-web.kindbeach-0c4857e4.southafricanorth.azurecontainerapps.io"
URL_API = "https://radar-api.kindbeach-0c4857e4.southafricanorth.azurecontainerapps.io"
URL_REPO = "https://github.com/NyrxScar/StartINEP-ENEM-em-Foco-Sua-nota-conta-o-contexto-revela"

RAIZ = Path(__file__).resolve().parents[2]
EVID = RAIZ / "docs" / "war-room" / "evidencias"
SAIDA = RAIZ / "docs" / "war-room" / "Radar_ENEM_Operacao_Blindagem_War_Room.pdf"

# ---------------------------------------------------------------- estilo
FONTES = Path("/usr/share/fonts/truetype/dejavu")
pdfmetrics.registerFont(TTFont("Sans", FONTES / "DejaVuSans.ttf"))
pdfmetrics.registerFont(TTFont("Sans-B", FONTES / "DejaVuSans-Bold.ttf"))
pdfmetrics.registerFont(TTFont("Mono", FONTES / "DejaVuSansMono.ttf"))
pdfmetrics.registerFontFamily("Sans", normal="Sans", bold="Sans-B", italic="Sans", boldItalic="Sans-B")

AZUL = colors.HexColor("#0B4A8B")
CINZA = colors.HexColor("#F3F6FA")
BORDA = colors.HexColor("#C9D3E0")
TERM_BG = colors.HexColor("#1E2430")
VERDE, AMARELO, VERMELHO = colors.HexColor("#1E7B34"), colors.HexColor("#9A6700"), colors.HexColor("#B42318")

ss = getSampleStyleSheet()
P = ParagraphStyle("P", parent=ss["Normal"], fontName="Sans", fontSize=9, leading=12.5, spaceAfter=4)
PS = ParagraphStyle("PS", parent=P, fontSize=8, leading=10.5, spaceAfter=0)
PSB = ParagraphStyle("PSB", parent=PS, fontName="Sans-B", textColor=colors.white)
H1 = ParagraphStyle("H1", parent=P, fontName="Sans-B", fontSize=14, leading=18, textColor=AZUL, spaceBefore=10, spaceAfter=6)
H2 = ParagraphStyle("H2", parent=P, fontName="Sans-B", fontSize=11, leading=14, textColor=colors.black, spaceBefore=8, spaceAfter=4)
CAP = ParagraphStyle("CAP", parent=PS, textColor=colors.HexColor("#555555"), spaceBefore=2, spaceAfter=8)
TERM = ParagraphStyle("TERM", fontName="Mono", fontSize=6.6, leading=8.2, textColor=colors.HexColor("#E6EDF3"))
TITULO = ParagraphStyle("T", parent=P, fontName="Sans-B", fontSize=20, leading=25, textColor=AZUL)


def p(texto, estilo=P):
    return Paragraph(texto, estilo)


def tabela(linhas, larguras, cabecalho=True, zebra=True):
    dados = [[c if not isinstance(c, str) else p(c, PSB if (cabecalho and i == 0) else PS) for c in linha]
             for i, linha in enumerate(linhas)]
    t = Table(dados, colWidths=larguras, repeatRows=1 if cabecalho else 0)
    estilo = [("GRID", (0, 0), (-1, -1), 0.5, BORDA), ("VALIGN", (0, 0), (-1, -1), "TOP"),
              ("TOPPADDING", (0, 0), (-1, -1), 3), ("BOTTOMPADDING", (0, 0), (-1, -1), 3)]
    if cabecalho:
        estilo.append(("BACKGROUND", (0, 0), (-1, 0), AZUL))
    if zebra:
        for r in range(1 if cabecalho else 0, len(dados), 2):
            estilo.append(("BACKGROUND", (0, r), (-1, r), CINZA))
    t.setStyle(TableStyle(estilo))
    return t


def _limpar(texto):
    texto = re.sub(r"\x1b\[[0-9;]*m", "", texto)
    linhas = [ln for ln in texto.splitlines() if not re.fullmatch(r"\s*[○│╲░ ]+(gitleaks)?\s*", ln)]
    return "\n".join(linhas).strip("\n")


def terminal(texto, titulo, max_linhas=None):
    """Bloco no estilo de terminal com a saída real capturada."""
    texto = _limpar(texto)
    linhas = texto.splitlines()
    if max_linhas and len(linhas) > max_linhas:
        linhas = linhas[:max_linhas] + [f"... ({len(linhas) - max_linhas} linhas omitidas; íntegra em docs/war-room/evidencias/)"]
    quebradas = []
    for ln in linhas:
        quebradas.extend(textwrap.wrap(ln, 118, subsequent_indent="    ", replace_whitespace=False, drop_whitespace=False) or [""])
    html = "<br/>".join(ln.replace("&", "&amp;").replace("<", "&lt;").replace(">", "&gt;").replace(" ", "&nbsp;") for ln in quebradas)
    caixa = Table([[Paragraph(html, TERM)]], colWidths=[17.4 * cm])
    caixa.setStyle(TableStyle([("BACKGROUND", (0, 0), (-1, -1), TERM_BG), ("LEFTPADDING", (0, 0), (-1, -1), 7),
                               ("RIGHTPADDING", (0, 0), (-1, -1), 7), ("TOPPADDING", (0, 0), (-1, -1), 6),
                               ("BOTTOMPADDING", (0, 0), (-1, -1), 6)]))
    return [caixa, p(titulo, CAP)]


def ev(nome):
    return (EVID / nome).read_text(encoding="utf-8")


def tem(nome):
    return (EVID / nome).exists()


DOCKER = tem("09-docker-portas-redes-camadas.txt")  # war_room_docker.sh já rodou?
BONUS_A = tem("13-bonus-missao-a-wrongsecrets.txt")


def status(s):
    cor = {"Feito": VERDE, "Adaptado": AMARELO, "Equipe": VERMELHO}[s.split()[0]]
    return Paragraph(f'<font color="{cor.hexval()}"><b>{s}</b></font>', PS)


def rodape(canvas, doc):
    canvas.saveState()
    canvas.setFont("Sans", 7.5)
    canvas.setFillColor(colors.HexColor("#666666"))
    canvas.drawString(2 * cm, 1.2 * cm, "Radar ENEM • Computação em Nuvem (4ª fase CDIA) • Operação Blindagem & War Room — Bloco 1, Itens 1 a 7")
    canvas.drawRightString(A4[0] - 2 * cm, 1.2 * cm, f"Página {doc.page}")
    canvas.restoreState()


# ---------------------------------------------------------------- conteúdo
s = []
s += [p("SENAI/SC • COMPUTAÇÃO EM NUVEM (4ª FASE CDIA) • PROJETO INTEGRADOR", ParagraphStyle("k", parent=PS, textColor=AZUL, fontName="Sans-B")),
      Spacer(1, 4), p("Operação Blindagem &amp; War Room — Radar ENEM", TITULO),
      p("Segurança, IAM, gestão de segredos, observabilidade, resposta a incidentes e FinOps • Bloco 1 (Itens 1 a 7) — EaD 4 e EaD 5"),
      Spacer(1, 6)]
def link(url, texto=None):
    return f'<link href="{url}" color="#0B4A8B"><u>{texto or url}</u></link>'


BRANCH = "war-room-blindagem"
URL_PR = URL_REPO + "/pull/2"
URL_TREE = f"{URL_REPO}/tree/{BRANCH}/docs/war-room"
s.append(tabela([
    ["Campo", "Valor"],
    ["Equipe", EQUIPE],
    ["Repositório (GitHub)", link(URL_REPO)],
    ["Pull Request da entrega", link(URL_PR)],
    ["Relatório, RUNBOOK e evidências", link(URL_TREE)],
    ["URL pública (site)", link(URL_SITE)],
    ["URL pública (API)", link(URL_API + "/health")],
    ["Execução", f"14/12/2026 — branch <b>{BRANCH}</b>"],
], [4.6 * cm, 12.8 * cm]))
s.append(Spacer(1, 8))
if DOCKER:
    s.append(p("<b>Ambiente de execução.</b> Os testes de segurança rodaram sobre o repositório real. A carga rodou contra a "
               "<b>API pública no Azure</b> e contra o ambiente <b>Docker local</b> (docker compose) sobre uma camada silver "
               "sintética de 121.500 registros. As evidências 09 a 13 são saídas literais do Docker. As evidências 05 a 07 são uma "
               "primeira rodada sem Docker (psutil e sinais de processo), mantida como comparação."))
else:
    s.append(p("<b>Ambiente de execução.</b> A máquina usada não tinha acesso ao Docker. Os testes de segurança rodaram sobre o repositório real. "
               "A carga rodou contra a <b>API pública no Azure</b> e contra a API local (uvicorn) sobre uma camada silver sintética "
               "de 121.500 registros. <i>docker stats</i> foi substituído por coleta equivalente via psutil, e "
               "<i>docker pause/stop</i> pelos sinais de processo equivalentes (SIGSTOP/SIGKILL). As etapas Docker estão em "
               "<i>ops/war-room/war_room_docker.sh</i>."))

s.append(p("Conformidade com o roteiro", H1))
s.append(tabela([
    ["Requisito do roteiro", "Status", "Onde"],
    ["1.1 Varredura gitleaks em todo o histórico", status("Feito"), "Item 3 • evid. 01"],
    ["1.1 Hook pre-commit (gitleaks protect --staged)", status("Feito"), "Item 3 • .githooks/pre-commit"],
    ["1.1 Prova de fogo: commit com chave falsa abortado", status("Feito"), "Item 3 • evid. 02"],
    ["1.1 .env protegido, sem segredos no código, .env.example só com nomes", status("Feito"), "Item 3"],
    ["1.2 Auditoria de portas e redes", status("Feito" if DOCKER else "Adaptado (sem Docker)"), "Itens 1–2 • evid. " + ("09" if DOCKER else "03")],
    ["1.2 Auditoria de camadas (docker history)", status("Feito" if DOCKER else "Adaptado (Dockerfiles)"), "Itens 1–2 • evid. " + ("09" if DOCKER else "03")],
    ["1.2 Teste negativo BLOQUEADO + compose com rede interna", status("Feito"), "Itens 1–2 • evid. 03" + (", 09" if DOCKER else "")],
    ["1.3 Matriz IAM (menor privilégio)", status("Feito"), "Item 4"],
    ["1.3 Regra de Deny explícito (6–10 linhas)", status("Feito"), "Item 4"],
    ["1.3 Auditoria anti-BOLA + correção", status("Feito"), "Item 4 • evid. 04"],
    ["2.1 Linha de base × rajada (docker stats)", status("Feito" if DOCKER else "Adaptado (psutil)"), "Item 5 • evid. " + ("10" if DOCKER else "05")],
    ["2.1 teste_carga_obs.py: 2xx/4xx/5xx e p95", status("Feito"), "Item 5 • evid. 05, 05b" + (", 10" if DOCKER else "")],
    ["2.1 Logs reais de sucesso e erro", status("Feito"), "Item 5 • evid. " + ("11" if DOCKER else "06")],
    ["2.2 Caos: injetar falha, coletar antes de recuperar, MTTR", status("Feito" if DOCKER else "Adaptado (sinais)"), "Itens 5–6 • evid. " + ("12" if DOCKER else "07")],
    ["2.2 Falha A (docker network disconnect)", status("Feito" if DOCKER else "Equipe (requer Docker)"), "evid. 12" if DOCKER else "war_room_docker.sh"],
    ["2.2 Alerta operacional completo", status("Feito"), "Item 6"],
    ["2.3 Tabela FinOps, 2+ riscos, gatilho de orçamento", status("Feito"), "Item 7"],
    ["Bônus B: cauterização de histórico Git", status("Feito"), "Bônus • evid. 08"],
    ["Bônus A: WrongSecrets", status("Feito" if BONUS_A else "Equipe (requer Docker)"), "evid. 13" if BONUS_A else "war_room_docker.sh"],
], [10.2 * cm, 3.6 * cm, 3.6 * cm]))

# ---------------- Fase 1
s.append(PageBreak())
s.append(p("Fase 1 — Operação Blindagem", H1))
s.append(p("Item 3 — Caça às chaves e barreira shift-left", H2))
s.append(p("A varredura do <b>gitleaks v8.30.1</b> cobriu os 61 commits do repositório e <b>não encontrou nenhum vazamento</b>. "
           "Não há chave a revogar nem histórico a reescrever. O arquivo <b>.env</b> está protegido "
           "(<i>.gitignore:161</i>), assim como <i>.azure-deploy-vars.sh</i>, que contém a chave do storage (<i>.gitignore:247</i>). "
           "Não há senha nem URI de banco no código. O <b>.env.example</b> foi criado com apenas os nomes das variáveis."))
s += terminal("$ gitleaks detect --source . --verbose --redact\n" + ev("01-gitleaks-historico.txt"), "Evidência 01 — varredura limpa do histórico.")
s.append(p("O hook <i>pre-commit</i> está versionado em <i>.githooks/</i>; cada integrante o ativa com "
           "<i>git config core.hooksPath .githooks</i>. Sem o binário do gitleaks, o hook usa a imagem Docker. "
           "<b>Achado:</b> a chave do roteiro (AKIAIOSFODNN7EXAMPLE) é o exemplo oficial da AWS e está na allowlist do gitleaks, "
           "então <b>não é bloqueada</b>. Com uma chave fictícia em formato válido, o commit foi abortado (exit 1)."))
s += terminal(ev("02-prova-de-fogo-pre-commit.txt"), "Evidência 02 — prova de fogo: o commit com segredo é abortado pelo hook.")
s.append(Spacer(1, 4))
s.append(KeepTogether([p("Itens 1 e 2 — Portas, redes e camadas", H2),
    p("O Radar ENEM <b>não tem banco de dados nem cache</b>: os dados (camada silver) são arquivos Parquet lidos pelo DuckDB, "
      "dentro da própria API. A superfície pública é o frontend (nginx :8080) e a API (:8000), pública por design. "
      "O <i>docker-compose.yml</i> do repositório estava <b>vazio (0 bytes)</b> e foi reescrito com:"),
    p("• portas publicadas apenas em 127.0.0.1;<br/>• rede <i>interna</i> com <i>internal: true</i> para qualquer banco/cache futuro, sem <i>ports:</i>;"
      "<br/>• silver montada somente leitura (<i>:ro</i>);<br/>• contêineres <i>read_only</i>, <i>cap_drop: ALL</i> e "
      "<i>no-new-privileges</i>;<br/>• limites de memória e CPU.<br/>Os Dockerfiles rodam como usuário não-root e "
      "não têm credenciais em ENV/ARG.")]))
s += terminal(ev("03-portas-e-isolamento.txt"), "Evidência 03 — teste negativo de portas (BLOQUEADO) e auditoria estática.")
if DOCKER:
    s += terminal(ev("09-docker-portas-redes-camadas.txt"), "Evidência 09 — docker ps, redes (interna: Internal=true), docker history e teste negativo com o ambiente em execução.")

s.append(p("Item 4 — Matriz de permissões IAM (menor privilégio)", H2))
s.append(p("Nenhum integrante usa a conta Owner/root no dia a dia; humanos e a identidade de serviço da aplicação são separados."))
s.append(tabela([
    ["Identidade / Papel", "Responsável", "Recursos autorizados", "Acesso mínimo (Azure RBAC)", "Negado explicitamente"],
    ["Admin / Ops", RESPONSAVEIS["Admin / Ops"], "Assinatura, ACR, Container Apps, segredos e deploy", "Contributor no rg-radar-enem; AcrPush", "Alterar ou apagar dados brutos do ENEM (lock CanNotDelete)"],
    ["Dev Backend", RESPONSAVEIS["Dev Backend"], "Repositório GitHub e logs", "Push em branch (PR obrigatório na main); Reader + Log Analytics Reader", "Acesso direto à silver de produção e aos segredos"],
    ["Eng. de Dados", RESPONSAVEIS["Eng. de Dados"], "Camadas raw/bronze e silver (processed)", "Storage File/Blob Data Contributor só no storage de dados", "Alterar firewall, políticas IAM ou billing"],
    ["SRE / FinOps", RESPONSAVEIS["SRE / FinOps"], "Monitoramento, alertas, custos e budget", "Monitoring Contributor + Cost Management Contributor (leitura dos recursos)", "Criar, alterar ou apagar recursos de computação e dados"],
    ["App Service Account (radar-api, managed identity)", "Serviço automatizado", "Camada silver (analytics)", "Somente leitura: Storage File Data Reader; silver montada :ro; usuário não-root", "DROP, DELETE, UPDATE e escrita em disco (FS read-only)"],
], [3.2 * cm, 2.4 * cm, 3.6 * cm, 4.2 * cm, 4.0 * cm]))
s.append(Spacer(1, 6))
s.append(p("<b>Regra de Deny explícito</b> (10 linhas). Um <i>Deny</i> sempre prevalece sobre qualquer <i>Allow</i>: mesmo um "
           "desenvolvedor com permissão ampla não apaga o banco nem a camada processed."))
s += terminal((RAIZ / "docs/war-room/politica-deny-explicito.json").read_text(encoding="utf-8"), "docs/war-room/politica-deny-explicito.json")
s.append(p("No Azure, que é a nuvem do projeto, o equivalente é um <b>resource lock</b> <i>CanNotDelete</i>, que bloqueia a exclusão "
           "inclusive para quem tem papel Owner: <i>az lock create --name nao-apagar-dados --lock-type CanNotDelete -g rg-radar-enem</i>."))
s.append(KeepTogether([p("Item 4 — Auditoria anti-BOLA (OWASP API1)", H2),
    p("<b>Resposta (3 linhas):</b> não existe rota de debug, exportação bruta ou administração: as 7 rotas servem só agregados "
      "k-anonimizados (limiar 25), e /admin, /debug, /export e /.env respondem 404 em produção. Existiam, porém, "
      "<b>/docs, /redoc e /openapi.json públicos</b>, expondo o esquema inteiro da API. "
      "A correção foi a variável <b>RADAR_DOCS_HABILITADO=false</b>, que faz as três rotas responderem 404 (7 testes novos; suíte com 258 testes passando).")]))
s += terminal(ev("04-auditoria-anti-bola.txt"), "Evidência 04 — rotas declaradas, sondagem da API pública e teste da correção.")

# ---------------- Fase 2
s.append(PageBreak())
s.append(p("Fase 2 — War Room", H1))
s.append(p("Item 5 — Telemetria sob rajada de carga", H2))
s.append(p("O script <i>ops/war-room/teste_carga_obs.py</i> usa só a biblioteca padrão. Ele mistura rotas válidas "
           "(/health, /v1/edicoes e /v1/edicoes/2023/capacidade) com uma rota inexistente (404) e uma edição inválida (422)."))
s.append(tabela([
    ["Métrica", "Repouso", "Rajada (200 reqs / 10 thr.)", "Rajada sustentada (2.000)", "Diagnóstico técnico"],
    ["CPU (%)", "0,0", "168 (pico)", "110–114", "Um worker satura ~1 núcleo: a CPU é o primeiro gargalo"],
    ["Memória RAM (usada / limite)", "86,1 MiB / 1 GiB*", "136,5 MiB / 1 GiB*", "117,6 MiB / 1 GiB*", "Estável e sem vazamento; ~12% do limite"],
    ["NET I/O (por s)", "0,3 kB", "21,9 kB", "530–672 kB", "Proporcional ao throughput (160 → 423 req/s)"],
    ["Latência média / p95", "—", "61,7 / 458,2 ms", "23,5 / 60,5 ms", "O p95 da rajada curta inclui o aquecimento do DuckDB"],
    ["HTTP 2xx / 4xx / 5xx", "—", "120 / 80 / 0", "1.200 / 800 / 0", "Todos os erros chegam ao log (evid. 06)"],
], [3.4 * cm, 2.4 * cm, 3.2 * cm, 3.2 * cm, 5.2 * cm]))
s.append(p("* Limite configurado para a API no Azure e no docker-compose (1 GiB). Medições locais da API uvicorn.", CAP))
s += terminal(ev("05-carga-local-metricas.txt"), "Evidência 05 — linha de base, rajada e saída do teste_carga_obs.py (API local).")
s += terminal(ev("06-logs-reais-pos-carga.txt"), "Evidência 06 — logs reais pós-rajada (equivalente a docker logs --tail 50).", max_linhas=30)
if DOCKER:
    s.append(KeepTogether([p("<b>Comparativo docker stats</b> (contêiner radar-api com cpus: 0.5 e mem_limit: 1g, iguais ao Azure)", P), tabela([
        ["Métrica", "Repouso", "Durante a rajada", "Diagnóstico técnico"],
        ["CPU (%)", "0,17%", "50,08%", "<b>Bate no teto de 0,5 vCPU</b>: a CPU limita o throughput"],
        ["Memória (usada / limite)", "52,5 MiB / 1 GiB (5,1%)", "86,4 MiB / 1 GiB (8,4%)", "Folga de mais de 10×: a memória está superdimensionada"],
        ["NET I/O", "15,7 kB / 1,03 kB", "41,1 kB / 25,4 kB (1,88 MB / 2,76 MB no fim)", "Proporcional às requisições"],
        ["Latência média / p95", "—", "27,2 / 130,4 ms (200 reqs) • 50,2 / 164,3 ms (3.000 reqs)", "Com CPU limitada, o p95 sobe ~2× em relação ao processo sem limite"],
        ["HTTP 2xx / 4xx / 5xx", "—", "120 / 80 / 0 (200 reqs) • 1.800 / 1.200 / 0 (3.000)", "Todos os erros aparecem no docker logs (evid. 11)"],
    ], [3.4 * cm, 3.4 * cm, 5.2 * cm, 5.4 * cm])]))
    s.append(p("O contêiner limitado a 0,5 vCPU cai de 423 para ~199 req/s sob carga sustentada. É o mesmo gargalo visto no Azure, "
               "o que confirma o diagnóstico da tabela FinOps: escalar horizontalmente, não aumentar memória.", CAP))
    s += terminal(ev("10-docker-stats-carga.txt"), "Evidência 10 — docker stats em repouso, durante e após a rajada (contêiner radar-api).")
    s += terminal(ev("11-docker-logs.txt"), "Evidência 11 — docker logs --tail 50 radar-api.", max_linhas=40)
s.append(p("<b>Produção (Azure Container Apps, southafricanorth).</b> Com 200 requisições e 10 threads, houve "
           "<b>13 timeouts acima de 10 s</b> e o <b>p95 chegou a 10,7 s</b>, sem nenhum 5xx. Sem carga, toda rota leva ~1,1 s, "
           "inclusive um 404. Esse custo base é de rede: RTT de ~360 ms até a África do Sul mais o handshake TLS. Sob concorrência, a "
           "réplica única de 0,5 vCPU satura."))
s += terminal(ev("05b-carga-api-publica-azure.txt"), "Evidência 05b — rajada contra a API pública.")
s += terminal(ev("05c-latencia-por-rota-azure.txt"), "Evidência 05c — latência sequencial por rota (custo base de rede).")

s.append(p("Itens 5 e 6 — Engenharia do caos: “O Radar ENEM caiu!”", H2))
s.append(p("Três falhas foram injetadas. Em todas, a evidência foi coletada <b>antes</b> de qualquer recuperação (Regra de Ouro)."))
s.append(tabela([
    ["Falha", "Sintoma", "Evidência que provou a causa", "Recuperação", "MTTR"],
    ["B — Congelamento (SIGSTOP ≈ docker pause)", "/health em timeout (HTTP 000)", "ps: STAT T; processo vivo e log parado", "kill -CONT (≈ docker unpause)", "3,1 s"],
    ["C — Crash (SIGKILL ≈ docker stop / OOM)", "Conexão recusada", "Processo inexistente, porta fechada, log sem “Shutting down”", "Subir o serviço (≈ docker start)", "1,0 s"],
    ["D — Volume de dados perdido", "HTTP 503, silver_acessivel=false", "Processo vivo + 503: o problema é o dado, não o processo", "Restaurar o volume", "0,1 s"],
], [3.8 * cm, 3.2 * cm, 4.6 * cm, 3.6 * cm, 2.2 * cm]))
s.append(p("O MTTR foi medido num exercício automatizado; numa escala humana, entra o tempo de detecção e investigação. "
           "A falha D mostra por que reiniciar no escuro não resolve: o contêiner voltaria a responder 503.", CAP))
s += terminal(ev("07-chaos-engineering.txt"), "Evidência 07 — relatório de incidente das falhas B, C e D.")
if DOCKER:
    s.append(KeepTogether([p("<b>Rodada com contêineres reais</b> (evidência 12)", P), tabela([
        ["Falha", "Sintoma", "Evidência que provou a causa", "Recuperação", "MTTR"],
        ["A — Rede (network disconnect)", "/health → HTTP 000", "Status <i>running (healthy)</i>, mas só na rede radar-enem_interna", "docker network connect", "0,7 s"],
        ["B — Congelamento (docker pause)", "/health → timeout", "docker ps: <i>Up (Paused)</i>; inspect: paused", "docker unpause", "3,4 s"],
        ["C — Crash (docker stop)", "Conexão recusada", "Exited (0), OOM=false, log com “Shutting down”", "docker start", "3,1 s"],
        ["C' — OOM (--memory=32m)", "Contêiner morre na subida", "<b>OOM=true | Exit=137</b>", "Limite ≥ 256 MiB (uso real ~86 MiB)", "—"],
    ], [3.6 * cm, 2.8 * cm, 5.0 * cm, 3.8 * cm, 2.2 * cm])]))
    s.append(p("Achado extra: no Docker instalado via snap, <i>security_opt: no-new-privileges</i> fazia os contêineres entrarem em loop "
               "de restart (exit 255, “operation not permitted”). A opção foi removida do compose e o motivo ficou documentado; "
               "cap_drop ALL, read_only e usuário não-root continuam ativos.", CAP))
    s += terminal(ev("12-docker-chaos.txt"), "Evidência 12 — falhas A (rede), B (pause), C (stop) e OOM com --memory=32m em contêineres, com MTTR.")

s.append(KeepTogether([p("Item 6 — Alerta operacional", H2), tabela([
    ["Campo", "Especificação da equipe (Radar ENEM)"],
    ["Métrica monitorada", "Disponibilidade e latência de GET /health (sonda externa) + taxa de HTTP 5xx da API"],
    ["Limiar / gatilho e janela", "/health ≠ 200 <b>ou</b> p95 &gt; 3 s por 5 min consecutivos; <b>ou</b> 5xx &gt; 2% das requisições em 5 min"],
    ["Impacto esperado no usuário", "Painéis não carregam ou ficam mais de 10 s carregando; comparações e diagnósticos indisponíveis"],
    ["Ação de resposta imediata", "1) Coletar <i>az containerapp logs show</i> e o estado da réplica <b>antes</b> de reiniciar. "
     "2) Se 503, verificar a silver na imagem/volume; se timeout, verificar CPU/réplicas e escalar; se não responde, <i>az containerapp revision restart</i>. "
     "3) Validar /health = 200 e registrar o MTTR (RUNBOOK.md §2)."],
], [4.2 * cm, 13.2 * cm])]))

s.append(p("Item 7 — Auditoria FinOps", H2))
s.append(p("Estimativa mensal em preço de tabela USD (Container Apps Consumption: vCPU ativa US$ 0,000024/s, ociosa US$ 0,000003/s, "
           "memória US$ 0,000003/GiB·s, franquia de 180 mil vCPU·s e 360 mil GiB·s). A região pode variar; confira no Azure Pricing Calculator."))
s.append(tabela([
    ["Serviço / Recurso", "Camada", "Tier / Config.", "Custo/mês", "Risco de ociosidade", "Medida de contenção"],
    ["radar-api (Container Apps)", "Backend", "0,5 vCPU / 1 GiB, min 1, max 2", "~US$ 11,7 ocioso; até 38,9", "<b>Alto:</b> min-replicas 1 cobra 24/7", "min-replicas 0 fora do uso; max 4 com regra HTTP (10 simultâneas)"],
    ["radar-web (Container Apps)", "Frontend", "0,25 vCPU / 0,5 GiB, min 1", "~US$ 5,8 ocioso; até 19,4", "<b>Alto:</b> nginx 24/7 para arquivos estáticos", "Static Web Apps Free (US$ 0) ou min-replicas 0"],
    ["Storage Account + File Share", "Dados", "Standard_LRS", "&lt; US$ 1", "<b>Órfão:</b> nunca usado (silver embutida na imagem)", "Apagar a conta"],
    ["Container Registry", "Imagens", "Basic (10 GB)", "~US$ 5", "Médio: tags antigas acumulam", "Manter só as tags em uso"],
    ["Log Analytics", "Observab.", "Pay-as-you-go", "~US$ 0 (5 GB grátis)", "Baixo", "Retenção de 30 dias; não logar corpo de requisição"],
], [3.2 * cm, 1.7 * cm, 2.9 * cm, 2.5 * cm, 3.4 * cm, 3.7 * cm]))
s.append(Spacer(1, 6))
s.append(p("<b>Veredito.</b> A arquitetura está <b>superdimensionada em memória e em tempo ligado</b>: a API usa ~120 MiB de 1 GiB e os dois apps "
           "ficam ligados 24/7 com pouco tráfego. Ao mesmo tempo, está <b>subdimensionada em elasticidade</b>: uma réplica de 0,5 vCPU satura "
           "com 10 usuários simultâneos. Como no Container Apps CPU e memória andam juntas, a correção é escalar horizontalmente sob demanda. "
           "Total hoje: ~US$ 22/mês, ou seja, o crédito de US$ 100 do Azure for Students acaba em ~4,5 meses. Com as medidas, cai para ~US$ 5–6/mês."))
s.append(p("<b>Gatilho de orçamento:</b> budget de US$ 25/mês no rg-radar-enem, com alertas em <b>70% (US$ 17,50)</b>, 90% e 100% "
           "para o e-mail da equipe."))

s.append(p("Desafio bônus — Missão B: cauterização de histórico Git", H2))
s.append(p("Num repositório de teste separado, uma senha fictícia foi commitada e removida no commit seguinte. O <i>git log -p</i> provou "
           "que ela continuava recuperável. Depois de <i>git filter-repo --replace-text</i> e <i>git gc --prune=now --aggressive</i>, "
           "nenhuma ocorrência resta."))
s += terminal(ev("08-bonus-missao-b-historico.txt"), "Evidência 08 — senha recuperável antes e eliminada depois.")
if BONUS_A:
    s.append(p("Desafio bônus — Missão A: OWASP WrongSecrets", H2))
    s.append(p("Foram extraídos <b>3 segredos</b>, contra 2 exigidos:<br/>"
               "• <b>argBasedPassword</b>, gravado como build-arg nas camadas (docker history);<br/>"
               "• <b>DOCKER_ENV_PASSWORD</b>, definido como ENV da imagem (docker exec env);<br/>"
               "• <b>WRONGSECRETS_MCP_SECRET</b>, também no ambiente.<br/>"
               "O histórico de shell não continha segredos. Os valores longos aparecem mascarados. Lição para o Radar ENEM: "
               "nada sensível em ARG/ENV, por isso os Dockerfiles do projeto só definem configuração (evidência 09)."))
    s += terminal(ev("13-bonus-missao-a-wrongsecrets.txt"), "Evidência 13 — segredos escondidos encontrados no contêiner vulnerável.")

import subprocess  # noqa: E402

def git(*args):
    return subprocess.run(["git", "-C", str(RAIZ), *args], capture_output=True, text=True).stdout


commits = []
for bloco in git("log", f"main..{BRANCH}", "--reverse", "--format=@@%H|%h|%ad|%an|%s", "--date=format:%d/%m/%Y %H:%M", "--shortstat").split("@@")[1:]:
    cab, _, resto = bloco.partition("\n")
    full, curto, data, autor, msg = cab.split("|", 4)
    stat = " ".join(resto.split()).replace(" files changed", " arquivos").replace(" file changed", " arquivo") \
        .replace(" insertions(+)", " +").replace(" insertion(+)", " +").replace(" deletions(-)", " −").replace(" deletion(-)", " −")
    commits.append([link(f"{URL_REPO}/commit/{full}", curto), data, autor, msg.replace("&", "&amp;"), stat])
total_nyrx = sum(1 for a in git("log", "--all", "--format=%an").splitlines() if "nyrx" in a.lower())

s.append(p("Contribuição individual", H1))
s.append(p(f"Commits da Operação Blindagem &amp; War Room na branch <b>{BRANCH}</b> ({link(URL_PR, 'PR #2')}). "
           f"Cada hash é um link para o commit no GitHub. No histórico completo do repositório, Nyrx (NyrxScar) soma "
           f"<b>{total_nyrx} commits</b>."))
s.append(tabela([["Commit", "Data", "Autor", "Mensagem", "Alterações"]] + commits,
                [1.7 * cm, 2.6 * cm, 2.1 * cm, 7.4 * cm, 3.6 * cm]))
s.append(p("Lista gerada do git no momento da geração deste PDF. O commit que publica esta versão do PDF aparece no PR.", CAP))

s.append(p("Próximos passos recomendados (produção)", H1))
s.append(p("As medidas abaixo vêm dos achados desta operação. Os comandos estão no RUNBOOK.md (§3–4) e são aplicados "
           "no Azure pelo papel Admin/Ops:"))
pend = ["Publicar a nova imagem da API e definir <b>RADAR_DOCS_HABILITADO=false</b>, fechando /docs, /redoc e /openapi.json.",
        "Apagar o <b>Storage Account órfão</b> e trocar min-replicas 1 por escala sob demanda (de ~US$ 22 para ~US$ 5–6/mês).",
        "Criar o <b>budget de US$ 25/mês</b> com alertas em 70%, 90% e 100%.",
        "Aplicar o lock <b>CanNotDelete</b> nos recursos de dados (Deny explícito no Azure)."]
if not DOCKER:
    pend.append("Rodar <i>bash ops/war-room/war_room_docker.sh</i> numa máquina com Docker: ele gera as evidências 09–13 e regenera este PDF.")
s.append(p("<br/>".join(f"{i}. {t}" for i, t in enumerate(pend, 1))))

doc = SimpleDocTemplate(str(SAIDA), pagesize=A4, leftMargin=1.8 * cm, rightMargin=1.8 * cm, topMargin=1.6 * cm, bottomMargin=1.8 * cm,
                        title="Operação Blindagem & War Room — Radar ENEM", author="Equipe Radar ENEM")
doc.build(s, onFirstPage=rodape, onLaterPages=rodape)
print("PDF gerado:", SAIDA)
