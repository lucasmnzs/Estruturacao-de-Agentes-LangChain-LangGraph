"""Guarda cada passo em uma linha JSON. É o formato que o Elasticsearch vai receber depois."""
import json
from contextvars import ContextVar
from datetime import datetime
from pathlib import Path

PASTA = Path(__file__).parent.parent / "registros"
execucao = ContextVar("execucao", default="avulsa")


def anotar(caso, agente, **campos):
    PASTA.mkdir(exist_ok=True)
    linha = {"quando": datetime.now().isoformat(timespec="seconds"), "execucao": execucao.get(), "caso": caso, "agente": agente, **campos}
    with open(PASTA / f"{execucao.get()}.jsonl", "a", encoding="utf-8") as f:
        f.write(json.dumps(linha, ensure_ascii=False) + "\n")
