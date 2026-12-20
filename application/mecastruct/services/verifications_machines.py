"""Éléments de machines, ossature 3D et treillis (hyperstatique et 3D) contre des solutions exactes.

Chaque valeur attendue est refaite ici à partir des seules données d'entrée, par la mécanique de manuel (équilibre,
roulement sans glissement, énergie, Lamé, Castigliano). Aucun coefficient n'est repris d'un résultat du moteur ni d'une
de ses tables : e, X, Y, constantes d'élasticité et résistance pratique sont imposés en entrée.

Ici, pas de ligne ISO 286 : la norme est comparée dans verifications_cours.py, à des valeurs du tableau ISO 286-2,
alors que le moteur compose écart fondamental, intervalle de tolérance et Δ.
"""

from __future__ import annotations

import math
from collections.abc import Callable

from mecastruct.services.verifications_base import ligne as _ligne

# ---------------------------------------------------------------------------------------------- ossature 3D

E_ACIER = 210e9
G_ACIER = 80e9


def _ossature_console() -> list[dict]:
    """Console droite horizontale, inclinée dans le plan (x, y) : les deux flexions et la torsion en même temps."""
    from mecastruct.core import frame3d

    L, A, Iy, Iz, J = 2.5, 2e-3, 8e-6, 3e-6, 1e-6
    Pv, Ph, T = 1200.0, 700.0, 250.0
    cx, cy = 3 / 5, 4 / 5  # axe de la poutre (cx ; cy ; 0) ; normale horizontale (−cy ; cx ; 0)
    r = frame3d.solveFrame3D(
        {
            "noeuds": [
                {"id": 1, "x": 0.0, "y": 0.0, "z": 0.0, "appui": "encastrement"},
                {"id": 2, "x": L * cx, "y": L * cy, "z": 0.0},
            ],
            "elements": [
                {"id": 1, "ni": 1, "nj": 2, "E": E_ACIER, "G": G_ACIER, "A": A, "Iy": Iy, "Iz": Iz, "J": J}
            ],
            # force verticale vers le bas, force horizontale normale à la poutre, couple porté par l'axe de la poutre
            "charges_nodales": [
                {"noeud": 2, "Fx": -Ph * cy, "Fy": Ph * cx, "Fz": -Pv, "Mx": T * cx, "My": T * cy}
            ],
        }
    )
    u = r["deplacements"][2]
    donnees = (
        "console de L = 2,5 m d'axe (0,6 ; 0,8 ; 0) ; E = 210 GPa, G = 80 GPa, Iy = 8·10⁻⁶ m⁴ (flexion verticale), "
        "Iz = 3·10⁻⁶ m⁴ (flexion horizontale), J = 10⁻⁶ m⁴ ; en bout : 1 200 N vers le bas, 700 N horizontaux "
        "normaux à l'axe, couple de torsion 250 N·m"
    )
    ref = "Formule de manuel : console d'Euler-Bernoulli (effort tranchant négligé) et torsion uniforme"
    p = "Poutres"
    return [
        _ligne("poutre-ossature3d-console-fleche-verticale", p, "Ossature 3D, console : flèche verticale en bout",
               donnees, "w = −Pv·L³ / (3·E·Iy)", ref, -Pv * L**3 / (3 * E_ACIER * Iy), u[2], "mm", 1e3),
        _ligne("poutre-ossature3d-console-fleche-horizontale", p,
               "Ossature 3D, console : flèche horizontale en bout, normale à l'axe", donnees,
               "v = Ph·L³ / (3·E·Iz)", ref, Ph * L**3 / (3 * E_ACIER * Iz), -cy * u[0] + cx * u[1], "mm", 1e3),
        _ligne("poutre-ossature3d-console-torsion", p, "Ossature 3D, console : angle de torsion en bout", donnees,
               "φ = T·L / (G·J)", ref, T * L / (G_ACIER * J), cx * u[3] + cy * u[4], "mrad", 1e3),
    ]


