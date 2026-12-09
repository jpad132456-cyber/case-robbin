"""Lê e confere a configuração da IA: o catálogo e o arquivo do ambiente.

- `ia/config.yml`: os provedores, a marca `liberado` e o preço de cada modelo;
- `config/<ambiente>.yml`: as rotas, as tarefas, a escada, o orçamento e os
  limites daquele ambiente.

Os dois são lidos com `yaml.safe_load` e validados com pydantic (D5). Depois
da validação, as referências são conferidas: todo modelo de uma rota existe
no catálogo, toda tarefa aponta para um nível que existe, e o revisor não é
do mesmo modelo que o autor. Em produção, provedor não liberado é recusado (C16).
"""

from pathlib import Path
from typing import Literal

import yaml
from pydantic import BaseModel, ConfigDict, Field, model_validator

from ia.adaptadores import ADAPTADORES
from ia.tipos import ConfiguracaoInvalida, Esforco

RAIZ = Path(__file__).resolve().parent.parent
CATALOGO = RAIZ / "ia" / "config.yml"
PASTA_AMBIENTES = RAIZ / "config"
AMBIENTES = ("dev", "staging", "prod")


class Modelo(BaseModel):
    """Base: campo desconhecido é erro, não é ignorado."""

    model_config = ConfigDict(extra="forbid", frozen=True)


class Preco(Modelo):
    """Dólares por milhão de tokens."""

    entrada: float = Field(ge=0)
    saida: float = Field(ge=0)
    cache_leitura: float = Field(ge=0)
    cache_escrita: float = Field(ge=0)


class Provedor(Modelo):
    adaptador: str
    liberado: bool
    modelos: dict[str, Preco]
    origem: Literal["api", "estrutural", "claude_code"] = "api"
    # Fora da API (simulado ou Claude Code): os ambientes em que abre (C26, C27 revista). Nunca prod.
    abre_em: list[Literal["dev", "staging"]] | None = None
    chamadas_simultaneas: int | None = Field(default=None, gt=0)  # teto próprio, se menor

    @property
    def fora_da_api(self) -> bool:
        return self.origem != "api"

    @model_validator(mode="after")
    def _ambientes_fora_da_api(self):
        if self.fora_da_api and not self.abre_em:
            raise ValueError("provedor fora da API precisa dizer em que ambientes abre (abre_em)")
        if not self.fora_da_api and self.abre_em is not None:
            raise ValueError("abre_em é só para provedor fora da API; o da API abre onde a configuração mandar")
        return self


class Catalogo(Modelo):
    provedores: dict[str, Provedor]


class Passo(Modelo):
    """Um item da rota: quem tenta responder, e com que parâmetros."""

    provedor: str
    modelo: str
    esforco: Esforco
    max_tokens: int = Field(gt=0)
    # Prazo próprio desta chamada, em segundos; sem ele, vale limites.tempo_maximo_s.
    # Serve à preparação da base, cuja resposta (o de-para inteiro) é longa.
    tempo_maximo_s: float | None = Field(default=None, gt=0)


class Teto(Modelo):
    custo_usd: float = Field(gt=0)
    chamadas: int = Field(gt=0)


class Orcamento(Modelo):
    analise: Teto
    rodada: Teto | None
    preparacao: Teto


class Limites(Modelo):
    chamadas_simultaneas: int = Field(gt=0)
    analises_simultaneas: int = Field(gt=0)
    tempo_maximo_s: float = Field(gt=0)
    tentativas_sdk: int = Field(ge=0)
    # Quanto a análise espera o vendedor em FALTA_DADO (D3, C17). 0 = não
    # espera: as perguntas são gravadas e a análise segue como "sem resposta".
    # Desligada por enquanto (D3 revista); para religar, 14400 (4 horas).
    espera_pelo_vendedor_s: float = Field(ge=0)


class Caminhos(Modelo):
    telemetria: str
    orcamento: str
    # A pasta do conjunto da base que este ambiente lê, dentro de dados/ (D8):
    # dev e staging, o de desenvolvimento; prod, o de demonstração. Vazio até
    # a base chegar.
    base: str | None = None


class ColunaDaBase(Modelo):
    arquivo: str = Field(min_length=1)  # o caminho dentro da pasta da base, como no perfil
    coluna: str = Field(min_length=1)


class PerfilDaBase(Modelo):
    # As colunas que o perfil da base mostra com os valores inteiros, fora da
    # regra de privacidade (D26 revista em 2026-12-08): só descrições e códigos
    # de produto, escolhidas pelo dono dos dados. Nunca nome, documento,
    # telefone, endereço ou texto livre de pessoa.
    mostrar_inteiras: list[ColunaDaBase] = []


