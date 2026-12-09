"""O miolo da porta: tenta a rota da tarefa, em ordem, até alguém responder.

Para cada item da rota (provedor, modelo), até 2 tentativas:
1. confere o orçamento (sem saldo: OrcamentoEstourado sobe a quem chamou);
2. chama o adaptador, dentro do limite de chamadas simultâneas;
3. valida a resposta com o pydantic. Se falha, tenta mais uma vez, com a
   mensagem de erro; se falha de novo, passa ao próximo da rota (plano, 5.2);
4. falha passageira (tentar_de_novo): mais uma tentativa no mesmo modelo;
5. recusa, corte ou erro de troca: passa ao próximo e guarda o motivo (C6, D2);
6. pedido inválido (parar): sobe a quem chamou, porque trocar não resolveria.
Se ninguém respondeu: SemIA, e quem chamou espera em AGUARDANDO_IA (D25).

Cada tentativa vira uma linha de telemetria.
"""

import json
import time
from datetime import datetime, timezone

from pydantic import BaseModel, ValidationError

from ia.tipos import NAO_INFORMADO, Categoria, Contexto, ErroProvedor, Pedido, Resposta, RespostaBruta, SemIA

TENTATIVAS_POR_MODELO = 2
SEM_RESPOSTA = "sem resposta"


def custo(porta, provedor: str, modelo: str, bruta: RespostaBruta | None) -> float:
    """Custo estimado de uma resposta pela tabela de preços do catálogo."""
    if bruta is None:
        return 0.0
    preco = porta.config.preco(provedor, modelo)
    por_token = 1 / 1_000_000
    return round(
        bruta.tokens_entrada * preco.entrada * por_token
        + bruta.tokens_saida * preco.saida * por_token
        + bruta.tokens_cache_leitura * preco.cache_leitura * por_token
        + bruta.tokens_cache_escrita * preco.cache_escrita * por_token,
        8,
    )


def _linha(porta, contexto: Contexto, tarefa: str, nivel: str, passo, posicao: int, tentativa: int,
           pedido: Pedido, versao_prompt: str, versao_esquema: str, bruta: RespostaBruta | None,
           gasto: float, latencia: float, resultado: str, validacao: str, erro: str | None,
           motivo_nova_tentativa: str | None, fallback: dict | None, mesmo_modelo: bool,
           id_requisicao: str) -> dict:
    """Monta a linha de telemetria de uma tentativa (plano, 6.2)."""
    def de_bruta(campo):
        return getattr(bruta, campo) if bruta is not None else SEM_RESPOSTA

    return {
        "data_hora": datetime.now(timezone.utc).isoformat(),
        "ambiente": porta.config.ambiente.ambiente,
        "conta": contexto.conta,
        "chave": contexto.chave,
        "estado": contexto.estado,
        "tarefa": tarefa,
        "nivel": nivel,
        "provedor": passo.provedor,
        "modelo": passo.modelo,
        "simulado": porta.config.catalogo.provedores[passo.provedor].fora_da_api,
        "origem": porta.config.catalogo.provedores[passo.provedor].origem,
        "modelo_efetivo": de_bruta("modelo_efetivo"),
        "versao_api": de_bruta("versao_api"),
        "impressao_do_sistema": de_bruta("impressao_do_sistema"),
        "posicao_na_rota": posicao,
        "tentativa": tentativa,
        "tentativas_sdk_usadas": de_bruta("tentativas_sdk_usadas"),
        "versao_prompt": versao_prompt,
        "versao_esquema": versao_esquema,
        "versao_semantica": porta.versao_semantica,
        "versao_politica": porta.versao_politica,
        "parametros_enviados": de_bruta("parametros_enviados") if bruta else {
            "esforco": pedido.esforco.value, "max_tokens": pedido.max_tokens},
        "parametros_efetivos": de_bruta("parametros_efetivos"),
        "tokens_entrada": de_bruta("tokens_entrada"),
        "tokens_saida": de_bruta("tokens_saida"),
        "tokens_raciocinio": de_bruta("tokens_raciocinio"),
        "tokens_cache_leitura": de_bruta("tokens_cache_leitura"),
        "tokens_cache_escrita": de_bruta("tokens_cache_escrita"),
        "custo_usd": gasto,
        "latencia_s": round(latencia, 3),
        "resultado": resultado,
        "stop_reason": de_bruta("stop_reason"),
        "recusa_categoria": bruta.recusa_categoria if bruta else None,
        "cortado": resultado == Categoria.cortado.value,
        "validacao": validacao,
        "erro": erro,
        "motivo_nova_tentativa": motivo_nova_tentativa,
        "fallback": fallback,
        "mesmo_modelo_do_autor": mesmo_modelo,
        "orcamento": porta.orcamento.saldo(contexto.conta, contexto.chave),
        "id_requisicao": id_requisicao,
    }


