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
| Filetage et sertissage (site seulement) | Recalcul à la main dans les tests (`tests/test_assemblages.py`) : aires cisaillées, facteurs C1, C2, C3, Euler de la vis comprimée, Ft,Rd et Bp,Rd de l'EN 1993-1-8, Lamé, pressions et efforts d'un H7/s6 Ø30. Recoupé avec des valeurs publiées : table des filets conforme aux formules de l'ISO 724, As de M6 à M36 (ISO 898-1, Shigley tableau 8-1), classes ISO 898-1 et EN 1993-1-8 tableau 3.1, précharge et couple du M10 8.8 (Pfeiffer Vacuum : 29,6 kN et 48 N·m à μ = 0,12 ; Beckhoff : 42,5 N·m à μ = 0,10) ; Excel de validation pour Filetage et Sertissage | Coefficients C1, C2, C3 de la VDI 2230 non recoupés par une seconde source consultable ; aucun essai ; détail ci-dessous |
| Paliers lisses | Valeurs du classeur Excel de l'auteur ; recalcul à la main : pression diamétrale, vitesse en rotation et en oscillation, pression sur la collerette | Courbe P-V, limites des matériaux, verdicts et puissance perdue non recalculés ; limites P-V par famille de matériau à confirmer chez le fabricant |
| Clavette normalisée | Formules classiques | Tableau ISO 773 ressaisi à la main : à vérifier sur la norme |
| Roulements | Formules et exemples du cours de l'IUT de Bordeaux ; recalcul à la main : durée de vie (billes, rouleaux, fiabilité), ensemble en série, charge purement axiale (Fr = 0 : P = Y·Fa) ; trois valeurs imprimées dans le cours. Table e, X, Y des billes à contact radial recoupée avec deux sources consultables : NHBB, « Load ratings and bearing life » (ANSI/ABMA 9, mêmes e, X = 0,56 et Y) et eFunda, « Rotary bearings, load and life » (Y = 1,26 à Fa/C0 = 0,2 et 1,49 à 0,1, comme l'interpolation) | Charge de base requise, règles de montage non recalculées ; pas de catalogue de fabricant ; pas de contrôle statique P0 ≤ C0/s0. Une butée se calcule en décochant la table, avec Y = 1 (P = Fa) |
| Engrenages, Trains épicycloïdaux | Formules et exemples du cours ; recalcul à la main : effort tangentiel, couple de sortie d'un train simple, vitesses épicycloïdales (Willis) ; trois valeurs imprimées dans le cours | La contrainte en pied de dent suit un modèle de poutre simplifié du cours, sans facteur de Lewis ni ISO 6336 ; Fr, Fn, entraxe, module minimal non recalculés. Montage d'un satellite double : voir ci-dessous |
| Freins et embrayages | Formules et exemples du cours ; recalcul à la main : couple d'un frein à disque (pression constante, usure constante), pression maximale, couple et puissance d'un embrayage ; une valeur imprimée dans le cours | Pression à pression constante, puissance spécifique, durée de synchronisation non recalculées ; un couple résistant saisi positif est traité comme résistant |
| Dimensionnement moteur | Formules et exemples du cours ; recalcul à la main : couple équivalent thermique, inertie ramenée | Verdicts face au moteur choisi non recalculés |