class Ambiente(Modelo):
    ambiente: str
    exige_liberado: bool
    rotas: dict[str, list[Passo]]
    tarefas: dict[str, str]
    escada: dict[str, str]
    autor_e_revisor: list[tuple[str, str]]
    orcamento: Orcamento
    limites: Limites
    cache_prompt: bool
    caminhos: Caminhos
    perfil: PerfilDaBase = PerfilDaBase()
    # As respostas do dono dos dados sobre o que esta base quer dizer (D26 revista em
    # 2026-12-08, item 18): vão ao preenchedor e ao revisor da base, como fato.
    orientacoes_da_base: list[str] = []


class Configuracao:
    """O catálogo e o ambiente juntos, já conferidos."""

    def __init__(self, catalogo: Catalogo, ambiente: Ambiente):
        self.catalogo = catalogo
        self.ambiente = ambiente

    def nivel(self, tarefa: str, escada: bool = False) -> str:
        """O nível da tarefa; pela escada (C13), o nível de cima, se houver."""
        if tarefa not in self.ambiente.tarefas:
            raise ConfiguracaoInvalida(f"tarefa desconhecida: {tarefa!r}")
        nivel = self.ambiente.tarefas[tarefa]
        if escada:
            nivel = self.ambiente.escada.get(nivel, nivel)
        return nivel

    def rota(self, nivel: str) -> list[Passo]:
        return self.ambiente.rotas[nivel]

    def preco(self, provedor: str, modelo: str) -> Preco:
        return self.catalogo.provedores[provedor].modelos[modelo]

    def caminho(self, nome: str) -> Path:
        return RAIZ / getattr(self.ambiente.caminhos, nome)


def ler_yaml(caminho: Path) -> dict:
    with open(caminho, encoding="utf-8") as arquivo:
        return yaml.safe_load(arquivo)


def conferir(catalogo: Catalogo, ambiente: Ambiente) -> None:
    """Confere as referências entre o catálogo e o ambiente."""
    erros = []
    for nome, provedor in catalogo.provedores.items():
        if provedor.adaptador not in ADAPTADORES:
            erros.append(f"provedor {nome}: adaptador {provedor.adaptador!r} não existe em ia/adaptadores")
    for nivel, passos in ambiente.rotas.items():
        if not passos:
            erros.append(f"rota {nivel}: vazia")
        for passo in passos:
            provedor = catalogo.provedores.get(passo.provedor)
            if provedor is None:
                erros.append(f"rota {nivel}: provedor {passo.provedor!r} fora do catálogo")
                continue
            if passo.modelo not in provedor.modelos:
                erros.append(f"rota {nivel}: modelo {passo.modelo!r} sem preço no catálogo")
            if provedor.fora_da_api and ambiente.ambiente not in provedor.abre_em:
                aviso = (f"provedor {passo.provedor!r} é fora da API e só abre em "
                         f"{' e '.join(provedor.abre_em)}")
                if aviso not in erros:
                    erros.append(aviso)
            if ambiente.exige_liberado and not provedor.liberado:
                aviso = f"provedor {passo.provedor!r} não liberado, e {ambiente.ambiente} exige liberado (C16)"
                if aviso not in erros:
                    erros.append(aviso)
    for tarefa, nivel in ambiente.tarefas.items():
        if nivel not in ambiente.rotas:
            erros.append(f"tarefa {tarefa}: nível {nivel!r} sem rota")
    for de, para in ambiente.escada.items():
        if de not in ambiente.rotas or para not in ambiente.rotas:
            erros.append(f"escada {de} -> {para}: nível sem rota")
    for autor, revisor in ambiente.autor_e_revisor:
        if autor not in ambiente.rotas or revisor not in ambiente.rotas:
            erros.append(f"autor e revisor {autor}/{revisor}: nível sem rota")
        elif ambiente.rotas[autor][0].modelo == ambiente.rotas[revisor][0].modelo:
            erros.append(f"autor e revisor {autor}/{revisor}: o mesmo modelo nos dois (D2, D26)")
    if erros:
        raise ConfiguracaoInvalida("; ".join(erros))


def montar(catalogo_bruto: dict, ambiente_bruto: dict) -> Configuracao:
    """Valida dois dicionários já lidos (os testes usam isto sem arquivo)."""
    catalogo = Catalogo.model_validate(catalogo_bruto)
    ambiente = Ambiente.model_validate(ambiente_bruto)
    conferir(catalogo, ambiente)
    return Configuracao(catalogo, ambiente)


FORA_DA_API = {
    # origem → sufixo dos arquivos de telemetria e de saldo
    "estrutural": "simulad",
    "claude_code": "claude_code",
}


