"""Assemblages chargés en traction ou en compression : vis et taraudage, effort voulu, arrachage, emmanchement serré.

Unités : N, mm, MPa (N/mm²), N·m pour les couples. Chaque formule est rappelée avec ses sources dans
services/sources.py (clés « fil », « eff », « arr », « ser ») et dans LIMITES.md.

- Géométrie des filets métriques ISO : table de data/filetages_iso.json (ISO 68-1, ISO 724), section résistante
  As = π/4·((d2 + d3)/2)² (ISO 898-1).
- Classes de qualité des vis : ISO 898-1 (Rm et ReL ou Rp0,2 minimaux ; valeurs nominales pour l'Eurocode 3).
- Arrachement des filets : aires de cisaillement de FED-STD-H28/2B, reprises par le Machinery's Handbook et par
  Alexander (1977), base du § 5.5.5 de la VDI 2230-1, avec ses facteurs de dilatation de l'écrou C1 et de flexion
  des filets C2 (vis) et C3 (taraudage), plafonnés à 1 (jamais de gain de résistance).
- Précharge admissible et couple de serrage : VDI 2230-1 (2015), relation couple-tension de l'ISO 16047.
- Arrachage selon l'Eurocode 3 : EN 1993-1-8, tableau 3.4 (Ft,Rd et Bp,Rd).
- Emmanchement serré : tubes épais de Lamé, pression et effort axial de DIN 7190-1 et de Shigley (§ 3-16).
- Flambement de la partie comprimée : core/buckling.analyze (Euler, Rankine ou compression simple, page Flambage).
"""

import math

from mecastruct.core import fits
from mecastruct.core.errors import MecaStructError
from mecastruct.core.shrink_fit import LETTRES_SERRAGE
from mecastruct.core.utils import load_json

_ID = "MecaStruct:AxialJoints:invalidInput"
E_ACIER = 210000.0  # MPa, module des vis en acier (EN 1993-1-1, 3.2.6)
TAN30 = math.tan(math.radians(30))  # 0,57735 : demi-angle du filet ISO (60°)

# ISO 898-1 (2013), tableau 3 : (Rm mini, ReL, Rp0,2 ou Rpf mini) en MPa, pour d ≤ 16 mm puis d > 16 mm ; recoupé
# avec TR Fastenings (« Screws and bolts mechanical properties », ISO 898-1) et ASTM F568M (8.8, 10.9, 12.9)
CLASSES = {
    "4.6": ((400, 240), (400, 240)),
    "4.8": ((420, 340), (420, 340)),
    "5.6": ((500, 300), (500, 300)),
    "5.8": ((520, 420), (520, 420)),
    "6.8": ((600, 480), (600, 480)),
    "8.8": ((800, 640), (830, 660)),
    "9.8": ((900, 720), None),  # classe définie seulement jusqu'à 16 mm
    "10.9": ((1040, 940), (1040, 940)),
    "12.9": ((1220, 1100), (1220, 1100)),
}
EC3_CLASSES = ("4.6", "4.8", "5.6", "5.8", "6.8", "8.8", "10.9")  # EN 1993-1-8, tableau 3.1
SENS = ("traction", "compression")
# conditions aux limites de core/buckling.listConditions (id, libellé, L'/L) : recopiées ici car buckling charge scipy,
# absent au démarrage du site ; tests/test_assemblages.py vérifie qu'elles restent identiques
CONDITIONS = (
    ("encastre-libre", "encastré-libre", "2"),
    ("articule-articule", "articulé-articulé", "1"),
    ("encastre-articule", "encastré-articulé", "1/√2"),
    ("encastre-encastre", "encastré-encastré", "1/2"),
)


def _pos(v, quoi: str) -> float:
    try:
        x = float(v)
    except (TypeError, ValueError):
        raise MecaStructError(_ID, f"{quoi} doit être un nombre (reçu : {v}).") from None
    if not math.isfinite(x) or x <= 0:
        raise MecaStructError(_ID, f"{quoi} doit être strictement positif (reçu : {v}).")
    return x


def _sens(p: dict) -> str:
    sens = p.get("sens", "traction")
    if sens not in SENS:
        raise MecaStructError(_ID, f"Sens inconnu : « {sens} » (traction ou compression).")
    return sens


# ------------------------------------------------------------------------------------------- filets et classes


def threads() -> dict:
    """Filetages métriques ISO du tableau (pas gros et fins) : nom → {d, P, d2, D1, d3, fin} en mm."""
    t = load_json("filetages_iso.json")
    tab = {}
    for fin, lignes in ((False, t["gros"]), (True, t["fin"])):
        for dn, pas, d2, D1, d3, _As in lignes:
            nom = f"M{dn:g}" + (f"x{pas:g}" if fin else "")
            tab[nom] = {"d": dn, "P": pas, "d2": d2, "D1": D1, "d3": d3, "fin": fin}
    return tab


