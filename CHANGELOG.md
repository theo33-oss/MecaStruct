# Journal des changements

Le numéro de version est celui de `application/mecastruct/__init__.py`. Le site suit toujours la dernière version ;
l'installateur Windows de chaque version est dans les [Releases](https://github.com/theo33-oss/MecaStruct/releases).

## 1.7.0 (17 novembre 2026)

- Bureau : section de Poutres au choix (profil, forme paramétrée, tige filetée ISO avec son schéma d, d2, ds, d3) ; forces inclinées (F, plan, α) dans Poutres et l'ossature 3D ; poids propre coché de base.
- Bureau et site : marge de sécurité en % (marge = s − 1) sur toutes les pages qui demandent s ; diagramme des modes en marge.
- Calcul : cisaillement complet (Jourawski, clavette, goupille) dans le verdict ; tranchant de toute section ; s strictement positif ; flambage borné ; messages d'erreur plus clairs (treillis, fichier, mécanisme) ; matériaux C45N, C45V, C35N ; tableau des filetages ISO de H7g6.fr (source dans Références).
- Site : numéro de build, bouton « Actualiser le site », avertissement de version ancienne, bouton Calculer au-dessus du schéma, repère x, y, z sur le schéma de la poutre, exposants lisibles (2,487·10⁷).

## Non publié (site)

