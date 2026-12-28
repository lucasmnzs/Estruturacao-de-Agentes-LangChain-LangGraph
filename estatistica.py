"""Testes estatísticos das quatro provas, com as notas já gravadas. Não usa IA nem biblioteca extra.

python estatistica.py    recria as tabelas de analise-estatistica.md, as sete figuras e dados-da-prova.csv, que alimenta o notebook
"""
import csv
import json
import random
from html import escape
from math import erfc, exp, log, sqrt
from pathlib import Path
from statistics import NormalDist, mean, median, quantiles, stdev

from comparar import intervalo, mcnemar

VERSOES = {"sozinho": "Um agente só", "etapas": "Etapas fixas", "equipe": "Equipe completa"}
PARES = [("sozinho", "etapas"), ("etapas", "equipe"), ("sozinho", "equipe")]
FINAIS = ["reembolsar", "trocar", "negar", "pedir_informacao", "pessoa"]
NOME = {"reembolsar": "Reembolsar", "trocar": "Trocar", "negar": "Negar", "pedir_informacao": "Pedir informação", "pessoa": "Uma pessoa"}
SORTEIOS = 10_000


def ler(pasta):
    return {v: json.loads(next(Path("resultados", pasta).glob(f"*_{v}_qwen3-4b.json")).read_text(encoding="utf-8"))["casos"] for v in VERSOES}


def errou_ao_cliente(c):
    return not c["decisao_certa"] and c["destino"] == "resposta"


def cochran(colunas):
    """Teste Q de Cochran: as três versões acertam igual? Com três versões, o qui-quadrado tem 2 graus e p = e^(-Q/2)."""
    k, somas, linhas = len(colunas), [sum(c) for c in colunas], [sum(l) for l in zip(*colunas)]
    q = (k - 1) * (k * sum(s * s for s in somas) - sum(somas) ** 2) / (k * sum(linhas) - sum(l * l for l in linhas))
    return q, exp(-q / 2)


def bonferroni(ps):
    """Três comparações dão três chances de achar diferença por acaso. Multiplicar o p por três compensa isso."""
    return [min(1, p * len(ps)) for p in ps]


def postos(valores):
    """A posição de cada valor na fila, do menor para o maior. Empatados dividem a posição."""
    return [sum(v < x for v in valores) + (sum(v == x for v in valores) + 1) / 2 for x in valores]


def normalidade(valores):
    """Anderson-Darling: os valores seguem a curva normal? O p usa a aproximação de D'Agostino e Stephens (1986)."""
    n, curva = len(valores), NormalDist(mean(valores), stdev(valores))
    f = [min(max(curva.cdf(v), 1e-15), 1 - 1e-15) for v in sorted(valores)]
    a = -n - sum((2 * i + 1) * (log(f[i]) + log(1 - f[n - 1 - i])) for i in range(n)) / n
    a *= 1 + .75 / n + 2.25 / n**2
    if a >= .6:
        return a, exp(1.2937 - 5.709 * a + .0186 * a * a)
    if a > .34:
        return a, exp(.9177 - 4.279 * a - 1.38 * a * a)
    return a, 1 - exp(-8.318 + 42.796 * a - 59.938 * a * a) if a > .2 else 1 - exp(-13.436 + 101.14 * a - 223.73 * a * a)


def friedman(colunas):
    """Teste de Friedman, com correção de empates: as três versões demoram igual? Como no Cochran, são 2 graus e p = e^(-x/2)."""
    k, n, filas = len(colunas), len(colunas[0]), [postos(l) for l in zip(*colunas)]
    somas = [sum(c) for c in zip(*filas)]
    x = (k - 1) * sum((s - n * (k + 1) / 2) ** 2 for s in somas) / (sum(p * p for f in filas for p in f) - n * k * (k + 1) ** 2 / 4)
    return x, exp(-x / 2), somas


def wilcoxon(diferencas):
    """Wilcoxon pareado, pela aproximação normal com correção de empates. Diferença zero sai da conta."""
    d = [round(x, 6) for x in diferencas if abs(x) > 1e-9]
    n, fila = len(d), postos([abs(x) for x in d])
    menor = min(sum(p for p, x in zip(fila, d) if x > 0), sum(p for p, x in zip(fila, d) if x < 0))
    z = (n * (n + 1) / 4 - menor) / sqrt(sum(p * p for p in fila) / 4)
    return menor, z, erfc(z / sqrt(2))


def newcombe(certas_a, certas_b, juntas, n):
    """Intervalo de 95% da diferença entre duas versões nos mesmos casos (Newcombe, 1998, método 10)."""
    pa, pb = certas_a / n, certas_b / n
    (la, ua), (lb, ub) = intervalo(certas_a, n), intervalo(certas_b, n)
    base = sqrt(certas_a * (n - certas_a) * certas_b * (n - certas_b))
    phi = (n * juntas - certas_a * certas_b) / base if base else 0
    lado = lambda x, y: sqrt(max(0, x * x - 2 * phi * x * y + y * y))
    return pb - pa - lado(pb - lb, ua - pa), pb - pa + lado(ub - pb, pa - la)


