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

# número: produto, valor do produto, frete, prazo de entrega, entregue em, cobranças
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
}
for _arquivo in Path(__file__).parent.glob("pedidos_prova*.json"):  # os pedidos das provas, criados por casos/criar_prova*.py
    _PEDIDOS |= {int(n): tuple(p) for n, p in json.loads(_arquivo.read_text(encoding="utf-8")).items()}


def consultar_pedido(numero):
    """Devolve o pedido com as contas de dias já feitas, ou None se ele não existir."""
    if numero not in _PEDIDOS:
        return None
    produto, valor, frete, prazo, entregue, cobrancas = _PEDIDOS[numero]
    atraso = (HOJE - date.fromisoformat(prazo)).days if entregue is None else 0
    return {
        "numero": numero, "produto": produto, "valor_do_produto": valor, "frete": frete,
        "valor_total_do_pedido": valor + frete, "quantidade_de_cobrancas": cobrancas,
        "entregue": entregue is not None,
        "dias_desde_a_entrega": (HOJE - date.fromisoformat(entregue)).days if entregue else None,
        "dias_de_atraso": max(atraso, 0),
    }


def vale(regra, pedido):
    """Compara os números do pedido com a condição da regra. O modelo errava esta conta; o código, não."""
    c = regra.get("condicao")
    if c is None:  # a R0 só vale sem pedido encontrado
        return False
    n = pedido[c["campo"]]
    if n is None or (c["campo"] == "dias_de_atraso" and pedido["entregue"]):
        return False
    return (c["min"] is None or n >= c["min"]) and (c["max"] is None or n <= c["max"])


def so_as_que_valem(regras, pedido):
    """Tira as regras que os números do pedido descartam. Só avisar não bastou: o atendente ignorava o aviso."""
    return [r for r in regras if vale(REGRA[r["id"]], pedido)]


def _palavras(texto):
    limpo = unicodedata.normalize("NFD", texto.lower()).encode("ascii", "ignore").decode()
    return [p for p in re.findall(r"[a-z]+", limpo) if len(p) > 3]


def buscar_regras(texto, quantas=4):
    """Busca por palavras. É o ponto que o Elasticsearch vai substituir. A R0 vale sempre, então vem sempre."""
    banco = sqlite3.connect(":memory:")
    banco.execute("create virtual table regras using fts5(id unindexed, motivo, texto)")
    banco.executemany("insert into regras values (?, ?, ?)", [
        (r["id"], " ".join(_palavras(r["motivo"])), " ".join(_palavras(r["texto"]))) for r in REGRAS if r["id"] != "R0"])
    termos = " OR ".join(f'"{p}"' for p in dict.fromkeys(_palavras(texto)))
    achadas = banco.execute("select id from regras where regras match ? order by bm25(regras, 0, 10, 1) limit ?",
                            (termos, quantas)).fetchall() if termos else []
    banco.close()
    return [{"id": i, "texto": REGRA[i]["texto"]} for i in ["R0", *(a[0] for a in achadas)]]
