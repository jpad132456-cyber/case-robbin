"""O fluxo de uma análise, do RECEBIDO ao GRAVADO (fase 7, sem rede).

Usa a cópia local do ouro de dev (pula se ela não existir) e um provedor de
mentira: ele responde o neutro de cada esquema (como o simulado), ou o que o
teste mandar, e pode "cair" para um agente ou para todos. As saídas vão para
uma pasta temporária. Os testes conferem o caminho, a trilha, as pausas, a
retomada e as travas; nunca o texto da IA.

Os pedidos são de dev, um de cada caminho (rodada simulada de 2026-12-08).
"""

import json
from collections import Counter
from concurrent.futures import ThreadPoolExecutor
from datetime import date

import pytest

from agentes import comum, glossario
from carga.ouro_local import CopiaDeOutraVersao
from fluxo import estados as E
from fluxo import orquestrador
from ia import configuracao
from ia.adaptadores.estrutural import vazio
from ia.porta import Porta
from ia.tipos import NAO_INFORMADO, Adaptador, Categoria, ErroProvedor, RespostaBruta
from motor import ficha as modulo_ficha
from motor.limite import ANALISTA_, PEDIR, RECUSAR

REGRA_DURA = "PED0018431"   # recusa por regra dura, sem IA
ANALISTA = "PED0018407"     # o Python manda ao analista depois da porta A
FALTA = "PED0018425"        # a conversa não traz o valor ou o prazo: pedir dado
COMPLETO = "PED0018512"     # agentes, Decisor, travas e juiz
BORDA = "PED0018417"        # caso de borda: pede a autorização (D16m)
COM_TITULO = "PED0018540"   # atraso grave com um título em aberto (comprovante, D22)
COM_BANDEIRA = "PED0018724"  # renegociação recente: uma bandeira contra (sinal à IA), fora da nota
TODOS = (REGRA_DURA, ANALISTA, FALTA, COMPLETO, BORDA, COM_TITULO)


# --- O provedor de mentira -------------------------------------------------------------------

def bruta(objeto) -> RespostaBruta:
    return RespostaBruta(texto=json.dumps(objeto, ensure_ascii=False), modelo_efetivo="de-mentira",
                         stop_reason="end_turn", id_requisicao="r", versao_api=NAO_INFORMADO, tokens_entrada=100,
                         tokens_saida=20, tokens_raciocinio=NAO_INFORMADO, tokens_cache_leitura=0,
                         tokens_cache_escrita=0, tentativas_sdk_usadas=0, parametros_enviados={},
                         parametros_efetivos={})


class Falso(Adaptador):
    """Responde o neutro; `respostas[agente]` troca a resposta; `fora` derruba um agente ou "todos"."""

    nome = "falso"

    def __init__(self):
        self.respostas: dict = {}
        self.fora: set[str] = set()
        self.chamadas: list[str] = []
        self._sistemas = {comum.sistema(n): n for n in glossario.METRICAS}

    def gerar(self, pedido):
        chaves = pedido.esquema.get("properties", {})
        agente = self._sistemas.get(pedido.sistema) or ("revisor" if "vereditos" in chaves else "entrada")
        self.chamadas.append(agente)
        if "todos" in self.fora or agente in self.fora:
            raise ErroProvedor(Categoria.trocar, "fora do ar")
        r = self.respostas.get(agente)
        return bruta(r(pedido) if callable(r) else r if r is not None else vazio(pedido.esquema))


@pytest.fixture(scope="module")
def base():
    try:
        modulo_ficha.conferir_copia("dev")
    except (CopiaDeOutraVersao, FileNotFoundError) as erro:
        pytest.skip(f"sem a cópia local do ouro de dev: {erro}")
    return modulo_ficha.Base.carregar("dev")


