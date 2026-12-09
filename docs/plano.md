# Plano do case, refeito como comitê de tecnologia

Versão de 2026-12-06.

## 0. Por que o plano foi refeito

O plano anterior ia direto para o código (motor, agentes, site). Faltavam quatro coisas:

1. **Camada semântica.** Antes de calcular "ticket médio" ou "pago em dia", é preciso escrever o que cada termo significa, com que fórmula, em que janela de tempo e para responder a que pergunta de negócio. Sem isso, o número pode estar certo e mesmo assim não responder à pergunta, ou a IA pode confundir termos parecidos (exemplos na seção 3).
2. **Independência de provedor de IA.** O plano antigo usava só a API da Anthropic. Agora é obrigatório: o sistema tem de entregar resultado útil com qualquer provedor; sem nenhum, só a regra dura decide e o resto espera a IA voltar (D25).
3. **Arquitetura medalhão com ambientes** (bronze, prata, ouro; desenvolvimento, homologação, produção) e **qualidade de dados medida** em cada camada.
4. **Indicadores de sanidade** em três frentes: dados, IA e, principalmente, negócio.

Situação de partida: ainda não existia nenhum código, então nada precisou ser desfeito.

Uma observação sobre os requisitos que originaram esta revisão: eles traziam exemplos de outro domínio (cirurgia, contrato, "urgência" e "emergência" na saúde). Os princípios foram adotados, e os exemplos foram traduzidos para crédito B2B na seção 3.

### Fontes consultadas (2026-12-06)

| Assunto | Fonte |
|---|---|
| Dimensões de qualidade, quarentena, monitoramento | databricks.com/discover/pages/data-quality-management |
| Medalhão (o que vai em cada camada) | docs.databricks.com/aws/en/lakehouse/medallion |
| Ambientes por catálogo, donos, permissões | docs.databricks.com/aws/en/data-governance/unity-catalog/best-practices |
| Camada semântica (metric views) | docs.databricks.com/aws/en/metric-views/ |
| Expectativas de qualidade (avisar, descartar, falhar) | docs.databricks.com/aws/en/dlt/expectations |
| Como um agente de dados acerta perguntas de negócio | docs.databricks.com/aws/en/genie/best-practices |
| Gateway de IA (limites, orçamento, fallback, registro) | docs.databricks.com/aws/en/ai-gateway/ |
| Rastreamento e avaliação de IA (MLflow) | docs.databricks.com/aws/en/mlflow3/genai/tracing/ e .../eval-monitor/ |
| Limites da conta gratuita (Free Edition) | docs.databricks.com/aws/en/getting-started/free-edition-limitations |
| Zona de pouso em volumes, catálogo por ambiente | learn.microsoft.com/azure/databricks/lakehouse-architecture/deployment-guide/delta-lake e docs.databricks.com/aws/en/getting-started/starter-journey/data-governance-strategy/small-organizations |
| Metric views (YAML, Public Preview) | docs.databricks.com/aws/en/business-semantics/metric-views/yaml-reference |
| Ler tabelas do computador (conector SQL, login OAuth) | docs.databricks.com/aws/en/dev-tools/python-sql-connector |
| Databricks Connect e versões de Python | docs.databricks.com/aws/en/dev-tools/databricks-connect/requirements |
| Lakebase e tabelas sincronizadas (modos, *change data feed*, chave primária) | docs.databricks.com/aws/en/oltp/projects/ e docs.databricks.com/aws/en/oltp/projects/sync-tables |
| Tabelas de streaming (cada linha processada uma vez) | docs.databricks.com/aws/en/ldp/concepts/streaming-tables |
| Versões e histórico de tabelas Delta | docs.databricks.com/aws/en/tables/history |
| Saída estruturada, parâmetros, uso, cache, erros (Anthropic) | platform.claude.com/docs (structured-outputs, thinking, messages, prompt-caching, errors, rate-limits, batch-processing, reduce-hallucinations) |
| Saída estruturada, `seed`, cache, limites (OpenAI) | developers.openai.com/api/docs/guides (structured-outputs, advanced-usage, prompt-caching, rate-limits, reasoning) |
| Saída estruturada (Google Gemini) | aistudio.google.com/docs/structured-output |

Clientes, setores e modelo da Robbin (pesquisa pública de 2026-12-06, usada na decisão D11; o que vem de entrevista é premissa, não fato):

| Assunto | Fonte |
|---|---|
| Clientes e setores declarados no site | robbin.com.br |
| Parceiras nomeadas, modelo do cartão co-branded | braziljournal.com/a-robbin-de-dois-ex-itau-quer-ajudar-o-varejista-a-parcelar-suas-compras (21/05/2026) |
| Clientes, plataforma com indústrias e distribuidores | exame.com/negocios/quem-e-a-fintech-que-captou-us-108-milhoes-para-levar-credito-a-pequenas-empresas/ (28/06/2026) |
| Cantu como primeira parceira, público-alvo, política por setor | letsmoney.com.br/podcasts/robbin-credito-pj-industria/ (08/09/2026) |
| Assistente de crédito por WhatsApp para indústrias e distribuidores (conteúdo de marca) | finsidersbrasil.com.br/giro-noticias/robbin-lanca-robbinson-agente-de-ia-que-reduz-prazo-para-concessao-de-credito-b2b/ (02/12/2026) |

Setor (consulta de 2026-12-07, usada na decisão D16h):

| Assunto | Fonte |
|---|---|
| Margem de comercialização, compras e estoques do comércio de peças e acessórios para veículos (grupo 45.3), 2024 | IBGE, Pesquisa Anual de Comércio, tabela 10645 do SIDRA (sidra.ibge.gov.br/tabela/10645) |
| Taxa de margem de comercialização, série 2018–2023 | IBGE, Pesquisa Anual de Comércio, tabela 1418 do SIDRA (sidra.ibge.gov.br/tabela/1418) |

O que essas fontes mudaram no plano está marcado com **[fonte]** ao longo do texto.

---

## 1. O comitê: quem faz o quê

Cada papel tem um entregável e um **poder de veto**: a fase seguinte não começa enquanto o papel responsável não aprovar a anterior. No case, os papéis foram simulados com IA (decisão C14), menos o de dono do negócio e da política, que é o autor do projeto. A separação serve para que nenhuma etapa seja pulada.

| Papel | O que entrega | O que pode vetar |
|---|---|---|
| **Dono do negócio e da política de crédito** | Perguntas de negócio, política (`politica.md`), decisões de corte e peso | Qualquer coisa. Só ele decide critério, peso e corte |
| **Especialista de negócio em crédito B2B** | Lista de termos, pares de confusão, sinais de risco e de oportunidade, premissas (`premissas.md`) | Métrica que não responde a uma pergunta de negócio |
| **Engenheiro de analytics** (camada semântica) | `semantica/`: cada termo e métrica com definição, fórmula, janela, grão e fonte | Código que calcula algo que não está na camada semântica |
| **Engenheiro de dados** | Contrato de dados, pipeline medalhão, ambientes, expectativas de qualidade | Dado que entra no ouro sem passar pelas expectativas |
| **Analista de dados** | Perfil da base recebida (o que tem, o que falta, distribuições) e relatório de qualidade | Rodada final sobre base que não foi perfilada |
| **Cientista de dados** | Desenho da avaliação: conjunto de referência, separação desenvolvimento/avaliação, estabilidade, indicadores pós-decisão | Afirmar que "o método funciona" sem medição |
| **Engenheiro de IA** | Porta de IA e adaptadores, saída estruturada, orçamento de tokens, roteamento, fallback, registro de sanidade | Chamada de IA fora da porta, ou sem registro |
| **Engenheiro de software e qualidade** | Máquina de estados, trilha, idempotência, testes | Fase que não passa em `uv run pytest` |
| **Risco de modelo e governança** | Regras de auditoria: o que precisa ficar gravado, explicabilidade interna do parecer (para o time de produto; não vai ao vendedor, D13), viés, LGPD no desenho | Decisão sem trilha ou parecer com número que não veio do Python |

---

## 2. A ordem, com portões

Cada fase termina num **portão**: uma lista de condições verificáveis. Sem passar no portão, a fase seguinte não começa. A ordem segue o que cada especialista faria: primeiro entender a pergunta, depois o significado e o formato interno, e só então os dados, o motor e os agentes. A porta de IA vem antes dos dados porque a base chega no padrão de quem a fez e só chega ao formato do produto pela camada de preenchimento, que usa a IA (D26).

### Fase 0. Enquadramento (dono do negócio + especialista de negócio)
- **Perguntas de negócio (decisões D13 e D13b).** São o que o método precisa saber responder; não aprovam critério, peso nem corte, que são da fase 1.

  *Antes de decidir: entender o caso*
  1. Por que este lojista não estava pré-aprovado? (cliente novo na distribuidora, dado faltando, logo abaixo do corte, motivo grave). A resposta define o caminho da análise.
  2. Ele está atrasado com a Robbin agora? Já atrasou antes? (qualquer fornecedor; atraso em aberto é recusa automática, D23)
  3. Quem é a empresa e quem está por trás dela? (cadastro público, sócios e outras empresas deles, tempo no setor)
  4. Como é a relação dele com a distribuidora? (há quanto tempo compra, com que regularidade, quanto, como paga)
  5. O pagamento dele está piorando? (a direção, não só a média: quem pagava antes do vencimento e passou a pagar no último dia)
  6. Quanto ele depende da distribuidora? (a parte das compras dele feita com ela)
  7. O pedido é coerente com o histórico dele? (tamanho em relação ao que costuma comprar, época do ano, linha de produto)
  8. O prazo cabe no ciclo de venda? (o vencimento cai depois de ele conseguir vender o estoque?)
  9. Para que é o crédito? Reposição recorrente ou compra extraordinária? Se é urgente, é urgência boa ("vendeu tudo") ou aperto de caixa?
  10. Há sinal de fraude? (CNPJ muito novo, troca recente de sócio, pedido fora do padrão, como comprar a prazo para revender à vista, padrão estranho do vendedor)
  11. Dá para confiar no que foi declarado? (o que veio da base e o que é só declarado pelo vendedor; se a conversa bate com a base; se o vendedor costuma exagerar)
  12. Ele consegue pagar? (compras e pagamentos recentes, bureau, quanto já deve à Robbin)

  *A decisão*

  13. Qual decisão, quanto, com que prazo e condição, sem passar do teto?
  14. Há uma forma de conceder com menos risco, em vez de recusar? (escada de limite, liberação em partes, prazo casado com a venda)
  15. Quanto a Robbin fica exposta a este lojista depois deste crédito, somando o que ele já deve com todos os fornecedores?
  16. Vale a pena conceder? Para a distribuidora (a venda, a recorrência, o aumento de consumo) e para a Robbin (receita × risco).
  17. Falta algum dado? O que perguntar ao vendedor?
  18. Quão segura é a decisão? O caso é claro ou está na fronteira? (responde quando mandar para o analista)
  19. O que fica registrado permite revisar a decisão depois? (o parecer interno, para o analista e o time de produto, e um eventual pedido formal de revisão, D13)

  *Depois: o método funciona?* (a base do case não traz desfecho, D9: as perguntas 20 a 23 e a parte da 24 que precisa de desfecho ficam desenhadas para produção; as outras são medidas na rodada, D24)

  20. Os aprovados pagaram? (inadimplência por safra, primeiro pagamento não feito)
  21. Voltaram a comprar? Compraram mais?
  22. O lojista deixou de ser exceção? (passou a ser pré-aprovado depois)
  23. A conta fechou? (receita − perda − custo da análise, incluindo tokens e tempo de analista)
  24. O método recusa demais? (taxa de aprovação; quantas vezes o analista reverteu a decisão, e em que direção; o erro de recusar não é medido, D20)
  25. A IA acrescenta algo além das regras? (as mesmas análises decididas só pelas regras, no modo de medição da D25)
  26. O método é estável e concorda com o dono da política? (mesma ficha, mesma decisão; em produção, o que ele mantém ao revisar, D18)
  27. O método é justo? (lojistas parecidos recebem decisões parecidas; nenhum atributo proibido pesa, nem por um substituto; pares gêmeos, D17)
  28. Foi rápido? (tempo até a decisão)

- **Decisões possíveis (confirmadas, D13):** aprovar, aprovar uma parte, aprovar com condição, pedir dado, mandar para analista, recusar.
- **O que o vendedor recebe (D13):** só a decisão e o que ele precisa para agir: valor, prazo e condição, se aprovado; o dado que falta, se "pedir dado"; "em análise", se foi para o analista; "não aprovado", se recusado. **O motivo não vai ao vendedor.** O parecer com a justificativa é interno, para o time de produto e para o analista. Motivo: dizer por que o crédito foi recusado ensina o vendedor e o lojista a reescrever a justificativa só para passar, e isso mina a confiabilidade da concessão.
- **Preço fora do escopo (D13):** o produto decide se concede, quanto, com que prazo e condição, mas não a taxa, que é do motor comercial da Robbin.
- **Portão:** o dono da política aprova as perguntas por escrito nesta seção. Aprovadas: primeira versão (D13) e expansão (D13b).

### Fase 1. Camada semântica e política (especialista de negócio + engenheiro de analytics + dono da política)
- Para cada termo: definição, fórmula, janela de tempo, grão (por pedido, por mês, por lojista), fonte (campo da base), sinal (bom ou ruim para o crédito), pergunta de negócio que responde, dono, e os termos com que ele **não** pode ser confundido.
- Em paralelo, a política (`politica.md`), uma pergunta de cada vez.
- **Candidatas a discutir** (`docs/ideias.md`, ideias 3 a 16): cadastro público da empresa; sócios e pessoas por trás do CNPJ; detalhes da relação com a distribuidora (mix, devoluções, cliente dormente, troca de vendedor); pagamento visto de perto (tendência do atraso, parciais, consultas de outros credores); o pedido por dentro (giro, época do ano, prazo × ciclo de venda); capacidade de pagar (faturamento, ciclo de caixa, recebíveis de cartão, Open Finance, dívida no sistema financeiro); formas de medir a dependência; crescimento depois de créditos anteriores; rede e contágio entre lojistas; histórico do vendedor; calendário e eventos regionais; presença física e digital; formas de conceder que reduzem o risco (escada de limite, liberação em partes, garantias); sinais da própria conversa. Cada uma passa pelos cinco filtros de `docs/ideias.md` e entra só se o dono da política aprovar, com definição, peso e corte; o que entrar passa para o contrato de dados (fase 2).
- **Ideias 2 a 16 decididas** (D16i a D16r): o que entrou virou critério novo (D16m, D16n), sinal de fraude (D16i, D16k, D16o, D16r), sinal à IA (D16j, D16k, D16l, D16p) ou ajuste do teto pelo momento da economia (D16q); o resto ficou como ideia com potencial (`docs/ideias.md`).
- **O valor do crédito (D16e)** também vira termos da camada: compras mensais (confirmadas ou só na distribuidora), negócios parecidos, categoria de produto, ciclo de giro por categoria e ciclo efetivo (D16h), receita estimada e escala, valor máximo, categoria da nota, teto e valor permitido.
- **Portão:** toda pergunta de negócio da fase 0 é respondida por pelo menos uma métrica da camada semântica, e todo par de confusão da seção 3 tem uma regra que o separa. Conferido por `uv run pytest` (`testes/test_semantica.py`). **Passou em 2026-12-07:** 50 termos, 75 métricas, 21 indicadores; política consolidada em `docs/politica.md`.

