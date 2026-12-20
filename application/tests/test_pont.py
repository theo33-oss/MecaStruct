"""Pont web : chaque calcul rend du JSON valide, les mêmes nombres que le service, et la page connaît ses calculs."""

import copy
import json
import re
from pathlib import Path

import pytest

from mecastruct import pont
from mecastruct.pont.noyau import nombreFr
from mecastruct.services import machine
from mecastruct.services import machine_courses as mc

DOCS = Path(__file__).resolve().parents[2] / "docs"
pont.charger("structures")
FORMULAIRES = json.loads(pont.appeler("formulaires"))["sortie"]


def appel(ident, saisie=None):
    return json.loads(pont.appeler(ident, json.dumps(saisie if saisie is not None else {})))


@pytest.mark.parametrize("ident", sorted(FORMULAIRES))
def test_chaque_calcul_repond_avec_ses_valeurs_de_depart(ident):
    f = FORMULAIRES[ident]
    r = appel(ident, f["defaut"])
    assert r["ok"], r.get("erreur")
    assert r["sortie"]["status"]
    if f.get("dossier"):  # pages de structure : chaque graphique se dessine, les explications sont là
        attendus = {"tra": 2, "cis": 3, "tor": 2, "fle": 2, "fla": 2, "ten": 3, "hoo": 1, "jau": 2, "sec": 2, "beam": 3, "truss": 1}
        assert len(r["sortie"]["figures"]) == attendus[ident]
        assert r["sortie"]["explications"]
    if f.get("apercu"):
        a = appel(ident + ".apercu", f["defaut"])
        assert a["ok"] and a["sortie"]["data"], a.get("erreur")


@pytest.mark.parametrize("ident", sorted(FORMULAIRES))
def test_les_champs_couvrent_la_saisie(ident):
    """Chaque valeur de départ a son champ, et chaque champ a sa valeur de départ (sinon la page perd une donnée)."""
    f = FORMULAIRES[ident]
    boutons = ("action", "bouton", "extra", "transfert", "figure")
    champs = {c["id"] for g in f["groupes"] for c in g["champs"] if c["type"] not in boutons} | set(f.get("caches", []))
    assert champs == set(f["defaut"]), champs ^ set(f["defaut"])


@pytest.mark.parametrize(
    ("ident", "service"),
    [
        ("aju", lambda s: machine.computeFit(s)),
        ("pal", lambda s: machine.computeBearing(s)),
        ("rlt", lambda s: mc.computeBearingLife(s)),
        ("eng", lambda s: mc.computeGearMesh(s, pont.noyau.dm())),
        ("mot", lambda s: mc.computeMotor(s)),
    ],
)
def test_memes_resultats_que_le_service(ident, service):
    s = FORMULAIRES[ident]["defaut"]
    attendu = service(s)
    sortie = appel(ident, s)["sortie"]
    assert sortie["status"] == attendu["status"]
    # ajustement : aucune limite n'est comparée, le site n'écrit donc pas « vérifié » (audit utilisateur)
    assert sortie["ok"] == (None if ident == "aju" else attendu["ok"])
    assert sortie["latex"] == list(attendu["result"]["latex"])


@pytest.mark.parametrize("ident", ["beam", "sec", "cis"])
def test_dossier_de_validation(ident):
    r = appel(ident + ".dossier", FORMULAIRES[ident]["defaut"])
    assert r["ok"], r.get("erreur")
    assert r["sortie"]["nom"].endswith(".html") and "<html" in r["sortie"]["html"].lower()


def test_fichier_de_probleme_identique_au_bureau_et_aller_retour():
    """Le fichier enregistré sur le site est celui du bureau (project_io) : il se relit des deux côtés."""
    from mecastruct.services import project_io

    s = {**FORMULAIRES["beam"]["defaut"], "L": 7.5}
    f = appel("beam.enregistrer", s)["sortie"]
    assert project_io.problemFromJson(f["texte"], "Beam")[1]["L"] == 7.5  # lu par le bureau
    assert appel("beam.ouvrir", {"texte": f["texte"]})["sortie"]["L"] == 7.5  # relu par le site
    assert not appel("truss.ouvrir", {"texte": f["texte"]})["ok"]  # fichier d'une autre page : refusé
    assert not appel("beam.ouvrir", {"texte": f["texte"].replace('"L": 7.5', '"L": "=1+1"')})["ok"]  # genre faux