@pytest.fixture
def montar(base, tmp_path, monkeypatch):
    """Um ambiente de dev com o provedor de mentira; as saídas vão para tmp_path."""
    monkeypatch.setattr(orquestrador, "RAIZ", tmp_path)

    def _montar(falso=None, responder=None, espera=0, janela=None, chamadas_por_analise=None):
        falso = falso or Falso()
        dados = configuracao.ler_yaml(configuracao.PASTA_AMBIENTES / "dev.yml")
        dados["caminhos"] = {"telemetria": str(tmp_path / "telemetria.jsonl"),
                             "orcamento": str(tmp_path / "orcamento.jsonl")}
        dados["limites"]["espera_pelo_vendedor_s"] = espera
        if chamadas_por_analise is not None:
            dados["orcamento"]["analise"]["chamadas"] = chamadas_por_analise
        config = configuracao.montar(configuracao.ler_yaml(configuracao.CATALOGO), dados)
        porta = Porta("dev", adaptadores={"anthropic": falso}, configuracao=config)
        amb = orquestrador.abrir_ambiente("dev", porta=porta, base=base, responder=responder,
                                          janela_do_lote=janela)
        return amb, falso

    return _montar


def estados(saida) -> list[str]:
    return [p["estado"] for p in saida["trilha"]]


def passos(saida, estado) -> list[dict]:
    return [p for p in saida["trilha"] if p["estado"] == estado]


def arquivos(amb, saida):
    pasta = amb.pasta() / saida["lojista_id"]
    return pasta / f"{saida['execucao']}.json", pasta / f"{saida['execucao']}.parcial.json"


# --- Os caminhos --------------------------------------------------------------------------------

def test_regra_dura_decide_sem_ia(montar):
    amb, falso = montar()
    saida = orquestrador.analisar(amb, REGRA_DURA)
    assert saida["estado"] == E.GRAVADO and falso.chamadas == [] and saida["chamadas"] == 0
    assert estados(saida) == [E.RECEBIDO, E.DADOS_CONFERIDOS, E.FICHA_MONTADA, E.METRICAS, E.REGRAS, E.PARECER]
    assert (saida["decisao"]["decisao"], saida["decisao"]["por"]) == (RECUSAR, "regra dura")
    assert saida["mensagem_ao_vendedor"] == "Não aprovado."
    final, parcial = arquivos(amb, saida)
    assert final.exists() and not parcial.exists()
    assert json.loads(final.read_text(encoding="utf-8"))["execucao"] == saida["execucao"]


def test_caminho_completo_grava_cada_passo_com_o_modelo_da_rota(montar):
    amb, falso = montar()
    saida = orquestrador.analisar(amb, COMPLETO)
    est = estados(saida)
    assert saida["estado"] == E.GRAVADO
    for estado in (E.ENTRADA, E.LIMPEZA, E.AGENTES, E.DECISOR, E.TRAVAS, E.JUIZ, E.PARECER):
        assert estado in est
    assert est.index(E.ENTRADA) < est.index(E.LIMPEZA) < est.index(E.AGENTES) < est.index(E.DECISOR) \
        < est.index(E.TRAVAS) < est.index(E.JUIZ) < est.index(E.PARECER)
    assert est.count(E.METRICAS) == 2  # só com a base; depois da porta A
    modelos = {p["agente"]: p["modelo"] for p in saida["trilha"] if p.get("agente")}
    assert modelos == {"triagem": "claude-sonnet-5-5", "fraude": "claude-sonnet-5-5", "risco": "claude-sonnet-5-5",
                       "comercial": "claude-haiku-5-5", "decisor": "claude-sonnet-5-5"}
    assert passos(saida, E.JUIZ)[0]["modelo"] == "claude-opus-5-5"
    assert Counter(falso.chamadas) == {"entrada": 1, "limpeza": 1, "triagem": 1, "fraude": 1, "risco": 1,
                                       "comercial": 1, "decisor": 1, "juiz": 1}
    assert saida["chamadas"] == 8 and saida["custo_usd"] > 0
    # o neutro (manter, seguir) não muda a decisão do motor: nada a revisar
    assert saida["decisao"]["decisao"] == saida["dados"]["partida"]["decisao"]
    assert not saida["revisao"]["marcada"]
    assert set(saida["parecer"]["agentes"]) == {"triagem", "fraude", "risco", "comercial"}


