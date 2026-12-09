"""Decisor (nível pesado): junta os quatro pareceres e propõe o ajuste (D16a, D16e).

Pode subir ou descer uma categoria, propor um valor menor (nunca maior) e
acrescentar condição da lista; para recusar, cita um fato do Python. O que ele
propõe passa pelas travas do Python (fluxo/travas.py), que têm a última palavra.
Recebe, para cada categoria vizinha, o valor que o Python permitiria nela, e
as bandeiras do pedido (fluxo/bandeiras.py): o que a nota não viu, cada uma com
uma resposta obrigatória.
"""

from agentes import comum
from agentes.esquemas import Decisao
from agentes.glossario import DECISOR, fatos

TAREFA = "decisor"
ESQUEMA = Decisao


def montar_entrada(pedido: dict, partida: dict, resultados: dict, pareceres: dict, por_categoria: list[dict],
                   conversa: str, bandeiras: list[dict]) -> str:
    return comum.secoes(pedido=pedido, decisao_de_partida=partida, fatos=fatos(resultados, DECISOR),
                        bandeiras=bandeiras, permitido_por_categoria=por_categoria, pareceres=pareceres,
                        conversa_limpa=conversa)


def pedir(porta, entrada, contexto):
    return comum.pedir(porta, TAREFA, ESQUEMA, entrada, contexto)
