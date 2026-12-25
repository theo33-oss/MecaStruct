"""Fabrique docs/mecastruct.zip : le calcul de l'application (sans Qt) que le site charge dans le navigateur,
et docs/paquets/ (plotly et scipy allégés).

À relancer après toute modification de application/mecastruct (core, services, plots, pont), de application/data,
ou des fichiers du site (docs/*.js, docs/js/*.js, style.css). Il met aussi une empreinte dans l'adresse de chaque
script de docs/index.html (?v=…) : GitHub Pages fait garder les fichiers 10 minutes, et sans cela un visiteur
recevrait de nouveaux scripts avec d'anciens. Il refait aussi docs/verification.html (il faut alors les bibliothèques
de application/requirements.lock). Usage : python construire_web.py
"""

import ast
import base64
import hashlib
import io
import json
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


# plotly allégé : la roue officielle (9,7 Mo) réduite aux graphiques que plots/ trace (TRACES) ; sans le JavaScript destiné à
# Jupyter, sa copie de plotly.js, express, figure_factory, matplotlylib, les jeux de données ni les autres types. Moins de
# fichiers à télécharger, à déballer et à compiler. Le site le déballe directement (ni micropip ni pypi.org au démarrage).
# Version = celle du bureau (requirements.lock). Pour en changer : les trois constantes, puis relancer ce script (il
# télécharge la roue). Un graphique d'un autre type : l'ajouter à TRACES (tests/test_site_paquets.py le signale).
PLOTLY = "7.1.0"
ROUE_PLOTLY = "https://files.pythonhosted.org/packages/e5/7d/905a3a3d51087515719058c94cfbda2ff0fc14417c20d557ae3e82d8b250/plotly-7.1.0-py3-none-any.whl"
SHA256_PLOTLY = "dbb7fa18afce40d0a8e80d1bf162eceb3faa0ce5a77fe741ad09a74cf78f53f3"
TRACES = ("bar", "cone", "scatter", "scatter3d")
MODELES = ("plotly", "plotly_white")  # modèle par défaut de toute figure, et celui du dossier de validation
REPERES_RETIRES = ("geo", "mapbox", "polar", "ternary")  # réglages des modèles pour ces types (layout reste entier : plotly le parcourt)
RETIRES = (
    f"plotly-{PLOTLY}.data/", f"plotly-{PLOTLY}.dist-info/RECORD", "plotly/labextension/", "plotly/package_data/widgetbundle.js",
    "plotly/package_data/plotly.min.js", "plotly/package_data/datasets/", "plotly/express/", "plotly/figure_factory/",
    "plotly/matplotlylib/", "plotly/api/", "plotly/data/", "plotly/colors/", "plotly/graph_objs/_figurewidget.py",
    "_plotly_utils/png.py", "_plotly_utils/data_utils.py",
)  # fmt: skip
# export HTML « cdn » : plotly relit plotly.min.js pour l'empreinte « integrity » du script du CDN ; calculée ici, une fois
HTML_AVANT = "        plotlyjs_content = get_plotlyjs()\n        sri_hash = _generate_sri_hash(plotlyjs_content)\n"
HTML_APRES = '        sri_hash = "{}"  # posée par construire_web.py : plotly.min.js est retiré du paquet\n'
# plotly n'appelle narwhals (0,8 Mo de plus) que pour lire un tableau pandas ou polars : pandas le fait lui-même
NARWHALS = (
    ("import narwhals.stable.v1 as nw\n", ""),
    ("    v = nw.from_native(v, allow_series=True, pass_through=True)\n", "    pd = get_module(\"pandas\", should_load=False)\n"),
    ("    if isinstance(v, nw.Series):\n", "    if pd and isinstance(v, (pd.Series, pd.DataFrame)):  # construire_web.py : sans narwhals\n        v = v.to_numpy()\n    if False:\n"),
    ("    elif isinstance(v, nw.DataFrame):\n", "    elif False:\n"),
    ("        or (isinstance(v, nw.Series))\n", ""),
)


