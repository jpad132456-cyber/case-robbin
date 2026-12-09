"""O pedido: tamanho, tipo, prazo, mix, endereço, ligações e o vendedor (D14, D16b, D16d, D16k, D16o, D16p, D16r)."""

from decimal import Decimal

from motor.metricas import CALCULADA, metrica
from motor.metricas.apoio import (arredondar, atraso_grave_ou_inadimplencia, compras_liquidas, itens_do_lojista,
                                  mes, meses_inteiros, pct, razao, soma, titulos)

CAMPO_VALOR, CAMPO_PRAZO = ["pedidos.valor"], ["pedidos.prazo_dias"]


def _valor(ctx) -> Decimal | None:
    v = ctx.ficha.pedido.get("valor")
    return None if v is None else Decimal(v)


def _mesmo_mes_do_ano_anterior(ctx) -> Decimal:
    ano, m = mes(ctx.ficha.dia)
    return soma([i for i in itens_do_lojista(ctx) if mes(i.data) == (ano - 1, m)])


@metrica("pedido_sobre_compra_media", depende=["compra_media_mensal"])
def pedido_sobre_compra_media(ctx):
    valor = _valor(ctx)
    if valor is None:
        return ctx.falta("valor do pedido não informado", CAMPO_VALOR)
    media = ctx.v("compra_media_mensal")
    if not media:
        return ctx.nao_se_aplica("sem compras na distribuidora nos 12 meses")
    c = ctx.politica.criterios[ctx.atual].cortes
    vezes = razao(valor, media)
    pontos = 1 if vezes <= c["bom_ate_vezes"] else -2 if vezes > c["ruim_acima_de_vezes"] else 0
    return ctx.criterio(pontos, arredondar(vezes))


@metrica("pedido_fora_do_normal", depende=["compra_media_mensal"])
def pedido_fora_do_normal(ctx):
    valor = _valor(ctx)
    if valor is None:
        return ctx.falta("valor do pedido não informado", CAMPO_VALOR)
    media = ctx.v("compra_media_mensal")
    if not media:
        return ctx.nao_se_aplica("sem compras na distribuidora nos 12 meses", valor=False)
    vezes = razao(valor, media)
    return ctx.sinal(vezes > ctx.politica.sinais.pedido_fora_do_normal_acima_de_vezes, vezes=arredondar(vezes))


@metrica("pedido_sobre_mesmo_mes", depende=["tempo_de_relacionamento"])
def pedido_sobre_mesmo_mes(ctx):
    valor = _valor(ctx)
    if valor is None:
        return ctx.falta("valor do pedido não informado", CAMPO_VALOR)
    historico = ctx.politica.definicoes.historico_para_comparar_meses
    tempo = ctx.v("tempo_de_relacionamento")
    if tempo is None or tempo < historico:
        return ctx.nao_se_aplica(f"menos de {historico} meses de histórico")
    mesmo_mes = _mesmo_mes_do_ano_anterior(ctx)
    if mesmo_mes <= 0:
        return ctx.nao_se_aplica("nenhuma compra no mesmo mês do ano anterior")
    c = ctx.politica.criterios[ctx.atual].cortes
    vezes = razao(valor, mesmo_mes)
    pontos = 1 if vezes <= c["bom_ate_vezes"] else -1 if vezes > c["ruim_acima_de_vezes"] else 0
    return ctx.criterio(pontos, arredondar(vezes), compras_do_mesmo_mes=arredondar(mesmo_mes))