### Fase 2. Contrato interno (engenheiro de dados + engenheiro de analytics)
- **O que o contrato é:** `semantica/contrato.yml` descreve o **formato interno do produto**, isto é, as tabelas que a camada de preenchimento preenche e que o motor lê (D26).
  - Ele é **derivado da camada semântica**: só entra coluna que alimenta algum termo, além das chaves que ligam as tabelas.
  - Cada coluna diz o tipo, a unidade, se pode ficar vazia (e o que o vazio quer dizer) e o significado, escrito para o preenchedor saber o que procurar na base bruta. Nunca valores de exemplo.
- **Dois documentos gerados** do contrato por `uv run python -m motor.contrato`:
  - `docs/formato_dos_dados.md`: o formato interno, com as métricas que usam cada coluna;
  - `docs/o_que_a_base_precisa_ter.md`: só o conteúdo, sem nomes de coluna, tipos nem layout. É o único documento que vai para quem monta a base (D26).
- **O que o valor do crédito pede (D16e):**
  - o tipo de todos os lojistas (D16t), para achar negócios parecidos, sem região (D16q);
  - se a dependência foi verificada;
  - a data e o produto de cada compra, traduzido para uma das oito categorias (D16s), para o ciclo de giro por categoria (D16h);
  - quando houver, os produtos do pedido com o valor de cada um.
- **O que as ideias aprovadas na fase 1 pedem (D16i a D16r):**
  - do cadastro: atividades, regime e histórico de alterações;
  - outras empresas dos sócios relevantes;
  - endereço de entrega de cada pedido;
  - devoluções e garantias, renegociações e reemissões;
  - consultas de bureau, com data e tipo de consulente;
  - créditos anteriores na Robbin;
  - sócios, telefones e contas da empresa de todos os lojistas, para ligá-los;
  - o vendedor de cada pedido e quem trouxe cada cliente, com o que foi declarado;
  - separados, os dados que só podem ser lidos com autorização: recebíveis de cartão, SCR, Open Finance e notas fiscais de entrada.
- **Ligações por código (D26):** telefone, conta, sócio e endereço de entrega viram, na prata, um código calculado pelo Python a partir do valor bruto. Nenhum número, CEP, bairro ou nome passa do bronze (D17, D16q).
- **O contrato não tem campo** para nenhum atributo proibido (D17).
- **O que quem monta a base recebe** (`o_que_a_base_precisa_ter.md`):
  - **dois conjuntos separados** (desenvolvimento e demonstração, D8), cada um completo por si e só com o que se sabia até a data de cada pedido, sem desfecho (D9);
  - **datas reais do passado** para os pedidos, cobertas pelas séries públicas da economia (D16q);
  - a lista dos **pares gêmeos** (lojistas iguais em tudo, menos num substituto, D17) num arquivo separado, que só a avaliação lê;
  - os **dados com autorização** em arquivos separados (D16m);
  - **lojistas sem pedido** em número suficiente por tipo, que servem de parecidos, ligados e carteira do vendedor.
  - Ver seção 4.3.
- **Portão:**
  - nenhuma coluna sem termo, fora as chaves;
  - nenhum termo que precise de coluna sem que ela esteja no contrato ou numa origem fora da base declarada (o programa, as séries públicas, a produção);
  - os dois documentos são iguais ao que o comando gera;
  - conferido por `uv run pytest` (`testes/test_contrato.py`).
  - **Passou em 2026-12-07:** 27 tabelas e 105 colunas, nenhuma faltando ou sobrando; ajustes da D16u; tipos de lojista na D16t.

### Fase 3. Camada de IA independente de provedor (engenheiro de IA)
- Porta, adaptadores, roteamento, fallback, orçamento, registro de sanidade (seção 5). Sem cache de respostas (decisão C2).
- Vem antes do dado porque a base bruta só chega ao formato do produto pela camada de preenchimento, que usa a IA (D26).
- Aqui se decide o limite de gasto da preparação: o preenchedor e o revisor da base, por versão da base (D26).
- Dois provedores de desenvolvimento, fora da API e nunca liberados: o simulado, que não chama IA, só em dev (C26), e o Claude Code, que atende pelos mesmos modelos com a assinatura, em dev e staging (C27, revista na fase 5).
- **Portão:**
  - o teste de fumaça faz uma chamada real à Anthropic e recebe uma resposta válida no esquema pedido;
  - com todos os provedores fora, a chamada responde "sem IA", e quem chamou espera (D25);
  - o adaptador da Anthropic passa nos testes de contrato (seção 5.10);
  - um teste automático prova que o núcleo não importa nenhum SDK de provedor;
  - nenhum outro provedor é liberado até ser testado de verdade (decisão C16; seção 12.1).
  - **Passou em 2026-12-07:** a fumaça respondeu no esquema pelo Haiku 5.5, e a temperatura foi recusada com erro 400 (C8); os 7 testes de contrato passaram com chamadas reais; sem crédito na conta, as duas tentativas da rota viraram "sem IA" (D25), e o mesmo aconteceu com a cota esgotada pelo Claude Code; a Anthropic ficou `liberado: true`. Limite da preparação: US$ 3 e 10 chamadas por versão da base (D26). O segundo provedor pelo Databricks (C11) não foi investigado. Pelo Claude Code (C27), a fumaça respondeu no esquema em 2026-12-07; a resposta vem no campo `structured_output` da saída do `claude -p`.

### Fase 4. Camada de preenchimento (engenheiro de dados + engenheiro de IA)
- **Em duas partes:** o código e os testes sem rede vêm primeiro, com textos neutros e um contrato abstrato nos testes (nenhum lojista inventado); o portão fecha quando o conjunto de desenvolvimento chega, com a preparação rodada nele.
- **Arquivos:**
  - porta B: `preenchimento/perfil.py`, `de_para.py` (formato e operações), `aplicar.py`, `checagens.py`, `codigo_ia.py` (a exceção), `registro.py`, `preparacao.py`, e o comando `uv run python -m preenchimento <ambiente>`; os agentes `agentes/preenchedor_base.py` e `revisor_base.py`;
  - porta A: `preenchimento/conferir_entrada.py` e `entrada.py` (com o comando `uv run python -m preenchimento.entrada <ambiente> <pedido>`); os agentes `agentes/entrada.py` e `revisor_entrada.py`;
  - os prompts em `agentes/prompts/`.
- **Porta B (base bruta), uma vez por versão da base (D26):**
  1. o Python faz o perfil bruto;
  2. o preenchedor devolve o de-para, só com operações de uma lista fechada;
  3. o Python aplica o de-para e confere o resultado inteiro;
  4. o revisor aponta o que está errado;
  5. a dúvida vai ao dono dos dados, e a escolha fica gravada;
  6. o de-para aprovado é gravado com a impressão digital da base.
  - **Exceção (D26, revista na fase 4):** quando nenhuma operação da lista serve, o preenchedor pode escrever uma expressão de uma linha, com a prova de por que precisou. O Python confere a expressão e a prova e a roda isolada; o revisor aceita ou não; o aceito entra no registro (`saidas/codigo_da_ia.sqlite`), a verificar.
- **Porta A (conversa do vendedor), a cada pedido:**
  - a camada de entrada preenche cada campo com o trecho de onde o tirou;
  - o Python confere que o trecho existe e que o tipo está certo;
  - o revisor da conversa confere o sentido;
  - campo recusado vira pergunta ao vendedor.
  - **Por campo, não por cliente:** a porta A lê só o que chega como texto; o que vem da base já passou pelo de-para. O caso comum é o histórico pela base (porta B) e o pedido pela conversa (porta A). As duas portas entregam a mesma ficha, e daí em diante o fluxo não sabe de que porta ela veio.
  - **Na demonstração, um misto:** o fluxo parte do que a base tem do lojista, e o que faltar na ficha vira pergunta ao vendedor. Com a espera desligada (D3 revista), ninguém responde: as perguntas são gravadas e o campo volta como falta dado. Só num teste à mão (`--responder`) alguém responde no terminal como o vendedor, e o campo entra com a fonte "declarado pelo vendedor".
- **Portão:**
  - no conjunto de desenvolvimento, o de-para passa nas checagens e no revisor, ou tem a escolha do dono dos dados gravada;
  - toda coluna do contrato está preenchida ou declarada "não existe";
  - linhas que entram = linhas que saem + quarentena;
  - um teste prova que a resposta do preenchedor não tem lugar para valor (só colunas, operações e parâmetros);
  - na porta A, campo cujo trecho não está na conversa é recusado.

### Fase 5. Pipeline medalhão e qualidade (engenheiro de dados + analista de dados)
- Bronze (o dado bruto, como chegou), prata (o formato interno, pelo de-para aprovado na fase 4), ouro e quarentena, em três ambientes (seção 4).
- **Onde o de-para roda (C28):** no Python (`preenchimento/aplicar.py`). O resultado sobe pronto para o pouso, e o Databricks o lê na prata, confere com as expectativas, separa a quarentena e monta o ouro. Uma implementação só evita que duas versões do de-para leiam a base de jeitos diferentes.
- **Em três partes:**
  - **Parte 1, sem depender do de-para aprovado (2026-12-08):** CLI e SDK (C23); catálogos; esquemas, volume e pipeline pelo `databricks.yml`; a base sobe como chegou para o pouso, com o manifesto; o bronze gerado da lista de arquivos (`pipeline/gerar.py`), conferido contra o que o Python leu; as séries públicas de ponta a ponta (bronze, prata, quarentena, ouro); a cópia local do ouro (`carga/ouro_local.py`); `preparar.py` até esse ponto, só em dev.
  - **Parte 2, depois do portão da fase 4 (2026-12-08):** a prata, a quarentena e o ouro da base, a partir do de-para aprovado; o perfil e o relatório de qualidade; os três números abaixo; staging pelo Claude Code (C27 revista). O desenho cabe na cota do Unity Catalog da Free Edition (C19 revista: 100 tabelas por esquema e 500 na conta, e cada tabela do Lakeflow conta 2), com cerca de 125 vagas por ambiente:

    | Esquema | Tabelas | Vagas |
    |---|---|---|
    | bronze | 4 (a base, um fluxo por arquivo; os manifestos; as duas séries) | 8 |
    | prata | 28 (as 27 do contrato e as séries) | 56 |
    | quarentena | 2 (a da base e a das séries) | 4 |
    | ouro | 28 | 56 |

  - **Parte 3, depois da entrega (C25 revista):** a conferência a cada pedido, que atualiza só as linhas que a análise lê. Até lá, a análise só lê a cópia local se ela for da versão atual da base e do de-para aprovado.
- Expectativas de qualidade em cada passagem de camada, com ação definida (avisar, mandar para quarentena, parar). As da prata saem do contrato.
- Perfil da base e relatório de qualidade antes de qualquer decisão rodar.
- **Depois do perfil, decididos em 2026-12-08:**
  - sem escada para o Opus, e por isso sem "pedido grande" (C13b e D2 revistas);
  - "poucas compras" numa categoria são até 10 nos 12 meses antes do pedido (D16h revista);
  - teto de US$ 0,70 por análise e de US$ 56,00 por rodada (D3 revista).
- Busca das séries públicas nacionais (vendas do setor no IBGE; Selic e inadimplência das empresas no Banco Central), com fonte, data da consulta e impressão digital (D16q). As séries exatas estão na D16q revista: índice de volume do SIDRA 8883, SGS 432 e SGS 21083 (`carga/series.py`).
- **Portão:** relatório de qualidade gerado para a base de desenvolvimento, com taxa de quarentena explicada.

### Fase 6. Motor determinístico (engenheiro de software + engenheiro de analytics)
- **Antes desta fase:** conferir no texto em vigor da Lei Complementar 123/2006 os limites de MEI e Simples (D16i). Feito: a tabela por vigência está em `semantica/politica.yml` (D16v).
- `motor/metricas/` calcula **só** métricas que existem em `semantica/`, cada uma pelo mesmo identificador, um arquivo por grupo. Um teste confere a correspondência nos dois sentidos.
- Os números da política ficam em `semantica/politica.yml` (C29), lido por `motor/politica.py`; nenhum número da política fica no código.
- `motor/ficha.py` monta a ficha do pedido a partir da cópia local do ouro e a corta na data do pedido (D9), com uma regra para cada coluna de data do contrato.
- **Regras duras e valor** (`regras.py`, `limite.py`) leem a política.
  - `limite.py` calcula o valor máximo, a categoria da nota, o teto e o valor permitido (D16e).
  - As regras duras já estão decididas: pagamento vencido e não pago com a Robbin no momento do pedido (D23); CNPJ irregular; atraso grave em aberto com a distribuidora; restrição ativa no CNPJ (D16g). Todas são recusa automática. Em produção, a de atraso com a distribuidora admite comprovante lido pela IA (D22).
- A nota de partida (D16a) e o modo de medição só com regras (D25) funcionam aqui, de ponta a ponta, antes dos agentes. Esse modo nunca decide um pedido real.
- **Portão:** `uv run pytest` passa; o modo de medição roda sobre a base de desenvolvimento.
- **Resultado (2026-12-08):** portão passou. `uv run python -m motor.medicao dev` roda os 80 pedidos de dev em menos de 2 segundos e grava a trilha de cada um em `saidas/medicao/`; uma conferência independente em SQL bate com o Python. As escolhas que o motor pediu estão na D16v.

