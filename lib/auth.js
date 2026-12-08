const crypto = require('crypto');

const COOKIE = 'fg_admin';
const TTL_MS = 8 * 3600 * 1000;

function secret() {
  return process.env.SESSION_SECRET || process.env.ADMIN_PASSWORD || '';
}
function sign(exp) {
  return crypto.createHmac('sha256', secret()).update(String(exp)).digest('hex');
}
function safeEq(a, b) {
  const A = Buffer.from(String(a));
  const B = Buffer.from(String(b));
  return A.length === B.length && crypto.timingSafeEqual(A, B);
}
function sha(s) {
  return crypto.createHash('sha256').update(String(s)).digest();
}

function checkPassword(input) {
  const real = process.env.ADMIN_PASSWORD || '';
  if (!real) return false;
  return crypto.timingSafeEqual(sha(input), sha(real));
}

function setSession(res) {
  const exp = Date.now() + TTL_MS;
  const token = `${exp}.${sign(exp)}`;
  res.setHeader('Set-Cookie', `${COOKIE}=${token}; HttpOnly; Secure; SameSite=Strict; Path=/; Max-Age=${TTL_MS / 1000}`);
}
function clearSession(res) {
  res.setHeader('Set-Cookie', `${COOKIE}=; HttpOnly; Secure; SameSite=Strict; Path=/; Max-Age=0`);
}

function isAdmin(req) {
  if (!secret()) return false;
  const raw = (req.headers.cookie || '').split(';').map(s => s.trim()).find(s => s.startsWith(COOKIE + '='));
  if (!raw) return false;
  const [exp, sig] = raw.slice(COOKIE.length + 1).split('.');
  if (!exp || !sig || Number(exp) < Date.now()) return false;
  return safeEq(sign(exp), sig);
}

function requireAdmin(req, res) {
  if (!isAdmin(req)) {
    res.status(401).json({ ok: false, error: 'No autorizado' });
    return false;
  }
  return true;
}

module.exports = { checkPassword, setSession, clearSession, isAdmin, requireAdmin };
