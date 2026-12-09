"""O valor do crédito, a nota, a borda e a decisão de partida (D16a, D16c a D16h, D16m, D16q, D16v).

As métricas deste arquivo são as do grupo "o valor do crédito" e "borda e o
que falta" da semântica, registradas pelo mesmo id. A conta, na ordem:

1. compras mensais e ciclo de giro por categoria (com histórico) ou negócios
   parecidos (sem histórico) → valor máximo → ciclo efetivo;
2. os critérios viram a nota (0 a 100; tudo neutro = 50), a nota vira a
   categoria (fração do valor máximo); sem alerta e com histórico, o 100%
   começa mais cedo (D16v);
3. nível de confiança (alta, média, baixa ou pagamento único, D29) e parcela
   máxima (o menor entre o valor máximo e a margem do mês, × fração × momento);
4. teto = valor máximo × fração × 0,8 se o momento é ruim × o multiplicador do
   nível (nunca abaixo de 1), sem passar a parcela máxima × as parcelas do
   nível; como a parcela máxima nunca fica abaixo do teto de um pagamento ÷ as
   parcelas, ninguém recebe menos que antes das parcelas; valor permitido =
   teto − (saldo devedor + limite disponível), no máximo o teto da escada;
5. cronograma de parcelas, prazo máximo (só do pagamento único), condições
   obrigatórias, caso de borda e dados faltando.

`decidir` dá a decisão de partida do Python, na ordem da D16v: regra dura que
bate → recusar; dado que manda para o analista → analista; valor ou prazo
faltando → pedir dado; senão, a nota e o valor decidem.
"""

from decimal import ROUND_CEILING, ROUND_FLOOR, Decimal

from motor import regras
from motor.metricas import (ANALISTA, CALCULADA, FALTA, NAO_SE_APLICA, PEDIR_DADO, SEM_AUTORIZACAO, metrica)
from motor.metricas.apoio import (arredondar, da_janela, dias_para_meses, giro, compras_liquidas, itens_12m,
                                  itens_do_lojista, mediana, menos_meses, meses_ativos, por_categoria, soma, CENTAVO,
                                  DIAS_POR_MES)
from motor.metricas.relacao import fracao_verificada
from motor.metricas.robbin import teto_da_escada
from motor.politica import carregar as carregar_politica

CRITERIOS = tuple(carregar_politica().criterios)
SINAIS_DE_FRAUDE = tuple(carregar_politica().sem_alerta.sinais_de_fraude)

APROVAR, PARTE, CONDICAO = "aprovar", "aprovar uma parte", "aprovar com condição"
PEDIR, ANALISTA_, RECUSAR = "pedir dado", "mandar para analista", "recusar"
LIBERACAO_EM_PARTES = "liberação em partes"

# Níveis de confiança (D29): o valor da métrica e a chave do bloco "parcelas" da política.
ALTA, MEDIA, BAIXA, PAGAMENTO_UNICO = "alta", "média", "baixa", "pagamento único"
CHAVE_DO_NIVEL = {ALTA: "alta", MEDIA: "media", BAIXA: "baixa"}


def sem_historico_para_o_valor(ctx) -> bool:
    """Sem histórico com a distribuidora para dimensionar o crédito: novo, ou sem compras nos 12 meses."""
    return bool(ctx.v("novo_na_distribuidora")) or not ctx.v("compra_media_mensal")


# --- Compras mensais e giro --------------------------------------------------------

@metrica("ciclo_de_giro_por_categoria", depende=["novo_na_distribuidora", "compra_media_mensal"])
def ciclo_de_giro_por_categoria(ctx):
    if sem_historico_para_o_valor(ctx):
        return ctx.nao_se_aplica("sem histórico: o giro vem dos negócios parecidos")
    ciclos = giro(itens_12m(ctx), itens_do_lojista(ctx), ctx.politica.valor.compras_para_ciclo_proprio)
    return ctx.medida({c: arredondar(v["dias"], "0.1") for c, v in sorted(ciclos.items())},
                      por_categoria={c: {"compras": v["compras"], "fonte": v["fonte"]} for c, v in sorted(ciclos.items())})


def _do_parecido(ctx, lojista_id: str) -> dict | None:
    """As compras e o giro de um negócio parecido, cortados na data do pedido; None se não tem histórico."""
    itens = compras_liquidas(ctx.ficha.de_outro(lojista_id, "compras"), ctx.ficha.de_outro(lojista_id, "devolucoes"))
    if not itens:
        return None
    dia = ctx.ficha.dia
    corte = menos_meses(dia, ctx.politica.definicoes.novo_na_distribuidora_abaixo_de_meses)
    if itens[0].data > corte:
        return None  # também é novo na distribuidora
    doze = da_janela(itens, dia, ctx.politica.definicoes.janela_meses)
    if not doze or soma(doze) <= 0:
        return None
    ativos = meses_ativos(doze)
    ciclos = giro(doze, itens, ctx.politica.valor.compras_para_ciclo_proprio)
    return {"total": soma(doze) / ativos,
            "categorias": {c: {"compras": soma(i) / ativos, "dias": ciclos[c]["dias"]}
                           for c, i in por_categoria(doze).items() if soma(i) > 0}}


