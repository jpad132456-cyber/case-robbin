"""Lê e confere a camada semântica (semantica/*.yml).

A camada semântica guarda só definições: o que cada termo, métrica e
indicador quer dizer, como se calcula e de onde vem o dado. Este arquivo
lê os arquivos YAML e confere se cada definição tem todos os campos
pedidos no plano (seção 3.3). Nada aqui calcula métrica nenhuma.

Os arquivos são lidos sempre com `yaml.safe_load` (decisão D5): ele só
aceita texto, números, listas e dicionários, nunca objetos do Python.
"""

from decimal import Decimal
from enum import Enum
from pathlib import Path

import yaml
from pydantic import BaseModel, ConfigDict, Field, model_validator

PASTA = Path(__file__).resolve().parent.parent / "semantica"

# Os indicadores medem as análises depois de gravadas: não chegam ao motor nem
# aos agentes (um teste confere). Por isso ficam fora da versão da semântica
# de uma análise, e mudar a conta de um indicador não muda as análises (D21 revista).
FORA_DA_VERSAO = ("indicadores.yml",)


def arquivos_da_versao() -> list[Path]:
    """Os arquivos da semântica que entram na versão de uma análise."""
    return [c for c in sorted(PASTA.glob("*.yml")) if c.name not in FORA_DA_VERSAO]


class Modelo(BaseModel):
    """Base de todos os modelos: campo desconhecido é erro, não é ignorado."""

    model_config = ConfigDict(extra="forbid", frozen=True)


# Papéis do comitê (plano, seção 1). Nada de nomes de pessoas.
class Dono(str, Enum):
    dono_da_politica = "dono da política"
    especialista_de_negocio = "especialista de negócio"
    engenheiro_de_analytics = "engenheiro de analytics"
    engenheiro_de_dados = "engenheiro de dados"
    analista_de_dados = "analista de dados"
    cientista_de_dados = "cientista de dados"
    engenheiro_de_ia = "engenheiro de IA"
    engenheiro_de_software = "engenheiro de software e qualidade"
    risco_de_modelo = "risco de modelo e governança"


# O que acontece quando o dado de uma métrica falta (decisão D15).
# "nao_ocorre": a métrica é calculada de outras ou vem de dado que sempre
# existe; a falta é tratada nas métricas de que ela depende.
class QuandoFalta(str, Enum):
    neutro = "neutro"
    pesa_contra = "pesa contra"
    pedir_dado = "pedir dado"
    mandar_para_analista = "mandar para analista"
    nao_ocorre = "não ocorre"


class Sinal(str, Enum):
    reduz_risco_quando_alto = "reduz o risco quando alto"
    aumenta_risco_quando_alto = "aumenta o risco quando alto"
    depende = "depende"
    nenhum = "nenhum"


class Pergunta(Modelo):
    numero: int = Field(ge=1)
    bloco: str  # "antes de decidir", "a decisão" ou "depois"
    texto: str


class Termo(Modelo):
    id: str
    nome: str
    definicao: str
    nao_confundir_com: list[str] = []
    regra_de_distincao: str | None = None
    decisoes: list[str]
    dono: Dono
    versao: int = Field(ge=1)


class Metrica(Modelo):
    id: str
    nome: str
    definicao: str
    formula: str
    janela: str
    grao: str
    unidade: str
    campos_de_origem: list[str]
    perguntas: list[int] = Field(min_length=1)
    sinal: Sinal
    nao_confundir_com: list[str] = []
    regra_de_distincao: str | None = None
    quando_falta: QuandoFalta
    decisoes: list[str]
    dono: Dono
    versao: int = Field(ge=1)


class Alerta(Modelo):
    """Um limite de alerta de um indicador (D19): acende um aviso no relatório; não muda nenhuma decisão.

    `parte` é o nome do valor no resultado do indicador (`avaliacao/indicadores.py`).
    O limite é um número (`acima_de` ou `abaixo_de`) ou um campo de
    `semantica/politica.yml` (`acima_da_politica`, como "valor.margem_do_setor_pct";
    um campo em % é dividido por 100).
    """

    parte: str
    acima_de: Decimal | None = None
    abaixo_de: Decimal | None = None
    acima_da_politica: str | None = None

    @model_validator(mode="after")
    def um_limite(self):
        if sum(x is not None for x in (self.acima_de, self.abaixo_de, self.acima_da_politica)) != 1:
            raise ValueError(f"alerta '{self.parte}': diga um limite só (acima_de, abaixo_de ou acima_da_politica)")
        return self


class Indicador(Modelo):
    id: str
    nome: str
    definicao: str
    formula: str
    janela: str
    grao: str
    unidade: str
    campos_de_origem: list[str]
    perguntas: list[int] = Field(min_length=1)
    medido_na_demonstracao: bool  # falso: só desenhado para produção (D24)
    alertas: list[Alerta] = []  # D19
    nao_confundir_com: list[str] = []
    regra_de_distincao: str | None = None
    decisoes: list[str]
    dono: Dono
    versao: int = Field(ge=1)


class Semantica(Modelo):
    perguntas: list[Pergunta]
    termos: list[Termo]
    metricas: list[Metrica]
    indicadores: list[Indicador]

    def ids(self) -> list[str]:
        """Todos os identificadores, na ordem em que aparecem."""
        return [x.id for x in (*self.termos, *self.metricas, *self.indicadores)]


def _ler(nome: str, chave: str) -> list:
    caminho = PASTA / nome
    with caminho.open(encoding="utf-8") as arquivo:
        conteudo = yaml.safe_load(arquivo) or {}
    return conteudo.get(chave) or []


def carregar() -> Semantica:
    """Lê os quatro arquivos e devolve a semântica conferida.

    Se faltar um campo, sobrar um campo ou um tipo estiver errado,
    o pydantic levanta um erro que diz qual definição e qual campo.
    """
    return Semantica(
        perguntas=_ler("perguntas.yml", "perguntas"),
        termos=_ler("termos.yml", "termos"),
        metricas=_ler("metricas.yml", "metricas"),
        indicadores=_ler("indicadores.yml", "indicadores"),
    )
