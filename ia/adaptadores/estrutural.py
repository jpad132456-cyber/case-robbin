"""Adaptador estrutural: um provedor simulado, só para o ambiente dev.

Não chama IA nenhuma e não custa nada. Para cada pedido, devolve um objeto
vazio que passa no esquema pedido:
- texto → "(simulado)" (não vazio: o Python recusa justificativa vazia de agente);
  número → 0; sim ou não → false; lista → [];
- lista fechada → o primeiro valor; "valor ou nulo" → nulo;
- data e hora → um marcador fixo (1970-01-01), porque o pydantic não aceita data vazia.

Serve para testar o encanamento do programa sem gastar: o de-para chegando, as
checagens, a máquina de estados, as pausas, as trocas e a telemetria. Não diz
nada sobre a qualidade da IA, por isso:
- só existe em dev: a configuração recusa este provedor em staging e prod, e a
  porta simulada só abre em dev;
- grava numa telemetria separada (`telemetria_simulada.jsonl`), para nunca se
  misturar aos números reais;
- toda resposta sai marcada como simulada, e nada simulado entra em resultado.
"""

import itertools
import json

from ia.tipos import NAO_INFORMADO, Adaptador, Pedido, RespostaBruta

MARCADORES = {"date": "1970-01-01", "date-time": "1970-01-01T00:00:00Z", "time": "00:00:00"}
TEXTO = "(simulado)"
_contador = itertools.count(1)


def vazio(esquema: dict):
    """O valor mais vazio que ainda passa no esquema."""
    if "const" in esquema:
        return esquema["const"]
    if "enum" in esquema:
        return esquema["enum"][0]
    for chave in ("anyOf", "oneOf"):
        if chave in esquema:
            opcoes = esquema[chave]
            nulo = next((o for o in opcoes if o.get("type") == "null"), None)
            return None if nulo is not None else vazio(opcoes[0])
    if "allOf" in esquema:
        return vazio(esquema["allOf"][0])
    tipo = esquema.get("type")
    if isinstance(tipo, list):
        return None if "null" in tipo else vazio({**esquema, "type": tipo[0]})
    if tipo == "object":
        return {nome: vazio(sub) for nome, sub in esquema.get("properties", {}).items()}
    if tipo == "array":
        return []
    if tipo == "string":
        return MARCADORES.get(esquema.get("format"), TEXTO)
    if tipo in ("integer", "number"):
        return 0
    if tipo == "boolean":
        return False
    if tipo == "null":
        return None
    raise ValueError(f"tipo de esquema que o simulador não conhece: {esquema}")


class AdaptadorEstrutural(Adaptador):
    nome = "estrutural"
    simulado = True

    def gerar(self, pedido: Pedido) -> RespostaBruta:
        return RespostaBruta(
            texto=json.dumps(vazio(pedido.esquema), ensure_ascii=False),
            modelo_efetivo="estrutural (simulado)",
            stop_reason="end_turn",
            id_requisicao=f"simulado-{next(_contador)}",
            versao_api="simulado",
            tokens_entrada=0,
            tokens_saida=0,
            tokens_raciocinio=0,
            tokens_cache_leitura=0,
            tokens_cache_escrita=0,
            tentativas_sdk_usadas=0,
            parametros_enviados={"esforco": pedido.esforco.value, "max_tokens": pedido.max_tokens},
            parametros_efetivos={"simulado": "nenhum modelo foi chamado"},
            impressao_do_sistema=NAO_INFORMADO,
        )

    def conferir_temperatura(self, modelo: str) -> str:
        return "não se aplica: provedor simulado"