@metrica("compras_dos_parecidos", depende=["novo_na_distribuidora", "compra_media_mensal"])
def compras_dos_parecidos(ctx):
    """Negócios parecidos: mesmo tipo de lojista, sem região, com histórico até a data do pedido (D16e, D16g, D16h)."""
    if not sem_historico_para_o_valor(ctx):
        return ctx.nao_se_aplica("tem histórico com a distribuidora")
    tipo = (ctx.ficha.lojista or {}).get("tipo")
    if not tipo:
        return ctx.falta("tipo do lojista desconhecido: não há com quem comparar", ["lojistas.tipo"])
    v = ctx.politica.valor
    eu = ctx.ficha.pedido["lojista_id"]
    parecidos = {}
    for l in ctx.ficha.base.tabelas.get("lojistas", []):
        if l.get("tipo") == tipo and l["lojista_id"] != eu:
            dados = _do_parecido(ctx, l["lojista_id"])
            if dados:
                parecidos[l["lojista_id"]] = dados
    if len(parecidos) < v.parecidos_minimo:
        return ctx.falta(f"{len(parecidos)} negócios parecidos com histórico (mínimo {v.parecidos_minimo})",
                         ["lojistas.tipo", "compras.data"], parecidos=len(parecidos))
    fator = 1 - v.parecidos_desconto_pct / 100
    categorias = {}
    todas = sorted({c for p in parecidos.values() for c in p["categorias"]})
    for c in todas:
        compras = [p["categorias"][c]["compras"] for p in parecidos.values() if c in p["categorias"]]
        dias = [p["categorias"][c]["dias"] for p in parecidos.values()
                if c in p["categorias"] and p["categorias"][c]["dias"] is not None]
        categorias[c] = {"parecidos": len(compras), "compras_mensais": arredondar(mediana(compras) * fator),
                         "ciclo_dias": arredondar(mediana(dias), "0.1"),
                         "basta": len(compras) >= v.parecidos_minimo and bool(dias)}
    total = mediana([p["total"] for p in parecidos.values()]) * fator
    return ctx.medida({"compras_mensais_total": arredondar(total), "categorias": categorias},
                      parecidos=len(parecidos), tipo=tipo, desconto_pct=v.parecidos_desconto_pct)


@metrica("compras_mensais", depende=["compra_media_mensal", "dependencia", "novo_na_distribuidora",
                                     "compras_dos_parecidos"])
def compras_mensais(ctx):
    if sem_historico_para_o_valor(ctx):
        r = ctx.r["compras_dos_parecidos"]
        if r.situacao != CALCULADA:
            return ctx.falta("sem negócios parecidos suficientes", ["lojistas.tipo"], quando_falta=ANALISTA)
        cats = {c: d["compras_mensais"] for c, d in r.valor["categorias"].items() if d["basta"]}
        return ctx.medida(arredondar(sum(cats.values(), Decimal(0))), fonte="negócios parecidos", por_categoria=cats)
    itens = itens_12m(ctx)
    ativos = meses_ativos(itens)
    fracao = fracao_verificada(ctx)
    divisor = min(fracao, Decimal(1)) if fracao else Decimal(1)
    cats = {c: arredondar(soma(i) / ativos / divisor) for c, i in sorted(por_categoria(itens).items()) if soma(i) > 0}
    fonte = "compras totais (dependência verificada)" if fracao else "compras na distribuidora"
    return ctx.medida(arredondar(Decimal(ctx.v("compra_media_mensal")) / divisor), fonte=fonte, por_categoria=cats)


# --- Valor máximo e ciclo efetivo ----------------------------------------------------

@metrica("valor_maximo", depende=["compras_mensais", "ciclo_de_giro_por_categoria", "compras_dos_parecidos",
                                  "mix_do_pedido"])
