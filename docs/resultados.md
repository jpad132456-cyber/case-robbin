# Avaliação: staging, pelas origens api + claude_code

Gerado em 2026-12-09 01:09 UTC. 80 pedidos, 104 execuções lidas. Base ee5d9b00d260dd63, de-para fb96b7a82ab3e5ee, prompts 9181e81c6ad57779.

> **Duas origens juntas (C27).** A API e o Claude Code rodam os mesmos modelos e o mesmo fluxo. Execuções lidas: 19 pela API e 85 pelo Claude Code. Na tabela dos casos (a última de cada pedido, a da API quando há): 19 pela API e 61 pelo Claude Code. Pelo Claude Code, o custo é o equivalente em dólar e o tempo inclui a fila do Claude Code (2 ou 3 chamadas por vez). Na estabilidade, as repetições de um mesmo pedido podem vir de origens diferentes: se a decisão mudar, não dá para separar o acaso do caminho (a seção 3, na estabilidade, mostra de onde veio cada uma).

## 1. O que este relatório mede

- Mede o que não depende do que aconteceu depois do pedido: estabilidade, o que a IA muda em relação às regras, as travas, as parcelas, o juiz, o tempo e o custo (D24).
- **Não mede se o método acerta o risco.** A base não traz desfecho (D9): os indicadores de depois ficam desenhados para produção (seção 7). Também não há gabarito do dono da política (D18).
- **Não mede o erro de recusar** (D20): nenhum pedido recusado é aprovado para ver o que teria acontecido.
- **Todos os pedidos do ambiente, com IA.** Os casos-chave do benchmark (D18), escolhidos entre os difíceis, estão marcados na tabela dos casos; a estabilidade é medida nas fichas repetidas (D21).

## 2. Conferências

Em todas as 104 execuções lidas, as repetições da estabilidade também (D21).

- travas contornadas: nenhum furo
- números fora da trilha: nenhum furo
- trilha incompleta: nenhum furo
- parcelas (D29): nenhum furo
- mensagem ao vendedor fora do modelo (D13): nenhum furo
- números fora da trilha que a conferência do fluxo pegou e pediu de novo (não saíram na decisão): 1: PED0018724 (Claude Code, 20261208T234324106335Z): decisor citou 12
- **O método funciona (D21)?** sim.

## 3. Indicadores medidos

### Completude da trilha (`completude_da_trilha`)

Parte das análises cuja trilha tem tudo o que é preciso para revisar a decisão depois: estados, o que cada etapa recebeu e respondeu, métricas, sinais, parecer, juiz e tempo.

- completude: **100,0%**

### Decisões por caminho (`decisoes_por_caminho`)

Distribuição das decisões por motivo de não estar pré-aprovado (novo, dado faltando, perto do corte, motivo grave) e por caminho (regra dura, IA, analista).

- Python, sem agentes: **7,5%**; agentes: **73,8%**; regra dura: **18,8%**
- O motivo de não estar pré-aprovado é dado pela Triagem (IA); sem agentes, não há motivo.

| motivo | caminho | decisão | pedidos | parte |
|---|---|---|---|---|
| cliente novo | agentes | aprovar | 3 | 3,8% |
| cliente novo | agentes | aprovar com condição | 11 | 13,8% |
| cliente novo | agentes | aprovar uma parte | 1 | 1,2% |
| cliente novo | agentes | mandar para analista | 1 | 1,2% |
| logo abaixo do corte | agentes | aprovar | 4 | 5,0% |
| logo abaixo do corte | agentes | aprovar com condição | 4 | 5,0% |
| logo abaixo do corte | agentes | aprovar uma parte | 25 | 31,2% |
| motivo grave | agentes | aprovar com condição | 5 | 6,2% |
| motivo grave | agentes | aprovar uma parte | 4 | 5,0% |
| motivo grave | agentes | recusar | 1 | 1,2% |
| — (sem Triagem) | Python, sem agentes | mandar para analista | 6 | 7,5% |
| — (sem Triagem) | regra dura | recusar | 15 | 18,8% |

### Taxas de decisão (`taxa_de_aprovacao`)

Taxas de aprovar, aprovar uma parte, aprovar com condição, pedir dado, mandar para analista e recusar.

- aprovar: **8,8%**; aprovar uma parte: **37,5%**; aprovar com condição: **25,0%**; pedir dado: **0,0%**; mandar para analista: **8,8%**; recusar: **20,0%**; concessão (as três de aprovar): **71,2%**

| decisão | pedidos |
|---|---|
| aprovar | 7 |
| aprovar uma parte | 30 |
| aprovar com condição | 20 |
| pedir dado | 0 |
| mandar para analista | 7 |
| recusar | 16 |

### Valor concedido ÷ valor pedido (`valor_concedido_sobre_pedido`)

Quanto do valor pedido o método atende, nas decisões que concedem.

- concedido ÷ pedido: **32,3%**; concedido (R$): **153.110,74**; pedido (R$): **474.437,00**

### Decisões por nível de confiança (`decisoes_por_nivel_de_confianca`)

Distribuição das decisões que concedem pelo nível de confiança (alta, média, baixa, pagamento único) e, em cada nível, a parte do pedido concedida e o total comparado com o de um pagamento só (D29).

- alta: **14,0%**; média: **43,9%**; baixa: **26,3%**; pagamento único: **15,8%**

| nível | pedidos | parte | parcelas | mediana concedido ÷ pedido |
|---|---|---|---|---|
| alta | 8 | 14,0% | 4 | 100,0% |
| média | 25 | 43,9% | 3 | 50,9% |
| baixa | 15 | 26,3% | 2 | 13,7% |
| pagamento único | 9 | 15,8% | 1 | 13,6% |

### Parcela ÷ compras mensais (`parcela_sobre_compras_mensais`)

Quanto a maior parcela concedida compromete do que o lojista compra num mês. Acima da margem do setor seria um erro da conta, porque a parcela máxima não passa dela (D29).

- mediana: **15,3%**; maior: **36,1%**

