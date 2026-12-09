"""Porta da fase 3, sem rede: a porta de IA, sem chamar provedor nenhum.

Confere:
- o núcleo não importa SDK de provedor (portão 4);
- a configuração dos três ambientes é válida, e produção recusa provedor não
  liberado (portão 5);
- `esquema_comum` reduz o esquema ao que todos aceitam;
- o orçamento e a telemetria aguentam várias threads ao mesmo tempo;
- o roteador: troca de modelo, nova tentativa, validação, recusa, e SemIA
  quando todos falham (portão 2, sem rede);
- o provedor simulado: resposta válida para todo esquema, só em dev, marcado e
  com telemetria separada.

Os provedores de mentira daqui (`Roteiro`) só servem para testar o roteador;
não provam nada sobre provedor real (isso é o teste de contrato, C16).
"""

import ast
import copy
import json
import threading
from datetime import date, datetime
from enum import Enum
from pathlib import Path
from typing import Literal

import pytest
from pydantic import BaseModel, Field

from ia import configuracao
from ia.adaptadores.estrutural import AdaptadorEstrutural
from ia.orcamento import Orcamento
from ia.porta import Contexto, Porta, esquema_comum
from ia.telemetria import CAMPOS, Telemetria
from ia.tipos import (
    NAO_INFORMADO,
    Adaptador,
    Categoria,
    ConfiguracaoInvalida,
    ErroProvedor,
    Esforco,
    EsquemaIncompativel,
    OrcamentoEstourado,
    Pedido,
    RespostaBruta,
    SemIA,
)

RAIZ = Path(__file__).resolve().parent.parent

# SDKs de provedor de IA que só podem ser importados em ia/adaptadores/.
SDKS = {"anthropic", "openai", "google.genai", "google.generativeai", "mistralai", "cohere"}
# Fora do núcleo: o ambiente do uv, a cópia publicada, e o teste que monta
# erros do SDK à mão para conferir a tradução do adaptador.
FORA_DO_NUCLEO = (".venv", "publicacao", "ia/adaptadores")
TESTES_DO_ADAPTADOR = {"testes/test_adaptador_anthropic.py"}


# ---------------------------------------------------------------- portão 4

def importados(caminho: Path) -> set[str]:
    nomes = set()
    for no in ast.walk(ast.parse(caminho.read_text(encoding="utf-8"))):
        if isinstance(no, ast.Import):
            nomes.update(a.name for a in no.names)
        elif isinstance(no, ast.ImportFrom) and no.module and no.level == 0:
            nomes.add(no.module)
            nomes.update(f"{no.module}.{a.name}" for a in no.names)
    return nomes


def eh_sdk(nome: str) -> bool:
    return any(nome == sdk or nome.startswith(sdk + ".") for sdk in SDKS)


def test_nucleo_nao_importa_sdk_de_provedor():
    culpados = []
    for caminho in RAIZ.rglob("*.py"):
        relativo = caminho.relative_to(RAIZ).as_posix()
        if relativo.startswith(FORA_DO_NUCLEO) or relativo in TESTES_DO_ADAPTADOR:
            continue
        culpados += [f"{relativo}: {nome}" for nome in importados(caminho) if eh_sdk(nome)]
    assert not culpados, "SDK de provedor fora de ia/adaptadores/: " + ", ".join(culpados)


def test_a_varredura_enxerga_o_sdk_no_adaptador():
    # Controle: se a varredura não achasse o SDK onde ele está, o teste acima não provaria nada.
    assert eh_sdk("anthropic")
    assert any(eh_sdk(n) for n in importados(RAIZ / "ia/adaptadores/provedor_anthropic.py"))


# ---------------------------------------------------------------- configuração

def brutos(ambiente="dev"):
    catalogo = configuracao.ler_yaml(configuracao.CATALOGO)
    amb = configuracao.ler_yaml(configuracao.PASTA_AMBIENTES / f"{ambiente}.yml")
    return copy.deepcopy(catalogo), copy.deepcopy(amb)


