"""A loja fictícia: pedidos, regras e buscas. Aqui não há IA."""
import json
import re
import sqlite3
import unicodedata
from datetime import date
from pathlib import Path

HOJE = date(2026, 3, 16)  # data fixa, para o resultado não mudar com o calendário
LIMITE = 500.0  # acima disto, uma pessoa decide
REGRAS = json.loads(Path(__file__).with_name("regras.json").read_text(encoding="utf-8"))
REGRA = {r["id"]: r for r in REGRAS}

# número: produto, valor do produto, frete, prazo de entrega, entregue em, cobranças que valem, extras (se houver)
# extras: cancelado_em, reembolsado_em, falta (nome e valor do item que não chegou), estornadas, pendentes
_PEDIDOS = {
    1042: ("Fone de ouvido", 100.0, 20.0, "2026-03-14", "2026-03-13", 1),
    1057: ("Liquidificador", 180.0, 25.0, "2026-02-02", "2026-01-30", 1),
    1063: ("Mochila", 150.0, 18.0, "2026-03-13", "2026-03-12", 1),
    1071: ("Tênis", 260.0, 22.0, "2026-02-26", "2026-02-24", 1),
    1088: ("Cafeteira", 310.0, 30.0, "2026-03-07", None, 1),
    1094: ("Luminária", 90.0, 15.0, "2026-03-14", None, 1),
    1102: ("Camiseta azul", 60.0, 12.0, "2026-03-12", "2026-03-11", 1),
    1119: ("Notebook", 1850.0, 40.0, "2026-03-11", "2026-03-10", 1),
    1125: ("Teclado", 140.0, 16.0, "2026-03-05", "2026-03-04", 2),
    1130: ("Batedeira", 220.0, 28.0, "2026-02-06", "2026-02-04", 1),
    1136: ("Ventilador", 170.0, 24.0, "2026-02-16", "2026-02-14", 1),
    1141: ("Relógio", 240.0, 15.0, "2026-03-10", "2026-03-09", 1),
    1147: ("Mesa de canto", 130.0, 35.0, "2026-03-11", None, 1),
    1153: ("Panela elétrica", 280.0, 26.0, "2026-03-07", "2026-03-06", 1),
    1158: ("Jaqueta", 320.0, 20.0, "2026-02-27", "2026-02-26", 1),
    1162: ("Mouse", 80.0, 12.0, "2026-03-13", "2026-03-12", 1),
    1169: ("Tapete", 200.0, 40.0, "2026-03-05", "2026-03-04", 1),
    1174: ("Coleção de livros", 110.0, 14.0, "2026-03-11", "2026-03-10", 1),
    1180: ("Bicicleta ergométrica", 490.0, 30.0, "2026-03-14", "2026-03-13", 1),
    1186: ("Monitor", 950.0, 45.0, "2026-03-09", "2026-03-08", 1),
    # situações da versão 2
    1201: ("Abajur", 120.0, 18.0, "2026-03-21", None, 1),
    1207: ("Cadeira gamer", 890.0, 70.0, "2026-03-24", None, 1),
    1213: ("Kit de jardinagem", 135.0, 16.0, "2026-03-19", None, 1),
    1219: ("Edredom", 210.0, 25.0, "2026-03-12", None, 1, {"cancelado_em": "2026-03-05"}),
    1226: ("Fogão portátil", 260.0, 32.0, "2026-03-02", "2026-03-01", 1, {"cancelado_em": "2026-03-04"}),
    1232: ("Smart TV", 1400.0, 90.0, "2026-03-15", None, 1, {"cancelado_em": "2026-03-09"}),
    1238: ("Sanduicheira", 130.0, 17.0, "2026-03-04", "2026-03-03", 1, {"cancelado_em": "2026-03-06", "reembolsado_em": "2026-03-10"}),
    1245: ("Guitarra", 480.0, 40.0, "2026-02-27", None, 1, {"cancelado_em": "2026-03-06", "reembolsado_em": "2026-03-11"}),
    1251: ("Botas de couro", 290.0, 20.0, "2026-03-08", "2026-03-07", 1, {"cancelado_em": "2026-03-09", "reembolsado_em": "2026-03-13"}),
    1257: ("Jogo de panelas e frigideira", 380.0, 35.0, "2026-03-09", "2026-03-08", 1, {"falta": ["Frigideira", 90.0]}),
    1264: ("Escrivaninha e cadeira", 640.0, 80.0, "2026-03-03", "2026-03-02", 1, {"falta": ["Cadeira", 230.0]}),
    1270: ("Dois livros de culinária", 118.0, 14.0, "2026-03-11", "2026-03-10", 1, {"falta": ["Livro de massas", 62.0]}),
    1276: ("Purificador de ar", 340.0, 24.0, "2026-03-06", "2026-03-05", 1, {"estornadas": 1}),
    1283: ("Skate", 230.0, 21.0, "2026-03-12", "2026-03-11", 1, {"pendentes": 1}),
    1289: ("Espelho de parede", 175.0, 38.0, "2026-03-05", "2026-03-04", 1, {"estornadas": 1}),
    1295: ("Violino infantil", 310.0, 26.0, "2026-03-13", "2026-03-12", 1, {"pendentes": 1}),
    1302: ("Liquidificador portátil", 125.0, 13.0, "2026-03-07", "2026-03-06", 1),
    1308: ("Cafeteira de prensa", 98.0, 12.0, "2026-03-10", "2026-03-09", 1),
    1314: ("Drone", 780.0, 28.0, "2026-03-03", "2026-03-02", 1),
    1321: ("Mesa de som", 420.0, 33.0, "2026-03-06", "2026-03-05", 2),
    1327: ("Cortina blackout", 165.0, 19.0, "2026-03-11", "2026-03-10", 1),
    1333: ("Quebra-cabeça de 1000 peças", 85.0, 11.0, "2026-03-08", "2026-03-07", 1),
    1340: ("Estante de aço", 270.0, 55.0, "2026-02-05", "2026-02-03", 1),
    1346: ("Robô aspirador", 460.0, 30.0, "2026-03-04", "2026-03-03", 1),
    1352: ("Tênis de trilha", 285.0, 19.0, "2026-03-09", "2026-03-08", 1),
    1359: ("Carrinho de bebê", 450.0, 48.0, "2026-03-12", "2026-03-11", 1),
    1365: ("Panela de arroz", 155.0, 18.0, "2026-03-10", "2026-03-09", 1),
    1371: ("Barbeador", 190.0, 12.0, "2026-03-07", "2026-03-06", 1),
    1378: ("Umidificador", 140.0, 15.0, "2026-01-28", "2026-01-26", 1),
    1384: ("Jogo de taças", 160.0, 22.0, "2026-03-13", "2026-03-12", 2),
}
for _arquivo in Path(__file__).parent.glob("pedidos_prova*.json"):  # os pedidos das provas, criados por casos/criar_prova*.py
    _PEDIDOS |= {int(n): tuple(p) for n, p in json.loads(_arquivo.read_text(encoding="utf-8")).items()}


