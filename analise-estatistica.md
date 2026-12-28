# Análise estatística: a equipe compensa?

**Em resumo:** dividir o trabalho entre agentes aumentou muito os acertos, e é muito improvável que seja sorte. O supervisor reduziu os erros que
sairiam ao cliente, mas 60 casos ainda não provam esse segundo ganho. As duas versões levam cerca de duas e três vezes o tempo do agente só.

O caminho até essa conclusão tem oito passos: o experimento, os números, os erros, a escolha dos testes, os acertos, o tempo, o preço e
os limites.

## 1. O experimento

**Pergunta:** uma equipe de agentes decide melhor que um agente só, e o ganho vale a demora?

Três versões do programa receberam **os mesmos 60 casos**, com o mesmo modelo, uma vez cada:

| Versão | Como trabalha |
|---|---|
| Um agente só | Lê, consulta, escolhe a regra e decide sozinho |
| Etapas fixas | Quatro agentes dividem o trabalho, sem ninguém para conferir |
| Equipe completa | As mesmas etapas, mais a checagem que devolve o caso e o supervisor |

De cada caso saíram duas medidas:

- **Acertou ou errou.** A decisão, o valor e a regra precisam estar certos, os três juntos. É uma variável **nominal**, com duas respostas.
- **Quantos segundos levou.** É uma variável **quantitativa**.

Um detalhe do desenho decide tudo o que vem depois: como os casos são os mesmos, as amostras são **dependentes**. O caso S25 do agente só
tem par nas etapas e na equipe. Um caso difícil é difícil para as três.

Os números deste texto são da **segunda prova**, a mais difícil e a única com o supervisor atual. A primeira está no fim.

## 2. O que aconteceu

![Acertos, erros ao cliente e tempo das três versões](resultados.svg)

| Versão | Acertos | Intervalo de 95% | Erros ao cliente | Tempo mediano |
|---|---|---|---|---|
| Um agente só | 20 de 60 (33%) | 23% a 46% | 28 | 7,1 s |
| Etapas fixas | 47 de 60 (78%) | 66% a 87% | 6 | 15,9 s |
| Equipe completa | 51 de 60 (85%) | 74% a 92% | 2 | 22,6 s |

**O que é o intervalo de 95%?** Com outros 60 casos parecidos, a nota não seria exatamente a mesma. O intervalo mostra a faixa de valores
compatível com o que foi visto. É a linha preta do gráfico. Ele foi calculado pela fórmula de **Wilson**, que funciona bem com amostras
pequenas e com porcentagens perto de 0% ou 100%:

$$\frac{p + \dfrac{z^2}{2n} \pm z\sqrt{\dfrac{p(1-p)}{n} + \dfrac{z^2}{4n^2}}}{1 + \dfrac{z^2}{n}}$$

Aqui, $p$ é a proporção de acertos, $n = 60$ e $z = 1{,}96$, o valor que corresponde a 95%.

O intervalo do agente só fica longe dos outros dois. Já os das etapas e da equipe **se cruzam**. É o primeiro sinal de que as duas
diferenças não têm a mesma força. Mas ele não basta: esses intervalos olham cada versão separada e ignoram que os casos são os mesmos.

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
| Um agente só | **14** | 2 | 9 | 35 | 15 | 20 |
| Etapas fixas | 2 | 2 | 7 | 49 | 2 | 47 |
| Equipe completa | **0** | 1 | 8 | 51 | 1 | 51 |

- **O agente só erra dando demais.** De 16 pedidos que devia negar, negou 2 e aprovou 12.
- **As etapas fixas corrigem quase tudo.** Ainda aprovaram 2 desses 16.
- **A equipe não cometeu nenhum erro do tipo 1 na decisão.** Quando não resolve, ela passa para uma pessoa em vez de errar. Houve um deslize no
  valor: no caso S57, reembolsar estava certo, mas ela devolveu R$ 273 em vez de R$ 240, com o frete junto.

**A diagonal não é a nota.** Ela mostra só o tipo de decisão. O agente só reembolsou muita gente que devia reembolsar, mas com o valor ou a regra
errada. Na equipe, a diagonal e a nota são 51 por coincidência: sai um caso com a regra errada e entra um com a decisão certa que foi para
uma pessoa sem precisar.

