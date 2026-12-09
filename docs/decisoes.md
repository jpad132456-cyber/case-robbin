# Registro de decisões

Cada decisão de desenho do projeto e o motivo dela. Serve para justificar o jeito que o projeto está e para revisitar uma escolha sem perder o contexto. O plano (`docs/plano.md`) reflete só as decisões tomadas. Os códigos (C1, D8 etc.) são usados como referência no plano.

## Índice

As decisões aparecem abaixo na ordem em que foram registradas, agrupadas por assunto; este índice as lista pela ordem do código. Cada revisão fica dentro da própria decisão, num item "Revista…", que diz o que mudou; a coluna "Revista" diz onde procurar. As pendentes (C11, D1, D6) estão no fim do arquivo.

**Arquitetura e técnica (C)**

| Código | Decisão | Tomada em | Revista |
|---|---|---|---|
| C1 | O juiz aponta, não reescreve | 2026-12-06 | — |
| C2 | Sem cache de respostas | 2026-12-06 | — |
| C2b | Cache de prompt do provedor | 2026-12-06 | — |
| C3 | Sem RAG, banco vetorial ou memória em banco NoSQL, por enquanto | 2026-12-06 | — |
| C4 | Contador compartilhado na memória do programa | 2026-12-06 | — |
| C5 | Síncrono por dentro, simultâneo entre análises | 2026-12-06 | — |
| C6 | Troca de provedor só por erro | 2026-12-06 | — |
| C7 | Python puro, sem framework de workflow | 2026-12-06 | — |
| C8 | Temperatura não é enviada | 2026-12-06 | — |
| C9 | Três ambientes, com zona de pouso | 2026-12-06 | — |
| C10 | Databricks de verdade | 2026-12-06 | — |
| C12 | "Treinar agentes" é melhorar por exemplos e pela camada semântica | 2026-12-06 | — |
| C13 | Cascata de modelos por sinal do Python | 2026-12-06 | em 2026-12-08 |
| C13b | Sinais da escada | 2026-12-07 | nas D16i, D16k, D16o e D16r; em 2026-12-08 (depois do perfil) |
| C14 | O comitê simulado é declarado | 2026-12-06 | — |
| C15 | Um programa único com fronteiras claras | 2026-12-06 | — |
| C16 | Independência de provedor com um só provedor disponível | 2026-12-06 | — |
| C17 | Análise que precisa de dado pausa e retoma | 2026-12-06 | em 2026-12-07 |
| C18 | A preparação dos dados só roda com base nova; as contas, a cada pedido | 2026-12-06 | — |
| C19 | Conta Free Edition | 2026-12-06 | na fase 5, parte 2 (2026-12-08) |
| C20 | No Databricks, só os dados | 2026-12-06 | — |
| C21 | Camada semântica em arquivos do projeto | 2026-12-06 | — |
| C22 | Pipeline declarativa do Lakeflow, em SQL | 2026-12-06 | na C28; na fase 5, parte 2 (2026-12-08) |
| C23 | Ferramentas, dependências e login | 2026-12-06 | na D5; na fase 3 (2026-12-07); na fase 5 (2026-12-08) |
| C24 | Cópia local do ouro | 2026-12-06 | — |
| C25 | A cada pedido, conferir a base e atualizar só o que a análise lê | 2026-12-06 | na D26 |
| C26 | Provedor simulado para o desenvolvimento | 2026-12-07 | — |
| C27 | Claude Code como provedor de desenvolvimento | 2026-12-07 | em 2026-12-07 (fase 4); em 2026-12-08 (fase 5, parte 2); em 2026-12-08 (fase 8); em 2026-12-08 (fase 8, as duas origens juntas) |
| C28 | O de-para roda no Python; a prata sobe pronta | 2026-12-08 | na fase 5, parte 2 (2026-12-08) |
| C29 | Os números da política num arquivo próprio | 2026-12-08 | — |
| C30 | Regras duras antes da leitura da conversa | 2026-12-08 | — |
| C31 | O parecer é montado pelo Python | 2026-12-08 | — |
| C32 | O Python confere o texto da IA e chama de novo uma vez | 2026-12-08 | — |
| C33 | A análise retoma pela mesma origem | 2026-12-08 | — |

**Negócio, política e dados (D)**

| Código | Decisão | Tomada em | Revista |
|---|---|---|---|
| D2 | Modelo em cada nível de tarefa e a lista de reserva | 2026-12-07 | na D26; em 2026-12-08 |
| D3 | Limites de operação | 2026-12-07 | na D26; na C27; em 2026-12-08 (depois do perfil); em 2026-12-07 (fase 4) |
| D4 | Cópia local do ouro em SQLite | 2026-12-07 | — |
| D5 | Semântica e configuração em YAML | 2026-12-07 | — |
| D8 | Dois conjuntos da base | 2026-12-06 | na D26; em 2026-12-08 (fase 8) |
| D9 | A base não traz desfecho | 2026-12-06 | — |
| D10 | Quem escreve no WhatsApp é o vendedor | 2026-12-06 | — |
| D11 | Setor: autopeças e pneus | 2026-12-06 | — |
| D12 | O fornecedor do lojista é a distribuidora | 2026-12-06 | — |
| D13 | Perguntas de negócio, primeira versão | 2026-12-06 | — |
| D13b | Perguntas de negócio expandidas para 28 | 2026-12-06 | — |
| D14 | Pares de confusão: as definições | 2026-12-06 | em 2026-12-08 (atraso, par 2) |
| D15 | Dado faltando: decidido métrica por métrica | 2026-12-06 | — |
| D15b | Dado faltando: as escolhas por grupo | 2026-12-07 | — |
| D16a | Política, parte 1: a estrutura da decisão | 2026-12-06 | — |
| D16b | Política, parte 2: os critérios da nota de partida | 2026-12-06 | na D16u; em 2026-12-08 |
| D16c | Política, parte 3: pontos e a saída da recusa | 2026-12-06 | — |
| D16d | Política, parte 4: escala e cortes de cada critério | 2026-12-06 | na D16m e na D16n; na D16u |
| D16e | Política, parte 5: o valor do crédito | 2026-12-06 | na D16h; na D29 |
| D16f | Política, parte 6: condições e prazo | 2026-12-06 | na D29 |
| D16g | Política, parte 7: regras duras e parâmetros | 2026-12-06 | na D22; em 2026-12-08 |
| D16h | Política, parte 8: giro por produto e margem do setor | 2026-12-07 | em 2026-12-08 (depois do perfil) |
| D16i | Política, parte 9: sinais de fraude do cadastro público (ideia 3) | 2026-12-07 | — |
| D16j | Política, parte 10: experiência verificada no setor (ideia 4) | 2026-12-07 | — |
| D16k | Política, parte 11: sinais da relação com a distribuidora (ideia 5) | 2026-12-07 | em 2026-12-08 |
| D16l | Política, parte 12: sinais do pagamento visto de perto (ideias 6 e 7) | 2026-12-07 | — |
| D16m | Política, parte 13: capacidade de pagar com autorização, nos casos de borda (ideias 8 e 9) | 2026-12-07 | — |
| D16n | Política, parte 14: crescimento depois de créditos anteriores (ideia 10) | 2026-12-07 | — |
| D16o | Política, parte 15: lojistas ligados (ideia 11) | 2026-12-07 | — |
| D16p | Política, parte 16: o histórico do vendedor (ideia 12) | 2026-12-07 | — |
| D16q | Política, parte 17: momento da economia, sem geografia (ideias 2 e 13) | 2026-12-07 | na D16u; na fase 5 (2026-12-08) |
| D16r | Política, parte 18: formas de conceder e sinais da conversa (ideias 14, 15 e 16) | 2026-12-07 | em 2026-12-08 (fase 7) |
| D16s | Política, parte 19: categorias de produto | 2026-12-07 | na D26 |
| D16t | Política, parte 20: tipos de lojista | 2026-12-07 | — |
| D16u | Política, parte 21: ajustes pedidos pelo contrato de dados | 2026-12-07 | — |
| D16v | Política, parte 22: o que o motor precisou decidir | 2026-12-08 | na D29 |
| D17 | Atributos que não podem pesar na decisão | 2026-12-07 | em 2026-12-08 (fase 7) |
| D18 | Sem gabarito; a medição com IA é um benchmark de casos-chave | 2026-12-08 | em 2026-12-08 (fase 9: os resultados cobrem os 80 de staging) |
| D19 | Limites de alerta dos indicadores | 2026-12-08 | — |
| D20 | O erro de recusar não é medido | 2026-12-08 | — |
| D21 | Estabilidade e "o método funciona" | 2026-12-08 | em 2026-12-08 (fase 8: mais 4 sorteados fora do benchmark; a conta por execução, e os indicadores fora da versão) |
| D22 | Quanto o dado pode estar velho na hora de decidir, em produção | 2026-12-07 | — |
| D23 | Atraso com a Robbin: em aberto, recusa automática; no passado, conta na análise | 2026-12-06 | — |
| D24 | Avaliação: o que a demonstração mede e o que fica desenhado para produção | 2026-12-06 | em 2026-12-08 (fase 8) |
| D25 | Sem IA, o pedido espera | 2026-12-06 | na D26 |
| D26 | A base chega no padrão de quem a fez: camada de preenchimento com revisor | 2026-12-07 | em 2026-12-07 (fase 4); em 2026-12-08 (fase 4); em 2026-12-08 (fase 5, staging) |
| D27 | Bandeiras: a IA muda a decisão só pelo que a nota não viu | 2026-12-08 | — |
| D28 | Quando uma análise vai à revisão | 2026-12-08 | — |
| D29 | Parcelas casadas com o giro | 2026-12-08 | — |

## Tomadas

### C1. O juiz aponta, não reescreve (2026-12-06)
- **Decisão:** o juiz aponta o que está ruim no parecer e o que sugere mudar; não muda nada sozinho. Quem decide o que fazer é o dono da política, e a escolha fica gravada na trilha.
- **Motivo:** em crédito, quem decide tem de ser rastreável. Uma IA reescrevendo até agradar outra IA tira a decisão de quem responde pela política, e um laço até o juiz aprovar não tem custo nem fim previsíveis.
- **Consequências:** uma chamada a mais por análise; uma lista de revisão; um indicador novo (taxa de intervenção humana).

### C2. Sem cache de respostas (2026-12-06)
- **Decisão:** nenhuma resposta é reaproveitada. Cada pedido, de cada lojista, roda o fluxo inteiro.
- **Motivo:** são operações exatas, que devem sempre passar pelos critérios mais exatos e pelo fluxo completo. Dois pedidos parecidos não são o mesmo pedido.
- **Consequências:** cada execução custa tokens; a redação do parecer pode variar entre execuções; a estabilidade da categoria da decisão passa a ser medida; nada é sobrescrito (uma saída por execução). Complemento: C18.

### C2b. Cache de prompt do provedor (2026-12-06)
- **Decisão:** ligado só para a parte fixa do pedido (instruções, glossário, formato), e só se não influenciar em nada a qualidade nem as decisões. A ficha do lojista nunca entra nele.
- **Motivo:** o provedor guarda o processamento da parte fixa por alguns minutos e cobra menos para lê-la de novo, sem guardar respostas. Reduz custo e tempo sem tocar na decisão, desde que isso seja provado.
- **Como se garante:** a documentação da Anthropic diz que a resposta é idêntica à que viria sem cache. Mesmo assim, antes de ligar em homologação e produção, o conjunto de desenvolvimento roda com e sem cache e as categorias de decisão são comparadas. Diferença acima da variação normal: desligado.

### C3. Sem RAG, banco vetorial ou memória em banco NoSQL, por enquanto (2026-12-06)
- **Decisão:** cada agente recebe só os termos e números de que precisa, por uma lista fixa.
- **Motivo:** não há documentos para buscar; o histórico é tabela, que o Python lê com exatidão.
- **Revisitar:** se entrarem documentos (contratos, política longa, notas de analistas). Plano, seção 12.8.

### C4. Contador compartilhado na memória do programa (2026-12-06)
- **Decisão:** orçamento e limites compartilhados entre análises ficam na memória do programa, com trava.
- **Motivo:** é um programa só, num computador só; a memória com trava é o mais simples que resolve. SQLite ou Redis só se pagam com vários processos ou várias máquinas.
- **Longo prazo:** Redis, quando a escala pedir (plano, seção 12.5).

### C5. Síncrono por dentro, simultâneo entre análises (2026-12-06)
- **Decisão:** dentro de uma análise, cada passo espera o anterior. Se chegam 10 solicitações, 10 análises rodam ao mesmo tempo, cada uma com o seu orquestrador e os seus agentes. Agentes independentes de uma mesma análise também rodam juntos.
- **Motivo:** dentro de uma análise, cada passo depende do resultado do anterior; entre análises não há dependência, então rodar juntas reduz o tempo total e deixa o projeto pronto para escalar.
- **Fora por enquanto:** lote, filas entre várias máquinas, streaming (plano, seção 12).
- **Consequências:** limites de análises e de chamadas simultâneas na configuração; travas em tudo o que é compartilhado (orçamento, telemetria). Ver C4, C17 e C18.

### C6. Troca de provedor só por erro (2026-12-06)
- **Decisão:** a análise troca de provedor de IA só quando o atual falha. Hoje só há acesso à Anthropic, então só esse adaptador é construído, mas somar um provedor exige só um arquivo novo e uma linha de configuração.
- **Motivo:** trocar sem erro mudaria o comportamento sem razão e dificultaria comparar resultados.
- **Para depois:** circuit breaker (plano, seção 12.2) e segundo provedor (seção 12.1).

### C7. Python puro, sem framework de workflow (2026-12-06)
- **Decisão:** o fluxo da análise é escrito em Python puro. A simultaneidade usa threads da biblioteca padrão (`concurrent.futures`), sem dependência nova.
- **Motivo:** o fluxo é pequeno e precisa ser legível linha a linha; frameworks trazem dependências e, em vários casos, ligação com um provedor.

### C17. Análise que precisa de dado pausa e retoma (2026-12-06)
- **Decisão:** a análise para em FALTA_DADO, grava as perguntas e continua de onde parou quando a resposta chega; as outras análises não esperam.
- **Motivo:** uma resposta demorada não pode travar as outras análises, e nada do que já foi feito se perde.
- **Prazo:** 4 horas; depois, a decisão é "pedir dado" (D3).
- **Revista em 2026-12-07:** o prazo está desligado (0) por enquanto, e o "sem resposta" acontece na hora (D3 revista).

### C16. Independência de provedor com um só provedor disponível (2026-12-06)
- **Decisão:** a prova real com outro provedor espera haver conta nele. Até lá, tudo fica pronto para chegar o mais perto possível da garantia: testes de contrato que todo adaptador precisa passar (plano, seção 5.10), marca `liberado` por provedor (produção recusa provedor não liberado) e um processo de liberação (seção 12.1).
- **Motivo:** um adaptador que simula uma IA só prova que o código conversa com o simulador; um modelo aberto no computador traria pacotes e hardware novos e um comportamento diferente do de um provedor real. O que se pode provar hoje é que o núcleo não depende, no código, de um provedor.
- **Limitação:** nada testado hoje prova que outro provedor funciona. A prova real é obrigatória antes de qualquer cliente real.

### C18. A preparação dos dados só roda com base nova; as contas, a cada pedido (2026-12-06)
- **Decisão:** a preparação (bronze → ouro) roda de novo só quando a base muda. A base e o ouro guardam só dados, nunca contas: métricas, indicadores e interpretação são calculados na hora de cada pedido.
- **Motivo:** refazer a preparação a cada pedido gastaria tempo e cota sem mudar nada, porque a base é a mesma. Já o significado dos dados depende de quando, onde e como o pedido foi feito, então não pode ser calculado de antemão.
- **Como funciona:** a cada pedido, a impressão digital do arquivo em `dados/` é comparada com a da última preparação; se mudou, a preparação roda antes da análise. Cada saída grava qual versão da base usou. Detalhe no plano, seção 5.11.
- **Diferença em relação ao desenho típico:** no Databricks, o ouro costuma trazer números prontos; aqui não.
- **Atualização por pedido:** a conferência é feita a cada pedido, e só as linhas que aquela análise lê são atualizadas (C25).
- **Detalhe do ouro (fase 5, parte 2, 2026-12-08):** cada tabela do ouro ganha a coluna `lojista_id`, achada pelas chaves do contrato: a tabela que já tem o lojista fica como está; as outras o recebem da tabela a que se ligam (a devolução pela compra; produtos do pedido, conversa, bureau, limites e dados autorizados pelo pedido; parcelas pelo crédito; empresas dos sócios pelo sócio). Entre duas ligações, vale a que aponta para uma chave única, porque um pedido é de um lojista só. A mesma pessoa pode ser sócia de dois lojistas: a linha aparece uma vez para cada um. As declarações anteriores do vendedor não são de um lojista e ficam sem a coluna. Motivo: a análise lê o histórico de um lojista com uma consulta por tabela, sem refazer as ligações a cada pedido. É só organização; nenhuma conta entra no ouro.

### C10. Databricks de verdade (2026-12-06)
- **Decisão:** os dados passam pelo Databricks de verdade, e não por uma imitação em pastas no computador.
- **Motivo:** mostra a arquitetura medalhão, as expectativas de qualidade e os ambientes na ferramenta usada no mercado, com os limites reais dela.
- **Consequências:** as tabelas do medalhão são Delta, no Databricks. Conta, fronteira com o computador, ferramentas, camada semântica, pipeline e plano B estão nas decisões C19 a C24.

### C19. Conta Free Edition (2026-12-06)
- **Decisão:** a conta gratuita (Free Edition).
- **Motivo:** custo zero para um case, e os limites dela cabem num projeto em que a preparação só roda quando a base muda (C18).
- **Limites aceitos:** uso não comercial; só computação serverless; cota diária sem número publicado (quem passa dela fica sem computação até o dia seguinte); um armazém SQL do menor tamanho; uma pipeline ativa por tipo; até 5 tarefas de job ao mesmo tempo; sem suporte; conta parada por muito tempo pode ser apagada. O risco da cota é coberto pela C24.
- **Revista na fase 5, parte 2 (2026-12-08): a cota de tabelas.** Entra nos limites aceitos a cota do Unity Catalog: até 100 tabelas por esquema e 500 no total da conta, e cada tabela do Lakeflow (de streaming ou visão materializada) conta 2. O desenho foi ajustado para caber, com cerca de 125 vagas por ambiente e uns 375 nos três:
  - o bronze da base é uma tabela só, com um fluxo por arquivo (C28 revista); fluxo não conta na cota;
  - a quarentena da base é uma tabela só, com a tabela de origem e o motivo (C22 revista);
  - as visões intermediárias da prata são temporárias, que não contam;
  - a pipeline apaga sozinha as tabelas que saem do código (`pipelines.dropInactiveTables`), para que nenhuma tabela esquecida fique ocupando vaga.
  - **Limitação:** cada tabela nova do contrato ocupa 4 vagas por ambiente (prata e ouro). A cota deixa folga para umas 30 tabelas a mais em cada ambiente; acima disso, o plano B da C9 (esquemas num catálogo só) não ajuda, porque a cota total é da conta. Conferir com `databricks resource-quotas list-quotas`.
  - **Apagar não devolve tudo na hora** (visto em 2026-12-08, ao apagar as 47 tabelas do bronze antigo de dev): a tabela apagada fica 7 dias recuperável (`UNDROP`) e ocupa 1 vaga nesse tempo; só a tabela interna de apoio sai na hora (o esquema caiu de 101 para 54 = 3 vivas × 2 + 47 apagadas × 1 + 1). Trocar uma tabela do Lakeflow por outra (renomear, recriar, apagar o esquema) ocupa 3 vagas por uma semana. A contagem mostrada pela API é atualizada só de tempos em tempos (`last_refreshed_at`; no mesmo dia, ficou mais de 4 horas velha), então logo depois de criar ou apagar o número pode estar errado.
  - **Risco:** a cota estourada impede criar qualquer tabela nova no esquema ou na conta, e a pipeline para. Perto de uma entrega, isso pode obrigar a trocar de plataforma. As análises não param (leem a cópia local, C24), mas nenhuma base nova é preparada.
  - **Como o risco é contido:** antes de implantar, o `preparar.py` calcula as tabelas novas que a pipeline vai criar (pelo SQL dela), soma às vagas usadas (contadas pelo próprio programa: 2 por tabela viva do Lakeflow, 1 por tabela comum e 1 por apagada ainda na lixeira; na conta, vale a maior entre essa contagem e a da API) e para se depois da rodada sobrarem menos de 10 vagas num esquema ou 25 na conta. Mudança de nome de tabela e `DROP` passam por decisão do dono do projeto.
  - **Plano B, se a cota travar o projeto:** a decidir entre levar a preparação para o computador (as mesmas camadas, sem o Databricks) ou outra ferramenta. A cópia local (C24) já mantém as análises rodando enquanto isso.

### C20. No Databricks, só os dados (2026-12-06)
- **Decisão:** no Databricks ficam pouso, bronze, prata, ouro, quarentena e expectativas de qualidade. No computador ficam motor, IA, agentes, juiz, parecer, saídas e telemetria.
- **Motivo:** os números continuam saindo só do Python; as análises simultâneas continuam por threads (o Databricks gratuito roda no máximo 5 tarefas ao mesmo tempo); não depende de a Free Edition liberar a API de um provedor de IA.

### C23. Ferramentas, dependências e login (2026-12-06)
- **Decisão:** Databricks CLI, login pelo navegador (`databricks auth login`), Asset Bundles e um único pacote Python novo, o `databricks-sdk`.
- **Motivo:** CLI e Asset Bundles são as ferramentas oficiais para manter a pipeline e os ambientes como código, versionados. O login pelo navegador evita guardar token no projeto. Um pacote só reduz o que entra no projeto: o `databricks-sql-connector` traria `pandas`, `openpyxl`, `thrift`, `lz4` e outros, e não é necessário, porque a análise não consulta o Databricks a cada pedido (C24) e o próprio SDK baixa o ouro.
- **Segurança dos pacotes:** só pacote do publicador oficial, com o nome conferido letra a letra contra a documentação e o repositório oficial; versão fixada; impressão digital de cada arquivo gravada no `uv.lock`; lista de dependências revisada antes de instalar. O `databricks-sdk` foi conferido em 2026-12-06: repositório oficial `github.com/databricks/databricks-sdk-py`, versão 0.172.0 publicada no GitHub e no PyPI no mesmo minuto; dependências `requests`, `urllib3`, `certifi`, `google-auth`, `protobuf`. A CLI vem do repositório oficial `github.com/databricks/cli`. Nenhum dos dois tem atestado de origem no PyPI (a assinatura que prova de qual repositório o arquivo saiu), por isso a conferência é feita pelo nome, pelo repositório e pela impressão digital.
- **Revista na D5:** entra também o PyYAML, para ler a semântica e a configuração em YAML, com a mesma conferência.
- **Revista na fase 3 (2026-12-07):** entram o pacote `anthropic` 2.13.0 (repositório oficial `github.com/anthropics/anthropic-sdk-python`; dependências `anyio`, `docstring-parser`, `httpx2`, `httpcore2`, `h11`, `idna`, `jiter`, `opentelemetry-api`, `sniffio`, `truststore`) e a CLI `ant`, pelo Homebrew (`anthropics/tap/ant`). O programa entra pelo login do navegador (`ant auth login`) ou por uma chave guardada só em `.env`, fora do git e da publicação. O pacote foi instalado 1 hora antes de completar a quarentena de 14 dias, por uma exceção limitada à data dele; a exceção saiu do projeto assim que o prazo passou, e a versão ficou a mesma.
- **Revista na fase 5 (2026-12-08):** as versões instaladas.
  - **`databricks-sdk` 0.170.0**, publicado em 23/11. A 0.172.0 citada acima ainda não tinha 14 dias de publicada e não passava na quarentena. Vêm junto `certifi`, `cffi`, `charset-normalizer`, `cryptography`, `google-auth`, `pyasn1`, `pyasn1-modules`, `pycparser`, `protobuf`, `requests` e `urllib3`; o `idna` já estava no projeto. O `uv.lock` grava a impressão digital de cada um.
  - **CLI 1.30.0**, pelo tap oficial do Homebrew (`databricks/tap`, repositório `github.com/databricks/homebrew-tap`). A fórmula baixa o programa de `github.com/databricks/cli` e confere a impressão digital fixada nela. É a CLI nova, um programa só, e não o pacote Python antigo `databricks-cli`. A versão fica presa (`brew pin`) até ser trocada de propósito.
  - Com o login pelo navegador, o endereço do workspace e o token ficam só no computador (`~/.databrickscfg` e o cache da CLI). O projeto usa só o nome do perfil, `case-robbin`.

### C24. Cópia local do ouro (2026-12-06)
- **Decisão:** depois de cada preparação, o ouro é baixado para uma cópia local marcada com a impressão digital da base. As análises leem a cópia; o Databricks só é chamado quando chega base nova.
- **Motivo:** sem Databricks (cota estourada, falha, conta apagada), as análises continuam com a última cópia; base nova só entra quando ele volta. Ler o Databricks a cada pedido deixaria toda análise dependente dele; manter também uma pipeline local seria escrever tudo duas vezes.
- **Por que não é cache de respostas (C2):** nenhuma resposta é reaproveitada; é o mesmo dado, conferido pela impressão digital, e o ouro só muda quando a base muda (C18).
- **Exceção (C25):** se as linhas que a análise lê mudaram e o Databricks não responde, a análise espera e, passado o prazo, vai para o analista; não decide com dado sabidamente velho. Quando essas linhas não mudaram, a cópia local basta e o Databricks não é chamado.

### C21. Camada semântica em arquivos do projeto (2026-12-06)
- **Decisão:** o dicionário fica em `semantica/`; o Python calcula cada métrica pelo mesmo identificador (um teste confere nos dois sentidos); as descrições de tabelas e colunas no Databricks são copiadas da camada.
- **Motivo:** as metric views do Databricks calculariam números fora do Python, antes de cada pedido e longe da cópia local do ouro, contrariando C18 e C24; usar as duas escreveria cada conta duas vezes. Metric views ficam no longo prazo.