def test_cada_analise_grava_tudo_o_que_gastou(montar):
    amb, _ = montar()
    for pedido in (ANALISTA, FALTA, COMPLETO):
        saida = orquestrador.analisar(amb, pedido)
        assert saida["chamadas"] == sum(p.get("chamadas") or 0 for p in saida["trilha"]), pedido
        assert saida["versoes"]["base"] and saida["impressao_da_ficha"]
        assert all(p["inicio"] for p in saida["trilha"])


def test_o_python_decide_depois_da_porta_a(montar):
    amb, falso = montar()
    analista = orquestrador.analisar(amb, ANALISTA)
    falta = orquestrador.analisar(amb, FALTA)
    assert analista["decisao"]["decisao"] == ANALISTA_ and E.AGENTES not in estados(analista)
    assert falta["decisao"]["decisao"] == PEDIR and E.AGENTES not in estados(falta)
    assert falta["mensagem_ao_vendedor"].startswith("Para seguir, precisamos de: ")
    assert set(falso.chamadas) == {"entrada"}


# --- Sem IA, espera (D25) e retoma -------------------------------------------------------------

def test_sem_provedor_a_regra_dura_decide_e_o_resto_espera(montar):
    amb, falso = montar()
    falso.fora = {"todos"}
    assert orquestrador.analisar(amb, REGRA_DURA)["estado"] == E.GRAVADO
    parada = orquestrador.analisar(amb, COMPLETO)
    assert parada["estado"] == E.AGUARDANDO_IA and parada["dados"]["retomar_em"] == E.ENTRADA
    assert parada["mensagem_ao_vendedor"] == "Pedido em análise."
    final, parcial = arquivos(amb, parada)
    assert parcial.exists() and not final.exists()

    falso.fora = set()
    retomada = orquestrador.Analise.retomar(amb, orquestrador.achar_parcial(parada["execucao"])).rodar()
    assert retomada["estado"] == E.GRAVADO and retomada["execucao"] == parada["execucao"]
    est = estados(retomada)
    assert est.index(E.AGUARDANDO_IA) < est.index("RETOMADA") < est.index(E.PARECER)
    assert final.exists() and not parcial.exists()


def test_retomada_no_meio_nao_chama_de_novo_quem_ja_respondeu(montar):
    amb, falso = montar()
    falso.fora = {"juiz"}
    parada = orquestrador.analisar(amb, COMPLETO)
    assert parada["estado"] == E.AGUARDANDO_IA and parada["dados"]["retomar_em"] == E.JUIZ
    falso.fora = set()
    retomada = orquestrador.Analise.retomar(amb, orquestrador.achar_parcial(parada["execucao"])).rodar()
    assert retomada["estado"] == E.GRAVADO
    vezes = Counter(falso.chamadas)
    assert (vezes["entrada"], vezes["triagem"], vezes["decisor"]) == (1, 1, 1)
    assert vezes["juiz"] == 3  # Opus e a reserva caíram; depois, uma resposta


def test_retomar_o_que_ja_foi_gravado_e_recusado(montar):
    amb, _ = montar()
    saida = orquestrador.analisar(amb, REGRA_DURA)
    final, _ = arquivos(amb, saida)
    with pytest.raises(ValueError, match="não há o que retomar"):
        orquestrador.Analise.retomar(amb, final)


def test_retomar_por_outra_origem_e_recusado(montar):
    """Uma execução do Claude Code não continua pela API (e o contrário): custo e resultado não se misturam."""
    amb, falso = montar()
    falso.fora = {"todos"}
    parada = orquestrador.analisar(amb, COMPLETO)
    parcial = orquestrador.achar_parcial(parada["execucao"])
    salvo = json.loads(parcial.read_text(encoding="utf-8"))
    salvo["origem"] = "claude_code"
    parcial.write_text(json.dumps(salvo), encoding="utf-8")
    with pytest.raises(ValueError, match="retome pela mesma origem"):
        orquestrador.Analise.retomar(amb, parcial)


