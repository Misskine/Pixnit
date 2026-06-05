"""
Base de données partagée avec le site pixknit (MySQL).
- Users : table `users` du site (pseudo, email, password bcrypt, pp)
- Projects (brouillons locaux) : SQLite local `knit2code.db`
- Patrons publiés : table `patrons` du site (via publier_patron)
"""
import sys, os
_HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.join(_HERE, "libs"))
sys.path.insert(0, r"C:\Users\Nour\AppData\Roaming\Python\Python314\site-packages")

import sqlite3
import os
import shutil
from datetime import datetime

import bcrypt
import pymysql
import pymysql.cursors

from bd_config import (
    MYSQL_HOST, MYSQL_PORT, MYSQL_USER, MYSQL_PASSWORD, MYSQL_DB,
)

DB_FILE      = "knit2code.db"
AVATARS_DIR  = "avatars"
PROJECTS_DIR = "saved_projects"
MAX_PROJECTS = 3


def _mysql():
    return pymysql.connect(
        host=MYSQL_HOST, port=MYSQL_PORT,
        user=MYSQL_USER, password=MYSQL_PASSWORD,
        database=MYSQL_DB, charset="utf8mb4",
        cursorclass=pymysql.cursors.DictCursor,
    )


def _sqlite():
    return sqlite3.connect(DB_FILE)


def init_db():
    os.makedirs(AVATARS_DIR, exist_ok=True)
    os.makedirs(PROJECTS_DIR, exist_ok=True)
    with _sqlite() as con:
        con.executescript("""
        CREATE TABLE IF NOT EXISTS projects (
            id           INTEGER PRIMARY KEY AUTOINCREMENT,
            user_id      INTEGER NOT NULL,
            name         TEXT NOT NULL,
            image_path   TEXT NOT NULL,
            nb_pixels    INTEGER DEFAULT 10,
            taille_pixel INTEGER DEFAULT 10,
            created_at   TEXT DEFAULT (datetime('now'))
        );
        """)


def register(username: str, password: str, email: str = "") -> tuple[bool, str]:
    if not username.strip():
        return False, "Pseudo vide."
    if not email.strip():
        return False, "Email requis."
    if len(password) < 4:
        return False, "Mot de passe trop court (4 car. min)."

    hashed = bcrypt.hashpw(password.encode("utf-8"), bcrypt.gensalt()).decode("utf-8")
    try:
        with _mysql() as con:
            with con.cursor() as cur:
                cur.execute(
                    "INSERT INTO users (pseudo, email, password) VALUES (%s, %s, %s)",
                    (username.strip(), email.strip(), hashed),
                )
            con.commit()
        return True, "Compte créé !"
    except pymysql.err.IntegrityError:
        return False, "Pseudo ou email déjà utilisé."
    except pymysql.err.OperationalError as e:
        return False, f"MySQL inaccessible — vérifie XAMPP. ({e.args[1] if len(e.args) > 1 else e})"


def login(username: str, password: str) -> tuple[bool, str]:
    try:
        with _mysql() as con:
            with con.cursor() as cur:
                cur.execute(
                    "SELECT password FROM users WHERE pseudo = %s",
                    (username.strip(),),
                )
                row = cur.fetchone()
    except pymysql.err.OperationalError as e:
        return False, f"MySQL inaccessible — vérifie XAMPP. ({e.args[1] if len(e.args) > 1 else e})"

    if not row:
        return False, "Utilisateur introuvable."
    if not bcrypt.checkpw(password.encode("utf-8"), row["password"].encode("utf-8")):
        return False, "Mot de passe incorrect."
    return True, f"Bienvenue, {username} !"


def get_user(username: str) -> dict | None:
    with _mysql() as con:
        with con.cursor() as cur:
            cur.execute(
                "SELECT id, pseudo, pp, created_at FROM users WHERE pseudo = %s",
                (username,),
            )
            row = cur.fetchone()
    if not row:
        return None
    return {
        "id":          row["id"],
        "username":    row["pseudo"],
        "profile_pic": row["pp"],
        "created_at":  str(row["created_at"]),
    }


def set_profile_pic(username: str, src_path: str) -> str:
    ext  = os.path.splitext(src_path)[1]
    dest = os.path.join(AVATARS_DIR, f"{username}{ext}")
    shutil.copy2(src_path, dest)
    with _mysql() as con:
        with con.cursor() as cur:
            cur.execute(
                "UPDATE users SET pp = %s WHERE pseudo = %s",
                (dest, username),
            )
        con.commit()
    return dest


def get_projects(username: str) -> list[dict]:
    user = get_user(username)
    if not user:
        return []
    with _sqlite() as con:
        rows = con.execute(
            """SELECT id, name, image_path, nb_pixels, taille_pixel, created_at
               FROM projects WHERE user_id = ? ORDER BY created_at DESC""",
            (user["id"],),
        ).fetchall()
    return [{"id": r[0], "name": r[1], "image_path": r[2],
             "nb_pixels": r[3], "taille_pixel": r[4], "created_at": r[5]}
            for r in rows]


def save_project(username: str, name: str, image_path: str,
                 nb_pixels: int, taille_pixel: int) -> tuple[bool, str]:
    user = get_user(username)
    if not user:
        return False, "Utilisateur inconnu."

    if len(get_projects(username)) >= MAX_PROJECTS:
        return False, f"Maximum {MAX_PROJECTS} projets atteint. Supprimez-en un d'abord."

    ext  = os.path.splitext(image_path)[1]
    ts   = datetime.now().strftime("%Y%m%d_%H%M%S")
    dest = os.path.join(PROJECTS_DIR, f"{username}_{ts}{ext}")
    shutil.copy2(image_path, dest)

    with _sqlite() as con:
        con.execute(
            """INSERT INTO projects (user_id, name, image_path, nb_pixels, taille_pixel)
               VALUES (?, ?, ?, ?, ?)""",
            (user["id"], name.strip() or f"Projet {ts}", dest, nb_pixels, taille_pixel),
        )
    return True, "Projet sauvegardé !"


def delete_project(project_id: int) -> tuple[bool, str]:
    with _sqlite() as con:
        row = con.execute(
            "SELECT image_path FROM projects WHERE id = ?", (project_id,),
        ).fetchone()
        if not row:
            return False, "Projet introuvable."
        con.execute("DELETE FROM projects WHERE id = ?", (project_id,))
    if row[0] and os.path.exists(row[0]):
        os.remove(row[0])
    return True, "Projet supprimé."


init_db()
