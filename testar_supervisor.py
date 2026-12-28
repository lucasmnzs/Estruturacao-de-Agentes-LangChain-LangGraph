"""O supervisor lê bem as mensagens? Compara a leitura dele com o motivo certo de cada caso, sem rodar o resto da equipe.

python testar_supervisor.py                     todos os casos já vistos
python testar_supervisor.py P12 P26 P57 D09     só alguns, para um teste rápido
"""
import json
import sys
import time
from pathlib import Path

from equipe.grafo import NOME, supervisionar
from equipe.modelo import Modelo
from equipe.registro import execucao
from loja.dados import consultar_pedido

sys.stdout.reconfigure(encoding="utf-8")
casos = [c for a in ("teste10", "dificeis12", "prova60") for c in json.loads(Path(f"casos/{a}.json").read_text(encoding="utf-8"))]
casos = [c for c in casos if consultar_pedido(c["pedido"]) and (len(sys.argv) == 1 or c["id"] in sys.argv[1:])]
modelo = Modelo()
execucao.set(f"supervisor_{modelo.nome.replace(':', '-')}_{time.strftime('%Y%m%d-%H%M%S')}")
modelo.ficar_sozinho()
placar, inicio = {"aprovar": 0, "devolver": 0, "pessoa": 0}, time.perf_counter()
for i, c in enumerate(casos, 1):
    veredito, motivo = supervisionar(modelo, c["id"], c["mensagem"], c["motivo"])  # recebe o motivo certo: devia aprovar sempre
    placar[veredito] += 1
    if veredito != "aprovar":
        print(c["id"], "certo:", NOME[c["motivo"]], "|", veredito, "|", motivo, "|", c["mensagem"], flush=True)
    if i % 20 == 0:
        modelo.descarregar()
print(f"{placar['aprovar']}/{len(casos)} leituras certas; alarmes falsos: {placar['devolver']} devoluções e {placar['pessoa']} para uma pessoa; "
      f"{(time.perf_counter() - inicio) / len(casos):.1f} s por caso")
modelo.descarregar()