def test_base_mudou_comeca_uma_execucao_nova(montar):
    amb, falso = montar()
    falso.fora = {"todos"}
    parada = orquestrador.analisar(amb, COMPLETO)
    parcial = orquestrador.achar_parcial(parada["execucao"])
    salvo = json.loads(parcial.read_text(encoding="utf-8"))
    salvo["versoes"]["base"] = "outra"
    parcial.write_text(json.dumps(salvo), encoding="utf-8")
    with pytest.raises(orquestrador.BaseMudou):
        orquestrador.Analise.retomar(amb, parcial)


# --- FALTA_DADO: pausa e retoma com a resposta ------------------------------------------------

def test_falta_dado_pausa_e_retoma_com_a_resposta(montar):
    amb, falso = montar(espera=14400)  # a espera religada, sem ninguém para responder agora
    parada = orquestrador.analisar(amb, FALTA)
    assert parada["estado"] == E.FALTA_DADO
    perguntas = parada["dados"]["pendente"]["perguntas"]
    assert perguntas and parada["mensagem_ao_vendedor"] == " ".join(perguntas)

    feitas = []
    amb2, _ = montar(falso=falso, espera=14400,
                     responder=lambda ps: feitas.extend(ps) or ["não sei"] * len(ps))
    retomada = orquestrador.Analise.retomar(amb2, orquestrador.achar_parcial(parada["execucao"])).rodar()
    assert retomada["estado"] == E.GRAVADO and feitas == perguntas
    est = estados(retomada)
    assert est.index("RETOMADA") < est.index(E.PERGUNTA) < len(est) - 1
    rodadas = passos(retomada, E.ENTRADA)[-1]["respondeu"]["rodadas"]
    assert [r["rodada"] for r in rodadas if "rodada" in r] == [1, 2]
    assert rodadas[-1]["respondidas"] is False  # a segunda rodada também não trouxe o dado
    assert retomada["decisao"]["decisao"] == PEDIR


def test_com_a_espera_desligada_o_sem_resposta_e_na_hora(montar):
    amb, _ = montar()
    saida = orquestrador.analisar(amb, FALTA)
    assert saida["estado"] == E.GRAVADO and E.PERGUNTA not in estados(saida)
    assert passos(saida, E.FALTA_DADO)[0]["respondeu"]["respondidas"] is False


def test_caso_de_borda_pede_a_autorizacao(montar):
    def responder(perguntas):
        return ["sim" if p == orquestrador.PERGUNTA_DE_AUTORIZACAO else "" for p in perguntas]

    amb, _ = montar(responder=responder)
    saida = orquestrador.analisar(amb, BORDA)
    assert saida["estado"] == E.GRAVADO
    autorizacao = saida["dados"]["autorizacao"]
    assert autorizacao["pedida"] and autorizacao["resposta"].startswith("autorizou")
    assert passos(saida, E.METRICAS)[-1]["recebeu"]["passagem"] == "autorizacao"
    assert [m for m in passos(saida, E.PERGUNTA)][-1]["recebeu"] == "autorizacao"


# --- Comprovante (D22): só com janela entre o lote e o pedido --------------------------------

def com_comprovante(texto):
    return lambda perguntas: [texto if "comprovante" in p else "" for p in perguntas]


def test_sem_janela_o_comprovante_nao_se_aplica(montar):
    amb, falso = montar()
    saida = orquestrador.analisar(amb, COM_TITULO)
    assert E.COMPROVANTE not in estados(saida) and "comprovante" not in falso.chamadas
    assert (saida["decisao"]["decisao"], saida["decisao"]["por"]) == (RECUSAR, "regra dura")