def test_etude_de_machine_aller_retour_et_refus():
    s = {**FORMULAIRES["aju"]["defaut"], "d": 40.0}
    texte = appel("machine.enregistrer", {"ident": "aju", "saisie": s})["sortie"]["texte"]
    assert appel("machine.ouvrir", {"ident": "aju", "texte": texte})["sortie"]["d"] == 40.0
    assert not appel("machine.ouvrir", {"ident": "fre", "texte": texte})["ok"]
    assert not appel("machine.ouvrir", {"ident": "aju", "texte": texte.replace('"d"', '"inconnu"')})["ok"]
    assert not appel("machine.ouvrir", {"ident": "aju", "texte": "x" * 300_000})["ok"]


def test_export_excel():
    import base64

    r = appel("tra.excel", FORMULAIRES["tra"]["defaut"])
    assert r["ok"], r.get("erreur")
    assert base64.b64decode(r["sortie"]["base64"])[:2] == b"PK"


@pytest.mark.parametrize("ident", ["beam.combos", "beam.ec3", "beam.fatigue", "beam.mobile", "beam.leger"])
def test_calculs_complementaires_de_poutres(ident):
    r = appel(ident, FORMULAIRES["beam"]["defaut"])
    assert r["ok"], r.get("erreur")
    assert r["sortie"]["status"] and r["sortie"]["tables"]


def test_les_boutons_de_calcul_complementaire_existent():
    """Chaque bouton « extra » d'un formulaire désigne un calcul du pont."""
    calculs = set(json.loads(pont.catalogue()))
    boutons = {c["calcul"] for f in FORMULAIRES.values() for g in f["groupes"] for c in g["champs"] if c["type"] in ("extra", "bouton", "action", "transfert")}
    assert boutons <= calculs, boutons - calculs


def test_erreur_lisible_et_calcul_inconnu():
    r = appel("aju", {**FORMULAIRES["aju"]["defaut"], "d": -5})
    assert not r["ok"] and "ISO 286" in r["erreur"]
    assert not appel("inexistant")["ok"]


def test_regles_de_montage_suivent_la_bague():
    r = appel("rlt_regle", {"bague": "extérieure", "rotation": "n'existe pas", "charge": ""})["sortie"]
    assert r["saisie"]["rotation"] in r["options"]["rotation"]
    assert "extérieure" in r["status"]


def test_convertisseur():
    g = appel("conv.catalogue")["sortie"]["grandeurs"][0]
    r = appel("conv", {"grandeur": g["nom"], "valeur": 2, "de": g["unites"][g["de"]], "vers": g["unites"][g["vers"]]})
    assert r["ok"] and r["sortie"]["tableau"]["lignes"]


def test_nombres_a_la_francaise():
    assert nombreFr(1234.5) == "1 234,5"
    assert nombreFr(-0.00012) == "−0,00012"
    assert nombreFr(float("nan")) == "–"
    assert nombreFr(3.0) == "3"


def test_la_page_ne_demande_que_des_calculs_existants():
    """Les identifiants « calculs » des pages de docs/app.js existent tous dans le pont."""
    app = (DOCS / "app.js").read_text(encoding="utf-8")
    demandes = {c for bloc in re.findall(r"calculs: \[([^\]]*)\]", app) for c in re.findall(r'"([\w.]+)"', bloc)}
    assert demandes, "aucune page de calcul trouvée dans app.js"
    assert demandes <= set(json.loads(pont.catalogue()))


def test_ossature_3d_tous_les_exemples_sont_a_l_equilibre():
    from mecastruct.services import ossature3d

    f = FORMULAIRES["ossature"]
    for nom in f["exemples"]:
        e = appel("ossature.exemple", {"nom": nom})["sortie"]
        r = appel("ossature", {**f["defaut"], **e})
        assert r["ok"], f"{nom} : {r.get('erreur')}"
        assert r["sortie"]["ok"] is None and "Équilibre global vérifié" in r["sortie"]["status"], nom  # équilibre juste, pas de verdict de résistance
    assert set(f["exemples"]) == set(ossature3d.exemples(pont.noyau.dm()))


