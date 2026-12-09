"""O registro dos códigos escritos pela IA e aceitos pelo revisor da base (D26, revista).

Todo código aceito entra aqui na hora, com o estado "a verificar", para o dono
dos dados rever depois. Um caso que se repete pode virar uma operação nova da
lista fechada, com a decisão dele.

Fica em saidas/codigo_da_ia.sqlite (fora do git). SQLite vem com o Python.

Para ver o que está a verificar:
    uv run python -m preenchimento.registro
"""

import json
import sqlite3
import sys
from datetime import datetime, timezone
from pathlib import Path

from ia.configuracao import RAIZ

ARQUIVO = RAIZ / "saidas" / "codigo_da_ia.sqlite"
A_VERIFICAR = "a verificar"

_CRIAR = """
CREATE TABLE IF NOT EXISTS casos (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    data_hora TEXT NOT NULL,
    ambiente TEXT NOT NULL,
    impressao_da_base TEXT NOT NULL,
    tabela TEXT NOT NULL,
    coluna TEXT NOT NULL,
    codigo TEXT NOT NULL,
    prova TEXT NOT NULL,
    conferencia_do_python TEXT NOT NULL,
    revisor TEXT NOT NULL,
    checagens TEXT NOT NULL,
    amostra TEXT NOT NULL,
    modelo_do_preenchedor TEXT NOT NULL,
    modelo_do_revisor TEXT NOT NULL,
    origem TEXT NOT NULL,
    estado TEXT NOT NULL
)
"""


def _conectar(arquivo: Path) -> sqlite3.Connection:
    arquivo.parent.mkdir(parents=True, exist_ok=True)
    conexao = sqlite3.connect(arquivo)
    conexao.execute(_CRIAR)
    return conexao


def gravar(ambiente: str, impressao_da_base: str, tabela: str, coluna: str, codigo: str, prova: list,
           conferencia: list, revisor: dict, checagens: list, amostra: list, modelo_do_preenchedor: str,
           modelo_do_revisor: str, origem: str, arquivo: Path = ARQUIVO) -> int:
    """Grava um código aceito, com o estado "a verificar". Devolve o número do caso."""
    def texto(x):
        return json.dumps(x, ensure_ascii=False, default=str)

    with _conectar(arquivo) as conexao:
        cursor = conexao.execute(
            "INSERT INTO casos (data_hora, ambiente, impressao_da_base, tabela, coluna, codigo, prova, "
            "conferencia_do_python, revisor, checagens, amostra, modelo_do_preenchedor, modelo_do_revisor, "
            "origem, estado) VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)",
            (datetime.now(timezone.utc).isoformat(), ambiente, impressao_da_base, tabela, coluna, codigo,
             texto(prova), texto(conferencia), texto(revisor), texto(checagens), texto(amostra),
             modelo_do_preenchedor, modelo_do_revisor, origem, A_VERIFICAR))
        return cursor.lastrowid


def listar(estado: str | None = A_VERIFICAR, arquivo: Path = ARQUIVO) -> list[dict]:
    if not arquivo.exists():
        return []
    with _conectar(arquivo) as conexao:
        conexao.row_factory = sqlite3.Row
        if estado is None:
            linhas = conexao.execute("SELECT * FROM casos ORDER BY id").fetchall()
        else:
            linhas = conexao.execute("SELECT * FROM casos WHERE estado = ? ORDER BY id", (estado,)).fetchall()
        return [dict(linha) for linha in linhas]


def main() -> int:
    casos = listar()
    if not casos:
        print("Nenhum código da IA a verificar.")
        return 0
    print(f"{len(casos)} códigos da IA a verificar ({ARQUIVO.relative_to(RAIZ)}):\n")
    for caso in casos:
        print(f"#{caso['id']}  {caso['data_hora'][:19]}  {caso['ambiente']}  base {caso['impressao_da_base']}")
        print(f"    {caso['tabela']}.{caso['coluna']}: {caso['codigo']}")
        print(f"    revisor: {json.loads(caso['revisor']).get('motivo', '')}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
