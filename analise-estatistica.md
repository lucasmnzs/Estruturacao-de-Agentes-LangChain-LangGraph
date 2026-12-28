# Análise estatística: a equipe compensa?

**Em resumo:** dividir o trabalho entre agentes quase dobrou os acertos, e é muito improvável que seja sorte. A equipe completa fez 115 de 135, contra 107 das etapas
fixas, mas quem trouxe esses acertos a mais foi a **checagem por código**, não o supervisor. Com ele, os erros ao cliente caíram de 12 para 9, sem ganhar nem perder
acertos. **É um sinal a favor, mas pequeno demais para confirmar.**

O caminho até essa conclusão tem nove passos: o experimento, os números, os erros, a escolha dos testes, os acertos, o supervisor, o tempo, o preço e os limites.

Quer refazer esse caminho com os seus dados? Use o [notebook](analise.ipynb).

## 1. O experimento

**Pergunta:** uma equipe de agentes decide melhor que um agente só, e o ganho vale a demora?

Três versões do programa receberam **os mesmos 135 casos**, com o mesmo modelo, uma vez cada:

| Versão | Como trabalha |
|---|---|
| Um agente só | Lê, consulta, escolhe a regra e decide sozinho |
| Etapas fixas | Quatro agentes dividem o trabalho, sem ninguém para conferir |
| Equipe completa | As mesmas etapas, mais a checagem por código, que devolve o caso, e o supervisor |

De cada caso saíram duas medidas:

- **Acertou ou errou.** A decisão, o valor e a regra precisam estar certos, os três juntos. É uma variável **nominal**, com duas respostas.
- **Quantos segundos levou.** É uma variável **quantitativa**.

Um detalhe do desenho decide tudo o que vem depois: como os casos são os mesmos, as amostras são **dependentes**. O caso X025 do agente só tem par nas etapas e
na equipe. Um caso difícil é difícil para as três.

Os números deste texto são da **quarta prova**, com as [21 regras](regras.md) atuais e o supervisor refeito. As três anteriores estão no fim.

**A pergunta principal foi escrita [antes de rodar](casos/criterio-da-quarta-prova.md):** a mesma equipe manda menos erros ao cliente **com** o supervisor do que
**sem** ele, sem perder acertos? Ela está no passo 6.

**Por que 135 casos?** É o mesmo tamanho da terceira prova, com a mesma quantidade de casos por regra. O passo 6 mostra que isso é pouco para um efeito pequeno.

## 2. O que aconteceu

![Acertos, erros ao cliente e tempo das três versões](resultados.svg)

| Versão | Acertos | Intervalo de 95% | Erros ao cliente | Tempo mediano |
|---|---|---|---|---|
| Um agente só | 56 de 135 (41%) | 34% a 50% | 54 | 9,2 s |
| Etapas fixas | 107 de 135 (79%) | 72% a 85% | 13 | 22,7 s |
| Equipe completa | **115 de 135 (85%)** | 78% a 90% | **9** | 30,5 s |

**O que é o intervalo de 95%?** Com outros 135 casos parecidos, a nota não seria exatamente a mesma. O intervalo mostra a faixa de valores compatível com o que
foi visto. É a linha preta do gráfico. Ele foi calculado pela fórmula de **Wilson**, que funciona bem com porcentagens perto de 0% ou 100%:

$$\frac{p + \dfrac{z^2}{2n} \pm z\sqrt{\dfrac{p(1-p)}{n} + \dfrac{z^2}{4n^2}}}{1 + \dfrac{z^2}{n}}$$

Aqui, $p$ é a proporção de acertos, $n = 135$ e $z = 1{,}96$, o valor que corresponde a 95%.

O intervalo do agente só fica longe dos outros dois. Já os das etapas e da equipe **se cruzam**. Mas isso não basta para concluir: esses
intervalos olham cada versão separada e ignoram que os casos são os mesmos.

**As notas subiram em relação à terceira prova** (eram 73% nas etapas e 70% na equipe). Mudaram a leitura do coordenador, o supervisor e os casos, tudo ao mesmo tempo.
O agente só, que não mudou, também subiu, de 37% para 41%. Por isso, não dá para dizer quanto veio de cada coisa.

## 3. Onde cada versão erra

A nota diz quanto cada versão erra. A **matriz de confusão** mostra em quê: cada linha é o que devia acontecer, e cada coluna é o que
aconteceu. Na diagonal, em azul, os dois coincidem. Fora dela, a cor mostra o tipo de erro.

Para separar os tipos, a hipótese nula de cada caso é: **"o cliente não tem direito ao que recebeu"**.

| Cor | Tipo | O que aconteceu | Quem perde |
|---|---|---|---|
| Vermelho | **Erro tipo 1** (falso positivo) | A loja deu mais do que devia, como reembolsar quando era para negar | A loja |
| Laranja | **Erro tipo 2** (falso negativo) | O cliente recebeu menos do que tinha direito, como trocar quando era para reembolsar | O cliente |
| Cinza | Nenhum dos dois | O caso foi para uma pessoa sem precisar. Nada errado saiu, mas alguém teve trabalho | O tempo da equipe |

São cinco decisões, e não duas, então foi preciso uma ordem: reembolsar vale mais que trocar, e trocar vale mais que negar ou pedir informação.

![Matrizes de confusão das três versões](matrizes.svg)

| Versão | Erro tipo 1 | Erro tipo 2 | Pessoa, sem precisar | Diagonal | Diagonal com valor ou regra errada | Nota |
|---|---|---|---|---|---|---|
| Um agente só | **31** | 6 | 14 | 84 | 28 | 56 |
| Etapas fixas | 8 | 4 | 8 | 115 | 8 | 107 |
| Equipe completa | **5** | 4 | 8 | 118 | 4 | 115 |