def test_ossature_3d_console_flexion_theorique():
    """Console IPE 200 de 2 m, 10 kN en bout : flèche P·L³/(3·E·I) = 6,535 mm."""
    f = FORMULAIRES["ossature"]
    e = appel("ossature.exemple", {"nom": "Console"})["sortie"]
    s = appel("ossature", {**f["defaut"], **e, "pp": False})["sortie"]  # sans poids propre : le calcul à la main n'en a pas
    assert "6,535 mm" in s["metriques"][0][1].replace(".", ",")


def test_ossature_3d_erreurs_lisibles():
    f = FORMULAIRES["ossature"]
    r = appel("ossature", {**f["defaut"], "noeuds": [], "pieces": []})
    assert not r["ok"] and "nœud" in r["erreur"]
    m = {**f["defaut"], "noeuds": [{"id": 1, "x": 0, "y": 0, "z": 0, "appui": "libre", "ddl": ""}, {"id": 2, "x": 1000, "y": 0, "z": 0, "appui": "libre", "ddl": ""}]}
    assert not appel("ossature", m)["ok"]  # structure libre : mécanisme, message en français


def test_transferts_entre_pages_comme_le_bureau():
    from mecastruct.core.data_manager import DataManager
    from mecastruct.services import beam_design, beam_services, compute

    dm = DataManager()
    sec, beam = FORMULAIRES["sec"]["defaut"], FORMULAIRES["beam"]["defaut"]
    t = appel("transfert.section", {"sec": sec, "beam": beam})["sortie"]
    res = compute.computeSection(sec, dm)["result"]
    attendu = beam_design.sectionToBeamInput(beam, res["sec"], res["P"], dm.getMaterial(sec["mat"]))
    assert abs(t["beam"]["Iz"] - attendu["Iz"]) < 1e-6 * attendu["Iz"] and t["beam"]["mat"] == sec["mat"]
    assert t["fla"]["S"] == t["beam"]["S"] and "Sections" in t["info"]
    # la saisie transmise reste calculable (la section a fait l'aller-retour JSON)
    assert appel("beam", t["beam"])["ok"]
    # efforts de la poutre → Sections, en s puis au point le plus sollicité
    e = appel("transfert.efforts", {"beam": beam, "cible": {**sec, "s0": 2.0}, "key": "Sec", "mode": "abscisse"})["sortie"]
    ref = beam_design.loadFromBeam({**sec, "s0": 2.0}, beam_services.computeBeam(beam, dm), "Sec", "abscisse")
    assert abs(e["cible"]["Mfz"] - ref["Mfz"]) < 1e-9 and e["cible"]["s0"] == 2.0
    assert appel("transfert.efforts", {"beam": beam, "cible": {**sec, "s0": 99.0}, "key": "Sec", "mode": "abscisse"})["ok"] is False
    # poutre → tenseurs : σxx seul non nul
    ten = appel("transfert.tenseur", {"beam": beam})["sortie"]["ten"]
    assert ten["sig"][0][0] != 0 and ten["sig"][1][1] == 0 and ten["mat"] == beam["mat"]
    assert appel("ten", {**FORMULAIRES["ten"]["defaut"], **ten})["ok"]
    # section → cisaillement, flexion
    c = appel("transfert.section_seule", {"sec": sec})["sortie"]["cible"]
    assert appel("fle", {**FORMULAIRES["fle"]["defaut"], **c})["ok"]


def test_abaques_kt_comme_le_bureau():
    from mecastruct.core import kt_mohr

    cat = appel("kt.catalogue")["sortie"]
    assert {c["id"] for c in cat} == {c["id"] for c in kt_mohr.ktCharts()}
    r = appel("kt", {"id": "arbre_epaulement_flexion", "p1": 0.1, "p2": 1.5})["sortie"]
    assert abs(r["Kt"] - kt_mohr.evalKt("arbre_epaulement_flexion", [0.1, 1.5])) < 1e-12 and r["dansLeDomaine"]
    assert abs(appel("kt", {"id": "plaque_trou_traction", "p1": 0.3, "p2": 0})["sortie"]["Kt"] - 2.34909) < 1e-4
    assert not appel("kt", {"id": "arbre_epaulement_flexion", "p1": -1, "p2": 1.5})["ok"]