def faixa(casos, medida):
    """Intervalo de 95% por reamostragem: sorteia os casos de novo, com repetição, sempre os mesmos nas duas versões."""
    sorte, n = random.Random(1), len(casos)
    v = sorted(medida([casos[sorte.randrange(n)] for _ in range(n)]) for _ in range(SORTEIOS))
    return v[int(SORTEIOS * .025)], v[int(SORTEIOS * .975) - 1]


def comparar(r, a, b):
    """O que se ganha e o que se paga ao trocar a versão a pela b, caso a caso."""
    casos = [(y["decisao_certa"] - x["decisao_certa"], errou_ao_cliente(x) - errou_ao_cliente(y), y["segundos"] - x["segundos"]) for x, y in zip(r[a], r[b], strict=True)]
    assert [x["id"] for x in r[a]] == [y["id"] for y in r[b]]
    preco = lambda i: lambda cs: sum(c[2] for c in cs) / g if (g := sum(c[i] for c in cs)) > 0 else float("inf")
    ganhou, perdeu = sum(c[0] > 0 for c in casos), sum(c[0] < 0 for c in casos)
    evitou, criou = sum(c[1] > 0 for c in casos), sum(c[1] < 0 for c in casos)
    return {"ganhou": ganhou, "perdeu": perdeu, "p": mcnemar(ganhou, perdeu), "ganho": mean(c[0] for c in casos), "faixa_ganho": newcombe(sum(c["decisao_certa"] for c in r[a]), sum(c["decisao_certa"] for c in r[b]), sum(x["decisao_certa"] and y["decisao_certa"] for x, y in zip(r[a], r[b])), len(casos)),
            "evitou": evitou, "criou": criou, "p_cliente": mcnemar(evitou, criou),
            "tempo": mean(c[2] for c in casos), "faixa_tempo": faixa(casos, lambda cs: mean(c[2] for c in cs)), "mais_lenta": sum(c[2] > 0 for c in casos), "wilcoxon": wilcoxon([c[2] for c in casos]),
            "preco": preco(0)(casos), "faixa_preco": faixa(casos, preco(0)), "preco_erro": preco(1)(casos), "faixa_preco_erro": faixa(casos, preco(1))}


def casos_necessarios(b, c, n, confianca=.05, poder=.8):
    """Quantos casos o McNemar pediria para confirmar um ganho deste tamanho (Connor, 1987)."""
    discordam, ganho, z = (b + c) / n, abs(b - c) / n, NormalDist().inv_cdf
    return ((z(1 - confianca / 2) * sqrt(discordam) + z(poder) * sqrt(discordam - ganho**2)) / ganho) ** 2


def texto_supervisor(pasta):
    """A comparação principal da quarta prova: a mesma equipe, com o supervisor e sem ele (ver separar_supervisor.py)."""
    com = ler(pasta)["equipe"]
    r = {"sem": json.loads(next(Path("resultados", pasta).glob("*_sem-supervisor_*.json")).read_text(encoding="utf-8"))["casos"], "com": com}
    c, n = comparar(r, "sem", "com"), len(com)
    x, y = c["faixa_ganho"]
    erros = [sum(map(errou_ao_cliente, r[v])) for v in r]
    a, b = newcombe(erros[1], erros[0], sum(errou_ao_cliente(i) and errou_ao_cliente(j) for i, j in zip(r["sem"], com)), n)
    t = ["### A equipe com e sem o supervisor\n", "| Mesma equipe | Certas | Erros ao cliente | Errou, mas foi para uma pessoa | Tempo médio |", "|---|---|---|---|---|"]
    for nome, v in (("Sem supervisor", "sem"), ("Com supervisor", "com")):
        certas = sum(k["decisao_certa"] for k in r[v])
        t.append(f"| {nome} | {certas} de {n} | {sum(map(errou_ao_cliente, r[v]))} | {n - certas - sum(map(errou_ao_cliente, r[v]))} | {num(mean(k['segundos'] for k in r[v]))} s |")
    t += ["", "| O que o supervisor mudou | A favor / contra | Diferença em pontos (95%) | p | Casos para confirmar, com 80% de chance |", "|---|---|---|---|---|"]
    for nome, m, q, (lo, hi), pv in (("Erros ao cliente evitados", c["evitou"], c["criou"], (a, b), c["p_cliente"]), ("Acertos", c["ganhou"], c["perdeu"], (x, y), c["p"])):
        t.append(f"| {nome} | {m} / {q} | {num(100 * (m - q) / n)} ({num(100 * lo)} a {num(100 * hi)}) | {pval(pv)} | {f'{casos_necessarios(m, q, n):.0f}' if m != q else 'não há diferença'} |")
    return "\n".join(t) + "\n"