- Calcul, matériaux : valeurs alignées sur la norme européenne la plus courante, source dans la note de chaque matériau. S275 Rm 410 → 430 MPa (EN 10025-2, EN 1993-1-1 tableau 3.1, t ≤ 40 mm) ; inox 304L Re 170 → 200 MPa et Rm 485 → 500 MPa (EN 10088-2, tôle laminée à chaud 1.4307 ; les anciennes valeurs étaient les minima ASTM A240), ρ = 7900 kg/m³ gardé (EN 10088) ; C45E (XC48) normalisé 345/640 → 340/620 MPa et trempé-revenu 500/710 → 490/700 MPa (EN 10083-2, d ≤ 16 mm, comme le C45). Inchangés : S235 Rm 340 MPa (vérifié par un test golden MATLAB ; la norme donne 360 MPa, la note le dit), 6061-T6 (Re 240 et Rm 290 sont les deux des minima de la tôle EN 485-2, comme les autres aluminiums), TA6V (minima ASTM B265 grade 5, 828/895 MPa), XC 48 du cours (ancienne nuance AFNOR sans équivalence exacte).
- Site, recherche : une requête de forme connue remplit les champs. « H7/g6 30 » (ou « Ø30 H7/g6 ») ouvre Ajustements avec Ø30, H7 et g6 ; « 200 MPa psi » (ou « 200 MPa en psi ») ouvre le Convertisseur réglé. Les valeurs passent par la validation normale des champs (une valeur hors bornes reste en rouge) et la page affiche « Compris : … » avec « Annuler » ; une requête d'une autre forme garde la recherche habituelle. Test `tests/test_preremplissage_site.py`.
- Site, accueil : « Tâches courantes », huit questions (couple de serrage d'une vis M10 8.8, jeu H7/g6 au Ø30, durée de vie d'un roulement, flèche d'une poutre IPE, charge critique, 200 MPa en psi, E et Re du S355, sens de Lcr) qui ouvrent la page sur son exemple avec les valeurs de la question ; cartes repliées conservées dessous. Bouton « Reprendre : <dernière page> ».
- Site, pages de calcul : quand la saisie gardée d'une visite précédente diffère de l'exemple, une ligne le dit avec « Revenir à l'exemple » (annulable). Convertisseur : champ « Conversion en une ligne » (« 200 MPa en psi »). Glossaire : gardé après la première ouverture (plus de recalcul de 0,8 à 1 s), avec son filtre et sa position de lecture.
- Site, petit écran (sous 1100 px, donc 375 et 768 px) : la barre « Résultat » collée en bas donne, en plus du verdict et de s min, la valeur clé du calcul (« MA = 48,4 N·m », « L10h = 2126 h », « f max = 14,4 mm ») ; son bouton devient « Voir le détail » et défile jusqu'au verdict. Masquée au grand écran, sans animation avec prefers-reduced-motion.
- Site, recherche : « IPE », « HEA », « HEB », « UPN » et « IPE 200 » mènent d'abord à Matériaux et profilés › Profilés (avant Poutres › Eurocode 3 et Sections), et le tableau s'ouvre sur la famille nommée (IPE au lieu d'IPN) ; la famille choisie dans le tableau est gardée.
- Site : Traction, Torsion, Flambage, Tenseurs, Loi de Hooke et Jauges se recalculent seules après chaque modification (calcul de 0,03 à 0,18 s mesuré, dans le Worker : la saisie ne se fige pas) ; plus de bouton « Calculer » sur ces pages. Cisaillement et Flexion (0,32 à 0,40 s mesurés) et l'ossature 3D de Poutres (0,11 à 0,38 s sur ses 9 exemples) suivent aussi. Poutres 2D (1,1 à 1,7 s), Sections (0,8 à 1,3 s) et Treillis (0,2 s pour l'exemple, mais 0,85 s à 79 barres et 2,2 s à 159 barres) gardent le bouton.
- Site, recherche : plus tolérante. Une faute de frappe (« rulement »), un nombre ou un mot inconnu (« roulement 6205 », « IPE 200 », « engrenage droit ») ne vident plus la liste ; accents, pluriels, « IPE200 » et nouveaux synonymes (goujon, billes, rendement, coefficient de frottement…) ; « vis », « filetage » et « M10 » mènent d'abord à Filetage et sertissage (plus à Poutres › Tige filetée) ; « young » à Matériaux ; courroie et chaîne annoncées comme absentes. Sur 97 requêtes d'essai : 29 sans résultat avant, 7 après (dont 5 calculs absents annoncés comme tels) ; test `tests/test_recherche_site.py`.
- Site, pages à schéma (Poutres, Treillis, Sections, Filetage, Roulements, Engrenages, Freins, Moteur), grand écran : le verdict et les valeurs clés viennent avant le schéma dans la colonne de résultat et se lisent sans défiler (verdict à y = 890 à 1 070 px avant, 370 à 500 px après, à 1440 × 900) ; le schéma reste juste dessous, rien n'est retiré ; sous 1100 px, rien ne change.
- Site, pages de machines : une étude d'un autre calcul est refusée avec le titre de ce calcul (« Engrènement ») au lieu de son identifiant interne (« eng »).
- Site : la saisie gardée dans le navigateur repasse par la validation des champs, comme une étude ouverte : une valeur d'un autre genre (texte à la place d'un nombre) est écartée, une valeur hors bornes (s < 1 d'une version précédente) est marquée en rouge et le calcul attend sa correction ; plus d'erreur Python brute (« could not convert string to float »).
- Site, « Mes études » : une écriture refusée par le navigateur (stockage plein ou désactivé) n'est plus annoncée comme un succès (favori, copie, suppression, historique, import) ; un message dit que rien n'a été enregistré et propose l'export JSON.
- Site, mode guidé : la ligne d'aide absente d'un champ ne s'écrit plus « null » dans la carte du guide.
- Site, Ajustements : la note de la page dit, comme LIMITES.md, que les tables ISO 286 sont ressaisies à la main et non recoupées avec le texte officiel (écarts usuels contrôlés, colonnes rares non recoupées), et définit la notation H7/g6 et la correction Δ ; ISO 286-1, ISO 286-2 et ISO 281 ajoutées aux références.
- Site, pages de structures (Poutres, Treillis, Sollicitations, Flambage, Tenseurs) : un coefficient de sécurité s < 1 est refusé, dans le champ (« Minimum 1 : s < 1 accepterait une contrainte au-delà de la limite admissible ») et par le calcul (saisie gardée, étude ouverte), comme sur les pages de machines et d'assemblages ; formules inchangées.
- Engrenages : le verdict dit sa portée (flexion statique en pied de dent seulement, ni pression de contact ni fatigue) et signale Z1 sous le nombre de dents minimal sans déport (17 à 20°, interférence de taillage), sur le site, dans le bloc-notes et au bureau ; formules inchangées.
- Calcul, roulements : charge purement axiale (Fr = 0) sur un roulement radial, P = Y·Fa (ISO 281, ANSI/ABMA 9) au lieu de P = Fa, qui surestimait la durée de vie d'environ deux fois (exemple de la page : 20 112 h au lieu de 39 830 h) ; avertissement dans le verdict, le bloc-notes et le dossier ; une butée se calcule avec la table décochée et Y = 1 ; table e, X, Y recoupée avec deux sources (LIMITES.md) ; nouveau cas sur la page de vérification.
- Site : Python (Pyodide) et le calcul tournent dans un fil à part (`docs/moteur.js`, Web Worker) : la page ne se fige plus pendant le chargement (aucune tâche longue, contre 5 s avant sur la machine d'essai) ni pendant un calcul (gel le plus long pendant un calcul de Poutres : moins de 0,1 s, contre 1,9 s) ; les calculs passent par une seule file, une saisie plus récente remplace la demande pas encore partie ; `moteur.js` est versionné (`?v=`), dans le build, la clé du service worker et la copie hors ligne ; pyodide.js est lu par le moteur avec son empreinte `integrity`.
- Site : le préchargement ne télécharge plus que les roues des autres pages (adresses lues dans pyodide-lock.json, sans import) ; scipy, shapely, sympy… ne sont importés qu'à l'ouverture de la page qui les demande (l'accueil est prêt plus vite) ; rien n'est préchargé en mode économie de données, sous 4 Go de mémoire ou sur écran tactile.
- Site : chargement plus fiable : réponse « ok » exigée pour le zip du calcul et plotly, message et bouton « Réessayer » quand une étape ne progresse plus depuis 90 s, un seul bandeau « Recharger » si Pyodide s'arrête (erreur fatale), repli sur unpkg pour plotly.js (basic et gl3d) et KaTeX avec la même empreinte `integrity` (vérifiée par `verifier_sri.py`).
- Site : le Python compilé (.pyc de plotly, numpy, pandas et du calcul, 6 Mo) est gardé dans le navigateur (cache `mecastruct-pyc`) après la première visite ; les visites suivantes sautent la compilation (étape « mecastruct » de 7 s à 3 s sur la machine d'essai).
- Site, service worker : les fichiers à adresse `?v=` sont servis d'abord depuis la copie, `?verif` et `?maj` ne sont jamais gardés ; la page envoie la liste de ce qu'elle a chargé (Pyodide, paquets, plotly, KaTeX, calcul) une fois « prêt » puis après le préchargement, pour un usage hors ligne dès la première visite ; le cache des bibliothèques porte la version de Pyodide (`mecastruct-cdn-<version>`, les autres sont effacés) ; la clé du service worker suit le build (js/*.js compris).
- Site : plotly.js « basic » (1 Mo au lieu de 4,7 Mo) pour les courbes et les barres ; plotly.js « gl3d » (1,6 Mo) n'est téléchargé qu'à l'ouverture d'une figure en 3D (ossature, treillis 3D), avec son empreinte `integrity`.
- Site : plotly (Python) allégé à 2,7 Mo, rangé dans `docs/paquets/` et déballé directement avec le calcul ; Pyodide charge numpy, pandas, narwhals et packaging d'un coup ; plus de micropip ni de pypi.org au démarrage (micropip seulement pour openpyxl).
- Site : retrait du genre de page « bureau » (code mort : aucune page ne l'utilisait).
- Filetage et sertissage : facteurs C1 (écrou), C2 et C3 (flexion des filets) de la VDI 2230 appliqués à l'arrachement des filets (nouveau champ « rapport s/d de l'écrou », facteurs plafonnés à 1) ; coefficient de couple K corrigé (Shigley, tableau 8-15 : 0,30 noire, 0,20 zinguée, 0,18 lubrifiée) ; classes 9.8 et 12.9 signalées hors EN 1993-1-8 ; schéma en coupe dans chaque onglet (cylindres cisaillés, poinçonnement, pression de contact, cotes et sens de l'effort) ; valeurs recoupées avec l'ISO 724, l'ISO 898-1 et des tableaux de précharge publiés (tests).
- Page publique de vérification (`verification.html`) : 109 cas avec référence, valeur attendue, valeur calculée, écart, tolérance et verdict (94 formules de manuel, 9 valeurs de documents de cours et de TD, 6 écarts ISO 286), lisible sans attendre le chargement du calcul et refaite par `construire_web.py`. Les liaisons, les transmissions, l'ossature 3D et les treillis hyperstatique et 3D ont maintenant des cas. `LIMITES.md` liste deux défauts connus (roulements à Fr = 0, montage d'un satellite double).
- Fichiers et exports (site et bureau) :
  - Les fichiers d'étude (problème, projet, page de machines) et l'export « Mes études » portent `schema_version` (1) et l'outil qui les a écrits (`outil`). La clé `version` reste inchangée : les anciennes versions installées ouvrent ces fichiers. Un fichier sans `schema_version` est de version 1, une clé inconnue est ignorée, un fichier d'un format plus récent est refusé avec « version plus récente de MecaStruct… mettez l'application à jour ».
  - Poutres : bouton « Exporter les diagrammes (CSV) » (x, N, Ty, Tz, Mt, Mfy, Mfz, rotation, flèche aux points des graphiques ; séparateur « ; », unités dans l'en-tête, virgule ou point décimal au choix). Sur le site, chaque tableau a aussi « Exporter le tableau (CSV) ».
  - Graphiques : « Télécharger l'image (SVG) » (image vectorielle, fond blanc), sur le site et dans le bureau (Plotly dans la vue Qt, sans paquet de plus).
  - Note de calcul : le bloc-notes gagne « Objet et conclusion » en tête, « Hypothèses et limites », « Conclusion » (bloc Décision) et « Annexes : références » ; le dossier de validation passe à 10 parties (8. Conclusion, 9. Avis du relecteur, 10. Annexes : références). Rien n'est ajouté qui ne soit déjà dans l'application.
- Bureau, remis au niveau du site : recherche globale (Ctrl+K ou « / »), « Mes études » (favoris avec étoile, récents, copies nommées, export et import JSON au même format que le site), accueil à cartes repliées qui s'ouvrent au survol, une famille rouvre sa dernière page, bouton « Partager » ; bloc « Décision » en tête du résultat (verdict, coefficient de sécurité minimal, mode dimensionnant, action conseillée, « Aller à la cause », avertissements, verdict « Information », « Résultat ancien — à recalculer ») ; bouton « Copier l'image » (graphiques, schéma, tableaux, Décision, explications), retour visible des boutons de copie et d'enregistrement, schéma des machines replié après « Calculer » (choix mémorisable par page) ; types d'appui et de liaison en français dans les tableaux de Poutres et d'Ossature 3D (valeurs internes inchangées) ; « Charger l'exemple » partout.
- Bureau et calcul : Poutres refuse E, G, Re ≤ 0 et Kt < 1 avec un message clair, « Mécanisme… » au lieu de nan (combinaisons, recherche de profilé), convertisseur refuse les températures sous le zéro absolu et les résultats infinis, confirmation avant de supprimer un matériau, recherche de matériaux sans espaces parasites.
- Flambage, courbes de l'Eurocode 3 (site et bureau) : case « Vérifier aussi par les courbes de l'Eurocode 3 » avec la courbe a0, a, b, c ou d choisie par l'utilisateur et γM1 ; résultats Ncr, λ̄, Φ, χ, Nb,Rd et taux NEd/Nb,Rd, une ligne dans le diagramme des modes de ruine, formules remplies, 9 contrôles à la main dans « Limites et vérifications ». Le choix automatique de la courbe (tableau 6.2) n'est pas implémenté : à vérifier sur la norme. Un ancien projet sans ces champs s'ouvre comme avant ; Euler et Rankine sont inchangés.
- Vérifications indépendantes (site et bureau) : la page « Limites et vérifications » affiche 51 contrôles à solution exacte de manuel (console, poutres sur deux appuis, encastrées, Euler, sections, traction, torsion, tenseurs, Hooke et jauges, treillis à deux barres), calculés à l'ouverture avec valeur attendue, valeur MecaStruct et écart (≤ 10⁻¹⁴). `LIMITES.md` dit ce qui est maintenant recalculé à la main et ce qui reste à vérifier. Aucune valeur de norme n'y figure.
- Site : Pyodide 0.28.3 devient 314.0.8 (Python 3.14, numpy 2.4, scipy 1.18, pandas 3.0, shapely 2.1) ; les 24 calculs donnent les mêmes résultats que le bureau, empreintes `integrity` à jour. Un navigateur récent est nécessaire ; Safari et iPhone restent à essayer à la main.
- Site, service worker : « Actualiser le site » et la mise à jour du cache ne suppriment plus que les copies de MecaStruct (`mecastruct-…`) ; l'adresse github.io est partagée avec d'autres projets dont les caches restent intacts. Liens de l'accueil et du pied de page d'au moins 24 px de haut.
- Site : « Mes études » est repliée à l'arrivée et s'ouvre au survol, comme les autres cartes de l'accueil ; punaise en bas à droite du menu pour le replier automatiquement (il se rouvre au survol, par-dessus la page).

- Site, iPhone : bouton « Partager » dans le pied de page (feuille de partage du téléphone avec les liens du site et du projet GitHub ; copie des liens sur ordinateur), icône d'écran d'accueil (`apple-touch-icon`) et icônes PNG du manifeste.
- Site, accueil : toutes les cartes de familles sont repliées par défaut et s'ouvrent au survol avec une animation douce (clic, clavier et Échap restent possibles ; sans animation si le mouvement réduit est demandé).
- Site, pages à schéma : le schéma est à droite des champs à l'arrivée ; un clic sur « Calculer » ne laisse que les résultats, le schéma passe dans un bloc repliable (« Afficher le schéma »), avec « Mémoriser ce choix pour cette page ». Le panneau latéral à poignée est retiré.
- Site, finitions : « Charger l'exemple » partout, profilé du catalogue affiché après l'exemple, types d'appui et de liaison en français (valeurs internes inchangées), note sur l'exemple de Traction (cas non conforme voulu), noms accessibles pour tableaux, onglets, figures et bloc Décision (un seul verdict annoncé), recherche élargie (Goodman, Wöhler, Rankine, ressort, soudure…), bouton « Dossier à imprimer (PDF via Imprimer) », graphiques lisibles à 375 px (légende sous le graphique, marges réduites).
- Site, lecture du résultat : bloc « Décision » en tête (verdict en texte, icône et couleur, coefficient de sécurité minimal, mode dimensionnant, action conseillée), barre résumé en bas sur petit écran, lien « Aller à la cause » vers le paramètre à modifier (section, longueur, diamètre… plutôt que la charge imposée) ; verdict « Information » pour les calculs sans critère de conformité ; avertissements (angle de pression ≠ 20°, appui différent de la longueur L) ; « Résultat ancien — à recalculer » quand la saisie a changé.
- Site, corrections après audit : mode guidé utilisable sur mobile (le champ visé n'est plus caché), figures qui gardent leur taille après un repli de panneau, panneau « Demander à une IA » au-dessus de la carte du guide, débordement horizontal de Poutres à 375 px.
- Site, chargement : le menu s'affiche sans attendre Pyodide ni Plotly (scripts différés, CSS KaTeX non bloquant) ; pendant la préparation, étapes, secondes écoulées, pages déjà lisibles et bouton « Voir un exemple sans attendre » (capture existante).
- Site, navigation : recherche globale (`/` ou Ctrl+K) par page, grandeur, norme ou mot usuel ; « Mes études » sur l'accueil (récentes, favoris, copies nommées, export et import JSON, conservés dans ce navigateur) ; étoile Favori sur chaque page ; une famille rouvre sa dernière page visitée ; mention « Utilisable hors ligne » ; le service worker ne met plus en cache les adresses `?verif=` et `?maj=`.
- Site, mobile et mise en page : trois colonnes dès 1500 px (schéma replié au-dessus des champs en dessous), champs à 16 px sur tactile (plus de zoom iPhone) et clavier avec « − », hauteur de la barre collante mesurée, couches (infobulle, graphiques, languette IA) corrigées, Échap ferme un seul composant, un seul bouton « Calculer » principal, accueil ouvert sur grand écran.
- Site, accessibilité : seule la phrase du bilan est annoncée par les lecteurs d'écran ; graphiques en `role="img"` avec nom, défilement tactile libre ; onglets ARIA ; contrastes du thème sombre et mode contraste forcé ; aides au survol lisibles au clavier (un seul arrêt par mode de ruine) ; toast présent dès le départ ; textes des graphiques à 12 px minimum, étiquettes de la poutre et du treillis qui ne se recouvrent plus.
- Site, fiabilité : une page lente ne s'ajoute plus sous une autre ; un champ invalide garde son texte et reste signalé ; les liens de partage collés après le chargement fonctionnent ; un stockage local abîmé ne donne plus de page blanche ; échec de chargement avec message et bouton « Réessayer » ; le focus clavier reste sur le champ modifié et va sur le titre au changement de page.
- Site, saisie : erreur de champ seulement à la sortie du champ (ou après une pause), ancien résultat grisé au lieu d'être effacé, messages avec nom et unité, texte invalide conservé dans les tableaux, étude ouverte validée, « Annuler » après « Charger l'exemple », confirmation avant de supprimer un matériau, clics répétés regroupés en un calcul.
- Calcul : Poutres refuse L, E, G, Re ≤ 0 et Kt < 1 ; « Calculer les combinaisons » et la recherche de profilé disent « Mécanisme… » au lieu d'afficher nan ; convertisseur : refus sous le zéro absolu et des résultats infinis ; recherche de matériaux sans espaces parasites, aucune catégorie cochée = aucun résultat.
- Site : défilement indépendant des colonnes ; message de la tige filetée sur deux lignes ; titres de sections au style des autres titres ; « Demander à une IA » en languette latérale ; accueil à titres repliables ; panneau « Représentation » escamotable (mémorisable par page) ; notification et bouton « Actualiser » après un changement de matériau ; mode guidé pas à pas ; zone « Comparer des études » (variantes, tableau, graphique, export JSON, copie vers Excel, impression).
- Site : les bibliothèques des pages lourdes (scipy, shapely, jinja2, sympy) se chargent en arrière-plan dès que l'accueil est prêt.
- Engrenages : champ « Angle de pression » (14,5° à 25°, 20° par défaut) pour les efforts, le schéma, l'Excel et le dossier de validation ; la contrainte en pied de dent reste calculée pour un profil à 20°.
- « Demander à une IA » : bouton fixe en bas à gauche du site (et bouton de la barre d'exports du bureau). Il copie l'étude (consigne + bloc-notes : données, modes de ruine, résultats, démarche) ; on la colle dans Claude ou ChatGPT (liens proposés), l'IA présente le problème, puis on lui pose ses questions. Rien n'est envoyé automatiquement.
- Diagramme des modes de ruine : pour une limite (norme comme VEd/Vpl,Rd, durée, rigidité…), « marge » devient « réserve » (1 − taux, au plus 100 %), pour ne plus la confondre avec la marge de sécurité s − 1 ; une réserve presque pleine s'écrit « > 99,9 % » et non « 100 % ». Même mot dans le bureau et le bloc-notes.
- `construire_web.py` garde le zip tel quel quand son contenu n'a pas changé : une autre version de zlib (Python 3.14+ sous Windows, nouvelle image Ubuntu de la CI) ne fait plus échouer le contrôle « docs/ est à jour ».
- Sécurité : les scripts et styles tiers (Pyodide, Plotly, KaTeX, html-to-image) portent une empreinte `integrity` : le navigateur refuse un fichier modifié sur le CDN. `application/tools/verifier_sri.py` (lancé par la CI) vérifie que les empreintes sont toujours bonnes.
- Tableaux : les écarts de l'ordre de 10⁻¹³ % (bruit d'arrondi) s'affichent « 0 » (flèche des poutres, comparaison des sections).
- Erreurs lisibles : une division par zéro ou un dépassement de capacité affichent une phrase en français (plus de « float division by zero » ni de « (34, 'Numerical result out of range') »). Les champs refusent les valeurs au-delà de 10¹⁸ avec un message (site et bureau), et le calcul fait de même pour les valeurs venues d'un fichier ou d'un lien.
- Retour visible des boutons qui copient ou enregistrent (Copier le lien de l'étude, Copier l'image, Copier le tableau, Copier la valeur, Enregistrer l'étude, Excel) : le bouton passe au vert avec une coche et un petit rebond pendant 2 s, et un message flottant en bas de l'écran confirme l'action (aussi après un téléchargement ou l'ouverture d'une étude). Rouge et secousse si la copie échoue ; sans animation si le système demande de réduire les mouvements.
- Tests : la CI lance maintenant les tests de l'interface de bureau (Qt hors écran) et un contrôle du site : `docs/` doit être celui que `construire_web.py` fabrique, et les 24 calculs donnent les mêmes résultats dans le navigateur (Pyodide) et sur le bureau (`application/tools/parite_site.py`). Le compteur de références du test de la page Références suit `data/references.json`.
- Téléphone : en-tête réduit de moitié (marque et thème sur une ligne, bouton « Télécharger pour Windows » masqué), fondu sur le bord des menus qui défilent et entrée courante centrée ; zones tactiles de 40 px (liens du pied de page, cases à cocher, petits boutons).
- Accessibilité : le champ du coefficient de sécurité (ou de la marge) a son propre nom pour un lecteur d'écran.
- Chargement : la roue de plotly et le zip du calcul se téléchargent en parallèle de Pyodide au lieu d'à la suite.
- Nom : « MecaStruct RdM Pro » devient « MecaStruct RdM » (site, bureau, installateur, dossiers, aides). Les études enregistrées sous l'ancien nom s'ouvrent toujours ; l'installateur remplace l'installation existante.
- Site : le lien « Aller au contenu » ne renvoie plus à l'accueil (le focus va au contenu, la page reste la même) ; « ?maj=… » disparaît de l'adresse après l'actualisation ; adresse canonique ; version dans le pied de page avant le chargement du script.
- Bouton « Copier l'image » au-dessus des graphiques, du schéma, du verdict, des explications du calcul et des tableaux : une image PNG du bloc va dans le presse-papiers (à coller dans Word ou un mail), ou se télécharge si le navigateur refuse la copie. Le bloc est recopié dans un cadre à marge égale : bord droit entier, pas d'espace vide en haut, sans les soulignés des bulles d'aide. Pour « Schéma », « Résultat » et les blocs complémentaires, le bouton est sur la ligne du titre. Image serrée au ras du cadre du verdict.
- Thème : après foncé → clair → foncé, le schéma de la poutre ne reste plus noir sur fond sombre (la figure d'origine n'est plus modifiée par Plotly).
- Poutres : plus de gel quand on tape une petite longueur ; section au choix (catalogue, forme paramétrée, tige
  filetée ISO avec son schéma d, d2, ds, d3, page Sections ou valeurs à la main) avec son image ; poids propre coché
  de base et bloc Calcul ouvert ; le schéma de la poutre ne plante plus avec le poids propre.
- Sécurité en coefficient s ou en marge (%) sur toutes les pages qui demandent s (marge = s − 1), dans le diagramme
  des modes de ruine et le bloc-notes.
- Cisaillement : Jourawski, clavette et goupille comptent dans le verdict (un mode non admissible rend le calcul
  « NON vérifié »).
- Pied de page : numéro de build à côté de la version, bouton « Actualiser le site » (efface les copies gardées et recharge), avertissement quand la page est plus ancienne que le site en ligne. Bouton « Calculer » aussi au-dessus du schéma.
- Poutres : le tranchant est vérifié pour toute section (Jourawski, τ max ≤ Re/(2·s)), plus seulement pour les profilés IPE, HEA, HEB, IPN ; le « taux » remplace la « marge » dans la phrase de verdict.
- Tige filetée : tableau ISO de H7g6.fr (M3 à M72, pas gros et pas fins), source citée dans la page Références, dans l'aide des champs et sur le schéma.
- Matériaux : C45 normalisé (C45N), C45 trempé-revenu (C45V) et C35 normalisé (C35N), valeurs minimales de l'EN 10083-2 (à vérifier sur la norme).
- Modes de ruine : quand la valeur calculée dépasse la limite du matériau (s < 1), la ligne ajoute « dépasse la limite du matériau de X % ».
- Poutres et ossature 3D : force inclinée avec les colonnes F, plan et α (xy, xz ou yz ; Poutres : xy ou xz) qui remplissent Fx, Fy, Fz ; une seule flèche sur le schéma des poutres dans le plan xy.
- Force inclinée : on peut revenir à Fx, Fy, Fz à la main (taper une composante ou vider F ; les autres composantes repartent de 0) ; repère x, y, z sur le schéma de la poutre.
- Audit des saisies absurdes : le flambage ne gèle plus avec une section énorme ; s doit être strictement positif ; les nombres infinis (1e400) sont refusés ; Treillis nomme le nœud inexistant d'un appui, d'une charge ou d'une barre ; le train épicycloïdal refuse Ne = 0 ; une pièce non chargée affiche « marge illimitée ».
- Finitions : exposants en « 2,487·10⁷ » au lieu de « 2,487e+07 » ; un message d'erreur ne cache plus le suivant ; messages de fichier vide ou illisible en français ; poutre en mécanisme : « Ajoutez ou déplacez un appui » ; lien de partage abîmé : la page invite à calculer ; liste « Coefficient s / Marge » plus grande au doigt.
- Graphiques à hauteur réglable, liste d'exemples qui garde l'exemple chargé, cas personnalisé (tableaux vides).
- Glossaire des symboles (site et bureau) : nouvelle page « Glossaire » dans « Données et aide », après les Références (symbole en LaTeX, nom, unité, pages, filtre au clavier) et lien « Voir le glossaire » au pied des pages de calcul. Chaque entrée est lue dans les libellés, unités et aides des champs et dans les variables du « Formulaire rapide » (`services/glossaire.py`), rien n'est écrit à la main : un symbole dont aucun texte ne donne le nom n'est pas listé. La recherche globale trouve la page par « glossaire », « symbole » et par chaque symbole (σ et « sigma » équivalents).

## 1.6.0 (16 novembre 2026)

- Bureau : l'accueil est celui du site (titre, deux façons de l'utiliser, une carte par famille) ; « Données et aide »
  dans le même ordre que le site ; nouvelle page « Limites et vérifications ».
- Un modèle de signalement d'erreur sur GitHub ; badges tests et dernière version dans le README.

## 1.5.0 (16 novembre 2026)

- Bureau : même forme que le site. Bandeau (thème, contraste, bouton « Version en ligne »), menu en haut par
  familles, mêmes noms de pages, une phrase sous chaque titre.
- Bureau : thème clair et sombre aux couleurs du site, champs en grille, cartes de valeurs clés sous le verdict.

## 1.4.1 (16 novembre 2026)

- Installateur : le bloc-notes et l'Excel de validation fonctionnent dans l'application installée.

## 1.4.0 (16 novembre 2026)

- Treillis : contrainte et flambage d'Euler de chaque barre, avec tableau, diagramme, Excel et dossier.
- Bureau : diagramme des modes de ruine, boutons Bloc-notes et Excel de validation, verdict en tête des pages,
  virgule décimale dans les valeurs et les tableaux.
- Site : onglets au clavier (flèches), convertisseur « 1 000 000 », messages d'erreur sans « 1e+09 ».
- Pas d'installateur pour cette version, remplacée par la 1.4.1.

## 1.3.2 (16 novembre 2026)

- Poutres, ossature 3D et treillis : exemples nommés en clair, statut en toutes lettres, virgule décimale dans les
  graphiques et les tableaux.
- Ossature 3D : la contrainte de la pièce la plus sollicitée est comparée à Re (l'équilibre seul ne donne plus
  « vérifié »).
- Eurocode 3 : taux seul pour les rapports sans unité.

## 1.3.1 (16 novembre 2026)

- Diagramme des modes de ruine plus clair : coefficient de sécurité pour une résistance, marge pour une limite.
- Site : résultat affiché dès l'ouverture d'une page, matériaux rangés par famille.
- Ajustements sans « vérifié » ; conditions de montage du train épicycloïdal affichées.

## 1.3.0 (16 novembre 2026)

- Diagramme des modes de ruine sous « Résultat » : valeur, limite, coefficient de sécurité obtenu et demandé.
- Exports bloc-notes (.txt) et Excel de validation, où le calcul est refait par des formules (11 calculs).

## 1.2.0 (16 novembre 2026)

- Page Références (normes, cours, documents) ; la source de chaque calcul est citée sous sa page.
- Matériaux alignés sur les fiches (EN-GJL-300, AlSi10Mg, FGS 400-15, TA6V, CuZn39Pb3, 42CrMo4, inox 420, PEEK).
  E de l'acier confirmé à 210 GPa.
- Fatigue : limite d'endurance σD saisissable, Kf réglable.
- Site : boutons de transfert entre pages, abaques Kt, dossier de validation des pages de machines, dossier prêt à
  imprimer en PDF.
- 23 exemples des cours ajoutés aux tests.
- Pas d'installateur pour cette version.

## 1.1.0 (15 novembre 2026)

- Site : toutes les pages de RdM (poutres 2D, ossature 3D, treillis, sections, sollicitations, flambage, tenseurs,
  Hooke et jauges), combinaisons, Eurocode 3, fatigue, charge mobile, base de données, références.
- Site : enregistrer, ouvrir et partager une étude ; export Excel des résultats ; usage hors ligne après la première
  visite.

## 1.0.0 (15 novembre 2026)

- Première version publique : dépôt, licence, limites connues, tests sur GitHub.
- Installateur Windows (application autonome, auto-vérification à chaque version).
- Site : huit pages d'éléments de machines et le convertisseur.