@pytest.mark.parametrize("ambiente", configuracao.AMBIENTES)
def test_configuracao_dos_tres_ambientes_e_valida(ambiente):
    catalogo, amb = brutos(ambiente)
    for provedor in catalogo["provedores"].values():
        provedor["liberado"] = True  # aqui se confere a forma; a liberação tem teste próprio
    configuracao.montar(catalogo, amb)


def test_os_tres_ambientes_tem_as_mesmas_rotas_e_tetos():
    # Só se promove configuração entre ambientes (C9): fora o nome e a marca, são iguais.
    base = brutos("dev")[1]
    for ambiente in ("staging", "prod"):
        outro = brutos(ambiente)[1]
        for chave in ("rotas", "tarefas", "escada", "orcamento", "limites", "autor_e_revisor", "cache_prompt"):
            assert outro[chave] == base[chave], f"{ambiente}: {chave} diferente de dev"
    assert brutos("prod")[1]["exige_liberado"] is True
    assert brutos("dev")[1]["exige_liberado"] is False


def test_producao_recusa_provedor_nao_liberado_e_dev_aceita():
    catalogo, prod = brutos("prod")
    catalogo["provedores"]["anthropic"]["liberado"] = False
    with pytest.raises(ConfiguracaoInvalida, match="não liberado"):
        configuracao.montar(catalogo, prod)
    _, dev = brutos("dev")
    configuracao.montar(catalogo, dev)


def test_modelo_fora_do_catalogo_e_recusado():
    catalogo, amb = brutos()
    amb["rotas"]["leve"][0]["modelo"] = "modelo-que-nao-existe"
    with pytest.raises(ConfiguracaoInvalida, match="sem preço"):
        configuracao.montar(catalogo, amb)


def test_tarefa_sem_nivel_e_recusada():
    catalogo, amb = brutos()
    amb["tarefas"]["triagem"] = "nivel_inexistente"
    with pytest.raises(ConfiguracaoInvalida, match="sem rota"):
        configuracao.montar(catalogo, amb)


def test_revisor_do_mesmo_modelo_do_autor_e_recusado():
    catalogo, amb = brutos()
    amb["rotas"]["revisor_base"] = copy.deepcopy(amb["rotas"]["preenchedor_base"])
    with pytest.raises(ConfiguracaoInvalida, match="mesmo modelo"):
        configuracao.montar(catalogo, amb)


def test_campo_desconhecido_na_configuracao_e_erro():
    catalogo, amb = brutos()
    amb["temperatura"] = 0
    with pytest.raises(Exception):
        configuracao.montar(catalogo, amb)


def com_escada(amb: dict) -> dict:
    """A escada está desligada nos três ambientes (C13b revista); o mecanismo continua testado."""
    amb["rotas"]["pesado_escada"] = [{"provedor": "anthropic", "modelo": "claude-opus-5-5", "esforco": "medio",
                                      "max_tokens": 16000}]
    amb["escada"] = {"pesado": "pesado_escada"}
    return amb


@pytest.mark.parametrize("ambiente", configuracao.AMBIENTES)
def test_agentes_nunca_rodam_no_opus(ambiente):
    """C13b e D2 revistas: sem escada; o Opus só no juiz e no revisor da base, nem como reserva."""
    catalogo, amb = brutos(ambiente)
    for provedor in catalogo["provedores"].values():
        provedor["liberado"] = True
    config = configuracao.montar(catalogo, amb)
    assert config.ambiente.escada == {}
    com_opus = {tarefa for tarefa, nivel in config.ambiente.tarefas.items()
                if any(p.modelo == "claude-opus-5-5" for p in config.ambiente.rotas[nivel])}
    assert com_opus == {"juiz", "revisor_base"}


def test_escada_sobe_so_o_nivel_pesado():
    catalogo, amb = brutos()
    config = configuracao.montar(catalogo, com_escada(amb))
    assert config.nivel("fraude", escada=True) == "pesado_escada"
    assert config.nivel("fraude") == "pesado"
    assert config.nivel("entrada", escada=True) == "leve"


# ---------------------------------------------------------------- esquema comum

class Cor(str, Enum):
    vogal = "vogal"
    consoante = "consoante"


class Item(BaseModel):
    nome: str
    inicial: Cor
    nota: str | None


class Lista(BaseModel):
    itens: list[Item]
    total: int


