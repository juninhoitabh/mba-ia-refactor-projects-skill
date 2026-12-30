from werkzeug.security import generate_password_hash

TABELA_MARCADORA = "migracao_senhas_com_hash"
ESPERA_POR_OUTRO_PROCESSO_MS = 600_000


def hash_legacy_passwords(db):
    """Converte uma única vez as senhas em texto puro da versão original.

    Um texto puro pode ter a aparência de um hash, então quem diz se a conversão
    já ocorreu é a existência da tabela marcadora, nunca o conteúdo da coluna.
    """
    db.execute(f"PRAGMA busy_timeout = {ESPERA_POR_OUTRO_PROCESSO_MS}")
    with db:
        db.execute("BEGIN IMMEDIATE")
        if db.execute("SELECT 1 FROM sqlite_master WHERE name = ?", (TABELA_MARCADORA,)).fetchone():
            return
        contas = db.execute("SELECT id, senha FROM usuarios WHERE typeof(senha) = 'text'").fetchall()
        for conta in contas:
            db.execute(
                "UPDATE usuarios SET senha = ? WHERE id = ?",
                (generate_password_hash(conta["senha"]), conta["id"]),
            )
        db.execute(f"CREATE TABLE {TABELA_MARCADORA} (aplicada_em TIMESTAMP)")
