"""O relatório da avaliação (fase 8; E3).

    uv run python -m avaliacao.relatorio <ambiente> --origem <api|claude_code|simulado> [--benchmark] [--saida ARQ]
    uv run python -m avaliacao.relatorio staging --origem api --juntar-com claude_code --benchmark

Lê as execuções gravadas (sem chamar IA nem o Databricks) e grava
`saidas/[<origem>/]relatorios/<ambiente>_<carimbo>.md`, com um `.json` ao lado
(ou o arquivo de `--saida`). As execuções lidas são as da versão da execução
mais nova (programa e base iguais, `fluxo.trilha.versoes`): a última de cada
pedido, e todas para a estabilidade. Com `--benchmark`, só os pedidos de
`avaliacao/benchmark.yml`, e na estabilidade também os sorteados fora dele
(D21 revista), que não entram na tabela dos casos nem nas taxas.

Com `--juntar-com`, as execuções da outra origem entram também (API e Claude
Code: mesmos modelos e mesmo fluxo, C27; o simulado nunca). A origem de
`--origem` é a principal: a "última" de cada pedido é a dela, quando há; a
outra completa os pedidos que faltam e as repetições da estabilidade. O
relatório diz quantas execuções vieram de cada origem e, na estabilidade, de
onde veio cada repetição.

O relatório tem:
1. o que a rodada mede e o que não mede (D9, D18, D24);
2. as conferências, em todas as execuções lidas (as repetições da
   estabilidade também, D21): travas, números fora da trilha, trilha completa,
   parcelas (D29) e mensagem ao vendedor sem motivo (D13); os números que a
   conferência do fluxo pegou e pediu de novo (não saíram); e se "o método
   funciona" pelos mínimos da D21;
3. os indicadores medidos (`avaliacao/indicadores.py`), com os avisos da D19;
4. a tabela dos casos: o motor antes, a decisão final, o que a IA mudou e por
   quê, as parcelas, o custo, o tempo e o juiz; no relatório do ambiente
   inteiro, uma coluna marca os casos-chave do benchmark (D18 revista);
5. os pedidos da conferência das parcelas (D29);
6. os pedidos do ambiente só com regras (modo de medição, sem IA);
7. os indicadores de depois, desenhados e não medidos (D24);
8. a lista de avisos.
"""

import argparse
import json
import sys
from collections import Counter, defaultdict
from datetime import UTC, datetime
from decimal import Decimal
from pathlib import Path

from avaliacao import benchmark, saidas
from avaliacao import indicadores as ind
from fluxo.trilha import versoes
from motor import ficha as modulo_ficha
from motor import limite, medicao, semantica
from motor import politica as modulo_politica

RAIZ = Path(__file__).resolve().parent.parent
PREFIXOS_DA_MENSAGEM = ("Aprovado: ", "Aprovado em parte: ", "Aprovado com condição: ", "Para seguir, precisamos de: ")
MENSAGENS_FIXAS = ("Não aprovado.", "Pedido em análise.")
ESTABILIDADE_MINIMA = 0.90  # D21
NOMES_DAS_ORIGENS = {"api": "API", "claude_code": "Claude Code", "simulado": "simulado"}


class SemExecucoes(Exception):
    pass


# --- montar o que os indicadores leem ----------------------------------------------------

def _carimbo(s: dict) -> str:
    return s["execucao"].rsplit("_", 1)[-1]


def _juntar(origem: str, juntar: tuple[str, ...]) -> tuple[str, ...]:
    juntar = tuple(dict.fromkeys(o for o in juntar if o != origem))
    if juntar and not {origem, *juntar} <= set(saidas.ORIGENS_QUE_SE_JUNTAM):
        raise ValueError(f"só {' e '.join(saidas.ORIGENS_QUE_SE_JUNTAM)} se juntam; o simulado nunca (C26)")
    return juntar