def test_esquema_comum_junta_referencias_e_fecha_objetos():
    esquema = esquema_comum(Lista)
    texto = json.dumps(esquema)
    assert "$ref" not in texto and "$defs" not in texto and "title" not in texto
    assert esquema["additionalProperties"] is False
    item = esquema["properties"]["itens"]["items"]
    assert item["additionalProperties"] is False
    assert item["properties"]["inicial"]["enum"] == ["vogal", "consoante"]
    assert set(item["required"]) == {"nome", "inicial", "nota"}


class ComPadrao(BaseModel):
    valor: int = 0


class ComTamanho(BaseModel):
    texto: str = Field(max_length=10)


class ComMinimo(BaseModel):
    numero: int = Field(ge=0)


class Recursivo(BaseModel):
    filhos: list["Recursivo"]


@pytest.mark.parametrize("modelo", [ComPadrao, ComTamanho, ComMinimo, Recursivo])
def test_esquema_comum_recusa_o_que_nem_todo_provedor_aceita(modelo):
    with pytest.raises(EsquemaIncompativel):
        esquema_comum(modelo)


# ---------------------------------------------------------------- orçamento

def tetos(analise=(1.0, 15), rodada=None, preparacao=(3.0, 10)):
    def teto(par):
        return None if par is None else {"custo_usd": par[0], "chamadas": par[1]}
    return configuracao.Orcamento.model_validate(
        {"analise": teto(analise), "rodada": teto(rodada), "preparacao": teto(preparacao)})


def test_orcamento_soma_certo_com_20_threads():
    orcamento = Orcamento(tetos(analise=(1000.0, 100_000), rodada=(1000.0, 100_000)))

    def gastar(n):
        for _ in range(50):
            orcamento.reservar("analise", f"a{n % 4}")
            orcamento.registrar("analise", f"a{n % 4}", 0.001)

    threads = [threading.Thread(target=gastar, args=(n,)) for n in range(20)]
    for t in threads:
        t.start()
    for t in threads:
        t.join()
    rodada = orcamento.saldo("analise", "a0")["rodada"]
    assert rodada["chamadas"] == 1000
    assert rodada["custo_usd"] == pytest.approx(1.0)
    assert orcamento.saldo("analise", "a0")["analise"]["chamadas"] == 250


def test_orcamento_barra_a_chamada_alem_do_teto_mesmo_com_threads():
    orcamento = Orcamento(tetos(analise=(1.0, 15)))
    passaram, barradas = [], []

    def tentar():
        try:
            orcamento.reservar("analise", "x")
            passaram.append(1)
        except OrcamentoEstourado:
            barradas.append(1)

    threads = [threading.Thread(target=tentar) for _ in range(40)]
    for t in threads:
        t.start()
    for t in threads:
        t.join()
    assert len(passaram) == 15 and len(barradas) == 25


def test_orcamento_por_custo_e_liberar_mais():
    orcamento = Orcamento(tetos())
    orcamento.reservar("preparacao", "base1")
    orcamento.registrar("preparacao", "base1", 3.5)  # uma chamada pode passar do teto pelo próprio custo
    with pytest.raises(OrcamentoEstourado):
        orcamento.reservar("preparacao", "base1")
    orcamento.liberar_mais("preparacao", "base1")  # o dono dos dados liberou mais uma vez (D26)
    orcamento.reservar("preparacao", "base1")
    orcamento.reservar("preparacao", "base2")  # outra base tem o seu próprio teto


# ---------------------------------------------------------------- telemetria

def test_telemetria_com_varias_threads_grava_linhas_inteiras(tmp_path):
    telemetria = Telemetria(tmp_path / "t.jsonl")
    linha = {c: "x" * 200 for c in CAMPOS}

    def escrever(n):
        for i in range(50):
            telemetria.registrar({**linha, "chave": f"{n}-{i}"})

    threads = [threading.Thread(target=escrever, args=(n,)) for n in range(20)]
    for t in threads:
        t.start()
    for t in threads:
        t.join()
    linhas = (tmp_path / "t.jsonl").read_text(encoding="utf-8").splitlines()
    assert len(linhas) == 1000
    assert len({json.loads(texto)["chave"] for texto in linhas}) == 1000


