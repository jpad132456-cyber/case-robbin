"""Robbin: atraso em aberto, histórico, saldo, limite, exposição e crescimento (D14, D16n, D23)."""

from decimal import Decimal

from motor.metricas import metrica
from motor.metricas.apoio import (arredondar, da_janela, itens_do_lojista, mais_meses, menos_meses, razao, soma)

SEM_CONSULTA = "registro de créditos da Robbin não consultado"
CAMPO_CONSULTA = ["pedidos.registro_robbin_consultado"]


def consultado(ctx) -> bool:
    return bool(ctx.ficha.pedido.get("registro_robbin_consultado"))


def _parcelas(ctx) -> list[dict]:
    return ctx.ficha.t("parcelas_robbin")


def atraso_da_parcela(p: dict, dia) -> int:
    """Dias de atraso de uma parcela na data do pedido (0 se paga em dia ou ainda a vencer)."""
    if p.get("data_pagamento") is not None:
        return max((p["data_pagamento"] - p["vencimento"]).days, 0)
    return max((dia - p["vencimento"]).days, 0) if p["vencimento"] < dia else 0


@metrica("atraso_em_aberto_com_a_robbin")
def atraso_em_aberto_com_a_robbin(ctx):
    if not consultado(ctx):
        return ctx.falta(SEM_CONSULTA, CAMPO_CONSULTA)
    dia = ctx.ficha.dia
    abertas = [p for p in _parcelas(ctx) if p["vencimento"] < dia and p.get("data_pagamento") is None]
    return ctx.sinal(bool(abertas), parcelas_vencidas_em_aberto=len(abertas),
                     valor=arredondar(sum((Decimal(p["valor_parcela"] or 0) for p in abertas), Decimal(0))))


@metrica("historico_com_a_robbin")
def historico_com_a_robbin(ctx):
    if not consultado(ctx):
        return ctx.falta(SEM_CONSULTA, CAMPO_CONSULTA)
    creditos = ctx.ficha.t("creditos_robbin")
    if not creditos:
        return ctx.nao_se_aplica("nunca teve crédito na Robbin")
    c = ctx.politica.criterios[ctx.atual].cortes
    dia = ctx.ficha.dia
    recente = menos_meses(dia, int(c["grave_recente_meses"]))
    atrasos = [(p, atraso_da_parcela(p, dia)) for p in _parcelas(ctx)]
    atrasos = [(p, d) for p, d in atrasos if d > 0]
    graves = [(p, d) for p, d in atrasos if d >= c["atraso_grave_dias"]]
    graves_recentes = [(p, d) for p, d in graves if p["vencimento"] > recente]
    por_credito: dict[str, list[dict]] = {}
    for p in _parcelas(ctx):
        por_credito.setdefault(p["credito_id"], []).append(p)
    pagos = [cid for cid, ps in por_credito.items() if all(p.get("data_pagamento") is not None for p in ps)]
    if graves_recentes or len(atrasos) >= c["atrasos_para_ruim"]:
        pontos = -2
    elif atrasos:
        pontos = 0
    elif len(pagos) >= c["creditos_para_otimo"]:
        pontos = 2
    else:
        pontos = 1
    return ctx.criterio(pontos, {"creditos": len(creditos), "pagos": len(pagos), "atrasos": len(atrasos),
                                 "graves": len(graves), "graves_12_meses": len(graves_recentes)})


@metrica("saldo_devedor")
def saldo_devedor(ctx):
    if not consultado(ctx):
        return ctx.falta(SEM_CONSULTA, CAMPO_CONSULTA)
    abertas = [p for p in _parcelas(ctx) if p.get("data_pagamento") is None]
    return ctx.medida(arredondar(sum((Decimal(p["valor_parcela"] or 0) for p in abertas), Decimal(0))),
                      parcelas_em_aberto=len(abertas))


@metrica("limite_disponivel")
def limite_disponivel(ctx):
    if not consultado(ctx):
        return ctx.falta(SEM_CONSULTA, CAMPO_CONSULTA)
    livres = [max(Decimal(l["limite"] or 0) - Decimal(l["usado"] or 0), Decimal(0)) for l in ctx.ficha.t("limites_robbin")]
    return ctx.medida(arredondar(sum(livres, Decimal(0))), limites=len(livres))


