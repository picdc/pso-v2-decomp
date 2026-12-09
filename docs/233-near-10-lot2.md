# 233 — Lot 2 (phase 129) : `near` du jeu à écart moyen et grand, par d'autres formes de départ

_Chantier de `specs/128-near-10/`, US1, lot 2. Worktree `phase129-2` (base 28930422). 11 fichiers, 15 `near`.
2026-12-09._

## Bilan

- **Aucune fonction gagnée.** Deux écarts baissent nettement :
  - 8C162400 (`TODoorMachine01::render`) : **173 → 52** octets, par l'ordre de deux lectures indépendantes au
    quatrième panneau (P8.2881) ; trouvé par `permute.py` depuis une autre forme, puis réduit (P8.2801).
  - 8C21BE48 (constructeur de `TObjDFHorming`) : **74 → 51** octets : affectation dans la condition de la boucle
    des particules (P8.2880, 74 → 57), puis la forme `Vec3f *c = &center;` de la phase 128, jugée à tort
    contraire à l'image, avec `c` placé par `permute.py` (57 → 51).
- **En-tête de Berura vérifié** (8C0D1594) : les 740 octets et « un seul écart » sont tous deux justes.
  `mw_compare.py --diff` filtré (adresses du réservoir ignorées) ne garde qu'une instruction déplacée :
  `fmov fr0,@r1` dans le délai du `bra` d'entrée de la boucle des bras. Le code fait 724 octets contre 726
  (taille de `symbols/functions.csv` juste) ; tout ce qui suit est décalé de 2 octets, d'où 740 octets
  comptés. L'en-tête dit maintenant les deux chiffres.
- **Méthode P8.2801** appliquée à 11 fonctions (une ou deux recherches de 6 à 12 minutes depuis une forme
  différente du fichier). Elle rend deux fois : 8C162400 et la seconde moitié de 8C21BE48. Les neuf autres
  recherches reviennent à la forme du fichier ou restent au-dessus.
- **Patterns** : P8.2880, P8.2881 (nouveaux), P8.2820 (complété : forme gardée). Plage P8.2880 à P8.2899.
- **Preuves** : `tools/run_proofs.sh` sur les fichiers touchés : 0 échec (voir « Contrôles »).

## Méthode

- Mesure : `meas.py FICHIER ADRESSE [--diff]` copie le fichier à côté (`.sw2_*`, effacé aussitôt), place
  `// @addr` à la ligne `// near` et lance `mw_compare.py` (autres `@addr` gardées). `real.py` filtre
  `--diff` : il ne garde que les instructions qui diffèrent hors adresses du réservoir. `var.py` applique des
  remplacements de texte uniques. Scripts gardés dans `../scratch/p129/lot2/`
  (hors dépôt), avec les formes de départ.
- Pour chaque fonction : lecture de l'écart filtré, une hypothèse, quelques formes, puis `permute.py`
  (`--jobs 2`, 10 à 12 min) depuis une forme de départ distincte de celle du fichier.

## Tableau

