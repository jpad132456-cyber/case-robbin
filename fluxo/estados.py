"""Os estados de uma análise e as passagens permitidas (plano, 5.7, na ordem da fase 7).

    RECEBIDO → DADOS_CONFERIDOS → FICHA_MONTADA (só base) → METRICAS → REGRAS
       → [regra dura bate] → PARECER → GRAVADO              (nenhuma chamada de IA)
       → ENTRADA (porta A + revisor) → (FALTA_DADO → PERGUNTA → ENTRADA) → FICHA_MONTADA → METRICAS → REGRAS
       → [analista / pedir dado pelo Python] → PARECER → GRAVADO
       → (COMPROVANTE, D22) → (FALTA_DADO da autorização de borda → METRICAS → REGRAS)
       → LIMPEZA → AGENTES → DECISOR → TRAVAS → JUIZ → PARECER → GRAVADO
    qualquer passo com IA: → AGUARDANDO_IA (sem provedor ou sem orçamento da rodada) → retoma dali

METRICAS e REGRAS rodam mais de uma vez: só com a base, depois da porta A, depois
do comprovante e depois da autorização. REGRAS é quem escolhe o caminho, pela
passagem em que a análise está.

Qualquer estado pode ir a PARECER: é por onde sai a análise que vai ao analista
(orçamento da análise estourado, erro inesperado). Uma passagem fora da tabela
é um erro do programa: a análise vai ao analista, com o erro na trilha.
"""

RECEBIDO = "RECEBIDO"
DADOS_CONFERIDOS = "DADOS_CONFERIDOS"
FICHA_MONTADA = "FICHA_MONTADA"
METRICAS = "METRICAS"
REGRAS = "REGRAS"
ENTRADA = "ENTRADA"
FALTA_DADO = "FALTA_DADO"
PERGUNTA = "PERGUNTA"
COMPROVANTE = "COMPROVANTE"
LIMPEZA = "LIMPEZA"
AGENTES = "AGENTES"
DECISOR = "DECISOR"
TRAVAS = "TRAVAS"
JUIZ = "JUIZ"
PARECER = "PARECER"
GRAVADO = "GRAVADO"
AGUARDANDO_IA = "AGUARDANDO_IA"

# Estados com chamada de IA: sem provedor, a análise espera neles (D25).
COM_IA = (ENTRADA, COMPROVANTE, LIMPEZA, AGENTES, DECISOR, JUIZ)
# Estados em que a análise para e grava o ponto (retoma com analisar.py --retomar).
DE_ESPERA = (AGUARDANDO_IA, FALTA_DADO)

PASSAGENS: dict[str, set[str]] = {
    RECEBIDO: {DADOS_CONFERIDOS},
    DADOS_CONFERIDOS: {FICHA_MONTADA},
    FICHA_MONTADA: {METRICAS},
    METRICAS: {REGRAS},
    REGRAS: {ENTRADA, COMPROVANTE, FALTA_DADO, LIMPEZA},
    ENTRADA: {FALTA_DADO, FICHA_MONTADA, AGUARDANDO_IA},
    FALTA_DADO: {PERGUNTA, FICHA_MONTADA, METRICAS, LIMPEZA},
    PERGUNTA: {ENTRADA, COMPROVANTE, METRICAS},
    COMPROVANTE: {FALTA_DADO, FICHA_MONTADA, AGUARDANDO_IA},
    LIMPEZA: {AGENTES, AGUARDANDO_IA},
    AGENTES: {DECISOR, AGUARDANDO_IA},
    DECISOR: {TRAVAS, AGUARDANDO_IA},
    TRAVAS: {JUIZ},
    JUIZ: {PARECER, AGUARDANDO_IA},
    PARECER: {GRAVADO},
    AGUARDANDO_IA: set(COM_IA),
    GRAVADO: set(),
}
TODOS = tuple(PASSAGENS)


class PassagemInvalida(Exception):
    """Passagem fora da tabela: erro do programa; a análise vai ao analista."""


def conferir(de: str, para: str) -> None:
    if para == PARECER and de not in (GRAVADO, PARECER):
        return  # a saída para o analista vale de qualquer estado
    if para not in PASSAGENS.get(de, set()):
        raise PassagemInvalida(f"passagem fora da tabela: {de} → {para}")
