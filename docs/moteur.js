"use strict";
// Moteur de calcul du site, dans un fil à part (Web Worker « module » : Pyodide refuse les fils classiques) : Pyodide, plotly
// allégé et le calcul MecaStruct (mecastruct.zip) y sont chargés et exécutés. La page ne se fige plus pendant le chargement
// ni pendant un calcul : elle envoie une demande et reçoit la réponse (app.js, une seule file de demandes).
// Messages reçus : { id, type, ... } ; réponse : { id, valeur } ou { id, erreur: { nom, message, fatal } }.
// Messages envoyés sans id : { etat: pas } (avancement du chargement, étapes 2 à 4).

let pyodide = null;
let pont = null;
let signalerPret, signalerEchec;
const pret = new Promise((ok, ko) => { signalerPret = ok; signalerEchec = ko; });
pret.catch(() => {}); // l'échec est rendu à la page par « demarrer », et chaque demande en attente le reçoit

// pyodide.js est lu avec son empreinte « integrity » (vérifiée par fetch : importScripts ne la vérifie pas), puis exécuté.
// Adresse principale, puis celle de secours (même fichier, même empreinte) si la première échoue ou reste muette 15 s.
// Rend le dossier de l'adresse qui a répondu : le reste (Python, paquets) vient du même endroit.
async function chargerPyodideJs({ adresse, secours, integrity }) {
  let texte, source, erreur;
  for (const a of [adresse, secours].filter(Boolean)) {
    try {
      const r = await fetch(a, { integrity, mode: "cors", credentials: "omit", signal: a !== secours && secours && AbortSignal.timeout ? AbortSignal.timeout(15000) : undefined });
      if (!r.ok) throw new Error("réponse " + r.status);
      texte = await r.text();
      source = a;
      break;
    } catch (e) { erreur = e; }
  }
  if (!source) throw new Error("chargement de « pyodide » impossible (" + (erreur && erreur.message ? erreur.message : erreur) + ")");
  (0, eval)(texte + "\n//# sourceURL=" + source); // portée globale : définit loadPyodide
  if (typeof self.loadPyodide !== "function") throw new Error("chargement de « pyodide » impossible");
  return source.slice(0, source.lastIndexOf("/") + 1);
}

// Une page d'erreur (404, 503) n'est pas une archive : la réponse doit être « ok » avant d'être lue.
const lire = (r, quoi) => { if (!r.ok) throw new Error(quoi + " : réponse " + r.status); return r; };

// Python compilé (.pyc) gardé par ce navigateur : Pyodide n'en écrit pas, et recompiler plotly, pandas et le calcul coûte
// plusieurs secondes à chaque visite. La clé change avec Pyodide, le calcul ou plotly. Facultatif : sans cache (navigation
// privée, stockage plein), Python compile comme avant. Compilé après le premier aperçu, par petits morceaux.
const CACHE_PYC = "mecastruct-pyc"; // jamais effacé par le service worker
const COMPILER = `
import asyncio, io, pathlib, py_compile, sys, zipfile
BIBLIOS = ("plotly", "_plotly_utils", "scipy", "numpy", "pandas", "dateutil", "pytz", "six")
async def compiler():
    tampon = io.BytesIO()
    # tout le calcul, même les pages pas encore ouvertes (leur première ouverture à la visite suivante ne compile plus rien)
    fichiers = sorted({str(p) for p in pathlib.Path("/app/mecastruct").rglob("*.py")} | {f for m in list(sys.modules.values()) if (f := getattr(m, "__file__", None)) and f.endswith(".py") and (f.startswith("/app/") or any(f"/site-packages/{b}/" in f or f.endswith(f"/site-packages/{b}.py") for b in BIBLIOS))})
    with zipfile.ZipFile(tampon, "w", zipfile.ZIP_DEFLATED, compresslevel=1) as z:
        for f in fichiers:
            c = py_compile.compile(f, doraise=True, invalidation_mode=py_compile.PycInvalidationMode.UNCHECKED_HASH)
            z.write(c, c.lstrip("/"))
            await asyncio.sleep(0)  # un calcul demandé entre-temps passe sans attendre la fin
    return tampon.getvalue()
await compiler()
`;
async function garderPyc(cle) {
  const cache = await caches.open(CACHE_PYC);
  const globales = pyodide.toPy({});
  const resultat = await pyodide.runPythonAsync(COMPILER, { globals: globales });
  const octets = resultat.toJs();
  resultat.destroy();
  globales.destroy();
  for (const ancien of await cache.keys()) await cache.delete(ancien);
  await cache.put(cle, new Response(octets));
  return true;
}

