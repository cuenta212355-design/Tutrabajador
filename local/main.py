"""
Sistema de Pesca Automática
============================
Punto de entrada del programa.

Controles:
    F6 -> Activar / desactivar la pesca automática
    F7 -> Salir del programa

Ejecutar:
    python main.py
"""

import json
import os
import time
from datetime import datetime

import config as cfg
import keyboard

from screen_capture import ScreenCapture
from bar_detector import BarAlignmentDetector
from input_controller import InputController
from state_machine import FishingStateMachine
from dpi_utils import fijar_dpi_awareness, obtener_resolucion_pantalla
from license_client import exigir_licencia

# Sin key válida (ligada a esta PC) el bot no arranca.
exigir_licencia()

# Igual que en calibrate.py: hay que fijar esto antes de capturar
# pantalla, para que main.py vea exactamente los mismos píxeles
# físicos que calibrate.py vio al guardar region_config.json. Sin
# esto, en pantallas con escalado de Windows (típico en 2560x1440) la
# región capturada en vivo puede quedar desplazada respecto a la que
# se calibró, aunque sea la misma PC.
fijar_dpi_awareness()

REGION_CONFIG_FILE = "region_config.json"

# Bucle principal: ritmo bajo, nunca a máxima velocidad.
# Este intervalo es independiente del DETECTION_FPS interno de la
# máquina de estados; solo evita que el proceso consuma un núcleo
# de CPU al 100% haciendo polling sin sentido.
LOOP_SLEEP = 0.02  # ~50 comprobaciones por segundo, prácticamente sin costo


def log(mensaje):
    hora = datetime.now().strftime("%H:%M:%S")
    print(f"[{hora}] {mensaje}")


def cargar_calibracion_si_existe():
    """
    Si existe region_config.json (generado por calibrate.py),
    sobrescribe los valores de config.py en memoria.
    """
    if not os.path.exists(REGION_CONFIG_FILE):
        return
    try:
        with open(REGION_CONFIG_FILE, "r", encoding="utf-8") as f:
            datos = json.load(f)

        pantalla_calibracion = (datos.get("PANTALLA_ANCHO"), datos.get("PANTALLA_ALTO"))
        pantalla_actual = obtener_resolucion_pantalla()

        for clave, valor in datos.items():
            if hasattr(cfg, clave):
                setattr(cfg, clave, valor)
        log(f"Calibración cargada desde {REGION_CONFIG_FILE}")

        if None not in pantalla_calibracion and pantalla_calibracion != pantalla_actual:
            log("=" * 60)
            log("ADVERTENCIA: region_config.json fue calibrado en una "
                f"pantalla de {pantalla_calibracion[0]}x{pantalla_calibracion[1]}, "
                f"pero esta PC detecta {pantalla_actual[0]}x{pantalla_actual[1]}.")
            log("La región de detección casi seguro NO va a coincidir con "
                "la barra de pesca en esta pantalla (por eso el espacio se "
                "presiona antes/después de tiempo, o nunca).")
            log("Solución: cada PC/monitor necesita su propia calibración. "
                "Corré 'python calibrate.py' en ESTA PC y volvé a intentar.")
            log("=" * 60)
    except Exception as e:
        log(f"No se pudo cargar {REGION_CONFIG_FILE}: {e}")


def main():
    cargar_calibracion_si_existe()

    log("Iniciando sistema de pesca automática...")
    log(f"Región de detección: x={cfg.REGION_X} y={cfg.REGION_Y} "
        f"ancho={cfg.REGION_ANCHO} alto={cfg.REGION_ALTO}")
    log(f"F6 = activar/desactivar | F7 = salir")

    capture = ScreenCapture(cfg.REGION_X, cfg.REGION_Y, cfg.REGION_ANCHO, cfg.REGION_ALTO)
    detector = BarAlignmentDetector(
        cfg.GREEN_H_MIN, cfg.GREEN_H_MAX, cfg.GREEN_S_MIN, cfg.GREEN_S_MAX, cfg.GREEN_V_MIN, cfg.GREEN_V_MAX,
        cfg.RED_H1_MIN, cfg.RED_H1_MAX, cfg.RED_H2_MIN, cfg.RED_H2_MAX,
        cfg.RED_S_MIN, cfg.RED_S_MAX, cfg.RED_V_MIN, cfg.RED_V_MAX,
        cfg.MIN_GREEN_PIXELS, cfg.MIN_RED_PIXELS, cfg.MARGEN_ALINEACION_PX,
    )
    input_ctrl = InputController(
        hold_time=getattr(cfg, "TECLA_HOLD_TIME", 0.05),
        pre_delay=getattr(cfg, "TECLA_PRE_DELAY", 0.0),
    )
    maquina = FishingStateMachine(capture, detector, input_ctrl, cfg, log)

    salir = {"flag": False}

    def on_toggle():
        maquina.toggle()

    def on_salir():
        salir["flag"] = True

    # Los hotkeys de 'keyboard' no bloquean el teclado/mouse del usuario:
    # solo escuchan eventos, no interceptan ni consumen la pulsación.
    # Se registran con manejo de error explícito porque la causa más
    # común de "F6/F7 a veces no responde" es que 'keyboard' necesita
    # permisos de Administrador para engancharse a hotkeys globales:
    # si falta ese permiso, falla en silencio en vez de avisar.
    try:
        keyboard.add_hotkey(cfg.TECLA_TOGGLE, on_toggle)
        keyboard.add_hotkey(cfg.TECLA_SALIR, on_salir)
    except Exception as e:
        log(f"[ERROR] No se pudieron registrar los hotkeys F6/F7: {e}")
        log("Esto casi siempre significa que falta correr esta consola "
            "como Administrador. Cerrá el programa, abrí una consola "
            "'Ejecutar como administrador' y volvé a correr 'python main.py'.")
        input("Presioná Enter para salir...")
        return

    try:
        while not salir["flag"]:
            try:
                maquina.tick()
            except Exception as e:
                # El programa nunca debe caerse por un error puntual
                # de captura o detección; se registra y se continúa.
                log(f"[ERROR] {e}")
            time.sleep(LOOP_SLEEP)
    except KeyboardInterrupt:
        pass
    finally:
        log("Cerrando programa...")
        capture.close()
        keyboard.unhook_all_hotkeys()


if __name__ == "__main__":
    main()
