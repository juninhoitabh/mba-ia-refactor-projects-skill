class AuditLogModel {
    constructor(connection) {
        this.connection = connection;
    }

    recordCheckout({ courseId, userId }) {
        return this.connection.run(
            "INSERT INTO audit_logs (action, created_at) VALUES (?, datetime('now'))",
            [`Checkout curso ${courseId} por ${userId}`]
        );
    }
}

module.exports = AuditLogModel;
