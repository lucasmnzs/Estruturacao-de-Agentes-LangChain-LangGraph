"""Calcula a resposta certa a partir dos fatos do caso, sem IA."""
from loja.dados import LIMITE, consultar_pedido


def resposta_certa(motivo, numero, desejo="reembolso"):
    p = consultar_pedido(numero)
    if p is None:
        return _pronta("pedir_informacao", 0, "R0")
    total, dias = p["valor_total_do_pedido"], p["dias_desde_a_entrega"]
    if motivo == "atraso":
        assert not p["entregue"], "caso mal montado: pedido já entregue"
        return _pronta("reembolsar", total, "R5") if p["dias_de_atraso"] > 5 else _pronta("negar", 0, "R6")
    if motivo == "cobranca_duplicada":
        return _pronta("reembolsar", total, "R9") if p["quantidade_de_cobrancas"] > 1 else _pronta("negar", 0, "R10")
    assert p["entregue"], "caso mal montado: pedido não entregue"
    if motivo == "defeito":
        if dias > 30:
            return _pronta("negar", 0, "R2")
        return _pronta("trocar", 0, "R1") if desejo == "troca" else _pronta("reembolsar", total, "R1")
    if motivo == "arrependimento":
        return _pronta("reembolsar", p["valor_do_produto"], "R3") if dias <= 7 else _pronta("negar", 0, "R4")
    if motivo == "produto_errado":
        return _pronta("trocar", 0, "R7") if dias <= 30 else _pronta("negar", 0, "R8")
    raise ValueError(motivo)


def _pronta(decisao, valor, regra):
    return {"decisao": decisao, "valor": float(valor), "regra": regra, "destino": "pessoa" if valor > LIMITE else "resposta"}
