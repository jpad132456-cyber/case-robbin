"""O glossário de cada agente e os fatos que ele recebe (plano, fase 7; seção 3).

Cada agente recebe **só os termos de que precisa**, lidos de `semantica/` (nome,
definição e a regra que o separa de um termo parecido), e só os fatos já
calculados pelo Python para as métricas da lista dele: nunca linhas brutas da
base.

As listas abaixo dizem que métricas e termos vão a cada agente. Um teste
confere que todo id existe em `semantica/` e que toda métrica chega a pelo
menos um agente ou está em `SO_DO_PYTHON`.
"""

import json
from functools import lru_cache

from motor import regras
from motor.limite import CRITERIOS, SINAIS_DE_FRAUDE
from motor.semantica import carregar

# --- Métricas de cada agente ------------------------------------------------------------

TRIAGEM = (*CRITERIOS, "nota", "categoria_da_nota", "sem_alerta", "caso_de_borda", "nota_perto_de_corte",
           "nota_baixa_por_falta_de_historico", "novo_na_distribuidora", "novo_na_robbin", "cnpj_novo",
           "dados_faltando")
FRAUDE = (*SINAIS_DE_FRAUDE, "troca_recente_de_socio", "precisao_do_vendedor", "pedido_sobre_compra_media")
RISCO = ("pct_pago_em_dia", "pior_atraso", "piora_recente", "folga_de_pagamento", "renegociacao_recente",
         "taxa_de_devolucao", "historico_com_a_robbin", "saldo_devedor", "limite_disponivel", "exposicao",
         "exposicao_sobre_compra_media", "score_do_bureau", "consultas_de_credores", "cpf_dos_socios",
         "idade_do_cnpj", "venda_cartao_sobre_compras_totais", "divida_no_sistema_financeiro", "folga_de_caixa",
         "carteira_do_vendedor", "vendas_do_setor_caindo", "juros_subindo", "inadimplencia_das_empresas_subindo",
         "momento_ruim", "parcela_maxima", "cronograma_de_parcelas")
COMERCIAL = ("tempo_de_relacionamento", "meses_ativos", "regularidade", "relacionamento_e_regularidade",
             "ticket_medio", "compra_media_mensal", "tendencia_da_compra", "dependencia", "crescimento_apos_credito",
             "tipo_de_compra", "mix_do_pedido", "pedido_sobre_mesmo_mes", "prazo_sobre_ciclo", "experiencia_no_setor",
             "compras_mensais", "receita_estimada", "nivel_de_confianca", "cronograma_de_parcelas")
DECISOR = ("nota", "categoria_da_nota", "sem_alerta", "caso_de_borda", "valor_maximo", "ciclo_efetivo",
           "nivel_de_confianca", "parcela_maxima", "teto", "valor_permitido", "cronograma_de_parcelas", "prazo_maximo",
           "condicoes_obrigatorias", "momento_ruim")

# Calculadas e usadas só pelo Python: as regras duras (nunca chegam à IA: com
# uma batida, os agentes nem rodam) e as contas intermediárias do valor máximo.
SO_DO_PYTHON = (*regras.REGRAS, "ciclo_de_giro_por_categoria", "compras_dos_parecidos")

METRICAS = {"triagem": TRIAGEM, "fraude": FRAUDE, "risco": RISCO, "comercial": COMERCIAL, "decisor": DECISOR,
            "limpeza": (), "juiz": (), "comprovante": ()}

# --- Termos de cada agente -----------------------------------------------------------------

COMUNS = ("lojista", "distribuidora", "vendedor", "pedido", "dado_da_base", "declarado_pelo_vendedor",
          "atributo_proibido", "nao_se_aplica", "dado_faltando")
