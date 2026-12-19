"""Pont de la page « Filetage et sertissage » (famille Liaisons et guidages) : formulaires et calculs.

Quatre onglets, sous traction ou compression : Filetage (vis et taraudage), Effort voulu (dimensionnement inverse),
Arrachage (Eurocode 3 et filets) et Sertissage (emmanchement serré). Calcul : services/assemblages.py.
"""

from mecastruct.core import axial_joints as aj
from mecastruct.core import fits
from mecastruct.core.shrink_fit import LETTRES_SERRAGE
from mecastruct.pont import exports
from mecastruct.pont.formulaire import case, groupe, liste, nb
from mecastruct.pont.machines import sortie
from mecastruct.pont.noyau import calcul, dm, formulaires_de
from mecastruct.services import assemblages as asm
from mecastruct.services.sources import avec_sources


def si(champ, ident, *valeurs):
    """Champ affiché seulement si le champ `ident` vaut l'une des `valeurs` (comme pont/structures.py)."""
    return {**champ, "si": {"id": ident, "valeurs": list(valeurs)}}


def _etiquette(nom: str, v: dict) -> str:
    pas = f"{v['P']:g}".replace(".", ",")
    return f"M{v['d']:g} × {pas} (pas fin)" if v["fin"] else f"M{v['d']:g} (pas gros {pas})"


_AIDE_KTAU = ("Résistance au cisaillement des filets rapportée à Rm (τB/Rm). 0,6 est prudent pour les aciers : la VDI 2230 "
              "donne 0,65 (8.8), 0,62 (10.9), 0,60 (12.9) et 0,8 pour un acier de construction. À confirmer pour "
              "l'aluminium et les fontes.")  # fmt: skip


def _sd():
    return nb("sd", "Écrou : rapport s/d (0 = taraudage dans une pièce massive)", "", 0.0,
              aide="s : largeur sur plats de l'écrou (ou son diamètre extérieur). Écrou hexagonal ISO 4032 : s/d ≈ 1,6 "
                   "en M10, 1,5 de M12 à M36. Sert au facteur de dilatation C1 de la VDI 2230 (s/d ≥ 1,4).")  # fmt: skip


def _sens():
    return liste("sens", "Sens de l'effort", aj.SENS, "Traction : l'effort tire sur la vis ou l'arbre. Compression : il pousse.",
                 etiquettes=["Traction", "Compression"])  # fmt: skip


def _flambement(seulement_en_compression=True):
    champs = (nb("Lf", "Longueur libre comprimée Lf (0 = sans flambement)", "mm", 0.0,
                 aide="Longueur de la partie comprimée hors de l'écrou ou du moyeu."),
              liste("condition", "Conditions aux limites", [c for c, _, _ in aj.CONDITIONS],
                    etiquettes=[f"{lib} (L'/L = {k})" for _, lib, k in aj.CONDITIONS]))  # fmt: skip
    if seulement_en_compression:
        champs = tuple(si(c, "sens", "compression") for c in champs)
    return groupe("Flambement (Euler, Rankine, page Flambage)", *champs, ouvert=False)


