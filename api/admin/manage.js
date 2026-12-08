const { requireRedis } = require('../../lib/redis');
const { requireAdmin } = require('../../lib/auth');
const { normalizeKey, validKeyFormat } = require('../../lib/util');

module.exports = async (req, res) => {
  if (req.method !== 'POST') return res.status(405).json({ ok: false });
  if (!requireAdmin(req, res)) return;
  const redis = requireRedis(res);
  if (!redis) return;

  const key = normalizeKey(req.body?.key);
  const action = req.body?.action;
  if (!validKeyFormat(key) || !(await redis.exists('key:' + key))) {
    return res.status(404).json({ ok: false, error: 'Key no encontrada.' });
  }
  const k = 'key:' + key;
  if (action === 'revoke') await redis.hset(k, { status: 'revoked' });
  else if (action === 'restore') await redis.hset(k, { status: 'active' });
  else if (action === 'reset') await redis.hset(k, { hwid: '', activatedAt: '' }); // liberar PC
  else if (action === 'delete') { await redis.del(k); await redis.srem('keys', key); }
  else return res.status(400).json({ ok: false, error: 'Acción inválida.' });
  res.json({ ok: true });
};
