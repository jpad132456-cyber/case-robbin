# Formato dos dados: o formato interno do produto

> Gerado de `semantica/contrato.yml` por `uv run python -m motor.contrato`. Não edite à mão.

Este é o formato em que o produto guarda e lê os dados: as tabelas da prata e do ouro (plano, seção 4) e a ficha de cada pedido. **A base não precisa seguir este formato.** Ela chega no padrão de quem a fez, e a camada de preenchimento leva o dado bruto até aqui (decisão D26). Para quem monta a base, o documento é `docs/o_que_a_base_precisa_ter.md`.

## Como ler
- **Nome:** cada coluna é `tabela.coluna`, o mesmo nome usado em `semantica/metricas.yml` e `semantica/indicadores.yml`.
- **Tipos:** código (identificador sem significado próprio), texto, inteiro, reais (com centavos), percentual (de 0 a 100), data (AAAA-MM-DD), mês (AAAA-MM), sim ou não, e lista fechada (um dos códigos da lista, no fim deste documento).
- **Vazio:** sem texto na coluna "Se vazio", o valor não pode faltar, e a linha sem ele vai para a quarentena. Com texto, ele diz o que o vazio quer dizer.
- **Chave:** liga linhas e tabelas. É a única coluna que pode não ser usada por nenhuma métrica. A **chave única** identifica a linha e não se repete na tabela: duas linhas com a mesma chave e conteúdo diferente vão para a quarentena.
- **Código calculado:** telefone, conta, documento do sócio e endereço viram um código calculado pelo Python a partir do valor bruto. O mesmo valor dá o mesmo código, e nenhum número, CEP, bairro ou nome passa do bronze (D17, D16q, D26).
- **Da conversa:** a camada de entrada pode preencher a coluna a partir da conversa do vendedor (porta A), quando a base não a traz; o valor guarda o trecho de onde saiu, e a fonte fica "declarado pelo vendedor". Se a conversa não traz, o vendedor recebe a pergunta fixa, que pede o fato sem indicar que resposta ajudaria (D13, D26).
- **Usado por:** as métricas e os indicadores da camada semântica que leem a coluna. É calculado da semântica, não escrito à mão.
- Nunca há valores de exemplo.

## Cadastro e sócios

### `lojistas`

Cada linha: um lojista do conjunto, com ou sem pedido.

| Coluna | Tipo | Se vazio | Significado | Usado por |
|---|---|---|---|---|
| `lojista_id` | código | não pode | Identifica o lojista em todas as tabelas. | chave única |
| `tipo` | lista `tipo_de_lojista` | Tipo desconhecido: o lojista não serve de parecido; sem histórico, o pedido dele vai para o analista (D16g). | O tipo de negócio do lojista. O preenchedor traduz a descrição da base para um dos quatro tipos. | `compras_dos_parecidos`, `decisoes_por_segmento`, `mudanca_do_perfil_dos_pedidos` |
| `data_abertura` | data | Não se sabe; a idade do CNPJ pesa contra (D15b). | Data de abertura do CNPJ. | `cnpj_novo`, `idade_do_cnpj` |
| `situacao_cadastral` | lista `situacao_cadastral` | Não consultada; o pedido vai para o analista (D15b). | Situação do CNPJ no cadastro público, na data mais recente da base. | `cnpj_irregular` |
| `regime_tributario` | lista `regime_tributario` | Não se sabe; pesa contra: o sinal de compras acima do teto do regime conta como batido (D15b). | Regime tributário do CNPJ. | `compras_acima_do_teto_do_regime` |
| `vendedor_que_trouxe` | código | Não se sabe quem trouxe; o lojista fica fora da carteira de qualquer vendedor. | O vendedor da distribuidora que trouxe o cliente. O mesmo vendedor tem o mesmo código em todas as tabelas. | chave, `carteira_do_vendedor` |

### `lojistas_atividades`

Cada linha: uma atividade econômica (CNAE) do lojista, principal ou secundária.

| Coluna | Tipo | Se vazio | Significado | Usado por |
|---|---|---|---|---|
| `lojista_id` | código | não pode | O lojista. | chave; liga a `lojistas` |
| `cnae` | texto | não pode | Código da subclasse CNAE, só com os 7 dígitos. | `atividade_fora_do_setor` |

