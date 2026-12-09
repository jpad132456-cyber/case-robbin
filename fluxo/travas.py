"""As travas do Python sobre a proposta do Decisor: a IA nunca passa do Python (D16a, D16c, D16e, D16f).

Recebe a proposta do Decisor e devolve a decisão final, com cada trava que
mudou a proposta (o que a IA pediu, o que saiu e por qual regra):

1. regra dura que bate decide; nenhuma IA muda isso (D23, D16g). Os agentes
   nem rodam nesse caso: a trava aqui é a segunda barreira;
2. "analista": vai ao analista;
3. "recusar" só com um fato do Python contra, presente na trilha; sem isso, vai
   ao analista (D16a). O mesmo vale para descer até a categoria de recusa;
4. o degrau é de uma categoria (o esquema só deixa subir, manter ou descer um);
   sair da recusa (0%) só se nenhum critério de importância alta estiver em
   "ruim" (D16c);
5. o valor permitido na categoria ajustada sai da mesma conta do motor
   (`motor.limite.permitido_na_fracao`); valor final = o menor entre o pedido, a
   proposta da IA e o permitido (D16e); proposta zero ou negativa vai ao analista;
6. o valor final sai nas parcelas do nível da categoria ajustada
   (`motor.limite.oferta`, D29): alta 4, média 3, baixa 2, sinal de fraude em
   pagamento único (no menor entre o pedido e o prazo máximo, D16f). A IA não
   escolhe parcelas; o prazo é o vencimento da última. Segunda barreira: uma
   parcela acima da parcela máxima ou um vencimento depois do prazo do nível
   vai ao analista;
7. condições = as obrigatórias da categoria ajustada (25% → liberação em partes)
   + as extras da IA; nunca menos (D16f).
"""

from decimal import Decimal

from fluxo import bandeiras
from motor import limite, regras
from motor.limite import ANALISTA_, APROVAR, CONDICAO, PARTE, RECUSAR
from motor.metricas.apoio import arredondar
from motor.semantica import Sinal


def fato_contra(id: str, resultados: dict, semantica: dict) -> bool:
    """O id é de uma métrica calculada que pesa contra: critério com pontos negativos ou sinal de risco batido.

    Os sinais contra das bandeiras contam sempre, inclusive a folga de pagamento caindo, cujo
    sinal na semântica é o da folga ("reduz o risco quando alto"), e não o do alerta."""
    r = resultados.get(id)
    if r is None or id not in semantica:
        return False
    if r.pontos is not None and r.pontos < 0:
        return True
    if id in bandeiras.ids_contra(resultados):
        return True
    return r.valor is True and semantica[id].sinal == Sinal.aumenta_risco_quando_alto


def fora_do_nivel(oferta: dict, na_categoria: dict) -> list[str]:
    """O que a segunda barreira acha nas parcelas (D29): parcela acima da parcela máxima (exceto no
    pagamento único) ou vencimento depois do prazo do nível. Vazio: tudo dentro."""
    problemas = []
    unico = oferta["nivel_de_confianca"] == limite.PAGAMENTO_UNICO
    maxima, prazo_do_nivel = na_categoria["parcela_maxima"], na_categoria["prazo_do_nivel"]
    for p in oferta["parcelas"]:
        if not unico and p["valor"] > maxima:
            problemas.append(f"parcela {p['numero']} de {p['valor']} acima da parcela máxima de {maxima}")
        if prazo_do_nivel is not None and p["vencimento_dias"] > prazo_do_nivel:
            problemas.append(f"parcela {p['numero']} vence em {p['vencimento_dias']} dias, "
                             f"depois do prazo do nível ({prazo_do_nivel})")
    return problemas


def _final(decisao: str, por: str, categoria_de_partida, categoria, degrau, travas, **resto) -> dict:
    return {"decisao": decisao, "por": por, "categoria_de_partida": categoria_de_partida, "categoria_pct": categoria,
            "degrau": degrau, "travas": travas, **resto}


