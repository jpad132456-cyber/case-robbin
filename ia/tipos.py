"""O contrato da porta de IA: os tipos que o resto do projeto enxerga.

Nenhum tipo aqui conhece um provedor. O núcleo (agentes, fluxo) usa só
o que está neste arquivo e em `ia/porta.py`; cada adaptador, em
`ia/adaptadores/`, traduz este contrato para a API do seu provedor.

Fica num arquivo próprio para que porta, roteador, orçamento, telemetria e
adaptadores possam importá-lo sem se importarem uns aos outros em círculo.
"""

from dataclasses import dataclass, field
from enum import Enum

from pydantic import BaseModel


class Esforco(str, Enum):
    """Quanto o modelo raciocina antes de responder. Cada adaptador traduz."""

    baixo = "baixo"
    medio = "medio"
    alto = "alto"
    muito_alto = "muito_alto"
    maximo = "maximo"


class Categoria(str, Enum):
    """Categorias comuns de falha, iguais para todo provedor (plano, 5.10).

    - tentar_de_novo: falha passageira; o roteador tenta mais uma vez o mesmo modelo;
    - trocar: o modelo não responde (cota, cobrança, fora do ar, tempo esgotado,
      limite por minuto depois das tentativas do SDK); passa ao próximo da rota;
    - parar: o pedido está errado (erro 400); trocar de modelo não resolveria;
    - recusa: o modelo se recusou a responder; conta como falha (D2);
    - cortado: a resposta passou do máximo de tokens e veio pela metade.
    """

    tentar_de_novo = "tentar_de_novo"
    trocar = "trocar"
    parar = "parar"
    recusa = "recusa"
    cortado = "cortado"


@dataclass(frozen=True)
class Pedido:
    """O que o roteador pede a um adaptador: uma chamada, a um modelo."""

    modelo: str
    sistema: str  # a parte fixa: instruções, glossário, formato
    entrada: str  # a parte que muda a cada pedido (ex.: a ficha)
    esquema: dict  # JSON Schema já reduzido ao comum (porta.esquema_comum)
    esforco: Esforco
    max_tokens: int
    tempo_maximo_s: float
    tentativas_sdk: int
    cache_prompt: bool


NAO_INFORMADO = "não informado pelo provedor"


@dataclass
class RespostaBruta:
    """O que um adaptador devolve: o texto e tudo o que a telemetria precisa.

    Campo que o provedor não informa fica com NAO_INFORMADO, nunca vazio.
    """

    texto: str
    modelo_efetivo: str
    stop_reason: str
    id_requisicao: str
    versao_api: str
    tokens_entrada: int
    tokens_saida: int
    tokens_raciocinio: int | str  # a Anthropic já soma estes aos de saída
    tokens_cache_leitura: int
    tokens_cache_escrita: int
    tentativas_sdk_usadas: int | str
    parametros_enviados: dict
    parametros_efetivos: dict
    impressao_do_sistema: str = NAO_INFORMADO  # system_fingerprint, onde existir
    recusa_categoria: str | None = None


class ErroProvedor(Exception):
    """Falha de um provedor, já traduzida para uma categoria comum.

    `bruta` vem preenchida quando houve resposta (recusa e corte são cobrados),
    para o custo entrar no orçamento e na telemetria.
    """

    def __init__(self, categoria: Categoria, mensagem: str, bruta: RespostaBruta | None = None,
                 id_requisicao: str = NAO_INFORMADO):
        super().__init__(f"{categoria.value}: {mensagem}")
        self.categoria = categoria
        self.mensagem = mensagem
        self.bruta = bruta
        self.id_requisicao = id_requisicao


class Adaptador:
    """Interface que cada provedor implementa (um arquivo em ia/adaptadores/)."""

    nome: str = ""

    def gerar(self, pedido: Pedido) -> RespostaBruta:
        """Faz uma chamada. Devolve a resposta ou lança ErroProvedor."""
        raise NotImplementedError

    def conferir_temperatura(self, modelo: str) -> str:
        """Diagnóstico da C8, usado pelo teste de fumaça: manda temperatura e
        conta o que o provedor respondeu. Não faz parte do caminho das análises."""
        raise NotImplementedError


class SemIA(Exception):
    """Nenhum provedor da rota respondeu: quem chamou espera em AGUARDANDO_IA (D25)."""

    def __init__(self, tarefa: str, motivos: list[str]):
        super().__init__(f"sem IA para a tarefa {tarefa!r}: " + "; ".join(motivos))
        self.tarefa = tarefa
        self.motivos = motivos


class OrcamentoEstourado(Exception):
    """O teto de gasto ou de chamadas acabou; a chamada não sai (plano, 5.6).

    Na análise, ela vai para o analista; na rodada, as análises esperam em
    AGUARDANDO_IA; na preparação, o dono dos dados escolhe parar ou liberar mais.
    """

    def __init__(self, conta: str, chave: str, motivo: str):
        super().__init__(f"orçamento estourado ({conta} {chave}): {motivo}")
        self.conta = conta
        self.chave = chave
        self.motivo = motivo


class ConfiguracaoInvalida(Exception):
    """A configuração tem uma referência quebrada ou um provedor não liberado."""


class EsquemaIncompativel(Exception):
    """O esquema usa algo que nem todo provedor aceita (plano, 5.2)."""


@dataclass
class Contexto:
    """Quem está pedindo, para o orçamento e a telemetria.

    - conta: "analise" (a cada pedido) ou "preparacao" (uma vez por base);
    - chave: o identificador da análise ou a impressão digital da base;
    - estado: o estado da máquina de estados (plano, 5.7);
    - escada: true quando uma regra do Python mandou subir (C13);
    - modelo_do_autor: para o revisor e o juiz; se quem responder for o
      mesmo modelo, a resposta e a telemetria marcam (D2, D26).
    """

    conta: str
    chave: str
    estado: str
    escada: bool = False
    modelo_do_autor: str | None = None


@dataclass
class Resposta:
    """O que a porta devolve a quem chamou: o objeto já validado e quem respondeu."""

    objeto: BaseModel
    provedor: str
    modelo: str
    custo_usd: float
    chamadas: int  # quantas tentativas esta resposta custou
    fallback: bool  # true se não foi o primeiro da rota que respondeu
    mesmo_modelo_do_autor: bool
    simulada: bool  # true: não veio pela API (simulado ou Claude Code); o simulado nunca entra em resultado (C26, C27)
    motivos_de_troca: list[str] = field(default_factory=list)
    origem: str = "api"  # api, estrutural (simulado vazio) ou claude_code (assinatura)
