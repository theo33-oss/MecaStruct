"""Sources en ligne pour valider (data/sources_web.json) : format du fichier, lecture, pont, exports et bloc du site."""

import json
import re
import subprocess
import sys
from pathlib import Path

import pytest

from mecastruct.pont import noyau
from mecastruct.services import export_texte, sources

APPLI = Path(__file__).resolve().parents[1]
RACINE = APPLI.parent
DONNEES = json.loads((APPLI / "data" / "sources_web.json").read_text(encoding="utf-8"))
JS = (RACINE / "docs" / "js" / "sources_web.js").read_text(encoding="utf-8")
FUSION = APPLI / "tools" / "fusionner_sources_web.py"

ESSAI = {
    "verifie_le": "2026-12-20",
    "calculs": {
        "fil": {"niveau": "recoupe_2_sources", "remarque": "Remarque d'essai.", "sources": [
            {"titre": "Source A", "editeur": "Éditeur A", "url": "https://exemple.org/a", "acces": "libre",
             "passage": "tableau 3", "confirme": "As = 58,0 mm²", "ecart": ""},
            {"titre": "Source B", "editeur": "Éditeur B", "url": "https://exemple.org/b", "acces": "payant",
             "passage": "§ 5.5", "confirme": "même formule", "ecart": "arrondi différent"}]},
        "conv": {"niveau": "une_seule", "remarque": "", "sources": [
            {"titre": "BIPM", "editeur": "BIPM", "url": "https://exemple.org/si", "acces": "libre", "passage": "ch. 2",
             "confirme": "unités SI", "ecart": ""}]},
    },
}  # fmt: skip


@pytest.fixture
def essai(monkeypatch):
    monkeypatch.setattr(sources, "_sources_web_json", lambda: ESSAI)
    return ESSAI


def tous_les_idents() -> set[str]:
    noyau.tous_formulaires()
    noyau.charger("structures")
    return set(noyau.tous_formulaires()) | set(sources.IDENTS_SANS_FORMULAIRE)


# ------------------------------------------------------------------ fichier livré


def test_format_du_fichier():
    assert set(DONNEES) == {"verifie_le", "calculs"}
    assert re.fullmatch(r"\d{4}-\d{2}-\d{2}", DONNEES["verifie_le"])
    assert isinstance(DONNEES["calculs"], dict)


@pytest.mark.parametrize("ident", sorted(DONNEES["calculs"]) or ["(aucun)"])
def test_chaque_calcul(ident):
    if ident == "(aucun)":
        pytest.skip("aucune source en ligne pour l'instant")
    e = DONNEES["calculs"][ident]
    assert e["niveau"] in sources.NIVEAUX
    assert e["sources"] or e["remarque"], "ni source ni remarque"
    urls = [s["url"] for s in e["sources"]]
    assert len(urls) == len(set(urls)), "adresse en double"
    for s in e["sources"]:
        assert set(s) == {"titre", "editeur", "url", "acces", "passage", "confirme", "ecart"}
        assert s["url"].startswith("https://") and not re.search(r'[\s"<>]', s["url"]), s["url"]
        assert s["titre"] and s["passage"] and s["confirme"], s["url"]
        assert s["acces"] in sources.ACCES, s["acces"]


def test_identifiants_connus_du_site():
    inconnus = set(DONNEES["calculs"]) - tous_les_idents()
    assert not inconnus, f"identifiants absents des formulaires du pont : {sorted(inconnus)}"


# ------------------------------------------------------------------ lecture, pont, exports


def test_lecture_et_formulaire(essai):
    w = sources.sources_web("fil")
    assert w["verifie_le"] == "2026-12-20" and len(w["sources"]) == 2 and w["niveau"] == "recoupe_2_sources"
    assert sources.sources_web("rlt") is None
    w["sources"].clear()  # copie : le cache ne change pas
    assert len(sources.sources_web("fil")["sources"]) == 2
    f = sources.avec_sources({"fil": {"note": ""}, "rlt": {"note": ""}})
    assert f["fil"]["sources_web"]["sources"][1]["url"] == "https://exemple.org/b"
    assert "sources_web" not in f["rlt"]


def test_pont_pages_sans_formulaire(essai):
    r = json.loads(noyau.appeler("sources_web", json.dumps({"ident": "conv"})))
    assert r["ok"] and r["sortie"]["sources"][0]["titre"] == "BIPM"
    r = json.loads(noyau.appeler("sources_web", json.dumps({"ident": "base_profiles"})))
    assert r["ok"] and r["sortie"] is None


def test_bloc_notes(essai):
    lignes = sources.lignes_sources_web("fil")
    assert lignes[0].startswith("Sources en ligne pour valider (recoupé par 2 sources, vérifié le 2026-12-20)")
    assert "- Source A — https://exemple.org/a" in lignes and lignes[-1] == "Remarque : Remarque d'essai."
    t = export_texte.texte("Filetage", {"groupes": []}, {}, {"status": "", "ok": True}, [], ident="fil")
    annexes = t.split("ANNEXES : RÉFÉRENCES")[1]
    assert "Source B — https://exemple.org/b" in annexes
    assert sources.lignes_sources_web("rlt") == []


