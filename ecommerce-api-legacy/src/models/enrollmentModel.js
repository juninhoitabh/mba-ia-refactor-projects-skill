const { PersistenceError } = require('./errors');

class EnrollmentModel {
    constructor(connection) {
        this.connection = connection;
    }

    async create({ userId, courseId }) {
        try {
            const { lastID } = await this.connection.run(
                'INSERT INTO enrollments (user_id, course_id) VALUES (?, ?)',
                [userId, courseId]
            );
            return lastID;
        } catch (cause) {
            throw new PersistenceError('Erro Matrícula', { cause });
        }
    }
}

module.exports = EnrollmentModel;
