"""O organograma. Monta as três versões: 'sozinho', 'etapas' e 'equipe'."""
import json
import operator
import re
from typing import Annotated, TypedDict

from langgraph.graph import END, START, StateGraph

from equipe import fichas
from equipe.modelo import FalhaAgente, pedir
from equipe.registro import anotar
from loja import cartas
from loja.dados import LIMITE, REGRA, buscar_regras, consultar_pedido, so_as_que_valem, vale

MAX_DEVOLUCOES = 2

DECIDIR = """Decisões: reembolsar, trocar, negar ou pedir_informacao.
- As regras que você recebe já foram comparadas com os prazos e números do pedido.
- O sistema vale mais que a palavra do cliente.
- Escolha a única regra que trata do motivo da reclamação e use o id dela.
- valor é o dinheiro devolvido. Só é maior que zero quando a decisão é reembolsar."""

INSTRUCOES = {
    "coordenador": """Você é o coordenador do atendimento de uma loja online. Leia a mensagem do cliente e preencha a ficha.
Motivos: defeito (quebrado ou não funciona), arrependimento (desistiu da compra), atraso (não chegou),
produto_errado (veio outro produto), cobranca_duplicada (cobrado duas vezes).
numero_pedido: só se o cliente escreveu o número. Se não escreveu, use null.""",
    "pedidos": """Você cuida dos pedidos de uma loja online. Compare a mensagem do cliente com o registro do sistema.
Em fatos_importantes, diga em português os dias, valores e situação que importam para a reclamação.
Em contradicao, diga o que o cliente afirmou diferente do sistema. Se nada for diferente, use null.""",
    "politicas": """Você conhece as regras de uma loja online. Escolha todas as regras que tratam do motivo da reclamação,
inclusive as que têm prazos diferentes. Entregue só os códigos.""",
    "atendente": "Você é o atendente de uma loja online. Com os fatos e as regras, decida o caso.\n" + DECIDIR,
    "supervisor": """Você é o supervisor do atendimento de uma loja online. Leia a mensagem do cliente com atenção, sem adivinhar.
- problema: em uma frase curta, por que o cliente está reclamando.
- comprou: o que o cliente comprou. recebeu: o que chegou na casa dele, ou "nada" se não chegou.
Depois responda com true ou false:
- recebeu_outra_coisa: a loja errou e enviou item, modelo, cor ou tamanho diferente do que o cliente comprou.
- estragado_ou_nao_funciona: o produto tem defeito, veio quebrado ou não funciona direito.
- ainda_nao_chegou: a entrega está atrasada e o cliente não recebeu.
- cobrado_mais_de_uma_vez: o cliente reclama de cobrança repetida.
- so_mudou_de_ideia: a loja não errou e o produto funciona. O cliente desistiu, não gostou, achou que não combina ou não precisa mais.
Só uma delas é true: a causa principal da reclamação. Pedir o dinheiro de volta não é mudar de ideia.""",
    "sozinho": """Você atende sozinho as reclamações de uma loja online. A cada passo, escolha uma acao:
- consultar_pedido: preencha numero_pedido.
- buscar_regras: preencha busca com o assunto da reclamação.
- responder: preencha proposta com a decisão final.
Consulte o pedido e as regras antes de responder. Se o cliente não deu o número, não invente.\n""" + DECIDIR,
}


class Caso(TypedDict, total=False):
    id: str
    mensagem: str
    triagem: dict
    pedido: dict | None
    fatos: dict
    regras: list
    proposta: dict
    devolucoes: int
    motivo_devolucao: str | None
    falhas: Annotated[list, operator.add]
    revisto: bool
    encaminhar: str | None
    carta: str
    destino: str


def _texto(**partes):
    return "\n\n".join(f"{n}:\n{v if isinstance(v, str) else json.dumps(v, ensure_ascii=False)}" for n, v in partes.items() if v is not None)


def numero_na_mensagem(numero, mensagem):
    return str(numero) in re.findall(r"\d+", mensagem)


PERGUNTA = {"defeito": "estragado_ou_nao_funciona", "produto_errado": "recebeu_outra_coisa", "atraso": "ainda_nao_chegou",
            "cobranca_duplicada": "cobrado_mais_de_uma_vez", "arrependimento": "so_mudou_de_ideia"}
NOME = {"defeito": "defeito", "produto_errado": "produto errado", "atraso": "atraso", "cobranca_duplicada": "cobrança duplicada", "arrependimento": "arrependimento"}


def supervisionar(modelo, id, mensagem, motivo):
    """Uma segunda leitura da mensagem, sem ver a proposta: quando via, o supervisor concordava com o erro.
    Números e valores ficam com a checagem por código. Devolve o veredito e o que dizer a quem errou."""
    f = pedir(modelo, "supervisor", INSTRUCOES["supervisor"], _texto(mensagem=mensagem), fichas.Parecer, id)
    vistos = [m for m, pergunta in PERGUNTA.items() if getattr(f, pergunta)]
    if "produto_errado" in vistos and f.veio_o_mesmo():
        vistos.remove("produto_errado")
    if vistos == [motivo]:
        return "aprovar", None
    if len(vistos) == 1:
        return "devolver", f"O motivo parece ser {NOME[vistos[0]]}, e não {NOME[motivo]}. {f.problema}"
    return "pessoa", f"O supervisor não teve certeza do motivo. {f.problema}"


