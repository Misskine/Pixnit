"""
Publication d'un patron vers le site pixknit.
Écrit directement dans la table `patrons` de la BD MySQL partagée.
"""
import sys, os
_HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.join(_HERE, "libs"))
sys.path.insert(0, r"C:\Users\Nour\AppData\Roaming\Python\Python314\site-packages")

import json
import pymysql

from db import _mysql, get_user

NIVEAU_MAP = {
    "Débutant·e":    "Débutant",
    "Intermédiaire": "Intermédiaire",
    "Avancé·e":      "Avancé",
}


def publier_patron(data: dict) -> tuple[bool, str]:
    """
    Publie un patron dans la base partagée.

    Champs attendus :
        - username           → utilisateur authentifié (depuis la session)
        - titre, description, technique, niveau, duree, tags
        - couleurs           → grille 2D de couleurs hex
    """
    username = data.get("username", "").strip()
    titre    = data.get("titre", "").strip()
    couleurs = data.get("couleurs")

    if not username:
        return False, "Utilisateur non authentifié."
    if not titre:
        return False, "Le titre est obligatoire."
    if not isinstance(couleurs, list) or not couleurs:
        return False, "Grille de couleurs invalide."

    user = get_user(username)
    if not user:
        return False, "Compte introuvable dans la base partagée."

    description = data.get("description", "").strip()
    technique   = data.get("technique", "").strip()
    if technique:
        description = f"Technique : {technique}" + (f"\n\n{description}" if description else "")

    difficulte  = NIVEAU_MAP.get(data.get("niveau", ""))
    duree       = data.get("duree", "").strip() or None
    tags        = data.get("tags", "").strip() or None
    grille_json = json.dumps({"couleurs": couleurs}, ensure_ascii=False)

    try:
        with _mysql() as con:
            with con.cursor() as cur:
                cur.execute(
                    """INSERT INTO patrons
                       (user_id, titre, description, grille_json, tags, difficulte, temps)
                       VALUES (%s, %s, %s, %s, %s, %s, %s)""",
                    (user["id"], titre, description, grille_json,
                     tags, difficulte, duree),
                )
                patron_id = cur.lastrowid
            con.commit()
    except pymysql.err.OperationalError as e:
        return False, f"MySQL inaccessible — vérifie XAMPP. ({e.args[1] if len(e.args) > 1 else e})"
    except pymysql.err.Error as e:
        return False, f"Erreur base : {e}"

    return True, f"Patron publié sur pixknit (id #{patron_id}) !"
