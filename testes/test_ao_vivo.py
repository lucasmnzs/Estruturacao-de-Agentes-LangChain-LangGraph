"""A loja ao vivo, com um modelo de mentira. Roda em segundos."""
import json
import threading
import time
import urllib.error
import urllib.request

import pytest

from equipe import registro
from tela import ao_vivo
from tela.ao_vivo import PEDIDOS, Atendimento, Recusa, criar_servidor, descrever
from testes.test_equipe import MUDA, Falso, leitura

TEXTO = "Meu fone chegou quebrado, quero o dinheiro de volta."


@pytest.fixture(autouse=True)
def pasta(tmp_path, monkeypatch):
    monkeypatch.setattr(registro, "PASTA", tmp_path)
    return tmp_path


def esperar(a, id):
    for _ in range(500):
        d = a.ver(id)
        if d["fim"]:
            return d
        time.sleep(.01)
    raise AssertionError("não terminou")


def test_atende_mostra_os_passos_e_apaga_a_mensagem(pasta):
    a = Atendimento(Falso())
    inicio = a.comecar(TEXTO, 1042)
    assert inicio["mensagem"].endswith("(Pedido 1042)")
    d = esperar(a, inicio["id"])
    assert {p["agente"] for p in d["passos"]} == {"coordenador", "pedidos", "politicas", "atendente", "checagem", "supervisor", "final"}
    assert d["passos"][-1]["destino"] == "resposta" and "R$ 120,00" in d["passos"][-1]["carta"] and d["regra"].startswith("R1: ")
    assert d["erro"] is None and d["andando"] == [] and list(pasta.iterdir()) == []


def test_numero_ja_escrito_nao_se_repete():
    a = Atendimento(Falso())
    texto = "O fone do pedido 1042 veio quebrado."
    inicio = a.comecar(texto, 1042)
    assert inicio["mensagem"] == texto
    esperar(a, inicio["id"])


def test_supervisor_que_discorda_aparece_devolvendo():
    a = Atendimento(Falso(Parecer=leitura("arrependimento"), Desempate=MUDA))
    d = esperar(a, a.comecar(TEXTO, 1042)["id"])
    assert [p["agente"] for p in d["passos"] if p.get("devolveu")] == ["supervisor"]


class Lento(Falso):
    """Só responde quando o teste deixa."""
    def __init__(self):
        super().__init__()
        self.pode = threading.Event()

    def gerar(self, *a):
        self.pode.wait(5)
        return super().gerar(*a)


class DesempateLento(Falso):
    def __init__(self):
        super().__init__(Parecer=leitura("arrependimento"), Desempate=MUDA)
        self.chegou, self.pode = threading.Event(), threading.Event()

    def gerar(self, instrucao, dados, ficha):
        if ficha.__name__ == "Desempate":
            self.chegou.set()
            self.pode.wait(5)
        return super().gerar(instrucao, dados, ficha)


def test_no_desempate_quem_aparece_trabalhando_e_o_coordenador():
    modelo = DesempateLento()
    a = Atendimento(modelo)
    id = a.comecar(TEXTO, 1042)["id"]
    assert modelo.chegou.wait(5)
    d = a.ver(id)
    modelo.pode.set()
    assert d["andando"] == ["coordenador"] and [p["agente"] for p in d["passos"][-2:]] == ["checagem", "supervisor"]
    esperar(a, id)


def test_mostra_quem_esta_trabalhando_e_atende_um_por_vez():
    modelo = Lento()
    a = Atendimento(modelo)
    id = a.comecar(TEXTO, 1042)["id"]
    for _ in range(200):
        if a.ver(id)["andando"]:
            break
        time.sleep(.01)
    assert a.ver(id)["andando"] == ["coordenador"]
    with pytest.raises(Recusa) as e:
        a.comecar(TEXTO, 1042)
    assert e.value.codigo == 409
    modelo.pode.set()
    esperar(a, id)
    esperar(a, a.comecar(TEXTO, 1042)["id"])  # depois de terminar, aceita outra


@pytest.mark.parametrize("mensagem, numero", [("oi", 1042), ("   ", 1042), ("x" * 601, 1042), (None, 1042), (TEXTO, 9999), (TEXTO, "1042")])
def test_recusa_entrada_ruim(mensagem, numero):
    with pytest.raises(Recusa):
        Atendimento(Falso()).comecar(mensagem, numero)


def test_ollama_desligado_avisa_e_nao_trava(monkeypatch):
    monkeypatch.setattr(ao_vivo, "ENDERECO", "http://127.0.0.1:1")
    a = Atendimento(Falso(), lambda: ao_vivo.conferir_ollama("qwen3:4b"))
    for _ in range(2):
        with pytest.raises(Recusa, match="Ollama não está ligado"):
            a.comecar(TEXTO, 1042)


def test_pedidos_da_lista_existem():
    assert all(descrever(n)["texto"] for n in PEDIDOS)


@pytest.fixture
def endereco():
    servidor = criar_servidor(Atendimento(Falso()), 0)
    threading.Thread(target=servidor.serve_forever, daemon=True).start()
    yield f"http://127.0.0.1:{servidor.server_port}"
    servidor.shutdown()
    servidor.server_close()


def codigo(url, corpo=None, **cabecalhos):
    try:
        return urllib.request.urlopen(urllib.request.Request(url, corpo, cabecalhos), timeout=5).status
    except urllib.error.HTTPError as e:
        return e.code


def test_so_a_propria_pagina_usa_o_programa(endereco):
    corpo, tipo = json.dumps({"mensagem": TEXTO, "numero": 1042}).encode(), {"Content-Type": "application/json"}
    assert codigo(endereco + "/") == codigo(endereco + "/api/pedidos") == 200
    assert codigo(endereco + "/api/pedidos", Host="outro-site.com") == 403
    assert codigo(endereco + "/api/atender", corpo, Origin="https://outro-site.com", **tipo) == 403
    assert codigo(endereco + "/api/atender", b"nada", **tipo) == 400
    assert codigo(endereco + "/api/atender", b" " * 10_001, **tipo) == 413
    assert codigo(endereco + "/../rodar.py") == codigo(endereco + "/registros/") == 404
    assert codigo(endereco + "/api/atender", corpo, Origin=endereco, **tipo) == 200


def test_nao_abre_duas_lojas_na_mesma_porta():
    primeira = ao_vivo.criar_servidor(None, 0)
    try:
        with pytest.raises(OSError):
            ao_vivo.criar_servidor(None, primeira.server_address[1])
    finally:
        primeira.server_close()


def test_termina_e_apaga_mesmo_com_a_pagina_lendo(tmp_path):
    arquivo = tmp_path / "caso.jsonl"
    arquivo.write_text("{}\n", encoding="utf-8")
    leitor = arquivo.open(encoding="utf-8")
    threading.Timer(.2, leitor.close).start()
    Atendimento._apagar(arquivo)
    assert not arquivo.exists() and Atendimento._ler(arquivo) == []