async function demarrer({ pyodideJs, paquets, zip, plotly, clePyc, utilisateur }) {
  const mesures = {};
  const chrono = async (nom, travail) => { const t = performance.now(); try { return await travail(); } finally { mesures[nom] = Math.round(performance.now() - t); } };
  // les archives (calcul, plotly allégé) partent tout de suite, en parallèle de Pyodide ; lues plus tard, déjà arrivées
  const archiveZip = fetch(zip).then((r) => lire(r, "mecastruct.zip").arrayBuffer());
  const archivePlotly = fetch(plotly).then((r) => lire(r, "plotly").arrayBuffer());
  for (const p of [archiveZip, archivePlotly]) p.catch(() => {}); // l'erreur est traitée à l'attente, plus bas
  const pyc = (async () => (await (await caches.open(CACHE_PYC)).match(clePyc))?.arrayBuffer())().catch(() => undefined); // undefined : on compile
  let compile = false, formulaires, base;
  try {
    // numpy et pandas chargés avec Pyodide : un seul passage, sans micropip
    pyodide = await chrono("python", async () => {
      base = await chargerPyodideJs(pyodideJs);
      return self.loadPyodide({ indexURL: base, packages: paquets });
    });
    await chargerPaquets(paquets); // rien à faire si tout est arrivé ; sinon un second essai, puis une erreur claire
    postMessage({ etat: 3 });
    await chrono("plotly", async () => {
      pyodide.unpackArchive(await archivePlotly, "zip", { extractDir: dossierPaquets() });
      pyodide.runPython("import importlib; importlib.invalidate_caches()");
    });
    postMessage({ etat: 4 });
    await chrono("mecastruct", async () => {
      pyodide.unpackArchive(await archiveZip, "zip", { extractDir: "/app" });
      pyodide.runPython("import sys; sys.path.insert(0, '/app')");
      const gardes = await pyc;
      if (gardes) pyodide.unpackArchive(gardes, "zip", { extractDir: "/" });
      compile = !gardes && typeof caches !== "undefined";
      pont = pyodide.pyimport("mecastruct.pont");
      // ajouts de l'utilisateur (matériaux, profilés) gardés par la page : rejoués avant tout calcul
      if (utilisateur) pont.appeler("base.restaurer", utilisateur);
      formulaires = pont.appeler("formulaires"); // premier appel : charge les modules de calcul
    });
  } catch (e) {
    try { await caches.delete(CACHE_PYC); } catch (x) { /* pas de cache */ } // « Réessayer » repart sans .pyc gardés
    signalerEchec(e);
    throw e;
  }
  signalerPret();
  return { mesures, formulaires, compile, base };
}

const dossierPaquets = () => pyodide.runPython("import site; site.getsitepackages()[0]");
const adresses = () => performance.getEntriesByType("resource").map((r) => r.name);

// loadPackage ne lève pas d'erreur quand un téléchargement échoue, et note un paquet comme chargé même si une de ses
// dépendances manque : les absents (dépendances comprises, d'après pyodide-lock.json) sont donc contrôlés ici, et redemandés
// à l'appel suivant.
const nomPaquet = (n) => n.toLowerCase().replace(/_/g, "-");
function paquetsAbsents(noms) {
  const charges = new Set(Object.keys(pyodide.loadedPackages || {}).map(nomPaquet));
  const connus = pyodide.lockfile.packages, vus = new Set(), pile = noms.map(nomPaquet);
  while (pile.length) {
    const nom = pile.pop();
    if (vus.has(nom)) continue;
    vus.add(nom);
    pile.push(...((connus[nom] && connus[nom].depends) || []).map(nomPaquet));
  }
  return [...vus].filter((n) => !charges.has(n));
}
async function chargerPaquets(noms) {
  const manquants = paquetsAbsents(noms);
  if (!manquants.length) return;
  const erreurs = [];
  await pyodide.loadPackage(manquants, { errorCallback: (m) => erreurs.push(m) });
  const absents = paquetsAbsents(noms);
  if (absents.length) throw new Error("bibliothèque non chargée : " + absents.join(", ") + (erreurs.length ? " (" + erreurs.join(" ") + ")" : ""));
}

// Paquets d'une page (scipy, shapely…) ; `roues` : paquets à adresse fixe (app.js, ROUES : scipy allégé, openpyxl), déballés
// directement, sans micropip ni question à PyPI : gardés, ils servent aussi hors ligne.
async function paquets(noms, roues = {}) {
  await chargerPaquets(noms.filter((n) => !roues[n]));
  for (const nom of noms.filter((n) => roues[n])) {
    for (const { src, integrity } of roues[nom]) {
      const r = lire(await fetch(src, { integrity, mode: "cors", credentials: "omit" }), nom);
      pyodide.unpackArchive(await r.arrayBuffer(), "wheel", { extractDir: dossierPaquets() });
    }
    pyodide.runPython("import importlib; importlib.invalidate_caches()");
    pyodide.pyimport(nom).destroy(); // déballé mais inutilisable : erreur ici, pas au moment de l'export
  }
  return true;
}

async function traiter(d) {
  switch (d.type) {
    case "demarrer": return demarrer(d);
    // fonction du pont : exécutée d'un bloc (la page n'en envoie qu'une à la fois, dans l'ordre de sa file)
    case "appel": await pret; return pont.appeler(d.ident, d.texte);
    case "charger": await pret; pont.charger(d.famille); return true;
    case "paquets": await pret; return paquets(d.noms, d.roues);
    case "charges": await pret; return Object.keys(pyodide.loadedPackages || {});
    case "pyc": await pret; return garderPyc(d.cle);
    case "adresses": return adresses();
    case "python": { // essais et console : await App.python("1 + 1")
      await pret;
      const v = await pyodide.runPythonAsync(d.code);
      if (v && typeof v.toJs === "function") { const j = v.toJs({ dict_converter: Object.fromEntries }); v.destroy(); return j; }
      return v;
    }
    default: throw new Error("demande inconnue : " + d.type);
  }
}

let arret = null; // Pyodide arrêté (mémoire saturée, erreur fatale) : toute demande suivante reçoit la même erreur
self.onmessage = async (e) => {
  const d = e.data;
  try {
    if (arret) throw arret;
    postMessage({ id: d.id, valeur: await traiter(d) });
  } catch (err) {
    const texte = String((err && err.message) || err);
    // plus aucun calcul ne peut aboutir avant un rechargement de la page
    const fatal = Boolean(err && err.pyodide_fatal_error) || /pyodide_fatal_error|fatal error|fatally failed/i.test(texte);
    if (fatal && !arret) arret = err;
    postMessage({ id: d.id, erreur: { nom: (err && err.name) || "Error", message: texte, fatal } });
  }
};