def valor_maximo(ctx):
    """O que o lojista compra para repor o estoque uma vez (D16e, D16h)."""
    if ctx.r["compras_mensais"].situacao == FALTA:
        return ctx.falta("sem compras mensais para dimensionar", ["compras.valor_bruto"], quando_falta=ANALISTA)
    if not sem_historico_para_o_valor(ctx):
        compras = ctx.r["compras_mensais"].detalhe["por_categoria"]
        ciclos = ctx.v("ciclo_de_giro_por_categoria")
        partes = {c: v * dias_para_meses(ciclos[c]) for c, v in compras.items() if ciclos.get(c) is not None}
        sem_giro = sorted(c for c in compras if ciclos.get(c) is None)
        if not partes:
            return ctx.falta("sem giro para dimensionar o crédito", ["compras.data"], quando_falta=ANALISTA)
        usadas = sum((compras[c] for c in partes), Decimal(0))
        return ctx.medida(arredondar(sum(partes.values(), Decimal(0))), compras_mensais_da_conta=usadas,
                          por_categoria={c: arredondar(v) for c, v in sorted(partes.items())},
                          categorias_sem_giro=sem_giro, conta="com histórico")
    # Sem histórico: negócios parecidos, com a mistura do pedido limitada pela típica (D16h).
    parecidos = ctx.v("compras_dos_parecidos")
    cats = {c: d for c, d in parecidos["categorias"].items() if d["basta"]}
    if not cats:
        return ctx.falta("nenhuma categoria com negócios parecidos suficientes", ["compras.categoria"],
                         quando_falta=ANALISTA)
    tipica = sum((d["compras_mensais"] * dias_para_meses(d["ciclo_dias"]) for d in cats.values()), Decimal(0))
    compras_tipicas = sum((d["compras_mensais"] for d in cats.values()), Decimal(0))
    mix = ctx.v("mix_do_pedido")
    if not mix:
        return ctx.medida(arredondar(tipica), compras_mensais_da_conta=compras_tipicas,
                          conta="sem histórico, mistura típica dos parecidos (pedido sem produtos)")
    poucos = sorted(c for c in mix if c not in cats)
    if poucos:
        return ctx.falta(f"menos de {ctx.politica.valor.parecidos_minimo} negócios parecidos nas categorias "
                         f"do pedido: {', '.join(poucos)}", ["compras.categoria"], quando_falta=ANALISTA)
    total = parecidos["compras_mensais_total"]
    do_pedido = total * sum((Decimal(p) / 100 * dias_para_meses(cats[c]["ciclo_dias"]) for c, p in mix.items()),
                            Decimal(0))
    if do_pedido <= tipica:
        return ctx.medida(arredondar(do_pedido), compras_mensais_da_conta=total, mistura_tipica=arredondar(tipica),
                          conta="sem histórico, mistura do pedido")
    return ctx.medida(arredondar(tipica), compras_mensais_da_conta=compras_tipicas,
                      mistura_do_pedido=arredondar(do_pedido),
                      conta="sem histórico, mistura típica dos parecidos (limita a do pedido)")


@metrica("ciclo_efetivo", depende=["valor_maximo"])
def ciclo_efetivo(ctx):
    r = ctx.r["valor_maximo"]
    if r.situacao != CALCULADA or not r.detalhe.get("compras_mensais_da_conta"):
        return ctx.nao_se_aplica("sem valor máximo")
    meses = Decimal(r.valor) / Decimal(r.detalhe["compras_mensais_da_conta"])
    return ctx.medida(arredondar(meses), dias=meses * DIAS_POR_MES)


@metrica("receita_estimada", depende=["compras_mensais"])
def receita_estimada(ctx):
    if ctx.r["compras_mensais"].situacao != CALCULADA:
        return ctx.nao_se_aplica("sem compras mensais")
    margem = ctx.politica.valor.margem_do_setor_pct / 100
    return ctx.medida(arredondar(Decimal(ctx.v("compras_mensais")) * (1 + margem)), margem_pct=ctx.politica.valor.margem_do_setor_pct)


# --- A nota ----------------------------------------------------------------------------

def somar(resultados: dict, politica) -> dict:
    """A soma dos critérios e os limites que valem no caso (D16d, D16m)."""
    soma_, minimo, maximo, fora, por_criterio = 0, 0, 0, [], {}
    for id in CRITERIOS:
        r = resultados[id]
        if r.pontos is None or r.peso is None:
            fora.append(id)
            continue
        pior, melhor = politica.criterios[id].escala
        soma_ += r.pontos * r.peso
        minimo += pior * r.peso
        maximo += melhor * r.peso
        por_criterio[id] = {"pontos": r.pontos, "peso": r.peso, "contribuicao": r.pontos * r.peso,
                            "situacao": r.situacao}
    return {"soma": soma_, "minimo": minimo, "maximo": maximo, "fora": fora, "por_criterio": por_criterio}


