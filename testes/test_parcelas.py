"""As parcelas casadas com o giro (D29).

Números soltos, sem lojista inventado: as funções do motor recebem os valores
direto. O exemplo da política (seção 4b): compras mensais de R$ 10.000, ciclo de
meio mês, valor máximo de R$ 5.000, sem saldo devedor.
"""

import re
from decimal import Decimal
from pathlib import Path

import pytest
from pydantic import ValidationError

from motor import limite
from motor import politica as modulo_politica
from motor.metricas import CALCULADA, Resultado

RAIZ = Path(__file__).resolve().parent.parent
POL = modulo_politica.carregar()
ALTA, MEDIA, BAIXA, UNICO = limite.ALTA, limite.MEDIA, limite.BAIXA, limite.PAGAMENTO_UNICO


# --- Os níveis --------------------------------------------------------------------------

@pytest.mark.parametrize("fracao, sem_alerta, novo, fraude, nivel", [
    (100, True, False, False, ALTA),
    (100, False, False, False, MEDIA),  # 100% com alerta fica na média (decisão 1)
    (75, True, False, False, MEDIA),
    (50, True, False, False, MEDIA),
    (25, True, False, False, BAIXA),
    (100, True, True, False, BAIXA),  # novo na distribuidora: baixa em qualquer categoria
    (50, False, True, False, BAIXA),
    (100, True, False, True, UNICO),  # sinal de fraude: pagamento único (decisão 4)
    (25, False, True, True, UNICO),
    (0, True, False, False, None),  # recusa: sem nível
    (0, False, False, True, None),
])
def test_o_nivel_de_cada_categoria(fracao, sem_alerta, novo, fraude, nivel):
    assert limite.nivel_na_fracao(fracao, sem_alerta, novo, fraude, POL) == nivel


def test_as_parcelas_e_o_multiplicador_de_cada_nivel():
    assert limite.parcelas_do_nivel(ALTA, POL) == (4, Decimal(2))
    assert limite.parcelas_do_nivel(MEDIA, POL) == (3, Decimal("1.5"))
    assert limite.parcelas_do_nivel(BAIXA, POL) == (2, Decimal(1))  # nunca abaixo de antes das parcelas
    assert limite.parcelas_do_nivel(UNICO, POL) == (1, Decimal(1))
    assert [limite.prazo_do_nivel(n, 45, POL) for n in (ALTA, MEDIA, BAIXA, UNICO)] == [120, 90, 60, 45]


# --- A parcela máxima e o teto ----------------------------------------------------------------

def test_parcela_maxima_base_a_uma_reposicao():
    """Giro rápido: uma reposição é menor que a margem do mês, e é ela que vale."""
    assert limite.parcela_maxima_na_fracao(Decimal(3000), Decimal(10000), 100, False, ALTA, POL) == Decimal(3000)


def test_parcela_maxima_base_b_a_margem_do_mes():
    """Giro de meio mês: a margem do mês (10.000 × 42,8%) é menor que uma reposição."""
    assert limite.parcela_maxima_na_fracao(Decimal(5000), Decimal(10000), 100, False, ALTA, POL) == Decimal(4280)
    assert limite.parcela_maxima_na_fracao(Decimal(5000), Decimal(10000), 75, False, MEDIA, POL) == Decimal(3210)
    assert limite.parcela_maxima_na_fracao(Decimal(5000), Decimal(10000), 75, True, MEDIA, POL) == Decimal(2568)


def test_parcela_maxima_piso_o_pagamento_de_antes_dividido():
    """Giro de 2 meses: a margem do mês (4.280) é menor que uma reposição (20.000) ÷ 4 parcelas."""
    assert limite.parcela_maxima_na_fracao(Decimal(20000), Decimal(10000), 100, False, ALTA, POL) == Decimal(5000)
    assert limite.parcela_maxima_na_fracao(Decimal(100), Decimal(40), 75, False, MEDIA, POL) == Decimal(25)  # 75 ÷ 3
    assert limite.parcela_maxima_na_fracao(Decimal(100), Decimal(70), 100, False, MEDIA, POL) == Decimal("33.34")


@pytest.mark.parametrize("fracao, nivel, teto, parcelas", [
    (100, ALTA, Decimal(10000), [Decimal(2500)] * 4),  # 5.000 × 2
    (75, MEDIA, Decimal(5625), [Decimal(1875)] * 3),  # 3.750 × 1,5
    (25, BAIXA, Decimal(1250), [Decimal(625)] * 2),  # 1.250 × 1, o mesmo de antes
    (100, UNICO, Decimal(5000), [Decimal(5000)]),  # 5.000 × 1, de uma vez, como antes
])
def test_o_exemplo_da_politica(fracao, nivel, teto, parcelas):
    maxima = limite.parcela_maxima_na_fracao(Decimal(5000), Decimal(10000), fracao, False, nivel, POL)
    assert limite.teto_do_nivel(Decimal(5000), maxima, fracao, False, nivel, POL) == teto
    assert [p["valor"] for p in limite.cronograma(teto, nivel, 45, POL)] == parcelas
    assert all(p["valor"] <= maxima for p in limite.cronograma(teto, nivel, 45, POL) if nivel != UNICO)


