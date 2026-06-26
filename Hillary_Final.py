# =========================================================
# SARA-01 / SARA-02
# ROBOT SUMO - BRAVO & COUNTER-ATTACK EDITION
# =========================================================

import board
import keypad
from ideaboard import IdeaBoard
from time import sleep, monotonic
from hcsr04 import HCSR04
import random

# =========================================================
# CONFIG
# =========================================================

VALOR_CRITICO = 3990

DISTANCIA_BUSQUEDA = 60  
DISTANCIA_ATAQUE = 30
DISTANCIA_CHOQUE = 10     # ¡NUEVO! Distancia ultra corta (contacto o empuje del rival)

VELOCIDAD_MAX = 1.0       # ¡Potencia al 100% para el contraataque!
VELOCIDAD_CACERIA = 0.80  
VELOCIDAD_CRUCERO = 0.65  
VELOCIDAD_ESCAPE = 0.85

TIEMPO_REVISION = 0.001

SCAN_MIN = 0.08
SCAN_MAX = 0.18

# =========================================================
# HARDWARE Y VARIABLES DE MEMORIA
# =========================================================

sonar = HCSR04(board.IO25, board.IO26)
ib = IdeaBoard()

keys = keypad.Keys((board.IO0,), value_when_pressed=False, pull=True)

sen1 = ib.AnalogIn(board.IO36)
sen2 = ib.AnalogIn(board.IO39)
sen3 = ib.AnalogIn(board.IO34)
sen4 = ib.AnalogIn(board.IO35)

infrarrojos = [sen1, sen2, sen3, sen4]

ULTIMO_MOVIMIENTO = monotonic()
ULTIMAS_DISTANCIAS = [-1, -1, -1]

def actualizar_movimiento():
    global ULTIMO_MOVIMIENTO
    ULTIMO_MOVIMIENTO = monotonic()

# =========================================================
# UTILIDADES Y FILTROS
# =========================================================

def clamp(valor, minimo, maximo):
    return max(minimo, min(maximo, valor))

def motores(m1, m2):
    ib.motor_1.throttle = clamp(m1, -1, 1)
    ib.motor_2.throttle = clamp(m2, -1, 1)
    actualizar_movimiento()

def stop():
    motores(0, 0)
    ib.pixel = (0, 0, 0)

def leer_borde(infrarrojos, valor_critico=VALOR_CRITICO):
    return [1 if sen.value <= valor_critico else 0 for sen in infrarrojos]

def arreglo_a_entero(bits):
    valor = 0
    for bit in bits:
        valor = (valor << 1) | bit
    return valor

def estado_borde(infrarrojos, valor_critico=VALOR_CRITICO):
    return arreglo_a_entero(leer_borde(infrarrojos, valor_critico))

def medir_distancia():
    global ULTIMAS_DISTANCIAS
    try:
        d = sonar.dist_cm()
        if d <= 1 or d > 90: 
            d = -1
    except:
        d = -1
    
    ULTIMAS_DISTANCIAS.pop(0)
    ULTIMAS_DISTANCIAS.append(d)
    
    validas = [v for v in ULTIMAS_DISTANCIAS if v != -1]
    if validas:
        return sum(validas) / len(validas)
    return -1

def borde_detectado():
    status = estado_borde(infrarrojos, VALOR_CRITICO)
    if status != 0:
        sleep(0.002) 
        confirmacion = estado_borde(infrarrojos, VALOR_CRITICO)
        if confirmacion == status: 
            return confirmacion
    return 0

# =========================================================
# RECOVERY Y ESCAPE
# =========================================================

def watchdog():
    if monotonic() - ULTIMO_MOVIMIENTO > 1.5:
        stop()
        giro_suave()
        actualizar_movimiento()

def corregir_borde(status):
    ib.pixel = (255, 50, 0)
    motores(-VELOCIDAD_ESCAPE, -VELOCIDAD_ESCAPE)
    sleep(0.20)
    
    direccion = random.choice([-1, 1])
    motores(direccion * 0.75, direccion * -0.75)
    sleep(0.12)
    
    stop()
    actualizar_movimiento()

# =========================================================
# MOVIMIENTOS Y TÁCTICAS
# =========================================================

def giro_suave():
    direccion = random.choice([-1, 1])
    motores(direccion * 0.65, direccion * -0.65)
    sleep(random.uniform(0.08, 0.15))
    actualizar_movimiento()

