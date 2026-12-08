const { requireRedis } = require('../../lib/redis');
const { checkPassword, setSession, clearSession, isAdmin } = require('../../lib/auth');
const { clientIp, allow } = require('../../lib/util');

module.exports = async (req, res) => {
  if (req.method === 'GET') return res.json({ ok: true, admin: isAdmin(req) });
  if (req.method !== 'POST') return res.status(405).json({ ok: false });

  const { action, password } = req.body || {};
  if (action === 'logout') {
    clearSession(res);
    return res.json({ ok: true });
  }
  if (!process.env.ADMIN_PASSWORD) {
    return res.status(500).json({ ok: false, error: 'Falta la variable ADMIN_PASSWORD en Vercel.' });
  }
  const redis = requireRedis(res);
  if (!redis) return;
  if (!(await allow(redis, 'login:' + clientIp(req), 5, 600))) {
    return res.status(429).json({ ok: false, error: 'Demasiados intentos. Esperá 10 minutos.' });
  }
  if (!checkPassword(password || '')) {
    return res.status(401).json({ ok: false, error: 'Contraseña incorrecta.' });
  }
  setSession(res);
  return res.json({ ok: true });
};
