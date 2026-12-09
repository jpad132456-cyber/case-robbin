"""Relação com a distribuidora: tempo, regularidade, compras e dependência (D14, D16b, D16d)."""

from decimal import Decimal

from motor.metricas import metrica
from motor.metricas.apoio import (arredondar, compras_totais_verificadas, da_janela, itens_12m, itens_do_lojista,
                                  meses_ativos, meses_do_calendario, meses_inteiros, mes, pct, razao, soma)


@metrica("tempo_de_relacionamento")
def tempo_de_relacionamento(ctx):
    itens = itens_do_lojista(ctx)
    if not itens:
        return ctx.nao_se_aplica("nenhuma compra na distribuidora até a data do pedido")
    primeira = itens[0].data
    return ctx.medida(meses_inteiros(primeira, ctx.ficha.dia), primeira_compra=primeira)


@metrica("meses_ativos")
def meses_ativos_(ctx):
    itens = itens_do_lojista(ctx)
    if not itens:
        return ctx.nao_se_aplica("nenhuma compra na distribuidora até a data do pedido")
    return ctx.medida(meses_ativos(itens))


@metrica("regularidade", depende=["meses_ativos", "tempo_de_relacionamento"])
def regularidade(ctx):
    itens = itens_do_lojista(ctx)
    if not itens:
        return ctx.nao_se_aplica("nenhuma compra na distribuidora até a data do pedido")
    # Os dois contados em meses do calendário, do mês da primeira compra ao mês do pedido:
    # o resultado não passa de 100%.
    meses = meses_do_calendario(itens[0].data, ctx.ficha.dia)
    return ctx.medida(arredondar(pct(ctx.v("meses_ativos"), meses)), meses_ativos=ctx.v("meses_ativos"),
                      meses_do_calendario=meses)


@metrica("novo_na_distribuidora", depende=["tempo_de_relacionamento"])
def novo_na_distribuidora(ctx):
    tempo = ctx.v("tempo_de_relacionamento")
    corte = ctx.politica.definicoes.novo_na_distribuidora_abaixo_de_meses
    return ctx.sinal(tempo is None or tempo < corte, tempo_de_relacionamento=tempo, corte_meses=corte)


@metrica("relacionamento_e_regularidade", depende=["tempo_de_relacionamento", "regularidade", "novo_na_distribuidora"])
def relacionamento_e_regularidade(ctx):
    if ctx.v("novo_na_distribuidora"):
        return ctx.nao_se_aplica("novo na distribuidora")
    c = ctx.politica.criterios[ctx.atual].cortes
    tempo, reg = ctx.v("tempo_de_relacionamento"), ctx.v("regularidade")
    if tempo >= c["meses_para_bom"] and reg >= c["regularidade_boa_pct"]:
        pontos = 1
    elif reg < c["regularidade_ruim_abaixo_de_pct"]:
        pontos = -1
    else:
        pontos = 0
    return ctx.criterio(pontos, {"meses": tempo, "regularidade_pct": reg})


@metrica("novo_na_robbin")
def novo_na_robbin(ctx):
    if not ctx.ficha.pedido.get("registro_robbin_consultado"):
        return ctx.falta("registro de créditos da Robbin não consultado", ["pedidos.registro_robbin_consultado"])
    creditos = ctx.ficha.t("creditos_robbin")
    return ctx.sinal(not creditos, creditos_antes_do_pedido=len(creditos))


@metrica("ticket_medio")
def ticket_medio(ctx):
    itens = itens_12m(ctx)
    if not itens:
        return ctx.nao_se_aplica("nenhuma compra nos 12 meses antes do pedido")
    compras = len({i.compra_id for i in itens})
    return ctx.medida(arredondar(soma(itens) / compras), compras=compras, total=arredondar(soma(itens)))


@metrica("compra_media_mensal")
def compra_media_mensal(ctx):
    itens = itens_12m(ctx)
    if not itens or soma(itens) <= 0:
        return ctx.nao_se_aplica("nenhuma compra líquida nos 12 meses antes do pedido")
    ativos = meses_ativos(itens)
    return ctx.medida(arredondar(soma(itens) / ativos), total_12_meses=arredondar(soma(itens)), meses_ativos=ativos)


