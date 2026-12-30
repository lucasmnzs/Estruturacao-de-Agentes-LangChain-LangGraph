"""Desenha o ícone do jogo, em 40 x 40 pontos: metade gente, metade robô, no balcão da loja.

    python -m tela.icone
"""
from pathlib import Path

SAIDA = Path(__file__).resolve().parent.parent / "docs" / "icone.svg"
TINTA, CREME, LARANJA, AMARELO, PRETO = "#2b2233", "#fff3dc", "#d9622b", "#f1c84b", "#15121a"


def desenhar():
    pontos = {}

    def r(x, y, l, a, cor):
        pontos.update({(i, j): cor for j in range(y, y + a) for i in range(x, x + l)})

    def cabeca(x, y, l, a, cor):
        r(x, y - 2, l, a, cor)

    # moldura de cantos quebrados e fundo dividido
    for x, y, l, a in ((3, 0, 34, 40), (0, 3, 40, 34), (1, 1, 38, 38)):
        r(x, y, l, a, TINTA)
    r(2, 2, 18, 36, "#2f7fb5")
    r(20, 2, 18, 36, "#b8430f")
    for x, y in ((4, 13), (3, 18)):
        r(x, y, 2, 2, "#4c9bcd")
    for x, y in ((34, 13), (33, 19), (35, 25)):
        r(x, y, 2, 2, "#d9622b")

    # corpo da pessoa: forte, de camisa preta justa e braço de fora
    r(5, 24, 4, 1, TINTA); r(4, 25, 5, 1, TINTA); r(3, 26, 6, 1, TINTA); r(2, 27, 18, 8, TINTA)
    r(5, 25, 4, 1, PRETO); r(4, 26, 5, 1, PRETO); r(3, 27, 6, 4, PRETO); r(9, 27, 11, 8, PRETO)
    r(4, 27, 4, 3, "#34303d"); r(5, 26, 2, 1, "#716b80"); r(4, 27, 2, 1, "#716b80"); r(4, 28, 1, 1, "#716b80")
    r(3, 31, 5, 4, "#e8b088"); r(3, 31, 5, 1, "#a8714f"); r(4, 32, 2, 1, "#fbdcc0"); r(4, 33, 1, 1, "#fbdcc0"); r(7, 32, 1, 3, "#cf8f66"); r(5, 34, 2, 1, "#cf8f66")
    r(8, 30, 1, 5, TINTA)
    r(10, 29, 7, 3, "#34303d"); r(11, 29, 5, 1, "#716b80"); r(10, 30, 1, 1, "#716b80"); r(11, 32, 5, 1, "#34303d"); r(12, 34, 2, 1, "#34303d"); r(15, 34, 2, 1, "#34303d")
    # corpo do robô
    r(20, 27, 11, 2, TINTA); r(20, 28, 13, 7, TINTA); r(20, 29, 12, 6, "#66768a"); r(20, 29, 12, 1, "#93a3b5")
    r(25, 32, 2, 1, LARANJA); r(28, 32, 2, 1, AMARELO)

    # cabeça: contorno
    cabeca(9, 12, 22, 18, TINTA)
    cabeca(17, 29, 6, 2, TINTA)
    # lado gente: careca, marrento e de queixo quadrado
    cabeca(9, 12, 2, 1, "#2f7fb5"); cabeca(9, 13, 1, 1, "#2f7fb5")
    cabeca(10, 13, 10, 16, "#e8b088"); cabeca(10, 13, 1, 1, TINTA)
    cabeca(8, 24, 1, 6, TINTA); cabeca(9, 25, 1, 4, "#e8b088")
    cabeca(13, 14, 4, 1, "#fbdcc0"); cabeca(12, 15, 2, 1, "#fbdcc0")
    cabeca(12, 17, 3, 1, "#4a2a1c"); cabeca(13, 18, 5, 1, "#4a2a1c"); cabeca(16, 19, 3, 1, "#4a2a1c")
    cabeca(13, 19, 3, 1, "#cf8f66"); cabeca(13, 20, 4, 2, "#ffffff"); cabeca(15, 20, 2, 2, TINTA); cabeca(13, 22, 4, 1, "#cf8f66")
    cabeca(18, 21, 2, 2, "#cf8f66")
    # barba baixa, bigode, boca fechada e furinho no queixo
    cabeca(10, 22, 1, 3, "#bd8a69"); cabeca(9, 25, 11, 4, "#bd8a69"); cabeca(11, 24, 2, 1, "#bd8a69"); cabeca(9, 28, 11, 1, "#9a6a4e")
    cabeca(14, 23, 6, 1, "#4a2a1c"); cabeca(13, 24, 1, 2, "#4a2a1c")
    cabeca(15, 25, 5, 1, "#7a2f27"); cabeca(14, 26, 1, 1, "#7a2f27"); cabeca(16, 26, 4, 1, "#d9a07a")
    cabeca(19, 27, 1, 2, "#7d523b")
    # lado robô
    cabeca(20, 13, 10, 16, "#a9b8c8")
    cabeca(20, 13, 10, 1, "#d5dfe8"); cabeca(29, 14, 1, 15, "#7c8b9d"); cabeca(20, 28, 10, 1, "#7c8b9d")
    cabeca(22, 15, 1, 1, "#66768a"); cabeca(27, 15, 1, 1, "#66768a")
    cabeca(22, 19, 6, 5, TINTA); cabeca(23, 20, 4, 3, "#5cf08a"); cabeca(23, 20, 2, 1, "#d8ffe4")
    cabeca(20, 25, 8, 3, TINTA)
    for x in (21, 23, 25):
        cabeca(x, 26, 1, 1, "#5cf08a")
    # orelha e parafuso
    cabeca(6, 18, 3, 7, TINTA); cabeca(7, 19, 3, 5, "#e8b088"); cabeca(8, 20, 1, 1, "#cf8f66")
    cabeca(31, 19, 2, 6, TINTA); cabeca(30, 20, 2, 4, AMARELO)

    # brinco: um brilhante pequeno, dentro do lóbulo
    cabeca(7, 22, 2, 2, "#8fe9ff"); cabeca(7, 22, 1, 1, "#ffffff"); cabeca(8, 23, 1, 1, "#3fa9d6")

    # toldo
    for i in range(6):
        cor, sombra = ((LARANJA, "#a8431a") if i % 2 == 0 else (CREME, "#d9c39c"))
        x = 2 + i * 6
        r(x, 2, 6, 6, cor); r(x, 7, 6, 1, sombra); r(x + 1, 8, 4, 1, sombra)
        r(x, 8, 1, 1, TINTA); r(x + 5, 8, 1, 1, TINTA); r(x + 1, 9, 4, 1, TINTA)
    r(2, 2, 36, 1, "#f08a4f")
    for i in (1, 3, 5):
        r(2 + i * 6, 2, 6, 1, "#ffffff")

    r(11, 9, 19, 1, TINTA)  # a cabeça encosta na sombra do toldo

    # balcão com a campainha
    r(2, 35, 36, 1, TINTA)
    r(2, 36, 36, 2, "#8a4f2c"); r(2, 36, 36, 1, "#c07a45")
    r(17, 32, 6, 4, TINTA); r(18, 33, 4, 2, AMARELO); r(18, 33, 1, 1, CREME); r(19, 31, 2, 2, TINTA)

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
