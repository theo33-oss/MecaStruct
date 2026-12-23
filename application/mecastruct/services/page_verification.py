"""Page publique docs/verification.html : les vérifications de services/verifications.py en HTML statique.

Fonction pure (aucune lecture ni écriture de fichier), appelée par construire_web.py. La page se lit sans JavaScript ni
Pyodide et ne charge aucune ressource externe. Sa sortie est la même d'une machine à l'autre : aucune date, et les
nombres sont arrondis avant d'être mis en forme (le dernier chiffre d'un calcul flottant change selon la machine).
"""

from __future__ import annotations

from html import escape

from mecastruct.services.verifications_base import GENRES, formater, formater_ecart

DEPOT = "https://github.com/theo33-oss/MecaStruct"
ADRESSE = "https://theo33-oss.github.io/MecaStruct/verification.html"

# ce que vaut chaque genre de preuve (dit sur la page, sous le titre du genre)
PORTEES = {
    "formule": "La valeur attendue vient d'une formule de manuel, réécrite à part du moteur mais dans le même projet. "
    "Ces cas prouvent que le moteur applique bien la formule, pas que la formule convient à votre problème.",
    "cours": "La valeur attendue vient d'un document de cours (cours, TD ou devoir), recopié à la main : résultat écrit "
    "dans le document, ou sa formule appliquée aux données. La référence est extérieure au code, mais ne vaut que pour "
    "ces données et à la précision du document. Ces documents (cours universitaires, notes de TD) ne sont pas publiés "
    "ici : la page est citée, mais vous ne pouvez pas la consulter.",
    "mesure": "La valeur attendue vient d'un essai de TP ou d'une lecture d'abaque. La tolérance couvre l'incertitude de "
    "la mesure ou de la lecture : la comparaison est moins fine et ne vaut que pour le cas étudié.",
    "norme": "La valeur attendue vient d'un tableau de norme, saisie à la main. Le cas prouve l'accord avec cette saisie, "
    "pas avec le texte officiel, à vérifier chez l'éditeur.",
}

METHODE = (
    "Chaque cas appelle le moteur de calcul de MecaStruct et compare son résultat à une valeur de référence.",
    "L'écart est relatif ; un cas est conforme quand il ne dépasse pas la tolérance indiquée sur sa ligne.",
    "Les cas sont choisis par le projet ; hors formules, la tolérance suit la précision de la référence et sa "
    "justification est écrite sur la ligne.",
    "Ces cas ne couvrent pas tous les calculs ni toutes les saisies possibles : vos résultats restent à vérifier.",
)

# mêmes couleurs que docs/style.css (thème clair, puis sombre) : tests/test_page_verification.py compare les valeurs
CLAIR = {
    "fond": "#F6F4FA", "carte": "#FFFFFF", "encre": "#2A1B4A", "discret": "#5E5577", "bord": "#C9C1E0",
    "bord-fort": "#5C4B99", "accent": "#5C4B99", "bandeau": "#3D246C", "alt": "#F1EEF8", "lien": "#4A3A8C",
    "ok-fond": "#D3F2DC", "ok-texte": "#0B3D1A", "err-fond": "#FFD3D3", "err-texte": "#6B0A12",
}  # fmt: skip
SOMBRE = {
    "fond": "#0F0C18", "carte": "#1A1626", "encre": "#EDE6F7", "discret": "#B7ABD8", "bord": "#3A3254",
    "bord-fort": "#9F91CC", "accent": "#7A68C0", "bandeau": "#2C2348", "alt": "#211C30", "lien": "#C8BDF0",
    "ok-fond": "#123522", "ok-texte": "#BFEBCC", "err-fond": "#431419", "err-texte": "#FFCBCF",
}  # fmt: skip

