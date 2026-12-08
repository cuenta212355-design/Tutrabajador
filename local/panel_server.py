"""
Puente local del panel (127.0.0.1:8420).

El panel web vive en Vercel; este servidor corre en TU PC y es el que
realmente abre el bot (main.py), la calibración, etc. Antes de lanzar
nada comprueba online que la key sea válida y esté ligada a esta PC.

Solo escucha en 127.0.0.1 y solo acepta peticiones del panel de Vercel
(cabecera Origin) para que ninguna otra web pueda controlarlo.
"""

import http.server
import json
import os
import socketserver
import subprocess
import sys
import threading
import webbrowser

import license_client
import license_config

PUERTO = 8420
CARPETA_PROYECTO = os.path.dirname(os.path.abspath(__file__))
REQUIREMENTS_PATH = os.path.join(CARPETA_PROYECTO, "requirements.txt")

PAQUETES_RELEVANTES = ["mss", "opencv", "numpy", "keyboard"]

# Mapeo módulo-a-importar -> nombre del paquete de pip (a veces difieren,
# como opencv-python que se importa como "cv2").
MODULOS_REQUERIDOS = {
    "mss": "mss",
    "cv2": "opencv-python",
    "numpy": "numpy",
    "keyboard": "keyboard",
}


def paquetes_faltantes():
    """
    Revisa, en el MISMO intérprete de Python que corre este servidor,
    cuáles de los módulos requeridos no se pueden importar todavía.
    Devuelve la lista de nombres de paquete (para pip) que faltan.
    """
    faltantes = []
    for modulo, paquete_pip in MODULOS_REQUERIDOS.items():
        resultado = subprocess.run(
            [sys.executable, "-c", f"import {modulo}"],
            capture_output=True,
            timeout=15,
        )
        if resultado.returncode != 0:
            faltantes.append(paquete_pip)
    return faltantes


def abrir_en_nueva_consola(comando):
    """
    Corre 'comando' en una ventana de consola nueva e independiente,
    para no bloquear el servidor del panel mientras el bot/calibración
    están corriendo.
    """
    if sys.platform == "win32":
        # 'start ""' con comillas vacías evita que Windows confunda
        # una ruta con espacios con el título de la ventana.
        subprocess.Popen(
            f'start "" cmd /k "{comando}"',
            shell=True,
            cwd=CARPETA_PROYECTO,
        )
    else:
        # Fuera de Windows (por si se prueba en Linux/Mac) simplemente
        # lo corre en segundo plano.
        subprocess.Popen(comando, shell=True, cwd=CARPETA_PROYECTO)


def comando_con_autoinstalacion(argumentos_finales, faltantes):
    """
    Arma un comando que primero instala (si hace falta) los paquetes
    faltantes con pip, y recién después corre el script pedido
    (main.py o calibrate.py), todo en la misma ventana de consola para
    que el usuario vea el proceso completo.
    """
    py = f'"{sys.executable}"'

    if not faltantes:
        return f'{py} {argumentos_finales}'

    paquetes = " ".join(faltantes)
    if sys.platform == "win32":
        # "&&" encadena los comandos en cmd.exe: solo sigue si el
        # paso anterior no falló.
        return (
            f'echo Instalando dependencias faltantes: {paquetes} ... '
            f'&& {py} -m pip install {paquetes} '
            f'&& {py} {argumentos_finales}'
        )
    else:
        return (
            f'echo Instalando dependencias faltantes: {paquetes} ... '
            f'&& {py} -m pip install {paquetes} '
            f'&& {py} {argumentos_finales}'
        )


def comando_python(argumentos):
    """
    Arma el comando usando la MISMA ruta de Python con la que ya está
    corriendo este servidor (sys.executable), en vez de confiar en
    que el comando "python" esté en el PATH de la nueva consola que
    se abre. Esto evita el problema típico de instalaciones de la
    Microsoft Store, donde "python" a veces no se resuelve igual en
    todas las ventanas/consolas.
    """
    return f'"{sys.executable}" {argumentos}'


def origenes_permitidos():
    permitidos = {
        license_config.API_URL.rstrip("/"),
        f"http://127.0.0.1:{PUERTO}",
        f"http://localhost:{PUERTO}",
    }
    permitidos.update(o.rstrip("/") for o in license_config.EXTRA_ORIGINS)
    return permitidos


def enmascarar(key):
    return key[:6] + "-****-****-" + key[-4:] if len(key) > 12 else "****"