def aceitabilidade(r, valores, previa=.5):
    """Para cada valor de um acerto, em segundos, a probabilidade de cada versão ser a melhor: valor x acertos - tempo.

    Bootstrap bayesiano: cada caso ganha um peso sorteado. O bootstrap comum nunca veria um resultado que não
    ocorreu nos casos da prova. Por isso entram também os 8 padrões possíveis de certo e errado, com peso pequeno e o tempo médio."""
    sorte = random.Random(1)
    casos = [([c["decisao_certa"] for c in l], [c["segundos"] for c in l], 1) for l in zip(*r.values())]
    medio = [mean(c["segundos"] for c in r[v]) for v in VERSOES]
    casos += [([bool(i >> k & 1) for k in range(3)], medio, previa) for i in range(8)]
    vezes = [[0] * 3 for _ in valores]
    for _ in range(SORTEIOS):
        pesos = [sorte.gammavariate(c[2], 1) for c in casos]
        total = sum(pesos)
        acerto = [sum(p for p, c in zip(pesos, casos) if c[0][k]) / total for k in range(3)]
        tempo = [sum(p * c[1][k] for p, c in zip(pesos, casos)) / total for k in range(3)]
        for i, valor in enumerate(valores):
            saldo = [valor * a - t for a, t in zip(acerto, tempo)]
            vezes[i][saldo.index(max(saldo))] += 1
    return [[v / SORTEIOS for v in linha] for linha in vezes]


def sortear_ganho(r, jeito, previa=0):
    """10 mil ganhos de acerto da equipe sobre as etapas, em pontos, pelo bootstrap "comum" (sorteia casos) ou "bayesiano" (sorteia pesos)."""
    sorte = random.Random(1)
    ganhos = [e["decisao_certa"] - p["decisao_certa"] for p, e in zip(r["etapas"], r["equipe"])]
    if jeito == "comum":
        return [100 * mean(sorte.choices(ganhos, k=len(ganhos))) for _ in range(SORTEIOS)]
    # Dos 8 padrões da priori, em 2 a equipe ganha das etapas, em 2 perde e em 4 empata.
    casos = [(g, 1) for g in ganhos] + ([(g, previa) for g in (1, 1, -1, -1, 0, 0, 0, 0)] if previa else [])
    saida = []
    for _ in range(SORTEIOS):
        pesos = [sorte.gammavariate(forma, 1) for _, forma in casos]
        saida.append(100 * sum(p * g for p, (g, _) in zip(pesos, casos)) / sum(pesos))
    return saida


def fim(proposta, destino):
    return "pessoa" if destino == "pessoa" else proposta["decisao"]


def matriz(casos):
    m = {a: dict.fromkeys(FINAIS, 0) for a in FINAIS}
    for c in casos:
        m[fim(c["certa"], c["certa"]["destino"])][fim(c["proposta"], c["destino"])] += 1
    return m


def num(v, casas=1):
    return "sem limite" if v == float("inf") else f"{round(v, casas) + 0:.{casas}f}".replace(".", ",")  # o + 0 evita "-0,0"


def pval(p):
    return "< 0,001" if p < .001 else num(p, 3)


def texto(pasta, titulo):
    r = ler(pasta)
    n = len(r["equipe"])
    q, pq = cochran([[c["decisao_certa"] for c in r[v]] for v in VERSOES])
    qe, pe = cochran([[errou_ao_cliente(c) for c in r[v]] for v in VERSOES])
    tempos = {v: [c["segundos"] for c in r[v]] for v in VERSOES}
    qui, pf, somas = friedman(list(tempos.values()))
    t = [f"## {titulo}\n", "### Acertos de cada versão\n",
         "| Versão | Decisão certa | Intervalo de 95% | Respondeu sem ajuda | Dessas respostas, estavam certas | Tempo médio | Tempo mediano |", "|---|---|---|---|---|---|---|"]
    for v, nome in VERSOES.items():
        certas, (a, b) = sum(c["decisao_certa"] for c in r[v]), intervalo(sum(c["decisao_certa"] for c in r[v]), n)
        enviou = [c for c in r[v] if c["destino"] == "resposta"]
        boas = sum(c["decisao_certa"] for c in enviou)
        t.append(f"| {nome} | {certas} de {n} ({certas / n:.0%}) | {a:.0%} a {b:.0%} | {len(enviou)} de {n} | {boas} de {len(enviou)} ({boas / len(enviou):.0%}) | "
                 f"{num(mean(c['segundos'] for c in r[v]))} s | {num(median(c['segundos'] for c in r[v]))} s |")
    t += ["", f"**As três são diferentes?** Teste Q de Cochran: Q = {num(q)}, p {'' if pq < .001 else '= '}{pval(pq)}. Só nos erros ao cliente: Q = {num(qe)}, p {'' if pe < .001 else '= '}{pval(pe)}.\n", "### Ganho de uma versão para outra\n",
          "| Troca | Acertou a mais / a menos | Ganho em pontos percentuais (95%) | p do acerto | p corrigido | Erros ao cliente evitados / criados | p dos erros | p corrigido |", "|---|---|---|---|---|---|---|---|"]
    cs = [comparar(r, a, b) for a, b in PARES]
    for (a, b), c, h, hc in zip(PARES, cs, bonferroni([c["p"] for c in cs]), bonferroni([c["p_cliente"] for c in cs])):
        x, y = c["faixa_ganho"]
        t.append(f"| {VERSOES[a]} → {VERSOES[b]} | {c['ganhou']} / {c['perdeu']} | {num(c['ganho'] * 100)} ({num(x * 100)} a {num(y * 100)}) | {pval(c['p'])} | {pval(h)} | {c['evitou']} / {c['criou']} | {pval(c['p_cliente'])} | {pval(hc)} |")
    t += ["", "### O tempo é diferente?\n", "| Versão | Anderson-Darling | p da normalidade | Posição média (1 é a mais rápida) |", "|---|---|---|---|"]
    for v, s in zip(VERSOES, somas):
        t.append(f"| {VERSOES[v]} | {num(normalidade(tempos[v])[0], 2)} | {pval(normalidade(tempos[v])[1])} | {num(s / n, 2)} |")
    t += ["", f"Teste de Friedman: χ² = {num(qui)}, p {'' if pf < .001 else '= '}{pval(pf)}.\n", "| Troca | Wilcoxon: menor soma | z | p | p corrigido |", "|---|---|---|---|---|"]
    for (a, b), c, pw in zip(PARES, cs, bonferroni([c["wilcoxon"][2] for c in cs])):
        w, z, p = c["wilcoxon"]
        t.append(f"| {VERSOES[a]} → {VERSOES[b]} | {num(w)} | {num(z, 2)} | {pval(p)} | {pval(pw)} |")
    t += ["", "### O tempo a mais compensa?\n", "| Troca | Tempo a mais por caso (95%) | Foi mais lenta em | Segundos a mais por acerto extra (95%) | Segundos a mais por erro evitado (95%) |", "|---|---|---|---|---|"]
    for (a, b), c in zip(PARES, cs):
        def preco(k, p):
            if c[k] == float("inf"):
                return "não houve ganho"
            return f"{num(c[k], 0)} s " + (f"({num(c['faixa_' + k][0], 0)} a {num(c['faixa_' + k][1], 0)})" if p < .05 else "(ganho ainda incerto)")
        t.append(f"| {VERSOES[a]} → {VERSOES[b]} | {num(c['tempo'])} s ({num(c['faixa_tempo'][0])} a {num(c['faixa_tempo'][1])}) | {c['mais_lenta']} de {n} | {preco('preco', c['p'])} | {preco('preco_erro', c['p_cliente'])} |")
    return "\n".join(t) + "\n"


