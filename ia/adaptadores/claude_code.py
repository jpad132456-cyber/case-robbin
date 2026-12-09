"""Adaptador do Claude Code: o modelo responde pela assinatura, não pela API.

Serve para desenvolver o fluxo sem gastar créditos da API: cada chamada vira
um `claude -p` (o modo sem tela do Claude Code), com o login do plano do dono
do projeto. A API fica para a demonstração e para provar o funcionamento.

Para o pedido ficar o mais parecido possível com o da API:
- `--system-prompt`: o modelo recebe as nossas instruções no lugar das do
  Claude Code;
- `--tools ""`: nenhuma ferramenta (não lê arquivo, não roda comando);
- roda numa pasta vazia e temporária, com `--setting-sources ""`, sem MCP,
  sem comandos e sem hooks: não lê os arquivos de instrução do repositório
  (que falam da política), as configurações nem a memória do projeto;
- `--model` e `--effort`: o modelo e o esforço da rota;
- `--json-schema`: a resposta no formato do esquema (o pydantic confere de novo);
- o máximo de tokens vai pela variável CLAUDE_CODE_MAX_OUTPUT_TOKENS;
- a entrada vai pela entrada padrão, nunca pela linha de comando.

Trava de custo: toda variável ANTHROPIC_* sai do ambiente do processo. Com a
chave da API presente, o Claude Code usaria a API e cobraria por ela.

Limites:
- em dev e staging (C27 revista), nunca em prod, nunca liberado; a resposta
  sai marcada como fora da API, e o relatório diz quantas execuções vieram
  daqui (C27 revista na fase 8);
- o custo gravado é o equivalente na API, calculado pela tabela; não é cobrado;
- a cota do plano é dividida com o uso do Claude Code pelo dono do projeto.
  Cota esgotada vira "trocar": sem outro modelo, a análise espera em
  AGUARDANDO_IA (D25) e continua quando a cota volta;
- não é igual à API em tudo: o Claude Code pode somar algumas linhas próprias
  ao pedido, e o formato é garantido de outro jeito. Serve para ajustar o
  fluxo; para medir o resultado, vale só a API.
"""

import json
import os
import shutil
import subprocess
import tempfile
from pathlib import Path

from ia.tipos import NAO_INFORMADO, Adaptador, Categoria, ErroProvedor, Pedido, RespostaBruta

COMANDO = "claude"
# Onde o instalador do Claude Code põe o comando; nem todo terminal tem essa pasta no PATH.
PASTA_DO_INSTALADOR = Path.home() / ".local" / "bin"


def comando() -> str | None:
    """O caminho do `claude`: no PATH ou na pasta do instalador. None se não achar."""
    if os.sep in COMANDO:  # um caminho dado por inteiro (os testes usam)
        return COMANDO if Path(COMANDO).exists() else None
    return shutil.which(COMANDO) or shutil.which(COMANDO, path=str(PASTA_DO_INSTALADOR))

ESFORCO = {
    "baixo": "low",
    "medio": "medium",
    "alto": "high",
    "muito_alto": "xhigh",
    "maximo": "max",
}

# Desliga hooks de plugins e da configuração do usuário dentro da chamada.
CONFIGURACAO_LIMPA = json.dumps({"disableAllHooks": True})


def montar_comando(pedido: Pedido) -> list[str]:
    """A linha de comando do `claude -p` para um pedido (a entrada vai pela entrada padrão)."""
    return [
        COMANDO, "-p",
        "--model", pedido.modelo,
        "--effort", ESFORCO[pedido.esforco.value],
        "--system-prompt", pedido.sistema,
        "--tools", "",
        "--setting-sources", "",
        "--settings", CONFIGURACAO_LIMPA,
        "--strict-mcp-config",
        "--disable-slash-commands",
        "--no-session-persistence",
        "--output-format", "json",
        "--json-schema", json.dumps(pedido.esquema, ensure_ascii=False),
    ]


def ambiente_limpo(max_tokens: int) -> dict:
    """O ambiente do processo sem nenhuma credencial ou endereço da API (trava de custo)."""
    ambiente = {k: v for k, v in os.environ.items()
                if not k.startswith("ANTHROPIC_") and not k.startswith("CLAUDE_CODE_USE_")}
    ambiente["CLAUDE_CODE_MAX_OUTPUT_TOKENS"] = str(max_tokens)
    return ambiente


def texto_da_resposta(saida: dict) -> str:
    """O JSON da resposta: o campo estruturado, se vier; senão, o texto final."""
    estruturada = saida.get("structured_output")
    if estruturada is not None:
        return json.dumps(estruturada, ensure_ascii=False)
    return saida.get("result") or ""


def modelo_efetivo(saida: dict, pedido: Pedido) -> str:
    usados = list((saida.get("modelUsage") or {}).keys())
    return ", ".join(usados) if usados else pedido.modelo