def nota_da_soma(soma_: int, minimo: int, maximo: int, politica) -> Decimal:
    """Tudo neutro = 50; negativos até 0 em proporção ao mínimo; positivos até 100 em proporção ao máximo."""
    n = politica.nota
    if soma_ < 0:
        valor = Decimal(n.neutro) - (n.neutro - n.minima) * Decimal(soma_) / Decimal(minimo)
    elif soma_ > 0:
        valor = Decimal(n.neutro) + (n.maxima - n.neutro) * Decimal(soma_) / Decimal(maximo)
    else:
        valor = Decimal(n.neutro)
    return arredondar(valor)


@metrica("nota", depende=CRITERIOS)
def nota(ctx):
    conta = somar(ctx.r, ctx.politica)
    return ctx.medida(nota_da_soma(conta["soma"], conta["minimo"], conta["maximo"], ctx.politica), **conta)


@metrica("nota_baixa_por_falta_de_historico", depende=["nota"])
def nota_baixa_por_falta_de_historico(ctx):
    perdidos = -sum(r.contribuicao() for id in CRITERIOS if (r := ctx.r[id]).situacao == NAO_SE_APLICA
                    and r.pontos is not None and r.pontos < 0)
    ruins = [id for id in CRITERIOS if ctx.r[id].situacao == CALCULADA and (ctx.r[id].pontos or 0) < 0]
    return ctx.sinal(perdidos > 0 and not ruins, pontos_perdidos_por_nao_se_aplica=perdidos, criterios_ruins=ruins)


@metrica("sem_alerta", depende=(*CRITERIOS, *SINAIS_DE_FRAUDE, *regras.REGRAS, "novo_na_distribuidora"))
def sem_alerta(ctx):
    """Com histórico e sem alerta (red flag): nenhuma regra dura, nenhum critério alto ou médio em ruim,
    nenhum sinal de fraude (D16v)."""
    duras = regras.batem(ctx.r) + regras.sem_dado(ctx.r)
    peso_minimo = ctx.politica.peso_minimo_do_alerta()
    em_ruim = [id for id in CRITERIOS if (r := ctx.r[id]).situacao in (CALCULADA, FALTA)
               and r.pontos is not None and r.pontos < 0 and r.peso >= peso_minimo]
    fraude = [id for id in SINAIS_DE_FRAUDE if ctx.r[id].valor is True]
    novo = bool(ctx.v("novo_na_distribuidora"))
    return ctx.sinal(not duras and not em_ruim and not fraude and not novo, regras_duras=duras,
                     criterios_em_ruim=em_ruim, sinais_de_fraude=fraude, novo_na_distribuidora=novo)


@metrica("categoria_da_nota", depende=["nota", "sem_alerta"])
def categoria_da_nota(ctx):
    sem = bool(ctx.v("sem_alerta"))
    return ctx.medida(ctx.politica.fracao(ctx.v("nota"), sem_alerta=sem), sem_alerta=sem,
                      cortes=ctx.politica.cortes_da_nota(sem_alerta=sem))


# --- Teto, permitido, prazo e condições --------------------------------------------------

def fator_do_momento(momento_ruim: bool, politica) -> Decimal:
    return politica.valor.momento_ruim_fator if momento_ruim else Decimal(1)


def teto_na_fracao(valor_maximo: Decimal, fracao_pct: int, momento_ruim: bool, politica) -> Decimal:
    """Teto = valor máximo × fração × 0,8 se o momento é ruim (D16e, D16q)."""
    return arredondar(Decimal(valor_maximo) * fracao_pct / 100 * fator_do_momento(momento_ruim, politica))


def descontar(teto_: Decimal, saldo_mais_limite: Decimal, escada: dict | None) -> tuple[Decimal, bool]:
    """Valor permitido = teto − (saldo devedor + limite disponível), no máximo o teto da escada (D16e, D16f)."""
    valor = Decimal(teto_) - Decimal(saldo_mais_limite)
    limitado = bool(escada) and escada.get("teto") is not None and escada["teto"] < valor
    if limitado:
        valor = escada["teto"]
    return arredondar(valor), limitado


# --- Parcelas casadas com o giro (D29) ---------------------------------------------------

def sinais_de_fraude_batidos(resultados: dict) -> list[str]:
    """Os sinais de fraude que bateram (ou que pesam contra por falta de dado, D15)."""
    return [id for id in SINAIS_DE_FRAUDE if resultados[id].valor is True]


def nivel_na_fracao(fracao_pct: int, sem_alerta: bool, novo_na_distribuidora: bool, com_fraude: bool,
                    politica) -> str | None:
    """O nível de confiança numa categoria (D29); None na categoria de recusa."""
    if not fracao_pct:
        return None
    if com_fraude:
        return PAGAMENTO_UNICO
    p = politica.parcelas
    if novo_na_distribuidora or fracao_pct == p.baixa_na_categoria_pct:
        return BAIXA
    if fracao_pct == p.alta_na_categoria_pct and sem_alerta:
        return ALTA
    return MEDIA


