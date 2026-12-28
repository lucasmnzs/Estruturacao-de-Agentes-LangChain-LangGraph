"""Cria a terceira prova: 135 casos novos, com todas as regras da versão 2.

As mensagens (terceira135-fonte.json) foram escritas por outro agente de IA, que recebeu as regras, mas não viu as instruções da equipe.
Quem ajustou os agentes só leu as mensagens depois da prova. A resposta certa é calculada por loja/gabarito.py.
python -m casos.criar_prova3    não usa IA
"""
import json
import random
from datetime import date, timedelta
from pathlib import Path

RAIZ = Path(__file__).parent.parent
HOJE = date(2026, 3, 16)  # a mesma de loja/dados.py


def antes(dias):
    return (HOJE - timedelta(days=dias)).isoformat()


def pedido(c):
    dias, situacao, extras = c["dias"], c["situacao"], {}
    if situacao == "nao_entregue" or dias is None:
        prazo, entregue = antes(3 if dias is None else dias), None
    else:
        prazo, entregue = antes(dias - 1), antes(dias)
    if situacao in ("cancelado", "reembolsado"):
        cancelou = 8 if dias is None else max(2, min(8, dias))
        extras["cancelado_em"] = antes(cancelou)
        if situacao == "reembolsado":
            extras["reembolsado_em"] = antes(cancelou // 2)
    if c["item_pendente"]:
        extras["falta"] = [c["item_pendente"]["nome"], c["item_pendente"]["valor"]]
    if c["cobranca_extra"]:
        extras[{"estornada": "estornadas", "pendente": "pendentes"}[c["cobranca_extra"]]] = 1
    return [c["produto"], c["valor"], c["frete"], prazo, entregue, c["cobrancas"], *([extras] if extras else [])]


def criar():
    pedidos, casos = {}, []
    for i, c in enumerate(json.loads((RAIZ / "casos/terceira135-fonte.json").read_text(encoding="utf-8"))):
        numero = c["numero"]
        if numero == "auto":
            numero = 7013 + i * 19
            pedidos[numero] = pedido(c)
        casos.append({"motivo": c["motivo"], "pedido": numero, "desejo": c["desejo"], "regra_esperada": c["regra"], "armadilha": c["armadilha"],
                      "mensagem": c["mensagem"].replace("{n}", str(numero))})
    random.Random(62).shuffle(casos)
    casos = [{"id": f"V{i:03}", **c} for i, c in enumerate(casos, 1)]
    (RAIZ / "loja/pedidos_prova3.json").write_text("{\n" + ",\n".join(f' "{n}": {json.dumps(p, ensure_ascii=False)}' for n, p in pedidos.items()) + "\n}\n", encoding="utf-8")
    (RAIZ / "casos/terceira135.json").write_text("[\n" + ",\n".join(" " + json.dumps(c, ensure_ascii=False) for c in casos) + "\n]\n", encoding="utf-8")


if __name__ == "__main__":
    criar()
    from casos.criar_prova import amostra  # só agora, para ler os pedidos que acabaram de ser gravados
    amostra(json.loads((RAIZ / "casos/terceira135.json").read_text(encoding="utf-8")), "amostra-da-terceira-prova.md", "terceira prova", 20)
