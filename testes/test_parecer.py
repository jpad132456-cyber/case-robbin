"""O parecer, a limpeza, a mensagem ao vendedor e a marca de revisão (fase 7, sem rede).

O texto da IA varia; o que se testa é a parte do Python: a conferência dos
números, o que sai do texto na limpeza, o que o vendedor recebe (nunca o
motivo, D13) e quando a análise vai para a lista de revisão.
"""

from types import SimpleNamespace

import pytest

from fluxo import limpeza, parecer
from motor.limite import ANALISTA_, APROVAR, CONDICAO, PARTE, PEDIR, RECUSAR

# --- Os números da IA precisam estar na trilha ---------------------------------------------

TRILHA = "valor 12345.67; compra média 12300; em dia 75.5; pior atraso 45 dias; nota 62"


@pytest.mark.parametrize("texto", ["R$ 12.345,67", "12,3 mil", "75,5%", "76%", "45 dias", "nota 62", "12345.67"])
def test_numero_da_trilha_escrito_de_outro_jeito_passa(texto):
    assert parecer.fora_da_trilha(texto, parecer.permitidos(TRILHA)) == []


@pytest.mark.parametrize("texto, fora", [("R$ 99.000", ["99.000"]), ("atraso de 13 dias", ["13"]),
                                         ("nota 61", ["61"]), ("77%", ["77"])])
def test_numero_fora_da_trilha_e_pego(texto, fora):
    assert parecer.fora_da_trilha(texto, parecer.permitidos(TRILHA)) == fora


def test_contagens_pequenas_nao_sao_conferidas():
    assert parecer.fora_da_trilha("dois sinais, 3 categorias, 0 atrasos e 10 meses", set()) == []
    assert parecer.fora_da_trilha("11 meses", set()) == ["11"]


def test_arredonda_na_casa_em_que_foi_escrito():
    conhecidos = parecer.permitidos("0.8333")
    assert parecer.fora_da_trilha("0,83", conhecidos) == []
    assert parecer.fora_da_trilha("0,84", conhecidos) == ["0,84"]


# --- Limpeza (D17): só sai o trecho que existe ------------------------------------------------

def apontado(trecho, categoria="nome de pessoa"):
    return SimpleNamespace(trecho=trecho, categoria=categoria)


def test_limpar_tira_so_o_trecho_que_existe():
    texto, removidos = limpeza.limpar("um dois três quatro", [apontado("dois"), apontado("cinco")])
    assert texto == "um [trecho removido: nome de pessoa] três quatro"
    assert [(r["vezes"], r["motivo"]) for r in removidos] == [(1, "removido"), (0, "não encontrado no texto")]


def test_limpar_aceita_espaco_diferente_e_tira_todas_as_vezes():
    texto, removidos = limpeza.limpar("um dois\n três e dois três", [apontado("dois três", "idade")])
    assert texto == "um [trecho removido: idade] e [trecho removido: idade]" and removidos[0]["vezes"] == 2


def test_limpar_e_letra_por_letra_e_ignora_trecho_vazio():
    texto, removidos = limpeza.limpar("um dois", [apontado("Dois"), apontado("  ")])
    assert texto == "um dois"
    assert [r["motivo"] for r in removidos] == ["não encontrado no texto", "vazio"]


# --- Mensagem ao vendedor (D13): a decisão e o que ele precisa, nunca o motivo ----------------

def final(decisao, **mais):
    return {"decisao": decisao, "por": "motivo interno que não pode sair", **mais}


@pytest.mark.parametrize("f, esperado", [
    (final(APROVAR, valor="12345.6", prazo_dias=30), "Aprovado: R$ 12.345,60, prazo de 30 dias."),
    (final(PARTE, valor="1000", prazo_dias=28), "Aprovado em parte: R$ 1.000,00, prazo de 28 dias."),
    (final(RECUSAR), "Não aprovado."),
    (final(ANALISTA_), "Pedido em análise."),
])
def test_mensagem_ao_vendedor(f, esperado):
    assert parecer.mensagem_ao_vendedor(f) == esperado


def test_mensagem_com_condicao_e_com_dado_faltando():
    com = parecer.mensagem_ao_vendedor(final(CONDICAO, valor="500", prazo_dias=30,
                                             condicoes=["liberação em partes"]))
    assert com.startswith("Aprovado com condição: R$ 500,00") and "liberação em partes" in com
    assert parecer.mensagem_ao_vendedor(final(PEDIR), ["Qual o valor?"]) == "Para seguir, precisamos de: Qual o valor?"
    assert parecer.mensagem_ao_vendedor(final(APROVAR, valor="1", prazo_dias=1), em_espera=True) == "Pedido em análise."