# As figuras: SVG puro. Nas matrizes, a cor diz o tipo de resultado, e o tom, a quantidade.
CORES = {"certo": ["#cde2fb", "#9ec5f4", "#6da7ec", "#3987e5", "#1c5cab", "#0d366b"],
         "I": ["#f9c9c7", "#f29d9a", "#e66d6a", "#d63a38", "#ad2624", "#7f1817"],
         "II": ["#fde3b5", "#fbcb78", "#f5b03c", "#e8960c", "#b87206", "#875303"],
         "parou": ["#e6e5e0", "#d0cec7", "#b5b3ab", "#98968e", "#75736c", "#55534d"]}


def tom(rampa, parte):
    """A cor no ponto da rampa, de 0 (clara) a 1 (escura), sem degraus: quantidades diferentes nunca têm a mesma cor."""
    i = min(int(parte * (len(rampa) - 1)), len(rampa) - 2)
    resto = parte * (len(rampa) - 1) - i
    return "#" + "".join(f"{round(int(rampa[i][k:k + 2], 16) * (1 - resto) + int(rampa[i + 1][k:k + 2], 16) * resto):02x}" for k in (1, 3, 5))


ESTILO = '<style>text{font-family:system-ui,"Segoe UI",sans-serif;fill:#0b0b0b;font-size:17px}.s{fill:#52514e}.t{font-size:19px;font-weight:600}.f{text-anchor:end}.m{text-anchor:middle}.p{font-size:12px;font-weight:600}</style>'


def svg(l, a, titulo, corpo):
    return f'<svg xmlns="http://www.w3.org/2000/svg" width="{l}" height="{a}" viewBox="0 0 {l} {a}" role="img" aria-label="{escape(titulo)}">{ESTILO}<rect width="{l}" height="{a}" rx="8" fill="#fcfcfb"/>{"".join(corpo)}</svg>\n'


def figura_resultados(r):
    n = len(r["equipe"])
    paineis = [("Decisões certas", lambda c: 100 * mean(x["decisao_certa"] for x in c), 100, lambda v: f"{v:.0f}%"),
               ("Erros ao cliente", lambda c: sum(map(errou_ao_cliente, c)), n, lambda v: f"{v} de {n}"),
               ("Tempo mediano por caso", lambda c: median(x["segundos"] for x in c), max(30, 1.3 * median(x["segundos"] for x in r["equipe"])), lambda v: num(v) + " s")]
    s = []
    for i, nome in enumerate(VERSOES.values()):
        s.append(f'<text class="f" x="150" y="{82 + i * 48}">{nome}</text>')
    for p, (titulo, medida, teto, escreve) in enumerate(paineis):
        x = 166 + p * 278
        s.append(f'<text class="t" x="{x}" y="34">{titulo}</text><path d="M{x} 54V198" stroke="#c3c2b7"/>')
        for i, v in enumerate(VERSOES):
            valor, y = medida(r[v]), 62 + i * 48
            w = 165 * valor / teto
            s.append(f'<path d="M{x} {y}h{max(w - 4, 0):.1f}q4 0 4 4v20q0 4 -4 4H{x}z" fill="#2a78d6"/>')
            fim_x = x + w
            if p == 0:
                a, b = (x + 165 * k for k in intervalo(sum(c["decisao_certa"] for c in r[v]), n))
                s.append(f'<path d="M{a:.1f} {y + 14}H{b:.1f}M{a:.1f} {y + 7}v14M{b:.1f} {y + 7}v14" stroke="#0b0b0b" stroke-width="1.5"/>')
                fim_x = b
            s.append(f'<text x="{fim_x + 8:.1f}" y="{y + 20}">{escreve(valor)}</text>')
    s.append(f'<text class="s" x="166" y="232">Quarta prova, {n} casos. A linha preta é o intervalo de 95%.</text>')
    return svg(1000, 254, "Acertos, erros ao cliente e tempo das três versões na quarta prova", s)