def test_giro_de_um_mes_a_margem_limita_o_ganho():
    """Ciclo de 1 mês: na alta, 4 × 4.280 = 17.120 fica abaixo de 10.000 × 2, mas acima do de antes."""
    maxima = limite.parcela_maxima_na_fracao(Decimal(10000), Decimal(10000), 100, False, ALTA, POL)
    assert limite.teto_do_nivel(Decimal(10000), maxima, 100, False, ALTA, POL) == Decimal(17120)


@pytest.mark.parametrize("fracao, nivel", [(100, ALTA), (75, MEDIA), (50, MEDIA), (25, BAIXA)])
def test_giro_lento_nunca_menos_que_antes_das_parcelas(fracao, nivel):
    """Ciclo de 2 meses: a margem do mês limitaria abaixo do de antes; o piso da parcela máxima segura."""
    maxima = limite.parcela_maxima_na_fracao(Decimal(20000), Decimal(10000), fracao, False, nivel, POL)
    teto = limite.teto_do_nivel(Decimal(20000), maxima, fracao, False, nivel, POL)
    antes = limite.teto_na_fracao(Decimal(20000), fracao, False, POL)
    assert teto >= antes
    assert all(p["valor"] <= maxima for p in limite.cronograma(teto, nivel, None, POL))


def test_no_pagamento_unico_a_parcela_maxima_nao_limita():
    maxima = limite.parcela_maxima_na_fracao(Decimal(20000), Decimal(10000), 100, False, UNICO, POL)
    assert limite.teto_do_nivel(Decimal(20000), maxima, 100, False, UNICO, POL) == Decimal(20000)  # 20.000 × 1


def test_na_recusa_o_teto_e_zero():
    assert limite.teto_do_nivel(Decimal(5000), Decimal(0), 0, False, None, POL) == 0


# --- O cronograma ---------------------------------------------------------------------------

@pytest.mark.parametrize("valor, nivel, esperado", [
    (Decimal(100), ALTA, ["25.00", "25.00", "25.00", "25.00"]),
    (Decimal(100), MEDIA, ["33.34", "33.33", "33.33"]),  # o centavo que sobra vai na primeira
    (Decimal("100.02"), ALTA, ["25.01", "25.01", "25.00", "25.00"]),
    (Decimal("0.01"), BAIXA, ["0.01", "0.00"]),
])
def test_cronograma_sempre_com_as_parcelas_do_nivel(valor, nivel, esperado):
    parcelas = limite.cronograma(valor, nivel, None, POL)
    assert [str(p["valor"]) for p in parcelas] == esperado
    assert sum(p["valor"] for p in parcelas) == valor
    assert [p["vencimento_dias"] for p in parcelas] == [30 * k for k in range(1, len(esperado) + 1)]
    assert [p["numero"] for p in parcelas] == list(range(1, len(esperado) + 1))


def test_pagamento_unico_vence_no_prazo_dado():
    assert limite.cronograma(Decimal(500), UNICO, 37, POL) == [{"numero": 1, "vencimento_dias": 37,
                                                               "valor": Decimal(500)}]


def test_a_oferta_no_pagamento_unico_fica_no_menor_entre_pedido_e_prazo_maximo():
    na = {"nivel_de_confianca": UNICO, "prazo_maximo": 45}
    assert limite.oferta(Decimal(500), na, 60, POL)["prazo_dias"] == 45
    assert limite.oferta(Decimal(500), na, 20, POL)["prazo_dias"] == 20
    em_parcelas = limite.oferta(Decimal(500), {"nivel_de_confianca": MEDIA, "prazo_maximo": 45}, 20, POL)
    assert em_parcelas["prazo_dias"] == 90 and em_parcelas["numero_de_parcelas"] == 3  # o pedido não limita


# --- Saldo, escada e momento, pela mesma conta do motor --------------------------------------------

