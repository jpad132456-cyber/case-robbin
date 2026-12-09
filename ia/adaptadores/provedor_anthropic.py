"""Adaptador da Anthropic: traduz o contrato da porta para a API do Claude.

É o único arquivo do projeto que importa o SDK `anthropic` (um teste confere).
O nome não é `anthropic.py` para não se confundir com o próprio pacote.

O que ele faz:
- cria o cliente sem chave no código: o SDK acha sozinho o login feito com
  `ant auth login` (ou, se existir, a variável ANTHROPIC_API_KEY);
- pede saída estruturada (`output_config.format`, JSON Schema) e o esforço;
- não envia temperatura (C8) nem `thinking`: nos modelos atuais o raciocínio
  adaptativo já é o padrão, e a versão da API do SDK 2.x recusa temperatura;
- com o cache de prompt ligado (C2b), marca só a parte fixa (`system`);
- lê o motivo da parada: recusa e corte viram ErroProvedor com categoria
  própria, levando o uso (são cobrados);
- traduz os erros do SDK para as categorias comuns da porta;
- deixa as novas tentativas por limite por minuto e sobrecarga com o próprio
  SDK (`max_retries`), que respeita o tempo de espera que a Anthropic indica.
"""

import anthropic
from anthropic._constants import ANTHROPIC_API_VERSION

from ia.tipos import NAO_INFORMADO, Adaptador, Categoria, ErroProvedor, Pedido, RespostaBruta

ESFORCO = {
    "baixo": "low",
    "medio": "medium",
    "alto": "high",
    "muito_alto": "xhigh",
    "maximo": "max",
}


def eh_falta_de_credito(erro: "anthropic.BadRequestError") -> bool:
    """O 400 de falta de crédito só se distingue pelo texto da mensagem."""
    return "credit balance" in (erro.message or "").lower()


def traduzir_erro(erro: Exception) -> ErroProvedor:
    """Erro do SDK → categoria comum. A ordem importa: do mais específico ao geral."""
    id_requisicao = getattr(erro, "request_id", None) or NAO_INFORMADO
    if isinstance(erro, anthropic.APITimeoutError):  # antes de APIConnectionError, que é a classe-mãe
        return ErroProvedor(Categoria.trocar, "tempo esgotado", id_requisicao=id_requisicao)
    if isinstance(erro, anthropic.APIConnectionError):
        return ErroProvedor(Categoria.trocar, "sem conexão com o provedor", id_requisicao=id_requisicao)
    if isinstance(erro, anthropic.BadRequestError) and eh_falta_de_credito(erro):
        # A Anthropic avisa a falta de crédito com um 400, o mesmo código de pedido
        # inválido. Cobrança é motivo de troca (plano, 5.6): outro provedor pode ter saldo.
        return ErroProvedor(Categoria.trocar, "sem crédito na conta do provedor", id_requisicao=id_requisicao)
    if isinstance(erro, anthropic.BadRequestError):
        return ErroProvedor(Categoria.parar, f"pedido inválido (400): {erro.message}", id_requisicao=id_requisicao)
    if isinstance(erro, anthropic.APIStatusError):
        # 401, 402, 403, 404, 429 (depois das tentativas do SDK), 5xx, 529 e o resto:
        # este modelo não responde agora; o próximo da rota pode responder.
        return ErroProvedor(Categoria.trocar, f"erro {erro.status_code}: {erro.message}",
                            id_requisicao=id_requisicao)
    if isinstance(erro, anthropic.CredentialsError):
        return ErroProvedor(Categoria.trocar, "sem login: rode `ant auth login`")
    return ErroProvedor(Categoria.trocar, f"erro do SDK: {type(erro).__name__}")


