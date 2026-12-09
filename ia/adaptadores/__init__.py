"""A tabela dos adaptadores: nome → onde está a classe.

Somar um provedor (plano, 12.1) = um arquivo novo nesta pasta + uma linha
aqui + uma linha no `ia/config.yml`. Nenhuma linha do núcleo muda.

A classe é importada só quando a porta precisa dela. Assim, ler a
configuração não carrega o SDK de nenhum provedor.
"""

import importlib

# nome do adaptador → "módulo:Classe"
ADAPTADORES = {
    "anthropic": "ia.adaptadores.provedor_anthropic:AdaptadorAnthropic",
    "estrutural": "ia.adaptadores.estrutural:AdaptadorEstrutural",  # simulado, só em dev
    "claude_code": "ia.adaptadores.claude_code:AdaptadorClaudeCode",  # assinatura, em dev e staging
}


def criar_adaptador(nome: str):
    modulo, classe = ADAPTADORES[nome].split(":")
    return getattr(importlib.import_module(modulo), classe)()
