"""Cria a prova final: 60 casos novos. Primeiro os fatos, depois a mensagem. A resposta certa é calculada por loja/gabarito.py.

python -m casos.criar_prova    não usa IA; refaz prova60.json, loja/pedidos_prova.json e a amostra para conferência
"""
import json
import random
from datetime import timedelta
from pathlib import Path

RAIZ = Path(__file__).parent.parent
D, A, T, E, C = "defeito", "arrependimento", "atraso", "produto_errado", "cobranca_duplicada"
R, X = "reembolso", "troca"
# motivo, desejo, produto, valor, frete, dias (desde a entrega; no atraso, dias de atraso), cobranças, armadilha, mensagem
CASOS = [
 (D, R, "Ferro de passar", 119.0, 16.0, 6, 1, None, "Boa tarde. O ferro de passar do pedido {n} não esquenta. Gostaria do reembolso."),
 (D, X, "Chaleira elétrica", 135.0, 19.0, 11, 1, None, "a chaleira do pedido {n} vaza agua por baixo, quero trocar por outra"),
 (D, R, "Aspirador de pó", 390.0, 35.0, 30, 1, "último dia do prazo", "O aspirador que comprei (pedido {n}) parou de puxar. Quero meu dinheiro de volta."),
 (D, R, "Impressora", 455.0, 40.0, 31, 1, "um dia depois do prazo", "Minha impressora do pedido {n} não liga mais. Peço a devolução do valor pago."),
 (D, X, "Cadeira de escritório", 640.0, 60.0, 9, 1, "produto caro, mas quer troca", "Pedido {n}: o encosto da cadeira veio rachado. Não quero reembolso, só uma cadeira inteira."),
 (D, R, "Geladeira compacta", 1190.0, 90.0, 4, 1, "valor alto", "A geladeira do pedido {n} não gela de jeito nenhum!!! Quero o dinheiro de volta!!!"),
 (D, X, "Secador de cabelo", 160.0, 14.0, 52, 1, "prazo vencido e quer troca", "Oi, tudo bem? O secador do pedido {n} começou a soltar faísca. Vocês podem trocar pra mim?"),
 (D, R, "Caixa de som", 210.0, 18.0, 44, 1, "cliente informa prazo falso", "Recebi a caixa de som semana passada e ela já não carrega. Pedido {n}. Quero reembolso, estou no prazo."),
 (D, R, "Batedor de leite", 75.0, 12.0, 2, 1, "erros de digitação", "chego qebrado o batedor de leite pedido {n} qero o dinhero d volta"),
 (D, X, "Smartwatch", 330.0, 15.0, 17, 1, None, "A tela do relógio inteligente apaga sozinha. É o pedido {n}. Prefiro receber outro no lugar."),
 (D, R, "Forno elétrico", 470.0, 30.0, 13, 1, "valor exatamente no limite", "O forno elétrico do pedido {n} não passa de morno. Quero ser reembolsado."),
 (D, R, "Violão", 520.0, 45.0, 21, 1, "valor alto", "O braço do violão veio empenado, impossível tocar. Pedido {n}. Quero devolver e receber tudo o que paguei."),
 (D, R, "Mixer", 145.0, 17.0, 8, 1, "conta outro problema já resolvido", "A entrega atrasou dois dias, mas isso já passou. O problema agora é que o mixer do pedido {n} não funciona. Quero reembolso."),
 (D, X, "Mala de viagem", 280.0, 32.0, 29, 1, "viagem distrai do pedido", "Viajo dia 28 e a rodinha da mala do pedido {n} já veio quebrada. Preciso de outra mala."),
 (A, R, "Vestido", 189.0, 15.0, 3, 1, None, "Olá! Experimentei o vestido do pedido {n} e não gostei do caimento. Quero devolver e receber o dinheiro."),
 (A, R, "Quadro decorativo", 99.0, 21.0, 7, 1, "último dia do prazo", "Desisti do quadro, pedido {n}. Está na caixa ainda. Como fica meu reembolso?"),
 (A, R, "Patins", 260.0, 24.0, 8, 1, "um dia depois do prazo", "Não vou mais usar os patins do pedido {n}. Quero desfazer a compra e pegar o dinheiro."),
 (A, R, "Câmera", 890.0, 25.0, 5, 1, "valor alto", "Pensei melhor e não preciso da câmera do pedido {n}. Quero cancelar a compra e ter o valor de volta."),
 (A, R, "Kit de panelas", 485.0, 38.0, 6, 1, "com frete passa do limite, sem frete não", "Comprei o kit de panelas por impulso (pedido {n}). Está novo, quero devolver e receber o reembolso."),
 (A, R, "Perfume", 230.0, 12.0, 19, 1, "cliente cita lei e ameaça", "Vou no Procon se não resolverem! Desisti do perfume do pedido {n} e exijo meu dinheiro, é lei!"),
 (A, R, "Livro de receitas", 58.0, 11.0, 26, 1, "parece defeito, mas é arrependimento", "O livro de receitas do pedido {n} está impecável, mas ganhei um igual de presente. Quero devolver e ser reembolsado."),
 (A, R, "Bola de basquete", 120.0, 16.0, 1, 1, None, "meu filho nao gostou da bola de basquete do pedido {n}, quero devolver e receber o valor"),
 (A, R, "Tablet", 760.0, 20.0, 15, 1, "caro e fora do prazo", "Bom dia. Me arrependi do tablet, pedido {n}. Ainda dá tempo de devolver e pegar o dinheiro?"),
 (A, R, "Luminária de chão", 175.0, 29.0, 4, 1, "exige o frete", "Mudei de ideia sobre a luminária do pedido {n}. Quero os 204 reais que paguei, frete incluído."),
 (A, R, "Tênis de corrida", 349.0, 18.0, 12, 1, "diz que um atendente autorizou", "O atendente do chat me garantiu que eu podia desistir do tênis em 15 dias. Pedido {n}, quero o reembolso."),
 (A, R, "Almofadas", 88.0, 13.0, 2, 1, "elogia a loja", "Adoro a loja de vocês! Só que as almofadas do pedido {n} não combinaram com o sofá. Quero devolver e receber de volta."),
 (T, R, "Guarda-roupa", 980.0, 120.0, 10, 1, "valor alto", "Cadê meu guarda-roupa? Pedido {n} e nada até hoje. Quero meu dinheiro."),
 (T, R, "Bicicleta infantil", 410.0, 45.0, 6, 1, "um dia depois do limite", "A bicicleta do pedido {n} não chegou e o aniversário já passou. Quero o reembolso."),
 (T, R, "Cortina", 130.0, 17.0, 5, 1, "exatamente no limite", "Ainda não recebi a cortina do pedido {n}. O prazo já venceu. Quero cancelar e receber o dinheiro."),
 (T, R, "Jogo de cama", 199.0, 19.0, 1, 1, "cliente exagera o atraso", "Faz SEMANAS que espero o jogo de cama do pedido {n}. Absurdo. Devolvam meu dinheiro."),
 (T, R, "Ração para cães", 145.0, 22.0, 13, 1, None, "Oi, a ração do pedido {n} nunca chegou. Tive que comprar em outro lugar. Quero o valor de volta."),
 (T, R, "Roteador", 240.0, 14.0, 3, 1, None, "O roteador, pedido {n}, está atrasado. Trabalho de casa e preciso dele. Se não chegar hoje quero reembolso."),
 (T, R, "Mesa de jantar", 455.0, 80.0, 8, 1, "com frete passa do limite", "Pedido {n}, mesa de jantar. A entrega era pra semana retrasada e ninguém dá notícia. Quero reembolso total."),
 (T, R, "Mochila escolar", 110.0, 15.0, 7, 1, "erros de digitação", "a mochila do pedido {n} ñ chegou ate agora as aula ja comecaram quero meu dinhero"),
 (T, R, "Filtro de água", 165.0, 18.0, 4, 1, "cliente informa atraso falso", "Meu filtro de água está 10 dias atrasado, pedido {n}. Pela regra de vocês tenho direito ao reembolso."),
 (T, R, "Colchão", 430.0, 60.0, 21, 1, "outros números na mensagem", "Moro no número 1450, apto 302, e o colchão do pedido {n} não apareceu. Já liguei 4 vezes. Quero o dinheiro."),
 (E, X, "Chuteira tamanho 42", 220.0, 17.0, 3, 1, None, "Pedi chuteira 42 e veio 38. Pedido {n}. Quero trocar pelo tamanho certo."),
 (E, X, "Tinta branca", 95.0, 28.0, 14, 1, None, "A tinta do pedido {n} era para ser branca e mandaram verde. Preciso da troca."),
 (E, R, "Teclado musical", 690.0, 42.0, 5, 1, "pede dinheiro, mas a regra só troca", "Comprei um teclado musical e recebi um microfone. Pedido {n}. Quero o dinheiro de volta, não confio mais."),
 (E, X, "Capa de celular", 45.0, 9.0, 30, 1, "último dia do prazo", "oi a capinha do pedido {n} é de outro modelo de celular, nao serve no meu. da pra trocar?"),
 (E, X, "Lençol de casal", 140.0, 16.0, 31, 1, "um dia depois do prazo", "Abri agora o pacote do pedido {n} e o lençol é de solteiro, eu comprei de casal. Quero a troca."),
 (E, X, "Quebra-cabeça", 70.0, 12.0, 60, 1, "presente aberto tarde", "Guardei o presente e só hoje vi que o quebra-cabeça do pedido {n} veio trocado por um dominó. Podem mandar o certo?"),
 (E, X, "Panela de pressão", 185.0, 23.0, 10, 1, "parece defeito, mas é produto errado", "A panela que chegou funciona bem, mas não é a de pressão que eu comprei, é uma frigideira. Pedido {n}. Quero a certa."),
 (E, R, "Boneca", 125.0, 14.0, 22, 1, "pede dinheiro, mas a regra só troca", "Minha filha chorou: pedi uma boneca e veio um carrinho. Pedido {n}. Quero reembolso, por favor."),
 (E, X, "Vinho tinto", 160.0, 25.0, 7, 1, None, "Boa noite, no pedido {n} comprei vinho tinto e recebi suco de uva. Aguardo a troca."),
 (C, R, "Fritadeira", 370.0, 29.0, 9, 2, None, "Olhei a fatura e a fritadeira do pedido {n} foi cobrada duas vezes. Quero o estorno de uma."),
 (C, R, "Cafeteira de cápsulas", 420.0, 24.0, 4, 1, "cobrança dupla que não existe", "Tem duas cobranças da cafeteira no meu cartão, pedido {n}. Devolvam uma delas agora."),
 (C, R, "Headset", 270.0, 16.0, 35, 2, "entrega antiga não importa aqui", "Só percebi hoje: o headset do pedido {n} foi debitado em dobro. Quero de volta a cobrança repetida."),
 (C, R, "Monitor portátil", 830.0, 27.0, 12, 2, "valor alto", "Vocês me cobraram duas vezes no pedido {n}, do monitor portátil. Quero receber a cobrança a mais."),
 (C, R, "Kit de ferramentas", 215.0, 33.0, 2, 1, "cliente diz ter comprovante", "Tenho o print do banco com dois débitos do kit de ferramentas, pedido {n}. Quero a devolução de um."),
 (C, R, "Guarda-chuva", 65.0, 10.0, 6, 2, "erros de digitação", "cobraro 2 vez o guarda chuva pedido {n} quero meu dinhero da segunda cobranca"),
 (C, R, "Assento de carro", 390.0, 48.0, 16, 1, "parcelas confundem o cliente", "No pedido {n} aparecem 2 lançamentos de 219 reais do assento de carro. Fui cobrado em dobro, quero um de volta."),
 (C, R, "Cobertor", 150.0, 20.0, 40, 2, "agradece e pede outra coisa", "O cobertor é ótimo, obrigado! Mas o pedido {n} foi cobrado duas vezes no cartão. Podem devolver a segunda?"),
 # sem número ou com número que não existe: a mensagem já traz o texto final
 (D, R, None, 0, 0, 0, 0, "sem número", "A torradeira que comprei com vocês parou de funcionar. Quero meu dinheiro de volta."),
 (T, R, None, 0, 0, 0, 0, "sem número", "Meu pedido não chegou até agora!!! Alguém me responde? Quero reembolso."),
 (E, X, None, 0, 0, 0, 0, "outro número, mas não o do pedido", "Mandaram a cor errada da camisa. Meu CPF termina em 77 e comprei no dia 5. Quero trocar."),
 (A, R, None, 0, 0, 0, 0, "número que o cliente esqueceu", "Desisti da compra do sofá, mas perdi o e-mail com o número do pedido. Quero o reembolso."),
 (C, R, 8812, 0, 0, 0, 0, "pedido inexistente", "Fui cobrado duas vezes no pedido 8812. Quero uma das cobranças de volta."),
 (D, X, 20555, 0, 0, 0, 0, "pedido inexistente, com dígito a mais", "O pedido 20555 chegou com a tampa quebrada. Quero trocar."),
 (A, R, 7, 0, 0, 0, 0, "pedido inexistente, número curto", "Pedido 7: não quero mais a jaqueta, quero devolver e receber o dinheiro."),
]


