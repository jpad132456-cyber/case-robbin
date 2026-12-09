"""Risco e capacidade (nível pesado): pagamento, Robbin e exposição, bureau e CPF, capacidade (autorizados), sinais à IA contra e momento da economia.

Roda ao mesmo tempo que os outros dois, depois da Triagem (plano, 5.7). Recebe
só os fatos da sua lista (agentes/glossario.py), o diagnóstico da Triagem e o
texto limpo.
"""

from agentes import comum
from agentes.esquemas import ParecerDeAgente
from agentes.glossario import RISCO, fatos

TAREFA = "risco"
ESQUEMA = ParecerDeAgente


def montar_entrada(pedido: dict, partida: dict, resultados: dict, triagem: dict, conversa: str) -> str:
    return comum.secoes(pedido=pedido, decisao_de_partida=partida, fatos=fatos(resultados, RISCO),
                        diagnostico_da_triagem=triagem, conversa_limpa=conversa)


def pedir(porta, entrada, contexto):
    return comum.pedir(porta, TAREFA, ESQUEMA, entrada, contexto)