def checar(proposta, pedido):
    """A checagem por código: devolve o erro, ou None. Confere números; o motivo da reclamação é trabalho dos agentes."""
    regra = REGRA.get(proposta["regra"])
    if regra is None:
        return f"A regra {proposta['regra']} não existe."
    if not vale(regra, pedido):
        return f"A regra {regra['id']} não vale para este pedido, pelos números do sistema."
    if proposta["decisao"] not in regra["decisao"]:
        return f"A regra {regra['id']} não permite {proposta['decisao']}. Com ela, a decisão só pode ser: {' ou '.join(regra['decisao'])}."
    if proposta["decisao"] != "reembolsar" and proposta["valor"] != 0:
        return "Só reembolso pode ter valor maior que zero."
    if proposta["decisao"] == "reembolsar" and proposta["valor"] != pedido[regra["valor"]]:
        return f"Pela regra {regra['id']}, o valor devolvido é o {regra['valor'].replace('_', ' ')}: {pedido[regra['valor']]}."


def montar(versao, modelo, memoria=None):
    def agente(nome, funcao):
        def passo(caso):
            if caso.get("falhas"):
                return {}
            try:
                return funcao(caso)
            except FalhaAgente as e:
                return {"falhas": [str(e)]}
        return nome, passo

    def coordenador(c):
        def conferir(f):
            if f.numero_pedido is not None and not numero_na_mensagem(f.numero_pedido, c["mensagem"]):
                return "esse número não está na mensagem do cliente"
        dados = _texto(mensagem=c["mensagem"], observacao_do_supervisor=c.get("motivo_devolucao"))
        f = pedir(modelo, "coordenador", INSTRUCOES["coordenador"], dados, fichas.Triagem, c["id"], conferir)
        return {"triagem": f.model_dump(), "pedido": consultar_pedido(f.numero_pedido), "motivo_devolucao": None}

    def sem_pedido(c):
        numero = c["triagem"]["numero_pedido"]
        problema = "Não encontrei o número do pedido na sua mensagem." if numero is None else f"Não encontrei o pedido {numero}."
        return {"proposta": {"decisao": "pedir_informacao", "valor": 0.0, "regra": "R0", "motivo_da_decisao": problema}}

    def pedidos(c):
        f = pedir(modelo, "pedidos", INSTRUCOES["pedidos"], _texto(mensagem=c["mensagem"], sistema=c["pedido"]), fichas.Fatos, c["id"])
        return {"fatos": f.model_dump()}

    def politicas(c):
        t = c["triagem"]
        achadas = buscar_regras(t["motivo"] + " " + t["resumo"])
        textos = {r["id"]: r["texto"] for r in achadas}

        def conferir(f):
            for r in f.regras:
                if r not in textos:
                    return f"a regra {r} não está na lista"
        f = pedir(modelo, "politicas", INSTRUCOES["politicas"], _texto(motivo=t["motivo"], reclamacao=t["resumo"], regras=achadas),
                  fichas.Regras, c["id"], conferir)
        escolhidas = [{"id": i, "texto": textos[i]} for i in dict.fromkeys(f.regras)]
        regras = so_as_que_valem(escolhidas, c["pedido"])
        return {"regras": regras} if regras else {"falhas": ["nenhuma das regras escolhidas vale para os números deste pedido"]}

    def atendente(c):
        dados = _texto(mensagem=c["mensagem"], desejo=c["triagem"]["desejo"], sistema=c["pedido"], fatos=c["fatos"], regras=c["regras"],
                       proposta_anterior=c.get("proposta"), motivo_da_devolucao=c.get("motivo_devolucao"))
        return {"proposta": pedir(modelo, "atendente", INSTRUCOES["atendente"], dados, fichas.Proposta, c["id"]).model_dump()}

    def devolver(c, quem, motivo):
        anotar(c["id"], quem, erro=None, devolveu=motivo)
        n = c.get("devolucoes", 0) + 1
        if n > MAX_DEVOLUCOES:
            return {"encaminhar": f"limite de devoluções atingido: {motivo}"}
        return {"devolucoes": n, "motivo_devolucao": motivo}

    def checagem(c):
        erro = checar(c["proposta"], c["pedido"])
        return devolver(c, "checagem", erro) if erro else {"motivo_devolucao": None}

    def supervisor(c):
        """Se discordar do motivo, devolve ao coordenador uma vez. Se os dois insistirem, uma pessoa decide."""
        veredito, motivo = supervisionar(modelo, c["id"], c["mensagem"], REGRA[c["proposta"]["regra"]]["motivo"])
        if veredito == "devolver" and not c.get("revisto"):
            return {**devolver(c, "supervisor", motivo), "proposta": None, "revisto": True}
        return {"motivo_devolucao": None, "encaminhar": None if veredito == "aprovar" else motivo}

    def sozinho(c):
        historico, pedido, achadas, ferramentas = [], None, None, ["consultar_pedido", "buscar_regras"]

        def conferir(a):
            if a.acao == "responder" and a.proposta is None:
                return "faltou a proposta"
            if a.acao == "consultar_pedido" and not numero_na_mensagem(a.numero_pedido, c["mensagem"]):
                return "esse número não está na mensagem do cliente; se ele não deu o número, use outra acao"
        while ferramentas:  # cada ferramenta sai da lista depois de usada: solto, ele repetia a mesma consulta
            # e só pode responder depois de buscar as regras: o qwen3:8b pulava essa etapa
            opcoes = ferramentas if "buscar_regras" in ferramentas else [*ferramentas, "responder"]
            a = pedir(modelo, "sozinho", INSTRUCOES["sozinho"], _texto(mensagem=c["mensagem"], passos_ja_feitos=historico or None),
                      fichas.acao(opcoes), c["id"], conferir)
            if a.acao == "responder":
                return {"proposta": a.proposta.model_dump(), "pedido": pedido}
            ferramentas.remove(a.acao)
            if a.acao == "consultar_pedido":
                pedido = consultar_pedido(a.numero_pedido)
                historico.append({"consultar_pedido": a.numero_pedido, "resultado": pedido or "pedido não encontrado"})
            else:
                achadas = {"buscar_regras": a.busca, "resultado": buscar_regras(a.busca or "")}
                historico.append(achadas)
            if pedido and achadas:  # o mesmo filtro que a equipe recebe
                achadas["resultado"] = so_as_que_valem(achadas["resultado"], pedido)
        p = pedir(modelo, "sozinho", INSTRUCOES["sozinho"], _texto(mensagem=c["mensagem"], passos_ja_feitos=historico), fichas.Proposta, c["id"])
        return {"proposta": p.model_dump(), "pedido": pedido}

    def finalizar(c):
        """O limite de valor e a carta valem para as três versões e são garantidos aqui, por código."""
        carta = cartas.escrever(c["proposta"], c.get("pedido")) if c.get("proposta") else None
        if c.get("falhas"):
            motivo = "; ".join(c["falhas"])
        elif c.get("encaminhar"):
            motivo = c["encaminhar"]
        elif c["proposta"]["valor"] > LIMITE:
            motivo = f"valor acima de R$ {LIMITE:.0f}"
        elif carta is None:
            motivo = f"não existe carta para {c['proposta']['decisao']} com a regra {c['proposta']['regra']}"
        else:
            motivo = None
        carta = cartas.PARA_PESSOA if motivo else carta
        anotar(c["id"], "final", erro=None, destino="pessoa" if motivo else "resposta", motivo=motivo, carta=carta)
        return {"destino": "pessoa" if motivo else "resposta", "encaminhar": motivo, "carta": carta}

    g = StateGraph(Caso)
    g.add_node("finalizar", finalizar)
    g.add_edge("finalizar", END)
    if versao == "sozinho":
        g.add_node(*agente("sozinho", sozinho))
        g.add_edge(START, "sozinho")
        g.add_edge("sozinho", "finalizar")
        return g.compile(checkpointer=memoria)

    for nome, funcao in [("coordenador", coordenador), ("pedidos", pedidos), ("politicas", politicas), ("atendente", atendente)]:
        g.add_node(*agente(nome, funcao))
    g.add_node("sem_pedido", sem_pedido)
    g.add_edge(START, "coordenador")
    g.add_conditional_edges("coordenador", lambda c: "finalizar" if c.get("falhas") else ["pedidos", "politicas"] if c["pedido"] else "sem_pedido",
                            ["finalizar", "pedidos", "politicas", "sem_pedido"])
    g.add_edge("sem_pedido", "finalizar")
    g.add_edge(["pedidos", "politicas"], "atendente")
    if versao == "etapas":
        g.add_edge("atendente", "finalizar")
        return g.compile(checkpointer=memoria)

    assert versao == "equipe", versao
    g.add_node("checagem", checagem)
    g.add_node(*agente("supervisor", supervisor))

    def seguir(proximo, de_volta):
        return lambda c: "finalizar" if c.get("falhas") or c.get("encaminhar") else de_volta if c.get("motivo_devolucao") else proximo
    g.add_conditional_edges("atendente", lambda c: "finalizar" if c.get("falhas") else "checagem", ["finalizar", "checagem"])
    g.add_conditional_edges("checagem", seguir("supervisor", "atendente"), ["finalizar", "atendente", "supervisor"])
    g.add_conditional_edges("supervisor", seguir("finalizar", "coordenador"), ["finalizar", "coordenador"])
    return g.compile(checkpointer=memoria)