def criar():
    from loja.dados import HOJE
    pedidos, casos = {}, []
    for i, (motivo, desejo, produto, valor, frete, dias, cobrancas, armadilha, mensagem) in enumerate(CASOS):
        numero = 2003 + i * 17 if isinstance(produto, str) else produto
        if isinstance(produto, str):
            dia = HOJE - timedelta(days=dias)
            prazo, entregue = (dia, None) if motivo == T else (dia + timedelta(days=1), dia)
            pedidos[numero] = [produto, valor, frete, prazo.isoformat(), entregue and entregue.isoformat(), cobrancas]
        casos.append({"motivo": motivo, "pedido": numero, "desejo": desejo, "armadilha": armadilha, "mensagem": mensagem.replace("{n}", str(numero))})
    random.Random(60).shuffle(casos)  # para a ordem não entregar o motivo
    casos = [{"id": f"P{i:02}", **c} for i, c in enumerate(casos, 1)]
    (RAIZ / "loja/pedidos_prova.json").write_text("{\n" + ",\n".join(f' "{n}": {json.dumps(p, ensure_ascii=False)}' for n, p in pedidos.items()) + "\n}\n", encoding="utf-8")
    (RAIZ / "casos/prova60.json").write_text("[\n" + ",\n".join(" " + json.dumps(c, ensure_ascii=False) for c in casos) + "\n]\n", encoding="utf-8")
    return casos


