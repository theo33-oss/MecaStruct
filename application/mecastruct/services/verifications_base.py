"""Briques communes aux vérifications : la ligne « valeur attendue / valeur calculée / écart » et son affichage.

Chaque ligne a un `genre`, qui dit d'où vient la valeur attendue :
- « formule » : formule fermée de manuel, refaite à la main dans le code (tolérance : arrondi de calcul) ;
- « cours » : résultat ou formule d'un cours, d'un TD ou d'un devoir (tolérance : précision d'écriture) ;
- « mesure » : essai en TP ou lecture d'abaque (tolérance : précision de la mesure ou de la lecture) ;
- « norme » : valeur d'un tableau de norme, saisie à la main.
Hors du genre « formule », la tolérance doit être justifiée en toutes lettres (`justification`).
"""

from __future__ import annotations

import math

TOLERANCE = 1e-9

# genre -> titre affiché, dans l'ordre d'affichage
GENRES: dict[str, str] = {
    "formule": "Formules de manuel (recalcul indépendant)",
    "cours": "Documents de cours et de TD",
    "mesure": "Essais et lectures d'abaques",
    "norme": "Valeurs de norme",
}


def formater(x: float, chiffres: int = 6) -> str:
    """Nombre à la française avec `chiffres` chiffres significatifs : « 1 586,98 », « 1,2·10⁻⁵ »."""
    if x is None or (isinstance(x, float) and math.isnan(x)):
        return "–"
    if x == 0:
        return "0"
    if math.isinf(x):
        return "∞" if x > 0 else "−∞"
    t = format(float(x), f".{chiffres}g")
    if "e" in t:
        mantisse, _, exposant = t.partition("e")
        n = int(exposant)
        sup = str(abs(n)).translate(str.maketrans("0123456789", "⁰¹²³⁴⁵⁶⁷⁸⁹"))
        return (mantisse.replace(".", ",") + "·10" + ("⁻" if n < 0 else "") + sup).replace("-", "−")
    entier, _, dec = t.lstrip("-").partition(".")
    entier = f"{int(entier):,}".replace(",", " ")
    return ("−" if t.startswith("-") else "") + entier + ("," + dec if dec else "")


def formater_ecart(ecart: float) -> str:
    """Écart relatif affiché. Sous 1e-9 c'est de l'arrondi, qui change d'une machine à l'autre : « < 10⁻⁹ »."""
    if not math.isfinite(ecart):
        return "–"
    if ecart <= TOLERANCE:
        return "< 10⁻⁹"
    pourcent = ecart * 100
    return f"{formater(pourcent, 2 if pourcent < 10 else 3)} %"


def formater_tolerance(tolerance: float) -> str:
    """Tolérance affichée : « 1·10⁻⁹ » pour l'arrondi de calcul, en pour cent au-delà."""
    return formater(tolerance, 1) if tolerance <= 1e-6 else formater_ecart(tolerance)


def ligne(
    ident: str,
    page: str,
    titre: str,
    donnees: str,
    formule: str,
    reference: str,
    cible: float,
    calculee: float,
    unite: str,
    echelle: float = 1.0,
    tolerance: float = TOLERANCE,
    genre: str = "formule",
    justification: str = "",
) -> dict:
    """Une ligne de vérification ; `echelle` convertit les deux valeurs (SI) vers l'unité affichée.

    `tolerance` est relative : |calculée − cible| / |cible|.
    """
    if genre not in GENRES:
        raise ValueError(f"genre de vérification inconnu : {genre}")
    cible = float(cible) * echelle
    calculee = float(calculee) * echelle
    ecart = abs(calculee - cible) / abs(cible) if cible != 0 else abs(calculee - cible)
    ok = math.isfinite(calculee) and ecart <= tolerance
    return {
        "id": ident,
        "page": page,
        "titre": titre,
        "donnees": donnees,
        "formule": formule,
        "reference": reference,
        "genre": genre,
        "justification": justification,
        "unite": unite,
        "valeur_cible": cible,
        "valeur_calculee": calculee,
        "tolerance": tolerance,
        "ecart": ecart,
        "ok": bool(ok),
        "erreur": "",
        "cible_txt": formater(cible),
        "calculee_txt": formater(calculee),
        "ecart_txt": formater_ecart(ecart),
        "tolerance_txt": formater_tolerance(tolerance),
    }