def test_comprovante_nao_pago_mantem_a_regra_dura(montar):
    amb, falso = montar(responder=com_comprovante("não pago"), janela=date(2026, 12, 1))
    saida = orquestrador.analisar(amb, COM_TITULO)
    assert E.COMPROVANTE in estados(saida) and "comprovante" not in falso.chamadas
    assert (saida["decisao"]["decisao"], saida["decisao"]["por"]) == (RECUSAR, "regra dura")
    assert all(not v["aceito"] for v in saida["dados"]["comprovante"]["lidos"].values())


def test_comprovante_aceito_entra_na_ficha_e_as_metricas_sao_refeitas(montar):
    falso = Falso()
    falso.respostas["comprovante"] = {"aceito": True, "quem_recebeu": "distribuidora", "valor": 1e9,
                                      "data": "2026-12-01", "trecho": "dois"}
    amb, _ = montar(falso, responder=com_comprovante("um dois três"), janela=date(2026, 12, 1))
    saida = orquestrador.analisar(amb, COM_TITULO)
    assert saida["estado"] == E.GRAVADO and falso.chamadas.count("comprovante") == 1
    assert len(saida["dados"]["pagos_por_comprovante"]) == 1
    est = estados(saida)
    assert est.index(E.COMPROVANTE) < len(est) - 1 - est[::-1].index(E.METRICAS)
    assert passos(saida, E.FICHA_MONTADA)[-1]["respondeu"]["pagos_por_comprovante"]
    # neste pedido, o atraso grave era o próprio título: pago, a regra dura não bate mais (a exceção da D22)
    assert saida["decisao"]["por"] != "regra dura" and E.AGENTES in est


def test_comprovante_com_trecho_que_nao_existe_e_recusado(montar):
    falso = Falso()
    falso.respostas["comprovante"] = {"aceito": True, "quem_recebeu": "x", "valor": 1e9, "data": "2026-12-01",
                                      "trecho": "cinco"}
    amb, _ = montar(falso, responder=com_comprovante("um dois três"), janela=date(2026, 12, 1))
    saida = orquestrador.analisar(amb, COM_TITULO)
    lidos = list(saida["dados"]["comprovante"]["lidos"].values())
    assert lidos[0]["motivo"] == "o trecho não está no comprovante" and not saida["dados"]["pagos_por_comprovante"]
    assert saida["decisao"]["por"] == "regra dura"


# --- Travas e erros -----------------------------------------------------------------------------

def neutro_com(**campos):
    return lambda pedido: {**vazio(pedido.esquema), **campos}


def test_numero_fora_da_trilha_duas_vezes_vai_ao_analista(montar):
    falso = Falso()
    falso.respostas["triagem"] = neutro_com(justificativa="A compra média é de R$ 987.654,32.")
    amb, _ = montar(falso)
    saida = orquestrador.analisar(amb, COMPLETO)
    assert (saida["decisao"]["decisao"], saida["decisao"]["por"]) == (ANALISTA_, "número fora da trilha, duas vezes")
    assert falso.chamadas.count("triagem") == 2 and "decisor" not in falso.chamadas
    triagem = [p["numeros_fora_da_trilha"] for p in passos(saida, E.AGENTES) if p.get("agente") == "triagem"]
    assert triagem == [["987.654,32"]] * 2
    assert "números fora da trilha duas vezes" in passos(saida, E.AGENTES)[-1]["respondeu"]


def test_numero_fora_da_trilha_uma_vez_e_corrigido(montar):
    falso, vezes = Falso(), []

    def triagem(pedido):
        vezes.append(1)
        return {**vazio(pedido.esquema), "justificativa": "R$ 987.654,32" if len(vezes) == 1 else "sem números"}

    falso.respostas["triagem"] = triagem
    amb, _ = montar(falso)
    saida = orquestrador.analisar(amb, COMPLETO)
    assert saida["decisao"]["decisao"] != ANALISTA_ and len(vezes) == 2
    tentativas = [p["tentativa"] for p in passos(saida, E.AGENTES) if p["agente"] == "triagem"]
    assert tentativas == [1, 2] and "números que não estão" in passos(saida, E.AGENTES)[1]["recebeu"]