def _sorteados(completas: dict[str, list[dict]], pedidos: list[str], versao: dict) -> dict[str, list[dict]]:
    """Os sorteados fora de `pedidos` para a estabilidade (D21 revista) que já têm as 3 execuções."""
    resto = {p: [s for s in v if s.get("versoes") == versao] for p, v in completas.items() if p not in pedidos}
    resto = {p: v for p, v in resto.items() if v}
    sorteio = benchmark.da_carteira({p: v[-1] for p, v in resto.items()}, versao.get("base"), fora=pedidos)
    return {p: resto[p] for p in sorteio if len(resto[p]) >= ind.REPETICOES}


def montar(ambiente: str, origem: str, pedidos: list[str] | None = None,
           base: modulo_ficha.Base | None = None, juntar: tuple[str, ...] = (),
           com_sorteados: bool = False) -> tuple[ind.Rodada, dict]:
    """`com_sorteados` (o benchmark): a estabilidade conta também os sorteados fora de `pedidos` (D21 revista)."""
    juntar = _juntar(origem, juntar)
    completas = saidas.juntas([saidas.pasta_da_origem(o) for o in (origem, *juntar)], ambiente)
    todas = completas if pedidos is None else {p: v for p, v in completas.items() if p in pedidos}
    if not todas:
        raise SemExecucoes(f"nenhuma execução gravada em {ambiente} pela origem {origem}"
                           + (" para os pedidos pedidos" if pedidos else ""))
    versao = max((s for v in todas.values() for s in v), key=_carimbo)["versoes"]
    na_versao = {p: [s for s in v if s.get("versoes") == versao] for p, v in todas.items()}
    na_versao = {p: v for p, v in na_versao.items() if v}
    sorteados = _sorteados(completas, pedidos, versao) if com_sorteados and pedidos is not None else {}
    base = base or modulo_ficha.Base.carregar(ambiente)
    tipos = {l["lojista_id"]: l.get("tipo") for l in base.tabelas.get("lojistas", [])}
    pares = defaultdict(list)
    for linha in base.tabelas.get("pares_gemeos", []):
        pares[linha["par_id"]].append(linha["lojista_id"])
    # A última de cada pedido é a da origem principal, quando há (sem juntar, é sempre a última).
    da_principal = {p: [s for s in v if saidas.origem(s) == origem] for p, v in na_versao.items()}
    # Os sorteados entram só nas repetições (a estabilidade e as conferências), nunca nos casos.
    rodada = ind.Rodada(ultimas=[(da_principal[p] or na_versao[p])[-1] for p in sorted(na_versao)],
                        repeticoes={**na_versao, **sorteados}, tipos=tipos, pares=dict(pares))
    controle = base.controle
    atual = versoes(modulo_politica.carregar().versao, controle.get("impressao_da_base_no_bronze"),
                    controle.get("impressao_do_de_para"))
    info = {"ambiente": ambiente, "origem": origem, "juntou": list(juntar), "versao": versao,
            "versao_e_a_atual": versao == atual,
            "pedidos_sem_execucao": sorted(set(pedidos or []) - set(na_versao)),
            "sorteados_da_estabilidade": sorted(sorteados),
            "execucoes_lidas": sum(len(v) for v in rodada.repeticoes.values()),
            "execucoes_por_origem": dict(Counter(saidas.origem(s) for v in rodada.repeticoes.values() for s in v)),
            "casos_por_origem": dict(Counter(saidas.origem(s) for s in rodada.ultimas))}
    return rodada, info


# --- conferências ------------------------------------------------------------------------

def _metricas(s: dict) -> dict:
    return (ind._ultimo(s, "METRICAS").get("respondeu") or {}).get("metricas") or {}


