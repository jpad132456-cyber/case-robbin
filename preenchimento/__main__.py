"""Comando da preparação do de-para (porta B, D26).

    uv run python -m preenchimento dev --claude-code   (o caminho de dev, sem cobrar a API)
    uv run --env-file .env python -m preenchimento dev  (pela API)
    ... --sem-opus   (nenhuma chamada ao Opus, nem como reserva: a revisão espera)
    ... --opus-so-na-revisao   (o Opus só como revisor da base; nunca como preenchedor)
    ... --respostas-por-arquivo PASTA   (as perguntas vão para PASTA/pergunta.json e
        a resposta vem de PASTA/resposta.txt: para rodar sem ninguém no terminal)

O de-para é pedido em pedaços, um grupo de tabelas por vez (preparacao.PEDACOS).
Cada pedaço pronto fica salvo em lakehouse/<ambiente>/pedacos_<impressão>/ e não
é pedido de novo: rodar outra vez continua de onde parou.

Lê o conjunto da base do ambiente (config/<ambiente>.yml, caminhos.base),
faz o perfil, pede o de-para, aplica, confere, pede a revisão e, se houver
dúvida, pergunta no terminal. O `preparar.py` da fase 5 vai chamar este passo.
"""

import argparse
import json
import sys

from ia.porta import Porta
from pathlib import Path

from preenchimento.perfil import ErroDeLeitura
from preenchimento.preparacao import ErroDePreparacao, por_arquivo, preparar_de_para, terminal, ultima_revisao

OPUS = "claude-opus-5-5"
REVISOR = "revisor_base"  # o nível da rota do revisor da base (config/<ambiente>.yml)


def main() -> int:
    parser = argparse.ArgumentParser(description="Prepara o de-para da base de um ambiente (D26).")
    parser.add_argument("ambiente", choices=["dev", "staging", "prod"])
    grupo = parser.add_mutually_exclusive_group()
    grupo.add_argument("--claude-code", action="store_true", help="em dev e staging: pelo Claude Code (assinatura, C27)")
    grupo.add_argument("--simulada", action="store_true", help="só em dev: provedor simulado, nunca aprova (C26)")
    opus = parser.add_mutually_exclusive_group()
    opus.add_argument("--sem-opus", action="store_true",
                      help="não chama o Opus nem como reserva; sem revisor de outro modelo, a revisão espera")
    opus.add_argument("--opus-so-na-revisao", action="store_true",
                      help="o Opus só na revisão da base; o preenchedor fica sem ele, nem como reserva")
    parser.add_argument("--respostas-por-arquivo", metavar="PASTA",
                        help="pergunta em PASTA/pergunta.json e lê a resposta de PASTA/resposta.txt")
    pedaco = parser.add_mutually_exclusive_group()
    pedaco.add_argument("--ate-o-pedaco", type=int, metavar="N",
                        help="pede só os pedaços até o número N e para (os prontos ficam salvos)")
    pedaco.add_argument("--so-o-pedaco", type=int, metavar="N",
                        help="pede só o pedaço N e para (para pedir dois pedaços ao mesmo tempo, em dois terminais)")
    parser.add_argument("--com-a-nota-da-revisao", action="append", metavar="REGISTRO", default=[],
                        help="o pedaço pedido leva a nota da última revisão deste registro gravado (pode repetir)")
    parser.add_argument("--revisar-so-o-pedaco", type=int, metavar="N",
                        help="o revisor olha só as tabelas do pedaço N (os outros já revisados) e os códigos da IA de todos")
    args = parser.parse_args()
    revisoes = []
    for caminho in args.com_a_nota_da_revisao:
        gravado = json.loads(Path(caminho).read_text(encoding="utf-8"))
        revisao = ultima_revisao(gravado)
        if revisao is None:
            print(f"O registro {caminho} não tem revisão.")
            return 2
        revisoes.append(revisao)
    try:
        porta = Porta(args.ambiente, claude_code=args.claude_code, simulada=args.simulada,
                      sem_modelos=frozenset({OPUS}) if args.sem_opus or args.opus_so_na_revisao else frozenset(),
                      liberados_nos_niveis=frozenset({REVISOR}) if args.opus_so_na_revisao else frozenset())
        interacao = por_arquivo(Path(args.respostas_por_arquivo)) if args.respostas_por_arquivo else terminal()
        desfecho = preparar_de_para(args.ambiente, porta, interacao, ate_o_pedaco=args.ate_o_pedaco,
                                    so_o_pedaco=args.so_o_pedaco, revisar_so_o_pedaco=args.revisar_so_o_pedaco,
                                    revisoes_anteriores=revisoes)
    except (ErroDePreparacao, ErroDeLeitura) as erro:
        print(f"Não deu para começar: {erro}")
        return 2
    print(f"\nDesfecho: {desfecho.estado}" + (f" ({desfecho.caminho})" if desfecho.caminho else ""))
    return 0 if desfecho.estado in ("aprovado", "ja_aprovado") else 1


if __name__ == "__main__":
    sys.exit(main())