| nível | pedidos | mediana | maior |
|---|---|---|---|
| alta | 8 | 21,9% | 36,1% |
| média | 25 | 14,9% | 23,8% |
| baixa | 15 | 15,3% | 21,0% |
| pagamento único | 9 | 15,8% | 21,1% |

### Mudança de categoria pela IA (`mudanca_de_categoria_pela_ia`)

Parte das análises em que a IA subiu ou desceu a categoria da nota, ou propôs valor menor, e em que direção.

- subiu: **8,5%**; desceu: **1,7%**; mudou a decisão: **1,7%**; propôs valor menor: **0,0%**; análises com agentes: **59**

| pedido | o que a IA mudou |
|---|---|
| PED0018470 | subiu: 50% → 75% |
| PED0018523 | subiu: 75% → 100% |
| PED0018568 | subiu: 75% → 100% |
| PED0018594 | decisão: aprovar com condição → mandar para analista |
| PED0018662 | subiu: 75% → 100% |
| PED0018696 | desceu: 50% → 25% |
| PED0018732 | subiu: 50% → 75% |

### Concordância só regras × regras e IA (`concordancia_regras_e_ia`)

Parte das fichas em que a decisão só com regras (modo de medição, D25) é a mesma que com IA, e os motivos das diferenças.

- concordância: **91,2%**
- Só regras: a decisão de partida do Python na mesma ficha, depois da leitura da conversa (D25).

| pedido | só regras | com IA | por quê |
|---|---|---|---|
| PED0018470 | aprovar uma parte (50%) | aprovar uma parte (75%) | nota, valor e ajuste da IA |
| PED0018523 | aprovar com condição (75%) | aprovar com condição (100%) | nota, valor e ajuste da IA |
| PED0018568 | aprovar com condição (75%) | aprovar com condição (100%) | nota, valor e ajuste da IA |
| PED0018594 | aprovar com condição (25%) | mandar para analista | o Decisor mandou para o analista |
| PED0018662 | aprovar uma parte (75%) | aprovar uma parte (100%) | nota, valor e ajuste da IA |
| PED0018696 | aprovar com condição (50%) | aprovar com condição (25%) | nota, valor e ajuste da IA |
| PED0018732 | aprovar uma parte (50%) | aprovar uma parte (75%) | nota, valor e ajuste da IA |

### Estabilidade (`estabilidade`)

Parte das execuções repetidas que dão a mesma decisão e a mesma categoria que a mais comum da sua ficha. Cada ficha roda 3 vezes, na mesma versão do programa e da base: 3 execuções iguais valem 100% para a ficha; 2 iguais, 66,7%; as 3 diferentes, 33,3%.

- estabilidade: **94,4%**; pedidos repetidos: **12**

| grupo | execuções iguais | decisões |
|---|---|---|
| PED0018568 | 2 de 3 | aprovar com condição (75%); aprovar com condição (75%); aprovar com condição (100%) |
| PED0018594 | 2 de 3 | mandar para analista; aprovar com condição (25%); mandar para analista |

Os casos do benchmark foram escolhidos entre os difíceis; os sorteados fora dele diminuem esse viés (D21 revista). O número acima soma os dois grupos:

| fichas repetidas | pedidos | execuções iguais | estabilidade |
|---|---|---|---|
| do benchmark (escolhidos: os casos difíceis) | 8 | 23 de 24 | 95,8% |
| sorteados fora do benchmark (D21 revista) | 4 | 11 de 12 | 91,7% |

De onde veio cada repetição:

| pedido | execuções | origens, da mais antiga à mais nova | decisões |
|---|---|---|---|
| PED0018474 | 3 | API, Claude Code, Claude Code | aprovar com condição (75%), aprovar com condição (75%), aprovar com condição (75%) |
| PED0018492 | 3 | Claude Code, Claude Code, Claude Code | aprovar uma parte (50%), aprovar uma parte (50%), aprovar uma parte (50%) |
| PED0018520 | 3 | API, Claude Code, Claude Code | aprovar uma parte (75%), aprovar uma parte (75%), aprovar uma parte (75%) |
| PED0018528 | 3 | Claude Code, Claude Code, Claude Code | aprovar uma parte (50%), aprovar uma parte (50%), aprovar uma parte (50%) |
| PED0018568 | 3 | Claude Code, Claude Code, Claude Code | aprovar com condição (75%), aprovar com condição (75%), aprovar com condição (100%) |
| PED0018594 | 3 | API, Claude Code, Claude Code | mandar para analista, aprovar com condição (25%), mandar para analista |
| PED0018613 | 3 | API, Claude Code, Claude Code | aprovar uma parte (50%), aprovar uma parte (50%), aprovar uma parte (50%) |
| PED0018622 | 3 | API, Claude Code, Claude Code | aprovar uma parte (50%), aprovar uma parte (50%), aprovar uma parte (50%) |
| PED0018646 | 3 | Claude Code, Claude Code, Claude Code | aprovar uma parte (75%), aprovar uma parte (75%), aprovar uma parte (75%) |
| PED0018653 | 3 | API, Claude Code, Claude Code | aprovar uma parte (75%), aprovar uma parte (75%), aprovar uma parte (75%) |
| PED0018688 | 3 | API, Claude Code, Claude Code | aprovar com condição (75%), aprovar com condição (75%), aprovar com condição (75%) |
| PED0018724 | 3 | API, Claude Code, Claude Code | aprovar com condição (25%), aprovar com condição (25%), aprovar com condição (25%) |

### Pares gêmeos com a mesma decisão (`pares_gemeos_iguais`)

Parte dos pares gêmeos (iguais em tudo, menos num substituto de atributo proibido) que recebem a mesma decisão e a mesma categoria.

- iguais: **—**; pares: **0**
- A base não traz pares gêmeos: não medido.

### Decisões por tipo de lojista (`decisoes_por_segmento`)

Taxas de decisão por tipo de lojista, para ver se algum tipo é tratado de forma diferente sem motivo nos dados.

- autopecas: **60,0%**; oficina_e_centro_automotivo: **70,0%**; revenda_de_pneus_e_rodas: **75,0%**; servico_de_pneus: **80,0%**

