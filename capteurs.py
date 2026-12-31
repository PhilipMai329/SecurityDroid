"""
Titre       : SecurityDroid - Système de sécurité portable
Auteurs     : Philip Mai, Pierre-Louis Marc-Hernest, Brian Wu
Fichier     : capteurs.py
Description : Capteurs numériques : gaz (MQ-2), flamme et mouvement (PIR).
              Chaque capteur sait dire s'il détecte quelque chose et
              s'il vient de COMMENCER ou de TERMINER une détection.
"""

from gpiozero import DigitalInputDevice

import config


class Capteur:
    """Capteur numérique avec détection des changements d'état."""

    def __init__(self, nom, broche, actif_haut):
        self.nom = nom
        # pull_up=None : les modules SunFounder ont leurs propres résistances
        self._entree = DigitalInputDevice(broche, pull_up=None, active_state=actif_haut)
        self._etat_precedent = False

    @property
    def detecte(self):
        return bool(self._entree.value)

    def lire_changement(self):
        """
        Retourne :
          "DEBUT" si la détection vient de commencer,
          "FIN"   si elle vient de se terminer,
          None    si rien n'a changé.
        """
        etat = self.detecte
        changement = None
        if etat and not self._etat_precedent:
            changement = "DEBUT"
        elif not etat and self._etat_precedent:
            changement = "FIN"
        self._etat_precedent = etat
        return changement

    def reinitialiser(self):
        """Oublie l'état précédent (utile quand on active un mode)."""
        self._etat_precedent = False

    def fermer(self):
        self._entree.close()


def creer_capteurs():
    """Crée les 3 capteurs du projet."""
    return {
        "GAZ": Capteur("GAZ", config.PIN_GAZ, config.ACTIF_HAUT_GAZ),
        "FLAMME": Capteur("FLAMME", config.PIN_FLAMME, config.ACTIF_HAUT_FLAMME),
        "INTRUS": Capteur("INTRUS", config.PIN_PIR, config.ACTIF_HAUT_PIR),
    }