### C22. Pipeline declarativa do Lakeflow, em SQL (2026-12-06)
- **Decisão:** cada tabela (bronze, prata, ouro) é descrita em SQL com as suas expectativas (sem ação: avisar; `DROP ROW`: descartar; `FAIL UPDATE`: parar); a quarentena é uma tabela com as regras invertidas; o Databricks conta as violações. Os arquivos ficam em `pipeline/` e são publicados pelos Asset Bundles (C23).
- **Motivo:** as expectativas e a contagem de violações vêm prontas do Databricks, com menos código próprio do que scripts rodados como job. SQL é a linguagem recomendada para esse tipo de pipeline.
- **Revista na C28:** a prata da base é lida dos arquivos que o Python sobe já no formato interno; as expectativas, a quarentena e o ouro continuam em SQL.
- **Revista na fase 5, parte 2 (2026-12-08):**
  - As expectativas da prata saem do contrato, geradas pelo Python (`pipeline/gerar_prata.py` escreve `pipeline/prata.sql`, que fica no git e é conferido por um teste): as colunas são as do contrato, nem mais nem menos (`FAIL UPDATE`: a rodada para); e, com `DROP ROW`, o valor se lê no tipo, a coluna obrigatória está preenchida, o código está na lista fechada, o percentual fica entre 0 e 100, a ligação existe na tabela de onde vem e a chave única não se repete com conteúdo diferente.
  - A chave única vem de uma marca nova no contrato, `unica`, dada só à chave que identifica a linha: `lojistas.lojista_id`, `pedidos.pedido_id` e `creditos_robbin.credito_id`. O código da compra e o do título não são únicos, porque os itens da mesma compra e as partes do mesmo título repetem o código. Uma linha repetida por inteiro fica uma vez só, e a repetição é contada no relatório.
  - A ligação é conferida contra a prata da tabela de onde vem, depois dos descartes dela; valor vazio passa (o contrato diz quando pode faltar).
  - A quarentena da base é uma tabela só (`quarentena.base`), com a tabela de origem, de onde veio a recusa (do de-para, no Python, ou de uma expectativa, no Databricks) e o motivo. Motivo: a cota de tabelas (C19 revista), e uma consulta só mostra tudo o que ficou de fora.
  - Ler o valor no tipo nunca arredonda: um real com mais de 2 casas, ou um percentual com mais de 6, não se lê e vai para a quarentena.
- **Observação:** a C7 (Python puro) continua valendo para o fluxo da análise.

### C8. Temperatura não é enviada (2026-12-06)
- **Decisão:** a temperatura não é enviada. A previsibilidade vem da arquitetura (números do Python, categorias fechadas, travas) e é medida pelo teste de estabilidade (D21). O parâmetro é sempre registrado como enviado e efetivo, e o adaptador fica capaz de enviá-lo onde o provedor aceitar.
- **Motivo:** nos modelos atuais da Anthropic, temperatura fora do padrão dá erro; voltar a modelos antigos só para usá-la pioraria as análises. A recusa é confirmada na fase 3.
- **Confirmada na fase 3 (2026-12-07):** o SDK 2.x usa a versão `2026-10-21` da API, que nem tem o campo. O teste de fumaça mandou temperatura ao Haiku 5.5, e a API recusou com erro 400 ("temperature: Extra inputs are not permitted"), sem cobrar.

### C12. "Treinar agentes" é melhorar por exemplos e pela camada semântica (2026-12-06)
- **Decisão:** os prompts carregam casos decididos pelo dono da política no conjunto de desenvolvimento; as falhas apontadas pelo juiz viram correções versionadas; a aderência ao glossário é medida.
- **Motivo:** ajustar o próprio modelo (fine-tuning) exige meses de desfecho real e prende a um provedor; exemplos e camada semântica funcionam com qualquer provedor, desde já.
- **Longo prazo:** fine-tuning, quando houver meses de desfecho real.

### C13. Cascata de modelos por sinal do Python (2026-12-06)
- **Decisão:** regras fixas do Python dizem quando a análise usa o modelo mais forte. Os sinais (por exemplo, pedido grande, métrica perto do corte, sinal de fraude) são política (D16). Até eles serem definidos, rota fixa.
- **Motivo:** a cascata fica previsível e auditável; a "certeza" declarada por um modelo é pouco confiável para decidir sozinha quando subir.
- **Revista em 2026-12-08:** a cascata está desligada (C13b revista). O mecanismo continua no código, para ser religado se um dia valer a pena.

### C13b. Sinais da escada (2026-12-07)
- **Decisão:** a análise sobe do Sonnet para o Opus (D2) quando o Python encontra ao menos um destes sinais, calculados antes de qualquer agente:
  1. **Pedido grande:** o valor pedido passa de um valor fixo em reais. O número é escolhido depois do perfil do conjunto de desenvolvimento (fase 5).
  2. **Nota perto de um corte:** a nota está a 5 pontos ou menos de um corte de categoria (40, 50, 60 ou 80, D16e).
  3. **Sinal de fraude:** troca de sócio há menos de 12 meses; pedido acima de 2× a compra média mensal; sócio relevante com empresa anterior fechada devendo; comprovante de pagamento a ler (D22).
  4. **Decisão de borda:** nota baixa por falta de histórico (D16b) ou categoria de recusa com saída possível, sem nenhum critério de importância alta em "ruim" (D16c).
  - Quando um sinal bate, **todo o nível pesado** daquela análise roda no Opus (Triagem, Fraude, Risco e capacidade, Decisor, comprovante). O nível leve continua no Haiku. A trilha grava quais sinais bateram.
- **Motivo:**
  - Sobe onde um erro de julgamento custa mais: valor alto (o risco para a Robbin é em reais), casos em que o degrau da IA muda o valor concedido (perto de um corte, saída da recusa, crédito pequeno para quem não tem histórico) e suspeita de fraude.
  - Todos os sinais saem de fatos já calculados pelo Python, então a subida se reproduz e se audita (C13).
  - O nível pesado sobe inteiro para que o Decisor leia análises do mesmo porte que ele.
- **Riscos:**
  - Se muitos pedidos baterem algum sinal (por exemplo, se a base tiver muitos lojistas sem histórico), quase tudo roda no Opus, e o custo sobe. A taxa de subida por sinal (plano, seção 6.2) mostra isso.
  - A distância de 5 pontos e os cortes de fraude são julgamento de política, sem calibração (D9).
- **Revista nas D16i, D16k, D16o e D16r:** também sobem a escada os sinais de fraude do cadastro público (atividade × compras, mudança recente no cadastro, compras acima do teto do regime), da relação com a distribuidora (cliente dormente que volta, mix novo no pedido, endereço de entrega novo), de lojistas ligados e da contradição com a base.
- **Revista em 2026-12-08 (depois do perfil do conjunto de desenvolvimento): sem escada.**
  - **Decisão:** nenhum sinal sobe a análise para o Opus. O nível pesado (Triagem, Fraude, Risco e capacidade, Decisor, comprovante) roda sempre no Sonnet, e o Opus não entra nele nem como reserva (D2 revista). Os sinais continuam calculados pelo Python e chegam aos agentes como fatos: os de fraude vão ao agente de Fraude, e o caso de borda continua pedindo a autorização dos dados financeiros (D16m). Sai o "pedido grande", que só servia à escada. A configuração dos três ambientes tem `escada: {}`; religar é uma linha por ambiente.
  - **Motivo:** o Opus encarece cada análise que sobe, e no case o ganho dele não pode ser medido (sem desfecho, D9). Com um modelo só nos agentes, o custo fica previsível e cabe no teto por análise (D3 revista). O juiz continua no Opus e lê todos os pareceres, inclusive os dos casos difíceis.
  - **Riscos:** fraude, borda e valor alto são julgados pelo mesmo modelo que os casos simples. A taxa de pareceres apontados pelo juiz, por tipo de caso, mostra se isso pesa.

### C14. O comitê simulado é declarado (2026-12-06)
- **Decisão:** o guia do projeto diz que os papéis do comitê (engenharia de dados, ciência de dados, análise, negócio) foram simulados com IA. A política de crédito é revisada e decidida pelo dono da política.
- **Motivo:** transparência. Apresentar o comitê como revisão humana seria enganoso, e uma segunda IA não mudaria a natureza da revisão.

### C15. Um programa único com fronteiras claras (2026-12-06)
- **Decisão:** o Databricks prepara os dados (C20) e um programa único analisa, com pastas e portas separando as partes.
- **Motivo:** um case num computador não precisa de serviços conversando pela rede; as pastas e as portas mantêm a separação possível depois. Microsserviços ficam no longo prazo (plano, seção 12.10).

### C9. Três ambientes, com zona de pouso (2026-12-06)
- **Decisão:** três catálogos no Databricks (`dev`, `staging`, `prod`), cada um com a sua zona de pouso (um volume, onde a base chega antes do bronze) e as suas camadas.
- **Motivo:** o `staging` roda a configuração final sobre o conjunto de desenvolvimento (D8): mede o método (fase 8) e testa mudanças (prompt, modelo, cache de prompt, provedor novo) sem mexer na rodada final. Custo aceito: um catálogo e uma configuração a mais, e mais uso da cota.
- **Plano B:** se a Free Edition não deixar criar catálogos, um catálogo só, com esquemas prefixados (`dev_bronze`, `staging_bronze` etc.), com o mesmo desenho.
- **Conferido na fase 5 (2026-12-08): vale o plano A.** Os três catálogos foram criados vazios pelo SQL (`CREATE CATALOG`), que usa o armazenamento padrão da Free Edition. Pela API (`databricks catalogs create`), a criação é recusada, porque a conta não tem um local de armazenamento próprio. Os catálogos ficam fora do `databricks.yml`: são criados uma vez, à parte, e apagar o bundle não os apaga.

### D8. Dois conjuntos da base (2026-12-06)
- **Decisão:** a base chega em dois arquivos separados, feitos de uma vez:
  - **desenvolvimento:** para construir, estudar e ajustar à vontade. Roda no catálogo `dev` e, como ensaio da configuração final, no `staging`;
  - **demonstração** (catálogo `prod`): roda só na rodada final; ninguém a viu antes. É dela que o dono da política tira os casos que decide à mão para o gabarito (D18).
- **Proporção:** cerca de metade em cada, os dois com a mesma mistura de casos, incluindo os quatro motivos de não estar pré-aprovado (cliente novo, dado faltando, logo abaixo do corte, motivo grave) e os casos raros.
- **Motivo:** quem ajusta o programa olhando os mesmos casos em que ele é medido acaba "decorando" esses casos, e a estabilidade e a concordância com o dono da política deixam de provar alguma coisa. Um conjunto nunca visto mantém a rodada final honesta. Como a base não traz desfecho (D9), não há indicador de acerto do risco para comparar versão a versão num terceiro conjunto; dois bastam, como na separação de treino e teste.
- **Consequências:** durante o desenvolvimento, só o programa lê o conjunto de demonstração, na rodada final. Se algo for mudado depois dela, o conjunto fica "gasto", e uma nova rodada honesta pede um conjunto novo. Os três ambientes da C9 continuam: o `staging` usa o conjunto de desenvolvimento.
- **Revista na D26:** cada conjunto é uma pasta de arquivos CSV no padrão de quem o fez, e tem o seu de-para, feito pelo programa. O de-para do conjunto de demonstração só é feito na rodada final.
- **Revista em 2026-12-08 (fase 8): o conjunto de demonstração não roda na entrega.**
  - **Decisão:** a rodada em prod sai da entrega e passa a ser um passo da escala (plano, 12.14). O conjunto de demonstração continua fechado: nem o programa nem ninguém o abriu. Na entrega, a medição com IA é o benchmark de casos-chave do conjunto de desenvolvimento, em staging (D18).
  - **Motivo:**
    - A política ainda tem pontos em aberto. Um conjunto nunca visto só se gasta uma vez: rodá-lo antes de fechar a política e mudar algo depois o deixaria gasto (ver Consequências, acima).
    - A rodada em prod pede o de-para desse conjunto e a análise de todos os pedidos pela API, o que não cabe no prazo.
  - **Limitação:** os números da entrega vêm do conjunto em que o programa foi ajustado. Eles mostram o comportamento do método (estabilidade, travas, o que a IA muda em relação à conta), não o desempenho em casos nunca vistos.

### D9. A base não traz desfecho (2026-12-06)
- **Decisão:** a base traz só o que se sabia até a data de cada pedido: cadastro, histórico de compras e pagamentos, outros créditos na Robbin, bureau simulado e o pedido. Não traz o desfecho, o que aconteceu depois (se pagou, se atrasou, se voltou a comprar). O projeto é demonstrativo.
- **Motivo:** numa base inventada, o "depois" é escrito por quem fez a base, não pelo comportamento de lojistas reais. A inadimplência medida nela mostraria só as escolhas de quem a inventou, e o número pareceria uma prova que não é.
- **Regra:** nada posterior à data do pedido entra na ficha. Usar informação do futuro faz o método parecer melhor do que é (vazamento).
- **O que não é desfecho:** o histórico até a data do pedido (compras, pagamentos, outros créditos na Robbin) é dado da base, e a análise o lê (D23). A regra separa o que já tinha acontecido na hora de decidir do que só se saberia depois.
- **Limitação, dita no guia e nos resultados:** o case não mede se o método acerta o risco, nem o erro de aprovar, nem o de recusar. A rodada mede o que não depende do depois, e os indicadores de depois ficam desenhados para produção (D24).

### D10. Quem escreve no WhatsApp é o vendedor (2026-12-06)
- **Decisão:** o pedido chega pelo vendedor do fornecedor, que escreve pelo cliente; a camada de entrada lê e, se faltar algo, pergunta a ele. O produto se inspira no assistente de crédito por WhatsApp que, pelo que é público, a Robbin oferece aos vendedores para liberar crédito rápido e fechar a venda.
- **Motivo:** o assistente existente resolve quem é pré-aprovado; quando não resolve, este fluxo entra pelo mesmo canal e com a mesma pessoa. O vendedor conhece o cliente e tem a resposta rápida para o que falta.
- **Consequências:**
  - Campos informados na conversa ficam com a fonte `declarado pelo vendedor`.
  - O vendedor ganha com a venda e tem interesse em que o crédito saia. A base traz qual vendedor fez cada pedido (contrato, fase 2), e sinais ligados ao vendedor (por exemplo, muitos pedidos de exceção ou muitos clientes atrasando) são candidatos para o agente de Fraude, na política (D16).
  - Na demonstração, uma pessoa digita no terminal no papel do vendedor.
  - A ficha grava quem escreveu: atender o lojista direto depois pede um prompt novo, não um redesenho (plano, seção 12.11).

### D11. Setor: autopeças e pneus (2026-12-06)
- **Decisão:** o case é no setor de autopeças e pneus, com o modelo de negócio de uma distribuidora de pneus que vende a auto centers, borracharias e lojas de autopeças, como a Cantu, cliente pública da Robbin. A ser detalhado quando necessário.
- **Motivo:** o setor foi escolhido entre os dos clientes públicos da Robbin (autopeças e pneus, material de construção, têxtil e moda, utensílios domésticos, eletrônicos e telecom, gás; fontes no plano, "Fontes consultadas"). É o do cliente mais documentado (a primeira parceira, com depoimento público), e o exemplo público de política por setor da Robbin vem dele (pneu para frota × para auto center). A demanda é de reposição, estável ao longo do ano, então um pedido fora do normal se destaca. "Repor estoque rápido" é natural: sem o pneu na hora, a venda vai para o concorrente. Pneu e bateria se revendem fácil, o que dá ao agente de Fraude um risco realista (comprar a prazo e revender à vista).
- **Regra:** a referência é o modelo de negócio, não a empresa. A base usa uma distribuidora fictícia, com nome inventado; nenhum dado, nome ou marca da Cantu entra na base ou no produto.
- **A detalhar:** tipos de lojista (auto center, borracharia, loja de autopeças, frota), linhas de produto (pneus de passeio, de carga, baterias) e o que a pesquisa pública diz sobre ticket e prazo (números de entrevista, a registrar em `docs/premissas.md` como premissa, não como fato).

### D12. O fornecedor do lojista é a distribuidora (2026-12-06)
- **Decisão:** o lojista compra de uma distribuidora fictícia de pneus e autopeças; o vendedor dela usa o WhatsApp (D10); o histórico que o programa lê é o do lojista com ela.
- **Motivo:** no modelo público da Robbin, quem assume o risco do crédito é a Robbin: o fornecedor recebe à vista e entra com a marca no cartão e com o histórico de compras do lojista, a primeira camada de risco. A pergunta, então, é de quem o lojista compra. A distribuidora é coerente com a D11; os critérios do case (dependência do lojista, histórico com o fornecedor) são definidos sobre quem vende a ele; a Robbin atende distribuidores, e o assistente de WhatsApp é oferecido a "indústrias e distribuidores". No setor de pneus, o lojista pequeno costuma comprar de distribuidores e revendas (conhecimento geral do mercado, a registrar como premissa).
- **Consequências:**
  - Na camada semântica, **fornecedor** = quem vende ao lojista e fornece o histórico; no case, a distribuidora. Onde o plano diz "indústria" nesse papel, vale "fornecedor (no case, a distribuidora)".
  - O par de confusão distribuidor × indústria fica resolvido.
  - A dependência do lojista em relação à distribuidora precisa de algum dado sobre as compras dele em outros fornecedores, que a distribuidora não vê sozinha; a forma de medir está na D14, e o que fazer quando falta, na D15.
  - A cadeia completa (fabricante → distribuidora → lojista) continua possível depois.

### D13. Perguntas de negócio, primeira versão (2026-12-06)
- **Decisão:** as 15 perguntas de negócio da fase 0 do plano, em três blocos: antes de decidir (por que não estava pré-aprovado, relação e dependência da distribuidora, coerência do pedido, finalidade, fraude, capacidade de pagar), a decisão (qual, quanto, se vale a pena, o que falta) e depois (pagaram, voltaram a comprar, a conta fechou, estabilidade, rapidez). Seis decisões possíveis: aprovar, aprovar uma parte, aprovar com condição, pedir dado, mandar para analista, recusar. A taxa fica fora: é do motor comercial da Robbin.
- **O motivo da decisão não vai ao vendedor.** Ele recebe só a decisão e o que precisa para agir (valor, prazo e condição; o dado que falta; "em análise"; "não aprovado"). O parecer com a justificativa é dado interno de análise, para o time de produto e o analista. As perguntas de "pedir dado" pedem fatos, sem indicar que resposta ajudaria.
- **Motivo:** se o motivo da recusa é entregue, vendedores e lojistas aprendem rápido a mudar a justificativa escrita só para conseguir o crédito, e isso mina a confiabilidade da concessão.
- **Risco a confirmar com jurídico:** em alguns casos a lei dá ao cliente o direito de pedir os critérios de uma decisão de crédito ou a revisão de uma decisão automatizada (LGPD, para dados de pessoa natural, como em MEI e empresário individual; lei do Cadastro Positivo). Se isso se aplicar, o caminho compatível é um canal formal, só sob pedido, com os critérios gerais e revisão humana (o analista), sem entregar ao vendedor, no momento do pedido, o que faltou para passar.
- **Primeira versão:** expandida pela D13b.

### D13b. Perguntas de negócio expandidas para 28 (2026-12-06)
- **Decisão:** a lista da fase 0 passa de 15 para 28 perguntas, nos mesmos três blocos (plano, fase 0).
  - Antes de decidir: se está atrasado com a Robbin agora ou já atrasou (D23); quem é a empresa e quem está por trás dela; se o pagamento está piorando; se o prazo cabe no ciclo de venda; se dá para confiar no que foi declarado.
  - A decisão: se há uma forma de conceder com menos risco; a exposição da Robbin ao lojista depois do crédito; quão segura é a decisão; se o que fica registrado permite revisá-la.
  - Depois: se o lojista deixou de ser exceção; se o método recusa demais; se a IA acrescenta algo além das regras; se o método é justo.
- **Motivo:** a primeira versão cobria o caso, mas deixava pontos cegos. Antes de decidir: o lojista novo quase não tem histórico, e o que sobra é quem está por trás da empresa; a média de pagamento esconde a piora recente; um prazo que vence antes da venda força o atraso; e quem escreve é o vendedor (D10), que tem interesse na venda. Na decisão: o lojista não pré-aprovado é um caso de dúvida, e a resposta pode ser "sim, de um jeito mais seguro" em vez de "não"; é preciso saber quando o caso vai para um humano e se a decisão pode ser revista. Depois: inadimplência baixa pode ser só recusa demais; sem comparar com as regras sozinhas, não se sabe o que a IA acrescenta; e o fluxo existe para criar o histórico que falta, então o sucesso é o lojista deixar de ser exceção.
- **Consequências:**
  - O portão da fase 1 passa a valer para as 28: cada uma precisa de pelo menos uma métrica na camada semântica. As perguntas não aprovam critério: se nenhuma métrica aprovada responder uma delas, a fase 1 aprova uma métrica para ela ou a pergunta é revista, com o motivo escrito.
  - A pergunta 22 (deixou de ser exceção) pede, em produção, um campo de desfecho a mais: se o lojista passou a ser pré-aprovado depois. No case, fica no desenho da medição (D24).
  - As perguntas 24, 25 e 27 olham todas as decisões, não só as concedidas; usam as decisões gravadas, não o desfecho.

### C25. A cada pedido, conferir a base e atualizar só o que a análise lê (2026-12-06)
- **Decisão:** antes de montar a ficha, cada análise confere se os dados que ela vai ler mudaram, e só esses são atualizados.
  1. Compara a impressão digital do arquivo inteiro em `dados/` com a da cópia local. Se for a mesma, segue com a cópia local, sem chamar o Databricks.
  2. Se o arquivo mudou, calcula a impressão digital só das linhas que esta análise lê, e compara com a gravada na cópia local para essas linhas. O que a análise lê é dito pela camada semântica: cada métrica declara de quem precisa (as linhas do lojista e, se alguma métrica usar, as de quem ela envolve, como a carteira do vendedor, D10). Se essas linhas não mudaram, segue.
  3. Se mudaram, a análise espera no estado ATUALIZANDO_DADOS (como a pausa da C17, sem travar as outras): só essas linhas vão para o pouso, como um arquivo novo; a pipeline processa só o que é novo; o programa baixa do ouro só essas linhas e atualiza a cópia local. Depois a análise continua.
  4. Se o Databricks não responder (cota, falha), a análise continua esperando; passados 15 minutos (D3), vai para o analista. Nunca decide com dado sabidamente velho.
- **Motivo:** com o programa muito usado, a base muda o tempo todo. Rodar a pipeline inteira e baixar o ouro inteiro a cada mudança viraria um gargalo e deixaria a cópia local sempre atrasada. Conferir a cada pedido garante que nenhuma decisão use dado velho do próprio caso; atualizar só o que a análise lê mantém o trabalho proporcional ao pedido, e não ao tamanho da base. Uma rodada diária agendada foi descartada: deixaria a decisão até um dia atrasada e gastaria cota sem necessidade.
- **Consequências:**
  - No case a base quase nunca muda, então quase toda análise segue direto pelo passo 1.
  - Quando há atualização, a análise espera alguns minutos (o tempo de uma rodada da pipeline). É o preço de não decidir com dado velho.
  - Na Free Edition há uma pipeline ativa por vez: análises que precisam de atualização ao mesmo tempo são juntadas na próxima rodada da pipeline.
  - O bronze continua sem ser alterado: as linhas novas entram como um arquivo novo no pouso.
  - Cada saída grava a impressão digital do arquivo, a das linhas que leu e a hora da última atualização dessas linhas.
  - `preparar.py <ambiente>` continua existindo para a primeira carga de um ambiente (ou para reconstruí-lo do zero).
  - A forma exata da pipeline (tabelas de streaming, atualização por chave no ouro) e da consulta ao ouro só das linhas pedidas é definida e testada na fase 5.
- **Em escala:** com muitos pedidos e a base mudando o tempo todo, esperar uma rodada da pipeline por pedido não funciona. O desenho está no plano, seção 12.12. Quanto cada dado pode estar velho na hora de decidir foi decidido na D22.
- **Revista na D26:**
  - a base chega no padrão de quem a fez, e um de-para a leva ao formato do produto;
  - "o arquivo" passa a ser o conjunto de arquivos da base;
  - quando a base muda:
    - com as mesmas colunas, o de-para vale;
    - com um valor novo numa lista fechada (um produto novo, por exemplo), o preenchedor traduz só os novos e o revisor confere;
    - com colunas diferentes, faz-se um de-para novo antes de seguir, e a análise espera em ATUALIZANDO_DADOS.
- **Quando (revisto em 2026-12-08):** a conferência a cada pedido fica para depois da entrega. Até lá, a análise só lê a cópia local se ela for da versão atual da base e do de-para aprovado; senão, não lê e pede uma preparação nova (`preparar.py`, uns 10 minutos por ambiente).
  - **Motivo:** o prazo; e no case a base quase nunca muda (primeira consequência acima), então quase toda análise seguiria direto pelo passo 1.
  - **Limitação:** enquanto ela não existe, uma base que muda obriga a refazer a preparação inteira do ambiente, e as análises não leem a cópia até lá.

### C26. Provedor simulado para o desenvolvimento (2026-12-07)
- **Decisão:** um adaptador `estrutural` responde, sem IA e sem custo, o objeto mais vazio que passa no esquema pedido. Só em dev e só quando pedido (`Porta("dev", simulada=True)`); recusado em staging e prod pela configuração e pela porta; nunca liberado. A telemetria e o saldo vão para arquivos próprios (`saidas/telemetria_simulada.jsonl`, `saidas/orcamento_simulado.jsonl`), e toda resposta sai marcada como fora da API (`simulada`, `origem: estrutural`).
- **Motivo:** testar o encanamento (de-para, checagens, estados, pausas, trocas de modelo, telemetria) sem gastar créditos.
- **Limitação:** não diz nada sobre a qualidade da IA. Nada simulado entra em resultado: as saídas e o relatório (fases 7 a 9) recusam o que vier marcado fora da API.

### C27. Claude Code como provedor de desenvolvimento (2026-12-07)
- **Decisão:** em dev, as análises de ajuste podem rodar pelo Claude Code (`claude -p`, o modo sem tela), com o login da assinatura do dono do projeto, nos mesmos modelos, esforços e reservas das rotas (D2), sem cobrar a API (`Porta("dev", claude_code=True)`). A API fica para staging, prod e a demonstração (a rodada final, no conjunto de demonstração, D8), e para os testes de contrato que liberam o adaptador da API (C16).
- **Como o pedido fica parecido com o da API:**
  - as instruções da tarefa entram no lugar das do Claude Code (`--system-prompt`);
  - nenhuma ferramenta: o modelo não lê arquivo nem roda comando;
  - a chamada roda numa pasta vazia e temporária, sem as configurações, a memória, os comandos, os hooks e os servidores MCP do projeto; assim o modelo não vê as instruções de trabalho do repositório nem a política por fora do prompt;
  - a resposta vem no esquema (`--json-schema`) e é validada pelo pydantic, como na API; o máximo de tokens vai pela variável do Claude Code; a entrada vai pela entrada padrão.
