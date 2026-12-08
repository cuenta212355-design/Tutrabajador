const { requireRedis } = require('../../lib/redis');
const { requireAdmin } = require('../../lib/auth');
const { newKey } = require('../../lib/util');

module.exports = async (req, res) => {
  if (req.method !== 'POST') return res.status(405).json({ ok: false });
  if (!requireAdmin(req, res)) return;
  const redis = requireRedis(res);
  if (!redis) return;

  const count = Math.min(100, Math.max(1, parseInt(req.body?.count, 10) || 1));
  const note = String(req.body?.note || '').slice(0, 60);
  const now = Date.now();

  const keys = [];
  const pipe = redis.pipeline();
  for (let i = 0; i < count; i++) {
    const key = newKey();
    keys.push(key);
    pipe.hset('key:' + key, { status: 'active', created: now, note, hwid: '' });
    pipe.sadd('keys', key);
  }
  await pipe.exec();
  res.json({ ok: true, keys });
};
