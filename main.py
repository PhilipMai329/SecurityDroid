#!/usr/bin/env python3
"""
Titre       : SecurityDroid - Système de sécurité portable
Auteurs     : Philip Mai, Pierre-Louis Marc-Hernest, Brian Wu
Cours       : 420-G74-RO Objets connectés (Cégep de Rosemont)
Fichier     : main.py  (programme principal)
Description : Appareil de sécurité portable sur Raspberry Pi 4 avec 3 modes :
                ETEINT   : rien n'est surveillé, DEL éteinte.
                INCENDIE : gaz + flamme surveillés, DEL verte.
                INTRUS   : gaz + flamme + mouvement + caméra, DEL rouge
                           (rouge clignotant pendant la calibration du PIR).
              Bouton :
                clic simple  -> allume le système en mode INCENDIE
                double clic  -> bascule entre INCENDIE et INTRUS
                appui long   -> éteint le système (retour à ETEINT)
              Lors d'une alerte : son propre à l'alerte, entrée dans le journal,
              enregistrement SQLite, courriel Gmail (+ photo pour un intrus).
              Ctrl+C : arrêt propre et génération des graphiques.
"""

import os
os.environ.setdefault("LG_WD", "/tmp")  # fichiers temporaires de lgpio hors du projet

import signal
import sys
import time

import base_donnees
import config
import courriel
import graphique
import journal
from actionneurs import Buzzer, DelBicolore
from bouton import BoutonIntelligent
from camera import Camera
from capteurs import creer_capteurs

ETEINT, INCENDIE, INTRUS = "ETEINT", "INCENDIE", "INTRUS"
PRIORITE_ALARMES = ["FLAMME", "GAZ", "INTRUS"]   # son joué si plusieurs alertes
MESSAGES_ALERTE = {
    "GAZ": "Fuite de gaz détectée",
    "FLAMME": "Flamme détectée (risque d'incendie)",
    "INTRUS": "Mouvement détecté (intrus)",
}