@metrica("tipo_de_compra", depende=["compra_media_mensal", "tempo_de_relacionamento"])
def tipo_de_compra(ctx):
    valor = _valor(ctx)
    if valor is None:
        return ctx.falta("valor do pedido não informado", CAMPO_VALOR)
    media = ctx.v("compra_media_mensal")
    if not media:
        return ctx.nao_se_aplica("sem compras na distribuidora nos 12 meses")
    corte = ctx.politica.sinais.tipo_de_compra_recorrente_ate_vezes
    if razao(valor, media) <= corte:
        return ctx.medida("recorrente", vezes_a_compra_media=arredondar(razao(valor, media)))
    tempo = ctx.v("tempo_de_relacionamento") or 0
    mesmo_mes = _mesmo_mes_do_ano_anterior(ctx)
    if tempo >= ctx.politica.definicoes.historico_para_comparar_meses and mesmo_mes > 0 \
            and razao(valor, mesmo_mes) <= corte:
        return ctx.medida("sazonal", vezes_o_mesmo_mes=arredondar(razao(valor, mesmo_mes)))
    return ctx.medida("extraordinária", vezes_a_compra_media=arredondar(razao(valor, media)))


@metrica("prazo_sobre_ciclo", depende=["ciclo_efetivo"])
def prazo_sobre_ciclo(ctx):
    prazo = ctx.ficha.pedido.get("prazo_dias")
    if prazo is None:
        return ctx.falta("prazo do pedido não informado", CAMPO_PRAZO)
    ciclo = ctx.r["ciclo_efetivo"].detalhe.get("dias")
    if ciclo is None:
        return ctx.nao_se_aplica("sem dado de giro")
    diferenca = Decimal(prazo) - ciclo
    pontos = 1 if diferenca >= 0 else -1 if diferenca < -ctx.politica.criterios[ctx.atual].cortes[
        "ruim_mais_de_dias_antes"] else 0
    return ctx.criterio(pontos, arredondar(diferenca, "1"), prazo_dias=prazo, ciclo_dias=arredondar(ciclo, "1"))


def produtos(ctx) -> dict[str, Decimal]:
    saida: dict[str, Decimal] = {}
    for p in ctx.ficha.t("pedido_produtos"):
        if p.get("categoria") and p.get("valor") is not None:
            saida[p["categoria"]] = saida.get(p["categoria"], Decimal(0)) + Decimal(p["valor"])
    return saida


@metrica("mix_do_pedido")
def mix_do_pedido(ctx):
    por_categoria = produtos(ctx)
    total = sum(por_categoria.values(), Decimal(0))
    if total <= 0:
        return ctx.falta("produtos do pedido não informados", ["pedido_produtos.categoria", "pedido_produtos.valor"])
    # A parte de cada categoria na soma dos produtos (somam 100%); o valor do pedido fica no detalhe.
    return ctx.medida({c: arredondar(v / total * 100) for c, v in sorted(por_categoria.items())},
                      soma_dos_produtos=arredondar(total), valor_do_pedido=ctx.ficha.pedido.get("valor"))


@metrica("mix_novo", depende=["mix_do_pedido"])
def mix_novo(ctx):
    if ctx.v("mix_do_pedido") is None:
        return ctx.falta("produtos do pedido não informados", ["pedido_produtos.categoria"])
    compradas = {i.categoria for i in itens_do_lojista(ctx)}
    novas = {c: p for c, p in ctx.v("mix_do_pedido").items() if c not in compradas}
    parte = sum(novas.values(), Decimal(0))
    return ctx.sinal(parte > ctx.politica.sinais.mix_novo_acima_de_pct, pct_em_categorias_novas=parte,
                     categorias_novas=sorted(novas))


@metrica("cliente_dormente")
def cliente_dormente(ctx):
    itens = itens_do_lojista(ctx)
    if not itens:
        return ctx.nao_se_aplica("nenhuma compra antes do pedido", valor=False)
    ultima = max(i.data for i in itens)
    meses = meses_inteiros(ultima, ctx.ficha.dia)
    return ctx.sinal(meses >= ctx.politica.sinais.cliente_dormente_meses, ultima_compra=ultima, meses_sem_comprar=meses)


