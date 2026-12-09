"""Comercial (nível leve): relação, compra média e tendência, dependência, crescimento após crédito, tipo de compra, mix e experiência no setor.

Roda ao mesmo tempo que os outros dois, depois da Triagem (plano, 5.7). Recebe
só os fatos da sua lista (agentes/glossario.py), o diagnóstico da Triagem e o
texto limpo.
"""

from agentes import comum
from agentes.esquemas import ParecerDeAgente
from agentes.glossario import COMERCIAL, fatos

TAREFA = "comercial"
ESQUEMA = ParecerDeAgente


def montar_entrada(pedido: dict, partida: dict, resultados: dict, triagem: dict, conversa: str) -> str:
    return comum.secoes(pedido=pedido, decisao_de_partida=partida, fatos=fatos(resultados, COMERCIAL),
                        diagnostico_da_triagem=triagem, conversa_limpa=conversa)


def pedir(porta, entrada, contexto):
    return comum.pedir(porta, TAREFA, ESQUEMA, entrada, contexto)
