"""N análises ao mesmo tempo (plano, 5.9; fase 7).

    uv run rodar.py <ambiente> [--pedido PED ... | --verificacao] [--claude-code | --simulada]

- `--verificacao`: os 6 pedidos de dev que conferem a fase 7 de ponta a ponta,
  um por caminho (regra dura, analista, leitura da conversa e três com
  agentes). Pela API custa ~US$ 0,90; com `--claude-code`, gasta a assinatura
  (37 chamadas, 2 por vez: ~10 a 20 minutos). Compare depois com
  `uv run python -m fluxo.comparar dev`.

- Até `limites.analises_simultaneas` análises juntas (threads da biblioteca
  padrão, C5, C7), cada uma com o seu orquestrador; a cópia do ouro é lida uma
  vez e dividida (só leitura); o orçamento e a telemetria são compartilhados,
  com trava.
- O erro de uma análise não derruba as outras: fica na trilha dela, e ela vai
  ao analista.
- Grava um resumo da rodada em saidas/<origem>/rodadas/<ambiente>_<carimbo>/
  (resumo.md e resumo.json). Ninguém responde como vendedor na rodada: com a
  espera desligada, o "sem resposta" é na hora; religada, a análise para em
  FALTA_DADO e retoma com `analisar.py --retomar`.
- prod fica para depois da entrega (D8 revista).

O benchmark da fase 8 (os casos-chave de `avaliacao/benchmark.yml`):

    uv run rodar.py staging --benchmark --continuar --claude-code
    uv run rodar.py staging --benchmark --estabilidade --claude-code

- `--continuar` pula o pedido que já tem execução GRAVADA na versão atual
  (programa e base, `fluxo.trilha.versoes`), retoma o que parou em
  AGUARDANDO_IA (a cota acabou, D25) e começa os outros. A mesma linha, rodada
  de novo, continua de onde parou.
- `--estabilidade` (D21) só começa quando todos os pedidos do ambiente têm
  execução gravada; escolhe 8 do benchmark que passaram pelos agentes, 2 por
  categoria de partida, e sorteia mais 4 fora do benchmark, entre os que
  passaram pelos agentes (D21 revista: os 8 são casos difíceis). Roda cada um
  até ter 3 execuções gravadas; o que já tem 3 é pulado.
- `--juntar-com api` (ou `claude_code`): conta como feitas também as execuções
  gravadas pela outra origem (mesmos modelos e mesmo fluxo, C27). Assim o
  benchmark começado pela API termina pelo Claude Code sem refazer nada:

    uv run rodar.py staging --benchmark --continuar --claude-code --juntar-com api
    uv run rodar.py staging --benchmark --estabilidade --claude-code --juntar-com api

  O que parou em AGUARDANDO_IA só é retomado pela origem em que começou (C33).
  Vale também fora do benchmark, para o ambiente inteiro:

    uv run rodar.py staging --continuar --claude-code --juntar-com api
"""

import argparse
import json
import sys
import traceback
from collections import Counter
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path

from avaliacao import benchmark
from avaliacao import saidas as saidas_gravadas
from carga.ouro_local import CopiaDeOutraVersao
from fluxo import orquestrador
from ia.adaptadores import claude_code as adaptador_claude_code
from motor import ficha as modulo_ficha

AMBIENTES = ("dev", "staging")
# Os pedidos de dev que conferem a fase 7, um por caminho (rodada de 2026-12-08).
VERIFICACAO = {
    "PED0018431": "regra dura: recusa sem IA",
    "PED0018407": "o Python manda ao analista depois da leitura da conversa",
    "PED0018425": "sem valor e prazo na base: a leitura da conversa completa o pedido",
    "PED0018570": "bom pagador: agentes, Decisor e juiz",
    "PED0018580": "sem histórico na distribuidora, caso de borda",
    "PED0018696": "dois sinais de fraude (o mesmo fato): o Decisor manda ao analista",
}


