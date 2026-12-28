# Detalhamento: equipe de agentes da loja fictícia

Escrito em 27/12/2026. Substitui o plano antigo, que era sobre editais. Quatro provas já foram
feitas: a equipe acertou 56 de 60 na primeira, 51 de 60 na segunda, 94 de 135 na terceira e 115 de 135 na quarta. As duas últimas têm 21 regras. O que foi medido está nos diários da
[versão 1](diario/2026-12-27.md) e da [versão 2](diario/2026-12-28.md).

## 1. O problema

Uma loja online recebe reclamações: produto quebrado, atraso, arrependimento, cobrança errada. Para cada uma, alguém
precisa achar o pedido, achar a regra, decidir e responder.

- **Entra:** a mensagem do cliente.
- **Sai:** uma decisão, um valor, a regra usada e a resposta escrita.
- **Decisões possíveis:** reembolsar, trocar, negar, pedir informação ou encaminhar para uma pessoa.
- **Destino:** a resposta fica pronta, ou o caso vai para uma pessoa.

Loja, clientes, pedidos e regras são inventados. As [regras da loja](regras.md) são simplificadas e não servem como orientação jurídica.

## 2. A equipe

![Mapa da equipe](mapa-da-equipe.svg)

| Agente | Tipo | Recebe | Entrega | Quem confere | Quando para |
|---|---|---|---|---|---|
| **Coordenador** | Gestor | Mensagem do cliente | Motivo, número do pedido e tarefas | Código: formato e pedido existente | Ficha válida, ou falta informação |
| **Pedidos** | Executor | Número do pedido | Valor, datas e situação | Código: compara com o banco | Fatos encontrados, ou pedido inexistente |
| **Políticas** | Executor | Motivo e tarefa | Os códigos das regras do assunto | Código: a regra existe e os números combinam | Regras encontradas |
| **Atendente** | Executor | Fatos e regra | Decisão, valor e regra usada | Código, depois o supervisor | Proposta entregue |
| **Supervisor** | Gestor | Só a mensagem do cliente | O motivo que ele entendeu, com o trecho da mensagem que prova | Código: o trecho existe na mensagem? O motivo é o mesmo da proposta? | Os motivos batem, ou o desempate decide |

**Limites garantidos por código, não só por instrução:**

- O limite de R$ 500 e o de devoluções ficam no código, nunca só no texto do agente.
- No máximo **duas devoluções** por caso, somando as do código e as do supervisor.
- Acima de **R$ 500**, uma pessoa decide. O valor é inventado e pode mudar.
- O valor devolvido é exatamente o que a regra manda.
- Problema apontado sem trecho da mensagem não conta. "Vários problemas" só vale se a loja errou de duas formas diferentes.
- Se o supervisor entende outro motivo, o coordenador desempata sem saber de quem é cada leitura, duas vezes, com a ordem trocada. Sem acordo, uma pessoa decide, salvo
  quando um dos lados é mais seguro.
- As regras que os números e a situação do pedido descartam nem chegam a quem decide.
- O supervisor não entra quando a resposta depende só do sistema: falta o número, o pedido não existe ou o sistema diz "entregue" e o cliente nega (R0, R16 e R19).
- Nenhum agente altera pedidos nem envia mensagens. A equipe só propõe.

## 3. Quando algo dá errado

Cada falha será provocada de propósito:

| Falha provocada | O que deve acontecer |
|---|---|
| Um agente demora demais | O tempo esgota e ele tenta mais uma vez |
| Um agente falha duas vezes | O caso vai para uma pessoa, com aviso do que faltou |
| A entrega vem fora do formato | É recusada e pedida de novo, com o motivo |
| O pedido não existe | A equipe pede o número certo e não inventa dados |
| A regra citada não existe | A checagem por código barra |
| O programa fecha no meio | Continua do último passo salvo |

**Regra principal:** nenhuma falha fica escondida.

## 4. Ferramentas, todas gratuitas

| Função | Ferramenta | Quando entra |
|---|---|---|
| Organizar os agentes | LangGraph, com peças do LangChain | Desde o agente único |
| Rodar o modelo | Ollama | Desde o início |
| Conferir o formato | Pydantic | Desde o início |
| Buscar regras e salvar o ponto de parada | SQLite | Desde o início |
| Registrar cada passo | Arquivo com uma linha JSON por passo | Desde o início |
| Guardar e pesquisar os registros | Elasticsearch | Depois da comparação; instalado |
| Painel dos gestores | Kibana | Depois do Elasticsearch; instalado |
| Escrever ao cliente | Cartas fixas, em Python | Desde a quinta rodada |
| Mostrar os agentes trabalhando | Página HTML em pixel art, sem programa extra | No fim |

