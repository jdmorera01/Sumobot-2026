# SARA-01 and SARA-02
# Robótica
# Colegio San Rafael de Atenas

import board
import keypad
from ideaboard import IdeaBoard
from time import sleep, monotonic
from hcsr04 import HCSR04
import random


# =========================================================
# CONFIGURACIÓN
# =========================================================

# Detectar borde antes
VALOR_CRITICO = 4080

# Distancia para detectar enemigo
DISTANCIA_ATAQUE = 14

# Velocidades
VELOCIDAD_ATAQUE = 0.68
VELOCIDAD_EMPUJE = 0.92
VELOCIDAD_BUSQUEDA = 0.20
VELOCIDAD_ESCAPE = 0.40

# Tiempos
TIEMPO_REVISION = 0.004
TIEMPO_ATAQUE = 0.08
TIEMPO_EMPUJE = 0.18


# =========================================================
# HARDWARE
# =========================================================

sonar = HCSR04(board.IO25, board.IO26)

ib = IdeaBoard()

keys = keypad.Keys(
    (board.IO0,),
    value_when_pressed=False,
    pull=True
)

# Sensores IR
sen1 = ib.AnalogIn(board.IO36)
sen2 = ib.AnalogIn(board.IO39)
sen3 = ib.AnalogIn(board.IO34)
sen4 = ib.AnalogIn(board.IO35)

infrarrojos = [sen1, sen2, sen3, sen4]


# =========================================================
# FUNCIONES IR
# =========================================================

def arreglo_a_entero(bits):

    valor = 0

    for bit in bits:
        valor = (valor << 1) | bit

    return valor


def leer_borde(
    infrarrojos,
    valor_critico=VALOR_CRITICO
):

    return [
        int(sen.value <= valor_critico)
        for sen in infrarrojos
    ]


def estado_borde(
    infrarrojos,
    valor_critico=VALOR_CRITICO
):

    sensores = leer_borde(
        infrarrojos,
        valor_critico
    )

    return arreglo_a_entero(sensores)


def imprimir_sensores():

    valores = [sen.value for sen in infrarrojos]

    bits = leer_borde(
        infrarrojos,
        VALOR_CRITICO
    )

    status = estado_borde(
        infrarrojos,
        VALOR_CRITICO
    )

    print("Lecturas:", valores)
    print("Borde:", bits)
    print("Status:", status)


# =========================================================
# MOTORES
# =========================================================

def motores(m1, m2):

    ib.motor_1.throttle = m1
    ib.motor_2.throttle = m2


def stop():

    ib.pixel = (0, 0, 0)

    motores(0, 0)


def forward(t, speed):

    ib.pixel = (0, 255, 0)

    motores(speed, speed)

    sleep(t)


def backward(t, speed):

    ib.pixel = (255, 120, 0)

    motores(-speed, -speed)

    sleep(t)


def left(t, speed):

    motores(-speed, speed)

    sleep(t)


def right(t, speed):

    motores(speed, -speed)

    sleep(t)


def randomTurn(t, speed):

    direccion = random.choice([-1, 1])

    motores(
        direccion * -speed,
        direccion * speed
    )

    sleep(t)


# =========================================================
# ULTRASONIDO
# =========================================================

def medir_distancia():

    try:

        distancia = sonar.dist_cm()

        return distancia

    except:

        return -1


def enemigo_detectado():

    distancia = medir_distancia()

    print("Distancia:", distancia)

    if (
        distancia > -1
        and
        distancia < DISTANCIA_ATAQUE
    ):

        return True

    return False


# =========================================================
# EVITAR BORDE
# =========================================================

def corregir_por_borde(status):

    stop()

    sleep(0.02)

    # adelante izquierdo
    if status == 8:

        backward(0.18, VELOCIDAD_ESCAPE)
        right(0.18, VELOCIDAD_ESCAPE)

    # adelante derecho
    elif status == 4:

        backward(0.18, VELOCIDAD_ESCAPE)
        left(0.18, VELOCIDAD_ESCAPE)

    # ambos delanteros
    elif status == 12:

        backward(0.28, VELOCIDAD_ESCAPE)
        randomTurn(0.22, VELOCIDAD_ESCAPE)

    # atrás izquierdo
    elif status == 2:

        forward(0.18, VELOCIDAD_ESCAPE)
        right(0.15, VELOCIDAD_ESCAPE)

    # atrás derecho
    elif status == 1:

        forward(0.18, VELOCIDAD_ESCAPE)
        left(0.15, VELOCIDAD_ESCAPE)

    # ambos atrás
    elif status == 3:

        forward(0.25, VELOCIDAD_ESCAPE)

    # casos raros
    else:

        backward(0.22, VELOCIDAD_ESCAPE)
        randomTurn(0.20, VELOCIDAD_ESCAPE)

    stop()


# =========================================================
# AVANCE CON REVISIÓN DE BORDE
# =========================================================

def forwardCheck(
    t,
    speed,
    valor_critico=VALOR_CRITICO
):

    inicio = monotonic()

    while monotonic() - inicio < t:

        status = estado_borde(
            infrarrojos,
            valor_critico
        )

        if status != 0:

            print("PELIGRO:", status)

            corregir_por_borde(status)

            return False

        motores(speed, speed)

        sleep(TIEMPO_REVISION)

    return True


# =========================================================
# ATAQUE FUERTE
# =========================================================

def ataque_fuerte():

    # acercamiento controlado
    seguro = forwardCheck(
        TIEMPO_ATAQUE,
        VELOCIDAD_ATAQUE,
        VALOR_CRITICO
    )

    if not seguro:
        return

    # revisar borde antes de empujar
    status = estado_borde(
        infrarrojos,
        VALOR_CRITICO
    )

    if status != 0:

        corregir_por_borde(status)

        return

    # EMPUJE FUERTE
    inicio = monotonic()

    while monotonic() - inicio < TIEMPO_EMPUJE:

        status = estado_borde(
            infrarrojos,
            VALOR_CRITICO
        )

        if status != 0:

            corregir_por_borde(status)

            return

        ib.pixel = (255, 0, 0)

        motores(
            VELOCIDAD_EMPUJE,
            VELOCIDAD_EMPUJE
        )

        sleep(0.003)


# =========================================================
# BÚSQUEDA
# =========================================================

def buscar():

    direccion = random.choice([-1, 1])

    motores(
        direccion * VELOCIDAD_BUSQUEDA,
        direccion * -VELOCIDAD_BUSQUEDA
    )

    sleep(0.045)


# =========================================================
# BOTÓN
# =========================================================

def esperar_boton():

    print("Esperando botón...")

    ib.pixel = (255, 100, 0)

    while True:

        event = keys.events.get()

        if event and event.released:

            print("Iniciando...")

            ib.pixel = (0, 255, 0)

            sleep(0.2)

            ib.pixel = (0, 0, 0)

            return


# =========================================================
# MAIN
# =========================================================

stop()

esperar_boton()

while True:

    # PRIORIDAD ABSOLUTA:
    # NO CAERSE

    status = estado_borde(
        infrarrojos,
        VALOR_CRITICO
    )

    print("Estado:", status)

    if status != 0:

        corregir_por_borde(status)

        continue

    # DETECTAR ENEMIGO

    if enemigo_detectado():

        ataque_fuerte()

    else:

        buscar()

    sleep(0.01)