class PanelHandler(http.server.BaseHTTPRequestHandler):
    # ---- utilidades ----
    def _origen_ok(self):
        origen = self.headers.get("Origin")
        return origen is None or origen.rstrip("/") in origenes_permitidos()

    def _cabeceras_cors(self):
        origen = self.headers.get("Origin")
        if origen and origen.rstrip("/") in origenes_permitidos():
            self.send_header("Access-Control-Allow-Origin", origen)
            self.send_header("Vary", "Origin")
            self.send_header("Access-Control-Allow-Methods", "GET, POST, OPTIONS")
            self.send_header("Access-Control-Allow-Headers", "Content-Type")
            # Chrome exige esto cuando una web pública llama a 127.0.0.1
            self.send_header("Access-Control-Allow-Private-Network", "true")

    def _responder_json(self, datos, codigo=200):
        cuerpo = json.dumps(datos).encode("utf-8")
        self.send_response(codigo)
        self.send_header("Content-Type", "application/json; charset=utf-8")
        self.send_header("Content-Length", str(len(cuerpo)))
        self._cabeceras_cors()
        self.end_headers()
        self.wfile.write(cuerpo)

    def _leer_json(self):
        largo = int(self.headers.get("Content-Length") or 0)
        if largo <= 0 or largo > 4096:
            return {}
        try:
            return json.loads(self.rfile.read(largo).decode("utf-8"))
        except Exception:
            return {}

    # ---- métodos HTTP ----
    def do_OPTIONS(self):
        if not self._origen_ok():
            return self._responder_json({"ok": False, "error": "origen no permitido"}, 403)
        self.send_response(204)
        self._cabeceras_cors()
        self.send_header("Content-Length", "0")
        self.end_headers()

    def do_GET(self):
        if not self._origen_ok():
            return self._responder_json({"ok": False, "error": "origen no permitido"}, 403)
        if self.path == "/api/license":
            r = license_client.validar() if license_client.key_guardada() else {
                "ok": False, "message": "Ingresá tu key para activar el panel."}
            self._responder_json({
                "ok": True,
                "licensed": bool(r.get("ok")),
                "message": r.get("message"),
                "key": enmascarar(license_client.key_guardada()) if r.get("ok") else None,
                "hwid": license_client.obtener_hwid(),
            })
        else:
            self._responder_json({"ok": True, "mensaje": "Puente local activo. Abrí el panel: " + license_config.API_URL})

    def do_POST(self):
        if not self._origen_ok():
            return self._responder_json({"ok": False, "error": "origen no permitido"}, 403)
        try:
            if self.path == "/api/license":
                key = str(self._leer_json().get("key", ""))
                r = license_client.activar(key)
                return self._responder_json({"ok": bool(r.get("ok")), "message": r.get("message")})

            # Todo lo que ejecuta el bot exige licencia válida (se verifica online).
            if self.path in ("/api/start", "/api/calibrate"):
                r = license_client.validar()
                if not r.get("ok"):
                    return self._responder_json({"ok": False, "error": r.get("message", "Licencia no válida.")}, 403)

            if self.path == "/api/start":
                faltantes = paquetes_faltantes()
                abrir_en_nueva_consola(comando_con_autoinstalacion("main.py", faltantes))
                if faltantes:
                    mensaje = (
                        f"Faltaban {len(faltantes)} paquete(s) ({', '.join(faltantes)}); "
                        "instalándolos y luego iniciando el bot en una nueva ventana."
                    )
                else:
                    mensaje = "Bot iniciado en una nueva ventana."
                self._responder_json({"ok": True, "mensaje": mensaje})

            elif self.path == "/api/calibrate":
                faltantes = paquetes_faltantes()
                abrir_en_nueva_consola(comando_con_autoinstalacion("calibrate.py", faltantes))
                if faltantes:
                    mensaje = (
                        f"Faltaban {len(faltantes)} paquete(s) ({', '.join(faltantes)}); "
                        "instalándolos y luego abriendo la calibración en una nueva ventana."
                    )
                else:
                    mensaje = "Calibración abierta en una nueva ventana."
                self._responder_json({"ok": True, "mensaje": mensaje})

            elif self.path == "/api/install":
                abrir_en_nueva_consola(comando_python("-m pip install -r requirements.txt"))
                self._responder_json({"ok": True, "mensaje": "Instalando dependencias en una nueva ventana."})

            elif self.path == "/api/status":
                resultado = subprocess.run(
                    [sys.executable, "-m", "pip", "list"],
                    cwd=CARPETA_PROYECTO,
                    capture_output=True,
                    text=True,
                    timeout=20,
                )
                lineas = [
                    linea for linea in resultado.stdout.splitlines()
                    if any(paquete in linea.lower() for paquete in PAQUETES_RELEVANTES)
                ]
                self._responder_json({"ok": True, "paquetes": lineas})

            else:
                self._responder_json({"ok": False, "error": "ruta no encontrada"}, 404)

        except Exception as e:
            self._responder_json({"ok": False, "error": str(e)}, 500)

    def log_message(self, formato, *args):
        pass


def main():
    if not license_client.api_configurada():
        print("[AVISO] Editá license_config.py y poné la URL de tu proyecto de Vercel.")

    servidor = socketserver.ThreadingTCPServer(("127.0.0.1", PUERTO), PanelHandler)
    servidor.daemon_threads = True
    url = license_config.API_URL

    print("=" * 56)
    print(" Puente local - Pesca Automática")
    print("=" * 56)
    print(f" Panel online : {url}")
    print(f" Puente local : http://127.0.0.1:{PUERTO}")
    print(" Dejá esta ventana abierta mientras uses el panel.")
    print("=" * 56)

    if license_client.api_configurada():
        threading.Timer(0.8, lambda: webbrowser.open(url)).start()

    try:
        servidor.serve_forever()
    except KeyboardInterrupt:
        pass
    finally:
        servidor.server_close()


if __name__ == "__main__":
    main()
