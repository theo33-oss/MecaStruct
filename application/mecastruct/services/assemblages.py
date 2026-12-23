"""Page « Filetage et sertissage » : vis et taraudage, effort voulu, arrachage, emmanchement serré (traction ou compression).

Chaque compute* renvoie, comme services/machine.py : result (sortie de core/axial_joints + rapport), tables
(« Synthèse »), status (ligne d'état, lue aussi pour les cartes de valeurs clés) et ok (verdict : tous les modes de
ruine de services/criteres.py admissibles).
"""

import pandas as pd

from mecastruct.core import axial_joints as aj
from mecastruct.core.data_manager import DataManager
from mecastruct.core.nombres import texte_fr
from mecastruct.services import criteres

_CONDITION = "articule-articule"


def _verdict(ok: bool) -> str:
    return "assemblage vérifié" if ok else "assemblage non vérifié"


def _synthese(rows: list[tuple]) -> pd.DataFrame:
    return pd.DataFrame([{"Grandeur": n, "Valeur": v if isinstance(v, str) else f"{v:.5g}"} for n, v in rows])


def _mpa(dm: DataManager, nom: str, cle: str) -> float:
    return float(dm.getMaterial(nom)[cle]) / 1e6


def _fin(ident: str, s: dict, r: dict, rows: list[tuple], head: str, extra: dict | None = None) -> dict:
    """Assemble la sortie et fixe le verdict sur les modes de ruine (un seul mode non admissible : non vérifié)."""
    res = {"result": {**r, "rapport": [r["report"][0]]}, "tables": {"Synthèse": _synthese(rows), **(extra or {})}}
    crit = criteres.criteres(ident, s, res)
    if not crit:  # criteres() rend [] sur une erreur : ne jamais conclure « vérifié » sans aucun mode de ruine
        raise RuntimeError(f"Modes de ruine introuvables pour le calcul « {ident} ».")
    ok = all(c["ok"] for c in crit)
    head = f"{head} ; {_verdict(ok)}"
    res["result"]["rapport"] = [head, *r["report"]]
    return {**res, "status": head, "ok": ok}


# --------------------------------------------------------------------------------------------------- filetage


def defaultScrewInput() -> dict:
    """Vis M10 classe 8.8 dans un taraudage en S235, 10 kN de traction, s = 1,5, appui de tête ISO 4014 (dw 14,6, trou 11)."""
    return {"filetage": "M10", "classe": "8.8", "sens": "traction", "F": 10000.0, "s": 1.5, "Le": 10.0,
            "matTar": "S235", "ktau": 0.6, "sd": 0.0, "muG": 0.12, "muK": 0.12, "dw": 14.6, "dh": 11.0, "nu": 0.9,
            "Lf": 0.0, "condition": _CONDITION}  # fmt: skip


def computeScrew(s: dict, dm: DataManager) -> dict:
    """Vis et taraudage sous l'effort F (saisie : filetage, classe, sens, F N, s, Le mm, matTar, ktau, muG, muK, dw, dh mm, nu, Lf mm, condition)."""
    r = aj.screwJoint({**s, "Rm_tar": _mpa(dm, s["matTar"], "Rm")})
    g = r["geometrie"]
    rows = [
        ("Section résistante As (mm²)", g["As"]),
        ("Contrainte dans la vis σ = F/As (MPa)", r["sigma"]),
        ("Effort d'arrachement des filets de la vis (kN)", r["Fvis"] / 1e3),
        ("Effort d'arrachement des filets du taraudage (kN)", r["Ftar"] / 1e3),
        ("Facteurs VDI 2230 C1 / C2 / C3", texte_fr("{C1:.3g} / {C2:.3g} / {C3:.3g}".format(**r["facteurs"]))),
        ("Rupture de la vis Rm·As (kN)", r["Frupt"] / 1e3),
        ("Longueur en prise pour que la vis casse avant ses filets (mm)", r["LeRupt"]),
        ("Précharge admissible FM,zul, VDI 2230 (kN)", r["FMzul"] / 1e3),
        ("Couple de serrage pour FM,zul (N·m)", r["MAzul"]),
        ("Couple pour produire l'effort F (N·m)", r["MAF"]),
    ]
    if r["flambement"]:
        rows.append(("Charge critique de flambement de la vis (kN)", r["flambement"]["Pcrit"] / 1e3))
    head = (f"{r['nom']}, {r['sens']} F = {r['F'] / 1e3:.4g} kN ; σ = {r['sigma']:.4g} MPa, "
            f"F filets = {min(r['Fvis'], r['Ftar']) / 1e3:.4g} kN, FM,zul = {r['FMzul'] / 1e3:.4g} kN, "
            f"MA = {r['MAzul']:.3g} N·m")  # fmt: skip
    return _fin("fil", s, r, rows, head)