### `lojistas_telefones`

Cada linha: um telefone do lojista.

| Coluna | Tipo | Se vazio | Significado | Usado por |
|---|---|---|---|---|
| `lojista_id` | código | não pode | O lojista. | chave; liga a `lojistas` |
| `telefone_ref` | código (código calculado) | não pode | Código do telefone, calculado pelo Python a partir do número: o mesmo número dá o mesmo código. O número em si não passa do bronze. | `lojista_ligado_a_inadimplente` |

### `lojistas_contas`

Cada linha: uma conta bancária da empresa do lojista.

| Coluna | Tipo | Se vazio | Significado | Usado por |
|---|---|---|---|---|
| `lojista_id` | código | não pode | O lojista. | chave; liga a `lojistas` |
| `conta_ref` | código (código calculado) | não pode | Código da conta (banco, agência e número), calculado pelo Python: a mesma conta dá o mesmo código. | `lojista_ligado_a_inadimplente` |

### `alteracoes_cadastrais`

Cada linha: uma alteração no cadastro público do lojista.

| Coluna | Tipo | Se vazio | Significado | Usado por |
|---|---|---|---|---|
| `lojista_id` | código | não pode | O lojista. | chave; liga a `lojistas` |
| `data` | data | não pode | Data da alteração. | `mudanca_recente_no_cadastro` |
| `campo` | lista `campo_alterado` | não pode | O que mudou. | `mudanca_recente_no_cadastro` |

### `socios`

Cada linha: um sócio, atual ou antigo, de um lojista.

| Coluna | Tipo | Se vazio | Significado | Usado por |
|---|---|---|---|---|
| `lojista_id` | código | não pode | O lojista. | chave; liga a `lojistas` |
| `pessoa_ref` | código (código calculado) | não pode | Código da pessoa, calculado pelo Python a partir do documento dela: a mesma pessoa tem o mesmo código em qualquer lojista. O documento não passa do bronze. | chave, `cpf_dos_socios`, `lojista_ligado_a_inadimplente` |
| `participacao` | percentual (% do capital, de 0 a 100) | Não se sabe; pesa contra (D15b). | Parte do capital do lojista que é desta pessoa. | `cpf_dos_socios`, `empresa_anterior_fechada_devendo` |
| `administrador` | sim ou não | não pode | Se a pessoa é administradora do CNPJ. | `cpf_dos_socios`, `empresa_anterior_fechada_devendo` |
| `data_entrada` | data | Não se sabe; pesa contra (D15b). | Data em que a pessoa entrou na sociedade. | `troca_recente_de_socio` |
| `data_saida` | data | Ainda é sócia. | Data em que a pessoa saiu da sociedade. | `troca_recente_de_socio` |

### `empresas_dos_socios`

Cada linha: outra empresa que um sócio relevante tem ou teve.

| Coluna | Tipo | Se vazio | Significado | Usado por |
|---|---|---|---|---|
| `pessoa_ref` | código | não pode | O sócio. | chave; liga a `socios` |
| `cnae_principal` | texto | Não se sabe; pesa contra: a experiência no setor não conta a favor (D15b). | Código da subclasse CNAE da atividade principal da outra empresa, com os 7 dígitos. | `experiencia_no_setor` |
| `data_abertura` | data | Não se sabe; pesa contra: a experiência no setor não conta a favor (D15b). | Data de abertura da outra empresa. | `experiencia_no_setor` |
| `data_fechamento` | data | Não fechou. | Data em que a outra empresa foi fechada (baixada). | `empresa_anterior_fechada_devendo`, `experiencia_no_setor` |
| `fechou_devendo` | sim ou não | Não se sabe; pesa contra (D15b). | Se a outra empresa fechou deixando dívida. | `cpf_dos_socios`, `empresa_anterior_fechada_devendo`, `experiencia_no_setor` |

## Relação com a distribuidora

### `compras`

Cada linha: um item (ou um grupo de itens da mesma categoria) de uma compra do lojista na distribuidora.

