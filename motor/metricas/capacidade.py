"""Capacidade de pagar, com autorização, nos casos de borda (D16m).

Sem a autorização chegada, os três critérios ficam fora da soma e do mínimo e
do máximo da nota ("sem autorização"). Com ela, a falta de uma das fontes
também fica fora (neutro, D15b).
"""

from decimal import Decimal

from motor.metricas import metrica
from motor.metricas.apoio import (arredondar, compras_totais_verificadas, itens_12m, menos_meses, mes, mes_menos,
                                  meses_ativos, na_janela, pct, razao)

SEM = "sem autorização do lojista (só nos casos de borda, D16m)"


def _meses_completos(ctx, n: int) -> list[str]:
    """Os n meses completos antes do mês do pedido, como AAAA-MM."""
    atual = mes(ctx.ficha.dia)
    return [f"{a:04d}-{m:02d}" for a, m in (mes_menos(atual, k) for k in range(1, n + 1))]


def compras_totais_mensais(ctx) -> Decimal | None:
    """Compras mensais de todos os fornecedores: compras na distribuidora ÷ dependência verificada (D14, D16m)."""
    totais = compras_totais_verificadas(ctx)
    if totais is None:
        return None
    ativos = meses_ativos(itens_12m(ctx)) or ctx.politica.definicoes.janela_meses
    return totais / ativos


@metrica("venda_cartao_sobre_compras_totais")
def venda_cartao_sobre_compras_totais(ctx):
    if not ctx.autorizacao:
        return ctx.sem_autorizacao(SEM)
    c = ctx.politica.criterios[ctx.atual].cortes
    totais = compras_totais_mensais(ctx)
    if totais is None:
        return ctx.falta("sem notas fiscais de entrada: a dependência não é verificada",
                         ["autorizados_notas_fiscais.valor"])
    meses = _meses_completos(ctx, int(c["meses"]))
    vendas = [Decimal(r["valor"] or 0) for r in ctx.ficha.t("autorizados_recebiveis") if r.get("mes") in meses]
    if not vendas:
        return ctx.falta("sem agenda de recebíveis nos 3 meses", ["autorizados_recebiveis.valor"])
    media = sum(vendas, Decimal(0)) / len(vendas)
    vezes = razao(media, totais)
    pontos = 1 if vezes >= c["bom_a_partir_de_vezes"] else -1 if vezes < c["ruim_abaixo_de_vezes"] else 0
    return ctx.criterio(pontos, arredondar(vezes), venda_cartao_mensal=arredondar(media),
                        compras_totais_mensais=arredondar(totais), meses=meses)


@metrica("divida_no_sistema_financeiro", depende=["receita_estimada"])
def divida_no_sistema_financeiro(ctx):
    if not ctx.autorizacao:
        return ctx.sem_autorizacao(SEM)
    linhas = ctx.ficha.t("autorizados_scr")
    if not linhas:
        return ctx.falta("sem dívida no sistema financeiro (SCR) autorizada", ["autorizados_scr.divida_total"])
    c = ctx.politica.criterios[ctx.atual].cortes
    total = sum((Decimal(l.get("divida_total") or 0) for l in linhas), Decimal(0))
    vencida = sum((Decimal(l.get("divida_vencida_30") or 0) for l in linhas), Decimal(0))
    if compras_totais_verificadas(ctx) is None:
        # Sem notas fiscais, só a dívida vencida conta (D16m).
        return ctx.criterio(-2 if vencida > 0 else 0, None, divida_vencida_30=arredondar(vencida),
                            motivo="sem notas fiscais: só a dívida vencida conta")
    receita_12 = (ctx.v("receita_estimada") or Decimal(0)) * 12
    razao_pct = pct(total, receita_12)
    if vencida > 0 or (razao_pct is not None and razao_pct > c["ruim_acima_de_pct"]):
        pontos = -2
    elif razao_pct is not None and razao_pct <= c["bom_ate_pct"]:
        pontos = 1
    else:
        pontos = 0
    return ctx.criterio(pontos, arredondar(razao_pct), divida_total=arredondar(total),
                        divida_vencida_30=arredondar(vencida), receita_estimada_12_meses=arredondar(receita_12))


@metrica("folga_de_caixa")
def folga_de_caixa(ctx):
    if not ctx.autorizacao:
        return ctx.sem_autorizacao(SEM)
    c = ctx.politica.criterios[ctx.atual].cortes
    valor = ctx.ficha.pedido.get("valor")
    if valor is None:
        return ctx.falta("valor do pedido não informado", ["pedidos.valor"], quando_falta="pedir dado")
    dia = ctx.ficha.dia
    inicio = menos_meses(dia, int(c["meses"]))
    saldos = [Decimal(l["saldo"] or 0) for l in ctx.ficha.t("autorizados_open_finance")
              if l.get("data") and na_janela(l["data"], inicio, dia)]
    if not saldos:
        return ctx.falta("sem saldo da conta (Open Finance) nos 3 meses", ["autorizados_open_finance.saldo"])
    media = sum(saldos, Decimal(0)) / len(saldos)
    parte = pct(media, valor)
    pontos = 1 if parte >= c["bom_a_partir_de_pct"] else -1 if parte < c["ruim_abaixo_de_pct"] else 0
    return ctx.criterio(pontos, arredondar(parte), saldo_medio=arredondar(media), dias=len(saldos))
