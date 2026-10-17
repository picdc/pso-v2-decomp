# 31 — Unités recompilées, suite (phase 8, chantier US1)

_2026-10-17. Tâches T002 et T003 de `specs/007-reading-at-scale/tasks.md` (US1, SC-001)._

Ce chantier prolonge [28](28-units.md) : de nouvelles **unités de traduction complètes** (toutes les
fonctions d'une unité de `symbols/translation-units.csv` recompilées à l'octet par `mwshc` 2.4), une
**génération en famille** des fonctions au code identique, et l'**étude du blocage** « `this` chargé en
dernier dans le délai du `jsr` ». Les sources sont écrites d'après le désassemblage (`sh-elf-objdump` sur
la baserom) et l'export Ghidra ; ni pso-gc ni le projet PAL `finalbillybong/pso_ver2_dc_decomp`.

## Résultat

```text
$ tools/run_proofs.sh | tail -3
files: 261  as expected: 261  failed: 0  errors: 0
byte-identical functions: recompiled 1834, runtime library 44; counter-proofs failing as expected: 17
relocations of the passing proofs: 6641 of 6721 checked against the image (@sym), the rest masked
$ python3 tools/match_units.py --check | head -2
units: 966  complete: 175  partial: 501  untouched: 290
functions in complete units: 620, bytes: 32774
$ python3 tools/coverage.py --no-append | tail -3
matched          1828
matched_bytes_pct 5.20
units_complete   175
```

