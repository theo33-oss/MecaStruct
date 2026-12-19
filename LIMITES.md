# Limites connues

MecaStruct RdM est un outil pédagogique et d'aide au pré-dimensionnement. Les résultats doivent être vérifiés
avant tout usage réel. Cette page dit ce qui a été vérifié, et contre quoi. Les cas chiffrés (valeur attendue, valeur
calculée, écart) sont sur la [page de vérification](https://theo33-oss.github.io/MecaStruct/verification.html).

## État de vérification par page

| Page | Vérifié contre | Reste à vérifier |
|---|---|---|
| Poutres 2D | Recalcul à la main par formule de manuel (écart relatif ≤ 1e-9) : console chargée en bout (flèche PL³/3EI, rotation PL²/2EI, moment et réaction d'encastrement), deux appuis sous charge répartie (flèche 5qL⁴/384EI, moment qL²/8, réaction) et sous charge au milieu (flèche PL³/48EI, moment PL/4), encastrée-appuyée sous charge répartie (réaction 3qL/8, moment qL²/8) et bi-encastrée (moment qL²/12, flèche qL⁴/384EI) ; deux consoles chargées aux 3/4 de la longueur (formules de notes de TD) | Charge mobile absente des explications ; réactions surabondantes contrôlées seulement pour ces deux poutres hyperstatiques sous charge répartie, pas pour les autres appuis ni charges |
| Ossature 3D | Équilibre global ΣF, ΣM ; recalcul à la main (solutions exactes) : console inclinée (flèches dans les deux plans, torsion) et console en L chargée hors plan (flèche et rotation, Castigliano) | Pas de recalcul indépendant des charges réparties, du poids propre, des rotules, de l'effort normal, des éléments verticaux ou tournés, des contraintes ni des constantes de section calculées |
| Treillis (efforts) | Recalcul à la main d'un treillis isostatique à deux barres (équilibre du nœud : efforts N₁ et N₂, réaction par le moment autour d'un appui) ; treillis hyperstatique à trois barres (méthode des forces : deux efforts et le déplacement) et trépied 3D isostatique (deux efforts) | Pas de recalcul indépendant des contraintes ni des allongements par barre, des réactions de ces deux derniers cas, d'un treillis 3D hyperstatique |
| Sections | Recalcul à la main par formule de manuel : rectangle (aire, Iz = bh³/12, Wz), disque (aire, I = πD⁴/64, W, J), tube (aire, I, W), contrainte de flexion simple et cisaillement de Jourawski du rectangle | Pas de recalcul indépendant des profilés du catalogue, des sections en I, T, U, L, creuses et composées, ni de la constante de torsion du rectangle |
| Sollicitations | Recalcul à la main : traction (σ = N/S, allongement NL/ES) et torsion d'un arbre plein (τ = 16T/πd³, angle TL/GJ) ; limite élastique d'un arbre en torsion (notes de TD) | Pas de recalcul indépendant du cisaillement (clavette, goupille), de la flexion déviée ou composée (la flexion simple du rectangle est dans la ligne Sections), ni de la dilatation thermique |
| Flambage | Recalcul à la main de la charge critique d'Euler π²EI/(KL)² : articulé-articulé (K = 1), encastré-libre (K = 2), encastré-encastré (K = 1/2) ; courbes de flambement de l'Eurocode 3 (EN 1993-1-1, 6.3.1) : Φ, χ et Nb,Rd = χ·A·fy/γM1 refaits à la main pour les courbes b et d (λ̄ = 1 et 2) et pour λ̄ ≤ 0,2 (χ = 1) | Pas de recalcul indépendant de l'encastré-articulé (coefficient L'/L pris à 1/√2), de Rankine, de la limite de compression ni de la courbe de stabilité. Eurocode 3 : la courbe (a0, a, b, c ou d) est choisie par l'utilisateur ; le tableau 6.2 qui l'attribue au profilé n'est pas implémenté (à vérifier sur la norme) ; γM1 est saisi (1,0 par défaut, comme la page Poutres) ; facteurs α non recoupés avec la norme ; critère NEd/Ncr ≤ 0,04 (6.3.1.2(4)) non appliqué ; pas de flambement par torsion ni par flexion-torsion ; partie Eurocode 3 absente de l'Excel de validation |
| Tenseurs | Recalcul à la main d'un état plan (σ1,2 = (σx+σy)/2 ± √(((σx−σy)/2)²+τ²), cisaillement maximal, Von Mises et Tresca pour σ3 = 0) | Pas de recalcul indépendant d'un tenseur 3D général, des directions principales ni des déformations planes |
| Hooke et jauges | Recalcul à la main : Hooke isotrope (traction uniaxiale, cisaillement pur), jauge ΔR/R = Kε, pont de Wheatstone en quart de pont (linéarisé et exact), rosette à 45° (déformations et contrainte principales) | Pas de recalcul indépendant de l'orthotropie, des demi-ponts et ponts complets, de la rosette à 60°, ni de la dilatation thermique |
| Treillis (vérification des barres, depuis 1.4.0) | Formules refaites à la main dans les tests, dossier de validation et Excel de validation | Flambage d'Euler seul : barre articulée aux deux bouts, section unique, pas de Rankine ni d'Eurocode 3 ; flambage d'ensemble non vérifié |
| Ajustements ISO 286 | Six écarts à 30 mm (K7, N7, P7, f7, k6, r6) sur la page de vérification et valeurs connues de l'ISO 286-2 dans les tests (K7, N7, P7, M7, JS7, J7, js6, k6, h8, j6, f7, r6, p6, s6), saisies à la main | Valeurs non recoupées avec le texte officiel ; colonnes a, b, cd, d, ef, fg, t, u, v, x, y, z, za, zb, zc non recoupées avec la norme |
| Frettage | Valeurs du classeur Excel de l'auteur (à 1e-12 près) ; recalcul à la main : effort à transmettre, pression minimale, coefficient de souplesse (tubes épais de Lamé) | Rien de ce qui dépend des tables ISO (ajustement retenu, pression maxi, contraintes, couple transmissible, ΔT) n'est recalculé à part ; arbre plein : contrainte prise à 2p (prudent) |
| Paliers lisses | Valeurs du classeur Excel de l'auteur ; recalcul à la main : pression diamétrale, vitesse en rotation et en oscillation, pression sur la collerette | Courbe P-V, limites des matériaux, verdicts et puissance perdue non recalculés ; limites P-V par famille de matériau à confirmer chez le fabricant |
| Clavette normalisée | Formules classiques | Tableau ISO 773 ressaisi à la main : à vérifier sur la norme |
| Roulements | Formules et exemples du cours de l'IUT de Bordeaux ; recalcul à la main : durée de vie (billes, rouleaux, fiabilité), ensemble en série ; trois valeurs imprimées dans le cours | Table et interpolation de e et Y, charge de base requise, règles de montage non recalculées ; pas de catalogue de fabricant. Défaut connu : voir ci-dessous (charge radiale nulle) |
| Engrenages, Trains épicycloïdaux | Formules et exemples du cours ; recalcul à la main : effort tangentiel, couple de sortie d'un train simple, vitesses épicycloïdales (Willis) ; trois valeurs imprimées dans le cours | La contrainte en pied de dent suit un modèle de poutre simplifié du cours, sans facteur de Lewis ni ISO 6336 ; Fr, Fn, entraxe, module minimal non recalculés. Défaut connu : voir ci-dessous (montage d'un satellite double) |
| Freins et embrayages | Formules et exemples du cours ; recalcul à la main : couple d'un frein à disque (pression constante, usure constante), pression maximale, couple et puissance d'un embrayage ; une valeur imprimée dans le cours | Pression à pression constante, puissance spécifique, durée de synchronisation non recalculées ; un couple résistant saisi positif est traité comme résistant |
| Dimensionnement moteur | Formules et exemples du cours ; recalcul à la main : couple équivalent thermique, inertie ramenée | Verdicts face au moteur choisi non recalculés |

