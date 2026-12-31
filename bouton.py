"""
Titre       : SecurityDroid - Système de sécurité portable
Auteurs     : Philip Mai, Pierre-Louis Marc-Hernest, Brian Wu
Fichier     : bouton.py
Description : Bouton qui reconnaît 3 gestes et les place dans une file :
                - "CLIC"        : un appui court
                - "DOUBLE_CLIC" : deux appuis courts rapprochés
                - "APPUI_LONG"  : appui maintenu (DUREE_APPUI_LONG secondes)
              Le programme principal lit la file, ce qui évite les problèmes
              entre les fils d'exécution de gpiozero et la boucle principale.
"""

import queue
import threading

from gpiozero import Button

import config


class BoutonIntelligent:

    def __init__(self, broche=config.PIN_BOUTON):
        self.gestes = queue.Queue()
        self._verrou = threading.Lock()
        self._nb_clics = 0
        self._minuterie = None
        self._appui_long_en_cours = False

        self._bouton = Button(
            broche,
            pull_up=None,
            active_state=config.ACTIF_HAUT_BOUTON,
            bounce_time=0.05,
            hold_time=config.DUREE_APPUI_LONG,
        )
        self._bouton.when_released = self._relache
        self._bouton.when_held = self._maintenu

    # --- Appelées par gpiozero ---------------------------------
    def _maintenu(self):
        with self._verrou:
            self._appui_long_en_cours = True
            self._annuler_minuterie()
            self._nb_clics = 0
        self.gestes.put("APPUI_LONG")

    def _relache(self):
        with self._verrou:
            if self._appui_long_en_cours:      # fin d'un appui long : pas un clic
                self._appui_long_en_cours = False
                return

            self._nb_clics += 1
            if self._nb_clics == 1:
                # On attend un peu pour voir si un 2e clic arrive
                self._minuterie = threading.Timer(config.DELAI_DOUBLE_CLIC, self._fin_attente)
                self._minuterie.daemon = True
                self._minuterie.start()
            else:
                self._annuler_minuterie()
                self._nb_clics = 0
                self.gestes.put("DOUBLE_CLIC")

    def _fin_attente(self):
        with self._verrou:
            if self._nb_clics == 1:
                self.gestes.put("CLIC")
            self._nb_clics = 0
            self._minuterie = None

    def _annuler_minuterie(self):
        if self._minuterie is not None:
            self._minuterie.cancel()
            self._minuterie = None

    # --- Utilisées par le programme principal ------------------
    def prochain_geste(self):
        """Retourne le prochain geste ("CLIC", ...) ou None s'il n'y en a pas."""
        try:
            return self.gestes.get_nowait()
        except queue.Empty:
            return None

    def fermer(self):
        with self._verrou:
            self._annuler_minuterie()
        self._bouton.close()
