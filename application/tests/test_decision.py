"""Bloc « Décision » (services/decision.py) : verdict, coefficient minimal, mode dimensionnant, action, causes, avertissements.

Même contenu que le bloc du site (docs/js/machine.js) ; logique sans Qt.
"""

import pytest

from mecastruct.services import criteres, decision
from mecastruct.services.decision import (
    CAUSES,
    PORTEE_ENGRENAGE,
    avertissement,
    causes,
    cle_champ,
    construire,
    libelle_mode,
)


def resistance(mode="Flexion composée : Kt·σ max", valeur=100.0, limite=150.0, s=1.5, groupe=""):
    return criteres.ligne(mode, valeur, limite, "MPa", s, groupe=groupe)


def limite(mode="Durée de vie Lnh", valeur=5000.0, lim=10000.0):
    return criteres.ligne(mode, valeur, lim, "h", genre="limite")


def duree(valeur, requis=10000.0):  # durée de vie : la valeur doit rester au-dessus de la limite
    return criteres.ligne("Durée de vie Lnh", valeur, requis, "h", sens="min", genre="limite")


def faits(d):
    return {f.titre: f for f in d.faits}


def test_conforme_donne_le_coefficient_minimal_et_le_mode_dimensionnant():
    c = resistance(valeur=100.0, limite=150.0, s=1.5)  # σadm = 150/1,5... s obtenu = 150 * 1,5 / 100 = 2,25
    d = construire("tra", [c], True)
    assert (d.niveau, d.icone, d.mot) == ("ok", "✓", "Conforme")
    f = faits(d)
    assert f["Coefficient de sécurité minimal"].valeur == "s = 2,25"
    assert f["Coefficient de sécurité minimal"].sous == "demandé 1,5"
    assert f["Mode dimensionnant"].valeur == c["mode"] and f["Mode dimensionnant"].sous == "taux 66,7 %"
    assert d.action == "Tous les critères sont respectés."
    assert d.cause == [] and d.court == "Conforme · s min 2,25"


def test_non_conforme_propose_l_action_et_la_cause():
    c = resistance(valeur=200.0, limite=150.0, s=1.5)
    d = construire("tra", [c], False)
    assert (d.niveau, d.mot) == ("ko", "Non conforme")
    assert d.action == f"Réduire la charge ou augmenter la section pour « {c['mode']} »."
    assert d.cause == ["S0"] and d.nom_cause == c["mode"]
    assert faits(d)["Paramètre le plus influent"].champ == "S0"


def test_critere_hors_resistance_donne_une_reserve_et_une_autre_action():
    d = construire("rlt", [limite()], True)
    f = faits(d)
    assert "Coefficient de sécurité minimal" not in f and f["Réserve minimale"].valeur == "50 %"
    assert construire("rlt", [limite(valeur=20000.0, lim=10000.0)], False).action.startswith("Revoir la charge ou les dimensions")
    d = construire("rlt", [duree(1000.0)], False)  # durée de 1000 h pour 10 000 h requises : taux 10, dépassement 900 %
    assert faits(d)["Dépassement"].valeur == "900 %"


def test_reserve_jamais_arrondie_a_100():
    assert decision.reserve(0.0) == "100"
    assert decision.reserve(0.0001) == "> 99,9"
    assert decision.reserve(0.5) == "50"


def test_marge_de_securite_au_lieu_du_coefficient():
    d = construire("tra", [resistance(valeur=100.0, limite=150.0, s=1.5)], True, en_marge=True)
    f = faits(d)["Marge de sécurité minimale"]
    assert f.valeur == "125 %" and f.sous == "demandée 50 %"
    assert d.court == "Conforme · marge min 125 %"


def test_a_verifier_quand_les_criteres_sont_admissibles_sans_verdict():
    d = construire("ossature", [resistance(s=1.0)], None)
    assert (d.niveau, d.mot) == ("neutre", "À vérifier")
    assert d.action == "Vérifiez les hypothèses."


def test_information_sans_critere_de_conformite():
    d = construire("aju", [], None)
    assert (d.niveau, d.icone, d.mot) == ("info", "ℹ", "Information")
    assert d.faits == [] and d.action == "Ce calcul donne des valeurs, sans critère de conformité."


