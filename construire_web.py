"""Fabrique docs/mecastruct.zip : le calcul de l'application (sans Qt) que le site charge dans le navigateur,
et docs/paquets/plotly-*.zip (plotly allégé).

À relancer après toute modification de application/mecastruct (core, services, plots, pont), de application/data,
ou des fichiers du site (docs/*.js, docs/js/*.js, style.css). Il met aussi une empreinte dans l'adresse de chaque
script de docs/index.html (?v=…) : GitHub Pages fait garder les fichiers 10 minutes, et sans cela un visiteur
recevrait de nouveaux scripts avec d'anciens. Il refait aussi docs/verification.html (il faut alors les bibliothèques
de application/requirements.lock). Usage : python construire_web.py
"""

import base64
import hashlib
import io
import re
import shutil
import sys
import urllib.request
import zipfile
from pathlib import Path

racine = Path(__file__).resolve().parent
appli = racine / "application"
docs = racine / "docs"
sortie = docs / "mecastruct.zip"
EXCLUS = {"bureau", "__pycache__"}  # l'interface Qt et les caches
EXTENSIONS = {".py", ".json", ".j2"}
DATE_FIXE = (2026, 1, 1, 0, 0, 0)  # même contenu → même zip, octet pour octet (pas de faux changement dans git)


# plotly allégé : la roue officielle (9,7 Mo) sans le JavaScript destiné à Jupyter, sa copie de plotly.js, express,
# figure_factory, matplotlylib, les jeux de données ni le détail des graphiques jamais tracés ; le site la déballe
# directement (plus de micropip ni de pypi.org au démarrage). Version = celle du bureau (requirements.lock).
# Pour changer de version : les trois constantes, puis relancer ce script (il télécharge la roue).
PLOTLY = "7.1.0"
ROUE_PLOTLY = "https://files.pythonhosted.org/packages/e5/7d/905a3a3d51087515719058c94cfbda2ff0fc14417c20d557ae3e82d8b250/plotly-7.1.0-py3-none-any.whl"
SHA256_PLOTLY = "dbb7fa18afce40d0a8e80d1bf162eceb3faa0ce5a77fe741ad09a74cf78f53f3"
# types de graphiques absents du modèle « plotly » (chargé par toute figure) et que plots/ ne trace pas (cone est gardé : ossature 3D)
SANS_USAGE = (
    "box candlestick choroplethmap choroplethmapbox densitymap densitymapbox funnel funnelarea icicle image indicator "
    "isosurface ohlc parcats sankey scattersmith splom streamtube sunburst treemap violin volume waterfall"
).split()
RETIRES = (
    f"plotly-{PLOTLY}.data/", "plotly/labextension/", "plotly/package_data/widgetbundle.js", "plotly/package_data/plotly.min.js",
    "plotly/express/", "plotly/figure_factory/", "plotly/matplotlylib/", "plotly/package_data/datasets/",
    *(f"plotly/graph_objs/{t}/" for t in SANS_USAGE),
)
# export HTML « cdn » : plotly relit plotly.min.js pour l'empreinte « integrity » du script du CDN ; calculée ici, une fois
HTML_AVANT = "        plotlyjs_content = get_plotlyjs()\n        sri_hash = _generate_sri_hash(plotlyjs_content)\n"
HTML_APRES = '        sri_hash = "{}"  # posée par construire_web.py : plotly.min.js est retiré du paquet\n'


def paquet_plotly() -> str:
    """Chemin (depuis docs/) du plotly allégé. Fabriqué seulement s'il manque : sinon rien n'est téléchargé."""
    recette = hashlib.sha1("|".join((SHA256_PLOTLY, *RETIRES, HTML_AVANT, HTML_APRES)).encode()).hexdigest()[:8]
    cible = docs / "paquets" / f"plotly-{PLOTLY}-{recette}.zip"  # un contenu différent a toujours un autre nom
    if not cible.exists():
        print(f"téléchargement de plotly {PLOTLY}…")
        with urllib.request.urlopen(ROUE_PLOTLY, timeout=120) as reponse:  # noqa: S310 : adresse fixe, https
            roue = reponse.read()
        if hashlib.sha256(roue).hexdigest() != SHA256_PLOTLY:
            raise SystemExit("plotly : le fichier téléchargé n'a pas l'empreinte attendue, rien n'est écrit")
        tampon = io.BytesIO()
        with zipfile.ZipFile(io.BytesIO(roue)) as source, zipfile.ZipFile(tampon, "w") as z:
            sri = "sha256-" + base64.b64encode(hashlib.sha256(source.read("plotly/package_data/plotly.min.js")).digest()).decode()
            for nom in sorted(source.namelist()):
                if nom.startswith(RETIRES):
                    continue
                contenu = source.read(nom)
                if nom == "plotly/io/_html.py":
                    texte = contenu.decode("utf-8")
                    if texte.count(HTML_AVANT) != 1:
                        raise SystemExit("plotly : plotly/io/_html.py a changé, adapter HTML_AVANT")
                    contenu = texte.replace(HTML_AVANT, HTML_APRES.format(sri)).encode("utf-8")
                z.writestr(zipfile.ZipInfo(nom, DATE_FIXE), contenu, compress_type=zipfile.ZIP_DEFLATED, compresslevel=9)
        cible.parent.mkdir(exist_ok=True)
        cible.write_bytes(tampon.getvalue())
    for ancien in cible.parent.glob("plotly-*.zip"):
        if ancien != cible:
            ancien.unlink()
    print(f"{cible.relative_to(racine)} : {cible.stat().st_size / 1024:.0f} Ko")
    return cible.relative_to(docs).as_posix()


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
plotly = paquet_plotly()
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