def parcelas_do_nivel(nivel: str, politica) -> tuple[int, Decimal]:
    """(número de parcelas, multiplicador do teto) do nível; pagamento único: uma parcela."""
    if nivel == PAGAMENTO_UNICO:
        return 1, politica.parcelas.pagamento_unico.multiplicador_do_teto
    n = politica.parcelas.do_nivel(CHAVE_DO_NIVEL[nivel])
    return n.parcelas, n.multiplicador_do_teto


def prazo_do_nivel(nivel: str, prazo_maximo: int | None, politica) -> int | None:
    """O vencimento mais longo que o nível permite: a última parcela; no pagamento único, o prazo máximo."""
    if nivel == PAGAMENTO_UNICO:
        return prazo_maximo
    return parcelas_do_nivel(nivel, politica)[0] * politica.parcelas.intervalo_dias


def parcela_maxima_na_fracao(valor_maximo: Decimal, compras_mensais: Decimal, fracao_pct: int, momento_ruim: bool,
                             nivel: str | None, politica) -> Decimal:
    """Parcela máxima = o menor entre o valor máximo e a margem do mês, × fração × momento (D29).

    Piso: nunca abaixo do teto de um pagamento ÷ as parcelas do nível (em centavos, para cima). Assim,
    com giro lento, as parcelas ainda somam pelo menos o que o lojista teria antes das parcelas."""
    margem_do_mes = Decimal(compras_mensais) * politica.valor.margem_do_setor_pct / 100
    pela_margem = teto_na_fracao(min(Decimal(valor_maximo), margem_do_mes), fracao_pct, momento_ruim, politica)
    if nivel is None:
        return pela_margem
    n = parcelas_do_nivel(nivel, politica)[0]
    um_pagamento = teto_na_fracao(valor_maximo, fracao_pct, momento_ruim, politica)
    piso = (um_pagamento / n).quantize(CENTAVO, rounding=ROUND_CEILING)
    return max(pela_margem, piso)


def teto_do_nivel(valor_maximo: Decimal, parcela_maxima: Decimal, fracao_pct: int, momento_ruim: bool,
                  nivel: str | None, politica) -> Decimal:
    """Teto = o de um pagamento só × o multiplicador do nível, sem passar a parcela máxima × as parcelas (D29)."""
    um_pagamento = teto_na_fracao(valor_maximo, fracao_pct, momento_ruim, politica)
    if nivel is None:
        return um_pagamento
    n, multiplicador = parcelas_do_nivel(nivel, politica)
    total = arredondar(um_pagamento * multiplicador)
    if nivel != PAGAMENTO_UNICO:
        total = min(total, arredondar(Decimal(parcela_maxima) * n))
    return total


def cronograma(valor: Decimal, nivel: str, prazo_unico: int | None, politica) -> list[dict]:
    """As parcelas do valor: as do nível, iguais, de 30 em 30 dias; os centavos que sobram, um em cada,
    a partir da primeira. Pagamento único: uma parcela, no `prazo_unico`."""
    valor = arredondar(valor)
    if nivel == PAGAMENTO_UNICO:
        return [{"numero": 1, "vencimento_dias": prazo_unico, "valor": valor}]
    n = parcelas_do_nivel(nivel, politica)[0]
    passo = politica.parcelas.intervalo_dias
    base = (valor / n).quantize(CENTAVO, rounding=ROUND_FLOOR)
    resto = int((valor - base * n) / CENTAVO)
    return [{"numero": k, "vencimento_dias": passo * k, "valor": base + (CENTAVO if k <= resto else 0)}
            for k in range(1, n + 1)]


@metrica("nivel_de_confianca", depende=["categoria_da_nota", "sem_alerta", "novo_na_distribuidora",
                                        *SINAIS_DE_FRAUDE])
def nivel_de_confianca(ctx):
    fraude = sinais_de_fraude_batidos(ctx.r)
    nivel = nivel_na_fracao(ctx.v("categoria_da_nota"), bool(ctx.v("sem_alerta")),
                            bool(ctx.v("novo_na_distribuidora")), bool(fraude), ctx.politica)
    if nivel is None:
        return ctx.nao_se_aplica("categoria de recusa")
    n, multiplicador = parcelas_do_nivel(nivel, ctx.politica)
    return ctx.medida(nivel, parcelas=n, multiplicador_do_teto=multiplicador, sinais_de_fraude=fraude)


@metrica("parcela_maxima", depende=["valor_maximo", "compras_mensais", "categoria_da_nota", "momento_ruim",
                                    "nivel_de_confianca"])