def test_verdict_faux_sans_critere_reste_non_conforme():
    d = construire("epi", [], False)
    assert d.niveau == "ko" and d.cause == []  # pas de mode désigné : pas de lien


def test_resultat_ancien():
    d = decision.ancienne()
    assert d.niveau == "ancien" and d.mot == "Résultat ancien — à recalculer" and d.cause == []


def test_mode_dimensionnant_est_le_plus_charge():
    a, b = resistance("A", 100.0, 150.0), resistance("B", 140.0, 150.0)
    assert faits(construire("beam", [a, b], True))["Mode dimensionnant"].valeur == "B"


def test_etude_precisee_quand_le_nom_du_mode_se_repete():
    m1 = resistance("Pression de matage P", 10.0, 20.0, groupe="Clavette")
    m2 = resistance("Pression de matage P", 10.0, 20.0, groupe="Goupille")
    assert libelle_mode(m1, [m1, m2]) == "Pression de matage P (Clavette)"
    assert libelle_mode(m1, [m1]) == "Pression de matage P"


@pytest.mark.parametrize(
    ("cle", "mode", "groupe", "attendu"),
    [
        ("tra", "Résistance : σ max", "", ["S0"]),
        ("truss", "Résistance : σ max, barre 1 (A–B)", "", ["S"]),
        ("truss", "Flambage d'Euler : barre 2 comprimée", "", ["Imin"]),
        ("cis", "Pression de matage P", "Matage", ["Sm"]),
        ("cis", "Pression de matage P", "Clavette", ["Lk"]),
        ("cis", "Cisaillement τ", "Goupille", ["dp"]),
        ("cis", "Jourawski : τ max dans la section", "Cisaillement simple et Jourawski", ["g:Section pour Jourawski"]),
        ("cis", "Cisaillement : τ max", "Cisaillement simple et Jourawski", ["S"]),
        ("pal", "Pression P", "", ["L"]),
        ("pal", "Collerette : Pression P sous la courbe P-V", "", ["Dfl"]),  # « Collerette » avant « Pression »
        ("pal", "Vitesse de glissement V", "", ["materiau"]),
        ("fre", "Adhérence : couple transmissible au serrage mini", "", ["L"]),
        ("fre", "Arbre : σ équivalente au serrage maxi", "", ["g:Tolérances et montage"]),
        ("mot", "Couple maxi", "", ["Cmax"]),
        ("beam", "Flexion composée : Kt·σ max", "", ["g:Section"]),
        ("beam.ec3", "Déversement : MEd / Mb,Rd", "", ["Lcr"]),
    ],
)
def test_causes_du_site(cle, mode, groupe, attendu):
    assert causes(cle, {"mode": mode, "groupe": groupe}) == attendu


def test_pas_de_cause_pour_un_calcul_ou_un_critere_inconnu():
    assert causes("aju", {"mode": "x", "groupe": ""}) == []
    assert causes("mot", {"mode": "Autre", "groupe": ""}) == []


def test_avertissement_angle_de_pression():
    assert "α ≠ 20°" in avertissement("eng", {"alpha": 25.0})
    assert "α ≠ 20°" not in avertissement("eng", {"alpha": 20.0})
    assert avertissement("eng", {}) == PORTEE_ENGRENAGE  # portée du verdict : toujours dite
    assert avertissement("fre", {"alpha": 25.0}) is None


def test_avertissement_porte_a_faux_de_la_poutre():
    sup = [{"pos": 0.0}, {"pos": 4.0}]
    assert "porte-à-faux" in avertissement("beam", {"L": 6.0, "sup": sup})
    assert "au-delà de la longueur L" in avertissement("beam", {"L": 3.0, "sup": sup})
    assert avertissement("beam", {"L": 4.0, "sup": sup}) is None
    assert avertissement("beam", {"L": 6.0, "sup": [{"pos": 0.0}]}) is None  # un seul appui : console
    assert avertissement("beam", {"L": 6.0, "sup": "?"}) is None
    assert construire("beam", [resistance()], True, {"L": 6.0, "sup": sup}).avertissement


