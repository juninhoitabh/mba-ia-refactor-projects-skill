import sqlite3
from contextlib import closing

from database.connection import abrir_somente_leitura, get_db
from models.errors import DadosInvalidosError


def resetar_banco():
    db = get_db()
    with db:
        db.execute("DELETE FROM itens_pedido")
        db.execute("DELETE FROM pedidos")
        db.execute("DELETE FROM produtos")
        db.execute("DELETE FROM usuarios")


def executar_consulta(sql):
    """Devolve as linhas de um SELECT, ou None para os demais comandos."""
    with closing(abrir_somente_leitura()) as conexao:
        try:
            cursor = conexao.execute(sql)
            if sql.strip().upper().startswith("SELECT"):
                return cursor.fetchall()
        except sqlite3.Error:
            raise DadosInvalidosError("Consulta inválida ou não permitida") from None
    return None
