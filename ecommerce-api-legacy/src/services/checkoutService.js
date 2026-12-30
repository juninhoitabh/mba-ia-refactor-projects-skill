const { PaymentDeniedError } = require('../models/errors');
const { PaymentStatus, decidePaymentStatus } = require('../models/paymentModel');
const { hashPassword } = require('./passwordHasher');

class CheckoutService {
    constructor({ connection, users, courses, enrollments, payments, auditLogs }) {
        this.connection = connection;
        this.users = users;
        this.courses = courses;
        this.enrollments = enrollments;
        this.payments = payments;
        this.auditLogs = auditLogs;
    }

    async checkout({ name, email, password, courseId, card }) {
        const course = await this.courses.findActiveOrFail(courseId);
        const status = decidePaymentStatus(card);
        const passwordHash = await hashPassword(password);

        if (status === PaymentStatus.DENIED) {
            // O cadastro permanece mesmo com o pagamento recusado.
            await this.connection.transaction(() => this.findOrCreateUser({ name, email, passwordHash }));
            throw new PaymentDeniedError('Pagamento recusado');
        }

        return this.connection.transaction(async () => {
            const userId = await this.findOrCreateUser({ name, email, passwordHash });
            const enrollmentId = await this.enrollments.create({ userId, courseId });
            await this.payments.create({ enrollmentId, amount: course.price, status });
            await this.auditLogs.recordCheckout({ courseId, userId });
            return enrollmentId;
        });
    }

    async findOrCreateUser({ name, email, passwordHash }) {
        const user = await this.users.findByEmail(email);
        return user ? user.id : this.users.create({ name, email, passwordHash });
    }
}

module.exports = CheckoutService;
