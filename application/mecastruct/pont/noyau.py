"""Socle du pont : conversion en JSON, registre des calculs, appel avec capture des erreurs.

Chaque famille de pages (machines.py, structures.py…) déclare ses calculs avec @calcul("id"). Un calcul reçoit la
saisie (dict) et rend la sortie d'un service : {result, tables, status, ok}, plus des figures Plotly éventuelles.
appeler() renvoie toujours un texte JSON : {"ok": true, "sortie": …} ou {"ok": false, "erreur": "…"}.
"""

import importlib
import json
import math
import re
from collections.abc import Callable
from typing import Any

import numpy as np

FAMILLES = ("machines", "assemblages", "outils", "base")  # modules du pont chargés au premier appel (numpy, pandas, plotly suffisent)
FAMILLES_LOURDES = ("structures",)  # chargées par charger() : la page a d'abord chargé scipy et shapely
_REGISTRE: dict[str, Callable[[dict], Any]] = {}
_SOURCES: list[Callable[[], dict]] = []  # fonctions qui décrivent les formulaires d'une famille
_formulaires: dict = {}
_dm = None


def invalider_formulaires() -> None:
    """Les formulaires reprennent la base de matériaux au prochain besoin (après un ajout de l'utilisateur)."""
    _formulaires.clear()


def formulaires_de(source: Callable[[], dict]) -> None:
    """Déclare la fonction qui décrit les formulaires d'une famille (appelée une fois, au premier besoin)."""
    _SOURCES.append(source)


def calcul(ident: str) -> Callable:
    """Déclare un calcul appelable depuis la page sous le nom `ident`."""

    def enregistrer(f: Callable[[dict], Any]) -> Callable[[dict], Any]:
        _REGISTRE[ident] = f
        return f

    return enregistrer


def dm():
    """Base de matériaux et de profilés, créée une seule fois (elle sert à presque tous les calculs)."""
    global _dm
    if _dm is None:
        from mecastruct.core.data_manager import DataManager

        _dm = DataManager()
    return _dm


def utiliser(base) -> None:
    """L'application de bureau prête sa base (avec les matériaux ajoutés par l'utilisateur) au pont."""
    global _dm
    if _dm is not base:
        _dm = base
        _formulaires.clear()


_CHARGE = False  # les familles ne se chargent qu'une fois, même si un module a déjà rempli le registre (import direct)


def _assurer() -> None:
    global _CHARGE
    if not _CHARGE:
        _CHARGE = True
        _charger()


def _charger() -> None:
    for nom in FAMILLES:
        importlib.import_module(f"mecastruct.pont.{nom}")

    @calcul("formulaires")
    def formulaires(_s: dict) -> dict:
        """Tous les formulaires, par identifiant de calcul (décrits une seule fois)."""
        if not _formulaires:
            for source in _SOURCES:
                _formulaires.update(source())
        return _formulaires


def nombreFr(x: float, chiffres: int = 5) -> str:
    """Nombre lisible à la française : « 1 234,5 », « 0,0012 », « 1,2e-07 » ; NaN et infini en toutes lettres."""
    if x is None or (isinstance(x, float) and math.isnan(x)):
        return "–"
    if math.isinf(x):
        return "∞" if x > 0 else "−∞"
    if x == int(x) and abs(x) < 1e12:
        t = f"{int(x):,}".replace(",", " ")
    else:
        t = format(float(x), f".{chiffres}g")
        if "e" not in t and abs(x) >= 1000:
            entier, _, dec = t.partition(".")
            t = f"{int(entier):,}".replace(",", " ") + ("." + dec if dec else "")
    return t.replace(".", ",").replace("-", "−")


def _cellule(v: Any) -> str:
    if isinstance(v, (bool, np.bool_)):
        return "oui" if v else "non"
    if isinstance(v, (int, float, np.integer, np.floating)):
        return nombreFr(float(v))
    if v is None:
        return ""
    return str(v)


def tableJson(df) -> dict:
    """Tableau pandas → {entetes, lignes} de textes prêts à afficher (nombres à la française)."""
    lignes = [[_cellule(v) for v in ligne] for ligne in df.itertuples(index=False)]
    return {"entetes": [str(c) for c in df.columns], "lignes": lignes}


