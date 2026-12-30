class ValidationError extends Error {}
class NotFoundError extends Error {}
class PaymentDeniedError extends Error {}
class PersistenceError extends Error {}

module.exports = { ValidationError, NotFoundError, PaymentDeniedError, PersistenceError };
