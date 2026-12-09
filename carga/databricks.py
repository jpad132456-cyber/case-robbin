"""A única ponte com o Databricks (C23). Só este arquivo importa o `databricks.sdk`.

- O SDK sobe e baixa arquivos do volume e faz consultas pelo armazém SQL.
- A CLI implanta e roda a pipeline (`databricks bundle deploy/run`), porque é
  a ferramenta oficial dos Asset Bundles.

O login é o do navegador (`databricks auth login --profile case-robbin`): o
endereço do workspace e o token ficam só no computador (`~/.databrickscfg` e o
cache da CLI). Aqui só aparece o nome do perfil, lido do `databricks.yml`.
"""

import io
import json
import subprocess
import time
from functools import cache
from pathlib import Path

import yaml
from databricks.sdk import WorkspaceClient
from databricks.sdk.errors import NotFound
from databricks.sdk.service.sql import Disposition, ExecuteStatementRequestOnWaitTimeout, Format, StatementState

RAIZ = Path(__file__).resolve().parent.parent
BUNDLE = RAIZ / "databricks.yml"
PIPELINE = "preparacao"  # a chave da pipeline em resources.pipelines do databricks.yml

FIM = {StatementState.SUCCEEDED, StatementState.FAILED, StatementState.CANCELED, StatementState.CLOSED}


class ErroNoDatabricks(Exception):
    """O Databricks recusou ou não terminou o que foi pedido."""


# ------------------------------------------------------------- o databricks.yml

@cache
def _bundle() -> dict:
    return yaml.safe_load(BUNDLE.read_text(encoding="utf-8"))


def perfil() -> str:
    return _bundle()["workspace"]["profile"]


def catalogo(ambiente: str) -> str:
    """O catálogo do ambiente, como o `databricks.yml` diz (C9)."""
    alvo = _bundle()["targets"].get(ambiente)
    if not alvo:
        raise ErroNoDatabricks(f"o databricks.yml não tem o ambiente {ambiente!r}")
    return alvo["variables"]["catalogo"]


def volume(ambiente: str) -> str:
    """A pasta do pouso no volume: onde a base e as séries chegam antes do bronze."""
    return f"/Volumes/{catalogo(ambiente)}/pouso/arquivos"


# -------------------------------------------------------------------- o SDK

@cache
def cliente() -> WorkspaceClient:
    try:
        return WorkspaceClient(profile=perfil())
    except ValueError as erro:  # perfil ausente ou login vencido
        raise ErroNoDatabricks(f"sem login no Databricks ({erro}). "
                               f"Rode: databricks auth login --profile {perfil()}") from None


def existe(caminho: str) -> bool:
    try:
        cliente().files.get_metadata(caminho)
        return True
    except NotFound:
        return False


def subir(conteudo: bytes, destino: str) -> None:
    """Grava um arquivo no volume. Nunca sobrescreve: o pouso guarda o que chegou."""
    cliente().files.upload(destino, io.BytesIO(conteudo), overwrite=False)


def baixar(caminho: str) -> bytes:
    return cliente().files.download(caminho).contents.read()


@cache
def armazem() -> str:
    """O armazém SQL da conta (a Free Edition tem um só, C19)."""
    armazens = list(cliente().warehouses.list())
    if not armazens:
        raise ErroNoDatabricks("a conta não tem armazém SQL")
    return armazens[0].id


def consultar(sql: str) -> tuple[list[tuple[str, str]], list[list[str | None]]]:
    """Roda uma consulta no armazém SQL: as colunas (nome, tipo) e as linhas, como texto.

    O resultado vem em pedaços (até 25 MB no total, no modo em linha); todos são lidos.
    """
    api = cliente().statement_execution
    resposta = api.execute_statement(
        statement=sql, warehouse_id=armazem(), wait_timeout="30s",
        on_wait_timeout=ExecuteStatementRequestOnWaitTimeout.CONTINUE,
        disposition=Disposition.INLINE, format=Format.JSON_ARRAY)
    while resposta.status.state not in FIM:
        time.sleep(2)
        resposta = api.get_statement(resposta.statement_id)
    if resposta.status.state != StatementState.SUCCEEDED:
        erro = resposta.status.error.message if resposta.status.error else resposta.status.state
        raise ErroNoDatabricks(f"a consulta falhou: {erro}")
    colunas = [(c.name, c.type_text) for c in resposta.manifest.schema.columns]
    linhas = list(resposta.result.data_array or []) if resposta.result else []
    for pedaco in range(1, resposta.manifest.total_chunk_count or 1):
        linhas += api.get_statement_result_chunk_n(resposta.statement_id, pedaco).data_array or []
    return colunas, linhas


