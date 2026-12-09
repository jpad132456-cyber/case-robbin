"""As execuções gravadas de um ambiente e de uma origem (fase 8).

Cada análise grava `saidas/[<origem>/]<lojista>/<execução>.json` quando
termina, ou `<execução>.parcial.json` quando para (C17, C33); nada é
sobrescrito. Daqui saem:
- o que `rodar.py --continuar` pula (já gravado na versão atual) e o que ele
  retoma (parado em AGUARDANDO_IA);
- as execuções que o relatório da avaliação lê.

"Versão" é a impressão do programa e da base de cada execução
(`fluxo.trilha.versoes`): política, semântica, prompts, esquemas, base e
de-para. Uma execução de outra versão não conta como feita. A versão
gravada é lida por `fluxo.trilha.comparavel`: as execuções de antes de os
indicadores saírem da versão (D21 revista) valem como a mesma versão.

Duas origens juntas (`juntas`): a API e o Claude Code rodam os mesmos modelos
e o mesmo fluxo (C27), e o benchmark pode somar as execuções das duas; cada
execução diz por onde rodou (`origem`). O simulado nunca se junta a elas.
"""

import json
import re
from collections import defaultdict
from pathlib import Path

from fluxo import estados as E
from fluxo.trilha import comparavel, versoes

RAIZ = Path(__file__).resolve().parent.parent
ORIGENS_QUE_SE_JUNTAM = ("api", "claude_code")  # mesmos modelos e mesmo fluxo (C27); o simulado, nunca
_NOME = re.compile(r"^[0-9A-Za-z]+_(?P<pedido>PED\w+?)_\d{8}T\d+Z(?P<parcial>\.parcial)?\.json$")  # CNPJ pode ter letras


def pasta_da_origem(origem: str) -> Path:
    return RAIZ / "saidas" if origem == "api" else RAIZ / "saidas" / origem


def versao_atual(amb) -> dict:
    controle = amb.base.controle
    return versoes(amb.politica.versao, controle.get("impressao_da_base_no_bronze"), controle.get("impressao_do_de_para"))


def origem(s: dict) -> str:
    return s.get("origem") or "api"


def _carimbo(s: dict) -> str:
    return s["execucao"].rsplit("_", 1)[-1]


def _arquivos(pasta: Path, parciais: bool) -> list[Path]:
    saida = []
    for arquivo in sorted(pasta.glob("*/*.json")):
        nome = _NOME.match(arquivo.name)
        if nome and bool(nome.group("parcial")) == parciais:
            saida.append(arquivo)
    return saida


def gravadas(pasta: Path, ambiente: str, versao: dict | None = None) -> dict[str, list[dict]]:
    """Por pedido, as execuções GRAVADAS do ambiente (da versão dada, se houver), da mais antiga à mais nova."""
    por_pedido = defaultdict(list)
    for arquivo in _arquivos(pasta, parciais=False):
        s = json.loads(arquivo.read_text(encoding="utf-8"))
        if s.get("ambiente") != ambiente or s.get("estado") != E.GRAVADO:
            continue
        s["versoes"] = comparavel(s.get("versoes"))  # só na memória: o arquivo não muda
        if versao is not None and s.get("versoes") != versao:
            continue
        s["_arquivo"] = str(arquivo)
        por_pedido[s["pedido_id"]].append(s)
    return {p: sorted(v, key=_carimbo) for p, v in por_pedido.items()}


def juntas(pastas: list[Path], ambiente: str, versao: dict | None = None) -> dict[str, list[dict]]:
    """As execuções GRAVADAS de várias pastas de origem, juntas por pedido, da mais antiga à mais nova."""
    por_pedido = defaultdict(list)
    for pasta in dict.fromkeys(pastas):
        for p, execucoes in gravadas(pasta, ambiente, versao).items():
            por_pedido[p] += execucoes
    return {p: sorted(v, key=_carimbo) for p, v in por_pedido.items()}


def paradas(pasta: Path, ambiente: str, versao: dict) -> dict[str, Path]:
    """Por pedido, a execução mais nova parada em AGUARDANDO_IA na versão dada (a que se retoma)."""
    achadas = {}
    for arquivo in _arquivos(pasta, parciais=True):
        s = json.loads(arquivo.read_text(encoding="utf-8"))
        if s.get("ambiente") != ambiente or s.get("estado") != E.AGUARDANDO_IA:
            continue
        if comparavel(s.get("versoes") or (s.get("dados") or {}).get("versoes")) != versao:
            continue
        achadas[s["pedido_id"]] = arquivo  # os arquivos vêm em ordem: fica o mais novo
    return achadas


def passou_pelos_agentes(s: dict) -> bool:
    return any(p.get("estado") == E.AGENTES for p in s.get("trilha") or [])
