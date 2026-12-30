from controllers import (
    admin_controller,
    pedido_controller,
    produto_controller,
    relatorio_controller,
    sistema_controller,
    usuario_controller,
)
from middlewares.admin_auth import require_admin


def register_routes(app):
    app.get("/")(sistema_controller.index)
    app.get("/health")(sistema_controller.health_check)
    app.post("/admin/reset-db")(require_admin(admin_controller.resetar_banco))
    app.post("/admin/query")(require_admin(admin_controller.executar_query))

    app.get("/produtos")(produto_controller.listar_produtos)
    app.get("/produtos/busca")(produto_controller.buscar_produtos)
    app.get("/produtos/<int:produto_id>")(produto_controller.buscar_produto)
    app.post("/produtos")(produto_controller.criar_produto)
    app.put("/produtos/<int:produto_id>")(produto_controller.atualizar_produto)
    app.delete("/produtos/<int:produto_id>")(produto_controller.deletar_produto)

    app.get("/usuarios")(usuario_controller.listar_usuarios)
    app.get("/usuarios/<int:usuario_id>")(usuario_controller.buscar_usuario)
    app.post("/usuarios")(usuario_controller.criar_usuario)
    app.post("/login")(usuario_controller.login)

    app.post("/pedidos")(pedido_controller.criar_pedido)
    app.get("/pedidos")(pedido_controller.listar_todos_pedidos)
    app.get("/pedidos/usuario/<int:usuario_id>")(pedido_controller.listar_pedidos_usuario)
    app.put("/pedidos/<int:pedido_id>/status")(pedido_controller.atualizar_status_pedido)

    app.get("/relatorios/vendas")(relatorio_controller.relatorio_vendas)
