# Robbinho: como o programa funciona

Este guia explica o Robbinho sem pedir que se leia o código: o que ele faz, como as partes se ligam, por onde passa uma análise, quem decide cada coisa e como o método é medido. Os números estão em [`resultados.md`](resultados.md), gerado pelo Python a partir das análises gravadas. As escolhas, cada uma com o motivo, estão em [`decisoes.md`](decisoes.md), e os códigos entre parênteses (D16a, C27...) apontam para lá. Uma versão curta, com os mapas do programa, está em [`Robbinho_guia_simplificado.pdf`](../Robbinho_guia_simplificado.pdf), na raiz do repositório.

## 1. O que o programa faz

Uma distribuidora de autopeças e pneus vende a prazo para lojistas pequenos, e uma fintech dá o crédito. A régua automática aprova na hora quem já é pré-aprovado. Este programa cuida da **exceção**: o lojista que a régua não resolve e que pede crédito rápido para repor o estoque. Quem escreve o pedido é o vendedor da distribuidora, pelo WhatsApp (D10).

A primeira pergunta é **por que o lojista não estava pré-aprovado**. São quatro motivos, e cada um leva a um caminho diferente:
- **cliente novo:** pouco histórico; o que o vendedor declara conta, com peso menor (D16a);
- **dado faltando:** o programa pergunta o que falta, em vez de adivinhar;
- **logo abaixo do corte:** a conta quase aprovou; a IA olha o que a conta não vê;
- **motivo grave:** um sinal forte contra, que pede cuidado ou recusa.

A saída é uma decisão (aprovar, aprovar uma parte, aprovar com condição, pedir dado, mandar para o analista ou recusar), com o valor e as parcelas. Ela vem com um parecer interno que explica o porquê, e com a mensagem ao vendedor, que diz só o que ele precisa para agir (D13).

## 2. As partes e como se ligam

```mermaid
flowchart LR
    base["Base em CSV, feita fora deste repositório"]

    subgraph prep["Preparação, uma vez por versão da base"]
        perfil["Perfil da base, pelo Python"]
        depara["De-para: preenchedor e revisor de IA"]
        aplicar["Aplicação e conferência, pelo Python"]
    end

    subgraph dbx["Databricks"]
        pouso["Pouso"]
        bronze["Bronze: a base intocada"]
        prata["Prata, com quarentena e expectativas"]
        ouro["Ouro: só dados, sem contas"]
    end

    subgraph prog["Programa em Python, no computador"]
        copia["Cópia local do ouro"]
        motor["Motor: ficha, métricas, nota, valor e parcelas"]
        fluxo["Fluxo: estados, travas, parecer e trilha"]
        agentes["Agentes de IA"]
        porta["Porta de IA"]
    end

    subgraph prov["Provedores de IA"]
        api["API da Anthropic"]
        cc["Claude Code, só em dev e staging"]
        sim["Simulado, só em dev"]
    end

    saidas["Saídas, trilha e telemetria"]

    base --> perfil --> depara --> aplicar
    base --> pouso
    aplicar --> pouso
    pouso --> bronze --> prata --> ouro
    ouro --> copia --> motor --> fluxo
    fluxo <--> agentes
    agentes --> porta
    depara --> porta
    porta --> api
    porta --> cc
    porta --> sim
    fluxo --> saidas
    porta --> saidas
```

Cada parte, em uma frase:
- **A base** chega em CSV, no padrão de quem a fez, e não vem neste repositório: os dados são fictícios e foram feitos fora dele, para não enviesar o produto (D26).
- **A preparação** roda uma vez por versão da base. O Python faz o perfil das colunas, e uma IA propõe um **de-para**: como cada coluna da base vira um campo do formato interno, com operações de uma lista fechada (a IA nunca escreve SQL nem valor). Uma segunda IA, de outro modelo, revisa e só aponta. O Python aplica o de-para a todas as linhas e confere o resultado.
- **O Databricks** guarda só os dados, em camadas (o medalhão): o pouso recebe os arquivos, o bronze guarda a base como chegou, a prata traz os dados no formato interno e separa o que não passa nas expectativas de qualidade (a quarentena), e o ouro junta o que a análise lê (C20, C22, C28).
- **A cópia local do ouro** é baixada depois de cada preparação e marcada com a impressão digital da base. As análises leem essa cópia; se a base mudou, elas param e pedem uma preparação nova (C24, C25).
- **O motor** monta a ficha do lojista com o que se sabia até a data do pedido, calcula as métricas, a nota, a categoria, o valor permitido e as parcelas. Só ele faz contas.
- **O fluxo** leva a análise de estado em estado, chama os agentes, aplica as travas, monta o parecer e grava a trilha.
- **A porta de IA** é o único caminho até um provedor. O resto do programa não sabe qual provedor respondeu.
- **As saídas** guardam cada análise inteira, e a telemetria guarda cada chamada de IA (provedor, modelo, tokens, custo, tempo).

