"""Envia ao Elasticsearch as regras, os passos dos agentes e as notas dos casos.

python -m elastico.enviar    recria os três índices com o que está em registros/ e resultados/
"""
import json
import re
import urllib.request
from pathlib import Path

from loja.dados import REGRAS

ENDERECO = "http://127.0.0.1:9200"
RAIZ = Path(__file__).parent.parent
RODADA = re.compile(r"(teste10|dificeis12|prova60|segunda60|novas42|terceira135|quarta135)_(sozinho|etapas|equipe)_(.+?)_(\d{8}-\d{6})$")
CHAVE, TEXTO, NUMERO, SIM_NAO, DATA = {"type": "keyword"}, {"type": "text", "analyzer": "portuguese"}, {"type": "float"}, {"type": "boolean"}, {"type": "date"}
INDICES = {
    "loja-regras": {"id": CHAVE, "motivo": TEXTO, "texto": TEXTO},
    "loja-passos": {"quando": DATA, "execucao": CHAVE, "rodada": CHAVE, "casos": CHAVE, "versao": CHAVE, "modelo": CHAVE, "caso": CHAVE, "agente": CHAVE,
                    "tentativa": NUMERO, "segundos": NUMERO, "lidos": NUMERO, "escritos": NUMERO, "recusada": SIM_NAO, "erro": TEXTO,
                    "devolveu": TEXTO, "devolucao": SIM_NAO, "destino": CHAVE, "motivo": TEXTO, "entrada": TEXTO, "saida": TEXTO, "carta": TEXTO},
    "loja-casos": {"quando": DATA, "execucao": CHAVE, "rodada": CHAVE, "casos": CHAVE, "versao": CHAVE, "modelo": CHAVE, "caso": CHAVE, "resultado": CHAVE,
                   "decisao": CHAVE, "regra": CHAVE, "valor": NUMERO, "destino": CHAVE, "encaminhar": TEXTO, "devolucoes": NUMERO, "segundos": NUMERO, "carta": TEXTO},
}


def chamar(metodo, caminho, corpo=None, tipo="application/json"):
    dados = corpo.encode() if isinstance(corpo, str) else json.dumps(corpo).encode() if corpo is not None else None
    pedido = urllib.request.Request(ENDERECO + caminho, dados, {"Content-Type": tipo}, method=metodo)
    return json.load(urllib.request.urlopen(pedido, timeout=60))


def da_rodada(nome):
    casos, versao, modelo, hora = RODADA.match(nome).groups()
    return {"execucao": nome, "casos": {"teste10": "simples", "dificeis12": "difíceis", "prova60": "prova final", "segunda60": "segunda prova", "novas42": "regras novas", "terceira135": "terceira prova", "quarta135": "quarta prova"}[casos], "versao": versao, "modelo": modelo,
            "quando": f"{hora[:4]}-{hora[4:6]}-{hora[6:8]}T{hora[9:11]}:{hora[11:13]}:{hora[13:]}-03:00"}


def passos():
    rodada = {c["execucao"]: c["rodada"] for c in casos()}
    for arquivo in sorted((RAIZ / "registros").glob("*.jsonl")):
        if not RODADA.match(arquivo.stem):
            continue  # os testes do supervisor não são atendimento
        for linha in arquivo.read_text(encoding="utf-8").splitlines():
            l = json.loads(linha)
            yield {**da_rodada(arquivo.stem), "rodada": rodada.get(arquivo.stem, "avulsa"), **l, "quando": l["quando"] + "-03:00", "recusada": bool(l.get("erro")), "devolucao": bool(l.get("devolveu"))}


def casos():
    for arquivo in sorted((RAIZ / "resultados").rglob("*.json")):
        if "sem-supervisor" in arquivo.name:
            continue  # é a mesma rodada da equipe, contada de outro jeito
        r = json.loads(arquivo.read_text(encoding="utf-8"))
        rodada = "atual" if arquivo.parent.name == "resultados" else arquivo.parent.name
        for c in r["casos"]:
            p = c["proposta"] or {}
            resultado = "certa" if c["decisao_certa"] else "errada, foi para uma pessoa" if c["destino"] == "pessoa" else "errada, sairia ao cliente"
            yield {**da_rodada(r["rodada"]), "rodada": rodada, "caso": c["id"], "resultado": resultado, "decisao": p.get("decisao"), "regra": p.get("regra"),
                   "valor": p.get("valor"), "destino": c["destino"], "encaminhar": c["encaminhar"], "devolucoes": c["devolucoes"] or 0,
                   "segundos": c["segundos"], "carta": c.get("carta") or p.get("resposta")}


def principal():
    for indice, campos in INDICES.items():
        documentos = [{k: r[k] for k in campos} for r in REGRAS] if indice == "loja-regras" else list(passos() if indice == "loja-passos" else casos())
        chamar("DELETE", f"/{indice}?ignore_unavailable=true")
        chamar("PUT", f"/{indice}", {"settings": {"number_of_shards": 1, "number_of_replicas": 0}, "mappings": {"dynamic": False, "properties": campos}})
        linhas = "".join(json.dumps({"index": {}}) + "\n" + json.dumps(d, ensure_ascii=False) + "\n" for d in documentos)
        r = chamar("POST", f"/{indice}/_bulk?refresh=true", linhas, "application/x-ndjson")
        erros = [i["index"]["error"] for i in r["items"] if "error" in i["index"]]
        assert not erros, erros[:3]
        print(f"{indice}: {len(documentos)} documentos, {chamar('GET', f'/{indice}/_count')['count']} no Elasticsearch")


if __name__ == "__main__":
    principal()