# ----------------------------------------------------------------------------------------------- effort voulu


def defaultTargetInput() -> dict:
    """20 kN à tenir en traction avec s = 1,5, vis de classe 8.8 dans un taraudage en aluminium 6082-T6, K = 0,2."""
    return {"sens": "traction", "F": 20000.0, "s": 1.5, "classe": "8.8", "matTar": "Aluminium 6082-T6", "ktau": 0.6,
            "sd": 0.0, "K": 0.2, "Lf": 0.0, "condition": _CONDITION}  # fmt: skip


def computeTarget(s: dict, dm: DataManager) -> dict:
    """Effort voulu : vis ISO à pas gros, longueur en prise et couple pour tenir F (saisie : sens, F N, s, classe, matTar, ktau, K, Lf mm, condition)."""
    r = aj.targetForce({**s, "Rm_tar": _mpa(dm, s["matTar"], "Rm")})
    g = r["geometrie"]
    rows = [
        ("Vis retenue", r["nom"]),
        ("Section résistante As (mm²)", g["As"]),
        ("Contrainte dans la vis σ = F/As (MPa)", r["sigma"]),
        ("Longueur en prise pour s·F, filets de la vis (mm)", r["LeVis"]),
        ("Longueur en prise pour s·F, filets du taraudage (mm)", r["LeTar"]),
        ("Longueur en prise pour que la vis casse avant ses filets (mm)", r["LeRupt"]),
        ("Longueur en prise conseillée (mm)", r["Le"]),
        ("Couple pour produire l'effort F, T = K·F·d (N·m)", r["T"]),
    ]
    essais = pd.DataFrame([{"Vis": n, "As (mm²)": round(a, 2), "Re·As/s (kN)": round(e / 1e3, 3),
                            "Pcrit/s (kN)": "" if fl is None else round(fl / 1e3, 3), "Retenue": "oui" if ok else "non"}
                           for n, a, e, fl, ok in r["essais"]])  # fmt: skip
    head = f"{r['nom']}, {r['sens']} F = {r['F'] / 1e3:.4g} kN ; Le = {r['Le']:.3g} mm, T = {r['T']:.3g} N·m"
    return _fin("eff", s, r, rows, head, {"Vis essayées": essais})


# --------------------------------------------------------------------------------------------------- arrachage


def defaultPullOutInput() -> dict:
    """Vis M10 classe 8.8 tirée à 20 kN (effort de calcul) : tôle S235 de 5 mm sous une tête hexagonale (dm = 16,9 mm)."""
    return {"filetage": "M10", "classe": "8.8", "sens": "traction", "FEd": 20000.0, "gM2": 1.25, "fraisee": False,
            "tp": 5.0, "matPiece": "S235", "dm": 16.9, "Le": 12.0, "matTar": "S235", "ktau": 0.6, "sd": 0.0, "Lf": 0.0,
            "condition": _CONDITION}  # fmt: skip


