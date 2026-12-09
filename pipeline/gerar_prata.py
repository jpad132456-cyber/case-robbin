"""Gera o SQL da prata, da quarentena e do ouro da base a partir do contrato (C22, C28).

    uv run python -m pipeline.gerar_prata

O Python aplica o de-para aprovado e sobe o resultado para o pouso
(`carga/prata.py`): um arquivo JSONL por tabela do contrato, em
`prata/<impressão da base>_<impressão do de-para>/`, com os valores como texto,
e o manifesto por último, em `manifestos/prata_<...>.json`. Daqui em diante:

- **prata.<tabela>**: as linhas da versão mais recente, com os tipos do
  contrato. As expectativas saem do contrato: as colunas são as do contrato
  (senão, a rodada para), o valor se lê no tipo, a obrigatória está
  preenchida, o código está na lista, o percentual vai de 0 a 100, a ligação
  existe na tabela de onde vem e a chave única não se repete com conteúdo
  diferente. A linha que falha vai para a quarentena.
- **quarentena.base**: uma tabela só (cota da Free Edition), com a tabela de
  origem, de onde veio a recusa (de-para, no Python; expectativa, no
  Databricks) e o motivo.
- **ouro.<tabela>**: as linhas aprovadas, com o `lojista_id` em toda tabela
  que chega a um lojista pelas chaves (C18: só organização, nenhuma conta).

Colunas de controle, com `_` na frente: `_valores` (os textos como subiram),
`_motivos` (as regras que a linha não cumpriu), `_arquivo`, `_parte` e
`_linha` (de onde a linha veio na base), `_impressao_da_base` e
`_impressao_do_de_para` (a versão).

O arquivo gerado, `pipeline/prata.sql`, depende só do contrato: fica no git, e
um teste avisa quando ele fica velho.
"""

from pathlib import Path

from motor import contrato as modulo_contrato
from motor.contrato import Coluna, Contrato, Tabela, Tipo

PASTA = Path(__file__).resolve().parent
DESTINO = PASTA / "prata.sql"

ESQUEMA_DA_ENTRADA = ("tabela STRING, parte INT, linha INT, arquivo STRING, "
                      "valores MAP<STRING, STRING>, coluna STRING, motivo STRING")
CONTROLE = ("_arquivo", "_parte", "_linha", "_impressao_da_base", "_impressao_do_de_para")

TIPO_NO_DATABRICKS = {
    Tipo.codigo: "STRING",
    Tipo.texto: "STRING",
    Tipo.lista: "STRING",
    Tipo.mes: "STRING",
    Tipo.inteiro: "BIGINT",
    Tipo.reais: "DECIMAL(18, 2)",
    Tipo.percentual: "DECIMAL(18, 6)",
    Tipo.data: "DATE",
    Tipo.sim_ou_nao: "BOOLEAN",
}

# Como o texto precisa ser, em cada tipo, para ser lido sem arredondar nada.
_FORMA = {
    Tipo.inteiro: r"^-?[0-9]+$",
    Tipo.reais: r"^-?[0-9]+([.][0-9]{1,2})?$",
    Tipo.percentual: r"^-?[0-9]+([.][0-9]{1,6})?$",
    Tipo.data: r"^[0-9]{4}-[0-9]{2}-[0-9]{2}$",
    Tipo.mes: r"^[0-9]{4}-(0[1-9]|1[0-2])$",
}


class ErroDeGeracao(Exception):
    """O contrato pede algo que a prata não sabe conferir."""


def _texto(valor: str) -> str:
    return "'" + valor.replace("\\", "\\\\").replace("'", "\\'") + "'"


def _bruto(c: Coluna) -> str:
    return f"_valores[{_texto(c.nome)}]"


