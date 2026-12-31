"""
Titre       : SecurityDroid - Système de sécurité portable
Auteurs     : Philip Mai, Pierre-Louis Marc-Hernest, Brian Wu
Fichier     : actionneurs.py
Description : Actionneurs du projet :
                - Buzzer passif : un son différent par type d'alarme
                  et de petits sons de confirmation pour le bouton.
                - DEL bicolore  : vert = mode incendie,
                                  rouge = mode intrus,
                                  rouge clignotant = calibration du PIR.
"""

import threading
import time

from gpiozero import LED, PWMOutputDevice

import config

# Sons : liste de (fréquence Hz, durée s). Fréquence 0 = silence.
SONS = {
    "FLAMME": [(1800, 0.08), (1200, 0.08)] * 6,           # sirène rapide aiguë
    "GAZ": [(600, 0.4), (900, 0.4)] * 2,                  # bi-ton lent
    "INTRUS": [(1000, 0.1), (0, 0.08)] * 3 + [(0, 0.3)],  # 3 bips courts
    "MODE_INCENDIE": [(1000, 0.1)],                       # 1 bip
    "MODE_INTRUS": [(1000, 0.1), (0, 0.05), (1400, 0.1)], # 2 bips montants
    "ETEINT": [(1400, 0.1), (1000, 0.1), (600, 0.2)],     # descendant
    "ERREUR": [(300, 0.4)],
}


class Buzzer:
    """Buzzer passif. Les sons jouent en arrière-plan pour ne pas bloquer."""

    def __init__(self, broche=config.PIN_BUZZER):
        self._sortie = PWMOutputDevice(broche, frequency=1000, initial_value=0)
        self._verrou = threading.Lock()

    @property
    def occupe(self):
        return self._verrou.locked()

    def jouer(self, nom_son):
        """Joue un son (bloquant)."""
        with self._verrou:
            self._jouer_notes(SONS[nom_son])

    def jouer_arriere_plan(self, nom_son):
        """Joue un son sans bloquer. Ignoré si un son joue déjà."""
        if self.occupe:
            return False
        threading.Thread(target=self.jouer, args=(nom_son,), daemon=True).start()
        return True

    def _jouer_notes(self, notes):
        for frequence, duree in notes:
            if frequence == 0:
                self._sortie.value = 0
            else:
                self._sortie.frequency = frequence
                self._sortie.value = 0.5
            time.sleep(duree)
        self._sortie.value = 0

    def fermer(self):
        self._sortie.value = 0
        self._sortie.close()


class DelBicolore:
    """DEL bicolore rouge/verte."""

    def __init__(self, broche_rouge=config.PIN_DEL_ROUGE, broche_verte=config.PIN_DEL_VERTE):
        self._rouge = LED(broche_rouge)
        self._verte = LED(broche_verte)

    def eteindre(self):
        self._rouge.off()
        self._verte.off()

    def vert(self):
        self._rouge.off()
        self._verte.on()

    def rouge(self):
        self._verte.off()
        self._rouge.on()

    def rouge_clignote(self):
        self._verte.off()
        self._rouge.blink(on_time=0.3, off_time=0.3, background=True)

    def fermer(self):
        self.eteindre()
        self._rouge.close()
        self._verte.close()