- **Travas:**
  - toda variável `ANTHROPIC_*` sai do ambiente da chamada: com a chave da API presente, o Claude Code cobraria a API;
  - só em dev e só quando pedido; recusado em staging e prod; nunca liberado;
  - toda resposta sai marcada como fora da API (`simulada`, `origem: claude_code`) e nunca entra em resultado;
  - a telemetria e o saldo vão para `saidas/telemetria_claude_code.jsonl` e `saidas/orcamento_claude_code.jsonl`, com o custo equivalente na API, que não é cobrado;
  - até 2 chamadas e 2 análises ao mesmo tempo.
- **Motivo:** cada rodada de ajuste do fluxo pela API custa créditos, e a assinatura já está paga. O caminho do programa (porta, roteador, validação, trocas, telemetria) fica o mesmo; muda só quem atende a chamada.
- **Limitações e riscos:**
  - não é igual à API: o Claude Code pode somar linhas próprias ao pedido, e o formato da resposta é garantido de outro jeito. Serve para ajustar o fluxo, não para medir resultado;
  - a cota da assinatura é dividida com o uso do próprio Claude Code. Cota esgotada vira "trocar"; sem outro modelo, a análise espera em AGUARDANDO_IA (D25) e continua quando a cota volta;
  - não foi confirmado se centenas de chamadas automáticas cabem no uso permitido da assinatura; os termos são conferidos antes das rodadas grandes.
- **Revê:** o limite de análises ao mesmo tempo da D3, pelo Claude Code (2, e não 5). A D2 não muda: os mesmos modelos, por outro caminho.
- **Revista em 2026-12-07 (fase 4):** em dev, a resposta pelo Claude Code vale como prova de funcionamento nos portões das fases (por exemplo, o de-para do conjunto de desenvolvimento e o teste de fumaça). Motivo: o custo da API pesa, e o caminho do programa é o mesmo. Limite: continua sem medir resultado. Staging, prod, a rodada final e os testes de contrato da API seguem pela API, e um de-para feito fora da API é recusado fora de dev.
- **Revista em 2026-12-08 (fase 5, parte 2): o Claude Code abre também em staging.** Vale para a preparação da base e para os ensaios. Um de-para feito pelo Claude Code vale em dev e em staging; em prod, só o da API. Cada provedor fora da API diz no catálogo (`ia/config.yml`, `abre_em`) em que ambientes abre: o simulado (C26) só em dev, o Claude Code em dev e staging, e nenhum em prod (a configuração recusa). Motivo: staging é o ensaio de prod com o mesmo conjunto de dev (D8), e cada rodada pela API custa créditos. Limite: continua sem medir resultado. As respostas seguem marcadas como fora da API, e as saídas e o relatório recusam o que vem marcado assim; a medição da fase 8, prod e a rodada final seguem pela API.
- **Revista em 2026-12-08 (fase 8): o benchmark roda pelo Claude Code.**
  - **Decisão:** o benchmark em staging (D18) roda pelo Claude Code. Vale como verificação da fase 8 e como o número apresentado na entrega, sempre dito "pelo Claude Code, com os mesmos modelos". O relatório da avaliação lê as saídas dessa origem, e o cabeçalho diz qual é.
  - **Motivo:** prod saiu da entrega (D8 revista). Os casos-chave rodam na assinatura, sem gastar créditos da API.
  - **Limitações:**
    - o custo mostrado é o equivalente na API, não cobrado;
    - o tempo inclui a fila de 2 chamadas por vez, e por isso não é o tempo da API;
    - o Claude Code pode somar linhas próprias ao pedido.

    Um benchmark pela API, com os mesmos casos, fica para quando houver crédito para isso.
- **Revista em 2026-12-08 (fase 8, a rodada): o benchmark junta a API e o Claude Code.**
  - **Decisão:** 19 dos 20 casos rodaram pela API, até o crédito acabar; o 20º e as repetições da estabilidade (D21) rodam pelo Claude Code. A rodada e o relatório juntam as duas origens (`--juntar-com`):
    - a API é a principal: na tabela dos casos, cada pedido usa a execução dela quando há;
    - o Claude Code completa o caso que faltou e as repetições da estabilidade;
    - cada execução diz por onde rodou, e o relatório conta quantas vieram de cada origem;
    - o simulado nunca se junta (C26);
    - cada análise continua inteira numa origem só (C33): a parada pela API não é retomada pelo Claude Code.
  - **Motivo:** as duas origens rodam os mesmos modelos e o mesmo fluxo. Refazer os 19 pelo Claude Code gastaria a cota sem ganho, e o crédito da API acabou.
  - **Limitações:**
    - na estabilidade, as 3 execuções de um pedido vêm de origens diferentes (na maioria, a primeira pela API e as outras pelo Claude Code): se a decisão mudar, não dá para separar o acaso do caminho. O relatório mostra de onde veio cada repetição;
    - o custo e o tempo misturam o cobrado (API) e o equivalente (Claude Code, com a fila de chamadas); a tabela dos casos diz a origem de cada um.
  - **Por vez, pelo Claude Code: 3 chamadas e 3 análises** (eram 2; `ia/config.yml`). Motivo: a rodada anda mais rápido, e a cota gasta é a mesma. Limite: o número só vale para uma rodada que começa depois da mudança; uma rodada interrompida no meio perde as análises que estavam fora da espera (só se retoma o que parou em AGUARDANDO_IA ou FALTA_DADO, C17).

### C28. O de-para roda no Python; a prata sobe pronta (2026-12-08)
- **Decisão:**
  - o Databricks lê os arquivos da base como chegaram, do pouso, e os guarda no bronze, um arquivo por tabela, com todas as colunas como texto;
  - o Python aplica o de-para aprovado (`preenchimento/aplicar.py`) e sobe o resultado, já no formato interno, para o pouso;
  - o Databricks lê esse resultado na prata, confere com as expectativas, separa a quarentena e monta o ouro (C22).
  - Cada passo carrega a impressão digital da base, e a prata, também a do de-para. Assim, cada linha do ouro diz de qual versão da base e de qual de-para veio.
- **Motivo:** uma implementação só do de-para. As operações dele (junção em cadeia, junção sem pontuação, juntar textos, separar, somar, o código da IA, D26) existem só no Python, e as checagens da fase 4 conferiram exatamente o resultado do Python. Reescrever em SQL seria fazer tudo duas vezes, e uma diferença entre as duas versões passaria sem ninguém ver.
- **Consequências:**
  - entre o bronze e a prata, o caminho passa pelo computador. O bronze continua a cópia fiel do que chegou, e a prata é conferida de novo pelas expectativas do Databricks;
  - telefone, conta, documento e endereço chegam à prata já como códigos (D26, item 4). Os valores brutos ficam só no pouso e no bronze;
  - base nova pede o Python antes do Databricks, como já acontece com o de-para (D26).
- **Limitação:** o Databricks não refaz a prata sozinho. Quem roda a preparação é o `preparar.py`.
- **Revista na fase 5, parte 2 (2026-12-08):**
  - **O bronze da base é uma tabela só**, `bronze.base`, e não uma por arquivo. Cada arquivo entra por um fluxo próprio do Lakeflow, que acrescenta as linhas dele à tabela. Cada linha guarda as colunas do arquivo como pares nome → texto, mais o caminho do arquivo, a impressão digital da base, a hora da entrada e o que o Databricks não conseguiu encaixar numa coluna. Nada é convertido. Motivo: a cota de tabelas da Free Edition (C19 revista): uma tabela por arquivo ocuparia quase todo o esquema com a base de desenvolvimento, e não haveria lugar para os três ambientes. O `preparar.py` continua conferindo, arquivo por arquivo, que o bronze tem as mesmas linhas, colunas e células preenchidas que o Python leu.
  - **Como a prata sobe:** um arquivo JSONL por tabela do contrato, com os valores como texto (sem arredondar), de onde cada linha veio na base (arquivo, parte do de-para, linha) e a quarentena do de-para num arquivo à parte. Tudo fica numa pasta marcada com a impressão da base e a do de-para; o manifesto, com as contagens, sobe por último e diz à prata qual versão ler. As linhas brutas que o Python guarda para as checagens nunca sobem.
  - **A conta fecha linha por linha:** depois da rodada, o `preparar.py` confere na cópia local que cada linha que o Python gerou está no ouro com os mesmos valores, ou na quarentena com o motivo, ou fora por ser repetida por inteiro numa tabela de chave única. A quarentena do de-para no Databricks tem de ter as mesmas linhas que o Python recusou.

### C29. Os números da política num arquivo próprio (2026-12-08)
- **Decisão:** todos os números da política (pesos, escalas, cortes de cada critério, categorias da nota, parâmetros do valor, limites dos sinais, momento da economia e teto do regime por vigência) ficam em `semantica/politica.yml`. O motor (`motor/`) lê esse arquivo e confere cada campo (`yaml.safe_load` e `pydantic`, D5). Nenhum número da política fica escrito no código.
- **Motivo:**
  - mudar um corte ou um peso é mudar uma linha, e o histórico do git mostra exatamente o que mudou;
  - o código fica igual para qualquer política, e um teste confere o YAML contra as tabelas de `docs/politica.md`, para os dois não se separarem;
  - a versão da política que a porta de IA grava na telemetria passa a incluir esse arquivo.
- **Consequência:** `docs/politica.md` continua sendo o texto para gente ler, com o motivo de cada número; o YAML é a cópia que a máquina lê.

### C30. Regras duras antes da leitura da conversa (2026-12-08)
- **Decisão:** a ordem dos estados da análise (plano, 5.7) confere as regras duras antes da camada de entrada, que lê a conversa com IA. Se uma regra dura bate, a análise vai direto ao parecer, sem nenhuma chamada de IA. Se não bate, a conversa é lida, as métricas são refeitas com o que ela trouxe, e só então vêm a limpeza, os agentes, o Decisor, as travas e o juiz.
- **Motivo:** "sem IA, só a regra dura que bate decide" (D25) só vale se a regra dura não depender de um passo com IA. Também poupa chamadas nos casos que a regra resolve.
- **Consequência:** o estado REGRAS é o roteador da análise: ele decide, pelo que já se sabe, se a análise termina no Python (regra dura, analista, pedir dado), se espera um dado (FALTA_DADO) ou se segue para a IA.

### C31. O parecer é montado pelo Python (2026-12-08)
- **Decisão:** o parecer interno e a mensagem ao vendedor (D13) são montados pelo Python a partir da trilha: a decisão, os números, as travas que mudaram a proposta, cada bandeira com a resposta (D27), a marca de revisão (D28) e as justificativas dos agentes como citações. Nenhum agente escreve o parecer inteiro.
- **Motivo:** os números do parecer saem do Python (regra do projeto), e a mensagem ao vendedor não pode levar o motivo da decisão (D13). Montado pelo Python, o parecer tem sempre as mesmas partes, e o juiz confere só o texto da IA.

### C32. O Python confere o texto da IA e chama de novo uma vez (2026-12-08)
- **Decisão:** a resposta de cada agente e do Decisor passa por três conferências do Python:
  1. **números:** todo número do texto precisa estar na entrada que o agente recebeu ou no glossário dele;
  2. **justificativa:** não pode estar vazia;
  3. **bandeiras (só o Decisor):** cada bandeira precisa de uma resposta válida, com o motivo (D27).
  - Se uma conferência falha, o agente é chamado de novo uma vez, com o erro. Se falha de novo, a análise vai ao analista, com o motivo na trilha.
- **Motivo:** o esquema (pydantic) confere a forma da resposta, não o conteúdo. Um número inventado ou uma bandeira ignorada passam pelo esquema. Uma nova chamada resolve a maioria dos casos; a segunda falha mostra que o caso precisa de uma pessoa.
- **Limitações:** contagens de 0 a 10 não são conferidas (aparecem demais no texto para valer a pena), e um número vale se bate com a trilha arredondado na mesma casa.

### C33. A análise retoma pela mesma origem (2026-12-08)
- **Decisão:** uma análise pausada (AGUARDANDO_IA ou FALTA_DADO) retoma pela mesma origem em que começou: API, Claude Code (C27) ou simulado (C26). As saídas de cada origem ficam em pastas separadas (`saidas/`, `saidas/claude_code/`, `saidas/simulado/`), e nada fora da API entra em resultado.
- **Motivo:** uma análise que começa por um caminho e termina por outro mistura custos, modelos efetivos e telemetrias, e não dá para dizer de onde veio a decisão.
- **Limitação:** o orçamento de uma análise retomada recomeça no processo novo; o custo anterior é somado na saída.

### D14. Pares de confusão: as definições (2026-12-06)
- **Decisão:** os 11 pares em aberto da seção 3.2 do plano ficam assim. Os cortes em número (dias, meses, faixas) que não estão aqui são definidos na fase 1.
  1. **Urgência por giro × urgência por aperto** (antes "urgente × emergencial"): a IA classifica o texto do vendedor em uma das duas, e isso entra como **sinal fraco**, ao lado dos dados de compra e pagamento.
  2. **Atraso × atraso grave × inadimplência:** atraso é 1 dia ou mais depois do vencimento; atraso grave, 30 dias ou mais; inadimplência, 90 dias ou mais (referência de mercado). Os cortes de 30 e 90 podem ser revistos na fase 1. Num pagamento parcial, a parte não paga continua em atraso até ser quitada, e o atraso é medido também em valor.
  3. **Pago em dia:** pago até o vencimento, inclusive no próprio dia, sem tolerância. "% pago em dia" é medido em valor: R$ pagos em dia ÷ R$ que venceram.
  4. **Reposição recorrente × compra sazonal × compra extraordinária:** o pedido é comparado com a compra média mensal e com o mesmo mês do ano anterior. Recorrente: perto da média. Sazonal: acima da média, mas parecido com o mesmo mês do ano anterior. Extraordinária: acima dos dois. Com menos de um ano de histórico, só a média, e "sazonal" fica indeterminado.
  5. **Pré-aprovado × concedido × aprovado × limite disponível:** "pré-aprovado" é só a entrada (o lojista que a régua automática existente aprova sem análise). "Concedido" é qualquer saída que dá crédito (aprovar, aprovar uma parte, aprovar com condição). "Aprovado" é só o nome da decisão "aprovar". "Limite disponível" é o limite já dado menos o que já foi usado.
  6. **Saldo devedor × exposição × teto:** saldo devedor é o que o lojista deve à Robbin hoje, em todos os fornecedores, vencido ou a vencer. Exposição = saldo devedor + limites dados e não usados + este pedido. O teto é comparado com a exposição, não com o pedido sozinho.
  7. **Novo na distribuidora × novo na Robbin × CNPJ novo:** três marcas independentes, que podem valer juntas, cada uma de um campo próprio: meses desde a primeira compra com a distribuidora, meses desde o primeiro crédito na Robbin, meses desde a abertura do CNPJ. "Novo" é abaixo de um corte em meses.
  8. **Tempo de relacionamento × meses ativos:** tempo de relacionamento são os meses desde a primeira compra; meses ativos, os meses com pelo menos uma compra. Regularidade = meses ativos ÷ tempo de relacionamento.
  9. **Ticket médio × compra média mensal:** ticket médio é o valor médio de cada pedido; compra média mensal, o total comprado ÷ meses ativos. As duas em valores líquidos (cancelados fora, devoluções descontadas), numa janela de 12 meses (ou o histórico que houver, se for menor).
  10. **Dependência do lojista:** compras com a distribuidora ÷ compras totais do lojista do mesmo tipo de produto, em 12 meses. O denominador vem da fonte mais confiável que houver, nesta ordem: verificado (notas fiscais ou Open Finance, com autorização), estimado (pelo faturamento), declarado pelo vendedor. A fonte fica gravada. Se pesa a favor ou contra é política (D16); o que fazer quando falta, D15.
  11. **Rentabilidade:** só a da Robbin: receita do crédito (dado da base, porque a taxa fica fora do produto, D13) − perda − custo da análise.
- **Motivo:** cada par tem dois sentidos que levariam a decisões diferentes. Com um nome e uma fórmula para cada sentido, o Python calcula, a IA explica e o parecer cita a mesma coisa. Em resumo, por par:
  - **Urgência (1):** o texto é a única pista do motivo da urgência, mas é declarado por quem tem interesse na venda. Por isso pesa pouco.
  - **Atraso e pago em dia (2, 3):** os três níveis permitem pesar a gravidade sem perder a comparação com o mercado. Sem tolerância, nenhum pagamento é ao mesmo tempo "em dia" e "em atraso". Em valor, atrasar a conta grande pesa mais.
  - **Recorrência (4):** comparar com os dois separa a compra de época da compra fora do padrão, sem deixar sem resposta o lojista novo.
  - **Exposição (6):** comparar o teto com a exposição impede somar vários pedidos, cada um abaixo do teto. O limite não usado entra porque pode ser usado a qualquer momento.
  - **Novo (7):** medir em meses evita que duas compras já tirem alguém da condição de "novo".
  - **Dependência (10):** cada forma de medir é imperfeita. A ordem de confiança usa a melhor que houver e grava qual foi.
  - **Rentabilidade (11):** é medida do lado de quem assume o risco (D12).
- **Consequências:**
  - Cada definição vira um termo ou métrica em `semantica/` (fase 1), com `nao_confundir_com` e a regra de distinção.
  - A pergunta 16 da fase 0 (vale a pena para a distribuidora e para a Robbin?) continua com a parte da distribuidora, respondida pela venda e pela recorrência (pergunta 21), sem o nome "rentabilidade".
  - O contrato de dados (fase 2) pede o que estas definições usam: datas de vencimento e de pagamento com valores, pagamentos parciais, cancelamentos e devoluções, data de abertura do CNPJ, data do primeiro crédito na Robbin, limites dados e usados, receita de cada crédito concedido, e a fonte do denominador da dependência.
  - Os pares de confusão de cada ideia de `docs/ideias.md` são decididos junto com a ideia, na fase 1, se ela for aprovada.
- **Revista em 2026-12-08 (atraso, par 2):** além do pagamento, quitam uma parte do título a liquidação por acordo e o abatimento por devolução ou por cancelamento parcial de itens, na data deles. Na liquidação por acordo, o título original fecha na data do acordo, e a dívida segue nos títulos novos da renegociação, que continua contando como renegociação. Motivo: nos dois casos o título fica sem saldo; contada como não paga, a parte ficaria em atraso para sempre e poderia disparar a recusa por atraso grave com a distribuidora (D16g).

### D15. Dado faltando: decidido métrica por métrica (2026-12-06)
- **Decisão:** não há uma regra única para quando falta um dado. Cada métrica declara na camada semântica, no campo `quando_falta`, o que acontece sem ela, escolhendo entre:
  - **neutro:** a métrica não pesa nem a favor nem contra; a trilha registra o que faltou;
  - **pesa contra:** a falta conta como sinal ruim (quanto, na D16);
  - **pedir dado:** a camada de entrada pergunta ao vendedor; se ainda faltar depois da rodada de perguntas, a decisão é "pedir dado";
  - **mandar para analista.**
  A escolha de cada métrica é feita na fase 1, junto com a aprovação dela.
- **Motivo:** a falta de um dado não significa sempre a mesma coisa. Às vezes é natural e não diz nada sobre o lojista; às vezes é justamente o que se esperaria de quem esconde algo. Uma regra única trataria esses casos do mesmo jeito.
- **Risco:** a regra dura da D23 depende dos créditos do lojista na Robbin. Se esse dado faltar e for tratado como neutro, um lojista com atraso em aberto pode passar. Por isso o `quando_falta` dele é o primeiro a decidir, e a base precisa distinguir "consultado, sem créditos" de "não consultado".

### D15b. Dado faltando: as escolhas por grupo (2026-12-07)
- **Decisão:** o `quando_falta` de cada métrica da camada semântica segue estes grupos:
  1. **Registro de créditos da Robbin não consultado:** mandar para analista.
  2. **Dado de regra dura** (situação do CNPJ, negativação ou protesto ativo): mandar para analista.
  3. **Outros dados de cadastro e bureau** (idade do CNPJ, sócios, atividades, alterações, regime, score, consultas, crédito pessoal dos sócios): **pesa contra**. Num critério, vale −1 × peso; num sinal, conta como se tivesse batido (o de fraude sobe a escada; o sinal a favor não é dado).
  4. **Menos de 10 negócios parecidos** para o lojista sem histórico: mandar para analista.
  5. **Valor ou prazo do pedido:** pedir dado.
  6. **Produtos e endereço de entrega do pedido, dados autorizados (D16m), ligações entre lojistas, dependência, séries públicas da economia (D16q):** neutro.
  7. **Dados da própria distribuidora** (compras, pagamentos, devoluções, renegociações, vendedores): **não ocorre**, porque a ausência é "sem histórico" e já tem valor de "não se aplica" (D16d). Métricas calculadas de outras também não ocorrem: a falta é tratada na origem.
- **Motivo:**
  - Sem conferir uma regra dura, o fluxo não pode decidir: decidir sem ela seria ignorar uma recusa que talvez existisse.
  - Cadastro e bureau são consultados a cada pedido; se a consulta falha, o fluxo não sabe o que ela mostraria. Pesar contra com −1 (e não com o pior valor) é mais cauteloso que neutro sem punir como se o pior tivesse acontecido.
  - Sem parecidos, não há como dimensionar o crédito do lojista novo; o analista faz isso à mão, em vez de recusar só por falta de comparação.
  - O que é opcional ou autorizado (produtos, endereço, dados financeiros) não pode virar armadilha para quem não o deu.
- **Risco:** pesar contra numa consulta que falhou por problema do bureau pune o lojista por uma falha de outro. A taxa de "dado faltando" por fonte mostra se isso acontece muito.

### D23. Atraso com a Robbin: em aberto, recusa automática; no passado, conta na análise (2026-12-06)
- **Decisão:** a análise lê todos os créditos que o lojista tem ou teve na Robbin, com qualquer fornecedor, até a data do pedido: valor, vencimentos, pagamentos e atrasos.
  1. **Regra dura:** se, no momento do pedido, o lojista tem qualquer pagamento vencido e não pago com a Robbin, a decisão é **recusar**, na hora e de forma automática. Não há tolerância de dias. A IA não entra, o vendedor recebe só "não aprovado" (D13) e a regra decide mesmo com a IA fora do ar (D25).
  2. **Critério:** se o lojista já atrasou algum pagamento com a Robbin e depois ficou em dia, isso conta na análise. Como pontua (peso, quanto tempo atrás, de quantos dias foi o atraso, quantas vezes) é decidido na fase 1 (D16).
- **Motivo:** quem está atrasando um crédito da Robbin está atrasando com o mesmo credor que vai assumir o risco do pedido novo. Conceder mais aumenta a exposição a quem já não está pagando, e nenhum sinal bom (histórico com a distribuidora, pedido coerente, finalidade clara) compensa isso; por isso a recusa não passa pela IA nem pelo analista. O atraso já regularizado é diferente: o lojista pagou, mas mostrou que pode atrasar, e isso pesa sem decidir sozinho.
- **Não é desfecho (D9):** desfecho é o que aconteceu **depois** do pedido analisado, e na hora de decidir ele ainda não existe. Os créditos na Robbin até a data do pedido são passado: entram na base como histórico, e a análise os lê.
- **Consequências:**
  - O contrato de dados (fase 2) pede os créditos do lojista na Robbin até a data do pedido, de todos os fornecedores, com vencimentos, pagamentos e a data de cada pagamento.
  - Supõe que a Robbin tem esse registro para todos os fornecedores (premissa P2).
  - A regra dura é a primeira a ser conferida no passo 3 do fluxo (regras duras), antes de qualquer agente.
  - Em escala, esse dado precisa estar em tempo real, como a exposição na Robbin (D22, plano, seção 12.12): um pagamento feito há minutos precisa aparecer, ou o lojista é recusado por um atraso que já não existe.
- **Risco:** sem tolerância, um pagamento feito no dia do vencimento mas ainda não compensado aparece como atraso e gera recusa. No case, depende de como a base registra a data do pagamento.

### D24. Avaliação: o que a demonstração mede e o que fica desenhado para produção (2026-12-06)
- **Decisão:** a rodada mede o que não depende do que aconteceu depois do pedido:
  - estabilidade: a mesma ficha leva à mesma decisão (pergunta 26);
  - concordância com as decisões que o dono da política toma à mão (gabarito, D18; pergunta 26);
  - o que a IA acrescenta: as mesmas fichas decididas só pelas regras, no modo de medição (D25), e com IA (pergunta 25);
  - os indicadores da hora da decisão (plano, seção 6.1): decisões por caminho, taxas de aprovação, de "pedir dado" e de analista, travas, juiz;
  - justiça (pergunta 27), tempo (pergunta 28), custo e qualidade dos dados.
- **Desenhado, não rodado:** as perguntas 20 a 23, a parte da 24 que precisa de desfecho (o erro de recusar), as medidas da ideia 17 e a D20. Cada indicador fica definido na camada semântica (fórmula, janela, safra, fonte) e descrito no guia como seria medido em produção, com o desfecho real. Não há código de cálculo para eles, porque não há dado com que testá-lo, e este repositório não cria dados.
- **Motivo:** sem desfecho real (D9), o acerto do risco não pode ser medido. O que a demonstração prova é outra coisa: que o fluxo decide de forma estável, rastreável, dentro da política e coerente com o dono dela. A segunda pergunta do case (como avaliar se o método funciona) é respondida pelo desenho da medição, pronto para a produção.
- **Limitação, dita no guia e nos resultados:** concordar com o dono da política não é o mesmo que acertar o risco. Só o desfecho real diz isso.
- **Revista em 2026-12-08 (fase 8):**
  - **A concordância com o dono da política sai da demonstração (D18).** Ela fica desenhada para produção, medida pelas escolhas dele na revisão (C1).
  - **Onde se mede:** a rodada com IA é o benchmark de casos-chave em staging (D18), e os 80 pedidos de desenvolvimento são decididos só com regras, ao lado.
  - **Os indicadores medidos são 16,** calculados por `avaliacao/indicadores.py` (uma função por id) e reunidos no relatório da avaliação (`avaliacao/relatorio.py`). Entram dois: os trechos tirados pela limpeza e a exposição concedida.
  - **Os desenhados para produção são 10.** Passa para cá a concordância com o dono da política; entram a perda esperada × realizada e a mudança do perfil dos pedidos; sai o erro de recusar (D20).
  - **Os limites de alerta** são os da D19.
  - **"O método funciona"** segue a D21.

### D16a. Política, parte 1: a estrutura da decisão (2026-12-06)
- **Decisão:**
  1. **Ponto de partida do Python.** O Python calcula uma nota com pesos fixos, e a nota cai numa categoria de valor (D16e). A IA pode subir ou descer **uma categoria** a partir dela, com a justificativa gravada na trilha. As regras duras e o valor permitido continuam como travas que a IA não passa.
  2. **A IA só recusa com um sinal do Python.** Para chegar a "recusar", a IA cita ao menos um fato calculado pelo Python e presente na trilha (atraso, piora, pedido fora do normal etc.). Sem isso, o caso vai para o analista.
  3. **O declarado conta a favor, com peso menor** do que um dado da base. Casos que dependem muito do que foi só declarado têm limite próprio: o declarado não aumenta o valor máximo, e o máximo do lojista sem histórico é estimado por negócios parecidos, com desconto (D16e).
