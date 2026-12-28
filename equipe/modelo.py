"""O único arquivo que conhece o Ollama. Para trocar de modelo, use --modelo no rodar.py."""
import json
import os
import time
import urllib.request

os.environ["LANGSMITH_TRACING"] = "false"  # nada sai do computador

from langchain_ollama import ChatOllama
from pydantic import ValidationError

from equipe.registro import anotar

ENDERECO = "http://127.0.0.1:11434"
PADRAO = "qwen3:4b"
TENTATIVAS = 2


class FalhaAgente(Exception):
    pass


class Modelo:
    def __init__(self, nome=PADRAO, limite_segundos=120):
        self.nome = nome
        self.ia = ChatOllama(model=nome, base_url=ENDERECO, temperature=0, seed=1, num_ctx=4096, num_predict=900,
                             reasoning=False,  # pensando em voz alta, o qwen3:4b gasta tudo e não entrega a ficha
                             client_kwargs={"timeout": limite_segundos})

    def gerar(self, instrucao, dados, ficha):
        """Devolve o texto escrito e as contagens de tokens."""
        r = self.ia.invoke([("system", instrucao), ("human", dados)], format=ficha.model_json_schema())
        uso = r.usage_metadata or {}
        return r.content, uso.get("input_tokens", 0), uso.get("output_tokens", 0)

    def descarregar(self, nome=None):
        """O Ollama vai enchendo a memória. Descarregar devolve."""
        corpo = json.dumps({"model": nome or self.nome, "keep_alive": 0}).encode()
        urllib.request.urlopen(urllib.request.Request(ENDERECO + "/api/generate", corpo), timeout=60).read()

    def ficar_sozinho(self):
        """Só um qwen3 por vez na placa: tira da memória os outros, sem apagar do disco."""
        for m in json.load(urllib.request.urlopen(ENDERECO + "/api/ps", timeout=30))["models"]:
            if m["name"].startswith("qwen3") and m["name"] != self.nome:
                self.descarregar(m["name"])


def pedir(modelo, agente, instrucao, dados, ficha, caso, conferir=None):
    """Pede uma ficha ao agente. Se falhar ou vier errada, tenta mais uma vez e depois desiste, sem esconder."""
    erro = None
    for tentativa in range(1, TENTATIVAS + 1):
        texto = dados if erro is None else f"{dados}\n\nSua entrega anterior foi recusada: {erro}\nCorrija."
        inicio, saida, lidos, escritos = time.perf_counter(), "", 0, 0
        try:
            saida, lidos, escritos = modelo.gerar(instrucao, texto, ficha)
            entrega = ficha.model_validate_json(saida)
            erro = conferir(entrega) if conferir else None
        except ValidationError as e:
            erro = "fora do formato: " + "; ".join(f"{x['loc']}: {x['msg']}" for x in e.errors()[:3])
        except Exception as e:  # tempo esgotado, Ollama fechado etc.
            erro = f"{type(e).__name__}: {e}"
        anotar(caso, agente, tentativa=tentativa, segundos=round(time.perf_counter() - inicio, 1), entrada=texto,
               saida=saida, lidos=lidos, escritos=escritos, erro=erro)
        if erro is None:
            return entrega
    raise FalhaAgente(f"{agente} falhou {TENTATIVAS} vezes. Último erro: {erro}")
