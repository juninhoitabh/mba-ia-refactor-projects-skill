PRODUTO_REMOVIDO = "Desconhecido"


def produto_to_dict(produto):
    return {
        "id": produto["id"],
        "nome": produto["nome"],
        "descricao": produto["descricao"],
        "preco": produto["preco"],
        "estoque": produto["estoque"],
        "categoria": produto["categoria"],
        "ativo": produto["ativo"],
        "criado_em": produto["criado_em"],
    }


def usuario_logado_to_dict(usuario):
    return {
        "id": usuario["id"],
        "nome": usuario["nome"],
        "email": usuario["email"],
        "tipo": usuario["tipo"],
    }


def usuario_to_dict(usuario):
    return {**usuario_logado_to_dict(usuario), "criado_em": usuario["criado_em"]}


def pedido_to_dict(pedido, itens):
    return {
        "id": pedido["id"],
        "usuario_id": pedido["usuario_id"],
        "status": pedido["status"],
        "total": pedido["total"],
        "criado_em": pedido["criado_em"],
        "itens": [_item_to_dict(item) for item in itens],
    }


def _item_to_dict(item):
    return {
        "produto_id": item["produto_id"],
        "produto_nome": item["produto_nome"] if item["produto_existe"] else PRODUTO_REMOVIDO,
        "quantidade": item["quantidade"],
        "preco_unitario": item["preco_unitario"],
    }
