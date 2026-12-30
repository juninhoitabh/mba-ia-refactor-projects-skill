from flask import request
from werkzeug.exceptions import BadRequest, UnsupportedMediaType

from models.errors import DadosInvalidosError

MENSAGEM_DADOS_INVALIDOS = "Dados inválidos"


def ler_json():
    try:
        return request.get_json()
    except (BadRequest, UnsupportedMediaType):
        raise DadosInvalidosError(MENSAGEM_DADOS_INVALIDOS) from None


def exigir_objeto(dados):
    if not isinstance(dados, dict):
        raise DadosInvalidosError(MENSAGEM_DADOS_INVALIDOS)
    return dados


def ler_objeto_preenchido():
    dados = exigir_objeto(ler_json())
    if not dados:
        raise DadosInvalidosError(MENSAGEM_DADOS_INVALIDOS)
    return dados


def exigir_textos(**campos):
    for campo, valor in campos.items():
        if not isinstance(valor, str):
            raise DadosInvalidosError(f"{campo} deve ser texto")
