"""Gera o PDF único da Entrega Final (Checklist Unificado — Radar ENEM).

Uso (na raiz do repositório):
    python3 ops/entrega-final/gerar_pdf.py

Monta um HTML com diagramas SVG, tabelas e trechos reais das evidências de
docs/war-room/evidencias e docs/entrega-final/evidencias, e imprime em PDF com o
Chrome/Chromium headless. Só biblioteca padrão.

Evidências opcionais (entram automaticamente quando existirem):
    docs/entrega-final/evidencias/17-limpeza-recursos-locais.txt
    docs/entrega-final/evidencias/18-azure-inventario-antes.txt / -depois.txt
    docs/entrega-final/img/azure-recursos.png   (print do portal)
"""

import html
import re
import shutil
import subprocess
import sys
from datetime import date
from pathlib import Path

RAIZ = Path(__file__).resolve().parents[2]
EV_WR = RAIZ / "docs" / "war-room" / "evidencias"
EV = RAIZ / "docs" / "entrega-final" / "evidencias"
IMG = RAIZ / "docs" / "entrega-final" / "img"
SAIDA_HTML = RAIZ / "docs" / "entrega-final" / "entrega-final.html"
SAIDA_PDF = RAIZ / "docs" / "entrega-final" / "Radar_ENEM_Entrega_Final_Computacao_em_Nuvem.pdf"

EQUIPE = "StartINEP — Radar ENEM"
URL_REPO = "https://github.com/NyrxScar/StartINEP-ENEM-em-Foco-Sua-nota-conta-o-contexto-revela"
URL_SITE = "https://radar-web.kindbeach-0c4857e4.southafricanorth.azurecontainerapps.io"
URL_API = "https://radar-api.kindbeach-0c4857e4.southafricanorth.azurecontainerapps.io"
BLOB = f"{URL_REPO}/blob/main"


# ----------------------------------------------------------------------------- utilidades
def git(*args: str) -> str:
    return subprocess.run(["git", "-C", str(RAIZ), *args], capture_output=True, text=True).stdout


def esc(t: str) -> str:
    return html.escape(t, quote=False)


def a(url: str, texto: str | None = None) -> str:
    return f'<a href="{url}">{esc(texto or url)}</a>'


def arq(caminho: str, texto: str | None = None) -> str:
    return a(f"{BLOB}/{caminho}", texto or caminho)


def ev(caminho: Path, de: int = 1, ate: int | None = None, filtro: str | None = None, max_linhas: int = 40) -> str:
    """Trecho literal de um arquivo de evidência (linhas de..ate, ou as que casam com filtro)."""
    if not caminho.exists():
        return f'<div class="pend">Evidência ainda não gerada: {esc(caminho.relative_to(RAIZ).as_posix())}</div>'
    linhas = re.sub(r"\x1b\[[0-9;]*m", "", caminho.read_text(errors="replace")).splitlines()
    sel = linhas[de - 1 : ate]
    if filtro:
        sel = [l for l in sel if re.search(filtro, l)]
    corte = len(sel) > max_linhas
    sel = sel[:max_linhas]
    rot = caminho.relative_to(RAIZ).as_posix()
    corpo = esc("\n".join(sel)) + ("\n[…]" if corte else "")
    return f'<div class="evlabel">{arq(rot, rot)}</div><pre>{corpo}</pre>'


def tabela(cab: list[str], linhas: list[list[str]], cls: str = "") -> str:
    th = "".join(f"<th>{c}</th>" for c in cab)
    tr = "".join("<tr>" + "".join(f"<td>{c}</td>" for c in l) + "</tr>" for l in linhas)
    return f'<table class="{cls}"><thead><tr>{th}</tr></thead><tbody>{tr}</tbody></table>'


def img(nome: str, legenda: str, largura: str = "100%") -> str:
    p = IMG / nome
    if not p.exists():
        return f'<div class="pend">Captura pendente: docs/entrega-final/img/{esc(nome)} — {esc(legenda)}</div>'
    return f'<figure><img src="img/{nome}" style="width:{largura}"><figcaption>{legenda}</figcaption></figure>'


def item(n: int, titulo: str, status: str, corpo: str) -> str:
    return (f'<section class="item" id="item{n}"><h3><span class="num">{n}</span> {titulo}'
            f'<span class="st {"ok" if status.startswith("✔") else "par"}">{status}</span></h3>{corpo}</section>')


# ----------------------------------------------------------------------------- dados derivados
def numeros_experimento() -> dict[str, str]:
    t = (EV / "14-experimento-antes-depois-docker.txt").read_text()
    blocos = t.split("################")
    antes = next(b for b in blocos if "ANTES" in b and "exec 1" in b)
    depois = next(b for b in blocos if "DEPOIS" in b and "exec 1" in b)

    def extrai(b: str) -> dict[str, object]:
        execs = re.findall(r"exec (\d): HTTP (\d+) \|\s+([\d.]+) ms \| X-Cache: (\S+)", b)
        raj = re.search(r"rajada .*?: ([\d.]+) s \(([\d.]+) req/s\) \| média ([\d.]+) ms \| p95 ([\d.]+) ms \| máx ([\d.]+) ms", b)
        cpu = re.search(r"pico CPU: ([\d.]+)%", b)
        mem = re.search(r"pico MEM: [\d.]+%\t([\d.]+)MiB", b)
        cache = re.search(r'"acertos":(\d+),"falhas":(\d+)', b)
        return {"execs": execs, "raj": raj.groups(), "cpu": cpu.group(1) if cpu else "—",
                "mem": mem.group(1) if mem else "—", "cache": cache.groups() if cache else ("0", "0")}

    return {"antes": extrai(antes), "depois": extrai(depois)}


def contribuicao() -> list[list[str]]:
    def commits(padrao: str) -> list[tuple[str, str, str, str]]:
        out = git("log", "--all", "--no-merges", f"--author={padrao}", "--regexp-ignore-case",
                  "--format=%H|%h|%ad|%s", "--date=format:%d/%m/%Y")
        return [tuple(l.split("|", 3)) for l in out.splitlines() if l]  # type: ignore[misc]

    def resumo(lista, destaques: list[str]) -> str:
        if not lista:
            return '<span class="alerta">Nenhum commit com este autor no repositório. A equipe deve indicar a evidência (commit, PR ou artefato) antes do envio.</span>'
        sel = [c for c in lista if any(d in c[3] for d in destaques)][:5] or lista[:5]
        links = "<br>".join(f'{a(f"{URL_REPO}/commit/{c[0]}", c[1])} {esc(c[3][:70])}' for c in sel)
        return f"<b>{len(lista)} commits</b> ({lista[-1][2]} a {lista[0][2]}). Destaques:<br>{links}"

    nyrx = commits("nyrx")
    pedro = commits("pedro")
    return [
        ["Nyrx Oliveira de Aquino Farias (Nyrx / NyrxScar)",
         "Admin/Ops — entrada e proxy (ingress/TLS), deploy no Azure Container Apps, segurança (gitleaks, hook, IAM), observabilidade, FinOps, desempenho (cache do Inc. 6), RUNBOOK e frontend",
         resumo(nyrx, ["cache", "War Room", "Blindagem", "Entrega Final", "RUNBOOK", "docker"])],
        ["João Pedro Silva (Pedro Silva)<br>Benvenutti<br>Gabriel Xavier",
         "Dev Backend + Engenharia de dados + SRE/FinOps — pipeline ETL raw→silver (Parquet), camadas de armazenamento, API FastAPI/DuckDB, Dockerfiles, deploy inicial no Azure, automação de atualização dos dados, monitoramento e custos",
         resumo(pedro, ["etl", "api", "infra", "Azure", "docker", "automatico"])
         + "<br><i>Commits registrados em conjunto pelos três integrantes no histórico do autor João Pedro Silva.</i>"],
    ]


def versoes() -> str:
    """Tabela das tags de versão por incremento (git tag anotada)."""
    linhas = []
    for l in git("tag", "-l", "inc*", "--sort=creatordate", "--format=%(refname:short)|%(contents:subject)").splitlines():
        nome, desc = l.split("|", 1)
        c = git("rev-list", "-n", "1", nome).strip()
        data = git("show", "-s", "--format=%ad", "--date=format:%d/%m/%Y", c).strip()
        linhas.append([a(f"{URL_REPO}/tree/{nome}", nome), a(f"{URL_REPO}/commit/{c}", c[:7]), data, esc(desc)])
    final = git("rev-list", "-n", "1", "entrega-final").strip() if git("tag", "-l", "entrega-final").strip() else ""
    linhas.sort(key=lambda r: r[0])
    linhas.append([a(f"{URL_REPO}/tree/entrega-final", "entrega-final"),
                   a(f"{URL_REPO}/commit/{final}", final[:7]) if final else "merge do PR #4",
                   "14/12/2026", "Versão entregue: este PDF, RUNBOOK e evidências 14–19 na <code>main</code>"])
    return tabela(["Tag", "Commit", "Data", "Conteúdo"], linhas, "peq")


