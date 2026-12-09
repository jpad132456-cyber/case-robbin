# Ideias de critérios e de medidas para desenvolver depois

Ideias de critérios que fogem do óbvio e de medidas para avaliar o método. As ideias 1 e 2 vieram primeiro; as demais foram levantadas depois e escolhidas para discussão. A tabela abaixo diz a situação de cada uma: o que foi aprovado já está na política (D16b, D16i a D16r). **O que não foi aprovado não entra:** só entram no código depois de uma confirmação explícita do dono da política, e então passam pela camada semântica (`semantica/`), pela política (`docs/politica.md`) e pelo contrato de dados (`docs/formato_dos_dados.md`), como qualquer critério.

Na apresentação do projeto, entram como **ideias com potencial, a desenvolver depois**.

Cada ideia traz: a ideia (nas ideias 1 e 2, nas palavras do dono da política), por que pode funcionar, os riscos e perguntas em aberto (o dono da política decide), e o que seria preciso para implementar.

| # | Ideia | Registrada em | Situação |
|---|---|---|---|
| 1 | Histórico de crédito pessoal (CPF) do dono | 2026-12-06 | Aprovada: entra na nota de partida (D16b) |
| 2 | Momento da economia e do setor | 2026-12-06 | Aprovada (D16q): vendas do setor, juros e inadimplência das empresas, no país; momento ruim reduz o teto em 20%, sem mexer na nota |
| 3 | O lojista como empresa: cadastro público | 2026-12-06 | Em parte aprovada (D16i): atividade × compras, mudança recente no cadastro e compras acima do teto do regime, como sinais de fraude; capital social e grupo de empresas, não |
| 4 | Os sócios e as pessoas por trás do CNPJ | 2026-12-06 | Aprovada: troca recente de sócio, empresas anteriores, protestos e processos (D16b); experiência verificada no setor, como sinal à IA (D16j) |
| 5 | A relação com a distribuidora, além do básico | 2026-12-06 | Aprovada (D16k): dormente que volta, mix novo e endereço de entrega novo, como sinais de fraude; devoluções e garantias, como sinal à IA; troca de vendedor vai para a ideia 12 |
| 6 | O pagamento visto de perto | 2026-12-06 | Aprovada em parte: piora recente (D16b); folga de pagamento caindo, renegociação recente e consultas de outros credores, como sinais à IA (D16l); forma de pagar e aperto sazonal, não |
| 7 | O pedido em si | 2026-12-06 | Coberta pela política (D16d, D16e, D16h, D14; ver D16l); sazonalidade do setor, não |
| 8 | Capacidade de pagar | 2026-12-06 | Aprovada (D16m): nos casos de borda, com autorização, venda em cartão, dívida no SCR e folga de caixa viram critérios; faturamento declarado, não |
| 9 | Dependência: como medir | 2026-12-06 | Aprovada: definição e ordem de fontes (D14); verificada pelas notas fiscais de entrada, com autorização, nos casos de borda (D16m); alternativas na região, não |
| 10 | Crescimento depois de créditos anteriores | 2026-12-06 | Aprovada: critério de importância baixa (D16n) |
| 11 | Rede e contágio entre lojistas | 2026-12-06 | Em parte aprovada (D16o): ligação por sócio, telefone ou conta, como sinal de fraude; bairro, endereço e indicação, não |
| 12 | O histórico do vendedor | 2026-12-06 | Aprovada (D16p): precisão do vendedor tira peso do declarado; carteira do vendedor, como sinal à IA |
| 13 | Calendário e eventos regionais (amplia a ideia 2) | 2026-12-06 | Não aprovada (D16q): nada ligado à geografia; calendário, não |
| 14 | Presença física e digital do lojista | 2026-12-06 | Não aprovada agora (D16r); o que o motorista vê: longo prazo |
| 15 | Formas de conceder que reduzem o risco | 2026-12-06 | Coberta pela política (D16f, D16r); garantias fora (D16c) |
| 16 | Sinais da própria conversa | 2026-12-06 | Em parte aprovada (D16r): contradição com a base, como sinal de fraude; finalidade que muda e resposta vaga, não |
| 17 | Medidas para avaliar o método depois | 2026-12-06 | Candidata para a fase 8, não aprovada |
| 18 | Um filtro antes dos agentes | 2026-12-08 | Não implementada; desenho seguinte |
| 19 | Parcelas casadas com o giro | 2026-12-08 | Aprovada (D29): parcelas mensais por nível de confiança (4, 3 ou 2, até 120 dias), com o total crescendo pouco com a confiança; sinal de fraude em pagamento único |

**As ideias 1 a 16** foram discutidas na fase 1 (camada semântica e política), uma pergunta de cada vez, e cada uma recebeu a situação da tabela. O que foi aprovado tem definição, peso e corte na política e no contrato de dados.

**Candidata para a fase 8:** escolhida para ser discutida no desenho da avaliação (fase 8), com o mesmo cuidado: nada entra sem aprovação.

## Filtros para escolher entre as candidatas

Na fase 1, cada candidata passa por cinco perguntas antes de entrar na política. Uma candidata que falha em alguma não é descartada automaticamente, mas a falha fica escrita junto da decisão.

1. **Separa bom de mau pagador, ou muda a régua de todo mundo ao mesmo tempo?** Um sinal igual para todos os lojistas no mesmo dia (como o momento da economia) não diz quem é melhor; no máximo ajusta teto, prazo ou condição.
2. **Está disponível no momento do pedido?** Nada que só se sabe depois pode entrar. Usar informação do futuro faz o método parecer melhor do que é (vazamento; ver D9).
3. **Dá para ser manipulado?** Tudo o que é declarado ou digital é fácil de maquiar. Registro oficial e comportamento passado são mais difíceis.
4. **É rápido e barato?** O pedido é de crédito rápido. Uma consulta paga, lenta ou que depende de autorização do lojista pesa no tempo e no custo da decisão.
5. **É legal e justo?** Lei de proteção de dados (LGPD) para dados de pessoas, autorização para dados financeiros, e atributos que funcionam como substitutos de atributos proibidos (D17: bairro e CEP podem funcionar como renda ou raça; exigir presença na internet penaliza quem não a usa).

