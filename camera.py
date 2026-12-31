"""
Titre       : SecurityDroid - Système de sécurité portable
Auteurs     : Philip Mai, Pierre-Louis Marc-Hernest, Brian Wu
Fichier     : camera.py
Description : Caméra Raspberry Pi (Picamera2). Elle est allumée seulement en
              mode intrus et prend une photo horodatée lors d'un mouvement.
              Si la caméra est absente, le système continue sans photos.
"""

import os
import time

import config
import journal


class Camera:

    def __init__(self):
        self._camera = None

    @property
    def active(self):
        return self._camera is not None

    def demarrer(self):
        """Allume la caméra. Retourne True si elle fonctionne."""
        if self.active:
            return True
        try:
            # Import ici : le reste du système fonctionne même sans picamera2
            from picamera2 import Picamera2
            from libcamera import Transform

            os.makedirs(config.DOSSIER_PHOTOS, exist_ok=True)
            self._camera = Picamera2()
            reglages = self._camera.create_still_configuration(transform=Transform(hflip=1))
            self._camera.configure(reglages)
            self._camera.start()
            time.sleep(2)  # laisse la caméra ajuster l'exposition
            journal.info("CAMERA", "Caméra allumée")
            return True
        except Exception as erreur:
            journal.erreur("CAMERA", f"Impossible d'allumer la caméra : {erreur}")
            self._camera = None
            return False

    def prendre_photo(self):
        """Prend une photo. Retourne son chemin, ou None en cas d'échec."""
        if not self.active:
            return None
        try:
            nom = time.strftime("intrus_%Y-%m-%d_%H-%M-%S.jpg")
            chemin = os.path.join(config.DOSSIER_PHOTOS, nom)
            self._camera.capture_file(chemin)
            journal.info("CAMERA", f"Photo enregistrée : {nom}")
            return chemin
        except Exception as erreur:
            journal.erreur("CAMERA", f"Erreur lors de la photo : {erreur}")
            return None

    def arreter(self):
        if not self.active:
            return
        try:
            self._camera.stop()
            self._camera.close()
            journal.info("CAMERA", "Caméra éteinte")
        except Exception as erreur:
            journal.erreur("CAMERA", f"Erreur à l'arrêt de la caméra : {erreur}")
        finally:
            self._camera = None
