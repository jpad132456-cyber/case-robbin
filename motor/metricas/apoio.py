"""Contas de apoio das métricas: datas, compras líquidas e títulos.

Nada aqui é métrica da semântica: são as peças repetidas que várias métricas
usam (a janela de 12 meses, o valor líquido de uma compra, se um título estava
pago na data do pedido). Ficam num lugar só para todas contarem igual.
"""

import calendar
from collections import defaultdict
from dataclasses import dataclass, field
from datetime import date, timedelta
from decimal import ROUND_HALF_UP, Decimal
from statistics import median

# Um mês médio em dias (365,25 ÷ 12): converte o intervalo entre compras, em
# dias, para meses. Conversão de unidade, não número da política.
DIAS_POR_MES = Decimal("30.4375")
CENTAVO = Decimal("0.01")


def menos_meses(dia: date, meses: int) -> date:
    """O mesmo dia, `meses` antes (o último dia do mês, se o dia não existe nele)."""
    total = dia.year * 12 + dia.month - 1 - meses
    ano, mes = divmod(total, 12)
    ultimo = calendar.monthrange(ano, mes + 1)[1]
    return date(ano, mes + 1, min(dia.day, ultimo))


def mais_meses(dia: date, meses: int) -> date:
    return menos_meses(dia, -meses)


def meses_inteiros(inicio: date, fim: date) -> int:
    """Meses inteiros de `inicio` até `fim` (0 se fim antes de completar um mês)."""
    meses = (fim.year - inicio.year) * 12 + fim.month - inicio.month
    if fim.day < inicio.day and not (fim.day == calendar.monthrange(fim.year, fim.month)[1]):
        meses -= 1
    return max(meses, 0)


def mes(dia: date) -> tuple[int, int]:
    return dia.year, dia.month


def mes_menos(m: tuple[int, int], n: int) -> tuple[int, int]:
    total = m[0] * 12 + m[1] - 1 - n
    return total // 12, total % 12 + 1


def meses_do_calendario(inicio: date, fim: date) -> int:
    """Quantos meses do calendário de `inicio` a `fim`, contando os dois."""
    return (fim.year - inicio.year) * 12 + fim.month - inicio.month + 1


def na_janela(dia: date, inicio_exclusivo: date, fim_inclusivo: date) -> bool:
    return inicio_exclusivo < dia <= fim_inclusivo


def razao(a, b) -> Decimal | None:
    if a is None or b is None or Decimal(b) == 0:
        return None
    return Decimal(a) / Decimal(b)


def pct(a, b) -> Decimal | None:
    r = razao(a, b)
    return None if r is None else r * 100


def arredondar(valor, casas: str = "0.01"):
    if valor is None:
        return None
    return Decimal(valor).quantize(Decimal(casas), rounding=ROUND_HALF_UP)


def mediana(valores: list[Decimal]) -> Decimal | None:
    return Decimal(median(valores)) if valores else None


def intervalo_medio_dias(datas: list[date]) -> Decimal | None:
    """Intervalo médio entre datas distintas consecutivas; None com menos de duas."""
    distintas = sorted(set(datas))
    if len(distintas) < 2:
        return None
    return Decimal((distintas[-1] - distintas[0]).days) / (len(distintas) - 1)


# --- Compras líquidas -----------------------------------------------------------

@dataclass(frozen=True)
class Item:
    """Uma compra numa categoria, líquida de devoluções, garantias e cancelamentos parciais."""

    compra_id: str
    data: date
    categoria: str
    bruto: Decimal
    liquido: Decimal


