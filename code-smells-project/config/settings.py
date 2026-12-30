import os

VERSAO_API = "1.0.0"
AMBIENTE = "producao"


def load_settings(env=os.environ):
    return {
        "ADMIN_TOKEN": env.get("ADMIN_TOKEN", ""),
        "DATABASE_PATH": env.get("DATABASE_PATH", "loja.db"),
        "DEBUG": env.get("DEBUG", "").strip().lower() in ("1", "true"),
        "HOST": env.get("HOST", "0.0.0.0"),
        "PORT": int(env.get("PORT", "5000")),
    }