def telecharger(adresse: str, sha256: str, quoi: str) -> zipfile.ZipFile:
    """Roue (.whl) à adresse fixe, refusée si son empreinte n'est pas celle attendue."""
    print(f"téléchargement de {quoi}…")
    with urllib.request.urlopen(adresse, timeout=120) as reponse:  # noqa: S310 : adresse fixe, https
        roue = reponse.read()
    if hashlib.sha256(roue).hexdigest() != sha256:
        raise SystemExit(f"{quoi} : le fichier téléchargé n'a pas l'empreinte attendue, rien n'est écrit")
    return zipfile.ZipFile(io.BytesIO(roue))


def remplacer(texte: str, avant: str, apres: str, quoi: str) -> str:
    if texte.count(avant) != 1:
        raise SystemExit(f"{quoi} a changé, adapter construire_web.py : {avant.strip()[:60]}")
    return texte.replace(avant, apres)


def alleger_source(source: str, methodes_retirees: set[str]) -> str:
    """Code Python sans ses textes d'aide, ses commentaires ni ces méthodes : bien moins à télécharger et à compiler."""
    arbre = ast.parse(source)
    for n in ast.walk(arbre):
        if isinstance(n, ast.ClassDef):
            n.body = [x for x in n.body if not (isinstance(x, ast.FunctionDef) and x.name in methodes_retirees)] or [ast.Pass()]
        if isinstance(n, (ast.FunctionDef, ast.ClassDef, ast.Module)) and ast.get_docstring(n, clean=False) is not None:
            n.body = n.body[1:] or [ast.Pass()]
    return ast.unparse(arbre) + "\n"


def ecrire_paquet(nom: str, version: str, recette: tuple, contenu) -> str:
    """Chemin (depuis docs/) de paquets/<nom>-<version>-<recette>.zip. `contenu()` rend {chemin: octets} ; appelé seulement
    si le fichier manque : sinon rien n'est téléchargé. Une recette différente a toujours un autre nom
    (changer aussi son dernier élément quand la façon de fabriquer le paquet change)."""
    cible = docs / "paquets" / f"{nom}-{version}-{hashlib.sha1('|'.join(recette).encode()).hexdigest()[:8]}.zip"
    if not cible.exists():
        tampon = io.BytesIO()
        with zipfile.ZipFile(tampon, "w") as z:
            for chemin, octets_ in sorted(contenu().items()):
                z.writestr(zipfile.ZipInfo(chemin, DATE_FIXE), octets_, compress_type=zipfile.ZIP_DEFLATED, compresslevel=9)
        cible.parent.mkdir(exist_ok=True)
        cible.write_bytes(tampon.getvalue())
    for ancien in cible.parent.glob(f"{nom}-*.zip"):
        if ancien != cible:
            ancien.unlink()
    print(f"{cible.relative_to(racine)} : {cible.stat().st_size / 1024:.0f} Ko")
    return cible.relative_to(docs).as_posix()


def contenu_plotly() -> dict[str, bytes]:
    source = telecharger(ROUE_PLOTLY, SHA256_PLOTLY, f"plotly {PLOTLY}")
    sri = "sha256-" + base64.b64encode(hashlib.sha256(source.read("plotly/package_data/plotly.min.js")).digest()).decode()
    valideurs = json.loads(source.read("plotly/validators/_validators.json"))
    # chaque type de trace a un dossier plotly/graph_objs/<type>/ et un fichier _<type>.py
    autres = {n.split("/")[2] for n in source.namelist() if n.startswith("plotly/graph_objs/") and n.count("/") > 2} - {"layout", *TRACES}
    autres |= {c.split(".")[0] for c in valideurs} - {"layout", "data", "frame", "frames", *TRACES}
    retires = RETIRES + tuple(f"plotly/graph_objs/{x}/" for x in autres) + tuple(f"plotly/graph_objs/_{x}.py" for x in autres)
    sortie_ = {}
    for nom in source.namelist():
        if nom.startswith(retires) or nom.endswith("/"):
            continue
        octets_ = source.read(nom)
        if nom == "plotly/io/_html.py":
            octets_ = remplacer(octets_.decode(), HTML_AVANT, HTML_APRES.format(sri), nom).encode()
        elif nom == "_plotly_utils/basevalidators.py":
            texte = octets_.decode()
            for avant, apres in NARWHALS:
                texte = remplacer(texte, avant, apres, nom)
            octets_ = texte.encode()
        elif nom == "plotly/validators/_validators.json":
            octets_ = json.dumps({c: v for c, v in valideurs.items() if c.split(".")[0] not in autres}, separators=(",", ":")).encode()
        elif nom.startswith("plotly/package_data/templates/"):
            if Path(nom).stem not in MODELES:
                continue
            modele = json.loads(octets_)
            modele["data"] = {c: v for c, v in modele["data"].items() if c in TRACES}
            modele["layout"] = {c: v for c, v in modele["layout"].items() if c not in REPERES_RETIRES}
            octets_ = json.dumps(modele, separators=(",", ":")).encode()
        elif nom.startswith("plotly/graph_objs/") and nom.endswith(".py"):
            # _figure.py : une méthode add_<type> par type de trace, celles des types retirés partent avec eux
            octets_ = alleger_source(octets_.decode(), {f"add_{x}" for x in autres} if nom.endswith("/_figure.py") else set()).encode()
        sortie_[nom] = octets_
    return sortie_