| Adresse | Fonction | Avant | Après | Variantes | Point de départ de `permute.py` (durée, graine) : résultat | Cause restante |
|---|---|---:|---:|---:|---|---|
| 8C162400 | `TODoorMachine01::render` | 173 | **52** | 19 | `lit3` déclaré `int` au troisième panneau, 173 (12 min, 2909) : 51 ; depuis 52 (10 min, 2913) : 51 par une temporaire `unsigned char` (rejeté) | troisième panneau : tableau chargé avant le `subc` ; quatrième : dernière lecture de `sibling` dans le délai du `jsr` |
| 8C21BE48 | ctor `TObjDFHorming` | 74 | **51** | 16 | forme 82 de la phase 128 + boucle P8.2880, 65 (12 min, 2907) : 51 ; ordre de l'image sans `c`, 368 (12 min, 2907) : 117 ; forme du fichier, 57 (10 min, 2911) : 57 | registres des quatre copies, un cran plus bas que l'image |
| 8C0D1594 | `TObjEneRe7Berura_load_assets` | 740 | 740 | 19 (dont 17 hors fichier) | boucle des bras sans pointeur `a`, 930 (12 min, 2912) : 789 | délai du `bra` d'entrée rempli (P8.2086) ; un seul écart réel |
| 8C026984 | `player_data_6x70_init` | 198 | 198 | 1 | — (voir impasses) | délai du `bra` d'entrée (P8.2086) |
| 8C01E920 | ctor `TObjPlayerBase` | 28 | 28 | 0 (relu) | — | ordonnancement de +0x5D8 à +0x5F8 |
| 8C01EF50 | ctor dérivé | 28 | 28 | 0 (relu) | — | idem |
| 8C01F4F0 | ctor dérivé | 28 | 28 | 0 (relu) | — | idem |
| 8C0258B0 | `player_motion_root_step_velocity` | 32 | 32 | 3 | second `mkey_lerp_z` dans une locale `v2`, 32 (12 min, 2908, 2 071 essais) : 32 | `frame` en fr3 puis fr15 (image : fr15 partout) |
| 8C0D46F4 | `TObjEneMe3Shinowa_load_assets` | 6 | 6 | 2 | `o` lu avant le `new`, 527 (12 min, 2910) : 523 | `mov r0,r13` hors du délai du `bt` (P8.1745) |
| 8C09C04C | `chara_proportion_blend_vertices` | 35 | 35 | 16 (dont 12 par script) | `x1` en locale, ordres naturels des avances, 53 (12 min, 2906) : 50 | `d` et `s1` permutés (r12/r9) |
| 8C1001B8 | `slime_anim_set` | 35 | 35 | 10 | `q` déclaré avant `p`, 43 (12 min, 2905) : 35 | adresse du modèle en r1 (image r11), `q` et `&a->duration` |
| 8C0AF604 | `player_collect_technique_targets` | 39 | 39 | 1 | toutes les locales en tête, 90 (12 min, 2904) : 39 | `p`, `techs`, `i` : préservés permutés |
| 8C129310 | ctor `TContainerAncient01` | 41 | 41 | 7 | copie par `Vec3f p` et `y` en locale, 190 (12 min, 2902) : 190 | copie de `pos` mêlée aux constantes |
| 8C1B4E78 | `TBoss4Type1::add_radar_markers` | 46 | 46 | 6 | `Vec3f q` au quatrième marqueur, 61 (12 min, 2903) : 53 | `&pos` du troisième marqueur en r11 (image r3) |
| 8C226054 | `TWindowMessageLog::scroll_to_current` | 43 | 43 | 13 | sans locales, 75 (12 min, 2901, 3 000 essais) : 63 | numérotation flottante ; adresse de `clamp_scroll` avant 24.0 dans le réservoir |

Les durées sont celles de `--max-minutes` ; quatre recherches se sont arrêtées avant, à 3 000 essais (défaut de
`--iters`, oublié au départ) : 8C226054 (4 min), 8C129310 (6 min), 8C1001B8 (9 min), 8C0AF604 (11 min).

## Par fonction

### 8C21BE48 ctor `TObjDFHorming` : 74 → 51

- **Écart lu** : deux zones. (1) Fin de la boucle des particules : l'image teste le résultat de
  `TParticleCtrl_create` dans son registre (`tst r3,r3 ; bt.s ; mov.l r3,@(r0,r1)`) puis relit `particles[i]`
  pour l'appel ; ici rangement, relecture, test. (2) Les quatre copies de `*p` et l'appel de `njSqrt`
  (`jsr @r4 ; nop` dans l'image, P8.2820).
- **Zone 1** : `if ((particles[i] = …) != 0)` (P8.2880) rend la boucle identique : 74 → 57. Une locale `q`
  testée puis passée à l'appel : 329 (l'image relit bien l'élément).
- **Zone 2** : la forme 82 de la phase 128 (`Vec3f *c = &center;`) avait été écartée parce qu'elle « fait relire
  `particles[i]` » ; cette relecture est celle de l'image (zone 1). Avec P8.2880 : 65. `permute.py` 12 min
  depuis cette forme : 51 ; réduit à un seul changement : `c` déclaré après la première copie de `spawn`
  (`float len;` en tête, aussi trouvé, ne compte pas). Même sens : mêmes rangements, dans l'ordre de l'image
  (`spawn`, `prev_pos`, `spawn`, `center`), puis l'appel. Gardé.
- **Reste** : les registres des copies sont un cran plus bas que l'image (image : offsets 0x358 et 0x324 en r1 et
  r3, temporaires r4 à r7 ; ici 0x358 en r3 et 0x324 en r7). Ordre de l'image sans `c` : la structure est juste
  mais l'adresse de `njSqrt` prend r3 (368) ; `float len` en tête, constante en locale, pointeur source `q` : 368.