---

## Ideia 1. Histórico de crédito pessoal (CPF) do dono

**A ideia (dono da política):** num negócio pequeno, o CNPJ está ligado a um dono, que tem CPF. Buscar o histórico de crédito pessoal desse dono, porque ele tende a se repetir na empresa.
- **Pontua negativo:** dívidas pessoais com atraso frequente, nome negativado (por exemplo, no Serasa).
- **Pontua positivo:** dívidas grandes já pagas, histórico pessoal de bom pagador.

**Por que pode funcionar:** em empresas muito pequenas, o caixa da empresa e o do dono costumam se misturar. Quem paga mal as contas pessoais tem chance maior de pagar mal as da empresa, e o contrário também. Para um lojista novo na indústria, sem histórico com ela (um dos motivos de não estar pré-aprovado), o CPF pode ser o único histórico disponível.

**Riscos e perguntas (para o dono da política decidir):**
- **Novidade:** pelo que se sabe do mercado, olhar o CPF dos sócios é comum em crédito para pequenas empresas. Vale apresentar como um critério a que o dono da política chegou sozinho e que se alinha à prática, e não como algo inédito. (Ainda não verificado em fonte.)
- **Lei de proteção de dados (LGPD):** consultar dados de crédito de uma pessoa exige base legal; "proteção do crédito" é uma das bases previstas na LGPD, e existe o Cadastro Positivo. A confirmar com quem entende de jurídico antes de qualquer uso real.
- **Qual CPF:** empresa com vários sócios. Todos? Só quem tem participação acima de um tanto? E o sócio que acabou de entrar (a métrica "dias desde a troca de sócio" já está entre as candidatas)?
- **MEI e empresário individual:** neles, a pessoa e a empresa são quase a mesma coisa; o peso do CPF talvez deva ser maior.
- **O que não pode pesar:** só o comportamento de pagamento do dono. Idade, sexo, endereço residencial e semelhantes entram na lista da D17 (atributos proibidos).
- **Termos que se confundem** (entram na D14): atraso × inadimplência × negativação × protesto; dívida da pessoa (CPF) × dívida da empresa (CNPJ); "grande dívida paga" (quanto é grande? em relação a quê?).
- **Peso:** quanto o CPF vale perto do histórico da empresa com a indústria é decisão de política (D16).

**O que seria preciso para implementar:**
- Campos novos no contrato de dados: bureau da pessoa física de cada sócio (score, restrições, histórico de pagamento), com a ligação sócio ↔ CNPJ.
- A base externa trazer esses campos (fictícios).
- Termos e métricas novos em `semantica/`, e a regra na política.

---

## Ideia 2. Momento da economia e do setor

**A ideia (dono da política):** não basta a empresa e o dono serem bons pagadores; importa também o momento da economia em que o negócio está. Exemplo: no varejo, desaceleração e recessão prejudicam a saúde financeira do negócio. Economia em recessão ou juros altos pontuam negativamente para o lojista daquele setor.

**Por que pode funcionar:** o histórico do lojista mostra como ele pagou no passado, num cenário que pode não se repetir. Indicadores da economia e do setor olham para frente: um bom pagador num setor que começa a vender menos pode deixar de ser. Isso combina com a decisão C18: como depende da data do pedido, seria calculado na hora de cada pedido.

**Riscos e perguntas (para o dono da política decidir):**
- **Novidade:** pelo que se sabe, bancos usam cenários da economia para estimar perdas da carteira (as regras contábeis recentes pedem uma visão "para frente"). Usar isso na decisão de **um** lojista pequeno é menos comum. (Ainda não verificado em fonte.)
- **Não separa bons de maus:** num mesmo dia, o cenário é igual para todos os lojistas do mesmo setor. Ele não diz quem é bom pagador; muda a régua de todos ao mesmo tempo. Talvez faça mais sentido usá-lo para ajustar **teto, prazo ou condição** do que como ponto contra o lojista. Decisão de política.
- **Efeito em cadeia:** cortar crédito de pequenos varejistas na recessão pode piorar a situação deles e das vendas da própria indústria. O case trata de **repor estoque**, que é justamente o que mantém a venda girando.
- **Setor certo:** juros altos pesam mais em produtos comprados a prazo (eletrodomésticos, móveis) do que em itens do dia a dia (alimentos, bebidas). Depende da D11 (setor da indústria) e do setor do lojista.
- **Termos que se confundem** (entram na D14): recessão × desaceleração; juros "altos" (em relação a quê: ao ano passado, à média histórica?); indicador do país × do setor × da região do lojista.
- **De onde vêm os dados:** indicadores públicos da economia (por exemplo, do IBGE e do Banco Central) não são dados de pessoa nem de empresa, mas a regra "este repositório não cria dados" continua valendo: eles viriam de fora, com data e fonte. A combinar como, antes de implementar.

**O que seria preciso para implementar:**
- Escolher os indicadores (quais, de que setor, de que região) e a regra de "momento ruim" para cada um.
- Uma fonte de dados com data, guardada com a impressão digital, como a base (C18).
- Termos e métricas novos em `semantica/`, e a regra na política.

---

## Ideia 3. O lojista como empresa: cadastro público

