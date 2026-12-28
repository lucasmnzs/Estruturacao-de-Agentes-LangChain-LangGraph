"""O supervisor ajuda ou atrapalha? Compara o motivo certo com a leitura do coordenador, antes e depois do supervisor, sem rodar o resto da equipe.

python testar_supervisor.py                       os exemplos da versão 2 (casos/novas42.json)
python testar_supervisor.py casos/segunda60.json  outros arquivos de casos já vistos
python testar_supervisor.py N01 N07               só alguns, para um teste rápido

A leitura do coordenador fica guardada em registros/leituras.json. Se a instrução ou o modelo mudar, ela é refeita.
"""
import hashlib
import json
import sys
import time
from collections import Counter
from pathlib import Path

from equipe.grafo import INSTRUCOES, SEM_CONFERENCIA, supervisionar, triar
from equipe.modelo import FalhaAgente, Modelo
from equipe.registro import execucao
from loja.dados import consultar_pedido
from loja.gabarito import resposta_certa

sys.stdout.reconfigure(encoding="utf-8")
arquivos = [a for a in sys.argv[1:] if a.endswith(".json")] or ["casos/novas42.json"]
ids = [a for a in sys.argv[1:] if not a.endswith(".json")]
casos = [c for a in arquivos for c in json.loads(Path(a).read_text(encoding="utf-8")) if not ids or c["id"] in ids]
modelo = Modelo()
execucao.set(f"leituras_{modelo.nome.replace(':', '-')}_{time.strftime('%Y%m%d-%H%M%S')}")
modelo.ficar_sozinho()
guardado = Path("registros/leituras.json")
leituras = json.loads(guardado.read_text(encoding="utf-8")) if guardado.exists() else {}


def resposta(motivo, numero, desejo):
    try:
        return resposta_certa(motivo, numero, desejo)
    except (AssertionError, ValueError):  # o motivo não combina com o pedido
        return None


placar, inicio, sem, com = Counter(), time.perf_counter(), Counter(), Counter()
for i, c in enumerate(casos, 1):
    chave = hashlib.sha256((modelo.nome + INSTRUCOES["coordenador"] + c["mensagem"]).encode()).hexdigest()[:16]
    if chave not in leituras:
        try:
            leituras[chave] = triar(modelo, c["id"], c["mensagem"]).model_dump()
        except FalhaAgente:
            leituras[chave] = None
        guardado.write_text(json.dumps(leituras, ensure_ascii=False), encoding="utf-8")
    t, certa = leituras[chave], resposta_certa(c["motivo"], c["pedido"], c["desejo"])
    pedido = consultar_pedido(t["numero_pedido"]) if t else None

    def nota(motivo):
        r = resposta(motivo, t["numero_pedido"], c["desejo"]) if t and motivo else None
        return "pessoa" if r is None else "certa" if r == certa else "pessoa" if r["destino"] == "pessoa" else "erro ao cliente"
    antes = nota(t and t["motivo"])
    final, por_que = t and t["motivo"], None
    r = resposta(t["motivo"], t["numero_pedido"], "") if pedido else None
    if r and r["regra"] not in SEM_CONFERENCIA:
        try:
            final, por_que = supervisionar(modelo, c["id"], c["mensagem"], t["motivo"], pedido)
        except FalhaAgente as e:
            final, por_que = None, str(e)
    depois = nota(final)
    sem[antes] += 1
    com[depois] += 1
    placar[f"{antes} -> {depois}"] += 1
    if por_que or antes != "certa":
        print(c["id"], f"{antes} -> {depois}", "| certo:", c["motivo"], "| coordenador:", t and t["motivo"], t and t["numero_pedido"], "| ficou:", final, "|", (por_que or "sem objeção")[:110], "|", c["mensagem"][:170], flush=True)
    if i % 20 == 0:
        modelo.descarregar()
print("sem supervisor:", dict(sem), "\ncom supervisor:", dict(com), "\nmudanças:", {k: v for k, v in placar.items() if len(set(k.split(" -> "))) > 1},
      f"\n{(time.perf_counter() - inicio) / len(casos):.1f} s por caso")
modelo.descarregar()
