const { requireRedis } = require('../../lib/redis');
const { requireAdmin } = require('../../lib/auth');

module.exports = async (req, res) => {
  if (req.method !== 'GET') return res.status(405).json({ ok: false });
  if (!requireAdmin(req, res)) return;
  const redis = requireRedis(res);
  if (!redis) return;

  const ids = await redis.smembers('keys');
  if (!ids.length) return res.json({ ok: true, keys: [] });
  const pipe = redis.pipeline();
  ids.forEach(k => pipe.hgetall('key:' + k));
  const rows = await pipe.exec();
  const keys = ids
    .map((key, i) => ({ key, ...(rows[i] || {}) }))
    .filter(r => r.status)
    .sort((a, b) => Number(b.created) - Number(a.created));
  res.json({ ok: true, keys });
};
