# Pixnit Desktop — Éditeur de patrons pixel

Application bureau Python permettant de transformer n'importe quelle image en patron pixel art destiné au tricot, au crochet ou à la broderie. L'utilisateur importe une photo, l'ajuste avec un éditeur complet (rognage, rotation, couleurs, zoom, taille des mailles) puis exporte le patron ou le publie directement sur la plateforme web Pixnit.

**Plateforme web associée :** [Pixknit-web (PHP/MySQL)](https://github.com/Misskine/Pixnit-web)

---

## Fonctionnalités

- **Pixelisation automatique** d'une image importée selon le nombre de mailles souhaité
- **Éditeur pixel** complet :
  - Outil Crayon (changement de couleur pixel par pixel)
  - Rognage (CropDialog)
  - Rotation / miroirs (RotateDialog)
  - Zoom indépendant 25–400 %
  - Réglage de la taille des pixels
  - Affichage optionnel de la grille
- **Palette de 8 couleurs** prédéfinies adaptées aux laines courantes
- **Authentification** avec photo de profil
- **Gestion de projets** : sauvegarde / chargement (3 brouillons max par utilisateur)
- **Export multi-format** : PNG avec grille, PNG sans grille, JSON
- **Publication directe** sur la plateforme web Pixnit (partage en un clic)

---

## Stack technique

| Composant | Technologie |
|-----------|-------------|
| Langage | Python 3.14 |
| Interface | PyQt6 |
| Traitement image | Pillow (PIL) |
| Authentification + comptes | MySQL (BDD partagée avec le site) |
| Hachage mot de passe | bcrypt (compatible `password_hash` PHP) |
| Projets en cours | SQLite local (`knit2code.db`) |
| Driver MySQL | PyMySQL |

---

## Installation

### Prérequis

- **Python 3.14** installé (`c:\python314\`)
- **XAMPP** ou équivalent avec MySQL démarré
- Base de données `pixknit` créée (cf. [Pixknit-web](https://github.com/Misskine/Pixnit-web) — fichier `db.sql`)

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
   Ou en local au projet (recommandé si pas d'accès admin) :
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
   (Doit correspondre à `bd.php` du site.)

4. **Lancer l'application** :
   ```bash
   python main.py
   ```

---

## Structure du projet

```
KNIT2CODE/
├── assets/              Icônes (file.jpg, scissor.jpg, iconyarn.jpg, ...)
├── avatars/             Photos de profil des utilisateurs
├── libs/                Dépendances locales (bcrypt, PyMySQL)
├── saved_projects/      Images des projets sauvegardés
│
├── bd_config.py         Paramètres de connexion MySQL
├── db.py                Auth MySQL (bcrypt) + gestion projets SQLite
├── login.py             Fenêtre connexion / inscription
├── main.py              Fenêtre principale, canvas, dialogs
├── pixknit.py           Publication d'un patron vers la BDD partagée
├── style.qss            Feuille de style PyQt (thème Pixnit dark + lime)
│
├── knit2code.db         BDD SQLite locale (brouillons)
├── pyrightconfig.json   Configuration Pylance
└── requirements.txt
```

---

## Architecture des données

L'application utilise **deux bases distinctes** :

- **MySQL (partagée avec le site)** — table `users`, table `patrons`
  - Authentification : un compte créé sur l'app fonctionne sur le site, et vice-versa
  - Les patrons publiés depuis l'app apparaissent immédiatement dans la galerie web
- **SQLite locale** (`knit2code.db`) — table `projects`
  - Brouillons en cours d'édition (non publiés)
  - Maximum 3 projets par utilisateur

### Schéma SQLite (brouillons locaux)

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

---

## Format d'export JSON

Compatible avec l'import sur le site Pixknit :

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

---

## Identité visuelle

L'application reprend la charte graphique du site Pixnit :

- **Fond principal** : `#1c1c1c` (dark)
- **Accent** : `#c8f062` (lime)
- **Texte** : `#f7f4ed` (cream)
- **Layout** : 3 panneaux (Outils / Canvas / Couleurs + Export)
- **Polices** : DM Sans (UI) + Fraunces (titres)

Le thème est défini dans `style.qss` et chargé automatiquement au démarrage.

---

## Sécurité

| Aspect | Implémentation |
|--------|----------------|
| Hachage mot de passe | bcrypt (`password_hash` côté PHP, `bcrypt.checkpw` côté Python) |
| Injections SQL | Requêtes préparées (PyMySQL `%s` + SQLite `?`) |
| Stockage des avatars | Copie locale dans `avatars/` |
| Validation entrées | Pseudo non vide, email requis, mot de passe ≥ 4 caractères |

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