def aplicar(proposta, resultados: dict, ficha, politica, semantica: dict) -> dict:
    """A decisão final. `proposta`: a resposta do Decisor (agentes.esquemas.Decisao)."""
    travas: list[dict] = []

    def trava(regra: str, pediu, saiu):
        travas.append({"regra": regra, "a_ia_pediu": pediu, "saiu": saiu})

    partida = resultados["categoria_da_nota"].valor
    degrau = proposta.degrau
    citados = list(dict.fromkeys(proposta.fatos_citados))
    contra = [f for f in citados if fato_contra(f, resultados, semantica)]
    fora = [f for f in citados if f not in resultados]

    batidas = regras.batem(resultados)
    if batidas:
        trava("regra dura vence a IA (D23, D16g)", proposta.proposta, RECUSAR)
        return _final(RECUSAR, "regra dura", partida, 0, degrau, travas, regras=batidas)
    if proposta.proposta == "analista":
        return _final(ANALISTA_, "o Decisor mandou para o analista", partida, partida, degrau, travas,
                      fatos_citados=citados)
    if proposta.proposta == "recusar":
        if contra:
            return _final(RECUSAR, "o Decisor recusou citando fato do Python", partida, 0, degrau, travas,
                          fatos_contra=contra)
        trava("recusa sem fato do Python contra vai ao analista (D16a)", "recusar", ANALISTA_)
        return _final(ANALISTA_, "recusa da IA sem fato do Python", partida, partida, degrau, travas,
                      fatos_citados=citados, citados_fora_da_trilha=fora)

    nova = limite.vizinha(partida, degrau, politica)
    if degrau == "subir" and nova == partida:
        trava("já na maior categoria: não há degrau acima", "subir", f"{partida}%")
    altos_em_ruim = resultados["caso_de_borda"].detalhe.get("criterios_altos_em_ruim", [])
    if degrau == "subir" and partida == 0 and altos_em_ruim:
        trava("sair da recusa só sem critério de importância alta em ruim (D16c)", f"{nova}%", "0%")
        nova = 0
    if nova == 0 and partida != 0 and not contra:
        trava("descer até a recusa sem fato do Python contra vai ao analista (D16a)", "0%", ANALISTA_)
        return _final(ANALISTA_, "recusa da IA sem fato do Python", partida, partida, degrau, travas,
                      fatos_citados=citados)

    na_categoria = limite.permitido_na_fracao(resultados, nova, politica)
    if na_categoria is None:
        return _final(ANALISTA_, "valor permitido não calculado", partida, nova, degrau, travas)
    permitido = Decimal(na_categoria["valor_permitido"])
    if permitido <= 0:
        return _final(RECUSAR, "valor permitido zero ou negativo", partida, nova, degrau, travas,
                      valor_permitido=permitido, fatos_contra=contra)

    pedido_valor = Decimal(ficha.pedido["valor"])
    pedido_prazo = int(ficha.pedido["prazo_dias"])
    valor = min(pedido_valor, permitido)
    if proposta.valor_proposto is not None:
        proposto = Decimal(str(round(float(proposta.valor_proposto), 2)))
        if proposto <= 0:
            trava("valor proposto zero ou negativo vai ao analista", proposto, ANALISTA_)
            return _final(ANALISTA_, "proposta de valor inválida", partida, nova, degrau, travas)
        if proposto > permitido:
            trava("valor acima do permitido: vale o permitido (D16e)", proposto, permitido)
        valor = min(valor, proposto)
    oferta = limite.oferta(valor, na_categoria, pedido_prazo, politica)
    problemas = fora_do_nivel(oferta, na_categoria)
    if problemas:
        trava("parcelas fora do nível vão ao analista (D29)", problemas, ANALISTA_)
        return _final(ANALISTA_, "parcelas fora do nível", partida, nova, degrau, travas, **oferta)
    prazo = oferta["prazo_dias"]
    condicoes = list(dict.fromkeys([*na_categoria["condicoes_obrigatorias"], *proposta.condicoes_extras]))
    decisao = CONDICAO if condicoes else (APROVAR if valor >= pedido_valor else PARTE)
    return _final(decisao, "nota, valor e ajuste da IA", partida, nova, degrau, travas,
                  valor=arredondar(valor), prazo_dias=prazo, nivel_de_confianca=oferta["nivel_de_confianca"],
                  numero_de_parcelas=oferta["numero_de_parcelas"], parcelas=oferta["parcelas"],
                  parcela_maxima=na_categoria["parcela_maxima"], condicoes=condicoes,
                  parte_do_pedido=valor < pedido_valor, prazo_reduzido=prazo < pedido_prazo,
                  valor_permitido=permitido, valor_proposto=proposta.valor_proposto,
                  condicoes_obrigatorias=na_categoria["condicoes_obrigatorias"],
                  condicoes_extras=list(proposta.condicoes_extras), fatos_contra=contra,
                  citados_fora_da_trilha=fora)
