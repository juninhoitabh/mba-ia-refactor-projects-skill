const { STATUS_CODES } = require('http');
const { NotFoundError, PaymentDeniedError, PersistenceError, ValidationError } = require('../models/errors');

const STATUS_BY_ERROR = new Map([
    [ValidationError, 400],
    [PaymentDeniedError, 400],
    [NotFoundError, 404]
]);

function errorHandler(error, req, res, next) {
    if (res.headersSent) return next(error);

    const domainStatus = STATUS_BY_ERROR.get(error.constructor);
    if (domainStatus) return res.status(domainStatus).send(error.message);

    // Erros de requisição do Express: a resposta padrão exporia a stack trace.
    if (error.status >= 400 && error.status < 500) {
        return res.status(error.status).send(STATUS_CODES[error.status]);
    }

    console.error('Erro inesperado:', error);
    res.status(500).send(error instanceof PersistenceError ? error.message : 'Erro DB');
}

module.exports = errorHandler;