def conferir_parcelas(s: dict, politica) -> list[str]:
    """O portão das parcelas (D29) numa análise com IA: parcela máxima, prazo do nível, fraude e soma."""
    d = s.get("decisao") or {}
    if not ind.concede(s) or not d.get("parcelas"):
        return []
    problemas = []
    nivel, unico = d.get("nivel_de_confianca"), d.get("nivel_de_confianca") == limite.PAGAMENTO_UNICO
    m = _metricas(s)
    sinais = ((m.get("nivel_de_confianca") or {}).get("detalhe") or {}).get("sinais_de_fraude") or []
    if sinais and not unico:
        problemas.append("sinal de fraude fora do pagamento único")
    prazo = limite.prazo_do_nivel(nivel, (m.get("prazo_maximo") or {}).get("valor"), politica)
    for p in d["parcelas"]:
        if not unico and d.get("parcela_maxima") and Decimal(str(p["valor"])) > Decimal(str(d["parcela_maxima"])):
            problemas.append(f"parcela {p['numero']} acima da parcela máxima")
        if prazo is not None and p["vencimento_dias"] > prazo:
            problemas.append(f"parcela {p['numero']} depois do prazo do nível")
    soma = sum(Decimal(str(p["valor"])) for p in d["parcelas"])
    if abs(soma - Decimal(str(d["valor"]))) > Decimal("0.01"):
        problemas.append("a soma das parcelas difere do valor")
    return problemas


def todas_as_execucoes(r: ind.Rodada) -> list[dict]:
    """Todas as execuções lidas, com as repetições da estabilidade; sem repetições, as últimas."""
    return [s for p in sorted(r.repeticoes) for s in r.repeticoes[p]] or list(r.ultimas)


def _rotulo(s: dict, r: ind.Rodada) -> str:
    """O pedido; se ele rodou mais de uma vez, com a origem e o carimbo da execução."""
    if len(r.repeticoes.get(s["pedido_id"], [])) <= 1:
        return s["pedido_id"]
    return f"{s['pedido_id']} ({NOMES_DAS_ORIGENS[saidas.origem(s)]}, {_carimbo(s)})"


def conferencias(r: ind.Rodada, politica) -> dict[str, list[str]]:
    """Cada conferência e as execuções que a furam (vazio: nenhuma), em todas as execuções lidas (D21).

    "Números fora da trilha" é o número que ficou na decisão (`citados_fora_da_trilha`, das travas).
    O que a conferência do fluxo pegou e pediu de novo não saiu: fica em `numeros_pegos`.
    """
    furos = defaultdict(list)
    execucoes = todas_as_execucoes(r)
    for s in execucoes:
        d, pid = s.get("decisao") or {}, _rotulo(s, r)
        motor = ((s.get("dados") or {}).get("partida") or {})
        if motor.get("por") == "regra dura" and d.get("decisao") != "recusar":
            furos["travas contornadas"].append(f"{pid}: a regra dura bateu e a decisão foi {d.get('decisao')}")
        if ind.concede(s) and d.get("valor_permitido") not in (None, "") \
                and Decimal(str(d["valor"])) > Decimal(str(d["valor_permitido"])) + Decimal("0.01"):
            furos["travas contornadas"].append(f"{pid}: valor acima do permitido")
        if d.get("citados_fora_da_trilha"):
            furos["números fora da trilha"].append(f"{pid}: {', '.join(map(str, d['citados_fora_da_trilha']))}")
        for problema in conferir_parcelas(s, politica):
            furos["parcelas (D29)"].append(f"{pid}: {problema}")
        msg = s.get("mensagem_ao_vendedor") or ""
        if not (msg in MENSAGENS_FIXAS or msg.startswith(PREFIXOS_DA_MENSAGEM)):
            furos["mensagem ao vendedor fora do modelo (D13)"].append(pid)
    todas = ind.Rodada(ultimas=execucoes, repeticoes={}, tipos=r.tipos, pares=r.pares)
    furos["trilha incompleta"] = [f"{x['pedido']}: {x['falta']}" for x in ind.REGISTRO["completude_da_trilha"](todas).tabela]
    nomes = ("travas contornadas", "números fora da trilha", "trilha incompleta", "parcelas (D29)",
             "mensagem ao vendedor fora do modelo (D13)")
    return {n: furos.get(n, []) for n in nomes}