# scipy allégé : le calcul n'appelle que quad, dblquad, brentq et minimize_scalar (borné). Ce paquet garde ces fonctions,
# prises telles quelles dans la roue de Pyodide (mêmes fichiers compilés, donc mêmes valeurs au bit près), sans les 13,5 Mo
# restants (49 Mo déballés). Version = celle de Pyodide (PYODIDE dans docs/app.js) ; distribution « full » pour avoir les sources.
# Une autre fonction de scipy : l'ajouter ici (tests/test_site_paquets.py le signale).
SCIPY = "1.18.0"
PYODIDE_SCIPY = "314.0.8"
ROUE_SCIPY = f"https://cdn.jsdelivr.net/pyodide/v{PYODIDE_SCIPY}/full/scipy-{SCIPY}-cp314-cp314-pyemscripten_2026_0_wasm32.whl"
SHA256_SCIPY = "17ee329a957863516d1bb6a6aaa0c60576fac027e9cd3d43de27f58b5b599b50"
SUFFIXE_SO = ".cpython-314-wasm32-emscripten.so"
SCIPY_ENTIERS = (
    "scipy/integrate/_quadpack_py.py", "scipy/integrate/_quadpack" + SUFFIXE_SO, "scipy/optimize/_zeros_py.py",
    "scipy/optimize/_zeros" + SUFFIXE_SO, "scipy/_lib/_ccallback.py", "scipy/_lib/_ccallback_c" + SUFFIXE_SO, "scipy/_cyutility" + SUFFIXE_SO,
)  # fmt: skip
SCIPY_EXTRAITS = {  # fichier de scipy → définitions recopiées, dans cet ordre, dans scipy/optimize/_optimize.py
    "scipy/_lib/_util.py": ("_indenter", "_float_formatter_10", "_dict_formatter", "_RichResult"),
    "scipy/optimize/_optimize.py": ("_status_message", "OptimizeWarning", "OptimizeResult", "is_finite_scalar", "_check_unknown_options",
                                    "_print_success_message_or_warn", "_endprint", "_minimize_scalar_bounded"),
    "scipy/optimize/_minimize.py": ("minimize_scalar",),
}  # fmt: skip
SCIPY_AJOUTS = {
    "scipy/__init__.py": f'"""scipy {SCIPY} réduit à ce que MecaStruct appelle (construire_web.py)."""\n\n__version__ = "{SCIPY}"\n\n'
    "from scipy._lib import _ccallback  # un fichier compilé absent ferait planter la page au premier calcul : erreur dès ici\nfrom scipy import integrate, optimize\n",
    "scipy/_lib/__init__.py": "",
    "scipy/_lib/_array_api.py": "def xp_capabilities(*_a, **_k):\n    return lambda f: f\n",
    "scipy/integrate/__init__.py": "from ._quadpack_py import IntegrationWarning, dblquad, quad\n",
    "scipy/optimize/__init__.py": "from ._optimize import OptimizeResult, OptimizeWarning, minimize_scalar\nfrom ._zeros_py import brentq\n",
}
SCIPY_ENTETE = '''"""Extraits de scipy (scipy/optimize, scipy/_lib/_util.py), licence BSD : voir LICENSE.txt."""

import warnings
from math import sqrt
from warnings import warn

import numpy as np


def _absente(*_a, **_k):
    raise NotImplementedError("scipy allégé du site : seule la méthode « bounded » est gardée (construire_web.py)")


_minimize_scalar_brent = _minimize_scalar_golden = _recover_from_bracket_error = _absente
'''


