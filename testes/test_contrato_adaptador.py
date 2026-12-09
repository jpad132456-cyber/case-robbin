"""Testes de contrato do adaptador da Anthropic, com chamadas reais (plano, 5.10).

Rodam só com `uv run pytest -m provedor` e custam alguns centavos (quase tudo
no Haiku 5.5). Passando todos, o provedor pode receber `liberado: true` no
ia/config.yml (C16). O mesmo conjunto vale, sem mudança, para qualquer
provedor que vier: só muda a rota.

Os textos e esquemas daqui são neutros: não falam de crédito nem de lojista
(este projeto não inventa dado). Quando `agentes/esquemas.py` existir (fase 7),
o item 1 passa a percorrer todos os esquemas reais.
"""

import copy
import json
import subprocess
import threading
from enum import Enum

import pytest
from pydantic import BaseModel

from ia import configuracao
from ia.porta import Contexto, Porta, esquema_comum
from ia.telemetria import CAMPOS
from ia.tipos import NAO_INFORMADO, Categoria, Esforco, ErroProvedor, Pedido, SemIA

pytestmark = pytest.mark.provedor

PROVEDOR = "anthropic"
MODELO_LEVE = "claude-haiku-5-5"
SISTEMA = "Responda só no formato JSON pedido."


class Inicial(str, Enum):
    vogal = "vogal"
    consoante = "consoante"


class Palavra(BaseModel):
    palavra: str
    letras: int
    inicial: Inicial
    observacao: str | None


class ListaDePalavras(BaseModel):
    palavras: list[Palavra]


ENTRADA = ("Para cada palavra de 'mesa cadeira armário', diga quantas letras tem e se começa com "
           "vogal ou consoante. Deixe a observação nula.")


@pytest.fixture(scope="module")
def pasta(tmp_path_factory):
    return tmp_path_factory.mktemp("contrato")


def porta_real(pasta, mudar=None) -> Porta:
    catalogo = configuracao.ler_yaml(configuracao.CATALOGO)
    amb = configuracao.ler_yaml(configuracao.PASTA_AMBIENTES / "dev.yml")
    amb["caminhos"] = {"telemetria": str(pasta / "telemetria.jsonl"), "orcamento": str(pasta / "orcamento.jsonl")}
    if mudar:
        mudar(catalogo, amb)
    return Porta("dev", configuracao=configuracao.montar(catalogo, amb))


def contexto(chave="contrato") -> Contexto:
    return Contexto(conta="analise", chave=chave, estado="TESTE_DE_CONTRATO")


def pedido(esquema=ListaDePalavras, **mudancas) -> Pedido:
    base = dict(modelo=MODELO_LEVE, sistema=SISTEMA, entrada=ENTRADA, esquema=esquema_comum(esquema),
                esforco=Esforco.baixo, max_tokens=16000, tempo_maximo_s=120, tentativas_sdk=2,
                cache_prompt=False)
    return Pedido(**{**base, **mudancas})


# 1. resposta válida no esquema
def test_1_resposta_valida_no_esquema(pasta):
    resposta = porta_real(pasta).gerar("fumaca", SISTEMA, ENTRADA, ListaDePalavras, contexto())
    assert isinstance(resposta.objeto, ListaDePalavras)
    assert [p.palavra for p in resposta.objeto.palavras] == ["mesa", "cadeira", "armário"]
    assert resposta.modelo == MODELO_LEVE and not resposta.fallback


# 2. corte de verdade → cortado (a recusa é conferida pela tradução, sem provocar o modelo)
def test_2_corte_vira_cortado(pasta):
    adaptador = porta_real(pasta).adaptador(PROVEDOR)
    with pytest.raises(ErroProvedor) as erro:
        adaptador.gerar(pedido(max_tokens=16))
    assert erro.value.categoria == Categoria.cortado
    assert erro.value.bruta.tokens_saida > 0  # o corte foi cobrado e entra no orçamento


