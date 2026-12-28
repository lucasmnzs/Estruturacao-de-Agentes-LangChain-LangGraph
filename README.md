# Projeto de Estruturação de Agentes com LangChain e LangGraph: uma equipe de IA que atende as reclamações de uma loja fictícia

**Uma equipe de agentes de IA decide melhor que um agente só, e compensa a demora?**

Aqui, cinco agentes atendem as reclamações de uma loja online inventada. Dois **gestores** distribuem e conferem o trabalho.
Três **executores** consultam o pedido, acham a regra e propõem a decisão. Os casos difíceis vão para uma pessoa.

![A loja animada, em pixel art: cada agente na sua mesa](docs/loja.png)

![Mapa da equipe](mapa-da-equipe.svg)

## O resultado

Três versões resolveram os mesmos 60 casos novos, com o mesmo modelo (`qwen3:4b`), uma vez cada:

1. **Um agente só**, que faz tudo.
2. **Etapas fixas**: o trabalho é dividido, mas ninguém confere no fim.
3. **Equipe completa**: um supervisor relê a mensagem, e o caso errado volta para ser refeito.

![Acertos, erros ao cliente e tempo das três versões](resultados.svg)

**Dividir o trabalho foi o grande salto. O supervisor reduziu os erros que sairiam ao cliente, de 6 para 2, mas 60 casos ainda não
provam esse segundo ganho.**

### O ganho vale o tempo?

O tempo por caso cresce quase como 1, 2 e 3. O ganho, não:

| Troca | Acertos a mais | Pode ser acaso? | Tempo a mais por caso | Preço de cada acerto extra |
|---|---|---|---|---|
| Um agente só → etapas fixas | **+45 pontos** (31 a 56) | Não (p < 0,001) | 8,4 s | 19 segundos |
| Etapas fixas → equipe completa | **+6,7 pontos** (0 a 14) | Ainda pode (p = 0,125; corrigido, 0,375) | 7,7 s | 115 segundos |

![Curva de aceitabilidade: a melhor versão conforme o valor de um acerto](aceitabilidade.svg)

- **Primeira troca: compensa.** Dobra o tempo e mais que dobra os acertos.
- **Segunda troca: depende do preço do erro.** Se o ganho se confirmar, são quase 2 minutos de computador para cada erro que deixa de
  chegar ao cliente. Compensa quando consertar o erro depois custa mais que isso.

Os números entre parênteses são o intervalo de 95%. Os testes, as duas provas e os limites da conta estão na
[análise estatística](analise-estatistica.md).

### Onde cada versão erra

![Matrizes de confusão das três versões](matrizes.svg)

Azul é decisão certa. Vermelho é erro **tipo 1**: a loja deu mais do que devia. Laranja é erro **tipo 2**: o cliente recebeu menos do que
tinha direito. Cinza é o caso que foi para uma pessoa sem precisar.

- **O agente só quase não sabe dizer não.** De 16 pedidos que deviam ser negados, negou 2 e aprovou 12.
- **A equipe não cometeu nenhum erro do tipo 1 na decisão.** Negou 10 e passou 6 para uma pessoa. Em um reembolso certo, devolveu o frete a
  mais.
- **O que ainda falta:** 7 dos 9 erros da equipe são casos de desistência, em que o cliente só mudou de ideia.

### Limites

- Casos, regras e programa foram escritos pelo Claude, com aprovação do Lucas nas regras. São casos fictícios, em um só modelo.
- O agente só recebeu menos ajustes que a equipe.
- O programa não mudou durante a prova. Na primeira prova, com outros 60 casos, o supervisor antigo não acrescentou nada, e por isso
  foi refeito. A história completa, com os erros, está no [diário](diario/2026-12-27.md).

## Como funciona por dentro

![Estrutura técnica: o Python lê os casos, o LangGraph organiza os cinco agentes, o Ollama roda o modelo e os registros alimentam a loja animada](estrutura.svg)

| Peça | O que faz | Onde abrir |
|---|---|---|
| **Python** | É a base: a loja, as regras, a nota e os limites | [`loja/`](loja) e [`equipe/`](equipe) |
| **LangGraph** e **LangChain** | O LangGraph define quem trabalha, em que ordem e quando o caso volta. O LangChain liga os agentes ao modelo | [`equipe/grafo.py`](equipe/grafo.py) |
| **Ollama** | Roda o `qwen3:4b` no computador. Os cinco agentes usam o mesmo modelo, com instruções diferentes | http://127.0.0.1:11434 mostra se está ligado |
| **Loja animada** | Repete em pixel art o que os agentes fizeram | Arquivo `loja-animada.html`, com dois cliques |
| **Elasticsearch** (opcional) | Guarda e pesquisa cada passo dos agentes | http://127.0.0.1:9200 |
| **Kibana** (opcional) | O painel dos gestores: acertos, erros, tempo e quem devolveu casos | http://127.0.0.1:5601/app/dashboards#/view/painel-da-loja |

Os endereços com `127.0.0.1` são iguais para todo mundo, mas cada um aponta para o **próprio computador**. Só abrem depois que
o programa estiver ligado nele. Os agentes funcionam sem o Elasticsearch e sem o Kibana.

![Painel do Kibana com o resultado da segunda prova](docs/painel.jpg)

O modelo não foi treinado para esta loja. Os acertos vieram da divisão do trabalho e de limites garantidos por código.

## Como rodar no seu computador

### Só quero ver a loja

Não precisa instalar nada. No GitHub, clique em **Code** e depois em **Download ZIP**. Extraia a pasta e dê dois cliques em
`loja-animada.html`. A página repete atendimentos gravados: nenhum agente trabalha ao vivo nela.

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

**6. Refaça as contas e a loja animada, a partir dos resultados gravados:**

```powershell
.venv\Scripts\python estatistica.py
.venv\Scripts\python -m tela.gerar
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
- [Análise estatística](analise-estatistica.md): os testes, as duas provas e o preço de cada acerto.
- [Detalhamento](detalhamento.md): papéis, falhas, forma de medir e etapas.
- [Diário](diario/2026-12-27.md): o que deu errado e como foi resolvido.