def versJson(o: Any) -> Any:
    """Objet Python du calcul → valeurs JSON : tableaux pandas, tableaux numpy, figures Plotly, NaN et infinis."""
    import pandas as pd

    if isinstance(o, pd.DataFrame):
        return tableJson(o)
    if hasattr(o, "to_plotly_json") and hasattr(o, "to_json"):  # figure Plotly
        return json.loads(o.to_json())  # {data, layout}
    if isinstance(o, dict):
        return {str(k): versJson(v) for k, v in o.items()}
    if isinstance(o, (list, tuple)):
        return [versJson(v) for v in o]
    if isinstance(o, np.ndarray):
        return versJson(o.tolist())
    if isinstance(o, (np.bool_, bool)):
        return bool(o)
    if isinstance(o, (np.integer,)):
        return int(o)
    if isinstance(o, (float, np.floating)):
        return None if not math.isfinite(float(o)) else float(o)
    if isinstance(o, pd.Series):
        return versJson(o.tolist())
    if o is None or isinstance(o, (int, str)):
        return o
    return str(o)


def charger(famille: str) -> str:
    """Charge une famille lourde (ses bibliothèques doivent être là) ; les formulaires seront relus en entier."""
    _assurer()
    importlib.import_module(f"mecastruct.pont.{famille}")
    _formulaires.clear()
    return "ok"


_EXPOSANT = re.compile(r"(?<![\w.])(\d+(?:\.\d+)?)e\+(\d{1,2})(?![\w])")


def _nombres_lisibles(message: str) -> str:
    """« 1e+09 » devient « 1 000 000 000 » dans un message d'erreur (les petits nombres « 1e-05 » ne changent pas)."""
    return _EXPOSANT.sub(lambda m: nombreFr(float(m.group(0))), message)


VALEUR_MAX = 1e18  # au-delà, aucune grandeur de ces calculs n'a de sens (et les puissances débordent)


def _trop_grande(o) -> bool:
    """Vrai si un nombre de la saisie (dans les dicts et listes imbriqués) dépasse VALEUR_MAX en valeur absolue."""
    if isinstance(o, bool):
        return False
    if isinstance(o, (int, float)):
        return abs(o) > VALEUR_MAX
    if isinstance(o, dict):
        return any(_trop_grande(v) for v in o.values())
    if isinstance(o, (list, tuple)):
        return any(_trop_grande(v) for v in o)
    return False


def _message_clair(err: Exception) -> str | None:
    """Message en français pour les erreurs techniques de calcul (division par zéro, débordement…), sinon None."""
    texte = str(err)
    if isinstance(err, ZeroDivisionError):
        return "Une valeur saisie égale à 0 empêche le calcul (division par zéro) : vérifiez les champs nuls ou les nombres de dents."
    if isinstance(err, (OverflowError, FloatingPointError)) or (isinstance(err, OSError) and err.errno == 34) \
            or "Numerical result out of range" in texte or "Cannot cast ufunc" in texte:
        return "Une valeur saisie est démesurée : le calcul dépasse ce qu'un nombre peut représenter. Vérifiez les unités."
    if isinstance(err, ValueError) and "math domain error" in texte:
        return "Le calcul n'a pas de solution avec ces valeurs (racine ou logarithme d'un nombre négatif)."
    return None


def appeler(ident: str, saisie_json: str = "{}") -> str:
    """Lance le calcul `ident` sur la saisie (texte JSON) ; rend un texte JSON, sans jamais lever d'exception."""
    _assurer()
    if ident not in _REGISTRE:  # Python ordinaire (tests, bureau) : les familles lourdes se chargent d'elles-mêmes
        for famille in FAMILLES_LOURDES:
            try:
                charger(famille)
            except ImportError:
                pass
    try:
        f = _REGISTRE[ident]
    except KeyError:
        return json.dumps({"ok": False, "erreur": f"Calcul inconnu : {ident}"}, ensure_ascii=False)
    try:
        saisie = json.loads(saisie_json or "{}")
        if not ident.startswith("conv") and _trop_grande(saisie):  # le convertisseur accepte toute grandeur
            raise ValueError(f"Une valeur saisie est trop grande (au-delà de 10¹⁸) : vérifiez les unités.")
        sortie = f(saisie)
        if isinstance(sortie, dict):
            sortie.pop("_brut", None)  # résultat complet du service : sert aux exports (pont/exports.py), pas à la page
        return json.dumps({"ok": True, "sortie": versJson(sortie)}, ensure_ascii=False, allow_nan=False)
    except Exception as err:  # noqa: BLE001 : toute erreur du calcul devient un message lisible sur la page
        message = _message_clair(err) or _nombres_lisibles(getattr(err, "message", None) or str(err) or type(err).__name__)
        return json.dumps({"ok": False, "erreur": message}, ensure_ascii=False)


def catalogue() -> str:
    """Liste des calculs disponibles (texte JSON), pour vérifier que la page et le pont sont d'accord."""
    _assurer()
    return json.dumps(sorted(_REGISTRE), ensure_ascii=False)


def tous_formulaires() -> dict:
    """Tous les formulaires chargés, par identifiant de calcul (décrits une seule fois)."""
    _assurer()
    return json.loads(appeler("formulaires"))["sortie"]