def definitions(source: str, noms: tuple, quoi: str) -> str:
    """Définitions de premier niveau (fonctions, classes, constantes) d'un fichier Python, recopiées telles quelles."""
    lignes, trouvees = source.split("\n"), {}
    for n in ast.parse(source).body:
        nom = getattr(n, "name", None) or (getattr(n.targets[0], "id", None) if isinstance(n, ast.Assign) else None)
        if nom in noms:
            trouvees[nom] = "\n".join(lignes[n.lineno - 1 : n.end_lineno])
    if len(trouvees) != len(noms):
        raise SystemExit(f"{quoi} a changé, définitions absentes : {sorted(set(noms) - set(trouvees))}")
    return "\n\n\n".join(trouvees[n] for n in noms) + "\n"


def contenu_scipy() -> dict[str, bytes]:
    source = telecharger(ROUE_SCIPY, SHA256_SCIPY, f"scipy {SCIPY} (Pyodide)")
    sortie_ = {n: source.read(n) for n in SCIPY_ENTIERS}
    sortie_["scipy/LICENSE.txt"] = source.read(f"scipy-{SCIPY}.dist-info/LICENSE.txt")
    sortie_.update({n: texte.encode() for n, texte in SCIPY_AJOUTS.items()})
    extraits = [definitions(source.read(f).decode(), noms, f) for f, noms in SCIPY_EXTRAITS.items()]
    sortie_["scipy/optimize/_optimize.py"] = "\n\n".join([SCIPY_ENTETE, *extraits]).encode()
    return sortie_


def paquets_web() -> tuple[str, str]:
    """Chemins (depuis docs/) de plotly et de scipy allégés."""
    if f"/pyodide/v{PYODIDE_SCIPY}/" not in (docs / "app.js").read_text(encoding="utf-8"):
        raise SystemExit("docs/app.js utilise un autre Pyodide : mettre à jour PYODIDE_SCIPY, SCIPY et SHA256_SCIPY")
    plotly_ = ecrire_paquet("plotly", PLOTLY, (SHA256_PLOTLY, *TRACES, *MODELES, *REPERES_RETIRES, *RETIRES, HTML_AVANT, HTML_APRES, repr(NARWHALS), "2"), contenu_plotly)
    scipy_ = ecrire_paquet("scipy", SCIPY, (SHA256_SCIPY, *SCIPY_ENTIERS, repr(SCIPY_EXTRAITS), repr(SCIPY_AJOUTS), SCIPY_ENTETE), contenu_scipy)
    return plotly_, scipy_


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
plotly, scipy_web = paquets_web()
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
    ["mecastruct.zip", plotly, scipy_web, "app.js", "moteur.js", "style.css", *[str(p.relative_to(docs)).replace("\\", "/") for p in (docs / "js").glob("*.js")]]))).hexdigest()[:8]

# service worker : un nom de cache par version du site (même empreinte que le build : le zip, plotly, scipy, app.js, moteur.js,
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
nouvelle = re.sub(r'(<meta name="scipy" content=")[^"]*(")', rf'\g<1>{scipy_web}\g<2>', nouvelle)
nouvelle = re.sub(r'(<meta name="build" content=")[^"]*(")', rf'\g<1>{build}\g<2>', nouvelle)
# texte de départ du pied de page (app.js le complète avec le build) : pas de « · · » vide si le script ne charge pas
nouvelle = re.sub(r'(<span id="version">)[^<]*(</span>)', rf'\g<1>version {version}\g<2>', nouvelle)
if nouvelle != page:
    index.write_text(nouvelle, encoding="utf-8", newline="\n")
print(f"index.html : {len(re.findall(r'[?]v=[0-9a-f]+', nouvelle))} adresses versionnées")

if echecs_verification:  # tout est écrit, mais la construction signale l'échec (CI rouge)
    sys.exit(f"ERREUR : {echecs_verification} cas de vérification non conforme(s), voir docs/verification.html")
