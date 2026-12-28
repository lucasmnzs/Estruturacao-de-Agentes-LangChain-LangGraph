"""Provoca as falhas de propósito, com um modelo de mentira. Não usa IA e roda em segundos."""
import json
import sys
from pathlib import Path

import pytest

sys.path.insert(0, str(Path(__file__).parent.parent))
from langgraph.checkpoint.memory import InMemorySaver

from equipe import fichas, grafo, registro
from loja.cartas import PARA_PESSOA, escrever
from loja.dados import _PEDIDOS, REGRAS, buscar_regras, consultar_pedido, vale
from loja.gabarito import resposta_certa

MSG = "Meu fone do pedido 1042 chegou quebrado, quero o dinheiro de volta."
BOA = {"motivo_da_decisao": "3 dias", "regra": "R1", "decisao": "reembolsar", "valor": 120}
def leitura(*vistos):
    """O que o supervisor entendeu da mensagem."""
    return {"problema": "x", "comprou": "x", "recebeu": "y", "achados": [{"trecho": "pedido", "causa": c} for c, m in grafo.CAUSA.items() if m in vistos]}


PADRAO = {
    "Triagem": {"resumo": "fone quebrado", "motivo": "defeito", "numero_pedido": 1042, "desejo": "reembolso"},
    "Fatos": {"fatos_importantes": "3 dias", "contradicao": None},
    "Regras": {"regras": ["R1"]},
    "Proposta": BOA,
    "Parecer": leitura("defeito"),
    "Desempate": {"por_que": "x", "leitura": "A"},
}


def desempate(*letras):
    """A leitura do coordenador é a A na primeira pergunta e a B na segunda."""
    return [{"por_que": "x", "leitura": l} for l in letras]


FICA, MUDA, DUVIDA = desempate("A", "B"), desempate("B", "A"), desempate("A", "A")


class Falso:
    """Entrega respostas prontas. Uma lista é consumida em ordem; o último item se repete."""
    def __init__(self, **trocas):
        self.r = {k: list(v) if isinstance(v, list) else [v] for k, v in {**PADRAO, **trocas}.items()}
        self.chamadas = []

    def gerar(self, instrucao, dados, ficha):
        self.chamadas.append((ficha.__name__, dados))
        fila = self.r[ficha.__name__]
        r = fila.pop(0) if len(fila) > 1 else fila[0]
        if isinstance(r, BaseException):
            raise r
        return r if isinstance(r, str) else json.dumps(r), 0, 0

    def quantas(self, ficha):
        return sum(n == ficha for n, _ in self.chamadas)


@pytest.fixture(autouse=True)
def pasta(tmp_path, monkeypatch):
    monkeypatch.setattr(registro, "PASTA", tmp_path)


def rodar(modelo, msg=MSG, versao="equipe"):
    return grafo.montar(versao, modelo).invoke({"id": "X", "mensagem": msg, "falhas": []})


def test_caso_normal():
    s = rodar(Falso())
    assert s["destino"] == "resposta" and s["proposta"]["valor"] == 120 and not s.get("devolucoes")


def test_tempo_esgotado_tenta_de_novo():
    m = Falso(Fatos=[TimeoutError("demorou"), PADRAO["Fatos"]])
    assert rodar(m)["destino"] == "resposta" and m.quantas("Fatos") == 2


@pytest.mark.parametrize("ficha", ["Triagem", "Fatos", "Regras", "Proposta", "Parecer"])
def test_falha_seguida_vai_para_pessoa_com_aviso(ficha):
    m = Falso(**{ficha: TimeoutError("demorou")})
    s = rodar(m)
    assert s["destino"] == "pessoa" and "falhou 2 vezes" in s["encaminhar"] and m.quantas(ficha) == 2


def test_formato_errado_volta_com_o_motivo():
    m = Falso(Proposta=["{isso não é json", BOA])
    assert rodar(m)["destino"] == "resposta"
    assert "recusada: fora do formato" in [d for n, d in m.chamadas if n == "Proposta"][1]


def test_pedido_inexistente_e_sem_numero():
    for numero, msg in [(9999, "Pedido 9999 quebrado"), (None, "Veio quebrado")]:
        s = rodar(Falso(Triagem={**PADRAO["Triagem"], "numero_pedido": numero}), msg)
        assert s["proposta"]["decisao"] == "pedir_informacao" and s["destino"] == "resposta"


