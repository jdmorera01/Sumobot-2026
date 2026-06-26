# SARA-01 and SARA-02
# Robótica
# Colegio San Rafael de Atenas

import board
import keypad
from ideaboard import IdeaBoard
from time import sleep, monotonic
from hcsr04 import HCSR04
import random


# ---------------- CONFIGURACIÓN GENERAL ----------------

# MÁS ALTO = detecta el borde antes
VALOR_CRITICO = 4050

# lectura > 4050  -> negro  -> seguro
# lectura <= 4050 -> blanco -> borde

DISTANCIA_ATAQUE = 60

# VELOCIDADES AJUSTADAS
VELOCIDAD_ATAQUE = 0.68
VELOCIDAD_BUSQUEDA = 0.32
VELOCIDAD_ESCAPE = 0.30

# REVISA MÁS RÁPIDO EL BORDE
TIEMPO_REVISION = 0.005

# TIEMPOS MÁS CORTOS PARA MENOS INERCIA
TIEMPO_ATAQUE = 0.12

sonar = HCSR04(board.IO25, board.IO26)

ib = IdeaBoard()

keys = keypad.Keys((board.IO0,), value_when_pressed=False, pull=True)

# Orden de sensores:
# sen1 = adelante izquierdo
# sen2 = adelante derecho
# sen3 = atrás izquierdo
# sen4 = atrás derecho
sen1 = ib.AnalogIn(board.IO36)
sen2 = ib.AnalogIn(board.IO39)
sen3 = ib.AnalogIn(board.IO34)
sen4 = ib.AnalogIn(board.IO35)

infrarrojos = [sen1, sen2, sen3, sen4]


# ---------------- FUNCIONES PARA SENSORES IR ----------------

def arreglo_a_entero(bits):
    valor = 0

    for bit in bits:
        valor = (valor << 1) | bit

    return valor


def leer_borde(infrarrojos, valor_critico=VALOR_CRITICO):

    return [int(sen.value <= valor_critico) for sen in infrarrojos]


def estado_borde(infrarrojos, valor_critico=VALOR_CRITICO):

    sensores = leer_borde(infrarrojos, valor_critico)

    return arreglo_a_entero(sensores)


def imprimir_sensores():

    valores = [sen.value for sen in infrarrojos]
    bits = leer_borde(infrarrojos, VALOR_CRITICO)
    status = estado_borde(infrarrojos, VALOR_CRITICO)

    print("Lecturas:", valores)
    print("Borde:", bits, "Status:", status)


# ---------------- FUNCIONES DE MOVIMIENTO ----------------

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

    ib.pixel = (150, 255, 0)
    motores(-speed, -speed)
    sleep(t)


def left(t, speed):

    ib.pixel = (50, 55, 100)
    motores(-speed, speed)
    sleep(t)


def right(t, speed):

    ib.pixel = (50, 55, 100)
    motores(speed, -speed)
    sleep(t)


def randomTurn(t, speed):

    direccion = random.choice([-1, 1])

    ib.pixel = (255, 0, 0)

    motores(direccion * -speed, direccion * speed)

    sleep(t)


def girar_busqueda(t, speed):

    direccion = random.choice([-1, 1])

    ib.pixel = (50, 55, 100)

    motores(
        direccion * speed,
        direccion * -speed
    )

    sleep(t)


def wiggle_forward(t, n, speed):

    for i in range(n):

        ib.pixel = (0, 0, 255)

        motores(-speed, speed)
        sleep(t)

        motores(speed, -speed)
        sleep(t)

        motores(speed, speed)
        sleep(t)

    stop()


# ---------------- FUNCIONES DEL ULTRASONIDO ----------------

def medir_distancia():

    try:
        distancia = sonar.dist_cm()
        return distancia

    except:
        return -1


def enemigo_detectado():

    distancia = medir_distancia()

    print("Distancia:", distancia)

    if distancia > -1 and distancia < DISTANCIA_ATAQUE:
        return True

    return False


