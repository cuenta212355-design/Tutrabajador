"""
==================================================
 CONFIGURACIÓN DEL SISTEMA DE PESCA AUTOMÁTICA
==================================================
Todos los valores importantes están aquí para que
puedas ajustarlos sin tocar el resto del código.

Si ejecutaste calibrate.py, la región y los rangos HSV
guardados en region_config.json sobrescribirán los
valores de aquí automáticamente al iniciar main.py.
"""

# ---------------- TECLAS ----------------
TECLA_LANZAR = "k"          # Lanzar anzuelo
TECLA_CAPTURAR = "space"    # Capturar el pez

TECLA_TOGGLE = "f6"         # Activar / desactivar la pesca automática
TECLA_SALIR = "f7"          # Cerrar el programa

# ---------------- ENTRADA DE TECLADO (simulación) ----------------
# Usa la librería 'keyboard' (probada como confiable en el juego real).
#
# TECLA_HOLD_TIME -> cuánto tiempo se mantiene presionada la tecla.
#                    Si a veces el juego "no ve" la K o el ESPACIO
#                    (falla intermitente, no siempre), subir este
#                    valor ayuda: 0.05 es muy justo si el juego tiene
#                    algo de lag o baja tasa de sondeo de teclado.
TECLA_HOLD_TIME = 0.08

# TECLA_PRE_DELAY -> pequeña pausa antes de presionar. Ayuda cuando
#                    otro evento de teclado (hotkey F6/F7, u otra
#                    tecla simulada) quedó procesándose justo antes;
#                    sin esto, dos eventos muy pegados a veces se pisan.
TECLA_PRE_DELAY = 0.02

# ---------------- REGIÓN DE DETECCIÓN ----------------
# Coordenadas en píxeles de pantalla (esquina superior izquierda + tamaño).
# Usa calibrate.py para encontrar estos valores fácilmente.
# IMPORTANTE: la barra de pesca es angosta y alta (vertical), no ancha.
# Estos valores son solo un punto de partida para 1600x900; recalibra
# siempre con calibrate.py mientras la barra esté visible en pantalla.
REGION_X = 700
REGION_Y = 300
REGION_ANCHO = 120
REGION_ALTO = 300

# ---------------- ZONA VERDE (objetivo, HSV) ----------------
# OpenCV usa H en el rango 0-179 (no 0-360).
GREEN_H_MIN = 40
GREEN_H_MAX = 85
GREEN_S_MIN = 80
GREEN_S_MAX = 255
GREEN_V_MIN = 80
GREEN_V_MAX = 255

# ---------------- FLECHA ROJA (indicador que se mueve, HSV) ----------------
# El rojo ocupa los dos extremos del círculo de matiz en HSV,
# por eso hay dos rangos (H1 cerca de 0, H2 cerca de 179).
RED_H1_MIN = 0
RED_H1_MAX = 10
RED_H2_MIN = 170
RED_H2_MAX = 179
RED_S_MIN = 120
RED_S_MAX = 255
RED_V_MIN = 120
RED_V_MAX = 255

# ---------------- DETECCIÓN ----------------
DETECTION_FPS = 15              # Veces por segundo que se analiza la región
MIN_GREEN_PIXELS = 60           # Píxeles verdes mínimos para confiar en la lectura de la zona
MIN_RED_PIXELS = 15             # Píxeles rojos mínimos para confiar en la lectura de la flecha
MARGEN_ALINEACION_PX = 6        # Tolerancia en píxeles entre la flecha y el borde de la zona verde
FRAMES_CONFIRMACION = 2         # Frames consecutivos que deben confirmar la ALINEACIÓN (no solo el verde)
COOLDOWN_CAPTURA = 0.5          # Segundos sin volver a presionar ESPACIO tras capturar

# ANTICIPACION_SEGUNDOS -> compensa la latencia real entre "el frame
# donde se ve alineada" y "el instante en que se presiona ESPACIO"
# (capturar pantalla + analizar + el propio bucle del programa).
# El bot estima la velocidad de la flecha y predice dónde va a estar
# dentro de este tiempo, en vez de mirar solo su posición actual.
#   - Si ESPACIO se presiona TARDE (la flecha ya pasó la zona verde
#     cuando dispara) -> subí este valor (por ejemplo 0.05, 0.08...).
#   - Si se presiona demasiado PRONTO (la flecha todavía no llegó)
#     -> bajalo, o ponelo en 0.0 para desactivar la predicción y
#     volver al comportamiento con la posición cruda del frame.
# Un buen punto de partida suele ser 1-2 veces el intervalo entre
# frames (1/DETECTION_FPS).
ANTICIPACION_SEGUNDOS = 0.05

# ---------------- TIEMPOS DEL CICLO DE PESCA ----------------
TIEMPO_DESPUES_DE_LANZAR = 2.0        # Espera tras presionar K antes de buscar el indicador
TIEMPO_MAXIMO_ESPERA_INDICADOR = 15.0 # Si no aparece el verde en este tiempo, se relanza
TIEMPO_ESPERA_RESULTADO = 3.0         # Espera tras capturar antes de lanzar de nuevo

# ---------------- LOGS ----------------
MOSTRAR_LOGS_DETALLADOS = False  # True = imprime el conteo de píxeles verdes en cada frame
