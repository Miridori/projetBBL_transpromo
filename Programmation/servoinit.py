from machine import I2C, Pin
import time
from pca9685 import PCA9685

i2c = I2C(0, sda=Pin(0), scl=Pin(1), freq=400000)
pca = PCA9685(i2c, address=0x40)
pca.freq(50)

liste_servo = [4, 7, 8, 10, 13, 15]
ANGLE_BAS = 0
ANGLE_HAUT = 90  # Modifiez cette valeur selon la hauteur souhaitée

def set_servo_angle(canal, angle):
    us = 500 + (2500 - 500) * angle / 180
    ticks = int(us * 4096 / 20000)
    pca.pwm(canal, 0, ticks)

print("Mise à 0° de tous les servos...")
for canal in liste_servo:
    set_servo_angle(canal, ANGLE_BAS)
    time.sleep_ms(300)

print("Servos bloqués à 0°. Tu peux emboîter tes cames en position picot BAISSÉ.")
print("Appuie sur Stop (Ctrl+C) pour remonter les picots.")

try:
    while True:
        time.sleep(1)
except KeyboardInterrupt:
    print("Remontée des picots à", ANGLE_HAUT, "°...")
    for canal in liste_servo:
        set_servo_angle(canal, ANGLE_HAUT)
        time.sleep_ms(300)
    print("Picots remontés et maintenus en position haute")