### Fase 7. Agentes, máquina de estados e decisor (engenheiro de IA + engenheiro de software + risco de modelo)
- Triagem, Fraude, Risco e capacidade, Comercial, Decisor com travas, parecer. A camada de entrada (porta A) e o seu revisor vêm da fase 4.
- Limpeza do texto (D17): antes dos agentes, um passo com IA tira do texto livre os trechos sobre atributo proibido e grava na trilha o que tirou. Os agentes só leem o texto limpo e recebem a instrução de que o nome, o jeito de escrever e os atributos proibidos não pesam.
- Cada agente recebe **só os termos do glossário de que precisa** (não o glossário inteiro) e os números já calculados.
- **Opcional, se sobrar tempo:** dar à Triagem ferramentas simuladas (`consultar_open_finance`, `consultar_exposicao_robbin`, `pedir_info_ao_vendedor`) e deixar que ela decida usá-las.
- **Antes do portão:** o teto de gasto por rodada está decidido (D3).
- **Portão:**
  - toda decisão tem trilha completa;
  - nenhuma trava é contornada;
  - o parecer só cita números presentes na trilha;
  - com todos os provedores fora, a regra dura ainda decide e o resto vai para AGUARDANDO_IA (D25).
- **Resultado (2026-12-08):** portão passou.
  - `uv run pytest`: 574 testes passam, sem rede, com um provedor de mentira e a cópia de desenvolvimento. Eles cobrem as quatro condições do portão, inclusive a dos provedores fora.
  - Os 80 pedidos de desenvolvimento no provedor simulado dão decisões iguais às do motor (o simulado responde sempre o neutro).
  - **Pela API** (6 pedidos e, depois das correções, 4 deles de novo; US$ 1,74 ao todo, cerca de US$ 0,22 e 9 chamadas por análise com agentes): nenhuma trava contornada, nenhum número fora da trilha. O juiz é perto de metade do custo.
  - **Pelo Claude Code (C27):** os mesmos 6 pedidos deram 5 decisões iguais às da API. A diferença veio de uma regra mal escrita, já corrigida. Depois, 12 pedidos escolhidos pela cauda (fraude, sinal a favor, sem histórico e limpos) mostraram a IA agindo nos casos fora do comum e mantendo a decisão nos limpos (D27). O juiz, julgando de novo 6 deles com a regra de revisão nova, marcou 3 (D28).
  - **Decisões da fase:** C30 a C33, D27, D28 e as revisões da D16r e da D17.
  - **Ficam para o guia, como próximo desenho:** um filtro antes dos agentes (ideia 18); dois agentes, um contra e um a favor, com o caminho escolhido pelo motivo de não estar pré-aprovado; um pedido de exceção acima do permitido, que vai ao analista; parcelas casadas com o giro (ideia 19).
  - **Limitação principal:** o valor máximo é uma reposição de estoque, enquanto a política premia o pedido de até 1,2× a compra mensal. Por isso o crédito concedido fica, na mediana, em cerca de um quarto do pedido. As parcelas casadas com o giro (ideia 19) são o caminho escolhido.

### Fase 8. Avaliação (cientista de dados + analista de dados)
- **O benchmark de casos-chave (D18):** 20 pedidos do conjunto de desenvolvimento, rodados com IA em `staging`: 19 pela API e o resto pelo Claude Code, com as duas origens juntas no relatório (C27 revista).
  - O Python monta a lista sem IA (`avaliacao/benchmark.py`): tira os óbvios (100%, sem alerta, nível alta) e marca o que faz cada um útil.
  - O dono da política escolhe os casos, e a escolha fica em `avaliacao/benchmark.yml`.
  - Não há gabarito feito à mão (D18), e o conjunto de demonstração não roda na entrega (D8 revista).
- **O relatório da avaliação (`avaliacao/relatorio.py`)** lê as saídas gravadas, sem IA, e reúne:
  - as conferências (travas, números fora da trilha, trilha, parcelas, mensagem ao vendedor);
  - os 16 indicadores medidos (`avaliacao/indicadores.py`, uma função por id), com os avisos da D19;
  - a tabela dos casos;
  - os 80 pedidos só com regras;
  - os indicadores de depois, desenhados e não medidos (D24).
- **A rodada continua de onde parou:**
  - `rodar.py --continuar` pula o que já está gravado na versão atual e retoma o que parou sem cota;
  - `--estabilidade` repete até 3 execuções 8 casos do benchmark e 4 sorteados fora dele (D21 revista), só com o ambiente inteiro gravado.
- **Para o desenho de produção** (`docs/ideias.md`, ideia 17; D24):
  - perda esperada × realizada e mudança do perfil dos pedidos entram na semântica;
  - grupo de controle só com regras;
  - aumento de compras comparado com lojistas parecidos;
  - reversões do analista;
  - o erro de recusar não é medido (D20).
- **Portão:**
  - `uv run pytest` passa;
  - o relatório sai de ponta a ponta no simulado;
  - o relatório do benchmark em `staging` sai com as conferências limpas;
  - o desenho dos indicadores de depois está completo na camada semântica (um teste confere).
- **Resultado (2026-12-08):** portão passou.
  - `uv run pytest`: 662 testes passam, sem rede (665 depois da D21 revista).
  - **A rodada:** 36 análises gravadas na mesma versão. Os 20 casos: 19 pela API (US$ 4,30 cobrados) e 1 pelo Claude Code. As 16 repetições da estabilidade foram pelo Claude Code, 3 por vez. O relatório junta as duas origens (`--origem api --juntar-com claude_code`) e diz a origem de cada análise.
  - **Conferências limpas nas 36 análises** (as repetições também, D21): nenhuma trava contornada, nenhum número fora da trilha na decisão, trilha completa, nenhum furo nas parcelas, nenhuma mensagem ao vendedor fora do modelo. Uma vez em 36, o Decisor citou um número que não estava na entrada ("12", de "12 meses"); a conferência do fluxo pegou, pediu de novo, e a segunda resposta saiu limpa (C32).
  - **"O método funciona" (D21): não, por um caso.** A estabilidade deu 87,5% (7 de 8 pedidos com a mesma decisão e categoria nas 3 execuções), abaixo dos 90%. O PED0018594 (cliente novo, pareceres divididos) ficou entre "mandar para analista" (2 vezes) e "aprovar com condição, 25%" (1 vez); a diferença aparece entre as duas execuções pelo Claude Code, então não vem só da troca de origem. Com 8 pedidos, uma diferença tira 12,5 pontos (D21, limitações). Era a conta da época (fichas com as 3 execuções iguais); a conta por execução, revista depois (D21), está no item da estabilidade com mais 4 sorteados.
  - **Nos 20 casos:** aprovar 5%, aprovar uma parte 30%, aprovar com condição 40%, analista 15%, recusar 10% (concessão de 75%); concedido ÷ pedido de 21,6%; a IA mudou 2 dos 16 casos com agentes, os dois para o lado mais cauteloso (um desceu de 50% para 25%, o outro foi ao analista), e a concordância só regras × IA é de 90%; mediana de 37 s e de US$ 0,25 e 9 chamadas por análise com agentes.
  - **O juiz** marcou 4 de 16 pareceres (25%); 3 dos 4 pelo mesmo ponto: o pagamento único junto com a liberação em partes, que aparece em 4 casos (D16f, revista na D29).
  - **Corrigido no relatório, antes de registrar:**
    - o indicador do juiz e a coluna "juiz" da tabela dos casos liam uma marca que o juiz não devolve mais desde a fase 7, e diziam 0%. Agora leem os pontos pela mesma regra do fluxo (`fluxo/parecer.pontos_que_marcam`);
    - as conferências olhavam só a última análise de cada pedido (20 de 36). Agora olham todas, como pede a D21, e o número pego e pedido de novo aparece à parte, sem contar como furo.
- **Os 80 de staging com IA (2026-12-08).** Os 60 pedidos fora do benchmark rodaram pelo Claude Code, 3 por vez, em 20 minutos: 378 chamadas, US$ 10,07 equivalentes, os 60 gravados e nenhum erro. O relatório do ambiente inteiro (`uv run python -m avaliacao.relatorio staging --origem api --juntar-com claude_code`) lê 96 execuções (os 80 e as repetições da estabilidade).
  - **Conferências limpas nas 96:** nenhuma trava contornada, nenhum número fora da trilha, trilha completa, nenhum furo nas parcelas nem na mensagem ao vendedor.
  - **Caminhos:** 59 pelos agentes, 15 pela regra dura e 6 ao analista pelo Python. Só com regras, 12 pedidos pediriam dado; com a leitura da conversa, nenhum.
  - **Nos 80:** aprovar 8,8%, aprovar uma parte 37,5%, aprovar com condição 25%, analista 8,8%, recusar 20% (concessão de 71,2%); concedido ÷ pedido de 32,2% (R$ 152.614 de R$ 474.437); níveis: alta 8, média 25, baixa 15, pagamento único 9; a maior parcela compromete em mediana 15,3% das compras mensais (no máximo 36,1%, abaixo da margem do setor de 42,8%).
  - **Os 60 fora do benchmark × os 20 escolhidos:** concessão de 70% × 75%; concedido ÷ pedido de 35,2% × 21,6%; analista 6,7% × 15%; recusa 23,3% × 10%. Fora do benchmark, a IA mudou 4 dos 43 casos com agentes, os 4 para cima (uma categoria, pela experiência no setor, que a nota não vê), e não mandou nenhum ao analista; nos 20, mudou 2 de 16, os dois para baixo. Concordância só regras × IA de 92,5% nos 80.
  - **O juiz** marcou 18 de 59 pareceres (30,5%). Fora do benchmark, 14 de 43, a maioria pela limpeza (D17): em 10 pareceres, ela deixou restos do que tirou (pronomes e artigos que mostram o gênero, o resto de uma frase sobre religião, saúde ou família) ou tirou um fato do negócio (a entrada de um sócio, quem continua à frente da loja); em 1, o parecer copiou o trecho sem limpeza. Os outros 5 são incoerências entre parecer e trilha, um deles de novo o pagamento único com liberação em partes.
  - **Tempo e custo, pelos agentes:** mediana de 75 s (com a fila do Claude Code, 3 por vez), US$ 0,24 e 9 chamadas.
  - **Estabilidade:** no item seguinte (os 8 do benchmark e os 4 sorteados fora dele).
- **A estabilidade com mais 4 sorteados (2026-12-08, D21 revista).** Os 4 sorteados fora do benchmark (PED0018646, PED0018568, PED0018492 e PED0018528) rodaram mais 2 vezes cada, pelo Claude Code, 3 por vez, em menos de 4 minutos: 8 análises, 68 chamadas, US$ 1,74 equivalentes, as 8 gravadas e nenhum erro. O relatório do benchmark (`--benchmark`) lê 48 execuções.
  - **Conferências limpas nas 48.**
  - **"O método funciona" (D21): sim, pela conta revista.** A estabilidade passou a contar execuções iguais (D21, revista de novo): em cada ficha, as execuções com a decisão e a categoria mais comuns entre as 3. Nas 12 fichas, 94,4% (34 de 36 execuções): 95,8% nos 8 do benchmark (23 de 24) e 91,7% nos 4 sorteados (11 de 12). Nenhum alerta (D19). Pela conta anterior (fichas com as 3 iguais), eram 83,3%, abaixo dos 90%; a conta mudou depois desse resultado, e os dois números estão na D21.
  - **Os indicadores saíram da versão de uma análise** (D21, revista de novo): mudar a conta não tirou as 104 análises gravadas em staging da versão atual, e o relatório não avisa "versão diferente".
  - **O sorteado que mudou, PED0018568** (cliente novo, nota 65,15, categoria de partida 75%): "aprovar com condição" nas 3 execuções, mas na categoria 75%, 75% e 100% (R$ 1.491,20 ou R$ 1.988,27, sempre em 2 parcelas e com liberação em partes). A diferença está num sinal à IA, a experiência no setor (2 empresas do setor dos sócios, que a nota não vê). Em 2 execuções, a Comercial o achou insuficiente para um cliente de 3 meses e recomendou manter. Na terceira, recomendou subir, e o Decisor subiu, com Triagem, Fraude e Risco recomendando manter. A revisão marcou essa execução ("IA diferente do motor"). É o mesmo sinal das 4 subidas de categoria fora do benchmark. Nas 5 subidas em staging (as 4 e esta), só a Comercial recomendou subir; os outros três pareceres recomendaram manter.
  - **Os dois casos instáveis** (PED0018594 e PED0018568) são clientes novos com pareceres divididos: a variação aparece onde os agentes discordam entre si, e não nos casos em que concordam.

### Fase 9. Entrega (todos)
- Relatório de resultados (`docs/resultados.md`), gerado pelo Python a partir das saídas dos 80 pedidos de staging, com os casos-chave do benchmark marcados (D18 revista): `uv run python -m avaliacao.relatorio staging --origem api --juntar-com claude_code --saida docs/resultados.md`. A rodada em prod fica para a escala (seção 12.14; D8 revista).
- Guia de funcionamento (`docs/guia.md`): como o programa funciona, com diagramas de caixas da integração das partes (Databricks, programa, provedores de IA) e do fluxo de uma análise; a arquitetura-alvo (seção 7); e a informação, dita abertamente, de que os papéis do comitê foram simulados com IA (decisão C14).
- Decisões com a justificativa (`docs/decisoes.md`).
- `README.md` técnico para o repositório publicado: o que o projeto faz, como rodar, onde estão as decisões.
- **Resultado (2026-12-08):** pronta para publicar, sem chamada de IA.
  - **`docs/resultados.md`,** gerado pelo Python dos 80 pedidos de staging (104 execuções: 19 pela API, 85 pelo Claude Code): conferências sem furo nas 104, estabilidade de 94,4% nas 12 fichas, "o método funciona": sim, nenhum alerta. Os 20 casos-chave ficam marcados na tabela dos casos (D18 revista).
  - **`docs/guia.md`:** as partes e como se ligam e o fluxo de uma análise (dois diagramas), quem decide o quê, a IA independente de provedor, como se mede e os indicadores de depois (D24), a arquitetura-alvo, o comitê simulado (C14) e as limitações.
  - **`README.md`:** só as instruções de como rodar: requisitos, instalação e testes, credenciais, os passos na ordem, o que está ligado e desligado hoje e como mudar, e as opções de cada comando.
  - **A revisão para publicar:** os textos que diziam que o Claude Code nunca entra em resultado passaram a seguir a C27 revista; a seção 4.2 e a 7 dizem que a conferência a cada pedido fica para depois da entrega (C25 revista); a seção 8 bate com as pastas de verdade.