def lido(c: Coluna) -> str:
    """A expressão que lê o texto da coluna no tipo do contrato (NULL se não se lê)."""
    bruto = _bruto(c)
    if c.tipo in (Tipo.codigo, Tipo.texto, Tipo.lista):
        return bruto
    if c.tipo is Tipo.sim_ou_nao:
        return f"CASE {bruto} WHEN 'true' THEN true WHEN 'false' THEN false END"
    forma = _texto(_FORMA[c.tipo])
    if c.tipo is Tipo.mes:
        return f"CASE WHEN {bruto} RLIKE {forma} THEN {bruto} END"
    if c.tipo is Tipo.data:
        return (f"CASE WHEN {bruto} RLIKE {forma} "
                f"THEN CAST(try_to_timestamp({bruto}, 'yyyy-MM-dd') AS DATE) END")
    return f"CASE WHEN {bruto} RLIKE {forma} THEN CAST({bruto} AS {TIPO_NO_DATABRICKS[c.tipo]}) END"


def regras(tabela: Tabela, contrato: Contrato) -> list[tuple[str, str]]:
    """(nome da expectativa, condição que a linha precisa cumprir), na ordem das colunas."""
    saida = []
    for c in tabela.colunas:
        nome = c.nome
        saida.append((f"{nome}_legivel", f"{_bruto(c)} IS NULL OR {nome} IS NOT NULL"))
        if c.vazio is None:
            saida.append((f"{nome}_preenchida", f"{_bruto(c)} IS NOT NULL"))
        if c.tipo is Tipo.lista:
            codigos = ", ".join(_texto(v.codigo) for v in contrato.listas[c.lista])
            saida.append((f"{nome}_na_lista", f"{nome} IS NULL OR {nome} IN ({codigos})"))
        if c.tipo is Tipo.percentual:
            saida.append((f"{nome}_de_0_a_100", f"{nome} IS NULL OR {nome} BETWEEN 0 AND 100"))
        if c.liga_a and c.liga_a != tabela.nome:
            saida.append((f"{nome}_liga_a_{c.liga_a}", f"{nome} IS NULL OR _liga_{nome}"))
        if c.unica:
            saida.append((f"{nome}_sem_repeticao", f"{nome} IS NULL OR _versoes = 1"))
    return saida


def unica(tabela: Tabela) -> Coluna | None:
    unicas = [c for c in tabela.colunas if c.unica]
    if len(unicas) > 1:
        raise ErroDeGeracao(f"{tabela.nome}: mais de uma chave única")
    return unicas[0] if unicas else None


def caminho_do_lojista(tabela: Tabela, contrato: Contrato) -> tuple[str, str] | None:
    """Como o ouro acha o lojista da linha: (coluna daqui, tabela de onde ela vem).

    ("lojista_id", tabela) quando a própria tabela tem o lojista; None quando
    nenhuma ligação chega a ele (as declarações do vendedor). Entre duas
    ligações, vale a que aponta para uma chave única (um pedido é de um lojista
    só; uma pessoa pode ser sócia de mais de um).
    """
    if any(c.nome == "lojista_id" for c in tabela.colunas):
        return ("lojista_id", tabela.nome)
    por_nome = {t.nome: t for t in contrato.tabelas}
    candidatas = []
    for c in tabela.colunas:
        if not c.liga_a or c.liga_a == tabela.nome:
            continue
        pai = por_nome[c.liga_a]
        if any(x.nome == "lojista_id" for x in pai.colunas):
            chave_do_pai = next(x for x in pai.colunas if x.nome == c.nome)
            candidatas.append((not chave_do_pai.unica, c.nome, pai.nome))
    if not candidatas:
        return None
    _, coluna, pai = sorted(candidatas, key=lambda x: x[0])[0]
    return (coluna, pai)


_ENTRADA = f"""-- A versão da prata: a do manifesto mais recente (o Python grava o manifesto por último).
CREATE TEMPORARY VIEW versao_da_prata AS
SELECT impressao_da_base, impressao_do_de_para
FROM read_files(
  '${{pouso}}/manifestos/prata_*.json',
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
    '${{pouso}}/prata/*/*.jsonl',
    format => 'json',
    schema => {_texto(ESQUEMA_DA_ENTRADA)}
  )
) e
JOIN versao_da_prata v
  ON e._caminho LIKE concat('%/prata/', v.impressao_da_base, '_', v.impressao_do_de_para, '/%');
"""


