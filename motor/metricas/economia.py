"""Momento da economia, por séries nacionais públicas e reais (D16q, D16u).

As mensais (vendas do setor e inadimplência das empresas) são lidas no mês que
fica 3 meses antes do pedido, porque saem semanas depois; a Selic, na data do
pedido. Série faltando: neutro (o indicador não bate).
"""

from datetime import date
from decimal import Decimal

from motor.metricas import metrica
from motor.metricas.apoio import arredondar, menos_meses, mes, mes_menos


def _por_mes(ctx, nome: str) -> dict[tuple[int, int], Decimal]:
    return {mes(d): Decimal(v) for d, v in ctx.ficha.serie(nome) if v is not None}


def _mes_de_leitura(ctx) -> tuple[int, int]:
    return mes_menos(mes(ctx.ficha.dia), ctx.politica.economia.defasagem_das_mensais_meses)


def _texto(m: tuple[int, int]) -> str:
    return f"{m[0]:04d}-{m[1]:02d}"


@metrica("vendas_do_setor_caindo")
def vendas_do_setor_caindo(ctx):
    e = ctx.politica.economia
    serie = _por_mes(ctx, "vendas_do_setor")
    fim = _mes_de_leitura(ctx)
    n = e.comparar_com_meses_antes
    recentes = [serie.get(mes_menos(fim, k)) for k in range(n)]
    anteriores = [serie.get(mes_menos(fim, n + k)) for k in range(n)]
    if None in recentes or None in anteriores:
        return ctx.falta(f"série de vendas do setor incompleta até {_texto(fim)}", ["series_publicas.vendas_do_setor"],
                         se_pesa_contra=False)
    variacao = (sum(recentes) / sum(anteriores) - 1) * 100
    return ctx.sinal(variacao <= -e.vendas_queda_pct, variacao_pct=arredondar(variacao), mes_lido=_texto(fim))


def _selic_em(ctx, dia: date) -> Decimal | None:
    valores = [(d, v) for d, v in ctx.ficha.serie("selic") if d <= dia and v is not None]
    return Decimal(valores[-1][1]) if valores else None


@metrica("juros_subindo")
def juros_subindo(ctx):
    e = ctx.politica.economia
    antes_dia = menos_meses(ctx.ficha.dia, e.comparar_com_meses_antes)
    agora, antes = _selic_em(ctx, ctx.ficha.dia), _selic_em(ctx, antes_dia)
    if agora is None or antes is None:
        return ctx.falta("série da Selic sem valor na data", ["series_publicas.selic"], se_pesa_contra=False)
    alta = agora - antes
    return ctx.sinal(alta >= e.selic_alta_pontos, selic=agora, selic_12_meses_antes=antes, alta_pontos=alta)


@metrica("inadimplencia_das_empresas_subindo")
def inadimplencia_das_empresas_subindo(ctx):
    e = ctx.politica.economia
    serie = _por_mes(ctx, "inadimplencia_empresas")
    fim = _mes_de_leitura(ctx)
    agora, antes = serie.get(fim), serie.get(mes_menos(fim, e.comparar_com_meses_antes))
    if agora is None or antes is None:
        return ctx.falta(f"série de inadimplência das empresas sem {_texto(fim)}",
                         ["series_publicas.inadimplencia_empresas"], se_pesa_contra=False)
    alta = agora - antes
    return ctx.sinal(alta >= e.inadimplencia_alta_pontos, inadimplencia=agora, doze_meses_antes=antes,
                     alta_pontos=alta, mes_lido=_texto(fim))


@metrica("momento_ruim", depende=["vendas_do_setor_caindo", "juros_subindo", "inadimplencia_das_empresas_subindo"])
def momento_ruim(ctx):
    ids = ["vendas_do_setor_caindo", "juros_subindo", "inadimplencia_das_empresas_subindo"]
    ruins = [i for i in ids if ctx.v(i) is True and ctx.calculado(i)]
    return ctx.sinal(bool(ruins), indicadores_ruins=ruins)