# ----------------------------------------------------------------------------- diagramas
def svg_arquitetura(spof: bool = False) -> str:
    def caixa(x, y, w, h, titulo, linhas=(), cor="#e8f1fb", borda="#1f4e79", tit_cor="#0b2a4a"):
        t = f'<rect x="{x}" y="{y}" width="{w}" height="{h}" rx="6" fill="{cor}" stroke="{borda}" stroke-width="1.3"/>'
        t += f'<text x="{x + w / 2}" y="{y + 16}" text-anchor="middle" font-weight="700" font-size="11" fill="{tit_cor}">{esc(titulo)}</text>'
        for i, l in enumerate(linhas):
            t += f'<text x="{x + w / 2}" y="{y + 31 + i * 12}" text-anchor="middle" font-size="9" fill="#333">{esc(l)}</text>'
        return t

    def marca(x, y, n):
        return (f'<circle cx="{x}" cy="{y}" r="9" fill="#c0392b"/><text x="{x}" y="{y + 3.5}" text-anchor="middle" '
                f'font-size="10" font-weight="700" fill="#fff">{n}</text>') if spof else ""

    mid = "s" if spof else "a"
    s = ['<svg viewBox="0 0 760 415" xmlns="http://www.w3.org/2000/svg" font-family="Helvetica, Arial, sans-serif">',
         f'<defs><marker id="m{mid}" markerWidth="8" markerHeight="8" refX="7" refY="3" orient="auto"><path d="M0,0 L7,3 L0,6 z" fill="#444"/></marker></defs>']
    # zona pública / internet
    s.append('<rect x="5" y="5" width="140" height="405" rx="8" fill="#fff7e6" stroke="#d68910" stroke-dasharray="5 3"/>')
    s.append('<text x="75" y="22" text-anchor="middle" font-size="10" font-weight="700" fill="#a04000">INTERNET (pública)</text>')
    s.append(caixa(15, 60, 120, 58, "Usuário", ["navegador (Brasil)", "HTTPS 443"], cor="#fff", borda="#a04000"))
    s.append(caixa(15, 190, 120, 58, "GitHub", ["código + PR na main", "Actions semanal"], cor="#fff", borda="#555"))
    s.append(caixa(15, 300, 120, 58, "INEP (raw)", ["microdados ENEM", "zip ~520 MB/edição"], cor="#fff", borda="#555"))
    # Azure
    s.append('<rect x="160" y="5" width="595" height="405" rx="8" fill="#f4f8fc" stroke="#1f4e79"/>')
    s.append('<text x="457" y="22" text-anchor="middle" font-size="10.5" font-weight="700" fill="#1f4e79">Microsoft Azure · southafricanorth · rg-radar-enem</text>')
    s.append(caixa(175, 45, 150, 80, "Ingress gerenciado", ["Envoy (proxy de borda)", "TLS Microsoft · 80→301→443", "só 443 exposto", "escala por conexões HTTP"], cor="#fdebd0", borda="#a04000"))
    # ambiente privado
    s.append('<rect x="340" y="38" width="405" height="232" rx="8" fill="#eaf5ea" stroke="#1e8449" stroke-dasharray="5 3"/>')
    s.append('<text x="542" y="53" text-anchor="middle" font-size="9.5" font-weight="700" fill="#1e8449">Ambiente Container Apps — rede gerenciada PRIVADA (sem IP público por contêiner)</text>')
    s.append(caixa(355, 65, 170, 72, "radar-web", ["nginx-unprivileged :8080", "React estático · 0,25 vCPU/0,5 GiB", "réplicas 0–2"], cor="#fff", borda="#1e8449"))
    s.append(caixa(555, 65, 178, 100, "radar-api", ["FastAPI + DuckDB :8000", "0,5 vCPU / 1 GiB · réplicas 0–4", "usuário não-root · cache LRU", "silver Parquet 167 MB", "embutida na imagem (read-only)"], cor="#fff", borda="#1e8449"))
    s.append(caixa(555, 185, 178, 70, "Sem banco / sem cache externo", ["nenhuma porta 5432/6379/22", "dados só via agregados k≥25"], cor="#f9f9f9", borda="#999"))
    s.append(caixa(355, 185, 170, 70, "Segredos", ["credencial ACR (secret do app)", "API não usa credenciais"], cor="#f9f9f9", borda="#999"))
    # plataforma
    s.append(caixa(175, 300, 150, 70, "ACR radarenem2026", ["registry privado (Basic)", "tags vN imutáveis", "= backup da silver"], cor="#e8f1fb"))
    s.append(caixa(345, 300, 190, 70, "Log Analytics", ["stdout/stderr dos contêineres", "logs de sistema (restart/OOM)", "retenção 30 dias"], cor="#e8f1fb"))
    s.append(caixa(555, 300, 178, 70, "Monitor + Cost Mgmt", ["sonda /health · alerta p95/5xx", "saldo do crédito · budget proposto"], cor="#e8f1fb"))
    # setas (polilinhas por corredores livres, sem cruzar caixas)
    def poly(pts, rot="", lx=0, ly=0, dash=False):
        d = ' stroke-dasharray="4 3"' if dash else ""
        pts_s = " ".join(f"{x},{y}" for x, y in pts)
        t = f'<polyline points="{pts_s}" fill="none" stroke="#444" stroke-width="1.3" marker-end="url(#m{mid})"{d}/>'
        if rot:
            t += f'<text x="{lx}" y="{ly}" text-anchor="middle" font-size="8.5" fill="#1f4e79">{esc(rot)}</text>'
        return t

    s.append(poly([(135, 89), (175, 85)], "HTTPS", 155, 80))
    s.append(poly([(325, 75), (355, 90)]))
    s.append(poly([(325, 115), (340, 150), (555, 150)], "/v1/* (consultas JSON)", 447, 146))
    s.append(poly([(135, 230), (250, 300)], "docker push", 170, 280))
    s.append(poly([(285, 300), (285, 280), (538, 280), (538, 175), (600, 175), (600, 166)], "pull da imagem", 420, 276, dash=True))
    s.append(poly([(733, 115), (750, 115), (750, 290), (440, 290), (440, 300)], "logs", 600, 287, dash=True))
    s.append(poly([(135, 329), (175, 329)], "ETL", 155, 323))
    s.append('<text x="457" y="392" text-anchor="middle" font-size="8.5" fill="#555">Fluxo: navegador → ingress (TLS) → radar-web (HTML/JS); navegador → ingress → radar-api (consultas).</text>')
    s.append('<text x="457" y="405" text-anchor="middle" font-size="8.5" fill="#555">O pipeline transforma raw → silver fora da nuvem e publica a imagem no ACR, de onde o Container Apps a puxa.</text>')
    if spof:
        s += [marca(562, 62, 1), marca(178, 45, 2), marca(728, 158, 3), marca(178, 300, 4), marca(132, 190, 5), marca(132, 300, 6), marca(168, 12, 7)]
    s.append("</svg>")
    return "".join(s)


def svg_rede_local() -> str:
    return """<svg viewBox="0 0 760 170" xmlns="http://www.w3.org/2000/svg" font-family="Helvetica, Arial, sans-serif" font-size="9.5">
<defs><marker id="m2" markerWidth="8" markerHeight="8" refX="7" refY="3" orient="auto"><path d="M0,0 L7,3 L0,6 z" fill="#444"/></marker></defs>
<rect x="5" y="5" width="150" height="160" rx="6" fill="#fff7e6" stroke="#d68910" stroke-dasharray="4 3"/>
<text x="80" y="22" text-anchor="middle" font-weight="700">Host (loopback)</text>
<text x="80" y="60" text-anchor="middle">127.0.0.1:8080 → web</text><text x="80" y="80" text-anchor="middle">127.0.0.1:8000 → api</text>
<text x="80" y="115" text-anchor="middle" fill="#c0392b">nada em 0.0.0.0</text>
<rect x="175" y="5" width="300" height="160" rx="6" fill="#eaf5ea" stroke="#1e8449"/>
<text x="325" y="22" text-anchor="middle" font-weight="700" fill="#1e8449">rede "front" (bridge)</text>
<rect x="190" y="45" width="120" height="60" rx="5" fill="#fff" stroke="#1e8449"/><text x="250" y="65" text-anchor="middle" font-weight="700">radar-web</text><text x="250" y="80" text-anchor="middle">read_only · cap_drop ALL</text><text x="250" y="93" text-anchor="middle">256 MiB · 0,25 CPU</text>
<rect x="340" y="45" width="120" height="60" rx="5" fill="#fff" stroke="#1e8449"/><text x="400" y="65" text-anchor="middle" font-weight="700">radar-api</text><text x="400" y="80" text-anchor="middle">read_only · cap_drop ALL</text><text x="400" y="93" text-anchor="middle">1 GiB · 0,5 CPU · uid 1001</text>
<rect x="495" y="5" width="260" height="160" rx="6" fill="#f2f2f2" stroke="#7f8c8d" stroke-dasharray="4 3"/>
<text x="625" y="22" text-anchor="middle" font-weight="700">rede "interna" (internal: true)</text>
<text x="625" y="45" text-anchor="middle">sem saída p/ internet, sem ports:</text>
<text x="625" y="62" text-anchor="middle">reservada p/ banco/cache futuro</text>
<rect x="545" y="85" width="160" height="50" rx="5" fill="#fff" stroke="#7f8c8d"/><text x="625" y="103" text-anchor="middle" font-weight="700">silver (volume :ro)</text><text x="625" y="118" text-anchor="middle">./data/silver → /data/silver</text>
<line x1="155" y1="57" x2="190" y2="65" stroke="#444" marker-end="url(#m2)"/><polyline points="155,77 175,125 400,125 400,106" fill="none" stroke="#444" marker-end="url(#m2)"/>
<line x1="460" y1="90" x2="545" y2="105" stroke="#444" stroke-dasharray="4 3" marker-end="url(#m2)"/><text x="503" y="88" text-anchor="middle">leitura</text>
</svg>"""


