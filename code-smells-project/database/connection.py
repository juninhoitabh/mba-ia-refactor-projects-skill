import sqlite3
from pathlib import Path

from flask import current_app, g

MAX_SQLITE_INTEGER = 2**63 - 1


class Connection(sqlite3.Connection):
    def execute(self, sql, params=()):
        return super().execute(sql, [_to_sqlite(value) for value in params])


def _to_sqlite(value):
    """O driver recusa inteiros acima de 64 bits; o SQLite os trata como REAL."""
    if isinstance(value, int) and abs(value) > MAX_SQLITE_INTEGER:
        try:
            return float(value)
        except OverflowError:
            return float("inf") if value > 0 else float("-inf")
    return value


def get_db():
    if "db" not in g:
        g.db = sqlite3.connect(current_app.config["DATABASE_PATH"], factory=Connection)
        g.db.row_factory = sqlite3.Row
    return g.db


def abrir_somente_leitura():
    banco = Path(current_app.config["DATABASE_PATH"]).resolve().as_uri()
    conexao = sqlite3.connect(f"{banco}?mode=ro", uri=True)
    conexao.row_factory = sqlite3.Row
    conexao.set_authorizer(_negar_outros_arquivos)
    return conexao


def _negar_outros_arquivos(acao, *_detalhes):
    # mode=ro protege só o banco principal: ATTACH e VACUUM INTO usam outros arquivos.
    return sqlite3.SQLITE_DENY if acao == sqlite3.SQLITE_ATTACH else sqlite3.SQLITE_OK


def close_db(_error=None):
    connection = g.pop("db", None)
    if connection is not None:
        connection.close()
