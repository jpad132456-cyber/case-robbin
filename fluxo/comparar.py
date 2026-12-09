"""Compara duas rodadas, pedido a pedido (por exemplo, a verificação pela API e pelo Claude Code).

    uv run python -m fluxo.comparar dev                          # a última pela API × a última pelo Claude Code
    uv run python -m fluxo.comparar dev --a api --b simulado     # outras origens
    uv run python -m fluxo.comparar --pastas <rodada_a> <rodada_b>

Compara só os pedidos que estão nas duas rodadas. "Igual" quer dizer a mesma
decisão, o mesmo valor e o mesmo prazo. Mostra também se a análise foi marcada
para revisão e o custo de cada lado.

Serve para saber se o Claude Code reproduz a API o bastante para desenvolver
por ele (C27). O que passa pelo Claude Code nunca entra em resultado: lá o custo
é só o equivalente na API, e a medição (fase 8) é pela API.
"""

import argparse
import json
import sys
from pathlib import Path

RAIZ = Path(__file__).resolve().parent.parent
ORIGENS = ("api", "claude_code", "simulado")


def pasta_da_origem(origem: str) -> Path:
    return RAIZ / "saidas" if origem == "api" else RAIZ / "saidas" / origem


def ultima_rodada(ambiente: str, origem: str) -> Path | None:
    rodadas = sorted((pasta_da_origem(origem) / "rodadas").glob(f"{ambiente}_*"))
    return rodadas[-1] if rodadas else None


def ler_rodada(pasta: Path) -> dict[str, dict]:
    """Pedido → o que importa da execução (lida do arquivo dela, ao lado das rodadas)."""
    resumo = json.loads((pasta / "resumo.json").read_text(encoding="utf-8"))
    raiz_da_origem = pasta.parent.parent
    saida = {}
    for e in resumo["execucoes"]:
        linha = {"estado": e["estado"], "decisao": e.get("decisao"), "por": e.get("por"), "valor": None,
                 "prazo_dias": None, "numero_de_parcelas": None, "marcada": bool(e.get("revisao")), "custo_usd": e.get("custo_usd") or 0,
                 "chamadas": e.get("chamadas") or 0}
        if e.get("execucao"):
            arquivo = raiz_da_origem / e["execucao"].split("_")[0] / f"{e['execucao']}.json"
            if arquivo.exists():
                final = json.loads(arquivo.read_text(encoding="utf-8")).get("decisao") or {}
                linha.update(valor=final.get("valor"), prazo_dias=final.get("prazo_dias"),
                             numero_de_parcelas=final.get("numero_de_parcelas"))
        saida[e["pedido_id"]] = linha
    return saida


def _valor(v) -> str:
    return "—" if v is None else f"{float(v):.2f}"


def comparar(a: dict[str, dict], b: dict[str, dict]) -> tuple[list[dict], list[str], list[str]]:
    """As linhas dos pedidos em comum e os pedidos que só uma rodada tem."""
    linhas = []
    for pedido in sorted(set(a) & set(b)):
        x, y = a[pedido], b[pedido]
        chave = lambda r: (r["decisao"], _valor(r["valor"]), r["prazo_dias"], r.get("numero_de_parcelas"))
        igual = chave(x) == chave(y)
        linhas.append({"pedido_id": pedido, "igual": igual, "a": x, "b": y})
    return linhas, sorted(set(a) - set(b)), sorted(set(b) - set(a))


def em_texto(linhas, so_a, so_b, nome_a: str, nome_b: str) -> str:
    iguais = sum(1 for l in linhas if l["igual"])
    texto = [f"# {nome_a} × {nome_b}", "",
             f"- Pedidos em comum: {len(linhas)}; decisão, valor, prazo e número de parcelas iguais em {iguais}.",
             f"- Custo dos pedidos em comum: US$ {sum(l['a']['custo_usd'] for l in linhas):.4f} × "
             f"US$ {sum(l['b']['custo_usd'] for l in linhas):.4f} (fora da API, o custo é só o equivalente)."]
    lista = lambda xs: "—" if not xs else ", ".join(xs) if len(xs) <= 10 else f"{len(xs)} pedidos"
    if so_a or so_b:
        texto.append(f"- Só em {nome_a}: {lista(so_a)}. Só em {nome_b}: {lista(so_b)}.")
    texto += ["", f"| Pedido | Igual | {nome_a} | {nome_b} | Revisão ({nome_a} / {nome_b}) |", "|---|---|---|---|---|"]
    for l in linhas:
        lado = lambda r: (f"{r['decisao'] or r['estado']} {_valor(r['valor'])} {r['prazo_dias'] or ''}"
                          + (f" em {r['numero_de_parcelas']}×" if r.get("numero_de_parcelas") else "")).strip()
        texto.append(f"| {l['pedido_id']} | {'sim' if l['igual'] else '**não**'} | {lado(l['a'])} | {lado(l['b'])} | "
                     f"{'sim' if l['a']['marcada'] else 'não'} / {'sim' if l['b']['marcada'] else 'não'} |")
    return "\n".join(texto) + "\n"


def main() -> int:
    parser = argparse.ArgumentParser(description="Compara duas rodadas, pedido a pedido.")
    parser.add_argument("ambiente", nargs="?", default="dev", choices=["dev", "staging"])
    parser.add_argument("--a", default="api", choices=ORIGENS)
    parser.add_argument("--b", default="claude_code", choices=ORIGENS)
    parser.add_argument("--pastas", nargs=2, metavar=("RODADA_A", "RODADA_B"), help="duas pastas de rodada")
    args = parser.parse_args()
    if args.pastas:
        pasta_a, pasta_b = (Path(p) for p in args.pastas)
    else:
        pasta_a, pasta_b = ultima_rodada(args.ambiente, args.a), ultima_rodada(args.ambiente, args.b)
    if pasta_a is None or pasta_b is None:
        falta = args.a if pasta_a is None else args.b
        print(f"Nenhuma rodada de {args.ambiente} por {falta}. Rode antes: uv run rodar.py {args.ambiente} "
              f"--verificacao{'' if falta == 'api' else ' --' + falta.replace('_', '-').replace('simulado', 'simulada')}")
        return 2
    linhas, so_a, so_b = comparar(ler_rodada(pasta_a), ler_rodada(pasta_b))
    print(f"A: {pasta_a.relative_to(RAIZ) if pasta_a.is_relative_to(RAIZ) else pasta_a}")
    print(f"B: {pasta_b.relative_to(RAIZ) if pasta_b.is_relative_to(RAIZ) else pasta_b}\n")
    nome = lambda pasta, origem: ("api" if pasta.parent.parent.name == "saidas" else pasta.parent.parent.name) \
        if args.pastas else origem
    print(em_texto(linhas, so_a, so_b, nome(pasta_a, args.a), nome(pasta_b, args.b)))
    return 0


if __name__ == "__main__":
    sys.exit(main())
