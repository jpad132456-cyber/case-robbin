"""Os agentes: cada um monta o pedido à porta de IA e define o esquema da resposta.

Os prompts ficam em agentes/prompts/<agente>.md. A versão de cada prompt é a
impressão digital do texto, gravada pela porta na telemetria (ia/roteador.py).
Os prompts usam só termos definidos em semantica/ (plano, seção 3).
"""

from pathlib import Path

PASTA_DE_PROMPTS = Path(__file__).resolve().parent / "prompts"


def ler_prompt(nome: str) -> str:
    return (PASTA_DE_PROMPTS / f"{nome}.md").read_text(encoding="utf-8")