---

## 3. A camada semântica

### 3.1 Por que ela vem antes do código

**[fonte]** A documentação do Databricks sobre agentes de dados (Genie) diz que definições estruturadas (métricas definidas uma vez, com expressão exata) são mais confiáveis do que instruções em texto livre, e que um agente erra quando o mesmo termo tem dois sentidos. A camada semântica do Databricks (metric views) existe para definir cada métrica **uma única vez**, com sinônimos e descrições para os agentes. O case segue a mesma ideia em arquivos simples.

Na prática: o Python calcula a partir da definição; a IA lê a definição para explicar; o parecer usa o nome oficial do termo. Se a definição muda, muda num só lugar.

### 3.2 Pares de confusão em crédito B2B (decididos na D14)

São o equivalente, neste domínio, da confusão entre "urgência" e "emergência" do texto original: o mesmo nome, ou nomes parecidos, para coisas que levam a decisões diferentes. As definições completas e o motivo de cada uma estão na decisão D14; os cortes em número que não aparecem aqui são definidos na fase 1.

| Termos | Onde estava a confusão | Definição (D14) |
|---|---|---|
| **Urgência por giro** × **urgência por aperto** | "Preciso repor rápido porque vendeu tudo" é sinal bom; "preciso senão não pago o fornecedor" é aperto de caixa. A palavra pode ser a mesma | A IA classifica o texto do vendedor; entra como sinal fraco, ao lado dos dados |
| **Atraso** × **atraso grave** × **inadimplência** | Pagar 3 dias depois não é o mesmo que não pagar | 1+, 30+ e 90+ dias depois do vencimento; a parte não paga de um pagamento parcial continua em atraso |
| **Pago em dia** | Com ou sem tolerância? Em valor ou em boletos? | Até o vencimento, sem tolerância; "% pago em dia" em valor |
| **Reposição recorrente** × **compra sazonal** × **compra extraordinária** | Estoque de Natal é extraordinário no mês, mas recorrente no ano | Comparar com a compra média mensal e com o mesmo mês do ano anterior; sem um ano de histórico, só a média |
| **Pré-aprovado** × **concedido** × **aprovado** × **limite disponível** | Ponto de partida, saída e o que sobra do limite | Pré-aprovado: só a entrada. Concedido: qualquer saída que dá crédito. Aprovado: só a decisão "aprovar". Limite disponível: limite dado − usado |
| **Saldo devedor** × **exposição** × **teto** | O que deve, o que pode perder e o máximo permitido | Exposição = saldo devedor + limites não usados + este pedido; o teto é comparado com a exposição; teto = valor máximo × fração da categoria da nota (D16e) |
| **Novo na distribuidora** × **novo na Robbin** × **CNPJ novo** | Três motivos diferentes de não estar pré-aprovado | Três marcas independentes, em meses desde a primeira compra, o primeiro crédito e a abertura do CNPJ |
| **Tempo de relacionamento** × **meses ativos** | Meses desde a primeira compra ou meses com compra? | Os dois, com nomes próprios; regularidade = meses ativos ÷ tempo de relacionamento |
| **Ticket médio** × **compra média mensal** | Por pedido ou por mês? Com devoluções? Em que janela? | Os dois, com nomes próprios; valores líquidos; 12 meses |
| **Dependência do lojista** | O fornecedor não vê as compras do lojista com outros fornecedores | Compras com a distribuidora ÷ compras totais do mesmo tipo de produto, em 12 meses; denominador verificado, estimado ou declarado, nessa ordem, com a fonte gravada |
| **Rentabilidade** | De quem? | Só a da Robbin: receita do crédito − perda − custo da análise |
| **Distribuidor** × **indústria** | Papéis diferentes na cadeia | Resolvido pela D12: o fornecedor do case é a distribuidora; quem assume o risco é a Robbin |

### 3.3 Formato de cada termo

Arquivos `semantica/termos.yml` e `semantica/metricas.yml` (YAML, o formato das metric views do Databricks; lidos com o PyYAML, só com `safe_load`, e validados com `pydantic`, D5). Cada métrica terá:

- `id` (o mesmo nome usado no código), `nome`, `definicao` (uma frase sem ambiguidade)
- `formula` (em palavras e na forma exata), `janela`, `grao`, `unidade`
- `campos_de_origem`: colunas do contrato interno (`semantica/contrato.yml`, D26), no formato `<tabela>.<coluna>`, ou uma origem fora da base (o programa, as séries públicas, a produção)
- `pergunta_de_negocio` que responde, `sinal` (aumenta ou reduz o risco)
- `nao_confundir_com` (lista de termos) e `regra_de_distincao`
- `quando_falta` (o que fazer se o dado não existe, D15 e D15b: neutro, pesa contra, pedir dado, mandar para analista, ou não ocorre)
- `decisoes` (os códigos das decisões que a definem), `dono` (um papel do comitê, seção 1) e `versao`

Os termos (`termos.yml`) têm só definição, `nao_confundir_com`, regra de distinção, decisões, dono e versão. Os indicadores (`indicadores.yml`) dizem também se são `medido_na_demonstracao` ou só desenhados para produção (D24). `motor/semantica.py` lê os arquivos com `yaml.safe_load` e confere os campos com `pydantic`; `testes/test_semantica.py` confere a porta da fase 1.

O contrato interno (`semantica/contrato.yml`, fase 2) diz, para cada tabela que o motor lê, as colunas com tipo, unidade, se pode ficar vazia e o significado. `motor/contrato.py` o lê do mesmo jeito e gera `docs/formato_dos_dados.md` e `docs/o_que_a_base_precisa_ter.md`; `testes/test_contrato.py` confere a porta da fase 2.

Nenhum valor de exemplo, nenhum dado de lojista. Só definições.

### 3.4 Como a camada semântica prepara agentes melhores no futuro

**[fonte]** A página de qualidade de dados do Databricks trata a confiança no dado como condição para usar IA. Aqui isso vira uma regra: um agente só pode citar um termo que existe em `semantica/`, e o juiz (seção 5.8) confere isso. Com o tempo, as divergências registradas (termo mal usado, pergunta que nenhuma métrica responde) mostram onde a camada precisa crescer. É essa aderência que permite, mais tarde, treinar ou ajustar agentes com exemplos confiáveis.

---

## 4. Dados: medalhão, ambientes e qualidade

### 4.1 Camadas

**[fonte]** Segundo a documentação do Databricks: bronze guarda o dado como chegou, só acrescentando metadados, e nunca é alterado; prata guarda pelo menos uma versão validada, não agregada, de cada registro, com tipos corretos e duplicatas removidas, e manda inválidos para quarentena; ouro é organizado para a pergunta de negócio.

**Diferença deliberada em relação ao Databricks (decisão C18):** no desenho típico do Databricks, o ouro já traz números agregados e prontos para o negócio. No case, **o ouro guarda só dados**: o histórico de cada lojista, limpo, conferido e organizado, sem nenhuma conta. O que esses dados significam (métricas, indicadores, interpretação) é calculado **na hora de cada pedido**, porque muitas métricas dependem de quando, onde e como o pedido foi feito, e porque a decisão de crédito deve sempre usar o cálculo mais atual.

| Camada | O que contém no case | O que não pode acontecer |
|---|---|---|
| **Bronze** | Cópia fiel da base recebida, no padrão de quem a fez (D26), numa tabela só, `bronze.base`, com um fluxo do Lakeflow por arquivo (C28 revista, pela cota de tabelas): cada linha guarda as colunas do arquivo como pares nome → texto, mais o arquivo de origem, a impressão digital da versão da base (a de cada arquivo fica no manifesto) e a hora da ingestão | Corrigir, converter ou apagar qualquer coisa |
| **Prata** | Um registro por fato (cadastro, compra, pagamento, consulta de bureau, pedido), no formato interno do contrato, com tipos e unidades dele, sem duplicatas; telefone, conta, sócio e endereço de entrega viram códigos; cada linha diz de onde veio na base e de qual versão da base e do de-para | Agregar; inventar valor para campo vazio; guardar número de telefone, CEP, bairro ou nome |
| **Quarentena** | Numa tabela só, `quarentena.base` (C22 revista): os registros que o de-para (no Python) ou uma expectativa da prata (no Databricks) recusou, com a tabela de origem, de onde veio a recusa e o motivo | Sumir sem registro |
| **Ouro** | O histórico de cada lojista (cadastro, compras, pagamentos, consultas de bureau), limpo, conferido e organizado por lojista: toda tabela que chega a um lojista pelas chaves tem a coluna `lojista_id` (C18). Só dados | Ter qualquer conta, métrica, indicador ou interpretação: tudo isso é calculado na hora do pedido |

**Entre o bronze e a prata, o de-para (D26).** A base chega no padrão de quem a fez, e a prata segue o contrato interno. O que liga uma à outra é o de-para aprovado na camada de preenchimento:
- **quem faz:** o preenchedor (IA) escolhe, para cada coluna do contrato, de onde ela vem e com que operação de uma lista fechada; o revisor e as checagens do Python conferem;
- **quem aplica:** o Python transforma o de-para na passagem do bronze para a prata, então nenhum valor é escrito pela IA. Na exceção do código da IA (D26, revista), a regra de leitura de uma coluna é uma expressão escrita pela IA, mas quem a roda, isolada e conferida, é o Python;
- **quando:** uma vez por versão da base.
**Onde roda (C28):** o Python aplica o de-para aos arquivos da base e sobe o resultado, já no formato interno, para o pouso. O Databricks lê esse resultado na prata, confere com as expectativas, separa a quarentena e monta o ouro. O bronze continua lido pelo Databricks direto do pouso, como chegou.

### 4.2 Ambientes e onde os dados moram (decisões C9, C10, C19, C20, C24, C25)

**[fonte]** O Databricks recomenda que o **catálogo** seja a unidade de isolamento e corresponda ao ambiente, com as camadas como esquemas dentro dele, e que a base chegue numa **zona de pouso** guardada num volume antes do bronze.

No Databricks (conta Free Edition, um espaço de trabalho, três catálogos):

```
dev        pouso (volume)  bronze  prata  ouro  quarentena    conjunto de desenvolvimento, modelo barato, pode quebrar
staging    pouso (volume)  bronze  prata  ouro  quarentena    conjunto de desenvolvimento, configuração final (ensaio)
prod       pouso (volume)  bronze  prata  ouro  quarentena    conjunto de demonstração, a rodada dos resultados
```

No computador:

```
dados/                         a base recebida, intocada
lakehouse/<ambiente>/ouro.sqlite   cópia local do ouro em SQLite (D4), marcada com a impressão digital da base e das linhas de cada lojista (C24, C25)
saidas/                        uma saída por execução e a telemetria
```

Antes da primeira carga, o de-para da versão da base é feito e aprovado na camada de preenchimento (D26): `uv run python -m preenchimento <ambiente>`. Ele fica gravado em `lakehouse/<ambiente>/`, com a impressão digital da base.

Primeira carga de um ambiente (`preparar.py <ambiente>`, também usado para reconstruí-lo do zero; prod só na rodada final, D8):
1. Lê os arquivos do conjunto em `dados/` e calcula a impressão digital da versão.
2. Pega o de-para aprovado dessa versão (sem ele, para) e o aplica a todas as linhas, no Python (C28). Se o código da IA falhar ao rodar, nada sobe.
3. Gera o bronze da lista de arquivos (`pipeline/gerado/bronze.sql`) e confere que `pipeline/prata.sql` está em dia com o contrato.
4. Publica esquemas, volume e pipeline (`databricks bundle deploy`).
5. Sobe para o volume de pouso do ambiente, sem sobrescrever o que já está lá: a base como chegou (`base/<impressão>/<arquivo>`, e por último o manifesto `manifestos/base_<impressão>.json`, que marca a versão como completa); a consulta mais recente das séries públicas (`series/<consulta>/`); o resultado do de-para (`prata/<base>_<de-para>/<tabela>.jsonl`, a quarentena do de-para e, por último, o manifesto `manifestos/prata_<base>_<de-para>_<hora>.json`, que diz à prata qual versão ler).
6. Roda a pipeline declarativa (C22): primeiro só a validação do desenho, depois de verdade. Bronze (como chegou), prata (o resultado do de-para, conferido pelas expectativas), quarentena e ouro.
7. Confere o bronze contra o que o Python leu: linhas, colunas e células preenchidas de cada arquivo. Mostra as expectativas que falharam.
8. Baixa o ouro, a quarentena e as contagens das expectativas para a cópia local, marcada com a impressão da base, a do de-para, a consulta das séries e os dois manifestos.
9. Confere, linha por linha, que o que o de-para gerou está no ouro com os mesmos valores, ou na quarentena com o motivo, ou fora por ser repetido por inteiro numa tabela de chave única.
10. Grava o relatório de qualidade e o perfil da base (`lakehouse/<ambiente>/qualidade_<impressão>.md`).

A cada pedido, a análise vai conferir a base antes de montar a ficha (decisão C25). Essa conferência fica para depois da entrega (C25 revista): até lá, a análise só lê a cópia local se ela for da versão atual da base e do de-para aprovado. O desenho:
1. Se a impressão digital do arquivo inteiro não mudou, segue com a cópia local, sem chamar o Databricks.
2. Se mudou, compara a impressão digital só das linhas que esta análise lê (as do lojista e, se alguma métrica usar, as de quem ela envolve, como a carteira do vendedor; a camada semântica diz de quem cada métrica precisa). Se não mudaram, segue.
3. Se mudaram, a análise espera em ATUALIZANDO_DADOS (sem travar as outras): só essas linhas sobem para o pouso, como arquivo novo; a pipeline processa só o que é novo; o programa baixa do ouro só essas linhas e atualiza a cópia local.
4. Se o Databricks não responder, a análise continua esperando; passados 15 minutos (D3), vai para o analista. Nunca decide com dado sabidamente velho.

Cada saída grava a impressão digital do arquivo, a das linhas que leu e a hora da última atualização delas. A forma exata da atualização só das linhas pedidas fica para a parte 3 da fase 5, depois da entrega. Em escala, o desenho muda (seção 12.12).