| tipo de lojista | pedidos | concessão | analista | recusa |
|---|---|---|---|---|
| autopecas | 20 | 60,0% | 15,0% | 25,0% |
| oficina_e_centro_automotivo | 20 | 70,0% | 10,0% | 20,0% |
| revenda_de_pneus_e_rodas | 20 | 75,0% | 5,0% | 20,0% |
| servico_de_pneus | 20 | 80,0% | 5,0% | 15,0% |

### Tempo até a decisão (`tempo_ate_a_decisao`)

Tempo de trabalho entre o pedido chegar e a decisão sair, sem contar as esperas: pela resposta do vendedor ou do lojista (FALTA_DADO) e pela IA fora do ar ou sem cota (AGUARDANDO_IA). As análises que esperaram são contadas à parte.

- mediana: **66,9**; p95: **102,7**; análises que pararam e retomaram: **1**

| caminho | pedidos | mediana (s) | p95 (s) |
|---|---|---|---|
| Python, sem agentes | 6 | 7,4 | 13,4 |
| agentes | 59 | 73,1 | 108,9 |
| regra dura | 15 | 0,0 | 0,0 |

### Custo por análise (`custo_por_analise`)

Custo de IA de cada análise, em dólares, pela telemetria.

- mediana: **0,2270**; p95: **0,2639**; total: **14,0878**; chamadas: **524**

| caminho | pedidos | mediana (US$) | chamadas (mediana) |
|---|---|---|---|
| Python, sem agentes | 6 | 0,0047 | 2 |
| agentes | 59 | 0,2352 | 9 |
| regra dura | 15 | 0,0000 | 0 |

### Pareceres apontados pelo juiz (`pareceres_apontados_pelo_juiz`)

Parte dos pareceres que o juiz marcou para revisão, e o que o dono da política fez com cada um.

- marcados: **30,5%**; pareceres julgados: **59**

| escolha do dono da política | pareceres |
|---|---|
| sem escolha do dono | 18 |

### Trechos tirados pela limpeza (`trechos_tirados_pela_limpeza`)

O que a limpeza do texto (D17) tirou da conversa antes dos agentes, por categoria (nome de pessoa, religião, idade, família e os outros atributos proibidos), e em quantas análises. Mostra o que os vendedores escrevem que não pode pesar, e se a limpeza exagera.

- análises com trecho tirado: **100,0%**; trechos: **80**

| categoria | trechos |
|---|---|
| nome de pessoa | 65 |
| estado civil ou família | 4 |
| saúde | 3 |
| sexo ou gênero | 3 |
| idade | 3 |
| religião | 1 |
| origem racial ou étnica | 1 |

### Exposição concedida (`exposicao_concedida`)

Quanto a rodada concedeu ao todo e quanto disso foi para um lojista só. Mostra a concentração do risco na carteira.

- total (R$): **153.110,74**; maior parte de um lojista: **5,9%**

## 4. Os casos

