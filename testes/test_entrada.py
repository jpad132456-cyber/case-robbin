"""Porta da fase 4, porta A (D26): a conversa vira campos só com trecho conferido.

Sem rede e sem conversa de negócio: os textos são neutros ('um dois três').
A IA é um roteiro de mentira; o que se testa é a conferência do Python, a
rodada de perguntas e o que acontece quando o revisor não confirma.
"""

import json

import pytest

from ia import configuracao
from ia.porta import Porta, SemIA
from ia.tipos import NAO_INFORMADO, Adaptador, Categoria, ErroProvedor, RespostaBruta
from motor import contrato as modulo_contrato
from preenchimento import conferir_entrada as conferir
from carga import ouro_local
from preenchimento.entrada import (ESPERA_DESLIGADA, PRODUTOS, CopiaDeOutraVersao, PedidoDoOuro, campos_a_ler,
                                   conferir_versao, ler_conversa, ler_do_ouro, perguntas_para, quem_responde,
                                   responder_no_terminal)

HAIKU, SONNET = "claude-haiku-5-5", "claude-sonnet-5-5"
CONVERSA = "um dois três"


@pytest.fixture(scope="module")
def contrato():
    return modulo_contrato.carregar()


def leitura(campos=(), produtos=(), encontrados=False):
    from agentes.entrada import LeituraDaConversa
    return LeituraDaConversa.model_validate({"campos": list(campos), "produtos": list(produtos),
                                             "produtos_encontrados": encontrados, "afirmacoes": []})


def campo(nome, valor, trecho, encontrado=True):
    return {"campo": nome, "encontrado": encontrado, "valor": valor, "trecho": trecho}


def test_os_campos_da_conversa_sao_os_decididos(contrato):
    assert conferir.campos_da_conversa(contrato) == [
        "dependencia.denominador", "pedidos.valor", "pedidos.prazo_dias"]
    assert {n for n, c in contrato.colunas().items() if c.da_conversa} == {
        "dependencia.denominador", "pedidos.valor", "pedidos.prazo_dias",
        "pedido_produtos.categoria", "pedido_produtos.valor"}


def test_portao_trecho_que_nao_esta_na_conversa_e_recusado(contrato):
    conferidos = conferir.conferir(leitura([campo("pedidos.valor", 5, "abc")]), CONVERSA,
                                   ["pedidos.valor"], False, contrato)
    assert not conferidos[0].aceito and "não está na conversa" in conferidos[0].motivo
    conferidos = conferir.conferir(leitura([campo("pedidos.valor", 5, "dois")]), CONVERSA,
                                   ["pedidos.valor"], False, contrato)
    assert conferidos[0].aceito and str(conferidos[0].valores["valor"]) == "5.0"


def test_trecho_com_espacos_diferentes_ainda_confere():
    assert conferir.trecho_existe("dois\n  três", CONVERSA)
    assert not conferir.trecho_existe("", CONVERSA) and not conferir.trecho_existe(None, CONVERSA)
    assert not conferir.trecho_existe("Dois", CONVERSA)  # letra por letra


@pytest.mark.parametrize("nome,valor", [
    ("pedidos.prazo_dias", 2.5),  # inteiro com fração
    ("pedidos.prazo_dias", 0),
    ("pedidos.valor", -1),
    ("pedidos.valor", None),
])
def test_tipo_errado_e_recusado(contrato, nome, valor):
    conferidos = conferir.conferir(leitura([campo(nome, valor, "dois")]), CONVERSA, [nome], False, contrato)
    assert not conferidos[0].aceito and "valor recusado" in conferidos[0].motivo


def test_trecho_longo_demais_e_recusado(contrato):
    longa = "x" * 400
    conferidos = conferir.conferir(leitura([campo("pedidos.valor", 5, longa)]), longa, ["pedidos.valor"],
                                   False, contrato)
    assert not conferidos[0].aceito and "caracteres" in conferidos[0].motivo