@metrica("endereco_de_entrega_novo")
def endereco_de_entrega_novo(ctx):
    ref = ctx.ficha.pedido.get("endereco_entrega_ref")
    if ref is None:
        return ctx.falta("endereço de entrega do pedido não informado", ["pedidos.endereco_entrega_ref"],
                         se_pesa_contra=False)
    anteriores = {c.get("endereco_entrega_ref") for c in ctx.ficha.t("compras") if c.get("endereco_entrega_ref")}
    if not anteriores:
        return ctx.nao_se_aplica("nenhuma entrega anterior para comparar", valor=False)
    return ctx.sinal(ref not in anteriores, enderecos_anteriores=len(anteriores))


def _situacao_grave(ctx, lojista_id: str) -> bool:
    d = ctx.politica.definicoes
    return atraso_grave_ou_inadimplencia(titulos(ctx.ficha.de_outro(lojista_id, "pagamentos_distribuidora")),
                                         ctx.ficha.dia, d.atraso_grave_dias, d.inadimplencia_dias)


@metrica("lojista_ligado_a_inadimplente")
def lojista_ligado_a_inadimplente(ctx):
    base, eu = ctx.ficha.base, ctx.ficha.pedido["lojista_id"]
    ligacoes = {
        "sócio": ("socios", "pessoa_ref"),
        "telefone": ("lojistas_telefones", "telefone_ref"),
        "conta": ("lojistas_contas", "conta_ref"),
    }
    ligados: dict[str, set[str]] = {}
    for nome, (tabela, coluna) in ligacoes.items():
        meus = {linha[coluna] for linha in ctx.ficha.t(tabela) if linha.get(coluna)}
        if not meus:
            continue
        for linha in base.tabelas.get(tabela, []):
            outro = linha.get("lojista_id")
            if outro and outro != eu and linha.get(coluna) in meus:
                if tabela == "socios" and linha.get("data_entrada") and linha["data_entrada"] > ctx.ficha.dia:
                    continue  # virou sócio do outro só depois do pedido
                ligados.setdefault(outro, set()).add(nome)
    graves = sorted(o for o in ligados if _situacao_grave(ctx, o))
    return ctx.sinal(bool(graves), lojistas_ligados=len(ligados),
                     ligados_em_atraso_grave=[{"por": sorted(ligados[o])} for o in graves])


TEMPO_DE_CLIENTE = "contradicao_tempo_de_cliente"
PAGAMENTO_EM_DIA = "contradicao_pagamento_em_dia"
COMPRAS_POR_MES = "contradicao_compras_por_mes"
TIPOS_DE_CONTRADICAO = (TEMPO_DE_CLIENTE, PAGAMENTO_EM_DIA, COMPRAS_POR_MES)  # lista fechada (termos.yml)


def _desmente(ctx, afirmacao: dict) -> str | None:
    """Por que a base desmente a afirmação, ou None (D16r revista; cortes em politica.yml)."""
    c = ctx.politica.contradicoes
    tipo, declarado = afirmacao["tipo"], afirmacao.get("valor")
    if tipo == TEMPO_DE_CLIENTE:
        meses = ctx.v("tempo_de_relacionamento")
        if meses is None:
            return "afirma que é cliente, e a base não tem compra até a data do pedido"
        if declarado is not None and Decimal(declarado) > meses + c.tempo_de_cliente_folga_meses:
            return (f"afirma {declarado} meses de cliente; a base tem {meses} "
                    f"(mais de {c.tempo_de_cliente_folga_meses} meses de diferença)")
        return None
    if tipo == PAGAMENTO_EM_DIA:
        em_dia, atraso = ctx.r["pct_pago_em_dia"], ctx.r["pior_atraso"]
        ruim = ctx.politica.criterios["pct_pago_em_dia"].cortes["ruim_abaixo_de_pct"]
        grave = ctx.politica.criterios["pior_atraso"].cortes["grave_a_partir_de_dias"]
        if em_dia.situacao == CALCULADA and em_dia.valor is not None and em_dia.valor < ruim:
            return f"afirma pagamento em dia; a base tem {em_dia.valor}% pago em dia nos 12 meses (ruim abaixo de {ruim}%)"
        if atraso.situacao == CALCULADA and atraso.valor is not None and atraso.valor >= grave:
            return f"afirma pagamento em dia; a base tem atraso de {atraso.valor} dias nos 12 meses (grave a partir de {grave})"
        return None
    if tipo == COMPRAS_POR_MES:
        media = ctx.v("compra_media_mensal")
        if declarado is None:
            return None
        if media is None:
            return "afirma compras por mês na distribuidora, e a base não tem compra nos 12 meses"
        limite = Decimal(media) * c.compras_por_mes_acima_de_vezes
        if Decimal(declarado) > limite:
            return (f"afirma {declarado} por mês; a compra média mensal da base é {media} "
                    f"(acima de {c.compras_por_mes_acima_de_vezes}×)")
        return None
    raise ValueError(f"tipo de contradição fora da lista fechada: {tipo}")


