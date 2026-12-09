"""Uma análise de um pedido da base (fase 7).

    uv run analisar.py <ambiente> <pedido> [--claude-code | --simulada] [--responder]
    uv run analisar.py <ambiente> --retomar <execução> [--responder]

- Sem opção, a IA é a da API (custa: diga o custo ao dono do projeto antes).
  `--claude-code` usa a assinatura (dev e staging); `--simulada`, o provedor
  simulado (só dev, sem IA: só para o encanamento). Nada fora da API entra em
  resultado, e a saída vai para saidas/simulado/ ou saidas/claude_code/.
- `--responder`: você responde no terminal como o vendedor (as perguntas da
  porta A, a autorização dos casos de borda e o comprovante), mesmo com a
  espera desligada.
- `--retomar <execução>`: continua uma análise parada em AGUARDANDO_IA ou
  FALTA_DADO, do ponto em que parou, pela mesma origem em que ela começou (a
  execução do Claude Code continua pelo Claude Code, sem precisar da opção; uma
  opção diferente da origem é recusada). Se a base mudou, começa uma execução nova.
- prod é recusado até a rodada final (D8).
"""

import argparse
import json
import sys

from carga.ouro_local import CopiaDeOutraVersao
from fluxo import orquestrador
from ia.adaptadores import claude_code as adaptador_claude_code
from motor import ficha as modulo_ficha
from preenchimento.entrada import responder_no_terminal

AMBIENTES = ("dev", "staging")


def main() -> int:
    parser = argparse.ArgumentParser(description="Uma análise de crédito (fase 7).")
    parser.add_argument("ambiente", choices=["dev", "staging", "prod"])
    parser.add_argument("pedido", nargs="?")
    parser.add_argument("--claude-code", action="store_true", help="pela assinatura do Claude Code (C27)")
    parser.add_argument("--simulada", action="store_true", help="provedor simulado, sem IA (só dev)")
    parser.add_argument("--responder", action="store_true", help="você responde no terminal como vendedor")
    parser.add_argument("--retomar", metavar="EXECUCAO", help="continua uma execução parada")
    args = parser.parse_args()
    if args.ambiente not in AMBIENTES:
        print("prod é recusado até a rodada final (D8).")
        return 2
    if bool(args.pedido) == bool(args.retomar):
        print("Diga o pedido ou --retomar <execução> (um dos dois).")
        return 2
    try:
        modulo_ficha.conferir_copia(args.ambiente)
    except (CopiaDeOutraVersao, FileNotFoundError) as erro:
        print(f"A cópia local do ouro não serve: {erro}. Rode antes: uv run preparar.py {args.ambiente}")
        return 2
    simulada, claude_code = args.simulada, args.claude_code
    if args.retomar:
        try:
            parcial = orquestrador.achar_parcial(args.retomar)
        except FileNotFoundError as erro:
            print(erro)
            return 2
        parado = json.loads(parcial.read_text(encoding="utf-8"))
        origem = parado.get("origem", "api")
        pedida = "simulado" if simulada else "claude_code" if claude_code else None
        if pedida and pedida != origem:
            print(f"A execução começou por {origem}: retome sem a opção (ela segue por {origem}).")
            return 2
        simulada, claude_code = origem == "simulado", origem == "claude_code"
    if claude_code and adaptador_claude_code.comando() is None:
        print("O comando `claude` não foi achado (nem no PATH nem em ~/.local/bin): instale o Claude Code.")
        return 2
    amb = orquestrador.abrir_ambiente(args.ambiente, simulada=simulada, claude_code=claude_code,
                                      responder=responder_no_terminal if args.responder else None)
    if args.retomar:
        try:
            analise = orquestrador.Analise.retomar(amb, parcial)
        except orquestrador.BaseMudou as erro:
            print(f"A base mudou ({erro}): começa uma execução nova.")
            analise = orquestrador.Analise(amb, parado["pedido_id"])
        saida = analise.rodar()
    else:
        saida = orquestrador.analisar(amb, args.pedido)
    final = saida["decisao"] or {}
    print(f"{saida['pedido_id']}: {saida['estado']} — {final.get('decisao', '—')} ({final.get('por', '—')})")
    print(f"Ao vendedor: {saida['mensagem_ao_vendedor']}")
    if saida.get("parecer_em_texto"):
        print("\n" + saida["parecer_em_texto"])
    if (saida.get("revisao") or {}).get("marcada"):
        print(f"\nMarcada para revisão: {', '.join(saida['revisao']['motivos'])}")
    print(f"\nCusto: US$ {saida['custo_usd']:.4f} em {saida['chamadas']} chamadas; tempo {saida['tempo_s']} s"
          + {"api": "", "claude_code": " (claude_code: fora da API, com os mesmos modelos; custo equivalente, não cobrado, C27)"}
            .get(saida["origem"], f" ({saida['origem']}: simulado, nunca entra em resultado)"))
    print(f"Execução: {saida['execucao']}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
