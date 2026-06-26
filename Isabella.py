# SARA-01 and SARA-02
# Robótica - Colegio San Rafael de Atenas
import board
import keypad
from ideaboard import IdeaBoard
from time import sleep, monotonic
from hcsr04 import HCSR04
import random
# ---------------- CONFIGURACIÓN GENERAL ----------------
VALOR_CRITICO = 4050
# Detecta más lejos
DISTANCIA_ATAQUE = 30.0
# MÁS POTENCIA Y DESPLAZAMIENTO
VELOCIDAD_ATAQUE = 0.82
VELOCIDAD_BUSQUEDA = 0.32
VELOCIDAD_ESCAPE = 0.85
# MÁS ESTABLE
TIEMPO_REVISION = 0.012
TIEMPO_ATAQUE = 0.13
# ---------------- HARDWARE ----------------
sonar = HCSR04(board.IO25, board.IO26)
ib = IdeaBoard()
keys = keypad.Keys(
    (board.IO0,),
    value_when_pressed=False,
    pull=True
)
sen1 = ib.AnalogIn(board.IO36)
sen2 = ib.AnalogIn(board.IO39)
sen3 = ib.AnalogIn(board.IO34)
sen4 = ib.AnalogIn(board.IO35)
infrarrojos = [sen1, sen2, sen3, sen4]
# ---------------- VARIABLES ----------------
ultimo_giro = 1
tiempo_ultimo_avistamiento = 0.0
TIEMPO_MEMORIA = 1.2
tiempo_cambio_busqueda = 0.0
duracion_fase_busqueda = 0.5
giro_aleatorio = 1
en_contraataque = False
tiempo_contraataque = 0.0
# ---------------- SENSORES ----------------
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
# ---------------- MOTORES ----------------
def motores(m1, m2):
    m1 = max(-1.0, min(1.0, m1))
    m2 = max(-1.0, min(1.0, m2))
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
    ib.pixel = (255, 150, 0)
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
    motores(
        direccion * -speed,
        direccion * speed
    )
    sleep(t)
# ---------------- ATAQUE ----------------
def ejecutar_ataque_inteligente(distancia):
    global ultimo_giro
    factor_cercania = 1.0 - (
        distancia / DISTANCIA_ATAQUE
    )
    factor_cercania = max(
        0.0,
        min(1.0, factor_cercania)
    )
    if ultimo_giro == 1:
        m1 = VELOCIDAD_ATAQUE
        m2 = VELOCIDAD_ATAQUE * (
            0.80 + (0.20 * factor_cercania)
        )
    else:
        m1 = VELOCIDAD_ATAQUE * (
            0.80 + (0.20 * factor_cercania)
        )
        m2 = VELOCIDAD_ATAQUE
    ib.pixel = (0, 255, 0)
    motores(m1, m2)
def forwardCheck_avanzado(
    t,
    distancia_actual,
    valor_critico=VALOR_CRITICO
):
    inicio = monotonic()
    while monotonic() - inicio < t:
        status = estado_borde(
            infrarrojos,
            valor_critico
        )
        if status != 0:
            corregir_por_borde(status)
            return
        ejecutar_ataque_inteligente(
            distancia_actual
        )
        sleep(TIEMPO_REVISION)
# ---------------- ULTRASONIDO ----------------
def medir_distancia():
    try:
        distancia = sonar.dist_cm()
        if distancia <= 2.0 or distancia > 150.0:
            return -1
        return distancia
    except:
        return -1
def enemigo_detectado():
    global tiempo_ultimo_avistamiento
    global en_contraataque
    distancia = medir_distancia()
    if (
        distancia > -1 and
        distancia < DISTANCIA_ATAQUE
    ):
        tiempo_ultimo_avistamiento = monotonic()
        en_contraataque = False
        return distancia
    return -1
# ---------------- ESCANEO ----------------
def scan():
    global ultimo_giro
    direccion = ultimo_giro
    max_count = 8
    count = 0
    while count < max_count:
        status = estado_borde(
            infrarrojos,
            VALOR_CRITICO
        )
        if status != 0:
            corregir_por_borde(status)
            return -1
        distancia = medir_distancia()
        if (
            distancia > -1 and
            distancia < DISTANCIA_ATAQUE
        ):
            return distancia
        ib.pixel = (50, 55, 100)
        motores(
            direccion * VELOCIDAD_BUSQUEDA * 1.25,
            direccion * -VELOCIDAD_BUSQUEDA * 1.25
        )
        sleep(0.08)
        count += 1
    return -1
