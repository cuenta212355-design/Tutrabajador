const { Redis } = require('@upstash/redis');

// Acepta tanto las variables de Upstash como las antiguas de Vercel KV.
const url = process.env.UPSTASH_REDIS_REST_URL || process.env.KV_REST_API_URL;
const token = process.env.UPSTASH_REDIS_REST_TOKEN || process.env.KV_REST_API_TOKEN;

const redis = url && token ? new Redis({ url, token }) : null;

function requireRedis(res) {
  if (!redis) {
    res.status(500).json({ ok: false, code: 'NO_DB', error: 'Base de datos no configurada (falta Upstash Redis).' });
    return null;
  }
  return redis;
}

module.exports = { redis, requireRedis };