def parcela_maxima(ctx):
    if ctx.r["valor_maximo"].situacao != CALCULADA or ctx.r["compras_mensais"].situacao != CALCULADA:
        return ctx.nao_se_aplica("sem valor máximo")
    ruim = bool(ctx.v("momento_ruim"))
    margem = ctx.politica.valor.margem_do_setor_pct
    return ctx.medida(parcela_maxima_na_fracao(ctx.v("valor_maximo"), ctx.v("compras_mensais"),
                                               ctx.v("categoria_da_nota"), ruim, ctx.v("nivel_de_confianca"),
                                               ctx.politica),
                      margem_do_mes=arredondar(Decimal(ctx.v("compras_mensais")) * margem / 100),
                      valor_maximo=ctx.v("valor_maximo"), fracao_pct=ctx.v("categoria_da_nota"),
                      fator_do_momento=fator_do_momento(ruim, ctx.politica))


@metrica("teto", depende=["valor_maximo", "categoria_da_nota", "momento_ruim", "nivel_de_confianca",
                          "parcela_maxima"])
def teto(ctx):
    if ctx.r["valor_maximo"].situacao != CALCULADA:
        return ctx.nao_se_aplica("sem valor máximo")
    ruim = bool(ctx.v("momento_ruim"))
    fracao = ctx.v("categoria_da_nota")
    nivel = ctx.v("nivel_de_confianca")
    detalhe = {"fracao_pct": fracao, "fator_do_momento": fator_do_momento(ruim, ctx.politica),
               "um_pagamento": teto_na_fracao(ctx.v("valor_maximo"), fracao, ruim, ctx.politica)}
    if nivel is not None:
        n, multiplicador = parcelas_do_nivel(nivel, ctx.politica)
        detalhe.update(nivel_de_confianca=nivel, multiplicador_do_teto=multiplicador, parcelas=n)
    return ctx.medida(teto_do_nivel(ctx.v("valor_maximo"), ctx.v("parcela_maxima"), fracao, ruim, nivel,
                                    ctx.politica), **detalhe)


@metrica("valor_permitido", depende=["teto", "saldo_devedor", "limite_disponivel"])
def valor_permitido(ctx):
    if ctx.r["teto"].situacao != CALCULADA:
        return ctx.nao_se_aplica("sem teto")
    if FALTA in (ctx.r["saldo_devedor"].situacao, ctx.r["limite_disponivel"].situacao):
        return ctx.falta("registro de créditos da Robbin não consultado", ["pedidos.registro_robbin_consultado"],
                         quando_falta=ANALISTA)
    ja = Decimal(ctx.v("saldo_devedor")) + Decimal(ctx.v("limite_disponivel"))
    escada = teto_da_escada(ctx)
    valor, limitado = descontar(ctx.v("teto"), ja, escada)
    detalhe = {"teto": ctx.v("teto"), "saldo_devedor_mais_limite": arredondar(ja)}
    if escada:
        detalhe["escada"] = escada
    if limitado:
        detalhe["limitado_pela_escada"] = True
    return ctx.medida(valor, **detalhe)


@metrica("prazo_maximo", depende=["ciclo_efetivo"])
def prazo_maximo(ctx):
    dias = ctx.r["ciclo_efetivo"].detalhe.get("dias")
    if dias is None:
        return ctx.nao_se_aplica("sem ciclo efetivo")
    v = ctx.politica.valor
    prazo = int(Decimal(dias).to_integral_value(rounding=ROUND_FLOOR)) + v.prazo_folga_dias
    return ctx.medida(min(prazo, v.prazo_maximo_dias), ciclo_dias=arredondar(dias, "1"))


@metrica("cronograma_de_parcelas", depende=["valor_permitido", "nivel_de_confianca", "prazo_maximo"])
def cronograma_de_parcelas(ctx):
    """O cronograma do valor de partida (o menor entre o pedido e o valor permitido)."""
    nivel = ctx.v("nivel_de_confianca")
    pedido = ctx.ficha.pedido
    if ctx.r["valor_permitido"].situacao != CALCULADA or nivel is None:
        return ctx.nao_se_aplica("sem valor permitido ou na categoria de recusa")
    if pedido.get("valor") is None or (nivel == PAGAMENTO_UNICO and pedido.get("prazo_dias") is None):
        return ctx.nao_se_aplica("sem o valor ou o prazo do pedido")
    valor = min(Decimal(pedido["valor"]), Decimal(ctx.v("valor_permitido")))
    if valor <= 0:
        return ctx.nao_se_aplica("valor permitido zero ou negativo")
    prazo_unico = None
    if nivel == PAGAMENTO_UNICO:
        prazo_max = ctx.v("prazo_maximo")
        prazo_unico = min(int(pedido["prazo_dias"]), prazo_max) if prazo_max is not None else int(pedido["prazo_dias"])
    return ctx.medida(cronograma(valor, nivel, prazo_unico, ctx.politica), nivel_de_confianca=nivel,
                      total=arredondar(valor))


