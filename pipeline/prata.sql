-- Gerado por pipeline/gerar_prata.py a partir de semantica/contrato.yml. Não editar à mão:
--   uv run python -m pipeline.gerar_prata
-- Contrato versão 2: 27 tabelas na prata e no ouro, e a quarentena da base.
-- ${pouso} vem da configuração da pipeline (databricks.yml).

-- A versão da prata: a do manifesto mais recente (o Python grava o manifesto por último).
CREATE TEMPORARY VIEW versao_da_prata AS
SELECT impressao_da_base, impressao_do_de_para
FROM read_files(
  '${pouso}/manifestos/prata_*.json',
  format => 'json',
  multiLine => true,
  schema => 'impressao_da_base STRING, impressao_do_de_para STRING, gravado_em STRING'
)
ORDER BY gravado_em DESC
LIMIT 1;

-- O que o Python subiu dessa versão: as linhas de cada tabela e a quarentena do de-para.
CREATE TEMPORARY VIEW entrada_da_prata AS
SELECT
  e.tabela,
  e.valores AS _valores,
  e.coluna,
  e.motivo,
  e.arquivo AS _arquivo,
  e.parte AS _parte,
  e.linha AS _linha,
  v.impressao_da_base AS _impressao_da_base,
  v.impressao_do_de_para AS _impressao_do_de_para
FROM (
  SELECT *, _metadata.file_path AS _caminho
  FROM read_files(
    '${pouso}/prata/*/*.jsonl',
    format => 'json',
    schema => 'tabela STRING, parte INT, linha INT, arquivo STRING, valores MAP<STRING, STRING>, coluna STRING, motivo STRING'
  )
) e
JOIN versao_da_prata v
  ON e._caminho LIKE concat('%/prata/', v.impressao_da_base, '_', v.impressao_do_de_para, '/%');

-- lojistas: Um lojista do conjunto, com ou sem pedido.
CREATE TEMPORARY VIEW conferida_lojistas AS
WITH lida AS (
  SELECT
    _valores['lojista_id'] AS lojista_id,
    _valores['tipo'] AS tipo,
    CASE WHEN _valores['data_abertura'] RLIKE '^[0-9]{4}-[0-9]{2}-[0-9]{2}$' THEN CAST(try_to_timestamp(_valores['data_abertura'], 'yyyy-MM-dd') AS DATE) END AS data_abertura,
    _valores['situacao_cadastral'] AS situacao_cadastral,
    _valores['regime_tributario'] AS regime_tributario,
    _valores['vendedor_que_trouxe'] AS vendedor_que_trouxe,
    _valores, _arquivo, _parte, _linha, _impressao_da_base, _impressao_do_de_para
  FROM entrada_da_prata
  WHERE tabela = 'lojistas' AND motivo IS NULL
),
com_conteudo AS (
  SELECT *, to_json(struct(lojista_id, tipo, data_abertura, situacao_cadastral, regime_tributario, vendedor_que_trouxe)) AS _conteudo FROM lida
),
contada AS (
  -- A linha repetida por inteiro fica uma vez só; a mesma chave com conteúdo diferente vai para a quarentena.
  SELECT
    *,
    row_number() OVER (PARTITION BY lojista_id, _conteudo ORDER BY _parte, _linha) AS _ordem,
    size(collect_set(_conteudo) OVER (PARTITION BY lojista_id)) AS _versoes
  FROM com_conteudo
),
base AS (SELECT * FROM contada WHERE _ordem = 1)
SELECT
  lojista_id, tipo, data_abertura, situacao_cadastral, regime_tributario, vendedor_que_trouxe,
  _valores, _arquivo, _parte, _linha, _impressao_da_base, _impressao_do_de_para,
  filter(array(
    CASE WHEN coalesce(_valores['lojista_id'] IS NULL OR lojista_id IS NOT NULL, false) THEN NULL ELSE 'lojista_id_legivel' END,
    CASE WHEN coalesce(_valores['lojista_id'] IS NOT NULL, false) THEN NULL ELSE 'lojista_id_preenchida' END,
    CASE WHEN coalesce(lojista_id IS NULL OR _versoes = 1, false) THEN NULL ELSE 'lojista_id_sem_repeticao' END,
    CASE WHEN coalesce(_valores['tipo'] IS NULL OR tipo IS NOT NULL, false) THEN NULL ELSE 'tipo_legivel' END,
    CASE WHEN coalesce(tipo IS NULL OR tipo IN ('servico_de_pneus', 'revenda_de_pneus_e_rodas', 'autopecas', 'oficina_e_centro_automotivo'), false) THEN NULL ELSE 'tipo_na_lista' END,
    CASE WHEN coalesce(_valores['data_abertura'] IS NULL OR data_abertura IS NOT NULL, false) THEN NULL ELSE 'data_abertura_legivel' END,
    CASE WHEN coalesce(_valores['situacao_cadastral'] IS NULL OR situacao_cadastral IS NOT NULL, false) THEN NULL ELSE 'situacao_cadastral_legivel' END,
    CASE WHEN coalesce(situacao_cadastral IS NULL OR situacao_cadastral IN ('ativa', 'baixada', 'inapta', 'suspensa'), false) THEN NULL ELSE 'situacao_cadastral_na_lista' END,
    CASE WHEN coalesce(_valores['regime_tributario'] IS NULL OR regime_tributario IS NOT NULL, false) THEN NULL ELSE 'regime_tributario_legivel' END,
    CASE WHEN coalesce(regime_tributario IS NULL OR regime_tributario IN ('mei', 'simples_nacional', 'outro'), false) THEN NULL ELSE 'regime_tributario_na_lista' END,
    CASE WHEN coalesce(_valores['vendedor_que_trouxe'] IS NULL OR vendedor_que_trouxe IS NOT NULL, false) THEN NULL ELSE 'vendedor_que_trouxe_legivel' END
  ), m -> m IS NOT NULL) AS _motivos
FROM (
  SELECT t.lojista_id, t.tipo, t.data_abertura, t.situacao_cadastral, t.regime_tributario, t.vendedor_que_trouxe, t._valores, t._arquivo, t._parte, t._linha, t._impressao_da_base, t._impressao_do_de_para, t._versoes
  FROM base t
);

CREATE OR REFRESH MATERIALIZED VIEW prata.lojistas (
  CONSTRAINT colunas_do_contrato EXPECT (array_sort(map_keys(_valores)) = array('data_abertura', 'lojista_id', 'regime_tributario', 'situacao_cadastral', 'tipo', 'vendedor_que_trouxe')) ON VIOLATION FAIL UPDATE,
  CONSTRAINT lojista_id_legivel EXPECT (NOT array_contains(_motivos, 'lojista_id_legivel')) ON VIOLATION DROP ROW,
  CONSTRAINT lojista_id_preenchida EXPECT (NOT array_contains(_motivos, 'lojista_id_preenchida')) ON VIOLATION DROP ROW,
  CONSTRAINT lojista_id_sem_repeticao EXPECT (NOT array_contains(_motivos, 'lojista_id_sem_repeticao')) ON VIOLATION DROP ROW,
  CONSTRAINT tipo_legivel EXPECT (NOT array_contains(_motivos, 'tipo_legivel')) ON VIOLATION DROP ROW,
  CONSTRAINT tipo_na_lista EXPECT (NOT array_contains(_motivos, 'tipo_na_lista')) ON VIOLATION DROP ROW,
  CONSTRAINT data_abertura_legivel EXPECT (NOT array_contains(_motivos, 'data_abertura_legivel')) ON VIOLATION DROP ROW,
  CONSTRAINT situacao_cadastral_legivel EXPECT (NOT array_contains(_motivos, 'situacao_cadastral_legivel')) ON VIOLATION DROP ROW,
  CONSTRAINT situacao_cadastral_na_lista EXPECT (NOT array_contains(_motivos, 'situacao_cadastral_na_lista')) ON VIOLATION DROP ROW,
  CONSTRAINT regime_tributario_legivel EXPECT (NOT array_contains(_motivos, 'regime_tributario_legivel')) ON VIOLATION DROP ROW,
  CONSTRAINT regime_tributario_na_lista EXPECT (NOT array_contains(_motivos, 'regime_tributario_na_lista')) ON VIOLATION DROP ROW,
  CONSTRAINT vendedor_que_trouxe_legivel EXPECT (NOT array_contains(_motivos, 'vendedor_que_trouxe_legivel')) ON VIOLATION DROP ROW
)
COMMENT 'Prata: Um lojista do conjunto, com ou sem pedido. No formato interno, conferido pelas expectativas (C22, C28).'
AS SELECT * FROM conferida_lojistas;

CREATE OR REFRESH MATERIALIZED VIEW ouro.lojistas (
  lojista_id STRING COMMENT 'Identifica o lojista em todas as tabelas.',
  tipo STRING COMMENT 'O tipo de negócio do lojista. O preenchedor traduz a descrição da base para um dos quatro tipos.',
  data_abertura DATE COMMENT 'Data de abertura do CNPJ.',
  situacao_cadastral STRING COMMENT 'Situação do CNPJ no cadastro público, na data mais recente da base.',
  regime_tributario STRING COMMENT 'Regime tributário do CNPJ.',
  vendedor_que_trouxe STRING COMMENT 'O vendedor da distribuidora que trouxe o cliente. O mesmo vendedor tem o mesmo código em todas as tabelas.',
  _arquivo STRING COMMENT 'O arquivo da base de onde a linha veio.',
  _parte INT COMMENT 'A parte do de-para que fez a linha.',
  _linha INT COMMENT 'A linha no arquivo da base (o cabeçalho é a linha 1).',
  _impressao_da_base STRING COMMENT 'A versão da base.',
  _impressao_do_de_para STRING COMMENT 'A versão do de-para.'
)
COMMENT 'Ouro: Um lojista do conjunto, com ou sem pedido. Só dados, organizados por lojista (C18).'
AS SELECT t.lojista_id, t.tipo, t.data_abertura, t.situacao_cadastral, t.regime_tributario, t.vendedor_que_trouxe, t._arquivo, t._parte, t._linha, t._impressao_da_base, t._impressao_do_de_para
FROM prata.lojistas t;

-- lojistas_atividades: Uma atividade econômica (CNAE) do lojista, principal ou secundária.
CREATE TEMPORARY VIEW conferida_lojistas_atividades AS
WITH lida AS (
  SELECT
    _valores['lojista_id'] AS lojista_id,
    _valores['cnae'] AS cnae,
    _valores, _arquivo, _parte, _linha, _impressao_da_base, _impressao_do_de_para
  FROM entrada_da_prata
  WHERE tabela = 'lojistas_atividades' AND motivo IS NULL
),
base AS (SELECT * FROM lida)
SELECT
  lojista_id, cnae,
  _valores, _arquivo, _parte, _linha, _impressao_da_base, _impressao_do_de_para,
  filter(array(
    CASE WHEN coalesce(_valores['lojista_id'] IS NULL OR lojista_id IS NOT NULL, false) THEN NULL ELSE 'lojista_id_legivel' END,
    CASE WHEN coalesce(_valores['lojista_id'] IS NOT NULL, false) THEN NULL ELSE 'lojista_id_preenchida' END,
    CASE WHEN coalesce(lojista_id IS NULL OR _liga_lojista_id, false) THEN NULL ELSE 'lojista_id_liga_a_lojistas' END,
    CASE WHEN coalesce(_valores['cnae'] IS NULL OR cnae IS NOT NULL, false) THEN NULL ELSE 'cnae_legivel' END,
    CASE WHEN coalesce(_valores['cnae'] IS NOT NULL, false) THEN NULL ELSE 'cnae_preenchida' END
  ), m -> m IS NOT NULL) AS _motivos
FROM (
  SELECT t.lojista_id, t.cnae, t._valores, t._arquivo, t._parte, t._linha, t._impressao_da_base, t._impressao_do_de_para,
    l_lojista_id._chave IS NOT NULL AS _liga_lojista_id
  FROM base t
  LEFT JOIN (SELECT DISTINCT lojista_id AS _chave FROM prata.lojistas) l_lojista_id
    ON l_lojista_id._chave = t.lojista_id
);

CREATE OR REFRESH MATERIALIZED VIEW prata.lojistas_atividades (
  CONSTRAINT colunas_do_contrato EXPECT (array_sort(map_keys(_valores)) = array('cnae', 'lojista_id')) ON VIOLATION FAIL UPDATE,
  CONSTRAINT lojista_id_legivel EXPECT (NOT array_contains(_motivos, 'lojista_id_legivel')) ON VIOLATION DROP ROW,
  CONSTRAINT lojista_id_preenchida EXPECT (NOT array_contains(_motivos, 'lojista_id_preenchida')) ON VIOLATION DROP ROW,
  CONSTRAINT lojista_id_liga_a_lojistas EXPECT (NOT array_contains(_motivos, 'lojista_id_liga_a_lojistas')) ON VIOLATION DROP ROW,
  CONSTRAINT cnae_legivel EXPECT (NOT array_contains(_motivos, 'cnae_legivel')) ON VIOLATION DROP ROW,
  CONSTRAINT cnae_preenchida EXPECT (NOT array_contains(_motivos, 'cnae_preenchida')) ON VIOLATION DROP ROW
)
COMMENT 'Prata: Uma atividade econômica (CNAE) do lojista, principal ou secundária. No formato interno, conferido pelas expectativas (C22, C28).'
AS SELECT * FROM conferida_lojistas_atividades;

CREATE OR REFRESH MATERIALIZED VIEW ouro.lojistas_atividades (
  lojista_id STRING COMMENT 'O lojista.',
  cnae STRING COMMENT 'Código da subclasse CNAE, só com os 7 dígitos.',
  _arquivo STRING COMMENT 'O arquivo da base de onde a linha veio.',
  _parte INT COMMENT 'A parte do de-para que fez a linha.',
  _linha INT COMMENT 'A linha no arquivo da base (o cabeçalho é a linha 1).',
  _impressao_da_base STRING COMMENT 'A versão da base.',
  _impressao_do_de_para STRING COMMENT 'A versão do de-para.'
)
COMMENT 'Ouro: Uma atividade econômica (CNAE) do lojista, principal ou secundária. Só dados, organizados por lojista (C18).'
AS SELECT t.lojista_id, t.cnae, t._arquivo, t._parte, t._linha, t._impressao_da_base, t._impressao_do_de_para
FROM prata.lojistas_atividades t;

-- lojistas_telefones: Um telefone do lojista.
CREATE TEMPORARY VIEW conferida_lojistas_telefones AS
WITH lida AS (
  SELECT
    _valores['lojista_id'] AS lojista_id,
    _valores['telefone_ref'] AS telefone_ref,
    _valores, _arquivo, _parte, _linha, _impressao_da_base, _impressao_do_de_para
  FROM entrada_da_prata
  WHERE tabela = 'lojistas_telefones' AND motivo IS NULL
),
base AS (SELECT * FROM lida)
SELECT
  lojista_id, telefone_ref,
  _valores, _arquivo, _parte, _linha, _impressao_da_base, _impressao_do_de_para,
  filter(array(
    CASE WHEN coalesce(_valores['lojista_id'] IS NULL OR lojista_id IS NOT NULL, false) THEN NULL ELSE 'lojista_id_legivel' END,
    CASE WHEN coalesce(_valores['lojista_id'] IS NOT NULL, false) THEN NULL ELSE 'lojista_id_preenchida' END,
    CASE WHEN coalesce(lojista_id IS NULL OR _liga_lojista_id, false) THEN NULL ELSE 'lojista_id_liga_a_lojistas' END,
    CASE WHEN coalesce(_valores['telefone_ref'] IS NULL OR telefone_ref IS NOT NULL, false) THEN NULL ELSE 'telefone_ref_legivel' END,
    CASE WHEN coalesce(_valores['telefone_ref'] IS NOT NULL, false) THEN NULL ELSE 'telefone_ref_preenchida' END
  ), m -> m IS NOT NULL) AS _motivos
FROM (
  SELECT t.lojista_id, t.telefone_ref, t._valores, t._arquivo, t._parte, t._linha, t._impressao_da_base, t._impressao_do_de_para,
    l_lojista_id._chave IS NOT NULL AS _liga_lojista_id
  FROM base t
  LEFT JOIN (SELECT DISTINCT lojista_id AS _chave FROM prata.lojistas) l_lojista_id
    ON l_lojista_id._chave = t.lojista_id
);

CREATE OR REFRESH MATERIALIZED VIEW prata.lojistas_telefones (
  CONSTRAINT colunas_do_contrato EXPECT (array_sort(map_keys(_valores)) = array('lojista_id', 'telefone_ref')) ON VIOLATION FAIL UPDATE,
  CONSTRAINT lojista_id_legivel EXPECT (NOT array_contains(_motivos, 'lojista_id_legivel')) ON VIOLATION DROP ROW,
  CONSTRAINT lojista_id_preenchida EXPECT (NOT array_contains(_motivos, 'lojista_id_preenchida')) ON VIOLATION DROP ROW,
  CONSTRAINT lojista_id_liga_a_lojistas EXPECT (NOT array_contains(_motivos, 'lojista_id_liga_a_lojistas')) ON VIOLATION DROP ROW,
  CONSTRAINT telefone_ref_legivel EXPECT (NOT array_contains(_motivos, 'telefone_ref_legivel')) ON VIOLATION DROP ROW,
  CONSTRAINT telefone_ref_preenchida EXPECT (NOT array_contains(_motivos, 'telefone_ref_preenchida')) ON VIOLATION DROP ROW
)
COMMENT 'Prata: Um telefone do lojista. No formato interno, conferido pelas expectativas (C22, C28).'
AS SELECT * FROM conferida_lojistas_telefones;

CREATE OR REFRESH MATERIALIZED VIEW ouro.lojistas_telefones (
  lojista_id STRING COMMENT 'O lojista.',
  telefone_ref STRING COMMENT 'Código do telefone, calculado pelo Python a partir do número: o mesmo número dá o mesmo código. O número em si não passa do bronze.',
  _arquivo STRING COMMENT 'O arquivo da base de onde a linha veio.',
  _parte INT COMMENT 'A parte do de-para que fez a linha.',
  _linha INT COMMENT 'A linha no arquivo da base (o cabeçalho é a linha 1).',
  _impressao_da_base STRING COMMENT 'A versão da base.',
  _impressao_do_de_para STRING COMMENT 'A versão do de-para.'
)
COMMENT 'Ouro: Um telefone do lojista. Só dados, organizados por lojista (C18).'
AS SELECT t.lojista_id, t.telefone_ref, t._arquivo, t._parte, t._linha, t._impressao_da_base, t._impressao_do_de_para
FROM prata.lojistas_telefones t;

-- lojistas_contas: Uma conta bancária da empresa do lojista.
CREATE TEMPORARY VIEW conferida_lojistas_contas AS
WITH lida AS (
  SELECT
    _valores['lojista_id'] AS lojista_id,
    _valores['conta_ref'] AS conta_ref,
    _valores, _arquivo, _parte, _linha, _impressao_da_base, _impressao_do_de_para
  FROM entrada_da_prata
  WHERE tabela = 'lojistas_contas' AND motivo IS NULL
),
base AS (SELECT * FROM lida)
SELECT
  lojista_id, conta_ref,
  _valores, _arquivo, _parte, _linha, _impressao_da_base, _impressao_do_de_para,
  filter(array(
    CASE WHEN coalesce(_valores['lojista_id'] IS NULL OR lojista_id IS NOT NULL, false) THEN NULL ELSE 'lojista_id_legivel' END,
    CASE WHEN coalesce(_valores['lojista_id'] IS NOT NULL, false) THEN NULL ELSE 'lojista_id_preenchida' END,
    CASE WHEN coalesce(lojista_id IS NULL OR _liga_lojista_id, false) THEN NULL ELSE 'lojista_id_liga_a_lojistas' END,
    CASE WHEN coalesce(_valores['conta_ref'] IS NULL OR conta_ref IS NOT NULL, false) THEN NULL ELSE 'conta_ref_legivel' END,
    CASE WHEN coalesce(_valores['conta_ref'] IS NOT NULL, false) THEN NULL ELSE 'conta_ref_preenchida' END
  ), m -> m IS NOT NULL) AS _motivos
FROM (
  SELECT t.lojista_id, t.conta_ref, t._valores, t._arquivo, t._parte, t._linha, t._impressao_da_base, t._impressao_do_de_para,
    l_lojista_id._chave IS NOT NULL AS _liga_lojista_id
  FROM base t
  LEFT JOIN (SELECT DISTINCT lojista_id AS _chave FROM prata.lojistas) l_lojista_id
    ON l_lojista_id._chave = t.lojista_id
);

CREATE OR REFRESH MATERIALIZED VIEW prata.lojistas_contas (
  CONSTRAINT colunas_do_contrato EXPECT (array_sort(map_keys(_valores)) = array('conta_ref', 'lojista_id')) ON VIOLATION FAIL UPDATE,
  CONSTRAINT lojista_id_legivel EXPECT (NOT array_contains(_motivos, 'lojista_id_legivel')) ON VIOLATION DROP ROW,
  CONSTRAINT lojista_id_preenchida EXPECT (NOT array_contains(_motivos, 'lojista_id_preenchida')) ON VIOLATION DROP ROW,
  CONSTRAINT lojista_id_liga_a_lojistas EXPECT (NOT array_contains(_motivos, 'lojista_id_liga_a_lojistas')) ON VIOLATION DROP ROW,
  CONSTRAINT conta_ref_legivel EXPECT (NOT array_contains(_motivos, 'conta_ref_legivel')) ON VIOLATION DROP ROW,
  CONSTRAINT conta_ref_preenchida EXPECT (NOT array_contains(_motivos, 'conta_ref_preenchida')) ON VIOLATION DROP ROW
)
COMMENT 'Prata: Uma conta bancária da empresa do lojista. No formato interno, conferido pelas expectativas (C22, C28).'
AS SELECT * FROM conferida_lojistas_contas;

CREATE OR REFRESH MATERIALIZED VIEW ouro.lojistas_contas (
  lojista_id STRING COMMENT 'O lojista.',
  conta_ref STRING COMMENT 'Código da conta (banco, agência e número), calculado pelo Python: a mesma conta dá o mesmo código.',
  _arquivo STRING COMMENT 'O arquivo da base de onde a linha veio.',
  _parte INT COMMENT 'A parte do de-para que fez a linha.',
  _linha INT COMMENT 'A linha no arquivo da base (o cabeçalho é a linha 1).',
  _impressao_da_base STRING COMMENT 'A versão da base.',
  _impressao_do_de_para STRING COMMENT 'A versão do de-para.'
)
COMMENT 'Ouro: Uma conta bancária da empresa do lojista. Só dados, organizados por lojista (C18).'
AS SELECT t.lojista_id, t.conta_ref, t._arquivo, t._parte, t._linha, t._impressao_da_base, t._impressao_do_de_para
FROM prata.lojistas_contas t;