| | Avant (fin de phase 7) | Après |
|---|---:|---:|
| Unités complètes déclarées par `// @unit` | 76 | **158** (+82, dont **77** de 3 fonctions ou plus) |
| Unités complètes au sens de `match_units` (toutes) | 93 | **175** |
| Fonctions du jeu recompilées (`matched`) | 1 223 | **1 828** (+605) |
| … écrites à la main | 489 | **756** (+267) |
| … famille par macro (dérivées d'un modèle écrit à la main) | — | 38 |
| … famille générée (`--emit-families`) | — | 300 |
| Octets du code du jeu recompilés | 3,17 % | **5,20 %** (+35 760 octets, +2,02 points) |
| Contre-épreuves | 14 | **17** (+3) |
| Relocations vérifiées | 4 003 / 4 082 | 6 641 / 6 721 |

Le code du jeu compte 1 767 224 octets (`match_candidates.game_functions()` ; les bornes ont changé
depuis la phase 7 dans d'autres chantiers). Répartition des 605 fonctions nouvelles
(`build/p8-us1/stats.py`, sur les `@addr` absents de `HEAD`) :

| Catégorie | Fonctions | Octets | Part du jeu |
|---|---:|---:|---:|
| Écrites à la main (unités, y compris les modèles des familles par macro) | 267 | 15 294 | 0,87 % |
| Familles par macro ou par substitution d'un modèle relu (`se_effect.h`, `TODoorAncient03/04`, `TItemProArmorRecalc`, `vt8C27C4B0`, `TWindowDeposit`) | 38 | 2 818 | 0,16 % |
| Familles générées (`families_p8.cpp`, `families_p8b.cpp`) | 300 | 17 648 | 1,00 % |

**SC-001** : 82 nouvelles unités complètes déclarées (77 de 3 fonctions ou plus, critère de la phase 7 ;
objectif ≥ 75), 5,20 % des octets (objectif > 5 %), blocage étudié (section dédiée). Sans les familles
générées, la part serait de 4,20 %.

## Méthode

1. **Choix des unités** (`build/p8-us1/ulist.py`, non versionné) : unités de `translation-units.csv`
   non complètes, triées par octets restants ; on a pris les petites unités homogènes (tâches à
   constructeur/destructeur/`run_task`, fenêtres, chargeurs de zones, effets) et complété des unités
   d'armes de la phase 7 restées partielles. Les unités dont la fonction restante est un `create` à
   constructeur inline (PNJ, portes, monuments) ont été évitées : c'est le blocage étudié plus bas.
2. **Écriture** : un fichier `tests/mwshc/units/<unité>.cpp` par unité, `// @unit <nom>` en tête,
   fonctions dans l'ordre de l'image, destructeur compris (les destructeurs prouvés jusque-là par
   `dtors.cpp` y sont déplacés ; `dtors.cpp` a été régénéré, 381 destructeurs au lieu de 418). Une unité
   dont une fonction résiste reste `// @unit-partial` (11 nouveaux fichiers partiels, liste plus bas).
   Itération par `python3 tools/mw_compare.py --diff`.
3. **En-têtes partagés** ajoutés dans `tests/mwshc/include/` : `game.h` (fonctions et globales communes :
   sons, particules, `tl_00..07`, manette, fenêtres, `language_text`), `area.h` (chargeurs de zones,
   macros `AREA_INIT_SE`, `AREA_RELEASE`, `AREA_RELEASE_OE`), `map_object.h` (base `vt8C2735E8`, modèles
   Ninja, entités), `fade.h` (fondus `vt8C271D08`), `item_pro.h` (`TItemProShield`/`TItemProArmor`),
   `se_effect.h` (famille `vt8C27824C..2D8`), `window.h`, `window_message.h`, `window_count.h`. Les
   en-têtes de la phase 7 ont reçu des ajouts compatibles : `item_object.h` (curseur de visée +0x3B8 du
   porteur, slots 64 à 80, `LockOnEntry`), `item_weapon.h` (`TecParams`, `TEC_FILL`, `TItemTimer`,
   `FUN_8c24cb7c`, valeur rendue par `FUN_8c075bf0`).
4. **Génération en famille** (`tools/match_candidates.py --emit-families`, section suivante).
5. **`symbols/proofs.csv`** : une ligne `functions.csv` par fonction nouvelle, une ligne
   `class-hierarchy.csv` par vtable confirmée, les globales confirmées, et le fichier de preuve des 37
   destructeurs déplacés mis à jour : 2 141 lignes (+695).

### Outillage

- **`tools/match_candidates.py --emit-families FICHIER [--kinds K1,K2] [--skip A,B]`** (nouveau). Une
  famille est l'ensemble des fonctions du jeu dont les octets de code (taille `functions.csv`, sans le
  pool) sont identiques à ceux d'un représentant relu à la main. Les membres ne diffèrent que par leur
  literal pool ; chaque mot du pool joue le même rôle dans chaque membre (`literal_pool()` les lit dans
  l'ordre des `mov.l @(disp,pc)`). La source générée nomme les classes d'après
  `class-hierarchy.csv` (vtable, constructeur ou destructeur), les globales d'après `globals.csv`, et
  vérifie **chaque mot du pool** par `@sym` : vtable, destructeur parent, constructeur, taille (dans le
  code), tâche parente, globale. Les fonctions déjà étiquetées dans une autre source de preuve sont
  sautées (comme `--emit-dtors`). Les déclarations contradictoires (une même classe avec un destructeur
  inline dans une famille et hors ligne dans une autre) sont détectées : le membre est sauté. Familles
  (représentant ; nombre de membres générés) :

  | Famille | Représentant | Membres | Code |
  |---|---|---:|---|
  | `dtor62` | `TObjCollision_dtor` | 54 | `~C() { f1(this); f2(this); }` (liste des entités, sphères, dans l'ordre du pool), parent hors ligne |
  | `dtor58` | `vt8C26C6A0_dtor` | 40 | destructeur nu, parent à destructeur vide **inline**, grand-parent hors ligne |
  | `dtor56` | `vt8C26CF10_dtor` | 14 | un seul appel (entité, ou fonction sans argument : `snd_stop_bgm`…) |
  | `dtor70a` | `TOWreckAncient01_dtor` | 14 | parent à destructeur inline qui retire l'entité (fichier séparé `families_p8b.cpp`) |
  | `dtor70b` | `TOMineTrap_dtor` | 12 | retrait de l'entité, parent à destructeur vide inline |
  | `dtor84` | `vt8C2829B8_dtor` | 9 | détruit (drapeau 1) et oublie les tâches +0x28 et +0x2C |
  | `dtorg56` | `TGameProtocol_dtor` | 11 | remet à zéro la globale de l'instance unique |
  | `load46` | `TOMonumentAncient01_load_assets` | 47 | `malloc9(0x440)`, `TBinModel_load_bml(m, 1, fichiers, 0, 0, 0)`, globale |
  | `create76` | `TObjEneShark_create` | 24 | `new C(new TObjControl(tl_NN), enregistrement)` |
  | `create56` | `TItemMag_create` | 22 | `if (rec) return new C(item_object_parent, rec); return 0;` |
  | `create44` | `TOContainerAncientItemRare_create` | 27 | `return new C(arg);` |
  | `create60` | `TObjEZBoneRotPlayer_create` | 7 | `return new C(a, b, c);` (les membres du tas `alt_heap` sont sautés) |
  | `create62` | `TTecAnti_create` | 19 | `new C(a, b, c, d);` (techniques, cinquième argument sur la pile) |

  Ces 300 fonctions sont comptées à part. Elles prouvent le corps et les bornes de chaque fonction et
  les arêtes de hiérarchie lues dans le pool, mais leur source est mécanique.
- `build/p8-us1/` (non versionné) : `show.py` (désassemblage annoté et C de Ghidra d'une unité),
  `C.sh` (diff compact), `addfn.py`/`markunit.py` (ajout d'une méthode à une unité de la phase 7),
  `tally.py`, `stats.py`, `fams.py`/`famlist.py` (recherche des familles), `mkproofs.py` (lignes de
  `proofs.csv`).

## Unités complètes ajoutées

82 unités déclarées, toutes complètes (`match_units.py --check` rend 0). Niveau `-O4` partout (aucune
unité n'a exigé `-O2`). Colonnes : début, nombre de fonctions, octets (`functions.csv`).

**Tâches simples, singletons et effets** : `TFog` (8C0134F0, 4, 146), `TObjRainCtrl` (8C0805DC, 3, 158),
`TEffGuard` (8C0A0890, 3, 202), `TEffHit` (8C0A0980, 4, 318), `vt8C274C6C` (8C10405C, 3, 170),
`vt8C27824C`…`vt8C2782D8` (6 unités 8C13316C–8C133798, 3 fonctions, 248 octets chacune : un modèle
écrit à la main, cinq par macro), `vt8C27BE3C` (8C177190, 4, 158), `vt8C27C4CC` (8C17954C, 3, 182) et
`vt8C27C4B0` (8C179638, 3, 182), `vt8C27E220` (8C1A0BA8, 3, 58), `TItemTimer` (8C1AB584, 3, 190),
`TItemEffLavis` (8C1C666C, 4, 210), `vt8C2834DC` (8C1F18C4, 4, 208), `vt8C27C1E4` (8C1783F4, 3, 102),
`vt8C272C8C` (8C0E1810, 4, 54), `TBoss3VoloptCtrl` (8C2070D4, 3, 240), `vt8C28357C` (8C2072C0, 3, 134),
`THunterGuildSeqOnlineTask_8C208818` (8C208818, 3, 170), `TItemShootBasyoSen2` (8C254360, 5, 274),
`TObjBagWarnWin` (8C254D18, 4, 288), `TItemMenuCtrl` (8C263384, 3, 178), `TItemDropSub` (8C264B10, 4,
170), `TObjTagChallenge` (8C269A94, 4, 250), `TItemDisconnectCtrl` (8C26ADC4, 3, 126), `vt8C28D304`
(8C26AE98, 4, 270), `vt8C271CD0` (8C0C4E3C, 3, 170), `vt8C271CB4` (8C0C4F10, 3, 172).

**Objets de carte et entités** : `vt8C2714E8` (8C0B4FA4, 4, 172), `TFreeCamera` (8C0D0570, 6, 200),
`vt8C27B3E8` (8C167454, 4, 66), `vt8C27FC54` (8C1AAC04, 5, 242), `vt8C274550` (8C0FC58C, 4, 246),
`TObjWarpBoss03` (8C220AF8, 6, 188).

**Fenêtres** : `TShopSequence` (8C106930, 4, 270), `TShopWindowBase` (8C106AA8, 6, 204),
`TWindowSubGameEnd` (8C198C54, 4, 398), `TWindowQuantity` (8C1CA5F0, 4, 266) et `TWindowDeposit`
(8C23A184, 4, 266, par macro), `TWindowRoom` (8C1CBF00, 4, 262), `TWindowSubAreaMap` (8C1D5CEC, 4,
186), `TWindowMessageQuest` (8C217C84, 4, 200), `TWindowBreakIn` (8C217DA8, 4, 152), `TWindowUserSort`
(8C218418, 4, 230), `TWindowSubQuestBoard` (8C21E8A0, 4, 322), `TWindowMessageInfomation` (8C226C2C,
3, 178), `TWindowMessagePage` (8C22F048, 7, 352).

**Chargeurs de zones** : `areas_8C033F14` (3, 118), `areas_8C03C730` (2, 96), `areas_8C09D318` (1, 72),
`areas_8C09D38C` (3, 136), `areas_8C0D8F04` (2, 102), `areas_8C122D34` (3, 234), `areas_8C122EC8`
(5, 600 ; les deux chargeurs de boss02 sont dans `areas_8C122EC8_boss02.cpp`, voir « Frontières »),
`areas_8C14FC00` (2, 106), `areas_8C1887FC` (2, 108), `areas_8C1C5604` (10, 516), `areas_8C256A18`
(4, 180).

**Objets d'inventaire et armes** : `TItemMoney` (8C1036DC, 4, 202), `TItemObjTrapVision` (8C25866C, 7,
410), `TItemObjStatusUp` (8C258BB0, 4, 384), `TItemObjStarAtomizer` (8C258DD0, 4, 276),
`TItemProShieldRecalc` (8C260A18, 3, 104) et `TItemProArmorRecalc` (8C260E54, 3, 104),
`TItemWpnPartisan` (8C07813C, 4, 164), `TItemWpnOnPartisan` (8C25C9A8), `TItemWpnOnSword` (8C25E0D4),
`TItemWpnUnknownSword` (8C25FF30) (4 fonctions, 164 octets chacune), et sept unités de la phase 7
complétées par leur slot 49 : `TItemWpnSlicer` (350), `TItemWpnOnSlicer` (362), `TItemWpnUnknownSlicer`
(304), `TItemWpnShuriken` (410), `TItemWpnOnShuriken` (394), `TItemWpnMagicSaber` (264),
`TItemWpnMagicBook` (326).

**Divers** : `unit_8C10514C` (état du lecteur GD, 3, 94), `unit_8C1057E8` (requêtes synchrones, 3, 146),
`unit_8C1A7764` (tables de niveaux par classe, 3, 128).

Quelques unités sont complètes grâce à des fonctions prouvées ailleurs : `create` de `TItemMoney` et de
`TObjBagWarnWin` (familles), slot 5 de `TItemShootBasyoSen2` (`items.cpp`, phase 6), `run_task` de
`vt8C2714E8` (`map_objects.cpp`), `render` de `TWindowMessagePage` (`tail_calls.cpp`).

## Étude du blocage « `this` chargé en dernier » (T003)

### Le phénomène

Phase 7 : pour un appel qui suit un autre appel, l'image place la copie de `this` (`mov r14,r4`) dans
le délai du `jsr`, après les autres arguments ; `mwshc` 2.4 la place en premier. Cas de référence, slot
52 de `TItemWpnBlade` (8C077C24) :

```text
image : mov.l 0x13c,r0 ; mov #35,r6 ; mov.l @(r0,r14),r5 ; mov.l fn,r0 ; jsr @r0 ; mov r14,r4
mwshc : mov.l 0x13c,r0 ; mov r14,r4 ; mov.l @(r0,r14),r5 ; mov.l fn,r0 ; jsr @r0 ; mov #35,r6
```

Dans la même fonction, le premier appel (`this` déjà dans r4) est identique dans les deux. Ce chantier
a trouvé **quatre autres formes** du même écart, toutes dans le même sens : l'image termine le premier
argument (ou un registre « préparé tôt ») en dernier, `mwshc` le termine en premier.

| Cas | Fonction | Image | mwshc 2.4 |
|---|---|---|---|
| 1 | slot 52 de `TItemWpnBlade` (et les 7 cas de la phase 7) | r6, r5, puis `mov r14,r4` dans le délai | r4, r5, puis r6 dans le délai |
| 2 | `create` à constructeur inline : `TODoorAncient01/03/04_create`, créations de PNJ, `TObjPlayerSet_create` | `r1=&tl_05 ; mov r0,r4 ; mov.l @r1,r5 ; mov.l r0,@r15 ; jsr ; nop` | `mov.l r0,@r15 ; r0=&tl_05 ; mov.l @r0,r5 ; jsr ; mov.l @r15,r4` |
| 3 | `TSceneSora_load_assets` : `gdFsOpen(name, 0)` | `mov r15,r4 ; mov #0,r5 ; jsr ; add #12,r4` | `mov r15,r4 ; add #12,r4 ; jsr ; mov #0,r5` |
| 4 | slot 57 de `TItemWpnRikoSlicer` | chargement du littéral 8C4794F0 **avant** `sts.l pr` (fonction à cadre `add #-32`) | après le prologue (il ne remonte ce chargement que pour les fonctions sans cadre) |
| 5 | `vt8C26F888::draw_model` : `njRotateZXY(0, +0x60, +0x64, +0x68)` | r5, r7, puis r6 dans le délai | r6, r7, puis r5 dans le délai |

Le cas 2 est le plus coûteux : toutes les fonctions `create` dont le constructeur est inline et appelle
ensuite d'autres fonctions (PNJ : 37 fonctions de 206 et 212 octets ; portes, monuments, conteneurs…)
gardent `this` sur la pile et le rechargent pour l'appel du constructeur de base. En `-O2`, `mwshc` ne
le range pas sur la pile mais place `mov r14,r4` dans le délai ; l'image range bien `this` sur la pile
(signature de `-O3`/`-O4`) mais passe la valeur de r0 à l'appel. Sur l'image, 1 710 fonctions non
prouvées contiennent `jsr` suivi de `mov r14,r4` (motif large, qui compte aussi des fonctions que
`mwshc` reproduit).

### Hypothèses testées (toutes négatives)

Sur le slot 52 de `TItemWpnBlade` (`build/p8-us1/blk/`), sauf mention :

1. **Idiomes de source** (≈ 40 variantes, `-O2`/`-O3`/`-O4`) : `this` recopié dans une locale
   (`vt8C26E5CC *self = this`, `register`, `volatile`, référence `*this`) ; appel qualifié
   (`this->vt8C26E5CC::FUN(...)`, cast vers la base) ; appel par **pointeur de membre**
   (`(this->*pf)(owner, 35)`, code différent : `__ptmf_scall`) ; fonction **statique** avec `this`
   explicite ; fonctions **inline** (`snd(n)`, `two(n, on)`, séquence entière inline avec paramètres) ;
   **ordre et type des arguments** (`short`, `unsigned char`, `char`, `float`, constante dans une
   variable déclarée avant ou après le premier appel, `static const`, expression virgule, `if (1)`,
   retour d'une fonction inline) ; boucle sur une table de deux valeurs (`-O4,p` : pas de déroulage).
   Seule observation positive : quand la constante 35 vit dans un registre (`long n2 = 35` gardé dans
   r14), `mwshc` place bien `mov r13,r4` dans le délai ; dans l'image la constante est un `mov #35,r6`
   direct, donc ce n'est pas l'idiome d'origine.
2. **Options de mwshc 2.4** (`mwshc -help all`, `build/p8-us1/mwshc-help-all.txt`) : `-O0` à `-O4`,
   `-O*,p`, `-O*,s`, `-opt all`, `-size`, `-speed`, `-inline off`/`-noinline`, `-sym on`, `-bool on`,
   `-RTTI off`, `-ansi strict`, `-Cpp_exceptions on` (code différent). Aucune option d'ordonnancement
   n'existe (le niveau 2 « instruction scheduling, delay-slot filling » n'est pas réglable seul).
3. **`#pragma`** (liste extraite de `mwshc.exe`) : `peephole off/on`, `opt_propagation off`,
   `opt_common_subs off`, `opt_lifetimes off/on`, `global_optimizer off`, `optimize_for_size on/off`,
   `opt_dead_assignments off`, `opt_loop_invariants off`, `opt_strength_reduction off`,
   `opt_dead_code off`, `optimization_level 1..4` : aucun ne change l'ordre (les seuls changements
   touchent tout le code).
4. **Cas 2** (`TODoorAncient01_create`) : paramètre parent passé par `create` ou lu dans le
   constructeur, `p` en locale, `self = this` dans le constructeur (il n'est alors plus inliné),
   constructeur défini dans la classe ou hors de la classe, argument par défaut du constructeur de base,
   placement new, `-O2`/`-O3`/`-O4,p`/`-O4,s`. Contre-exemple utile : quand rien n'est appelé après le
   constructeur de base (`TObjRainCtrl_create`, `TFreeCamera_create`), le `create` à constructeur inline
   correspond.
5. **Cas 3, 4, 5** : `&name[0]`, `const char *`, `(pairs + v)->name` ; `switch`/`if`/locale ; arguments
   par tableau ou par locale.

### Conclusion

L'écart n'est pas un idiome de source : il touche des appels de formes très différentes (méthodes,
fonctions C, constructeurs de base, arguments constants ou calculés, prologue) et va toujours dans le
même sens, alors que tout le reste du code (registres, pool, branches) est identique. C'est un choix
de l'**ordonnanceur** (départage de deux instructions prêtes, et remontée d'une instruction au-dessus
du prologue) que `mwshc` 2.4 « Engineering Build » du 21 mars 2000 ne fait pas comme le compilateur du
jeu, et qu'aucune option ni `#pragma` de cette version ne règle. Hypothèse retenue : **autre build du
compilateur** (même génération, ordonnanceur différent). Pour aller plus loin, il faudrait une autre
version de CodeWarrior for Dreamcast (1.x/2.0 du kit Katana) ; on n'en dispose pas. Les fonctions
concernées restent hors des unités déclarées (`@unit-partial`).

## Recettes mwshc nouvelles

> Synthèse par thème de toutes les recettes : [45-codegen-patterns](45-codegen-patterns.md). Cette section reste la trace chronologique de la phase 8.

- **Prédicat matérialisé en `-O4`** : `long on = cond ? 1 : 0; if (!on) …` garde `tst ; subc ; add #1 ;
  tst` en `-O4` ; `int on = cond != 0` le perd (`xfail_p8_predicate_o4.cpp`). Avec `cmp/eq ; movt`, même
  écriture (`TItemObjMoonAtomizer`, `TItemObjStarAtomizer`). Les unités concernées (fondus, effets
  sonores, objets) sont donc en `-O4`, pas en `-O2`.
- **Double `extu.w`** : un champ non signé lu par un **accesseur inline qui rend un `long`**
  (`long get_state() { return state; }`) donne `mov.w ; extu.w ; extu.w` ; lu directement, un seul
  `extu.w` (`xfail_p8_u16_accessor.cpp`, `TWindowMenu` +0x80).
- **Pool de chaînes `@stringBase0`** : une chaîne littérale est adressée par `mov.l @stringBase0,rN ;
  add #k,rN` ; `k` dépend de l'ordre de **toutes** les chaînes de l'unité (données comprises). Il faut
  déclarer les chaînes dans l'ordre du pool de l'image (`door01_files`, `TObjTagChallenge_name`)
  (`xfail_p8_string_pool.cpp`). D'autres unités ont des chaînes non regroupées, alignées sur 4
  (`areas_8C256A18`) : elles sont déclarées `extern` avec `@sym`.
- **Locaux sur la pile** : le dernier local déclaré reçoit l'adresse la plus basse (`NjPoint2Col`,
  `G_6x66`, `Vec3` du slot 12 de `vt8C274550`).
- **Structure rendue par valeur** : `Color4 c; Color4 t; t = f(); c = t; g(&c);` reproduit la copie
  temporaire de l'image (pointeur de retour caché passé sur la pile).
- **Constante à gauche** : `if (999999 < amount)` et `if (amount > 999999)` n'allouent pas les mêmes
  registres (`TItemMoney`).
- **`if` successifs** : `if (v == 0) {…} if (v == 1) {…}` (v gardé en r14) au lieu de `else if`
  (`TWindowSubGameEnd`).
- **Chargement dans le délai d'un appel** : `o = o->child; njPushMatrixEx();` place la lecture dans le
  délai du `jsr` ; l'ordre inverse la place après.
- **Pointeur lu avant un appel** : `TextLine *l1 = t->line1; window_text_set_string(…); l1->x = …`
  (`TWindowQuantity`).
- **Tables de sauts** : un `switch` dense (0..7) donne la table en ligne (`mova ; mov.l @(r0,r1) ; jmp`),
  vérifiée par les relocations relatives à la fonction (`TItemObjStatusUp`, `TWindowSubQuestBoard`).
- **Paramètres `short`** : `mov.w` sans `exts.w` avant l'appel (`FUN_8c074e8c`, `send_6x33_revive_player`,
  `FUN_8c2239d0`).
- **Classes racines à vptr décalé** : `vt8C275348` a 0x14 octets de données avant son vptr (vptr en
  +0x14) et `vt8C272C8C` un mot (vptr en +4) ; leur `operator delete` est `free9` (8C011ED8).
- **`TecParams`** : les armes à lancer (Slicer, Shuriken) remplissent sur la pile une structure de 40
  octets dont le constructeur inline pose les défauts (slot 0xFFFF, -1, 1.0, zéros par affectation
  chaînée) ; `TTecSlicer_create` ne prend qu'un argument (r5 n'est pas un paramètre).

## Contre-épreuves ajoutées

| Fichier | Changement unique | Effet |
|---|---|---|
| `xfail_p8_predicate_o4.cpp` | `int on = (…) != 0` au lieu de `long on = … ? 1 : 0` (`vt8C27824C::run_task`) | `subc` supprimé en `-O4` |
| `xfail_p8_u16_accessor.cpp` | `menu->state |= 0x10` au lieu de l'accesseur rendant un `long` | un seul `extu.w` |
| `xfail_p8_string_pool.cpp` | chaînes du pool dans un autre ordre (`TODoorAncient01`) | `add #61` au lieu de `add #81` |

## Écarts non résolus

| Cible | Essais | Statut |
|---|---|---|
| `create` des portes `TODoorAncient01/03/04`, de `TObjPlayerSet`, des PNJ | voir l'étude du blocage | cas 2 ; unités partielles (7/8) |
| `TSceneSora_load_assets` (8C09F48C) | voir le cas 3 | partielle (6/7) |
| Slot 57 de `TItemWpnRikoSlicer` | voir le cas 4 | partielle |
| `vt8C26F888::draw_model` (8C080748) | voir le cas 5 | `TObjBattery_8C0806BC` partielle (8/9) |
| Slot 42 de `TItemObjMoonAtomizer` (8C259210) | 8 variantes (pointeur intermédiaire, `short`/`unsigned short`, cast) | le `short` +0xA4 est chargé dans r0 (`mov.w @(4,r0),r0`) au lieu de `add #4 ; mov.w @r0,r5` |
| `vt8C271D08::render` (8C0C4C48) | ordre des locaux (corrigé), union `NJS_COLOR`, ordre des affectations | allocation r0/r1 autour de la structure du polygone |
| `vt8C271074` slot 5 (8C0A4894) | — | registres d'adresse permutés |
| `vt8C283B84` constructeur (8C21E5DC) | parenthésage, accesseur, ordre des opérandes | ordre des chargements du calcul du cadre |
| `TObjTailsTailsMove::update` (8C26B0C4) | `if` imbriqués, retour anticipé, `else return` | un `rts` isolé avant le dernier stockage |
| `TItemEffLandHit` 8C1C65C0 (particules) | `-=`, copie séparée, tableau | flottant local adressé `@(r0,r15)` dans l'image, par un registre calculé chez nous |
| `vt8C27EFD0` (constructeur, slot 94) | paramètre `short`, `switch`/`if` | ordre des littéraux ; fichier retiré |
| Slot 50 de `TItemWpnPickel` / `OnScythe` (interpolation d'angle) | `-O2`/`-O3`/`-O4`, fonction inline | allocation des registres r11–r14 ; non retenu |
| Slots 49 de `SpreadNeedle`, `OnSpreadNeedle`, `UnknownSpreadGun`, `Gyaranzo` | — | même blocage que le cas 1 (cinq appels successifs) |

## Frontières d'unités et bornes de fonctions (non modifiées)

`symbols/translation-units.csv` et `symbols/functions.csv` appartiennent à d'autres chantiers :

1. **`areas_8C122EC8`** : `area_boss02_init` et `area_boss02_release` (8C123168, 8C1231D8) appellent
   `area_load_shared_assets`/`area_release_shared_assets`, définies juste avant dans la même « unité »,
   **sans les inliner** ; compilées dans le même fichier, `mwshc` les inline. Les chargeurs de boss02
   forment donc une autre unité de traduction (`areas_8C122EC8_boss02.cpp`).
2. **`areas_8C09D318`** (une seule fonction, `area_forest02_init`, pool de chaînes 8C30D9B4) et
   **`areas_8C09D38C`** (`area_forest02_release`, `area_forest01_init/release`, pool 8C30D9D8) : la
   frontière passe entre l'init et la release de forest02, ce qui surprend ; seul le pool de chaînes
   (distinct) la confirme pour l'init.
3. **Fonctions non bornées** dans `functions.csv`, prouvées par ce chantier : 8C258754 (fonction
   statique de création de `TItemObjectTV`, incluse dans les 62 octets attribués au slot 42 de
   `TItemObjTrapVision`), 8C0EF764/8C0EFBBC/8C0F0014 (libération des ressources des portes, incluses
   dans `load_assets`), 8C122EB0 et 8C122EBC (remise à zéro du u16 8C4ECFC0, incluses dans
   `area_city_release`), 8C26AE6C (boucle après `TItemDisconnectCtrl_run_task`, non traitée).
4. Les rappels `FUN_8c25d7e8` (après `TItemWpnOnShuriken_v49`) et `FUN_8c1ca750`, `FUN_8c1cc05c`
   (après les rendus des fenêtres) sont hors de la plage de leur unité dans `translation-units.csv` ;
   le premier est prouvé dans `TItemWpnOnShuriken.cpp`.

## Contradictions et précisions sur les symboles existants

Fichiers d'autres chantiers, non modifiés :

1. **`pad_peripherals` (8C42D6A0, `PdsPeripheral *[4]`)** est lu par les fenêtres comme une
   **structure** : boutons pressés en +0x28, état de direction en +0x110 passé à `pad_pressed_dir`
   (`TWindowSubAreaMap`, `TShopWindowBase`, `TWindowMessagePage`, `THunterGuildSeqOnlineTask`).
2. **`vt8C275348`** (racine, 8C114D38) : vptr en **+0x14**, `operator delete` = `free9` (8C011ED8,
   second exemplaire de `free9` dans `functions.csv`, à côté de 8C011EC0) ; **`vt8C272C8C`** : vptr en +4.
3. **`TTecSlicer_create`** (8C137D7C) ne prend qu'un paramètre (la structure de paramètres) ; il rend
   l'objet créé (`TItemWpnShuriken` le passe à `TItemTimer`).
4. **`weapon_get_node_world_point` (8C075BF0)** rend une valeur testée (non nulle quand le nœud existe).
5. **`TItemTimer` (8C1AB584)** : la tâche est créée **sous la cible** (le parent passé à `TObject` est
   la cible), compte `n - 1` au moins 1.
6. **`ItemOwner`/porteur** : curseur de visée (`TLockOnCursor`) en +0x3B8, slot virtuel 80 (+0x148)
   appelé par `TItemObjStatusUp`.
7. **`TBinModel_load_bml`** prend 6 arguments (deux sur la pile), **`TBinModel_load_file_list`** 7.
8. **Noms trompeurs** : `THunterGuildSeqOnlineTask_dtor` (8C052284) est le destructeur de
   `vt8C26D6EC`, base des entités de carte ; plusieurs classes portent le nom
   `THunterGuildSeqOnlineTask` (8C283640 et l'unité 8C052214).
9. **Signatures** : `FUN_8c074e8c`/`FUN_8c074ef8` prennent un `short` et rendent un `short` ;
   `TObjMotion_set_motion_table` prend un `short` en quatrième argument ; `FUN_8c0c57dc`
   (`debug_draw_stub`) prend (position, couleur, rayon flottant).

## Commandes

```bash
tools/run_proofs.sh                                   # suite complète (≈ 20 s)
python3 tools/match_units.py --check                  # rend 1 si une unité @unit n'est pas complète
python3 tools/coverage.py --no-append                 # matched, matched_bytes_pct, units_complete
python3 tools/match_candidates.py --emit-families tests/mwshc/families_p8.cpp \
    --kinds dtor62,dtor58,load46,create76,create56,create44,dtor56,dtor70b,dtor84,dtorg56,create60,create62
python3 tools/match_candidates.py --emit-families tests/mwshc/families_p8b.cpp --kinds dtor70a
python3 tools/match_candidates.py --emit-dtors tests/mwshc/dtors.cpp --skip 8C0A9FDC,8C0AB0B8,8C0ABC4C
python3 tools/mw_compare.py --diff tests/mwshc/units/TWindowRoom.cpp
```

Ordre de régénération : `--emit-dtors` d'abord (il saute les destructeurs des unités), puis les deux
appels `--emit-families` (chacun saute les fonctions étiquetées ailleurs).

## Fichiers

| Fichier | Rôle |
|---|---|
| `tests/mwshc/units/*.cpp` | 82 nouvelles unités complètes, 11 nouvelles partielles, 8 unités de la phase 7 complétées ou enrichies |
| `tests/mwshc/include/game.h`, `area.h`, `map_object.h`, `fade.h`, `item_pro.h`, `se_effect.h`, `window.h`, `window_message.h`, `window_count.h` | en-têtes partagés (nouveaux) |
| `tests/mwshc/include/item_weapon.h`, `item_object.h` | ajouts compatibles |
| `tests/mwshc/families_p8.cpp`, `families_p8b.cpp` | familles générées (300 fonctions) |
| `tests/mwshc/dtors.cpp` | régénéré (381 destructeurs ; 37 déplacés dans les unités) |
| `tests/mwshc/xfail_p8_*.cpp` | 3 contre-épreuves |
| `tools/match_candidates.py` | `--emit-families`, `literal_pool()` |
| `symbols/proofs.csv` | 2 141 lignes (+695 ; 37 lignes de destructeurs déplacés mises à jour) |
