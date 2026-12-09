"""Telemetria: uma linha JSON por tentativa de chamada de IA (plano, 6.2).

O arquivo é `saidas/telemetria.jsonl` (JSON Lines: um objeto JSON por linha),
fora do git. Várias análises escrevem ao mesmo tempo, então cada linha é
escrita inteira, sob uma trava: duas linhas nunca se misturam.

Nenhuma credencial passa por aqui: a porta nunca vê a chave nem o login,
e os campos gravados são escolhidos um a um (`CAMPOS`).
"""

import json
import threading
from pathlib import Path

# Os campos de toda linha, na ordem. Uma linha sem algum deles é erro de
# programação (o teste de contrato confere).
CAMPOS = (
    # identificação
    "data_hora", "ambiente", "conta", "chave", "estado", "tarefa", "nivel",
    # quem respondeu
    "provedor", "modelo", "simulado", "origem", "modelo_efetivo", "versao_api", "impressao_do_sistema",
    "posicao_na_rota", "tentativa", "tentativas_sdk_usadas",
    # versões do que foi enviado (impressões digitais SHA-256)
    "versao_prompt", "versao_esquema", "versao_semantica", "versao_politica",
    # parâmetros
    "parametros_enviados", "parametros_efetivos",
    # uso e custo
    "tokens_entrada", "tokens_saida", "tokens_raciocinio",
    "tokens_cache_leitura", "tokens_cache_escrita", "custo_usd",
    # resultado
    "latencia_s", "resultado", "stop_reason", "recusa_categoria", "cortado",
    "validacao", "erro", "motivo_nova_tentativa", "fallback",
    "mesmo_modelo_do_autor", "orcamento", "id_requisicao",
)


class Telemetria:
    def __init__(self, caminho: Path):
        self.caminho = caminho
        self._trava = threading.Lock()

    def registrar(self, linha: dict) -> None:
        faltando = [c for c in CAMPOS if c not in linha]
        sobrando = [c for c in linha if c not in CAMPOS]
        if faltando or sobrando:
            raise ValueError(f"linha de telemetria fora do formato: faltam {faltando}, sobram {sobrando}")
        texto = json.dumps({c: linha[c] for c in CAMPOS}, ensure_ascii=False, default=str)
        self.caminho.parent.mkdir(parents=True, exist_ok=True)
        with self._trava, open(self.caminho, "a", encoding="utf-8") as arquivo:
            arquivo.write(texto + "\n")
