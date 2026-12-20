"""Fusionne les sources en ligne trouvées par groupe de pages dans application/data/sources_web.json.

Entrée : un dossier de notes (par défaut .claude/notes/sources_web/), un fichier JSON par groupe (structures,
sollicitations, filetage, liaisons, transmission, donnees…), chacun au format
    {"groupe": "...", "verifie_le": "AAAA-MM-JJ", "calculs": {"<ident>": {"sources": [...], "niveau": "...", "remarque": "..."}}}
(la clé « calculs » peut manquer : les autres clés du fichier sont alors les identifiants ; « groupe » peut aussi être
posé dans chaque calcul). Une source : {"titre", "editeur", "url", "acces", "passage", "confirme", "ecart"}.

Refusé : une adresse qui n'est pas en https, une source sans passage ou sans ce qu'elle confirme, une source sans titre,
un accès autre que libre/payant/partiel, un niveau inconnu, un identifiant de calcul déjà vu dans un autre fichier
(rien n'est écrit), un identifiant qui n'est pas un calcul du site. Une adresse en double dans un même calcul n'est
gardée qu'une fois. Les fichiers de notes ne sont jamais modifiés.

Sortie : application/data/sources_web.json ({"verifie_le", "calculs"}, calculs triés), « verifie_le » = la date la plus
récente des notes (aujourd'hui si aucune). Code de sortie 0 si tout est accepté, 1 si quelque chose est refusé (le reste
est écrit), 2 si un identifiant est en double (rien n'est écrit).

Usage (depuis application/) : python tools/fusionner_sources_web.py [dossier_notes] [--sortie fichier.json] [--sans-pont]
Ensuite : python construire_web.py (le JSON part dans le zip du site).
"""

import argparse
import datetime as dt
import json
import re
import sys
from pathlib import Path

APPLI = Path(__file__).resolve().parents[1]
RACINE = APPLI.parent
NOTES = RACINE / ".claude" / "notes" / "sources_web"
SORTIE = APPLI / "data" / "sources_web.json"
NIVEAUX = ("recoupe_2_sources", "une_seule", "non_recoupe")
ACCES = {"libre": "libre", "gratuit": "libre", "ouvert": "libre", "payant": "payant", "partiel": "partiel", "extrait": "partiel"}
CHAMPS = ("titre", "editeur", "url", "acces", "passage", "confirme", "ecart")
DATE = re.compile(r"^\d{4}-\d{2}-\d{2}$")


def idents_du_site() -> set[str] | None:
    """Identifiants des calculs du site (formulaires du pont, plus les pages sans formulaire) ; None si le pont manque."""
    sys.path.insert(0, str(APPLI))
    try:
        from mecastruct.pont import noyau
        from mecastruct.services.sources import IDENTS_SANS_FORMULAIRE

        noyau.tous_formulaires()
        noyau.charger("structures")
        return set(noyau.tous_formulaires()) | set(IDENTS_SANS_FORMULAIRE)
    except Exception as e:  # noqa: BLE001 : sans le pont (bibliothèques absentes), le contrôle des identifiants est sauté
        print(f"Attention : identifiants non contrôlés (pont non chargé : {e}).")
        return None


def _calculs_du_fichier(d: dict) -> dict:
    if isinstance(d.get("calculs"), dict):
        return d["calculs"]
    return {k: v for k, v in d.items() if k not in ("groupe", "verifie_le") and isinstance(v, dict)}


def nettoyer_source(s: dict, ou: str, refus: list[str]) -> dict | None:
    """Source au format final (champs texte, accès normalisé), ou None si elle est refusée (motif ajouté à `refus`)."""
    if not isinstance(s, dict):
        refus.append(f"{ou} : source qui n'est pas un objet")
        return None
    t = {k: " ".join(str(s.get(k) or "").split()) for k in CHAMPS}
    if not t["url"].startswith("https://") or any(c in t["url"] for c in ' "<>'):
        refus.append(f"{ou} : adresse refusée (https seulement) : {t['url'] or '(vide)'}")
        return None
    if not t["titre"]:
        refus.append(f"{ou} : source sans titre : {t['url']}")
        return None
    if not t["passage"] or not t["confirme"]:
        refus.append(f"{ou} : source sans passage précis ou sans ce qu'elle confirme : {t['url']}")
        return None
    acces = ACCES.get(t["acces"].lower().removeprefix("accès ").strip())
    if not acces:
        refus.append(f"{ou} : accès « {t['acces']} » inconnu (libre, payant ou partiel) : {t['url']}")
        return None
    t["acces"] = acces
    return t