def compras_liquidas(compras: list[dict], devolucoes: list[dict]) -> list[Item]:
    """As compras não canceladas, por compra e categoria, com o valor líquido (D16u).

    As devoluções descontam da compra de origem (mesma compra e categoria). O
    corte na data do pedido já foi feito na ficha: só entram as devoluções
    conhecidas até ela.
    """
    devolvido: dict[tuple, Decimal] = defaultdict(Decimal)
    for d in devolucoes:
        devolvido[(d["compra_id"], d.get("categoria"))] += Decimal(d.get("valor") or 0)
    brutos: dict[tuple, Decimal] = defaultdict(Decimal)
    datas: dict[tuple, date] = {}
    for c in compras:
        if c.get("cancelada"):
            continue
        chave = (c["compra_id"], c["categoria"])
        brutos[chave] += Decimal(c.get("valor_bruto") or 0)
        datas[chave] = min(datas.get(chave, c["data"]), c["data"])
    return sorted((Item(cid, datas[(cid, cat)], cat, bruto, bruto - devolvido.get((cid, cat), Decimal(0)))
                   for (cid, cat), bruto in brutos.items()), key=lambda i: (i.data, i.compra_id, i.categoria))


def da_janela(itens: list[Item], dia: date, meses: int, ate_meses: int = 0) -> list[Item]:
    """Os itens com data em (dia − meses, dia − ate_meses]."""
    inicio, fim = menos_meses(dia, meses), menos_meses(dia, ate_meses)
    return [i for i in itens if na_janela(i.data, inicio, fim)]


def soma(itens: list[Item]) -> Decimal:
    return sum((i.liquido for i in itens), Decimal(0))


def meses_ativos(itens: list[Item]) -> int:
    return len({mes(i.data) for i in itens})


def por_categoria(itens: list[Item]) -> dict[str, list[Item]]:
    saida: dict[str, list[Item]] = defaultdict(list)
    for i in itens:
        saida[i.categoria].append(i)
    return dict(saida)


def giro(itens_12m: list[Item], todos: list[Item], minimo_de_compras: int) -> dict[str, dict]:
    """Ciclo de giro por categoria (D16h): o intervalo médio entre compras da categoria.

    Com menos de `minimo_de_compras` compras na categoria (contadas pelo código
    da compra), vale o intervalo geral do lojista nos 12 meses; sem ele (menos
    de duas datas), o intervalo geral de todo o histórico.
    """
    geral = intervalo_medio_dias([i.data for i in itens_12m])
    fonte_geral = "intervalo geral, 12 meses"
    if geral is None:
        geral = intervalo_medio_dias([i.data for i in todos])
        fonte_geral = "intervalo geral, todo o histórico"
    saida = {}
    for categoria, itens in por_categoria(itens_12m).items():
        compras = len({i.compra_id for i in itens})
        if compras >= minimo_de_compras:
            saida[categoria] = {"dias": intervalo_medio_dias([i.data for i in itens]), "compras": compras,
                                "fonte": "da categoria"}
        else:
            saida[categoria] = {"dias": geral, "compras": compras, "fonte": fonte_geral}
    return saida


# --- Títulos com a distribuidora -------------------------------------------------

@dataclass
class Titulo:
    titulo_id: str
    vencimento: date
    devido: Decimal
    partes: list[tuple[date, Decimal]] = field(default_factory=list)  # (data, valor) pagos até o pedido

    def pago_ate(self, dia: date) -> Decimal:
        return sum((v for d, v in self.partes if d <= dia), Decimal(0))

    def em_aberto(self) -> bool:
        """Ainda devia algo na data do pedido (as partes já vêm cortadas)."""
        return self.pago_ate(date.max) < self.devido - CENTAVO

    def atraso(self, dia: date) -> int:
        """Dias de atraso: até a última parte paga ou, se em aberto, até o pedido."""
        if self.vencimento >= dia and self.em_aberto():
            return 0
        fim = dia if self.em_aberto() else max((d for d, _ in self.partes), default=self.vencimento)
        return max((fim - self.vencimento).days, 0)

    def atraso_efetivo(self, dia: date, tolerancia: int) -> int:
        """O atraso, com a tolerância de "em dia" (D16v): até ela, zero; passou, o atraso inteiro."""
        dias = self.atraso(dia)
        return 0 if dias <= tolerancia else dias

    def pago_em_dia(self, tolerancia: int = 0) -> Decimal:
        return min(self.pago_ate(self.vencimento + timedelta(days=tolerancia)), self.devido)


