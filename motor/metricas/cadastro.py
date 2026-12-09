"""Empresa e sócios: cadastro público e bureau (D14, D16b, D16d, D16g, D16i, D16j, D16u)."""

from decimal import Decimal

from motor.metricas import FALTA, metrica
from motor.metricas.apoio import (arredondar, compras_totais_verificadas, itens_12m, menos_dias, menos_meses,
                                  meses_inteiros, na_janela, soma)

IRREGULAR = ("baixada", "inapta", "suspensa")


def do_setor(ctx, cnae) -> bool:
    texto = "".join(ch for ch in str(cnae or "") if ch.isdigit())
    return bool(texto) and any(texto.startswith(p) for p in ctx.politica.setor.cnae_comeca_com)


def socios_na_data(ctx) -> list[dict]:
    """Os sócios na data do pedido (a ficha já tirou quem entrou depois e apagou a saída futura)."""
    return [s for s in ctx.ficha.t("socios") if s.get("data_saida") is None]


def socios_relevantes(ctx) -> list[dict]:
    """Administrador ou 20% ou mais do capital (D16d). Participação desconhecida conta como relevante."""
    corte = ctx.politica.definicoes.socio_relevante_participacao_pct
    return [s for s in socios_na_data(ctx)
            if s.get("administrador") or s.get("participacao") is None or Decimal(s["participacao"]) >= corte]


def empresas_de(ctx, pessoa_ref: str) -> list[dict]:
    return [e for e in ctx.ficha.t("empresas_dos_socios") if e.get("pessoa_ref") == pessoa_ref]


@metrica("idade_do_cnpj")
def idade_do_cnpj(ctx):
    abertura = (ctx.ficha.lojista or {}).get("data_abertura")
    if abertura is None:
        return ctx.falta("data de abertura do CNPJ não informada", ["lojistas.data_abertura"])
    c = ctx.politica.criterios[ctx.atual].cortes
    meses = meses_inteiros(abertura, ctx.ficha.dia)
    pontos = 1 if meses > c["bom_acima_de_meses"] else -1 if meses < c["ruim_abaixo_de_meses"] else 0
    return ctx.criterio(pontos, meses, data_abertura=abertura)


@metrica("cnpj_novo", depende=["idade_do_cnpj"])
def cnpj_novo(ctx):
    if ctx.r["idade_do_cnpj"].situacao == FALTA:
        return ctx.falta("data de abertura do CNPJ não informada", ["lojistas.data_abertura"])
    meses = ctx.v("idade_do_cnpj")
    return ctx.sinal(meses < ctx.politica.definicoes.cnpj_novo_abaixo_de_meses, idade_meses=meses)


@metrica("cnpj_irregular")
def cnpj_irregular(ctx):
    situacao = (ctx.ficha.lojista or {}).get("situacao_cadastral")
    if situacao is None:
        return ctx.falta("situação cadastral do CNPJ não consultada", ["lojistas.situacao_cadastral"])
    return ctx.sinal(situacao in IRREGULAR, situacao_cadastral=situacao)


@metrica("restricao_ativa_no_cnpj")
def restricao_ativa_no_cnpj(ctx):
    linhas = ctx.ficha.t("bureau_empresa")
    negativacao = [b.get("negativacao_ativa") for b in linhas]
    protesto = [b.get("protesto_ativo") for b in linhas]
    if True in negativacao or True in protesto:
        return ctx.sinal(True, negativacao_ativa=True in negativacao, protesto_ativo=True in protesto)
    if not linhas or None in negativacao or None in protesto:
        return ctx.falta("consulta de negativação ou protesto da empresa não feita",
                         ["bureau_empresa.negativacao_ativa", "bureau_empresa.protesto_ativo"])
    return ctx.sinal(False)


@metrica("score_do_bureau")
def score_do_bureau(ctx):
    scores = [b.get("score") for b in ctx.ficha.t("bureau_empresa") if b.get("score") is not None]
    if not scores:
        return ctx.falta("score da empresa não consultado", ["bureau_empresa.score"])
    c = ctx.politica.criterios[ctx.atual].cortes
    score = min(scores)
    pontos = 1 if score >= c["alto_a_partir_de"] else -2 if score <= c["baixo_ate"] else 0
    return ctx.criterio(pontos, score)


