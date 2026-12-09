"""Baixa o ouro do ambiente para a cópia local em SQLite (C24, D4).

As análises leem `lakehouse/<ambiente>/ouro.sqlite`, e não o Databricks: sem
ele (cota, falha, conta parada), a última cópia continua valendo. A cópia tem:
- as tabelas do esquema `ouro`, com os mesmos nomes e colunas, e um índice por
  `lojista_id` quando a tabela tem essa coluna;
- `_colunas`: o tipo de cada coluna no Databricks. Decimal e data ficam como
  texto no SQLite, para não perder casas (o Python converte com `Decimal`);
- `_controle`: o catálogo, as marcas da versão (impressão da base e do
  de-para, consulta das séries) e a hora do download;
- `_quarentena_<tabela>`: as tabelas do esquema `quarentena`, com o motivo de
  cada linha recusada;
- `_qualidade`: quantas linhas passaram e falharam em cada expectativa na
  rodada da pipeline que fez esta cópia.

`linhas` e `do_lojista` leem a cópia de volta com os tipos do contrato:
reais e percentuais como `Decimal`, sim ou não como `bool`, datas como texto
AAAA-MM-DD (os mesmos tipos que `preenchimento/aplicar.py` devolve).

A cópia nova é escrita num arquivo à parte e só então troca de lugar com a
antiga: quem está lendo nunca vê uma cópia pela metade. Uma trava impede duas
escritas ao mesmo tempo.
"""

import fcntl
import os
import sqlite3
from contextlib import contextmanager
from datetime import UTC, datetime
from decimal import Decimal
from pathlib import Path

RAIZ = Path(__file__).resolve().parent.parent

# Tipo no Databricks (o começo do nome) → tipo da coluna no SQLite.
_INTEIROS = ("tinyint", "smallint", "int", "bigint", "boolean")
_REAIS = ("float", "double")


def caminho(ambiente: str) -> Path:
    return RAIZ / "lakehouse" / ambiente / "ouro.sqlite"


def tipo_no_sqlite(tipo: str) -> str:
    base = tipo.lower().split("(")[0].strip()
    if base in _INTEIROS:
        return "INTEGER"
    if base in _REAIS:
        return "REAL"
    return "TEXT"  # string, decimal, date, timestamp e o resto: como texto, sem perder nada


def _valor(texto: str | None, tipo: str):
    if texto is None:
        return None
    base = tipo.lower().split("(")[0].strip()
    if base == "boolean":
        return 1 if texto.lower() == "true" else 0
    if base in _INTEIROS:
        return int(texto)
    if base in _REAIS:
        return float(texto)
    return texto


def _nome(nome: str) -> str:
    return '"' + nome.replace('"', '""') + '"'


@contextmanager
def _trava(destino: Path):
    destino.parent.mkdir(parents=True, exist_ok=True)
    with open(destino.with_suffix(".trava"), "w") as arquivo:
        fcntl.flock(arquivo, fcntl.LOCK_EX)
        try:
            yield
        finally:
            fcntl.flock(arquivo, fcntl.LOCK_UN)