@pytest.mark.parametrize("ident", ["rlt", "rlt_ens", "eng", "trn", "epi", "frn", "emb", "mot"])
def test_dossier_de_validation_des_pages_de_machines(ident):
    """Chaque contrôle refait à la main concorde avec le solveur (aucun écart, aucune hypothèse non satisfaite)."""
    assert FORMULAIRES[ident]["dossierMachine"]
    r = appel(ident + ".dossier", FORMULAIRES[ident]["defaut"])
    assert r["ok"], r.get("erreur")
    html = r["sortie"]["html"]
    assert "contrôles de calcul concordent" in html and "écart(s) à examiner" not in html
    assert "NON satisfaite" not in html and "non exécutée" not in html


def test_schema_de_poutre_rapide_avec_une_longueur_minuscule():
    """L = 0,043 m tapé dans l'exemple (appuis et charges à 6 m) : message immédiat, plus de gel du navigateur."""
    import json
    import time

    from mecastruct.pont import noyau

    noyau.charger("structures")
    s = json.loads(json.dumps(noyau.tous_formulaires()["beam"]["defaut"]))
    for L in (0.04, 0.043):
        s["L"] = L
        t = time.time()
        r = json.loads(noyau.appeler("beam.apercu", json.dumps(s)))
        assert time.time() - t < 2
        assert not r["ok"] and "hors de la poutre" in r["erreur"]


def test_schema_de_poutre_borne_le_nombre_de_fleches():
    """Charge répartie bien plus longue que la poutre dessinée : au plus 30 flèches."""
    from mecastruct.plots import beam_plots

    modele = {"L": 0.05, "supports": [{"pos": 0.0, "type": "encastrement"}],
              "distLoads": [{"a": 0.0, "b": 0.05, "dir": "y", "coeffs": [-1000.0], "name": "q"}]}
    fig = beam_plots.beamSchematic(modele, None)
    assert len(fig.layout.annotations) < 60


def test_schema_du_filetage_pour_chaque_diametre():
    """Le schéma du filetage donne d > d2 > ds > d3 et met en avant le diamètre de calcul choisi."""
    from mecastruct.pont import noyau
    from mecastruct.pont import structures as st

    noyau.charger("structures")
    for nom in st.PAS_ISO:
        for choix, cle in (("noyau", "d3"), ("resistant", "ds")):
            t = st.tige_filetee(nom, choix)
            assert t["d"] > t["d2"] > t["ds"] > t["d3"] > 0
            r = json.loads(noyau.appeler("beam.filetage", json.dumps({"secSrc": "tige", "tigeM": nom, "tigeD": choix})))
            assert r["ok"], r
            textes = [a["text"] for a in r["sortie"]["layout"]["annotations"]]
            assert sum("← calcul" in x for x in textes) == 1
            assert any(x.startswith(f"<b>{cle} = ") for x in textes)
    vide = json.loads(noyau.appeler("beam.filetage", json.dumps({"secSrc": "forme"})))
    assert "vide" in vide["sortie"]


def test_poutre_poids_propre_coche_de_base_avec_son_schema():
    """Poutres : poids propre coché de base (page et exemples), schéma tracé avec la charge du poids propre."""
    from mecastruct.pont import noyau

    noyau.charger("structures")
    f = noyau.tous_formulaires()["beam"]
    assert f["defaut"]["selfw"] is True
    assert next(g for g in f["groupes"] if g["titre"] == "Calcul")["ouvert"] is True
    for nom in f["exemples"]:
        assert json.loads(noyau.appeler("beam.exemple", json.dumps({"nom": nom})))["sortie"]["selfw"] is True
    r = json.loads(noyau.appeler("beam.apercu", json.dumps(f["defaut"])))
    assert r["ok"] and r["sortie"]["data"]


