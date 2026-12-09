# Política de crédito

A política inteira num lugar só, para o lojista **não pré-aprovado** que pede crédito para repor estoque. Cada regra vem de uma decisão em `docs/decisoes.md` (o código entre parênteses), onde está o motivo. As definições exatas de cada termo e métrica estão em `semantica/`. Nenhum número desta política foi calibrado com o que aconteceu depois dos pedidos, porque a base não traz desfecho (D9): são o julgamento do dono da política, escrito em números.

## 1. Como a decisão é tomada

1. **Regras duras** (seção 2): se alguma bate, a decisão é recusar, sem IA.
2. **Nota de partida:** o Python soma os critérios (seção 3) e converte numa nota de 0 a 100.
3. **Categoria:** a nota diz que fração de um **valor máximo** o lojista pode receber (seção 4).
4. **Nível de confiança e parcelas:** a categoria e os alertas dizem o nível (alta, média, baixa ou pagamento único); o nível diz em quantas parcelas mensais o crédito sai e quanto o total cresce (seção 4b, D29).
5. **IA:** sobe ou desce **uma** categoria (e, com ela, o nível e as parcelas), e pode propor um valor menor, nunca maior, sempre com justificativa (D16a). Para recusar, cita um fato calculado pelo Python; sem isso, o caso vai para o analista. Só sai da categoria de recusa se nenhum critério de importância alta estiver em "ruim" (D16c).
6. **Travas:** valor final = o menor entre a proposta da IA e o valor permitido pelo Python (D16e), dividido nas parcelas do nível; nenhuma parcela acima da parcela máxima e nenhum vencimento depois do prazo do nível (D29).
7. **Decisões possíveis:** aprovar, aprovar uma parte, aprovar com condição, pedir dado, mandar para analista, recusar (D13). O vendedor recebe só a decisão e o que precisa para agir, nunca o motivo.
8. **Ordem da decisão de partida do Python (D16v):** regra dura que bate → recusar; senão, dado que manda para o analista → analista; senão, valor ou prazo faltando → pedir dado; senão, a nota e o valor decidem.

Os números desta política estão também em `semantica/politica.yml`, que é o que o motor lê (C29); um teste confere que as tabelas das seções 4, 4b e 12 batem com ele.

## 2. Regras duras: recusa automática (D23, D16g)

- Qualquer pagamento de crédito na Robbin, com qualquer fornecedor, vencido e não pago no momento do pedido, sem tolerância de dias.
- CNPJ baixado, inapto ou suspenso.
- Pagamento à distribuidora vencido há 30 dias ou mais e não pago. (Em produção, um comprovante de pagamento aceito pela IA desfaz esta regra, D22.)
- Empresa negativada (PEFIN, REFIN ou cheque sem fundo) ou com protesto ativo.

Nenhuma regra dura manda para o analista.

## 3. A nota de partida

Cada critério tem uma escala (ruim tira pontos, neutro vale 0, bom soma) multiplicada pelo peso da importância: alta ×3, média ×2, baixa ×1 (D16b, D16c, D16d).

| Critério | Peso | Bom | Neutro (0) | Ruim | Não se aplica |
|---|---|---|---|---|---|
| % pago em dia, 12 meses, em valor | ×3 | +1: 95% ou mais | 80% a 95% | −2: menos de 80% | −1 |
| Pior atraso, 12 meses | ×3 | +1: nenhum | 1 a 29 dias | −2: 30 dias ou mais | −1 |
| Piora recente (3 × 12 meses) | ×3 | — | estável | −2: % em dia caiu 10 pontos, ou atraso recente maior que o pior anterior | 0 |
| Histórico com a Robbin | ×3 | +2: três ou mais créditos, todos em dia; +1: nunca atrasou | um atraso leve, ou grave há mais de 12 meses | −2: grave nos últimos 12 meses, ou dois ou mais atrasos | 0 |
| Pedido ÷ compra média mensal | ×3 | +1: até 1,2× | 1,2× a 2× | −2: mais de 2× | −1 |
| Troca recente de sócio | ×3 | — | mais de 12 meses | −1: 6 a 12 meses; −2: menos de 6 | fora da soma: nenhuma troca além da fundação |
| Crédito pessoal do pior sócio relevante | ×3 sem histórico ou em empresa de um só sócio; ×2 com histórico | +2: score alto e dívidas relevantes quitadas (negativação ou protesto baixado de mais de R$ 1.000) | sem restrição, score médio | −2: restrição, protesto, processo, empresa anterior fechada devendo, ou score baixo | — |
| Relacionamento e regularidade | ×2 | +1: 12 meses ou mais e ativo em 75% dos meses | 6 a 12 meses, ou 50% a 75% | −1: ativo em menos de 50% | −1 |
| Dependência da distribuidora | ×2 | +1: 60% ou mais | abaixo de 60% | — | 0 |
| Exposição na Robbin ÷ compra média mensal | ×2 | +1: até 1× | 1× a 3× | −2: mais de 3× | 0 |
| Prazo pedido × ciclo de venda | ×2 | +1: vence depois do giro | vence até 15 dias antes | −1: mais de 15 dias antes | 0 |
| Score do bureau da empresa | ×2 | +1: terço superior (escala de 0 a 1000) | terço do meio | −2: terço inferior | — |
| Tendência da compra (6 × 6 meses) | ×1 | +1: subiu 10% ou mais | até 10% | −1: caiu 20% ou mais | 0 |
| Pedido ÷ mesmo mês do ano anterior | ×1 | +1: até 1,2× | até 2× | −1: mais de 2× | 0 |
| Idade do CNPJ | ×1 | +1: mais de 3 anos | 1 a 3 anos | −1: menos de 12 meses | — |
| Crescimento depois de créditos anteriores (D16n) | ×1 | +1: cresceu 10% ou mais | até 10% | −1: caiu 20% ou mais | 0 |