def _conferida(tabela: Tabela, contrato: Contrato) -> str:
    """A visão que lê a tabela no tipo do contrato e lista as regras que cada linha não cumpre."""
    nomes = [c.nome for c in tabela.colunas]
    lidas = ",\n    ".join(f"{lido(c)} AS {c.nome}" for c in tabela.colunas)
    controle = ", ".join(CONTROLE)
    chave = unica(tabela)
    partes = [f"""-- {tabela.nome}: {tabela.cada_linha}
CREATE TEMPORARY VIEW conferida_{tabela.nome} AS
WITH lida AS (
  SELECT
    {lidas},
    _valores, {controle}
  FROM entrada_da_prata
  WHERE tabela = {_texto(tabela.nome)} AND motivo IS NULL
)"""]
    if chave:
        conteudo = ", ".join(nomes)
        partes.append(f""",
com_conteudo AS (
  SELECT *, to_json(struct({conteudo})) AS _conteudo FROM lida
),
contada AS (
  -- A linha repetida por inteiro fica uma vez só; a mesma chave com conteúdo diferente vai para a quarentena.
  SELECT
    *,
    row_number() OVER (PARTITION BY {chave.nome}, _conteudo ORDER BY _parte, _linha) AS _ordem,
    size(collect_set(_conteudo) OVER (PARTITION BY {chave.nome})) AS _versoes
  FROM com_conteudo
),
base AS (SELECT * FROM contada WHERE _ordem = 1)""")
    else:
        partes.append(",\nbase AS (SELECT * FROM lida)")
    ligacoes = [c for c in tabela.colunas if c.liga_a and c.liga_a != tabela.nome]
    flags = "".join(f",\n    l_{c.nome}._chave IS NOT NULL AS _liga_{c.nome}" for c in ligacoes)
    juncoes = "".join(
        f"\n  LEFT JOIN (SELECT DISTINCT {c.nome} AS _chave FROM prata.{c.liga_a}) l_{c.nome}"
        f"\n    ON l_{c.nome}._chave = t.{c.nome}"
        for c in ligacoes)
    colunas_t = ", ".join(f"t.{n}" for n in nomes)
    controle_t = ", ".join(f"t.{n}" for n in ("_valores", *CONTROLE))
    versoes = ", t._versoes" if chave else ""
    casos = ",\n    ".join(
        f"CASE WHEN coalesce({condicao}, false) THEN NULL ELSE {_texto(nome)} END"
        for nome, condicao in regras(tabela, contrato))
    partes.append(f"""
SELECT
  {", ".join(nomes)},
  _valores, {controle},
  filter(array(
    {casos}
  ), m -> m IS NOT NULL) AS _motivos
FROM (
  SELECT {colunas_t}, {controle_t}{versoes}{flags}
  FROM base t{juncoes}
);
""")
    return "".join(partes)


def _prata(tabela: Tabela, contrato: Contrato) -> str:
    colunas = sorted(c.nome for c in tabela.colunas)
    esperadas = ", ".join(_texto(n) for n in colunas)
    restricoes = [
        f"  CONSTRAINT colunas_do_contrato EXPECT (array_sort(map_keys(_valores)) = array({esperadas})) "
        "ON VIOLATION FAIL UPDATE"
    ]
    restricoes += [f"  CONSTRAINT {nome} EXPECT (NOT array_contains(_motivos, {_texto(nome)})) ON VIOLATION DROP ROW"
                   for nome, _ in regras(tabela, contrato)]
    return f"""CREATE OR REFRESH MATERIALIZED VIEW prata.{tabela.nome} (
{",\n".join(restricoes)}
)
COMMENT {_texto(f"Prata: {tabela.cada_linha} No formato interno, conferido pelas expectativas (C22, C28).")}
AS SELECT * FROM conferida_{tabela.nome};
"""


