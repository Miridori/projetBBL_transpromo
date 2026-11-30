from machine import Pin
import time

bouton = Pin(7, Pin.IN, Pin.PULL_DOWN)

print("Test du bouton sur GP22 (Ctrl+C pour arrêter)")
print("Appuie et relâche le bouton plusieurs fois...")

dernier_etat = -1
while True:
    etat = bouton.value()
    if etat != dernier_etat:
        print("État détecté :", etat)
        dernier_etat = etat
    time.sleep_ms(50)