-- alteracoes_cadastrais: Uma alteração no cadastro público do lojista.
CREATE TEMPORARY VIEW conferida_alteracoes_cadastrais AS
WITH lida AS (
  SELECT
    _valores['lojista_id'] AS lojista_id,
    CASE WHEN _valores['data'] RLIKE '^[0-9]{4}-[0-9]{2}-[0-9]{2}$' THEN CAST(try_to_timestamp(_valores['data'], 'yyyy-MM-dd') AS DATE) END AS data,
    _valores['campo'] AS campo,
    _valores, _arquivo, _parte, _linha, _impressao_da_base, _impressao_do_de_para
  FROM entrada_da_prata
  WHERE tabela = 'alteracoes_cadastrais' AND motivo IS NULL
),
base AS (SELECT * FROM lida)
SELECT
  lojista_id, data, campo,
  _valores, _arquivo, _parte, _linha, _impressao_da_base, _impressao_do_de_para,
  filter(array(
    CASE WHEN coalesce(_valores['lojista_id'] IS NULL OR lojista_id IS NOT NULL, false) THEN NULL ELSE 'lojista_id_legivel' END,
    CASE WHEN coalesce(_valores['lojista_id'] IS NOT NULL, false) THEN NULL ELSE 'lojista_id_preenchida' END,
    CASE WHEN coalesce(lojista_id IS NULL OR _liga_lojista_id, false) THEN NULL ELSE 'lojista_id_liga_a_lojistas' END,
    CASE WHEN coalesce(_valores['data'] IS NULL OR data IS NOT NULL, false) THEN NULL ELSE 'data_legivel' END,
    CASE WHEN coalesce(_valores['data'] IS NOT NULL, false) THEN NULL ELSE 'data_preenchida' END,
    CASE WHEN coalesce(_valores['campo'] IS NULL OR campo IS NOT NULL, false) THEN NULL ELSE 'campo_legivel' END,
    CASE WHEN coalesce(_valores['campo'] IS NOT NULL, false) THEN NULL ELSE 'campo_preenchida' END,
    CASE WHEN coalesce(campo IS NULL OR campo IN ('razao_social', 'endereco', 'atividade', 'capital_social', 'outro'), false) THEN NULL ELSE 'campo_na_lista' END
  ), m -> m IS NOT NULL) AS _motivos
FROM (
  SELECT t.lojista_id, t.data, t.campo, t._valores, t._arquivo, t._parte, t._linha, t._impressao_da_base, t._impressao_do_de_para,
    l_lojista_id._chave IS NOT NULL AS _liga_lojista_id
  FROM base t
  LEFT JOIN (SELECT DISTINCT lojista_id AS _chave FROM prata.lojistas) l_lojista_id
    ON l_lojista_id._chave = t.lojista_id
);

CREATE OR REFRESH MATERIALIZED VIEW prata.alteracoes_cadastrais (
  CONSTRAINT colunas_do_contrato EXPECT (array_sort(map_keys(_valores)) = array('campo', 'data', 'lojista_id')) ON VIOLATION FAIL UPDATE,
  CONSTRAINT lojista_id_legivel EXPECT (NOT array_contains(_motivos, 'lojista_id_legivel')) ON VIOLATION DROP ROW,
  CONSTRAINT lojista_id_preenchida EXPECT (NOT array_contains(_motivos, 'lojista_id_preenchida')) ON VIOLATION DROP ROW,
  CONSTRAINT lojista_id_liga_a_lojistas EXPECT (NOT array_contains(_motivos, 'lojista_id_liga_a_lojistas')) ON VIOLATION DROP ROW,
  CONSTRAINT data_legivel EXPECT (NOT array_contains(_motivos, 'data_legivel')) ON VIOLATION DROP ROW,
  CONSTRAINT data_preenchida EXPECT (NOT array_contains(_motivos, 'data_preenchida')) ON VIOLATION DROP ROW,
  CONSTRAINT campo_legivel EXPECT (NOT array_contains(_motivos, 'campo_legivel')) ON VIOLATION DROP ROW,
  CONSTRAINT campo_preenchida EXPECT (NOT array_contains(_motivos, 'campo_preenchida')) ON VIOLATION DROP ROW,
  CONSTRAINT campo_na_lista EXPECT (NOT array_contains(_motivos, 'campo_na_lista')) ON VIOLATION DROP ROW
)
COMMENT 'Prata: Uma alteração no cadastro público do lojista. No formato interno, conferido pelas expectativas (C22, C28).'
AS SELECT * FROM conferida_alteracoes_cadastrais;

CREATE OR REFRESH MATERIALIZED VIEW ouro.alteracoes_cadastrais (
  lojista_id STRING COMMENT 'O lojista.',
  data DATE COMMENT 'Data da alteração.',
  campo STRING COMMENT 'O que mudou.',
  _arquivo STRING COMMENT 'O arquivo da base de onde a linha veio.',
  _parte INT COMMENT 'A parte do de-para que fez a linha.',
  _linha INT COMMENT 'A linha no arquivo da base (o cabeçalho é a linha 1).',
  _impressao_da_base STRING COMMENT 'A versão da base.',
  _impressao_do_de_para STRING COMMENT 'A versão do de-para.'
)
COMMENT 'Ouro: Uma alteração no cadastro público do lojista. Só dados, organizados por lojista (C18).'
AS SELECT t.lojista_id, t.data, t.campo, t._arquivo, t._parte, t._linha, t._impressao_da_base, t._impressao_do_de_para
FROM prata.alteracoes_cadastrais t;

-- socios: Um sócio, atual ou antigo, de um lojista.
CREATE TEMPORARY VIEW conferida_socios AS
WITH lida AS (
  SELECT
    _valores['lojista_id'] AS lojista_id,
    _valores['pessoa_ref'] AS pessoa_ref,
    CASE WHEN _valores['participacao'] RLIKE '^-?[0-9]+([.][0-9]{1,6})?$' THEN CAST(_valores['participacao'] AS DECIMAL(18, 6)) END AS participacao,
    CASE _valores['administrador'] WHEN 'true' THEN true WHEN 'false' THEN false END AS administrador,
    CASE WHEN _valores['data_entrada'] RLIKE '^[0-9]{4}-[0-9]{2}-[0-9]{2}$' THEN CAST(try_to_timestamp(_valores['data_entrada'], 'yyyy-MM-dd') AS DATE) END AS data_entrada,
    CASE WHEN _valores['data_saida'] RLIKE '^[0-9]{4}-[0-9]{2}-[0-9]{2}$' THEN CAST(try_to_timestamp(_valores['data_saida'], 'yyyy-MM-dd') AS DATE) END AS data_saida,
    _valores, _arquivo, _parte, _linha, _impressao_da_base, _impressao_do_de_para
  FROM entrada_da_prata
  WHERE tabela = 'socios' AND motivo IS NULL
),
base AS (SELECT * FROM lida)
SELECT
  lojista_id, pessoa_ref, participacao, administrador, data_entrada, data_saida,
  _valores, _arquivo, _parte, _linha, _impressao_da_base, _impressao_do_de_para,
  filter(array(
    CASE WHEN coalesce(_valores['lojista_id'] IS NULL OR lojista_id IS NOT NULL, false) THEN NULL ELSE 'lojista_id_legivel' END,
    CASE WHEN coalesce(_valores['lojista_id'] IS NOT NULL, false) THEN NULL ELSE 'lojista_id_preenchida' END,
    CASE WHEN coalesce(lojista_id IS NULL OR _liga_lojista_id, false) THEN NULL ELSE 'lojista_id_liga_a_lojistas' END,
    CASE WHEN coalesce(_valores['pessoa_ref'] IS NULL OR pessoa_ref IS NOT NULL, false) THEN NULL ELSE 'pessoa_ref_legivel' END,
    CASE WHEN coalesce(_valores['pessoa_ref'] IS NOT NULL, false) THEN NULL ELSE 'pessoa_ref_preenchida' END,
    CASE WHEN coalesce(_valores['participacao'] IS NULL OR participacao IS NOT NULL, false) THEN NULL ELSE 'participacao_legivel' END,
    CASE WHEN coalesce(participacao IS NULL OR participacao BETWEEN 0 AND 100, false) THEN NULL ELSE 'participacao_de_0_a_100' END,
    CASE WHEN coalesce(_valores['administrador'] IS NULL OR administrador IS NOT NULL, false) THEN NULL ELSE 'administrador_legivel' END,
    CASE WHEN coalesce(_valores['administrador'] IS NOT NULL, false) THEN NULL ELSE 'administrador_preenchida' END,
    CASE WHEN coalesce(_valores['data_entrada'] IS NULL OR data_entrada IS NOT NULL, false) THEN NULL ELSE 'data_entrada_legivel' END,
    CASE WHEN coalesce(_valores['data_saida'] IS NULL OR data_saida IS NOT NULL, false) THEN NULL ELSE 'data_saida_legivel' END
  ), m -> m IS NOT NULL) AS _motivos
FROM (
  SELECT t.lojista_id, t.pessoa_ref, t.participacao, t.administrador, t.data_entrada, t.data_saida, t._valores, t._arquivo, t._parte, t._linha, t._impressao_da_base, t._impressao_do_de_para,
    l_lojista_id._chave IS NOT NULL AS _liga_lojista_id
  FROM base t
  LEFT JOIN (SELECT DISTINCT lojista_id AS _chave FROM prata.lojistas) l_lojista_id
    ON l_lojista_id._chave = t.lojista_id
);

CREATE OR REFRESH MATERIALIZED VIEW prata.socios (
  CONSTRAINT colunas_do_contrato EXPECT (array_sort(map_keys(_valores)) = array('administrador', 'data_entrada', 'data_saida', 'lojista_id', 'participacao', 'pessoa_ref')) ON VIOLATION FAIL UPDATE,
  CONSTRAINT lojista_id_legivel EXPECT (NOT array_contains(_motivos, 'lojista_id_legivel')) ON VIOLATION DROP ROW,
  CONSTRAINT lojista_id_preenchida EXPECT (NOT array_contains(_motivos, 'lojista_id_preenchida')) ON VIOLATION DROP ROW,
  CONSTRAINT lojista_id_liga_a_lojistas EXPECT (NOT array_contains(_motivos, 'lojista_id_liga_a_lojistas')) ON VIOLATION DROP ROW,
  CONSTRAINT pessoa_ref_legivel EXPECT (NOT array_contains(_motivos, 'pessoa_ref_legivel')) ON VIOLATION DROP ROW,
  CONSTRAINT pessoa_ref_preenchida EXPECT (NOT array_contains(_motivos, 'pessoa_ref_preenchida')) ON VIOLATION DROP ROW,
  CONSTRAINT participacao_legivel EXPECT (NOT array_contains(_motivos, 'participacao_legivel')) ON VIOLATION DROP ROW,
  CONSTRAINT participacao_de_0_a_100 EXPECT (NOT array_contains(_motivos, 'participacao_de_0_a_100')) ON VIOLATION DROP ROW,
  CONSTRAINT administrador_legivel EXPECT (NOT array_contains(_motivos, 'administrador_legivel')) ON VIOLATION DROP ROW,
  CONSTRAINT administrador_preenchida EXPECT (NOT array_contains(_motivos, 'administrador_preenchida')) ON VIOLATION DROP ROW,
  CONSTRAINT data_entrada_legivel EXPECT (NOT array_contains(_motivos, 'data_entrada_legivel')) ON VIOLATION DROP ROW,
  CONSTRAINT data_saida_legivel EXPECT (NOT array_contains(_motivos, 'data_saida_legivel')) ON VIOLATION DROP ROW
)
COMMENT 'Prata: Um sócio, atual ou antigo, de um lojista. No formato interno, conferido pelas expectativas (C22, C28).'
AS SELECT * FROM conferida_socios;

CREATE OR REFRESH MATERIALIZED VIEW ouro.socios (
  lojista_id STRING COMMENT 'O lojista.',
  pessoa_ref STRING COMMENT 'Código da pessoa, calculado pelo Python a partir do documento dela: a mesma pessoa tem o mesmo código em qualquer lojista. O documento não passa do bronze.',
  participacao DECIMAL(18, 6) COMMENT 'Parte do capital do lojista que é desta pessoa.',
  administrador BOOLEAN COMMENT 'Se a pessoa é administradora do CNPJ.',
  data_entrada DATE COMMENT 'Data em que a pessoa entrou na sociedade.',
  data_saida DATE COMMENT 'Data em que a pessoa saiu da sociedade.',
  _arquivo STRING COMMENT 'O arquivo da base de onde a linha veio.',
  _parte INT COMMENT 'A parte do de-para que fez a linha.',
  _linha INT COMMENT 'A linha no arquivo da base (o cabeçalho é a linha 1).',
  _impressao_da_base STRING COMMENT 'A versão da base.',
  _impressao_do_de_para STRING COMMENT 'A versão do de-para.'
)
COMMENT 'Ouro: Um sócio, atual ou antigo, de um lojista. Só dados, organizados por lojista (C18).'
AS SELECT t.lojista_id, t.pessoa_ref, t.participacao, t.administrador, t.data_entrada, t.data_saida, t._arquivo, t._parte, t._linha, t._impressao_da_base, t._impressao_do_de_para
FROM prata.socios t;

-- empresas_dos_socios: Outra empresa que um sócio relevante tem ou teve.
CREATE TEMPORARY VIEW conferida_empresas_dos_socios AS
WITH lida AS (
  SELECT
    _valores['pessoa_ref'] AS pessoa_ref,
    _valores['cnae_principal'] AS cnae_principal,
    CASE WHEN _valores['data_abertura'] RLIKE '^[0-9]{4}-[0-9]{2}-[0-9]{2}$' THEN CAST(try_to_timestamp(_valores['data_abertura'], 'yyyy-MM-dd') AS DATE) END AS data_abertura,
    CASE WHEN _valores['data_fechamento'] RLIKE '^[0-9]{4}-[0-9]{2}-[0-9]{2}$' THEN CAST(try_to_timestamp(_valores['data_fechamento'], 'yyyy-MM-dd') AS DATE) END AS data_fechamento,
    CASE _valores['fechou_devendo'] WHEN 'true' THEN true WHEN 'false' THEN false END AS fechou_devendo,
    _valores, _arquivo, _parte, _linha, _impressao_da_base, _impressao_do_de_para
  FROM entrada_da_prata
  WHERE tabela = 'empresas_dos_socios' AND motivo IS NULL
),
base AS (SELECT * FROM lida)
SELECT
  pessoa_ref, cnae_principal, data_abertura, data_fechamento, fechou_devendo,
  _valores, _arquivo, _parte, _linha, _impressao_da_base, _impressao_do_de_para,
  filter(array(
    CASE WHEN coalesce(_valores['pessoa_ref'] IS NULL OR pessoa_ref IS NOT NULL, false) THEN NULL ELSE 'pessoa_ref_legivel' END,
    CASE WHEN coalesce(_valores['pessoa_ref'] IS NOT NULL, false) THEN NULL ELSE 'pessoa_ref_preenchida' END,
    CASE WHEN coalesce(pessoa_ref IS NULL OR _liga_pessoa_ref, false) THEN NULL ELSE 'pessoa_ref_liga_a_socios' END,
    CASE WHEN coalesce(_valores['cnae_principal'] IS NULL OR cnae_principal IS NOT NULL, false) THEN NULL ELSE 'cnae_principal_legivel' END,
    CASE WHEN coalesce(_valores['data_abertura'] IS NULL OR data_abertura IS NOT NULL, false) THEN NULL ELSE 'data_abertura_legivel' END,
    CASE WHEN coalesce(_valores['data_fechamento'] IS NULL OR data_fechamento IS NOT NULL, false) THEN NULL ELSE 'data_fechamento_legivel' END,
    CASE WHEN coalesce(_valores['fechou_devendo'] IS NULL OR fechou_devendo IS NOT NULL, false) THEN NULL ELSE 'fechou_devendo_legivel' END
  ), m -> m IS NOT NULL) AS _motivos
FROM (
  SELECT t.pessoa_ref, t.cnae_principal, t.data_abertura, t.data_fechamento, t.fechou_devendo, t._valores, t._arquivo, t._parte, t._linha, t._impressao_da_base, t._impressao_do_de_para,
    l_pessoa_ref._chave IS NOT NULL AS _liga_pessoa_ref
  FROM base t
  LEFT JOIN (SELECT DISTINCT pessoa_ref AS _chave FROM prata.socios) l_pessoa_ref
    ON l_pessoa_ref._chave = t.pessoa_ref
);

CREATE OR REFRESH MATERIALIZED VIEW prata.empresas_dos_socios (
  CONSTRAINT colunas_do_contrato EXPECT (array_sort(map_keys(_valores)) = array('cnae_principal', 'data_abertura', 'data_fechamento', 'fechou_devendo', 'pessoa_ref')) ON VIOLATION FAIL UPDATE,
  CONSTRAINT pessoa_ref_legivel EXPECT (NOT array_contains(_motivos, 'pessoa_ref_legivel')) ON VIOLATION DROP ROW,
  CONSTRAINT pessoa_ref_preenchida EXPECT (NOT array_contains(_motivos, 'pessoa_ref_preenchida')) ON VIOLATION DROP ROW,
  CONSTRAINT pessoa_ref_liga_a_socios EXPECT (NOT array_contains(_motivos, 'pessoa_ref_liga_a_socios')) ON VIOLATION DROP ROW,
  CONSTRAINT cnae_principal_legivel EXPECT (NOT array_contains(_motivos, 'cnae_principal_legivel')) ON VIOLATION DROP ROW,
  CONSTRAINT data_abertura_legivel EXPECT (NOT array_contains(_motivos, 'data_abertura_legivel')) ON VIOLATION DROP ROW,
  CONSTRAINT data_fechamento_legivel EXPECT (NOT array_contains(_motivos, 'data_fechamento_legivel')) ON VIOLATION DROP ROW,
  CONSTRAINT fechou_devendo_legivel EXPECT (NOT array_contains(_motivos, 'fechou_devendo_legivel')) ON VIOLATION DROP ROW
)
COMMENT 'Prata: Outra empresa que um sócio relevante tem ou teve. No formato interno, conferido pelas expectativas (C22, C28).'
AS SELECT * FROM conferida_empresas_dos_socios;

CREATE OR REFRESH MATERIALIZED VIEW ouro.empresas_dos_socios (
  lojista_id STRING COMMENT 'O lojista, achado por pessoa_ref em socios (C18).',
  pessoa_ref STRING COMMENT 'O sócio.',
  cnae_principal STRING COMMENT 'Código da subclasse CNAE da atividade principal da outra empresa, com os 7 dígitos.',
  data_abertura DATE COMMENT 'Data de abertura da outra empresa.',
  data_fechamento DATE COMMENT 'Data em que a outra empresa foi fechada (baixada).',
  fechou_devendo BOOLEAN COMMENT 'Se a outra empresa fechou deixando dívida.',
  _arquivo STRING COMMENT 'O arquivo da base de onde a linha veio.',
  _parte INT COMMENT 'A parte do de-para que fez a linha.',
  _linha INT COMMENT 'A linha no arquivo da base (o cabeçalho é a linha 1).',
  _impressao_da_base STRING COMMENT 'A versão da base.',
  _impressao_do_de_para STRING COMMENT 'A versão do de-para.'
)
COMMENT 'Ouro: Outra empresa que um sócio relevante tem ou teve. Só dados, organizados por lojista (C18).'
AS SELECT p.lojista_id, t.pessoa_ref, t.cnae_principal, t.data_abertura, t.data_fechamento, t.fechou_devendo, t._arquivo, t._parte, t._linha, t._impressao_da_base, t._impressao_do_de_para
FROM prata.empresas_dos_socios t
LEFT JOIN (SELECT DISTINCT pessoa_ref, lojista_id FROM prata.socios) p
  ON p.pessoa_ref = t.pessoa_ref;

-- compras: Um item (ou um grupo de itens da mesma categoria) de uma compra do lojista na distribuidora.
CREATE TEMPORARY VIEW conferida_compras AS
WITH lida AS (
  SELECT
    _valores['compra_id'] AS compra_id,
    _valores['lojista_id'] AS lojista_id,
    CASE WHEN _valores['data'] RLIKE '^[0-9]{4}-[0-9]{2}-[0-9]{2}$' THEN CAST(try_to_timestamp(_valores['data'], 'yyyy-MM-dd') AS DATE) END AS data,
    _valores['categoria'] AS categoria,
    CASE WHEN _valores['valor_bruto'] RLIKE '^-?[0-9]+([.][0-9]{1,2})?$' THEN CAST(_valores['valor_bruto'] AS DECIMAL(18, 2)) END AS valor_bruto,
    CASE _valores['cancelada'] WHEN 'true' THEN true WHEN 'false' THEN false END AS cancelada,
    _valores['endereco_entrega_ref'] AS endereco_entrega_ref,
    _valores, _arquivo, _parte, _linha, _impressao_da_base, _impressao_do_de_para
  FROM entrada_da_prata
  WHERE tabela = 'compras' AND motivo IS NULL
),
base AS (SELECT * FROM lida)
SELECT
  compra_id, lojista_id, data, categoria, valor_bruto, cancelada, endereco_entrega_ref,
  _valores, _arquivo, _parte, _linha, _impressao_da_base, _impressao_do_de_para,
  filter(array(
    CASE WHEN coalesce(_valores['compra_id'] IS NULL OR compra_id IS NOT NULL, false) THEN NULL ELSE 'compra_id_legivel' END,
    CASE WHEN coalesce(_valores['compra_id'] IS NOT NULL, false) THEN NULL ELSE 'compra_id_preenchida' END,
    CASE WHEN coalesce(_valores['lojista_id'] IS NULL OR lojista_id IS NOT NULL, false) THEN NULL ELSE 'lojista_id_legivel' END,
    CASE WHEN coalesce(_valores['lojista_id'] IS NOT NULL, false) THEN NULL ELSE 'lojista_id_preenchida' END,
    CASE WHEN coalesce(lojista_id IS NULL OR _liga_lojista_id, false) THEN NULL ELSE 'lojista_id_liga_a_lojistas' END,
    CASE WHEN coalesce(_valores['data'] IS NULL OR data IS NOT NULL, false) THEN NULL ELSE 'data_legivel' END,
    CASE WHEN coalesce(_valores['data'] IS NOT NULL, false) THEN NULL ELSE 'data_preenchida' END,
    CASE WHEN coalesce(_valores['categoria'] IS NULL OR categoria IS NOT NULL, false) THEN NULL ELSE 'categoria_legivel' END,
    CASE WHEN coalesce(_valores['categoria'] IS NOT NULL, false) THEN NULL ELSE 'categoria_preenchida' END,
    CASE WHEN coalesce(categoria IS NULL OR categoria IN ('pneus_de_passeio_e_camionete', 'pneus_de_moto', 'pneus_de_carga', 'pneus_agricolas_e_fora_de_estrada', 'camaras_protetores_e_acessorios', 'rodas', 'reposicao_rapida', 'reposicao_lenta'), false) THEN NULL ELSE 'categoria_na_lista' END,
    CASE WHEN coalesce(_valores['valor_bruto'] IS NULL OR valor_bruto IS NOT NULL, false) THEN NULL ELSE 'valor_bruto_legivel' END,
    CASE WHEN coalesce(_valores['valor_bruto'] IS NOT NULL, false) THEN NULL ELSE 'valor_bruto_preenchida' END,
    CASE WHEN coalesce(_valores['cancelada'] IS NULL OR cancelada IS NOT NULL, false) THEN NULL ELSE 'cancelada_legivel' END,
    CASE WHEN coalesce(_valores['cancelada'] IS NOT NULL, false) THEN NULL ELSE 'cancelada_preenchida' END,
    CASE WHEN coalesce(_valores['endereco_entrega_ref'] IS NULL OR endereco_entrega_ref IS NOT NULL, false) THEN NULL ELSE 'endereco_entrega_ref_legivel' END
  ), m -> m IS NOT NULL) AS _motivos
