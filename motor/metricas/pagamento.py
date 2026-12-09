"""Pagamento à distribuidora: em dia, atraso, piora, folga, renegociação e devoluções (D14, D16b, D16d, D16k, D16l)."""

from decimal import Decimal

from motor.metricas import metrica
from motor.metricas.apoio import (arredondar, menos_dias, menos_meses, na_janela, pct, pct_em_dia,
                                  titulos_do_lojista, vencidos_na_janela)


def _janela(ctx) -> int:
    return ctx.politica.definicoes.janela_meses


def _tolerancia(ctx) -> int:
    return ctx.politica.definicoes.tolerancia_em_dia_dias


@metrica("pct_pago_em_dia")
def pct_pago_em_dia(ctx):
    ts = vencidos_na_janela(titulos_do_lojista(ctx), ctx.ficha.dia, _janela(ctx))
    if not ts:
        return ctx.nao_se_aplica("nenhum título vencido nos 12 meses antes do pedido")
    c = ctx.politica.criterios[ctx.atual].cortes
    valor = pct_em_dia(ts, _tolerancia(ctx))
    pontos = 1 if valor >= c["bom_a_partir_de_pct"] else -2 if valor < c["ruim_abaixo_de_pct"] else 0
    return ctx.criterio(pontos, arredondar(valor), titulos=len(ts), tolerancia_dias=_tolerancia(ctx))


@metrica("pior_atraso")
def pior_atraso(ctx):
    ts = vencidos_na_janela(titulos_do_lojista(ctx), ctx.ficha.dia, _janela(ctx))
    if not ts:
        return ctx.nao_se_aplica("nenhum título vencido nos 12 meses antes do pedido")
    grave = ctx.politica.criterios[ctx.atual].cortes["grave_a_partir_de_dias"]
    dias = max(t.atraso_efetivo(ctx.ficha.dia, _tolerancia(ctx)) for t in ts)
    pontos = 1 if dias == 0 else -2 if dias >= grave else 0
    return ctx.criterio(pontos, dias, titulos=len(ts), tolerancia_dias=_tolerancia(ctx))


@metrica("piora_recente", depende=["tempo_de_relacionamento"])
def piora_recente(ctx):
    c = ctx.politica.criterios[ctx.atual].cortes
    tempo = ctx.v("tempo_de_relacionamento")
    if tempo is None or tempo < c["historico_minimo_meses"]:
        return ctx.nao_se_aplica(f"menos de {c['historico_minimo_meses']} meses de histórico")
    dia, recentes = ctx.ficha.dia, int(c["meses_recentes"])
    ts = titulos_do_lojista(ctx)
    doze = vencidos_na_janela(ts, dia, _janela(ctx))
    tres = vencidos_na_janela(ts, dia, recentes)
    anteriores = vencidos_na_janela(ts, dia, _janela(ctx), recentes)
    if not tres:
        return ctx.criterio(0, None, motivo="nenhum título vencido nos 3 meses antes do pedido")
    tol = _tolerancia(ctx)
    pct_3, pct_12 = pct_em_dia(tres, tol), pct_em_dia(doze, tol)
    queda = pct_12 - pct_3
    atraso_3 = max(t.atraso_efetivo(dia, tol) for t in tres)
    atraso_antes = max((t.atraso_efetivo(dia, tol) for t in anteriores), default=None)
    caiu = queda >= c["queda_em_pontos"]
    atraso_maior = atraso_antes is not None and atraso_3 > atraso_antes
    return ctx.criterio(-2 if caiu or atraso_maior else 0, arredondar(queda),
                        pct_em_dia_3_meses=arredondar(pct_3), pct_em_dia_12_meses=arredondar(pct_12),
                        maior_atraso_3_meses=atraso_3, pior_atraso_anterior=atraso_antes)


def _folga(ts, tolerancia: int) -> Decimal | None:
    """Folga média (vencimento − pagamento, em dias), pesada pelo valor, dos pagamentos em dia (com a tolerância)."""
    total, peso = Decimal(0), Decimal(0)
    for t in ts:
        for data, valor in t.partes:
            if (data - t.vencimento).days <= tolerancia:
                total += Decimal((t.vencimento - data).days) * valor
                peso += valor
    return total / peso if peso else None


@metrica("folga_de_pagamento")
def folga_de_pagamento(ctx):
    dia, ts = ctx.ficha.dia, titulos_do_lojista(ctx)
    f3 = _folga(vencidos_na_janela(ts, dia, 3), _tolerancia(ctx))
    f12 = _folga(vencidos_na_janela(ts, dia, _janela(ctx)), _tolerancia(ctx))
    if f3 is None or f12 is None:
        return ctx.nao_se_aplica("sem pagamentos em dia nos 3 e nos 12 meses para comparar", valor=False)
    caindo = f3 <= f12 - ctx.politica.sinais.folga_caindo_dias
    return ctx.sinal(caindo, folga_3_meses=arredondar(f3), folga_12_meses=arredondar(f12))


@metrica("renegociacao_recente")
def renegociacao_recente(ctx):
    dia = ctx.ficha.dia
    inicio = menos_meses(dia, _janela(ctx))
    datas = sorted(r["data"] for r in ctx.ficha.t("renegociacoes") if r.get("data") and na_janela(r["data"], inicio, dia))
    return ctx.sinal(bool(datas), renegociacoes_12_meses=len(datas))


@metrica("atraso_grave_com_a_distribuidora")
def atraso_grave_com_a_distribuidora(ctx):
    dia = ctx.ficha.dia
    grave = ctx.politica.definicoes.atraso_grave_dias
    limite = menos_dias(dia, grave)
    abertos = [t for t in titulos_do_lojista(ctx) if t.em_aberto() and t.vencimento <= limite]
    return ctx.sinal(bool(abertos), titulos=[{"titulo": t.titulo_id, "vencimento": t.vencimento,
                                             "dias": (dia - t.vencimento).days} for t in abertos[:5]],
                     em_aberto=len(abertos))


@metrica("taxa_de_devolucao")
def taxa_de_devolucao(ctx):
    dia = ctx.ficha.dia
    inicio = menos_meses(dia, _janela(ctx))
    compras = sum((Decimal(c["valor_bruto"] or 0) for c in ctx.ficha.t("compras")
                   if not c.get("cancelada") and na_janela(c["data"], inicio, dia)), Decimal(0))
    if compras <= 0:
        return ctx.nao_se_aplica("nenhuma compra nos 12 meses antes do pedido", valor=False)
    devolvido = sum((Decimal(d["valor"] or 0) for d in ctx.ficha.t("devolucoes")
                     if d.get("tipo") in ("devolucao", "garantia_de_produto") and na_janela(d["data"], inicio, dia)),
                    Decimal(0))
    taxa = pct(devolvido, compras)
    return ctx.sinal(taxa > ctx.politica.sinais.devolucoes_acima_de_pct, pct=arredondar(taxa),
                     devolvido=arredondar(devolvido), comprado=arredondar(compras))
