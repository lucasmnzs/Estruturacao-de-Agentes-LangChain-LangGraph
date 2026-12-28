# As regras da loja

> **Aviso.** Este projeto usa regras fictícias e simplificadas, só para estudo e demonstração. Elas **não representam a lei brasileira de defesa do
> consumidor** e não servem como orientação jurídica. Uma loja de verdade precisa seguir a lei.

São 21 regras. O arquivo que o programa lê é [`loja/regras.json`](loja/regras.json). Uma regra vale para todas as outras: **devolução acima de R$ 500 é decidida
por uma pessoa**.

## Quando falta informação

| Regra | Situação | O que a loja faz |
|---|---|---|
| **R0** | O cliente não informou o número do pedido | Pede o número |
| **R16** | O número informado não existe | Pede para conferir o número |
| **R15** | Não está claro qual é o problema | Pergunta o que aconteceu |

## O produto chegou

| Regra | Situação | Prazo, desde a entrega | O que a loja faz |
|---|---|---|---|
| **R1** | Defeito | Até 30 dias | Troca ou devolve tudo, com o frete: o cliente escolhe |
| **R2** | Defeito | Mais de 30 dias | Nega |
| **R11** | O próprio cliente causou o dano e contou isso | Qualquer prazo | Nega |
| **R3** | Desistência | Até 7 dias | Devolve o valor do produto, sem o frete |
| **R4** | Desistência | Mais de 7 dias | Nega |
| **R7** | Produto errado, ou faltando uma peça | Até 30 dias | Troca pelo produto certo e completo |
| **R8** | Produto errado, ou faltando uma peça | Mais de 30 dias | Nega |

## O produto não chegou

| Regra | Situação | O que a loja faz |
|---|---|---|
| **R20** | Ainda dentro do prazo de entrega | Pede para aguardar |
| **R6** | De 1 a 5 dias de atraso | Nega por enquanto e pede para aguardar |
| **R5** | Mais de 5 dias de atraso | Devolve tudo, com o frete |
| **R12** | O cliente desistiu, e o pedido está dentro do prazo | Cancela e devolve tudo, com o frete |
| **R14** | Só uma parte do pedido chegou | Devolve o valor do item que falta |
| **R19** | O sistema diz "entregue", e o cliente diz que não recebeu | Passa para uma pessoa |

## Dinheiro

| Regra | Situação | O que a loja faz |
|---|---|---|
| **R9** | Duas cobranças valendo no sistema | Devolve uma |
| **R10** | Só uma cobrança valendo. Cobrança já estornada ou ainda não confirmada não conta | Nega |
| **R13** | Pedido cancelado, com o dinheiro ainda não devolvido | Devolve tudo |
| **R17** | O dinheiro do pedido já foi devolvido | Nega, para não devolver duas vezes |

## Mais de um problema

| Regra | Situação | O que a loja faz |
|---|---|---|
| **R18** | Dois ou mais problemas diferentes, sem solução | Passa para uma pessoa |

## Quem decide o quê

- **Os agentes** leem a mensagem, entendem o motivo, separam as regras do assunto e propõem a decisão.
- **O código** faz as contas: conta os dias (corridos, com o último dia incluído), consulta a situação do pedido e barra a regra que os números não
  permitem. Ele não escolhe a regra pelo motivo: isso é trabalho dos agentes.
- **A palavra do cliente e o sistema:** em datas, valores e cobranças, vale o sistema. Sobre o que aconteceu com o produto, vale o que o cliente conta.
- **Desistência com o pedido atrasado:** vale a regra do atraso (R5 ou R6), e não a R12. Assim, a resposta não muda conforme a palavra que o cliente usa.
- **Situação que nenhuma regra prevê:** uma pessoa decide.

## De onde vieram

As regras R0 a R10 são da versão 1. As R11 a R20 são da versão 2: nasceram de um teste do Lucas, que contou ter quebrado o próprio monitor, e da revisão de
um amigo dele, que apontou as lacunas de cancelamento, entrega parcial, cobrança estornada e mensagem pouco clara.