FROM (
  SELECT t.compra_id, t.lojista_id, t.data, t.categoria, t.valor_bruto, t.cancelada, t.endereco_entrega_ref, t._valores, t._arquivo, t._parte, t._linha, t._impressao_da_base, t._impressao_do_de_para,
    l_lojista_id._chave IS NOT NULL AS _liga_lojista_id
  FROM base t
  LEFT JOIN (SELECT DISTINCT lojista_id AS _chave FROM prata.lojistas) l_lojista_id
    ON l_lojista_id._chave = t.lojista_id
);

CREATE OR REFRESH MATERIALIZED VIEW prata.compras (
  CONSTRAINT colunas_do_contrato EXPECT (array_sort(map_keys(_valores)) = array('cancelada', 'categoria', 'compra_id', 'data', 'endereco_entrega_ref', 'lojista_id', 'valor_bruto')) ON VIOLATION FAIL UPDATE,
  CONSTRAINT compra_id_legivel EXPECT (NOT array_contains(_motivos, 'compra_id_legivel')) ON VIOLATION DROP ROW,
  CONSTRAINT compra_id_preenchida EXPECT (NOT array_contains(_motivos, 'compra_id_preenchida')) ON VIOLATION DROP ROW,
  CONSTRAINT lojista_id_legivel EXPECT (NOT array_contains(_motivos, 'lojista_id_legivel')) ON VIOLATION DROP ROW,
  CONSTRAINT lojista_id_preenchida EXPECT (NOT array_contains(_motivos, 'lojista_id_preenchida')) ON VIOLATION DROP ROW,
  CONSTRAINT lojista_id_liga_a_lojistas EXPECT (NOT array_contains(_motivos, 'lojista_id_liga_a_lojistas')) ON VIOLATION DROP ROW,
  CONSTRAINT data_legivel EXPECT (NOT array_contains(_motivos, 'data_legivel')) ON VIOLATION DROP ROW,
  CONSTRAINT data_preenchida EXPECT (NOT array_contains(_motivos, 'data_preenchida')) ON VIOLATION DROP ROW,
  CONSTRAINT categoria_legivel EXPECT (NOT array_contains(_motivos, 'categoria_legivel')) ON VIOLATION DROP ROW,
  CONSTRAINT categoria_preenchida EXPECT (NOT array_contains(_motivos, 'categoria_preenchida')) ON VIOLATION DROP ROW,
  CONSTRAINT categoria_na_lista EXPECT (NOT array_contains(_motivos, 'categoria_na_lista')) ON VIOLATION DROP ROW,
  CONSTRAINT valor_bruto_legivel EXPECT (NOT array_contains(_motivos, 'valor_bruto_legivel')) ON VIOLATION DROP ROW,
  CONSTRAINT valor_bruto_preenchida EXPECT (NOT array_contains(_motivos, 'valor_bruto_preenchida')) ON VIOLATION DROP ROW,
  CONSTRAINT cancelada_legivel EXPECT (NOT array_contains(_motivos, 'cancelada_legivel')) ON VIOLATION DROP ROW,
  CONSTRAINT cancelada_preenchida EXPECT (NOT array_contains(_motivos, 'cancelada_preenchida')) ON VIOLATION DROP ROW,
  CONSTRAINT endereco_entrega_ref_legivel EXPECT (NOT array_contains(_motivos, 'endereco_entrega_ref_legivel')) ON VIOLATION DROP ROW
)
COMMENT 'Prata: Um item (ou um grupo de itens da mesma categoria) de uma compra do lojista na distribuidora. No formato interno, conferido pelas expectativas (C22, C28).'
AS SELECT * FROM conferida_compras;

CREATE OR REFRESH MATERIALIZED VIEW ouro.compras (
  compra_id STRING COMMENT 'Identifica a compra; os itens da mesma compra têm o mesmo código.',
  lojista_id STRING COMMENT 'O lojista.',
  data DATE COMMENT 'Data do faturamento da compra.',
  categoria STRING COMMENT 'A categoria do produto. O preenchedor traduz a descrição da base para uma das oito categorias (D16s).',
  valor_bruto DECIMAL(18, 2) COMMENT 'Valor faturado do item, já com o desconto comercial, antes de cancelamentos, devoluções e garantias. O valor líquido é calculado pelo Python (D16u).',
  cancelada BOOLEAN COMMENT 'Se a compra inteira foi cancelada antes da entrega.',
  endereco_entrega_ref STRING COMMENT 'Código do endereço de entrega, calculado pelo Python só a partir do CEP de entrega, com 8 dígitos: o mesmo CEP dá o mesmo código (a rua e o número vêm escritos de jeitos diferentes em cada sistema). O endereço, o CEP e o bairro não passam do bronze.',
  _arquivo STRING COMMENT 'O arquivo da base de onde a linha veio.',
  _parte INT COMMENT 'A parte do de-para que fez a linha.',
  _linha INT COMMENT 'A linha no arquivo da base (o cabeçalho é a linha 1).',
  _impressao_da_base STRING COMMENT 'A versão da base.',
  _impressao_do_de_para STRING COMMENT 'A versão do de-para.'
)
COMMENT 'Ouro: Um item (ou um grupo de itens da mesma categoria) de uma compra do lojista na distribuidora. Só dados, organizados por lojista (C18).'
AS SELECT t.compra_id, t.lojista_id, t.data, t.categoria, t.valor_bruto, t.cancelada, t.endereco_entrega_ref, t._arquivo, t._parte, t._linha, t._impressao_da_base, t._impressao_do_de_para
FROM prata.compras t;

-- devolucoes: Uma devolução, troca em garantia ou cancelamento parcial de uma compra.
CREATE TEMPORARY VIEW conferida_devolucoes AS
WITH lida AS (
  SELECT
    _valores['compra_id'] AS compra_id,
    _valores['categoria'] AS categoria,
    CASE WHEN _valores['data'] RLIKE '^[0-9]{4}-[0-9]{2}-[0-9]{2}$' THEN CAST(try_to_timestamp(_valores['data'], 'yyyy-MM-dd') AS DATE) END AS data,
    CASE WHEN _valores['valor'] RLIKE '^-?[0-9]+([.][0-9]{1,2})?$' THEN CAST(_valores['valor'] AS DECIMAL(18, 2)) END AS valor,
    _valores['tipo'] AS tipo,
    _valores, _arquivo, _parte, _linha, _impressao_da_base, _impressao_do_de_para
  FROM entrada_da_prata
  WHERE tabela = 'devolucoes' AND motivo IS NULL
),
base AS (SELECT * FROM lida)
SELECT
  compra_id, categoria, data, valor, tipo,
  _valores, _arquivo, _parte, _linha, _impressao_da_base, _impressao_do_de_para,
  filter(array(
    CASE WHEN coalesce(_valores['compra_id'] IS NULL OR compra_id IS NOT NULL, false) THEN NULL ELSE 'compra_id_legivel' END,
    CASE WHEN coalesce(_valores['compra_id'] IS NOT NULL, false) THEN NULL ELSE 'compra_id_preenchida' END,
    CASE WHEN coalesce(compra_id IS NULL OR _liga_compra_id, false) THEN NULL ELSE 'compra_id_liga_a_compras' END,
    CASE WHEN coalesce(_valores['categoria'] IS NULL OR categoria IS NOT NULL, false) THEN NULL ELSE 'categoria_legivel' END,
    CASE WHEN coalesce(_valores['categoria'] IS NOT NULL, false) THEN NULL ELSE 'categoria_preenchida' END,
    CASE WHEN coalesce(categoria IS NULL OR categoria IN ('pneus_de_passeio_e_camionete', 'pneus_de_moto', 'pneus_de_carga', 'pneus_agricolas_e_fora_de_estrada', 'camaras_protetores_e_acessorios', 'rodas', 'reposicao_rapida', 'reposicao_lenta'), false) THEN NULL ELSE 'categoria_na_lista' END,
    CASE WHEN coalesce(_valores['data'] IS NULL OR data IS NOT NULL, false) THEN NULL ELSE 'data_legivel' END,
    CASE WHEN coalesce(_valores['data'] IS NOT NULL, false) THEN NULL ELSE 'data_preenchida' END,
    CASE WHEN coalesce(_valores['valor'] IS NULL OR valor IS NOT NULL, false) THEN NULL ELSE 'valor_legivel' END,
    CASE WHEN coalesce(_valores['valor'] IS NOT NULL, false) THEN NULL ELSE 'valor_preenchida' END,
    CASE WHEN coalesce(_valores['tipo'] IS NULL OR tipo IS NOT NULL, false) THEN NULL ELSE 'tipo_legivel' END,
    CASE WHEN coalesce(_valores['tipo'] IS NOT NULL, false) THEN NULL ELSE 'tipo_preenchida' END,
    CASE WHEN coalesce(tipo IS NULL OR tipo IN ('devolucao', 'garantia_de_produto', 'cancelamento_parcial'), false) THEN NULL ELSE 'tipo_na_lista' END
  ), m -> m IS NOT NULL) AS _motivos
FROM (
  SELECT t.compra_id, t.categoria, t.data, t.valor, t.tipo, t._valores, t._arquivo, t._parte, t._linha, t._impressao_da_base, t._impressao_do_de_para,
    l_compra_id._chave IS NOT NULL AS _liga_compra_id
  FROM base t
  LEFT JOIN (SELECT DISTINCT compra_id AS _chave FROM prata.compras) l_compra_id
    ON l_compra_id._chave = t.compra_id
);

CREATE OR REFRESH MATERIALIZED VIEW prata.devolucoes (
  CONSTRAINT colunas_do_contrato EXPECT (array_sort(map_keys(_valores)) = array('categoria', 'compra_id', 'data', 'tipo', 'valor')) ON VIOLATION FAIL UPDATE,
  CONSTRAINT compra_id_legivel EXPECT (NOT array_contains(_motivos, 'compra_id_legivel')) ON VIOLATION DROP ROW,
  CONSTRAINT compra_id_preenchida EXPECT (NOT array_contains(_motivos, 'compra_id_preenchida')) ON VIOLATION DROP ROW,
  CONSTRAINT compra_id_liga_a_compras EXPECT (NOT array_contains(_motivos, 'compra_id_liga_a_compras')) ON VIOLATION DROP ROW,
  CONSTRAINT categoria_legivel EXPECT (NOT array_contains(_motivos, 'categoria_legivel')) ON VIOLATION DROP ROW,
  CONSTRAINT categoria_preenchida EXPECT (NOT array_contains(_motivos, 'categoria_preenchida')) ON VIOLATION DROP ROW,
  CONSTRAINT categoria_na_lista EXPECT (NOT array_contains(_motivos, 'categoria_na_lista')) ON VIOLATION DROP ROW,
  CONSTRAINT data_legivel EXPECT (NOT array_contains(_motivos, 'data_legivel')) ON VIOLATION DROP ROW,
  CONSTRAINT data_preenchida EXPECT (NOT array_contains(_motivos, 'data_preenchida')) ON VIOLATION DROP ROW,
  CONSTRAINT valor_legivel EXPECT (NOT array_contains(_motivos, 'valor_legivel')) ON VIOLATION DROP ROW,
  CONSTRAINT valor_preenchida EXPECT (NOT array_contains(_motivos, 'valor_preenchida')) ON VIOLATION DROP ROW,
  CONSTRAINT tipo_legivel EXPECT (NOT array_contains(_motivos, 'tipo_legivel')) ON VIOLATION DROP ROW,
  CONSTRAINT tipo_preenchida EXPECT (NOT array_contains(_motivos, 'tipo_preenchida')) ON VIOLATION DROP ROW,
  CONSTRAINT tipo_na_lista EXPECT (NOT array_contains(_motivos, 'tipo_na_lista')) ON VIOLATION DROP ROW
)
COMMENT 'Prata: Uma devolução, troca em garantia ou cancelamento parcial de uma compra. No formato interno, conferido pelas expectativas (C22, C28).'
AS SELECT * FROM conferida_devolucoes;

CREATE OR REFRESH MATERIALIZED VIEW ouro.devolucoes (
  lojista_id STRING COMMENT 'O lojista, achado por compra_id em compras (C18).',
  compra_id STRING COMMENT 'A compra de origem.',
  categoria STRING COMMENT 'A categoria do produto devolvido.',
  data DATE COMMENT 'Data da devolução, troca ou cancelamento.',
  valor DECIMAL(18, 2) COMMENT 'Valor estornado ou trocado.',
  tipo STRING COMMENT 'O que aconteceu.',
  _arquivo STRING COMMENT 'O arquivo da base de onde a linha veio.',
  _parte INT COMMENT 'A parte do de-para que fez a linha.',
  _linha INT COMMENT 'A linha no arquivo da base (o cabeçalho é a linha 1).',
  _impressao_da_base STRING COMMENT 'A versão da base.',
  _impressao_do_de_para STRING COMMENT 'A versão do de-para.'
)
COMMENT 'Ouro: Uma devolução, troca em garantia ou cancelamento parcial de uma compra. Só dados, organizados por lojista (C18).'
AS SELECT p.lojista_id, t.compra_id, t.categoria, t.data, t.valor, t.tipo, t._arquivo, t._parte, t._linha, t._impressao_da_base, t._impressao_do_de_para
FROM prata.devolucoes t
LEFT JOIN (SELECT DISTINCT compra_id, lojista_id FROM prata.compras) p
  ON p.compra_id = t.compra_id;

-- pagamentos_distribuidora: Um título (boleto ou duplicata) do lojista com a distribuidora; se foi pago em partes, uma linha por parte, com o mesmo título.
CREATE TEMPORARY VIEW conferida_pagamentos_distribuidora AS
WITH lida AS (
  SELECT
    _valores['titulo_id'] AS titulo_id,
    _valores['lojista_id'] AS lojista_id,
    CASE WHEN _valores['vencimento'] RLIKE '^[0-9]{4}-[0-9]{2}-[0-9]{2}$' THEN CAST(try_to_timestamp(_valores['vencimento'], 'yyyy-MM-dd') AS DATE) END AS vencimento,
    CASE WHEN _valores['valor_devido'] RLIKE '^-?[0-9]+([.][0-9]{1,2})?$' THEN CAST(_valores['valor_devido'] AS DECIMAL(18, 2)) END AS valor_devido,
    CASE WHEN _valores['data_pagamento'] RLIKE '^[0-9]{4}-[0-9]{2}-[0-9]{2}$' THEN CAST(try_to_timestamp(_valores['data_pagamento'], 'yyyy-MM-dd') AS DATE) END AS data_pagamento,
    CASE WHEN _valores['valor_pago'] RLIKE '^-?[0-9]+([.][0-9]{1,2})?$' THEN CAST(_valores['valor_pago'] AS DECIMAL(18, 2)) END AS valor_pago,
    _valores, _arquivo, _parte, _linha, _impressao_da_base, _impressao_do_de_para
  FROM entrada_da_prata
  WHERE tabela = 'pagamentos_distribuidora' AND motivo IS NULL
),
base AS (SELECT * FROM lida)
SELECT
  titulo_id, lojista_id, vencimento, valor_devido, data_pagamento, valor_pago,
  _valores, _arquivo, _parte, _linha, _impressao_da_base, _impressao_do_de_para,
  filter(array(
    CASE WHEN coalesce(_valores['titulo_id'] IS NULL OR titulo_id IS NOT NULL, false) THEN NULL ELSE 'titulo_id_legivel' END,
    CASE WHEN coalesce(_valores['titulo_id'] IS NOT NULL, false) THEN NULL ELSE 'titulo_id_preenchida' END,
    CASE WHEN coalesce(_valores['lojista_id'] IS NULL OR lojista_id IS NOT NULL, false) THEN NULL ELSE 'lojista_id_legivel' END,
    CASE WHEN coalesce(_valores['lojista_id'] IS NOT NULL, false) THEN NULL ELSE 'lojista_id_preenchida' END,
    CASE WHEN coalesce(lojista_id IS NULL OR _liga_lojista_id, false) THEN NULL ELSE 'lojista_id_liga_a_lojistas' END,
    CASE WHEN coalesce(_valores['vencimento'] IS NULL OR vencimento IS NOT NULL, false) THEN NULL ELSE 'vencimento_legivel' END,
    CASE WHEN coalesce(_valores['vencimento'] IS NOT NULL, false) THEN NULL ELSE 'vencimento_preenchida' END,
    CASE WHEN coalesce(_valores['valor_devido'] IS NULL OR valor_devido IS NOT NULL, false) THEN NULL ELSE 'valor_devido_legivel' END,
    CASE WHEN coalesce(_valores['valor_devido'] IS NOT NULL, false) THEN NULL ELSE 'valor_devido_preenchida' END,
    CASE WHEN coalesce(_valores['data_pagamento'] IS NULL OR data_pagamento IS NOT NULL, false) THEN NULL ELSE 'data_pagamento_legivel' END,
    CASE WHEN coalesce(_valores['valor_pago'] IS NULL OR valor_pago IS NOT NULL, false) THEN NULL ELSE 'valor_pago_legivel' END
  ), m -> m IS NOT NULL) AS _motivos
FROM (
  SELECT t.titulo_id, t.lojista_id, t.vencimento, t.valor_devido, t.data_pagamento, t.valor_pago, t._valores, t._arquivo, t._parte, t._linha, t._impressao_da_base, t._impressao_do_de_para,
    l_lojista_id._chave IS NOT NULL AS _liga_lojista_id
  FROM base t
  LEFT JOIN (SELECT DISTINCT lojista_id AS _chave FROM prata.lojistas) l_lojista_id
    ON l_lojista_id._chave = t.lojista_id
);

CREATE OR REFRESH MATERIALIZED VIEW prata.pagamentos_distribuidora (
  CONSTRAINT colunas_do_contrato EXPECT (array_sort(map_keys(_valores)) = array('data_pagamento', 'lojista_id', 'titulo_id', 'valor_devido', 'valor_pago', 'vencimento')) ON VIOLATION FAIL UPDATE,
  CONSTRAINT titulo_id_legivel EXPECT (NOT array_contains(_motivos, 'titulo_id_legivel')) ON VIOLATION DROP ROW,
  CONSTRAINT titulo_id_preenchida EXPECT (NOT array_contains(_motivos, 'titulo_id_preenchida')) ON VIOLATION DROP ROW,
  CONSTRAINT lojista_id_legivel EXPECT (NOT array_contains(_motivos, 'lojista_id_legivel')) ON VIOLATION DROP ROW,
  CONSTRAINT lojista_id_preenchida EXPECT (NOT array_contains(_motivos, 'lojista_id_preenchida')) ON VIOLATION DROP ROW,
  CONSTRAINT lojista_id_liga_a_lojistas EXPECT (NOT array_contains(_motivos, 'lojista_id_liga_a_lojistas')) ON VIOLATION DROP ROW,
  CONSTRAINT vencimento_legivel EXPECT (NOT array_contains(_motivos, 'vencimento_legivel')) ON VIOLATION DROP ROW,
  CONSTRAINT vencimento_preenchida EXPECT (NOT array_contains(_motivos, 'vencimento_preenchida')) ON VIOLATION DROP ROW,
  CONSTRAINT valor_devido_legivel EXPECT (NOT array_contains(_motivos, 'valor_devido_legivel')) ON VIOLATION DROP ROW,
  CONSTRAINT valor_devido_preenchida EXPECT (NOT array_contains(_motivos, 'valor_devido_preenchida')) ON VIOLATION DROP ROW,
  CONSTRAINT data_pagamento_legivel EXPECT (NOT array_contains(_motivos, 'data_pagamento_legivel')) ON VIOLATION DROP ROW,
  CONSTRAINT valor_pago_legivel EXPECT (NOT array_contains(_motivos, 'valor_pago_legivel')) ON VIOLATION DROP ROW
)
COMMENT 'Prata: Um título (boleto ou duplicata) do lojista com a distribuidora; se foi pago em partes, uma linha por parte, com o mesmo título. No formato interno, conferido pelas expectativas (C22, C28).'
AS SELECT * FROM conferida_pagamentos_distribuidora;

CREATE OR REFRESH MATERIALIZED VIEW ouro.pagamentos_distribuidora (
  titulo_id STRING COMMENT 'Identifica o título; as partes pagas do mesmo título têm o mesmo código.',
  lojista_id STRING COMMENT 'O lojista.',
  vencimento DATE COMMENT 'Data de vencimento do título.',
  valor_devido DECIMAL(18, 2) COMMENT 'Valor do título inteiro.',
  data_pagamento DATE COMMENT 'Data em que esta parte foi quitada: por pagamento, por acordo (o título original fecha, e a dívida segue nos títulos novos da renegociação) ou por abatimento (devolução ou cancelamento parcial de itens).',
  valor_pago DECIMAL(18, 2) COMMENT 'Valor quitado nesta parte: pago, liquidado por acordo ou abatido (devolução ou cancelamento parcial de itens).',
  _arquivo STRING COMMENT 'O arquivo da base de onde a linha veio.',
  _parte INT COMMENT 'A parte do de-para que fez a linha.',
  _linha INT COMMENT 'A linha no arquivo da base (o cabeçalho é a linha 1).',
  _impressao_da_base STRING COMMENT 'A versão da base.',
  _impressao_do_de_para STRING COMMENT 'A versão do de-para.'
)
COMMENT 'Ouro: Um título (boleto ou duplicata) do lojista com a distribuidora; se foi pago em partes, uma linha por parte, com o mesmo título. Só dados, organizados por lojista (C18).'
AS SELECT t.titulo_id, t.lojista_id, t.vencimento, t.valor_devido, t.data_pagamento, t.valor_pago, t._arquivo, t._parte, t._linha, t._impressao_da_base, t._impressao_do_de_para
FROM prata.pagamentos_distribuidora t;

