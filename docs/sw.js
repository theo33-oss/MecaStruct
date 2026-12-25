"use strict";
// Service worker : le site reste utilisable sans Internet après une première visite.
// Fichiers du site à adresse versionnée (?v=empreinte du contenu) : copie gardée d'abord, une nouvelle version a une autre adresse.
// Pas encore gardée : le réseau, sans limite de temps ; la copie d'une autre version ne sert que si le réseau échoue vraiment
// (sur une connexion lente, elle mélangeait une page récente et d'anciens scripts).
// Les autres (la page elle-même…) : réseau d'abord (toujours la dernière version, 4 s au plus), copie gardée pour le hors ligne.
// ?verif= et ?maj= (usage unique, horodatage) : toujours le réseau, jamais gardés.
// Bibliothèques (CDN : Pyodide, plotly.js, KaTeX, paquets PyPI ; dossier paquets/ : plotly et scipy allégés) : copie gardée d'abord,
// d'une version du site à l'autre ; le cache des CDN porte la version et la distribution de Pyodide, les autres sont effacés.
// Première visite : ce qui est chargé avant l'installation ne passe pas par ici ; la page envoie ensuite la liste des adresses
// (message « precache », après « prêt »), prises dans le cache HTTP du navigateur sans nouveau téléchargement.
// Le moteur de calcul (moteur.js?v=…, fil à part) passe aussi par ici : ses demandes (Pyodide, archives, paquets) suivent
// les mêmes règles, et la page envoie aussi la liste de ce qu'il a téléchargé.
// Le numéro VERSION change avec construire_web.py (même empreinte que le build : zip, plotly, scripts dont moteur.js,
// style.css) : les anciennes copies sont effacées. Le cache du Python compilé (mecastruct-pyc, tenu par le moteur) n'est
// jamais effacé ici.

const VERSION = "mecastruct-1.7.0-d0957874";
const CDN_CACHE = "mecastruct-cdn-314.0.8-pyc"; // posé par construire_web.py : version et distribution de Pyodide ; adresses à version figée
const CDN = ["https://cdn.jsdelivr.net/", "https://fastly.jsdelivr.net/", "https://cdnjs.cloudflare.com/", "https://unpkg.com/", "https://files.pythonhosted.org/", "https://pypi.org/"];

const estCdn = (url) => CDN.some((c) => url.startsWith(c));
// roues que le site ne charge plus (remplacées par paquets/ ou inutiles) : 90 Mo rendus aux visiteurs qui les avaient gardées
const ABANDONNEES = /\/pyodide\/.*\/(scipy|sympy|mpmath|narwhals|packaging)-[^/]*\.whl$/;

const estPaquet = (url) => url.startsWith(self.registration.scope + "paquets/");

// Copies en cours d'écriture : precacher les attend au lieu de retélécharger un gros fichier pas encore rangé (pandas, 5 Mo).
const ecritures = new Map(); // adresse → promesse
function garder(e, cache, rep) {
  const url = e.request.url;
  const p = cache.put(e.request, rep.clone()).catch(() => { /* stockage plein : la réponse sert quand même */ }).finally(() => ecritures.delete(url));
  ecritures.set(url, p);
  try { e.waitUntil(p); } catch (x) { /* réponse déjà rendue (copie servie au bout de 4 s) : l'écriture suit son cours */ }
}