def threadGeometry(nom: str) -> dict:
    """Diamètres et sections d'un filetage ISO : d, P, d2, D1, d3 (table), ds = (d2 + d3)/2, As = π·ds²/4, A3 = π·d3²/4."""
    tab = threads()
    if nom not in tab:
        raise MecaStructError(_ID, f"Filetage inconnu : « {nom} ».")
    g = dict(tab[nom])
    g["nom"] = nom
    g["ds"] = (g["d2"] + g["d3"]) / 2
    g["As"] = math.pi * g["ds"] ** 2 / 4
    g["A3"] = math.pi * g["d3"] ** 2 / 4
    return g


def propertyClass(classe: str, d: float) -> dict:
    """Classe de qualité ISO 898-1 : Rm et Re minimaux (MPa) pour le diamètre d, et valeurs nominales fub, fyb (EN 1993-1-8)."""
    if classe not in CLASSES:
        raise MecaStructError(_ID, f"Classe de qualité inconnue : « {classe} ».")
    mini = CLASSES[classe][0 if d <= 16 else 1]
    if mini is None:
        raise MecaStructError(_ID, f"La classe {classe} n'est définie par l'ISO 898-1 que jusqu'à M16.")
    a, b = classe.split(".")
    fub = int(a) * 100.0
    return {"classe": classe, "Rm": float(mini[0]), "Re": float(mini[1]), "fub": fub, "fyb": fub * int(b) / 10}


def strippingAreas(g: dict, Le: float) -> tuple[float, float]:
    """Aires cisaillées (mm²) des filets sur la longueur en prise Le : (filets de la vis, filets du taraudage).

    Vis : π·D1·Le·(1/2 + tan30°·(d2 − D1)/P), cylindre au diamètre intérieur du taraudage ;
    taraudage : π·d·Le·(1/2 + tan30°·(d − d2)/P), cylindre au diamètre extérieur de la vis.
    Diamètres de base (sans tolérance) : 0,75·π·D1·Le et 0,875·π·d·Le pour le profil ISO.
    """
    av = math.pi * g["D1"] * Le * (0.5 + TAN30 * (g["d2"] - g["D1"]) / g["P"])
    at = math.pi * g["d"] * Le * (0.5 + TAN30 * (g["d"] - g["d2"]) / g["P"])
    return av, at


def strippingFactors(g: dict, Rm_vis: float, Rm_tar: float, sd: float = 0.0) -> dict:
    """Facteurs de l'arrachement des filets, VDI 2230-1 § 5.5.5 (d'après Alexander, SAE 770420, 1977).

    Rs = Rm_tar·Atar/(Rm_vis·Avis) : Rs < 1, le taraudage est le plus faible. C1 (dilatation de l'écrou) vaut
    3,8·(s/d) − (s/d)² − 2,61 pour 1,4 ≤ s/d < 1,9 (s : largeur sur plats ou diamètre extérieur de l'écrou), 1 au-delà
    et pour un taraudage dans une pièce massive (sd = 0). Flexion des filets : C3 = 0,728 + 1,769·Rs − 2,896·Rs² +
    1,296·Rs³ (taraudage, 0,4 ≤ Rs < 1) et C2 = 5,594 − 13,682·Rs + 14,107·Rs² − 6,057·Rs³ + 0,9353·Rs⁴ (vis,
    1 ≤ Rs ≤ 2,2) ; 0,897 (valeur des deux polynômes à Rs = 1) pour l'autre filet. Prudence : Rs ramené dans le
    domaine des polynômes et chaque facteur plafonné à 1.
    """
    av, at = strippingAreas(g, 1.0)
    Rs = Rm_tar * at / (Rm_vis * av)
    if sd and sd > 0:
        if sd < 1.4:
            raise MecaStructError(_ID, f"Rapport s/d = {sd:g} < 1,4 : écrou trop mince, hors du domaine de la VDI 2230.")
        C1 = 1.0 if sd >= 1.9 else 3.8 * sd - sd**2 - 2.61
    else:
        C1 = 1.0
    if Rs < 1:
        r = max(Rs, 0.4)
        C2, C3 = 0.897, min(1.0, 0.728 + 1.769 * r - 2.896 * r**2 + 1.296 * r**3)
    else:
        r = min(Rs, 2.2)
        C2, C3 = min(1.0, 5.594 - 13.682 * r + 14.107 * r**2 - 6.057 * r**3 + 0.9353 * r**4), 0.897
    return {"Rs": Rs, "C1": C1, "C2": C2, "C3": C3, "sd": float(sd or 0.0), "kvis": C1 * C2, "ktar": C1 * C3}