-- renegociacoes: Uma renegociação ou reemissão de boleto.
CREATE TEMPORARY VIEW conferida_renegociacoes AS
WITH lida AS (
  SELECT
    _valores['lojista_id'] AS lojista_id,
    CASE WHEN _valores['data'] RLIKE '^[0-9]{4}-[0-9]{2}-[0-9]{2}$' THEN CAST(try_to_timestamp(_valores['data'], 'yyyy-MM-dd') AS DATE) END AS data,
    _valores['origem'] AS origem,
    _valores, _arquivo, _parte, _linha, _impressao_da_base, _impressao_do_de_para
  FROM entrada_da_prata
  WHERE tabela = 'renegociacoes' AND motivo IS NULL
),
base AS (SELECT * FROM lida)
SELECT
  lojista_id, data, origem,
  _valores, _arquivo, _parte, _linha, _impressao_da_base, _impressao_do_de_para,
  filter(array(
    CASE WHEN coalesce(_valores['lojista_id'] IS NULL OR lojista_id IS NOT NULL, false) THEN NULL ELSE 'lojista_id_legivel' END,
    CASE WHEN coalesce(_valores['lojista_id'] IS NOT NULL, false) THEN NULL ELSE 'lojista_id_preenchida' END,
    CASE WHEN coalesce(lojista_id IS NULL OR _liga_lojista_id, false) THEN NULL ELSE 'lojista_id_liga_a_lojistas' END,
    CASE WHEN coalesce(_valores['data'] IS NULL OR data IS NOT NULL, false) THEN NULL ELSE 'data_legivel' END,
    CASE WHEN coalesce(_valores['data'] IS NOT NULL, false) THEN NULL ELSE 'data_preenchida' END,
    CASE WHEN coalesce(_valores['origem'] IS NULL OR origem IS NOT NULL, false) THEN NULL ELSE 'origem_legivel' END,
    CASE WHEN coalesce(_valores['origem'] IS NOT NULL, false) THEN NULL ELSE 'origem_preenchida' END,
    CASE WHEN coalesce(origem IS NULL OR origem IN ('distribuidora', 'robbin'), false) THEN NULL ELSE 'origem_na_lista' END
  ), m -> m IS NOT NULL) AS _motivos
FROM (
  SELECT t.lojista_id, t.data, t.origem, t._valores, t._arquivo, t._parte, t._linha, t._impressao_da_base, t._impressao_do_de_para,
    l_lojista_id._chave IS NOT NULL AS _liga_lojista_id
  FROM base t
  LEFT JOIN (SELECT DISTINCT lojista_id AS _chave FROM prata.lojistas) l_lojista_id
    ON l_lojista_id._chave = t.lojista_id
);

CREATE OR REFRESH MATERIALIZED VIEW prata.renegociacoes (
  CONSTRAINT colunas_do_contrato EXPECT (array_sort(map_keys(_valores)) = array('data', 'lojista_id', 'origem')) ON VIOLATION FAIL UPDATE,
  CONSTRAINT lojista_id_legivel EXPECT (NOT array_contains(_motivos, 'lojista_id_legivel')) ON VIOLATION DROP ROW,
  CONSTRAINT lojista_id_preenchida EXPECT (NOT array_contains(_motivos, 'lojista_id_preenchida')) ON VIOLATION DROP ROW,
  CONSTRAINT lojista_id_liga_a_lojistas EXPECT (NOT array_contains(_motivos, 'lojista_id_liga_a_lojistas')) ON VIOLATION DROP ROW,
  CONSTRAINT data_legivel EXPECT (NOT array_contains(_motivos, 'data_legivel')) ON VIOLATION DROP ROW,
  CONSTRAINT data_preenchida EXPECT (NOT array_contains(_motivos, 'data_preenchida')) ON VIOLATION DROP ROW,
  CONSTRAINT origem_legivel EXPECT (NOT array_contains(_motivos, 'origem_legivel')) ON VIOLATION DROP ROW,
  CONSTRAINT origem_preenchida EXPECT (NOT array_contains(_motivos, 'origem_preenchida')) ON VIOLATION DROP ROW,
  CONSTRAINT origem_na_lista EXPECT (NOT array_contains(_motivos, 'origem_na_lista')) ON VIOLATION DROP ROW
)
COMMENT 'Prata: Uma renegociação ou reemissão de boleto. No formato interno, conferido pelas expectativas (C22, C28).'
AS SELECT * FROM conferida_renegociacoes;

CREATE OR REFRESH MATERIALIZED VIEW ouro.renegociacoes (
  lojista_id STRING COMMENT 'O lojista.',
  data DATE COMMENT 'Data da renegociação ou reemissão.',
  origem STRING COMMENT 'Com quem foi.',
  _arquivo STRING COMMENT 'O arquivo da base de onde a linha veio.',
  _parte INT COMMENT 'A parte do de-para que fez a linha.',
  _linha INT COMMENT 'A linha no arquivo da base (o cabeçalho é a linha 1).',
  _impressao_da_base STRING COMMENT 'A versão da base.',
  _impressao_do_de_para STRING COMMENT 'A versão do de-para.'
)
COMMENT 'Ouro: Uma renegociação ou reemissão de boleto. Só dados, organizados por lojista (C18).'
AS SELECT t.lojista_id, t.data, t.origem, t._arquivo, t._parte, t._linha, t._impressao_da_base, t._impressao_do_de_para
FROM prata.renegociacoes t;

-- dependencia: Uma estimativa das compras totais do lojista, feita para um pedido.
CREATE TEMPORARY VIEW conferida_dependencia AS
WITH lida AS (
  SELECT
    _valores['pedido_id'] AS pedido_id,
    CASE WHEN _valores['denominador'] RLIKE '^-?[0-9]+([.][0-9]{1,2})?$' THEN CAST(_valores['denominador'] AS DECIMAL(18, 2)) END AS denominador,
    _valores['fonte'] AS fonte,
    _valores, _arquivo, _parte, _linha, _impressao_da_base, _impressao_do_de_para
  FROM entrada_da_prata
  WHERE tabela = 'dependencia' AND motivo IS NULL
),
base AS (SELECT * FROM lida)
SELECT
  pedido_id, denominador, fonte,
  _valores, _arquivo, _parte, _linha, _impressao_da_base, _impressao_do_de_para,
  filter(array(
    CASE WHEN coalesce(_valores['pedido_id'] IS NULL OR pedido_id IS NOT NULL, false) THEN NULL ELSE 'pedido_id_legivel' END,
    CASE WHEN coalesce(_valores['pedido_id'] IS NOT NULL, false) THEN NULL ELSE 'pedido_id_preenchida' END,
    CASE WHEN coalesce(pedido_id IS NULL OR _liga_pedido_id, false) THEN NULL ELSE 'pedido_id_liga_a_pedidos' END,
    CASE WHEN coalesce(_valores['denominador'] IS NULL OR denominador IS NOT NULL, false) THEN NULL ELSE 'denominador_legivel' END,
    CASE WHEN coalesce(_valores['denominador'] IS NOT NULL, false) THEN NULL ELSE 'denominador_preenchida' END,
    CASE WHEN coalesce(_valores['fonte'] IS NULL OR fonte IS NOT NULL, false) THEN NULL ELSE 'fonte_legivel' END,
    CASE WHEN coalesce(_valores['fonte'] IS NOT NULL, false) THEN NULL ELSE 'fonte_preenchida' END,
    CASE WHEN coalesce(fonte IS NULL OR fonte IN ('estimada', 'declarada'), false) THEN NULL ELSE 'fonte_na_lista' END
  ), m -> m IS NOT NULL) AS _motivos
FROM (
  SELECT t.pedido_id, t.denominador, t.fonte, t._valores, t._arquivo, t._parte, t._linha, t._impressao_da_base, t._impressao_do_de_para,
    l_pedido_id._chave IS NOT NULL AS _liga_pedido_id
  FROM base t
  LEFT JOIN (SELECT DISTINCT pedido_id AS _chave FROM prata.pedidos) l_pedido_id
    ON l_pedido_id._chave = t.pedido_id
);

CREATE OR REFRESH MATERIALIZED VIEW prata.dependencia (
  CONSTRAINT colunas_do_contrato EXPECT (array_sort(map_keys(_valores)) = array('denominador', 'fonte', 'pedido_id')) ON VIOLATION FAIL UPDATE,
  CONSTRAINT pedido_id_legivel EXPECT (NOT array_contains(_motivos, 'pedido_id_legivel')) ON VIOLATION DROP ROW,
  CONSTRAINT pedido_id_preenchida EXPECT (NOT array_contains(_motivos, 'pedido_id_preenchida')) ON VIOLATION DROP ROW,
  CONSTRAINT pedido_id_liga_a_pedidos EXPECT (NOT array_contains(_motivos, 'pedido_id_liga_a_pedidos')) ON VIOLATION DROP ROW,
  CONSTRAINT denominador_legivel EXPECT (NOT array_contains(_motivos, 'denominador_legivel')) ON VIOLATION DROP ROW,
  CONSTRAINT denominador_preenchida EXPECT (NOT array_contains(_motivos, 'denominador_preenchida')) ON VIOLATION DROP ROW,
  CONSTRAINT fonte_legivel EXPECT (NOT array_contains(_motivos, 'fonte_legivel')) ON VIOLATION DROP ROW,
  CONSTRAINT fonte_preenchida EXPECT (NOT array_contains(_motivos, 'fonte_preenchida')) ON VIOLATION DROP ROW,
  CONSTRAINT fonte_na_lista EXPECT (NOT array_contains(_motivos, 'fonte_na_lista')) ON VIOLATION DROP ROW
)
COMMENT 'Prata: Uma estimativa das compras totais do lojista, feita para um pedido. No formato interno, conferido pelas expectativas (C22, C28).'
AS SELECT * FROM conferida_dependencia;

CREATE OR REFRESH MATERIALIZED VIEW ouro.dependencia (
  lojista_id STRING COMMENT 'O lojista, achado por pedido_id em pedidos (C18).',
  pedido_id STRING COMMENT 'O pedido.',
  denominador DECIMAL(18, 2) COMMENT 'Compras totais do lojista, de todos os fornecedores, do mesmo tipo de produto, nos 12 meses antes do pedido.',
  fonte STRING COMMENT 'De onde veio o número. O valor verificado vem só das notas fiscais autorizadas (D16m).',
  _arquivo STRING COMMENT 'O arquivo da base de onde a linha veio.',
  _parte INT COMMENT 'A parte do de-para que fez a linha.',
  _linha INT COMMENT 'A linha no arquivo da base (o cabeçalho é a linha 1).',
  _impressao_da_base STRING COMMENT 'A versão da base.',
  _impressao_do_de_para STRING COMMENT 'A versão do de-para.'
)
COMMENT 'Ouro: Uma estimativa das compras totais do lojista, feita para um pedido. Só dados, organizados por lojista (C18).'
AS SELECT p.lojista_id, t.pedido_id, t.denominador, t.fonte, t._arquivo, t._parte, t._linha, t._impressao_da_base, t._impressao_do_de_para
FROM prata.dependencia t
LEFT JOIN (SELECT DISTINCT pedido_id, lojista_id FROM prata.pedidos) p
  ON p.pedido_id = t.pedido_id;

-- bureau_empresa: A consulta ao bureau sobre a empresa, feita para um pedido.
CREATE TEMPORARY VIEW conferida_bureau_empresa AS
WITH lida AS (
  SELECT
    _valores['pedido_id'] AS pedido_id,
    CASE WHEN _valores['score'] RLIKE '^-?[0-9]+$' THEN CAST(_valores['score'] AS BIGINT) END AS score,
    CASE _valores['negativacao_ativa'] WHEN 'true' THEN true WHEN 'false' THEN false END AS negativacao_ativa,
    CASE _valores['protesto_ativo'] WHEN 'true' THEN true WHEN 'false' THEN false END AS protesto_ativo,
    _valores, _arquivo, _parte, _linha, _impressao_da_base, _impressao_do_de_para
  FROM entrada_da_prata
  WHERE tabela = 'bureau_empresa' AND motivo IS NULL
),
base AS (SELECT * FROM lida)
SELECT
  pedido_id, score, negativacao_ativa, protesto_ativo,
  _valores, _arquivo, _parte, _linha, _impressao_da_base, _impressao_do_de_para,
  filter(array(
    CASE WHEN coalesce(_valores['pedido_id'] IS NULL OR pedido_id IS NOT NULL, false) THEN NULL ELSE 'pedido_id_legivel' END,
    CASE WHEN coalesce(_valores['pedido_id'] IS NOT NULL, false) THEN NULL ELSE 'pedido_id_preenchida' END,
    CASE WHEN coalesce(pedido_id IS NULL OR _liga_pedido_id, false) THEN NULL ELSE 'pedido_id_liga_a_pedidos' END,
    CASE WHEN coalesce(_valores['score'] IS NULL OR score IS NOT NULL, false) THEN NULL ELSE 'score_legivel' END,
    CASE WHEN coalesce(_valores['negativacao_ativa'] IS NULL OR negativacao_ativa IS NOT NULL, false) THEN NULL ELSE 'negativacao_ativa_legivel' END,
    CASE WHEN coalesce(_valores['protesto_ativo'] IS NULL OR protesto_ativo IS NOT NULL, false) THEN NULL ELSE 'protesto_ativo_legivel' END
  ), m -> m IS NOT NULL) AS _motivos
FROM (
  SELECT t.pedido_id, t.score, t.negativacao_ativa, t.protesto_ativo, t._valores, t._arquivo, t._parte, t._linha, t._impressao_da_base, t._impressao_do_de_para,
    l_pedido_id._chave IS NOT NULL AS _liga_pedido_id
  FROM base t
  LEFT JOIN (SELECT DISTINCT pedido_id AS _chave FROM prata.pedidos) l_pedido_id
    ON l_pedido_id._chave = t.pedido_id
);

CREATE OR REFRESH MATERIALIZED VIEW prata.bureau_empresa (
  CONSTRAINT colunas_do_contrato EXPECT (array_sort(map_keys(_valores)) = array('negativacao_ativa', 'pedido_id', 'protesto_ativo', 'score')) ON VIOLATION FAIL UPDATE,
  CONSTRAINT pedido_id_legivel EXPECT (NOT array_contains(_motivos, 'pedido_id_legivel')) ON VIOLATION DROP ROW,
  CONSTRAINT pedido_id_preenchida EXPECT (NOT array_contains(_motivos, 'pedido_id_preenchida')) ON VIOLATION DROP ROW,
  CONSTRAINT pedido_id_liga_a_pedidos EXPECT (NOT array_contains(_motivos, 'pedido_id_liga_a_pedidos')) ON VIOLATION DROP ROW,
  CONSTRAINT score_legivel EXPECT (NOT array_contains(_motivos, 'score_legivel')) ON VIOLATION DROP ROW,
  CONSTRAINT negativacao_ativa_legivel EXPECT (NOT array_contains(_motivos, 'negativacao_ativa_legivel')) ON VIOLATION DROP ROW,
  CONSTRAINT protesto_ativo_legivel EXPECT (NOT array_contains(_motivos, 'protesto_ativo_legivel')) ON VIOLATION DROP ROW
)
COMMENT 'Prata: A consulta ao bureau sobre a empresa, feita para um pedido. No formato interno, conferido pelas expectativas (C22, C28).'
AS SELECT * FROM conferida_bureau_empresa;

CREATE OR REFRESH MATERIALIZED VIEW ouro.bureau_empresa (
  lojista_id STRING COMMENT 'O lojista, achado por pedido_id em pedidos (C18).',
  pedido_id STRING COMMENT 'O pedido.',
  score BIGINT COMMENT 'Score de crédito da empresa, convertido para a escala de 0 a 1000 (a IA escolhe o fator, o Python converte, D16u).',
  negativacao_ativa BOOLEAN COMMENT 'Se havia negativação ativa no CNPJ: pendência financeira com empresas (PEFIN), restrição financeira com bancos (REFIN) ou cheque sem fundo. Protesto tem coluna própria; ação judicial não conta.',
  protesto_ativo BOOLEAN COMMENT 'Se havia protesto ativo no CNPJ.',
  _arquivo STRING COMMENT 'O arquivo da base de onde a linha veio.',
  _parte INT COMMENT 'A parte do de-para que fez a linha.',
  _linha INT COMMENT 'A linha no arquivo da base (o cabeçalho é a linha 1).',
  _impressao_da_base STRING COMMENT 'A versão da base.',
  _impressao_do_de_para STRING COMMENT 'A versão do de-para.'
)
COMMENT 'Ouro: A consulta ao bureau sobre a empresa, feita para um pedido. Só dados, organizados por lojista (C18).'
AS SELECT p.lojista_id, t.pedido_id, t.score, t.negativacao_ativa, t.protesto_ativo, t._arquivo, t._parte, t._linha, t._impressao_da_base, t._impressao_do_de_para
FROM prata.bureau_empresa t
LEFT JOIN (SELECT DISTINCT pedido_id, lojista_id FROM prata.pedidos) p
  ON p.pedido_id = t.pedido_id;

-- consultas_de_bureau: Uma consulta de um credor ao CNPJ do lojista.
CREATE TEMPORARY VIEW conferida_consultas_de_bureau AS
WITH lida AS (
  SELECT
    _valores['lojista_id'] AS lojista_id,
    CASE WHEN _valores['data'] RLIKE '^[0-9]{4}-[0-9]{2}-[0-9]{2}$' THEN CAST(try_to_timestamp(_valores['data'], 'yyyy-MM-dd') AS DATE) END AS data,
    _valores['consulente'] AS consulente,
    _valores, _arquivo, _parte, _linha, _impressao_da_base, _impressao_do_de_para
  FROM entrada_da_prata
  WHERE tabela = 'consultas_de_bureau' AND motivo IS NULL
),
base AS (SELECT * FROM lida)
SELECT
  lojista_id, data, consulente,
  _valores, _arquivo, _parte, _linha, _impressao_da_base, _impressao_do_de_para,
  filter(array(
    CASE WHEN coalesce(_valores['lojista_id'] IS NULL OR lojista_id IS NOT NULL, false) THEN NULL ELSE 'lojista_id_legivel' END,
    CASE WHEN coalesce(_valores['lojista_id'] IS NOT NULL, false) THEN NULL ELSE 'lojista_id_preenchida' END,
    CASE WHEN coalesce(lojista_id IS NULL OR _liga_lojista_id, false) THEN NULL ELSE 'lojista_id_liga_a_lojistas' END,
    CASE WHEN coalesce(_valores['data'] IS NULL OR data IS NOT NULL, false) THEN NULL ELSE 'data_legivel' END,
    CASE WHEN coalesce(_valores['data'] IS NOT NULL, false) THEN NULL ELSE 'data_preenchida' END,
    CASE WHEN coalesce(_valores['consulente'] IS NULL OR consulente IS NOT NULL, false) THEN NULL ELSE 'consulente_legivel' END,
    CASE WHEN coalesce(_valores['consulente'] IS NOT NULL, false) THEN NULL ELSE 'consulente_preenchida' END,
    CASE WHEN coalesce(consulente IS NULL OR consulente IN ('robbin', 'outro_credor'), false) THEN NULL ELSE 'consulente_na_lista' END
  ), m -> m IS NOT NULL) AS _motivos
FROM (
  SELECT t.lojista_id, t.data, t.consulente, t._valores, t._arquivo, t._parte, t._linha, t._impressao_da_base, t._impressao_do_de_para,
    l_lojista_id._chave IS NOT NULL AS _liga_lojista_id
  FROM base t
  LEFT JOIN (SELECT DISTINCT lojista_id AS _chave FROM prata.lojistas) l_lojista_id
    ON l_lojista_id._chave = t.lojista_id
);

CREATE OR REFRESH MATERIALIZED VIEW prata.consultas_de_bureau (
  CONSTRAINT colunas_do_contrato EXPECT (array_sort(map_keys(_valores)) = array('consulente', 'data', 'lojista_id')) ON VIOLATION FAIL UPDATE,
  CONSTRAINT lojista_id_legivel EXPECT (NOT array_contains(_motivos, 'lojista_id_legivel')) ON VIOLATION DROP ROW,
  CONSTRAINT lojista_id_preenchida EXPECT (NOT array_contains(_motivos, 'lojista_id_preenchida')) ON VIOLATION DROP ROW,
  CONSTRAINT lojista_id_liga_a_lojistas EXPECT (NOT array_contains(_motivos, 'lojista_id_liga_a_lojistas')) ON VIOLATION DROP ROW,
  CONSTRAINT data_legivel EXPECT (NOT array_contains(_motivos, 'data_legivel')) ON VIOLATION DROP ROW,
  CONSTRAINT data_preenchida EXPECT (NOT array_contains(_motivos, 'data_preenchida')) ON VIOLATION DROP ROW,
  CONSTRAINT consulente_legivel EXPECT (NOT array_contains(_motivos, 'consulente_legivel')) ON VIOLATION DROP ROW,
  CONSTRAINT consulente_preenchida EXPECT (NOT array_contains(_motivos, 'consulente_preenchida')) ON VIOLATION DROP ROW,
  CONSTRAINT consulente_na_lista EXPECT (NOT array_contains(_motivos, 'consulente_na_lista')) ON VIOLATION DROP ROW
)
COMMENT 'Prata: Uma consulta de um credor ao CNPJ do lojista. No formato interno, conferido pelas expectativas (C22, C28).'
AS SELECT * FROM conferida_consultas_de_bureau;

