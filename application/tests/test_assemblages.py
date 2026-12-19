"""Page « Filetage et sertissage » : valeurs refaites à la main (M10, H7/s6 Ø30), traction et compression."""

import json
import math

import pytest

from mecastruct.core import axial_joints as aj
from mecastruct.core import fits
from mecastruct.core.errors import MecaStructError
from mecastruct.pont import noyau

FORMULAIRES = noyau.tous_formulaires()
# M10 pas gros, table ISO 724 : d2 = 9,026 ; D1 = 8,376 ; d3 = 8,16 mm
D, P, D2, D1, D3 = 10.0, 1.5, 9.026, 8.376, 8.16
AS = math.pi / 4 * ((D2 + D3) / 2) ** 2


def appel(ident, **modif):
    r = json.loads(noyau.appeler(ident, json.dumps({**FORMULAIRES[ident]["defaut"], **modif})))
    assert r["ok"], r.get("erreur")
    return r["sortie"]


def vis(**modif):
    p = {
        "filetage": "M10",
        "classe": "8.8",
        "sens": "traction",
        "F": 10000.0,
        "s": 1.5,
        "Le": 10.0,
        "Rm_tar": 340.0,
        "ktau": 0.6,
        "muG": 0.12,
        "muK": 0.12,
        "dw": 14.6,
        "dh": 11.0,
        "nu": 0.9,
        "Lf": 0.0,
        "condition": "articule-articule",
    }
    return aj.screwJoint({**p, **modif})


def test_geometrie_et_section_resistante_du_m10():
    g = aj.threadGeometry("M10")
    assert (g["d"], g["P"], g["d2"], g["D1"], g["d3"]) == (D, P, D2, D1, D3)
    assert g["As"] == pytest.approx(AS, rel=1e-12)
    assert g["As"] == pytest.approx(58.0, rel=2e-3)  # As de l'ISO 898-1 pour M10 : 58,0 mm²
    with pytest.raises(MecaStructError):
        aj.threadGeometry("M11")


def test_classes_iso_898_1():
    assert aj.propertyClass("8.8", 10)["Re"] == 640 and aj.propertyClass("8.8", 20)["Re"] == 660
    c = aj.propertyClass("10.9", 12)
    assert (c["Rm"], c["Re"], c["fub"], c["fyb"]) == (1040, 940, 1000, 900)
    with pytest.raises(MecaStructError):
        aj.propertyClass("9.8", 20)  # 9.8 : jusqu'à M16 seulement


def test_filetage_a_la_main():
    r = vis()
    assert r["sigma"] == pytest.approx(10000 / AS, rel=1e-12)
    av = math.pi * D1 * 10 * (0.5 + math.tan(math.radians(30)) * (D2 - D1) / P)
    at = math.pi * D * 10 * (0.5 + math.tan(math.radians(30)) * (D - D2) / P)
    assert r["Avis"] == pytest.approx(av, rel=1e-9) and r["Atar"] == pytest.approx(at, rel=1e-9)
    # diamètres de base du profil ISO : 0,75·π·D1·Le et 0,875·π·d·Le
    assert r["Avis"] == pytest.approx(0.75 * math.pi * D1 * 10, rel=2e-3)
    assert r["Atar"] == pytest.approx(0.875 * math.pi * D * 10, rel=2e-3)
    # VDI 2230 : Rs = 340·at/(800·av) = 0,59 < 1 → C2 = 0,897 (vis), C3 = polynôme plafonné à 1, C1 = 1 (pièce massive)
    assert r["facteurs"]["Rs"] == pytest.approx(340 * at / (800 * av)) and r["facteurs"]["C1"] == 1.0
    assert r["Fvis"] == pytest.approx(0.6 * 800 * av * 0.897) and r["Ftar"] == pytest.approx(0.6 * 340 * at)
    assert r["LeRupt"] == pytest.approx(800 * AS / (0.6 * 340 * at / 10))  # le taraudage S235 gouverne
    # VDI 2230 : FM,zul = As·ν·Re/√(1 + 3[3/2·(d2/ds)(P/(π·d2) + 1,155·μG)]²) ≈ 29,6 kN ; MA ≈ 48,4 N·m
    k = 1.5 * D2 / ((D2 + D3) / 2) * (P / (math.pi * D2) + 1.155 * 0.12)
    FM = AS * 0.9 * 640 / math.sqrt(1 + 3 * k**2)
    assert r["FMzul"] == pytest.approx(FM, rel=1e-12) and FM == pytest.approx(29609, rel=1e-3)
    assert r["MAzul"] == pytest.approx(FM * (0.16 * P + 0.58 * 0.12 * D2 + 0.12 * (14.6 + 11) / 4) / 1e3, rel=1e-12)
    assert r["flambement"] is None


