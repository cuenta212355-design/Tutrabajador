"""
Utilidades de DPI (solo tienen efecto en Windows).

EL PROBLEMA QUE RESUELVE ESTE ARCHIVO
--------------------------------------
En Windows, si un proceso de Python **no** se marca explícitamente como
"DPI aware", el sistema operativo le miente sobre la resolución de
pantalla cuando hay escalado activo (100% no da problema, pero 125%,
150%, etc. sí). Cada librería puede reaccionar distinto a esa mentira:

- `tkinter` (usado en `calibrate.py` para dibujar el rectángulo con el
  mouse) a veces recibe coordenadas ya escaladas y a veces no, según la
  versión de Python/Tcl-Tk instalada.
- `mss` (usado para capturar la pantalla) captura en píxeles físicos
  reales de la tarjeta gráfica.

Si esas dos cosas no están de acuerdo, el rectángulo que dibujaste con
el mouse en `calibrate.py` **no coincide exactamente** con lo que
`mss` captura en `main.py`, aunque hayas calibrado en la misma PC. En
monitores con más resolución (por ejemplo 2560x1440), Windows casi
siempre viene configurado con un escalado mayor a 100% de fábrica, así
que este desfase aparece mucho más seguido ahí que en monitores más
chicos donde el escalado suele quedar en 100%. Esto explica el síntoma
de "en mi PC funciona perfecto, pero en la de mi amigo (2560x1440) el
espacio se presiona antes de que la flecha llegue a la zona verde": la
región capturada en tiempo real está desplazada respecto a la región
que se calibró visualmente.

La solución es forzar SIEMPRE el mismo modo ("Per-Monitor DPI Aware")
antes de crear cualquier ventana o de capturar pantalla, tanto en
`calibrate.py` como en `main.py`. Así ambos scripts ven exactamente
los mismos píxeles físicos, sin importar el escalado configurado en
Windows ni la resolución del monitor.

IMPORTANTE: `fijar_dpi_awareness()` debe llamarse **una sola vez, al
principio del programa**, antes de crear cualquier ventana de Tkinter
o de OpenCV y antes de instanciar `ScreenCapture`.
"""

import sys


def fijar_dpi_awareness():
    """
    Marca el proceso como "Per-Monitor DPI Aware" en Windows.
    En cualquier otro sistema operativo no hace nada (no falla).
    Es seguro llamarla varias veces.
    """
    if sys.platform != "win32":
        return

    import ctypes

    try:
        # PROCESS_PER_MONITOR_DPI_AWARE = 2
        # Disponible en Windows 8.1+. Es el modo más preciso: usa
        # siempre píxeles físicos reales, sin ningún reescalado
        # automático por parte de Windows.
        ctypes.windll.shcore.SetProcessDpiAwareness(2)
        return
    except Exception:
        pass

    try:
        # Alternativa para Windows más viejo (Vista/7/8) que no tiene
        # shcore.dll. Menos preciso (DPI aware "a nivel de sistema",
        # no por monitor), pero mejor que no marcar nada.
        ctypes.windll.user32.SetProcessDPIAware()
    except Exception:
        pass


def obtener_resolucion_pantalla():
    """
    Devuelve (ancho, alto) de la pantalla principal en píxeles
    FÍSICOS reales. Debe llamarse después de fijar_dpi_awareness()
    para que el valor sea correcto en pantallas con escalado.
    Si no se puede determinar (por ejemplo en Linux/Mac sin tkinter
    disponible aún), devuelve (None, None).
    """
    if sys.platform == "win32":
        try:
            import ctypes
            user32 = ctypes.windll.user32
            return user32.GetSystemMetrics(0), user32.GetSystemMetrics(1)
        except Exception:
            pass

    try:
        import tkinter as tk
        root = tk.Tk()
        root.withdraw()
        ancho = root.winfo_screenwidth()
        alto = root.winfo_screenheight()
        root.destroy()
        return ancho, alto
    except Exception:
        return None, None
