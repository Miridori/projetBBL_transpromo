import struct # Sert à convertir les octets bruts du fichier en vrais nombres (ex: 16 bits)
from machine import I2C, Pin, PWM
import time
from pca9685 import PCA9685
from random import randint
import sys
import select # pour lire le clavier de l'ordi

# ------------------------------------------ 
# PARAMETRES 
# ------------------------------------------
AUDIO_ACTIF = True        # False pour couper le son des lettres
DUREE_CHOIX = 5           # secondes pour appuyer si on veut le mode aléatoire

# Pour l'audio 
PIN_AUDIO = 2
pwm = PWM(Pin(PIN_AUDIO))
pwm.freq(35000)
frequence_wav = 16000
delai_us = int(1_000_000 / frequence_wav)  # 125 µs entre chaque échantillon

PIN_SDA = 0
PIN_SCL = 1
ADRESSE_PCA = 0x40

CANAL_SERVO_1 = 4 # Haut Gauche
CANAL_SERVO_2 = 7 # Milieu Gauche
CANAL_SERVO_3 = 8 # Bas Gauche
CANAL_SERVO_4 = 10 # Haut Droit
CANAL_SERVO_5 = 13 # Milieu Droit
CANAL_SERVO_6 = 15 # Bas Droit
liste_servo = [CANAL_SERVO_1, CANAL_SERVO_2, CANAL_SERVO_3, CANAL_SERVO_4, CANAL_SERVO_5, CANAL_SERVO_6]

FREQUENCE = 50          # Hz
MIN_US = 500            # impulsion pour 0°
MAX_US = 2500           # impulsion pour 180°
ANGLE_BAS = 0
ANGLE_HAUT = 90         #### à changer pour voir quel angle fait monter le piston

PIN_BOUTON = 7
DELAI_SERVO = 300    # temps laissé à UN servo pour finir son mouvement

alphabet_braille = {
    'a': ["A.wav", [1,0,0,0,0,0]], 'b': ["B.wav", [1,1,0,0,0,0]], 'c': ["C.wav", [1,0,0,1,0,0]],
    'd': ["D.wav", [1,0,0,1,1,0]], 'e': ["E.wav", [1,0,0,0,1,0]], 'f': ["F.wav", [1,1,0,1,0,0]],
    'g': ["G.wav", [1,1,0,1,1,0]], 'h': ["H.wav", [1,1,0,0,1,0]], 'i': ["I.wav", [0,1,0,1,0,0]],
    'j': ["J.wav", [0,1,0,1,1,0]], 'k': ["K.wav", [1,0,1,0,0,0]], 'l': ["L.wav", [1,1,1,0,0,0]],
    'm': ["M.wav", [1,0,1,1,0,0]], 'n': ["N.wav", [1,0,1,1,1,0]], 'o': ["O.wav", [1,0,1,0,1,0]],
    'p': ["P.wav", [1,1,1,1,0,0]], 'q': ["Q.wav", [1,1,1,1,1,0]], 'r': ["R.wav", [1,1,1,0,1,0]],
    's': ["S.wav", [0,1,1,1,0,0]], 't': ["T.wav", [0,1,1,1,1,0]], 'u': ["U.wav", [1,0,1,0,0,1]],
    'v': ["V.wav", [1,1,1,0,0,1]], 'w': ["W.wav", [0,1,0,1,1,1]], 'x': ["X.wav", [1,0,1,1,0,1]],
    'y': ["Y.wav", [1,0,1,1,1,1]], 'z': ["Z.wav", [1,0,1,0,1,1]]
}

liste_lettres = ['a', 'b', 'c', 'd', 'e', 'f', 'g', 'h', 'i', 'j', 'k', 'l', 'm', 'n', 'o', 'p', 'q', 'r', 's', 't', 'u', 'v', 'w', 'x', 'y', 'z']

#fichier_wav = "Bienvenue.wav"

