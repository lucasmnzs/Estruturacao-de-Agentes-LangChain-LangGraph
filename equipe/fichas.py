"""O formato que cada agente é obrigado a entregar."""
from typing import Literal

from pydantic import BaseModel, Field, create_model, field_validator

from loja.dados import REGRA

Motivo = Literal["defeito", "dano_do_cliente", "arrependimento", "atraso", "produto_errado", "produto_incompleto", "cobranca_duplicada",
                 "reembolso_pendente", "varios_problemas", "nao_esta_claro"]
Decisao = Literal["reembolsar", "trocar", "negar", "pedir_informacao", "encaminhar"]
# O modelo só consegue escrever um código que existe. Sem isto, ele às vezes copiava o texto da regra.
CODIGO = Field(json_schema_extra={"enum": list(REGRA)})


class Triagem(BaseModel):
    resumo: str = Field(max_length=300)
    motivo: Motivo
    numero_pedido: int | None
    desejo: Literal["reembolso", "troca", "nao_disse"]


def triagem(motivos):
    """A mesma ficha, só com os motivos que combinam com o pedido."""
    return create_model("Triagem", __base__=Triagem, motivo=(Literal[tuple(motivos)], ...))


class Fatos(BaseModel):
    fatos_importantes: str = Field(max_length=500)
    contradicao: str | None = Field(max_length=300)

    @field_validator("contradicao")
    @classmethod
    def _nulo_de_verdade(cls, v):  # o modelo às vezes escreve a palavra "null"
        return None if v and v.strip().lower() == "null" else v


class Regras(BaseModel):  # só os códigos: o texto vem do sistema, porque o modelo errava ao copiar
    regras: list[Literal[tuple(REGRA)]] = Field(min_length=1, max_length=8)


class Proposta(BaseModel):
    motivo_da_decisao: str = Field(max_length=400)
    regra: str = CODIGO
    decisao: Decisao
    valor: float = Field(ge=0)


Causa = Literal["produto_com_defeito", "cliente_estragou", "loja_mandou_outra_coisa", "faltou_uma_parte", "nao_recebeu", "cobranca_repetida",
                "cancelou_antes_e_o_dinheiro_nao_voltou", "cliente_nao_quer_mais", "nao_conta_o_que_aconteceu"]


class Achado(BaseModel):
    trecho: str = Field(max_length=200)  # vem antes da causa: primeiro a prova, depois a conclusão
    causa: Causa


class Desempate(BaseModel):
    por_que: str = Field(max_length=200)
    leitura: Literal["A", "B"]


class Parecer(BaseModel):
    """A segunda leitura. O supervisor não vê a proposta nem o motivo escolhido; o código compara depois."""
    problema: str = Field(max_length=200)
    comprou: str = Field(max_length=100)
    recebeu: str = Field(max_length=100)
    achados: list[Achado] = Field(min_length=1, max_length=2)

    def veio_o_mesmo(self):
        """Dizer que veio outra coisa e descrever o mesmo produto é contradição: "monitor" e "monitor com faixa preta"."""
        comprou, recebeu = self.comprou.strip().lower(), self.recebeu.strip().lower()
        return recebeu in ("", "nada") or recebeu.startswith(comprou)


def acao(opcoes):
    """Um passo do agente sozinho: usar uma ferramenta que ainda não usou ou terminar."""
    return create_model("Acao", acao=(Literal[tuple(opcoes)], ...), numero_pedido=(int | None, None), busca=(str | None, None),
                        proposta=(Proposta | None, None))
