"""
Herramienta de calibración.

1) Selección de región con el mouse:
   Se abre una superposición semitransparente de pantalla completa.
   Arrastra el mouse para dibujar un rectángulo sobre TODA la barra
   de pesca (debe incluir el recorrido completo de la flecha y la
   zona verde, no solo un punto).

2) Ajuste de color en tiempo real:
   Se abre una ventana con la vista en vivo de la región, la máscara
   verde (zona objetivo), la máscara roja (flecha) y sliders para
   ambos colores más el margen de alineación. El texto de la ventana
   muestra "ALINEADO" en verde cuando el sistema presionaría ESPACIO.

Ejecuta la calibración MIENTRAS la barra de pesca esté visible en el
juego (durante un lanzamiento real), viendo la flecha moverse para
probar distintas posiciones.

Al terminar, presiona 'g' en la ventana de ajuste para guardar todo
en region_config.json (main.py lo carga automáticamente).

Ejecutar:
    python calibrate.py
"""

import json
import time
import tkinter as tk

import cv2
import numpy as np

import config as cfg
from screen_capture import ScreenCapture
from dpi_utils import fijar_dpi_awareness, obtener_resolucion_pantalla

# IMPORTANTE: esto tiene que ejecutarse antes de crear cualquier
# ventana (tkinter/OpenCV) o de capturar pantalla (mss). Si no, en
# monitores con escalado de Windows activo (por ejemplo casi
# cualquier pantalla 2560x1440 configurada de fábrica a 125%/150%)
# el rectángulo que dibujas con el mouse queda desalineado respecto
# a lo que realmente captura mss, y el bot termina presionando
# ESPACIO antes o después de tiempo. Ver dpi_utils.py para más
# detalle.
fijar_dpi_awareness()

REGION_CONFIG_FILE = "region_config.json"


def seleccionar_region_con_mouse():
    """
    Abre una ventana transparente de pantalla completa donde el usuario
    dibuja un rectángulo con el mouse. Devuelve (x, y, ancho, alto).
    """
    seleccion = {}

    root = tk.Tk()
    root.attributes("-fullscreen", True)
    root.attributes("-alpha", 0.25)
    root.configure(bg="black")
    root.attributes("-topmost", True)

    canvas = tk.Canvas(root, cursor="cross", bg="gray")
    canvas.pack(fill=tk.BOTH, expand=True)

    coords = {"x0": 0, "y0": 0, "rect": None}

    info = tk.Label(
        root,
        text="Arrastra un rectángulo sobre TODA la barra de pesca (flecha + zona verde). ESC para cancelar.",
        fg="white", bg="black", font=("Arial", 14),
    )
    info.place(relx=0.5, rely=0.03, anchor="n")

    def on_press(event):
        coords["x0"], coords["y0"] = event.x, event.y
        if coords["rect"]:
            canvas.delete(coords["rect"])
        coords["rect"] = canvas.create_rectangle(
            event.x, event.y, event.x, event.y, outline="lime", width=2
        )

    def on_drag(event):
        canvas.coords(coords["rect"], coords["x0"], coords["y0"], event.x, event.y)

    def on_release(event):
        x0, y0 = coords["x0"], coords["y0"]
        x1, y1 = event.x, event.y
        x, y = min(x0, x1), min(y0, y1)
        w, h = abs(x1 - x0), abs(y1 - y0)
        seleccion["region"] = (int(x), int(y), max(int(w), 10), max(int(h), 10))
        root.destroy()

    def on_escape(event):
        root.destroy()

    canvas.bind("<ButtonPress-1>", on_press)
    canvas.bind("<B1-Motion>", on_drag)
    canvas.bind("<ButtonRelease-1>", on_release)
    root.bind("<Escape>", on_escape)

    root.mainloop()
    return seleccion.get("region")


