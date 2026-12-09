"""As regras duras: recusa automática, sem IA (D23, D16g).

Cada regra é uma métrica da semântica, calculada pelo mesmo id (em
`motor/metricas/`). Aqui fica só a lista delas e a leitura do resultado:
- se alguma bate, a decisão é recusar, e nenhuma IA muda isso (só o
  comprovante de pagamento à distribuidora, em produção, D22);
- se o dado de uma regra falta, ninguém sabe se ela bateria: o pedido vai para
  o analista (D15b), a menos que outra regra já tenha batido.

Nenhuma regra dura manda para o analista por si (D16g).
"""

from motor.metricas import FALTA, Resultado

REGRAS = (
    "atraso_em_aberto_com_a_robbin",      # D23: qualquer parcela vencida e não paga na Robbin
    "cnpj_irregular",                     # D16g: baixado, inapto ou suspenso
    "atraso_grave_com_a_distribuidora",   # D16g: 30 dias ou mais em aberto (D22: comprovante, em produção)
    "restricao_ativa_no_cnpj",            # D16g: negativação (PEFIN, REFIN, cheque sem fundo) ou protesto
)


def batem(resultados: dict[str, Resultado]) -> list[str]:
    """As regras duras que bateram."""
    return [r for r in REGRAS if resultados[r].valor is True and resultados[r].situacao != FALTA]


def sem_dado(resultados: dict[str, Resultado]) -> list[str]:
    """As regras duras que não puderam ser conferidas por falta de dado."""
    return [r for r in REGRAS if resultados[r].situacao == FALTA]
