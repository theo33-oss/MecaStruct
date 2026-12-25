# ruff: noqa: E501
"""Paquets allégés du site (docs/paquets, construire_web.py) : ils suffisent à tout le calcul et donnent les mêmes figures."""

import ast
import json
import os
import re
import shutil
import subprocess
import sys
import zipfile
from pathlib import Path

import pytest

RACINE = Path(__file__).resolve().parents[2]
APPLI = RACINE / "application"
DOCS = RACINE / "docs"
INDEX = (DOCS / "index.html").read_text(encoding="utf-8")
SOURCES = [f for f in (APPLI / "mecastruct").rglob("*.py") if "bureau" not in f.relative_to(APPLI).parts]


def paquet(nom: str) -> zipfile.ZipFile:
    return zipfile.ZipFile(DOCS / re.search(rf'<meta name="{nom}" content="([^"]+)">', INDEX).group(1))


def test_scipy_allege_a_toutes_les_fonctions_appelees():
    """Une fonction de scipy ajoutée au calcul doit l'être aussi dans construire_web.py, sinon la page plante sur le site."""
    z = paquet("scipy")
    for f in SOURCES:
        for n in ast.walk(ast.parse(f.read_text(encoding="utf-8"))):
            if isinstance(n, ast.Import):
                assert not any(a.name.split(".")[0] == "scipy" for a in n.names), f"{f.name} : écrire « from scipy.… import … »"
            if isinstance(n, ast.ImportFrom) and (n.module or "").split(".")[0] == "scipy":
                exports = z.read(n.module.replace(".", "/") + "/__init__.py").decode()
                for a in n.names:
                    assert re.search(rf"\b{a.name}\b", exports), f"{f.name} : {n.module}.{a.name} absent du scipy du site"


def test_scipy_allege_vient_du_pyodide_du_site():
    version = re.search(r"/pyodide/v([\d.]+)/", (DOCS / "app.js").read_text(encoding="utf-8")).group(1)
    assert f'PYODIDE_SCIPY = "{version}"' in (RACINE / "construire_web.py").read_text(encoding="utf-8")
    assert "scipy/LICENSE.txt" in paquet("scipy").namelist()


def test_minimize_scalar_allege_identique_a_scipy():
    """Même texte de fonction que scipy : mêmes itérations, même minimum au bit près."""
    import numpy as np
    from scipy.optimize import minimize_scalar

    espace: dict = {"__name__": "scipy_allege"}
    exec(paquet("scipy").read("scipy/optimize/_optimize.py").decode(), espace)  # noqa: S102 : fichier du dépôt
    for f, bornes in ((lambda x: (x - 0.3) ** 2, (0, 1)), (lambda x: float(np.cos(3 * x)), (0.2, 2)), (lambda x: abs(x), (-1, 2))):
        a = espace["minimize_scalar"](f, bounds=bornes, method="bounded", options={"xatol": 1e-12})
        b = minimize_scalar(f, bounds=bornes, method="bounded", options={"xatol": 1e-12})
        assert (a.x, a.fun, a.nfev) == (b.x, b.fun, b.nfev)


CALCULER = """
import json, sys
from mecastruct import pont
pont.charger("structures")
import plotly
F = json.loads(pont.appeler("formulaires"))["sortie"]
sorties = {k: json.loads(pont.appeler(k, json.dumps(f["defaut"]))) for k, f in F.items()}
json.dump({"plotly": plotly.__file__, "narwhals": "narwhals" in sys.modules, "sorties": sorties}, open(sys.argv[1], "w"))
"""


def _calculer(fichier: Path, dossier_plotly: Path | None) -> dict:
    chemins = [str(d) for d in (dossier_plotly, APPLI) if d]
    subprocess.run([sys.executable, "-c", CALCULER, str(fichier)], check=True, timeout=300,
                   env={**os.environ, "PYTHONPATH": os.pathsep.join(chemins)})  # fmt: skip
    return json.loads(fichier.read_text())


def _sans_modele(o):
    """Le modèle (template) du plotly allégé ne décrit que les types tracés : le reste du modèle ne change aucun dessin."""
    if isinstance(o, dict):
        return {c: _sans_modele(v) for c, v in o.items() if c != "template"}
    return [_sans_modele(v) for v in o] if isinstance(o, list) else o