| Coluna | Tipo | Se vazio | Significado | Usado por |
|---|---|---|---|---|
| `compra_id` | código | não pode | Identifica a compra; os itens da mesma compra têm o mesmo código. | chave |
| `lojista_id` | código | não pode | O lojista. | chave; liga a `lojistas` |
| `data` | data | não pode | Data do faturamento da compra. | `tempo_de_relacionamento`, `meses_ativos`, `regularidade`, `relacionamento_e_regularidade`, `novo_na_distribuidora`, `ticket_medio`, `compra_media_mensal`, `tendencia_da_compra`, `crescimento_apos_credito`, `pedido_sobre_mesmo_mes`, `tipo_de_compra`, `prazo_sobre_ciclo`, `cliente_dormente`, `contradicao_com_a_base`, `ciclo_de_giro_por_categoria`, `compras_dos_parecidos`, `valor_maximo`, `ciclo_efetivo`, `parcela_maxima`, `prazo_maximo` |
| `categoria` | lista `categoria_de_produto` | não pode | A categoria do produto. O preenchedor traduz a descrição da base para uma das oito categorias (D16s). | `prazo_sobre_ciclo`, `mix_novo`, `ciclo_de_giro_por_categoria`, `compras_dos_parecidos`, `valor_maximo`, `ciclo_efetivo`, `parcela_maxima`, `prazo_maximo` |
| `valor_bruto` | reais | não pode | Valor faturado do item, já com o desconto comercial, antes de cancelamentos, devoluções e garantias. O valor líquido é calculado pelo Python (D16u). | `ticket_medio`, `compra_media_mensal`, `tendencia_da_compra`, `dependencia`, `taxa_de_devolucao`, `exposicao_sobre_compra_media`, `crescimento_apos_credito`, `compras_acima_do_teto_do_regime`, `pedido_sobre_compra_media`, `pedido_fora_do_normal`, `pedido_sobre_mesmo_mes`, `tipo_de_compra`, `contradicao_com_a_base`, `venda_cartao_sobre_compras_totais`, `divida_no_sistema_financeiro`, `compras_mensais`, `compras_dos_parecidos`, `valor_maximo`, `ciclo_efetivo`, `receita_estimada`, `parcela_maxima` |
| `cancelada` | sim ou não | não pode | Se a compra inteira foi cancelada antes da entrega. | `meses_ativos`, `regularidade`, `relacionamento_e_regularidade`, `ticket_medio`, `compra_media_mensal`, `tendencia_da_compra`, `dependencia`, `exposicao_sobre_compra_media`, `crescimento_apos_credito`, `compras_acima_do_teto_do_regime`, `pedido_sobre_compra_media`, `pedido_fora_do_normal`, `pedido_sobre_mesmo_mes`, `tipo_de_compra`, `venda_cartao_sobre_compras_totais`, `divida_no_sistema_financeiro`, `compras_mensais`, `compras_dos_parecidos`, `valor_maximo`, `ciclo_efetivo`, `receita_estimada`, `parcela_maxima` |
| `endereco_entrega_ref` | código (código calculado) | Não informado. | Código do endereço de entrega, calculado pelo Python só a partir do CEP de entrega, com 8 dígitos: o mesmo CEP dá o mesmo código (a rua e o número vêm escritos de jeitos diferentes em cada sistema). O endereço, o CEP e o bairro não passam do bronze. | `endereco_de_entrega_novo` |

### `devolucoes`

Cada linha: uma devolução, troca em garantia ou cancelamento parcial de uma compra.

| Coluna | Tipo | Se vazio | Significado | Usado por |
|---|---|---|---|---|
| `compra_id` | código | não pode | A compra de origem. | chave; liga a `compras` |
| `categoria` | lista `categoria_de_produto` | não pode | A categoria do produto devolvido. | `compras_dos_parecidos`, `valor_maximo`, `ciclo_efetivo` |
| `data` | data | não pode | Data da devolução, troca ou cancelamento. | `taxa_de_devolucao` |
| `valor` | reais | não pode | Valor estornado ou trocado. | `ticket_medio`, `compra_media_mensal`, `tendencia_da_compra`, `dependencia`, `taxa_de_devolucao`, `exposicao_sobre_compra_media`, `crescimento_apos_credito`, `compras_acima_do_teto_do_regime`, `pedido_sobre_compra_media`, `pedido_fora_do_normal`, `pedido_sobre_mesmo_mes`, `tipo_de_compra`, `venda_cartao_sobre_compras_totais`, `divida_no_sistema_financeiro`, `compras_mensais`, `compras_dos_parecidos`, `valor_maximo`, `ciclo_efetivo`, `receita_estimada`, `parcela_maxima` |
| `tipo` | lista `tipo_de_devolucao` | não pode | O que aconteceu. | `taxa_de_devolucao` |