def test_cle_champ_du_bureau():
    assert cle_champ("tra", "S0") == ("Tra", "S0")
    assert cle_champ("truss", "S") == ("Tr", "S")
    assert cle_champ("eng", "m") == "eng.m"


def test_les_causes_designent_des_champs_ou_groupes_du_site():
    """Chaque cible de CAUSES existe dans le formulaire du site (un champ renommé casserait le lien)."""
    from mecastruct.pont import noyau

    for module in ("machines", "outils", "structures"):
        noyau.charger(module)
    formulaires = noyau.tous_formulaires()
    for cle, entrees in CAUSES.items():
        form = formulaires[cle.split(".")[0]]
        ids = {c["id"] for g in form["groupes"] for c in g["champs"]}
        titres = {g["titre"] for g in form["groupes"]}
        for _motif, cibles in entrees:
            for cible in cibles:
                assert (cible[2:] in titres) if cible.startswith("g:") else (cible in ids), (cle, cible)


def test_avertissement_engrenage_sous_zmin():
    # 2/sin²(20°) = 17,1 → 17 dents ; 2/sin²(25°) = 11,2 → 11 dents
    a = avertissement("eng", {"Z1": 10, "alpha": 20.0})
    assert a.startswith(PORTEE_ENGRENAGE) and "Z1 = 10 < 17" in a
    assert "Z1 =" not in avertissement("eng", {"Z1": 17, "alpha": 20.0})
    assert "Z1 =" not in avertissement("eng", {"Z1": 12, "alpha": 25.0})
    assert "Z1 = 10 < 11" in avertissement("eng", {"Z1": 10, "alpha": 25.0})
    assert "Hertz" in PORTEE_ENGRENAGE and "fatigue" in PORTEE_ENGRENAGE
    assert construire("eng", [resistance()], True, {"Z1": 10}).avertissement.startswith("Verdict limité")


def test_avertissement_flambage_pres_de_lambda_lim():
    """HEA 200 S235, L = 5 m, articulé : λ ≈ 100 et λlim ≈ 93,9, à moins de 10 % : le verdict le dit (même seuil que le moteur)."""
    from mecastruct.core import buckling

    hea = {"cond": "articule-articule", "L": 5.0, "S": 5383.0, "Iz": 13.36e6, "Iy": 36.92e6, "E": 210.0, "Re": 235.0, "P": 731.0, "s": 1.5}
    a = avertissement("fla", hea)
    assert a and "jonction Rankine/Euler" in a and "λlim = 93,9" in a
    for L in (2.0, 4.3, 4.7, 5.0, 5.2, 8.0):
        for cond in ("articule-articule", "encastre-articule", "encastre-libre", "encastre-encastre"):
            s = {**hea, "L": L, "cond": cond}
            b = buckling.analyze({"E": 210e9, "Re": 235e6, "S": 5383e-6, "Iz": 13.36e-6, "Iy": 36.92e-6, "L": L, "condition": cond, "s": 1.5})
            assert (avertissement("fla", s) is not None) == buckling.alerteSeuilLambdaLim(b["lambda"], b["lambdaLim"]), (L, cond)
    assert avertissement("fla", {**hea, "L": 2.0}) is None
    assert avertissement("fla", {**hea, "cond": "?"}) is None and avertissement("fla", {}) is None


def test_avertissement_frettage_coefficient_sous_s():
    """D = 110 mm : Re/σ du moyeu = 1,03 < s = 1,5 ; le verdict reste « Conforme » (≥ 1) mais le bloc le dit."""
    from mecastruct.core.data_manager import DataManager
    from mecastruct.services import criteres, machine

    s = {**machine.defaultShrinkInput(), "D": 110.0}
    res = machine.computeShrinkFit(s, DataManager())
    crit = criteres.criteres("fre", s, res)
    d = construire("fre", crit, res["ok"], s)
    assert d.niveau == "ok" and "Re/σ du moyeu = 1,03 < s = 1,5" in d.avertissement and "de l'arbre" not in d.avertissement
    assert "porte sur l'effort" in d.avertissement
    s0 = machine.defaultShrinkInput()
    res0 = machine.computeShrinkFit(s0, DataManager())
    assert construire("fre", criteres.criteres("fre", s0, res0), res0["ok"], s0).avertissement is None
    assert avertissement("fre", {"s": 1.5}) is None  # sans critère : rien à dire