TERMOS = {
    "triagem": (*COMUNS, "pre_aprovado", "regra_dura", "criterio_da_nota", "sinal_de_fraude", "sinal_a_ia",
                "mandar_para_analista", "pedir_dado", "recusar", "negocios_parecidos", "tipo_de_lojista"),
    "fraude": (*COMUNS, "sinal_de_fraude", "correcao_do_vendedor", "contradicao_tempo_de_cliente",
               "contradicao_pagamento_em_dia", "contradicao_compras_por_mes", "endereco_de_entrega",
               "endereco_da_empresa", "grupo_economico", "socio_relevante", "atividade_do_setor",
               "vendedor_do_pedido", "vendedor_que_trouxe", "trecho_da_conversa"),
    "risco": (*COMUNS, "atraso", "atraso_grave", "inadimplencia", "pago_em_dia", "pagamento_parcial",
              "renegociacao", "sinal_a_ia", "urgencia_por_aperto", "urgencia_por_giro", "socio_relevante",
              "vendedor_que_trouxe", "devolucao", "garantia_de_produto", "parcela", "parcela_da_robbin"),
    "comercial": (*COMUNS, "reposicao_recorrente", "compra_sazonal", "compra_extraordinaria", "urgencia_por_giro",
                  "urgencia_por_aperto", "categoria_de_produto", "valor_bruto", "valor_liquido",
                  "negocios_parecidos", "tipo_de_lojista", "atividade_do_setor", "devolucao", "cancelamento",
                  "parcela", "prazo_pedido"),
    "decisor": (*COMUNS, "aprovado", "aprovar_uma_parte", "aprovar_com_condicao", "liberacao_em_partes",
                "escada_de_limite", "recusar", "mandar_para_analista", "pedir_dado", "concedido",
                "garantia_de_credito", "criterio_da_nota", "sinal_de_fraude", "sinal_a_ia", "parcela",
                "pagamento_unico", "prazo_pedido"),
    "limpeza": ("atributo_proibido", "trecho_da_conversa", "vendedor", "lojista"),
    "juiz": (*COMUNS, "criterio_da_nota", "sinal_de_fraude", "sinal_a_ia", "regra_dura", "recusar",
             "mandar_para_analista", "aprovar_uma_parte", "aprovar_com_condicao", "liberacao_em_partes", "parcela",
             "pagamento_unico"),
    "comprovante": ("compromisso_na_janela", "pago_em_dia", "atraso", "distribuidora", "lojista", "vendedor"),
}


@lru_cache(maxsize=1)
def _semantica():
    sem = carregar()
    return ({t.id: t for t in sem.termos}, {m.id: m for m in sem.metricas})


def _linha(item) -> str:
    linha = f"- `{item.id}` ({item.nome}): {item.definicao}"
    if getattr(item, "formula", None):
        linha += f" Conta: {item.formula}."
    if item.regra_de_distincao:
        linha += f" Não confundir com {', '.join(item.nao_confundir_com)}: {item.regra_de_distincao}"
    return linha


def glossario(agente: str) -> str:
    """Os termos e as métricas do agente, com a definição da semântica (texto fixo do prompt)."""
    termos, metricas = _semantica()
    partes = ["Termos:"] + [_linha(termos[t]) for t in TERMOS[agente]]
    if METRICAS[agente]:
        partes += ["", "Métricas (calculadas pelo Python; os valores estão em <fatos>):"]
        partes += [_linha(metricas[m]) for m in METRICAS[agente]]
    return "\n".join(partes)


def lista_de_ids() -> str:
    """Todos os ids da semântica com o nome, sem a definição (para o juiz conferir termos)."""
    termos, metricas = _semantica()
    return "\n".join(f"- `{i}`: {x.nome}" for i, x in (*termos.items(), *metricas.items()))


def fatos(resultados: dict, ids: tuple[str, ...]) -> list[dict]:
    """O resultado de cada métrica da lista, como está na trilha (nada de linha bruta)."""
    _, metricas = _semantica()
    saida = []
    for id in ids:
        r = resultados[id].para_trilha()
        saida.append({"id": id, "nome": metricas[id].nome, **r})
    return saida


def em_json(objeto) -> str:
    return json.dumps(objeto, ensure_ascii=False, default=str)