Les recalculs à la main et les valeurs tirées de documents cités ci-dessus sont refaits à chaque ouverture de la page
« Limites et vérifications » (section « Vérifications indépendantes », sur le site et dans l'application de bureau) :
référence, valeur attendue, valeur de MecaStruct, écart, tolérance et verdict de chaque cas. La
[page de vérification](https://theo33-oss.github.io/MecaStruct/verification.html) montre les mêmes cas sans attendre le
calcul. Le code est dans `application/mecastruct/services/verifications*.py`.

## Défauts connus

- **Roulements, charge radiale nulle** : avec Fr = 0, l'application prend P = Fa, ce qui ne vaut que pour une butée.
  Pour un roulement radial il faut P = Y·Fa : la durée de vie affichée est alors **surestimée** (environ le double sur
  les valeurs par défaut avec Fa = 4 000 N). En attendant la correction, ne pas se fier à un calcul avec Fr = 0.
- **Train épicycloïdal à satellite double (Z21 ≠ Z22)** : la condition « satellites équirépartis » affichée est celle du
  satellite simple et peut déclarer possible un montage qui ne l'est pas. Les vitesses ne sont pas concernées. La
  condition d'entraxe suppose le même module sur les deux étages.

## Choix qui changent les résultats

- **Marge de sécurité en % (site)** : sur toute page qui demande un coefficient de sécurité s, on peut saisir une marge
  à la place. La convention est marge = s − 1 : 30 % de marge donne s = 1,30, et l'on exige σ ≤ Re / 1,30. Le calcul
  garde s ; la marge n'est qu'une autre façon de le saisir et de le lire. Le choix est gardé dans le navigateur.

- **Aciers S185 à S355 : E = 210 GPa** (Eurocode 3) et G = E / (2(1 + ν)) = 80,77 GPa. Le rapport de matériaux
  et la feuille de torsion donnent 210 GPa, et le TP de flexion trois points mesure 211 à 215 GPa sur l'acier.
- **Matériaux alignés sur les fiches (novembre 2026)** : EN-GJL-300 (α 7 → 11, E 100 → 110 GPa, ν 0,30 → 0,26),
  AlSi10Mg (α 26 → 21), FGS 400-15 (G 40 → 66 GPa), TA6V (E 116 → 110 GPa, α 9,0 → 8,6), laiton CuZn39Pb3
  (α 20,9 → 19,3), 42CrMo4 (α 12,0 → 11,1), inox 420 (α 11,0 → 10,5), PEEK (α 45 → 50), en µm/m/°C. Les écarts de
  moins de 5 % avec les fiches, et les minima garantis (7075, 6082, 2017, 316L) pris à la place des valeurs typiques,
  n'ont pas été modifiés. Les résultats thermiques de ces matériaux ont changé.
- **Fatigue** : la limite d'endurance estimée à 0,5·Rm ne vaut que pour l'acier (le cours de fatigue de Master donne
  environ 0,35·Rm à 10⁷ cycles pour un Al-Cu). La page propose maintenant de saisir σD, de régler Kf (1 ≤ Kf ≤ Kt) et
  d'appliquer Kf aussi à la contrainte moyenne ; par défaut le calcul est inchangé (Kf = Kt sur l'amplitude seulement,
  écart de 4 % côté non sûr sur l'annale de 2018). Gerber, Soderberg, Miner et la fatigue multiaxiale ne sont pas traités.
- **Frettage** : pour la contrainte équivalente d'un arbre plein, l'abaque du cours donne p et le classeur 2p ; le
  coefficient de sécurité garde 2p (prudent), la valeur du cours est affichée à côté. Pour la rugosité, le cours retire
  4(Ra arbre + Ra alésage) (6,4 et 12,8 µm), la norme 5 et 10 µm.
- **Conventions des pages Tenseurs et Hooke** : l'invariant I2 est de signe opposé à celui du cours de Master (mêmes
  contraintes principales) ; l'ordre des cisaillements de la matrice de Hooke est xx, yy, zz, yz, xz, xy contre 11, 22,
  33, 12, 13, 23 au cours.
- **Dossier de validation** : il prouve que le calcul est cohérent avec ses propres formules, pas que ces formules
  conviennent à votre cas. Pour Eurocode 3, la fatigue et Navier, les valeurs sont reprises du solveur.

## Écarts relevés dans le cours de roulements

Cours « Calcul sur les roulements » (IUT de Bordeaux), p. 18 et 19, relu page par page :

- Pour Fa/C0 = 0,064 le cours écrit Y = 1,59 (pente inversée) et e = 0,0265 pour 0,2657 ; l'interpolation donne Y = 1,66.
- Exemple du roulement 6405 : le cours prend Y = 1,31 (borne de la table) et annonce L10 = 185,3 M tours, 10 294 h ;
  avec C = 35,8 kN et P = 10,84 kN, (C/P)³ donne 36 M tours. 185,3 vaut exactement (61,8/10,84)³ : c'est le résultat d'un
  roulement de C = 61,8 kN. L'application interpole e et Y (P = 10 623 N, L10 = 38,3 M tours).
- Formule de l'ensemble iso-fiable (p. 12) : « 25000 » imprimé pour 15000 ; le résultat 23 811 h est juste.

## Ce qui n'a pas pu être comparé aux cours

Le « Guide du calcul mécanique » (scan de 257 pages sans texte) : flambage (λlim, Rankine), cisaillement de Jourawski et
abaques Kt ne sont donc pas recoupés avec lui. Les Recueils de bonnes pratiques en BE n° 08 et n° 18 (fichiers chiffrés).
Les formules dessinées des cours de frein, de Willis, du couple équivalent et la table des modules d'engrenages
(images non relues). Aucun cours du dossier ne traite des jauges, des ponts de Wheatstone et des rosettes. Les notes
GoodNotes ne sont pas lisibles.

## Différences entre le site et l'application de bureau

Les deux versions exécutent le même code de calcul : pour une même saisie, elles donnent les mêmes nombres (un test
le vérifie pour chaque page). Le site n'a pas : les dossiers PDF et Word fabriqués par le logiciel (sur le site, le dossier de validation est un
fichier HTML, avec un bouton qui l'ouvre prêt à imprimer en PDF), ni le dossier de validation de l'ossature 3D, des
ajustements, du frettage et des paliers lisses (le bureau non plus pour ces trois pages).
Sur le site, les échanges entre pages se font par des boutons (« Envoyer la section vers Poutres et Flambage », « Lire
les efforts de la poutre », « Prendre la section de la page Sections ») : rien n'est repris automatiquement, alors que
sur le bureau Cisaillement et Flexion suivent la page Sections à chaque calcul. Les ajouts de matériaux et de profilés faits sur le site restent dans ce navigateur : pour
les retrouver ailleurs, enregistrez-les dans un fichier (page Matériaux et profilés, onglet Mes ajouts).


## Diagramme des modes de ruine, bloc-notes et Excel de validation (site et bureau, depuis 1.4.0)

Le diagramme reprend les vérifications déjà faites par le calcul : il n'en ajoute aucune. Le coefficient de sécurité
obtenu est la limite du matériau divisée par la valeur calculée (Re/σ) ; le mode est admissible quand il atteint le
coefficient demandé. Pour l'ossature 3D, la contrainte de la pièce la plus sollicitée est comparée à Re sans
coefficient de sécurité (indicatif). Treillis, sections, Hooke, jauges, ajustements, trains d'engrenages et freins n'ont
pas de limite à comparer : ils gardent un simple message. La flèche d'une poutre n'est pas un critère du calcul
principal (seulement de la recherche du profilé le plus léger).

Dans l'Excel de validation, le calcul est refait par des formules Excel pour : traction (section constante),
cisaillement, torsion, flexion (axes principaux), flambage, frettage (effort, pression mini, couple, arbre),
roulements, engrènement, frein à disque, embrayage et moteur. Certaines valeurs sont reprises de MecaStruct et
signalées comme telles : e, X, Y et a1 des roulements, pressions du serrage normalisé, section et point le plus
sollicité en flexion, Re du matériau. Pour les poutres, treillis, ossatures, sections, tenseurs, Hooke, jauges,
ajustements, paliers lisses et trains, le solveur n'est pas refait dans Excel : le classeur donne les valeurs de
MecaStruct, et seuls le coefficient de sécurité, le taux et le verdict sont des formules. Pour ces pages, le dossier
de validation refait chaque grandeur à la main.

## Non disponible

Cannelures, goupilles en chape ou radiales dans un tube, denture hélicoïdale ou déportée, catalogues de fabricants.

Une erreur ? Signalez-la dans les [Issues](https://github.com/theo33-oss/MecaStruct/issues).
