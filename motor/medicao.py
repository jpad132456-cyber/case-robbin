"""Modo de medição: o motor só com regras, sem IA (D25). Nunca decide pedido real.

    uv run python -m motor.medicao dev [--pedido PED...] [--com-autorizacao]

Para cada pedido do ambiente: monta a ficha (cortada na data do pedido),
calcula as métricas, aplica as regras duras e dá a decisão de partida do
Python. Serve para a pergunta 25 (IA × só regras) e para conferir o motor;
nenhuma saída daqui vai ao vendedor nem vale como decisão.

- Uma thread por pedido (plano, seção 5.9): a cópia do ouro é lida uma vez e
  só lida, sem trava.
- Caso de borda (D16m): a autorização é pedida. Com a espera desligada (D3
  revista), a resposta é "sem resposta" na hora, e os três critérios de
  capacidade ficam fora da soma. Com `--com-autorizacao`, os dados autorizados
  que a base tem do pedido contam como chegados, e tudo é recalculado (para
  exercitar esse caminho do código).
- Grava `saidas/medicao/<ambiente>_<carimbo>/<pedido>.json` (a trilha inteira
  e o tempo) e um `resumo.md`, fora de `saidas/<lojista>/`. Nada é sobrescrito.
- Parcelas (D29): o resumo mostra os pedidos por nível de confiança e confere
  o portão das parcelas: nenhuma parcela acima da parcela máxima, nenhum total
  acima do teto de um pagamento × o multiplicador do nível, nenhum teto abaixo
  do de um pagamento (ninguém com menos que antes das parcelas), nenhum
  vencimento depois do prazo do nível, e todo sinal de fraude em pagamento único.
- prod é recusado até a rodada final (D8).
"""

import argparse
import hashlib
import statistics
import json
import sys
import time
from collections import Counter
from concurrent.futures import ThreadPoolExecutor
from datetime import UTC, datetime
from decimal import Decimal
from pathlib import Path

from carga.ouro_local import CopiaDeOutraVersao
from motor import ficha as modulo_ficha
from motor import limite, metricas, regras, semantica
from motor import politica as modulo_politica

RAIZ = Path(__file__).resolve().parent.parent
MARCA = "medição: nunca decide pedido real (D25)"
AMBIENTES = ("dev", "staging")


def impressao(padrao: str) -> str:
    return _impressao_de(sorted(RAIZ.glob(padrao)))


def _impressao_da_semantica() -> str:
    return _impressao_de(semantica.arquivos_da_versao())


def _impressao_de(caminhos: list[Path]) -> str:
    h = hashlib.sha256()
    for caminho in caminhos:
        h.update(caminho.name.encode() + b"\0" + caminho.read_bytes())
    return h.hexdigest()[:16]


def _trilha(resultados: dict) -> dict:
    return {id: r.para_trilha() for id, r in resultados.items()}


def _resumo_da_ficha(f) -> dict:
    return {"data": f.dia, "lojista": {k: v for k, v in (f.lojista or {}).items() if not k.startswith("_")},
            "pedido": {k: v for k, v in f.pedido.items() if not k.startswith("_")}, "fontes": f.fontes,
            "linhas_por_tabela": {t: len(v) for t, v in sorted(f.tabelas.items())}}


def _parcelas(r: dict) -> dict:
    """O que o portão das parcelas confere (D29), lido das métricas do pedido."""
    nivel = r["nivel_de_confianca"]
    return {"nivel_de_confianca": nivel.valor, "parcela_maxima": r["parcela_maxima"].valor,
            "compras_mensais": r["compras_mensais"].valor, "teto": r["teto"].valor,
            "teto_de_um_pagamento": r["teto"].detalhe.get("um_pagamento"),
            "multiplicador_do_teto": nivel.detalhe.get("multiplicador_do_teto"),
            "prazo_maximo": r["prazo_maximo"].valor, "sinais_de_fraude": nivel.detalhe.get("sinais_de_fraude", [])}