def tipo(devia, fez):
    """Que erro foi. H0: o cliente não tem direito ao que recebeu. Reembolso vale mais que troca, que vale mais que o resto."""
    peso = {"reembolsar": 2, "trocar": 1}
    if devia == fez:
        return "certo"
    if fez == "pessoa":
        return "parou"  # ninguém errou com o cliente: o caso só foi para uma pessoa sem precisar
    return "I" if peso.get(fez, 0) > peso.get(devia, 0) else "II"


def figura_matrizes(r):
    s, lado, topo, x0 = [], 50, 172, 156
    base = topo + 5 * lado
    # Uma escala para a diagonal e outra para o resto, iguais nas três matrizes.
    teto = {certo: max(q for v in VERSOES for a, l in matriz(r[v]).items() for b, q in l.items() if (a == b) == certo) for certo in (True, False)}
    for p, (v, nome) in enumerate(VERSOES.items()):
        m, x = matriz(r[v]), x0 + p * 270
        s.append(f'<text class="t" x="{x}" y="32">{nome}</text>')
        for j, b in enumerate(FINAIS):
            s.append(f'<text class="s" transform="translate({x + j * lado + 28} {topo - 8}) rotate(-45)">{NOME[b]}</text>')
        conta = dict.fromkeys(CORES, 0)
        for i, a in enumerate(FINAIS):
            if p == 0:
                s.append(f'<text class="f" x="{x0 - 10}" y="{topo + i * lado + 31}">{NOME[a]}</text>')
            for j, b in enumerate(FINAIS):
                q, t, X, Y = m[a][b], tipo(a, b), x + j * lado, topo + i * lado
                conta[t] += q
                parte = q / teto[t == "certo"]
                cor = tom(CORES[t], parte * (1 if t == "certo" else .75)) if q else "#ffffff"  # erros não chegam ao tom mais escuro: o número precisa ser lido
                branco = ' style="fill:#fff"' if q and parte > .5 and t in ("certo", "I") else ""
                s.append(f'<rect x="{X + 2}" y="{Y + 2}" width="{lado - 4}" height="{lado - 4}" rx="3" fill="{cor}" stroke="{"#0b0b0b" if t == "certo" else "#e1e0d9"}" stroke-width="{2 if t == "certo" else 1}"/>')
                s.append(f'<text class="m{"" if q else " s"}" x="{X + lado / 2}" y="{Y + 32}"{branco}>{q}</text>')
                if q and t in ("I", "II"):
                    s.append(f'<text class="f p" x="{X + lado - 6}" y="{Y + 16}"{branco}>{t}</text>')
        ruins = sum(not c["decisao_certa"] and tipo(fim(c["certa"], c["certa"]["destino"]), fim(c["proposta"], c["destino"])) == "certo" for c in r[v])
        for k, linha in enumerate((f"Tipo 1: {conta['I']} · Tipo 2: {conta['II']}", f"Pessoa sem precisar: {conta['parou']}", f"Diagonal: {conta['certo']}, com {ruins} de", "valor ou regra errada")):
            s.append(f'<text class="s" x="{x}" y="{base + 28 + k * 23}">{linha}</text>')
    y = base + 142
    for x, t, frase in ((20, "certo", "Decisão certa"), (178, "I", "Tipo 1: deu mais do que devia"), (460, "II", "Tipo 2: deu menos do que devia"), (752, "parou", "Pessoa, sem precisar")):
        s += [f'<rect x="{x + k * 9}" y="{y - 14}" width="9" height="17" fill="{CORES[t][c]}"/>' for k, c in enumerate((0, 2, 4))]
        s.append(f'<text x="{x + 34}" y="{y}">{frase}</text>')
    s.append(f'<text class="s" x="20" y="{y + 30}">Linhas: o que devia acontecer. Colunas: o que aconteceu. Mais escuro: mais casos.</text>')
    return svg(1000, y + 50, "Matrizes de confusão das três versões na quarta prova, com os erros do tipo 1 e do tipo 2", s)