- **Motivo:**
  - Ponto de partida: cada decisão parte de uma conta que se reproduz e se explica, o que facilita auditar e comparar. A IA atua na borda, onde a conta não enxerga (o texto, combinações não previstas), e cada ajuste fica justificado.
  - Recusa: o erro de recusar nunca é medido (D9), e a impressão deixada por um texto não basta para negar crédito.
  - Declarado: o lojista novo tem pouco além do que o vendedor declara, e ignorar isso recusaria quase todos. Mas, se o declarado pesasse igual a um dado da base, contar uma boa história bastaria.
- **Limitações e riscos:**
  - Sem desfecho (D9), os pesos não podem ser calibrados: são o julgamento do dono da política escrito em números. O guia diz isso.
  - Pesos fixos, se vazarem, são mais fáceis de contornar. A defesa é não entregar o motivo ao vendedor (D13).

### D16b. Política, parte 2: os critérios da nota de partida (2026-12-06)
- **Decisão:** a nota de partida (D16a) é uma só, para todo lojista, com 15 critérios em três níveis de importância:
  - **Alta:** % pago em dia; pior atraso; piora recente do pagamento; histórico com a Robbin (atraso passado já regularizado tira pontos; ótimo histórico soma, D16d); pedido ÷ compra média mensal; troca recente de sócio.
  - **Média:** tempo de relacionamento e regularidade; dependência; exposição na Robbin; prazo pedido × ciclo de venda; score do bureau.
  - **Baixa:** compra média mensal e tendência; pedido ÷ mesmo mês do ano anterior; idade do CNPJ.
  - **Depende do caso: o crédito pessoal (CPF) dos sócios.** Importância **alta** quando o lojista não tem histórico com a distribuidora, e **média** quando tem. Num MEI ou empresário individual, pessoa e empresa são quase a mesma coisa, e a importância é sempre alta.
    - **De quem:** o administrador e os sócios com participação acima de um corte (definido na parte dos cortes). Na nota entra o pior deles.
    - **Fatores:** score de crédito pessoal; restrições, protestos e processos de cobrança (pontuam contra); histórico de pagamento pessoal, com pagamentos em dia e dívidas grandes já quitadas (pontua a favor); outras empresas do sócio e se fecharam devendo (pontua contra).
  - **Fora da nota:** ticket médio por pedido (contaria de novo o que a compra média já mede) e urgência declarada (sinal fraco, D14). Os dois chegam à IA como sinais para o degrau.
  - **Dependência alta ajuda:** o histórico visto cobre quase todo o negócio do lojista, e ele tem motivo forte para pagar em dia e não perder o fornecedor.
  - **Nota baixa por falta de histórico:** para o lojista sem histórico com a distribuidora, o critério que não se aplica soma zero, e a nota sai baixa. O Python registra **explicitamente** na trilha, e mostra à IA, que a nota é baixa por falta de histórico, separando os pontos perdidos por "não se aplica" dos perdidos por sinal ruim. Se a nota é baixa por falta de histórico e não há sinal ruim, a IA tende a conceder um crédito pequeno, dentro do degrau e do teto. O parecer diz isso com todas as letras.
  Como os níveis viram pontos, as escalas e os cortes de cada critério e o valor do crédito estão nas D16c a D16e.
- **Motivo:**
  - Alta importância para o pagamento e para o tamanho do pedido: são os fatos mais difíceis de maquiar e os que mais dizem sobre a capacidade de pagar o crédito novo. A troca recente de sócio é o sinal clássico de fraude.
  - CPF: em empresa pequena, o caixa da empresa e o do dono se misturam, e quem paga mal as contas pessoais tende a pagar mal as da empresa. Para o CNPJ sem histórico, o histórico das pessoas por trás dele é muitas vezes o único disponível. Conta o pior sócio relevante porque basta um com problema.
  - Uma nota só: um único jeito de pontuar, mais fácil de auditar e comparar. O lojista novo não fica preso à falta de histórico, porque a IA recebe o princípio de conceder pouco a quem só não tem passado, e o CPF dos sócios pesa mais para ele.
- **Riscos:**
  - O lojista novo depende do degrau da IA para sair de uma nota baixa. Se o degrau não bastar, ele cai no analista ou é recusado com mais frequência do que deveria. A taxa de decisões por caminho (plano, seção 6.1) mostra isso.
  - Dado de crédito de pessoa física exige base legal na LGPD ("proteção do crédito" é uma das previstas) e, para o histórico positivo, as regras do Cadastro Positivo. A confirmar com jurídico antes de qualquer uso real. No case, os dados são fictícios.
  - Dados do CPF não podem trazer, nem por substituto, atributos proibidos da pessoa (D17).

- **Revista na D16u:** a importância alta do CPF dos sócios vale para empresa de um só sócio (MEI, empresário individual, sociedade limitada unipessoal), contado pela tabela de sócios, em vez de "MEI ou empresário individual".
- **Revista em 2026-12-08:** "dívidas grandes já quitadas" passa a ser **dívida relevante quitada**: uma negativação ou protesto baixado no bureau, de mais de R$ 1.000. Quem não tem nenhuma dívida quitada no bureau fica com "não". Motivo: o contrato pedia "dívida relevante" sem valor (risco anotado na D16u); o corte deixa de fora as dívidas pequenas, que dizem pouco sobre a capacidade de quitar. Limitação: o corte não foi calibrado (D9).

### D16c. Política, parte 3: pontos e a saída da recusa (2026-12-06)
- **Decisão:**
  1. **Pontos:** ruim tira pontos, neutro vale 0 e bom soma, e o resultado é multiplicado pelo peso do nível: alta ×3, média ×2, baixa ×1. A escala de cada critério **não é fixa nem precisa ser simétrica**: um critério pode ir de −1 a +1, outro de −2 a +1 (o ruim pesa mais do que o bom), outro de −1 a +2. A escala de cada um, quanto vale "não se aplica" nele e a conversão da soma numa nota de 0 a 100 estão na D16d.
  2. **Categorias e escada da IA:** a nota cai numa categoria de valor, e a IA sobe ou desce uma categoria (D16e). "Pedir dado" e "mandar para analista" não são degraus; vêm de gatilhos próprios (D15, D16a).
  3. **Sem garantias, por enquanto:** nenhuma decisão usa garantias (aval do sócio, recebíveis de cartão, seguro de crédito). As condições possíveis são decididas na parte das condições e do prazo.
  4. **Sair de "recusar":** a IA só sobe a partir da categoria de recusa se nenhum critério de importância alta estiver em "ruim". A nota baixa por falta de histórico pode subir; a nota baixa por atraso ou troca recente de sócio, não.
- **Motivo:**
  - Ruim tira e bom soma, então a nota mostra a direção de cada sinal. Uma escala própria por critério permite que um sinal ruim pese mais do que o bom do mesmo critério (um atraso diz mais do que um pagamento em dia), ou o contrário. "Não se aplica" pode tirar pontos quando a ausência é, ela mesma, um risco, e é decidido caso a caso, como a falta de dado (D15).
  - Garantias trazem regras próprias (formalização, execução, custo) que tornariam o case complexo demais agora.
  - Um único degrau a partir da recusa, e só sem sinal ruim forte, impede que uma boa história tire da recusa quem tem atraso ou sinal de fraude.

### D16d. Política, parte 4: escala e cortes de cada critério (2026-12-06)
- **Decisão:** cada critério tem a sua escala, os seus cortes e o seu valor para "não se aplica". O peso do nível (D16b) multiplica o valor.

| Critério (peso) | Escala | Bom | Neutro (0) | Ruim | Não se aplica |
|---|---|---|---|---|---|
| % pago em dia, 12 meses, em valor (×3) | −2 a +1 | +1: 95% ou mais | 80% a 95% | −2: menos de 80% | −1 (sem histórico) |
| Pior atraso, 12 meses (×3) | −2 a +1 | +1: nenhum atraso | atraso de 1 a 29 dias | −2: atraso grave (30+) ou inadimplência | −1 (sem histórico) |
| Piora recente, 3 meses × 12 meses (×3) | −2 a 0 | (melhorar não soma) | estável ou melhorou | −2: % pago em dia caiu 10 pontos ou mais, ou atraso recente maior que o pior anterior | 0 (menos de 6 meses de histórico) |
| Histórico com a Robbin (×3) | −2 a +2 | +2: ótimo histórico, três ou mais créditos pagos, todos em dia; +1: teve crédito e nunca atrasou | um atraso leve, ou atraso grave há mais de 12 meses | −2: atraso grave nos últimos 12 meses, ou dois ou mais atrasos | 0 (nunca teve crédito na Robbin) |
| Pedido ÷ compra média mensal (×3) | −2 a +1 | +1: até 1,2× | de 1,2× a 2× | −2: mais de 2× (pedido "fora do normal") | −1 (sem histórico) |
| Troca recente de sócio (×3) | −2 a 0 | (ausência não soma) | há mais de 12 meses ou nunca | −1: de 6 a 12 meses; −2: nos últimos 6 meses | não se aplica não ocorre: dado de cadastro |
| CPF dos sócios relevantes, o pior deles (×3 sem histórico ou MEI; ×2 com histórico) | −2 a +2 | +2: score alto e dívidas grandes já quitadas | sem restrição, score médio | −2: restrição, protesto ou processo ativo, empresa anterior fechada devendo, ou score baixo | (falta de dado: D15) |
| Tempo de relacionamento e regularidade (×2) | −1 a +1 | +1: 12 meses ou mais e ativo em 75% ou mais dos meses | 6 a 12 meses, ou ativo em 50% a 75% | −1: ativo em menos de 50% dos meses | −1 (novo na distribuidora) |
| Dependência (×2) | 0 a +1 | +1: 60% ou mais das compras do tipo | abaixo de 60% (não tira, só não ajuda) | — | 0 (sem dado) |
| Exposição na Robbin ÷ compra média mensal (×2) | −2 a +1 | +1: até 1× | de 1× a 3× | −2: mais de 3× | 0 (sem histórico) |
| Prazo pedido × ciclo de venda (×2) | −1 a +1 | +1: vence depois do giro do estoque | vence até 15 dias antes | −1: vence mais de 15 dias antes | 0 (sem dado de giro) |
| Score do bureau da empresa (×2) | −2 a +1 | +1: terço superior da escala da base | terço do meio | −2: terço inferior | (falta de dado: D15) |
| Tendência da compra, 6 meses × 6 anteriores (×1) | −1 a +1 | +1: subiu 10% ou mais | variação de até 10% | −1: caiu 20% ou mais | 0 (sem histórico) |
| Pedido ÷ mesmo mês do ano anterior (×1) | −1 a +1 | +1: até 1,2× | até 2× | −1: mais de 2× | 0 (menos de 12 meses) |
| Idade do CNPJ (×1) | −1 a +1 | +1: mais de 3 anos | de 1 a 3 anos | −1: menos de 12 meses | não ocorre: dado de cadastro |

- **Cortes de definição (D14):** "novo na distribuidora" é menos de 6 meses de relacionamento; "CNPJ novo" é menos de 12 meses; "novo na Robbin" é nunca ter tido crédito nela. Pedido "fora do normal" é mais de 2× a compra média mensal. Sócio relevante é o administrador ou quem tem 20% ou mais do capital.
- **Da soma à nota:** a soma com tudo neutro vale **50**. Pontos negativos vão de 0 a 50, em proporção ao mínimo possível; pontos positivos vão de 50 a 100, em proporção ao máximo possível. O mínimo e o máximo são somados a partir das escalas e dos pesos que valem naquele caso.
- **Motivo:**
  - Escalas assimétricas: no pagamento e no pedido, o sinal ruim diz mais do que o bom (um atraso grave pesa mais do que um ano em dia). Piora recente e troca de sócio só tiram: a ausência delas é o normal, não um mérito. Dependência só ajuda (D16b). O CPF e o histórico com a Robbin vão até +2 porque um ótimo histórico de crédito é o sinal positivo mais forte para quem não tem histórico com a distribuidora.
  - "Não se aplica" vale −1 nos três critérios que mais dependem de histórico com a distribuidora (pagamento, pior atraso, tamanho do pedido) e no relacionamento, e 0 nos outros. Com isso, um lojista novo com tudo bom no que se aplica a ele fica perto de 50: o Python propõe a categoria de 50%, sobre um valor máximo estimado por negócios parecidos e com desconto (D16e).
  - Neutro em 50: com escalas assimétricas, a conta linear poria "tudo neutro" em cerca de 65, e as categorias (D16e) deixariam de fazer sentido.
- **Limitação:** nenhum corte foi calibrado com desfecho (D9). São o julgamento do dono da política e podem ser revistos olhando o conjunto de desenvolvimento, nunca o de demonstração (D8).
- **Revista na D16m e na D16n:** entram o crescimento depois de créditos anteriores (baixa) e, nos casos de borda com autorização, três critérios de capacidade de pagar; critério sem autorização fica fora da soma e do mínimo e do máximo.
- **Revista na D16u:** o score (da empresa e dos sócios) é convertido para uma escala de 0 a 1000 no de-para (D26), e os terços são dessa escala, valha o bureau que valer.

### D16e. Política, parte 5: o valor do crédito (2026-12-06)
- **Decisão:** a nota não escolhe mais o tipo de decisão; ela diz quanto de um valor máximo o lojista recebe.
  1. **Valor máximo:** o que o lojista teria na melhor categoria da nota. É o que ele compra para repor o estoque uma vez: **compras mensais × duração do ciclo de giro, em meses.**
     - **Compras mensais:** as compras totais do lojista, em todos os fornecedores, só se confirmadas (compras na distribuidora ÷ dependência verificada, D14). Sem confirmação, só as compras na distribuidora. O que o vendedor declara não aumenta o máximo.
     - **Lojista sem histórico com a distribuidora:** compras mensais estimadas a partir de negócios parecidos (mesmo tipo de lojista, na base inteira, sem região, D16q; com histórico até a data do pedido; vale a mediana deles), com uma **taxa de desconto**, parâmetro da política. Sem negócios parecidos suficientes, vale a D15.
     - **Ciclo de giro:** o intervalo médio entre as compras na distribuidora (quem repõe a cada 30 dias gira em cerca de 30 dias), por categoria de produto (D16h). Sem histórico, o intervalo dos negócios parecidos (D16h).
     - **Receita estimada e escala:** compras mensais × (1 + margem do setor, premissa P3: 42,8%, D16h). Mostra o porte do lojista no parecer e ajuda a responder se ele consegue pagar (pergunta 12).
  2. **Categorias da nota** (no lugar das faixas de decisão):

| Nota | Fração do valor máximo |
|---|---|
| 80 a 100 | 100% |
| 60 a 79 | 75% |
| 50 a 59 | 50% |
| 40 a 49 | 25% |
| 0 a 39 | 0 (recusar) |

  3. **Teto e valor permitido:** teto = valor máximo × fração da categoria. Ele é comparado com a exposição (D14): valor permitido = teto − (saldo devedor na Robbin + limites dados e não usados).
  4. **A decisão sai do valor:** pedido até o permitido, **aprovar**; pedido acima, **aprovar uma parte** (o permitido); permitido zero ou negativo, **recusar**. "Aprovar com condição" deixa de ser degrau: passa a ser um acréscimo possível a aprovar ou aprovar uma parte (próxima parte). "Pedir dado" e "mandar para analista" continuam com gatilhos próprios.
  5. **A IA e o valor:** a IA sobe ou desce uma categoria (D16a, D16c) e pode propor um valor **menor** que o permitido, nunca maior, com justificativa. Valor final = o menor entre a proposta da IA e o permitido calculado pelo Python.
- **Motivo:**
  - O crédito do case é para repor estoque, então o seu tamanho natural é o que o lojista compra num ciclo de giro. O valor acompanha a escala do negócio, e a nota decide quanto dessa escala ele merece.
  - As categorias não facilitam: abaixo de 40, nada; até 59, no máximo metade.
  - Compras não confirmadas não são extrapoladas: estimar o total a partir de uma dependência não verificada inflaria o máximo com um número frágil.
  - Negócios parecidos dão ao lojista novo um tamanho realista sem depender do que o vendedor declara; o desconto cobre a incerteza de não conhecê-lo.
  - A IA só pode reduzir o valor: os números saem do Python, e a IA pode ser mais cautelosa, nunca mais generosa.
- **Riscos e limitações:**
  - Um lojista grande que compra pouco da distribuidora, sem dependência confirmada, recebe um máximo pequeno.
  - "Parecido" é só pelo tipo de lojista: nenhuma região entra, o que também evita que o lugar funcione como substituto de atributo proibido (D17).
  - Os negócios parecidos são lidos só até a data do pedido e só no mesmo conjunto da base (D8, D9).
  - Margem do setor e a leitura do intervalo entre compras como giro são premissas (P3, P4); taxa de desconto e categorias são julgamento de política, sem calibração (D9).
- **Revista na D16h:** o ciclo de giro passa a ser por categoria de produto, para todos os lojistas; sem histórico, ele vem dos negócios parecidos, e não de um giro padrão do setor.
- **Revista na D29:** o teto passa a ser o total do nível de confiança: o teto de um pagamento só (valor máximo × fração) × o multiplicador do nível (alta 2, média 1,5, baixa e sinal de fraude 1), sem passar da parcela máxima × as parcelas do nível, e nunca abaixo do teto de um pagamento só. O valor permitido sai dele como antes, e o valor final é pago em parcelas.

### D16f. Política, parte 6: condições e prazo (2026-12-06)
- **Decisão:**
  1. **Condições possíveis** (sem garantias, D16c):
     - **liberação em partes:** metade do valor agora, o resto depois do primeiro pagamento em dia;
     - **escada de limite:** o crédito fica marcado como degrau, e no próximo pedido do lojista o valor permitido não passa de um múltiplo do último crédito pago em dia (o múltiplo é parâmetro da política, a escolher).
  2. **Quem põe as condições:** o Python põe as obrigatórias, e a IA pode acrescentar outra da lista, com justificativa, nunca tirar. Obrigatória desde já: **liberação em partes** para o lojista sem histórico com a distribuidora e para a categoria de 25% (D16e).
  3. **Prazo máximo:** o ciclo de giro do lojista (o ciclo efetivo, D16h) + 15 dias de folga, sem passar de **90 dias**.
  4. **Prazo pedido acima do máximo:** o crédito sai com o prazo máximo. Isso é a regra do prazo, não uma condição. A nota não é recalculada: vale a do pedido original, que é a mais conservadora.
- **Motivo:**
  - Liberação em partes limita a perda a metade se o lojista não pagar o primeiro vencimento, e mostra cedo quem paga. Por isso é obrigatória onde a incerteza é maior.
  - A escada cria o histórico que falta (pergunta 22) sem apostar alto: o lojista sobe à medida que paga.
  - A IA só acrescenta condição pela mesma razão por que só reduz valor (D16e): ela pode ser mais cautelosa que a conta, nunca mais generosa.
  - Prazo casado com o giro: o crédito vence depois que o lojista vende o estoque que comprou, e o pagamento sai da venda. O teto de 90 dias segue o prazo médio de cerca de três meses citado em entrevista pública da Robbin (premissa P6).
- **Consequência:** "aprovar com condição" (D13) passa a querer dizer aprovar, ou aprovar uma parte, com liberação em partes ou escada de limite.
- **Revista na D29:** o prazo vira o cronograma de parcelas do nível de confiança, até 120 dias. O prazo máximo (ciclo + 15 dias, até 90) vale só para o pagamento único dos casos com sinal de fraude, e o prazo pedido deixa de limitar a oferta (o item 4 vale só para o pagamento único). Na liberação em partes, cada parte é uma parcela: metade agora, paga em 30 dias; a outra metade depois desse pagamento em dia, paga em 60.

### D16g. Política, parte 7: regras duras e parâmetros (2026-12-06)
- **Decisão:**
  1. **Regras duras de recusa**, além da D23. Python, sem IA, conferidas antes de qualquer agente e válidas mesmo com a IA fora (D25). O vendedor recebe só "não aprovado" (D13):
     - **CNPJ irregular:** baixado, inapto ou suspenso no cadastro público;
     - **atraso grave com a distribuidora:** pagamento à distribuidora vencido há 30 dias ou mais e não pago no momento do pedido;
     - **restrição ativa no CNPJ:** a empresa está negativada ou tem protesto ativo no momento do pedido (o CPF dos sócios continua só na nota, D16b).
  2. **Nenhuma regra dura manda para o analista.** A decisão "mandar para analista" continua existindo nos caminhos já decididos (D16a, C25, estado inválido, orçamento da análise).
  3. **Parâmetros:**
     - negócios parecidos (D16e): desconto de **50%** sobre a mediana, com pelo menos **10** negócios parecidos; com menos, o pedido vai para o analista (D15);
     - escada de limite (D16f): no próximo pedido, o valor permitido não passa de **1,5×** o último crédito pago em dia.
- **Motivo:**
  - As três recusas são fatos difíceis de maquiar e que nenhum sinal bom compensa: uma empresa que não pode operar, um lojista que já não paga o próprio fornecedor e uma empresa com cobrança formal em aberto.
  - Sem regras que mandam direto ao analista, a IA julga também os casos de combinação suspeita, dentro das travas; o analista fica para quando o fluxo não consegue decidir.
  - O desconto de 50% e o mínimo de 10 parecidos protegem contra superestimar o tamanho de quem não se conhece. A escada de 1,5× faz o limite crescer com cautela.
- **Limitação:** os números não foram calibrados (D9) e podem ser revistos olhando o conjunto de desenvolvimento.
- **Revista na D22:** em produção, a regra de atraso grave com a distribuidora não bate se o vendedor mandar comprovante de pagamento e a IA o aceitar.
- **Revista em 2026-12-08:** na restrição ativa no CNPJ, **negativação** é pendência financeira com empresas (PEFIN), restrição financeira com bancos (REFIN) ou cheque sem fundo, ativos na data do pedido. O protesto continua à parte; ação judicial não conta. Motivo: as três são as restrições financeiras dos cadastros de inadimplentes; a ação judicial é um processo em andamento, não uma restrição de crédito.

### D16h. Política, parte 8: giro por produto e margem do setor (2026-12-07)
- **Decisão:**
  1. **Ciclo de giro por categoria de produto, para todos os lojistas.** Cada compra traz a categoria do produto; a lista de categorias está na D16s. O ciclo de uma categoria é o intervalo médio entre as compras dela.
  2. **Lojista com histórico:** valor máximo = soma, por categoria, de (compras mensais na categoria × ciclo da categoria, em meses). Categoria com poucas compras usa o intervalo geral do lojista; quantas são "poucas" é parâmetro da política.
  3. **Lojista sem histórico:** os negócios parecidos (D16e) dão, por categoria, as compras mensais medianas e o intervalo mediano entre compras, com o desconto de 50% (D16g). O mínimo de 10 parecidos vale por categoria; abaixo dele, vale a D15.
     - **Mistura de produtos:** a do pedido (os produtos que o vendedor diz que o lojista vai comprar), com limite. Máximo pela mistura do pedido = compras mensais medianas dos parecidos × soma, por categoria, de (parte da categoria no pedido × ciclo da categoria). O máximo nunca passa o calculado com a mistura típica dos parecidos.
     - Pedido sem os produtos: vale a mistura típica dos parecidos.
  4. **Ciclo efetivo:** valor máximo ÷ compras mensais. É ele que entra no prazo máximo (D16f) e no critério "prazo pedido × ciclo de venda" (D16d).
  5. **Margem do setor (P3): 42,8%.** Taxa de margem de comercialização (margem ÷ custo das mercadorias) do grupo 45.3, "Comércio de peças e acessórios para veículos", na Pesquisa Anual de Comércio 2024 do IBGE (tabela 10645 do SIDRA). Atualizada a cada edição nova.
- **Motivo:**
  - Produtos giram em velocidades diferentes. Um ciclo único faz o pneu, que vende devagar, e o filtro, que vende rápido, parecerem iguais; por categoria, o máximo acompanha o que o lojista de fato compra.
  - Não existe um giro do setor na forma que a D16e precisa. O IBGE mede quanto tempo o estoque fica parado (no grupo 45.3, em 2024, cerca de 182 dias: estoque médio ÷ custo das mercadorias vendidas), não o intervalo entre reposições; usar esse número daria ao lojista novo um máximo de seis meses de compras. O intervalo entre compras dos parecidos mede a mesma coisa que o ciclo de quem tem histórico.
  - A mistura do pedido descreve o que o crédito vai comprar. O limite pela mistura dos parecidos mantém a regra de que o declarado não aumenta o máximo (D16e).
  - Margem: o dado oficial mais recente. A série de 2018 a 2024 fica entre 40,7% e 46,2%.
- **Consequências:**
  - O contrato de dados (fase 2) pede a categoria do produto em cada compra e, quando houver, os produtos do pedido com o valor de cada um.
  - Na porta A, a camada de entrada tira os produtos do texto do vendedor, com a fonte "declarado pelo vendedor".
  - A premissa P4 deixa de ser um número do setor e passa a ser a leitura do intervalo entre compras como tempo de venda.
- **Riscos e limitações:**
  - A margem do IBGE junta atacado e varejo de peças e pneus; a do pequeno varejista pode ser outra. Ela entra só na receita estimada, não no valor máximo.
  - O intervalo entre compras só se parece com o tempo de venda se o lojista repõe quando vende. Quem compra para estocar (promoção, pneu antes da época de chuva) tem intervalo maior que o giro real.
  - O vendedor pode puxar a mistura do pedido para produtos lentos para aumentar o máximo; o limite pela mistura dos parecidos impede passar dela.
  - Mais categorias significam menos compras em cada uma; no lojista pequeno, o intervalo por categoria fica frágil. Por isso o intervalo geral quando há poucas compras.
- **Revista em 2026-12-08 (depois do perfil do conjunto de desenvolvimento): "poucas compras" são até 10.**
  - **Decisão:** uma categoria com até 10 compras nos 12 meses antes do pedido (compras não canceladas, contadas pelo código da compra) usa o intervalo geral do lojista; com 11 ou mais, o ciclo próprio.
  - **Motivo:** com 10 compras há 9 intervalos; com menos, a média fica instável, e um intervalo atípico muda muito o resultado. No conjunto de desenvolvimento, o corte atinge 34,6% dos pares pedido × categoria, mas só 10,4% do valor comprado: as categorias afetadas pesam pouco no valor máximo. Em 46 das 67 categorias afetadas que têm intervalo próprio, o intervalo geral é mais curto, o que dá um máximo menor (mais conservador).
  - **Risco:** num lojista que compra poucas vezes uma categoria lenta (pneu agrícola, por exemplo), o intervalo geral, puxado pelas categorias rápidas, encurta o ciclo daquela categoria. O efeito é reduzir o máximo, não aumentá-lo.