def test_filetages_iso_du_tableau_h7g6():
    """Le tableau (M3 à M72, pas gros et fins) donne d2, d3 ; As = π·ds²/4 retrouve la section du tableau à 1 % près."""
    from mecastruct.pont import structures

    assert len(structures.FILETAGES) == 40 and "M72" in structures.FILETAGES and "M10x1.25" in structures.FILETAGES
    for nom, v in structures.FILETAGES.items():
        t = structures.tige_filetee(nom, "resistant")
        assert t["d"] > t["d2"] > t["ds"] > t["d3"] > 0, nom
        assert abs(t["As"] - v["As_table"]) <= 0.01 * v["As_table"], (nom, t["As"], v["As_table"])
    assert abs(structures.tige_filetee("M10", "noyau")["D"] - 8.16) < 1e-9


def test_force_inclinee_dans_le_formulaire_et_le_schema():
    """Poutres : colonnes F et α du tableau des forces ; une force inclinée est dessinée par une seule flèche."""
    from mecastruct.pont import noyau

    noyau.charger("structures")
    f = noyau.tous_formulaires()["beam"]
    pl = next(c for g in f["groupes"] for c in g["champs"] if c["id"] == "pl")
    assert pl["polaire"]["plans"] == ["xy", "xz"] and {"F", "plan", "ang"} <= {k["id"] for k in pl["colonnes"]}
    s = json.loads(json.dumps(f["defaut"]))
    s["pl"] = [{"pos": 1.0, "Fx": 0.0, "Fy": 0.0, "Fz": 0.0, "F": 10.0, "ang": -30.0, "name": "C", "case": "G"}]
    r = json.loads(noyau.appeler("beam.apercu", json.dumps(s)))
    assert r["ok"]
    textes = json.dumps(r["sortie"]["data"], ensure_ascii=False) + json.dumps(r["sortie"].get("layout", {}), ensure_ascii=False)
    assert "F = 10 kN à -30" in textes.replace("−", "-")
    assert "x : axe de la poutre" in textes  # repère du schéma


def test_force_inclinee_de_l_ossature_3d_dans_n_importe_quel_plan():
    """Ossature 3D : F, plan et α remplissent Fx, Fy, Fz ; mêmes déplacements qu'avec les composantes saisies."""
    import numpy as np

    from mecastruct.core import frame3d
    from mecastruct.pont import noyau, structures
    from mecastruct.services import ossature3d

    noyau.charger("structures")
    f = noyau.tous_formulaires()["ossature"]
    cn = next(c for g in f["groupes"] for c in g["champs"] if c["id"] == "charges_nodales")
    assert cn["polaire"]["plans"] == ["xy", "xz", "yz"] and {"F", "plan", "ang"} <= {k["id"] for k in cn["colonnes"]}
    base = json.loads(json.dumps(f["defaut"]))
    noeud = base["noeuds"][-1]["id"]

    def deplacements(ligne):
        s = {**base, "charges_nodales": [ligne]}
        data = ossature3d._donnees(structures._tables_3d(s), False, structures.dm())
        u = frame3d.solveFrame3D(data)["deplacements"]
        return np.array([u[k] for k in sorted(u)], dtype=float)

    incline = {"noeud": noeud, "Fx": 7.0, "Fy": 7.0, "Fz": 7.0, "F": 1000.0, "plan": "yz", "ang": -90.0}
    direct = {"noeud": noeud, "Fx": 0.0, "Fy": 0.0, "Fz": -1000.0}
    assert np.allclose(deplacements(incline), deplacements(direct), rtol=1e-9, atol=1e-15)


def test_ossature_3d_lignes_avec_et_sans_force_inclinee():
    """Une ligne d'exemple sans colonnes F, plan, α à côté d'une ligne inclinée : pas de NaN dans les composantes."""
    from mecastruct.pont import structures

    s = {"charges_nodales": [{"noeud": 1, "Fx": 5.0},
                             {"noeud": 2, "Fx": 0.0, "Fy": 0.0, "Fz": 0.0, "F": 100.0, "plan": "xz", "ang": 90.0}]}
    c = structures._tables_3d(s)["charges_nodales"]
    assert c.loc[0, "Fx"] == 5.0
    assert c.loc[1, "Fx"] == 0.0 and c.loc[1, "Fz"] == 100.0