def test_justificativa_vazia_duas_vezes_vai_ao_analista(montar):
    falso = Falso()
    falso.respostas["triagem"] = neutro_com(justificativa=" ")
    amb, _ = montar(falso)
    saida = orquestrador.analisar(amb, COMPLETO)
    assert (saida["decisao"]["decisao"], saida["decisao"]["por"]) == (ANALISTA_, "justificativa vazia, duas vezes")
    assert falso.chamadas.count("triagem") == 2
    assert "veio vazia" in [p for p in passos(saida, E.AGENTES) if p.get("agente") == "triagem"][1]["recebeu"]


def test_justificativa_vazia_uma_vez_e_corrigida(montar):
    falso, vezes = Falso(), []

    def triagem(pedido):
        vezes.append(1)
        return {**vazio(pedido.esquema), "justificativa": "" if len(vezes) == 1 else "sem números"}

    falso.respostas["triagem"] = triagem
    amb, _ = montar(falso)
    saida = orquestrador.analisar(amb, COMPLETO)
    assert saida["decisao"]["decisao"] != ANALISTA_ and len(vezes) == 2
    assert saida["parecer"]["agentes"]["triagem"]["justificativa"] == "sem números"


def test_o_trecho_tirado_fica_so_na_trilha(montar):
    def limpeza(pedido):
        palavra = pedido.entrada.split("<texto>")[-1].split()[0]
        return {"trechos": [{"trecho": palavra, "categoria": "nome de pessoa"}]}

    falso = Falso()
    falso.respostas["limpeza"] = limpeza
    amb, _ = montar(falso)
    saida = orquestrador.analisar(amb, COMPLETO)
    removido = passos(saida, E.LIMPEZA)[0]["respondeu"]["removidos"][0]
    assert removido["trecho"] and removido["vezes"] >= 1
    assert saida["parecer"]["limpeza"] == [{"categoria": "nome de pessoa", "vezes": removido["vezes"],
                                            "motivo": "removido"}]
    juiz = passos(saida, E.JUIZ)[0]["recebeu"]
    tirou = juiz.split("<o_que_a_limpeza_tirou>")[1].split("</o_que_a_limpeza_tirou>")[0]
    assert json.loads(tirou) == saida["parecer"]["limpeza"]


def test_recusa_da_ia_sem_fato_contra_vai_ao_analista_e_e_marcada(montar):
    falso = Falso()
    falso.respostas["decisor"] = neutro_com(proposta="recusar", fatos_citados=[])
    amb, _ = montar(falso)
    saida = orquestrador.analisar(amb, COMPLETO)
    assert saida["decisao"]["decisao"] == ANALISTA_ and saida["decisao"]["travas"]
    assert saida["revisao"]["marcada"] and "IA diferente do motor" in saida["revisao"]["motivos"]


def test_erro_num_passo_fica_na_trilha_e_vai_ao_analista(montar, monkeypatch):
    def quebra(*args, **kwargs):
        raise RuntimeError("de propósito")

    monkeypatch.setattr(orquestrador.travas, "aplicar", quebra)
    amb, _ = montar()
    saida = orquestrador.analisar(amb, COMPLETO)
    assert saida["estado"] == E.GRAVADO and "ERRO" in estados(saida)
    assert (saida["decisao"]["decisao"], saida["decisao"]["por"]) == (ANALISTA_, f"erro no passo {E.TRAVAS}")
    assert saida["mensagem_ao_vendedor"] == "Pedido em análise."


def test_orcamento_da_analise_estourado_vai_ao_analista(montar):
    amb, _ = montar(chamadas_por_analise=3)
    saida = orquestrador.analisar(amb, COMPLETO)
    assert (saida["decisao"]["decisao"], saida["decisao"]["por"]) == (ANALISTA_, "orçamento da análise estourado")
    assert saida["chamadas"] <= 3


