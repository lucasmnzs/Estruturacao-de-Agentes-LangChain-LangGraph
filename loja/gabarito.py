"""Calcula a resposta certa a partir dos fatos do caso, sem IA. Escrito separado de dados.vale, para um conferir o outro."""
from loja.dados import LIMITE, consultar_pedido


def resposta_certa(motivo, numero, desejo="reembolso"):
    if numero is None:
        return _pronta("pedir_informacao", 0, "R0")
    p = consultar_pedido(numero)
    if p is None:
        return _pronta("pedir_informacao", 0, "R16")
    total, dias, atraso = p["valor_total_do_pedido"], p["dias_desde_a_entrega"], p["dias_de_atraso"]
    if p["situacao"] == "reembolsado":
        return _pronta("negar", 0, "R17")
    if p["situacao"] == "cancelado":
        return _pronta("reembolsar", total, "R13")
    if motivo == "varios_problemas":
        return _pronta("encaminhar", 0, "R18")
    if motivo == "nao_esta_claro":
        return _pronta("pedir_informacao", 0, "R15")
    if motivo == "dano_do_cliente":
        return _pronta("negar", 0, "R11")
    if motivo == "cobranca_duplicada":
        return _pronta("reembolsar", total, "R9") if p["quantidade_de_cobrancas"] > 1 else _pronta("negar", 0, "R10")
    if p["situacao"] == "parcial":
        assert motivo in ("atraso", "produto_incompleto"), "caso mal montado: outro problema em pedido entregue em parte"
        return _pronta("reembolsar", p["valor_do_item_que_falta"], "R14")
    if motivo in ("atraso", "arrependimento") and not p["entregue"]:
        if atraso > 5:
            return _pronta("reembolsar", total, "R5")
        if atraso >= 1:
            return _pronta("negar", 0, "R6")
        return _pronta("reembolsar", total, "R12") if motivo == "arrependimento" else _pronta("negar", 0, "R20")
    if motivo == "atraso":
        return _pronta("encaminhar", 0, "R19")
    assert p["entregue"], "caso mal montado: pedido não entregue"
    if motivo == "defeito":
        if dias > 30:
            return _pronta("negar", 0, "R2")
        return _pronta("trocar", 0, "R1") if desejo == "troca" else _pronta("reembolsar", total, "R1")
    if motivo == "arrependimento":
        return _pronta("reembolsar", p["valor_do_produto"], "R3") if dias <= 7 else _pronta("negar", 0, "R4")
    if motivo in ("produto_errado", "produto_incompleto"):
        return _pronta("trocar", 0, "R7") if dias <= 30 else _pronta("negar", 0, "R8")
    raise ValueError(f"caso mal montado: {motivo} no pedido {numero}")


def _pronta(decisao, valor, regra):
    return {"decisao": decisao, "valor": float(valor), "regra": regra, "destino": "pessoa" if valor > LIMITE or decisao == "encaminhar" else "resposta"}
