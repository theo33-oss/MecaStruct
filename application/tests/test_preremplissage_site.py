"""Site : requêtes qui remplissent les champs (« H7/g6 30 », « 200 MPa psi »), tâches courantes de l'accueil, « Reprendre »,
« Revenir à l'exemple », convertisseur en une ligne et glossaire gardé (docs/js/recherche.js, accueil.js, machine.js,
convertisseur.js, glossaire.js).

Ouvre le site dans Chromium (Playwright) ; ignoré si Playwright ou Chromium manque.
"""
import functools
import http.server
import threading
from pathlib import Path

import pytest

sync_api = pytest.importorskip("playwright.sync_api")

DOCS = Path(__file__).resolve().parents[2] / "docs"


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
            contexte = navigateur.new_context(service_workers="block", viewport={"width": 1440, "height": 900})
            pg = contexte.new_page()
            erreurs = []
            pg.on("pageerror", lambda e: erreurs.append(str(e)))
            pg.goto(f"http://127.0.0.1:{serveur.server_address[1]}/index.html#/accueil")
            pg.wait_for_function("typeof App!=='undefined' && App.pret", timeout=180000)
            pg.erreurs = erreurs
            yield pg
            navigateur.close()
    finally:
        serveur.shutdown()


def champ(page, ident):
    return page.wait_for_selector(f'#contenu [data-id="{ident}"]', timeout=60000)


def chercher(page, texte):
    page.evaluate("App.recherche.ouvrir()")
    page.fill("#recherche-champ", texte)
    page.wait_for_timeout(100)
    page.press("#recherche-champ", "Enter")


def test_grammaire_ajustement(page):
    lu = page.evaluate("""() => ["H7/g6 30", "Ø30 H7/g6", "h7/g6 pour d = 30 mm", "H7/g6", "H7/g6 30 40", "flèche", "30"]
        .map((q) => { const r = App.recherche.lireAjustement(q); return r ? r.valeurs : null; })""")
    assert lu[0] == {"alesage": "H", "qa": 7, "arbre": "g", "qb": 6, "d": 30}
    assert lu[1] == lu[0] and lu[2] == lu[0]
    assert lu[3] == {"alesage": "H", "qa": 7, "arbre": "g", "qb": 6}  # sans diamètre : celui de la saisie reste
    assert lu[4:] == [None, None, None]  # grammaire non reconnue : recherche habituelle


def test_grammaire_conversion(page):
    lu = page.evaluate("""async () => {
        const g = (await App.calculer("conv.catalogue")).sortie.grandeurs;
        return ["200 MPa psi", "200 MPa en psi", "1,5 kN.m en lbf·ft", "20 degC en °F", "200 pommes psi", "200 MPa", "MPa psi"]
          .map((q) => { const r = App.recherche.lireConversion(q, g); return r ? r.valeurs : null; });
    }""")
    assert lu[0] == {"grandeur": "Contrainte et pression", "valeur": 200, "de": "MPa", "vers": "psi"}
    assert lu[1] == lu[0]
    assert lu[2] == {"grandeur": "Moment", "valeur": 1.5, "de": "kN·m", "vers": "lbf·ft"}
    assert lu[3]["grandeur"] == "Température absolue" and lu[3]["de"] == "°C"
    assert lu[4:] == [None, None, None]


def test_recherche_h7g6_remplit_ajustements_puis_annuler(page):
    page.goto(page.url.split("#")[0] + "#/accueil")
    page.wait_for_function("App.pret", timeout=60000)
    chercher(page, "H7/g6 30")
    page.wait_for_function("location.hash === '#/ajustements'")
    page.wait_for_selector("#contenu .compris", timeout=60000)
    assert champ(page, "d").input_value() == "30"
    assert champ(page, "alesage").input_value() == "H" and champ(page, "arbre").input_value() == "g"
    assert champ(page, "qb").input_value() == "6"
    texte = page.inner_text("#contenu .compris")
    assert "Compris" in texte and "Ø30" in texte and "H7" in texte and "g6" in texte
    avant = page.evaluate("App.saisieGardee('aju', {d: 0}).d")
    assert avant == 30
    page.click("#contenu .compris button")
    page.wait_for_function("!document.querySelector('#contenu .compris')")
    assert champ(page, "d").input_value() != "30"


