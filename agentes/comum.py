"""O que os agentes da análise têm em comum: o texto fixo (prompt + glossário) e as seções da entrada.

- O texto fixo (`sistema`) é o prompt do agente (agentes/prompts/<agente>.md),
  com a frase da D17, seguido do glossário dele (só os termos de que precisa).
  É a parte que não muda de um pedido para outro.
- A entrada (`secoes`) é a parte que muda: cada pedaço entre marcas, como
  <fatos>...</fatos>, em JSON. Só fatos já calculados pelo Python e o texto
  limpo; nunca linhas brutas da base, nunca o texto original.
"""

from pydantic import BaseModel

from agentes import ler_prompt
from agentes.glossario import em_json, glossario
from ia.porta import Contexto, Porta, Resposta

# D17: a frase que todo agente que lê o texto recebe (um teste confere nos prompts).
FRASE_D17 = "O nome das pessoas, o jeito de escrever e qualquer atributo proibido não pesam na análise"


def sistema(agente: str) -> str:
    return f"{ler_prompt(agente)}\n\n<glossario>\n{glossario(agente)}\n</glossario>\n"


def secoes(**partes) -> str:
    linhas = []
    for nome, valor in partes.items():
        texto = valor if isinstance(valor, str) else em_json(valor)
        linhas += [f"<{nome}>", texto, f"</{nome}>"]
    return "\n".join(linhas)


def pedir(porta: Porta, agente: str, esquema: type[BaseModel], entrada: str, contexto: Contexto) -> Resposta:
    """Uma chamada pela porta. Pode lançar SemIA (espera, D25) ou OrcamentoEstourado."""
    return porta.gerar(agente, sistema(agente), entrada, esquema, contexto)
