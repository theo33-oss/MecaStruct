"""Textes montrés au public : ni notes de travail ni noms de code, pressions de matage en MPa, nombres à la française."""

import json
import re
from pathlib import Path

from mecastruct.core.nombres import html_fr, nombre, texte_fr
from mecastruct.pont.machines import _formulaires
from mecastruct.pont.noyau import appeler

DATA = Path(__file__).resolve().parents[1] / "data"
NOTES = re.compile(r"golden|docstring|\.py\b|temps imparti|par l'auteur|à trancher|à relire|[Ss]uite donnée|\bLIMITES\.md|\bbrief\b")


def test_aucune_note_interne_dans_les_donnees_publiques():
    for nom in ("sources_web.json", "materials.json"):
        texte = (DATA / nom).read_text(encoding="utf-8")
        assert not NOTES.findall(texte), nom


def test_pressions_de_matage_en_mpa():
    table = json.loads(appeler("base.catalogue", "{}"))["sortie"]["matage"]
    assert table["entetes"][2:4] == ["Pmin (MPa)", "Pmax (MPa)"]
    assert all(float(c.replace(",", ".").replace(" ", "")) < 1000 for ligne in table["lignes"] for c in ligne[2:4])


def test_notation_francaise():
    assert nombre(10414.241) == "10 414" and nombre(-6.147e-18) == "0" and nombre(1.336e7, 4) == "13 360 000"
    assert texte_fr("v0 = -6.147e-18 m, I = 1.336e+07 mm⁴") == "v0 = 0 m, I = 1,336·10⁷ mm⁴"
    assert texte_fr("Ty(s) = 10414.241*s - 44576.057") == "Ty(s) = 10 414,241·s − 44 576,057"
    assert texte_fr("M10 classe 8.8, EN 1993-1-1 § 6.3.2, F = 2.5 kN") == "M10 classe 8.8, EN 1993-1-1 § 6.3.2, F = 2,5 kN"
    assert html_fr('<td title="1.5">14.4 mm $a = 2.5$</td>') == '<td title="1.5">14,4 mm $a = 2{,}5$</td>'


def test_diametre_nul_refuse_sur_ajustements():
    d = _formulaires()["aju"]["groupes"][0]["champs"][0]
    assert d["id"] == "d" and d["minExclu"] and d["min"] == 0
