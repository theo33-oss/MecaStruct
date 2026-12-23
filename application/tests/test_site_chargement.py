# ruff: noqa: E501
"""Chargement du site (docs/) : pannes de réseau, copies gardées, saisies abîmées. Le JavaScript est exécuté par Node, sans navigateur."""

import json
import re
import shutil
import subprocess
from pathlib import Path

import pytest

DOCS = Path(__file__).resolve().parents[2] / "docs"
APP = (DOCS / "app.js").read_text(encoding="utf-8")
MOTEUR = (DOCS / "moteur.js").read_text(encoding="utf-8")
SW = (DOCS / "sw.js").read_text(encoding="utf-8")
MACHINE = (DOCS / "js" / "machine.js").read_text(encoding="utf-8")
sans_node = pytest.mark.skipif(shutil.which("node") is None, reason="Node.js absent")


def fonction(source: str, debut: str, retrait: str = "") -> str:
    """Texte d'une fonction, de sa première ligne à l'accolade fermante de même retrait."""
    a = source.index(retrait + debut)
    return source[a : source.index(f"\n{retrait}}}\n", a) + len(retrait) + 3]


def node(tmp_path, code: str):
    script = tmp_path / "essai.js"
    script.write_text(code, encoding="utf-8")
    r = subprocess.run(["node", str(script)], capture_output=True, text=True, encoding="utf-8", timeout=60)
    assert r.returncode == 0, r.stderr
    return json.loads(r.stdout)


@sans_node
def test_saisie_gardee_abimee_est_ecartee(tmp_path):
    """Liste à null, ligne à null, matrice d'une autre taille : la valeur de départ est reprise (pas d'erreur Python brute)."""
    essais = [  # départ, valeur gardée, admise ?
        ([{"x": 0}], None, False), ([{"x": 0}], [None], False), ([{"x": 0}], "x", False), ([{"x": 0}], [], True),
        ([{"x": 0}], [{"x": 1}, {"x": 2}], True), ([], [{"x": 1}], True), ([], None, False),
        ([[1, 2], [3, 4]], None, False), ([[1, 2], [3, 4]], [[1, 2]], False), ([[1, 2], [3, 4]], [[1, None], [3, 4]], False),
        ([[1, 2], [3, 4]], [[5, 6], [7, 8]], True), ("S235", None, False), ("S235", 3, False), ("S235", "S355", True),
        (1.5, "2", False), (1.5, 2, True), (True, 1, False), (None, "x", True), (None, None, True),
        ({"h": 1}, None, False), ({"h": 1}, [], False), ({"h": 1}, {"d": 2}, True),
    ]  # fmt: skip
    code = fonction(APP, "function valeurAdmise", "  ")
    recus = node(tmp_path, f"{code}\nconsole.log(JSON.stringify({json.dumps(essais)}.map(([d, v]) => valeurAdmise(d, v))));")
    assert recus == [e[2] for e in essais]


@sans_node
def test_paquet_en_echec_nest_pas_note_charge(tmp_path):
    """loadPackage ne lève rien : un paquet ou une dépendance qui manque donne une erreur, et se recharge à l'appel suivant."""
    code = MOTEUR[MOTEUR.index("const nomPaquet =") : MOTEUR.index("// Paquets d'une page (scipy")]
    recu = node(tmp_path, code + """
let panne = "mpmath";
const pyodide = { loadedPackages: {}, lockfile: { packages: { sympy: { depends: ["mpmath"] }, mpmath: { depends: [] }, scipy: { depends: [] } } },
  async loadPackage(noms, { errorCallback }) {
    for (const n of noms) if (n === panne || !this.lockfile.packages[n]) errorCallback("Failed to fetch"); else this.loadedPackages[n] = "default channel";
  } };
(async () => {
  const essai = (noms) => chargerPaquets(noms).then(() => "ok", (e) => e.message);
  const r = [await essai(["scipy"]), await essai(["sympy"]), await essai(["sympy"])];
  panne = "";
  r.push(await essai(["sympy"]), Object.keys(pyodide.loadedPackages).sort(), await essai(["inconnu"]));
  console.log(JSON.stringify(r));
})();
""")
    assert recu[0] == "ok" and "mpmath" in recu[1] and "mpmath" in recu[2]
    assert recu[3] == "ok" and recu[4] == ["mpmath", "scipy", "sympy"]
    assert "inconnu" in recu[5]


