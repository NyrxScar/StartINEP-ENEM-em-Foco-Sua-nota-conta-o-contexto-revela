"""Gera uma camada silver SINTÉTICA em data/silver para testes locais (War Room).

Mesmo layout Hive da silver real (ano=<edicao>/uf_prova=<UF>/dados_0.parquet) e
mesmas colunas físicas de api/tests/fixtures_silver.py. Nenhum dado real do INEP.

Uso: python3 ops/war-room/gerar_silver_sintetica.py [destino] [linhas_por_particao]
Requer: duckdb (pip install duckdb).
"""

import sys
from pathlib import Path

import duckdb

DESTINO = Path(sys.argv[1] if len(sys.argv) > 1 else "data/silver")
LINHAS = int(sys.argv[2]) if len(sys.argv) > 2 else 1500
EDICOES = (2022, 2023, 2024)
REGIOES = {
    "Norte": "AC AP AM PA RO RR TO", "Nordeste": "AL BA CE MA PB PE PI RN SE",
    "Centro-Oeste": "DF GO MT MS", "Sudeste": "ES MG RJ SP", "Sul": "PR RS SC",
}

if DESTINO.exists() and any(DESTINO.iterdir()):
    sys.exit(f"{DESTINO} já existe e não está vazio; não sobrescrevo (pode ser a silver real).")

con = duckdb.connect()
con.execute("SELECT setseed(0.42)")
pares = ", ".join(f"('{uf}', '{reg}')" for reg, ufs in REGIOES.items() for uf in ufs.split())
nota = "CAST(greatest(0, least(1000, 520 + 90 * sqrt(-2 * ln(random() + 1e-9)) * cos(2 * pi() * random()))) AS FLOAT)"
con.execute(f"""
CREATE TABLE silver AS
SELECT e.ano, u.uf AS uf_prova, u.regiao,
  'Mun ' || u.uf AS municipio_prova,
  CAST(1 + floor(random() * 200) AS INT)::VARCHAR AS codigo_escola,
  CAST(1 + floor(random() * 2) AS TINYINT) AS localizacao_escola,
  CAST(1 + floor(random() * 10) AS TINYINT) AS faixa_etaria,
  CASE WHEN random() < 0.5 THEN 'M' ELSE 'F' END AS sexo,
  CAST(floor(random() * 6) AS TINYINT) AS cor_raca,
  CAST(1 + floor(random() * 3) AS TINYINT) AS tipo_escola,
  CAST(1 + floor(random() * 4) AS TINYINT) AS dependencia_adm_escola,
  random() < 0.1 AS treineiro,
  chr(65 + CAST(floor(random() * 10) AS INT)) AS renda_familiar,
  chr(65 + CAST(floor(random() * 7) AS INT)) AS escolaridade_pai,
  chr(65 + CAST(floor(random() * 7) AS INT)) AS escolaridade_mae,
  {nota} AS nota_cn, {nota} AS nota_ch, {nota} AS nota_lc, {nota} AS nota_mt,
  CAST(20 * floor(random() * 51) AS FLOAT) AS nota_redacao
FROM (SELECT unnest([{", ".join(map(str, EDICOES))}]) AS ano) e
CROSS JOIN (VALUES {pares}) u(uf, regiao)
CROSS JOIN range({LINHAS})
""")
DESTINO.mkdir(parents=True, exist_ok=True)
con.execute(f"COPY silver TO '{DESTINO.as_posix()}' (FORMAT PARQUET, PARTITION_BY (ano, uf_prova), FILENAME_PATTERN 'dados_{{i}}')")
print(f"silver sintética: {con.execute('SELECT count(*) FROM silver').fetchone()[0]} linhas em {DESTINO}")
