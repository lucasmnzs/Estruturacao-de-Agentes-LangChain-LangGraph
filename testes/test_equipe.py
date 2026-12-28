"""Provoca as falhas de propósito, com um modelo de mentira. Não usa IA e roda em segundos."""
import json
import sys
from pathlib import Path

import pytest

sys.path.insert(0, str(Path(__file__).parent.parent))
from langgraph.checkpoint.memory import InMemorySaver

from equipe import grafo, registro
from loja.cartas import PARA_PESSOA, escrever
from loja.dados import _PEDIDOS, REGRAS, buscar_regras, consultar_pedido, vale
from loja.gabarito import resposta_certa

MSG = "Meu fone do pedido 1042 chegou quebrado, quero o dinheiro de volta."
BOA = {"motivo_da_decisao": "3 dias", "regra": "R1", "decisao": "reembolsar", "valor": 120}
def leitura(*vistos):
    """O que o supervisor entendeu da mensagem."""
    return {"problema": "x", "comprou": "x", "recebeu": "y", **{p: m in vistos for m, p in grafo.PERGUNTA.items()}}


PADRAO = {
    "Triagem": {"resumo": "fone quebrado", "motivo": "defeito", "numero_pedido": 1042, "desejo": "reembolso"},
    "Fatos": {"fatos_importantes": "3 dias", "contradicao": None},
    "Regras": {"regras": ["R1"]},
    "Proposta": BOA,
    "Parecer": leitura("defeito"),
}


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
        for d in ("reembolsar", "trocar", "negar"):
            carta = escrever({"regra": r["id"], "decisao": d, "valor": 1234.5}, p)
            assert (carta is not None) == (d in r["decisao"])
            assert carta is None or d != "reembolsar" or "R$ 1.234,50" in carta


@pytest.mark.parametrize("versao", ["sozinho", "etapas"])
def test_combinacao_sem_carta_vai_para_pessoa(versao):
    ruim = {**BOA, "decisao": "negar", "valor": 0}
    s = rodar(Falso(Proposta=ruim, Acao=[{"acao": "buscar_regras", "busca": "defeito"}, {"acao": "consultar_pedido", "numero_pedido": 1042}]), versao=versao)
    assert s["destino"] == "pessoa" and s["carta"] == PARA_PESSOA


def test_no_maximo_duas_devolucoes():
    m = Falso(Proposta={**BOA, "valor": 100})
    s = rodar(m)
    assert s["destino"] == "pessoa" and s["devolucoes"] == 2 and m.quantas("Proposta") == 3


def test_supervisor_devolve_ao_coordenador_e_o_caso_e_refeito():
    m = Falso(Triagem=[{**PADRAO["Triagem"], "motivo": "produto_errado"}, PADRAO["Triagem"]], Regras=[{"regras": ["R7"]}, {"regras": ["R1"]}],
              Proposta=[{**BOA, "regra": "R7", "decisao": "trocar", "valor": 0}, BOA])
    s = rodar(m)
    assert s["destino"] == "resposta" and s["proposta"]["regra"] == "R1" and s["devolucoes"] == 1
    segunda = [d for n, d in m.chamadas if n == "Triagem"][1]
    assert "parece ser defeito, e não produto errado" in segunda


def test_se_coordenador_e_supervisor_insistem_uma_pessoa_decide():
    m = Falso(Parecer=leitura("arrependimento"))
    s = rodar(m)
    assert s["destino"] == "pessoa" and s["devolucoes"] == 1 and m.quantas("Triagem") == 2


@pytest.mark.parametrize("vistos", [(), ("atraso", "arrependimento"), ("defeito", "arrependimento")])
def test_supervisor_em_duvida_passa_para_uma_pessoa(vistos):
    s = rodar(Falso(Parecer=leitura(*vistos)))
    assert s["destino"] == "pessoa" and "não teve certeza" in s["encaminhar"]


@pytest.mark.parametrize("recebeu, destino", [("caneca", "resposta"), ("Monitor com faixa preta", "pessoa"), ("nada", "pessoa")])
def test_supervisor_que_se_contradiz_nao_aprova(recebeu, destino):
    m = Falso(Triagem={**PADRAO["Triagem"], "motivo": "produto_errado"}, Regras={"regras": ["R7"]}, Proposta={**BOA, "regra": "R7", "decisao": "trocar", "valor": 0},
              Parecer={**leitura("produto_errado"), "comprou": "monitor", "recebeu": recebeu})
    assert rodar(m)["destino"] == destino


def test_valor_com_frete_onde_nao_cabe_e_barrado():
    p = consultar_pedido(1063)
    assert "150.0" in grafo.checar({"regra": "R3", "decisao": "reembolsar", "valor": 168}, p)
    assert grafo.checar({"regra": "R3", "decisao": "reembolsar", "valor": 150}, p) is None


def test_devolucoes_somam_codigo_e_supervisor():
    m = Falso(Proposta=[{**BOA, "valor": 9999}, BOA], Parecer=[leitura("arrependimento"), leitura("defeito")])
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
        for motivo in {r["motivo"] for r in REGRAS} - {"qualquer"}:
            validas = [r["id"] for r in REGRAS if r["motivo"] == motivo and vale(r, p)]
            if motivo != "cobranca_duplicada" and p["entregue"] == (motivo == "atraso"):
                assert validas == []
            else:
                assert validas == [resposta_certa(motivo, n)["regra"]]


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
    for motivo in {r["motivo"] for r in REGRAS} - {"qualquer"}:
        assert {r["id"] for r in REGRAS if r["motivo"] == motivo} <= {r["id"] for r in buscar_regras(motivo)}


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


@pytest.mark.parametrize("arquivo, anteriores", [("prova60", ["teste10", "dificeis12"]), ("segunda60", ["teste10", "dificeis12", "prova60"])])
def test_provas_bem_montadas(arquivo, anteriores):
    pasta = Path(__file__).parent.parent / "casos"
    prova = json.loads((pasta / f"{arquivo}.json").read_text(encoding="utf-8"))
    antigos = [c for a in anteriores for c in json.loads((pasta / f"{a}.json").read_text(encoding="utf-8"))]
    assert len({c["id"] for c in prova}) == len({c["mensagem"] for c in prova}) == 60
    assert not {c["mensagem"] for c in prova} & {c["mensagem"] for c in antigos}
    assert not {c["pedido"] for c in prova if c["pedido"]} & {c["pedido"] for c in antigos}
    for c in prova:
        certa = resposta_certa(c["motivo"], c["pedido"], c["desejo"])
        assert c["pedido"] is None or grafo.numero_na_mensagem(c["pedido"], c["mensagem"])
        assert (certa["regra"] == "R0") == (consultar_pedido(c["pedido"]) is None)
        assert certa["regra"] == "R0" or escrever(certa, consultar_pedido(c["pedido"]))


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
