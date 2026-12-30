const { hashPassword } = require('../services/passwordHasher');

async function seedDatabase(connection) {
    const demoPasswordHash = await hashPassword('123');

    await connection.run(
        "INSERT INTO users (name, email, pass) VALUES ('Leonan', 'leonan@fullcycle.com.br', ?)",
        [demoPasswordHash]
    );
    await connection.run("INSERT INTO courses (title, price, active) VALUES ('Clean Architecture', 997.00, 1), ('Docker', 497.00, 1)");
    await connection.run('INSERT INTO enrollments (user_id, course_id) VALUES (1, 1)');
    await connection.run("INSERT INTO payments (enrollment_id, amount, status) VALUES (1, 997.00, 'PAID')");
}

module.exports = { seedDatabase };
