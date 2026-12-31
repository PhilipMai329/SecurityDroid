"""
Titre       : SecurityDroid - Système de sécurité portable
Auteurs     : Philip Mai, Pierre-Louis Marc-Hernest, Brian Wu
Fichier     : base_donnees.py
Description : Base de données SQLite (securite.db), créée automatiquement.

Tables :
  alertes         -> chaque alerte (GAZ, FLAMME, INTRUS) avec début, fin,
                     durée, mode actif, photo et envoi du courriel.
  changements_mode-> chaque changement de mode (ETEINT, INCENDIE, INTRUS)
                     et ce qui l'a causé (clic, double clic, appui long...).

Chaque fonction ouvre sa propre connexion : on peut donc l'appeler depuis
plusieurs fils d'exécution (ex. : le fil qui envoie les courriels).
"""

import sqlite3
import threading
from datetime import datetime

import config

_verrou = threading.Lock()

SCHEMA = """
CREATE TABLE IF NOT EXISTS alertes (
    id               INTEGER PRIMARY KEY AUTOINCREMENT,
    type             TEXT    NOT NULL CHECK (type IN ('GAZ', 'FLAMME', 'INTRUS')),
    debut            TEXT    NOT NULL,          -- AAAA-MM-JJ HH:MM:SS
    fin              TEXT,                      -- NULL tant que l'alerte est active
    duree_secondes   REAL,
    mode             TEXT    NOT NULL,          -- mode actif lors de l'alerte
    photo            TEXT,                      -- chemin de la photo (intrus)
    courriel_envoye  INTEGER NOT NULL DEFAULT 0 -- 0 = non, 1 = oui
);

CREATE TABLE IF NOT EXISTS changements_mode (
    id             INTEGER PRIMARY KEY AUTOINCREMENT,
    horodatage     TEXT NOT NULL,
    ancien_mode    TEXT NOT NULL,
    nouveau_mode   TEXT NOT NULL,
    declencheur    TEXT NOT NULL               -- CLIC, DOUBLE_CLIC, APPUI_LONG, ARRET
);
"""


def _maintenant():
    return datetime.now().strftime("%Y-%m-%d %H:%M:%S")


def _connexion():
    return sqlite3.connect(config.FICHIER_BD, timeout=5)


def initialiser():
    """Crée les tables si elles n'existent pas."""
    with _verrou, _connexion() as conn:
        conn.executescript(SCHEMA)


# ---------------------------------------------------------------
# Alertes
# ---------------------------------------------------------------
def debut_alerte(type_alerte, mode):
    """Enregistre le début d'une alerte. Retourne son id."""
    with _verrou, _connexion() as conn:
        curseur = conn.execute(
            "INSERT INTO alertes (type, debut, mode) VALUES (?, ?, ?)",
            (type_alerte, _maintenant(), mode),
        )
        return curseur.lastrowid


def fin_alerte(id_alerte):
    """Enregistre la fin d'une alerte et calcule sa durée."""
    with _verrou, _connexion() as conn:
        conn.execute(
            """UPDATE alertes
               SET fin = ?,
                   duree_secondes = ROUND((julianday(?) - julianday(debut)) * 86400, 1)
               WHERE id = ?""",
            (_maintenant(), _maintenant(), id_alerte),
        )


def ajouter_photo(id_alerte, chemin_photo):
    with _verrou, _connexion() as conn:
        conn.execute("UPDATE alertes SET photo = ? WHERE id = ?", (chemin_photo, id_alerte))


def marquer_courriel_envoye(id_alerte):
    with _verrou, _connexion() as conn:
        conn.execute("UPDATE alertes SET courriel_envoye = 1 WHERE id = ?", (id_alerte,))


def fermer_alertes_ouvertes():
    """À l'arrêt : ferme les alertes restées actives."""
    with _verrou, _connexion() as conn:
        conn.execute(
            """UPDATE alertes
               SET fin = ?,
                   duree_secondes = ROUND((julianday(?) - julianday(debut)) * 86400, 1)
               WHERE fin IS NULL""",
            (_maintenant(), _maintenant()),
        )


# ---------------------------------------------------------------
# Modes
# ---------------------------------------------------------------
def changement_mode(ancien, nouveau, declencheur):
    with _verrou, _connexion() as conn:
        conn.execute(
            """INSERT INTO changements_mode (horodatage, ancien_mode, nouveau_mode, declencheur)
               VALUES (?, ?, ?, ?)""",
            (_maintenant(), ancien, nouveau, declencheur),
        )


# ---------------------------------------------------------------
# Lectures (utilisées par graphique.py)
# ---------------------------------------------------------------
def lire_alertes():
    """Retourne toutes les alertes : (type, debut, duree_secondes)."""
    with _verrou, _connexion() as conn:
        return conn.execute(
            "SELECT type, debut, duree_secondes FROM alertes ORDER BY debut"
        ).fetchall()


def lire_changements_mode():
    """Retourne tous les changements : (horodatage, nouveau_mode)."""
    with _verrou, _connexion() as conn:
        return conn.execute(
            "SELECT horodatage, nouveau_mode FROM changements_mode ORDER BY horodatage"
        ).fetchall()