def _formulaires() -> dict:
    noms = dm().listMaterials()
    filets = aj.threads()
    noms_filets, etiquettes = list(filets), [_etiquette(n, v) for n, v in filets.items()]
    gros = [n for n, v in filets.items() if not v["fin"]]
    vis = (
        liste("filetage", "Filetage", noms_filets, "Métrique ISO, pas gros ou fin (ISO 68-1, ISO 724).", etiquettes),
        liste("classe", "Classe de qualité (ISO 898-1)", list(aj.CLASSES), "Rm et Re minimaux de l'ISO 898-1."),
    )
    return {
        "fil": {
            "titre": "Filetage",
            "defaut": asm.defaultScrewInput(),
            "apercu": True,
            "groupes": [
                groupe(
                    "Effort",
                    _sens(),
                    nb("F", "Effort axial F", "N", 0.0, exclu=True),
                    nb("s", "Coefficient de sécurité s", "", 1.0),
                ),
                groupe("Vis", *vis),
                groupe(
                    "Taraudage ou écrou",
                    nb("Le", "Longueur en prise Le", "mm", 0.0, exclu=True),
                    liste("matTar", "Matériau du taraudage", noms),
                    nb("ktau", "Rapport de résistance au cisaillement des filets kτ", "", 0.1, 1.5, _AIDE_KTAU),
                    _sd(),
                ),
                groupe(
                    "Serrage (VDI 2230)",
                    nb("muG", "Frottement dans les filets μG", "", 0.0, 1.0, "Acier légèrement huilé : 0,10 à 0,16."),
                    nb("muK", "Frottement sous tête μK", "", 0.0, 1.0),
                    nb("dw", "Diamètre extérieur d'appui de la tête dw", "mm", 0.0, exclu=True),
                    nb("dh", "Diamètre du trou de passage dh", "mm", 0.0),
                    nb("nu", "Utilisation de Re au montage ν", "", 0.1, 1.0, "VDI 2230 : 0,9 en général."),
                    ouvert=False,
                ),
                _flambement(),
            ],
            "note": "Arrachement des filets : aires aux diamètres de base (sans tolérances 6g/6H, un peu optimiste), "
            "facteurs C1 (écrou) et C2, C3 (flexion des filets) de la VDI 2230 plafonnés à 1. Le est la longueur de "
            "filets complets en prise : retirer les chanfreins. Précharge et couple : VDI 2230-1, à recouper avec les "
            "tableaux du fabricant.",
        },
        "eff": {
            "titre": "Effort voulu",
            "defaut": asm.defaultTargetInput(),
            "apercu": True,
            "groupes": [
                groupe(
                    "Effort à tenir",
                    _sens(),
                    nb("F", "Effort voulu F", "N", 0.0, exclu=True),
                    nb("s", "Coefficient de sécurité s", "", 1.0),
                ),
                groupe(
                    "Vis et taraudage",
                    liste("classe", "Classe de qualité (ISO 898-1)", list(aj.CLASSES)),
                    liste("matTar", "Matériau du taraudage", noms),
                    nb("ktau", "Rapport de résistance au cisaillement des filets kτ", "", 0.1, 1.5, _AIDE_KTAU),
                    _sd(),
                    nb(
                        "K",
                        "Coefficient de couple K (T = K·F·d)",
                        "",
                        0.05,
                        0.5,
                        "Vis en acier (Shigley, tableau 8-15 ; Machinery's Handbook) : 0,30 noire non revêtue, 0,20 zinguée "
                        "(valeur à prendre si l'état n'est pas connu), 0,18 lubrifiée, 0,16 cadmiée.",
                    ),
                ),
                _flambement(),
            ],
            "note": f"Vis cherchées de {gros[0]} à {gros[-1]}, pas gros. Longueur en prise conseillée : la plus grande de "
            "celle qui tient s·F et de celle qui fait casser la vis avant ses filets.",
        },
        "arr": {
            "titre": "Arrachage",
            "defaut": asm.defaultPullOutInput(),
            "apercu": True,
            "groupes": [
                groupe(
                    "Effort de calcul",
                    _sens(),
                    nb("FEd", "Effort de calcul FEd", "N", 0.0, exclu=True),
                    nb(
                        "gM2",
                        "Coefficient partiel γM2",
                        "",
                        1.0,
                        aide="EN 1993-1-8 : 1,25 (valeur recommandée, voir l'annexe nationale).",
                    ),
                ),
                groupe("Vis", *vis, case("fraisee", "Tête fraisée (k2 = 0,63)")),
                groupe(
                    "Pièce sous la tête ou l'écrou (traction)",
                    *[
                        si(c, "sens", "traction")
                        for c in (
                            nb("tp", "Épaisseur tp", "mm", 0.0, exclu=True),
                            liste("matPiece", "Matériau de la pièce (fu = Rm)", noms),
                            nb(
                                "dm",
                                "Diamètre moyen de la tête dm",
                                "mm",
                                0.0,
                                exclu=True,
                                aide="Moyenne des cotes sur angles et sur plats de la tête ou de l'écrou (la plus petite des deux).",
                            ),
                        )
                    ],
                ),
                groupe(
                    "Taraudage",
                    nb("Le", "Longueur en prise Le", "mm", 0.0, exclu=True),
                    liste("matTar", "Matériau du taraudage", noms),
                    nb("ktau", "Rapport de résistance au cisaillement des filets kτ", "", 0.1, 1.5, _AIDE_KTAU),
                    _sd(),
                ),
                _flambement(),
            ],
            "note": "Ft,Rd et Bp,Rd : EN 1993-1-8, tableau 3.4, valeurs nominales fub et fyb de la classe. Arrachement des "
            "filets et vis comprimée : hors Eurocode, γM2 appliqué par analogie. Ancrages dans le béton (EN 1992-4) "
            "non traités.",
        },
        "ser": {
            "titre": "Sertissage",
            "defaut": asm.defaultPressInput(),
            "apercu": True,
            "groupes": [
                groupe(
                    "Effort axial à retenir",
                    _sens(),
                    nb("F", "Effort axial F", "N", 0.0, exclu=True),
                    nb("s", "Coefficient de sécurité s", "", 1.0),
                    nb(
                        "mua",
                        "Coefficient d'adhérence μa (retenue)",
                        "",
                        0.01,
                        1.0,
                        "Acier sur acier sec : 0,1 à 0,15 (DIN 7190).",
                    ),
                    nb(
                        "mue",
                        "Coefficient de frottement μe (emmanchement)",
                        "",
                        0.01,
                        1.0,
                        "Glissement pendant l'emmanchement, souvent un peu plus bas si lubrifié.",
                    ),
                ),
                groupe(
                    "Géométrie",
                    nb("d", "Diamètre du contact d", "mm", 0.0, exclu=True),
                    nb("di", "Diamètre intérieur de l'arbre (0 = plein)", "mm", 0.0),
                    nb("D", "Diamètre extérieur du moyeu D", "mm", 0.0, exclu=True),
                    nb("L", "Longueur en contact L", "mm", 0.0, exclu=True),
                ),
                groupe(
                    "Matériaux",
                    liste("matArbre", "Matériau de l'arbre", noms),
                    liste("matMoyeu", "Matériau du moyeu", noms),
                ),
                groupe(
                    "Serrage",
                    liste("qm", "Qualité alésage (H)", fits.QUALITES),
                    liste("arbre", "Arbre", LETTRES_SERRAGE),
                    liste("qa", "Qualité arbre", fits.QUALITES),
                    nb("lissage", "Lissage (perte de serrage)", "µm", 0.0),
                    nb(
                        "p0",
                        "Pression de contact imposée (0 = calculée)",
                        "MPa",
                        0.0,
                        aide="Pour une pièce sertie par déformation dont la pression résiduelle est connue (mesure, essai).",
                    ),
                ),
                _flambement(seulement_en_compression=False),
            ],
            "note": "Sertissage traité comme un assemblage serré cylindrique : pression de Lamé, retenue par adhérence. Un "
            "sertissage par déformation (bague roulée, embout serti) n'a pas de formule générale : saisir sa pression "
            "de contact mesurée. Flambement : arbre poussé par l'effort d'emmanchement.",
        },
    }


