# SecurityDroid — Système de sécurité portable

**Auteurs :** Philip Mai, Pierre-Louis Marc-Hernest, Brian Wu
**Cours :** 420-G74-RO Objets connectés — Cégep de Rosemont
**Matériel :** Raspberry Pi 4 modèle B + kit SunFounder V2 + caméra Raspberry Pi

## Fonctionnement

| Mode | DEL bicolore | Capteurs actifs |
|---|---|---|
| ETEINT | éteinte | aucun |
| INCENDIE | **verte** | gaz + flamme |
| INTRUS | **rouge** (clignote pendant la calibration du PIR) | gaz + flamme + mouvement + caméra |

**Bouton**

| Geste | Action |
|---|---|
| Clic simple | Allume le système en mode INCENDIE |
| Double clic | Bascule entre INCENDIE et INTRUS |
| Appui long (3 s) | Éteint le système |

**Lors d'une alerte**
1. Le buzzer joue le son de l'alerte tant qu'elle est active (flamme : sirène rapide, gaz : bi-ton lent, intrus : 3 bips).
2. L'événement est écrit dans le journal `journal/securite.log`.
3. L'alerte est enregistrée dans la base `securite.db`.
4. Un courriel Gmail est envoyé (au plus 1 par type et par minute).
5. Intrus seulement : une photo est prise dans `photos/` et jointe au courriel.

## Structure du code

| Fichier | Rôle |
|---|---|
| `main.py` | Programme principal : modes, bouton, logique des alertes, arrêt propre |
| `config.py` | Broches GPIO, délais, chemins, lecture du fichier `.env` |
| `capteurs.py` | Capteurs de gaz, de flamme et de mouvement |
| `bouton.py` | Détection du clic, du double clic et de l'appui long |
| `actionneurs.py` | Buzzer passif (sons) et DEL bicolore |
| `camera.py` | Caméra (Picamera2) : démarrage, photo, arrêt |
| `base_donnees.py` | Base SQLite : création des tables, écriture et lecture |
| `journal.py` | Fichier journal horodaté avec le type de chaque événement |
| `courriel.py` | Envoi des alertes par Gmail (avec photo en pièce jointe) |
| `graphique.py` | Création des graphiques à partir de la base |
| `.env.example` | Modèle du fichier des identifiants Gmail |

## Branchements

Rails du breadboard : **3V3 → rail +**, **GND → rail −**.

| Module | Broche du module | Branché à |
|---|---|---|
| Capteur de gaz MQ-2 | VCC | **5V0** |
| | GND | GND |
| | D0 | **GPIO17** via diviseur de tension (10 kΩ, puis 20 kΩ vers GND) |
| Capteur de flamme | VCC / GND | 3V3 / GND |
| | D0 | **GPIO27** |
| Détecteur de mouvement (PIR) | VCC (fil rouge) | **5V0** |
| | GND (fil noir) | GND |
| | OUT (fil jaune) | **GPIO23** |
| Bouton | 3V3 / GND | 3V3 / GND |
| | SIG | **GPIO24** |
| Buzzer passif | VCC / GND | 3V3 / GND |
| | SIG | **GPIO18** |
| DEL bicolore | GND | GND |
| | R | **GPIO22** |
| | G | **GPIO25** |
| Caméra | nappe | Port **CSI** (caméra) |

Diviseur de tension du capteur de gaz (le MQ-2 est alimenté en 5 V, le Pi accepte 3,3 V max) :

```
D0 ──── 10 kΩ ────┬──── GPIO17
                  │
                20 kΩ
                  │
                 GND
```

## Installation

```bash
sudo apt update
sudo apt install python3-gpiozero python3-picamera2 python3-matplotlib
```

SQLite est inclus avec Python (aucune installation).

### Configuration de Gmail

1. Le compte Gmail doit avoir la **validation en deux étapes** activée.
2. Créer un **mot de passe d'application** : Compte Google → Sécurité → Mots de passe des applications.
3. Copier `.env.example` sous le nom `.env` et y mettre l'adresse et le mot de passe d'application.

Le fichier `.env` contient un secret : il **ne doit pas** être remis avec le projet.

## Utilisation

```bash
python3 main.py        # lance le système
python3 graphique.py   # recrée les graphiques à partir de la base
```

Arrêter avec **Ctrl+C** : la caméra et les GPIO sont libérés, les alertes encore ouvertes sont fermées dans la base et les graphiques sont créés dans `graphiques/`.

Attendre 2–3 minutes après avoir allumé le Pi avant de démarrer : le capteur de gaz doit chauffer.

## Base de données (`securite.db`)

Créée automatiquement au premier lancement (`base_donnees.initialiser()`).

**Table `alertes`** — une ligne par alerte

| Colonne | Description |
|---|---|
| id | numéro de l'alerte |
| type | GAZ, FLAMME ou INTRUS |
| debut / fin | date et heure de début et de fin |
| duree_secondes | durée de l'alerte |
| mode | mode actif au moment de l'alerte |
| photo | chemin de la photo (intrus) |
| courriel_envoye | 1 si le courriel est parti, 0 sinon |

**Table `changements_mode`** — une ligne par changement de mode

| Colonne | Description |
|---|---|
| horodatage | date et heure |
| ancien_mode / nouveau_mode | ETEINT, INCENDIE ou INTRUS |
| declencheur | CLIC, DOUBLE_CLIC, APPUI_LONG ou ARRET |

## Graphiques (`graphiques/`)

1. `alertes_par_type.png` — nombre d'alertes par type
2. `alertes_par_jour.png` — alertes par jour, par type
3. `chronologie.png` — périodes de chaque mode et durée de chaque alerte dans le temps

## Journal (`journal/securite.log`)

Exemple :
```
2026-12-02 14:58:19 | INFO     | [MODE] ETEINT -> INCENDIE (CLIC)
2026-12-02 14:58:20 | WARNING  | [GAZ] Fuite de gaz détectée
2026-12-02 14:58:20 | INFO     | [COURRIEL] Courriel envoyé (GAZ) à ...
2026-12-02 14:58:21 | INFO     | [GAZ] Retour à la normale
2026-12-02 14:58:26 | WARNING  | [INTRUS] Mouvement détecté (intrus)
2026-12-02 14:58:26 | INFO     | [CAMERA] Photo enregistrée : intrus_2026-12-02_14-58-26.jpg
```
