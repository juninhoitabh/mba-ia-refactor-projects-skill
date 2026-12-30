from werkzeug.security import check_password_hash, generate_password_hash

from database.connection import get_db


def listar():
    return get_db().execute("SELECT id, nome, email, tipo, criado_em FROM usuarios").fetchall()


def buscar_por_id(usuario_id):
    return get_db().execute(
        "SELECT id, nome, email, tipo, criado_em FROM usuarios WHERE id = ?", (usuario_id,)
    ).fetchone()


def criar(nome, email, senha):
    db = get_db()
    with db:
        return db.execute(
            "INSERT INTO usuarios (nome, email, senha) VALUES (?, ?, ?)",
            (nome, email, generate_password_hash(senha)),
        ).lastrowid


def autenticar(email, senha):
    # O email não é único: a senha decide qual das contas está entrando.
    contas = get_db().execute(
        "SELECT * FROM usuarios WHERE email = ? AND typeof(senha) = 'text' ORDER BY id", (email,)
    ).fetchall()
    for conta in contas:
        if check_password_hash(conta["senha"], senha):
            return conta
    return None
