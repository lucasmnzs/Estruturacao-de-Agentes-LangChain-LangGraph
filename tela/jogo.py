"""Monta o jogo "Você contra a equipe": uma página só, que não usa IA nem servidor.

python -m tela.jogo    recria jogo/index.html com os casos da prova mais recente
"""
import json
import re
from pathlib import Path

from estatistica import fim
from loja.dados import LIMITE, REGRA, consultar_pedido
from tela.gerar import RAIZ, montar, reais, resultado

SAIDA = RAIZ / "jogo" / "index.html"


def dias(n):
    return "1 dia" if n == 1 else f"{n} dias"


def ficha(numero):
    """O que o sistema da loja sabe do pedido: os mesmos fatos que a equipe recebe."""
    if numero is None:
        return [["Pedido", "O cliente não informou o número"]]
    p = consultar_pedido(numero)
    if p is None:
        return [["Pedido", f"{numero}: não existe no sistema"]]
    entrega = {"cancelado": "Cancelado. O dinheiro ainda não foi devolvido", "reembolsado": f"Cancelado. Dinheiro devolvido em {p.get('dinheiro_devolvido_em')}"}.get(p["situacao"])
    if not entrega and p["entregue"]:
        entrega = "Entregue hoje" if p["dias_desde_a_entrega"] == 0 else f"Entregue há {dias(p['dias_desde_a_entrega'])}"
    if not entrega:
        entrega = f"Não chegou. Atraso de {dias(p['dias_de_atraso'])}" if p["dias_de_atraso"] else "A caminho, dentro do prazo"
    linhas = [["Pedido", f"{numero}: {p['produto']}"], ["Valor", f"{reais(p['valor_do_produto'])} + {reais(p['frete'])} de frete = {reais(p['valor_total_do_pedido'])}"], ["Entrega", entrega]]
    if p["situacao"] == "parcial":
        linhas.append(["Faltou", f"{p['item_que_falta']}, de {reais(p['valor_do_item_que_falta'])}"])
    cobrancas = "1 valendo" if p["quantidade_de_cobrancas"] == 1 else f"{p['quantidade_de_cobrancas']} valendo"
    cobrancas += ", e 1 repetida já estornada" if p.get("cobrancas_ja_estornadas") else ""
    cobrancas += ", e 1 ainda não confirmada pelo cartão" if p.get("cobrancas_ainda_nao_confirmadas") else ""
    return [*linhas, ["Cobranças", cobrancas]]


def casos():
    """No jogo, vale o que foi feito com o cliente: reembolso acima do limite conta como passar para uma pessoa."""
    rodada = resultado("equipe")
    linhas = [json.loads(l) for l in (RAIZ / "registros" / f"{rodada['rodada']}.jsonl").read_text(encoding="utf-8").splitlines()]
    passos = {c["id"]: c for c in montar(linhas, {})}
    fontes = {}
    for arquivo in (RAIZ / "casos").glob("*135.json"):
        fontes |= {c["id"]: c for c in json.loads(arquivo.read_text(encoding="utf-8"))}
    saida = []
    for c in rodada["casos"]:
        certa, fonte = c["certa"], fontes[c["id"]]
        saida.append({"id": c["id"], "mensagem": fonte["mensagem"], "ficha": ficha(fonte["pedido"]), "certa": fim(certa, certa["destino"]), "equipe": fim(c["proposta"], c["destino"]),
                      "regra": certa["regra"], "valor": reais(certa["valor"]) if certa["valor"] else None, "alto": certa["valor"] > LIMITE, "segundos": c["segundos"],
                      "passos": [{k: v for k, v in p.items() if k not in ("carta", "erro") or v} for p in passos[c["id"]]["passos"]]})
    return saida


def principal():
    cena = "\n".join(re.findall(r"/\*cena\*/\n(.*?)/\*fim da cena\*/", (RAIZ / "tela/modelo.html").read_text(encoding="utf-8"), re.S)).replace("Checagem (código)", "Checagem")  # a cena é menor
    pagina = (RAIZ / "tela/jogo.html").read_text(encoding="utf-8")
    dados = json.dumps(casos(), ensure_ascii=False, separators=(",", ":")).replace("<", "\\u003c")
    regras = json.dumps({i: r["texto"] for i, r in REGRA.items()}, ensure_ascii=False).replace("<", "\\u003c")
    for marca, texto in (("/*CENA*/", cena), ("/*CASOS*/[]", dados), ("/*REGRAS*/{}", regras)):
        assert pagina.count(marca) == 1, marca
        pagina = pagina.replace(marca, texto)
    SAIDA.parent.mkdir(exist_ok=True)
    SAIDA.write_text(pagina, encoding="utf-8", newline="\n")
    print(f"{SAIDA.relative_to(RAIZ)}: {len(pagina.encode()) // 1024} KB")


if __name__ == "__main__":
    principal()