def svg_camadas() -> str:
    cols = [
        ("raw", "#fdebd0", "#a04000", ["Microdados ENEM (zip + CSV)", "INEP → data/bronze (local/CI)", "~520 MB zip · ~1,7 GB CSV/edição", "efêmero: apagado após o ETL", "não sobe para a nuvem"]),
        ("processed (silver)", "#e8f1fb", "#1f4e79", ["Parquet + Snappy, Hive", "ano=/uf_prova= (162 arquivos)", "25,7 M linhas · 167 MB", "21 colunas canônicas tipadas", "manifesto SHA-256 por edição"]),
        ("analytics", "#eaf5ea", "#1e8449", ["DuckDB embutido na API", "agregados sob demanda", "percentil, quantis, histograma", "k-anonimato (k ≥ 25)", "cache LRU em memória (Inc. 6)"]),
        ("app", "#f5eef8", "#6c3483", ["JSON das rotas /v1/*", "SPA React (nginx)", "nada persistido do usuário", "nota fica no navegador", "sem cookies / sem login"]),
    ]
    s = ['<svg viewBox="0 0 760 175" xmlns="http://www.w3.org/2000/svg" font-family="Helvetica, Arial, sans-serif">',
         '<defs><marker id="m3" markerWidth="8" markerHeight="8" refX="7" refY="3" orient="auto"><path d="M0,0 L7,3 L0,6 z" fill="#444"/></marker></defs>']
    for i, (t, cor, borda, linhas) in enumerate(cols):
        x = 8 + i * 190
        s.append(f'<rect x="{x}" y="8" width="165" height="160" rx="7" fill="{cor}" stroke="{borda}" stroke-width="1.4"/>')
        s.append(f'<text x="{x + 82}" y="28" text-anchor="middle" font-weight="700" font-size="12" fill="{borda}">{t}</text>')
        for j, l in enumerate(linhas):
            s.append(f'<text x="{x + 82}" y="{52 + j * 21}" text-anchor="middle" font-size="9.3">{esc(l)}</text>')
        if i < 3:
            s.append(f'<line x1="{x + 166}" y1="88" x2="{x + 189}" y2="88" stroke="#444" stroke-width="1.5" marker-end="url(#m3)"/>')
    s.append("</svg>")
    return "".join(s)