CREATE OR REFRESH MATERIALIZED VIEW ouro.consultas_de_bureau (
  lojista_id STRING COMMENT 'O lojista.',
  data DATE COMMENT 'Data da consulta.',
  consulente STRING COMMENT 'Quem consultou.',
  _arquivo STRING COMMENT 'O arquivo da base de onde a linha veio.',
  _parte INT COMMENT 'A parte do de-para que fez a linha.',
  _linha INT COMMENT 'A linha no arquivo da base (o cabeçalho é a linha 1).',
  _impressao_da_base STRING COMMENT 'A versão da base.',
  _impressao_do_de_para STRING COMMENT 'A versão do de-para.'
)
COMMENT 'Ouro: Uma consulta de um credor ao CNPJ do lojista. Só dados, organizados por lojista (C18).'
AS SELECT t.lojista_id, t.data, t.consulente, t._arquivo, t._parte, t._linha, t._impressao_da_base, t._impressao_do_de_para
FROM prata.consultas_de_bureau t;

-- bureau_socios: A consulta ao bureau sobre um sócio relevante, feita para um pedido.
CREATE TEMPORARY VIEW conferida_bureau_socios AS
WITH lida AS (
  SELECT
    _valores['pedido_id'] AS pedido_id,
    _valores['pessoa_ref'] AS pessoa_ref,
    CASE WHEN _valores['score'] RLIKE '^-?[0-9]+$' THEN CAST(_valores['score'] AS BIGINT) END AS score,
    CASE _valores['restricoes'] WHEN 'true' THEN true WHEN 'false' THEN false END AS restricoes,
    CASE _valores['dividas_quitadas'] WHEN 'true' THEN true WHEN 'false' THEN false END AS dividas_quitadas,
    _valores, _arquivo, _parte, _linha, _impressao_da_base, _impressao_do_de_para
  FROM entrada_da_prata
  WHERE tabela = 'bureau_socios' AND motivo IS NULL
),
base AS (SELECT * FROM lida)
SELECT
  pedido_id, pessoa_ref, score, restricoes, dividas_quitadas,
  _valores, _arquivo, _parte, _linha, _impressao_da_base, _impressao_do_de_para,
  filter(array(
    CASE WHEN coalesce(_valores['pedido_id'] IS NULL OR pedido_id IS NOT NULL, false) THEN NULL ELSE 'pedido_id_legivel' END,
    CASE WHEN coalesce(_valores['pedido_id'] IS NOT NULL, false) THEN NULL ELSE 'pedido_id_preenchida' END,
    CASE WHEN coalesce(pedido_id IS NULL OR _liga_pedido_id, false) THEN NULL ELSE 'pedido_id_liga_a_pedidos' END,
    CASE WHEN coalesce(_valores['pessoa_ref'] IS NULL OR pessoa_ref IS NOT NULL, false) THEN NULL ELSE 'pessoa_ref_legivel' END,
    CASE WHEN coalesce(_valores['pessoa_ref'] IS NOT NULL, false) THEN NULL ELSE 'pessoa_ref_preenchida' END,
    CASE WHEN coalesce(pessoa_ref IS NULL OR _liga_pessoa_ref, false) THEN NULL ELSE 'pessoa_ref_liga_a_socios' END,
    CASE WHEN coalesce(_valores['score'] IS NULL OR score IS NOT NULL, false) THEN NULL ELSE 'score_legivel' END,
    CASE WHEN coalesce(_valores['restricoes'] IS NULL OR restricoes IS NOT NULL, false) THEN NULL ELSE 'restricoes_legivel' END,
    CASE WHEN coalesce(_valores['dividas_quitadas'] IS NULL OR dividas_quitadas IS NOT NULL, false) THEN NULL ELSE 'dividas_quitadas_legivel' END
  ), m -> m IS NOT NULL) AS _motivos
FROM (
  SELECT t.pedido_id, t.pessoa_ref, t.score, t.restricoes, t.dividas_quitadas, t._valores, t._arquivo, t._parte, t._linha, t._impressao_da_base, t._impressao_do_de_para,
    l_pedido_id._chave IS NOT NULL AS _liga_pedido_id,
    l_pessoa_ref._chave IS NOT NULL AS _liga_pessoa_ref
  FROM base t
  LEFT JOIN (SELECT DISTINCT pedido_id AS _chave FROM prata.pedidos) l_pedido_id
    ON l_pedido_id._chave = t.pedido_id
  LEFT JOIN (SELECT DISTINCT pessoa_ref AS _chave FROM prata.socios) l_pessoa_ref
    ON l_pessoa_ref._chave = t.pessoa_ref
);

CREATE OR REFRESH MATERIALIZED VIEW prata.bureau_socios (
  CONSTRAINT colunas_do_contrato EXPECT (array_sort(map_keys(_valores)) = array('dividas_quitadas', 'pedido_id', 'pessoa_ref', 'restricoes', 'score')) ON VIOLATION FAIL UPDATE,
  CONSTRAINT pedido_id_legivel EXPECT (NOT array_contains(_motivos, 'pedido_id_legivel')) ON VIOLATION DROP ROW,
  CONSTRAINT pedido_id_preenchida EXPECT (NOT array_contains(_motivos, 'pedido_id_preenchida')) ON VIOLATION DROP ROW,
  CONSTRAINT pedido_id_liga_a_pedidos EXPECT (NOT array_contains(_motivos, 'pedido_id_liga_a_pedidos')) ON VIOLATION DROP ROW,
  CONSTRAINT pessoa_ref_legivel EXPECT (NOT array_contains(_motivos, 'pessoa_ref_legivel')) ON VIOLATION DROP ROW,
  CONSTRAINT pessoa_ref_preenchida EXPECT (NOT array_contains(_motivos, 'pessoa_ref_preenchida')) ON VIOLATION DROP ROW,
  CONSTRAINT pessoa_ref_liga_a_socios EXPECT (NOT array_contains(_motivos, 'pessoa_ref_liga_a_socios')) ON VIOLATION DROP ROW,
  CONSTRAINT score_legivel EXPECT (NOT array_contains(_motivos, 'score_legivel')) ON VIOLATION DROP ROW,
  CONSTRAINT restricoes_legivel EXPECT (NOT array_contains(_motivos, 'restricoes_legivel')) ON VIOLATION DROP ROW,
  CONSTRAINT dividas_quitadas_legivel EXPECT (NOT array_contains(_motivos, 'dividas_quitadas_legivel')) ON VIOLATION DROP ROW
)
COMMENT 'Prata: A consulta ao bureau sobre um sócio relevante, feita para um pedido. No formato interno, conferido pelas expectativas (C22, C28).'
AS SELECT * FROM conferida_bureau_socios;

CREATE OR REFRESH MATERIALIZED VIEW ouro.bureau_socios (
  lojista_id STRING COMMENT 'O lojista, achado por pedido_id em pedidos (C18).',
  pedido_id STRING COMMENT 'O pedido.',
  pessoa_ref STRING COMMENT 'O sócio.',
  score BIGINT COMMENT 'Score de crédito pessoal, convertido para a escala de 0 a 1000 (D16u).',
  restricoes BOOLEAN COMMENT 'Se havia restrição, protesto ou processo de cobrança ativo contra a pessoa.',
  dividas_quitadas BOOLEAN COMMENT 'Se o bureau mostra dívida relevante que a pessoa já quitou: uma negativação ou protesto baixado de mais de R$ 1.000. Sem nenhuma dívida quitada no bureau, é não.',
  _arquivo STRING COMMENT 'O arquivo da base de onde a linha veio.',
  _parte INT COMMENT 'A parte do de-para que fez a linha.',
  _linha INT COMMENT 'A linha no arquivo da base (o cabeçalho é a linha 1).',
  _impressao_da_base STRING COMMENT 'A versão da base.',
  _impressao_do_de_para STRING COMMENT 'A versão do de-para.'
)
COMMENT 'Ouro: A consulta ao bureau sobre um sócio relevante, feita para um pedido. Só dados, organizados por lojista (C18).'
AS SELECT p.lojista_id, t.pedido_id, t.pessoa_ref, t.score, t.restricoes, t.dividas_quitadas, t._arquivo, t._parte, t._linha, t._impressao_da_base, t._impressao_do_de_para
FROM prata.bureau_socios t
LEFT JOIN (SELECT DISTINCT pedido_id, lojista_id FROM prata.pedidos) p
  ON p.pedido_id = t.pedido_id;

-- creditos_robbin: Um crédito que o lojista já teve na Robbin, com qualquer fornecedor.
CREATE TEMPORARY VIEW conferida_creditos_robbin AS
WITH lida AS (
  SELECT
    _valores['credito_id'] AS credito_id,
    _valores['lojista_id'] AS lojista_id,
    CASE WHEN _valores['data_concessao'] RLIKE '^[0-9]{4}-[0-9]{2}-[0-9]{2}$' THEN CAST(try_to_timestamp(_valores['data_concessao'], 'yyyy-MM-dd') AS DATE) END AS data_concessao,
    CASE WHEN _valores['valor'] RLIKE '^-?[0-9]+([.][0-9]{1,2})?$' THEN CAST(_valores['valor'] AS DECIMAL(18, 2)) END AS valor,
    CASE _valores['escada'] WHEN 'true' THEN true WHEN 'false' THEN false END AS escada,
    _valores, _arquivo, _parte, _linha, _impressao_da_base, _impressao_do_de_para
  FROM entrada_da_prata
  WHERE tabela = 'creditos_robbin' AND motivo IS NULL
),
com_conteudo AS (
  SELECT *, to_json(struct(credito_id, lojista_id, data_concessao, valor, escada)) AS _conteudo FROM lida
),
contada AS (
  -- A linha repetida por inteiro fica uma vez só; a mesma chave com conteúdo diferente vai para a quarentena.
  SELECT
    *,
    row_number() OVER (PARTITION BY credito_id, _conteudo ORDER BY _parte, _linha) AS _ordem,
    size(collect_set(_conteudo) OVER (PARTITION BY credito_id)) AS _versoes
  FROM com_conteudo
),
base AS (SELECT * FROM contada WHERE _ordem = 1)
SELECT
  credito_id, lojista_id, data_concessao, valor, escada,
  _valores, _arquivo, _parte, _linha, _impressao_da_base, _impressao_do_de_para,
  filter(array(
    CASE WHEN coalesce(_valores['credito_id'] IS NULL OR credito_id IS NOT NULL, false) THEN NULL ELSE 'credito_id_legivel' END,
    CASE WHEN coalesce(_valores['credito_id'] IS NOT NULL, false) THEN NULL ELSE 'credito_id_preenchida' END,
    CASE WHEN coalesce(credito_id IS NULL OR _versoes = 1, false) THEN NULL ELSE 'credito_id_sem_repeticao' END,
    CASE WHEN coalesce(_valores['lojista_id'] IS NULL OR lojista_id IS NOT NULL, false) THEN NULL ELSE 'lojista_id_legivel' END,
    CASE WHEN coalesce(_valores['lojista_id'] IS NOT NULL, false) THEN NULL ELSE 'lojista_id_preenchida' END,
    CASE WHEN coalesce(lojista_id IS NULL OR _liga_lojista_id, false) THEN NULL ELSE 'lojista_id_liga_a_lojistas' END,
    CASE WHEN coalesce(_valores['data_concessao'] IS NULL OR data_concessao IS NOT NULL, false) THEN NULL ELSE 'data_concessao_legivel' END,
    CASE WHEN coalesce(_valores['data_concessao'] IS NOT NULL, false) THEN NULL ELSE 'data_concessao_preenchida' END,
    CASE WHEN coalesce(_valores['valor'] IS NULL OR valor IS NOT NULL, false) THEN NULL ELSE 'valor_legivel' END,
    CASE WHEN coalesce(_valores['valor'] IS NOT NULL, false) THEN NULL ELSE 'valor_preenchida' END,
    CASE WHEN coalesce(_valores['escada'] IS NULL OR escada IS NOT NULL, false) THEN NULL ELSE 'escada_legivel' END,
    CASE WHEN coalesce(_valores['escada'] IS NOT NULL, false) THEN NULL ELSE 'escada_preenchida' END
  ), m -> m IS NOT NULL) AS _motivos
FROM (
  SELECT t.credito_id, t.lojista_id, t.data_concessao, t.valor, t.escada, t._valores, t._arquivo, t._parte, t._linha, t._impressao_da_base, t._impressao_do_de_para, t._versoes,
    l_lojista_id._chave IS NOT NULL AS _liga_lojista_id
  FROM base t
  LEFT JOIN (SELECT DISTINCT lojista_id AS _chave FROM prata.lojistas) l_lojista_id
    ON l_lojista_id._chave = t.lojista_id
);

CREATE OR REFRESH MATERIALIZED VIEW prata.creditos_robbin (
  CONSTRAINT colunas_do_contrato EXPECT (array_sort(map_keys(_valores)) = array('credito_id', 'data_concessao', 'escada', 'lojista_id', 'valor')) ON VIOLATION FAIL UPDATE,
  CONSTRAINT credito_id_legivel EXPECT (NOT array_contains(_motivos, 'credito_id_legivel')) ON VIOLATION DROP ROW,
  CONSTRAINT credito_id_preenchida EXPECT (NOT array_contains(_motivos, 'credito_id_preenchida')) ON VIOLATION DROP ROW,
  CONSTRAINT credito_id_sem_repeticao EXPECT (NOT array_contains(_motivos, 'credito_id_sem_repeticao')) ON VIOLATION DROP ROW,
  CONSTRAINT lojista_id_legivel EXPECT (NOT array_contains(_motivos, 'lojista_id_legivel')) ON VIOLATION DROP ROW,
  CONSTRAINT lojista_id_preenchida EXPECT (NOT array_contains(_motivos, 'lojista_id_preenchida')) ON VIOLATION DROP ROW,
  CONSTRAINT lojista_id_liga_a_lojistas EXPECT (NOT array_contains(_motivos, 'lojista_id_liga_a_lojistas')) ON VIOLATION DROP ROW,
  CONSTRAINT data_concessao_legivel EXPECT (NOT array_contains(_motivos, 'data_concessao_legivel')) ON VIOLATION DROP ROW,
  CONSTRAINT data_concessao_preenchida EXPECT (NOT array_contains(_motivos, 'data_concessao_preenchida')) ON VIOLATION DROP ROW,
  CONSTRAINT valor_legivel EXPECT (NOT array_contains(_motivos, 'valor_legivel')) ON VIOLATION DROP ROW,
  CONSTRAINT valor_preenchida EXPECT (NOT array_contains(_motivos, 'valor_preenchida')) ON VIOLATION DROP ROW,
  CONSTRAINT escada_legivel EXPECT (NOT array_contains(_motivos, 'escada_legivel')) ON VIOLATION DROP ROW,
  CONSTRAINT escada_preenchida EXPECT (NOT array_contains(_motivos, 'escada_preenchida')) ON VIOLATION DROP ROW
)
COMMENT 'Prata: Um crédito que o lojista já teve na Robbin, com qualquer fornecedor. No formato interno, conferido pelas expectativas (C22, C28).'
AS SELECT * FROM conferida_creditos_robbin;

CREATE OR REFRESH MATERIALIZED VIEW ouro.creditos_robbin (
  credito_id STRING COMMENT 'Identifica o crédito.',
  lojista_id STRING COMMENT 'O lojista.',
  data_concessao DATE COMMENT 'Data em que o crédito foi concedido.',
  valor DECIMAL(18, 2) COMMENT 'Valor concedido.',
  escada BOOLEAN COMMENT 'Se o crédito foi concedido numa escada de limite.',
  _arquivo STRING COMMENT 'O arquivo da base de onde a linha veio.',
  _parte INT COMMENT 'A parte do de-para que fez a linha.',
  _linha INT COMMENT 'A linha no arquivo da base (o cabeçalho é a linha 1).',
  _impressao_da_base STRING COMMENT 'A versão da base.',
  _impressao_do_de_para STRING COMMENT 'A versão do de-para.'
)
COMMENT 'Ouro: Um crédito que o lojista já teve na Robbin, com qualquer fornecedor. Só dados, organizados por lojista (C18).'
AS SELECT t.credito_id, t.lojista_id, t.data_concessao, t.valor, t.escada, t._arquivo, t._parte, t._linha, t._impressao_da_base, t._impressao_do_de_para
FROM prata.creditos_robbin t;

-- parcelas_robbin: Uma parcela de um crédito na Robbin.
CREATE TEMPORARY VIEW conferida_parcelas_robbin AS
WITH lida AS (
  SELECT
    _valores['credito_id'] AS credito_id,
    CASE WHEN _valores['vencimento'] RLIKE '^[0-9]{4}-[0-9]{2}-[0-9]{2}$' THEN CAST(try_to_timestamp(_valores['vencimento'], 'yyyy-MM-dd') AS DATE) END AS vencimento,
    CASE WHEN _valores['valor_parcela'] RLIKE '^-?[0-9]+([.][0-9]{1,2})?$' THEN CAST(_valores['valor_parcela'] AS DECIMAL(18, 2)) END AS valor_parcela,
    CASE WHEN _valores['data_pagamento'] RLIKE '^[0-9]{4}-[0-9]{2}-[0-9]{2}$' THEN CAST(try_to_timestamp(_valores['data_pagamento'], 'yyyy-MM-dd') AS DATE) END AS data_pagamento,
    _valores, _arquivo, _parte, _linha, _impressao_da_base, _impressao_do_de_para
  FROM entrada_da_prata
  WHERE tabela = 'parcelas_robbin' AND motivo IS NULL
),
base AS (SELECT * FROM lida)
SELECT
  credito_id, vencimento, valor_parcela, data_pagamento,
  _valores, _arquivo, _parte, _linha, _impressao_da_base, _impressao_do_de_para,
  filter(array(
    CASE WHEN coalesce(_valores['credito_id'] IS NULL OR credito_id IS NOT NULL, false) THEN NULL ELSE 'credito_id_legivel' END,
    CASE WHEN coalesce(_valores['credito_id'] IS NOT NULL, false) THEN NULL ELSE 'credito_id_preenchida' END,
    CASE WHEN coalesce(credito_id IS NULL OR _liga_credito_id, false) THEN NULL ELSE 'credito_id_liga_a_creditos_robbin' END,
    CASE WHEN coalesce(_valores['vencimento'] IS NULL OR vencimento IS NOT NULL, false) THEN NULL ELSE 'vencimento_legivel' END,
    CASE WHEN coalesce(_valores['vencimento'] IS NOT NULL, false) THEN NULL ELSE 'vencimento_preenchida' END,
    CASE WHEN coalesce(_valores['valor_parcela'] IS NULL OR valor_parcela IS NOT NULL, false) THEN NULL ELSE 'valor_parcela_legivel' END,
    CASE WHEN coalesce(_valores['valor_parcela'] IS NOT NULL, false) THEN NULL ELSE 'valor_parcela_preenchida' END,
    CASE WHEN coalesce(_valores['data_pagamento'] IS NULL OR data_pagamento IS NOT NULL, false) THEN NULL ELSE 'data_pagamento_legivel' END
  ), m -> m IS NOT NULL) AS _motivos
FROM (
  SELECT t.credito_id, t.vencimento, t.valor_parcela, t.data_pagamento, t._valores, t._arquivo, t._parte, t._linha, t._impressao_da_base, t._impressao_do_de_para,
    l_credito_id._chave IS NOT NULL AS _liga_credito_id
  FROM base t
  LEFT JOIN (SELECT DISTINCT credito_id AS _chave FROM prata.creditos_robbin) l_credito_id
    ON l_credito_id._chave = t.credito_id
);

CREATE OR REFRESH MATERIALIZED VIEW prata.parcelas_robbin (
  CONSTRAINT colunas_do_contrato EXPECT (array_sort(map_keys(_valores)) = array('credito_id', 'data_pagamento', 'valor_parcela', 'vencimento')) ON VIOLATION FAIL UPDATE,
  CONSTRAINT credito_id_legivel EXPECT (NOT array_contains(_motivos, 'credito_id_legivel')) ON VIOLATION DROP ROW,
  CONSTRAINT credito_id_preenchida EXPECT (NOT array_contains(_motivos, 'credito_id_preenchida')) ON VIOLATION DROP ROW,
  CONSTRAINT credito_id_liga_a_creditos_robbin EXPECT (NOT array_contains(_motivos, 'credito_id_liga_a_creditos_robbin')) ON VIOLATION DROP ROW,
  CONSTRAINT vencimento_legivel EXPECT (NOT array_contains(_motivos, 'vencimento_legivel')) ON VIOLATION DROP ROW,
  CONSTRAINT vencimento_preenchida EXPECT (NOT array_contains(_motivos, 'vencimento_preenchida')) ON VIOLATION DROP ROW,
  CONSTRAINT valor_parcela_legivel EXPECT (NOT array_contains(_motivos, 'valor_parcela_legivel')) ON VIOLATION DROP ROW,
  CONSTRAINT valor_parcela_preenchida EXPECT (NOT array_contains(_motivos, 'valor_parcela_preenchida')) ON VIOLATION DROP ROW,
  CONSTRAINT data_pagamento_legivel EXPECT (NOT array_contains(_motivos, 'data_pagamento_legivel')) ON VIOLATION DROP ROW
)
COMMENT 'Prata: Uma parcela de um crédito na Robbin. No formato interno, conferido pelas expectativas (C22, C28).'
AS SELECT * FROM conferida_parcelas_robbin;

CREATE OR REFRESH MATERIALIZED VIEW ouro.parcelas_robbin (
  lojista_id STRING COMMENT 'O lojista, achado por credito_id em creditos_robbin (C18).',
  credito_id STRING COMMENT 'O crédito.',
  vencimento DATE COMMENT 'Data de vencimento da parcela.',
  valor_parcela DECIMAL(18, 2) COMMENT 'Valor da parcela.',
  data_pagamento DATE COMMENT 'Data do pagamento.',
  _arquivo STRING COMMENT 'O arquivo da base de onde a linha veio.',
  _parte INT COMMENT 'A parte do de-para que fez a linha.',
  _linha INT COMMENT 'A linha no arquivo da base (o cabeçalho é a linha 1).',
  _impressao_da_base STRING COMMENT 'A versão da base.',
  _impressao_do_de_para STRING COMMENT 'A versão do de-para.'
)
COMMENT 'Ouro: Uma parcela de um crédito na Robbin. Só dados, organizados por lojista (C18).'
AS SELECT p.lojista_id, t.credito_id, t.vencimento, t.valor_parcela, t.data_pagamento, t._arquivo, t._parte, t._linha, t._impressao_da_base, t._impressao_do_de_para
FROM prata.parcelas_robbin t
LEFT JOIN (SELECT DISTINCT credito_id, lojista_id FROM prata.creditos_robbin) p
  ON p.credito_id = t.credito_id;