- **O agente só erra dando demais.** De 45 pedidos que devia negar, negou 19 e aprovou 24.
- **As etapas fixas corrigem quase tudo isso.** Aprovaram 2 desses 45.
- **A equipe tem menos erros do tipo 1** que as etapas, e a mesma quantidade do tipo 2.

**A diagonal não é a nota.** Ela mostra só o tipo de decisão. Na equipe, saem 4 casos com a regra errada e entra 1 com a decisão certa que foi para uma pessoa sem
precisar: 118 − 4 + 1 = 115.

Separando pelo motivo da reclamação:

| Motivo | Casos | Um agente só | Etapas fixas | Equipe completa |
|---|---|---|---|---|
| Desistência | 27 | 11 | 26 | 24 |
| Atraso | 23 | 14 | 16 | 20 |
| Defeito | 21 | 9 | 14 | 16 |
| Cobrança duplicada | 16 | 8 | 14 | 14 |
| Produto incompleto | 14 | 5 | 13 | 12 |
| Produto errado | 9 | 2 | 9 | 9 |
| Dano causado pelo cliente | 7 | 1 | 4 | 5 |
| Vários problemas | 6 | 0 | 3 | 4 |
| Reembolso que não voltou | 6 | 6 | 5 | 6 |
| Problema não explicado | 6 | 0 | 3 | 5 |

São poucos casos em cada linha, então isso serve de pista, não de prova.

### De onde veio o ganho da equipe

As etapas e a equipe discordam em 14 casos. Abri o registro dos 14:

| Quem mudou o caso | A favor da equipe | Contra a equipe |
|---|---|---|
| **Checagem por código** | **8** | 0 |
| Supervisor | 3 | 3 |

A checagem compara a regra, a decisão e o valor com o que a loja permite. Quando não combinam, ela devolve o caso ao atendente, com o motivo. Ela devolveu 9 casos:
8 terminaram certos e 1 foi para uma pessoa. Nas etapas fixas não existe essa volta.

Restam 20 erros da equipe. Os dois tipos mais comuns:

- **"Vários problemas" onde havia um só:** a regra R18 foi usada sem precisar em 6 casos. Quase sempre o próprio coordenador já tinha lido assim.
- **Reembolso em vez de troca, ou o contrário:** em 3 casos de defeito (X012, X116 e X127), o motivo e a regra estavam certos, mas a equipe devolveu o dinheiro a quem
  queria outro produto.

Até aqui, a equipe parece a melhor. Falta a pergunta que os gráficos não respondem: **essas diferenças apareceriam só por sorte?**

## 4. Como os testes foram escolhidos

Três perguntas levam ao teste certo: que tipo de medida é, quantos grupos existem e se as amostras são dependentes.

| O que comparo | Tipo de medida | Grupos | Amostras | Teste geral | Depois, dois a dois |
|---|---|---|---|---|---|
| **Acertos** | Nominal: certo ou errado | 3 | Dependentes | **Q de Cochran** | **McNemar**, com Bonferroni |
| **Tempo** | Quantitativa, sem distribuição normal | 3 | Dependentes | **Friedman** | **Wilcoxon pareado**, com Bonferroni |

**Por que não outros testes conhecidos?**

- **Qui-quadrado, Fisher e teste de duas proporções** pedem amostras independentes. Aqui, os casos são os mesmos.
- **ANOVA para medidas repetidas** pede distribuição normal, e o tempo não segue (passo 7).

**Por que primeiro um teste geral?** Ele responde de uma vez se existe alguma diferença. Só depois faz sentido procurar onde ela está.

**Como ler o p:** é a chance de ver uma diferença deste tamanho, ou maior, se as versões fossem iguais. Uso o limite comum de 5%: abaixo de
0,05, a diferença é chamada de significativa. Acima disso, **não fica provado que são iguais**; só faltou evidência.

## 5. Os acertos são diferentes?

### As três versões juntas: Q de Cochran

- **H0:** as três versões têm a mesma chance de acertar.
- **H1:** pelo menos uma é diferente.
- **Condições:** resposta de dois tipos (sim), três ou mais grupos (sim) e amostras dependentes (sim). O p vem de uma aproximação, que pede casos
  suficientes: uma regra prática é que os casos em que as versões discordam, vezes o número de versões, passem de 24. São 82 × 3 = 246.

$$Q = \frac{(k-1)\left(k\sum C_j^2 - N^2\right)}{kN - \sum L_i^2}$$

- $k = 3$ versões.
- $C_j$ são os acertos de cada versão: 56, 107 e 115.
- $N$ é o total de acertos: 278.
- $L_i$ é quantas versões acertaram cada caso: 44 casos com 3, 64 com 2, 18 com 1 e 9 com nenhuma.

$$Q = \frac{2 \times (3 \times 27810 - 278^2)}{3 \times 278 - 670} = \frac{12292}{164} = 75{,}0$$

**Resultado:** Q = 75,0 e p < 0,001. As três versões **não** acertam igual. O teste não diz qual é diferente; por isso vem o próximo.

### Duas a duas: McNemar

- **H0:** as duas versões têm a mesma chance de acertar.
- **H1:** as chances são diferentes.
- **Condições:** resposta de dois tipos e dois grupos dependentes. Usei a forma **exata**, que não depende de amostra grande.

O McNemar ignora os casos em que as duas acertaram ou as duas erraram. Só os desempates mostram quem é melhor. Entre as etapas e a equipe:

| | Equipe acertou | Equipe errou |
|---|---|---|
| **Etapas acertaram** | 104 | **3** |
| **Etapas erraram** | **11** | 17 |

Se as versões fossem iguais, cada desempate seria como jogar uma moeda. Com $b$ e $c$ desempates para cada lado e $n = b + c$:

$$p = 2\sum_{i=0}^{\min(b,c)} \binom{n}{i}\left(\frac{1}{2}\right)^n$$