def test_telemetria_recusa_linha_fora_do_formato(tmp_path):
    with pytest.raises(ValueError):
        Telemetria(tmp_path / "t.jsonl").registrar({"tarefa": "x"})


# ---------------------------------------------------------------- roteador

class Fumaca(BaseModel):
    invertida: str
    letras: int


def bruta(texto: str, stop="end_turn") -> RespostaBruta:
    return RespostaBruta(
        texto=texto, modelo_efetivo="de-mentira", stop_reason=stop, id_requisicao="req_teste",
        versao_api=NAO_INFORMADO, tokens_entrada=100, tokens_saida=20, tokens_raciocinio=NAO_INFORMADO,
        tokens_cache_leitura=0, tokens_cache_escrita=0, tentativas_sdk_usadas=0,
        parametros_enviados={}, parametros_efetivos={})


VALIDA = '{"invertida": "atrop", "letras": 5}'


class Roteiro(Adaptador):
    """Adaptador de mentira: responde, por modelo, uma lista de reações em ordem."""

    nome = "roteiro"

    def __init__(self, reacoes: dict[str, list]):
        self.reacoes = {m: list(r) for m, r in reacoes.items()}
        self.chamados: list[str] = []

    def gerar(self, pedido):
        self.chamados.append(pedido.modelo)
        reacao = self.reacoes[pedido.modelo].pop(0)
        if isinstance(reacao, ErroProvedor):
            raise reacao
        return bruta(reacao)


def porta_de_teste(tmp_path, reacoes, analise=(1.0, 15), escada=False) -> tuple[Porta, Roteiro]:
    catalogo, amb = brutos()
    if escada:
        com_escada(amb)
    amb["caminhos"] = {"telemetria": str(tmp_path / "telemetria.jsonl"),
                       "orcamento": str(tmp_path / "orcamento.jsonl")}
    amb["orcamento"]["analise"] = {"custo_usd": analise[0], "chamadas": analise[1]}
    config = configuracao.montar(catalogo, amb)
    roteiro = Roteiro(reacoes)
    return Porta("dev", adaptadores={"anthropic": roteiro}, configuracao=config), roteiro


def contexto(**extra) -> Contexto:
    return Contexto(conta="analise", chave="teste", estado="TESTE", **extra)


def linhas(tmp_path) -> list[dict]:
    texto = (tmp_path / "telemetria.jsonl").read_text(encoding="utf-8")
    return [json.loads(t) for t in texto.splitlines()]


HAIKU, SONNET, OPUS = "claude-haiku-5-5", "claude-sonnet-5-5", "claude-opus-5-5"


def test_primeiro_da_rota_responde(tmp_path):
    porta, roteiro = porta_de_teste(tmp_path, {HAIKU: [VALIDA]})
    resposta = porta.gerar("fumaca", "s", "e", Fumaca, contexto())
    assert resposta.objeto == Fumaca(invertida="atrop", letras=5)
    assert (resposta.modelo, resposta.fallback, resposta.chamadas) == (HAIKU, False, 1)
    assert resposta.custo_usd == pytest.approx(100 * 0.10 / 1e6 + 20 * 0.50 / 1e6)
    [linha] = linhas(tmp_path)
    assert linha["validacao"] == "passou" and linha["resultado"] == "ok"


def test_todos_falham_sai_sem_ia(tmp_path):
    fora = ErroProvedor(Categoria.trocar, "fora do ar")
    porta, roteiro = porta_de_teste(tmp_path, {HAIKU: [fora], SONNET: [fora]})
    with pytest.raises(SemIA) as erro:
        porta.gerar("fumaca", "s", "e", Fumaca, contexto())
    assert len(erro.value.motivos) == 2
    assert roteiro.chamados == [HAIKU, SONNET]
    assert [l["resultado"] for l in linhas(tmp_path)] == ["trocar", "trocar"]


def test_json_invalido_duas_vezes_passa_para_a_reserva(tmp_path):
    porta, roteiro = porta_de_teste(tmp_path, {HAIKU: ["{}", '{"letras": "cinco"}'], SONNET: [VALIDA]})
    resposta = porta.gerar("fumaca", "s", "e", Fumaca, contexto())
    assert resposta.modelo == SONNET and resposta.fallback and resposta.chamadas == 3
    registro = linhas(tmp_path)
    assert [l["validacao"] for l in registro] == ["falhou", "falhou", "passou"]
    assert registro[2]["fallback"]["de"] == f"anthropic/{HAIKU}"


