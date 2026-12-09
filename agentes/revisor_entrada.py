"""O revisor da conversa (porta A, D26): confere se cada valor bate com o trecho.

Tarefa `revisor_conversa` (Sonnet 5.5, reserva Opus 5.5): modelo diferente do
da camada de entrada. Recebe só os campos que o Python já aceitou.
"""

import json

from pydantic import BaseModel, ConfigDict

from agentes import ler_prompt
from ia.porta import Contexto, Porta, Resposta

TAREFA = "revisor_conversa"
PROMPT = "revisor_entrada"


class Modelo(BaseModel):
    model_config = ConfigDict(extra="forbid")


class Veredicto(Modelo):
    id: str
    confere: bool
    motivo: str


class RevisaoDaConversa(Modelo):
    vereditos: list[Veredicto]


def montar_entrada(conversa: str, campos: list[dict]) -> str:
    return "\n".join(["<conversa>", conversa, "</conversa>",
                      "<campos>", json.dumps(campos, ensure_ascii=False, default=str), "</campos>"])


def pedir(porta: Porta, conversa: str, campos: list[dict], contexto: Contexto) -> Resposta:
    """`campos`: [{id, significado, valor, trecho}]. `contexto.modelo_do_autor`: o da entrada."""
    return porta.gerar(TAREFA, ler_prompt(PROMPT), montar_entrada(conversa, campos), RevisaoDaConversa, contexto)
