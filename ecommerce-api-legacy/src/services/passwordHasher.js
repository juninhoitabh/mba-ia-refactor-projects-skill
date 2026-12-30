const { randomBytes, scrypt } = require('crypto');
const { promisify } = require('util');

const scryptAsync = promisify(scrypt);
const SALT_BYTES = 16;
const KEY_BYTES = 64;
const RANDOM_PASSWORD_BYTES = 32;

function toPasswordText(password) {
    if (!password) return randomBytes(RANDOM_PASSWORD_BYTES).toString('hex');
    return typeof password === 'string' ? password : JSON.stringify(password);
}

async function hashPassword(password) {
    const salt = randomBytes(SALT_BYTES).toString('hex');
    const key = await scryptAsync(toPasswordText(password), salt, KEY_BYTES);
    return `scrypt$${salt}$${key.toString('hex')}`;
}

module.exports = { hashPassword };