### D16i. Política, parte 9: sinais de fraude do cadastro público (ideia 3) (2026-12-07)
- **Decisão:** três fatos do cadastro público entram como **sinais de fraude**, sem pontos na nota. Cada um vai ao agente de Fraude como fato calculado pelo Python e sobe a escada para o modelo mais forte (C13b):
  1. **Atividade × compras:** nenhuma atividade do CNPJ, principal ou secundária, é de comércio ou reparação de veículos, peças ou pneus, e ele compra da distribuidora.
  2. **Mudança recente no cadastro:** razão social, endereço da empresa, atividade ou capital social alterados nos 6 meses antes do pedido.
  3. **Compras acima do teto do regime:** as compras dos 12 meses antes do pedido (na distribuidora, ou totais se confirmadas, D16e) passam do faturamento máximo permitido ao regime do CNPJ: MEI, R$ 81 mil por ano; Simples Nacional, R$ 4,8 milhões por ano (Lei Complementar 123/2006, arts. 18-A e 3º).
  - Ficam de fora: capital social (não diz nada sobre pagar) e outros CNPJs do mesmo grupo (exigiria ligar empresas na base e mudaria a exposição, D14).
- **Motivo:**
  - Os três vêm de registro oficial, existem na hora do pedido, custam uma consulta de cadastro e não usam atributo proibido (filtros de `docs/ideias.md`).
  - Sozinhos, não separam bom de mau pagador: uma empresa pode mudar de endereço por bons motivos. Por isso não dão pontos; servem para o agente de Fraude olhar com mais cuidado, num modelo mais forte.
  - Compra acima do teto do regime é impossível sem irregularidade: quem compra mais do que pode faturar está vendendo sem nota, usando o CNPJ de outro ou comprando para outra pessoa.
- **Consequências:** o contrato de dados (fase 2) pede as atividades do CNPJ (principal e secundárias), o regime tributário e o histórico de alterações do cadastro, com data. A lista de atividades que contam como "veículos, peças ou pneus" fica na camada semântica.
- **Riscos e limitações:**
  - Os limites legais foram conferidos em fontes secundárias; o texto em vigor da Lei Complementar 123/2006 é conferido antes da fase 6 (motor). Se a lei mudar, o valor muda na configuração.
  - Atividade cadastrada errada é comum em empresa pequena; o sinal pede olhar, não recusa.

### D16j. Política, parte 10: experiência verificada no setor (ideia 4) (2026-12-07)
- **Decisão:** a experiência dos sócios no setor entra como **sinal à IA**, sem pontos na nota. O Python marca o fato quando um sócio relevante (D16d) tem ou teve outra empresa de comércio ou reparação de veículos, peças ou pneus aberta há 3 anos ou mais, ativa ou fechada sem dívida. O que o vendedor declara sobre experiência não conta. A IA pode usar o fato para subir uma categoria (D16a), dentro das travas, principalmente no CNPJ novo.
- **Motivo:** em empresa pequena, a empresa é o dono. Um CNPJ novo de quem tem anos no setor é "empresa nova de gente conhecida", não um desconhecido. Só a experiência verificada no cadastro conta, porque a declarada é fácil de exagerar.
- **O resto da ideia 4 já estava na política:** troca recente de sócio e empresas anteriores fechadas devendo (D16b), protestos e processos dos sócios (critério do CPF, D16b), negativação e protesto da empresa (D16g).
- **Consequência:** o contrato de dados (fase 2) pede, para cada sócio relevante, as outras empresas dele, com atividades, data de abertura, situação e se fecharam devendo.
- **Risco:** a experiência pode ter sido num negócio pequeno e diferente; por isso é sinal para a IA, não ponto.

### D16k. Política, parte 11: sinais da relação com a distribuidora (ideia 5) (2026-12-07)
- **Decisão:** quatro sinais do histórico com a distribuidora, sem pontos na nota:
  1. **Cliente dormente que volta** (sinal de fraude): 6 meses ou mais sem comprar antes do pedido.
  2. **Mix novo no pedido** (sinal de fraude): mais da metade do valor do pedido em categorias de produto que o lojista nunca comprou da distribuidora (categorias da D16h).
  3. **Endereço de entrega novo** (sinal de fraude): a entrega deste pedido vai para um endereço nunca usado antes pelo lojista.
  4. **Devoluções e garantias altas** (sinal à IA): valor devolvido ou em garantia ÷ valor comprado, nos 12 meses antes do pedido, acima de 10%. A IA pode descer uma categoria, com justificativa.
  - Sinal de fraude vai ao agente de Fraude como fato calculado pelo Python e sobe a escada (C13b). A troca de vendedor fica para a ideia 12.
- **Motivo:**
  - São comportamento, não cadastro: mais difíceis de maquiar, e o dado é da própria distribuidora, a primeira camada de risco do modelo do case.
  - Nenhum deles separa sozinho bom de mau pagador: o dormente pode ser um cliente reconquistado, o mix novo pode ser uma mudança de negócio, o endereço novo pode ser uma loja nova. Por isso pedem olhar com mais cuidado, num modelo mais forte, e a pergunta ao vendedor pede o fato sem sugerir a resposta (D13).
  - Devolução alta indica dificuldade de vender o estoque ou fraude de garantia; pesa no julgamento da IA, sem decidir sozinha.
- **Consequências:** o contrato de dados (fase 2) pede o endereço de entrega de cada pedido, as devoluções e garantias com valor e data, e as categorias de produto do pedido (D16h). Os pares devolução × cancelamento × garantia e endereço da empresa × endereço de entrega viram termos na camada semântica.
- **Riscos:**
  - O mix do pedido é declarado pelo vendedor; ele pode não informar os produtos. Sem os produtos, o sinal não é calculado (D15).
  - Os cortes (6 meses, metade do valor, 10%) são julgamento de política, sem calibração (D9).
- **Revista em 2026-12-08:** o endereço de entrega é comparado pelo CEP (D26 revista, item 21). Cada sistema escreve a rua e o número de um jeito, e o mesmo endereço nunca batia. Limite: dois endereços no mesmo CEP contam como o mesmo, e uma entrega na mesma rua com outro número não liga o sinal.

### D16l. Política, parte 12: sinais do pagamento visto de perto (ideias 6 e 7) (2026-12-07)
- **Decisão:** três **sinais à IA**, sem pontos na nota:
  1. **Folga de pagamento caindo:** a folga é quantos dias antes do vencimento o lojista paga, em média, ponderada pelo valor. Se a folga dos 3 meses antes do pedido é 5 dias ou mais menor que a dos 12 meses, ele ainda paga em dia, mas está apertando.
  2. **Renegociação recente:** renegociou um pagamento ou teve boleto reemitido com a distribuidora ou com a Robbin nos 12 meses antes do pedido.
  3. **Consultas de outros credores:** 3 ou mais consultas ao CNPJ por outros credores nos 30 dias antes do pedido, segundo o bureau. Consultas da própria Robbin não contam.
  - A IA pode usar cada sinal para descer uma categoria, com justificativa (D16a).
  - Ficam de fora: mudança na forma de pagar (sinal fraco, fácil de explicar por motivo bom) e o aperto no mesmo mês do ano anterior (complexo, pouco ganho).
- **Ideia 7:** já estava coberta pela política (pedido ÷ compra média mensal, pedido ÷ mesmo mês do ano anterior e prazo pedido × ciclo de venda, D16d; valor máximo de um ciclo de giro, D16e e D16h; finalidade e urgência, D14). Nada muda: o prazo curto continua tirando ponto. A sazonalidade do setor fica de fora, porque exigiria dado de fora da base.
- **Motivo:**
  - A piora recente (D16d) olha atraso; a folga olha quem ainda está em dia, que é onde a falta de caixa aparece primeiro.
  - Renegociação e muitas consultas em pouco tempo são sinais clássicos de aperto. Sozinhos, têm explicação inocente (uma renegociação por erro de boleto, consultas de uma cotação de financiamento); por isso pesam no julgamento da IA, sem pontos.
- **Consequências:** o contrato de dados (fase 2) pede a data de cada pagamento (já pedida), as renegociações e reemissões com data, e as consultas de bureau ao CNPJ com data e tipo de consulente. Os pares pagamento parcial × renegociação e folga × atraso viram termos na camada semântica.
- **Riscos:** os cortes (5 dias, 3 consultas em 30 dias) são julgamento de política, sem calibração (D9). Consultar o bureau sobre consultas pode ter custo à parte.

### D16m. Política, parte 13: capacidade de pagar com autorização, nos casos de borda (ideias 8 e 9) (2026-12-07)
- **Decisão:**
  1. **Quando:** nos casos de borda, o fluxo pede ao vendedor que o lojista autorize a consulta de dados financeiros. Borda é: nota a 5 pontos ou menos de um corte de categoria; nota baixa por falta de histórico; ou categoria de recusa com saída possível (os mesmos sinais 2 e 4 da escada, C13b).
  2. **O que se pede, de uma vez:** agenda de recebíveis de cartão; dívida no sistema financeiro (SCR, do Banco Central); Open Finance da conta da empresa; notas fiscais de entrada. A pergunta pede a autorização, sem dizer o que ajudaria (D13).
  3. **Espera:** a análise pausa em FALTA_DADO por até 4 horas (D3). Se o lojista não autoriza ou não responde, a análise **segue com o que tem**, sem pesar contra; a trilha registra.
  4. **Com a autorização, três critérios novos** entram na nota, e o Python recalcula a nota e a categoria antes dos agentes:

| Critério (peso) | Escala | Bom | Neutro (0) | Ruim |
|---|---|---|---|---|
| Venda em cartão ÷ compras totais, 3 meses (×2) | −1 a +1 | +1: 1,0× ou mais | de 0,5× a 1,0× | −1: abaixo de 0,5× |
| Dívida no sistema financeiro ÷ receita estimada de 12 meses (×3) | −2 a +1 | +1: até 20% e nada vencido | de 20% a 60%, nada vencido | −2: acima de 60%, ou dívida vencida há 30 dias ou mais |
| Folga de caixa: saldo médio da conta, 3 meses ÷ valor pedido (×2) | −1 a +1 | +1: 50% ou mais | de 10% a 50% | −1: abaixo de 10% |

     - **Compras totais** = compras mensais na distribuidora ÷ dependência verificada pelas notas fiscais (D14). Sem as notas fiscais, o critério da venda em cartão não é calculado.
     - Sem as notas fiscais, a dívida no sistema financeiro conta só pela parte vencida (−2 se há dívida vencida há 30 dias ou mais; senão 0), e a razão dívida ÷ receita não é calculada.
     - As notas fiscais também tornam a dependência **verificada**, o que libera usar as compras totais no valor máximo (D16e).
  5. **Critério sem autorização fica fora da soma** e do mínimo e do máximo da conversão em nota (D16d): neutro de verdade, sem diluir a nota dos outros critérios.
- **Motivo:**
  - O histórico com a distribuidora diz se ele paga a ela; a capacidade diz se ele aguenta pagar mais isto, olhando o resto da vida financeira (pergunta 12).
  - Pedir autorização em todo pedido deixaria o crédito lento. Na borda, o dado a mais pode mudar a categoria e o valor, e é onde ele vale a espera.
  - Não autorizar não pesa: pedir os dados não pode virar armadilha para quem só não quer abri-los.
  - A venda em cartão é comparada com as compras totais, e não com as compras na distribuidora, porque a distribuidora vê só uma parte das compras (dependência). Sem a dependência verificada, a comparação misturaria duas coisas diferentes.
  - Dívida alta ou vencida no sistema financeiro é o sinal mais direto de que o caixa não aguenta mais uma parcela; por isso peso alto.
- **Consequências:**
  - O contrato de dados (fase 2) separa os campos que só podem ser lidos com autorização (recebíveis, SCR, Open Finance, notas fiscais). Na demonstração, o terminal pergunta se o lojista autoriza, e o programa só lê esses campos depois do "sim".
  - Premissa P7: a Robbin consegue esses dados em até 4 horas depois da autorização.
- **Riscos e limitações:**
  - A venda em cartão mostra só parte das vendas (o resto é dinheiro e Pix); o corte de 0,5× tenta não punir quem vende pouco em cartão, mas pode punir.
  - Sem as notas fiscais, a receita estimada usaria só as compras na distribuidora (D16e), e a dívida ÷ receita sairia maior do que é para quem depende pouco dela. Por isso, sem elas, só a dívida vencida conta.
  - Dado de conta bancária e do SCR pede base legal e consentimento (LGPD, Open Finance); a confirmar com jurídico num uso real. No case, os dados são fictícios.
  - Os cortes não foram calibrados (D9).

### D16n. Política, parte 14: crescimento depois de créditos anteriores (ideia 10) (2026-12-07)
- **Decisão:** critério novo na nota, importância baixa (×1), escala de −1 a +1. Para cada crédito anterior do lojista na Robbin com pelo menos 6 meses entre ele e o pedido: compras na distribuidora nos 6 meses depois ÷ 6 meses antes; vale a média dos créditos. **+1:** cresceu 10% ou mais; **0:** variou menos de 10%; **−1:** caiu 20% ou mais. **Não se aplica (0):** nunca teve crédito na Robbin, ou nenhum crédito com 6 meses antes do pedido.
- **Motivo:** liga a decisão ao benefício de conceder: quem cresceu depois do crédito usou o crédito para vender mais, não para tapar buraco. Peso baixo porque o crescimento pode ser coincidência (uma loja concorrente fechou). Usa só o histórico até a data do pedido: não é desfecho (D9).
- **Risco:** o corte de 10% e a janela de 6 meses não foram calibrados (D9).

### D16o. Política, parte 15: lojistas ligados (ideia 11) (2026-12-07)
- **Decisão:** **sinal de fraude**, sem pontos: o lojista tem sócio, telefone ou conta bancária da empresa em comum com outro lojista que tem atraso grave ou inadimplência (D14) até a data do pedido. Vai ao agente de Fraude e sobe a escada (C13b).
  - Ficam de fora: inadimplência da rua ou do bairro (pune pelo lugar e funciona como substituto proibido, D17), endereço em comum (dividir endereço num centro comercial é normal) e indicação (não há dado).
- **Motivo:** fraude organizada usa vários CNPJs com os mesmos donos ou contatos, e a quebra de um costuma arrastar os ligados. Sócio, telefone e conta em comum são ligações fortes; endereço não.
- **Consequências:** o contrato de dados (fase 2) pede, para todos os lojistas da base, sócios, telefones e contas bancárias da empresa, para ligá-los. A ligação usa só o histórico até a data do pedido e só o mesmo conjunto da base (D8, D9).
- **Risco:** um telefone ou contador compartilhado pode ligar empresas sem relação; o sinal pede olhar, não recusa.

### D16p. Política, parte 16: o histórico do vendedor (ideia 12) (2026-12-07)
- **Decisão:** dois usos do histórico do vendedor da distribuidora, sem pontos na nota:
  1. **Precisão do vendedor:** se ele tem 10 ou mais pedidos anteriores e, em 30% ou mais deles, o que declarou foi desmentido pela base, o que ele declara neste pedido deixa de contar a favor (D16a).
  2. **Carteira do vendedor** (sinal à IA): se ele trouxe 10 ou mais clientes e 20% ou mais deles têm atraso grave ou inadimplência até a data do pedido, a IA recebe o fato e pode descer uma categoria, com justificativa.
- **Motivo:** a informação da porta A passa pelo vendedor, que ganha com a venda enquanto o risco é de outro. A precisão tira peso da palavra dele, sem punir o lojista. A carteira mostra se os clientes que ele traz costumam pagar. Como o motivo não vai ao vendedor (D13), ele não sabe que o histórico pesa, o que protege o sinal.
- **Consequências:** o contrato de dados (fase 2) pede o vendedor de cada pedido e de cada cliente (quem trouxe), e o que foi declarado em cada pedido anterior, com a fonte. Os termos vendedor que trouxe o cliente × vendedor que fez o pedido entram na camada semântica.
- **Riscos:**
  - A carteira pode refletir a região que o vendedor atende, não ele: funciona como substituto do lugar (D17). Por isso é sinal à IA, sem pontos, e o juiz confere se o parecer não usa a região como motivo.
  - Poucos pedidos ou clientes por vendedor não dão histórico confiável; abaixo de 10, nada se calcula.
  - Os cortes não foram calibrados (D9).

### D16q. Política, parte 17: momento da economia, sem geografia (ideias 2 e 13) (2026-12-07)
- **Decisão:** quando o momento da economia é ruim, o **teto** da categoria é multiplicado por **0,8** (D16e). A nota não muda. Basta um indicador ruim; mais de um não acumula. Os indicadores são **nacionais**, lidos na data do pedido:
  1. **Vendas do setor caindo:** vendas do varejo de veículos, motos, partes e peças no Brasil (IBGE, Pesquisa Mensal de Comércio), 12 meses até o pedido × 12 anteriores, caíram 5% ou mais;
  2. **Juros subindo:** a Selic (Banco Central) está 2 pontos ou mais acima da de 12 meses antes;
  3. **Inadimplência das empresas subindo:** a inadimplência do crédito às empresas (Banco Central) está 1 ponto ou mais acima da de 12 meses antes.
  - As séries são **públicas e reais**, buscadas na fonte oficial e guardadas com a data da consulta e a impressão digital (C18). Este repositório não cria esses dados.
  - **Nada ligado à geografia entra:** nem emergência ou evento regional, nem indicador de estado ou município, nem região nos negócios parecidos (D16e). O calendário também fica de fora.
- **Motivo:**
  - Num mesmo dia, o momento é igual para todos os lojistas: não diz quem é bom pagador, e por isso não mexe na nota. Mas diz quanto arriscar: com juros e inadimplência subindo e o setor vendendo menos, o mesmo lojista tem menos folga para pagar. O desconto no teto reduz a exposição sem recusar ninguém por causa da data.
  - Indicadores nacionais são iguais para toda a base, simples de buscar e de conferir. O que é geográfico exigiria localizar cada lojista e poderia funcionar como substituto do lugar (D17).
- **Consequências:**
  - As datas dos pedidos na base precisam ser datas reais do passado, cobertas pelas séries; o contrato de dados (fase 2) diz isso.
  - A pipeline (fase 5) ganha a busca das três séries públicas, com fonte e data.
  - Premissa P8.
- **Riscos:**
  - A série nacional pode não refletir o momento do setor de autopeças e pneus de um lugar específico.
  - Os cortes (5% de queda, 2 pontos de juros, 1 ponto de inadimplência) não foram calibrados (D9).

- **Revista na D16u:** as séries mensais (vendas do setor e inadimplência das empresas) são lidas no mês que fica 3 meses antes do pedido, porque só são publicadas semanas depois do mês a que se referem; usar o mês do pedido seria usar dado do futuro (D9). A Selic, diária, vale na data do pedido. Com isso, as datas dos pedidos da base vão de junho de 2012 em diante.
- **Revista na fase 5 (2026-12-08): as séries exatas.**
  - **Vendas do setor:** o **índice de volume** de vendas, sem ajuste sazonal, do varejo de veículos, motos, partes e peças (IBGE, Pesquisa Mensal de Comércio, tabela 8883 do SIDRA: variável 7169, tipo de índice 56736, atividade 103159). Volume, e não receita nominal, porque a receita sobe com a inflação mesmo quando o setor vende menos, e o corte de 5% é sobre o que o setor deixou de vender. Sem ajuste sazonal basta, porque a conta soma 12 meses inteiros contra os 12 anteriores, e as estações se cancelam.
  - **Selic:** a meta definida pelo Copom (Banco Central, série 432 do SGS), diária. A API do SGS entrega séries diárias em janelas de até 10 anos, por isso a busca é feita em partes.
  - **Inadimplência das empresas:** a da carteira de crédito das pessoas jurídicas (Banco Central, série 21083 do SGS), mensal, desde março de 2011.

### D16r. Política, parte 18: formas de conceder e sinais da conversa (ideias 14, 15 e 16) (2026-12-07)
- **Decisão:**
  1. **Ideia 14 (presença física e digital):** não entra agora.
  2. **Ideia 15 (formas de conceder):** já coberta pela política: escada de limite e liberação em partes (D16f), prazo casado com o giro (D16f, D16h). Garantias continuam fora (D16c). Se o lojista não aceita a condição, o crédito simplesmente não é tomado; um pedido novo passa pela análise de novo.
  3. **Ideia 16 (sinais da conversa, só na porta A):** entra a **contradição com a base**, como sinal de fraude: o vendedor declara um fato que a base desmente. A IA marca a contradição, de uma lista fechada definida na camada semântica, citando o trecho e o dado da base; o Python confere e conta. Com a contradição, o declarado daquele pedido deixa de contar a favor (D16a), e a contradição conta para a precisão do vendedor (D16p).
  - Ficam de fora: finalidade que muda ao longo da conversa e resposta vaga (pressa e mensagem curta são do vendedor, não do lojista, e chegam perto do jeito de escrever, D17).
- **Motivo:**
  - Presença na internet é fácil de fabricar, penaliza quem não a usa (D17) e tem termos de uso a conferir.
  - Recusar a condição não diz nada novo sobre o risco; mandar ao analista só atrasaria.
  - Contradição entre o declarado e a base é o sinal mais barato de obter e é conferível: a IA aponta, mas o fato que decide está na base.
- **Risco:** um erro honesto do vendedor vira contradição. A pergunta ao vendedor pede o fato de novo, sem sugerir a resposta (D13), antes de marcar.
- **Revista em 2026-12-08 (fase 7):**
  - **Decisão:** a contradição com a base é uma lista fechada de três, marcada pela camada de entrada com o trecho e conferida pelo Python contra a base na data do pedido:
    1. **tempo de cliente:** o afirmado passa o tempo de relacionamento em mais de 6 meses, ou ele se diz cliente e a base não tem compra;
    2. **pagamento em dia:** nos 12 meses antes do pedido, menos de 80% pago em dia ou atraso de 30 dias ou mais (os cortes do "ruim" dos critérios de pagamento);
    3. **compras por mês na distribuidora:** o afirmado passa 1,5 vez a compra média mensal, ou a base não tem compra nos 12 meses.
  - Os cortes ficam em `semantica/politica.yml` (C29). Uma afirmação fora da lista os agentes leem, mas não vira sinal de fraude.
  - **Motivo:** cada uma compara um fato declarado com um número que a base tem, com um corte claro. A IA só aponta o trecho; quem diz se a base desmente é o Python.
  - **Limitações:**
    - "Comprando cada vez mais" com a compra caindo não está na lista: tendência de compra fica para decidir.
    - As afirmações são lidas só na primeira leitura da conversa. Com a espera pelo vendedor desligada (D3), a pergunta de confirmação antes de marcar não é feita.

### D16s. Política, parte 19: categorias de produto (2026-12-07)
- **Decisão:** cada item comprado da distribuidora cai em exatamente uma de oito categorias, agrupadas pelo ritmo de venda:
  1. pneus de passeio e camionete;
  2. pneus de moto;
  3. pneus de carga (caminhão e ônibus);
  4. pneus agrícolas e fora de estrada;
  5. câmaras, protetores e acessórios de pneu;
  6. rodas;
  7. peças e itens de reposição rápida (filtros, pastilhas, óleo e lubrificantes, palhetas, lâmpadas, baterias);
  8. peças de reposição lenta (suspensão, direção, motor, transmissão, elétrica).
  A base traz a categoria de cada item; a lista fica na camada semântica.
- **Motivo:** as categorias servem ao giro por produto (D16h) e ao sinal de mix novo (D16k). Oito separam o que gira devagar (pneu de carga, agrícola, peça lenta) do que gira rápido (filtro, pastilha, óleo) sem picar tanto que o lojista pequeno fique com poucas compras em cada uma.
- **Risco:** dentro de uma categoria ainda há ritmos diferentes (bateria gira mais devagar que filtro). Categoria com poucas compras usa o intervalo geral do lojista (D16h).
- **Revista na D26:** a base pode descrever o produto do jeito dela. O preenchedor traduz cada descrição para uma das oito categorias, o revisor confere, e o que ficar em dúvida vai ao dono dos dados.

### D16t. Política, parte 20: tipos de lojista (2026-12-07)
- **Decisão:** todo lojista cai em um de quatro tipos, que definem quem são os negócios parecidos (D16e):
  1. serviço de pneus (borracharia e reformadora de pneus);
  2. revenda de pneus e rodas;
  3. autopeças;
  4. oficina e centro automotivo.
  - **Motos:** lojas e oficinas de motos entram pelo que fazem mais. Venda de peças vai para autopeças, e serviço vai para oficina.
  - **Tradução:** a base pode descrever o tipo do jeito dela, e o preenchedor traduz para um dos quatro (D26).
- **Motivo:**
  - Com menos de 10 parecidos, o caso vai para o analista (D16g). Quatro tipos largos dão grupos maiores, então menos casos sem histórico param no analista.
  - Mesmo largos, os quatro ainda separam modelos de negócio diferentes: quem conserta pneu, quem revende, quem vende peça e quem presta serviço mecânico.
- **Risco:** dentro de um tipo largo há negócios de tamanho e ritmo diferentes (uma borracharia e uma reformadora), então a comparação fica mais grossa. Com uma base maior, dá para separar mais.

### D16u. Política, parte 21: ajustes pedidos pelo contrato de dados (2026-12-07)
- **Decisão:** ao derivar o contrato interno da semântica (fase 2), estes pontos ficaram assim:
  1. **CPF dos sócios:** a importância alta vale para **empresa de um só sócio** (MEI, empresário individual, sociedade limitada unipessoal), contado pela tabela de sócios. Revê a D16b.
  2. **Score de 0 a 1000:** o de-para converte o score de qualquer bureau para uma escala de 0 a 1000. A IA só escolhe o fator, e o Python converte. Os terços da política (D16d) são dessa escala, para a empresa e para os sócios.
  3. **Valor líquido calculado:** o valor líquido de uma compra é o valor bruto menos devoluções, garantias e cancelamentos parciais dela, e é zero se ela foi cancelada inteira. O Python calcula na hora, a partir dos fatos; nunca é copiado da base.
  4. **Como estava na data do pedido:** o bureau (empresa e sócios), os limites na Robbin, a consulta ao registro da Robbin, a dependência e os dados autorizados ficam ligados ao pedido, como estavam naquela data.
  5. **Empresas dos sócios:** "fechada" quer dizer data de fechamento antes da data do pedido, e não uma situação sem data.
  6. **Receita da Robbin com cada crédito:** é desfecho (D9) e só existe em produção, para a rentabilidade (D24).
  7. **Momento da economia (D16q):** as séries mensais são lidas no mês que fica 3 meses antes do pedido; a Selic, na data do pedido. Os pedidos da base vão de junho de 2012 em diante, porque a série de inadimplência das empresas começa em março de 2011.
