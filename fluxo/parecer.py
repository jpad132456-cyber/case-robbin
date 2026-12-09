"""O parecer, a mensagem ao vendedor, a conferência dos números e a marca de revisão (fase 7, seção 4).

O parecer é montado pelo Python, sem chamada a mais: a decisão final, os
números da trilha, o diagnóstico da Triagem, as justificativas dos agentes e do
Decisor nas palavras deles, e onde uma trava mudou a proposta.

- **Conferência dos números:** todo número de um texto da IA precisa estar no
  que ela recebeu (os fatos do Python, o pedido e as definições do glossário
  dela, tudo gravado na trilha). Contagens pequenas (0 a 10: "uma categoria",
  "dois sinais") não são conferidas. Um número aparece de muitos jeitos
  ("R$ 12.345,67", "12,3 mil", "75%"): cada forma vira os valores possíveis, e
  basta um bater com um número da trilha arredondado na mesma casa.
- **Mensagem ao vendedor (D13):** só a decisão e o que ele precisa para agir:
  o valor, as parcelas (quantas, de quanto, a primeira e a última vencendo em
  quantos dias, D29) e a condição. Nunca o motivo, nem o nível de confiança.
- **Revisão:** a análise em que a IA mudou a decisão do motor (ou uma trava
  cortou a proposta dela) fica marcada, com o antes e o depois; a decisão vale
  normalmente. Também fica marcada a que tem um sinal contra (bandeira de
  fraude ou sinal à IA contra) e terminou igual ao motor: é o caso em que a IA
  pode ter passado por cima do sinal sem que nada mudasse. O juiz também marca,
  mas só com um ponto que poderia mudar a decisão ou um ponto da D17 (atributo
  proibido, limpeza que falhou); os outros ficam gravados sem marcar. Quem
  decide é o dono da política.
"""

import re
from decimal import Decimal, InvalidOperation

from fluxo.limpeza import sem_o_trecho
from motor.limite import ANALISTA_, APROVAR, CONDICAO, PARTE, PEDIR, RECUSAR

# --- Números -------------------------------------------------------------------------

_NUMERO = re.compile(r"(?<![A-Za-z_\d])(\d+(?:[.,]\d+)*)(\s*mil\b)?", re.IGNORECASE)
CONTAGEM_ATE = 10


def _candidatos(token: str) -> list[tuple[Decimal, int]]:
    """Os valores possíveis de um número escrito, cada um com as casas decimais com que foi escrito."""
    saida = []

    def junta(texto: str):
        try:
            casas = len(texto.split(".")[1]) if "." in texto else 0
            saida.append((Decimal(texto), casas))
        except InvalidOperation:
            pass

    if "," in token and "." in token:
        if token.rfind(",") > token.rfind("."):
            junta(token.replace(".", "").replace(",", "."))  # 1.234,56
        else:
            junta(token.replace(",", ""))  # 1,234.56
    elif "," in token:
        junta(token.replace(",", "."))  # 1,5
        if re.fullmatch(r"\d{1,3}(,\d{3})+", token):
            junta(token.replace(",", ""))  # 1,500 (milhar em inglês)
    elif "." in token:
        if token.count(".") == 1:
            junta(token)  # 0.8
        if re.fullmatch(r"\d{1,3}(\.\d{3})+", token):
            junta(token.replace(".", ""))  # 12.345 (milhar)
    else:
        junta(token)
    return saida


def numeros(texto: str) -> list[tuple[str, list[tuple[Decimal, int]]]]:
    """Cada número do texto, como escrito, e os valores possíveis (com "mil", × 1000)."""
    achados = []
    for m in _NUMERO.finditer(texto or ""):
        token, mil = m.group(1), m.group(2)
        cands = _candidatos(token)
        if mil:
            cands = [(v * 1000, c) for v, c in cands] + cands
        achados.append((m.group(0).strip(), cands))
    return achados


def permitidos(*textos: str) -> set[Decimal]:
    """Os números presentes nos textos (o que a IA recebeu), em todas as leituras possíveis."""
    return {v for t in textos for _, cands in numeros(t) for v, _ in cands}


def _bate(valor: Decimal, casas: int, conhecidos: set[Decimal], mil: bool) -> bool:
    quantum = Decimal(1).scaleb(-casas)
    for y in conhecidos:
        alvo = y / 1000 if mil else y
        try:
            if alvo.quantize(quantum) == (valor / 1000 if mil else valor).quantize(quantum):
                return True
        except InvalidOperation:
            continue
    return False


def fora_da_trilha(texto: str, conhecidos: set[Decimal]) -> list[str]:
    """Os números do texto que não estão na trilha (contagens de 0 a 10 não contam)."""
    fora = []
    for escrito, cands in numeros(texto):
        if not cands:
            continue
        if any(v == v.to_integral_value() and 0 <= v <= CONTAGEM_ATE for v, _ in cands):
            continue
        mil = "mil" in escrito.lower()
        if not any(_bate(v, c, conhecidos, mil and v >= 1000) for v, c in cands):
            fora.append(escrito)
    return fora


