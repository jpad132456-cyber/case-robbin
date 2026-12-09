"""A conferência do Python na porta A (D26): o trecho existe na conversa? O tipo está certo?

Nenhum valor passa daqui sem trecho: o que falhar é recusado e vira pergunta
ao vendedor. O sentido (o valor bate com o trecho?) é do revisor da conversa.

- O trecho precisa estar na conversa, letra por letra. A comparação só junta
  espaços repetidos e quebras de linha, porque o modelo às vezes os altera.
- O trecho tem até TRECHO_MAXIMO caracteres: um trecho do tamanho da conversa
  inteira não aponta de onde o valor saiu.
- Reais: número positivo. Inteiro: número inteiro positivo. Lista: um código
  da lista do contrato.
"""

import math
from dataclasses import dataclass, field
from decimal import Decimal

from motor.contrato import Coluna, Contrato, Tipo

TRECHO_MAXIMO = 300
ITENS = {"pedido_produtos"}  # tabelas da conversa com vários itens por pedido


def normalizar(texto: str) -> str:
    return " ".join(texto.split())


def trecho_existe(trecho: str | None, conversa: str) -> bool:
    if not trecho or not trecho.strip():
        return False
    return normalizar(trecho) in normalizar(conversa)


def conferir_valor(valor, coluna: Coluna, contrato: Contrato):
    """O valor no tipo do contrato, ou ValueError com o motivo."""
    if valor is None:
        raise ValueError("sem valor")
    if coluna.tipo in (Tipo.reais, Tipo.inteiro):
        if isinstance(valor, bool) or not isinstance(valor, (int, float)) or not math.isfinite(valor):
            raise ValueError("não é um número")
        if valor <= 0:
            raise ValueError("precisa ser maior que zero")
        if coluna.tipo is Tipo.inteiro:
            if float(valor) != int(valor):
                raise ValueError("precisa ser um número inteiro")
            return int(valor)
        return Decimal(str(round(float(valor), 2)))
    if coluna.tipo is Tipo.lista:
        if valor not in {v.codigo for v in contrato.listas[coluna.lista]}:
            raise ValueError("código fora da lista")
        return valor
    raise ValueError(f"tipo {coluna.tipo.value} não vem da conversa")


@dataclass
class CampoConferido:
    id: str  # "pedidos.valor", ou "pedido_produtos[1]" para um item
    tabela: str
    valores: dict  # coluna → valor, já no tipo do contrato
    trecho: str | None
    aceito: bool
    motivo: str
    significado: str = ""
    brutos: dict = field(default_factory=dict)


def campos_da_conversa(contrato: Contrato) -> list[str]:
    """As colunas que a camada de entrada pode preencher, fora as de itens."""
    return [nome for nome, c in contrato.colunas().items() if c.da_conversa and nome.split(".")[0] not in ITENS]


def conferir(leitura, conversa: str, campos: list[str], quer_produtos: bool, contrato: Contrato
             ) -> list[CampoConferido]:
    """Confere a leitura da camada de entrada. Só o que foi pedido é considerado."""
    colunas = contrato.colunas()
    conferidos = []
    lidos = {c.campo: c for c in leitura.campos}
    for nome in campos:
        tabela, coluna = nome.split(".")
        lido = lidos.get(nome)
        base = dict(id=nome, tabela=tabela, significado=colunas[nome].significado)
        if lido is None or not lido.encontrado:
            conferidos.append(CampoConferido(**base, valores={}, trecho=None, aceito=False,
                                             motivo="não encontrado na conversa"))
            continue
        motivo = _motivo_do_trecho(lido.trecho, conversa)
        valores = {}
        if motivo is None:
            try:
                valores = {coluna: conferir_valor(lido.valor, colunas[nome], contrato)}
            except ValueError as erro:
                motivo = f"valor recusado: {erro}"
        conferidos.append(CampoConferido(**base, valores=valores, trecho=lido.trecho, aceito=motivo is None,
                                         motivo=motivo or "trecho e tipo conferidos",
                                         brutos={coluna: lido.valor}))
    if quer_produtos:
        if not leitura.produtos:
            conferidos.append(CampoConferido(
                id="pedido_produtos", tabela="pedido_produtos", valores={}, trecho=None, aceito=False,
                motivo="nenhum produto na conversa", significado="Os produtos do pedido."))
        for i, p in enumerate(leitura.produtos, start=1):
            motivo = _motivo_do_trecho(p.trecho, conversa)
            valores = {}
            if motivo is None:
                try:
                    valores = {
                        "categoria": conferir_valor(p.categoria, colunas["pedido_produtos.categoria"], contrato),
                        "valor": conferir_valor(p.valor, colunas["pedido_produtos.valor"], contrato)}
                except ValueError as erro:
                    motivo = f"produto recusado: {erro}"
            conferidos.append(CampoConferido(
                id=f"pedido_produtos[{i}]", tabela="pedido_produtos", valores=valores, trecho=p.trecho,
                aceito=motivo is None, motivo=motivo or "trecho e tipo conferidos",
                significado="Um produto do pedido: a categoria e o valor em reais.",
                brutos={"categoria": p.categoria, "valor": p.valor}))
    return conferidos


def _motivo_do_trecho(trecho: str | None, conversa: str) -> str | None:
    if not trecho or not trecho.strip():
        return "sem trecho"
    if len(trecho) > TRECHO_MAXIMO:
        return f"trecho com mais de {TRECHO_MAXIMO} caracteres"
    if not trecho_existe(trecho, conversa):
        return "o trecho não está na conversa"
    return None


# --- Afirmações da lista fechada das contradições (D16r revista) -----------------

AFIRMACOES = "afirmacoes"
COM_VALOR = {"contradicao_tempo_de_cliente": False, "contradicao_compras_por_mes": True,
             "contradicao_pagamento_em_dia": None}  # True: valor obrigatório; False: opcional; None: sem valor


def conferir_afirmacoes(leitura, conversa: str) -> list[CampoConferido]:
    """Confere o trecho e o valor de cada afirmação. O sentido é do revisor; a comparação com a base, da métrica."""
    from motor.semantica import carregar

    termos = {t.id: t for t in carregar().termos}
    conferidos = []
    for i, a in enumerate(leitura.afirmacoes, start=1):
        motivo = _motivo_do_trecho(a.trecho, conversa)
        valor = None
        if motivo is None and COM_VALOR[a.tipo] is not None and (a.valor is not None or COM_VALOR[a.tipo]):
            if isinstance(a.valor, bool) or not isinstance(a.valor, (int, float)) or not math.isfinite(a.valor) \
                    or a.valor <= 0:
                motivo = "afirmação recusada: valor ausente ou não positivo"
            else:
                valor = Decimal(str(round(float(a.valor), 2)))
        conferidos.append(CampoConferido(
            id=f"afirmacao[{i}]", tabela=AFIRMACOES, valores={"tipo": a.tipo, "valor": valor}, trecho=a.trecho,
            aceito=motivo is None, motivo=motivo or "trecho e valor conferidos",
            significado=termos[a.tipo].definicao, brutos={"tipo": a.tipo, "valor": a.valor}))
    return conferidos