def gravar(destino: Path, tabelas: dict[str, tuple[list[tuple[str, str]], list[list[str | None]]]],
           marcas: dict[str, str | None]) -> None:
    """Escreve a cópia: `tabelas` é nome → (colunas (nome, tipo no Databricks), linhas como texto)."""
    with _trava(destino):
        provisorio = destino.with_suffix(".provisorio")
        provisorio.unlink(missing_ok=True)
        banco = sqlite3.connect(provisorio)
        try:
            banco.execute("CREATE TABLE _colunas (tabela TEXT, coluna TEXT, tipo_no_databricks TEXT)")
            banco.execute("CREATE TABLE _controle (chave TEXT PRIMARY KEY, valor TEXT)")
            for tabela, (colunas, linhas) in sorted(tabelas.items()):
                definicao = ", ".join(f"{_nome(nome)} {tipo_no_sqlite(tipo)}" for nome, tipo in colunas)
                banco.execute(f"CREATE TABLE {_nome(tabela)} ({definicao})")
                marcadores = ", ".join("?" for _ in colunas)
                banco.executemany(
                    f"INSERT INTO {_nome(tabela)} VALUES ({marcadores})",
                    ([_valor(v, tipo) for v, (_, tipo) in zip(linha, colunas)] for linha in linhas))
                if any(nome == "lojista_id" for nome, _ in colunas):
                    banco.execute(f"CREATE INDEX {_nome('ix_' + tabela + '_lojista')} "
                                  f"ON {_nome(tabela)} (lojista_id)")
                banco.executemany("INSERT INTO _colunas VALUES (?, ?, ?)",
                                  [(tabela, nome, tipo) for nome, tipo in colunas])
            controle = {**marcas, "baixado_em": datetime.now(UTC).isoformat(timespec="seconds")}
            banco.executemany("INSERT INTO _controle VALUES (?, ?)", sorted(controle.items()))
            banco.commit()
        finally:
            banco.close()
        os.replace(provisorio, destino)  # a troca é de uma vez só


QUALIDADE = "_qualidade"
COLUNAS_DA_QUALIDADE = [("tabela", "string"), ("expectativa", "string"), ("passaram", "bigint"),
                        ("falharam", "bigint")]


def tabela_da_qualidade(expectativas: list[dict]) -> tuple[list[tuple[str, str]], list[list[str]]]:
    """As expectativas da rodada (`databricks.expectativas_da_ultima_rodada`) no formato de `gravar`."""
    return COLUNAS_DA_QUALIDADE, [[e["tabela"], e["expectativa"], str(e["passaram"]), str(e["falharam"])]
                                  for e in expectativas]


def baixar(ambiente: str, marcas: dict[str, str | None], expectativas: list[dict] | None = None) -> dict[str, int]:
    """Baixa os esquemas `ouro` e `quarentena` do ambiente. Devolve as linhas de cada tabela."""
    from carga import databricks  # só aqui: gravar e ler a cópia não precisam do Databricks

    catalogo = databricks.catalogo(ambiente)
    tabelas = {}
    for tabela in databricks.tabelas_do_esquema(ambiente, "ouro"):
        tabelas[tabela] = databricks.consultar(f"SELECT * FROM `{catalogo}`.ouro.`{tabela}`")
    for tabela in databricks.tabelas_do_esquema(ambiente, "quarentena"):
        tabelas[f"_quarentena_{tabela}"] = databricks.consultar(
            f"SELECT * FROM `{catalogo}`.quarentena.`{tabela}`")
    if expectativas is not None:
        tabelas[QUALIDADE] = tabela_da_qualidade(expectativas)
    gravar(caminho(ambiente), tabelas, {"catalogo": catalogo, **marcas})
    return {tabela: len(linhas) for tabela, (_, linhas) in tabelas.items()}


def _de_volta(valor, tipo: str):
    """Um valor da cópia no tipo do Python (o mesmo que o de-para devolve)."""
    if valor is None:
        return None
    base = tipo.lower().split("(")[0].strip()
    if base == "boolean":
        return bool(valor)
    if base == "decimal":
        return Decimal(valor)
    return valor


def _abrir(ambiente: str, arquivo: Path | None = None) -> sqlite3.Connection:
    arquivo = arquivo or caminho(ambiente)
    if not arquivo.exists():
        raise FileNotFoundError(f"{arquivo} não existe: rode antes uv run preparar.py {ambiente}")
    return sqlite3.connect(f"file:{arquivo}?mode=ro", uri=True)


def _tipos(banco: sqlite3.Connection, tabela: str) -> dict[str, str]:
    return dict(banco.execute("SELECT coluna, tipo_no_databricks FROM _colunas WHERE tabela = ?", (tabela,)))