@metrica("tendencia_da_compra", depende=["tempo_de_relacionamento"])
def tendencia_da_compra(ctx):
    c = ctx.politica.criterios[ctx.atual].cortes
    historico = ctx.politica.definicoes.historico_para_comparar_meses
    tempo = ctx.v("tempo_de_relacionamento")
    if tempo is None or tempo < historico:
        return ctx.nao_se_aplica(f"menos de {historico} meses de histórico")
    metade = int(c["meses_de_cada_metade"])
    itens = itens_do_lojista(ctx)
    recente = soma(da_janela(itens, ctx.ficha.dia, metade))
    anterior = soma(da_janela(itens, ctx.ficha.dia, 2 * metade, metade))
    if anterior <= 0:
        return ctx.nao_se_aplica("nenhuma compra nos 6 meses anteriores à metade recente")
    variacao = (recente / anterior - 1) * 100
    if variacao >= c["subiu_a_partir_de_pct"]:
        pontos = 1
    elif variacao <= -c["caiu_a_partir_de_pct"]:
        pontos = -1
    else:
        pontos = 0
    return ctx.criterio(pontos, arredondar(variacao), recentes=arredondar(recente), anteriores=arredondar(anterior))


@metrica("dependencia", depende=["precisao_do_vendedor", "contradicao_com_a_base"])
def dependencia(ctx):
    """Compras na distribuidora ÷ compras totais do mesmo tipo, 12 meses (D14, D16b, D16v)."""
    criterio = ctx.politica.criterios[ctx.atual]
    na_distribuidora = soma(itens_12m(ctx))
    verificadas = compras_totais_verificadas(ctx)
    if verificadas is not None:
        denominador, fonte = verificadas, "verificada"
    else:
        linhas = [d for d in ctx.ficha.t("dependencia") if d.get("denominador") is not None]
        if not linhas:
            if na_distribuidora <= 0:
                return ctx.nao_se_aplica("sem compras na distribuidora nos 12 meses")
            return ctx.falta("compras totais do lojista não informadas", ["dependencia.denominador"])
        # A fonte mais confiável primeiro: estimada antes de declarada.
        linha = sorted(linhas, key=lambda d: 0 if d.get("fonte") == "estimada" else 1)[0]
        denominador, fonte = Decimal(linha["denominador"]), linha.get("fonte") or "declarada"
    if na_distribuidora <= 0:
        return ctx.nao_se_aplica("sem compras na distribuidora nos 12 meses", fonte=fonte)
    valor = pct(na_distribuidora, denominador)
    pontos = 1 if valor is not None and valor >= criterio.cortes["boa_a_partir_de_pct"] else 0
    detalhe = {"fonte": fonte, "na_distribuidora": arredondar(na_distribuidora), "totais": arredondar(denominador)}
    if fonte == "declarada":
        # D16v: o declarado conta com peso menor e deixa de contar com vendedor impreciso ou contradição.
        impreciso = bool(ctx.r["precisao_do_vendedor"].detalhe.get("impreciso"))
        contradicao = bool(ctx.v("contradicao_com_a_base"))
        if impreciso or contradicao:
            pontos = 0
            detalhe["nao_conta_a_favor"] = "vendedor impreciso" if impreciso else "contradição com a base"
        return ctx.criterio(pontos, arredondar(valor), peso=criterio.peso_do_declarado, **detalhe)
    return ctx.criterio(pontos, arredondar(valor), **detalhe)


def fracao_verificada(ctx) -> Decimal | None:
    """A dependência verificada pelas notas fiscais, como fração (0 a 1), ou None."""
    r = ctx.r.get("dependencia")
    if r is None or r.detalhe.get("fonte") != "verificada" or not r.valor:
        return None
    return razao(r.valor, 100)


__all__ = ["fracao_verificada", "mes"]
