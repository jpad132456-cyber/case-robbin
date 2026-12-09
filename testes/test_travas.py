"""As travas do Python sobre a proposta do Decisor (D16a, D16c, D16e, D16f, D29).

Números soltos, sem lojista inventado: o resultado das métricas que as travas
leem é dado direto. Valor máximo 100.000, compras mensais 400.000 (a margem do
mês, 171.200, não limita a parcela), sem saldo devedor nem escada, com alerta,
sem sinal de fraude, prazo máximo 60 dias; o pedido é de 40.000 em 90 dias,
salvo onde o teste muda. Na categoria de 50% (média), o teto é 50.000 × 1,5.
"""

from datetime import date
from decimal import Decimal

import pytest

from agentes.esquemas import Decisao
from fluxo import travas
from motor import ficha as modulo_ficha
from motor import limite, regras, semantica
from motor import politica as modulo_politica
from motor.metricas import CALCULADA, Resultado

POL = modulo_politica.carregar()
SEM = {m.id: m for m in semantica.carregar().metricas}


def _resultados(categoria=50, altos_em_ruim=(), novo=False, batida=None, sem_alerta=False, fraude=None,
                **extras):
    r = {id: Resultado(CALCULADA, id == batida) for id in regras.REGRAS}
    r.update({id: Resultado(CALCULADA, id == fraude) for id in limite.SINAIS_DE_FRAUDE})
    r.update(
        categoria_da_nota=Resultado(CALCULADA, categoria),
        caso_de_borda=Resultado(CALCULADA, True, detalhe={"criterios_altos_em_ruim": list(altos_em_ruim)}),
        valor_maximo=Resultado(CALCULADA, Decimal(100000)),
        compras_mensais=Resultado(CALCULADA, Decimal(400000)),
        sem_alerta=Resultado(CALCULADA, sem_alerta),
        valor_permitido=Resultado(CALCULADA, Decimal(100000) * categoria / 100,
                                  detalhe={"saldo_devedor_mais_limite": Decimal(0)}),
        momento_ruim=Resultado(CALCULADA, False),
        novo_na_distribuidora=Resultado(CALCULADA, novo),
        prazo_maximo=Resultado(CALCULADA, 60),
        pct_pago_em_dia=Resultado(CALCULADA, Decimal(70), pontos=-2, peso=3),
        pior_atraso=Resultado(CALCULADA, 0, pontos=1, peso=3),
    )
    r.update(extras)
    return r


def _ficha(valor=40000, prazo=90):
    return modulo_ficha.Ficha(pedido={"lojista_id": "x", "valor": Decimal(valor), "prazo_dias": prazo},
                              dia=date(2026, 12, 7), lojista={}, tabelas={}, base=None)


def _proposta(degrau="manter", proposta="seguir", valor=None, extras=(), fatos=()):
    return Decisao(degrau=degrau, proposta=proposta, valor_proposto=valor, condicoes_extras=list(extras),
                   fatos_citados=list(fatos), bandeiras=[], justificativa="")


def _aplicar(proposta, resultados=None, ficha=None):
    return travas.aplicar(proposta, resultados or _resultados(), ficha or _ficha(), POL, SEM)


def test_o_degrau_e_de_uma_categoria_so():
    assert limite.vizinha(50, "subir", POL) == 75 and limite.vizinha(50, "descer", POL) == 25
    assert limite.vizinha(100, "subir", POL) == 100 and limite.vizinha(0, "descer", POL) == 0
    final = _aplicar(_proposta("subir"), ficha=_ficha(valor=200000))
    assert final["categoria_pct"] == 75 and final["valor"] == Decimal(112500)  # 75.000 × 1,5 (média)
    assert (final["nivel_de_confianca"], final["numero_de_parcelas"]) == (limite.MEDIA, 3)


def test_o_permitido_na_categoria_e_a_mesma_conta_do_motor():
    r = _resultados(categoria=75)
    assert limite.permitido_na_fracao(r, 75, POL)["valor_permitido"] == Decimal(112500)  # 75.000 × 1,5
    ruim = _resultados(categoria=75, momento_ruim=Resultado(CALCULADA, True))
    assert limite.permitido_na_fracao(ruim, 75, POL)["valor_permitido"] == Decimal(90000)  # × 0,8


def test_valor_acima_do_permitido_e_cortado():
    final = _aplicar(_proposta(valor=90000), ficha=_ficha(valor=100000))
    assert final["valor"] == Decimal(75000) and final["decisao"] == limite.PARTE
    assert final["travas"][0]["regra"].startswith("valor acima do permitido")


def test_valor_menor_proposto_vale():
    final = _aplicar(_proposta(valor=30000))
    assert final["valor"] == Decimal(30000) and not final["travas"]


def test_valor_proposto_zero_vai_ao_analista():
    assert _aplicar(_proposta(valor=0))["decisao"] == limite.ANALISTA_


def test_recusa_sem_fato_contra_vai_ao_analista():
    final = _aplicar(_proposta(proposta="recusar", fatos=["pior_atraso", "nao_existe"]))
    assert final["decisao"] == limite.ANALISTA_ and "D16a" in final["travas"][0]["regra"]


def test_recusa_com_fato_contra_vale():
    final = _aplicar(_proposta(proposta="recusar", fatos=["pct_pago_em_dia"]))
    assert final["decisao"] == limite.RECUSAR and final["fatos_contra"] == ["pct_pago_em_dia"]


def test_descer_ate_a_recusa_sem_fato_contra_vai_ao_analista():
    final = _aplicar(_proposta("descer"), resultados=_resultados(categoria=25))
    assert final["decisao"] == limite.ANALISTA_