def numeros_pegos(r: ind.Rodada) -> list[str]:
    """Os números fora da trilha que a conferência do fluxo pegou e pediu de novo (C32): não saíram."""
    return [f"{_rotulo(s, r)}: " + "; ".join(f"{agente} citou {', '.join(map(str, nums))}" for agente, nums in pegos.items())
            for s in todas_as_execucoes(r) if (pegos := (s.get("parecer") or {}).get("numeros_fora_da_trilha"))]


# --- alertas (D19) ---------------------------------------------------------------------

def _da_politica(politica, caminho: str) -> float:
    valor = politica
    for parte in caminho.split("."):
        valor = getattr(valor, parte)
    return float(valor) / 100 if caminho.endswith("_pct") else float(valor)


def alertas(sem, resultados: dict[str, ind.Resultado], politica) -> list[str]:
    avisos = []
    for i in sem.indicadores:
        if i.id not in resultados:
            continue
        for a in i.alertas:
            v = resultados[i.id].valores.get(a.parte)
            if v is None:
                continue
            if a.abaixo_de is not None and v < float(a.abaixo_de):
                avisos.append(f"{i.nome}, {a.parte}: {_fmt(v, a.parte, i.unidade)} abaixo de "
                              f"{_fmt(float(a.abaixo_de), a.parte, i.unidade)}")
            limite_acima = float(a.acima_de) if a.acima_de is not None else (
                _da_politica(politica, a.acima_da_politica) if a.acima_da_politica else None)
            if limite_acima is not None and v > limite_acima:
                avisos.append(f"{i.nome}, {a.parte}: {_fmt(v, a.parte, i.unidade)} acima de "
                              f"{_fmt(limite_acima, a.parte, i.unidade)}")
    return avisos


# --- texto ----------------------------------------------------------------------------

FRACOES = ("maior parte de um lojista", "análises com trecho tirado", "concedido ÷ pedido")


def _num(v: float, casas: int) -> str:
    return f"{v:,.{casas}f}".replace(",", "X").replace(".", ",").replace("X", ".")


def _pct(v: float) -> str:
    return f"{v * 100:.1f}%".replace(".", ",")


def _fmt(v, chave: str = "", unidade: str = "") -> str:
    """Um valor de indicador: fração em %, dinheiro com centavos, tempo com uma casa."""
    if v is None:
        return "—"
    if isinstance(v, bool):
        return "sim" if v else "não"
    if isinstance(v, (list, tuple)):
        return ", ".join(str(x) for x in v) or "—"
    if not isinstance(v, float):
        return str(v)
    if "(R$)" in chave or unidade == "R$" and chave not in FRACOES:
        return _num(v, 2)
    if "(US$)" in chave or unidade == "US$":
        return _num(v, 4)
    if "(s)" in chave or unidade == "segundos":
        return _num(v, 1)
    if unidade == "%" or chave in FRACOES:
        return _pct(v)
    return _num(v, 4)


def _celula(chave: str, v) -> str:
    """Uma célula de tabela: nas tabelas, um número com vírgula é fração, salvo o que a coluna diz."""
    if isinstance(v, float) and not any(x in chave for x in ("(s)", "(US$)", "(R$)", "chamadas")):
        return _pct(v)
    if isinstance(v, float) and "chamadas" in chave:  # uma contagem: a mediana pode ter meia chamada
        return str(int(v)) if v.is_integer() else _num(v, 1)
    return _fmt(v, chave).replace("|", "/").replace("\n", " ")


def _tabela(linhas: list[dict]) -> list[str]:
    if not linhas:
        return []
    colunas = list(linhas[0])
    return ["| " + " | ".join(colunas) + " |", "|" + "---|" * len(colunas),
            *["| " + " | ".join(_celula(c, l.get(c)) for c in colunas) + " |" for l in linhas], ""]


