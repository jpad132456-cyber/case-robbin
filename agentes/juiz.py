"""Juiz (Opus): lê o parecer e a trilha e aponta; não muda nada (C1, plano 5.8).

Confere: número fora da trilha, termo fora da semântica, incoerência entre a
justificativa e a decisão, atributo proibido citado e trecho proibido que a
limpeza deixou passar (D17). Cada ponto diz se, corrigido, poderia mudar a
decisão; só esses (e os da D17, sempre) mandam a análise para a lista de
revisão, e todos ficam gravados. Quem decide é o dono da política
(fluxo/revisao.py).
"""

from agentes import comum
from agentes.esquemas import Julgamento
from agentes.glossario import lista_de_ids

TAREFA = "juiz"
ESQUEMA = Julgamento


def montar_entrada(parecer: dict, trilha: dict, texto_limpo: str, removidos: list[dict]) -> str:
    """`removidos`: só a categoria e quantas vezes; o trecho tirado não sai da trilha (D17)."""
    return comum.secoes(ids_da_semantica=lista_de_ids(), parecer=parecer, trilha=trilha,
                        texto_limpo=texto_limpo, o_que_a_limpeza_tirou=removidos)


def pedir(porta, entrada, contexto):
    return comum.pedir(porta, TAREFA, ESQUEMA, entrada, contexto)