Separando pelo motivo da reclamação, aparece o ponto fraco que restou:

| Motivo | Casos | Um agente só | Etapas fixas | Equipe completa |
|---|---|---|---|---|
| Defeito | 15 | 10 | 15 | 15 |
| Produto errado | 11 | 2 | 11 | 11 |
| Cobrança duplicada | 8 | 2 | 7 | 8 |
| Atraso | 11 | 5 | 9 | 9 |
| **Desistência** | 15 | 1 | 5 | **8** |

São poucos casos em cada linha, então isso serve de pista, não de prova.

Até aqui, a equipe parece a melhor. Falta a pergunta que os gráficos não respondem: **essas diferenças apareceriam só por sorte?**

## 4. Como os testes foram escolhidos

Três perguntas levam ao teste certo: que tipo de medida é, quantos grupos existem e se as amostras são dependentes.

| O que comparo | Tipo de medida | Grupos | Amostras | Teste geral | Depois, dois a dois |
|---|---|---|---|---|---|
| **Acertos** | Nominal: certo ou errado | 3 | Dependentes | **Q de Cochran** | **McNemar**, com Bonferroni |
| **Tempo** | Quantitativa, sem distribuição normal | 3 | Dependentes | **Friedman** | **Wilcoxon pareado**, com Bonferroni |

**Por que não outros testes conhecidos?**

- **Qui-quadrado, Fisher e teste de duas proporções** pedem amostras independentes. Aqui, os casos são os mesmos.
- **ANOVA para medidas repetidas** pede distribuição normal, e o tempo não segue (passo 6).

**Por que primeiro um teste geral?** Ele responde de uma vez se existe alguma diferença. Só depois faz sentido procurar onde ela está.

**Como ler o p:** é a chance de ver uma diferença deste tamanho, ou maior, se as versões fossem iguais. Uso o limite comum de 5%: abaixo de
0,05, a diferença é chamada de significativa. Acima disso, **não fica provado que são iguais**; só faltou evidência.

## 5. Os acertos são diferentes?

### As três versões juntas: Q de Cochran

- **H0:** as três versões têm a mesma chance de acertar.
- **H1:** pelo menos uma é diferente.
- **Condições:** resposta de dois tipos (sim), três ou mais grupos (sim) e amostras dependentes (sim). O p vem de uma aproximação, que pede casos
  suficientes: uma regra prática é que os casos em que as versões discordam, vezes o número de versões, passem de 24. São 31 × 3 = 93.

$$Q = \frac{(k-1)\left(k\sum C_j^2 - N^2\right)}{kN - \sum L_i^2}$$

- $k = 3$ versões.
- $C_j$ são os acertos de cada versão: 20, 47 e 51.
- $N$ é o total de acertos: 118.
- $L_i$ é quantas versões acertaram cada caso: 20 casos com 3, 27 com 2, 4 com 1 e 9 com nenhuma.

$$Q = \frac{2 \times (3 \times 5210 - 118^2)}{3 \times 118 - 292} = \frac{3412}{62} = 55{,}0$$

**Resultado:** Q = 55,0 e p < 0,001. As três versões **não** acertam igual. O teste não diz qual é diferente; por isso vem o próximo.

### Duas a duas: McNemar

- **H0:** as duas versões têm a mesma chance de acertar.
- **H1:** as chances são diferentes.
- **Condições:** resposta de dois tipos e dois grupos dependentes. Usei a forma **exata**, que não depende de amostra grande.

O McNemar ignora os casos em que as duas acertaram ou as duas erraram. Só os desempates mostram quem é melhor. Entre as etapas e a equipe:

| | Equipe acertou | Equipe errou |
|---|---|---|
| **Etapas acertaram** | 47 | **0** |
| **Etapas erraram** | **4** | 9 |

Se as versões fossem iguais, cada desempate seria como jogar uma moeda. Com $b$ e $c$ desempates para cada lado e $n = b + c$:

$$p = 2\sum_{i=0}^{\min(b,c)} \binom{n}{i}\left(\frac{1}{2}\right)^n$$

Aqui, $b = 0$, $c = 4$ e $p = 2 \times (1/2)^4 = 0{,}125$. Quatro moedas caírem todas do mesmo lado acontece 1 vez em cada 8.