Les recalculs à la main et les valeurs tirées de documents cités ci-dessus sont refaits à chaque ouverture de la page
« Limites et vérifications » (section « Vérifications indépendantes », sur le site et dans l'application de bureau) :
référence, valeur attendue, valeur de MecaStruct, écart, tolérance et verdict de chaque cas. La
[page de vérification](https://theo33-oss.github.io/MecaStruct/verification.html) montre les mêmes cas sans attendre le
calcul. Le code est dans `application/mecastruct/services/verifications*.py`.

## Défauts connus

- **Train épicycloïdal à satellite double (Z21 ≠ Z22), corrigé en décembre 2026** : la condition « satellites
  équirépartis » était celle du satellite simple et pouvait déclarer possible un montage qui ne l'est pas. Elle est
  maintenant (Z4·Z21 + Z1·Z22)/(n_sat·pgcd(Z21, Z22)) entier (numérateur d'UTS, « Program 60-1162 Compound Epicyclic
  Gear Design » ; le pgcd redonne (Z1 + Z4)/n_sat pour un satellite simple). Exemple : Z1 = 20, Z21 = 30, Z22 = 20,
  Z4 = 70, 3 satellites : 833,33 n'est pas entier, montage refusé. Hypothèse : satellites identiques, dentures des deux
  étages calées de la même façon sur chaque satellite. La condition d'entraxe suppose le même module sur les deux étages.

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
  4(Ra arbre + Ra alésage) (6,4 et 12,8 µm), la norme 5 et 10 µm. Le moyeu est jugé par Von Mises à l'alésage,
  p·√(3 + k⁴)/(1 − k²) avec k = d/D, jusqu'à 13 % moins sévère que Tresca 2p/(1 − k²), que retient le corrigé de
  l'ULiège (D. Trif, « Solutions TP4 – Frettage », 2012) : Tresca donne 0 à 15 % de plus selon k. Le coefficient s
  saisi porte sur l'effort transmis (adhérence) ; l'arbre et le moyeu sont jugés sur Re/σ ≥ 1, et le bloc Décision
  prévient quand Re/σ est sous s.
- **Freins** : la pression maximale et la puissance spécifique supposent une garniture en couronne complète (2π).
  Un étrier à plaquettes en secteur d'angle θ a une pression 2π/θ fois plus grande (exemple de frein à disque du
  cours ME 360 de Penn State, d'après Norton, chapitre 17). Les couples ne changent pas.
- **Paliers lisses, collerette** : la pression Pa = Fa/(π/4·(Dfl² − d²)) prend l'aire jusqu'à l'alésage d ; Schaeffler
  (« Load carrying capacity and life ») retire la paroi et l'arrondi du coussinet, π/4·(Dfl² − (Do + 2R)²). L'aire de
  l'application est donc trop grande et Pa sous-estimée (côté non sûr). Non corrigé : Do et R ne sont pas saisis, et la
  formule est celle du classeur de l'auteur ; le bloc Décision le signale dès que la collerette est chargée. En radial,
  P = Fr/(d·L) : saisir pour L la longueur cylindrique utile (sans collerette ni chanfreins).
- **Poutres : verdict principal sur des charges non pondérées** : le calcul principal additionne tous les cas (G, Q, W,
  S) avec le coefficient 1. Exemple isostatique de la page : M = 67,22 kN·m, « la poutre résiste » (taux 77 %), alors
  que l'enveloppe des combinaisons ELU (1,35 G + 1,5 Q) donne 94,45 kN·m et « NON vérifié » (169,6 MPa pour
  156,7 MPa). Le bloc Décision écrit « charges non pondérées, indicatif » dès qu'une combinaison a un coefficient
  supérieur à 1 ; la vérification ELU se fait avec « Calculer les combinaisons ».
- **Flambage** : encastré-articulé avec L' = L/√2 = 0,707·L, alors que la solution exacte de tan(kL) = kL donne
  K ≈ 0,699 : L' un peu plus longue, Pcrit d'Euler environ 2 % plus faible (côté sécurité). Rankine sous la forme
  Pcrit = Re·S/(1 + (λ/λlim)²) entre λC et λlim, Euler au-delà : à λ = λlim, Rankine donne Re·S/2 et Euler Re·S, Pcrit
  double d'un coup. Le bloc Décision le signale quand λ est à moins de 10 % de λlim ; l'Eurocode 3 (à cocher) donne une
  courbe continue (exemple : HEA 200 S235, L = 5 m, s = 1,5 : Padm d'Euler/Rankine au-dessus de Nb,Rd, courbe b).
- **Engrenages** : sous Zmin (17 dents à 20°), le pignon taillé sans déport a une dent affaiblie que le modèle ne prend
  pas en compte : le verdict passe de « Conforme » à « À vérifier » (il reste « Non conforme » si la flexion dépasse).
  **Charge nulle** (engrenage P = 0, frettage C = Fa = 0) : verdict « Information », pas de verdict ; les valeurs
  restent calculées.
- **Conventions des pages Tenseurs et Hooke** : l'invariant I2 est de signe opposé à celui du cours de Master (mêmes
  contraintes principales) ; l'ordre des cisaillements de la matrice de Hooke est xx, yy, zz, yz, xz, xy contre 11, 22,
  33, 12, 13, 23 au cours.
- **Dossier de validation** : il prouve que le calcul est cohérent avec ses propres formules, pas que ces formules
  conviennent à votre cas. Pour Eurocode 3, la fatigue et Navier, les valeurs sont reprises du solveur.

## Filetage et sertissage : formules, sources et domaine de validité

Page du site (famille Liaisons et guidages), quatre onglets, effort en traction ou en compression. Unités : N, mm, MPa.

- **Géométrie des filets** : d2, D1, d3 de la table ISO 68-1 / ISO 724 (H7g6.fr, déjà utilisée par Poutres) ;
  As = π/4·((d2 + d3)/2)² (ISO 898-1 ; Shigley, chapitre 8). Diamètres de base : les tolérances (6g/6H) ne sont pas
  retirées, ce qui surestime un peu les aires cisaillées.
- **Table des filets** : chaque ligne est conforme, au µm près, aux formules de l'ISO 724 (d2 = d − 0,649519·P,
  D1 = d − 1,082532·P, d3 = d − 1,226869·P) ; As de M6 à M36 égales, à 0,4 % près, aux valeurs de l'ISO 898-1
  reprises par Shigley (tableau 8-1). Vérifié par les tests.
