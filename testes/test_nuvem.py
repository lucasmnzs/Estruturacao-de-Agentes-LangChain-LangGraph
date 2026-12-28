"""A versão da nuvem é JavaScript. Estes testes precisam do Node; sem ele, são pulados."""
import json
import shutil
import subprocess

import pytest

from nuvem import exportar
from tela.gerar import RAIZ

NODE = shutil.which("node")
precisa_do_node = pytest.mark.skipif(not NODE, reason="o Node não está instalado")


def rodar(arquivo):
    r = subprocess.run([NODE, RAIZ / "testes" / arquivo], capture_output=True, text=True, encoding="utf-8", timeout=60)
    assert r.returncode == 0, r.stderr[-3000:]
    return r.stdout.strip().splitlines()[-1]


def test_os_dados_vieram_do_python():
    assert exportar.SAIDA.read_text(encoding="utf-8") == exportar.texto()


@precisa_do_node
def test_a_nuvem_refaz_a_quarta_prova_igual_ao_python():
    r = json.loads(rodar("nuvem_igual.mjs"))
    assert r["casos"] == 135 and r["perguntas"] == 695 and r["diferentes"] == []


@precisa_do_node
def test_limites_e_avisos_do_servidor():
    assert rodar("nuvem_servidor.mjs") == "ok"
