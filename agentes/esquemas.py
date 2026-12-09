"""Os esquemas das respostas dos agentes da análise (fase 7), validados com o pydantic.

Só o que todo provedor aceita (plano, 5.2; um teste passa cada um por
`ia.porta.esquema_comum`): todo campo obrigatório, sem valor padrão, sem
mínimo nem máximo; o que pode faltar é "valor ou nulo".

A ordem das listas fechadas importa para o provedor simulado, que responde o
primeiro valor de cada uma: o primeiro é sempre o neutro ("manter", "seguir"),
para o encanamento rodar sem mudar a decisão do motor.
"""

from typing import Literal

from pydantic import BaseModel, ConfigDict


class Modelo(BaseModel):
    model_config = ConfigDict(extra="forbid")


# --- Os quatro agentes (Triagem, Fraude, Risco e capacidade, Comercial) ---------

NivelDeRisco = Literal["medio", "baixo", "alto"]
Direcao = Literal["contra", "a favor"]
Forca = Literal["fraca", "media", "forte"]
Fonte = Literal["base", "declarado pelo vendedor", "conversa"]
Recomendacao = Literal["manter", "subir", "descer", "recusar", "analista"]


class SinalCitado(Modelo):
    id: str  # o id da métrica, como veio em <fatos>
    direcao: Direcao
    forca: Forca
    fonte: Fonte


class ParecerDeAgente(Modelo):
    nivel_de_risco: NivelDeRisco
    sinais: list[SinalCitado]
    recomendacao: Recomendacao
    fatos_citados: list[str]  # ids de <fatos>
    justificativa: str


# Por que o lojista não estava pré-aprovado (a primeira pergunta do fluxo).
MotivoDeNaoEstarPreAprovado = Literal["cliente novo", "dado faltando", "logo abaixo do corte", "motivo grave"]


class ParecerDaTriagem(ParecerDeAgente):
    motivo_de_nao_estar_pre_aprovado: MotivoDeNaoEstarPreAprovado


# --- Decisor -------------------------------------------------------------------

Degrau = Literal["manter", "subir", "descer"]
Proposta = Literal["seguir", "recusar", "analista"]
CondicaoExtra = Literal["liberação em partes"]  # a lista de condições da política (D16f); garantias fora (D16c)
Veredito = Literal["pesa", "descartada", "mesmo fato"]  # a resposta a uma bandeira (fluxo/bandeiras.py)


class RespostaABandeira(Modelo):
    id: str  # o id da bandeira, como veio em <bandeiras>
    veredito: Veredito
    mesmo_fato_que: str | None  # o id da outra bandeira, quando o veredito é "mesmo fato"
    motivo: str


class Decisao(Modelo):
    degrau: Degrau
    proposta: Proposta
    valor_proposto: float | None  # nulo: o permitido pelo Python; só pode ser menor (D16e)
    condicoes_extras: list[CondicaoExtra]
    fatos_citados: list[str]
    bandeiras: list[RespostaABandeira]  # uma resposta para cada bandeira de <bandeiras>; o Python confere
    justificativa: str


# --- Limpeza do texto (D17) --------------------------------------------------------

CategoriaProibida = Literal[
    "origem racial ou étnica", "religião", "opinião política", "filiação a sindicato ou organização",
    "saúde", "deficiência", "vida sexual ou orientação sexual", "dado genético ou biométrico",
    "idade", "sexo ou gênero", "estado civil ou família", "endereço residencial", "nome de pessoa",
    "bairro ou CEP",
]


class TrechoProibido(Modelo):
    trecho: str  # copiado letra por letra; o Python tira e confere que existe
    categoria: CategoriaProibida


class Limpeza(Modelo):
    trechos: list[TrechoProibido]


# --- Juiz (C1: aponta, não muda nada) ----------------------------------------------

TipoDePonto = Literal["número fora da trilha", "termo fora da semântica", "incoerência", "atributo proibido",
                      "limpeza falhou"]


class PontoDoJuiz(Modelo):
    tipo: TipoDePonto
    trecho: str
    problema: str
    sugestao: str
    pode_mudar_a_decisao: bool  # corrigido o problema, a decisão final poderia ser outra? Só esses marcam (e os da D17)


class Julgamento(Modelo):
    pontos: list[PontoDoJuiz]  # quem decide se a análise vai à revisão é o Python (fluxo/parecer.marca_de_revisao)


# --- Comprovante de pagamento (D22, só em produção) --------------------------------

class LeituraDoComprovante(Modelo):
    aceito: bool
    quem_recebeu: str | None
    valor: float | None
    data: str | None  # AAAA-MM-DD
    trecho: str | None


TODOS = (ParecerDeAgente, ParecerDaTriagem, RespostaABandeira, Decisao, Limpeza, Julgamento, LeituraDoComprovante)
