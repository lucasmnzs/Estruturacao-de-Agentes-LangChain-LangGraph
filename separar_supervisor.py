"""O supervisor vale a pena? Separa, na mesma rodada da equipe, a decisão que estava pronta quando ele entrou.

python separar_supervisor.py prova4    grava resultados/prova4/..._sem-supervisor_... e mostra a comparação. Não usa IA.
"""
import json
import sys
from collections import Counter
from pathlib import Path

from estatistica import errou_ao_cliente
from loja.dados import LIMITE
from rodar import corrigir


def binomial(b, c):
    """McNemar exato, dos dois lados."""
    from math import comb
    n = b + c
    return min(1, 2 * sum(comb(n, i) for i in range(min(b, c) + 1)) / 2 ** n) if n else 1.0


def separar(pasta):
    arquivo = next(Path("resultados", pasta).glob("*_equipe_*.json"))
    com = json.loads(arquivo.read_text(encoding="utf-8"))
    passos = {}
    for l in Path("registros", com["rodada"] + ".jsonl").read_text(encoding="utf-8").splitlines():
        passos.setdefault(json.loads(l)["caso"], []).append(json.loads(l))
    sem = []
    for c in com["casos"]:
        linhas = passos[c["id"]]
        i = next((k for k, l in enumerate(linhas) if l["agente"] == "supervisor"), None)
        if i is None:  # ele não entrou: as duas versões são iguais
            sem.append({**c, "supervisor": False})
            continue
        proposta = [json.loads(l["saida"]) for l in linhas[:i] if l["agente"] == "atendente" and not l["erro"]][-1]
        destino = "pessoa" if proposta["valor"] > LIMITE or proposta["decisao"] == "encaminhar" else "resposta"
        depois = sum(l.get("segundos") or 0 for l in linhas[i:])
        sem.append({"id": c["id"], **corrigir({"proposta": proposta, "destino": destino}, c["certa"]), "segundos": round(c["segundos"] - depois, 1), "certa": c["certa"],
                    "proposta": proposta, "destino": destino, "supervisor": True})
    arquivo.with_name(arquivo.name.replace("_equipe_", "_sem-supervisor_")).write_text(
        json.dumps({"rodada": com["rodada"], "casos": sem}, ensure_ascii=False, indent=1), encoding="utf-8")
    return sem, com["casos"]


if __name__ == "__main__":
    sys.stdout.reconfigure(encoding="utf-8")
    sem, com = separar(sys.argv[1] if len(sys.argv) > 1 else "prova4")

    def situacao(c):
        return "certa" if c["decisao_certa"] else "erro ao cliente" if errou_ao_cliente(c) else "errou, mas foi para uma pessoa"
    for nome, casos in (("sem supervisor", sem), ("com supervisor", com)):
        print(f"{nome}: {dict(Counter(map(situacao, casos)))}, erros ao cliente {sum(map(errou_ao_cliente, casos))}, tempo médio {sum(c['segundos'] for c in casos) / len(casos):.1f} s")
    for nome, bom in (("erros ao cliente", lambda c: not errou_ao_cliente(c)), ("acertos", lambda c: c["decisao_certa"])):
        ganhou, perdeu = sum(bom(b) > bom(a) for a, b in zip(sem, com)), sum(bom(b) < bom(a) for a, b in zip(sem, com))
        print(f"{nome}: o supervisor melhorou {ganhou} e piorou {perdeu}, p = {binomial(ganhou, perdeu):.4f}")
    for a, b in zip(sem, com):
        if situacao(a) != situacao(b) or (a["proposta"] or {}).get("regra") != (b["proposta"] or {}).get("regra"):
            print(a["id"], "certa:", a["certa"]["regra"], "|", (a["proposta"] or {}).get("regra"), situacao(a), "->", (b["proposta"] or {}).get("regra"), situacao(b))