def _ossature_console_en_L() -> list[dict]:
    """Console en L dans le plan horizontal, chargée verticalement au bout : flexion des deux branches et torsion."""
    from mecastruct.core import frame3d

    a, b, P = 1.8, 1.1, 900.0
    I1, J1, I2, J2 = 8e-6, 1.2e-6, 5e-6, 9e-7
    mat = {"E": E_ACIER, "G": G_ACIER, "A": 2e-3}
    r = frame3d.solveFrame3D(
        {
            "noeuds": [
                {"id": 1, "x": 0.0, "y": 0.0, "z": 0.0, "appui": "encastrement"},
                {"id": 2, "x": a, "y": 0.0, "z": 0.0},
                {"id": 3, "x": a, "y": b, "z": 0.0},
            ],
            "elements": [
                {"id": 1, "ni": 1, "nj": 2, "Iy": I1, "Iz": 3e-6, "J": J1, **mat},
                {"id": 2, "ni": 2, "nj": 3, "Iy": I2, "Iz": 2e-6, "J": J2, **mat},
            ],
            "charges_nodales": [{"noeud": 3, "Fz": -P}],
        }
    )
    u = r["deplacements"][3]
    donnees = (
        "console en L horizontale : branche 1 a = 1,8 m selon x (Iy = 8·10⁻⁶ m⁴, J = 1,2·10⁻⁶ m⁴), branche 2 b = 1,1 m "
        "selon y (Iy = 5·10⁻⁶ m⁴) ; E = 210 GPa, G = 80 GPa ; P = 900 N vers le bas au bout libre"
    )
    ref = "Formule de manuel : Castigliano (intégrales de Mohr), flexion et torsion, effort tranchant négligé"
    p = "Poutres"
    fleche = P * a**3 / (3 * E_ACIER * I1) + P * b**3 / (3 * E_ACIER * I2) + P * a * b**2 / (G_ACIER * J1)
    rotation = P * b * a / (G_ACIER * J1) + P * b**2 / (2 * E_ACIER * I2)
    return [
        _ligne("poutre-ossature3d-L-fleche", p, "Ossature 3D, console en L : flèche au bout libre", donnees,
               "w = −[P·a³ / (3·E·I₁) + P·b³ / (3·E·I₂) + P·a·b² / (G·J₁)]", ref, -fleche, u[2], "mm", 1e3),
        _ligne("poutre-ossature3d-L-rotation", p, "Ossature 3D, console en L : rotation autour de x au bout libre",
               donnees, "θx = −[P·b·a / (G·J₁) + P·b² / (2·E·I₂)]", ref, -rotation, u[3], "mrad", 1e3),
    ]


# ------------------------------------------------------------------------------------------------- treillis