def fusionner(dossier: Path, idents: set[str] | None) -> tuple[dict, list[str], list[str]]:
    """(données fusionnées, motifs de refus, identifiants en double)."""
    calculs, origine, refus, doublons, dates = {}, {}, [], [], []
    for fichier in sorted(dossier.glob("*.json")):
        try:
            d = json.loads(fichier.read_text(encoding="utf-8"))
        except (OSError, ValueError) as e:
            refus.append(f"{fichier.name} : illisible ({e})")
            continue
        if not isinstance(d, dict):
            refus.append(f"{fichier.name} : le fichier doit contenir un objet JSON")
            continue
        if DATE.match(str(d.get("verifie_le", ""))):
            dates.append(d["verifie_le"])
        for ident, e in _calculs_du_fichier(d).items():
            ou = f"{fichier.name} / {ident}"
            if ident in calculs:
                doublons.append(f"{ident} : dans {origine[ident]} et dans {fichier.name}")
                continue
            if idents is not None and ident not in idents:
                refus.append(f"{ou} : identifiant inconnu du site")
                continue
            if not isinstance(e, dict):
                refus.append(f"{ou} : le calcul doit être un objet")
                continue
            sources, vues = [], set()
            for s in e.get("sources") or []:
                t = nettoyer_source(s, ou, refus)
                if t and t["url"] not in vues:
                    vues.add(t["url"])
                    sources.append(t)
            niveau = e.get("niveau") or ("recoupe_2_sources" if len(sources) >= 2 else "une_seule" if sources else "non_recoupe")
            if niveau not in NIVEAUX:
                refus.append(f"{ou} : niveau « {niveau} » inconnu ({', '.join(NIVEAUX)})")
                continue
            remarque = " ".join(str(e.get("remarque") or "").split())
            if not sources and not remarque:
                refus.append(f"{ou} : aucune source acceptée ni remarque : calcul ignoré")
                continue
            calculs[ident] = {"sources": sources, "niveau": niveau, "remarque": remarque}
            origine[ident] = fichier.name
    verifie = max(dates) if dates else dt.date.today().isoformat()
    return {"verifie_le": verifie, "calculs": dict(sorted(calculs.items()))}, refus, doublons


def main(argv: list[str] | None = None) -> int:
    p = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    p.add_argument("dossier", nargs="?", type=Path, default=NOTES, help="dossier des notes par groupe")
    p.add_argument("--sortie", type=Path, default=SORTIE, help="fichier JSON écrit")
    p.add_argument("--sans-pont", action="store_true", help="ne pas contrôler les identifiants avec le pont")
    a = p.parse_args(argv)
    idents = None if a.sans_pont else idents_du_site()
    donnees, refus, doublons = fusionner(a.dossier, idents) if a.dossier.is_dir() else ({"verifie_le": dt.date.today().isoformat(), "calculs": {}}, [], [])
    if doublons:
        print("Identifiants en double, rien n'est écrit :", *doublons, sep="\n  ")
        return 2
    a.sortie.write_text(json.dumps(donnees, ensure_ascii=False, indent=1) + "\n", encoding="utf-8", newline="\n")
    n = sum(len(e["sources"]) for e in donnees["calculs"].values())
    print(f"{a.sortie.name} : {len(donnees['calculs'])} calculs, {n} sources, vérifié le {donnees['verifie_le']}")
    for r in refus:
        print("Refusé :", r)
    return 1 if refus else 0


if __name__ == "__main__":
    sys.exit(main())