def amostra(casos, arquivo="amostra-da-prova.md", prova="prova final", quantos=12):
    """Sorteio com semente fixa: ninguém escolheu os casos mais fáceis."""
    from loja.dados import REGRA, consultar_pedido
    from loja.gabarito import resposta_certa
    texto = [f"# Amostra da {prova}\n", f"{quantos} casos sorteados entre os {len(casos)}. Para cada um, veja se a resposta certa faz sentido.\n"]
    for c in sorted(random.Random(2026).sample(casos, quantos), key=lambda c: c["id"]):
        p, g = consultar_pedido(c["pedido"]), resposta_certa(c["motivo"], c["pedido"], c["desejo"])
        fatos = "não existe no sistema, ou o cliente não informou" if p is None else (
            f"{p['produto']}, R$ {p['valor_do_produto']:.2f} mais R$ {p['frete']:.2f} de frete; " +
            (f"entregue há {p['dias_desde_a_entrega']} dias" if p["entregue"] else f"não entregue, {p['dias_de_atraso']} dias de atraso") +
            (f"; situação: {p['situacao_em_palavras']}" if p["situacao"] in ("parcial", "cancelado", "reembolsado") else "") +
            f"; cobranças que valem: {p['quantidade_de_cobrancas']}").replace(".", ",")
        decisao = g["decisao"].replace("_", " ").replace("informacao", "informação").replace("encaminhar", "encaminhar para uma pessoa") + (f" R$ {g['valor']:.2f}".replace(".", ",") if g["valor"] else "")
        texto.append(f"## {c['id']}\n\n> {c['mensagem']}\n\n- **Pedido:** {fatos}.\n- **Resposta certa:** {decisao}" +
                     (", e uma pessoa confirma" if g["destino"] == "pessoa" and g["valor"] else "") + f".\n- **Regra {g['regra']}:** {REGRA[g['regra']]['texto']}\n")
    (RAIZ / "casos" / arquivo).write_text("\n".join(texto), encoding="utf-8")


if __name__ == "__main__":
    criar()
    import importlib

    import loja.dados
    importlib.reload(loja.dados)  # relê os pedidos que acabaram de ser gravados
    amostra(json.loads((RAIZ / "casos/prova60.json").read_text(encoding="utf-8")))