def ler_mensagem(mensagem, id_requisicao: str, tentativas_sdk_usadas, enviados: dict) -> RespostaBruta:
    """Uma Message do SDK → RespostaBruta, sem decidir se deu certo."""
    uso = mensagem.usage
    detalhes = getattr(uso, "output_tokens_details", None)
    texto = "".join(bloco.text for bloco in mensagem.content if bloco.type == "text")
    recusa = None
    if mensagem.stop_reason == "refusal":
        detalhe = getattr(mensagem, "stop_details", None)
        recusa = (detalhe.category if detalhe and detalhe.category else "sem categoria")
    return RespostaBruta(
        texto=texto,
        modelo_efetivo=mensagem.model,
        stop_reason=mensagem.stop_reason or NAO_INFORMADO,
        id_requisicao=id_requisicao or NAO_INFORMADO,
        versao_api=ANTHROPIC_API_VERSION,
        tokens_entrada=uso.input_tokens,
        tokens_saida=uso.output_tokens,
        tokens_raciocinio=detalhes.thinking_tokens if detalhes else NAO_INFORMADO,
        tokens_cache_leitura=uso.cache_read_input_tokens or 0,
        tokens_cache_escrita=uso.cache_creation_input_tokens or 0,
        tentativas_sdk_usadas=tentativas_sdk_usadas,
        parametros_enviados=enviados,
        parametros_efetivos={
            # A Anthropic não devolve os parâmetros que usou; a temperatura é a padrão
            # porque não foi enviada (C8), e a API desta versão nem a aceita.
            "temperatura": "padrão do provedor (não enviada)",
            "top_p": "padrão do provedor (não enviado)",
            "top_k": "padrão do provedor (não enviado)",
            "seed": "não existe neste provedor",
            "esforco": enviados["esforco"],
            "max_tokens": enviados["max_tokens"],
            "raciocinio": "adaptativo (padrão do modelo)",
        },
        recusa_categoria=recusa,
    )


def conferir_parada(bruta: RespostaBruta) -> RespostaBruta:
    """Recusa e corte não são resposta: viram ErroProvedor, com o uso junto."""
    if bruta.stop_reason == "refusal":
        raise ErroProvedor(Categoria.recusa, f"o modelo recusou ({bruta.recusa_categoria})", bruta=bruta,
                           id_requisicao=bruta.id_requisicao)
    if bruta.stop_reason == "max_tokens":
        raise ErroProvedor(Categoria.cortado, "a resposta passou do máximo de tokens", bruta=bruta,
                           id_requisicao=bruta.id_requisicao)
    return bruta


class AdaptadorAnthropic(Adaptador):
    nome = "anthropic"

    def __init__(self, cliente: "anthropic.Anthropic | None" = None):
        # Sem chave no código: o SDK procura ANTHROPIC_API_KEY e, se não houver,
        # o perfil do `ant auth login`. O cliente é criado na primeira chamada,
        # para que a falta de login vire uma falha da chamada (e o pedido espere, D25).
        self.cliente = cliente

    def gerar(self, pedido: Pedido) -> RespostaBruta:
        sistema = [{"type": "text", "text": pedido.sistema}]
        if pedido.cache_prompt:
            sistema[0]["cache_control"] = {"type": "ephemeral"}  # só a parte fixa (C2b)
        enviados = {
            "temperatura": "não enviada (C8)",
            "top_p": "não enviado",
            "top_k": "não enviado",
            "seed": "não enviado",
            "esforco": ESFORCO[pedido.esforco.value],
            "max_tokens": pedido.max_tokens,
            "tempo_maximo_s": pedido.tempo_maximo_s,
            "tentativas_sdk": pedido.tentativas_sdk,
            "cache_prompt": pedido.cache_prompt,
        }
        try:
            if self.cliente is None:
                self.cliente = anthropic.Anthropic()
            cru = self.cliente.with_options(
                timeout=pedido.tempo_maximo_s, max_retries=pedido.tentativas_sdk,
            ).messages.with_raw_response.create(
                model=pedido.modelo,
                max_tokens=pedido.max_tokens,
                system=sistema,
                messages=[{"role": "user", "content": pedido.entrada}],
                output_config={
                    "effort": ESFORCO[pedido.esforco.value],
                    "format": {"type": "json_schema", "schema": pedido.esquema},
                },
            )
            mensagem = cru.parse()
        except anthropic.AnthropicError as erro:
            raise traduzir_erro(erro) from erro
        bruta = ler_mensagem(mensagem, cru.request_id, cru.retries_taken, enviados)
        return conferir_parada(bruta)

    def conferir_temperatura(self, modelo: str) -> str:
        """Manda temperatura 0 por fora dos parâmetros do SDK (que nem a tem) e
        devolve o que a API respondeu. Esperado: erro 400, que não é cobrado (C8)."""
        try:
            if self.cliente is None:
                self.cliente = anthropic.Anthropic()
            self.cliente.with_options(max_retries=0).messages.create(
                model=modelo, max_tokens=16,
                messages=[{"role": "user", "content": "ok"}],
                extra_body={"temperature": 0},
            )
        except anthropic.BadRequestError as erro:
            if "temperature" in (erro.message or "").lower():
                return f"recusada: erro 400 ({erro.message})"
            return f"inconclusivo: erro 400 por outro motivo ({erro.message})"
        except anthropic.AnthropicError as erro:
            return f"inconclusivo: {type(erro).__name__}"
        return "aceita (a C8 precisa ser revista)"