def condicoes_na_fracao(novo_na_distribuidora: bool, fracao_pct: int, politica) -> tuple[list[str], list[str]]:
    """As condições obrigatórias e os motivos (D16f): liberação em partes para o novo e na categoria de 25%."""
    motivos = []
    if novo_na_distribuidora:
        motivos.append("novo na distribuidora")
    if fracao_pct == politica.valor.liberacao_em_partes_categoria_pct:
        motivos.append(f"categoria de {fracao_pct}%")
    return ([LIBERACAO_EM_PARTES] if motivos else []), motivos


@metrica("condicoes_obrigatorias", depende=["novo_na_distribuidora", "categoria_da_nota"])
def condicoes_obrigatorias(ctx):
    condicoes, motivos = condicoes_na_fracao(bool(ctx.v("novo_na_distribuidora")), ctx.v("categoria_da_nota"),
                                             ctx.politica)
    return ctx.medida(condicoes, motivos=motivos)


# --- Borda e o que falta --------------------------------------------------------------------

@metrica("nota_perto_de_corte", depende=["nota", "sem_alerta"])
def nota_perto_de_corte(ctx):
    cortes = ctx.politica.cortes_da_nota(sem_alerta=bool(ctx.v("sem_alerta")))
    distancias = {c: abs(ctx.v("nota") - c) for c in cortes}
    corte = min(distancias, key=distancias.get)
    return ctx.sinal(distancias[corte] <= ctx.politica.borda.distancia_do_corte, corte_mais_perto=corte,
                     distancia=distancias[corte])


@metrica("caso_de_borda", depende=["nota_perto_de_corte", "nota_baixa_por_falta_de_historico", "categoria_da_nota"])
def caso_de_borda(ctx):
    alta = ctx.politica.pesos.alta
    alta_ruim = [id for id in CRITERIOS if ctx.r[id].situacao == CALCULADA and ctx.r[id].peso == alta
                 and (ctx.r[id].pontos or 0) < 0]
    saida_da_recusa = ctx.v("categoria_da_nota") == 0 and not alta_ruim
    motivos = [m for m, sim in (("nota perto de um corte", ctx.v("nota_perto_de_corte")),
                                ("nota baixa por falta de histórico", ctx.v("nota_baixa_por_falta_de_historico")),
                                ("categoria de recusa com saída possível", saida_da_recusa)) if sim]
    return ctx.sinal(bool(motivos), motivos=motivos, criterios_altos_em_ruim=alta_ruim)


@metrica("dados_faltando", depende=("*",))
def dados_faltando(ctx):
    lista = []
    for id, r in ctx.r.items():
        if r.situacao == FALTA:
            lista.append({"id": id, "campos": r.detalhe.get("campos", []), "quando_falta": r.quando_falta,
                          "motivo": r.detalhe.get("motivo")})
        elif r.situacao == SEM_AUTORIZACAO and ctx.v("caso_de_borda"):
            lista.append({"id": id, "campos": [], "quando_falta": "neutro", "motivo": r.detalhe.get("motivo")})
    return ctx.medida(lista)


# --- A mesma conta em outra categoria (para as travas da fase 7) -------------------------------

def fracoes(politica) -> list[int]:
    """As categorias, da maior para a menor, com a de recusa (0) no fim."""
    return [c.fracao_pct for c in politica.categorias] + [0]


def vizinha(fracao_pct: int, degrau: str, politica) -> int:
    """A categoria um degrau acima ("subir") ou abaixo ("descer"); "manter" fica onde está."""
    lista = fracoes(politica)
    i = lista.index(fracao_pct)
    if degrau == "subir":
        return lista[max(i - 1, 0)]
    if degrau == "descer":
        return lista[min(i + 1, len(lista) - 1)]
    return fracao_pct