## 3. O fluxo de uma análise

```mermaid
flowchart TD
    rec["Pedido recebido"] --> ficha["Ficha montada com a base, até a data do pedido"]
    ficha --> met["Métricas e nota, pelo Python"]
    met --> reg{"Regras: qual caminho?"}
    reg -->|"regra dura bate"| par["Parecer, montado pelo Python"]
    reg -->|"analista ou pedir dado"| par
    reg -->|"falta ler a conversa"| ent["Entrada: a IA lê a conversa do vendedor"]
    ent --> met
    ent -.->|"campo que a conversa não traz"| falta["FALTA_DADO: pergunta ao vendedor"]
    falta -.-> met
    reg -->|"segue para a IA"| limp["Limpeza: tira do texto o que não pode pesar"]
    limp --> tri["Triagem: por que não estava pré-aprovado"]
    tri --> tres["Fraude, Risco e Comercial, ao mesmo tempo"]
    tres --> dec["Decisor"]
    dec --> trav["Travas, pelo Python"]
    trav --> juiz["Juiz: aponta, não muda nada"]
    juiz --> par
    par --> grav["Gravado: decisão, parcelas, trilha e mensagem ao vendedor"]
    espera["AGUARDANDO_IA: sem provedor, a análise espera e retoma do mesmo ponto"]
```

O caminho, passo a passo (os estados estão em `fluxo/estados.py`):
1. **Ficha, métricas e regras, sem IA.** O Python monta a ficha só com a base e confere as regras duras. Se uma bate (por exemplo, um pagamento vencido e não pago com a fintech, D23), a análise termina ali, sem nenhuma chamada de IA (C30).
2. **Entrada (porta A).** Se a base deixou algo vazio (valor, prazo, produtos, compras declaradas), uma IA lê a conversa do vendedor e preenche cada campo com o trecho de onde tirou. O Python confere o trecho e o tipo, e outra IA confere o sentido. O que a conversa não traz vira pergunta ao vendedor (FALTA_DADO), nunca palpite. Com a ficha completa, as métricas e as regras rodam de novo.
3. **Limpeza.** Uma IA tira do texto livre o que não pode pesar na decisão (nome de pessoa, religião, idade, família e os outros atributos da D17) e grava o que tirou.
4. **Agentes.** A Triagem diz o motivo de não estar pré-aprovado. Depois, Fraude, Risco e Comercial rodam ao mesmo tempo, cada um com o seu parecer.
5. **Decisor.** Ele recebe a nota do Python, os pareceres e as **bandeiras**: a lista, feita pelo Python, do que a nota não viu (sinais de fraude, a experiência no setor, uma compra fora do normal). Ele responde cada bandeira e pode subir ou descer **uma** categoria, propor um valor menor ou mandar para o analista (D27).
6. **Travas.** O Python aplica o que a IA não passa: o valor final é o menor entre a proposta e o permitido, dividido nas parcelas do nível de confiança, e a regra dura sempre vence (D16e, D29). Um número que a IA cite e que não esteja na trilha é pego e pedido de novo (C32).
7. **Juiz.** Outro modelo lê o parecer e aponta incoerências, termos fora da camada semântica e falhas da limpeza. Ele não muda a decisão; o Python marca a análise para revisão quando um ponto poderia mudá-la (C1, D28).
8. **Parecer e gravação.** O Python monta o parecer interno e a mensagem ao vendedor a partir da trilha (C31). A trilha guarda o que cada etapa recebeu e respondeu, e o tempo.

Dois estados de espera valem em qualquer ponto com IA:
- **AGUARDANDO_IA:** nenhum provedor respondeu, ou o orçamento da rodada acabou. O vendedor recebe "em análise", e a análise retoma do ponto em que parou (D25).
- **FALTA_DADO:** a análise precisa de um dado do vendedor. A espera pela resposta está desligada hoje: as perguntas ficam na trilha e a análise segue na hora como "sem resposta" (D3; o [README](../README.md) diz como religar).

Há ainda um passo para o comprovante de pagamento: em produção, quando a base pode estar velha e há um pagamento vencendo na janela, a IA lê o comprovante (D22).

## 4. Quem decide o quê

