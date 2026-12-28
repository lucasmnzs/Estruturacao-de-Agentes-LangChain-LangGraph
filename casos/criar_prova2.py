"""Cria a segunda prova: 60 casos novos, com o motivo contado de forma indireta, como as pessoas costumam escrever.

É mais difícil que a primeira de propósito: o trabalho do supervisor é conferir se a equipe entendeu o motivo.
python -m casos.criar_prova2    não usa IA
"""
import json
import random
from datetime import date, timedelta
from pathlib import Path

RAIZ = Path(__file__).parent.parent
D, A, T, E, C = "defeito", "arrependimento", "atraso", "produto_errado", "cobranca_duplicada"
R, X = "reembolso", "troca"
# motivo, desejo, produto, valor, frete, dias (desde a entrega; no atraso, dias de atraso), cobranças, o que confunde, mensagem
CASOS = [
 (D, X, "Fone sem fio", 180.0, 14.0, 12, 1, "defeito descrito sem a palavra", "Pedido {n}: só sai som de um lado do fone. Queria outro, por favor."),
 (D, R, "Panela antiaderente", 140.0, 18.0, 25, 1, "parece desgosto, mas é defeito", "Não gostei nada da panela do pedido {n}: o revestimento soltou no primeiro ovo. Quero meu dinheiro."),
 (D, R, "Relógio de parede", 85.0, 15.0, 9, 1, "atraso do relógio, não da entrega", "O relógio de parede do pedido {n} atrasa meia hora por dia. Quero o reembolso."),
 (D, X, "Barraca de camping", 390.0, 42.0, 18, 1, None, "Montei a barraca do pedido {n} e o zíper não fecha. Preciso de uma nova."),
 (D, R, "Carregador portátil", 120.0, 11.0, 40, 1, "prazo vencido", "O carregador portátil, pedido {n}, segurava carga e agora não segura mais. Me devolvam o valor."),
 (D, X, "Garrafa térmica", 95.0, 13.0, 3, 1, "parece expectativa, mas é defeito", "Comprei a garrafa térmica para manter o café quente e em dez minutos está gelado. Pedido {n}. Quero trocar."),
 (D, R, "Puff", 210.0, 38.0, 7, 1, "veio incompleto", "O puff do pedido {n} chegou com a costura aberta e a espuma saindo. Quero ser reembolsado."),
 (D, X, "Lanterna", 60.0, 10.0, 33, 1, "prazo vencido", "A lanterna acende quando quer. Pedido {n}. Troquem por uma que funcione."),
 (D, R, "Projetor", 720.0, 30.0, 15, 1, "valor alto", "A imagem do projetor do pedido {n} fica toda amarelada, já testei em três tomadas. Quero o dinheiro de volta."),
 (D, X, "Tábua de passar", 130.0, 29.0, 28, 1, None, "a tabua de passar do pedido {n} nao trava, desaba sozinha. quero outra"),
 (D, R, "Vaso de cerâmica", 78.0, 17.0, 1, 1, "caixa em bom estado", "A caixa estava perfeita, mas quando abri o vaso do pedido {n} estava em pedaços. Quero reembolso."),
 (D, X, "Teclado sem fio", 150.0, 12.0, 21, 1, "duas letras repetidas, não cobrança", "O teclado do pedido {n} escreve a letra E duas vezes. Dá para trocar?"),
 (D, R, "Climatizador", 455.0, 35.0, 30, 1, "último dia do prazo", "O climatizador, pedido {n}, faz barulho de trator e não refresca. Quero devolver e receber tudo."),
 (A, R, "Tapete redondo", 240.0, 33.0, 4, 1, "não combinou", "O tapete do pedido {n} é bonito, mas ficou estranho no meu quarto. Quero devolver e pegar o dinheiro."),
 (A, R, "Jaqueta jeans", 199.0, 16.0, 6, 1, "não serviu, mas veio o tamanho pedido", "Pedi a jaqueta M, veio M, mas ficou apertada em mim. Pedido {n}. Quero devolver e ser reembolsado."),
 (A, R, "Papel de parede", 160.0, 20.0, 13, 1, "cor certa, cliente não gostou", "O papel de parede do pedido {n} é igual à foto, eu é que enjoei da cor. Quero o valor de volta."),
 (A, R, "Air fryer", 380.0, 28.0, 2, 1, "já tem outro igual", "Minha mãe me deu uma air fryer no mesmo dia, agora tenho duas. Quero devolver a do pedido {n} e receber o dinheiro."),
 (A, R, "Curso em DVD", 110.0, 12.0, 20, 1, None, "Não tenho tempo para o curso do pedido {n}. Prefiro devolver e receber o que paguei."),
 (A, R, "Tênis branco", 270.0, 17.0, 7, 1, "último dia do prazo", "Calcei o tênis do pedido {n} em casa e não me vi usando. Quero desistir e pegar o reembolso."),
 (A, R, "Banqueta", 175.0, 31.0, 9, 1, "medida certa, espaço errado", "A banqueta veio certinha, do tamanho anunciado, só que não cabe na minha cozinha. Pedido {n}. Quero o dinheiro."),
 (A, R, "Console de videogame", 1650.0, 35.0, 3, 1, "valor alto", "Conversei com minha esposa e o videogame do pedido {n} vai ter que voltar. Quero o reembolso."),
 (A, R, "Óculos de sol", 220.0, 11.0, 5, 1, "opinião de outra pessoa", "Todo mundo aqui em casa achou os óculos do pedido {n} feios em mim. Quero devolver e receber."),
 (A, R, "Esteira de ioga", 90.0, 14.0, 8, 1, "um dia depois do prazo", "Larguei a ioga antes de começar. A esteira do pedido {n} está lacrada, quero o dinheiro de volta."),
 (A, R, "Colar", 130.0, 10.0, 1, 1, "presente recusado", "Era presente, mas terminamos ontem. Quero devolver o colar do pedido {n} e receber o valor."),
 (A, R, "Cafeteira italiana", 145.0, 15.0, 16, 1, "achou mais barato", "Achei a mesma cafeteira pela metade do preço em outra loja. Quero devolver a do pedido {n} e meu dinheiro."),
 (A, R, "Quadro magnético", 105.0, 19.0, 6, 1, "comprou por engano", "Comprei errado: queria um quadro de vidro e pedi o magnético. Falha minha. Pedido {n}, quero devolver e receber."),
 (A, R, "Luva de boxe", 160.0, 13.0, 11, 1, "elogio ao produto", "A luva do pedido {n} é excelente, mas o médico me proibiu de lutar. Queria o reembolso."),
 (T, R, "Berço", 640.0, 90.0, 12, 1, "valor alto", "O bebê nasceu e o berço do pedido {n} ainda não. Quero meu dinheiro para comprar em outro lugar."),
 (T, R, "Fantasia infantil", 98.0, 14.0, 6, 1, "um dia depois do limite", "A festa foi ontem e a fantasia do pedido {n} não veio. Não me serve mais, quero o reembolso."),
 (T, R, "Churrasqueira elétrica", 260.0, 34.0, 4, 1, "rastreio parado", "O rastreio do pedido {n} está parado em outra cidade. Desisto da churrasqueira, devolvam o dinheiro."),
 (T, R, "Uniforme escolar", 170.0, 15.0, 9, 1, None, "meu filho ta indo pra escola sem uniforme pq o pedido {n} sumiu no caminho. quero o dinheiro"),
 (T, R, "Pneu de bicicleta", 85.0, 22.0, 2, 1, "cliente ansioso", "Fico na janela todo dia esperando o pneu do pedido {n}. Cansei. Quero reembolso."),
 (T, R, "Estante", 350.0, 75.0, 15, 1, None, "Montei a sala inteira e falta só a estante do pedido {n}, que deveria estar aqui há tempos. Quero o valor de volta."),
 (T, R, "Termômetro digital", 55.0, 9.0, 5, 1, "exatamente no limite", "Precisava do termômetro do pedido {n} para ontem. Cadê? Se é assim, quero meu dinheiro."),
 (T, R, "Sofá-cama", 1300.0, 150.0, 20, 1, "valor alto", "Minhas visitas dormiram no chão porque o sofá-cama do pedido {n} não apareceu. Reembolso, por favor."),
 (T, R, "Protetor solar", 70.0, 12.0, 8, 1, None, "Voltei da praia todo queimado e o protetor do pedido {n} continua sem dar sinal. Quero reembolso."),
 (T, R, "Ventilador de teto", 280.0, 26.0, 3, 1, "promessa do entregador", "O entregador do pedido {n} disse que viria na sexta e não veio. Quero cancelar o ventilador e receber o dinheiro."),
 (E, X, "Camisa social azul", 140.0, 13.0, 8, 1, None, "Abri o pacote do pedido {n} esperando uma camisa azul e saiu uma listrada. Podem corrigir? Quero trocar."),
 (E, X, "Ração para gatos", 115.0, 20.0, 2, 1, "parece que não serve, mas é erro da loja", "Meu gato não vai comer isso: mandaram ração de cachorro no pedido {n}. Quero a de gato."),
 (E, R, "Lâmpada inteligente", 89.0, 10.0, 14, 1, "pede dinheiro, mas a regra só troca", "A lâmpada do pedido {n} é comum, e eu paguei pela inteligente. Quero reembolso."),
 (E, X, "Livro em português", 65.0, 11.0, 27, 1, None, "O livro do pedido {n} chegou em alemão. Eu comprei a edição em português. Quero a certa."),
 (E, X, "Tênis infantil 30", 150.0, 14.0, 35, 1, "prazo vencido", "Só abri hoje: no pedido {n} comprei o tênis número 30 e veio o 33. Quero a troca."),
 (E, X, "Cabo HDMI de 5 metros", 58.0, 9.0, 10, 1, "parece defeito", "O cabo do pedido {n} funciona, mas tem 1 metro e eu paguei pelo de 5. Preciso do comprido."),
 (E, R, "Conjunto de taças", 190.0, 27.0, 5, 1, "pede dinheiro, mas a regra só troca", "Alguém se confundiu aí: no lugar das taças do pedido {n} recebi canecas. Me devolvam o dinheiro."),
 (E, X, "Mouse para canhoto", 210.0, 12.0, 31, 1, "um dia depois do prazo", "Sou canhoto, comprei mouse de canhoto e o do pedido {n} é de destro. Quero trocar."),
 (E, X, "Adaptador 220V", 48.0, 8.0, 19, 1, None, "adaptador do pedido {n} veio 110 e no site eu escolhi 220. qro trocar"),
 (E, X, "Cadeirinha azul", 420.0, 45.0, 6, 1, "gostou do errado, mas quer o certo", "A cadeirinha rosa que chegou até é bonita, mas a que comprei no pedido {n} é azul. Quero a azul."),
 (C, R, "Batedeira planetária", 460.0, 36.0, 5, 2, "não usa a palavra cobrança", "Meu saldo caiu 992 reais, mas a batedeira do pedido {n} custa 496 com frete. Quero a diferença de volta."),
 (C, R, "Escova alisadora", 135.0, 12.0, 10, 2, None, "O valor do pedido {n} saiu da minha conta na segunda e de novo na terça. Quero um deles de volta."),
 (C, R, "Bicicletário", 180.0, 40.0, 3, 1, "cobrança dupla que não existe", "Acho que paguei em dobro o bicicletário do pedido {n}, apareceu repetido no aplicativo do banco. Quero de volta."),
 (C, R, "Fechadura digital", 590.0, 25.0, 17, 2, "valor alto", "No extrato, a fechadura do pedido {n} está lançada duas vezes. Comprei uma só! Quero o valor da outra."),
 (C, R, "Jogo de toalhas", 125.0, 16.0, 22, 1, "cobrança dupla que não existe", "Meu marido e eu recebemos aviso de compra das toalhas do pedido {n}. Pagamos duas vezes? Quero um dos valores de volta."),
 (C, R, "Suporte de TV", 95.0, 18.0, 45, 2, "entrega antiga não importa aqui", "Fechando as contas do mês, vi o suporte de TV do pedido {n} descontado em dobro. Quero a parte repetida."),
 (C, R, "Creme facial", 88.0, 9.0, 4, 2, None, "gente o creme do pedido {n} passou 2x no debito, me devolve uma"),
 (D, X, None, 0, 0, 0, 0, "sem número", "O liquidificador solta cheiro de queimado toda vez que ligo. Quero outro."),
 (C, R, None, 0, 0, 0, 0, "números que não são do pedido", "No dia 12 caíram duas compras de 89 reais no meu cartão final 4410. Quero uma de volta."),
 (A, R, None, 0, 0, 0, 0, "sem número", "O sapato é lindo, mas não vou usar. Como faço para devolver e receber o dinheiro?"),
 (T, R, 31999, 0, 0, 0, 0, "pedido inexistente", "Estou esperando o pedido 31999 há um mês. Quero reembolso."),
 (E, X, 604, 0, 0, 0, 0, "pedido inexistente", "Veio uma bermuda no lugar da calça no pedido 604. Quero a calça."),
 (D, R, 9090, 0, 0, 0, 0, "pedido inexistente", "A torneira elétrica do pedido 9090 dá choque! Quero meu dinheiro de volta."),
]