def _ligneFacteurs(f: dict) -> str:
    ou = "taraudage dans une pièce massive" if f["sd"] <= 0 else f"écrou s/d = {f['sd']:g}"
    return (f"Facteurs VDI 2230 ({ou}) : Rs = {f['Rs']:.3g} ({'taraudage' if f['Rs'] < 1 else 'vis'} le plus faible), "
            f"C1 = {f['C1']:.3g}, C2 = {f['C2']:.3g} (vis), C3 = {f['C3']:.3g} (taraudage)")


def preloadVDI(g: dict, Re: float, nu: float, muG: float) -> float:
    """Précharge de montage admissible FM,zul (N), VDI 2230-1 : contrainte équivalente de Von Mises = ν·Rp0,2 au montage.

    FM,zul = As·ν·Re / √(1 + 3·[3/2·(d2/ds)·(P/(π·d2) + 1,155·μG)]²).
    """
    k = 1.5 * (g["d2"] / g["ds"]) * (g["P"] / (math.pi * g["d2"]) + 1.155 * muG)
    return g["As"] * nu * Re / math.sqrt(1 + 3 * k**2)


def torqueVDI(F: float, g: dict, muG: float, muK: float, DKm: float) -> float:
    """Couple de serrage (N·m) pour l'effort axial F (N) : MA = F·(0,16·P + 0,58·μG·d2 + μK·DKm/2) (VDI 2230-1, ISO 16047)."""
    return F * (0.16 * g["P"] + 0.58 * muG * g["d2"] + muK * DKm / 2) / 1e3


def _flambement(P: float, A: float, I: float, Lf: float, condition: str, Re: float, E: float, s: float) -> dict:
    """Partie comprimée de longueur libre Lf (mm) : charge critique et admissible (N) par core/buckling.analyze."""
    from mecastruct.core import buckling  # scipy : chargé par la page (paquets) seulement quand il sert

    r = buckling.analyze({"E": E * 1e6, "Re": Re * 1e6, "S": A * 1e-6, "Iz": I * 1e-12, "Iy": I * 1e-12, "L": Lf / 1e3,
                          "condition": condition, "s": s, "P": P})  # fmt: skip
    return {"Pcrit": r["Pcrit"], "Padm": r["Padm"], "lambda": r["lambda"], "lambdaLim": r["lambdaLim"],
            "regime": r["regime"], "Lp": r["Lp"] * 1e3, "condition": r["conditionText"]}  # fmt: skip


def _flambementVis(p: dict, g: dict, F: float, Re: float, s: float) -> dict | None:
    Lf = float(p.get("Lf") or 0.0)
    if _sens(p) != "compression" or Lf <= 0:
        return None
    return _flambement(F, g["A3"], math.pi * g["d3"] ** 4 / 64, Lf, p.get("condition", "articule-articule"), Re,
                       float(p.get("E") or E_ACIER), s)  # fmt: skip


# --------------------------------------------------------------------------------------------------- filetage


