"""
Titre       : SecurityDroid - Système de sécurité portable
Auteurs     : Philip Mai, Pierre-Louis Marc-Hernest, Brian Wu
Fichier     : journal.py
Description : Fichier journal (log) horodaté. Chaque ligne contient la date,
              l'heure, le niveau et le TYPE d'événement entre crochets.
              Exemple :
              2026-12-02 14:03:11 | WARNING  | [GAZ] Fuite de gaz détectée
"""

import logging
import os

import config

# Types d'événements utilisés dans le journal
TYPES = ("SYSTEME", "MODE", "BOUTON", "GAZ", "FLAMME", "INTRUS",
         "CAMERA", "COURRIEL", "BD", "ERREUR")

_logger = None


def initialiser():
    """Crée le dossier et configure l'écriture dans le fichier + la console."""
    global _logger
    os.makedirs(config.DOSSIER_JOURNAL, exist_ok=True)

    _logger = logging.getLogger("securitydroid")
    _logger.setLevel(logging.INFO)
    _logger.handlers.clear()

    format_ligne = logging.Formatter(
        "%(asctime)s | %(levelname)-8s | %(message)s",
        datefmt="%Y-%m-%d %H:%M:%S",
    )

    fichier = logging.FileHandler(config.FICHIER_JOURNAL, encoding="utf-8")
    fichier.setFormatter(format_ligne)
    _logger.addHandler(fichier)

    console = logging.StreamHandler()
    console.setFormatter(format_ligne)
    _logger.addHandler(console)


def evenement(type_evt, message, niveau=logging.INFO):
    """Écrit un événement horodaté avec son type, ex. [GAZ]."""
    if _logger is None:
        initialiser()
    _logger.log(niveau, f"[{type_evt}] {message}")


def info(type_evt, message):
    evenement(type_evt, message, logging.INFO)


def alerte(type_evt, message):
    evenement(type_evt, message, logging.WARNING)


def erreur(type_evt, message):
    evenement(type_evt, message, logging.ERROR)
