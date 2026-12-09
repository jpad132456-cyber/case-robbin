"""O revisor da base (D26): confere o sentido do de-para e julga o código da IA.

Tarefa `revisor_base` (Opus 5.5, reserva Sonnet 5.5): sempre de modelo
diferente do preenchedor. Se a reserva cair no mesmo modelo, a porta marca
(`mesmo_modelo_do_autor`). O revisor aponta; não muda nada.
"""

import json
from enum import Enum

from pydantic import BaseModel, ConfigDict

from agentes import ler_prompt
from agentes.preenchedor_base import descrever_contrato
from ia.porta import Contexto, Porta, Resposta
from motor.contrato import Contrato
from preenchimento.checagens import Relatorio
from preenchimento.de_para import DePara

TAREFA = "revisor_base"


class Modelo(BaseModel):
    model_config = ConfigDict(extra="forbid")


class Gravidade(str, Enum):
    alta = "alta"
    media = "media"
    baixa = "baixa"


class Apontamento(Modelo):
    tabela: str
    coluna: str | None
    problema: str
    gravidade: Gravidade
    sugestao: str


class VeredictoDoCodigo(Modelo):
    tabela: str
    parte: int  # a parte da tabela (1, 2, ...), como em <codigos_da_ia>: uma tabela pode vir de vários arquivos
    coluna: str
    aceito: bool
    motivo: str


class RevisaoDaBase(Modelo):
    apontamentos: list[Apontamento]
    codigos: list[VeredictoDoCodigo]
    resumo: str


def montar_entrada(contrato: Contrato, de_para: DePara, relatorio: Relatorio, amostra: list[dict],
                   conferencias: list[dict], orientacoes: list[str] | None = None,
                   escopo: str | None = None) -> str:
    """`escopo`: numa revisão de um pedaço só, o que ela olha (o de-para traz só as tabelas dele)."""
    def em_json(x):
        return json.dumps(x, ensure_ascii=False, default=str)

    do_dono = (["<orientacoes_do_dono_dos_dados>", "\n".join(f"- {o}" for o in orientacoes),
                "</orientacoes_do_dono_dos_dados>"] if orientacoes else [])
    so_o_pedaco = ["<escopo_da_revisao>", escopo, "</escopo_da_revisao>"] if escopo else []
    return "\n".join([
        "<formato_interno>", descrever_contrato(contrato), "</formato_interno>", *do_dono, *so_o_pedaco,
        "<de_para>", de_para.model_dump_json(), "</de_para>",
        "<checagens>", relatorio.model_dump_json(), "</checagens>",
        "<amostra>", em_json(amostra), "</amostra>",
        "<codigos_da_ia>", em_json(conferencias), "</codigos_da_ia>",
    ])


def pedir(porta: Porta, contrato: Contrato, de_para: DePara, relatorio: Relatorio, amostra: list[dict],
          conferencias: list[dict], contexto: Contexto, orientacoes: list[str] | None = None,
          escopo: str | None = None) -> Resposta:
    """Uma chamada. `contexto.modelo_do_autor` deve ser o modelo do preenchedor."""
    entrada = montar_entrada(contrato, de_para, relatorio, amostra, conferencias, orientacoes, escopo)
    return porta.gerar(TAREFA, ler_prompt(TAREFA), entrada, RevisaoDaBase, contexto)
