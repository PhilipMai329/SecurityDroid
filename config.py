"""
Titre       : SecurityDroid - Système de sécurité portable
Auteurs     : Philip Mai, Pierre-Louis Marc-Hernest, Brian Wu
Cours       : 420-G74-RO Objets connectés
Fichier     : config.py
Description : Tous les paramètres du projet (broches GPIO, délais, chemins).
              Les secrets (courriel, mot de passe d'application Gmail) ne sont
              JAMAIS écrits ici : ils sont lus dans le fichier .env.
"""

import os

# ---------------------------------------------------------------
# Dossiers et fichiers
# ---------------------------------------------------------------
DOSSIER_PROJET = os.path.dirname(os.path.abspath(__file__))
DOSSIER_PHOTOS = os.path.join(DOSSIER_PROJET, "photos")
DOSSIER_JOURNAL = os.path.join(DOSSIER_PROJET, "journal")
DOSSIER_GRAPHIQUES = os.path.join(DOSSIER_PROJET, "graphiques")
FICHIER_BD = os.path.join(DOSSIER_PROJET, "securite.db")
FICHIER_JOURNAL = os.path.join(DOSSIER_JOURNAL, "securite.log")
FICHIER_ENV = os.path.join(DOSSIER_PROJET, ".env")

# ---------------------------------------------------------------
# Broches GPIO (numérotation BCM = noms "GPIOxx" sur la carte rouge)
# ---------------------------------------------------------------
PIN_GAZ = 17          # Capteur de gaz MQ-2      -> D0 (via diviseur de tension)
PIN_FLAMME = 27       # Capteur de flamme        -> D0
PIN_PIR = 23          # Détecteur de mouvement   -> OUT
PIN_BOUTON = 24       # Bouton                   -> SIG
PIN_BUZZER = 18       # Buzzer passif            -> SIG
PIN_DEL_ROUGE = 22    # DEL bicolore             -> R
PIN_DEL_VERTE = 25    # DEL bicolore             -> G

# ---------------------------------------------------------------
# Logique des capteurs (True = HIGH quand il détecte, False = LOW)
# ---------------------------------------------------------------
ACTIF_HAUT_GAZ = False
ACTIF_HAUT_FLAMME = False
ACTIF_HAUT_PIR = True
ACTIF_HAUT_BOUTON = True

# ---------------------------------------------------------------
# Bouton
# ---------------------------------------------------------------
DELAI_DOUBLE_CLIC = 0.4   # s : temps max entre 2 clics pour un double clic
DUREE_APPUI_LONG = 3.0    # s : appui long = éteindre le système

# ---------------------------------------------------------------
# Délais du système
# ---------------------------------------------------------------
DELAI_LECTURE = 0.05            # s entre deux lectures des capteurs
TEMPS_CALIBRATION_PIR = 30      # s : le PIR se stabilise (DEL rouge clignote)
DELAI_ENTRE_COURRIELS = 60      # s : anti-pourriel, par type d'alerte
NB_PHOTOS_MAX_PAR_ALERTE = 1    # photos prises au début d'une intrusion

# ---------------------------------------------------------------
# Courriel (les valeurs viennent du fichier .env)
# ---------------------------------------------------------------
SMTP_SERVEUR = "smtp.gmail.com"
SMTP_PORT = 465


def charger_env(chemin=FICHIER_ENV):
    """Lit le fichier .env (CLE=valeur) et place les valeurs dans os.environ."""
    if not os.path.exists(chemin):
        return
    with open(chemin, encoding="utf-8") as fichier:
        for ligne in fichier:
            ligne = ligne.strip()
            if not ligne or ligne.startswith("#") or "=" not in ligne:
                continue
            cle, valeur = ligne.split("=", 1)
            os.environ.setdefault(cle.strip(), valeur.strip().strip('"').strip("'"))


charger_env()
GMAIL_EXPEDITEUR = os.environ.get("GMAIL_EXPEDITEUR", "")
GMAIL_MOT_DE_PASSE = os.environ.get("GMAIL_MOT_DE_PASSE", "")
GMAIL_DESTINATAIRE = os.environ.get("GMAIL_DESTINATAIRE", "")
