"use strict";
// Accueil : ce que fait l'outil en une phrase, « Reprendre » la dernière page, les tâches courantes, les cinq familles et leurs pages,
// les deux façons de l'utiliser.

(() => {
  const { el } = App;

  // Carte à titre repliable (<details>/<summary> natifs), repliée par défaut sur tous les écrans.
  // Référence : clic, Entrée, Espace (un clic ouvre et GARDE ouvert, un second clic referme), Échap referme.
  // En plus, avec une vraie souris (hover: hover + pointer: fine) : la carte s'ouvre au survol et se referme 250 ms après que le
  // pointeur l'a quittée, sauf si elle a été ouverte par un clic (épinglée) ou si le focus clavier est dedans.
  // L'animation (hauteur et fondu) est faite en CSS (::details-content) ; sans elle, l'ouverture est simplement immédiate.
  const DELAI_FERMETURE = 250;
  const souris = () => matchMedia("(hover: hover) and (pointer: fine)").matches;
  // `epingleDedans` : un clic dans le contenu (bouton d'une étude…) garde aussi la carte ouverte. Sert aussi à « Mes études ».
  function repliAuSurvol(carte, d, resume, { epingleDedans = false } = {}) {
    let epingle = false;   // ouverte (ou gardée) par un clic ou le clavier
    let parSurvol = false; // ouverte seulement par le survol
    let minuterie = null;
    const annuler = () => { clearTimeout(minuterie); minuterie = null; };
    const refermer = () => { annuler(); epingle = false; parSurvol = false; d.open = false; };
    if (epingleDedans) d.addEventListener("click", (e) => {
      if (!parSurvol || resume.contains(e.target)) return;
      annuler(); parSurvol = false; epingle = true;
    });
    resume.addEventListener("click", (e) => {
      annuler();
      if (d.open && parSurvol) { // ouverte par le survol : le clic la garde ouverte (il ne la referme pas)
        e.preventDefault(); parSurvol = false; epingle = true;
      } else if (d.open) { epingle = false; parSurvol = false; } // le clic referme
      else { epingle = true; parSurvol = false; }                 // le clic ouvre et garde ouvert
    });
    d.addEventListener("keydown", (e) => {
      if (e.key === "Escape" && !e.defaultPrevented && d.open && (d.contains(document.activeElement) || parSurvol)
          && !/^(INPUT|TEXTAREA|SELECT)$/.test(e.target.tagName)) {
        refermer();
        if (d.contains(document.activeElement)) resume.focus();
      }
    });
    carte.addEventListener("pointerenter", (e) => {
      if (e.pointerType === "touch" || !souris()) return;
      annuler();
      if (!d.open) { d.open = true; parSurvol = true; epingle = false; }
    });
    carte.addEventListener("pointerleave", (e) => {
      if (e.pointerType === "touch" || !parSurvol) return;
      annuler();
      minuterie = setTimeout(() => {
        minuterie = null;
        if (parSurvol && !d.contains(document.activeElement)) refermer();
      }, DELAI_FERMETURE);
    });
  }
  App.repliAuSurvol = repliAuSurvol;

  function carteRepliable(balise, classe, avant, titre, contenu) {
    const resume = el("summary", {}, titre);
    const d = el("details", { class: "repli repli-accueil" }, resume, contenu);
    const carte = el(balise, { class: classe }, avant, d);
    repliAuSurvol(carte, d, resume);
    return carte;
  }

  // Tâches courantes : la question, puis où se lit la réponse. Le lien ouvre la page sur l'exemple de départ, avec les valeurs de
  // la question posées et validées comme une saisie (App.preRemplir) ; la page dit « Compris : … » et propose « Annuler ».
  // [question, réponse, page, calcul (onglet), valeurs, compris]
  const TACHES = [
    ["Quel couple de serrage pour une vis M10 8.8 ?", "Filetage et sertissage : couple MA et précharge (VDI 2230).",
      "filetage", "fil", { filetage: "M10", classe: "8.8" }, "vis M10, classe 8.8, le reste de l'exemple de la page"],
    ["Quel jeu pour un ajustement H7/g6 au Ø30 ?", "Ajustements ISO 286 : écarts, cotes limites, jeu mini et maxi.",
      "ajustements", "aju", { d: 30, alesage: "H", qa: 7, arbre: "g", qb: 6 }, "Ø30 mm, alésage H7, arbre g6"],
    ["Quelle durée de vie pour un roulement à billes, Fr = 2 kN à 1 500 tr/min ?", "Roulements : L10 en heures (ISO 281). Remplacez C et C0 par ceux de votre catalogue.",
      "roulements", "rlt", { Fr: 2000, Fa: 0, N: 1500 }, "Fr = 2 000 N, Fa = 0, 1 500 tr/min ; C et C0 sont ceux de l'exemple, à remplacer par ceux du catalogue"],
    ["Quelle flèche et quelle contrainte pour une poutre IPE ?", "Poutres : flèche maximale, contrainte et verdict (exemple en IPE, à adapter).",
      "poutres", "beam", {}, "exemple de départ de la page, à adapter (portée, profilé, charges)"],
    ["Quelle charge critique de flambement pour un poteau ?", "Flambage : charge critique d'Euler et courbes de l'Eurocode 3.",
      "flambage", "fla", {}, "exemple de départ de la page, à adapter"],
    ["Combien font 200 MPa en psi ?", "Convertisseur : la valeur dans l'unité voulue et dans toutes les autres.",
      "convertisseur", "conv", { grandeur: "Contrainte et pression", valeur: 200, de: "MPa", vers: "psi" }, "200 MPa en psi (contrainte et pression)"],
    ["Quels E et Re pour l'acier S355 ?", "Matériaux et profilés : module d'Young, limite élastique, masse volumique.",
      "base", "mat", null, ""],
    ["Que veut dire Lcr ?", "Glossaire : nom, unité et pages de chaque symbole.",
      "glossaire", "glossaire", { filtre: "Lcr" }, "filtre « Lcr »"],
  ];
  function taches() {
    const liste = el("ol", { class: "taches-liste" }, TACHES.map(([question, reponse, pageId, calcul, valeurs, compris]) => {
      const lien = el("a", { href: "#/" + pageId, class: "tache-question", texte: question });
      lien.addEventListener("click", (e) => {
        if (e.button !== 0 || e.ctrlKey || e.metaKey || e.shiftKey || e.altKey) return; // nouvel onglet : simple lien
        e.preventDefault();
        if (valeurs) App.preRemplir(pageId, calcul, valeurs, compris, { exemple: true });
        else { App.memoire.ecrire("onglet.page." + pageId, calcul); location.hash = "#/" + pageId; }
      });
      return el("li", {}, lien, el("span", { class: "legende tache-reponse", texte: reponse }));
    }));
    return el("section", { class: "carte taches", "aria-labelledby": "taches-titre" },
      el("h2", { id: "taches-titre", texte: "Tâches courantes" }),
      el("p", { class: "legende", texte: "Un clic ouvre la page avec les valeurs de la question. Pour autre chose, tapez « / » et cherchez (« H7/g6 30 », « 200 MPa en psi »)." }),
      liste);
  }

  // « Reprendre » : la dernière page ouverte (App.memoire « derniere.page », posé par le routeur)
  function reprendre() {
    const p = App.page(String(App.memoire.lire("derniere.page", "")));
    if (!p || p.id === "accueil") return null;
    return el("p", { class: "reprendre" }, el("a", { class: "bouton secondaire", href: "#/" + p.id, texte: "Reprendre : " + p.titre }));
  }

  App.genre("accueil", (contenu) => {
    const familles = App.FAMILLES.map((f) => {
      const pages = App.PAGES.filter((p) => p.famille === f.id);
      return carteRepliable("section", "carte famille-carte", el("p", { class: "legende", texte: f.texte }),
        el("h2", { texte: f.titre }),
        el("ul", { class: "liste-pages" }, pages.map((p) => el("li", {},
          el("a", { href: "#/" + p.id, texte: p.titre }),
          el("span", { class: "legende", texte: " " + p.texte })))));
    });

    // grand écran : la carte « Deux façons » s'ouvre d'emblée (repliée, elle laissait un grand vide à droite)
    const large = matchMedia("(min-width: 900px)").matches;
    contenu.append(
      el("section", { class: "vedette" },
        el("div", {},
          el("h1", { texte: "Calculs de résistance des matériaux et d'éléments de machines" }),
          el("p", { class: "intro", texte: "Chaque calcul donne un verdict, un diagramme des modes de ruine avec les coefficients de sécurité, les formules remplies avec vos valeurs et la démarche pas à pas. Il s'exporte en dossier de validation, en bloc-notes ou en Excel à formules. Plus de 1 300 tests vérifient les calculs." }),
          el("div", { class: "ligne" },
            el("a", { class: "bouton primaire", href: "#/poutres", texte: "Commencer par une poutre" }),
            el("a", { class: "bouton secondaire", href: "#/limites", texte: "Voir les limites" }),
            el("a", { class: "bouton secondaire", href: "verification.html", texte: "Cas de vérification" }))),
        carteRepliable("div", "carte deux-facons", null, el("h2", { texte: "Deux façons de l'utiliser" }),
          el("dl", {},
            el("dt", { texte: "Dans ce navigateur" }),
            el("dd", { texte: "Aucune installation, toutes les pages. Le premier chargement prend 15 à 30 secondes, les suivants quelques secondes. "
              + (App.memoire.disponible ? "Vos saisies restent dans ce navigateur." : "Ce navigateur ne garde pas les saisies (navigation privée ou stockage bloqué) : enregistrez vos études.") }),
            el("dt", { texte: "Sur le bureau Windows" }),
            el("dd", {}, "Démarrage immédiat, hors ligne, dossiers de validation PDF et Word. ",
              el("a", { href: App.DEPOT + "/releases/latest", texte: "Télécharger l'installateur" }), ".")))),
      reprendre() || "",
      taches(),
      App.exemple(App.page("accueil")) || "",
      el("div", { class: "cartes" }, familles),
    );
    if (large) contenu.querySelector(".deux-facons details").open = true;
  });
})();
