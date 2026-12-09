"""Gera o SQL do bronze da base a partir dos arquivos que chegaram (C22, C28).

O bronze da base é uma tabela só, `bronze.base` (C28 revista: a cota de
tabelas da Free Edition). Cada arquivo entra por um fluxo próprio do
Lakeflow (`CREATE FLOW ... INSERT INTO bronze.base`), e fluxo não conta na
cota. O Databricks lê o arquivo do pouso exatamente como chegou, com todas as
colunas como texto (nenhum tipo é adivinhado). Cada linha do arquivo vira
uma linha da tabela, com:
- `linha`: as colunas do arquivo, como pares nome → texto;
- `_arquivo`: o caminho do arquivo no pouso;
- `_impressao_da_base`: a impressão digital da versão da base, tirada da pasta;
- `_hora_da_ingestao`: quando a linha entrou no bronze;
- `_rescued_data`: o que o Databricks não conseguiu encaixar numa coluna.

Separador e codificação vêm do que o Python leu (`preenchimento/perfil.py`),
para os dois lados lerem o arquivo do mesmo jeito; o `preparar.py` confere
depois, arquivo por arquivo, que as linhas e as colunas batem.

O arquivo gerado fica em `pipeline/gerado/bronze.sql`, fora do git: cada
ambiente lê o seu conjunto da base (D8), e o do conjunto de demonstração não
deve ser aberto por quem ajusta o programa. O `preparar.py` gera de novo antes
de cada implantação.
"""

import re
from pathlib import Path

from preenchimento.perfil import Arquivo

PASTA = Path(__file__).resolve().parent
DESTINO = PASTA / "gerado" / "bronze.sql"

TABELA_DA_BASE = "base"
COLUNAS_DE_ORIGEM = ("_arquivo", "_impressao_da_base", "_hora_da_ingestao", "_rescued_data")
TABELA_DOS_MANIFESTOS = "_manifestos"

# Os nomes de codificação do Python, no nome que o Databricks (Java) entende.
CODIFICACAO_NO_DATABRICKS = {"utf-8-sig": "UTF-8", "utf-8": "UTF-8", "cp1252": "windows-1252"}

_FORA_DO_NOME = re.compile(r"[^a-z0-9]+")


class ErroDeGeracao(Exception):
    """Algum arquivo não cabe no bronze do jeito que veio (nome repetido, coluna reservada...)."""


def nome_do_fluxo(caminho: str) -> str:
    """`erp/SA1010.csv` → `arquivo_erp_sa1010`: minúsculas, sem extensão, o resto vira `_`.

    O prefixo separa os fluxos dos arquivos dos nomes das tabelas da pipeline.
    """
    sem_extensao = caminho.rsplit(".", 1)[0]
    nome = _FORA_DO_NOME.sub("_", sem_extensao.lower()).strip("_")
    if not nome:
        raise ErroDeGeracao(f"{caminho}: não sobra nome de fluxo")
    return "arquivo_" + nome


def _texto_sql(valor: str) -> str:
    return "'" + valor.replace("\\", "\\\\").replace("'", "\\'") + "'"


def _coluna_sql(nome: str) -> str:
    return "`" + nome.replace("`", "``") + "`"


def _conferir(arquivos: dict[str, Arquivo]) -> dict[str, str]:
    """O nome do fluxo de cada arquivo; recusa o que o Databricks leria diferente do Python."""
    fluxos: dict[str, str] = {}
    problemas = []
    for caminho, arquivo in sorted(arquivos.items()):
        fluxo = nome_do_fluxo(caminho)
        if fluxo in fluxos:
            problemas.append(f"{caminho} e {fluxos[fluxo]} viram o mesmo fluxo, {fluxo}")
        fluxos.setdefault(fluxo, caminho)
        if arquivo.codificacao not in CODIFICACAO_NO_DATABRICKS:
            problemas.append(f"{caminho}: codificação {arquivo.codificacao} sem nome no Databricks")
        vistas: dict[str, str] = {}
        for coluna in arquivo.cabecalho:
            if coluna.lower() in COLUNAS_DE_ORIGEM:
                problemas.append(f"{caminho}: a coluna {coluna} tem o nome de uma coluna de origem")
            # O Databricks não diferencia maiúsculas nos nomes de coluna.
            if coluna.lower() in vistas:
                problemas.append(f"{caminho}: as colunas {vistas[coluna.lower()]} e {coluna} "
                                 "só diferem em maiúsculas")
            vistas[coluna.lower()] = coluna
    if problemas:
        raise ErroDeGeracao("o bronze não pode ser gerado:\n- " + "\n- ".join(problemas))
    return {caminho: fluxo for fluxo, caminho in fluxos.items()}


