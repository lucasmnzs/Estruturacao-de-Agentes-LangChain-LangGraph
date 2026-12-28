<p align="center">
  <a href="https://estruturacao-de-agentes-langchain-langgraph.lucca-menezes.workers.dev/"><img src="docs/icone.svg" width="200" alt="Ícone do jogo: um rosto metade gente e metade robô, no balcão de uma loja, em pixel art"></a>
</p>

# Projeto de Estruturação de Agentes com LangChain e LangGraph: uma equipe de IA que atende as reclamações de uma loja fictícia

**Uma equipe de agentes de IA decide melhor que um agente só, e compensa a demora?**

## Você contra a equipe

Decida cinco reclamações antes dos agentes e veja quem acerta mais. Abre no navegador, no computador ou no celular, sem instalar nada.

Depois, **tente enganar a equipe**: você escreve a reclamação, e os agentes respondem ao vivo, [na nuvem](nuvem/README.md).

**[▶ Jogar agora](https://estruturacao-de-agentes-langchain-langgraph.lucca-menezes.workers.dev/)**

[![O jogo: alguém conta que a gata rasgou a cortina, os agentes trabalham no caso e cinco botões esperam a sua decisão](docs/jogo.jpg)](https://estruturacao-de-agentes-langchain-langgraph.lucca-menezes.workers.dev/)

## O projeto

Aqui, cinco agentes atendem as reclamações de uma loja online inventada. Dois **gestores** distribuem e conferem o trabalho.
Três **executores** consultam o pedido, acham a regra e propõem a decisão. Os casos difíceis vão para uma pessoa.

A loja tem [21 regras](regras.md): defeito, desistência, atraso, produto errado ou incompleto, entrega parcial, cobrança em dobro, pedido cancelado,
dano causado pelo cliente e até a mensagem que não explica o problema.

> **Aviso:** as regras são fictícias e simplificadas, só para estudo. Não representam a lei brasileira de defesa do consumidor.

![A loja animada, em pixel art: cada agente na sua mesa](docs/loja.png)

![Mapa da equipe](mapa-da-equipe.svg)

## O resultado

Três versões resolveram os mesmos 135 casos novos, com o mesmo modelo (`qwen3:4b`), uma vez cada:

1. **Um agente só**, que faz tudo.
2. **Etapas fixas**: o trabalho é dividido, mas ninguém confere no fim.
3. **Equipe completa**: um código confere cada proposta e devolve a que não combina com as regras, e um supervisor relê a mensagem.

![Acertos, erros ao cliente e tempo das três versões](resultados.svg)

**Dividir o trabalho quase dobrou os acertos. A equipe completa acertou ainda mais, e quem trouxe esse ganho foi a checagem por código, não o supervisor.**

### O ganho vale o tempo?

| Troca | Acertos a mais | Pode ser acaso? | Tempo a mais por caso | Preço de cada acerto extra |
|---|---|---|---|---|
| Um agente só → etapas fixas | **+38 pontos** (26 a 48) | Não (p < 0,001) | 12,5 s | 33 segundos |
| Etapas fixas → equipe completa | **+6 pontos** (0,5 a 11,6) | Pode (p = 0,057; corrigido, 0,172) | 8,7 s | 147 segundos, se o ganho for real |

![Curva de aceitabilidade: a melhor versão conforme o valor de um acerto](aceitabilidade.svg)

A melhor escolha depende de quanto vale um acerto, em tempo de computador: até 34 segundos, um agente só; até uns 2 minutos e meio, etapas fixas; acima disso,
a equipe completa.

### O supervisor vale a pena?

O registro guarda a decisão que estava pronta quando o supervisor entrou. Assim, dá para comparar a **mesma equipe** com e sem ele:

| 135 casos | Sem supervisor | Com supervisor |
|---|---|---|
| Acertos | 115 | 115 |
| Erros que chegam ao cliente | 12 | **9** |
| Tempo médio por caso | 23,5 s | 31,9 s |

**Não deu para confirmar.** Ele evitou 4 erros e criou 1 (p = 0,375). O critério, [escrito antes da prova](casos/criterio-da-quarta-prova.md), pedia
menos erros com p abaixo de 0,05, sem perder acertos. Só a segunda parte foi cumprida. Com um efeito tão pequeno, seriam precisos cerca de 590 casos para confirmar.

Já a **checagem por código** consertou 8 casos e não estragou nenhum, quase sem gastar tempo.

Os números entre parênteses são o intervalo de 95%. Os testes, as quatro provas e os limites da conta estão na
[análise estatística](analise-estatistica.md).

### Onde cada versão erra

![Matrizes de confusão das três versões](matrizes.svg)

Azul é decisão certa. Vermelho é erro **tipo 1**: a loja deu mais do que devia. Laranja é erro **tipo 2**: o cliente recebeu menos do que
tinha direito. Cinza é o caso que foi para uma pessoa sem precisar.

- **O agente só quase não sabe dizer não.** De 45 pedidos que deviam ser negados, negou 19 e aprovou 24.
- **O erro mais comum da equipe:** ver "vários problemas" onde havia um só, em 6 casos.

### Como chegou até aqui

| | Prova 1 | Prova 2 | Prova 3 | Prova 4 |
|---|---|---|---|---|
| Regras | 11 | 11 | 21 | 21 |
| Supervisor | primeiro | segundo | segundo, com as regras novas | terceiro |
| Casos novos | 60 | 60 | 135 | 135 |
| Um agente só | 43% | 33% | 37% | 41% |
| Etapas fixas | 93% | 78% | 73% | 79% |
| Equipe completa | 93% | 85% | 70% | 85% |

Na prova 3, o supervisor estragou 10 decisões que já estavam certas. Ele foi refeito: agora precisa **copiar o trecho** da mensagem que prova o problema e, se discorda do
coordenador, há um **desempate às cegas**. Os casos mudam de uma prova para outra, então as notas não são comparáveis ao pé da letra.

### Limites

- Regras e programa foram escritos pelo Claude, com aprovação do Lucas. As mensagens da prova foram escritas por um agente de IA que não viu as
  instruções da equipe. São casos fictícios, em um só modelo.
- O agente só recebeu menos ajustes que a equipe. A regra R20 não apareceu na prova.
- O programa não mudou durante a prova nem depois dela. A história completa, com os erros, está no
  [diário](diario/2026-12-28.md).

## Como funciona por dentro

![Estrutura técnica: o Python lê os casos, o LangGraph organiza os cinco agentes, o Ollama roda o modelo e os registros alimentam a loja animada](estrutura.svg)

| Peça | O que faz | Onde abrir |
|---|---|---|
| **Python** | É a base: a loja, as [regras](regras.md), a nota e os limites | [`loja/`](loja) e [`equipe/`](equipe) |
| **LangGraph** e **LangChain** | O LangGraph define quem trabalha, em que ordem e quando o caso volta. O LangChain liga os agentes ao modelo | [`equipe/grafo.py`](equipe/grafo.py) |
| **Ollama** | Roda o `qwen3:4b` no computador. Os cinco agentes usam o mesmo modelo, com instruções diferentes | http://127.0.0.1:11434 mostra se está ligado |
| **Loja animada** | Repete em pixel art o que os agentes fizeram | Arquivo `loja-animada.html`, com dois cliques |
| **Jogo** | Você contra a equipe, com os casos da prova | [No ar](https://estruturacao-de-agentes-langchain-langgraph.lucca-menezes.workers.dev/), ou no arquivo [`jogo/index.html`](jogo/index.html), feito por [`tela/jogo.py`](tela/jogo.py) |
| **Equipe na nuvem** | A mesma equipe em JavaScript, com o modelo Gemma 4 26B, para o desafio do jogo. O acerto com esse modelo não foi medido ainda | Pasta [`nuvem`](nuvem/README.md) |
| **Loja ao vivo** | A mesma página, com um formulário: os agentes resolvem a reclamação que você escrever | http://127.0.0.1:8765, depois de rodar [`tela/ao_vivo.py`](tela/ao_vivo.py) |
| **Elasticsearch** (opcional) | Guarda e pesquisa cada passo dos agentes | http://127.0.0.1:9200 |
| **Kibana** (opcional) | O painel dos gestores: acertos, erros, tempo e quem devolveu casos | http://127.0.0.1:5601/app/dashboards#/view/painel-da-loja |

Os endereços com `127.0.0.1` são iguais para todo mundo, mas cada um aponta para o **próprio computador**. Só abrem depois que
o programa estiver ligado nele. Os agentes funcionam sem o Elasticsearch e sem o Kibana.

![Painel do Kibana com o resultado da quarta prova](docs/painel.jpg)

O modelo não foi treinado para esta loja. Os acertos vieram da divisão do trabalho e de limites garantidos por código.

## Como rodar no seu computador

### Quero jogar contra os agentes

[Abra o jogo no navegador](https://estruturacao-de-agentes-langchain-langgraph.lucca-menezes.workers.dev/). Para jogar sem internet, baixe o projeto como no item abaixo e abra `jogo/index.html`. São cinco reclamações: você decide, e só depois vê o que a equipe decidiu. O jogo usa as respostas gravadas da
quarta prova. Não precisa instalar nada, e nenhuma IA roda na partida. O desafio "Tente enganar a equipe" só funciona pela internet.

No jogo, vale só a decisão: a equipe acerta 118 das 135. Na prova, a regra e o valor também contam, e por isso a nota é 115.

### Só quero ver a loja

Não precisa instalar nada. No GitHub, clique em **Code** e depois em **Download ZIP**. Extraia a pasta e dê dois cliques em
`loja-animada.html`. A página repete atendimentos gravados. Para ver os agentes ao vivo,
[instale o projeto](#quero-escrever-a-minha-reclamação).

### Quero rodar os agentes

Estas instruções partem de um Windows sem nada instalado.

**O computador**

| | Testado com | Observação |
|---|---|---|
| Sistema | Windows 11 | Linux e Mac: não testado ainda |
| Memória | 16 GB | Com menos: não testado ainda |
| Placa de vídeo | RX 580, de 8 GB | O modelo ocupa 3,2 GB dela. Sem placa, o Ollama usa o processador e fica mais lento: não medido ainda |
| Espaço em disco | cerca de 6,5 GB | Ollama 3,8 GB, modelo 2,5 GB e bibliotecas 0,1 GB |
| Internet | Só para instalar | Depois, os agentes funcionam sem internet |

**Os programas, todos gratuitos**

| Programa | Para quê | Precisa? |
|---|---|---|
| [Python 3.13](https://www.python.org/downloads/) | Rodar o projeto | Sim |
| [Ollama](https://ollama.com/download) | Rodar o modelo de IA | Sim |
| [Git](https://git-scm.com/downloads) | Baixar o projeto por comando | Não, o ZIP resolve |
| [Docker Desktop](https://www.docker.com/products/docker-desktop/) | Ligar o Elasticsearch e o Kibana | Só para o painel |

**1. Instale o Python e o Ollama.** Abra o PowerShell e rode:

```powershell
winget install -e --id Python.Python.3.13
winget install -e --id Ollama.Ollama
```

Feche o PowerShell e abra de novo, para ele reconhecer os programas.

**2. Entre na pasta do projeto.** No Explorador de Arquivos, abra a pasta extraída, clique na barra de endereço, escreva
`powershell` e aperte Enter.

**3. Baixe o modelo e as bibliotecas.** Só na primeira vez:

```powershell
ollama pull qwen3:4b
py -3.13 -m venv .venv
.venv\Scripts\python -m pip install -r requirements.txt
```

**4. Confira se está tudo certo.** Os testes não usam o modelo e levam poucos segundos:

```powershell
.venv\Scripts\python -m pytest testes
```

**5. Veja a equipe resolver um caso, e depois os dez mais simples:**

```powershell
.venv\Scripts\python rodar.py --so T01
.venv\Scripts\python rodar.py
```

Para escolher a versão, use `--versao sozinho`, `etapas` ou `equipe`. Para trocar o modelo, `--modelo`.

### Quero escrever a minha reclamação

Depois dos passos 1 a 3, com o Ollama aberto, rode:

```powershell
.venv\Scripts\python -m tela.ao_vivo
```

A loja abre no navegador. Escolha um pedido fictício, conte o problema com as suas palavras e veja os agentes trabalharem **ao vivo**.
Para fechar, aperte `Ctrl + C` no PowerShell.

![A loja ao vivo: dois agentes trabalhando em uma reclamação recém-escrita](docs/ao-vivo.jpg)

- **Tempo:** nos testes, cerca de 20 a 40 segundos por reclamação. A primeira demora mais, porque o modelo precisa abrir.
- **Privacidade:** a mensagem não sai do computador e é apagada no fim do atendimento. Só este computador consegue abrir a página.
- **Limite:** a IA pode errar, e esses atendimentos não têm nota. A equipe é a mesma da quarta prova, sem nenhuma mudança.

### Quero comparar as minhas próprias versões

O notebook [`analise.ipynb`](analise.ipynb) é um roteiro de análise estatística que você pode reaproveitar. Ele recebe uma tabela com quatro colunas (caso, versão,
acertou, segundos) e mostra, passo a passo:

1. os acertos e o tempo de cada versão;
2. onde cada uma erra, com os erros do tipo 1 e do tipo 2;
3. qual teste usar e por quê;
4. se as diferenças podem ser acaso;
5. se o ganho compensa o tempo;
6. quantos casos faltam para confirmar.

Cada passo traz a pergunta, a conta, o gráfico, como ler e **um espaço para a sua conclusão**. Ele aceita de 2 a 6 versões, com qualquer nome, e já vem com os
dados da nossa prova como exemplo. Não usa IA. No GitHub, dá para ler sem instalar nada.

Para rodar:

```powershell
.venv\Scripts\python -m pip install -r requirements-notebook.txt
.venv\Scripts\python -m jupyter lab analise.ipynb
```

O Jupyter é gratuito. Quem tem o Anaconda já tem tudo: basta abrir o arquivo por ele.

### Quero refazer as contas

Estes comandos refazem as contas, a loja animada e o jogo, a partir dos resultados gravados:

```powershell
.venv\Scripts\python estatistica.py
.venv\Scripts\python -m tela.gerar
.venv\Scripts\python -m tela.jogo
.venv\Scripts\python -m nuvem.exportar
```

### Quero ver o painel no Kibana

É opcional e ocupa cerca de 2,3 GB de memória. Com o Docker Desktop aberto e os agentes parados:

```powershell
docker compose -f elastico/docker-compose.yml up -d
.venv\Scripts\python -m elastico.enviar
.venv\Scripts\python -m elastico.painel
```

Abra o [painel](http://127.0.0.1:5601/app/dashboards#/view/painel-da-loja). Na primeira vez, o Kibana leva alguns minutos para
responder. Ele roda **sem senha**, só para este computador. Para desligar:

```powershell
docker compose -f elastico/docker-compose.yml stop
```

## Custo

Zero em dinheiro. O modelo roda no computador, pelo Ollama, e as bibliotecas são gratuitas. Todos os clientes, pedidos
e regras são fictícios.

## Leia

- [Manual básico](manual.md): o que é cada peça, em palavras simples.
- [Regras da loja](regras.md): as 21 regras e quem decide o quê.
- [Análise estatística](analise-estatistica.md): os testes, as quatro provas e o preço de cada acerto.
- [Notebook de análise](analise.ipynb): o mesmo roteiro, para você usar com os seus dados.
- [Detalhamento](detalhamento.md): papéis, falhas, forma de medir e etapas.
- Diário: o que deu errado e como foi resolvido, na [versão 1](diario/2026-12-27.md) e na [versão 2 e no supervisor novo](diario/2026-12-28.md).
