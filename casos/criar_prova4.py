"""Cria a quarta prova: outros 135 casos novos, para o supervisor refeito. As regras são as mesmas da terceira.

As mensagens (quarta135-fonte.json) foram escritas por outro agente de IA, que não viu os agentes nem o que mudou neles.
Quem ajustou os agentes só leu as mensagens depois da prova. A resposta certa é calculada por loja/gabarito.py.
python -m casos.criar_prova4    não usa IA
"""
import json
import random

from casos.criar_prova3 import RAIZ, pedido


def criar():
    pedidos, casos = {}, []
    for i, c in enumerate(json.loads((RAIZ / "casos/quarta135-fonte.json").read_text(encoding="utf-8"))):
        numero = c["numero"]
        if numero == "auto":
            numero = 10007 + i * 17
            pedidos[numero] = pedido(c)
        casos.append({"motivo": c["motivo"], "pedido": numero, "desejo": c["desejo"], "regra_esperada": c["regra"], "armadilha": c["armadilha"],
                      "mensagem": c["mensagem"].replace("{n}", str(numero))})
    random.Random(63).shuffle(casos)
    casos = [{"id": f"X{i:03}", **c} for i, c in enumerate(casos, 1)]
    (RAIZ / "loja/pedidos_prova4.json").write_text("{\n" + ",\n".join(f' "{n}": {json.dumps(p, ensure_ascii=False)}' for n, p in pedidos.items()) + "\n}\n", encoding="utf-8")
    (RAIZ / "casos/quarta135.json").write_text("[\n" + ",\n".join(" " + json.dumps(c, ensure_ascii=False) for c in casos) + "\n]\n", encoding="utf-8")


if __name__ == "__main__":
    criar()
    from casos.criar_prova import amostra  # só agora, para ler os pedidos que acabaram de ser gravados
    amostra(json.loads((RAIZ / "casos/quarta135.json").read_text(encoding="utf-8")), "amostra-da-quarta-prova.md", "quarta prova", 20)
