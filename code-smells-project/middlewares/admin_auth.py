import hmac
from functools import wraps

from flask import current_app, jsonify, request


def require_admin(view):
    """Exige o header X-Admin-Token; sem ADMIN_TOKEN configurado, nega sempre."""

    @wraps(view)
    def guarded(*args, **kwargs):
        esperado = current_app.config["ADMIN_TOKEN"]
        recebido = request.headers.get("X-Admin-Token", "")
        if not esperado or not hmac.compare_digest(recebido.encode(), esperado.encode()):
            return jsonify({"erro": "Acesso negado"}), 403
        return view(*args, **kwargs)

    return guarded