-- limites_robbin: Um limite de crédito do lojista na Robbin, na data de um pedido.
CREATE TEMPORARY VIEW conferida_limites_robbin AS
WITH lida AS (
  SELECT
    _valores['pedido_id'] AS pedido_id,
    CASE WHEN _valores['limite'] RLIKE '^-?[0-9]+([.][0-9]{1,2})?$' THEN CAST(_valores['limite'] AS DECIMAL(18, 2)) END AS limite,
    CASE WHEN _valores['usado'] RLIKE '^-?[0-9]+([.][0-9]{1,2})?$' THEN CAST(_valores['usado'] AS DECIMAL(18, 2)) END AS usado,
    _valores, _arquivo, _parte, _linha, _impressao_da_base, _impressao_do_de_para
  FROM entrada_da_prata
  WHERE tabela = 'limites_robbin' AND motivo IS NULL
),
base AS (SELECT * FROM lida)
SELECT
  pedido_id, limite, usado,
  _valores, _arquivo, _parte, _linha, _impressao_da_base, _impressao_do_de_para,
  filter(array(
    CASE WHEN coalesce(_valores['pedido_id'] IS NULL OR pedido_id IS NOT NULL, false) THEN NULL ELSE 'pedido_id_legivel' END,
    CASE WHEN coalesce(_valores['pedido_id'] IS NOT NULL, false) THEN NULL ELSE 'pedido_id_preenchida' END,
    CASE WHEN coalesce(pedido_id IS NULL OR _liga_pedido_id, false) THEN NULL ELSE 'pedido_id_liga_a_pedidos' END,
    CASE WHEN coalesce(_valores['limite'] IS NULL OR limite IS NOT NULL, false) THEN NULL ELSE 'limite_legivel' END,
    CASE WHEN coalesce(_valores['limite'] IS NOT NULL, false) THEN NULL ELSE 'limite_preenchida' END,
    CASE WHEN coalesce(_valores['usado'] IS NULL OR usado IS NOT NULL, false) THEN NULL ELSE 'usado_legivel' END,
    CASE WHEN coalesce(_valores['usado'] IS NOT NULL, false) THEN NULL ELSE 'usado_preenchida' END
  ), m -> m IS NOT NULL) AS _motivos
FROM (
  SELECT t.pedido_id, t.limite, t.usado, t._valores, t._arquivo, t._parte, t._linha, t._impressao_da_base, t._impressao_do_de_para,
    l_pedido_id._chave IS NOT NULL AS _liga_pedido_id
  FROM base t
  LEFT JOIN (SELECT DISTINCT pedido_id AS _chave FROM prata.pedidos) l_pedido_id
    ON l_pedido_id._chave = t.pedido_id
);

CREATE OR REFRESH MATERIALIZED VIEW prata.limites_robbin (
  CONSTRAINT colunas_do_contrato EXPECT (array_sort(map_keys(_valores)) = array('limite', 'pedido_id', 'usado')) ON VIOLATION FAIL UPDATE,
  CONSTRAINT pedido_id_legivel EXPECT (NOT array_contains(_motivos, 'pedido_id_legivel')) ON VIOLATION DROP ROW,
  CONSTRAINT pedido_id_preenchida EXPECT (NOT array_contains(_motivos, 'pedido_id_preenchida')) ON VIOLATION DROP ROW,
  CONSTRAINT pedido_id_liga_a_pedidos EXPECT (NOT array_contains(_motivos, 'pedido_id_liga_a_pedidos')) ON VIOLATION DROP ROW,
  CONSTRAINT limite_legivel EXPECT (NOT array_contains(_motivos, 'limite_legivel')) ON VIOLATION DROP ROW,
  CONSTRAINT limite_preenchida EXPECT (NOT array_contains(_motivos, 'limite_preenchida')) ON VIOLATION DROP ROW,
  CONSTRAINT usado_legivel EXPECT (NOT array_contains(_motivos, 'usado_legivel')) ON VIOLATION DROP ROW,
  CONSTRAINT usado_preenchida EXPECT (NOT array_contains(_motivos, 'usado_preenchida')) ON VIOLATION DROP ROW
)
COMMENT 'Prata: Um limite de crédito do lojista na Robbin, na data de um pedido. No formato interno, conferido pelas expectativas (C22, C28).'
AS SELECT * FROM conferida_limites_robbin;

CREATE OR REFRESH MATERIALIZED VIEW ouro.limites_robbin (
  lojista_id STRING COMMENT 'O lojista, achado por pedido_id em pedidos (C18).',
  pedido_id STRING COMMENT 'O pedido.',
  limite DECIMAL(18, 2) COMMENT 'Valor do limite.',
  usado DECIMAL(18, 2) COMMENT 'Quanto do limite estava em uso.',
  _arquivo STRING COMMENT 'O arquivo da base de onde a linha veio.',
  _parte INT COMMENT 'A parte do de-para que fez a linha.',
  _linha INT COMMENT 'A linha no arquivo da base (o cabeçalho é a linha 1).',
  _impressao_da_base STRING COMMENT 'A versão da base.',
  _impressao_do_de_para STRING COMMENT 'A versão do de-para.'
)
COMMENT 'Ouro: Um limite de crédito do lojista na Robbin, na data de um pedido. Só dados, organizados por lojista (C18).'
AS SELECT p.lojista_id, t.pedido_id, t.limite, t.usado, t._arquivo, t._parte, t._linha, t._impressao_da_base, t._impressao_do_de_para
FROM prata.limites_robbin t
LEFT JOIN (SELECT DISTINCT pedido_id, lojista_id FROM prata.pedidos) p
  ON p.pedido_id = t.pedido_id;

-- pedidos: Um pedido de crédito.
CREATE TEMPORARY VIEW conferida_pedidos AS
WITH lida AS (
  SELECT
    _valores['pedido_id'] AS pedido_id,
    _valores['lojista_id'] AS lojista_id,
    CASE WHEN _valores['data'] RLIKE '^[0-9]{4}-[0-9]{2}-[0-9]{2}$' THEN CAST(try_to_timestamp(_valores['data'], 'yyyy-MM-dd') AS DATE) END AS data,
    CASE WHEN _valores['valor'] RLIKE '^-?[0-9]+([.][0-9]{1,2})?$' THEN CAST(_valores['valor'] AS DECIMAL(18, 2)) END AS valor,
    CASE WHEN _valores['prazo_dias'] RLIKE '^-?[0-9]+$' THEN CAST(_valores['prazo_dias'] AS BIGINT) END AS prazo_dias,
    _valores['vendedor_id'] AS vendedor_id,
    _valores['endereco_entrega_ref'] AS endereco_entrega_ref,
    CASE _valores['registro_robbin_consultado'] WHEN 'true' THEN true WHEN 'false' THEN false END AS registro_robbin_consultado,
    _valores, _arquivo, _parte, _linha, _impressao_da_base, _impressao_do_de_para
  FROM entrada_da_prata
  WHERE tabela = 'pedidos' AND motivo IS NULL
),
com_conteudo AS (
  SELECT *, to_json(struct(pedido_id, lojista_id, data, valor, prazo_dias, vendedor_id, endereco_entrega_ref, registro_robbin_consultado)) AS _conteudo FROM lida
),
contada AS (
  -- A linha repetida por inteiro fica uma vez só; a mesma chave com conteúdo diferente vai para a quarentena.
  SELECT
    *,
    row_number() OVER (PARTITION BY pedido_id, _conteudo ORDER BY _parte, _linha) AS _ordem,
    size(collect_set(_conteudo) OVER (PARTITION BY pedido_id)) AS _versoes
  FROM com_conteudo
),
base AS (SELECT * FROM contada WHERE _ordem = 1)
SELECT
  pedido_id, lojista_id, data, valor, prazo_dias, vendedor_id, endereco_entrega_ref, registro_robbin_consultado,
  _valores, _arquivo, _parte, _linha, _impressao_da_base, _impressao_do_de_para,
  filter(array(
    CASE WHEN coalesce(_valores['pedido_id'] IS NULL OR pedido_id IS NOT NULL, false) THEN NULL ELSE 'pedido_id_legivel' END,
    CASE WHEN coalesce(_valores['pedido_id'] IS NOT NULL, false) THEN NULL ELSE 'pedido_id_preenchida' END,
    CASE WHEN coalesce(pedido_id IS NULL OR _versoes = 1, false) THEN NULL ELSE 'pedido_id_sem_repeticao' END,
    CASE WHEN coalesce(_valores['lojista_id'] IS NULL OR lojista_id IS NOT NULL, false) THEN NULL ELSE 'lojista_id_legivel' END,
    CASE WHEN coalesce(_valores['lojista_id'] IS NOT NULL, false) THEN NULL ELSE 'lojista_id_preenchida' END,
    CASE WHEN coalesce(lojista_id IS NULL OR _liga_lojista_id, false) THEN NULL ELSE 'lojista_id_liga_a_lojistas' END,
    CASE WHEN coalesce(_valores['data'] IS NULL OR data IS NOT NULL, false) THEN NULL ELSE 'data_legivel' END,
    CASE WHEN coalesce(_valores['data'] IS NOT NULL, false) THEN NULL ELSE 'data_preenchida' END,
    CASE WHEN coalesce(_valores['valor'] IS NULL OR valor IS NOT NULL, false) THEN NULL ELSE 'valor_legivel' END,
    CASE WHEN coalesce(_valores['prazo_dias'] IS NULL OR prazo_dias IS NOT NULL, false) THEN NULL ELSE 'prazo_dias_legivel' END,
    CASE WHEN coalesce(_valores['vendedor_id'] IS NULL OR vendedor_id IS NOT NULL, false) THEN NULL ELSE 'vendedor_id_legivel' END,
    CASE WHEN coalesce(_valores['endereco_entrega_ref'] IS NULL OR endereco_entrega_ref IS NOT NULL, false) THEN NULL ELSE 'endereco_entrega_ref_legivel' END,
    CASE WHEN coalesce(_valores['registro_robbin_consultado'] IS NULL OR registro_robbin_consultado IS NOT NULL, false) THEN NULL ELSE 'registro_robbin_consultado_legivel' END,
    CASE WHEN coalesce(_valores['registro_robbin_consultado'] IS NOT NULL, false) THEN NULL ELSE 'registro_robbin_consultado_preenchida' END
  ), m -> m IS NOT NULL) AS _motivos
FROM (
  SELECT t.pedido_id, t.lojista_id, t.data, t.valor, t.prazo_dias, t.vendedor_id, t.endereco_entrega_ref, t.registro_robbin_consultado, t._valores, t._arquivo, t._parte, t._linha, t._impressao_da_base, t._impressao_do_de_para, t._versoes,
    l_lojista_id._chave IS NOT NULL AS _liga_lojista_id
  FROM base t
  LEFT JOIN (SELECT DISTINCT lojista_id AS _chave FROM prata.lojistas) l_lojista_id
    ON l_lojista_id._chave = t.lojista_id
);

CREATE OR REFRESH MATERIALIZED VIEW prata.pedidos (
  CONSTRAINT colunas_do_contrato EXPECT (array_sort(map_keys(_valores)) = array('data', 'endereco_entrega_ref', 'lojista_id', 'pedido_id', 'prazo_dias', 'registro_robbin_consultado', 'valor', 'vendedor_id')) ON VIOLATION FAIL UPDATE,
  CONSTRAINT pedido_id_legivel EXPECT (NOT array_contains(_motivos, 'pedido_id_legivel')) ON VIOLATION DROP ROW,
  CONSTRAINT pedido_id_preenchida EXPECT (NOT array_contains(_motivos, 'pedido_id_preenchida')) ON VIOLATION DROP ROW,
  CONSTRAINT pedido_id_sem_repeticao EXPECT (NOT array_contains(_motivos, 'pedido_id_sem_repeticao')) ON VIOLATION DROP ROW,
  CONSTRAINT lojista_id_legivel EXPECT (NOT array_contains(_motivos, 'lojista_id_legivel')) ON VIOLATION DROP ROW,
  CONSTRAINT lojista_id_preenchida EXPECT (NOT array_contains(_motivos, 'lojista_id_preenchida')) ON VIOLATION DROP ROW,
  CONSTRAINT lojista_id_liga_a_lojistas EXPECT (NOT array_contains(_motivos, 'lojista_id_liga_a_lojistas')) ON VIOLATION DROP ROW,
  CONSTRAINT data_legivel EXPECT (NOT array_contains(_motivos, 'data_legivel')) ON VIOLATION DROP ROW,
  CONSTRAINT data_preenchida EXPECT (NOT array_contains(_motivos, 'data_preenchida')) ON VIOLATION DROP ROW,
  CONSTRAINT valor_legivel EXPECT (NOT array_contains(_motivos, 'valor_legivel')) ON VIOLATION DROP ROW,
  CONSTRAINT prazo_dias_legivel EXPECT (NOT array_contains(_motivos, 'prazo_dias_legivel')) ON VIOLATION DROP ROW,
  CONSTRAINT vendedor_id_legivel EXPECT (NOT array_contains(_motivos, 'vendedor_id_legivel')) ON VIOLATION DROP ROW,
  CONSTRAINT endereco_entrega_ref_legivel EXPECT (NOT array_contains(_motivos, 'endereco_entrega_ref_legivel')) ON VIOLATION DROP ROW,
  CONSTRAINT registro_robbin_consultado_legivel EXPECT (NOT array_contains(_motivos, 'registro_robbin_consultado_legivel')) ON VIOLATION DROP ROW,
  CONSTRAINT registro_robbin_consultado_preenchida EXPECT (NOT array_contains(_motivos, 'registro_robbin_consultado_preenchida')) ON VIOLATION DROP ROW
)
COMMENT 'Prata: Um pedido de crédito. No formato interno, conferido pelas expectativas (C22, C28).'
AS SELECT * FROM conferida_pedidos;

CREATE OR REFRESH MATERIALIZED VIEW ouro.pedidos (
  pedido_id STRING COMMENT 'Identifica o pedido.',
  lojista_id STRING COMMENT 'O lojista que pede.',
  data DATE COMMENT 'Data do pedido. É a data de corte: nada depois dela entra na análise (D9).',
  valor DECIMAL(18, 2) COMMENT 'Valor pedido.',
  prazo_dias BIGINT COMMENT 'Prazo pedido para pagar.',
  vendedor_id STRING COMMENT 'O vendedor que fez o pedido (o mesmo código de vendedor_que_trouxe).',
  endereco_entrega_ref STRING COMMENT 'Código do endereço de entrega deste pedido, calculado como o das compras.',
  registro_robbin_consultado BOOLEAN COMMENT 'Verdadeiro: o registro de créditos da Robbin foi consultado, e o que veio está nas tabelas da Robbin, mesmo que seja nada. Falso: não se sabe se o lojista tem créditos (D15).',
  _arquivo STRING COMMENT 'O arquivo da base de onde a linha veio.',
  _parte INT COMMENT 'A parte do de-para que fez a linha.',
  _linha INT COMMENT 'A linha no arquivo da base (o cabeçalho é a linha 1).',
  _impressao_da_base STRING COMMENT 'A versão da base.',
  _impressao_do_de_para STRING COMMENT 'A versão do de-para.'
)
COMMENT 'Ouro: Um pedido de crédito. Só dados, organizados por lojista (C18).'
AS SELECT t.pedido_id, t.lojista_id, t.data, t.valor, t.prazo_dias, t.vendedor_id, t.endereco_entrega_ref, t.registro_robbin_consultado, t._arquivo, t._parte, t._linha, t._impressao_da_base, t._impressao_do_de_para
FROM prata.pedidos t;

-- pedido_produtos: Um produto (ou categoria) do pedido de crédito.
CREATE TEMPORARY VIEW conferida_pedido_produtos AS
WITH lida AS (
  SELECT
    _valores['pedido_id'] AS pedido_id,
    _valores['categoria'] AS categoria,
    CASE WHEN _valores['valor'] RLIKE '^-?[0-9]+([.][0-9]{1,2})?$' THEN CAST(_valores['valor'] AS DECIMAL(18, 2)) END AS valor,
    _valores, _arquivo, _parte, _linha, _impressao_da_base, _impressao_do_de_para
  FROM entrada_da_prata
  WHERE tabela = 'pedido_produtos' AND motivo IS NULL
),
base AS (SELECT * FROM lida)
SELECT
  pedido_id, categoria, valor,
  _valores, _arquivo, _parte, _linha, _impressao_da_base, _impressao_do_de_para,
  filter(array(
    CASE WHEN coalesce(_valores['pedido_id'] IS NULL OR pedido_id IS NOT NULL, false) THEN NULL ELSE 'pedido_id_legivel' END,
    CASE WHEN coalesce(_valores['pedido_id'] IS NOT NULL, false) THEN NULL ELSE 'pedido_id_preenchida' END,
    CASE WHEN coalesce(pedido_id IS NULL OR _liga_pedido_id, false) THEN NULL ELSE 'pedido_id_liga_a_pedidos' END,
    CASE WHEN coalesce(_valores['categoria'] IS NULL OR categoria IS NOT NULL, false) THEN NULL ELSE 'categoria_legivel' END,
    CASE WHEN coalesce(_valores['categoria'] IS NOT NULL, false) THEN NULL ELSE 'categoria_preenchida' END,
    CASE WHEN coalesce(categoria IS NULL OR categoria IN ('pneus_de_passeio_e_camionete', 'pneus_de_moto', 'pneus_de_carga', 'pneus_agricolas_e_fora_de_estrada', 'camaras_protetores_e_acessorios', 'rodas', 'reposicao_rapida', 'reposicao_lenta'), false) THEN NULL ELSE 'categoria_na_lista' END,
    CASE WHEN coalesce(_valores['valor'] IS NULL OR valor IS NOT NULL, false) THEN NULL ELSE 'valor_legivel' END,
    CASE WHEN coalesce(_valores['valor'] IS NOT NULL, false) THEN NULL ELSE 'valor_preenchida' END
  ), m -> m IS NOT NULL) AS _motivos
FROM (
  SELECT t.pedido_id, t.categoria, t.valor, t._valores, t._arquivo, t._parte, t._linha, t._impressao_da_base, t._impressao_do_de_para,
    l_pedido_id._chave IS NOT NULL AS _liga_pedido_id
  FROM base t
  LEFT JOIN (SELECT DISTINCT pedido_id AS _chave FROM prata.pedidos) l_pedido_id
    ON l_pedido_id._chave = t.pedido_id
);

CREATE OR REFRESH MATERIALIZED VIEW prata.pedido_produtos (
  CONSTRAINT colunas_do_contrato EXPECT (array_sort(map_keys(_valores)) = array('categoria', 'pedido_id', 'valor')) ON VIOLATION FAIL UPDATE,
  CONSTRAINT pedido_id_legivel EXPECT (NOT array_contains(_motivos, 'pedido_id_legivel')) ON VIOLATION DROP ROW,
  CONSTRAINT pedido_id_preenchida EXPECT (NOT array_contains(_motivos, 'pedido_id_preenchida')) ON VIOLATION DROP ROW,
  CONSTRAINT pedido_id_liga_a_pedidos EXPECT (NOT array_contains(_motivos, 'pedido_id_liga_a_pedidos')) ON VIOLATION DROP ROW,
  CONSTRAINT categoria_legivel EXPECT (NOT array_contains(_motivos, 'categoria_legivel')) ON VIOLATION DROP ROW,
  CONSTRAINT categoria_preenchida EXPECT (NOT array_contains(_motivos, 'categoria_preenchida')) ON VIOLATION DROP ROW,
  CONSTRAINT categoria_na_lista EXPECT (NOT array_contains(_motivos, 'categoria_na_lista')) ON VIOLATION DROP ROW,
  CONSTRAINT valor_legivel EXPECT (NOT array_contains(_motivos, 'valor_legivel')) ON VIOLATION DROP ROW,
  CONSTRAINT valor_preenchida EXPECT (NOT array_contains(_motivos, 'valor_preenchida')) ON VIOLATION DROP ROW
)
COMMENT 'Prata: Um produto (ou categoria) do pedido de crédito. No formato interno, conferido pelas expectativas (C22, C28).'
AS SELECT * FROM conferida_pedido_produtos;

CREATE OR REFRESH MATERIALIZED VIEW ouro.pedido_produtos (
  lojista_id STRING COMMENT 'O lojista, achado por pedido_id em pedidos (C18).',
  pedido_id STRING COMMENT 'O pedido.',
  categoria STRING COMMENT 'A categoria do produto pedido.',
  valor DECIMAL(18, 2) COMMENT 'Valor do produto no pedido.',
  _arquivo STRING COMMENT 'O arquivo da base de onde a linha veio.',
  _parte INT COMMENT 'A parte do de-para que fez a linha.',
  _linha INT COMMENT 'A linha no arquivo da base (o cabeçalho é a linha 1).',
  _impressao_da_base STRING COMMENT 'A versão da base.',
  _impressao_do_de_para STRING COMMENT 'A versão do de-para.'
)
COMMENT 'Ouro: Um produto (ou categoria) do pedido de crédito. Só dados, organizados por lojista (C18).'
AS SELECT p.lojista_id, t.pedido_id, t.categoria, t.valor, t._arquivo, t._parte, t._linha, t._impressao_da_base, t._impressao_do_de_para
FROM prata.pedido_produtos t
LEFT JOIN (SELECT DISTINCT pedido_id, lojista_id FROM prata.pedidos) p
  ON p.pedido_id = t.pedido_id;

-- conversas: A conversa do vendedor sobre um pedido, com as mensagens em ordem.
CREATE TEMPORARY VIEW conferida_conversas AS
WITH lida AS (
  SELECT
    _valores['pedido_id'] AS pedido_id,
    _valores['texto'] AS texto,
    _valores, _arquivo, _parte, _linha, _impressao_da_base, _impressao_do_de_para
  FROM entrada_da_prata
  WHERE tabela = 'conversas' AND motivo IS NULL
),
base AS (SELECT * FROM lida)
SELECT
  pedido_id, texto,
  _valores, _arquivo, _parte, _linha, _impressao_da_base, _impressao_do_de_para,
  filter(array(
    CASE WHEN coalesce(_valores['pedido_id'] IS NULL OR pedido_id IS NOT NULL, false) THEN NULL ELSE 'pedido_id_legivel' END,
    CASE WHEN coalesce(_valores['pedido_id'] IS NOT NULL, false) THEN NULL ELSE 'pedido_id_preenchida' END,
    CASE WHEN coalesce(pedido_id IS NULL OR _liga_pedido_id, false) THEN NULL ELSE 'pedido_id_liga_a_pedidos' END,
    CASE WHEN coalesce(_valores['texto'] IS NULL OR texto IS NOT NULL, false) THEN NULL ELSE 'texto_legivel' END,
    CASE WHEN coalesce(_valores['texto'] IS NOT NULL, false) THEN NULL ELSE 'texto_preenchida' END
  ), m -> m IS NOT NULL) AS _motivos
