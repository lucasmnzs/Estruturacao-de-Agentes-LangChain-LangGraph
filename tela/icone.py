"""Desenha o ícone do jogo, em 40 x 40 pontos: metade gente, metade robô, no balcão da loja.

    python -m tela.icone
"""
from pathlib import Path

SAIDA = Path(__file__).resolve().parent.parent / "docs" / "icone.svg"
TINTA, CREME, LARANJA, AMARELO = "#2b2233", "#fff3dc", "#d9622b", "#f1c84b"


def desenhar():
    pontos = {}

    def r(x, y, l, a, cor):
        pontos.update({(i, j): cor for j in range(y, y + a) for i in range(x, x + l)})

    # moldura de cantos quebrados e fundo dividido
    for x, y, l, a in ((3, 0, 34, 40), (0, 3, 40, 34), (1, 1, 38, 38)):
        r(x, y, l, a, TINTA)
    r(2, 2, 18, 36, "#2f7fb5")
    r(20, 2, 18, 36, "#b8430f")
    for x, y in ((4, 13), (5, 19), (3, 25)):
        r(x, y, 2, 2, "#4c9bcd")
    for x, y in ((34, 13), (33, 19), (35, 25)):
        r(x, y, 2, 2, "#d9622b")

    # ombros
    r(7, 30, 26, 5, TINTA)
    r(8, 31, 12, 4, "#5c9f50"); r(8, 31, 12, 1, "#7cc06c")
    r(20, 31, 12, 4, "#66768a"); r(20, 31, 12, 1, "#93a3b5")
    r(24, 33, 2, 1, LARANJA); r(27, 33, 2, 1, AMARELO)

    # cabeça: contorno
    r(9, 12, 22, 18, TINTA)
    r(17, 29, 6, 2, TINTA)
    # lado gente
    r(10, 13, 10, 16, "#e8b088")
    r(10, 13, 10, 4, "#6b3a22"); r(10, 17, 2, 5, "#6b3a22"); r(12, 17, 3, 1, "#6b3a22"); r(12, 13, 5, 1, "#8d5232")
    r(13, 19, 4, 1, "#6b3a22")
    r(13, 21, 4, 3, "#ffffff"); r(15, 21, 2, 3, TINTA)
    r(18, 23, 2, 2, "#cf8f66")
    r(14, 26, 6, 1, "#8e3b2f"); r(13, 25, 1, 1, "#8e3b2f")
    r(10, 28, 10, 1, "#cf8f66")
    # lado robô
    r(20, 13, 10, 16, "#a9b8c8")
    r(20, 13, 10, 1, "#d5dfe8"); r(29, 14, 1, 15, "#7c8b9d"); r(20, 28, 10, 1, "#7c8b9d")
    r(22, 15, 1, 1, "#66768a"); r(27, 15, 1, 1, "#66768a")
    r(22, 19, 6, 5, TINTA); r(23, 20, 4, 3, "#5cf08a"); r(23, 20, 2, 1, "#d8ffe4")
    r(20, 25, 8, 3, TINTA)
    for x in (21, 23, 25):
        r(x, 26, 1, 1, "#5cf08a")
    # orelha e parafuso
    r(7, 20, 2, 5, TINTA); r(8, 21, 2, 3, "#e8b088")
    r(31, 19, 2, 6, TINTA); r(30, 20, 2, 4, AMARELO)

    # toldo
    for i in range(6):
        cor, sombra = ((LARANJA, "#a8431a") if i % 2 == 0 else (CREME, "#d9c39c"))
        x = 2 + i * 6
        r(x, 2, 6, 6, cor); r(x, 7, 6, 1, sombra); r(x + 1, 8, 4, 1, sombra)
        r(x, 8, 1, 1, TINTA); r(x + 5, 8, 1, 1, TINTA); r(x + 1, 9, 4, 1, TINTA)
    r(2, 2, 36, 1, "#f08a4f")
    for i in (1, 3, 5):
        r(2 + i * 6, 2, 6, 1, "#ffffff")

    # balcão com a campainha
    r(2, 34, 36, 1, TINTA)
    r(2, 35, 36, 3, "#8a4f2c"); r(2, 35, 36, 1, "#c07a45")
    r(17, 31, 6, 4, TINTA); r(18, 32, 4, 2, AMARELO); r(18, 32, 1, 1, CREME); r(19, 30, 2, 2, TINTA)

    # os cantos seguem a moldura
    for x, y in ((2, 2), (37, 2), (2, 37), (37, 37)):
        r(x, y, 1, 1, TINTA)
    return pontos


def svg(pontos):
    """Junta os pontos vizinhos da mesma cor em faixas."""
    faixas = []
    for y in range(40):
        x = 0
        while x < 40:
            cor, fim = pontos.get((x, y)), x + 1
            while fim < 40 and pontos.get((fim, y)) == cor:
                fim += 1
            if cor:
                faixas.append(f'<path fill="{cor}" d="M{x} {y}h{fim - x}v1H{x}z"/>')
            x = fim
    return ('<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 40 40" width="480" height="480" shape-rendering="crispEdges">'
            '<title>Você contra a equipe: metade gente, metade robô</title>' + "".join(faixas) + "</svg>\n")


if __name__ == "__main__":
    SAIDA.write_text(svg(desenhar()), encoding="utf-8", newline="\n")
    print(SAIDA.name, SAIDA.stat().st_size, "bytes")
