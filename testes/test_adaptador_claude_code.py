"""O adaptador do Claude Code (dev e staging), sem chamar o Claude Code de verdade.

Confere:
- a linha de comando: as nossas instruções no lugar das do Claude Code, sem
  ferramentas, sem configurações do projeto, com o modelo, o esforço e o esquema;
  a entrada nunca vai na linha de comando;
- a trava de custo: nenhuma variável ANTHROPIC_* chega ao processo (com a chave
  da API presente, o Claude Code cobraria pela API);
- o processo roda numa pasta vazia, fora do projeto (não lê os arquivos de instrução do repositório);
- a tradução das saídas: resposta, cota esgotada, pedido inválido, recusa, corte;
- a porta com claude_code=True: os mesmos modelos e reservas, três chamadas por
  vez, telemetria separada, marcada como fora da API; abre em dev e staging,
  nunca em prod (C27 revista).

O `claude` de verdade é trocado por um script de mentira que grava o que recebeu.
"""

import json
import stat
import sys
from pathlib import Path

import pytest

from ia import configuracao
from ia.adaptadores import claude_code
from ia.adaptadores.claude_code import AdaptadorClaudeCode, ambiente_limpo, ler_saida, montar_comando
from ia.porta import Contexto, Porta, esquema_comum
from ia.tipos import Categoria, ConfiguracaoInvalida, ErroProvedor, Esforco, Pedido

from testes.test_ia import VALIDA, Fumaca, brutos

RAIZ = Path(__file__).resolve().parent.parent
HAIKU, SONNET, OPUS = "claude-haiku-5-5", "claude-sonnet-5-5", "claude-opus-5-5"


def pedido(**extra) -> Pedido:
    base = dict(modelo=HAIKU, sistema="INSTRUCOES FIXAS", entrada="ENTRADA DO PEDIDO",
                esquema=esquema_comum(Fumaca), esforco=Esforco.baixo, max_tokens=16000,
                tempo_maximo_s=30, tentativas_sdk=2, cache_prompt=False)
    return Pedido(**{**base, **extra})


def saida_ok(**extra) -> dict:
    return {"type": "result", "subtype": "success", "is_error": False, "stop_reason": "end_turn",
            "session_id": "sessao-1", "result": "", "structured_output": json.loads(VALIDA),
            "usage": {"input_tokens": 120, "output_tokens": 30, "cache_read_input_tokens": 0,
                      "cache_creation_input_tokens": 0, "output_tokens_details": {"thinking_tokens": 10}},
            "modelUsage": {HAIKU: {}}, "total_cost_usd": 0.0001, "num_turns": 1, **extra}


# ---------------------------------------------------------------- linha de comando

def test_comando_troca_as_instrucoes_e_tira_ferramentas_e_configuracoes():
    comando = montar_comando(pedido(esforco=Esforco.medio, modelo=SONNET))
    assert comando[:2] == ["claude", "-p"]
    par = {comando[i]: comando[i + 1] for i in range(2, len(comando) - 1) if comando[i].startswith("--")}
    assert par["--model"] == SONNET and par["--effort"] == "medium"
    assert par["--system-prompt"] == "INSTRUCOES FIXAS"
    assert par["--tools"] == "" and par["--setting-sources"] == ""
    assert json.loads(par["--settings"]) == {"disableAllHooks": True}
    assert json.loads(par["--json-schema"]) == esquema_comum(Fumaca)
    assert par["--output-format"] == "json"
    for chave in ("--strict-mcp-config", "--disable-slash-commands", "--no-session-persistence"):
        assert chave in comando
    assert not any("ENTRADA DO PEDIDO" in parte for parte in comando)  # a entrada vai pela entrada padrão


def test_ambiente_sem_credencial_da_api(monkeypatch):
    monkeypatch.setenv("ANTHROPIC_API_KEY", "chave-de-mentira")
    monkeypatch.setenv("ANTHROPIC_AUTH_TOKEN", "token-de-mentira")
    monkeypatch.setenv("ANTHROPIC_BASE_URL", "https://exemplo.invalid")
    monkeypatch.setenv("CLAUDE_CODE_USE_BEDROCK", "1")
    ambiente = ambiente_limpo(500)
    assert not any(k.startswith("ANTHROPIC_") or k.startswith("CLAUDE_CODE_USE_") for k in ambiente)
    assert ambiente["CLAUDE_CODE_MAX_OUTPUT_TOKENS"] == "500"


# ---------------------------------------------------------------- tradução das saídas