FROM (
  SELECT t.pedido_id, t.texto, t._valores, t._arquivo, t._parte, t._linha, t._impressao_da_base, t._impressao_do_de_para,
    l_pedido_id._chave IS NOT NULL AS _liga_pedido_id
  FROM base t
  LEFT JOIN (SELECT DISTINCT pedido_id AS _chave FROM prata.pedidos) l_pedido_id
    ON l_pedido_id._chave = t.pedido_id
);

CREATE OR REFRESH MATERIALIZED VIEW prata.conversas (
  CONSTRAINT colunas_do_contrato EXPECT (array_sort(map_keys(_valores)) = array('pedido_id', 'texto')) ON VIOLATION FAIL UPDATE,
  CONSTRAINT pedido_id_legivel EXPECT (NOT array_contains(_motivos, 'pedido_id_legivel')) ON VIOLATION DROP ROW,
  CONSTRAINT pedido_id_preenchida EXPECT (NOT array_contains(_motivos, 'pedido_id_preenchida')) ON VIOLATION DROP ROW,
  CONSTRAINT pedido_id_liga_a_pedidos EXPECT (NOT array_contains(_motivos, 'pedido_id_liga_a_pedidos')) ON VIOLATION DROP ROW,
  CONSTRAINT texto_legivel EXPECT (NOT array_contains(_motivos, 'texto_legivel')) ON VIOLATION DROP ROW,
  CONSTRAINT texto_preenchida EXPECT (NOT array_contains(_motivos, 'texto_preenchida')) ON VIOLATION DROP ROW
)
COMMENT 'Prata: A conversa do vendedor sobre um pedido, com as mensagens em ordem. No formato interno, conferido pelas expectativas (C22, C28).'
AS SELECT * FROM conferida_conversas;

CREATE OR REFRESH MATERIALIZED VIEW ouro.conversas (
  lojista_id STRING COMMENT 'O lojista, achado por pedido_id em pedidos (C18).',
  pedido_id STRING COMMENT 'O pedido.',
  texto STRING COMMENT 'As mensagens do vendedor, como foram escritas, em ordem.',
  _arquivo STRING COMMENT 'O arquivo da base de onde a linha veio.',
  _parte INT COMMENT 'A parte do de-para que fez a linha.',
  _linha INT COMMENT 'A linha no arquivo da base (o cabeçalho é a linha 1).',
  _impressao_da_base STRING COMMENT 'A versão da base.',
  _impressao_do_de_para STRING COMMENT 'A versão do de-para.'
)
COMMENT 'Ouro: A conversa do vendedor sobre um pedido, com as mensagens em ordem. Só dados, organizados por lojista (C18).'
AS SELECT p.lojista_id, t.pedido_id, t.texto, t._arquivo, t._parte, t._linha, t._impressao_da_base, t._impressao_do_de_para
FROM prata.conversas t
LEFT JOIN (SELECT DISTINCT pedido_id, lojista_id FROM prata.pedidos) p
  ON p.pedido_id = t.pedido_id;

-- declaracoes: Um pedido anterior de um vendedor em que ele declarou algo sobre o cliente.
CREATE TEMPORARY VIEW conferida_declaracoes AS
WITH lida AS (
  SELECT
    _valores['vendedor_id'] AS vendedor_id,
    CASE WHEN _valores['data'] RLIKE '^[0-9]{4}-[0-9]{2}-[0-9]{2}$' THEN CAST(try_to_timestamp(_valores['data'], 'yyyy-MM-dd') AS DATE) END AS data,
    CASE _valores['desmentida'] WHEN 'true' THEN true WHEN 'false' THEN false END AS desmentida,
    _valores, _arquivo, _parte, _linha, _impressao_da_base, _impressao_do_de_para
  FROM entrada_da_prata
  WHERE tabela = 'declaracoes' AND motivo IS NULL
),
base AS (SELECT * FROM lida)
SELECT
  vendedor_id, data, desmentida,
  _valores, _arquivo, _parte, _linha, _impressao_da_base, _impressao_do_de_para,
  filter(array(
    CASE WHEN coalesce(_valores['vendedor_id'] IS NULL OR vendedor_id IS NOT NULL, false) THEN NULL ELSE 'vendedor_id_legivel' END,
    CASE WHEN coalesce(_valores['vendedor_id'] IS NOT NULL, false) THEN NULL ELSE 'vendedor_id_preenchida' END,
    CASE WHEN coalesce(_valores['data'] IS NULL OR data IS NOT NULL, false) THEN NULL ELSE 'data_legivel' END,
    CASE WHEN coalesce(_valores['data'] IS NOT NULL, false) THEN NULL ELSE 'data_preenchida' END,
    CASE WHEN coalesce(_valores['desmentida'] IS NULL OR desmentida IS NOT NULL, false) THEN NULL ELSE 'desmentida_legivel' END,
    CASE WHEN coalesce(_valores['desmentida'] IS NOT NULL, false) THEN NULL ELSE 'desmentida_preenchida' END
  ), m -> m IS NOT NULL) AS _motivos
FROM (
  SELECT t.vendedor_id, t.data, t.desmentida, t._valores, t._arquivo, t._parte, t._linha, t._impressao_da_base, t._impressao_do_de_para
  FROM base t
);

CREATE OR REFRESH MATERIALIZED VIEW prata.declaracoes (
  CONSTRAINT colunas_do_contrato EXPECT (array_sort(map_keys(_valores)) = array('data', 'desmentida', 'vendedor_id')) ON VIOLATION FAIL UPDATE,
  CONSTRAINT vendedor_id_legivel EXPECT (NOT array_contains(_motivos, 'vendedor_id_legivel')) ON VIOLATION DROP ROW,
  CONSTRAINT vendedor_id_preenchida EXPECT (NOT array_contains(_motivos, 'vendedor_id_preenchida')) ON VIOLATION DROP ROW,
  CONSTRAINT data_legivel EXPECT (NOT array_contains(_motivos, 'data_legivel')) ON VIOLATION DROP ROW,
  CONSTRAINT data_preenchida EXPECT (NOT array_contains(_motivos, 'data_preenchida')) ON VIOLATION DROP ROW,
  CONSTRAINT desmentida_legivel EXPECT (NOT array_contains(_motivos, 'desmentida_legivel')) ON VIOLATION DROP ROW,
  CONSTRAINT desmentida_preenchida EXPECT (NOT array_contains(_motivos, 'desmentida_preenchida')) ON VIOLATION DROP ROW
)
COMMENT 'Prata: Um pedido anterior de um vendedor em que ele declarou algo sobre o cliente. No formato interno, conferido pelas expectativas (C22, C28).'
AS SELECT * FROM conferida_declaracoes;

CREATE OR REFRESH MATERIALIZED VIEW ouro.declaracoes (
  vendedor_id STRING COMMENT 'O vendedor.',
  data DATE COMMENT 'Data do pedido anterior.',
  desmentida BOOLEAN COMMENT 'Se a base desmentiu algo que ele declarou naquele pedido.',
  _arquivo STRING COMMENT 'O arquivo da base de onde a linha veio.',
  _parte INT COMMENT 'A parte do de-para que fez a linha.',
  _linha INT COMMENT 'A linha no arquivo da base (o cabeçalho é a linha 1).',
  _impressao_da_base STRING COMMENT 'A versão da base.',
  _impressao_do_de_para STRING COMMENT 'A versão do de-para.'
)
COMMENT 'Ouro: Um pedido anterior de um vendedor em que ele declarou algo sobre o cliente. Só dados, organizados por lojista (C18).'
AS SELECT t.vendedor_id, t.data, t.desmentida, t._arquivo, t._parte, t._linha, t._impressao_da_base, t._impressao_do_de_para
FROM prata.declaracoes t;

-- autorizados_recebiveis: Um mês da agenda de recebíveis de cartão do lojista, ligado a um pedido.
CREATE TEMPORARY VIEW conferida_autorizados_recebiveis AS
WITH lida AS (
  SELECT
    _valores['pedido_id'] AS pedido_id,
    CASE WHEN _valores['mes'] RLIKE '^[0-9]{4}-(0[1-9]|1[0-2])$' THEN _valores['mes'] END AS mes,
    CASE WHEN _valores['valor'] RLIKE '^-?[0-9]+([.][0-9]{1,2})?$' THEN CAST(_valores['valor'] AS DECIMAL(18, 2)) END AS valor,
    _valores, _arquivo, _parte, _linha, _impressao_da_base, _impressao_do_de_para
  FROM entrada_da_prata
  WHERE tabela = 'autorizados_recebiveis' AND motivo IS NULL
),
base AS (SELECT * FROM lida)
SELECT
  pedido_id, mes, valor,
  _valores, _arquivo, _parte, _linha, _impressao_da_base, _impressao_do_de_para,
  filter(array(
    CASE WHEN coalesce(_valores['pedido_id'] IS NULL OR pedido_id IS NOT NULL, false) THEN NULL ELSE 'pedido_id_legivel' END,
    CASE WHEN coalesce(_valores['pedido_id'] IS NOT NULL, false) THEN NULL ELSE 'pedido_id_preenchida' END,
    CASE WHEN coalesce(pedido_id IS NULL OR _liga_pedido_id, false) THEN NULL ELSE 'pedido_id_liga_a_pedidos' END,
    CASE WHEN coalesce(_valores['mes'] IS NULL OR mes IS NOT NULL, false) THEN NULL ELSE 'mes_legivel' END,
    CASE WHEN coalesce(_valores['mes'] IS NOT NULL, false) THEN NULL ELSE 'mes_preenchida' END,
    CASE WHEN coalesce(_valores['valor'] IS NULL OR valor IS NOT NULL, false) THEN NULL ELSE 'valor_legivel' END,
    CASE WHEN coalesce(_valores['valor'] IS NOT NULL, false) THEN NULL ELSE 'valor_preenchida' END
  ), m -> m IS NOT NULL) AS _motivos
FROM (
  SELECT t.pedido_id, t.mes, t.valor, t._valores, t._arquivo, t._parte, t._linha, t._impressao_da_base, t._impressao_do_de_para,
    l_pedido_id._chave IS NOT NULL AS _liga_pedido_id
  FROM base t
  LEFT JOIN (SELECT DISTINCT pedido_id AS _chave FROM prata.pedidos) l_pedido_id
    ON l_pedido_id._chave = t.pedido_id
);

CREATE OR REFRESH MATERIALIZED VIEW prata.autorizados_recebiveis (
  CONSTRAINT colunas_do_contrato EXPECT (array_sort(map_keys(_valores)) = array('mes', 'pedido_id', 'valor')) ON VIOLATION FAIL UPDATE,
  CONSTRAINT pedido_id_legivel EXPECT (NOT array_contains(_motivos, 'pedido_id_legivel')) ON VIOLATION DROP ROW,
  CONSTRAINT pedido_id_preenchida EXPECT (NOT array_contains(_motivos, 'pedido_id_preenchida')) ON VIOLATION DROP ROW,
  CONSTRAINT pedido_id_liga_a_pedidos EXPECT (NOT array_contains(_motivos, 'pedido_id_liga_a_pedidos')) ON VIOLATION DROP ROW,
  CONSTRAINT mes_legivel EXPECT (NOT array_contains(_motivos, 'mes_legivel')) ON VIOLATION DROP ROW,
  CONSTRAINT mes_preenchida EXPECT (NOT array_contains(_motivos, 'mes_preenchida')) ON VIOLATION DROP ROW,
  CONSTRAINT valor_legivel EXPECT (NOT array_contains(_motivos, 'valor_legivel')) ON VIOLATION DROP ROW,
  CONSTRAINT valor_preenchida EXPECT (NOT array_contains(_motivos, 'valor_preenchida')) ON VIOLATION DROP ROW
)
COMMENT 'Prata: Um mês da agenda de recebíveis de cartão do lojista, ligado a um pedido. No formato interno, conferido pelas expectativas (C22, C28).'
AS SELECT * FROM conferida_autorizados_recebiveis;

CREATE OR REFRESH MATERIALIZED VIEW ouro.autorizados_recebiveis (
  lojista_id STRING COMMENT 'O lojista, achado por pedido_id em pedidos (C18).',
  pedido_id STRING COMMENT 'O pedido.',
  mes STRING COMMENT 'O mês das vendas (quando a agenda não traz a data da venda, a data mais próxima dela).',
  valor DECIMAL(18, 2) COMMENT 'Total de vendas no cartão no mês.',
  _arquivo STRING COMMENT 'O arquivo da base de onde a linha veio.',
  _parte INT COMMENT 'A parte do de-para que fez a linha.',
  _linha INT COMMENT 'A linha no arquivo da base (o cabeçalho é a linha 1).',
  _impressao_da_base STRING COMMENT 'A versão da base.',
  _impressao_do_de_para STRING COMMENT 'A versão do de-para.'
)
COMMENT 'Ouro: Um mês da agenda de recebíveis de cartão do lojista, ligado a um pedido. Só dados, organizados por lojista (C18).'
AS SELECT p.lojista_id, t.pedido_id, t.mes, t.valor, t._arquivo, t._parte, t._linha, t._impressao_da_base, t._impressao_do_de_para
FROM prata.autorizados_recebiveis t
LEFT JOIN (SELECT DISTINCT pedido_id, lojista_id FROM prata.pedidos) p
  ON p.pedido_id = t.pedido_id;

-- autorizados_scr: A dívida da empresa no sistema financeiro, na data de um pedido.
CREATE TEMPORARY VIEW conferida_autorizados_scr AS
WITH lida AS (
  SELECT
    _valores['pedido_id'] AS pedido_id,
    CASE WHEN _valores['divida_total'] RLIKE '^-?[0-9]+([.][0-9]{1,2})?$' THEN CAST(_valores['divida_total'] AS DECIMAL(18, 2)) END AS divida_total,
    CASE WHEN _valores['divida_vencida_30'] RLIKE '^-?[0-9]+([.][0-9]{1,2})?$' THEN CAST(_valores['divida_vencida_30'] AS DECIMAL(18, 2)) END AS divida_vencida_30,
    _valores, _arquivo, _parte, _linha, _impressao_da_base, _impressao_do_de_para
  FROM entrada_da_prata
  WHERE tabela = 'autorizados_scr' AND motivo IS NULL
),
base AS (SELECT * FROM lida)
SELECT
  pedido_id, divida_total, divida_vencida_30,
  _valores, _arquivo, _parte, _linha, _impressao_da_base, _impressao_do_de_para,
  filter(array(
    CASE WHEN coalesce(_valores['pedido_id'] IS NULL OR pedido_id IS NOT NULL, false) THEN NULL ELSE 'pedido_id_legivel' END,
    CASE WHEN coalesce(_valores['pedido_id'] IS NOT NULL, false) THEN NULL ELSE 'pedido_id_preenchida' END,
    CASE WHEN coalesce(pedido_id IS NULL OR _liga_pedido_id, false) THEN NULL ELSE 'pedido_id_liga_a_pedidos' END,
    CASE WHEN coalesce(_valores['divida_total'] IS NULL OR divida_total IS NOT NULL, false) THEN NULL ELSE 'divida_total_legivel' END,
    CASE WHEN coalesce(_valores['divida_total'] IS NOT NULL, false) THEN NULL ELSE 'divida_total_preenchida' END,
    CASE WHEN coalesce(_valores['divida_vencida_30'] IS NULL OR divida_vencida_30 IS NOT NULL, false) THEN NULL ELSE 'divida_vencida_30_legivel' END,
    CASE WHEN coalesce(_valores['divida_vencida_30'] IS NOT NULL, false) THEN NULL ELSE 'divida_vencida_30_preenchida' END
  ), m -> m IS NOT NULL) AS _motivos
FROM (
  SELECT t.pedido_id, t.divida_total, t.divida_vencida_30, t._valores, t._arquivo, t._parte, t._linha, t._impressao_da_base, t._impressao_do_de_para,
    l_pedido_id._chave IS NOT NULL AS _liga_pedido_id
  FROM base t
  LEFT JOIN (SELECT DISTINCT pedido_id AS _chave FROM prata.pedidos) l_pedido_id
    ON l_pedido_id._chave = t.pedido_id
);

CREATE OR REFRESH MATERIALIZED VIEW prata.autorizados_scr (
  CONSTRAINT colunas_do_contrato EXPECT (array_sort(map_keys(_valores)) = array('divida_total', 'divida_vencida_30', 'pedido_id')) ON VIOLATION FAIL UPDATE,
  CONSTRAINT pedido_id_legivel EXPECT (NOT array_contains(_motivos, 'pedido_id_legivel')) ON VIOLATION DROP ROW,
  CONSTRAINT pedido_id_preenchida EXPECT (NOT array_contains(_motivos, 'pedido_id_preenchida')) ON VIOLATION DROP ROW,
  CONSTRAINT pedido_id_liga_a_pedidos EXPECT (NOT array_contains(_motivos, 'pedido_id_liga_a_pedidos')) ON VIOLATION DROP ROW,
  CONSTRAINT divida_total_legivel EXPECT (NOT array_contains(_motivos, 'divida_total_legivel')) ON VIOLATION DROP ROW,
  CONSTRAINT divida_total_preenchida EXPECT (NOT array_contains(_motivos, 'divida_total_preenchida')) ON VIOLATION DROP ROW,
  CONSTRAINT divida_vencida_30_legivel EXPECT (NOT array_contains(_motivos, 'divida_vencida_30_legivel')) ON VIOLATION DROP ROW,
  CONSTRAINT divida_vencida_30_preenchida EXPECT (NOT array_contains(_motivos, 'divida_vencida_30_preenchida')) ON VIOLATION DROP ROW
)
COMMENT 'Prata: A dívida da empresa no sistema financeiro, na data de um pedido. No formato interno, conferido pelas expectativas (C22, C28).'
AS SELECT * FROM conferida_autorizados_scr;

CREATE OR REFRESH MATERIALIZED VIEW ouro.autorizados_scr (
  lojista_id STRING COMMENT 'O lojista, achado por pedido_id em pedidos (C18).',
  pedido_id STRING COMMENT 'O pedido.',
  divida_total DECIMAL(18, 2) COMMENT 'Dívida total da empresa no sistema financeiro.',
  divida_vencida_30 DECIMAL(18, 2) COMMENT 'Parte da dívida vencida há 30 dias ou mais.',
  _arquivo STRING COMMENT 'O arquivo da base de onde a linha veio.',
  _parte INT COMMENT 'A parte do de-para que fez a linha.',
  _linha INT COMMENT 'A linha no arquivo da base (o cabeçalho é a linha 1).',
  _impressao_da_base STRING COMMENT 'A versão da base.',
  _impressao_do_de_para STRING COMMENT 'A versão do de-para.'
)
COMMENT 'Ouro: A dívida da empresa no sistema financeiro, na data de um pedido. Só dados, organizados por lojista (C18).'
AS SELECT p.lojista_id, t.pedido_id, t.divida_total, t.divida_vencida_30, t._arquivo, t._parte, t._linha, t._impressao_da_base, t._impressao_do_de_para
FROM prata.autorizados_scr t
LEFT JOIN (SELECT DISTINCT pedido_id, lojista_id FROM prata.pedidos) p
  ON p.pedido_id = t.pedido_id;

-- autorizados_open_finance: O saldo de um dia da conta da empresa, ligado a um pedido.
CREATE TEMPORARY VIEW conferida_autorizados_open_finance AS
WITH lida AS (
  SELECT
    _valores['pedido_id'] AS pedido_id,
    CASE WHEN _valores['data'] RLIKE '^[0-9]{4}-[0-9]{2}-[0-9]{2}$' THEN CAST(try_to_timestamp(_valores['data'], 'yyyy-MM-dd') AS DATE) END AS data,
    CASE WHEN _valores['saldo'] RLIKE '^-?[0-9]+([.][0-9]{1,2})?$' THEN CAST(_valores['saldo'] AS DECIMAL(18, 2)) END AS saldo,
    _valores, _arquivo, _parte, _linha, _impressao_da_base, _impressao_do_de_para
  FROM entrada_da_prata
  WHERE tabela = 'autorizados_open_finance' AND motivo IS NULL
),
base AS (SELECT * FROM lida)
SELECT
  pedido_id, data, saldo,
  _valores, _arquivo, _parte, _linha, _impressao_da_base, _impressao_do_de_para,
  filter(array(
    CASE WHEN coalesce(_valores['pedido_id'] IS NULL OR pedido_id IS NOT NULL, false) THEN NULL ELSE 'pedido_id_legivel' END,
    CASE WHEN coalesce(_valores['pedido_id'] IS NOT NULL, false) THEN NULL ELSE 'pedido_id_preenchida' END,
    CASE WHEN coalesce(pedido_id IS NULL OR _liga_pedido_id, false) THEN NULL ELSE 'pedido_id_liga_a_pedidos' END,
    CASE WHEN coalesce(_valores['data'] IS NULL OR data IS NOT NULL, false) THEN NULL ELSE 'data_legivel' END,
    CASE WHEN coalesce(_valores['data'] IS NOT NULL, false) THEN NULL ELSE 'data_preenchida' END,
    CASE WHEN coalesce(_valores['saldo'] IS NULL OR saldo IS NOT NULL, false) THEN NULL ELSE 'saldo_legivel' END,
    CASE WHEN coalesce(_valores['saldo'] IS NOT NULL, false) THEN NULL ELSE 'saldo_preenchida' END
  ), m -> m IS NOT NULL) AS _motivos
FROM (
  SELECT t.pedido_id, t.data, t.saldo, t._valores, t._arquivo, t._parte, t._linha, t._impressao_da_base, t._impressao_do_de_para,
    l_pedido_id._chave IS NOT NULL AS _liga_pedido_id
  FROM base t
  LEFT JOIN (SELECT DISTINCT pedido_id AS _chave FROM prata.pedidos) l_pedido_id
    ON l_pedido_id._chave = t.pedido_id
);