**A correção de Bonferroni:** são três comparações, ou seja, três chances de achar algo por sorte. Para compensar, cada p é multiplicado por 3.

| Comparação | Desempates | p | p corrigido | Ganho em pontos (intervalo de 95%) |
|---|---|---|---|---|
| Agente só → etapas fixas | 27 a 0 | < 0,001 | **< 0,001** | +45,0 (31,2 a 55,9) |
| Etapas fixas → equipe | 4 a 0 | 0,125 | **0,375** | +6,7 (0,0 a 14,3) |
| Agente só → equipe | 31 a 0 | < 0,001 | **< 0,001** | +51,7 (37,5 a 62,5) |

![Ganho de acertos com intervalo de 95%, nas duas provas](ganhos.svg)

**Como ler:** se a linha cruza ou encosta no zero, a diferença pode não existir. As duas comparações com o agente só ficam longe do zero nas duas
provas. A das etapas com a equipe fica em cima dele na primeira e encosta nele na segunda.

O p diz se existe diferença; o ganho diz o **tamanho** dela. O intervalo do ganho usa o método de **Newcombe**, feito para amostras dependentes.

**Resultado:** dividir o trabalho funciona. O ganho da equipe sobre as etapas é **promissor, mas não está provado**. Se o padrão se repetir, seriam
precisos cerca de 135 casos para ter 80% de chance de confirmar, já com a correção.

## 6. O tempo é diferente?

![Distribuição do tempo por caso nas três versões](tempo.svg)

O gráfico mostra duas coisas que decidem o teste. As linhas sobem quase todas juntas: é o **pareamento**. E os pontos não formam um sino:

- **Embaixo, perto de 3 segundos nas etapas e na equipe,** estão os 6 casos sem número de pedido ou com número que não existe. A loja só pede a informação.
- **Em cima,** estão os casos devolvidos para correção e os 12 em que o computador recarregou o modelo. O programa faz isso a cada 5 casos, para
  liberar memória, nos mesmos casos das três versões. Soma uns 7 segundos.

**Primeiro, a normalidade.** O teste de Anderson-Darling tem como H0 que os dados seguem a distribuição normal. Deu p < 0,001 nas três
versões: não seguem. Por isso, em vez da ANOVA, entra o Friedman.

### As três versões juntas: Friedman

- **H0:** as três versões demoram igual.
- **H1:** pelo menos uma é diferente.
- **Condições:** medida que possa ser posta em ordem, três ou mais grupos e amostras dependentes. Não pede distribuição normal.

Em cada caso, a versão mais rápida recebe posição 1, e a mais lenta, 3. Se fossem iguais, a posição média das três seria perto de 2.

$$\chi^2 = \frac{12}{nk(k+1)}\sum R_j^2 - 3n(k+1)$$

$R_j$ é a soma das posições de cada versão: 70, 117 e 173. A conta dá 88,6 e, com o ajuste para empates, **89,4**.

**Resultado:** χ² = 89,4 e p < 0,001. Os tempos são diferentes.

### Duas a duas: Wilcoxon pareado

- **H0:** a diferença de tempo entre as duas versões fica em torno de zero.
- **H1:** não fica.
- **Condições:** medida quantitativa e dois grupos dependentes. As diferenças devem ser mais ou menos simétricas.

O teste põe as diferenças em ordem de tamanho e soma as posições de cada lado. $W$ é a menor das duas somas. Com $n$ diferenças que não são zero:

$$z = \frac{\dfrac{n(n+1)}{4} - W}{\sqrt{\dfrac{n(n+1)(2n+1)}{24}}}$$

| Comparação | Foi mais lenta em | W | z | p corrigido | Tempo médio a mais (intervalo de 95%) |
|---|---|---|---|---|---|
| Agente só → etapas fixas | 55 de 60 | 20,0 | 6,59 | **< 0,001** | 8,4 s (7,2 a 9,4) |
| Etapas fixas → equipe | 57 de 60 | 3,5 | 6,60 | **< 0,001** | 7,7 s (6,2 a 9,4) |
| Agente só → equipe | 55 de 60 | 19,5 | 6,59 | **< 0,001** | 16,1 s (13,8 a 18,3) |

O intervalo do tempo vem do **bootstrap comum**: o programa sorteia de novo os 60 casos, 10 mil vezes, e vê quanto a média varia. O passo 7 mostra como
ele funciona.

