from flask import jsonify

from controllers.request_parsing import exigir_objeto, ler_json, ler_objeto_preenchido
from models import pedido_model
from models.errors import DadosInvalidosError
from services import notificacao_service
from views.serializers import pedido_to_dict


def criar_pedido():
    dados = ler_objeto_preenchido()
    usuario_id = dados.get("usuario_id")
    itens = dados.get("itens", [])
    if not usuario_id:
        raise DadosInvalidosError("Usuario ID é obrigatório")
    if not itens:
        raise DadosInvalidosError("Pedido deve ter pelo menos 1 item")
    if not isinstance(itens, list):
        raise DadosInvalidosError("itens deve ser uma lista")

    pedido = pedido_model.criar(usuario_id, itens)
    notificacao_service.notificar_pedido_criado(pedido["pedido_id"], usuario_id)
    return jsonify({"dados": pedido, "sucesso": True, "mensagem": "Pedido criado com sucesso"}), 201


def listar_todos_pedidos():
    return _responder_pedidos(pedido_model.listar())


def listar_pedidos_usuario(usuario_id):
    return _responder_pedidos(pedido_model.listar_por_usuario(usuario_id))


def _responder_pedidos(pedidos):
    return jsonify({"dados": [pedido_to_dict(pedido, itens) for pedido, itens in pedidos], "sucesso": True}), 200


def atualizar_status_pedido(pedido_id):
    novo_status = exigir_objeto(ler_json()).get("status", "")
    if novo_status not in pedido_model.STATUS_VALIDOS:
        raise DadosInvalidosError("Status inválido")

    pedido_model.atualizar_status(pedido_id, novo_status)
    notificacao_service.notificar_mudanca_status(pedido_id, novo_status)
    return jsonify({"sucesso": True, "mensagem": "Status atualizado"}), 200
