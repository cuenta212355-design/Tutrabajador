const crypto = require('crypto');

const ALPHABET = 'ABCDEFGHJKLMNPQRSTUVWXYZ23456789'; // sin 0/O/1/I
const KEY_RE = /^FG(-[A-Z0-9]{4}){4}$/;

function newKey() {
  const bytes = crypto.randomBytes(16);
  let s = '';
  for (let i = 0; i < 16; i++) s += ALPHABET[bytes[i] % ALPHABET.length];
  return 'FG-' + s.match(/.{4}/g).join('-');
}

function normalizeKey(k) {
  return String(k || '').trim().toUpperCase();
}

function validKeyFormat(k) {
  return KEY_RE.test(k);
}

function validHwid(h) {
  return typeof h === 'string' && /^[a-f0-9]{32,64}$/.test(h);
}

function clientIp(req) {
  const xf = req.headers['x-forwarded-for'];
  return (xf ? String(xf).split(',')[0] : req.socket?.remoteAddress || 'unknown').trim();
}

// Limitador simple por ventana fija usando Redis.
async function allow(redis, bucket, max, windowSec) {
  const k = 'rl:' + bucket;
  const n = await redis.incr(k);
  if (n === 1) await redis.expire(k, windowSec);
  return n <= max;
}

module.exports = { newKey, normalizeKey, validKeyFormat, validHwid, clientIp, allow };
