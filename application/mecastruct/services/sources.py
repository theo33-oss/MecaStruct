"""Sources des cours citées sous les pages de calcul : une seule rédaction, lue par le bureau et par le site.

La clé est l'identifiant du calcul (celui des pages de bureau et du pont web). Le détail bibliographique (établissement,
unité d'enseignement, année) est dans data/references.json, page « Références ».
"""

_ROULEMENTS = "cours « Calcul sur les roulements » (IUT de Bordeaux, GMP)"
_FILETS = ("filets ISO 68-1 et ISO 724 (table H7g6.fr, conforme aux formules d2 = d − 0,6495·P, D1 = d − 1,0825·P, "
           "d3 = d − 1,2269·P de l'ISO 724), section résistante As de l'ISO 898-1 (M10 : 58,0 mm², comme Shigley, tableau 8-1) "
           "et classes de qualité ISO 898-1 (2013), tableau 3, Rm et Re minimaux recoupés avec TR Fastenings (ISO 898-1)")
_ARRACHEMENT = ("arrachement des filets : aires cisaillées de FED-STD-H28/2B, reprises par le Machinery's "
                "Handbook (« Strength of screw threads », « Length of engagement ») et par E. M. Alexander, SAE 770420 (1977), "
                "base de la VDI 2230-1, § 5.5.5 ; facteurs C1 (dilatation de l'écrou), C2 et C3 (flexion des filets) de "
                "la VDI 2230-1, plafonnés à 1 (ISO/TR 16224:2012 définit les mêmes facteurs ; coefficients non recoupés "
                "par une seconde source consultable) ; kτ = τB/Rm : VDI 2230-1 (0,60 à 0,65 pour les vis, 0,8 acier "
                "de construction), 0,6 par défaut")