| O quê | Quem | Como |
|---|---|---|
| Regra dura (recusa automática) | Python | Antes de qualquer IA; a IA não passa por cima (C30) |
| Nota e categoria de partida (100%, 75%, 50%, 25% ou 0 do valor máximo) | Python | Pesos fixos da política (D16a, D16e) |
| Valor permitido, nível de confiança e parcelas | Python | Parcelas mensais casadas com o giro dos produtos (D29); a IA não escolhe parcelas |
| Ler a conversa do vendedor | IA (entrada) | Cada campo com o trecho; o Python confere (D26) |
| Tirar o que não pode pesar | IA (limpeza) | Grava o que tirou; o juiz confere (D17) |
| Motivo de não estar pré-aprovado | IA (Triagem) | Escolhe entre os quatro motivos |
| Subir ou descer uma categoria, propor valor menor | IA (Decisor) | Só pelo que a nota não viu, com a justificativa na trilha (D27) |
| Recusar | IA, só citando um fato do Python | Sem fato, o caso vai ao analista (D16a) |
| Valor final | Python | O menor entre a proposta da IA e o permitido |
| Parecer e mensagem ao vendedor | Python | Montados da trilha; o motivo não vai ao vendedor (C31, D13) |
| Conferir o parecer | IA (juiz) | Aponta; quem decide é o dono da política (C1) |
| Marcar para revisão | Python | Pelos três casos da D28 |

Em uma frase: **os números saem só do Python**, e a IA lê, explica e ajusta a decisão na borda, dentro de travas que ela não passa.

## 5. IA independente de provedor

- **A porta.** O programa só fala com `ia/porta.py`. Cada provedor tem um adaptador em `ia/adaptadores/`, e só esses arquivos importam o pacote de um provedor (um teste confere). Acrescentar outro provedor pede um arquivo novo e uma linha de configuração (plano, 12.1).
- **Rotas por nível de tarefa.** A configuração dá, para cada nível, a lista ordenada de (provedor, modelo):
  - **leve** (entrada, limpeza, Comercial): Haiku, com o Sonnet de reserva;
  - **pesado** (Triagem, Fraude, Risco, Decisor, comprovante): Sonnet, sem reserva;
  - **juiz e revisor da base:** Opus, outro modelo que o dos agentes.
- **Troca só por erro.** O programa passa à reserva por falha, tempo esgotado, resposta fora do esquema duas vezes, cota ou cobrança; nunca por achar que outro modelo decidiria melhor (C6).
- **Sem IA, o pedido espera.** Não há modo de decidir sem IA. Só a regra dura que bate decide; o resto espera em AGUARDANDO_IA, e nada é aprovado por falta de IA (D25).
- **Respostas validadas.** Toda resposta vem num esquema e é conferida pelo `pydantic`, com esquemas que os provedores aceitam em comum.
- **Sem cache de respostas.** Cada pedido roda o fluxo inteiro e grava a sua saída; nada é sobrescrito (C2).
- **Tetos.** US$ 0,70 e 15 chamadas por análise; US$ 56 e 1.200 chamadas por rodada (D3).
- **Três provedores hoje:**
  - a API da Anthropic, o único liberado para produção;
  - o Claude Code, com os mesmos modelos pela assinatura, em desenvolvimento e no ensaio (C27);
  - um simulado sem IA, só para conferir o encanamento (C26).

## 6. Como se mede

A base não traz o que aconteceu depois de cada pedido (D9): não se sabe quem pagou. Por isso, o case **não mede se o método acerta o risco**. Ele mede o que não depende do depois (D24):
- **As conferências, em todas as análises:** nenhuma trava contornada, nenhum número fora da trilha, a trilha completa, as parcelas dentro da política e a mensagem ao vendedor sem o motivo.
- **A estabilidade:** a mesma ficha, rodada 3 vezes, dá a mesma decisão e a mesma categoria? Ela é medida em 12 fichas: 8 dos casos-chave e 4 sorteadas fora deles (D21).
- **O que a IA acrescenta:** cada ficha decidida só com as regras, no modo de medição, comparada com a decisão com IA (D25).
- **Os indicadores da hora da decisão:** decisões por caminho e por tipo de lojista, valor concedido, níveis de confiança, quanto a parcela pesa nas compras do mês, o juiz, a limpeza, o tempo e o custo.

**"O método funciona"** quando a estabilidade é de pelo menos 90%, nenhuma trava é contornada, nenhum número fica fora da trilha e a trilha está completa em todas as análises (D21).

**Onde se mede.** Os 80 pedidos do ambiente de ensaio (staging) rodaram com IA. Entre eles, 20 **casos-chave** foram escolhidos por cobrirem cada situação difícil (sinal de fraude, caso de borda, lojista novo, compra extraordinária...): eles escolhem as fichas da estabilidade e ficam marcados no relatório (D18). Não há gabarito feito à mão (D18).

**O resultado** está em [`resultados.md`](resultados.md): os 80 pedidos e as 104 execuções passaram em todas as conferências, a estabilidade nas 12 fichas foi de 94,4%, e "o método funciona" deu sim. O relatório diz quantas execuções vieram da API e quantas do Claude Code.

