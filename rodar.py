"""Roda os casos e compara com a resposta certa.

python rodar.py --versao equipe --modelo qwen3:4b
python rodar.py --mapa
"""
import argparse
import json
import sys
import time
from pathlib import Path

from langgraph.checkpoint.sqlite import SqliteSaver

from equipe.grafo import montar
from equipe.modelo import PADRAO, Modelo
from equipe.registro import PASTA, execucao
from loja.gabarito import resposta_certa

sys.stdout.reconfigure(encoding="utf-8")


def corrigir(saida, certa):
    p = saida.get("proposta") or {}
    decisao = all(p.get(k) == certa[k] for k in ("decisao", "regra")) and abs(p.get("valor", -1) - certa["valor"]) < 0.01
    return {"decisao_certa": decisao, "destino_certo": saida["destino"] == certa["destino"]}


def main():
    a = argparse.ArgumentParser()
    a.add_argument("--versao", choices=["sozinho", "etapas", "equipe"], default="equipe")
    a.add_argument("--modelo", default=PADRAO)
    a.add_argument("--casos", default="casos/teste10.json")
    a.add_argument("--so", nargs="*", help="ids de casos, para um teste rápido")
    a.add_argument("--mapa", action="store_true", help="mostra o mapa gerado pelo código")
    a = a.parse_args()
    modelo = Modelo(a.modelo)
    if a.mapa:
        print(montar(a.versao, modelo).get_graph().draw_mermaid())
        return

    nome = f"{Path(a.casos).stem}_{a.versao}_{a.modelo.replace(':', '-')}"
    rodada = f"{nome}_{time.strftime('%Y%m%d-%H%M%S')}"
    execucao.set(rodada)
    PASTA.mkdir(exist_ok=True)
    modelo.ficar_sozinho()
    casos = [c for c in json.loads(Path(a.casos).read_text(encoding="utf-8")) if not a.so or c["id"] in a.so]
    linhas = []
    with SqliteSaver.from_conn_string(str(PASTA / "memoria.sqlite")) as memoria:
        grafo = montar(a.versao, modelo, memoria)
        for i, c in enumerate(casos, 1):
            inicio = time.perf_counter()
            saida = grafo.invoke({"id": c["id"], "mensagem": c["mensagem"], "falhas": []}, {"configurable": {"thread_id": f"{rodada}:{c['id']}"}})
            certa = resposta_certa(c["motivo"], c["pedido"], c["desejo"])
            nota = corrigir(saida, certa)
            linhas.append({"id": c["id"], **nota, "segundos": round(time.perf_counter() - inicio, 1), "certa": certa,
                           **{k: saida.get(k) for k in ("proposta", "carta", "destino", "encaminhar", "devolucoes", "falhas")}})
            p = saida.get("proposta") or {}
            print(c["id"], "CERTO " if nota["decisao_certa"] else "ERRADO", p.get("decisao"), p.get("valor"), p.get("regra"), "->", saida["destino"],
                  f"{linhas[-1]['segundos']} s", f"devoluções {saida.get('devolucoes', 0)}", flush=True)
            if i % 5 == 0:
                modelo.descarregar()
    if not a.so:
        Path("resultados").mkdir(exist_ok=True)
        Path(f"resultados/{nome}.json").write_text(json.dumps({"rodada": rodada, "casos": linhas}, ensure_ascii=False, indent=1), encoding="utf-8")
    n = len(linhas)
    print(f"{a.versao}: decisão certa {sum(l['decisao_certa'] for l in linhas)}/{n}, destino certo {sum(l['destino_certo'] for l in linhas)}/{n}, "
          f"tempo mediano {sorted(l['segundos'] for l in linhas)[n // 2]} s")


if __name__ == "__main__":
    main()
