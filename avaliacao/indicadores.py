"""Os indicadores medidos na demonstração (fase 8; plano, seção 6.1).

Uma função por indicador de `semantica/indicadores.yml` com
`medido_na_demonstracao: true`, registrada pelo mesmo id (um teste confere a
correspondência nos dois sentidos, como nas métricas do motor). Cada função lê
as execuções gravadas (`avaliacao/saidas.py`) e devolve um `Resultado`:
- `valores`: os números do indicador, cada um com um nome (a "parte"); os
  alertas da D19 leem daqui;
- `tabela`: linhas para o relatório;
- `nota`: o que explica o número (por exemplo, por que não foi medido).

Nada aqui chama IA nem muda decisão: são contas sobre o que já foi gravado.
Taxas são frações (0,25 = 25%); dinheiro em reais ou dólares; tempo em segundos.
"""

import json
import statistics
from collections import Counter, defaultdict
from dataclasses import dataclass, field
from decimal import Decimal
from pathlib import Path
from typing import Callable

from avaliacao.saidas import passou_pelos_agentes
from fluxo import estados as E
from fluxo.parecer import pontos_que_marcam

CONCEDE = ("aprovar", "aprovar uma parte", "aprovar com condição")
DECISOES = ("aprovar", "aprovar uma parte", "aprovar com condição", "pedir dado", "mandar para analista", "recusar")
NIVEIS = ("alta", "média", "baixa", "pagamento único")
ESTADOS_OBRIGATORIOS = (E.RECEBIDO, E.DADOS_CONFERIDOS, E.FICHA_MONTADA, E.METRICAS, E.REGRAS, E.PARECER)
COM_AGENTES_OBRIGATORIOS = (E.LIMPEZA, E.AGENTES)
# Depois dos agentes, o Decisor, as travas e o juiz; salvo quando a análise foi ao
# analista no meio (resposta recusada duas vezes, orçamento, erro: C32), que pula para o parecer.
ATE_O_FIM = (E.DECISOR, E.TRAVAS, E.JUIZ)
REPETICOES = 3  # D21


@dataclass
class Rodada:
    """O que os indicadores leem."""

    ultimas: list[dict]  # a última execução gravada de cada pedido
    repeticoes: dict[str, list[dict]]  # por pedido, todas as gravadas da mesma versão
    tipos: dict[str, str]  # lojista -> tipo de lojista (D16t)
    pares: dict[str, list[str]]  # par gêmeo -> lojistas (D17); vazio se a base não traz


@dataclass
class Resultado:
    valores: dict[str, float | int | None]
    tabela: list[dict] = field(default_factory=list)
    nota: str | None = None


REGISTRO: dict[str, Callable[[Rodada], Resultado]] = {}


def indicador(id: str):
    def registrar(funcao):
        REGISTRO[id] = funcao
        return funcao

    return registrar


# --- o que se lê de cada execução --------------------------------------------------------

def decisao(s: dict) -> str:
    return (s.get("decisao") or {}).get("decisao") or "—"


def concede(s: dict) -> bool:
    return decisao(s) in CONCEDE


def chave_final(s: dict) -> tuple:
    """Decisão e categoria (a categoria só conta quando a decisão concede)."""
    d = s.get("decisao") or {}
    return (d.get("decisao"), d.get("categoria_pct") if d.get("decisao") in CONCEDE else None)


def chave_do_motor(s: dict) -> tuple:
    """A decisão só com regras na mesma ficha (depois da leitura da conversa), D25."""
    dados = s.get("dados") or {}
    partida = dados.get("partida") or {}
    return (partida.get("decisao"), dados.get("categoria_pct") if partida.get("decisao") in CONCEDE else None)


def _ultimo(s: dict, estado: str) -> dict:
    passos = [p for p in s.get("trilha") or [] if p.get("estado") == estado]
    return passos[-1] if passos else {}


def valor_pedido(s: dict) -> Decimal | None:
    pedido = (_ultimo(s, E.FICHA_MONTADA).get("respondeu") or {}).get("pedido") or {}
    return Decimal(str(pedido["valor"])) if pedido.get("valor") not in (None, "") else None


def valor_concedido(s: dict) -> Decimal:
    v = (s.get("decisao") or {}).get("valor")
    return Decimal(str(v)) if concede(s) and v not in (None, "") else Decimal(0)