def test_numero_inventado_e_recusado():
    assert rodar(Falso(), "Veio quebrado")["destino"] == "pessoa"


def test_regra_inventada_e_barrada():
    s = rodar(Falso(Proposta=[{**BOA, "regra": "R77"}, BOA]))
    assert s["devolucoes"] == 1 and s["proposta"]["regra"] == "R1"


def test_regra_de_fora_da_busca_e_barrada():
    s = rodar(Falso(Regras={"regras": ["R9"]}))
    assert s["destino"] == "pessoa" and "não está na lista" in s["encaminhar"]


def test_existe_carta_para_toda_decisao_permitida_e_so_para_elas():
    p = consultar_pedido(1042)
    for r in REGRAS:
        for d in ("reembolsar", "trocar", "negar", "pedir_informacao"):
            carta = escrever({"regra": r["id"], "decisao": d, "valor": 1234.5}, p)
            assert (carta is not None) == (d in r["decisao"])
            assert carta is None or d != "reembolsar" or "R$ 1.234,50" in carta
            assert carta is None or "{" not in carta


@pytest.mark.parametrize("versao", ["sozinho", "etapas"])
def test_combinacao_sem_carta_vai_para_pessoa(versao):
    ruim = {**BOA, "decisao": "negar", "valor": 0}
    s = rodar(Falso(Proposta=ruim, Acao=[{"acao": "buscar_regras", "busca": "defeito"}, {"acao": "consultar_pedido", "numero_pedido": 1042}]), versao=versao)
    assert s["destino"] == "pessoa" and s["carta"] == PARA_PESSOA


def test_no_maximo_duas_devolucoes():
    m = Falso(Proposta={**BOA, "valor": 100})
    s = rodar(m)
    assert s["destino"] == "pessoa" and s["devolucoes"] == 2 and m.quantas("Proposta") == 3


def test_desempate_a_favor_do_supervisor_refaz_o_caso():
    m = Falso(Triagem={**PADRAO["Triagem"], "motivo": "produto_errado"}, Regras=[{"regras": ["R7"]}, {"regras": ["R1"]}],
              Proposta=[{**BOA, "regra": "R7", "decisao": "trocar", "valor": 0}, BOA], Desempate=MUDA)
    s = rodar(m)
    assert s["destino"] == "resposta" and s["proposta"]["regra"] == "R1" and s["devolucoes"] == 1 and s["triagem"]["motivo"] == "defeito"
    assert "parece ser defeito, e não produto errado" in [d for n, d in m.chamadas if n == "Proposta"][1]
    assert m.quantas("Triagem") == 1 and m.quantas("Parecer") == 1


def test_supervisor_sozinho_nao_muda_uma_decisao():
    s = rodar(Falso(Parecer=leitura("arrependimento"), Desempate=FICA))
    assert s["destino"] == "resposta" and s["proposta"]["regra"] == "R1" and not s.get("devolucoes")


@pytest.mark.parametrize("um, outro, fica", [("defeito", "varios_problemas", "varios_problemas"), ("nao_esta_claro", "atraso", "atraso"), ("arrependimento", "nao_esta_claro", "arrependimento"),
                                             ("nao_esta_claro", "arrependimento", None), ("defeito", "arrependimento", "defeito"), ("defeito", "dano_do_cliente", None)])
def test_quando_o_coordenador_nao_tem_certeza(um, outro, fica):
    assert grafo.desempatar(Falso(Desempate=DUVIDA), "X", MSG, um, outro, "x") == fica


def test_sem_acordo_uma_pessoa_decide():
    s = rodar(Falso(Parecer=leitura("dano_do_cliente"), Desempate=DUVIDA))
    assert s["destino"] == "pessoa" and "não chegaram a um acordo" in s["encaminhar"]


def test_desempate_nao_conta_de_quem_e_cada_leitura():
    m = Falso(Parecer=leitura("arrependimento"), Desempate=FICA)
    rodar(m)
    um, dois = [d for n, d in m.chamadas if n == "Desempate"]
    assert "leitura_A:\ndefeito" in um and "leitura_B:\ndefeito" in dois and "supervisor" not in um + dois


