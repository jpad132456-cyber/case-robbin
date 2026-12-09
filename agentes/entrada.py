"""A camada de entrada (porta A, D26): lê a conversa do vendedor e preenche campos.

Tarefa `entrada` (nível leve: Haiku 5.5, reserva Sonnet 5.5). Preenche só os
campos que a base deixou vazios e que o contrato marca como da conversa
(`da_conversa`), cada um com o trecho de onde tirou o valor. O Python confere
o trecho e o tipo (preenchimento/conferir_entrada.py); o revisor da conversa
confere o sentido (agentes/revisor_entrada.py).

Também marca as afirmações do vendedor sobre os três fatos da lista fechada das
contradições (D16r revista), cada uma com o trecho. A IA só aponta o que foi
afirmado; quem compara com a base é o Python (a métrica contradicao_com_a_base).
"""

import json
from typing import Literal

from pydantic import BaseModel, ConfigDict

from agentes import ler_prompt
from ia.porta import Contexto, Porta, Resposta
from motor.contrato import Contrato

TAREFA = "entrada"


class Modelo(BaseModel):
    model_config = ConfigDict(extra="forbid")


class CampoLido(Modelo):
    campo: str
    encontrado: bool
    valor: float | None
    trecho: str | None


class ProdutoLido(Modelo):
    categoria: str | None
    valor: float | None
    trecho: str | None


TipoDeAfirmacao = Literal["contradicao_tempo_de_cliente", "contradicao_pagamento_em_dia",
                          "contradicao_compras_por_mes"]  # a lista fechada (termos.yml, D16r)


class AfirmacaoLida(Modelo):
    tipo: TipoDeAfirmacao
    valor: float | None
    trecho: str | None


class LeituraDaConversa(Modelo):
    campos: list[CampoLido]
    produtos: list[ProdutoLido]
    produtos_encontrados: bool
    afirmacoes: list[AfirmacaoLida]


UNIDADE_DA_AFIRMACAO = {"contradicao_tempo_de_cliente": "meses (nulo se só diz que é cliente)",
                        "contradicao_pagamento_em_dia": "sem valor (sempre nulo)",
                        "contradicao_compras_por_mes": "reais por mês"}


def afirmacoes_pedidas() -> list[dict]:
    """Os três tipos da lista fechada, com o nome e a definição de termos.yml."""
    from motor.semantica import carregar

    termos = {t.id: t for t in carregar().termos}
    return [{"tipo": tipo, "nome": termos[tipo].nome, "definicao": termos[tipo].definicao, "valor": unidade}
            for tipo, unidade in UNIDADE_DA_AFIRMACAO.items()]


def montar_entrada(contrato: Contrato, conversa: str, campos: list[str], quer_produtos: bool,
                   quer_afirmacoes: bool = False) -> str:
    colunas = contrato.colunas()
    pedidos = [{"campo": c, "tipo": colunas[c].tipo.value, "unidade": colunas[c].unidade,
                "significado": colunas[c].significado} for c in campos]
    categorias = [{"codigo": v.codigo, "significado": v.significado}
                  for v in contrato.listas["categoria_de_produto"]]
    return "\n".join([
        "<campos_pedidos>", json.dumps(pedidos, ensure_ascii=False), "</campos_pedidos>",
        "<produtos_pedidos>", "sim" if quer_produtos else "não", "</produtos_pedidos>",
        "<categorias_de_produto>", json.dumps(categorias, ensure_ascii=False), "</categorias_de_produto>",
        *(["<afirmacoes_pedidas>", json.dumps(afirmacoes_pedidas(), ensure_ascii=False), "</afirmacoes_pedidas>"]
          if quer_afirmacoes else []),
        "<conversa>", conversa, "</conversa>",
    ])


def pedir(porta: Porta, contrato: Contrato, conversa: str, campos: list[str], quer_produtos: bool,
          contexto: Contexto, quer_afirmacoes: bool = False) -> Resposta:
    """Uma chamada. Pode lançar SemIA (o pedido espera, D25) ou OrcamentoEstourado."""
    entrada = montar_entrada(contrato, conversa, campos, quer_produtos, quer_afirmacoes)
    return porta.gerar(TAREFA, ler_prompt(TAREFA), entrada, LeituraDaConversa, contexto)