class SystemeSecurite:

    def __init__(self):
        self.mode = ETEINT
        self.en_marche = True
        self.fin_calibration = None        # moment où la calibration du PIR finit
        self.alertes_actives = {}          # type -> id dans la BD

        self.capteurs = creer_capteurs()
        self.bouton = BoutonIntelligent()
        self.buzzer = Buzzer()
        self.del_etat = DelBicolore()
        self.camera = Camera()

    # ===========================================================
    # Changements de mode
    # ===========================================================
    def changer_mode(self, nouveau, declencheur):
        ancien = self.mode
        if nouveau == ancien:
            return

        # --- On quitte l'ancien mode ---
        if ancien == INTRUS:
            self._terminer_alerte("INTRUS")
            self.camera.arreter()
            self.fin_calibration = None
        if nouveau == ETEINT:
            for type_alerte in list(self.alertes_actives):
                self._terminer_alerte(type_alerte)

        # --- On entre dans le nouveau mode ---
        self.mode = nouveau
        base_donnees.changement_mode(ancien, nouveau, declencheur)
        journal.info("MODE", f"{ancien} -> {nouveau} ({declencheur})")

        if nouveau == ETEINT:
            self.del_etat.eteindre()
            self.buzzer.jouer_arriere_plan("ETEINT")

        elif nouveau == INCENDIE:
            if ancien == ETEINT:
                self.capteurs["GAZ"].reinitialiser()
                self.capteurs["FLAMME"].reinitialiser()
            self.del_etat.vert()
            self.buzzer.jouer_arriere_plan("MODE_INCENDIE")

        elif nouveau == INTRUS:
            self.del_etat.rouge_clignote()
            self.buzzer.jouer_arriere_plan("MODE_INTRUS")
            self.camera.demarrer()
            self.capteurs["INTRUS"].reinitialiser()
            self.fin_calibration = time.monotonic() + config.TEMPS_CALIBRATION_PIR
            journal.info("INTRUS", f"Calibration du détecteur de mouvement "
                                   f"({config.TEMPS_CALIBRATION_PIR} s)...")

    def traiter_geste(self, geste):
        journal.info("BOUTON", geste)
        if geste == "CLIC":
            if self.mode == ETEINT:
                self.changer_mode(INCENDIE, geste)
            else:
                journal.info("BOUTON", "Clic simple ignoré : le système est déjà actif")
        elif geste == "DOUBLE_CLIC":
            if self.mode == INCENDIE:
                self.changer_mode(INTRUS, geste)
            elif self.mode == INTRUS:
                self.changer_mode(INCENDIE, geste)
            else:
                journal.info("BOUTON", "Système éteint : faites un clic simple pour démarrer")
                self.buzzer.jouer_arriere_plan("ERREUR")
        elif geste == "APPUI_LONG":
            self.changer_mode(ETEINT, geste)

    # ===========================================================
    # Alertes
    # ===========================================================
    def _commencer_alerte(self, type_alerte):
        journal.alerte(type_alerte, MESSAGES_ALERTE[type_alerte])
        id_alerte = base_donnees.debut_alerte(type_alerte, self.mode)
        self.alertes_actives[type_alerte] = id_alerte

        photo = None
        if type_alerte == "INTRUS":
            photo = self.camera.prendre_photo()
            if photo:
                base_donnees.ajouter_photo(id_alerte, photo)

        courriel.envoyer_alerte(
            type_alerte, self.mode, photo,
            quand_envoye=lambda: base_donnees.marquer_courriel_envoye(id_alerte),
        )

    def _terminer_alerte(self, type_alerte):
        id_alerte = self.alertes_actives.pop(type_alerte, None)
        if id_alerte is not None:
            base_donnees.fin_alerte(id_alerte)
            journal.info(type_alerte, "Retour à la normale")

    def surveiller(self, type_alerte):
        changement = self.capteurs[type_alerte].lire_changement()
        if changement == "DEBUT":
            self._commencer_alerte(type_alerte)
        elif changement == "FIN":
            self._terminer_alerte(type_alerte)

    def jouer_alarme(self):
        """Fait sonner l'alarme tant qu'une alerte est active."""
        for type_alerte in PRIORITE_ALARMES:
            if type_alerte in self.alertes_actives:
                self.buzzer.jouer_arriere_plan(type_alerte)
                return

    # ===========================================================
    # Boucle principale
    # ===========================================================
    def executer(self):
        journal.info("SYSTEME", "SecurityDroid prêt. Clic simple pour démarrer "
                                "(double clic : changer de mode, appui long : éteindre).")
        if not courriel.est_configure():
            journal.erreur("COURRIEL", "Fichier .env absent ou incomplet : aucun courriel ne sera envoyé")

        while self.en_marche:
            geste = self.bouton.prochain_geste()
            if geste:
                self.traiter_geste(geste)

            if self.mode != ETEINT:
                # Gaz et flamme : toujours surveillés quand le système est allumé
                self.surveiller("FLAMME")
                self.surveiller("GAZ")

                if self.mode == INTRUS:
                    if self.fin_calibration is not None:
                        if time.monotonic() >= self.fin_calibration:
                            self.fin_calibration = None
                            self.capteurs["INTRUS"].reinitialiser()
                            self.del_etat.rouge()
                            journal.info("INTRUS", "Calibration terminée : surveillance active")
                    else:
                        self.surveiller("INTRUS")

                self.jouer_alarme()

            time.sleep(config.DELAI_LECTURE)

    def arreter(self):
        """Arrêt propre : BD à jour, caméra et GPIO libérés, graphiques créés."""
        journal.info("SYSTEME", "Arrêt du système...")
        try:
            if self.mode != ETEINT:
                base_donnees.changement_mode(self.mode, ETEINT, "ARRET")
            base_donnees.fermer_alertes_ouvertes()
        except Exception as erreur:
            journal.erreur("BD", f"Erreur à l'arrêt : {erreur}")

        self.camera.arreter()
        for composant in [self.bouton, self.buzzer, self.del_etat, *self.capteurs.values()]:
            try:
                composant.fermer()
            except Exception as erreur:
                journal.erreur("SYSTEME", f"Erreur en libérant un GPIO : {erreur}")
        journal.info("SYSTEME", "GPIO libérés")


def main():
    journal.initialiser()
    journal.info("SYSTEME", "Démarrage de SecurityDroid")

    try:
        base_donnees.initialiser()
    except Exception as erreur:
        journal.erreur("BD", f"Impossible d'ouvrir la base de données : {erreur}")
        sys.exit(1)

    try:
        systeme = SystemeSecurite()
    except Exception as erreur:
        journal.erreur("SYSTEME", f"Impossible d'initialiser les composants : {erreur}")
        sys.exit(1)

    # Ctrl+C (SIGINT) et kill (SIGTERM) arrêtent la boucle proprement
    def demande_arret(signum, _frame):
        journal.info("SYSTEME", f"Signal d'arrêt reçu ({signal.Signals(signum).name})")
        systeme.en_marche = False

    signal.signal(signal.SIGINT, demande_arret)
    signal.signal(signal.SIGTERM, demande_arret)

    try:
        systeme.executer()
    except Exception as erreur:
        journal.erreur("ERREUR", f"Erreur inattendue : {erreur}")
    finally:
        systeme.arreter()
        try:
            for fichier in graphique.generer_graphiques():
                journal.info("SYSTEME", f"Graphique créé : {os.path.basename(fichier)}")
        except Exception as erreur:
            journal.erreur("SYSTEME", f"Erreur lors de la création des graphiques : {erreur}")
        journal.info("SYSTEME", "Fin du programme")


if __name__ == "__main__":
    main()
