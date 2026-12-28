"""O formato que cada agente é obrigado a entregar."""
from typing import Literal

from pydantic import BaseModel, Field, create_model, field_validator

from loja.dados import REGRA

Motivo = Literal["defeito", "arrependimento", "atraso", "produto_errado", "cobranca_duplicada"]
Decisao = Literal["reembolsar", "trocar", "negar", "pedir_informacao"]
# O modelo só consegue escrever um código que existe. Sem isto, ele às vezes copiava o texto da regra.
CODIGO = Field(json_schema_extra={"enum": list(REGRA)})


class Triagem(BaseModel):
    resumo: str = Field(max_length=300)
    motivo: Motivo
    numero_pedido: int | None
    desejo: Literal["reembolso", "troca", "nao_disse"]


class Fatos(BaseModel):
    fatos_importantes: str = Field(max_length=500)
    contradicao: str | None = Field(max_length=300)

    @field_validator("contradicao")
    @classmethod
    def _nulo_de_verdade(cls, v):  # o modelo às vezes escreve a palavra "null"
        return None if v and v.strip().lower() == "null" else v


class Regras(BaseModel):  # só os códigos: o texto vem do sistema, porque o modelo errava ao copiar
    regras: list[Literal[tuple(REGRA)]] = Field(min_length=1, max_length=4)


class Proposta(BaseModel):
    motivo_da_decisao: str = Field(max_length=400)
    regra: str = CODIGO
    decisao: Decisao
    valor: float = Field(ge=0)


class Parecer(BaseModel):
    """Perguntas de sim ou não. O supervisor não vê a proposta nem o motivo escolhido; o código compara depois."""
    problema: str = Field(max_length=200)
    comprou: str = Field(max_length=100)
    recebeu: str = Field(max_length=100)
    recebeu_outra_coisa: bool
    estragado_ou_nao_funciona: bool
    ainda_nao_chegou: bool
    cobrado_mais_de_uma_vez: bool
    so_mudou_de_ideia: bool

    def veio_o_mesmo(self):
        """Dizer que veio outra coisa e descrever o mesmo produto é contradição: "monitor" e "monitor com faixa preta"."""
        comprou, recebeu = self.comprou.strip().lower(), self.recebeu.strip().lower()
        return recebeu in ("", "nada") or recebeu.startswith(comprou)


def acao(opcoes):
    """Um passo do agente sozinho: usar uma ferramenta que ainda não usou ou terminar."""
    return create_model("Acao", acao=(Literal[tuple(opcoes)], ...), numero_pedido=(int | None, None), busca=(str | None, None),
                        proposta=(Proposta | None, None))
