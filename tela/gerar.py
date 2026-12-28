"""Transforma um registro da equipe na loja animada: um arquivo HTML que abre sozinho no navegador.

python -m tela.gerar                    usa a prova mais recente, com a equipe completa
python -m tela.gerar registros/x.jsonl  usa os registros escolhidos
"""
import json
import sys
from pathlib import Path
from statistics import median

from loja.dados import REGRA, consultar_pedido, vale

RAIZ = Path(__file__).parent.parent
SAIDA = RAIZ / "loja-animada.html"
MOTIVO = {"defeito": "defeito", "arrependimento": "desistência", "atraso": "atraso", "produto_errado": "produto errado",
          "cobranca_duplicada": "cobrança duplicada"}
VEREDITO = {"aprovar": "Aprovou.", "devolver": "Devolveu.", "pessoa": "Passou para uma pessoa."}


def reais(v):
    return f"R$ {v:,.2f}".replace(",", "x").replace(".", ",").replace("x", ".")


def contar(agente, f, pedido):
    """O que o agente entregou, em uma frase."""
    if agente == "coordenador":
        numero = f"pedido {f['numero_pedido']}" if f["numero_pedido"] else "sem número de pedido"
        return f"Entendeu: {MOTIVO[f['motivo']]}, {numero}."
    if agente == "pedidos":
        return f["fatos_importantes"]
    if agente == "politicas":
        fora = [r for r in f["regras"] if pedido and not vale(REGRA[r], pedido)]
        return f"Separou {', '.join(f['regras'])}." + (f" O código descartou {', '.join(fora)} pelos números." if fora else "")
    if agente == "atendente":
        return f"Propôs {f['decisao'].replace('_', ' ')}" + (f" {reais(f['valor'])}" if f["valor"] else "") + f", pela regra {f['regra']}."
    if "veredito" in f:  # a primeira versão do supervisor
        return f"{VEREDITO[f['veredito']]} {f['analise']}"
    return f"Releu a mensagem: {f['problema']}"


def montar(linhas, notas):
    casos = {}
    for l in linhas:
        c = casos.setdefault(l["caso"], {"id": l["caso"], "mensagem": "", "passos": []})
        agente, passos = l["agente"], c["passos"]
        if agente == "coordenador":
            c["mensagem"] = l["entrada"].removeprefix("mensagem:\n").split("\n\nobservacao_do_supervisor")[0].split("\n\nSua entrega anterior")[0]
            if not l["erro"]:
                c["pedido"] = consultar_pedido(json.loads(l["saida"])["numero_pedido"])
        if agente == "final":
            passos.append({"agente": "final", "destino": l["destino"], "motivo": l["motivo"], "carta": l.get("carta")})
        elif l.get("devolveu"):
            if agente == "checagem":
                passos.append({"agente": agente, "devolveu": True, "texto": l["devolveu"]})
            else:  # o supervisor já apareceu na linha anterior
                passos[-1].update(devolveu=True, texto=l["devolveu"])
        else:
            if agente == "supervisor":  # só chega nele o que a checagem aprovou
                passos.append({"agente": "checagem", "texto": "Regra, decisão e valor combinam."})
            texto = f"Entrega recusada: {l['erro']}" if l["erro"] else contar(agente, json.loads(l["saida"]), c.get("pedido"))
            passos.append({"agente": agente, "segundos": l["segundos"], "texto": texto, "erro": bool(l["erro"])})
    for c in casos.values():
        c.pop("pedido", None)
        c["certa"] = notas.get(c["id"])
    return list(casos.values())


def resultado(versao):
    """A prova mais recente. Só a equipe dela aparece na página, para não misturar versões do programa."""
    pasta = max(p for p in (RAIZ / "resultados").glob("prova*") if p.is_dir())
    return json.loads(next(pasta.glob(f"*_{versao}_qwen3-4b.json")).read_text(encoding="utf-8"))


def prova():
    """A nota de cada versão, para a tabela da página."""
    linhas = []
    for versao, nome in (("sozinho", "Um agente só"), ("etapas", "Etapas fixas, sem supervisor"), ("equipe", "Equipe completa")):
        casos = resultado(versao)["casos"]
        erradas = sum(not c["decisao_certa"] and c["destino"] == "resposta" for c in casos)
        linhas.append([nome, f"{sum(c['decisao_certa'] for c in casos)} de {len(casos)}", str(erradas),
                       f"{median(c['segundos'] for c in casos):.1f} s".replace(".", ",")])
    return {"legenda": f"Segunda prova, com {len(casos)} casos novos e mais difíceis. O tempo é a mediana.", "linhas": linhas}


def principal(arquivos):
    if not arquivos:
        arquivos = [RAIZ / "registros" / f"{resultado('equipe')['rodada']}.jsonl"]
    casos = []
    for a in map(Path, arquivos):
        linhas = [json.loads(l) for l in a.read_text(encoding="utf-8").splitlines()]
        notas = {}
        for nota in (RAIZ / "resultados").rglob(a.stem.rsplit("_", 1)[0] + ".json"):
            dados = json.loads(nota.read_text(encoding="utf-8"))
            if dados["rodada"] == a.stem:
                notas = {c["id"]: c["decisao_certa"] for c in dados["casos"]}
        casos += [c for c in montar(linhas, notas) if c["passos"][-1]["agente"] == "final"]
    pagina = Path(__file__).with_name("modelo.html").read_text(encoding="utf-8")
    for marca, dados in (("/*CASOS*/[]", casos), ("/*PROVA*/{}", prova())):
        pagina = pagina.replace(marca, json.dumps(dados, ensure_ascii=False).replace("<", "\\u003c"))
    SAIDA.write_text(pagina, encoding="utf-8")
    print(f"{SAIDA.name}: {len(casos)} casos")


if __name__ == "__main__":
    principal(sys.argv[1:])