def rotear(porta, tarefa: str, sistema: str, entrada: str, esquema: type[BaseModel],
           contexto: Contexto) -> Resposta:
    from ia.porta import esquema_comum, impressao  # a porta importa este arquivo sob demanda

    config = porta.config
    nivel = config.nivel(tarefa, escada=contexto.escada)
    rota = config.rota(nivel)
    esquema_json = esquema_comum(esquema)
    versao_prompt = impressao(sistema)
    versao_esquema = impressao(json.dumps(esquema_json, sort_keys=True))
    limites = config.ambiente.limites

    motivos: list[str] = []
    if not rota:
        raise SemIA(tarefa, [f"a rota {nivel!r} não tem modelo permitido nesta execução"])
    chamadas = 0
    gasto_total = 0.0
    for posicao, passo in enumerate(rota, start=1):
        adaptador = porta.adaptador(passo.provedor)
        mesmo_modelo = contexto.modelo_do_autor is not None and passo.modelo == contexto.modelo_do_autor
        fallback = None
        if posicao > 1:
            anterior = rota[posicao - 2]
            fallback = {"de": f"{anterior.provedor}/{anterior.modelo}",
                        "para": f"{passo.provedor}/{passo.modelo}", "motivo": motivos[-1]}
        nota_de_erro = None
        motivo_nova_tentativa = None
        for tentativa in range(1, TENTATIVAS_POR_MODELO + 1):
            porta.orcamento.reservar(contexto.conta, contexto.chave)  # sem saldo: sobe
            chamadas += 1
            texto_entrada = entrada
            if nota_de_erro:
                texto_entrada += (
                    "\n\nA resposta anterior não passou na validação do esquema:\n"
                    f"{nota_de_erro}\nResponda de novo, seguindo o esquema.")
            pedido = Pedido(
                modelo=passo.modelo, sistema=sistema, entrada=texto_entrada, esquema=esquema_json,
                esforco=passo.esforco, max_tokens=passo.max_tokens,
                tempo_maximo_s=passo.tempo_maximo_s or limites.tempo_maximo_s, tentativas_sdk=limites.tentativas_sdk,
                cache_prompt=config.ambiente.cache_prompt)
            inicio = time.monotonic()
            bruta, erro_provedor = None, None
            try:
                with porta.semaforo:
                    bruta = adaptador.gerar(pedido)
            except ErroProvedor as erro:
                erro_provedor = erro
                bruta = erro.bruta
            latencia = time.monotonic() - inicio
            gasto = custo(porta, passo.provedor, passo.modelo, bruta)
            porta.orcamento.registrar(contexto.conta, contexto.chave, gasto)
            gasto_total += gasto
            id_requisicao = bruta.id_requisicao if bruta else (
                erro_provedor.id_requisicao if erro_provedor else NAO_INFORMADO)

            def registrar(resultado, validacao, erro=None):
                porta.telemetria.registrar(_linha(
                    porta, contexto, tarefa, nivel, passo, posicao, tentativa, pedido, versao_prompt,
                    versao_esquema, bruta, gasto, latencia, resultado, validacao, erro,
                    motivo_nova_tentativa, fallback if tentativa == 1 else None, mesmo_modelo,
                    id_requisicao))

            if erro_provedor is not None:
                categoria = erro_provedor.categoria
                registrar(categoria.value, "não feita", erro_provedor.mensagem)
                if categoria == Categoria.parar:
                    raise erro_provedor
                if categoria == Categoria.tentar_de_novo and tentativa < TENTATIVAS_POR_MODELO:
                    motivo_nova_tentativa = f"falha passageira: {erro_provedor.mensagem}"
                    continue
                motivos.append(f"{passo.provedor}/{passo.modelo}: {categoria.value} ({erro_provedor.mensagem})")
                break

            try:
                objeto = esquema.model_validate_json(bruta.texto)
            except ValidationError as erro:
                nota_de_erro = str(erro)
                registrar("ok", "falhou", nota_de_erro)
                motivo_nova_tentativa = "a resposta não passou na validação do esquema"
                if tentativa == TENTATIVAS_POR_MODELO:
                    motivos.append(f"{passo.provedor}/{passo.modelo}: sem resposta válida em {TENTATIVAS_POR_MODELO} tentativas")
                continue

            registrar("ok", "passou")
            return Resposta(objeto=objeto, provedor=passo.provedor, modelo=passo.modelo,
                            custo_usd=round(gasto_total, 8), chamadas=chamadas, fallback=posicao > 1,
                            mesmo_modelo_do_autor=mesmo_modelo,
                            simulada=config.catalogo.provedores[passo.provedor].fora_da_api,
                            motivos_de_troca=motivos,
                            origem=config.catalogo.provedores[passo.provedor].origem)
    raise SemIA(tarefa, motivos)