- **Pago em dia com a distribuidora (D16v):** até 3 dias depois do vencimento conta como em dia; passou disso, conta o atraso inteiro. A data de pagamento da base é a do crédito no banco, e o vencimento pode cair no fim de semana. A tolerância não vale para a regra dura dos 30 dias nem para a Robbin (D23).
- **Troca de sócio (D16v):** a entrada na data de abertura do CNPJ é a fundação da empresa, não uma troca. Sem nenhuma troca além da fundação, o critério fica fora da soma e dos limites, como um critério sem dado.
- **Dependência declarada pelo vendedor (D16v):** vale metade do peso (×1 em vez de ×2) e vale 0 se o vendedor é impreciso (seção 9) ou se há contradição com a base neste pedido. Sem dado de compras totais, o critério fica fora da soma.

**Só nos casos de borda, com autorização do lojista** (D16m):

| Critério | Peso | Bom | Neutro (0) | Ruim |
|---|---|---|---|---|
| Venda em cartão ÷ compras totais, 3 meses (exige notas fiscais de entrada) | ×2 | +1: 1,0× ou mais | 0,5× a 1,0× | −1: abaixo de 0,5× |
| Dívida no sistema financeiro ÷ receita estimada (sem notas fiscais, só a dívida vencida) | ×3 | +1: até 20% e nada vencido | 20% a 60%, nada vencido | −2: acima de 60% ou vencida há 30 dias ou mais |
| Folga de caixa: saldo médio ÷ valor pedido, 3 meses | ×2 | +1: 50% ou mais | 10% a 50% | −1: abaixo de 10% |

**Da soma à nota:** tudo neutro vale 50. Pontos negativos levam de 50 a 0, em proporção ao mínimo possível; positivos, de 50 a 100, em proporção ao máximo possível. Mínimo e máximo são somados das escalas e pesos que valem no caso; critério sem dado fica fora da soma e dos limites (D16d, D16m).

**Nota baixa por falta de histórico:** quando os pontos perdidos vêm de "não se aplica", e não de sinal ruim, o Python marca isso, a IA recebe a marca e tende a conceder um crédito pequeno, dentro do degrau e do teto (D16b).

## 4. O valor do crédito

- **Valor máximo:** o que o lojista compra para repor o estoque uma vez: soma, por categoria de produto, de (compras mensais na categoria × ciclo de giro da categoria, em meses) (D16e, D16h).
  - **Compras mensais:** as totais, se a dependência for verificada; senão, só as da distribuidora. O declarado nunca aumenta o máximo.
  - **Ciclo de giro da categoria:** o intervalo médio entre as compras dela nos 12 meses antes do pedido; com até 10 compras na categoria nesse período, o intervalo geral do lojista (D16h revista).
  - **Categorias de produto** (D16s): pneus de passeio e camionete; pneus de moto; pneus de carga; pneus agrícolas e fora de estrada; câmaras, protetores e acessórios de pneu; rodas; peças e itens de reposição rápida; peças de reposição lenta.
- **Categoria da nota:**