def test_saida_da_recusa_com_criterio_alto_em_ruim_e_barrada():
    final = _aplicar(_proposta("subir"), resultados=_resultados(categoria=0, altos_em_ruim=["pior_atraso"]))
    assert final["decisao"] == limite.RECUSAR and final["categoria_pct"] == 0
    assert "D16c" in final["travas"][0]["regra"]


def test_saida_da_recusa_sem_criterio_alto_em_ruim_vai_a_25_com_liberacao_em_partes():
    final = _aplicar(_proposta("subir"), resultados=_resultados(categoria=0))
    assert final["categoria_pct"] == 25 and final["condicoes"] == [limite.LIBERACAO_EM_PARTES]
    assert final["decisao"] == limite.CONDICAO
    # baixa: 25.000 × 1 (o mesmo de antes das parcelas), em 2 parcelas, uma por parte da liberação (D29)
    assert final["valor"] == Decimal(25000) and final["nivel_de_confianca"] == limite.BAIXA
    assert [(p["vencimento_dias"], p["valor"]) for p in final["parcelas"]] == [(30, Decimal(12500)), (60, Decimal(12500))]


def test_condicao_obrigatoria_nao_sai():
    final = _aplicar(_proposta("descer"))  # 50% → 25%: liberação em partes obrigatória
    assert limite.LIBERACAO_EM_PARTES in final["condicoes"]
    novo = _aplicar(_proposta(), resultados=_resultados(novo=True))
    assert novo["condicoes"] == [limite.LIBERACAO_EM_PARTES]
    # o novo fica na baixa (2 parcelas), com o multiplicador 1: 50.000 cobre o pedido de 40.000 (D29)
    assert (novo["nivel_de_confianca"], novo["valor"], novo["numero_de_parcelas"]) == \
        (limite.BAIXA, Decimal(40000), 2)


def test_condicao_extra_da_ia_entra():
    final = _aplicar(_proposta(extras=["liberação em partes"]))
    assert final["condicoes"] == [limite.LIBERACAO_EM_PARTES] and final["decisao"] == limite.CONDICAO


def test_o_prazo_e_o_da_ultima_parcela_e_o_pedido_nao_limita():
    final = _aplicar(_proposta(), ficha=_ficha(prazo=30))
    assert [p["vencimento_dias"] for p in final["parcelas"]] == [30, 60, 90]  # média
    assert final["prazo_dias"] == 90 and not final["prazo_reduzido"]  # D29, decisão 6
    alta = _aplicar(_proposta(), resultados=_resultados(categoria=100, sem_alerta=True), ficha=_ficha(valor=400000))
    assert alta["nivel_de_confianca"] == limite.ALTA and alta["valor"] == Decimal(200000)  # 100.000 × 2
    assert [p["vencimento_dias"] for p in alta["parcelas"]] == [30, 60, 90, 120]


def test_com_sinal_de_fraude_pagamento_unico_cortado_no_prazo_maximo():
    final = _aplicar(_proposta(), resultados=_resultados(categoria=100, sem_alerta=True,
                                                         fraude=limite.SINAIS_DE_FRAUDE[0]),
                     ficha=_ficha(valor=400000))
    assert final["nivel_de_confianca"] == limite.PAGAMENTO_UNICO and final["numero_de_parcelas"] == 1
    assert final["valor"] == Decimal(100000)  # 100.000 × 1, o mesmo de antes das parcelas
    assert final["prazo_dias"] == 60 and final["prazo_reduzido"]  # o menor entre o pedido e o prazo máximo


def test_segunda_barreira_parcela_fora_do_nivel_vai_ao_analista(monkeypatch):
    na = limite.permitido_na_fracao(_resultados(), 50, POL)
    certa = limite.oferta(Decimal(40000), na, 90, POL)
    assert travas.fora_do_nivel(certa, na) == []
    errada = {**certa, "parcelas": [*certa["parcelas"][:-1], {"numero": 3, "vencimento_dias": 120,
                                                              "valor": na["parcela_maxima"] + 1}]}
    assert len(travas.fora_do_nivel(errada, na)) == 2  # acima da parcela máxima e depois dos 90 dias
    monkeypatch.setattr(limite, "oferta", lambda *a: errada)
    final = _aplicar(_proposta())
    assert final["decisao"] == limite.ANALISTA_ and "D29" in final["travas"][0]["regra"]


@pytest.mark.parametrize("pedido", ["subir", "manter"])
def test_regra_dura_vence_a_ia(pedido):
    final = _aplicar(_proposta(pedido), resultados=_resultados(batida="cnpj_irregular"))
    assert final["decisao"] == limite.RECUSAR and final["regras"] == ["cnpj_irregular"]


def test_analista_proposto_vai_ao_analista():
    assert _aplicar(_proposta(proposta="analista"))["decisao"] == limite.ANALISTA_


def test_folga_caindo_e_fato_contra_para_recusar():
    """A folga de pagamento caindo é sinal à IA contra, mas o sinal dela na semântica é o da folga."""
    r = _resultados(folga_de_pagamento=Resultado(CALCULADA, True))
    final = _aplicar(_proposta(proposta="recusar", fatos=["folga_de_pagamento"]), r)
    assert final["decisao"] == limite.RECUSAR and final["fatos_contra"] == ["folga_de_pagamento"]
    sem_sinal = _resultados(folga_de_pagamento=Resultado(CALCULADA, False))
    assert _aplicar(_proposta(proposta="recusar", fatos=["folga_de_pagamento"]), sem_sinal)["decisao"] \
        == limite.ANALISTA_