def permitido_na_fracao(resultados: dict, fracao_pct: int, politica) -> dict | None:
    """O nível, a parcela máxima, o teto, o valor permitido e as condições se a categoria fosse `fracao_pct`.

    A mesma conta das métricas nivel_de_confianca, parcela_maxima, teto,
    valor_permitido e condicoes_obrigatorias (as mesmas funções), com a fração
    trocada: subir ou descer uma categoria muda o nível e, com ele, as parcelas
    (D29). None sem valor máximo ou sem valor permitido.
    """
    vm, vp = resultados["valor_maximo"], resultados["valor_permitido"]
    if vm.situacao != CALCULADA or vp.situacao != CALCULADA:
        return None
    ruim = bool(resultados["momento_ruim"].valor)
    novo = bool(resultados["novo_na_distribuidora"].valor)
    nivel = nivel_na_fracao(fracao_pct, bool(resultados["sem_alerta"].valor), novo,
                            bool(sinais_de_fraude_batidos(resultados)), politica)
    parcela_max = parcela_maxima_na_fracao(vm.valor, resultados["compras_mensais"].valor, fracao_pct, ruim, nivel,
                                           politica)
    teto_ = teto_do_nivel(vm.valor, parcela_max, fracao_pct, ruim, nivel, politica)
    valor, limitado = descontar(teto_, vp.detalhe["saldo_devedor_mais_limite"], vp.detalhe.get("escada"))
    condicoes, motivos = condicoes_na_fracao(novo, fracao_pct, politica)
    prazo_max = resultados["prazo_maximo"].valor
    n = parcelas_do_nivel(nivel, politica)[0] if nivel else None
    return {"fracao_pct": fracao_pct, "nivel_de_confianca": nivel, "parcela_maxima": parcela_max,
            "numero_de_parcelas": n, "prazo_do_nivel": prazo_do_nivel(nivel, prazo_max, politica) if nivel else None,
            "teto": teto_, "valor_permitido": valor, "limitado_pela_escada": limitado, "prazo_maximo": prazo_max,
            "condicoes_obrigatorias": condicoes, "motivos_das_condicoes": motivos}


def oferta(valor: Decimal, na_categoria: dict, pedido_prazo: int, politica) -> dict:
    """O cronograma, o número de parcelas e o prazo (o vencimento da última) de um valor numa categoria (D29).

    Em parcelas, o prazo pedido não limita a oferta; no pagamento único, o crédito
    vence no menor entre o pedido e o prazo máximo, como antes (D16f)."""
    nivel = na_categoria["nivel_de_confianca"]
    prazo_unico = None
    if nivel == PAGAMENTO_UNICO:
        prazo_max = na_categoria["prazo_maximo"]
        prazo_unico = min(pedido_prazo, prazo_max) if prazo_max is not None else pedido_prazo
    parcelas = cronograma(valor, nivel, prazo_unico, politica)
    return {"nivel_de_confianca": nivel, "numero_de_parcelas": len(parcelas), "parcelas": parcelas,
            "prazo_dias": parcelas[-1]["vencimento_dias"]}


# --- A decisão de partida (D16a, D16e, D16f, D16v) ---------------------------------------------

def decidir(resultados: dict, ficha) -> dict:
    """A decisão de partida do Python, na ordem da D16v. Nunca decide pedido real sozinha (D25).

    O crédito sai no cronograma do nível (D29): `prazo_dias` é o vencimento da última parcela."""
    batidas = regras.batem(resultados)
    if batidas:
        return {"decisao": RECUSAR, "por": "regra dura", "regras": batidas}
    analista = [f for f in resultados["dados_faltando"].valor if f["quando_falta"] == ANALISTA]
    if analista:
        return {"decisao": ANALISTA_, "por": "dado que manda para o analista", "faltando": analista}
    pedir = [f for f in resultados["dados_faltando"].valor if f["quando_falta"] == PEDIR_DADO]
    if pedir:
        campos = sorted({c for f in pedir for c in f["campos"]})
        return {"decisao": PEDIR, "por": "valor ou prazo do pedido faltando", "campos": campos}
    permitido = resultados["valor_permitido"]
    if permitido.situacao != CALCULADA:
        return {"decisao": ANALISTA_, "por": "valor permitido não calculado",
                "motivo": permitido.detalhe.get("motivo")}
    pedido_valor = Decimal(ficha.pedido["valor"])
    pedido_prazo = int(ficha.pedido["prazo_dias"])
    limite = Decimal(permitido.valor)
    if limite <= 0:
        return {"decisao": RECUSAR, "por": "valor permitido zero ou negativo", "valor_permitido": limite,
                "categoria_pct": resultados["categoria_da_nota"].valor}
    valor = min(pedido_valor, limite)
    parcelas = resultados["cronograma_de_parcelas"].valor  # o mesmo valor: o menor entre o pedido e o permitido
    prazo = parcelas[-1]["vencimento_dias"]
    condicoes = list(resultados["condicoes_obrigatorias"].valor)
    decisao = CONDICAO if condicoes else (APROVAR if pedido_valor <= limite else PARTE)
    return {"decisao": decisao, "por": "nota e valor", "valor": arredondar(valor), "prazo_dias": prazo,
            "nivel_de_confianca": resultados["nivel_de_confianca"].valor, "numero_de_parcelas": len(parcelas),
            "parcelas": parcelas, "condicoes": condicoes, "parte_do_pedido": pedido_valor > limite,
            "prazo_reduzido": prazo < pedido_prazo, "valor_permitido": limite}
