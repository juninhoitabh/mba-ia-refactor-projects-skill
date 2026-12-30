const { NotFoundError } = require('./errors');

class CourseModel {
    constructor(connection) {
        this.connection = connection;
    }

    async findActiveOrFail(id) {
        const course = await this.connection.get('SELECT * FROM courses WHERE id = ? AND active = 1', [id]);
        if (!course) throw new NotFoundError('Curso não encontrado');
        return course;
    }
}

module.exports = CourseModel;