### `pagamentos_distribuidora`

Cada linha: um título (boleto ou duplicata) do lojista com a distribuidora; se foi pago em partes, uma linha por parte, com o mesmo título.

| Coluna | Tipo | Se vazio | Significado | Usado por |
|---|---|---|---|---|
| `titulo_id` | código | não pode | Identifica o título; as partes pagas do mesmo título têm o mesmo código. | chave |
| `lojista_id` | código | não pode | O lojista. | chave; liga a `lojistas` |
| `vencimento` | data | não pode | Data de vencimento do título. | `pct_pago_em_dia`, `pior_atraso`, `piora_recente`, `folga_de_pagamento`, `atraso_grave_com_a_distribuidora`, `lojista_ligado_a_inadimplente`, `contradicao_com_a_base`, `carteira_do_vendedor` |
| `valor_devido` | reais | não pode | Valor do título inteiro. | `pct_pago_em_dia`, `piora_recente` |
| `data_pagamento` | data | Não pago. | Data em que esta parte foi quitada: por pagamento, por acordo (o título original fecha, e a dívida segue nos títulos novos da renegociação) ou por abatimento (devolução ou cancelamento parcial de itens). | `pct_pago_em_dia`, `pior_atraso`, `piora_recente`, `folga_de_pagamento`, `atraso_grave_com_a_distribuidora`, `lojista_ligado_a_inadimplente`, `contradicao_com_a_base`, `carteira_do_vendedor` |
| `valor_pago` | reais | Não pago. | Valor quitado nesta parte: pago, liquidado por acordo ou abatido (devolução ou cancelamento parcial de itens). | `pct_pago_em_dia`, `piora_recente`, `folga_de_pagamento` |

### `renegociacoes`

Cada linha: uma renegociação ou reemissão de boleto.

| Coluna | Tipo | Se vazio | Significado | Usado por |
|---|---|---|---|---|
| `lojista_id` | código | não pode | O lojista. | chave; liga a `lojistas` |
| `data` | data | não pode | Data da renegociação ou reemissão. | `renegociacao_recente` |
| `origem` | lista `origem_da_renegociacao` | não pode | Com quem foi. | `renegociacao_recente` |

### `dependencia`

Cada linha: uma estimativa das compras totais do lojista, feita para um pedido.

| Coluna | Tipo | Se vazio | Significado | Usado por |
|---|---|---|---|---|
| `pedido_id` | código | não pode | O pedido. | chave; liga a `pedidos` |
| `denominador` | reais (da conversa; pergunta: "Somando todos os fornecedores, quanto o cliente comprou desse tipo de produto nos últimos 12 meses, em reais?") | não pode | Compras totais do lojista, de todos os fornecedores, do mesmo tipo de produto, nos 12 meses antes do pedido. | `dependencia`, `compras_mensais` |
| `fonte` | lista `fonte_da_dependencia` | não pode | De onde veio o número. O valor verificado vem só das notas fiscais autorizadas (D16m). | `dependencia`, `compras_acima_do_teto_do_regime`, `compras_mensais`, `receita_estimada` |

## Bureau e Robbin

### `bureau_empresa`

Cada linha: a consulta ao bureau sobre a empresa, feita para um pedido.