CREATE OR REFRESH MATERIALIZED VIEW prata.autorizados_open_finance (
  CONSTRAINT colunas_do_contrato EXPECT (array_sort(map_keys(_valores)) = array('data', 'pedido_id', 'saldo')) ON VIOLATION FAIL UPDATE,
  CONSTRAINT pedido_id_legivel EXPECT (NOT array_contains(_motivos, 'pedido_id_legivel')) ON VIOLATION DROP ROW,
  CONSTRAINT pedido_id_preenchida EXPECT (NOT array_contains(_motivos, 'pedido_id_preenchida')) ON VIOLATION DROP ROW,
  CONSTRAINT pedido_id_liga_a_pedidos EXPECT (NOT array_contains(_motivos, 'pedido_id_liga_a_pedidos')) ON VIOLATION DROP ROW,
  CONSTRAINT data_legivel EXPECT (NOT array_contains(_motivos, 'data_legivel')) ON VIOLATION DROP ROW,
  CONSTRAINT data_preenchida EXPECT (NOT array_contains(_motivos, 'data_preenchida')) ON VIOLATION DROP ROW,
  CONSTRAINT saldo_legivel EXPECT (NOT array_contains(_motivos, 'saldo_legivel')) ON VIOLATION DROP ROW,
  CONSTRAINT saldo_preenchida EXPECT (NOT array_contains(_motivos, 'saldo_preenchida')) ON VIOLATION DROP ROW
)
COMMENT 'Prata: O saldo de um dia da conta da empresa, ligado a um pedido. No formato interno, conferido pelas expectativas (C22, C28).'
AS SELECT * FROM conferida_autorizados_open_finance;

CREATE OR REFRESH MATERIALIZED VIEW ouro.autorizados_open_finance (
  lojista_id STRING COMMENT 'O lojista, achado por pedido_id em pedidos (C18).',
  pedido_id STRING COMMENT 'O pedido.',
  data DATE COMMENT 'O dia.',
  saldo DECIMAL(18, 2) COMMENT 'Saldo da conta no fim do dia.',
  _arquivo STRING COMMENT 'O arquivo da base de onde a linha veio.',
  _parte INT COMMENT 'A parte do de-para que fez a linha.',
  _linha INT COMMENT 'A linha no arquivo da base (o cabeçalho é a linha 1).',
  _impressao_da_base STRING COMMENT 'A versão da base.',
  _impressao_do_de_para STRING COMMENT 'A versão do de-para.'
)
COMMENT 'Ouro: O saldo de um dia da conta da empresa, ligado a um pedido. Só dados, organizados por lojista (C18).'
AS SELECT p.lojista_id, t.pedido_id, t.data, t.saldo, t._arquivo, t._parte, t._linha, t._impressao_da_base, t._impressao_do_de_para
FROM prata.autorizados_open_finance t
LEFT JOIN (SELECT DISTINCT pedido_id, lojista_id FROM prata.pedidos) p
  ON p.pedido_id = t.pedido_id;

-- autorizados_notas_fiscais: Um item de uma nota fiscal de entrada do lojista, de qualquer fornecedor, ligado a um pedido.
CREATE TEMPORARY VIEW conferida_autorizados_notas_fiscais AS
WITH lida AS (
  SELECT
    _valores['pedido_id'] AS pedido_id,
    CASE WHEN _valores['data'] RLIKE '^[0-9]{4}-[0-9]{2}-[0-9]{2}$' THEN CAST(try_to_timestamp(_valores['data'], 'yyyy-MM-dd') AS DATE) END AS data,
    _valores['categoria'] AS categoria,
    CASE WHEN _valores['valor'] RLIKE '^-?[0-9]+([.][0-9]{1,2})?$' THEN CAST(_valores['valor'] AS DECIMAL(18, 2)) END AS valor,
    _valores, _arquivo, _parte, _linha, _impressao_da_base, _impressao_do_de_para
  FROM entrada_da_prata
  WHERE tabela = 'autorizados_notas_fiscais' AND motivo IS NULL
),
base AS (SELECT * FROM lida)
SELECT
  pedido_id, data, categoria, valor,
  _valores, _arquivo, _parte, _linha, _impressao_da_base, _impressao_do_de_para,
  filter(array(
    CASE WHEN coalesce(_valores['pedido_id'] IS NULL OR pedido_id IS NOT NULL, false) THEN NULL ELSE 'pedido_id_legivel' END,
    CASE WHEN coalesce(_valores['pedido_id'] IS NOT NULL, false) THEN NULL ELSE 'pedido_id_preenchida' END,
    CASE WHEN coalesce(pedido_id IS NULL OR _liga_pedido_id, false) THEN NULL ELSE 'pedido_id_liga_a_pedidos' END,
    CASE WHEN coalesce(_valores['data'] IS NULL OR data IS NOT NULL, false) THEN NULL ELSE 'data_legivel' END,
    CASE WHEN coalesce(_valores['data'] IS NOT NULL, false) THEN NULL ELSE 'data_preenchida' END,
    CASE WHEN coalesce(_valores['categoria'] IS NULL OR categoria IS NOT NULL, false) THEN NULL ELSE 'categoria_legivel' END,
    CASE WHEN coalesce(_valores['categoria'] IS NOT NULL, false) THEN NULL ELSE 'categoria_preenchida' END,
    CASE WHEN coalesce(categoria IS NULL OR categoria IN ('pneus_de_passeio_e_camionete', 'pneus_de_moto', 'pneus_de_carga', 'pneus_agricolas_e_fora_de_estrada', 'camaras_protetores_e_acessorios', 'rodas', 'reposicao_rapida', 'reposicao_lenta'), false) THEN NULL ELSE 'categoria_na_lista' END,
    CASE WHEN coalesce(_valores['valor'] IS NULL OR valor IS NOT NULL, false) THEN NULL ELSE 'valor_legivel' END,
    CASE WHEN coalesce(_valores['valor'] IS NOT NULL, false) THEN NULL ELSE 'valor_preenchida' END
  ), m -> m IS NOT NULL) AS _motivos
FROM (
  SELECT t.pedido_id, t.data, t.categoria, t.valor, t._valores, t._arquivo, t._parte, t._linha, t._impressao_da_base, t._impressao_do_de_para,
    l_pedido_id._chave IS NOT NULL AS _liga_pedido_id
  FROM base t
  LEFT JOIN (SELECT DISTINCT pedido_id AS _chave FROM prata.pedidos) l_pedido_id
    ON l_pedido_id._chave = t.pedido_id
);

CREATE OR REFRESH MATERIALIZED VIEW prata.autorizados_notas_fiscais (
  CONSTRAINT colunas_do_contrato EXPECT (array_sort(map_keys(_valores)) = array('categoria', 'data', 'pedido_id', 'valor')) ON VIOLATION FAIL UPDATE,
  CONSTRAINT pedido_id_legivel EXPECT (NOT array_contains(_motivos, 'pedido_id_legivel')) ON VIOLATION DROP ROW,
  CONSTRAINT pedido_id_preenchida EXPECT (NOT array_contains(_motivos, 'pedido_id_preenchida')) ON VIOLATION DROP ROW,
  CONSTRAINT pedido_id_liga_a_pedidos EXPECT (NOT array_contains(_motivos, 'pedido_id_liga_a_pedidos')) ON VIOLATION DROP ROW,
  CONSTRAINT data_legivel EXPECT (NOT array_contains(_motivos, 'data_legivel')) ON VIOLATION DROP ROW,
  CONSTRAINT data_preenchida EXPECT (NOT array_contains(_motivos, 'data_preenchida')) ON VIOLATION DROP ROW,
  CONSTRAINT categoria_legivel EXPECT (NOT array_contains(_motivos, 'categoria_legivel')) ON VIOLATION DROP ROW,
  CONSTRAINT categoria_preenchida EXPECT (NOT array_contains(_motivos, 'categoria_preenchida')) ON VIOLATION DROP ROW,
  CONSTRAINT categoria_na_lista EXPECT (NOT array_contains(_motivos, 'categoria_na_lista')) ON VIOLATION DROP ROW,
  CONSTRAINT valor_legivel EXPECT (NOT array_contains(_motivos, 'valor_legivel')) ON VIOLATION DROP ROW,
  CONSTRAINT valor_preenchida EXPECT (NOT array_contains(_motivos, 'valor_preenchida')) ON VIOLATION DROP ROW
)
COMMENT 'Prata: Um item de uma nota fiscal de entrada do lojista, de qualquer fornecedor, ligado a um pedido. No formato interno, conferido pelas expectativas (C22, C28).'
AS SELECT * FROM conferida_autorizados_notas_fiscais;

CREATE OR REFRESH MATERIALIZED VIEW ouro.autorizados_notas_fiscais (
  lojista_id STRING COMMENT 'O lojista, achado por pedido_id em pedidos (C18).',
  pedido_id STRING COMMENT 'O pedido.',
  data DATE COMMENT 'Data da nota.',
  categoria STRING COMMENT 'A categoria do produto. Produtos fora das oito categorias ficam fora desta tabela.',
  valor DECIMAL(18, 2) COMMENT 'Valor do item.',
  _arquivo STRING COMMENT 'O arquivo da base de onde a linha veio.',
  _parte INT COMMENT 'A parte do de-para que fez a linha.',
  _linha INT COMMENT 'A linha no arquivo da base (o cabeçalho é a linha 1).',
  _impressao_da_base STRING COMMENT 'A versão da base.',
  _impressao_do_de_para STRING COMMENT 'A versão do de-para.'
)
COMMENT 'Ouro: Um item de uma nota fiscal de entrada do lojista, de qualquer fornecedor, ligado a um pedido. Só dados, organizados por lojista (C18).'
AS SELECT p.lojista_id, t.pedido_id, t.data, t.categoria, t.valor, t._arquivo, t._parte, t._linha, t._impressao_da_base, t._impressao_do_de_para
FROM prata.autorizados_notas_fiscais t
LEFT JOIN (SELECT DISTINCT pedido_id, lojista_id FROM prata.pedidos) p
  ON p.pedido_id = t.pedido_id;

-- pares_gemeos: Um lojista que faz parte de um par gêmeo.
CREATE TEMPORARY VIEW conferida_pares_gemeos AS
WITH lida AS (
  SELECT
    _valores['par_id'] AS par_id,
    _valores['lojista_id'] AS lojista_id,
    _valores, _arquivo, _parte, _linha, _impressao_da_base, _impressao_do_de_para
  FROM entrada_da_prata
  WHERE tabela = 'pares_gemeos' AND motivo IS NULL
),
base AS (SELECT * FROM lida)
SELECT
  par_id, lojista_id,
  _valores, _arquivo, _parte, _linha, _impressao_da_base, _impressao_do_de_para,
  filter(array(
    CASE WHEN coalesce(_valores['par_id'] IS NULL OR par_id IS NOT NULL, false) THEN NULL ELSE 'par_id_legivel' END,
    CASE WHEN coalesce(_valores['par_id'] IS NOT NULL, false) THEN NULL ELSE 'par_id_preenchida' END,
    CASE WHEN coalesce(_valores['lojista_id'] IS NULL OR lojista_id IS NOT NULL, false) THEN NULL ELSE 'lojista_id_legivel' END,
    CASE WHEN coalesce(_valores['lojista_id'] IS NOT NULL, false) THEN NULL ELSE 'lojista_id_preenchida' END,
    CASE WHEN coalesce(lojista_id IS NULL OR _liga_lojista_id, false) THEN NULL ELSE 'lojista_id_liga_a_lojistas' END
  ), m -> m IS NOT NULL) AS _motivos
FROM (
  SELECT t.par_id, t.lojista_id, t._valores, t._arquivo, t._parte, t._linha, t._impressao_da_base, t._impressao_do_de_para,
    l_lojista_id._chave IS NOT NULL AS _liga_lojista_id
  FROM base t
  LEFT JOIN (SELECT DISTINCT lojista_id AS _chave FROM prata.lojistas) l_lojista_id
    ON l_lojista_id._chave = t.lojista_id
);

CREATE OR REFRESH MATERIALIZED VIEW prata.pares_gemeos (
  CONSTRAINT colunas_do_contrato EXPECT (array_sort(map_keys(_valores)) = array('lojista_id', 'par_id')) ON VIOLATION FAIL UPDATE,
  CONSTRAINT par_id_legivel EXPECT (NOT array_contains(_motivos, 'par_id_legivel')) ON VIOLATION DROP ROW,
  CONSTRAINT par_id_preenchida EXPECT (NOT array_contains(_motivos, 'par_id_preenchida')) ON VIOLATION DROP ROW,
  CONSTRAINT lojista_id_legivel EXPECT (NOT array_contains(_motivos, 'lojista_id_legivel')) ON VIOLATION DROP ROW,
  CONSTRAINT lojista_id_preenchida EXPECT (NOT array_contains(_motivos, 'lojista_id_preenchida')) ON VIOLATION DROP ROW,
  CONSTRAINT lojista_id_liga_a_lojistas EXPECT (NOT array_contains(_motivos, 'lojista_id_liga_a_lojistas')) ON VIOLATION DROP ROW
)
COMMENT 'Prata: Um lojista que faz parte de um par gêmeo. No formato interno, conferido pelas expectativas (C22, C28).'
AS SELECT * FROM conferida_pares_gemeos;

CREATE OR REFRESH MATERIALIZED VIEW ouro.pares_gemeos (
  par_id STRING COMMENT 'Identifica o par; os dois lojistas do par têm o mesmo código.',
  lojista_id STRING COMMENT 'O lojista.',
  _arquivo STRING COMMENT 'O arquivo da base de onde a linha veio.',
  _parte INT COMMENT 'A parte do de-para que fez a linha.',
  _linha INT COMMENT 'A linha no arquivo da base (o cabeçalho é a linha 1).',
  _impressao_da_base STRING COMMENT 'A versão da base.',
  _impressao_do_de_para STRING COMMENT 'A versão do de-para.'
)
COMMENT 'Ouro: Um lojista que faz parte de um par gêmeo. Só dados, organizados por lojista (C18).'
AS SELECT t.par_id, t.lojista_id, t._arquivo, t._parte, t._linha, t._impressao_da_base, t._impressao_do_de_para
FROM prata.pares_gemeos t;

-- A quarentena da base numa tabela só: o que o de-para recusou (no Python) e o que as
-- expectativas recusaram (no Databricks), com o motivo.
CREATE OR REFRESH MATERIALIZED VIEW quarentena.base
COMMENT 'Quarentena: as linhas da base que o de-para ou as expectativas da prata recusaram, com o motivo (C22, C28).'
AS
SELECT 'lojistas' AS tabela, 'expectativa' AS onde, array_join(_motivos, ', ') AS motivo,
  _valores, _arquivo, _parte, _linha, _impressao_da_base, _impressao_do_de_para
FROM conferida_lojistas WHERE size(_motivos) > 0
UNION ALL
SELECT 'lojistas_atividades' AS tabela, 'expectativa' AS onde, array_join(_motivos, ', ') AS motivo,
  _valores, _arquivo, _parte, _linha, _impressao_da_base, _impressao_do_de_para
FROM conferida_lojistas_atividades WHERE size(_motivos) > 0
UNION ALL
SELECT 'lojistas_telefones' AS tabela, 'expectativa' AS onde, array_join(_motivos, ', ') AS motivo,
  _valores, _arquivo, _parte, _linha, _impressao_da_base, _impressao_do_de_para
FROM conferida_lojistas_telefones WHERE size(_motivos) > 0
UNION ALL
SELECT 'lojistas_contas' AS tabela, 'expectativa' AS onde, array_join(_motivos, ', ') AS motivo,
  _valores, _arquivo, _parte, _linha, _impressao_da_base, _impressao_do_de_para
FROM conferida_lojistas_contas WHERE size(_motivos) > 0
UNION ALL
SELECT 'alteracoes_cadastrais' AS tabela, 'expectativa' AS onde, array_join(_motivos, ', ') AS motivo,
  _valores, _arquivo, _parte, _linha, _impressao_da_base, _impressao_do_de_para
FROM conferida_alteracoes_cadastrais WHERE size(_motivos) > 0
UNION ALL
SELECT 'socios' AS tabela, 'expectativa' AS onde, array_join(_motivos, ', ') AS motivo,
  _valores, _arquivo, _parte, _linha, _impressao_da_base, _impressao_do_de_para
FROM conferida_socios WHERE size(_motivos) > 0
UNION ALL
SELECT 'empresas_dos_socios' AS tabela, 'expectativa' AS onde, array_join(_motivos, ', ') AS motivo,
  _valores, _arquivo, _parte, _linha, _impressao_da_base, _impressao_do_de_para
FROM conferida_empresas_dos_socios WHERE size(_motivos) > 0
UNION ALL
SELECT 'compras' AS tabela, 'expectativa' AS onde, array_join(_motivos, ', ') AS motivo,
  _valores, _arquivo, _parte, _linha, _impressao_da_base, _impressao_do_de_para
FROM conferida_compras WHERE size(_motivos) > 0
UNION ALL
SELECT 'devolucoes' AS tabela, 'expectativa' AS onde, array_join(_motivos, ', ') AS motivo,
  _valores, _arquivo, _parte, _linha, _impressao_da_base, _impressao_do_de_para
FROM conferida_devolucoes WHERE size(_motivos) > 0
UNION ALL
SELECT 'pagamentos_distribuidora' AS tabela, 'expectativa' AS onde, array_join(_motivos, ', ') AS motivo,
  _valores, _arquivo, _parte, _linha, _impressao_da_base, _impressao_do_de_para
FROM conferida_pagamentos_distribuidora WHERE size(_motivos) > 0
UNION ALL
SELECT 'renegociacoes' AS tabela, 'expectativa' AS onde, array_join(_motivos, ', ') AS motivo,
  _valores, _arquivo, _parte, _linha, _impressao_da_base, _impressao_do_de_para
FROM conferida_renegociacoes WHERE size(_motivos) > 0
UNION ALL
SELECT 'dependencia' AS tabela, 'expectativa' AS onde, array_join(_motivos, ', ') AS motivo,
  _valores, _arquivo, _parte, _linha, _impressao_da_base, _impressao_do_de_para
FROM conferida_dependencia WHERE size(_motivos) > 0
UNION ALL
SELECT 'bureau_empresa' AS tabela, 'expectativa' AS onde, array_join(_motivos, ', ') AS motivo,
  _valores, _arquivo, _parte, _linha, _impressao_da_base, _impressao_do_de_para
FROM conferida_bureau_empresa WHERE size(_motivos) > 0
UNION ALL
SELECT 'consultas_de_bureau' AS tabela, 'expectativa' AS onde, array_join(_motivos, ', ') AS motivo,
  _valores, _arquivo, _parte, _linha, _impressao_da_base, _impressao_do_de_para
FROM conferida_consultas_de_bureau WHERE size(_motivos) > 0
UNION ALL
SELECT 'bureau_socios' AS tabela, 'expectativa' AS onde, array_join(_motivos, ', ') AS motivo,
  _valores, _arquivo, _parte, _linha, _impressao_da_base, _impressao_do_de_para
FROM conferida_bureau_socios WHERE size(_motivos) > 0
UNION ALL
SELECT 'creditos_robbin' AS tabela, 'expectativa' AS onde, array_join(_motivos, ', ') AS motivo,
  _valores, _arquivo, _parte, _linha, _impressao_da_base, _impressao_do_de_para
FROM conferida_creditos_robbin WHERE size(_motivos) > 0
UNION ALL
SELECT 'parcelas_robbin' AS tabela, 'expectativa' AS onde, array_join(_motivos, ', ') AS motivo,
  _valores, _arquivo, _parte, _linha, _impressao_da_base, _impressao_do_de_para
FROM conferida_parcelas_robbin WHERE size(_motivos) > 0
UNION ALL
SELECT 'limites_robbin' AS tabela, 'expectativa' AS onde, array_join(_motivos, ', ') AS motivo,
  _valores, _arquivo, _parte, _linha, _impressao_da_base, _impressao_do_de_para
FROM conferida_limites_robbin WHERE size(_motivos) > 0
UNION ALL
SELECT 'pedidos' AS tabela, 'expectativa' AS onde, array_join(_motivos, ', ') AS motivo,
  _valores, _arquivo, _parte, _linha, _impressao_da_base, _impressao_do_de_para
FROM conferida_pedidos WHERE size(_motivos) > 0
UNION ALL
SELECT 'pedido_produtos' AS tabela, 'expectativa' AS onde, array_join(_motivos, ', ') AS motivo,
  _valores, _arquivo, _parte, _linha, _impressao_da_base, _impressao_do_de_para
FROM conferida_pedido_produtos WHERE size(_motivos) > 0
UNION ALL
SELECT 'conversas' AS tabela, 'expectativa' AS onde, array_join(_motivos, ', ') AS motivo,
  _valores, _arquivo, _parte, _linha, _impressao_da_base, _impressao_do_de_para
FROM conferida_conversas WHERE size(_motivos) > 0
UNION ALL
SELECT 'declaracoes' AS tabela, 'expectativa' AS onde, array_join(_motivos, ', ') AS motivo,
  _valores, _arquivo, _parte, _linha, _impressao_da_base, _impressao_do_de_para
FROM conferida_declaracoes WHERE size(_motivos) > 0
UNION ALL
SELECT 'autorizados_recebiveis' AS tabela, 'expectativa' AS onde, array_join(_motivos, ', ') AS motivo,
  _valores, _arquivo, _parte, _linha, _impressao_da_base, _impressao_do_de_para
FROM conferida_autorizados_recebiveis WHERE size(_motivos) > 0
UNION ALL
SELECT 'autorizados_scr' AS tabela, 'expectativa' AS onde, array_join(_motivos, ', ') AS motivo,
  _valores, _arquivo, _parte, _linha, _impressao_da_base, _impressao_do_de_para
FROM conferida_autorizados_scr WHERE size(_motivos) > 0
UNION ALL
SELECT 'autorizados_open_finance' AS tabela, 'expectativa' AS onde, array_join(_motivos, ', ') AS motivo,
  _valores, _arquivo, _parte, _linha, _impressao_da_base, _impressao_do_de_para
FROM conferida_autorizados_open_finance WHERE size(_motivos) > 0
UNION ALL
SELECT 'autorizados_notas_fiscais' AS tabela, 'expectativa' AS onde, array_join(_motivos, ', ') AS motivo,
  _valores, _arquivo, _parte, _linha, _impressao_da_base, _impressao_do_de_para
FROM conferida_autorizados_notas_fiscais WHERE size(_motivos) > 0
UNION ALL
SELECT 'pares_gemeos' AS tabela, 'expectativa' AS onde, array_join(_motivos, ', ') AS motivo,
  _valores, _arquivo, _parte, _linha, _impressao_da_base, _impressao_do_de_para
FROM conferida_pares_gemeos WHERE size(_motivos) > 0
UNION ALL
SELECT tabela, 'de-para' AS onde, concat_ws(': ', coluna, motivo) AS motivo,
  _valores, _arquivo, _parte, _linha, _impressao_da_base, _impressao_do_de_para
FROM entrada_da_prata WHERE motivo IS NOT NULL;