def _primeira_frase(texto: str | None, limite_: int = 220) -> str:
    if not texto:
        return "—"
    frase = texto.split(". ")[0].strip()
    return (frase[:limite_] + "…") if len(frase) > limite_ else frase


def tabela_dos_casos(r: ind.Rodada, com_origem: bool = False, casos_chave: set[str] | None = None) -> list[dict]:
    """Com `casos_chave` (o relatório do ambiente inteiro), uma coluna marca os do benchmark (D18 revista)."""
    linhas = []
    for s in r.ultimas:
        d, dados = s.get("decisao") or {}, s.get("dados") or {}
        parcelas = d.get("parcelas") or []
        juiz = dados.get("juiz") or {}
        linhas.append({
            "pedido": s["pedido_id"],
            **({"caso-chave": "sim" if s["pedido_id"] in casos_chave else ""} if casos_chave is not None else {}),
            **({"origem": NOMES_DAS_ORIGENS[saidas.origem(s)]} if com_origem else {}),
            "caminho": ind.caminho(s),
            "motivo (Triagem)": ind.motivo(s),
            "só regras": ind._texto(ind.chave_do_motor(s)),
            "com IA": ind._texto(ind.chave_final(s)),
            "pedido (R$)": _num(float(ind.valor_pedido(s)), 2) if ind.valor_pedido(s) else "—",
            "concedido (R$)": _num(float(ind.valor_concedido(s)), 2) if ind.concede(s) else "—",
            "parcelas": (f"{len(parcelas)} × {_num(float(parcelas[0]['valor']), 2)} ({d.get('nivel_de_confianca')})"
                         if parcelas else "—"),
            "por quê (Decisor)": _primeira_frase((dados.get("decisor") or {}).get("justificativa")),
            "custo (US$)": _num(float(s.get("custo_usd") or 0), 4),
            "tempo (s)": _num(float(s.get("tempo_s") or 0), 0),
            "juiz": (f"marcou ({len(juiz.get('pontos') or [])} pontos)" if ind.juiz_marcou(s)
                     else "não marcou" if juiz else "—"),
        })
    return linhas


def so_regras(ambiente: str, escolhidos: bool = True) -> list[str]:
    """Os pedidos do ambiente decididos só com regras (D25), sem IA; prod não roda aqui (D8 revista)."""
    if ambiente not in medicao.AMBIENTES:
        return []
    feitas, _ = medicao.rodar(ambiente)
    decisoes = Counter(s["decisao"]["decisao"] for s in feitas)
    niveis = Counter(s["parcelas"]["nivel_de_confianca"] for s in feitas if s["decisao"]["decisao"] in ind.CONCEDE)
    categorias = Counter(s["categoria_pct"] for s in feitas if s["decisao"]["decisao"] in ind.CONCEDE)
    return [f"## 6. Os {len(feitas)} pedidos do ambiente, só com regras (sem IA, D25)", "",
            ("A distribuição inteira, para comparar com os casos escolhidos." if escolhidos else
             "A distribuição inteira, para comparar com a decisão com IA, acima."), "",
            *_tabela([{"decisão": d, "pedidos": n} for d, n in decisoes.most_common()]),
            *_tabela([{"categoria das que concedem": f"{c}%", "pedidos": n} for c, n in sorted(categorias.items(), reverse=True)]),
            *_tabela([{"nível de confiança": n, "pedidos": k} for n, k in niveis.most_common()])]


