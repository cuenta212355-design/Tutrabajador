"""
Captura de pantalla ligera y limitada a una región específica.

Usa la librería 'mss', que es mucho más rápida y liviana que
alternativas como pyautogui.screenshot() para este tipo de tarea,
porque accede directamente a la API de captura del sistema
operativo sin pasar por PIL en cada frame.
"""

import mss
import numpy as np


class ScreenCapture:
    def __init__(self, region_x, region_y, region_ancho, region_alto):
        self._region = {
            "left": region_x,
            "top": region_y,
            "width": region_ancho,
            "height": region_alto,
        }
        # mss.mss() debe crearse una sola vez y reutilizarse.
        self._sct = mss.mss()

    def update_region(self, region_x, region_y, region_ancho, region_alto):
        """Permite cambiar la región en caliente (útil para calibración)."""
        self._region = {
            "left": region_x,
            "top": region_y,
            "width": region_ancho,
            "height": region_alto,
        }

    def capture(self):
        """
        Captura únicamente la región configurada.
        Devuelve un array numpy en formato BGR (compatible con OpenCV).

        Si 'mss' falla momentáneamente (por ejemplo un cambio de
        resolución, un monitor que se suspende, o una ventana de UAC
        tapando la pantalla un instante), reintenta una vez recreando
        el capturador en vez de dejar que la excepción se propague y
        haga perder ese frame de detección en el peor momento posible.
        """
        try:
            img = self._sct.grab(self._region)
        except Exception:
            self._sct.close()
            self._sct = mss.mss()
            img = self._sct.grab(self._region)

        frame = np.array(img)       # Formato nativo: BGRA
        return frame[:, :, :3]      # Se descarta el canal alpha -> BGR

    def close(self):
        self._sct.close()
