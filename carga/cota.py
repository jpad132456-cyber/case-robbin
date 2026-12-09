"""A cota de tabelas do Unity Catalog, conferida antes de criar qualquer tabela (C19 revista).

A Free Edition aceita 100 tabelas por esquema e 500 na conta, e cada tabela do
Lakeflow (de streaming ou visão materializada) conta 2. Estourar a cota para a
pipeline e pode travar o projeto.

O que foi visto em 2026-12-08, em dev:
- **O número da API fica velho por horas.** A contagem é refeita só de tempos
  em tempos (`last_refreshed_at`): às 14:12 UTC, a do bronze de dev ainda era a
  das 09:50 (101 de 100), de antes de apagar 47 tabelas do Lakeflow.
- **Tabela apagada continua contando 1 vaga por 7 dias.** Na contagem das
  14:13 UTC, o bronze de dev ficou em 54 = 3 vivas × 2 + 47 apagadas × 1 + 1. A
  tabela interna de apoio sai na hora; a tabela fica na lixeira (recuperável
  com `UNDROP`, listada em `SHOW TABLES DROPPED`) e ocupa 1 vaga até sair.

Por isso as vagas usadas de cada esquema vêm da conta própria: 2 por tabela
viva do Lakeflow, 1 por tabela viva comum ou visão, 1 por tabela apagada
ainda na lixeira. Na conta inteira, vale a maior entre o número da API e a
conta própria dos três catálogos (assim se erra para o lado seguro). As tabelas
novas são as que o SQL da pipeline cria e ainda não existem; cada uma ocupa 2.
Se depois da rodada sobrarem menos de `FOLGA_POR_ESQUEMA` vagas num esquema ou
`FOLGA_NA_CONTA` na conta, a rodada não começa sem o sim do dono do projeto.

Aqui só contas, sem rede: quem lê o Databricks é `carga/databricks.py`.
"""

import re
from dataclasses import dataclass

VAGAS_POR_TABELA = 2
LIMITE_POR_ESQUEMA = 100  # o padrão da Free Edition, para esquema que ainda não existe
FOLGA_POR_ESQUEMA = 10
FOLGA_NA_CONTA = 25

_CRIA = re.compile(
    r"CREATE\s+OR\s+REFRESH\s+(?:STREAMING\s+TABLE|MATERIALIZED\s+VIEW)\s+`?(\w+)`?\.`?(\w+)`?", re.IGNORECASE)


def tabelas_da_pipeline(textos: list[str]) -> set[tuple[str, str]]:
    """(esquema, tabela) de cada tabela que o SQL da pipeline cria (as visões temporárias não contam)."""
    return {(e.lower(), t.lower()) for texto in textos for e, t in _CRIA.findall(texto)}


@dataclass
class Esquema:
    nome: str            # "dev.bronze"
    usadas: int          # pela conta própria das tabelas vivas
    limite: int
    novas: int = 0       # tabelas que a rodada cria

    @property
    def depois(self) -> int:
        return self.usadas + VAGAS_POR_TABELA * self.novas

    @property
    def livres(self) -> int:
        return self.limite - self.depois


@dataclass
class Conta:
    usadas: int
    limite: int
    novas: int = 0

    @property
    def depois(self) -> int:
        return self.usadas + VAGAS_POR_TABELA * self.novas

    @property
    def livres(self) -> int:
        return self.limite - self.depois


_DO_LAKEFLOW = {"STREAMING_TABLE", "MATERIALIZED_VIEW"}


def vagas(tipos: list[str], apagadas: int = 0) -> int:
    """As vagas de um esquema: as tabelas vivas, pelo tipo de cada uma, e 1 por apagada ainda na lixeira."""
    return sum(VAGAS_POR_TABELA if tipo in _DO_LAKEFLOW else 1 for tipo in tipos) + apagadas


def montar(catalogo: str, pipeline: set[tuple[str, str]], vivas: dict[str, dict[str, str]],
           apagadas: dict[str, int], conta_da_api: tuple[int, int]) -> tuple[list[Esquema], Conta]:
    """Os esquemas que a pipeline usa e a conta, com as tabelas novas desta rodada.

    `vivas`: "catalogo.esquema" → {tabela: tipo}, dos três catálogos.
    `apagadas`: "catalogo.esquema" → quantas tabelas apagadas ainda estão na lixeira.
    `conta_da_api`: (usadas, limite) da conta, pela API (pode estar velho).
    """
    esquemas = []
    for nome in sorted({e for e, _ in pipeline}):
        completo = f"{catalogo}.{nome}"
        existentes = vivas.get(completo, {})
        novas = len({t for e, t in pipeline if e == nome} - set(existentes))
        usadas = vagas(list(existentes.values()), apagadas.get(completo, 0))
        esquemas.append(Esquema(completo, usadas, LIMITE_POR_ESQUEMA, novas))
    propria = sum(vagas(list(vivas.get(e, {}).values()), apagadas.get(e, 0)) for e in set(vivas) | set(apagadas))
    usadas_na_api, limite = conta_da_api
    return esquemas, Conta(max(usadas_na_api, propria), limite, sum(e.novas for e in esquemas))


def conferir(esquemas: list[Esquema], conta: Conta) -> tuple[list[str], list[str]]:
    """As linhas do relatório e os problemas (não cabe ou fica sem folga)."""
    linhas, problemas = [], []
    for e in esquemas:
        linhas.append(f"{e.nome}: {e.usadas} + {VAGAS_POR_TABELA * e.novas} ({e.novas} tabela(s) nova(s)) "
                      f"= {e.depois} de {e.limite}; sobram {e.livres}")
        if e.depois > e.limite:
            problemas.append(f"{e.nome} não cabe: {e.depois} de {e.limite}")
        elif e.livres < FOLGA_POR_ESQUEMA:
            problemas.append(f"{e.nome} fica sem folga: sobram {e.livres}, o mínimo é {FOLGA_POR_ESQUEMA}")
    linhas.append(f"conta: {conta.usadas} + {VAGAS_POR_TABELA * conta.novas} = {conta.depois} de {conta.limite}; "
                  f"sobram {conta.livres}")
    if conta.depois > conta.limite:
        problemas.append(f"a conta não cabe: {conta.depois} de {conta.limite}")
    elif conta.livres < FOLGA_NA_CONTA:
        problemas.append(f"a conta fica sem folga: sobram {conta.livres}, o mínimo é {FOLGA_NA_CONTA}")
    return linhas, problemas