formulaires_de(lambda: exports.marquer(avec_sources(_formulaires())))


@calcul("fil")
def filetage(s):
    return sortie(asm.computeScrew(s, dm()), None, "fil", s)


@calcul("fil.apercu")
def filetageApercu(s):
    from mecastruct.plots import assemblage_schemas as sch  # plotly : chargé quand le schéma sert

    return sch.filetage(s)


@calcul("eff")
def effortVoulu(s):
    return sortie(asm.computeTarget(s, dm()), None, "eff", s)


@calcul("eff.apercu")
def effortVouluApercu(s):
    from mecastruct.plots import assemblage_schemas as sch

    return sch.effortVoulu(asm.computeTarget(s, dm())["result"], s)


@calcul("arr")
def arrachage(s):
    return sortie(asm.computePullOut(s, dm()), None, "arr", s)


@calcul("arr.apercu")
def arrachageApercu(s):
    from mecastruct.plots import assemblage_schemas as sch

    return sch.arrachage(s)


@calcul("ser")
def sertissage(s):
    return sortie(asm.computePress(s, dm()), None, "ser", s)


@calcul("ser.apercu")
def sertissageApercu(s):
    from mecastruct.plots import assemblage_schemas as sch

    return sch.sertissage(asm.computePress(s, dm())["result"], s)


for _ident in ("fil", "eff", "arr", "ser"):
    exports.declarer(_ident)
