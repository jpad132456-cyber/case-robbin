"""A parte do Python na LIMPEZA (D17): tirar do texto os trechos que a IA apontou.

A IA (agentes/limpeza.py) só aponta o trecho e a categoria. Aqui:
- o trecho precisa existir no texto (a comparação junta espaços, como na porta A);
  o que não existe não tira nada e fica na trilha como "não encontrado";
- cada ocorrência do trecho vira "[trecho removido: <categoria>]", o trecho maior primeiro
  ("Sr. Fulano" sai inteiro antes de "Fulano");
- tudo o que saiu fica gravado na trilha (o trecho, a categoria, quantas vezes);
- o parecer e o juiz recebem só a categoria e quantas vezes (`sem_o_trecho`): o trecho
  tirado tem o atributo proibido e não sai da trilha.
"""

import re


def _padrao(trecho: str) -> re.Pattern:
    """O trecho letra por letra, com qualquer espaço ou quebra de linha entre as palavras."""
    palavras = [re.escape(p) for p in trecho.split()]
    return re.compile(r"\s+".join(palavras))


def limpar(texto: str, apontados: list) -> tuple[str, list[dict]]:
    """O texto sem os trechos apontados e a lista do que saiu (ou não foi encontrado)."""
    removidos, original = {}, texto
    # O trecho maior primeiro: "Sr. Fulano" sai inteiro antes de "Fulano" (senão o "Sr." fica).
    # A lista do que saiu fica na ordem em que a IA apontou.
    ordem = sorted(range(len(apontados)), key=lambda n: -len((apontados[n].trecho or "").strip()))
    for n in ordem:
        item = apontados[n]
        trecho = (item.trecho or "").strip()
        if not trecho:
            removidos[n] = {"trecho": item.trecho, "categoria": item.categoria, "vezes": 0, "motivo": "vazio"}
            continue
        texto, vezes = _padrao(trecho).subn(f"[trecho removido: {item.categoria}]", texto)
        motivo = ("removido" if vezes else "já saiu junto com um trecho maior" if _padrao(trecho).search(original)
                  else "não encontrado no texto")
        removidos[n] = {"trecho": trecho, "categoria": item.categoria, "vezes": vezes, "motivo": motivo}
    return texto, [removidos[n] for n in range(len(apontados))]


def sem_o_trecho(removidos: list[dict]) -> list[dict]:
    """O que a limpeza tirou, sem o texto tirado (para o parecer e o juiz)."""
    return [{k: r[k] for k in ("categoria", "vezes", "motivo")} for r in removidos]