def scan():
    """
    Búsqueda optimizada:
    NO se detiene completamente.
    """

    direccion = random.choice([-1, 1])

    max_count = 8
    count = 0

    while count < max_count:

        # PRIMERO revisar borde
        status = estado_borde(infrarrojos, VALOR_CRITICO)

        if status != 0:
            corregir_por_borde(status)
            return False

        distancia = medir_distancia()

        print("Scan distancia:", distancia)

        if distancia > -1 and distancia < DISTANCIA_ATAQUE:
            return True

        ib.pixel = (50, 55, 100)

        motores(
            direccion * VELOCIDAD_BUSQUEDA,
            direccion * -VELOCIDAD_BUSQUEDA
        )

        sleep(0.05)

        count += 1

    return False


# ---------------- EVASIÓN DE BORDE ----------------

def corregir_por_borde(status):

    stop()
    sleep(0.02)

    # Adelante izquierdo
    if status == 8:

        ib.pixel = (255, 0, 0)

        backward(0.18, VELOCIDAD_ESCAPE)
        right(0.18, VELOCIDAD_ESCAPE)

    # Adelante derecho
    elif status == 4:

        ib.pixel = (255, 0, 0)

        backward(0.18, VELOCIDAD_ESCAPE)
        left(0.18, VELOCIDAD_ESCAPE)

    # Ambos delanteros
    elif status == 12:

        ib.pixel = (255, 0, 0)

        backward(0.28, VELOCIDAD_ESCAPE)
        randomTurn(0.20, VELOCIDAD_ESCAPE)

    # Atrás izquierdo
    elif status == 2:

        ib.pixel = (0, 0, 255)

        forward(0.18, VELOCIDAD_ESCAPE)
        right(0.15, VELOCIDAD_ESCAPE)

    # Atrás derecho
    elif status == 1:

        ib.pixel = (0, 0, 255)

        forward(0.18, VELOCIDAD_ESCAPE)
        left(0.15, VELOCIDAD_ESCAPE)

    # Ambos traseros
    elif status == 3:

        ib.pixel = (0, 0, 255)

        wiggle_forward(0.05, 2, 0.7)

    else:

        ib.pixel = (255, 0, 0)

        backward(0.22, VELOCIDAD_ESCAPE)
        randomTurn(0.22, VELOCIDAD_ESCAPE)

    stop()


def forwardCheck(t, speed, valor_critico=VALOR_CRITICO):

    inicio = monotonic()

    while monotonic() - inicio < t:

        # REVISIÓN DE BORDE PRIMERO
        status = estado_borde(infrarrojos, valor_critico)

        if status != 0:

            print("PELIGRO BORDE:", status)

            corregir_por_borde(status)

            return

        ib.pixel = (0, 255, 0)

        motores(speed, speed)

        sleep(TIEMPO_REVISION)

    # NO detener completamente para mantener presión
    motores(speed * 0.2, speed * 0.2)


# ---------------- BOTÓN DE INICIO ----------------

def esperar_boton():

    print("Esperando botón...")

    ib.pixel = (255, 100, 0)

    while True:

        event = keys.events.get()

        if event and event.released:

            print("Botón soltado. Iniciando...")

            ib.pixel = (0, 255, 0)

            sleep(0.2)

            ib.pixel = (0, 0, 0)

            return


# ---------------- CÓDIGO PRINCIPAL ----------------

stop()

esperar_boton()

while True:

    # PRIORIDAD ABSOLUTA:
    # NO CAERSE

    status = estado_borde(infrarrojos, VALOR_CRITICO)

    print("Estado borde:", status)

    if status != 0:

        corregir_por_borde(status)

        continue

    # SI VE ENEMIGO -> ATAQUE

    if enemigo_detectado():

        forwardCheck(
            TIEMPO_ATAQUE,
            VELOCIDAD_ATAQUE,
            VALOR_CRITICO
        )

        sleep(0.01)

    # SI NO VE -> BUSCAR

    else:

        encontrado = scan()

        if encontrado:

            forwardCheck(
                TIEMPO_ATAQUE,
                VELOCIDAD_ATAQUE,
                VALOR_CRITICO
            )

        else:

            girar_busqueda(
                0.08,
                VELOCIDAD_BUSQUEDA
            )

        sleep(0.01)			