# ----------------------------------------------------------------------------- documento
def montar() -> str:
    x = numeros_experimento()
    A, D = x["antes"], x["depois"]
    hoje = date.today().strftime("%d/%m/%Y")
    tem_azure = (EV / "18-azure-inventario-depois.txt").exists()
    tem_local = (EV / "17-limpeza-recursos-locais.txt").exists()

    def ms(v: str) -> str:
        return f"{float(v):,.1f}".replace(",", "X").replace(".", ",").replace("X", ".")

    p = []
    # ------------------------------------------------------------------ capa / pág. 1
    p.append(f"""
<header class="capa">
  <div class="kicker">SENAI/SC • Ensino Superior • Computação em Nuvem (4ª fase CDIA)</div>
  <h1>Checklist Unificado de Entrega Final</h1>
  <div class="sub">Infraestrutura em Nuvem — Projeto Integrador Radar ENEM · Av 2 (Incrementos 1 a 7) + Av 3 (EaD 4, 5 e 6)</div>
</header>
{tabela(["Identificação da Equipe", ""], [
    ["<b>Equipe / Grupo</b>", EQUIPE],
    ["<b>Repositório no GitHub</b>", a(URL_REPO)],
    ["<b>URL Pública (Radar ENEM)</b>", f"Site: {a(URL_SITE)}<br>API: {a(URL_API)} · health check: {a(URL_API + '/health', '/health')}"],
    ["<b>Documento gerado em</b>", f"{hoje}, a partir de {arq('ops/entrega-final/gerar_pdf.py')} (commit {git('rev-parse', '--short', 'HEAD').strip()})"],
], "kv")}
{tabela(["Integrante (nome completo)", "Camada(s) da infraestrutura sob responsabilidade", "Commits / evidências no GitHub"], contribuicao(), "autoria")}
<div class="regra"><b>Regra eliminatória de segurança — atendida.</b> O gitleaks 8.30.1 varreu as {git('rev-list', '--all', '--count').strip()} revisões de todas as branches e a árvore de trabalho e <b>não encontrou nenhuma credencial</b> (item 3). A API não usa credenciais; os únicos segredos de deploy ficam fora do Git (<code>.azure-deploy-vars.sh</code>, <i>secrets</i> do Container Apps e do GitHub Actions).</div>
""")
    # ------------------------------------------------------------------ resumo de status
    st = [
        ("1", "Segregação de rede e portas mínimas", "✔"), ("2", "Isolamento de dados e banco", "✔"),
        ("3", "Zero credenciais no repositório", "✔"), ("4", "IAM e matriz de permissões", "✔"),
        ("5", "Logs, métricas e registro de falha", "✔"), ("6", "Alerta operacional proposto", "✔"),
        ("7", "Planilha de custos e ociosidade", "✔"), ("8", "Mapeamento de SPOF", "✔"),
        ("9", "Consulta representativa", "✔"), ("10", "Linha de base (antes)", "✔"),
        ("11", "Melhoria técnica aplicada", "✔"), ("12", "Comparativo antes × depois", "✔"),
        ("13", "URL pública e deploy", "✔"), ("14", "Arquitetura final e justificativa", "✔"),
        ("15", "Camadas de dados, volumetria e retenção", "✔"), ("16", "RUNBOOK.md", "✔"),
        ("17", "Backup e recuperação", "✔"), ("18", "Limpeza de recursos ociosos", "✔" if tem_azure else "Parcial"),
    ]
    p.append('<h2 class="quebra">Sumário e status dos 18 itens</h2>')
    p.append(tabela(["#", "Item", "Status", "#", "Item", "Status"],
                    [[f'<a href="#item{st[i][0]}">{st[i][0]}</a>', st[i][1], st[i][2], f'<a href="#item{st[i + 9][0]}">{st[i + 9][0]}</a>', st[i + 9][1], st[i + 9][2]] for i in range(9)], "resumo"))
    p.append(f"""<p class="nota">Material de apoio no repositório: {arq('RUNBOOK.md')} (operação), {arq('docs/war-room/RELATORIO.md')} (Operação Blindagem &amp; War Room — EaD 4 e 5),
{arq('DEPLOY_AZURE.md')} (deploy), {arq('docs/war-room/evidencias', 'evidências 01–13')} e {arq('docs/entrega-final/evidencias', 'evidências 14–19')} (saídas brutas de comandos).</p>""")

    # ------------------------------------------------------------------ BLOCO 1
    p.append('<h2 class="quebra">Bloco 1 — Segurança, Redes e Observabilidade (Incrementos 4 e 5 · EaD 4 e 5)</h2>')
    p.append(item(1, "Segregação de rede e portas mínimas", "✔ atendido", f"""
<p><b>Produção (Azure Container Apps).</b> A única porta exposta à internet é a <b>443</b> do ingress gerenciado (Envoy com TLS da Microsoft; a porta 80 só responde <code>301</code> para HTTPS). Os contêineres ficam na rede privada do ambiente, sem IP público próprio. Não existe banco, cache nem SSH, então não há 5432, 6379 ou 22 para abrir. Os números de 1 a 7 do diagrama estão explicados no item 8.</p>
<div class="diag">{svg_arquitetura(spof=False)}</div>
{tabela(["Porta", "Serviço", "Exposição", "Justificativa"], [
    ["443/tcp", "Ingress → radar-web:8080 e radar-api:8000", "Pública (0.0.0.0/0)", "Único ponto de entrada; TLS obrigatório"],
    ["80/tcp", "Ingress", "Pública, só redireciona", "<code>301</code> → HTTPS (evidência 15)"],
    ["8000, 8080", "Contêineres", "Rede privada do ambiente", "Testadas de fora: fechadas"],
    ["22, 5432, 3306, 6379, 27017", "—", "Inexistentes", "Sem SSH, banco ou cache; testadas de fora: fechadas"],
])}
<p><b>Ambiente local (<code>docker-compose.yml</code>).</b> Portas publicadas só em <code>127.0.0.1</code>, rede <code>interna</code> com <code>internal: true</code> reservada para qualquer banco futuro, FS somente leitura e <code>cap_drop: [ALL]</code>.</p>
<div class="diag">{svg_rede_local()}</div>
{ev(EV / "15-disponibilidade-externa.txt", 29, 40)}
{ev(EV_WR / "09-docker-portas-redes-camadas.txt", 1, 16)}"""))

    p.append(item(2, "Isolamento de dados e banco", "✔ atendido", f"""
<p>O Radar ENEM <b>não tem banco de dados</b>. A camada processed (silver, 167 MB de Parquet) está <b>dentro da imagem</b> <code>radar-api-comdados</code>, em <code>/data/silver</code>, e só é lida pelo processo da API (usuário <code>radar</code>, uid 1001, FS read-only). Não há rota que sirva arquivos: o que sai da API são apenas agregados com k ≥ 25. A imagem fica num ACR privado, acessível só com credencial. Localmente, a silver é montada <code>:ro</code> e não tem porta publicada.</p>
<pre>{esc(chr(10).join(l for l in (RAIZ / "docker-compose.yml").read_text().splitlines() if re.search(r"^  [a-z]+:$|^    (volumes|ports|networks|read_only|cap_drop|internal):|^      - ([.]/data|.127)", l)))}</pre>
{ev(EV / "15-disponibilidade-externa.txt", 17, 22)}
{ev(EV_WR / "03-portas-e-isolamento.txt", 1, 17)}
<p class="nota">Pendência identificada: o Storage Account criado no Passo 3 do deploy (Azure Files) ficou <b>órfão</b>, porque o ambiente <i>express</i> não monta volumes e a silver foi para a imagem. No inventário do item 18 (evidência 18) ele já não aparece: o grupo de recursos não tem nenhuma conta de armazenamento.</p>"""))

    p.append(item(3, "Zero credenciais no repositório", "✔ atendido", f"""
<p>Auditoria refeita em {hoje} sobre <b>todas as branches</b> e sobre a árvore de trabalho com os arquivos desta entrega. O hook {arq('.githooks/pre-commit')} roda <code>gitleaks protect --staged</code> e bloqueia commits com segredo; a prova de fogo está na evidência 02. O arquivo <code>.env</code> está no <code>.gitignore</code>, e o {arq('.env.example')} traz só os nomes das variáveis.</p>
{ev(EV / "16-auditoria-credenciais.txt", 1, 32)}
{ev(EV_WR / "02-prova-de-fogo-pre-commit.txt", 6, 9)}{ev(EV_WR / "02-prova-de-fogo-pre-commit.txt", 17, 28)}"""))

    p.append(item(4, "IAM e matriz de permissões (EaD 4)", "✔ atendido", f"""
<p>Princípio do menor privilégio: ninguém usa a conta Owner da assinatura no dia a dia, e cada papel recebe só o escopo de que precisa.</p>
{tabela(["Identidade / papel", "Quem", "Acessa o quê", "Permissão atribuída (Azure RBAC)", "Justificativa", "Negado explicitamente"], [
    ["Admin / Ops", "Nyrx", "Assinatura, ACR, Container Apps, segredos de deploy", "<code>Contributor</code> no <code>rg-radar-enem</code>; <code>AcrPush</code>", "Único papel que publica versões e altera infraestrutura", "Apagar dados (lock <code>CanNotDelete</code>)"],
    ["Dev Backend", "João Pedro Silva", "Repositório, logs", "Push em branch + PR obrigatório na <code>main</code>; <code>Reader</code> + <code>Log Analytics Reader</code>", "Diagnostica erros sem poder mudar a produção", "Segredos de deploy e escrita em recursos"],
    ["Eng. de Dados", "Benvenutti", "Pipeline raw → silver", "<code>AcrPush</code> só no repositório de imagens de dados; GitHub Actions", "Publica silver nova sem tocar em rede ou IAM", "Firewall, IAM, billing"],
    ["SRE / FinOps", "Gabriel Xavier", "Métricas, alertas, custos", "<code>Monitoring Contributor</code> + <code>Cost Management Contributor</code>", "Cria alertas e budgets sem alterar a computação", "Criar, alterar ou apagar recursos"],
    ["radar-api (identidade do app)", "Serviço", "Silver embutida", "Nenhuma permissão de nuvem; processo não-root, FS read-only", "A API não precisa chamar nenhum serviço Azure", "Escrita em disco, rede de saída para dados"],
    ["GitHub Actions", "Workflow semanal", "ACR (push de imagem)", "Usuário do ACR via <i>secret</i>; <b>sem</b> acesso ao Container App", "O plano estudante não permite service principal; o deploy final fica com o Admin/Ops", "Alterar apps ou o grupo de recursos"],
], "peq")}
<p><b>Plano de correção das pendências da auditoria</b> (os comandos estão em {arq('ops/entrega-final/aplicar_producao.sh')} e no {arq('RUNBOOK.md')}):</p>
{tabela(["#", "Pendência encontrada", "Risco", "Correção", "Responsável", "Situação"], [
    ["P1", "<code>/docs</code>, <code>/redoc</code> e <code>/openapi.json</code> públicos em produção (evidência 15)", "Médio: expõe o esquema completo da API", "<code>RADAR_DOCS_HABILITADO=false</code> (7 testes) aplicado no Container App", "Admin/Ops", "<b>Resolvido</b>: as três rotas respondem 404 (evidências 18 e 19)"],
    ["P2", "Credencial <i>admin</i> do ACR usada no pull e no workflow", "Médio: uma senha com push e pull", "Trocar por token de escopo (<code>az acr token create --scope-map _repositories_pull</code>) para o app e <code>_repositories_push</code> para o CI", "Admin/Ops", "Planejado"],
    ["P3", "Storage Account órfão com chave de acesso", "Baixo/custo", "Apagar (item 18)", "Admin/Ops", "<b>Resolvido</b>: nenhuma conta no inventário (evidência 18)"],
    ["P4", "Hook <code>pre-commit</code> depende de cada clone ativar <code>core.hooksPath</code>", "Médio", "Ativado neste clone durante a auditoria; cada integrante roda <code>git config core.hooksPath .githooks</code>; gitleaks também no CI", "Todos", "Em andamento"],
    ["P5", "Benvenutti e Gabriel Xavier sem contas atribuídas no Azure", "Baixo: sem acesso, o trabalho concentra no Admin", "Convidar como usuários convidados com os papéis acima (nunca Owner)", "Admin/Ops", "Planejado"],
    ["P6", "Exclusão acidental do grupo de recursos", "Alto", "Lock <code>CanNotDelete</code> no <code>rg-radar-enem</code>", "Admin/Ops", "<b>Resolvido</b>: lock <code>nao-apagar-dados</code> ativo (evidência 18)"],
], "peq")}
<p class="nota">Política de Deny explícito no formato IAM: {arq('docs/war-room/politica-deny-explicito.json')}. Auditoria anti-BOLA (OWASP API1): evidência {arq('docs/war-room/evidencias/04-auditoria-anti-bola.txt', '04')}.</p>"""))

    p.append(item(5, "Logs (sucesso e erro), métricas e registro de falha", "✔ atendido", f"""
<p><b>Logs reais</b> durante uma rajada mista (2xx + 404 + 422), com sucesso e erro visíveis no <code>docker logs</code>:</p>
{ev(EV_WR / "11-docker-logs.txt", 1, 9)}
<p><b>Medição de recursos</b> com <code>docker stats</code> (API limitada a 0,5 vCPU e 1 GiB, os mesmos limites do Azure) e tempo de resposta:</p>
{tabela(["Métrica", "Repouso", "Rajada (200 req / 10 threads)", "Leitura"], [
    ["CPU", "0,17%", "50,08% (teto de 0,5 vCPU)", "A CPU é o gargalo"],
    ["Memória", "52,5 MiB / 1 GiB", "86,4 MiB / 1 GiB", "Folga de mais de 10×"],
    ["NET I/O", "15,7 kB / 1,03 kB", "41,1 kB / 25,4 kB", "Proporcional ao tráfego"],
    ["Latência média / p95", "—", "27,2 / 130,4 ms", "Local, sem RTT"],
    ["Produção (Azure), 200 req", "~1,1 s por rota (RTT ≈ 360 ms)", "p95 10,7 s; 13 timeouts; 0 × 5xx", "Uma réplica satura com 10 conexões"],
])}
{ev(EV_WR / "10-docker-stats-carga.txt", 1, 14)}
<p><b>Indisponibilidade simulada</b> (engenharia do caos com contêineres reais; evidência coletada <i>antes</i> de recuperar):</p>
{tabela(["Falha injetada", "Sintoma", "Prova da causa", "Recuperação", "MTTR"], [
    ["A — <code>docker network disconnect</code>", "<code>/health</code> → 000", "<code>running (healthy)</code>, mas só na rede interna", "<code>docker network connect</code>", "0,7 s"],
    ["B — <code>docker pause</code>", "Timeout", "<code>State=paused</code>", "<code>docker unpause</code>", "3,4 s"],
    ["C — <code>docker stop</code>", "Conexão recusada", "<code>Exited (0)</code>, log “Shutting down”", "<code>docker start</code>", "3,1 s"],
    ["C' — limite de 32 MiB", "Crash", "<code>OOMKilled=true</code>, <code>Exit=137</code>", "Restaurar o limite", "—"],
    ["D — silver ausente", "<b>HTTP 503</b> <code>silver_acessivel:false</code>", "Processo vivo + 503 → o problema é o dado", "Restaurar o volume", "0,1 s"],
])}
{ev(EV_WR / "12-docker-chaos.txt", 1, 22)}"""))

    p.append(item(6, "Alerta operacional proposto", "✔ atendido", tabela(["Campo", "Especificação"], [
        ["Nome", "<b>radar-api-indisponivel-ou-lenta</b>"],
        ["Métrica monitorada", "Sonda externa em <code>GET /health</code> a cada 1 min (código HTTP e tempo de resposta) + taxa de respostas 5xx da métrica <code>Requests</code> do Container App"],
        ["Limiar / gatilho", "<code>/health</code> ≠ 200 <b>ou</b> p95 &gt; 3 s por <b>5 min consecutivos</b>; <b>ou</b> 5xx &gt; 2% das requisições em 5 min"],
        ["Severidade / canal", "Sev 2 · e-mail da equipe + notificação no celular do Admin/Ops (Action Group)"],
        ["Impacto esperado", "O usuário não consegue calcular o percentil: o site abre, mas os painéis ficam em erro ou passam de 10 s (timeout do cliente em 30 s). Quem está estudando pelo Radar perde o diagnóstico."],
        ["Ação de resposta", f"RUNBOOK §9: (1) coletar logs e estado da réplica <b>antes</b> de reiniciar; (2) 503 → silver ausente: rollback da imagem; timeout com CPU no teto → subir <code>--max-replicas</code>; sem resposta → <code>az containerapp revision restart</code>; (3) validar <code>/health</code> = 200 e uma consulta real; (4) registrar MTTR e causa raiz. {arq('RUNBOOK.md')}"],
        ["Por que este limiar", "Na War Room, o p95 sem carga ficou em ~1,1 s (só rede). Acima de 3 s por 5 min, há saturação real, não ruído. O alvo de produto (Req 6.3) é análise em ≤ 3 s."],
    ], "kv")))

    p.append(item(7, "Planilha de custos e controle de ociosidade (EaD 5)", "✔ atendido", f"""
<p>Estimativa mensal (30 dias) em preço de tabela USD do Azure Container Apps (Consumption): vCPU ativa US$ 0,000024/s, ociosa US$ 0,000003/s, memória US$ 0,000003/GiB·s, com franquia mensal grátis de 180 mil vCPU·s e 360 mil GiB·s. Crédito disponível: US$ 100 (Azure for Students).</p>
{tabela(["Serviço / recurso", "Config.", "Deploy original (min-replicas 1)", "Atual (evidência 18)", "Risco de cobrança inesperada", "Contenção"], [
    ["radar-api (Container Apps)", "0,5 vCPU / 1 GiB", "~US$ 11,7 ocioso · até US$ 38,9 se ativo 24/7", "~US$ 0 (min 0 / max 4 aplicado; escala a zero dentro da franquia)", "<b>Alto</b>: réplica mínima cobra 24/7", "min 0 / max 4; cache reduz CPU por consulta"],
    ["radar-web (Container Apps)", "0,25 vCPU / 0,5 GiB", "~US$ 5,8 ocioso", "~US$ 0 (min 0 / max 2 aplicado)", "Alto: nginx 24/7 para arquivos estáticos", "min 0 ou Static Web Apps Free"],
    ["Container Registry", "Basic, 10 GB", "~US$ 5,0", "~US$ 5,0", "Médio: tags antigas acumulam", "Manter 2 tags por repositório"],
    ["Storage Account (órfão)", "Standard LRS", "&lt; US$ 1", "US$ 0 (não existe mais)", "Órfão: nunca usado", "Removido"],
    ["Log Analytics", "Pay-as-you-go", "~US$ 0 (5 GB/mês grátis)", "~US$ 0", "Baixo; cresce com logs verbosos", "Retenção de 30 dias; sem corpo de requisição"],
    ["Egress de rede", "—", "~US$ 0 (100 GB/mês grátis)", "~US$ 0", "Baixo: respostas de poucos kB", "—"],
    ["<b>Total</b>", "", "<b>~US$ 22/mês</b> (crédito dura ~4,5 meses)", "<b>~US$ 5–6/mês</b> (~17 meses)", "", "Budget proposto: US$ 25 com alertas em 70/90/100%*"],
], "peq")}
<p class="nota">* O budget não aparece no inventário (<code>az consumption budget list</code> vazio, evidência 18): a assinatura Azure for Students não oferece budgets pela CLI. O controle é feito pelo saldo em <i>Microsoft Azure Sponsorships</i>, revisado toda semana pelo SRE/FinOps, e pela escala a zero, que já está aplicada. Detalhes e veredito de dimensionamento: {arq('docs/war-room/RELATORIO.md')} (Item 7). O cache do Incremento 6 reduz a CPU gasta por consulta repetida de ~280 ms para ~2 ms (item 12), o que mantém o consumo dentro da franquia mesmo com mais tráfego.</p>"""))

    # ------------------------------------------------------------------ BLOCO 2
    p.append('<h2 class="quebra">Bloco 2 — Disponibilidade, Desempenho e Otimização (Incremento 6 · EaD 6)</h2>')
    p.append(item(8, "Mapeamento de pontos únicos de falha (SPOF)", "✔ atendido", f"""
<div class="diag">{svg_arquitetura(spof=True)}</div>
{tabela(["#", "Ponto único de falha", "Efeito se falhar", "Mitigação proposta", "Custo × benefício", "Decisão"], [
    ["1", "Réplica única da <b>radar-api</b> (min 1, ou 0 com cold start)", "Site sem diagnóstico; saturou com 10 conexões na War Room", "Regra de escala HTTP (10 conexões/réplica), max 4; cache LRU com single-flight", "≈ US$ 0 extra: só paga réplicas sob carga", "<b>Adotar</b>"],
    ["2", "<b>Região única</b> (southafricanorth) e ingress do ambiente", "Indisponibilidade total se a região cair; +350 ms de RTT para o Brasil", "Mudar para <code>brazilsouth</code>; segunda região só com Front Door", "Mudar de região: custo zero e −300 ms por requisição. Front Door + 2ª região: ~US$ 35+/mês para um app acadêmico", "<b>Migrar de região</b>; multi-região descartada"],
    ["3", "Silver embutida em <b>uma</b> imagem", "Imagem corrompida → 503", "Tags vN imutáveis no ACR + rollback de revisão (RUNBOOK §10)", "Custo de armazenamento de 1 tag extra (~300 MB)", "<b>Adotado</b>"],
    ["4", "<b>ACR</b> Basic (sem geo-replicação)", "Sem pull: novas réplicas não sobem (as que estão rodando continuam)", "Cópia da imagem em segundo registry gratuito (GHCR) para DR", "US$ 0 (GHCR) vs. Premium US$ 50/mês", "<b>GHCR como reserva</b>"],
    ["5", "<b>GitHub Actions</b> e conta única do Admin com <code>az login</code>", "Sem atualização de dados nem deploy", "2º integrante com papel de deploy; workflow documentado", "US$ 0", "<b>Adotar</b>"],
    ["6", "<b>Fonte INEP</b> (portal externo)", "Sem ingestão de edição nova; o app continua no ar", "Manifesto SHA-256 + silver versionada; nada depende do INEP em tempo real", "US$ 0", "Aceito"],
    ["7", "<b>Assinatura estudante</b> (crédito de US$ 100)", "Crédito esgotado → todos os recursos param", "Escala a zero (aplicada) + acompanhamento do saldo; budget onde a assinatura permitir (item 7)", "US$ 0", "<b>Adotado em parte</b>"],
], "peq")}
<p><b>Balanceamento e zonas.</b> O ingress do Container Apps já distribui carga entre réplicas, e o ambiente pode ser criado com zona redundante. Para um serviço somente leitura, sem estado e com dados reprodutíveis, o maior ganho por real gasto é: escala horizontal sob demanda + região próxima ao usuário + rollback rápido. Multi-região ativa-ativa custaria mais que toda a infraestrutura atual para proteger contra um evento raro, então foi descartada.</p>"""))

    p.append(item(9, "Consulta representativa definida", "✔ atendido", f"""
<p><b>Rota:</b> <code>POST /v1/analise</code>, o coração do produto: “onde minha nota fica dentro do meu grupo?”. Ela calcula o <b>percentil</b> da nota, os quantis e o histograma da distribuição dentro de um <b>recorte socioeconômico</b>, aplicando k-anonimato.</p>
<pre>POST /v1/analise
{{"edicao": 2023, "area": "mt", "nota": 650,
 "recorte": {{"filtros": {{"renda_familiar": "B", "tipo_escola": "2"}}}}}}</pre>
<p><b>Por que esta é a consulta crítica:</b> sem filtro de UF, não há <i>partition pruning</i> por estado. O DuckDB lê todos os 27 arquivos Parquet da edição (~3,9 M linhas em 2023) e roda duas agregações: uma com <code>quantile_cont</code> e o percentil por contagem, e outra com o histograma em <code>GROUP BY</code>. É a rota mais cara do sistema e a mais usada pelo site (página Diagnóstico). Implementação: {arq('api/src/radar_api/nucleo.py')} e {arq('api/src/radar_api/consulta.py')}.</p>
<p><b>Ambientes de medição:</b> (a) <b>produção</b>, com a silver real de 167 MB, medida do Brasil (inclui rede); (b) <b>Docker local</b> com os mesmos limites do Azure (0,5 vCPU / 1 GiB) e uma silver de mesma escala (13,1 M linhas, 81 Parquet, 267 MB, gerada por {arq('ops/war-room/gerar_silver_sintetica.py')}), para isolar o custo do servidor e comparar antes × depois. Script: {arq('ops/desempenho/benchmark_consulta.py')}.</p>"""))

    seq_a = [e[2] for e in A["execs"]]
    seq_d = [e[2] for e in D["execs"]]
    p.append(item(10, "Medição de linha de base (antes)", "✔ atendido", f"""
{tabela(["Execução", "Docker local, sem cache (ms)", "Produção, consulta pesada: total (ms)", "Produção: servidor + 1 RTT (ms)"],
        [[str(i + 1), ms(seq_a[i]), v1, v2] for i, (v1, v2) in enumerate([("1.268", "567"), ("1.361", "624"), ("1.341", "597"), ("1.436", "669"), ("1.381", "625")])]
        + [["<b>Média</b>", f"<b>{ms(str(sum(map(float, seq_a)) / len(seq_a)))}</b>", "<b>1.358</b>", "<b>616</b>"]])}
<p>Rajada (local, 50 requisições, 10 threads, 5 recortes diferentes): <b>{ms(A['raj'][1])} req/s</b>, média {ms(A['raj'][2])} ms, <b>p95 {ms(A['raj'][3])} ms</b>, pico de CPU {A['cpu']}% (teto de 0,5 vCPU), pico de memória {A['mem']} MiB.</p>
<p class="nota">Em produção, ~350 ms de cada requisição são RTT até a África do Sul (medido na War Room). O tempo de servidor da consulta pesada fica em ~265 ms, coerente com os ~280 ms medidos no Docker local. Bruto: {arq('docs/entrega-final/evidencias/14b-linha-de-base-producao.txt', '14b')}.</p>
{ev(EV / "14-experimento-antes-depois-docker.txt", 1, 28)}"""))

    cache_src = (RAIZ / "api" / "src" / "radar_api" / "cache.py").read_text()
    trecho = cache_src[cache_src.index("    def obter_ou_calcular"): cache_src.index("    def estatisticas")]
    p.append(item(11, "Melhoria técnica aplicada: cache de resultados (LRU + single-flight)", "✔ atendido", f"""
<p><b>O quê.</b> Um cache LRU em memória, na própria API, para as três rotas analíticas (<code>/v1/analise</code>, <code>/v1/exploracao</code>, <code>/v1/comparacao</code>). A chave é a rota mais o JSON canônico da requisição, com chaves ordenadas.</p>
<p><b>Por que é seguro.</b> A silver é imutável durante a vida do processo (embutida na imagem ou montada <code>:ro</code>), então a mesma pergunta sempre tem a mesma resposta. Erros nunca entram no cache. O cache é configurável (<code>RADAR_CACHE_TAMANHO</code>, padrão 256; 0 desliga), observável (cabeçalho <code>X-Cache: HIT/MISS</code> e contadores no <code>/health</code>) e limitado (256 entradas de poucos kB, menos de 5 MB).</p>
<p><b>Achado durante o experimento — single-flight.</b> A primeira versão melhorou as execuções repetidas, mas na rajada o p95 continuou em ~11 s: 10 usuários pedindo o mesmo recorte frio geravam 10 varreduras simultâneas (<i>cache stampede</i>, 14 MISS para 5 chaves). A versão final faz as requisições iguais esperarem o cálculo que já está em andamento: <b>exatamente 5 MISS para 5 chaves</b>.</p>
<pre>{esc(trecho.strip())}</pre>
<p>Código: {arq('api/src/radar_api/cache.py')} · integração: {arq('api/src/radar_api/app.py')} · configuração: {arq('api/src/radar_api/config.py')} · testes: {arq('api/tests/test_cache.py')} (11 testes, incluindo concorrência e single-flight; a suíte da API segue verde, exceto 12 testes que exigem a silver real em <code>data/silver</code> e já falhavam antes da mudança).</p>"""))

    ganho_raj = float(D["raj"][1]) / float(A["raj"][1])
    p.append(item(12, "Comparativo de resultados (antes × depois)", "✔ atendido", f"""
{tabela(["Métrica (Docker, 0,5 vCPU / 1 GiB, silver de 13,1 M linhas)", "Antes (sem cache)", "Depois (LRU + single-flight)", "Variação"], [
    ["1ª execução do recorte (cache frio)", f"{ms(seq_a[0])} ms", f"{ms(seq_d[0])} ms", "≈ igual (o 1º acesso sempre varre)"],
    ["Execuções 2–5 do mesmo recorte (média)", f"{ms(str(sum(map(float, seq_a[1:])) / 4))} ms", f"{ms(str(sum(map(float, seq_d[1:])) / 4))} ms", f"<b>~{sum(map(float, seq_a[1:])) / sum(map(float, seq_d[1:])):.0f}× mais rápido</b>"],
    ["Rajada 50 req / 10 threads: throughput", f"{ms(A['raj'][1])} req/s", f"{ms(D['raj'][1])} req/s", f"<b>{ganho_raj:.0f}×</b>"],
    ["Rajada: latência média", f"{ms(A['raj'][2])} ms", f"{ms(D['raj'][2])} ms", f"−{(1 - float(D['raj'][2]) / float(A['raj'][2])) * 100:.0f}%"],
    ["Rajada: p95", f"{ms(A['raj'][3])} ms", f"{ms(D['raj'][3])} ms", f"−{(1 - float(D['raj'][3]) / float(A['raj'][3])) * 100:.0f}%"],
    ["Rajada: tempo total", f"{ms(A['raj'][0])} s", f"{ms(D['raj'][0])} s", ""],
    ["Varreduras DuckDB executadas (MISS)", "55 (todas)", f"{D['cache'][1]} (uma por recorte)", f"acertos: {D['cache'][0]}"],
    ["Pico de memória (docker stats)", f"{A['mem']} MiB", f"{D['mem']} MiB", "Cache &lt; 5 MB; sem efeito visível"],
    ["Erros HTTP", "0", "0", ""],
])}
<p><b>Desempenho × custo.</b> Sem cache, cada consulta pesada custa ~0,28 s da réplica de 0,5 vCPU. Com 10 usuários simultâneos, a fila passa de 10 s, e a única saída seria escalar (2–4 réplicas, até ~US$ 39/mês cada se ficassem ligadas). Com o cache, consultas repetidas custam ~2 ms de CPU, e uma única réplica atende 13× mais requisições por segundo. A mesma capacidade de pico sai <b>sem custo adicional</b>: o cache usa a memória já paga (a API ocupa ~85–125 MiB de 1 GiB). O limite está no primeiro acesso a cada recorte, que continua levando ~0,5 s. Por isso a escala horizontal sob demanda continua no plano. Ela fica para recortes novos, não para repetidos.</p>
<p><b>Revisão arquitetural final (EaD 6).</b> (1) <b>Mantido</b>: Container Apps com silver embutida, porque ela tira o armazenamento do caminho crítico e elimina um SPOF. (2) <b>Adicionado</b>: cache LRU com single-flight na API. (3) <b>Aplicado em produção</b>: escala 0–4 na API e 0–2 no site, <code>RADAR_DOCS_HABILITADO=false</code> e lock contra exclusão (evidência 18). (4) <b>Recomendado</b>: migrar para <code>brazilsouth</code>, porque ~350 ms de RTT pesam mais que o tempo de servidor em consultas com cache. (5) <b>Descartado por custo × benefício</b>: cache distribuído (Redis, ~US$ 16/mês) não compensa enquanto há uma réplica na maior parte do tempo; pré-calcular todos os recortes seria combinatório (11 dimensões × valores × notas); trocar a instância por uma maior seria pagar 24/7 por um pico raro.</p>
<p><b>Confirmação em produção</b> (Azure, silver real, depois do deploy): a mesma consulta, num recorte ainda não consultado, levou ~820 ms após o TLS no MISS e ~400 ms nos HITs. Como ~350 ms são o RTT até a África do Sul, o tempo de servidor caiu de ~470 ms para ~50 ms. Os contadores do cache aparecem no <code>/health</code>.</p>
{ev(EV / "19-verificacao-pos-aplicacao.txt", 14, 17)}
{ev(EV / "14-experimento-antes-depois-docker.txt", 30, 60)}"""))

    # ------------------------------------------------------------------ BLOCO 3
    p.append('<h2 class="quebra">Bloco 3 — Base Arquitetural, Persistência e Produção (Incrementos 1, 2, 3 e 7)</h2>')
    p.append(item(13, "URL pública funcional e processo de deploy", "✔ atendido", f"""
<p><b>Site:</b> {a(URL_SITE)}<br><b>API:</b> {a(URL_API)} · <b>Health:</b> {a(URL_API + '/health')}</p>
{img("site-diagnostico-resultado-recorte.png", f"Fluxo ponta a ponta em produção ({hoje}): nota 650 em Matemática, ENEM 2023 → percentil 79,2% sobre 2.692.427 notas reais, histograma e quantis vindos da API (captura completa: docs/entrega-final/img/site-diagnostico-resultado.png).", "82%")}
<div class="duas">{img("site-panorama.png", "Panorama: as 6 edições (2020–2025) carregadas da API em produção; rodapé “Serviço operacional”.")}{img("api-health.png", "GET /health em produção: 200, silver acessível, 6 edições.")}</div>
{ev(EV / "15-disponibilidade-externa.txt", 1, 19)}
<p><b>Serviço de hospedagem:</b> Azure Container Apps (Consumption, ambiente gerenciado), com imagens no Azure Container Registry. <b>Processo de deploy</b> (detalhado em {arq('DEPLOY_AZURE.md')} e {arq('RUNBOOK.md')}):</p>
<ol>
<li>Mudança entra por Pull Request na <code>main</code> (testes da API e do front rodam localmente; gitleaks no hook).</li>
<li><code>./deploy.sh api</code>: build da imagem base (multiestágio, não-root), build de <code>radar-api-comdados</code> com a silver, <code>docker push</code> com tag <code>vN</code> automática, <code>az containerapp update --image</code> (nova revisão) e teste do <code>/health</code>. Uma trava impede publicar uma silver sintética.</li>
<li><code>./deploy.sh web</code>: build do site com <code>VITE_API_URL</code> embutida, push, update e teste.</li>
<li>Dados: o workflow {arq('.github/workflows/atualizar-dados-enem.yml')} verifica o INEP toda segunda, reprocessa o que mudou, publica a imagem e abre uma issue; o Admin/Ops roda <code>./deploy.sh publicar</code>.</li>
<li>Rollback: reativar a revisão anterior ou apontar para a tag <code>v(N−1)</code> (RUNBOOK §10).</li>
</ol>
{tabela(["Variável", "Valor em produção", "Função"], [
    ["<code>RADAR_SILVER_ROOT</code>", "/data/silver", "Raiz da silver embutida"], ["<code>RADAR_AMBIENTE_REFERENCIA</code>", "azure", "Rótulo do /health"],
    ["<code>RADAR_LIMIAR_AGREGACAO</code>", "25", "k-anonimato"], ["<code>RADAR_CACHE_TAMANHO</code>", "256 (no ar; evidência 18)", "Cache do Inc. 6"],
    ["<code>RADAR_DOCS_HABILITADO</code>", "false (no ar; evidência 18)", "Esconde o esquema da API"], ["<code>PORT</code>", "8000", "Porta do uvicorn"],
    ["<code>VITE_API_URL</code> (build do site)", "URL da API", "Endereço chamado pelo navegador"],
], "peq")}"""))

    p.append(item(14, "Arquitetura final e justificativa de serviços", "✔ atendido", f"""
<p>O diagrama do item 1 é o diagrama final do ambiente implantado: entrada/proxy (ingress Envoy + TLS), backend (radar-api), front (radar-web), armazenamento (silver na imagem, ACR), segurança (rede privada do ambiente, não-root, read-only, segredos fora do Git) e monitoramento (Log Analytics, sonda de <code>/health</code>, budget).</p>
<p><b>Provedor: Microsoft Azure.</b> A equipe tem a assinatura Azure for Students (US$ 100 sem cartão), e o Container Apps tem franquia gratuita suficiente para o tráfego do projeto.</p>
<p><b>Modelo de serviço: PaaS de contêineres (Container Apps).</b> A aplicação já é empacotada em dois contêineres sem estado. O Container Apps entrega HTTPS, escala a zero, revisões com rollback e logs sem administrar sistema operacional.</p>
{tabela(["Alternativa", "Por que foi descartada"], [
    ["VM (IaaS) com Docker Compose", "Custo 24/7 (B1s ~US$ 8/mês + disco + IP), patches de SO, SSH exposto e TLS manual. Pior em segurança e operação para o mesmo resultado."],
    ["App Service (PaaS web)", "Plano B1 ~US$ 13/mês sempre ligado; sem escala a zero no plano básico."],
    ["Azure Functions (serverless)", "DuckDB e a silver de 167 MB pesam no cold start; o limite do pacote e o modelo de função exigiriam reescrever a API."],
    ["AKS (Kubernetes)", "Complexidade e custo do plano de controle e dos nós desproporcionais para 2 serviços."],
    ["Banco gerenciado (PostgreSQL/Azure SQL)", "Dados somente leitura e analíticos: Parquet + DuckDB é mais rápido para agregações e custa zero; um banco abriria porta e credencial."],
    ["Azure Files montado na API", "Plano original; o ambiente <i>express</i> do plano estudante não suporta volumes. A silver foi para a imagem (o que também tirou um SPOF)."],
], "peq")}
{tabela(["Risco técnico", "Probabilidade / impacto", "Tratamento"], [
    ["Região distante do usuário (+350 ms)", "Certa / médio", "Migrar para brazilsouth (item 8)"],
    ["Cold start com escala a zero (8–15 s na 1ª requisição)", "Alta / baixo", "min 1 em período de avaliação; aviso no RUNBOOK"],
    ["Crédito estudantil esgotar", "Média / alto", "Escala a zero (aplicada) + revisão semanal do saldo"],
    ["Imagem cresce com novas edições (silver embutida)", "Média / baixo", "~30 MB por edição; revisar ao passar de 1 GB"],
    ["Bloqueios do plano estudante (<code>az acr build</code>, service principal)", "Ocorreu / médio", "Build local + push; deploy manual pelo Admin/Ops"],
    ["Mudança de schema do INEP", "Ocorreu / médio", "Contratos por edição + PR de rascunho automático"],
], "peq")}"""))

    p.append(item(15, "Armazenamento, camadas de dados, volumetria e retenção", "✔ atendido", f"""
<div class="diag">{svg_camadas()}</div>
{tabela(["Camada", "Serviço de armazenamento", "Volumetria (medida/estimada)", "Retenção", "Controle de acesso", "Custo de persistência"], [
    ["<b>raw</b>", "Disco efêmero da máquina de ETL / runner do GitHub Actions (<code>data/bronze</code>, ignorado pelo Git)", "Medido: 2023 = 524 MB zip / 1.695 MB CSV; 2024 = 502 / 1.606 MB; 2025 = 518 / 489 MB. Estimado: ~3,1 GB zip para 6 edições", "Apagado após o ETL; a fonte permanente é o INEP (SHA-256 no manifesto)", "Dado público; não sai da máquina de ETL", "US$ 0"],
    ["<b>processed</b> (silver)", "Parquet Snappy particionado (<code>ano=</code>/<code>uf_prova=</code>) dentro da imagem no ACR; cópia versionada pelo workflow", "25,7 M linhas · 167 MB · 162 arquivos; crescimento ~30 MB/edição/ano", "Permanente; 2 versões de imagem no ACR", "Só a identidade da API lê (FS read-only); push no ACR só para Admin/Ops e CI", "Dentro dos 10 GB do ACR Basic (US$ 5/mês, já pago pelas imagens)"],
    ["<b>analytics</b>", "Memória da API: DuckDB + cache LRU", "&lt; 5 MB de cache; pico de RAM da API ~125 MiB", "Vida do processo (some no restart ou deploy)", "Somente agregados com k ≥ 25 saem da API", "US$ 0 (memória já contratada)"],
    ["<b>app</b>", "Bundle estático na imagem radar-web; respostas JSON", "~76 MB de imagem; respostas de poucos kB", "Nada persistido do usuário", "Público, somente leitura, HTTPS", "Incluído no Container Apps"],
], "peq")}
<p class="nota">Volumetria medida pelo pipeline (manifestos) e registrada em {arq('docs/implantacao.md')} §8. Redução de 98% entre CSV e Parquet: projeção de 21 colunas, tipagem e compressão colunar.</p>"""))

    p.append(item(16, "Documentação operacional (RUNBOOK.md)", "✔ atendido", f"""
<p>{arq('RUNBOOK.md')}, na raiz do repositório, cobre todos os tópicos exigidos:</p>
{tabela(["Tópico exigido", "Seção do RUNBOOK.md"], [
    ["Descrição do serviço", "§1"], ["Pré-requisitos", "§2"], ["Variáveis de ambiente (sem senhas)", "§3"],
    ["Comandos de inicialização", "§4 (compose local, deploy.sh)"], ["Portas expostas", "§5"], ["Health check", "§6"],
    ["Consulta de logs", "§7 (CLI e KQL)"], ["Monitoramento", "§8 (sinais e limiares)"], ["Atualização / rollback", "§10"],
    ["Diagnóstico e recuperação", "§9"], ["Backup", "§11"], ["Custos e limpeza", "§12"],
])}
<p>Procedimentos complementares de segurança e incidente: {arq('docs/war-room/RUNBOOK.md')}.</p>"""))

    p.append(item(17, "Plano de backup e recuperação (“o que fazer quando cair?”)", "✔ atendido", f"""
<p><b>Como os dados são preservados</b> (RUNBOOK §11): não há dado de usuário nem banco. A fonte da verdade é pública (INEP) e o pipeline é determinístico. A silver é preservada em três lugares: (1) cada imagem <code>radar-api-comdados:vN</code> no ACR é um snapshot imutável; (2) o workflow versiona silver e manifestos no Git ao ingerir uma edição nova; (3) cópia local do Admin/Ops. Código e configuração: GitHub + exportação YAML do Container App.</p>
{tabela(["Cenário", "Diagnóstico", "Restauração", "RTO"], [
    ["Contêiner travado / crash / OOM", "<code>/health</code> 000; <code>az containerapp logs show --type system</code>", "<code>az containerapp revision restart</code>", "minutos"],
    ["Deploy ruim (500 ou 503)", "Comparar revisões; <code>503 silver_acessivel:false</code>", "Reativar a revisão anterior ou a tag <code>v(N−1)</code>", "&lt; 5 min"],
    ["Silver corrompida", "503 com processo vivo", "Rollback da imagem; extrair <code>/data/silver</code> da imagem anterior", "&lt; 15 min"],
    ["Perda do grupo de recursos / região", "Portal e CLI sem recursos", "Recriar RG, ACR e ambiente (DEPLOY_AZURE.md) + <code>./deploy.sh all</code>", "~1 h (silver local) / ~2 h (reprocessando o INEP)"],
    ["Perda do repositório", "—", "Clone de qualquer integrante", "minutos"],
])}
<p>Passo a passo operacional (RUNBOOK §9): <b>detectar</b> (<code>curl /health</code>) → <b>coletar antes de reiniciar</b> (logs, réplicas) → <b>classificar pelo sintoma</b> (tabela de causa e ação) → <b>agir</b> → <b>validar</b> (<code>/health</code> 200 + consulta real) → <b>registrar MTTR</b> e causa raiz. A prática desse fluxo está nos exercícios de caos do item 5.</p>"""))

    if tem_azure:
        corpo18 = f"""
<p><b>Declaração.</b> Os recursos ociosos e de teste foram desligados ou removidos. A parte Azure foi executada com {arq('ops/entrega-final/aplicar_producao.sh')} pelo Admin/Ops em 14/12/2026, com o inventário coletado antes e depois (evidência 18). A parte local está na evidência 17.</p>
{tabela(["Recurso", "Antes", "Depois", "Efeito"], [
    ["radar-api: réplicas", "min 0 / max 1", "min 0 / <b>max 4</b>", "Sem custo ocioso; escala sob carga"],
    ["radar-web: réplicas", "min 0 / max 1", "min 0 / <b>max 2</b>", "Sem custo ocioso"],
    ["Storage Account órfão", "nenhum no grupo", "nenhum", "Já removido antes da coleta"],
    ["ACR <code>radar-api-comdados</code>", "v1, v2, v3", "<b>v2, v3</b>", "Tag antiga removida; v2 mantida para rollback"],
    ["ACR <code>radar-api</code> (imagem base)", "v1", "v1", "Residual: base antiga mantida pela regra das 2 últimas tags; pode ser apagada"],
    ["Lock <code>CanNotDelete</code>", "—", "<b>nao-apagar-dados</b>", "Protege contra exclusão acidental"],
    ["<code>RADAR_DOCS_HABILITADO</code>", "—", "<b>false</b>", "/docs, /redoc e /openapi.json → 404"],
    ["Recursos ativos no grupo", "5", "5", "ACR, Log Analytics, ambiente, radar-api, radar-web: todos em uso"],
], "peq")}
{ev(EV / "18-azure-inventario-depois.txt", 1, 53)}
{img("azure-recursos.png", "Portal do Azure: recursos ativos no rg-radar-enem após a limpeza.") if (IMG / "azure-recursos.png").exists() else ""}"""
    else:
        corpo18 = '<div class="pend">Parte Azure ainda não executada: rode <code>./ops/entrega-final/aplicar_producao.sh</code> com <code>az login</code> e gere este PDF de novo.</div>'
    if tem_local:
        corpo18 += ev(EV / "17-limpeza-recursos-locais.txt", 1, 45)
    else:
        corpo18 += '<div class="pend">Limpeza local (imagem do benchmark, laboratório WrongSecrets e silver sintética de 267 MB) ainda não registrada: evidência 17 pendente.</div>'
    p.append(item(18, "Limpeza de recursos ociosos", "✔ atendido" if tem_azure else "Parcial: falta a parte Azure", corpo18))

    # ------------------------------------------------------------------ conferência final
    p.append(f"""<h2>Conferência final antes do envio</h2>
{tabela(["Verificação", "Situação"], [
    ["Repositório único e versões identificáveis", f"Uma tag anotada por incremento (tabela abaixo) e PRs #1 a #4; Dockerfiles, compose e {arq('RUNBOOK.md')} na raiz; gitleaks sem achados."],
    ["Contribuição individual comprovada", "Tabela da página 1, gerada do <code>git log</code> com links para os commits de cada integrante: Nyrx no próprio histórico; Pedro Silva, Benvenutti e Gabriel Xavier no histórico conjunto do autor João Pedro Silva."],
    ["Evidências autossuficientes no PDF", "Cada item traz captura, saída de comando ou trecho de código; os arquivos completos estão no repositório."],
    ["Teste de disponibilidade externa", f"Feito pela internet pública em {hoje} (evidência 15): site, <code>/health</code> e consulta real com 200."],
], "kv")}
<h3>Versões identificáveis por incremento</h3>
{versoes()}""")
    return "\n".join(p)