def test_filetage_en_compression_flambement_d_euler():
    r = vis(sens="compression", Lf=300.0)
    I = math.pi * D3**4 / 64
    Pcr = math.pi**2 * 210000 * I / 300**2  # λ = 300/(d3/4) = 147 > λlim : Euler
    assert r["flambement"]["Pcrit"] == pytest.approx(Pcr, rel=1e-9)
    assert r["flambement"]["Padm"] == pytest.approx(Pcr / 1.5, rel=1e-9)
    s = appel("fil", sens="compression", Lf=300.0)
    assert s["ok"] is False and "NON vérifié" in s["status"]  # 10 kN > Pcr/s = 3,3 kN
    assert any(c["mode"] == "Vis comprimée : flambement" and not c["ok"] for c in s["criteres"])
    assert not any(
        "flambement" in c["mode"] for c in appel("fil", Lf=300.0)["criteres"]
    )  # traction : pas de flambement


def test_effort_voulu_choisit_la_plus_petite_vis():
    r = aj.targetForce(
        {"sens": "traction", "F": 20000.0, "s": 1.5, "classe": "8.8", "Rm_tar": 310.0, "ktau": 0.6, "K": 0.2}
    )
    assert r["geometrie"]["nom"] == "M10"  # M8 : Re·As = 640·36,6 = 23,4 kN < s·F = 30 kN
    at1 = math.pi * D * (0.5 + math.tan(math.radians(30)) * (D - D2) / P)
    assert r["LeTar"] == pytest.approx(30000 / (0.6 * 310 * at1))
    assert r["LeRupt"] == pytest.approx(800 * AS / (0.6 * 310 * at1))
    assert r["Le"] == pytest.approx(max(r["LeVis"], r["LeTar"], r["LeRupt"])) and r["Le"] == pytest.approx(
        9.075, rel=1e-3
    )
    assert r["T"] == pytest.approx(0.2 * 20000 * 10 / 1e3)
    with pytest.raises(MecaStructError):
        aj.targetForce(
            {"sens": "traction", "F": 1e9, "s": 1.5, "classe": "8.8", "Rm_tar": 310.0, "ktau": 0.6, "K": 0.2}
        )
    s = appel("eff")
    assert s["ok"] is True and all(c["ok"] for c in s["criteres"])


def test_effort_voulu_en_compression_tient_le_flambement():
    r = aj.targetForce(
        {
            "sens": "compression",
            "F": 5000.0,
            "s": 2.0,
            "classe": "8.8",
            "Rm_tar": 340.0,
            "ktau": 0.6,
            "K": 0.2,
            "Lf": 400.0,
            "condition": "articule-articule",
        }
    )
    assert r["flambement"]["Padm"] >= 5000
    plus_petite = [n for n, *_ in r["essais"]][:-1]
    assert plus_petite and all(not ok for *_, ok in r["essais"][:-1])