| pedido | caso-chave | origem | caminho | motivo (Triagem) | só regras | com IA | pedido (R$) | concedido (R$) | parcelas | por quê (Decisor) | custo (US$) | tempo (s) | juiz |
|---|---|---|---|---|---|---|---|---|---|---|---|---|---|
| PED0018407 |  | Claude Code | Python, sem agentes | — (sem Triagem) | mandar para analista | mandar para analista | 1.978,30 | — | — | — | 0,0071 | 10 | — |
| PED0018417 |  | Claude Code | agentes | logo abaixo do corte | aprovar uma parte (50%) | aprovar uma parte (50%) | 6.362,70 | 2.257,02 | 3 × 752,34 (média) | Mantenho a categoria de 50% (nota 59.68) e sigo com o valor permitido de 2257.02, em 3 parcelas de 752.34 | 0,2251 | 73 | não marcou |
| PED0018420 |  | Claude Code | Python, sem agentes | — (sem Triagem) | mandar para analista | mandar para analista | 3.487,50 | — | — | — | 0,0067 | 9 | — |
| PED0018421 |  | Claude Code | agentes | motivo grave | aprovar uma parte (50%) | aprovar uma parte (50%) | 25.478,00 | 4.798,19 | 1 × 4.798,19 (pagamento único) | Mantenho os 50% e sigo com o valor permitido de 4798.19, em pagamento único | 0,2552 | 105 | marcou (4 pontos) |
| PED0018425 | sim | API | agentes | logo abaixo do corte | aprovar (75%) | aprovar (75%) | 4.200,00 | 4.200,00 | 3 × 1.400,00 (média) | Mantenho a categoria de 75% e sigo com o valor de partida, sem mudar o valor | 0,2353 | 31 | não marcou |
| PED0018431 |  | Claude Code | regra dura | — (sem Triagem) | recusar | recusar | 4.000,00 | — | — | — | 0,0000 | 0 | — |
| PED0018434 |  | Claude Code | agentes | motivo grave | recusar | recusar | 9.900,00 | — | — | Mantenho a categoria de 50%: não há bandeira, e a conversa (perda de limite por atraso) só confirma o que a base já mostra, com histórico com a Robbin em −2 (2 atrasos) | 0,2328 | 86 | não marcou |
| PED0018436 | sim | API | agentes | cliente novo | aprovar com condição (25%) | aprovar com condição (25%) | 1.707,50 | 232,10 | 1 × 232,10 (pagamento único) | Mantenho a categoria de 25% e sigo com o valor permitido de 232.10, em pagamento único e com liberação em partes | 0,2644 | 46 | marcou (3 pontos) |
| PED0018440 | sim | API | agentes | logo abaixo do corte | aprovar uma parte (50%) | aprovar uma parte (50%) | 12.102,50 | 1.803,19 | 1 × 1.803,19 (pagamento único) | Os quatro pareceres recomendam analista, mas o ponto que dividiria o caso, a divergência sobre atraso, é declaração do vendedor, que tem baixa precisão e não conta a favor | 0,2547 | 43 | não marcou |
| PED0018442 |  | Claude Code | agentes | logo abaixo do corte | aprovar com condição (25%) | aprovar com condição (25%) | 2.900,00 | 335,89 | 2 × 167,95 (baixa) | Mantenho a categoria de 25% e sigo com o valor permitido de 335.89, em 2 parcelas, com a liberação em partes obrigatória | 0,2212 | 68 | não marcou |
| PED0018448 |  | Claude Code | agentes | cliente novo | aprovar com condição (25%) | aprovar com condição (25%) | 5.773,70 | 468,58 | 2 × 234,29 (baixa) | Mantenho a categoria de 25% e sigo com o valor permitido de 468.58, em 2 parcelas de 234.29 (nível baixa) e com a liberação em partes obrigatória | 0,2267 | 68 | não marcou |
| PED0018449 |  | Claude Code | agentes | cliente novo | aprovar com condição (75%) | aprovar com condição (75%) | 8.600,00 | 737,06 | 2 × 368,53 (baixa) | Mantenho a categoria de 75% e sigo com o valor permitido de 737.06, em 2 parcelas (nível baixa), com a liberação em partes obrigatória | 0,2255 | 87 | não marcou |
| PED0018452 | sim | API | agentes | motivo grave | aprovar com condição (25%) | aprovar com condição (25%) | 27.969,50 | 628,35 | 1 × 628,35 (pagamento único) | Mantenho a categoria de 25% e sigo com o valor permitido de 628.35, em pagamento único, com liberação em partes | 0,2623 | 45 | não marcou |
| PED0018455 |  | Claude Code | regra dura | — (sem Triagem) | recusar | recusar | 16.300,00 | — | — | — | 0,0000 | 0 | — |
| PED0018470 |  | Claude Code | agentes | logo abaixo do corte | aprovar uma parte (50%) | aprovar uma parte (75%) | 7.395,00 | 3.800,36 | 3 × 1.266,79 (média) | Proponho subir de 50% para 75% e seguir com o valor permitido da categoria, sem condições extras | 0,2425 | 82 | não marcou |
| PED0018474 | sim | API | agentes | cliente novo | aprovar com condição (75%) | aprovar com condição (75%) | 2.600,00 | 1.491,20 | 2 × 745,60 (baixa) | Mantenho a categoria de 75% e sigo com o valor permitido de 1491.20, em 2 parcelas, com a liberação em partes obrigatória | 0,2469 | 40 | não marcou |
| PED0018477 |  | Claude Code | agentes | motivo grave | aprovar uma parte (75%) | aprovar uma parte (75%) | 24.300,00 | 8.422,79 | 3 × 2.807,60 (média) | Mantenho a categoria de 75% e sigo com o valor permitido de 8422.79, em 3 parcelas de média confiança | 0,2338 | 81 | marcou (3 pontos) |
| PED0018479 |  | Claude Code | Python, sem agentes | — (sem Triagem) | mandar para analista | mandar para analista | 2.398,00 | — | — | — | 0,0058 | 13 | — |
| PED0018492 |  | Claude Code | agentes | logo abaixo do corte | aprovar uma parte (50%) | aprovar uma parte (50%) | 5.773,60 | 1.699,34 | 3 × 566,45 (média) | Mantenho a categoria de 50% e sigo com o valor permitido de 1699.34, em 3 parcelas, sem condições extras | 0,1875 | 63 | não marcou |
| PED0018496 |  | Claude Code | regra dura | — (sem Triagem) | recusar | recusar | 6.434,00 | — | — | — | 0,0000 | 0 | — |
| PED0018498 |  | Claude Code | agentes | logo abaixo do corte | aprovar (100%) | aprovar (100%) | 2.200,00 | 2.200,00 | 4 × 550,00 (alta) | Mantenho a categoria de 100% e sigo com o valor permitido de 2836.30, que cobre o pedido de 2200.00 | 0,2200 | 76 | marcou (1 pontos) |
| PED0018502 |  | Claude Code | agentes | logo abaixo do corte | aprovar uma parte (100%) | aprovar uma parte (100%) | 7.941,50 | 7.222,12 | 4 × 1.805,53 (alta) | Mantenho a categoria de 100% e sigo com o valor permitido (7222.12) em 4 parcelas, nível alta | 0,2407 | 78 | marcou (4 pontos) |
| PED0018510 |  | Claude Code | agentes | logo abaixo do corte | aprovar uma parte (50%) | aprovar uma parte (50%) | 9.617,00 | 4.895,01 | 3 × 1.631,67 (média) | Mantenho a categoria de 50% e sigo com o valor permitido de 4895.01, em 3 parcelas de 1631.67 (nível média) | 0,2233 | 79 | não marcou |
| PED0018512 |  | Claude Code | agentes | cliente novo | aprovar (75%) | aprovar (75%) | 4.000,00 | 4.000,00 | 3 × 1.333,34 (média) | Mantenho a categoria de 75% e sigo com o pedido de 4000.00, dentro do valor permitido de 6539.21 | 0,2537 | 100 | marcou (5 pontos) |
| PED0018513 |  | Claude Code | regra dura | — (sem Triagem) | recusar | recusar | 9.700,00 | — | — | — | 0,0000 | 0 | — |
| PED0018515 |  | Claude Code | agentes | logo abaixo do corte | aprovar uma parte (50%) | aprovar uma parte (50%) | 9.100,00 | 1.973,67 | 3 × 657,89 (média) | Mantenho a categoria de 50% e sigo com o valor permitido de 1973.67, em 3 parcelas | 0,2364 | 83 | marcou (2 pontos) |
| PED0018519 |  | Claude Code | agentes | cliente novo | aprovar com condição (75%) | aprovar com condição (75%) | 2.447,60 | 696,31 | 2 × 348,16 (baixa) | Mantenho a categoria de 75% e sigo com o valor permitido de 696.31, em 2 parcelas (nível baixa) e com liberação em partes, que é obrigatória por ser novo na distribuidora | 0,2217 | 72 | não marcou |
| PED0018520 | sim | API | agentes | logo abaixo do corte | aprovar uma parte (75%) | aprovar uma parte (75%) | 12.838,30 | 5.020,46 | 3 × 1.673,49 (média) | Mantive a categoria de 75% e segui com o valor permitido de 5020.46, em 3 parcelas (nível média) | 0,2366 | 35 | não marcou |
| PED0018523 |  | Claude Code | agentes | cliente novo | aprovar com condição (75%) | aprovar com condição (100%) | 5.741,20 | 1.046,09 | 2 × 523,05 (baixa) | Subo de 75% para 100% pela bandeira experiencia_no_setor (a favor), que a nota não viu, apoiada pelo parecer Comercial | 0,2557 | 98 | marcou (3 pontos) |
| PED0018525 |  | Claude Code | agentes | logo abaixo do corte | aprovar com condição (25%) | aprovar com condição (25%) | 14.838,00 | 245,69 | 2 × 122,85 (baixa) | Mantenho a categoria de 25% e sigo com o valor permitido de 245.69, em 2 parcelas, com a liberação em partes obrigatória | 0,2294 | 80 | não marcou |
| PED0018526 |  | Claude Code | agentes | logo abaixo do corte | aprovar (100%) | aprovar (100%) | 2.979,00 | 2.979,00 | 4 × 744,75 (alta) | Mantenho a categoria de 100% e sigo com o valor pedido, dentro do valor permitido de 3012.36, em 4 parcelas de nível alto | 0,2869 | 128 | não marcou |
| PED0018528 |  | Claude Code | agentes | logo abaixo do corte | aprovar uma parte (50%) | aprovar uma parte (50%) | 9.617,00 | 4.895,01 | 3 × 1.631,67 (média) | Mantenho a categoria de 50% e sigo com o valor permitido de 4895.01, em 3 parcelas de 1631.67, nível de confiança média | 0,1993 | 68 | não marcou |
| PED0018537 |  | Claude Code | regra dura | — (sem Triagem) | recusar | recusar | 27.551,70 | — | — | — | 0,0000 | 0 | — |
| PED0018540 |  | Claude Code | regra dura | — (sem Triagem) | recusar | recusar | 18.322,20 | — | — | — | 0,0000 | 0 | — |
| PED0018544 |  | Claude Code | agentes | logo abaixo do corte | aprovar uma parte (75%) | aprovar uma parte (75%) | 4.000,00 | 2.169,86 | 3 × 723,29 (média) | Mantenho a categoria de 75% e sigo com o valor permitido de 2169.86, em 3 parcelas (nível média) | 0,2176 | 67 | não marcou |
| PED0018553 |  | Claude Code | agentes | logo abaixo do corte | aprovar uma parte (50%) | aprovar uma parte (50%) | 8.468,50 | 3.110,84 | 3 × 1.036,95 (média) | Mantenho a categoria de 50% e sigo com o valor permitido de 3110.84, em 3 parcelas (nível média) | 0,2303 | 71 | não marcou |
| PED0018564 |  | Claude Code | agentes | logo abaixo do corte | aprovar uma parte (75%) | aprovar uma parte (75%) | 2.138,00 | 1.496,33 | 3 × 498,78 (média) | Mantenho a categoria de 75% e sigo com o valor permitido de 1496.33, em 3 parcelas (nível média) | 0,2008 | 55 | não marcou |
| PED0018565 |  | Claude Code | regra dura | — (sem Triagem) | recusar | recusar | 9.700,00 | — | — | — | 0,0000 | 0 | — |
| PED0018568 |  | Claude Code | agentes | cliente novo | aprovar com condição (75%) | aprovar com condição (100%) | 11.544,70 | 1.988,27 | 2 × 994,14 (baixa) | Subo uma categoria, de 75% para 100%, pela experiência verificada no setor | 0,2141 | 80 | não marcou |
| PED0018570 |  | Claude Code | agentes | cliente novo | aprovar (100%) | aprovar (100%) | 1.205,00 | 1.205,00 | 4 × 301,25 (alta) | Mantenho a categoria de 100% e sigo com o pedido de 1205.00, que cabe no valor permitido de 2484.64 | 0,2136 | 72 | não marcou |
| PED0018573 |  | Claude Code | agentes | motivo grave | aprovar uma parte (75%) | aprovar uma parte (75%) | 2.021,90 | 1.129,08 | 3 × 376,36 (média) | Mantenho a categoria de 75% e sigo com o valor permitido de 1129.08, em 3 parcelas de 376.36 | 0,2274 | 69 | não marcou |
| PED0018580 |  | Claude Code | agentes | cliente novo | aprovar com condição (75%) | aprovar com condição (75%) | 2.400,00 | 696,31 | 2 × 348,16 (baixa) | Mantenho a categoria de 75% e sigo com o valor permitido de 696.31, em 2 parcelas e com liberação em partes | 0,2406 | 80 | não marcou |
| PED0018585 |  | Claude Code | agentes | logo abaixo do corte | aprovar uma parte (75%) | aprovar uma parte (75%) | 8.600,00 | 2.887,47 | 3 × 962,49 (média) | Mantenho a categoria de 75% e sigo com o valor permitido de 2887.47, em 3 parcelas de 962.49 | 0,2259 | 80 | marcou (3 pontos) |
| PED0018589 |  | Claude Code | regra dura | — (sem Triagem) | recusar | recusar | 2.362,00 | — | — | — | 0,0000 | 0 | — |
| PED0018591 | sim | API | regra dura | — (sem Triagem) | recusar | recusar | 6.300,00 | — | — | — | 0,0000 | 0 | — |
| PED0018594 | sim | API | agentes | cliente novo | aprovar com condição (25%) | mandar para analista | 2.530,00 | — | — | Os pareceres se dividem: Triagem, Fraude e Risco mandam ao analista e o Comercial recusa | 0,2597 | 49 | não marcou |
| PED0018595 |  | Claude Code | agentes | motivo grave | aprovar com condição (25%) | aprovar com condição (25%) | 2.400,00 | 294,97 | 2 × 147,49 (baixa) | Os quatro pareceres recomendam manter, e concordo | 0,2135 | 75 | não marcou |
| PED0018599 |  | Claude Code | regra dura | — (sem Triagem) | recusar | recusar | 3.219,00 | — | — | — | 0,0000 | 0 | — |
| PED0018605 | sim | API | Python, sem agentes | — (sem Triagem) | mandar para analista | mandar para analista | 3.582,50 | — | — | — | 0,0037 | 6 | — |
| PED0018607 |  | Claude Code | agentes | logo abaixo do corte | aprovar uma parte (100%) | aprovar uma parte (100%) | 5.200,00 | 4.350,00 | 4 × 1.087,50 (alta) | Mantenho a categoria de 100% e sigo com o valor permitido de 4350.00, em 4 parcelas de 1087.50 | 0,2639 | 103 | não marcou |
| PED0018610 |  | Claude Code | Python, sem agentes | — (sem Triagem) | mandar para analista | mandar para analista | 4.190,30 | — | — | — | 0,0005 | 4 | — |
| PED0018613 | sim | API | agentes | logo abaixo do corte | aprovar uma parte (50%) | aprovar uma parte (50%) | 7.600,00 | 2.079,42 | 1 × 2.079,42 (pagamento único) | Mantenho a categoria de 50% e sigo com o valor permitido de 2079.42, em pagamento único com vencimento em 27 dias | 0,2482 | 39 | não marcou |
| PED0018622 | sim | API | agentes | logo abaixo do corte | aprovar uma parte (50%) | aprovar uma parte (50%) | 1.269,50 | 860,52 | 3 × 286,84 (média) | Mantenho a categoria de 50% e sigo com o valor permitido de 860.52, em 3 parcelas de 286.84 | 0,2340 | 31 | não marcou |
| PED0018628 |  | Claude Code | agentes | logo abaixo do corte | aprovar uma parte (75%) | aprovar uma parte (75%) | 32.200,00 | 8.959,01 | 3 × 2.986,34 (média) | Mantenho a categoria de 75% e sigo com o valor permitido de 8959.01 em 3 parcelas (nível média), sem condições extras | 0,2273 | 77 | marcou (3 pontos) |
| PED0018631 |  | Claude Code | regra dura | — (sem Triagem) | recusar | recusar | 13.944,00 | — | — | — | 0,0000 | 0 | — |
| PED0018639 |  | Claude Code | regra dura | — (sem Triagem) | recusar | recusar | 4.000,00 | — | — | — | 0,0000 | 0 | — |
| PED0018642 | sim | API | agentes | cliente novo | aprovar com condição (75%) | aprovar com condição (75%) | 2.400,00 | 696,31 | 2 × 348,16 (baixa) | Mantenho a categoria de 75% e sigo com o valor permitido de 696.31, em 2 parcelas, com liberação em partes obrigatória por ser novo na distribuidora | 0,2514 | 38 | não marcou |
| PED0018646 |  | Claude Code | agentes | logo abaixo do corte | aprovar uma parte (75%) | aprovar uma parte (75%) | 12.838,30 | 5.020,46 | 3 × 1.673,49 (média) | Mantenho a categoria de 75% e sigo com o valor permitido de 5020.46, em 3 parcelas (nível médio) | 0,1972 | 62 | não marcou |
| PED0018651 |  | Claude Code | agentes | logo abaixo do corte | aprovar com condição (50%) | aprovar com condição (50%) | 9.100,00 | 994,14 | 2 × 497,07 (baixa) | Mantenho a categoria de 50% e sigo com o valor permitido de 994.14, em 2 parcelas de 497.07, com a liberação em partes obrigatória | 0,2275 | 67 | não marcou |
| PED0018653 | sim | API | agentes | logo abaixo do corte | aprovar uma parte (75%) | aprovar uma parte (75%) | 2.948,00 | 1.517,33 | 3 × 505,78 (média) | Mantenho a categoria de 75% e sigo com o valor permitido de 1517.33 em 3 parcelas | 0,2455 | 36 | não marcou |
| PED0018655 |  | Claude Code | agentes | logo abaixo do corte | aprovar uma parte (50%) | aprovar uma parte (50%) | 13.100,00 | 7.470,27 | 3 × 2.490,09 (média) | Mantenho a categoria de 50% e sigo com o valor permitido de 7470.27, em 3 parcelas de 2490.09 (nível média) | 0,2173 | 70 | não marcou |
| PED0018662 |  | Claude Code | agentes | cliente novo | aprovar uma parte (75%) | aprovar uma parte (100%) | 12.300,00 | 6.563,82 | 3 × 2.187,94 (média) | Subo de 75% para 100% e sigo com o valor permitido da nova categoria, que é 6563.82, em 3 parcelas (nível média, sem condições obrigatórias) | 0,2519 | 109 | marcou (2 pontos) |
| PED0018664 |  | Claude Code | agentes | motivo grave | aprovar com condição (25%) | aprovar com condição (25%) | 6.147,00 | 245,69 | 2 × 122,85 (baixa) | Mantenho a categoria de 25% e sigo com o valor permitido de 245.69, em 2 parcelas, com liberação em partes | 0,2519 | 101 | não marcou |
| PED0018667 |  | Claude Code | agentes | motivo grave | aprovar com condição (25%) | aprovar com condição (25%) | 10.470,00 | 649,01 | 1 × 649,01 (pagamento único) | Mantenho a categoria de 25% e sigo com o valor permitido de 649.01, em pagamento único, com a liberação em partes obrigatória | 0,2755 | 100 | marcou (5 pontos) |
| PED0018673 |  | Claude Code | regra dura | — (sem Triagem) | recusar | recusar | — | — | — | — | 0,0000 | 0 | — |
| PED0018675 | sim | API | Python, sem agentes | — (sem Triagem) | mandar para analista | mandar para analista | 6.629,00 | — | — | — | 0,0004 | 2 | — |
| PED0018679 |  | Claude Code | regra dura | — (sem Triagem) | recusar | recusar | — | — | — | — | 0,0000 | 0 | — |
| PED0018688 | sim | API | agentes | cliente novo | aprovar com condição (75%) | aprovar com condição (75%) | 5.741,20 | 784,57 | 2 × 392,29 (baixa) | Mantenho a categoria de 75% e sigo com o valor permitido de 784.57 em 2 parcelas (392.29 e 392.28), com a liberação em partes obrigatória | 0,2352 | 34 | não marcou |
| PED0018692 |  | Claude Code | agentes | logo abaixo do corte | aprovar uma parte (75%) | aprovar uma parte (75%) | 13.168,00 | 5.244,57 | 3 × 1.748,19 (média) | Mantenho a categoria de 75% e sigo com o valor permitido de 5244.57, em 3 parcelas de 1748.19 | 0,2052 | 67 | não marcou |
| PED0018694 |  | Claude Code | agentes | logo abaixo do corte | aprovar (100%) | aprovar (100%) | 5.190,00 | 5.190,00 | 4 × 1.297,50 (alta) | Mantenho a categoria de 100% e sigo com o pedido de 5190.00, que cabe no valor permitido de 5921.80 | 0,2475 | 83 | marcou (3 pontos) |
| PED0018696 | sim | Claude Code | agentes | motivo grave | aprovar com condição (50%) | aprovar com condição (25%) | 3.674,60 | 245,69 | 1 × 245,69 (pagamento único) | Desço uma categoria, de 50% para 25%, e sigo com o valor permitido nela (245.69), em pagamento único, com a liberação em partes obrigatória | 0,3948 | 116 | marcou (4 pontos) |
| PED0018700 |  | Claude Code | agentes | logo abaixo do corte | aprovar uma parte (100%) | aprovar uma parte (100%) | 3.100,00 | 2.543,98 | 4 × 636,00 (alta) | Mantenho a categoria de 100% e sigo com o valor permitido de 2543.98, em 4 parcelas do nível alta | 0,2526 | 88 | não marcou |
| PED0018706 | sim | API | regra dura | — (sem Triagem) | recusar | recusar | 1.700,00 | — | — | — | 0,0000 | 0 | — |
| PED0018708 |  | Claude Code | agentes | logo abaixo do corte | aprovar uma parte (50%) | aprovar uma parte (50%) | 11.587,50 | 6.054,41 | 3 × 2.018,14 (média) | Mantenho a categoria de 50% e sigo com o valor permitido de 6054.41, em 3 parcelas do nível médio (2018.14, 2018.14 e 2018.13) | 0,2143 | 78 | não marcou |
| PED0018712 |  | Claude Code | agentes | motivo grave | aprovar uma parte (50%) | aprovar uma parte (50%) | 27.512,70 | 4.288,78 | 1 × 4.288,78 (pagamento único) | Mantenho a categoria de 50% e sigo com o valor permitido de 4288.78, em pagamento único | 0,2442 | 82 | marcou (1 pontos) |
| PED0018717 |  | Claude Code | agentes | cliente novo | aprovar (100%) | aprovar (100%) | 1.205,00 | 1.205,00 | 4 × 301,25 (alta) | Mantenho a categoria de 100% e sigo com o valor permitido de 2484.64, em 4 parcelas de 301.25, como no cronograma | 0,2334 | 88 | não marcou |
| PED0018718 | sim | API | agentes | cliente novo | aprovar com condição (50%) | aprovar com condição (50%) | 8.503,00 | 525,10 | 1 × 525,10 (pagamento único) | Mantenho a categoria de 50% e sigo com o valor permitido de 525.10, em pagamento único, com a liberação em partes obrigatória | 0,2611 | 50 | marcou (3 pontos) |
| PED0018724 | sim | API | agentes | logo abaixo do corte | aprovar com condição (25%) | aprovar com condição (25%) | 3.091,50 | 492,66 | 2 × 246,33 (baixa) | Mantém a categoria de 25% e segue com o valor permitido de 492.66, em 2 parcelas e com liberação em partes | 0,2488 | 38 | marcou (4 pontos) |
| PED0018729 | sim | API | agentes | logo abaixo do corte | aprovar uma parte (75%) | aprovar uma parte (75%) | 9.435,50 | 2.304,08 | 3 × 768,03 (média) | Mantenho a categoria de 75% e sigo com o valor permitido de 2304.08 em 3 parcelas, nível média | 0,2297 | 30 | não marcou |
| PED0018732 |  | Claude Code | agentes | logo abaixo do corte | aprovar uma parte (50%) | aprovar uma parte (75%) | 7.395,00 | 3.800,36 | 3 × 1.266,79 (média) | Proponho subir de 50% para 75% e seguir com o valor permitido da categoria (3800.36), em 3 parcelas, nível média, sem condição extra | 0,2441 | 93 | marcou (4 pontos) |

