// Usage: node checkout_isolation.js <project-dir>
// Holds a checkout just before its last write and reads the financial report meanwhile.
const assert = require('node:assert/strict');
const path = require('node:path');

const load = (file) => require(path.resolve(process.argv[2], 'src', file));
const Connection = load('database/connection');
const { createSchema } = load('database/schema');
const { seedDatabase } = load('database/seed');
const { createApp } = load('app');

async function check(lastWriteFails) {
    const connection = new Connection(':memory:');
    await createSchema(connection);
    await seedDatabase(connection);
    const server = createApp(connection).listen(0);
    await new Promise((resolve) => server.once('listening', resolve));
    const url = `http://127.0.0.1:${server.address().port}`;
    const count = async (table) => (await connection.get(`SELECT COUNT(*) AS n FROM ${table}`)).n;
    const revenue = async () => {
        const response = await fetch(`${url}/api/admin/financial-report`);
        return (await response.json()).find((course) => course.course === 'Docker').revenue;
    };

    let release;
    let reached;
    const paused = new Promise((resolve) => { reached = resolve; });
    const gate = new Promise((resolve) => { release = resolve; });
    const run = connection.run.bind(connection);
    connection.run = async (sql, params) => {
        if (/INSERT INTO audit_logs/i.test(sql)) {
            reached();
            await gate;
            if (lastWriteFails) throw new Error('forced failure');
        }
        return run(sql, params);
    };

    const before = await revenue();
    const checkout = fetch(`${url}/api/checkout`, {
        method: 'POST',
        headers: { 'Content-Type': 'application/json' },
        body: JSON.stringify({ usr: 'Ana', eml: 'ana@example.com', pwd: 'x', c_id: 2, card: '4111' })
    });
    await paused;
    const during = revenue();
    const early = await Promise.race([during, new Promise((resolve) => setTimeout(resolve, 300, 'waiting'))]);
    release();
    const status = (await checkout).status;
    const result = { status, before, early, during: await during, after: await revenue(), users: await count('users'), enrollments: await count('enrollments'), payments: await count('payments') };
    server.close();

    const expected = lastWriteFails
        ? { status: 500, before: 0, early: 'waiting', during: 0, after: 0, users: 1, enrollments: 1, payments: 1 }
        : { status: 200, before: 0, early: 'waiting', during: 497, after: 497, users: 2, enrollments: 2, payments: 2 };
    assert.deepEqual(result, expected);
    console.log(`ok   report read during a checkout that ${lastWriteFails ? 'is rolled back' : 'commits'}: ${JSON.stringify(result)}`);
}

(async () => {
    await check(true);
    await check(false);
    process.exit(0);
})().catch((error) => {
    console.log(`FAIL ${error.message}`);
    process.exit(1);
});
