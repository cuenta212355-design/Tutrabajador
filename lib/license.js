const { normalizeKey, validKeyFormat, validHwid } = require('./util');

// Operacion ATOMICA en Redis: dos PCs que intenten usar la misma key a la
// vez no pueden ganar las dos. La primera PC queda ligada a la key.
const LUA = `
local k = KEYS[1]
if redis.call('EXISTS', k) == 0 then return 'INVALID' end
if redis.call('HGET', k, 'status') ~= 'active' then return 'REVOKED' end
local h = redis.call('HGET', k, 'hwid')
if (not h) or h == '' then
  if ARGV[3] == '1' then
    redis.call('HSET', k, 'hwid', ARGV[1], 'activatedAt', ARGV[2])
    return 'OK_NEW'
  end
  return 'NOT_ACTIVATED'
end
if h == ARGV[1] then
  redis.call('HSET', k, 'lastSeen', ARGV[2])
  return 'OK'
end
return 'USED'
`;

const MESSAGES = {
  INVALID: 'Key inválida.',
  REVOKED: 'Esta key fue revocada.',
  USED: 'Esta key ya está en uso en otra PC.',
  NOT_ACTIVATED: 'La key todavía no fue activada.',
  OK: 'Licencia válida.',
  OK_NEW: 'Key activada correctamente.',
};

async function check(redis, rawKey, hwid, bind) {
  const key = normalizeKey(rawKey);
  if (!validKeyFormat(key)) return { ok: false, code: 'INVALID', message: MESSAGES.INVALID };
  if (!validHwid(hwid)) return { ok: false, code: 'BAD_HWID', message: 'ID de equipo inválido.' };
  const code = await redis.eval(LUA, ['key:' + key], [hwid, String(Date.now()), bind ? '1' : '0']);
  return { ok: code === 'OK' || code === 'OK_NEW', code, message: MESSAGES[code] || 'Error desconocido.' };
}

module.exports = { check };
