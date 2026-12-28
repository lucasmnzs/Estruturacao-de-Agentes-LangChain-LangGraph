"""Leva as regras, os pedidos, as instruções e as cartas do Python para a versão da nuvem, sem copiar nada à mão.

    python -m nuvem.exportar    recria nuvem/dados.js
"""
import json
from pathlib import Path

from equipe import fichas, grafo
from loja import cartas, dados
from tela import ao_vivo, gerar, jogo

SAIDA = Path(__file__).with_name("dados.js")
FICHAS = {"coordenador": fichas.Triagem, "pedidos": fichas.Fatos, "politicas": fichas.Regras, "atendente": fichas.Proposta,
          "supervisor": fichas.Parecer, "desempate": fichas.Desempate}


def texto():
    motivos = list(grafo.SIGNIFICADO)
    numeros = list(dados._PEDIDOS)
    partes = {
        "LIMITE": dados.LIMITE, "MAX_DEVOLUCOES": grafo.MAX_DEVOLUCOES, "SEM_CONFERENCIA": grafo.SEM_CONFERENCIA,
        "REGRAS": dados.REGRAS,
        "INSTRUCOES": {a: grafo.INSTRUCOES[a] for a in FICHAS},
        "FICHAS": {a: f.model_json_schema() for a, f in FICHAS.items()},
        "SIGNIFICADO": grafo.SIGNIFICADO, "CAUSA": grafo.CAUSA, "NOME": grafo.NOME, "DA_LOJA": grafo.DA_LOJA,
        "NA_TELA": {"motivo": gerar.MOTIVO, "decisao": gerar.DECISAO},
        # a busca por palavras só recebe o motivo, que tem dez valores: aqui vai o resultado pronto de cada um
        "BUSCA": {m: [r["id"] for r in dados.buscar_regras(m) if dados.motivos_de(r["id"])] for m in motivos},
        "CARTAS": {f"{r} {d}": t for (r, d), t in cartas._CARTAS.items()}, "PEDIR": cartas.PEDIR, "PARA_PESSOA": cartas.PARA_PESSOA,
        # o texto de cada pedido vai pronto, porque o Python escreve 100.0 e o JavaScript escreve 100
        "PEDIDOS": {n: json.dumps(dados.consultar_pedido(n), ensure_ascii=False) for n in numeros},
        "ESCOLHAS": [{**ao_vivo.descrever(n), "ficha": jogo.ficha(n)} for n in sorted([*ao_vivo.PEDIDOS, 1327])],
    }
    linhas = [f"export const {nome} = {json.dumps(valor, ensure_ascii=False)};" for nome, valor in partes.items()]
    return "// Feito por nuvem/exportar.py. Não edite aqui: mude o Python e rode de novo.\n" + "\n".join(linhas) + "\n"


if __name__ == "__main__":
    SAIDA.write_text(texto(), encoding="utf-8", newline="\n")
    print(f"{SAIDA.name}: {SAIDA.stat().st_size // 1024} KB")
