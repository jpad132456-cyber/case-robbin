"""A parte do Python no comprovante de pagamento (D22, desenho de produção).

1. `compromissos`: os títulos com a distribuidora em aberto que, pelo dado, já
   venceram ou vencem até a data do pedido. Só existem quando há uma janela entre
   a última atualização do lote e o pedido (`janela_do_lote`). Na demonstração a
   base é fixa e não há janela (vale a C25): devolve None, e o passo grava "não se
   aplica". O registro da Robbin é em tempo real, então a janela é a da
   distribuidora.
2. `pergunta`: pede o fato, sem indicar que resposta ajudaria (D13).
3. `conferir`: a IA leu e aceitou? O Python confere de novo: o trecho existe no
   comprovante, o valor cobre o que estava em aberto e a data não passa do pedido.
4. `aplicar`: o pagamento aceito entra na ficha como uma parte paga do título,
   declarada pelo vendedor; as métricas são recalculadas (nota e regra dura).
"""

from datetime import date
from decimal import Decimal

from motor.metricas.apoio import titulos
from preenchimento.conferir_entrada import trecho_existe

FONTE = "declarado pelo vendedor (comprovante)"


def compromissos(ficha, janela_do_lote: date | None) -> list[dict] | None:
    if janela_do_lote is None:
        return None
    saida = []
    for t in titulos(ficha.t("pagamentos_distribuidora")):
        aberto = t.devido - sum((v for _, v in t.partes), Decimal(0))
        if aberto > 0 and t.vencimento <= ficha.dia:
            saida.append({"credor": "distribuidora", "titulo_id": t.titulo_id, "vencimento": t.vencimento.isoformat(),
                          "valor_devido": str(t.devido), "valor_em_aberto": str(aberto),
                          "data_do_pedido": ficha.dia.isoformat()})
    return saida


def pergunta(c: dict) -> str:
    dia = date.fromisoformat(c["vencimento"]).strftime("%d/%m/%Y")
    return (f"O título de R$ {c['valor_em_aberto']} com vencimento em {dia} já foi pago à distribuidora? "
            "Se foi, cole o comprovante; se não, responda: não pago.")


def para_a_ia(c: dict) -> dict:
    return {k: c[k] for k in ("credor", "vencimento", "valor_em_aberto", "data_do_pedido")}


def conferir(leitura, c: dict, texto: str) -> tuple[bool, str]:
    if not leitura.aceito:
        return False, "a IA não aceitou o comprovante"
    if not trecho_existe(leitura.trecho, texto):
        return False, "o trecho não está no comprovante"
    if leitura.valor is None or Decimal(str(leitura.valor)) < Decimal(c["valor_em_aberto"]) - Decimal("0.01"):
        return False, "o valor não cobre o que estava em aberto"
    try:
        dia = date.fromisoformat(leitura.data or "")
    except ValueError:
        return False, "data do pagamento ilegível"
    if dia > date.fromisoformat(c["data_do_pedido"]):
        return False, "pagamento depois da data do pedido"
    return True, "comprovante conferido"


def aplicar(ficha, pagos: list[dict]) -> None:
    """Cada pagamento aceito vira uma parte paga do título, com a fonte declarada."""
    linhas = ficha.tabelas.setdefault("pagamentos_distribuidora", [])
    for p in pagos:
        linhas.append({"titulo_id": p["titulo_id"], "lojista_id": ficha.pedido["lojista_id"],
                       "vencimento": date.fromisoformat(p["vencimento"]), "valor_devido": Decimal(p["valor_devido"]),
                       "data_pagamento": date.fromisoformat(p["data"]), "valor_pago": Decimal(p["valor_em_aberto"]),
                       "fonte": FONTE})