**A ideia:** olhar a empresa pelo que o cadastro público diz dela, antes de qualquer histórico.
- Idade do CNPJ, situação na Receita, atividade principal (CNAE), capital social, regime tributário (MEI, Simples).
- **Atividade declarada × o que ele compra:** um CNPJ de outra atividade comprando pneus em quantidade é estranho.
- **Mudanças recentes no cadastro:** endereço, nome, atividade, capital. Mudança logo antes de um pedido grande é sinal clássico de golpe.
- **Filiais e outros CNPJs do mesmo grupo.**
- **Teto de faturamento do regime:** alguns regimes (MEI, Simples) têm limite legal de faturamento por ano. Isso dá um máximo plausível de receita para comparar com o pedido, sem que ninguém declare nada.

**Por que pode funcionar:** para o lojista novo na distribuidora, sem histórico com ela, o cadastro é o pouco que existe. E é difícil de maquiar: vem de registro oficial, não de declaração.

**Riscos e perguntas (para o dono da política decidir):**
- **Não separa bem sozinho:** CNPJ novo não quer dizer mau pagador (o dono pode ter anos de setor; ver ideia 4). Talvez sirva mais para escolher o caminho da análise (motivo de não estar pré-aprovado) do que para pontuar.
- **Teto do regime:** o limite diz o máximo, não o real. Um MEI pode faturar muito menos. (Os limites de cada regime ainda não foram verificados em fonte.)
- **Termos que se confundem** (D14): CNPJ novo × cliente novo na distribuidora × cliente novo na Robbin (já na seção 3.2 do plano); atividade principal × atividades secundárias.

**O que seria preciso para implementar:** campos de cadastro e de histórico de alterações no contrato de dados; a base externa trazer esses campos (fictícios); termos e métricas em `semantica/`.

---

## Ideia 4. Os sócios e as pessoas por trás do CNPJ

**A ideia:** ampliar a ideia 1 (CPF do dono) para tudo o que as pessoas por trás da empresa já fizeram.
- **Sócios em outras empresas, e se elas fecharam com dívida:** quem já fechou várias empresas devendo é um sinal forte.
- **Dias desde a troca de sócio** (já entre as candidatas).
- **Protestos e processos de cobrança** contra a empresa e contra os sócios. Protesto é a cobrança formal registrada em cartório; processos aparecem na consulta pública dos tribunais.
- **Tempo do dono no setor:** quem tem muitos anos de autopeças e abriu um CNPJ novo é diferente de um estreante.

**Por que pode funcionar:** em empresa pequena, a empresa é o dono. O histórico das pessoas compensa a falta de histórico do CNPJ novo, e pode mudar o motivo de "não pré-aprovado" de "cliente desconhecido" para "empresa nova de gente conhecida".

**Riscos e perguntas (para o dono da política decidir):**
- **Lei de proteção de dados (LGPD):** os mesmos cuidados da ideia 1, para cada sócio.
- **Tempo no setor é declarado:** fácil de exagerar. Como conferir? (Sócio em outra empresa do mesmo setor é uma forma.)
- **Empresa fechada não é sempre fracasso:** fechar sem dívida é diferente de fechar devendo. O sinal é a dívida deixada, não o fechamento.
- **Processo não é condenação:** ter um processo de cobrança não quer dizer que a dívida existia. Como pesar?
- **Termos que se confundem** (D14): protesto × negativação × processo; sócio × administrador × procurador.

**O que seria preciso para implementar:** campos ligando sócios a outras empresas, com a situação delas; protestos e processos por CNPJ e por sócio; tempo no setor como campo declarado (fonte: `declarado pelo vendedor`); termos e métricas em `semantica/`.

---

## Ideia 5. A relação com a distribuidora, além do básico

**A ideia:** além de tempo de relacionamento, ticket médio, regularidade e tendência (já candidatas), olhar detalhes do histórico que a distribuidora já tem.
- **Cliente dormente que volta:** meses sem comprar e, de repente, um pedido grande.
- **Mix de produtos:** o pedido segue o que ele sempre comprou (marcas, medidas, faixa de preço)? Mix muito diferente sugere revenda ou golpe.
- **Devoluções e pedidos de garantia:** devolução alta pode indicar dificuldade de venda ou fraude de garantia.
- **Recusas de entrega e mudanças de endereço de entrega.**
- **Quantos vendedores diferentes já o atenderam:** troca frequente pode indicar que ele procura outro vendedor depois de uma negativa.

**Por que pode funcionar:** é dado que a distribuidora já tem e quase não usa, e é a primeira camada de risco do modelo de negócio do case. Esses sinais olham o comportamento, não o cadastro, e são mais difíceis de maquiar.

**Riscos e perguntas (para o dono da política decidir):**
- **Dormente que volta** pode ser bom (cliente reconquistado) ou ruim (golpe). Sozinho, talvez só mande perguntar.
- **Mix diferente** pode ser uma mudança legítima (ele começou a atender caminhões). A pergunta ao vendedor pede o fato, sem sugerir a resposta (D13).
- **Troca de vendedor** pode ser da própria distribuidora (rodízio de carteira), não do lojista.
- **Termos que se confundem** (D14): devolução × cancelamento × garantia; endereço de cadastro × endereço de entrega.

**O que seria preciso para implementar:** itens de cada pedido (produto, linha, quantidade), devoluções e garantias, entregas (endereço, recusas) e o vendedor de cada pedido no contrato de dados; termos e métricas em `semantica/`.

---

## Ideia 6. O pagamento visto de perto

