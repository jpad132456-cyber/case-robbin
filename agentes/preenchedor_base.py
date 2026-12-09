"""O preenchedor da base (D26): pede o de-para à IA, uma vez por versão da base.

Tarefa `preenchedor_base` na configuração (Sonnet 5.5, reserva Opus 5.5).
Recebe o formato interno (o contrato) e o perfil bruto; devolve um `DePara`
(preenchimento/de_para.py), que o Python confere e aplica.
"""

import json

from agentes import ler_prompt
from ia.porta import Contexto, Porta, Resposta
from motor.contrato import Contrato
from preenchimento.de_para import DePara, e_ligacao_calculada
from preenchimento.perfil import Perfil, texto_do_perfil

TAREFA = "preenchedor_base"


def descrever_contrato(contrato: Contrato, so_estas: list[str] | None = None) -> str:
    """O formato interno em JSON compacto: o que o preenchedor e o revisor precisam saber.

    Com `so_estas`, só essas tabelas e as listas que elas usam (um pedaço do de-para).
    """
    tabelas = []
    usadas: set[str] = set()
    for t in contrato.tabelas:
        if so_estas is not None and t.nome not in so_estas:
            continue
        usadas |= {c.lista for c in t.colunas if c.lista}
        colunas = []
        for c in t.colunas:
            coluna = {"coluna": c.nome, "tipo": c.tipo.value, "significado": c.significado,
                      "pode_ficar_vazia": c.vazio is not None}
            if c.unidade:
                coluna["unidade"] = c.unidade
            if c.lista:
                coluna["lista"] = c.lista
            if c.liga_a:
                coluna["liga_a"] = c.liga_a
            if e_ligacao_calculada(f"{t.nome}.{c.nome}", contrato):
                coluna["ligacao_por_codigo_calculado"] = True
            colunas.append(coluna)
        tabela = {"tabela": t.nome, "cada_linha": t.cada_linha, "colunas": colunas}
        if t.arquivo_separado:
            tabela["arquivo_separado"] = True
        tabelas.append(tabela)
    listas = {nome: [{"codigo": v.codigo, "significado": v.significado} for v in valores]
              for nome, valores in contrato.listas.items() if so_estas is None or nome in usadas}
    return json.dumps({"tabelas": tabelas, "listas": listas}, ensure_ascii=False)


def montar_entrada(contrato: Contrato, perfil: Perfil, nota: str | None, tabelas: list[str] | None = None,
                   ligacoes: list[dict] | None = None, orientacoes: list[str] | None = None) -> str:
    """A entrada de um pedido. Com `tabelas`, é um pedaço do de-para: só essas tabelas;
    `ligacoes` diz de onde vêm as chaves das tabelas dos outros pedaços (feitos antes ou salvos);
    `orientacoes`, o que o dono dos dados respondeu sobre o significado desta base."""
    partes = []
    if tabelas is not None:
        partes += ["<pedaco>", "Este pedido cobre só estas tabelas do formato interno: " + ", ".join(tabelas)
                   + ". As outras são pedidas à parte; não as inclua.", "</pedaco>"]
    partes += [
        "<formato_interno>", descrever_contrato(contrato, tabelas), "</formato_interno>",
        "<perfil_da_base_bruta>", texto_do_perfil(perfil), "</perfil_da_base_bruta>",
    ]
    if orientacoes:
        partes += ["<orientacoes_do_dono_dos_dados>", "\n".join(f"- {o}" for o in orientacoes),
                   "</orientacoes_do_dono_dos_dados>"]
    if ligacoes:
        partes += ["<ligacoes_ja_decididas>", json.dumps(ligacoes, ensure_ascii=False), "</ligacoes_ja_decididas>"]
    if nota:
        partes += ["<nota_da_rodada_anterior>", nota, "</nota_da_rodada_anterior>"]
    return "\n".join(partes)


def pedir(porta: Porta, contrato: Contrato, perfil: Perfil, contexto: Contexto,
          nota: str | None = None, tabelas: list[str] | None = None, ligacoes: list[dict] | None = None,
          orientacoes: list[str] | None = None) -> Resposta:
    """Uma chamada. Pode lançar SemIA (a base espera, D25) ou OrcamentoEstourado."""
    entrada = montar_entrada(contrato, perfil, nota, tabelas, ligacoes, orientacoes)
    return porta.gerar(TAREFA, ler_prompt(TAREFA), entrada, DePara, contexto)
