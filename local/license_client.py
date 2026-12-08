"""
Cliente de licencias: habla con la API de Vercel.

- Cada key se liga a UNA sola PC (ID de equipo = hash del MachineGuid de
  Windows). Si otra PC intenta usarla, el servidor la rechaza.
- La key activada se guarda en license.json para no pedirla cada vez.
"""

import hashlib
import json
import os
import platform
import urllib.error
import urllib.request
import uuid

import license_config

CARPETA = os.path.dirname(os.path.abspath(__file__))
LICENSE_FILE = os.path.join(CARPETA, "license.json")


def api_configurada():
    return "TU-PROYECTO" not in license_config.API_URL


def obtener_hwid():
    base = ""
    try:
        import winreg
        with winreg.OpenKey(
            winreg.HKEY_LOCAL_MACHINE,
            r"SOFTWARE\Microsoft\Cryptography",
            0,
            winreg.KEY_READ | winreg.KEY_WOW64_64KEY,
        ) as k:
            base = winreg.QueryValueEx(k, "MachineGuid")[0]
    except Exception:
        base = f"{uuid.getnode()}-{platform.node()}-{platform.machine()}"
    return hashlib.sha256(("fg-pesca|" + base).encode()).hexdigest()


def _post(ruta, datos):
    req = urllib.request.Request(
        license_config.API_URL.rstrip("/") + ruta,
        data=json.dumps(datos).encode(),
        headers={"Content-Type": "application/json", "User-Agent": "fg-pesca/4.0"},
        method="POST",
    )
    try:
        with urllib.request.urlopen(req, timeout=12) as r:
            return json.loads(r.read().decode())
    except urllib.error.HTTPError as e:
        try:
            return json.loads(e.read().decode())
        except Exception:
            return {"ok": False, "message": f"Error del servidor ({e.code})."}
    except Exception:
        return {"ok": False, "code": "NETWORK",
                "message": "No se pudo conectar con el servidor de licencias. Revisá tu internet."}


def key_guardada():
    try:
        with open(LICENSE_FILE, "r", encoding="utf-8") as f:
            return json.load(f).get("key", "")
    except Exception:
        return ""


def guardar_key(key):
    with open(LICENSE_FILE, "w", encoding="utf-8") as f:
        json.dump({"key": key}, f)


def activar(key):
    """Liga la key a esta PC (solo la primera vez). Guarda la key si sale bien."""
    if not api_configurada():
        return {"ok": False, "message": "Falta configurar API_URL en license_config.py."}
    key = key.strip().upper()
    r = _post("/api/activate", {"key": key, "hwid": obtener_hwid()})
    if r.get("ok"):
        guardar_key(key)
    return r


def validar():
    """Revisa online que la key guardada siga siendo válida en esta PC."""
    key = key_guardada()
    if not key:
        return {"ok": False, "code": "NO_KEY", "message": "Todavía no ingresaste una key."}
    if not api_configurada():
        return {"ok": False, "message": "Falta configurar API_URL en license_config.py."}
    return _post("/api/validate", {"key": key, "hwid": obtener_hwid()})


def exigir_licencia():
    """Para main.py: valida (o pide la key por consola). Sale si no hay licencia."""
    r = validar()
    intentos = 0
    while not r.get("ok"):
        print(f"\n[LICENCIA] {r.get('message', 'Licencia no válida.')}")
        if r.get("code") in ("NETWORK",) or intentos >= 3:
            input("Presioná Enter para salir...")
            raise SystemExit(1)
        key = input("Ingresá tu key (FG-XXXX-XXXX-XXXX-XXXX): ").strip()
        r = activar(key)
        intentos += 1
    print("[LICENCIA] OK")