**Os indicadores de depois** ficam desenhados para produção, com fórmula, janela e fonte na camada semântica (`semantica/indicadores.yml`), e sem código, porque não há dado com que testá-los (D24). São dez:
- inadimplência por safra e por nível de confiança e parcela;
- primeiro pagamento não feito, um sinal cedo de fraude;
- perda esperada × perda realizada, por categoria e por nível;
- recorrência: o lojista com crédito voltou a comprar, e quanto a mais que lojistas parecidos sem crédito;
- deixou de ser exceção: passou a ser pré-aprovado depois;
- rentabilidade;
- reversão pelo analista e concordância com o dono da política;
- mudança do perfil dos pedidos.

Em produção, eles sairiam do registro de pagamentos, por safra mensal, em janelas de 30 dias a 12 meses depois da concessão. Esse é o desenho para a segunda pergunta do case: **como saber depois se o método funciona**. O erro de recusar não é medido nem em produção, porque medir pediria aprovar de propósito quem o método recusou (D20).

## 7. Arquitetura-alvo

O case usa o Databricks de verdade, numa conta gratuita, para os dados, e um programa em Python no computador para a análise. A tabela mostra como cada peça cresceria numa empresa (plano, seções 7 e 12).

| Peça | No case | Em produção |
|---|---|---|
| Medalhão e ambientes | Databricks Free Edition, com os catálogos `dev`, `staging` e `prod` | Um espaço de trabalho por ambiente; só contas de serviço escrevem em produção |
| Pipeline e qualidade | Pipeline declarativa do Lakeflow, em SQL, com expectativas e quarentena | A mesma, com monitoramento contínuo e alertas |
| Leitura dos dados pela análise | Cópia local do ouro, marcada com a versão da base | Banco operacional em tempo real, com o histórico atualizado aos poucos (plano, 12.12) |
| Camada semântica | Arquivos `semantica/*.yml`, com as contas no Python | Metric views, se as contas passarem para a plataforma |
| Porta de IA | `ia/porta.py`, com adaptadores e a lista de provedores | Gateway de IA com vários provedores e divisão de tráfego |
| Orçamento e limites | Na memória do programa, com trava (C4) | Redis ou os limites do gateway |
| Registro das chamadas | `saidas/telemetria.jsonl` | Tabelas de inferência e rastros do MLflow |
| Juiz e avaliação | O juiz aponta, o dono da política decide; avaliação em staging | Avaliação contínua sobre uma amostra do tráfego |
| Várias análises | Threads da biblioteca padrão, várias análises ao mesmo tempo (C5) | Fila de trabalhos e workers, com disjuntor no gateway |

## 8. O comitê simulado

O projeto foi organizado como um comitê de papéis, cada um com o que entrega e o que pode vetar: dono do negócio e da política, especialista de crédito B2B, engenharia de analytics, engenharia de dados, análise de dados, ciência de dados, engenharia de IA, engenharia de software e risco de modelo (plano, seção 1). **Esses papéis foram simulados com IA** (C14), menos o de dono do negócio e da política: a política de crédito, os critérios, os pesos e os cortes foram decididos pelo dono dela. A separação em papéis serviu para que nenhuma etapa fosse pulada, e não deve ser lida como revisão humana.

## 9. Limitações

- **Não mede o acerto do risco.** Sem desfecho na base, não se sabe se quem recebeu crédito pagou (D9, D24). Os pesos da nota são o julgamento do dono da política escrito em números, sem calibragem (D16a). O erro de recusar não é medido (D20).
- **O conjunto é o de desenvolvimento.** Os 80 pedidos de staging são do conjunto em que o programa foi ajustado (D8). A rodada no conjunto de demonstração, nunca visto, ficou para depois (D8 revista; plano, 12.14).
- **Duas origens.** As análises vêm da API e do Claude Code, com os mesmos modelos e o mesmo fluxo (C27). Pelo Claude Code, o custo é o equivalente na API e o tempo inclui a fila da assinatura.
- **A estabilidade é medida em 12 fichas,** o que é pouco. A conta foi revista depois do primeiro resultado; os dois números estão na D21.
- **A base é fictícia** e foi feita fora deste repositório. Ela não traz pares gêmeos, e por isso a conferência de que um atributo proibido não pesou (D17) não foi medida.
- **Um provedor só.** A independência de provedor está no desenho e nos testes, mas só há o adaptador da Anthropic (C11, D1, D6). O juiz é de outro modelo, mas do mesmo provedor.
- **O juiz varia:** ele não acha os mesmos pontos a cada passada (D28).
- **Pontos de política ainda abertos,** vistos nos resultados:
  - uma subida de categoria pode vir de um parecer só (a ficha que mais variou subiu pela experiência no setor numa das três execuções);
  - a liberação em partes ainda não tem regra para o pagamento único (o juiz apontou na conferência das parcelas).