def test_valeur_hors_bornes_refusee_par_la_validation(page):
    page.evaluate("App.preRemplir('ajustements', 'aju', {d: 5000}, 'Ø5000 mm')")
    page.wait_for_selector("#contenu .compris", timeout=60000)
    d = champ(page, "d")
    assert d.input_value() == "5000"
    page.wait_for_function("document.querySelector('#contenu [data-id=\"d\"]').classList.contains('invalide')", timeout=5000)
    page.click("#contenu .compris button")  # Annuler


def test_recherche_conversion_remplit_le_convertisseur(page):
    chercher(page, "200 MPa psi")
    page.wait_for_function("location.hash === '#/convertisseur'")
    page.wait_for_selector("#contenu .compris", timeout=60000)
    page.wait_for_function("document.querySelector('#contenu .verdict') && document.querySelector('#contenu .verdict').textContent.includes('psi')", timeout=20000)
    assert "200 MPa" in page.inner_text("#contenu .verdict")


def test_convertisseur_en_une_ligne(page):
    page.fill("#conv-ligne", "10 kN en lbf")
    page.wait_for_function("document.querySelector('#contenu .verdict').textContent.includes('lbf')", timeout=20000)
    assert "Compris" in page.inner_text("#conv-ligne-aide")
    page.fill("#conv-ligne", "dix choux")
    page.press("#conv-ligne", "Enter")
    assert "Non compris" in page.inner_text("#conv-ligne-aide")


def test_taches_courantes_et_reprendre(page):
    page.evaluate("location.hash = '#/accueil'")
    page.wait_for_selector(".taches-liste a", timeout=30000)
    assert 6 <= page.locator(".taches-liste li").count() <= 8
    assert "Reprendre : Convertisseur" in page.inner_text("#contenu .reprendre")
    page.click("text=Quel couple de serrage pour une vis M10 8.8 ?")
    page.wait_for_function("location.hash === '#/filetage'")
    page.wait_for_selector("#contenu .compris", timeout=90000)
    assert champ(page, "filetage").input_value() == "M10" and champ(page, "classe").input_value() == "8.8"
    page.evaluate("location.hash = '#/accueil'")
    page.click("text=Quelle durée de vie pour un roulement à billes, Fr = 2 kN à 1 500 tr/min ?")
    page.wait_for_selector("#contenu .compris", timeout=60000)
    assert champ(page, "Fr").input_value().replace("\u202f", "").replace(" ", "") == "2000"
    assert champ(page, "N").input_value().replace("\u202f", "").replace(" ", "") == "1500"


def test_revenir_a_l_exemple(page):
    page.evaluate("location.hash = '#/paliers'")
    d = champ(page, "d")
    d.fill("37")
    page.wait_for_timeout(400)
    page.evaluate("location.hash = '#/accueil'")
    page.wait_for_selector(".taches-liste a")
    page.evaluate("location.hash = '#/paliers'")
    bouton = page.wait_for_selector("#contenu .vos-valeurs button", timeout=30000)
    assert champ(page, "d").input_value() == "37"
    bouton.click()
    page.wait_for_function("document.querySelector('#contenu [data-id=\"d\"]').value !== '37'")
    assert page.locator("#contenu .message button", has_text="Annuler").count() == 1  # annulation possible


def test_glossaire_garde_le_filtre_et_tache_lcr(page):
    page.evaluate("location.hash = '#/accueil'")
    page.click("text=Que veut dire Lcr ?")
    page.wait_for_selector("#glossaire-filtre", timeout=90000)
    assert page.input_value("#glossaire-filtre") == "Lcr"
    page.fill("#glossaire-filtre", "module")
    page.evaluate("location.hash = '#/accueil'")
    page.wait_for_selector(".taches-liste a")
    page.evaluate("location.hash = '#/glossaire'")
    page.wait_for_selector("#glossaire-filtre", timeout=5000)  # gardé : pas de nouveau calcul
    assert page.input_value("#glossaire-filtre") == "module"


def test_aucune_erreur_javascript(page):
    assert page.erreurs == []
