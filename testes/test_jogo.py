"""O jogo usa as respostas gravadas da prova: aqui se confere se ele conta a mesma história que ela."""
import re

from estatistica import fim
from loja.dados import REGRA
from tela import icone, jogo
from tela.gerar import RAIZ, resultado

CASOS = jogo.casos()
PAGINA = (RAIZ / "tela/jogo.html").read_text(encoding="utf-8")


def test_placar_da_equipe_e_o_da_matriz():
    r = resultado("equipe")["casos"]
    assert len(CASOS) == len(r) == 135
    assert [c["equipe"] for c in CASOS] == [fim(c["proposta"], c["destino"]) for c in r]
    assert sum(c["certa"] == c["equipe"] for c in CASOS) == 118


def test_todo_caso_tem_o_que_a_tela_mostra():
    for c in CASOS:
        assert c["mensagem"] and c["ficha"][0][0] == "Pedido" and c["passos"][-1]["agente"] == "final"
        assert c["passos"][-1]["destino"] == ("pessoa" if c["equipe"] == "pessoa" else "resposta")
        assert not c["alto"] or c["certa"] == "pessoa"


def test_toda_regra_aparece_no_quadro_com_a_decisao_certa():
    quadro = dict(re.findall(r'<li data-regra="(\w+)">(.*?)</li>', PAGINA))
    palavras = {"reembolsar": "reembolsar", "trocar": "trocar", "negar": "negar", "pedir_informacao": "pedir informação", "encaminhar": "uma pessoa"}
    assert set(quadro) == set(REGRA) | {"LIMITE"}
    for i, r in REGRA.items():
        assert set(re.findall(r"<b>(.*?)</b>", quadro[i])) == {palavras[d] for d in r["decisao"]}, i


def test_a_ficha_mostra_os_fatos_que_decidem():
    texto = {c["id"]: " ".join(f"{a}: {b}" for a, b in c["ficha"]) for c in CASOS}
    esperado = {"R0": "não informou", "R16": "não existe", "R13": "ainda não foi devolvido", "R17": "Dinheiro devolvido em", "R14": "Faltou:", "R9": "2 valendo", "R10": "1 valendo",
                "R5": "Atraso de", "R6": "Atraso de", "R12": "dentro do prazo", "R19": "Entregue"}
    for c in CASOS:
        assert esperado.get(c["regra"], "") in texto[c["id"]], c["id"]


def test_a_pagina_publicada_esta_em_dia_e_nao_busca_nada_fora(tmp_path, monkeypatch):
    publicada = jogo.SAIDA.read_text(encoding="utf-8")
    monkeypatch.setattr(jogo, "SAIDA", RAIZ / "jogo" / "teste.html")
    try:
        jogo.principal()
        assert jogo.SAIDA.read_text(encoding="utf-8") == publicada
    finally:
        jogo.SAIDA.unlink(missing_ok=True)
    assert not re.search(r"""src=|<link|@import""", publicada)
    assert set(re.findall(r"""fetch\((.{6})""", publicada)) == {'"/api/'}  # só fala com o próprio endereço


def test_o_icone_do_readme_esta_em_dia():
    assert icone.SAIDA.read_text(encoding="utf-8") == icone.svg(icone.desenhar())
