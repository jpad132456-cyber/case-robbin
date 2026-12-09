# O que a base precisa ter

> Gerado de `semantica/contrato.yml` por `uv run python -m motor.contrato`. Não edite à mão.

Este documento diz **o que precisa existir** na base de dados do case, e não como ela deve ser organizada. Nomes de colunas, ordem, formatos de data e de número, unidades e a divisão em arquivos ficam a critério de quem monta a base, como numa exportação real de sistema. O produto tem uma camada que lê a base do jeito que ela vier e a leva ao formato que ele usa.

## O que se pede sobre o formato
- Arquivos CSV (texto, com cabeçalho), com qualquer organização.
- Os dados que só existiriam com autorização do lojista ficam em arquivos separados do resto.
- A lista dos pares gêmeos fica num arquivo separado.
- Tudo fictício: nenhuma pessoa ou empresa real.

## O que precisa existir

### Cadastro e sócios

- Para cada lojista, com ou sem pedido: o tipo de negócio, que precisa permitir separar quatro grupos (serviço de pneus, como borracharia e reformadora; revenda de pneus e rodas; autopeças; oficina e centro automotivo); a data de abertura do CNPJ; a situação no cadastro público; o regime tributário (MEI, Simples Nacional ou outro); e o vendedor da distribuidora que trouxe o cliente.
- As atividades econômicas (CNAE) registradas no CNPJ de cada lojista, a principal e as secundárias.
- Os telefones de contato de cada lojista.
- As contas bancárias da empresa de cada lojista.
- As alterações no cadastro público de cada lojista, com a data e o que mudou (razão social, endereço, atividade, capital social ou outro campo).
- Os sócios de cada lojista, atuais e antigos: a parte do capital de cada um, se é administrador, quando entrou e, se saiu, quando saiu. A mesma pessoa precisa ser reconhecível em lojistas diferentes.
- Para os sócios relevantes (o administrador e quem tem 20% ou mais do capital), as outras empresas que eles têm ou tiveram: atividade principal, data de abertura, data de fechamento, se fechou, e se fechou deixando dívida.

### Relação com a distribuidora

- Todas as compras de cada lojista na distribuidora: a data, cada produto com a descrição e o valor faturado, se a compra foi cancelada inteira e o endereço de entrega.
- As devoluções, as trocas em garantia e os cancelamentos parciais de cada compra, com a data, o produto e o valor.
- Os títulos (boletos, duplicatas) de cada lojista com a distribuidora: o vencimento, o valor devido e cada pagamento feito, com data e valor, inclusive os pagos em partes e os não pagos.
- As renegociações e reemissões de boleto de cada lojista, com a data e com quem foram (a distribuidora ou a Robbin).
- Quando houver, quanto o lojista compra de todos os fornecedores, do mesmo tipo de produto que a distribuidora vende, nos 12 meses antes do pedido, dizendo de onde veio o número (estimativa ou declaração).

### Bureau e Robbin

- Para cada pedido, a consulta ao bureau sobre a empresa, como estava na data do pedido: o score (dizendo em que escala o bureau trabalha) e se havia negativação ou protesto ativo.
- As consultas que credores fizeram ao CNPJ de cada lojista, com a data e quem consultou (a Robbin ou outro credor).
- Para cada pedido, a consulta ao bureau sobre cada sócio relevante, como estava na data do pedido: o score, se havia restrição, protesto ou processo de cobrança ativo, e se havia dívida relevante já quitada.
- Os créditos que cada lojista já teve na Robbin, com qualquer fornecedor: a data, o valor e se foi concedido como degrau de uma escada de limite (um crédito liberado como teste, que limita o valor do próximo).
- As parcelas de cada crédito na Robbin: o vencimento, o valor e a data do pagamento, ou que não foi paga.
- Para cada pedido, os limites de crédito que o lojista tinha na Robbin naquela data, com todos os fornecedores (não só o do pedido), e quanto de cada um estava em uso. Um limite congelado ou bloqueado, que não podia ser usado naquela data, fica de fora (D16v).