def test_audit_saisies_absurdes_donnent_un_message_lisible():
    """Treillis : nœud inexistant ; s = 0 ; Ne = 0 ; flambage d'une section énorme sans gel."""
    import time

    from mecastruct.pont import noyau

    noyau.charger("structures")
    F = noyau.tous_formulaires()

    def appeler(ident, **modif):
        s = json.loads(json.dumps(F[ident]["defaut"]))
        s.update(modif)
        return json.loads(noyau.appeler(ident, json.dumps(s)))

    r = appeler("truss", sup=[{"node": 9, "bx": True, "by": True}])
    assert not r["ok"] and "Appui n°1 : le nœud 9 n'existe pas" in r["erreur"]
    r = appeler("truss", loads=[{"node": 42, "Fx": 1.0, "Fy": 1.0}])
    assert "Charge n°1 : le nœud 42 n'existe pas" in r["erreur"]
    r = appeler("truss", bars=[*F["truss"]["defaut"]["bars"], {"i": 1, "j": 99}])
    assert "Barre n°" in r["erreur"] and "99" in r["erreur"]
    for ident in ("cis", "tor", "fle", "tra"):
        r = appeler(ident, s=0)
        assert not r["ok"] and "s = 0 refusé : il doit valoir au moins 1" in r["erreur"], ident
    r = appeler("epi", Ne=0)
    assert not r["ok"] and "Ne doit être différente de 0" in r["erreur"]
    t = time.time()
    r = appeler("fla", S=1e15)
    assert time.time() - t < 10 and (r["ok"] or "MemoryError" not in r["erreur"])
    for ident in ("beam", "truss", "tra", "cis", "tor", "fle", "fla", "ten"):
        champ = next(c for g in F[ident]["groupes"] for c in g["champs"] if c["id"] == "s")
        assert champ["min"] == 1.0 and champ["minExclu"] is False, ident  # s < 1 refusé


# --- messages d'erreur lisibles et plafond de saisie ---


def _defaut(ident):
    return dict(appel("formulaires")["sortie"][ident]["defaut"])


def test_division_par_zero_en_francais():
    s = _defaut("trn")
    s["P"] = 0
    r = appel("trn", s)
    assert not r["ok"]
    assert "division par zéro" in r["erreur"] and "float" not in r["erreur"]


def test_valeur_demesuree_refusee_en_clair():
    s = _defaut("tor")
    s["Mt"] = 1e300
    r = appel("tor", s)
    assert not r["ok"] and "trop grande" in r["erreur"] and "10¹⁸" in r["erreur"]
    s["Mt"] = 1e17  # sous le plafond : le calcul se fait
    assert appel("tor", s)["ok"]


def test_plafond_vaut_aussi_dans_les_tableaux_de_la_saisie():
    s = _defaut("truss")
    s["loads"][0]["Fy"] = -1e30
    r = appel("truss", s)
    assert not r["ok"] and "trop grande" in r["erreur"]


def test_aucune_erreur_technique_sur_valeurs_extremes():
    """Mêmes essais que l'audit : 0, négatif, minuscule, énorme sur chaque champ numérique, sans message technique."""
    technique = ("division by zero", "out of range", "Cannot cast", "NoneType", "math domain", "(34,")
    for ident, f in appel("formulaires")["sortie"].items():
        for cle, v in f["defaut"].items():
            if isinstance(v, bool) or not isinstance(v, (int, float)):
                continue
            for x in (0, -1, 1e-9, 1e300):
                s = dict(f["defaut"])
                s[cle] = x
                r = appel(ident, s)
                assert r["ok"] or not any(t in r["erreur"] for t in technique), (ident, cle, x, r["erreur"])


# ------------------------------------------------------------------------------------------ lot B : saisie fiable


def _poutre_vide():
    s = copy.deepcopy(FORMULAIRES["beam"]["defaut"])
    for cle in ("sup", "supx", "hg", "pl", "pm", "dl"):
        s[cle] = []
    s["combo"] = [{"name": "ELU", "gG": 1.35, "gQ": 1.5, "gW": 0.0, "gS": 0.0}]
    return s