_REGLES = """* { box-sizing: border-box; }
body { margin: 0; padding: 0 16px 32px; background: var(--fond); color: var(--encre); font: 16px/1.5 "Segoe UI", system-ui, -apple-system, sans-serif; overflow-wrap: break-word; }
header, main, footer { max-width: 1200px; margin-left: auto; margin-right: auto; }
a { color: var(--lien); }
:focus-visible { outline: 3px solid var(--accent); outline-offset: 2px; }
.marque { display: inline-flex; align-items: center; gap: 10px; padding: 12px 0 0; text-decoration: none; color: var(--encre); font-weight: 700; font-size: 1.2rem; }
h1 { font-size: 1.8rem; margin: 20px 0 4px; line-height: 1.25; }
h2 { font-size: 1.25rem; margin: 28px 0 8px; padding: 2px 0 4px 10px; border-left: 4px solid var(--accent); border-bottom: 2px solid var(--bord-fort); }
h3 { font-size: 1.05rem; margin: 18px 0 6px; }
p { max-width: 90ch; }
.legende { display: block; font-size: .85rem; color: var(--discret); }
.bilan { display: inline-block; margin: 8px 0; padding: 8px 16px; border-radius: 6px; font-size: 1.15rem; font-weight: 700; }
.succes { background: var(--ok-fond); color: var(--ok-texte); }
.erreur { background: var(--err-fond); color: var(--err-texte); }
.liens { padding-left: 20px; }
.liens a, footer a { display: inline-block; min-height: 24px; line-height: 24px; }
code { background: var(--alt); padding: 1px 5px; border-radius: 4px; overflow-wrap: anywhere; }
.defile { overflow-x: auto; }
table { border-collapse: collapse; width: 100%; background: var(--carte); font-size: .9rem; }
th { text-align: left; vertical-align: top; }
thead th { background: var(--bandeau); color: #FFFFFF; padding: 6px 8px; font-weight: 600; }
td, tbody th { padding: 6px 8px; border-bottom: 1px solid var(--bord); vertical-align: top; }
tbody th { font-weight: 400; }
tbody tr:nth-child(even) { background: var(--alt); }
.num { text-align: right; font-variant-numeric: tabular-nums; }
.valeur { white-space: nowrap; }
td.verdict { font-weight: 600; white-space: nowrap; }
.cas { table-layout: fixed; }
.cas col.c1 { width: 24%; }
.cas col.c2 { width: 26%; }
.cas col.c3, .cas col.c4 { width: 12%; }
.cas col.c5 { width: 15%; }
.cas col.c6 { width: 11%; }
.cas .valeur { white-space: normal; }
footer { margin-top: 40px; border-top: 1px solid var(--bord); padding-top: 8px; font-size: .9rem; }
/* écran étroit : chaque cas devient une carte, le nom de la colonne devant sa valeur */
@media (max-width: 800px) {
  .cas, .cas tbody, .cas tr, .cas th, .cas td { display: block; width: auto; }
  .cas { background: transparent; }
  .cas colgroup { display: none; }
  .cas thead { position: absolute; left: -9999px; }
  .cas tbody tr { background: var(--carte); border: 1px solid var(--bord); border-radius: 8px; margin: 0 0 10px; overflow: hidden; }
  .cas td, .cas tbody th { text-align: left; }
  .cas td::before { display: block; font-size: .75rem; font-weight: 600; color: var(--discret); text-transform: uppercase; letter-spacing: .03em; }
  .cas td:nth-of-type(1)::before { content: "Source"; }
  .cas td:nth-of-type(2)::before { content: "Valeur attendue"; }
  .cas td:nth-of-type(3)::before { content: "Valeur calculée"; }
  .cas td:nth-of-type(4)::before { content: "Écart"; }
  .cas td.verdict { border-bottom: 0; white-space: normal; }
  .cas td.verdict::before { content: none; }
}
@media (max-width: 640px) { h1 { font-size: 1.45rem; } }
"""


def _variables(couleurs: dict[str, str]) -> str:
    return " ".join(f"--{nom}: {valeur};" for nom, valeur in couleurs.items())


def _style() -> str:
    return (
        f":root {{ color-scheme: light dark; {_variables(CLAIR)} }}\n"
        f"@media (prefers-color-scheme: dark) {{ :root {{ {_variables(SOMBRE)} }} }}\n"
        f"{_REGLES}"
    )


def grouper(lignes: list[dict]) -> list[tuple[str, list[tuple[str, list[dict]]]]]:
    """[(genre, [(page, lignes)])] : genres dans l'ordre de GENRES, pages dans leur ordre d'apparition."""
    arbre: dict[str, dict[str, list[dict]]] = {genre: {} for genre in GENRES}
    for x in lignes:
        arbre.setdefault(x["genre"], {}).setdefault(x["page"], []).append(x)
    return [(genre, list(pages.items())) for genre, pages in arbre.items() if pages]


def _ecart(ecart: float) -> str:
    """Écart arrondi avant mise en forme : même texte sur toutes les machines."""
    return formater_ecart(float(f"{ecart:.6g}"))


def _valeur(x: dict, cle: str) -> str:
    v = x[cle]
    if x["valeur_cible"] == 0 and v != 0 and abs(v) <= x["tolerance"]:
        return "≈ 0"  # reste d'arrondi autour de zéro : ses chiffres changent d'une machine à l'autre
    return formater(float(f"{v:.12g}"))


def _legende(texte: str) -> str:
    return f'<span class="legende">{escape(texte)}</span>' if texte else ""


def _rangee(x: dict) -> str:
    unite = escape(x["unite"])
    verdict = ("succes", "✓ conforme") if x["ok"] else ("erreur", "✗ hors tolérance")
    return (
        f'<tr id="cas-{escape(x["id"])}">\n'
        f'<th scope="row"><strong>{escape(x["titre"])}</strong>{_legende(x["donnees"])}{_legende(x["erreur"])}</th>\n'
        f"<td>{escape(x['reference'])}{_legende(x['formule'])}</td>\n"
        f'<td class="num"><span class="valeur">{_valeur(x, "valeur_cible")} {unite}</span></td>\n'
        f'<td class="num"><span class="valeur">{_valeur(x, "valeur_calculee")} {unite}</span></td>\n'
        f'<td><span class="valeur">{_ecart(x["ecart"])}</span>{_legende("tolérance : " + x["tolerance_txt"])}'
        f"{_legende(x['justification'])}</td>\n"
        f'<td class="verdict {verdict[0]}">{verdict[1]}</td>\n'
        "</tr>\n"
    )