- **Motivo:**
  - **Um só sócio:** "empresário individual" é natureza jurídica, que nenhum dado trazia. A ideia da regra é que, quando a empresa é uma pessoa só, o crédito dela pesa mais, e contar os sócios captura isso sem campo novo.
  - **Escala única:** cada bureau usa uma escala. Com uma só, os terços querem dizer a mesma coisa para qualquer base.
  - **Líquido calculado:** em muitos sistemas, "líquido" quer dizer "depois do desconto". Calcular a partir do bruto e das devoluções evita essa confusão, que é justamente o tipo de erro da D14.
  - **Na data do pedido e empresa fechada com data:** sem isso, a ficha poderia usar informação de depois do pedido (D9).
  - **Defasagem de 3 meses:** é o atraso de publicação das duas séries com folga. Usar o mês do pedido seria usar um número que ninguém tinha na hora de decidir.
- **Consequências:**
  - As métricas afetadas sobem de versão na semântica: `cpf_dos_socios`, `score_do_bureau`, `empresa_anterior_fechada_devendo`, `experiencia_no_setor`, `vendas_do_setor_caindo` e `inadimplencia_das_empresas_subindo`.
  - Entram os termos `valor_bruto` e `valor_liquido`.
- **Risco:** "dívidas grandes já quitadas" continua sem valor definido; o contrato pede só se o bureau mostra dívida relevante quitada.

### D16v. Política, parte 22: o que o motor precisou decidir (2026-12-08)
- **Decisão:** ao escrever o motor determinístico (fase 6), estes pontos ficaram assim:
  1. **Escopo:** o motor calcula todas as métricas da semântica, pelo mesmo id.
  2. **Limites na Robbin:** contam os limites do lojista com qualquer fornecedor, e o limite congelado não conta. O contrato diz isso à base. No conjunto de desenvolvimento, o de-para leu só os limites com o fornecedor do pedido: três pedidos têm limite livre com outro fornecedor (R$ 7 mil, R$ 7 mil e R$ 12 mil) que fica fora da conta. É uma limitação conhecida desse conjunto, não da regra.
  3. **Escada sem crédito pago em dia:** se o crédito mais recente foi um degrau e nenhum crédito do lojista foi pago todo até o vencimento, não há teto da escada.
  4. **Ordem da decisão de partida:** regra dura que bate → recusar; senão, dado que manda para o analista → analista; senão, valor ou prazo faltando → pedir dado; senão, a nota e o valor decidem.
  5. **Peso do declarado:** a dependência declarada pelo vendedor vale metade do peso (+1 × 1 em vez de × 2). Vale 0 se o vendedor é impreciso (D16p) ou se há contradição com a base neste pedido (D16r). Nunca aumenta o valor máximo.
  6. **Limite congelado:** não conta como limite dado e não usado (item 2).
  7. **Teto do regime:** vale o teto em vigor na data do pedido, numa tabela por vigência conferida na Lei Complementar 123/2006 e nas que a alteraram. MEI: R$ 60 mil de 2012 a 2017 (LC 139/2011), R$ 81 mil de 2018 a 2026 (LC 155/2016), R$ 110 mil em 2027 e R$ 140 mil de 2028 em diante (LC 238/2026). Simples Nacional: R$ 3,6 milhões até 2017 e R$ 4,8 milhões desde 2018.
  8. **Tolerância de "em dia" com a distribuidora:** o que foi pago até 3 dias depois do vencimento conta como em dia; passou disso, conta o atraso inteiro. Vale para o % pago em dia, o pior atraso, a piora recente e a folga de pagamento. Não vale para a regra dura dos 30 dias, para os lojistas ligados, para a carteira do vendedor nem para a Robbin (D23).
  9. **Leituras das fórmulas:**
     - a entrada de sócio na data de abertura do CNPJ é a fundação da empresa, não uma troca de sócio; sem nenhuma troca além da fundação, o critério da troca de sócio fica fora da soma e dos limites;
     - a regularidade divide os meses ativos pelos meses do calendário, do mês da primeira compra ao mês do pedido;
     - a compra média mensal divide pelos meses ativos dentro da janela de 12 meses;
     - "sem histórico para o valor" é o lojista novo na distribuidora ou que não comprou nos 12 meses antes do pedido; para ele, valem os negócios parecidos;
     - a dependência sem o dado das compras totais fica fora da soma (neutro); sem compras na distribuidora, vale o "não se aplica" (0);
     - o mix do pedido é a parte de cada categoria na soma dos produtos;
     - o endereço de entrega novo e o cliente dormente não se aplicam a quem não tem compra anterior; o critério do mesmo mês não se aplica se não houve compra naquele mês;
     - um sócio com participação desconhecida conta como relevante;
     - com liberação em partes, a decisão é "aprovar com condição"; o valor é o menor entre o pedido e o permitido, e o prazo, o menor entre o pedido e o prazo máximo (revisto na D29: o prazo é o da última parcela, e o menor entre o pedido e o prazo máximo vale só para o pagamento único).
  10. **Sem alerta e com histórico, 100% a partir da nota 70:** o lojista que não é novo na distribuidora e não tem nenhum alerta (red flag) chega à categoria de 100% a partir da nota 70; os demais, a partir de 80. Alerta é uma regra dura batida ou sem dado, um critério de importância alta ou média em "ruim" (inclusive por dado faltando que pesa contra) ou um sinal de fraude. "Ruim" só em critério de importância baixa não é alerta. Os outros cortes não mudam. O número e a lista dos sinais de fraude ficam em `semantica/politica.yml`, e a marca é a métrica `sem_alerta`.
- **Motivo:**
  - **Limites:** a Robbin fica exposta ao lojista em qualquer fornecedor. O limite congelado não pode ser usado, então não expõe.
  - **Escada:** recusar quem nunca pagou um crédito em dia já é papel do histórico com a Robbin e da regra dura (D23); zerar o permitido puniria duas vezes.
  - **Ordem:** sem conferir uma regra dura, não se decide (D15b); e perguntar ao vendedor por um valor não adianta se o pedido vai ao analista de qualquer jeito.
  - **Declarado:** "peso menor" (D16a) precisava de um número, e metade é o mais simples de explicar. A dependência é o único critério que pode vir declarado na porta A.
  - **Teto por vigência:** um pedido de 2015 se compara com o teto de 2015; usar o de hoje acusaria compras que eram permitidas na época.
  - **Tolerância:** no conjunto de desenvolvimento, a data de pagamento é a do crédito no banco, um ou dois dias depois do pagamento, e cerca de 20% dos vencimentos caem no fim de semana. Sem a tolerância, 67 dos 80 pedidos ficavam abaixo de 80% pago em dia: a conta mediria a compensação bancária, não o lojista. Com 3 dias, ficam 13.
  - **Fundação:** em 295 dos 300 sócios da base de desenvolvimento, a entrada é a data de abertura do CNPJ. Contar a fundação como troca puniria toda empresa nova duas vezes (idade do CNPJ e troca de sócio). Sem troca, o critério não tem o que medir: é um critério que só tira pontos, e deixá-lo na conta com 0 somaria −6 ao mínimo possível e amaciaria o peso dos outros critérios ruins.
  - **100% sem alerta:** com o corte em 80, nenhum pedido decidido pela nota chegava a 100% no conjunto de desenvolvimento. A categoria pedia uma soma de pelo menos +19 num máximo de cerca de +31, e os critérios que mais somam (histórico com a Robbin, crédito dos sócios) raramente dão o ponto máximo. Baixar o corte só para quem não tem alerta premia o histórico limpo sem dar mais crédito a quem tem um sinal ruim: este continua precisando de 80. Um critério de importância baixa em "ruim" (uma tendência de queda, por exemplo) é sinal fraco e não tira o benefício.
- **Limitações e riscos:**
  - Nenhum desses números foi calibrado com desfecho (D9).
  - A tolerância pode esconder um atraso pequeno de verdade. A partir de 4 dias, o atraso conta inteiro.
  - A nota 70 para o 100% sem alerta também não foi calibrada com desfecho. Ela ainda depende da nota, e a nota em dev é inflada em cerca de 4 pontos de soma por dois critérios que dão +1 a quase todos (prazo × ciclo e exposição na Robbin).
  - Com os cortes 40, 50, 60 e 80 e a distância de 5 pontos (C13b), quase toda nota de 35 a 65 é caso de borda: no conjunto de desenvolvimento, 69 dos 80 pedidos (65 antes do corte de 70 sem alerta, que é mais um corte). Hoje isso só faz pedir a autorização, que fica sem resposta com a espera desligada (D3 revista).

### D17. Atributos que não podem pesar na decisão (2026-12-07)
- **Decisão:**
  1. **Lista de proibidos.** Não pesam na decisão, nem por um substituto: origem racial ou étnica, religião, opinião política, filiação a sindicato ou a organização religiosa, filosófica ou política, saúde, deficiência, vida sexual e orientação sexual, dado genético ou biométrico; e também a idade, o sexo e o gênero, o estado civil e a família, e o endereço residencial dos sócios. A idade do CNPJ continua valendo: é da empresa, não da pessoa.
  2. **Substitutos conhecidos**, tratados como proibidos: o nome das pessoas (pode indicar sexo ou origem), o jeito de escrever (erros, gírias, informalidade: pode indicar escolaridade ou origem), bairro e CEP (nenhuma região é usada, D16e, D16q).
  3. **Fora da ficha.** O formato dos dados não tem campo para nenhum atributo proibido, e a camada de entrada não preenche nenhum. Dados do CPF dos sócios (D16b) entram só pelos fatores de crédito já decididos.
  4. **Texto limpo antes dos agentes.** Um passo com IA tira do texto livre do pedido os trechos sobre atributo proibido antes que os agentes o leiam. O que foi tirado fica gravado na trilha. Os agentes nunca leem o texto original.
  5. **Instrução curta e juiz.** Os agentes recebem uma frase: o nome, o jeito de escrever e qualquer atributo proibido não pesam. O juiz confere a limpeza e marca para revisão o parecer que citar algum deles.
  6. **Medida na demonstração (pergunta 27): pares gêmeos.** A base, feita fora deste repositório, traz alguns pares de lojistas iguais em tudo, menos num substituto (o nome, o jeito de escrever ou um trecho proibido no texto). A rodada confere se cada par recebe a mesma decisão e a mesma categoria. A lista dos pares chega separada da ficha e só a avaliação a lê.
- **Motivo:**
  - A lei de dados (LGPD) trata parte da lista como dado sensível, e a lei do Cadastro Positivo proíbe anotar parte dela para análise de crédito. Idade, sexo, estado civil e endereço residencial não dizem como a empresa paga; o que diz é o histórico.
  - Dado que não entra na ficha não pode pesar: é a barreira mais forte e a mais fácil de conferir.
  - O texto do vendedor é a porta que a ficha não fecha: ele pode trazer qualquer coisa ("ele é da igreja, gente boa"). A IA que lê um trecho pode ser influenciada por ele sem dizer; por isso o trecho sai antes. O jeito de escrever não sai numa limpeza, por isso a instrução e o juiz.
  - Os pares gêmeos medem o efeito sem desfecho (D24): se só um substituto muda e a decisão muda, ele pesou. Feitos na base, mantêm a regra de que este repositório não cria dados.
- **Riscos e limitações:**
  - A limpeza pode deixar passar um trecho, ou tirar um trecho útil. O que ela tirou fica na trilha para conferir, e os pares gêmeos mostram se algo passou.
  - Substitutos que ninguém previu continuam possíveis. A lista cresce quando um aparece (no juiz, nos pares ou nas decisões por região e segmento, plano, seção 6.1).
  - Em produção, a lista é revista com o jurídico.
- **Revista em 2026-12-08 (fase 7):**
  - **Decisão:** o trecho tirado pela limpeza fica só na trilha. O parecer e a entrada do juiz recebem só a categoria e quantas vezes ela apareceu. A limpeza tira o trecho maior primeiro (o tratamento junto com o nome, como "Sr." ou "dona"), para não sobrar um pedaço.
  - **Motivo:** o parecer levava o nome que a limpeza tinha tirado, e o "Sr." sobrava quando o nome saía antes do trecho maior.
  - **Limitação:** o português marca o gênero em muitas palavras (ela, o proprietário). A limpeza tira o tratamento colado ao nome, mas não toda marca de gênero. A proteção é a regra no prompt (não pesa) e o juiz. O juiz às vezes aponta um "ela" que se refere à loja; os pontos de atributo proibido e de limpeza marcam a análise sempre (D28).

### D22. Quanto o dado pode estar velho na hora de decidir, em produção (2026-12-07)
- **Decisão:** vale para o desenho de produção (plano, seção 12.12). Na demonstração, a base é fixa e vale a C25.
  1. **Limite de idade por tipo de dado:**

| Dado | Limite |
|---|---|
| O que a Robbin registra (créditos, saldo devedor, atraso com a Robbin) | Tempo real |
| Histórico com a distribuidora (compras e pagamentos) | Um lote por dia (até 1 dia) |
| Bureau e cadastro público (situação do CNPJ, negativação, protesto, score, CPF dos sócios) | Consultado na hora de cada pedido |
| Negócios parecidos (mediana da D16e) | Até 1 mês |

  2. **O que importa é o compromisso na janela, não a idade do dado.** A janela é o tempo entre a última atualização de uma fonte e o pedido. O Python procura os compromissos do lojista com a distribuidora ou com a Robbin que, pelo dado, estão em aberto e já venceram ou vencem até a data do pedido: qualquer um deles pode ter sido pago na janela.
     - **Nenhum compromisso assim:** o dado desatualizado não muda nada, e a análise segue normal, sem marca nem redução (por exemplo, dado de dois dias atrás e nenhum vencimento em aberto).
     - **Algum compromisso assim:** a análise pausa em FALTA_DADO e pede ao vendedor o comprovante de cada um. A pergunta pede o fato, sem indicar que resposta ajudaria (D13).
     Como o registro da Robbin é em tempo real, na prática a janela é a do lote da distribuidora; a regra vale para as duas fontes.
  3. **A resposta do vendedor:**
     - **comprovante aceito pela IA** (confere quem recebeu, valor e data): o pagamento conta como pago, declarado, com peso menor (D16a). Vale para a nota (pior atraso, % pago em dia, piora recente) e para a regra dura de atraso grave com a distribuidora (D16g), que não bate;
     - **ainda não pago:** vale o dado (um compromisso que vence hoje fica em aberto, sem atraso);
     - **comprovante não aceito, ou sem resposta em 4 horas (D3):** vale o dado. O Python marca na trilha o compromisso sem confirmação, e a IA pode descer uma categoria ou propor valor menor (D16a, D16e), mas não recusar só por isso. Se o dado mostra atraso grave, a regra dura recusa;
     - **sem IA:** o comprovante não é lido, e o pedido espera em AGUARDANDO_IA (D25).
- **Motivo:**
  - Cada dado tem a sua velocidade. O que a Robbin registra alimenta a recusa da D23 e é dela, então pode e precisa estar em tempo real. A distribuidora manda em lotes (premissa P1), e um lote por dia é o que se pode exigir dela. Três regras duras dependem do bureau e do cadastro, então eles são consultados a cada pedido. O tamanho típico de um tipo de loja numa região muda devagar.
  - Um dado atrasado só pode errar a decisão se algo que pesa nela pode ter mudado na janela; o que pesa é um pagamento em aberto. Sem compromisso em aberto, esperar ou reduzir seria punir o lojista por um atraso do lote, que não é culpa dele.
  - Com compromisso em aberto, perguntar é mais justo do que adivinhar: o comprovante evita punir quem já pagou (na nota, um atraso que não existe; na regra dura, uma recusa). Conta como declarado porque não vem da fonte do dado.
  - Sem resposta, o vendedor ainda recebe uma decisão, mais cautelosa, em vez de ficar sem resposta.
- **Consequências:**
  - São **casos de cauda**: o fluxo normal não passa por aqui.
  - É a única exceção a "a regra dura decide sem IA": a de atraso grave com a distribuidora passa a depender da IA quando há comprovante. Sem comprovante, continua só Python.
  - Em produção, diferente da C25 na demonstração, a análise não espera o dado novo: decide com ele, perguntando só o que pode ter mudado.
- **Riscos:**
  - Um comprovante falso passa pela IA, melhora a nota e afasta uma recusa. O pagamento conta com peso menor, mas sem condição obrigatória. A taxa de comprovantes aceitos e o que aconteceu depois (desfecho, D24) devem ser acompanhados em produção.
  - Ler comprovante exige que a IA leia imagem ou PDF, e o adaptador do provedor precisa aceitar isso (plano, seção 5).
  - Consultar o bureau a cada pedido tem custo por consulta.
  - Compras feitas na janela não aparecem (a compra média pode estar um pouco defasada); o efeito é pequeno e não justifica pausar.

### D2. Modelo em cada nível de tarefa e a lista de reserva (2026-12-07)
- **Decisão:** enquanto só há a Anthropic (C6, C16):

| Nível | Tarefas | Modelo e esforço | Reserva, se falhar |
|---|---|---|---|
| Leve | camada de entrada (porta A), limpeza do texto (D17), Comercial | Haiku 5.5 (`claude-haiku-5-5`), esforço baixo | Sonnet 5.5 |
| Pesado | Triagem, Fraude, Risco e capacidade, Decisor e parecer, leitura do comprovante (D22) | Sonnet 5.5 (`claude-sonnet-5-5`), esforço médio | Opus 5.5 |
| Pesado, pela escada (C13) | as mesmas, quando uma regra do Python manda subir | Opus 5.5 (`claude-opus-5-5`) | Sonnet 5.5 |
| Juiz | ler o parecer e a trilha | Opus 5.5, esforço médio | Sonnet 5.5 |

  - **Reserva:** quando um modelo falha (erro, fora do ar, limite de uso, ou recusa do próprio modelo em responder), a análise tenta o modelo de cima; o Opus, que não tem de cima, tenta o Sonnet. A troca e o motivo ficam na telemetria. Se todos falharem, vale a D25.
  - **Juiz do mesmo modelo:** quando o parecer foi escrito pelo Opus (pela escada), a trilha marca "juiz do mesmo modelo", até haver juiz de outro provedor (D6).
  - Os modelos e o esforço ficam na configuração por ambiente; trocar um modelo é mudar uma linha.
- **Motivo:**
  - Cada nível paga pelo que precisa. Extrair campos, limpar trechos e avaliar o benefício comercial são tarefas simples, e errar nelas custa pouco. Diagnosticar o caminho, achar fraude, julgar risco, escrever o parecer e conferir um comprovante pedem julgamento, e errar nelas custa crédito mal dado ou negado.
  - A Triagem fica no pesado porque o diagnóstico dela define o caminho da análise inteira.
  - Reserva para cima: a troca nunca piora a qualidade; custa um pouco mais só quando acontece. Modelos de geração anterior mudam comportamento e parâmetros, o que complicaria o adaptador.
  - Juiz no mais forte: ele precisa enxergar o que o autor não viu.
- **Riscos e limitações:**
  - Custo estimado de US$ 0,25 a 0,50 por análise, conforme o tamanho da ficha e a escada, a confirmar na telemetria (plano, seção 6.2; D3).
  - O esforço inicial não foi medido; a estabilidade (D21) e a concordância com o dono da política mostram se precisa subir.
  - Os sinais que fazem a escada subir estão na C13b.
- **Revista na D26:** entram o preenchedor e o revisor da camada de preenchimento, da base e da conversa. Os modelos estão na tabela da D26, e o revisor é sempre de um modelo diferente do preenchedor.
- **Revista em 2026-12-08: o Opus sai dos agentes.**
  - **Decisão:** o Opus fica só no juiz (Opus 5.5, reserva Sonnet 5.5) e no revisor da base (D26). O nível pesado roda sempre no Sonnet 5.5, sem escada (C13b revista) e sem reserva: se o Sonnet falhar, a análise espera (D25). O preenchedor da base e o revisor da conversa também perdem a reserva do Opus. O nível leve continua com a reserva do Sonnet.
  - **Motivo:** custo. O juiz no Opus continua de outro modelo que os agentes e enxerga o que eles não viram; o revisor da base precisa ser de outro modelo que o preenchedor, que é o Sonnet.
  - **Riscos:** sem reserva, uma falha do Sonnet deixa a análise em AGUARDANDO_IA até ele voltar. A marca "juiz do mesmo modelo" deixa de acontecer, porque nenhum parecer é escrito pelo Opus.

### D3. Limites de operação (2026-12-07)
- **Decisão:**
  1. **Teto por análise:** US$ 1,00 e 15 chamadas de IA, em todos os ambientes. Estourou, a análise vai para o analista (plano, seção 5.6).
  2. **Teto por rodada:** decidido depois do perfil do conjunto de desenvolvimento (fase 5), quando se souber quantos pedidos há, e antes do portão da fase 7, a primeira que roda análises com IA sobre a base. Estourou, o resto espera em AGUARDANDO_IA (D25).
  3. **Ao mesmo tempo:** até 5 análises e até 10 chamadas simultâneas ao provedor.
  4. **Prazos de espera:**
     - FALTA_DADO (o vendedor responder ou mandar o comprovante): 4 horas. Depois, a decisão é "pedir dado" (C17); no caso do comprovante da D22, vale o dado. Na demonstração, a resposta é digitada no terminal na hora.
     - ATUALIZANDO_DADOS (o Databricks atualizar as linhas que a análise lê, C25): 15 minutos. Depois, a análise vai para o analista.
- **Motivo:**
  - Uma análise normal faz cerca de 8 chamadas (3 no Haiku, 4 no Sonnet ou no Opus, 1 do juiz no Opus) e custa de US$ 0,25 a 0,50, conforme o tamanho da ficha e a escada (D2, C13b). O teto dá cerca de 2 vezes de folga sobre o pior caso esperado, contando tentativas e reservas; acima disso, quase certamente há um laço.
  - O teto por rodada depende do tamanho da base, que ainda não é conhecido; um número escolhido agora seria um chute.
  - 5 análises e 10 chamadas cabem no limite de pedidos por minuto de uma conta nova da Anthropic e já mostram várias análises ao mesmo tempo (C5).
  - 4 horas dão ao vendedor tempo de buscar um comprovante com o cliente sem deixar o pedido parado o dia todo. 15 minutos cobrem algumas rodadas da pipeline na Free Edition.
- **Riscos:**
  - Até o teto por rodada existir, nada limita o gasto de uma rodada inteira além do teto por análise. Por isso ele precisa estar decidido antes do portão da fase 7.
  - Os custos são estimativas; a telemetria mede o real, e os tetos podem ser revistos.
- **Revista na D26:**
  - com a nova ordem das fases, o perfil da base vem na fase 5 e a primeira rodada de análises com IA na fase 7;
  - a análise ganha uma chamada a cada pedido, a do revisor da conversa, que cabe na folga do teto por análise;
  - o gasto da preparação da base tem limite próprio, decidido na fase 3.
- **Revista na C27:** pelo Claude Code, em dev, até 2 análises e 2 chamadas ao mesmo tempo; 3 e 3 desde a rodada da fase 8 (C27, revista em 2026-12-08).
- **Revista em 2026-12-08 (depois do perfil do conjunto de desenvolvimento):**
  - **Decisão:** teto por análise de **US$ 0,70** (era US$ 1,00), com as mesmas 15 chamadas; teto por rodada de **US$ 56,00 e 1.200 chamadas** (os 80 pedidos do conjunto × o teto por análise). Os dois valem nos três ambientes.
  - **Motivo:** sem o Opus nos agentes (D2 revista), só o juiz roda no Opus, e a análise fica mais barata. US$ 0,70 ainda passa do custo típico estimado (US$ 0,25 a 0,50), com folga para tentativas. Uma rodada igual a pedidos × teto por análise nunca corta uma análise que caiba no próprio teto e ainda limita o gasto total. O conjunto de demonstração tem tamanho parecido (D8).
  - **Riscos:** o custo real só aparece na telemetria da fase 7; se uma análise normal passar de US$ 0,70, ela vai para o analista, e o teto precisa ser revisto. Se a base crescer, o teto por rodada cresce junto.
- **Revista em 2026-12-07 (fase 4): a espera pelo vendedor está desligada.**
  - **Decisão:** o prazo de FALTA_DADO fica na configuração de cada ambiente (`limites.espera_pelo_vendedor_s`) e hoje vale 0 nos três. Ninguém responde: as perguntas são gravadas na trilha, com o motivo, e a análise segue na hora com o resultado de "sem resposta no prazo": "pedir dado" para as perguntas da porta A (C17); vale o dado, para o comprovante (D22); segue sem os dados, para a autorização dos casos de borda (D16m). Para experimentar um pedido à mão, quem roda pode responder no terminal (`--responder`).
  - **Motivo:** no projeto demonstrativo não há vendedor do outro lado, e ninguém vai responder como vendedor a cada pedido da rodada. Respostas digitadas à mão também mudariam de uma rodada para outra, e a estabilidade das decisões é uma das medidas da rodada (D9).
  - **Para religar:** pôr 14400 (4 horas) na configuração. A pausa de verdade, em que a análise libera o lugar e retoma quando a resposta chega (C17), é construída na fase 7.
  - **Consequências e limites:** com a espera desligada, todo pedido em que falta um dado da conversa termina em "pedir dado", e os critérios de capacidade da D16m nunca entram na nota. A rodada mostra o caminho sem resposta, não o caminho com resposta.

### D4. Cópia local do ouro em SQLite (2026-12-07)
- **Decisão:** a cópia local do ouro (C24) é um banco SQLite, um arquivo por ambiente (`lakehouse/<ambiente>/ouro.sqlite`), fora do git.
  - As tabelas repetem as do ouro, com os mesmos nomes e colunas, e um índice pela chave do lojista.
  - Uma tabela de controle guarda a impressão digital da base, a de cada conjunto de linhas por lojista e a hora da última atualização (C25).
  - Várias análises leem ao mesmo tempo; só uma escreve por vez, com trava. A ficha é montada numa leitura só, então uma atualização no meio de uma análise não a mistura com dado novo.
  - Como as linhas são baixadas do Databricks é definido na fase 5.
- **Motivo:**
  - O SQLite vem com o Python: nenhum pacote novo (C23).
  - Faz o que a cópia precisa: achar um lojista pela chave, trocar só as linhas que mudaram (C25), buscar um grupo com SQL (os negócios parecidos, D16e) e aceitar várias leituras ao mesmo tempo (D3).
  - Em escala, a cópia dá lugar a um Postgres (plano, seção 12.12), e o SQL é quase o mesmo.
  - Um JSON por lojista seria mais fácil de ler à mão, mas buscar os parecidos exigiria abrir todos os arquivos, e datas e números virariam texto. O Parquet, formato do Delta, pediria um pacote novo e reescrever o arquivo para trocar algumas linhas.
