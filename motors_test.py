import board
from ideaboard import IdeaBoard
from time import sleep

ib = IdeaBoard()

def stop():
    ib.motor_1.throttle = 0
    ib.motor_2.throttle = 0
    sleep(1)

print("Prueba motor 1 positivo")
ib.motor_1.throttle = 0.4
ib.motor_2.throttle = 0
sleep(2)
stop()

print("Prueba motor 1 negativo")
ib.motor_1.throttle = -0.4
ib.motor_2.throttle = 0
sleep(2)
stop()

print("Prueba motor 2 positivo")
ib.motor_1.throttle = 0
ib.motor_2.throttle = 0.4
sleep(2)
stop()

print("Prueba motor 2 negativo")
ib.motor_1.throttle = 0
ib.motor_2.throttle = -0.4
sleep(2)
stop()

print("Prueba ambos positivos")
ib.motor_1.throttle = 0.4
ib.motor_2.throttle = 0.4
sleep(2)
stop()

print("Prueba ambos negativos")
ib.motor_1.throttle = -0.4
ib.motor_2.throttle = -0.4
sleep(2)
stop()