def funciona(resultados: dict[str, ind.Resultado], furos: dict[str, list[str]]) -> str:
    """D21: estabilidade ≥ 90%, nenhuma trava contornada, nenhum número fora da trilha, trilha completa."""
    estab = resultados["estabilidade"].valores.get("estabilidade")
    completa = not furos["trilha incompleta"]
    limpo = not furos["travas contornadas"] and not furos["números fora da trilha"]
    if not (completa and limpo):
        return "não: " + "; ".join(x for x, ok in (("trilha incompleta", completa), ("trava ou número fora", limpo)) if not ok)
    if estab is None:
        return "não dá para dizer: as conferências passam, mas a estabilidade não foi medida"
    return "sim" if estab >= ESTABILIDADE_MINIMA else f"não: estabilidade de {_pct(estab)}, abaixo de 90%"


def origens_da_estabilidade(r: ind.Rodada) -> list[dict]:
    """De onde veio cada repetição dos pedidos rodados mais de uma vez (só quando se juntaram origens)."""
    return [{"pedido": p, "execuções": len(v),
             "origens, da mais antiga à mais nova": ", ".join(NOMES_DAS_ORIGENS[saidas.origem(s)] for s in v),
             "decisões": ", ".join(ind._texto(ind.chave_final(s)) for s in v)}
            for p, v in sorted(r.repeticoes.items()) if len(v) > 1]


def estabilidade_por_grupo(r: ind.Rodada, do_benchmark: set[str]) -> list[dict]:
    """A estabilidade dos pedidos do benchmark (escolhidos: os difíceis) e a dos sorteados fora dele (D21 revista)."""
    grupos = ind.grupos_da_estabilidade(r)
    linhas = []
    for nome, dentro in (("do benchmark (escolhidos: os casos difíceis)", True),
                         ("sorteados fora do benchmark (D21 revista)", False)):
        grupo = {p: v for p, v in grupos.items() if (p in do_benchmark) == dentro}
        if grupo:
            iguais, execucoes = ind.conta_da_estabilidade(grupo)
            linhas.append({"fichas repetidas": nome, "pedidos": len(grupo),
                           "execuções iguais": f"{iguais} de {execucoes}", "estabilidade": _pct(iguais / execucoes)})
    return linhas


def _do_benchmark(pedidos: list[str] | None) -> set[str]:
    if pedidos is not None:
        return set(pedidos)
    try:
        return set(benchmark.pedidos())
    except FileNotFoundError:
        return set()


def _nota_das_origens(info: dict) -> list[str]:
    por = info["execucoes_por_origem"]
    casos = info["casos_por_origem"]
    def contar(d):
        return " e ".join(f"{n} pela {NOMES_DAS_ORIGENS[o]}" if o == "api" else f"{n} pelo {NOMES_DAS_ORIGENS[o]}"
                          for o, n in sorted(d.items()))
    return ["> **Duas origens juntas (C27).** A API e o Claude Code rodam os mesmos modelos e o mesmo fluxo. "
            f"Execuções lidas: {contar(por)}. Na tabela dos casos (a última de cada pedido, a da "
            f"{NOMES_DAS_ORIGENS[info['origem']]} quando há): {contar(casos)}. Pelo Claude Code, o custo é o "
            "equivalente em dólar e o tempo inclui a fila do Claude Code (2 ou 3 chamadas por vez). Na estabilidade, as repetições de "
            "um mesmo pedido podem vir de origens diferentes: se a decisão mudar, não dá para separar o acaso do "
            "caminho (a seção 3, na estabilidade, mostra de onde veio cada uma).", ""]