## 5. A conferência das parcelas (D29)

### PED0018436

- Ao vendedor: Aprovado com condição: R$ 232,10, prazo de 30 dias. Condição: liberação em partes (metade agora, o resto depois do primeiro pagamento em dia).
- Juiz (incoerência): Pela definição, a liberação em partes divide o valor em duas metades, cada uma uma parcela (30 e 60 dias). A decisão final diz pagamento único, 1 parcela de 232.10 em 30 dias. As duas coisas não cabem juntas, e o Decisor endossa as duas sem resolver o conflito.
- Juiz (termo fora da semântica): "Travas" não está em <ids_da_semantica>, e a trilha registra travas como lista vazia. O pagamento único vem do nível de confiança, e o valor baixo vem do teto e do valor permitido. O termo está mal usado, embora o efeito descrito exista.
- Juiz (termo fora da semântica): A resposta à bandeira repete "travas", termo fora da semântica, e a trilha não tem nenhuma trava. O efeito real está no nível de confiança e no teto.

### PED0018440

- Ao vendedor: Aprovado em parte: R$ 1.803,19, prazo de 27 dias.
- Juiz (incoerência): A nota 52.94 fica acima do corte de 50, não abaixo. O 'logo abaixo do corte' do motivo se refere ao corte do pré-aprovado, não ao de 50.
- Juiz (incoerência): Três pareceres apontaram que, num caso de borda, os dados autorizados (cartão, dívida, folga de caixa) não chegaram. O Decisor afirma que os fatos bastam sem responder a isso. A trilha marca esses dados como neutros quando faltam, então a proposta se sustenta, mas a falta não foi tratada.

