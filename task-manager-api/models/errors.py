class DomainError(Exception):
    """Erro esperado, com mensagem segura para exibir ao cliente."""


class ValidationError(DomainError):
    pass


class InvalidFieldError(ValidationError):
    def __init__(self, field):
        super().__init__(f'{field} inválido')


class AuthenticationError(DomainError):
    pass


class InactiveUserError(DomainError):
    pass


class NotFoundError(DomainError):
    pass


class ConflictError(DomainError):
    pass


class PersistenceError(DomainError):
    pass