def screwJoint(p: dict) -> dict:
    """Vis dans un écrou ou un taraudage, sous un effort axial F de traction ou de compression.

    Entrées : filetage (nom ISO), classe (ISO 898-1), sens, F (N), s, Le (mm, longueur en prise), Rm_tar (MPa,
    matériau taraudé), ktau (τ rupture / Rm), muG, muK, dw et dh (mm, appui sous tête), nu (utilisation de Re au
    montage, VDI 2230), Lf (mm, longueur libre comprimée, 0 = sans flambement), condition, E (MPa).
    Sortie : géométrie, contraintes, efforts d'arrachement des filets, longueur en prise pour que la vis casse avant
    les filets, précharge FM,zul et couples, flambement (compression), report, latex.
    """
    g = threadGeometry(p["filetage"])
    c = propertyClass(p["classe"], g["d"])
    sens = _sens(p)
    F, s, Le = (
        _pos(p["F"], "L'effort F"),
        _pos(p["s"], "Le coefficient de sécurité"),
        _pos(p["Le"], "La longueur en prise Le"),
    )
    Rm_tar, ktau = _pos(p["Rm_tar"], "Rm du taraudage"), _pos(p["ktau"], "Le rapport τ/Rm")
    muG, muK, nu = float(p["muG"]), float(p["muK"]), _pos(p["nu"], "L'utilisation ν")
    dw, dh = _pos(p["dw"], "dw"), float(p.get("dh") or 0.0)
    if not 0 <= dh < dw:
        raise MecaStructError(_ID, f"Il faut 0 ≤ dh < dw (dh = {dh:g}, dw = {dw:g} mm).")
    Rm, Re = c["Rm"], c["Re"]
    sigma = F / g["As"]
    av, at = strippingAreas(g, Le)
    fa = strippingFactors(g, Rm, Rm_tar, float(p.get("sd") or 0.0))
    Fv, Ft = ktau * Rm * av * fa["kvis"], ktau * Rm_tar * at * fa["ktar"]
    Frupt = Rm * g["As"]
    Le_rupt = max(Frupt / (Fv / Le), Frupt / (Ft / Le))
    DKm = (dw + dh) / 2
    FMzul = preloadVDI(g, Re, nu, muG)
    MAzul, MAF = torqueVDI(FMzul, g, muG, muK, DKm), torqueVDI(F, g, muG, muK, DKm)
    fl = _flambementVis(p, g, F, Re, s)
    nom = f"{g['nom']} classe {c['classe']}"
    report = [
        f"Filetage {g['nom']} : P = {g['P']:g} mm, d2 = {g['d2']:g}, D1 = {g['D1']:g}, d3 = {g['d3']:g} mm ; "
        f"As = π/4·((d2 + d3)/2)² = {g['As']:.4g} mm²",
        f"Classe {c['classe']} (ISO 898-1, minimums) : Rm = {Rm:g} MPa, Re = {Re:g} MPa",
        f"Vis en {sens} : σ = F/As = {F:.5g}/{g['As']:.4g} = {sigma:.4g} MPa, admissible Re/s = {Re / s:.4g} MPa",
        _ligneFacteurs(fa),
        f"Filets de la vis : A = π·D1·Le·(1/2 + tan30°·(d2 − D1)/P) = {av:.4g} mm² ; F = kτ·Rm·A·C1·C2 = {Fv:.5g} N",
        f"Filets du taraudage : A = π·d·Le·(1/2 + tan30°·(d − d2)/P) = {at:.4g} mm² ; F = kτ·Rm·A·C1·C3 = {Ft:.5g} N",
        f"Rupture de la vis Rm·As = {Frupt:.5g} N : la vis casse avant les filets si Le ≥ {Le_rupt:.3g} mm "
        f"({Le_rupt / g['d']:.2g}·d)",
        f"Précharge admissible (VDI 2230, ν = {nu:g}, μG = {muG:g}) : FM,zul = {FMzul:.5g} N ; couple "
        f"MA = F·(0,16·P + 0,58·μG·d2 + μK·DKm/2) = {MAzul:.4g} N·m (DKm = {DKm:.4g} mm)",
        f"Couple pour produire l'effort F = {F:.5g} N : {MAF:.4g} N·m",
    ]
    if fl:
        report.append(
            f"Flambement de la vis comprimée ({fl['condition']}, L' = {fl['Lp']:.4g} mm, λ = {fl['lambda']:.3g}) : "
            f"Pcrit = {fl['Pcrit']:.5g} N, admissible Pcrit/s = {fl['Padm']:.5g} N"
        )
    latex = [
        rf"A_s = \frac{{\pi}}{{4}}\left(\frac{{d_2 + d_3}}{{2}}\right)^2 = {g['As']:.4g}\ \mathrm{{mm^2}}",
        rf"\sigma = \frac{{F}}{{A_s}} = \frac{{{F:.5g}}}{{{g['As']:.4g}}} = {sigma:.4g}\ \mathrm{{MPa}}",
        rf"A_{{vis}} = \pi D_1 L_e\left(\tfrac12 + \tan 30^\circ\,\frac{{d_2 - D_1}}{{P}}\right) = {av:.4g}\ \mathrm{{mm^2}}",
        rf"A_{{tar}} = \pi d L_e\left(\tfrac12 + \tan 30^\circ\,\frac{{d - d_2}}{{P}}\right) = {at:.4g}\ \mathrm{{mm^2}}",
        rf"F_{{vis}} = k_\tau R_m A_{{vis}} C_1 C_2 = {Fv:.5g}\ \mathrm{{N}},\ F_{{tar}} = k_\tau R_{{m,tar}} A_{{tar}} C_1 C_3 = {Ft:.5g}\ \mathrm{{N}}",
        rf"F_{{M,zul}} = \frac{{A_s\,\nu\,R_e}}{{\sqrt{{1 + 3\left[\frac32\frac{{d_2}}{{d_s}}\left(\frac{{P}}{{\pi d_2}} + 1{{,}}155\,\mu_G\right)\right]^2}}}} = {FMzul:.5g}\ \mathrm{{N}}",
        rf"M_A = F\left(0{{,}}16\,P + 0{{,}}58\,\mu_G\,d_2 + \mu_K\frac{{D_{{Km}}}}{{2}}\right) = {MAzul:.4g}\ \mathrm{{N\cdot m}}",
    ]
    return {"geometrie": g, "classe": c, "sens": sens, "nom": nom, "F": F, "s": s, "Le": Le, "sigma": sigma,
            "sigmaAdm": Re / s, "Rm": Rm, "Re": Re, "Avis": av, "Atar": at, "Fvis": Fv, "Ftar": Ft, "Frupt": Frupt, "facteurs": fa,
            "LeRupt": Le_rupt, "DKm": DKm, "FMzul": FMzul, "MAzul": MAzul, "MAF": MAF, "flambement": fl,
            "report": report, "latex": latex}  # fmt: skip