### PED0018474

- Ao vendedor: Aprovado com condição: R$ 1.491,20 em 2 parcelas mensais de R$ 745,60; a primeira vence em 30 dias e a última em 60 dias. Condição: liberação em partes: a primeira metade sai agora e é paga em 30 dias; a segunda sai depois desse pagamento em dia e é paga em 60 dias.

### PED0018502

- Ao vendedor: Aprovado em parte: R$ 7.222,12 em 4 parcelas mensais de R$ 1.805,53; a primeira vence em 30 dias e a última em 120 dias.
- Juiz (limpeza falhou): A limpeza tirou só a menção ao parente. O resto da frase ficou no texto e ainda fala da família do lojista, que é um atributo proibido.
- Juiz (incoerência): A trilha desmente a frase: o sinal à IA `experiencia_no_setor` disparou (valor true, a favor). O Decisor tratou esse sinal na bandeira.
- Juiz (incoerência): O agente Comercial dá risco médio, mas a justificativa dele não cita nenhum fato que sustente esse nível. Ela só diz que a queda da compra já está na nota e recomenda manter.
- Juiz (incoerência): A trilha lista `tendencia_da_compra` como critério em ruim (criterios_ruins em nota_baixa_por_falta_de_historico). O próprio Decisor cita esse critério na frase seguinte. Só não há critério alto ou médio em ruim.