def sem_modelos(config: Configuracao, proibidos: set[str], exceto_nos_niveis: set[str] = frozenset()
                ) -> Configuracao:
    """A mesma configuração sem os modelos proibidos nesta execução.

    Serve para tirar um modelo caro de uma execução (por exemplo, `--sem-opus`).
    Uma rota que fica vazia não chama ninguém: a tarefa dela responde "sem IA".
    Nos níveis de `exceto_nos_niveis`, a rota fica inteira (por exemplo, o Opus
    só na revisão da base).
    """
    if not proibidos:
        return config
    rotas = {nivel: passos if nivel in exceto_nos_niveis else [p for p in passos if p.modelo not in proibidos]
             for nivel, passos in config.ambiente.rotas.items()}
    return Configuracao(config.catalogo, config.ambiente.model_copy(update={"rotas": rotas}))


def fora_da_api(config: Configuracao, origem: str) -> Configuracao:
    """A mesma configuração com as rotas num provedor fora da API, nos ambientes em que ele abre.

    - estrutural: todas as rotas no provedor simulado, que não chama IA;
    - claude_code: cada passo da rota no mesmo modelo, com o mesmo esforço,
      chamado pelo Claude Code (assinatura). A ordem das reservas fica igual.

    A telemetria e o saldo do orçamento vão para arquivos próprios, para nada
    fora da API se misturar aos números reais.
    """
    candidatos = [nome for nome, p in config.catalogo.provedores.items() if p.fora_da_api and p.origem == origem]
    if not candidatos:
        raise ConfiguracaoInvalida(f"nenhum provedor {origem!r} fora da API no catálogo")
    provedor = candidatos[0]
    dados = config.catalogo.provedores[provedor]
    if config.ambiente.ambiente not in dados.abre_em:
        raise ConfiguracaoInvalida(f"a porta fora da API ({origem}) só abre em {' e '.join(dados.abre_em)}, "
                                   f"não em {config.ambiente.ambiente}")
    if origem == "estrutural":
        modelo = next(iter(dados.modelos))
        rotas = {
            nivel: [Passo(provedor=provedor, modelo=modelo, esforco=passos[0].esforco,
                          max_tokens=passos[0].max_tokens)]
            for nivel, passos in config.ambiente.rotas.items()
        }
    else:
        sem_preco = sorted({p.modelo for passos in config.ambiente.rotas.values() for p in passos}
                           - set(dados.modelos))
        if sem_preco:
            raise ConfiguracaoInvalida(f"provedor {provedor!r} sem os modelos {sem_preco}")
        rotas = {nivel: [p.model_copy(update={"provedor": provedor}) for p in passos]
                 for nivel, passos in config.ambiente.rotas.items()}
    sufixo = FORA_DA_API[origem]
    caminhos = Caminhos(
        telemetria=_com_sufixo(config.ambiente.caminhos.telemetria, sufixo),
        orcamento=_com_sufixo(config.ambiente.caminhos.orcamento, sufixo),
        base=config.ambiente.caminhos.base,
    )
    limites = config.ambiente.limites
    if dados.chamadas_simultaneas is not None:
        teto = dados.chamadas_simultaneas
        limites = limites.model_copy(update={
            "chamadas_simultaneas": min(limites.chamadas_simultaneas, teto),
            "analises_simultaneas": min(limites.analises_simultaneas, teto)})
    return Configuracao(config.catalogo, config.ambiente.model_copy(
        update={"rotas": rotas, "caminhos": caminhos, "limites": limites}))


def simular(config: Configuracao) -> Configuracao:
    """A configuração com todas as rotas no provedor simulado (atalho de fora_da_api)."""
    return fora_da_api(config, "estrutural")


def _com_sufixo(caminho: str, sufixo: str) -> str:
    """saidas/telemetria.jsonl → saidas/telemetria_simulada.jsonl ou telemetria_claude_code.jsonl.

    O sufixo "simulad" concorda com o nome: telemetria_simulada, orcamento_simulado.
    """
    arquivo = Path(caminho)
    if sufixo == "simulad":
        sufixo = "simulada" if arquivo.stem.endswith("a") else "simulado"
    return str(arquivo.with_name(f"{arquivo.stem}_{sufixo}{arquivo.suffix}"))


def abre_em(origem: str) -> list[str]:
    """Os ambientes em que abre o provedor fora da API dessa origem, pelo catálogo (vazio se nenhum)."""
    catalogo = Catalogo.model_validate(ler_yaml(CATALOGO))
    return next((list(p.abre_em) for p in catalogo.provedores.values()
                 if p.fora_da_api and p.origem == origem), [])


def carregar(ambiente: str) -> Configuracao:
    """Lê `ia/config.yml` e `config/<ambiente>.yml`, valida e confere."""
    if ambiente not in AMBIENTES:
        raise ConfiguracaoInvalida(f"ambiente desconhecido: {ambiente!r} (use {', '.join(AMBIENTES)})")
    configuracao = montar(ler_yaml(CATALOGO), ler_yaml(PASTA_AMBIENTES / f"{ambiente}.yml"))
    if configuracao.ambiente.ambiente != ambiente:
        raise ConfiguracaoInvalida(f"config/{ambiente}.yml diz ambiente {configuracao.ambiente.ambiente!r}")
    return configuracao