def ver(motivos, pedido=1042, mensagem="Pedido 1042", **resto):
    return grafo.contar_problemas(fichas.Parecer(**{**leitura(*motivos), **resto}), mensagem, consultar_pedido(pedido))[0]


def test_problema_sem_trecho_na_mensagem_nao_conta():
    assert ver(["defeito"]) == "defeito" and ver(["defeito"], mensagem="Quero ajuda com o 1042") is None
    m = Falso(Parecer={**leitura("arrependimento"), "achados": [{"trecho": "mudei de ideia", "causa": "cliente_nao_quer_mais"}]})
    assert rodar(m)["destino"] == "resposta" and m.quantas("Desempate") == 0


def test_so_conta_dois_problemas_se_a_loja_errou_duas_vezes():
    assert ver(["defeito", "cobranca_duplicada"]) == "varios_problemas"
    assert ver(["cobranca_duplicada", "arrependimento"]) == "cobranca_duplicada"  # pedir o dinheiro não é outro problema
    assert ver(["atraso", "produto_incompleto"], 1257) in ("atraso", "produto_incompleto")  # entrega parcial: é o mesmo fato


def test_sistema_desmente_o_cancelamento():
    assert ver(["reembolso_pendente"]) == "arrependimento"


@pytest.mark.parametrize("recebeu, visto", [("caneca", "produto_errado"), ("Monitor com faixa preta", None), ("nada", None)])
def test_supervisor_que_se_contradiz_nao_conta(recebeu, visto):
    assert ver(["produto_errado"], comprou="monitor", recebeu=recebeu) == visto


@pytest.mark.parametrize("texto", ["ped 1042 quebrou", "pedido nº 1042 quebrou", "Pedido: 1042. Quebrou"])
def test_coordenador_nao_deixa_passar_o_numero(texto):
    m = Falso(Triagem=[{**PADRAO["Triagem"], "numero_pedido": None}, PADRAO["Triagem"]])
    assert grafo.triar(m, "X", texto).numero_pedido == 1042


def test_motivo_que_o_sistema_desmente_e_refeito():
    m = Falso(Triagem=[{**PADRAO["Triagem"], "motivo": "reembolso_pendente"}, PADRAO["Triagem"]])
    assert grafo.triar(m, "X", MSG).motivo == "defeito" and "não combina" in m.chamadas[1][1]


def test_valor_com_frete_onde_nao_cabe_e_barrado():
    p = consultar_pedido(1063)
    assert "150.0" in grafo.checar({"regra": "R3", "decisao": "reembolsar", "valor": 168}, p)
    assert grafo.checar({"regra": "R3", "decisao": "reembolsar", "valor": 150}, p) is None


def test_devolucoes_somam_codigo_e_supervisor():
    m = Falso(Proposta=[{**BOA, "valor": 9999}, BOA], Parecer=leitura("arrependimento"), Desempate=MUDA, Regras=[{"regras": ["R1"]}, {"regras": ["R3"]}])
    assert rodar(m)["devolucoes"] == 2 and m.quantas("Proposta") == 3


@pytest.mark.parametrize("versao", ["sozinho", "etapas", "equipe"])
def test_valor_alto_sempre_vai_para_pessoa(versao):
    cara = {**BOA, "valor": 1890}
    m = Falso(Triagem={**PADRAO["Triagem"], "numero_pedido": 1119}, Proposta=cara, Acao=[{"acao": "buscar_regras", "busca": "defeito"}, {"acao": "responder", "proposta": cara}])
    assert rodar(m, "Pedido 1119 quebrado", versao)["destino"] == "pessoa"


def test_sozinho_nao_repete_ferramenta():
    m = Falso(Acao=[{"acao": "buscar_regras", "busca": "defeito"}, {"acao": "consultar_pedido", "numero_pedido": 1042}])
    assert rodar(m, versao="sozinho")["proposta"]["valor"] == 120 and m.quantas("Acao") == 2
    m = Falso(Acao={"acao": "buscar_regras", "busca": "defeito"})
    assert rodar(m, versao="sozinho")["destino"] == "pessoa"


def test_sozinho_nao_responde_sem_buscar_as_regras():
    s = rodar(Falso(Acao={"acao": "responder", "proposta": BOA}), versao="sozinho")
    assert s["destino"] == "pessoa" and "falhou 2 vezes" in s["encaminhar"]


