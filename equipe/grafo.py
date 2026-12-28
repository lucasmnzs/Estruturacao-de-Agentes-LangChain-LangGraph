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
from loja.dados import LIMITE, REGRA, buscar_regras, consultar_pedido, motivos_de, regras_do_motivo, so_as_que_valem, vale

MAX_DEVOLUCOES = 2
SEM_CONFERENCIA = ("R0", "R16", "R19")  # dependem do sistema, e não de como a mensagem foi entendida: o supervisor não precisa conferir

DECIDIR = """Decisões: reembolsar, trocar, negar, pedir_informacao ou encaminhar (uma pessoa cuida do caso).
- As regras que você recebe já foram comparadas com os prazos e números do pedido.
- Em datas, valores e cobranças, o sistema vale mais que a palavra do cliente. Sobre o que aconteceu com o produto, acredite no cliente.
- Escolha a única regra que trata do motivo da reclamação e use o id dela. A decisão tem de ser uma das decisoes_permitidas dela, mesmo que o cliente peça outra coisa.
  Se o cliente pede dinheiro e a regra só permite trocar, a decisão é trocar. Se a regra só permite negar, a decisão é negar.
- valor é o dinheiro devolvido. Só é maior que zero quando a decisão é reembolsar."""

INSTRUCOES = {
    "coordenador": """Você é o coordenador do atendimento de uma loja online. Leia a mensagem do cliente e preencha a ficha.
Motivos:
- defeito: chegou quebrado, parou de funcionar ou não funciona direito, sem culpa do cliente.
- dano_do_cliente: o cliente conta que ele, alguém da casa ou um animal dele derrubou, molhou, quebrou, lavou ou usou errado o produto.
- arrependimento: não quer mais a compra ou pede para cancelar agora, e a loja não errou. Vale quando não serviu nele, não coube, não combinou ou ele mesmo escolheu errado.
- atraso: o cliente diz que não recebeu o pedido, mesmo que conste como entregue ou assinado por outra pessoa.
- produto_errado: a loja mandou outro produto, cor, tamanho ou modelo, diferente do que ele comprou.
- produto_incompleto: faltou algo na entrega: uma peça, um acessório ou um dos itens comprados.
- cobranca_duplicada: foi cobrado mais de uma vez.
- reembolso_pendente: o cliente conta, no passado, que cancelou ou devolveu, e agora cobra o dinheiro.
- varios_problemas: a loja errou em duas coisas diferentes desta lista, como produto quebrado e também cobrança repetida.
- nao_esta_claro: o cliente não explica o que aconteceu. Só diz coisas vagas, como "veio com problema", "não estou satisfeito" ou "resolvam isso". Se ele descreve o que o produto faz de errado, é defeito.
Exemplos:
- O sofá deu problema, quero solução. -> nao_esta_claro
- Odiei a compra! Devolvam meu dinheiro. -> nao_esta_claro
- O sofá está com o pé quebrado. -> defeito
- O sofá range e afunda no meio. -> defeito
- O gato rasgou o sofá, quero outro. -> dano_do_cliente
- O sofá é como na foto, mas não coube na sala. -> arrependimento
- Errei no pedido, queria o sofá de canto. -> arrependimento
- Comprei outro sofá. Cancelem este e me devolvam o valor. -> arrependimento
- Cancelei o sofá e o valor não caiu. -> reembolso_pendente
- Não gostei do sofá. Quero devolver e ser reembolsado. -> arrependimento
- O sofá veio rasgado e cobraram duas vezes. -> varios_problemas
- Comprei sofá cinza e recebi um preto. Quero o certo. -> produto_errado
numero_pedido: só se o cliente escreveu o número. Se não escreveu, use null.""",
    "pedidos": """Você cuida dos pedidos de uma loja online. Compare a mensagem do cliente com o registro do sistema.
Em fatos_importantes, diga em uma ou duas frases curtas os dias, valores e situação do sistema que importam. Não repita a mensagem.
Em contradicao, diga só data, valor, cobrança ou situação que o cliente informou e o sistema registra diferente.
O sistema não registra defeitos nem o que veio na caixa: um defeito relatado não é contradição. Se nada for diferente, use null.""",
    "politicas": """Você conhece as regras de uma loja online. Escolha todas as regras que tratam do motivo da reclamação,
inclusive as que têm prazos diferentes. Entregue só os códigos.""",
    "atendente": "Você é o atendente de uma loja online. Com os fatos e as regras, decida o caso.\n" + DECIDIR,
    "supervisor": """Você é o supervisor do atendimento de uma loja online. Leia a mensagem do cliente com atenção, sem adivinhar.
- problema: em uma frase curta, por que o cliente está reclamando.
- comprou: o que o cliente comprou. recebeu: o que chegou na casa dele, ou "nada" se não chegou.
- achados: a causa da reclamação. Em trecho, copie da mensagem, sem mudar nada, as palavras que provam a causa. Depois escolha a causa.
  Quase sempre é um achado só. Use dois só se a loja errou em duas coisas diferentes, cada uma com o seu trecho.
  Pedir o dinheiro, desabafar, ameaçar ou contar o transtorno que passou não é outra causa.
  produto_com_defeito: chegou quebrado, parou ou não funciona direito, sem culpa do cliente.
  cliente_estragou: ele, alguém da casa ou um animal dele derrubou, molhou, quebrou, lavou ou usou errado o produto.
  loja_mandou_outra_coisa: veio item, modelo, cor ou tamanho diferente do que ele comprou.
  faltou_uma_parte: faltou algo na entrega: uma peça, um acessório ou um dos itens comprados.
  nao_recebeu: ele diz que o pedido não chegou, mesmo que conste como entregue ou assinado por outra pessoa.
  cobranca_repetida: foi cobrado mais de uma vez.
  cancelou_antes_e_o_dinheiro_nao_voltou: ele conta, no passado, que cancelou ou devolveu, e agora cobra o dinheiro.
  cliente_nao_quer_mais: a loja não errou. Ele desistiu, pede para cancelar agora, não gostou, não serviu nele, não coube, ganhou outro ou escolheu errado.
  nao_conta_o_que_aconteceu: ele não explica. Só diz coisas vagas, como "veio com problema", "não estou satisfeito" ou "resolvam isso".
Exemplos de causas:
- O sofá deu problema, quero solução. -> nao_conta_o_que_aconteceu
- Odiei a compra! Devolvam meu dinheiro. -> nao_conta_o_que_aconteceu
- O sofá está com o pé quebrado. -> produto_com_defeito
- O sofá range e afunda no meio. -> produto_com_defeito
- O gato rasgou o sofá, quero outro. -> cliente_estragou
- O sofá é como na foto, mas não coube na sala. -> cliente_nao_quer_mais
- Errei no pedido, queria o sofá de canto. -> cliente_nao_quer_mais
- Comprei outro sofá. Cancelem este e me devolvam o valor. -> cliente_nao_quer_mais
- Cancelei o sofá e o valor não caiu. -> cancelou_antes_e_o_dinheiro_nao_voltou
- Não gostei do sofá. Quero devolver e ser reembolsado. -> cliente_nao_quer_mais
- O sofá veio rasgado e cobraram duas vezes. -> produto_com_defeito, cobranca_repetida
- Comprei sofá cinza e recebi um preto. Quero o certo. -> loja_mandou_outra_coisa""",
    "desempate": """Você é o coordenador do atendimento de uma loja online. Duas pessoas leram a mesma mensagem e entenderam motivos diferentes.
Leia a mensagem e escolha a leitura que explica por que o cliente está reclamando.
- Fique com o que o cliente conta que aconteceu, e não com o que ele pede, ameaça ou desabafa.
- Se ele conta que ele mesmo, alguém da casa ou um animal causou o estrago, é dano_do_cliente, mesmo que diga que o produto quebrou, parou ou não liga.
- Escolha varios_problemas só se a loja errou em duas coisas diferentes, como uma peça que faltou e outra parte que não funciona.
- Se ele só diz que veio com problema ou que não ficou satisfeito, sem contar o que houve, é nao_esta_claro.
Em por_que, diga em uma frase curta o que na mensagem mostra isso.""",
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


CAUSA = {"produto_com_defeito": "defeito", "cliente_estragou": "dano_do_cliente", "loja_mandou_outra_coisa": "produto_errado", "faltou_uma_parte": "produto_incompleto",
         "nao_recebeu": "atraso", "cobranca_repetida": "cobranca_duplicada", "cancelou_antes_e_o_dinheiro_nao_voltou": "reembolso_pendente",
         "cliente_nao_quer_mais": "arrependimento", "nao_conta_o_que_aconteceu": "nao_esta_claro"}
NOME = {"defeito": "defeito", "dano_do_cliente": "dano causado pelo cliente", "produto_errado": "produto errado", "produto_incompleto": "produto incompleto",
        "atraso": "não chegou", "cobranca_duplicada": "cobrança duplicada", "reembolso_pendente": "reembolso que não voltou", "arrependimento": "arrependimento",
        "varios_problemas": "vários problemas", "nao_esta_claro": "problema não explicado"}



def triar(modelo, id, mensagem):
    """A leitura do coordenador. O código recusa número que não está na mensagem e motivo que o sistema desmente."""
    def conferir(f):
        numeros = re.findall(r"\d+", mensagem)
        if f.numero_pedido is not None and str(f.numero_pedido) not in numeros:
            return f"{f.numero_pedido} não está na mensagem do cliente. Os números que ele escreveu são: {', '.join(numeros) or 'nenhum; use null'}"
        escrito = re.search(r"\b(?:ped|pedido|n[ºo°])\b\D{0,5}(\d{3,})", mensagem, re.I)
        if f.numero_pedido is None and escrito:
            return f"o cliente escreveu o número do pedido: {escrito[1]}"
    f = pedir(modelo, "coordenador", INSTRUCOES["coordenador"], _texto(mensagem=mensagem), fichas.Triagem, id, conferir)
    pedido = consultar_pedido(f.numero_pedido)
    if pedido and not regras_do_motivo(f.motivo, pedido):  # só avisar não bastou: ele repetia o motivo
        possiveis = [m for m in SIGNIFICADO if regras_do_motivo(m, pedido)]
        dados = _texto(mensagem=mensagem, sistema=f"A situação do pedido é {pedido['situacao']}. O motivo {f.motivo} não combina com ela.")
        f = pedir(modelo, "coordenador", INSTRUCOES["coordenador"], dados, fichas.triagem(possiveis), id, conferir)
    return f


SIGNIFICADO = dict(re.findall(r"^- (\w+): (.+)$", INSTRUCOES["coordenador"], re.M))
DA_LOJA = ("defeito", "produto_errado", "produto_incompleto", "atraso", "cobranca_duplicada")


def _so_letras(texto):
    return " ".join(re.findall(r"\w+", texto.lower()))


def contar_problemas(f, mensagem, pedido):
    """O motivo que os achados do supervisor provam, ou None, e o que ele significa. Só conta como segundo problema outro erro da loja, com outra solução."""
    provados = [a for a in f.achados if _so_letras(a.trecho) and _so_letras(a.trecho) in _so_letras(mensagem)]
    vistos = list(dict.fromkeys(CAUSA[a.causa] for a in provados))
    if "produto_errado" in vistos and f.veio_o_mesmo():
        vistos.remove("produto_errado")
    if "dano_do_cliente" in vistos:  # quem conta que derrubou também diz que quebrou: é um problema só
        return "dano_do_cliente", SIGNIFICADO["dano_do_cliente"]
    # se o sistema não registra cancelamento, quem "cancelou" está desistindo agora
    vistos = ["arrependimento" if m == "reembolso_pendente" else m for m in vistos]
    vistos = [m for m in vistos if regras_do_motivo(m, pedido)]
    da_loja = {frozenset(regras_do_motivo(m, pedido)): m for m in vistos if m in DA_LOJA}
    if len(da_loja) > 1:
        return "varios_problemas", "a loja errou em duas coisas diferentes: " + " e também ".join(NOME[m] for m in da_loja.values()) + "."
    motivo = next(iter(da_loja.values()), vistos[0] if vistos else None)
    return motivo, SIGNIFICADO.get(motivo)


def desempatar(modelo, id, mensagem, um, outro, significa):
    """O coordenador escolhe entre duas leituras, sem saber de quem é cada uma. Responde duas vezes, com a ordem trocada.
    Se a escolha mudar com a ordem, ele não tem certeza. None: uma pessoa decide."""
    votos, texto = [], {um: SIGNIFICADO[um], outro: significa}
    for a, b in ((um, outro), (outro, um)):
        dados = _texto(mensagem=mensagem, leitura_A=f"{a}: {texto[a]}", leitura_B=f"{b}: {texto[b]}")
        votos.append({"A": a, "B": b}[pedir(modelo, "desempate", INSTRUCOES["desempate"], dados, fichas.Desempate, id).leitura])
    if votos[0] == votos[1]:
        return votos[0]
    if "varios_problemas" in votos:  # entre um e dois problemas, a regra R18 já chama uma pessoa
        return "varios_problemas"
    if "nao_esta_claro" in votos:  # entre "não explicou" e um problema concreto, vale o concreto, se for da loja ou do próprio coordenador
        concreto = outro if um == "nao_esta_claro" else um
        return concreto if concreto in DA_LOJA or concreto == um else None
    return um if um in DA_LOJA and outro == "arrependimento" else None  # pedir o dinheiro de volta não prova que desistiu


def supervisionar(modelo, id, mensagem, motivo, pedido):
    """Uma segunda leitura da mensagem, sem ver a proposta: quando via, o supervisor concordava com o erro.
    Devolve o motivo em que a equipe ficou (None se não houve acordo) e a explicação de quem discordou."""
    regras = regras_do_motivo(motivo, pedido)
    if regras and all(REGRA[r]["motivo"] == ["qualquer"] for r in regras):  # cancelado ou já reembolsado: o motivo não muda nada
        return motivo, None
    f = pedir(modelo, "supervisor", INSTRUCOES["supervisor"], _texto(mensagem=mensagem), fichas.Parecer, id)
    lido, significa = contar_problemas(f, mensagem, pedido)
    if lido is None or lido == motivo or regras_do_motivo(lido, pedido) == regras:
        return motivo, None
    return desempatar(modelo, id, mensagem, motivo, lido, significa), f"O motivo parece ser {NOME[lido]}, e não {NOME[motivo]}. {f.problema}"


def checar(proposta, pedido):
    """A checagem por código: devolve o erro, ou None. Confere números; o motivo da reclamação é trabalho dos agentes."""
    regra = REGRA.get(proposta["regra"])
    if regra is None:
        return f"A regra {proposta['regra']} não existe."
    if not vale(regra, pedido):
        return f"A regra {regra['id']} não vale para este pedido, pelos números do sistema."
    if proposta["decisao"] not in regra["decisao"]:
        return f"A regra {regra['id']} não permite {proposta['decisao']}. Com ela, a decisão só pode ser: {' ou '.join(regra['decisao'])}. Corrija o campo decisao."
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
        f = triar(modelo, c["id"], c["mensagem"])
        return {"triagem": f.model_dump(), "pedido": consultar_pedido(f.numero_pedido), "motivo_devolucao": None}

    def sem_pedido(c):
        numero = c["triagem"]["numero_pedido"]
        regra, problema = ("R0", "O cliente não informou o número.") if numero is None else ("R16", f"O pedido {numero} não existe.")
        return {"proposta": {"decisao": "pedir_informacao", "valor": 0.0, "regra": regra, "motivo_da_decisao": problema}}

    def pedidos(c):
        f = pedir(modelo, "pedidos", INSTRUCOES["pedidos"], _texto(mensagem=c["mensagem"], sistema=c["pedido"]), fichas.Fatos, c["id"])
        return {"fatos": f.model_dump()}

    def politicas(c):
        t = c["triagem"]
        achadas = [{"id": r["id"], "texto": r["texto"]} for r in buscar_regras(t["motivo"]) if motivos_de(r["id"])]  # as gerais dependem só da situação do pedido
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
        dados = _texto(mensagem=c["mensagem"], motivo=NOME[c["triagem"]["motivo"]], desejo=c["triagem"]["desejo"], sistema=c["pedido"], fatos=c["fatos"], regras=c["regras"],
                       proposta_anterior={k: v for k, v in c["proposta"].items() if k != "motivo_da_decisao"} if c.get("proposta") else None,  # sem o texto, para não insistir nele
                       motivo_da_devolucao=c.get("motivo_devolucao"))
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
        """Se discordar do motivo, o coordenador desempata às cegas. O caso só é refeito se ele também mudar de leitura."""
        aceitos, lido = motivos_de(c["proposta"]["regra"]), c["triagem"]["motivo"]
        motivo = lido if aceitos is None or lido in aceitos else aceitos[0]
        final, por_que = supervisionar(modelo, c["id"], c["mensagem"], motivo, c["pedido"])
        if final == motivo:
            return {"motivo_devolucao": None, "revisto": True}
        if final is None:
            return {"encaminhar": f"O coordenador e o supervisor não chegaram a um acordo. {por_que}"}
        return {**devolver(c, "supervisor", por_que), "triagem": {**c["triagem"], "motivo": final}, "proposta": None, "revisto": True}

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
        elif c["proposta"]["decisao"] == "encaminhar" and "encaminhar" in REGRA[c["proposta"]["regra"]]["decisao"]:
            motivo = f"regra {c['proposta']['regra']}: {REGRA[c['proposta']['regra']]['texto']}"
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
    conferida = seguir("supervisor", "atendente")
    g.add_conditional_edges("checagem", lambda c: "finalizar" if conferida(c) == "supervisor" and (c.get("revisto") or c["proposta"]["regra"] in SEM_CONFERENCIA) else conferida(c),
                            ["finalizar", "atendente", "supervisor"])
    g.add_conditional_edges("supervisor", lambda c: "finalizar" if c.get("falhas") or c.get("encaminhar") or c.get("proposta") else ["pedidos", "politicas"],
                            ["finalizar", "pedidos", "politicas"])
    return g.compile(checkpointer=memoria)