# 3. modelo inexistente → trocar; uma rota só com ele → SemIA (portão 2, real)
def test_3_modelo_inexistente_troca_e_rota_vazia_da_sem_ia(pasta):
    inexistente = "claude-modelo-que-nao-existe"

    def mudar(catalogo, amb):
        precos = catalogo["provedores"][PROVEDOR]["modelos"]
        precos[inexistente] = copy.deepcopy(precos[MODELO_LEVE])
        amb["rotas"]["leve"] = [{"provedor": PROVEDOR, "modelo": inexistente, "esforco": "baixo",
                                 "max_tokens": 1000}]

    porta = porta_real(pasta, mudar)
    with pytest.raises(ErroProvedor) as erro:
        porta.adaptador(PROVEDOR).gerar(pedido(modelo=inexistente))
    assert erro.value.categoria == Categoria.trocar
    with pytest.raises(SemIA):
        porta.gerar("fumaca", SISTEMA, ENTRADA, ListaDePalavras, contexto("contrato-sem-ia"))


# 4. todos os campos da telemetria preenchidos
def test_4_telemetria_completa(pasta):
    porta = porta_real(pasta)
    porta.gerar("fumaca", SISTEMA, ENTRADA, ListaDePalavras, contexto("contrato-telemetria"))
    linhas = [json.loads(t) for t in (pasta / "telemetria.jsonl").read_text(encoding="utf-8").splitlines()]
    linha = [l for l in linhas if l["chave"] == "contrato-telemetria"][-1]
    assert list(linha) == list(CAMPOS)
    podem_ser_nulos = {"recusa_categoria", "erro", "motivo_nova_tentativa", "fallback"}
    vazios = [c for c in CAMPOS if c not in podem_ser_nulos and linha[c] in (None, "")]
    assert not vazios, f"campos vazios: {vazios}"
    assert linha["tokens_entrada"] > 0 and linha["tokens_saida"] > 0
    assert isinstance(linha["tokens_raciocinio"], int) or linha["tokens_raciocinio"] == NAO_INFORMADO
    assert linha["id_requisicao"].startswith("req_")
    assert linha["modelo_efetivo"].startswith(MODELO_LEVE)
    assert linha["custo_usd"] > 0
    assert "não enviada" in linha["parametros_enviados"]["temperatura"]


# 5. respeita o tempo máximo
def test_5_tempo_maximo(pasta):
    adaptador = porta_real(pasta).adaptador(PROVEDOR)
    with pytest.raises(ErroProvedor) as erro:
        adaptador.gerar(pedido(tempo_maximo_s=0.01, tentativas_sdk=0))
    assert erro.value.categoria == Categoria.trocar
    assert "tempo esgotado" in erro.value.mensagem


# 6. várias chamadas ao mesmo tempo
def test_6_cinco_chamadas_ao_mesmo_tempo(pasta):
    porta = porta_real(pasta)
    respostas, erros = {}, []

    def chamar(n):
        try:
            respostas[n] = porta.gerar("fumaca", SISTEMA, ENTRADA, ListaDePalavras, contexto(f"contrato-paralelo-{n}"))
        except Exception as erro:  # noqa: BLE001 - o teste quer ver qualquer falha
            erros.append(erro)

    threads = [threading.Thread(target=chamar, args=(n,)) for n in range(5)]
    for t in threads:
        t.start()
    for t in threads:
        t.join()
    assert not erros and len(respostas) == 5
    linhas = [json.loads(t) for t in (pasta / "telemetria.jsonl").read_text(encoding="utf-8").splitlines()]
    chaves = {l["chave"] for l in linhas if l["chave"].startswith("contrato-paralelo-") and l["validacao"] == "passou"}
    assert len(chaves) == 5


# 7. nenhuma credencial em log, trilha ou telemetria (roda por último)
def test_7_nenhuma_credencial_gravada(pasta):
    arquivos = list(pasta.glob("*.jsonl")) + list((configuracao.RAIZ / "saidas").glob("*.jsonl"))
    texto = "\n".join(a.read_text(encoding="utf-8") for a in arquivos)
    assert "sk-ant" not in texto
    try:
        token = subprocess.run(["ant", "auth", "print-credentials", "--access-token"],
                               capture_output=True, text=True, timeout=30).stdout.strip()
    except (OSError, subprocess.TimeoutExpired):
        token = ""
    if len(token) >= 20:
        assert token not in texto and token[:20] not in texto