def cacería_brava(tiempo):
    ib.pixel = (255, 0, 255) # Morado: Cacería
    inicio = monotonic()
    offset = random.uniform(-0.03, 0.03)
    
    while monotonic() - inicio < tiempo:
        watchdog()
        
        status = borde_detectado()
        if status != 0:
            corregir_borde(status)
            return False

        distancia = medir_distancia()
        if 0 < distancia < DISTANCIA_BUSQUEDA:
            return True 

        motores(VELOCIDAD_CACERIA + offset, VELOCIDAD_CACERIA - offset)
        sleep(TIEMPO_REVISION)
        
    return False

# =========================================================
# ESTRATEGIA DE ATAQUE Y CONTRAATAQUE (EL IMPULSO)
# =========================================================

def embestir():
    inicio = monotonic()
    tiempo_ataque = random.uniform(0.7, 1.2)
    falsos_negativos = 0

    while monotonic() - inicio < tiempo_ataque:
        watchdog()

        status = borde_detectado()
        if status != 0:
            corregir_borde(status)
            return

        distancia = medir_distancia()

        if distancia == -1:
            falsos_negativos += 1
            if falsos_negativos > 3:
                motores(VELOCIDAD_CACERIA, VELOCIDAD_CACERIA)
            else:
                motores(VELOCIDAD_MAX, VELOCIDAD_MAX)
        else:
            falsos_negativos = 0
            
            # --- DETECCIÓN DE EMPUJE ENEMY / CONTRAGOLPE ---
            if 0 < distancia <= DISTANCIA_CHOQUE:
                # El rival nos está tocando o empujando. 
                # Ponemos luces blancas de "Absorbiendo impacto"
                ib.pixel = (255, 255, 255) 
                
                # Freno táctico ultra corto (0.015s) para clavar el robot al suelo 
                # y absorber su fuerza sin perder tracción
                motores(0.1, 0.1)
                sleep(0.015)
                
                # ¡BOOM! Soltamos el 100% de la potencia de golpe usando su inercia
                ib.pixel = (255, 0, 0) # Luz roja de furia
                motores(VELOCIDAD_MAX, VELOCIDAD_MAX)
                sleep(0.05) # Sostiene ese chispazo inicial de fuerza
                
            elif distancia < DISTANCIA_ATAQUE:
                ib.pixel = (255, 0, 0)
                motores(VELOCIDAD_MAX, VELOCIDAD_MAX)
            else:
                ib.pixel = (0, 0, 255)
                motores(VELOCIDAD_MAX, VELOCIDAD_MAX * 0.95)

        sleep(TIEMPO_REVISION)

    actualizar_movimiento()

# =========================================================
# ESCANEO
# =========================================================

def scan_estilo():
    direccion = random.choice([-1, 1])
    velocidad_scan = random.uniform(0.50, 0.60)
    inicio = monotonic()
    tiempo_scan = random.uniform(SCAN_MIN, SCAN_MAX)

    while monotonic() - inicio < tiempo_scan:
        watchdog()

        status = borde_detectado()
        if status != 0:
            corregir_borde(status)
            return False

        distancia = medir_distancia()
        if 0 < distancia < DISTANCIA_BUSQUEDA:
            return True 

        motores(direccion * velocidad_scan, direccion * -velocidad_scan)
        sleep(0.002)

    return False

def comportamiento_busqueda():
    if scan_estilo(): 
        embestir()
    else:
        if cacería_brava(random.uniform(0.35, 0.60)):
            embestir()

# =========================================================
# BOTÓN BOOT
# =========================================================

def esperar_inicio():
    ib.pixel = (255, 0, 0)
    presionado = False

    while True:
        event = keys.events.get()
        if event and event.pressed:
            presionado = True
        if event and event.released and presionado:
            break
        sleep(0.01)

    ib.pixel = (0, 255, 0)
    sleep(0.2) 
    stop()

# =========================================================
# MAIN LOOP
# =========================================================

stop()
esperar_inicio()

while True:
    watchdog()

    status = borde_detectado()
    if status != 0:
        corregir_borde(status)
        continue

    distancia = medir_distancia()

    if 0 < distancia < DISTANCIA_BUSQUEDA:
        embestir()
    else:
        comportamiento_busqueda()

    sleep(TIEMPO_REVISION)