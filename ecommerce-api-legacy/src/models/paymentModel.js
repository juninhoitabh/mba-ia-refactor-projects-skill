const { PersistenceError, ValidationError } = require('./errors');

const APPROVED_CARD_PREFIX = '4';
const PaymentStatus = Object.freeze({ PAID: 'PAID', DENIED: 'DENIED' });

function decidePaymentStatus(card) {
    if (typeof card !== 'string' && typeof card !== 'number') throw new ValidationError('Bad Request');
    return String(card).startsWith(APPROVED_CARD_PREFIX) ? PaymentStatus.PAID : PaymentStatus.DENIED;
}

class PaymentModel {
    constructor(connection) {
        this.connection = connection;
    }

    async create({ enrollmentId, amount, status }) {
        try {
            await this.connection.run(
                'INSERT INTO payments (enrollment_id, amount, status) VALUES (?, ?, ?)',
                [enrollmentId, amount, status]
            );
        } catch (cause) {
            throw new PersistenceError('Erro Pagamento', { cause });
        }
    }
}

module.exports = { PaymentModel, PaymentStatus, decidePaymentStatus };
