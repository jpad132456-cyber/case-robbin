"""A trilha de uma análise: o que cada passo recebeu e respondeu, quem respondeu, o custo e o tempo.

Toda decisão grava a trilha (uma das travas no código; plano, 5.7). Cada passo é uma
entrada em `passos`, na ordem em que aconteceu:
- estado: o estado da máquina (fluxo/estados.py);
- recebeu / respondeu: o que entrou e o que saiu (para a IA, o texto que ela
  recebeu e o objeto validado que devolveu);
- modelo, origem (api, estrutural ou claude_code), custo_usd, chamadas;
- inicio (data e hora) e tempo_s.

Os três agentes que rodam juntos gravam ao mesmo tempo: a lista tem trava.

`versoes` guarda a política, a semântica, os prompts, os esquemas, a base, o
de-para e a impressão digital da ficha, para comparar execuções.
"""

import hashlib
import json
import threading
import time
from datetime import UTC, datetime
from pathlib import Path

from ia.porta import esquema_comum

RAIZ = Path(__file__).resolve().parent.parent


def impressao_de(objeto) -> str:
    texto = objeto if isinstance(objeto, str) else json.dumps(objeto, ensure_ascii=False, default=str, sort_keys=True)
    return hashlib.sha256(texto.encode("utf-8")).hexdigest()[:16]


def impressao_de_arquivos(padrao: str) -> str:
    return _impressao(sorted(RAIZ.glob(padrao)))


def _impressao(caminhos: list[Path]) -> str:
    h = hashlib.sha256()
    for caminho in caminhos:
        h.update(caminho.name.encode() + b"\0" + caminho.read_bytes())
    return h.hexdigest()[:16]


def impressao_da_semantica() -> str:
    """A semântica de uma análise: `semantica/*.yml`, menos os indicadores (D21 revista)."""
    from motor import semantica

    return _impressao(semantica.arquivos_da_versao())


# As execuções gravadas antes de os indicadores saírem da versão (D21 revista,
# 2026-12-08) guardam a impressão de `semantica/*.yml` com os indicadores. A da
# esquerda é essa; a da direita, a dos mesmos arquivos sem os indicadores,
# conferida no dia da mudança, antes de mexer nos indicadores. Lidas pelo
# relatório e pelo `rodar.py`, as duas são a mesma versão.
SEMANTICA_EQUIVALENTE = {"5a8f3e9bc256bb6e": "28a535c5ad55aef9"}


def comparavel(v: dict | None) -> dict | None:
    """A versão gravada de uma execução, com a impressão antiga da semântica trocada pela equivalente."""
    if v and v.get("semantica") in SEMANTICA_EQUIVALENTE:
        return {**v, "semantica": SEMANTICA_EQUIVALENTE[v["semantica"]]}
    return v


def versoes(politica_versao: int, base: str | None, de_para: str | None) -> dict:
    from agentes import esquemas

    return {
        "politica": politica_versao,
        "politica_arquivos": impressao_de_arquivos("semantica/politica.yml"),
        "semantica": impressao_da_semantica(),
        "prompts": impressao_de_arquivos("agentes/prompts/*.md"),
        "esquemas": impressao_de({e.__name__: esquema_comum(e) for e in esquemas.TODOS}),
        "base": base,
        "de_para": de_para,
    }


def agora() -> str:
    return datetime.now(UTC).isoformat()


class Trilha:
    def __init__(self, passos: list[dict] | None = None):
        self.passos: list[dict] = list(passos or [])
        self._trava = threading.Lock()

    def gravar(self, estado: str, recebeu=None, respondeu=None, inicio: float | None = None, resposta=None,
               **extra) -> dict:
        """Acrescenta um passo. `resposta`: a Resposta da porta de IA, se o passo chamou uma."""
        passo = {"estado": estado, "inicio": agora(),
                 "tempo_s": round(time.perf_counter() - inicio, 4) if inicio is not None else 0.0,
                 "recebeu": recebeu, "respondeu": respondeu}
        if resposta is not None:
            passo.update(modelo=resposta.modelo, provedor=resposta.provedor, origem=resposta.origem,
                         custo_usd=resposta.custo_usd, chamadas=resposta.chamadas, fallback=resposta.fallback,
                         mesmo_modelo_do_autor=resposta.mesmo_modelo_do_autor)
        passo.update(extra)
        with self._trava:
            self.passos.append(passo)
        return passo

    def custo(self) -> float:
        return round(sum(p.get("custo_usd") or 0 for p in self.passos), 6)

    def chamadas(self) -> int:
        return sum(p.get("chamadas") or 0 for p in self.passos)

    def estados(self) -> list[str]:
        return [p["estado"] for p in self.passos]