def test_resposta_estruturada_vira_texto_json_e_uso():
    bruta = ler_saida(saida_ok(), pedido(), "claude-code teste")
    assert Fumaca.model_validate_json(bruta.texto)
    assert (bruta.tokens_entrada, bruta.tokens_saida, bruta.tokens_raciocinio) == (120, 30, 10)
    assert bruta.modelo_efetivo == HAIKU and bruta.id_requisicao == "sessao-1"
    assert bruta.parametros_efetivos["custo_cobrado"].startswith("nenhum")


def test_sem_campo_estruturado_usa_o_texto_final():
    bruta = ler_saida(saida_ok(structured_output=None, result=VALIDA), pedido(), "v")
    assert Fumaca.model_validate_json(bruta.texto)


@pytest.mark.parametrize("saida, categoria", [
    ({"is_error": True, "api_error_status": 429, "api_error": "usage_limit_reached",
      "result": "You've hit your 5-hour limit"}, Categoria.trocar),
    ({"is_error": True, "api_error_status": 400, "result": "schema inválido"}, Categoria.parar),
    ({"is_error": True, "api_error_status": 401, "result": "login"}, Categoria.trocar),
    ({"is_error": True, "api_error_status": 529, "result": "sobrecarga"}, Categoria.trocar),
    ({"is_error": True, "subtype": "error_during_execution", "result": "?"}, Categoria.trocar),
])
def test_erros_viram_a_categoria_certa(saida, categoria):
    with pytest.raises(ErroProvedor) as erro:
        ler_saida(saida, pedido(), "v")
    assert erro.value.categoria == categoria


def test_cota_esgotada_diz_que_e_a_cota():
    with pytest.raises(ErroProvedor, match="cota do plano esgotada"):
        ler_saida({"is_error": True, "api_error_status": 429, "result": "resets 7:20pm"}, pedido(), "v")


@pytest.mark.parametrize("stop, categoria", [("refusal", Categoria.recusa), ("max_tokens", Categoria.cortado)])
def test_recusa_e_corte_levam_o_uso(stop, categoria):
    with pytest.raises(ErroProvedor) as erro:
        ler_saida(saida_ok(stop_reason=stop), pedido(), "v")
    assert erro.value.categoria == categoria and erro.value.bruta.tokens_saida == 30


# ---------------------------------------------------------------- o processo, com um `claude` de mentira

def claude_de_mentira(tmp_path, monkeypatch, saida: dict) -> Path:
    """Troca o `claude` por um script que grava argumentos, pasta, ambiente e entrada."""
    registro = tmp_path / "registro.json"
    resposta = tmp_path / "resposta.json"
    resposta.write_text(json.dumps(saida), encoding="utf-8")
    script = tmp_path / "claude_falso.py"
    script.write_text(
        "import json, os, sys\n"
        "if '--version' in sys.argv:\n"
        "    print('0.0.0 (de mentira)'); sys.exit(0)\n"
        "dados = {'argv': sys.argv[1:], 'cwd': os.getcwd(), 'arquivos': os.listdir('.'),\n"
        "         'env': dict(os.environ), 'stdin': sys.stdin.read()}\n"
        f"json.dump(dados, open({str(registro)!r}, 'w'))\n"
        f"print(open({str(resposta)!r}).read())\n",
        encoding="utf-8")
    lancador = tmp_path / "claude"
    lancador.write_text(f"#!/bin/sh\nexec {sys.executable} {script} \"$@\"\n", encoding="utf-8")
    lancador.chmod(lancador.stat().st_mode | stat.S_IEXEC)
    monkeypatch.setattr(claude_code, "COMANDO", str(lancador))
    return registro


def test_processo_roda_em_pasta_vazia_sem_credencial_e_com_a_entrada(tmp_path, monkeypatch):
    monkeypatch.setenv("ANTHROPIC_API_KEY", "chave-de-mentira")
    registro = claude_de_mentira(tmp_path, monkeypatch, saida_ok())
    bruta = AdaptadorClaudeCode().gerar(pedido())
    visto = json.loads(registro.read_text())
    assert Fumaca.model_validate_json(bruta.texto)
    assert visto["stdin"] == "ENTRADA DO PEDIDO"
    assert visto["arquivos"] == []  # pasta vazia: nenhum arquivo de instrução por perto
    assert not Path(visto["cwd"]).resolve().is_relative_to(RAIZ)  # fora do projeto
    assert "ANTHROPIC_API_KEY" not in visto["env"]
    assert "chave-de-mentira" not in json.dumps(visto["env"])
    assert bruta.versao_api == "claude-code 0.0.0 (de mentira)"


