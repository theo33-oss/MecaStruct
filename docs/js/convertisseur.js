"use strict";
// Convertisseur d'unités : grandeur, valeur, de, vers ; résultat à copier et valeur dans toutes les unités.

(() => {
  const { el } = App;

  App.genre("convertisseur", async (contenu, page, { pret, perime = () => false }) => {
    contenu.append(el("h1", { texte: page.titre }), el("p", { class: "intro", texte: page.texte }));
    if (!pret) {
      contenu.append(App.attente("Le calcul se charge : le convertisseur apparaîtra dans quelques secondes."));
      return;
    }
    const rc = await App.calculer("conv.catalogue");
    if (perime()) return;
    if (!rc.ok) return contenu.append(App.message("erreur", rc.erreur));
    const cat = rc.sortie;
    const lue = App.memoire.lire("conv", {});
    let garde = lue && typeof lue === "object" && !Array.isArray(lue) ? lue : {}; // jamais « null » ni un tableau
    // Demande de la recherche ou de l'accueil (« 200 MPa psi ») : posée si la grandeur et les deux unités existent, sinon ignorée
    const demande = App.prendrePreRemplissage("conv");
    const avant = { ...garde };
    let compris = null;
    if (demande) {
      const v = demande.valeurs, g = cat.grandeurs.find((x) => x.nom === v.grandeur);
      if (g && g.unites.includes(v.de) && g.unites.includes(v.vers) && typeof v.valeur === "number" && Number.isFinite(v.valeur)) {
        garde = { grandeur: g.nom, valeur: v.valeur, de: v.de, vers: v.vers };
        compris = demande.compris;
      }
    }
    const grandeur = el("select", {}, cat.grandeurs.map((g) => el("option", { value: g.nom, texte: g.nom })));
    const valeur = el("input", { type: "text", inputmode: "text" }); // températures : valeur négative possible, le clavier « decimal » de l'iPhone n'a pas de signe moins
    const de = el("select"), vers = el("select");
    const resultat = el("div", { class: "conv-resultat", "aria-live": "polite" });

    const remplirUnites = (g, choixDe, choixVers) => {
      const opts = () => g.unites.map((u) => el("option", { value: u, texte: u }));
      de.replaceChildren(...opts());
      vers.replaceChildren(...opts());
      de.value = g.unites.includes(choixDe) ? choixDe : g.unites[g.de];
      vers.value = g.unites.includes(choixVers) ? choixVers : g.unites[g.vers];
    };
    const g0 = cat.grandeurs.find((g) => g.nom === garde.grandeur) || cat.grandeurs[0];
    grandeur.value = g0.nom;
    valeur.value = App.fr(garde.valeur ?? 1);
    remplirUnites(g0, garde.de, garde.vers);

    let numero = 0;
    const convertir = async () => {
      const v = App.nombre(valeur.value);
      valeur.classList.toggle("invalide", v === "" || Number.isNaN(v));
      if (v === "" || Number.isNaN(v)) return resultat.replaceChildren(App.message("avertissement", "Saisissez un nombre."));
      const s = { grandeur: grandeur.value, valeur: v, de: de.value, vers: vers.value };
      App.memoire.ecrire("conv", s);
      const n = ++numero;
      const r = await App.calculer("conv", s, { cle: "conv" });
      if (n !== numero || r.perime) return; // une frappe plus récente est déjà demandée
      if (!r.ok) return resultat.replaceChildren(App.message("erreur", r.erreur));
      const copie = el("button", { type: "button", class: "secondaire petit", texte: "Copier la valeur" });
      copie.addEventListener("click", async () => App.confirmer(copie, await App.copier(r.sortie.texte), "Valeur copiée", "Copie impossible", "Valeur copiée dans le presse-papiers."));
      resultat.replaceChildren(
        el("p", { class: "message succes verdict" }, `${App.fr(v)} ${de.value} = ${r.sortie.affiche} ${vers.value} `, copie),
        App.tableau(r.sortie.tableau));
    };
    grandeur.addEventListener("change", () => { remplirUnites(cat.grandeurs.find((g) => g.nom === grandeur.value)); convertir(); });
    for (const x of [valeur, de, vers]) x.addEventListener(x === valeur ? "input" : "change", convertir);
    // Champ en une ligne (« 200 MPa en psi ») : la grandeur se déduit des deux unités (même lecture que la recherche)
    const poser = (x) => {
      const g = cat.grandeurs.find((y) => y.nom === x.grandeur);
      grandeur.value = g.nom;
      remplirUnites(g, x.de, x.vers);
      valeur.value = App.fr(x.valeur);
      convertir();
    };
    const ligne = el("input", { type: "text", id: "conv-ligne", autocomplete: "off", spellcheck: "false", maxlength: "60", placeholder: "ex. 200 MPa en psi", "aria-describedby": "conv-ligne-aide" });
    const aideLigne = el("span", { id: "conv-ligne-aide", class: "legende", role: "status", texte: "Nombre, unité de départ, unité d'arrivée : les listes ci-dessous suivent." });
    const lireLigne = (final) => {
      const x = App.recherche && App.recherche.lireConversion(ligne.value, cat.grandeurs);
      ligne.classList.toggle("invalide", !!final && !!ligne.value.trim() && !x);
      if (x) { poser(x.valeurs); aideLigne.textContent = "Compris : " + x.compris + "."; }
      else if (final && ligne.value.trim()) aideLigne.textContent = "Non compris : écrivez par exemple « 200 MPa en psi » ou « 10 kN·m en lbf·ft » (unités des listes ci-dessous).";
    };
    ligne.addEventListener("input", () => lireLigne(false));
    ligne.addEventListener("change", () => lireLigne(true));
    ligne.addEventListener("keydown", (e) => { if (e.key === "Enter") { e.preventDefault(); lireLigne(true); } });
    const zoneCompris = el("div");
    if (compris) {
      const annuler = el("button", { type: "button", class: "secondaire petit", texte: "Annuler", aide: "Remet la conversion d'avant.",
        onclick: () => {
          zoneCompris.replaceChildren();
          const g = cat.grandeurs.find((x) => x.nom === avant.grandeur) || cat.grandeurs[0];
          poser({ grandeur: g.nom, valeur: typeof avant.valeur === "number" ? avant.valeur : 1, de: avant.de, vers: avant.vers });
        } });
      zoneCompris.append(el("p", { class: "message info compris", role: "status" }, el("strong", { texte: "Compris : " }), compris, ". ", annuler));
    }
    const inverser = el("button", { type: "button", class: "secondaire", texte: "Inverser", onclick: () => { [de.value, vers.value] = [vers.value, de.value]; convertir(); } });

    contenu.append(
      zoneCompris,
      el("label", { class: "conv-ligne", for: "conv-ligne" }, "Conversion en une ligne", ligne, aideLigne),
      el("div", { class: "grille conv" }, el("label", {}, "Grandeur", grandeur), el("label", {}, "Valeur", valeur),
        el("label", {}, "De", de), el("label", {}, "Vers", vers), el("div", { class: "bas" }, inverser)),
      resultat,
      App.message("info", "Les champs de saisie de l'application sont en mm, m, kN et MPa ; les résultats aussi."),
      el("div", { class: "cartes" },
        el("section", { class: "carte" }, el("h2", { texte: "Unités attendues dans les champs" }), App.tableau(cat.attendues)),
        el("section", { class: "carte" }, el("h2", { texte: "Équivalences utiles en RdM" }), App.tableau(cat.equivalences))));
    convertir();
    App.sourcesWeb.poser(contenu, "conv"); // sources en ligne (js/sources_web.js), en bas de page
  });
})();
