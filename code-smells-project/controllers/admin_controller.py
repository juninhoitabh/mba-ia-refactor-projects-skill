import logging

from flask import jsonify, request

from controllers.request_parsing import exigir_objeto, exigir_textos
from models import admin_model
from models.errors import DadosInvalidosError

logger = logging.getLogger(__name__)


def resetar_banco():
    admin_model.resetar_banco()
    logger.warning("Banco de dados resetado")
    return jsonify({"mensagem": "Banco de dados resetado", "sucesso": True}), 200


def executar_query():
    sql = exigir_objeto(request.get_json()).get("sql", "")
    if not sql:
        raise DadosInvalidosError("Query não informada")
    exigir_textos(sql=sql)

    linhas = admin_model.executar_consulta(sql)
    if linhas is None:
        return jsonify({"mensagem": "Query executada", "sucesso": True}), 200
    return jsonify({"dados": [dict(linha) for linha in linhas], "sucesso": True}), 200