def uma(amb, tarefa: str | tuple[str, Path]) -> dict:
    """Uma análise: nova (o id do pedido) ou retomada ((id, arquivo parado))."""
    pedido_id = tarefa if isinstance(tarefa, str) else tarefa[0]
    try:
        if isinstance(tarefa, str):
            return orquestrador.analisar(amb, pedido_id)
        try:
            return orquestrador.Analise.retomar(amb, tarefa[1]).rodar()
        except orquestrador.BaseMudou:
            return orquestrador.analisar(amb, pedido_id)
    except Exception as erro:  # isolamento: a rodada segue
        return {"pedido_id": pedido_id, "estado": "ERRO", "erro": f"{type(erro).__name__}: {erro}",
                "detalhe": traceback.format_exc(limit=8), "decisao": {}, "custo_usd": 0, "chamadas": 0}


def rodar(amb, tarefas: list) -> list[dict]:
    if not tarefas:
        return []
    simultaneas = amb.porta.config.ambiente.limites.analises_simultaneas
    with ThreadPoolExecutor(max_workers=max(1, min(simultaneas, len(tarefas)))) as threads:
        return list(threads.map(lambda t: uma(amb, t), tarefas))


def _feitas(amb, versao: dict, juntar: tuple[str, ...]) -> dict[str, list[dict]]:
    """As execuções GRAVADAS na versão atual: as desta origem e as das origens juntadas."""
    pastas = [amb.pasta(), *(saidas_gravadas.pasta_da_origem(o) for o in juntar)]
    return saidas_gravadas.juntas(pastas, amb.nome, versao)


def a_continuar(amb, pedidos: list[str], vezes: int = 1, juntar: tuple[str, ...] = ()) -> tuple[list, list[str]]:
    """O que falta para cada pedido ter `vezes` execuções GRAVADAS na versão atual.

    Retoma a execução parada em AGUARDANDO_IA (se houver, só desta origem, C33)
    e começa as que faltarem. Com `juntar`, as execuções gravadas por essas
    outras origens também contam. Devolve as tarefas e os pedidos já completos (pulados).
    """
    pasta, versao = amb.pasta(), saidas_gravadas.versao_atual(amb)
    feitas = _feitas(amb, versao, juntar)
    paradas = saidas_gravadas.paradas(pasta, amb.nome, versao)
    tarefas, completos = [], []
    for p in pedidos:
        faltam = vezes - len(feitas.get(p, []))
        if faltam <= 0:
            completos.append(p)
            continue
        if p in paradas:
            tarefas.append((p, paradas[p]))
            faltam -= 1
        tarefas += [p] * faltam
    return tarefas, completos


def a_repetir(amb, pedidos: list[str], juntar: tuple[str, ...] = (),
              todos: list[str] | None = None) -> tuple[list[str], list[str]]:
    """Os pedidos do teste de estabilidade (D21) e os ainda sem execução gravada.

    `pedidos`: o benchmark, de onde saem 8. Com `todos` (os pedidos do ambiente),
    mais os sorteados fora do benchmark (D21 revista), que só saem com o
    ambiente inteiro gravado: o sorteio depende de todos terem rodado.
    """
    versao = saidas_gravadas.versao_atual(amb)
    feitas = _feitas(amb, versao, juntar)
    pendentes = [p for p in dict.fromkeys([*pedidos, *(todos or [])]) if p not in feitas]
    if pendentes:
        return [], pendentes
    escolhidos = benchmark.para_estabilidade({p: feitas[p][-1] for p in pedidos}, versao["base"])
    if todos is not None:
        escolhidos += benchmark.da_carteira({p: feitas[p][-1] for p in todos}, versao["base"], fora=pedidos)
    return escolhidos, []


