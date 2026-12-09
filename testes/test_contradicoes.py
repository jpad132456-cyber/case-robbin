"""As três contradições com a base (D16r revista), nos dois lados de cada corte.

Números soltos nos cortes da política, sem lojista inventado: o resultado das
métricas de que a contradição depende é dado direto ao contexto.
"""

from datetime import date
from decimal import Decimal

import pytest

from motor import ficha as modulo_ficha
from motor import metricas, semantica
from motor import politica as modulo_politica
from motor.metricas import CALCULADA, NAO_SE_APLICA, Resultado
from motor.metricas.pedido import COMPRAS_POR_MES, PAGAMENTO_EM_DIA, TEMPO_DE_CLIENTE, TIPOS_DE_CONTRADICAO

POL = modulo_politica.carregar()
SEM = {m.id: m for m in semantica.carregar().metricas}


def _rodar(afirmacoes, tempo=None, em_dia=None, atraso=None, media=None, porta_a=True):
    metricas.ordem()
    ficha = modulo_ficha.Ficha(pedido={"lojista_id": "x"}, dia=date(2026, 12, 7), lojista={}, tabelas={},
                               base=None, afirmacoes=afirmacoes, porta_a=porta_a)
    ctx = metricas.Contexto(ficha, POL, SEM, False)

    def r(valor):
        return Resultado(CALCULADA, valor) if valor is not None else Resultado(NAO_SE_APLICA, None)

    ctx.r.update(tempo_de_relacionamento=r(tempo), pct_pago_em_dia=r(None if em_dia is None else Decimal(em_dia)),
                 pior_atraso=r(atraso), compra_media_mensal=r(None if media is None else Decimal(media)))
    ctx.atual = "contradicao_com_a_base"
    return metricas.REGISTRO["contradicao_com_a_base"].funcao(ctx)


def _a(tipo, valor=None):
    return {"tipo": tipo, "valor": valor, "trecho": "um trecho"}


def test_a_lista_fechada_e_a_dos_termos():
    ids = {t.id for t in semantica.carregar().termos}
    assert set(TIPOS_DE_CONTRADICAO) <= ids


def test_sem_porta_a_nao_se_aplica():
    r = _rodar([], porta_a=False)
    assert r.situacao == NAO_SE_APLICA and r.valor is False


@pytest.mark.parametrize("declarado,base,desmente", [(30, 24, False), (31, 24, True), (None, 24, False)])
def test_tempo_de_cliente_no_corte_de_6_meses(declarado, base, desmente):
    assert _rodar([_a(TEMPO_DE_CLIENTE, declarado)], tempo=base).valor is desmente


def test_tempo_de_cliente_sem_compra_na_base_desmente():
    assert _rodar([_a(TEMPO_DE_CLIENTE, None)], tempo=None).valor is True


@pytest.mark.parametrize("em_dia,atraso,desmente", [
    (80, 29, False),   # no corte: 80% não é ruim; 29 dias não é grave
    ("79.9", 0, True),  # abaixo de 80%
    (100, 30, True),   # atraso de 30 dias
    (None, None, False),  # sem título vencido: a base não desmente
])
def test_pagamento_em_dia_nos_cortes_do_ruim(em_dia, atraso, desmente):
    assert _rodar([_a(PAGAMENTO_EM_DIA)], em_dia=em_dia, atraso=atraso).valor is desmente


@pytest.mark.parametrize("declarado,media,desmente", [(15000, 10000, False), (15001, 10000, True),
                                                      (100, None, True), (None, 10000, False)])
def test_compras_por_mes_no_corte_de_1_5_vez(declarado, media, desmente):
    assert _rodar([_a(COMPRAS_POR_MES, declarado)], media=media).valor is desmente


def test_a_trilha_guarda_o_trecho_e_o_motivo():
    r = _rodar([_a(TEMPO_DE_CLIENTE, 40), _a(COMPRAS_POR_MES, 1)], tempo=12, media=10)
    assert r.valor is True and len(r.detalhe["contradicoes"]) == 1
    assert r.detalhe["contradicoes"][0]["trecho"] == "um trecho" and "40" in r.detalhe["contradicoes"][0]["motivo"]