**Elastic, com franqueza:** para poucas regras, o SQLite basta, e a busca dos agentes continua nele. O Elastic entra pelo aprendizado e pelo painel. A
documentação pede pelo menos 4 GB para o Docker, e o computador tem 16 GB. Se pesar demais junto com o modelo, os
registros serão enviados ao Elastic depois que os agentes terminarem.

## 5. Qual modelo usar

Os cinco agentes usam o **mesmo modelo**, um de cada vez. Mais agentes gastam mais tempo, mas não exigem um modelo
maior. O motivo para trocar seria errar menos.

| Modelo | Download | Situação |
|---|---|---|
| `qwen3:4b` | 2,5 GB | Instalado; ocupa 3,2 GB na placa; 17 de 22 com a equipe, e 22 de 22 depois dos ajustes |
| `qwen3:8b` | 5,2 GB | Instalado; ocupa 5,6 GB na placa; 18 de 22 com a equipe, antes do ajuste |

O Lucas decidiu montar tudo com o 4b primeiro. Depois de comparar os dois nos mesmos 22 casos,
**ele escolheu ficar com o 4b**: o 8b acertou só um caso a mais e ocupa mais memória.
A Cloudflare fica de fora, para não gastar a cota do app do projeto 1.

## 6. Como medir

**Três versões, com o mesmo modelo e os mesmos casos:**

1. **Um agente só**, com todas as ferramentas.
2. **Etapas fixas**: coordenador, pedidos, políticas e atendente em sequência, sem supervisor e sem devolução.
3. **A equipe completa.**

**De onde vem a resposta certa:** primeiro criamos os fatos do caso. Um código aplica as regras da loja e calcula a
decisão, o valor e a regra. Só depois a mensagem do cliente é escrita. Assim, nenhum modelo define o que é certo.

**Os casos:** 22 para ajustar a equipe e outros 60 guardados para a prova final. Os 60 foram
[criados](casos/criar_prova.py) com o programa já pronto e rodaram uma vez, em 27/12/2026.

**Regras da prova final, escritas antes de rodar:**

- O programa não muda mais antes da prova. Cada versão roda uma vez, com o `qwen3:4b`.
- Se algo der errado, o erro entra na nota. Ajustes depois da prova exigem casos novos para uma nova nota.
- O Lucas confere uma [amostra de 12 casos](casos/amostra-da-prova.md), sorteada por código.
- **Limite:** o Claude escreveu os casos e também o programa. Reclamações de pessoas reais podem ser mais difíceis.

São 11 casos simples e 49 com alguma dificuldade: pedido inexistente, falta do número, prazo no limite, valor alto, erros
de digitação e cliente que afirma algo diferente do sistema. Ficaram de fora situações sem regra na loja, como cancelar um
pedido que ainda está no prazo de entrega ou pedir a solução de dois problemas ao mesmo tempo.

| Medida | O que mostra |
|---|---|
| **Decisão certa** (principal) | Decisão, valor e regra iguais ao gabarito, os três juntos |
| Erro grave | Aprovou pagamento indevido ou negou um direito |
| Encaminhamento certo | Passou para uma pessoa só quando devia |
| Falhas tratadas | Quantas falhas da seção 3 apareceram e foram bem resolvidas |
| Tempo e chamadas ao modelo | Quanto a equipe custou a mais |

**Estatística:** como as versões resolvem os mesmos casos, a comparação é pareada, com o teste de McNemar. Ele olha só
os casos em que uma versão acertou e a outra errou. Os acertos terão intervalo de confiança.

**A segunda prova:** o supervisor foi refeito depois da primeira, então foram precisos [60 casos novos](casos/criar_prova2.py), com
a mesma regra: programa congelado e uma rodada só. O Lucas liberou a prova depois de receber uma
[amostra](casos/amostra-da-segunda-prova.md).