def test_arrachage_eurocode_3_a_la_main():
    s = appel("arr")
    r = aj.pullOut({**FORMULAIRES["arr"]["defaut"], "fu": 340.0, "Rm_tar": 340.0})
    assert r["FtRd"] == pytest.approx(0.9 * 800 * AS / 1.25)
    assert r["BpRd"] == pytest.approx(0.6 * math.pi * 16.9 * 5 * 340 / 1.25)
    assert aj.pullOut({**FORMULAIRES["arr"]["defaut"], "fu": 340.0, "Rm_tar": 340.0, "fraisee": True})[
        "FtRd"
    ] == pytest.approx(0.63 * 800 * AS / 1.25)
    assert {c["mode"] for c in s["criteres"]} >= {
        "Vis : traction FEd / Ft,Rd",
        "Poinçonnement sous la tête : FEd / Bp,Rd",
    }
    c = appel("arr", sens="compression")["criteres"]
    assert not any("Poinçonnement" in x["mode"] for x in c) and any(x["mode"].startswith("Vis comprimée") for x in c)


def test_sertissage_h7_s6_a_la_main():
    ft = fits.fit(30, "H", 7, "s", 6)
    assert (ft["serrageMin"], ft["serrageMax"]) == (14, 48)  # ISO 286 : H7 (0/+21), s6 (+35/+48)
    K = (1 - 0.3) / 210000 + ((1 + 0.25) / (1 - 0.25) + 0.3) / 210000
    pmin, pmax = (14 - 5) / 1e3 / (K * 30), 48 / 1e3 / (K * 30)
    s = appel("ser")
    r = aj.pressFit(
        {**FORMULAIRES["ser"]["defaut"], "Ea": 210000, "nua": 0.3, "Rea": 355, "Em": 210000, "num": 0.3, "Rem": 355}
    )
    assert r["K"] == pytest.approx(K, rel=1e-12)
    assert r["pMin"] == pytest.approx(pmin) and r["pMax"] == pytest.approx(pmax)
    assert r["Fret"] == pytest.approx(0.1 * pmin * math.pi * 30 * 40) and r["Fret"] == pytest.approx(8906.4, rel=1e-4)
    assert r["Femm"] == pytest.approx(0.1 * pmax * math.pi * 30 * 40)
    assert r["sigmaMoyeu"] == pytest.approx(pmax * math.sqrt(3 + 0.5**4) / (1 - 0.25))
    assert s["ok"] is True  # 8,9 kN ≥ s·F = 7,5 kN


def test_sertissage_effort_voulu_et_compression():
    base = {**FORMULAIRES["ser"]["defaut"], "Ea": 210000, "nua": 0.3, "Rea": 355, "Em": 210000, "num": 0.3, "Rem": 355}
    r = aj.pressFit({**base, "F": 20000.0})
    assert r["Fret"] < 1.5 * 20000
    lettre = r["arbreNec"]
    ES = fits.holeDeviations(30, "H", 7)["ES"]
    assert fits.shaftDeviations(30, lettre, 6)["ei"] >= ES + r["serrageNec"]
    avant = aj.LETTRES_SERRAGE[aj.LETTRES_SERRAGE.index(lettre) - 1]
    assert fits.shaftDeviations(30, avant, 6)["ei"] < ES + r["serrageNec"]
    assert r["serrageNec"] == pytest.approx(1.5 * 20000 / (0.1 * math.pi * 30 * 40) * r["K"] * 30 * 1e3 + 5)
    assert not appel("ser", F=20000.0)["ok"]
    c = aj.pressFit({**base, "sens": "compression", "F": 60000.0, "Lf": 200.0})
    assert c["Pc"] == 60000.0  # l'effort poussé dépasse l'effort d'emmanchement
    p = aj.pressFit({**base, "p0": 40.0})
    assert p["fit"] is None and p["Fret"] == pytest.approx(0.1 * 40 * math.pi * 30 * 40)


@pytest.mark.parametrize("ident", ["fil", "eff", "arr", "ser"])
def test_chaque_onglet_en_traction_et_en_compression(ident):
    for sens in ("traction", "compression"):
        s = appel(ident, sens=sens)
        assert s["criteres"] and s["valeurs"] and isinstance(s["ok"], bool)
        assert s["ok"] == all(c["ok"] for c in s["criteres"])
        assert sens in s["status"]


