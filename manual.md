# Manual básico: como funciona uma equipe de agentes

Escrito em 27/12/2026. O exemplo é uma loja online fictícia. A equipe já
roda no computador e passou por quatro provas; o resultado está no [README](README.md).

## 1. As palavras principais

| Palavra | O que é | Na loja |
|---|---|---|
| **Modelo** | A IA que lê e escreve texto | O "cérebro" que os agentes usam |
| **Agente** | Um modelo com um papel, instruções e ferramentas | Um funcionário |
| **Ferramenta** | Uma função de código que o agente pode chamar | O sistema de pedidos |
| **Estado** | A ficha do caso, com tudo o que já foi descoberto | A pasta que passa de mesa em mesa |
| **Orquestração** | As regras de quem trabalha, em que ordem e quando para | O organograma e o processo da empresa |
| **Alçada** | O limite do que alguém pode aprovar sozinho | "Acima deste valor, só uma pessoa" |

Todos os agentes podem usar o **mesmo modelo**. O que muda é o papel, a instrução e as ferramentas de cada um.

## 2. O mapa da loja

![Mapa da equipe: a mensagem vai ao coordenador, que aciona pedidos e políticas; o atendente propõe, o código checa e o supervisor aprova, pede o desempate do coordenador ou passa para uma pessoa](mapa-da-equipe.svg)

Este mapa foi desenhado à mão. O LangGraph gera um mapa mais simples a partir do próprio código, com
`rodar.py --mapa`. Comparar os dois mostra se o programa segue o desenho.

## 3. Quem faz o quê

| Agente | Tipo | Recebe | Entrega |
|---|---|---|---|
| **Coordenador** | Gestor | A mensagem do cliente | O motivo, o número do pedido e as tarefas |
| **Pedidos** | Executor | O número do pedido | Fatos: valor, datas e situação da entrega |
| **Políticas** | Executor | O motivo | Os códigos das regras do assunto |
| **Atendente** | Executor | Os fatos e a regra | Decisão, valor e regra usada |
| **Supervisor** | Gestor | Só a mensagem do cliente | O motivo que ele entendeu, com o trecho que prova |

### Um caso, do começo ao fim

1. O cliente escreve: "Meu fone chegou quebrado, quero o dinheiro de volta. Pedido 1042."
2. O **coordenador** anota: motivo "produto com defeito", pedido 1042.
3. O agente de **pedidos** consulta o sistema: R$ 120, entregue há 3 dias.
4. O agente de **políticas** separa as [regras](regras.md) de defeito: até 30 dias, troca ou reembolso; depois disso, negado.
5. O **atendente** vê que 3 dias cabem no prazo e propõe: reembolsar R$ 120. A carta sai de um texto fixo.
6. O **código** confere: o pedido existe, a regra existe e o valor não passa do que foi pago.
7. O **supervisor** relê a mensagem sem ver a proposta. Entendeu o mesmo motivo, então o caso segue.

Os valores e prazos acima são inventados para o exemplo.

**E se o supervisor discordar?** O coordenador desempata. Ele recebe as duas leituras sem saber de quem é cada uma e responde duas vezes, com a ordem trocada. Se
escolher sempre a do supervisor, o caso é refeito com o outro motivo. Se mudar de resposta, ele não tem certeza, e o caso quase sempre vai para uma pessoa.

## 4. Como se faz a gestão

- **Formato fixo:** cada agente devolve uma ficha com campos definidos, não um texto solto.
- **Código antes de IA:** o que dá para conferir com uma conta ou consulta não depende da opinião de um modelo.
- **Limite de voltas:** depois de duas devoluções, o caso vai para uma pessoa. Sem limite, eles poderiam se corrigir
  para sempre.
- **Alçada garantida por código:** o limite de valor não fica só na instrução, porque um modelo pode desobedecer.
- **Registro:** cada passo guarda quem fez, o que recebeu, o que entregou e quanto demorou.

### Quando algo dá errado

| Falha | O que acontece |
|---|---|
| Um agente demora demais | O tempo esgota e ele tenta mais uma vez |
| Ele falha de novo | O caso vai para uma pessoa, com aviso do que faltou |
| A resposta vem fora do formato | É recusada e pedida de novo, com o motivo |
| O pedido não existe | O caso para e pede o número certo; ninguém inventa dados |
| O agente cita uma regra que não existe | A checagem por código barra |
| O programa fecha no meio | Continua do último passo salvo |