def _treillis_hyperstatique() -> list[dict]:
    """Trois barres concourantes (degré 1), résolues par la méthode des forces : la barre verticale est l'inconnue."""
    from mecastruct.core import truss_solver

    E, H, P = E_ACIER, 15000.0, 40000.0
    LA, LB, LC = 5.0, 4.0, 8.5
    SA, SB, SC = 4e-4, 2.5e-4, 6e-4
    t = truss_solver.solveTruss(
        {
            "nodes": [[-3.0, 4.0], [0.0, 4.0], [7.5, 4.0], [0.0, 0.0]],
            "bars": [[1, 4], [2, 4], [3, 4]],
            "E": E,
            "S": [SA, SB, SC],
            "supports": [[True, True], [True, True], [True, True], [False, False]],
            "loads": [[0, 0], [0, 0], [0, 0], [H, -P]],
        }
    )

    def equilibre(X: float) -> tuple[float, float, float]:
        """Efforts (N_A, N_B, N_C) en équilibre au nœud libre quand N_B = X.

        Vecteurs unitaires du nœud vers les appuis : A (−3/5 ; 4/5), B (0 ; 1), C (15/17 ; 8/17).
        x : −3/5·N_A + 15/17·N_C + H = 0 ;  y : 4/5·N_A + X + 8/17·N_C − P = 0
        """
        a11, a12, a21, a22 = -3 / 5, 15 / 17, 4 / 5, 8 / 17
        b1, b2 = -H, P - X
        det = a11 * a22 - a12 * a21
        return (b1 * a22 - a12 * b2) / det, X, (a11 * b2 - a21 * b1) / det

    N0 = equilibre(0.0)  # système de base : barre verticale coupée
    n1 = [x1 - x0 for x1, x0 in zip(equilibre(1.0), N0, strict=True)]  # effet d'une inconnue unité
    souplesse = [LA / (E * SA), LB / (E * SB), LC / (E * SC)]
    # compatibilité (théorème de Menabrea) : Σ (N0 + n·X)·n·L/(E·S) = 0
    X = -sum(a * b * f for a, b, f in zip(N0, n1, souplesse, strict=True)) / sum(
        b**2 * f for b, f in zip(n1, souplesse, strict=True)
    )
    NA, NB, _ = equilibre(X)
    donnees = (
        "nœud libre (0 ; 0) tenu par trois barres vers les appuis A (−3 ; 4), B (0 ; 4) et C (7,5 ; 4) m ; "
        "S = 400, 250 et 600 mm² ; E = 210 GPa ; au nœud libre : H = 15 000 N vers +x, P = 40 000 N vers le bas"
    )
    ref = "Formule de manuel : treillis hyperstatique par la méthode des forces (compatibilité des déplacements)"
    p = "Treillis"
    return [
        _ligne("treillis-hyper-effort-vertical", p, "Treillis hyperstatique : effort dans la barre verticale", donnees,
               "N_B = −Σ(N₀·n·L/ES) / Σ(n²·L/ES), N₀ et n tirés de l'équilibre du nœud", ref, NB, t["N"][1], "N"),
        _ligne("treillis-hyper-effort-incline", p, "Treillis hyperstatique : effort dans la barre inclinée A", donnees,
               "équilibre du nœud avec N_B connu : −3/5·N_A + 15/17·N_C + H = 0 et 4/5·N_A + N_B + 8/17·N_C = P",
               ref, NA, t["N"][0], "N"),
        _ligne("treillis-hyper-deplacement", p, "Treillis hyperstatique : déplacement vertical du nœud libre", donnees,
               "v = −N_B·L_B / (E·S_B) (allongement de la barre verticale)", ref, -NB * LB / (E * SB),
               t["displacements"][3][1], "mm", 1e3),
    ]


def _treillis_3d() -> list[dict]:
    """Trépied isostatique : équilibre du nœud chargé résolu par produits mixtes (règle de Cramer vectorielle)."""
    from mecastruct.core import truss_solver

    appuis = [(0.0, 0.0, 0.0), (4.0, 0.0, 0.0), (1.0, 3.0, 0.0)]
    tete = (1.5, 1.0, 2.5)
    F = (3000.0, -2000.0, -12000.0)
    t = truss_solver.solveTruss(
        {
            "nodes": [list(a) for a in appuis] + [list(tete)],
            "bars": [[1, 4], [2, 4], [3, 4]],
            "E": E_ACIER,
            "S": 3e-4,
            "supports": [[True] * 3] * 3 + [[False] * 3],
            "loads": [[0.0] * 3] * 3 + [list(F)],
        }
    )

    def mixte(u, v, w) -> float:
        return (
            u[0] * (v[1] * w[2] - v[2] * w[1])
            - u[1] * (v[0] * w[2] - v[2] * w[0])
            + u[2] * (v[0] * w[1] - v[1] * w[0])
        )

    # vecteurs unitaires de la tête vers les appuis : N₁·e₁ + N₂·e₂ + N₃·e₃ + F = 0
    e1, e2, e3 = ([(a[i] - tete[i]) / math.dist(a, tete) for i in range(3)] for a in appuis)
    moinsF = [-x for x in F]
    det = mixte(e1, e2, e3)
    N1 = mixte(moinsF, e2, e3) / det
    N2 = mixte(e1, moinsF, e3) / det
    donnees = (
        "trépied : appuis (0 ; 0 ; 0), (4 ; 0 ; 0) et (1 ; 3 ; 0) m, tête (1,5 ; 1 ; 2,5) m ; "
        "charge en tête F = (3 000 ; −2 000 ; −12 000) N"
    )
    ref = "Formule de manuel : équilibre d'un nœud dans l'espace (méthode des nœuds, règle de Cramer)"
    p = "Treillis"
    return [
        _ligne("treillis-3d-effort-barre-1", p, "Treillis 3D isostatique : effort dans la barre 1", donnees,
               "N₁ = [−F, e₂, e₃] / [e₁, e₂, e₃] (produits mixtes)", ref, N1, t["N"][0], "N"),
        _ligne("treillis-3d-effort-barre-2", p, "Treillis 3D isostatique : effort dans la barre 2", donnees,
               "N₂ = [e₁, −F, e₃] / [e₁, e₂, e₃] (produits mixtes)", ref, N2, t["N"][1], "N"),
    ]