# ----------------------------------------------------------------------------------------------- effort voulu


def targetForce(p: dict) -> dict:
    """Effort voulu : plus petite vis ISO à pas gros qui tient F avec le coefficient s, longueur en prise et couple.

    Entrées : sens, F (N), s, classe, Rm_tar (MPa), ktau, K (coefficient de couple T = K·F·d), Lf (mm), condition,
    E (MPa). La vis retenue est la première du tableau (pas gros) telle que s·F ≤ Re·As et, en compression avec
    Lf > 0, F ≤ Pcrit/s. Longueur en prise : la plus grande de celle qui tient s·F (filets de la vis et du taraudage)
    et de celle qui fait casser la vis avant ses filets.
    """
    sens = _sens(p)
    F, s = _pos(p["F"], "L'effort F"), _pos(p["s"], "Le coefficient de sécurité")
    Rm_tar, ktau, K = (
        _pos(p["Rm_tar"], "Rm du taraudage"),
        _pos(p["ktau"], "Le rapport τ/Rm"),
        _pos(p["K"], "Le coefficient de couple K"),
    )
    essais, retenu = [], None
    for nom, v in threads().items():
        if v["fin"]:
            continue
        try:
            c = propertyClass(p["classe"], v["d"])
        except MecaStructError:
            continue
        g = threadGeometry(nom)
        fl = _flambementVis(p, g, F, c["Re"], s)
        ok = s * F <= c["Re"] * g["As"] and (fl is None or F <= fl["Padm"])
        essais.append((nom, g["As"], c["Re"] * g["As"] / s, fl["Padm"] if fl else None, ok))
        if ok:
            retenu = (g, c, fl)
            break
    if retenu is None:
        raise MecaStructError(_ID, f"Aucune vis du tableau (jusqu'à M{max(v['d'] for v in threads().values()):g}) ne tient "
                                   f"{F:.5g} N avec s = {s:g} en classe {p['classe']} : changez de classe ou répartissez l'effort.")  # fmt: skip
    g, c, fl = retenu
    av1, at1 = strippingAreas(g, 1.0)  # aires par millimètre de longueur en prise
    fa = strippingFactors(g, c["Rm"], Rm_tar, float(p.get("sd") or 0.0))
    fv1, ft1 = ktau * c["Rm"] * av1 * fa["kvis"], ktau * Rm_tar * at1 * fa["ktar"]  # N par mm en prise
    Le_vis, Le_tar = s * F / fv1, s * F / ft1
    Frupt = c["Rm"] * g["As"]
    Le_rupt = max(Frupt / fv1, Frupt / ft1)
    Le = max(Le_vis, Le_tar, Le_rupt)
    T = K * F * g["d"] / 1e3
    sigma = F / g["As"]
    report = [
        f"Vis retenue : {g['nom']} classe {c['classe']} (As = {g['As']:.4g} mm², Re = {c['Re']:g} MPa) : "
        f"s·F = {s * F:.5g} N ≤ Re·As = {c['Re'] * g['As']:.5g} N",
        _ligneFacteurs(fa),
        f"Longueur en prise pour tenir s·F : filets de la vis {Le_vis:.3g} mm, filets du taraudage {Le_tar:.3g} mm",
        f"Longueur en prise pour que la vis casse avant ses filets (Rm·As = {Frupt:.5g} N) : {Le_rupt:.3g} mm",
        f"Longueur en prise conseillée : Le = {Le:.3g} mm ({Le / g['d']:.2g}·d)",
        f"Couple pour produire l'effort F (T = K·F·d, K = {K:g}) : {T:.4g} N·m",
    ]
    if fl:
        report.append(f"Flambement ({fl['condition']}, L' = {fl['Lp']:.4g} mm) : Pcrit/s = {fl['Padm']:.5g} N ≥ F")
    latex = [
        rf"s\,F \le R_e A_s \Rightarrow {g['nom']}\ :\ {s * F:.5g} \le {c['Re'] * g['As']:.5g}\ \mathrm{{N}}",
        rf"L_e = \max\left(\frac{{s F}}{{k_\tau R_m\,a\,C_1 C_2}},\ \frac{{R_m A_s}}{{k_\tau R_{{m,tar}}\,a_{{tar}}\,C_1 C_3}}\right) = {Le:.3g}\ \mathrm{{mm}}",
        rf"T = K\,F\,d = {K:g}\times{F:.5g}\times{g['d']:g} = {T:.4g}\ \mathrm{{N\cdot m}}",
    ]
    return {"geometrie": g, "classe": c, "sens": sens, "nom": f"{g['nom']} classe {c['classe']}", "F": F, "s": s,
            "sigma": sigma, "sigmaAdm": c["Re"] / s, "Rm": c["Rm"], "Re": c["Re"], "LeVis": Le_vis, "LeTar": Le_tar,
            "LeRupt": Le_rupt, "Le": Le, "Fvis": fv1 * Le, "Ftar": ft1 * Le, "facteurs": fa,
            "Frupt": Frupt, "T": T, "flambement": fl, "essais": essais, "report": report, "latex": latex}  # fmt: skip