def test_note_de_calcul(essai, monkeypatch):
    from mecastruct.services import validation_report as vr

    monkeypatch.setitem(sources.IDENT_DE_CLE, "Fil", "fil")
    h = vr._annexesHTML([("Filetage", "Fil")])
    assert '<a href="https://exemple.org/a" rel="noopener noreferrer">Source A</a>' in h
    assert "Écart avec l'application : arrondi différent" in h and "Recoupé par 2 sources" in h


# ------------------------------------------------------------------ site


def test_js_et_python_s_accordent():
    for nom, dico in (("NIVEAUX", sources.NIVEAUX), ("ACCES", sources.ACCES)):
        bloc = re.search(rf"const {nom} = \{{([^}}]*)\}}", JS).group(1)
        assert dict(re.findall(r'(\w+): "([^"]+)"', bloc)) == dico, nom
    assert "innerHTML" not in JS and 'rel: "noopener noreferrer"' in JS and 'target: "_blank"' in JS
    machine = (RACINE / "docs" / "js" / "machine.js").read_text(encoding="utf-8")
    assert "App.sourcesWeb.bloc(f.sources_web)" in machine
    for fichier, ident in (("convertisseur.js", "conv"), ("base.js", "base_materiaux"), ("base.js", "base_profiles")):
        assert f'App.sourcesWeb.poser(' in (RACINE / "docs" / "js" / fichier).read_text(encoding="utf-8")
        assert f'"{ident}"' in (RACINE / "docs" / "js" / fichier).read_text(encoding="utf-8")


def test_module_charge_avant_les_pages():
    page = (RACINE / "docs" / "index.html").read_text(encoding="utf-8")
    ordre = [m for m in re.findall(r'src="js/([a-z_]+)\.js', page)]
    assert ordre.index("sources_web") < min(ordre.index(x) for x in ("machine", "convertisseur", "base"))


# ------------------------------------------------------------------ fusion des notes


def _fusion(dossier: Path, sortie: Path):
    return subprocess.run([sys.executable, str(FUSION), str(dossier), "--sortie", str(sortie)],
                          capture_output=True, text=True, encoding="utf-8", errors="replace", cwd=APPLI)  # fmt: skip


def test_fusion(tmp_path):
    notes = tmp_path / "notes"
    notes.mkdir()
    src = lambda url, **k: {"titre": "T", "editeur": "E", "url": url, "acces": "libre", "passage": "p. 3", "confirme": "c", **k}  # noqa: E731
    (notes / "filetage.json").write_text(json.dumps({"groupe": "filetage", "verifie_le": "2026-12-18", "calculs": {
        "fil": {"niveau": "une_seule", "sources": [src("https://a.org/1"), src("https://a.org/1"), src("http://a.org/2"),
                                                   src("https://a.org/3", passage=""), src("https://a.org/4", acces="Accès libre")]},
        "inconnu": {"sources": [src("https://a.org/5")]}}}), encoding="utf-8")  # fmt: skip
    (notes / "liaisons.json").write_text(json.dumps({"groupe": "liaisons", "verifie_le": "2026-12-19", "calculs": {
        "rlt": {"sources": [src("https://b.org/1"), src("https://b.org/2")]}}}), encoding="utf-8")  # fmt: skip
    avant = {f.name: f.read_bytes() for f in notes.iterdir()}
    sortie = tmp_path / "sources_web.json"
    r = _fusion(notes, sortie)
    assert r.returncode == 1, r.stdout + r.stderr  # des sources refusées : code 1, le reste est écrit
    d = json.loads(sortie.read_text(encoding="utf-8"))
    assert d["verifie_le"] == "2026-12-19" and set(d["calculs"]) == {"fil", "rlt"}
    assert [s["url"] for s in d["calculs"]["fil"]["sources"]] == ["https://a.org/1", "https://a.org/4"]
    assert d["calculs"]["fil"]["sources"][1]["acces"] == "libre"
    assert d["calculs"]["rlt"]["niveau"] == "recoupe_2_sources"  # niveau déduit du nombre de sources
    assert "http://a.org/2" in r.stdout and "https://a.org/3" in r.stdout and "inconnu" in r.stdout
    assert {f.name: f.read_bytes() for f in notes.iterdir()} == avant  # notes jamais modifiées
    # identifiant présent dans deux fichiers : rien n'est écrit
    (notes / "autre.json").write_text(json.dumps({"calculs": {"rlt": {"remarque": "x"}}}), encoding="utf-8")
    sortie.unlink()
    assert _fusion(notes, sortie).returncode == 2 and not sortie.exists()


def test_fusion_sans_notes(tmp_path):
    sortie = tmp_path / "s.json"
    r = _fusion(tmp_path / "absent", sortie)
    assert r.returncode == 0 and json.loads(sortie.read_text(encoding="utf-8"))["calculs"] == {}