# ----------------------------------------------------------------------------------------------- roulements


def _roulements() -> list[dict]:
    from mecastruct.services import machine_courses as mc

    p = "Roulements"
    ref = "Formule de manuel : durée de vie des roulements, L10 = (C/P)ⁿ"
    refW = "Formule de manuel : loi de Weibull de pente 1,5 (hypothèse du cours de roulements)"

    Fr, Fa, C, N, F = 7300.0, 3900.0, 52000.0, 720.0, 96.0
    e, X, Y = 0.35, 0.56, 1.55  # saisis, comme des valeurs de catalogue : Fa/Fr = 0,534 > e
    base = {"Fr": Fr, "Fa": Fa, "C": C, "C0": 31000.0, "N": N, "type": "billes", "F": F, "tableau": False,
            "e": e, "X": X, "Y": Y, "Lh": 5000.0}  # fmt: skip
    r = mc.computeBearingLife(base)["result"]
    P = X * Fr + Y * Fa
    L10h = 1e6 * (C / P) ** 3 / (60 * N)
    a1 = (math.log(100 / F) / math.log(100 / 90)) ** (1 / 1.5)
    d = ("roulement à billes : Fr = 7 300 N, Fa = 3 900 N, C = 52 000 N, 720 tr/min ; e = 0,35, X = 0,56, Y = 1,55 "
         "saisis ; fiabilité 96 %")  # fmt: skip
    lignes = [
        _ligne("roulements-billes-l10h", p, "Roulement à billes : durée de vie L10h", d,
               "L10h = 10⁶·(C/P)³ / (60·N)", ref, L10h, r["L10h"], "h"),
        _ligne("roulements-billes-lnh", p, "Roulement à billes : durée de vie corrigée de la fiabilité Lnh", d,
               "Lnh = a1·L10h, a1 = (ln(1/F) / ln(1/0,9))^(1/1,5)", refW, a1 * L10h, r["Lnh"], "h"),
    ]

    Fr, Fa, C, N = 14500.0, 6200.0, 83000.0, 950.0
    e, X, Y = 0.37, 0.4, 1.6
    r = mc.computeBearingLife(
        {**base, "Fr": Fr, "Fa": Fa, "C": C, "C0": 95000.0, "N": N, "type": "rouleaux", "F": 90.0,
         "e": e, "X": X, "Y": Y}  # fmt: skip
    )["result"]
    P = X * Fr + Y * Fa
    d = ("roulement à rouleaux : Fr = 14 500 N, Fa = 6 200 N, C = 83 000 N, 950 tr/min ; e = 0,37, X = 0,4, Y = 1,6 "
         "saisis ; fiabilité 90 %")  # fmt: skip
    lignes.append(
        _ligne("roulements-rouleaux-l10h", p, "Roulement à rouleaux : durée de vie L10h", d,
               "L10h = 10⁶·(C/P)^(10/3) / (60·N), P = X·Fr + Y·Fa", ref, 1e6 * (C / P) ** (10 / 3) / (60 * N),
               r["L10h"], "h")
    )

    # charge purement axiale sur un roulement radial : Fa/Fr infini > e, P = X·0 + Y·Fa (ISO 281, ANSI/ABMA 9)
    Fa, C, N, Y = 3000.0, 30000.0, 1000.0, 1.45
    r = mc.computeBearingLife({**base, "Fr": 0.0, "Fa": Fa, "C": C, "N": N, "F": 90.0, "e": 0.3, "X": 0.56, "Y": Y})["result"]
    d = "roulement à billes, charge purement axiale : Fr = 0, Fa = 3 000 N, C = 30 000 N, 1 000 tr/min ; Y = 1,45 saisi"
    lignes.append(
        _ligne("roulements-axiale-l10h", p, "Roulement à billes sous charge purement axiale : durée de vie L10h", d,
               "P = Y·Fa (Fr = 0), L10h = 10⁶·(C/P)³ / (60·N)", ref, 1e6 * (C / (Y * Fa)) ** 3 / (60 * N), r["L10h"], "h")
    )

    durees = (18000.0, 26000.0, 41000.0)
    r = mc.computeBearingSet({"L1": durees[0], "L2": durees[1], "L3": durees[2], "LG": 15000.0, "nG": 3})["result"]
    d = "trois roulements en série sur un même arbre : 18 000 h, 26 000 h et 41 000 h"
    lignes.append(
        _ligne("roulements-ensemble", p, "Ensemble de roulements en série : durée de vie", d,
               "fiabilités multipliées : 1/L_E^1,5 = Σ 1/Lj^1,5", refW,
               (1 / sum(1 / x**1.5 for x in durees)) ** (1 / 1.5), r["LE"], "h")
    )
    return lignes


