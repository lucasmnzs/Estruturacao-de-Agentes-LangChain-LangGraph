"""Cria (ou refaz) o painel dos gestores no Kibana.

python -m elastico.painel
"""
import json
import urllib.error
import urllib.request

KIBANA = "http://127.0.0.1:5601"
ID = "painel-da-loja"
CASOS = 'FROM loja-casos | WHERE rodada == "prova2" AND versao == "equipe"'
PASSOS = 'FROM loja-passos | WHERE rodada == "prova2" AND versao == "equipe"'
VERSAO = '| EVAL versao = CASE(versao == "sozinho", "1. Um agente só", versao == "etapas", "2. Etapas fixas", "3. Equipe completa")'


def fonte(consulta):
    return {"type": "esql", "query": consulta}


def numero(x, titulo, consulta):
    return {"type": "vis", "grid": {"x": x, "y": 4, "w": 12, "h": 6}, "config": {
        "type": "metric", "title": titulo, "data_source": fonte(consulta), "metrics": [{"type": "primary", "column": "n", "label": " "}]}}


def barras(x, y, l, titulo, consulta, eixo, valor, cor=None, tipo="bar_horizontal"):
    camada = {"type": tipo, "data_source": fonte(consulta), "x": {"column": eixo}, "y": [{"column": valor}]}
    if cor:
        camada["breakdown_by"] = {"column": cor}
    return {"type": "vis", "grid": {"x": x, "y": y, "w": l, "h": 12}, "config": {
        "type": "xy", "title": titulo, "layers": [camada], "legend": {"visibility": "visible" if cor else "hidden", "position": "bottom"}}}


def tabela(y, titulo, consulta, colunas):
    return {"type": "vis", "grid": {"x": 0, "y": y, "w": 48, "h": 12}, "config": {
        "type": "data_table", "title": titulo, "data_source": fonte(consulta), "metrics": [{"column": c} for c in colunas]}}


PAINEIS = [
    {"type": "markdown", "grid": {"x": 0, "y": 0, "w": 48, "h": 4}, "config": {"content":
        "**Equipe completa na segunda prova, com o qwen3:4b.** São 60 casos fictícios e novos, mais difíceis que os da primeira prova."}},
    numero(0, "Decisões certas, de 60", CASOS + ' | STATS n = COUNT(*) WHERE resultado == "certa"'),
    numero(12, "Decisões erradas que sairiam ao cliente", CASOS + ' | STATS n = COUNT(*) WHERE resultado == "errada, sairia ao cliente"'),
    numero(24, "Casos enviados a uma pessoa", CASOS + ' | STATS n = COUNT(*) WHERE destino == "pessoa"'),
    numero(36, "Segundos por caso (mediana)", CASOS + " | STATS n = ROUND(MEDIAN(segundos), 1)"),
    barras(0, 10, 24, "Resultado por versão, segunda prova",
           f'FROM loja-casos | WHERE rodada == "prova2" {VERSAO} | STATS casos = COUNT(*) BY versao, resultado | SORT versao', "versao", "casos", "resultado", "bar_stacked"),
    barras(24, 10, 24, "Decisões certas da equipe, nos mesmos 22 casos",
           'FROM loja-casos | WHERE versao == "equipe" AND modelo == "qwen3-4b" AND rodada IN ("rodada3", "rodada4", "rodada5") '
           '| EVAL etapa = CASE(rodada == "rodada3", "1. Antes dos ajustes", rodada == "rodada4", "2. Código compara números", "3. Cartas fixas") '
           '| STATS certas = COUNT(*) WHERE resultado == "certa" BY etapa | SORT etapa', "etapa", "certas", None, "bar"),
    barras(0, 22, 24, "Segundos por entrega de cada agente (mediana)",
           PASSOS + " AND segundos IS NOT NULL | STATS segundos = ROUND(MEDIAN(segundos), 1) BY agente | SORT segundos DESC", "agente", "segundos"),
    barras(24, 22, 24, "Quem devolveu casos, segunda prova", PASSOS + " AND devolucao == true | STATS devolucoes = COUNT(*) BY agente", "agente", "devolucoes"),
    tabela(34, "Casos devolvidos: quem devolveu e por quê",
           PASSOS + " AND devolucao == true | KEEP quando, caso, agente, devolveu | SORT quando", ["caso", "agente", "devolveu"]),
]


def chamar(metodo, caminho, corpo=None):
    pedido = urllib.request.Request(KIBANA + caminho, json.dumps(corpo).encode() if corpo else None, method=metodo,
                                    headers={"kbn-xsrf": "loja", "Content-Type": "application/json", "elastic-api-version": "2023-10-31"})
    try:
        return json.loads(urllib.request.urlopen(pedido, timeout=60).read() or "{}")
    except urllib.error.HTTPError as e:
        raise SystemExit(f"O Kibana recusou ({e.code}): {e.read().decode()[:3000]}")


if __name__ == "__main__":
    chamar("PUT", f"/api/dashboards/{ID}", {"title": "Painel da loja: a equipe de agentes", "panels": PAINEIS})
    print(f"Painel pronto: {KIBANA}/app/dashboards#/view/{ID}")