@metrica("exposicao", depende=["saldo_devedor", "limite_disponivel"])
def exposicao(ctx):
    if not consultado(ctx):
        return ctx.falta(SEM_CONSULTA, CAMPO_CONSULTA)
    valor = ctx.ficha.pedido.get("valor")
    if valor is None:
        return ctx.falta("valor do pedido não informado", ["pedidos.valor"], quando_falta="pedir dado")
    return ctx.medida(arredondar(ctx.v("saldo_devedor") + ctx.v("limite_disponivel") + Decimal(valor)))


@metrica("exposicao_sobre_compra_media", depende=["saldo_devedor", "limite_disponivel", "compra_media_mensal"])
def exposicao_sobre_compra_media(ctx):
    if not consultado(ctx):
        return ctx.falta(SEM_CONSULTA, CAMPO_CONSULTA)
    media = ctx.v("compra_media_mensal")
    if not media:
        return ctx.nao_se_aplica("sem compras na distribuidora nos 12 meses")
    c = ctx.politica.criterios[ctx.atual].cortes
    vezes = razao(ctx.v("saldo_devedor") + ctx.v("limite_disponivel"), media)
    pontos = 1 if vezes <= c["bom_ate_vezes"] else -2 if vezes > c["ruim_acima_de_vezes"] else 0
    return ctx.criterio(pontos, arredondar(vezes))


@metrica("crescimento_apos_credito")
def crescimento_apos_credito(ctx):
    if not consultado(ctx):
        return ctx.falta(SEM_CONSULTA, CAMPO_CONSULTA)
    c = ctx.politica.criterios[ctx.atual].cortes
    meses = int(c["meses_antes_e_depois"])
    dia = ctx.ficha.dia
    itens = itens_do_lojista(ctx)
    variacoes, sem_base = [], 0
    for credito in ctx.ficha.t("creditos_robbin"):
        concessao = credito["data_concessao"]
        if mais_meses(concessao, meses) > dia:
            continue
        depois = soma(da_janela(itens, mais_meses(concessao, meses), meses))
        antes = soma(da_janela(itens, concessao, meses))
        if antes <= 0:
            sem_base += 1
            continue
        variacoes.append(depois / antes - 1)
    if not variacoes:
        return ctx.nao_se_aplica("nenhum crédito com 6 meses antes do pedido e compras antes dele",
                                 creditos_sem_compras_antes=sem_base)
    media = sum(variacoes, Decimal(0)) / len(variacoes) * 100
    pontos = 1 if media >= c["cresceu_a_partir_de_pct"] else -1 if media <= -c["caiu_a_partir_de_pct"] else 0
    return ctx.criterio(pontos, arredondar(media), creditos=len(variacoes), creditos_sem_compras_antes=sem_base)


def teto_da_escada(ctx) -> dict | None:
    """Escada de limite (D16f, D16g, D16v): o teto do próximo pedido, ou None.

    Vale se o crédito mais recente antes do pedido foi um degrau. O teto é o
    múltiplo da política × o crédito mais recente com todas as parcelas pagas
    até o vencimento; sem nenhum pago assim, não há teto da escada.
    """
    creditos = sorted(ctx.ficha.t("creditos_robbin"), key=lambda c: (c["data_concessao"], c["credito_id"]))
    if not creditos or not creditos[-1].get("escada"):
        return None
    por_credito: dict[str, list[dict]] = {}
    for p in ctx.ficha.t("parcelas_robbin"):
        por_credito.setdefault(p["credito_id"], []).append(p)
    for credito in reversed(creditos):
        ps = por_credito.get(credito["credito_id"], [])
        if ps and all(p.get("data_pagamento") is not None and p["data_pagamento"] <= p["vencimento"] for p in ps):
            return {"credito": credito["credito_id"], "valor_pago_em_dia": Decimal(credito["valor"]),
                    "teto": arredondar(Decimal(credito["valor"]) * ctx.politica.valor.escada_multiplo)}
    return {"credito": None, "teto": None, "motivo": "degrau sem crédito pago em dia: sem teto da escada"}