Aqui, $b = 11$, $c = 3$ e $p = 0{,}057$. Em 14 moedas, um placar de 11 a 3, ou mais desigual, aparece em 5,7% das vezes.

**A correção de Bonferroni:** são três comparações, ou seja, três chances de achar algo por sorte. Para compensar, cada p é multiplicado por 3, até o máximo de 1.

| Comparação | Desempates | p | p corrigido | Ganho em pontos (intervalo de 95%) |
|---|---|---|---|---|
| Agente só → etapas fixas | 63 a 12 | < 0,001 | **< 0,001** | +37,8 (26,3 a 47,8) |
| Etapas fixas → equipe | 11 a 3 | 0,057 | **0,172** | +5,9 (0,5 a 11,6) |
| Agente só → equipe | 67 a 8 | < 0,001 | **< 0,001** | +43,7 (32,8 a 53,1) |

![Ganho de acertos com intervalo de 95%, na quarta e na terceira provas](ganhos.svg)

**Como ler:** se a linha cruza o zero, a diferença pode não existir. As duas comparações com o agente só ficam longe do zero nas duas provas. A das etapas com a
equipe mudou de lado: era −3,0 na terceira prova, com o supervisor antigo, e virou +5,9. O intervalo do ganho usa o método de **Newcombe**, feito para amostras
dependentes.

**O intervalo não toca o zero, mas o p passa de 0,05. Por quê?** São contas diferentes. O McNemar exato é mais exigente com poucos desempates, e o intervalo não leva a
correção de Bonferroni. Quando os dois discordam assim, o ganho está na fronteira, e a leitura prudente é a do teste.

**Resultado:** dividir o trabalho funciona. O ganho da equipe sobre as etapas é **promissor, mas não confirmado**. Para um ganho deste tamanho, sem correção, seriam
precisos uns 230 casos para ter 80% de chance de confirmar.

### E os erros que chegam ao cliente?

A equipe mandou 9, e as etapas, 13. Ela evitou 5 e criou 1: p = 0,219, ou 0,656 com a correção. **Não dá para confirmar.**

## 6. O supervisor vale a pena?

Esta é a comparação principal. Não foi preciso rodar outra versão: o registro guarda a decisão que estava pronta **no momento em que o supervisor entrou**. Assim, os
dois lados têm o mesmo caso, a mesma leitura e a mesma proposta. A única diferença é o supervisor.

| A mesma equipe | Acertos | Erros ao cliente | Errou, mas foi para uma pessoa | Tempo médio |
|---|---|---|---|---|
| Sem supervisor | 115 | 12 | 8 | 23,5 s |
| Com supervisor | 115 | **9** | 11 | 31,9 s |

Ele conferiu 107 casos e discordou do coordenador em 19. No fim, mudou o resultado de 7:

| O que aconteceu | Casos |
|---|---|
| Ia errado ao cliente e terminou certo | 3 (X004, X059 e X063) |
| Ia errado ao cliente e parou em uma pessoa | 1 (X005) |
| Estava certo e parou em uma pessoa | 2 (X010 e X130) |
| Estava certo e saiu errado ao cliente | 1 (X051) |

### O teste

- **H0:** a chance de um erro chegar ao cliente é a mesma com e sem o supervisor.
- **H1:** as chances são diferentes.
- **Teste:** McNemar exato. É uma pergunta só, escolhida antes, então não leva correção.

| Medida | A favor / contra | p | Diferença em pontos (intervalo de 95%) |
|---|---|---|---|
| **Erros ao cliente evitados** (principal) | 4 / 1 | **0,375** | 2,2 (−1,4 a 6,4) |
| Acertos | 3 / 3 | 1,000 | 0,0 (−4,0 a 4,0) |

**Resultado:** o critério tinha duas partes. A principal, **menos erros ao cliente com p abaixo de 0,05, não foi cumprida**: os erros caíram, mas o p é 0,375. A outra foi
cumprida no mínimo: os acertos não caíram, mas também não subiram.

### Os dois riscos da conclusão

Aqui, os tipos de erro são os do **teste**, não os da loja (passo 3):

| Erro do teste | O que seria | Como está |
|---|---|---|
| **Tipo 1** | Dizer que o supervisor ajuda quando ele não ajuda | Controlado em 5%. Com p = 0,375, anunciar o ganho seria correr esse risco |
| **Tipo 2** | Dizer que ele não ajuda quando ele ajuda | **Alto.** Só 5 casos mudaram nos erros ao cliente |

Com 5 desempates, nem um placar de 5 a 0 daria p abaixo de 0,05: daria 0,0625. **Esta prova não tinha como confirmar um efeito tão pequeno.** Se o ganho real for o
que apareceu aqui, seriam precisos cerca de **590 casos** para ter 80% de chance de confirmar (Connor, 1987).

Então a frase correta não é "o supervisor não funciona". É "**não deu para mostrar que ele funciona, e, se funciona, o efeito é pequeno**": o intervalo aceita desde 1,4
ponto a mais de erros até 6,4 pontos a menos.

### O supervisor antigo e o novo

| | Terceira prova (antigo) | Quarta prova (novo) |
|---|---|---|
| Erros ao cliente evitados / criados | 10 / 1 | 4 / 1 |
| p dos erros | 0,012 | 0,375 |
| Acertos ganhos / perdidos | 4 / 10 | 3 / 3 |

O antigo barrava mais erros, mas desconfiava de tudo e estragava decisões certas. O novo quase não estraga, mas também barra menos. Parte disso é porque sobrou menos
erro para barrar: 12, e não 24. Os casos são outros, então esta tabela é uma pista, não um teste.

### E a checagem por código?

Comparando as etapas com a equipe **antes** de o supervisor entrar, a checagem ganhou 8 casos e não perdeu nenhum: p = 0,008 e +5,9 pontos (1,9 a 10,5), por 0,3 segundo
a mais por caso. Essa comparação **não estava no plano**: apareceu quando abri os casos. É a pista mais forte desta prova, mas pede casos novos para virar conclusão.