def resumo(saidas: list[dict], amb) -> tuple[str, dict]:
    estados = Counter(s["estado"] for s in saidas)
    decisoes = Counter((s.get("decisao") or {}).get("decisao", "—") for s in saidas if s["estado"] == "GRAVADO")
    niveis = Counter((s.get("decisao") or {}).get("nivel_de_confianca") for s in saidas
                     if s["estado"] == "GRAVADO" and (s.get("decisao") or {}).get("parcelas"))
    revisao = [s for s in saidas if (s.get("revisao") or {}).get("marcada")]
    custo = sum(s.get("custo_usd") or 0 for s in saidas)
    chamadas = sum(s.get("chamadas") or 0 for s in saidas)
    dados = {"ambiente": amb.nome, "origem": amb.origem, "pedidos": len(saidas), "estados": dict(estados),
             "decisoes": dict(decisoes), "niveis_de_confianca": dict(niveis), "marcadas_para_revisao": len(revisao), "custo_usd": round(custo, 4),
             "chamadas": chamadas,
             "execucoes": [{"pedido_id": s["pedido_id"], "execucao": s.get("execucao"), "estado": s["estado"],
                            "decisao": (s.get("decisao") or {}).get("decisao"), "por": (s.get("decisao") or {}).get("por"),
                            "nivel_de_confianca": (s.get("decisao") or {}).get("nivel_de_confianca"),
                            "numero_de_parcelas": (s.get("decisao") or {}).get("numero_de_parcelas"),
                            "custo_usd": s.get("custo_usd"), "chamadas": s.get("chamadas"),
                            "revisao": (s.get("revisao") or {}).get("motivos"), "erro": s.get("erro")}
                           for s in sorted(saidas, key=lambda s: s["pedido_id"])]}
    aviso = {"api": "", "claude_code": "\n> **claude_code: fora da API, com os mesmos modelos; custo equivalente, "
                                        "não cobrado (C27).**\n"}.get(
        amb.origem, f"\n> **{amb.origem}: simulado, nunca entra em resultado.**\n")
    linhas = [f"# Rodada: {amb.nome} ({amb.origem})", aviso,
              f"- Pedidos: {len(saidas)}. Custo: US$ {custo:.4f} em {chamadas} chamadas.",
              f"- Estados: " + ", ".join(f"{e} {n}" for e, n in estados.most_common()),
              f"- Marcadas para revisão: {len(revisao)}.", "", "| Decisão | Pedidos |", "|---|---|",
              *[f"| {d} | {n} |" for d, n in decisoes.most_common()], "",
              "| Nível de confiança (D29) | Pedidos com parcelas |", "|---|---|",
              *[f"| {d} | {n} |" for d, n in niveis.most_common()], "",
              "| Pedido | Estado | Decisão | Por quê | Custo (US$) | Chamadas | Revisão |", "|---|---|---|---|---|---|---|"]
    for e in dados["execucoes"]:
        linhas.append(f"| {e['pedido_id']} | {e['estado']} | {e['decisao'] or '—'} | {e['por'] or e['erro'] or '—'} | "
                      f"{(e['custo_usd'] or 0):.4f} | {e['chamadas']} | {', '.join(e['revisao'] or []) or '—'} |")
    return "\n".join(linhas) + "\n", dados