| Coluna | Tipo | Se vazio | Significado | Usado por |
|---|---|---|---|---|
| `pedido_id` | código | não pode | O pedido. | chave; liga a `pedidos` |
| `score` | inteiro (pontos, de 0 a 1000) | Não consultado; pesa contra (D15b). | Score de crédito da empresa, convertido para a escala de 0 a 1000 (a IA escolhe o fator, o Python converte, D16u). | `score_do_bureau` |
| `negativacao_ativa` | sim ou não | Não consultado; o pedido vai para o analista (D15b). | Se havia negativação ativa no CNPJ: pendência financeira com empresas (PEFIN), restrição financeira com bancos (REFIN) ou cheque sem fundo. Protesto tem coluna própria; ação judicial não conta. | `restricao_ativa_no_cnpj` |
| `protesto_ativo` | sim ou não | Não consultado; o pedido vai para o analista (D15b). | Se havia protesto ativo no CNPJ. | `restricao_ativa_no_cnpj` |

### `consultas_de_bureau`

Cada linha: uma consulta de um credor ao CNPJ do lojista.

| Coluna | Tipo | Se vazio | Significado | Usado por |
|---|---|---|---|---|
| `lojista_id` | código | não pode | O lojista. | chave; liga a `lojistas` |
| `data` | data | não pode | Data da consulta. | `consultas_de_credores` |
| `consulente` | lista `consulente` | não pode | Quem consultou. | `consultas_de_credores` |

### `bureau_socios`

Cada linha: a consulta ao bureau sobre um sócio relevante, feita para um pedido.

| Coluna | Tipo | Se vazio | Significado | Usado por |
|---|---|---|---|---|
| `pedido_id` | código | não pode | O pedido. | chave; liga a `pedidos` |
| `pessoa_ref` | código | não pode | O sócio. | chave; liga a `socios` |
| `score` | inteiro (pontos, de 0 a 1000) | Não consultado; pesa contra (D15b). | Score de crédito pessoal, convertido para a escala de 0 a 1000 (D16u). | `cpf_dos_socios` |
| `restricoes` | sim ou não | Não consultado; pesa contra (D15b). | Se havia restrição, protesto ou processo de cobrança ativo contra a pessoa. | `cpf_dos_socios` |
| `dividas_quitadas` | sim ou não | Não se sabe; pesa contra: não conta a favor (D15b). | Se o bureau mostra dívida relevante que a pessoa já quitou: uma negativação ou protesto baixado de mais de R$ 1.000. Sem nenhuma dívida quitada no bureau, é não. | `cpf_dos_socios` |

### `creditos_robbin`

Cada linha: um crédito que o lojista já teve na Robbin, com qualquer fornecedor.

| Coluna | Tipo | Se vazio | Significado | Usado por |
|---|---|---|---|---|
| `credito_id` | código | não pode | Identifica o crédito. | chave única |
| `lojista_id` | código | não pode | O lojista. | chave; liga a `lojistas` |
| `data_concessao` | data | não pode | Data em que o crédito foi concedido. | `novo_na_robbin`, `crescimento_apos_credito` |
| `valor` | reais | não pode | Valor concedido. | `historico_com_a_robbin` |
| `escada` | sim ou não | não pode | Se o crédito foi concedido numa escada de limite. | `valor_permitido` |

### `parcelas_robbin`

Cada linha: uma parcela de um crédito na Robbin.

| Coluna | Tipo | Se vazio | Significado | Usado por |
|---|---|---|---|---|
| `credito_id` | código | não pode | O crédito. | chave; liga a `creditos_robbin` |
| `vencimento` | data | não pode | Data de vencimento da parcela. | `atraso_em_aberto_com_a_robbin`, `historico_com_a_robbin` |
| `valor_parcela` | reais | não pode | Valor da parcela. | `saldo_devedor`, `exposicao`, `exposicao_sobre_compra_media`, `valor_permitido` |
| `data_pagamento` | data | Não paga. | Data do pagamento. | `atraso_em_aberto_com_a_robbin`, `historico_com_a_robbin`, `saldo_devedor` |

### `limites_robbin`

Cada linha: um limite de crédito do lojista na Robbin, na data de um pedido.

| Coluna | Tipo | Se vazio | Significado | Usado por |
|---|---|---|---|---|
| `pedido_id` | código | não pode | O pedido. | chave; liga a `pedidos` |
| `limite` | reais | não pode | Valor do limite. | `limite_disponivel`, `exposicao`, `exposicao_sobre_compra_media`, `valor_permitido` |
| `usado` | reais | não pode | Quanto do limite estava em uso. | `limite_disponivel`, `exposicao`, `exposicao_sobre_compra_media`, `valor_permitido` |