# --- Bandeiras: o que a nota não viu precisa de resposta do Decisor -------------------------------

def test_bandeira_sem_resposta_duas_vezes_vai_ao_analista(montar):
    falso = Falso()  # o Decisor neutro responde lista vazia
    amb, _ = montar(falso)
    saida = orquestrador.analisar(amb, COM_BANDEIRA)
    assert (saida["decisao"]["decisao"], saida["decisao"]["por"]) == (ANALISTA_, "bandeira sem resposta, duas vezes")
    decisor = [p for p in passos(saida, E.DECISOR) if p.get("agente") == "decisor"]
    assert [p["bandeiras_sem_resposta"] for p in decisor] == [["renegociacao_recente"]] * 2
    assert "Faltou responder às bandeiras: renegociacao_recente" in decisor[1]["recebeu"]
    assert "<bandeiras>" in decisor[0]["recebeu"]


def test_sinal_contra_respondido_e_mantido_fica_marcado_para_revisao(montar):
    falso = Falso()
    falso.respostas["decisor"] = neutro_com(bandeiras=[{
        "id": "renegociacao_recente", "veredito": "descartada", "mesmo_fato_que": None,
        "motivo": "uma renegociação só, já paga"}])
    amb, _ = montar(falso)
    saida = orquestrador.analisar(amb, COM_BANDEIRA)
    assert saida["decisao"]["decisao"] != ANALISTA_ and falso.chamadas.count("decisor") == 1
    revisao = saida["revisao"]
    assert revisao["marcada"] and "sinal contra e decisão igual à do motor" in revisao["motivos"]
    assert revisao["sinais_contra"][0]["veredito"] == "descartada"
    assert saida["parecer"]["bandeiras"][0]["motivo"] == "uma renegociação só, já paga"


def test_sem_bandeira_nada_muda(montar):
    amb, falso = montar()
    saida = orquestrador.analisar(amb, COMPLETO)
    assert saida["parecer"]["bandeiras"] == [] and falso.chamadas.count("decisor") == 1
    assert "sinal contra e decisão igual à do motor" not in saida["revisao"]["motivos"]


# --- Várias análises ao mesmo tempo --------------------------------------------------------------

MENSAGENS = ("Aprovado: R$ ", "Aprovado em parte: R$ ", "Aprovado com condição: R$ ", "Para seguir, precisamos de: ",
             "Não aprovado.", "Pedido em análise.")


def test_varias_analises_ao_mesmo_tempo_nao_misturam_nada(montar):
    sozinho, _ = montar()
    uma_a_uma = {p: orquestrador.analisar(sozinho, p) for p in TODOS}
    juntas, _ = montar()
    with ThreadPoolExecutor(max_workers=len(TODOS)) as threads:
        saidas = dict(zip(TODOS, threads.map(lambda p: orquestrador.analisar(juntas, p), TODOS)))
    assert len({s["execucao"] for s in saidas.values()}) == len(TODOS)
    for pedido, saida in saidas.items():
        antes = uma_a_uma[pedido]
        assert saida["trilha"][0]["recebeu"]["pedido_id"] == pedido
        assert saida["chamadas"] == antes["chamadas"] == sum(p.get("chamadas") or 0 for p in saida["trilha"])
        assert estados(saida) == estados(antes)
        assert {k: saida["decisao"].get(k) for k in ("decisao", "por", "valor")} == \
            {k: antes["decisao"].get(k) for k in ("decisao", "por", "valor")}


@pytest.mark.parametrize("pedido", TODOS)
def test_mensagem_ao_vendedor_nunca_leva_o_motivo(montar, pedido):
    amb, _ = montar()
    saida = orquestrador.analisar(amb, pedido)
    mensagem, por = saida["mensagem_ao_vendedor"], saida["decisao"]["por"]
    assert mensagem.startswith(MENSAGENS), mensagem
    assert por not in mensagem and "nota" not in mensagem.lower()
