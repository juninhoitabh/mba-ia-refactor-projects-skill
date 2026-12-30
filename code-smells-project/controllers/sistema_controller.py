import logging
from pathlib import Path

from flask import current_app, jsonify

from config.settings import AMBIENTE, VERSAO_API
from models import sistema_model
from models.errors import MENSAGEM_ERRO_INTERNO

logger = logging.getLogger(__name__)


def index():
    return jsonify({
        "mensagem": "Bem-vindo à API da Loja",
        "versao": VERSAO_API,
        "endpoints": {
            "produtos": "/produtos",
            "usuarios": "/usuarios",
            "pedidos": "/pedidos",
            "login": "/login",
            "relatorios": "/relatorios/vendas",
            "health": "/health",
        },
    })


def health_check():
    try:
        contagens = sistema_model.contar_registros()
    except Exception:  # o corpo de erro desta rota difere do tratador central
        logger.exception("Health check falhou")
        return jsonify({"status": "erro", "detalhes": MENSAGEM_ERRO_INTERNO}), 500
    return jsonify({
        "status": "ok",
        "database": "connected",
        "counts": dict(contagens),
        "versao": VERSAO_API,
        "ambiente": AMBIENTE,
        "db_path": Path(current_app.config["DATABASE_PATH"]).name,
        "debug": current_app.debug,
    }), 200