**A ideia:** ir além de "% pago em dia" e "atraso máximo".
- **Tendência do atraso:** a direção, não só o tamanho. Quem pagava dias antes do vencimento e agora paga no último dia ainda está "em dia", mas está apertando. Costuma ser o primeiro sinal de falta de caixa.
- **Pagamentos parciais, renegociações, boletos reemitidos.**
- **Forma de pagamento:** mudou de jeito de pagar, sempre no último minuto?
- **Atraso ponderado pelo valor:** atrasar a conta grande pesa mais que atrasar a pequena.
- **Comportamento no mesmo mês do ano anterior:** se ele sempre aperta num mês, um atraso nesse mês preocupa menos.
- **Consultas recentes de outros credores ao CNPJ:** muitas consultas em pouco tempo indicam que ele está pedindo crédito em todo lugar.

**Por que pode funcionar:** "% pago em dia" diz como ele pagou; a tendência diz como ele está ficando. Num pedido de crédito rápido, a piora recente é mais útil do que a média de anos.

**Riscos e perguntas (para o dono da política decidir):**
- **Janela:** quantos meses para medir a tendência? Janela curta pega ruído; longa demora a ver a piora.
- **Último dia não é atraso:** pagar no vencimento é pagar em dia. A tendência pode pesar sem ser tratada como atraso?
- **Consultas de outros credores** vêm de bureau (pago). Uma consulta da própria Robbin não pode contar contra ele.
- **Termos que se confundem** (D14): atraso × inadimplência; pago em dia (já na seção 3.2 do plano); pagamento parcial × renegociação.

**O que seria preciso para implementar:** data de vencimento, data e valor de cada pagamento, forma de pagamento e renegociações no contrato de dados; consultas de bureau com data; termos e métricas em `semantica/`.

---

## Ideia 7. O pedido em si

**A ideia:** além de pedido ÷ ticket médio e pedido ÷ mesmo mês do ano anterior (já candidatas), olhar o pedido por dentro.
- **Pedido ÷ giro histórico:** quantos meses de venda esse estoque representa. Repor um mês é rotina; comprar muitos meses de uma vez é outra coisa.
- **O pedido faz sentido na época do ano?** Pneu tem sazonalidade (férias, chuva, safra para pneu agrícola). Pedir antes do pico é coerente; depois do pico, estranho.
- **Prazo pedido × ciclo de venda do produto:** o vencimento cai antes de ele conseguir vender o estoque? Se cai, ele paga antes de receber das vendas.
- **Finalidade: despesa recorrente ou extraordinária.** A IA classifica o texto; o Python confere com o histórico.
- **Urgência:** urgência boa ("vendeu tudo") ou aperto de caixa (par de confusão já na seção 3.2 do plano).

**Por que pode funcionar:** o case é sobre **repor estoque**. Um pedido de reposição tem um tamanho, uma época e um prazo naturais para aquele lojista. O que foge disso é o que merece atenção, e o que segue é o que dá segurança para aprovar rápido.

**Riscos e perguntas (para o dono da política decidir):**
- **Giro:** a distribuidora vê o que vende ao lojista, não o que o lojista vende ao cliente final. O giro teria de ser estimado pelas compras (quem compra todo mês deve estar vendendo), ou declarado.
- **Sazonalidade:** de quem? Do lojista (precisa de pelo menos um ano de histórico) ou do setor (dado de fora)? Lojista novo não tem a dele.
- **Prazo:** quando o prazo é curto demais, a saída é recusar ou propor um prazo maior? Proposta de prazo é condição (decisão "aprovar com condição").
- **Termos que se confundem** (D14): reposição recorrente × compra extraordinária × compra sazonal (já na seção 3.2 do plano); giro × ticket médio.

**O que seria preciso para implementar:** prazo pedido e itens do pedido no contrato; uma regra de sazonalidade (do lojista, do setor ou as duas); termos e métricas em `semantica/`.

---

## Ideia 8. Capacidade de pagar

**A ideia:** medir se o caixa do lojista aguenta a parcela, com dado que vai além da relação com a distribuidora.
- **Faturamento estimado:** declarado, pelo porte, ou por Open Finance.
- **Ciclo de caixa:** em quantos dias ele recebe dos clientes dele e em quantos paga o fornecedor. Quem vende a prazo e compra à vista vive apertado.
- **Agenda de recebíveis de cartão:** as vendas em cartão já feitas e que ainda vão cair na conta, registradas nas registradoras de recebíveis. Mostra a venda real de um varejista pequeno, e pode virar garantia.
- **Entradas e saídas por Pix e saldo médio** (Open Finance).
- **Dívida total no sistema financeiro:** o Banco Central mantém um registro das dívidas de cada empresa (SCR), consultado com autorização.
- **Exposição total na Robbin,** somando outras indústrias além desta distribuidora (já candidata).

**Por que pode funcionar:** o histórico com a distribuidora diz se ele paga **ela**. A capacidade diz se ele consegue pagar **mais isto**, olhando o resto da vida financeira dele. É a pergunta 12 da fase 0 ("ele consegue pagar?").

**Riscos e perguntas (para o dono da política decidir):**
- **Autorização:** Open Finance, recebíveis e o registro do Banco Central exigem autorização do lojista. Pedir autorização deixa o crédito menos rápido. Pedir sempre, ou só em alguns caminhos?
- **Quando falta:** lojista que não autoriza é tratado como? Recusar por isso seria pesado; ignorar pode atrair quem tem algo a esconder.
- **Declarado:** faturamento declarado é fácil de exagerar.
- **Verificação:** como funcionam as registradoras, o SCR e o Open Finance para empresas ainda não foi verificado em fonte. Toda suposição vai para `premissas.md`.
- **Termos que se confundem** (D14): faturamento × receita × entradas na conta; limite × exposição × saldo devedor (já na seção 3.2 do plano).

**O que seria preciso para implementar:** campos de capacidade no contrato (cada um com a fonte e se foi autorizado); a base externa trazer esses campos (fictícios); termos e métricas em `semantica/`; regra para o caso em que falta autorização.

---

## Ideia 9. Dependência: como medir