**A recarga muda a conclusão?** Não. Sem aqueles 12 casos, a normalidade continua rejeitada, e o Friedman e os três Wilcoxon continuam com
p < 0,001. A diferença média cai um pouco: 7,6 s da primeira troca e 7,3 s da segunda.

**Resultado:** cada versão é mais lenta que a anterior, sem dúvida. Aqui aparece o contraste do projeto: **o custo do supervisor é certo; o ganho
dele, ainda não.**

## 7. O ganho compensa o tempo?

Nenhum teste responde isso, porque depende de quanto custa um erro. O que dá para calcular é o preço de cada acerto a mais:

$$\text{preço} = \frac{\text{segundos a mais nos 60 casos}}{\text{acertos a mais}}$$

| Troca | Segundos a mais | Acertos a mais | Preço de cada acerto |
|---|---|---|---|
| Agente só → etapas fixas | 502 | 27 | **19 s** (14 a 26) |
| Etapas fixas → equipe | 462 | 4 | **115 s**, se o ganho for real |

O tempo médio cresce na proporção de 1, 2 e 2,9, mas o segundo passo rende bem menos. Os erros fáceis já tinham sido resolvidos.

Esse preço é um número só e esconde a incerteza. A **curva de aceitabilidade**, comum em economia da saúde, mostra a decisão inteira: para cada
valor que se dê a um acerto, qual é a probabilidade de cada versão ser a melhor escolha?

$$\text{saldo} = \text{valor do acerto} \times \text{proporção de acertos} - \text{tempo médio}$$

A conta é simples. O difícil é a palavra **probabilidade**: com outros 60 casos, os acertos e os tempos seriam outros. Para medir essa incerteza, usei
um bootstrap, e a escolha do tipo muda o resultado.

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

### Por que não usei o comum

A primeira ideia era o comum. Mas, entre as etapas fixas e a equipe completa, os 60 casos têm 4 ganhos, 56 empates e **nenhuma perda**. Quem sorteia só
entre esses casos nunca vai sortear uma perda.

**Trocar pelo bayesiano puro não resolve**, porque ele também só dá peso ao que foi observado. O que resolve é a **priori**, e o bayesiano aceita uma.

**A priori que usei.** Cada caso tem 8 padrões possíveis de certo e errado nas três versões ($2 \times 2 \times 2$). Cada padrão entrou como meio caso
fictício, com o tempo médio de cada versão:

$$(w_1, \dots, w_{60},\, v_1, \dots, v_8) \sim \text{Dirichlet}(\underbrace{1, \dots, 1}_{60 \text{ casos}},\, \underbrace{0{,}5, \dots, 0{,}5}_{8 \text{ padrões}})$$

Somados, valem 4 casos contra 60 reais, ou 6% do peso. Entre as etapas e a equipe, são 1 ganho, 1 perda e 2 empates: a priori **não torce para nenhum
lado**, só admite que uma perda pode acontecer.

Na teoria, isso é a posteriori de um **processo de Dirichlet** com precisão $k = 4$. A ideia de pôr uma priori no bootstrap bayesiano é de Muliere e
Secchi (1996); com $k = 0$, volta o de Rubin.

### O que cada jeito responde

![Ganho da equipe sobre as etapas em 10 mil sorteios, nos três jeitos](sorteios.svg)

| Jeito | A equipe completa acerta menos que as etapas? | Ela é a melhor escolha, se um acerto vale 5 min? | E se vale 17 min? |
|---|---|---|---|
| Comum | 0% de chance | 92% de chance | 99% |
| Bayesiano puro | 0% | 95% | 99,9% |
| **Bayesiano com priori fraca** | **3,1%** | **86%** | **95%** |

**A segunda coluna olha só os acertos.** É a parte vermelha do gráfico: os sorteios em que a equipe acertou menos que as etapas.

**A terceira junta acertos e tempo**, pelo saldo. Com 5 minutos (300 segundos) por acerto, nos 60 casos:

| Versão | Conta | Saldo |
|---|---|---|
| Um agente só | 300 × 33,3% − 8,3 | 92 |
| Etapas fixas | 300 × 78,3% − 16,7 | 218 |
| **Equipe completa** | 300 × 85,0% − 24,4 | **231** |