# ----------------------------------------------------------------------------------------------- engrenages


def _engrenement() -> list[dict]:
    from mecastruct.core.data_manager import DataManager
    from mecastruct.services import machine_courses as mc

    m, Z1, Z2, P, N, k = 2.5, 23, 61, 4200.0, 1450.0, 7.5
    # le matériau ne sert qu'à la résistance pratique : l'effort comparé ici n'en dépend pas
    r = mc.computeGearMesh(
        {"m": m, "Z1": Z1, "Z2": Z2, "P": P, "N": N, "k": k, "materiau": "S235", "s": 1.5, "alpha": 20.0},
        DataManager(),
    )["result"]
    couple = P / (2 * math.pi * N / 60)
    Ft = couple / (m * Z1 / 2 / 1000)  # bras de levier : rayon primitif en m
    d = "pignon Z1 = 23, module 2,5 mm, 4 200 W à 1 450 tr/min, largeur b = 7,5·m, α = 20°"
    p = "Engrenages"
    return [
        _ligne("engrenages-effort-tangentiel", p, "Engrènement : effort tangentiel sur la denture", d,
               "Ft = C / (d₁/2), C = P/ω, d₁ = m·Z1", "Formule de manuel : efforts sur une denture droite", Ft, r["Ft"],
               "N"),
    ]


def _train_simple() -> list[dict]:
    from mecastruct.services import machine_courses as mc

    P, N, eta = 3500.0, 1450.0, 0.97
    Z = (17, 53, 19, 47, 23, 61)
    r = mc.computeGearTrain({"P": P, "N": N, "eta": eta, **{f"Z{i + 1}": z for i, z in enumerate(Z)}})["result"]
    couple_entree = P / (2 * math.pi * N / 60)
    couple = couple_entree * eta**3 * (Z[1] * Z[3] * Z[5]) / (Z[0] * Z[2] * Z[4])
    d = "train de trois engrènements 17/53, 19/47, 23/61 ; entrée 3 500 W à 1 450 tr/min ; η = 0,97 par engrènement"
    return [
        _ligne("engrenages-train-couple-sortie", "Engrenages", "Train simple : couple de sortie", d,
               "Cs = Ce·η³·(Z2·Z4·Z6) / (Z1·Z3·Z5), Ce = P/ωe", "Formule de manuel : train d'engrenages en série",
               couple, r["lignes"][-1]["C"], "N·m"),
    ]