def test_produto_com_categoria_fora_da_lista_e_recusado(contrato):
    produtos = [{"categoria": "fora_da_lista", "valor": 5, "trecho": "dois"},
                {"categoria": "rodas", "valor": 5, "trecho": "três"}]
    conferidos = conferir.conferir(leitura(produtos=produtos, encontrados=True), CONVERSA, [], True, contrato)
    assert [c.aceito for c in conferidos] == [False, True]


def test_a_camada_nao_mexe_no_que_veio_da_base(contrato):
    """Campo que não foi pedido (a base já tem) é ignorado, mesmo que a IA o traga."""
    conferidos = conferir.conferir(leitura([campo("pedidos.valor", 5, "dois")]), CONVERSA,
                                   ["pedidos.prazo_dias"], False, contrato)
    assert [c.id for c in conferidos] == ["pedidos.prazo_dias"] and not conferidos[0].aceito


def test_campo_recusado_vira_a_pergunta_fixa_do_contrato(contrato):
    colunas = contrato.colunas()
    assert perguntas_para(["pedidos.valor"], contrato) == [colunas["pedidos.valor"].pergunta_ao_vendedor]
    assert perguntas_para([PRODUTOS], contrato) == [
        colunas["pedido_produtos.categoria"].pergunta_ao_vendedor,
        colunas["pedido_produtos.valor"].pergunta_ao_vendedor]


# --- O fluxo, com um provedor de mentira -----------------------------------------

def bruta(texto):
    return RespostaBruta(texto=texto, modelo_efetivo="de-mentira", stop_reason="end_turn", id_requisicao="r",
                         versao_api=NAO_INFORMADO, tokens_entrada=100, tokens_saida=20,
                         tokens_raciocinio=NAO_INFORMADO, tokens_cache_leitura=0, tokens_cache_escrita=0,
                         tentativas_sdk_usadas=0, parametros_enviados={}, parametros_efetivos={})


class Roteiro(Adaptador):
    nome = "roteiro"

    def __init__(self, reacoes):
        self.reacoes = {m: list(r) for m, r in reacoes.items()}
        self.entradas: list[tuple[str, str]] = []

    def gerar(self, pedido):
        self.entradas.append((pedido.modelo, pedido.entrada))
        reacao = self.reacoes[pedido.modelo].pop(0)
        if isinstance(reacao, ErroProvedor):
            raise reacao
        return bruta(json.dumps(reacao))


def porta_de_teste(tmp_path, reacoes):
    catalogo = configuracao.ler_yaml(configuracao.CATALOGO)
    amb = configuracao.ler_yaml(configuracao.PASTA_AMBIENTES / "dev.yml")
    amb["caminhos"] = {"telemetria": str(tmp_path / "telemetria.jsonl"),
                       "orcamento": str(tmp_path / "orcamento.jsonl")}
    roteiro = Roteiro(reacoes)
    return Porta("dev", adaptadores={"anthropic": roteiro}, configuracao=configuracao.montar(catalogo, amb)), roteiro


def veredito(id_, confere=True):
    return {"id": id_, "confere": confere, "motivo": "x"}


def test_uma_rodada_de_perguntas_completa_o_que_faltou(tmp_path, contrato):
    rodada1 = {"campos": [campo("pedidos.valor", 5, "dois"), campo("pedidos.prazo_dias", None, None, False)],
               "produtos": [], "produtos_encontrados": False, "afirmacoes": []}
    rodada2 = {"campos": [campo("pedidos.prazo_dias", 4, "quatro")], "produtos": [], "produtos_encontrados": False, "afirmacoes": []}
    reacoes = {HAIKU: [rodada1, rodada2],
               SONNET: [{"vereditos": [veredito("pedidos.valor")]},
                        {"vereditos": [veredito("pedidos.prazo_dias")]}]}
    porta, roteiro = porta_de_teste(tmp_path, reacoes)
    feitas = []

    def responder(perguntas):
        feitas.extend(perguntas)
        return ["quatro"]

    final = ler_conversa(porta, CONVERSA, ["pedidos.valor", "pedidos.prazo_dias"], False, "teste",
                         contrato=contrato, responder=responder)
    assert feitas == [contrato.colunas()["pedidos.prazo_dias"].pergunta_ao_vendedor]
    assert final.faltando == [] and [d.id for d in final.declarados] == ["pedidos.valor", "pedidos.prazo_dias"]
    assert all(d.fonte == "declarado pelo vendedor" for d in final.declarados)
    assert final.declarados[1].rodada == 2 and "[resposta do vendedor] quatro" in final.conversa
    # na segunda rodada, a entrada só recebe o campo que faltava
    segunda = [e for m, e in roteiro.entradas if m == HAIKU][1]
    assert "pedidos.prazo_dias" in segunda and "pedidos.valor" not in segunda


