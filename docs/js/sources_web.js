"use strict";
// Bloc « Sources en ligne pour valider », en bas des pages de calcul, du convertisseur et de la base : liens que chacun peut
// ouvrir pour recouper le calcul (data/sources_web.json, lu par services/sources.py). Replié par défaut, compteur dans le
// titre. Tout le texte passe par el() (textContent) : rien n'est interprété comme du HTML.

(() => {
  const { el } = App;
  // mêmes libellés que NIVEAUX et ACCES de services/sources.py (test_sources_web.py vérifie qu'ils s'accordent)
  const NIVEAUX = { recoupe_2_sources: "Recoupé par 2 sources", une_seule: "Une seule source", non_recoupe: "Non recoupé" };
  const ACCES = { libre: "accès libre", payant: "accès payant", partiel: "accès partiel" };

  // « 2026-12-20 » → « 20/12/2026 » ; une autre écriture reste telle quelle
  const dateFr = (d) => { const m = /^(\d{4})-(\d{2})-(\d{2})$/.exec(String(d || "")); return m ? `${m[3]}/${m[2]}/${m[1]}` : String(d || ""); };
  const sure = (u) => /^https:\/\//.test(String(u || "")); // seules les adresses https deviennent des liens

  function source(s) {
    const titre = s.titre || s.url;
    const lien = sure(s.url)
      ? el("a", { class: "sw-titre", href: s.url, target: "_blank", rel: "noopener noreferrer" }, titre, el("span", { class: "cache", texte: " (nouvel onglet)" }))
      : el("span", { class: "sw-titre", texte: titre });
    const qui = [s.editeur, s.passage].filter(Boolean).join(" · ");
    return el("li", { class: "sw-source" },
      el("div", { class: "sw-ligne" }, lien, s.acces ? el("span", { class: "sw-acces " + (s.acces === "payant" ? "payant" : "libre"), texte: ACCES[s.acces] || s.acces }) : null),
      qui ? el("div", { class: "sw-passage legende", texte: qui }) : null,
      s.confirme ? el("p", { class: "sw-confirme" }, el("strong", { texte: "Confirme : " }), s.confirme) : null,
      s.ecart ? el("p", { class: "sw-ecart" }, el("strong", { texte: "Écart avec l'application : " }), s.ecart) : null);
  }

  // `w` : {sources, niveau, remarque, verifie_le} (clé sources_web du formulaire, ou calcul « sources_web » du pont)
  function bloc(w) {
    if (!w || !((w.sources && w.sources.length) || w.remarque)) return null;
    const n = (w.sources || []).length;
    const niveau = NIVEAUX[w.niveau] ? w.niveau : "non_recoupe";
    return el("details", { class: "sources-web" },
      el("summary", { texte: `Sources en ligne (${n})`, "aria-label": `Sources en ligne pour valider : ${n} lien${n > 1 ? "s" : ""}` }),
      el("p", { class: "sw-tete legende" },
        el("span", { class: "sw-niveau " + niveau, texte: NIVEAUX[niveau] }),
        w.verifie_le ? el("span", { texte: `vérifié le ${dateFr(w.verifie_le)}` }) : null,
        el("span", { texte: "liens ouverts dans un nouvel onglet" })),
      n ? el("ul", { class: "sw-liste" }, w.sources.map(source)) : null,
      w.remarque ? el("p", { class: "sw-remarque legende", texte: w.remarque }) : null);
  }

  // pages sans formulaire (convertisseur, base) : le bloc est demandé au pont puis posé dans `parent` (rien s'il n'y en a pas)
  async function poser(parent, ident) {
    const r = await App.calculer("sources_web", { ident });
    const b = r.ok ? bloc(r.sortie) : null;
    if (b && parent.isConnected) parent.append(b);
  }

  App.sourcesWeb = { bloc, poser, NIVEAUX, ACCES };
})();