def titulos(pagamentos: list[dict]) -> list[Titulo]:
    """Os títulos do lojista, juntando as partes pagas de cada um (a ficha já cortou o que foi pago depois)."""
    por_titulo: dict[str, Titulo] = {}
    for p in pagamentos:
        t = por_titulo.get(p["titulo_id"])
        if t is None:
            t = por_titulo[p["titulo_id"]] = Titulo(p["titulo_id"], p["vencimento"], Decimal(p["valor_devido"] or 0))
        t.vencimento = min(t.vencimento, p["vencimento"])
        t.devido = max(t.devido, Decimal(p["valor_devido"] or 0))
        if p.get("data_pagamento") is not None and p.get("valor_pago") is not None:
            t.partes.append((p["data_pagamento"], Decimal(p["valor_pago"])))
    return sorted(por_titulo.values(), key=lambda t: (t.vencimento, t.titulo_id))


def vencidos_na_janela(ts: list[Titulo], dia: date, meses: int, ate_meses: int = 0) -> list[Titulo]:
    """Títulos que venceram em (dia − meses, dia − ate_meses], antes do dia do pedido."""
    inicio, fim = menos_meses(dia, meses), menos_meses(dia, ate_meses)
    return [t for t in ts if inicio < t.vencimento <= fim and t.vencimento < dia]


def pct_em_dia(ts: list[Titulo], tolerancia: int = 0) -> Decimal | None:
    devido = sum((t.devido for t in ts), Decimal(0))
    return pct(sum((t.pago_em_dia(tolerancia) for t in ts), Decimal(0)), devido) if ts else None


def atraso_grave_ou_inadimplencia(ts: list[Titulo], dia: date, grave: int, inadimplencia: int) -> bool:
    """Atraso grave em aberto na data, ou inadimplência em qualquer momento até ela (D14)."""
    return any((t.em_aberto() and t.vencimento < dia and (dia - t.vencimento).days >= grave)
               or t.atraso(dia) >= inadimplencia for t in ts)


def dias_para_meses(dias: Decimal | None) -> Decimal | None:
    return None if dias is None else Decimal(dias) / DIAS_POR_MES


def menos_dias(dia: date, dias: int) -> date:
    return dia - timedelta(days=dias)


# --- O que várias métricas do mesmo pedido usam (guardado no contexto) ----------

def itens_do_lojista(ctx) -> list[Item]:
    """As compras líquidas do lojista até a data do pedido."""
    if "itens" not in ctx.memoria:
        ctx.memoria["itens"] = compras_liquidas(ctx.ficha.t("compras"), ctx.ficha.t("devolucoes"))
    return ctx.memoria["itens"]


def itens_12m(ctx) -> list[Item]:
    return da_janela(itens_do_lojista(ctx), ctx.ficha.dia, ctx.politica.definicoes.janela_meses)


def titulos_do_lojista(ctx) -> list[Titulo]:
    if "titulos" not in ctx.memoria:
        ctx.memoria["titulos"] = titulos(ctx.ficha.t("pagamentos_distribuidora"))
    return ctx.memoria["titulos"]


def compras_totais_verificadas(ctx) -> Decimal | None:
    """Compras de todos os fornecedores em 12 meses, pelas notas fiscais autorizadas (D16m).

    Só com a autorização chegada e com notas no pedido; senão, None.
    """
    if not ctx.autorizacao:
        return None
    notas = ctx.ficha.t("autorizados_notas_fiscais")
    dia = ctx.ficha.dia
    inicio = menos_meses(dia, ctx.politica.definicoes.janela_meses)
    total = sum((Decimal(n["valor"] or 0) for n in notas if n.get("data") and inicio < n["data"] <= dia), Decimal(0))
    return total if notas and total > 0 else None