Regras:
- Os três ambientes rodam **o mesmo código**. Muda só a configuração: `databricks.yml` (Asset Bundles) diz qual catálogo cada ambiente usa no Databricks; `config/<ambiente>.yml` diz base, modelos e orçamento da análise.
- Nada passa de um ambiente para outro copiando arquivo à mão. Só se promove código e configuração, e a pipeline roda de novo.
- Uma mudança (prompt, modelo, regra, cache de prompt, provedor novo) passa por dev, depois por staging, onde os indicadores são comparados com a versão anterior, e só então vai para prod.
- Na Free Edition há uma pipeline ativa por vez: os ambientes são preparados um de cada vez, e análises que precisam de atualização ao mesmo tempo são juntadas na próxima rodada da pipeline. Basta porque, no case, a base quase nunca muda.
- **Cota de tabelas (C19 revista):** 100 tabelas por esquema e 500 na conta, e cada tabela do Lakeflow conta 2; tabela apagada ainda ocupa 1 vaga por 7 dias, enquanto pode ser recuperada. Antes de implantar, o `preparar.py` confere a cota e para se a rodada deixar menos de 10 vagas livres num esquema ou 25 na conta. Criar, apagar ou renomear tabela é sempre uma decisão, nunca uma limpeza.
- **Plano B:** se a conta não permitir criar catálogos, um catálogo só, com esquemas `dev_bronze`, `staging_bronze`, `prod_bronze` etc. **Sem uso:** a conta permite catálogos pelo SQL (C9, conferido em 2026-12-08).

### 4.3 Como testar sem inventar dados

Decisão D8: quem faz a base (fora deste repositório) entrega **dois conjuntos independentes**, feitos de uma vez:

| Conjunto | Ambiente | Uso | Quem olha |
|---|---|---|---|
| **Desenvolvimento** (~50%) | `dev`, e `staging` como ensaio | Construir e ajustar regras, prompts e testes; comparar cada mudança com a versão anterior pelos indicadores | Qualquer um, à vontade |
| **Demonstração** (~50%) | `prod` | A medição honesta, num conjunto nunca visto; fica para depois da entrega (D8 revista, seção 12.14) | Ninguém antes dessa rodada |

- **Mesma mistura nos dois:** cada conjunto traz os quatro motivos de não estar pré-aprovado (cliente novo, dado faltando, logo abaixo do corte, motivo grave), incluindo os casos raros. Uma prova só com casos fáceis não prova nada.
- **Por que dois:** quem ajusta o programa olhando os casos em que ele é medido acaba "decorando" esses casos; o conjunto nunca visto mantém a rodada final honesta. Sem desfecho (D9), não há indicador de acerto do risco para comparar versão a versão num terceiro conjunto. É a separação de treino e teste.
- **Conjunto gasto:** se algo for mudado depois da rodada final, o conjunto de demonstração deixa de ser nunca visto; uma nova rodada honesta pede um conjunto novo.

Os testes do motor usam o conjunto de desenvolvimento. Enquanto ele não chega, os testes cobrem só o que não depende de valores: o contrato bate com a camada semântica, cada métrica do código existe na camada, a porta de IA respeita o contrato. Nenhum lojista é inventado aqui.

**Sem desfecho (decisão D9):** a base traz só o que se sabia até a data de cada pedido. O que aconteceu depois (pagou, atrasou, voltou a comprar) não vem, porque numa base inventada esse "depois" mostraria só as escolhas de quem a fez, não o comportamento de lojistas reais.
- **Nada do futuro na ficha:** dado posterior à data do pedido não entra; usar informação do futuro faz o método parecer melhor do que é.
- **O histórico não é desfecho:** compras, pagamentos e outros créditos na Robbin até a data do pedido são lidos pela análise (D23).
- **Limitação:** o case não mede se o método acerta o risco. A rodada mede estabilidade, concordância com o dono da política e os indicadores da hora da decisão; os indicadores de depois ficam desenhados para produção (seção 6.1, D24).

### 4.4 Expectativas de qualidade

**[fonte]** As expectativas do Databricks têm três ações: avisar (o registro passa, a violação é contada), descartar (o registro vai para quarentena) e falhar (a execução para). O case usa o próprio mecanismo do Databricks (decisão C22): cada tabela da pipeline declarativa do Lakeflow, escrita em SQL, declara as suas expectativas (sem ação: avisar; `DROP ROW`: descartar; `FAIL UPDATE`: parar), e o Databricks conta as violações. A quarentena é uma tabela com as regras invertidas.

Exemplos de **tipo** de expectativa (as regras concretas dependem do contrato):

| Dimensão | Tipo de verificação | Ação típica |
|---|---|---|
| Completude | Campo obrigatório vazio | Quarentena; se for do pedido, vira "pedir dado" |
| Validade | Data impossível, valor negativo onde não pode, categoria fora da lista | Quarentena |
| Unicidade | Mesmo pedido ou pagamento duas vezes | Remover duplicata e contar |
| Consistência | Pagamento sem compra correspondente; troca de sócio antes da abertura do CNPJ | Quarentena |
| Atualidade | Histórico termina muito antes da data do pedido | Avisar; a métrica de tendência perde confiança |
| Acurácia | Total pago maior que o total comprado | Avisar e mandar o lojista para analista |
| Esquema | Na prata, coluna faltando ou sobrando em relação ao contrato (o bronze aceita qualquer formato, D26) | Falhar a execução |

**As expectativas da prata saem do contrato (C22 revista).** `pipeline/gerar_prata.py` escreve `pipeline/prata.sql` a partir de `semantica/contrato.yml`; o arquivo fica no git, e um teste avisa quando ele fica velho. Para cada tabela do contrato:

| Regra | Vem do contrato | Ação |
|---|---|---|
| As colunas são as do contrato, nem mais nem menos | a lista de colunas | `FAIL UPDATE` |
| O valor se lê no tipo, sem arredondar | o tipo | `DROP ROW` |
| A coluna obrigatória está preenchida | coluna sem texto de `vazio` | `DROP ROW` |
| O código está na lista fechada | `lista` | `DROP ROW` |
| O percentual fica entre 0 e 100 | tipo percentual | `DROP ROW` |
| A ligação existe na prata da tabela de onde vem (vazio passa) | `liga_a` | `DROP ROW` |
| A chave única não se repete com conteúdo diferente; a linha repetida por inteiro fica uma vez só e é contada | `unica` | `DROP ROW` |

Toda linha descartada vai para `quarentena.base`, com a lista das regras que ela não cumpriu.

---

## 5. IA independente de provedor

### 5.1 Portas e adaptadores

- `ia/porta.py` define **o contrato** que o resto do sistema usa: "gere uma resposta neste esquema, para esta tarefa". O núcleo (motor, agentes, fluxo) **nunca** importa o SDK de um provedor.
- `ia/adaptadores/` tem um arquivo por provedor. Cada adaptador traduz o contrato para a API daquele provedor e traduz a resposta de volta, incluindo o registro de uso.
- Um teste automático falha se algum arquivo fora de `ia/adaptadores/` importar um SDK de provedor.
- O "sem IA" também é tratado como uma saída da porta (decisão D25): quando nenhum provedor responde, só a regra dura que bate decide; o resto espera em AGUARDANDO_IA e retoma quando a IA voltar. Nunca aprova por falta de IA.
- **Pronto para trocar de provedor (decisão C6):** hoje só existe acesso ao Claude, então só o adaptador da Anthropic é construído. Acrescentar outro provedor deve exigir só duas coisas: um arquivo novo em `ia/adaptadores/` e uma linha na configuração. Nenhuma linha do núcleo muda. O passo a passo está na seção 12.1.
- **Liberação de provedor (decisão C16):** cada provedor na configuração tem a marca `liberado`. O ambiente de produção se recusa a usar um provedor não liberado. Só a Anthropic será liberada, depois de passar nos testes; qualquer outro só depois do teste real descrito na seção 12.1.
- **Troca de provedor só por erro (decisão C6):** falha, tempo esgotado, JSON inválido duas vezes, cota ou cobrança. Cada análise registra qual provedor e modelo respondeu. Trocar por lentidão (circuit breaker) fica para depois (seção 12.2).

### 5.2 Saída estruturada: o menor denominador comum

**[fonte]** Os três provedores oferecem saída em JSON com esquema, mas com garantias e limitações diferentes:
- Anthropic: `output_config.format` com JSON Schema; pode não cumprir o esquema se a resposta for recusa (`stop_reason: "refusal"`) ou cortada (`max_tokens`); não aceita limites de tamanho de texto nem números mínimos e máximos no esquema.
- OpenAI: modo estrito exige todos os campos como obrigatórios e `additionalProperties: false`; campo opcional vira "texto ou nulo"; pode devolver uma recusa no lugar do JSON.
- Gemini: garante JSON bem formado, mas a própria documentação diz para validar os valores, e ignora algumas restrições sem avisar.

Consequência para o desenho:
1. Os esquemas (`agentes/esquemas.py`, em pydantic) usam só o que os três aceitam: todos os campos obrigatórios, opcional como "valor ou nulo", categorias como lista fechada (enum), sem limites de tamanho.
2. **Toda** resposta é validada pelo pydantic do nosso lado, qualquer que seja o provedor.
3. Se a validação falha: uma nova tentativa com a mensagem de erro; se falhar de novo, o próximo provedor da lista; se todos falharem, a análise espera em AGUARDANDO_IA (D25).
4. Recusa e corte por `max_tokens` são registrados como eventos próprios, não como "erro genérico".

### 5.3 Temperatura e determinismo

**[fonte]** Nos modelos atuais da Anthropic (inclusive `claude-opus-5-5` e `claude-haiku-5-5`), enviar temperatura, `top_p` ou `top_k` diferentes do padrão devolve erro 400; nos modelos de raciocínio da OpenAI e do Gemini o controle principal passou a ser o esforço de raciocínio, não a temperatura. A OpenAI mantém o parâmetro `seed` para resultados "quase" determinísticos e informa uma impressão digital do sistema (`system_fingerprint`) que muda quando o modelo por trás muda.

Ou seja: **não dá para garantir determinismo pondo temperatura zero.** O determinismo do produto vem da arquitetura:
- números só do Python; IA devolve categorias de uma lista fechada;
- regra dura e teto no código sempre vencem a IA;
- **estabilidade medida**: a mesma ficha roda N vezes, e se mede quantas vezes a categoria da decisão se repete (seção 6.2). Como não há cache (decisão C2), toda execução é uma análise nova, e a estabilidade é a prova de que o fluxo é preciso mesmo assim.

Mesmo assim, todos os parâmetros de amostragem ficam registrados: o que foi **enviado** e o que o provedor **efetivamente usou** (por exemplo, "temperatura: não enviada, padrão do provedor"). É isso que o auditor precisa ver.

### 5.4 Roteamento por nível de tarefa

Cada tarefa tem um nível, e cada nível tem uma lista ordenada de (provedor, modelo) em `ia/config.yml`:
- **Nível leve:** camada de entrada (extrair campos de texto), limpeza do texto (D17), Comercial. Haiku 5.5, esforço baixo; reserva Sonnet 5.5.
- **Nível pesado:** Triagem, Fraude, Risco e capacidade, Decisor (parecer), leitura do comprovante (D22). Sonnet 5.5, esforço médio, sem reserva e sem escada (D2 e C13b revistas): os agentes nunca rodam no Opus.
- **Juiz:** de preferência um provedor **diferente** do que escreveu o parecer (D6). Enquanto só há a Anthropic, Opus 5.5, esforço médio, com reserva Sonnet 5.5 (de outro modelo que os agentes, que ficam no Sonnet).

Decisão D2. Reserva: o modelo de cima, e o Opus tenta o Sonnet; o nível pesado não tem reserva (D2 revista); recusa do próprio modelo conta como falha. Os números da seção 6.2 mostram se a escolha precisa mudar.

**Cascata (decisão C13):** a análise sobe para o modelo mais forte quando uma regra fixa do Python manda (por exemplo, pedido grande, métrica perto do corte, sinal de fraude). Os sinais estão decididos (C13b): pedido grande (valor em reais, escolhido depois do perfil da base), nota a 5 pontos ou menos de um corte de categoria, sinal de fraude (troca de sócio há menos de 12 meses, pedido acima de 2× a compra média, sócio com empresa anterior fechada devendo, comprovante a ler) e decisão de borda (nota baixa por falta de histórico, ou recusa com saída possível). Quando um bate, todo o nível pesado daquela análise roda no Opus. A IA nunca decide sozinha que precisa de um modelo mais forte. O motivo da subida fica na trilha. **Desligada em 2026-12-08 (C13b revista):** nenhum sinal sobe a análise; os sinais chegam aos agentes como fatos, e o mecanismo fica no código (`escada: {}` na configuração).

### 5.5 Sem cache de respostas (decisão C2, 2026-12-06)

- **Cada pedido, de cada lojista, roda o fluxo inteiro**, da leitura do pedido ao parecer, incluindo **todas** as métricas (decisão C18). Só a preparação dos dados (bronze, prata, ouro) não se repete a cada pedido: ela roda quando chega uma base nova (seção 5.11). Nenhuma resposta de IA é reaproveitada de uma execução anterior. Motivo: são operações exatas, que devem sempre passar pelos critérios mais atuais e pelo fluxo completo.
- Consequências aceitas: cada execução custa tokens; a mesma ficha pode receber um parecer com redação diferente. A **categoria** da decisão deve se repetir, e isso é medido (estabilidade, seção 6.2).
- Nada é sobrescrito: cada execução grava a sua própria saída (seção 5.7), para que duas execuções da mesma ficha possam ser comparadas.
- **Cache de prompt do provedor: ligado, sob condição (decisão C2b).** Ele é diferente do cache de respostas: guarda só o processamento da **parte fixa** do pedido (instruções do agente, termos do glossário, formato do JSON), para cobrar menos quando o mesmo texto fixo é lido de novo em poucos minutos. A ficha do lojista é sempre processada de novo, e a resposta é sempre gerada do zero.
  - **[fonte]** A documentação da Anthropic diz que o cache de prompt não tem efeito na geração da resposta, que a resposta é idêntica à que viria sem cache, que só há reaproveitamento quando o trecho é 100% idêntico, e que organizações diferentes nunca compartilham cache. A OpenAI diz que o cache não muda a forma como o modelo gera a resposta. (A frase da Anthropic foi lida num resumo da página; vale conferir o texto exato quando o adaptador for construído.)
  - **Condição:** se tiver **qualquer** influência na qualidade ou nas decisões, não é usado. Por isso, antes de ligar em homologação e produção, um teste na base de desenvolvimento roda as mesmas fichas com e sem cache e compara as categorias de decisão. Se a diferença for maior do que a variação normal entre duas execuções sem cache (seção 6.2), o cache fica desligado.
  - Só a parte fixa é marcada para cache; a ficha do lojista nunca. Os tokens lidos e escritos no cache ficam na telemetria.