def figura_ganhos(provas):
    s, x = [], lambda v: 300 + (v + 10) * 6.6  # de -10 a 70 pontos
    for v in range(-10, 71, 10):
        s.append(f'<path d="M{x(v):.1f} 52V290" stroke="{"#0b0b0b" if v == 0 else "#e1e0d9"}" stroke-width="{1.5 if v == 0 else 1}"/><text class="s m" x="{x(v):.1f}" y="314">{v:+d}</text>'.replace("+0<", "0<"))
    s.append(f'<text class="s m" x="{x(30)}" y="342">Diferença de acertos, em pontos percentuais</text>')
    for i, (a, b) in enumerate(PARES):
        y = 88 + i * 80
        s.append(f'<text class="f" x="284" y="{y + 6}">{VERSOES[a]} → {VERSOES[b].lower()}</text>')
        for k, r in enumerate(provas):
            c, cy = comparar(r, a, b), y - 14 + k * 30
            lo, hi = (100 * v for v in c["faixa_ganho"])
            cor, dentro = ("#257de0", "#257de0") if k == 0 else ("#75736c", "#fcfcfb")
            s.append(f'<path d="M{x(lo):.1f} {cy}H{x(hi):.1f}" stroke="{cor}" stroke-width="2.5"/><circle cx="{x(100 * c["ganho"]):.1f}" cy="{cy}" r="7" fill="{dentro}" stroke="{cor}" stroke-width="2.5"/>')
            s.append(f'<text x="{x(hi) + 12:.1f}" y="{cy + 6}">{num(100 * c["ganho"])}</text>')
    s.append('<circle cx="310" cy="26" r="7" fill="#257de0"/><text x="324" y="32">Quarta prova</text><circle cx="466" cy="26" r="6" fill="#fcfcfb" stroke="#75736c" stroke-width="2.5"/><text x="480" y="32">Terceira prova, com o supervisor antigo</text>')
    return svg(1000, 362, "Ganho de acertos entre as versões, com intervalo de 95%, nas duas provas", s)


