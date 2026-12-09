"""Sobe a base e as séries públicas para o pouso, o volume onde tudo chega antes do bronze (C9).

A base sobe exatamente como chegou, byte a byte, numa pasta com a impressão
digital da versão: `base/<impressão>/<caminho>`. A mesma impressão marca o
de-para dessa versão (D26), o que liga o bronze ao de-para que vale para ele.

Depois dos arquivos sobe o manifesto (`manifestos/base_<impressão>.json`), com
o que o Python leu de cada arquivo. Ele sobe por último e serve de marca de
"versão completa": se o manifesto já está no pouso, essa versão não sobe de novo.

O resultado do de-para (C28) sobe do mesmo jeito para `prata/<base>_<de-para>/`,
com o manifesto `manifestos/prata_<base>_<de-para>_<hora>.json` por último.
"""

import json
from pathlib import Path

from carga import databricks
from preenchimento.perfil import Arquivo, impressao_do_conjunto


def manifesto(arquivos: dict[str, Arquivo]) -> dict:
    """O que o Python leu de cada arquivo da versão da base."""
    return {
        "impressao_da_base": impressao_do_conjunto(arquivos),
        "arquivos": [
            {"caminho": caminho, "impressao": a.impressao, "linhas": len(a.linhas),
             "codificacao": a.codificacao, "separador": a.separador, "cabecalho": a.cabecalho}
            for caminho, a in sorted(arquivos.items())
        ],
    }


def caminho_do_manifesto(ambiente: str, impressao: str) -> str:
    return f"{databricks.volume(ambiente)}/manifestos/base_{impressao}.json"


def subir_base(ambiente: str, pasta: Path, arquivos: dict[str, Arquivo]) -> bool:
    """Sobe a versão da base, se ainda não está no pouso. Devolve se subiu algo."""
    conteudo_do_manifesto = manifesto(arquivos)
    impressao = conteudo_do_manifesto["impressao_da_base"]
    destino_do_manifesto = caminho_do_manifesto(ambiente, impressao)
    if databricks.existe(destino_do_manifesto):
        return False
    raiz = f"{databricks.volume(ambiente)}/base/{impressao}"
    for caminho in sorted(arquivos):
        destino = f"{raiz}/{caminho}"
        # Uma subida interrompida deixa arquivos sem manifesto: os que já estão lá ficam.
        if not databricks.existe(destino):
            databricks.subir((pasta / caminho).read_bytes(), destino)
    texto = json.dumps(conteudo_do_manifesto, ensure_ascii=False, indent=1)
    databricks.subir(texto.encode("utf-8"), destino_do_manifesto)
    return True


def subir_series(ambiente: str, pasta: Path) -> bool:
    """Sobe uma consulta das séries públicas (`lakehouse/series_publicas/<carimbo>/`)."""
    raiz = f"{databricks.volume(ambiente)}/series/{pasta.name}"
    marca = f"{raiz}/consulta.json"
    if databricks.existe(marca):
        return False
    for arquivo in sorted(pasta.glob("*.json")):
        if arquivo.name != "consulta.json" and not databricks.existe(f"{raiz}/{arquivo.name}"):
            databricks.subir(arquivo.read_bytes(), f"{raiz}/{arquivo.name}")
    databricks.subir((pasta / "consulta.json").read_bytes(), marca)  # por último: a consulta está completa
    return True


def subir_prata(ambiente: str, arquivos: dict[str, bytes], conteudo_do_manifesto: dict) -> str:
    """Sobe o resultado do de-para (`carga/prata.py`) para `prata/<base>_<de-para>/`.

    Os arquivos que já estão lá ficam (o mesmo de-para na mesma base dá o mesmo
    resultado). O manifesto sobe sempre, por último, com a hora no nome: a prata
    lê a versão do manifesto mais recente, então cada preparação marca a versão
    que acabou de subir, mesmo que ela já estivesse no pouso. Devolve a pasta.
    """
    versao = f"{conteudo_do_manifesto['impressao_da_base']}_{conteudo_do_manifesto['impressao_do_de_para']}"
    raiz = f"{databricks.volume(ambiente)}/prata/{versao}"
    for nome, conteudo in sorted(arquivos.items()):
        destino = f"{raiz}/{nome}"
        if not databricks.existe(destino):
            databricks.subir(conteudo, destino)
    texto = json.dumps(conteudo_do_manifesto, ensure_ascii=False, indent=1)
    marca = f"{databricks.volume(ambiente)}/manifestos/prata_{versao}_{conteudo_do_manifesto['gravado_em']}.json"
    databricks.subir(texto.encode("utf-8"), marca)
    return raiz
