"""icons.py — Chemins des icônes PNG de KNIT2CODE."""

import os

ICONS_DIR = os.path.join(os.path.dirname(__file__), "icons")

_FILES: dict[str, tuple[str, str | None]] = {
    "house":  ("home.png",      "home_onmouse.png"),
    "heart":  ("like.png",      "like_mouseon.png"),
    "check":  ("ok.png",        "ok_onmouse.png"),
    "person": ("user_.png",     "user_mouseon.png"),
    "save":   ("save copy.png", None),
    "folder": ("fichier.png",   None),
    "crop":   ("rogner.png",    None),
    "share":  ("connect.png",   None),
    "menu":   ("menu.png",      None),
}


def path(name: str, hover: bool = False) -> str:
    """Retourne le chemin absolu du PNG. Repli sur l'état normal si hover absent."""
    entry = _FILES.get(name)
    if entry is None:
        raise KeyError(f"Icône inconnue : {name!r}")
    normal_file, hover_file = entry
    if hover and hover_file:
        p = os.path.join(ICONS_DIR, hover_file)
        if os.path.exists(p):
            return p
    return os.path.join(ICONS_DIR, normal_file)