CATALOGOS = ("dev", "staging", "prod")
SISTEMA = "information_schema"  # visões do próprio Databricks, que não são do projeto


def tabelas_vivas() -> dict[str, dict[str, str]]:
    """"catalogo.esquema" → {tabela: tipo}, das tabelas vivas dos três catálogos (para a cota, C19 revista)."""
    tipos = {}
    for catalogo_ in CATALOGOS:
        try:
            esquemas = [e.name for e in cliente().schemas.list(catalogo_)]
        except NotFound:
            continue
        for esquema in esquemas:
            if esquema == SISTEMA:
                continue
            tipos[f"{catalogo_}.{esquema}"] = {
                t.name: (t.table_type.value if t.table_type else "") for t in cliente().tables.list(catalogo_, esquema)}
    return tipos


def tabelas_apagadas() -> dict[str, int]:
    """"catalogo.esquema" → quantas tabelas apagadas ainda estão na lixeira (cada uma ocupa 1 vaga por 7 dias)."""
    apagadas = {}
    for esquema in tabelas_vivas():
        _, linhas = consultar(f"SHOW TABLES DROPPED IN {esquema}")
        apagadas[esquema] = len(linhas)
    return apagadas


def cota_da_conta() -> tuple[int, int]:
    """(vagas usadas, limite) de tabelas na conta, pela API. O número pode estar horas atrasado."""
    for q in cliente().resource_quotas.list_quotas():
        if q.quota_name == "table-quota" and "." not in (q.parent_full_name or "."):
            return q.quota_count or 0, q.quota_limit or 0
    raise ErroNoDatabricks("a API não devolveu a cota de tabelas da conta")


def tabelas_do_esquema(ambiente: str, esquema: str) -> list[str]:
    try:
        return sorted(t.name for t in cliente().tables.list(catalogo(ambiente), esquema))
    except NotFound:
        return []


# ------------------------------------------------------------- a CLI (bundle)

def _cli(*argumentos: str, capturar: bool = False) -> str:
    comando = ["databricks", "bundle", *argumentos]
    feito = subprocess.run(comando, cwd=RAIZ, text=True, capture_output=capturar)
    if feito.returncode != 0:
        detalhe = (feito.stderr or "").strip() if capturar else ""
        raise ErroNoDatabricks(f"{' '.join(comando)} falhou (código {feito.returncode}) {detalhe}".strip())
    return feito.stdout if capturar else ""


def implantar(ambiente: str) -> None:
    """Publica esquemas, volume e pipeline do ambiente (Asset Bundles, C23)."""
    _cli("deploy", "-t", ambiente)


def rodar(ambiente: str, so_validar: bool = False) -> None:
    """Roda a pipeline do ambiente e espera terminar. `so_validar`: só confere o desenho."""
    _cli("run", "-t", ambiente, PIPELINE, *(["--validate-only"] if so_validar else []))


def id_da_pipeline(ambiente: str) -> str:
    resumo = json.loads(_cli("summary", "-t", ambiente, "-o", "json", capturar=True))
    return resumo["resources"]["pipelines"][PIPELINE]["id"]


def expectativas_da_ultima_rodada(ambiente: str) -> list[dict]:
    """Quantas linhas passaram e quantas falharam em cada expectativa, na última rodada.

    Lido do registro de eventos da pipeline (eventos `flow_progress`).
    """
    pipeline = id_da_pipeline(ambiente)
    ultima = cliente().pipelines.get(pipeline).latest_updates[0].update_id
    contagem: dict[tuple[str, str], dict] = {}
    pagina = None
    while True:
        consulta = {"max_results": 250, **({"page_token": pagina} if pagina else {})}
        resposta = cliente().api_client.do("GET", f"/api/2.0/pipelines/{pipeline}/events", query=consulta)
        for evento in resposta.get("events", []):
            if evento.get("event_type") != "flow_progress":
                continue
            if evento.get("origin", {}).get("update_id") != ultima:
                continue
            qualidade = evento.get("details", {}).get("flow_progress", {}).get("data_quality", {})
            for item in qualidade.get("expectations", []):
                chave = (item.get("dataset", ""), item.get("name", ""))
                soma = contagem.setdefault(chave, {"tabela": chave[0], "expectativa": chave[1],
                                                   "passaram": 0, "falharam": 0})
                soma["passaram"] += item.get("passed_records", 0)
                soma["falharam"] += item.get("failed_records", 0)
        pagina = resposta.get("next_page_token")
        if not pagina:
            break
    return sorted(contagem.values(), key=lambda c: (c["tabela"], c["expectativa"]))
