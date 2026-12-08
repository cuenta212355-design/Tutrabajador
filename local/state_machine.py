"""
Máquina de estados de la pesca automática.

Estados:
    ESPERANDO           -> el sistema está inactivo (F6 no activado)
    LANZAR_ANZUELO       -> se presiona K y se espera el tiempo inicial
    ESPERAR_INDICADOR    -> se analiza la región buscando verde (con confirmación multi-frame)
    CAPTURAR             -> se presiona ESPACIO
    ESPERAR_RESULTADO    -> pausa antes de volver a lanzar

Importante: ESPACIO nunca se presiona justo después de K. Solo se
presiona cuando se confirma que la FLECHA ROJA está alineada con la
ZONA VERDE durante FRAMES_CONFIRMACION frames consecutivos. No basta
con que la zona verde sea visible: la flecha tiene que haber llegado
hasta ahí.

COMPENSACIÓN DE LATENCIA (por qué a veces presionaba antes/después)
--------------------------------------------------------------------
Entre el instante en que se captura el frame donde la flecha SE VE
alineada y el instante en que la tecla realmente se presiona, pasa un
tiempo real (nada de esto es instantáneo): capturar la pantalla,
convertir a HSV y analizar los píxeles, y el propio bucle principal
que llama a tick() cada ~20ms. Como la flecha se sigue moviendo
durante todo ese tiempo, si el bot solo mira "¿está alineada AHORA?"
termina presionando ESPACIO un poco tarde (la flecha ya se movió y
salió de la zona) o, si venía frenando, un poco antes.

Para corregir esto, este módulo ahora estima la VELOCIDAD de la
flecha (con qué rapidez y en qué dirección se mueve, en píxeles por
segundo) comparando el frame actual con el anterior, y usa esa
velocidad para PREDECIR dónde va a estar la flecha dentro de
ANTICIPACION_SEGUNDOS (el tiempo que históricamente tarda el resto
del pipeline en reaccionar). La condición de "alineado" se evalúa
sobre esa posición predicha, no sobre la posición cruda del frame.
Si notás que sigue presionando tarde, subí ANTICIPACION_SEGUNDOS en
config.py; si empieza a presionar demasiado pronto, bajalo (podés
ponerlo en 0 para volver al comportamiento sin predicción).
"""

import time
from enum import Enum, auto


class Estado(Enum):
    ESPERANDO = auto()
    LANZAR_ANZUELO = auto()
    ESPERAR_INDICADOR = auto()
    CAPTURAR = auto()
    ESPERAR_RESULTADO = auto()