**Regra principal:** nenhuma falha fica escondida.

## 5. O que é cada tecnologia

| Tecnologia | O que é | Comparação simples | Na loja |
|---|---|---|---|
| **Ollama** | Programa que roda modelos no seu computador | A sala onde o cérebro trabalha | Roda o modelo sem API paga |
| **LangChain** | Biblioteca com peças prontas para usar modelos | A caixa de ferramentas | Liga o modelo às ferramentas |
| **LangGraph** | Biblioteca que controla o caminho dos agentes | O organograma e o processo | Define ordem, voltas, paradas e retomada |
| **Pydantic** | Biblioteca que confere o formato dos dados | O formulário com campos obrigatórios | Barra resposta fora do padrão |
| **SQLite** | Banco de dados em um único arquivo | O arquivo da empresa | Busca as regras e salva o ponto de parada |
| **Elasticsearch** | Banco feito para buscar em textos e registros | O arquivista que acha tudo rápido | Guarda e pesquisa os passos |
| **Kibana** | Telas e gráficos sobre o Elasticsearch | O painel na parede do gestor | Mostra erros, demora e devoluções |

**Elastic Stack** é o nome do conjunto do Elasticsearch com o Kibana e com programas que transportam dados
(Logstash e Beats). Usaríamos só os dois primeiros.

**LangChain ou LangGraph?** Eles se completam. Os agentes do LangChain rodam sobre o LangGraph, e o LangGraph também
funciona sozinho.

## 6. A vida de um agente

| Fase | O que se faz | Ferramenta principal |
|---|---|---|
| **1. Criação** | Definir papel, instrução, ferramentas e formato da entrega | LangChain e Pydantic |
| **2. Orquestração** | Ligar os agentes e definir voltas e paradas | LangGraph |
| **3. Medição** | Rodar casos com resposta conhecida e contar os acertos | Código nosso |
| **4. Gestão** | Acompanhar erros, demora e devoluções | Registros e Kibana |
| **5. Manutenção** | Corrigir e rodar **todos** os casos de novo, para ver se algo piorou | Os mesmos casos |
| **6. Otimização** | Mudar uma coisa por vez e comparar: instrução, modelo ou número de agentes | Os mesmos casos |

Otimizar também pode ser **tirar** um agente que não ajuda.

Parte dos casos fica guardada para o teste final. Se ajustarmos tudo olhando os mesmos casos, a nota sobe sem que a
equipe tenha melhorado de verdade.

## 7. Quanto custa

**Em dinheiro, zero.** O modelo roda no computador e as bibliotecas são gratuitas. O Elastic tem um plano local
gratuito, o Basic.

**O custo é tempo.** No projeto 1, o qwen3:4b levou 28 segundos por resposta (mediana). Aqui, os textos são
mais curtos: a equipe levou **30,5 segundos** por caso (mediana dos 135 casos da quarta prova).

O Elastic também pesa na memória: a documentação pede pelo menos 4 GB para o Docker. Por isso ele entra depois, com a
equipe pequena já funcionando.

## 8. Dá para ver os agentes trabalhando?

Dá, e há dois tipos de tela:

| Tipo | O que mostra | Faz parte do LangGraph? |
|---|---|---|
| **Mapa do processo** | As etapas e o que passou por cada uma | Sim. O LangSmith Studio, da mesma empresa, mostra e depura o mapa |
| **Escritório animado** | Bonequinhos em mesas, como em um jogo | Não. É uma tela à parte, que lê o que os agentes fazem |

A tela **não comanda** os agentes. Ela só mostra o que está nos registros. Por isso, os registros vêm primeiro.

Há projetos prontos de escritório animado. O PixelPulse informa ter ligação com o LangGraph; ele **não foi testado**.

## 9. Fontes

- [LangChain: visão geral](https://docs.langchain.com/oss/python/langchain/overview)
- [LangGraph: visão geral](https://docs.langchain.com/oss/python/langgraph/overview)
- [Instalação local do Elastic](https://github.com/elastic/start-local)
- [Elasticsearch no Docker](https://www.elastic.co/docs/deploy-manage/deploy/self-managed/install-elasticsearch-docker-basic)
- [LangSmith Studio](https://docs.langchain.com/langsmith/studio)
- [PixelPulse](https://pypi.org/project/pixelpulse-dashboard/)
