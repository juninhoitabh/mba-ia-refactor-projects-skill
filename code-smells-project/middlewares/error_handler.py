from flask import jsonify
from werkzeug.exceptions import HTTPException

from models.errors import MENSAGEM_ERRO_INTERNO, DadosInvalidosError, PedidoRecusadoError


def register_error_handlers(app):
    @app.errorhandler(DadosInvalidosError)
    def handle_dados_invalidos(error):
        return jsonify({"erro": str(error)}), 400

    @app.errorhandler(PedidoRecusadoError)
    def handle_pedido_recusado(error):
        return jsonify({"erro": str(error), "sucesso": False}), 400

    @app.errorhandler(HTTPException)
    def handle_http_error(error):
        return error

    @app.errorhandler(Exception)
    def handle_unexpected_error(_error):
        app.logger.exception("Erro não tratado")
        return jsonify({"erro": MENSAGEM_ERRO_INTERNO}), 500
