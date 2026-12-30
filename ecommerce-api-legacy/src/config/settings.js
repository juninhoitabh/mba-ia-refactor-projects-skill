const DEFAULT_PORT = 3000;

function loadSettings(env = process.env) {
    return {
        port: Number(env.PORT || DEFAULT_PORT),
        databasePath: ':memory:'
    };
}

module.exports = { loadSettings };