def _ler(banco: sqlite3.Connection, tabela: str, filtro: dict) -> list[dict]:
    tipos = _tipos(banco, tabela)
    if not tipos:
        raise KeyError(f"a cópia não tem a tabela {tabela}")
    desconhecidas = sorted(set(filtro) - set(tipos))
    if desconhecidas:
        raise KeyError(f"{tabela} não tem as colunas {desconhecidas}")
    onde = " AND ".join(f"{_nome(c)} = ?" for c in filtro)
    sql = f"SELECT * FROM {_nome(tabela)}" + (f" WHERE {onde}" if onde else "")
    cursor = banco.execute(sql, list(filtro.values()))
    nomes = [d[0] for d in cursor.description]
    return [{n: _de_volta(v, tipos[n]) for n, v in zip(nomes, linha)} for linha in cursor]


def linhas(ambiente: str, tabela: str, arquivo: Path | None = None, **filtro) -> list[dict]:
    """As linhas de uma tabela da cópia, com os tipos do contrato. `filtro`: coluna=valor."""
    banco = _abrir(ambiente, arquivo)
    try:
        return _ler(banco, tabela, filtro)
    finally:
        banco.close()


def sem_a_copia_por_lojista(registros: list[dict], nomes: list[str]) -> list[dict]:
    """As linhas de uma tabela do ouro como o de-para as gerou.

    Duas coisas parecem iguais e não são:
    - uma linha da base pode virar várias linhas no de-para (um estabelecimento
      tem a atividade principal e as secundárias): todas contam;
    - o ouro repete uma linha para cada lojista ligado a ela, quando o
      `lojista_id` não é coluna do contrato e vem da ligação (a mesma pessoa
      sócia de dois lojistas): conta uma vez.

    `nomes`: as colunas do contrato. Arredonda para cima, para que uma cópia a
    mais apareça como diferença na conferência.
    """
    if "lojista_id" in nomes:
        return list(registros)
    grupos: dict[tuple, list[dict]] = {}
    for r in registros:
        grupos.setdefault((r["_arquivo"], r["_parte"], r["_linha"], tuple(r[n] for n in nomes)), []).append(r)
    saida = []
    for grupo in grupos.values():
        lojistas = len({r.get("lojista_id") for r in grupo})
        saida += grupo[:-(-len(grupo) // lojistas)]
    return saida


def do_lojista(ambiente: str, lojista_id: str, arquivo: Path | None = None) -> dict[str, list[dict]]:
    """O histórico de um lojista: tabela do ouro → as linhas dele (as tabelas sem lojista ficam fora)."""
    banco = _abrir(ambiente, arquivo)
    try:
        tabelas = [t for (t,) in banco.execute(
            "SELECT DISTINCT tabela FROM _colunas WHERE coluna = 'lojista_id' ORDER BY tabela")
            if not t.startswith("_")]
        return {t: _ler(banco, t, {"lojista_id": lojista_id}) for t in tabelas}
    finally:
        banco.close()


def ler_controle(ambiente: str, arquivo: Path | None = None) -> dict[str, str]:
    """As marcas da cópia local (vazio se ainda não há cópia)."""
    arquivo = arquivo or caminho(ambiente)
    if not arquivo.exists():
        return {}
    banco = sqlite3.connect(f"file:{arquivo}?mode=ro", uri=True)
    try:
        return dict(banco.execute("SELECT chave, valor FROM _controle"))
    finally:
        banco.close()


class CopiaDeOutraVersao(Exception):
    """A cópia local do ouro não é da versão atual da base ou do de-para aprovado."""


def conferir_versao(controle: dict[str, str], impressao_da_base: str, impressao_do_de_para: str) -> None:
    """A cópia é da base e do de-para atuais? Senão, CopiaDeOutraVersao."""
    if not controle:
        raise CopiaDeOutraVersao("ainda não há cópia local do ouro")
    if controle.get("impressao_da_base_no_bronze") != impressao_da_base:
        raise CopiaDeOutraVersao(f"a cópia é da base {controle.get('impressao_da_base_no_bronze')}, "
                                 f"e a base atual é {impressao_da_base}")
    if controle.get("impressao_do_de_para") != impressao_do_de_para:
        raise CopiaDeOutraVersao(f"a cópia é do de-para {controle.get('impressao_do_de_para')}, "
                                 f"e o aprovado é {impressao_do_de_para}")