def _train_epicycloidal() -> list[dict]:
    from mecastruct.services import machine_courses as mc

    Z1, Z21, Z22, Z4, Ne = 21, 33, 21, 75, 1500.0
    base = {"Z1": Z1, "Z21": Z21, "Z22": Z22, "Z4": Z4, "nSat": 3, "Ne": Ne}
    fixe = mc.computePlanetary({**base, "bloque": "couronne", "entree": "planétaire"})["result"]
    porte = mc.computePlanetary({**base, "bloque": "porte-satellites", "entree": "planétaire"})["result"]
    d = "planétaire Z1 = 21, satellite double Z21 = 33 et Z22 = 21, couronne Z4 = 75, planétaire à 1 500 tr/min"
    ref = "Formule de manuel : roulement sans glissement dans le repère du porte-satellites (Willis)"
    p = "Engrenages"
    return [
        _ligne("engrenages-epicycloidal-porte-satellites", p,
               "Train épicycloïdal, couronne bloquée : vitesse du porte-satellites", d,
               "N_PS = Ne·Z1·Z22 / (Z21·Z4 + Z1·Z22)", ref, Ne * Z1 * Z22 / (Z21 * Z4 + Z1 * Z22),
               fixe["vitesses"]["porte-satellites"], "tr/min"),
        _ligne("engrenages-epicycloidal-couronne", p,
               "Train épicycloïdal, porte-satellites bloqué : vitesse de la couronne (sens inversé)", d,
               "N₄ = −Ne·(Z1/Z21)·(Z22/Z4)", ref, -Ne * (Z1 / Z21) * (Z22 / Z4), porte["vitesses"]["couronne"],
               "tr/min"),
    ]


# ----------------------------------------------------------------------------------- freins et embrayages


def _frein() -> list[dict]:
    from mecastruct.core import brake_clutch
    from mecastruct.services import machine_courses as mc

    F, f, n, Re, Ri = 6500.0, 0.38, 2, 140.0, 85.0
    r = mc.computeBrake({"F": F, "f": f, "n": n, "Re": Re, "Ri": Ri, "N": 900.0})["result"]
    d = "frein à disque : F = 6 500 N par surface, f = 0,38, 2 surfaces, rayons 85 et 140 mm"
    ref = "Formule de manuel : intégration de la pression de contact sur la couronne"
    p = "Freins et embrayages"
    # pression constante : p = F / aire ; usure constante : p = k / r avec F = ∫ p·2π·r·dr
    pression = F / (math.pi * (Re**2 - Ri**2))
    k = F / (2 * math.pi * (Re - Ri))
    couple_pression = n * f * pression * 2 * math.pi * (Re**3 - Ri**3) / 3
    couple_usure = n * f * k * 2 * math.pi * (Re**2 - Ri**2) / 2
    return [
        _ligne("freins-couple-pression-constante", p, "Frein à disque : couple, pression constante", d,
               "Cf = n·∫ f·p·r·2π·r·dr = n·f·p·2π·(Re³ − Ri³)/3, p = F / (π·(Re² − Ri²))", ref,
               couple_pression / 1000, r["Cp"], "N·m"),
        _ligne("freins-couple-usure-constante", p, "Frein à disque : couple, usure constante", d,
               "Cf = n·f·k·π·(Re² − Ri²), p = k/r, k = F / (2π·(Re − Ri))", ref, couple_usure / 1000, r["Cu"], "N·m"),
        _ligne("freins-pression-usure-constante", p, "Frein à disque : pression maximale, usure constante", d,
               "pmax = k / Ri", ref, k / Ri, brake_clutch.maxPressure(F, Re, Ri, "usure"), "MPa"),
    ]


def _embrayage() -> list[dict]:
    from mecastruct.services import machine_courses as mc

    N, JR, CR, ts, cadence = 1750.0, 2.3, -42.0, 3.5, 45.0
    r = mc.computeClutch({"CM": 300.0, "NM": N, "JR": JR, "CR": CR, "ts": ts, "cadence": cadence})["result"]
    omega = 2 * math.pi * N / 60
    CT = JR * (omega / ts) - CR  # principe fondamental sur le récepteur : JR·ω̇ = CT + CR
    energie = CT * omega * ts / 2  # CT constant, glissement qui décroît linéairement de ω à 0
    d = "moteur à 1 750 tr/min (vitesse constante), JR = 2,3 kg·m², CR = −42 N·m, synchronisation en 3,5 s, 45 /h"
    ref = "Formule de manuel : principe fondamental de la dynamique en rotation et énergie de glissement"
    p = "Freins et embrayages"
    return [
        _ligne("freins-embrayage-couple", p, "Embrayage : couple à transmettre", d, "CT = JR·ω/ts − CR", ref, CT,
               r["CT"], "N·m"),
        _ligne("freins-embrayage-puissance", p, "Embrayage : puissance moyenne dissipée", d,
               "P = E·cadence / 3600, E = CT·ω·ts / 2", ref, energie * cadence / 3600, r["Pmoy"], "W"),
    ]