@pytest.mark.parametrize("ident", ["beam.combos", "beam.leger"])
def test_complements_de_poutre_sur_mecanisme_disent_mecanisme(ident):
    r = appel(ident, _poutre_vide())
    assert not r["ok"] and "Mécanisme" in r["erreur"] and "nan" not in r["erreur"]
    assert appel(ident, FORMULAIRES["beam"]["defaut"])["ok"]  # la poutre de l'exemple, elle, se calcule


def test_formulaire_poutre_bornes_cote_client():
    champs = {c["id"]: c for g in FORMULAIRES["beam"]["groupes"] for c in g["champs"]}
    for ident in ("L", "E", "G", "Re"):
        assert champs[ident]["min"] == 0.0 and champs[ident]["minExclu"], ident
    assert champs["Kt"]["min"] == 1.0 and not champs["Kt"]["minExclu"]


def test_recherche_de_materiau_rognee_et_aucune_categorie_cochee():
    cats = appel("base.catalogue")["sortie"]["categories"]
    tout = appel("base.materiaux", {"categories": cats, "recherche": ""})["sortie"]["lignes"]
    assert tout
    assert appel("base.materiaux", {"categories": [], "recherche": ""})["sortie"]["lignes"] == []  # aucune catégorie : rien, pas « tout »
    nom = tout[0][0]
    assert appel("base.materiaux", {"categories": cats, "recherche": f"  {nom}  "})["sortie"]["lignes"]


def test_etude_sans_page_ne_dit_pas_none():
    texte = json.dumps({"app": "MecaStruct", "saisie": {}})
    r = appel("machine.ouvrir", {"ident": "aju", "texte": texte})
    if not r["ok"]:  # selon APPS_ACCEPTES le refus peut venir plus tôt ; s'il vient de la page, il ne cite pas « None »
        assert "None" not in r["erreur"]
    texte = json.dumps({"app": "MecaStruct RdM Pro", "version": 1, "saisie": FORMULAIRES["aju"]["defaut"]})
    r = appel("machine.ouvrir", {"ident": "aju", "texte": texte})
    assert not r["ok"] and "None" not in r["erreur"]


def test_convertisseur_refuse_sous_le_zero_absolu_et_les_valeurs_trop_grandes():
    r = appel("conv", {"grandeur": "Température absolue", "valeur": -1000, "de": "°C", "vers": "K"})
    assert not r["ok"] and "zéro absolu" in r["erreur"]
    assert appel("conv", {"grandeur": "Température absolue", "valeur": -273.15, "de": "°C", "vers": "K"})["ok"]
    assert appel("conv", {"grandeur": "Température absolue", "valeur": -459.67, "de": "°F", "vers": "K"})["ok"]
    r = appel("conv", {"grandeur": "Longueur", "valeur": 1e308, "de": "m", "vers": "mm"})
    assert not r["ok"] and "trop grande" in r["erreur"] and "inf" not in r["erreur"].split()


def test_listes_de_tableaux_en_francais_sans_changer_les_valeurs():
    """Appuis et liaisons : libellés lisibles à l'écran, mêmes identifiants internes (les fichiers de projet restent compatibles)."""

    def colonne(page, tableau, ident):
        champs = [c for g in FORMULAIRES[page]["groupes"] for c in g["champs"]]
        t = next(c for c in champs if c["id"] == tableau)
        return next(k for k in t["colonnes"] if k["id"] == ident)

    appui = colonne("beam", "sup", "type")
    assert appui["options"] == ["appui_simple", "rotule", "pivot", "pivot_glissant", "encastrement"]
    assert appui["etiquettes"] == ["Appui simple", "Rotule", "Pivot", "Pivot glissant", "Encastrement"]
    for page, tableau, ident in (("ossature", "noeuds", "appui"), ("ossature", "pieces", "section"),
                                 ("ossature", "pieces", "liaison_debut"), ("ossature", "pieces", "liaison_fin")):
        k = colonne(page, tableau, ident)
        assert len(k["etiquettes"]) == len(k["options"]), ident
        assert not any("_" in e for e in k["etiquettes"]), ident
    assert colonne("beam", "dl", "dir")["etiquettes"] is None  # une colonne sans étiquettes n'en invente pas


