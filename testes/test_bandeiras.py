"""As bandeiras: o que a nota não viu, a resposta obrigatória do Decisor e a marca de revisão (fase 7, sem rede)."""

from fluxo import bandeiras, parecer
from motor import semantica
from motor.limite import APROVAR, CONDICAO, SINAIS_DE_FRAUDE
from motor.metricas import CALCULADA, Resultado

SEM = {m.id: m for m in semantica.carregar().metricas}


def _resultados(**valores):
    """Tudo desligado, menos o que o teste liga."""
    ids = (*SINAIS_DE_FRAUDE, *bandeiras.SINAIS_A_IA_CONTRA, *bandeiras.SINAIS_A_IA_A_FAVOR,
           "nota_baixa_por_falta_de_historico")
    r = {id: Resultado(CALCULADA, False) for id in ids}
    r["tipo_de_compra"] = Resultado(CALCULADA, "recorrente")
    r.update({id: Resultado(CALCULADA, v) for id, v in valores.items()})
    return r


def test_todo_sinal_a_ia_da_semantica_tem_lado():
    """Um sinal à IA novo na semântica precisa entrar numa das listas (senão nunca vira bandeira)."""
    sinais = {m.id for m in SEM.values() if m.definicao.startswith("Sinal à IA")}
    assert sinais == set(bandeiras.SINAIS_A_IA_CONTRA) | set(bandeiras.SINAIS_A_IA_A_FAVOR)


def test_sem_nada_fora_da_nota_nao_ha_bandeira():
    assert bandeiras.listar(_resultados(), SEM) == []


def test_cada_bandeira_com_o_seu_lado():
    r = _resultados(empresa_anterior_fechada_devendo=True, folga_de_pagamento=True, experiencia_no_setor=True,
                    nota_baixa_por_falta_de_historico=True, tipo_de_compra="extraordinária")
    lados = [(b["id"], b["lado"], b["tipo"]) for b in bandeiras.listar(r, SEM)]
    assert lados == [("empresa_anterior_fechada_devendo", "contra", "sinal de fraude"),
                     ("folga_de_pagamento", "contra", "sinal à IA"),
                     ("experiencia_no_setor", "a favor", "sinal à IA"),
                     ("nota_baixa_por_falta_de_historico", "a favor", "marca da nota (D16b)"),
                     ("tipo_de_compra", "depende", "tipo de compra")]
    assert bandeiras.ids_contra(r) == {"empresa_anterior_fechada_devendo", "folga_de_pagamento"}


BANDEIRAS = [{"id": "empresa_anterior_fechada_devendo"}, {"id": "lojista_ligado_a_inadimplente"}]


def resposta(id, veredito="pesa", motivo="porque sim", outra=None):
    return {"id": id, "veredito": veredito, "mesmo_fato_que": outra, "motivo": motivo}


def test_toda_bandeira_precisa_de_resposta_com_motivo():
    assert bandeiras.sem_resposta(BANDEIRAS, [resposta("empresa_anterior_fechada_devendo")]) == [
        "lojista_ligado_a_inadimplente"]
    assert bandeiras.sem_resposta(BANDEIRAS, [resposta(b["id"], motivo=" ") for b in BANDEIRAS]) == [
        "empresa_anterior_fechada_devendo", "lojista_ligado_a_inadimplente"]
    assert bandeiras.sem_resposta(BANDEIRAS, [resposta(b["id"]) for b in BANDEIRAS]) == []
    assert bandeiras.sem_resposta([], []) == []


def test_mesmo_fato_precisa_apontar_outra_bandeira_da_lista():
    certo = [resposta("empresa_anterior_fechada_devendo"),
             resposta("lojista_ligado_a_inadimplente", "mesmo fato", outra="empresa_anterior_fechada_devendo")]
    assert bandeiras.sem_resposta(BANDEIRAS, certo) == []
    errado = [resposta("empresa_anterior_fechada_devendo"),
              resposta("lojista_ligado_a_inadimplente", "mesmo fato", outra="cpf_dos_socios")]
    assert bandeiras.sem_resposta(BANDEIRAS, errado) == ["lojista_ligado_a_inadimplente"]
    a_si_mesma = [resposta("empresa_anterior_fechada_devendo", "mesmo fato", outra="empresa_anterior_fechada_devendo"),
                  resposta("lojista_ligado_a_inadimplente")]
    assert bandeiras.sem_resposta(BANDEIRAS, a_si_mesma) == ["empresa_anterior_fechada_devendo"]


# --- Revisão: sinal contra e decisão igual à do motor -------------------------------------------

PARTIDA = {"decisao": CONDICAO, "por": "nota e valor", "valor": "491.38", "prazo_dias": 29,
           "condicoes": ["liberação em partes"]}
IGUAL = {**PARTIDA, "categoria_de_partida": 50, "categoria_pct": 50, "travas": []}


def _com(lado, veredito="descartada"):
    return [{"id": "x", "nome": "x", "lado": lado, "tipo": "t", "veredito": veredito, "mesmo_fato_que": None,
             "motivo": "m"}]


def test_sinal_contra_com_decisao_igual_ao_motor_e_marcado():
    marca = parecer.marca_de_revisao(PARTIDA, IGUAL, None, _com("contra"))
    assert marca["marcada"] and marca["motivos"] == [parecer.SINAL_CONTRA_MANTIDO]
    assert marca["sinais_contra"] == [{"id": "x", "veredito": "descartada", "mesmo_fato_que": None, "motivo": "m"}]


def test_so_bandeira_a_favor_nao_marca():
    assert not parecer.marca_de_revisao(PARTIDA, IGUAL, None, _com("a favor"))["marcada"]
    assert not parecer.marca_de_revisao(PARTIDA, IGUAL, None, _com("depende"))["marcada"]


def test_sinal_contra_com_decisao_mudada_marca_so_pela_mudanca():
    mudou = {**IGUAL, "decisao": APROVAR, "categoria_pct": 75, "condicoes": []}
    marca = parecer.marca_de_revisao(PARTIDA, mudou, None, _com("contra", "pesa"))
    assert marca["motivos"] == ["IA diferente do motor"]


def test_o_parecer_mostra_cada_bandeira_com_a_resposta():
    p = parecer.montar(IGUAL, PARTIDA, 56, {}, None, [], [], {}, bandeiras=_com("contra"))
    assert p["bandeiras"][0]["veredito"] == "descartada"
    assert "- **bandeira** x (contra): descartada. m" in parecer.em_texto(p)