## Pedido e vendedor

### `pedidos`

Cada linha: um pedido de crédito.

| Coluna | Tipo | Se vazio | Significado | Usado por |
|---|---|---|---|---|
| `pedido_id` | código | não pode | Identifica o pedido. | chave única |
| `lojista_id` | código | não pode | O lojista que pede. | chave; liga a `lojistas` |
| `data` | data | não pode | Data do pedido. É a data de corte: nada depois dela entra na análise (D9). | `tempo_de_relacionamento`, `meses_ativos`, `regularidade`, `relacionamento_e_regularidade`, `novo_na_distribuidora`, `novo_na_robbin`, `cnpj_novo`, `pior_atraso`, `atraso_grave_com_a_distribuidora`, `atraso_em_aberto_com_a_robbin`, `idade_do_cnpj`, `troca_recente_de_socio`, `pedido_sobre_mesmo_mes`, `tipo_de_compra`, `cliente_dormente`, `vendas_do_setor_caindo`, `juros_subindo`, `inadimplencia_das_empresas_subindo` |
| `valor` | reais (da conversa; pergunta: "Qual é o valor do crédito pedido, em reais?") | Não veio da base; a camada de entrada procura na conversa e, se não achar, pergunta ao vendedor. | Valor pedido. | `exposicao`, `pedido_sobre_compra_media`, `pedido_fora_do_normal`, `pedido_sobre_mesmo_mes`, `tipo_de_compra`, `mix_do_pedido`, `folga_de_caixa`, `cronograma_de_parcelas`, `valor_concedido_sobre_pedido`, `decisoes_por_nivel_de_confianca`, `mudanca_do_perfil_dos_pedidos` |
| `prazo_dias` | inteiro (dias) (da conversa; pergunta: "Em quantos dias o cliente vai pagar?") | Não veio da base; a camada de entrada procura na conversa e, se não achar, pergunta ao vendedor. | Prazo pedido para pagar. | `prazo_sobre_ciclo`, `cronograma_de_parcelas` |
| `vendedor_id` | código | Não se sabe; a precisão do vendedor não é calculada. | O vendedor que fez o pedido (o mesmo código de vendedor_que_trouxe). | chave, `precisao_do_vendedor` |
| `endereco_entrega_ref` | código (código calculado) | Não informado. | Código do endereço de entrega deste pedido, calculado como o das compras. | `endereco_de_entrega_novo` |
| `registro_robbin_consultado` | sim ou não | não pode | Verdadeiro: o registro de créditos da Robbin foi consultado, e o que veio está nas tabelas da Robbin, mesmo que seja nada. Falso: não se sabe se o lojista tem créditos (D15). | `novo_na_robbin`, `atraso_em_aberto_com_a_robbin`, `historico_com_a_robbin`, `saldo_devedor`, `limite_disponivel`, `crescimento_apos_credito` |

### `pedido_produtos`

Cada linha: um produto (ou categoria) do pedido de crédito.

| Coluna | Tipo | Se vazio | Significado | Usado por |
|---|---|---|---|---|
| `pedido_id` | código | não pode | O pedido. | chave; liga a `pedidos` |
| `categoria` | lista `categoria_de_produto` (da conversa; pergunta: "Que produtos o cliente vai comprar com o crédito?") | não pode | A categoria do produto pedido. | `mix_do_pedido`, `mix_novo`, `valor_maximo` |
| `valor` | reais (da conversa; pergunta: "Quanto, em reais, de cada um desses produtos?") | não pode | Valor do produto no pedido. | `mix_do_pedido`, `mix_novo`, `valor_maximo` |

### `conversas`

Cada linha: a conversa do vendedor sobre um pedido, com as mensagens em ordem.

| Coluna | Tipo | Se vazio | Significado | Usado por |
|---|---|---|---|---|
| `pedido_id` | código | não pode | O pedido. | chave; liga a `pedidos` |
| `texto` | texto | não pode | As mensagens do vendedor, como foram escritas, em ordem. | `contradicao_com_a_base` |