**A ideia:** dar uma forma de medir o critério "quanto o lojista depende da distribuidora", que hoje é um par de confusão em aberto (seção 3.2 do plano): a distribuidora não vê o que o lojista compra de outros fornecedores.
- **Compras com a distribuidora ÷ faturamento estimado** (ideia 8).
- **Notas fiscais de entrada do lojista:** mostram de quem mais ele compra (com autorização).
- **Número de distribuidoras que atendem a região:** onde há pouca alternativa, a dependência é alta por natureza.
- **Pergunta direta ao vendedor:** "qual parte das compras de pneu dele é com a distribuidora?", pedindo o fato (D13).

**Por que pode funcionar:** cada forma é imperfeita, mas juntas dão uma faixa. Medida assim, a dependência deixa de ser opinião.

**Riscos e perguntas (para o dono da política decidir):**
- **A dependência corta para os dois lados:** o lojista dependente tem mais motivo para pagar (perder o fornecedor é caro), mas concentra o risco num fornecedor só. Que lado pesa mais é decisão de política.
- **Declarado pelo vendedor:** o vendedor pode não saber, ou pode chutar. A fonte fica gravada no campo.
- **Quando as formas discordam:** qual vale?
- **Termos que se confundem** (D14): dependência do lojista em relação à distribuidora × concentração da distribuidora naquele lojista.

**O que seria preciso para implementar:** a definição escolhida em `semantica/`; os campos de que ela precisa no contrato; regra para quando falta.

---

## Ideia 10. Crescimento depois de créditos anteriores

**A ideia:** se o lojista já recebeu crédito antes (desta distribuidora ou de outra indústria na Robbin), medir se ele passou a comprar mais depois. Os créditos passados geraram crescimento?

**Por que pode funcionar:** liga a decisão ao benefício de conceder (rentabilidade, recorrência, aumento de consumo). Um lojista que cresceu com o crédito anterior mostra que usa o crédito para vender mais, não para tapar buraco. E é a mesma medida que a fase 7 usa para avaliar o método (pergunta 21 da fase 0: "voltaram a comprar? compraram mais?"), aplicada ao passado de um lojista.

**Riscos e perguntas (para o dono da política decidir):**
- **Só vale para quem já teve crédito:** o lojista não pré-aprovado muitas vezes nunca teve. Quando falta, o sinal é neutro?
- **Causa × coincidência:** ele pode ter crescido por outro motivo (uma loja concorrente fechou). Comparar com lojistas parecidos que não receberam crédito ajuda, mas é mais trabalho.
- **Não é o desfecho (D9):** a medida usa o histórico de compras **antes** do pedido atual, que o fluxo pode ler. O desfecho do pedido atual continua fora do fluxo.
- **Termos que se confundem** (D14): crescimento das compras × crescimento do lojista; crédito anterior desta distribuidora × de outra indústria na Robbin.

**O que seria preciso para implementar:** créditos anteriores com data e valor no contrato; janela antes e depois de cada crédito definida em `semantica/`.

---

## Ideia 11. Rede e contágio entre lojistas

**A ideia:** olhar o lojista junto com quem está ligado a ele.
- **Lojistas ligados entre si:** sócio, endereço, telefone ou conta bancária em comum. Um ligado a outro inadimplente herda parte do risco.
- **Inadimplência dos lojistas da mesma rua ou bairro:** mede o momento do lugar.
- **Indicação:** quem trouxe esse lojista, e como pagam os outros que essa pessoa indicou.

**Por que pode funcionar:** fraude organizada usa vários CNPJs com os mesmos donos ou contatos; quebra de um costuma arrastar os ligados a ele. Olhar só o lojista isolado não mostra isso.

**Riscos e perguntas (para o dono da política decidir):**
- **Inadimplência do bairro é arriscada:** pune o lojista pelo lugar, não pelo que ele fez, e o lugar pode funcionar como substituto de renda ou raça (D17). É a candidata com maior risco de injustiça; talvez sirva só para monitorar a carteira, não para decidir um pedido.
- **Ligação não é culpa:** dividir endereço num centro comercial é normal. Que tipo de ligação conta?
- **Termos que se confundem** (D14): lojista ligado × grupo econômico (ideia 3, filiais).

**O que seria preciso para implementar:** contatos, endereços e sócios de todos os lojistas com uma forma de ligá-los; quem indicou cada lojista; a inadimplência dos ligados calculada pelos pagamentos registrados na base até a data do pedido (D9, D23); termos e métricas em `semantica/`.

---

## Ideia 12. O histórico do vendedor

**A ideia:** quem escreve no WhatsApp é o vendedor da distribuidora (D10), e o vendedor costuma ganhar comissão pela venda. Há um conflito de interesse: ele quer a venda, o risco é de outro. Olhar o histórico dele:
- **Inadimplência dos clientes que esse vendedor trouxe.**
- **Quantos pedidos de exceção ele manda, e quando:** concentrados no fim do mês, perto da meta?
- **Precisão do vendedor:** o que ele declarou no passado bateu com a realidade?

**Por que pode funcionar:** a informação que chega ao fluxo passa pelo vendedor. Se ele costuma exagerar, o que ele declara vale menos. Quase ninguém olha esse sinal, e ele não depende do lojista.

**Riscos e perguntas (para o dono da política decidir):**
- **Poucos casos por vendedor:** um vendedor com poucos pedidos não tem histórico confiável. A partir de quantos pedidos o sinal vale?
- **Vendedor da região mais pobre:** inadimplência mais alta na carteira dele pode vir da região, não dele (risco parecido com o da ideia 11).
- **Usar para decidir ou para acompanhar:** talvez o histórico do vendedor só diminua o peso do que é declarado por ele, ou só sirva para a distribuidora acompanhar os vendedores, sem mexer na decisão de um pedido.
- **O vendedor não fica sabendo (D13):** como o motivo não vai ao vendedor, ele não sabe que o histórico dele pesa. Isso protege o sinal.
- **Termos que se confundem** (D14): vendedor que trouxe o cliente × vendedor que fez o pedido.