SITUACAO = {
    "entregue": "entregue", "a_caminho": "ainda não entregue", "parcial": "entregue em parte: um item não chegou",
    "cancelado": "cancelado, e o dinheiro ainda não foi devolvido", "reembolsado": "cancelado, e o dinheiro já foi devolvido",
}


def consultar_pedido(numero):
    """Devolve o pedido com as contas de dias já feitas, ou None se ele não existir."""
    if numero not in _PEDIDOS:
        return None
    produto, valor, frete, prazo, entregue, cobrancas, *resto = _PEDIDOS[numero]
    extras = resto[0] if resto else {}
    atraso = (HOJE - date.fromisoformat(prazo)).days if entregue is None else 0
    if extras.get("reembolsado_em"):
        situacao = "reembolsado"
    elif extras.get("cancelado_em"):
        situacao = "cancelado"
    elif extras.get("falta"):
        situacao = "parcial"
    else:
        situacao = "entregue" if entregue else "a_caminho"
    pedido = {
        "numero": numero, "produto": produto, "valor_do_produto": valor, "frete": frete,
        "valor_total_do_pedido": valor + frete, "quantidade_de_cobrancas": cobrancas,
        "entregue": entregue is not None,
        "dias_desde_a_entrega": (HOJE - date.fromisoformat(entregue)).days if entregue else None,
        "dias_de_atraso": max(atraso, 0),
        "situacao": situacao, "situacao_em_palavras": SITUACAO[situacao],
    }
    if atraso <= 0 and entregue is None:
        pedido["dias_ate_o_prazo_de_entrega"] = -atraso
    if situacao == "reembolsado":
        pedido["dinheiro_devolvido_em"] = date.fromisoformat(extras["reembolsado_em"]).strftime("%d/%m/%Y")
    if situacao == "parcial":
        pedido["item_que_falta"], pedido["valor_do_item_que_falta"] = extras["falta"]
    for campo, nome in (("estornadas", "cobrancas_ja_estornadas"), ("pendentes", "cobrancas_ainda_nao_confirmadas")):
        if extras.get(campo):
            pedido[nome] = extras[campo]
    return pedido


