"""Triagem (nível pesado): por que o lojista não estava pré-aprovado, e o caminho.

Roda primeiro, porque o diagnóstico dela vai aos outros três agentes e ao
Decisor (plano, 5.7). Recebe a nota, a categoria, os critérios com pontos, a
borda e o que falta, já calculados.
"""

from agentes import comum
from agentes.esquemas import ParecerDaTriagem
from agentes.glossario import TRIAGEM, fatos

TAREFA = "triagem"
ESQUEMA = ParecerDaTriagem


def montar_entrada(pedido: dict, partida: dict, resultados: dict, conversa: str) -> str:
    return comum.secoes(pedido=pedido, decisao_de_partida=partida, fatos=fatos(resultados, TRIAGEM),
                        conversa_limpa=conversa)


def pedir(porta, entrada, contexto):
    return comum.pedir(porta, TAREFA, ESQUEMA, entrada, contexto)
