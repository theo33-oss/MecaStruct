"""Vues de graphiques gardées ouvertes d'un redessin à l'autre, et dossiers temporaires supprimés ou nettoyés."""

import os
import subprocess
import sys
import time
from pathlib import Path

import plotly.graph_objects as go

from mecastruct.bureau import temporaire

APPLICATION = Path(__file__).resolve().parents[1]


def _titre(bureau, vue) -> str:
    r: list = []
    vue.page().runJavaScript("(document.querySelector('.gtitle') || {}).textContent", r.append)
    bureau.qtbot.waitUntil(lambda: bool(r), timeout=10000)
    return r[0]


def _figure(titre: str) -> go.Figure:
    return go.Figure(go.Scatter(x=[0, 1], y=[0, 1]), layout={"title": titre, "height": 300})


def test_redessin_garde_les_vues(bureau):
    from mecastruct.bureau.widgets import VueFigure

    bureau.ouvre("sections")
    bureau.clique("Calculer")
    page = bureau.page

    def visibles():
        return [v for v in page.findChildren(VueFigure) if v.isVisibleTo(page)]

    def pretes():
        return bool(visibles()) and all(v.prete for v in visibles())

    bureau.qtbot.waitUntil(pretes, timeout=60000)
    avant = {v: v.jeton for v in visibles()}
    page.rafraichirTout()
    bureau.qtbot.waitUntil(pretes, timeout=60000)
    assert set(visibles()) == set(avant)  # les mêmes vues, avec une figure de plus
    assert all(v.jeton == n + 1 for v, n in avant.items())


def test_la_derniere_figure_gagne(qapp, qtbot, bureau):
    from mecastruct.bureau.widgets import VueFigure

    vue = VueFigure(_figure("A"))
    qtbot.addWidget(vue)
    vue.show()
    vue.montrer(_figure("B"))  # page pas encore chargée
    assert not vue.prete
    qtbot.waitUntil(lambda: vue.prete, timeout=60000)
    assert _titre(bureau, vue) == "B"
    for t in ("C", "D", "E"):  # demandes rapprochées, page chargée
        vue.montrer(_figure(t))
    assert not vue.prete
    qtbot.waitUntil(lambda: vue.prete, timeout=60000)
    assert _titre(bureau, vue) == "E"


def _dossier(racine: Path, nom: str, age_jours: float = 0, contenu: str = "plotly.min.js") -> Path:
    d = racine / f"mecastruct_{nom}"
    d.mkdir()
    (d / contenu).write_text("x")
    quand = time.time() - age_jours * 86400
    for f in (d / contenu, d):
        os.utime(f, (quand, quand))
    return d


def test_nettoyage_des_dossiers_abandonnes(tmp_path):
    ancien = _dossier(tmp_path, "ancien00", age_jours=5)
    recent = _dossier(tmp_path, "recent00")  # peut-être une ancienne version ouverte
    autre = _dossier(tmp_path, "autre000", age_jours=5, contenu="notes.txt")  # pas à MecaStruct
    ouvert = _dossier(tmp_path, "ouvert00", age_jours=5)
    verrou = temporaire._verrou(ouvert)  # instance encore ouverte
    mort = _dossier(tmp_path, "mort0000")
    code = (f"import os; from pathlib import Path; from mecastruct.bureau import temporaire; "
            f"v = temporaire._verrou(Path({str(mort)!r})); os._exit(0)")  # fmt: skip
    subprocess.run([sys.executable, "-c", code], cwd=APPLICATION, check=True)
    assert (mort / temporaire.VERROU).exists()

    assert temporaire.nettoyer(tmp_path) == 2
    assert not ancien.exists() and not mort.exists()
    assert recent.exists() and autre.exists() and (ouvert / "plotly.min.js").exists()
    verrou.unlock()


def test_dossier_supprime_a_la_fermeture(tmp_path):
    code = ("from mecastruct.bureau import temporaire; d = temporaire.creer(); "
            "(d / 'plotly.min.js').write_text('x'); print(d)")  # fmt: skip
    env = {**os.environ, "TEMP": str(tmp_path), "TMP": str(tmp_path), "TMPDIR": str(tmp_path)}
    sortie = subprocess.run([sys.executable, "-c", code], cwd=APPLICATION, env=env, check=True, capture_output=True,
                            text=True).stdout.strip()  # fmt: skip
    assert Path(sortie).parent == tmp_path and not Path(sortie).exists()
