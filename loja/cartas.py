"""As cartas ao cliente. Texto fixo, preenchido por código: o modelo prometia prazos e valores que nenhuma regra diz."""

PEDIR = {
    "R0": "Olá! Para ajudar, precisamos do número do seu pedido. Você pode nos enviar, por favor?",
    "R15": "Olá! Queremos ajudar, mas ainda não entendemos o que aconteceu. Você pode contar qual é o problema e o que você prefere que a loja faça?",
    "R16": "Olá! O número de pedido que você enviou não existe no nosso sistema. Você pode conferir e nos enviar o número correto, por favor?",
}
PARA_PESSOA = "Olá! Recebemos a sua reclamação. Uma pessoa da nossa equipe vai analisar o caso e responder."

_CARTAS = {
    ("R1", "reembolsar"): "Olá! Sentimos muito pelo defeito em {produto}, do pedido {numero}. Vamos devolver {valor}, o valor total do pedido, com o frete.",
    ("R1", "trocar"): "Olá! Sentimos muito pelo defeito em {produto}, do pedido {numero}. Vamos trocar o produto.",
    ("R2", "negar"): "Olá! O pedido {numero} ({produto}) foi entregue há {dias}. Defeitos precisam ser avisados em até 30 dias depois da entrega. Por isso, não podemos trocar nem devolver o valor.",
    ("R3", "reembolsar"): "Olá! Recebemos a sua desistência de {produto}, do pedido {numero}. Vamos devolver {valor}, o valor do produto. O frete não é devolvido em caso de desistência.",
    ("R4", "negar"): "Olá! O pedido {numero} ({produto}) foi entregue há {dias}. A desistência precisa ser avisada em até 7 dias depois da entrega. Por isso, não podemos devolver o valor.",
    ("R5", "reembolsar"): "Olá! Sentimos muito pelo atraso do pedido {numero} ({produto}), que passou do prazo há {atraso}. Vamos devolver {valor}, o valor total do pedido, com o frete.",
    ("R6", "negar"): "Olá! Sentimos muito pelo atraso do pedido {numero} ({produto}), que passou do prazo há {atraso}. O reembolso por atraso só vale depois de mais de 5 dias. Por enquanto, pedimos que aguarde a entrega.",
    ("R7", "trocar"): "Olá! Sentimos muito pelo engano no pedido {numero}. Vamos trocar o que chegou pelo produto certo e completo: {produto}. Neste caso, a loja faz a troca, sem devolver dinheiro.",
    ("R8", "negar"): "Olá! O pedido {numero} ({produto}) foi entregue há {dias}. Produto errado ou incompleto precisa ser avisado em até 30 dias depois da entrega. Por isso, não podemos fazer a troca.",
    ("R9", "reembolsar"): "Olá! Confirmamos a cobrança duplicada do pedido {numero} ({produto}). Vamos devolver {valor}, o valor de uma das cobranças.",
    ("R10", "negar"): "Olá! Conferimos o pedido {numero} ({produto}) e encontramos uma só cobrança valendo. Uma cobrança já estornada, ou ainda não confirmada pelo cartão, não conta. Por isso, não há valor a devolver.",
    ("R11", "negar"): "Olá! Sentimos muito pelo que aconteceu com {produto}, do pedido {numero}. A loja não troca nem devolve o valor quando o dano acontece depois da entrega, por queda, água ou mau uso.",
    ("R12", "reembolsar"): "Olá! Recebemos a sua desistência de {produto}, do pedido {numero}, antes da entrega. Vamos cancelar o pedido e devolver {valor}, o valor total, com o frete.",
    ("R13", "reembolsar"): "Olá! O pedido {numero} ({produto}) está cancelado, e o dinheiro ainda não foi devolvido. Vamos devolver {valor}, o valor total do pedido, com o frete.",
    ("R14", "reembolsar"): "Olá! Confirmamos que faltou um item na entrega do pedido {numero}: {falta}. Vamos devolver {valor}, o valor desse item.",
    ("R17", "negar"): "Olá! O dinheiro do pedido {numero} ({produto}) já foi devolvido em {reembolso}. Por isso, não podemos devolver de novo nem trocar o produto.",
    ("R20", "negar"): "Olá! O pedido {numero} ({produto}) ainda está dentro do prazo de entrega. Por enquanto, pedimos que aguarde.",
}


def _dias(n):
    return "1 dia" if n == 1 else f"{n} dias"


def escrever(proposta, pedido):
    """Devolve a carta, ou None se não existe carta para esta regra com esta decisão."""
    if proposta["decisao"] == "pedir_informacao":
        return PEDIR.get(proposta["regra"])
    texto = _CARTAS.get((proposta["regra"], proposta["decisao"]))
    if texto is None or pedido is None:
        return None
    valor = f"R$ {proposta['valor']:,.2f}".replace(",", "x").replace(".", ",").replace("x", ".")
    return texto.format(produto=pedido["produto"], numero=pedido["numero"], valor=valor,
                        dias=_dias(pedido["dias_desde_a_entrega"]), atraso=_dias(pedido["dias_de_atraso"]),
                        falta=pedido.get("item_que_falta"), reembolso=pedido.get("dinheiro_devolvido_em"))