def computePullOut(s: dict, dm: DataManager) -> dict:
    """Arrachage (saisie : filetage, classe, sens, FEd N, gM2, fraisee, tp mm, matPiece, dm mm, Le mm, matTar, ktau, Lf mm, condition)."""
    r = aj.pullOut({**s, "fu": _mpa(dm, s["matPiece"], "Rm"), "Rm_tar": _mpa(dm, s["matTar"], "Rm")})
    rows = [(n, v / 1e3) for n, v in (("Résistance de la vis en traction Ft,Rd (kN)", r["FtRd"]),
                                      ("Poinçonnement sous la tête Bp,Rd (kN)", r["BpRd"]),
                                      ("Vis comprimée As·fyb/γM2 (kN)", r["NcRd"]),
                                      ("Arrachement des filets de la vis (kN)", r["FvRd"]),
                                      ("Arrachement des filets du taraudage (kN)", r["FtarRd"])) if v is not None]  # fmt: skip
    if r["flambement"]:
        rows.append(("Flambement, charge admissible Pcrit/γM2 (kN)", r["flambement"]["Padm"] / 1e3))
    plus_faible = min(v for _, v in rows)
    head = f"{r['nom']}, {r['sens']} FEd = {r['FEd'] / 1e3:.4g} kN ; résistance mini = {plus_faible:.4g} kN"
    return _fin("arr", s, r, rows, head)


# ------------------------------------------------------------------------------------------------- sertissage


def defaultPressInput() -> dict:
    """Arbre plein Ø30 en S355 emmanché H7/s6 sur 40 mm dans un moyeu Ø60 en S355, 5 kN de traction à retenir, s = 1,5."""
    return {"sens": "traction", "F": 5000.0, "s": 1.5, "d": 30.0, "di": 0.0, "D": 60.0, "L": 40.0,
            "matArbre": "S355", "matMoyeu": "S355", "qm": 7, "arbre": "s", "qa": 6, "lissage": 5.0, "p0": 0.0,
            "mua": 0.1, "mue": 0.1, "Lf": 0.0, "condition": _CONDITION}  # fmt: skip


def computePress(s: dict, dm: DataManager) -> dict:
    """Sertissage, emmanchement serré (saisie : sens, F N, s, d, di, D, L mm, matArbre, matMoyeu, qm, arbre, qa, lissage µm, p0 MPa, mua, mue, Lf mm, condition)."""
    ma, mm = dm.getMaterial(s["matArbre"]), dm.getMaterial(s["matMoyeu"])
    r = aj.pressFit({**s, "Ea": ma["E"] / 1e6, "nua": ma["nu"], "Rea": ma["Re"] / 1e6, "Em": mm["E"] / 1e6,
                     "num": mm["nu"], "Rem": mm["Re"] / 1e6})  # fmt: skip
    ft = r["fit"]
    rows = [
        ("Ajustement ou pression", r["nomAjustement"]),
        ("Serrage mini / maxi (µm)", "—" if ft is None else texte_fr(f"{ft['serrageMin']:g} / {ft['serrageMax']:g}")),
        ("Pression de contact mini / maxi (MPa)", texte_fr(f"{r['pMin']:.4g} / {r['pMax']:.4g}")),
        ("Effort de retenue axiale au serrage mini (kN)", r["Fret"] / 1e3),
        ("Effort d'emmanchement au serrage maxi (kN)", r["Femm"] / 1e3),
        ("Couple transmissible seul au serrage mini (N·m)", r["couple"]),
        ("σ équivalente arbre / moyeu (MPa)", texte_fr(f"{r['sigmaArbre']:.4g} / {r['sigmaMoyeu']:.4g}")),
        ("Serrage mini nécessaire pour s·F, lissage compris (µm)", r["serrageNec"]),
        (
            "Ajustement conseillé pour s·F",
            f"H{s['qm']}/{r['arbreNec']}{s['qa']}" if r["arbreNec"] else "aucun dans la qualité choisie",
        ),
    ]
    head = (f"Emmanchement {r['nomAjustement']}, {r['sens']} F = {r['F'] / 1e3:.4g} kN ; "
            f"F retenue = {r['Fret'] / 1e3:.4g} kN, F emmanchement = {r['Femm'] / 1e3:.4g} kN, p = {r['pMin']:.3g} à {r['pMax']:.3g} MPa")  # fmt: skip
    return _fin("ser", s, r, rows, head)