### 5.6 Orçamento de tokens e limites

- Orçamento por análise e por rodada (em tokens e em custo estimado), por ambiente, em `config`. Por análise (D3 revista): US$ 0,70 e 15 chamadas de IA. Por rodada: US$ 56,00 e 1.200 chamadas (os 80 pedidos × o teto por análise). A preparação da base (preenchedor e revisor, D26) tem limite próprio: US$ 3 e 10 chamadas por versão da base, por ambiente.
- Antes de cada chamada, o orçamento é conferido; estourou, a chamada não sai. Estouro do orçamento da análise: vai para o analista (tentar de novo estouraria outra vez). Estouro do orçamento da rodada: as análises que ainda precisam de IA esperam em AGUARDANDO_IA.
- Limite de chamadas por análise, para impedir laço de agente.
- **[fonte]** Erros 429 e 529 (Anthropic) e 429 e 503 (OpenAI): tentar de novo respeitando o tempo que o provedor indica, com limite de tentativas. Erro de cota ou cobrança: não tentar de novo, trocar de provedor.
- Como várias análises rodam ao mesmo tempo (seção 5.9), o contador do orçamento é **compartilhado** entre elas e protegido por uma trava, para duas análises não gastarem o mesmo saldo. **Decisão C4:** o contador mora na memória do programa, com trava, e o saldo é gravado em arquivo ao fim de cada análise. Ele fica num único arquivo de código (`ia/orcamento.py`); quando a escala crescer, ele passa para o Redis (seção 12.5), e só esse arquivo muda.
- Limites na configuração: número máximo de análises simultâneas e de chamadas simultâneas a cada provedor (D3: 5 análises e 10 chamadas). **[fonte]** A Anthropic limita pedidos e tokens por minuto conforme o nível da conta; acima disso devolve 429, e o adaptador espera o tempo indicado e tenta de novo.

### 5.7 Máquina de estados e idempotência

A análise de um lojista passa por estados com nome fixo, e cada passagem é gravada na trilha:

```
RECEBIDO → DADOS_CONFERIDOS → FICHA_MONTADA (só a base) → METRICAS → REGRAS
   (→ ATUALIZANDO_DADOS → DADOS_CONFERIDOS, se as linhas que a análise lê mudaram)
   → [regra dura bate] → PARECER → GRAVADO              (nenhuma chamada de IA)
   → ENTRADA (porta A + revisor) → (FALTA_DADO → PERGUNTA → ENTRADA) → METRICAS → REGRAS
   → [analista ou pedir dado, pelo Python] → PARECER → GRAVADO
   → (COMPROVANTE, D22) → (FALTA_DADO → METRICAS, autorização nos casos de borda, D16m)
   → LIMPEZA → AGENTES → DECISOR → TRAVAS → JUIZ → PARECER → GRAVADO
   qualquer passo com IA: → AGUARDANDO_IA (sem provedor) → retoma dali
```

- **Regras duras antes da conversa (C30):** REGRAS vem antes da ENTRADA, que usa IA, para que a regra dura decida mesmo sem IA (D25). REGRAS é o roteador: pelo que já se sabe, a análise termina no Python, espera um dado ou segue para a IA.

- Cada estado só aceita as saídas previstas. Estado inválido para a análise e manda para analista.
- **Pausa e retomada (decisão C17):** FALTA_DADO é um estado de espera. A análise grava as perguntas e o ponto em que parou; quando a resposta chega, retoma de PERGUNTA. Se a resposta não vier em 4 horas (D3), a decisão é "pedir dado". Na autorização dos casos de borda (D16m), sem resposta em 4 horas a análise segue sem os dados, e a falta não pesa. **Hoje a espera está desligada** (`limites.espera_pelo_vendedor_s: 0`, D3 revista): as perguntas são gravadas e o "sem resposta" acontece na hora; para religar, 14400 (4 horas).
- **Espera pela IA (decisão D25):** AGUARDANDO_IA é um estado de espera sem prazo. A análise grava o ponto em que parou e retoma quando um provedor volta a responder. O vendedor recebe "em análise". A regra dura já foi conferida antes, então quem bate nela não espera.
- **Espera por dados atualizados (decisão C25):** ATUALIZANDO_DADOS também é um estado de espera, sem travar as outras análises. Se o Databricks não responder em 15 minutos (D3), a análise vai para o analista.
- **Entrada revisada (D26):** no estado ENTRADA, o preenchedor da conversa (porta A) preenche cada campo com o trecho de onde o tirou, o Python confere o trecho e o tipo, e o revisor da conversa confere o sentido. Campo recusado fica vazio e vira pergunta (FALTA_DADO). Sem provedor, a análise espera em AGUARDANDO_IA. Na porta B pura, sem conversa, ENTRADA só passa adiante.
- **A preparação da base tem os seus próprios passos (D26),** fora da análise: PERFIL_BRUTO → DE_PARA → CHECAGENS → REVISAO → (DUVIDA_DO_DONO) → APROVADO. Cada passo é gravado com o de-para.
- **Limpeza do texto (D17):** LIMPEZA vem depois de REGRAS, porque usa IA, e a regra dura decide sem ela. Sem provedor, a análise espera em AGUARDANDO_IA antes da limpeza.
- No estado AGENTES, a Triagem roda primeiro, porque o diagnóstico dela (por que o lojista não estava pré-aprovado) define o caminho. Depois Fraude, Risco e capacidade e Comercial rodam **ao mesmo tempo**, porque um não depende do outro; o Decisor espera os três. (Proposta; os agentes são detalhados na fase 7.)
- **Cada execução é uma análise nova** (decisão C2), com identificador próprio (lojista + data e hora) e saída própria em `saidas/<lojista>/<identificador>.json`. Cada saída grava também a impressão digital da ficha e as versões de política, semântica, prompts e esquemas, para comparar execuções.
- **Idempotência, no sentido que sobra sem cache:** se uma chamada falha e é tentada de novo dentro da mesma execução, nada é registrado em dobro e nenhuma decisão é tomada duas vezes.

### 5.8 Juiz

- Lê o parecer e a trilha e responde, em JSON validado: o parecer cita algum número que não está na trilha? Usa algum termo fora de `semantica/` ou com sentido errado? A justificativa é coerente com a categoria da decisão? O parecer cita atributo proibido, o nome ou o jeito de escrever, e a limpeza do texto deixou passar algum trecho (D17)?
- **O juiz não muda nada sozinho (decisão C1).** Ele escreve para o dono da política: o que está ruim no parecer e o que sugere mudar, cada ponto com o trecho a que se refere.
- **Quem decide é o dono da política.** As avaliações do juiz entram numa lista de revisão. Para cada uma, ele escolhe o que fazer (por exemplo: aceitar o parecer como está, mandar reescrever o texto, mudar a decisão), e essa escolha é gravada na trilha com data e hora. O formato exato da lista é definido na fase 7.
- Uma mudança de decisão feita pelo dono da política é uma **intervenção humana** e é contada à parte (seção 6.1).
- Custo: uma chamada a mais por análise, lendo só o parecer e a trilha. O custo real é medido na telemetria.
- **O que marca a análise para revisão (D28):** cada ponto do juiz diz se, corrigido, a decisão poderia ser outra. Só esses marcam, além dos de atributo proibido e de limpeza (D17), que marcam sempre. A análise também é marcada quando a IA muda a decisão do motor, ou quando há sinal contra (D27) e a decisão ficou igual à do motor.
- **Conferências do Python antes do juiz (C32):** número fora da entrada do agente, justificativa vazia ou bandeira sem resposta fazem o agente ser chamado de novo uma vez; de novo, a análise vai ao analista.
- O juiz também precisa ser avaliado: com as escolhas do dono da política, mede-se quantas vezes ele concorda com o juiz.
- **[fonte]** É o mesmo papel dos "scorers" do MLflow no Databricks, que rodam sobre cada rastro e, em produção, sobre uma amostra do tráfego.

### 5.9 Síncrono por dentro, várias ao mesmo tempo (decisões C5 e C7)

O programa é escalável desde o início (decisão C5): se chegam 10 solicitações, 10 análises rodam ao mesmo tempo, cada uma com o seu orquestrador e os seus agentes.

- **Dentro de uma análise, tudo é síncrono:** cada passo espera a resposta do anterior. A única exceção são os agentes independentes, que rodam juntos (seção 5.7).
- **Entre análises, é simultâneo:** `rodar.py` recebe N solicitações e abre N orquestradores (`fluxo/orquestrador.py`) ao mesmo tempo.
- **Como, em Python puro (decisão C7):** com threads da biblioteca padrão (`concurrent.futures`), sem dependência nova. Threads são "linhas de execução" dentro do mesmo programa. Servem bem aqui porque quase todo o tempo de uma análise é espera pela resposta da IA pela rede: enquanto uma análise espera, as outras trabalham.
- **O que é compartilhado entre análises, e como é protegido:**
  - orçamento: contador na memória, com trava (seção 5.6, decisão C4);
  - telemetria: um só escritor por vez no `telemetria.jsonl`, com trava;
  - saídas: um arquivo por execução, então nunca colidem;
  - lakehouse: as análises só leem o ouro. Quando chega uma base nova, a reconstrução tem trava (só uma de cada vez); uma análise que já começou termina com a versão da base com que começou, e as novas esperam a versão nova ficar pronta (seção 5.11).
- **Isolamento de falhas:** o erro de uma análise não derruba as outras. Ele é gravado na trilha daquela análise, e ela vai para analista.
- **Teste:** várias análises rodam ao mesmo tempo e se confere que nenhuma trilha se mistura com outra. Precisa da base de desenvolvimento (seção 4.3).
- **Perguntas ao lojista com várias análises ao mesmo tempo (decisão C17):** a análise que precisa de um dado para no estado FALTA_DADO, grava as perguntas e libera o lugar para outras análises. Quando a resposta chega, ela continua de onde parou, sem refazer o que já fez. As outras análises não esperam por ela.
- Lote, filas entre várias máquinas e streaming ficam para depois (seções 12.3, 12.4 e 12.6).

### 5.10 Testes de contrato dos adaptadores (decisão C16)

São os testes que **todo** adaptador precisa passar antes de ser liberado. Hoje rodam só com a Anthropic; o mesmo conjunto roda, sem mudança, em qualquer provedor que vier. Como chamam a API de verdade (e custam um pouco), rodam só quando pedidos (`uv run pytest -m provedor`), não a cada mudança.

Todo adaptador precisa provar que:
1. devolve, para cada esquema real do projeto, um JSON que passa na validação do pydantic;
2. transforma uma recusa do modelo no evento "recusa", e um corte por limite de tamanho no evento "cortado";
3. traduz os erros do provedor nas categorias comuns da porta: tentar de novo (limite por minuto, sobrecarga), trocar de provedor (cota, cobrança, falha repetida) ou parar (pedido inválido);
4. preenche todos os campos da telemetria (seção 6.2), ou marca explicitamente "não informado pelo provedor";
5. respeita o tempo máximo de espera;
6. funciona com várias chamadas ao mesmo tempo;
7. nunca escreve a credencial em log, trilha ou telemetria.

### 5.11 O que roda a cada pedido e o que roda só com base nova (decisão C18)

| Parte | Quem faz | Quando roda |
|---|---|---|
| Conferir se os dados que a análise lê mudaram | Script | A cada pedido (C25; depois da entrega, C25 revista) |
| De-para da base bruta para o formato interno (D26) | IA (preenchedor e revisor) e script (perfil, aplicação, checagens); dúvida vai ao dono dos dados | **Só quando a base muda**: colunas novas pedem um de-para novo, e valores novos numa lista fechada, só a tradução deles |
| Bronze, prata, ouro: guardar, aplicar o de-para, conferir e organizar o histórico | Pipeline no Databricks (sem IA) | **Só quando os dados mudam**, e só as linhas que a análise lê (C25) |
| Ler o pedido (do texto do WhatsApp ou da base) | Porta A: IA preenche, Python confere o trecho, IA revisa (D26). Porta B: o de-para já aprovado | A cada pedido |
| **Todas** as métricas, inclusive as que dependem da data, do local e do canal do pedido | Script (`motor/metricas/`) | A cada pedido |
| Regras duras e teto | Script | A cada pedido |
| Agentes, decisor, travas, juiz, parecer | IA e scripts | A cada pedido |
| Indicadores de negócio, de IA e de dados | Script (`avaliacao/`) | Calculados na hora de cada relatório, a partir das saídas gravadas |

- **Como se sabe que a base é nova:** hoje, pela impressão digital da base gravada na cópia local; a análise não lê uma cópia de outra versão (C25 revista). Depois da entrega, a cada pedido, o programa calcula a impressão digital (hash) dos arquivos em `dados/` e, se ela mudou, a das linhas que aquela análise lê, e compara com as da cópia local. Se as linhas mudaram, só elas passam de novo pela pipeline e são baixadas (C25, seção 4.2). Se não mudaram, a cópia existente continua valendo, porque é idêntica à que sairia de novo: a pipeline é determinística.
- **Cada saída grava a impressão digital da base e das linhas que leu**, e a hora da última atualização delas, para se saber sobre que dados exatos cada parecer foi feito.
- **Princípio (decisão C18):** a base e o ouro guardam só dados. O que os dados significam é processado na hora.

---

## 6. Indicadores de sanidade

Três painéis, nesta ordem de importância: **negócio**, IA, dados. Todos são calculados pelo Python a partir das saídas gravadas e aparecem no relatório de resultados.

### 6.1 Negócio (o principal)

**Na hora da decisão (medíveis já na rodada do case):**