# ------------------------------------------------------------------------------- dimensionnement moteur


def _moteur() -> list[dict]:
    from mecastruct.services import machine_courses as mc

    Ca, ta, Cc, tc, Cfr, tfr = 85.0, 0.8, 38.0, 5.5, -110.0, 0.6
    Jm, Js, rs = 0.045, 3.2, 7.5
    r = mc.computeMotor(
        {"Ca": Ca, "ta": ta, "Cc": Cc, "tc": tc, "Cfr": Cfr, "tfr": tfr, "Cn": 63.0, "Cmax": 126.0, "Nmax": 1470.0,
         "Nreq": 1000.0, "Jm": Jm, "Js": Js, "rs": rs}  # fmt: skip
    )["result"]
    d = ("cycle : 85 N·m pendant 0,8 s, 38 N·m pendant 5,5 s, −110 N·m pendant 0,6 s ; Jm = 0,045 kg·m², "
         "Js = 3,2 kg·m², réduction 7,5")  # fmt: skip
    p = "Dimensionnement moteur"
    return [
        _ligne("moteur-couple-thermique", p, "Couple équivalent thermique du cycle", d,
               "Cth = √((Ca²·ta + Cc²·tc + Cfr²·tfr) / (ta + tc + tfr))",
               "Formule de manuel : couple quadratique moyen",
               math.sqrt((Ca**2 * ta + Cc**2 * tc + Cfr**2 * tfr) / (ta + tc + tfr)), r["Cth"], "N·m"),
        _ligne("moteur-inertie-ramenee", p, "Inertie ramenée à l'arbre moteur", d, "J = Jm + Js / rs²",
               "Formule de manuel : conservation de l'énergie cinétique", Jm + Js / (rs * rs), r["J"], "kg·m²"),
    ]


# ------------------------------------------------------------------------------------------------- frettage


def _frettage() -> list[dict]:
    from mecastruct.core import shrink_fit

    C, Fa, f, s = 900.0, 6000.0, 0.12, 1.8
    d, di, D, L = 60.0, 25.0, 130.0, 70.0
    Ea, nua, Em, num = 210e9, 0.30, 100e9, 0.34  # arbre en acier, moyeu moins raide : saisis ici
    r = shrink_fit.shrinkFit(
        {"C": C, "Fa": Fa, "f": f, "s": s, "d": d, "di": di, "D": D, "L": L, "Ea": Ea, "nua": nua, "Rea": 355e6,
         "Em": Em, "num": num, "Rem": 250e6, "alpham": 18e-6, "qa": 6, "qm": 7, "lissage": 4.0,
         "jeu": 0.05}  # fmt: skip
    )
    R = s * math.sqrt((C / (d / 2 / 1000)) ** 2 + Fa**2)
    pression = R / (f * (math.pi * d * L))  # MPa (N / mm²)
    # Lamé, tubes épais : déplacement radial de l'alésage du moyeu (dilaté) et de la surface de l'arbre (comprimé),
    # par unité de pression, rayons en mm et modules en MPa
    rf, ri, re = d / 2, di / 2, D / 2
    u_moyeu = rf / (Em / 1e6) * ((re**2 + rf**2) / (re**2 - rf**2) + num)
    u_arbre = -rf / (Ea / 1e6) * ((rf**2 + ri**2) / (rf**2 - ri**2) - nua)
    souplesse = 2 * (u_moyeu - u_arbre)  # serrage au diamètre par unité de pression (mm/MPa)
    donnees = ("C = 900 N·m, Fa = 6 000 N, f = 0,12, s = 1,8 ; d = 60, di = 25, D = 130, L = 70 mm ; "
               "arbre E = 210 GPa, ν = 0,30 ; moyeu E = 100 GPa, ν = 0,34")  # fmt: skip
    ref = "Formule de manuel : assemblage fretté, adhérence et tubes épais de Lamé"
    p = "Frettage"
    return [
        _ligne("frettage-effort", p, "Effort à transmettre, coefficient de sécurité compris", donnees,
               "R = s·√((2C/d)² + Fa²)", ref, R, r["R"], "N"),
        _ligne("frettage-pression-mini", p, "Pression de contact minimale nécessaire", donnees,
               "p = R / (f·π·d·L)", ref, pression, r["pMin"], "MPa"),
        _ligne("frettage-coefficient-lame", p, "Coefficient de souplesse de l'assemblage K = δ / (p·d)", donnees,
               "K = (1/Ea)·[(d² + di²)/(d² − di²) − νa] + (1/Em)·[(D² + d²)/(D² − d²) + νm]", ref, souplesse / d,
               r["K"], "10⁻⁶ MPa⁻¹", 1e6),
    ]