class FishingStateMachine:
    def __init__(self, capture, detector, input_ctrl, cfg, logger):
        self.capture = capture
        self.detector = detector
        self.input_ctrl = input_ctrl
        self.cfg = cfg
        self.log = logger

        self.activo = False
        self.estado = Estado.ESPERANDO

        self._frame_interval = 1.0 / cfg.DETECTION_FPS
        self._ultimo_frame_ts = 0.0

        self._frames_alineados_consecutivos = 0
        self._ultimo_disparo_ts = 0.0

        # Seguimiento de velocidad de la flecha roja (para predicción).
        self._prev_red_y = None
        self._prev_red_ts = None
        self._velocidad_ema = None  # px/segundo, suavizada

        self._ts_estado = time.time()

    # ---------- Control externo ----------
    def toggle(self):
        self.activo = not self.activo
        estado_txt = "ACTIVADA" if self.activo else "DESACTIVADA"
        self.log(f"[F6] Pesca automática {estado_txt}")
        if self.activo:
            self._cambiar_estado(Estado.LANZAR_ANZUELO)
        else:
            self._cambiar_estado(Estado.ESPERANDO)

    def detener(self):
        self.activo = False
        self._cambiar_estado(Estado.ESPERANDO)

    # ---------- Bucle principal (llamar repetidamente, no en un while pegado) ----------
    def tick(self):
        """
        Debe llamarse en un bucle externo que ya limita el ritmo
        general del programa (ver main.py). Este método decide
        internamente si corresponde o no analizar un nuevo frame,
        para respetar DETECTION_FPS incluso si se llama más seguido.
        """
        if not self.activo:
            return

        if self.estado == Estado.LANZAR_ANZUELO:
            self._estado_lanzar_anzuelo()
        elif self.estado == Estado.ESPERAR_INDICADOR:
            self._estado_esperar_indicador()
        elif self.estado == Estado.CAPTURAR:
            self._estado_capturar()
        elif self.estado == Estado.ESPERAR_RESULTADO:
            self._estado_esperar_resultado()

    # ---------- Implementación de cada estado ----------
    def _estado_lanzar_anzuelo(self):
        self.log("Lanzando anzuelo (K)...")
        self.input_ctrl.press_lanzar(self.cfg.TECLA_LANZAR)
        self._frames_alineados_consecutivos = 0
        self._prev_red_y = None
        self._prev_red_ts = None
        self._velocidad_ema = None
        self._cambiar_estado(Estado.ESPERAR_INDICADOR)
        # Pequeña pausa antes de empezar a analizar, para no
        # gastar ciclos mientras el anzuelo todavía va cayendo.
        time.sleep(self.cfg.TIEMPO_DESPUES_DE_LANZAR)

    def _estado_esperar_indicador(self):
        # Respeta el límite de FPS de detección
        ahora = time.time()
        if ahora - self._ultimo_frame_ts < self._frame_interval:
            return
        self._ultimo_frame_ts = ahora

        # Si pasa demasiado tiempo sin indicador, se relanza el anzuelo
        if ahora - self._ts_estado > self.cfg.TIEMPO_MAXIMO_ESPERA_INDICADOR:
            self.log("No se detectó el indicador a tiempo. Relanzando...")
            self._cambiar_estado(Estado.LANZAR_ANZUELO)
            return

        frame = self.capture.capture()
        info = self.detector.analizar(frame)

        y_predicho = None
        velocidad = None
        alineado = False

        if info["green_y_range"] is not None and info["red_y_center"] is not None:
            y_predicho, velocidad = self._predecir_posicion(info["red_y_center"], ahora)
            y_min, y_max = info["green_y_range"]
            margen = self.cfg.MARGEN_ALINEACION_PX
            alineado = (y_min - margen) <= y_predicho <= (y_max + margen)
        else:
            # Se perdió de vista la flecha o la zona verde: no tiene
            # sentido seguir arrastrando una velocidad vieja, así que
            # se reinicia el seguimiento para el próximo frame válido.
            self._prev_red_y = None
            self._prev_red_ts = None
            self._velocidad_ema = None

        if self.cfg.MOSTRAR_LOGS_DETALLADOS:
            self.log(
                f"  verde={info['green_pixels']}px "
                f"rango_y={info['green_y_range']}  "
                f"rojo={info['red_pixels']}px "
                f"y_centro={info['red_y_center']} "
                f"y_predicho={y_predicho} "
                f"vel_px_s={None if velocidad is None else round(velocidad, 1)}  "
                f"alineado={alineado}"
            )

        if alineado:
            self._frames_alineados_consecutivos += 1
        else:
            self._frames_alineados_consecutivos = 0

        if self._frames_alineados_consecutivos >= self.cfg.FRAMES_CONFIRMACION:
            self.log(
                f"Flecha alineada con la zona verde "
                f"(verde={info['green_pixels']}px, rojo={info['red_pixels']}px). Capturando..."
            )
            self._cambiar_estado(Estado.CAPTURAR)

    def _estado_capturar(self):
        ahora = time.time()
        if ahora - self._ultimo_disparo_ts < self.cfg.COOLDOWN_CAPTURA:
            # Todavía en cooldown, no se debe presionar de nuevo
            return

        self.input_ctrl.press_capturar(self.cfg.TECLA_CAPTURAR)
        self._ultimo_disparo_ts = ahora
        self.log("¡Pez capturado! (ESPACIO)")
        self._cambiar_estado(Estado.ESPERAR_RESULTADO)

    def _estado_esperar_resultado(self):
        ahora = time.time()
        if ahora - self._ts_estado >= self.cfg.TIEMPO_ESPERA_RESULTADO:
            self._cambiar_estado(Estado.LANZAR_ANZUELO)

    # ---------- Predicción de posición (compensación de latencia) ----------
    def _predecir_posicion(self, red_y_actual, ahora):
        """
        Estima la velocidad vertical de la flecha (px/segundo) comparando
        con la lectura anterior, la suaviza con un promedio móvil
        exponencial para no reaccionar a ruido de un solo frame, y
        devuelve la posición Y predicha dentro de
        cfg.ANTICIPACION_SEGUNDOS, junto con la velocidad usada.
        """
        anticipacion = getattr(self.cfg, "ANTICIPACION_SEGUNDOS", 0.0)
        velocidad_instantanea = None

        if self._prev_red_y is not None and self._prev_red_ts is not None:
            dt = ahora - self._prev_red_ts
            if dt > 0:
                velocidad_instantanea = (red_y_actual - self._prev_red_y) / dt

        if velocidad_instantanea is not None:
            if self._velocidad_ema is None:
                self._velocidad_ema = velocidad_instantanea
            else:
                # alpha=0.5: mitad peso al valor nuevo, mitad al histórico.
                self._velocidad_ema = 0.5 * velocidad_instantanea + 0.5 * self._velocidad_ema

        self._prev_red_y = red_y_actual
        self._prev_red_ts = ahora

        if self._velocidad_ema is None or anticipacion <= 0:
            return red_y_actual, self._velocidad_ema

        prediccion = red_y_actual + self._velocidad_ema * anticipacion
        return prediccion, self._velocidad_ema

    # ---------- Utilidad ----------
    def _cambiar_estado(self, nuevo_estado):
        self.estado = nuevo_estado
        self._ts_estado = time.time()
