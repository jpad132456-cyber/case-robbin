"""A lista de revisão: as análises marcadas, e a escolha do dono da política (C1, plano 5.8).

    uv run python -m fluxo.revisao dev [--origem api|simulado|claude_code] [--escolher]

Uma análise entra na lista quando o juiz apontou algo que poderia mudar a
decisão (ou um ponto da D17), quando a IA mudou a decisão do motor (ou uma
trava cortou a proposta dela) ou quando havia um sinal contra e a decisão
ficou igual à do motor, com o motivo e o antes e o depois.
A decisão já valeu (o vendedor recebeu a resposta); a revisão é depois.

Com `--escolher`, para cada análise ainda sem escolha, o dono da política
escolhe: aceitar, reescrever o texto, mudar a decisão ou mandar ao analista. A
escolha é gravada num arquivo novo ao lado da execução
(`<execução>.revisao_<carimbo>.json`), com data e hora; nada é sobrescrito.
Mudar a decisão é uma intervenção humana, contada à parte na fase 8.
"""

import argparse
import json
import sys
from datetime import UTC, datetime
from pathlib import Path

RAIZ = Path(__file__).resolve().parent.parent
ESCOLHAS = {"1": "aceitar", "2": "reescrever o texto", "3": "mudar a decisão", "4": "mandar ao analista"}


def pasta_da_origem(origem: str) -> Path:
    return RAIZ / "saidas" if origem == "api" else RAIZ / "saidas" / origem


def marcadas(ambiente: str, origem: str = "api") -> list[tuple[Path, dict, list[Path]]]:
    """(arquivo, saída, escolhas já gravadas) de cada análise marcada para revisão."""
    pasta = pasta_da_origem(origem)
    saida = []
    for arquivo in sorted(pasta.glob("*/*.json")):
        if arquivo.name.endswith(".parcial.json") or ".revisao_" in arquivo.name or arquivo.parent.name == "rodadas":
            continue
        dados = json.loads(arquivo.read_text(encoding="utf-8"))
        if dados.get("ambiente") != ambiente or not (dados.get("revisao") or {}).get("marcada"):
            continue
        escolhas = sorted(arquivo.parent.glob(f"{dados['execucao']}.revisao_*.json"))
        saida.append((arquivo, dados, escolhas))
    return saida


def gravar_escolha(arquivo: Path, execucao: str, escolha: str, nota: str, nova_decisao: str | None) -> Path:
    carimbo = datetime.now(UTC).strftime("%Y%m%dT%H%M%S%fZ")
    destino = arquivo.parent / f"{execucao}.revisao_{carimbo}.json"
    destino.write_text(json.dumps({"execucao": execucao, "data_hora": datetime.now(UTC).isoformat(),
                                   "quem": "dono da política", "escolha": escolha, "nota": nota,
                                   "nova_decisao": nova_decisao,
                                   "intervencao_humana": escolha in ("mudar a decisão", "mandar ao analista")},
                                  ensure_ascii=False, indent=1), encoding="utf-8")
    return destino


def mostrar(dados: dict, escolhas: list[Path]) -> str:
    r = dados["revisao"]
    linhas = [f"## {dados['pedido_id']} ({dados['execucao']})",
              f"Motivos: {', '.join(r['motivos'])}",
              f"Antes (motor): {r['antes']}", f"Depois (final): {r['depois']}"]
    linhas += [f"- mudou: {m}" for m in r.get("o_que_mudou", [])]
    linhas += [f"- sinal contra {b['id']}: {b.get('veredito') or 'sem resposta'}"
               f"{' que ' + b['mesmo_fato_que'] if b.get('mesmo_fato_que') else ''}. {b.get('motivo') or ''}".rstrip()
               for b in r.get("sinais_contra", [])]
    linhas += [f"- juiz ({p['tipo']}{', pode mudar a decisão' if p.get('pode_mudar_a_decisao') else ''}): "
               f"{p['problema']} — sugestão: {p['sugestao']} [trecho: {p['trecho']}]"
               for p in r.get("pontos_do_juiz", [])]
    if escolhas:
        ultima = json.loads(escolhas[-1].read_text(encoding="utf-8"))
        linhas.append(f"Escolha já gravada: {ultima['escolha']} em {ultima['data_hora']}")
    return "\n".join(linhas)


def main() -> int:
    parser = argparse.ArgumentParser(
        description="A lista de revisão (juiz, IA diferente do motor e sinal contra mantido).")
    parser.add_argument("ambiente", choices=["dev", "staging", "prod"])
    parser.add_argument("--origem", choices=["api", "simulado", "claude_code"], default="api")
    parser.add_argument("--escolher", action="store_true", help="escolher, no terminal, o que fazer com cada uma")
    args = parser.parse_args()
    lista = marcadas(args.ambiente, args.origem)
    print(f"{len(lista)} análises marcadas para revisão ({args.ambiente}, {args.origem}).\n")
    for arquivo, dados, escolhas in lista:
        print(mostrar(dados, escolhas) + "\n")
        if args.escolher and not escolhas:
            opcao = input("1 aceitar, 2 reescrever o texto, 3 mudar a decisão, 4 mandar ao analista, "
                          "Enter pula: ").strip()
            if opcao in ESCOLHAS:
                nota = input("Nota (o motivo, ou o texto novo): ").strip()
                nova = input("Nova decisão: ").strip() if opcao == "3" else None
                print(f"Gravado: {gravar_escolha(arquivo, dados['execucao'], ESCOLHAS[opcao], nota, nova).name}\n")
    return 0


if __name__ == "__main__":
    sys.exit(main())