def test_liste_des_profilés_montre_le_profilé_de_la_section():
    """Après « Charger l'exemple », la liste « Profilé du catalogue » doit pouvoir lire le profilé de la section (IPE 300)."""
    champs = [c for g in FORMULAIRES["beam"]["groupes"] for c in g["champs"]]
    profil = next(c for c in champs if c["id"] == "profil")
    assert profil["courant"] == {"champ": "section", "nom": "name", "famille": "family"}
    ex = appel("beam.exemple", {"nom": "isostatique"})["sortie"]
    assert ex["section"]["name"] == "IPE 300" and ex["section"]["family"] == ex["pfam"] == "IPE"
    assert ex["section"]["name"] in appel("profils", {"famille": ex["pfam"]})["sortie"]


def test_page_limites_les_verifications_independantes_sont_conformes():
    """La page Limites (site) lit le calcul « verifications » : JSON valide, tout conforme, page déclarée dans app.js."""
    r = appel("verifications")
    assert r["ok"], r.get("erreur")
    s = r["sortie"]
    assert s["resume"]["tout_ok"] and s["resume"]["total"] == len(s["lignes"]) >= 40
    assert all(x["ok"] and x["cible_txt"] and x["calculee_txt"] and x["reference"] for x in s["lignes"])
    assert sum(g["total"] for g in s["resume"]["groupes"]) == s["resume"]["total"]
    assert {x["genre"] for x in s["lignes"]} == {g["genre"] for g in s["resume"]["groupes"]}
    app = (DOCS / "app.js").read_text(encoding="utf-8")
    assert re.search(r'id: "limites"[^\n]*pont: "structures"[^\n]*verifications: true', app)
    assert "Vérifications indépendantes" in (DOCS / "js" / "textes.js").read_text(encoding="utf-8")


@pytest.mark.parametrize("ident", ["beam", "truss", "tra", "cis", "tor", "fle", "fla", "ten"])
def test_securite_inferieure_a_1_refusee(ident):
    """s < 1 admettrait une contrainte au-delà de la limite : le champ le refuse (min 1) et le calcul aussi."""
    f = FORMULAIRES[ident]
    (champ,) = [c for g in f["groupes"] for c in g["champs"] if c.get("securite")]
    assert champ["min"] == 1.0 and not champ["minExclu"]
    r = appel(ident, {**f["defaut"], "s": 0.5})
    assert not r["ok"] and "s = 0,5 refusé" in r["erreur"] and "au moins 1" in r["erreur"]
    assert appel(ident, {**f["defaut"], "s": 1.0})["ok"]  # s = 1 reste permis


def test_ajustements_reserve_iso_286_visible():
    """La page dit, comme LIMITES.md, que les tables ISO 286 ne sont pas recoupées avec le texte officiel."""
    note = FORMULAIRES["aju"]["note"]
    assert "non recoupées avec le texte officiel" in note and "za, zb, zc non recoupées" in note
    assert "Δ : correction" in note and "H7/g6 : alésage H" in note
    assert not re.search(r"(^|\s)(Source|Fatigue|Formules classiques|Exemples) ?:? ", note)  # pas repliée (docs/js/machine.js)
    numeros = [r["numero"] for r in json.loads((Path(__file__).resolve().parents[1] / "data" / "references.json").read_text(encoding="utf-8"))]
    assert {"ISO 286-1", "ISO 286-2", "ISO 281"} <= set(numeros)


def test_etude_d_un_autre_calcul_nomme_par_son_titre():
    """Le message de refus donne le titre du calcul d'origine, pas son identifiant interne (« eng »)."""
    f = json.loads(json.dumps(appel("machine.enregistrer", {"ident": "eng", "saisie": FORMULAIRES["eng"]["defaut"]})["sortie"]))
    texte = f["texte"] if isinstance(f, dict) and "texte" in f else f
    r = appel("machine.ouvrir", {"ident": "rlt", "texte": texte})
    assert not r["ok"] and "« Engrènement »" in r["erreur"] and "« eng »" not in r["erreur"]
    d = json.loads(texte)
    r = appel("machine.ouvrir", {"ident": "rlt", "texte": json.dumps({**d, "page": "xyz"})})
    assert not r["ok"] and "page inconnue" in r["erreur"]
