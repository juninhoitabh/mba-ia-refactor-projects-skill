PRODUTOS = [
    ("Notebook Gamer", "Notebook potente para jogos", 5999.99, 10, "informatica"),
    ("Mouse Wireless", "Mouse sem fio ergonômico", 89.90, 50, "informatica"),
    ("Teclado Mecânico", "Teclado mecânico RGB", 299.90, 30, "informatica"),
    ("Monitor 27''", "Monitor 27 polegadas 144hz", 1899.90, 15, "informatica"),
    ("Headset Gamer", "Headset com microfone", 199.90, 25, "informatica"),
    ("Cadeira Gamer", "Cadeira ergonômica", 1299.90, 8, "moveis"),
    ("Webcam HD", "Webcam 1080p", 249.90, 20, "informatica"),
    ("Hub USB", "Hub USB 3.0 7 portas", 79.90, 40, "informatica"),
    ("SSD 1TB", "SSD NVMe 1TB", 449.90, 35, "informatica"),
    ("Camiseta Dev", "Camiseta estampa código", 59.90, 100, "vestuario"),
]

# A coluna de senha guarda apenas o hash das senhas de exemplo.
USUARIOS = [
    (
        "Admin",
        "admin@loja.com",
        "scrypt:32768:8:1$CLvlXFFf1ITQb4qy$eb665aeca48ee8de1907a926071392af28ba0f64909e1e18f323f343e9d9c17376cf68862b0cb1c72bd733bf74c7d395932189203d75cf27c03fadd550a36cd3",
        "admin",
    ),
    (
        "João Silva",
        "joao@email.com",
        "scrypt:32768:8:1$s0HEPlIerQBNRLui$59659140b1738b6bb463027f8ed0faa2bbd8a2c6b73e6e3f283971642a0ea421a0ff40973358c7975c4c4224e27b519181895b87f3b56284860bfc6e37540884",
        "cliente",
    ),
    (
        "Maria Santos",
        "maria@email.com",
        "scrypt:32768:8:1$wvPD61WAXIcRaA1y$70e12a895bc605740866472cb910a9dce10572a66b45f7db56ecb234e5dd6a542c4161a0bc87e28e50a93f66385f62196e19671827034e37e67880ff575101ff",
        "cliente",
    ),
]


def seed_if_empty(db):
    with db:
        # A trava vem antes da contagem para que dois processos não dupliquem os exemplos.
        db.execute("BEGIN IMMEDIATE")
        if db.execute("SELECT COUNT(*) FROM produtos").fetchone()[0] > 0:
            return
        db.executemany(
            "INSERT INTO produtos (nome, descricao, preco, estoque, categoria) VALUES (?, ?, ?, ?, ?)",
            PRODUTOS,
        )
        db.executemany(
            "INSERT INTO usuarios (nome, email, senha, tipo) VALUES (?, ?, ?, ?)",
            USUARIOS,
        )
