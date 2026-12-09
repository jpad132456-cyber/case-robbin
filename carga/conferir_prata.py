"""Confere o ouro baixado contra o que o Python gerou com o de-para (C28).

O de-para roda no Python, e o resultado sobe para a prata, que o confere de
novo com as expectativas. Aqui se fecha a conta, linha por linha: cada linha
que o Python gerou está

- no ouro, com os mesmos valores (lidos de volta da cópia local, com os
  mesmos tipos), ou
- na quarentena, recusada por uma expectativa, com o motivo, ou
- fora por ser repetida por inteiro numa tabela de chave única (fica uma
  vez só).

Uma linha da base pode virar várias no de-para (as atividades de um
estabelecimento): a conta é feita por linha da base, com todas as que saíram dela.

E a quarentena do de-para no Databricks tem as mesmas linhas que o Python
recusou. Qualquer outra coisa é uma diferença, dita em frase.
"""

import sqlite3
from collections import Counter, defaultdict
from dataclasses import dataclass, field
from pathlib import Path

from carga import ouro_local
from motor.contrato import Contrato
from preenchimento.aplicar import Resultado

QUARENTENA_DA_BASE = "_quarentena_base"


@dataclass
class Conta:
    tabela: str
    do_python: int = 0
    no_ouro: int = 0
    na_quarentena: int = 0
    repetidas: int = 0
    problemas: list[str] = field(default_factory=list)


def _chave(linha: dict) -> tuple:
    """De onde a linha veio na base. Não é única: uma linha da base pode virar várias."""
    return linha["_arquivo"], linha["_parte"], linha["_linha"]


def _do_python(resultado: Resultado, tabela: str, nomes: list[str]) -> dict[tuple, Counter]:
    """Linha da base → as linhas que o de-para gerou dela (valores na ordem de `nomes`, com quantas vezes)."""
    origem = {(c.tabela, c.parte): c.arquivo for c in resultado.contagens}
    saida: dict[tuple, Counter] = defaultdict(Counter)
    for s in resultado.tabelas.get(tabela, []):
        saida[(origem[(tabela, s.parte)], s.parte, s.linha)][tuple(s.valores[n] for n in nomes)] += 1
    return saida


def _tem_tabela(banco: sqlite3.Connection, tabela: str) -> bool:
    return banco.execute("SELECT 1 FROM _colunas WHERE tabela = ? LIMIT 1", (tabela,)).fetchone() is not None


def _total(grupos: dict[tuple, Counter]) -> int:
    return sum(sum(c.values()) for c in grupos.values())


def conferir(resultado: Resultado, contrato: Contrato, arquivo: Path) -> tuple[list[Conta], list[str]]:
    """As contas de cada tabela e as diferenças da quarentena do de-para.

    Para cada linha da base, compara as linhas que o de-para gerou dela com as
    que chegaram ao ouro (como conjuntos com repetição). A que falta no ouro
    precisa estar na quarentena ou ser uma repetida por inteiro numa tabela de
    chave única.
    """
    banco = ouro_local._abrir("", arquivo)
    try:
        quarentena = ouro_local._ler(banco, QUARENTENA_DA_BASE, {}) if _tem_tabela(banco, QUARENTENA_DA_BASE) else []
        contas = []
        for tabela in contrato.tabelas:
            nomes = [c.nome for c in tabela.colunas]
            conta = Conta(tabela.nome)
            esperado = _do_python(resultado, tabela.nome, nomes)
            no_ouro: dict[tuple, Counter] = defaultdict(Counter)
            if _tem_tabela(banco, tabela.nome):
                for linha in ouro_local.sem_a_copia_por_lojista(ouro_local._ler(banco, tabela.nome, {}), nomes):
                    no_ouro[_chave(linha)][tuple(linha[n] for n in nomes)] += 1
            recusadas = Counter(_chave(q) for q in quarentena
                                if q["tabela"] == tabela.nome and q["onde"] == "expectativa")
            conta.do_python, conta.no_ouro = _total(esperado), _total(no_ouro)
            conta.na_quarentena = sum(recusadas.values())
            tem_unica = any(c.unica for c in tabela.colunas)
            guardadas = {valores for c in no_ouro.values() for valores in c} if tem_unica else set()
            for chave, geradas in esperado.items():
                chegaram = no_ouro.get(chave, Counter())
                faltam, sobram = geradas - chegaram, chegaram - geradas
                if sobram:
                    if sum(faltam.values()) == 1 and sum(sobram.values()) == 1:
                        [antes], [depois] = faltam, sobram
                        diferentes = [n for n, a, b in zip(nomes, antes, depois) if a != b]
                        conta.problemas.append(f"{tabela.nome}: a linha {chave} chegou diferente em {diferentes}")
                    else:
                        conta.problemas.append(f"{tabela.nome}: a linha {chave} chegou com "
                                               f"{sum(sobram.values())} linha(s) que o Python não gerou")
                    continue
                sobra_na_quarentena = recusadas.get(chave, 0)
                for valores, vezes in faltam.items():
                    for _ in range(vezes):
                        if sobra_na_quarentena:
                            sobra_na_quarentena -= 1
                        elif valores in guardadas:
                            conta.repetidas += 1
                        else:
                            conta.problemas.append(
                                f"{tabela.nome}: a linha {chave} não está no ouro nem na quarentena")
                if sobra_na_quarentena:
                    conta.problemas.append(f"{tabela.nome}: a linha {chave} tem {sobra_na_quarentena} recusa(s) "
                                           "na quarentena a mais do que falta no ouro")
            sobrando = sorted(set(no_ouro) - set(esperado))
            if sobrando:
                conta.problemas.append(f"{tabela.nome}: {len(sobrando)} linha(s) no ouro que o Python não gerou, "
                                       f"como {sobrando[0]}")
            contas.append(conta)
        do_de_para = sum(1 for q in quarentena if q["onde"] == "de-para")
        problemas = []
        if do_de_para != len(resultado.quarentena):
            problemas.append(f"quarentena do de-para: o Python recusou {len(resultado.quarentena)} linha(s), "
                             f"o Databricks tem {do_de_para}")
        return contas, problemas
    finally:
        banco.close()