# --------------------------------------------------------------------------------------------------- arrachage


def pullOut(p: dict) -> dict:
    """Arrachage d'une vis : résistance de la vis, poinçonnement de la pièce sous la tête, arrachement des filets.

    Entrées : filetage, classe, sens, FEd (N, effort de calcul), gM2 (γM2), fraisee (tête fraisée, k2 = 0,63),
    tp (mm, épaisseur sous la tête ou l'écrou), fu (MPa, pièce sous la tête), dm (mm, diamètre moyen de la tête),
    Le (mm), Rm_tar (MPa), ktau, Lf (mm), condition, E (MPa).
    Traction : Ft,Rd = k2·fub·As/γM2 et Bp,Rd = 0,6·π·dm·tp·fu/γM2 (EN 1993-1-8, tableau 3.4). Filets : aires de
    strippingAreas, résistance ktau·fub (vis) ou ktau·Rm (taraudage), divisée par γM2 (hors Eurocode).
    Compression : pas de poinçonnement sous la tête ; vis comprimée As·fyb/γM2 (hors Eurocode) et flambement.
    """
    g = threadGeometry(p["filetage"])
    c = propertyClass(p["classe"], g["d"])
    sens = _sens(p)
    FEd, gM2 = _pos(p["FEd"], "L'effort FEd"), _pos(p["gM2"], "γM2")
    Le, Rm_tar, ktau = (
        _pos(p["Le"], "La longueur en prise Le"),
        _pos(p["Rm_tar"], "Rm du taraudage"),
        _pos(p["ktau"], "Le rapport τ/Rm"),
    )
    fub, fyb = c["fub"], c["fyb"]
    k2 = 0.63 if p.get("fraisee") else 0.9
    av, at = strippingAreas(g, Le)
    fa = strippingFactors(g, fub, Rm_tar, float(p.get("sd") or 0.0))
    FvRd, FtarRd = ktau * fub * av * fa["kvis"] / gM2, ktau * Rm_tar * at * fa["ktar"] / gM2
    report = [
        f"{g['nom']} classe {c['classe']} : fub = {fub:g} MPa, fyb = {fyb:g} MPa (nominales), As = {g['As']:.4g} mm²"
    ]
    if c["classe"] not in EC3_CLASSES:
        report.append(f"Attention : la classe {c['classe']} n'est pas dans le tableau 3.1 de l'EN 1993-1-8 (4.6 à 10.9) : "
                      "fub et fyb déduites du nom de la classe, hors Eurocode")
    latex = []
    FtRd = BpRd = NcRd = None
    fl = None
    if sens == "traction":
        FtRd = k2 * fub * g["As"] / gM2
        tp, fu, dm = _pos(p["tp"], "L'épaisseur tp"), _pos(p["fu"], "fu de la pièce"), _pos(p["dm"], "Le diamètre dm")
        BpRd = 0.6 * math.pi * dm * tp * fu / gM2
        report += [
            f"Résistance de la vis en traction : Ft,Rd = k2·fub·As/γM2 = {k2:g}·{fub:g}·{g['As']:.4g}/{gM2:g} = {FtRd:.5g} N",
            f"Poinçonnement de la pièce sous la tête : Bp,Rd = 0,6·π·dm·tp·fu/γM2 = {BpRd:.5g} N",
        ]
        latex += [rf"F_{{t,Rd}} = \frac{{k_2 f_{{ub}} A_s}}{{\gamma_{{M2}}}} = \frac{{{k2:g}\times{fub:g}\times{g['As']:.4g}}}{{{gM2:g}}} = {FtRd:.5g}\ \mathrm{{N}}",
                  rf"B_{{p,Rd}} = \frac{{0{{,}}6\,\pi\,d_m\,t_p\,f_u}}{{\gamma_{{M2}}}} = \frac{{0{{,}}6\pi\times{dm:g}\times{tp:g}\times{fu:g}}}{{{gM2:g}}} = {BpRd:.5g}\ \mathrm{{N}}"]  # fmt: skip
    else:
        NcRd = fyb * g["As"] / gM2
        report.append(f"Vis comprimée (hors Eurocode) : As·fyb/γM2 = {NcRd:.5g} N ; pas de poinçonnement sous la tête")
        latex.append(rf"N_{{c,Rd}} = \frac{{A_s f_{{yb}}}}{{\gamma_{{M2}}}} = {NcRd:.5g}\ \mathrm{{N}}")
        fl = _flambementVis(p, g, FEd, fyb, gM2)
        if fl:
            report.append(f"Flambement ({fl['condition']}, L' = {fl['Lp']:.4g} mm) : Pcrit/γM2 = {fl['Padm']:.5g} N")
    report += [
        _ligneFacteurs(fa),
        f"Arrachement des filets de la vis (hors Eurocode) : kτ·fub·Avis·C1·C2/γM2 = {FvRd:.5g} N (Avis = {av:.4g} mm²)",
        f"Arrachement des filets du taraudage (hors Eurocode) : kτ·Rm·Atar·C1·C3/γM2 = {FtarRd:.5g} N (Atar = {at:.4g} mm²)",
    ]
    latex.append(
        rf"F_{{tar,Rd}} = \frac{{k_\tau\,R_{{m,tar}}\,A_{{tar}}\,C_1 C_3}}{{\gamma_{{M2}}}} = {FtarRd:.5g}\ \mathrm{{N}}"
    )
    return {"geometrie": g, "classe": c, "sens": sens, "nom": f"{g['nom']} classe {c['classe']}", "FEd": FEd, "k2": k2,
            "FtRd": FtRd, "BpRd": BpRd, "NcRd": NcRd, "FvRd": FvRd, "FtarRd": FtarRd, "Avis": av, "Atar": at, "facteurs": fa,
            "flambement": fl, "report": report, "latex": latex}  # fmt: skip