# --- Mensagem ao vendedor (D13) -----------------------------------------------------------

def _reais(valor) -> str:
    inteiro, _, centavos = f"{Decimal(valor):.2f}".partition(".")
    return f"R$ {int(inteiro):,}".replace(",", ".") + f",{centavos}"


def _como_paga(final: dict) -> str:
    """O valor e como ele é pago: em parcelas mensais (D29) ou, com uma parcela só, no prazo."""
    parcelas = final.get("parcelas") or []
    if len(parcelas) <= 1:
        return f"{_reais(final['valor'])}, prazo de {final['prazo_dias']} dias."
    valores = [Decimal(str(p["valor"])) for p in parcelas]
    if len(set(valores)) == 1:
        quanto = f"{len(valores)} parcelas mensais de {_reais(valores[0])}"
    else:
        quanto = (f"{len(valores)} parcelas mensais ({', '.join(_reais(v) for v in valores[:-1])} e "
                  f"{_reais(valores[-1])})")
    return (f"{_reais(final['valor'])} em {quanto}; a primeira vence em {parcelas[0]['vencimento_dias']} dias "
            f"e a última em {parcelas[-1]['vencimento_dias']} dias.")


def _condicao(final: dict) -> str:
    """A liberação em partes; com duas parcelas, uma por parte (D29, decisão 11)."""
    parcelas = final.get("parcelas") or []
    if len(parcelas) == 2:
        return (" Condição: liberação em partes: a primeira metade sai agora e é paga em "
                f"{parcelas[0]['vencimento_dias']} dias; a segunda sai depois desse pagamento em dia e é paga em "
                f"{parcelas[1]['vencimento_dias']} dias.")
    return " Condição: liberação em partes (metade agora, o resto depois do primeiro pagamento em dia)."


def mensagem_ao_vendedor(final: dict, perguntas: list[str] | None = None, em_espera: bool = False) -> str:
    """Só a decisão e o que o vendedor precisa para agir: nunca o motivo (D13)."""
    if em_espera:
        return "Pedido em análise."
    d = final.get("decisao")
    if d in (APROVAR, PARTE, CONDICAO):
        texto = {APROVAR: "Aprovado", PARTE: "Aprovado em parte", CONDICAO: "Aprovado com condição"}[d]
        texto += f": {_como_paga(final)}"
        if final.get("condicoes"):
            texto += _condicao(final)
        return texto
    if d == PEDIR:
        return "Para seguir, precisamos de: " + " ".join(perguntas or ["os dados do pedido."])
    if d == RECUSAR:
        return "Não aprovado."
    return "Pedido em análise."


# --- Revisão: a IA diferente do motor --------------------------------------------------------

def diferencas(partida: dict, final: dict) -> list[str]:
    """O que a decisão final mudou em relação à decisão de partida do motor (vazio: nada mudou)."""
    motivos = []
    if final.get("categoria_pct") != final.get("categoria_de_partida"):
        motivos.append(f"categoria: {final.get('categoria_de_partida')}% → {final.get('categoria_pct')}%")
    if final.get("decisao") != partida.get("decisao"):
        motivos.append(f"decisão: {partida.get('decisao')} → {final.get('decisao')}")
    if final.get("decisao") in (APROVAR, PARTE, CONDICAO) and partida.get("valor") is not None \
            and Decimal(str(final.get("valor"))) != Decimal(str(partida["valor"])):
        motivos.append(f"valor: {partida['valor']} → {final.get('valor')}")
    extras = [c for c in final.get("condicoes", []) if c not in (partida.get("condicoes") or [])]
    if extras and final.get("decisao") in (APROVAR, PARTE, CONDICAO):
        motivos.append(f"condição acrescentada: {', '.join(extras)}")
    if final.get("travas"):
        motivos.append("trava cortou a proposta da IA: " + "; ".join(t["regra"] for t in final["travas"]))
    return motivos


SINAL_CONTRA_MANTIDO = "sinal contra e decisão igual à do motor"
TIPOS_DA_D17 = ("atributo proibido", "limpeza falhou")  # vão sempre à revisão, mudem ou não a decisão


def pontos_que_marcam(juiz: dict | None) -> list[dict]:
    """Os pontos do juiz que mandam a análise à revisão: os que poderiam mudar a decisão e os da D17."""
    return [p for p in (juiz or {}).get("pontos", []) if p.get("pode_mudar_a_decisao") or p.get("tipo") in TIPOS_DA_D17]


