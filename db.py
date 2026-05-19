"""
Base de données SQLite — KNIT2CODE
Tables : users, projects
"""
import sqlite3
import hashlib
import os
import shutil
from datetime import datetime

DB_FILE      = "knit2code.db"
AVATARS_DIR  = "avatars"
PROJECTS_DIR = "saved_projects"
MAX_PROJECTS = 3


def _connect():
    return sqlite3.connect(DB_FILE)


def init_db():
    os.makedirs(AVATARS_DIR,  exist_ok=True)
    os.makedirs(PROJECTS_DIR, exist_ok=True)
    with _connect() as con:
        con.executescript("""
        CREATE TABLE IF NOT EXISTS users (
            id           INTEGER PRIMARY KEY AUTOINCREMENT,
            username     TEXT    UNIQUE NOT NULL,
            password     TEXT    NOT NULL,
            profile_pic  TEXT    DEFAULT NULL,
            created_at   TEXT    DEFAULT (datetime('now'))
        );

        CREATE TABLE IF NOT EXISTS projects (
            id          INTEGER PRIMARY KEY AUTOINCREMENT,
            user_id     INTEGER NOT NULL,
            name        TEXT    NOT NULL,
            image_path  TEXT    NOT NULL,
            nb_pixels   INTEGER DEFAULT 10,
            taille_pixel INTEGER DEFAULT 10,
            created_at  TEXT    DEFAULT (datetime('now')),
            FOREIGN KEY (user_id) REFERENCES users(id)
        );
        """)


def _hash(password: str) -> str:
    return hashlib.sha256(password.encode()).hexdigest()


# ── Utilisateurs ────────────────────────────────────────────────────────────

def register(username: str, password: str) -> tuple[bool, str]:
    if not username.strip():
        return False, "Nom d'utilisateur vide."
    if len(password) < 4:
        return False, "Mot de passe trop court (4 car. min)."
    try:
        with _connect() as con:
            con.execute(
                "INSERT INTO users (username, password) VALUES (?, ?)",
                (username.strip(), _hash(password))
            )
        return True, "Compte créé !"
    except sqlite3.IntegrityError:
        return False, "Ce nom d'utilisateur existe déjà."


def login(username: str, password: str) -> tuple[bool, str]:
    with _connect() as con:
        row = con.execute(
            "SELECT password FROM users WHERE username = ?",
            (username.strip(),)
        ).fetchone()
    if not row:
        return False, "Utilisateur introuvable."
    if row[0] != _hash(password):
        return False, "Mot de passe incorrect."
    return True, f"Bienvenue, {username} !"


def get_user(username: str) -> dict | None:
    with _connect() as con:
        row = con.execute(
            "SELECT id, username, profile_pic, created_at FROM users WHERE username = ?",
            (username,)
        ).fetchone()
    if not row:
        return None
    return {"id": row[0], "username": row[1],
            "profile_pic": row[2], "created_at": row[3]}


def set_profile_pic(username: str, src_path: str) -> str:
    """Copie l'image dans avatars/ et met à jour la BD. Retourne le nouveau chemin."""
    ext  = os.path.splitext(src_path)[1]
    dest = os.path.join(AVATARS_DIR, f"{username}{ext}")
    shutil.copy2(src_path, dest)
    with _connect() as con:
        con.execute(
            "UPDATE users SET profile_pic = ? WHERE username = ?",
            (dest, username)
        )
    return dest



def get_projects(username: str) -> list[dict]:
    with _connect() as con:
        rows = con.execute(
            """SELECT p.id, p.name, p.image_path, p.nb_pixels, p.taille_pixel, p.created_at
               FROM projects p
               JOIN users u ON p.user_id = u.id
               WHERE u.username = ?
               ORDER BY p.created_at DESC""",
            (username,)
        ).fetchall()
    return [{"id": r[0], "name": r[1], "image_path": r[2],
             "nb_pixels": r[3], "taille_pixel": r[4], "created_at": r[5]}
            for r in rows]


def save_project(username: str, name: str, image_path: str,
                 nb_pixels: int, taille_pixel: int) -> tuple[bool, str]:
    user = get_user(username)
    if not user:
        return False, "Utilisateur inconnu."

    existing = get_projects(username)
    if len(existing) >= MAX_PROJECTS:
        return False, f"Maximum {MAX_PROJECTS} projets atteint. Supprimez-en un d'abord."

    # Copier l'image dans le dossier projets
    ext  = os.path.splitext(image_path)[1]
    ts   = datetime.now().strftime("%Y%m%d_%H%M%S")
    dest = os.path.join(PROJECTS_DIR, f"{username}_{ts}{ext}")
    shutil.copy2(image_path, dest)

    with _connect() as con:
        con.execute(
            """INSERT INTO projects (user_id, name, image_path, nb_pixels, taille_pixel)
               VALUES (?, ?, ?, ?, ?)""",
            (user["id"], name.strip() or f"Projet {ts}",
             dest, nb_pixels, taille_pixel)
        )
    return True, "Projet sauvegardé !"


def delete_project(project_id: int) -> tuple[bool, str]:
    with _connect() as con:
        row = con.execute(
            "SELECT image_path FROM projects WHERE id = ?", (project_id,)
        ).fetchone()
        if not row:
            return False, "Projet introuvable."
        con.execute("DELETE FROM projects WHERE id = ?", (project_id,))
    if row[0] and os.path.exists(row[0]):
        os.remove(row[0])
    return True, "Projet supprimé."


init_db()