# -----------------------------------
# Initialisation
# -----------------------------------
i2c = I2C(0, sda=Pin(PIN_SDA), scl=Pin(PIN_SCL), freq=400000)
print("Appareils I2C détectés :", [hex(a) for a in i2c.scan()])

pca = PCA9685(i2c, address=ADRESSE_PCA)
pca.freq(FREQUENCE)

bouton = Pin(PIN_BOUTON, Pin.IN, Pin.PULL_DOWN)
etat_actuel = [0, 0, 0, 0, 0, 0]

# SECOURS au cas où le bouton ne fonctionne plus pour x raison : on surveille ce qui est tapé au clavier (via le câble USB)
clavier = select.poll()
clavier.register(sys.stdin, select.POLLIN)

# -----------------------------------
# Fonctions
# -----------------------------------

def set_servo_angle(canal, angle):
    angle = max(0, min(180, angle))
    us = MIN_US + (MAX_US - MIN_US) * angle / 180
    periode_us = 1000000 / FREQUENCE
    ticks = int(us * 4096 / periode_us)
    pca.pwm(canal, 0, ticks)

def relacher_servo(canal):
    pca.duty(canal, 0)
    
def lever_tous():
    for i in range(6):
        set_servo_angle(liste_servo[i], ANGLE_HAUT)
        etat_actuel[i] = 1
        time.sleep_ms(DELAI_SERVO)
        
def baisser_tous():
    for i in range(6):
        set_servo_angle(liste_servo[i], ANGLE_BAS)
        etat_actuel[i] = 0
        time.sleep_ms(DELAI_SERVO)
    
def audio(nom_fichier):
    if not AUDIO_ACTIF:   # MODIF : AUDIO_ACTIF = False coupe tous les sons
        return
    chemin = "Alphabet_audio/" + nom_fichier
    try:
        with open(chemin, "rb") as f:
            f.seek(44)
            buf = bytearray(1024)
            duty = pwm.duty_u16
            ticks_us = time.ticks_us
            ticks_diff = time.ticks_diff
            unpack_from = struct.unpack_from

            while True:
                octets_lus = f.readinto(buf)
                if octets_lus == 0:
                    break
                t_suivant = ticks_us()
                for i in range(0, octets_lus - 1, 2):
                    valeur = unpack_from("<h", buf, i)[0] + 32768
                    duty(valeur)
                    t_suivant += delai_us
                    while ticks_diff(t_suivant, ticks_us()) > 0:
                        pass
        pwm.duty_u16(0) 
    except OSError:
        print("Fichier introuvable :", chemin)
        
def afficher(config):
    # on baisse ceux qui doivent être baissé si jamais ils sont levés
    for i in range(6):
        if etat_actuel[i] == 1 and config[i] == 0:
            set_servo_angle(liste_servo[i], ANGLE_BAS)
            etat_actuel[i] = 0 # on met à jour 
            time.sleep_ms(DELAI_SERVO)

    # l'inverse
    for i in range(6):
        if etat_actuel[i] == 0 and config[i] == 1:
            set_servo_angle(liste_servo[i], ANGLE_HAUT)
            etat_actuel[i] = 1 # on met à jour 
            time.sleep_ms(DELAI_SERVO)

def appuie_clavier():
    # SECOURS : renvoie True si Espace ou Entrée a été tapé. Vide aussi tout ce qui est en attente
    touche = False
    while clavier.poll(0):
        if sys.stdin.read(1) in (" ", "\n", "\r"):
            touche = True
    return touche

def appuie_bouton():
    # Vérifie si on appuie sur le bouton (ou sur le clavier). Renvoie True si on appuie, False sinon
    if appuie_clavier():
        print("(appui clavier)")
        return True
    if bouton.value() == 1:
        time.sleep_ms(30)
        if bouton.value() == 1:
            while bouton.value() == 1:
                if appuie_clavier(): # SECOURS : évite de rester coincé si le bouton reste à 1
                    break
            time.sleep_ms(30)

            return True
    return False