def traduzir_erro(saida: dict) -> ErroProvedor:
    """Erro devolvido pelo Claude Code → categoria comum da porta."""
    id_requisicao = saida.get("session_id") or NAO_INFORMADO
    status = saida.get("api_error_status")
    tipo = saida.get("api_error") or saida.get("api_error_type") or saida.get("subtype") or "erro"
    texto = str(saida.get("result") or "").strip()
    if status == 429 or tipo == "usage_limit_reached":
        return ErroProvedor(Categoria.trocar, f"cota do plano esgotada ({texto or tipo})",
                            id_requisicao=id_requisicao)
    if status == 400:
        return ErroProvedor(Categoria.parar, f"pedido inválido (400): {texto or tipo}",
                            id_requisicao=id_requisicao)
    if status in (401, 403):
        return ErroProvedor(Categoria.trocar, "sem login no Claude Code: rode `claude` e entre",
                            id_requisicao=id_requisicao)
    if status is not None:
        return ErroProvedor(Categoria.trocar, f"erro {status}: {texto or tipo}", id_requisicao=id_requisicao)
    return ErroProvedor(Categoria.trocar, f"o Claude Code não respondeu ({tipo}): {texto[:200]}",
                        id_requisicao=id_requisicao)


def ler_saida(saida: dict, pedido: Pedido, versao: str) -> RespostaBruta:
    """Traduz o JSON do `claude -p` para a resposta bruta da porta (ou lança ErroProvedor)."""
    if saida.get("is_error"):
        raise traduzir_erro(saida)
    uso = saida.get("usage") or {}
    detalhes = uso.get("output_tokens_details") or {}
    stop_reason = saida.get("stop_reason") or NAO_INFORMADO
    bruta = RespostaBruta(
        texto=texto_da_resposta(saida),
        modelo_efetivo=modelo_efetivo(saida, pedido),
        stop_reason=stop_reason,
        id_requisicao=saida.get("session_id") or NAO_INFORMADO,
        versao_api=versao,
        tokens_entrada=int(uso.get("input_tokens") or 0),
        tokens_saida=int(uso.get("output_tokens") or 0),
        tokens_raciocinio=detalhes.get("thinking_tokens", NAO_INFORMADO),
        tokens_cache_leitura=int(uso.get("cache_read_input_tokens") or 0),
        tokens_cache_escrita=int(uso.get("cache_creation_input_tokens") or 0),
        tentativas_sdk_usadas=NAO_INFORMADO,
        parametros_enviados={"modelo": pedido.modelo, "esforco": ESFORCO[pedido.esforco.value],
                              "max_tokens": pedido.max_tokens, "via": "claude -p"},
        parametros_efetivos={"temperatura": "não enviada (C8)", "ferramentas": "nenhuma",
                             "custo_cobrado": "nenhum: assinatura do plano, não a API",
                             "custo_equivalente_claude_code": saida.get("total_cost_usd", NAO_INFORMADO),
                             "turnos": saida.get("num_turns", NAO_INFORMADO)},
    )
    if stop_reason == "refusal":
        bruta.recusa_categoria = (saida.get("stop_details") or {}).get("category") or NAO_INFORMADO
        raise ErroProvedor(Categoria.recusa, "o modelo se recusou a responder", bruta=bruta,
                           id_requisicao=bruta.id_requisicao)
    if stop_reason == "max_tokens":
        raise ErroProvedor(Categoria.cortado, "a resposta passou do máximo de tokens", bruta=bruta,
                           id_requisicao=bruta.id_requisicao)
    return bruta


class AdaptadorClaudeCode(Adaptador):
    nome = "claude_code"

    def __init__(self):
        self._versao = None

    def versao(self) -> str:
        if self._versao is None:
            try:
                feito = subprocess.run([comando() or COMANDO, "--version"], capture_output=True, text=True, timeout=30,
                                       env=ambiente_limpo(1))
                self._versao = f"claude-code {feito.stdout.strip() or NAO_INFORMADO}"
            except (OSError, subprocess.SubprocessError):
                self._versao = NAO_INFORMADO
        return self._versao

    def gerar(self, pedido: Pedido) -> RespostaBruta:
        with tempfile.TemporaryDirectory(prefix="porta_claude_code_") as pasta_vazia:
            linha = montar_comando(pedido)
            linha[0] = comando() or COMANDO
            try:
                feito = subprocess.run(
                    linha, input=pedido.entrada, capture_output=True, text=True,
                    timeout=pedido.tempo_maximo_s, cwd=pasta_vazia, env=ambiente_limpo(pedido.max_tokens))
            except FileNotFoundError:
                raise ErroProvedor(Categoria.trocar, "o comando `claude` não foi encontrado")
            except subprocess.TimeoutExpired:
                raise ErroProvedor(Categoria.trocar, "tempo esgotado")
        try:
            saida = json.loads(feito.stdout)
        except json.JSONDecodeError:
            erro = (feito.stderr or feito.stdout or "").strip()[:300]
            raise ErroProvedor(Categoria.trocar, f"saída do Claude Code ilegível: {erro}")
        return ler_saida(saida, pedido, self.versao())

    def conferir_temperatura(self, modelo: str) -> str:
        return "não se aplica: o Claude Code não envia temperatura"
