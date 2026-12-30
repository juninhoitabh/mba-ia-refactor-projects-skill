import logging

from flask import jsonify

from controllers.request_parsing import exigir_objeto, exigir_textos, ler_json, ler_objeto_preenchido
from models import usuario_model
from models.errors import DadosInvalidosError
from views.serializers import usuario_logado_to_dict, usuario_to_dict

logger = logging.getLogger(__name__)


def listar_usuarios():
    usuarios = usuario_model.listar()
    return jsonify({"dados": [usuario_to_dict(usuario) for usuario in usuarios], "sucesso": True}), 200


def buscar_usuario(usuario_id):
    usuario = usuario_model.buscar_por_id(usuario_id)
    if usuario is None:
        return jsonify({"erro": "Usuário não encontrado"}), 404
    return jsonify({"dados": usuario_to_dict(usuario), "sucesso": True}), 200


def criar_usuario():
    dados = ler_objeto_preenchido()
    nome = dados.get("nome", "")
    email = dados.get("email", "")
    senha = dados.get("senha", "")
    if not nome or not email or not senha:
        raise DadosInvalidosError("Nome, email e senha são obrigatórios")
    exigir_textos(nome=nome, email=email, senha=senha)

    usuario_id = usuario_model.criar(nome, email, senha)
    logger.info("Usuário criado com ID: %s", usuario_id)
    return jsonify({"dados": {"id": usuario_id}, "sucesso": True}), 201


def login():
    dados = exigir_objeto(ler_json())
    email = dados.get("email", "")
    senha = dados.get("senha", "")
    if not email or not senha:
        raise DadosInvalidosError("Email e senha são obrigatórios")
    exigir_textos(email=email, senha=senha)

    usuario = usuario_model.autenticar(email, senha)
    if usuario is None:
        logger.warning("Login falhou")
        return jsonify({"erro": "Email ou senha inválidos", "sucesso": False}), 401
    logger.info("Login bem-sucedido: usuário %s", usuario["id"])
    return jsonify({"dados": usuario_logado_to_dict(usuario), "sucesso": True, "mensagem": "Login OK"}), 200