SOURCES: dict[str, str] = {
    "rlt": (
        f"Source : {_ROULEMENTS}, p. 11 à 19. L'exemple du cours (p. 19) prend Y = 1,31, borne de la table, et annonce "
        "L10 = 185,3 M tours : ce résultat est celui d'un roulement de C = 61,8 kN, pas de C = 35,8 kN (36,0 M tours). "
        "Le cours écrit aussi e = 0,0265 pour 0,2657 et Y = 1,59 pour 1,66 (p. 18) : coquilles du cours, ici e et Y sont "
        "interpolés correctement."
    ),
    "rlt_ens": f"Source : {_ROULEMENTS}, p. 12. La formule imprimée de l'ensemble iso-fiable contient une coquille (25000 au lieu de 15000).",
    "rlt_regle": "Source : cours « Liaison pivot par roulements » (R3.05 ICM S3, IUT de Bordeaux), p. 24 à 26.",
    "eng": (
        "Source : cours « Engrenages droits, relations » (IUT de Bordeaux), p. 14 à 26. Les efforts « Fn12 » et « F12 » du "
        "cours sont le Fr et le Fn de l'application."
    ),
    "trn": "Source : cours « Engrenages droits, relations » (IUT de Bordeaux), p. 12 et 17 ; exemple du train à trois étages p. 24.",
    "epi": (
        "Source : cours R4.05 ICM S4 « Train épicycloïdal » (IUT de Bordeaux), p. 12 à 19. La règle du haricot "
        "(Z1 + Z4)/n_sat entier ne vaut que pour le type I du cours (p. 14). Satellite double (Z21 ≠ Z22) : "
        "(Z4·Z21 + Z1·Z22)/(n_sat·pgcd(Z21, Z22)) entier (UTS, Program 60-1162, satellites identiques)."
    ),
    "frn": "Source : cours R5.05 ICM S5 « Frein – Embrayage » (IUT de Bordeaux), p. 8 à 10.",
    "emb": "Source : cours R5.05 ICM S5 « Frein – Embrayage » (IUT de Bordeaux), p. 15 à 20.",
    "mot": (
        "Source : cours « Chaînes de transmission de puissance » (ICM S4, IUT de Bordeaux), p. 17 et 18 : "
        "accélération de 0,5 s (vmax/γmax) ; la durée du régime établi (4,32 s) est déduite pour retrouver 61 N·m."
    ),
    "fre": (
        "Source : « Abaque de frettage » (cours ICM, IUT de Bordeaux) et classeur NF E22-620 de l'auteur. Pour la "
        "rugosité, le cours retire 4(Ra arbre + Ra alésage), soit 6,4 µm pour Ra 0,8 et 12,8 µm pour Ra 1,6, la norme 5 "
        "et 10 µm (valeurs conseillées). Arbre plein : l'abaque donne σ équivalente = p ; l'application garde 2p pour "
        "le coefficient de sécurité (classeur, prudent)."
    ),
    "fil": (
        f"Sources : {_FILETS} ; {_ARRACHEMENT} ; précharge FM,zul et couple MA = F·(0,16·P + 0,58·μG·d2 + μK·DKm/2) : "
        "VDI 2230-1 (2015) et ISO 16047 (relation couple-tension), recoupés avec le tableau de Pfeiffer Vacuum (M10 8.8, "
        "μ = 0,12 : 29,6 kN, 48 N·m) et la documentation Beckhoff (μ = 0,10 : 42,5 N·m) ; flambement : page Flambage "
        "(Euler, Rankine). Limite : aires aux diamètres de base, sans les tolérances 6g/6H."
    ),
    "eff": (
        f"Sources : {_FILETS} ; {_ARRACHEMENT} ; couple T = K·F·d : Shigley, Mechanical Engineering "
        "Design, chapitre 8 (Bolt torque and bolt tension, tableau 8-15 pour K : 0,30 noire, 0,20 zinguée, 0,18 "
        "lubrifiée, 0,16 cadmiée), mêmes valeurs dans le Machinery's Handbook, et ISO 16047 (coefficient de couple K). "
        "K dépend fortement de la lubrification : à mesurer ou à prendre chez le fabricant."
    ),
    "arr": (
        "Sources : EN 1993-1-8 (2005), tableau 3.4 (Ft,Rd = k2·fub·As/γM2, Bp,Rd = 0,6·π·dm·tp·fu/γM2) et tableau 3.1 "
        f"(fub, fyb nominales, classes 4.6 à 10.9 : 9.8 et 12.9 signalées hors Eurocode), γM2 du tableau 2.1 (1,25 "
        f"recommandé) ; {_ARRACHEMENT}. Arrachement des filets et vis comprimée : hors Eurocode, γM2 appliqué par "
        "analogie. Ancrages dans le béton (EN 1992-4) et inserts filetés non traités."
    ),
    "ser": (
        "Sources : DIN 7190-1 (2017, Pressverbände) et Shigley, Mechanical Engineering Design, chapitre 3 (Press and shrink fits : pression de "
        "contact p = δ/(K·d) des tubes épais de Lamé, effort axial F = μ·p·π·d·L) ; Roloff/Matek, Maschinenelemente, "
        "chapitre des assemblages serrés ; lissage et tolérances : page Frettage (NF E22-620, ISO 286). Coefficients μ : "
        "ordres de grandeur à confirmer par essai. Sertissage par déformation (bague roulée, embout serti) : aucune "
        "formule générale trouvée, saisir la pression de contact mesurée."
    ),
    "ten": (
        "Source : cours Continuum Mechanics (Université de Bordeaux, 2025), lectures 4 et 9. L'invariant I2 de "
        "l'application est la somme des mineurs principaux, de signe opposé au I2 du cours (lecture 4, diapo 14) : les "
        "contraintes principales sont identiques."
    ),
    "hoo": (
        "Source : cours Continuum Mechanics (Université de Bordeaux, 2025), lecture 6. Ordre des cisaillements de la "
        "matrice : xx, yy, zz, yz, xz, xy ; le cours range 11, 22, 33, 12, 13, 23 (diapos 18-19), donc son C44 est la "
        "case xy ici. Jauges et rosettes : formules classiques de l'extensométrie, sans cours de référence."
    ),
    "jau": "Formules classiques de l'extensométrie (jauge de Bridgman, pont de Wheatstone, rosettes) : aucun cours du dossier de référence ne les traite.",
    "beam": (
        "Fatigue : cours Éléments de dimensionnement en fatigue (M2 Génie mécanique, Université de Bordeaux), "
        "p. 44, 52 à 63 et 95 (Goodman, σD, Kf)."
    ),
}


