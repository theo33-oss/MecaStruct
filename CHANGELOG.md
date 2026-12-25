# Journal des changements

Le numéro de version est celui de `application/mecastruct/__init__.py`. Le site suit toujours la dernière version ;
l'installateur Windows de chaque version est dans les [Releases](https://github.com/theo33-oss/MecaStruct/releases).

## À venir

- Recherche : une requête comme « H7/g6 30 » ou « 200 MPa psi » remplit les champs ; les fautes de frappe sont tolérées.
- Accueil : huit tâches courantes et un bouton pour reprendre la dernière page.
- Plusieurs pages se recalculent seules après une modification, sans figer la saisie.
- Site plus rapide à charger, plus fiable et utilisable hors ligne dès la première visite.
- Nouvelle page de vérification : cas de référence, valeurs attendues et calculées.
- Matériaux alignés sur les normes européennes : S275 (Rm 430 MPa), inox 304L (Re 200, Rm 500 MPa), C45E.
- Roulements sous charge purement axiale : P = Y·Fa (la durée était surestimée d'environ deux fois).
- Filetage : facteurs VDI 2230 à l'arrachement des filets ; engrenages et train épicycloïdal signalent le déport nécessaire.
- Pressions de matage affichées en MPa ; nombres écrits à la française dans les tableaux, le bloc-notes et le dossier.
- Fichiers et exports : format d'étude versionné, export CSV des diagrammes, image SVG des graphiques.
- Site : première visite environ deux fois plus légère ; SymPy et une grande partie de SciPy et de Plotly ne sont plus téléchargés.
- Bureau : application plus petite d'environ un quart, graphiques redessinés plus vite, fichiers temporaires supprimés à la fermeture.

## 1.7.0 (17 novembre 2026)

- Bureau : section de Poutres au choix (profil, forme paramétrée, tige filetée ISO avec son schéma d, d2, ds, d3) ; forces inclinées (F, plan, α) dans Poutres et l'ossature 3D ; poids propre coché de base.
- Bureau et site : marge de sécurité en % (marge = s − 1) sur toutes les pages qui demandent s ; diagramme des modes en marge.
- Calcul : cisaillement complet (Jourawski, clavette, goupille) dans le verdict ; tranchant de toute section ; s strictement positif ; flambage borné ; messages d'erreur plus clairs (treillis, fichier, mécanisme) ; matériaux C45N, C45V, C35N ; tableau des filetages ISO de H7g6.fr (source dans Références).
- Site : numéro de build, bouton « Actualiser le site », avertissement de version ancienne, bouton Calculer au-dessus du schéma, repère x, y, z sur le schéma de la poutre, exposants lisibles (2,487·10⁷).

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
