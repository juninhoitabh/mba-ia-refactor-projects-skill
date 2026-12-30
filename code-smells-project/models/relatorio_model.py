from database.connection import get_db
from models.pedido_model import STATUS_APROVADO, STATUS_CANCELADO, STATUS_PENDENTE

# (faturamento acima de, percentual), da maior faixa para a menor
FAIXAS_DESCONTO = ((10000, 0.1), (5000, 0.05), (1000, 0.02))


def resumir_vendas():
    resumo = get_db().execute(
        """
        SELECT COUNT(*) AS total_pedidos,
               SUM(total) AS faturamento,
               COUNT(CASE WHEN status = ? THEN 1 END) AS pendentes,
               COUNT(CASE WHEN status = ? THEN 1 END) AS aprovados,
               COUNT(CASE WHEN status = ? THEN 1 END) AS cancelados
        FROM pedidos
        """,
        (STATUS_PENDENTE, STATUS_APROVADO, STATUS_CANCELADO),
    ).fetchone()
    total_pedidos = resumo["total_pedidos"]
    faturamento = resumo["faturamento"] or 0
    desconto = calcular_desconto(faturamento)

    return {
        "total_pedidos": total_pedidos,
        "faturamento_bruto": round(faturamento, 2),
        "desconto_aplicavel": round(desconto, 2),
        "faturamento_liquido": round(faturamento - desconto, 2),
        "pedidos_pendentes": resumo["pendentes"],
        "pedidos_aprovados": resumo["aprovados"],
        "pedidos_cancelados": resumo["cancelados"],
        "ticket_medio": round(faturamento / total_pedidos, 2) if total_pedidos > 0 else 0,
    }


def calcular_desconto(faturamento):
    for limite, percentual in FAIXAS_DESCONTO:
        if faturamento > limite:
            return faturamento * percentual
    return 0