def melanger(liste):
    for i in range(len(liste) - 1, 0, -1):
        j = randint(0, i)
        liste[i], liste[j] = liste[j], liste[i]


# -----------------------------------
# Programme principal
# -----------------------------------
print("Si jamais ça part en cacahuètes, Ctrl+C pour couper le programme")
try:    
    ### ETAPE 1 :  Lever tous les picots
    lever_tous()
    print("Picots levés. Appuie dans les", DUREE_CHOIX, "s pour le mode ALÉATOIRE.")

    ### ETAPE 2 : Lancer l'audio de Bienvenue
#     print("On lance l'audio de bienvenue")
#     audio("Bienvenue.wav")

    ### ETAPE 3 : Attendre 10sec. Si l'utilisateur appuie sur le bouton durant ce laps de temps, il décide d'apprendre en aléatoire
    print("On lance le décompte")
    choix_aleatoire = False # par défaut
    appuie_clavier() # on oublie les touches tapées avant le décompte
    depart = time.time()
    arrive = time.time()

    while arrive-depart < DUREE_CHOIX: 
        if (appuie_bouton()==True):
            choix_aleatoire = True # on change l'état pour passer au mode aleatoire
            break
        arrive = time.time()
    
    print("On termine le décompte")

    ### ETAPE 4 : Fin de la phase d'introduction. On dit quel mode a été choisit et on abaisse tous les picots.
    baisser_tous()
    print("Tous les picots sont abaissés")

    # Cas 1 : On décide de faire de l'aléatoire. on mélange la liste_lettres
    if (choix_aleatoire == True): # Si on décide de faire en aléatoire
        print("On a choisi le mode aléatoire")
        #audio("aleatoire.wav") # Mettre un audio pour prévenir du choix aléatoire. Préciser qu'on doit rappuyer pour commencer. AUDIO A FAIRE DONC
        melanger(liste_lettres) 
        # J'ai maintenant un alphabet mélangé dans liste_lettres

    # Cas 2 : On reste dans l'alphabet ordonné, on ne mélange pas la liste
    else: 
        print("On a choisi le mode ordonné")
        #audio("ordonne.wav") # Mettre un audio pour prévenir du choix dans l'ordre. Préciser qu'on doit rappuyer pour commencer. AUDIO A FAIRE DONC
    
    ### ETAPE 5 : Programme Principal.
    print("On entre dans le while principal")    

#     while (liste_lettres != []): # On arrête la boucle quand on termine de parcourir tous l'alphabet, donc lorsque liste_lettres est vide
#          
#         if (appuie_bouton() == True) :
#             print("On appuie")
#             lettre = liste_lettres.pop(0) # On supprime et récupére le premier élément de liste_lettres
#             fichier_audio, config = alphabet_braille[lettre]
#             
#             print("Lettre :", lettre.upper(), config)
#             audio(fichier_audio)
#             afficher(config)                    
# 
#     print("On sort de la boucle")
#     ### ETAPE 6 : Audio de conclusion ? Arret de la machine ?
# 
#     baisser_tous()

    while len(liste_lettres) > 0:
            # 1. On prend la lettre courante
            lettre = liste_lettres.pop(0)
            fichier_audio, config = alphabet_braille[lettre]
            
            # 2. On dit la lettre AVANT de lever les picots
            print("Lettre :", lettre.upper(), config, "| Restantes :", len(liste_lettres))
            audio(fichier_audio)
            
            # 3. On lève les picots correspondants
            afficher(config)
            
            # 4. On attend l'appui sur le bouton pour passer à la lettre d'après
            print("Appuie sur le bouton pour passer à la lettre suivante...")
            while not appuie_bouton():
                pass
        
    print("Alphabet terminé")
    
except KeyboardInterrupt:
    print("Arrêt demandé")
finally:
    for canal in liste_servo:
        set_servo_angle(canal, ANGLE_BAS)
        time.sleep_ms(DELAI_SERVO)
        relacher_servo(canal)
    print("Servos relâchés")
    