def conferir_parcelas(s: dict, politica) -> list[str]:
    """O que fura o portão das parcelas num pedido (vazio: nada). Só olha decisões com parcelas."""
    d, p = s["decisao"], s["parcelas"]
    if not d.get("parcelas"):
        return []
    problemas = []
    nivel = d["nivel_de_confianca"]
    unico = nivel == limite.PAGAMENTO_UNICO
    if p["sinais_de_fraude"] and not unico:
        problemas.append("sinal de fraude fora do pagamento único")
    for parcela in d["parcelas"]:
        if not unico and Decimal(parcela["valor"]) > Decimal(p["parcela_maxima"]):
            problemas.append(f"parcela {parcela['numero']} acima da parcela máxima")
        prazo = limite.prazo_do_nivel(nivel, p["prazo_maximo"], politica)
        if prazo is not None and parcela["vencimento_dias"] > prazo:
            problemas.append(f"parcela {parcela['numero']} depois do prazo do nível")
    if Decimal(p["teto"]) < Decimal(p["teto_de_um_pagamento"]):
        problemas.append("teto abaixo do de um pagamento (menos que antes das parcelas)")
    limite_do_total = Decimal(p["teto_de_um_pagamento"]) * Decimal(p["multiplicador_do_teto"])
    if Decimal(d["valor"]) > limite_do_total + Decimal("0.01"):
        problemas.append("total acima do teto de um pagamento × o multiplicador do nível")
    return problemas


def analisar(base, pedido_id: str, politica, sem: dict, com_autorizacao: bool = False) -> dict:
    """Um pedido no modo de medição: a trilha inteira, a decisão de partida e o tempo."""
    inicio = time.perf_counter()
    f = modulo_ficha.montar(base, pedido_id)
    r = metricas.calcular(f, politica, sem, autorizacao=False)
    d = limite.decidir(r, f)
    rodadas = [{"autorizacao": False, "decisao": d, "nota": r["nota"].valor, "metricas": _trilha(r)}]
    autorizacao = None
    if r["caso_de_borda"].valor and d["por"] in ("nota e valor", "valor permitido zero ou negativo"):
        autorizacao = {"pedida": True, "motivos": r["caso_de_borda"].detalhe["motivos"],
                       "pedidos": ["recebíveis de cartão", "SCR", "Open Finance", "notas fiscais de entrada"]}
        tem_dados = any(f.t(t) for t in modulo_ficha.AUTORIZADOS)
        if com_autorizacao and tem_dados:
            autorizacao["resposta"] = "dados autorizados da base contados como chegados (--com-autorizacao)"
            r = metricas.calcular(f, politica, sem, autorizacao=True)
            d = limite.decidir(r, f)
            rodadas.append({"autorizacao": True, "decisao": d, "nota": r["nota"].valor, "metricas": _trilha(r)})
        elif com_autorizacao:
            autorizacao["resposta"] = "a base não tem dados autorizados deste pedido: sem autorização"
        else:
            autorizacao["resposta"] = "sem resposta: espera pelo vendedor desligada (D3 revista)"
    return {
        "marca": MARCA,
        "pedido_id": pedido_id,
        "lojista_id": f.pedido["lojista_id"],
        "decisao": d,
        "nota": r["nota"].valor,
        "categoria_pct": r["categoria_da_nota"].valor,
        "valor_maximo": r["valor_maximo"].valor,
        "valor_permitido": r["valor_permitido"].valor,
        "parcelas": _parcelas(r),
        "regras_duras": {"batem": regras.batem(r), "sem_dado": regras.sem_dado(r)},
        "caso_de_borda": r["caso_de_borda"].valor,
        "autorizacao": autorizacao,
        "dados_faltando": r["dados_faltando"].valor,
        "ficha": _resumo_da_ficha(f),
        "rodadas": rodadas,
        "tempo_s": round(time.perf_counter() - inicio, 4),
    }


def rodar(ambiente: str, pedidos: list[str] | None = None, com_autorizacao: bool = False,
          arquivo: Path | None = None) -> tuple[list[dict], dict]:
    """Analisa os pedidos (todos, se `pedidos` é vazio), uma thread por pedido."""
    politica = modulo_politica.carregar()
    sem = {m.id: m for m in semantica.carregar().metricas}
    base = modulo_ficha.Base.carregar(ambiente, arquivo)
    metricas.ordem()  # registra os grupos antes das threads
    ids = pedidos or [p["pedido_id"] for p in base.pedidos()]
    with ThreadPoolExecutor(max_workers=max(1, min(len(ids), 32))) as threads:
        saidas = list(threads.map(lambda p: analisar(base, p, politica, sem, com_autorizacao), ids))
    versao = {"politica": politica.versao, "politica_yml": impressao("semantica/politica.yml"),
              "semantica": _impressao_da_semantica(),  # sem os indicadores (D21 revista)
              "base": base.controle.get("impressao_da_base_no_bronze"),
              "de_para": base.controle.get("impressao_do_de_para")}
    return saidas, versao