async function precacher(adresses, page, build, paquets) {
  const portee = self.registration.scope;
  for (const url of new Set(adresses)) {
    const externe = estCdn(url);
    if (!externe && !url.startsWith(portee)) continue;
    try {
      const cache = await caches.open(externe || estPaquet(url) ? CDN_CACHE : VERSION);
      await ecritures.get(url);
      if (await cache.match(url)) continue;
      // déjà dans le cache HTTP du navigateur (force-cache) : rien n'est retéléchargé, et c'est le contenu que la page a reçu
      const rep = await fetch(url, url === page ? { cache: "no-cache" } : { mode: "cors", credentials: "omit", cache: "force-cache",
        signal: AbortSignal.timeout ? AbortSignal.timeout(60000) : undefined }); // un CDN muet ne retient pas les adresses suivantes
      if (!rep.ok) continue;
      // page plus récente que les scripts gardés (mise en ligne entre-temps) : elle serait cassée hors ligne
      if (url === page && !(await rep.clone().text()).includes(`name="build" content="${build}"`)) continue;
      await cache.put(url, rep);
    } catch (e) { /* hors ligne ou stockage plein : les autres adresses sont tentées */ }
  }
  // les paquets allégés d'anciennes versions ne servent plus (`paquets` : ceux de cette version, même pas encore demandés ;
  // absent : page restée sur la version précédente, qui a encore besoin des siennes)
  const cdn = await caches.open(CDN_CACHE);
  for (const req of await cdn.keys()) if ((estPaquet(req.url) && !(paquets || adresses).includes(req.url)) || (paquets && ABANDONNEES.test(req.url))) await cdn.delete(req);
}

self.addEventListener("message", (e) => {
  const d = e.data;
  if (d && d.type === "precache" && Array.isArray(d.adresses)) e.waitUntil(precacher(d.adresses, d.page, d.build, d.paquets));
});

self.addEventListener("install", () => self.skipWaiting());
self.addEventListener("activate", (e) => {
  e.waitUntil((async () => {
    // seulement les copies de MecaStruct : l'origine (…github.io) est partagée avec d'autres projets, dont les caches restent intacts
    for (const nom of await caches.keys()) if (nom.startsWith("mecastruct-") && nom !== VERSION && nom !== CDN_CACHE && nom !== "mecastruct-pyc") await caches.delete(nom);
    await self.clients.claim();
  })());
});

self.addEventListener("fetch", (e) => {
  const req = e.request;
  if (req.method !== "GET") return;
  const url = req.url;
  if (estCdn(url) || estPaquet(url)) {
    e.respondWith((async () => {
      const cache = await caches.open(CDN_CACHE);
      const garde = await cache.match(req);
      if (garde) return garde;
      const rep = await fetch(req);
      if (rep.ok) garder(e, cache, rep);
      return rep;
    })());
  } else if (url.startsWith(self.registration.scope)) {
    e.respondWith((async () => {
      // vérification de version (?verif=) et actualisation forcée (?maj=) : toujours le réseau, jamais gardées en copie
      if (/[?&](verif|maj)=/.test(url)) return fetch(req);
      const cache = await caches.open(VERSION);
      // adresse versionnée (?v=empreinte) : son contenu ne change jamais, la copie répond d'abord
      const versionnee = /[?&]v=[0-9a-f]{8}$/.test(url);
      if (versionnee) {
        const garde = await cache.match(req);
        if (garde) return garde;
      }
      const copie = () => cache.match(req, { ignoreSearch: !url.includes("mecastruct.zip") });
      const reseau = fetch(req).then((rep) => {
        if (rep.ok) garder(e, cache, rep);
        return rep;
      });
      reseau.catch(() => {}); // si la copie répond la première, l'échec tardif du réseau n'est pas une erreur
      if (versionnee) return reseau.catch(async (err) => { const garde = await copie(); if (garde) return garde; throw err; });
      // réseau d'abord, mais pas plus de 4 s : au-delà, la copie gardée répond (connexion très lente = presque hors ligne)
      let minuterie;
      const delai = new Promise((_, ko) => { minuterie = setTimeout(() => ko(new Error("délai")), 4000); });
      try {
        return await Promise.race([reseau, delai]);
      } catch (err) {
        const garde = await copie();
        if (garde) return garde;
        return reseau; // pas de copie : on attend le réseau jusqu'au bout (ou son échec)
      } finally {
        clearTimeout(minuterie);
      }
    })());
  }
});