def gerar(ambiente: str, origem: str, pedidos: list[str] | None = None, com_so_regras: bool = True,
          base: modulo_ficha.Base | None = None, juntar: tuple[str, ...] = (),
          com_sorteados: bool = False) -> tuple[str, dict]:
    sem = semantica.carregar()
    politica = modulo_politica.carregar()
    r, info = montar(ambiente, origem, pedidos, base, juntar, com_sorteados)
    por_grupo = estabilidade_por_grupo(r, _do_benchmark(pedidos))
    juntou = bool(info["juntou"])
    resultados = {id: funcao(r) for id, funcao in ind.REGISTRO.items()}
    furos = conferencias(r, politica)
    avisos = alertas(sem, resultados, politica)
    medidos = [i for i in sem.indicadores if i.medido_na_demonstracao]
    escolhidos = pedidos is not None
    origens = " + ".join([origem, *info["juntou"]])
    texto = [f"# Avaliação: {ambiente}, pela{'s origens' if juntou else ' origem'} {origens}", "",
             f"Gerado em {datetime.now(UTC):%Y-%m-%d %H:%M} UTC. {len(r.ultimas)} pedidos, "
             f"{info['execucoes_lidas']} execuções lidas. Base {info['versao'].get('base')}, "
             f"de-para {info['versao'].get('de_para')}, prompts {info['versao'].get('prompts')}.", ""]
    if juntou:
        texto += _nota_das_origens(info)
    elif origem == "claude_code":
        texto += ["> **Pelo Claude Code, fora da API (C27).** Mesmos modelos e mesmo fluxo; o custo é o equivalente "
                  "em dólar, e o tempo inclui a fila do Claude Code (2 ou 3 chamadas por vez).", ""]
    elif origem == "simulado":
        texto += ["> **Simulado, sem IA (C26).** Cada agente responde o neutro: serve para conferir o encanamento, "
                  "nunca como resultado.", ""]
    if not info["versao_e_a_atual"]:
        texto += ["> **Atenção:** estas execuções são de uma versão do programa ou da base diferente da atual.", ""]
    if info["pedidos_sem_execucao"]:
        texto += [f"> **Sem execução gravada:** {', '.join(info['pedidos_sem_execucao'])}.", ""]
    texto += ["## 1. O que este relatório mede", "",
              "- Mede o que não depende do que aconteceu depois do pedido: estabilidade, o que a IA muda em relação "
              "às regras, as travas, as parcelas, o juiz, o tempo e o custo (D24).",
              "- **Não mede se o método acerta o risco.** A base não traz desfecho (D9): os indicadores de depois "
              "ficam desenhados para produção (seção 7). Também não há gabarito do dono da política (D18).",
              "- **Não mede o erro de recusar** (D20): nenhum pedido recusado é aprovado para ver o que teria "
              "acontecido.",
              *(["- **Os casos foram escolhidos, não sorteados** (o benchmark da fase 8): as taxas valem para estes "
                 "casos, que são os difíceis, e não para a carteira. A seção 6 mostra a distribuição inteira."]
                if escolhidos else
                ["- **Todos os pedidos do ambiente, com IA.** Os casos-chave do benchmark (D18), escolhidos entre os "
                 "difíceis, estão marcados na tabela dos casos; a estabilidade é medida nas fichas repetidas (D21)."]),
              "",
              "## 2. Conferências", ""]
    texto.append(f"Em todas as {len(todas_as_execucoes(r))} execuções lidas, as repetições da estabilidade também (D21).")
    texto.append("")
    for nome, lista in furos.items():
        texto.append(f"- {nome}: " + ("nenhum furo" if not lista else f"**{len(lista)}**: " + "; ".join(lista)))
    pegos = numeros_pegos(r)
    texto.append("- números fora da trilha que a conferência do fluxo pegou e pediu de novo (não saíram na decisão): "
                 + ("nenhum" if not pegos else f"{len(pegos)}: " + "; ".join(pegos)))
    texto += [f"- **O método funciona (D21)?** {funciona(resultados, furos)}.", "", "## 3. Indicadores medidos", ""]
    for i in medidos:
        res = resultados[i.id]
        texto += [f"### {i.nome} (`{i.id}`)", "", f"{i.definicao}", ""]
        texto.append("- " + "; ".join(f"{k}: **{_fmt(v, k, i.unidade)}**" for k, v in res.valores.items()))
        if res.nota:
            texto.append(f"- {res.nota}")
        texto.append("")
        texto += _tabela(res.tabela)
        if i.id == "estabilidade" and any("sorteados" in g["fichas repetidas"] for g in por_grupo):
            texto += ["Os casos do benchmark foram escolhidos entre os difíceis; os sorteados fora dele diminuem esse "
                      "viés (D21 revista). O número acima soma os dois grupos:", "", *_tabela(por_grupo)]
        if i.id == "estabilidade" and juntou and origens_da_estabilidade(r):
            texto += ["De onde veio cada repetição:", "", *_tabela(origens_da_estabilidade(r))]
    casos_chave = None if escolhidos else _do_benchmark(None)
    texto += ["## 4. Os casos", "", *_tabela(tabela_dos_casos(r, com_origem=juntou, casos_chave=casos_chave))]
    pendentes = [s for s in r.ultimas if s["pedido_id"] in benchmark.PENDENTES_DA_D29]
    if pendentes:
        texto += ["## 5. A conferência das parcelas (D29)", ""]
        for s in pendentes:
            juiz = (s.get("dados") or {}).get("juiz") or {}
            texto += [f"### {s['pedido_id']}", "", f"- Ao vendedor: {s.get('mensagem_ao_vendedor')}",
                      *[f"- Juiz ({p.get('tipo')}): {p.get('problema')}" for p in juiz.get("pontos") or []], ""]
    if com_so_regras:
        texto += so_regras(ambiente, escolhidos)
    texto += ["## 7. Desenhados para produção, não medidos (D24)", "",
              *[f"- **{i.nome}** (`{i.id}`): {i.definicao} Janela: {i.janela}." for i in sem.indicadores
                if not i.medido_na_demonstracao], "",
              "## 8. Avisos (D19)", "", *(f"- {a}" for a in avisos or ["nenhum"]), ""]
    dados = {"info": info, "estabilidade_por_grupo": por_grupo, "conferencias": furos, "numeros_pegos": numeros_pegos(r), "avisos": avisos, "funciona": funciona(resultados, furos),
             "indicadores": {id: {"valores": res.valores, "tabela": res.tabela, "nota": res.nota}
                             for id, res in resultados.items()}}
    return "\n".join(texto), dados


