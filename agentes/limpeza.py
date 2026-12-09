"""LIMPEZA (D17): aponta os trechos do texto livre sobre atributo proibido.

Tarefa `limpeza` (nível leve). A IA só aponta o trecho e a categoria; quem tira é
o Python (fluxo/limpeza.py), que confere que o trecho existe no texto e grava o
que tirou. Os agentes nunca leem o texto original.
"""

from agentes import comum
from agentes.esquemas import Limpeza

TAREFA = "limpeza"
ESQUEMA = Limpeza


def montar_entrada(texto: str) -> str:
    return comum.secoes(texto=texto)


def pedir(porta, entrada, contexto):
    return comum.pedir(porta, TAREFA, ESQUEMA, entrada, contexto)
