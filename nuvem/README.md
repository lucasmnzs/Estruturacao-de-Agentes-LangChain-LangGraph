# A equipe na nuvem

É a mesma equipe de [`equipe/grafo.py`](../equipe/grafo.py), reescrita em JavaScript para rodar de graça na Cloudflare. Ela atende o desafio "Tente enganar a equipe" do jogo.

| Arquivo | O que faz |
|---|---|
| [`equipe.js`](equipe.js) | Os cinco agentes, a checagem por código e a ordem do trabalho |
| [`dados.js`](dados.js) | Regras, pedidos, instruções e cartas. Feito por [`exportar.py`](exportar.py), direto do Python |
| [`modelo.js`](modelo.js) | O único arquivo que conhece o modelo da nuvem, o Gemma 4 26B |
| [`worker.js`](worker.js) | Recebe a reclamação, controla a cota e devolve cada passo na hora |
| [`local.mjs`](local.mjs) | O jogo completo no computador, com o qwen3:4b e sem gastar cota |
| [`prova.mjs`](prova.mjs) | A quarta prova com o modelo da nuvem |

## É igual à versão em Python?

A ordem do trabalho, sim. Um teste refaz os 135 casos da quarta prova com as respostas gravadas dos agentes: as 695 perguntas ao modelo saem iguais, letra por letra, e também as decisões e as cartas.

O **modelo** é outro. Por isso, os 115 acertos da prova não valem para a nuvem. O acerto com o Gemma 4 26B **não foi medido ainda**.

## Custo e limites

O plano grátis da Cloudflare dá 10 mil neurônios (a unidade de uso dela) por dia. Passar disso gera erro, não cobrança.

- O jogo para em 5 mil neurônios por dia. A conta estimada é de umas 100 reclamações.
- Cada pessoa pode enviar 10 reclamações por dia, e cada uma tem até 600 letras.
- A mensagem vai para a IA da Cloudflare e não é guardada pelo programa. Do endereço de quem joga, fica só um código embaralhado, trocado no dia seguinte.

## Publicar

O jogo está em https://estruturacao-de-agentes-langchain-langgraph.lucca-menezes.workers.dev/. O projeto na Cloudflare está ligado à branch `main` deste repositório: **cada `push` na `main` publica de novo, sozinho**.

Para montar do zero, em [Workers & Pages](https://dash.cloudflare.com), importe o repositório do GitHub e preencha:

| Campo | Valor |
|---|---|
| Nome | O mesmo `name` do arquivo [`wrangler.jsonc`](wrangler.jsonc) |
| Branch | `main` |
| Root directory | `nuvem` |
| Build command | Vazio |
| Deploy command | `npx wrangler deploy` |

O aviso "No active routes" no painel não é um erro. Ele fala de domínio próprio, e o jogo usa o endereço grátis `workers.dev`.

## Testar no computador

Com o Ollama aberto e o [Node](https://nodejs.org) instalado:

```powershell
node nuvem/local.mjs
```

Depois, abra http://127.0.0.1:8790.
