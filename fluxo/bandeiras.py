"""As bandeiras: o que a nota não viu neste pedido e que o Decisor precisa responder (fase 7).

A nota soma os critérios. O que fica fora dela só a IA pesa (D16a; politica.md,
seções 7 e 8): é para isso que os agentes existem. Para a IA não passar por
cima de um desses fatos em silêncio, o Python lista os que estão presentes no
pedido, e o Decisor responde a cada um:
- "pesa": o fato conta na proposta;
- "descartada": não conta neste caso, com o motivo;
- "mesmo fato": é o mesmo fato que outra bandeira (o id dela em
  "mesmo_fato_que"), e as duas contam como uma só.

O orquestrador confere que toda bandeira teve resposta, com motivo, como já
confere os números da justificativa: chama de novo uma vez e, na segunda falha,
manda ao analista. A marca de revisão (fluxo/parecer.py) usa o lado de cada uma.

Os lados:
- contra: sinal de fraude batido (seção 7) ou sinal à IA contra (seção 8);
- a favor: experiência verificada no setor (D16j) ou nota baixa por falta de
  histórico (D16b: os pontos perdidos vêm de "não se aplica", e não de sinal ruim);
- depende: compra extraordinária (o tipo de compra, D14), que pode ser bom
  negócio ou risco.
"""

from motor.limite import SINAIS_DE_FRAUDE

# Os sinais à IA da política (seção 8). Um teste confere que todo "Sinal à IA"
# da semântica está numa das duas listas.
SINAIS_A_IA_CONTRA = ("taxa_de_devolucao", "folga_de_pagamento", "renegociacao_recente", "consultas_de_credores",
                      "carteira_do_vendedor")
SINAIS_A_IA_A_FAVOR = ("experiencia_no_setor",)

CONTRA, A_FAVOR, DEPENDE = "contra", "a favor", "depende"
VEREDITOS = ("pesa", "descartada", "mesmo fato")


def _batido(resultados: dict, id: str) -> bool:
    r = resultados.get(id)
    return r is not None and r.valor is True


def ids_contra(resultados: dict) -> set[str]:
    """Os sinais contra presentes no pedido (servem de fato contra para recusar, D16a)."""
    return {id for id in (*SINAIS_DE_FRAUDE, *SINAIS_A_IA_CONTRA) if _batido(resultados, id)}


def listar(resultados: dict, semantica: dict) -> list[dict]:
    """As bandeiras do pedido, na ordem: contra, a favor, depende. Vazio: nada fora da nota."""
    saida = []

    def junta(id: str, lado: str, tipo: str):
        r = resultados[id].para_trilha()
        saida.append({"id": id, "nome": semantica[id].nome, "lado": lado, "tipo": tipo, "valor": r.get("valor"),
                      "detalhe": r.get("detalhe")})

    for id in SINAIS_DE_FRAUDE:
        if _batido(resultados, id):
            junta(id, CONTRA, "sinal de fraude")
    for id in SINAIS_A_IA_CONTRA:
        if _batido(resultados, id):
            junta(id, CONTRA, "sinal à IA")
    for id in SINAIS_A_IA_A_FAVOR:
        if _batido(resultados, id):
            junta(id, A_FAVOR, "sinal à IA")
    if _batido(resultados, "nota_baixa_por_falta_de_historico"):
        junta("nota_baixa_por_falta_de_historico", A_FAVOR, "marca da nota (D16b)")
    tipo = resultados.get("tipo_de_compra")
    if tipo is not None and tipo.valor == "extraordinária":
        junta("tipo_de_compra", DEPENDE, "tipo de compra")
    return saida


def sem_resposta(bandeiras: list[dict], respostas: list[dict]) -> list[str]:
    """Os ids das bandeiras sem resposta válida: sem veredito, sem motivo ou "mesmo fato" sem a outra bandeira."""
    ids = {b["id"] for b in bandeiras}
    respondidas = set()
    for r in respostas or []:
        id = r.get("id")
        if id not in ids or r.get("veredito") not in VEREDITOS or not (r.get("motivo") or "").strip():
            continue
        if r["veredito"] == "mesmo fato" and r.get("mesmo_fato_que") not in ids - {id}:
            continue
        respondidas.add(id)
    return [b["id"] for b in bandeiras if b["id"] not in respondidas]


def resumo(bandeiras: list[dict], respostas: list[dict] | None) -> list[dict]:
    """Cada bandeira com a resposta do Decisor (para o parecer e a revisão)."""
    por_id = {r.get("id"): r for r in respostas or []}
    return [{"id": b["id"], "nome": b["nome"], "lado": b["lado"], "tipo": b["tipo"],
             "veredito": (por_id.get(b["id"]) or {}).get("veredito"),
             "mesmo_fato_que": (por_id.get(b["id"]) or {}).get("mesmo_fato_que"),
             "motivo": (por_id.get(b["id"]) or {}).get("motivo")} for b in bandeiras]