def _ouro(tabela: Tabela, contrato: Contrato) -> str:
    caminho = caminho_do_lojista(tabela, contrato)
    colunas = [f"  {c.nome} {TIPO_NO_DATABRICKS[c.tipo]} COMMENT {_texto(c.significado)}" for c in tabela.colunas]
    controle = [
        "  _arquivo STRING COMMENT 'O arquivo da base de onde a linha veio.'",
        "  _parte INT COMMENT 'A parte do de-para que fez a linha.'",
        "  _linha INT COMMENT 'A linha no arquivo da base (o cabeçalho é a linha 1).'",
        "  _impressao_da_base STRING COMMENT 'A versão da base.'",
        "  _impressao_do_de_para STRING COMMENT 'A versão do de-para.'",
    ]
    selecao = [f"t.{c.nome}" for c in tabela.colunas] + [f"t.{n}" for n in CONTROLE]
    juncao = ""
    if caminho and caminho[0] != "lojista_id":
        coluna, pai = caminho
        colunas.insert(0, f"  lojista_id STRING COMMENT {_texto(f'O lojista, achado por {coluna} em {pai} (C18).')}")
        selecao.insert(0, "p.lojista_id")
        juncao = (f"\nLEFT JOIN (SELECT DISTINCT {coluna}, lojista_id FROM prata.{pai}) p"
                  f"\n  ON p.{coluna} = t.{coluna}")
    descricao = f"Ouro: {tabela.cada_linha} Só dados, organizados por lojista (C18)."
    return f"""CREATE OR REFRESH MATERIALIZED VIEW ouro.{tabela.nome} (
{",\n".join(colunas + controle)}
)
COMMENT {_texto(descricao)}
AS SELECT {", ".join(selecao)}
FROM prata.{tabela.nome} t{juncao};
"""


def _quarentena(contrato: Contrato) -> str:
    partes = [
        f"SELECT {_texto(t.nome)} AS tabela, 'expectativa' AS onde, array_join(_motivos, ', ') AS motivo,\n"
        f"  _valores, {', '.join(CONTROLE)}\n"
        f"FROM conferida_{t.nome} WHERE size(_motivos) > 0"
        for t in contrato.tabelas
    ]
    partes.append(
        "SELECT tabela, 'de-para' AS onde, concat_ws(': ', coluna, motivo) AS motivo,\n"
        f"  _valores, {', '.join(CONTROLE)}\n"
        "FROM entrada_da_prata WHERE motivo IS NOT NULL")
    corpo = "\nUNION ALL\n".join(partes)
    return f"""-- A quarentena da base numa tabela só: o que o de-para recusou (no Python) e o que as
-- expectativas recusaram (no Databricks), com o motivo.
CREATE OR REFRESH MATERIALIZED VIEW quarentena.base
COMMENT 'Quarentena: as linhas da base que o de-para ou as expectativas da prata recusaram, com o motivo (C22, C28).'
AS
{corpo};
"""


def gerar(contrato: Contrato) -> str:
    for tabela in contrato.tabelas:
        unica(tabela)
    partes = [
        "-- Gerado por pipeline/gerar_prata.py a partir de semantica/contrato.yml. Não editar à mão:\n"
        "--   uv run python -m pipeline.gerar_prata\n"
        f"-- Contrato versão {contrato.versao}: {len(contrato.tabelas)} tabelas na prata e no ouro, "
        "e a quarentena da base.\n"
        "-- ${pouso} vem da configuração da pipeline (databricks.yml).\n",
        _ENTRADA,
    ]
    for tabela in contrato.tabelas:
        partes += [_conferida(tabela, contrato), _prata(tabela, contrato), _ouro(tabela, contrato)]
    partes.append(_quarentena(contrato))
    return "\n".join(partes)


def escrever(contrato: Contrato | None = None, destino: Path = DESTINO) -> Path:
    destino.write_text(gerar(contrato or modulo_contrato.carregar()), encoding="utf-8")
    return destino


if __name__ == "__main__":
    print(f"gravado: {escrever().relative_to(PASTA.parent)}")