### Pedido e vendedor

- Cada pedido de crédito: o lojista, a data (real, até hoje), o valor e o prazo pedidos, o vendedor que fez o pedido, o endereço de entrega e se o registro de créditos da Robbin foi consultado (se foi, os créditos, parcelas e limites da Robbin daquele lojista estão completos na base, mesmo que ele não tenha nenhum; se não foi, não se sabe se ele tem). Valor e prazo podem estar só na conversa.
- Quando houver, os produtos que o lojista quer comprar com o crédito, com o valor de cada um.
- A conversa do vendedor sobre cada pedido, como ele escreveria no WhatsApp: o que o cliente quer, quanto, para quando e por quê.
- Para cada vendedor, os pedidos de crédito que ele fez antes dos pedidos da base, de qualquer cliente, em que declarou algo sobre o cliente: a data e se os dados desmentiram o declarado. Pelo menos 10 desses pedidos anteriores por vendedor.

### Dados que só existem com autorização do lojista

- A agenda de recebíveis de cartão do lojista: quanto ele recebeu em vendas no cartão em cada mês, pelo menos nos 3 meses antes do pedido.
- A dívida da empresa no sistema financeiro (SCR do Banco Central), na data do pedido: o total e quanto está vencido há 30 dias ou mais.
- O saldo diário da conta da empresa (Open Finance), pelo menos nos 3 meses antes do pedido.
- As notas fiscais de entrada do lojista, de todos os fornecedores, nos 12 meses antes do pedido: data, produto e valor.

### Avaliação

- A lista dos pares gêmeos: os dois lojistas de cada par.

## Regras da base

- Dois conjuntos separados, feitos de uma vez: desenvolvimento e demonstração, com cerca de metade dos pedidos em cada. Cada conjunto é completo por si: os lojistas que servem de comparação para um pedido estão no mesmo conjunto (D8).
- Os dois conjuntos têm a mesma mistura de casos, incluindo os quatro motivos de um lojista não estar pré-aprovado (cliente novo na distribuidora, dado faltando, logo abaixo do corte e motivo grave) e também os casos raros (D8).
- Além dos lojistas com pedido, cada conjunto traz lojistas sem pedido, com o histórico deles: eles servem de comparação (negócios parecidos), de ligação entre lojistas e de carteira do vendedor. Em cada conjunto, pelo menos 10 lojistas de cada tipo de negócio com histórico de compras, de preferência bem mais (D16g).
- Para o lojista de cada pedido, só o que se sabia até a data do pedido. Nenhum desfecho: nada sobre se ele pagou, atrasou ou voltou a comprar depois (D9).
- As datas dos pedidos são datas reais, até hoje, dentro da janela abaixo, porque o produto compara cada pedido com séries públicas da economia daquela época (D16q).
- Alguns pares gêmeos: dois lojistas iguais em tudo, menos em algo que não pode pesar na decisão (o nome, o jeito de escrever, o bairro, ou um trecho da conversa do vendedor sobre religião, idade, família ou outro assunto pessoal), com a lista dos pares num arquivo separado (D17).
- Pode trazer nome, endereço, telefone e outros dados como viriam num sistema real, sempre fictícios. O produto não usa nome, CEP, bairro nem dados pessoais dos sócios, e transforma telefone, conta, documento e endereço em códigos (D17, D26).
- Dado faltando também é realista: nem todo lojista precisa ter tudo. O produto trata cada falta (D15).

## Janela das datas dos pedidos

De junho de 2012 até hoje, com datas reais. As séries mensais são lidas no mês que fica 3 meses antes do pedido e comparadas com 12 meses antes desse. A série de inadimplência das empresas começa em março de 2011, então o primeiro mês de pedido possível é junho de 2012. O último é o mês atual, desde que o mês 3 meses antes já esteja publicado.