| Nota | Fração do valor máximo |
|---|---|
| 80 a 100 | 100% |
| 60 a 79 | 75% |
| 50 a 59 | 50% |
| 40 a 49 | 25% |
| 0 a 39 | 0 (recusar) |

- **Sem alerta e com histórico (D16v):** a categoria de 100% começa na nota **70**, e não em 80. Vale para o lojista que não é novo na distribuidora e não tem nenhum alerta (red flag):
  - nenhuma regra dura batida ou sem dado (seção 2);
  - nenhum critério de importância alta ou média em "ruim", inclusive por dado faltando que pesa contra;
  - nenhum sinal de fraude (seção 7).
  "Ruim" só num critério de importância baixa (tendência, pedido ÷ mesmo mês, idade do CNPJ, crescimento depois de créditos) não é alerta. Os outros cortes não mudam.
- **Teto de um pagamento** = valor máximo × fração × 0,8 se o momento da economia é ruim (seção 4a). **Teto** = o teto de um pagamento × o multiplicador do nível de confiança, sem passar da parcela máxima × as parcelas do nível (seção 4b, D29). **Valor permitido** = teto − (saldo devedor na Robbin + limites dados e não usados).
  - **Limites dados e não usados:** os limites do lojista na Robbin com qualquer fornecedor; o limite congelado não conta (D16v).
  - **Sem histórico para o valor:** novo na distribuidora, ou sem compras nos 12 meses antes do pedido; vale a seção 5 (D16v).
- **Decisão pelo valor:** pedido até o permitido, aprovar; acima, aprovar uma parte (o permitido); permitido zero ou negativo, recusar. O valor concedido é pago nas parcelas do nível (seção 4b).
- **Receita estimada** (só para o parecer): compras mensais × 1,428, pela margem do setor de 42,8% (IBGE, premissa P3).

## 4a. Momento da economia (D16q)

Se pelo menos um indicador nacional estiver ruim na data do pedido, o teto é multiplicado por 0,8 (não acumula; a nota não muda):
- vendas do varejo de veículos, motos, partes e peças no Brasil (IBGE) caíram 5% ou mais em 12 meses;
- a Selic está 2 pontos ou mais acima da de 12 meses antes;
- a inadimplência do crédito às empresas (Banco Central) está 1 ponto ou mais acima da de 12 meses antes.

Séries públicas e reais. As mensais (vendas e inadimplência) são lidas no mês que fica 3 meses antes do pedido, porque só saem semanas depois; a Selic, na data do pedido (D16u). Nada ligado à geografia entra.

## 4b. Parcelas e nível de confiança (D29)

O crédito sai em parcelas mensais, casadas com o giro: cada parcela cabe no que a loja gera num mês. **Parcelar não é emprestar muito mais:** o número de parcelas diz como o pagamento se espalha no tempo, e o total cresce com a confiança, pouco. **Ninguém recebe menos que antes das parcelas:** o total de qualquer nível é pelo menos o teto de um pagamento (seção 4).

- **Nível de confiança**, pela categoria final (depois do degrau da IA) e pelos alertas (seção 4, D16v):

| Nível | Quem | Parcelas (vencimentos) | Multiplicador do teto de um pagamento |
|---|---|---|---|
| Alta | categoria de 100% e sem alerta | 4 (30, 60, 90 e 120 dias) | 2 |
| Média | 100% com alerta, 75% ou 50% | 3 (30, 60 e 90 dias) | 1,5 |
| Baixa | 25%, ou lojista novo na distribuidora em qualquer categoria | 2 (30 e 60 dias) | 1 |
| Pagamento único | qualquer sinal de fraude batido (seção 7) | 1, no prazo máximo (seção 6) | 1 |

- A categoria de recusa (0) não tem nível.
- **Parcela máxima** = o menor entre uma reposição (o valor máximo) e a margem do mês (compras mensais × 42,8%, P3), × a fração da categoria, × 0,8 se o momento é ruim. Nunca fica abaixo do teto de um pagamento ÷ as parcelas do nível: com giro lento, a margem do mês não deixa o total cair abaixo do de antes.
- **Teto** = o teto de um pagamento × o multiplicador do nível, sem passar da parcela máxima × as parcelas do nível. No pagamento único, a parcela máxima não limita.
- **Nenhum multiplicador abaixo de 1:** a baixa e o pagamento único ficam com o mesmo total de antes das parcelas; só a alta e a média recebem mais.
- **Cronograma:** sempre o número de parcelas do nível, todas iguais; os centavos que sobram vão um em cada parcela, a partir da primeira. A última vence no máximo em 120 dias (P12). O prazo pedido não limita o cronograma; ele continua só no critério "prazo pedido × ciclo" (D16d).
- **Na baixa, com a liberação em partes:** uma parcela por parte. Metade liberada agora e paga em 30 dias; a outra metade liberada depois desse pagamento em dia e paga em 60 dias.
- **A IA não escolhe parcelas:** se ela sobe ou desce uma categoria, o nível e as parcelas mudam junto.
- **Exemplo** (categoria 100%, momento normal, sem saldo, compras mensais de R$ 10.000, ciclo de meio mês): teto de um pagamento R$ 5.000; parcela máxima R$ 4.280; na alta, teto R$ 10.000, e um pedido desse valor sai em 4 parcelas de R$ 2.500.