def _resultados(fracao=100, sem_alerta=True, novo=False, ruim=False, saldo=0, escada=None):
    vp = {"saldo_devedor_mais_limite": Decimal(saldo)}
    if escada is not None:
        vp["escada"] = {"teto": Decimal(escada)}
    r = {id: Resultado(CALCULADA, False) for id in limite.SINAIS_DE_FRAUDE}
    r.update(valor_maximo=Resultado(CALCULADA, Decimal(5000)), compras_mensais=Resultado(CALCULADA, Decimal(10000)),
             valor_permitido=Resultado(CALCULADA, Decimal(0), detalhe=vp), categoria_da_nota=Resultado(CALCULADA, fracao),
             sem_alerta=Resultado(CALCULADA, sem_alerta), novo_na_distribuidora=Resultado(CALCULADA, novo),
             momento_ruim=Resultado(CALCULADA, ruim), prazo_maximo=Resultado(CALCULADA, 45))
    return r


def test_o_saldo_devedor_desconta_do_total():
    na = limite.permitido_na_fracao(_resultados(saldo=3000), 100, POL)
    assert (na["teto"], na["valor_permitido"]) == (Decimal(10000), Decimal(7000))  # decisão 7


def test_a_escada_continua_valendo():
    na = limite.permitido_na_fracao(_resultados(escada=6000), 100, POL)
    assert na["valor_permitido"] == Decimal(6000) and na["limitado_pela_escada"]


def test_o_momento_ruim_reduz_o_teto_e_a_parcela():
    na = limite.permitido_na_fracao(_resultados(ruim=True), 100, POL)
    assert (na["parcela_maxima"], na["teto"]) == (Decimal(3424), Decimal(8000))  # 4.280 × 0,8; 5.000 × 0,8 × 2


def test_subir_ou_descer_uma_categoria_muda_o_nivel():
    r = _resultados(fracao=75)
    assert [limite.permitido_na_fracao(r, f, POL)["nivel_de_confianca"] for f in (100, 75, 25, 0)] == \
        [ALTA, MEDIA, BAIXA, None]
    assert [limite.permitido_na_fracao(r, f, POL)["numero_de_parcelas"] for f in (100, 75, 25)] == [4, 3, 2]


@pytest.mark.parametrize("fracao, teto", [(75, Decimal(3750)), (50, Decimal(2500)), (25, Decimal(1250))])
def test_o_lojista_novo_fica_na_baixa_com_o_valor_de_antes(fracao, teto):
    na = limite.permitido_na_fracao(_resultados(novo=True, sem_alerta=False), fracao, POL)
    assert (na["nivel_de_confianca"], na["numero_de_parcelas"], na["teto"]) == (BAIXA, 2, teto)  # × 1


@pytest.mark.parametrize("fracao", [100, 75, 50, 25])
@pytest.mark.parametrize("sem_alerta, novo, fraude", [(True, False, False), (False, False, False),
                                                      (False, True, False), (False, False, True)])
def test_ninguem_recebe_menos_que_antes_das_parcelas(fracao, sem_alerta, novo, fraude):
    r = _resultados(sem_alerta=sem_alerta, novo=novo)
    r[limite.SINAIS_DE_FRAUDE[0]] = Resultado(CALCULADA, fraude)
    na = limite.permitido_na_fracao(r, fracao, POL)
    assert na["teto"] >= limite.teto_na_fracao(Decimal(5000), fracao, False, POL)


def test_sinal_de_fraude_fica_como_antes_das_parcelas():
    r = _resultados()
    r[limite.SINAIS_DE_FRAUDE[0]] = Resultado(CALCULADA, True)
    unico = limite.permitido_na_fracao(r, 100, POL)
    assert (unico["nivel_de_confianca"], unico["numero_de_parcelas"], unico["teto"]) == (UNICO, 1, Decimal(5000))


# --- A política: coerência e sincronia com a politica.md (C29) ---------------------------------------

def _parcelas(**trocas) -> dict:
    base = POL.parcelas.model_dump(mode="json")
    for caminho, valor in trocas.items():
        alvo = base
        *pais, ultimo = caminho.split("__")
        for p in pais:
            alvo = alvo[p]
        alvo[ultimo] = valor
    return base


@pytest.mark.parametrize("troca", [
    {"niveis__baixa__parcelas": 5},  # baixa com mais parcelas que a alta
    {"niveis__media__multiplicador_do_teto": 3},  # média acima da alta
    {"prazo_mais_longo_dias": 90},  # 4 × 30 passa de 90
    {"pagamento_unico__multiplicador_do_teto": "1.2"},  # fraude acima da baixa
    {"baixa_na_categoria_pct": 100},
    {"niveis__baixa__multiplicador_do_teto": "0.5"},  # menos que antes das parcelas
    {"pagamento_unico__multiplicador_do_teto": "0.5"},  # menos que antes das parcelas
])
def test_a_politica_recusa_parcelas_incoerentes(troca):
    modulo_politica.Parcelas.model_validate(_parcelas())
    with pytest.raises(ValidationError):
        modulo_politica.Parcelas.model_validate(_parcelas(**troca))


