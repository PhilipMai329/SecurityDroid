"""
Titre       : SecurityDroid - Système de sécurité portable
Auteurs     : Philip Mai, Pierre-Louis Marc-Hernest, Brian Wu
Fichier     : courriel.py
Description : Envoi des alertes par Gmail (SMTP SSL, port 465).
              - L'envoi se fait en arrière-plan : l'alarme n'attend pas Internet.
              - Une photo peut être jointe (alerte intrus).
              - Anti-pourriel : au plus 1 courriel par type d'alerte
                toutes les DELAI_ENTRE_COURRIELS secondes.
              Les identifiants viennent du fichier .env (jamais dans le code).
"""

import os
import smtplib
import ssl
import threading
import time
from email.message import EmailMessage

import config
import journal

TITRES = {
    "GAZ": "ALERTE GAZ - fuite de gaz détectée",
    "FLAMME": "ALERTE FEU - flamme détectée",
    "INTRUS": "ALERTE INTRUS - mouvement détecté",
}

_dernier_envoi = {}   # type d'alerte -> moment du dernier courriel
_verrou = threading.Lock()


def est_configure():
    return all([config.GMAIL_EXPEDITEUR, config.GMAIL_MOT_DE_PASSE, config.GMAIL_DESTINATAIRE])


def _peut_envoyer(type_alerte):
    """Vérifie le délai anti-pourriel et réserve l'envoi si c'est permis."""
    with _verrou:
        maintenant = time.monotonic()
        dernier = _dernier_envoi.get(type_alerte)
        if dernier is not None and maintenant - dernier < config.DELAI_ENTRE_COURRIELS:
            return False
        _dernier_envoi[type_alerte] = maintenant
        return True


def _construire_message(type_alerte, mode, photo):
    message = EmailMessage()
    message["From"] = config.GMAIL_EXPEDITEUR
    message["To"] = config.GMAIL_DESTINATAIRE
    message["Subject"] = f"[SecurityDroid] {TITRES.get(type_alerte, type_alerte)}"

    corps = (
        f"Alerte : {TITRES.get(type_alerte, type_alerte)}\n"
        f"Date et heure : {time.strftime('%Y-%m-%d %H:%M:%S')}\n"
        f"Mode du système : {mode}\n"
    )
    if photo:
        corps += "\nUne photo de l'intrus est jointe à ce courriel.\n"
    message.set_content(corps)

    if photo and os.path.exists(photo):
        with open(photo, "rb") as fichier:
            message.add_attachment(fichier.read(), maintype="image",
                                   subtype="jpeg", filename=os.path.basename(photo))
    return message


def _envoyer(type_alerte, mode, photo, quand_envoye):
    try:
        message = _construire_message(type_alerte, mode, photo)
        contexte = ssl.create_default_context()
        with smtplib.SMTP_SSL(config.SMTP_SERVEUR, config.SMTP_PORT,
                              context=contexte, timeout=20) as serveur:
            serveur.login(config.GMAIL_EXPEDITEUR, config.GMAIL_MOT_DE_PASSE)
            serveur.send_message(message)
        journal.info("COURRIEL", f"Courriel envoyé ({type_alerte}) à {config.GMAIL_DESTINATAIRE}")
        if quand_envoye:
            quand_envoye()
    except Exception as erreur:
        journal.erreur("COURRIEL", f"Échec de l'envoi ({type_alerte}) : {erreur}")


def envoyer_alerte(type_alerte, mode, photo=None, quand_envoye=None):
    """
    Envoie le courriel en arrière-plan.
    quand_envoye : fonction appelée si l'envoi réussit (ex. : mise à jour de la BD).
    Retourne True si l'envoi a été lancé.
    """
    if not est_configure():
        journal.erreur("COURRIEL", "Gmail non configuré (voir le fichier .env)")
        return False
    if not _peut_envoyer(type_alerte):
        journal.info("COURRIEL", f"Courriel {type_alerte} ignoré (délai anti-pourriel)")
        return False

    fil = threading.Thread(target=_envoyer,
                           args=(type_alerte, mode, photo, quand_envoye), daemon=True)
    fil.start()
    return True