def test_so_uma_regra_de_cada_motivo_vale_e_e_a_do_gabarito():
    """As duas contas foram escritas separadas; aqui uma confere a outra em todos os pedidos."""
    for n in _PEDIDOS:
        p = consultar_pedido(n)
        for motivo in grafo.NOME:
            validas = [r["id"] for r in REGRAS if (motivo in r["motivo"] or r["motivo"] == ["qualquer"]) and vale(r, p)]
            try:
                certa = [resposta_certa(motivo, n)["regra"]]
            except (AssertionError, ValueError):  # combinação que a loja não prevê: nenhuma regra vale, e uma pessoa decide
                certa = []
            assert validas == certa, (n, motivo)


@pytest.mark.parametrize("versao", ["sozinho", "etapas", "equipe"])
def test_regra_fora_do_prazo_nao_chega_a_quem_decide(versao):
    m = Falso(Regras={"regras": ["R1", "R2"]}, Acao=[{"acao": "buscar_regras", "busca": "defeito"}, {"acao": "consultar_pedido", "numero_pedido": 1042}])
    rodar(m, versao=versao)
    dados = [d for n, d in m.chamadas if n == "Proposta"][0]
    assert '"R1"' in dados and '"R2"' not in dados


def test_sem_regra_que_valha_vai_para_pessoa():
    s = rodar(Falso(Regras={"regras": ["R2"]}))
    assert s["destino"] == "pessoa" and "nenhuma das regras" in s["encaminhar"]


def test_regra_fora_do_prazo_e_barrada():
    fora = {**BOA, "regra": "R2", "decisao": "negar", "valor": 0}
    s = rodar(Falso(Proposta=[fora, BOA]))
    assert s["devolucoes"] == 1 and s["proposta"]["regra"] == "R1"


def test_supervisor_so_ve_a_mensagem():
    m = Falso()
    rodar(m)
    assert [d for n, d in m.chamadas if n == "Parecer"] == ["mensagem:\n" + MSG]


def test_continua_de_onde_parou():
    memoria, lugar = InMemorySaver(), {"configurable": {"thread_id": "1"}}
    m = Falso(Proposta=[KeyboardInterrupt(), BOA])
    g = grafo.montar("equipe", m, memoria)
    with pytest.raises(KeyboardInterrupt):
        g.invoke({"id": "X", "mensagem": MSG, "falhas": []}, lugar)
    assert g.invoke(None, lugar)["destino"] == "resposta"
    assert m.quantas("Triagem") == 1 and m.quantas("Fatos") == 1


def test_busca_traz_as_regras_de_cada_motivo():
    for motivo in grafo.NOME:
        assert {r["id"] for r in REGRAS if motivo in r["motivo"]} <= {r["id"] for r in buscar_regras(motivo)}


def test_gabarito():
    def c(*a):
        r = resposta_certa(*a)
        return r["regra"], r["valor"], r["destino"]
    assert c("defeito", 1042) == ("R1", 120, "resposta")
    assert c("defeito", 1057) == ("R2", 0, "resposta")
    assert c("arrependimento", 1063) == ("R3", 150, "resposta")
    assert c("arrependimento", 1071) == ("R4", 0, "resposta")
    assert c("atraso", 1088) == ("R5", 340, "resposta")
    assert c("atraso", 1094) == ("R6", 0, "resposta")
    assert c("produto_errado", 1102) == ("R7", 0, "resposta")
    assert c("cobranca_duplicada", 1125) == ("R9", 156, "resposta")
    assert c("defeito", 1119) == ("R1", 1890, "pessoa")
    assert c("defeito", None) == ("R0", 0, "resposta")
    assert c("defeito", 9999) == ("R16", 0, "resposta")
    assert c("dano_do_cliente", 1042) == ("R11", 0, "resposta")
    assert c("arrependimento", 1201) == ("R12", 138, "resposta")
    assert c("arrependimento", 1094) == ("R6", 0, "resposta")
    assert c("reembolso_pendente", 1219) == ("R13", 235, "resposta")
    assert c("produto_incompleto", 1257) == c("atraso", 1257) == ("R14", 90, "resposta")
    assert c("produto_incompleto", 1359) == ("R7", 0, "resposta")
    assert c("nao_esta_claro", 1141) == ("R15", 0, "resposta")
    assert c("defeito", 1238) == ("R17", 0, "resposta")
    assert c("varios_problemas", 1125) == ("R18", 0, "pessoa")
    assert c("atraso", 1102) == ("R19", 0, "pessoa")
    assert c("cobranca_duplicada", 1276) == c("cobranca_duplicada", 1283) == ("R10", 0, "resposta")
    assert c("atraso", 1201) == ("R20", 0, "resposta")