**A terceira prova:** a versão 2 passou de 11 para [21 regras](regras.md). Foram [135 casos novos](casos/criar_prova3.py), com pelo menos 4 para cada regra testada.
As mensagens foram escritas por um agente de IA que não viu as instruções da equipe. A regra R20 ficou sem caso na prova. O tamanho veio da segunda
prova: cerca de 135 casos para ter 80% de chance de confirmar o ganho visto nela. Há uma
[amostra de 20 casos](casos/amostra-da-terceira-prova.md) para conferir.

**A quarta prova:** o supervisor foi refeito, e a leitura do coordenador melhorou. Foram outros [135 casos novos](casos/criar_prova4.py), com a mesma quantidade por regra e
também escritos por um agente de IA que não viu a equipe. O [critério de sucesso](casos/criterio-da-quarta-prova.md) foi escrito antes. Há uma
[amostra de 20 casos](casos/amostra-da-quarta-prova.md) para conferir.

**Limite:** 60 casos mostram diferenças grandes, mas não as pequenas. Casos inventados também são mais limpos que
reclamações reais.

**Tempo:** a equipe com o 4b levou 23,4 segundos por caso na primeira prova, 22,6 na segunda, 27,3 na terceira e 30,5 na quarta (medianas).

## 7. Etapas

| Etapa | O que fica pronto | Só avança se |
|---|---|---|
| **0. Teste do computador** | 10 casos simples nos dois modelos | O modelo estiver escolhido e a espera for aceitável |
| 1. A loja | Pedidos, regras e o código que calcula a decisão certa | O Lucas aprovar as regras |
| 2. Os casos | 22 de ajuste e 60 da prova final | O Lucas conferir uma amostra |
| 3. Um agente só | A versão simples, medida nos 22 | Houver uma nota a ser batida |
| 4. Etapas fixas | A segunda versão, medida nos 22 | O formato sair certo |
| 5. A equipe | Gestores, executores e devoluções | Os limites funcionarem |
| 6. Falhas | Os seis casos da seção 3 | Nenhuma falha ficar escondida |
| 7. Prova final | As três versões nos 60 casos | Soubermos se a equipe compensa |
| 8. Elastic | Busca das regras e painel no Kibana | O computador aguentar |
| 9. Apresentação | Tela com os agentes trabalhando, README e vídeo | Outra pessoa conseguir rodar |

O que der errado em cada etapa vai para um diário.

### A primeira etapa, em detalhe

1. Feito: bibliotecas instaladas e 10 casos escritos.
2. Feito: as três versões rodaram com o `qwen3:4b` e o `qwen3:8b`, também em 12 casos difíceis.
3. Feito: o Lucas aprovou as [regras da loja](loja/regras.json).
4. Feito: o Lucas escolheu o `qwen3:4b` com a equipe completa. O 8b acertou só um caso a mais e fica para comparação.
5. Feito: o código compara os números com as regras. A equipe foi de 17 para 20 de 22.
6. Feito: as cartas são textos fixos, preenchidos por código. A equipe foi para 22 de 22 nos casos de ajuste.

Vinte e dois casos servem para descobrir problemas grandes, não para provar qual modelo é melhor.

## 8. O que fica fora da primeira versão

- Enviar mensagens ou mexer em dinheiro de verdade.
- Dados de clientes reais.
- Mais de cinco agentes.
- A consultoria de dados. Ela será um projeto separado, que aproveita a estrutura, a conferência e a forma de medir.

## 9. Como contar em uma entrevista

> "Construí uma equipe de agentes com gestores e executores e comparei com um agente só. Sei dizer o que ela ganhou,
> quanto demorou a mais e o que acontece quando um agente falha."

Se a equipe perder, o projeto continua bom: "testei e, neste caso, um agente só bastava".

**Resultado:** na primeira prova, dividir o trabalho levou de 26 para 56 acertos em 60, e o supervisor não acrescentou nada.
Ele foi refeito. Na segunda prova, os erros que sairiam ao cliente caíram de 6, sem ele, para 2 com a equipe completa. Na terceira, com 21 regras e 135 casos,
eles caíram de 23 para 15, mas a equipe acertou menos que as etapas: 94 contra 98. O supervisor estragou 10 decisões que já estavam certas.
Refeito para a quarta, ele parou de tirar acertos (115 com e sem ele) e baixou os erros ao cliente de 12 para 9, um ganho pequeno demais para confirmar. Nela, a equipe acertou
mais que as etapas, 115 contra 107, por causa da checagem por código.