### `declaracoes`

Cada linha: um pedido anterior de um vendedor em que ele declarou algo sobre o cliente.

| Coluna | Tipo | Se vazio | Significado | Usado por |
|---|---|---|---|---|
| `vendedor_id` | código | não pode | O vendedor. | chave, `precisao_do_vendedor` |
| `data` | data | não pode | Data do pedido anterior. | `precisao_do_vendedor` |
| `desmentida` | sim ou não | não pode | Se a base desmentiu algo que ele declarou naquele pedido. | `precisao_do_vendedor` |

## Dados que só existem com autorização do lojista

### `autorizados_recebiveis`

Cada linha: um mês da agenda de recebíveis de cartão do lojista, ligado a um pedido.
Fica em arquivo separado na base.

| Coluna | Tipo | Se vazio | Significado | Usado por |
|---|---|---|---|---|
| `pedido_id` | código | não pode | O pedido. | chave; liga a `pedidos` |
| `mes` | mês | não pode | O mês das vendas (quando a agenda não traz a data da venda, a data mais próxima dela). | `venda_cartao_sobre_compras_totais` |
| `valor` | reais | não pode | Total de vendas no cartão no mês. | `venda_cartao_sobre_compras_totais` |

### `autorizados_scr`

Cada linha: a dívida da empresa no sistema financeiro, na data de um pedido.
Fica em arquivo separado na base.

| Coluna | Tipo | Se vazio | Significado | Usado por |
|---|---|---|---|---|
| `pedido_id` | código | não pode | O pedido. | chave; liga a `pedidos` |
| `divida_total` | reais | não pode | Dívida total da empresa no sistema financeiro. | `divida_no_sistema_financeiro` |
| `divida_vencida_30` | reais | não pode | Parte da dívida vencida há 30 dias ou mais. | `divida_no_sistema_financeiro` |

### `autorizados_open_finance`

Cada linha: o saldo de um dia da conta da empresa, ligado a um pedido.
Fica em arquivo separado na base.

| Coluna | Tipo | Se vazio | Significado | Usado por |
|---|---|---|---|---|
| `pedido_id` | código | não pode | O pedido. | chave; liga a `pedidos` |
| `data` | data | não pode | O dia. | `folga_de_caixa` |
| `saldo` | reais | não pode | Saldo da conta no fim do dia. | `folga_de_caixa` |

### `autorizados_notas_fiscais`

Cada linha: um item de uma nota fiscal de entrada do lojista, de qualquer fornecedor, ligado a um pedido.
Fica em arquivo separado na base.

| Coluna | Tipo | Se vazio | Significado | Usado por |
|---|---|---|---|---|
| `pedido_id` | código | não pode | O pedido. | chave; liga a `pedidos` |
| `data` | data | não pode | Data da nota. | `dependencia`, `venda_cartao_sobre_compras_totais`, `divida_no_sistema_financeiro` |
| `categoria` | lista `categoria_de_produto` | não pode | A categoria do produto. Produtos fora das oito categorias ficam fora desta tabela. | `dependencia`, `venda_cartao_sobre_compras_totais`, `divida_no_sistema_financeiro` |
| `valor` | reais | não pode | Valor do item. | `dependencia`, `venda_cartao_sobre_compras_totais`, `divida_no_sistema_financeiro` |

## Avaliação

### `pares_gemeos`

Cada linha: um lojista que faz parte de um par gêmeo.
Fica em arquivo separado na base.

| Coluna | Tipo | Se vazio | Significado | Usado por |
|---|---|---|---|---|
| `par_id` | código | não pode | Identifica o par; os dois lojistas do par têm o mesmo código. | chave, `pares_gemeos_iguais` |
| `lojista_id` | código | não pode | O lojista. | chave; liga a `lojistas` |

## Listas fechadas

### `tipo_de_lojista`

| Código | Significado |
|---|---|
| `servico_de_pneus` | Serviço de pneus: borracharia e reformadora de pneus. |
| `revenda_de_pneus_e_rodas` | Revenda de pneus e rodas. |
| `autopecas` | Autopeças; inclui loja de peças de moto. |
| `oficina_e_centro_automotivo` | Oficina mecânica e centro automotivo; inclui oficina de motos. |