CSS = """
@page { size: A4; margin: 14mm 13mm 16mm 13mm;
  @bottom-left { content: "SENAI/SC • Computação em Nuvem • Entrega Final (Radar ENEM)"; font: 8pt Helvetica; color: #777; }
  @bottom-right { content: "Página " counter(page) " de " counter(pages); font: 8pt Helvetica; color: #777; } }
body { font-family: Helvetica, Arial, sans-serif; font-size: 9.6pt; color: #1b1b1b; line-height: 1.38; }
.capa { border-bottom: 3px solid #0b3d6e; margin-bottom: 10px; padding-bottom: 6px; }
.kicker { color: #0b3d6e; font-weight: 700; font-size: 9pt; letter-spacing: .04em; }
h1 { font-size: 21pt; margin: 4px 0 2px; } .sub { color: #555; }
h2 { color: #0b3d6e; font-size: 13.5pt; border-bottom: 1px solid #c9d6e3; padding-bottom: 3px; margin-top: 16px; }
h2.quebra { break-before: page; }
h2, h3 { break-after: avoid; }
h3 { font-size: 11pt; margin: 14px 0 6px; display: flex; align-items: center; gap: 8px; }
.num { background: #0b3d6e; color: #fff; border-radius: 4px; padding: 1px 7px; font-size: 10pt; }
.st { margin-left: auto; font-size: 8.5pt; padding: 2px 8px; border-radius: 10px; font-weight: 700; }
.st.ok { background: #e3f4e6; color: #1e7a34; } .st.par { background: #fff3cd; color: #8a6d00; }
table { width: 100%; border-collapse: collapse; margin: 6px 0 8px; font-size: 8.6pt; break-inside: auto; }
th { background: #0b3d6e; color: #fff; text-align: left; padding: 4px 5px; font-weight: 600; }
td { border: 1px solid #d5dde6; padding: 3.5px 5px; vertical-align: top; }
tr { break-inside: avoid; }
table.kv td:first-child { width: 28%; background: #f5f8fb; }
table.peq { font-size: 7.9pt; } table.autoria td { font-size: 8pt; } table.autoria td:first-child { width: 22%; font-weight: 600; }
table.resumo td:nth-child(3), table.resumo td:nth-child(6) { text-align: center; white-space: nowrap; }
pre { background: #f6f8fa; border: 1px solid #e1e4e8; border-radius: 4px; padding: 5px 7px; font-size: 7.1pt; line-height: 1.25;
      white-space: pre-wrap; word-break: break-all; margin: 2px 0 8px; }
.evlabel { font-size: 7.5pt; color: #555; margin-top: 6px; }
code { background: #eef2f6; padding: 0 3px; border-radius: 3px; font-size: 8.3pt; }
a { color: #0b5cad; text-decoration: none; word-break: break-all; }
.regra { border-left: 4px solid #1e7a34; background: #eef8f0; padding: 7px 10px; margin: 10px 0; }
.pend { border-left: 4px solid #d4a017; background: #fff8e1; padding: 6px 10px; margin: 8px 0; font-size: 8.8pt; }
.alerta { color: #a0420b; font-weight: 600; }
.nota { font-size: 8.4pt; color: #444; }
.diag { margin: 6px 0; } .diag svg { width: 100%; height: auto; }
figure { margin: 6px 0; text-align: center; break-inside: avoid; } figure img { border: 1px solid #ccd; }
figcaption { font-size: 8pt; color: #555; margin-top: 2px; }
.duas { display: flex; gap: 10px; } .duas figure { flex: 1; }
section.item { break-inside: auto; }
"""


def main() -> None:
    doc = f'<!DOCTYPE html><html lang="pt-BR"><head><meta charset="utf-8"><title>Radar ENEM — Entrega Final</title><style>{CSS}</style></head><body>{montar()}</body></html>'
    SAIDA_HTML.write_text(doc, encoding="utf-8")
    chrome = next((c for c in ("google-chrome", "chromium", "chromium-browser") if shutil.which(c)), None)
    if not chrome:
        sys.exit(f"HTML gerado em {SAIDA_HTML}; instale o Chrome/Chromium para imprimir o PDF.")
    subprocess.run([chrome, "--headless=new", "--disable-gpu", "--no-sandbox", "--no-pdf-header-footer",
                    f"--print-to-pdf={SAIDA_PDF}", SAIDA_HTML.as_uri()], check=True, capture_output=True)
    print(f"PDF: {SAIDA_PDF}")


if __name__ == "__main__":
    main()