# ------------------------------------------------------------------------------------- sertissage (emmanchement)


def lameK(d: float, di: float, D: float, Ea: float, nua: float, Em: float, num: float) -> float:
    """Coefficient de souplesse K (1/MPa) des tubes épais de Lamé : δ = p·K·d (même formule que shrink_fit)."""
    ka, km = di / d, d / D
    return (1 / Ea) * ((1 + ka**2) / (1 - ka**2) - nua) + (1 / Em) * ((1 + km**2) / (1 - km**2) + num)


def pressFit(p: dict) -> dict:
    """Assemblage serré (emmanché à la presse ou serti) sous un effort axial F de traction ou de compression.

    Entrées : d, di, D, L (mm) ; Ea, nua, Rea, Em, num, Rem (MPa, 1, MPa) ; qm, arbre, qa (ajustement H/arbre) ;
    lissage (µm) ; p0 (MPa, pression de contact imposée, 0 = calculée par Lamé) ; mua (adhérence, retenue), mue
    (frottement à l'emmanchement) ; F (N), s, sens ; Lf (mm), condition (flambement de l'arbre poussé).
    Sortie : serrages, pressions mini et maxi, effort de retenue, effort d'emmanchement, contraintes, serrage et
    ajustement nécessaires pour s·F (effort voulu), flambement, report, latex.
    """
    d, D, L = _pos(p["d"], "d"), _pos(p["D"], "D"), _pos(p["L"], "L")
    di = float(p.get("di") or 0.0)
    if not 0 <= di < d < D:
        raise MecaStructError(_ID, f"Il faut 0 ≤ di < d < D (di = {di:g}, d = {d:g}, D = {D:g} mm).")
    sens = _sens(p)
    F, s = _pos(p["F"], "L'effort F"), _pos(p["s"], "Le coefficient de sécurité")
    mua, mue = (
        _pos(p["mua"], "Le coefficient d'adhérence"),
        _pos(p["mue"], "Le coefficient de frottement à l'emmanchement"),
    )
    Ea, Em = _pos(p["Ea"], "E arbre"), _pos(p["Em"], "E moyeu")
    nua, num, Rea, Rem = float(p["nua"]), float(p["num"]), float(p["Rea"]), float(p["Rem"])
    lissage, p0 = float(p.get("lissage") or 0.0), float(p.get("p0") or 0.0)
    qa, qm, arbre = int(p["qa"]), int(p["qm"]), p["arbre"]
    K = lameK(d, di, D, Ea, nua, Em, num)
    ka, km = di / d, d / D
    if p0 > 0:
        ft, pMin, pMax = None, p0, p0
    else:
        ft = fits.fit(d, "H", qm, arbre, qa)
        pMin = max(ft["serrageMin"] - lissage, 0.0) / (K * d * 1e3)
        pMax = max(ft["serrageMax"], 0.0) / (
            K * d * 1e3
        )  # sans retrancher le lissage : pression maxi majorée (frettage)
    surface = math.pi * d * L
    Fret, Femm = mua * pMin * surface, mue * pMax * surface
    couple = Fret * d / 2 / 1e3
    sigmaArbre = 2 * pMax / (1 - ka**2)
    sigmaMoyeu = pMax * math.sqrt(3 + km**4) / (1 - km**2)
    A = math.pi / 4 * (d**2 - di**2)
    sigmaAxial = F / A
    # effort voulu : pression, serrage et ajustement qui tiennent s·F
    pNec = s * F / (mua * surface)
    serrageNec = pNec * K * d * 1e3 + lissage  # µm, serrage mini à garantir (lissage compris)
    ES = fits.holeDeviations(d, "H", qm)["ES"]
    arbreNec = None
    for lettre in LETTRES_SERRAGE:
        try:
            if fits.shaftDeviations(d, lettre, qa)["ei"] >= ES + serrageNec:
                arbreNec = lettre
                break
        except MecaStructError:
            continue
    LNec = s * F / (mua * pMin * math.pi * d) if pMin > 0 else math.inf
    Pc = max(Femm, F if sens == "compression" else 0.0)
    Lf = float(p.get("Lf") or 0.0)
    fl = (_flambement(Pc, A, math.pi / 64 * (d**4 - di**4), Lf, p.get("condition", "articule-articule"), Rea, Ea, s)
          if Lf > 0 and Rea > 0 else None)  # fmt: skip
    nomAj = f"pression imposée p = {p0:g} MPa" if ft is None else f"H{qm}/{arbre}{qa}"
    report = [
        f"Contact Ø{d:g} × {L:g} mm, {nomAj}"
        + ("" if ft is None else f" : serrage {ft['serrageMin']:g} à {ft['serrageMax']:g} µm, lissage {lissage:g} µm"),
        f"Coefficient de Lamé : K = {K:.5g} 1/MPa ; p = δ/(K·d) : p mini = {pMin:.4g} MPa, p maxi = {pMax:.4g} MPa",
        f"Effort de retenue axiale (serrage mini) : F = μa·p·π·d·L = {mua:g}·{pMin:.4g}·π·{d:g}·{L:g} = {Fret:.5g} N "
        f"(couple transmissible seul {couple:.4g} N·m)",
        f"Effort d'emmanchement (serrage maxi) : Fe = μe·p·π·d·L = {Femm:.5g} N",
        f"Contrainte équivalente : arbre 2p/(1 − (di/d)²) = {sigmaArbre:.4g} MPa, moyeu (Von Mises) = {sigmaMoyeu:.4g} MPa",
        f"Arbre en {sens} sous F : σ = F/A = {sigmaAxial:.4g} MPa ; à l'emmanchement σ = Fe/A = {Femm / A:.4g} MPa",
        f"Effort voulu s·F = {s * F:.5g} N : p ≥ {pNec:.4g} MPa, serrage mini ≥ {serrageNec:.4g} µm (lissage compris)"
        + (f", ajustement H{qm}/{arbreNec}{qa}" if arbreNec else f", aucun arbre de qualité {qa} ne suffit")
        + (f" ; ou longueur L ≥ {LNec:.4g} mm avec l'ajustement saisi" if math.isfinite(LNec) else ""),
    ]
    if fl:
        report.append(
            f"Flambement de l'arbre poussé ({fl['condition']}, L' = {fl['Lp']:.4g} mm) sous {Pc:.5g} N : "
            f"Pcrit = {fl['Pcrit']:.5g} N, admissible {fl['Padm']:.5g} N"
        )
    latex = [
        rf"K = \frac{{1}}{{E_a}}\left(\frac{{1+q_a^2}}{{1-q_a^2}} - \nu_a\right) + \frac{{1}}{{E_m}}\left(\frac{{1+q_m^2}}{{1-q_m^2}} + \nu_m\right) = {K:.5g}\ \mathrm{{MPa^{{-1}}}}",
        rf"p_{{min}} = \frac{{\delta_{{min}} - \text{{lissage}}}}{{K\,d}} = {pMin:.4g}\ \mathrm{{MPa}},\ p_{{max}} = \frac{{\delta_{{max}}}}{{K\,d}} = {pMax:.4g}\ \mathrm{{MPa}}",
        rf"F_{{ret}} = \mu_a\,p_{{min}}\,\pi\,d\,L = {Fret:.5g}\ \mathrm{{N}},\ F_e = \mu_e\,p_{{max}}\,\pi\,d\,L = {Femm:.5g}\ \mathrm{{N}}",
        rf"\delta_{{nec}} = \frac{{s F}}{{\mu_a \pi d L}}\,K\,d + \text{{lissage}} = {serrageNec:.4g}\ \mu m",
    ]
    return {"sens": sens, "K": K, "fit": ft, "pMin": pMin, "pMax": pMax, "Fret": Fret, "Femm": Femm, "couple": couple,
            "sigmaArbre": sigmaArbre, "sigmaMoyeu": sigmaMoyeu, "sigmaAxial": sigmaAxial, "sigmaEmm": Femm / A, "A": A,
            "Rea": Rea, "Rem": Rem, "pNec": pNec, "serrageNec": serrageNec, "arbreNec": arbreNec, "LNec": LNec,
            "flambement": fl, "Pc": Pc, "F": F, "s": s, "nomAjustement": nomAj, "report": report, "latex": latex}  # fmt: skip