### `categoria_de_produto`

| Código | Significado |
|---|---|
| `pneus_de_passeio_e_camionete` | Pneus de passeio e camionete. |
| `pneus_de_moto` | Pneus de moto. |
| `pneus_de_carga` | Pneus de carga (caminhão e ônibus). |
| `pneus_agricolas_e_fora_de_estrada` | Pneus agrícolas e fora de estrada. |
| `camaras_protetores_e_acessorios` | Câmaras, protetores e acessórios de pneu. |
| `rodas` | Rodas. |
| `reposicao_rapida` | Peças e itens de reposição rápida: filtros, pastilhas, óleo e lubrificantes, palhetas, lâmpadas, baterias. |
| `reposicao_lenta` | Peças de reposição lenta: suspensão, direção, motor, transmissão, elétrica. |

### `situacao_cadastral`

| Código | Significado |
|---|---|
| `ativa` | CNPJ ativo. |
| `baixada` | CNPJ baixado. |
| `inapta` | CNPJ inapto. |
| `suspensa` | CNPJ suspenso. |

### `regime_tributario`

| Código | Significado |
|---|---|
| `mei` | Microempreendedor individual. |
| `simples_nacional` | Simples Nacional, fora o MEI. |
| `outro` | Lucro presumido, lucro real ou outro. |

### `campo_alterado`

| Código | Significado |
|---|---|
| `razao_social` | Razão social. |
| `endereco` | Endereço da empresa. |
| `atividade` | Atividade econômica (CNAE). |
| `capital_social` | Capital social. |
| `outro` | Qualquer outro campo do cadastro. |

### `tipo_de_devolucao`

| Código | Significado |
|---|---|
| `devolucao` | Mercadoria entregue e devolvida sem defeito alegado, com o valor estornado. |
| `garantia_de_produto` | Troca ou estorno por defeito alegado, depois da entrega. |
| `cancelamento_parcial` | Parte da compra desfeita antes da entrega. |

### `consulente`

| Código | Significado |
|---|---|
| `robbin` | A própria Robbin. |
| `outro_credor` | Qualquer outro credor. |

### `origem_da_renegociacao`

| Código | Significado |
|---|---|
| `distribuidora` | Com a distribuidora. |
| `robbin` | Com a Robbin. |

### `fonte_da_dependencia`

| Código | Significado |
|---|---|
| `estimada` | Estimada a partir de outra informação da base. |
| `declarada` | Declarada pelo vendedor ou pelo lojista. |

## O que as métricas usam e não vem da base

| Prefixo | De onde vem |
|---|---|
| `saidas` | O próprio programa: a saída gravada de cada análise (saidas/<lojista>/<execução>.json). |
| `telemetria` | O próprio programa: o registro de cada chamada de IA (saidas/telemetria.jsonl). |
| `entrada` | O próprio programa: o que a camada de entrada leu na conversa e o que ela marcou como contradição com a base. |
| `semantica` | A própria camada semântica: os critérios e as métricas. |
| `series_publicas` | Séries públicas e reais, buscadas pelo programa na fase 5 (D16q): vendas do varejo de veículos, motos, partes e peças (IBGE, Pesquisa Mensal de Comércio, tabela 8883 do SIDRA); Selic meta (Banco Central, série 432 do SGS); inadimplência da carteira de crédito das pessoas jurídicas (Banco Central, série 21083 do SGS). |
| `desfecho` | Só em produção: o que aconteceu depois de cada crédito (pagamentos, novas compras, perda, receita, revisões do analista). Nunca vem na base (D9, D24). |

## Datas dos pedidos

Primeiro mês possível: junho de 2012. As séries mensais são lidas no mês que fica 3 meses antes do pedido e comparadas com 12 meses antes desse. A série de inadimplência das empresas começa em março de 2011, então o primeiro mês de pedido possível é junho de 2012. O último é o mês atual, desde que o mês 3 meses antes já esteja publicado.

Conferido em 07/12/2026.