def compras_mensais(s: dict) -> Decimal | None:
    metricas = (_ultimo(s, E.METRICAS).get("respondeu") or {}).get("metricas") or {}
    v = (metricas.get("compras_mensais") or {}).get("valor")
    return Decimal(str(v)) if v not in (None, "") else None


def caminho(s: dict) -> str:
    d = s.get("decisao") or {}
    if d.get("por") == "regra dura":
        return "regra dura"
    if passou_pelos_agentes(s):
        return "agentes"
    return "Python, sem agentes"


def motivo(s: dict) -> str:
    return (s.get("parecer") or {}).get("motivo_de_nao_estar_pre_aprovado") or "— (sem Triagem)"


def esperou(s: dict) -> bool:
    """A análise parou (FALTA_DADO com a espera religada, ou AGUARDANDO_IA) e foi retomada depois."""
    return any(p.get("estado") in ("RETOMADA", E.AGUARDANDO_IA) for p in s.get("trilha") or [])


def fracao(parte: int | float, todo: int | float) -> float | None:
    return round(parte / todo, 4) if todo else None


def percentil(valores: list[float], p: int) -> float | None:
    """Percentil pelo posto mais próximo (sem interpolação)."""
    if not valores:
        return None
    ordenados = sorted(valores)
    posto = max(1, -(-p * len(ordenados) // 100))
    return ordenados[posto - 1]


def mediana(valores: list[float]) -> float | None:
    return statistics.median(valores) if valores else None


# --- os indicadores ---------------------------------------------------------------------

@indicador("completude_da_trilha")
def completude_da_trilha(r: Rodada) -> Resultado:
    incompletas = []
    for s in r.ultimas:
        estados = {p.get("estado") for p in s.get("trilha") or []}
        faltam = [e for e in ESTADOS_OBRIGATORIOS if e not in estados]
        if passou_pelos_agentes(s):
            faltam += [e for e in COM_AGENTES_OBRIGATORIOS if e not in estados]
            if decisao(s) != "mandar para analista":
                faltam += [e for e in ATE_O_FIM if e not in estados]
        faltam += [c for c in ("parecer", "revisao", "versoes", "tempo_s", "custo_usd") if s.get(c) is None]
        faltam += [f"passo {p.get('estado')} sem {c}" for p in s.get("trilha") or []
                   for c in ("inicio", "tempo_s") if c not in p]
        if faltam:
            incompletas.append({"pedido": s["pedido_id"], "falta": ", ".join(faltam)})
    n = len(r.ultimas)
    return Resultado({"completude": fracao(n - len(incompletas), n)}, incompletas)


@indicador("decisoes_por_caminho")
def decisoes_por_caminho(r: Rodada) -> Resultado:
    contagem = Counter((motivo(s), caminho(s), decisao(s)) for s in r.ultimas)
    por_caminho = Counter(caminho(s) for s in r.ultimas)
    n = len(r.ultimas)
    tabela = [{"motivo": m, "caminho": c, "decisão": d, "pedidos": k, "parte": fracao(k, n)}
              for (m, c, d), k in sorted(contagem.items())]
    return Resultado({c: fracao(k, n) for c, k in sorted(por_caminho.items())}, tabela,
                     "O motivo de não estar pré-aprovado é dado pela Triagem (IA); sem agentes, não há motivo.")


@indicador("taxa_de_aprovacao")
def taxa_de_aprovacao(r: Rodada) -> Resultado:
    n = len(r.ultimas)
    contagem = Counter(decisao(s) for s in r.ultimas)
    valores = {d: fracao(contagem.get(d, 0), n) for d in DECISOES}
    valores["concessão (as três de aprovar)"] = fracao(sum(contagem.get(d, 0) for d in CONCEDE), n)
    return Resultado(valores, [{"decisão": d, "pedidos": contagem.get(d, 0)} for d in DECISOES])


@indicador("valor_concedido_sobre_pedido")
def valor_concedido_sobre_pedido(r: Rodada) -> Resultado:
    concedidas = [s for s in r.ultimas if concede(s) and valor_pedido(s)]
    pedido = sum((valor_pedido(s) for s in concedidas), Decimal(0))
    concedido = sum((valor_concedido(s) for s in concedidas), Decimal(0))
    return Resultado({"concedido ÷ pedido": fracao(float(concedido), float(pedido)),
                      "concedido (R$)": float(concedido), "pedido (R$)": float(pedido)})


@indicador("decisoes_por_nivel_de_confianca")
def decisoes_por_nivel_de_confianca(r: Rodada) -> Resultado:
    concedidas = [s for s in r.ultimas if concede(s)]
    por_nivel = defaultdict(list)
    for s in concedidas:
        por_nivel[(s.get("decisao") or {}).get("nivel_de_confianca") or "—"].append(s)
    tabela = []
    for nivel in (*NIVEIS, *sorted(set(por_nivel) - set(NIVEIS))):
        grupo = por_nivel.get(nivel, [])
        if not grupo:
            continue
        partes = [float(valor_concedido(s) / valor_pedido(s)) for s in grupo if valor_pedido(s)]
        tabela.append({"nível": nivel, "pedidos": len(grupo), "parte": fracao(len(grupo), len(concedidas)),
                       "parcelas": sorted({(s.get("decisao") or {}).get("numero_de_parcelas") for s in grupo} - {None}),
                       "mediana concedido ÷ pedido": round(mediana(partes), 4) if partes else None})
    return Resultado({linha["nível"]: linha["parte"] for linha in tabela}, tabela)


@indicador("parcela_sobre_compras_mensais")
def parcela_sobre_compras_mensais(r: Rodada) -> Resultado:
    por_nivel = defaultdict(list)
    for s in r.ultimas:
        d = s.get("decisao") or {}
        compras = compras_mensais(s)
        if not concede(s) or not d.get("parcelas") or not compras:
            continue
        maior = max(Decimal(str(p["valor"])) for p in d["parcelas"])
        por_nivel[d.get("nivel_de_confianca") or "—"].append(float(maior / compras))
    todas = [x for v in por_nivel.values() for x in v]
    tabela = [{"nível": n, "pedidos": len(v), "mediana": round(mediana(v), 4), "maior": round(max(v), 4)}
              for n, v in sorted(por_nivel.items(), key=lambda kv: (NIVEIS + (kv[0],)).index(kv[0]))]
    return Resultado({"mediana": round(mediana(todas), 4) if todas else None,
                      "maior": round(max(todas), 4) if todas else None}, tabela)


@indicador("mudanca_de_categoria_pela_ia")
def mudanca_de_categoria_pela_ia(r: Rodada) -> Resultado:
    com_ia = [s for s in r.ultimas if passou_pelos_agentes(s)]
    subiu = desceu = mudou_a_decisao = menor = 0
    tabela = []
    for s in com_ia:
        motor, final = chave_do_motor(s), chave_final(s)
        d = s.get("decisao") or {}
        if motor[0] != final[0]:
            mudou_a_decisao += 1
            efeito = f"decisão: {motor[0]} → {final[0]}"
        elif (motor[1] or 0) < (final[1] or 0):
            subiu += 1
            efeito = f"subiu: {motor[1]}% → {final[1]}%"
        elif (motor[1] or 0) > (final[1] or 0):
            desceu += 1
            efeito = f"desceu: {motor[1]}% → {final[1]}%"
        else:
            efeito = None
        proposto, permitido = d.get("valor_proposto"), d.get("valor_permitido")
        if proposto not in (None, "") and permitido not in (None, "") and Decimal(str(proposto)) < Decimal(str(permitido)):
            menor += 1
            efeito = (efeito + "; " if efeito else "") + f"valor menor: {proposto} (permitido {permitido})"
        if efeito:
            tabela.append({"pedido": s["pedido_id"], "o que a IA mudou": efeito})
    n = len(com_ia)
    return Resultado({"subiu": fracao(subiu, n), "desceu": fracao(desceu, n),
                      "mudou a decisão": fracao(mudou_a_decisao, n), "propôs valor menor": fracao(menor, n),
                      "análises com agentes": n}, tabela)


@indicador("concordancia_regras_e_ia")
def concordancia_regras_e_ia(r: Rodada) -> Resultado:
    diferentes = [s for s in r.ultimas if chave_do_motor(s) != chave_final(s)]
    tabela = [{"pedido": s["pedido_id"], "só regras": _texto(chave_do_motor(s)), "com IA": _texto(chave_final(s)),
               "por quê": (s.get("decisao") or {}).get("por")} for s in diferentes]
    n = len(r.ultimas)
    return Resultado({"concordância": fracao(n - len(diferentes), n)}, tabela,
                     "Só regras: a decisão de partida do Python na mesma ficha, depois da leitura da conversa (D25).")


def _texto(chave: tuple) -> str:
    return f"{chave[0]} ({chave[1]}%)" if chave[1] is not None else str(chave[0])


def agrupar_iguais(grupos: dict[str, list[dict]]) -> tuple[int, list[dict]]:
    """Quantos grupos têm a mesma decisão e categoria em todos; e as linhas dos que não têm."""
    iguais, diferentes = 0, []
    for nome, execucoes in sorted(grupos.items()):
        chaves = [chave_final(s) for s in execucoes]
        if len(set(chaves)) == 1:
            iguais += 1
        else:
            diferentes.append({"grupo": nome, "decisões": "; ".join(_texto(c) for c in chaves)})
    return iguais, diferentes


def execucoes_iguais(execucoes: list[dict]) -> int:
    """Quantas execuções da ficha dão a decisão e a categoria mais comuns entre elas (3 de 3, 2 de 3, 1 de 3)."""
    return Counter(chave_final(s) for s in execucoes).most_common(1)[0][1]


def grupos_da_estabilidade(r: Rodada) -> dict[str, list[dict]]:
    """Por pedido, as últimas 3 execuções da mesma versão (D21); só os pedidos que têm as 3."""
    return {p: v[-REPETICOES:] for p, v in r.repeticoes.items() if len(v) >= REPETICOES}


def conta_da_estabilidade(grupos: dict[str, list[dict]]) -> tuple[int, int]:
    """Execuções iguais (à mais comum da sua ficha) e execuções, somadas nas fichas (D21 revista)."""
    return sum(execucoes_iguais(v) for v in grupos.values()), sum(len(v) for v in grupos.values())


@indicador("estabilidade")
def estabilidade(r: Rodada) -> Resultado:
    grupos = grupos_da_estabilidade(r)
    if not grupos:
        return Resultado({"estabilidade": None, "pedidos repetidos": 0},
                         nota=f"Não medida: nenhum pedido com {REPETICOES} execuções gravadas na mesma versão "
                              "(a estabilidade não rodou, ou a cota não deu).")
    iguais, execucoes = conta_da_estabilidade(grupos)
    diferentes = [{"grupo": p, "execuções iguais": f"{execucoes_iguais(v)} de {len(v)}",
                   "decisões": "; ".join(_texto(chave_final(s)) for s in v)}
                  for p, v in sorted(grupos.items()) if execucoes_iguais(v) < len(v)]
    return Resultado({"estabilidade": fracao(iguais, execucoes), "pedidos repetidos": len(grupos)}, diferentes)


@indicador("pares_gemeos_iguais")
def pares_gemeos_iguais(r: Rodada) -> Resultado:
    if not r.pares:
        return Resultado({"iguais": None, "pares": 0}, nota="A base não traz pares gêmeos: não medido.")
    por_lojista = {s["lojista_id"]: s for s in r.ultimas}
    grupos = {par: [por_lojista[l] for l in lojistas] for par, lojistas in r.pares.items()
              if len(lojistas) >= 2 and all(l in por_lojista for l in lojistas)}
    if not grupos:
        return Resultado({"iguais": None, "pares": 0}, nota="Nenhum par gêmeo com os dois lojistas analisados.")
    iguais, diferentes = agrupar_iguais(grupos)
    return Resultado({"iguais": fracao(iguais, len(grupos)), "pares": len(grupos)}, diferentes)


@indicador("decisoes_por_segmento")
def decisoes_por_segmento(r: Rodada) -> Resultado:
    por_tipo = defaultdict(list)
    for s in r.ultimas:
        por_tipo[r.tipos.get(s["lojista_id"]) or "—"].append(s)
    tabela = [{"tipo de lojista": t, "pedidos": len(g), "concessão": fracao(sum(concede(s) for s in g), len(g)),
               "analista": fracao(sum(decisao(s) == "mandar para analista" for s in g), len(g)),
               "recusa": fracao(sum(decisao(s) == "recusar" for s in g), len(g))} for t, g in sorted(por_tipo.items())]
    return Resultado({linha["tipo de lojista"]: linha["concessão"] for linha in tabela}, tabela)


@indicador("tempo_ate_a_decisao")
def tempo_ate_a_decisao(r: Rodada) -> Resultado:
    tempos = [float(s["tempo_s"]) for s in r.ultimas if s.get("tempo_s") is not None]
    por_caminho = defaultdict(list)
    for s in r.ultimas:
        if s.get("tempo_s") is not None:
            por_caminho[caminho(s)].append(float(s["tempo_s"]))
    tabela = [{"caminho": c, "pedidos": len(v), "mediana (s)": round(mediana(v), 1), "p95 (s)": round(percentil(v, 95), 1)}
              for c, v in sorted(por_caminho.items())]
    return Resultado({"mediana": round(mediana(tempos), 1) if tempos else None,
                      "p95": round(percentil(tempos, 95), 1) if tempos else None,
                      "análises que pararam e retomaram": sum(esperou(s) for s in r.ultimas)}, tabela)


@indicador("custo_por_analise")
def custo_por_analise(r: Rodada) -> Resultado:
    custos = [float(s.get("custo_usd") or 0) for s in r.ultimas]
    por_caminho = defaultdict(list)
    for s in r.ultimas:
        por_caminho[caminho(s)].append((float(s.get("custo_usd") or 0), int(s.get("chamadas") or 0)))
    tabela = [{"caminho": c, "pedidos": len(v), "mediana (US$)": round(mediana([x for x, _ in v]), 4),
               "chamadas (mediana)": mediana([k for _, k in v])} for c, v in sorted(por_caminho.items())]
    return Resultado({"mediana": round(mediana(custos), 4) if custos else None,
                      "p95": round(percentil(custos, 95), 4) if custos else None,
                      "total": round(sum(custos), 4), "chamadas": sum(int(s.get("chamadas") or 0) for s in r.ultimas)},
                     tabela)


@indicador("pareceres_apontados_pelo_juiz")
def pareceres_apontados_pelo_juiz(r: Rodada) -> Resultado:
    julgados = [s for s in r.ultimas if ((s.get("dados") or {}).get("juiz")) is not None]
    # Quem marca é o Python, pelos pontos do juiz (os que poderiam mudar a decisão e os da D17), como no fluxo.
    marcados = [s for s in julgados if juiz_marcou(s)]
    escolhas = Counter()
    for s in marcados:
        arquivo = Path(s.get("_arquivo") or "")
        achadas = sorted(arquivo.parent.glob(f"{s['execucao']}.revisao_*.json")) if s.get("_arquivo") else []
        escolhas["sem escolha do dono" if not achadas else _escolha(achadas[-1])] += 1
    return Resultado({"marcados": fracao(len(marcados), len(julgados)), "pareceres julgados": len(julgados)},
                     [{"escolha do dono da política": e, "pareceres": k} for e, k in sorted(escolhas.items())])


def juiz_marcou(s: dict) -> bool:
    """Se os pontos do juiz mandaram a análise à revisão (fluxo/parecer.pontos_que_marcam)."""
    return bool(pontos_que_marcam((s.get("dados") or {}).get("juiz")))


def _escolha(arquivo: Path) -> str:
    return json.loads(arquivo.read_text(encoding="utf-8")).get("escolha") or "—"


@indicador("trechos_tirados_pela_limpeza")
def trechos_tirados_pela_limpeza(r: Rodada) -> Resultado:
    limpas = [s for s in r.ultimas if any(p.get("estado") == E.LIMPEZA for p in s.get("trilha") or [])]
    por_categoria = Counter()
    com_trecho = 0
    for s in limpas:
        tirados = (s.get("parecer") or {}).get("limpeza") or []
        com_trecho += bool(tirados)
        for t in tirados:
            por_categoria[t.get("categoria") or "—"] += int(t.get("vezes") or 1)
    return Resultado({"análises com trecho tirado": fracao(com_trecho, len(limpas)),
                      "trechos": sum(por_categoria.values())},
                     [{"categoria": c, "trechos": k} for c, k in por_categoria.most_common()])


@indicador("exposicao_concedida")
def exposicao_concedida(r: Rodada) -> Resultado:
    por_lojista = defaultdict(Decimal)
    for s in r.ultimas:
        por_lojista[s["lojista_id"]] += valor_concedido(s)
    total = sum(por_lojista.values(), Decimal(0))
    maior = max(por_lojista.values(), default=Decimal(0))
    return Resultado({"total (R$)": float(total), "maior parte de um lojista": fracao(float(maior), float(total))})