@metrica("contradicao_com_a_base", depende=["tempo_de_relacionamento", "pct_pago_em_dia", "pior_atraso",
                                            "compra_media_mensal"])
def contradicao_com_a_base(ctx):
    """As afirmações aceitas na porta A comparadas com a base (D16r revista)."""
    if not ctx.ficha.porta_a:
        return ctx.nao_se_aplica("sem conversa lida pela porta A (medição só com regras)", valor=False)
    achadas = []
    for a in ctx.ficha.afirmacoes:
        motivo = _desmente(ctx, a)
        if motivo:
            achadas.append({"tipo": a["tipo"], "declarado": a.get("valor"), "trecho": a.get("trecho"),
                            "motivo": motivo})
    return ctx.sinal(bool(achadas), contradicoes=achadas, afirmacoes=len(ctx.ficha.afirmacoes))


@metrica("precisao_do_vendedor")
def precisao_do_vendedor(ctx):
    s = ctx.politica.sinais
    if not ctx.ficha.pedido.get("vendedor_id"):
        return ctx.nao_se_aplica("vendedor do pedido não informado")
    declaracoes = ctx.ficha.t("declaracoes")
    if len(declaracoes) < s.vendedor_minimo_de_pedidos:
        return ctx.nao_se_aplica(f"menos de {s.vendedor_minimo_de_pedidos} pedidos anteriores do vendedor",
                                 pedidos_anteriores=len(declaracoes), impreciso=False)
    desmentidos = sum(1 for d in declaracoes if d.get("desmentida"))
    valor = pct(desmentidos, len(declaracoes))
    return ctx.medida(arredondar(valor), pedidos_anteriores=len(declaracoes), desmentidos=desmentidos,
                      impreciso=valor >= s.vendedor_impreciso_a_partir_de_pct)


@metrica("carteira_do_vendedor")
def carteira_do_vendedor(ctx):
    s = ctx.politica.sinais
    vendedor = (ctx.ficha.lojista or {}).get("vendedor_que_trouxe")
    if not vendedor:
        return ctx.nao_se_aplica("não se sabe quem trouxe o cliente", valor=False)
    eu = ctx.ficha.pedido["lojista_id"]
    clientes = [l["lojista_id"] for l in ctx.ficha.base.tabelas.get("lojistas", [])
                if l.get("vendedor_que_trouxe") == vendedor and l["lojista_id"] != eu
                and compras_liquidas(ctx.ficha.de_outro(l["lojista_id"], "compras"), [])]
    if len(clientes) < s.carteira_minimo_de_clientes:
        return ctx.nao_se_aplica(f"o vendedor trouxe menos de {s.carteira_minimo_de_clientes} clientes",
                                 valor=False, clientes=len(clientes))
    graves = sum(1 for c in clientes if _situacao_grave(ctx, c))
    parte = pct(graves, len(clientes))
    return ctx.sinal(parte >= s.carteira_ruim_a_partir_de_pct, clientes=len(clientes), em_atraso_grave=graves,
                     pct=arredondar(parte))