@sans_node
def test_service_worker_reseau_lent_et_hors_ligne(tmp_path):
    """Script ?v= nouveau : le réseau même au-delà de 4 s, l'ancienne copie seulement s'il échoue. Page : copie au bout de 4 s."""
    recu = node(tmp_path, """
const ecoute = {};
const self = { addEventListener: (t, f) => { ecoute[t] = f; }, registration: { scope: "https://site/" }, skipWaiting() {}, clients: {} };
const ecrits = [];
const garde = new Map([["https://site/app.js?v=00000000", "ancien"], ["https://site/", "page gardée"]]);
const cache = { match: async (q, o = {}) => { for (const [u, t] of garde) if (u === q.url || (o.ignoreSearch && u.split("?")[0] === q.url.split("?")[0])) return t; },
  put: async (q) => { ecrits.push(q.url); } };
const caches = { open: async () => cache };
const vraiDelai = setTimeout;
let duree = 0, echec = false;
const fetch = (q) => new Promise((ok, ko) => vraiDelai(() => (echec ? ko(new TypeError("Failed to fetch")) : ok({ ok: true, clone: () => ({}), neuf: true })), duree));
globalThis.setTimeout = (f, ms) => vraiDelai(f, ms / 100); // les 4 s du service worker durent 40 ms
""" + SW + """
const demander = async (url) => { let p; ecoute.fetch({ request: { method: "GET", url }, respondWith: (x) => { p = x; }, waitUntil() {} });
  try { const r = await p; return r && r.neuf ? "réseau" : r; } catch (e) { return "erreur"; } };
(async () => {
  const r = {};
  duree = 150;
  r.scriptLent = await demander("https://site/app.js?v=11111111");
  r.scriptGarde = await demander("https://site/app.js?v=00000000");
  r.pageLente = await demander("https://site/");
  echec = true; duree = 1;
  r.scriptCoupe = await demander("https://site/app.js?v=11111111");
  r.zipCoupe = await demander("https://site/mecastruct.zip?v=11111111");
  r.pageCoupee = await demander("https://site/");
  r.ecrits = ecrits;
  console.log(JSON.stringify(r));
})();
""")
    assert "https://site/app.js?v=11111111" in recu.pop("ecrits")  # la version récente est gardée
    assert recu == {"scriptLent": "réseau", "scriptGarde": "ancien", "pageLente": "page gardée",
                    "scriptCoupe": "ancien", "zipCoupe": "erreur", "pageCoupee": "page gardée"}  # fmt: skip


def test_cache_des_cdn_porte_la_distribution_de_pyodide():
    """Même nom dans app.js (versionPyodide), sw.js et construire_web.py : sinon les anciennes roues restent stockées en double."""
    src, secours = re.search(r'const PYODIDE = \{ src: "([^"]+)".*?secours: "([^"]+)"', APP, re.S).groups()
    version, distribution = re.search(r"pyodide/v([0-9.]+)/(\w+)/pyodide\.js$", src).groups()
    assert f'const CDN_CACHE = "mecastruct-cdn-{version}-{distribution}";' in SW
    assert secours.endswith(f"/pyodide/v{version}/{distribution}/pyodide.js")
    for adresse in (src, secours, *re.findall(r'src: "(https://files\.pythonhosted[^"]+)"', APP)):
        assert f'"{adresse.split("/", 3)[0]}//{adresse.split("/", 3)[2]}/"' in SW, f"{adresse} : hôte absent de sw.js"


def test_openpyxl_du_site_est_celui_du_bureau():
    verrou = (Path(__file__).resolve().parents[1] / "requirements.lock").read_text(encoding="utf-8")
    version = re.search(r"^openpyxl==([\w.]+)", verrou, re.M).group(1)
    assert f"/openpyxl-{version}-py2.py3-none-any.whl\", integrity: \"sha256-" in APP


def test_ecouteurs_globaux_des_pages_partent_avec_elles():
    """Un écouteur posé sur document par une page de calcul prend le signal de fin de vue, sinon il garde la page en mémoire."""
    comparer = (DOCS / "js" / "comparer.js").read_text(encoding="utf-8")
    dans_bloc = MACHINE[MACHINE.index("function blocCalcul(") :] + comparer[comparer.index("function monter(") :]
    poses = [ligne for ligne in dans_bloc.splitlines() if re.search(r"\b(document|petitEcran)\.addEventListener\(", ligne)]
    assert poses
    for ligne in poses:
        assert "signal:" in ligne, ligne.strip()


def test_katex_nest_pas_attendu_au_demarrage():
    assert not re.search(r"await\s+(katexPret|bibliotheque\(\"katex\")", APP)