Cada um está definido em `semantica/indicadores.yml`, com os limites de alerta da D19, e é calculado por `avaliacao/indicadores.py` (uma função por id); o relatório da avaliação (`avaliacao/relatorio.py`) os reúne. Alguns da tabela abaixo são partes de um mesmo indicador: pedir dado e analista ficam nas taxas de decisão; o que a IA mudou, no valor e na categoria, fica na mudança de categoria pela IA; a regra dura decidindo sozinha fica nas decisões por caminho; a intervenção humana fica nos pareceres apontados pelo juiz (a escolha do dono da política).

| Indicador | O que revela |
|---|---|
| Distribuição das decisões por motivo de não pré-aprovação | Se cada caminho (cliente novo, dado faltando, abaixo do corte, motivo grave) leva a decisões diferentes, como deveria |
| Taxa de aprovação, de aprovação parcial, de recusa | Se o método é conservador ou liberal demais |
| Valor concedido ÷ valor pedido | Quanto do pedido o método atende |
| Decisões por nível de confiança (alta, média, baixa, pagamento único) | Como as parcelas se distribuem e se o nível acompanha a categoria (D29) |
| Maior parcela ÷ compras mensais, por nível | Quanto a parcela compromete do que a loja compra num mês; acima da margem do setor (42,8%) seria um erro da conta (D29) |
| Taxa de "pedir dado" | Falha da base ou da camada de entrada. Alta demais é custo para o vendedor |
| Taxa de "mandar para analista" | Custo operacional. Alta demais anula o ganho de ter IA |
| Taxa em que a IA mudou de categoria, e em que direção | Onde a IA discorda da conta |
| Taxa em que a IA propôs valor menor que o permitido, e quanto menor | Onde a IA desconfia do tamanho calculado |
| Taxa em que a regra dura decidiu sozinha | Quanto da carteira nem precisa de IA |
| Concordância entre "só regras" e "regras + IA", e os motivos de divergência | O que a IA acrescenta de fato |
| Exposição total concedida e concentração por lojista | Risco de carteira |
| Tempo até a decisão | Promessa de "crédito rápido" |
| Decisões por região ou segmento do lojista | Viés |
| Pares gêmeos com a mesma decisão e a mesma categoria (D17) | Se um substituto (nome, jeito de escrever, trecho proibido) mexe na decisão |
| Trechos tirados pela limpeza do texto, por tipo | O que os vendedores escrevem que não pode pesar, e se a limpeza exagera |
| Taxa de pareceres apontados pelo juiz, e o que o dono da política fez com cada um | Qualidade dos pareceres |
| Taxa de intervenção humana (o dono da política mudou a decisão) | Onde o fluxo ainda não decide como o dono da política decidiria |

**Depois da decisão (como saber se o método funciona; precisa de desfecho real):** no case, desenhados e não rodados (D9, D24). Cada um fica definido na camada semântica e descrito no guia como seria medido em produção.

| Indicador | O que revela |
|---|---|
| Inadimplência por safra (mês de concessão) e por caminho | Acerto do risco, com definição de inadimplência da seção 3 |
| Primeiro pagamento não feito | Sinal precoce de fraude |
| Perda esperada × perda realizada | Calibração do teto |
| Recorrência: o lojista voltou a comprar? | Benefício de conceder |
| Aumento de consumo × lojistas parecidos sem crédito | Benefício para a indústria |
| Rentabilidade por decisão: receita − perda − custo da análise (incluindo tokens e tempo de analista) | Se o método se paga |
| Mudança do perfil dos pedidos ao longo do tempo | Quando a política precisa ser revista |

Uma limitação a registrar no guia, que vale também em produção: de quem foi **recusado** não se observa o desfecho. Medir isso exigiria aprovar de propósito uma pequena parte dos recusados, e isso não é feito (D20): o erro de recusar não é medido, e as reversões do analista mostram só uma parte dele.

### 6.2 IA (por chamada, gravado em `saidas/telemetria.jsonl`)

**[fonte]** Campos baseados no que as APIs devolvem (Anthropic: `usage`, `stop_reason`, `request-id`; OpenAI: `usage` com tokens de cache e de raciocínio, `system_fingerprint`) e no que o MLflow registra por etapa.

- Identificação: análise, estado, tarefa, ambiente, data e hora
- Provedor, modelo (identificador exato), versão da API, `system_fingerprint` quando existir
- Versão do prompt (impressão digital do arquivo), versão do esquema, versão da semântica e da política
- Parâmetros **enviados** e **efetivos**: temperatura, `top_p`, `top_k`, `max_tokens`, esforço ou raciocínio, `seed`
- Tokens: entrada, saída, raciocínio, lidos e escritos no cache de prompt do provedor (zero enquanto ele estiver desligado); custo estimado
- Latência total; número de tentativas; motivo de cada nova tentativa
- `stop_reason` (ou equivalente), recusa, corte por limite
- Validação do esquema: passou ou falhou, e o erro
- Fallback acionado: de qual provedor para qual, por quê
- Orçamento restante da análise e da rodada
- Identificador da requisição no provedor (para abrir chamado com ele)

**Agregados:** taxa de falha de esquema, taxa de fallback, latência mediana e no percentil 95, custo por análise, **estabilidade** (concordância da categoria em N repetições), **concordância entre provedores**, taxa de pareceres apontados pelo juiz, concordância do dono da política com o juiz.

### 6.3 Dados (por execução do pipeline)

- Contagem de registros entrando e saindo de cada camada; nenhum registro some sem explicação
- Taxa de quarentena por expectativa e por dimensão (completude, validade, unicidade, consistência, atualidade, acurácia)
- Mudança de esquema em relação ao contrato
- Impressão digital da base de entrada (para saber exatamente sobre que base cada parecer foi feito)
- Cobertura semântica: % das métricas calculadas pelo motor com definição completa em `semantica/`; % de campos do contrato usados por algum termo

---

## 7. Arquitetura-alvo × o que cabe no case

O case usa o Databricks de verdade (conta gratuita) para os dados e um programa em Python no computador para a análise. O guia mostra como cada peça cresceria numa empresa.

| Peça | No case (construído) | Em produção numa empresa (desenho) |
|---|---|---|
| Medalhão e ambientes | Databricks Free Edition: catálogos `dev`, `staging`, `prod`, tabelas Delta, pouso em volume | Um espaço de trabalho por ambiente; só contas de serviço escrevem em produção |
| Linha de montagem e qualidade | Pipeline declarativa do Lakeflow em SQL, expectativas nativas, tabela de quarentena | O mesmo, com monitoramento contínuo e alertas |
| Leitura do ouro pela análise | Cópia local, marcada com a versão da base e do de-para; a conferência a cada pedido, que atualiza só as linhas que a análise lê, fica para depois da entrega (C18, C24, C25 revista) | Dados do programa num banco operacional, em tempo real; histórico processado de forma incremental e publicado num banco de consulta rápida; frequência definida pela política (seção 12.12) |
| Camada semântica | `semantica/*.yml`, contas no Python, descrições copiadas para o catálogo | Metric views, se as contas passarem para a plataforma |
| Porta de IA e fallback | `ia/porta.py`, adaptadores, lista de provedores | Gateway de IA com vários provedores, fallback e divisão de tráfego |
| Orçamento e limites | Na memória do programa, com trava (C4) | Redis ou os limites do gateway |
| Registro de chamadas | `saidas/telemetria.jsonl` | Tabelas de inferência e rastros do MLflow |
| Juiz e avaliação | Juiz que aponta, dono da política que decide; avaliação no staging | Avaliação contínua sobre uma amostra do tráfego |
| Lote, filas, circuit breaker | Não construídos (seção 12) | Fila de trabalhos e workers; gateway com fallback |

---

## 8. Estrutura de pastas

```
README.md    o que o projeto faz e como rodar (publicado)
docs/        plano.md, decisoes.md, ideias.md, guia.md, resultados.md, politica.md, premissas.md,
             formato_dos_dados.md e o_que_a_base_precisa_ter.md (gerados do contrato)
semantica/   termos.yml, metricas.yml, indicadores.yml, perguntas.yml, contrato.yml, politica.yml   definições, sem dados
dados/       a base recebida, intocada, no padrão de quem a fez (este repositório não cria dados)
databricks.yml                                    Asset Bundles: a pipeline e os três ambientes no Databricks
pipeline/    pipeline declarativa do Lakeflow (C22): gerar.py (escreve gerado/bronze.sql, a base numa tabela, um fluxo
             por arquivo do ambiente; fora do git), series.sql (as séries públicas, do bronze ao ouro),
             gerar_prata.py → prata.sql (prata, quarentena e ouro da base, gerados do contrato; no git)
carga/       databricks.py (a única ponte com o Databricks, C23), pouso.py (sobe a base, as séries e a prata),
             series.py (busca as séries públicas, D16q), prata.py (o resultado do de-para em arquivos, C28),
             ouro_local.py (a cópia local do ouro, C24), conferir_prata.py (o ouro contra o Python, linha por linha),
             cota.py (a cota de tabelas do Unity Catalog, conferida antes de implantar)
config/      dev.yml, staging.yml, prod.yml   rotas de modelos, tarefas, escada, orçamento e limites por ambiente
motor/       semantica.py, contrato.py, politica.py (lê semantica/politica.yml, C29), ficha.py (a ficha cortada na data
             do pedido, D9), metricas/ (uma função por métrica da semântica, um arquivo por grupo), regras.py,
             limite.py (valor, nota, borda e a decisão de partida), medicao.py (só regras, D25)
preenchimento/  perfil.py, de_para.py (esquema e operações da lista fechada), aplicar.py, checagens.py,
             codigo_ia.py (a exceção), registro.py, preparacao.py (porta B); conferir_entrada.py, entrada.py (porta A)   (D26)
ia/          config.yml (catálogo de provedores e preços), tipos.py, configuracao.py, porta.py, roteador.py,
             orcamento.py, telemetria.py, fumaca.py; adaptadores/: provedor_anthropic.py (a API),
             estrutural.py (simulado, só dev, C26), claude_code.py (assinatura, dev e staging, C27)
agentes/     preenchedor_base.py, revisor_base.py, entrada.py, revisor_entrada.py, limpeza.py, triagem.py, fraude.py, risco.py,
             comercial.py, decisor.py, comprovante.py, juiz.py, comum.py, glossario.py, esquemas.py, prompts/
fluxo/       estados.py, orquestrador.py (uma análise), trilha.py, travas.py, bandeiras.py (D27), limpeza.py (D17),
             comprovante.py (D22), parecer.py (C31), revisao.py (D28), comparar.py (API × Claude Code)
avaliacao/   indicadores_dados.py (relatório de qualidade e perfil da base, fase 5), indicadores.py (os indicadores
             medidos, uma função por id), benchmark.py e benchmark.yml (os casos-chave, D18), saidas.py (as
             execuções gravadas), relatorio.py (o relatório da avaliação → docs/resultados.md)
preparar.py  primeira carga de um ambiente: aplica o de-para aprovado, sobe a base e a prata para o pouso, roda a
             pipeline, confere, baixa o ouro e grava o relatório de qualidade
analisar.py  uma análise
rodar.py     recebe N solicitações e roda N análises ao mesmo tempo
lakehouse/ saidas/          gerados, fora do git (cópia do ouro e de-para aprovado; saidas/<lojista>/<execução>.json)
testes/
```

---

## 9. Prazo

Entrega em 2026-12-09.

## 10. Decisões

Todas as decisões, tomadas e pendentes, estão em `docs/decisoes.md`, com as opções, a escolha e o motivo. Este plano só reflete as que já foram tomadas.

## 11. O que ficou de fora, e por quê

- **Cache de respostas, de qualquer tipo:** decisão C2. Cada pedido roda o fluxo inteiro.
- **Busca semântica em documentos (RAG), banco vetorial, memória em banco NoSQL:** decisão C3. O case não tem documentos para buscar, e o histórico do lojista é uma tabela que o Python lê com exatidão. O lugar disso é ocupado pela camada semântica, entregue a cada agente só com os termos de que ele precisa. Volta a ser avaliado se surgirem documentos (seção 12.8).
- **Redis, filas, lote, streaming, circuit breaker, microsserviços:** não construídos, mas registrados com o caminho para construir na seção 12.
- **Ideias de critérios que não entraram:** `docs/ideias.md` diz a situação de cada uma. As ideias 1 a 16 foram decididas na fase 1 (D16b, D16i a D16r); o que não foi aprovado fica fora do escopo, e a 17 fica para o desenho de produção (D24). Entram na apresentação como ideias com potencial.
- **Treinar ou ajustar modelos (fine-tuning):** decisão C12: "treinar agentes" quer dizer, por enquanto, melhorar por exemplos e pela camada semântica. Ajustar o modelo depende de meses de desfecho real. O desenho prepara isso com a trilha, as escolhas do dono da política e a aderência à camada semântica.

## 12. Longo prazo: o que falta para escalar

O projeto deve poder crescer depois, e tudo o que for preciso para isso tem de estar escrito aqui, para que seja fácil fazer quando chegar a hora. Cada item diz o que é, por que não entra agora, o sinal de que chegou a hora e o que o desenho de hoje já deixa pronto.

### 12.0 Regras que valem desde já, para não fechar portas

Estas regras custam pouco agora e evitam reescrever o projeto depois:
1. **Cada análise é isolada:** recebe uma ficha e devolve uma saída, sem depender de nada guardado por outra análise. É o que permite rodar muitas ao mesmo tempo no futuro.
2. **Nenhuma chamada de IA fora da porta.** Trocar ou somar provedor não mexe no núcleo.
3. **Tudo o que muda por ambiente fica na configuração** (base, modelos, orçamento, limites), nunca no código.
4. **Identificador único por execução** e nada sobrescrito: duas execuções nunca colidem, mesmo rodando juntas.
5. **Telemetria em uma linha por chamada (JSONL):** esse formato vira tabela de banco sem conversão.
6. **Pipeline que pode rodar de novo do zero** a partir de `dados/`: é o que permite levá-lo para outra plataforma.
7. **Nada de caminho de arquivo fixo no código:** os caminhos vêm da configuração.
8. **Nada compartilhado entre análises sem trava** (orçamento, telemetria), e um só arquivo de código para cada coisa compartilhada, para poder trocar o lugar onde ela mora sem mexer no resto.