# numéro de build : change dès qu'un fichier du site change (le site affiche le sien et le compare à celui en ligne)
build = hashlib.sha1(b"".join(octets(f) for f in sorted(
    ["mecastruct.zip", plotly, "app.js", "moteur.js", "style.css", *[str(p.relative_to(docs)).replace("\\", "/") for p in (docs / "js").glob("*.js")]]))).hexdigest()[:8]

# service worker : un nom de cache par version du site (même empreinte que le build : le zip, plotly, app.js, moteur.js,
# style.css et js/*.js), les anciennes copies sont effacées ; le cache des CDN porte la version et la distribution de Pyodide
# (« 314.0.8-pyc », lues dans app.js) : changer l'une ou l'autre efface les anciennes roues au lieu de les garder en double
sw = docs / "sw.js"
texte_sw = sw.read_text(encoding="utf-8")
version_pyodide = "-".join(re.search(r"pyodide/v([0-9.]+)/(\w+)/pyodide\.js", (docs / "app.js").read_text(encoding="utf-8")).groups())
nouveau_sw = re.sub(r'const VERSION = "[^"]*";', f'const VERSION = "mecastruct-{version}-{build}";', texte_sw)
nouveau_sw = re.sub(r'const CDN_CACHE = "[^"]*";', f'const CDN_CACHE = "mecastruct-cdn-{version_pyodide}";', nouveau_sw)
if nouveau_sw != texte_sw:
    sw.write_text(nouveau_sw, encoding="utf-8", newline="\n")

index = docs / "index.html"
page = index.read_text(encoding="utf-8")


def versionner(m: re.Match) -> str:
    return f'{m.group(1)}="{m.group(2)}?v={empreinte(m.group(2))}"'


motif = r'(src|href)="((?:app\.js|style\.css|mecastruct\.zip|js/[a-z0-9_]+\.js))(?:\?v=[0-9a-f]+)?"'
nouvelle = re.sub(motif, versionner, page)
# le zip est lu par app.js : son empreinte est posée dans une balise <meta> que le script relit
nouvelle = re.sub(r'(<meta name="zip" content=")[^"]*(")', rf'\g<1>{empreinte("mecastruct.zip")}\g<2>', nouvelle)
# le moteur de calcul (moteur.js, lancé par app.js dans un fil à part) : même principe
nouvelle = re.sub(r'(<meta name="moteur" content=")[^"]*(")', rf'\g<1>{empreinte("moteur.js")}\g<2>', nouvelle)
nouvelle = re.sub(r'(<meta name="plotly" content=")[^"]*(")', rf'\g<1>{plotly}\g<2>', nouvelle)
nouvelle = re.sub(r'(<meta name="build" content=")[^"]*(")', rf'\g<1>{build}\g<2>', nouvelle)
# texte de départ du pied de page (app.js le complète avec le build) : pas de « · · » vide si le script ne charge pas
nouvelle = re.sub(r'(<span id="version">)[^<]*(</span>)', rf'\g<1>version {version}\g<2>', nouvelle)
if nouvelle != page:
    index.write_text(nouvelle, encoding="utf-8", newline="\n")
print(f"index.html : {len(re.findall(r'[?]v=[0-9a-f]+', nouvelle))} adresses versionnées")

if echecs_verification:  # tout est écrit, mais la construction signale l'échec (CI rouge)
    sys.exit(f"ERREUR : {echecs_verification} cas de vérification non conforme(s), voir docs/verification.html")