# Clé d'un dossier de validation (onglet d'un projet, ou type de calcul de machine_validation) → identifiant du calcul.
IDENT_DE_CLE = {"Sec": "sec", "Beam": "beam", "Tr": "truss", "Tra": "tra", "Cis": "cis", "Tor": "tor", "Fle": "fle",
                "Fla": "fla", "Ten": "ten", "Hoo": "hoo", "Jau": "jau",
                "bearing": "rlt", "bearingSet": "rlt_ens", "gearMesh": "eng", "gearTrain": "trn", "planetary": "epi",
                "brake": "frn", "clutch": "emb", "motor": "mot"}  # fmt: skip


def source(ident: str) -> str:
    """Phrase de source du calcul `ident` (texte vide s'il n'y en a pas)."""
    return SOURCES.get(ident, "")


def avec_sources(formulaires: dict) -> dict:
    """Ajoute la source de chaque calcul à la note de son formulaire, et ses sources en ligne (clé `sources_web`) s'il
    en a (pont web) ; renvoie le même dictionnaire."""
    for ident, f in formulaires.items():
        if source(ident):
            f["note"] = (f.get("note", "") + " " + source(ident)).strip()
        web = sources_web(ident)
        if web:
            f["sources_web"] = web
    return formulaires


# Sources en ligne (data/sources_web.json, fusionné par tools/fusionner_sources_web.py) : liens que chacun peut ouvrir
# pour recouper le calcul. Pages sans formulaire : « conv » (Convertisseur), « base_materiaux » et « base_profiles ».
IDENTS_SANS_FORMULAIRE = ("conv", "base_materiaux", "base_profiles")
NIVEAUX = {"recoupe_2_sources": "Recoupé par 2 sources", "une_seule": "Une seule source", "non_recoupe": "Non recoupé"}
ACCES = {"libre": "accès libre", "payant": "accès payant", "partiel": "accès partiel"}


def _sources_web_json() -> dict:
    from mecastruct.core.utils import _read_json_cached  # lu une fois (cache), jamais modifié ici

    try:
        return _read_json_cached("sources_web.json")
    except FileNotFoundError:
        return {}


def sources_web(ident: str) -> dict | None:
    """Sources en ligne du calcul `ident` : {sources, niveau, remarque, verifie_le}, ou None s'il n'en a pas.

    Copie neuve à chaque appel : le formulaire peut la garder sans toucher au cache."""
    d = _sources_web_json()
    e = (d.get("calculs") or {}).get(ident)
    if not e or not (e.get("sources") or e.get("remarque")):
        return None
    return {"sources": [dict(s) for s in e.get("sources", [])], "niveau": e.get("niveau", "non_recoupe"),
            "remarque": e.get("remarque", ""), "verifie_le": d.get("verifie_le", "")}  # fmt: skip


def lignes_sources_web(ident: str) -> list[str]:
    """Sources en ligne en lignes de texte « titre — URL » (bloc-notes), précédées du niveau ; liste vide sinon."""
    w = sources_web(ident)
    if not w:
        return []
    tete = f"Sources en ligne pour valider ({NIVEAUX.get(w['niveau'], w['niveau']).lower()}"
    tete += f", vérifié le {w['verifie_le']}) :" if w["verifie_le"] else ") :"
    lignes = [tete] + [f"- {s['titre']} — {s['url']}" for s in w["sources"]]
    if w["remarque"]:
        lignes.append(f"Remarque : {w['remarque']}")
    return lignes
