"""
Titre       : SecurityDroid - Système de sécurité portable
Auteurs     : Philip Mai, Pierre-Louis Marc-Hernest, Brian Wu
Fichier     : graphique.py
Description : Génère les graphiques à partir de la base de données SQLite.
              Les images sont enregistrées dans le dossier "graphiques" :
                1. alertes_par_type.png  : nombre d'alertes par type
                2. alertes_par_jour.png  : alertes par jour (barres empilées)
                3. chronologie.png       : modes du système + alertes dans le temps
              Utilisation seule :  python3 graphique.py
              (aussi appelé automatiquement à l'arrêt de main.py)
"""

import os
from collections import Counter, defaultdict
from datetime import datetime

import matplotlib
matplotlib.use("Agg")  # pas besoin d'écran pour créer les images
import matplotlib.dates as mdates
import matplotlib.pyplot as plt

import base_donnees
import config

TYPES = ["FLAMME", "GAZ", "INTRUS"]
COULEURS = {"FLAMME": "#d62728", "GAZ": "#ff7f0e", "INTRUS": "#1f77b4"}
COULEURS_MODE = {"INCENDIE": "#2ca02c", "INTRUS": "#d62728"}
FORMAT_DATE = "%Y-%m-%d %H:%M:%S"


def _date(texte):
    return datetime.strptime(texte, FORMAT_DATE)


def graphique_par_type(alertes, dossier):
    compte = Counter(type_alerte for type_alerte, _, _ in alertes)
    valeurs = [compte.get(t, 0) for t in TYPES]

    fig, ax = plt.subplots(figsize=(7, 4.5))
    barres = ax.bar(TYPES, valeurs, color=[COULEURS[t] for t in TYPES])
    ax.bar_label(barres)
    ax.set_title("Nombre d'alertes par type")
    ax.set_xlabel("Type d'alerte")
    ax.set_ylabel("Nombre d'alertes")
    ax.yaxis.get_major_locator().set_params(integer=True)
    ax.spines[["top", "right"]].set_visible(False)
    fig.tight_layout()
    chemin = os.path.join(dossier, "alertes_par_type.png")
    fig.savefig(chemin, dpi=120)
    plt.close(fig)
    return chemin


def graphique_par_jour(alertes, dossier):
    par_jour = defaultdict(Counter)
    for type_alerte, debut, _ in alertes:
        par_jour[debut[:10]][type_alerte] += 1
    jours = sorted(par_jour)

    fig, ax = plt.subplots(figsize=(8, 4.5))
    bas = [0] * len(jours)
    for t in TYPES:
        valeurs = [par_jour[j].get(t, 0) for j in jours]
        ax.bar(jours, valeurs, bottom=bas, color=COULEURS[t], label=t)
        bas = [b + v for b, v in zip(bas, valeurs)]
    ax.set_title("Alertes par jour")
    ax.set_xlabel("Jour")
    ax.set_ylabel("Nombre d'alertes")
    ax.yaxis.get_major_locator().set_params(integer=True)
    ax.legend(frameon=False)
    ax.spines[["top", "right"]].set_visible(False)
    plt.setp(ax.get_xticklabels(), rotation=30, ha="right")
    fig.tight_layout()
    chemin = os.path.join(dossier, "alertes_par_jour.png")
    fig.savefig(chemin, dpi=120)
    plt.close(fig)
    return chemin


def graphique_chronologie(alertes, modes, dossier):
    """Bandes de couleur = mode actif; barres = durée de chaque alerte."""
    fig, ax = plt.subplots(figsize=(10, 4.5))
    maintenant = datetime.now()

    # Bandes des modes (vert = incendie, rouge = intrus)
    for i, (horodatage, mode) in enumerate(modes):
        if mode not in COULEURS_MODE:
            continue
        debut = _date(horodatage)
        fin = _date(modes[i + 1][0]) if i + 1 < len(modes) else maintenant
        ax.axvspan(debut, fin, color=COULEURS_MODE[mode], alpha=0.12, lw=0)

    # Une ligne par type d'alerte
    for rang, t in enumerate(TYPES):
        segments = []
        for type_alerte, debut, duree in alertes:
            if type_alerte != t:
                continue
            duree = max(duree or 0, 2)  # au moins 2 s pour rester visible
            segments.append((mdates.date2num(_date(debut)),
                             duree / 86400))
        if segments:
            ax.broken_barh(segments, (rang - 0.3, 0.6), color=COULEURS[t])

    ax.set_yticks(range(len(TYPES)), TYPES)
    ax.set_ylim(-0.7, len(TYPES) + 0.1)  # espace en haut pour la légende
    ax.xaxis.set_major_formatter(mdates.DateFormatter("%m-%d %H:%M"))
    ax.set_title("Chronologie : modes du système et alertes")
    ax.set_xlabel("Date et heure")

    # Légende des modes
    from matplotlib.patches import Patch
    ax.legend(handles=[Patch(color=COULEURS_MODE["INCENDIE"], alpha=0.3, label="Mode incendie"),
                       Patch(color=COULEURS_MODE["INTRUS"], alpha=0.3, label="Mode intrus")],
              loc="upper left", frameon=False, ncol=2)
    ax.spines[["top", "right"]].set_visible(False)
    plt.setp(ax.get_xticklabels(), rotation=30, ha="right")
    fig.tight_layout()
    chemin = os.path.join(dossier, "chronologie.png")
    fig.savefig(chemin, dpi=120)
    plt.close(fig)
    return chemin


def generer_graphiques():
    """Crée les 3 graphiques. Retourne la liste des fichiers créés."""
    os.makedirs(config.DOSSIER_GRAPHIQUES, exist_ok=True)
    base_donnees.initialiser()
    alertes = base_donnees.lire_alertes()
    modes = base_donnees.lire_changements_mode()

    if not alertes and not modes:
        print("Aucune donnée dans la base : rien à afficher.")
        return []

    return [
        graphique_par_type(alertes, config.DOSSIER_GRAPHIQUES),
        graphique_par_jour(alertes, config.DOSSIER_GRAPHIQUES),
        graphique_chronologie(alertes, modes, config.DOSSIER_GRAPHIQUES),
    ]


if __name__ == "__main__":
    for fichier in generer_graphiques():
        print(f"Graphique créé : {fichier}")
