"""Compara as três versões em uma prova. Escrito antes de a primeira prova rodar.

python comparar.py [pasta em resultados/] [modelo]
"""
import json
import sys
from math import comb, sqrt
from pathlib import Path
from statistics import median

sys.stdout.reconfigure(encoding="utf-8")


def mcnemar(so_a, so_b):
    """Teste exato, só com os casos em que uma versão acertou e a outra errou."""
    n = so_a + so_b
    return min(1.0, 2 * sum(comb(n, k) for k in range(min(so_a, so_b) + 1)) / 2**n) if n else 1.0


def intervalo(certas, n, z=1.96):
    """Intervalo de Wilson, de 95%."""
    p, d = certas / n, 1 + z * z / n
    meio, lado = (p + z * z / (2 * n)) / d, z * sqrt(p * (1 - p) / n + z * z / (4 * n * n)) / d
    return meio - lado, meio + lado


if __name__ == "__main__":
    pasta, modelo = (sys.argv[1:] + ["prova2", "qwen3-4b"][len(sys.argv) - 1:])[:2]
    r = {v: json.loads(next(Path("resultados", pasta).glob(f"*_{v}_{modelo}.json")).read_text(encoding="utf-8"))["casos"] for v in ("sozinho", "etapas", "equipe")}
    for v, casos in r.items():
        n, certas = len(casos), sum(c["decisao_certa"] for c in casos)
        a, b = intervalo(certas, n)
        erradas = [c["id"] for c in casos if not c["decisao_certa"] and c["destino"] == "resposta"]
        sem_precisar = [c["id"] for c in casos if c["destino"] == "pessoa" and c["certa"]["destino"] == "resposta"]
        sem_passar = [c["id"] for c in casos if c["destino"] == "resposta" and c["certa"]["destino"] == "pessoa"]
        print(f"{v}: {certas}/{n} certas ({certas / n:.0%}; intervalo de 95%: {a:.0%} a {b:.0%}), mediana {median(c['segundos'] for c in casos):.1f} s")
        print(f"   erradas que sairiam ao cliente: {len(erradas)} {erradas}\n   foram para uma pessoa sem precisar: {sem_precisar}\n   deviam ir para uma pessoa e não foram: {sem_passar}")
    for a, b in (("equipe", "etapas"), ("equipe", "sozinho"), ("etapas", "sozinho")):
        pares = list(zip((c["decisao_certa"] for c in r[a]), (c["decisao_certa"] for c in r[b]), strict=True))
        so_a, so_b = sum(x and not y for x, y in pares), sum(y and not x for x, y in pares)
        print(f"{a} x {b}: só {a} acertou {so_a}, só {b} acertou {so_b}, p = {mcnemar(so_a, so_b):.3f}")