def test_o_motivo_nunca_vai_ao_vendedor():
    for d in (APROVAR, PARTE, CONDICAO, PEDIR, RECUSAR, ANALISTA_):
        texto = parecer.mensagem_ao_vendedor(final(d, valor="1", prazo_dias=1, condicoes=[]))
        assert "motivo" not in texto


# --- Revisão: a IA diferente do motor ----------------------------------------------------------

PARTIDA = {"decisao": PARTE, "por": "nota e valor", "valor": "1000.00", "prazo_dias": 30, "condicoes": []}


def depois(**mudanca):
    return {**PARTIDA, "categoria_de_partida": 50, "categoria_pct": 50, "travas": [], **mudanca}


@pytest.mark.parametrize("f, comeca", [
    (depois(categoria_pct=75, valor="1500.00"), "categoria: 50% → 75%"),
    (depois(valor="800.00"), "valor: 1000.00 → 800.00"),
    (depois(decisao=CONDICAO, condicoes=["liberação em partes"]), "decisão:"),
    (depois(condicoes=["liberação em partes"]), "condição acrescentada: liberação em partes"),
    (depois(decisao=RECUSAR, categoria_pct=0), "categoria: 50% → 0%"),
    (depois(decisao=ANALISTA_), f"decisão: {PARTE} → {ANALISTA_}"),
    (depois(travas=[{"regra": "valor nunca acima do permitido", "a_ia_pediu": 1, "saiu": 0}]),
     "trava cortou a proposta da IA"),
])
def test_diferenca_do_motor_marca_para_revisao(f, comeca):
    mudou = parecer.diferencas(PARTIDA, f)
    assert any(m.startswith(comeca) for m in mudou), mudou
    marca = parecer.marca_de_revisao(PARTIDA, f, None)
    assert marca["marcada"] and marca["motivos"] == ["IA diferente do motor"]
    assert marca["antes"]["decisao"] == PARTE and marca["depois"]["decisao"] == f["decisao"]


def test_decisao_igual_ao_motor_nao_e_marcada():
    marca = parecer.marca_de_revisao(PARTIDA, depois(valor="1000"), {"pontos": []})
    assert not marca["marcada"] and marca["o_que_mudou"] == []


def ponto(tipo="incoerência", muda=True):
    return {"tipo": tipo, "trecho": "x", "problema": "y", "sugestao": "z", "pode_mudar_a_decisao": muda}


def test_o_juiz_marca_mesmo_com_a_decisao_igual():
    marca = parecer.marca_de_revisao(PARTIDA, depois(), {"pontos": [ponto()]})
    assert marca["marcada"] and marca["motivos"] == ["juiz"] and marca["pontos_do_juiz"] == [ponto()]


def test_ponto_do_juiz_que_nao_muda_a_decisao_fica_gravado_sem_marcar():
    marca = parecer.marca_de_revisao(PARTIDA, depois(), {"pontos": [ponto(muda=False), ponto("termo fora da semântica",
                                                                                           muda=False)]})
    assert not marca["marcada"] and len(marca["pontos_do_juiz"]) == 2


@pytest.mark.parametrize("tipo", ["atributo proibido", "limpeza falhou"])
def test_ponto_da_d17_marca_sempre(tipo):
    marca = parecer.marca_de_revisao(PARTIDA, depois(), {"pontos": [ponto(tipo, muda=False)]})
    assert marca["marcada"] and marca["motivos"] == ["juiz"]


def test_o_parecer_sem_agentes_e_so_do_python():
    p = parecer.montar(depois(decisao=RECUSAR, por="regra dura", valor=None), PARTIDA, 40, {}, None, [], [], {})
    assert p["agentes"] == {} and p["decisor"] is None and p["motivo_de_nao_estar_pre_aprovado"] is None
    assert parecer.em_texto(p).startswith(f"**Decisão:** {RECUSAR} (regra dura)")


def test_o_trecho_tirado_pela_limpeza_nao_vai_ao_parecer():
    """D17: o trecho tirado tem o atributo proibido; ele fica só na trilha (o parecer leva a categoria)."""
    _, removidos = limpeza.limpar("um dois", [apontado("dois")])
    p = parecer.montar(depois(), PARTIDA, 40, {}, None, removidos, [], {})
    assert p["limpeza"] == [{"categoria": "nome de pessoa", "vezes": 1, "motivo": "removido"}]
    assert "dois" not in str(p)


def test_limpar_tira_o_trecho_maior_primeiro():
    """Com "dois" e "um dois" apontados, sai "um dois" inteiro (e não fica o "um" para trás)."""
    texto, removidos = limpeza.limpar("um dois três", [apontado("dois"), apontado("um dois")])
    assert texto == "[trecho removido: nome de pessoa] três"
    assert [(r["trecho"], r["motivo"]) for r in removidos] == [("dois", "já saiu junto com um trecho maior"),
                                                               ("um dois", "removido")]
