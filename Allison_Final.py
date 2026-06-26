import board
import keypad
from ideaboard import IdeaBoard
from time import sleep, monotonic
from hcsr04 import HCSR04
import random

# CONFIGURACIÓN Y CONSTANTES ZONA DE COMBATE
VALOR_CRITICO = 4050

# Rango ampliado para cazar al rival desde más lejos y no soltarlo
DISTANCIA_ATAQUE = 45   
DISTANCIA_PELIGRO = 15  
DISTANCIA_MEDIA = 60    

VELOCIDAD_ATAQUE = 1.0
VELOCIDAD_BUSQUEDA = 0.85
VELOCIDAD_ESCAPE = 0.9
VELOCIDAD_DEFENSA = 1.0
VELOCIDAD_EMBESTIDA = 1.0

TIEMPO_REVISION = 0.002
TIEMPO_EMBESTIDA = 1.8  # Mayor tiempo de embestida para asegurar el derribo

# COMPONENTES Y SENSORES
sonar = HCSR04(board.IO25, board.IO26)
ib = IdeaBoard()
keys = keypad.Keys((board.IO0,), value_when_pressed=False, pull=True)

sen1 = ib.AnalogIn(board.IO36)
sen2 = ib.AnalogIn(board.IO39)
sen3 = ib.AnalogIn(board.IO34)
sen4 = ib.AnalogIn(board.IO35)

infrarrojos = [sen1, sen2, sen3, sen4]

# FUNCIONES DE CONVERSIÓN Y LECTURA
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

# FUNCIONES DE MOVIMIENTO BÁSICO
def motores(m1, m2):
    ib.motor_1.throttle = m1
    ib.motor_2.throttle = m2

def stop():
    ib.pixel = (0, 0, 0)
    motores(0, 0)

def forward(t, speed):
    motores(speed, speed)
    sleep(t)

def backward(t, speed):
    motores(-speed, -speed)
    sleep(t)

def left(t, speed):
    motores(-speed, speed)
    sleep(t)

def right(t, speed):
    motores(speed, -speed)
    sleep(t)

# FUNCIONES DE DETECCIÓN
def medir_distancia():
    try:
        return sonar.dist_cm()
    except:
        return -1

def enemigo_detectado():
    distancia = medir_distancia()
    if distancia == -1:
        return 0
    if distancia < DISTANCIA_PELIGRO:
        return 2
    elif distancia < DISTANCIA_ATAQUE:
        return 1
    return 0

# RUTINAS TÁCTICAS
def scan():
    direccion = random.choice([-1, 1])
    for i in range(6):
        distancia = medir_distancia()
        if distancia > -1 and distancia < DISTANCIA_ATAQUE:
            return True
        motores(direccion * 0.50, direccion * -0.50)
        sleep(0.015)
    stop()
    return False

def inicio_tactico():
    estrategia = random.choice(["carga_directa", "flanqueo_izq", "flanqueo_der", "giro_sorpresa"])
    if estrategia == "carga_directa":
        forward(0.35, 1.0)
    elif estrategia == "flanqueo_izq":
        motores(0.3, 1.0)
        sleep(0.25)
    elif estrategia == "flanqueo_der":
        motores(1.0, 0.3)
        sleep(0.25)
    elif estrategia == "giro_sorpresa":
        left(0.12, 1.0)
        forward(0.25, 1.0)
    stop()

# CORRECCIÓN DE BORDES ULTRA-RÁPIDA
def corregir_por_borde(status):
    stop()
    sleep(0.002)

    if status == 8:
        backward(0.10, 1.0)
        right(0.07, 1.0)
    elif status == 4:
        backward(0.10, 1.0)
        left(0.07, 1.0)
    elif status == 12:
        backward(0.15, 1.0)
        if random.random() > 0.5:
            right(0.12, 1.0)
        else:
            left(0.12, 1.0)
    elif status == 2:
        forward(0.08, 1.0)
        right(0.05, 1.0)
    elif status == 1:
        forward(0.08, 1.0)
        left(0.05, 1.0)
    elif status == 3:
        forward(0.12, 1.0)
    else:
        backward(0.12, 1.0)
    stop()

# PERSECUCIÓN AGRESIVA CON MEMORIA ANTI-FALLOS
def embestir():
    inicio = monotonic()
    lecturas_perdidas = 0  # Contador de tolerancia para no perder al rival
    
    while monotonic() - inicio < TIEMPO_EMBESTIDA:
        status = estado_borde(infrarrojos, VALOR_CRITICO)
        if status != 0:
            corregir_por_borde(status)
            return

        distancia = medir_distancia()
        
        # Filtro de memoria: si el sensor falla (-1) o se aleja un instante, no abandona de inmediato
        if distancia == -1 or distancia > DISTANCIA_MEDIA:
            lecturas_perdidas += 1
            if lecturas_perdidas > 6:  # Exige 6 fallos seguidos antes de dar por perdido al rival
                break
            # Durante los fallos breves, mantiene empuje letal hacia adelante
            motores(1.0, 1.0)
        else:
            lecturas_perdidas = 0  # Resetea si lo vuelve a ver
            motores(1.0, 1.0)      # Arremete sin piedad a máxima potencia
            
        sleep(0.001)
    stop()

def defensa_agresiva():
    motores(1.0, 1.0)
    sleep(0.20)
    stop()

def esperar_boton():
    while True:
        event = keys.events.get()
        if event and event.released:
            sleep(0.2)
            return

# --- FLUJO PRINCIPAL ---

stop()
esperar_boton()

# Salida táctica impredecible
inicio_tactico()

while True:
    status = estado_borde(infrarrojos, VALOR_CRITICO)
    if status != 0:
        corregir_por_borde(status)
        continue

    enemigo = enemigo_detectado()

    if enemigo == 2:
        defensa_agresiva()
        embestir()
    elif enemigo == 1:
        embestir()
    else:
        # NUEVA BÚSQUEDA EQUILIBRADA (Menos giros fijos, más desplazamiento errático)
        opcion = random.randint(1, 10)

        if opcion in [1, 2, 3, 4]:  # 40% Probabilidad: Arremetidas curvas para avanzar barriendo el ring
            v_izq = random.uniform(0.75, 1.0)
            v_der = random.uniform(0.75, 1.0)
            motores(v_izq, v_der)
            sleep(0.10)
            
        elif opcion in [5, 6, 7]:  # 30% Probabilidad: Carga frontal corta e impredecible hacia el centro
            motores(0.95, 0.95)
            sleep(0.08)
            
        elif opcion in [8, 9]:  # 20% Probabilidad: Giros rápidos sobre su eje solo para cambiar de rumbo
            direccion = random.choice([-1, 1])
            motores(direccion * 1.0, -direccion * 1.0)
            sleep(0.04)  # Pulso de giro muy corto para evitar quedarse en el sitio
            
        else:  # 10% Probabilidad: Escaneo activo de radar veloz
            if scan():
                embestir()

    sleep(0.002)