def _tableau(ident: str, rangees: list[dict]) -> str:
    colonnes = ("Cas de référence", "Source", "Valeur attendue", "Valeur calculée", "Écart", "Verdict")
    entetes = "".join(f'<th scope="col">{c}</th>' for c in colonnes)
    largeurs = "".join(f'<col class="c{n}">' for n in range(1, len(colonnes) + 1))
    return (
        f'<table class="cas" aria-labelledby="{ident}">\n<colgroup>{largeurs}</colgroup>\n'
        f"<thead><tr>{entetes}</tr></thead>\n<tbody>\n{''.join(_rangee(x) for x in rangees)}</tbody>\n</table>\n"
    )


def _recapitulatif(bilan: dict) -> str:
    rangees = "".join(
        f'<tr><th scope="row"><a href="#genre-{escape(g["genre"])}">{escape(g["titre"])}</a></th>'
        f'<td class="num">{g["total"]}</td><td class="num">{g["ok"]}</td>'
        f'<td class="num">{_ecart(g["ecart_max"])}</td></tr>\n'
        for g in bilan["groupes"]
    )
    entetes = "".join(f'<th scope="col">{c}</th>' for c in ("Genre de référence", "Cas", "Conformes", "Écart maximal"))
    return (
        '<div class="defile"><table aria-labelledby="recapitulatif">\n'
        f"<thead><tr>{entetes}</tr></thead>\n<tbody>\n{rangees}</tbody>\n</table></div>\n"
    )


def rendre(lignes: list[dict], bilan: dict, version: str) -> str:
    """HTML complet de la page, à partir de `verifications.verifier()`, de `verifications.resume()` et de la version."""
    total, ok = bilan["total"], bilan["ok"]
    phrase = f"{ok}/{total} cas conformes"
    if not bilan["tout_ok"]:
        phrase += f" : {total - ok} en échec"
    sections = []
    for genre, pages in grouper(lignes):
        titre = GENRES.get(genre, genre)
        bloc = [f'<section aria-labelledby="genre-{escape(genre)}">\n<h2 id="genre-{escape(genre)}">{escape(titre)}</h2>\n']
        bloc.append(f"<p>{escape(PORTEES.get(genre, ''))}</p>\n")
        for n, (page, rangees) in enumerate(pages, 1):
            ident = f"page-{escape(genre)}-{n}"
            bloc.append(f'<h3 id="{ident}">{escape(page)}</h3>\n{_tableau(ident, rangees)}')
        bloc.append("</section>\n")
        sections.append("".join(bloc))
    methode = "<br>\n".join(escape(m) for m in METHODE)
    return f"""<!doctype html>
<html lang="fr">
<head>
<meta charset="utf-8">
<meta name="viewport" content="width=device-width, initial-scale=1">
<meta name="referrer" content="no-referrer">
<title>Vérification · MecaStruct RdM</title>
<meta name="description" content="Cas de référence de MecaStruct RdM : valeur attendue, valeur calculée, écart et verdict, cas par cas, avec la source et la tolérance.">
<link rel="canonical" href="{ADRESSE}">
<meta name="theme-color" content="#5C4B99" media="(prefers-color-scheme: light)">
<meta name="theme-color" content="#2C2348" media="(prefers-color-scheme: dark)">
<link rel="icon" href="icone.svg" type="image/svg+xml">
<style>
{_style()}</style>
</head>
<body>
<header><a class="marque" href="index.html#/accueil"><img src="icone.svg" alt="" width="32" height="32">MecaStruct RdM</a></header>
<main>
<h1>Vérification</h1>
<p class="bilan {"succes" if bilan["tout_ok"] else "erreur"}">{phrase}</p>
<p class="legende">Version {escape(version)}</p>
<p>{methode}</p>
<ul class="liens">
<li><a href="index.html#/accueil">Retour à l'application</a></li>
<li><a href="index.html#/limites">Ce qui n'est pas vérifié</a></li>
<li><a href="index.html#/limites">Refaire les calculs dans votre navigateur</a> (en bas de la page des limites)</li>
<li><a href="{DEPOT}">Code source sur GitHub</a></li>
</ul>
<p>Pour relancer les vérifications avec le code source : <code>cd application</code> puis <code>python -m pytest -q tests/test_verifications.py</code>.</p>
<h2 id="recapitulatif">Récapitulatif</h2>
{_recapitulatif(bilan)}{"".join(sections)}</main>
<footer>
<p>Outil pédagogique et d'aide au pré-dimensionnement, fourni sans garantie. <a href="{DEPOT}/blob/main/LICENSE">Licence PolyForm Noncommercial 1.0.0</a></p>
</footer>
</body>
</html>
"""