def _numero(d: Decimal) -> str:
    return str(d.normalize()).replace(".", ",")


def test_o_bloco_parcelas_bate_com_a_politica_md():
    texto = (RAIZ / "docs" / "politica.md").read_text(encoding="utf-8")
    p = POL.parcelas
    linhas = {
        "Parcelas: intervalo e prazo mais longo": f"{p.intervalo_dias} dias; {p.prazo_mais_longo_dias} dias",
        "Multiplicador do teto no pagamento único": f"{_numero(p.pagamento_unico.multiplicador_do_teto)}×",
    }
    for chave, nome in (("alta", "alta"), ("media", "média"), ("baixa", "baixa")):
        n = p.do_nivel(chave)
        linhas[f"Parcelas e multiplicador do teto: {nome}"] = f"{n.parcelas}; {_numero(n.multiplicador_do_teto)}×"
    for nome, valor in linhas.items():
        linha = next((l for l in texto.splitlines() if l.startswith(f"| {nome} |")), None)
        assert linha is not None, f"politica.md, seção 12, sem a linha {nome!r}"
        assert f"| {valor} |" in linha, f"{nome}: o YAML diz {valor!r}, a politica.md diz {linha!r}"
    # a tabela da seção 4b: parcelas e multiplicador de cada nível
    achadas = re.findall(r"^\| (Alta|Média|Baixa|Pagamento único) \| .*? \| (\d+)\b.*? \| ([\d,]+) \|$", texto, re.M)
    tabela = {nivel: (int(parcelas), multiplicador) for nivel, parcelas, multiplicador in achadas}
    assert tabela == {
        "Alta": (p.niveis.alta.parcelas, _numero(p.niveis.alta.multiplicador_do_teto)),
        "Média": (p.niveis.media.parcelas, _numero(p.niveis.media.multiplicador_do_teto)),
        "Baixa": (p.niveis.baixa.parcelas, _numero(p.niveis.baixa.multiplicador_do_teto)),
        "Pagamento único": (1, _numero(p.pagamento_unico.multiplicador_do_teto)),
    }


# --- A mensagem ao vendedor (D13): o valor e as parcelas, nunca o motivo nem o nível ---------------------

def _final(decisao, valor, nivel, prazo_unico=None, condicoes=()):
    parcelas = limite.cronograma(Decimal(valor), nivel, prazo_unico, POL)
    return {"decisao": decisao, "por": "motivo interno", "valor": Decimal(valor), "nivel_de_confianca": nivel,
            "parcelas": parcelas, "prazo_dias": parcelas[-1]["vencimento_dias"], "condicoes": list(condicoes)}


def test_mensagem_com_parcelas_iguais():
    from fluxo.parecer import mensagem_ao_vendedor
    assert mensagem_ao_vendedor(_final(limite.APROVAR, "900", MEDIA)) == (
        "Aprovado: R$ 900,00 em 3 parcelas mensais de R$ 300,00; a primeira vence em 30 dias e a última em 90 dias.")


def test_mensagem_com_centavos_diferentes():
    from fluxo.parecer import mensagem_ao_vendedor
    assert mensagem_ao_vendedor(_final(limite.PARTE, "100", MEDIA)) == (
        "Aprovado em parte: R$ 100,00 em 3 parcelas mensais (R$ 33,34, R$ 33,33 e R$ 33,33); "
        "a primeira vence em 30 dias e a última em 90 dias.")


def test_mensagem_da_baixa_uma_parcela_por_parte():
    from fluxo.parecer import mensagem_ao_vendedor
    texto = mensagem_ao_vendedor(_final(limite.CONDICAO, "625", BAIXA, condicoes=[limite.LIBERACAO_EM_PARTES]))
    assert texto == ("Aprovado com condição: R$ 625,00 em 2 parcelas mensais de R$ 312,50; a primeira vence em "
                     "30 dias e a última em 60 dias. Condição: liberação em partes: a primeira metade sai agora e é "
                     "paga em 30 dias; a segunda sai depois desse pagamento em dia e é paga em 60 dias.")


def test_mensagem_do_pagamento_unico_nao_diz_por_que():
    from fluxo.parecer import mensagem_ao_vendedor
    texto = mensagem_ao_vendedor(_final(limite.APROVAR, "500", UNICO, prazo_unico=45))
    assert texto == "Aprovado: R$ 500,00, prazo de 45 dias."
    for palavra in ("único", "fraude", "nível", "confiança", "motivo"):
        assert palavra not in texto