**O que seria preciso para implementar:** o vendedor de cada pedido e de cada cliente; a inadimplência dos clientes dele calculada pelos pagamentos registrados na base até a data do pedido (D9, D23); termos e métricas em `semantica/`.

---

## Ideia 13. Calendário e eventos regionais (amplia a ideia 2)

**A ideia:** além de juros, inflação, confiança do comércio e inadimplência do setor (ideia 2):
- **Eventos regionais:** enchente, seca, fechamento de uma fábrica grande na cidade.
- **Calendário:** 13º salário, safra, volta às aulas, impostos de começo de ano que pesam para quem tem carro.

**Por que pode funcionar:** a economia do país chega devagar a um lojista pequeno; um evento na cidade dele chega no mesmo dia. E o calendário explica variações que, sem ele, pareceriam estranhas (um atraso em mês de aperto previsível).

**Riscos e perguntas (para o dono da política decidir):**
- **Os mesmos da ideia 2:** o sinal é igual para todos os lojistas do lugar e da data; talvez ajuste teto, prazo ou condição, em vez de pontuar.
- **Evento regional é difícil de padronizar:** quem registra que houve uma enchente, com que data e em que área? Sem fonte com data, vira opinião.
- **Efeito em cadeia:** cortar crédito justo depois de um desastre pode afundar o lojista que precisava repor o estoque perdido.

**O que seria preciso para implementar:** uma tabela de calendário e de eventos com data, região e fonte, vinda de fora (nunca criada aqui); termos e métricas em `semantica/`.

---

## Ideia 14. Presença física e digital do lojista

**A ideia:** conferir se a loja existe e funciona, olhando fora dos dados da distribuidora.
- **Perfil em mapas na internet:** existe? Tem fotos recentes, avaliações, horário?
- **Imagem de rua ou de satélite do endereço:** é loja ou casa? Qual o tamanho?
- **Loja em marketplace** e a reputação de vendedor.
- **O que o motorista da entrega vê:** loja aberta, estoque cheio ou vazio.

**Por que pode funcionar:** para o lojista novo, sem histórico, confirmar que a loja existe e tem porte compatível com o pedido já elimina boa parte dos golpes.

**Riscos e perguntas (para o dono da política decidir):**
- **O que o motorista vê é muito difícil de usar.** Hoje isso não é registrado; seria preciso mudar o processo de entrega da distribuidora, treinar os motoristas e criar um registro padronizado. A observação é subjetiva, o motorista não é avaliador de crédito e só existe para quem já recebeu entregas (o lojista novo não tem). Fica registrada como ideia de longo prazo, fora do case.
- **Presença digital penaliza quem não usa internet:** muito lojista do interior não tem perfil nenhum, e isso não diz nada sobre como ele paga (D17). Talvez a presença só conte a favor, e a ausência seja neutra.
- **Fácil de fabricar:** avaliações e fotos podem ser compradas ou montadas.
- **Termos de uso:** usar dados de mapas e imagens de empresas de internet tem regras de uso próprias. A verificar antes de qualquer uso real.
- **Imagem exige leitura:** interpretar uma foto é trabalho da IA, que não pode inventar número. No máximo, ela aponta "parece residência" e o caso vai para o analista.

**O que seria preciso para implementar:** campos de presença com data da consulta e fonte, vindos de fora; uma regra para quando a presença falta; termos em `semantica/`.

---

## Ideia 15. Formas de conceder que reduzem o risco

**A ideia:** em vez de só decidir **se** concede, mudar **como** concede, para transformar um "não" em "sim, com condição".
- **Escada de limite:** começa pequeno e sobe a cada pagamento em dia.
- **Liberação em partes:** metade agora, metade depois do primeiro boleto pago.
- **Recebíveis de cartão como garantia** (ideia 8).
- **Aval do sócio** e **seguro de crédito.**
- **Prazo casado com o giro:** o vencimento cai depois da época de venda (ideia 7).

**Por que pode funcionar:** o lojista não pré-aprovado é, por definição, um caso de dúvida. As condições deixam conceder com menos risco e criam o histórico que falta: na próxima vez, ele talvez já seja pré-aprovado. Serve ao benefício de conceder (recorrência, aumento de consumo) sem apostar alto.

**Riscos e perguntas (para o dono da política decidir):**
- **Cabem nas decisões que existem?** A escada e a liberação em partes parecem caber em "aprovar uma parte" e "aprovar com condição" (D13). Se não couberem, seria uma decisão nova.
- **Quais condições o case oferece:** cada uma depende de algo que não está no produto (registro de garantia, contrato de aval, seguradora). Toda suposição sobre o que a Robbin oferece vai para `premissas.md`.
- **Custo:** seguro e garantias têm custo, e a taxa está fora do produto (D13).
- **Lojista que recusa a condição:** vira recusa ou analista?
- **Termos que se confundem** (D14): aprovar uma parte × liberar em partes; garantia × condição.

**O que seria preciso para implementar:** a lista de condições possíveis na política, com quando cada uma se aplica; o teto de cada degrau da escada calculado no Python; termos em `semantica/`.

---

## Ideia 16. Sinais da própria conversa

**A ideia:** a conversa com o vendedor (porta A) também diz algo.
- **Coerência:** o que o vendedor declara bate com a base?
- **Finalidade que muda** ao longo da conversa.
- **Resposta vaga a perguntas de fato.**