def vale(regra, pedido):
    """Compara os números do pedido com a condição da regra. O modelo errava esta conta; o código, não."""
    if pedido["situacao"] not in regra["situacao"]:  # a R0 e a R16 não têm situação: só valem sem pedido encontrado
        return False
    c = regra.get("condicao")
    if c is None:
        return True
    n = pedido[c["campo"]]
    return (c["min"] is None or n >= c["min"]) and (c["max"] is None or n <= c["max"])


def so_as_que_valem(regras, pedido):
    """Tira as regras que os números do pedido descartam. Só avisar não bastou: o atendente ignorava o aviso."""
    gerais = [r["id"] for r in REGRAS if r["motivo"] == ["qualquer"] and vale(r, pedido)]  # cancelado ou já reembolsado
    return [para_o_agente(i) for i in dict.fromkeys([r["id"] for r in regras if vale(REGRA[r["id"]], pedido)] + gerais)]


def para_o_agente(id):
    return {"id": id, "texto": REGRA[id]["texto"], "decisoes_permitidas": REGRA[id]["decisao"]}


def motivos_de(regra):
    """Os motivos que levam a esta regra. None: o motivo não muda o resultado."""
    return None if REGRA[regra]["motivo"] == ["qualquer"] else REGRA[regra]["motivo"]


def regras_do_motivo(motivo, pedido):
    """As regras que valem para este motivo neste pedido. Vazio: os fatos do sistema desmentem o motivo."""
    return {r["id"] for r in REGRAS if r["motivo"] == ["qualquer"] or motivo in r["motivo"] if vale(r, pedido)}


def _palavras(texto):
    limpo = unicodedata.normalize("NFD", texto.lower()).encode("ascii", "ignore").decode()
    return [p for p in re.findall(r"[a-z]+", limpo) if len(p) > 3]


def buscar_regras(texto, quantas=6):
    """Busca por palavras. A R0 e a R16 vêm sempre. A R13 e a R17 dependem só da situação do pedido e entram em so_as_que_valem."""
    banco = sqlite3.connect(":memory:")
    banco.execute("create virtual table regras using fts5(id unindexed, motivo, texto)")
    banco.executemany("insert into regras values (?, ?, ?)", [
        (r["id"], " ".join(_palavras(" ".join(r["motivo"]))), " ".join(_palavras(r["texto"]))) for r in REGRAS if r["motivo"] != ["qualquer"]])
    termos = " OR ".join(f'"{p}"' for p in dict.fromkeys(_palavras(texto)))
    achadas = banco.execute("select id from regras where regras match ? order by bm25(regras, 0, 10, 1) limit ?",
                            (termos, quantas)).fetchall() if termos else []
    banco.close()
    return [para_o_agente(i) for i in ["R0", "R16", *(a[0] for a in achadas)]]
