"""Teste de fumaça da porta de IA: uma chamada real, de ponta a ponta.

Uso: uv run python -m ia.fumaca dev                 (pela API)
     uv run python -m ia.fumaca dev --claude-code   (pela assinatura, sem cobrar a API)

1. Faz uma chamada pela porta, na tarefa "fumaca" (nível leve), com um texto
   e um esquema neutros, que não falam de crédito nem de lojista (este projeto
   não inventa dado). Mostra quem respondeu, os tokens, o custo e o tempo.
2. Confirma a C8: manda temperatura ao primeiro modelo da rota e espera a
   recusa (erro 400, que não é cobrado).

Custa uma fração de centavo (Haiku 5.5). A linha da chamada vai para a
telemetria, como qualquer outra. Com --claude-code, a chamada usa a cota da
assinatura, vai para a telemetria do Claude Code, e o passo 2 não se aplica.
"""

import sys
import time
from datetime import datetime, timezone

from pydantic import BaseModel

from ia.porta import Contexto, Porta, SemIA

SISTEMA = "Responda só no formato JSON pedido."
ENTRADA = "Escreva a palavra 'porta' de trás para a frente e diga quantas letras ela tem."


class Fumaca(BaseModel):
    invertida: str
    letras: int


def main(ambiente: str, claude_code: bool = False) -> int:
    porta = Porta(ambiente, claude_code=claude_code)
    contexto = Contexto(conta="analise", chave=f"fumaca-{datetime.now(timezone.utc):%Y%m%dT%H%M%S}",
                        estado="FUMACA")
    inicio = time.monotonic()
    try:
        resposta = porta.gerar("fumaca", SISTEMA, ENTRADA, Fumaca, contexto)
    except SemIA as erro:
        print("Sem IA: nenhum modelo da rota respondeu. O pedido esperaria em AGUARDANDO_IA (D25).")
        for motivo in erro.motivos:
            print(f"  - {motivo}")
        return 1
    tempo = time.monotonic() - inicio
    print(f"Resposta validada: {resposta.objeto.model_dump()}")
    print(f"Quem respondeu: {resposta.provedor}/{resposta.modelo}"
          f"{' (pela reserva)' if resposta.fallback else ''}")
    rotulo = "custo equivalente na API (não cobrado)" if claude_code else "custo estimado"
    print(f"Chamadas: {resposta.chamadas}; {rotulo}: US$ {resposta.custo_usd:.6f}; tempo: {tempo:.1f} s")
    print(f"Telemetria: {porta.config.caminho('telemetria')}")
    if claude_code:
        porta.gravar_orcamento(contexto)
        return 0

    primeiro = porta.config.rota(porta.config.nivel("fumaca"))[0]
    resultado = porta.adaptador(primeiro.provedor).conferir_temperatura(primeiro.modelo)
    print(f"Temperatura (C8), {primeiro.modelo}: {resultado}")
    porta.gravar_orcamento(contexto)
    return 0 if resultado.startswith("recusada") else 1


if __name__ == "__main__":
    argumentos = [a for a in sys.argv[1:] if not a.startswith("--")]
    sys.exit(main(argumentos[0] if argumentos else "dev", claude_code="--claude-code" in sys.argv))
