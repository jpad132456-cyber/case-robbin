"""Comprovante de pagamento (D22, só em produção): lê o comprovante colado pelo vendedor.

Confere quem recebeu, o valor e a data contra o compromisso em aberto. A IA
diz se aceita, com o trecho; o Python confere de novo o trecho, o valor e a
data (fluxo/comprovante.py). Na demonstração, a base é fixa e não há janela:
o passo grava "não se aplica" (C25).
"""

from agentes import comum
from agentes.esquemas import LeituraDoComprovante

TAREFA = "comprovante"
ESQUEMA = LeituraDoComprovante


def montar_entrada(compromisso: dict, texto: str) -> str:
    return comum.secoes(compromisso=compromisso, comprovante=texto)


def pedir(porta, entrada, contexto):
    return comum.pedir(porta, TAREFA, ESQUEMA, entrada, contexto)