def main() -> int:
    parser = argparse.ArgumentParser(description="O relatório da avaliação (fase 8), sem IA.")
    parser.add_argument("ambiente", choices=["dev", "staging", "prod"])
    parser.add_argument("--origem", choices=["api", "claude_code", "simulado"], default="api")
    parser.add_argument("--benchmark", action="store_true", help="só os pedidos de avaliacao/benchmark.yml")
    parser.add_argument("--juntar-com", action="append", default=[], choices=saidas.ORIGENS_QUE_SE_JUNTAM,
                        help="junta as execuções desta outra origem (API e Claude Code; C27)")
    parser.add_argument("--saida", help="grava o relatório neste arquivo (por exemplo, docs/resultados.md)")
    args = parser.parse_args()
    try:
        pedidos = benchmark.pedidos() if args.benchmark else None
        texto, dados = gerar(args.ambiente, args.origem, pedidos, juntar=tuple(args.juntar_com),
                             com_sorteados=args.benchmark)
    except (SemExecucoes, FileNotFoundError, ValueError) as erro:
        print(erro)
        return 2
    if args.saida:
        destino = Path(args.saida)
    else:
        pasta = saidas.pasta_da_origem(args.origem) / "relatorios"
        pasta.mkdir(parents=True, exist_ok=True)
        destino = pasta / f"{args.ambiente}_{datetime.now(UTC):%Y%m%dT%H%M%S%fZ}.md"
    destino.write_text(texto, encoding="utf-8")
    if not args.saida:  # o .json fica ao lado só nos relatórios de saidas/
        destino.with_suffix(".json").write_text(json.dumps(dados, ensure_ascii=False, indent=1, default=str),
                                                encoding="utf-8")
    print(texto.split("## 3.")[0])
    print(f"Avisos: {len(dados['avisos'])}. Gravado em {destino}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