def test_acha_o_claude_na_pasta_do_instalador_fora_do_path(tmp_path, monkeypatch):
    """No terminal do dono do projeto, ~/.local/bin não está no PATH: o programa procura lá também."""
    executavel = tmp_path / "claude"
    executavel.write_text("#!/bin/sh\n")
    executavel.chmod(0o755)
    monkeypatch.setenv("PATH", "")
    monkeypatch.setattr(claude_code, "PASTA_DO_INSTALADOR", tmp_path)
    assert claude_code.comando() == str(executavel)
    monkeypatch.setattr(claude_code, "PASTA_DO_INSTALADOR", tmp_path / "vazia")
    assert claude_code.comando() is None


def test_comando_ausente_vira_trocar(monkeypatch):
    monkeypatch.setattr(claude_code, "COMANDO", "/caminho/que/nao/existe/claude")
    with pytest.raises(ErroProvedor) as erro:
        AdaptadorClaudeCode().gerar(pedido())
    assert erro.value.categoria == Categoria.trocar


# ---------------------------------------------------------------- a porta com claude_code=True

class Eco:
    """Adaptador de mentira no lugar do claude_code: responde válido e anota o modelo."""

    nome = "eco"

    def __init__(self):
        self.modelos = []

    def gerar(self, p):
        from testes.test_ia import bruta
        self.modelos.append(p.modelo)
        return bruta(VALIDA)


def porta_claude_code(tmp_path, ambiente="dev") -> tuple[Porta, Eco]:
    catalogo, amb = brutos(ambiente)
    amb["caminhos"] = {"telemetria": str(tmp_path / "telemetria.jsonl"),
                       "orcamento": str(tmp_path / "orcamento.jsonl")}
    eco = Eco()
    porta = Porta(ambiente, adaptadores={"claude_code": eco},
                  configuracao=configuracao.montar(catalogo, amb), claude_code=True)
    return porta, eco


def test_porta_claude_code_usa_os_mesmos_modelos_e_marca(tmp_path):
    porta, eco = porta_claude_code(tmp_path)
    contexto = Contexto(conta="analise", chave="teste", estado="TESTE")
    for tarefa in ("entrada", "triagem", "juiz"):
        resposta = porta.gerar(tarefa, "s", "e", Fumaca, contexto)
        assert resposta.provedor == "claude_code" and resposta.origem == "claude_code"
        assert resposta.simulada  # fora da API: nunca entra em resultado
    assert eco.modelos == [HAIKU, SONNET, OPUS]
    assert all(p.provedor == "claude_code" for passos in porta.config.ambiente.rotas.values() for p in passos)
    assert [p.modelo for p in porta.config.rota("pesado")] == [SONNET]  # a rota fica igual (sem reserva, D2 revista)
    assert porta.config.ambiente.limites.chamadas_simultaneas == 3
    assert porta.config.ambiente.limites.analises_simultaneas == 3
    assert not (tmp_path / "telemetria.jsonl").exists()  # a telemetria da API fica limpa
    linhas = [json.loads(t) for t in (tmp_path / "telemetria_claude_code.jsonl").read_text().splitlines()]
    assert len(linhas) == 3 and all(l["origem"] == "claude_code" and l["simulado"] for l in linhas)
    assert linhas[0]["custo_usd"] > 0  # custo equivalente, pela tabela (não cobrado)


def test_porta_claude_code_nao_abre_em_prod():
    catalogo, amb = brutos("prod")
    catalogo["provedores"]["anthropic"]["liberado"] = True
    with pytest.raises(ConfiguracaoInvalida, match="só abre em dev e staging, não em prod"):
        Porta("prod", configuracao=configuracao.montar(catalogo, amb), claude_code=True)


def test_porta_claude_code_abre_em_staging_marcada_como_fora_da_api(tmp_path):
    # C27 revista: staging ensaia pelo Claude Code; a telemetria fica separada da API.
    catalogo, amb = brutos("staging")
    amb["caminhos"] = {"telemetria": str(tmp_path / "telemetria.jsonl"),
                       "orcamento": str(tmp_path / "orcamento.jsonl")}
    porta = Porta("staging", configuracao=configuracao.montar(catalogo, amb), claude_code=True)
    assert porta.simulada
    assert {p.provedor for passos in porta.config.ambiente.rotas.values() for p in passos} == {"claude_code"}
    assert porta.config.ambiente.caminhos.telemetria.endswith("telemetria_claude_code.jsonl")


def test_nao_da_para_pedir_simulada_e_claude_code_juntos(tmp_path):
    catalogo, amb = brutos()
    with pytest.raises(ValueError):
        Porta("dev", configuracao=configuracao.montar(catalogo, amb), simulada=True, claude_code=True)
