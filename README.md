# Pixnit Desktop — Éditeur de patrons pixel
Projet BTS SIO — option SLAM  
Application bureau Python permettant de transformer n'importe quelle image en patron pixel art destiné au tricot, au crochet ou à la broderie. Développée en Python avec PyQt6.

**Plateforme web associée :** [Pixknit Web (PHP/MySQL)](https://github.com/Misskine/Pixnit-web)

---

## Table des matières
1. [Présentation du projet](#1-présentation-du-projet)
2. [Contexte professionnel](#2-contexte-professionnel)
3. [Cahier des charges](#3-cahier-des-charges)
4. [Technologies utilisées](#4-technologies-utilisées)
5. [Architecture applicative](#5-architecture-applicative)
6. [Structure des fichiers](#6-structure-des-fichiers)
7. [Modèle de données](#7-modèle-de-données)
8. [Fonctionnalités](#8-fonctionnalités)
9. [Identité visuelle](#9-identité-visuelle)
10. [Sécurité](#10-sécurité)
11. [Format d'export JSON](#11-format-dexport-json)
12. [Installation locale](#12-installation-locale)
13. [Comptes de test](#13-comptes-de-test)
14. [Compétences BTS SIO mobilisées](#14-compétences-bts-sio-mobilisées)

---

## 1. Présentation du projet

Pixnit Desktop est l'application bureau de la société fictive **Mojo-Jojo de fil et de laine**. Elle permet à un utilisateur d'importer une photo, de la pixeliser automatiquement selon le nombre de mailles souhaité, puis d'affiner le rendu à l'aide d'un éditeur complet. Le patron obtenu peut être exporté en PNG ou JSON, ou publié directement sur la plateforme communautaire Pixknit Web.

L'application partage la même base MySQL que le site web : un compte créé sur l'app fonctionne sur le site, et vice-versa. Les brouillons en cours d'édition sont quant à eux stockés localement en SQLite.

---

## 2. Contexte professionnel

| Élément | Description |
|---|---|
| Entreprise (fictive) | Mojo-Jojo de fil et de laine |
| Besoin métier | Fournir un outil desktop pour créer des patrons textiles depuis une photo |
| Utilisateurs cibles | Créateurs textiles (tricot, crochet, broderie), public 15–35 ans |
| Type de projet | Application bureau Python (client lourd) |
| Durée de développement | Projet personnel BTS SIO |
| Application liée | Pixknit Web (PHP/MySQL) — [dépôt GitHub](https://github.com/Misskine/Pixnit-web) |

---

## 3. Cahier des charges

### Fonctionnalités de l'éditeur
- Importer une image (JPEG, PNG, etc.)
- Pixeliser automatiquement l'image selon le nombre de mailles souhaité
- Rogner l'image (CropDialog)
- Pivoter et retourner l'image (RotateDialog)
- Modifier une couleur pixel par pixel (outil Crayon)
- Régler la taille des pixels et le niveau de zoom (25–400 %)
- Afficher / masquer la grille
- Palette de 8 couleurs prédéfinies adaptées aux laines courantes

### Gestion des projets
- Sauvegarder un brouillon (3 max par utilisateur) en base SQLite locale
- Charger un brouillon existant
- Supprimer un brouillon

### Export et publication
- Exporter en PNG (avec ou sans grille)
- Exporter en JSON (format compatible avec l'import web)
- Publier un patron directement sur la plateforme Pixknit Web

### Authentification
- S'inscrire / se connecter (compte partagé avec le site)
- Afficher sa photo de profil

### Contraintes techniques
- Python 3.14, interface PyQt6
- Hashage des mots de passe compatible avec PHP : bcrypt (`bcrypt.checkpw` côté Python, `password_hash` côté PHP)
- Requêtes préparées pour MySQL et SQLite
- Limite de 3 brouillons par utilisateur vérifiée côté application

---

## 4. Technologies utilisées

| Composant | Technologie |
|---|---|
| Langage | Python 3.14 |
| Interface graphique | PyQt6 |
| Traitement d'image | Pillow (PIL) |
| Authentification + comptes | MySQL (base partagée avec le site) |
| Hachage mot de passe | bcrypt (compatible `password_hash` PHP) |
| Projets en cours (brouillons) | SQLite local (`knit2code.db`) |
| Driver MySQL | PyMySQL |
| Feuille de style | Qt Style Sheet (`.qss`) |
| Versionnement | Git / GitHub |

---

## 5. Architecture applicative

L'application suit une organisation en modules Python. La fenêtre principale (`main.py`) orchestre le canvas d'édition et les boîtes de dialogue. L'accès aux données est centralisé dans `db.py`, qui gère à la fois la connexion MySQL (comptes partagés) et la base SQLite locale (brouillons).

```
Fenêtre principale (main.py)
    ├── Canvas pixel art
    ├── CropDialog / RotateDialog
    └── db.py ──► MySQL (pixknit)      → users, patrons
               └──► SQLite (knit2code.db) → projects

login.py ──► db.py (authentification MySQL)

pixknit.py ──► MySQL (publication du patron)
```

---

## 6. Structure des fichiers

```
Pixnit/
├── assets/              # Icônes (file.jpg, scissor.jpg, iconyarn.jpg, ...)
├── avatars/             # Photos de profil des utilisateurs
├── libs/                # Dépendances locales (bcrypt, PyMySQL)
├── saved_projects/      # Images des projets sauvegardés
│
├── bd_config.py         # Paramètres de connexion MySQL
├── db.py                # Auth MySQL (bcrypt) + gestion projets SQLite
├── login.py             # Fenêtre connexion / inscription
├── main.py              # Fenêtre principale, canvas, dialogs
├── pixknit.py           # Publication d'un patron vers la BDD partagée
├── style.qss            # Feuille de style PyQt (thème Pixnit dark + lime)
│
├── knit2code.db         # BDD SQLite locale (brouillons)
├── pyrightconfig.json   # Configuration Pylance
├── requirements.txt     # Dépendances Python
└── README.md
```

---

## 7. Modèle de données

L'application utilise **deux bases de données distinctes**.

### 7.1 MySQL — base partagée avec le site

La même base `pixknit` que le site Pixknit Web. Deux tables sont utilisées par l'app desktop :

| Table | Utilisation |
|---|---|
| `users` | Authentification (login/inscription), photo de profil |
| `patrons` | Publication d'un patron depuis l'app vers la galerie web |

```
┌──────────────┐         ┌──────────────────┐
│    users     │         │     patrons      │
│──────────────│    ┌───►│──────────────────│
│ id (PK)      │────┘    │ id (PK)          │
│ pseudo       │         │ user_id (FK)     │
│ email        │         │ titre            │
│ password     │         │ description      │
│ pp           │         │ grille_json      │
│ created_at   │         │ tags             │
└──────────────┘         │ difficulte       │
                         │ temps            │
                         │ created_at       │
                         └──────────────────┘
```

Un compte créé dans l'app est immédiatement utilisable sur le site, et vice-versa. Un patron publié depuis l'app apparaît instantanément dans la galerie web.

### 7.2 SQLite locale — brouillons (`knit2code.db`)

Stockage des projets en cours d'édition, non publiés, propres à chaque poste. Maximum 3 brouillons par utilisateur.

```
┌──────────────────────────────────────────┐
│               projects                   │
│        (SQLite local — knit2code.db)     │
│──────────────────────────────────────────│
│ id (PK)                                  │
│ user_id  ──  référence users (MySQL)     │
│ name                                     │
│ image_path                               │
│ nb_pixels                                │
│ taille_pixel                             │
│ created_at                               │
└──────────────────────────────────────────┘
```

```sql
CREATE TABLE projects (
    id           INTEGER PRIMARY KEY AUTOINCREMENT,
    user_id      INTEGER NOT NULL,
    name         TEXT NOT NULL,
    image_path   TEXT NOT NULL,
    nb_pixels    INTEGER DEFAULT 10,
    taille_pixel INTEGER DEFAULT 10,
    created_at   TEXT DEFAULT (datetime('now'))
);
```

> Le choix du SQLite local pour les brouillons s'explique par la nature temporaire des données : un brouillon est un état de travail sur un poste donné, pas une donnée communautaire. Cela évite aussi d'écrire des données incomplètes dans la base partagée.

---

## 8. Fonctionnalités

### 8.1 Éditeur pixel art
- **Pixelisation automatique** d'une image importée selon le nombre de mailles
- **Outil Crayon** : modification couleur pixel par pixel
- **CropDialog** : rognage interactif de l'image
- **RotateDialog** : rotation et miroirs (horizontal / vertical)
- **Zoom** indépendant de 25 % à 400 %
- **Taille des pixels** : réglage de la taille d'affichage de chaque maille
- **Grille** : affichage / masquage optionnel

### 8.2 Palette de couleurs
Palette de 8 couleurs prédéfinies adaptées aux coloris de laines couramment disponibles.

### 8.3 Gestion de projets (brouillons)
- Sauvegarde d'un brouillon en SQLite local (3 max par utilisateur)
- Chargement d'un brouillon existant
- Suppression d'un brouillon

### 8.4 Export et publication
- **Export PNG avec grille** : rendu final prêt à l'impression
- **Export PNG sans grille** : rendu épuré
- **Export JSON** : format normalisé compatible avec l'import web
- **Publication** : envoi direct du patron dans la base MySQL partagée (visible immédiatement sur le site)

### 8.5 Authentification
- Connexion et inscription depuis l'app (compte partagé avec le site)
- Affichage de la photo de profil dans l'interface

---

## 9. Identité visuelle

L'application reprend la charte graphique du site Pixknit Web :

| Élément | Valeur |
|---|---|
| Fond principal | `#1c1c1c` (dark) |
| Accent | `#c8f062` (lime) |
| Texte | `#f7f4ed` (cream) |
| Layout | 3 panneaux : Outils / Canvas / Couleurs + Export |
| Polices | DM Sans (UI) + Fraunces (titres) |

Le thème est défini dans `style.qss` et chargé automatiquement au démarrage.

---

## 10. Sécurité

| Aspect | Implémentation |
|---|---|
| Hachage mot de passe | bcrypt (`password_hash` côté PHP, `bcrypt.checkpw` côté Python) — algorithme partagé entre les deux applications |
| Injections SQL | Requêtes préparées (PyMySQL `%s` pour MySQL, `?` pour SQLite) |
| Stockage des avatars | Copie locale dans `avatars/` (pas d'accès direct à la BDD pour les images) |
| Validation des entrées | Pseudo non vide, email requis, mot de passe ≥ 4 caractères |
| Limite de brouillons | Vérification côté application avant toute écriture en base SQLite |

---

## 11. Format d'export JSON

Format normalisé compatible avec l'import sur le site Pixknit Web :

```json
{
  "couleurs": [
    ["#ffffff", "#c8f062", "#1c1c1c"],
    ["#c8f062", "#1c1c1c", "#c8f062"],
    ["#1c1c1c", "#c8f062", "#ffffff"]
  ],
  "largeur": 3,
  "hauteur": 3,
  "taille": 10
}
```

La clé `couleurs` contient un tableau 2D de codes hexadécimaux représentant la grille pixel. Les champs `largeur`, `hauteur` et `taille` permettent à l'app de reconstruire fidèlement le patron à l'ouverture.

---

## 12. Installation locale

### Prérequis
- **Python 3.14** installé
- **XAMPP** (ou équivalent) avec MySQL démarré
- Base de données `pixknit` créée (voir [Pixknit-web](https://github.com/Misskine/Pixnit-web) — fichier `db.sql`)

### Étapes

1. **Cloner le dépôt** :
```bash
git clone https://github.com/Misskine/Pixnit.git
cd Pixnit
```

2. **Installer les dépendances** :
```bash
pip install -r requirements.txt
```
Ou en local au projet si pas d'accès administrateur :
```bash
pip install --target=libs -r requirements.txt
```

3. **Configurer la connexion MySQL** dans `bd_config.py` :
```python
MYSQL_HOST     = "localhost"
MYSQL_PORT     = 3306
MYSQL_USER     = "root"
MYSQL_PASSWORD = ""
MYSQL_DB       = "pixknit"
```
Ces valeurs doivent correspondre à celles de `bd.php` sur le site.

4. **Lancer l'application** :
```bash
python main.py
```

---

## 13. Comptes de test

Les comptes sont partagés avec le site Pixknit Web. Créer un compte directement depuis la fenêtre de connexion de l'application, ou utiliser un compte existant créé sur le site.

> Un compte créé dans l'app desktop est immédiatement utilisable sur le site, et réciproquement.

---

## 14. Compétences BTS SIO mobilisées

Référentiel BTS SIO option SLAM (Solutions Logicielles et Applications Métiers).

### Bloc 2 — Conception et développement d'applications

| Compétence | Mise en œuvre |
|---|---|
| Concevoir et développer une application | Architecture modulaire Python, interface PyQt6, séparation logique / UI |
| Concevoir et développer une base de données | Base SQLite locale (brouillons) + partage base MySQL avec le site |
| Gérer les données | Opérations CRUD via PyMySQL et sqlite3 (connexion, projets, publication) |
| Assurer la maintenance corrective ou évolutive | Code structuré, modules découplés, format JSON normalisé pour l'interopérabilité |

### Bloc 1 — Support et mise à disposition de services informatiques

| Compétence | Mise en œuvre |
|---|---|
| Mettre à disposition un service informatique | Application desktop autonome, base partagée permettant la publication vers le web |
| Traiter des demandes utilisateur | Gestion des erreurs (connexion échouée, brouillons pleins, export impossible) |

### Bloc 3 — Cybersécurité (transverse)

| Compétence | Mise en œuvre |
|---|---|
| Protéger les données personnelles | Hashage bcrypt compatible PHP, pas de stockage de mot de passe en clair |
| Sécuriser les équipements et les usages | Requêtes préparées (injections SQL), validation des entrées utilisateur |

### Notions techniques démontrées

- Python POO (classes, méthodes, héritage PyQt6)
- Interfaces graphiques natives avec PyQt6 (widgets, signaux/slots, dialogs)
- Traitement d'image avec Pillow (redimensionnement, recadrage, rotation, export PNG)
- Double accès base de données : PyMySQL (MySQL distant) + sqlite3 (SQLite local)
- Hashage bcrypt partagé entre Python et PHP (interopérabilité cryptographique)
- Interopérabilité applicative via format JSON normalisé
- Séparation des données temporaires (SQLite local) et des données communautaires (MySQL partagé)

---

## Équipe — Mojo-Jojo de fil et de laine

Société passionnée par les arts textiles, créant des outils numériques modernes pour les loisirs créatifs.

**Mission :** créer des ponts entre le numérique et le textile pour attirer un public de 15 à 35 ans vers le tricot, le crochet et la broderie.

---

## Licence

Open source — gratuit pour usage personnel et éducatif.

---

## Contribuer

Les contributions sont bienvenues. Pour signaler un bug ou proposer une amélioration, ouvrez une [issue](https://github.com/Misskine/Pixnit/issues) ou soumettez une pull request.