- **Classes de qualité** : Rm et Re (ReL, Rp0,2 ou Rpf) minimaux de l'ISO 898-1 (2013), tableau 3, recoupés avec
  TR Fastenings (« Screws and bolts mechanical properties ») et, pour 8.8, 10.9, 12.9, avec l'ASTM F568M ; 8.8 change
  à 16 mm, 9.8 n'existe que jusqu'à M16. L'onglet Arrachage prend les valeurs nominales fub et fyb de l'EN 1993-1-8,
  tableau 3.1 (4.6 à 10.9) ; 9.8 et 12.9 n'y figurent pas : le rapport le signale (« hors Eurocode »).
- **Vis** : σ = F/As ≤ Re/s, en traction comme en compression (RdM classique ; Shigley, chapitre 8 ; Roloff/Matek).
- **Arrachement des filets** : vis A = π·D1·Le·(1/2 + tan30°·(d2 − D1)/P), taraudage A = π·d·Le·(1/2 + tan30°·(d − d2)/P)
  (FED-STD-H28/2B ; Machinery's Handbook, « Length of engagement » ; E. M. Alexander, SAE 770420, 1977, base de la
  VDI 2230-1). Effort = kτ·Rm·A·C1·C2 (vis) ou kτ·Rm,tar·A·C1·C3 (taraudage). kτ = τB/Rm saisi, 0,6 par défaut :
  prudent pour les aciers (VDI 2230 : 0,65 en 8.8, 0,62 en 10.9, 0,60 en 12.9, 0,8 pour un acier de construction,
  valeurs lues dans une reproduction de la VDI 2230), à confirmer pour l'aluminium et les fontes.
  Facteurs de la VDI 2230-1, § 5.5.5 (d'après Alexander) : C1 = 3,8·(s/d) − (s/d)² − 2,61 pour un écrou de
  1,4 ≤ s/d < 1,9, 1 au-delà et pour un taraudage dans une pièce massive (s/d = 0) ; avec Rs = Rm,tar·Atar/(Rm·Avis),
  C3 = 0,728 + 1,769·Rs − 2,896·Rs² + 1,296·Rs³ (taraudage, Rs < 1) et
  C2 = 5,594 − 13,682·Rs + 14,107·Rs² − 6,057·Rs³ + 0,9353·Rs⁴ (vis, Rs ≥ 1), 0,897 pour l'autre filet. Prudence
  ajoutée : Rs ramené dans 0,4 à 2,2 et chaque facteur plafonné à 1. **Non vérifié** : ces coefficients viennent de
  la VDI 2230 ; l'ISO/TR 16224 (2012) définit les mêmes facteurs mais aucune seconde source consultable en ligne n'a
  permis de recouper leurs valeurs. Aires aux diamètres de base, sans les tolérances 6g/6H (un peu optimiste) ;
  Le = longueur de filets complets en prise, chanfreins retirés (la VDI 2230 de 2003 ajoute 0,8·P, information de
  seconde main non appliquée). Longueur en prise conseillée : celle qui fait casser la vis (Rm·As) avant ses filets.
- **Précharge et couple** : FM,zul = As·ν·Re/√(1 + 3·[3/2·(d2/ds)·(P/(π·d2) + 1,155·μG)]²) et
  MA = F·(0,16·P + 0,58·μG·d2 + μK·DKm/2), DKm = (dw + dh)/2 (VDI 2230-1, 2015 ; ISO 16047). Recoupé : M10 8.8,
  ν = 0,9, dw = 14,6, dh = 11 mm donne 29,6 kN et 48 N·m à μ = 0,12 (tableau de Pfeiffer Vacuum) et 42,5 N·m à
  μ = 0,10 (documentation Beckhoff, d'après la VDI 2230 de 2003). Pas de calcul de
  l'assemblage serré (rigidités, facteur de charge Φ, tassement, fatigue) : la précharge n'est pas comparée à l'effort
  de service.
- **Effort voulu** : plus petite vis à pas gros du tableau telle que s·F ≤ Re·As (et F ≤ Pcrit/s en compression) ;
  couple T = K·F·d (Shigley, chapitre 8, tableau 8-15 ; Machinery's Handbook : 0,30 vis noire, 0,20 zinguée ou état
  inconnu, 0,18 lubrifiée, 0,16 cadmiée ; ISO 16047). K dépend fortement de la lubrification. Les facteurs C1, C2, C3
  sont appliqués comme dans l'onglet Filetage.
- **Arrachage (Eurocode 3)** : Ft,Rd = k2·fub·As/γM2 (k2 = 0,9, ou 0,63 en tête fraisée) et poinçonnement
  Bp,Rd = 0,6·π·dm·tp·fu/γM2 (EN 1993-1-8, tableau 3.4 ; γM2 = 1,25 recommandé, tableau 2.1 et annexe nationale).
  dm = moyenne des cotes sur angles et sur plats (la plus petite de la tête ou de l'écrou), comme le demande le
  tableau 3.4. L'arrachement des filets et la vis comprimée As·fyb/γM2 sont **hors Eurocode** (γM2 appliqué par
  analogie, pas de règle trouvée dans l'EN 1993-1-8 pour un taraudage). Ancrages
  dans le béton (EN 1992-4), inserts filetés et chevilles : non traités.
- **Sertissage** : traité comme un assemblage serré cylindrique (emmanchement à la presse). Pression de Lamé
  p = δ/(K·d), K des tubes épais (même formule que Frettage), retenue axiale F = μa·p_min·π·d·L et effort
  d'emmanchement Fe = μe·p_max·π·d·L (DIN 7190-1, 2017 ; Shigley, chapitre 3, « Press and shrink fits » ;
  Roloff/Matek). Hypothèses : élasticité linéaire, moyeu et arbre de même longueur, pas de plastification, μ constant
  et à confirmer par essai. Un sertissage par déformation (bague roulée, embout serti) n'a pas de formule générale :
  saisir la pression de contact mesurée (aucune formule générale trouvée dans les sources consultées). Contrainte de
  l'arbre plein : 2p gardé comme la page Frettage (Von Mises donne p : prudent). Flambement : arbre poussé par
  l'effort d'emmanchement (page Flambage).
- **Schémas** : chaque onglet dessine la coupe d'après la saisie (bloc « Représentation ») : vis et taraudage avec les
  cylindres cisaillés Ø D1 et Ø d, Le, d, P et le sens de F ; poinçonnement Ø dm à travers tp ; vis comprimée sur Lf ;
  emmanchement avec p, d, D, L, F et Fe. Profil de base ISO 68-1 ; plus de 120 pas : pas dessiné agrandi.
- **Flambement en compression** : core/buckling (Euler, Rankine ou compression simple, conditions aux limites de la
  page Flambage), noyau d3 pour la vis, E = 210 GPa pour les vis en acier.
- **Bureau** : la page n'existe que sur le site ; le bureau n'a pas d'onglet équivalent (même calcul disponible
  dans `services/assemblages.py`).

## Écarts relevés dans le cours de roulements

Cours « Calcul sur les roulements » (IUT de Bordeaux), p. 18 et 19, relu page par page :

- Pour Fa/C0 = 0,064 le cours écrit Y = 1,59 (pente inversée) et e = 0,0265 pour 0,2657 ; l'interpolation donne Y = 1,66.
- Exemple du roulement 6405 : le cours prend Y = 1,31 (borne de la table) et annonce L10 = 185,3 M tours, 10 294 h ;
  avec C = 35,8 kN et P = 10,84 kN, (C/P)³ donne 36 M tours. 185,3 vaut exactement (61,8/10,84)³ : c'est le résultat d'un
  roulement de C = 61,8 kN. L'application interpole e et Y (P = 10 623 N, L10 = 38,3 M tours).
- Formule de l'ensemble iso-fiable (p. 12) : « 25000 » imprimé pour 15000 ; le résultat 23 811 h est juste.

Écarts avec les sources en ligne (relevés en décembre 2026, tous du côté prudent) :

- **Table e, X, Y indexée par Fa/C0** : le catalogue NTN (2203E, roulements rigides à billes, p. B-2 à B-8) l'indexe par
  f0·Fa/C0. La table de l'application est celle de NTN divisée par f0 ≈ 12,3 : elle n'est exacte que pour ce f0. Pour un
  roulement de f0 plus grand (6205 : f0 = 13,9), l'application prend e un peu plus petit et Y un peu plus grand : P
  légèrement surestimée.
- **Facteur de fiabilité a1** : l'application suit la loi de Weibull de pente 1,5 (ancien tableau : 0,62 / 0,53 /
  0,44 / 0,33 / 0,21 à 95 / 96 / 97 / 98 / 99 %) ; l'ISO 281:2007 donne 0,64 / 0,55 / 0,47 / 0,37 / 0,25 (Schaeffler,
  « Load carrying capacity and life »). Durée Lnh plus courte de 3 à 19 %. Le facteur n'est défini que de 90 à 99 % :
  le bloc Décision prévient hors de cette plage (saisie acceptée de 1 à 99,9 %).
- **Aucun catalogue de roulements** n'est intégré : les charges de base C d'un même roulement varient de 10 à 20 %
  d'un fabricant à l'autre ; saisir celles du fabricant retenu.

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
roulements, engrènement, frein à disque, embrayage et moteur, filetage (vis, filets, précharge, couple) et sertissage
(Lamé, pressions, efforts, contraintes). Certaines valeurs sont reprises de MecaStruct et
signalées comme telles : e, X, Y et a1 des roulements, pressions du serrage normalisé, section et point le plus
sollicité en flexion, Re du matériau. Pour les poutres, treillis, ossatures, sections, tenseurs, Hooke, jauges,
ajustements, paliers lisses et trains, le solveur n'est pas refait dans Excel : le classeur donne les valeurs de
MecaStruct, et seuls le coefficient de sécurité, le taux et le verdict sont des formules. Pour ces pages, le dossier
de validation refait chaque grandeur à la main.

## Non disponible

Cannelures, goupilles en chape ou radiales dans un tube, denture hélicoïdale ou déportée, catalogues de fabricants.

Une erreur ? Signalez-la dans les [Issues](https://github.com/theo33-oss/MecaStruct/issues).
