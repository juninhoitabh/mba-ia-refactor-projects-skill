from database.connection import get_db

CATEGORIAS_VALIDAS = ["informatica", "moveis", "vestuario", "geral", "eletronicos", "livros"]
CATEGORIA_PADRAO = "geral"
NOME_TAMANHO_MINIMO = 2
NOME_TAMANHO_MAXIMO = 200


def listar():
    return get_db().execute("SELECT * FROM produtos").fetchall()


def buscar_por_id(produto_id):
    return get_db().execute("SELECT * FROM produtos WHERE id = ?", (produto_id,)).fetchone()


def pesquisar(termo, categoria, preco_min, preco_max):
    filtros, valores = [], []
    if termo:
        filtros.append("(nome LIKE ? OR descricao LIKE ?)")
        valores += [f"%{termo}%", f"%{termo}%"]
    if categoria:
        filtros.append("categoria = ?")
        valores.append(categoria)
    if preco_min:
        filtros.append("preco >= ?")
        valores.append(preco_min)
    if preco_max:
        filtros.append("preco <= ?")
        valores.append(preco_max)

    where = f" WHERE {' AND '.join(filtros)}" if filtros else ""
    return get_db().execute(f"SELECT * FROM produtos{where}", valores).fetchall()


def criar(nome, descricao, preco, estoque, categoria):
    db = get_db()
    with db:
        return db.execute(
            "INSERT INTO produtos (nome, descricao, preco, estoque, categoria) VALUES (?, ?, ?, ?, ?)",
            (nome, descricao, preco, estoque, categoria),
        ).lastrowid


def atualizar(produto_id, nome, descricao, preco, estoque, categoria):
    db = get_db()
    with db:
        db.execute(
            "UPDATE produtos SET nome = ?, descricao = ?, preco = ?, estoque = ?, categoria = ? WHERE id = ?",
            (nome, descricao, preco, estoque, categoria, produto_id),
        )


def deletar(produto_id):
    """Devolve False quando o produto não existe."""
    db = get_db()
    with db:
        return db.execute("DELETE FROM produtos WHERE id = ?", (produto_id,)).rowcount > 0