def ajustar_colores_en_vivo(region):
    """
    Muestra la región capturada en vivo junto con la máscara verde y
    la máscara roja, y permite ajustar los parámetros HSV de ambas
    (y el margen de alineación) con trackbars.
    Presiona 'g' para guardar y salir, 'q' para salir sin guardar.
    """
    x, y, w, h = region
    pantalla_ancho, pantalla_alto = obtener_resolucion_pantalla()
    capture = ScreenCapture(x, y, w, h)

    ventana = "Calibracion  |  'g' guardar  |  'q' salir sin guardar"
    cv2.namedWindow(ventana)

    cv2.createTrackbar("G: H min", ventana, cfg.GREEN_H_MIN, 179, lambda v: None)
    cv2.createTrackbar("G: H max", ventana, cfg.GREEN_H_MAX, 179, lambda v: None)
    cv2.createTrackbar("G: S min", ventana, cfg.GREEN_S_MIN, 255, lambda v: None)
    cv2.createTrackbar("G: S max", ventana, cfg.GREEN_S_MAX, 255, lambda v: None)
    cv2.createTrackbar("G: V min", ventana, cfg.GREEN_V_MIN, 255, lambda v: None)
    cv2.createTrackbar("G: V max", ventana, cfg.GREEN_V_MAX, 255, lambda v: None)
    cv2.createTrackbar("G: Min px", ventana, cfg.MIN_GREEN_PIXELS, 3000, lambda v: None)

    cv2.createTrackbar("R: H1 min", ventana, cfg.RED_H1_MIN, 179, lambda v: None)
    cv2.createTrackbar("R: H1 max", ventana, cfg.RED_H1_MAX, 179, lambda v: None)
    cv2.createTrackbar("R: H2 min", ventana, cfg.RED_H2_MIN, 179, lambda v: None)
    cv2.createTrackbar("R: H2 max", ventana, cfg.RED_H2_MAX, 179, lambda v: None)
    cv2.createTrackbar("R: S min", ventana, cfg.RED_S_MIN, 255, lambda v: None)
    cv2.createTrackbar("R: S max", ventana, cfg.RED_S_MAX, 255, lambda v: None)
    cv2.createTrackbar("R: V min", ventana, cfg.RED_V_MIN, 255, lambda v: None)
    cv2.createTrackbar("R: V max", ventana, cfg.RED_V_MAX, 255, lambda v: None)
    cv2.createTrackbar("R: Min px", ventana, cfg.MIN_RED_PIXELS, 1000, lambda v: None)

    cv2.createTrackbar("Margen px", ventana, cfg.MARGEN_ALINEACION_PX, 50, lambda v: None)

    resultado = None

    try:
        while True:
            frame = capture.capture()
            hsv = cv2.cvtColor(frame, cv2.COLOR_BGR2HSV)

            g_h_min = cv2.getTrackbarPos("G: H min", ventana)
            g_h_max = cv2.getTrackbarPos("G: H max", ventana)
            g_s_min = cv2.getTrackbarPos("G: S min", ventana)
            g_s_max = cv2.getTrackbarPos("G: S max", ventana)
            g_v_min = cv2.getTrackbarPos("G: V min", ventana)
            g_v_max = cv2.getTrackbarPos("G: V max", ventana)
            g_min_px = cv2.getTrackbarPos("G: Min px", ventana)

            r_h1_min = cv2.getTrackbarPos("R: H1 min", ventana)
            r_h1_max = cv2.getTrackbarPos("R: H1 max", ventana)
            r_h2_min = cv2.getTrackbarPos("R: H2 min", ventana)
            r_h2_max = cv2.getTrackbarPos("R: H2 max", ventana)
            r_s_min = cv2.getTrackbarPos("R: S min", ventana)
            r_s_max = cv2.getTrackbarPos("R: S max", ventana)
            r_v_min = cv2.getTrackbarPos("R: V min", ventana)
            r_v_max = cv2.getTrackbarPos("R: V max", ventana)
            r_min_px = cv2.getTrackbarPos("R: Min px", ventana)

            margen = cv2.getTrackbarPos("Margen px", ventana)

            green_mask = cv2.inRange(hsv, (g_h_min, g_s_min, g_v_min), (g_h_max, g_s_max, g_v_max))
            red_mask = cv2.bitwise_or(
                cv2.inRange(hsv, (r_h1_min, r_s_min, r_v_min), (r_h1_max, r_s_max, r_v_max)),
                cv2.inRange(hsv, (r_h2_min, r_s_min, r_v_min), (r_h2_max, r_s_max, r_v_max)),
            )

            green_px = int(cv2.countNonZero(green_mask))
            red_px = int(cv2.countNonZero(red_mask))

            zona_visible = green_px >= g_min_px
            flecha_visible = red_px >= r_min_px

            alineado = False
            green_y_range = None
            red_y_center = None

            if zona_visible:
                filas = np.where(green_mask.any(axis=1))[0]
                if filas.size > 0:
                    green_y_range = (int(filas.min()), int(filas.max()))
            if flecha_visible:
                filas_r = np.where(red_mask.any(axis=1))[0]
                if filas_r.size > 0:
                    red_y_center = int(round(filas_r.mean()))

            if green_y_range is not None and red_y_center is not None:
                y0, y1 = green_y_range
                alineado = (y0 - margen) <= red_y_center <= (y1 + margen)

            # Panel visual: original con líneas de referencia | máscara verde | máscara roja
            green_bgr = cv2.cvtColor(green_mask, cv2.COLOR_GRAY2BGR)
            green_bgr[:, :, 0] = 0
            green_bgr[:, :, 2] = 0
            red_bgr = cv2.cvtColor(red_mask, cv2.COLOR_GRAY2BGR)
            red_bgr[:, :, 0] = 0
            red_bgr[:, :, 1] = 0

            overlay = frame.copy()
            if green_y_range is not None:
                cv2.line(overlay, (0, green_y_range[0]), (w, green_y_range[0]), (0, 255, 0), 1)
                cv2.line(overlay, (0, green_y_range[1]), (w, green_y_range[1]), (0, 255, 0), 1)
            if red_y_center is not None:
                cv2.line(overlay, (0, red_y_center), (w, red_y_center), (0, 0, 255), 1)

            combinado = np.hstack([overlay, green_bgr, red_bgr])

            color_txt = (0, 255, 0) if alineado else (200, 200, 200)
            texto = f"verde={green_px}px rojo={red_px}px  {'ALINEADO' if alineado else ''}"
            cv2.putText(combinado, texto, (10, 20), cv2.FONT_HERSHEY_SIMPLEX, 0.55, color_txt, 2)

            cv2.imshow(ventana, combinado)

            tecla = cv2.waitKey(1) & 0xFF
            if tecla == ord("g"):
                resultado = {
                    "REGION_X": x, "REGION_Y": y,
                    "REGION_ANCHO": w, "REGION_ALTO": h,
                    "GREEN_H_MIN": g_h_min, "GREEN_H_MAX": g_h_max,
                    "GREEN_S_MIN": g_s_min, "GREEN_S_MAX": g_s_max,
                    "GREEN_V_MIN": g_v_min, "GREEN_V_MAX": g_v_max,
                    "MIN_GREEN_PIXELS": g_min_px,
                    "RED_H1_MIN": r_h1_min, "RED_H1_MAX": r_h1_max,
                    "RED_H2_MIN": r_h2_min, "RED_H2_MAX": r_h2_max,
                    "RED_S_MIN": r_s_min, "RED_S_MAX": r_s_max,
                    "RED_V_MIN": r_v_min, "RED_V_MAX": r_v_max,
                    "MIN_RED_PIXELS": r_min_px,
                    "MARGEN_ALINEACION_PX": margen,
                    # Resolución física de la pantalla al momento de
                    # calibrar. main.py la usa solo para avisar si esta
                    # calibración se está usando en una PC/monitor con
                    # otra resolución (no se aplica ningún reescalado
                    # automático de la región, porque eso podría
                    # desalinearla más en vez de corregirla: lo
                    # correcto siempre es recalibrar en cada PC).
                    "PANTALLA_ANCHO": pantalla_ancho,
                    "PANTALLA_ALTO": pantalla_alto,
                }
                break
            elif tecla == ord("q"):
                break

            time.sleep(1 / 30)  # limitado también en calibración, no a máxima velocidad
    finally:
        capture.close()
        cv2.destroyAllWindows()

    return resultado