@pytest.mark.parametrize("arquivo, anteriores", [("prova60", ["teste10", "dificeis12"]), ("segunda60", ["teste10", "dificeis12", "prova60"]),
                                                  ("terceira135", ["teste10", "dificeis12", "prova60", "segunda60", "novas42"]),
                                                  ("quarta135", ["teste10", "dificeis12", "prova60", "segunda60", "novas42", "terceira135"])])
def test_provas_bem_montadas(arquivo, anteriores):
    pasta = Path(__file__).parent.parent / "casos"
    prova = json.loads((pasta / f"{arquivo}.json").read_text(encoding="utf-8"))
    antigos = [c for a in anteriores for c in json.loads((pasta / f"{a}.json").read_text(encoding="utf-8"))]
    assert len({c["id"] for c in prova}) == len({c["mensagem"] for c in prova}) == int(arquivo[-3:].lstrip("a0"))
    assert not {c["mensagem"] for c in prova} & {c["mensagem"] for c in antigos}
    assert not {c["pedido"] for c in prova if c["pedido"]} & {c["pedido"] for c in antigos}
    for c in prova:
        certa = resposta_certa(c["motivo"], c["pedido"], c["desejo"])
        assert c["pedido"] is None or grafo.numero_na_mensagem(c["pedido"], c["mensagem"])
        assert (certa["regra"] in ("R0", "R16")) == (consultar_pedido(c["pedido"]) is None)
        assert certa["decisao"] == "encaminhar" or escrever(certa, consultar_pedido(c["pedido"]))


def test_contas_da_estatistica():
    from statistics import NormalDist

    from estatistica import bonferroni, cochran, friedman, newcombe, normalidade, wilcoxon
    q, p = cochran([[1, 1, 0, 0], [1, 1, 1, 0], [1, 1, 1, 1]])
    assert (round(q, 3), round(p, 3)) == (3.0, 0.223)
    assert bonferroni([0.01, 0.5]) == [0.02, 1]
    x, p, _ = friedman([[1, 1, 1, 1], [2, 2, 2, 2], [3, 3, 3, 3]])  # ordem perfeita em 4 casos
    assert (round(x, 6), round(p, 4)) == (8, 0.0183)
    w, z, p = wilcoxon(range(1, 11))  # dez diferenças, todas para o mesmo lado
    assert (w, round(z, 3), round(p, 4)) == (0, 2.803, 0.0051)
    sino = [NormalDist().inv_cdf((i + 0.5) / 60) for i in range(60)]
    assert normalidade(sino)[1] > 0.9 and normalidade([2.718 ** v for v in sino])[1] < 0.001
    a, b = newcombe(47, 51, 47, 60)
    assert a < 4 / 60 < b
    a, b = newcombe(20, 20, 20, 60)  # versões iguais: a diferença zero fica no meio
    assert a == pytest.approx(-b) and b < 0.05


def test_tom_da_matriz_so_depende_da_quantidade():
    from estatistica import CORES, tom
    tons = [tom(CORES["certo"], q / 17) for q in range(18)]
    assert len(set(tons)) == 18 and tons[0] == CORES["certo"][0] and tons[-1] == CORES["certo"][-1]


@pytest.mark.parametrize("devia, fez, esperado", [("negar", "reembolsar", "I"), ("trocar", "reembolsar", "I"), ("pessoa", "reembolsar", "I"), ("reembolsar", "trocar", "II"),
                                                  ("reembolsar", "negar", "II"), ("negar", "pessoa", "parou"), ("negar", "negar", "certo")])
def test_tipo_de_erro_na_matriz(devia, fez, esperado):
    from estatistica import tipo
    assert tipo(devia, fez) == esperado


