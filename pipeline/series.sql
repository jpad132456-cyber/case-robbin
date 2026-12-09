-- As séries públicas do momento da economia (D16q), do pouso ao ouro (C22).
--
-- O carga/series.py grava as respostas como vieram em ${pouso}/series/<carimbo>/:
--   sgs.<serie>.<parte>.json    Banco Central: [{"data": "dd/mm/aaaa", "valor": "3.36"}, ...]
--   sidra.<serie>.<parte>.json  IBGE: a primeira linha é o cabeçalho; o mês (AAAAMM) vem em D3C e o valor em V
-- O nome do arquivo diz o formato e a série; o <carimbo> é a hora da consulta (UTC).

-- Bronze: as respostas como vieram, uma linha por item, tudo como texto.

CREATE OR REFRESH STREAMING TABLE bronze.series_sgs (
  CONSTRAINT linha_lida_inteira EXPECT (_rescued_data IS NULL)
)
COMMENT 'Bronze: as respostas do SGS do Banco Central (Selic e inadimplência das empresas), como vieram.'
AS SELECT
  *,
  _metadata.file_path AS _arquivo,
  current_timestamp() AS _hora_da_ingestao
FROM STREAM read_files(
  '${pouso}/series/*/sgs.*.json',
  format => 'json',
  multiLine => true,
  inferColumnTypes => false,
  rescuedDataColumn => '_rescued_data'
);

CREATE OR REFRESH STREAMING TABLE bronze.series_sidra (
  CONSTRAINT linha_lida_inteira EXPECT (_rescued_data IS NULL)
)
COMMENT 'Bronze: as respostas do SIDRA do IBGE (vendas do setor), como vieram, com a linha de cabeçalho.'
AS SELECT
  *,
  _metadata.file_path AS _arquivo,
  current_timestamp() AS _hora_da_ingestao
FROM STREAM read_files(
  '${pouso}/series/*/sidra.*.json',
  format => 'json',
  multiLine => true,
  inferColumnTypes => false,
  rescuedDataColumn => '_rescued_data'
);

-- As duas fontes no mesmo formato longo: uma linha por série e data, só da
-- consulta mais recente de cada série. Visão da pipeline, não vira tabela.

CREATE TEMPORARY VIEW series_lidas AS
WITH sgs AS (
  SELECT
    try_element_at(split(regexp_extract(_arquivo, '([^/]+)$', 1), '[.]'), 2) AS serie,
    regexp_extract(_arquivo, '/series/([^/]+)/', 1) AS consulta,
    data AS data_bruta,
    valor AS valor_bruto,
    CAST(try_to_timestamp(data, 'dd/MM/yyyy') AS DATE) AS data,
    try_cast(valor AS DECIMAL(18, 6)) AS valor,
    _arquivo
  FROM bronze.series_sgs
),
sidra AS (
  SELECT
    try_element_at(split(regexp_extract(_arquivo, '([^/]+)$', 1), '[.]'), 2) AS serie,
    regexp_extract(_arquivo, '/series/([^/]+)/', 1) AS consulta,
    D3C AS data_bruta,
    V AS valor_bruto,
    CAST(try_to_timestamp(D3C, 'yyyyMM') AS DATE) AS data,
    try_cast(V AS DECIMAL(18, 6)) AS valor,
    _arquivo
  FROM bronze.series_sidra
  WHERE V <> 'Valor'  -- a linha de cabeçalho do SIDRA
),
todas AS (
  SELECT * FROM sgs
  UNION ALL
  SELECT * FROM sidra
),
recentes AS (
  SELECT *, max(consulta) OVER (PARTITION BY serie) AS consulta_mais_recente
  FROM todas
)
SELECT
  serie,
  consulta,
  try_to_timestamp(consulta, "yyyyMMdd'T'HHmmss'Z'") AS consultado_em,
  data_bruta,
  valor_bruto,
  data,
  valor,
  count(*) OVER (PARTITION BY serie, data) AS repeticoes_da_data,
  _arquivo
FROM recentes
WHERE consulta = consulta_mais_recente;

-- Prata: as linhas que passam nas expectativas. As que não passam vão para a quarentena.

CREATE OR REFRESH MATERIALIZED VIEW prata.series_publicas (
  CONSTRAINT serie_conhecida EXPECT (serie IN ('selic', 'vendas_do_setor', 'inadimplencia_empresas')) ON VIOLATION DROP ROW,
  CONSTRAINT data_legivel EXPECT (data IS NOT NULL) ON VIOLATION DROP ROW,
  CONSTRAINT valor_legivel EXPECT (valor IS NOT NULL) ON VIOLATION DROP ROW,
  CONSTRAINT valor_nao_negativo EXPECT (valor >= 0) ON VIOLATION DROP ROW,
  CONSTRAINT data_sem_repeticao EXPECT (repeticoes_da_data = 1)
)
COMMENT 'Prata: as séries públicas no formato longo (série, data, valor), da consulta mais recente (D16q).'
AS SELECT serie, data, valor, consulta, consultado_em, repeticoes_da_data, _arquivo
FROM series_lidas;

-- Quarentena: as regras da prata invertidas, com o motivo de cada linha.

CREATE OR REFRESH MATERIALIZED VIEW quarentena.series_publicas
COMMENT 'Quarentena: as linhas das séries que a prata recusou, com o motivo.'
AS SELECT * FROM (
  SELECT
    serie,
    consulta,
    data_bruta,
    valor_bruto,
    _arquivo,
    concat_ws('; ',
      CASE WHEN serie IS NULL OR serie NOT IN ('selic', 'vendas_do_setor', 'inadimplencia_empresas')
           THEN 'série desconhecida' END,
      CASE WHEN data IS NULL THEN 'data ilegível' END,
      CASE WHEN valor IS NULL THEN 'valor ilegível' END,
      CASE WHEN valor < 0 THEN 'valor negativo' END
    ) AS motivo
  FROM series_lidas
)
WHERE motivo <> '';

-- Ouro: só dados (C18). As contas do momento da economia são feitas pelo
-- Python a cada pedido (D16q, motor/), sobre a cópia local (C24).

CREATE OR REFRESH MATERIALIZED VIEW ouro.series_publicas
COMMENT 'Ouro: as séries públicas da consulta mais recente (série, data, valor). Só dados, sem contas (C18).'
AS SELECT serie, data, valor, consulta, consultado_em
FROM prata.series_publicas;