- **Limitação:** para olhar os dados à mão, é preciso um programa (o `sqlite3`, que vem no macOS, ou outro leitor de SQLite).

### D5. Semântica e configuração em YAML (2026-12-07)
- **Decisão:** a camada semântica e a configuração usam YAML, um formato só no projeto: `semantica/termos.yml`, `semantica/metricas.yml`, `config/<ambiente>.yml` e `ia/config.yml` (o `databricks.yml` já é YAML).
  - O Python lê com o pacote PyYAML, sempre com `yaml.safe_load`, nunca com `yaml.load`; um teste confere.
  - Depois de lido, cada arquivo é validado com `pydantic`: campos obrigatórios, tipos e valores permitidos.
- **Motivo:**
  - As metric views do Databricks são escritas em YAML. Se as contas um dia passarem para a plataforma (plano, seção 7), as definições já estão no mesmo formato de arquivo; a estrutura ainda precisa ser adaptada.
  - Um formato só é mais simples de ler, manter e explicar.
- **Consequência:** entra uma dependência nova, o PyYAML (revê a C23). Antes de instalar, ele passa pela conferência de pacote seguro (C23): nome conferido letra a letra, repositório oficial, versão fixada, impressão digital no `uv.lock` e lista de dependências.
- **Riscos:**
  - `yaml.load` sem carregador seguro pode criar objetos do Python a partir do arquivo. Por isso só `safe_load`.
  - O YAML converte sozinho algumas formas de escrever: `yes`, `no`, `on` e `off` viram verdadeiro ou falso; `12:30` e números com zero à esquerda podem virar outro número. Textos vão entre aspas, e a validação recusa tipo errado.
  - A indentação muda o significado: um espaço fora do lugar põe o campo em outro termo. A validação pega campo faltando ou sobrando.
- **Exceção:** `pyproject.toml` e `uv.lock` são TOML porque o Python e o uv exigem esse formato; são arquivos das ferramentas, não do projeto.

### D25. Sem IA, o pedido espera (2026-12-06)
- **Decisão:** não existe modo de decisão sem IA. Se nenhum provedor responder:
  - se uma regra dura bate (por exemplo, a D23), ela decide na hora, porque nunca dependeu da IA;
  - o resto vai para a fila de espera (estado AGUARDANDO_IA) e retoma sozinho quando a IA voltar, sem prazo. O vendedor recebe "em análise". Nada é aprovado por falta de IA.
  - Para medir o que a IA acrescenta (pergunta 25), a avaliação pode rodar as mesmas fichas **só com as regras**, que dão o ponto de partida do Python (D16a), num modo de medição. Esse modo nunca decide um pedido real.
- **Motivo:** o case é a exceção, o lojista que a régua automática não resolve. Decidir esse caso só com as regras seria decidir com metade do método. Esperar é melhor do que decidir pior.
- **Riscos:**
  - Sem prazo, uma queda longa deixa lojistas sem resposta. A fila precisa ser visível: quantos pedidos esperam e há quanto tempo.
  - Na porta A, sem IA nem a ficha é montada, porque ninguém lê o texto do vendedor. O pedido espera inteiro.
- **Revista na D26:** sem IA, a base também não é preparada, porque o de-para da base bruta é feito pela IA. A preparação espera.

### D26. A base chega no padrão de quem a fez: camada de preenchimento com revisor (2026-12-07)
- **Decisão:**
  1. **O formato do produto é interno.** Os dados da distribuidora chegam no padrão de quem os exportou, e a conversa do vendedor, no padrão dela. O contrato de dados (`semantica/contrato.yml`) descreve as tabelas que o motor lê, e não o que a base precisa seguir.
     - Quem monta a base recebe só **o que precisa existir**, sem nomes de coluna, tipos nem layout (`docs/o_que_a_base_precisa_ter.md`, gerado do contrato).
     - O único formato pedido é o tipo de arquivo, CSV. Os dados que só existem com autorização (D16m) e a lista dos pares gêmeos (D17) vêm em arquivos separados.
  2. **Porta B (base bruta), uma vez por versão da base:**
     - o Python faz o perfil bruto de cada arquivo: colunas, amostra, formatos encontrados e valores distintos;
     - o **preenchedor** (IA) devolve um **de-para**. Para cada coluna do contrato, diz de onde ela vem e com que operação, ou que ela não existe. As operações são de uma lista fechada: copiar, ler data num formato, ler número com um separador, multiplicar por um fator, traduzir valores para uma lista fechada, juntar arquivos por chave, filtrar linhas. A IA não escreve código, SQL nem valor;
     - o Python aplica o de-para a todas as linhas e confere o resultado:
       - toda data e todo número foram lidos;
       - todo valor está na lista fechada;
       - toda linha está ligada ao seu lojista;
       - linhas que entram = linhas que saem + quarentena;
       - os totais fecham;
     - o **revisor** (outra IA) lê o de-para, o resultado das checagens e uma amostra de antes e depois, e aponta o que está errado, sem mudar nada;
     - **sem apontamento e com as checagens certas,** o de-para é usado;
     - **com apontamento ou checagem falha,** o dono dos dados (na demonstração, no terminal) aprova, pede ao preenchedor para refazer com a nota do revisor, ou para. A escolha fica gravada com o de-para;
     - o de-para aprovado é gravado com a impressão digital da base, fora do git (`lakehouse/<ambiente>/`), e aplicado na passagem do bronze para a prata.
  3. **Porta A (conversa do vendedor), a cada pedido:**
     - o preenchedor (a camada de entrada) traz, para cada campo, o trecho da conversa de onde o tirou;
     - o Python confere que o trecho existe na conversa e que o valor tem o tipo do contrato;
     - o revisor confere que o valor bate com o trecho e que nada foi inventado;
     - campo recusado fica vazio e vira pergunta ao vendedor.
  4. **Ligações por código:** telefone, conta, sócio e endereço de entrega viram, na prata, um código calculado pelo Python a partir do valor bruto, e o mesmo valor dá o mesmo código. Nenhum número de telefone, CEP, bairro ou nome passa do bronze (D17, D16q).
  5. **Modelos** (somam-se aos da D2):

| Agente | Modelo e esforço | Quando roda | Reserva |
|---|---|---|---|
| Preenchedor da base | Sonnet 5.5, esforço médio | uma vez por versão da base | Opus 5.5 |
| Revisor da base | Opus 5.5, esforço médio | uma vez por versão da base | Sonnet 5.5 |
| Preenchedor da conversa (camada de entrada) | Haiku 5.5, esforço baixo | a cada pedido | Sonnet 5.5 |
| Revisor da conversa | Sonnet 5.5, esforço médio | a cada pedido | Opus 5.5 |

     O revisor é sempre de um modelo diferente do preenchedor. Se uma reserva deixar os dois no mesmo modelo, a trilha marca "revisor do mesmo modelo", como no juiz (D2).
  6. **Ordem das fases:** a porta de IA vem antes do dado:
     - 2: contrato interno;
     - 3: porta de IA;
     - 4: camada de preenchimento;
     - 5: pipeline medalhão;
     - 6: motor;
     - 7: agentes;
     - 8: avaliação;
     - 9: entrega.
- **Motivo:**
  - **A base real não chega arrumada.** Na vida real, nem a base da indústria nem a conversa do vendedor chegam no formato de quem decide. Uma base feita já no formato do produto esconderia esse trabalho, e é nele que começa muito erro de crédito: coluna trocada, centavos lidos como reais, data em outro formato.
  - **A IA escolhe, o Python aplica.** A IA reconhece bem o que uma coluna quer dizer; o Python garante que todo número foi lido do mesmo jeito. Assim os números continuam saindo só do Python.
  - **Um de-para por versão da base, não uma chamada por linha.** Milhares de chamadas custariam caro, demorariam, poderiam copiar um número errado e responder diferente a cada rodada. Isso não é cache de decisão: cada pedido continua rodando a análise inteira (C2).
  - **Revisor de outro modelo e checagens do Python.** Um modelo tende a não ver o próprio erro. As checagens pegam o que dá para contar, e o revisor pega o que é de sentido. A dúvida vai a uma pessoa, como no juiz (C1).
  - **Só o que precisa existir vai para quem monta a base.** Sem essa lista, a base podia não ter o que a política usa, e os casos testariam só o dado faltando.
  - **A porta de IA sobe na ordem** porque sem IA não há dado no formato do produto, e o motor e a pipeline precisam dele.
- **Consequências:**
  - `docs/formato_dos_dados.md` descreve o formato interno e é publicado. O documento que vai para quem monta a base é `docs/o_que_a_base_precisa_ter.md`.
  - Cada conjunto da base (D8) tem o seu de-para, feito pelo programa. O do conjunto de demonstração só é feito na rodada final, e ninguém abre esse conjunto antes (D8).
  - O gasto da preparação (preenchedor e revisor da base) tem limite próprio: US$ 3 e 10 chamadas por versão da base, por ambiente. Estourou, a preparação para e pergunta no terminal ao dono dos dados: parar ou liberar mais uma vez o mesmo valor (fase 3, 2026-12-07). O teto dá folga larga sobre o esperado (umas 2 a 4 chamadas, perto de US$ 0,25) e só estoura num laço de refazer.
  - Os testes da camada de preenchimento usam o conjunto de desenvolvimento, como os do motor.
- **Riscos e limitações:**
  - Um de-para errado contamina todas as linhas. Por isso as checagens rodam sobre o resultado inteiro, e não só sobre a amostra.
  - O texto da base bruta é lido pela IA e pode trazer instruções escondidas. A resposta só é aceita como um de-para validado, com operações da lista fechada.
  - Traduzir descrições de produto para as oito categorias (D16s) depende da IA. O revisor confere, e o que fica em dúvida vai ao dono dos dados.
  - Planilha do Excel fica de fora: pediria um pacote novo (C23).
- **Revista em 2026-12-07 (fase 4):**
  1. **Código da IA, como exceção.** Quando nenhuma operação da lista fechada serve para uma coluna, ou a que existe não funciona nela, o preenchedor pode escrever uma expressão própria, desde que prove por que precisou.
     - **A prova:** as operações da lista que ele tentou, com os parâmetros, e por que cada uma falhou. O Python roda cada uma de novo na coluna inteira; se alguma lê todas as linhas, o código é recusado.
     - **A expressão:** uma linha que recebe as colunas brutas da linha e devolve um valor, examinada pela árvore de sintaxe do Python antes de rodar. Passam só operações de texto e de conta e uma lista curta de funções e métodos. Ficam proibidos import, arquivo, rede, nomes com "__", laços, funções novas, potência, multiplicação que não seja de números, e o que faz um texto crescer sem limite. A expressão precisa usar ao menos uma coluna, para não ser um valor escrito pela IA. Ela roda num processo Python separado e isolado, com tempo máximo.
     - **O julgamento:** o revisor da base recebe o código, a prova, a conferência do Python e a amostra de antes e depois, e aceita ou não. Aceito, o código é usado e entra na hora no registro (`saidas/codigo_da_ia.sqlite`), com o estado "a verificar", para o dono dos dados rever depois. Recusado, a coluna fica "não dá", e a dúvida vai ao dono dos dados.
     - **Nunca nas ligações:** telefone, conta, sócio e endereço de entrega só entram como código calculado.
     - **Motivo:** uma base real traz formatos que nenhuma lista fechada prevê, e parar a preparação por cada um deles custa mais do que conferir uma expressão. A prova e o registro mantêm a exceção rara e visível, e um caso que se repete pode virar uma operação nova da lista.
     - **Riscos:** o texto da base é lido pela IA e pode trazer uma instrução escondida para ela escrever código malicioso; por isso a expressão tem lista fechada do que pode e roda isolada. Um número pode ser lido errado por um código novo; as checagens na coluna inteira, o revisor e o registro reduzem esse risco, mas não o eliminam. Os números continuam saindo do Python, que roda a expressão, mas nesses casos a regra de leitura é da IA.
  2. **Partes de uma tabela.** Uma tabela do formato interno pode vir de mais de uma parte do de-para (dois arquivos, ou duas colunas do mesmo arquivo, como telefone 1 e telefone 2), e as partes são somadas. Não é uma operação nova: cada parte segue as mesmas regras.
  3. **Código calculado pelo nome da coluna.** O código de uma ligação é calculado a partir do valor bruto normalizado (sem acento, espaço nem pontuação) e do nome da coluna, sem a tabela: o mesmo sócio tem o mesmo código em todas as tabelas em que aparece.
  4. **Campos da porta A.** A camada de entrada preenche, pela conversa, só o que a base deixou vazio entre: o valor pedido, o prazo pedido, os produtos do pedido (categoria e valor) e as compras totais do lojista (dependência, com a fonte "declarada"). Cada um tem no contrato a pergunta fixa feita ao vendedor quando a conversa não traz o valor (D13): ela pede o fato, sem indicar que resposta ajudaria. As contradições com a base ficam para a fase 7, porque precisam do motor.
  5. **Uma rodada de perguntas.** O que falta é perguntado de uma vez; o que ainda faltar depois volta como "falta dado".
  6. **Agrupamento e "juntar textos".** Uma tabela do de-para pode ter um agrupamento: as linhas da base com o mesmo valor numa coluna do formato interno (por exemplo, o pedido) viram uma linha só, e as colunas de texto com a operação "juntar_textos" juntam os textos do grupo, um por linha, na ordem de uma coluna de data e hora (ou na do arquivo). O de-para só diz quais colunas usar; quem junta é o Python.
     - **Motivo:** a conversa do vendedor chega como uma linha por mensagem, e o formato interno guarda a conversa inteira de cada pedido. Mudar a forma (várias linhas em uma) não cabe numa operação por linha nem numa expressão de uma linha.
     - **Regras:** numa tabela agrupada, cada coluna é a do grupo ou junta textos; "juntar_textos" só existe numa tabela agrupada; mensagem vazia não entra; o grupo sem nenhum texto numa coluna obrigatória vai para a quarentena. O balanço passa a contar as linhas juntadas: entram = saem + quarentena + juntadas.
     - **Limite:** só textos se juntam. Somar ou contar linhas de um grupo continua fora do de-para: conta é do motor.
  7. **O de-para é pedido em pedaços.** Um pedido por grupo de tabelas, em sequência; cada pedaço pronto é conferido pelo Python e fica salvo, e a próxima execução não o pede de novo. Cada pedaço recebe de onde vêm as chaves dos pedaços anteriores, para ligar as tabelas pelo mesmo identificador. Motivo: respostas menores saem mais rápido, uma falha perde só um pedaço, e um pedido que junta todos os dados de pessoas numa resposta só foi barrado pelo filtro de segurança do provedor.
  8. **O perfil não mostra quem é quem.** Fora das colunas de categoria, o perfil mostra só o formato dos valores (letra vira "a" ou "A", dígito vira "9"); número com 8 dígitos ou mais (documento, telefone, conta) vai sempre só pelo formato, e a amostra ao revisor segue a mesma regra. Datas e quantias mostram o valor, porque o formato delas é o que importa. Motivo: o preenchedor precisa do formato, não do valor, e nenhum dado que identifique alguém precisa ir à IA.
  9. **Duas operações a mais na lista fechada, e cada pedaço conferido antes de seguir.**
     - **Traduzir a célula vazia:** a tradução aceita o valor vazio (`de: ""`) só quando o perfil mostra vazios na coluna. Serve às colunas de marca, em que só um lado é marcado (por exemplo, só a nota cancelada leva marca, e vazio quer dizer "não cancelada"). Quando o vazio quer dizer "não se sabe", ele não é traduzido. Motivo: sem isso, a coluna obrigatória ficava vazia e quase todas as linhas iam para a quarentena; o código da IA serviria, mas é exceção, e o caso é comum em ERP.
     - **Chave de várias colunas:** a junção liga por uma ou mais colunas, na mesma ordem dos dois lados. Motivo: em ERP, o cliente costuma ser código + loja, e só a combinação é única. Com uma coluna só, a junção ficava ambígua e a linha ia para a quarentena.
     - **Checagem ao fim de cada pedaço:** cada pedaço é aplicado com os já prontos e conferido antes de ser salvo. Se falha, o dono dos dados escolhe refazer (com a nota das checagens: contagens e motivos, sem valores da base), seguir (salvo, com as falhas, para a revisão ver) ou parar. A ligação com uma tabela de um pedaço que ainda não foi pedido só é conferida no fim. Motivo: um pedaço ruim aparecia só no fim, depois de todos os outros pedidos.
- **Revista em 2026-12-08 (fase 4, primeira preparação do conjunto de desenvolvimento):**
  10. **Somar num grupo.** Revê o limite do item 6. Numa tabela agrupada, a operação "somar" (só para reais e inteiro) lê cada linha como "ler_numero" e dá ao grupo a soma exata das suas linhas. Um filtro próprio da coluna ("somar_so_quando", no formato dos filtros da tabela) faz as linhas que não passam somarem zero. O grupo pode ser feito por mais de uma coluna (por exemplo, o pedido e o mês).
     - **Motivo:** o SCR chega com uma linha por operação e faixa de vencimento, e os recebíveis, com uma linha por unidade; o formato interno guarda um total por pedido e por mês. Quem soma continua sendo o Python, com os números lidos pela lista fechada; o de-para só diz o que somar.
     - **Limite:** contar linhas continua fora do de-para.
     - **Risco:** somar a faixa errada (por exemplo, dívida a vencer como vencida). O filtro só cita valores do perfil, e o revisor confere o sentido; quando a faixa certa não aparece na base, o filtro é escrito pelo que fica de fora ("fora_de"), para dar zero hoje e continuar certo depois.
  11. **Quatro opções na junção**, todas de sim ou não (menos os filtros), sem texto livre:
      - **sem pontuação:** a chave é comparada só pelas letras e dígitos, sem diferença de maiúsculas. Motivo: o bureau grava CPF e CNPJ com pontuação, e os outros arquivos, sem; letras entram porque o CNPJ passa a ter letras em 2026, e a base já traz alguns;
      - **emendar as colunas:** as colunas da chave de cada lado viram um valor só, na ordem, e os lados podem ter números diferentes de colunas. Motivo: a Receita traz o CNPJ em três colunas, e o ERP, numa só;
      - **só linhas com par:** a linha sem par do outro lado fica fora da tabela, contada à parte, como num filtro. Motivo: o bureau e os limites cobrem todos os lojistas, e a tabela quer só os que têm pedido. Para um formato errado não esvaziar uma tabela em silêncio, a checagem das junções falha quando uma delas deixa uma parte inteira sem linhas;
      - **filtros da junção:** só as linhas do outro arquivo que passam neles entram na junção, e eles olham só colunas desse arquivo. Motivo: o ERP guarda linhas apagadas, que repetem a chave de uma linha válida e deixavam a junção ambígua.
      - Chave com uma parte vazia não acha par: duas células vazias não são a mesma chave.
  12. **Separar uma célula em várias linhas.** Uma parte da tabela pode dizer que uma coluna bruta traz vários valores, separados por um sinal de uma lista fechada (vírgula, ponto e vírgula, barra vertical, barra ou espaço). O Python faz uma linha por valor, depois das junções e antes dos filtros; pedaço vazio não vira linha. Separar e agrupar não convivem na mesma parte. O balanço conta as linhas a mais.
      - **Motivo:** a Receita traz as atividades secundárias de uma empresa numa célula só, e o formato interno guarda uma atividade por linha. Mudar a forma não cabe numa operação por linha nem numa expressão de uma linha.
  13. **Traduzir o vazio que vem de uma junção.** Revê o item 9. A tradução do vazio vale também para a coluna de um arquivo ligado por uma junção em que a linha sem par segue (sem "só linhas com par"), porque ali a linha sem par fica com a coluna vazia.
      - **Motivo:** quem não aparece no arquivo de ocorrências baixadas não tem dívida quitada ("não"), e sem a tradução a coluna ficava vazia ("não se sabe", que pesa contra).
      - **Cuidado:** o vazio só é traduzido quando tem sentido claro; se a ausência quer dizer "não consultado", ele fica vazio.
  14. **A lista do dono dos dados no perfil.** Revê o item 8. A configuração de cada ambiente traz a lista das colunas da base que o perfil mostra com os valores de verdade (`perfil.mostrar_inteiras`), todos até 500 distintos. É só para descrições e códigos fiscais de produto, nunca para dado de pessoa. Coluna da lista que não existe na base, ou que traz CPF ou CNPJ escrito, para a preparação. A lista vale só para a base do próprio ambiente: a do conjunto de demonstração é escrita antes da rodada final, sem abrir o conjunto (D8).
      - **Motivo:** a categoria de cada produto (D16s) é traduzida da descrição. Com a regra do item 8, as descrições apareciam só pelo formato, e a categoria era adivinhada pelo grupo do produto. Subir o limite geral do perfil mostraria também nomes, endereços e documentos.
      - **No mesmo item 8:** CPF e CNPJ escritos com pontuação e telefone com o código do país passam a contar como documento, e a coluna que tem algum deles nunca é listada inteira. Antes, numa coluna com poucos valores, eles apareciam inteiros.
      - **Risco:** a lista abre uma exceção na regra de privacidade; ela é curta, escrita na configuração, e conferida contra documentos escritos.
  15. **Cada pedaço recebe as chaves de todos os outros.** Revê o item 7. O pedaço pedido recebe de onde vêm as chaves das tabelas de todos os outros pedaços, feitos antes ou salvos, inclusive os que vêm depois na ordem, e a expressão, quando a chave é código da IA.
      - **Motivo:** um pedaço refeito sozinho precisa dar ao mesmo lojista, pedido ou sócio a mesma chave que os pedaços que ficaram; sem isso, a ligação entre as tabelas podia se perder.
  16. **Código calculado de telefone e conta.** Revê o item 3. No telefone, o código usa só os dígitos de todas as colunas de origem, emendados (o DDD pode vir numa coluna à parte), sem os zeros à esquerda e sem o 55 do país. Na conta, cada parte (banco, agência, número, dígito) perde os zeros à esquerda. As outras ligações seguem como no item 3.
      - **Motivo:** o mesmo telefone chegava como "+55 16 9…", "(16) 9…" e com o DDD em outra coluna, e dava códigos diferentes. Isso quebrava o sinal de lojistas ligados pelo telefone (D16i).
      - **Risco:** um número local sem DDD continua diferente do mesmo número com DDD.
  17. **Junção pela linha mais recente.** Quando o outro arquivo pode ter mais de uma linha com a mesma chave, a junção pode ficar com a de data mais recente. Com uma data deste lado (a do pedido), só contam as linhas de data até ela, inclusive o mesmo dia. Data que não se lê não conta, e um empate na data mais recente continua ambíguo (quarentena). Quem compara as datas e escolhe é o Python.
      - **Motivo:** a mesma pessoa consultada duas vezes no bureau deixava a junção ambígua, e o sócio perdia o score e as restrições. Vale a informação mais recente que se tinha na data do pedido, e nada de depois dele (D9).
  18. **Orientações do dono dos dados.** As respostas do dono dos dados às dúvidas sobre o significado de uma base (o que um código quer dizer, que linhas ficam fora, de onde vem um dado) ficam na configuração do ambiente (`orientacoes_da_base`), como a lista do perfil (item 14), e vão ao preenchedor e ao revisor da base como fato. O que vale para qualquer base (o que é negativação, dívida relevante, o que quita um título) não fica ali: vai para o contrato e para a política.
      - **Motivo:** a D26 manda a dúvida ao dono dos dados e grava a escolha, mas a escolha ficava só no registro da preparação. Um pedaço pedido de novo não a recebia, e o revisor apontava de novo o que já estava decidido.
      - **Risco:** é texto livre no pedido à IA. Ele vem da configuração, escrita pelo dono dos dados, e não da base; o revisor confere que o de-para o segue.
  19. **O perfil diz que formato lê cada coluna.** Para cada coluna, o Python roda a leitura do de-para com cada formato de data e cada par de separadores de número da lista fechada, em todos os valores distintos. O perfil mostra os que leem todos ("lê como"), e o preenchedor escolhe entre eles. O formato é o do valor bruto: numa coluna do tipo mês, uma data completa serve, e o Python guarda o ano e o mês.
      - **Motivo:** o preenchedor escolhia o formato pelo nome, olhando o formato do valor, e errava quando o nome não dizia tudo. Por exemplo, ele não sabia que "aaaa-mm-dd hh:mm" também lê o "T", os segundos e o fuso. Num erro desses, a coluna inteira ia para a quarentena, ou o preenchedor escrevia código com uma prova falsa. Escolher no que o Python testou troca um palpite por uma conferência. Mostra só nomes de formato, nunca valor, também nas colunas que mostram só o formato do valor (item 8).
      - **Limite:** quando mais de um formato lê todos os valores, a escolha continua com o preenchedor (por exemplo, a ordem de dia e mês, ou o separador de milhar de um número sem milhar). Uma coluna que mistura formatos não tem "lê como", e a exceção do código continua valendo para ela.
  20. **Operação ler_cnpj.** A lista fechada ganha uma operação para colunas de código que guardam um CNPJ. Com uma coluna, o Python tira a pontuação, põe as letras em maiúsculas e completa o zero que um número inteiro perdeu à esquerda (12 ou 13 dígitos). Com três colunas (básico, ordem e dígito, como a Receita divide), completa cada parte (8, 4 e 2) e junta. O resultado tem 14 caracteres: 12 letras ou dígitos e 2 dígitos no fim, como no CNPJ alfanumérico. O que não vira CNPJ vai para a quarentena com o motivo. O perfil mostra "lê como: cnpj" nas colunas em que ela lê todas as linhas. O Python recusa um código da IA que dê o mesmo que ela em todas as linhas: o preenchedor usa a operação, e o revisor não tem o que julgar.
      - **Motivo:** o código do lojista vem de quase todos os arquivos, em três formas: limpo, com pontuação e nas três partes da Receita. Sem a operação, o preenchedor escrevia um código de exceção em quase toda tabela: 22 numa só preparação, o caso que mais se repetia no registro. O revisor recusou os que só repetiam um CNPJ que já vinha limpo, e a coluna recusada ficava vazia: umas 46 mil linhas iam para a quarentena. A D26 prevê que um código que se repete vire operação da lista.
      - **Limite:** os dígitos verificadores não são conferidos (a base de desenvolvimento é fictícia). Um CNPJ que perdeu mais de dois zeros à esquerda vai para a quarentena, em vez de ser completado por palpite.
  21. **Endereço de entrega pelo CEP.** O código calculado do endereço de entrega usa só o CEP, com 8 dígitos: uma coluna de origem. Revê o item 3 para o endereço.
      - **Motivo:** o pedido traz a rua, o número, o bairro, a cidade, o estado e o CEP em colunas separadas, e o ERP traz a rua e o número juntos numa coluna. O código do texto inteiro nunca batia, e o sinal de endereço de entrega novo (D16k) ligava em todo pedido. Na base de desenvolvimento, pelo CEP, 76 dos 80 pedidos entregam num CEP já usado pelo lojista.
      - **Limite:** dois endereços no mesmo CEP contam como o mesmo (D16k revista).
  22. **Filtro maior_que.** Os filtros ganham um operador numérico: "maior_que", com um valor só, o corte, escrito com dígitos e, se houver, ponto decimal. A coluna é lida como número com os dois separadores do filtro (os mesmos de ler_numero), e a célula vazia ou que não se lê não passa. O Python confere que o corte é um número e que os separadores leem todos os valores da coluna (o "lê como" do perfil). Nos outros operadores, os separadores ficam nulos.
      - **Motivo:** "dívida relevante quitada" (D16b revista) é ter alguma negativação ou protesto baixado de mais de R$ 1.000 até a data do pedido. A junção com mais_recente fica só com a baixa mais recente da pessoa: uma baixa antiga acima do corte escaparia se depois viesse uma menor. Com o filtro na junção, só as baixas acima do corte entram, e mais_recente escolhe entre elas. Nenhuma operação da lista dizia "existe alguma acima de", e o código da IA, que roda linha a linha, não vê as outras baixas.
      - **Exceção:** é o único valor de filtro que não precisa estar no perfil, porque um corte não é um valor da base. Por isso o corte é o único número que o preenchedor escreve no de-para. Ele só usa o filtro quando o formato interno diz um corte em número, e o revisor confere que o corte é o desse texto.
      - **Limite:** só "maior que", estrito. "Menor que" e "a partir de" entram quando uma regra precisar. Na base de desenvolvimento, o resultado não muda: cada pessoa tem uma baixa só.
  23. **O que o revisor vê do código da IA.** Cada código vai ao revisor com o que o perfil viu em todas as linhas de cada coluna de origem: linhas, vazios, formatos e o "lê como". São só nomes e contagens, nunca um valor. A amostra traz, para cada coluna com código, até duas linhas em que as colunas do código têm valor.
      - **Motivo:** o revisor recusava códigos certos por não ver o formato dos valores ou por só ver linhas vazias. Na base de desenvolvimento, as cinco primeiras linhas dos sócios não tinham nenhuma dívida baixada.