def test_revisor_que_nao_confirma_vira_pergunta_e_depois_falta_dado(tmp_path, contrato):
    rodada = {"campos": [campo("pedidos.valor", 5, "dois")], "produtos": [], "produtos_encontrados": False, "afirmacoes": []}
    reacoes = {HAIKU: [rodada, rodada], SONNET: [{"vereditos": [veredito("pedidos.valor", False)]},
                                                 {"vereditos": [veredito("pedidos.valor", False)]}]}
    porta, _ = porta_de_teste(tmp_path, reacoes)
    final = ler_conversa(porta, CONVERSA, ["pedidos.valor"], False, "teste", contrato=contrato,
                         responder=lambda perguntas: ["dois"])
    assert final.declarados == [] and final.faltando == ["pedidos.valor"]
    assert final.perguntas == [contrato.colunas()["pedidos.valor"].pergunta_ao_vendedor]
    assert "o revisor não confirmou" in final.trilha[0]["campos"][0]["motivo"]


def test_revisor_e_de_outro_modelo(tmp_path, contrato):
    rodada = {"campos": [campo("pedidos.valor", 5, "dois")], "produtos": [], "produtos_encontrados": False, "afirmacoes": []}
    porta, roteiro = porta_de_teste(tmp_path, {HAIKU: [rodada], SONNET: [{"vereditos": [veredito("pedidos.valor")]}]})
    final = ler_conversa(porta, CONVERSA, ["pedidos.valor"], False, "teste", contrato=contrato)
    assert [m for m, _ in roteiro.entradas] == [HAIKU, SONNET]
    assert final.declarados[0].modelo_da_entrada != final.declarados[0].modelo_do_revisor


def test_sem_quem_responda_o_que_falta_volta_como_falta_dado(tmp_path, contrato):
    rodada = {"campos": [], "produtos": [], "produtos_encontrados": False, "afirmacoes": []}
    porta, roteiro = porta_de_teste(tmp_path, {HAIKU: [rodada], SONNET: []})
    final = ler_conversa(porta, CONVERSA, ["pedidos.valor"], True, "teste", contrato=contrato)
    assert final.faltando == ["pedidos.valor", PRODUTOS] and len(final.perguntas) == 3
    assert [m for m, _ in roteiro.entradas] == [HAIKU]  # nada aceito: o revisor nem é chamado
    assert final.trilha[-1] == {"perguntas_ao_vendedor": final.perguntas, "respondidas": False,
                                "motivo": ESPERA_DESLIGADA}


def test_espera_pelo_vendedor_esta_desligada_nos_tres_ambientes():
    """D3 revista: ninguém responde como vendedor a cada pedido. Se a espera for
    religada de propósito (14400 = 4 horas), mude este teste junto."""
    for amb in configuracao.AMBIENTES:
        dados = configuracao.ler_yaml(configuracao.PASTA_AMBIENTES / f"{amb}.yml")
        assert dados["limites"]["espera_pelo_vendedor_s"] == 0, amb


def test_com_a_espera_desligada_ninguem_responde_a_menos_que_se_peca(tmp_path):
    porta, _ = porta_de_teste(tmp_path, {})
    assert quem_responde(porta) is None
    assert quem_responde(porta, a_mao=True) is responder_no_terminal
    limites = porta.config.ambiente.limites.model_copy(update={"espera_pelo_vendedor_s": 14400})
    porta.config.ambiente = porta.config.ambiente.model_copy(update={"limites": limites})
    assert quem_responde(porta) is responder_no_terminal