def test_conditions_aux_limites_identiques_a_la_page_flambage():
    from mecastruct.core import buckling

    assert [(c["Condition"], c["Libelle"], c["CoefficientTexte"]) for c in buckling.listConditions()] == list(
        aj.CONDITIONS
    )


def test_le_module_se_charge_sans_scipy():
    """Le site charge ce pont au démarrage, avant scipy : aucun import de scipy au chargement du module."""
    import subprocess
    import sys

    code = (
        "import sys; sys.modules['scipy'] = None; import mecastruct.pont.assemblages; "
        "import mecastruct.core.axial_joints as a; "
        "a.screwJoint({'filetage': 'M10', 'classe': '8.8', 'F': 1e4, 's': 1.5, "
        "'Le': 10, 'Rm_tar': 340, 'ktau': 0.6, 'muG': 0.12, 'muK': 0.12, 'dw': 14.6, 'dh': 11, 'nu': 0.9})"
    )
    r = subprocess.run(
        [sys.executable, "-c", code],
        capture_output=True,
        text=True,
        cwd=str(__import__("pathlib").Path(__file__).parents[1]),
    )
    assert r.returncode == 0, r.stderr


# ------------------------------------------------------------------------- recoupements avec des sources publiées


def test_table_des_filets_conforme_aux_formules_iso_724():
    """d2 = d − 0,649519·P, D1 = d − 1,082532·P, d3 = d − 1,226869·P (ISO 724, profil de base ISO 68-1), au µm près."""
    for g in aj.threads().values():
        d, P = g["d"], g["P"]
        assert g["d2"] == pytest.approx(d - 0.649519 * P, abs=1.1e-3)
        assert g["D1"] == pytest.approx(d - 1.082532 * P, abs=1.1e-3)
        assert g["d3"] == pytest.approx(d - 1.226869 * P, abs=1.1e-3)


@pytest.mark.parametrize("nom, As", [("M6", 20.1), ("M8", 36.6), ("M10", 58.0), ("M12", 84.3), ("M16", 157),
                                     ("M20", 245), ("M24", 353), ("M30", 561), ("M36", 817)])  # fmt: skip
def test_sections_resistantes_publiees(nom, As):
    """As de l'ISO 898-1 (tableau des sections résistantes), reprises par Shigley (tableau 8-1) et l'EN 1993-1-8."""
    assert aj.threadGeometry(nom)["As"] == pytest.approx(As, rel=4e-3)


def test_classes_iso_898_1_completes():
    """ISO 898-1 (2013), tableau 3, recoupé avec TR Fastenings (ISO 898-1) : Rm et ReL / Rp0,2 / Rpf minimaux."""
    attendu = {"4.6": (400, 240), "4.8": (420, 340), "5.6": (500, 300), "5.8": (520, 420), "6.8": (600, 480),
               "8.8": (800, 640), "10.9": (1040, 940), "12.9": (1220, 1100)}  # fmt: skip
    for classe, (Rm, Re) in attendu.items():
        c = aj.propertyClass(classe, 10)
        assert (c["Rm"], c["Re"]) == (Rm, Re)
    assert (aj.propertyClass("8.8", 20)["Rm"], aj.propertyClass("8.8", 20)["Re"]) == (830, 660)
    # EN 1993-1-8, tableau 3.1 : fyb / fub nominales
    nominales = {"4.6": (240, 400), "4.8": (320, 400), "5.6": (300, 500), "5.8": (400, 500), "6.8": (480, 600),
                 "8.8": (640, 800), "10.9": (900, 1000)}  # fmt: skip
    for classe, (fyb, fub) in nominales.items():
        c = aj.propertyClass(classe, 12)
        assert (c["fyb"], c["fub"]) == (fyb, fub)