### 12.1 Segundo provedor de IA (e outros)
- **Por que não agora:** hoje só há acesso ao Claude (decisões C6 e C16). A prova real espera haver conta em outro provedor, em vez de simular um (C16).
- **Quando:** assim que houver conta e chave de outro provedor.
- **Passo a passo, quando chegar a hora:**
  1. Instalar o pacote do provedor (com aprovação e conferência da origem do pacote, decisão C23).
  2. Pôr a chave no `.env` (feito à mão pelo dono do projeto, nunca pela IA).
  3. Criar `ia/adaptadores/<provedor>.py`, implementando o mesmo contrato da porta: mandar as mensagens e o esquema, receber o JSON, preencher o registro de telemetria (tokens, `stop_reason` ou equivalente, identificador da requisição, parâmetros enviados e efetivos).
  4. Conferir que os esquemas continuam no "menor denominador comum" da seção 5.2.
  5. Acrescentar o provedor à lista de fallback de cada nível na configuração.
  6. Rodar o teste de fumaça com o novo provedor e o teste de estabilidade; comparar a concordância entre provedores.
  7. Passar pelo processo de liberação abaixo.
- **O que já fica pronto:** a porta, a lista de fallback na configuração, a marca `liberado`, o teste que proíbe SDK de provedor fora de `ia/adaptadores/` e os testes de contrato (seção 5.10).

**Liberação de um provedor novo (obrigatória antes de qualquer cliente real):**
1. Passa em todos os testes de contrato (seção 5.10).
2. Roda o conjunto de desenvolvimento inteiro, e a estabilidade fica acima do mínimo definido na decisão D21.
3. Em `staging`, as decisões do provedor novo sobre o conjunto de desenvolvimento são comparadas às do provedor já liberado; o dono da política revisa cada divergência.
4. Custo e tempo por análise são medidos e cabem no orçamento.
5. Os termos de uso e de privacidade do provedor são revisados (decisão C11).
6. O dono do projeto aprova, e só então a configuração recebe `liberado = true`.

**Limitações e premissas, ditas com todas as letras:**
- Nada do que se testa hoje prova que outro provedor funciona. O que se prova hoje é só que o núcleo **não depende, no código,** da Anthropic.
- Os prompts serão escritos e ajustados com os modelos Claude, da Anthropic. Outro modelo pode entendê-los de outro jeito e decidir diferente com a mesma ficha.
- A saída estruturada tem garantias diferentes em cada provedor (seção 5.2). O esquema comum reduz o problema, não o elimina.
- Contagem de tokens, preços, limites por minuto, parâmetros (temperatura, esforço de raciocínio) e filtros de recusa mudam de um provedor para outro. Orçamento e limites terão de ser recalibrados.
- Premissa: o provedor novo oferece saída em JSON com esquema. Se não oferecer, o adaptador dá mais trabalho e a validação do nosso lado passa a ser a única garantia.
- Premissa: o provedor novo aceita chamadas simultâneas no volume configurado. Se não aceitar, o limite de chamadas simultâneas dele precisa ser menor.

### 12.2 Circuit breaker (disjuntor)
- **O que é:** se um provedor começa a falhar ou a ficar lento, ele é "desligado" por alguns minutos e as chamadas vão direto para o próximo da lista, sem esperar o erro de cada uma. Depois de um tempo, testa-se de novo.
- **Por que não agora:** com um provedor só, não há para onde desviar; e uma rodada de case é pequena.
- **Quando:** com dois ou mais provedores e volume suficiente para lentidão virar problema.
- **O que já fica pronto:** a telemetria grava latência e erro por provedor, que são os números de que o disjuntor precisa para decidir.

### 12.3 Processamento em lote
- **O que é:** mandar muitas análises de uma vez para o provedor e buscar os resultados depois. **[fonte]** Na Anthropic custa 50% menos, mas pode levar até 24 horas, e os resultados chegam fora de ordem.
- **Por que não agora:** cada provedor tem a sua API de lote, e o case não tem volume que justifique.
- **Quando:** quando rodar a carteira inteira de uma vez for rotina, sem urgência.
- **O que já fica pronto:** análises isoladas e identificador por execução (para casar cada resultado com o seu pedido).

### 12.4 Filas e workers (trabalho em segundo plano)
- **O que é:** os pedidos entram numa fila; programas separados (workers) vão pegando um de cada vez e processando, e o lojista recebe a resposta quando fica pronta.
- **Situação:** várias análises ao mesmo tempo **já** fazem parte do case, dentro de um só programa (seção 5.9). O que fica para depois é espalhar o trabalho por várias máquinas, com uma fila no meio.
- **Por que não agora:** exige um serviço de fila e programas rodando o tempo todo em mais de uma máquina.
- **Quando:** quando os pedidos forem mais do que um computador dá conta, ou quando um pedido precisar sobreviver a um desligamento no meio da análise.
- **O que já fica pronto:** a máquina de estados (um pedido pode parar num estado e continuar depois, em outro worker), as análises isoladas e as travas nos pontos compartilhados.

### 12.5 Limites e orçamento compartilhados (Redis)
- **O que é:** Redis é um "caderno de anotações" muito rápido, que vive na memória de um servidor e que vários programas conseguem ler e escrever ao mesmo tempo. Com ele, todos os workers enxergam o mesmo contador de gasto e de pedidos por usuário.
- **Situação (decisão C4):** hoje o contador fica na memória do programa, com trava, porque todas as análises simultâneas rodam dentro de um só programa. **Quando a escala aumentar, ele deve ser aprimorado para o Redis.** (Passo intermediário possível, se um dia houver várias cópias do programa no mesmo computador: SQLite, que já vem com o Python.)
- **Quando:** quando houver mais de uma máquina (12.4) ou usuários externos que possam abusar (mandar mil pedidos).
- **O que já fica pronto:** o orçamento já é conferido antes de cada chamada, num único lugar (`ia/orcamento.py`); trocar o arquivo pelo Redis muda só esse arquivo.

### 12.6 Streaming na conversa
- **O que é:** a resposta aparece aos poucos, enquanto a IA escreve, como nos chats de IA.
- **Por que não agora:** só melhora a sensação de espera, e complica a validação do JSON, que só pode ser conferido no fim.
- **Quando:** quando a porta A virar uma conversa real com o vendedor.

### 12.7 Gateway de IA e plataforma de dados
- **O que é:** em vez de cada programa falar com os provedores, todos falam com um "portão" central que cuida de fallback, limites, orçamento e registro. **[fonte]** O Databricks oferece isso (Unity Gateway), junto com tabelas Delta em catálogos por ambiente, expectativas do Lakeflow, metric views e rastros do MLflow (seção 7).
- **Quando:** quando o projeto sair do computador e virar serviço de uma empresa.
- **O que já fica pronto:** a porta (seção 5.1) já faz o papel do gateway em miniatura; o medalhão em pastas já segue o desenho de catálogo por ambiente e camada por esquema.

### 12.8 Busca em documentos (RAG)
- **Por que não agora (decisão C3):** não há documentos.
- **Quando:** se entrarem documentos que os agentes precisem consultar, como contratos da indústria com o lojista, a política em texto longo ou anotações de analistas.

### 12.9 Painel ao vivo e monitoramento contínuo
- **O que é:** em vez de um painel gerado depois de cada rodada, um painel que se atualiza sozinho, com alertas (por exemplo, a taxa de "mandar para analista" passou do limite), e o juiz rodando sobre uma amostra das análises reais.
- **Quando:** com análises acontecendo o tempo todo, em produção.
- **O que já fica pronto:** a telemetria e as saídas já têm os campos que o painel usaria.

### 12.10 Microsserviços
- **O que é:** separar o sistema em programas independentes que conversam pela rede (por exemplo, um para o pipeline, um para a IA, um para as decisões).
- **Situação:** decisão C15: por enquanto, um programa único com fronteiras claras; o Databricks já faz a preparação dos dados à parte (C20). As pastas e a porta de IA mantêm a separação possível depois.

### 12.11 O lojista conversando direto
- **O que é:** hoje quem escreve na porta A é o vendedor da indústria (decisão D10). Depois, o próprio lojista poderia pedir crédito sem passar pelo vendedor.
- **O que muda:** um prompt de entrada com o tom de quem pede para si, a fonte `declarado pelo lojista` e o peso menor do que ele declara sobre si mesmo (ele tem interesse em parecer bom pagador).
- **O que já fica pronto:** a ficha grava quem escreveu, e o miolo do fluxo não sabe de onde a ficha veio.

### 12.12 Dados atualizados com frequência
- **O que é:** no case, cada pedido confere a base e, se as linhas que lê mudaram, espera uma rodada da pipeline (C25). Com o programa muito usado e a base mudando o tempo todo, isso não funciona: cada rodada leva minutos, há uma pipeline ativa por vez, e o vendedor espera uma resposta rápida. Em escala, o histórico precisa já estar atualizado quando o pedido chega. O desenho:
  1. **Separar dois tipos de dado, que mudam em velocidades diferentes.**
     - O histórico vindo dos fornecedores (compras e pagamentos) chega em lotes, dos sistemas de cada fornecedor (premissa P1). É o trabalho do Databricks.
     - O que o próprio programa gera (pedidos, decisões, limite concedido, exposição na Robbin) muda a cada pedido e precisa estar sempre atualizado. Exemplo: se o lojista teve R$ 10 mil aprovados há cinco minutos e pede de novo, a exposição precisa incluir esses R$ 10 mil. Esse dado vai direto para um banco operacional (um Postgres, por exemplo) e não passa pelo Databricks no caminho da decisão. O Databricks recebe uma cópia depois, para a avaliação e para as análises de carteira.
  2. **Processar só o que é novo.** **[fonte]** Em vez de rodar a pipeline inteira, as tabelas de streaming da pipeline declarativa do Lakeflow (C22) processam cada linha de entrada uma vez só: a cada rodada, só as linhas que chegaram desde a anterior.
  3. **Publicar em vez de baixar.** **[fonte]** O ouro é publicado num banco que responde por chave (o histórico de um lojista) rapidamente, e só as linhas alteradas são enviadas. No Databricks, isso é o Lakebase (um Postgres gerenciado, integrado à plataforma) com **tabelas sincronizadas** (*synced tables*): uma tabela do Unity Catalog é copiada para uma tabela Postgres de leitura, com uma chave primária. O modo *Triggered* aplica só as mudanças, sob demanda ou em intervalos; o modo *Continuous* faz isso continuamente, com segundos de atraso. Os dois exigem o *change data feed* ligado na tabela de origem (o registro, linha a linha, do que mudou).
  4. **Rastreabilidade.** **[fonte]** A impressão digital do arquivo dá lugar à versão da tabela: no Delta, cada escrita cria uma versão numerada, e o histórico da tabela mostra a versão e a hora de cada uma. Cada decisão grava a versão que leu e a hora da última atualização.
  5. **A frequência é política, não técnica (D22).** O que a Robbin registra (créditos, saldo, atraso), em tempo real; o histórico da distribuidora, um lote por dia; bureau e cadastro público, consultados a cada pedido; negócios parecidos, até 1 mês. O que importa é o compromisso na janela, não a idade do dado: se nenhum compromisso com a distribuidora ou a Robbin está em aberto e vencido (ou vencendo) até o pedido, o dado desatualizado não muda nada; se algum está, a análise pausa em FALTA_DADO e pede o comprovante. Comprovante aceito pela IA: o pagamento conta como pago e declarado, na nota e na regra de atraso grave, que não bate. Sem comprovante: vale o dado, com marca na trilha; a IA pode descer uma categoria ou reduzir, sem recusar só por isso. São casos de cauda. Indicadores a acompanhar: pedidos com compromisso na janela, comprovantes aceitos e recusados.
  6. **Por que não agora:** a base do case é fixa e feita fora do projeto; a conta é a Free Edition (cota diária e limite de tarefas, C19); e o objetivo é mostrar o raciocínio do crédito, não a infraestrutura. A conferência a cada pedido, com atualização só do que a análise lê, mostra que o problema foi visto, sem complicar o case.
- **Quando:** quando a espera por uma rodada da pipeline passar a acontecer com frequência, ou quando o programa passar a registrar as próprias concessões e um lojista puder pedir de novo logo depois de uma aprovação.
- **O que já fica pronto:** a análise já sabe, pela camada semântica, quais linhas lê, e já atualiza só essas; cada saída já grava a impressão digital das linhas e a hora da última atualização (troca-se pela versão da tabela); a decisão já não depende do Databricks estar no ar (C24); a pipeline já é declarativa (C22), e passar uma tabela para streaming não muda o resto do fluxo; o ouro guarda só dados (C18), o que é exatamente o que um banco de consulta por chave serve.

### 12.13 Parcelas: o que fica para depois (D29)
- **O que é:** a primeira versão das parcelas (D29) usa sempre o número de parcelas do nível, desconta o saldo devedor do total e não lê o que o vendedor pediu.
- **O que muda depois:**
  - ler as parcelas pedidas pelo vendedor ("120 dias em 4 parcelas"): uma coluna opcional no pedido, a porta A lendo as parcelas e o revisor da conversa conferindo;
  - descontar da parcela o que o lojista já paga por mês na Robbin, em vez de descontar o saldo do total;
  - um valor mínimo que valha a operação, para os créditos pequenos da baixa;
  - carência e parcelas de valores diferentes;
  - a taxa, que hoje fica fora do produto (D13).
- **O que já fica pronto:** o cronograma é uma lista de parcelas (número, vencimento e valor) gravada em cada decisão; mudar a regra do número de parcelas mexe só no motor (`motor/limite.py`) e no bloco `parcelas` da política (`semantica/politica.yml`).

### 12.14 A rodada no conjunto de demonstração (prod)
- **O que é:** a medição honesta, num conjunto que ninguém viu (D8). Na entrega, a medição com IA é o benchmark de casos-chave do conjunto de desenvolvimento (D18), e o conjunto de demonstração segue fechado (D8 revista).
- **Antes:** fechar os pontos de política em aberto. Depois da rodada, qualquer mudança gasta o conjunto, e uma nova medição honesta pede um conjunto novo.
- **Como roda:** contar a cota de tabelas do Databricks (o ambiente leva o total a cerca de 420 de 500); `preparar.py prod` com o de-para pela API; a rodada dos pedidos pela API, com `rodar.py prod --continuar`, e a estabilidade (D21); `uv run python -m avaliacao.relatorio prod --origem api --saida docs/resultados.md`.
- **O que já fica pronto:** o relatório, os indicadores, a rodada que continua de onde parou e a estabilidade funcionam em qualquer ambiente. Hoje, `rodar.py` e o modo de medição recusam prod; liberar é tirar essa trava, depois de fechada a política.