## 7. O tempo é diferente?

![Distribuição do tempo por caso nas três versões](tempo.svg)

O gráfico mostra duas coisas que decidem o teste. As linhas sobem quase todas juntas: é o **pareamento**. E os pontos não formam um sino:

- **Embaixo, nas etapas e na equipe,** estão casos em que a loja só pede o número do pedido.
- **Em cima,** estão os casos devolvidos para correção, os que passaram pelo desempate e os 27 em que o computador recarregou o modelo. O programa faz isso a cada 5
  casos, para liberar memória, nos mesmos casos das três versões.

**Primeiro, a normalidade.** O teste de Anderson-Darling tem como H0 que os dados seguem a distribuição normal. Deu p < 0,001 nas três
versões: não seguem. Por isso, em vez da ANOVA, entra o Friedman.

### As três versões juntas: Friedman

- **H0:** as três versões demoram igual.
- **H1:** pelo menos uma é diferente.
- **Condições:** medida que possa ser posta em ordem, três ou mais grupos e amostras dependentes. Não pede distribuição normal.

Em cada caso, a versão mais rápida recebe posição 1, e a mais lenta, 3. Se fossem iguais, a posição média das três seria perto de 2.

$$\chi^2 = \frac{12}{nk(k+1)}\sum R_j^2 - 3n(k+1)$$

$R_j$ é a soma das posições de cada versão: 143, 278 e 389. A conta dá 224,8 e, com o ajuste para empates, **226,5**.

**Resultado:** χ² = 226,5 e p < 0,001. Os tempos são diferentes.

### Duas a duas: Wilcoxon pareado

- **H0:** a diferença de tempo entre as duas versões fica em torno de zero.
- **H1:** não fica.
- **Condições:** medida quantitativa e dois grupos dependentes. As diferenças devem ser mais ou menos simétricas.

O teste põe as diferenças em ordem de tamanho e soma as posições de cada lado. $W$ é a menor das duas somas. Com $n$ diferenças que não são zero:

$$z = \frac{\dfrac{n(n+1)}{4} - W}{\sqrt{\dfrac{n(n+1)(2n+1)}{24}}}$$

| Comparação | Foi mais lenta em | W | z | p corrigido | Tempo médio a mais (intervalo de 95%) |
|---|---|---|---|---|---|
| Agente só → etapas fixas | 131 de 135 | 29,5 | 10,02 | **< 0,001** | 12,5 s (11,6 a 13,3) |
| Etapas fixas → equipe | 121 de 135 | 89,0 | 9,73 | **< 0,001** | 8,7 s (7,6 a 9,9) |
| Agente só → equipe | 131 de 135 | 28,0 | 10,02 | **< 0,001** | 21,2 s (19,6 a 22,9) |

O intervalo do tempo vem do **bootstrap comum**: o programa sorteia de novo os 135 casos, 10 mil vezes, e vê quanto a média varia. O passo 8 mostra como
ele funciona.

**A recarga muda a conclusão?** Não. Sem aqueles 27 casos, a normalidade continua rejeitada, e o Friedman e os três Wilcoxon continuam com
p < 0,001. A diferença média passa a 11,6 s na primeira troca e 8,1 s na segunda.

**Resultado:** cada versão é mais lenta que a anterior, sem dúvida. Dos 8,7 segundos a mais da equipe, 8,4 são do supervisor.

## 8. O ganho compensa o tempo?

Nenhum teste responde isso, porque depende de quanto custa um erro. O que dá para calcular é o preço de cada acerto a mais:

$$\text{preço} = \frac{\text{segundos a mais nos 135 casos}}{\text{acertos a mais}}$$

| Troca | Segundos a mais | Acertos a mais | Preço de cada acerto |
|---|---|---|---|
| Agente só → etapas fixas | 1.688 | 51 | **33 s** (25 a 47) |
| Etapas fixas → equipe | 1.176 | 8 | **147 s**, se o ganho for real |

**E o supervisor, sozinho?** Ele gastou 1.132 segundos para evitar 3 erros ao cliente, no saldo: **377 s por erro evitado**, se esse ganho for real. São uns 6 minutos de
computador, sem custo em dinheiro.

Um preço é um número só e esconde a incerteza. A **curva de aceitabilidade**, comum em economia da saúde, mostra a decisão inteira: para cada
valor que se dê a um acerto, qual é a probabilidade de cada versão ser a melhor escolha?

$$\text{saldo} = \text{valor do acerto} \times \text{proporção de acertos} - \text{tempo médio}$$

Um exemplo, com um acerto valendo 5 minutos (300 segundos):

| Versão | Conta | Saldo |
|---|---|---|
| Um agente só | 300 × 41,5% − 10,7 | 114 |
| Etapas fixas | 300 × 79,3% − 23,2 | 215 |
| **Equipe completa** | 300 × 85,2% − 31,9 | **224** |

A conta é simples. O difícil é a palavra **probabilidade**: com outros 135 casos, os acertos e os tempos seriam outros. Para medir essa incerteza, usei
um bootstrap.

### Bootstrap: o comum e o bayesiano

O **comum** (Efron, 1979) sorteia os casos de novo. O **bayesiano** (Rubin, 1981) mantém todos os casos e sorteia quanto cada um pesa.

![Passo a passo do bootstrap comum e do bayesiano](bootstrap.svg)

Os dois fazem a mesma coisa por dentro: dão pesos aos casos. O que muda é de onde vêm os pesos e o que o resultado significa.

| | Comum | Bayesiano |
|---|---|---|
| O que se sorteia | Quais casos entram | O peso de cada caso |
| Pesos | $\frac{1}{n}\,\text{Multinomial}(n;\, \frac{1}{n}, \dots, \frac{1}{n})$ | $\text{Dirichlet}(1, \dots, 1)$ |
| Um caso pode sumir? | Sim | Não, só pesar muito pouco |
| O que o resultado mostra | Como a estimativa varia entre amostras | A distribuição a posteriori do valor real |
| Aceita uma priori? | Não | Sim |

