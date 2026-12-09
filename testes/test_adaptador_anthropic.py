"""Tradução do adaptador da Anthropic, sem rede.

Monta à mão os erros e as mensagens do SDK e confere que o adaptador os
traduz para as categorias comuns da porta (plano, 5.10, item 3). É o único
teste, fora de ia/adaptadores/, que importa o SDK: ele testa o adaptador,
não o núcleo (ver test_ia.py).
"""

import anthropic
import httpx2
import pytest
from anthropic.types import Message

from ia.adaptadores.provedor_anthropic import conferir_parada, ler_mensagem, traduzir_erro
from ia.tipos import Categoria, ErroProvedor

PEDIDO_HTTP = httpx2.Request("POST", "https://api.anthropic.com/v1/messages")


def erro_http(classe, status):
    resposta = httpx2.Response(status, request=PEDIDO_HTTP, headers={"request-id": "req_teste"})
    return classe("mensagem", response=resposta, body=None)


@pytest.mark.parametrize("erro, categoria", [
    (erro_http(anthropic.BadRequestError, 400), Categoria.parar),
    (erro_http(anthropic.AuthenticationError, 401), Categoria.trocar),
    (erro_http(anthropic.PaymentRequiredError, 402), Categoria.trocar),
    (erro_http(anthropic.PermissionDeniedError, 403), Categoria.trocar),
    (erro_http(anthropic.NotFoundError, 404), Categoria.trocar),
    (erro_http(anthropic.RateLimitError, 429), Categoria.trocar),
    (erro_http(anthropic.InternalServerError, 500), Categoria.trocar),
    (erro_http(anthropic.OverloadedError, 529), Categoria.trocar),
    (anthropic.APITimeoutError(request=PEDIDO_HTTP), Categoria.trocar),
    (anthropic.APIConnectionError(request=PEDIDO_HTTP), Categoria.trocar),
])
def test_erros_do_sdk_caem_na_categoria_certa(erro, categoria):
    traduzido = traduzir_erro(erro)
    assert traduzido.categoria == categoria


def test_falta_de_credito_troca_em_vez_de_parar():
    # A API devolve 400 também para falta de crédito; isso é cobrança, não pedido errado.
    resposta = httpx2.Response(400, request=PEDIDO_HTTP)
    erro = anthropic.BadRequestError(
        "Your credit balance is too low to access the Anthropic API.", response=resposta, body=None)
    assert traduzir_erro(erro).categoria == Categoria.trocar


def test_tempo_esgotado_e_dito_como_tal():
    assert "tempo esgotado" in traduzir_erro(anthropic.APITimeoutError(request=PEDIDO_HTTP)).mensagem


def mensagem(stop_reason, stop_details=None, texto='{"a": 1}'):
    return Message.model_validate({
        "id": "msg_teste", "type": "message", "role": "assistant", "model": "claude-haiku-5-5",
        "content": [{"type": "text", "text": texto}],
        "stop_reason": stop_reason, "stop_sequence": None, "stop_details": stop_details,
        "usage": {"input_tokens": 10, "output_tokens": 5},
    })


ENVIADOS = {"esforco": "low", "max_tokens": 100}


def test_resposta_normal_passa():
    bruta = conferir_parada(ler_mensagem(mensagem("end_turn"), "req_x", 0, ENVIADOS))
    assert bruta.texto == '{"a": 1}' and bruta.tokens_entrada == 10 and bruta.id_requisicao == "req_x"


def test_recusa_vira_recusa_com_categoria_e_uso():
    detalhes = {"type": "refusal", "category": "cyber", "explanation": None}
    with pytest.raises(ErroProvedor) as erro:
        conferir_parada(ler_mensagem(mensagem("refusal", detalhes, texto=""), "req_x", 0, ENVIADOS))
    assert erro.value.categoria == Categoria.recusa
    assert erro.value.bruta.recusa_categoria == "cyber"
    assert erro.value.bruta.tokens_saida == 5  # recusa é cobrada: o uso vai para o orçamento


def test_corte_vira_cortado():
    with pytest.raises(ErroProvedor) as erro:
        conferir_parada(ler_mensagem(mensagem("max_tokens", texto='{"a": '), "req_x", 0, ENVIADOS))
    assert erro.value.categoria == Categoria.cortado


def test_temperatura_e_registrada_como_nao_enviada():
    bruta = ler_mensagem(mensagem("end_turn"), "req_x", 0, ENVIADOS)
    assert "não enviada" in bruta.parametros_efetivos["temperatura"]