O programa refaz essa conta em cada um dos 10 mil sorteios. A equipe ficou em primeiro em 86% deles. Nos outros 14%, ela acertou menos ou acertou um
pouco mais, mas não o bastante para pagar o tempo extra.

### Por que 3,1% é melhor resposta que 0%

Parece estranho: o jeito que escolhi é o **menos favorável à equipe**. Ele admite que ela pode ser pior e baixa a chance de ela ser a melhor escolha.
Escolhi por isso mesmo.

- **O que o 0% diz:** que é **impossível** a equipe acertar menos que as etapas. Esse zero não é uma descoberta. Ele já estava decidido antes do primeiro
  sorteio, porque não havia nenhuma perda para sortear.
- **O que os dados permitem dizer:** que uma perda é **rara**, não que é impossível. É como jogar uma moeda 4 vezes e tirar 4 caras: isso não prova que
  coroa não existe. Aqui, zero perdas em 60 casos ainda combina com uma taxa real de até 4,9% (limite superior exato, com 95% de confiança):

$$(1 - \theta)^{60} = 0{,}05 \;\Rightarrow\; \theta = 1 - 0{,}05^{1/60} = 4{,}9\%$$

- **O que o 3,1% diz:** que é pouco provável a equipe ser pior, mas pode acontecer.

Os 3,1% não são uma boa notícia para a equipe. São uma resposta **mais honesta**, e a conclusão fica mais forte: mesmo com a conta que menos a favorece,
ela continua sendo a melhor escolha quando um acerto vale 5 minutos.

**O que é escolha minha:** o meio caso e o tempo médio dos casos fictícios. O 3,1% depende disso: com um caso inteiro por padrão, ele vira 6,3%, e os 86%
viram 81%. O número exato muda; a melhor escolha, não.

**Resultado:** a curva usa o bayesiano com priori fraca, o mais cuidadoso dos três.

### A curva

![Curva de aceitabilidade das três versões](aceitabilidade.svg)

| Se um acerto a mais vale... | A melhor escolha é | Probabilidade |
|---|---|---|
| até uns 20 segundos | Um agente só | quase 100% em 10 s |
| de 20 segundos a uns 2 minutos | **Etapas fixas** | 97% em 1 min |
| mais que uns 2 minutos | **Equipe completa** | 86% em 5 min |

**Cuidado:** a curva não contradiz o p de 0,375. O teste pergunta se há prova de que o ganho existe. A curva pergunta em que apostar **com o que se
sabe hoje**.

O trabalho da pessoa que recebe os casos difíceis não entrou na conta, porque não foi medido. Foram para ela sem precisar 9 casos do agente
só, 7 das etapas fixas e 8 da equipe.

## 8. Conclusão e limites

| Pergunta | Resposta | Força da evidência |
|---|---|---|
| Dividir o trabalho melhora os acertos? | Sim, +45 pontos | Forte, nas duas provas |
| A equipe completa melhora mais? | Talvez, +6,7 pontos | Fraca: p corrigido de 0,375 |
| Cada versão demora mais? | Sim | Forte |
| O tempo compensa? | Nas etapas, sim. Na equipe, depende do preço do erro | Conta, não teste |

- **A escolha dos testes:** só o McNemar foi definido antes das provas. Os outros testes e a correção vieram depois de ver as notas. Isso
  pede cuidado, mas a escolha seguiu o tipo dos dados, e não o resultado.
- **A equipe não é só o supervisor.** Dos 4 acertos a mais, 2 vieram dele e 2 da checagem que devolve o caso.
- **As duas provas não foram somadas.** A dificuldade dos casos e o supervisor mudaram entre elas.
- **Os casos são fictícios** e foram escritos pela mesma IA que escreveu o programa.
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
- **Curva de aceitabilidade:** Fenwick, E.; Claxton, K.; Sculpher, M. (2001). [Representing uncertainty: the role of cost-effectiveness acceptability
  curves](https://doi.org/10.1002/hec.635). *Health Economics*, 10(8), 779-787.

---

# Tabelas completas

Geradas por `python estatistica.py`, a partir das notas gravadas em `resultados/`.

<!-- calculado -->

## Segunda prova: 60 casos mais difíceis, com o supervisor novo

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

## Primeira prova: 60 casos mais diretos, com o primeiro supervisor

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
