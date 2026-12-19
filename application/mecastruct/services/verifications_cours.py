"""Comparaisons à des références extérieures : documents de cours, notes de TD et norme ISO 286.

Chaque `valeur_cible` vient d'un document (résultat écrit, formule de notes de TD ou valeur de norme) ; chaque
`valeur_calculee` vient du moteur ou du service que les pages appellent. Les documents et leurs pages sont ceux de
tests/test_cours.py et tests/test_machine_elements.py.

Écartés volontairement : les exports de l'application, les classeurs Excel de l'auteur, les résultats faux du cours,
les valeurs écrites nulle part (comparaison circulaire) et la flèche mesurée au TP de flexion (le TP servait justement
à déterminer E avec la même formule).
"""

from __future__ import annotations

import math
from collections.abc import Callable

from mecastruct.services.verifications_base import ligne as _ligne

REF_AIRES = "Notes de TD manuscrites « Moment des aires »"
REF_TD1 = "Notes de TD manuscrites « Td1 » (arbre en torsion), p. 1"
REF_FATIGUE = ("Éléments de dimensionnement en fatigue : support de cours et annales (Master 2 Génie mécanique, "
               "Université de Bordeaux), p. 80")  # fmt: skip
REF_ROULEMENTS = ("Calcul sur les roulements : durée de vie L10, fiabilité, charge équivalente, "
                  "ensembles de roulements (IUT de Bordeaux, GMP), {}")  # fmt: skip
REF_ENGRENAGES = "Engrenages droits : relations (IUT de Bordeaux, GMP), p. 24"
REF_EPICYCLOIDAL = "Train épicycloïdal (IUT de Bordeaux, GMP, R4.05 ICM S4), p. 19"
REF_EMBRAYAGE = "Frein – Embrayage (IUT de Bordeaux, GMP, R5.05 ICM S5), p. 18 et 19"
REF_ISO = "ISO 286-2, valeur saisie à la main"


# --------------------------------------------------------------------------------------------------- poutres


def _fleche_poutre(**champs) -> float:
    """Flèche maximale (mm) de la page Poutres pour la saisie par défaut modifiée par `champs`."""
    from mecastruct.core.data_manager import DataManager
    from mecastruct.services import beam_services

    s = beam_services.defaultBeamInput()
    s.update(champs)
    return beam_services.computeBeam(s, DataManager())["defl"]["integration"]["fmax"] * 1e3


def _consoles() -> list[dict]:
    E, Iz, L = 210000.0, 8.356e7, 2000.0  # N/mm², mm⁴, mm
    F, q = 10e3, 10.0  # N, N/mm
    appui = [{"pos": 0.0, "type": "encastrement", "name": "A"}]
    ponctuelle = {"pos": 1.5, "Fx": 0.0, "Fy": -F / 1e3, "Fz": 0.0, "name": "F", "case": "Q"}
    repartie = {"a": 0.0, "b": 1.5, "dir": "y", "type": "uniforme", "vals": "-10", "name": "q", "case": "G"}
    force = _fleche_poutre(L=L / 1e3, E=E / 1e3, Iz=Iz, sup=appui, dl=[], pl=[ponctuelle])
    reparti = _fleche_poutre(L=L / 1e3, E=E / 1e3, Iz=Iz, sup=appui, pl=[], dl=[repartie])
    commun = "console L = 2 m, E = 210 GPa, Iz = 8,356·10⁷ mm⁴ (valeurs choisies pour évaluer la formule littérale)"
    p = "Poutres"
    return [
        _ligne("poutre-console-force-3L4", p, "Console, force à 3L/4 de l'encastrement : flèche en bout",
               f"{commun} ; F = 10 000 N à 1,5 m", "f = 27·F·L³ / (128·E·I)", f"{REF_AIRES}, p. 1",
               27 * F * L**3 / (128 * E * Iz), force, "mm"),
        _ligne("poutre-console-repartie-3L4", p, "Console, charge répartie sur les 3/4 de la longueur : flèche en bout",
               f"{commun} ; q = 10 N/mm de 0 à 1,5 m", "f = 117·q·L⁴ / (2048·E·I)", f"{REF_AIRES}, p. 2",
               117 * q * L**4 / (2048 * E * Iz), reparti, "mm"),
    ]  # fmt: skip


# ------------------------------------------------------------------------------------- torsion et concentration


