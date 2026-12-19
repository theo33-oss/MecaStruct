"""Page publique docs/verification.html (services/page_verification.py) : complète, échappée, sans ressource externe."""

import re
from pathlib import Path

import pytest

from mecastruct import __version__
from mecastruct.services import page_verification as pv
from mecastruct.services import verifications as v
from mecastruct.services.verifications_base import GENRES, ligne

DOCS = Path(__file__).resolve().parents[2] / "docs"
LIGNES = v.verifier()
PAGE = pv.rendre(LIGNES, v.resume(LIGNES), __version__)


def _rendre(lignes):
    return pv.rendre(lignes, v.resume(lignes), "0.0.0")


def _cas(ident="a", genre="formule", calculee=1.0, **autres):
    champs = {"page": "Poutres", "titre": "Titre", "donnees": "données", "formule": "f = 1", "reference": "Référence",
              "unite": "N", "justification": "", **autres}  # fmt: skip
    return ligne(ident, champs["page"], champs["titre"], champs["donnees"], champs["formule"], champs["reference"], 1.0,
                 calculee, champs["unite"], genre=genre, justification=champs["justification"])  # fmt: skip


def test_chaque_cas_une_fois():
    idents = re.findall(r'<tr id="cas-([^"]+)"', PAGE)
    assert sorted(idents) == sorted(x["id"] for x in LIGNES)
    assert len(idents) == len(set(idents))


def test_bilan_version_et_liens():
    r = v.resume(LIGNES)
    assert f'{r["ok"]}/{r["total"]} cas conformes' in PAGE
    assert f"Version {__version__}" in PAGE
    assert '<html lang="fr">' in PAGE and '<meta name="description"' in PAGE and 'href="icone.svg"' in PAGE
    for lien in ('href="index.html#/accueil"', 'href="index.html#/limites"', f'href="{pv.DEPOT}"'):
        assert lien in PAGE
    assert "python -m pytest -q tests/test_verifications.py" in PAGE
    assert not re.search(r"certifi|open[ -]source", PAGE, re.IGNORECASE)


def test_genres_presents_dans_l_ordre_avec_leur_portee():
    assert set(pv.PORTEES) == set(GENRES)
    page = _rendre([_cas(g, g, justification="parce que") for g in reversed(GENRES)])
    assert re.findall(r'<h2 id="genre-([a-z]+)"', page) == list(GENRES)
    assert all(pv.escape(pv.PORTEES[g]) in page for g in GENRES)
    assert "parce que" in page and "tolérance : " in page


def test_tableaux_avec_entetes():
    assert PAGE.count("<th>") == 0  # chaque en-tête dit sa portée (scope)
    assert PAGE.count('<th scope="row">') >= len(LIGNES)


def test_texte_echappe():
    mauvais = '<script>alert("x")</script> & co'
    champs = ("page", "titre", "donnees", "formule", "reference", "unite", "justification")
    page = _rendre([_cas(**{c: mauvais for c in champs})])
    assert "<script" not in page and 'alert("x")' not in page
    assert page.count("&lt;script&gt;") >= len(champs)
    assert '"><b>' not in _rendre([_cas('"><b>')])


def test_echec_affiche_en_rouge():
    page = _rendre([_cas("bon"), _cas("faux", calculee=2.0)])
    assert '<p class="bilan erreur">1/2 cas conformes : 1 en échec</p>' in page
    assert '<td class="verdict erreur">✗ hors tolérance</td>' in page
    assert '<p class="bilan succes">1/1 cas conformes</p>' in _rendre([_cas()])
    assert '<p class="bilan erreur">' in _rendre([])  # aucun cas : jamais en vert


def test_restes_d_arrondi_ne_changent_pas_la_page():
    assert _rendre([_cas(calculee=1.0 + 2e-15)]) == _rendre([_cas(calculee=1.0 - 3e-15)])
    assert _rendre([_cas(calculee=1.2345650000000001)]) == _rendre([_cas(calculee=1.2345649999999999)])


def test_aucune_ressource_externe_ni_script():
    assert "<script" not in PAGE and "@import" not in PAGE and "url(" not in PAGE
    assert re.findall(r'\ssrc="([^"]*)"', PAGE) == ["icone.svg"]
    liens = re.findall(r"<link [^>]*>", PAGE)
    assert [x for x in liens if 'rel="canonical"' not in x] == ['<link rel="icon" href="icone.svg" type="image/svg+xml">']


@pytest.mark.parametrize("selecteur,couleurs", [(":root", pv.CLAIR), (':root[data-theme="dark"]', pv.SOMBRE)])
def test_memes_couleurs_que_le_site(selecteur, couleurs):
    css = (DOCS / "style.css").read_text(encoding="utf-8")
    bloc = re.search(r"^" + re.escape(selecteur) + r" \{(.*?)^\}", css, re.MULTILINE | re.DOTALL).group(1)
    site = dict(re.findall(r"--([a-z-]+): (#[0-9A-Fa-f]{6})", bloc))
    assert {k: site[k] for k in couleurs} == couleurs


def test_fichier_publie_et_liens_vers_la_page():
    publie = (DOCS / "verification.html").read_text(encoding="utf-8")
    assert "<h1>Vérification</h1>" in publie and f"Version {__version__}" in publie
    for fichier in ("index.html", "js/accueil.js", "js/textes.js"):
        assert 'verification.html' in (DOCS / fichier).read_text(encoding="utf-8"), fichier
