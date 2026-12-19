"""Fabrique docs/mecastruct.zip : le calcul de l'application (sans Qt) que le site charge dans le navigateur.

À relancer après toute modification de application/mecastruct (core, services, plots, pont), de application/data,
ou des fichiers du site (docs/*.js, docs/js/*.js, style.css). Il met aussi une empreinte dans l'adresse de chaque
script de docs/index.html (?v=…) : GitHub Pages fait garder les fichiers 10 minutes, et sans cela un visiteur
recevrait de nouveaux scripts avec d'anciens. Il refait aussi docs/verification.html (il faut alors les bibliothèques
de application/requirements.lock). Usage : python construire_web.py
"""

import hashlib
import re
import shutil
import sys
import zipfile
from pathlib import Path

racine = Path(__file__).resolve().parent
appli = racine / "application"
docs = racine / "docs"
sortie = docs / "mecastruct.zip"
EXCLUS = {"bureau", "__pycache__"}  # l'interface Qt et les caches
EXTENSIONS = {".py", ".json", ".j2"}
DATE_FIXE = (2026, 1, 1, 0, 0, 0)  # même contenu → même zip, octet pour octet (pas de faux changement dans git)


def fichiers():
    for dossier in ("mecastruct", "data"):
        for f in sorted((appli / dossier).rglob("*")):
            if f.is_file() and not EXCLUS & set(f.relative_to(appli).parts) and f.suffix in EXTENSIONS:
                yield f


def contenu_actuel() -> list[tuple[str, bytes]] | None:
    """(nom, octets décompressés) du zip déjà là, ou None s'il manque ou est abîmé."""
    try:
        with zipfile.ZipFile(sortie) as z:
            return [(i.filename, z.read(i)) for i in z.infolist()]
    except (OSError, zipfile.BadZipFile):
        return None


entrees = [(f.relative_to(appli).as_posix(), f.read_bytes().replace(b"\r\n", b"\n")) for f in fichiers()]
# même contenu → on garde le zip tel quel : une autre version de zlib (Python 3.14+ sous Windows, autre image Linux
# de la CI) compresse autrement et changerait les octets, donc les empreintes, sans que rien n'ait changé
if contenu_actuel() != entrees:
    with zipfile.ZipFile(sortie, "w", zipfile.ZIP_DEFLATED, compresslevel=9) as z:
        for nom, octets in entrees:
            info = zipfile.ZipInfo(nom, DATE_FIXE)
            info.compress_type = zipfile.ZIP_DEFLATED
            z.writestr(info, octets)
print(f"{sortie.relative_to(racine)} : {sortie.stat().st_size / 1024:.0f} Ko")

# une seule source : l'icône vient de application/data, les limites de LIMITES.md, les captures de application/captures
shutil.copyfile(appli / "data" / "icone.svg", docs / "icone.svg")
shutil.copyfile(racine / "LIMITES.md", docs / "LIMITES.md")
CAPTURES = {"poutres": "poutres_calcul", "treillis": "treillis_calcul", "flambage": "flambage_calcul",
            "sections": "sections_calcul", "sollicitations_0": "sollicitations_0_calcul", "tenseurs": "tenseurs_calcul",
            "hooke_jauges_0": "hooke_jauges_0_calcul", "base_de_donnees": "base_de_donnees_calcul",
            "references": "references_calcul"}  # fmt: skip
try:
    from PIL import Image

    (docs / "captures").mkdir(exist_ok=True)
    for nom, source in CAPTURES.items():
        cible = docs / "captures" / f"{nom}.jpg"
        png = appli / "captures" / f"{source}.png"
        if not cible.exists() or cible.stat().st_mtime < png.stat().st_mtime:
            im = Image.open(png).convert("RGB")
            im.thumbnail((1400, 1400))
            im.save(cible, "JPEG", quality=80, optimize=True, progressive=True)
    print(f"captures : {len(CAPTURES)} images")
except ImportError:
    print("captures : Pillow absent, images non refaites")

# numéro de version : une seule source, mecastruct/__init__.py
version = re.search(r'__version__ = "([^"]+)"', (appli / "mecastruct" / "__init__.py").read_text(encoding="utf-8")).group(1)
app_js = docs / "app.js"
texte_app = app_js.read_text(encoding="utf-8")
nouveau_app = re.sub(r'const VERSION = "[^"]*";', f'const VERSION = "{version}";', texte_app)
if nouveau_app != texte_app:
    app_js.write_text(nouveau_app, encoding="utf-8", newline="\n")