### 8C162400 `TODoorMachine01::render` : 173 → 52

- **Écart lu** : 11 instructions au troisième panneau (pointeur du tableau de textures chargé avant le `subc`
  dans l'image), mais l'essentiel des 173 octets vient de l'ordre du réservoir.
- `lit` en `int` (4 formes : tout le fichier, `lit3` `int` ou `long`) : 173. `permute.py` 12 min depuis la forme
  `int lit3` : 51. Réduction : le seul changement utile est au quatrième panneau, `lit = (f_0108 & 0x80000) != 0;`
  avant `o = model->child->sibling->sibling;` (deux lectures sans dépendance, l'appel `njSetTexture` reste après
  les deux). 52. Le réservoir prend l'ordre de l'image. `lit3` en `unsigned char` en plus : 51 (type sans
  raison, non gardé). `o` lu après `njSetTexture` (lecture qui traverse un appel) : 70. Deux lectures de `o`
  (`o = model->child; o = o->sibling->sibling;`), `lit4` propre : 52. Types de `lit` (8) : 52 à 430.
- **Reste** : au quatrième panneau, la dernière lecture de `sibling` va dans le délai du `jsr njSetTexture`
  (l'image la fait avant le `subc`) ; le troisième panneau est inchangé. Trois formes du troisième panneau
  (`s` lu après `lit`, `s` déclaré à part, `o` réutilisé) : 52.

### 8C0D1594 `TObjEneRe7Berura_load_assets` (740) : mesure et en-tête vérifiés

- `--diff` filtré : une seule instruction réelle, `fmov fr0,@r1` placé dans le délai du `bra` d'entrée de la boucle
  des bras (image : avant le `bra`, délai `nop`). Code de 724 octets contre 726 ; les 740 octets comptent le
  décalage de 2 octets de toutes les instructions et des chargements du réservoir. `symbols/functions.csv` (726)
  est juste. L'en-tête disait « un seul écart » sans chiffre en tête : il donne maintenant 740 et la cause.
- **Essai réduit** (fichier témoin hors dépôt, 17 formes) : boucle à appel après des rangements, `while`,
  `continue`, `break`, `return`, pointeur avancé, borne globale, boucle imbriquée, `switch` dans le corps, aide
  en ligne pour les rangements, objet à constructeur, deux boucles, zéros déjà en registre : le délai est
  toujours rempli. P8.2086 reste sans idiome.
- `permute.py` 12 min depuis la boucle sans pointeur `a` (930) : 789.

### 8C026984 `player_data_6x70_init` (198)

- Même délai vide que Berura. La boucle est dans l'aide `sub6x70_items_init`, partagée avec 8C023F3C (prouvée) :
  toute forme de l'aide doit garder cette preuve. Essai : pointeur `e` avancé (`e++`) : 285 ici, et 8C023F3C tombe
  (390). Pas de recherche : `permute.py` ne mute que le corps, où la boucle n'est pas.

### Constructeurs 8C01E920, 8C01EF50, 8C01F4F0 (28) : relus

- Même début commun : ordre des rangements de +0x5D8 à +0x5F8 et temporaire en r8. Plus de 300 formes notées
  depuis la phase 104 ; aucune idée neuve. Non repris.

### 8C0258B0 `player_motion_root_step_velocity` (32)

- `frame` en fr15 de bout en bout dans l'image (une seule toile), ici fr3 avant la seconde interpolation.
  Hypothèse : la réaffectation complète de `frame` par les deux branches coupe la toile. Essais : branches
  inversées (85), ternaire (32), résultat dans `v2` puis `frame = v2 - v1` (32). `permute.py` 12 min depuis la
  forme `v2` : 32.

### 8C0D46F4 `TObjEneMe3Shinowa_load_assets` (6)

- Relu (P8.1745). `NodePointTable *np = new …; shinowa_node_points = np;` : 6 ; `o` lu avant le `new` et passé
  au constructeur : 527. `permute.py` 12 min depuis cette forme : 523.

### 8C09C04C `chara_proportion_blend_vertices` (35)

- `d` et `s1` permutés. Balayage de 12 formes (script) : `x1` en locale ou non, ordre final des avances (`s2, d,
  s1, s3` du fichier ou `d, s1, s2, s3` naturel), ordre des `+= 2` (3) : 35 sans `x1`, 51 à 53 avec. L'ordre des
  avances ne joue pas. Déclarations inversées : 35. Aide `cp_blend` à trois flottants (ordre d'évaluation des
  arguments) : 517. `permute.py` 12 min depuis `x1` et ordres naturels (53) : 50.

### 8C1001B8 `slime_anim_set` (35)

- Image : `q` (`&a->p2`) créé avant `&a->duration`, adresse du modèle en r11. Ordres de `q`, `p`, `e`, `m` (7) :
  35 à 51 ; pointeur `dur` sur `a->duration` (3 places) : 35 ; sans locale `m` : 223. `permute.py` 12 min depuis
  `q` avant `p` (43) : 35.

### 8C0AF604 `player_collect_technique_targets` (39)

- Préservés permutés : l'image partage r11 entre `p` puis `i`, ici `p` et `f` partagent r12. `permute.py` depuis
  toutes les locales en tête (90) : 39 (retour à la forme du fichier).

### 8C129310 ctor `TContainerAncient01` (41)

- L'image fait la copie de `pos` d'un bloc (`mov.l @r4,r1 ; mov.l @(4,r4),r0 ; …`) avant de charger 2.0 et
  l'adresse des sphères. Aides de copie (4 signatures : pointeurs, référence, ordre des paramètres) : 41. Copie
  avant `entity_register` : 46 (ordre de l'appel changé, essai seulement). `permute.py` depuis `Vec3f p` et `y` en
  locale (190) : 190, puis 6 min de plus (graine 2915) : 190.

### 8C1B4E78 `TBoss4Type1::add_radar_markers` (46)

- `&pos` du troisième marqueur en r11 ici (r3 dans l'image). `Vec3f q` au troisième ou au quatrième marqueur :
  61 à 63 ; pointeur `Vec3f *q = &pos` : 46 ; `i != 2` : 51 ; ordre `z` puis `x` : 51 ; `p.x = p.x + …` : 46.
  `permute.py` depuis `Vec3f q` au quatrième (61) : 53.

### 8C226054 `TWindowMessageLog::scroll_to_current` (43)

- Image : largeur, `cy`, `ly`, `lh` lus dans cet ordre, `ly + lh - cy` calculé avant `largeur - 9 - 24`.
  8 formes (largeur en locale, `y` en locale, calcul en place, pointeur sur la largeur, `-=` en deux temps) : 43
  à 117. `permute.py` depuis la forme sans locales (75) : 63 ; depuis le pointeur sur la largeur (43, 8 min, graine 2914) : 43.

## Formes acceptées et leur sens

- **8C162400** : au quatrième panneau, `lit = (f_0108 & 0x80000) != 0; o = model->child->sibling->sibling;
  njSetTexture(TODoorMachine01_texlists[lit]);`. Même sens : deux lectures sans dépendance, toutes deux avant
  l'appel.
- **8C21BE48 (copies)** : `spawn = *p; Vec3f *c = &center; prev_pos = *p; spawn = *p; *c = *p; float len =
  njSqrt(1.08f);`. Mêmes rangements, dans l'ordre de l'image ; `c` est un simple alias de `center`. La copie de
  `spawn` placée après l'appel (forme de la phase 121) disparaît.
- **8C21BE48 (boucle)** : `if ((particles[i] = TParticleCtrl_create(&center, horming_particle_types[i])) != 0)
  TParticleCtrl_or_flags(particles[i], 0x40);` au lieu de l'affectation puis `if (particles[i])`. Même sens :
  la valeur testée est celle qui vient d'être rangée ; l'appel relit `particles[i]` comme avant. L'image
  teste le registre du résultat (`tst r3,r3`), range dans le délai du `bt.s`, puis relit l'élément pour
  l'argument (`mov.l @(r0,r3),r4` dans le délai du `jsr`). Avec la forme en deux instructions, mwshc range
  puis relit pour tester. La boucle des particules est maintenant identique à l'image.

## Impasses

- **P8.2086** (délai du `bra` d'entrée laissé vide, Berura et `player_data_6x70_init`) : non reproduit dans un
  fichier témoin (17 formes de boucle). Dans 8C026984, la boucle est dans une aide partagée avec une preuve.
- **Registres permutés** (8C09C04C, 8C1001B8, 8C0AF604, 8C1B4E78, 8C226054, 8C0258B0) : les recherches depuis
  d'autres formes ne trouvent rien ; elles reviennent à la forme du fichier ou restent au-dessus.
- **8C0D46F4** (P8.1745) et les trois constructeurs de `TObjPlayerBase` : relus, rien de neuf.
- **Formes rejetées** (sens ou type sans raison) : temporaires `unsigned char` de `permute.py` (8C162400 : 51) ;
  `lit3` en `unsigned char` (51) ; copie de `effect_pos` avant `entity_register` (8C129310, ordre d'un appel changé).

## Dépassements

- **8C21BE48** : 34 min de `permute.py` (12 + 12 + 10), au-delà des 30 min. 16 variantes écrites.
- **8C162400** : 22 min ; 8C129310 : 18 min (12 + 6) ; 8C226054 : 20 min (12 + 8). Les autres : 12 min au plus.
- Variantes écrites : 19 au plus par fonction ; balayage de script : 12 (8C09C04C). Fichier témoin : 17 formes.
- Aucun plafond de variantes dépassé.

## Patterns versés

- P8.2880 : affectation dans la condition, élément relu pour l'appel : `tst` du résultat, rangement dans le
  délai du `bt.s`.
- P8.2881 : ordre de deux lectures indépendantes : ordre du réservoir.
- P8.2820 : complété (la forme `Vec3f *c` est gardée ; preuve : écart de 51 octets).

## Contrôles

- `tools/run_proofs.sh` sur les 11 fichiers du lot : 11/11 conformes, 0 échec (574 fonctions identiques).
- Mesures finales (`meas.py`, fichier final) : 8C01E920, 8C01EF50, 8C01F4F0 28 ; 8C0258B0 32 ; 8C026984 198 ;
  8C162400 52 ; 8C0D1594 740 ; 8C0D46F4 6 ; 8C21BE48 51 ; 8C09C04C 35 ; 8C1001B8 35 ; 8C0AF604 39 ; 8C129310 41 ;
  8C1B4E78 46 ; 8C226054 43. Chaque `near` porte une ligne « Phase 129 ».
- Aucun début de fonction nouveau ; `symbols/` non touché.

### Auto-contrôle (20 éléments, graine 2026)

Tirage `random.Random(2026).sample(…, 20)` sur 21 éléments (15 `near`, trois patterns, `run_proofs`, deux en-têtes).

| Élément | Contrôle | Résultat |
|---|---|---|
| 8C0258B0 | mesure, ligne Phase 129 | 32, conforme |
| 8C1001B8 | mesure, ligne Phase 129 | 35, conforme |
| P8.2881 | section et ligne d'index | présentes |
| run_proofs | 11 fichiers | 0 échec |
| en-tête DFHorming | 51 en tête | conforme |
| 8C0D46F4 | mesure, ligne Phase 129 | 6, conforme |
| 8C226054 | mesure, ligne Phase 129 | 43, conforme |
| 8C09C04C | mesure, ligne Phase 129 | 35, conforme |
| 8C1B4E78 | mesure, ligne Phase 129 | 46, conforme |
| 8C21BE48 | mesure, ligne Phase 129 | 51, conforme |
| 8C0D1594 | mesure, ligne Phase 129 | 740, conforme |
| 8C129310 | mesure, ligne Phase 129 | 41, conforme |
| 8C0AF604 | mesure, ligne Phase 129 | 39, conforme |
| P8.2880 | section et ligne d'index | présentes |
| en-tête Berura | 740 et cause en tête | conforme |
| 8C026984 | mesure, ligne Phase 129 | 198, conforme |
| P8.2820 | section et ligne d'index | présentes |
| 8C01EF50 | mesure, ligne Phase 129 | 28, conforme |
| 8C01E920 | mesure, ligne Phase 129 | 28, conforme |
| 8C01F4F0 | mesure, ligne Phase 129 | 28, conforme |

Résultat : 20/20 conformes.