**Por que pode funcionar:** quem tem um pedido real responde fatos com fatos. Contradição entre o que é dito e o que a base mostra é um dos sinais mais baratos de obter: já está na conversa.

**Riscos e perguntas (para o dono da política decidir):**
- **A IA só aponta:** ela marca a contradição ou a mudança; quem conta e pesa é o Python, e nenhum número sai da IA.
- **Quem escreve é o vendedor (D10):** o texto reflete o jeito dele de escrever, não o do lojista. Pressa ou mensagem curta não podem virar sinal contra o lojista.
- **Jeito de escrever não pesa:** erros de português, gírias ou mensagens informais não dizem nada sobre crédito e podem funcionar como substituto de escolaridade ou origem (D17).
- **Só existe na porta A:** na porta B (base padronizada), não há conversa; o sinal fica neutro.
- **Termos que se confundem** (D14): contradição × correção (o vendedor errou e corrigiu); resposta vaga × resposta "não sei".

**O que seria preciso para implementar:** guardar a conversa e o que a camada de entrada extraiu dela na trilha; uma lista fechada de sinais que a IA pode marcar, definida em `semantica/`; o peso de cada um na política.

---

## Ideia 17. Medidas para avaliar o método depois

**A ideia:** ampliar as medidas de "o método funciona?" (recorrência, inadimplência, rentabilidade; perguntas 20 a 28 da fase 0).
- **Perda esperada × perda realizada:** o método acerta o tamanho do risco, não só quem paga e quem não paga?
- **Grupo de controle:** uma pequena parte dos casos decidida só pelas regras (o modo de medição da D25), para comparar com o fluxo com IA. Mostra o que a IA acrescenta de fato.
- **Medir o erro de recusar:** aprovar ao acaso uma fração pequena dos recusados por pouco, com teto baixo, para saber quantos teriam pago.
- **Quanto o crédito aumentou as compras** do lojista, comparado com lojistas parecidos que não receberam (a mesma medida da ideia 10, olhando para frente).
- **Quantas vezes o analista reverteu a decisão,** e em que direção.

**Por que pode funcionar:** "a inadimplência foi baixa" não diz se o método é bom: pode ser que ele recuse demais. Cada medida fecha uma brecha dessa conclusão.

**Riscos e perguntas (para o dono da política decidir):**
- **No case, só desenho (D9, D24):** a base não traz desfecho, então estas medidas ficam definidas e descritas para produção, sem rodar.
- **Medir o erro de recusar ficou de fora (D20):** tem custo real (empréstimo a quem o método achou arriscado). As reversões do analista mostram só uma parte dele.
- **Grupo de controle:** rodar a mesma base com IA e só com as regras já é possível no case, comparando as decisões (D24). Comparar o desfecho dos dois grupos só em produção, e lá eles concedem casos diferentes.
- **Causa × coincidência:** a mesma da ideia 10 para o aumento de compras.
- **Termos que se confundem** (D14): perda esperada × perda realizada × inadimplência.

**O que seria preciso para implementar:** em produção, o desfecho real de cada pedido concedido, com o valor perdido; a decisão do analista na trilha; o desenho dos grupos na fase 8.

---

## Ideia 18. Um filtro antes dos agentes

**A ideia:** em cada pedido que chega aos agentes, um agente rápido e barato decide primeiro se o caso precisa deles. Ele procura só o que é muito fora do normal, complexo ou apertado. Se precisa, o conjunto inteiro roda como hoje (Triagem, Fraude, Risco e capacidade, Comercial, Decisor e juiz). Se não precisa, vale a decisão do motor.

**Por que pode funcionar:**
- Os agentes existem para a borda que a conta não enxerga (D16a): a fraude que ainda consegue pontos e o lojista que merece mais do que a nota dá. Na maioria dos pedidos não há nada disso, e os agentes mantêm a decisão do motor. Num conjunto de 12 pedidos de desenvolvimento escolhidos pela cauda, as 6 decisões que mudaram estavam todas nos casos fora do comum, e nos 2 casos limpos os agentes mantiveram.
- Custo e tempo: o conjunto inteiro custa cerca de US$ 0,22 por análise pelo preço da API, e só o juiz, cerca de US$ 0,13. Uma chamada do modelo leve custa cerca de US$ 0,002. Um caso simples termina em uma chamada, sem esperar seis.

**Riscos e perguntas (para o dono da política decidir):**
- **O que o filtro deixa passar:** um caso que precisava dos agentes sai com a decisão do motor, sem ninguém olhar. O que atenua: o filtro só pode mandar o caso para os agentes, nunca decidir nem mudar a decisão; o "não precisa" vai para a trilha com o motivo; o motor sozinho é conservador no valor (seção 4 da política).
- **O que vai sempre para os agentes, sem passar pelo filtro:** o que o Python já sabe que a nota não viu (sinais de fraude, sinais à IA, experiência no setor, nota baixa por falta de histórico, compra extraordinária). O filtro leria só o texto livre, onde o Python não enxerga. Exemplo: num pedido de desenvolvimento, a conversa dizia que o dono "recebe tudo na conta dele mesmo"; nenhum agente pesou o trecho, e o juiz o apontou. Em desenvolvimento, 19 dos 47 pedidos que chegam aos agentes têm um sinal contra ou a favor fora da nota (28, contando a compra extraordinária); o filtro decidiria os outros.
- **O caso de borda não serve de filtro:** em desenvolvimento, 41 dos 47 estão a até 5 pontos de um corte (D16m).
- **Para que lado errar:** chamar os agentes sem precisar custa pouco; deixar de chamar custa uma análise sem IA. O filtro deve ter instrução de, na dúvida, chamar.
- **Sem IA, o pedido espera (D25):** continua valendo, porque o filtro também é IA.
- **Como medir:** rodar o filtro nos pedidos que já passaram pelo conjunto inteiro; todo caso em que os agentes mudaram a decisão precisa ter sido mandado pelo filtro.
- **Termos que se confundem** (D14): "fora do normal" para o filtro × o sinal de fraude `pedido_fora_do_normal`.