def _por_nivel(saidas: list[dict], politica) -> list[str]:
    """A tabela por nível de confiança e o portão das parcelas (D29)."""
    ordem = (limite.ALTA, limite.MEDIA, limite.BAIXA, limite.PAGAMENTO_UNICO)
    com_valor = [s for s in saidas if s["decisao"].get("parcelas")]
    linhas = ["## Parcelas por nível de confiança (D29)", "",
              "Só os pedidos com valor concedido. Parte do pedido: o valor ÷ o pedido. Parcela ÷ compras: a maior "
              "parcela ÷ as compras mensais.", "",
              "| Nível | Pedidos | Parcelas | Parte do pedido (mediana) | Parcela ÷ compras (mediana / maior) |",
              "|---|---|---|---|---|"]
    for nivel in ordem:
        grupo = [s for s in com_valor if s["decisao"]["nivel_de_confianca"] == nivel]
        if not grupo:
            continue
        parte = [Decimal(s["decisao"]["valor"]) / Decimal(s["ficha"]["pedido"]["valor"]) for s in grupo]
        sobre = [max(Decimal(p["valor"]) for p in s["decisao"]["parcelas"]) / Decimal(s["parcelas"]["compras_mensais"])
                 for s in grupo if s["parcelas"]["compras_mensais"]]
        n = sorted({s["decisao"]["numero_de_parcelas"] for s in grupo})
        linhas.append(f"| {nivel} | {len(grupo)} | {', '.join(map(str, n))} | {statistics.median(parte):.0%} | "
                      + (f"{statistics.median(sobre):.0%} / {max(sobre):.0%} |" if sobre else "— |"))
    problemas = {s["pedido_id"]: conferir_parcelas(s, politica) for s in com_valor}
    furos = {p: x for p, x in problemas.items() if x}
    linhas += ["", f"**Portão das parcelas:** {len(com_valor)} pedidos com parcelas; "
               + ("nenhum furo." if not furos else f"{len(furos)} com furo:"), ""]
    linhas += [f"- {p}: {'; '.join(x)}" for p, x in sorted(furos.items())]
    return linhas + [""]


