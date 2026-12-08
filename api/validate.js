const { requireRedis } = require('../lib/redis');
const { check } = require('../lib/license');
const { clientIp, allow } = require('../lib/util');

module.exports = async (req, res) => {
  if (req.method !== 'POST') return res.status(405).json({ ok: false, error: 'Método no permitido' });
  const redis = requireRedis(res);
  if (!redis) return;
  try {
    if (!(await allow(redis, 'validate:' + clientIp(req), 60, 600))) {
      return res.status(429).json({ ok: false, code: 'RATE', message: 'Demasiados intentos. Esperá unos minutos.' });
    }
    const { key, hwid } = req.body || {};
    const r = await check(redis, key, hwid, false);
    return res.status(r.ok ? 200 : 403).json(r);
  } catch (e) {
    return res.status(500).json({ ok: false, code: 'SERVER', message: 'Error del servidor.' });
  }
};