def test_plotly_allege_trace_les_memes_figures(tmp_path):
    """Tous les calculs, sur leur exemple, avec le plotly du bureau puis avec celui du site : mêmes figures."""
    paquet("plotly").extractall(tmp_path / "allege")
    complet = _calculer(tmp_path / "a.json", None)
    allege = _calculer(tmp_path / "b.json", tmp_path / "allege")
    assert str(tmp_path) in allege["plotly"] and not allege["narwhals"]
    for ident, s in complet["sorties"].items():
        assert s["ok"], ident
        assert _sans_modele(allege["sorties"][ident]) == _sans_modele(s), ident


def test_figure_groupee_identique_a_plotly():
    """plots/_common.Figure pose les formes en une fois : même figure que plotly, quel que soit l'ordre des appels."""
    import copy

    import plotly.graph_objects as go

    from mecastruct.plots._common import Figure

    def dessiner(fig):
        fig.add_shape(type="line", x0=0, x1=1, y0=0, y1=1)
        fig.add_annotation(x=0, y=0, text="a")
        fig.add_vline(x=2)
        fig.add_shape(type="rect", x0=0, x1=2, y0=0, y1=1)
        fig.update_layout(title="t")
        fig.add_annotation(x=1, y=1, text="b")
        fig.update_annotations(font_size=9)
        fig.add_annotation(x=2, y=1, text="c")
        return fig

    attendu = dessiner(go.Figure()).to_json()
    assert dessiner(Figure()).to_json() == attendu
    assert copy.deepcopy(dessiner(Figure())).to_json() == copy.deepcopy(dessiner(go.Figure())).to_json()
    assert len(dessiner(Figure()).layout.annotations) == 3
    remplacee = dessiner(Figure())
    remplacee.layout = {"title": {"text": "neuf"}}
    assert not remplacee.layout.shapes


def test_aucune_page_ne_demande_sympy():
    """L'intégration exacte des sections se passe de SymPy (8 Mo) ; les pages n'ont plus à le télécharger."""
    app = (DOCS / "app.js").read_text(encoding="utf-8")
    assert '"sympy"' not in app and '"narwhals"' not in app


@pytest.mark.skipif(shutil.which("node") is None, reason="Node.js absent")
def test_anciennes_bibliotheques_effacees_du_navigateur(tmp_path):
    """Le service worker efface les roues que le site ne charge plus, garde les paquets de la version même pas encore demandés,
    et ne retire rien à une page restée sur l'ancienne version (elle n'envoie pas `paquets`)."""
    script = tmp_path / "essai.js"
    script.write_text("""
const ecoute = {};
const self = { addEventListener: (t, f) => { ecoute[t] = f; }, registration: { scope: "https://site/" }, skipWaiting() {}, clients: {} };
const CDN_ = "https://cdn.jsdelivr.net/pyodide/v1/pyc/";
let garde;
const cache = { match: async (u) => garde.has(u.url || u) || undefined, keys: async () => [...garde].map((url) => ({ url })),
  delete: async (q) => garde.delete(q.url), put: async () => {} };
const caches = { open: async () => cache };
""" + (DOCS / "sw.js").read_text(encoding="utf-8") + """
const essai = async (paquets) => {
  garde = new Set([CDN_ + "scipy-1.18.0-cp314.whl", CDN_ + "sympy-1.14.0-cp314-none-any.whl", CDN_ + "numpy-2.4.6-cp314.whl",
    "https://site/paquets/plotly-a.zip", "https://site/paquets/plotly-b.zip", "https://site/paquets/scipy-b.zip"]);
  let fin;
  ecoute.message({ data: { type: "precache", adresses: ["https://site/paquets/plotly-b.zip"], page: "https://site/", build: "x", paquets }, waitUntil: (p) => { fin = p; } });
  await fin;
  return [...garde].map((u) => u.split("/").pop());
};
(async () => console.log(JSON.stringify([await essai(["https://site/paquets/plotly-b.zip", "https://site/paquets/scipy-b.zip"]), await essai()])))();
""", encoding="utf-8")  # fmt: skip
    r = subprocess.run(["node", str(script)], capture_output=True, text=True, encoding="utf-8", timeout=60)
    assert r.returncode == 0, r.stderr
    nouvelle, ancienne = json.loads(r.stdout)
    assert nouvelle == ["numpy-2.4.6-cp314.whl", "plotly-b.zip", "scipy-b.zip"]
    assert "scipy-1.18.0-cp314.whl" in ancienne and "sympy-1.14.0-cp314-none-any.whl" in ancienne
