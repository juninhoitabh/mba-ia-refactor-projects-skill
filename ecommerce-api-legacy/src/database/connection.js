const sqlite3 = require('sqlite3');

class Connection {
    constructor(filename) {
        this.db = new sqlite3.Database(filename);
        this.queue = Promise.resolve();
    }

    run(sql, params = []) {
        return new Promise((resolve, reject) => {
            this.db.run(sql, params, function (error) {
                if (error) return reject(error);
                resolve({ lastID: this.lastID });
            });
        });
    }

    get(sql, params = []) {
        return new Promise((resolve, reject) => {
            this.db.get(sql, params, (error, row) => (error ? reject(error) : resolve(row)));
        });
    }

    all(sql, params = []) {
        return new Promise((resolve, reject) => {
            this.db.all(sql, params, (error, rows) => (error ? reject(error) : resolve(rows)));
        });
    }

    // A conexão é compartilhada: leituras e escritas das tabelas alteradas em transações passam por esta fila,
    // para não caírem na transação de outra requisição nem verem dados não confirmados.
    transaction(work) {
        const result = this.queue.then(async () => {
            await this.run('BEGIN');
            try {
                const value = await work();
                await this.run('COMMIT');
                return value;
            } catch (error) {
                await this.run('ROLLBACK');
                throw error;
            }
        });
        this.queue = result.catch(() => {});
        return result;
    }
}

module.exports = Connection;