# -------------------------------------------------------------------------------------------- paliers lisses


def _paliers() -> list[dict]:
    from mecastruct.services import machine

    Fr, Fa, n, d, L, Dfl = 1850.0, 420.0, 230.0, 35.0, 28.0, 48.0
    saisie = {"Fr": Fr, "Fa": Fa, "n": n, "osc": 0.0, "beta": 0.0, "d": d, "L": L, "Dfl": Dfl,
              "materiau": "Bronze roulé"}  # fmt: skip
    r = machine.computeBearing(saisie)["result"]
    osc, beta = 75.0, 35.0
    ro = machine.computeBearing({**saisie, "osc": osc, "beta": beta})["result"]
    P = Fr / (d * L)
    V = (n * 2 * math.pi / 60) * (d / 2) / 1000  # ω·rayon, en m/s
    donnees = "coussinet d = 35 mm, L = 28 mm, collerette Ø 48 mm ; Fr = 1 850 N, Fa = 420 N, 230 tr/min"
    donneesOsc = "coussinet d = 35 mm, 75 oscillations par minute de demi-amplitude 35°"
    ref = "Formule de manuel : palier lisse, pression sur la surface projetée et vitesse de glissement"
    p = "Paliers lisses"
    return [
        _ligne("paliers-pression", p, "Pression diamétrale", donnees, "P = Fr / (d·L)", ref, P, r["P"], "MPa"),
        _ligne("paliers-vitesse", p, "Vitesse de glissement en rotation", donnees, "V = ω·d/2, ω = 2π·n/60", ref, V,
               r["V"], "m/s"),
        _ligne("paliers-vitesse-oscillation", p, "Vitesse de glissement moyenne en oscillation", donneesOsc,
               "V = (d/2)·(4β en radians)·f / 60", ref, (d / 2) * math.radians(4 * beta) * osc / 60 / 1000, ro["V"],
               "m/s"),
        _ligne("paliers-pression-collerette", p, "Pression sur la collerette", donnees,
               "Pa = Fa / (π·(Rfl² − r²))", ref, Fa / (math.pi * ((Dfl / 2) ** 2 - (d / 2) ** 2)),
               r["collerette"]["Pa"], "MPa"),
    ]


# (identifiant, page, fonction qui rend les lignes) : repris par services/verifications.py
GROUPES: list[tuple[str, str, Callable[[], list[dict]]]] = [
    ("poutre-ossature3d-console", "Poutres", _ossature_console),
    ("poutre-ossature3d-L", "Poutres", _ossature_console_en_L),
    ("treillis-hyper", "Treillis", _treillis_hyperstatique),
    ("treillis-3d", "Treillis", _treillis_3d),
    ("roulements", "Roulements", _roulements),
    ("engrenages-engrenement", "Engrenages", _engrenement),
    ("engrenages-train", "Engrenages", _train_simple),
    ("engrenages-epicycloidal", "Engrenages", _train_epicycloidal),
    ("freins-disque", "Freins et embrayages", _frein),
    ("freins-embrayage", "Freins et embrayages", _embrayage),
    ("moteur", "Dimensionnement moteur", _moteur),
    ("frettage", "Frettage", _frettage),
    ("paliers", "Paliers lisses", _paliers),
]
