"""Dossier temporaire des pages de graphiques : un par instance, supprimé à la fermeture ; les restes (arrêt brutal,
anciennes versions) sont nettoyés au démarrage.

Chaque instance tient un fichier verrou dans son dossier : tant qu'elle tourne, personne d'autre ne le supprime.
"""

import atexit
import re
import shutil
import tempfile
import threading
import time
from pathlib import Path

from PySide6.QtCore import QLockFile

PREFIXE = "mecastruct_"
VERROU = "verrou.lock"
# sans verrou : dossier d'une ancienne version (ou tout juste créé) ; laissé tant qu'il a servi récemment
AGE_SANS_VERROU = 2 * 24 * 3600
_NOM = re.compile(PREFIXE + r"[a-z0-9_]{8}")  # la forme des noms de tempfile.mkdtemp
_FICHIER = re.compile(r"[0-9a-f]{32}\.html|plotly\.min\.js|" + re.escape(VERROU))  # tout ce que MecaStruct y écrit

_verrous: dict[Path, QLockFile] = {}


def _verrou(dossier: Path) -> QLockFile | None:
    """Verrou du dossier, ou None s'il appartient à un programme encore ouvert."""
    verrou = QLockFile(str(dossier / VERROU))
    verrou.setStaleLockTime(0)  # jamais périmé par son âge : seulement si le programme qui le tient n'existe plus
    return verrou if verrou.tryLock(0) else None


def creer() -> Path:
    """Crée le dossier de cette instance, le verrouille et programme sa suppression à la fermeture."""
    dossier = Path(tempfile.mkdtemp(prefix=PREFIXE))
    if verrou := _verrou(dossier):
        _verrous[dossier] = verrou
    atexit.register(supprimer, dossier)
    return dossier


def supprimer(dossier: Path) -> None:
    """Supprime le dossier de cette instance."""
    if verrou := _verrous.pop(dossier, None):
        verrou.unlock()
    shutil.rmtree(dossier, ignore_errors=True)


def _abandonne(dossier: Path) -> bool:
    """Supprime `dossier` s'il est à MecaStruct et ne sert plus ; vrai s'il a été supprimé."""
    lien = dossier.is_symlink() or getattr(dossier, "is_junction", bool)()  # is_junction : Python 3.12
    if not _NOM.fullmatch(dossier.name) or lien or not dossier.is_dir():
        return False
    contenu = list(dossier.iterdir())
    if not all(_FICHIER.fullmatch(f.name) and f.is_file() for f in contenu):
        return False  # autre chose qu'un dossier de graphiques : on n'y touche pas
    if not (dossier / VERROU).exists():
        dernier = max(f.stat().st_mtime for f in [dossier, *contenu])
        if time.time() - dernier < AGE_SANS_VERROU:
            return False
    verrou = _verrou(dossier)
    if verrou is None:
        return False
    try:
        for f in contenu:
            if f.name != VERROU:
                f.unlink(missing_ok=True)
    finally:
        verrou.unlock()
    dossier.rmdir()
    return True


def nettoyer(racine: Path | None = None) -> int:
    """Supprime les dossiers abandonnés de `racine` (dossier temporaire du système) ; renvoie leur nombre."""
    n = 0
    for dossier in Path(racine or tempfile.gettempdir()).glob(PREFIXE + "*"):
        try:
            n += _abandonne(dossier)
        except OSError:  # dossier en cours d'utilisation ou droits refusés : ce sera pour une autre fois
            pass
    return n


def nettoyer_en_fond() -> None:
    """Le nettoyage au démarrage, sans retarder la fenêtre."""
    threading.Thread(target=nettoyer, daemon=True).start()