def _torsion_td1() -> list[dict]:
    from mecastruct.core.data_manager import DataManager
    from mecastruct.services import compute
    from mecastruct.services.examples import loadExample

    P, N, D, coef = 73.3e3, 1500.0, 50.0, 3.0
    s = loadExample("Tor")
    s.update(Mt=30 * P / (math.pi * N) / 1e3, D=D, d=0.0, L=1.0, Kt=1.0, Re=600.0, s=coef, crit="Tresca", thetaAdm=0.0)
    tau = compute.computeTorsion(s, DataManager())["result"]["tauMax"] / 1e6
    return [
        _ligne("cours-torsion-td1-limite-elastique", "Sollicitations",
               "Arbre en torsion : limite élastique minimale (Tresca)",
               "P = 73,3 kW à N = 1 500 tr/min, arbre plein D = 50 mm, coefficient de sécurité s = 3",
               "σe ≥ 2·s·τmax, τmax = 16·Mt / (π·D³), Mt = 30·P / (π·N)", REF_TD1, 114.0, 2 * coef * tau, "MPa",
               tolerance=0.0044, genre="cours", justification="valeur écrite à 1 MPa près"),
    ]  # fmt: skip


def _kt_epaulement() -> list[dict]:
    from mecastruct.services import compute

    kt = compute.computeKt("arbre_epaulement_traction", [10 / 100, 180 / 100])["result"]["Kt"]
    return [
        _ligne("cours-kt-arbre-epaule-traction", "Matériaux et profilés",
               "Arbre épaulé en traction : coefficient de concentration de contrainte Kt",
               "D = 180 mm, d = 100 mm, congé r = 10 mm (r/d = 0,1 ; D/d = 1,8), traction",
               "valeur donnée par l'énoncé (MecaStruct : ajustement de Peterson)", REF_FATIGUE, 1.95, kt, "sans unité",
               tolerance=0.03, genre="cours",
               justification="Kt donné par l'énoncé à 0,01 près, sans source, sans doute lu sur un abaque ; MecaStruct "
                             "utilise un ajustement de courbes : 3 % admis, précision usuelle d'un abaque"),
    ]  # fmt: skip


# ------------------------------------------------------------------------------------------------ roulements


def _roulements() -> list[dict]:
    from mecastruct.services import machine_courses as mc

    a1 = mc.computeBearingLife({**mc.defaultBearingInput(), "F": 96.0})["result"]["a1"]
    r = mc.computeBearingSet({"L1": 15000.0, "L2": 25000.0, "L3": 0.0, "LG": 15000.0, "nG": 2})["result"]
    p = "Roulements"
    return [
        _ligne("cours-roulement-fiabilite-a1", p, "Coefficient de fiabilité a1 à 96 %", "fiabilité F = 96 %",
               "a1 = (ln(1/F) / ln(1/0,9))^(1/1,5)", REF_ROULEMENTS.format("p. 11"), 0.53, a1, "sans unité",
               tolerance=0.0095, genre="cours", justification="valeur imprimée à 0,01 près"),
        _ligne("cours-roulement-ensemble", p, "Ensemble de deux roulements : durée de vie",
               "durées individuelles L1 = 15 000 h et L2 = 25 000 h", "LE = (Σ Lj^(−1,5))^(−1/1,5)",
               REF_ROULEMENTS.format("p. 12"), 11630.0, r["LE"], "h", tolerance=4.4e-5, genre="cours",
               justification="valeur imprimée à 1 h près"),
        _ligne("cours-roulement-iso-fiables", p, "Deux roulements iso-fiables : durée de chacun",
               "durée du guidage 15 000 h, 2 roulements", "L = LG·n^(2/3)", REF_ROULEMENTS.format("p. 12"), 23811.0,
               r["Liso"], "h", tolerance=2.2e-5, genre="cours", justification="valeur imprimée à 1 h près"),
    ]  # fmt: skip


# ---------------------------------------------------------------------------------- transmission, embrayage


def _train_engrenages() -> list[dict]:
    from mecastruct.services import machine_courses as mc

    s = {**mc.defaultGearTrainInput(), "P": 1000.0, "N": 500.0, "eta": 0.98, "Z1": 16, "Z2": 46, "Z3": 19, "Z4": 59,
         "Z5": 17, "Z6": 85}  # fmt: skip
    arbre = mc.computeGearTrain(s)["result"]["lignes"][1]
    donnees = "entrée 1 000 W à 500 tr/min, rendement 0,98, premier étage 16/46 dents"
    p = "Engrenages"
    return [
        _ligne("cours-train-puissance-intermediaire", p, "Train d'engrenages : puissance de l'arbre intermédiaire",
               donnees, "P = η·P entrée", REF_ENGRENAGES, 980.0, arbre["P"], "W", tolerance=5.2e-4, genre="cours",
               justification="valeur imprimée à 1 W près"),
        _ligne("cours-train-couple-intermediaire", p, "Train d'engrenages : couple de l'arbre intermédiaire", donnees,
               "C = 30·P / (π·N)", REF_ENGRENAGES, 54.0, arbre["C"], "N·m", tolerance=0.0093, genre="cours",
               justification="valeur imprimée à 1 N·m près"),
    ]  # fmt: skip


