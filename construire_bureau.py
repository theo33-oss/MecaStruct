"""Fabrique l'application de bureau autonome (PyInstaller), puis l'installateur Windows (Inno Setup).

Sortie : dist/MecaStruct/ (dossier autonome, Python compris) et dist/MecaStruct_Installation_<version>.exe.
L'installateur s'installe sans droits d'administrateur, crée l'icône du Bureau et l'entrée du menu Démarrer.
Usage : python construire_bureau.py   (depuis l'environnement de application/, PyInstaller installé)
Sur GitHub, le flux .github/workflows/bureau.yml le lance à chaque étiquette de version (v1.0.0…).
"""

import os
import re
import shutil
import subprocess
import sys
from pathlib import Path

racine = Path(__file__).resolve().parent
appli = racine / "application"
build = racine / "build"
dist = racine / "dist"
version = re.search(r'__version__ = "([^"]+)"', (appli / "mecastruct" / "__init__.py").read_text(encoding="utf-8")).group(1)


def icone() -> Path:
    """Icône Windows (.ico, 16 à 256 px) dessinée d'après application/data/icone.svg : une seule source."""
    from PIL import Image
    from PySide6.QtCore import Qt
    from PySide6.QtGui import QGuiApplication, QImage, QPainter
    from PySide6.QtSvg import QSvgRenderer

    _app = QGuiApplication.instance() or QGuiApplication(["icone", "-platform", "offscreen"])
    rendu = QSvgRenderer(str(appli / "data" / "icone.svg"))
    image = QImage(256, 256, QImage.Format.Format_ARGB32)
    image.fill(Qt.GlobalColor.transparent)
    peintre = QPainter(image)
    rendu.render(peintre)
    peintre.end()
    build.mkdir(exist_ok=True)
    png = build / "icone.png"
    image.save(str(png))
    ico = build / "icone.ico"
    Image.open(png).save(ico, sizes=[(16, 16), (24, 24), (32, 32), (48, 48), (64, 64), (128, 128), (256, 256)])
    return ico


LANGUES = ("fr", "en")  # traductions de Qt gardées ; pour le moteur web : fr et en-US (sa langue de repli, obligatoire)
RESSOURCES_INUTILES = (  # chemins sous _internal/PySide6
    "resources/qtwebengine_devtools_resources*.pak",  # outils de développement du navigateur : 83 Mo
    "resources/*.debug.*",  # doubles pour la version de débogage de Qt
    "qml",  # interfaces QML : l'application est en widgets, le moteur web n'en a besoin que dans une page QML
    "plugins/qmltooling",  # débogueur QML
    "plugins/position",  # géolocalisation
    "plugins/platforminputcontexts",  # clavier virtuel de Qt
    "plugins/imageformats/qpdf.dll",  # lecture d'un PDF comme une image (les PDF sont écrits par reportlab)
)


def imports_dll(fichier: Path) -> set[str]:
    """Noms (en minuscules) des DLL dont `fichier` dépend, chargement différé compris."""
    import pefile  # installé avec PyInstaller sous Windows

    genres = ("IMPORT", "DELAY_IMPORT")
    with pefile.PE(str(fichier), fast_load=True) as pe:
        pe.parse_data_directories([pefile.DIRECTORY_ENTRY[f"IMAGE_DIRECTORY_ENTRY_{g}"] for g in genres])
        return {e.dll.decode().lower() for g in genres for e in getattr(pe, f"DIRECTORY_ENTRY_{g}", [])}


def alleger(dossier: Path) -> None:
    """Retire de l'application ce que PyInstaller copie d'office avec Qt et qui ne sert pas ici.

    Les DLL de Qt ne sont pas nommées une à une : seules partent celles dont plus aucun fichier gardé ne dépend.
    """
    qt = dossier / "_internal" / "PySide6"
    for motif in RESSOURCES_INUTILES:
        for f in list(qt.glob(motif)):
            shutil.rmtree(f) if f.is_dir() else f.unlink()
    for f in (qt / "translations").glob("*.qm"):
        if not f.stem.endswith(tuple(f"_{langue}" for langue in LANGUES)):
            f.unlink()
    locales = qt / "translations" / "qtwebengine_locales"
    for f in locales.glob("*.pak"):
        if f.stem not in ("fr", "en-US"):
            f.unlink()
    for nom in ("fr.pak", "en-US.pak"):
        if not (locales / nom).exists():
            raise SystemExit(f"Traduction du moteur web absente : {nom}")
    (dossier / "_internal" / "plotly" / "package_data" / "widgetbundle.js").unlink(missing_ok=True)  # Jupyter seulement

    dll = {f.name.lower(): f for f in qt.glob("Qt6*.dll")}
    a_lire = [f for f in qt.rglob("*") if f.suffix.lower() in (".pyd", ".dll", ".exe") and f.name.lower() not in dll]
    utiles: set[str] = set()
    while a_lire:
        nouvelles = (imports_dll(a_lire.pop()) & dll.keys()) - utiles
        utiles |= nouvelles
        a_lire += [dll[n] for n in nouvelles]
    for nom in dll.keys() - utiles:
        dll[nom].unlink()


