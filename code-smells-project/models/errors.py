MENSAGEM_ERRO_INTERNO = "Erro interno"


class DadosInvalidosError(Exception):
    """A entrada não tem o formato ou o tipo esperado."""


class PedidoRecusadoError(Exception):
    """O pedido viola uma regra de negócio, como falta de estoque."""