def test_json_invalido_uma_vez_tenta_de_novo_no_mesmo_modelo(tmp_path):
    porta, roteiro = porta_de_teste(tmp_path, {HAIKU: ["{}", VALIDA]})
    resposta = porta.gerar("fumaca", "s", "e", Fumaca, contexto())
    assert resposta.modelo == HAIKU and not resposta.fallback and resposta.chamadas == 2


@pytest.mark.parametrize("categoria", [Categoria.recusa, Categoria.cortado, Categoria.trocar])
def test_recusa_corte_e_troca_passam_para_a_reserva(tmp_path, categoria):
    porta, roteiro = porta_de_teste(tmp_path, {HAIKU: [ErroProvedor(categoria, "x")], SONNET: [VALIDA]})
    resposta = porta.gerar("fumaca", "s", "e", Fumaca, contexto())
    assert resposta.modelo == SONNET and resposta.fallback
    assert linhas(tmp_path)[0]["resultado"] == categoria.value


def test_falha_passageira_tenta_o_mesmo_modelo(tmp_path):
    passageira = ErroProvedor(Categoria.tentar_de_novo, "sobrecarga")
    porta, roteiro = porta_de_teste(tmp_path, {HAIKU: [passageira, VALIDA]})
    resposta = porta.gerar("fumaca", "s", "e", Fumaca, contexto())
    assert roteiro.chamados == [HAIKU, HAIKU] and resposta.modelo == HAIKU


def test_pedido_invalido_para_sem_trocar(tmp_path):
    porta, roteiro = porta_de_teste(tmp_path, {HAIKU: [ErroProvedor(Categoria.parar, "400")]})
    with pytest.raises(ErroProvedor):
        porta.gerar("fumaca", "s", "e", Fumaca, contexto())
    assert roteiro.chamados == [HAIKU]


def test_orcamento_estourado_impede_a_chamada(tmp_path):
    porta, roteiro = porta_de_teste(tmp_path, {HAIKU: ["{}", "{}"], SONNET: [VALIDA]}, analise=(1.0, 2))
    with pytest.raises(OrcamentoEstourado):
        porta.gerar("fumaca", "s", "e", Fumaca, contexto())
    assert roteiro.chamados == [HAIKU, HAIKU]  # a terceira não saiu


def test_revisor_do_mesmo_modelo_fica_marcado(tmp_path):
    porta, roteiro = porta_de_teste(tmp_path, {HAIKU: [VALIDA]})
    resposta = porta.gerar("fumaca", "s", "e", Fumaca, contexto(modelo_do_autor=HAIKU))
    assert resposta.mesmo_modelo_do_autor
    assert linhas(tmp_path)[0]["mesmo_modelo_do_autor"] is True


def test_escada_usa_a_rota_de_cima(tmp_path):
    porta, roteiro = porta_de_teste(tmp_path, {OPUS: [VALIDA]}, escada=True)
    resposta = porta.gerar("fraude", "s", "e", Fumaca, contexto(escada=True))
    assert resposta.modelo == OPUS
    assert linhas(tmp_path)[0]["nivel"] == "pesado_escada"


def test_linha_de_telemetria_tem_todos_os_campos(tmp_path):
    porta, roteiro = porta_de_teste(tmp_path, {HAIKU: [VALIDA]})
    porta.gerar("fumaca", "sistema", "entrada", Fumaca, contexto())
    [linha] = linhas(tmp_path)
    assert list(linha) == list(CAMPOS)
    assert len(linha["versao_prompt"]) == 16 and len(linha["versao_semantica"]) == 16


# ---------------------------------------------------------------- provedor simulado (só em dev)


class Variado(BaseModel):
    texto: str
    inteiro: int
    decimal: float
    ligado: bool
    quando: date
    momento: datetime
    tipo: Literal["a", "b"]
    cor: Cor
    talvez: int | None
    itens: list[Item]
    dentro: Item