def figura_tempo(r):
    teto = 10 * -(-max(c["segundos"] for v in VERSOES for c in r[v]) // 10)
    s, sorte, y, centro = [], random.Random(3), lambda v: 392 - v * 320 / teto, [230, 540, 850]
    for v in range(0, int(teto) + 1, 10 if teto <= 60 else 20):
        s.append(f'<path d="M90 {y(v)}H970" stroke="#e1e0d9"/><text class="s f" x="80" y="{y(v) + 6}">{v} s</text>')
    tempos = [[c["segundos"] for c in r[v]] for v in VERSOES]
    desvio = [sorte.uniform(-34, 34) for _ in tempos[0]]
    for i, d in enumerate(desvio):
        s.append('<polyline fill="none" stroke="#98968e" stroke-opacity=".35" points="' + " ".join(f"{centro[k] + d:.1f},{y(tempos[k][i]):.1f}" for k in range(3)) + '"/>')
    for k, nome in enumerate(VERSOES.values()):
        s += [f'<circle cx="{centro[k] + d:.1f}" cy="{y(t):.1f}" r="4" fill="#257de0" fill-opacity=".55"/>' for d, t in zip(desvio, tempos[k])]
        q1, q2, q3 = quantiles(tempos[k], n=4, method="inclusive")
        dentro = [t for t in tempos[k] if q1 - 1.5 * (q3 - q1) <= t <= q3 + 1.5 * (q3 - q1)]
        c = centro[k]
        s.append(f'<path d="M{c} {y(min(dentro)):.1f}V{y(q1):.1f}M{c} {y(q3):.1f}V{y(max(dentro)):.1f}M{c - 16} {y(min(dentro)):.1f}h32M{c - 16} {y(max(dentro)):.1f}h32" stroke="#0b0b0b" stroke-width="2"/>')
        s.append(f'<rect x="{c - 44}" y="{y(q3):.1f}" width="88" height="{y(q1) - y(q3):.1f}" fill="none" stroke="#0b0b0b" stroke-width="2"/><path d="M{c - 44} {y(q2):.1f}h88" stroke="#0b0b0b" stroke-width="4"/>')
        s.append(f'<text x="{c + 56}" y="{y(q2) + 6:.1f}" style="paint-order:stroke;stroke:#fcfcfb;stroke-width:5px">{num(q2)} s</text><text class="t m" x="{c}" y="40">{nome}</text>')
    s.append('<text class="s" x="20" y="430">Cada ponto é um caso, e cada linha liga o mesmo caso nas três versões. Traço grosso: mediana. Caixa: metade central.</text>')
    return svg(1000, 450, "Distribuição do tempo por caso nas três versões, com o mesmo caso ligado por uma linha", s)


COR_VERSAO = {"sozinho": "#75736c", "etapas": "#00a083", "equipe": "#257de0"}


def figura_aceitabilidade(r):
    valores = [5 * 200 ** (i / 80) for i in range(81)]  # de 5 a 1000 segundos, em escala log
    curvas = list(zip(*aceitabilidade(r, valores)))
    x, y = lambda v: 90 + 860 * log(v / 5) / log(200), lambda p: 370 - 290 * p
    s = [f'<path d="M90 {y(p)}H950" stroke="#e1e0d9"/><text class="s f" x="80" y="{y(p) + 6}">{p:.0%}</text>' for p in (0, .25, .5, .75, 1)]
    for v, nome in ((5, "5 s"), (10, "10 s"), (20, "20 s"), (60, "1 min"), (120, "2 min"), (300, "5 min"), (1000, "17 min")):
        s.append(f'<path d="M{x(v):.1f} 370v6" stroke="#75736c"/><text class="s m" x="{x(v):.1f}" y="396">{nome}</text>')
    for (v, cor), curva in zip(COR_VERSAO.items(), curvas):
        s.append(f'<polyline fill="none" stroke="{cor}" stroke-width="3" points="' + " ".join(f"{x(a):.1f},{y(p):.1f}" for a, p in zip(valores, curva)) + '"/>')
        i = {"sozinho": 8, "etapas": 34, "equipe": 74}[v]
        s.append(f'<text class="m" x="{x(valores[i]):.1f}" y="{y(curva[i]) - 12:.1f}" style="font-weight:600">{VERSOES[v]}</text>')
    for a, b in (("sozinho", "etapas"), ("etapas", "equipe")):  # onde a melhor escolha muda
        ca, cb = curvas[list(VERSOES).index(a)], curvas[list(VERSOES).index(b)]
        i = next((i for i in range(81) if cb[i] > ca[i]), 0)
        if not i:
            continue  # a segunda nunca passa a primeira
        antes, depois = ca[i - 1] - cb[i - 1], cb[i] - ca[i]
        troca = valores[i - 1] * (valores[i] / valores[i - 1]) ** (antes / (antes + depois))
        s.append(f'<path d="M{x(troca):.1f} 80V370" stroke="#0b0b0b" stroke-dasharray="4 4"/><text x="{x(troca) + 12:.1f}" y="{y(.5) + 6}">{num(troca, 0)} s</text>')
    s.append('<text class="s m" x="520" y="426">Quanto vale um acerto a mais, em tempo de computador (escala logarítmica)</text><text class="s" x="20" y="28">Probabilidade de ser a melhor escolha</text>')
    return svg(1000, 444, "Curva de aceitabilidade: probabilidade de cada versão ser a melhor conforme o valor de um acerto", s)


def figura_bootstrap():
    """Os dois processos, passo a passo, em um exemplo inventado de 5 casos."""
    ganho, vezes, pesos = [0, 1, 0, 0, 0], [1, 2, 1, 0, 1], [.12, .31, .05, .30, .22]
    s, colunas = [], (("Bootstrap comum", 20, "#75736c"), ("Bootstrap bayesiano", 510, "#257de0"))
    alturas = [(56, 104), (188, 130), (346, 176), (550, 78), (656, 78)]
    textos = [("1. Comece com a amostra", "1. Comece com a mesma amostra"),
              ("2. Sorteie 5 casos, com reposição", "2. Sorteie um peso para cada caso"),
              ("3. Veja quanto cada caso pesou", "3. Veja quanto cada caso pesou"),
              ("4. Calcule o ganho com esses pesos", "4. Calcule o ganho com esses pesos"),
              ("5. Repita 10 mil vezes", "5. Repita 10 mil vezes")]
    for k, (nome, x, cor) in enumerate(colunas):
        s.append(f'<text class="t" x="{x}" y="36">{nome}</text>')
        centro = [x + 62 + i * 86 for i in range(5)]
        for i, (y, h) in enumerate(alturas):
            s.append(f'<rect x="{x}" y="{y}" width="470" height="{h}" rx="6" fill="#fff" stroke="#c3c2b7"/><text x="{x + 16}" y="{y + 28}" style="font-weight:600">{textos[i][k]}</text>')
            if i < 4:
                s.append(f'<path d="M{x + 235} {y + h + 5}v13m-6 -6l6 7l6 -7" fill="none" stroke="#52514e" stroke-width="2"/>')
        def ficha(cx, y, n):
            cheia = ganho[n - 1]
            s.append(f'<rect x="{cx - 34}" y="{y}" width="68" height="44" rx="5" fill="{cor if cheia else "#f0efea"}"/><text class="m" x="{cx}" y="{y + 28}"{' style="fill:#fff;font-weight:600"' if cheia else ""}>{n}</text>')
        for i, cx in enumerate(centro):
            ficha(cx, 98, i + 1)
            if k == 0:
                ficha(cx, 230, (2, 2, 5, 1, 3)[i])
            else:
                s.append(f'<text class="m" x="{cx}" y="258">{num(pesos[i], 2)}</text>')
            peso = vezes[i] / 5 if k == 0 else pesos[i]
            h = 200 * peso
            s.append(f'<rect x="{cx - 24}" y="{492 - h:.1f}" width="48" height="{h:.1f}" fill="{cor}" fill-opacity="{1 if ganho[i] else .45}"/><path d="M{cx - 34} 492h68" stroke="#0b0b0b"/>')
            s.append(f'<text class="m" x="{cx}" y="{485 - h:.1f}">{f"{vezes[i]}/5" if k == 0 else num(peso, 2)}</text><text class="s m" x="{cx}" y="512">{i + 1}</text>')
        s.append(f'<text class="s" x="{x + 16}" y="302">{("O 2 saiu duas vezes. O 4 ficou de fora.", "Podem ter qualquer valor, e somam 1.")[k]}</text>')
        s.append(f'<text x="{x + 16}" y="610">{("Só o caso 2 tem ganho: 2/5 = 40%", "Só o caso 2 tem ganho: 0,31 = 31%")[k]}</text>')
        s.append(f'<text x="{x + 16}" y="716">{("Mostra quanto a conta varia de amostra para amostra", "Mostra o que dá para acreditar sobre o ganho real")[k]}</text>')
    s.append('<text class="s" x="20" y="764">Exemplo inventado, com 5 casos. Só no caso 2 a equipe acertou e as etapas erraram: ganho de 1/5 = 20%.</text>')
    return svg(1000, 784, "Passo a passo do bootstrap comum e do bootstrap bayesiano", s)


def figura_sorteios(r):
    s, x = [], lambda v: 300 + (v + 12) * 19  # de -12 a 24 pontos
    linhas = (("Comum", "", sortear_ganho(r, "comum")), ("Bayesiano", "puro, de Rubin", sortear_ganho(r, "bayesiano")), ("Bayesiano", "com priori fraca", sortear_ganho(r, "bayesiano", .5)))
    passo = 100 / len(r["equipe"])  # um caso a mais ou a menos
    largura = 19 * passo - 2
    for i, (nome, resto, ganhos) in enumerate(linhas):
        base = 160 + i * 136
        s.append(f'<text x="20" y="{base - 52}" style="font-weight:600">{nome}</text><text x="20" y="{base - 30}">{resto}</text>')
        s.append(f'<text class="s" x="20" y="{base - 6}">Equipe pior: {num(100 * mean(g < -1e-9 for g in ganhos))}%</text>')
        conta = {}
        for g in ganhos:
            # no bayesiano, a barra do meio é cortada no zero para não misturar perda com ganho
            k = round(g / passo) if nome == "Comum" else int(g // passo)
            conta[k] = conta.get(k, 0) + 1
        maior = max(conta.values())
        for k, q in sorted(conta.items()):
            meio = k if nome == "Comum" else k + .5
            h = 100 * q / maior
            if -12 < meio * passo < 24 and h > .3:
                s.append(f'<rect x="{x(meio * passo) - largura / 2:.1f}" y="{base - h:.1f}" width="{largura:.1f}" height="{h:.1f}" fill="{"#d03b3b" if meio < 0 else "#98968e" if meio == 0 else "#257de0"}"/>')
        s.append(f'<path d="M300 {base}H984" stroke="#75736c"/>')
    s.append(f'<path d="M{x(0)} 46V432" stroke="#0b0b0b" stroke-dasharray="4 4"/><text class="f" x="{x(0) - 10}" y="36">equipe pior</text><text x="{x(0) + 10}" y="36">equipe melhor</text><text class="s" x="{x(9)}" y="36">Cinza: empate</text>')
    for v in range(-10, 21, 5):
        s.append(f'<text class="s m" x="{x(v)}" y="456">{f"{v:+d}" if v else 0}</text>')
    s.append(f'<text class="s m" x="{x(6)}" y="484">Ganho da equipe sobre as etapas em cada sorteio, em pontos percentuais</text>')
    return svg(1000, 504, "Ganho da equipe sobre as etapas em 10 mil sorteios, nos três jeitos de fazer o bootstrap", s)


def gravar_tabela(r):
    """Uma linha por caso e versão: o formato que analise.ipynb espera."""
    with open("dados-da-prova.csv", "w", encoding="utf-8", newline="") as f:
        t = csv.writer(f, lineterminator="\n")
        t.writerow(["caso", "versao", "acertou", "segundos", "devia", "fez"])
        for v, casos in r.items():
            for c in casos:
                t.writerow([c["id"], VERSOES[v], int(c["decisao_certa"]), c["segundos"], fim(c["certa"], c["certa"]["destino"]), fim(c["proposta"], c["destino"])])


if __name__ == "__main__":
    r = ler("prova4")
    gravar_tabela(r)
    Path("resultados.svg").write_text(figura_resultados(r), encoding="utf-8")
    Path("matrizes.svg").write_text(figura_matrizes(r), encoding="utf-8")
    Path("ganhos.svg").write_text(figura_ganhos([r, ler("prova3")]), encoding="utf-8")
    Path("tempo.svg").write_text(figura_tempo(r), encoding="utf-8")
    Path("aceitabilidade.svg").write_text(figura_aceitabilidade(r), encoding="utf-8")
    Path("bootstrap.svg").write_text(figura_bootstrap(), encoding="utf-8")
    Path("sorteios.svg").write_text(figura_sorteios(r), encoding="utf-8")
    Path("sorteios-prova2.svg").write_text(figura_sorteios(ler("prova2")), encoding="utf-8")
    saida = texto("prova4", "Quarta prova: 135 casos, com o supervisor refeito") + "\n" + texto_supervisor("prova4") + "\n" + texto("prova3", "Terceira prova: 135 casos, com as regras da versão 2 e o supervisor antigo") + "\n" + texto_supervisor("prova3") + "\n" + texto("prova2", "Segunda prova: 60 casos, com as regras da versão 1 e o supervisor novo") + "\n" + texto("prova1", "Primeira prova: 60 casos mais diretos, com as regras da versão 1 e o primeiro supervisor")
    modelo = Path("analise-estatistica.md")
    antes = modelo.read_text(encoding="utf-8").split("<!-- calculado -->")[0] if modelo.exists() else ""
    modelo.write_text(antes + "<!-- calculado -->\n\n" + saida, encoding="utf-8")
    print(saida)
    for v in VERSOES:
        m = matriz(r[v])
        print(v, "na diagonal, mas com valor ou regra errada:", [c["id"] for c in r[v] if not c["decisao_certa"] and fim(c["certa"], c["certa"]["destino"]) == fim(c["proposta"], c["destino"])])