def resumo(saidas: list[dict], versao: dict, ambiente: str, com_autorizacao: bool) -> str:
    decisoes = Counter(s["decisao"]["decisao"] for s in saidas)
    caminhos = Counter((s["decisao"]["decisao"], s["decisao"]["por"]) for s in saidas)
    categorias = Counter(s["categoria_pct"] for s in saidas)
    batidas = Counter(r for s in saidas for r in s["regras_duras"]["batem"])
    faltas = Counter((f["id"], f["quando_falta"]) for s in saidas for f in s["dados_faltando"])
    borda = sum(1 for s in saidas if s["caso_de_borda"])
    pedidas = sum(1 for s in saidas if s["autorizacao"])
    linhas = [
        f"# Medição só com regras: {ambiente}",
        "",
        f"> **{MARCA}.** Decisão de partida do Python, sem agentes nem IA.",
        "",
        f"- Pedidos: {len(saidas)}. Com autorização simulada: {'sim' if com_autorizacao else 'não'}.",
        f"- Versões: política {versao['politica']} ({versao['politica_yml']}), semântica {versao['semantica']}, "
        f"base {versao['base']}, de-para {versao['de_para']}.",
        f"- Tempo médio por pedido: {sum(s['tempo_s'] for s in saidas) / max(len(saidas), 1):.3f} s.",
        "",
        "## Decisões",
        "",
        "| Decisão | Pedidos |",
        "|---|---|",
        *[f"| {d} | {n} |" for d, n in decisoes.most_common()],
        "",
        "| Decisão | Por quê | Pedidos |",
        "|---|---|---|",
        *[f"| {d} | {p} | {n} |" for (d, p), n in caminhos.most_common()],
        "",
        "## Categorias da nota",
        "",
        "| Fração do valor máximo | Pedidos |",
        "|---|---|",
        *[f"| {c}% | {n} |" for c, n in sorted(categorias.items(), key=lambda x: -x[0])],
        "",
        f"Casos de borda: {borda}. Autorização pedida: {pedidas}.",
        "",
        *_por_nivel(saidas, modulo_politica.carregar()),
        "## Regras duras que bateram",
        "",
        *([f"- {r}: {n}" for r, n in batidas.most_common()] or ["- nenhuma"]),
        "",
        "## Dados faltando",
        "",
        "| Métrica | O que a falta acionou | Pedidos |",
        "|---|---|---|",
        *[f"| {i} | {q} | {n} |" for (i, q), n in faltas.most_common()],
        "",
        "## Pedido a pedido",
        "",
        "| Pedido | Nota | Categoria | Nível | Pedido (R$) | Permitido (R$) | Decisão | Valor | Parcelas | Prazo |",
        "|---|---|---|---|---|---|---|---|---|---|",
    ]
    for s in sorted(saidas, key=lambda s: s["pedido_id"]):
        d = s["decisao"]
        p = s["ficha"]["pedido"]
        parcelas = d.get("parcelas") or []
        em_parcelas = f"{len(parcelas)} × {parcelas[0]['valor']}" if parcelas else "—"
        linhas.append(f"| {s['pedido_id']} | {s['nota']} | {s['categoria_pct']}% | "
                      f"{s['parcelas']['nivel_de_confianca'] or '—'} | {p.get('valor') or '—'} | "
                      f"{s['valor_permitido'] if s['valor_permitido'] is not None else '—'} | {d['decisao']} | "
                      f"{d.get('valor', '—')} | {em_parcelas} | {d.get('prazo_dias', '—')} |")
    return "\n".join(linhas) + "\n"


def gravar(saidas: list[dict], texto: str, ambiente: str) -> Path:
    carimbo = datetime.now(UTC).strftime("%Y%m%dT%H%M%S%fZ")
    pasta = RAIZ / "saidas" / "medicao" / f"{ambiente}_{carimbo}"
    pasta.mkdir(parents=True, exist_ok=False)
    for s in saidas:
        (pasta / f"{s['pedido_id']}.json").write_text(
            json.dumps(s, ensure_ascii=False, indent=2, default=str), encoding="utf-8")
    (pasta / "resumo.md").write_text(texto, encoding="utf-8")
    return pasta


def main() -> int:
    parser = argparse.ArgumentParser(description="Modo de medição: só regras, sem IA (D25). Nunca decide pedido real.")
    parser.add_argument("ambiente", choices=["dev", "staging", "prod"])
    parser.add_argument("--pedido", action="append", help="só este pedido (pode repetir)")
    parser.add_argument("--com-autorizacao", action="store_true",
                        help="nos casos de borda, conta os dados autorizados da base como chegados")
    args = parser.parse_args()
    if args.ambiente not in AMBIENTES:
        print("prod é recusado até a rodada final (D8).")
        return 2
    try:
        modulo_ficha.conferir_copia(args.ambiente)
    except (CopiaDeOutraVersao, FileNotFoundError) as erro:
        print(f"A cópia local do ouro não serve: {erro}. Rode antes: uv run preparar.py {args.ambiente}")
        return 2
    saidas, versao = rodar(args.ambiente, args.pedido, args.com_autorizacao)
    texto = resumo(saidas, versao, args.ambiente, args.com_autorizacao)
    pasta = gravar(saidas, texto, args.ambiente)
    decisoes = Counter(s["decisao"]["decisao"] for s in saidas)
    print(f"{MARCA}. {len(saidas)} pedidos: " + ", ".join(f"{d} {n}" for d, n in decisoes.most_common()))
    for s in saidas if args.pedido else []:
        d = s["decisao"]
        print(f"\n{s['pedido_id']}: nota {s['nota']}, categoria {s['categoria_pct']}%, decisão {d['decisao']} "
              f"({d['por']})" + (f", valor {d['valor']}, prazo {d['prazo_dias']} dias" if "valor" in d else ""))
        if s["autorizacao"]:
            print(f"  autorização: {s['autorizacao']['resposta']}")
    print(f"Gravado em {pasta.relative_to(RAIZ)}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