@pytest.mark.parametrize("modelo", [Fumaca, Lista, Variado])
def test_simulador_devolve_resposta_valida_para_todo_esquema(modelo):
    pedido = Pedido(modelo="estrutural", sistema="s", entrada="e", esquema=esquema_comum(modelo),
                    esforco=Esforco.baixo, max_tokens=1, tempo_maximo_s=1, tentativas_sdk=0, cache_prompt=False)
    modelo.model_validate_json(AdaptadorEstrutural().gerar(pedido).texto)


def porta_simulada(tmp_path) -> Porta:
    catalogo, amb = brutos("dev")
    amb["caminhos"] = {"telemetria": str(tmp_path / "telemetria.jsonl"),
                       "orcamento": str(tmp_path / "orcamento.jsonl")}
    return Porta("dev", configuracao=configuracao.montar(catalogo, amb), simulada=True)


def test_porta_simulada_responde_marcada_e_em_arquivo_separado(tmp_path):
    porta = porta_simulada(tmp_path)
    for tarefa in ("entrada", "fraude", "juiz", "preenchedor_base"):
        resposta = porta.gerar(tarefa, "s", "e", Variado, contexto())
        assert resposta.simulada and resposta.provedor == "estrutural" and resposta.custo_usd == 0
    assert not (tmp_path / "telemetria.jsonl").exists()  # a telemetria real fica limpa
    simuladas = [json.loads(t) for t in (tmp_path / "telemetria_simulada.jsonl").read_text().splitlines()]
    assert len(simuladas) == 4 and all(l["simulado"] is True for l in simuladas)


@pytest.mark.parametrize("ambiente", ["staging", "prod"])
def test_porta_simulada_nao_abre_fora_de_dev(ambiente):
    catalogo, amb = brutos(ambiente)
    catalogo["provedores"]["anthropic"]["liberado"] = True
    with pytest.raises(ConfiguracaoInvalida, match="só abre em dev"):
        Porta(ambiente, configuracao=configuracao.montar(catalogo, amb), simulada=True)


@pytest.mark.parametrize("ambiente", ["staging", "prod"])
def test_rota_com_provedor_simulado_e_recusada_fora_de_dev(ambiente):
    catalogo, amb = brutos(ambiente)
    catalogo["provedores"]["anthropic"]["liberado"] = True
    amb["rotas"]["leve"].append({"provedor": "estrutural", "modelo": "estrutural", "esforco": "baixo",
                                 "max_tokens": 1})
    with pytest.raises(ConfiguracaoInvalida, match="fora da API e só abre em dev"):
        configuracao.montar(catalogo, amb)


def test_provedor_fora_da_api_precisa_dizer_onde_abre_e_nunca_abre_em_prod():
    catalogo, amb = brutos()
    sem_lista = copy.deepcopy(catalogo)
    del sem_lista["provedores"]["claude_code"]["abre_em"]
    with pytest.raises(Exception, match="abre_em"):
        configuracao.montar(sem_lista, amb)
    em_prod = copy.deepcopy(catalogo)
    em_prod["provedores"]["claude_code"]["abre_em"] = ["dev", "prod"]
    with pytest.raises(Exception):
        configuracao.montar(em_prod, amb)
    da_api = copy.deepcopy(catalogo)
    da_api["provedores"]["anthropic"]["abre_em"] = ["dev"]
    with pytest.raises(Exception, match="abre_em"):
        configuracao.montar(da_api, amb)


@pytest.mark.parametrize("ambiente", configuracao.AMBIENTES)
def test_nenhuma_rota_dos_arquivos_usa_o_simulador(ambiente):
    # O simulador só entra quando alguém pede (Porta(..., simulada=True)), nunca pela configuração.
    catalogo, amb = brutos(ambiente)
    simulados = {n for n, p in catalogo["provedores"].items() if p.get("origem", "api") != "api"}
    usados = {passo["provedor"] for passos in amb["rotas"].values() for passo in passos}
    assert not (usados & simulados)


def test_simulador_nunca_e_liberado():
    catalogo, _ = brutos()
    assert all(not p["liberado"] for p in catalogo["provedores"].values() if p.get("origem", "api") != "api")