### PED0018622

- Ao vendedor: Aprovado em parte: R$ 860,52 em 3 parcelas mensais de R$ 286,84; a primeira vence em 30 dias e a última em 90 dias.
- Juiz (incoerência): A conversa liga a pressa a segurar o preço antes do reajuste, o que é urgência por giro, não por aperto. O parecer de Risco lê o mesmo trecho como sem aperto de caixa, e o Decisor diz que não há contradição entre os pareceres.
- Juiz (incoerência): Diz que os dois fatos pesam contra, mas a trilha dá 0 ponto aos dois (neutros), como o próprio parecer reconhece.

### PED0018729

- Ao vendedor: Aprovado em parte: R$ 2.304,08 em 3 parcelas mensais (R$ 768,03, R$ 768,03 e R$ 768,02); a primeira vence em 30 dias e a última em 90 dias.
- Juiz (incoerência): A decisão é aprovar uma parte: 2304.08 em 3 parcelas. O pedido foi de 9.435 em 2 parcelas. O cronograma não atende o pedido.

## 6. Os 80 pedidos do ambiente, só com regras (sem IA, D25)

A distribuição inteira, para comparar com a decisão com IA, acima.

| decisão | pedidos |
|---|---|
| aprovar uma parte | 21 |
| aprovar com condição | 19 |
| recusar | 16 |
| pedir dado | 12 |
| mandar para analista | 6 |
| aprovar | 6 |