def pyinstaller(ico: Path) -> Path:
    sep = os.pathsep
    args = [
        sys.executable, "-m", "PyInstaller", str(appli / "main.py"),
        "--name", "MecaStruct", "--windowed", "--noconfirm", "--clean", "--onedir",
        "--icon", str(ico),
        "--distpath", str(dist), "--workpath", str(build / "pyinstaller"), "--specpath", str(build),
        "--paths", str(appli),
        "--collect-submodules", "mecastruct",
        # les pages sont importées par leur nom (importlib) : PyInstaller ne les voit pas seul
        *[a for f in sorted((appli / "mecastruct" / "bureau" / "pages").glob("[a-z]*.py"))
          for a in ("--hidden-import", f"mecastruct.bureau.pages.{f.stem}")],
        # le pont web sert aussi le bureau (bloc-notes et Excel de validation) : il charge ses familles par leur nom
        *[a for f in sorted((appli / "mecastruct" / "pont").glob("[a-z]*.py"))
          for a in ("--hidden-import", f"mecastruct.pont.{f.stem}")],
        "--hidden-import", "mecastruct.services.export_validation", "--hidden-import", "mecastruct.services.export_texte",
        "--add-data", f"{appli / 'data'}{sep}data",
        "--add-data", f"{appli / 'aide'}{sep}aide",
        "--add-data", f"{racine / 'LIMITES.md'}{sep}.",  # page « Limites et vérifications »
        "--add-data", f"{appli / 'mecastruct' / 'services' / 'templates'}{sep}mecastruct/services/templates",
        "--exclude-module", "tkinter", "--exclude-module", "pytest", "--exclude-module", "IPython",
        # outils de développement et format AVIF : tirés par des imports facultatifs, jamais utilisés par l'application
        *[a for m in ("_pytest", "pluggy", "setuptools", "pygments", "PIL._avif") for a in ("--exclude-module", m)],
    ]  # fmt: skip
    subprocess.run(args, check=True)
    dossier = dist / "MecaStruct"
    alleger(dossier)
    for nom in ("LICENSE", "LIMITES.md", "LISEZ-MOI.txt"):
        shutil.copyfile(racine / nom, dossier / nom)
    return dossier


def inno() -> Path | None:
    """Compile l'installateur si Inno Setup 6 est présent (toujours le cas sur les machines Windows de GitHub)."""
    candidats = [shutil.which("iscc"), r"C:\Program Files (x86)\Inno Setup 6\ISCC.exe",
                 str(Path(os.environ.get("LOCALAPPDATA", "")) / "Programs" / "Inno Setup 6" / "ISCC.exe")]  # fmt: skip
    iscc = next((c for c in candidats if c and Path(c).exists()), None)
    if iscc is None:
        print("Inno Setup absent : seul le dossier dist/MecaStruct est fabriqué.")
        return None
    subprocess.run([iscc, f"/DVersion={version}", f"/DRacine={racine}", str(racine / "installateur.iss")], check=True)
    return dist / f"MecaStruct_Installation_{version}.exe"


def taille(p: Path) -> str:
    octets = p.stat().st_size if p.is_file() else sum(f.stat().st_size for f in p.rglob("*") if f.is_file())
    return f"{octets / 1024 / 1024:.0f} Mo"


if __name__ == "__main__":
    dossier = pyinstaller(icone())
    print(f"Application : {dossier} ({taille(dossier)})")
    exe = inno()
    if exe:
        print(f"Installateur : {exe} ({taille(exe)})")