@metrica("consultas_de_credores")
def consultas_de_credores(ctx):
    s = ctx.politica.sinais
    dia = ctx.ficha.dia
    inicio = menos_dias(dia, s.consultas_janela_dias)
    outras = [c for c in ctx.ficha.t("consultas_de_bureau")
              if c.get("consulente") != "robbin" and c.get("data") and inicio <= c["data"] <= dia]
    return ctx.sinal(len(outras) >= s.consultas_minimo, consultas_30_dias=len(outras))


@metrica("troca_recente_de_socio")
def troca_recente_de_socio(ctx):
    socios = ctx.ficha.t("socios")
    if not socios:
        return ctx.falta("quadro de sócios não informado", ["socios.data_entrada"])
    c = ctx.politica.criterios[ctx.atual].cortes
    abertura = (ctx.ficha.lojista or {}).get("data_abertura")
    dia = ctx.ficha.dia
    # Entrar na abertura do CNPJ é fundar a empresa, não trocar de sócio.
    eventos = [s["data_entrada"] for s in socios
               if s.get("data_entrada") is not None and (abertura is None or s["data_entrada"] > abertura)]
    eventos += [s["data_saida"] for s in socios if s.get("data_saida") is not None]
    sem_data = sum(1 for s in socios if s.get("data_entrada") is None)
    if not eventos:
        if sem_data:
            return ctx.falta("data de entrada de sócio não informada", ["socios.data_entrada"],
                             meses_desde_a_ultima_troca=None)
        # Nenhuma troca além da fundação: o critério fica fora da soma e dos limites (D16v).
        return ctx.nao_se_aplica("nenhuma troca de sócio além da fundação da empresa")
    meses = meses_inteiros(max(eventos), dia)
    pontos = -2 if meses < c["muito_recente_meses"] else -1 if meses <= c["recente_meses"] else 0
    if sem_data and pontos > -1:
        return ctx.falta("data de entrada de sócio não informada", ["socios.data_entrada"],
                         meses_desde_a_ultima_troca=meses)
    return ctx.criterio(pontos, meses, ultima_troca=max(eventos))


@metrica("cpf_dos_socios", depende=["novo_na_distribuidora"])
def cpf_dos_socios(ctx):
    """O pior sócio relevante (D16b, D16d); importância alta sem histórico ou com um sócio só (D16u)."""
    c = ctx.politica.criterios[ctx.atual].cortes
    alta = bool(ctx.v("novo_na_distribuidora")) or len(socios_na_data(ctx)) == 1
    relevantes = socios_relevantes(ctx)
    if not relevantes:
        return ctx.falta("nenhum sócio relevante informado", ["socios.pessoa_ref"], alta=alta)
    bureau = {b.get("pessoa_ref"): b for b in ctx.ficha.t("bureau_socios")}
    por_socio, faltou = {}, False
    for s in relevantes:
        b = bureau.get(s["pessoa_ref"]) or {}
        empresas = empresas_de(ctx, s["pessoa_ref"])
        fechou_devendo = any(e.get("data_fechamento") is not None and e.get("fechou_devendo") for e in empresas)
        fechou_sem_saber = any(e.get("data_fechamento") is not None and e.get("fechou_devendo") is None
                               for e in empresas)
        score, restricoes = b.get("score"), b.get("restricoes")
        if restricoes or fechou_devendo or (score is not None and score <= c["score_baixo_ate"]):
            pontos = -2
        elif not b or score is None or restricoes is None or fechou_sem_saber:
            pontos, faltou = -1, True
        elif score >= c["score_alto_a_partir_de"] and b.get("dividas_quitadas") is True:
            pontos = 2
        else:
            pontos = 0
        por_socio[s["pessoa_ref"]] = {"pontos": pontos, "score": score, "restricoes": restricoes,
                                      "dividas_quitadas": b.get("dividas_quitadas"), "fechou_devendo": fechou_devendo}
    pior = min(p["pontos"] for p in por_socio.values())
    detalhe = {"socios_relevantes": len(relevantes), "importancia_alta": alta, "por_socio": por_socio}
    if pior == -1 and faltou:
        return ctx.falta("consulta de crédito pessoal de sócio relevante faltando", ["bureau_socios.score",
                         "bureau_socios.restricoes"], alta=alta, **detalhe)
    return ctx.criterio(pior, pior, alta=alta, **detalhe)