## 5. O lojista sem histórico com a distribuidora (D16e, D16g, D16h)

- **Negócios parecidos:** lojistas do mesmo tipo, na base inteira, sem região, com histórico até a data do pedido. São precisos pelo menos 10; com menos, o pedido vai para o analista.
- **Tipos de lojista (D16t):** serviço de pneus (borracharia e reformadora); revenda de pneus e rodas; autopeças; oficina e centro automotivo. Lojas e oficinas de motos entram pelo que fazem mais.
- Por categoria: mediana das compras mensais dos parecidos, com **desconto de 50%**, e mediana do intervalo entre compras.
- **Mistura de produtos:** a do pedido, mas o máximo nunca passa o que daria a mistura típica dos parecidos. Sem os produtos no pedido, vale a mistura dos parecidos.

## 6. Condições e prazo (D16f)

- **Liberação em partes:** metade agora, o resto depois do primeiro pagamento em dia. Obrigatória para o lojista sem histórico com a distribuidora e para a categoria de 25%. Na baixa, cada parte é uma parcela (seção 4b).
- **Escada de limite:** se o crédito mais recente do lojista foi um degrau, o valor permitido não passa de 1,5 vez o último crédito com todas as parcelas pagas até o vencimento. Se nenhum foi pago assim, não há teto da escada: o risco fica com o histórico na Robbin e a exposição (D16v).
- O Python põe as obrigatórias; a IA pode acrescentar outra da lista, nunca tirar. Garantias não são usadas (D16c).
- **Prazo:** o cronograma de parcelas do nível (seção 4b, D29). Se o lojista não aceita a condição, o crédito não é tomado (D16r).
- **Prazo máximo, só no pagamento único** (sinal de fraude): ciclo efetivo (valor máximo ÷ compras mensais) + 15 dias, até 90 dias. Pedido com prazo maior sai com o prazo máximo.

## 7. Sinais de fraude

Sem pontos. Cada um vai ao agente de Fraude como fato calculado pelo Python (sem escada para outro modelo, C13b revista). Qualquer sinal batido leva o crédito ao pagamento único, com o teto da baixa (seção 4b, D29):

- troca de sócio há menos de 12 meses; pedido acima de 2× a compra média mensal; sócio relevante com empresa anterior fechada devendo;
- nenhuma atividade do CNPJ é do setor, e ele compra da distribuidora; razão social, endereço, atividade ou capital alterados nos 6 meses antes; compras de 12 meses acima do teto do regime (MEI ou Simples) que valia na data do pedido (D16i, D16v; os valores por vigência, conferidos na Lei Complementar 123/2006 e nas que a alteraram, estão em `semantica/politica.yml`);
- 6 meses ou mais sem comprar; mais da metade do pedido em categorias nunca compradas; endereço de entrega nunca usado, comparado pelo CEP (D16k);
- sócio, telefone ou conta bancária em comum com lojista em atraso grave ou inadimplência (D16o);
- na conversa, um fato declarado que a base desmente (D16r), de uma lista fechada de três, marcada pela camada de entrada com o trecho e conferida pelo Python contra a base na data do pedido:
  - **tempo de cliente:** o afirmado passa o tempo de relacionamento em mais de 6 meses, ou ele se diz cliente e a base não tem compra;
  - **pagamento em dia:** nos 12 meses antes do pedido, menos de 80% pago em dia ou atraso de 30 dias ou mais (os cortes do "ruim" dos critérios de pagamento);
  - **compras por mês na distribuidora:** o afirmado passa 1,5 vez a compra média mensal, ou a base não tem compra nos 12 meses.

## 8. Sinais à IA

Sem pontos. A IA recebe o fato e pode subir ou descer uma categoria, com justificativa:

- **a favor:** sócio relevante com outra empresa do setor há 3 anos ou mais, ativa ou fechada sem dívida (D16j);
- **contra:** devoluções e garantias acima de 10% das compras; folga de pagamento dos 3 meses 5 dias ou mais menor que a de 12 meses; renegociação ou boleto reemitido em 12 meses; 3 ou mais consultas de outros credores em 30 dias; vendedor que trouxe o cliente com 20% ou mais dos clientes em atraso grave ou inadimplência, com 10 ou mais clientes (D16k, D16l, D16p);
- **fraco, do texto:** urgência por giro ou por aperto (D14).

## 9. O que é declarado (D16a, D16p, D16r)

- O declarado pelo vendedor conta a favor com peso menor que o dado da base (metade do peso, D16v) e nunca aumenta o valor máximo.
- Deixa de contar a favor quando o vendedor tem 10 ou mais pedidos e 30% ou mais deles desmentidos pela base, ou quando há contradição com a base neste pedido.

## 10. Casos de borda e autorização (D16m)

- **Borda:** nota a 5 pontos ou menos de um corte; nota baixa por falta de histórico; ou categoria de recusa com saída possível.
- Na borda, pede-se ao lojista, pelo vendedor, que autorize: recebíveis de cartão, dívida no sistema financeiro (SCR), Open Finance e notas fiscais de entrada. A análise espera até 4 horas (hoje a espera está desligada e o "sem resposta" acontece na hora, D3 revista).
- Com os dados, entram os três critérios da seção 3, e a nota é recalculada. Sem resposta ou sem autorização, a análise segue, e a falta não pesa.

## 11. Quando falta um dado (D15)

| Dado | O que acontece |
|---|---|
| Registro de créditos da Robbin não consultado | mandar para analista |
| Dado de regra dura (situação do CNPJ, negativação ou protesto) | mandar para analista |
| Outros dados de cadastro e bureau (idade do CNPJ, sócios, atividades, alterações, score, consultas, CPF) | pesa contra: critério vale −1 × peso; sinal conta como se tivesse batido |
| Menos de 10 negócios parecidos (lojista sem histórico) | mandar para analista |
| Valor ou prazo do pedido | pedir dado |
| Produtos e endereço de entrega do pedido, dados autorizados, ligações entre lojistas, dependência, séries da economia | neutro |
| Dados da própria distribuidora (compras, pagamentos, devoluções, renegociações, vendedores) | não ocorre: a ausência é "sem histórico" (não se aplica) |

## 12. Parâmetros

| Parâmetro | Valor | Decisão |
|---|---|---|
| Desconto sobre a mediana dos parecidos | 50% | D16g |
| Mínimo de negócios parecidos | 10 | D16g |
| Escada de limite | 1,5× o último crédito pago em dia | D16g |
| Prazo: folga sobre o ciclo e teto | 15 dias; 90 dias (só no pagamento único) | D16f, D29 |
| Parcelas: intervalo e prazo mais longo | 30 dias; 120 dias | D29, P12 |
| Parcelas e multiplicador do teto: alta | 4; 2× | D29 |
| Parcelas e multiplicador do teto: média | 3; 1,5× | D29 |
| Parcelas e multiplicador do teto: baixa | 2; 1× | D29 |
| Multiplicador do teto no pagamento único | 1× | D29 |
| Margem do setor | 42,8% | D16h, P3 |
| Desconto no teto em momento ruim | 0,8 | D16q |
| Distância de um corte para o caso de borda | 5 pontos | C13b, D16m |
| Sócio relevante | administrador ou 20% do capital | D16d |
| Compras mínimas numa categoria para o ciclo próprio | 11 nos 12 meses antes do pedido (até 10, o intervalo geral do lojista) | D16h |
| Tolerância de pagamento em dia com a distribuidora | 3 dias depois do vencimento | D16v |
| Peso da dependência declarada | metade do peso (×1) | D16v |
| Nota para 100% sem alerta, com histórico | 70 (os demais: 80) | D16v |
| Contradição: tempo de cliente | 6 meses acima do tempo de relacionamento | D16r |
| Contradição: compras por mês na distribuidora | 1,5× a compra média mensal | D16r |

## 13. O que não entra, por enquanto

Garantias (aval, recebíveis, seguro); eventos regionais, calendário e qualquer região (D16q); presença física e digital; capital social; grupo de empresas; forma de pagar; finalidade que muda e resposta vaga na conversa. As ideias com potencial estão em `docs/ideias.md`.