@pytest.mark.parametrize("campo, dias, motivo, regra", [
    ("dias_desde_a_entrega", 30, "defeito", "R1"), ("dias_desde_a_entrega", 31, "defeito", "R2"), ("dias_desde_a_entrega", 7, "arrependimento", "R3"),
    ("dias_desde_a_entrega", 8, "arrependimento", "R4"), ("dias_desde_a_entrega", 30, "produto_incompleto", "R7"), ("dias_desde_a_entrega", 31, "produto_incompleto", "R8"),
    ("dias_de_atraso", 6, "atraso", "R5"), ("dias_de_atraso", 5, "atraso", "R6"), ("dias_de_atraso", 1, "arrependimento", "R6"), ("dias_de_atraso", 0, "arrependimento", "R12")])
def test_o_ultimo_dia_do_prazo_ainda_vale(campo, dias, motivo, regra):
    pedido = {**consultar_pedido(1042), "situacao": "a_caminho" if campo == "dias_de_atraso" else "entregue", campo: dias}
    assert [r["id"] for r in REGRAS if motivo in r["motivo"] and vale(r, pedido)] == [regra]


@pytest.mark.parametrize("versao", ["sozinho", "etapas", "equipe"])
def test_dinheiro_ja_devolvido_nao_volta_de_novo(versao):
    """Mesmo que o agente das políticas escolha a regra do defeito, só a R17 chega a quem decide."""
    nega = {**BOA, "regra": "R17", "decisao": "negar", "valor": 0}
    m = Falso(Triagem={**PADRAO["Triagem"], "numero_pedido": 1251}, Proposta=nega,
              Acao=[{"acao": "buscar_regras", "busca": "defeito"}, {"acao": "consultar_pedido", "numero_pedido": 1251}])
    s = rodar(m, "Pedido 1251 com o salto solto", versao)
    dados = [d for n, d in m.chamadas if n == "Proposta"][0]
    assert '"R17"' in dados and '"R1"' not in dados
    assert s["destino"] == "resposta" and "já foi devolvido em 13/03/2026" in s["carta"]


@pytest.mark.parametrize("versao", ["etapas", "equipe"])
@pytest.mark.parametrize("motivo, pedido, regra", [("atraso", 1102, "R19"), ("varios_problemas", 1102, "R18")])
def test_regra_que_encaminha_leva_a_uma_pessoa(versao, motivo, pedido, regra):
    m = Falso(Triagem={**PADRAO["Triagem"], "numero_pedido": pedido, "motivo": motivo}, Regras={"regras": [regra]},
              Proposta={**BOA, "regra": regra, "decisao": "encaminhar", "valor": 0}, Parecer=leitura(*(["atraso"] if motivo == "atraso" else ["defeito", "atraso"])))
    s = rodar(m, f"Pedido {pedido}", versao)
    assert s["destino"] == "pessoa" and s["encaminhar"].startswith(f"regra {regra}") and s["carta"] == PARA_PESSOA and not s.get("devolucoes")
    assert m.quantas("Parecer") == (versao == "equipe" and regra == "R18")  # a R19 depende só do sistema


def test_quem_conta_que_derrubou_tem_um_problema_so():
    m = Falso(Triagem={**PADRAO["Triagem"], "motivo": "dano_do_cliente"}, Regras={"regras": ["R11"]}, Proposta={**BOA, "regra": "R11", "decisao": "negar", "valor": 0},
              Parecer=leitura("dano_do_cliente", "defeito"))
    s = rodar(m)
    assert s["destino"] == "resposta" and "depois da entrega" in s["carta"]


@pytest.mark.parametrize("votos", [MUDA, DUVIDA])
def test_dois_problemas_de_verdade_vao_para_uma_pessoa(votos):
    s = rodar(Falso(Parecer=leitura("defeito", "cobranca_duplicada"), Desempate=votos, Regras=[{"regras": ["R1"]}, {"regras": ["R18"]}],
                    Proposta=[BOA, {**BOA, "regra": "R18", "decisao": "encaminhar", "valor": 0}]))
    assert s["destino"] == "pessoa" and s["encaminhar"].startswith("regra R18")


def test_exemplos_cobrem_todas_as_regras():
    pasta = Path(__file__).parent.parent / "casos"
    casos = [c for a in ("teste10", "dificeis12", "prova60", "segunda60", "novas42") for c in json.loads((pasta / f"{a}.json").read_text(encoding="utf-8"))]
    usadas = [resposta_certa(c["motivo"], c["pedido"], c["desejo"])["regra"] for c in casos]
    assert set(usadas) == {r["id"] for r in REGRAS}