def _train_epicycloidal() -> list[dict]:
    from mecastruct.services import machine_courses as mc

    # Les vitesses sortent dans l'unité de l'entrée : Ne en rad/s, comme dans le cours.
    s = {**mc.defaultPlanetaryInput(), "Z1": 15, "Z21": 9, "Z22": 9, "Z4": 33, "bloque": "couronne",
         "entree": "planétaire", "Ne": 157.0}  # fmt: skip
    w3 = mc.computePlanetary(s)["result"]["vitesses"]["porte-satellites"]
    return [
        _ligne("cours-epicycloidal-porte-satellites", "Engrenages",
               "Train épicycloïdal : vitesse du porte-satellites",
               "Z1 = 15, Z2 = 9, Z4 = 33, couronne bloquée, planétaire à ω1 = 157 rad/s",
               "(ω4 − ω3) / (ω1 − ω3) = −Z1 / Z4, ω4 = 0", REF_EPICYCLOIDAL, 49.0, w3, "rad/s", tolerance=0.0103,
               genre="cours", justification="valeur imprimée à 1 rad/s près"),
    ]  # fmt: skip


def _embrayage() -> list[dict]:
    from mecastruct.services import machine_courses as mc

    s = {**mc.defaultClutchInput(), "NM": 1500.0, "JR": 1.2, "CR": -55.0, "ts": 10.0}
    couple = mc.computeClutch(s)["result"]["Cacc"]
    return [
        _ligne("cours-embrayage-couple-acceleration", "Freins et embrayages", "Embrayage : couple d'accélération",
               "JR = 1,2 kg·m², moteur à 1 500 tr/min, synchronisation en 10 s", "C = JR·ω / ts, ω = π·N / 30",
               REF_EMBRAYAGE, 18.8, couple, "N·m", tolerance=0.0027, genre="cours",
               justification="valeur imprimée à 0,1 N·m près"),
    ]  # fmt: skip


# ----------------------------------------------------------------------------------------------------- norme


def _iso_286() -> list[dict]:
    from mecastruct.services import machine

    lignes = []
    # (alésage, qualité, arbre, qualité, pièce vérifiée, écart, valeur de la norme en µm)
    for alesage, qa, arbre, qb, piece, ecart, attendu in (
        ("K", 7, "h", 6, "hole", "ES", 6.0),
        ("N", 7, "h", 6, "hole", "ES", -7.0),
        ("P", 7, "h", 6, "hole", "ES", -14.0),
        ("H", 7, "f", 7, "shaft", "ei", -41.0),
        ("H", 7, "k", 6, "shaft", "es", 15.0),
        ("H", 7, "r", 6, "shaft", "es", 41.0),
    ):
        r = machine.computeFit({"d": 30.0, "alesage": alesage, "qa": qa, "arbre": arbre, "qb": qb})["result"]
        est_alesage = piece == "hole"
        nom = f"{alesage}{qa}" if est_alesage else f"{arbre}{qb}"
        quoi = "supérieur" if ecart in ("ES", "es") else "inférieur"
        lignes.append(
            _ligne(f"norme-iso286-{'alesage' if est_alesage else 'arbre'}-{nom.lower()}-{ecart.lower()}",
                   "Ajustements ISO 286", f"{'Alésage' if est_alesage else 'Arbre'} {nom} : écart {quoi} {ecart}",
                   f"diamètre nominal 30 mm, {'alésage' if est_alesage else 'arbre'} {nom}",
                   f"{ecart} lu dans le tableau des écarts limites", REF_ISO, attendu, r[piece][ecart], "µm",
                   genre="norme", justification="valeur entière de tableau : l'application doit la rendre exactement")
        )  # fmt: skip
    return lignes


# (identifiant, page, fonction qui rend les lignes) : repris par services/verifications.py
GROUPES: list[tuple[str, str, Callable[[], list[dict]]]] = [
    ("poutre-consoles-td", "Poutres", _consoles),
    ("cours-torsion", "Sollicitations", _torsion_td1),
    ("cours-kt", "Matériaux et profilés", _kt_epaulement),
    ("cours-roulements", "Roulements", _roulements),
    ("cours-train-engrenages", "Engrenages", _train_engrenages),
    ("cours-epicycloidal", "Engrenages", _train_epicycloidal),
    ("cours-embrayage", "Freins et embrayages", _embrayage),
    ("norme-iso286", "Ajustements ISO 286", _iso_286),
]