**O que seria preciso para implementar:** o termo na camada semântica (o que o filtro procura); um agente de nível leve, com esquema de resposta (precisa ou não, e o motivo com o trecho); um estado novo antes de AGENTES na máquina de estados (plano, 5.7); a regra das bandeiras no Python; os testes; uma rodada de comparação.

---

## Ideia 19. Parcelas casadas com o giro

**Situação: aprovada na D29**, com um desenho diferente do que está abaixo: o total não é N vezes o de hoje, e sim o teto de um pagamento × um multiplicador do nível de confiança (alta 2, média 1,5, baixa 1, e ninguém abaixo do valor de antes), em parcelas mensais. O texto abaixo é a ideia como foi proposta, com a primeira simulação.

**A ideia:** hoje o crédito é pago de uma vez, no fim do ciclo de giro. A proposta é pagar em parcelas, cada uma no fim de um ciclo. Cada parcela sai da venda do estoque daquele ciclo: o lojista tem mais chance de ter o dinheiro em cada vencimento, e o valor concedido chega mais perto do pedido.

**Por que pode funcionar:**
- **O motivo de o crédito sair baixo:**
  - Hoje o valor máximo é o que o lojista compra para repor o estoque uma vez (D16e, D16h).
  - O prazo máximo é o ciclo + 15 dias (D16f): um pagamento só, que sai da venda de um ciclo.
  - Em desenvolvimento, o ciclo mediano é de 15 dias, e o pedido mediano é de cerca de um mês de compras, com 56 dias de prazo. Por isso a mediana concedida é 24% do pedido.
- **A conta da D16f continua a mesma, só repetida.** Cada parcela fica até o que o lojista repõe em um ciclo × a fração da categoria. Com N parcelas, o teto passa a ser N vezes o de hoje.
- **O mau pagador aparece tão cedo quanto hoje:** a primeira parcela vence na mesma data do pagamento único. A regra do atraso em aberto com a Robbin (D23) barra o pedido seguinte, e a escada de limite só conta crédito com todas as parcelas pagas no vencimento (D16f).
- **Resolve uma tensão da política:** a política premia a reposição recorrente (pedido de até 1,2× a compra mensal, D16d), mas o valor máximo é uma reposição só.
- **Está alinhada ao produto:** parcelar as compras do varejista é o que a Robbin diz oferecer publicamente (plano, fontes consultadas), e a base já traz os créditos anteriores em parcelas.

**Simulação no conjunto de desenvolvimento** (só Python, sem IA; 47 pedidos com categoria acima de 0; o número de parcelas é o menor que cobre o pedido, dentro do limite de cada linha; a parcela k vence em k ciclos + 15 dias):

| | Parte do pedido concedida (mediana) | Pedido inteiro | Abaixo de 25% do pedido | Total concedido |
|---|---|---|---|---|
| Hoje (um pagamento) | 24% | 3 | 24 | 1× |
| Até 3 parcelas | 69% | 16 | 6 | 2,5× |
| Parcelas até o prazo pedido | 54% | 11 | 10 | 2,3× |
| Parcelas até 90 dias (até 8) | 98% | 23 | 3 | 3,1× |

**Riscos e perguntas (para o dono da política decidir):**
- **Mais dinheiro emprestado:** o total concedido sobe de 2,3 a 3,1 vezes. O case não mede o acerto do risco (D9, D24), então não dá para saber se a inadimplência subiria junto.
- **O golpe também ganha mais:** nos 6 pedidos de desenvolvimento com sinal de fraude, o valor sobe de 4 a 6 vezes (num deles, de R$ 628,35 para R$ 3.141,73). Proteções possíveis:
  - sem parcelas quando há sinal de fraude;
  - parcelas só nas categorias de 50% para cima;
  - a liberação em partes acompanhando as parcelas: a parte seguinte só sai depois da parcela anterior paga.
- **Quantas parcelas e até quando:** o limite pode ser os 90 dias (D16f, P6), um número máximo de parcelas ou o prazo pedido.
- **Quinzenal ou mensal:** a regra é a mesma (cada parcela fica até a venda entre dois vencimentos × a fração); muda só a operação. Premissa a registrar: que o produto aceita parcelas de prazo curto.
- **Quem já deve à Robbin:** o saldo devedor sai do teto uma vez só; com o teto N vezes maior, ele pesa menos. Em desenvolvimento, um pedido recusado hoje pelo valor (saldo maior que o teto) passaria a 70% do pedido. Uma alternativa é descontar o saldo que vence em cada ciclo da parcela daquele ciclo.
- **A escada de limite (D16f) continua:** em desenvolvimento, ela segura de 4 a 7 pedidos, conforme a linha da tabela.
- **O critério "prazo pedido × ciclo de venda" (D16d)** precisa dizer que prazo lê quando há parcelas.

**O que seria preciso para implementar:**
- **Antes:** as decisões acima, e os termos na camada semântica (parcela, número de parcelas, vencimento).
- **No motor (`motor/limite.py`):** o teto com N parcelas, o cronograma de parcelas no lugar do prazo único, e a decisão com as parcelas.
- **Nas travas:** o mesmo cronograma. A IA não escolhe o número de parcelas, ou só pode reduzir.
- **No parecer e na mensagem ao vendedor:** as parcelas.
- **Depois:** os testes, a medição dos 80 pedidos de novo e uma rodada com os agentes.
- **O que não muda:** a base e o Databricks. O pedido já traz valor e prazo, e as parcelas da Robbin já estão no contrato.