_BASE = f"""-- A base, todos os arquivos numa tabela só (C28 revista): um fluxo por arquivo.
CREATE OR REFRESH STREAMING TABLE bronze.{TABELA_DA_BASE} (
  _arquivo STRING COMMENT 'O caminho do arquivo no pouso.',
  _impressao_da_base STRING COMMENT 'A impressão digital da versão da base, tirada da pasta.',
  _hora_da_ingestao TIMESTAMP COMMENT 'Quando a linha entrou no bronze.',
  linha MAP<STRING, STRING> COMMENT 'As colunas da linha do arquivo, nome → texto, como chegaram.',
  _rescued_data STRING COMMENT 'O que o Databricks não encaixou numa coluna (deve ficar vazio).',
  CONSTRAINT linha_lida_inteira EXPECT (_rescued_data IS NULL)
)
COMMENT 'Bronze: cada arquivo da base como chegou, uma linha por linha do arquivo, tudo como texto (C28).';
"""


def _fluxo_do_arquivo(caminho: str, fluxo: str, arquivo: Arquivo) -> str:
    padrao = "${pouso}/base/*/" + caminho
    pares = ",\n    ".join(f"{_texto_sql(c)}, {_coluna_sql(c)}" for c in arquivo.cabecalho)
    return f"""-- {caminho}: {len(arquivo.cabecalho)} colunas, separador {arquivo.separador!r}, {arquivo.codificacao}
CREATE FLOW {fluxo}
AS INSERT INTO bronze.{TABELA_DA_BASE} BY NAME
SELECT
  _metadata.file_path AS _arquivo,
  regexp_extract(_metadata.file_path, '/base/([0-9a-f]{{16}})/', 1) AS _impressao_da_base,
  current_timestamp() AS _hora_da_ingestao,
  map(
    {pares}
  ) AS linha,
  _rescued_data
FROM STREAM read_files(
  {_texto_sql(padrao)},
  format => 'csv',
  header => true,
  sep => {_texto_sql(arquivo.separador)},
  encoding => {_texto_sql(CODIFICACAO_NO_DATABRICKS[arquivo.codificacao])},
  multiLine => true,
  quote => '"',
  escape => '"',
  inferColumnTypes => false,
  rescuedDataColumn => '_rescued_data'
);
"""


_MANIFESTOS = f"""-- O manifesto de cada versão da base: o que o Python leu de cada arquivo.
CREATE OR REFRESH STREAMING TABLE bronze.{TABELA_DOS_MANIFESTOS}
COMMENT 'Bronze: o manifesto de cada versão da base, como o Python o gravou no pouso (C28).'
AS SELECT
  *,
  _metadata.file_path AS _arquivo,
  current_timestamp() AS _hora_da_ingestao
FROM STREAM read_files(
  '${{pouso}}/manifestos/base_*.json',
  format => 'json',
  multiLine => true,
  inferColumnTypes => false
);
"""


def gerar(arquivos: dict[str, Arquivo], impressao: str) -> str:
    """O texto do `bronze.sql` para os arquivos de uma versão da base."""
    fluxos = _conferir(arquivos)
    partes = [
        "-- Gerado por pipeline/gerar.py. Não editar à mão: o preparar.py gera de novo.\n"
        f"-- Base de impressão {impressao}: {len(arquivos)} arquivos, uma tabela, um fluxo por arquivo.\n"
        "-- ${pouso} vem da configuração da pipeline (databricks.yml).\n",
        _BASE,
    ]
    partes += [_fluxo_do_arquivo(caminho, fluxos[caminho], arquivos[caminho]) for caminho in sorted(arquivos)]
    partes.append(_MANIFESTOS)
    return "\n".join(partes)


def fluxos_do_bronze(arquivos: dict[str, Arquivo]) -> dict[str, str]:
    """Caminho do arquivo → nome do fluxo que o leva ao `bronze.base`."""
    return _conferir(arquivos)


def escrever(arquivos: dict[str, Arquivo], impressao: str, destino: Path = DESTINO) -> Path:
    destino.parent.mkdir(parents=True, exist_ok=True)
    destino.write_text(gerar(arquivos, impressao), encoding="utf-8")
    return destino
