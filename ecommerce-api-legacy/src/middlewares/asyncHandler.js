// O Express 4 não encaminha promises rejeitadas ao tratador de erros.
const asyncHandler = (handler) => (req, res, next) => handler(req, res).catch(next);

module.exports = asyncHandler;