@metrica("empresa_anterior_fechada_devendo")
def empresa_anterior_fechada_devendo(ctx):
    fechadas = [e for s in socios_relevantes(ctx) for e in empresas_de(ctx, s["pessoa_ref"])
                if e.get("data_fechamento") is not None]
    if any(e.get("fechou_devendo") for e in fechadas):
        return ctx.sinal(True, empresas_fechadas_devendo=sum(1 for e in fechadas if e.get("fechou_devendo")))
    if any(e.get("fechou_devendo") is None for e in fechadas):
        return ctx.falta("não se sabe se empresa fechada de sócio deixou dívida", ["empresas_dos_socios.fechou_devendo"])
    return ctx.sinal(False, empresas_fechadas=len(fechadas))


@metrica("experiencia_no_setor")
def experiencia_no_setor(ctx):
    meses = ctx.politica.sinais.experiencia_no_setor_meses
    limite = menos_meses(ctx.ficha.dia, meses)
    empresas = [e for s in socios_relevantes(ctx) for e in empresas_de(ctx, s["pessoa_ref"])]
    boas = [e for e in empresas if do_setor(ctx, e.get("cnae_principal")) and e.get("data_abertura") is not None
            and e["data_abertura"] <= limite and (e.get("data_fechamento") is None or e.get("fechou_devendo") is False)]
    if boas:
        return ctx.sinal(True, empresas_do_setor=len(boas))
    if any(e.get("cnae_principal") is None or e.get("data_abertura") is None for e in empresas):
        return ctx.falta("atividade ou abertura de empresa de sócio não informada",
                         ["empresas_dos_socios.cnae_principal", "empresas_dos_socios.data_abertura"],
                         se_pesa_contra=False)
    return ctx.sinal(False, outras_empresas=len(empresas))


@metrica("atividade_fora_do_setor")
def atividade_fora_do_setor(ctx):
    cnaes = [a.get("cnae") for a in ctx.ficha.t("lojistas_atividades") if a.get("cnae")]
    if not cnaes:
        return ctx.falta("atividades do CNPJ não informadas", ["lojistas_atividades.cnae"])
    return ctx.sinal(not any(do_setor(ctx, c) for c in cnaes), atividades=len(cnaes))


@metrica("mudanca_recente_no_cadastro")
def mudanca_recente_no_cadastro(ctx):
    s = ctx.politica.sinais
    dia = ctx.ficha.dia
    inicio = menos_meses(dia, s.mudanca_no_cadastro_meses)
    mudancas = [a for a in ctx.ficha.t("alteracoes_cadastrais")
                if a.get("campo") in s.mudanca_no_cadastro_campos and a.get("data") and na_janela(a["data"], inicio, dia)]
    return ctx.sinal(bool(mudancas), campos=sorted({a["campo"] for a in mudancas}))


@metrica("compras_acima_do_teto_do_regime", depende=["dependencia"])
def compras_acima_do_teto_do_regime(ctx):
    regime = (ctx.ficha.lojista or {}).get("regime_tributario")
    if regime is None:
        return ctx.falta("regime tributário não informado", ["lojistas.regime_tributario"])
    if regime not in ("mei", "simples_nacional"):
        return ctx.sinal(False, regime=regime, motivo="regime sem teto de faturamento")
    vigencia = ctx.politica.teto_do_regime_em(ctx.ficha.dia)
    teto = getattr(vigencia, regime)
    verificadas = compras_totais_verificadas(ctx)
    compras, fonte = (verificadas, "totais verificadas") if verificadas is not None else (soma(itens_12m(ctx)),
                                                                                       "na distribuidora")
    return ctx.sinal(compras > teto, compras_12_meses=arredondar(compras), fonte=fonte, regime=regime,
                     teto=teto, lei=vigencia.lei)
