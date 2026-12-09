# Robbinho: como rodar

O Robbinho faz a triagem de crédito, com agentes de IA, do lojista que a régua automática não aprova.

**📄 Comece por aqui: [Robbinho_guia_simplificado.pdf](Robbinho_guia_simplificado.pdf)**: o que ele faz, os mapas do programa, os resultados do ensaio e as limitações, em 15 páginas. Guia completo: [`docs/guia.md`](docs/guia.md).

## Requisitos
- [uv](https://docs.astral.sh/uv/): instala o Python 3.12 do projeto.
- **A base, em CSV**, numa pasta de `dados/` indicada em `caminhos.base` de `config/<ambiente>.yml`. Não vem neste repositório: a do case está em `case-robbin-base-de-dados` (abaixo). O que uma base precisa ter: [`docs/o_que_a_base_precisa_ter.md`](docs/o_que_a_base_precisa_ter.md).
- **IA** (análises e de-para): `ant auth login`, ou `ANTHROPIC_API_KEY` num `.env` passado com `uv run --env-file .env ...`.
- **Databricks** (só para preparar um ambiente): conta Free Edition e o login pelo navegador, `databricks auth login --profile case-robbin`.

Nenhuma credencial fica no código nem no git.

## Instalar e testar
```bash
uv sync
```
```bash
uv run pytest
```
Sem IA e sem rede. Sem a base, os testes que dependem dela são pulados. Os testes de contrato do adaptador fazem chamadas reais (centavos) e só rodam quando pedidos:
```bash
uv run --env-file .env pytest -m provedor
```

## Com a base do case, sem IA
O repositório `case-robbin-base-de-dados` traz os dados fictícios como chegaram, o de-para aprovado de `dev` e `staging`, a consulta das séries públicas usada e a cópia do ouro. Copie para a raiz deste projeto:
```bash
cp -R ../case-robbin-base-de-dados/dados ../case-robbin-base-de-dados/lakehouse .
```
O passo 1 abaixo fica feito, e as análises leem a cópia do ouro sem Databricks. Para subir a um Databricks próprio, siga os passos 2 e 3 sem rodar `carga.series`: ele busca as séries de novo, e o resultado deixa de ser igual ao original. Detalhes no README da base.

## Os passos, na ordem
1. **De-para da base (porta B), com IA, uma vez por versão da base.** Uma IA propõe como cada coluna vira um campo do formato interno, outra revisa, e o Python aplica e confere. As dúvidas vão ao dono dos dados no terminal. Pule se o de-para aprovado veio com a base (`lakehouse/<ambiente>/de_para_<impressão>.json`).
   ```bash
   uv run python -m preenchimento staging
   ```
2. **Carga no Databricks, sem IA.** Sobe a base e a prata, roda a pipeline, confere e baixa o ouro para `lakehouse/<ambiente>/`. Antes, uma vez: criar o catálogo no editor de SQL (`CREATE CATALOG IF NOT EXISTS staging`; na Free Edition a API não cria) e ter as séries em `lakehouse/series_publicas/` (`uv run python -m carga.series`, ou as que vieram com a base).
   ```bash
   uv run preparar.py staging
   ```
3. **Uma análise, ou uma rodada com vários pedidos ao mesmo tempo.**
   ```bash
   uv run analisar.py staging PED0018425
   ```
   ```bash
   uv run rodar.py staging --pedido PED0018425 --pedido PED0018431
   ```
4. **Relatório da avaliação, sem IA.**
   ```bash
   uv run python -m avaliacao.relatorio staging --origem api --juntar-com claude_code --saida docs/resultados.md
   ```

## Outros comandos
| Comando | O que faz | IA |
|---|---|---|
| `uv run python -m motor.medicao staging` | os pedidos decididos só com regras (D25; nunca decide pedido real) | não |
| `uv run python -m fluxo.revisao staging --origem api` | as análises marcadas para revisão, com o motivo (D28) | não |
| `uv run python -m avaliacao.benchmark staging` | a sugestão dos casos-chave do benchmark (D18) | não |
| `uv run python -m avaliacao.indicadores_dados staging` | o relatório de qualidade da base, da cópia local | não |
| `uv run python -m fluxo.comparar staging` | a última rodada pela API ao lado da última pelo Claude Code, pedido a pedido | não |
| `uv run python -m preenchimento.registro` | os trechos de código da IA aceitos na preparação, para conferir | não |
| `uv run python -m motor.contrato` | gera os documentos do formato interno a partir de `semantica/contrato.yml` | não |
| `uv run python -m preenchimento.entrada staging PED0018425` | só a leitura da conversa de um pedido (porta A) | sim |
| `uv run python -m ia.fumaca dev` | teste de fumaça da porta de IA, uma chamada | sim |

## Configuração: o que está ligado hoje
Cada ambiente tem `config/<ambiente>.yml` (`dev`, `staging`, `prod`); o catálogo dos provedores fica em `ia/config.yml`. Na tabela, a chave sem arquivo indicado fica em `config/<ambiente>.yml`. Mudar uma chave é mudar uma linha. A configuração é conferida ao abrir, e um erro de formato para o programa.

| O quê | Chave | Hoje | Ao mudar |
|---|---|---|---|
| **Espera pelo vendedor** | `limites.espera_pelo_vendedor_s` | `0` nos três ambientes: as perguntas ficam na trilha, e a análise segue como "sem resposta" | `14400` (4 h, D3): a análise para em FALTA_DADO e continua com `analisar.py --retomar <execução>` |
| **Responder como vendedor** | opção `--responder` (`analisar.py`, `preenchimento.entrada`) | não usada | as perguntas vêm ao terminal, e a resposta entra como "declarado pelo vendedor", mesmo com a espera desligada |
| **Cascata de modelos** | `escada` | `{}`, desligada: os sinais da C13b chegam aos agentes como fatos, e nenhum sobe o modelo | mapear um nível a uma rota de cima (ex.: `pesado: pesado_escada`, com a rota em `rotas`): com um sinal do Python, o nível roda por ela. Hoje os agentes nunca rodam no Opus (D2) |
| **Cache de prompt** | `cache_prompt` | `false` | `true` guarda no provedor a parte fixa do prompt; só depois de um teste com e sem cache mostrar que as decisões não mudam (C2b). Respostas nunca são guardadas (C2) |
| **Provedor sem teste real** | `exige_liberado`; `liberado` (`ia/config.yml`) | `exige_liberado` só em prod; só a Anthropic tem `liberado: true` | em prod, provedor com `liberado: false` é recusado (C16) |
| **Onde abre cada provedor fora da API** | `abre_em` (`ia/config.yml`) | simulado: só dev; Claude Code: dev e staging | nunca em prod: a configuração recusa (C26, C27) |
| **Modelos e reservas** | `rotas`, `tarefas` | leve (entrada, limpeza, Comercial): Haiku, reserva Sonnet. Pesado (Triagem, Fraude, Risco, Decisor, comprovante): Sonnet, sem reserva. Juiz: Opus, reserva Sonnet. Preenchedor da base: Sonnet. Revisor da base: Opus. Revisor da conversa: Sonnet (D2, D26) | uma linha por modelo; quem revisa tem de ser de outro modelo que quem escreveu (`autor_e_revisor`) |
| **Tetos de custo e chamadas** | `orcamento` | por análise, US$ 0,70 e 15 chamadas; por rodada, US$ 56 e 1.200; por preparação, US$ 3 e 10 (D3) | a análise que passa do teto vai ao analista; atingido o teto da rodada, as que faltam esperam em AGUARDANDO_IA |
| **Limites de operação** | `limites` | 10 chamadas ao provedor e 5 análises ao mesmo tempo; 300 s por tentativa; 2 novas tentativas do SDK | valem para todo o programa, com trava (C4) |
| **Chamadas simultâneas pelo Claude Code** | `chamadas_simultaneas` do `claude_code` (`ia/config.yml`) | 3 (logo, 3 análises por vez) | mais chamadas gastam mais rápido a cota da assinatura |
| **A base do ambiente** | `caminhos.base` | dev e staging: o conjunto de desenvolvimento; prod: vazio, o conjunto de demonstração fica fechado (D8) | outra pasta pede um de-para e uma preparação novos |
| **Colunas inteiras no perfil** | `perfil.mostrar_inteiras` | só descrições e códigos fiscais de produto | nunca nome, documento, telefone, endereço ou texto livre de pessoa; coluna com CPF ou CNPJ escrito faz a preparação parar |
| **Orientações do dono dos dados** | `orientacoes_da_base` | as respostas às dúvidas da preparação desta base | vão ao preenchedor e ao revisor da base como fato; a preparação grava aqui as novas |

## Opções dos comandos
O provedor de IA, em qualquer comando que use IA:

| Opção | O que faz | Onde vale |
|---|---|---|
| (nenhuma) | a API da Anthropic | todos os ambientes |
| `--claude-code` | os mesmos modelos pelo `claude -p`, com a assinatura, sem cobrar a API; grava o custo equivalente (C27) | dev e staging |
| `--simulada` | provedor simulado, sem IA, com respostas vazias no formato pedido: só para conferir o encanamento (C26) | só dev |

| Comando | Opção | O que faz |
|---|---|---|
| `analisar.py <amb> <pedido>` | `--responder` | responde no terminal como vendedor |
| | `--retomar <execução>` | continua uma análise parada em AGUARDANDO_IA ou FALTA_DADO, pela mesma origem (C33) |
| `rodar.py <amb>` | `--pedido PED` | só este pedido (repetível) |
| | `--verificacao` | os 6 pedidos que conferem a fase 7 (só dev) |
| | `--benchmark` | os casos-chave de `avaliacao/benchmark.yml` (D18) |
| | `--continuar` | pula o pedido já gravado na versão atual e retoma o parado em AGUARDANDO_IA |
| | `--estabilidade` | 3 execuções em 8 pedidos do benchmark e em 4 sorteados fora dele (D21); só com o ambiente inteiro gravado |
| | `--juntar-com <api\|claude_code>` | conta também as execuções da outra origem (com `--continuar` ou `--estabilidade`) |
| `preparar.py <amb>` | `--cota-apertada` | segue mesmo com pouca folga na cota de tabelas do Databricks |
| `python -m preenchimento <amb>` | `--sem-opus` | não chama o Opus, nem como reserva; sem revisor de outro modelo, a revisão espera |
| | `--opus-so-na-revisao` | o Opus só na revisão da base |
| | `--ate-o-pedaco N`, `--so-o-pedaco N` | só uma parte dos pedaços do de-para (os prontos ficam salvos) |
| | `--revisar-so-o-pedaco N` | o revisor olha só as tabelas do pedaço N |
| | `--com-a-nota-da-revisao REGISTRO` | o pedaço leva a nota da última revisão (repetível) |
| | `--respostas-por-arquivo PASTA` | as dúvidas vão para um arquivo, não para o terminal |
| `python -m preenchimento.entrada <amb> <pedido>` | `--responder`, `--sem-opus` | como acima |
| `python -m motor.medicao <amb>` | `--pedido PED` | só este pedido (repetível) |
| | `--com-autorizacao` | nos casos de borda, conta os dados autorizados da base como chegados |
| `python -m avaliacao.relatorio <amb>` | `--origem <api\|claude_code\|simulado>` | de que origem ler as execuções |
| | `--juntar-com <api\|claude_code>` | junta as execuções da outra origem (o simulado nunca) |
| | `--benchmark` | só os casos-chave e os sorteados da estabilidade |
| | `--saida ARQ` | grava o relatório neste arquivo |
| `python -m fluxo.revisao <amb>` | `--origem`, `--escolher` | escolhe no terminal o que fazer com cada análise marcada; a escolha fica na trilha |
| `python -m avaliacao.benchmark <amb>` | `--gravar PED ...` | grava os casos escolhidos em `avaliacao/benchmark.yml` |
| `pytest` | `-m provedor` | os testes de contrato, com chamadas reais |