def marca_de_revisao(partida: dict, final: dict, juiz: dict | None, bandeiras: list[dict] | None = None) -> dict:
    """A marca de revisão. `bandeiras`: cada bandeira com a resposta do Decisor (fluxo/bandeiras.resumo)."""
    motivos = []
    mudou = diferencas(partida, final)
    if mudou:
        motivos.append("IA diferente do motor")
    contra = [b for b in bandeiras or [] if b.get("lado") == "contra"]
    if contra and not mudou:
        motivos.append(SINAL_CONTRA_MANTIDO)
    if pontos_que_marcam(juiz):
        motivos.append("juiz")
    return {"marcada": bool(motivos), "motivos": motivos, "o_que_mudou": mudou,
            "sinais_contra": [{k: b.get(k) for k in ("id", "veredito", "mesmo_fato_que", "motivo")} for b in contra],
            "antes": {k: partida.get(k) for k in ("decisao", "por", "valor", "prazo_dias", "nivel_de_confianca",
                                                  "numero_de_parcelas", "condicoes")},
            "depois": {k: final.get(k) for k in ("decisao", "por", "categoria_pct", "valor", "prazo_dias",
                                                 "nivel_de_confianca", "numero_de_parcelas", "condicoes")},
            "pontos_do_juiz": (juiz or {}).get("pontos", [])}


# --- O parecer ------------------------------------------------------------------------------

def montar(final: dict, partida: dict, nota, pareceres: dict, decisor: dict | None, removidos: list[dict],
           contradicoes: list[dict], numeros_fora: dict, bandeiras: list[dict] | None = None) -> dict:
    """O parecer interno. Nos caminhos sem IA, `pareceres` e `decisor` ficam vazios: só o Python."""
    triagem = pareceres.get("triagem") or {}
    return {
        "decisao_final": {k: final.get(k) for k in ("decisao", "por", "categoria_pct", "valor", "prazo_dias",
                                                    "nivel_de_confianca", "numero_de_parcelas", "parcelas",
                                                    "parcela_maxima", "condicoes", "parte_do_pedido",
                                                    "prazo_reduzido")},
        "decisao_de_partida_do_motor": partida,
        "nota": nota,
        "motivo_de_nao_estar_pre_aprovado": triagem.get("motivo_de_nao_estar_pre_aprovado"),
        "agentes": {nome: {k: p.get(k) for k in ("nivel_de_risco", "recomendacao", "fatos_citados",
                                                 "justificativa")}
                    for nome, p in pareceres.items()},
        "decisor": {k: decisor.get(k) for k in ("degrau", "proposta", "valor_proposto", "condicoes_extras",
                                                "fatos_citados", "justificativa")} if decisor else None,
        "bandeiras": bandeiras or [],  # o que a nota não viu, com a resposta do Decisor
        "travas": final.get("travas", []),
        "contradicoes_com_a_base": contradicoes,
        "limpeza": sem_o_trecho(removidos),  # o trecho tirado fica só na trilha (D17)
        "numeros_fora_da_trilha": numeros_fora,
    }


def em_texto(parecer: dict) -> str:
    """O parecer em Markdown, para gente ler (o JSON fica na saída)."""
    f = parecer["decisao_final"]
    linhas = [f"**Decisão:** {f.get('decisao')} ({f.get('por')})"]
    if f.get("valor") is not None:
        linhas.append(f"**Valor:** {_reais(f['valor'])}; prazo {f.get('prazo_dias')} dias; "
                      f"categoria {f.get('categoria_pct')}%; condições: {', '.join(f.get('condicoes') or []) or 'nenhuma'}")
        if f.get("parcelas"):
            cronograma = "; ".join(f"{_reais(p['valor'])} em {p['vencimento_dias']} dias" for p in f["parcelas"])
            linhas.append(f"**Parcelas:** nível {f.get('nivel_de_confianca')}, {f.get('numero_de_parcelas')} "
                          f"({cronograma})")
    p = parecer["decisao_de_partida_do_motor"]
    linhas.append(f"**Partida do motor:** {p.get('decisao')} ({p.get('por')}), nota {parecer.get('nota')}")
    if parecer.get("motivo_de_nao_estar_pre_aprovado"):
        linhas.append(f"**Por que não estava pré-aprovado (Triagem):** {parecer['motivo_de_nao_estar_pre_aprovado']}")
    for nome, a in parecer["agentes"].items():
        linhas.append(f"- **{nome}** ({a.get('nivel_de_risco')}, {a.get('recomendacao')}): {a.get('justificativa')}")
    if parecer.get("decisor"):
        d = parecer["decisor"]
        linhas.append(f"- **decisor** ({d.get('degrau')}, {d.get('proposta')}): {d.get('justificativa')}")
    for b in parecer.get("bandeiras", []):
        veredito = b.get("veredito") or "sem resposta"
        if b.get("mesmo_fato_que"):
            veredito += f" que {b['mesmo_fato_que']}"
        linhas.append(f"- **bandeira** {b['id']} ({b['lado']}): {veredito}. {b.get('motivo') or ''}".rstrip())
    for t in parecer.get("travas", []):
        linhas.append(f"- **trava:** {t['regra']} (a IA pediu {t['a_ia_pediu']}; saiu {t['saiu']})")
    return "\n".join(linhas)