def criar():
    HOJE = date(2026, 3, 16)  # a mesma de loja/dados.py, que só pode ser carregada depois de gravar os pedidos
    pedidos, casos = {}, []
    for i, (motivo, desejo, produto, valor, frete, dias, cobrancas, armadilha, mensagem) in enumerate(CASOS):
        numero = 5011 + i * 23 if isinstance(produto, str) else produto
        if isinstance(produto, str):
            dia = HOJE - timedelta(days=dias)
            prazo, entregue = (dia, None) if motivo == T else (dia + timedelta(days=1), dia)
            pedidos[numero] = [produto, valor, frete, prazo.isoformat(), entregue and entregue.isoformat(), cobrancas]
        casos.append({"motivo": motivo, "pedido": numero, "desejo": desejo, "armadilha": armadilha, "mensagem": mensagem.replace("{n}", str(numero))})
    random.Random(61).shuffle(casos)
    casos = [{"id": f"S{i:02}", **c} for i, c in enumerate(casos, 1)]
    (RAIZ / "loja/pedidos_prova2.json").write_text("{\n" + ",\n".join(f' "{n}": {json.dumps(p, ensure_ascii=False)}' for n, p in pedidos.items()) + "\n}\n", encoding="utf-8")
    (RAIZ / "casos/segunda60.json").write_text("[\n" + ",\n".join(" " + json.dumps(c, ensure_ascii=False) for c in casos) + "\n]\n", encoding="utf-8")


if __name__ == "__main__":
    criar()
    from casos.criar_prova import amostra  # só agora, para ler os pedidos que acabaram de ser gravados
    amostra(json.loads((RAIZ / "casos/segunda60.json").read_text(encoding="utf-8")), "amostra-da-segunda-prova.md", "segunda prova")