- **Revista em 2026-12-08 (fase 5, preparação de staging com o mesmo conjunto de desenvolvimento):**
  - **O que se viu:** o mesmo conjunto, preparado duas vezes pelo mesmo preenchedor, deu de-paras diferentes. Mudaram a categoria de alguns produtos (e entre tabelas, dentro do mesmo de-para), a coluna de onde sai a categoria nas notas fiscais (código fiscal ou descrição), o código do vendedor, as fontes das contas do lojista e os filtros das garantias e das notas. As checagens do Python passaram nos dois. O revisor também variou: um código aceito numa revisão foi recusado na seguinte.
  - **Decisão:** o de-para continua sendo feito, revisto e aprovado uma vez por versão da base e por ambiente, e fica gravado; nenhuma análise depende de a IA repetir o mesmo de-para. O que é escolha do dono dos dados (a categoria de cada produto, o que entra nas categorias, quando uma garantia conta) vira orientação da base, igual em dev e staging, em vez de ficar ao julgamento do preenchedor.
  - **Motivo:** a variação entre duas rodadas mostra que o de-para tem decisões de julgamento. Gravar o aprovado deixa a análise reproduzível, e a orientação explícita tira a variação onde ela muda o resultado (o ciclo de giro por categoria, D16h, e a dependência).
  - **Limitações do de-para aprovado de staging:** as dívidas quitadas dos sócios ficaram vazias (o revisor recusou o código, e a coluna fica "não se sabe"); os recebíveis ficaram 3,5% menores que em dev (o filtro pelo tipo de obrigação tira 8 linhas de pedido e mês); e ficam pontos que não mudam esta base, mas podem mudar uma base futura: os códigos do SCR em listas fechadas ou por exclusão, "fechou devendo" lido das anotações negativas sem olhar se a empresa fechou, os protestos traduzidos só como 0 e 1, a origem das renegociações por identificador.
  - **Risco para a rodada final:** o de-para do conjunto de demonstração (prod) é feito uma vez, sem as orientações desta base (D8). As mesmas variações podem aparecer lá, e só o revisor e o dono dos dados as pegam.

### D27. Bandeiras: a IA muda a decisão só pelo que a nota não viu (2026-12-08)
- **Decisão:**
  1. **Bandeiras.** O Python lista, em cada análise, o que a nota não viu, cada item com o seu lado:
     - **contra:** os sinais de fraude batidos e os sinais à IA contra (devoluções, folga de pagamento caindo, renegociação, consultas de credores, carteira do vendedor);
     - **a favor:** a experiência no setor (D16j) e a nota baixa por falta de histórico, com que a política pede um crédito pequeno (D16b);
     - **depende:** a compra extraordinária.
  2. **Resposta obrigatória.** O Decisor responde cada bandeira com "pesa", "descartada" ou "mesmo fato" (é o mesmo fato que outra bandeira, e as duas contam como uma), sempre com o motivo. O Python confere (C32).
  3. **Prompts.** Os agentes e o Decisor são instruídos de que a nota já pesou os critérios dela: mudar a categoria só pelo que a nota não viu (as bandeiras, a conversa ou uma combinação de fatos que a nota não pega). Sem nada disso, manter. Quando uma bandeira contra pesa e o Decisor mesmo assim mantém, ele diz no motivo por que ela não basta.
  4. **O mesmo fato não conta duas vezes.** A empresa anterior do sócio fechada devendo e o lojista ligado a inadimplente podem ser o mesmo fato; o −2 do CPF dos sócios pode vir dele também, mas mede o crédito do sócio e já está na nota. Sinal de fraude não tem pontos: quem o pesa é a IA.
  5. **Fato contra para recusar** (D16a): vale um critério com pontos negativos, um sinal de risco batido ou uma bandeira contra. A folga de pagamento caindo passa a contar (na semântica, o sinal dela é o da folga, e não o do alerta).
  6. **O Decisor pode propor o analista** quando os pareceres se contradizem num ponto que decide o caso, ou quando os fatos não bastam (`mandar_para_analista`, versão 2).
- **Motivo:**
  - A IA existe para a borda que a conta não enxerga (D16a): a fraude que ainda consegue pontos e o lojista que merece mais do que a nota dá. Nas primeiras rodadas, os agentes reliam os critérios que a nota já tinha pesado e nunca subiam uma categoria.
  - A resposta obrigatória fecha uma falha silenciosa: se a IA ignorasse um sinal e mantivesse a decisão do motor, nada aparecia.
- **O que se viu** (12 pedidos de desenvolvimento escolhidos pela cauda, pelo Claude Code): nos 6 com sinal de fraude, a IA desceu uma categoria em 3, mandou 2 ao analista e manteve 1, explicando por que o sinal não bastava. Num dos 4 com sinal a favor, subiu uma categoria. Nos 2 limpos, manteve. As 22 bandeiras foram respondidas na primeira chamada, sem número fora da trilha.
- **Limitações:**
  - Pedidos parecidos podem ter respostas diferentes: a experiência no setor subiu a categoria num caso e foi descartada noutro de perfil parecido.
  - A IA não recusou nenhum caso de fraude; desceu ou mandou ao analista. O que segura o prejuízo nesses casos é o valor máximo de uma reposição (D16e).
  - Os agentes ainda rodam em todo pedido que chega a eles (ideia 18 em `docs/ideias.md`).

### D28. Quando uma análise vai à revisão (2026-12-08)
- **Decisão:** a análise fica marcada para revisão depois, com o motivo, em três casos:
  1. **IA diferente do motor:** a decisão final não é a de partida do Python;
  2. **sinal contra e decisão igual à do motor:** há bandeira contra (D27), e a decisão ficou igual à do motor;
  3. **juiz:** um ponto do juiz que, corrigido, poderia mudar a decisão (o juiz responde isso em cada ponto), ou um ponto de atributo proibido ou de limpeza (D17), que marca sempre.
  - O juiz continua só apontando (C1). Todos os pontos dele ficam gravados; quem decide a marca é o Python.
- **Motivo:**
  - O caso 2 é a falha silenciosa: a IA viu um sinal contra e não mudou nada. Pode estar certo, mas alguém precisa olhar.
  - O juiz apontava problemas de redação em quase toda análise (12 de 12 numa rodada), e a revisão perdia o sentido. Numa nova passada do juiz em 6 dessas análises, com a regra nova, ele marcou 3. Duas marcas eram pontos reais: um trecho da conversa que nenhum agente pesou, e uma bandeira usada para anular outra. A terceira era provável alarme falso de limpeza.
- **Limitações:**
  - O juiz não acha os mesmos pontos a cada passada: o número de pontos mudou em 4 de 6 análises julgadas de novo.
  - O juiz não recebe os glossários dos agentes (custo); ele confia na conferência de números do Python (C32).

### D29. Parcelas casadas com o giro (2026-12-08)
- **Decisão:** o crédito sai em parcelas mensais. O número de parcelas depende do nível de confiança, e o total cresce com a confiança, pouco. Ninguém recebe menos que antes das parcelas.
  1. **Nível de confiança,** pela categoria final (D16e) e pelos alertas (D16v):
     - **alta:** categoria de 100% e sem alerta;
     - **média:** 100% com alerta, 75% ou 50%;
     - **baixa:** 25%, ou lojista novo na distribuidora em qualquer categoria;
     - **pagamento único:** qualquer sinal de fraude batido;
     - a categoria 0 não tem nível (recusar).
  2. **Parcelas:** alta 4 (30, 60, 90 e 120 dias), média 3 (30, 60 e 90), baixa 2 (30 e 60). Sai sempre o número de parcelas do nível, todas iguais; os centavos que sobram vão um em cada parcela, a partir da primeira. A última vence no máximo em 120 dias (P12).
  3. **Parcela máxima:** o menor entre uma reposição (o valor máximo, D16e) e a margem do mês (compras mensais × margem do setor, 42,8%, P3), × a fração da categoria, × 0,8 se o momento está ruim (D16q). Nunca fica abaixo do teto de um pagamento só ÷ as parcelas do nível (em centavos, para cima).
  4. **Total do nível (o teto):** o teto de um pagamento só (valor máximo × fração × momento) × o multiplicador do nível: **alta 2, média 1,5, baixa 1**. Nenhum multiplicador fica abaixo de 1, e, com o piso da parcela máxima, o total nunca fica abaixo do teto de um pagamento só: ninguém recebe menos que antes das parcelas. Nunca passa da parcela máxima × as parcelas do nível; com o número de parcelas sempre no máximo, nenhuma parcela passa da parcela máxima.
  5. **Sinal de fraude:** pagamento único, no prazo máximo (ciclo efetivo + 15 dias, até 90, D16f), sem passar do prazo pedido. O total é o teto de um pagamento × o multiplicador da baixa (1): ninguém com sinal de fraude recebe mais que a baixa, e o crédito dele fica igual ao de antes das parcelas.
  6. **Depois do teto, como antes:** valor permitido = teto − (saldo devedor na Robbin + limites dados e não usados), no máximo o teto da escada (D16f, D16g). O valor final continua o menor entre o pedido, a proposta da IA e o permitido, e é dividido nas parcelas do nível.
  7. **O prazo pedido não limita a oferta.** O critério "prazo pedido × ciclo" (D16d) continua lendo o prazo pedido.
  8. **Liberação em partes na baixa:** uma parcela por parte. A primeira metade é liberada agora e paga em 30 dias; a segunda é liberada depois desse pagamento em dia e paga em 60 dias.
  9. **A IA não escolhe parcelas.** Se ela sobe ou desce uma categoria (D16a), o nível e as parcelas mudam junto. Ela continua podendo propor um valor menor.
  10. **Segunda barreira nas travas:** o código confere que nenhuma parcela passa da parcela máxima e que nenhum vencimento passa do prazo do nível. Se passar, o pedido vai ao analista.
  11. **O que a decisão grava:** o nível, o número de parcelas e o cronograma (número, vencimento em dias e valor de cada parcela). O prazo da decisão passa a ser o vencimento da última parcela.
- **Motivo:**
  - No conjunto de desenvolvimento, o pedido típico é de cerca de um mês de compras, e o valor máximo era uma reposição (ciclo mediano de 15 dias). A mediana concedida era 24% do pedido. A política premia o pedido de reposição recorrente (até 1,2× a compra média mensal, D16d), mas o valor não deixava concedê-lo.
  - Cada parcela sai do que a loja gera naquele mês: a parcela máxima cabe na margem do mês, e o lojista tem mais chance de ter o dinheiro em cada vencimento.
  - **Parcelar não é emprestar muito mais.** O número de parcelas diz como o pagamento se espalha no tempo. Se o total fosse a parcela máxima × as parcelas, 4 parcelas dariam até 4 margens do mês (2,2× o total de hoje, na simulação de desenvolvimento). O multiplicador faz o total crescer com a confiança, e não com o número de parcelas.
  - **Ninguém recebe menos que antes.** As parcelas são um ganho para quem merece confiança (a alta e a média), não um corte para os demais. Onde a incerteza é maior (a baixa e o sinal de fraude), o total fica igual ao de antes, sem ganho, e o sinal de fraude continua pagando de uma vez. O lojista novo já é cortado antes das parcelas: o valor máximo dele sai dos negócios parecidos com desconto de 50% (D16g), e a liberação em partes é obrigatória (D16f).
  - Sempre o máximo de parcelas do nível é a regra mais simples de explicar e dá a menor parcela ao lojista.
  - O prazo pedido não limita porque o vendedor o pediu pensando num pagamento só.
- **O que se viu** (medição dos 80 pedidos de desenvolvimento, só regras): 46 pedidos saem com parcelas: 7 na alta, 19 na média, 14 na baixa (12 deles lojistas novos) e 6 em pagamento único. O total concedido fica em 1,41× o de antes (alta 1,53×, média 1,49×, baixa e pagamento único 1,00×), e nenhum pedido recebe menos que antes. Quatro pedidos passam de aprovar uma parte para aprovar. A parte mediana do pedido concedida é de 100% na alta, 51% na média, 14% na baixa e 8% no pagamento único. A maior parcela fica em 36% das compras mensais, abaixo da margem de 42,8%.
- **Riscos e limitações:**
  - Mais dinheiro emprestado, e por mais tempo: na alta, sempre 120 dias, acima do prazo médio público da Robbin (P6, P12).
  - O case não mede inadimplência (D9, D24): não se sabe se ela sobe junto.
  - Com giro lento (ciclo efetivo acima de cerca de 26 dias), a margem do mês limita o ganho da alta e da média, e o piso garante o total de antes. Aí a parcela pode passar da margem do mês, como o pagamento único de antes já passava.
  - A baixa fica com créditos pequenos (o menor de desenvolvimento: R$ 232,10, em 2 parcelas). Um valor mínimo que valha a operação fica para depois.
  - O saldo devedor desconta do total, e não do que o lojista já paga por mês.
  - Os níveis e os multiplicadores são julgamento de política, sem calibração (D9).
  - Ficam de fora: ler as parcelas pedidas pelo vendedor ("120 dias em 4 parcelas" vira um prazo pedido de 120 dias), a IA escolher parcelas, taxa ou juros (D13), carência e parcelas de valores diferentes.

### D18. Sem gabarito; a medição com IA é um benchmark de casos-chave (2026-12-08)
- **Decisão:** o dono da política não decide pedidos à mão para comparar com o método. Na entrega, a medição com IA cobre uns 20 casos-chave do conjunto de desenvolvimento, em staging: o benchmark, gravado em `avaliacao/benchmark.yml`.
  - O Python monta a lista sem IA (`uv run python -m avaliacao.benchmark staging`), a partir da decisão só com regras dos 80 pedidos.
  - Saem os óbvios: categoria 100%, sem alerta e nível alta. Neles, a conta resolve e a IA não tem o que acrescentar.
  - Cada um dos outros recebe as etiquetas que o fazem útil:
    - nos que chegam aos agentes: sinal de fraude, sinal contra ou a favor, caso de borda, lojista novo, compra extraordinária, categoria de 50% ou menos, nível médio ou baixo, saldo devedor;
    - a conferência das parcelas que estava pendente (D29);
    - como contraste, até 2 de cada caminho sem agentes: regra dura, dado faltando e o Python mandando ao analista.
  - A lista sugere 20 que cobrem cada etiqueta, numa ordem fixa dada pela impressão da base. O dono da política escolhe os casos a partir dela.
- **Motivo:**
  - A política já foi ajustada caso a caso no conjunto de desenvolvimento. Um gabarito feito à mão nesses mesmos casos mediria o quanto o método repete esses ajustes.
  - No conjunto de demonstração, o gabarito pediria a rodada em prod, que saiu da entrega (D8 revista).
  - Os casos óbvios não mostram nada da IA. Os casos-chave mostram onde a IA age e onde ela mantém a conta.
- **Consequências:**
  - A concordância com o dono da política sai dos indicadores medidos. Fica desenhada para produção, medida pelas escolhas dele na revisão (C1) e pelas reversões do analista (D24 revista).
  - O relatório mostra, ao lado do benchmark, os 80 pedidos decididos só com regras.
- **Limitações:** as taxas do benchmark valem para os casos escolhidos, não para a carteira, e os casos vêm do conjunto em que o programa foi ajustado (D8). O relatório diz as duas coisas.
- **Revista (fase 9): os resultados publicados cobrem os 80 pedidos de staging.**
  - **Decisão:**
    - Os 80 pedidos de staging rodaram com IA, e `docs/resultados.md` sai do ambiente inteiro: as taxas e os indicadores valem para a carteira de staging, e não só para os casos escolhidos.
    - Os 20 casos-chave continuam com a mesma função (cobrir cada etiqueta e escolher as fichas da estabilidade, D21) e ficam marcados na tabela dos casos.
    - O relatório só do benchmark continua disponível (`--benchmark`).
  - **Motivo:** com a carteira inteira rodada, mostrar só os casos escolhidos esconderia a maior parte do que foi medido. As taxas dos casos difíceis, sozinhas, não dizem como o método trata a carteira.
  - **Limitações:** os 80 continuam sendo do conjunto em que o programa foi ajustado (D8). As execuções vêm de duas origens, a API e o Claude Code, com os mesmos modelos e o mesmo fluxo (C27); o relatório diz quantas vieram de cada uma.

### D19. Limites de alerta dos indicadores (2026-12-08)
- **Decisão:** o relatório acende um aviso quando:
  - mandar para o analista passa de 30% das análises;
  - pedir dado passa de 20%;
  - a estabilidade fica abaixo de 90% (D21);
  - o custo por análise passa de US$ 0,70 no percentil 95 (o teto da D3);
  - o tempo até a decisão passa de 5 minutos no percentil 95;
  - a maior parcela passa da margem do setor (42,8%) das compras do mês, lida de `semantica/politica.yml`;
  - alguma análise tem a trilha incompleta;
  - o juiz marca mais da metade dos pareceres;
  - algum par gêmeo recebe decisão diferente.

  O aviso não muda nenhuma decisão. Os limites ficam em `semantica/indicadores.yml`, no campo `alertas` de cada indicador.
- **Motivo:** cada limite marca o ponto em que o indicador deixa de mostrar o que o método promete:
  - analista acima de 30% anula o ganho de ter IA;
  - pedir dado acima de 20% é custo para o vendedor;
  - 5 minutos fere a promessa de crédito rápido;
  - a parcela acima da margem seria um erro da conta (D29);
  - trilha incompleta impede revisar a decisão;
  - juiz marcando mais da metade deixa a revisão sem filtro;
  - par gêmeo com decisão diferente mostra que um substituto de atributo proibido pesou (D17).
- **Limitação:** os limites são julgamento, sem calibração, porque a base não traz desfecho (D9).

### D20. O erro de recusar não é medido (2026-12-08)
- **Decisão:** nenhum pedido recusado é aprovado de propósito para medir o erro de recusar, nem na demonstração nem no desenho de produção. O indicador `erro_de_recusar` sai da camada semântica.
- **Motivo:** aprovar quem o método achou arriscado tem custo real (a perda nesse grupo) e é uma escolha de política de crédito da operação, não do método.
- **Consequências:** o erro de recusar fica como limitação, dita no guia e nos resultados. Uma parte dele aparece quando o analista aprova um pedido que o método recusou (`reversao_pelo_analista`).
- **Risco:** sem essa medida, o método pode ficar rígido demais com o tempo sem que se veja. Os sinais a acompanhar são a taxa de recusa e as reversões do analista.

### D21. Estabilidade e "o método funciona" (2026-12-08)
- **Decisão:**
  - **Estabilidade:** 3 execuções de 8 pedidos do benchmark que passam pelos agentes, 2 por categoria de partida, numa ordem fixa dada pela impressão da base. Roda só depois de o benchmark inteiro ter execução gravada, e só se a cota do Claude Code der.
  - **Na demonstração, "o método funciona"** quando a estabilidade é de pelo menos 90% (a mesma decisão e categoria nas 3 execuções), nenhuma trava é contornada, nenhum número fica fora da trilha e a trilha está completa em todas as análises. Sem a estabilidade medida, o relatório diz que não dá para afirmar.
  - **Em produção,** a definição fica com os indicadores de depois (inadimplência por safra, perda esperada × realizada, recorrência, rentabilidade), sem números. A perda aceita por categoria é decidida quando houver a primeira safra observada.
- **Motivo:**
  - 3 execuções bastam para ver se a mesma ficha muda de decisão, a um custo de 2 análises a mais por pedido.
  - Os mínimos traduzem o que a demonstração consegue provar (D24): que o fluxo é estável, rastreável e fica dentro da política.
  - Sem desfecho, números de produção seriam inventados.
- **Limitações:** 8 pedidos é pouco: uma diferença muda a estabilidade em 12,5 pontos. Não há mínimo de concordância com o dono da política (D18).
- **Revista (fase 8, depois do primeiro resultado): mais 4 sorteados fora do benchmark.**
  - **Decisão:**
    - A estabilidade junta aos 8 do benchmark mais 4 pedidos sorteados fora dele, entre os que passaram pelos agentes. "O método funciona" usa o número das 12 fichas; o mínimo de 90% não muda.
    - O sorteio é uma ordem fixa dada pela impressão da base, com um sal próprio: quem refaz chega nos mesmos 4. Ele só acontece com o ambiente inteiro gravado.
    - O relatório mostra a soma e os dois grupos separados (os do benchmark e os sorteados).
  - **Motivo:** os 20 do benchmark foram escolhidos entre os casos difíceis (os óbvios ficaram de fora), e os 8 saíram deles. Sozinhos, eles medem a estabilidade onde ela é mais difícil, provavelmente abaixo da carteira. Os sorteados diminuem esse viés.
  - **Limitações:**
    - A revisão veio depois do primeiro resultado (87,5% nos 8); os dois grupos ficam no relatório para que isso se veja.
    - 12 pedidos ainda é pouco: uma diferença muda a estabilidade em 8,3 pontos.
    - Os 4 sorteados rodam só pelo Claude Code; as repetições dos 8 juntam a API e o Claude Code (C27).
    - A fórmula do indicador em `semantica/indicadores.yml` ainda dizia "8 pedidos do benchmark"; passou a dizer os 8 e os 4 sorteados na revisão seguinte, quando os indicadores saíram da versão.
- **Revista de novo (fase 8, depois do resultado das 12): a estabilidade conta execuções iguais, e os indicadores saem da versão de uma análise.**
  - **Decisão:**
    - **A conta:** em cada ficha repetida, contam as execuções com a decisão e a categoria mais comuns entre as 3 (3 de 3, 2 de 3 ou 1 de 3). A estabilidade é a soma dessas execuções ÷ as execuções das fichas repetidas: uma ficha com as 3 iguais vale 100%; com 2 iguais, 66,7%; com as 3 diferentes, 33,3%.
    - **A régua não muda:** "o método funciona" pede estabilidade de pelo menos 90%, com as mesmas conferências.
    - **O relatório** mostra só a conta nova: por grupo (os do benchmark e os sorteados), as execuções iguais e a estabilidade; por ficha que variou, quantas execuções foram iguais.
    - **Os indicadores (`semantica/indicadores.yml`) saem da impressão digital da semântica de uma análise** (`fluxo.trilha.impressao_da_semantica`). As execuções gravadas antes guardam a impressão com os indicadores; uma tabela no código (`fluxo.trilha.SEMANTICA_EQUIVALENTE`) diz qual impressão de antes é a mesma de depois, conferida no dia da mudança, antes de mexer nos indicadores.
  - **Motivo:**
    - A conta por ficha trata igual a ficha que mudou numa execução e a que mudou nas três. A conta por execução distingue as duas, e com poucas fichas cada diferença pesa menos: em 12 fichas, uma execução diferente tira 2,8 pontos, e não 8,3.
    - Os indicadores medem as análises depois de gravadas e não chegam ao motor nem aos agentes. Mudar a conta de um indicador não muda nenhuma decisão, e não deve tirar as análises gravadas da versão atual nem obrigar a rodá-las de novo.
  - **Consequências:**
    - Com a mesma régua de 90%, a conta nova é mais tolerante: em 12 fichas, cabem até 3 fichas com uma execução diferente; na conta anterior, cabia 1.
    - Mudar os indicadores não muda mais a versão; mudar qualquer outro arquivo da semântica, sim. Um teste confere que nenhum agente recebe um indicador (nem no glossário, nem nos prompts).
  - **Limitações:**
    - A mudança veio depois do resultado das 12. Pela conta anterior (fichas com as 3 execuções iguais), as 12 deram 83,3%, abaixo da régua; pela conta nova, 94,4%. Os dois números ficam registrados aqui.
    - A tabela de equivalência vale só para a impressão conferida; uma análise gravada com outra semântica continua de outra versão.
    - A telemetria das chamadas de IA continua registrando a impressão de toda a semântica, com os indicadores: ela serve para consulta e não decide o que conta como a mesma versão.

## Pendentes

Em ordem: primeiro as que mudam a forma do plano, depois o negócio.

### 1. Que mudam a forma do plano
- **C11. Qual segundo provedor.** Decide-se quando houver conta em outro provedor. O Databricks oferece modelos de vários fornecedores pelo próprio serviço (Model Serving), com acesso limitado na Free Edition ("certos modelos não disponíveis"); pode ser um caminho para testar um segundo provedor sem outra conta. Não foi investigado na fase 3; fica para quando houver necessidade.

### 2. Arquitetura
- **D1** (pacote do segundo adaptador) e **D6** (juiz de outro provedor): quando houver outro provedor.