def test_engrenage_sous_zmin_a_verifier_et_charges_nulles_en_information():
    from mecastruct.core.data_manager import DataManager
    from mecastruct.services import criteres, machine
    from mecastruct.services import machine_courses as mc

    dm = DataManager()

    def bloc(cle, s, res):
        return construire(cle, criteres.criteres(cle, s, res), res["ok"], s)

    s = mc.defaultGearInput()
    assert bloc("eng", s, mc.computeGearMesh(s, dm)).niveau == "ok"
    s12 = {**s, "Z1": 12}  # 12 < 17 dents : flexion admissible mais hors du modèle → « À vérifier »
    r12 = mc.computeGearMesh(s12, dm)
    assert r12["ok"] is None and "à confirmer : Z1 < Zmin = 17" in r12["status"] and criteres.verdict(r12["status"]) is None
    assert bloc("eng", s12, r12).mot == "À vérifier"
    s12ko = {**s12, "P": 50000.0}  # contrainte au-delà de Rpe : reste « Non conforme »
    assert bloc("eng", s12ko, mc.computeGearMesh(s12ko, dm)).niveau == "ko"
    s0 = {**s, "P": 0.0}
    r0 = mc.computeGearMesh(s0, dm)
    d = bloc("eng", s0, r0)
    assert r0["ok"] is None and d.mot == "Information" and d.avertissement.startswith("Aucune charge saisie")
    f0 = {**machine.defaultShrinkInput(), "C": 0.0, "Fa": 0.0}
    rf = machine.computeShrinkFit(f0, dm)
    d = bloc("fre", f0, rf)
    assert rf["ok"] is None and "pas de verdict" in rf["status"] and d.mot == "Information"
    assert d.avertissement.startswith("Aucune charge saisie")


def test_poutre_charges_non_ponderees_indicatif():
    """Exemple isostatique : M = 67,22 kN·m « vérifié », enveloppe ELU 94,45 kN·m « non vérifié » : le bloc le dit."""
    from mecastruct.services import examples

    s = examples.loadExample("Beam", "isostatique")
    a = avertissement("beam", s)
    assert a and "Charges non pondérées, indicatif" in a
    assert avertissement("beam", {**s, "combo": [{"name": "ELS", "gG": 1.0, "gQ": 1.0, "gW": 0.0, "gS": 0.0}]}) is None
    sup = [{"pos": 0.0}, {"pos": 4.0}]
    a = avertissement("beam", {"L": 6.0, "sup": sup, "combo": s["combo"]})
    assert a.startswith("La longueur L") and a.endswith("(enveloppe).")


def test_avertissement_collerette_du_palier():
    assert "Pa est donc sous-estimée" in avertissement("pal", {"Dfl": 30.0, "Fa": 100.0})
    assert avertissement("pal", {"Dfl": 0.0, "Fa": 100.0}) is None
    assert avertissement("pal", {"Dfl": 30.0, "Fa": 0.0}) is None


def test_avertissement_roulement_charge_purement_axiale():
    assert "P = Y·Fa" in avertissement("rlt", {"Fr": 0.0, "Fa": 4000.0})
    assert avertissement("rlt", {"Fr": 10000.0, "Fa": 4000.0}) is None
    assert avertissement("rlt", {"Fr": 10000.0, "Fa": 4000.0, "F": 90.0}) is None
    assert avertissement("rlt", {"Fr": 10000.0, "Fa": 4000.0, "F": 99.0}) is None
    assert "Fiabilité 99,5 % hors de 90 à 99 %" in avertissement("rlt", {"Fr": 10000.0, "Fa": 4000.0, "F": 99.5})
    assert "Fiabilité 50 %" in avertissement("rlt", {"Fr": 1.0, "Fa": 0.0, "F": 50.0})
    assert avertissement("rlt", {"Fr": 0.0, "Fa": 0.0}) is None