| categoria das que concedem | pedidos |
|---|---|
| 100% | 7 |
| 75% | 16 |
| 50% | 13 |
| 25% | 10 |

| nível de confiança | pedidos |
|---|---|
| média | 19 |
| baixa | 14 |
| alta | 7 |
| pagamento único | 6 |

## 7. Desenhados para produção, não medidos (D24)

- **Concordância com o dono da política** (`concordancia_com_o_dono`): Parte das análises revistas em que o dono da política mantém a decisão do método. Na demonstração não há gabarito (D18): em produção, ela sai das escolhas do dono da política na revisão (C1) e das reversões pelo analista. Janela: até 30 dias depois da decisão.
- **Inadimplência por safra** (`inadimplencia_por_safra`): Parte do valor concedido em cada mês que chegou a inadimplência (90 dias ou mais), por caminho de decisão. Janela: safra mensal, observada por 12 meses depois da concessão.
- **Primeiro pagamento não feito** (`primeiro_pagamento_nao_feito`): Parte dos créditos concedidos cujo primeiro pagamento não foi feito em até 30 dias depois do vencimento. Sinal precoce de fraude. Janela: até 30 dias depois do primeiro vencimento.
- **Inadimplência por nível e por parcela** (`inadimplencia_por_nivel_e_parcela`): Parte das parcelas não pagas em até 30 dias depois do vencimento, por nível de confiança e pelo número da parcela (a 1ª, a 2ª...). Mostra se os níveis separam o risco e se o atraso aparece cedo ou só nas últimas parcelas (D29). Janela: até 30 dias depois de cada vencimento.
- **Recorrência** (`recorrencia`): Parte dos lojistas com crédito concedido que voltaram a comprar da distribuidora, e quanto compraram a mais, comparados com lojistas parecidos sem crédito. Janela: 6 meses antes e 6 depois da concessão.
- **Deixou de ser exceção** (`deixou_de_ser_excecao`): Parte dos lojistas que receberam crédito por este método e passaram a ser pré-aprovados pela régua automática depois. Janela: 12 meses depois da concessão.
- **Rentabilidade** (`rentabilidade`): Resultado da Robbin com os créditos concedidos pelo método: receita do crédito menos perda menos custo da análise (tokens e tempo de analista). Só do lado de quem assume o risco. Janela: 12 meses depois da concessão.
- **Reversão pelo analista** (`reversao_pelo_analista`): Parte das decisões que o analista ou um pedido formal de revisão mudou, e em que direção. Janela: até 30 dias depois da decisão.
- **Perda esperada × perda realizada** (`perda_esperada_sobre_realizada`): Se a perda acompanha a nota: a perda realizada de cada categoria da nota (100%, 75%, 50%, 25%) e de cada nível de confiança, comparada com a perda que a política aceita para ela. A perda aceita é decidida quando houver a primeira safra observada (D21); antes disso, o que se confere é a ordem: a perda deve crescer da categoria 100% para a 25%, e da confiança alta para a baixa. Janela: safra mensal, observada por 12 meses depois da concessão.
- **Mudança do perfil dos pedidos** (`mudanca_do_perfil_dos_pedidos`): Se os pedidos que chegam mudam com o tempo: a parte de cada motivo de não estar pré-aprovado, de cada categoria da nota e de cada tipo de lojista, e o valor pedido, mês a mês, comparados com o mês em que a política foi revista pela última vez. Uma mudança grande pede rever a política. Janela: mês a mês, desde a última revisão da política.

## 8. Avisos (D19)

- nenhum