# ---------------- BORDE ----------------
def corregir_por_borde(status):
    global en_contraataque
    global tiempo_contraataque
    global ultimo_giro
    motores(
        -0.5 * VELOCIDAD_ESCAPE,
        -0.5 * VELOCIDAD_ESCAPE
    )
    sleep(0.02)
    stop()
    if status == 8:
        backward(0.15, VELOCIDAD_ESCAPE)
        right(0.16, VELOCIDAD_ESCAPE)
        ultimo_giro = 1
    elif status == 4:
        backward(0.15, VELOCIDAD_ESCAPE)
        left(0.16, VELOCIDAD_ESCAPE)
        ultimo_giro = -1
    elif status == 12:
        backward(0.22, VELOCIDAD_ESCAPE)
        randomTurn(
            0.18,
            VELOCIDAD_ESCAPE
        )
    elif status == 2:
        forward(0.15, VELOCIDAD_ESCAPE)
        right(0.12, VELOCIDAD_ESCAPE)
        ultimo_giro = 1
    elif status == 1:
        forward(0.15, VELOCIDAD_ESCAPE)
        left(0.12, VELOCIDAD_ESCAPE)
        ultimo_giro = -1
    else:
        backward(0.20, VELOCIDAD_ESCAPE)
        randomTurn(
            0.18,
            VELOCIDAD_ESCAPE
        )
    stop()
    en_contraataque = True
    tiempo_contraataque = monotonic()
# ---------------- BOTÓN ----------------
def esperar_boton():
    print("Esperando botón...")
    ib.pixel = (255, 100, 0)
    while True:
        event = keys.events.get()
        if event and event.released:
            print("Iniciando...")
            ib.pixel = (0, 255, 0)
            sleep(0.1)
            ib.pixel = (0, 0, 0)
            return
# ---------------- INICIO ----------------
stop()
esperar_boton()
# Inicio ultra rápido
for _ in range(2):
    ib.pixel = (255, 100, 0)
    sleep(0.15)
    ib.pixel = (0, 0, 0)
    sleep(0.15)
# ---------------- PELEA ----------------
while True:
    t_actual = monotonic()
    # PRIORIDAD 1
    # BORDE
    status = estado_borde(
        infrarrojos,
        VALOR_CRITICO
    )
    if status != 0:
        corregir_por_borde(status)
        continue
    # PRIORIDAD 2
    # ENEMIGO
    dist_enemigo = enemigo_detectado()
    # ATAQUE
    if dist_enemigo > -1:
        forwardCheck_avanzado(
            TIEMPO_ATAQUE,
            dist_enemigo,
            VALOR_CRITICO
        )
        sleep(0.015)
    # CONTRAATAQUE
    elif (
        en_contraataque and
        (t_actual - tiempo_contraataque < 0.5)
    ):
        ib.pixel = (255, 0, 255)
        motores(0.82, 0.82)
        sleep(0.05)
    # MEMORIA
    elif (
        t_actual - tiempo_ultimo_avistamiento
        < TIEMPO_MEMORIA
    ):
        ib.pixel = (0, 255, 255)
        if ultimo_giro == 1:
            motores(
                VELOCIDAD_BUSQUEDA * 1.20,
                -VELOCIDAD_BUSQUEDA * 0.15
            )
        else:
            motores(
                -VELOCIDAD_BUSQUEDA * 0.15,
                VELOCIDAD_BUSQUEDA * 1.20
            )
        sleep(0.02)
    # BÚSQUEDA AVANZADA
    else:
        en_contraataque = False
        if (
            t_actual - tiempo_cambio_busqueda
            > duracion_fase_busqueda
        ):
            tiempo_cambio_busqueda = t_actual
            duracion_fase_busqueda = random.uniform(
                0.30,
                0.60
            )
            giro_aleatorio = random.choice(
                [1, 2, 3, 4]
            )
        # Giro normal
        if giro_aleatorio == 1:
            motores(
                VELOCIDAD_BUSQUEDA * ultimo_giro,
                -VELOCIDAD_BUSQUEDA * ultimo_giro
            )
        # Avance agresivo
        elif giro_aleatorio == 2:
            motores(
                VELOCIDAD_ATAQUE * 0.85,
                VELOCIDAD_ATAQUE * 0.55
            )
        # Giro inverso
        elif giro_aleatorio == 3:
            motores(
                -VELOCIDAD_BUSQUEDA * ultimo_giro,
                VELOCIDAD_BUSQUEDA * ultimo_giro
            )
        # Embestida sorpresa
        elif giro_aleatorio == 4:
            motores(
                VELOCIDAD_ATAQUE,
                VELOCIDAD_ATAQUE
            )
            sleep(0.08)
        dist_scan = scan()
        if dist_scan > -1:
            forwardCheck_avanzado(
                TIEMPO_ATAQUE,
                dist_scan,
                VALOR_CRITICO
            )
        sleep(0.015)