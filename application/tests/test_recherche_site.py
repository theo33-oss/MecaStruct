"""Recherche du site (docs/js/recherche.js) : requêtes réalistes et page attendue en première position.

Ouvre le site dans Chromium (Playwright) ; ignoré si Playwright ou Chromium manque.
"""
import functools
import http.server
import threading
from pathlib import Path

import pytest

sync_api = pytest.importorskip("playwright.sync_api")

DOCS = Path(__file__).resolve().parents[2] / "docs"

# requête -> (page, onglet) attendu en premier ; onglet "" = n'importe lequel
ATTENDU = {
    "rulement": ("roulements", ""),
    "roulemnet": ("roulements", ""),
    "roulement 6205": ("roulements", ""),
    "roulement à billes": ("roulements", ""),
    "IPE 200": ("poutres", ""),
    "IPE200": ("poutres", ""),
    "engrenage droit": ("engrenages", ""),
    "vis": ("filetage", "fil"),
    "filetage": ("filetage", "fil"),
    "M10": ("filetage", "fil"),
    "M12": ("filetage", "fil"),
    "vis M10": ("filetage", "fil"),
    "boulon": ("filetage", "fil"),
    "couple de serrage": ("filetage", "fil"),
    "H7/g6 30": ("ajustements", ""),
    "tolérance": ("ajustements", ""),
    "poutre sur deux appuis": ("poutres", ""),
    "young": ("base", "mat"),
    "section rectangulaire": ("sections-page", ""),
    "convertir mpa en psi": ("convertisseur", ""),
    "ISO 281": ("roulements", "rlt"),
    "von mises": ("tenseurs", ""),
}


@pytest.fixture(scope="module")
def page():
    gestionnaire = functools.partial(http.server.SimpleHTTPRequestHandler, directory=str(DOCS))
    serveur = http.server.ThreadingHTTPServer(("127.0.0.1", 0), gestionnaire)
    gestionnaire.func.log_message = lambda *a, **k: None
    threading.Thread(target=serveur.serve_forever, daemon=True).start()
    try:
        with sync_api.sync_playwright() as p:
            try:
                navigateur = p.chromium.launch()
            except Exception as e:  # Chromium non installé
                pytest.skip(f"Chromium indisponible : {e}")
            contexte = navigateur.new_context(service_workers="block")
            pg = contexte.new_page()
            pg.goto(f"http://127.0.0.1:{serveur.server_address[1]}/index.html#/accueil")
            pg.wait_for_function("typeof App!=='undefined' && App.recherche", timeout=120000)
            yield pg
            navigateur.close()
    finally:
        serveur.shutdown()


def test_requetes_realistes(page):
    sortie = page.evaluate(
        "(Q) => Q.map(q => [q, App.recherche.chercher(q).slice(0, 1).map(e => [e.page, e.calc])])", list(ATTENDU))
    ecarts = []
    for q, premier in sortie:
        pg, calc = ATTENDU[q]
        if not premier or premier[0][0] != pg or (calc and premier[0][1] != calc):
            ecarts.append((q, premier))
    assert not ecarts, ecarts


def test_requete_incomprehensible_sans_resultat(page):
    assert page.evaluate("App.recherche.chercher('xyzzy').length") == 0
