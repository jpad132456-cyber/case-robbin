# Como rodar

## Requisitos
- [uv](https://docs.astral.sh/uv/), que instala o Python 3.12 do projeto.
- Para as análises com IA: o login da Anthropic (`ant auth login`) ou uma chave em `.env`.
- Para preparar um ambiente: uma conta no Databricks, com o login do navegador (`databricks auth login --profile case-robbin`).
- A base, em CSV, numa pasta dentro de `dados/` indicada em `caminhos.base` da configuração do ambiente. Ela não vem neste repositório. O que ela precisa ter está em [`docs/o_que_a_base_precisa_ter.md`](docs/o_que_a_base_precisa_ter.md).

## Instalar e testar
```bash
uv sync
```
```bash
uv run pytest
```
Os testes não chamam IA nem a rede. Sem a base, os testes que dependem dela são pulados. Os testes de contrato do adaptador fazem chamadas reais, que custam centavos, e só rodam quando pedidos:
```bash
uv run --env-file .env pytest -m provedor
```

## Começar com a base já preparada, sem IA
A base do case fica num repositório à parte, `case-robbin-base-de-dados`, com os dados fictícios como chegaram, o de-para aprovado do conjunto de desenvolvimento, a consulta das séries públicas usada e a cópia local do ouro. Copie as pastas `dados/` e `lakehouse/` de lá para a raiz deste projeto:
```bash
cp -R ../case-robbin-base-de-dados/dados ../case-robbin-base-de-dados/lakehouse .
```
Com isso, o passo 1 abaixo (o de-para, com IA) já está feito para `dev` e `staging`, e as análises leem a cópia do ouro sem precisar do Databricks. Para subir a base a um Databricks próprio, sem IA, siga os passos 2 e 3 de "Os passos, na ordem", **sem** rodar `python -m carga.series`: ele busca as séries de novo, e o resultado deixa de ser igual ao original. O README da base traz o passo a passo.

## Credenciais
Nenhuma credencial fica no código nem no git. A API da Anthropic entra pelo login `ant auth login` ou por `ANTHROPIC_API_KEY` num `.env` (fora do git), passado com `uv run --env-file .env ...`. O Databricks entra pelo login do navegador.

## Os passos, na ordem
1. **O de-para da base (porta B), uma vez por versão da base.** A IA propõe como cada coluna vira um campo do formato interno, outra IA revisa, e o Python aplica e confere. As dúvidas vão ao dono dos dados no terminal. Se o de-para aprovado já veio com a base (`lakehouse/<ambiente>/de_para_<impressão>.json`), pule este passo.
   ```bash
   uv run python -m preenchimento staging
   ```
2. **A primeira carga do ambiente no Databricks, sem IA.** Sobe a base e a prata, roda a pipeline, confere e baixa o ouro para `lakehouse/<ambiente>/`. Antes, uma vez: o login (`databricks auth login --profile case-robbin`), o catálogo do ambiente criado no editor de SQL (`CREATE CATALOG IF NOT EXISTS staging`; na Free Edition, a API não cria catálogo) e as séries públicas em `lakehouse/series_publicas/` (`uv run python -m carga.series`, ou a consulta que veio com a base).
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
4. **O relatório da avaliação, sem IA.**
   ```bash
   uv run python -m avaliacao.relatorio staging --origem api --juntar-com claude_code --saida docs/resultados.md
   ```

Outros comandos:
- `uv run python -m motor.medicao staging`: os pedidos decididos só com regras, sem IA (o modo de medição da D25; nunca decide pedido real).
- `uv run python -m fluxo.revisao staging --origem api`: as análises marcadas para revisão, com o motivo (D28).
- `uv run python -m avaliacao.benchmark staging`: a sugestão dos casos-chave do benchmark, sem IA (D18).
- `uv run python -m preenchimento.entrada staging PED0018425`: só a leitura da conversa de um pedido (porta A).
- `uv run python -m ia.fumaca dev`: um teste de fumaça da porta de IA, com uma chamada.
- `uv run python -m motor.contrato`: gera os documentos do formato interno a partir de `semantica/contrato.yml`.
- `uv run python -m avaliacao.indicadores_dados staging`: o relatório de qualidade da base, a partir da cópia local.
- `uv run python -m fluxo.comparar staging`: a última rodada pela API ao lado da última pelo Claude Code, pedido a pedido.
- `uv run python -m preenchimento.registro`: os trechos de código da IA aceitos na preparação, para conferir.

## O que está ligado e desligado hoje, e como mudar

Cada ambiente tem a sua configuração em `config/<ambiente>.yml` (`dev`, `staging`, `prod`). O catálogo dos provedores fica em `ia/config.yml`. Mudar uma chave é mudar uma linha; a configuração é conferida ao abrir, e um erro de formato para o programa.

| O quê | Chave e arquivo | Hoje | Ao mudar |
|---|---|---|---|
| **Espera pela resposta do vendedor** | `limites.espera_pelo_vendedor_s`, em `config/<amb>.yml` | `0`: desligada nos três ambientes. As perguntas ao vendedor ficam na trilha, e a análise segue na hora como "sem resposta" | `14400` (4 horas, D3): a análise para em FALTA_DADO e espera a resposta; depois, continua com `analisar.py --retomar <execução>` |
| **Responder como vendedor no terminal** | opção `--responder`, em `analisar.py` e `preenchimento.entrada` | não usada | As perguntas aparecem no terminal, e a resposta entra na ficha como "declarado pelo vendedor", mesmo com a espera desligada |
| **Cascata de modelos** | `escada`, em `config/<amb>.yml` | `{}`: desligada. Os sinais da C13b chegam aos agentes como fatos, e nenhum sobe o modelo | Mapear um nível para uma rota de cima (por exemplo, `pesado: pesado_escada`, com essa rota em `rotas`): quando um sinal do Python bate, o nível roda por ela. Hoje os agentes nunca rodam no Opus (D2) |
| **Cache de prompt do provedor** | `cache_prompt`, em `config/<amb>.yml` | `false` | `true` guarda a parte fixa do prompt no provedor. Só depois de um teste com e sem cache que mostre que as decisões não mudam (C2b). Respostas nunca são guardadas (C2) |
| **Provedor sem teste real** | `exige_liberado`, em `config/<amb>.yml`; `liberado`, em `ia/config.yml` | `exige_liberado` é `true` só em prod; só a Anthropic tem `liberado: true` | Em prod, um provedor com `liberado: false` é recusado (C16) |
| **Onde abre cada provedor fora da API** | `abre_em`, em `ia/config.yml` | Simulado: só dev. Claude Code: dev e staging | Nunca em prod: a configuração recusa (C26, C27) |
| **Modelos e reservas** | `rotas` e `tarefas`, em `config/<amb>.yml` | Leve (entrada, limpeza, Comercial): Haiku, reserva Sonnet. Pesado (Triagem, Fraude, Risco, Decisor, comprovante): Sonnet, sem reserva. Juiz: Opus, reserva Sonnet. Preenchedor da base: Sonnet. Revisor da base: Opus. Revisor da conversa: Sonnet (D2, D26) | Trocar um modelo é mudar uma linha. Quem revisa tem de ser de outro modelo que quem escreveu (`autor_e_revisor`) |
| **Tetos de custo e chamadas** | `orcamento`, em `config/<amb>.yml` | Por análise: US$ 0,70 e 15 chamadas. Por rodada: US$ 56 e 1.200. Por preparação: US$ 3 e 10 (D3) | A análise que passa do teto vai ao analista; com o teto da rodada atingido, as que faltam esperam em AGUARDANDO_IA |
| **Limites de operação** | `limites`, em `config/<amb>.yml` | 10 chamadas ao provedor ao mesmo tempo, 5 análises ao mesmo tempo, 300 s por tentativa, 2 novas tentativas do SDK | Valem para todas as análises do programa, com trava (C4) |
| **Chamadas ao mesmo tempo pelo Claude Code** | `chamadas_simultaneas` do `claude_code`, em `ia/config.yml` | 3 (e, por isso, 3 análises por vez) | Mais chamadas gastam mais rápido a cota da assinatura |
| **A base do ambiente** | `caminhos.base`, em `config/<amb>.yml` | dev e staging: o conjunto de desenvolvimento; prod: vazio até a base de demonstração chegar (D8) | Outra pasta pede um de-para novo e uma preparação nova |
| **Colunas mostradas inteiras no perfil** | `perfil.mostrar_inteiras`, em `config/<amb>.yml` | Só descrições e códigos fiscais de produto | Nunca nome, documento, telefone, endereço ou texto livre de pessoa. Uma coluna que traz CPF ou CNPJ escrito faz a preparação parar |
| **Orientações do dono dos dados** | `orientacoes_da_base`, em `config/<amb>.yml` | As respostas às dúvidas da preparação desta base | Vão ao preenchedor e ao revisor da base como fato; a preparação grava aqui as respostas novas |

## As opções dos comandos

O provedor de IA é escolhido em cada comando:

| Opção | O que faz | Onde vale |
|---|---|---|
| (nenhuma) | A API da Anthropic | Todos os ambientes |
| `--claude-code` | Os mesmos modelos pelo Claude Code (`claude -p`), com a assinatura, sem cobrar a API; o custo gravado é o equivalente (C27) | dev e staging |
| `--simulada` | Um provedor simulado, sem IA, que devolve respostas vazias no formato pedido: só para conferir o encanamento (C26) | só dev |

| Comando | Opção | O que faz |
|---|---|---|
| `analisar.py <amb> <pedido>` | `--responder` | Responde no terminal como vendedor |
| | `--retomar <execução>` | Continua uma análise parada em AGUARDANDO_IA ou FALTA_DADO, pela mesma origem (C33) |
| `rodar.py <amb>` | `--pedido PED` | Só este pedido (pode repetir) |
| | `--verificacao` | Os 6 pedidos que conferem a fase 7 (só dev) |
| | `--benchmark` | Os casos-chave de `avaliacao/benchmark.yml` (D18) |
| | `--continuar` | Pula o pedido já gravado na versão atual e retoma o que parou em AGUARDANDO_IA |
| | `--estabilidade` | 3 execuções em 8 pedidos do benchmark e em 4 sorteados fora dele (D21); só com o ambiente inteiro gravado |
| | `--juntar-com <api\|claude_code>` | Conta também as execuções gravadas pela outra origem (com `--continuar` ou `--estabilidade`) |
| `preparar.py <amb>` | `--cota-apertada` | Segue mesmo com pouca folga na cota de tabelas do Databricks |
| `python -m preenchimento <amb>` | `--sem-opus` | Não chama o Opus, nem como reserva; sem revisor de outro modelo, a revisão espera |
| | `--opus-so-na-revisao` | O Opus só na revisão da base |
| | `--ate-o-pedaco N`, `--so-o-pedaco N` | Pede só uma parte dos pedaços do de-para (os prontos ficam salvos) |
| | `--revisar-so-o-pedaco N` | O revisor olha só as tabelas do pedaço N |
| | `--com-a-nota-da-revisao REGISTRO` | O pedaço pedido leva a nota da última revisão (pode repetir) |
| | `--respostas-por-arquivo PASTA` | As dúvidas vão para um arquivo em vez do terminal |
| `python -m preenchimento.entrada <amb> <pedido>` | `--responder`, `--sem-opus` | Como acima |
| `python -m motor.medicao <amb>` | `--pedido PED` | Só este pedido (pode repetir) |
| | `--com-autorizacao` | Nos casos de borda, conta os dados autorizados da base como chegados |
| `python -m avaliacao.relatorio <amb>` | `--origem <api\|claude_code\|simulado>` | De que origem ler as execuções |
| | `--juntar-com <api\|claude_code>` | Junta as execuções da outra origem (o simulado nunca) |
| | `--benchmark` | Só os casos-chave e os sorteados da estabilidade |
| | `--saida ARQ` | Grava o relatório neste arquivo |
| `python -m fluxo.revisao <amb>` | `--origem`, `--escolher` | Escolhe no terminal o que fazer com cada análise marcada; a escolha fica na trilha |
| `python -m avaliacao.benchmark <amb>` | `--gravar PED ...` | Grava os casos escolhidos em `avaliacao/benchmark.yml` |
| `pytest` | `-m provedor` | Os testes de contrato, com chamadas reais |