def main() -> int:
    parser = argparse.ArgumentParser(description="Várias análises ao mesmo tempo (fase 7).")
    parser.add_argument("ambiente", choices=["dev", "staging", "prod"])
    parser.add_argument("--pedido", action="append", help="só este pedido (pode repetir)")
    parser.add_argument("--verificacao", action="store_true", help="os 6 pedidos que conferem a fase 7 (só dev)")
    parser.add_argument("--claude-code", action="store_true", help="pela assinatura do Claude Code (C27)")
    parser.add_argument("--simulada", action="store_true", help="provedor simulado, sem IA (só dev)")
    parser.add_argument("--benchmark", action="store_true", help="os casos-chave de avaliacao/benchmark.yml (fase 8)")
    parser.add_argument("--continuar", action="store_true",
                        help="pula o pedido já gravado na versão atual e retoma o que parou em AGUARDANDO_IA")
    parser.add_argument("--estabilidade", action="store_true",
                        help="3 execuções gravadas em 8 pedidos do benchmark e 4 sorteados fora dele (D21); "
                             "só depois do ambiente inteiro")
    parser.add_argument("--juntar-com", action="append", default=[], choices=saidas_gravadas.ORIGENS_QUE_SE_JUNTAM,
                        help="conta também as execuções gravadas por esta outra origem (com --continuar ou --estabilidade)")
    args = parser.parse_args()
    if args.ambiente not in AMBIENTES:
        print("prod fica para depois da entrega (D8 revista).")
        return 2
    if sum(map(bool, (args.verificacao, args.pedido, args.benchmark))) > 1:
        print("Escolha um: --verificacao, --pedido ou --benchmark.")
        return 2
    if args.estabilidade and not args.benchmark:
        print("--estabilidade vale só com --benchmark.")
        return 2
    origem = "simulado" if args.simulada else "claude_code" if args.claude_code else "api"
    juntar = tuple(dict.fromkeys(o for o in args.juntar_com if o != origem))
    if args.juntar_com and (not (args.continuar or args.estabilidade) or origem == "simulado"):
        print("--juntar-com vale só com --continuar ou --estabilidade, e nunca no simulado (C26).")
        return 2
    try:
        modulo_ficha.conferir_copia(args.ambiente)
    except (CopiaDeOutraVersao, FileNotFoundError) as erro:
        print(f"A cópia local do ouro não serve: {erro}. Rode antes: uv run preparar.py {args.ambiente}")
        return 2
    if args.verificacao and (args.pedido or args.ambiente != "dev"):
        print("--verificacao é só em dev e sem --pedido.")
        return 2
    if args.claude_code and adaptador_claude_code.comando() is None:
        print("O comando `claude` não foi achado (nem no PATH nem em ~/.local/bin): instale o Claude Code.")
        return 2
    if args.benchmark:
        try:
            escolhidos = benchmark.pedidos()
        except FileNotFoundError as erro:
            print(erro)
            return 2
    amb = orquestrador.abrir_ambiente(args.ambiente, simulada=args.simulada, claude_code=args.claude_code)
    pedidos = (list(VERIFICACAO) if args.verificacao else escolhidos if args.benchmark
               else args.pedido or [p["pedido_id"] for p in amb.base.pedidos()])
    if args.estabilidade:
        do_benchmark = pedidos
        pedidos, pendentes = a_repetir(amb, do_benchmark, juntar, todos=[p["pedido_id"] for p in amb.base.pedidos()])
        if pendentes:
            juntando = "".join(f" --juntar-com {o}" for o in juntar)
            print(f"Ainda há {len(pendentes)} pedido(s) sem execução gravada (os sorteados da estabilidade saem do "
                  f"ambiente inteiro): rode antes `uv run rodar.py {args.ambiente} --continuar"
                  f"{' --claude-code' if args.claude_code else ''}{juntando}`. A estabilidade vem depois.")
            return 3
        tarefas, completos = a_continuar(amb, pedidos, vezes=benchmark.ESTABILIDADE_REPETICOES, juntar=juntar)
        print("Estabilidade: do benchmark, " + ", ".join(p for p in pedidos if p in do_benchmark)
              + "; sorteados fora dele, " + (", ".join(p for p in pedidos if p not in do_benchmark) or "nenhum") + ".")
    elif args.continuar:
        tarefas, completos = a_continuar(amb, pedidos, juntar=juntar)
    else:
        tarefas, completos = pedidos, []
    if completos:
        print(f"Já gravados na versão atual (pulados): {len(completos)}.")
    if not tarefas:
        print("Nada a rodar.")
        return 0
    saidas = rodar(amb, tarefas)
    texto, dados = resumo(saidas, amb)
    pasta = amb.pasta() / "rodadas" / f"{amb.nome}_{orquestrador.carimbo()}"
    pasta.mkdir(parents=True, exist_ok=False)
    (pasta / "resumo.md").write_text(texto, encoding="utf-8")
    (pasta / "resumo.json").write_text(json.dumps(dados, ensure_ascii=False, indent=1), encoding="utf-8")
    print(texto.split("\n| Pedido")[0])
    print(f"Gravado em {pasta.relative_to(orquestrador.RAIZ)}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
