"""
pixknit.py — Connexion entre KNIT2CODE et le site pixknit.
Envoie le patron (JSON + métadonnées) vers l'API du site.
"""

import json
import urllib.request
import urllib.error

PIXKNIT_URL = "http://localhost/pixknit/api/upload.php"


def publier_patron(data: dict) -> tuple[bool, str]:
    """
    Publie un patron sur pixknit.

    data doit contenir :
        - pseudo, password   → identifiants du compte pixknit
        - titre              → titre du patron
        - description, technique, niveau, duree, tags → métadonnées
        - couleurs           → grille 2D de couleurs hex [[...], ...]
        - largeur, hauteur, taille → dimensions de la grille

    Retourne (True, message) en cas de succès, (False, message) sinon.
    """
    try:
        body = json.dumps(data, ensure_ascii=False).encode("utf-8")
        req  = urllib.request.Request(
            PIXKNIT_URL,
            data=body,
            headers={"Content-Type": "application/json; charset=utf-8"},
            method="POST",
        )
        with urllib.request.urlopen(req, timeout=10) as response:
            texte  = response.read().decode("utf-8")
            reponse = json.loads(texte)
            if reponse.get("success"):
                return True, "Patron publié sur pixknit !"
            return False, reponse.get("error", "Erreur inconnue.")

    except urllib.error.HTTPError as e:
        try:
            detail = json.loads(e.read().decode())
            return False, detail.get("error", f"Erreur HTTP {e.code}")
        except Exception:
            return False, f"Erreur HTTP {e.code}"

    except urllib.error.URLError:
        return False, (
            "Impossible de joindre pixknit.\n"
            "Vérifie que XAMPP est lancé et que l'URL est correcte :\n"
            f"{PIXKNIT_URL}"
        )

    except Exception as e:
        return False, f"Erreur inattendue : {e}"