Nos dois, a unidade sorteada é o **caso inteiro**, com os resultados das três versões juntos. Sortear cada versão separada quebraria o pareamento.

### O que cada jeito responde

![Ganho da equipe sobre as etapas em 10 mil sorteios, nos três jeitos](sorteios.svg)

| Jeito | A equipe acerta menos que as etapas? | A equipe é a melhor escolha, se um acerto vale 5 min? | E se vale 17 min? |
|---|---|---|---|
| Comum | 0,6% de chance | 87% | 97% |
| Bayesiano puro | 1,1% | 88% | 98% |
| **Bayesiano com priori fraca** | **1,7%** | **85%** | **96%** |

**Os três concordam.** Com ganhos e perdas nos dados, o tipo de bootstrap quase não muda a resposta. A curva usa o bayesiano com priori fraca, o mesmo das provas
anteriores, para não trocar de método no meio do caminho.

**1,7% não é o p do teste.** O p de 0,057 olha os dois lados e pergunta quão raro seria este placar se as versões fossem iguais. O 1,7% olha um lado só e pergunta
qual é a chance de a equipe ser pior, dados estes casos. São perguntas diferentes.

### Quando a escolha do bootstrap importa: a segunda prova

Nem sempre os três concordam. Na segunda prova, entre as etapas e a equipe, os 60 casos tinham 4 ganhos, 56 empates e **nenhuma perda**. Quem sorteia só entre
esses casos nunca vai sortear uma perda. O bayesiano puro tem o mesmo problema, porque também só dá peso ao que foi observado.

![Os três jeitos na segunda prova, sem nenhuma perda para sortear](sorteios-prova2.svg)

O que resolve é a **priori**, e o bayesiano aceita uma. Cada caso tem 8 padrões possíveis de certo e errado nas três versões ($2 \times 2 \times 2$). Cada
padrão entrou como meio caso fictício, com o tempo médio de cada versão:

$$(w_1, \dots, w_n,\, v_1, \dots, v_8) \sim \text{Dirichlet}(\underbrace{1, \dots, 1}_{n \text{ casos}},\, \underbrace{0{,}5, \dots, 0{,}5}_{8 \text{ padrões}})$$

Somados, valem 4 casos: 6% do peso na segunda prova e 3% na quarta. Entre as etapas e a equipe, são 1 ganho, 1 perda e 2 empates: a priori **não torce para
nenhum lado**, só admite que uma perda pode acontecer. Na teoria, é a posteriori de um **processo de Dirichlet** com precisão $k = 4$ (Muliere e Secchi, 1996);
com $k = 0$, volta o bootstrap de Rubin.

Na segunda prova, a chance de a equipe acertar menos foi de **0%** nos dois primeiros jeitos e de **3,1%** com a priori.

- **O que o 0% dizia:** que era **impossível** a equipe acertar menos que as etapas. Esse zero não era uma descoberta. Ele já estava decidido antes do primeiro
  sorteio, porque não havia nenhuma perda para sortear.
- **O que os dados permitiam dizer:** que uma perda era **rara**, não impossível. É como jogar uma moeda 4 vezes e tirar 4 caras: isso não prova que coroa não
  existe. Zero perdas em 60 casos ainda combinava com uma taxa real de até 4,9% (limite superior exato, com 95% de confiança):

$$(1 - \theta)^{60} = 0{,}05 \;\Rightarrow\; \theta = 1 - 0{,}05^{1/60} = 4{,}9\%$$

**As provas seguintes mostraram por que isso importa:** as perdas apareceram, 9 em 135 na terceira e 3 em 135 na quarta. O "impossível" era só falta de casos. E mesmo os 3,1% eram otimistas para o
que veio depois, porque valiam só para casos e regras como os daquela prova.

### A curva

![Curva de aceitabilidade das três versões](aceitabilidade.svg)

| Se um acerto a mais vale... | A melhor escolha é | Probabilidade |
|---|---|---|
| até uns 34 segundos | Um agente só | quase 100% em 20 s |
| de 34 segundos a uns 2 minutos e meio | Etapas fixas | quase 100% em 1 min, 70% em 2 min |
| mais que isso | **Equipe completa** | 85% em 5 min, 96% em 17 min |

A curva compara as três versões que rodaram. A equipe sem o supervisor teria os mesmos acertos em menos tempo, então ganharia da equipe completa em qualquer ponto
desta curva, que não olha os erros ao cliente. A vantagem do supervisor, se existir, está fora dela.

**Cuidado:** a curva conta só os acertos. Um caso que vai para uma pessoa sem precisar conta como erro igual a uma resposta errada enviada ao cliente. Quem acha o
segundo muito pior pode preferir a equipe. O trabalho da pessoa que recebe os casos não entrou na conta, porque não foi medido.

## 9. Conclusão e limites

| Pergunta | Resposta | Força da evidência |
|---|---|---|
| Dividir o trabalho melhora os acertos? | Sim, +38 pontos | Forte, nas quatro provas |
| A equipe acerta mais que as etapas? | Provavelmente, +6 pontos | Na fronteira: p de 0,057; corrigido, 0,172 |
| De onde vem esse ganho? | Da checagem por código, 8 a 0 | Boa, mas a comparação não estava no plano |
| O supervisor melhora os acertos? | Não: empatou, 3 a 3 | Nenhum sinal de ganho |
| O supervisor evita erros ao cliente? | Talvez, de 12 para 9 | Fraca: p de 0,375, com só 5 desempates |
| Cada versão demora mais? | Sim | Forte |

