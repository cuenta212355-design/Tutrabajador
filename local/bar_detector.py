"""
Detector de alineación para la barra de pesca.

El minijuego real no es "aparece verde -> presiona espacio".
Es una barra vertical con:
    - Una ZONA VERDE fija (el objetivo).
    - Una FLECHA ROJA que se mueve hacia arriba/abajo dentro de la barra.

Hay que presionar ESPACIO solo cuando la flecha roja está DENTRO
(o muy cerca) del rango vertical que ocupa la zona verde. Si solo
se detecta "hay verde", el sistema dispara apenas la zona verde
aparece, sin importar en qué posición está la flecha todavía —
eso es exactamente el bug de "dispara antes de tiempo cuando la
flecha viene bajando".

Este módulo detecta ambos colores por separado, calcula el rango
vertical (eje Y) que ocupa cada uno dentro de la región, y solo
reporta "alineado" cuando se superponen (con un margen configurable
en píxeles).
"""

import cv2
import numpy as np


class BarAlignmentDetector:
    def __init__(
        self,
        green_h_min, green_h_max, green_s_min, green_s_max, green_v_min, green_v_max,
        red_h1_min, red_h1_max, red_h2_min, red_h2_max,
        red_s_min, red_s_max, red_v_min, red_v_max,
        min_green_pixels, min_red_pixels, margen_px,
    ):
        self.set_green_range(green_h_min, green_h_max, green_s_min, green_s_max, green_v_min, green_v_max)
        self.set_red_range(red_h1_min, red_h1_max, red_h2_min, red_h2_max, red_s_min, red_s_max, red_v_min, red_v_max)
        self.min_green_pixels = min_green_pixels
        self.min_red_pixels = min_red_pixels
        self.margen_px = margen_px

    # ---------- Configuración ----------
    def set_green_range(self, h_min, h_max, s_min, s_max, v_min, v_max):
        self.green_lower = np.array([h_min, s_min, v_min], dtype=np.uint8)
        self.green_upper = np.array([h_max, s_max, v_max], dtype=np.uint8)

    def set_red_range(self, h1_min, h1_max, h2_min, h2_max, s_min, s_max, v_min, v_max):
        # El rojo en HSV está en los dos extremos del círculo de matiz (Hue),
        # por eso se necesitan dos rangos: uno cerca de 0 y otro cerca de 179.
        self.red_lower1 = np.array([h1_min, s_min, v_min], dtype=np.uint8)
        self.red_upper1 = np.array([h1_max, s_max, v_max], dtype=np.uint8)
        self.red_lower2 = np.array([h2_min, s_min, v_min], dtype=np.uint8)
        self.red_upper2 = np.array([h2_max, s_max, v_max], dtype=np.uint8)

    def set_min_pixels(self, min_green_pixels, min_red_pixels):
        self.min_green_pixels = min_green_pixels
        self.min_red_pixels = min_red_pixels

    def set_margen(self, margen_px):
        self.margen_px = margen_px

    # ---------- Detección ----------
    def analizar(self, frame_bgr):
        """
        Devuelve un diccionario con toda la información relevante:
            alineado          -> True si la flecha está sobre la zona verde
            zona_visible       -> True si hay suficiente verde para confiar en la lectura
            flecha_visible      -> True si hay suficiente rojo para confiar en la lectura
            green_pixels, red_pixels
            green_y_range      -> (y_min, y_max) de la zona verde, o None
            red_y_center        -> posición Y del centro de la flecha, o None
            green_mask, red_mask (para depuración / calibración visual)
        """
        hsv = cv2.cvtColor(frame_bgr, cv2.COLOR_BGR2HSV)

        green_mask = cv2.inRange(hsv, self.green_lower, self.green_upper)
        red_mask = cv2.bitwise_or(
            cv2.inRange(hsv, self.red_lower1, self.red_upper1),
            cv2.inRange(hsv, self.red_lower2, self.red_upper2),
        )

        green_pixels = int(cv2.countNonZero(green_mask))
        red_pixels = int(cv2.countNonZero(red_mask))

        zona_visible = green_pixels >= self.min_green_pixels
        flecha_visible = red_pixels >= self.min_red_pixels

        green_y_range = None
        red_y_center = None
        alineado = False

        if zona_visible:
            filas_con_verde = np.where(green_mask.any(axis=1))[0]
            if filas_con_verde.size > 0:
                green_y_range = (int(filas_con_verde.min()), int(filas_con_verde.max()))

        if flecha_visible:
            ys_rojo = np.where(red_mask.any(axis=1))[0]
            if ys_rojo.size > 0:
                red_y_center = int(round(ys_rojo.mean()))

        if green_y_range is not None and red_y_center is not None:
            y_min, y_max = green_y_range
            alineado = (y_min - self.margen_px) <= red_y_center <= (y_max + self.margen_px)

        return {
            "alineado": alineado,
            "zona_visible": zona_visible,
            "flecha_visible": flecha_visible,
            "green_pixels": green_pixels,
            "red_pixels": red_pixels,
            "green_y_range": green_y_range,
            "red_y_center": red_y_center,
            "green_mask": green_mask,
            "red_mask": red_mask,
        }
