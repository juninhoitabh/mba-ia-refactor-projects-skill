const { PersistenceError } = require('./errors');

class UserModel {
    constructor(connection) {
        this.connection = connection;
    }

    findByEmail(email) {
        return this.connection.get('SELECT id FROM users WHERE email = ?', [email]);
    }

    async create({ name, email, passwordHash }) {
        try {
            const { lastID } = await this.connection.run(
                'INSERT INTO users (name, email, pass) VALUES (?, ?, ?)',
                [name, email, passwordHash]
            );
            return lastID;
        } catch (cause) {
            throw new PersistenceError('Erro ao criar usuário', { cause });
        }
    }

    deleteById(id) {
        return this.connection.transaction(() => this.connection.run('DELETE FROM users WHERE id = ?', [id]));
    }
}

module.exports = UserModel;