print(f"version {version}")

# page publique de vérification : calculée avec le vrai moteur, lisible sans JavaScript (docs/verification.html)
echecs_verification = 0
try:
    sys.path.insert(0, str(appli))
    import numpy, pandas, scipy, shapely  # noqa: E401, F401 : sans elles, les moteurs ne calculent pas

    from mecastruct.services import page_verification, verifications
except ImportError as erreur:
    print(f"ATTENTION : docs/verification.html non refaite, l'ancien fichier est gardé ({erreur}). "
          "Installez application/requirements.lock ou lancez le script avec le Python de application/.venv.")
else:
    lignes = verifications.verifier()
    bilan = verifications.resume(lignes)
    echecs_verification = bilan["total"] - bilan["ok"]
    cible_page = docs / "verification.html"
    texte_page = page_verification.rendre(lignes, bilan, version)
    if not cible_page.exists() or cible_page.read_text(encoding="utf-8") != texte_page:
        cible_page.write_text(texte_page, encoding="utf-8", newline="\n")
    print(f"verification.html : {bilan['ok']}/{bilan['total']} cas conformes")


def octets(chemin) -> bytes:
    """Contenu d'un fichier du site, fins de ligne LF : même empreinte sous Windows (CRLF) et dans la CI (LF)."""
    b = (docs / chemin).read_bytes()
    return b if str(chemin).endswith(".zip") else b.replace(b"\r\n", b"\n")


def empreinte(chemin: str) -> str:
    return hashlib.sha1(octets(chemin)).hexdigest()[:8]


# service worker : un nom de cache par version du site, les anciennes copies sont effacées
sw = docs / "sw.js"
texte_sw = sw.read_text(encoding="utf-8")
cle = hashlib.sha1(b"".join(octets(f) for f in ("mecastruct.zip", "app.js", "style.css"))).hexdigest()[:8]
nouveau_sw = re.sub(r'const VERSION = "[^"]*";', f'const VERSION = "mecastruct-{version}-{cle}";', texte_sw)
if nouveau_sw != texte_sw:
    sw.write_text(nouveau_sw, encoding="utf-8", newline="\n")

# numéro de build : change dès qu'un fichier du site change (le site affiche le sien et le compare à celui en ligne)
build = hashlib.sha1(b"".join(octets(f) for f in sorted(
    ["mecastruct.zip", "app.js", "style.css", *[str(p.relative_to(docs)).replace("\\", "/") for p in (docs / "js").glob("*.js")]]))).hexdigest()[:8]

index = docs / "index.html"
page = index.read_text(encoding="utf-8")


def versionner(m: re.Match) -> str:
    return f'{m.group(1)}="{m.group(2)}?v={empreinte(m.group(2))}"'


motif = r'(src|href)="((?:app\.js|style\.css|mecastruct\.zip|js/[a-z0-9_]+\.js))(?:\?v=[0-9a-f]+)?"'
nouvelle = re.sub(motif, versionner, page)
# le zip est lu par app.js : son empreinte est posée dans une balise <meta> que le script relit
nouvelle = re.sub(r'(<meta name="zip" content=")[^"]*(")', rf'\g<1>{empreinte("mecastruct.zip")}\g<2>', nouvelle)
nouvelle = re.sub(r'(<meta name="build" content=")[^"]*(")', rf'\g<1>{build}\g<2>', nouvelle)
# texte de départ du pied de page (app.js le complète avec le build) : pas de « · · » vide si le script ne charge pas
nouvelle = re.sub(r'(<span id="version">)[^<]*(</span>)', rf'\g<1>version {version}\g<2>', nouvelle)
if nouvelle != page:
    index.write_text(nouvelle, encoding="utf-8", newline="\n")
print(f"index.html : {len(re.findall(r'[?]v=[0-9a-f]+', nouvelle))} adresses versionnées")

if echecs_verification:  # tout est écrit, mais la construction signale l'échec (CI rouge)
    sys.exit(f"ERREUR : {echecs_verification} cas de vérification non conforme(s), voir docs/verification.html")
