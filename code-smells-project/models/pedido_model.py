import math

from database.connection import get_db
from models import produto_model
from models.errors import DadosInvalidosError, PedidoRecusadoError

STATUS_PENDENTE = "pendente"
STATUS_APROVADO = "aprovado"
STATUS_CANCELADO = "cancelado"
STATUS_VALIDOS = (STATUS_PENDENTE, STATUS_APROVADO, "enviado", "entregue", STATUS_CANCELADO)


def criar(usuario_id, itens):
    linhas, total = _conferir_itens(itens)
    usuario_id = _ler_id(usuario_id, "usuario_id")
    quantidades = _somar_por_produto(linhas)

    db = get_db()
    with db:
        pedido_id = db.execute(
            "INSERT INTO pedidos (usuario_id, status, total) VALUES (?, ?, ?)",
            (usuario_id, STATUS_PENDENTE, total),
        ).lastrowid
        for produto, quantidade in linhas:
            db.execute(
                "INSERT INTO itens_pedido (pedido_id, produto_id, quantidade, preco_unitario) VALUES (?, ?, ?, ?)",
                (pedido_id, produto["id"], quantidade, produto["preco"]),
            )
        for produto, quantidade in quantidades:
            _baixar_estoque(db, produto, quantidade)

    return {"pedido_id": pedido_id, "total": total}


def _conferir_itens(itens):
    linhas = []
    total = 0
    for item in itens:
        if not isinstance(item, dict):
            raise DadosInvalidosError("Item inválido")
        produto = produto_model.buscar_por_id(_ler_id(item.get("produto_id"), "produto_id"))
        if produto is None:
            raise PedidoRecusadoError(f"Produto {item['produto_id']} não encontrado")

        quantidade = item.get("quantidade")
        if not isinstance(quantidade, (int, float)) or quantidade != quantidade:
            raise DadosInvalidosError("quantidade inválida")
        if produto["estoque"] < quantidade:
            raise _estoque_insuficiente(produto)
        total += produto["preco"] * quantidade
        linhas.append((produto, quantidade))

    if not math.isfinite(total):
        raise DadosInvalidosError("quantidade inválida")
    return linhas, total


def _ler_id(valor, campo):
    """Aceita números e textos numéricos."""
    if isinstance(valor, str):
        valor = _ler_numero(valor, campo)
    if not isinstance(valor, (int, float)) or valor in (math.inf, -math.inf) or valor != valor:
        raise DadosInvalidosError(f"{campo} inválido")
    return valor


def _ler_numero(texto, campo):
    # int vem antes porque float perde precisão acima de 2**53.
    for tipo in (int, float):
        try:
            return tipo(texto)
        except ValueError:
            continue
    raise DadosInvalidosError(f"{campo} inválido")


def _somar_por_produto(linhas):
    somas = {}
    for produto, quantidade in linhas:
        _, soma = somas.get(produto["id"], (produto, 0))
        somas[produto["id"]] = (produto, soma + quantidade)
    return list(somas.values())


def _baixar_estoque(db, produto, quantidade):
    baixa = db.execute(
        "UPDATE produtos SET estoque = estoque - ? WHERE id = ? AND estoque >= ?",
        (quantidade, produto["id"], quantidade),
    )
    if baixa.rowcount == 0:
        raise _estoque_insuficiente(produto)


def _estoque_insuficiente(produto):
    return PedidoRecusadoError(f"Estoque insuficiente para {produto['nome']}")


def listar():
    return _listar_com_itens()


def listar_por_usuario(usuario_id):
    return _listar_com_itens("WHERE pedidos.usuario_id = ?", (usuario_id,))


def _listar_com_itens(filtro="", valores=()):
    """Devolve pares (pedido, itens) com uma única consulta."""
    linhas = get_db().execute(
        f"""
        SELECT pedidos.*,
               itens_pedido.id AS item_id,
               itens_pedido.produto_id,
               itens_pedido.quantidade,
               itens_pedido.preco_unitario,
               produtos.id IS NOT NULL AS produto_existe,
               produtos.nome AS produto_nome
        FROM pedidos
        LEFT JOIN itens_pedido ON itens_pedido.pedido_id = pedidos.id
        LEFT JOIN produtos ON produtos.id = itens_pedido.produto_id
        {filtro}
        ORDER BY pedidos.id, itens_pedido.id
        """,
        valores,
    )
    pedidos = {}
    for linha in linhas:
        _, itens = pedidos.setdefault(linha["id"], (linha, []))
        if linha["item_id"] is not None:
            itens.append(linha)
    return list(pedidos.values())


def atualizar_status(pedido_id, novo_status):
    db = get_db()
    with db:
        db.execute("UPDATE pedidos SET status = ? WHERE id = ?", (novo_status, pedido_id))
