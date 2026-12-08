"""
Simulación de teclas para el bot de pesca.

Usa la librería 'keyboard', que envía la pulsación como un evento
normal de presionar + soltar (press + release), igual que si la
tocaras vos con el dedo. Esta es la versión que se probó como
confiable en el juego real: se dejó de lado a propósito la cadena de
métodos alternativos (scan code de hardware / pydirectinput) porque,
en la práctica, agregaba puntos de falla (elegía un método distinto
al que realmente funcionaba en esa PC) en vez de solucionarlos.

Única mejora agregada sobre el método simple: la liberación de la
tecla (`release`) está en un bloque `finally`, así que pase lo que
pase entre el press y el release (una excepción rara, un frame que
tarda de más, etc.) la tecla SIEMPRE se termina soltando. Sin esto,
un error puntual podía dejar la tecla "pegada" (por ejemplo ESPACIO
quedando presionado), lo que en muchos juegos rompe cualquier acción
posterior hasta que se suelta manualmente — una causa clásica de
"funciona la mayoría de las veces pero a veces se traba".

Nota: si en algún juego particular estas pulsaciones no llegan
(algunos juegos con protección anti-cheat o que usan DirectInput
puro las ignoran), la alternativa es reemplazar esta clase por una
basada en 'pydirectinput'. La interfaz pública (tap_key /
press_lanzar / press_capturar) es la misma, así que el resto del
programa no necesita cambios.
"""

import time

import keyboard


class InputController:
    def __init__(self, hold_time=0.05, pre_delay=0.0):
        """
        hold_time  -> cuánto tiempo (segundos) se mantiene la tecla
                       presionada antes de soltarla. Si el juego "no
                       ve" la tecla de vez en cuando (falla
                       intermitente, no siempre), subir este valor
                       (por ejemplo a 0.08-0.10) suele resolverlo: a
                       veces el juego tiene una tasa de sondeo de
                       teclado más baja que el pulso por defecto.
        pre_delay  -> pequeña pausa ANTES de presionar. Ayuda cuando
                       otro evento de teclado (un hotkey F6/F7, o la
                       tecla anterior del propio bot) quedó
                       procesándose justo antes; sin esto, dos
                       eventos muy pegados a veces se pisan.
        """
        self.hold_time = hold_time
        self.pre_delay = pre_delay

    def tap_key(self, key, hold_time=None):
        """
        Presiona y suelta una tecla de forma normal (no la deja
        pulsada). La liberación está garantizada con try/finally:
        pase lo que pase durante la espera, la tecla se suelta.
        """
        if self.pre_delay > 0:
            time.sleep(self.pre_delay)

        efectivo = self.hold_time if hold_time is None else hold_time

        keyboard.press(key)
        try:
            time.sleep(efectivo)
        finally:
            keyboard.release(key)

    def press_lanzar(self, tecla):
        self.tap_key(tecla)

    def press_capturar(self, tecla):
        self.tap_key(tecla)