def test_precharge_et_couple_comme_les_tableaux_publies():
    """M10 8.8, ν = 0,9 : 29,6 kN et 48 N·m à μ = 0,12 (tableau Pfeiffer Vacuum, « Connections ») ; 42,5 N·m à μ = 0,10
    (documentation Beckhoff, d'après la VDI 2230 de 2003). Appui ISO 4014 : dw = 14,6, dh = 11 mm."""
    r = vis()
    assert r["FMzul"] / 1e3 == pytest.approx(29.6, abs=0.05) and r["MAzul"] == pytest.approx(48, abs=0.5)
    r = vis(muG=0.10, muK=0.10)
    assert r["MAzul"] == pytest.approx(42.5, abs=0.5)


def test_facteurs_vdi_2230_a_la_main():
    g = aj.threadGeometry("M10")
    av, at = aj.strippingAreas(g, 1.0)
    # écrou s/d = 1,6 : C1 = 3,8·1,6 − 1,6² − 2,61 = 0,91 ; s/d ≥ 1,9 : C1 = 1 ; s/d < 1,4 : refusé
    assert aj.strippingFactors(g, 800, 800, 1.6)["C1"] == pytest.approx(0.91)
    assert aj.strippingFactors(g, 800, 800, 2.0)["C1"] == 1.0
    with pytest.raises(MecaStructError):
        aj.strippingFactors(g, 800, 800, 1.2)
    # taraudage plus faible, Rs = 0,8 : C3 = 0,728 + 1,769·0,8 − 2,896·0,64 + 1,296·0,512 = 0,95331
    Rm_tar = 0.8 * 800 * av / at
    f = aj.strippingFactors(g, 800, Rm_tar)
    assert f["Rs"] == pytest.approx(0.8) and f["C3"] == pytest.approx(0.95331, abs=1e-5) and f["C2"] == 0.897
    # vis plus faible, Rs = 1,2 : C2 = 5,594 − 13,682·1,2 + 14,107·1,44 − 6,057·1,728 + 0,9353·2,0736 = 0,96262
    f = aj.strippingFactors(g, 800, 1.2 * 800 * av / at)
    assert f["C2"] == pytest.approx(0.96262, abs=1e-5) and f["C3"] == 0.897
    # les deux polynômes valent 0,897 à Rs = 1 ; aucun facteur ne dépasse 1 (Rs = 0,4 ou 2,2 : plafonné)
    assert aj.strippingFactors(g, 800, 800 * av / at)["C2"] == pytest.approx(0.897, abs=1e-3)
    assert aj.strippingFactors(g, 800, 0.2 * 800 * av / at)["C3"] == 1.0
    assert aj.strippingFactors(g, 800, 3 * 800 * av / at)["C2"] == 1.0
    # l'écrou mince réduit l'arrachement du taraudage
    assert vis(sd=1.6)["Ftar"] == pytest.approx(0.91 * vis()["Ftar"])


def test_arrachage_signale_une_classe_hors_eurocode():
    r = aj.pullOut({**FORMULAIRES["arr"]["defaut"], "classe": "12.9", "fu": 340.0, "Rm_tar": 340.0})
    assert any("tableau 3.1" in ligne for ligne in r["report"])
    assert not any("tableau 3.1" in ligne for ligne in aj.pullOut({**FORMULAIRES["arr"]["defaut"], "fu": 340.0, "Rm_tar": 340.0})["report"])


@pytest.mark.parametrize("ident", ["fil", "eff", "arr", "ser"])
def test_schema_de_chaque_onglet(ident):
    assert FORMULAIRES[ident]["apercu"] is True
    for sens in ("traction", "compression"):
        for extra in ({}, {"Lf": 250.0}):
            r = json.loads(noyau.appeler(ident + ".apercu", json.dumps({**FORMULAIRES[ident]["defaut"], "sens": sens, **extra})))
            assert r["ok"], r.get("erreur")
            assert r["sortie"]["data"] and r["sortie"]["layout"]["title"]["text"]