def test_sem_ia_o_pedido_espera(tmp_path, contrato):
    fora = ErroProvedor(Categoria.trocar, "fora do ar")
    porta, _ = porta_de_teste(tmp_path, {HAIKU: [fora, fora], SONNET: [fora, fora]})
    with pytest.raises(SemIA):
        ler_conversa(porta, CONVERSA, ["pedidos.valor"], False, "teste", contrato=contrato)


def test_campo_que_a_conversa_nao_preenche_e_recusado(tmp_path, contrato):
    porta, _ = porta_de_teste(tmp_path, {HAIKU: [], SONNET: []})
    with pytest.raises(ValueError, match="não preenche"):
        ler_conversa(porta, CONVERSA, ["lojistas.tipo"], False, "teste", contrato=contrato)


# ---------------------------------------------------------------- o pedido vem da cópia local do ouro

CONTROLE = [("_arquivo", "STRING"), ("_parte", "INT"), ("_linha", "INT")]


def copia(tmp_path, produtos=True):
    """Uma cópia do ouro neutra: um pedido sem valor, com conversa em duas linhas e dependência vazia."""
    arquivo = tmp_path / "ouro.sqlite"
    ouro_local.gravar(arquivo, {
        "pedidos": ([("pedido_id", "STRING"), ("lojista_id", "STRING"), ("valor", "DECIMAL(18,2)"),
                     ("prazo_dias", "BIGINT")] + CONTROLE, [["p", "a", None, "30", "x.csv", "1", "2"]]),
        "conversas": ([("lojista_id", "STRING"), ("pedido_id", "STRING"), ("texto", "STRING")] + CONTROLE,
                      [["a", "p", "dois", "c.csv", "1", "3"], ["a", "p", CONVERSA, "c.csv", "1", "2"]]),
        "dependencia": ([("lojista_id", "STRING"), ("pedido_id", "STRING"), ("denominador", "DECIMAL(18,2)")]
                        + CONTROLE, [["a", "p", None, "d.csv", "1", "2"]]),
        PRODUTOS: ([("lojista_id", "STRING"), ("pedido_id", "STRING")] + CONTROLE,
                   [["a", "p", "e.csv", "1", "2"]] if produtos else []),
    }, {})
    return arquivo


def test_o_pedido_vem_da_copia_do_ouro(tmp_path):
    lido = ler_do_ouro("dev", "p", copia(tmp_path))
    assert lido.pedido["prazo_dias"] == 30 and lido.pedido["valor"] is None
    assert lido.conversa == CONVERSA  # a primeira linha da base, na ordem do arquivo
    assert lido.tem_produtos
    assert ler_do_ouro("dev", "outro", copia(tmp_path)) is None


def test_a_conversa_preenche_so_o_que_a_copia_deixou_vazio(tmp_path):
    assert campos_a_ler(ler_do_ouro("dev", "p", copia(tmp_path))) == (
        ["pedidos.valor", "dependencia.denominador"], False)
    assert campos_a_ler(ler_do_ouro("dev", "p", copia(tmp_path, produtos=False)))[1] is True
    completo = PedidoDoOuro({"valor": 1, "prazo_dias": 2}, "", [{"denominador": 3}], True)
    assert campos_a_ler(completo) == ([], False)


@pytest.mark.parametrize("controle, trecho", [
    ({}, "ainda não há cópia"),
    ({"impressao_da_base_no_bronze": "outra", "impressao_do_de_para": "d"}, "da base outra"),
    ({"impressao_da_base_no_bronze": "b", "impressao_do_de_para": "outro"}, "do de-para outro"),
])
def test_copia_de_outra_versao_nao_e_lida(controle, trecho):
    with pytest.raises(CopiaDeOutraVersao, match=trecho):
        conferir_versao(controle, "b", "d")
    conferir_versao({"impressao_da_base_no_bronze": "b", "impressao_do_de_para": "d"}, "b", "d")