def main():
    ancho, alto = obtener_resolucion_pantalla()
    print(f"Resolución de pantalla detectada: {ancho}x{alto}")
    print("Paso 1: dibuja con el mouse un rectángulo sobre TODA la barra de pesca")
    print("        (debe cubrir el recorrido completo de la flecha, de arriba a abajo).")
    region = seleccionar_region_con_mouse()
    if region is None:
        print("Selección cancelada.")
        return
    print(f"Región seleccionada: x={region[0]} y={region[1]} ancho={region[2]} alto={region[3]}")

    print("Paso 2: idealmente ten el juego lanzando la caña para ver la flecha moviéndose.")
    print("        Ajusta los sliders verdes y rojos hasta que cada máscara muestre SOLO")
    print("        su color correspondiente. El texto dirá 'ALINEADO' cuando corresponda")
    print("        presionar ESPACIO. Presiona 'g' para guardar, 'q' para salir sin guardar.")
    resultado = ajustar_colores_en_vivo(region)

    if resultado is None:
        print("Calibración cancelada, no se guardó nada.")
        return

    with open(REGION_CONFIG_FILE, "w", encoding="utf-8") as f:
        json.dump(resultado, f, indent=4, ensure_ascii=False)

    print(f"Calibración guardada en {REGION_CONFIG_FILE}")
    print("Ahora puedes ejecutar: python main.py")


if __name__ == "__main__":
    main()