**Na prática:** a melhor troca é a equipe com a checagem. Manter o supervisor é uma escolha, não uma conclusão: ele custa 8 segundos por caso e pode evitar algum erro ao
cliente, sem tirar acertos.

- **O critério foi escrito antes,** e o supervisor não passou na parte principal. Ele não foi mexido depois da prova.
- **A escolha dos testes** foi feita na segunda prova e mantida nas outras.
- **As quatro provas não foram somadas.** Os casos, as regras e o programa mudaram entre elas.
- **Os casos são fictícios.** As mensagens foram escritas por um agente de IA que não viu as instruções da equipe. Reclamações reais podem ser diferentes.
- **O agente só recebeu menos ajustes** que as outras duas versões.
- **O trabalho da pessoa que recebe os casos** não entrou na conta, porque não foi medido.
- **O tempo vale para este computador.** Em outro, os segundos mudam.

## Referências

- **Bootstrap comum:** Efron, B. (1979). [Bootstrap methods: another look at the jackknife](https://doi.org/10.1214/aos/1176344552). *The Annals of
  Statistics*, 7(1), 1-26.
- **Bootstrap comum, em português:** Bussab, W. O.; Morettin, P. A. (2010). *Estatística Básica*, 6ª ed. Saraiva. Seção 11.9, p. 321-323, com um exemplo
  de 5 valores.
- **Bootstrap bayesiano:** Rubin, D. B. (1981). [The Bayesian bootstrap](https://doi.org/10.1214/aos/1176345338). *The Annals of Statistics*, 9(1), 130-134.
- **Bootstrap bayesiano com priori:** Muliere, P.; Secchi, P. (1996). Bayesian nonparametric predictive inference and bootstrap techniques. *Annals of the
  Institute of Statistical Mathematics*, 48, 663-673. Explicado também em Arfè, A.; Muliere, P. (2021), [arXiv:2002.04081](https://arxiv.org/abs/2002.04081).
- **Métodos não paramétricos:** Hollander, M.; Wolfe, D. A.; Chicken, E. (2014). *Nonparametric Statistical Methods*, 3ª ed. Wiley. Nas p. 1-2, cita o
  bootstrap e o processo de Dirichlet, que junta esses métodos com uma priori.
- **Tamanho da amostra no McNemar:** Connor, R. J. (1987). Sample size for testing differences in proportions for the paired-sample design. *Biometrics*, 43(1),
  207-211.
- **Curva de aceitabilidade:** Fenwick, E.; Claxton, K.; Sculpher, M. (2001). [Representing uncertainty: the role of cost-effectiveness acceptability
  curves](https://doi.org/10.1002/hec.635). *Health Economics*, 10(8), 779-787.

---

# Tabelas completas

Geradas por `python estatistica.py`, a partir das notas gravadas em `resultados/`.

<!-- calculado -->

## Quarta prova: 135 casos, com o supervisor refeito

### Acertos de cada versão

| Versão | Decisão certa | Intervalo de 95% | Respondeu sem ajuda | Dessas respostas, estavam certas | Tempo médio | Tempo mediano |
|---|---|---|---|---|---|---|
| Um agente só | 56 de 135 (41%) | 34% a 50% | 98 de 135 | 44 de 98 (45%) | 10,7 s | 9,2 s |
| Etapas fixas | 107 de 135 (79%) | 72% a 85% | 104 de 135 | 91 de 104 (88%) | 23,2 s | 22,7 s |
| Equipe completa | 115 de 135 (85%) | 78% a 90% | 103 de 135 | 94 de 103 (91%) | 31,9 s | 30,5 s |

**As três são diferentes?** Teste Q de Cochran: Q = 75,0, p < 0,001. Só nos erros ao cliente: Q = 66,5, p < 0,001.

### Ganho de uma versão para outra

| Troca | Acertou a mais / a menos | Ganho em pontos percentuais (95%) | p do acerto | p corrigido | Erros ao cliente evitados / criados | p dos erros | p corrigido |
|---|---|---|---|---|---|---|---|
| Um agente só → Etapas fixas | 63 / 12 | 37,8 (26,3 a 47,8) | < 0,001 | < 0,001 | 47 / 6 | < 0,001 | < 0,001 |
| Etapas fixas → Equipe completa | 11 / 3 | 5,9 (0,5 a 11,6) | 0,057 | 0,172 | 5 / 1 | 0,219 | 0,656 |
| Um agente só → Equipe completa | 67 / 8 | 43,7 (32,8 a 53,1) | < 0,001 | < 0,001 | 49 / 4 | < 0,001 | < 0,001 |

### O tempo é diferente?

| Versão | Anderson-Darling | p da normalidade | Posição média (1 é a mais rápida) |
|---|---|---|---|
| Um agente só | 6,06 | < 0,001 | 1,06 |
| Etapas fixas | 4,11 | < 0,001 | 2,06 |
| Equipe completa | 1,58 | < 0,001 | 2,88 |

Teste de Friedman: χ² = 226,5, p < 0,001.

| Troca | Wilcoxon: menor soma | z | p | p corrigido |
|---|---|---|---|---|
| Um agente só → Etapas fixas | 29,5 | 10,02 | < 0,001 | < 0,001 |
| Etapas fixas → Equipe completa | 89,0 | 9,73 | < 0,001 | < 0,001 |
| Um agente só → Equipe completa | 28,0 | 10,02 | < 0,001 | < 0,001 |

### O tempo a mais compensa?

| Troca | Tempo a mais por caso (95%) | Foi mais lenta em | Segundos a mais por acerto extra (95%) | Segundos a mais por erro evitado (95%) |
|---|---|---|---|---|
| Um agente só → Etapas fixas | 12,5 s (11,6 a 13,3) | 131 de 135 | 33 s (25 a 47) | 41 s (31 a 60) |
| Etapas fixas → Equipe completa | 8,7 s (7,6 a 9,9) | 121 de 135 | 147 s (ganho ainda incerto) | 294 s (ganho ainda incerto) |
| Um agente só → Equipe completa | 21,2 s (19,6 a 22,9) | 131 de 135 | 49 s (38 a 64) | 64 s (49 a 89) |

### A equipe com e sem o supervisor

| Mesma equipe | Certas | Erros ao cliente | Errou, mas foi para uma pessoa | Tempo médio |
|---|---|---|---|---|
| Sem supervisor | 115 de 135 | 12 | 8 | 23,5 s |
| Com supervisor | 115 de 135 | 9 | 11 | 31,9 s |

| O que o supervisor mudou | A favor / contra | Diferença em pontos (95%) | p | Casos para confirmar, com 80% de chance |
|---|---|---|---|---|
| Erros ao cliente evitados | 4 / 1 | 2,2 (-1,4 a 6,4) | 0,375 | 586 |
| Acertos | 3 / 3 | 0,0 (-4,0 a 4,0) | 1,000 | não há diferença |

## Terceira prova: 135 casos, com as regras da versão 2 e o supervisor antigo

### Acertos de cada versão

| Versão | Decisão certa | Intervalo de 95% | Respondeu sem ajuda | Dessas respostas, estavam certas | Tempo médio | Tempo mediano |
|---|---|---|---|---|---|---|
| Um agente só | 50 de 135 (37%) | 29% a 45% | 105 de 135 | 45 de 105 (43%) | 10,7 s | 9,0 s |
| Etapas fixas | 98 de 135 (73%) | 65% a 79% | 108 de 135 | 85 de 108 (79%) | 21,7 s | 22,1 s |
| Equipe completa | 94 de 135 (70%) | 61% a 77% | 94 de 135 | 79 de 94 (84%) | 29,7 s | 27,3 s |

**As três são diferentes?** Teste Q de Cochran: Q = 54,6, p < 0,001. Só nos erros ao cliente: Q = 53,2, p < 0,001.

### Ganho de uma versão para outra

| Troca | Acertou a mais / a menos | Ganho em pontos percentuais (95%) | p do acerto | p corrigido | Erros ao cliente evitados / criados | p dos erros | p corrigido |
|---|---|---|---|---|---|---|---|
| Um agente só → Etapas fixas | 60 / 12 | 35,6 (24,3 a 45,5) | < 0,001 | < 0,001 | 48 / 11 | < 0,001 | < 0,001 |
| Etapas fixas → Equipe completa | 5 / 9 | -3,0 (-8,4 a 2,5) | 0,424 | 1,000 | 9 / 1 | 0,021 | 0,064 |
| Um agente só → Equipe completa | 57 / 13 | 32,6 (21,3 a 42,7) | < 0,001 | < 0,001 | 53 / 8 | < 0,001 | < 0,001 |

### O tempo é diferente?

| Versão | Anderson-Darling | p da normalidade | Posição média (1 é a mais rápida) |
|---|---|---|---|
| Um agente só | 7,36 | < 0,001 | 1,21 |
| Etapas fixas | 4,14 | < 0,001 | 1,99 |
| Equipe completa | 2,68 | < 0,001 | 2,80 |

Teste de Friedman: χ² = 174,9, p < 0,001.

| Troca | Wilcoxon: menor soma | z | p | p corrigido |
|---|---|---|---|---|
| Um agente só → Etapas fixas | 294,5 | 9,43 | < 0,001 | < 0,001 |
| Etapas fixas → Equipe completa | 121,5 | 9,45 | < 0,001 | < 0,001 |
| Um agente só → Equipe completa | 261,0 | 9,51 | < 0,001 | < 0,001 |

### O tempo a mais compensa?

| Troca | Tempo a mais por caso (95%) | Foi mais lenta em | Segundos a mais por acerto extra (95%) | Segundos a mais por erro evitado (95%) |
|---|---|---|---|---|
| Um agente só → Etapas fixas | 10,9 s (9,7 a 12,1) | 121 de 135 | 31 s (23 a 45) | 40 s (29 a 64) |
| Etapas fixas → Equipe completa | 8,0 s (6,5 a 9,7) | 118 de 135 | não houve ganho | 136 s (83 a 458) |
| Um agente só → Equipe completa | 19,0 s (16,6 a 21,4) | 121 de 135 | 58 s (42 a 90) | 57 s (43 a 81) |

### A equipe com e sem o supervisor

| Mesma equipe | Certas | Erros ao cliente | Errou, mas foi para uma pessoa | Tempo médio |
|---|---|---|---|---|
| Sem supervisor | 100 de 135 | 24 | 11 | 21,4 s |
| Com supervisor | 94 de 135 | 15 | 26 | 29,7 s |

| O que o supervisor mudou | A favor / contra | Diferença em pontos (95%) | p | Casos para confirmar, com 80% de chance |
|---|---|---|---|---|
| Erros ao cliente evitados | 10 / 1 | 6,7 (2,0 a 12,0) | 0,012 | 142 |
| Acertos | 4 / 10 | -4,4 (-9,9 a 1,0) | 0,180 | 410 |

## Segunda prova: 60 casos, com as regras da versão 1 e o supervisor novo

### Acertos de cada versão

| Versão | Decisão certa | Intervalo de 95% | Respondeu sem ajuda | Dessas respostas, estavam certas | Tempo médio | Tempo mediano |
|---|---|---|---|---|---|---|
| Um agente só | 20 de 60 (33%) | 23% a 46% | 46 de 60 | 18 de 46 (39%) | 8,3 s | 7,1 s |
| Etapas fixas | 47 de 60 (78%) | 66% a 87% | 48 de 60 | 42 de 48 (88%) | 16,7 s | 15,9 s |
| Equipe completa | 51 de 60 (85%) | 74% a 92% | 47 de 60 | 45 de 47 (96%) | 24,4 s | 22,6 s |

**As três são diferentes?** Teste Q de Cochran: Q = 55,0, p < 0,001. Só nos erros ao cliente: Q = 43,6, p < 0,001.

### Ganho de uma versão para outra

| Troca | Acertou a mais / a menos | Ganho em pontos percentuais (95%) | p do acerto | p corrigido | Erros ao cliente evitados / criados | p dos erros | p corrigido |
|---|---|---|---|---|---|---|---|
| Um agente só → Etapas fixas | 27 / 0 | 45,0 (31,2 a 55,9) | < 0,001 | < 0,001 | 23 / 1 | < 0,001 | < 0,001 |
| Etapas fixas → Equipe completa | 4 / 0 | 6,7 (0,0 a 14,3) | 0,125 | 0,375 | 4 / 0 | 0,125 | 0,375 |
| Um agente só → Equipe completa | 31 / 0 | 51,7 (37,5 a 62,5) | < 0,001 | < 0,001 | 26 / 0 | < 0,001 | < 0,001 |

### O tempo é diferente?

| Versão | Anderson-Darling | p da normalidade | Posição média (1 é a mais rápida) |
|---|---|---|---|
| Um agente só | 8,61 | < 0,001 | 1,17 |
| Etapas fixas | 2,31 | < 0,001 | 1,95 |
| Equipe completa | 2,20 | < 0,001 | 2,88 |

Teste de Friedman: χ² = 89,4, p < 0,001.

| Troca | Wilcoxon: menor soma | z | p | p corrigido |
|---|---|---|---|---|
| Um agente só → Etapas fixas | 20,0 | 6,59 | < 0,001 | < 0,001 |
| Etapas fixas → Equipe completa | 3,5 | 6,60 | < 0,001 | < 0,001 |
| Um agente só → Equipe completa | 19,5 | 6,59 | < 0,001 | < 0,001 |

### O tempo a mais compensa?

| Troca | Tempo a mais por caso (95%) | Foi mais lenta em | Segundos a mais por acerto extra (95%) | Segundos a mais por erro evitado (95%) |
|---|---|---|---|---|
| Um agente só → Etapas fixas | 8,4 s (7,2 a 9,4) | 55 de 60 | 19 s (14 a 26) | 23 s (17 a 34) |
| Etapas fixas → Equipe completa | 7,7 s (6,2 a 9,4) | 57 de 60 | 115 s (ganho ainda incerto) | 115 s (ganho ainda incerto) |
| Um agente só → Equipe completa | 16,1 s (13,8 a 18,3) | 55 de 60 | 31 s (25 a 41) | 37 s (29 a 51) |

## Primeira prova: 60 casos mais diretos, com as regras da versão 1 e o primeiro supervisor

### Acertos de cada versão

| Versão | Decisão certa | Intervalo de 95% | Respondeu sem ajuda | Dessas respostas, estavam certas | Tempo médio | Tempo mediano |
|---|---|---|---|---|---|---|
| Um agente só | 26 de 60 (43%) | 32% a 56% | 41 de 60 | 22 de 41 (54%) | 8,2 s | 7,0 s |
| Etapas fixas | 56 de 60 (93%) | 84% a 97% | 53 de 60 | 50 de 53 (94%) | 16,0 s | 15,9 s |
| Equipe completa | 56 de 60 (93%) | 84% a 97% | 51 de 60 | 48 de 51 (94%) | 24,0 s | 23,4 s |

**As três são diferentes?** Teste Q de Cochran: Q = 56,2, p < 0,001. Só nos erros ao cliente: Q = 25,6, p < 0,001.

### Ganho de uma versão para outra

| Troca | Acertou a mais / a menos | Ganho em pontos percentuais (95%) | p do acerto | p corrigido | Erros ao cliente evitados / criados | p dos erros | p corrigido |
|---|---|---|---|---|---|---|---|
| Um agente só → Etapas fixas | 31 / 1 | 50,0 (35,1 a 62,1) | < 0,001 | < 0,001 | 18 / 2 | < 0,001 | 0,001 |
| Etapas fixas → Equipe completa | 0 / 0 | 0,0 (-5,2 a 5,2) | 1,000 | 1,000 | 0 / 0 | 1,000 | 1,000 |
| Um agente só → Equipe completa | 31 / 1 | 50,0 (35,1 a 62,1) | < 0,001 | < 0,001 | 18 / 2 | < 0,001 | 0,001 |

### O tempo é diferente?

| Versão | Anderson-Darling | p da normalidade | Posição média (1 é a mais rápida) |
|---|---|---|---|
| Um agente só | 8,50 | < 0,001 | 1,17 |
| Etapas fixas | 2,89 | < 0,001 | 1,98 |
| Equipe completa | 4,38 | < 0,001 | 2,86 |

Teste de Friedman: χ² = 87,7, p < 0,001.

| Troca | Wilcoxon: menor soma | z | p | p corrigido |
|---|---|---|---|---|
| Um agente só → Etapas fixas | 25,0 | 6,55 | < 0,001 | < 0,001 |
| Etapas fixas → Equipe completa | 2,0 | 6,44 | < 0,001 | < 0,001 |
| Um agente só → Equipe completa | 25,0 | 6,55 | < 0,001 | < 0,001 |

### O tempo a mais compensa?

| Troca | Tempo a mais por caso (95%) | Foi mais lenta em | Segundos a mais por acerto extra (95%) | Segundos a mais por erro evitado (95%) |
|---|---|---|---|---|
| Um agente só → Etapas fixas | 7,9 s (6,8 a 8,9) | 55 de 60 | 16 s (12 a 22) | 29 s (20 a 57) |
| Etapas fixas → Equipe completa | 8,0 s (6,7 a 9,6) | 54 de 60 | não houve ganho | não houve ganho |
| Um agente só → Equipe completa | 15,8 s (13,7 a 18,2) | 55 de 60 | 32 s (23 a 46) | 59 s (39 a 116) |
